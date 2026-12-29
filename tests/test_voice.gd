extends TestCase

func test_normalize() -> void:
	equal(Voice.normalize("  ¡TOMÉ! "), "tome", "tildes, signos y mayúsculas")
	equal(Voice.normalize("La Condesa"), "condesa", "artículo")
	equal(Voice.normalize("El"), "el", "solo un artículo")
	equal(Voice.normalize("¿...?"), "", "nada")

func test_hen_comes_once_and_never_after_the_fire() -> void:
	var s := GameState.create("humano", "Nora")
	s.enter("aldea", Vector2i(3, 6))
	check(Voice.speak(s, Area.open("aldea", s), "condesados").is_empty(), "palabra entera")
	check(not Voice.speak(s, Area.open("aldea", s), "condesa, ven aquí").is_empty(), "viene")
	var hens := Area.open("aldea", s).npcs.filter(func(n: Dictionary) -> bool: return n.look == "gallina")
	equal([hens.size(), hens[0].cell], [1, Vector2i(8, 9)], "una sola, junto a Jimena")
	s.flags = {"robo": true}
	check(Voice.speak(s, Area.open("aldea", s), "Condesa").is_empty(), "tras el incendio nadie contesta")
	s.flags = {}
	s.enter("casa", Vector2i(3, 3))
	check(Voice.speak(s, Area.open("casa", s), "Condesa").is_empty(), "dentro de casa no te oye")

func test_people_answer_only_if_near() -> void:
	var s := GameState.create("humano", "Nora")
	s.enter("aldea", Vector2i(16, 8))
	check(Voice.speak(s, Area.open("aldea", s), "Tomé").speaker == "Abuelo Tomé", "cerca")
	s.enter("aldea", Vector2i(3, 6))
	check(Voice.speak(s, Area.open("aldea", s), "Tomé").is_empty(), "lejos")
	check(not Voice.speak(s, Area.open("aldea", s), "nora").is_empty(), "tu nombre")

func test_names() -> void:
	for bad: String in ["", "   ", "J1m", "{nombre}", "Jimena", "tomé", "Abcdefghijklmnop"]:
		check(GameState.name_problem(bad) != "", "no vale: '%s'" % bad)
	for good: String in ["Ana", "Íñigo", "Ana Sol", "Ñ"]:
		equal(GameState.name_problem(good), "", good)

func test_answers_are_connected() -> void:
	for answer: Dictionary in GameData.table("voices").answers:
		if answer.has("npc"):
			var found := false
			for id: String in GameData.table("areas"):
				for npc: Dictionary in GameData.table("areas")[id].get("npcs", []):
					found = found or npc.id == answer.npc
			check(found, "existe " + answer.npc)
