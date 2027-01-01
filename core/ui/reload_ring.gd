extends Control
## A ring round the crosshair: a red one that unfills while a weapon reloads, or a white one that fills while an attack is charged.

const RADIUS := 17.0
const WIDTH := 4.0
const COLOR := Color(0.9, 0.12, 0.1)
const CHARGE_COLOR := Color.WHITE

## How much of the reload is still to come, from 1 to 0.
var left := 0.0:
	set(value):
		if value != left:
			left = value
			queue_redraw()
## How far the attack is charged, from 0 to 1.
var charge := 0.0:
	set(value):
		if value != charge:
			charge = value
			queue_redraw()


func _draw() -> void:
	var share := left if left > 0.0 else charge
	if share > 0.0:
		draw_arc(size / 2.0, RADIUS, -PI / 2.0, -PI / 2.0 + TAU * share, 48, COLOR if left > 0.0 else CHARGE_COLOR, WIDTH, true)
