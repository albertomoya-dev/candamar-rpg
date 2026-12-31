class_name Battle
extends RefCounted
## Reglas del combate. Solo cambia mediante apply(orden), que devuelve los
## eventos ocurridos. Una orden ilegal devuelve [] y no altera nada.

const DIRS: Array[Vector2i] = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const GRAZE_MAX := 20
const GRAZE_MAX_COVER := 50
const CRIT_MIN := 91
const COLLISION_DAMAGE := 4

var id: String
var forge_points: Dictionary = {}  # lo que suman a cada camino las habilidades del jugador
var size: Vector2i
var walls: Dictionary = {}
var tables: Dictionary = {}
var cover: Dictionary = {}
var units: Array[Unit] = []
var current_team := 0
var round_number := 1
var winner := -1
var rng := RandomNumberGenerator.new()

static func create(battle_id: String, race: String, battle_seed: int) -> Battle:
	var data: Dictionary = GameData.table("battles")[battle_id]
	var b := from_map(data.map, data.enemies, race, battle_seed)
	b.id = battle_id
	return b

static func from_map(rows: Array, enemies: Dictionary, race: String, battle_seed: int) -> Battle:
	var b := Battle.new()
	b.rng.seed = battle_seed
	b.size = Vector2i(str(rows[0]).length(), rows.size())
	for y in b.size.y:
		for x in b.size.x:
			var c := Vector2i(x, y)
			var symbol := str(rows[y])[x]
			match symbol:
				"#": b.walls[c] = true
				"T": b.tables[c] = true
				"P": b.units.push_front(Unit.create("jugador", race, 0, c))
				".": pass
				_: b.units.append(Unit.create("enemigo_%d" % b.units.size(), enemies[symbol], 1, c))
	return b

# --- Consultas ---

func unit_by_id(id: String) -> Unit:
	for u in units:
		if u.id == id:
			return u
	return null

func unit_at(c: Vector2i) -> Unit:
	for u in units:
		if u.is_alive() and u.cell == c:
			return u
	return null

func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < size.x and c.y < size.y

func is_solid(c: Vector2i) -> bool:
	return not in_bounds(c) or walls.has(c) or tables.has(c) or cover.has(c)

static func distance(a: Vector2i, b: Vector2i) -> int:
	return absi(a.x - b.x) + absi(a.y - b.y)

## Casillas a las que puede llegar, con su coste. Incluye la actual.
func reachable(unit: Unit) -> Dictionary:
	return _flood(unit.cell, unit.move_range(), true)

## Distancia andando desde un punto, sin contar a las unidades como obstáculo.
func walk_distances(from: Vector2i) -> Dictionary:
	return _flood(from, size.x * size.y, false)

func path_to(unit: Unit, to: Vector2i) -> Array[Vector2i]:
	var costs := reachable(unit)
	var path: Array[Vector2i] = []
	if not costs.has(to):
		return path
	var c := to
	while c != unit.cell:
		path.push_front(c)
		for d in DIRS:
			if costs.get(c + d, 9999) == costs[c] - 1:
				c += d
				break
	return path

func _flood(from: Vector2i, limit: int, units_block: bool) -> Dictionary:
	var costs := {from: 0}
	var queue: Array[Vector2i] = [from]
	while not queue.is_empty():
		var c: Vector2i = queue.pop_front()
		if costs[c] >= limit:
			continue
		for d in DIRS:
			var n := c + d
			if costs.has(n) or is_solid(n) or (units_block and unit_at(n) != null):
				continue
			costs[n] = costs[c] + 1
			queue.append(n)
	return costs

func can_use(unit: Unit, ability_id: String) -> bool:
	return winner == -1 and unit.is_alive() and unit.team == current_team and not unit.acted \
		and unit.abilities.has(ability_id) and unit.cooldowns.get(ability_id, 0) == 0 \
		and unit.energy >= int(GameData.ability(ability_id).energy)

func targets(unit: Unit, ability_id: String) -> Array[Vector2i]:
	return targets_from(unit, ability_id, unit.cell)

## Objetivos que tendría la unidad si estuviera en otra casilla.
func targets_from(unit: Unit, ability_id: String, from: Vector2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if not can_use(unit, ability_id):
		return result
	var a := GameData.ability(ability_id)
	match a.kind:
		"heal":
			if unit.hp < unit.max_hp:
				result.append(from)
		"flip":
			for c: Vector2i in tables:
				if distance(from, c) == 1:
					result.append(c)
		"attack":
			for u in units:
				var dist := distance(from, u.cell)
				if u.is_alive() and u.team != unit.team and dist >= int(a.min_range) \
						and dist <= int(a.range) and (dist == 1 or line_clear(from, u.cell)):
					result.append(u.cell)
	return result

## Casillas intermedias entre dos puntos.
static func line(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var cells: Array[Vector2i] = []
	var steps := maxi(absi(to.x - from.x), absi(to.y - from.y))
	for i in range(1, steps):
		cells.append(Vector2i((Vector2(from).lerp(Vector2(to), float(i) / steps)).round()))
	return cells

func line_clear(from: Vector2i, to: Vector2i) -> bool:
	for c in line(from, to):
		if walls.has(c):
			return false
	return true

func has_cover(attacker: Unit, target: Unit) -> bool:
	return has_cover_from(attacker.cell, target.cell)

## Hay cobertura si una mesa volcada junto al objetivo corta la línea.
func has_cover_from(from: Vector2i, to: Vector2i) -> bool:
	for c in line(from, to):
		if cover.has(c) and maxi(absi(c.x - to.x), absi(c.y - to.y)) == 1:
			return true
	return false

## Daño de un golpe de roce, pleno y crítico.
func damage_range(unit: Unit, ability_id: String) -> Array[int]:
	var full := attack_damage(unit, ability_id)
	return [maxi(1, roundi(full * 0.5)), full, roundi(full * 1.5)]

func attack_damage(unit: Unit, ability_id: String) -> int:
	return maxi(1, roundi(unit.power * float(GameData.ability(ability_id).mult) * unit.damage_factor()))

## Probabilidad en tanto por ciento de roce, pleno y crítico.
func odds(attacker: Unit, target: Unit, ability_id: String) -> Array[int]:
	var covered: bool = GameData.ability(ability_id).get("ranged", false) and has_cover(attacker, target)
	var graze := GRAZE_MAX_COVER if covered else GRAZE_MAX
	var crit := 101 - CRIT_MIN
	return [graze, 100 - graze - crit, crit]

## Dónde acabaría una unidad al empujarla, si choca y contra quién.
func kills(attacker: Unit, target: Unit, ability_id: String) -> bool:
	return attack_damage(attacker, ability_id) >= target.hp

func push_result(target: Unit, from: Vector2i, steps: int) -> Dictionary:
	var dir := (target.cell - from).sign()
	var cell := target.cell
	for i in steps:
		var other := unit_at(cell + dir)
		if is_solid(cell + dir) or other != null:
			return {"to": cell, "hits": true, "other": other}
		cell += dir
	return {"to": cell, "hits": false, "other": null}

## Alcanza con ese ataque de una casilla a otra, sin mirar energía ni espera.
func in_reach(ability_id: String, from: Vector2i, to: Vector2i) -> bool:
	var a := GameData.ability(ability_id)
	var dist := distance(from, to)
	return a.kind == "attack" and dist >= int(a.min_range) and dist <= int(a.range) and (dist == 1 or line_clear(from, to))

## Casillas que una unidad podría atacar en su próximo turno, moviéndose antes.
func threat(unit: Unit) -> Dictionary:
	var cells := {}
	for from: Vector2i in reachable(unit):
		for y in size.y:
			for x in size.x:
				var to := Vector2i(x, y)
				if not cells.has(to) and not walls.has(to) and unit.abilities.any(in_reach.bind(from, to)):
					cells[to] = true
	return cells

## Quién podría atacar a la unidad en su próximo turno si estuviera en esa casilla.
func who_reaches(unit: Unit, at: Vector2i) -> Array[Unit]:
	var back := unit.cell
	unit.cell = at
	var result: Array[Unit] = []
	for foe in units:
		if foe.is_alive() and foe.team != unit.team and reachable(foe).keys().any(func(from: Vector2i) -> bool:
				return foe.abilities.any(in_reach.bind(from, at))):
			result.append(foe)
	unit.cell = back
	return result

# --- Órdenes ---

func apply(command: Dictionary) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if winner != -1:
		return events
	match command.get("type", ""):
		"move": _move(command, events)
		"undo_move": _undo_move(command, events)
		"ability": _ability(command, events)
		"end_turn":
			if command.get("team", -1) == current_team:
				_end_turn(events)
	return events

func _move(command: Dictionary, events: Array[Dictionary]) -> void:
	var u := unit_by_id(command.get("unit", ""))
	if u == null or not u.is_alive() or u.team != current_team or u.moved:
		return
	var path := path_to(u, command.get("to", u.cell))
	if path.is_empty():
		return
	events.append({"type": "move", "unit": u.id, "from": u.cell, "path": path})
	u.move_origin = u.cell
	u.cell = path[-1]
	u.moved = true

func can_undo_move(u: Unit) -> bool:
	return winner == -1 and u.is_alive() and u.team == current_team and u.moved and u.move_origin != Vector2i(-1, -1)

func _undo_move(command: Dictionary, events: Array[Dictionary]) -> void:
	var u := unit_by_id(command.get("unit", ""))
	if u == null or not can_undo_move(u):
		return
	events.append({"type": "undo_move", "unit": u.id, "from": u.cell, "to": u.move_origin})
	u.cell = u.move_origin
	u.moved = false
	u.move_origin = Vector2i(-1, -1)

func _ability(command: Dictionary, events: Array[Dictionary]) -> void:
	var u := unit_by_id(command.get("unit", ""))
	var ability_id: String = command.get("ability", "")
	var target: Vector2i = command.get("target", Vector2i(-1, -1))
	if u == null or not targets(u, ability_id).has(target):
		return
	var a := GameData.ability(ability_id)
	u.acted = true
	for other in units:
		other.move_origin = Vector2i(-1, -1)
	u.energy -= int(a.energy)
	if u.team == 0:
		for path: String in a.get("forge", {}):
			forge_points[path] = forge_points.get(path, 0) + int(a.forge[path])
	if int(a.cooldown) > 0:
		u.cooldowns[ability_id] = int(a.cooldown) + 1
	match a.kind:
		"heal":
			var amount := mini(int(a.heal), u.max_hp - u.hp)
			u.hp += amount
			events.append({"type": "heal", "unit": u.id, "amount": amount, "hp": u.hp})
		"flip":
			tables.erase(target)
			cover[target] = true
			events.append({"type": "flip", "unit": u.id, "cell": target})
		"attack":
			_attack(u, unit_at(target), ability_id, a, events)
	_check_winner(events)

func _attack(u: Unit, target: Unit, ability_id: String, a: Dictionary, events: Array[Dictionary]) -> void:
	var covered: bool = a.get("ranged", false) and has_cover(u, target)
	var roll := rng.randi_range(1, 100)
	var result := "pleno"
	var factor := 1.0
	if roll <= (GRAZE_MAX_COVER if covered else GRAZE_MAX):
		result = "roce"
		factor = 0.5
	elif roll >= CRIT_MIN:
		result = "critico"
		factor = 1.5
	var damage := maxi(1, roundi(attack_damage(u, ability_id) * factor))
	target.hp = maxi(0, target.hp - damage)
	events.append({"type": "attack", "unit": u.id, "target": target.id, "ability": ability_id,
		"result": result, "covered": covered, "damage": damage, "hp": target.hp})
	if not target.is_alive():
		events.append({"type": "death", "unit": target.id})
		return
	if result == "critico":
		var part := "brazo" if rng.randi_range(0, 1) == 0 else "pierna"
		if not target.wounds.has(part):
			target.wounds[part] = true
			events.append({"type": "wound", "unit": target.id, "part": part})
	if a.has("push"):
		_push(target, u.cell, int(a.push), events)

func _push(target: Unit, attacker_cell: Vector2i, steps: int, events: Array[Dictionary]) -> void:
	var from := target.cell
	var result := push_result(target, attacker_cell, steps)
	target.cell = result.to
	if target.cell != from:
		events.append({"type": "push", "unit": target.id, "from": from, "to": target.cell})
	if result.hits:
		_collide(target, events)
		if result.other != null:
			_collide(result.other, events)

func _collide(u: Unit, events: Array[Dictionary]) -> void:
	u.hp = maxi(0, u.hp - COLLISION_DAMAGE)
	events.append({"type": "collide", "unit": u.id, "damage": COLLISION_DAMAGE, "hp": u.hp})
	if not u.is_alive():
		events.append({"type": "death", "unit": u.id})

func _end_turn(events: Array[Dictionary]) -> void:
	current_team = 1 - current_team
	if current_team == 0:
		round_number += 1
	for u in units:
		if u.team != current_team:
			continue
		u.moved = false
		u.move_origin = Vector2i(-1, -1)
		u.acted = false
		u.energy = mini(u.max_energy, u.energy + u.energy_regen)
		for id: String in u.cooldowns:
			u.cooldowns[id] = maxi(0, u.cooldowns[id] - 1)
	events.append({"type": "turn", "team": current_team, "round": round_number})

func _check_winner(events: Array[Dictionary]) -> void:
	for team in 2:
		if not units.any(func(u: Unit) -> bool: return u.team == team and u.is_alive()):
			winner = 1 - team
			events.append({"type": "win", "team": winner})
			return

## Resumen comparable del estado, para pruebas y futuro online.
func snapshot() -> Array:
	var state: Array = [current_team, round_number, winner, rng.state, tables.keys(), cover.keys()]
	for u in units:
		state.append([u.id, u.cell, u.hp, u.energy, u.cooldowns.duplicate(), u.wounds.duplicate(), u.moved, u.acted])
	return state
