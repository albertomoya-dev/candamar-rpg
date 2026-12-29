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
	while not game.battle_view.visible or game.battle_view.busy:
		await process_frame
	await _shot("7_pelea")
	quit()

func _shot(name: String) -> void:
	for i in 4:
		await process_frame
	root.get_texture().get_image().save_png("%s/%s.png" % [out, name])
