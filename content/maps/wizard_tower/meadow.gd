@tool
extends "res://content/maps/farm/field.gd"
## Everything round the tower that nobody can touch: grass, flowers, the bushes at the edge, and the forest.

const MEADOW := 20.0 ## From the middle to each edge, where the invisible walls are.
const PATH := 1.8 ## Half as wide as the way to the door is kept clear.
const FLOWERS := {
	preload("res://content/maps/wizard_tower/bloom_white.obj"): preload("res://content/maps/wizard_tower/bloom_white.png"),
	preload("res://content/maps/wizard_tower/bloom_violet.obj"): preload("res://content/maps/wizard_tower/bloom_violet.png"),
	preload("res://content/maps/wizard_tower/bloom_gold.obj"): preload("res://content/maps/wizard_tower/bloom_gold.png"),
}


func _ready() -> void:
	_rng.seed = 11
	_plant_meadow()
	_plant_edge()
	_plant_forest()


func _plant_meadow() -> void:
	var grass: Array[Transform3D] = []
	for i in 1500:
		var at := _somewhere()
		if _is_open(at):
			grass.append(_somehow(at, 0.7, 1.5))
	_scatter(preload("res://content/maps/farm/grass.obj"), _textured(preload("res://content/maps/farm/grass.png")), grass, false)
	for mesh: Mesh in FLOWERS:
		var spots: Array[Transform3D] = []
		for patch in 9: # They grow in patches.
			var middle := _somewhere()
			for i in 9:
				var at := middle + Vector3(_rng.randfn(0.0, 1.3), 0, _rng.randfn(0.0, 1.3))
				if _is_open(at):
					spots.append(_somehow(at, 0.8, 1.3))
		_scatter(mesh, _textured(FLOWERS[mesh]), spots, false)


func _plant_edge() -> void:
	var bushes: Array[Transform3D] = []
	for side in 4:
		var along := -MEADOW - 1.5
		while along < MEADOW + 1.5:
			var size := _rng.randf_range(1.2, 2.0)
			# All of it stays outside, so that nobody is stopped by thin air or stands in a bush.
			var at := Vector3(along, size * 0.25, MEADOW + size * 1.05).rotated(Vector3.UP, side * PI / 2.0)
			bushes.append(Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(size, size * _rng.randf_range(0.7, 1.0), size)), at))
			along += size * 1.25
	_scatter(PUFF, _leafy(-0.5, 3.0, 0.04), bushes, true)


func _plant_forest() -> void:
	var trunks: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	for i in 190:
		var way := _rng.randf() * TAU
		var at := Vector3(cos(way), 0, sin(way)) * (28.0 + 42.0 * sqrt(_rng.randf()))
		if maxf(absf(at.x), absf(at.z)) < MEADOW + 6.5:
			continue
		var size := _rng.randf_range(1.2, 2.1)
		trunks.append(Transform3D(Basis(Vector3.UP, way).scaled(Vector3.ONE * size), at))
		for k in 5:
			var out := Vector3(1.5, 0, 0).rotated(Vector3.UP, k * TAU / 4.0 + way) if k < 4 else Vector3.UP * 1.5
			leaves.append(_somehow(at + (out + Vector3.UP * (4.4 + _rng.randf())) * size, 1.6 * size, 2.2 * size))
	_scatter(preload("res://content/maps/farm/trunk.obj"), _textured(preload("res://content/maps/farm/trunk.png")), trunks, true)
	_scatter(PUFF, _leafy(0.0, 17.0, 0.12), leaves, true)
	# Further off only the treetops can be seen, mostly from high up on the tower.
	var tops: Array[Transform3D] = []
	for i in 1100:
		var way := _rng.randf() * TAU
		var far := 66.0 + 150.0 * sqrt(_rng.randf())
		tops.append(_somehow(Vector3(cos(way) * far, _rng.randf_range(4.0, 8.0), sin(way) * far), 4.5, 8.0))
	_scatter(PUFF, _leafy(0.0, 18.0, 0.0), tops, false)
	var hills: Array[Transform3D] = []
	for i in 40:
		var way := i * TAU / 40.0
		var size := Vector3(_rng.randf_range(45, 75), _rng.randf_range(22, 58), _rng.randf_range(45, 75))
		hills.append(Transform3D(Basis.from_scale(size), Vector3(cos(way), 0, sin(way)) * _rng.randf_range(240, 300)))
	_scatter(PUFF, _leafy(-10.0, 80.0, 0.0), hills, false)


func _somewhere() -> Vector3:
	return Vector3(_rng.randf_range(-MEADOW, MEADOW), 0, _rng.randf_range(-MEADOW, MEADOW))


## True in the meadow, clear of the tower, the start and the path between them.
func _is_open(at: Vector3) -> bool:
	var x := absf(at.x)
	var z := absf(at.z)
	return maxf(x, z) < MEADOW and (maxf(x, z) > 9.6 or x + z > 14.3) and not (x < PATH and at.z > 0.0) \
			and Vector2(at.x - 2.0, at.z - 14.0).length() > 2.3
