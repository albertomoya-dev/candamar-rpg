class_name Stage
extends Control
## El lienzo pequeño donde se dibuja el mundo: suelo, piezas, personajes, efectos y luz.
## Llena la pantalla entera, sea cual sea su forma. No sabe nada de reglas.

const REACH: Array[float] = [360.0, 480.0, 720.0]  # píxeles de mundo que caben de arriba abajo: cerca, normal y lejos
const CELL := Vector2(32, 24)
const FOOT := Vector2(16, 17)  # dónde pisa un personaje dentro de su casilla
const RISE := 40.0  # lo que sube el muro del fondo en la imagen del suelo
const OUTSIDE := Vector2(640, 272)  # dónde cae la sala dentro de la imagen de alrededores
const FOLDER := "res://assets/img/lugares/"
const TINTS := {"fuego": Vector3(1.0, 0.63, 0.29), "dia": Vector3(0.78, 0.86, 1.0), "setas": Vector3(0.55, 0.95, 0.70), "runas": Vector3(0.45, 0.95, 0.95)}

class Glow:
	var at: Vector2
	var radius: float
	var power: float
	var tint: Vector3
	var left := INF  # segundos que le quedan; al apagarse baja poco a poco
	var total := 1.0

var origin := Vector2(0, RISE)  # la sala empieza en el (0, 0) del mundo
var zoom := 2.0  # del lienzo a las medidas de la interfaz
var canvas := Vector2(640, 360)
static var reach := 1  # lo que ha elegido el jugador con la rueda; vale para todas las peleas
var place: Dictionary
var fx := Effects.new()
var actors: Array[Actor] = []
var speed := 1.0
var watched: Array[Actor] = []  # a quienes ninguna criatura enorme debe tapar
var paint_ground := Callable()  # lo que quien la usa dibuja en el suelo
var paint_over := Callable()  # y por encima de la luz

var _view := SubViewport.new()
var _root := Node2D.new()
var _outside := Sprite2D.new()
var _meadow := Node2D.new()
var _tufts: Array = []  # matas que mueve el viento: [x, y, clase]
var _floor := Sprite2D.new()
var _background := ColorRect.new()
var _picture := TextureRect.new()
var _map := Vector2.ZERO
var _pan := Vector2.ZERO  # lo que se corre el mundo para centrar la sala
var _ground := Node2D.new()
var _world := Node2D.new()
var _over := Node2D.new()
var _shade := ColorRect.new()
var _glows: Array[Glow] = []
var _tall: Array[Node2D] = []
var _tables: Dictionary = {}
var _clock := 0.0
var _shake := 0.0
var _frozen := 0.0

func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_view.disable_3d = true
	_view.snap_2d_transforms_to_pixel = true
	_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(_view)
	_background.color = Color("0d0a10")
	_background.z_index = -10
	_view.add_child(_background)
	_view.add_child(_root)
	_floor.centered = false
	_outside.centered = false
	_outside.z_index = -5
	_meadow.z_index = -4
	_meadow.draw.connect(_draw_meadow)
	_world.y_sort_enabled = true
	_ground.draw.connect(_draw_ground)
	_floor.z_index = -3  # entre el suelo y los vivos quedan los caídos, en -1
	_ground.z_index = -2
	for node: Node2D in [_outside, _meadow, _floor, _ground, _world, fx.lit]:
		_root.add_child(node)
	var light := CanvasLayer.new()
	_view.add_child(light)
	_shade.material = ShaderMaterial.new()
	(_shade.material as ShaderMaterial).shader = load("res://src/ui/luz.gdshader")
	light.add_child(_shade)
	var above := CanvasLayer.new()
	above.layer = 2
	_view.add_child(above)
	_over.draw.connect(func() -> void:
		if paint_over.is_valid():
			paint_over.call(_over))
	above.add_child(fx.bright)
	above.add_child(_over)
	add_child(fx)
	_picture.texture = _view.get_texture()
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_picture.material = ShaderMaterial.new()
	(_picture.material as ShaderMaterial).shader = _sharp()
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_picture)
	visibility_changed.connect(_sleep_when_hidden)
	_sleep_when_hidden()

## Píxeles nítidos e iguales también cuando la ventana no es múltiplo exacto (1366x768).
static func _sharp() -> Shader:
	var shader := Shader.new()
	shader.code = """shader_type canvas_item;
void fragment() {
	vec2 size = 1.0 / TEXTURE_PIXEL_SIZE;
	vec2 at = UV * size;
	vec2 seam = floor(at + 0.5);
	COLOR = texture(TEXTURE, (seam + clamp((at - seam) / fwidth(at), -0.5, 0.5)) / size);
}"""
	return shader

func _sleep_when_hidden() -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if is_visible_in_tree() else SubViewport.UPDATE_DISABLED

# --- Cámara ---

## Ajusta el lienzo a la pantalla y centra la sala a la altura 'middle'. Las dos medidas, en unidades de interfaz.
## Si puede, cada píxel del mundo ocupa un número entero de píxeles de pantalla.
## En pantallas muy altas manda que quepa la sala; en las muy anchas, que lleguen los alrededores.
func fit(screen: Vector2, middle: float) -> void:
	var real := get_viewport().get_stretch_transform().get_scale().y  # píxeles de pantalla por unidad de interfaz
	var least := screen.x * real / _outside.texture.get_width()
	var most := screen.x * real / (_map.x * CELL.x)
	var wish := clampf(screen.y * real / REACH[reach], least, most)
	var whole := maxf(1.0, roundf(wish))
	zoom = (whole if whole >= least and whole <= most and absf(whole / wish - 1.0) < 0.17 else wish) / real
	canvas = (screen / zoom).ceil()
	size = screen
	_view.size = canvas
	_background.size = canvas
	_shade.size = canvas
	(_shade.material as ShaderMaterial).set_shader_parameter("size", canvas)
	_picture.size = canvas * zoom
	var center := origin + Vector2(_map.x * CELL.x, _map.y * CELL.y - RISE) / 2.0
	_pan = (Vector2(canvas.x / 2.0, middle / zoom) - center).round()
	_follow(_pan)
	_light()  # también en pausa, cuando no corre _process
	_meadow.queue_redraw()

func _follow(at: Vector2) -> void:
	_root.position = at
	_over.position = at
	fx.bright.position = at

## Acerca (-1) o aleja (1) la cámara. Devuelve si ha cambiado.
static func step_reach(way: int) -> bool:
	var before := reach
	reach = clampi(reach + way, 0, REACH.size() - 1)
	return reach != before

# --- Montaje ---

## Prepara un lugar. walls y tables son casillas del mapa.
func open(id: String, map_size: Vector2i, walls: Array, tables: Array) -> void:
	place = GameData.table("scenery")[id]
	for child in _world.get_children():
		child.queue_free()
	fx.clear()
	actors.clear()
	watched.clear()
	_tall.clear()
	_tables.clear()
	_glows.clear()
	_shake = 0.0
	_frozen = 0.0
	_map = Vector2(map_size)
	_floor.texture = load(FOLDER + place.floor + ".png")
	_floor.position = origin - Vector2(0, RISE)
	_outside.texture = load(FOLDER + place.floor + "_fuera.png")
	_outside.position = -OUTSIDE
	_tufts = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + place.floor + "_fuera.json")).tufts
	for lamp: Dictionary in place.lamps:
		glow(spot(lamp.at), lamp.radius, lamp.power, lamp.tint)
	for prop: Dictionary in place.get("props", []):
		_piece(prop.img, spot(prop.at))
	for cell: Vector2i in walls:
		if cell.x > 0 and cell.y > 0 and cell.x < map_size.x - 1 and cell.y < map_size.y - 1:
			var img: String = place.pieces.get("%d,%d" % [cell.x, cell.y], "pilar2")
			if img != "":
				_piece(img, _cell_base(cell))
	for i in tables.size():
		_tables[tables[i]] = _piece("mesa_%d" % (i % 3 + 1), _cell_base(tables[i]))

func _cell_base(cell: Vector2i) -> Vector2:
	return spot([cell.x + 0.5, cell.y + 0.9])

## De casillas (con decimales) a píxeles del lienzo.
func spot(cells: Array) -> Vector2:
	return (origin + Vector2(cells[0], cells[1]) * CELL).round()

func foot(cell: Vector2) -> Vector2:
	return origin + cell * CELL + FOOT

## De las medidas de la interfaz a la casilla, y al revés (al centro).
func cell_at(ui: Vector2) -> Vector2i:
	return Vector2i(((ui / zoom - _pan - origin) / CELL).floor())

func cell_center(cell: Vector2i) -> Vector2:
	return (_pan + origin + (Vector2(cell) + Vector2(0.5, 0.5)) * CELL) * zoom

func to_ui(at: Vector2) -> Vector2:
	return (at + _root.position) * zoom

## Lo mismo, sin las sacudidas: para lo que hay que leer.
func to_ui_still(at: Vector2) -> Vector2:
	return (at + _pan) * zoom

## Si ese punto de la pantalla cae sobre el cuerpo del personaje.
func touches(actor: Actor, ui: Vector2) -> bool:
	var local := ui / zoom - _root.position - actor.position
	return absf(local.x) <= 13.0 and local.y <= 4.0 and local.y >= -actor.height()

func add_actor(kind: String, cell: Vector2) -> Actor:
	var actor := Actor.new(kind)
	actor.position = foot(cell)
	actor.lying = actors.size() % 2
	actors.append(actor)
	_world.add_child(actor)
	return actor

## Una pieza apoyada en ese punto: decide sola qué queda delante.
func _piece(img: String, at: Vector2) -> Node2D:
	var node := Node2D.new()
	node.position = at
	_world.add_child(node)
	_dress(node, img)
	return node

func _dress(node: Node2D, img: String) -> void:
	for child in node.get_children():
		child.free()
	var sprite := Sprite2D.new()
	sprite.texture = load(FOLDER + img + ".png")
	sprite.centered = false
	sprite.offset = Vector2(-floorf(sprite.texture.get_width() / 2.0), -sprite.texture.get_height() + 2)
	node.add_child(sprite)
	if sprite.texture.get_height() > 40 and node not in _tall:
		_tall.append(node)

## La mesa salta, gira y queda de canto.
func flip_table(cell: Vector2i) -> void:
	var node: Node2D = _tables.get(cell)
	if node == null:
		return
	var rest := node.position
	_dress(node, "mesa_vuelo")
	fx.dust(rest, 8)
	var tween := create_tween()
	tween.tween_property(node, "position:y", rest.y - 9, 0.10 / speed)
	tween.tween_property(node, "position:y", rest.y, 0.09 / speed)
	await tween.finished
	_dress(node, "mesa_volcada")
	fx.dust(rest, 14)
	fx.splinters(rest, 5)
	shake(0.10)

## Raíces que revientan el suelo: las puntas salen por detrás de quien está encima
## y solo una franja baja queda por delante, para que se le siga viendo.
func sprout(at: Vector2, seconds: float) -> void:
	const FRAMES := 5
	const FRONT := 11
	var texture := Art.picture(Effects.FOLDER + "brote.png")
	var size_ := Vector2(texture.get_width() / float(FRAMES), texture.get_height())
	for front: bool in [false, true]:
		var node := Node2D.new()
		node.position = at + Vector2(0, 0.6 if front else -0.6)
		node.set_meta("frame", 0)
		node.draw.connect(func() -> void:
			var top := size_.y - FRONT if front else 0.0
			var tall := float(FRONT) if front else size_.y - FRONT
			node.draw_texture_rect_region(texture, Rect2(-size_.x / 2, top - size_.y + 5, size_.x, tall), Rect2(int(node.get_meta("frame")) * size_.x, top, size_.x, tall)))
		_world.add_child(node)
		var tween := node.create_tween()
		for i in FRAMES:
			tween.tween_callback(func() -> void:
				node.set_meta("frame", i)
				node.queue_redraw())
			tween.tween_interval(seconds / FRAMES / speed)
		tween.tween_callback(node.queue_free)

# --- Luz, sacudida y pausa ---

func glow(at: Vector2, radius: float, power: float, tint: String, seconds := INF) -> Glow:
	var g := Glow.new()
	g.at = at
	g.radius = radius
	g.power = power
	g.tint = TINTS[tint]
	g.left = seconds
	g.total = seconds
	_glows.append(g)
	return g

func dim(g: Glow) -> void:
	_glows.erase(g)

func shake(seconds: float) -> void:
	_shake = maxf(_shake, seconds)

## Detiene un instante a todos en el momento del golpe.
func freeze(seconds: float) -> void:
	_frozen = seconds / speed

func _process(delta: float) -> void:
	if place.is_empty() or not is_visible_in_tree():
		return
	_clock += delta
	_frozen = maxf(0.0, _frozen - delta)
	_shake = maxf(0.0, _shake - delta * speed)
	_follow(_pan + (Vector2(randi_range(-2, 2), randi_range(-1, 1)) if _shake > 0.0 else Vector2.ZERO))
	fx.speed = speed
	for actor in actors:
		actor.speed = 0.0 if _frozen > 0.0 else speed
	if _frozen <= 0.0:
		fx.advance(delta * speed)
	for g in _glows:
		g.left -= delta * speed
	_glows = _glows.filter(func(g: Glow) -> bool: return g.left > 0.0)
	_see_through(delta)
	_light()
	_ground.queue_redraw()
	_over.queue_redraw()
	if int(_clock * 8.0) != int((_clock - delta) * 8.0):  # el viento, a ocho dibujos por segundo
		_meadow.queue_redraw()

## Lo que tapa a un personaje se vuelve translúcido.
func _see_through(delta: float) -> void:
	for node in _tall:
		var sprite := node.get_child(0) as Sprite2D
		var hides := actors.any(func(a: Actor) -> bool:
			var gap := node.position - a.position
			return a.gesture != "muerto" and gap.y > 0 and gap.y < sprite.texture.get_height() - 8 and absf(gap.x) < sprite.texture.get_width() * 0.5)
		sprite.modulate.a = move_toward(sprite.modulate.a, 0.38 if hides else 1.0, delta * 4.0)
	for big in actors:  # las criaturas enormes no esconden a quien importa en ese momento
		if big.height() < 50.0:
			continue
		var covers := big.gesture != "muerto" and watched.any(func(a: Actor) -> bool:
			var gap := big.position - a.position
			return a != big and a.gesture != "muerto" and gap.y > 2.0 and gap.y < big.height() - 12.0 and absf(gap.x) < 26.0)
		big.fade = move_toward(big.fade, 0.45 if covers else 1.0, delta * 4.0)

func _light() -> void:
	var m := _shade.material as ShaderMaterial
	var lights: Array[Vector4] = []
	var tints: Array[Vector3] = []
	for i in mini(_glows.size(), 32):
		var g := _glows[i]
		var flicker := 1.0 + 0.05 * sin(_clock * 9.0 + i * 4.0) + 0.04 * sin(_clock * 23.0 + i) if g.tint == TINTS.fuego else 1.0
		var fading := 1.0 if g.left == INF else clampf(g.left / g.total, 0.0, 1.0)
		var at := g.at + _root.position
		lights.append(Vector4(at.x, at.y, g.radius * flicker, g.power * fading))
		tints.append(g.tint)
	m.set_shader_parameter("light_count", lights.size())
	m.set_shader_parameter("lights", lights)
	m.set_shader_parameter("tints", tints)
	var spills: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO]
	var spill_tints: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
	var data: Array = place.get("spills", [])
	for i in data.size():
		var at := spot(data[i].at)
		at += _pan
		spills[i] = Vector4(at.x, at.y, data[i].half, data[i].power)
		spill_tints[i] = TINTS[data[i].tint]
	m.set_shader_parameter("spills", spills)
	m.set_shader_parameter("spill_tints", spill_tints)
	m.set_shader_parameter("clock", _clock)
	for key: String in ["ambient", "fog_color"]:
		m.set_shader_parameter(key, Vector3(place[key][0], place[key][1], place[key][2]))
	m.set_shader_parameter("fog", place.fog)

## Matas de hierba: cada racha las tumba al pasar, de izquierda a derecha.
func _draw_meadow() -> void:
	var sheet := Art.picture(FOLDER + "hierba.png")
	var seen := Rect2(-_pan, canvas).grow(14.0)
	for tuft: Array in _tufts:
		var at := Vector2(tuft[0], tuft[1])
		if not seen.has_point(at):
			continue
		var gust := sin(at.x * 0.016 + at.y * 0.007 - _clock * 1.5) + 0.45 * sin(at.x * 0.05 - _clock * 2.7 + at.y)
		var lean := 3 if gust > 1.0 else 2 if gust > 0.35 else 1 if gust > -0.7 else 0
		_meadow.draw_texture_rect_region(sheet, Rect2(at - Vector2(5, 12), Vector2(12, 14)), Rect2(lean * 12, int(tuft[2]) * 14, 12, 14), Color(0.80, 0.82, 0.88))

func _draw_ground() -> void:
	if place.is_empty():
		return
	fx.draw_ground(_ground)
	for node in _world.get_children():
		if (node is Actor and node.gesture == "muerto") or (not node is Actor and node.get_child_count() == 0):
			continue
		var wide: float = 10.0 if node is Actor else (node.get_child(0) as Sprite2D).texture.get_width() * 0.5
		_ground.draw_set_transform(node.position.round(), 0.0, Vector2(1, 0.34))
		_ground.draw_circle(Vector2.ZERO, wide, Color(0.05, 0.03, 0.08, 0.42))
	for actor in actors:  # sombra alargada, al lado contrario de la luz más cercana
		if actor.gesture == "muerto":
			continue
		var near: Glow = null
		for g in _glows:
			if g.left == INF and (near == null or g.at.distance_to(actor.position) < near.at.distance_to(actor.position)):
				near = g
		if near == null:
			continue
		var away := actor.position - near.at
		var strength := clampf(1.0 - away.length() / (near.radius * 1.2), 0.0, 1.0) * near.power
		if strength > 0.05 and away.length() > 8.0:
			var along := away.normalized() * Vector2(1.0, 0.7)
			_ground.draw_set_transform_matrix(Transform2D(Vector2(1 if absf(along.y) > 0.2 else 0.6, 0), -along, actor.position.round()))
			actor.paint(_ground, Color(0.05, 0.03, 0.08, 0.45 * strength))
	_ground.draw_set_transform_matrix(Transform2D.IDENTITY)
	if paint_ground.is_valid():  # encima de las sombras, que ensuciarían los aros
		paint_ground.call(_ground)
