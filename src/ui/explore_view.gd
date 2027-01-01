class_name ExploreView
extends Node2D
## Exploración libre: mueve al personaje y muestra lo que se dice.
## Los lugares con "view" se ven con Land, a la escala nueva; los demás, con el dibujo por casillas.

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

var land := Land.new()
var board: Control
var hud: ExploreHud
var speech: Panel
var speech_name: Label
var speech_text: Label
var voice_box: Panel
var voice_edit: LineEdit
var _block := Control.new()  # lo que va centrado abajo

func _ready() -> void:
	add_child(land)
	board = Control.new()
	board.clip_contents = true
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.draw.connect(_draw_board)
	Art.place(board, Art.ORIGIN, Art.BOARD, self)
	hud = ExploreHud.new(self)
	add_child(hud)
	_block.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_block)
	voice_box = Panel.new()
	Art.place(voice_box, Vector2(240, 596), Vector2(800, 112), _block)
	Art.place(Art.label("¿Qué dices?", 18, Art.GOLD), Vector2(16, 8), Vector2(300, 26), voice_box)
	var keys := Art.label("Enter para decirlo, Esc para callar", 16, Color("c9bfae"))
	keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(keys, Vector2(380, 8), Vector2(404, 22), voice_box)
	voice_edit = Art.line_edit(40, "Escribe lo que quieras decir en voz alta")
	Art.place(voice_edit, Vector2(16, 44), Vector2(524, 44), voice_box)
	Art.place(Art.button("Decir", Vector2(110, 44), func() -> void: speak(voice_edit.text)), Vector2(552, 44), Vector2(110, 44), voice_box)
	Art.place(Art.button("Callar", Vector2(110, 44), close_voice), Vector2(674, 44), Vector2(110, 44), voice_box)
	voice_edit.text_submitted.connect(speak)
	voice_edit.gui_input.connect(func(event: InputEvent) -> void:
		if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
			voice_edit.accept_event()
			close_voice())
	voice_box.hide()
	speech = Panel.new()
	speech.mouse_filter = Control.MOUSE_FILTER_IGNORE
	Art.place(speech, Vector2(160, 596), Vector2(960, 112), _block)
	speech_name = Art.label("", 20, Art.GOLD, true)
	Art.place(speech_name, Vector2(20, 8), Vector2(700, 26), speech)
	speech_text = Art.label("", 18)
	speech_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(speech_text, Vector2(20, 36), Vector2(920, 70), speech)
	var more := Art.label("E o clic para seguir", 16, Color("c9bfae"))
	more.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(more, Vector2(540, 8), Vector2(400, 22), speech)
	speech.hide()
	get_viewport().size_changed.connect(fit)

## Reparte la pantalla: el exterior la llena entera; los interiores van a la derecha de la ficha.
func fit() -> void:
	if area == null:
		return
	var screen := get_viewport_rect().size
	_block.position = Vector2(roundf((screen.x - 1280) / 2.0), screen.y - 720)
	board.position = Vector2(roundf((screen.x - 1280) / 2.0) + 340, roundf((screen.y - 720) / 2.0) + 24)
	if land.visible:
		land.fit(screen)
	hud.arrange(screen)

func open(new_state: GameState) -> void:
	state = new_state
	_load_area()

func say(speaker: String, text: String) -> void:
	if speech.visible:
		pending.append([speaker, text])
		return
	speech_name.text = speaker
	speech_text.text = text
	var tall := maxf(112.0, 36.0 + speech_text.get_minimum_size().y + 20.0)
	speech_text.size.y = tall - 54.0
	speech.size.y = tall
	speech.position.y = 708.0 - tall
	speech.show()
	_stop()
	hud.refresh_hint()

func dismiss() -> void:
	speech.hide()
	if not pending.is_empty():
		var next: Array = pending.pop_front()
		say(next[0], next[1])
	hud.refresh_hint()

func open_voice() -> void:
	if not _active() or speech.visible:
		return
	_stop()
	voice_edit.clear()
	voice_box.show()
	voice_edit.grab_focus()
	voice_edit.edit()  # sin esto, con una flecha pulsada no se puede escribir
	hud.refresh_hint()

func close_voice() -> void:
	voice_edit.release_focus()
	voice_box.hide()
	hud.refresh_hint()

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
	board.modulate = Color("d9a878") if state.flags.has("noche") else Color.WHITE
	land.visible = area.data.has("view")
	board.visible = not land.visible
	if land.visible:
		land.open(area, state)
	_stop()
	fit()
	_refresh()

func _stop() -> void:
	route.clear()
	route_target = {}
	walk_time = 0.0
	land.goal_mark = Vector2(-1, -1)
	if land.visible and land.hero != null:
		land.rest_hero()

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

## El centro de una casilla en la pantalla.
func cell_to_screen(c: Vector2i) -> Vector2:
	if land.visible:
		return land.cell_center(c)
	return board.position + (Vector2(c) + Vector2(0.5, 0.5)) * Art.TILE - camera()

## Dónde poner un cartelito sobre lo que hay en esa casilla.
func over(c: Vector2i) -> Vector2:
	return land.over(c) if land.visible else cell_to_screen(c) - Vector2(0, 34)

## Hacia dónde señala el mapa pequeño. Negativa si no hay nada que señalar.
func goal_cell() -> Vector2i:
	var goal := state.goal()
	for npc in area.npcs:
		if npc.id == goal:
			return npc.cell
	for cell: Vector2i in area.exits:
		if area.exits[cell].to == goal:
			return cell
	return Vector2i(-1, -1)

func _unhandled_input(event: InputEvent) -> void:
	if not _active():
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if speech.visible:
			dismiss()
			return
		var at: Vector2 = (make_input_local(event) as InputEventMouseButton).position
		if land.visible:
			click_cell(_pointed(at))
		elif Rect2(board.position, Art.BOARD).has_point(at):
			click_cell(Vector2i(((at - board.position + camera()) / Art.TILE).floor()))
	elif event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		if Land.step_reach(-1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1):
			fit()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_C:
		hud.toggle_sheet()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_Q:
		get_viewport().set_input_as_handled()
		open_voice()
	elif event is InputEventKey and event.pressed and not event.echo \
			and event.keycode in [KEY_E, KEY_ENTER, KEY_SPACE]:
		if speech.visible:
			dismiss()
		else:
			interact(area.interactable_near(state.pos))

## Lo que se señala en un exterior: alguien, algo, una casa entera (su puerta) o el suelo.
func _pointed(at: Vector2) -> Vector2i:
	var c := land.cell_at(at)
	if area.interactable_at(c).is_empty():
		var door := land.door_at(at)
		if door.x >= 0:
			return door
	return c

func click_cell(c: Vector2i) -> void:
	_stop()
	var thing := area.interactable_at(c)
	if thing.is_empty():
		route = area.path(state.cell(), c)
		if route.is_empty() and area.is_solid(c):  # un árbol, una valla, el agua: lo más cerca que se pueda
			route = area.path(state.cell(), Vector2i(area.free_spot(Vector2(c) + Vector2(0.5, 0.5)).floor()))
	elif area.interactable_near(state.pos) == thing:
		interact(thing)
	else:
		route = area.path_beside(state.cell(), c)
		if not route.is_empty():
			route_target = thing
	if land.visible and not route.is_empty():
		route = area.straighten(state.pos, route)
		land.goal_mark = route[-1]

func interact(thing: Dictionary) -> void:
	route_target = {}
	if thing.is_empty():
		return
	if land.visible:
		land.meet(thing.cell)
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
		if land.visible:
			land.move_hero(state.pos)
		_arrive()
	else:
		walk_time = 0.0
		if land.visible:
			land.rest_hero()
	if route.is_empty() and not route_target.is_empty():
		interact(route_target)
	hud.refresh_hint()
	board.queue_redraw()

func _stop_route_only() -> void:
	land.goal_mark = Vector2(-1, -1)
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
	if route.is_empty():
		land.goal_mark = Vector2(-1, -1)

func _arrive() -> void:
	var c := state.cell()
	if area.exits.has(c):
		var exit: Dictionary = area.exits[c]
		state.enter(exit.to, exit.at)
		if land.hero != null:
			land.hero.look = Actor.Look.FRONT  # se sale de las casas mirando al frente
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
	if state == null or land.visible:
		return
	var cam := camera()
	board.draw_rect(Rect2(Vector2.ZERO, Art.BOARD), Color("100e14"))
	var first := Vector2i((cam / Art.TILE).floor()) - Vector2i.ONE
	for y in range(maxi(0, first.y), mini(area.size.y, first.y + 13)):
		for x in range(maxi(0, first.x), mini(area.size.x, first.x + 18)):
			var c := Vector2i(x, y)
			var p := Vector2(c) * Art.TILE - cam
			Art.indoor(board, p, c, area.symbol(c), area.exits.has(c), area.floor_kind)
			if area.marks.has(c):
				Art.mark(board, p, c)
	for thing in area.objects:
		if thing.has("draw"):
			Art.on_table(board, Vector2(thing.cell) * Art.TILE - cam, thing.draw)
	if not route.is_empty():
		board.draw_rect(Rect2(Vector2(route[-1]) * Art.TILE - cam + Vector2(24, 24), Vector2(16, 16)), Color(1, 1, 1, 0.6))
	var people: Array[Dictionary] = [{"look": state.race, "at": state.pos - Vector2(0.5, 0.5), "me": true}]
	for who in area.npcs + area.foes:
		people.append({"look": who.look, "at": Vector2(who.cell)})
	var tint := Color(1.2, 1.25, 1.3) if state.flags.has("noche") else Color.WHITE  # de noche se aclaran para que el tinte no los apague
	people.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.at.y < b.at.y)
	for who in people:
		var bob := absf(sin(walk_time * 12.0)) * 4.0 if who.has("me") else 0.0
		Art.character(board, who.at * Art.TILE - cam, who.look, tint, bob)

func _refresh() -> void:
	hud.refresh()
	board.queue_redraw()
