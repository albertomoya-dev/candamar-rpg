class_name BattleView
extends Node2D
## Enseña un Battle, traduce la entrada a órdenes y anima los eventos.
## No contiene reglas de combate.

signal finished

const RESULT_TEXT := {"roce": "roce", "pleno": "golpe pleno", "critico": "¡CRÍTICO!"}
const WOUND_TEXT := {"brazo": "Brazo herido: pega un cuarto menos.", "pierna": "Pierna herida: se mueve 2 casillas menos."}
const ALLY := Color("9db8d6")
const FOE := Color("d9594a")
const CHOICE := Color("ffb04a")
const STEP := 0.17  # segundos por casilla al andar

var battle: Battle
var busy := false
var speed := 1.0:
	set(value):
		speed = value
		stage.speed = value
var selected := ""
var hover := Vector2i(-1, -1)
var hover_ability := ""
var acting := ""  # a quién le toca, para señalarlo
var _way := Vector2.ZERO  # hacia dónde iba el último golpe
var shown: Dictionary = {}  # id -> {pos, hp, alive, actor}

var stage := Stage.new()
var bars := Node2D.new()
var strip := Control.new()
var pips := Control.new()
var log_box: RichTextLabel
var hint: Label
var bar: HBoxContainer
var end_button: Button
var undo_button: Button
var info: Panel
var info_title: Label
var info_text: Label
var banner: TextureRect
var banner_text: Label
var overlay: ColorRect
var overlay_title: Label

func _ready() -> void:
	_build_ui()

## from es la posición exacta desde la que llega el jugador, en casillas.
func start(new_battle: Battle, from: Vector2) -> void:
	battle = new_battle
	busy = true
	selected = ""
	hover_ability = ""
	hover = Vector2i(-1, -1)
	shown.clear()
	stage.open(battle.id, battle.size, battle.walls.keys(), battle.tables.keys())
	for u in battle.units:
		var actor := stage.add_actor(u.kind, Vector2(u.cell))
		shown[u.id] = {"pos": Vector2(u.cell), "hp": u.hp, "alive": true, "actor": actor}
	for u in battle.units:
		var other := _nearest_foe(u)
		(shown[u.id].actor as Actor).face(Vector2(other.cell - u.cell))
	acting = player().id
	log_box.clear()
	_log(GameData.table("battles")[battle.id].intro, "e8c872")
	overlay.hide()
	banner.hide()
	_place(player().id, from)
	_refresh()
	await _slide(player().id, Vector2(player().cell), STEP)
	_actor(player().id).face(Vector2(_nearest_foe(player()).cell - player().cell))
	if battle.current_team == 1:
		_log("¡Te han sorprendido! El enemigo actúa primero.", "e06070")
		_announce("¡Emboscada!")
		await _enemy_turn()
	else:
		_announce("Tu turno")
	busy = false
	_refresh()
	_check_end()

func player() -> Unit:
	return battle.units[0]

func can_act() -> bool:
	return battle != null and not busy and battle.winner == -1 and battle.current_team == 0

func _actor(id: String) -> Actor:
	return shown[id].actor

func _nearest_foe(u: Unit) -> Unit:
	var best: Unit = null
	for other in battle.units:
		if other.team != u.team and other.is_alive() and (best == null or Battle.distance(u.cell, other.cell) < Battle.distance(u.cell, best.cell)):
			best = other
	return best if best != null else u

# --- Entrada ---

func cell_center(c: Vector2i) -> Vector2:
	return stage.cell_center(c)

func _unhandled_input(event: InputEvent) -> void:
	if not visible or battle == null or overlay.visible:
		return
	if event is InputEventMouse:
		var cell := stage.cell_at((make_input_local(event) as InputEventMouse).position)
		if event is InputEventMouseMotion:
			hover = cell
			_refresh_hint()
		elif event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_LEFT:
				click_cell(cell)
			elif event.button_index == MOUSE_BUTTON_RIGHT:
				if selected != "":
					_select("")
				else:
					undo_move()
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode >= KEY_1 and event.keycode <= KEY_6:
			choose_ability(player().abilities[event.keycode - KEY_1])
		elif event.keycode == KEY_SPACE:
			end_turn()
		elif event.keycode == KEY_Z:
			undo_move()
		elif event.keycode == KEY_ESCAPE:
			_select("")

func click_cell(cell: Vector2i) -> void:
	if not can_act():
		return
	if selected != "":
		if battle.targets(player(), selected).has(cell):
			var ability := selected
			selected = ""
			await _send({"type": "ability", "unit": player().id, "ability": ability, "target": cell})
		else:
			_select("")
	elif battle.targets(player(), "tajo").has(cell):
		await _send({"type": "ability", "unit": player().id, "ability": "tajo", "target": cell})
	elif not player().moved and battle.reachable(player()).has(cell):
		await _send({"type": "move", "unit": player().id, "to": cell})

func choose_ability(id: String) -> void:
	if not can_act() or not battle.can_use(player(), id):
		return
	if GameData.ability(id).kind == "heal":
		await _send({"type": "ability", "unit": player().id, "ability": id, "target": player().cell})
	else:
		_select("" if selected == id else id)

func end_turn() -> void:
	if can_act():
		selected = ""
		await _send({"type": "end_turn", "team": 0})

func undo_move() -> void:
	if can_act() and battle.can_undo_move(player()):
		selected = ""
		await _send({"type": "undo_move", "unit": player().id})

## A quién alcanzaría cada ataque disponible si se moviera a esa casilla.
func reach_from(c: Vector2i) -> Dictionary:
	var result := {}
	for id in player().abilities:
		if GameData.ability(id).kind == "attack":
			var cells := battle.targets_from(player(), id, c)
			if not cells.is_empty():
				result[id] = cells
	return result

func _is_move_option(c: Vector2i) -> bool:
	return can_act() and selected == "" and not player().moved and c != player().cell and battle.reachable(player()).has(c)

func _select(id: String) -> void:
	selected = id
	_refresh()

## Aplica la orden, anima el resultado y, si toca, juega el turno enemigo.
func _send(command: Dictionary) -> void:
	busy = true
	_refresh()
	await _play(battle.apply(command))
	await _enemy_turn()
	busy = false
	_refresh()
	_check_end()

func _enemy_turn() -> void:
	while battle.winner == -1 and battle.current_team == 1:
		var command := EnemyAI.next_command(battle)
		if command.has("unit") and command.unit != acting:
			acting = command.unit
			await _wait(0.22)
		await _play(battle.apply(command))
	acting = player().id

func _check_end() -> void:
	if battle.winner != -1:
		overlay_title.text = "Victoria" if battle.winner == 0 else "Has caído"
		overlay.modulate.a = 0.0
		overlay.show()
		create_tween().tween_property(overlay, "modulate:a", 1.0, 0.5 / speed)

# --- Animación de eventos ---

func _play(events: Array[Dictionary]) -> void:
	for e in events:
		match e.type:
			"move":
				for c: Vector2i in e.path:
					await _slide(e.unit, Vector2(c), STEP)
				_settle(e.unit)
			"undo_move":
				await _slide(e.unit, Vector2(e.to), 0.14)
				_settle(e.unit)
			"push":
				await _shove(e)
			"attack":
				await _animate_attack(e)
			"collide":
				await _animate_collision(e)
			"wound":
				_float_text(e.unit, "Herida: %s" % e.part, Color("ff8a78"), 22, 24)
				stage.fx.blood(_actor(e.unit).position, Vector2.ZERO, 14, _blood(e.unit))
				_log("%s queda con la herida en: %s." % [_name(e.unit), e.part], "e06070")
				await _wait(0.4)
			"heal":
				await _animate_heal(e)
			"flip":
				await _animate_flip(e)
			"death":
				await _animate_death(e.unit)
			"turn":
				_log("Ronda %d: tu turno" % e.round if e.team == 0 else "Turno enemigo", "e8c872")
				_announce("Tu turno" if e.team == 0 else "Turno enemigo")
				await _wait(0.35)
		_refresh()

func _animate_attack(e: Dictionary) -> void:
	var ability := GameData.ability(e.ability)
	var me := _actor(e.unit)
	var foe := _actor(e.target)
	var toward := foe.position - me.position
	me.face(toward)
	foe.face(-toward)
	var glow: Stage.Glow = null
	if ability.gesture == "hoja":
		glow = await _charge(me)
	me.play(ability.gesture)
	var lunge := Vector2.ZERO if ability.get("ranged", false) or ability.effect == "brote" else toward.normalized() * minf(4.0, toward.length() * 0.3) + Vector2(0, 1)  # el que pega queda delante
	var home := me.position
	if lunge != Vector2.ZERO:
		create_tween().tween_property(me, "position", home + lunge, me.until_hit() / speed).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await _wait(me.until_hit())
	match ability.effect:
		"piedra", "flecha", "media_luna":
			await stage.fx.fly(ability.effect, me.position + toward.normalized() * 10.0, foe.position, 22.0, 0.06 + toward.length() / (430.0 if ability.effect == "flecha" else 330.0))
		"brote":
			stage.shake(0.12)
			stage.fx.flash("brote", foe.position + Vector2(0, 5), 5, 0.62, false)
			stage.fx.dust(foe.position, 12)
			await _wait(0.13)
	_impact(e, me, foe, toward.normalized(), ability)
	if glow != null:
		stage.dim(glow)
		stage.glow(foe.position - Vector2(0, 16), 120.0, 1.3, "runas", 0.5)
		stage.fx.sparks(foe.position, 22.0, 26, Effects.RUNES)
	_log("%s usa %s contra %s: %s%s, %d de daño." % [_name(e.unit), ability.name, _name(e.target),
		RESULT_TEXT[e.result], " (cubierto)" if e.covered else "", e.damage])
	await _wait(0.16)
	if lunge != Vector2.ZERO:
		create_tween().tween_property(me, "position", home, 0.16 / speed)
	await _wait(0.34)
	me.position = home

## Lo que se ve y se siente cuando el golpe llega.
func _impact(e: Dictionary, me: Actor, foe: Actor, way: Vector2, ability: Dictionary) -> void:
	shown[e.target].hp = e.hp
	_refresh_hint()
	var text := str(e.damage)
	_way = way
	foe.nudge = way * {"roce": 5.0, "critico": 10.0}.get(e.result, 7.0)
	match e.result:
		"roce":
			foe.play("esquivar")
			stage.fx.sparks(foe.position + way * -6.0, 20.0, 5)
			_float_text(e.target, text, Color("c4bec8"), 26)
			_float_text(e.target, "roce", Color("a8a2b0"), 17, 26)
		"critico":
			foe.play("herido")
			foe.flash = 1.0
			stage.freeze(0.13)
			stage.shake(0.26)
			stage.fx.blood(foe.position, way, 34, _blood(e.target))
			stage.fx.flash("impacto", foe.position - Vector2(0, 10), 3, 0.16, true)
			_float_text(e.target, text, Color("ffd84a"), 46)
			_float_text(e.target, "¡Crítico!", Color("ffd84a"), 22, 40)
		_:
			foe.play("herido")
			foe.flash = 1.0
			stage.freeze(0.07)
			stage.shake(0.12 if ability.effect != "golpe" else 0.18)
			stage.fx.blood(foe.position, way, 7 if ability.effect == "golpe" else 16, _blood(e.target))
			_float_text(e.target, text, Color("f4ecd4"), 34)
	if ability.effect == "golpe":
		stage.fx.dust(foe.position, 12, way)
		stage.fx.flash("impacto", foe.position - Vector2(0, 12), 3, 0.14, true)
	if e.covered:
		stage.fx.splinters(foe.position - way * 14.0, 8)

## El hechizo guardado en el arma despierta: la hoja brilla y las motas acuden.
func _charge(me: Actor) -> Stage.Glow:
	me.play("cargar")
	var glow := stage.glow(me.position - Vector2(0, 22), 30.0, 0.5, "runas")
	stage.fx.motes(me.position, 26, Effects.RUNES, me.position - Vector2(0, 30))
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		glow.radius = lerpf(30.0, 96.0, t)
		glow.power = lerpf(0.4, 1.0, t), 0.0, 1.0, 0.55 / speed)
	await tween.finished
	return glow

func _shove(e: Dictionary) -> void:
	var actor := _actor(e.unit)
	var way := (Vector2(e.to) - Vector2(e.from)).normalized()
	actor.play("herido")
	for i in 3:
		stage.fx.dust(actor.position, 5, -way)
		await _glide(e.unit, Vector2(e.from).lerp(Vector2(e.to), (i + 1) / 3.0), 0.05 * Vector2(e.to - e.from).length())
	actor.play("herido")

func _animate_collision(e: Dictionary) -> void:
	var actor := _actor(e.unit)
	shown[e.unit].hp = e.hp
	_refresh_hint()
	actor.play("herido")
	actor.nudge = _way * 9.0  # se estampa y rebota
	actor.flash = 1.0
	stage.freeze(0.08)
	stage.shake(0.22)
	stage.fx.splinters(actor.position, 10)
	stage.fx.dust(actor.position, 10)
	stage.fx.flash("impacto", actor.position - Vector2(0, 14), 3, 0.15, true)
	_float_text(e.unit, str(e.damage), Color("f0a050"), 32, 0, 46)
	_float_text(e.unit, "choque", Color("f0a050"), 18, 30, 46)
	_log("%s choca y pierde %d." % [_name(e.unit), e.damage])
	await _wait(0.36)

func _animate_heal(e: Dictionary) -> void:
	var actor := _actor(e.unit)
	actor.play("aliento")
	stage.glow(actor.position - Vector2(0, 14), 80.0, 0.9, "fuego", 1.1)
	stage.fx.motes(actor.position, 18, Effects.SPARKS)
	await _wait(actor.until_hit())
	shown[e.unit].hp = e.hp
	stage.fx.motes(actor.position, 14, Effects.SPARKS)
	_float_text(e.unit, "+%d" % e.amount, Color("9fe08a"), 34)
	_log("%s recupera %d de vida." % [_name(e.unit), e.amount], "7ed687")
	await _wait(0.5)

func _animate_flip(e: Dictionary) -> void:
	var actor := _actor(e.unit)
	actor.face(stage.foot(Vector2(e.cell)) - actor.position)
	actor.play("volcar")
	_log("%s vuelca una mesa para cubrirse." % _name(e.unit))
	await _wait(actor.until_hit())
	await stage.flip_table(e.cell)
	await _wait(0.2)

func _animate_death(id: String) -> void:
	var actor := _actor(id)
	await _wait(0.12)
	actor.play("caer")
	_log("%s cae." % _name(id), "c0a0d0")
	await _wait(actor.length())
	actor.play("muerto")
	stage.fx.dust(actor.position, 9)
	stage.fx.pool(actor.position, _blood(id))
	actor.z_index = -1  # los caídos quedan apagados y debajo de los vivos
	create_tween().tween_property(actor, "modulate", Color(0.62, 0.58, 0.66), 0.5 / speed)
	shown[id].alive = false
	await _wait(0.35)

func _blood(id: String) -> String:
	return "savia" if battle.unit_by_id(id).kind in ["raigon", "raicilla"] else "sangre"

func _place(id: String, pos: Vector2) -> void:
	shown[id].pos = pos
	_actor(id).position = stage.foot(pos)

## Mueve sin andar.
func _glide(id: String, to: Vector2, seconds: float) -> void:
	var from: Vector2 = shown[id].pos
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void: _place(id, from.lerp(to, t)), 0.0, 1.0, seconds / speed)
	await tween.finished

## Anda en línea recta hasta otra casilla.
func _slide(id: String, to: Vector2, seconds: float) -> void:
	var actor := _actor(id)
	var from: Vector2 = shown[id].pos
	actor.face((to - from) * Stage.CELL)
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		var before := actor.position
		_place(id, from.lerp(to, t))
		actor.walk(before.distance_to(actor.position) * 0.6), 0.0, 1.0, seconds / speed)
	await tween.finished

## Al llegar se para y mira al enemigo más cercano.
func _settle(id: String) -> void:
	var u := battle.unit_by_id(id)
	_actor(id).stop()
	_actor(id).face(Vector2(_nearest_foe(u).cell - u.cell))

## Cifra o aviso sobre la cabeza: aparece grande, se asienta y sube.
func _float_text(id: String, text: String, color: Color, size: int, up := 0.0, side := 0.0) -> void:
	var label := Art.label(text, size, color, true)
	label.add_theme_constant_override("outline_size", 9)
	label.add_theme_color_override("font_outline_color", Color("120e16"))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.z_index = 10
	Art.place(label, Vector2.ZERO, Vector2(200, size + 8), self)
	var actor := _actor(id)
	var head := stage.to_ui(actor.position - Vector2(0, actor.height()))
	label.position = head + Vector2(-100 + side, -size - 18 - up)
	label.pivot_offset = Vector2(100, size * 0.6)
	label.scale = Vector2(1.7, 1.7)
	var tween := create_tween()
	tween.tween_property(label, "scale", Vector2.ONE, 0.16 / speed).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(label, "position:y", label.position.y - 26, 0.95 / speed).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 0.95 / speed).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tween.tween_callback(label.queue_free)

## Paño que cruza la pantalla con el aviso. No detiene el juego.
func _announce(text: String) -> void:
	banner_text.text = text
	banner.show()
	banner.modulate.a = 0.0
	banner.position.x = 430
	var tween := create_tween()
	tween.tween_property(banner, "modulate:a", 1.0, 0.12 / speed)
	tween.parallel().tween_property(banner, "position:x", 460, 0.2 / speed).set_ease(Tween.EASE_OUT)
	tween.tween_interval(0.75 / speed)
	tween.tween_property(banner, "modulate:a", 0.0, 0.3 / speed)
	tween.tween_callback(banner.hide)

func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds / speed).timeout

func _name(id: String) -> String:
	return battle.unit_by_id(id).name

# --- Suelo: casillas, alcance y objetivos ---

func _box(c: Vector2i, inset := 0.0) -> Rect2:
	return Rect2(stage.origin + Vector2(c) * Stage.CELL, Stage.CELL).grow(-inset)

func _paint_ground(on: CanvasItem) -> void:
	if battle == null:
		return
	for y in battle.size.y:
		for x in battle.size.x:
			if not battle.walls.has(Vector2i(x, y)):
				on.draw_rect(Rect2(_box(Vector2i(x, y)).position, Vector2.ONE), Color(0.9, 0.85, 0.75, 0.30))
	if can_act():
		_paint_options(on)
	for u in battle.units:
		if shown[u.id].alive:
			var tint := ALLY if u.team == 0 else FOE
			_ring(on, _actor(u.id).position, 13, 6, Color(Art.GOLD, 0.95) if u.id == acting else Color(tint, 0.85))

func _paint_options(on: CanvasItem) -> void:
	var u := player()
	if selected != "":
		var a := GameData.ability(selected)
		var cells := {}
		for y in battle.size.y:
			for x in battle.size.x:
				var c := Vector2i(x, y)
				var d := Battle.distance(u.cell, c)
				if d >= int(a.min_range) and d <= int(a.range) and not battle.walls.has(c):
					cells[c] = true
		_paint_zone(on, cells, CHOICE)
	elif not u.moved:
		var cells := battle.reachable(u)
		_paint_zone(on, cells, ALLY)
		if cells.has(hover) and hover != u.cell:
			for c in battle.path_to(u, hover):
				var middle := _box(c).get_center().round()
				on.draw_rect(Rect2(middle - Vector2(2, 1), Vector2(4, 2)), Color(ALLY.lightened(0.4), 0.9))

## Marcas de objetivo: van por encima de la luz, para que se lean también a oscuras.
func _paint_marks(on: CanvasItem) -> void:
	if not can_act():
		return
	var pulse := 0.85 + 0.15 * sin(Time.get_ticks_msec() / 160.0)
	if selected != "":
		for c in battle.targets(player(), selected):
			_corners(on, _box(c), Color(CHOICE.lightened(0.2), pulse), 8)
	elif _is_move_option(hover):
		_corners(on, _box(hover), ALLY.lightened(0.4), 8)
		var reach := reach_from(hover)
		for id: String in reach:
			for c: Vector2i in reach[id]:
				_corners(on, _box(c), Color(CHOICE, pulse), 8)
	else:
		for c in battle.targets(player(), "tajo"):
			_corners(on, _box(c), Color(FOE.lightened(0.15), pulse), 8)

## Una zona: relleno suave y línea solo en el borde.
func _paint_zone(on: CanvasItem, cells: Dictionary, color: Color) -> void:
	for c: Vector2i in cells:
		var box := _box(c)
		on.draw_rect(box, Color(color, 0.16))
		for side: Array in [[Vector2i.UP, Rect2(box.position, Vector2(box.size.x, 1))], [Vector2i.DOWN, Rect2(box.position + Vector2(0, box.size.y - 1), Vector2(box.size.x, 1))],
				[Vector2i.LEFT, Rect2(box.position, Vector2(1, box.size.y))], [Vector2i.RIGHT, Rect2(box.position + Vector2(box.size.x - 1, 0), Vector2(1, box.size.y))]]:
			if not cells.has(c + side[0]):
				on.draw_rect(side[1], Color(color.lightened(0.2), 0.75))

static func _corners(on: CanvasItem, box: Rect2, color: Color, long: int) -> void:
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		var at := box.position + corner * (box.size - Vector2(2, 2))
		on.draw_rect(Rect2(at - Vector2(corner.x * (long - 2), 0), Vector2(long, 2)), color)
		on.draw_rect(Rect2(at - Vector2(0, corner.y * (long - 3)), Vector2(2, long - 1)), color)

## Aro en el suelo, píxel a píxel.
static func _ring(on: CanvasItem, at: Vector2, wide: int, deep: int, color: Color) -> void:
	at = at.round()
	var last := Vector2.INF
	for i in 48:
		var turn := TAU * i / 48.0
		var dot := (at + Vector2(cos(turn) * wide, sin(turn) * deep)).round()
		if dot != last:
			on.draw_rect(Rect2(dot, Vector2.ONE), color)
			last = dot

# --- Barras de vida, turnos y energía ---

func _process(_delta: float) -> void:
	if visible and battle != null:
		bars.queue_redraw()
		strip.queue_redraw()
		pips.queue_redraw()

## Lo que se perdería con el ataque que se está apuntando.
func _aimed_damage(u: Unit) -> int:
	var id := selected if selected != "" else "tajo"
	if u.team == 1 and u.cell == hover and can_act() and battle.targets(player(), id).has(hover):
		return battle.attack_damage(player(), id)
	return 0

func _draw_bar(on: CanvasItem, u: Unit, box: Rect2, font_size: int) -> void:
	var hp: int = shown[u.id].hp
	var tint := ALLY.darkened(0.25) if u.team == 0 else Color("b03a3e")
	on.draw_rect(box, Color("120e16"))
	var inner := box.grow(-2)
	var full := inner.size.x * hp / u.max_hp
	on.draw_rect(Rect2(inner.position, Vector2(full, inner.size.y)), tint)
	on.draw_rect(Rect2(inner.position, Vector2(full, 2)), tint.lightened(0.35))
	var loss := inner.size.x * mini(hp, _aimed_damage(u)) / u.max_hp
	if loss > 0:
		on.draw_rect(Rect2(inner.position + Vector2(full - loss, 0), Vector2(loss, inner.size.y)), Color(1, 0.9, 0.7, 0.45 + 0.35 * sin(Time.get_ticks_msec() / 130.0)))
	var text := "%d/%d" % [hp, u.max_hp]
	var base := Vector2(box.position.x, box.get_center().y + font_size * 0.32)
	on.draw_string_outline(Art.font(), base, text, HORIZONTAL_ALIGNMENT_CENTER, box.size.x, font_size, 5, Color("120e16"))
	on.draw_string(Art.font(), base, text, HORIZONTAL_ALIGNMENT_CENTER, box.size.x, font_size, Color("f4ecd4"))

## En el campo solo llevan barra los heridos, el que apuntas y el que actúa.
func _draw_bars() -> void:
	if battle == null:
		return
	for u in battle.units:
		if not shown[u.id].alive:
			continue
		if shown[u.id].hp < u.max_hp or u.cell == hover or u.id == acting:
			var actor := _actor(u.id)
			var head := stage.to_ui(actor.position - Vector2(0, actor.height()))
			_draw_bar(bars, u, Rect2((head + Vector2(-30, -18)).round(), Vector2(60, 14)), 13)

func _draw_strip() -> void:
	if battle == null:
		return
	var alive := battle.units.filter(func(u: Unit) -> bool: return shown[u.id].alive)
	var wide := 186.0
	var x := 640.0 - (alive.size() * (wide + 8) - 8) / 2.0
	for u: Unit in alive:
		var now := u.id == acting
		var card := Rect2(x, 8, wide, 58)
		strip.draw_style_box(Art.frame("ficha_activa" if now else "ficha_aliado" if u.team == 0 else "ficha_enemigo"), card)
		Actor.portrait(strip, u.kind, Rect2(card.position + Vector2(8, 8), Vector2(42, 42)))
		strip.draw_string(Art.heading_font(), card.position + Vector2(58, 25), u.name, HORIZONTAL_ALIGNMENT_LEFT, wide - 64, 17, Art.GOLD if now else Color("e9e2d6"))
		_draw_bar(strip, u, Rect2(card.position + Vector2(56, 32), Vector2(84 if not u.wounds.is_empty() else 120, 16)), 14)
		var at := card.position + Vector2(142, 28)
		for part: String in u.wounds:
			strip.draw_texture(Art.image("herida_" + part), at)
			at.x += 19
		x += wide + 8

func _draw_pips() -> void:
	if battle == null:
		return
	var u := player()
	pips.draw_string(Art.font(), Vector2(0, 14), "Energía", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("c9bfae"))
	for i in u.max_energy:
		pips.draw_texture(Art.image("energia" if i < u.energy else "energia_vacia"), Vector2(i * 22, 20))
	for data: Array in [["mover", "Moverte", u.moved, 0.0], ["actuar", "Actuar", u.acted, 112.0]]:
		var ready: bool = not data[2] and can_act()
		pips.draw_texture(Art.image(data[0]), Vector2(data[3], 56), Color.WHITE if ready else Color(0.4, 0.38, 0.44))
		pips.draw_string(Art.font(), Vector2(data[3] + 33, 74), data[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("e9e2d6") if ready else Color("6a6272"))

# --- Interfaz ---

func _build_ui() -> void:
	stage.paint_ground = _paint_ground
	stage.paint_over = _paint_marks
	stage.speed = speed
	add_child(stage)
	bars.draw.connect(_draw_bars)
	add_child(bars)
	strip.draw.connect(_draw_strip)
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(strip, Vector2.ZERO, Vector2(1280, 72), self)
	log_box = RichTextLabel.new()
	log_box.bbcode_enabled = true
	log_box.scroll_following = true
	log_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	log_box.add_theme_font_size_override("normal_font_size", 15)
	log_box.add_theme_constant_override("line_separation", 1)
	Art.place(log_box, Vector2(1100, 96), Vector2(172, 440), self)
	bar = HBoxContainer.new()
	bar.add_theme_constant_override("separation", 6)
	Art.place(bar, Vector2(265, 594), Vector2(750, 118), self)
	hint = Art.label("", 17, Color("d8cfbe"))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hint.add_theme_constant_override("outline_size", 7)
	hint.add_theme_color_override("font_outline_color", Color("120e16"))
	Art.place(hint, Vector2(20, 563), Vector2(1240, 26), self)
	pips.draw.connect(_draw_pips)
	pips.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(pips, Vector2(24, 608), Vector2(230, 100), self)
	end_button = Art.button("Terminar turno  [Espacio]", Vector2(224, 56), end_turn)
	Art.place(end_button, Vector2(1036, 594), Vector2(224, 56), self)
	undo_button = Art.button("Deshacer  [Z]", Vector2(224, 56), undo_move)
	Art.place(undo_button, Vector2(1036, 656), Vector2(224, 56), self)
	info = Panel.new()
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(info, Vector2(6, 92), Vector2(182, 230), self)
	info_title = Art.label("", 19, Art.GOLD, true)
	info_title.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(info_title, Vector2(14, 10), Vector2(156, 26), info)
	info_text = Art.label("", 15)
	info_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	info_text.add_theme_constant_override("line_spacing", -1)
	Art.place(info_text, Vector2(14, 38), Vector2(156, 182), info)
	info.hide()
	banner = TextureRect.new()
	banner.texture = Art.image("pano")
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(banner, Vector2(460, 92), Vector2(360, 44), self)
	banner_text = Art.label("", 26, Color("e9e2d6"), true)
	banner_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(banner_text, Vector2(0, 3), Vector2(360, 36), banner)
	banner.hide()
	overlay = ColorRect.new()
	overlay.color = Color(0.05, 0.04, 0.07, 0.78)
	overlay.z_index = 20
	Art.place(overlay, Vector2.ZERO, Vector2(1280, 720), self)
	var cloth := TextureRect.new()
	cloth.texture = Art.image("pano_grande")
	Art.place(cloth, Vector2(280, 250), Vector2(720, 88), overlay)
	overlay_title = Art.label("", 48, Color("e8c872"), true)
	overlay_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(overlay_title, Vector2(0, 258), Vector2(1280, 64), overlay)
	Art.place(Art.button("Continuar", Vector2(270, 60), finished.emit), Vector2(505, 380), Vector2(270, 60), overlay)
	overlay.hide()

func _log(text: String, color := "d8d0c4") -> void:
	log_box.append_text("[color=#%s]%s[/color]\n" % [color, text])

func _refresh() -> void:
	var u := player()
	for child in bar.get_children():
		bar.remove_child(child)
		child.queue_free()
	for i in u.abilities.size():
		var id := u.abilities[i]
		var card := AbilityCard.new()
		card.setup(id, i + 1, u, _detail(u, id), can_act() and battle.can_use(u, id), id == selected)
		card.pressed.connect(choose_ability.bind(id))
		card.mouse_entered.connect(_point_at.bind(id))
		card.mouse_exited.connect(_point_at.bind(""))
		bar.add_child(card)
	end_button.disabled = not can_act()
	undo_button.disabled = not can_act() or not battle.can_undo_move(u)
	_refresh_hint()

## Los números de una habilidad en una línea.
func _detail(u: Unit, id: String) -> String:
	var a := GameData.ability(id)
	var wait: int = u.cooldowns.get(id, 0)
	if wait > 0:
		return "lista en %d %s" % [wait, "turno" if wait == 1 else "turnos"]
	var parts: Array[String] = []
	if a.kind == "attack":
		parts.append("daño %d" % battle.attack_damage(u, id))
	elif a.kind == "heal":
		parts.append("cura %d" % int(a.heal))
	else:
		parts.append("cobertura")
	if int(a.cooldown) > 0:
		parts.append("espera %d" % int(a.cooldown))
	return " · ".join(parts)

func _point_at(id: String) -> void:
	hover_ability = id
	_refresh_hint()

## El enemigo bajo el ratón, según lo que se ve en pantalla.
func _pointed_foe() -> Unit:
	for u in battle.units:
		if u.team == 1 and shown[u.id].alive and u.cell == hover:
			return u
	return null

func _refresh_hint() -> void:
	var foe := _pointed_foe()
	if foe != null:
		hint.text = "%s: %d/%d de vida." % [foe.name, shown[foe.id].hp, foe.max_hp]
		var id := selected if selected != "" else "tajo"
		if can_act() and battle.targets(player(), id).has(hover):
			var dmg := battle.damage_range(player(), id)
			hint.text = "%s contra %s: %d de daño (roce %d, crítico %d)%s." % [GameData.ability(id).name, foe.name, dmg[1], dmg[0], dmg[2],
				", con cobertura" if GameData.ability(id).get("ranged", false) and battle.has_cover(player(), foe) else ""]
	elif _is_move_option(hover):
		var parts: Array[String] = []
		var reach := reach_from(hover)
		for id: String in reach:
			var names: Array = reach[id].map(func(c: Vector2i) -> String: return battle.unit_at(c).name)
			parts.append("%s (%s)" % [GameData.ability(id).name, ", ".join(names)])
		hint.text = "Desde aquí llegas con: %s." % ", ".join(parts) if not parts.is_empty() else "Desde aquí no alcanzas a nadie."
	elif not can_act():
		hint.text = "Turno enemigo..." if battle.winner == -1 and battle.current_team == 1 else ""
	elif selected != "":
		hint.text = "%s Elige objetivo. Clic derecho para cancelar." % GameData.ability(selected).desc
	else:
		hint.text = "Clic en azul: moverte. Clic en un enemigo al lado: atacar. Teclas 1-6: habilidades."
	_refresh_info(foe)

## Ficha de la izquierda: el enemigo o la habilidad que señalas.
func _refresh_info(foe: Unit) -> void:
	var id := hover_ability if hover_ability != "" else selected
	if foe != null:
		info_title.text = foe.name
		var lines: Array[String] = ["Se mueve %d casillas." % foe.move_range()]
		for ability in foe.abilities:
			var a := GameData.ability(ability)
			lines.append("%s: %d de daño%s." % [a.name, battle.attack_damage(foe, ability), _reach_text(a)])
		for part: String in foe.wounds:
			lines.append(WOUND_TEXT[part])
		info_text.text = "\n".join(lines)
	elif id != "":
		var a := GameData.ability(id)
		info_title.text = a.name
		var lines: Array[String] = [a.desc]
		if a.kind == "attack":
			var dmg := battle.damage_range(player(), id)
			lines.append("Roce %d, pleno %d, crítico %d.%s" % [dmg[0], dmg[1], dmg[2], _reach_text(a).replace(", a", " A") + "." if int(a.range) > 1 else ""])
		if int(a.energy) > 0:
			lines.append("Cuesta %d de energía." % int(a.energy))
		if int(a.cooldown) > 0:
			lines.append("Tarda %d %s en volver." % [int(a.cooldown), "turno" if int(a.cooldown) == 1 else "turnos"])
		info_text.text = "\n".join(lines)
	info.visible = foe != null or id != ""
	info.size.y = 52 + info_text.get_line_count() * info_text.get_line_height()

static func _reach_text(a: Dictionary) -> String:
	if int(a.range) <= 1:
		return ""
	return ", a %d-%d casillas" % [int(a.min_range), int(a.range)]
