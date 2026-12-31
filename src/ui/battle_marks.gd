class_name BattleMarks
extends RefCounted
## Lo que se pinta sobre el suelo del combate: alcance, camino, objetivos y aros.

const ALLY := Color("9db8d6")
const FOE := Color("d9594a")
const CHOICE := Color("ffb04a")
const BONE := Color("efe6d2")
# Estos dos no se oscurecen con la luz: están en la lista GLOW de luz.gdshader.
const RING_NOW := Color8(240, 197, 92)
const RING_FOE := Color8(226, 88, 70)

var view: BattleView

func _init(battle_view: BattleView) -> void:
	view = battle_view

func _box(c: Vector2i) -> Rect2:
	return Rect2(view.stage.origin + Vector2(c) * Stage.CELL, Stage.CELL)

## En el suelo, debajo de todos y bajo la luz.
func ground(on: CanvasItem) -> void:
	var battle := view.battle
	if battle == null:
		return
	for y in battle.size.y:
		for x in battle.size.x:
			if not battle.walls.has(Vector2i(x, y)):
				on.draw_rect(Rect2(_box(Vector2i(x, y)).position, Vector2.ONE), Color(0.9, 0.85, 0.75, 0.30))
	if view.can_act():
		_options(on)
	for u in battle.units:
		if view.shown[u.id].alive:
			var at := view.actor(u.id).position.round()
			if u.team == 1:
				_ring(on, at, RING_NOW if u.id == view.acting else RING_FOE, true)
			else:
				_ring(on, at, RING_NOW if u.id == view.acting else ALLY, false)

func _options(on: CanvasItem) -> void:
	var u := view.player()
	var battle := view.battle
	if view.selected != "":
		var kind: String = GameData.ability(view.selected).kind
		var cells := {}
		for y in battle.size.y:
			for x in battle.size.x:
				var c := Vector2i(x, y)
				if not battle.walls.has(c) and (battle.in_reach(view.selected, u.cell, c) if kind == "attack" else Battle.distance(u.cell, c) == (0 if kind == "heal" else 1)):
					cells[c] = true
		_zone(on, cells, CHOICE)
	elif view.pointed_foe() != null:
		_zone(on, view.threat, FOE)
	elif not u.moved:
		var cells := battle.reachable(u)
		_zone(on, cells, ALLY)
		if cells.has(view.hover) and view.hover != u.cell:
			for c in battle.path_to(u, view.hover):
				var middle := _box(c).get_center().round()
				on.draw_rect(Rect2(middle - Vector2(2, 1), Vector2(4, 2)), Color(ALLY.lightened(0.4), 0.9))

## Por encima de la luz, para que se lea también a oscuras.
func over(on: CanvasItem) -> void:
	var battle := view.battle
	if battle == null or not view.can_act():
		return
	var pulse := 0.85 + 0.15 * sin(Time.get_ticks_msec() / 160.0)
	var id := view.selected if view.selected != "" else "tajo"
	var targets := battle.targets(view.player(), id)
	var foe := view.pointed_foe()
	if view.selected == "" and view.is_move_option(view.hover):
		_corners(on, _box(view.hover), ALLY.lightened(0.4), 8)
		var reach := view.reach_from(view.hover)
		for ability: String in reach:
			for c: Vector2i in reach[ability]:
				_corners(on, _box(c), Color(CHOICE, pulse), 8)
		return
	for c in targets:
		_corners(on, _box(c), Color(CHOICE.lightened(0.2) if view.selected != "" else FOE.lightened(0.15), pulse), 8)
	if foe != null:
		if not targets.has(foe.cell):
			_corners(on, _box(foe.cell), BONE, 8)
		elif GameData.ability(id).has("push"):
			_push(on, foe, battle.push_result(foe, view.player().cell, int(GameData.ability(id).push)))

## Silueta donde caería el empujado y marca del choque.
func _push(on: CanvasItem, foe: Unit, result: Dictionary) -> void:
	var from := view.stage.foot(Vector2(foe.cell))
	var to := view.stage.foot(Vector2(result.to))
	var way := Vector2((foe.cell - view.player().cell).sign())
	if result.to != foe.cell:
		var actor := view.actor(foe.id)
		on.draw_set_transform(to.round(), 0.0, Vector2(-1 if actor.look == Actor.Look.LEFT else 1, 1))
		actor.paint(on, Color(1.0, 0.86, 0.62, 0.45))
		on.draw_set_transform(Vector2.ZERO)
		_corners(on, _box(result.to), Color(CHOICE, 0.7), 5)
	for i in range(3, int(from.distance_to(to) / 6.0)):  # estela de puntos
		on.draw_rect(Rect2((from + way * i * 6.0).round() - Vector2.ONE, Vector2(2, 2)), Color(CHOICE, 0.8))
	if result.hits:
		var hit := (to + way * Stage.CELL * 0.5 - Vector2(0, 8)).round()
		for k in range(-5, 6):  # un aspa con borde oscuro
			for side: int in [1, -1]:
				on.draw_rect(Rect2(hit + Vector2(k, k * side) - Vector2(1, 1), Vector2(4, 4)), Color("120e16"))
		for k in range(-5, 6):
			for side: int in [1, -1]:
				on.draw_rect(Rect2(hit + Vector2(k, k * side), Vector2(2, 2)), CHOICE.lightened(0.25))

## Una zona: relleno suave y línea solo en el borde.
func _zone(on: CanvasItem, cells: Dictionary, color: Color) -> void:
	for c: Vector2i in cells:
		var box := _box(c)
		on.draw_rect(box, Color(color, 0.25))
		for side: Array in [[Vector2i.UP, Rect2(box.position, Vector2(box.size.x, 1))], [Vector2i.DOWN, Rect2(box.position + Vector2(0, box.size.y - 1), Vector2(box.size.x, 1))],
				[Vector2i.LEFT, Rect2(box.position, Vector2(1, box.size.y))], [Vector2i.RIGHT, Rect2(box.position + Vector2(box.size.x - 1, 0), Vector2(1, box.size.y))]]:
			if not cells.has(c + side[0]):
				on.draw_rect(side[1], Color(color.lightened(0.25), 0.9))

static func _corners(on: CanvasItem, box: Rect2, color: Color, long: int) -> void:
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		var at := box.position + corner * (box.size - Vector2(2, 2))
		on.draw_rect(Rect2(at - Vector2(corner.x * (long - 2), 0), Vector2(long, 2)), color)
		on.draw_rect(Rect2(at - Vector2(0, corner.y * (long - 3)), Vector2(2, long - 1)), color)

## Aro de dos píxeles. El de los enemigos lleva cuatro puntas, para no depender del color.
static func _ring(on: CanvasItem, at: Vector2, color: Color, spikes: bool) -> void:
	for i in 96:
		var turn := TAU * i / 96.0
		on.draw_rect(Rect2((at + Vector2(cos(turn) * 13.0, sin(turn) * 6.0)).round(), Vector2(2, 1)), color)
		on.draw_rect(Rect2((at + Vector2(cos(turn) * 12.0, sin(turn) * 5.2)).round(), Vector2(2, 1)), color)
	if spikes:
		for k in 3:
			for side: int in [-1, 1]:
				on.draw_rect(Rect2(at + Vector2(side * (14 + k) + (1 if side > 0 else 0), -2 + k * 0), Vector2(1, 5 - k * 2)).abs(), color)
				on.draw_rect(Rect2(at + Vector2(-2 + k, side * (7 + k)), Vector2(5 - k * 2, 1)), color)
