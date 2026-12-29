extends TestCase

const FOES := {"B": "bandido", "A": "arquero", "J": "jefa"}

func make(rows: Array, race := "humano", battle_seed := 1) -> Battle:
	return Battle.from_map(rows, FOES, race, battle_seed)

func use(b: Battle, ability: String, target: Vector2i) -> Array[Dictionary]:
	return b.apply({"type": "ability", "unit": "jugador", "ability": ability, "target": target})

func find(events: Array[Dictionary], type: String) -> Dictionary:
	for e in events:
		if e.type == type:
			return e
	return {}

## Busca una semilla cuyo primer ataque dé el resultado pedido.
func with_result(rows: Array, result: String, ability := "tajo", target := Vector2i(1, 0)) -> Array:
	for s in 500:
		var b := make(rows, "humano", s)
		b.units[1].hp = 100
		b.units[1].max_hp = 100
		var events := use(b, ability, target)
		if find(events, "attack").get("result") == result:
			return [b, events]
	return []

func test_all_battles_load() -> void:
	for race: String in ["humano", "enano", "orco"]:
		var b := Battle.create("molino", race, 1)
		equal(b.units.size(), 4, "unidades")
		equal(b.units[0].abilities.size(), 6, "habilidades")

func test_move_goes_around_obstacles_once_per_turn() -> void:
	var b := make(["P#.B", "...."])
	equal(b.path_to(b.units[0], Vector2i(2, 0)).size(), 4, "rodea el muro")
	check(not b.apply({"type": "move", "unit": "jugador", "to": Vector2i(2, 0)}).is_empty(), "se mueve")
	equal(b.units[0].cell, Vector2i(2, 0), "posición")
	equal(b.apply({"type": "move", "unit": "jugador", "to": Vector2i(2, 1)}), [], "segundo movimiento")

func test_illegal_commands_change_nothing() -> void:
	var b := make(["P.T...B"])
	b.units[0].energy = 0
	var before := b.snapshot()
	for command: Dictionary in [
		{}, {"type": "x"}, {"type": "move"}, {"type": "ability"},
		{"type": "move", "unit": "jugador", "to": Vector2i(6, 0)},
		{"type": "move", "unit": "jugador", "to": Vector2i(-1, 0)},
		{"type": "move", "unit": "enemigo_1", "to": Vector2i(5, 0)},
		{"type": "move", "unit": "nadie", "to": Vector2i(1, 0)},
		{"type": "ability", "unit": "jugador", "ability": "tajo", "target": Vector2i(6, 0)},
		{"type": "ability", "unit": "jugador", "ability": "aliento", "target": Vector2i(0, 0)},
		{"type": "ability", "unit": "jugador", "ability": "arco", "target": Vector2i(6, 0)},
		{"type": "end_turn", "team": 1},
	]:
		equal(b.apply(command), [], "rechazada %s" % command)
		equal(b.snapshot(), before, "sin cambios %s" % command)

func test_attack_results() -> void:
	for expected: Array in [["roce", 4], ["pleno", 8], ["critico", 12]]:
		var found := with_result(["PB.."], expected[0])
		check(not found.is_empty(), "aparece %s" % expected[0])
		equal(find(found[1], "attack").damage, expected[1], "daño %s" % expected[0])
		equal(found[0].units[1].wounds.size(), 1 if expected[0] == "critico" else 0, "heridas")

func test_cover_only_from_its_side() -> void:
	var b := make(["P...T.B", "......."])
	b.units[1].cell = Vector2i(5, 0)
	check(not b.has_cover(b.units[0], b.units[1]), "mesa en pie no cubre")
	b.tables.clear()
	b.cover[Vector2i(4, 0)] = true
	check(b.has_cover(b.units[0], b.units[1]), "mesa volcada cubre")
	b.units[0].cell = Vector2i(5, 1)
	check(not b.has_cover(b.units[0], b.units[1]), "por el flanco no cubre")

func test_cover_makes_more_grazes() -> void:
	var counts := [0, 0]
	for covered in 2:
		for s in 400:
			var b := make(["P...B"], "humano", s)
			if covered == 1:
				b.cover[Vector2i(3, 0)] = true
			if find(use(b, "honda", Vector2i(4, 0)), "attack").result == "roce":
				counts[covered] += 1
	check(counts[0] > 50 and counts[0] < 110, "roces sin cobertura: %d" % counts[0])
	check(counts[1] > 165 and counts[1] < 235, "roces con cobertura: %d" % counts[1])

func test_walls_block_shots() -> void:
	equal(make(["P.#.B"]).targets(make(["P.#.B"]).units[0], "honda"), [], "a través del muro")

func test_flip_table() -> void:
	var b := make(["PT.B"])
	check(not use(b, "volcar_mesa", Vector2i(1, 0)).is_empty(), "vuelca")
	check(b.cover.has(Vector2i(1, 0)) and b.is_solid(Vector2i(1, 0)), "cubre y bloquea")
	equal(b.units[0].energy, 7, "gasta energía")

func test_push_moves_and_collides() -> void:
	var free := with_result(["PB..."], "pleno", "empujon")
	equal(free[0].units[1].cell, Vector2i(3, 0), "empuja 2")
	equal(find(free[1], "collide"), {}, "sin choque")
	var edge := with_result(["PB"], "pleno", "empujon")
	equal(edge[0].units[1].cell, Vector2i(1, 0), "no sale del mapa")
	equal(edge[0].units[1].hp, 100 - 4 - 4, "daño del golpe y del choque")
	var crowd := with_result(["PB.A"], "pleno", "empujon")
	equal(crowd[0].units[1].cell, Vector2i(2, 0), "no se solapa")
	equal(crowd[0].units[2].hp, 13 - 4, "la otra unidad también recibe")

func test_push_collision_can_win() -> void:
	var b := make(["PB"])
	b.units[1].hp = 7
	use(b, "empujon", Vector2i(1, 0))
	equal(b.winner, 0, "muere por golpe y choque")

func test_wounds() -> void:
	var b := make(["PB......"])
	var u := b.units[0]
	u.wounds["brazo"] = true
	equal(b.attack_damage(u, "tajo"), 6, "brazo")
	u.wounds["pierna"] = true
	equal(u.move_range(), 3, "pierna")
	u.base_move = 1
	equal(u.move_range(), 1, "mínimo")

func test_orc_rage() -> void:
	var b := make(["PB"], "orco")
	equal(b.attack_damage(b.units[0], "tajo"), 8, "sano")
	b.units[0].hp = 18
	equal(b.attack_damage(b.units[0], "tajo"), 10, "malherido")

func test_energy_and_cooldown() -> void:
	var b := make(["PB"])
	b.units[1].hp = 100
	use(b, "hoja_cargada", Vector2i(1, 0))
	equal(b.units[0].energy, 4, "coste")
	equal(use(b, "tajo", Vector2i(1, 0)), [], "una acción por turno")
	for i in 3:
		b.apply({"type": "end_turn", "team": 0})
		b.apply({"type": "end_turn", "team": 1})
		check(not b.can_use(b.units[0], "hoja_cargada"), "espera %d" % i)
	b.apply({"type": "end_turn", "team": 0})
	b.apply({"type": "end_turn", "team": 1})
	check(b.can_use(b.units[0], "hoja_cargada"), "disponible")
	equal(b.units[0].energy, 8, "energía con tope")

func test_heal_has_limit() -> void:
	var b := make(["P.B"])
	b.units[0].hp = 35
	use(b, "aliento", Vector2i(0, 0))
	equal(b.units[0].hp, 40, "no supera el máximo")

func test_win_stops_the_battle() -> void:
	var b := make(["PB"])
	b.units[1].hp = 1
	equal(find(use(b, "tajo", Vector2i(1, 0)), "win").get("team"), 0, "victoria")
	equal(b.apply({"type": "end_turn", "team": 0}), [], "ya no acepta órdenes")
	var lost := make(["PB"])
	lost.units[0].hp = 1
	lost.apply({"type": "end_turn", "team": 0})
	lost.apply({"type": "ability", "unit": "enemigo_1", "ability": "punal", "target": Vector2i(0, 0)})
	equal(lost.winner, 1, "derrota")

func test_same_seed_same_battle() -> void:
	var results: Array = []
	for i in 2:
		var b := Battle.create("molino", "orco", 77)
		for step in 60:
			b.apply(EnemyAI.next_command(b))
		results.append(b.snapshot())
	equal(results[0], results[1], "misma semilla")

func test_undo_move() -> void:
	var b := make(["P....B"])
	var undo := {"type": "undo_move", "unit": "jugador"}
	equal(b.apply(undo), [], "nada que deshacer")
	b.apply({"type": "move", "unit": "jugador", "to": Vector2i(3, 0)})
	check(not b.apply(undo).is_empty(), "deshace")
	equal(b.units[0].cell, Vector2i(0, 0), "vuelve al inicio")
	equal(b.apply(undo), [], "solo una vez")
	b.apply({"type": "move", "unit": "jugador", "to": Vector2i(4, 0)})
	equal(b.units[0].cell, Vector2i(4, 0), "puede moverse de nuevo")
	use(b, "tajo", Vector2i(5, 0))
	equal(b.apply(undo), [], "no después de actuar")

func test_undo_does_not_cross_turns() -> void:
	var b := make(["P....B"])
	b.apply({"type": "move", "unit": "jugador", "to": Vector2i(1, 0)})
	b.apply({"type": "end_turn", "team": 0})
	equal(b.apply({"type": "undo_move", "unit": "jugador"}), [], "turno ajeno")
	b.apply({"type": "end_turn", "team": 1})
	equal(b.apply({"type": "undo_move", "unit": "jugador"}), [], "turno siguiente")
