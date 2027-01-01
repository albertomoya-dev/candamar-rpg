extends SceneTree
## Herramienta: godot --path . -s tests/screenshot.gd -- <carpeta de salida>

var out: String

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	root.mode = Window.MODE_WINDOWED  # sin tapar la pantalla de quien trabaja
	root.size = Vector2i(int(OS.get_environment("ANCHO")), int(OS.get_environment("ALTO"))) if OS.has_environment("ANCHO") else Vector2i(1280, 720)
	out = OS.get_cmdline_user_args()[0]
	var game: Game = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await _shot("1_titulo")
	game.name_edit.text = "Nora"
	game._check_name("Nora")
	await _shot("1b_nombre")
	game.new_game("enano", "Nora")
	await _shot("2_casa")
	game.explore.speech.hide()
	for place: Array in [["aldea", Vector2i(25, 13), "3_aldea"], ["aldea", Vector2i(40, 24), "4_roble"],
			["taberna", Vector2i(3, 2), "5_taberna"], ["molino", Vector2i(4, 3), "6_molino"]]:
		game.state.enter(place[0], place[1])
		game.explore.open(game.state)
		await _shot(place[2])
	game.explore.click_cell(Vector2i(5, 3))
	while not game.dialogue_view.visible:
		await process_frame
	await _shot("7_jefa")
	await game.dialogue_view.choose(3)
	while game.battle_view.busy:
		await process_frame
	game.battle_view.player().cooldowns["hoja_cargada"] = 2
	game.battle_view._hover(Vector2i(8, 2))
	game.battle_view.hud.refresh()
	await _shot("8_pelea")
	game.battle_view.hide()
	game.explore.show()
	game.state.flags = {"robo": true, "sello": true, "molino_resuelto": true, "silencio": true, "derrota": true}
	game.state.enter("aldea", Vector2i(13, 24))
	game.explore.open(game.state)
	await _shot("9_robo")
	game._show_epilogue()
	await _shot("10_final")
	game.epilogue.hide()
	game.state.path = "acecho"
	game.state.events = ["buhonera", "mensajero"]
	game.state.flags["medallon"] = true
	game.state.enter("aldea", Vector2i(18, 17))
	game.explore.open(game.state)
	await _shot("11_eventos")
	game.state.enter("cueva", Vector2i(5, 3))
	game._start_battle(false)
	while game.battle_view.busy:
		await process_frame
	await _shot("12_cueva")
	game.battle_view.hide()
	game.explore.show()
	game.state.flags = {"robo": true, "sello": true, "molino_resuelto": true, "fin": true, "noche": true}
	game.state.enter("aldea", Vector2i(11, 12))
	game.explore.open(game.state)
	await _shot("13_noche")
	game.state.enter("casa", Vector2i(4, 3))
	game.explore.open(game.state)
	await _shot("14_vispera")
	game.explore.interact(game.explore.area.npcs[0])
	await game.dialogue_view.choose(0)
	await game.dialogue_view.choose(0)
	await _shot("15_pregunta")
	game.dialogue_view.hide()
	game.explore.paused = false
	game.state.flags = {"condesa": true}
	game.state.enter("aldea", Vector2i(13, 13))
	game.explore.open(game.state)
	game.explore.open_voice()
	game.explore.voice_edit.text = "Condesa"
	await _shot("16_decir")
	game.explore.close_voice()
	game.explore.dismiss()
	game.state.flags = {"robo": true, "silencio": true, "jimena_callas": true, "motivo_perdida": true, "derrota": true,
		"medallon": true, "mensajero_robado": true, "ev_mensajero": true}
	game._show_epilogue()
	await _shot("17_final_largo")
	quit()

func _shot(name: String) -> void:
	for i in 4:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [out, name])
