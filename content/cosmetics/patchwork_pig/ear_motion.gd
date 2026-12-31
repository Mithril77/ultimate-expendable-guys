extends Dangle
## Bends one soft ear of an animal hat, using the pendulum as an invisible driver. The ear trails behind and hangs over.

@export var ear := "r" ## Whose shapes it uses: r or l.

@onready var _mesh := get_parent() as MeshInstance3D
@onready var _forward := _mesh.find_blend_shape_by_name("ear_%s_forward" % ear)
@onready var _back := _mesh.find_blend_shape_by_name("ear_%s_back" % ear)
@onready var _left := _mesh.find_blend_shape_by_name("ear_%s_left" % ear)
@onready var _right := _mesh.find_blend_shape_by_name("ear_%s_right" % ear)


func _process(delta: float) -> void:
	super._process(delta)
	var pitch := _angle / deg_to_rad(limits.y)
	var lean := _side / deg_to_rad(side_limits.y)
	var travel := maxf(1.0, absf(lean) + absf(pitch))
	_mesh.set_blend_shape_value(_forward, maxf(pitch, 0.0) / travel)
	_mesh.set_blend_shape_value(_back, maxf(-pitch, 0.0) / travel)
	_mesh.set_blend_shape_value(_left, maxf(-lean, 0.0) / travel)
	_mesh.set_blend_shape_value(_right, maxf(lean, 0.0) / travel)
