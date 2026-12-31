class_name Effects
extends Node2D
## Partículas, proyectiles y destellos. Lo que recibe la luz se dibuja en 'lit'; lo que brilla, en 'bright'.

const FOLDER := "res://assets/img/efectos/"
const BLOOD := {"sangre": [Color("bf4b41"), Color("8f2f35"), Color("571f2c")], "savia": [Color("ad9969"), Color("88724d"), Color("5d4b34")]}
const DUST: Array[Color] = [Color("877565"), Color("a8957a"), Color("675853")]
const RUNES: Array[Color] = [Color("7fc4c4"), Color("c4f0dc"), Color("f4fff0")]
const SPARKS: Array[Color] = [Color("fff4c4"), Color("ffd879"), Color("eb9c3f")]

class Bit:
	var at: Vector2
	var move: Vector2
	var height := 0.0
	var rise := 0.0
	var weight := 300.0
	var life := 1.0
	var age := 0.0
	var size := 1.0
	var color: Color
	var glows := false
	var stains := false
	var pull := Vector2.INF  # hacia dónde se concentra, si va a algún sitio

class Flash:
	var at: Vector2
	var kind: String
	var frames: int
	var size: Vector2
	var seconds: float
	var age := 0.0
	var glows := false

var speed := 1.0
var lit := Node2D.new()
var bright := Node2D.new()
var stains: Array[Array] = []  # [lugar, ancho, color]
var pools: Array[Dictionary] = []  # charcos bajo los muertos
var _bits: Array[Bit] = []
var _flashes: Array[Flash] = []

func _init() -> void:
	lit.draw.connect(_draw_layer.bind(lit, false))
	bright.draw.connect(_draw_layer.bind(bright, true))

func clear() -> void:
	stains.clear()
	pools.clear()
	_bits.clear()
	_flashes.clear()
	for child in lit.get_children() + bright.get_children():
		child.queue_free()

func advance(delta: float) -> void:
	for b in _bits:
		b.age += delta
		if b.pull != Vector2.INF:
			b.at = b.at.lerp(b.pull, minf(1.0, delta * 7.0))
			b.height = lerpf(b.height, 0.0, minf(1.0, delta * 7.0))
			continue
		b.at += b.move * delta
		b.rise -= b.weight * delta
		b.height += b.rise * delta
		if b.height <= 0.0 and b.weight > 0.0:
			b.height = 0.0
			b.move = Vector2.ZERO
			b.rise = 0.0
			if b.stains:
				stains.append([b.at.round(), b.size, b.color.darkened(0.25)])
				b.age = b.life
	_bits = _bits.filter(func(b: Bit) -> bool: return b.age < b.life)
	stains = stains.slice(-300)
	for p in pools:
		p.age += delta
	for f in _flashes:
		f.age += delta
	_flashes = _flashes.filter(func(f: Flash) -> bool: return f.age < f.seconds)
	lit.queue_redraw()
	bright.queue_redraw()

func _bit(at: Vector2, move: Vector2, height: float, rise: float, color: Color, life: float) -> Bit:
	var b := Bit.new()
	b.at = at
	b.move = move
	b.height = height
	b.rise = rise
	b.color = color
	b.life = life
	_bits.append(b)
	return b

# --- Recetas ---

func blood(at: Vector2, direction: Vector2, amount: int, kind: String) -> void:
	for i in amount:
		var b := _bit(at + Vector2(randf_range(-3, 3), 0), direction * randf_range(8, 62) + Vector2(randf_range(-14, 14), randf_range(-10, 10)),
			randf_range(14, 26), randf_range(10, 70), BLOOD[kind].pick_random(), 2.0)
		b.stains = true
		b.size = 2.0 if randf() < 0.35 else 1.0

func dust(at: Vector2, amount: int, direction := Vector2.ZERO) -> void:
	for i in amount:
		var b := _bit(at + Vector2(randf_range(-6, 6), randf_range(-2, 2)), direction * randf_range(5, 40) + Vector2(randf_range(-22, 22), randf_range(-7, 7)),
			randf_range(0, 3), randf_range(8, 26), DUST.pick_random(), randf_range(0.35, 0.7))
		b.weight = 24.0
		b.size = randi_range(1, 3)

func splinters(at: Vector2, amount: int) -> void:
	for i in amount:
		var b := _bit(at, Vector2(randf_range(-55, 55), randf_range(-24, 24)), randf_range(6, 16), randf_range(30, 100), [Color("987350"), Color("74533d"), Color("543a31")].pick_random(), 1.2)
		b.size = 2.0

func sparks(at: Vector2, up: float, amount: int, colors: Array[Color] = SPARKS) -> void:
	for i in amount:
		var b := _bit(at, Vector2(randf_range(-60, 60), randf_range(-26, 26)), up, randf_range(-10, 70), colors.pick_random(), randf_range(0.18, 0.5))
		b.glows = true

## Motas que suben despacio (curar) o que acuden a un punto (cargar un hechizo).
func motes(at: Vector2, amount: int, colors: Array[Color], pull := Vector2.INF) -> void:
	for i in amount:
		var turn := randf() * TAU
		var far := randf_range(14, 34) if pull != Vector2.INF else randf_range(2, 12)
		var b := _bit(at + Vector2(cos(turn), sin(turn) * 0.6) * far, Vector2.ZERO, randf_range(0, 14), randf_range(10, 30), colors.pick_random(), randf_range(0.5, 1.0))
		b.weight = 0.0
		b.glows = true
		b.pull = pull

func flash(kind: String, at: Vector2, frames: int, seconds: float, glows: bool) -> void:
	var f := Flash.new()
	f.kind = kind
	f.at = at
	f.frames = frames
	f.seconds = seconds
	f.glows = glows
	var texture: Texture2D = Art.picture(FOLDER + kind + ".png")
	f.size = Vector2(texture.get_width() / float(frames), texture.get_height())
	_flashes.append(f)

func pool(at: Vector2, kind: String) -> void:
	pools.append({"at": at, "age": 0.0, "colors": BLOOD[kind]})

## Un proyectil. Con arco, la piedra sube y baja; las runas van rectas y dejan estela.
func fly(kind: String, from: Vector2, to: Vector2, up: float, seconds: float) -> void:
	var node := Node2D.new()
	var straight := kind == "certera"  # la misma piedra, pero tensa y con estela
	var texture: Texture2D = Art.picture(FOLDER + ("piedra" if straight else kind) + ".png")
	var glows := kind == "media_luna"
	var path := to - from
	node.draw.connect(func() -> void:
		node.draw_set_transform(Vector2.ZERO, snappedf(path.angle(), PI / 2) if glows else path.angle())
		node.draw_texture(texture, (-texture.get_size() / 2).round()))
	(bright if glows else lit).add_child(node)
	var arc := minf(18.0, path.length() * 0.14) if kind == "piedra" else 0.0
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		var ground := from.lerp(to, t)
		node.position = (ground - Vector2(0, up + sin(t * PI) * arc)).round()
		if glows and randf() < 0.8:
			var b := _bit(ground + Vector2(randf_range(-6, 6), randf_range(-8, 8)), -path.normalized() * 20.0, up, 0.0, RUNES.pick_random(), 0.35)
			b.weight = 0.0
			b.glows = true
		if straight:
			for i in 3:
				var b := _bit(ground - path.normalized() * i * 4.0, Vector2.ZERO, up, 0.0, Color("e6dfca") if i < 2 else DUST[1], 0.16)
				b.weight = 0.0
				b.size = 2.0, 0.0, 1.0, seconds / speed)
	await tween.finished
	node.queue_free()

# --- Dibujo ---

## Sangre seca y charcos: van en el suelo, debajo de todos.
func draw_ground(on: CanvasItem) -> void:
	for p in pools:
		var grow := minf(1.0, p.age / 2.5)
		on.draw_set_transform(p.at.round() + Vector2(0, 1), 0.0, Vector2(1, 0.36))
		on.draw_circle(Vector2.ZERO, 5.0 + 10.0 * grow, p.colors[2].darkened(0.15))
		on.draw_circle(Vector2(-1, -3), 3.0 + 7.0 * grow, p.colors[2].lightened(0.06))
	on.draw_set_transform(Vector2.ZERO)
	for s in stains:
		on.draw_rect(Rect2(s[0], Vector2(s[1] + 1, 1)), s[2])

func _draw_layer(on: Node2D, glows: bool) -> void:
	for f in _flashes:
		if f.glows == glows:
			var index := mini(f.frames - 1, int(f.age / f.seconds * f.frames))
			on.draw_texture_rect_region(Art.picture(FOLDER + f.kind + ".png"), Rect2((f.at - Vector2(f.size.x / 2, f.size.y)).round(), f.size), Rect2(index * f.size.x, 0, f.size.x, f.size.y))
	for b in _bits:
		if b.glows == glows:
			var faded := 1.0 if b.age < b.life * 0.6 else 0.55
			on.draw_rect(Rect2((b.at - Vector2(0, b.height)).round(), Vector2(b.size, b.size)), Color(b.color, faded))
