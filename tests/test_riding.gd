extends TestSuite
## How a pony's speed builds up and runs out.

const TICK := 1.0 / 60.0


## Its speed after holding W (1), nothing (0) or S (-1) for this long, rearing included.
func _ride(speed: float, wish: float, seconds: float) -> float:
	var rear := 0.0
	for i in roundi(seconds / TICK):
		rear = Riding.rear_after(rear, speed, wish, TICK)
		speed = Riding.speed_after(speed, wish, rear, Riding.TOP_SPEED, TICK)
	return speed


func test_speed_builds_up_and_runs_out() -> void:
	check(_ride(0.0, 1.0, 1.0) < Riding.TOP_SPEED * 0.6, "up to speed at once")
	check_equal(_ride(0.0, 1.0, 4.0), Riding.TOP_SPEED)
	var coasting := _ride(Riding.TOP_SPEED, 0.0, 0.8)
	check(coasting > 0.0 and coasting < Riding.TOP_SPEED, "coasting")
	check(_ride(Riding.TOP_SPEED, -1.0, 0.8) < coasting, "S stops it no sooner")
	check_equal(_ride(Riding.TOP_SPEED, 0.0, 4.0), 0.0)


func test_it_rears_before_it_backs_up_slowly() -> void:
	check_equal(Riding.rear_after(0.0, 0.0, -1.0, TICK), 0.0)
	check(Riding.rear_after(0.0, Riding.TOP_SPEED, -1.0, TICK) > 0.0, "braking without rearing")
	check_equal(Riding.speed_after(0.0, -1.0, 0.5, Riding.TOP_SPEED, TICK), 0.0)
	check_equal(_ride(Riding.TOP_SPEED, -1.0, 4.0), -Riding.BACK_SPEED)


func test_it_turns_less_at_speed() -> void:
	check(Riding.turn_rate(0.0) > Riding.turn_rate(7.0) and Riding.turn_rate(7.0) > Riding.turn_rate(Riding.TOP_SPEED), "turning")
