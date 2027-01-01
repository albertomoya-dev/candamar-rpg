class_name GameState
extends RefCounted
## Lo que se conserva fuera del combate: personaje, lugar y sucesos.

const FORGE_GOAL := 6
const PATH_BONUS := 2
const EVENTS: Array[String] = ["buhonera", "mensajero"]
const EVENT_AREA := "aldea"
const EVENT_CHANCE := 0.35
const EVENT_PITY := 0.15

const MAX_NAME := 14
const NEIGHBOURS: Array[String] = ["jimena", "tome", "remedios", "condesa", "abuelo", "heraldo", "jefa", "buhonera"]

var race: String
var hero_name: String
var hp: int
var max_hp: int
var wounds: Dictionary = {}
var flags: Dictionary = {}
var gold := 15
var forge := {"acero": 0, "acecho": 0, "arcano": 0}
var path := ""  # camino forjado; el primero es definitivo
var events: Array[String] = []  # eventos errantes presentes en esta visita
var event_misses: Dictionary = {}
var area_id := "casa"
var pos := Vector2(3.5, 3.5)  # en casillas; el centro de la casilla (3,3)

static func create(chosen_race: String, chosen_name := "Alex") -> GameState:
	var s := GameState.new()
	s.hero_name = clean_name(chosen_name)
	s.race = chosen_race
	s.max_hp = int(GameData.table("units")[chosen_race].hp)
	s.hp = s.max_hp
	return s

static func clean_name(text: String) -> String:
	return " ".join(text.strip_edges().split(" ", false))

## Por qué no vale un nombre, o "" si vale.
static func name_problem(text: String) -> String:
	var wanted := clean_name(text)
	if wanted == "":
		return "Escribe tu nombre para empezar."
	if wanted.length() > MAX_NAME:
		return "Como mucho, %d letras." % MAX_NAME
	for c in wanted:
		if c != " " and c.to_lower() == c.to_upper():
			return "Solo letras y espacios."
	for word in Voice.normalize(wanted).split(" "):
		if NEIGHBOURS.has(word):
			return "En la aldea ya hay alguien que se llama así."
	return ""

## Pone el nombre del jugador en un texto.
func fill(text: String) -> String:
	return text.replace("{nombre}", hero_name)

func cell() -> Vector2i:
	return Vector2i(pos.floor())

func enter(area: String, at: Vector2i) -> void:
	area_id = area
	pos = Vector2(at) + Vector2(0.5, 0.5)

func sleep() -> void:
	hp = max_hp
	wounds.clear()

func fall_night() -> void:
	flags["noche"] = true

func dawn() -> void:
	flags.erase("noche")

func skill(id: String) -> int:
	var bonus := PATH_BONUS if path != "" and GameData.table("forge")[path].skill == id else 0
	return int(GameData.table("units")[race].skills[id]) + bonus

func add_forge(points: Dictionary) -> void:
	for key: String in points:
		forge[key] += int(points[key])

## Si algún camino ha llegado a la meta, lo forja y lo devuelve. Solo ocurre una vez.
func claim_path() -> String:
	if path != "":
		return ""
	var best := ""
	for key: String in forge:
		if forge[key] >= FORGE_GOAL and (best == "" or forge[key] > forge[best]):
			best = key
	path = best
	return best

func abilities() -> Array[String]:
	var result: Array[String] = []
	result.assign(GameData.table("units")[race].abilities)
	if path != "":
		var change: Dictionary = GameData.table("forge")[path]
		result[result.find(change.from)] = change.to
	return result

## Sortea qué eventos errantes hay al llegar a un lugar. Cuanto más tarda uno, más probable es.
func roll_events(rng: RandomNumberGenerator) -> void:
	events.clear()
	if area_id != EVENT_AREA:
		return
	for id in EVENTS:
		if flags.has("ev_" + id):
			continue
		if rng.randf() < EVENT_CHANCE + EVENT_PITY * event_misses.get(id, 0):
			events.append(id)
			event_misses[id] = 0
		else:
			event_misses[id] = event_misses.get(id, 0) + 1

## Comprueba las condiciones if, unless (un suceso o varios) y gold de un dato.
func matches(condition: Dictionary) -> bool:
	for flag: String in _as_list(condition.get("if", [])):
		if not flags.has(flag):
			return false
	for flag: String in _as_list(condition.get("unless", [])):
		if flags.has(flag):
			return false
	if condition.has("event") and (not events.has(condition.event) or flags.has("ev_" + condition.event)):
		return false
	return gold >= int(condition.get("gold", 0))

static func _as_list(value: Variant) -> Array:
	return value if value is Array else [value]

func epilogue() -> String:
	var texts: Array = GameData.table("epilogue").lines.filter(matches).map(func(l: Dictionary) -> String: return l.text)
	if path != "":
		texts.append("Has empezado a forjar el camino %s." % ("Arcano" if path == "arcano" else "del " + GameData.table("forge")[path].name))
	return fill("\n".join(texts))

## Con ambushed, el enemigo actúa primero.
func start_battle(battle_id: String, battle_seed: int, ambushed := false) -> Battle:
	var battle := Battle.create(battle_id, race, battle_seed)
	battle.units[0].name = hero_name
	battle.units[0].cell = cell()
	battle.units[0].hp = hp
	battle.units[0].wounds = wounds.duplicate()
	battle.units[0].abilities = abilities()
	battle.units[0].power += int(flags.has("afilada"))
	battle.units[0].energy_regen += int(flags.has("medallon"))
	if ambushed:
		battle.current_team = 1
		battle.round_number = 0
	return battle

## place es el lugar de areas.json: indica qué ocurre al ganar y al perder.
func finish_battle(battle: Battle, place: Dictionary) -> void:
	add_forge(battle.forge_points)
	var hero := battle.units[0]
	wounds = hero.wounds.duplicate()
	if battle.winner == 0:
		hp = hero.hp
		pos = Vector2(hero.cell) + Vector2(0.5, 0.5)
		for flag: String in place.win_flags:
			flags[flag] = true
		return
	flags[place.lose_flag] = true
	hp = ceili(max_hp / 2.0)
	if wounds.is_empty():
		wounds["brazo"] = true
	enter("casa", Vector2i(2, 1))

## Primera frase cuya condición se cumple.
func line_for(npc: Dictionary) -> String:
	for line: Dictionary in npc.lines:
		if matches(line):
			return fill(line.text)
	return "..."

func objective() -> String:
	if flags.has("noche"):
		return "Habla con Jimena." if area_id == "casa" else "Vuelve a casa. Hay luz en la ventana."
	if flags.has("fin"):
		return "Fin de esta parte. Puedes seguir explorando la aldea."
	if flags.has("sello"):
		return "Lleva el sello al heraldo."
	if flags.has("sello_falso"):
		return "Lleva la copia del sello al heraldo."
	if flags.has("derrota"):
		return "Descansa en tu cama y vuelve al molino."
	if flags.has("encargo"):
		return "Recupera el sello. Los bandidos están en el molino, al este."
	return "Averigua qué ocurre en la aldea."

## Quién o qué lugar hay que buscar ahora, para el mapa pequeño. Vacío si da igual.
func goal() -> String:
	if flags.has("noche"):
		return "casa"
	if flags.has("fin"):
		return ""
	if flags.has("sello") or flags.has("sello_falso"):
		return "heraldo"
	if flags.has("derrota") or flags.has("encargo"):
		return "molino"
	return "heraldo"
