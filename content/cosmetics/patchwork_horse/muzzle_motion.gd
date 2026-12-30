extends Dangle
## Drives a small bend in the stuffed muzzle while its seam stays fixed to the hood.

@onready var _mesh := get_parent() as MeshInstance3D
@onready var _up := _mesh.find_blend_shape_by_name(&"muzzle_up")
@onready var _down := _mesh.find_blend_shape_by_name(&"muzzle_down")


func _process(delta: float) -> void:
	super._process(delta)
	var pitch := _angle / deg_to_rad(limits.y)
	_mesh.set_blend_shape_value(_up, maxf(-pitch, 0.0))
	_mesh.set_blend_shape_value(_down, maxf(pitch, 0.0))
