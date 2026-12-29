extends TestCase

func open() -> Game:
	var game: Game = load("res://scenes/game.tscn").instantiate()
	tree.root.add_child(game)
	game.explore.set_process(false)  # la prueba marca el paso
	game.battle_view.speed = 50.0
	game.new_game("humano")
	game.explore.speech.hide()
	return game

func walk_to(game: Game, c: Vector2i) -> void:
	game.explore.click_cell(c)
	for i in 600:
		if game.explore.route.is_empty():
			return
		game.explore.step(Vector2.ZERO, 0.05)

func go_to_mill(game: Game) -> void:
	walk_to(game, Vector2i(3, 5))
	equal(game.state.area_id, "aldea", "sale de casa")
	walk_to(game, Vector2i(20, 5))
	equal(game.state.area_id, "molino", "entra en el molino")
	walk_to(game, Vector2i(5, 3))

func finish(game: Game, winner: int) -> void:
	while game.battle_view.busy:
		await tree.process_frame
	var b := game.battle_view.battle
	for u in b.units:
		if u.team != winner:
			u.hp = 0
	b.winner = winner
	game.battle_view.finished.emit()

func test_story_from_bed_to_seal() -> void:
	var game := open()
	go_to_mill(game)
	check(game.battle_view.visible and not game.explore.visible, "empieza la pelea")
	equal(game.battle_view.player().cell, Vector2i(5, 3), "en la casilla donde estaba")
	await finish(game, 0)
	check(game.explore.visible and game.state.flags.has("sello"), "vuelve con el sello")
	equal(game.explore.area.foes.size(), 0, "sin bandidos")
	game.explore.speech.hide()
	walk_to(game, Vector2i(9, 4))
	check(not game.battle_view.visible, "no se repite")
	walk_to(game, Vector2i(0, 4))
	walk_to(game, Vector2i(14, 6))
	check(game.explore.speech_text.text.contains("sello real"), "el heraldo lo reconoce")
	game.free()

func test_defeat_sleep_and_return() -> void:
	var game := open()
	go_to_mill(game)
	await finish(game, 1)
	equal([game.state.area_id, game.state.hp], ["casa", 20], "despierta en casa")
	game.explore.speech.hide()
	game.explore.interact(game.explore.area.interactable_near(game.state.pos))
	equal([game.state.hp, game.state.wounds.size()], [40, 0], "la cama está al alcance y cura")
	game.explore.speech.hide()
	go_to_mill(game)
	check(game.battle_view.visible, "puede volver a intentarlo")
	while game.battle_view.busy:
		await tree.process_frame
	game.free()

func test_keys_and_mouse() -> void:
	var game := open()
	var start := game.state.pos
	game.explore.step(Vector2.RIGHT, 0.2)
	check(game.state.pos.x > start.x + 0.8, "teclas")
	await tree.process_frame
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = tree.root.get_screen_transform() * game.explore.cell_to_screen(Vector2i(2, 4))
	tree.root.push_input(click)
	check(not game.explore.route.is_empty() and game.explore.route[-1] == Vector2i(2, 4), "clic real")
	game.free()
