extends BaseButton
## A round button on the front of the arcade machine, with what it does beside it.

const Front := preload("res://core/ui/arcade/arcade_front.gd")
const LABEL_SIZE := 24

var label := ""
var color := Color.WHITE


func _init() -> void:
	focus_mode = FOCUS_NONE
	size = Vector2(162, 66)


func _draw() -> void: # Again by itself whenever it is pressed or under the mouse.
	var down := get_draw_mode() in [DRAW_PRESSED, DRAW_HOVER_PRESSED]
	Front.round_button(self, Vector2(39, 36), color.lightened(0.2) if is_hovered() else color, down)
	draw_string(Front.FONT, Vector2(87, 42), label, HORIZONTAL_ALIGNMENT_LEFT, -1, LABEL_SIZE, Color("fff5db") if is_hovered() else Front.CREAM)
