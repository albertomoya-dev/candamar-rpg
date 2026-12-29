class_name BattleView
extends Node2D
## Dibuja un Battle, traduce la entrada a órdenes y anima los eventos.
## No contiene reglas de combate.

signal finished

const TILE := Art.TILE
const ORIGIN := Art.ORIGIN
const PANEL_X := Art.PANEL_X
const RESULT_TEXT := {"roce": "roce", "pleno": "golpe pleno", "critico": "¡CRÍTICO!"}

var battle: Battle
var busy := false
var speed := 1.0
var selected := ""
var hover := Vector2i(-1, -1)
var shown: Dictionary = {}  # id -> {pos, hp, alive, flash}

var log_box: RichTextLabel
var status: Label
var hint: Label
var bar: HBoxContainer
var end_button: Button
var undo_button: Button
var overlay: ColorRect
var overlay_title: Label

func _ready() -> void:
	_build_ui()

## from es la posición exacta desde la que llega el jugador, en casillas.
func start(new_battle: Battle, from: Vector2) -> void:
	battle = new_battle
	busy = true
	selected = ""
	shown.clear()
	for u in battle.units:
		shown[u.id] = {"pos": Vector2(u.cell), "hp": u.hp, "alive": true, "flash": 0.0}
	log_box.clear()
	_log(GameData.table("battles")[battle.id].intro, "e8c872")
	overlay.hide()
	shown[player().id].pos = from
	_refresh()
	await _slide(player().id, Vector2(player().cell), 0.15)
	if battle.current_team == 1:
		_log("¡Te han sorprendido! El enemigo actúa primero.", "e06070")
		await _enemy_turn()
	busy = false
	_refresh()
	_check_end()

func player() -> Unit:
	return battle.units[0]

func can_act() -> bool:
	return battle != null and not busy and battle.winner == -1 and battle.current_team == 0

# --- Entrada ---

func cell_center(c: Vector2i) -> Vector2:
	return ORIGIN + (Vector2(c) + Vector2(0.5, 0.5)) * TILE

func _unhandled_input(event: InputEvent) -> void:
	if not visible or battle == null or overlay.visible:
		return
	if event is InputEventMouse:
		var cell := Vector2i(((make_input_local(event) as InputEventMouse).position - ORIGIN).floor() / TILE)
		if event is InputEventMouseMotion:
			hover = cell
			_refresh_hint()
			queue_redraw()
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
		await _play(battle.apply(EnemyAI.next_command(battle)))

func _check_end() -> void:
	if battle.winner != -1:
		overlay_title.text = "¡Victoria!" if battle.winner == 0 else "Has caído..."
		overlay.show()

# --- Animación de eventos ---

func _play(events: Array[Dictionary]) -> void:
	for e in events:
		match e.type:
			"move":
				for c: Vector2i in e.path:
					await _slide(e.unit, Vector2(c), 0.09)
			"undo_move":
				await _slide(e.unit, Vector2(e.to), 0.12)
			"push":
				await _slide(e.unit, Vector2(e.to), 0.14)
			"attack":
				await _animate_attack(e)
			"collide":
				_hurt(e.unit, e.hp, "-%d choque" % e.damage, Color("f0a050"))
				_log("%s choca y pierde %d." % [_name(e.unit), e.damage])
				await _wait(0.3)
			"wound":
				_float_text(e.unit, "herida: %s" % e.part, Color("e06070"), -26)
				_log("%s queda con la herida en: %s." % [_name(e.unit), e.part], "e06070")
				await _wait(0.35)
			"heal":
				shown[e.unit].hp = e.hp
				_float_text(e.unit, "+%d" % e.amount, Color("7ed687"))
				_log("%s recupera %d de vida." % [_name(e.unit), e.amount], "7ed687")
				await _wait(0.3)
			"flip":
				_log("%s vuelca una mesa para cubrirse." % _name(e.unit))
				await _wait(0.2)
			"death":
				shown[e.unit].alive = false
				_log("%s cae." % _name(e.unit), "c0a0d0")
				await _wait(0.3)
			"turn":
				_log("Ronda %d: tu turno" % e.round if e.team == 0 else "Turno enemigo", "e8c872")
				await _wait(0.25)
		_refresh()

func _animate_attack(e: Dictionary) -> void:
	var ability := GameData.ability(e.ability)
	var from: Vector2 = shown[e.unit].pos
	var to: Vector2 = shown[e.target].pos
	if ability.get("ranged", false):
		var shot := Line2D.new()
		shot.width = 4
		shot.default_color = Color("f2e6c0")
		shot.points = [Vector2.ZERO, (to - from).normalized() * 18.0]
		shot.position = ORIGIN + (from + Vector2(0.5, 0.5)) * TILE
		add_child(shot)
		var tween := create_tween()
		tween.tween_property(shot, "position", ORIGIN + (to + Vector2(0.5, 0.5)) * TILE, 0.2 / speed)
		await tween.finished
		shot.queue_free()
	else:
		await _slide(e.unit, from.lerp(to, 0.45), 0.08)
	var color := Color("ffd84a") if e.result == "critico" else (Color("b8b8c0") if e.result == "roce" else Color.WHITE)
	_hurt(e.target, e.hp, "-%d %s" % [e.damage, "" if e.result == "pleno" else RESULT_TEXT[e.result]], color)
	_log("%s usa %s contra %s: %s%s, %d de daño." % [_name(e.unit), ability.name, _name(e.target),
		RESULT_TEXT[e.result], " (cubierto)" if e.covered else "", e.damage])
	if not ability.get("ranged", false):
		await _slide(e.unit, from, 0.1)
	await _wait(0.25)

func _slide(id: String, to: Vector2, seconds: float) -> void:
	var from: Vector2 = shown[id].pos
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		shown[id].pos = from.lerp(to, t)
		queue_redraw(), 0.0, 1.0, seconds / speed)
	await tween.finished

func _hurt(id: String, hp: int, text: String, color: Color) -> void:
	shown[id].hp = hp
	shown[id].flash = 1.0
	_float_text(id, text, color)
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		if shown.has(id):
			shown[id].flash = t
			queue_redraw(), 1.0, 0.0, 0.3 / speed)

func _float_text(id: String, text: String, color: Color, offset := 0.0) -> void:
	var label := Art.label(text, 26, color)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.z_index = 10
	add_child(label)
	label.position = ORIGIN + shown[id].pos * TILE + Vector2(0, offset - 42)
	var tween := create_tween()
	tween.tween_property(label, "position:y", label.position.y - 40, 1.5 / speed)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 1.5 / speed).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tween.tween_callback(label.queue_free)

func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds / speed).timeout

func _name(id: String) -> String:
	return battle.unit_by_id(id).name

# --- Dibujo ---

func _draw() -> void:
	if battle == null:
		return
	for y in battle.size.y:
		for x in battle.size.x:
			_draw_cell(Vector2i(x, y))
	if can_act():
		_draw_options()
	var order := battle.units.duplicate()
	order.sort_custom(func(a: Unit, b: Unit) -> bool: return shown[a.id].pos.y < shown[b.id].pos.y)
	for u: Unit in order:
		if shown[u.id].alive:
			_draw_unit(u)

func _rect(c: Vector2i, inset := 0.0) -> Rect2:
	return Rect2(ORIGIN + Vector2(c) * TILE, Vector2(TILE, TILE)).grow(-inset)

func _draw_cell(c: Vector2i) -> void:
	var p := _rect(c).position
	if battle.walls.has(c):
		Art.wall(self, p)
		return
	Art.floor_tile(self, p, c, GameData.table("battles")[battle.id].get("floor", "madera"))
	if battle.tables.has(c):
		Art.table(self, p)
	elif battle.cover.has(c):
		Art.flipped_table(self, p)

func _draw_options() -> void:
	var u := player()
	if selected != "":
		var a := GameData.ability(selected)
		for y in battle.size.y:
			for x in battle.size.x:
				var c := Vector2i(x, y)
				var d := Battle.distance(u.cell, c)
				if d >= int(a.min_range) and d <= int(a.range) and not battle.walls.has(c):
					draw_rect(_rect(c, 3), Color(1, 0.6, 0.3, 0.16))
		for c in battle.targets(u, selected):
			draw_rect(_rect(c, 3), Color("ff7a4a"), false, 4)
	else:
		if not u.moved:
			var cells := battle.reachable(u)
			for c: Vector2i in cells:
				if c != u.cell:
					draw_rect(_rect(c, 3), Color(0.16, 0.5, 1, 0.42))
			if cells.has(hover):
				for c in battle.path_to(u, hover):
					draw_rect(_rect(c, 22), Color(0.8, 0.92, 1, 0.8))
			if _is_move_option(hover):
				var reach := reach_from(hover)
				for id: String in reach:
					for c: Vector2i in reach[id]:
						draw_rect(_rect(c, 3), Color("ffb04a"), false, 4)
				return
		for c in battle.targets(u, "tajo"):
			draw_rect(_rect(c, 3), Color("ff5a5a"), false, 3)

func _draw_unit(u: Unit) -> void:
	var state: Dictionary = shown[u.id]
	var base: Vector2 = ORIGIN + state.pos * TILE
	Art.character(self, base, u.kind, Color.WHITE.lerp(Color(1, 0.25, 0.25), state.flash))
	var ratio: float = float(state.hp) / u.max_hp
	draw_rect(Rect2(base + Vector2(2, -10), Vector2(60, 16)), Color("1b1118"))
	draw_rect(Rect2(base + Vector2(4, -8), Vector2(56 * ratio, 12)), Color("3f8f46") if u.team == 0 else Color("b03a3e"))
	var font := ThemeDB.fallback_font
	var digits := "%d/%d" % [state.hp, u.max_hp]
	var width := font.get_string_size(digits, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
	draw_string(font, base + Vector2(32 - width / 2, 3), digits, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color.WHITE)

# --- Interfaz ---

func _build_ui() -> void:
	status = Art.label("", 18)
	Art.place(status, Vector2(PANEL_X, 16), Vector2(332, 120), self)
	log_box = RichTextLabel.new()
	log_box.bbcode_enabled = true
	log_box.scroll_following = true
	log_box.add_theme_font_size_override("normal_font_size", 15)
	Art.place(log_box, Vector2(PANEL_X, 146), Vector2(332, 446), self)
	bar = HBoxContainer.new()
	bar.add_theme_constant_override("separation", 6)
	Art.place(bar, Vector2(16, 632), Vector2(896, 72), self)
	hint = Art.label("", 16, Color("c9bfae"))
	Art.place(hint, Vector2(16, 600), Vector2(1240, 26), self)
	undo_button = Art.button("Deshacer\n[Z]", Vector2(140, 72), undo_move)
	Art.place(undo_button, Vector2(PANEL_X, 632), Vector2(140, 72), self)
	end_button = Art.button("Terminar turno\n[Espacio]", Vector2(184, 72), end_turn)
	Art.place(end_button, Vector2(PANEL_X + 148, 632), Vector2(184, 72), self)
	overlay = ColorRect.new()
	overlay.color = Color(0.06, 0.05, 0.08, 0.86)
	overlay.z_index = 20
	Art.place(overlay, Vector2.ZERO, Vector2(1280, 720), self)
	overlay_title = Art.label("", 40, Color("e8c872"))
	overlay_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(overlay_title, Vector2(0, 190), Vector2(1280, 60), overlay)
	Art.place(Art.button("Continuar", Vector2(270, 64), finished.emit), Vector2(505, 330), Vector2(270, 64), overlay)

func _log(text: String, color := "d8d0c4") -> void:
	log_box.append_text("[color=#%s]%s[/color]\n" % [color, text])

func _refresh() -> void:
	var u := player()
	var wounds := ", ".join(u.wounds.keys()) if not u.wounds.is_empty() else "ninguna"
	status.text = "%s\nVida %d/%d   Energía %d/%d\nHeridas: %s\nMovimiento: %s   Acción: %s" % [u.name,
		shown[u.id].hp, u.max_hp, u.energy, u.max_energy, wounds,
		"usado" if u.moved else "listo", "usada" if u.acted else "lista"]
	for child in bar.get_children():
		bar.remove_child(child)
		child.queue_free()
	for i in u.abilities.size():
		var id := u.abilities[i]
		var a := GameData.ability(id)
		var wait: int = u.cooldowns.get(id, 0)
		var detail := "energía %d" % int(a.energy)
		if a.kind == "attack":
			detail = "daño %d · energía %d" % [battle.attack_damage(u, id), int(a.energy)]
		elif a.kind == "heal":
			detail = "cura %d · energía %d" % [int(a.heal), int(a.energy)]
		if int(a.cooldown) > 0:
			detail += "\nespera %d" % int(a.cooldown)
		if wait > 0:
			detail = "lista en\n%d %s" % [wait, "turno" if wait == 1 else "turnos"]
		var button := Art.button("%d. %s\n%s" % [i + 1, a.name, detail], Vector2(144, 72), choose_ability.bind(id))
		button.add_theme_font_size_override("font_size", 13)
		button.add_theme_constant_override("line_spacing", -2)
		button.tooltip_text = a.desc
		button.disabled = not can_act() or not battle.can_use(u, id)
		if wait > 0:
			button.add_theme_color_override("font_disabled_color", Art.GOLD)
		if id == selected:
			button.modulate = Color("ffb27a")
		bar.add_child(button)
	end_button.disabled = not can_act()
	undo_button.disabled = not can_act() or not battle.can_undo_move(u)
	_refresh_hint()
	queue_redraw()

func _refresh_hint() -> void:
	var foe := battle.unit_at(hover)
	if foe != null and foe.team == 1:
		var foe_wounds := ", ".join(foe.wounds.keys()) if not foe.wounds.is_empty() else "ninguna"
		hint.text = "%s: %d/%d de vida. Heridas: %s." % [foe.name, foe.hp, foe.max_hp, foe_wounds]
		var id := selected if selected != "" else "tajo"
		if can_act() and battle.targets(player(), id).has(hover):
			var dmg := battle.damage_range(player(), id)
			hint.text += " %s: %d de daño (roce %d, crítico %d)%s." % [GameData.ability(id).name, dmg[1], dmg[0], dmg[2],
				", con cobertura" if GameData.ability(id).get("ranged", false) and battle.has_cover(player(), foe) else ""]
	elif _is_move_option(hover):
		var parts: Array[String] = []
		var reach := reach_from(hover)
		for id: String in reach:
			var names: Array = reach[id].map(func(c: Vector2i) -> String: return battle.unit_at(c).name)
			parts.append("%s (%s)" % [GameData.ability(id).name, ", ".join(names)])
		hint.text = "Desde aquí llegas con: %s." % ", ".join(parts) if not parts.is_empty() else "Desde aquí no alcanzas a nadie."
	elif not can_act():
		hint.text = "Turno enemigo..." if battle.winner == -1 else ""
	elif selected != "":
		hint.text = "%s Elige objetivo. Clic derecho para cancelar." % GameData.ability(selected).desc
	else:
		hint.text = "Azul: moverte. Rojo: atacar. Teclas 1-6: habilidades. Z o clic derecho: deshacer movimiento."
