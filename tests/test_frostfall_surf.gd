extends TestSuite

const Course := preload("res://content/maps/frostfall_surf/course.gd")


func test_recovery_only_starts_below_slide_end_speed() -> void:
	check_equal(Course._recovery_push(Vector3.FORWARD * Player.SLIDE_END_SPEED, false), Vector3.ZERO)
	check_equal(Course._recovery_push(Vector3.FORWARD * Player.SPEED, false), Vector3.ZERO)
	check_equal(Course._recovery_push(Vector3.FORWARD * Player.SLIDE_MIN_SPEED, true), Vector3.ZERO)
	check_equal(Course._recovery_push(Vector3.FORWARD * Player.SPRINT_SPEED, true), Vector3.ZERO)


func test_recovery_restores_slide_speed_without_overwriting_steering() -> void:
	for start: Vector3 in [Vector3.ZERO, Vector3(2, 0, 1)]:
		var speed := start
		for step in 12:
			var push := Course._recovery_push(speed, step > 0)
			if push == Vector3.ZERO:
				break
			check(push.z < 0.0 and push.length() <= Course.ASSIST_STEP + 0.001, "Expected a small downhill push")
			speed += push
		check_equal(speed.x, start.x)
		check_equal(speed.y, start.y)
		check(speed.length() >= Player.SLIDE_MIN_SPEED and speed.length() < Player.SLIDE_START_SPEED, "Expected slide entry speed")
