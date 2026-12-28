class_name PropPicker
extends PanelContainer
## The pick phase in modes with `pick_any`: a scrolling list of every prop, instead of the dice tray.

const TILE := Vector2(148, 148)

var game: Match

@onready var _grid: GridContainer = $Scroll/Grid


func setup(for_match: Match) -> void:
	game = for_match
	game.changed.connect(_refresh)


func _refresh() -> void:
	var me := game.local_player_data()
	visible = game.state.rules.pick_any and game.state.can_pick() and not me.is_empty() and me.prop == &"" and not me.placed
	if visible and _grid.get_child_count() == 0:
		for i in game.state.offers.size():
			_add_tile(i, Registry.props[game.state.offers[i].id])


func _add_tile(index: int, def: PropDef) -> void:
	var button := Button.new()
	button.theme_type_variation = &"SmallButton"
	button.custom_minimum_size = TILE
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(func() -> void:
		Sfx.play_flat(&"tray_grab")
		game.request_pick(index))
	_grid.add_child(button)
	var icon := PropIcon.new()
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(icon)
	icon.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 8)
	icon.offset_bottom = -44.0
	icon.show_prop(def.id)
	var label := Label.new()
	label.text = def.display_name
	label.modulate = PropDef.RARITY_COLORS[def.rarity]
	label.add_theme_font_size_override(&"font_size", 14)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.autowrap_mode = TextServer.AUTOWRAP_WORD
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	button.add_child(label)
	label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	label.offset_left = 4.0
	label.offset_right = -4.0
	label.offset_top = -46.0
	label.offset_bottom = -4.0
