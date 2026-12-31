class_name Art
extends RefCounted
## Dibujos provisionales y medidas del tablero, comunes a exploración y combate.

const TILE := 64  # casillas de 32x32 al doble de tamaño
const ORIGIN := Vector2(16, 16)
const BOARD := Vector2(896, 576)
const PANEL_X := 932.0
const GOLD := Color("e8c872")
const INK := Color("1b1620")
const PAPERS := 3
## 12x14. h pelo, s piel, o ojos, c ropa, d ropa oscura, b botas, w arma.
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
const ROOT_SPRITE: Array[String] = [
	"..d......d..",
	"..dd....dd..",
	"...dd..dd...",
	"....cccc....",
	"...cccccc...",
	"..cchhhhcc..",
	"..choohooh..",
	"..chhhhhhc..",
	"d.cchddhcc.d",
	"dcccccccccc.",
	".d.cccccc.d.",
	"..dccddccd..",
	".dd.d..d.dd.",
	"dd..d..d..dd",
]
const HEN_SPRITE: Array[String] = [
	"............",
	"............",
	"............",
	"............",
	"............",
	".......hh...",
	"......cccc..",
	"......cocss.",
	".cc...ccc...",
	".ccccccccc..",
	".cdccdcccc..",
	"..cddcccc...",
	"...cccc.....",
	"....s.s.....",
]
const LOOKS := {
	"gallina": {"scale": Vector2(0.75, 0.75), "h": "c8322e", "s": "e0a030", "c": "efe6d2", "hen": true, "unarmed": true},
	"raigon": {"scale": Vector2(1.25, 1.15), "h": "6f8f3a", "s": "6f8f3a", "c": "6b4a2c", "beast": true},
	"raicilla": {"scale": Vector2(0.8, 0.7), "h": "8fae4a", "s": "8fae4a", "c": "7d5a36", "beast": true},
	"buhonera": {"scale": Vector2(1, 0.96), "h": "3a2a5a", "s": "b87a50", "c": "7a4a9a", "unarmed": true},
	"mensajero": {"scale": Vector2(1, 0.92), "h": "2a2420", "s": "d9a57c", "c": "c8a030", "unarmed": true},
	"humano": {"scale": Vector2(1, 1), "h": "6b3f23", "s": "e8b48a", "c": "3f6fb0"},
	"enano": {"scale": Vector2(1.12, 0.78), "h": "c9702b", "s": "e3a67c", "c": "8a5a2f"},
	"orco": {"scale": Vector2(1.2, 1.1), "h": "2a2a2a", "s": "7da35a", "c": "7a4a35"},
	"bandido": {"scale": Vector2(1, 1), "h": "3a3a44", "s": "d9a57c", "c": "7c2f36"},
	"arquero": {"scale": Vector2(0.94, 0.96), "h": "8c6a2e", "s": "e0b088", "c": "4f6b3a"},
	"jefa": {"scale": Vector2(1.1, 1.08), "h": "a32638", "s": "c98f68", "c": "3b2745"},
	"heraldo": {"scale": Vector2(1, 1.04), "h": "d8b04a", "s": "e8b48a", "c": "b03a3a", "unarmed": true},
	"vecina": {"scale": Vector2(0.95, 0.96), "h": "4a2c1c", "s": "c98a5e", "c": "c98a3c", "unarmed": true},
	"abuelo": {"scale": Vector2(0.95, 0.9), "h": "d8d8d8", "s": "e0b088", "c": "5a6650", "unarmed": true},
	"tabernera": {"scale": Vector2(1.08, 1), "h": "8a3a20", "s": "e8b48a", "c": "e0d8c4", "unarmed": true},
}

static var _textures: Dictionary = {}
static var _theme: Theme
static var _made := 0  # botones hechos: decide qué papel le toca al siguiente
static var _frames: Dictionary = {}
static var _images: Dictionary = {}
static var _font: FontVariation
static var _heading: FontVariation

static func texture(kind: String) -> Texture2D:
	if not _textures.has(kind):
		var look: Dictionary = LOOKS[kind]
		var colors := {"h": Color(look.h), "s": Color(look.s), "c": Color(look.c), "d": Color(look.c).darkened(0.4),
			"o": Color("1a1420"), "b": Color("33241b")}
		if not look.has("unarmed"):
			colors["w"] = Color("c8ccd4")
		var sprite := ROOT_SPRITE if look.has("beast") else HEN_SPRITE if look.has("hen") else SPRITE
		var image := Image.create_empty(12, 14, false, Image.FORMAT_RGBA8)
		for y in sprite.size():
			for x in 12:
				if colors.has(sprite[y][x]):
					image.set_pixel(x, y, colors[sprite[y][x]])
		_textures[kind] = ImageTexture.create_from_image(image)
	return _textures[kind]

## base es la esquina superior izquierda de la casilla que ocupa.
static func character(ci: CanvasItem, base: Vector2, kind: String, tint := Color.WHITE, bob := 0.0) -> void:
	var look_scale: Vector2 = LOOKS[kind].scale
	var draw_size := Vector2(48, 56) * look_scale
	ci.draw_set_transform(base + Vector2(32, 58), 0, Vector2(1, 0.35))
	ci.draw_circle(Vector2.ZERO, 20 * look_scale.x, Color(0, 0, 0, 0.35))
	ci.draw_set_transform(Vector2.ZERO)
	ci.draw_texture_rect(texture(kind), Rect2(base + Vector2(32 - draw_size.x / 2, 60 - draw_size.y - bob), draw_size), false, tint)

static func wall(ci: CanvasItem, p: Vector2) -> void:
	ci.draw_rect(Rect2(p, Vector2(TILE, TILE)), Color("4a4450"))
	ci.draw_rect(Rect2(p, Vector2(TILE, 14)), Color("6a6272"))
	ci.draw_line(p + Vector2(0, 38), p + Vector2(TILE, 38), Color("37323d"), 3)

static func floor_tile(ci: CanvasItem, p: Vector2, c: Vector2i, kind := "madera") -> void:
	if kind == "tierra":
		ci.draw_rect(Rect2(p, Vector2(TILE, TILE)), Color("4f4033") if (c.x + c.y) % 2 == 0 else Color("4a3c30"))
		var h := absi(hash(c))
		ci.draw_rect(Rect2(p + Vector2(h % 50, h / 60 % 54), Vector2(10, 5)), Color("5f4e3e"))
		return
	ci.draw_rect(Rect2(p, Vector2(TILE, TILE)), Color("8a6844") if (c.x + c.y) % 2 == 0 else Color("826140"))
	for i in 3:
		ci.draw_line(p + Vector2(0, 21 * (i + 1)), p + Vector2(TILE, 21 * (i + 1)), Color("6f5236"), 2)

static func table(ci: CanvasItem, p: Vector2) -> void:
	ci.draw_rect(Rect2(p + Vector2(10, 36), Vector2(6, 22)), Color("4b301b"))
	ci.draw_rect(Rect2(p + Vector2(48, 36), Vector2(6, 22)), Color("4b301b"))
	ci.draw_rect(Rect2(p + Vector2(5, 16), Vector2(54, 24)), Color("b98448"))
	ci.draw_rect(Rect2(p + Vector2(5, 36), Vector2(54, 5)), Color("7d5429"))

## Lo que hay encima de una mesa.
static func on_table(ci: CanvasItem, p: Vector2, kind: String) -> void:
	if kind == "pan":
		ci.draw_rect(Rect2(p + Vector2(20, 14), Vector2(26, 14)), Color("8a5424"))
		ci.draw_rect(Rect2(p + Vector2(22, 12), Vector2(22, 12)), Color("d09a50"))
		return
	if kind == "cena":  # una vela, con colores por encima de 1 como las ventanas
		for radius: float in [142.0, 124.0, 106.0, 88.0, 70.0, 52.0, 34.0]:
			ci.draw_circle(p + Vector2(32, 20), radius, Color(1.9, 1.2, 0.5, 0.045))
		table(ci, p)
		ci.draw_rect(Rect2(p + Vector2(30, 6), Vector2(4, 10)), Color("e9e2d6"))
		ci.draw_rect(Rect2(p + Vector2(30, 0), Vector2(4, 6)), Color(1.2, 1.25, 0.9))
	# El último plato es siempre el vacío: más grande y hondo que los demás.
	var places: Array = {"plato": [32], "platos": [18, 45], "cena": [14, 29, 48]}[kind]
	for i in places.size():
		var at := p + Vector2(places[i], 26)
		var empty := i == places.size() - 1
		ci.draw_circle(at, 10 if empty else 7, Color("8f8778"))
		ci.draw_circle(at, 8 if empty else 5, (Color(1.15, 1.3, 1.6) if kind == "cena" else Color("f4eee2")) if empty else Color("e9e2d6"))
		ci.draw_circle(at, 5 if empty else 3, Color("c9bfae") if empty else Color("b06a30"))

static func flipped_table(ci: CanvasItem, p: Vector2) -> void:
	ci.draw_rect(Rect2(p + Vector2(4, 8), Vector2(56, 48)), Color("7d5429"))
	ci.draw_rect(Rect2(p + Vector2(9, 13), Vector2(46, 38)), Color("a3713c"))
	ci.draw_line(p + Vector2(9, 32), p + Vector2(55, 32), Color("7d5429"), 3)

static func door(ci: CanvasItem, p: Vector2) -> void:
	ci.draw_rect(Rect2(p + Vector2(10, 6), Vector2(44, 58)), Color("3a2415"))
	ci.draw_rect(Rect2(p + Vector2(14, 10), Vector2(36, 54)), Color("8a5a2f"))
	ci.draw_rect(Rect2(p + Vector2(42, 36), Vector2(5, 5)), Color("e0c060"))

static func indoor(ci: CanvasItem, p: Vector2, c: Vector2i, symbol: String, is_exit: bool, floor_kind := "madera") -> void:
	if symbol == "#" and not is_exit:
		wall(ci, p)
		return
	floor_tile(ci, p, c, floor_kind)
	if is_exit:
		ci.draw_rect(Rect2(p + Vector2(6, 6), Vector2(52, 52)), Color("e8d8a0", 0.5))
	match symbol:
		"T": table(ci, p)
		"Z":
			ci.draw_rect(Rect2(p + Vector2(6, 0), Vector2(52, 64)), Color("5b3a20"))
			ci.draw_rect(Rect2(p + Vector2(10, 4), Vector2(44, 60)), Color("a83c46"))
		"C":
			ci.draw_rect(Rect2(p + Vector2(12, 10), Vector2(40, 46)), Color("8a5a2f"))
			ci.draw_rect(Rect2(p + Vector2(12, 18), Vector2(40, 5)), Color("4a4a52"))
			ci.draw_rect(Rect2(p + Vector2(12, 42), Vector2(40, 5)), Color("4a4a52"))

static func outdoor(ci: CanvasItem, p: Vector2, c: Vector2i, symbol: String) -> void:
	var full := Rect2(p, Vector2(TILE, TILE))
	ci.draw_rect(full, Color("5d8a45") if (c.x + c.y) % 2 == 0 else Color("598542"))
	var h := absi(hash(c))
	ci.draw_rect(Rect2(p + Vector2(h % 52, h / 60 % 52), Vector2(4, 8)), Color("6fa052"))
	match symbol:
		",":
			ci.draw_rect(full, Color("b0905e"))
			ci.draw_rect(Rect2(p + Vector2(h % 50, h / 60 % 50), Vector2(8, 5)), Color("9a7c4e"))
		"F":
			for i in 3:
				ci.draw_rect(Rect2(p + Vector2(10 + 18 * i, 20 + (h >> i) % 24), Vector2(8, 8)), Color("f0d860") if i == 1 else Color("e887a8"))
		"W":
			ci.draw_rect(full, Color("3d78b0"))
			ci.draw_rect(Rect2(p + Vector2(h % 36, h / 60 % 56), Vector2(22, 4)), Color("6aa4d4"))
		"T":
			ci.draw_rect(Rect2(p + Vector2(26, 40), Vector2(12, 22)), Color("5b3a20"))
			ci.draw_rect(Rect2(p + Vector2(6, 8), Vector2(52, 38)), Color("2f5c34"))
			ci.draw_rect(Rect2(p + Vector2(14, 0), Vector2(36, 22)), Color("3c7040"))
		"R":
			ci.draw_rect(full, Color("a04a38"))
			for i in 4:
				ci.draw_line(p + Vector2(0, 16 * i + 2), p + Vector2(TILE, 16 * i + 2), Color("7f3729"), 3)
		"H", "D":
			ci.draw_rect(full, Color("d8c49c"))
			ci.draw_rect(Rect2(p, Vector2(TILE, 6)), Color("6b4a2c"))
			ci.draw_rect(Rect2(p + Vector2(0, 58), Vector2(TILE, 6)), Color("7a7068"))
			if symbol == "D":
				door(ci, p)
			else:
				ci.draw_rect(Rect2(p + Vector2(18, 18), Vector2(28, 26)), Color("6b4a2c"))
				ci.draw_rect(Rect2(p + Vector2(22, 22), Vector2(20, 18)), Color("8fc0d8"))

## Sobresale de su casilla: se dibuja después del suelo.
static func oak(ci: CanvasItem, p: Vector2) -> void:
	ci.draw_rect(Rect2(p + Vector2(20, 30), Vector2(24, 34)), Color("4b301b"))
	ci.draw_rect(Rect2(p + Vector2(-14, -22), Vector2(92, 56)), Color("4c6b2a"))
	ci.draw_rect(Rect2(p + Vector2(0, -34), Vector2(64, 36)), Color("66883a"))
	ci.draw_rect(Rect2(p + Vector2(46, 56), Vector2(18, 8)), Color("6b4a2c"))

## Señales que dejan las decisiones del jugador en el mapa.
static func mark(ci: CanvasItem, p: Vector2, c: Vector2i, kind: String) -> void:
	match kind:
		"luz":  # colores por encima de 1: el tinte de la noche los oscurece
			ci.draw_rect(Rect2(p + Vector2(2, 6), Vector2(60, 52)), Color(1.6, 1.1, 0.4, 0.15))
			ci.draw_rect(Rect2(p + Vector2(12, 14), Vector2(40, 34)), Color(1.6, 1.1, 0.4, 0.3))
			ci.draw_rect(Rect2(p + Vector2(22, 22), Vector2(20, 18)), Color(2.1, 1.7, 0.7))
		"quemado":
			ci.draw_rect(Rect2(p, Vector2(TILE, TILE)), Color(0.07, 0.05, 0.05, 0.78))
			var h := absi(hash(c))
			ci.draw_rect(Rect2(p + Vector2(h % 50, 20 + h / 60 % 36), Vector2(8, 6)), Color("e0702a"))
			ci.draw_rect(Rect2(p + Vector2(h / 7 % 50, h / 90 % 30), Vector2(12, 12)), Color(0.5, 0.5, 0.52, 0.35))
		"roto":
			floor_tile(ci, p, c)
			ci.draw_line(p + Vector2(8, 50), p + Vector2(38, 28), Color("b98448"), 9)
			ci.draw_line(p + Vector2(28, 54), p + Vector2(56, 44), Color("7d5429"), 8)
			ci.draw_line(p + Vector2(40, 20), p + Vector2(52, 30), Color("4b301b"), 6)

## Carga una imagen y la conserva: las que se pintan a mano salen en blanco si nadie las guarda.
static func picture(path: String) -> Texture2D:
	if not _images.has(path):
		_images[path] = load(path)
	return _images[path]

static func image(name: String) -> Texture2D:
	return picture("res://assets/img/interfaz/%s.png" % name)

## Marco de nueve partes a partir de una imagen de tools/arte/interfaz.py. El centro se repite, no se estira.
static func frame(name: String, edge := 14.0, inside := 8.0) -> StyleBoxTexture:
	if not _frames.has(name):
		var box := StyleBoxTexture.new()
		box.texture = image(name)
		box.set_texture_margin_all(edge)
		box.set_content_margin_all(inside)
		box.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
		box.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
		_frames[name] = box
	return _frames[name]

## Letra de los textos, con cifras alineadas.
static func font() -> Font:
	if _font == null:
		_font = _variation("res://assets/fuentes/Alegreya.ttf")
		_font.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): 500}
	return _font

## Letra de títulos y cifras grandes.
static func heading_font() -> Font:
	if _heading == null:
		_heading = _variation("res://assets/fuentes/AlegreyaSC-Bold.ttf")
	return _heading

static func _variation(path: String) -> FontVariation:
	var f := FontVariation.new()
	f.base_font = load(path)
	f.opentype_features = {TextServerManager.get_primary_interface().name_to_tag("lnum"): 1}
	f.spacing_space = 1  # los espacios de Alegreya son muy estrechos
	return f

static func _field(border: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = Color("120e16")
	box.border_color = border
	box.set_border_width_all(2)
	box.set_content_margin_all(6)
	return box

## Aspecto común de botones y paneles. Se asigna a cada control porque los
## nodos Node2D intermedios cortan la herencia del tema.
static func theme() -> Theme:
	if _theme != null:
		return _theme
	var t := Theme.new()
	_theme = t
	t.default_font = font()
	t.default_font_size = 17
	for k in PAPERS:  # tiras de papel rotas de formas distintas, para que dos vecinas no sean iguales
		t.set_type_variation("Papel%d" % k, "Button")
		for state: String in ["normal", "hover", "pressed", "disabled", "focus"]:
			t.set_stylebox(state, "Papel%d" % k, frame("boton_%d_%s" % [k, state]))
	for state: String in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(state, "Button", INK)  # tinta sobre papel
	t.set_color("font_disabled_color", "Button", Color("a89c88"))
	t.set_stylebox("normal", "LineEdit", _field(Color("8f6c42")))
	t.set_stylebox("focus", "LineEdit", _field(GOLD))
	t.set_color("font_color", "LineEdit", Color("f0e2c0"))
	t.set_stylebox("panel", "Panel", frame("panel", 18.0, 16.0))
	return t

static func label(text: String, font_size: int, color := Color("e9e2d6"), heading := false) -> Label:
	var l := Label.new()
	if heading:
		l.add_theme_font_override("font", heading_font())
	l.text = text
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

## focusable: se puede elegir con el teclado (menús). En el juego no, para no robar teclas.
static func button(text: String, minimum: Vector2, action: Callable, focusable := false) -> Button:
	var b := Button.new()
	b.theme = theme()
	b.theme_type_variation = "Papel%d" % (_made % PAPERS)
	_made += 1
	b.text = text
	b.custom_minimum_size = minimum
	b.focus_mode = Control.FOCUS_ALL if focusable else Control.FOCUS_NONE
	b.pressed.connect(action)
	return b

## El mismo botón con menos aire por arriba y por abajo, para listas.
static func slim(b: Button) -> Button:
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		var box := theme().get_stylebox(state, b.theme_type_variation).duplicate() as StyleBoxTexture
		box.content_margin_top = 2
		box.content_margin_left = 24
		box.content_margin_right = 20
		box.content_margin_bottom = 5
		b.add_theme_stylebox_override(state, box)
	return b

static func line_edit(limit: int, placeholder: String) -> LineEdit:
	var edit := LineEdit.new()
	edit.max_length = limit
	edit.placeholder_text = placeholder
	edit.add_theme_font_size_override("font_size", 20)
	return edit

static func place(control: Control, at: Vector2, control_size: Vector2, parent: Node) -> void:
	control.theme = theme()
	parent.add_child(control)
	control.position = at
	control.size = control_size
