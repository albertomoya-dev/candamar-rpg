extends TestCase

func open() -> BattleView:
	var view := BattleView.new()
	tree.root.add_child(view)
	view.speed = 50.0
	await view.start(Battle.create("molino", "humano", 5), Vector2(1, 4))
	return view

func test_click_moves_and_busy_ignores_input() -> void:
	var view: BattleView = await open()
	view.click_cell(Vector2i(3, 4))
	check(view.busy, "ocupada durante la animación")
	var before := view.battle.snapshot()
	view.end_turn()
	view.choose_ability("volcar_mesa")
	view.click_cell(Vector2i(1, 1))
	equal(view.battle.snapshot(), before, "ignora la entrada")
	while view.busy:
		await tree.process_frame
	equal(view.player().cell, Vector2i(3, 4), "posición en las reglas")
	equal(view.shown["jugador"].pos, Vector2(3, 4), "posición dibujada")
	view.free()

func test_mouse_event_reaches_the_board() -> void:
	var view: BattleView = await open()
	await tree.process_frame
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = view.get_viewport().get_screen_transform() * view.cell_center(Vector2i(2, 4))
	tree.root.push_input(click)
	while view.busy:
		await tree.process_frame
	equal(view.player().cell, Vector2i(2, 4), "clic real")
	view.free()

func test_full_game_through_the_view() -> void:
	var view: BattleView = await open()
	for step in 400:
		if view.battle.winner != -1:
			break
		await view._send(EnemyAI.next_command(view.battle))
	check(view.battle.winner != -1, "termina")
	check(view.overlay.visible, "muestra el final")
	for u in view.battle.units:
		equal(view.shown[u.id].hp, u.hp, "vida mostrada de " + u.id)
	await view.start(Battle.create("molino", "orco", 6), Vector2(1, 4))
	check(view.can_act() and not view.overlay.visible, "se puede repetir")
	view.free()

func test_undo_and_reach_preview() -> void:
	var view: BattleView = await open()
	equal(view.reach_from(Vector2i(6, 3)).keys(), ["honda"], "desde lejos solo llega la honda")
	check(view.reach_from(Vector2i(9, 4)).has("tajo"), "al lado llega el tajo")
	await view.click_cell(Vector2i(3, 4))
	check(not view.undo_button.disabled, "botón activo")
	await view.undo_move()
	equal([view.player().cell, view.shown["jugador"].pos], [Vector2i(1, 4), Vector2(1, 4)], "vuelve")
	check(view.undo_button.disabled, "botón apagado")
	view.free()

func test_cooldown_is_visible() -> void:
	var view: BattleView = await open()
	check((view.bar.get_child(3) as Button).text.contains("espera 3"), "se ve antes de usarla")
	view.player().cooldowns["hoja_cargada"] = 2
	view._refresh()
	check((view.bar.get_child(3) as Button).text.contains("lista en\n2 turnos"), "cuenta atrás")
	await tree.process_frame
	check(view.bar.position.x + view.bar.size.x <= view.undo_button.position.x, "la barra no tapa otros botones")
	view.free()

func test_damage_is_shown_before_attacking() -> void:
	var view: BattleView = await open()
	check((view.bar.get_child(0) as Button).text.contains("daño 8"), "en el botón")
	view.battle.units[1].cell = Vector2i(2, 4)
	view.hover = Vector2i(2, 4)
	view._refresh()
	check(view.hint.text.contains("8 de daño (roce 4, crítico 12)"), "al apuntar: " + view.hint.text)
	view.free()
