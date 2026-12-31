class_name AbilityCard
extends Button
## Una habilidad en la barra: icono, tecla, lo que cuesta y cuánto falta para volver a usarla.

const SIZE := Vector2(120, 118)

var id: String
var number := 0
var cost := 0
var energy := 0
var wait := 0
var chosen := false

func setup(ability_id: String, key: int, unit: Unit, detail: String, can_use: bool, is_chosen: bool) -> void:
	id = ability_id
	number = key
	chosen = is_chosen
	var a := GameData.ability(id)
	cost = int(a.energy)
	energy = unit.energy
	wait = unit.cooldowns.get(id, 0)
	theme = Art.theme()
	custom_minimum_size = SIZE
	focus_mode = FOCUS_NONE
	clip_text = true
	text = "%s\n%s" % [a.name, detail]
	add_theme_font_size_override("font_size", 14)
	add_theme_constant_override("line_spacing", -3)
	icon = Art.image("icono_" + id)
	icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vertical_icon_alignment = VERTICAL_ALIGNMENT_TOP
	disabled = not can_use
	add_theme_color_override("icon_disabled_color", Color(0.42, 0.40, 0.46))
	if wait > 0:
		add_theme_color_override("font_disabled_color", Art.GOLD)
	if chosen:
		add_theme_stylebox_override("normal", Art.theme().get_stylebox("pressed", "Button"))
		add_theme_stylebox_override("hover", Art.theme().get_stylebox("pressed", "Button"))

func _draw() -> void:
	var font := Art.heading_font()
	draw_string(font, Vector2(9, 23), str(number), HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color("c9bfae") if not disabled else Color("6a6272"))
	for i in cost:  # una gema por punto de energía; apagada, si no la tienes
		draw_texture(Art.image("energia" if i < energy else "energia_vacia"), Vector2(SIZE.x - 25, 6 + i * 13))
	if wait > 0:
		draw_string_outline(font, Vector2(0, 47), str(wait), HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 38, 10, Color("120e16"))
		draw_string(font, Vector2(0, 47), str(wait), HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 38, Art.GOLD)
