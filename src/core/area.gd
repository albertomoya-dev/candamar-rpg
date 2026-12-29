class_name Area
extends RefCounted
## Un lugar explorable: mapa, colisiones, rutas y con qué se puede interactuar.

const HALF_BODY := 0.3
const MAX_STEP := 0.2
const REACH := 1.6
const OUTDOOR_SOLID := "TRHWO"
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
	for who in npcs + foes:
		if who.cell == c:
			return true
	return (OUTDOOR_SOLID if outdoor else INDOOR_SOLID).contains(s)

## Avanza resbalando por las paredes. Divide los pasos grandes para no atravesarlas.
func move(pos: Vector2, delta: Vector2) -> Vector2:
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

## Ruta hasta la casilla libre más cercana junto a algo sólido.
func path_beside(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var best: Array[Vector2i] = []
	for d in Battle.DIRS:
		if to + d == from:
			return []
		if exits.has(to + d):
			continue
		var candidate := path(from, to + d)
		if not candidate.is_empty() and (best.is_empty() or candidate.size() < best.size()):
			best = candidate
	return best

func interactable_at(c: Vector2i) -> Dictionary:
	for thing in npcs + objects:
		if thing.cell == c:
			return thing
	return {}

## Lo más cercano con lo que se puede interactuar desde una posición.
func interactable_near(pos: Vector2) -> Dictionary:
	var best := {}
	var best_distance := REACH
	for thing in npcs + objects:
		var d := pos.distance_to(Vector2(thing.cell) + Vector2(0.5, 0.5))
		if d < best_distance:
			best_distance = d
			best = thing
	return best

func starts_encounter(c: Vector2i) -> bool:
	return not foes.is_empty() and c.x >= int(data.trigger_x)
