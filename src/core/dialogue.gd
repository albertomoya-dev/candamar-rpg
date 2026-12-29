class_name Dialogue
extends RefCounted
## Recorre una conversación de data/dialogues.json, tira los dados y aplica
## las consecuencias a GameState. Al terminar, action indica qué debe pasar.

const SKILL_NAMES := {"persuadir": "Persuadir", "intimidar": "Intimidar", "enganar": "Engañar", "sigilo": "Sigilo"}

var state: GameState
var nodes: Dictionary
var node: Dictionary = {}
var finished := false
var action := ""
var rng := RandomNumberGenerator.new()

static func open(id: String, game_state: GameState, dialogue_seed: int) -> Dialogue:
	var d := Dialogue.new()
	var data: Dictionary = GameData.table("dialogues")[id]
	d.state = game_state
	d.nodes = data.nodes
	d.rng.seed = dialogue_seed
	for entry: Dictionary in data.start:
		if game_state.matches(entry):
			d._go(entry.to)
			break
	return d

func options() -> Array:
	var result: Array = node.get("options", []).filter(state.matches)
	return result if not result.is_empty() else [{"text": "Continuar", "to": ""}]

## Probabilidad de éxito, de 0 a 1. Un 1 siempre falla y un 20 siempre acierta.
func chance(check: Dictionary) -> float:
	return clampf((21 + state.skill(check.skill) - int(check.dc)) / 20.0, 0.05, 0.95)

## Un nodo puede tener variants: gana la primera cuya condición se cumple.
func text() -> String:
	for variant: Dictionary in node.get("variants", []):
		if state.matches(variant):
			return state.fill(variant.text)
	return state.fill(node.text)

func label(option: Dictionary) -> String:
	if not option.has("check"):
		return option.text
	return "[%s, %d %%] %s" % [SKILL_NAMES[option.check.skill], roundi(chance(option.check) * 100), option.text]

## Devuelve la tirada {die, bonus, total, dc, success}, o {} si no la había.
func choose(index: int) -> Dictionary:
	var available := options()
	if finished or index < 0 or index >= available.size():
		return {}
	var option: Dictionary = available[index]
	if not option.has("check"):
		_apply(option)
		_go(option.to)
		return {}
	state.add_forge(option.get("forge", {}))
	var die := rng.randi_range(1, 20)
	var bonus := state.skill(option.check.skill)
	var dc := int(option.check.dc)
	var success := die == 20 or (die != 1 and die + bonus >= dc)
	_go(option.success if success else option.fail)
	return {"skill": SKILL_NAMES[option.check.skill], "die": die, "bonus": bonus, "total": die + bonus, "dc": dc, "success": success}

func _go(id: String) -> void:
	if id == "":
		finished = true
		return
	node = nodes[id]
	_apply(node)

func _apply(effects: Dictionary) -> void:
	for flag: String in effects.get("set", []):
		state.flags[flag] = true
	state.add_forge(effects.get("forge", {}))
	state.gold += int(effects.get("gain", 0))
	if effects.has("wound"):
		state.wounds[effects.wound] = true
	if effects.has("enter"):
		state.enter(effects.enter[0], Vector2i(int(effects.enter[1]), int(effects.enter[2])))
	if effects.has("action"):
		action = effects.action
