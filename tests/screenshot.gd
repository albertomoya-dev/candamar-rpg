extends SceneTree
## Herramienta: godot --path . -s tests/screenshot.gd -- <carpeta de salida>

var out: String

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	out = OS.get_cmdline_user_args()[0]
	var game: Game = load("res://scenes/game.tscn").instantiate()
	root.add_child(game)
	await _shot("1_titulo")
	game.new_game("enano")
	await _shot("2_casa")
	game.explore.speech.hide()
	for place: Array in [["aldea", Vector2i(13, 7), "3_aldea"], ["aldea", Vector2i(22, 12), "4_roble"],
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
	game.battle_view.hover = Vector2i(8, 2)
	game.battle_view._refresh()
	await _shot("8_pelea")
	game.battle_view.hide()
	game.explore.show()
	game.state.flags = {"robo": true, "sello": true, "molino_resuelto": true, "silencio": true, "derrota": true}
	game.state.enter("aldea", Vector2i(7, 9))
	game.explore.open(game.state)
	await _shot("9_robo")
	game._show_epilogue()
	await _shot("10_final")
	game.epilogue.hide()
	game.state.path = "acecho"
	game.state.events = ["buhonera", "mensajero"]
	game.state.flags["medallon"] = true
	game.state.enter("aldea", Vector2i(10, 10))
	game.explore.open(game.state)
	await _shot("11_eventos")
	game.state.enter("cueva", Vector2i(5, 3))
	game._start_battle(false)
	while game.battle_view.busy:
		await process_frame
	game.battle_view._hurt(game.battle_view.battle.units[1].id, 5, "-4 roce", Color.WHITE)
	await _shot("12_cueva")
	quit()

func _shot(name: String) -> void:
	for i in 4:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [out, name])
