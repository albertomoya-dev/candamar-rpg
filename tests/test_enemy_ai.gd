extends TestCase

const FOES := {"B": "bandido", "A": "arquero", "J": "jefa"}

func enemy_turn(rows: Array) -> Battle:
	var b := Battle.from_map(rows, FOES, "humano", 3)
	b.apply({"type": "end_turn", "team": 0})
	for i in 10:
		if b.current_team == 0:
			break
		b.apply(EnemyAI.next_command(b))
	return b

func test_melee_walks_and_hits() -> void:
	var b := enemy_turn(["P...B"])
	equal(b.units[1].cell, Vector2i(1, 0), "se acerca")
	check(b.units[0].hp < 40, "ataca")

func test_archer_keeps_distance() -> void:
	var b := enemy_turn(["PA......"])
	check(b.units[1].cell.x >= 4, "se aleja")
	check(b.units[0].hp < 40, "dispara")

func test_enclosed_enemy_ends_turn() -> void:
	var b := enemy_turn(["P.#.B"])
	equal(b.current_team, 0, "devuelve el turno")
	equal(b.units[0].hp, 40, "sin daño")

func test_full_battles_finish() -> void:
	var illegal := 0
	var unfinished := 0
	for race: String in ["humano", "enano", "orco"]:
		var wins := 0
		var rounds := 0
		var left := 0
		for s in 200:
			var b := Battle.create("molino", race, s)
			b.units[0].cell = [Vector2i(5, 2), Vector2i(5, 3), Vector2i(5, 4), Vector2i(5, 6)][s % 4]  # donde empieza en el juego
			while b.winner == -1 and b.round_number < 100:
				if b.apply(EnemyAI.next_command(b)).is_empty():
					illegal += 1
					break
			unfinished += int(b.winner == -1)
			wins += int(b.winner == 0)
			rounds += b.round_number
			left += b.units[0].hp
		print("  simulación %s: %d%% victorias, %.1f rondas, %.1f vida final" % [race, wins / 2.0, rounds / 200.0, left / 200.0])
	equal(illegal, 0, "órdenes ilegales")
	equal(unfinished, 0, "peleas sin terminar")

func test_ambush_is_harder_but_fair() -> void:
	var state := GameState.create("humano")
	state.enter("molino", Vector2i(5, 3))
	var wins := 0
	for s in 200:
		var b := state.start_battle("molino", s, true)
		while b.winner == -1 and b.round_number < 100:
			b.apply(EnemyAI.next_command(b))
		wins += int(b.winner == 0)
	print("  emboscada humano: %d%% victorias" % (wins / 2.0))
	check(wins > 60, "se puede ganar")
