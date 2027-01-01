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
