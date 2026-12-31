@tool
extends "res://content/maps/frostfall_surf/glacier.gd"
## The same mountains, round a longer and wider course.


func _init() -> void:
	fins_at = 38.0
	terraces = [
		[Vector3(0, 40, 156), Vector2(12, 16)], # The start, no wider than the tower on it, so nobody can walk round that
		[Vector3(0, 20, 0), Vector2(24, 16)],
		[Vector3(0, 0, -162), Vector2(16, 20)], # The finish
	]
	plateaus = [
		Vector3(-8, 36, 132),
		Vector3(24, 32, 116),
		Vector3(0, 30, 100),
		Vector3(20, 28, 84),
		Vector3(-20, 26, 68),
		Vector3(0, 24, 52),
		Vector3(-24, 22, 36),
		Vector3(12, 22, 20),
		Vector3(-8, 16, -24),
		Vector3(24, 14, -40),
		Vector3(0, 12, -56),
		Vector3(20, 8, -72),
		Vector3(-20, 8, -88),
		Vector3(0, 4, -104),
		Vector3(-24, 4, -120),
		Vector3(8, 2, -136),
	]


func _mountains() -> void:
	for i in 40:
		var angle := TAU * i / 40
		_peak(Vector3(170 * cos(angle), -32, 300 * sin(angle) - 11), _rng.randf_range(43, 74), _rng.randf_range(80, 150))
	for side: int in [-1, 1]:
		for i in 14:
			var z := 190.0 - i * 29 + _rng.randf_range(-7, 7)
			var width := _rng.randf_range(26, 45)
			_peak(Vector3(side * (width + _rng.randf_range(37, 49)), -32, z), width, 56 + z * 0.15 + _rng.randf_range(0, 45))
	_peak(Vector3(-9, -32, 220), 46, 125)
	_peak(Vector3(7, -32, -250), 47, 88)
	_peak(Vector3(-24, -32, -206), 21, 50)
	_peak(Vector3(22, -32, -208), 18, 46)


func _flight_limits() -> void:
	# The builder's platform is inside them too, because they also stop bullets.
	var limits := StaticBody3D.new()
	limits.name = "FlightLimits"
	limits.collision_mask = 0
	add_child(limits)
	for side: int in [-1, 1]:
		_barrier(limits, Vector3(side * 35, 31, -11), Vector3(2, 94, 368))
		_barrier(limits, Vector3(0, 31, -11 + side * 183), Vector3(68, 94, 2))
	_barrier(limits, Vector3(0, 79, -11), Vector3(72, 2, 368))
