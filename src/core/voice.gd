class_name Voice
extends RefCounted
## La acción Decir: el jugador escribe lo que quiera y a veces alguien contesta.
## Las respuestas están en data/voices.json.

const HEARING := 4.0  # casillas a las que te oye un personaje
const ARTICLES: Array[String] = ["el", "la", "los", "las"]
const ACCENTS := {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u",
	"à": "a", "è": "e", "ì": "i", "ò": "o", "ù": "u", "ä": "a", "ë": "e", "ï": "i", "ö": "o", "â": "a", "ê": "e", "î": "i", "ô": "o", "û": "u"}

## Minúsculas, sin tildes ni signos, y sin artículos si queda algo más.
static func normalize(text: String) -> String:
	var clean := ""
	for c in text.to_lower():
		var plain: String = ACCENTS.get(c, c)
		clean += plain if plain.to_upper() != plain or plain.is_valid_int() else " "
	var words := Array(clean.split(" ", false))
	var rest := words.filter(func(w: String) -> bool: return not ARTICLES.has(w))
	return " ".join(words if rest.is_empty() else rest)

## Aplica la respuesta que corresponda y la devuelve. Vacía si nadie contesta.
static func speak(state: GameState, area: Area, text: String) -> Dictionary:
	var phrase := " %s " % normalize(text)
	for answer: Dictionary in GameData.table("voices").answers:
		if answer.get("area", area.id) != area.id or not state.matches(answer) or not _heard(state, area, answer):
			continue
		for word: String in answer.words:
			var wanted := normalize(state.fill(word))
			if wanted != "" and phrase.contains(" %s " % wanted):
				for flag: String in answer.get("set", []):
					state.flags[flag] = true
				return answer
	return {}

static func _heard(state: GameState, area: Area, answer: Dictionary) -> bool:
	if not answer.has("npc"):
		return true
	for npc in area.npcs:
		if npc.get("id", "") == answer.npc:
			return state.pos.distance_to(Vector2(npc.cell) + Vector2(0.5, 0.5)) <= HEARING
	return false
