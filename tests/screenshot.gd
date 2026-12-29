extends SceneTree
## Herramienta: godot --path . -s tests/screenshot.gd -- <carpeta de salida>

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var view: BattleView = load("res://scenes/battle.tscn").instantiate()
	root.add_child(view)
	await _shot(out + "/menu.png")
	view.start("orco", 9)
	view.hover = Vector2i(4, 3)
	await _shot(out + "/inicio.png")
	view.speed = 8.0
	for i in 14:
		if view.battle.winner == -1:
			await view._send(EnemyAI.next_command(view.battle))
	await _shot(out + "/pelea.png")
	quit()

func _shot(path: String) -> void:
	for i in 4:
		await process_frame
	root.get_texture().get_image().save_png(path)
