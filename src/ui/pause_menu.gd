class_name PauseMenu
extends CanvasLayer
## Esc detiene el juego y ofrece salir; F11 o Alt+Intro cambian entre pantalla completa y ventana.
## Va el primero entre sus hermanos, para que Esc le llegue solo si nadie más lo ha usado.

const WINDOW := Vector2i(1280, 720)
const SURE := "Pulsa otra vez para salir"

var _veil := ColorRect.new()
var _page := Control.new()
var _screen_button: Button
var _resume: Button
var _quit: Button
var _before: Control  # quien tenía el teclado al abrir
var _writing := false

func _ready() -> void:
	layer = 10
	process_mode = PROCESS_MODE_ALWAYS
	_veil.color = Color(0.05, 0.04, 0.07, 0.82)
	add_child(_veil)
	_veil.add_child(_page)
	var title := Art.label("Pausa", 44, Art.GOLD, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(title, Vector2(0, 170), Vector2(1280, 60), _page)
	_resume = Art.button("Seguir", Vector2(300, 52), close, true)
	Art.place(_resume, Vector2(490, 260), Vector2(300, 52), _page)
	_screen_button = Art.button("", Vector2(300, 52), toggle_screen, true)
	Art.place(_screen_button, Vector2(490, 324), Vector2(300, 52), _page)
	_quit = Art.button("", Vector2(300, 52), _ask_quit, true)
	_quit.mouse_exited.connect(_calm)
	_quit.focus_exited.connect(_calm)
	Art.place(_quit, Vector2(490, 388), Vector2(300, 52), _page)
	_calm()
	var notes := Art.label("Si sales, pierdes la partida: todavía no se guarda.\nEn las peleas, la rueda del ratón acerca y aleja la cámara.", 17, Color("c9bfae"))
	notes.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(notes, Vector2(0, 466), Vector2(1280, 60), _page)
	get_viewport().size_changed.connect(_fit)
	_fit()
	_veil.hide()

func _fit() -> void:
	_veil.size = _veil.get_viewport_rect().size
	_page.position = ((_veil.size - Vector2(WINDOW)) / 2.0).round()
	_screen_button.text = "Jugar en ventana (F11)" if _is_full() else "Pantalla completa (F11)"

func is_open() -> bool:
	return _veil.visible

func open() -> void:
	_before = get_viewport().gui_get_focus_owner()
	_writing = _before is LineEdit and (_before as LineEdit).is_editing()
	get_tree().paused = true
	_calm()
	_fit()
	_veil.show()
	_resume.grab_focus()

func close() -> void:
	_veil.hide()
	get_tree().paused = false
	if is_instance_valid(_before) and _before.is_visible_in_tree():
		_before.grab_focus()
		if _writing:
			(_before as LineEdit).edit()
	_before = null

## Salir pierde la partida: hace falta pulsar dos veces seguidas.
func _ask_quit() -> void:
	if _quit.text == SURE:
		get_tree().quit()
	_quit.text = SURE

func _calm() -> void:
	_quit.text = "Salir del juego"

func _is_full() -> bool:
	return DisplayServer.window_get_mode() in [DisplayServer.WINDOW_MODE_FULLSCREEN, DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN]

func toggle_screen() -> void:
	if _is_full():
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		get_window().size = WINDOW
		get_window().move_to_center()
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	_fit()

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and (event.keycode == KEY_F11 or (event.keycode == KEY_ENTER and event.alt_pressed)):
		get_viewport().set_input_as_handled()
		toggle_screen()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		get_viewport().set_input_as_handled()
		if is_open():
			close()
		else:
			open()
