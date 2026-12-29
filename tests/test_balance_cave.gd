extends TestCase

func test_cave_is_winnable() -> void:
	for race: String in ["humano", "enano", "orco"]:
		var state := GameState.create(race)
		state.enter("cueva", Vector2i(5, 3))
		var wins := 0
		for s in 200:
			var b := state.start_battle("cueva", s)
			while b.winner == -1 and b.round_number < 100:
				b.apply(EnemyAI.next_command(b))
			wins += int(b.winner == 0)
		print("  cueva %s: %d%% victorias" % [race, wins / 2.0])
		check(wins > 90, "se puede ganar")
