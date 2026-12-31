class_name BattleView
extends Node2D
## Enseña un Battle, traduce la entrada a órdenes y anima los eventos.
## No contiene reglas de combate. BattleHud pone la interfaz y BattleMarks, las marcas del suelo.

signal finished

const RESULT_TEXT := {"roce": "roce", "pleno": "golpe pleno", "critico": "¡CRÍTICO!"}
const STEP := 0.17  # segundos por casilla al andar
const RUSH := 3.0  # cuánto acelera Espacio el turno enemigo
const SETTLE_MS := 300  # al recuperar el control, Espacio no cuenta durante este tiempo

var battle: Battle
var busy := false
var speed := 1.0:
	set(value):
		speed = value
		stage.speed = pace()
var rush := false
var selected := ""
var hover := Vector2i(-1, -1)
var hover_ability := ""
var threat: Dictionary = {}  # casillas que puede atacar el enemigo señalado
var acting := ""  # a quién le toca, para señalarlo
var striking := ""  # quién está golpeando
var shown: Dictionary = {}  # lo que se ve de cada unidad: id -> {pos, hp, alive, wounds, actor}

var stage := Stage.new()
var hud := BattleHud.new(self)
var marks := BattleMarks.new(self)
var _way := Vector2.ZERO  # hacia dónde iba el último golpe
var _ready_at := 0
var asked_until := 0  # hasta cuándo vale la segunda pulsación para terminar el turno

func _ready() -> void:
	stage.paint_ground = marks.ground
	stage.paint_over = marks.over
	add_child(stage)
	add_child(hud)
	get_viewport().size_changed.connect(func() -> void:
		fit()
		look_again())

func _notification(what: int) -> void:
	if what == NOTIFICATION_UNPAUSED:  # el ratón ha podido moverse con el juego parado
		look_again.call_deferred()

## Reparte la pantalla: el mundo la llena entera y la sala queda entre las fichas y la barra.
func fit() -> void:
	if battle == null:
		return
	var screen := get_viewport_rect().size
	stage.fit(screen, (BattleHud.CARD.y + 10.0 + screen.y - 168.0) / 2.0)
	hud.arrange(screen)

## from es la posición exacta desde la que llega el jugador, en casillas.
## No se puede empezar otra pelea mientras se anima una.
func start(new_battle: Battle, from: Vector2) -> void:
	if busy:
		push_error("ya hay una pelea animándose")
		return
	battle = new_battle
	busy = true
	selected = ""
	striking = ""
	hover_ability = ""
	shown.clear()
	stage.open(battle.id, battle.size, battle.walls.keys(), battle.tables.keys())
	fit()
	for u in battle.units:
		shown[u.id] = {"pos": Vector2(u.cell), "hp": u.hp, "alive": true, "wounds": u.wounds.duplicate(), "actor": stage.add_actor(u.kind, Vector2(u.cell))}
	_hover(Vector2i(-1, -1))
	for u in battle.units:
		_settle(u.id)
	acting = player().id
	hud.open(GameData.table("battles")[battle.id].intro)
	_place(player().id, from)
	hud.refresh()
	await _slide(player().id, Vector2(player().cell), STEP)
	_settle(player().id)
	if battle.current_team == 1:
		hud.record("¡Te han sorprendido! El enemigo actúa primero.", "e06070")
		hud.announce("¡Emboscada!")
		await _enemy_turn()
	else:
		hud.announce("Tu turno")
	_hand_over()

func player() -> Unit:
	return battle.units[0]

func actor(id: String) -> Actor:
	return shown[id].actor

func can_act() -> bool:
	return battle != null and not busy and battle.winner == -1 and battle.current_team == 0

## Velocidad de las animaciones en este momento.
func pace() -> float:
	return speed * (RUSH if rush else 1.0)

func _nearest_foe(u: Unit) -> Unit:
	var best: Unit = null
	for other in battle.units:
		if other.team != u.team and other.is_alive() and (best == null or Battle.distance(u.cell, other.cell) < Battle.distance(u.cell, best.cell)):
			best = other
	return best if best != null else u

func _process(_delta: float) -> void:
	var fast := busy and battle != null and battle.current_team == 1 and Input.is_key_pressed(KEY_SPACE)
	if fast != rush:
		rush = fast
		stage.speed = pace()
	if battle != null:  # al héroe, a quien le toca y al señalado se les ve siempre
		stage.watched.clear()
		for u in battle.units:
			if u.team == 0 or u.id == acting or u.cell == hover:
				stage.watched.append(actor(u.id))

# --- Entrada ---

func cell_center(c: Vector2i) -> Vector2:
	return stage.cell_center(c)

func _unhandled_input(event: InputEvent) -> void:
	if not visible or battle == null:
		return
	if hud.overlay.visible:
		if event is InputEventKey and event.pressed and not event.echo and event.keycode in [KEY_SPACE, KEY_ENTER, KEY_E] and not hud.continue_button.disabled:
			get_viewport().set_input_as_handled()
			finished.emit()
		return
	if event is InputEventMouse:
		var ui := (make_input_local(event) as InputEventMouse).position
		_point(aim(ui))
		if event is InputEventMouseButton and event.pressed:
			if event.button_index == MOUSE_BUTTON_LEFT:
				click_at(ui)
			elif event.button_index == MOUSE_BUTTON_RIGHT:
				if selected != "":
					_select("")
				else:
					undo_move()
			elif event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
				if Stage.step_reach(-1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1):
					fit()
					_point(aim(ui))  # con el ratón quieto, debajo hay ahora otra casilla
	elif event is InputEventKey and event.pressed and not event.echo:
		var number: int = event.keycode - KEY_1
		if number >= 0 and number < player().abilities.size():
			choose_ability(player().abilities[number])
		elif event.keycode == KEY_SPACE:
			press_space()
		elif event.keycode == KEY_Z:
			undo_move()
		elif event.keycode == KEY_ESCAPE and selected != "":  # sin nada elegido, Esc abre la pausa
			_select("")
			get_viewport().set_input_as_handled()

## Espacio también acelera al enemigo: los toques de su turno y los que llegan justo después
## no cuentan, y alargan la espera.
func press_space() -> void:
	var now := Time.get_ticks_msec()
	if battle.current_team == 1 or (can_act() and now < _ready_at):
		_ready_at = now + 2 * SETTLE_MS
	elif now >= _ready_at:
		ask_end_turn()

## Un clic en la ficha de un enemigo apunta; solo pega si ya había una habilidad elegida.
func click_at(ui: Vector2) -> void:
	var cell := aim(ui)
	if hud.unit_card_at(ui) != null and selected == "" and can_act() and battle.targets(player(), "tajo").has(cell):
		_hover(cell)
		_select("tajo")
	else:
		await click_cell(cell)

## Casilla a la que apunta el ratón. La ficha de un enemigo vale como su casilla, y su cuerpo también,
## salvo que tape una a la que puedes ir: atacar no se deshace y moverse sí.
func aim(ui: Vector2) -> Vector2i:
	var carded := hud.unit_card_at(ui)
	if carded != null:
		return carded.cell
	var cell := stage.cell_at(ui)
	var body: Unit = null
	for u in battle.units:
		if u.team == 1 and shown[u.id].alive:
			if u.cell == cell:
				return cell
			if stage.touches(actor(u.id), ui) and (body == null or u.cell.y > body.cell.y):
				body = u
	if body != null and not is_move_option(cell):
		return body.cell
	return cell

## Vuelve a mirar qué hay bajo el ratón cuando el mundo se ha movido sin él.
func look_again() -> void:
	if battle != null and is_visible_in_tree() and not hud.overlay.visible:
		_point(aim(get_local_mouse_position()))

func _point(cell: Vector2i) -> void:
	if cell != hover:
		_hover(cell)
		hud.hush()  # un aviso viejo no debe tapar lo que se señala ahora
		hud.refresh_hint()

func _hover(cell: Vector2i) -> void:
	hover = cell
	var foe := pointed_foe()
	threat = battle.threat(foe) if foe != null else {}

## El enemigo bajo el ratón, según lo que se ve en pantalla.
func pointed_foe() -> Unit:
	for u in battle.units:
		if u.team == 1 and shown[u.id].alive and u.cell == hover:
			return u
	return null

func point_at_ability(id: String) -> void:
	hover_ability = id
	if id != "":
		_hover(Vector2i(-1, -1))
	hud.refresh_hint()

## El ratón pasa a un botón: ya no señala a nadie en el campo.
func look_away() -> void:
	_hover(Vector2i(-1, -1))
	hud.refresh_hint()

func _aimed_ability() -> String:
	return selected if selected != "" else "tajo"

func click_cell(cell: Vector2i) -> void:
	if not can_act():
		return
	var id := _aimed_ability()
	var foe := battle.unit_at(cell)
	if battle.targets(player(), id).has(cell):
		await _send({"type": "ability", "unit": player().id, "ability": id, "target": cell})
	elif foe != null and foe.team == 1:
		hud.say(why_not(id, foe))
	elif selected != "":
		_select("")
	elif is_move_option(cell):
		await _send({"type": "move", "unit": player().id, "to": cell})
	elif cell != player().cell and not battle.is_solid(cell):
		hud.say("Ya te has movido este turno." if player().moved else "No llegas hasta ahí.")

func choose_ability(id: String) -> void:
	if not can_act():
		return
	var why := blocked(id)
	if why != "":
		hud.say("%s: %s." % [GameData.ability(id).name, why])
	elif selected != id:
		hud.hush()
		_select(id)
	elif GameData.ability(id).kind == "heal":  # la segunda pulsación confirma
		await _send({"type": "ability", "unit": player().id, "ability": id, "target": player().cell})
	else:
		_select("")

## Por qué no se puede usar una habilidad; vacío si se puede.
func blocked(id: String) -> String:
	var u := player()
	var a := GameData.ability(id)
	if u.acted:
		return "ya has actuado este turno"
	if u.cooldowns.get(id, 0) > 0:
		return "aún descansa"
	if u.energy < int(a.energy):
		return "falta energía"
	if a.kind == "heal" and u.hp >= u.max_hp:
		return "vida completa"
	if a.kind == "flip" and battle.tables.is_empty():
		return "no hay mesas"
	return ""

## Por qué no serviría de nada desde donde está; vacío si serviría.
func pointless(id: String) -> String:
	var why := blocked(id)
	if why == "" and battle.targets(player(), id).is_empty():
		return "sin mesa al lado" if GameData.ability(id).kind == "flip" else "nadie al alcance"
	return why

## Por qué una habilidad no alcanza a ese enemigo.
func why_not(id: String, foe: Unit) -> String:
	var a := GameData.ability(id)
	var why := blocked(id)
	if why == "":
		var distance := Battle.distance(player().cell, foe.cell)
		why = "no se usa contra enemigos" if a.kind != "attack" else "está demasiado lejos" if distance > int(a.range) \
			else "está demasiado cerca" if distance < int(a.min_range) else "hay un muro en medio"
	return "%s: %s." % [a.name, why]

## Termina el turno, pero avisa antes si se deja algo por hacer.
func ask_end_turn() -> void:
	if not can_act():
		return
	var u := player()
	var left := not u.moved and not u.acted or u.abilities.any(func(id: String) -> bool:
		return GameData.ability(id).kind in ["attack", "heal"] and pointless(id) == "")
	if left and Time.get_ticks_msec() > asked_until:
		asked_until = Time.get_ticks_msec() + 3000
		hud.say("Aún puedes actuar. Pulsa otra vez para terminar el turno.", 3.0)
	else:
		hud.hush()
		await end_turn()

func end_turn() -> void:
	if can_act():
		await _send({"type": "end_turn", "team": 0})

func undo_move() -> void:
	if can_act() and battle.can_undo_move(player()):
		await _send({"type": "undo_move", "unit": player().id})

## A quién alcanzaría cada ataque disponible si se moviera a esa casilla.
func reach_from(c: Vector2i) -> Dictionary:
	var result := {}
	for id in player().abilities:
		if GameData.ability(id).kind == "attack":
			var cells := battle.targets_from(player(), id, c)
			if not cells.is_empty():
				result[id] = cells
	return result

func is_move_option(c: Vector2i) -> bool:
	return can_act() and selected == "" and not player().moved and c != player().cell and battle.reachable(player()).has(c)

func _select(id: String) -> void:
	selected = id
	hud.refresh()

## Aplica la orden, anima el resultado y, si toca, juega el turno enemigo.
func _send(command: Dictionary) -> void:
	busy = true
	selected = ""
	asked_until = 0
	hud.hush()
	hud.refresh()
	await _play(battle.apply(command))
	await _enemy_turn()
	_hand_over()

func _enemy_turn() -> void:
	while battle.winner == -1 and battle.current_team == 1:
		var command := EnemyAI.next_command(battle)
		if command.has("unit") and command.unit != acting:
			acting = command.unit
			await _wait(0.22)
		await _play(battle.apply(command))
	acting = player().id

## Devuelve el control al jugador o cierra la pelea.
func _hand_over() -> void:
	busy = false
	_ready_at = maxi(_ready_at, Time.get_ticks_msec() + SETTLE_MS)
	_hover(hover)
	hud.refresh()
	if battle.winner != -1:
		hud.finish("Victoria" if battle.winner == 0 else "Has caído")

# --- Animación de eventos ---

func _play(events: Array[Dictionary]) -> void:
	for e in events:
		match e.type:
			"move":
				for c: Vector2i in e.path:
					await _slide(e.unit, Vector2(c), STEP)
				_settle(e.unit)
			"undo_move":
				await _slide(e.unit, Vector2(e.to), 0.14)
				_settle(e.unit)
			"push":
				await _shove(e)
			"attack":
				await _animate_attack(e)
			"collide":
				await _animate_collision(e)
			"wound":
				shown[e.unit].wounds[e.part] = true
				hud.pop(actor(e.unit), "Herida: %s" % e.part, Color("ff8a78"), 22, 24)
				stage.fx.blood(actor(e.unit).position, Vector2.ZERO, 14, _blood(e.unit))
				hud.record("%s queda con la herida en: %s." % [_name(e.unit), e.part], "e06070")
				await _wait(0.4)
			"heal":
				await _animate_heal(e)
			"flip":
				await _animate_flip(e)
			"death":
				await _animate_death(e.unit)
			"turn":
				hud.record("Ronda %d: tu turno" % e.round if e.team == 0 else "Turno enemigo", "e8c872")
				hud.announce("Tu turno" if e.team == 0 else "Turno enemigo")
				await _wait(0.35)
		hud.refresh()

func _animate_attack(e: Dictionary) -> void:
	var ability := GameData.ability(e.ability)
	var me := actor(e.unit)
	var foe := actor(e.target)
	var toward := foe.position - me.position
	me.face(toward)
	foe.face(-toward)
	striking = e.unit
	var glow: Stage.Glow = null
	if ability.gesture == "hoja":
		glow = await _charge(me)
	me.play(ability.gesture)
	var lunge := Vector2.ZERO
	if not ability.get("ranged", false) and ability.effect != "brote":  # el que pega queda delante
		lunge = toward.normalized() * minf(7.0 if ability.effect == "embate" else 4.0, toward.length() * 0.3) + Vector2(0, 1)
	var home := me.position
	if lunge != Vector2.ZERO:
		create_tween().tween_property(me, "position", home + lunge, me.until_hit() / pace()).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	await _wait(me.until_hit())
	match ability.effect:
		"piedra", "flecha", "media_luna", "certera":
			var swift: float = {"flecha": 430.0, "certera": 620.0}.get(ability.effect, 330.0)
			await stage.fx.fly(ability.effect, me.position + toward.normalized() * 10.0, foe.position, 22.0, 0.06 + toward.length() / swift)
		"brote":
			stage.shake(0.12)
			stage.sprout(foe.position, 0.62)
			stage.fx.dust(foe.position, 12)
			await _wait(0.13)
	_impact(e, foe, toward.normalized(), ability)
	if glow != null:
		stage.dim(glow)
		stage.glow(foe.position - Vector2(0, 16), 120.0, 1.3, "runas", 0.5)
		stage.fx.sparks(foe.position, 22.0, 26, Effects.RUNES)
	hud.record("%s usa %s contra %s: %s%s, %d de daño." % [_name(e.unit), ability.name, _name(e.target),
		RESULT_TEXT[e.result], " (cubierto)" if e.covered else "", e.damage])
	await _wait(0.16)
	if lunge != Vector2.ZERO:
		create_tween().tween_property(me, "position", home, 0.16 / pace())
	await _wait(0.34)
	me.position = home
	striking = ""

## Lo que se ve y se siente cuando el golpe llega.
func _impact(e: Dictionary, foe: Actor, way: Vector2, ability: Dictionary) -> void:
	var blunt: bool = ability.effect in ["golpe", "embate"]
	var text := str(e.damage)
	shown[e.target].hp = e.hp
	hud.refresh_hint()
	_way = way
	foe.held = e.hp <= 0  # si lo mata, cae desde ese gesto, sin volver a erguirse
	foe.nudge = way * {"roce": 5.0, "critico": 10.0}.get(e.result, 7.0)
	match e.result:
		"roce":
			foe.play("esquivar")
			stage.fx.sparks(foe.position + way * -6.0, 20.0, 5)
			hud.pop(foe, text, Color("c4bec8"), 26)
			hud.pop(foe, "roce", Color("a8a2b0"), 17, 26)
		"critico":
			foe.play("herido")
			foe.flash = 1.0
			stage.freeze(0.13)
			stage.shake(0.26)
			stage.fx.blood(foe.position, way, 34, _blood(e.target))
			stage.fx.flash("impacto", foe.position - Vector2(0, 10), 3, 0.16, true)
			hud.pop(foe, text, Color("ffd84a"), 46)
			hud.pop(foe, "¡Crítico!", Color("ffd84a"), 22, 40)
		_:
			foe.play("herido")
			foe.flash = 1.0
			stage.freeze(0.07)
			stage.shake(0.18 if blunt else 0.12)
			stage.fx.blood(foe.position, way, 7 if blunt else 16, _blood(e.target))
			hud.pop(foe, text, Color("f4ecd4"), 34)
	if blunt:
		stage.fx.dust(foe.position, 12, way)
		stage.fx.flash("impacto", foe.position - Vector2(0, 12), 3, 0.14, true)
	if ability.effect == "embate":  # la versión mejorada levanta el suelo
		stage.shake(0.34)
		stage.fx.dust(foe.position, 26, way * 1.6)
		stage.fx.splinters(foe.position, 9)
		stage.fx.sparks(foe.position, 16.0, 16)
	elif ability.effect == "certera":
		stage.shake(0.2)
		stage.fx.sparks(foe.position, 22.0, 14)
		stage.fx.flash("impacto", foe.position - Vector2(0, 14), 3, 0.14, true)
	if e.covered:
		stage.fx.splinters(foe.position - way * 14.0, 8)

## El hechizo guardado en el arma despierta: la hoja brilla y las motas acuden.
func _charge(me: Actor) -> Stage.Glow:
	me.play("cargar")
	var glow := stage.glow(me.position - Vector2(0, 22), 30.0, 0.5, "runas")
	stage.fx.motes(me.position, 26, Effects.RUNES, me.position - Vector2(0, 30))
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		glow.radius = lerpf(30.0, 96.0, t)
		glow.power = lerpf(0.4, 1.0, t), 0.0, 1.0, 0.55 / pace())
	await tween.finished
	return glow

func _shove(e: Dictionary) -> void:
	var pushed := actor(e.unit)
	var way := (Vector2(e.to) - Vector2(e.from)).normalized()
	pushed.play("herido")
	for i in 3:
		stage.fx.dust(pushed.position, 5, -way)
		await _glide(e.unit, Vector2(e.from).lerp(Vector2(e.to), (i + 1) / 3.0), 0.05 * Vector2(e.to - e.from).length())
	pushed.play("herido")

func _animate_collision(e: Dictionary) -> void:
	var hurt := actor(e.unit)
	shown[e.unit].hp = e.hp
	hud.refresh_hint()
	hurt.play("herido")
	hurt.held = e.hp <= 0
	hurt.nudge = _way * 9.0  # se estampa y rebota
	hurt.flash = 1.0
	stage.freeze(0.08)
	stage.shake(0.22)
	stage.fx.splinters(hurt.position, 10)
	stage.fx.dust(hurt.position, 10)
	stage.fx.flash("impacto", hurt.position - Vector2(0, 14), 3, 0.15, true)
	hud.pop(hurt, str(e.damage), Color("f0a050"), 32, 0, 46)
	hud.pop(hurt, "choque", Color("f0a050"), 18, 30, 46)
	hud.record("%s choca y pierde %d." % [_name(e.unit), e.damage])
	await _wait(0.36)

func _animate_heal(e: Dictionary) -> void:
	var healed := actor(e.unit)
	healed.play("aliento")
	stage.glow(healed.position - Vector2(0, 14), 80.0, 0.9, "fuego", 1.1)
	stage.fx.motes(healed.position, 18, Effects.SPARKS)
	await _wait(healed.until_hit())
	shown[e.unit].hp = e.hp
	stage.fx.motes(healed.position, 14, Effects.SPARKS)
	hud.pop(healed, "+%d" % e.amount, Color("9fe08a"), 34)
	hud.record("%s recupera %d de vida." % [_name(e.unit), e.amount], "7ed687")
	await _wait(0.5)

func _animate_flip(e: Dictionary) -> void:
	var me := actor(e.unit)
	me.face(stage.foot(Vector2(e.cell)) - me.position)
	me.play("volcar")
	hud.record("%s vuelca una mesa para cubrirse." % _name(e.unit))
	await _wait(me.until_hit())
	await stage.flip_table(e.cell)
	await _wait(0.2)

func _animate_death(id: String) -> void:
	var dead := actor(id)
	await _wait(0.12)
	dead.held = false
	dead.play("caer")
	stage.fx.blood(dead.position, _way * 0.6, 18, _blood(id))
	hud.record("%s cae." % _name(id), "c0a0d0")
	await _wait(dead.length())
	dead.play("muerto")
	stage.shake(0.08)
	stage.fx.dust(dead.position, 12)
	stage.fx.pool(dead.position, _blood(id))
	dead.z_index = -1  # los caídos quedan apagados y debajo de los vivos
	create_tween().tween_property(dead, "modulate", Color(0.62, 0.58, 0.66), 0.5 / pace())
	shown[id].alive = false
	await _wait(0.35)

func _blood(id: String) -> String:
	return "savia" if battle.unit_by_id(id).kind in ["raigon", "raicilla"] else "sangre"

func _place(id: String, pos: Vector2) -> void:
	shown[id].pos = pos
	actor(id).position = stage.foot(pos)

## Mueve sin andar.
func _glide(id: String, to: Vector2, seconds: float) -> void:
	var from: Vector2 = shown[id].pos
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void: _place(id, from.lerp(to, t)), 0.0, 1.0, seconds / pace())
	await tween.finished

## Anda en línea recta hasta otra casilla.
func _slide(id: String, to: Vector2, seconds: float) -> void:
	var walker := actor(id)
	var from: Vector2 = shown[id].pos
	walker.face((to - from) * Stage.CELL)
	var tween := create_tween()
	tween.tween_method(func(t: float) -> void:
		var before := walker.position
		_place(id, from.lerp(to, t))
		walker.walk(before.distance_to(walker.position) * 0.6), 0.0, 1.0, seconds / pace())
	await tween.finished

## Se para y mira al enemigo más cercano.
func _settle(id: String) -> void:
	var u := battle.unit_by_id(id)
	actor(id).stop()
	actor(id).face(Vector2(_nearest_foe(u).cell - u.cell))

func _wait(seconds: float) -> void:
	await get_tree().create_timer(seconds / pace(), false).timeout

func _name(id: String) -> String:
	return battle.unit_by_id(id).name
