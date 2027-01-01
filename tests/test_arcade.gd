extends TestSuite
## Sir Square, the game on the lobby's arcade machine.


func test_sir_square_can_be_beaten_on_the_beat() -> void:
	for late: float in [-0.03, 0.0, 0.03]:
		var run := SirSquareRun.new()
		var next := 0
		while not run.dead and not run.won:
			var jump := next < run.CUES.size() and run.time >= run.CUES[next] * run.BEAT + late and run.grounded
			next += 1 if jump else 0
			run.step(jump)
		check(run.won, "jumping %.2f s late, he dies at beat %.2f" % [late, run.time / run.BEAT])


func test_sir_square_dies_without_jumping() -> void:
	var run := SirSquareRun.new()
	while not run.dead and not run.won:
		run.step(false)
	check(run.dead, "the level plays itself")


func test_pig_panic_waits_for_an_upgrade_and_ends() -> void:
	var run := PigPanicRun.new()
	run.rng.seed = 1
	run.acorns = run.acorns_needed()
	run.step(Vector2.ZERO)
	check(run.level == 2 and run.offers.size() == run.CHOICES, "a new level offers upgrades")
	var at := run.time
	run.step(Vector2.ZERO)
	check_equal(run.time, at)
	run.choose(0)
	while not run.dead and run.time < 600.0:
		run.step(Vector2.ZERO)
		if run.offers:
			run.choose(0)
	check(run.dead, "a pig that stands still gets eaten")
