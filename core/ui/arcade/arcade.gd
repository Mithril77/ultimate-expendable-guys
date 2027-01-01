class_name Arcade
extends Control
## The screen of the lobby's arcade machine, with a menu of games that slides down over it. Only on the local player's machine.

signal closed

## Every game on the machine. `id` is what its best result is saved under.
const GAMES: Array[Dictionary] = [
	{id = "sir_square", title = "Sir Square", script = preload("res://core/ui/arcade/sir_square.gd")},
]
const PIXEL := 3 ## Screen pixels to one of a game's.
const SLIDE := 0.35
const TEXT := Color("ded1b8")

var _game: ArcadeGame
var _menu_down := false
var _slide: Tween
var _view := SubViewport.new()
var _menu := PanelContainer.new()
var _list := VBoxContainer.new()
var _status := Label.new()
var _message := Label.new()


func _init() -> void:
	theme = preload("res://core/ui/theme/menu_theme.tres")
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	visible = false


func _ready() -> void:
	var screen_size := Vector2(ArcadeGame.SIZE * PIXEL)
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	var cabinet := PanelContainer.new()
	cabinet.add_theme_stylebox_override(&"panel", _flat(Color("25272c"), Color("656a70"), 12))
	center.add_child(cabinet)
	var box := VBoxContainer.new()
	box.add_theme_constant_override(&"separation", 12)
	cabinet.add_child(box)

	var top := HBoxContainer.new()
	box.add_child(top)
	_button(top, "Games", _toggle_menu)
	var title := Label.new()
	title.text = "Arcade"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.size_flags_horizontal = SIZE_EXPAND_FILL
	title.add_theme_font_override(&"font", preload("res://core/ui/theme/fonts/pirata_one.ttf"))
	title.add_theme_font_size_override(&"font_size", 48)
	title.add_theme_color_override(&"font_color", Color("ffd959"))
	top.add_child(title)
	_button(top, "Leave", closed.emit)

	var screen := Panel.new()
	screen.custom_minimum_size = screen_size
	screen.clip_contents = true
	screen.add_theme_stylebox_override(&"panel", _flat(Color("17110f"), Color("17110f"), 0))
	box.add_child(screen)
	var holder := SubViewportContainer.new()
	holder.stretch = true
	holder.stretch_shrink = PIXEL
	holder.size = screen_size
	holder.texture_filter = TEXTURE_FILTER_NEAREST
	holder.mouse_filter = MOUSE_FILTER_IGNORE
	screen.add_child(holder)
	_view.disable_3d = true
	_view.transparent_bg = true
	holder.add_child(_view)
	for label: Label in [_status, _message]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_color_override(&"font_color", TEXT)
		label.add_theme_color_override(&"font_outline_color", Color("17110f"))
		label.add_theme_constant_override(&"outline_size", 6)
		screen.add_child(label)
	_status.add_theme_font_size_override(&"font_size", 24)
	_status.set_anchors_and_offsets_preset(PRESET_TOP_WIDE, PRESET_MODE_MINSIZE, 16)
	_message.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_message.add_theme_font_size_override(&"font_size", 52)
	_message.set_anchors_and_offsets_preset(PRESET_FULL_RECT)

	var menu_box := _flat(Color("211a17"), Color("6b4f3b"), 3)
	menu_box.set_content_margin_all(24)
	_menu.add_theme_stylebox_override(&"panel", menu_box)
	_menu.size = Vector2(screen_size.x, 300)
	screen.add_child(_menu)
	_list.add_theme_constant_override(&"separation", 12)
	_menu.add_child(_list)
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
	_message.text = _game.message if _game else "Pick a game!"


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
	var heading := Label.new()
	heading.text = "Pick a game"
	heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_list.add_child(heading)
	for game in GAMES:
		var button := _button(_list, "%s      Best  %d%%" % [game.title, ArcadeGame.best(game.id)], _play.bind(game))
		button.focus_mode = FOCUS_ALL
		if _list.get_child_count() == 2:
			button.grab_focus()


func _play(game: Dictionary) -> void:
	_stop()
	_game = game.script.new()
	_view.add_child(_game)
	if _menu_down:
		_toggle_menu()


func _stop() -> void:
	if _game:
		_game.queue_free()
		_game = null


func _button(parent: Control, text: String, pressed: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = Vector2(144, 48)
	button.focus_mode = FOCUS_NONE
	button.pressed.connect(pressed)
	parent.add_child(button)
	return button


func _flat(color: Color, border: Color, width: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.border_color = border
	box.set_border_width_all(width)
	box.set_content_margin_all(width + 6 if width > 3 else 0)
	return box
