extends MeshInstance3D
## Falling snow, as one mesh that snowfall.gdshader moves. Only for show.

const FLAKES := 1600


func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		return
	var random := RandomNumberGenerator.new()
	random.seed = 7
	var seeds := PackedVector3Array()
	var corners := PackedVector2Array()
	for i in FLAKES:
		var spot := Vector3(random.randf(), random.randf(), random.randf())
		for corner: Vector2 in [Vector2.ZERO, Vector2.RIGHT, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.DOWN]:
			seeds.append(spot)
			corners.append(corner)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = seeds
	arrays[Mesh.ARRAY_TEX_UV] = corners
	var flakes := ArrayMesh.new()
	flakes.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	flakes.custom_aabb = AABB(Vector3.ONE * -500.0, Vector3.ONE * 1000.0) # It is always round the camera.
	mesh = flakes
