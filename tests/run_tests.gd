extends SceneTree
## godot --headless --path . -s tests/run_tests.gd [-- filtro de nombre de archivo]

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var filter: String = args[0] if not args.is_empty() else ""
	var passed := 0
	var failed := 0
	for file in DirAccess.get_files_at("res://tests"):
		if not (file.begins_with("test_") and file.ends_with(".gd")) or file == "test_case.gd" or (filter != "" and not file.contains(filter)):
			continue
		var script: GDScript = load("res://tests/" + file)
		for method in script.get_script_method_list():
			if not str(method.name).begins_with("test_"):
				continue
			var case: TestCase = script.new()
			case.tree = self
			await case.call(method.name)
			if case.checks == 0:
				case.failures.append("no comprobó nada")
			if case.failures.is_empty():
				passed += 1
			else:
				failed += 1
				print("FALLA %s.%s\n   %s" % [file, method.name, "\n   ".join(case.failures)])
	print("%d correctas, %d fallidas" % [passed, failed])
	quit(1 if failed > 0 or passed == 0 else 0)
