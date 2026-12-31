extends SceneTree
## Para probar solo la pelea: probar_pelea.bat. Se elige lugar y raza; al acabar vuelve aquí.

var view := BattleView.new()
var menu := Control.new()

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	root.title = "Prueba de la pelea"
	root.add_child(view)
	view.hide()
	view.finished.connect(func() -> void:
		view.hide()
		menu.show())
	root.add_child(menu)
	Art.place(Art.label("Elige dónde y con quién peleas", 30, Art.GOLD, true), Vector2(420, 130), Vector2(600, 44), menu)
	var places := {"molino": "El molino", "cueva": "La cueva del roble"}
	var races: Array[String] = ["humano", "enano", "orco"]
	for i in places.size():
		var place: String = places.keys()[i]
		Art.place(Art.label(places[place], 22, Color("e9e2d6"), true), Vector2(300 + i * 370, 220), Vector2(310, 32), menu)
		for j in races.size():
			var button := Art.button(races[j].capitalize(), Vector2(310, 56), _fight.bind(place, races[j]))
			Art.place(button, Vector2(300 + i * 370, 266 + j * 68), Vector2(310, 56), menu)
	Art.place(Art.label("Esc cancela una habilidad. Para salir, cierra la ventana.", 16), Vector2(440, 500), Vector2(500, 28), menu)

func _fight(place: String, race: String) -> void:
	menu.hide()
	view.show()
	var battle := Battle.create(place, race, randi())
	view.start(battle, Vector2(battle.units[0].cell))
