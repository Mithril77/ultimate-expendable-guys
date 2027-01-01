extends Control
## A red ring round the crosshair that unfills while a weapon reloads.

const RADIUS := 17.0
const WIDTH := 4.0
const COLOR := Color(0.9, 0.12, 0.1)

## How much of the reload is still to come, from 1 to 0.
var left := 0.0:
	set(value):
		if value != left:
			left = value
			queue_redraw()


func _draw() -> void:
	if left > 0.0:
		draw_arc(size / 2.0, RADIUS, -PI / 2.0, -PI / 2.0 + TAU * left, 48, COLOR, WIDTH, true)
