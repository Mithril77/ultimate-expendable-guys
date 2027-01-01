class_name TapeMenu
extends Control
## The lobby's tape player from up close: what is playing on its display, and below that the playlists to choose from.

signal closed

const PICTURE := preload("res://core/ui/theme/tape_player.png")
const FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")
## Where the picture has room for them. See tape_player() in tools/build_ui.py.
const DISPLAY := Rect2(36, 60, 738, 132)
const LIST := Rect2(180, 303, 450, 348)
const KEYS_TOP := 216.0
const KEY := Vector2(60, 66)
const LIT := Color("6fffe6")
const DIM := Color("1c5952")
const GLASS := Color("04100f")
const ROW := 72.0 ## Tall enough that the list runs off its display, so that it can be seen to scroll.
const SCROLL_SPEED := 90.0 ## Pixels per second.
const GAP := "     "
## Where the middle of each band's cassette lies beside the picture, and how far it is turned, in degrees.
const TAPES: Array[Vector3] = [Vector3(-116, 150, -8), Vector3(926, 190, 7), Vector3(-122, 348, 6), Vector3(930, 420, -9), Vector3(-112, 548, -4), Vector3(922, 610, 4)]

var music: Music

var _title := Label.new()
var _bar := Control.new()
var _rows: Array[Button] = []
var _play: Button
var _shown := ""
var _shown_since := 0


func _init() -> void:
	theme = preload("res://core/ui/theme/menu_theme.tres")
	texture_filter = TEXTURE_FILTER_NEAREST
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	visible = false


func _ready() -> void:
	var front := TextureRect.new()
	front.texture = PICTURE
	front.size = PICTURE.get_size()
	add_child(front)
	front.set_anchors_and_offsets_preset(PRESET_CENTER, PRESET_MODE_KEEP_SIZE)

	var display := _glass(front, DISPLAY)
	_title.add_theme_font_size_override(&"font_size", 48)
	_title.add_theme_color_override(&"font_color", LIT)
	_title.position = Vector2(18, 24)
	var clip := Control.new() # So that what scrolls stays off the display's edges.
	clip.position = Vector2(18, 0)
	clip.size = DISPLAY.size - Vector2(36, 0)
	clip.clip_contents = true
	display.add_child(clip)
	clip.add_child(_title)
	_bar.position = Vector2(18, 96)
	_bar.size = Vector2(DISPLAY.size.x - 36, 18)
	_bar.mouse_filter = MOUSE_FILTER_IGNORE
	_bar.draw.connect(_draw_bar)
	display.add_child(_bar)
	_mesh(display)

	var screen := _glass(front, LIST)
	var scroll := ScrollContainer.new()
	scroll.position = Vector2(12, 12)
	scroll.size = LIST.size - Vector2(24, 24)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var track := scroll.get_v_scroll_bar()
	track.custom_minimum_size.x = 12
	track.add_theme_stylebox_override(&"scroll", _flat(DIM))
	for look: StringName in [&"grabber", &"grabber_highlight", &"grabber_pressed"]:
		track.add_theme_stylebox_override(look, _flat(LIT))
	screen.add_child(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = SIZE_EXPAND_FILL
	list.add_theme_constant_override(&"separation", 0)
	var beside := MarginContainer.new() # Keeps a lit row apart from the scroll bar, which lies over the list.
	beside.size_flags_horizontal = SIZE_EXPAND_FILL
	beside.add_theme_constant_override(&"margin_right", 21)
	scroll.add_child(beside)
	beside.add_child(list)
	var names := Music.playlists()
	for i in names.size():
		var row := Button.new()
		row.text = names[i].to_upper()
		row.alignment = HORIZONTAL_ALIGNMENT_LEFT
		row.focus_mode = FOCUS_NONE
		row.custom_minimum_size.y = ROW
		row.add_theme_font_size_override(&"font_size", 48)
		row.add_theme_constant_override(&"outline_size", 0)
		row.pressed.connect(func() -> void: music.choose(i))
		list.add_child(row)
		_rows.append(row)
	_mesh(screen)

	_play = _key(front, 180, "", func() -> void: music.choose(music.last_playlist))
	_play.draw.connect(func() -> void: _play.draw_colored_polygon([Vector2(21, 18), Vector2(42, 30), Vector2(21, 42)], LIT if music.playlist != Music.STOPPED else Color("ded1b8")))
	var stop := _key(front, 246, "", func() -> void: music.choose(Music.STOPPED))
	stop.draw.connect(func() -> void: stop.draw_rect(Rect2(21, 21, 18, 18), Color("ded1b8")))
	_key(front, 504, "Leave", closed.emit).size.x = 126
	for i in range(1, names.size()):
		_cassette(front, names[i], TAPES[(i - 1) % TAPES.size()])


func _process(_delta: float) -> void:
	if not visible:
		return
	var text := music.now_playing()
	if text != _shown:
		_shown = text
		_shown_since = Time.get_ticks_msec()
	var room := DISPLAY.size.x - 36
	if FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 48).x > room:
		_title.text = text + GAP + text
		var lap := FONT.get_string_size(text + GAP, HORIZONTAL_ALIGNMENT_LEFT, -1, 48).x
		_title.position.x = -snappedf(fmod((Time.get_ticks_msec() - _shown_since) / 1000.0 * SCROLL_SPEED, lap), 3.0)
	else:
		_title.text = text
		_title.position.x = 0.0
	_title.position.y = 24
	_bar.queue_redraw()
	_play.queue_redraw()
	for i in _rows.size():
		_light(_rows[i], i == music.playlist)


## The bar is a row of little blocks, lit up to where the track is.
func _draw_bar() -> void:
	var blocks := int(_bar.size.x / 9.0)
	for i in blocks:
		_bar.draw_rect(Rect2(i * 9.0, 0, 6, _bar.size.y), LIT if music.progress() * blocks > i else DIM)


## The playlist that is on is lit up whole.
func _light(row: Button, on: bool) -> void:
	if row.get_meta(&"on", null) == on:
		return
	row.set_meta(&"on", on)
	for look: StringName in [&"normal", &"hover", &"pressed", &"hover_pressed", &"focus"]:
		var box := _flat(LIT if on else DIM if look != &"normal" else Color.TRANSPARENT)
		box.content_margin_left = 12
		row.add_theme_stylebox_override(look, box)
	for look: StringName in [&"font_color", &"font_hover_color", &"font_pressed_color", &"font_hover_pressed_color", &"font_focus_color"]:
		row.add_theme_color_override(look, GLASS if on else LIT)


## Painted by cassette() in tools/build_ui.py. A band without one goes without.
func _cassette(front: Control, band: String, where: Vector3) -> void:
	var file := "res://core/ui/theme/tape_%s.png" % band.to_snake_case()
	if not ResourceLoader.exists(file):
		return
	var tape := TextureRect.new()
	tape.texture = load(file)
	tape.size = tape.texture.get_size()
	tape.position = Vector2(where.x, where.y) - tape.size / 2.0
	tape.pivot_offset = tape.size / 2.0
	tape.rotation_degrees = where.z
	tape.mouse_filter = MOUSE_FILTER_IGNORE
	front.add_child(tape)
	var label := Label.new()
	label.text = band.to_upper()
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override(&"font_size", 24)
	label.add_theme_color_override(&"font_color", Color("17110f"))
	label.position = Vector2(12, 12)
	label.size = Vector2(174, 30)
	tape.add_child(label)


func _glass(front: Control, where: Rect2) -> Control:
	var glass := ColorRect.new()
	glass.color = GLASS
	glass.position = where.position
	glass.size = where.size
	front.add_child(glass)
	return glass


## The fine wires over a display, which cut what it shows into dots.
func _mesh(glass: Control) -> void:
	var mesh := ColorRect.new()
	mesh.size = glass.size
	mesh.mouse_filter = MOUSE_FILTER_IGNORE
	mesh.material = ShaderMaterial.new()
	mesh.material.shader = preload("res://core/ui/vfd.gdshader")
	mesh.material.set_shader_parameter(&"pixels", glass.size)
	glass.add_child(mesh)


func _key(front: Control, left: float, text: String, pressed: Callable) -> Button:
	var key := Button.new()
	key.text = text
	key.focus_mode = FOCUS_NONE
	key.position = Vector2(left, KEYS_TOP)
	key.size = KEY
	for look: Array in [[&"normal", "tape_key"], [&"hover", "tape_key_hover"], [&"pressed", "tape_key_pressed"], [&"hover_pressed", "tape_key_pressed"]]:
		var box := StyleBoxTexture.new()
		box.texture = load("res://core/ui/theme/%s.png" % look[1])
		box.set_texture_margin_all(9)
		key.add_theme_stylebox_override(look[0], box)
	key.pressed.connect(pressed)
	front.add_child(key)
	return key


func _flat(color: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	return box
