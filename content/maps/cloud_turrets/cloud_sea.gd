@tool
extends MultiMeshInstance3D
## Piles up low-poly puffs into a sea of clouds, small ones near the map and bigger ones further out.

const PUFFS := 1100
const TOP := -14.0 ## Where the middles of the puffs lie, roughly.
const RADIUS := 300.0


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var puffs := MultiMesh.new()
	puffs.transform_format = MultiMesh.TRANSFORM_3D
	puffs.mesh = preload("res://content/maps/cloud_turrets/puff.obj")
	puffs.instance_count = PUFFS
	for i in PUFFS:
		# A sunflower spiral covers the disc evenly; the power packs it tighter in the middle.
		var far := RADIUS * pow((i + 0.5) / PUFFS, 0.75)
		var size := (2.6 + far * 0.055) * rng.randf_range(0.8, 1.7)
		if far > 60.0 and rng.randf() < 0.12:
			size *= 2.0 # Taller banks, well clear of the bridge.
		var way := i * 2.39996
		var at := Vector3(cos(way) * far, TOP - size * 0.25 + rng.randf_range(-1.0, 0.6), sin(way) * far)
		var stretch := Vector3(rng.randf_range(1.0, 1.5), rng.randf_range(0.6, 0.85), rng.randf_range(1.0, 1.5)) * size
		puffs.set_instance_transform(i, Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(stretch), at))
	multimesh = puffs
