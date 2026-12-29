extends TestCase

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
