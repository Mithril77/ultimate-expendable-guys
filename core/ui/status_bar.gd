extends HBoxContainer
## The icons and names of the statuses the local player has.

const FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")

const ICON_SIZE := 32.0

var _shown: Array = []


## `statuses` as in MatchState.players.
func follow(statuses: Dictionary) -> void:
	if _shown == statuses.keys():
		return
	_shown = statuses.keys()
	for child in get_children():
		child.queue_free()
	for id: StringName in _shown:
		var def: StatusDef = Registry.statuses[id]
		var icon := TextureRect.new()
		icon.texture = def.icon
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.custom_minimum_size = Vector2.ONE * ICON_SIZE
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		var title := Label.new()
		title.add_theme_font_override(&"font", FONT)
		title.text = def.display_name
		title.modulate = def.color
		title.add_theme_constant_override(&"outline_size", 8)
		title.add_theme_color_override(&"font_outline_color", Color.BLACK)
		title.add_theme_font_size_override(&"font_size", 24)
		for part: Control in [icon, title]:
			part.mouse_filter = Control.MOUSE_FILTER_IGNORE
			add_child(part)
