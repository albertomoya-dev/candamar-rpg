extends TestCase

func village(flags: Array = [], events: Array[String] = []) -> Land:
	var s := GameState.create("humano")
	for flag: String in flags:
		s.flags[flag] = true
	s.events = events
	s.enter("aldea", Vector2i(25, 13))
	var land := Land.new()
	tree.root.add_child(land)
	land.open(Area.open("aldea", s), s)
	land.fit(Vector2(1280, 720))
	return land

func test_the_story_changes_the_village() -> void:
	for case: Array in [[[], ["jimena", "molino", "tendedero"], ["quemada", "molino_roto", "carro"]],
			[["robo"], ["quemada"], ["jimena", "tendedero"]], [["pelea"], ["molino_roto"], ["molino"]]]:
		var land := village(case[0])
		for img: String in case[1]:
			check(land.standing().has(img), "%s: está %s" % [case[0], img])
		for img: String in case[2]:
			check(not land.standing().has(img), "%s: no está %s" % [case[0], img])
		land.free()
	var fair := village([], ["buhonera"])
	check(fair.standing().has("carro"), "el carro llega con ella")
	fair.free()

func test_every_neighbour_has_a_drawing() -> void:
	for npc: Dictionary in GameData.table("areas").aldea.npcs:
		check(FileAccess.file_exists(Land.PEOPLE + npc.get("sheet", npc.look) + ".json"), "dibujo de " + npc.name)
	for race in Game.RACES:
		check(Actor.book(race, Land.PEOPLE).frames.has("correr"), race + " corre")

func test_the_camera_never_leaves_the_map() -> void:
	var land := village()
	for screen: Vector2 in [Vector2(1280, 720), Vector2(1707, 720), Vector2(1280, 800)]:
		land.fit(screen)
		for corner: Vector2 in [Vector2(2.5, 3.5), Vector2(47.5, 27.5)]:
			land.move_hero(corner)
			var first := land.to_ui(Vector2.ZERO)
			var last := land.to_ui(land._map)
			check(first.x <= 0.5 and first.y <= 0.5 and last.x >= screen.x - 1.5 and last.y >= screen.y - 1.5, "%s desde %s" % [screen, corner])
	land.free()

func test_pointing_at_a_house_means_its_door() -> void:
	var land := village()
	land.move_hero(Vector2(25.5, 13.5))
	equal(land.door_at(land.cell_center(Vector2i(22, 7))), Vector2i(25, 10), "la taberna, por la fachada")
	equal(land.door_at(land.cell_center(Vector2i(25, 16))), Vector2i(-1, -1), "la plaza no es una casa")
	land.free()

func test_hero_runs_and_stops() -> void:
	var land := village()
	land.move_hero(Vector2(26.5, 13.5))
	equal([land.hero.gesture, land.hero.look], ["correr", Actor.Look.RIGHT], "corre hacia donde va")
	land.rest_hero()
	equal(land.hero.gesture, "quieto", "y se para")
	land.free()

func test_what_hides_the_hero_lets_it_be_seen() -> void:
	var land := village()
	land.move_hero(Vector2(25.5, 7.5))  # detrás de la taberna
	for i in 10:
		land._process(0.05)
	check(land._behind == 1.0 and land._open.is_empty(), "el edificio no se abre: se ve la silueta")
	equal(land.door_at(land.to_ui(land.hero.position + Land.CHEST)), Vector2i(-1, -1), "junto a la silueta se señala el suelo")
	equal(land.door_at(land.cell_center(Vector2i(21, 8))), Vector2i(25, 10), "el resto sigue siendo la casa")
	land.move_hero(Vector2(21.5, 17.5))  # detrás de un árbol
	for i in 10:
		land._process(0.05)
	check(land._behind == 0.0 and land._open.size() == 1, "el árbol sí se abre")
	land.move_hero(Vector2(25.5, 13.5))
	for i in 10:
		land._process(0.05)
	check(land._behind == 0.0 and land._open.is_empty(), "y todo se cierra al salir")
	land.free()

func explorer(at: Vector2i, flags := {}, events: Array[String] = []) -> Game:
	var game: Game = load("res://scenes/game.tscn").instantiate()
	tree.root.add_child(game)
	game.new_game("orco", "Nora")
	game.explore.dismiss()
	game.explore.dismiss()
	game.state.flags = flags
	game.state.events = events
	game.state.enter("aldea", at)
	game.explore.open(game.state)
	return game

func test_every_click_gets_an_answer() -> void:
	# [desde, clic, dónde acaba, qué se abre]
	for case: Array in [[Vector2i(38, 12), Vector2i(41, 9), 11, "ventana"], [Vector2i(38, 12), Vector2i(42, 8), 11, "ventana"],
			[Vector2i(40, 25), Vector2i(42, 22), 24, "roble"]]:
		var game := explorer(case[0])
		game.explore.click_cell(case[1])
		for i in 200:
			if not game.dialogue_view.visible:
				game.explore.step(Vector2.ZERO, 0.05)
		check(game.dialogue_view.visible, "%s responde" % case[3])
		check(game.state.cell().y >= case[2] - 1, "%s: se queda delante (%s)" % [case[3], game.state.cell()])
		game.free()
	var house := explorer(Vector2i(12, 24))
	house.explore.click_cell(Vector2i(12, 22))
	for i in 100:
		house.explore.step(Vector2.ZERO, 0.05)
	check(house.explore.speech.visible and house.explore.speech_text.text.contains("telar"), "la casa de Jimena responde")
	house.free()
	var fair := explorer(Vector2i(20, 17), {}, ["buhonera"])
	fair.explore.click_cell(Vector2i(18, 15))
	check(not fair.explore.route_target.is_empty() and fair.explore.route_target.id == "buhonera", "el carro lleva a la buhonera")
	fair.free()
	var wood := explorer(Vector2i(25, 15))
	wood.explore.click_cell(Vector2i(21, 20))  # un árbol
	check(not wood.explore.route.is_empty(), "un árbol: se acerca")
	check(not Area.open("aldea", wood.state).is_solid(wood.explore.route[-1]), "sin meterse en él")
	wood.free()

func test_the_interface_keeps_its_own_clicks() -> void:
	var game := explorer(Vector2i(25, 13))
	for at: Vector2 in [Vector2(1150, 90), Vector2(120, 60)]:  # mapa y ficha
		var click := InputEventMouseButton.new()
		click.button_index = MOUSE_BUTTON_LEFT
		click.pressed = true
		click.position = at
		click.global_position = at
		tree.root.push_input(click)
		check(game.explore.route.is_empty(), "no anda al pulsar en %s" % at)
	var ground := InputEventMouseButton.new()
	ground.button_index = MOUSE_BUTTON_LEFT
	ground.pressed = true
	ground.position = Vector2(640, 560)
	ground.global_position = ground.position
	tree.root.push_input(ground)
	check(not game.explore.route.is_empty(), "en el suelo, sí")
	game.free()

func test_hero_stops_beside_whoever_it_talks_to() -> void:
	var game: Game = load("res://scenes/game.tscn").instantiate()
	tree.root.add_child(game)
	game.new_game("orco", "Nora")
	game.explore.dismiss()
	game.state.enter("aldea", Vector2i(24, 12))
	game.explore.open(game.state)
	game.explore.click_cell(Vector2i(24, 15))
	for i in 200:
		if not game.dialogue_view.visible:
			game.explore.step(Vector2.ZERO, 0.05)
	check(game.dialogue_view.visible, "hablan")
	equal(game.state.cell().y, 15, "se pone a su lado, no delante")
	equal(game.explore.land.hero.gesture, "quieto", "deja de correr")
	equal(game.explore.land.hero.look, Actor.Look.RIGHT if game.state.cell().x < 24 else Actor.Look.LEFT, "y lo mira")
	game.free()
