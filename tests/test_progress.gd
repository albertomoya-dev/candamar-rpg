extends TestCase

func test_path_is_forged_once() -> void:
	var s := GameState.create("humano")
	s.add_forge({"acero": 5})
	equal(s.claim_path(), "", "todavía no")
	s.add_forge({"acero": 1, "acecho": 9})
	equal(s.claim_path(), "acecho", "gana el más avanzado")
	equal(s.claim_path(), "", "no se anuncia dos veces")
	s.add_forge({"acero": 50})
	equal([s.claim_path(), s.path], ["", "acecho"], "es definitivo")
	equal(s.abilities().size(), 6, "siguen siendo 6")
	check(s.abilities().has("tiro_certero") and not s.abilities().has("honda"), "transforma la habilidad")
	equal(s.skill("sigilo"), 3, "bonificación")

func test_every_path_is_usable_in_battle() -> void:
	for path: String in GameData.table("forge"):
		var s := GameState.create("orco")
		s.path = path
		s.enter("molino", Vector2i(5, 3))
		for id in s.start_battle("molino", 1).units[0].abilities:
			check(GameData.table("abilities").has(id), "%s: existe %s" % [path, id])

func test_abilities_add_forge_points() -> void:
	var s := GameState.create("humano")
	s.enter("molino", Vector2i(5, 3))
	var b := s.start_battle("molino", 1)
	b.units[1].cell = Vector2i(5, 2)
	b.units[1].hp = 100
	b.apply({"type": "ability", "unit": "jugador", "ability": "hoja_cargada", "target": Vector2i(5, 2)})
	equal(b.forge_points, {"arcano": 2}, "solo cuenta lo que hace el jugador")
	b.winner = 1
	s.finish_battle(b, GameData.table("areas").molino)
	equal(s.forge.arcano, 2, "también se aprende al perder")

func test_items_change_the_hero() -> void:
	var s := GameState.create("humano")
	s.flags = {"medallon": true, "afilada": true}
	var hero := s.start_battle("molino", 1).units[0]
	equal([hero.power, hero.energy_regen], [9, 3], "piedra y medallón")

func test_falling_in_the_cave_does_not_touch_the_mill() -> void:
	var s := GameState.create("humano")
	var b := s.start_battle("cueva", 1)
	b.winner = 1
	s.finish_battle(b, GameData.table("areas").cueva)
	check(not s.flags.has("derrota"), "la jefa no lo sabe")

func test_events_come_back_until_completed() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4
	var s := GameState.create("humano")
	s.area_id = "aldea"
	var visits := 0
	var longest := 0
	var gap := 0
	for i in 500:
		s.roll_events(rng)
		if s.events.has("buhonera"):
			visits += 1
			gap = 0
		else:
			gap += 1
			longest = maxi(longest, gap)
	check(visits > 150, "ignorado, vuelve: %d" % visits)
	check(longest <= 5, "nunca tarda demasiado: %d" % longest)
	s.events = ["buhonera"]
	check(s.matches({"event": "buhonera"}), "está")
	s.flags["ev_buhonera"] = true
	check(not s.matches({"event": "buhonera"}), "completado, se va en el acto")
	for i in 50:
		s.roll_events(rng)
		check(not s.events.has("buhonera"), "y no vuelve")
	s.area_id = "casa"
	s.roll_events(rng)
	equal(s.events, [] as Array[String], "solo en la aldea")
