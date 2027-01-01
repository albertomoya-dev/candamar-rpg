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
var pause := PauseMenu.new()
var title: ColorRect
var title_page := Control.new()
var name_edit: LineEdit
var name_notice: Label
var race_buttons: Array[Button] = []
var epilogue: ColorRect
var epilogue_page := Control.new()
var epilogue_first: Label
var epilogue_text: Label
var epilogue_stay: Button

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("17141c"))
	add_child(pause)  # el primero: Esc le llega el último
	add_child(explore)
	add_child(battle_view)
	add_child(dialogue_view)
	explore.dialogue_requested.connect(_on_dialogue_requested)
	explore.battle_requested.connect(_start_battle.bind(false))
	explore.area_changed.connect(func() -> void: state.roll_events(rng))
	dialogue_view.finished.connect(_on_dialogue_finished)
	dialogue_view.resized.connect(_place_dialogue)
	battle_view.finished.connect(_on_battle_finished)
	explore.hide()
	battle_view.hide()
	_build_epilogue()
	_build_title()
	get_viewport().size_changed.connect(_fit)
	_fit()

## Las pantallas de medida fija van centradas; el fondo llena lo que sobra.
func _fit() -> void:
	var screen := get_viewport_rect().size
	var corner := ((screen - Vector2(1280, 720)) / 2.0).round()
	explore.fit()
	_place_dialogue()
	for sheet: Array in [[title, title_page], [epilogue, epilogue_page]]:
		sheet[0].size = screen
		sheet[1].position = corner

func new_game(race: String, hero_name := "Alex") -> void:
	state = GameState.create(race, hero_name)
	title.hide()
	explore.paused = false
	explore.show()
	explore.open(state)
	explore.say("", "Hace tres semanas que doblaron las campanas por el rey. En tu mesa hay un plato vacío de más, como en todas las casas. Es la costumbre.")
	explore.say("", "Te despiertan unas voces en la calle. Alguien ha llegado a la aldea, y no parece contento.")

## Abajo, salvo que ahí esté quien habla. Se decide con sitio para un cuadro alto, para que no salte a media conversación.
func _place_dialogue() -> void:
	var screen := get_viewport_rect().size
	var low := explore.land.visible and state != null and explore.cell_to_screen(state.cell()).y > screen.y - 340.0
	dialogue_view.position = Vector2(roundf((screen.x - DialogueView.WIDE) / 2.0), 12.0 if low else screen.y - 12.0 - dialogue_view.size.y)

func _on_dialogue_requested(id: String) -> void:
	explore.paused = true
	explore.hud.hide()
	_place_dialogue()
	dialogue_view.start(Dialogue.open(id, state, randi()))

func _on_dialogue_finished() -> void:
	explore.paused = false
	explore.hud.show()
	if state.area_id != explore.area.id:
		state.roll_events(rng)
	match dialogue_view.dialogue.action:
		"battle": _start_battle(false)
		"ambush": _start_battle(true)
		"night":
			state.fall_night()
			explore.open(state)
			explore.say("", "Cuando el heraldo termina de hablar, ya es de noche. Hay luz en tu casa, y tú no la has dejado encendida.")
			_announce_path()
		"end":
			state.dawn()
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
	var lines := state.epilogue().split("\n")
	epilogue_first.text = lines[0]
	epilogue_text.text = "\n".join(lines.slice(1))
	explore.paused = true
	epilogue.show()
	epilogue_stay.grab_focus()

func _close_epilogue() -> void:
	epilogue.hide()
	explore.paused = false

func _build_epilogue() -> void:
	epilogue = ColorRect.new()
	epilogue.color = Color("100e14")
	Art.place(epilogue, Vector2.ZERO, Vector2(1280, 720), self)
	epilogue.add_child(epilogue_page)
	var heading := Art.label("Tienes la convocatoria", 40, Art.GOLD)
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(heading, Vector2(0, 60), Vector2(1280, 56), epilogue_page)
	var texts := VBoxContainer.new()
	texts.add_theme_constant_override("separation", 20)
	Art.place(texts, Vector2(190, 136), Vector2(900, 420), epilogue_page)
	epilogue_first = Art.label("", 20)
	epilogue_text = Art.label("", 18, Color("c9bfae"))
	epilogue_text.add_theme_constant_override("line_spacing", 12)
	for part: Label in [epilogue_first, epilogue_text]:
		part.autowrap_mode = TextServer.AUTOWRAP_WORD
		part.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		texts.add_child(part)
	epilogue_stay = Art.button("Seguir en la aldea", Vector2(270, 60), _close_epilogue, true)
	Art.place(epilogue_stay, Vector2(355, 580), Vector2(270, 60), epilogue_page)
	Art.place(Art.button("Empezar otra partida", Vector2(270, 60), _to_title, true), Vector2(655, 580), Vector2(270, 60), epilogue_page)
	var end := Art.label("Fin del prólogo", 16, Color("c9bfae"))
	end.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(end, Vector2(0, 660), Vector2(1280, 24), epilogue_page)
	epilogue.hide()

func _to_title() -> void:
	epilogue.hide()
	dialogue_view.hide()
	explore.hide()
	explore.hud.show()
	title.show()
	name_edit.clear()
	_check_name("")
	name_edit.grab_focus()

func _build_title() -> void:
	title = ColorRect.new()
	title.color = Color("100e14")
	Art.place(title, Vector2.ZERO, Vector2(1280, 720), self)
	title.add_child(title_page)
	var name_label := Art.label("El Trono Vacío", 48, Color("e8c872"))
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_label, Vector2(0, 130), Vector2(1280, 64), title_page)
	var subtitle := Art.label("El rey ha muerto sin herederos. Cualquiera puede optar a la corona. ¿Quién eres?", 20)
	subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(subtitle, Vector2(0, 210), Vector2(1280, 30), title_page)
	name_edit = Art.line_edit(GameState.MAX_NAME, "Tu nombre")
	name_edit.alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_edit, Vector2(465, 290), Vector2(350, 48), title_page)
	name_edit.text_changed.connect(_check_name)
	name_edit.gui_input.connect(func(event: InputEvent) -> void:  # si no, el primer Esc solo deja de escribir
		if event.is_action_pressed("ui_cancel"):
			name_edit.accept_event()
			pause.open())
	name_edit.text_submitted.connect(func(text: String) -> void:
		if GameState.name_problem(text) == "":
			race_buttons[0].grab_focus())
	name_notice = Art.label("", 16, Color("c9bfae"))
	name_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	Art.place(name_notice, Vector2(0, 346), Vector2(1280, 24), title_page)
	for i in RACES.size():
		var race := RACES[i]
		var button := Art.button("%s\n%s" % [race.capitalize(), RACE_INFO[race]], Vector2(270, 90), _start.bind(race), true)
		Art.place(button, Vector2(215 + i * 290, 390), Vector2(270, 90), title_page)
		race_buttons.append(button)
	Art.place(Art.button("Salir del juego", Vector2(270, 48), func() -> void: get_tree().quit(), true), Vector2(505, 540), Vector2(270, 48), title_page)
	_check_name("")
	name_edit.grab_focus()

func _start(race: String) -> void:
	if GameState.name_problem(name_edit.text) == "":
		new_game(race, name_edit.text)

func _check_name(text: String) -> void:
	var problem := GameState.name_problem(text)
	name_notice.text = problem if problem != "" else "Ahora elige tu raza para empezar."
	for button in race_buttons:
		button.disabled = problem != ""
