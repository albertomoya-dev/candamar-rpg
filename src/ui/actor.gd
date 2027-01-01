class_name Actor
extends Node2D
## Un personaje animado. Su posición es el punto del suelo donde pisa, en píxeles del lienzo.

enum Look {FRONT, BACK, RIGHT, LEFT}

const FOLDER := "res://assets/img/gente/"
## Segundos de cada fotograma. El último de los gestos que no vuelven se queda puesto.
const TIMES := {
	"quieto": [0.62, 0.62], "parpadeo": [0.13],
	"atacar": [0.10, 0.15, 0.07, 0.12, 0.14],
	"hoja": [0.08, 0.14, 0.09, 0.16, 0.16],
	"fuerte": [0.14, 0.22, 0.07, 0.18, 0.18],
	"empujar": [0.14, 0.07, 0.14, 0.12],
	"volcar": [0.12, 0.10, 0.12, 0.14],
	"lanzar": [0.12, 0.12, 0.14, 0.10, 0.18],
	"cargar": [0.14, 0.14, 0.16, 0.16],
	"aliento": [0.26, 0.30, 0.34],
	"esquivar": [0.16, 0.14], "herido": [0.14, 0.22],
	"caer": [0.16, 0.30, 0.13], "muerto": [1.0],
}
const HIT_FRAME := {"atacar": 2, "hoja": 2, "fuerte": 2, "empujar": 1, "volcar": 2, "lanzar": 3, "aliento": 1}
const STAYS: Array[String] = ["caer", "muerto", "cargar"]
const MOVING: Array[String] = ["andar", "correr"]

static var _books: Dictionary = {}

var kind: String
var look := Look.FRONT
var gesture := "quieto"
var time := 0.0
var speed := 1.0
var steps := 0.0
var lying := 0  # de qué lado queda al caer
var held := false  # se queda en el último fotograma del gesto
var flash := 0.0
var phase := 0.0  # para que no respiren todos a la vez
var fade := 1.0
var nudge := Vector2.ZERO  # retroceso al recibir un golpe; vuelve solo

var _book: Dictionary
var _sheet: Texture2D

static func book(actor_kind: String, folder := FOLDER) -> Dictionary:
	var path := folder + actor_kind + ".json"
	if not _books.has(path):
		_books[path] = JSON.parse_string(FileAccess.get_file_as_string(path))
	return _books[path]

static func has_gesture(actor_kind: String, name: String) -> bool:
	return book(actor_kind).frames.has(name)

## folder: de qué escala son los dibujos. Los exteriores ya usan la nueva.
func _init(actor_kind: String, folder := FOLDER) -> void:
	kind = actor_kind
	_book = book(kind, folder)
	_sheet = Art.picture(folder + kind + ".png")
	phase = randf() * 5.0

func play(name: String) -> void:
	gesture = name if _book.frames.has(name) else "atacar"
	time = 0.0
	queue_redraw()

func length() -> float:
	var total := 0.0
	for seconds: float in TIMES[gesture]:
		total += seconds
	return total

## Segundos desde el principio del gesto hasta que el golpe llega.
func until_hit() -> float:
	var total := 0.0
	for i in int(HIT_FRAME.get(gesture, 0)):
		total += TIMES[gesture][i]
	return total

func face(direction: Vector2) -> void:
	if direction == Vector2.ZERO:
		return
	if absf(direction.x) >= absf(direction.y) * 0.8:
		look = Look.RIGHT if direction.x > 0 else Look.LEFT
	else:
		look = Look.FRONT if direction.y > 0 else Look.BACK

## Avanza los pasos según lo recorrido, para que los pies no patinen.
func walk(distance: float) -> void:
	if _book.has("cycle"):  # lo que avanza en una vuelta entera de dibujos
		gesture = "correr"
		steps += distance / float(_book.cycle.correr) * _book.frames.correr[mini(look, 2)].size()
		return
	gesture = "andar"
	steps += distance / (float(_book.stride) * 2.0 / 3.0)

func stop() -> void:
	if gesture in MOVING:
		play("quieto")

func _process(delta: float) -> void:
	time += delta * speed
	flash = maxf(0.0, flash - delta * speed * 5.0)
	nudge = nudge.move_toward(Vector2.ZERO, delta * speed * 34.0)
	if gesture != "quieto" and gesture not in MOVING and gesture not in STAYS and not held and time >= length():
		play("quieto")
	queue_redraw()

## Fotograma actual: [x, y, ancho, alto, dx, dy].
func frame() -> Array:
	var name := gesture
	var index := 0
	if gesture in MOVING:
		index = int(steps) % _book.frames[gesture][mini(look, 2)].size()
	elif gesture == "muerto":
		index = lying
	elif gesture == "quieto":
		var beat := Time.get_ticks_msec() / 1000.0 + phase
		if fmod(beat, 4.3) < 0.13:
			name = "parpadeo"
		else:
			index = int(beat / 0.62) % 2
	else:
		var left := time
		var times: Array = TIMES[gesture]
		while index < times.size() - 1 and left >= times[index]:
			left -= times[index]
			index += 1
	return _book.frames[name][mini(look, 2)][index]

## Alto del dibujo en reposo: sirve para poner cosas sobre la cabeza.
func height() -> float:
	return -float(_book.frames["quieto"][0][0][5])

func _draw() -> void:
	draw_set_transform(nudge.round(), 0.0, Vector2(-1 if look == Look.LEFT else 1, 1))
	paint(self, Color(1.0 + flash * 1.6, 1.0 + flash * 1.3, 1.0 + flash * 1.1, fade))

func paint(on: CanvasItem, tint: Color) -> void:
	var f := frame()
	on.draw_texture_rect_region(_sheet, Rect2(f[4], f[5], f[2], f[3]), Rect2(f[0], f[1], f[2], f[3]), tint)

## La cabeza, para los retratos de la interfaz.
static func portrait(on: CanvasItem, actor_kind: String, box: Rect2, tint := Color.WHITE, folder := FOLDER) -> void:
	const ZOOM := 2.0  # el píxel de la interfaz
	var f: Array = book(actor_kind, folder).frames["quieto"][0][0]
	var size := (box.size / ZOOM).floor()
	var middle := float(f[0]) - float(f[4])
	var top := float(f[1]) + float(PORTRAIT_TOP.get(actor_kind, 0) if folder == FOLDER else 0)
	var from := Rect2(maxf(f[0], middle - size.x / 2), top, size.x, minf(size.y, float(f[1]) + float(f[3]) - top))
	var down := box.size.y - from.size.y * ZOOM  # las criaturas bajas se apoyan en el fondo del marco
	on.draw_texture_rect_region(Art.picture(folder + actor_kind + ".png"), Rect2(box.position + Vector2(0, down), from.size * ZOOM), from, tint)

const PORTRAIT_TOP := {"raigon": 21, "raicilla": 0, "orco": 2}
