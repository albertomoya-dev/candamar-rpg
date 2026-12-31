extends SceneTree
## La pelea en movimiento: godot --path . -s tests/screenshot_battle.gd -- <carpeta de salida> [1|2|3]
## Guarda varios momentos de cada habilidad, sin pasar por el resto del juego.
## El número elige una de las tres partes, para sacarlas a la vez.

var out: String
var view: BattleView

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	root.mode = Window.MODE_WINDOWED  # sin tapar la pantalla de quien trabaja
	root.size = Vector2i(int(OS.get_environment("ANCHO")), int(OS.get_environment("ALTO"))) if OS.has_environment("ANCHO") else Vector2i(1280, 720)
	out = OS.get_cmdline_user_args()[0]
	var part := OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	if OS.has_environment("DISTANCIA"):
		Stage.reach = int(OS.get_environment("DISTANCIA"))
	view = BattleView.new()
	root.add_child(view)
	if part in ["", "1"]:
		await _open("molino", "humano", 5)
		await _shot("a_reposo")
		view._hover(Vector2i(4, 3))
		view.hud.refresh()
		await _shot("a_mover")
		await _ability("tajo", "humano", Vector2i(5, 4), Vector2i(6, 4), [0.28, 0.40])
		await _ability("empujon", "orco", Vector2i(3, 3), Vector2i(4, 3), [0.20, 0.45])
	if part in ["", "2"]:
		await _ability("hoja_cargada", "humano", Vector2i(3, 5), Vector2i(4, 5), [0.45, 0.85])
		await _ability("honda", "enano", Vector2i(2, 4), Vector2i(6, 4), [0.40, 0.62])
		await _ability("hoja_runica", "orco", Vector2i(3, 3), Vector2i(6, 3), [0.85, 1.0])
		await _ability("aliento", "enano", Vector2i(3, 5), Vector2i(3, 5), [0.40, 0.85])
	if part in ["", "3"]:
		await _open("molino", "humano", 5)
		var table: Vector2i = view.battle.tables.keys()[0]
		_put("jugador", table + Vector2i.LEFT)
		view.choose_ability("volcar_mesa")
		view.click_cell(table)
		await _moments("volcar_mesa", [0.27, 0.75])
		await _open("cueva", "humano", 5)
		await _shot("c_cueva")
		var root_foe: Unit = view.battle.units.filter(func(u: Unit) -> bool: return u.kind == "raigon")[0]
		_put("jugador", Vector2i(5, 3))
		_put(root_foe.id, Vector2i(7, 3))
		view._play([{"type": "attack", "unit": root_foe.id, "target": "jugador", "ability": "latigo", "result": "critico", "covered": false, "damage": 8, "hp": 32}] as Array[Dictionary])
		await _moments("latigo", [0.42, 0.62])
		await create_timer(0.6).timeout
		view._play([{"type": "death", "unit": root_foe.id}] as Array[Dictionary])
		await _moments("muerte", [0.9])
		view.hud.overlay_title.text = "Victoria"
		view.hud.overlay.modulate.a = 1.0
		view.hud.overlay.show()
		await _shot("d_victoria")
	quit()

func _ability(id: String, race: String, from: Vector2i, target: Vector2i, seconds: Array) -> void:
	await _open("molino", race, 5)
	_put("jugador", from)
	if target != from:
		_put(view.battle.units[1].id, target)
	view.player().abilities[0] = id
	(view.hud.bar.get_child(0) as AbilityCard).id = id
	view.player().hp = 24
	view.shown["jugador"].hp = 24
	view.hud.refresh()
	view.choose_ability(id)
	if target != from:
		view._hover(target)
		view.hud.refresh()
		await _shot("b_%s_0" % id)
		view.click_cell(target)
	await _moments(id, seconds)

func _open(id: String, race: String, dice: int) -> void:
	while view.busy:
		await process_frame
	await view.start(Battle.create(id, race, dice), Vector2(1, 4))
	await create_timer(1.3).timeout  # que se vaya el aviso

func _put(id: String, cell: Vector2i) -> void:
	view.battle.unit_by_id(id).cell = cell
	view._place(id, Vector2(cell))

func _moments(name: String, seconds: Array) -> void:
	var before := 0.0
	for i in seconds.size():
		await create_timer(seconds[i] - before).timeout
		before = seconds[i]
		await _shot("b_%s_%d" % [name, i + 1], 1)

func _shot(name: String, frames := 3) -> void:
	for i in frames:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [out, name])
