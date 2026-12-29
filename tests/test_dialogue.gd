extends TestCase

func state(flags: Array = [], race := "humano") -> GameState:
	var s := GameState.create(race)
	for flag: String in flags:
		s.flags[flag] = true
	return s

func pick(d: Dialogue, text: String) -> Dictionary:
	for i in d.options().size():
		if str(d.options()[i].text).contains(text):
			return d.choose(i)
	check(false, "no existe la opción: " + text)
	return {}

func test_data_is_connected() -> void:
	for id: String in GameData.table("dialogues"):
		var data: Dictionary = GameData.table("dialogues")[id]
		check(data.start[-1].keys() == ["to"], "%s: siempre hay un comienzo" % id)
		for entry: Dictionary in data.start:
			check(data.nodes.has(entry.to), "%s: %s" % [id, entry.to])
		for node_id: String in data.nodes:
			for option: Dictionary in data.nodes[node_id].get("options", []):
				var goals: Array = [option.success, option.fail] if option.has("check") else [option.to]
				for goal: String in goals:
					check(goal == "" or data.nodes.has(goal), "%s.%s -> %s" % [id, node_id, goal])
				if option.has("check"):
					check(Dialogue.SKILL_NAMES.has(option.check.skill), "habilidad de %s" % node_id)

func test_chance_matches_rolls() -> void:
	var d := Dialogue.open("jefa", state(), 1)
	var check_data := {"skill": "persuadir", "dc": 13}
	equal(d.chance(check_data), 0.55, "probabilidad mostrada")
	equal(d.chance({"skill": "persuadir", "dc": 90}), 0.05, "mínimo")
	equal(d.chance({"skill": "persuadir", "dc": -9}), 0.95, "máximo")
	var wins := 0
	for s in 2000:
		wins += int(pick(Dialogue.open("jefa", state(), s), "soldados").success)
	check(absf(wins / 2000.0 - 0.55) < 0.04, "frecuencia real: %.3f" % (wins / 2000.0))

func test_every_ending_can_happen_and_talks_always_finish() -> void:
	var seen := {}
	for s in 1500:
		var st := state([], ["humano", "enano", "orco"][s % 3])
		if s % 5 == 0:
			st.flags["derrota"] = true
		var random := RandomNumberGenerator.new()
		random.seed = s
		for id: String in ["ventana", "jefa"]:
			if st.flags.has("molino_resuelto"):
				continue
			var d := Dialogue.open(id, st, s)
			for step in 30:
				if d.finished:
					break
				d.choose(random.randi_range(0, d.options().size() - 1))
			check(d.finished, "%s termina" % id)
			if d.action in ["battle", "ambush"]:
				seen[d.action] = true
				for flag: String in ["pelea", "sello", "molino_resuelto"]:
					st.flags[flag] = true
		if not st.flags.has("molino_resuelto"):
			continue
		check(st.flags.has("sello") != st.flags.has("sello_falso"), "un solo sello")
		check(st.gold >= 0, "oro nunca negativo")
		var h := Dialogue.open("heraldo", st, s)
		for step in 10:
			if h.finished:
				break
			h.choose(random.randi_range(0, h.options().size() - 1))
		equal(h.action, "night", "anochece")
		for id: String in ["jimena", "vispera"]:
			var j := Dialogue.open(id, st, s)
			for step in 20:
				if j.finished:
					break
				j.choose(random.randi_range(0, j.options().size() - 1))
			check(j.finished, "%s termina" % id)
			if id == "vispera":
				equal(j.action, "end", "llega al final")
		equal(st.flags.keys().filter(func(f: String) -> bool: return f.begins_with("motivo_")).size(), 1, "un solo motivo")
		check(st.epilogue() != "", "hay resumen")
		seen.merge(st.flags)
	for flag: String in ["battle", "ambush", "pelea", "convencidos", "amenaza", "robo", "silencio", "trato", "pago", "engano", "desconfia", "confeso",
			"jimena_sabe", "jimena_mentira", "jimena_callas", "motivo_hambre", "motivo_vean", "motivo_salir", "motivo_perdida"]:
		check(seen.has(flag), "alcanzable: " + flag)

func test_jimena_remembers() -> void:
	var cases := [
		[["robo", "jimena_mentira"], "Fui yo", "a la cara", "ya sabes cómo acabó", "Creía que"],
		[["robo"], "Fui yo", "Gracias por", "ya sabes cómo acabó", "Creía que"],
		[["robo"], "Quédate", "buena gente", "Vuelve", "acostumbrar"],
		[["pelea"], "Claro", "mal mientes", "Vuelve", "acostumbrar"],
	]
	for data: Array in cases:
		var st := state(data[0])
		var d := Dialogue.open("vispera", st, 1)
		pick(d, data[1])
		check(d.text().contains(data[2]), "respuesta: " + d.text())
		while not d.text().contains("bolsillo"):
			d.choose(0)
		check(d.text().contains(data[3]), "despedida: " + d.text())
		d.choose(0)
		check(Dialogue.open("jimena", st, 1).text().contains(data[4]), "después")
	check(Dialogue.open("vispera", state(["trato"]), 1).text().contains("mientes"), "cada camino tiene su cena")

func test_failed_roll_cannot_be_repeated() -> void:
	var st := state()
	for s in 100:
		st.flags.clear()
		if not pick(Dialogue.open("jefa", st, s), "soldados").success:
			break
	for option: Dictionary in Dialogue.open("jefa", st, 1).options():
		check(not option.has("check"), "sin segunda tirada")

func test_cannot_pay_without_gold() -> void:
	var st := state(["derrota"])
	check(str(Dialogue.open("jefa", st, 1).options()[0].text).contains("Pagar"), "con oro")
	st.gold = 9
	check(not str(Dialogue.open("jefa", st, 1).options()[0].text).contains("Pagar"), "sin oro")

func test_ambush_gives_enemies_the_first_turn() -> void:
	var st := state()
	st.enter("molino", Vector2i(5, 3))
	equal(st.start_battle("molino", 1, true).current_team, 1, "emboscada")
	equal(st.start_battle("molino", 1).current_team, 0, "pelea normal")
