extends TextureRect
## The local player's health. The textures come from tools/build_ui.py.

const LOW := 0.2 ## At this share or less, the bar turns red.
const PIXEL := 3 ## Screen pixels per painted pixel.
const INSIDE := Vector2(9, 9) ## Where the fill starts in the frame.
const FILL := preload("res://core/ui/theme/health_fill.png")
const FILL_LOW := preload("res://core/ui/theme/health_fill_low.png")

var _share := 1.0


func follow(health: int, max_health: int) -> void:
	$Number.text = str(health)
	var share := clampf(float(health) / max_health, 0.0, 1.0)
	if share != _share:
		_share = share
		queue_redraw()


func _draw() -> void:
	var fill := FILL_LOW if _share <= LOW else FILL
	var filled := Vector2(ceilf(fill.get_width() * _share / PIXEL) * PIXEL, fill.get_height())
	draw_texture_rect_region(fill, Rect2(INSIDE, filled), Rect2(Vector2.ZERO, filled))
