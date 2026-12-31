extends SceneTree
## godot --headless --path . -s tests/run_tests.gd [-- filtro de nombre de archivo]

## Guarda los errores de Godot: una prueba que los provoca no está bien aunque cumpla lo demás.
class ErrorCatcher extends Logger:
	var found: Array[String] = []
	var lock := Mutex.new()

	func _log_error(_function: String, file: String, line: int, code: String, rationale: String, _notify: bool, type: int, _traces: Array[ScriptBacktrace]) -> void:
		if type == ERROR_TYPE_WARNING:
			return
		lock.lock()
		found.append("%s (%s:%d)" % [rationale if rationale != "" else code, file, line])
		lock.unlock()

	func take() -> Array[String]:
		lock.lock()
		var result: Array[String] = found.duplicate()
		found.clear()
		lock.unlock()
		return result

var catcher := ErrorCatcher.new()

func _initialize() -> void:
	OS.add_logger(catcher)
	_run.call_deferred()

func _run() -> void:
	root.size = Vector2i(1280, 720)  # sin pantalla, la ventana nace diminuta y cuadrada
	var args := OS.get_cmdline_user_args()
	var filter: String = args[0] if not args.is_empty() else ""
	var passed := 0
	var failed := 0
	for file in DirAccess.get_files_at("res://tests"):
		if not (file.begins_with("test_") and file.ends_with(".gd")) or file == "test_case.gd" or (filter != "" and not file.contains(filter)):
			continue
		var script: GDScript = load("res://tests/" + file)
		if script == null or not script.can_instantiate():
			failed += 1
			print("FALLA %s: no compila\n   %s" % [file, "\n   ".join(catcher.take())])
			continue
		for method in script.get_script_method_list():
			if not str(method.name).begins_with("test_"):
				continue
			var case: TestCase = script.new()
			case.tree = self
			await case.call(method.name)
			if case.checks == 0:
				case.failures.append("no comprobó nada")
			await process_frame  # los errores que llegan tarde son de esta prueba
			for error in catcher.take():
				if not case.failures.has(error):
					case.failures.append(error)
			if case.failures.is_empty():
				passed += 1
			else:
				failed += 1
				print("FALLA %s.%s\n   %s" % [file, method.name, "\n   ".join(case.failures)])
	await process_frame
	var late := catcher.take()
	if not late.is_empty():
		failed += 1
		print("FALLA al terminar\n   " + "\n   ".join(late))
	print("%d correctas, %d fallidas" % [passed, failed])
	OS.remove_logger(catcher)
	quit(1 if failed > 0 or passed == 0 else 0)
