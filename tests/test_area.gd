extends TestCase

func state(flags: Array = []) -> GameState:
	var s := GameState.create("humano")
	for flag: String in flags:
		s.flags[flag] = true
	return s

func test_maps_are_consistent() -> void:
	for id: String in GameData.table("areas"):
		var area := Area.open(id, state())
		for row: String in area.rows:
			equal(row.length(), area.size.x, "ancho de %s" % id)
		for cell: Vector2i in area.exits:
			var exit: Dictionary = area.exits[cell]
			var other := Area.open(exit.to, state())
			check(not other.is_solid(exit.at), "%s: llegada libre a %s" % [id, exit.to])
			check(not other.exits.has(exit.at), "%s: no rebota desde %s" % [id, exit.to])
			if id == "cueva":
				continue  # se entra por el roble
			var back := false
			for other_cell: Vector2i in other.exits:
				back = back or (other.exits[other_cell].to == id and not other.path(exit.at, other_cell).is_empty())
			check(back, "se puede volver de %s a %s" % [exit.to, id])

func test_everything_can_be_reached() -> void:
	for i in GameData.table("areas").size() * 2:
		var id: String = GameData.table("areas").keys()[i / 2]
		var everyone := state(["convencidos", "condesa"] if i % 2 == 0 else ["condesa", "robo"])
		everyone.events = GameState.EVENTS.duplicate()
		var area := Area.open(id, everyone)
		var start: Vector2i = area.exits[area.exits.keys()[0]].at
		for other_id: String in GameData.table("areas"):
			for exit: Dictionary in Area.open(other_id, state()).exits.values():
				if exit.to == id:
					start = exit.at
		if id == "cueva":
			start = Vector2i(1, 4)
		for thing in area.npcs + area.objects:
			check(Battle.distance(start, thing.cell) == 1 or not area.path_beside(start, thing.cell).is_empty(), "%s: se llega a %s" % [id, thing.name])

func test_big_step_does_not_cross_walls() -> void:
	var house := Area.open("casa", state())
	var pos := house.move(Vector2(3.5, 3.5), Vector2(50, 0))
	check(pos.x < 7.0 and pos.x > 6.0, "se para en la pared: %s" % pos)
	var slid := house.move(Vector2(6.6, 3.5), Vector2(1, 0.5))
	check(slid.y > 3.8, "resbala por la pared")

func test_unreachable_click_gives_no_path() -> void:
	var village := Area.open("aldea", state())
	equal(village.path(Vector2i(10, 10), Vector2i(0, 0)), [] as Array[Vector2i], "árbol")
	equal(village.path(Vector2i(10, 10), Vector2i(-5, 99)), [] as Array[Vector2i], "fuera del mapa")

func test_mill_battle_only_until_won() -> void:
	var mill := Area.open("molino", state())
	equal(mill.foes.size(), 3, "bandidos")
	check(not mill.starts_encounter(Vector2i(4, 4)), "aún no")
	check(mill.starts_encounter(Vector2i(5, 4)), "empieza")
	check(not Area.open("molino", state(["molino_resuelto"])).starts_encounter(Vector2i(9, 4)), "no se repite")

func test_battle_keeps_and_returns_state() -> void:
	var s := GameState.create("humano")
	s.enter("molino", Vector2i(5, 3))
	s.hp = 17
	s.wounds["pierna"] = true
	var b := s.start_battle("molino", 1)
	equal([b.units[0].cell, b.units[0].hp, b.units[0].move_range()], [Vector2i(5, 3), 17, 3], "entra como estaba")
	b.units[0].hp = 9
	b.units[0].cell = Vector2i(8, 2)
	b.winner = 0
	s.finish_battle(b, {"win_flags": ["sello"], "lose_flag": "derrota"})
	equal([s.hp, s.cell(), s.flags.has("sello")], [9, Vector2i(8, 2), true], "sale como acabó")

func test_defeat_is_always_recoverable() -> void:
	var s := GameState.create("orco")
	for i in 3:
		s.enter("molino", Vector2i(5, 3))
		var b := s.start_battle("molino", i)
		b.units[0].hp = 0
		b.winner = 1
		s.finish_battle(b, {"win_flags": ["sello"], "lose_flag": "derrota"})
		equal([s.area_id, s.hp, s.wounds.is_empty()], ["casa", 19, false], "despierta herido")
		check(not Area.open("casa", s).is_solid(s.cell()), "en sitio libre")
		s.sleep()
		equal([s.hp, s.wounds.size()], [38, 0], "dormir cura")

func test_lines_follow_the_story() -> void:
	var s := GameState.create("enano")
	check(Dialogue.open("jimena", s, 1).text().contains("Alex"), "antes, por tu nombre")
	s.flags["robo"] = true
	check(Dialogue.open("jimena", s, 1).text().contains("quemado"), "después")

func test_choices_change_the_places() -> void:
	equal(Area.open("taberna", state()).npcs.size(), 1, "sin la jefa")
	equal(Area.open("taberna", state(["convencidos"])).npcs.size(), 2, "la jefa bebe en la taberna")

func test_the_cart_only_blocks_while_it_is_there() -> void:
	var s := state()
	check(not Area.open("aldea", s).is_solid(Vector2i(18, 15)), "sin buhonera se pasa")
	s.events = ["buhonera"]
	check(Area.open("aldea", s).is_solid(Vector2i(18, 15)), "con ella, no")

func test_open_ground_is_crossed_in_a_straight_line() -> void:
	var village := Area.open("aldea", state())
	var from := Vector2i(10, 12)
	var steps := village.path(from, Vector2i(23, 14))
	var short := village.straighten(Vector2(from) + Vector2(0.5, 0.5), steps)
	check(steps.size() > 10 and short.size() <= 3, "pocos tramos: %d" % short.size())
	equal(short[-1], Vector2i(23, 14), "llega")
	var round_house := village.path(Vector2i(5, 11), Vector2i(9, 5))  # detrás de casa
	var at := Vector2(5.5, 11.5)
	for stop in village.straighten(at, round_house):
		var end := Vector2(stop) + Vector2(0.5, 0.5)
		for k in 40:
			check(village._fits(at.lerp(end, k / 39.0)), "no atraviesa nada yendo a %s" % stop)
		at = end

func test_bandit_cells_are_plain_floor_after_winning() -> void:
	var mill := Area.open("molino", state(["molino_resuelto"]))
	for foe in Area.open("molino", state()).foes:
		check(not mill.is_solid(foe.cell), "queda libre la casilla de %s" % foe.look)
		check(not Area.INDOOR_SOLID.contains(mill.symbol(foe.cell)), "%s no se dibuja como mueble" % foe.look)

func test_every_part_of_a_thing_can_be_clicked() -> void:
	for flags: Array in [[], ["robo", "pelea"], ["noche"]]:
		var village := Area.open("aldea", state(flags))
		for thing in village.npcs + village.objects:
			for spot in Area._spots(thing):
				var way := village.path_beside(Vector2i(25, 13), spot)
				check(not way.is_empty(), "%s %s responde en %s" % [flags, thing.name, spot])
				if not way.is_empty() and village.objects.has(thing):
					check(way[-1].y >= thing.cell.y - 1, "%s: no se queda detrás (%s)" % [thing.name, way[-1]])

func test_a_brushed_corner_does_not_trap() -> void:
	var village := Area.open("aldea", state())
	var stuck := Vector2(12.1, 10.1)  # el cuerpo toca la esquina de la casa
	check(not village._fits(stuck), "la esquina roza")
	check(village.move(stuck, Vector2(0.1, 0.1)) != stuck, "pero sale")
