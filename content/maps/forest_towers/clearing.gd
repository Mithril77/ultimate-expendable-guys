@tool
extends "res://content/maps/farm/field.gd"
## The clearing round the towers: a ring of fence that nobody can climb, grass, and the forest outside.

const MIDDLE := Vector3(2, 0, 2)
const FENCE := 48.0 ## Radius of the fence round the middle.


func _ready() -> void:
	_rng.seed = 23
	_plant_ring()
	_plant_grass()
	_plant_woods()


func _plant_ring() -> void:
	var count := ceili(TAU * FENCE / 4.0)
	var spots: Array[Transform3D] = []
	var walls := StaticBody3D.new()
	walls.collision_mask = 0
	for i in count:
		var way := i * TAU / count
		var at := MIDDLE + Vector3(cos(way), 0, sin(way)) * FENCE
		var basis := Basis(Vector3.UP, -way - PI / 2.0)
		spots.append(Transform3D(basis, at))
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(4.2, 120.0, 0.4)
		shape.shape = box
		shape.transform = Transform3D(basis, at + Vector3.UP * 60.0)
		walls.add_child(shape)
	_scatter(preload("res://content/maps/farm/fence.obj"), _textured(preload("res://content/maps/farm/fence.png")), spots, true)
	if not Engine.is_editor_hint():
		add_child(walls)


func _plant_grass() -> void:
	var grass: Array[Transform3D] = []
	for i in 2500:
		var way := _rng.randf() * TAU
		grass.append(_somehow(MIDDLE + Vector3(cos(way), 0, sin(way)) * FENCE * sqrt(_rng.randf()), 0.7, 1.5))
	_scatter(preload("res://content/maps/farm/grass.obj"), _textured(preload("res://content/maps/farm/grass.png")), grass, false)


func _plant_woods() -> void:
	var trunks: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	for i in 260:
		var way := _rng.randf() * TAU
		var at := MIDDLE + Vector3(cos(way), 0, sin(way)) * (FENCE + 5.0 + 40.0 * sqrt(_rng.randf()))
		var size := _rng.randf_range(1.6, 2.6)
		trunks.append(Transform3D(Basis(Vector3.UP, way).scaled(Vector3.ONE * size), at))
		for k in 5:
			var out := Vector3(1.5, 0, 0).rotated(Vector3.UP, k * TAU / 4.0 + way) if k < 4 else Vector3.UP * 1.5
			leaves.append(_somehow(at + (out + Vector3.UP * (4.4 + _rng.randf())) * size, 1.6 * size, 2.2 * size))
	_scatter(preload("res://content/maps/farm/trunk.obj"), _textured(preload("res://content/maps/farm/trunk.png")), trunks, true)
	_scatter(PUFF, _leafy(0.0, 22.0, 0.12), leaves, true)
	# Further off only the treetops show, mostly from up on the towers.
	var tops: Array[Transform3D] = []
	for i in 1400:
		var way := _rng.randf() * TAU
		var far := 90.0 + 150.0 * sqrt(_rng.randf())
		tops.append(_somehow(MIDDLE + Vector3(cos(way) * far, _rng.randf_range(6.0, 12.0), sin(way) * far), 5.5, 9.0))
	_scatter(PUFF, _leafy(0.0, 22.0, 0.0), tops, false)
	var hills: Array[Transform3D] = []
	for i in 40:
		var way := i * TAU / 40.0
		var size := Vector3(_rng.randf_range(45, 75), _rng.randf_range(30, 70), _rng.randf_range(45, 75))
		hills.append(Transform3D(Basis.from_scale(size), Vector3(cos(way), 0, sin(way)) * _rng.randf_range(260, 320)))
	_scatter(PUFF, _leafy(-10.0, 90.0, 0.0), hills, false)
