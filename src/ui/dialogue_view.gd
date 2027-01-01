class_name DialogueView
extends Panel
## Muestra un Dialogue: texto, opciones con su probabilidad y la tirada de dado.

signal finished

const WIDE := 960.0
const FACE := Vector2(68, 74)

var dialogue: Dialogue
var busy := false
var speed := 1.0

var speaker: Label
var body: Label
var roll_label: Label
var choices: VBoxContainer
var _face := Control.new()
var _who: Array = []  # de quién es el retrato: [dibujo, carpeta]; vacío si no tiene

func _ready() -> void:
	theme = Art.theme()
	size = Vector2(WIDE, 200)
	_face.mouse_filter = MOUSE_FILTER_IGNORE
	_face.draw.connect(_draw_face)
	Art.place(_face, Vector2(20, 16), FACE, self)
	speaker = Art.label("", 22, Art.GOLD, true)
	Art.place(speaker, Vector2(20, 12), Vector2(400, 28), self)
	body = Art.label("", 18)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD
	Art.place(body, Vector2(20, 42), Vector2(WIDE - 40, 54), self)
	roll_label = Art.label("", 20)
	roll_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	Art.place(roll_label, Vector2(WIDE - 620, 12), Vector2(600, 28), self)
	choices = VBoxContainer.new()
	choices.add_theme_constant_override("separation", 2)
	Art.place(choices, Vector2(20, 104), Vector2(WIDE - 40, 10), self)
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
		var button := Art.slim(Art.button("%d. %s" % [i + 1, dialogue.label(options[i])], Vector2(WIDE - 40, 34), choose.bind(i)))
		button.alignment = HORIZONTAL_ALIGNMENT_LEFT
		choices.add_child(button)
	_arrange(options.size())

## El cuadro mide lo que ocupa lo que se dice.
func _arrange(count: int) -> void:
	_who = _portrait_of(speaker.text)
	_face.visible = not _who.is_empty()
	_face.queue_redraw()
	var left := 20.0 + (FACE.x + 16.0 if _face.visible else 0.0)
	var top := 42.0 if speaker.text != "" or _face.visible else 18.0
	speaker.position.x = left
	body.position = Vector2(left, top)
	body.size = Vector2(WIDE - left - 20.0, 0)
	var tall := body.get_minimum_size().y
	body.size.y = tall
	choices.position.y = maxf(top + tall, FACE.y + 16.0 if _face.visible else 0.0) + 12.0
	choices.size.y = 0
	size = Vector2(WIDE, choices.position.y + count * 36.0 + 16.0)

static func _portrait_of(who: String) -> Array:
	for area: Dictionary in GameData.table("areas").values():
		for npc: Dictionary in area.get("npcs", []):
			if npc.name == who and who != "":
				for folder: String in [Land.PEOPLE, Actor.FOLDER]:
					var kind: String = npc.get("sheet", npc.look)
					if ResourceLoader.exists(folder + kind + ".png"):
						return [kind, folder]
	return []

func _draw_face() -> void:
	if _who.is_empty():
		return
	_face.draw_rect(Rect2(Vector2.ZERO, FACE), Color("120e16"))
	_face.draw_rect(Rect2(Vector2(2, 2), FACE - Vector2(4, 4)), Color("33263f"))
	Actor.portrait(_face, _who[0], Rect2(Vector2(2, 6), FACE - Vector2(4, 8)), Color.WHITE, _who[1])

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
