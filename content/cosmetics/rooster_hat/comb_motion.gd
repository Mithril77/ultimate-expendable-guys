extends Dangle
## Bends the stuffed comb where it can move, using the pendulum as an invisible driver.

@onready var _mesh := get_parent() as MeshInstance3D
@onready var _left := _mesh.find_blend_shape_by_name(&"comb_left")
@onready var _right := _mesh.find_blend_shape_by_name(&"comb_right")
@onready var _forward := _mesh.find_blend_shape_by_name(&"comb_forward")
@onready var _back := _mesh.find_blend_shape_by_name(&"comb_back")


func _process(delta: float) -> void:
	super._process(delta)
	var lean := clampf(_side / deg_to_rad(side_limits.y), -1.0, 1.0)
	var pitch := clampf(_angle / deg_to_rad(limits.y), -1.0, 1.0)
	var travel := maxf(1.0, absf(lean) + absf(pitch))
	_mesh.set_blend_shape_value(_left, maxf(-lean, 0.0) / travel)
	_mesh.set_blend_shape_value(_right, maxf(lean, 0.0) / travel)
	_mesh.set_blend_shape_value(_forward, maxf(-pitch, 0.0) / travel)
	_mesh.set_blend_shape_value(_back, maxf(pitch, 0.0) / travel)
