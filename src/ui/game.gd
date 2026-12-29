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
var explore := ExploreView.new()
var battle_view := BattleView.new()
var title: ColorRect

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color("17141c"))
	add_child(explore)
	add_child(battle_view)
	explore.battle_triggered.connect(_on_battle_triggered)
	battle_view.finished.connect(_on_battle_finished)
	explore.hide()
	battle_view.hide()
	_build_title()

func new_game(race: String) -> void:
	state = GameState.create(race)
	title.hide()
	explore.show()
	explore.open(state)
	explore.say("", "Te despiertan unas voces en la calle. Alguien ha llegado a la aldea, y no parece contento.")

func _on_battle_triggered() -> void:
	var from := state.pos - Vector2(0.5, 0.5)
	explore.hide()
	battle_view.show()
	battle_view.start(state.start_battle(explore.area.data.battle, randi()), from)

func _on_battle_finished() -> void:
	var won := battle_view.battle.winner == 0
	state.finish_battle(battle_view.battle, explore.area.data.battle_flag)
	battle_view.hide()
	explore.show()
	explore.open(state)
	if won:
		explore.say("", "Entre las cosas de la jefa encuentras el sello del heraldo.")
	else:
		explore.say("", "Despiertas en tu cama, dolorido. Alguien te encontró tirado a la puerta del molino.")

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
