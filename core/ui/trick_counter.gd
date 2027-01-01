class_name TrickCounter
extends VBoxContainer
## The local player's trick points in a race, right under their place, and under that what the last landing added. Only for show.

const POP_SECONDS := 0.35
const SHOW_SECONDS := 2.0
const GOLD := Color("ffd959")

var _total := _line(Color.WHITE)
var _gain := _line(GOLD)
var _shown := 0
var _tween: Tween


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	add_theme_constant_override(&"separation", 0)
	set_anchors_and_offsets_preset(PRESET_TOP_WIDE)
	_gain.modulate.a = 0.0


## Call every frame with the local player's data, or with nothing when there is no race to show.
func follow(me: Dictionary) -> void:
	visible = not me.is_empty()
	if not visible:
		_shown = 0
		_gain.modulate.a = 0.0
		return
	if me.tricks > _shown:
		_pop("+%d  %s" % [me.tricks - _shown, me.trick])
	elif me.tricks < _shown:
		_gain.modulate.a = 0.0
	_shown = me.tricks
	_total.text = "Tricks  %d" % _shown


func _pop(text: String) -> void:
	_gain.text = text
	_gain.pivot_offset = Vector2(size.x, _gain.get_minimum_size().y) / 2.0
	_gain.scale = Vector2.ONE * 0.5
	_gain.modulate.a = 1.0
	Sfx.play_flat(&"score_block")
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_gain, ^"scale", Vector2.ONE, POP_SECONDS).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.tween_interval(SHOW_SECONDS)
	_tween.tween_property(_gain, ^"modulate:a", 0.0, POP_SECONDS)


func _line(color: Color) -> Label:
	var label := Label.new()
	label.mouse_filter = MOUSE_FILTER_IGNORE
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_override(&"font", preload("res://core/ui/theme/fonts/jersey_15.ttf"))
	label.add_theme_font_size_override(&"font_size", 24)
	label.add_theme_color_override(&"font_color", color)
	label.add_theme_color_override(&"font_outline_color", Color.BLACK)
	label.add_theme_constant_override(&"outline_size", 8)
	add_child(label)
	return label
