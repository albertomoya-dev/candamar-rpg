class_name ExploreView
extends Node2D
## Exploración libre: mueve al personaje, sigue con la cámara y muestra las conversaciones.

signal dialogue_requested(id: String)
signal battle_requested
signal area_changed

const SPEED := 4.5  # casillas por segundo

var state: GameState
var area: Area
var route: Array[Vector2i] = []
var route_target: Dictionary = {}
var walk_time := 0.0
var paused := false
var pending: Array[Array] = []  # textos en espera: [quién, qué]

var board: Control
var status: Label
var hint: Label
var speech: Panel
var speech_name: Label
var speech_text: Label
var voice_box: Panel
var voice_edit: LineEdit
var voice_button: Button

func _ready() -> void:
	board = Control.new()
	board.clip_contents = true
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.draw.connect(_draw_board)
	Art.place(board, Art.ORIGIN, Art.BOARD, self)
	status = Art.label("", 18)
	status.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(status, Vector2(Art.PANEL_X, 16), Vector2(332, 560), self)
	hint = Art.label("", 16, Color("c9bfae"))
	Art.place(hint, Vector2(16, 600), Vector2(1080, 26), self)
	voice_button = Art.button("Decir (Q)", Vector2(150, 34), open_voice)
	Art.place(voice_button, Vector2(1114, 650), Vector2(150, 34), self)
	voice_box = Panel.new()
	Art.place(voice_box, Vector2(16, 596), Vector2(1248, 112), self)
	Art.place(Art.label("¿Qué dices?", 18, Art.GOLD), Vector2(16, 8), Vector2(600, 26), voice_box)
	var keys := Art.label("Enter para decirlo, Esc para callar", 16, Color("c9bfae"))
	keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(keys, Vector2(616, 8), Vector2(616, 22), voice_box)
	voice_edit = Art.line_edit(40, "Escribe lo que quieras decir en voz alta")
	Art.place(voice_edit, Vector2(16, 44), Vector2(970, 44), voice_box)
	Art.place(Art.button("Decir", Vector2(110, 44), func() -> void: speak(voice_edit.text)), Vector2(1000, 44), Vector2(110, 44), voice_box)
	Art.place(Art.button("Callar", Vector2(110, 44), close_voice), Vector2(1122, 44), Vector2(110, 44), voice_box)
	voice_edit.text_submitted.connect(speak)
	voice_edit.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			voice_edit.accept_event()
			close_voice())
	voice_box.hide()
	speech = Panel.new()
	speech.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(speech, Vector2(16, 596), Vector2(1248, 112), self)
	speech_name = Art.label("", 18, Color("e8c872"))
	Art.place(speech_name, Vector2(16, 8), Vector2(1216, 26), speech)
	speech_text = Art.label("", 18)
	speech_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(speech_text, Vector2(16, 36), Vector2(1216, 70), speech)
	var more := Art.label("E o clic para seguir", 16, Color("c9bfae"))
	more.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(more, Vector2(16, 8), Vector2(1216, 22), speech)
	speech.hide()

func open(new_state: GameState) -> void:
	state = new_state
	_load_area()

func say(speaker: String, text: String) -> void:
	if speech.visible:
		pending.append([speaker, text])
		return
	speech_name.text = speaker
	speech_text.text = text
	speech.show()
	hint.hide()
	voice_button.hide()
	_stop()

func dismiss() -> void:
	speech.hide()
	if not pending.is_empty():
		var next: Array = pending.pop_front()
		say(next[0], next[1])
	_refresh_hint()

func open_voice() -> void:
	if not _active() or speech.visible:
		return
	_stop()
	voice_edit.clear()
	voice_box.show()
	voice_edit.grab_focus()
	voice_edit.edit()  # sin esto, con una flecha pulsada no se puede escribir
	_refresh_hint()

func close_voice() -> void:
	voice_edit.release_focus()
	voice_box.hide()
	_refresh_hint()

func speak(text: String) -> void:
	close_voice()
	if Voice.normalize(text) == "":
		return
	var answer := Voice.speak(state, area, text)
	if answer.has("set"):
		_load_area()
	say(answer.get("speaker", ""), state.fill(answer.get("text", "Nadie contesta.")))

func _load_area() -> void:
	area = Area.open(state.area_id, state)
	state.pos = area.free_spot(state.pos)  # alguien puede haber aparecido justo aquí
	pending.clear()
	speech.hide()
	voice_box.hide()
	board.modulate = Color.WHITE
	if state.flags.has("noche"):
		board.modulate = Color("7682b8") if area.outdoor else Color("d9a878")
	_stop()
	_refresh()

func _stop() -> void:
	route.clear()
	route_target = {}
	walk_time = 0.0

func _active() -> bool:
	return visible and not paused and state != null and not voice_box.visible

# --- Entrada ---

func camera() -> Vector2:
	var map := Vector2(area.size) * Art.TILE
	var at := state.pos * Art.TILE - Art.BOARD / 2
	for axis in 2:
		if map[axis] <= Art.BOARD[axis]:
			at[axis] = (map[axis] - Art.BOARD[axis]) / 2
		else:
			at[axis] = clampf(at[axis], 0, map[axis] - Art.BOARD[axis])
	return at.round()

func cell_to_screen(c: Vector2i) -> Vector2:
	return Art.ORIGIN + (Vector2(c) + Vector2(0.5, 0.5)) * Art.TILE - camera()

func _unhandled_input(event: InputEvent) -> void:
	if not _active():
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if speech.visible:
			dismiss()
			return
		var at: Vector2 = (make_input_local(event) as InputEventMouseButton).position
		if Rect2(Art.ORIGIN, Art.BOARD).has_point(at):
			click_cell(Vector2i(((at - Art.ORIGIN + camera()) / Art.TILE).floor()))
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_Q:
		get_viewport().set_input_as_handled()
		open_voice()
	elif event is InputEventKey and event.pressed and not event.echo \
			and event.keycode in [KEY_E, KEY_ENTER, KEY_SPACE]:
		if speech.visible:
			dismiss()
		else:
			interact(area.interactable_near(state.pos))

func click_cell(c: Vector2i) -> void:
	_stop()
	var thing := area.interactable_at(c)
	if thing.is_empty():
		route = area.path(state.cell(), c)
	elif area.interactable_near(state.pos) == thing:
		interact(thing)
	else:
		route = area.path_beside(state.cell(), c)
		if not route.is_empty():
			route_target = thing

func interact(thing: Dictionary) -> void:
	if thing.is_empty():
		return
	if thing.has("dialogue"):
		_stop()
		dialogue_requested.emit(thing.dialogue)
		return
	if thing.get("action", "") == "sleep":
		state.sleep()
	say(thing.name, state.line_for(thing) if thing.has("lines") else state.fill(thing.text))
	_refresh()

# --- Movimiento ---

func _process(delta: float) -> void:
	if not _active() or speech.visible:
		return
	var keys := Vector2(
		float(_pressed(KEY_D, KEY_RIGHT)) - float(_pressed(KEY_A, KEY_LEFT)),
		float(_pressed(KEY_S, KEY_DOWN)) - float(_pressed(KEY_W, KEY_UP)))
	step(keys, delta)

func _pressed(a: Key, b: Key) -> bool:
	return Input.is_physical_key_pressed(a) or Input.is_physical_key_pressed(b)

func step(keys: Vector2, delta: float) -> void:
	var before := state.pos
	if keys != Vector2.ZERO:
		_stop_route_only()
		state.pos = area.move(state.pos, keys.normalized() * SPEED * delta)
	elif not route.is_empty():
		_follow_route(SPEED * delta)
	if state.pos != before:
		walk_time += delta
		_arrive()
	else:
		walk_time = 0.0
	_refresh_hint()
	board.queue_redraw()

func _stop_route_only() -> void:
	route.clear()
	route_target = {}

func _follow_route(distance: float) -> void:
	while distance > 0.0 and not route.is_empty():
		var goal := Vector2(route[0]) + Vector2(0.5, 0.5)
		var left := state.pos.distance_to(goal)
		state.pos = state.pos.move_toward(goal, distance)
		distance -= left
		if state.pos.is_equal_approx(goal):
			route.pop_front()
			if area.exits.has(state.cell()) or area.starts_encounter(state.cell()):
				return
	if route.is_empty() and not route_target.is_empty():
		interact(route_target)

func _arrive() -> void:
	var c := state.cell()
	if area.exits.has(c):
		var exit: Dictionary = area.exits[c]
		state.enter(exit.to, exit.at)
		area_changed.emit()
		_load_area()
		var arrive: Dictionary = area.data.get("arrive", {})
		if not arrive.is_empty() and state.matches(arrive):
			dialogue_requested.emit(arrive.dialogue)
	elif area.starts_encounter(c):
		_stop()
		if area.data.has("dialogue"):
			dialogue_requested.emit(area.data.dialogue)
		else:
			battle_requested.emit()

# --- Dibujo ---

func _draw_board() -> void:
	if state == null:
		return
	var cam := camera()
	board.draw_rect(Rect2(Vector2.ZERO, Art.BOARD), Color("100e14"))
	var first := Vector2i((cam / Art.TILE).floor()) - Vector2i.ONE
	for y in range(maxi(0, first.y), mini(area.size.y, first.y + 13)):
		for x in range(maxi(0, first.x), mini(area.size.x, first.x + 18)):
			var c := Vector2i(x, y)
			var p := Vector2(c) * Art.TILE - cam
			if area.outdoor:
				Art.outdoor(board, p, c, area.symbol(c))
			else:
				Art.indoor(board, p, c, area.symbol(c), area.exits.has(c), area.floor_kind)
			if area.marks.has(c):
				Art.mark(board, p, c, area.marks[c])
	for thing in area.objects:
		if area.symbol(thing.cell) == "O":
			Art.oak(board, Vector2(thing.cell) * Art.TILE - cam)
		if thing.has("draw"):
			Art.on_table(board, Vector2(thing.cell) * Art.TILE - cam, thing.draw)
	if not route.is_empty():
		board.draw_rect(Rect2(Vector2(route[-1]) * Art.TILE - cam + Vector2(24, 24), Vector2(16, 16)), Color(1, 1, 1, 0.6))
	var people: Array[Dictionary] = [{"look": state.race, "at": state.pos - Vector2(0.5, 0.5), "me": true}]
	for who in area.npcs + area.foes:
		people.append({"look": who.look, "at": Vector2(who.cell)})
	var night := area.outdoor and state.flags.has("noche")
	var tint := Color.WHITE  # de noche se aclaran para que el tinte no los apague
	if state.flags.has("noche"):
		tint = Color(1.5, 1.4, 1.2) if area.outdoor else Color(1.2, 1.25, 1.3)
	var ink := Color(1.7, 1.7, 1.7) if night else Color.WHITE
	people.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.y < b.at.y)
	for who in people:
		var bob := absf(sin(walk_time * 12.0)) * 4.0 if who.has("me") else 0.0
		Art.character(board, who.at * Art.TILE - cam, who.look, tint, bob)
	var font := ThemeDB.fallback_font
	for sign_data: Dictionary in area.data.get("signs", []):
		if not state.matches(sign_data):
			continue
		var at := (Vector2(Area.to_cell(sign_data.cell)) + Vector2(0.5, 0.6)) * Art.TILE - cam
		var width := font.get_string_size(sign_data.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
		board.draw_rect(Rect2(at + Vector2(-width / 2 - 8, -16), Vector2(width + 16, 24)), Color("4b301b"))
		board.draw_string(font, at + Vector2(-width / 2, 2), sign_data.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("f0e2c0") * ink)
	var near := area.interactable_near(state.pos)
	if not near.is_empty() and not speech.visible and not paused:
		var p := Vector2(near.cell) * Art.TILE - cam + Vector2(20, -24)
		board.draw_rect(Rect2(p, Vector2(24, 24)), Color("1b1118"))
		board.draw_string(font, p + Vector2(7, 18), "E", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("e8c872") * ink)

func _refresh() -> void:
	var wounds := ", ".join(state.wounds.keys()) if not state.wounds.is_empty() else "ninguna"
	status.text = "%s\n\n%s\nRaza: %s\nVida %d/%d\nHeridas: %s\nMonedas: %d\n\nObjetivo\n%s" % [area.data.name,
		state.hero_name, str(GameData.table("units")[state.race].name).to_lower(), state.hp, state.max_hp, wounds, state.gold, state.objective()]
	var started: Array = state.forge.keys().filter(func(id: String) -> bool: return state.forge[id] > 0)
	if not started.is_empty():
		status.text += "\n\nForja (tus actos te cambian)"
	for id: String in started:
		var path_name: String = GameData.table("forge")[id].name
		status.text += "\n%s: %s" % [path_name, "camino forjado" if state.path == id else "%d/%d" % [mini(state.forge[id], GameState.FORGE_GOAL), GameState.FORGE_GOAL]]
	var items: Array[String] = []
	if state.flags.has("medallon"):
		items.append("Medallón del león (+1 energía)")
	if state.flags.has("afilada"):
		items.append("Piedra enana (+1 poder)")
	if not items.is_empty():
		status.text += "\n\nObjetos\n" + "\n".join(items)
	_refresh_hint()
	board.queue_redraw()

func _refresh_hint() -> void:
	hint.visible = not speech.visible and not voice_box.visible
	voice_button.visible = hint.visible
	var near := area.interactable_near(state.pos)
	hint.text = "WASD o clic para moverte." if near.is_empty() else "E: %s" % near.name
