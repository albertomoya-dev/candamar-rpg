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
