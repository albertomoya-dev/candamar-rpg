class_name GameState
extends RefCounted
## Lo que se conserva fuera del combate: personaje, lugar y sucesos.

var race: String
var hp: int
var max_hp: int
var wounds: Dictionary = {}
var flags: Dictionary = {}
var area_id := "casa"
var pos := Vector2(3.5, 3.5)  # en casillas; el centro de la casilla (3,3)

static func create(chosen_race: String) -> GameState:
	var s := GameState.new()
	s.race = chosen_race
	s.max_hp = int(GameData.table("units")[chosen_race].hp)
	s.hp = s.max_hp
	return s

func cell() -> Vector2i:
	return Vector2i(pos.floor())

func enter(area: String, at: Vector2i) -> void:
	area_id = area
	pos = Vector2(at) + Vector2(0.5, 0.5)

func sleep() -> void:
	hp = max_hp
	wounds.clear()

func start_battle(battle_id: String, battle_seed: int) -> Battle:
	var battle := Battle.create(battle_id, race, battle_seed)
	battle.units[0].cell = cell()
	battle.units[0].hp = hp
	battle.units[0].wounds = wounds.duplicate()
	return battle

func finish_battle(battle: Battle, win_flag: String) -> void:
	var hero := battle.units[0]
	wounds = hero.wounds.duplicate()
	if battle.winner == 0:
		hp = hero.hp
		pos = Vector2(hero.cell) + Vector2(0.5, 0.5)
		flags[win_flag] = true
		return
	flags["derrota"] = true
	hp = ceili(max_hp / 2.0)
	if wounds.is_empty():
		wounds["brazo"] = true
	enter("casa", Vector2i(2, 1))

## Primera frase cuya condición se cumple.
func line_for(npc: Dictionary) -> String:
	for line: Dictionary in npc.lines:
		if not line.has("if") or flags.has(line["if"]):
			return line.text
	return "..."

func objective() -> String:
	if flags.has("sello"):
		return "Enseña el sello al heraldo."
	if flags.has("derrota"):
		return "Descansa en tu cama y vuelve al molino."
	return "Averigua qué ocurre en la aldea."
