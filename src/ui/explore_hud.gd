class_name ExploreHud
extends Control
## Lo que se ve encima al explorar: quién eres, qué buscas, el mapa pequeño y con quién puedes hablar.
## Solo enseña; las órdenes las da ExploreView.

const TEXT := Color("e0d8c8")
const PLATE := 268.0
const NEAR := 5.0  # casillas a las que se leen los rótulos de las casas

var view: ExploreView
var hint: Label
var voice_button: Button

var _plate := Panel.new()
var _face := Control.new()
var _goal: Label
var _sheet := Panel.new()
var _sheet_text: Label
var _map := Panel.new()
var _chart := Control.new()
var _map_name: Label
var _signs := Node2D.new()
var _middle := CenterContainer.new()

func _init(explore: ExploreView) -> void:
	view = explore
	mouse_filter = MOUSE_FILTER_IGNORE

func _ready() -> void:
	_signs.draw.connect(_draw_signs)
	add_child(_signs)
	_ignore(_plate, Vector2(24, 20), Vector2(PLATE, 150), self)
	_face.draw.connect(_draw_face)
	_ignore(_face, Vector2.ZERO, Vector2(PLATE, 84), _plate)
	_goal = Art.label("", 16, TEXT)
	_goal.autowrap_mode = TextServer.AUTOWRAP_WORD
	_goal.add_theme_constant_override("line_spacing", 0)
	Art.place(_goal, Vector2(16, 86), Vector2(PLATE - 32, 60), _plate)
	_ignore(_sheet, Vector2(24, 180), Vector2(PLATE, 200), self)
	_sheet_text = Art.label("", 16, TEXT)
	_sheet_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	_sheet_text.add_theme_constant_override("line_spacing", 0)
	Art.place(_sheet_text, Vector2(16, 12), Vector2(PLATE - 32, 180), _sheet)
	_sheet.hide()
	_ignore(_map, Vector2.ZERO, Vector2(240, 140), self)
	_map_name = Art.label("", 17, Art.GOLD, true)
	_map_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(_map_name, Vector2(12, 6), Vector2(216, 24), _map)
	_chart.draw.connect(_draw_chart)
	_ignore(_chart, Vector2(12, 30), Vector2(216, 100), _map)
	hint = Art.label("", 17, TEXT)
	var shade := StyleBoxFlat.new()
	shade.bg_color = Color(0.07, 0.055, 0.09, 0.74)
	shade.content_margin_left = 14
	shade.content_margin_right = 14
	hint.add_theme_stylebox_override("normal", shade)
	_ignore(_middle, Vector2.ZERO, Vector2(700, 28), self)
	_middle.add_child(hint)
	voice_button = Art.slim(Art.button("Decir (Q)", Vector2(150, 36), view.open_voice))
	Art.place(voice_button, Vector2.ZERO, Vector2(150, 36), self)

func _ignore(control: Control, at: Vector2, box: Vector2, parent: Node) -> void:
	control.mouse_filter = MOUSE_FILTER_IGNORE
	Art.place(control, at, box, parent)

func arrange(screen: Vector2) -> void:
	size = screen
	_map.position = Vector2(screen.x - 264, 20)
	_middle.position = Vector2(roundf(screen.x / 2.0) - 350, screen.y - 44)
	voice_button.position = Vector2(screen.x - 174, screen.y - 52)

func toggle_sheet() -> void:
	_sheet.visible = not _sheet.visible

func refresh() -> void:
	var state := view.state
	_goal.text = state.objective()
	var tall := _goal.get_minimum_size().y
	_goal.size.y = tall
	_plate.size.y = 86 + tall + 14
	_sheet.position.y = _plate.position.y + _plate.size.y + 10
	_sheet_text.text = _sheet_lines(state)
	_sheet_text.size.y = _sheet_text.get_minimum_size().y
	_sheet.size.y = _sheet_text.size.y + 26
	_map.visible = view.area.data.has("view")
	_map_name.text = view.area.data.name
	_face.queue_redraw()
	refresh_hint()

func _sheet_lines(state: GameState) -> String:
	var lines: Array[String] = ["Raza: %s" % str(GameData.table("units")[state.race].name).to_lower(),
		"Heridas: %s" % (", ".join(state.wounds.keys()) if not state.wounds.is_empty() else "ninguna")]
	var started: Array = state.forge.keys().filter(func(id: String) -> bool: return state.forge[id] > 0)
	if not started.is_empty():
		lines.append("\nForja (tus actos te cambian)")
	for id: String in started:
		lines.append("%s: %s" % [GameData.table("forge")[id].name, "camino forjado" if state.path == id else "%d/%d" % [mini(state.forge[id], GameState.FORGE_GOAL), GameState.FORGE_GOAL]])
	var items: Array[String] = []
	if state.flags.has("medallon"):
		items.append("Medallón del león (+1 energía)")
	if state.flags.has("afilada"):
		items.append("Piedra enana (+1 poder)")
	if not items.is_empty():
		lines.append("\nObjetos")
		lines.append_array(items)
	return "\n".join(lines)

func refresh_hint() -> void:
	var free := not view.speech.visible and not view.voice_box.visible
	_middle.visible = free
	voice_button.visible = free
	hint.text = "WASD o clic: moverte    E: hablar o mirar    C: tu ficha"

func _process(_delta: float) -> void:
	if is_visible_in_tree() and view.state != null:
		_signs.queue_redraw()
		_chart.queue_redraw()

# --- Dibujo ---

func _draw_face() -> void:
	var state := view.state
	if state == null:
		return
	_face.draw_rect(Rect2(14, 14, 56, 62), Color("120e16"))
	_face.draw_rect(Rect2(16, 16, 52, 58), Color("33263f"))
	Actor.portrait(_face, state.race, Rect2(16, 20, 52, 54), Color.WHITE, Land.PEOPLE)
	_face.draw_string(Art.heading_font(), Vector2(82, 32), state.hero_name, HORIZONTAL_ALIGNMENT_LEFT, PLATE - 96, 20, Art.GOLD)
	var box := Rect2(82, 40, 136, 16)
	_face.draw_rect(box, Color("120e16"))
	var inner := box.grow(-2)
	var full := inner.size.x * state.hp / state.max_hp
	_face.draw_rect(Rect2(inner.position, Vector2(full, inner.size.y)), Color("5f7f9f"))
	_face.draw_rect(Rect2(inner.position, Vector2(full, 2)), Color("5f7f9f").lightened(0.35))
	_figure(_face, Vector2(82, 53), "%d/%d" % [state.hp, state.max_hp], 136, 14)
	_face.draw_circle(Vector2(89, 69), 6, Color("120e16"))
	_face.draw_circle(Vector2(89, 69), 4, Art.GOLD)
	_face.draw_string(Art.font(), Vector2(100, 75), str(state.gold), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, TEXT)
	var x := 224.0
	for part: String in state.wounds:
		_face.draw_texture(Art.image("herida_" + part), Vector2(x - 2, 48 if x > 200.0 else 50))
		x -= 84.0

func _figure(on: CanvasItem, base: Vector2, text: String, wide: float, font_size: int) -> void:
	var align := HORIZONTAL_ALIGNMENT_LEFT if wide < 0.0 else HORIZONTAL_ALIGNMENT_CENTER
	on.draw_string_outline(Art.font(), base, text, align, wide, font_size, 5, Color("120e16"))
	on.draw_string(Art.font(), base, text, align, wide, font_size, Color("f4ecd4"))

func _draw_chart() -> void:
	if view.state == null or not view.area.data.has("view"):
		return
	_chart.draw_texture(Art.picture("%s%s/mini.png" % [Land.FOLDER, view.area.data.view]), Vector2.ZERO)
	if view.state.flags.has("noche"):
		_chart.draw_rect(Rect2(0, 0, 216, 100), Color(0.07, 0.09, 0.22, 0.5))
	var step := 216.0 / view.area.size.x
	var dot := func(at: Vector2, wide: float, color: Color) -> void:
		var c := (at * Vector2(step, 100.0 / view.area.size.y)).round()
		_chart.draw_rect(Rect2(c - Vector2.ONE * (wide / 2 + 1), Vector2.ONE * (wide + 2)), Color("120e16"))
		_chart.draw_rect(Rect2(c - Vector2.ONE * (wide / 2), Vector2.ONE * wide), color)
	for npc in view.area.npcs:
		dot.call(Vector2(npc.cell) + Vector2(0.5, 0.5), 4.0, Color("d8cfae"))
	var goal := view.goal_cell()
	if goal.x >= 0 and fmod(Time.get_ticks_msec() / 1000.0, 1.0) < 0.7:
		dot.call(Vector2(goal) + Vector2(0.5, 0.5), 6.0, Art.GOLD)
	dot.call(view.state.pos, 6.0, Color("7fb2e0"))

## Rótulos de las casas cercanas y la tecla sobre quien tienes al lado.
func _draw_signs() -> void:
	var state := view.state
	if state == null or view.paused or view.speech.visible:
		return
	var near := view.area.interactable_near(state.pos)
	if view.area.data.has("view"):
		for sign_data: Dictionary in view.area.data.get("signs", []):
			var cell := Area.to_cell(sign_data.cell)
			var far := state.pos.distance_to(Vector2(cell) + Vector2(0.5, 0.5))
			if state.matches(sign_data) and far < NEAR:
				var at := view.cell_to_screen(cell) - Vector2(0, 62.0 * view.land.zoom)
				_tag(at, sign_data.text, "", clampf((NEAR - far) / 1.5, 0.0, 1.0))
	if not near.is_empty():
		_tag(view.over(near.cell), near.name, "E", 1.0)

## Cartelito centrado con el pie en ese punto. Con tecla, va delante del nombre.
func _tag(foot: Vector2, text: String, key: String, strength: float) -> void:
	const FONT_SIZE := 16
	var font := Art.font()
	var wide := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
	var extra := 24.0 if key != "" else 0.0
	var box := Rect2((foot - Vector2((wide + extra + 16) / 2, 26)).round(), Vector2(roundf(wide + extra + 16), 24))
	box.position = box.position.clamp(Vector2(8, 8), size - box.size - Vector2(8, 8))
	_signs.draw_rect(box, Color(0.07, 0.055, 0.09, 0.82 * strength))
	_signs.draw_rect(Rect2(box.position, Vector2(box.size.x, 2)), Color(Color("8f6c42"), strength))
	if key != "":
		_signs.draw_rect(Rect2(box.position + Vector2(5, 5), Vector2(18, 16)), Color("e6d6b0"))
		_signs.draw_string(Art.heading_font(), box.position + Vector2(5, 18), key, HORIZONTAL_ALIGNMENT_CENTER, 18, 15, Art.INK)
	_signs.draw_string(font, box.position + Vector2(8 + extra, 18), text, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, Color(Color("f0e2c0"), strength))
