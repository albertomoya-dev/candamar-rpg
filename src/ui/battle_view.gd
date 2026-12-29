class_name BattleView
extends Node2D
## Dibuja un Battle, traduce la entrada a órdenes y anima los eventos.
## No contiene reglas de combate.

const TILE := 64  # casillas de 32x32 al doble de tamaño
const ORIGIN := Vector2(16, 16)
const PANEL_X := 932.0
const RACES: Array[String] = ["humano", "enano", "orco"]
const RACE_INFO := {
	"humano": "Equilibrado y ágil",
	"enano": "Aguanta más, se mueve menos",
	"orco": "Pega más fuerte malherido",
}
## Dibujo provisional 12x14. h pelo, s piel, o ojos, c ropa, d ropa oscura, b botas, w arma.
const SPRITE: Array[String] = [
	"...hhhhhh...",
	"..hhhhhhhh..",
	"..hssssssh..",
	"..hsosssoh..",
	"...ssssss.w.",
	"....ssss..w.",
	"..cccccccc w",
	".cccccccccsw",
	".scdccccds.w",
	".s.cccccc..w",
	"...dddddd...",
	"...dd..dd...",
	"...dd..dd...",
	"...bb..bb...",
]
const LOOKS := {
	"humano": {"scale": Vector2(1, 1), "h": "6b3f23", "s": "e8b48a", "c": "3f6fb0"},
	"enano": {"scale": Vector2(1.12, 0.78), "h": "c9702b", "s": "e3a67c", "c": "8a5a2f"},
	"orco": {"scale": Vector2(1.2, 1.1), "h": "2a2a2a", "s": "7da35a", "c": "7a4a35"},
	"bandido": {"scale": Vector2(1, 1), "h": "3a3a44", "s": "d9a57c", "c": "7c2f36"},
	"arquero": {"scale": Vector2(0.94, 0.96), "h": "8c6a2e", "s": "e0b088", "c": "4f6b3a"},
	"jefa": {"scale": Vector2(1.1, 1.08), "h": "a32638", "s": "c98f68", "c": "3b2745"},
}
const RESULT_TEXT := {"roce": "roce", "pleno": "golpe pleno", "critico": "¡CRÍTICO!"}

var battle: Battle
var busy := false
var speed := 1.0
var selected := ""
var hover := Vector2i(-1, -1)
var shown: Dictionary = {}  # id -> {pos, hp, alive, flash}
var textures: Dictionary = {}

var log_box: RichTextLabel
var status: Label
var hint: Label
var bar: HBoxContainer
var end_button: Button
var overlay: ColorRect
var overlay_title: Label

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("17141c"))
	for kind: String in LOOKS:
		textures[kind] = _make_texture(LOOKS[kind])
	_build_ui()
	_show_menu("Los bandidos del molino")

func start(race: String, battle_seed: int = -1) -> void:
	battle = Battle.create("molino", race, battle_seed if battle_seed >= 0 else randi())
	busy = false
	selected = ""
	shown.clear()
	for u in battle.units:
		shown[u.id] = {"pos": Vector2(u.cell), "hp": u.hp, "alive": true, "flash": 0.0}
	log_box.clear()
	_log("Tres bandidos guardan el sello del heraldo. Es tu turno.", "e8c872")
	overlay.hide()
	_refresh()

func player() -> Unit:
	return battle.units[0]

func can_act() -> bool:
	return battle != null and not busy and battle.winner == -1 and battle.current_team == 0

# --- Entrada ---

func cell_center(c: Vector2i) -> Vector2:
	return ORIGIN + (Vector2(c) + Vector2(0.5, 0.5)) * TILE

func _unhandled_input(event: InputEvent) -> void:
	if battle == null or overlay.visible:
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
				_select("")
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode >= KEY_1 and event.keycode <= KEY_6:
			choose_ability(player().abilities[event.keycode - KEY_1])
		elif event.keycode == KEY_SPACE:
			end_turn()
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

func _select(id: String) -> void:
	selected = id
	_refresh()

## Aplica la orden, anima el resultado y, si toca, juega el turno enemigo.
func _send(command: Dictionary) -> void:
	busy = true
	_refresh()
	await _play(battle.apply(command))
	while battle.winner == -1 and battle.current_team == 1:
		await _play(battle.apply(EnemyAI.next_command(battle)))
	busy = false
	_refresh()
	if battle.winner != -1:
		_show_menu("¡Victoria! Recuperas el sello" if battle.winner == 0 else "Has caído...")

# --- Animación de eventos ---

func _play(events: Array[Dictionary]) -> void:
	for e in events:
		match e.type:
			"move":
				for c: Vector2i in e.path:
					await _slide(e.unit, Vector2(c), 0.09)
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
				_log("Ronda %d: tu turno" % e.round if e.team == 0 else "Turno de los bandidos", "e8c872")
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
	var label := _label(text, 20, color)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.z_index = 10
	add_child(label)
	label.position = ORIGIN + shown[id].pos * TILE + Vector2(0, offset - 6)
	var tween := create_tween()
	tween.tween_property(label, "position:y", label.position.y - 32, 0.9 / speed)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 0.9 / speed).set_ease(Tween.EASE_IN)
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
	var r := _rect(c)
	if battle.walls.has(c):
		draw_rect(r, Color("4a4450"))
		draw_rect(Rect2(r.position, Vector2(TILE, 14)), Color("6a6272"))
		draw_line(r.position + Vector2(0, 38), r.position + Vector2(TILE, 38), Color("37323d"), 3)
		return
	draw_rect(r, Color("8a6844") if (c.x + c.y) % 2 == 0 else Color("826140"))
	for i in 3:
		var y := r.position.y + 21 * (i + 1)
		draw_line(Vector2(r.position.x, y), Vector2(r.end.x, y), Color("6f5236"), 2)
	if battle.tables.has(c):
		draw_rect(Rect2(r.position + Vector2(10, 36), Vector2(6, 22)), Color("4b301b"))
		draw_rect(Rect2(r.position + Vector2(48, 36), Vector2(6, 22)), Color("4b301b"))
		draw_rect(Rect2(r.position + Vector2(5, 16), Vector2(54, 24)), Color("b98448"))
		draw_rect(Rect2(r.position + Vector2(5, 36), Vector2(54, 5)), Color("7d5429"))
	elif battle.cover.has(c):
		draw_rect(Rect2(r.position + Vector2(4, 8), Vector2(56, 48)), Color("7d5429"))
		draw_rect(Rect2(r.position + Vector2(9, 13), Vector2(46, 38)), Color("a3713c"))
		draw_line(r.position + Vector2(9, 32), r.position + Vector2(55, 32), Color("7d5429"), 3)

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
		for c in battle.targets(u, "tajo"):
			draw_rect(_rect(c, 3), Color("ff5a5a"), false, 3)

func _draw_unit(u: Unit) -> void:
	var state: Dictionary = shown[u.id]
	var base: Vector2 = ORIGIN + state.pos * TILE
	var texture: Texture2D = textures[u.kind]
	var look_scale: Vector2 = LOOKS[u.kind].scale
	var draw_size := Vector2(48, 56) * look_scale
	var tint := Color.WHITE.lerp(Color(1, 0.25, 0.25), state.flash)
	draw_set_transform(base + Vector2(32, 58), 0, Vector2(1, 0.35))
	draw_circle(Vector2.ZERO, 20 * look_scale.x, Color(0, 0, 0, 0.35))
	draw_set_transform(Vector2.ZERO)
	draw_texture_rect(texture, Rect2(base + Vector2(32 - draw_size.x / 2, 60 - draw_size.y), draw_size), false, tint)
	var ratio: float = float(state.hp) / u.max_hp
	draw_rect(Rect2(base + Vector2(8, -4), Vector2(48, 7)), Color("1b1118"))
	draw_rect(Rect2(base + Vector2(9, -3), Vector2(46 * ratio, 5)), Color("65c466") if u.team == 0 else Color("d6504f"))

func _make_texture(look: Dictionary) -> ImageTexture:
	var colors := {"h": Color(look.h), "s": Color(look.s), "c": Color(look.c), "d": Color(look.c).darkened(0.4),
		"o": Color("1a1420"), "b": Color("33241b"), "w": Color("c8ccd4")}
	var image := Image.create_empty(12, 14, false, Image.FORMAT_RGBA8)
	for y in SPRITE.size():
		for x in 12:
			if colors.has(SPRITE[y][x]):
				image.set_pixel(x, y, colors[SPRITE[y][x]])
	return ImageTexture.create_from_image(image)

# --- Interfaz ---

func _label(text: String, font_size: int, color := Color("e9e2d6")) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label

func _place(control: Control, at: Vector2, control_size: Vector2, parent: Node = self) -> void:
	parent.add_child(control)
	control.position = at
	control.size = control_size

func _button(text: String, minimum: Vector2, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = minimum
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(action)
	return button

func _build_ui() -> void:
	status = _label("", 18)
	_place(status, Vector2(PANEL_X, 16), Vector2(332, 120))
	log_box = RichTextLabel.new()
	log_box.bbcode_enabled = true
	log_box.scroll_following = true
	log_box.add_theme_font_size_override("normal_font_size", 15)
	_place(log_box, Vector2(PANEL_X, 146), Vector2(332, 446))
	bar = HBoxContainer.new()
	bar.add_theme_constant_override("separation", 6)
	_place(bar, Vector2(16, 632), Vector2(896, 72))
	hint = _label("", 16, Color("c9bfae"))
	_place(hint, Vector2(16, 600), Vector2(1240, 26))
	end_button = _button("Terminar turno\n[Espacio]", Vector2(332, 72), end_turn)
	_place(end_button, Vector2(PANEL_X, 632), Vector2(332, 72))
	overlay = ColorRect.new()
	overlay.color = Color(0.06, 0.05, 0.08, 0.86)
	overlay.z_index = 20
	_place(overlay, Vector2.ZERO, Vector2(1280, 720))
	overlay_title = _label("", 40, Color("e8c872"))
	overlay_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_place(overlay_title, Vector2(0, 190), Vector2(1280, 60), overlay)
	var subtitle := _label("Elige raza para pelear", 20)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_place(subtitle, Vector2(0, 260), Vector2(1280, 30), overlay)
	for i in RACES.size():
		var race := RACES[i]
		var button := _button("%s\n%s" % [race.capitalize(), RACE_INFO[race]], Vector2(270, 90), start.bind(race))
		_place(button, Vector2(215 + i * 290, 330), Vector2(270, 90), overlay)

func _show_menu(title: String) -> void:
	overlay_title.text = title
	overlay.show()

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
		var detail := "espera %d" % wait if wait > 0 else "energía %d" % int(a.energy)
		var button := _button("%d. %s\n%s" % [i + 1, a.name, detail], Vector2(144, 72), choose_ability.bind(id))
		button.tooltip_text = a.desc
		button.disabled = not can_act() or not battle.can_use(u, id)
		if id == selected:
			button.modulate = Color("ffb27a")
		bar.add_child(button)
	end_button.disabled = not can_act()
	_refresh_hint()
	queue_redraw()

func _refresh_hint() -> void:
	var foe := battle.unit_at(hover)
	if foe != null and foe.team == 1:
		var foe_wounds := ", ".join(foe.wounds.keys()) if not foe.wounds.is_empty() else "ninguna"
		hint.text = "%s: %d/%d de vida. Heridas: %s." % [foe.name, foe.hp, foe.max_hp, foe_wounds]
		var id := selected if selected != "" else "tajo"
		if can_act() and battle.targets(player(), id).has(hover):
			hint.text += " %s: unos %d de daño%s." % [GameData.ability(id).name, battle.attack_damage(player(), id),
				", con cobertura" if GameData.ability(id).get("ranged", false) and battle.has_cover(player(), foe) else ""]
	elif not can_act():
		hint.text = "Turno de los bandidos..." if battle.winner == -1 else ""
	elif selected != "":
		hint.text = "%s Elige objetivo. Clic derecho para cancelar." % GameData.ability(selected).desc
	else:
		hint.text = "Azul: moverte. Rojo: atacar. Teclas 1-6: habilidades. Espacio: terminar turno."
