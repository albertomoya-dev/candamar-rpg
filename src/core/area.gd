class_name Area
extends RefCounted
## Un lugar explorable: mapa, colisiones, rutas y con qué se puede interactuar.

const HALF_BODY := 0.3
const MAX_STEP := 0.2
const REACH := 1.6
const OUTDOOR_SOLID := "TRWOX"  # árbol, casa, agua, roble y trastos
const INDOOR_SOLID := "#TZC"  # Z cama, C barril; A, B, J y P los usan los combates

var id: String
var data: Dictionary
var rows: Array
var size: Vector2i
var outdoor: bool
var floor_kind := "madera"
var npcs: Array[Dictionary] = []  # {name, look, cell, ...}
var foes: Array[Dictionary] = []
var objects: Array[Dictionary] = []
var marks: Dictionary = {}  # casilla -> señal que ha dejado la historia
var blocked: Dictionary = {}  # casillas que tapa algo que no siempre está
var exits: Dictionary = {}  # casilla -> {to, at}
var _astar := AStarGrid2D.new()

static func open(area_id: String, state: GameState) -> Area:
	var a := Area.new()
	a.id = area_id
	a.data = GameData.table("areas")[area_id]
	a.outdoor = a.data.outdoor
	var battle: Dictionary = {}
	if a.data.has("battle"):
		battle = GameData.table("battles")[a.data.battle]
	a.floor_kind = battle.get("floor", "madera")
	if a.data.get("map") is String:  # los que hace tools/arte/fino van en su propio archivo
		var made := GameData.table(a.data.map)
		a.rows = made.map
		for block: Dictionary in made.blocks:
			if state.matches(block):
				for pair: Array in block.cells:
					a.blocked[to_cell(pair)] = true
	else:
		a.rows = battle.get("map", a.data.get("map", []))
	a.size = Vector2i(str(a.rows[0]).length(), a.rows.size())
	for exit: Dictionary in a.data.exits:
		a.exits[to_cell(exit.cell)] = {"to": exit.to, "at": to_cell(exit.at)}
	for npc: Dictionary in a.data.get("npcs", []):
		if state.matches(npc):
			a.npcs.append(npc.merged({"cell": to_cell(npc.cell)}, true))
	for object: Dictionary in a.data.get("objects", []):
		if state.matches(object):
			a.objects.append(object.merged({"cell": to_cell(object.cell)}, true))
	for mark: Dictionary in a.data.get("marks", []):
		if state.matches(mark):
			for pair: Array in mark.cells:
				a.marks[to_cell(pair)] = mark.kind
	if not battle.is_empty() and state.matches({"unless": a.data.cleared}):
		for y in a.size.y:
			for x in a.size.x:
				if battle.enemies.has(a.symbol(Vector2i(x, y))):
					a.foes.append({"look": battle.enemies[a.symbol(Vector2i(x, y))], "cell": Vector2i(x, y)})
	a._astar.region = Rect2i(Vector2i.ZERO, a.size)
	a._astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	a._astar.update()
	for y in a.size.y:
		for x in a.size.x:
			a._astar.set_point_solid(Vector2i(x, y), a.is_solid(Vector2i(x, y)))
	return a

static func to_cell(pair: Array) -> Vector2i:
	return Vector2i(int(pair[0]), int(pair[1]))

func symbol(c: Vector2i) -> String:
	if c.x < 0 or c.y < 0 or c.x >= size.x or c.y >= size.y:
		return ""
	return str(rows[c.y])[c.x]

func is_solid(c: Vector2i) -> bool:
	var s := symbol(c)
	if s == "":
		return true
	if exits.has(c):
		return false
	if blocked.has(c):
		return true
	for who in npcs + foes:
		if who.cell == c:
			return true
	return (OUTDOOR_SOLID if outdoor else INDOOR_SOLID).contains(s)

## Avanza resbalando por las paredes. Divide los pasos grandes para no atravesarlas.
func move(pos: Vector2, delta: Vector2) -> Vector2:
	pos = free_spot(pos)  # una ruta puede haberlo dejado rozando una esquina
	var steps := maxi(1, ceili(delta.length() / MAX_STEP))
	for i in steps:
		var step := delta / steps
		if _fits(pos + Vector2(step.x, 0)):
			pos.x += step.x
		if _fits(pos + Vector2(0, step.y)):
			pos.y += step.y
	return pos

## La misma posición si se cabe en ella; si no, el centro de la casilla libre más cercana.
func free_spot(pos: Vector2) -> Vector2:
	if _fits(pos):
		return pos
	var best := pos
	var best_distance := INF
	for y in size.y:
		for x in size.x:
			var c := Vector2i(x, y)
			var center := Vector2(c) + Vector2(0.5, 0.5)
			if not is_solid(c) and not exits.has(c) and pos.distance_to(center) < best_distance:
				best = center
				best_distance = pos.distance_to(center)
	return best

func _fits(pos: Vector2) -> bool:
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		if is_solid(Vector2i((pos + corner * HALF_BODY).floor())):
			return false
	return true

## Ruta de casillas sin incluir la inicial. Vacía si no se puede llegar.
func path(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if not _astar.is_in_boundsv(from) or not _astar.is_in_boundsv(to):
		return result
	result.assign(_astar.get_id_path(from, to))
	result.pop_front()
	return result

## Quita las esquinas que sobran de una ruta: en campo abierto se va en línea recta.
func straighten(from: Vector2, steps: Array[Vector2i]) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var at := from
	var i := 0
	while i < steps.size():
		var last := steps.size() - 1
		while last > i and not _clear(at, steps[last]):
			last -= 1
		result.append(steps[last])
		at = Vector2(steps[last]) + Vector2(0.5, 0.5)
		i = last + 1
	return result

func _clear(from: Vector2, to: Vector2i) -> bool:
	var end := Vector2(to) + Vector2(0.5, 0.5)
	var parts := maxi(1, ceili(from.distance_to(end) / MAX_STEP))
	for k in range(1, parts + 1):
		var at := from.lerp(end, float(k) / parts)
		if not _fits(at) or (exits.has(Vector2i(at.floor())) and Vector2i(at.floor()) != to):
			return false
	return true

## Ruta hasta la mejor casilla libre junto a algo sólido. Al aire libre, a la gente se le llega de lado, porque de frente
## uno taparía al otro; y a las cosas, por cualquiera de sus casillas menos por detrás, donde no se vería al personaje.
func path_beside(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var thing := interactable_at(to)
	var someone := npcs.has(thing)
	var spots: Array[Vector2i] = [to]
	if someone:
		spots = [thing.cell]
	elif not thing.is_empty():
		spots = _spots(thing)
	var best: Array[Vector2i] = []
	var best_cost := INF
	for spot in spots:
		for d in Battle.DIRS:
			var c := spot + d
			if c in spots or exits.has(c):
				continue
			if c == from:
				return []
			var cost := 0
			if outdoor:
				cost = (4 if d.x == 0 else 0) if someone else (30 if d == Vector2i.UP else 0)
			var candidate := path(from, c)
			if not candidate.is_empty() and candidate.size() + cost < best_cost:
				best = candidate
				best_cost = candidate.size() + cost
	return best

func interactable_at(c: Vector2i) -> Dictionary:
	for thing in npcs + objects:
		if c in _spots(thing):
			return thing
	return {}

## Casillas que ocupa: las cosas grandes tienen varias.
static func _spots(thing: Dictionary) -> Array[Vector2i]:
	var result: Array[Vector2i] = [thing.cell]
	for pair: Array in thing.get("spots", []):
		result.append(to_cell(pair))
	return result

## Lo más cercano con lo que se puede interactuar desde una posición.
func interactable_near(pos: Vector2) -> Dictionary:
	var best := {}
	var best_distance := REACH
	for thing in npcs + objects:
		for spot in _spots(thing):
			var d := pos.distance_to(Vector2(spot) + Vector2(0.5, 0.5))
			if d < best_distance:
				best_distance = d
				best = thing
	return best

func starts_encounter(c: Vector2i) -> bool:
	return not foes.is_empty() and c.x >= int(data.trigger_x)
