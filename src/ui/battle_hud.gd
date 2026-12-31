class_name BattleHud
extends Control
## La interfaz del combate: fichas de turno, barras de vida, papeles de habilidades y avisos.
## Solo enseña lo que sabe BattleView; no da órdenes por su cuenta.

const SCREEN := Vector2(1280, 720)
const WARN := Color("ffb04a")
const TEXT := Color("e0d8c8")
const CARD := Vector2(108, 114)
const WOUND_TEXT := {"brazo": "Brazo herido: pega un cuarto menos.", "pierna": "Pierna herida: se mueve 2 casillas menos."}

var view: BattleView
var bar := HBoxContainer.new()
var hint: Label
var end_button := SealButton.new()
var undo_button: Button
var overlay := ColorRect.new()
var overlay_title: Label
var continue_button: Button

var _top := 0.0  # el borde de arriba de la pantalla, visto desde aquí
var _drape := TextureRect.new()
var _page := Control.new()
var _bars := Node2D.new()
var _pops := Node2D.new()  # cifras sobre las cabezas, cada una en su punto del mundo
var _strip := Control.new()
var _pips := Control.new()
var _chronicle := Panel.new()
var _log := RichTextLabel.new()
var _info := Panel.new()
var _info_title: Label
var _info_text: Label
var _banner := TextureRect.new()
var _banner_text: Label
var _banner_tween: Tween
var _notice := ""
var _notice_until := 0

func _init(battle_view: BattleView) -> void:
	view = battle_view
	mouse_filter = MOUSE_FILTER_IGNORE
	size = SCREEN

func _ready() -> void:
	_bars.draw.connect(_draw_bars)
	add_child(_bars)
	_pops.z_index = 10
	add_child(_pops)
	_strip.draw.connect(_draw_strip)
	_ignore(_strip, Vector2.ZERO, Vector2(1280, 120), self)
	_chronicle.theme = Art.theme()  # crece con lo que cuenta, hasta un tope
	_ignore(_chronicle, Vector2(1060, 20), Vector2(196, 90), self)
	Art.place(Art.label("Crónica", 17, Art.GOLD, true), Vector2(14, 8), Vector2(160, 24), _chronicle)
	_log.theme = Art.theme()
	_log.bbcode_enabled = true
	_log.scroll_following = true
	_log.scroll_active = false
	_log.add_theme_font_size_override("normal_font_size", 15)
	_ignore(_log, Vector2(14, 36), Vector2(170, 42), _chronicle)
	_info.theme = Art.theme()
	_ignore(_info, Vector2(24, 20), Vector2(196, 230), self)
	_info_title = Art.label("", 19, Art.GOLD, true)
	Art.place(_info_title, Vector2(14, 9), Vector2(170, 26), _info)
	_info_text = Art.label("", 15, TEXT)
	_info_text.autowrap_mode = TextServer.AUTOWRAP_WORD
	_info_text.add_theme_constant_override("line_spacing", 0)  # como la Crónica
	Art.place(_info_text, Vector2(14, 38), Vector2(170, 180), _info)
	_info.hide()
	hint = Art.label("", 17, TEXT)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var shade := StyleBoxFlat.new()  # detrás hay mundo: un velo para que se lea
	shade.bg_color = Color(0.07, 0.055, 0.09, 0.74)
	shade.content_margin_left = 14
	shade.content_margin_right = 14
	hint.add_theme_stylebox_override("normal", shade)
	var middle := CenterContainer.new()
	_ignore(middle, Vector2(0, 552), Vector2(1280, 28), self)
	middle.add_child(hint)
	_drape.texture = Art.image("pano_barra")
	_drape.stretch_mode = TextureRect.STRETCH_TILE
	_ignore(_drape, Vector2(0, 586), Vector2(1280, 136), self)
	bar.add_theme_constant_override("separation", 6)
	Art.place(bar, Vector2(264, 598), Vector2(750, 118), self)
	_pips.draw.connect(_draw_pips)
	_ignore(_pips, Vector2(48, 610), Vector2(200, 100), self)
	end_button.pressed.connect(view.ask_end_turn)
	end_button.mouse_entered.connect(view.look_away)
	Art.place(end_button, Vector2(1040, 594), Vector2(216, 80), self)
	undo_button = Art.slim(Art.button("Deshacer (Z)", Vector2(166, 34), view.undo_move))
	undo_button.icon = Art.image("deshacer")
	undo_button.add_theme_constant_override("h_separation", 6)
	undo_button.mouse_entered.connect(view.look_away)
	Art.place(undo_button, Vector2(1086, 676), Vector2(166, 34), self)
	_banner.texture = Art.image("pano")
	_ignore(_banner, Vector2(460, 140), Vector2(360, 44), self)
	_banner_text = Art.label("", 26, Color("efe6d2"), true)
	_banner_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner_text.add_theme_constant_override("outline_size", 8)
	_banner_text.add_theme_color_override("font_outline_color", Color("1f1426"))
	Art.place(_banner_text, Vector2(0, 3), Vector2(360, 36), _banner)
	_banner.hide()
	_build_overlay()

func _ignore(control: Control, at: Vector2, box: Vector2, parent: Node) -> void:
	control.mouse_filter = MOUSE_FILTER_IGNORE
	Art.place(control, at, box, parent)

func _build_overlay() -> void:
	overlay.color = Color(0.05, 0.04, 0.07, 0.78)
	overlay.z_index = 20
	Art.place(overlay, Vector2.ZERO, SCREEN, self)
	overlay.add_child(_page)
	var cloth := TextureRect.new()
	cloth.texture = Art.image("pano_grande")
	Art.place(cloth, Vector2(280, 250), Vector2(720, 88), _page)
	overlay_title = Art.label("", 48, Color("f0c55c"), true)
	overlay_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	overlay_title.add_theme_constant_override("outline_size", 12)
	overlay_title.add_theme_color_override("font_outline_color", Color("1f1426"))
	Art.place(overlay_title, Vector2(0, 258), Vector2(1280, 64), _page)
	continue_button = Art.button("Continuar (Espacio)", Vector2(270, 56), view.finished.emit)
	Art.place(continue_button, Vector2(505, 372), Vector2(270, 56), _page)
	overlay.hide()

## Coloca todo en una pantalla de ese tamaño: el bloque, centrado abajo; las fichas, colgadas de arriba.
func arrange(screen: Vector2) -> void:
	position = Vector2(roundf((screen.x - SCREEN.x) / 2.0), screen.y - SCREEN.y)
	_top = -position.y
	_drape.position.x = -position.x
	_drape.size.x = screen.x
	overlay.position = -position
	overlay.size = screen
	_page.position = position + Vector2(0, _top / 2.0)
	for sheet: Control in [_info, _chronicle]:
		sheet.position.y = _top + 20
	_banner.position.y = _top + 140
	_bars.queue_redraw()  # también en pausa, cuando no corre _process
	_place_pops()

## Prepara la interfaz para una pelea nueva.
func open(intro: String) -> void:
	_log.clear()
	record(intro, "e8c872")
	overlay.hide()
	_banner.hide()
	_notice = ""
	for child in bar.get_children():
		bar.remove_child(child)
		child.queue_free()
	for i in view.player().abilities.size():
		var card := AbilityCard.new()
		card.id = view.player().abilities[i]
		card.number = i + 1
		card.pressed.connect(func() -> void: view.choose_ability(card.id))
		card.mouse_entered.connect(func() -> void: view.point_at_ability(card.id))
		card.mouse_exited.connect(func() -> void: view.point_at_ability(""))
		bar.add_child(card)

func _process(_delta: float) -> void:
	if not is_visible_in_tree() or view.battle == null:
		return
	if _notice != "" and Time.get_ticks_msec() > _notice_until:
		_notice = ""
		refresh_hint()
	_log.size.y = clampf(_log.get_content_height() + 2.0, 42.0, 320.0)  # cabe un turno enemigo entero
	_chronicle.size.y = _log.size.y + 48.0
	end_button.asking = Time.get_ticks_msec() < view.asked_until
	_bars.queue_redraw()
	_strip.queue_redraw()
	_pips.queue_redraw()
	_place_pops()

## La cámara puede moverse mientras una cifra sube.
func _place_pops() -> void:
	for spot: Node2D in _pops.get_children():
		spot.position = (view.stage.to_ui_still(spot.get_meta("at")) - position).round()

# --- Avisos ---

func record(text: String, color := "d8d0c4") -> void:
	_log.append_text("[color=#%s]%s[/color]\n" % [color, text])

## Un aviso breve en el lugar de la ayuda, por ejemplo por qué algo no se puede.
func say(text: String, seconds := 1.8) -> void:
	_notice = text
	_notice_until = Time.get_ticks_msec() + int(seconds * 1000)
	refresh_hint()

func hush() -> void:
	_notice = ""

## Paño que cruza la pantalla. No detiene el juego.
func announce(text: String) -> void:
	if _banner_tween != null:
		_banner_tween.kill()
	_banner_text.text = text
	_banner.show()
	_banner.modulate.a = 0.0
	_banner.position.x = 430
	_banner_tween = create_tween()
	_banner_tween.tween_property(_banner, "modulate:a", 1.0, 0.12 / view.pace())
	_banner_tween.parallel().tween_property(_banner, "position:x", 460, 0.2 / view.pace()).set_ease(Tween.EASE_OUT)
	_banner_tween.tween_interval(0.75 / view.pace())
	_banner_tween.tween_property(_banner, "modulate:a", 0.0, 0.3 / view.pace())
	_banner_tween.tween_callback(_banner.hide)

func finish(title: String) -> void:
	overlay_title.text = title
	overlay_title.add_theme_color_override("font_color", Color("f0c55c") if view.battle.winner == 0 else Color("d8cfc0"))
	overlay.modulate.a = 0.0
	overlay.show()
	continue_button.disabled = true  # que un clic con prisa no se salte el final
	var tween := create_tween()
	tween.tween_property(overlay, "modulate:a", 1.0, 0.5 / view.pace())
	tween.tween_callback(func() -> void: continue_button.disabled = false)

## Cifra o aviso sobre la cabeza: aparece grande, se asienta y sube.
func pop(actor: Actor, text: String, color: Color, font_size: int, up := 0.0, side := 0.0) -> void:
	var label := Art.label(text, font_size, color, true)
	label.add_theme_constant_override("outline_size", 9)
	label.add_theme_color_override("font_outline_color", Color("120e16"))
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var spot := Node2D.new()
	spot.set_meta("at", actor.position - Vector2(0, actor.height()))
	_pops.add_child(spot)
	_ignore(label, Vector2(-100 + side, -font_size - 32 - up), Vector2(200, font_size + 8), spot)
	_place_pops()
	label.pivot_offset = Vector2(100, font_size * 0.6)
	label.scale = Vector2(1.7, 1.7)
	var tween := create_tween()
	tween.tween_property(label, "scale", Vector2.ONE, 0.16 / view.pace()).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(label, "position:y", label.position.y - 26, 0.95 / view.pace()).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_property(label, "modulate:a", 0.0, 0.95 / view.pace()).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tween.tween_callback(spot.queue_free)

func _head(actor: Actor) -> Vector2:
	return (view.stage.to_ui(actor.position - Vector2(0, actor.height())) - position).round()

# --- Al cambiar algo ---

func refresh() -> void:
	var u := view.player()
	for card: AbilityCard in bar.get_children():
		var a := GameData.ability(card.id)
		card.blocked = not view.can_act() or view.blocked(card.id) != ""
		card.reason = "" if u.acted or not view.can_act() else view.blocked(card.id)
		card.idle = not card.blocked and view.pointless(card.id) != ""
		card.chosen = card.id == view.selected
		card.faded = view.selected != "" and not card.chosen
		card.cost = int(a.energy)
		card.energy = u.energy
		card.cooldown = int(a.cooldown)
		card.wait = mini(u.cooldowns.get(card.id, 0), int(a.cooldown))  # el turno en que se usa no cuenta de más
		match a.kind:
			"attack": card.detail = "daño %d" % view.battle.attack_damage(u, card.id)
			"heal": card.detail = "cura %d" % int(a.heal)
			_: card.detail = "cobertura"
		card.queue_redraw()
	end_button.disabled = not view.can_act()
	end_button.queue_redraw()
	undo_button.disabled = not view.can_act() or not view.battle.can_undo_move(u)
	refresh_hint()

func refresh_hint() -> void:
	hint.text = _notice if _notice != "" else _help()
	hint.visible = hint.text != ""
	hint.add_theme_color_override("font_color", WARN if _notice != "" else TEXT)
	_refresh_info()

func _help() -> String:
	var u := view.player()
	var foe := view.pointed_foe()
	if not view.can_act():
		if foe != null:
			return "%s: %d/%d de vida." % [foe.name, view.shown[foe.id].hp, foe.max_hp]
		return "Turno enemigo. Mantén Espacio para acelerar." if view.battle.winner == -1 and view.battle.current_team == 1 else ""
	var id := view.selected if view.selected != "" else "tajo"
	if foe != null:
		if view.battle.targets(u, id).has(foe.cell):
			return _forecast(id, foe)
		return "%s. En rojo, las casillas que puede atacar en su próximo turno." % foe.name if view.selected == "" else view.why_not(id, foe)
	if view.selected != "":
		var a := GameData.ability(id)
		if a.kind == "heal":
			return "%s: recuperas %d de vida. Pulsa otra vez para confirmar." % [a.name, mini(int(a.heal), u.max_hp - u.hp)]
		return "%s Elige objetivo. Clic derecho para cancelar." % a.desc
	if view.is_move_option(view.hover):
		return _forecast_move(view.hover)
	if u.moved and u.acted:
		return "Has hecho todo lo de este turno. Espacio para terminarlo."
	var parts: Array[String] = []
	if not u.moved:
		parts.append("Clic en una casilla marcada: moverte.")
	if not u.acted:
		parts.append("Clic en un enemigo al lado: atacar. Teclas 1-%d: habilidades." % u.abilities.size())
	return " ".join(parts)

## Todo lo que puede pasar si confirmas el ataque.
func _forecast(id: String, foe: Unit) -> String:
	var a := GameData.ability(id)
	var u := view.player()
	var damage := view.battle.damage_range(u, id)
	var odds := view.battle.odds(u, foe, id)
	var falls := view.battle.kills(u, foe, id)
	var text := "%s contra %s: %d de daño%s · roce %d (%d %%) · crítico %d y herida (%d %%)" % [a.name, foe.name, damage[1], ", lo derriba" if falls else "", damage[0], odds[0], damage[2], odds[2]]
	if a.get("ranged", false) and view.battle.has_cover(u, foe):
		text += " · a cubierto"
	if a.has("push") and not falls:
		var result := view.battle.push_result(foe, u.cell, int(a.push))
		if result.other != null:
			text += " · choca con %s: +%d a cada uno" % [result.other.name, Battle.COLLISION_DAMAGE]
		elif result.hits:
			text += " · choca: +%d" % Battle.COLLISION_DAMAGE
	return text

func _forecast_move(cell: Vector2i) -> String:
	var parts: Array[String] = []
	var reach := view.reach_from(cell)
	for id: String in reach:
		var names: Array = reach[id].map(func(c: Vector2i) -> String: return view.battle.unit_at(c).name)
		parts.append("%s (%s)" % [GameData.ability(id).name, ", ".join(names)])
	var text := "Desde aquí llegas con: %s." % ", ".join(parts) if not parts.is_empty() else "Desde aquí no alcanzas a nadie."
	var foes := view.battle.who_reaches(view.player(), cell).map(func(u: Unit) -> String: return u.name)
	return text + (" Te podrían atacar: %s." % ", ".join(foes) if not foes.is_empty() else " Ahora mismo nadie te alcanza ahí.")

## Ficha de la izquierda: el enemigo o la habilidad que señalas.
func _refresh_info() -> void:
	var foe := view.pointed_foe()
	var id := view.hover_ability if view.hover_ability != "" else view.selected
	var lines: Array[String] = []
	if foe != null:
		_info_title.text = foe.name
		lines.append("Se mueve %d casillas." % foe.move_range())
		for ability in foe.abilities:
			var a := GameData.ability(ability)
			lines.append("%s: %d de daño%s." % [a.name, view.battle.attack_damage(foe, ability), ", a %d-%d casillas" % [int(a.min_range), int(a.range)] if int(a.range) > 1 else ""])
		for part: String in view.shown[foe.id].wounds:
			lines.append(WOUND_TEXT[part])
	elif id != "":
		var a := GameData.ability(id)
		_info_title.text = a.name
		lines.append(a.desc)
		if a.kind == "attack":
			var damage := view.battle.damage_range(view.player(), id)
			lines.append("Roce %d, pleno %d, crítico %d." % damage)
			if int(a.range) > 1:
				lines.append("A %d-%d casillas." % [int(a.min_range), int(a.range)])
		if int(a.energy) > 0:
			lines.append("Cuesta %d de energía." % int(a.energy))
		if int(a.cooldown) > 0:
			lines.append("Después descansa %d %s." % [int(a.cooldown), "turno" if int(a.cooldown) == 1 else "turnos"])
		var why := view.pointless(id) if view.can_act() else ""
		if why != "":
			lines.append("Ahora no sirve: %s." % why)
	_info.visible = not lines.is_empty()
	_info_text.text = "\n".join(lines)
	_info.size.y = 60 + _info_text.get_line_count() * _info_text.get_line_height()

# --- Dibujo ---

## Vida que ganaría o perdería la unidad con lo que se está apuntando.
func _aimed_change(u: Unit) -> int:
	if not view.can_act():
		return 0
	var me := view.player()
	var id := view.selected if view.selected != "" else "tajo"
	var a := GameData.ability(id)
	if u == me:
		return mini(int(a.heal), u.max_hp - u.hp) if a.kind == "heal" else 0
	if u.cell != view.hover or not view.battle.targets(me, id).has(u.cell):
		return 0
	var loss := view.battle.attack_damage(me, id)
	if a.has("push") and loss < u.hp and view.battle.push_result(u, me.cell, int(a.push)).hits:
		loss += Battle.COLLISION_DAMAGE
	return -mini(loss, u.hp)

## brief: solo la vida que queda, sin el máximo.
func _draw_bar(on: CanvasItem, u: Unit, box: Rect2, change: int, brief := false) -> void:
	const FONT_SIZE := 13
	var hp: int = view.shown[u.id].hp
	var tint := Color("5f7f9f") if u.team == 0 else Color("b03a3e")
	on.draw_rect(box, Color("120e16"))
	var inner := box.grow(-2)
	var full := inner.size.x * hp / u.max_hp
	on.draw_rect(Rect2(inner.position, Vector2(full, inner.size.y)), tint)
	on.draw_rect(Rect2(inner.position, Vector2(full, 2)), tint.lightened(0.35))
	if change != 0:
		var part := inner.size.x * absi(change) / u.max_hp
		var pulse := 0.45 + 0.35 * sin(Time.get_ticks_msec() / 130.0)
		on.draw_rect(Rect2(inner.position + Vector2(full - part if change < 0 else full, 0), Vector2(part, inner.size.y)), Color(1, 0.9, 0.7, pulse) if change < 0 else Color(0.6, 0.95, 0.55, pulse))
	var base := Vector2(box.position.x, box.get_center().y + FONT_SIZE * 0.32)
	if change == 0:
		_figure(on, base, str(hp) if brief else "%d/%d" % [hp, u.max_hp], box.size.x, FONT_SIZE)
		return
	var was := str(hp) if box.size.x >= 46.0 else ""  # «13 ▸ 5», o «▸ 5» con la cámara lejos
	var wide := Art.font().get_string_size(was, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x + 5.0 if was != "" else 0.0
	var after := Art.font().get_string_size(str(hp + change), HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x
	base.x = roundf(box.get_center().x - (wide + 11.0 + after) / 2.0)
	_figure(on, base, was, -1, FONT_SIZE)
	_figure(on, base + Vector2(wide + 11, 0), str(hp + change), -1, FONT_SIZE)
	var tip := Vector2(base.x + wide, roundf(box.get_center().y))  # la punta se dibuja: la de la letra no se lee tan pequeña
	on.draw_rect(Rect2(tip + Vector2(-1, -5), Vector2(10, 10)), Color("120e16"))
	for k in 4:
		on.draw_rect(Rect2(tip + Vector2(k * 2, -4 + k), Vector2(2, 8 - k * 2)), Art.GOLD)

func _figure(on: CanvasItem, base: Vector2, text: String, wide: float, font_size: int) -> void:
	var align := HORIZONTAL_ALIGNMENT_LEFT if wide < 0.0 else HORIZONTAL_ALIGNMENT_CENTER
	on.draw_string_outline(Art.font(), base, text, align, wide, font_size, 5, Color("120e16"))
	on.draw_string(Art.font(), base, text, align, wide, font_size, Color("f4ecd4"))

## En el campo solo llevan barra los heridos, el que apuntas y el que actúa; quien golpea la esconde.
func _draw_bars() -> void:
	if view.battle == null:
		return
	var cell := Stage.CELL.x * view.stage.zoom
	for aimed: bool in [false, true]:  # la del apuntado, encima de sus vecinas
		for u in view.battle.units:
			var data: Dictionary = view.shown[u.id]
			var change := _aimed_change(u)
			if aimed != (change != 0) or not data.alive or u.id == view.striking or not (data.hp < u.max_hp or u.cell == view.hover or u.id == view.acting):
				continue
			var wide := clampf(cell - 4.0, 28.0, 52.0)
			if aimed:
				wide = maxf(wide, 48.0 if cell >= 36.0 else 32.0)
			_draw_bar(_bars, u, Rect2(_head(data.actor) + Vector2(-roundf(wide / 2.0), -18), Vector2(wide, 14)), change, true)

func _alive() -> Array[Unit]:
	return view.battle.units.filter(func(u: Unit) -> bool: return view.shown[u.id].alive)

func _card_box(index: int, count: int) -> Rect2:
	return Rect2(roundf(640.0 - (count * (CARD.x + 12) - 12) / 2.0) + index * (CARD.x + 12), _top, CARD.x, CARD.y)

## La unidad cuya ficha está en ese punto de la pantalla.
func unit_card_at(screen: Vector2) -> Unit:
	var at := screen - position
	var alive := _alive()
	for i in alive.size():
		if _card_box(i, alive.size()).has_point(at):
			return alive[i]
	return null

func _draw_strip() -> void:
	if view.battle == null:
		return
	var alive := _alive()
	for i in alive.size():
		var u := alive[i]
		var now := u.id == view.acting
		var card := _card_box(i, alive.size())
		var aimed := u.cell == view.hover and not now
		var at := card.position + Vector2(0, 8 if now else 4 if aimed else 0)  # el que actúa cuelga un poco más
		if now or aimed:
			_strip.draw_texture(Art.image("estandarte_luz" if now else "estandarte_mira"), at - Vector2(4, 4))
		_strip.draw_rect(Rect2(at + Vector2(28, 8), Vector2(52, 56)), Color("120e16"))
		Actor.portrait(_strip, u.kind, Rect2(at + Vector2(30, 14), Vector2(48, 50)))
		_strip.draw_texture(Art.image("estandarte_aliado" if u.team == 0 else "estandarte_enemigo"), at)
		_strip.draw_string(Art.heading_font(), at + Vector2(10, 84), u.name, HORIZONTAL_ALIGNMENT_CENTER, CARD.x - 20, 15, Art.GOLD if now else Color("efe6d2"))
		_draw_bar(_strip, u, Rect2(at + Vector2(16, 88), Vector2(76, 14)), _aimed_change(u))
		var side := 0
		for part: String in view.shown[u.id].wounds:  # las heridas cuelgan de un hilo, a los lados de la punta
			var tag := Rect2(at + Vector2(2 if side == 0 else 78, 120), Vector2(28, 28))
			_strip.draw_rect(Rect2(tag.position + Vector2(13, -14), Vector2(2, 16)), Color("8f6c42"))
			_strip.draw_rect(tag, Color("120e16"))
			_strip.draw_rect(tag.grow(-2), Color("33263f"))
			_strip.draw_rect(Rect2(tag.position + Vector2(2, 2), Vector2(24, 2)), Color("6a4a7c"))
			_strip.draw_texture(Art.image("herida_" + part), tag.position + Vector2(2, 2))
			side += 1

func _draw_pips() -> void:
	if view.battle == null:
		return
	var u := view.player()
	_pips.draw_string(Art.font(), Vector2(0, 14), "Energía", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, TEXT)
	for i in u.max_energy:
		_pips.draw_texture(Art.image("energia" if i < u.energy else "energia_vacia"), Vector2(i * 23, 22))
	for data: Array in [["mover", "Moverte", u.moved, 0.0], ["actuar", "Actuar", u.acted, 104.0]]:
		var ready: bool = not data[2] and view.can_act()
		var ink := Color("efe6d2") if ready else Color("a39a94")
		_pips.draw_texture(Art.image(data[0]), Vector2(data[3], 58), Color.WHITE if ready else Color(0.5, 0.48, 0.52))
		_pips.draw_string(Art.font(), Vector2(data[3] + 33, 76), data[1], HORIZONTAL_ALIGNMENT_LEFT, -1, 16, ink)
		if data[2]:  # gastado: el dibujo tachado; la palabra se sigue leyendo
			for k in 14:
				_pips.draw_rect(Rect2(data[3] + k * 2, 57 + k * 2, 4, 2), Color("d9594a"))
