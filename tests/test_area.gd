extends TestCase

func test_maps_are_consistent() -> void:
	for id: String in GameData.table("areas"):
		var area := Area.open(id, {})
		for row: String in area.rows:
			equal(row.length(), area.size.x, "ancho de %s" % id)
		for cell: Vector2i in area.exits:
			var exit: Dictionary = area.exits[cell]
			var other := Area.open(exit.to, {})
			check(not other.is_solid(exit.at), "%s: llegada libre a %s" % [id, exit.to])
			check(not other.exits.has(exit.at), "%s: no rebota desde %s" % [id, exit.to])
			var back := false
			for other_cell: Vector2i in other.exits:
				back = back or (other.exits[other_cell].to == id and not other.path(exit.at, other_cell).is_empty())
			check(back, "se puede volver de %s a %s" % [exit.to, id])

func test_everything_can_be_reached() -> void:
	for id: String in GameData.table("areas"):
		var area := Area.open(id, {})
		var start: Vector2i = area.exits[area.exits.keys()[0]].at
		for other_id: String in GameData.table("areas"):
			for exit: Dictionary in Area.open(other_id, {}).exits.values():
				if exit.to == id:
					start = exit.at
		for thing in area.npcs + area.objects:
			check(not area.path_beside(start, thing.cell).is_empty(), "%s: se llega a %s" % [id, thing.name])

func test_big_step_does_not_cross_walls() -> void:
	var house := Area.open("casa", {})
	var pos := house.move(Vector2(3.5, 3.5), Vector2(50, 0))
	check(pos.x < 7.0 and pos.x > 6.0, "se para en la pared: %s" % pos)
	var slid := house.move(Vector2(6.6, 3.5), Vector2(1, 0.5))
	check(slid.y > 3.8, "resbala por la pared")

func test_unreachable_click_gives_no_path() -> void:
	var village := Area.open("aldea", {})
	equal(village.path(Vector2i(3, 6), Vector2i(0, 0)), [] as Array[Vector2i], "árbol")
	equal(village.path(Vector2i(3, 6), Vector2i(-5, 99)), [] as Array[Vector2i], "fuera del mapa")

func test_mill_battle_only_until_won() -> void:
	var mill := Area.open("molino", {})
	equal(mill.foes.size(), 3, "bandidos")
	check(not mill.starts_battle(Vector2i(4, 4)), "aún no")
	check(mill.starts_battle(Vector2i(5, 4)), "empieza")
	check(not Area.open("molino", {"sello": true}).starts_battle(Vector2i(9, 4)), "no se repite")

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
	s.finish_battle(b, "sello")
	equal([s.hp, s.cell(), s.flags.has("sello")], [9, Vector2i(8, 2), true], "sale como acabó")

func test_defeat_is_always_recoverable() -> void:
	var s := GameState.create("orco")
	for i in 3:
		s.enter("molino", Vector2i(5, 3))
		var b := s.start_battle("molino", i)
		b.units[0].hp = 0
		b.winner = 1
		s.finish_battle(b, "sello")
		equal([s.area_id, s.hp, s.wounds.is_empty()], ["casa", 19, false], "despierta herido")
		check(not Area.open("casa", s.flags).is_solid(s.cell()), "en sitio libre")
		s.sleep()
		equal([s.hp, s.wounds.size()], [38, 0], "dormir cura")

func test_lines_follow_the_story() -> void:
	var s := GameState.create("enano")
	var herald: Dictionary = Area.open("aldea", {}).npcs[0]
	check(s.line_for(herald).contains("robaron"), "antes")
	s.flags["derrota"] = true
	s.flags["sello"] = true
	check(s.line_for(herald).contains("El sello real") or s.line_for(herald).contains("sello real"), "después")

func test_bandit_cells_are_plain_floor_after_winning() -> void:
	var mill := Area.open("molino", {"sello": true})
	for foe in Area.open("molino", {}).foes:
		check(not mill.is_solid(foe.cell), "queda libre la casilla de %s" % foe.look)
		check(not Area.INDOOR_SOLID.contains(mill.symbol(foe.cell)), "%s no se dibuja como mueble" % foe.look)
