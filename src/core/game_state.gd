class_name GameState
extends RefCounted
## Lo que se conserva fuera del combate: personaje, lugar y sucesos.

var race: String
var hp: int
var max_hp: int
var wounds: Dictionary = {}
var flags: Dictionary = {}
var gold := 15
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

func skill(id: String) -> int:
	return int(GameData.table("units")[race].skills[id])

## Comprueba las condiciones if, unless (un suceso o varios) y gold de un dato.
func matches(condition: Dictionary) -> bool:
	for flag: String in _as_list(condition.get("if", [])):
		if not flags.has(flag):
			return false
	for flag: String in _as_list(condition.get("unless", [])):
		if flags.has(flag):
			return false
	return gold >= int(condition.get("gold", 0))

static func _as_list(value: Variant) -> Array:
	return value if value is Array else [value]

func epilogue() -> String:
	var texts: Array = GameData.table("epilogue").lines.filter(matches).map(func(l: Dictionary) -> String: return l.text)
	return "\n\n".join(texts)

## Con ambushed, el enemigo actúa primero.
func start_battle(battle_id: String, battle_seed: int, ambushed := false) -> Battle:
	var battle := Battle.create(battle_id, race, battle_seed)
	battle.units[0].cell = cell()
	battle.units[0].hp = hp
	battle.units[0].wounds = wounds.duplicate()
	if ambushed:
		battle.current_team = 1
		battle.round_number = 0
	return battle

func finish_battle(battle: Battle, win_flags: Array) -> void:
	var hero := battle.units[0]
	wounds = hero.wounds.duplicate()
	if battle.winner == 0:
		hp = hero.hp
		pos = Vector2(hero.cell) + Vector2(0.5, 0.5)
		for flag: String in win_flags:
			flags[flag] = true
		return
	flags["derrota"] = true
	hp = ceili(max_hp / 2.0)
	if wounds.is_empty():
		wounds["brazo"] = true
	enter("casa", Vector2i(2, 1))

## Primera frase cuya condición se cumple.
func line_for(npc: Dictionary) -> String:
	for line: Dictionary in npc.lines:
		if matches(line):
			return line.text
	return "..."

func objective() -> String:
	if flags.has("fin"):
		return "Prepárate para ir a la capital."
	if flags.has("sello"):
		return "Lleva el sello al heraldo."
	if flags.has("sello_falso"):
		return "Lleva la copia del sello al heraldo."
	if flags.has("derrota"):
		return "Descansa en tu cama y vuelve al molino."
	if flags.has("encargo"):
		return "Recupera el sello. Los bandidos están en el molino, al este."
	return "Averigua qué ocurre en la aldea."
