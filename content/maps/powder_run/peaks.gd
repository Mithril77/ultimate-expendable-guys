extends "res://content/maps/frostfall_surf/glacier.gd"
## Frostbite Run's mountains, on both sides of a longer hill.


func _ready() -> void:
	_rng.seed = 41
	for look in LOOKS:
		_surfaces.append(SurfaceTool.new())
		_surfaces[-1].begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: int in [-1, 1]:
		for i in 13:
			var z := 90.0 - i * 60.0 + _rng.randf_range(-12, 12)
			var wide := _rng.randf_range(48, 80)
			_peak(Vector3(side * (wide + _rng.randf_range(75, 105)), 60.0 - i * 10.0, z), wide, _rng.randf_range(70, 140))
	for x: float in [-130.0, -45.0, 50.0, 140.0]:
		_peak(Vector3(x, -40, -760 + absf(x) * 0.5), 80, _rng.randf_range(80, 130))
		_peak(Vector3(x, 50, 190 - absf(x) * 0.4), 75, _rng.randf_range(80, 120))
	var built := ArrayMesh.new()
	for i in LOOKS.size():
		_surfaces[i].set_material(_material(LOOKS[i][0], true))
		_surfaces[i].commit(built)
	mesh = built


## Nobody gets this far.
func _is_in_reach(_faces: PackedVector3Array) -> bool:
	return false
