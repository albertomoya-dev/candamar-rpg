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
	check((view.bar.get_child(3) as Button).text.contains("lista en 2 turnos"), "cuenta atrás")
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

func wait_for(view: BattleView) -> void:
	while view.busy:
		await tree.process_frame

func test_every_unit_and_ability_has_its_drawings() -> void:
	var units := GameData.table("units")
	for kind: String in units:
		check(FileAccess.file_exists(Actor.FOLDER + kind + ".json"), "hoja de " + kind)
		for gesture: String in ["quieto", "parpadeo", "andar", "herido", "esquivar", "caer", "muerto"]:
			check(Actor.has_gesture(kind, gesture), "%s: %s" % [kind, gesture])
		for id: String in units[kind].abilities:
			check(Actor.has_gesture(kind, GameData.ability(id).gesture), "%s sabe hacer %s" % [kind, id])
	var abilities := GameData.table("abilities")
	for id: String in abilities:
		check(abilities[id].has("effect"), "efecto de " + id)
		if abilities[id].has("desc"):
			check(ResourceLoader.exists("res://assets/img/interfaz/icono_%s.png" % id), "icono de " + id)
			for race: String in ["humano", "enano", "orco"]:
				check(Actor.has_gesture(race, abilities[id].gesture), "%s sabe hacer %s" % [race, id])
	for id: String in GameData.table("battles"):
		check(GameData.table("scenery").has(id), "decorado de " + id)

func test_cells_match_the_mouse_everywhere() -> void:
	var view: BattleView = await open()
	for id: String in ["molino", "cueva"]:
		await view.start(Battle.create(id, "humano", 5), Vector2(1, 4))
		for y in view.battle.size.y:
			for x in view.battle.size.x:
				var c := Vector2i(x, y)
				equal(view.stage.cell_at(view.cell_center(c)), c, "centro")
				equal(view.stage.cell_at(view.cell_center(c) - Vector2(31, 23)), c, "esquina de arriba")
				equal(view.stage.cell_at(view.cell_center(c) + Vector2(31, 23)), c, "esquina de abajo")
	var before := view.battle.snapshot()
	for outside: Vector2i in [Vector2i(-1, 4), Vector2i(14, 4), Vector2i(3, 9), Vector2i(3, -1), Vector2i(0, 0)]:
		await view.click_cell(outside)
	equal(view.battle.snapshot(), before, "fuera del mapa no pasa nada")
	view.free()

## Cada habilidad del jugador, con todos sus finales, deja la vista igual que las reglas.
func test_every_ability_plays_to_the_end() -> void:
	var view := BattleView.new()
	tree.root.add_child(view)
	view.speed = 50.0
	for id: String in GameData.table("abilities"):
		var a := GameData.ability(id)
		if not a.has("desc") or a.kind == "flip":
			continue
		for dice in 6:
			await view.start(Battle.create("molino", ["humano", "enano", "orco"][dice % 3], dice), Vector2(1, 4))
			var me := view.player()
			me.abilities[0] = id
			me.hp = 20
			view.shown[me.id].hp = 20
			var foe := view.battle.units[1]
			foe.cell = me.cell + Vector2i(maxi(1, int(a.min_range)), 0)
			view._place(foe.id, Vector2(foe.cell))
			if a.kind == "heal":
				await view.choose_ability(id)
			else:
				view.choose_ability(id)
				equal(view.selected, id, "elegida")
				await view.click_cell(foe.cell)
			check(me.energy < me.max_energy or int(a.energy) == 0, "se ha usado " + id)
			for u in view.battle.units:
				equal(view.shown[u.id].hp, u.hp, "%s: vida de %s" % [id, u.id])
				equal(view.shown[u.id].pos, Vector2(u.cell), "%s: sitio de %s" % [id, u.id])
				check((view.shown[u.id].actor as Actor).position.is_equal_approx(view.stage.foot(Vector2(u.cell))), "%s: dibujo de %s" % [id, u.id])
				equal(view.shown[u.id].alive, u.is_alive(), "%s: %s en pie" % [id, u.id])
	view.free()

func test_flipping_a_table_changes_its_drawing() -> void:
	var view: BattleView = await open()
	var table: Vector2i = view.battle.tables.keys()[0]
	view.player().cell = table + Vector2i.LEFT
	view._place("jugador", Vector2(view.player().cell))
	view.choose_ability("volcar_mesa")
	await view.click_cell(table)
	check(view.battle.cover.has(table), "cubre en las reglas")
	equal(((view.stage._tables[table] as Node2D).get_child(0) as Sprite2D).texture.resource_path.get_file(), "mesa_volcada.png", "volcada en el dibujo")
	view.free()

func test_ambush_lets_the_enemy_go_first() -> void:
	var view := BattleView.new()
	tree.root.add_child(view)
	view.speed = 50.0
	for kind in 4:
		var battle := Battle.create("molino", "humano", kind)
		battle.current_team = 1
		await view.start(battle, Vector2(1, 4))
		check(view.can_act() or battle.winner != -1, "al acabar te toca")
		equal(view.shown["jugador"].hp, view.player().hp, "vida")
	view.free()

func test_a_new_battle_leaves_nothing_behind() -> void:
	var view: BattleView = await open()
	view.stage.fx.blood(Vector2(200, 200), Vector2.RIGHT, 30, "sangre")
	view.stage.fx.pool(Vector2(200, 200), "sangre")
	await view.start(Battle.create("cueva", "enano", 3), Vector2(1, 4))
	await tree.process_frame
	equal(view.stage.actors.size(), view.battle.units.size(), "personajes")
	equal(view.shown.size(), view.battle.units.size(), "fichas")
	equal(view.stage._world.get_children().filter(func(n: Node) -> bool: return n is Actor).size(), view.battle.units.size(), "dibujos")
	check(view.stage._tables.is_empty(), "la cueva no tiene mesas")
	view.free()
