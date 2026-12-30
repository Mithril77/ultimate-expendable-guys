extends TestSuite

const Surf := preload("res://content/maps/frostfall_surf/surf_movement.gd")
const Map := preload("res://content/maps/frostfall_surf/frostfall_surf.tscn")
const STEP := 1.0 / 30.0


func test_surf_accelerates_from_rest_and_respects_speed_limit() -> void:
	var surf := Surf.new()
	var normal := Vector3(5.0 / 12.0, 1, -0.5).normalized()
	var flat := Vector3.ZERO
	for tick in 120:
		var next := surf.advance(flat, Vector3.ZERO, normal, STEP)
		check(next.z < 0 and next.x > 0, "Should follow the bank downhill")
		check(next.distance_to(flat) < 0.5, "No sudden kicks")
		flat = next
	check(is_equal_approx(flat.length(), Surf.MAX_SPEED), "Should reach cruising speed")
	surf.free()


func test_surf_air_steering_keeps_jump_speed() -> void:
	var surf := Surf.new()
	var start := Vector3.FORWARD * 22
	check_equal(surf.advance(start, Vector3.ZERO, Vector3.ZERO, STEP), start)
	for side: Vector3 in [Vector3.LEFT, Vector3.RIGHT]:
		var steered := surf.advance(start, side, Vector3.ZERO, STEP)
		check(steered.dot(side) > 0 and steered.z < 0, "Turn toward input")
		check(is_equal_approx(steered.length(), start.length()), "Retain horizontal speed")
	surf.free()


func test_side_walls_are_quarter_metre_and_leave_the_ridge_open() -> void:
	var map := Map.instantiate()
	var course: Node3D = map.get_node("Course")
	course.call(&"_ready")
	var rails := 0
	for body in course.get_children():
		if not body is StaticBody3D or body.is_in_group(&"frostfall_ice"):
			continue
		var shape := (body.get_child(0) as CollisionShape3D).shape as ConvexPolygonShape3D
		if shape == null:
			continue
		rails += 1
		check_equal(shape.points.size(), 8)
		for i in 4:
			check_equal(shape.points[i + 4] - shape.points[i], Vector3.UP * 0.25)
		if body.position.z == 22:
			check(absf(body.position.x) >= 8, "Keep the central spine open")
	check_equal(rails, 12)
	map.free()
