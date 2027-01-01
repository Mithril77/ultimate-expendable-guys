class_name Arcade
extends Control
## The lobby's arcade machine from up close, with a menu of games that slides down over its screen. Only on the local player's machine.

signal closed
signal achieved(achievement: StringName)

## Every game on the machine. `id` is what its best result is saved under, which is a percentage, or seconds if it is `timed`.
const GAMES: Array[Dictionary] = [
	{id = "sir_square_2", title = "Sir Square", script = preload("res://core/ui/arcade/sir_square.gd")},
	{id = "pig_panic", title = "Pig Panic", script = preload("res://core/ui/arcade/pig_panic.gd"), timed = true},
]
const PIXEL := 3 ## Screen pixels to one of a game's.
const SLIDE := 0.35
const TEXT := Color("ded1b8")
const GOLD := Color("ffd959")
const DARK := Color("17110f")
const Front := preload("res://core/ui/arcade/arcade_front.gd")
const RoundButton := preload("res://core/ui/arcade/arcade_button.gd")

var _game: ArcadeGame
var _menu_down := false
var _slide: Tween
var _view := SubViewport.new()
var _menu := PanelContainer.new()
var _list := VBoxContainer.new()
var _status := Label.new()
var _message := Label.new()
var _front := Front.new()
var _start: Label ## Blinks at the bottom of the menu.


func _init() -> void:
	theme = preload("res://core/ui/theme/menu_theme.tres")
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	visible = false


func _ready() -> void:
	_front.size = Vector2(1280, 720)
	add_child(_front)
	_front.set_anchors_and_offsets_preset(PRESET_CENTER, PRESET_MODE_KEEP_SIZE)
	_add_button(_front, Vector2(744, 654), "Games", Color("ffd959"), _toggle_menu)
	_add_button(_front, Vector2(942, 654), "Leave", Color("5999ff"), closed.emit)

	var screen := Control.new()
	screen.position = Front.SCREEN.position
	screen.size = Front.SCREEN.size
	screen.clip_contents = true
	_front.add_child(screen)
	var holder := SubViewportContainer.new()
	holder.stretch = true
	holder.stretch_shrink = PIXEL
	holder.size = screen.size
	holder.texture_filter = TEXTURE_FILTER_NEAREST
	holder.mouse_filter = MOUSE_FILTER_IGNORE
	screen.add_child(holder)
	_view.disable_3d = true
	_view.transparent_bg = true
	holder.add_child(_view)
	for label: Label in [_status, _message]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_color_override(&"font_color", TEXT)
		label.add_theme_color_override(&"font_outline_color", DARK)
		label.add_theme_constant_override(&"outline_size", 6)
		screen.add_child(label)
	_status.add_theme_font_size_override(&"font_size", 24)
	_status.set_anchors_and_offsets_preset(PRESET_TOP_WIDE, PRESET_MODE_MINSIZE, 16)
	_message.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_message.add_theme_font_size_override(&"font_size", 52)
	_message.set_anchors_and_offsets_preset(PRESET_FULL_RECT)

	var menu_box := StyleBoxFlat.new()
	menu_box.bg_color = DARK
	menu_box.border_color = GOLD
	menu_box.border_width_bottom = 6
	menu_box.set_content_margin_all(48)
	_menu.add_theme_stylebox_override(&"panel", menu_box)
	_menu.size = screen.size
	screen.add_child(_menu)
	var box := VBoxContainer.new()
	_menu.add_child(box)
	_menu_line(box, "SELECT GAME", 72, GOLD)
	_list.add_theme_constant_override(&"separation", 12)
	_list.size_flags_vertical = SIZE_EXPAND_FILL
	_list.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_child(_list)
	_start = _menu_line(box, "SPACE TO START", 36, TEXT)

	var glass := ColorRect.new() # Over everything on the screen.
	glass.size = screen.size
	glass.mouse_filter = MOUSE_FILTER_IGNORE
	glass.material = ShaderMaterial.new()
	glass.material.shader = preload("res://core/ui/arcade/crt.gdshader")
	screen.add_child(glass)
	visibility_changed.connect(func() -> void:
		if not visible:
			_stop())


## Turns the machine on, with the menu sliding down.
func open() -> void:
	_stop()
	_menu.position.y = -_menu.size.y
	_menu_down = false
	_toggle_menu()


## What Escape does. False once there is nothing left to go back to on the machine.
func back() -> bool:
	if _menu_down:
		return false
	_toggle_menu()
	return true


func _process(_delta: float) -> void:
	if not visible:
		return
	_status.text = _game.status if _game else ""
	_front.stick_label = _game.stick_label if _game else ""
	_front.button_label = _game.button_label if _game else "Start (Space)"
	_message.text = _game.message if _game else ""
	_start.self_modulate.a = 1.0 if Time.get_ticks_msec() % 1000 < 600 else 0.0


func _toggle_menu() -> void:
	if _menu_down and _game == null:
		return # There is nothing behind it yet.
	_menu_down = not _menu_down
	if _menu_down:
		_fill_menu()
	else:
		get_viewport().gui_release_focus() # Or Space would press a button.
	if _game:
		_game.set_paused(_menu_down)
	if _slide:
		_slide.kill()
	_slide = create_tween()
	_slide.tween_property(_menu, ^"position:y", 0.0 if _menu_down else -_menu.size.y, SLIDE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _fill_menu() -> void:
	for old in _list.get_children():
		_list.remove_child(old)
		old.queue_free()
	for game in GAMES:
		var row := Button.new()
		row.add_theme_font_size_override(&"font_size", 52)
		row.add_theme_color_override(&"font_color", TEXT)
		for state: StringName in [&"font_focus_color", &"font_hover_color", &"font_pressed_color", &"font_hover_pressed_color"]:
			row.add_theme_color_override(state, GOLD)
		for look: StringName in [&"normal", &"hover", &"pressed", &"hover_pressed", &"focus"]:
			row.add_theme_stylebox_override(look, StyleBoxEmpty.new())
		var best := ArcadeGame.best(game.id)
		var words := "%s   BEST %s" % [game.title.to_upper(), ArcadeGame.clock(best) if game.get("timed", false) else "%d%%" % best]
		row.text = words
		row.focus_entered.connect(func() -> void: row.text = "> %s <" % words)
		row.focus_exited.connect(func() -> void: row.text = words)
		row.mouse_entered.connect(row.grab_focus)
		row.pressed.connect(_play.bind(game))
		_list.add_child(row)
	_list.get_child(0).grab_focus()


func _play(game: Dictionary) -> void:
	_stop()
	_game = game.script.new()
	_game.achieved.connect(achieved.emit)
	_view.add_child(_game)
	if _menu_down:
		_toggle_menu()


func _stop() -> void:
	if _game:
		_game.queue_free()
		_game = null


func _add_button(front: Control, at: Vector2, label: String, color: Color, pressed: Callable) -> void:
	var button := RoundButton.new()
	button.position = at
	button.label = label
	button.color = color
	button.pressed.connect(pressed)
	front.add_child(button)


func _menu_line(box: Control, text: String, font_size: int, color: Color) -> Label:
	var line := Label.new()
	line.text = text
	line.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	line.add_theme_font_size_override(&"font_size", font_size)
	line.add_theme_color_override(&"font_color", color)
	box.add_child(line)
	return line
