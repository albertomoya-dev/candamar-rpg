class_name DialogueView
extends Panel
## Muestra un Dialogue: texto, opciones con su probabilidad y la tirada de dado.

signal finished

const PLACE := Vector2(16, 412)

var dialogue: Dialogue
var busy := false
var speed := 1.0

var speaker: Label
var body: Label
var roll_label: Label
var choices: VBoxContainer

func _ready() -> void:
	theme = Art.theme()
	position = PLACE
	size = Vector2(1248, 296)
	speaker = Art.label("", 20, Art.GOLD)
	Art.place(speaker, Vector2(20, 12), Vector2(800, 28), self)
	body = Art.label("", 18)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(body, Vector2(20, 42), Vector2(1208, 54), self)
	roll_label = Art.label("", 20)
	roll_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(roll_label, Vector2(428, 12), Vector2(800, 28), self)
	choices = VBoxContainer.new()
	choices.add_theme_constant_override("separation", 4)
	Art.place(choices, Vector2(20, 104), Vector2(1208, 180), self)
	hide()

func start(new_dialogue: Dialogue) -> void:
	dialogue = new_dialogue
	busy = false
	roll_label.text = ""
	show()
	_refresh()

func choose(index: int) -> void:
	if not visible or busy or index < 0 or index >= dialogue.options().size():
		return
	busy = true
	_set_enabled(false)
	roll_label.text = ""
	var roll := dialogue.choose(index)
	if not roll.is_empty():
		await _animate(roll)
	busy = false
	if dialogue.finished:
		hide()
		finished.emit()
	else:
		_refresh()

func _animate(roll: Dictionary) -> void:
	roll_label.add_theme_color_override("font_color", Color("e9e2d6"))
	for i in 12:
		roll_label.text = "Dado: %d" % randi_range(1, 20)
		await get_tree().create_timer(0.06 / speed, false).timeout
	roll_label.text = "%s: %d + %d = %d contra %d. %s" % [roll.skill, roll.die, roll.bonus, roll.total, roll.dc,
		"¡Éxito!" if roll.success else "Fallo"]
	roll_label.add_theme_color_override("font_color", Color("7ed687") if roll.success else Color("e06070"))
	await get_tree().create_timer(0.9 / speed, false).timeout

func _refresh() -> void:
	speaker.text = dialogue.node.speaker
	body.text = dialogue.text()
	for child in choices.get_children():
		choices.remove_child(child)
		child.queue_free()
	var options := dialogue.options()
	for i in options.size():
		var button := Art.slim(Art.button("%d. %s" % [i + 1, dialogue.label(options[i])], Vector2(1208, 32), choose.bind(i)))
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		choices.add_child(button)

func _set_enabled(enabled: bool) -> void:
	for child: Button in choices.get_children():
		child.disabled = not enabled

func _unhandled_key_input(event: InputEvent) -> void:
	if not visible or not event.pressed or event.echo or event.keycode == KEY_ESCAPE:
		return
	get_viewport().set_input_as_handled()
	if event.keycode >= KEY_1 and event.keycode <= KEY_9:
		choose(event.keycode - KEY_1)
	elif event.keycode in [KEY_E, KEY_ENTER, KEY_SPACE] and dialogue.options().size() == 1:
		choose(0)
