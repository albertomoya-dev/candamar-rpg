class_name EnemyAI
extends RefCounted
## Decide la siguiente orden del bando que tiene el turno. No guarda estado.

const HEAL_BELOW := 0.4
const SAFE_DISTANCE := 4

static func next_command(battle: Battle) -> Dictionary:
	for u in battle.units:
		if u.is_alive() and u.team == battle.current_team:
			var command := _for_unit(battle, u)
			if not command.is_empty():
				return command
	return {"type": "end_turn", "team": battle.current_team}

static func _for_unit(battle: Battle, u: Unit) -> Dictionary:
	if u.acted:
		return {}
	if u.hp < u.max_hp * HEAL_BELOW:
		for id in u.abilities:
			if GameData.ability(id).kind == "heal" and battle.can_use(u, id):
				return {"type": "ability", "unit": u.id, "ability": id, "target": u.cell}
	var cells: Dictionary = {u.cell: 0} if u.moved else battle.reachable(u)
	var best := {}
	var best_score := -INF
	for c: Vector2i in cells:
		for id in u.abilities:
			var a := GameData.ability(id)
			if a.kind != "attack":
				continue
			for target in battle.targets_from(u, id, c):
				var score: float = _score(battle, u, id, a, c, target) - cells[c] * 0.01
				if score > best_score:
					best_score = score
					best = {"cell": c, "ability": id, "target": target}
	if not best.is_empty():
		if best.cell != u.cell:
			return {"type": "move", "unit": u.id, "to": best.cell}
		return {"type": "ability", "unit": u.id, "ability": best.ability, "target": best.target}
	return {} if u.moved else _approach(battle, u, cells)

static func _score(battle: Battle, u: Unit, id: String, a: Dictionary, from: Vector2i, target: Vector2i) -> float:
	var damage := float(battle.attack_damage(u, id))
	var score := damage
	if damage >= battle.unit_at(target).hp:
		score += 10.0
	if a.get("ranged", false):
		if battle.has_cover_from(from, target):
			score *= 0.7
		score += minf(Battle.distance(from, target), SAFE_DISTANCE) * 0.3
	return score

static func _approach(battle: Battle, u: Unit, cells: Dictionary) -> Dictionary:
	var best := u.cell
	var best_distance := INF
	for foe in battle.units:
		if foe.team == u.team or not foe.is_alive():
			continue
		var distances := battle.walk_distances(foe.cell)
		for c: Vector2i in cells:
			var d: float = distances.get(c, INF)
			if d < best_distance or (d == best_distance and c == u.cell):
				best_distance = d
				best = c
	return {} if best == u.cell else {"type": "move", "unit": u.id, "to": best}
