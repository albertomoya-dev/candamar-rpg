class_name Land
extends Control
## Un exterior que se recorre: suelo de una pieza, casas y árboles que tapan, vecinos, agua, humo y luz del día o de la noche.
## Lo prepara tools/arte/fino. No sabe nada de reglas: se le dice dónde está cada uno.

const CELL := Vector2(48, 36)
const REACH: Array[float] = [480.0, 720.0]  # píxeles de mundo que caben de arriba abajo: cerca y normal
const FOLDER := "res://assets/img/"
const PEOPLE := "res://assets/img/gente2/"
const SUN := Vector2(0.42, 0.17)  # hacia dónde caen las sombras, por píxel de altura; igual que en aldea.py
const DARK := Color(0.07, 0.05, 0.11)
const DAY := {"ambient": Vector3(1.10, 1.05, 0.95), "fog": 0.0, "fog_color": Vector3(0.9, 0.85, 0.7)}
const NIGHT := {"ambient": Vector3(0.36, 0.43, 0.70), "fog": 0.22, "fog_color": Vector3(0.13, 0.17, 0.30)}
const CHEST := Vector2(0, -26)  # del pie del personaje al centro del hueco que se abre en lo que lo tapa
const HOLE := 40.0
const NOTICE := 2.4  # casillas a las que un vecino se vuelve a mirarte

class Person:
	var actor: Actor
	var cell: Vector2i

static var reach := 1  # lo que ha elegido el jugador con la rueda
static var _books: Dictionary = {}
static var _masks: Dictionary = {}  # dibujo -> su imagen, para saber qué tapa de verdad

var zoom := 1.0  # de píxeles del mundo a medidas de la interfaz
var canvas := Vector2(1280, 720)
var hero: Actor
var people: Array[Person] = []
var goal_mark := Vector2(-1, -1)  # casilla a la que se ha pedido ir
var night := false

var _id := ""
var _book: Dictionary
var _map := Vector2.ONE
var _cam := Vector2.ZERO
var _clock := 0.0
var _view := SubViewport.new()
var _root := Node2D.new()
var _ground := Sprite2D.new()
var _grass := Node2D.new()
var _gust := -1.0  # último soplo dibujado: la hierba solo cambia ocho veces por segundo
var _low := Node2D.new()  # sombras y marcas
var _world := Node2D.new()
var _sky := Node2D.new()
var _flies := Node2D.new()
var _ghost := Node2D.new()  # la silueta del personaje cuando pasa por detrás de un edificio
var _behind := 0.0
var _shade := ColorRect.new()
var _picture := TextureRect.new()
var _pieces: Array[Sprite2D] = []
var _open: Dictionary = {}  # dibujo que tapa al personaje -> cuánto se ha abierto ya
var _wheels: Array[Sprite2D] = []
var _lamps: Array = []
var _smokes: Array = []

func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	_view.disable_3d = true
	_view.snap_2d_transforms_to_pixel = true
	_view.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(_view)
	_view.add_child(_root)
	_ground.centered = false
	var water := ShaderMaterial.new()
	water.shader = load("res://src/ui/suelo.gdshader")
	_ground.material = water
	_grass.draw.connect(_draw_grass)
	_low.draw.connect(_draw_low)
	_world.y_sort_enabled = true
	_sky.draw.connect(_draw_smoke)
	_ghost.draw.connect(_draw_ghost)
	_ghost.material = _figure(0.0, true)
	for node: Node2D in [_ground, _grass, _low, _world, _ghost, _sky]:
		_root.add_child(node)
	var light := CanvasLayer.new()
	_view.add_child(light)
	_shade.material = ShaderMaterial.new()
	(_shade.material as ShaderMaterial).shader = load("res://src/ui/luz.gdshader")
	light.add_child(_shade)
	var above := CanvasLayer.new()
	above.layer = 2
	_view.add_child(above)
	_flies.draw.connect(_draw_flies)
	above.add_child(_flies)
	_picture.texture = _view.get_texture()
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_picture.material = ShaderMaterial.new()
	(_picture.material as ShaderMaterial).shader = Stage._sharp()
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_picture.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_picture)
	visibility_changed.connect(_sleep_when_hidden)
	_sleep_when_hidden()

func _sleep_when_hidden() -> void:
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if is_visible_in_tree() else SubViewport.UPDATE_DISABLED

static func book(id: String) -> Dictionary:
	if not _books.has(id):
		_books[id] = JSON.parse_string(FileAccess.get_file_as_string("%s%s/%s.json" % [FOLDER, id, id]))
	return _books[id]

# --- Montaje ---

## Monta el lugar tal y como lo ha dejado la historia.
func open(area: Area, state: GameState) -> void:
	var look := hero.look if hero != null and _id == area.data.view else Actor.Look.FRONT
	_id = area.data.view
	_book = book(_id)
	_map = Vector2(_book.size[0], _book.size[1])
	night = state.flags.has("noche")
	goal_mark = Vector2(-1, -1)
	for child in _world.get_children():
		child.free()
	for child in _ground.get_children():
		child.free()
	people.clear()
	_pieces.clear()
	_open.clear()
	_behind = 0.0
	_wheels.clear()
	_ground.texture = _picture_of("suelo")
	(_ground.material as ShaderMaterial).set_shader_parameter("water", _picture_of("agua"))
	for patch: Dictionary in _book.patches.filter(state.matches):
		var sprite := Sprite2D.new()
		sprite.centered = false
		sprite.texture = _picture_of(patch.img)
		sprite.position = Vector2(patch.x, patch.y)
		_ground.add_child(sprite)
	for piece: Dictionary in _book.pieces.filter(state.matches):
		_add_piece(piece)
	_lamps = _book.lamps.filter(state.matches)
	_smokes = _book.smokes.filter(state.matches)
	for npc in area.npcs:
		var who := Person.new()
		who.cell = npc.cell
		who.actor = _add_actor(npc.get("sheet", npc.look), Vector2(npc.cell) + Vector2(0.5, 0.6))
		people.append(who)
	hero = _add_actor(state.race, state.pos)
	hero.look = look
	_paint_light()
	_follow()

func _picture_of(img: String) -> Texture2D:
	return Art.picture("%s%s/%s.png" % [FOLDER, _id, img])

func _add_piece(piece: Dictionary) -> void:
	var sprite := Sprite2D.new()
	sprite.texture = _picture_of(piece.img)
	sprite.centered = false
	sprite.hframes = int(piece.get("frames", 1))
	sprite.position = Vector2(piece.x, piece.y)
	sprite.offset = -Vector2(piece.ax, piece.ay)
	sprite.set_meta("img", piece.img)
	var look := ShaderMaterial.new()
	look.shader = load("res://src/ui/pieza.gdshader")
	look.set_shader_parameter("lit", night and not piece.has("dark"))
	sprite.material = look
	sprite.set_meta("house", piece.has("house"))
	if piece.has("door"):
		sprite.set_meta("door", Area.to_cell(piece.door))
	_world.add_child(sprite)
	if sprite.hframes > 1:
		_wheels.append(sprite)
	elif sprite.texture.get_height() > 50:
		_pieces.append(sprite)

func _add_actor(kind: String, at: Vector2) -> Actor:
	var actor := Actor.new(kind, PEOPLE)
	actor.position = (at * CELL).round()
	actor.material = _figure(0.5 if night else 0.0, false)
	_world.add_child(actor)
	return actor

func _figure(rim: float, ghost: bool) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load("res://src/ui/gente.gdshader")
	look.set_shader_parameter("rim", rim)
	look.set_shader_parameter("ghost", ghost)
	return look

## Nombres de los dibujos puestos ahora mismo.
func standing() -> Array:
	return _world.get_children().filter(func(n: Node) -> bool: return n.has_meta("img")).map(func(n: Node) -> String: return n.get_meta("img"))

# --- Cámara ---

## Llena la pantalla. Si puede, cada píxel del mundo ocupa un número entero de píxeles de pantalla.
func fit(screen: Vector2) -> void:
	var real := get_viewport().get_stretch_transform().get_scale().y
	var least := maxf(screen.x * real / _map.x, screen.y * real / _map.y)
	var wish := maxf(screen.y * real / REACH[reach], least)
	var whole := maxf(1.0, roundf(wish))
	zoom = (whole if whole >= least and absf(whole / wish - 1.0) < 0.17 else wish) / real
	canvas = (screen / zoom).ceil()
	size = screen
	_view.size = canvas
	_shade.size = canvas
	(_shade.material as ShaderMaterial).set_shader_parameter("size", canvas)
	_picture.size = canvas * zoom
	_follow()

static func step_reach(way: int) -> bool:
	var before := reach
	reach = clampi(reach + way, 0, REACH.size() - 1)
	return reach != before

func _follow() -> void:
	if hero == null:
		return
	_cam = (hero.position - canvas / 2.0).round().clamp(Vector2.ZERO, (_map - canvas).max(Vector2.ZERO))
	_root.position = -_cam
	_flies.position = -_cam
	_light_up()

func to_ui(at: Vector2) -> Vector2:
	return (at - _cam) * zoom

func cell_center(cell: Vector2i) -> Vector2:
	return to_ui((Vector2(cell) + Vector2(0.5, 0.5)) * CELL)

## La casilla señalada; si se señala el cuerpo de alguien, la suya.
func cell_at(ui: Vector2) -> Vector2i:
	var at := ui / zoom + _cam
	for who in people:
		var off := at - who.actor.position
		if absf(off.x) < 18.0 and off.y < 4.0 and off.y > -who.actor.height():
			return who.cell
	return Vector2i((at / CELL).floor())

## La puerta de la casa señalada, o el pie del roble. Negativa si ahí no hay ninguna, o si se señala por el hueco.
func door_at(ui: Vector2) -> Vector2i:
	var at := ui / zoom + _cam
	for sprite in _pieces:
		var through: bool = _open.has(sprite) and at.distance_to(hero.position + CHEST) < HOLE
		if sprite.has_meta("door") and not through and not (sprite.get_meta("house") and _behind > 0.0 and at.distance_to(hero.position + CHEST) < HOLE):
			var spot := Vector2i(at - sprite.position - sprite.offset)
			var mask := _mask(sprite.texture)
			if Rect2i(Vector2i.ZERO, mask.get_size()).has_point(spot) and mask.get_pixelv(spot).a > 0.5:
				return sprite.get_meta("door")
	return Vector2i(-1, -1)

## Punto sobre la cabeza de quien esté en esa casilla, o encima de la casilla.
func over(cell: Vector2i) -> Vector2:
	for who in people:
		if who.cell == cell:
			return to_ui(who.actor.position - Vector2(0, who.actor.height() + 6))
	return to_ui((Vector2(cell) + Vector2(0.5, 0.0)) * CELL - Vector2(0, 30))

# --- Movimiento ---

func move_hero(pos: Vector2) -> void:
	var to := pos * CELL
	var gone := to - hero.position
	if gone != Vector2.ZERO:
		hero.face(gone)
		hero.walk((gone / CELL).length() * CELL.x)
	hero.position = to
	_follow()

func rest_hero() -> void:
	hero.stop()

## Los dos se miran al hablar.
func meet(cell: Vector2i) -> void:
	hero.stop()
	hero.face((Vector2(cell) + Vector2(0.5, 0.5)) * CELL - hero.position)

func _process(delta: float) -> void:
	if hero == null or not is_visible_in_tree():
		return
	_clock += delta
	for who in people:
		var off := hero.position - who.actor.position
		if (off / CELL).length() < NOTICE:
			who.actor.face(off)
		else:
			who.actor.look = Actor.Look.FRONT
	for wheel in _wheels:
		wheel.frame = int(_clock * 5.0) % wheel.hframes
	_see_through(delta)
	_light_up()
	var beat := floorf(_clock * 8.0) / 8.0
	if beat != _gust:
		_gust = beat
		_grass.queue_redraw()
		(_ground.material as ShaderMaterial).set_shader_parameter("beat", beat)
	_low.queue_redraw()
	_sky.queue_redraw()
	_flies.queue_redraw()

## Mira los píxeles de cada dibujo para saber si tapa de verdad al personaje. Los árboles se abren; de los edificios asoma su silueta.
func _see_through(delta: float) -> void:
	var hidden := false
	for sprite in _pieces:
		var hides := 0
		var corner := sprite.position + sprite.offset
		var box := Rect2(corner, sprite.texture.get_size())
		if sprite.position.y > hero.position.y and box.has_point(hero.position - Vector2(0, 20)):
			var mask := _mask(sprite.texture)
			for x: int in [-9, 0, 9]:
				for y: int in [-48, -34, -20, -6]:
					var at := Vector2i(hero.position - corner) + Vector2i(x, y)
					if Rect2i(Vector2i.ZERO, mask.get_size()).has_point(at) and mask.get_pixelv(at).a > 0.5:
						hides += 1
		if sprite.get_meta("house"):
			hidden = hidden or hides >= 3
			continue
		if hides < 3 and not _open.has(sprite):
			continue
		_open[sprite] = move_toward(_open.get(sprite, 0.0), 1.0 if hides >= 3 else 0.0, delta * 5.0)
		var look := sprite.material as ShaderMaterial
		look.set_shader_parameter("open", _open[sprite])
		look.set_shader_parameter("hole", (hero.position + CHEST - sprite.position).round())
		if _open[sprite] == 0.0:
			_open.erase(sprite)
	_behind = move_toward(_behind, 1.0 if hidden else 0.0, delta * 6.0)
	_ghost.queue_redraw()

static func _mask(texture: Texture2D) -> Image:
	if not _masks.has(texture):
		_masks[texture] = texture.get_image()
	return _masks[texture]

# --- Luz ---

func _paint_light() -> void:
	var m := _shade.material as ShaderMaterial
	var mood := NIGHT if night else DAY
	for key: String in mood:
		m.set_shader_parameter(key, mood[key])

func _light_up() -> void:
	var m := _shade.material as ShaderMaterial
	var lights: Array[Vector4] = []
	var tints: Array[Vector3] = []
	if night:
		for i in mini(_lamps.size(), 31 - people.size()):
			var lamp: Dictionary = _lamps[i]
			var flicker := 1.0 + 0.04 * sin(_clock * 9.0 + i * 4.0) + 0.03 * sin(_clock * 23.0 + i)
			lights.append(Vector4(lamp.x - _cam.x, lamp.y - _cam.y, lamp.radius * flicker, lamp.power))
			tints.append(Stage.TINTS.fuego)
		for actor: Actor in [hero] + people.map(func(p: Person) -> Actor: return p.actor):  # para no perder de vista a nadie
			lights.append(Vector4(actor.position.x - _cam.x, actor.position.y - 20 - _cam.y, 120.0 if actor == hero else 70.0, 0.34))
			tints.append(Stage.TINTS.dia)
	m.set_shader_parameter("light_count", lights.size())
	m.set_shader_parameter("lights", lights)
	m.set_shader_parameter("tints", tints)
	m.set_shader_parameter("clock", _clock)

# --- Dibujo ---

## Las matas de todo el mapa, para no repetirlas al mover la cámara. Cada racha las tumba al pasar.
func _draw_grass() -> void:
	if _book.is_empty():
		return
	var sheet := _picture_of("matas")
	for tuft: Array in _book.tufts:
		var at := Vector2(tuft[0], tuft[1])
		var gust := sin(at.x * 0.011 + at.y * 0.005 - _gust * 1.5) + 0.45 * sin(at.x * 0.035 - _gust * 2.7 + at.y)
		var lean := 3 if gust > 1.0 else 2 if gust > 0.35 else 1 if gust > -0.7 else 0
		_grass.draw_texture_rect_region(sheet, Rect2(at - Vector2(9, 18), Vector2(18, 20)), Rect2(lean * 18, int(tuft[2]) * 20, 18, 20))

func _draw_low() -> void:
	if hero == null:
		return
	if goal_mark.x >= 0:
		var c := ((goal_mark + Vector2(0.5, 0.5)) * CELL).round()
		for way: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			var corner := c + way * Vector2(13, 9)
			_low.draw_line(corner, corner - Vector2(way.x * 6, 0), Art.GOLD, 2.0)
			_low.draw_line(corner, corner - Vector2(0, way.y * 5), Art.GOLD, 2.0)
	for actor: Actor in [hero] + people.map(func(p: Person) -> Actor: return p.actor):
		var side := -1.0 if actor.look == Actor.Look.LEFT else 1.0
		if not night:
			_low.draw_set_transform_matrix(Transform2D(Vector2(side, 0), -SUN, actor.position.round()))
			actor.paint(_low, Color(DARK, 0.34))
		_low.draw_set_transform(actor.position.round(), 0.0, Vector2(1, 0.38))
		_low.draw_circle(Vector2.ZERO, 11.0 if actor.height() > 30.0 else 6.0, Color(DARK, 0.36))
	_low.draw_set_transform_matrix(Transform2D.IDENTITY)

func _draw_ghost() -> void:
	if hero != null and _behind > 0.0:
		_ghost.draw_set_transform(hero.position, 0.0, Vector2(-1 if hero.look == Actor.Look.LEFT else 1, 1))
		hero.paint(_ghost, Color(1, 1, 1, _behind))

## El humo sube a bocanadas y se deshace con el viento.
func _draw_smoke() -> void:
	for i in _smokes.size():
		var from := Vector2(_smokes[i].x, _smokes[i].y)
		for k in 7:
			var t := fmod(_clock * 0.16 + k / 7.0 + i * 0.37, 1.0)
			var at := from + Vector2(t * t * 52.0 + sin(t * 9.0 + k) * 3.0, -t * 74.0)
			_sky.draw_circle(at.round(), 3.0 + t * 9.0, Color(0.80, 0.77, 0.74, 0.42 * (1.0 - t) * minf(1.0, t * 8.0)))

## Luciérnagas, solo de noche.
func _draw_flies() -> void:
	if not night:
		return
	for k in 26:
		var home := Vector2(fmod(k * 397.0, _map.x - 200.0) + 100.0, fmod(k * 251.0, _map.y - 330.0) + 260.0)
		var glow := sin(_clock * 1.3 + k * 2.1)
		if glow > 0.1:
			var at := (home + Vector2(sin(_clock * 0.5 + k) * 30.0, sin(_clock * 0.8 + k * 1.7) * 16.0)).round()
			_flies.draw_rect(Rect2(at, Vector2(2, 2)), Color(0.95, 0.95, 0.55, minf(1.0, glow * 1.4)))
			_flies.draw_rect(Rect2(at - Vector2(2, 2), Vector2(6, 6)), Color(0.85, 0.95, 0.4, 0.16 * glow))
