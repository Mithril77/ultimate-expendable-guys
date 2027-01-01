class_name KillFeed
extends VBoxContainer
## Who just died, down the left side: who did it, if anyone, a picture of what did it, and who it was.

const SHOWN_SECONDS := 5.0
const FADE_SECONDS := 0.5
const MOST := 5
const ICON_SIZE := 48.0
const FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")
## For what has no picture of its own.
const STAND_INS: Dictionary[StringName, StringName] = {&"rat": &"rat_box"}
## For falls and the like, that no item or prop did.
const SKULL := [
	"..#####..",
	".#######.",
	"#########",
	"#..###..#",
	"#..###..#",
	"####.####",
	".#######.",
	"..#.#.#..",
]

static var _skull: ImageTexture


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	position.x = 16.0


func add(who: String, cause: StringName, by := "") -> void:
	var row := HBoxContainer.new()
	row.size_flags_horizontal = SIZE_SHRINK_BEGIN
	row.mouse_filter = MOUSE_FILTER_IGNORE
	row.add_theme_constant_override(&"separation", 8)
	if by != "":
		row.add_child(_name(by))
	row.add_child(_picture(cause))
	row.add_child(_name(who))
	add_child(row)
	if get_child_count() > MOST:
		var oldest := get_child(0)
		remove_child(oldest)
		oldest.queue_free()
	var tween := row.create_tween()
	tween.tween_interval(SHOWN_SECONDS)
	tween.tween_property(row, ^"modulate:a", 0.0, FADE_SECONDS)
	tween.tween_callback(row.queue_free)


func _name(text: String) -> Label:
	var title := Label.new()
	title.text = text
	title.add_theme_font_override(&"font", FONT)
	title.add_theme_font_size_override(&"font_size", 28)
	title.add_theme_color_override(&"font_outline_color", Color.BLACK)
	title.add_theme_constant_override(&"outline_size", 8)
	return title


func _picture(cause: StringName) -> TextureRect:
	var id: StringName = STAND_INS.get(cause, cause)
	var item: ItemDef = Registry.items.get(id)
	var picture: TextureRect
	if item and item.icon:
		picture = TextureRect.new()
		picture.texture = item.icon
	elif Registry.props.has(id):
		var prop := PropIcon.new()
		prop.show_prop(id)
		picture = prop
	else:
		picture = TextureRect.new()
		picture.texture = Registry.statuses[id].icon if Registry.statuses.has(id) else _skull_texture()
		picture.texture_filter = TEXTURE_FILTER_NEAREST
	picture.custom_minimum_size = Vector2.ONE * ICON_SIZE
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.mouse_filter = MOUSE_FILTER_IGNORE
	return picture


static func _skull_texture() -> ImageTexture:
	if _skull == null:
		var image := Image.create_empty(SKULL[0].length() + 2, SKULL.size() + 2, false, Image.FORMAT_RGBA8)
		for y in SKULL.size():
			for x in SKULL[y].length():
				if SKULL[y][x] == "#":
					image.set_pixel(x + 1, y + 1, Color("e8e0d0"))
		_skull = ImageTexture.create_from_image(image)
	return _skull
