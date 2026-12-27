extends Control
## Four short strokes round the crosshair, for a moment after the local player hits someone. As see-through as the crosshair, its parent.

const SECONDS := 0.25
const NEAR := 7.0 ## Pixels from the middle.
const FAR := 15.0
const POP := 5.0 ## How much further out they start.

var _left := 0.0


func _ready() -> void:
	set_process(false)


func flash() -> void:
	_left = SECONDS
	set_process(true)
	queue_redraw()


func _process(delta: float) -> void:
	_left -= delta
	set_process(_left > 0.0)
	queue_redraw()


func _draw() -> void:
	if _left <= 0.0:
		return
	var share := _left / SECONDS
	var out := POP * maxf(share * 3.0 - 2.0, 0.0)
	var shown := minf(share * 2.0, 1.0)
	for way: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
		var along := way.normalized()
		var from := size / 2.0 + along * (NEAR + out)
		var to := size / 2.0 + along * (FAR + out)
		draw_line(from, to, Color(1, 1, 1, shown), 3.0)
