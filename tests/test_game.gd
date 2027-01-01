extends TestCase

func open() -> Game:
	var game: Game = load("res://scenes/game.tscn").instantiate()
	tree.root.add_child(game)
	game.explore.set_process(false)  # la prueba marca el paso
	game.battle_view.speed = 50.0
	game.dialogue_view.speed = 50.0
	game.new_game("humano")
	game.state.flags["jimena_vista"] = true  # sin el saludo del primer día, que tiene su prueba
	game.explore.speech.hide()
	game.explore.pending.clear()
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
	walk_to(game, Vector2i(38, 10))
	equal(game.state.area_id, "molino", "entra en el molino")
	walk_to(game, Vector2i(5, 3))
	check(game.dialogue_view.visible and game.explore.paused, "la jefa habla primero")

func pick(game: Game, text: String) -> void:
	var options := game.dialogue_view.dialogue.options()
	for i in options.size():
		if str(options[i].text).contains(text):
			await game.dialogue_view.choose(i)
			return
	check(false, "no existe la opción: " + text)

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
	await pick(game, "Pelear")
	check(game.battle_view.visible and not game.explore.visible, "empieza la pelea")
	equal(game.battle_view.player().cell, Vector2i(5, 3), "en la casilla donde estaba")
	await finish(game, 0)
	check(game.explore.visible and game.state.flags.has("sello"), "vuelve con el sello")
	equal(game.explore.area.foes.size(), 0, "sin bandidos")
	game.explore.speech.hide()
	walk_to(game, Vector2i(9, 4))
	check(not game.battle_view.visible, "no se repite")
	walk_to(game, Vector2i(0, 4))
	walk_to(game, Vector2i(24, 15))
	await pick(game, "Peleando")
	check(not game.epilogue.visible, "falta leer la respuesta")
	await pick(game, "Continuar")
	check(not game.epilogue.visible and game.state.flags.has("noche"), "antes del final, anochece")
	game.explore.dismiss()
	walk_to(game, Vector2i(10, 9))
	equal(game.state.area_id, "casa", "vuelve a casa")
	walk_to(game, Vector2i(4, 2))
	check(game.dialogue_view.visible, "Jimena espera")
	for text: String in ["costumbre", "decía", "Comer", "me vean", "Continuar", "Volveré"]:
		await pick(game, text)
	check(game.epilogue.visible and game.epilogue_first.text.contains("Venciste"), "final con resumen")
	check(game.epilogue_text.text.contains("te vean"), "con tu motivo")
	game.state.flags = {}
	for flag: String in ["robo", "silencio", "jimena_callas", "motivo_perdida", "derrota", "medallon", "mensajero_robado"]:
		game.state.flags[flag] = true
	game.state.path = "acecho"
	game._show_epilogue()
	await tree.process_frame
	check(game.epilogue_text.get_line_count() >= 7 and game.epilogue_first.size.y + game.epilogue_text.size.y <= 400, "el resumen largo cabe")
	var before := game.state.pos
	press(KEY_Q, 113)
	check(not game.explore.voice_box.visible and game.explore.paused, "no se juega por debajo")
	equal(game.state.pos, before, "quieto")
	press(KEY_ENTER)
	press(KEY_ENTER, 0, false)
	check(not game.epilogue.visible and not game.explore.paused, "con el teclado se sigue en la aldea")
	check(not game.state.flags.has("noche"), "amanece")
	equal(game.explore.area.npcs.size(), 0, "Jimena se ha ido")
	game.free()

func test_jimena_greets_the_first_morning() -> void:
	var game := open()
	game.state.flags.clear()
	walk_to(game, Vector2i(3, 5))
	check(game.dialogue_view.visible and game.dialogue_view.body.text.contains("Condesa"), "saluda al salir")
	await pick(game, "gritos")
	await pick(game, "Si la veo")
	check(game.dialogue_view.body.text.contains("Q"), "explica Decir")
	await pick(game, "Continuar")
	walk_to(game, Vector2i(10, 12))
	walk_to(game, Vector2i(10, 9))
	walk_to(game, Vector2i(3, 5))
	check(not game.dialogue_view.visible, "solo una vez")
	game.free()

func test_new_game_from_the_summary_is_clean() -> void:
	var game := open()
	game.dialogue_view.start(Dialogue.open("heraldo", game.state, 1))
	game._show_epilogue()
	game._to_title()
	game.name_edit.text = "Ana"
	game._check_name("Ana")
	press(KEY_ENTER)
	press(KEY_ENTER, 0, false)
	check(game.title.visible and game.race_buttons[0].has_focus(), "Enter pasa a las razas")
	press(KEY_ENTER)
	press(KEY_ENTER, 0, false)
	check(not game.title.visible and not game.dialogue_view.visible and not game.explore.paused, "empieza limpia")
	equal(game.state.hero_name, "Ana", "con su nombre")
	game.free()

func test_bed_waits_at_night() -> void:
	var game := open()
	game.state.fall_night()
	game.state.hp = 1
	game.explore.open(game.state)
	game.explore.interact(game.explore.area.interactable_at(Vector2i(1, 1)))
	equal(game.state.hp, 1, "no duerme con Jimena esperando")
	game.free()

func test_name_is_needed_to_start() -> void:
	var game := open()
	game._to_title()
	check(game.race_buttons[0].disabled, "sin nombre no se empieza")
	game._start("orco")
	equal(game.state.race, "humano", "ni forzándolo")
	game.name_edit.text = "  Ana   Sol "
	game._check_name(game.name_edit.text)
	check(not game.race_buttons[0].disabled, "con nombre sí")
	game._start("orco")
	equal([game.state.race, game.state.hero_name], ["orco", "Ana Sol"], "nombre limpio")
	game.free()

func press(key: Key, letter := 0, down := true) -> void:
	var event := InputEventKey.new()
	event.keycode = key
	event.physical_keycode = key
	event.unicode = letter
	event.pressed = down
	tree.root.push_input(event)

func test_calling_the_hen_with_the_keyboard() -> void:
	var game := open()
	walk_to(game, Vector2i(3, 5))
	press(KEY_Q, 113)
	check(game.explore.voice_box.visible, "se abre")
	equal(game.explore.voice_edit.text, "", "sin la q")
	for c in "¡Condesa, ven!":
		press(KEY_NONE, c.unicode_at(0))
	equal(game.explore.voice_edit.text, "¡Condesa, ven!", "se escribe")
	var before := game.state.pos
	game.explore._process(0.5)
	equal(game.state.pos, before, "no camina mientras escribe")
	press(KEY_ENTER)
	check(game.state.flags.has("condesa") and game.explore.speech.visible, "viene")
	check(not game.explore.voice_box.visible, "se cierra")
	game.explore.dismiss()
	press(KEY_Q, 113)
	press(KEY_ESCAPE)
	check(not game.explore.voice_box.visible, "Esc cancela")
	game.explore.open_voice()
	game.explore.speak("   ")
	check(not game.explore.speech.visible, "callar no dice nada")
	game.explore.open_voice()
	game.explore.speak("pan")
	equal(game.explore.speech_text.text, "Nadie contesta.", "sin respuesta")
	game.free()

func test_defeat_sleep_and_return() -> void:
	var game := open()
	go_to_mill(game)
	await pick(game, "Pelear")
	await finish(game, 1)
	equal([game.state.area_id, game.state.hp], ["casa", 20], "despierta en casa")
	game.explore.speech.hide()
	game.explore.interact(game.explore.area.interactable_near(game.state.pos))
	equal([game.state.hp, game.state.wounds.size()], [40, 0], "la cama está al alcance y cura")
	game.explore.speech.hide()
	go_to_mill(game)
	await pick(game, "Pelear")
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
	click.position = tree.root.get_screen_transform() * game.explore.get_global_transform() * game.explore.cell_to_screen(Vector2i(2, 4))
	tree.root.push_input(click)
	check(not game.explore.route.is_empty() and game.explore.route[-1] == Vector2i(2, 4), "clic real")
	game.free()

func test_rolling_ignores_input_and_leaving_works() -> void:
	var game := open()
	go_to_mill(game)
	game.dialogue_view.choose(0)
	check(game.dialogue_view.busy, "rueda el dado")
	var node := game.dialogue_view.dialogue.node
	game.dialogue_view.choose(0)
	equal(game.dialogue_view.dialogue.node, node, "ignora otra opción")
	while game.dialogue_view.busy:
		await tree.process_frame
	game.new_game("humano")
	game.state.flags["jimena_vista"] = true
	game.dialogue_view.hide()
	game.explore.paused = false
	game.explore.speech.hide()
	go_to_mill(game)
	await pick(game, "Irte")
	equal([game.state.cell(), game.dialogue_view.visible, game.explore.paused], [Vector2i(2, 4), false, false], "se aparta y sigue")
	game.free()

func test_ambush_from_the_window() -> void:
	var game := open()
	walk_to(game, Vector2i(3, 5))
	walk_to(game, Vector2i(41, 10))
	check(game.dialogue_view.visible, "la ventana se puede mirar")
	while not game.state.flags.has("ventana_vigilada"):
		game.state.flags.clear()
		game.dialogue_view.start(Dialogue.open("ventana", game.state, randi()))
		await pick(game, "Colarte")
		if not game.dialogue_view.visible:
			break
	await pick(game, "Saltar dentro")
	check(game.battle_view.visible, "pelea")
	while game.battle_view.busy:
		await tree.process_frame
	check(game.battle_view.battle.winner == 1 or game.battle_view.can_act(), "tras la emboscada juegas tú")
	game.free()

func test_secret_under_the_oak() -> void:
	var game := open()
	walk_to(game, Vector2i(3, 5))
	walk_to(game, Vector2i(42, 23))
	await pick(game, "Cavar")
	await pick(game, "Bajar")
	equal(game.state.area_id, "cueva", "baja a la cueva")
	walk_to(game, Vector2i(5, 3))
	check(game.battle_view.visible, "aparece el guardián sin conversación")
	await finish(game, 0)
	game.explore.pending.clear()
	game.explore.speech.hide()
	walk_to(game, Vector2i(13, 4))
	await pick(game, "Ponerte")
	check(game.state.flags.has("medallon"), "medallón")
	game.explore.speech.hide()
	game.explore.interact(game.explore.area.interactable_at(Vector2i(13, 4)))
	equal(game.dialogue_view.dialogue.options().size(), 1, "no se coge dos veces")
	await pick(game, "Continuar")
	walk_to(game, Vector2i(0, 4))
	equal(game.state.area_id, "aldea", "se puede salir")
	game.free()

func test_path_is_announced_after_battle_text() -> void:
	var game := open()
	game.state.forge.acero = 6
	go_to_mill(game)
	await pick(game, "Pelear")
	await finish(game, 0)
	check(game.explore.speech_text.text.contains("sello"), "primero el resultado")
	game.explore.dismiss()
	check(game.explore.speech_name.text.contains("Acero"), "luego el camino")
	game.free()

func test_every_answer_fits_in_the_dialogue_box() -> void:
	var game := open()
	var view := game.dialogue_view
	var data := GameData.table("dialogues")
	for id: String in data:
		view.start(Dialogue.open(id, game.state, 1))
		for name: String in data[id].nodes:
			view.dialogue.node = data[id].nodes[name]
			view._refresh()
			check(view.choices.position.y + view.choices.get_combined_minimum_size().y <= view.size.y - 8, "%s/%s cabe" % [id, name])
	game.free()

func test_the_name_survives_a_pause() -> void:
	var game := open()
	game._to_title()
	await tree.process_frame
	press(KEY_N, 78)
	press(KEY_ESCAPE)
	check(game.pause.is_open(), "un solo Esc abre la pausa")
	press(KEY_ESCAPE, 0, false)
	press(KEY_ESCAPE)
	check(not game.pause.is_open(), "y otro la cierra")
	press(KEY_O, 111)
	equal(game.name_edit.text, "No", "se puede seguir escribiendo")
	game.free()
