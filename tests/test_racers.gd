extends TestSuite
## The Skate Racers mode and its maps.

const Phase := MatchState.Phase


func _race(count: int) -> MatchState:
	var state := MatchState.new(Registry.modes[&"racers"].rules.duplicate(), RaceObjective.new())
	for id in range(1, count + 1):
		state.add_player(id, "P%d" % id)
	return state


func _to_start(state: MatchState) -> void:
	state.tick(100.0, Registry.props) # Pick
	state.tick(100.0, Registry.props) # and place.
	check_equal(state.phase, Phase.FIGHT)
	state.tick(state.hold_left + 0.1, Registry.props)


func test_only_pieces_and_traps_are_dealt() -> void:
	var state := _race(8)
	state.start_match(Registry.props)
	for i in 20:
		for offer: Dictionary in state.offers:
			check_equal(Registry.props[offer.id].item, &"")
		state._deal(Registry.props)


func test_everyone_starts_with_a_skateboard() -> void:
	for map: StringName in Registry.playable_maps(&"racers"):
		var state := _race(2)
		state.next_map = map
		state.start_match(Registry.props)
		_to_start(state)
		for id: int in state.players:
			check(state.held_item(id).id == &"skateboard" and state.toggle_skating(id), "nothing to ride on %s" % map)
	check_equal(Registry.playable_maps(&"racers").size(), 2)
	check(not Registry.playable_maps(&"normal").has(&"powder_run"), "a race map in normal mode")


func test_places_score_and_kills_do_not() -> void:
	var state := _race(6)
	state.start_match(Registry.props)
	_to_start(state)
	state.damage(6, 1000, 5)
	check(not state.finish(6), "the dead don't race")
	for id: int in [3, 1, 5, 2, 4]:
		check_equal(state.phase, Phase.FIGHT)
		check(state.finish(id), "over the line")
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	check_equal(range(1, 7).map(func(id: int) -> int: return state.players[id].score), [3, 1, 5, 1, 2, 0])


func test_the_most_points_after_three_rounds_win() -> void:
	var state := _race(2)
	state.start_match(Registry.props)
	for round_number in range(1, 4):
		check_equal(state.round_number, round_number)
		_to_start(state)
		state.finish(2)
		state.finish(1)
		state.tick(0.1, Registry.props)
		state.tick(100.0, Registry.props)
	check_equal([state.phase, state.winner(), state.players[2].score, state.players[1].score], [Phase.MATCH_OVER, 2, 15, 9])


func test_maps_can_be_ridden_and_built_on() -> void:
	for id: StringName in Registry.playable_maps(&"racers"):
		var map: MapRoot = Registry.maps[id].scene.instantiate()
		var course := map.get_node(^"Course")
		course.call(&"_ready")
		var end: float = map.get_node(^"Finish").position.z
		var steepest := 0.0
		for z in range(10, int(end), -1):
			for u in range(-14, 15) if id == &"powder_run" else [0]:
				var up: Vector3 = course.on_ground(course.middle(z) + u, z).basis.y
				steepest = maxf(steepest, up.angle_to(Vector3.UP))
		check(steepest < acos(Skating.STEEPEST) - deg_to_rad(5), "%.1f degrees on %s, close to what a skateboard takes for a wall" % [rad_to_deg(steepest), id])
		var state := _race(1)
		for prop: StringName in [&"box", &"stone_half_wall", &"ramp", &"bear_trap"]:
			var def: PropDef = Registry.props[prop]
			var fits := 0
			for z in range(-10, int(end) + 12, -5):
				for x in range(-5, 6, 2):
					var at := Vector3(course.middle(z) + x, 0, z)
					at.y = course.ground(at.x, z) + 0.02
					fits += int(state.can_place(def, def.cell_at(at), 0, map))
			check(fits > 40, "only %d places for a %s on %s" % [fits, prop, id])
		for prop: StringName in [&"wall", &"floor", &"ice_floor", &"ramp"]: # These only have to touch the ground, level or not.
			var def: PropDef = Registry.props[prop]
			for z in [-59, -200, -330]:
				for x: float in [-4.6, 0.3, 3.1]:
					var at := Vector3(course.middle(z) + x, 0, z + 0.4)
					at.y = course.ground(at.x, at.z) + 0.02
					check(state.is_held(def, def.cell_at(at), 0, map), "%s at %s on %s" % [prop, at, id])
					at.y += 0.5 # A little too high is fine as well.
					check(state.is_held(def, def.cell_at(at), 0, map), "%s just above %s on %s" % [prop, at, id])
			var level: Array = course.stretches(true)[1]
			var flat := Vector3(course.middle((level[0] + level[1]) / 2.0) + 0.3, level[2] + 0.02, (level[0] + level[1]) / 2.0)
			check(state.can_place(def, def.cell_at(flat), 0, map), "%s on the level part at %s on %s" % [prop, flat, id])
		for level: Array in course.stretches(true).slice(1, -1): # What looks flat is on the grid, so that traps fit.
			check_equal(fposmod(level[2], Grid.TILE), 0.0)
			var trap: PropDef = Registry.props[&"bear_trap"]
			var fits := 0
			for z in range(int(level[1]) + 2, int(level[0]) - 2):
				for x in range(-3, 4):
					fits += int(state.can_place(trap, trap.cell_at(Vector3(course.middle(z) + x, level[2] + 0.1, z + 0.5)), 0, map))
			check(fits > 60, "only %d places for a trap on the level part at %s on %s" % [fits, level, id])
		check(not map.is_at_finish(Vector3(0, 0, end + 1)) and map.is_at_finish(Vector3(9, 3, end - 1)), "the finish line goes right across")
		check(map.build_max.z * Grid.CELL <= 0 and map.build_min.z * Grid.CELL > end, "%s: the start and finish have to stay clear" % id)
		map.free()
