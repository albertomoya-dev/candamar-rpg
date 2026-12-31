class_name AbilityCard
extends Button
## Una habilidad: un papel clavado en el paño. Dice qué hace, qué cuesta y, si no sirve ahora, por qué.

const SIZE := Vector2(120, 118)
const INK := Color("1b1620")
const PALE := Color("efe6d2")

var id: String
var number := 1
var detail := ""
var reason := ""  # por qué no se puede usar; vacío si se puede
var idle := false  # se puede usar, pero desde aquí no alcanza a nadie
var blocked := false  # no se puede usar, ni siquiera para mirar su alcance
var chosen := false
var faded := false  # hay otra elegida
var cost := 0
var energy := 0
var cooldown := 0
var wait := 0

func _init() -> void:
	custom_minimum_size = SIZE
	focus_mode = FOCUS_NONE
	mouse_entered.connect(queue_redraw)
	mouse_exited.connect(queue_redraw)
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())

func _draw() -> void:
	var tone := 0.96
	if chosen:
		tone = 1.0
	elif blocked:
		tone = 0.40
	elif idle or faded:
		tone = 0.80
	elif is_hovered():
		tone = 1.0
	var up := Vector2(0, -8 if chosen else -3 if is_hovered() and not blocked else 0)
	var tint := Color(tone, tone, tone)
	var text := INK if tone > 0.7 else PALE if not blocked else Color("b8ac98")
	if chosen:
		draw_texture(Art.image("papel_%d_luz" % number), up - Vector2(4, 4))
	draw_texture(Art.image("papel_%d" % number), up, tint)
	draw_string(Art.heading_font(), up + Vector2(11, 26), str(number), HORIZONTAL_ALIGNMENT_LEFT, -1, 17, text)
	draw_texture(Art.image("icono_" + id), up + Vector2(36, 13), Color(tint.lightened(0.1), 0.62 if idle and not chosen else 1.0))
	for i in cost:  # una gema por punto de energía; hueca, si no la tienes
		draw_texture(Art.image("energia" if i < energy else "energia_vacia"), up + Vector2(SIZE.x - 28, 10 + i * 13), tint)
	draw_string(Art.heading_font(), up + Vector2(4, 80), GameData.ability(id).name, HORIZONTAL_ALIGNMENT_CENTER, SIZE.x - 8, 16, text)
	if wait > 0:
		draw_string_outline(Art.heading_font(), up + Vector2(0, 52), str(wait), HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 38, 10, INK)
		draw_string(Art.heading_font(), up + Vector2(0, 52), str(wait), HORIZONTAL_ALIGNMENT_CENTER, SIZE.x, 38, Art.GOLD)
	var line := reason if reason != "" else detail
	var glass := cooldown > 0 and reason == ""  # reloj de arena: turnos que tarda en volver
	var wide := Art.font().get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	var turns := str(cooldown)
	var left := roundf((SIZE.x - wide - (42.0 if glass else 0.0)) / 2.0)
	draw_string(Art.font(), up + Vector2(left, 99), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, text)
	if glass:
		draw_texture(Art.image("espera"), up + Vector2(left + wide + 8, 83), tint)
		draw_string(Art.font(), up + Vector2(left + wide + 31, 99), turns, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, text)
