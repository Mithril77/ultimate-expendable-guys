class_name AchievementPopups
extends VBoxContainer
## Says for a moment, at the top of the screen, what was just achieved. Several at once stack up.

const SHOW_SECONDS := 5.0
const GOLD := Color("ffd959")


func _init() -> void:
	theme = preload("res://core/ui/theme/menu_theme.tres")
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override(&"separation", 6)
	set_anchors_and_offsets_preset(PRESET_CENTER_TOP)
	grow_horizontal = GROW_DIRECTION_BOTH
	offset_top = 96.0 # Below the headline.


func pop(achievement: StringName) -> void:
	var panel := PanelContainer.new()
	panel.mouse_filter = MOUSE_FILTER_IGNORE
	panel.custom_minimum_size.x = 300
	panel.size_flags_horizontal = SIZE_SHRINK_CENTER
	var box := StyleBoxFlat.new()
	box.bg_color = Color("211a17")
	box.border_color = Color("6b4f3b")
	box.set_border_width_all(3)
	box.set_content_margin_all(6)
	panel.add_theme_stylebox_override(&"panel", box)
	var words := VBoxContainer.new()
	words.mouse_filter = MOUSE_FILTER_IGNORE
	words.add_theme_constant_override(&"separation", -2)
	panel.add_child(words)
	_line(words, "Achievement unlocked!", 14, GOLD)
	_line(words, Collection.ACHIEVEMENTS[achievement].title, 24, Color("fff5db"))
	if Collection.rewards(achievement) != "":
		_line(words, "Unlocked: %s" % Collection.rewards(achievement), 20, Color("ded1b8"))
	add_child(panel)
	panel.modulate.a = 0.0
	var tween := panel.create_tween()
	tween.tween_property(panel, ^"modulate:a", 1.0, 0.35)
	tween.tween_interval(SHOW_SECONDS)
	tween.tween_property(panel, ^"modulate:a", 0.0, 0.35)
	tween.tween_callback(panel.queue_free)


func _line(parent: Control, text: String, font_size: int, color: Color) -> void:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override(&"font_size", font_size)
	label.add_theme_color_override(&"font_color", color)
	parent.add_child(label)
