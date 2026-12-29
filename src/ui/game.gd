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
var name_edit: LineEdit
var name_notice: Label
var race_buttons: Array[Button] = []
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

func new_game(race: String, hero_name := "Alex") -> void:
	state = GameState.create(race, hero_name)
	title.hide()
	explore.show()
	explore.open(state)
	explore.say("", "Hace tres días que doblaron las campanas por el rey. En tu mesa hay un plato vacío de más, como en todas las casas. Es la costumbre.")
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
		"night":
			state.flags["noche"] = true
			explore.open(state)
			explore.say("", "Cuando el heraldo termina de hablar, ya es de noche. Hay luz en tu casa, y tú no la has dejado encendida.")
			_announce_path()
		"end":
			state.flags.erase("noche")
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
	epilogue_text = Art.label("", 18)
	epilogue_text.add_theme_constant_override("line_spacing", 14)
	epilogue_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	epilogue_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(epilogue_text, Vector2(190, 160), Vector2(900, 400), epilogue)
	Art.place(Art.button("Seguir en la aldea", Vector2(270, 60), epilogue.hide), Vector2(355, 580), Vector2(270, 60), epilogue)
	Art.place(Art.button("Empezar otra partida", Vector2(270, 60), _to_title), Vector2(655, 580), Vector2(270, 60), epilogue)
	epilogue.hide()

func _to_title() -> void:
	epilogue.hide()
	explore.hide()
	title.show()
	name_edit.clear()
	_check_name("")
	name_edit.grab_focus()

func _build_title() -> void:
	title = ColorRect.new()
	title.color = Color("100e14")
	Art.place(title, Vector2.ZERO, Vector2(1280, 720), self)
	var name_label := Art.label("El Trono Vacío", 48, Color("e8c872"))
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_label, Vector2(0, 130), Vector2(1280, 64), title)
	var subtitle := Art.label("El rey ha muerto sin herederos. Cualquiera puede optar a la corona. ¿Quién eres?", 20)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(subtitle, Vector2(0, 210), Vector2(1280, 30), title)
	name_edit = Art.line_edit(GameState.MAX_NAME, "Tu nombre")
	name_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_edit, Vector2(465, 290), Vector2(350, 48), title)
	name_edit.text_changed.connect(_check_name)
	name_notice = Art.label("", 16, Color("c9bfae"))
	name_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_notice, Vector2(0, 346), Vector2(1280, 24), title)
	for i in RACES.size():
		var race := RACES[i]
		var button := Art.button("%s\n%s" % [race.capitalize(), RACE_INFO[race]], Vector2(270, 90), _start.bind(race))
		Art.place(button, Vector2(215 + i * 290, 390), Vector2(270, 90), title)
		race_buttons.append(button)
	_check_name("")
	name_edit.grab_focus()

func _start(race: String) -> void:
	if GameState.name_problem(name_edit.text) == "":
		new_game(race, name_edit.text)

func _check_name(text: String) -> void:
	var problem := GameState.name_problem(text)
	name_notice.text = problem if problem != "" else "Elige quién eres."
	for button in race_buttons:
		button.disabled = problem != ""
