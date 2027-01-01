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

func test_a_house_opens_only_while_it_hides_the_hero() -> void:
	var land := village()
	land.move_hero(Vector2(25.5, 7.5))  # detrás de la taberna
	for i in 10:
		land._process(0.05)
	equal(land._open.size(), 1, "se abre la taberna y nada más")
	equal(land.door_at(land.to_ui(land.hero.position + Land.CHEST)), Vector2i(-1, -1), "por el hueco se señala el suelo")
	equal(land.door_at(land.cell_center(Vector2i(21, 8))), Vector2i(25, 10), "el resto sigue siendo la casa")
	land.move_hero(Vector2(25.5, 13.5))
	for i in 10:
		land._process(0.05)
	check(land._open.is_empty(), "y se cierra al salir")
	land.free()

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
