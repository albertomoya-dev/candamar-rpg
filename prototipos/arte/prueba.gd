extends Node2D
## Prueba de arte: una aldea y un interior para pasear, y un claro donde se juega sola una pelea por turnos.
## M cambia de lugar, N la hora, R quita la lluvia. WASD mueve, Tab cambia de personaje y espacio ataca.

const VIEW := Vector2(480, 270)
const FRAME := Vector2(128, 128)
const BASE := Vector2(64, 99)  # los pies dentro del cuadro
const CELL := Vector2i(32, 24)  # la casilla: más ancha que alta, por la vista inclinada
const ORIGIN := Vector2i(32, 84)
const STRIDE := {"jimena": 4.8, "orco": 6.5, "enano": 3.6, "tome": 3.4, "soldado": 4.8, "bandido": 5.2, "orco_gris": 5.6, "lobo": 8.0}
const ATTACK_TIMES: Array[float] = [0.13, 0.17, 0.07, 0.10, 0.15]
const SPEED := 38.0
const HOURS: Array[Dictionary] = [
	{"ambient": Vector3(0.56, 0.62, 0.92), "fog_color": Vector3(0.13, 0.17, 0.29), "fog": 0.42, "light": 1.0, "lit": true},
	{"ambient": Vector3(0.80, 0.57, 0.56), "fog_color": Vector3(0.50, 0.33, 0.34), "fog": 0.34, "light": 0.6, "lit": true},
	{"ambient": Vector3(1.14, 1.11, 1.04), "fog_color": Vector3(0.62, 0.64, 0.62), "fog": 0.30, "light": 0.0, "lit": false},
]
const PLACES: Array[Dictionary] = [
	{
		"ground": "suelo",
		"lamps": [[Vector2(137, 134), 74.0, 1.0], [Vector2(254, 172), 92.0, 1.1], [Vector2(164, 136), 40.0, 0.6]],
		"spills": [Vector4(164, 161, 6, 0.4)],
		"puddles": [Rect2(189, 202, 26, 8), Rect2(410, 198, 20, 6), Rect2(130, 243, 12, 6)],
		"props": [["casa", 70, 50, 113], ["casa_quemada", 330, 44, 113], ["seco", 238, 32, 113], ["poste", 240, 150, 42], ["lena", 174, 149, 19], ["barril", 82, 148, 21], ["huerto", 198, 116, 4],
			["carro", 416, 142, 34], ["cuervo", 237, 221, 30], ["plato", 128, 159, 7], ["valla", 190, 228, 20], ["valla2", 222, 228, 20], ["valla3", 254, 228, 20], ["valla", 286, 228, 20],
			["valla2", 318, 228, 20], ["valla", 350, 228, 20], ["valla3", 382, 228, 20], ["valla2", 414, 228, 20], ["valla", 446, 228, 20], ["valla3", -10, 166, 20], ["valla2", 22, 166, 20], ["valla", 54, 166, 20]],
		"oaks": [Vector2(-44, 14)],
		"tufts": 34,
		"shadows": [[Vector2(138, 164), 60.0], [Vector2(396, 158), 60.0], [Vector2(18, 147), 26.0], [Vector2(294, 144), 14.0], [Vector2(247, 191), 6.0], [Vector2(189, 168), 15.0], [Vector2(91, 168), 9.0], [Vector2(222, 186), 6.0], [Vector2(442, 175), 24.0]],
		"cast": [["jimena", Vector2(158, 205), 0], ["orco", Vector2(296, 208), 0], ["enano", Vector2(340, 206), 0], ["tome", Vector2(64, 206), 2]],
		"walk": [Vector2(122, 182), Vector2(158, 205), Vector2(222, 203), Vector2(158, 205)],
		"room": Rect2(6, 60, 468, 204),
		"blocks": [Rect2(84, 54, 110, 113), Rect2(344, 48, 110, 109), Rect2(6, 136, 28, 15), Rect2(238, 186, 12, 7), Rect2(190, 237, 290, 12), Rect2(0, 178, 86, 9), Rect2(284, 134, 20, 11), Rect2(418, 160, 48, 14)],
	},
	{
		"ground": "suelo2",
		"lamps": [[Vector2(240, 143), 140.0, 1.0]],
		"spills": [],
		"puddles": [Rect2(80, 192, 24, 8), Rect2(320, 115, 20, 6)],
		"props": [["seco", 24, -12, 113], ["roca", 161, 103, 22], ["roca", 321, 199, 22], ["tronco", 293, 86, 18], ["carro", 70, 214, 34], ["cuervo", 312, 76, 32]],
		"oaks": [Vector2(370, -32), Vector2(-40, 128)],
		"tufts": 46,
		"shadows": [[Vector2(80, 101), 14.0], [Vector2(432, 101), 26.0], [Vector2(176, 124), 14.0], [Vector2(336, 220), 14.0], [Vector2(320, 103), 27.0], [Vector2(97, 247), 26.0]],
		"cast": [["soldado", Vector2i(3, 2), 2], ["enano", Vector2i(2, 3), 2], ["orco", Vector2i(3, 5), 2], ["bandido", Vector2i(9, 2), 3], ["orco_gris", Vector2i(10, 3), 3], ["lobo", Vector2i(10, 5), 3]],
	},
	{
		"ground": "interior",
		"lamps": [[Vector2(150, 96), 150.0, 1.05], [Vector2(218, 157), 46.0, 0.5]],
		"spills": [Vector4(325, 104, 10, 0.5)],
		"puddles": [],
		"props": [["hogar", 118, 43, 62], ["mesa", 200, 152, 42], ["cama", 332, 112, 60], ["maniqui", 276, 72, 47], ["barril", 100, 96, 21], ["lena", 184, 92, 19]],
		"oaks": [],
		"tufts": 0,
		"shadows": [[Vector2(236, 193), 34.0], [Vector2(289, 118), 9.0], [Vector2(109, 116), 9.0], [Vector2(199, 111), 15.0]],
		"cast": [["jimena", Vector2(196, 140), 0], ["tome", Vector2(170, 176), 1]],
		"walk": [Vector2(196, 140), Vector2(262, 140), Vector2(300, 140), Vector2(262, 140)],
		"room": Rect2(100, 108, 280, 120),
		"blocks": [Rect2(118, 98, 64, 8), Rect2(204, 166, 64, 28), Rect2(332, 112, 48, 62), Rect2(98, 100, 22, 18), Rect2(182, 98, 34, 16), Rect2(280, 108, 18, 12)],
	},
]
const FIELD := Rect2i(0, 0, 13, 7)
const WALLS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(12, 0), Vector2i(4, 1), Vector2i(6, 2), Vector2i(8, 0), Vector2i(9, 0), Vector2i(9, 5), Vector2i(1, 6), Vector2i(2, 6), Vector2i(0, 6)]
const ALLY := Color("9db8d6")
const FOE := Color("d9594a")
const DIGITS := ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001", "111100111001111", "111100111101111", "111001010010010", "111101111101111", "111101111001111"]
const FULL := 9
const HARM := {"soldado": 3, "enano": 4, "orco": 4, "bandido": 2, "orco_gris": 4, "lobo": 3}

class Unit:
	var id := ""
	var node := Node2D.new()
	var at := Vector2.ZERO
	var look := 0  # 0 de frente, 1 de espaldas, 2 derecha, 3 izquierda
	var state := "quieto"
	var time := 0.0
	var steps := 0.0
	var life := FULL
	var team := 0
	var cell := Vector2i.ZERO
	var push := Vector2.ZERO
	var seed_ := 0.0
	var struck := false
	var lying := 0  # de qué lado cae
	var prey: Unit  # a quien ataca en la pelea

var place := 0
var hour := 0
var raining := true
var clock := 0.0
var freeze := 0.0
var shake := 0.0
var own_steps := true  # en la aldea, Jimena camina sola hasta que se pulsa una tecla
var target := 1
var pause := 1.5
var who := 0
var round_ := 0  # cambia con el lugar y detiene la pelea anterior
var units: Array[Unit] = []
var active: Unit
var reach: Array[Vector2i] = []
var blood: Array[Array] = []  # [lugar, velocidad, altura, subida]
var stains: Array[Vector2] = []
var harms: Array[Array] = []  # cifras de daño: [lugar, cifra, segundos]
var marked: Unit  # a quien van a atacar
var portraits := {}  # dónde está la cabeza en cada hoja
var drops: Array[Vector3] = []
var splashes: Array[Vector3] = []
var leaves: Array[Vector3] = []
var sheets := {}
var world := Node2D.new()
var floor_ := Sprite2D.new()
var below := Node2D.new()
var over := Node2D.new()
var shade := ColorRect.new()
var tree_material := ShaderMaterial.new()
var extras: Array[Node2D] = []  # gallina y hoguera, que se animan
var hen_texture: Texture2D = load("res://img/gallina.png")
var fire_texture: Texture2D = load("res://img/hoguera.png")

signal struck_
signal shot(id: String)

func _ready() -> void:
	DisplayServer.window_set_title("Prueba de arte   |   M lugar   N hora   R lluvia   |   WASD mover   Tab personaje   Espacio atacar")
	floor_.centered = false
	below.draw.connect(_draw_below)
	world.y_sort_enabled = true
	add_child(floor_)
	add_child(below)
	add_child(world)
	tree_material.shader = load("res://viento.gdshader")
	var layer := CanvasLayer.new()
	add_child(layer)
	shade.size = VIEW
	var light := ShaderMaterial.new()
	light.shader = load("res://luz.gdshader")
	shade.material = light
	layer.add_child(shade)
	over.draw.connect(_draw_over)
	layer.add_child(over)
	for id: String in STRIDE:
		sheets[id] = load("res://img/%s.png" % id)
		var image: Image = sheets[id].get_image()
		var y := 0
		while image.get_pixel(int(BASE.x), y).a == 0.0:
			y += 1
		portraits[id] = Rect2(BASE.x - 8, y + (8 if id == "lobo" else 0), 17, 15)
	for i in 240:
		drops.append(Vector3(randf() * VIEW.x * 1.1, randf() * VIEW.y, randf_range(0.7, 1.2)))
	for i in 9:
		leaves.append(Vector3(randf() * VIEW.x, randf() * VIEW.y, randf() * TAU))
	var args := OS.get_cmdline_user_args()
	if "captura" in args:
		_capture.call_deferred()
	else:
		_go(1 if "pelea" in args else 2 if "interior" in args else 0)

## Monta un lugar con sus piezas y sus personajes.
func _go(index: int) -> void:
	place = index
	round_ += 1
	active = null
	reach.clear()
	blood.clear()
	stains.clear()
	harms.clear()
	marked = null
	units.clear()
	extras.clear()
	for child in world.get_children():
		child.queue_free()
	var data := PLACES[place]
	floor_.texture = load("res://img/%s.png" % data.ground)
	for prop: Array in data.props:
		world.add_child(_sprite(prop[0], Vector2(prop[1], prop[2]), prop[3]))
	for at: Vector2 in data.oaks:
		var oak := _sprite("roble", at, 133)
		oak.get_child(0).material = tree_material
		world.add_child(oak)
	var dice := RandomNumberGenerator.new()
	dice.seed = 5 + place
	for i in int(data.tufts):
		var at := Vector2(dice.randi_range(4, 466), dice.randi_range(70, 256)).round()
		if place == 1 or not data.blocks.any(func(b: Rect2) -> bool: return b.grow(8).has_point(at)):
			world.add_child(_sprite(["mata1", "mata2", "mata1", "mata3", "mata2", "mata1"][dice.randi_range(0, 5)], at - Vector2(5, 11), 11, true))
	var extra := Node2D.new()
	extra.position = [Vector2(222, 188), Vector2(240, 150), Vector2(150, 106)][place]
	extra.draw.connect(_draw_hen.bind(extra) if place == 0 else _draw_fire.bind(extra))
	extras.append(extra)
	world.add_child(extra)
	for i in data.cast.size():
		var entry: Array = data.cast[i]
		var unit := Unit.new()
		unit.id = entry[0]
		unit.look = entry[2]
		unit.seed_ = i * 1.37
		unit.lying = i % 2
		unit.team = 0 if i < 3 else 1
		if place == 1:
			unit.cell = entry[1]
			unit.at = _center(unit.cell)
		else:
			unit.at = entry[1]
		unit.node.draw.connect(_draw_unit.bind(unit))
		units.append(unit)
		world.add_child(unit.node)
	who = 0
	if place == 1:
		_fight(round_)

func _center(cell: Vector2i) -> Vector2:
	return Vector2(ORIGIN + cell * CELL) + Vector2(16, 17)

## Un dibujo cuyo punto de apoyo (base) decide qué queda delante. Las matas se mecen.
func _sprite(id: String, at: Vector2, base: int, sways := false) -> Node2D:
	var node := Node2D.new()
	node.position = Vector2(at.x, at.y + base)
	var sprite := Sprite2D.new()
	sprite.texture = load("res://img/%s.png" % id)
	sprite.centered = false
	sprite.offset = Vector2(0, -base)
	node.add_child(sprite)
	if sways:
		node.set_meta("sways", at.x)
	return node

func _process(delta: float) -> void:
	clock += delta
	shake = maxf(0.0, shake - delta)
	position = Vector2(randi_range(-1, 1), randi_range(-1, 1)) if shake > 0.0 else Vector2.ZERO
	if freeze > 0.0:  # parada breve en el momento del golpe
		freeze -= delta
	else:
		if place != 1:
			_walk(delta)
		for unit in units:
			_advance(unit, delta)
		_bleed(delta)
	for unit in units:
		unit.node.position = unit.at.round()
		unit.node.queue_redraw()
	for extra in extras:
		extra.queue_redraw()
	below.queue_redraw()
	over.queue_redraw()
	for node in world.get_children():
		if node.has_meta("sways"):
			(node.get_child(0) as Sprite2D).skew = snappedf(sin(clock * 1.6 + float(node.get_meta("sways")) * 0.05) * 0.18, 0.09)
	_weather(delta)
	_light()

func _light() -> void:
	var look := HOURS[hour]
	var m := shade.material as ShaderMaterial
	var lights: Array[Vector4] = [Vector4(60, -20, 220, 0.18 * look.light * float(place != 2))]
	var tints: Array[Vector3] = [Vector3(0.5, 0.7, 1.0)]
	var lamps: Array = PLACES[place].lamps
	for i in lamps.size():
		var flicker := 1.0 + 0.05 * sin(clock * 9.0 + i * 4.0) + 0.04 * sin(clock * 23.0 + i)
		var power := float(lamps[i][2]) * (maxf(look.light, 0.12) if place > 0 else float(look.light))
		lights.append(Vector4(lamps[i][0].x, lamps[i][0].y, lamps[i][1] * flicker, power))
		tints.append(Vector3(1.0, 0.63, 0.29))
	m.set_shader_parameter("light_count", lights.size())
	m.set_shader_parameter("lights", lights)
	m.set_shader_parameter("tints", tints)
	var spills: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO]
	var cold := Vector3(0.45, 0.6, 0.95) if hour == 0 else Vector3(1.0, 0.6, 0.45) if hour == 1 else Vector3(1.0, 0.95, 0.8)
	for i in PLACES[place].spills.size():
		spills[i] = PLACES[place].spills[i]
		spills[i].w *= 1.0 if place == 2 else float(look.light)
	m.set_shader_parameter("spills", spills)
	m.set_shader_parameter("spill_tints", [cold if place == 2 else Vector3(1.0, 0.62, 0.28), Vector3.ZERO] as Array[Vector3])
	m.set_shader_parameter("clock", clock)
	m.set_shader_parameter("lit", look.lit or place > 0)
	tree_material.set_shader_parameter("clock", clock)
	for key: String in ["ambient", "fog_color", "fog"]:
		m.set_shader_parameter(key, look[key])
	if place == 2:  # dentro no hay niebla y la luz de la calle entra poco
		m.set_shader_parameter("ambient", look.ambient * (0.62 if hour < 2 else 0.72))
		m.set_shader_parameter("fog", 0.0)

func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo:
		return
	if event.keycode == KEY_N:
		hour = (hour + 1) % HOURS.size()
	elif event.keycode == KEY_R:
		raining = not raining
	elif event.keycode == KEY_M:
		_go((place + 1) % PLACES.size())
	elif place != 1 and event.keycode == KEY_TAB:
		own_steps = false
		units[who].state = "quieto" if units[who].state == "andar" else units[who].state
		who = (who + 1) % units.size()
	elif place != 1 and event.keycode == KEY_SPACE and units[who].id in ["orco", "enano"] and units[who].state in ["quieto", "andar"]:
		_act(units[who], "atacar")

# --- Personajes ---------------------------------------------------------------

func _act(unit: Unit, state: String) -> void:
	unit.state = state
	unit.time = 0.0
	unit.struck = false

func _advance(unit: Unit, delta: float) -> void:
	unit.time += delta
	unit.at += unit.push * delta
	unit.push = unit.push.move_toward(Vector2.ZERO, 300.0 * delta)
	match unit.state:
		"andar":
			unit.steps += delta * SPEED / (float(STRIDE[unit.id]) * 2.0 / 3.0)
		"atacar":
			if not unit.struck and _attack_frame(unit) >= 2:
				unit.struck = true
				_strike(unit)
			if unit.time > 0.62:
				_act(unit, "quieto")
		"herido":
			if unit.time > 0.42:
				_act(unit, "quieto")

func _attack_frame(unit: Unit) -> int:
	var left := unit.time
	for i in ATTACK_TIMES.size():
		left -= ATTACK_TIMES[i]
		if left < 0.0:
			return i
	return ATTACK_TIMES.size() - 1

func _column(unit: Unit) -> int:
	match unit.state:
		"andar": return 3 + int(unit.steps) % 6
		"atacar": return 9 + _attack_frame(unit)
		"herido": return 14 if unit.time < 0.16 else 15
		"muerto": return 14 if unit.time < 0.14 else 16 if unit.time < 0.62 else 17 + unit.lying
	if fmod(clock + unit.seed_ * 1.7, 4.3) < 0.13:
		return 2
	return 1 if fmod(clock * 0.8 + unit.seed_, 1.0) > 0.5 else 0

func _region(unit: Unit) -> Rect2:
	return Rect2(Vector2(_column(unit), mini(unit.look, 2)) * FRAME, FRAME)

func _draw_unit(unit: Unit) -> void:
	unit.node.draw_set_transform(Vector2.ZERO, 0, Vector2(-1 if unit.look == 3 else 1, 1))
	var flash := Color(2.4, 2.1, 1.9) if unit.state in ["herido", "muerto"] and unit.time < 0.06 else Color.WHITE
	if place == 1 and active and unit != active and unit.state != "muerto":  # quien tapa al que actúa se transparenta
		var gap := unit.at - active.at
		if gap.y > 2.0 and gap.y < 44.0 and absf(gap.x) < 24.0:
			flash.a = 0.5
	unit.node.draw_texture_rect_region(sheets[unit.id], Rect2(-BASE, FRAME), _region(unit), flash)

func _draw_hen(node: Node2D) -> void:
	var peck := fmod(clock, 5.0) > 3.4 and fmod(clock, 0.5) > 0.2
	node.draw_texture_rect_region(hen_texture, Rect2(-7, -12, 14, 12), Rect2(14 if peck else 0, 0, 14, 12))

func _draw_fire(node: Node2D) -> void:
	node.draw_texture_rect_region(fire_texture, Rect2(-12, -27, 24, 30), Rect2(24 * (int(clock * 8.0) % 3), 0, 24, 30))

## El golpe alcanza a quien esté delante: lo empuja, lo ilumina un instante y le saca sangre.
func _strike(unit: Unit) -> void:
	var ahead: Vector2 = [Vector2.DOWN, Vector2.UP, Vector2.RIGHT, Vector2.LEFT][unit.look]
	for other in units:
		var gap := other.at - unit.at
		if other == unit or other.state == "muerto" or (place == 1 and other != unit.prey):
			continue
		if place == 0 and (gap.dot(ahead) < 4.0 or gap.dot(ahead) > 40.0 or absf(gap.dot(ahead.orthogonal())) > 14.0):
			continue
		var harm := maxi(1, int(HARM[unit.id]) + randi_range(-1, 1)) if HARM.has(unit.id) else 2
		other.life = maxi(0, other.life - harm)
		harms.append([other.at + Vector2(0, -34), harm, 0.0])
		marked = null
		_act(other, "herido" if other.life > 0 else "muerto")
		other.push = ahead * (60.0 if place == 0 else 0.0)
		if place == 1:  # se echa atrás y vuelve a su casilla
			var tween := create_tween()
			tween.tween_property(other, "at", _center(other.cell) + ahead * 5.0, 0.07)
			tween.tween_property(other, "at", _center(other.cell), 0.25)
		freeze = 0.07
		shake = 0.12
		for k in 16 if other.life > 0 else 30:
			blood.append([other.at + Vector2(randf_range(-3, 3), 0), ahead * randf_range(10, 60) + Vector2(randf_range(-14, 14), randf_range(-12, 12)), randf_range(14, 26), randf_range(10, 60)])
		if place == 0 and other.life <= 0:  # en la aldea se levantan al rato
			get_tree().create_timer(5.0).timeout.connect(func() -> void:
				other.life = FULL
				_act(other, "quieto"))
	struck_.emit()

func _bleed(delta: float) -> void:
	for drop in blood:
		drop[0] += drop[1] * delta
		drop[2] += drop[3] * delta
		drop[3] -= 300.0 * delta
		if drop[2] <= 0.0:
			stains.append((drop[0] as Vector2).round())
	for harm in harms:
		harm[2] += delta
	harms = harms.filter(func(h: Array) -> bool: return h[2] < 0.9)
	blood = blood.filter(func(drop: Array) -> bool: return drop[2] > 0.0)
	stains = stains.slice(-260)

func _walk(delta: float) -> void:
	var unit := units[who]
	if unit.state not in ["quieto", "andar"]:
		return
	var push := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	for pair: Array in [[KEY_A, Vector2.LEFT], [KEY_D, Vector2.RIGHT], [KEY_W, Vector2.UP], [KEY_S, Vector2.DOWN]]:
		if Input.is_physical_key_pressed(pair[0]):
			push += pair[1]
	if push != Vector2.ZERO:
		own_steps = false
	elif own_steps:
		pause -= delta
		if pause <= 0.0:
			push = PLACES[place].walk[target] - unit.at
			if push.length() < 1.0:
				target = (target + 1) % int(PLACES[place].walk.size())
				pause = 1.8 if target in [1, 3] else 0.0
				push = Vector2.ZERO
	if push == Vector2.ZERO:
		unit.state = "quieto"
		return
	unit.state = "andar"
	push = push.normalized()
	unit.look = _facing(push)
	for axis: Vector2 in [Vector2(push.x, 0), Vector2(0, push.y)]:
		var next := unit.at + axis * SPEED * delta
		if (PLACES[place].room as Rect2).has_point(next) and not PLACES[place].blocks.any(func(b: Rect2) -> bool: return b.grow_individual(5, 0, 5, 0).has_point(next)):
			unit.at = next

func _facing(push: Vector2) -> int:
	if absf(push.x) > absf(push.y) * 0.8:
		return 2 if push.x > 0 else 3
	return 0 if push.y > 0 else 1

# --- La pelea que se juega sola -------------------------------------------------

func _free(cell: Vector2i) -> bool:
	return FIELD.has_point(cell) and cell not in WALLS and not units.any(func(u: Unit) -> bool: return u.cell == cell and u.state != "muerto")

## Casillas a las que llega una unidad, con la anterior de cada una para rehacer el camino.
func _paths(from: Vector2i, limit: int) -> Dictionary:
	var before := {from: from}
	var edge: Array[Vector2i] = [from]
	for step in limit:
		var next: Array[Vector2i] = []
		for cell in edge:
			for side: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
				if not before.has(cell + side) and _free(cell + side):
					before[cell + side] = cell
					next.append(cell + side)
		edge = next
	return before

func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds).timeout

func _fight(mine: int) -> void:
	await _wait(1.0)
	while mine == round_:
		for unit in units.duplicate():
			var foes := units.filter(func(u: Unit) -> bool: return u.team != unit.team and u.state != "muerto")
			if unit.state == "muerto" or foes.is_empty():
				continue
			await _turn(unit, foes, mine)
			if mine != round_:
				return
		if units.all(func(u: Unit) -> bool: return u.team == 0 or u.state == "muerto") or units.all(func(u: Unit) -> bool: return u.team == 1 or u.state == "muerto"):
			active = null
			reach.clear()
			await _wait(4.0)
			if mine == round_:
				_go(1)
			return

func _turn(unit: Unit, foes: Array, mine: int) -> void:
	active = unit
	marked = null
	var before := _paths(unit.cell, 3)
	reach.assign(before.keys())
	shot.emit("turno")
	await _wait(0.55)
	if mine != round_:
		return
	var best := unit.cell
	var prey: Unit = foes[0]
	var score := INF
	for cell: Vector2i in before:
		for foe: Unit in foes:
			var gap: Vector2i = (foe.cell - cell).abs()
			var value := (gap.x + gap.y) * 10.0 + (gap.y * 4.0 if gap.x + gap.y == 1 else 0.0) + foe.life
			if value < score:
				score = value
				best = cell
				prey = foe
	var path: Array[Vector2i] = []
	while best != unit.cell:
		path.push_front(best)
		best = before[best]
	reach.clear()
	for cell in path:
		unit.look = _facing(Vector2(cell - unit.cell))
		unit.state = "andar"
		unit.cell = cell
		while unit.at.distance_to(_center(cell)) > 0.5:
			await get_tree().process_frame
			if mine != round_:
				return
			unit.at = unit.at.move_toward(_center(cell), SPEED * 1.5 * get_process_delta_time())
	unit.state = "quieto"
	var gap := (prey.cell - unit.cell).abs()
	if gap.x + gap.y == 1:
		unit.look = _facing(Vector2(prey.cell - unit.cell))
		await _wait(0.15)
		if mine != round_:
			return
		if prey.state == "quieto":
			prey.look = _facing(Vector2(unit.cell - prey.cell))
		unit.prey = prey
		marked = prey
		await _wait(0.35)
		if mine != round_:
			return
		_act(unit, "atacar")
		await struck_
		shot.emit("golpe")
		await _wait(0.75)
	await _wait(0.2)

# --- Dibujo de suelo, vida y lluvia -----------------------------------------------

func _draw_below() -> void:
	if place == 1:
		_draw_grid()
	for unit in units:
		if unit.state == "muerto" and unit.time > 0.6:  # charco que crece bajo el cuerpo
			var grow := minf(1.0, (unit.time - 0.6) / 2.5)
			below.draw_set_transform(unit.at.round() + Vector2(-6 if unit.lying == 0 else 6, 1), 0, Vector2(1, 0.38))
			below.draw_circle(Vector2.ZERO, 4.0 + 9.0 * grow, Color("4a141e"))
			below.draw_circle(Vector2(-1, -2), 2.0 + 6.0 * grow, Color("641c26"))
	below.draw_set_transform(Vector2.ZERO)
	for at in stains:
		below.draw_rect(Rect2(at, Vector2(2, 1)), Color("5a1a22"))
	var blobs: Array = PLACES[place].shadows.duplicate()
	for unit in units:
		blobs.append([unit.at, 4.0 + float(STRIDE[unit.id])])
	for data: Array in blobs:
		below.draw_set_transform((data[0] as Vector2).round(), 0, Vector2(1, 0.32))
		below.draw_circle(Vector2.ZERO, data[1], Color(0.05, 0.03, 0.08, 0.42))
	# sombras alargadas, en dirección contraria a la luz más cercana
	for unit in units:
		var foot := Vector2.INF
		for lamp: Array in PLACES[place].lamps.slice(0, 2):
			var at: Vector2 = lamp[0] + Vector2(0, [30 if lamp[0].x < 200 else 18, 7, 12][place])
			if unit.at.distance_to(at) < unit.at.distance_to(foot):
				foot = at
		var away := unit.at - foot
		var strength := clampf(1.0 - away.length() / 100.0, 0.0, 1.0) * float(HOURS[hour].light)
		if strength > 0.05 and away.length() > 6.0 and unit.state != "muerto":
			var along := away.normalized() * Vector2(1.0, 0.7)
			below.draw_set_transform_matrix(Transform2D(Vector2(1 if absf(along.y) > 0.2 else 0.6, 0), -along, unit.at.round()))
			below.draw_texture_rect_region(sheets[unit.id], Rect2(-BASE + Vector2(0, 1), FRAME), _region(unit), Color(0.05, 0.03, 0.08, 0.5 * strength))
	below.draw_set_transform_matrix(Transform2D.IDENTITY)

func _draw_grid() -> void:
	for y in range(FIELD.position.y, FIELD.end.y):
		for x in range(FIELD.position.x, FIELD.end.x):
			if Vector2i(x, y) not in WALLS:
				below.draw_rect(Rect2(ORIGIN + Vector2i(x, y) * CELL, Vector2(1, 1)), Color(0.85, 0.8, 0.7, 0.35))
	var tint := ALLY if active and active.team == 0 else FOE
	for cell in reach:
		var box := Rect2(ORIGIN + cell * CELL, CELL).grow(-1)
		below.draw_rect(box, Color(tint, 0.20))
		_corners(below, box, Color(tint.lightened(0.25), 0.7), 3)

func _corners(on: Node2D, box: Rect2, color: Color, size: int) -> void:
	for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 1)]:
		var at := box.position + corner * (box.size - Vector2.ONE)
		var back := Vector2(1, 1) - corner * 2
		on.draw_rect(Rect2(at + Vector2(minf(0, back.x * (size - 1)), 0), Vector2(size, 1)), color)
		on.draw_rect(Rect2(at + Vector2(0, minf(0, back.y * (size - 1))), Vector2(1, size)), color)

func _draw_over() -> void:
	if place == 1:
		_draw_fight()
	for harm in harms:
		_number(harm[0] + Vector2(0, -14.0 * ease(harm[2] / 0.9, 0.35)), harm[1], Color("f4ecd4"))
	if place == 2:
		return
	for l in leaves:
		over.draw_rect(Rect2(Vector2(l.x, l.y).round(), Vector2(2 if sin(l.z * 4.0) > 0 else 1, 1)), Color("8a8c50", 0.75 if hour > 0 else 0.45))
	for drop in blood:
		over.draw_rect(Rect2((drop[0] as Vector2 - Vector2(0, drop[2])).round(), Vector2(1, 2)), Color("8c2430"))
	if not raining:
		return
	var color := Color("9fb4d8", 0.30) if hour == 0 else Color("d8dce4", 0.34)
	for d in drops:
		for k in 3:
			over.draw_rect(Rect2(Vector2(roundf(d.x - k * 0.34), roundf(d.y) + k * 2), Vector2(1, 2)), Color(color, color.a * d.z))
	for s in splashes:
		var r := 1 + int(s.z / 0.12)
		var at := Vector2(s.x, s.y).round()
		over.draw_rect(Rect2(at + Vector2(-r, 0), Vector2(1, 1)), color)
		over.draw_rect(Rect2(at + Vector2(r, 0), Vector2(1, 1)), color)
		if r < 3:
			over.draw_rect(Rect2(at + Vector2(0, -1), Vector2(1, 1)), color)

## Turnos, marcas y barras van por encima de los cuerpos y de la luz.
func _draw_fight() -> void:
	if marked:
		_corners(over, Rect2(ORIGIN + marked.cell * CELL, CELL), FOE.lightened(0.2), 7)
	if active and active.state != "muerto":
		var box := Rect2(active.at.round() - Vector2(16, 17), CELL)
		_corners(over, box, Color("ffe08a"), 7)
		var top: float = active.at.y - BASE.y + (portraits[active.id] as Rect2).position.y - 9 + roundf(sin(clock * 6.0))
		for k in 4:
			over.draw_rect(Rect2(roundf(active.at.x) - 4 + k, roundf(top) + k, 8 - k * 2 + 1, 1), Color("ffe08a"))
	for unit in units:
		if unit.state == "muerto":
			continue
		var at := unit.at.round() + Vector2(-11, 5)
		over.draw_rect(Rect2(at, Vector2(22, 5)), Color("140f18"))
		over.draw_rect(Rect2(at + Vector2(1, 1), Vector2(ceilf(20.0 * unit.life / FULL), 3)), ALLY if unit.team == 0 else FOE)
		over.draw_rect(Rect2(at + Vector2(1, 1), Vector2(ceilf(20.0 * unit.life / FULL), 1)), (ALLY if unit.team == 0 else FOE).lightened(0.3))
		if unit.team == 1:  # el enemigo se distingue también por la forma: dos puntas
			for side in [-1, 22]:
				over.draw_rect(Rect2(at + Vector2(side, 0), Vector2(1, 5)), FOE)
				over.draw_rect(Rect2(at + Vector2(side + (-1 if side < 0 else 1), 1), Vector2(1, 3)), FOE)
	# fila de turnos: quien actúa ahora, primero
	var alive := units.filter(func(u: Unit) -> bool: return u.state != "muerto")
	while active in alive and alive[0] != active:
		alive.push_back(alive.pop_front())
	var x := VIEW.x / 2 - alive.size() * 12
	for unit: Unit in alive:
		var now := unit == active
		var box := Rect2(x, 6, 21, 19 + (3 if now else 0))
		over.draw_rect(box.grow(1), Color("140f18"))
		over.draw_rect(box, Color("ffe08a") if now else ALLY.darkened(0.25) if unit.team == 0 else FOE.darkened(0.25))
		over.draw_rect(box.grow(-1), Color("2b2733"))
		over.draw_texture_rect_region(sheets[unit.id], Rect2(box.position + Vector2(2, 2 + (2 if now else 0)), Vector2(17, 15)), portraits[unit.id])
		x += 24

func _number(at: Vector2, value: int, color: Color) -> void:
	var text := str(value)
	at = at.round() - Vector2(text.length() * 4, 0)
	for layer: Array in [[Color("140f18"), 1.0], [color, 0.0]]:
		for n in text.length():
			for k in 15:
				if DIGITS[int(text[n])][k] == "1":
					over.draw_rect(Rect2(at + Vector2(n * 8 + k % 3 * 2, k / 3 * 2), Vector2(2, 2)).grow(layer[1]), layer[0])

func _weather(delta: float) -> void:
	for i in drops.size():
		var d := drops[i]
		d.x -= 34.0 * d.z * delta
		d.y += 210.0 * d.z * delta
		if d.y > VIEW.y + 6:
			d = Vector3(randf() * VIEW.x * 1.1, -6, randf_range(0.7, 1.2))
		drops[i] = d
	if raining and place != 2 and randf() < delta * 90.0:
		var wet: Rect2 = PLACES[place].puddles.pick_random()
		var at := Vector2(randf() * VIEW.x, randf_range(168, VIEW.y)) if randf() < 0.6 else wet.position + Vector2(randf(), randf()) * wet.size
		splashes.append(Vector3(at.x, at.y, 0.0))
	for i in splashes.size():
		splashes[i].z += delta
	splashes = splashes.filter(func(s: Vector3) -> bool: return s.z < 0.36)
	for i in leaves.size():
		var l := leaves[i]
		l.z += delta
		l += Vector3((-9.0 + sin(l.z * 2.0) * 12.0) * delta, 9.0 * delta, 0)
		if l.y > VIEW.y or l.x < 0:
			l = Vector3(randf_range(60, VIEW.x), randf_range(20, 90), randf() * TAU)
		leaves[i] = l

# --- Capturas para la mesa -------------------------------------------------------

func _shoot(id: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/arte_%s.png" % [OS.get_cmdline_user_args()[-1], id])

func _capture() -> void:
	seed(7)
	_go(0)
	own_steps = false
	for view: Array in [[0, "aldea_noche"], [1, "aldea_atardecer"], [2, "aldea_dia"]]:
		hour = view[0]
		await _wait(0.5)
		await _shoot(view[1])
	_go(2)
	for view: Array in [[0, "interior_noche"], [2, "interior_dia"]]:
		hour = view[0]
		await _wait(0.5)
		await _shoot(view[1])
	hour = 0
	_go(1)
	var count := {"turno": 0, "golpe": 0}
	for i in 24:
		var id: String = await shot
		count[id] += 1
		if id == "turno":
			await _wait(0.3)
		await _shoot("%s%02d" % [id, count[id]])
	await _wait(1.5)
	await _shoot("pelea_final")
	hour = 2
	await _wait(0.3)
	await _shoot("pelea_dia")
	get_tree().quit()
