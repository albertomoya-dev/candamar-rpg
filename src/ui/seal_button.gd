class_name SealButton
extends Button
## El sello de lacre que cierra el turno.

var asking := false:  # espera la segunda pulsación
	set(value):
		if value != asking:
			asking = value
			queue_redraw()

func _init() -> void:
	focus_mode = FOCUS_NONE
	mouse_entered.connect(queue_redraw)
	mouse_exited.connect(queue_redraw)
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())

func _draw() -> void:
	var tone := 0.42 if disabled else 1.0 if is_hovered() else 0.88
	draw_texture(Art.image("lacre"), Vector2(0, 2 if button_pressed else 0), Color(tone, tone, tone))
	var ink := Color("8a8290") if disabled else Color("ffb04a") if asking else Color("efe6d2")
	draw_string(Art.heading_font(), Vector2(88, 36), "¿Seguro?" if asking else "Terminar turno", HORIZONTAL_ALIGNMENT_LEFT, -1, 17, ink)
	draw_string(Art.font(), Vector2(88, 57), "Pulsa otra vez" if asking else "Espacio", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, ink.darkened(0.15))
