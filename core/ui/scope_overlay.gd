extends Control
## Procedural sniper/hunting scope reticle and dark lens mask.


func _draw() -> void:
	var center := size * 0.5
	var radius := minf(size.x, size.y) * 0.42
	# Solid black surround outside the circular scope aperture.
	var steps := 64
	var outer := maxf(size.x, size.y)
	for i in steps:
		var a0 := TAU * i / steps
		var a1 := TAU * (i + 1) / steps
		var d0 := Vector2(cos(a0), sin(a0))
		var d1 := Vector2(cos(a1), sin(a1))
		draw_colored_polygon(PackedVector2Array([
			center + d0 * radius,
			center + d1 * radius,
			center + d1 * outer,
			center + d0 * outer,
		]), Color(0, 0, 0, 0.96))
	# Crisp dark rim around the lens.
	draw_arc(center, radius, 0.0, TAU, steps, Color(0.05, 0.05, 0.05, 1.0), 4.0, true)
	# Crosshair lines.
	var line_col := Color(0.05, 0.05, 0.05, 0.9)
	draw_line(center + Vector2(-radius, 0), center + Vector2(radius, 0), line_col, 1.5, true)
	draw_line(center + Vector2(0, -radius), center + Vector2(0, radius), line_col, 1.5, true)
	# Mil-dot range ticks along each arm.
	for k in range(1, 4):
		var d := radius * 0.18 * k
		var tick := 6.0 if k == 2 else 4.0
		draw_line(center + Vector2(d, -tick), center + Vector2(d, tick), line_col, 1.5, true)
		draw_line(center + Vector2(-d, -tick), center + Vector2(-d, tick), line_col, 1.5, true)
		draw_line(center + Vector2(-tick, d), center + Vector2(tick, d), line_col, 1.5, true)
		draw_line(center + Vector2(-tick, -d), center + Vector2(tick, -d), line_col, 1.5, true)
	# Small red center aim dot.
	draw_circle(center, 2.5, Color(0.95, 0.18, 0.15, 0.95))
