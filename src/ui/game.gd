class_name Game
extends Node2D
## Une la pantalla de título, la exploración y el combate.

const RACES: Array[String] = ["humano", "enano", "orco"]
const RACE_INFO := {
	"humano": "Equilibrado y ágil",
	"enano": "Aguanta más, se mueve menos",
	"orco": "Pega más fuerte malherido",
}

var state: GameState
var rng := RandomNumberGenerator.new()
var explore := ExploreView.new()
var battle_view := BattleView.new()
var dialogue_view := DialogueView.new()
var title: ColorRect
var epilogue: ColorRect
var epilogue_text: Label

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("17141c"))
	add_child(explore)
	add_child(battle_view)
	add_child(dialogue_view)
	explore.dialogue_requested.connect(_on_dialogue_requested)
	explore.battle_requested.connect(_start_battle.bind(false))
	explore.area_changed.connect(func() -> void: state.roll_events(rng))
	dialogue_view.finished.connect(_on_dialogue_finished)
	battle_view.finished.connect(_on_battle_finished)
	explore.hide()
	battle_view.hide()
	_build_epilogue()
	_build_title()

func new_game(race: String) -> void:
	state = GameState.create(race)
	title.hide()
	explore.show()
	explore.open(state)
	explore.say("", "Te despiertan unas voces en la calle. Alguien ha llegado a la aldea, y no parece contento.")

func _on_dialogue_requested(id: String) -> void:
	explore.paused = true
	dialogue_view.start(Dialogue.open(id, state, randi()))

func _on_dialogue_finished() -> void:
	explore.paused = false
	if state.area_id != explore.area.id:
		state.roll_events(rng)
	match dialogue_view.dialogue.action:
		"battle": _start_battle(false)
		"ambush": _start_battle(true)
		"end":
			explore.open(state)
			_announce_path()
			_show_epilogue()
		_:
			explore.open(state)
			_announce_path()

func _start_battle(ambushed: bool) -> void:
	explore.hide()
	battle_view.show()
	var battle_id: String = GameData.table("areas")[state.area_id].battle
	battle_view.start(state.start_battle(battle_id, randi(), ambushed), state.pos - Vector2(0.5, 0.5))

func _on_battle_finished() -> void:
	var won := battle_view.battle.winner == 0
	var place: Dictionary = GameData.table("areas")[state.area_id]
	state.finish_battle(battle_view.battle, place)
	if not won:
		state.roll_events(rng)
	battle_view.hide()
	explore.show()
	explore.open(state)
	explore.say("", place.win_text if won else place.lose_text)
	_announce_path()

func _announce_path() -> void:
	var path := state.claim_path()
	if path != "":
		var info: Dictionary = GameData.table("forge")[path]
		explore.say("Camino forjado: %s" % info.name, info.text)
		explore._refresh()

func _show_epilogue() -> void:
	epilogue_text.text = state.epilogue()
	epilogue.show()

func _build_epilogue() -> void:
	epilogue = ColorRect.new()
	epilogue.color = Color("100e14", 0.96)
	Art.place(epilogue, Vector2.ZERO, Vector2(1280, 720), self)
	var heading := Art.label("Tienes la convocatoria", 40, Art.GOLD)
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(heading, Vector2(0, 90), Vector2(1280, 56), epilogue)
	epilogue_text = Art.label("", 20)
	epilogue_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	epilogue_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(epilogue_text, Vector2(240, 180), Vector2(800, 360), epilogue)
	Art.place(Art.button("Seguir en la aldea", Vector2(270, 60), epilogue.hide), Vector2(355, 580), Vector2(270, 60), epilogue)
	Art.place(Art.button("Empezar otra partida", Vector2(270, 60), _to_title), Vector2(655, 580), Vector2(270, 60), epilogue)
	epilogue.hide()

func _to_title() -> void:
	epilogue.hide()
	explore.hide()
	title.show()

func _build_title() -> void:
	title = ColorRect.new()
	title.color = Color("100e14")
	Art.place(title, Vector2.ZERO, Vector2(1280, 720), self)
	var name_label := Art.label("El Trono Vacío", 48, Color("e8c872"))
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_label, Vector2(0, 180), Vector2(1280, 64), title)
	var subtitle := Art.label("El rey ha muerto sin herederos. Cualquiera puede optar a la corona. ¿Quién eres?", 20)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(subtitle, Vector2(0, 260), Vector2(1280, 30), title)
	for i in RACES.size():
		var race := RACES[i]
		var button := Art.button("%s\n%s" % [race.capitalize(), RACE_INFO[race]], Vector2(270, 90), new_game.bind(race))
		Art.place(button, Vector2(215 + i * 290, 330), Vector2(270, 90), title)
