extends TestSuite
## Frostbite Run, and Frostbite Descent, which is made with the same scripts.

const MAPS: Array[PackedScene] = [
	preload("res://content/maps/frostfall_surf/frostfall_surf.tscn"),
	preload("res://content/maps/frostbite_descent/frostbite_descent.tscn"),
]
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


func test_crouching_on_the_ice_gets_help_right_away() -> void:
	var slow := Vector3.FORWARD * 6.0
	check_equal(Course._recovery_push(slow, false), Vector3.ZERO)
	check(Course._recovery_push(slow, true).z < 0.0, "Expected a push for someone who crouches")


func test_ice_is_never_too_steep_to_ride() -> void:
	for scene in MAPS:
		var map := scene.instantiate()
		for track: Dictionary in map.get_node(^"Course").tracks:
			var steepest := 0.0
			for stretch in Course.stretches(track):
				var rows := Course.corners(track, stretch[0], stretch[1])
				for i in rows.size() - 1:
					for j in Course.COLUMNS.size() - 1:
						var a := rows[i][j]
						var c := rows[i + 1][j + 1]
						for other: Vector3 in [rows[i][j + 1], rows[i + 1][j]]:
							steepest = maxf(steepest, (c - a).cross(other - a).abs().normalized().angle_to(Vector3.UP))
			check(steepest < deg_to_rad(42), "%.1f degrees on the track from %s; 45 is a wall" % [rad_to_deg(steepest), track.from])
		map.free()


## Jumping as fast as a slide can get there, from anywhere, must land short of the fall that knocks people out.
func test_jumps_on_the_course_do_not_knock_out() -> void:
	for scene in MAPS:
		var map := scene.instantiate()
		var limit := MatchRules.new().fall_knockout_height
		for track: Dictionary in map.get_node(^"Course").tracks:
			var entry := 12.0 if track.from > 90.0 else 24.0 # The terrace before it takes some speed off.
			var worst := 0.0
			var worst_at := 0.0
			for z in range(int(track.from), int(track.to), -1):
				if _ground(map, track, z) == -INF:
					continue
				var speed := minf(Player.SLIDE_MAX_SPEED, sqrt(entry * entry + 2.0 * Player.SLIDE_SLOPE_PULL * (track.top - Course.height(track, z))))
				var at := Vector2(z, Course.height(track, z))
				var rise := Player.JUMP_SPEED
				var highest := at.y
				while at.y >= _ground(map, track, at.x) and at.y > -20.0:
					rise -= Player.GRAVITY / 60.0
					at += Vector2(-speed, rise) / 60.0
					highest = maxf(highest, at.y)
				check(at.y > -20.0, "A jump from %d flies off the map" % z)
				if highest - at.y > worst:
					worst = highest - at.y
					worst_at = z
			check(worst < limit, "A jump from %s falls %.1f m" % [worst_at, worst])
		map.free()


## Along the middle of a track and the terrace after it.
func _ground(map: Node, track: Dictionary, z: float) -> float:
	for stretch in Course.stretches(track):
		if z <= stretch[0] and z >= stretch[1]:
			return Course.height(track, z)
	for terrace: Array in map.get_node(^"Glacier").terraces:
		if absf(z - terrace[0].z) <= terrace[1].y / 2.0:
			return terrace[0].y
	for next: Dictionary in map.get_node(^"Course").tracks:
		if next.from < track.to and z <= next.from and z >= next.to:
			return _ground(map, next, z) if next != track else -INF
	# Nobody gets past the wall behind the finish.
	return 0.0 if z < map.get_node(^"Finish").position.z - 10.0 else -INF


func test_props_can_be_built_on_every_terrace() -> void:
	for scene in MAPS:
		var map: MapRoot = scene.instantiate()
		map.get_node("Glacier").call(&"_ready")
		map.get_node("Course").call(&"_ready")
		for terrace: Array in map.get_node(^"Glacier").terraces:
			var cell := Vector3i(terrace[0] / Grid.SMALL)
			check(FlatSurfaces.carries(map.solid_boxes(), cell), "Nothing can stand on the terrace at %s" % terrace[0])
		for spawn in map.spawn_transforms():
			check(FlatSurfaces.carries(map.solid_boxes(), Vector3i((spawn.origin / Grid.SMALL).floor())), "A spawn has no ground")
		check(FlatSurfaces.carries(map.solid_boxes(), Vector3i(map.get_node("Finish").position)), "The finish has no ground")
		map.free()


func test_plateaus_stay_clear_of_the_ice() -> void:
	for scene in MAPS:
		var map := scene.instantiate()
		for center: Vector3 in map.get_node(^"Glacier").plateaus:
			for track: Dictionary in map.get_node(^"Course").tracks:
				for z in range(int(center.z) - 4, int(center.z) + 5):
					if z <= track.from and z >= track.to:
						var gap: float = absf(center.x - Course.middle(track, z)) - 4.0 - track.half
						check(gap >= 0.24, "The plateau at %s is %.2f m from the ice" % [center, gap])
		map.free()


func test_spires_are_solid_and_stay_out_of_the_way_of_riders() -> void:
	for scene in MAPS:
		var map := scene.instantiate()
		map.get_node("Glacier").call(&"_ready")
		var spires := map.get_node(^"Glacier").get_children().filter(func(node: Node) -> bool: return node.name.begins_with("Spire"))
		check(not spires.is_empty(), "No spire is solid")
		check(map.get_node(^"Glacier").get_children().any(func(node: Node) -> bool: return node.name.begins_with("Peak")), "No mountain is solid")
		for spire: Node in spires:
			for point: Vector3 in (spire.get_child(0) as CollisionShape3D).shape.points:
				for track: Dictionary in map.get_node(^"Course").tracks:
					if point.z <= track.from and point.z >= track.to and point.y > Course.height(track, point.z):
						var gap: float = absf(point.x - Course.middle(track, point.z)) - track.half
						check(gap >= 0.24, "%s reaches %.2f m into the ice at %s" % [spire.name, -gap, point])
		map.free()


func test_props_can_stand_on_the_sloping_ice() -> void:
	for scene in MAPS:
		var map: MapRoot = scene.instantiate()
		for part: String in ["Glacier", "Course", "Footing"]:
			map.get_node(part).call(&"_ready")
		var state := MatchState.new(MatchRules.new())
		for prop: StringName in [&"claymore", &"spikes", &"box"]:
			var def: PropDef = Registry.props[prop]
			var good := 0
			var tries := 0
			for track: Dictionary in map.get_node(^"Course").tracks:
				for z in range(int(track.to) + 12, int(track.from) - 12, 7):
					var ice := Course.height(track, z)
					var cells := range(-1, 3).map(func(up: int) -> Vector3i: return def.cell_at(Vector3(Course.middle(track, z), ice + up, z)))
					tries += 1
					if cells.any(func(cell: Vector3i) -> bool: return state.can_place(def, cell, 0, map)):
						good += 1
			check(good >= tries * 0.6, "%s fits in only %d of %d places on the ice of %s" % [prop, good, tries, map.name])
		map.free()


## A client's ticks still run between the map leaving the tree and being freed, which crashed every client.
func test_course_lets_go_of_the_ticks_when_the_map_is_swapped() -> void:
	for scene in MAPS:
		var map := scene.instantiate()
		NetworkTime.add_child(map) # Only to be in the tree: its root is still busy here.
		var course := map.get_node(^"Course")
		check(NetworkTime.after_tick_loop.is_connected(course._assist_riders), "Expected help on the ice while playing")
		NetworkTime.remove_child(map)
		check(not NetworkTime.after_tick_loop.is_connected(course._assist_riders), "Expected none after the map is gone")
		map.free()
