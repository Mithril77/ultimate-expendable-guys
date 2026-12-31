@tool
extends Node3D
## Winding tracks of ice between the snowy shelves that glacier.gd builds. Travel is toward -Z.
## Each track is one mesh, seen and stood on alike, so no hidden edge can catch a rider.

## Gully: both sides curl up. Spine: a ridge to ride on either side of. Snake: only the outside of each bend curls up.
## Curve: a snake that sets off and arrives straight ahead.
enum Shape {GULLY, SPINE, SNAKE, CURVE}

const ICE := preload("res://content/maps/frostfall_surf/ice.png")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")
const GLACIER := preload("res://content/maps/frostfall_surf/glacier.png")
const TEXTURE_SIZE := 4.0 ## Metres. Every texture here has the usual 128 pixels per metre.
const EDGE := Color("8a94ac") ## The dark sides of the banks.
const FOOT := Color("5c6684")
const RAIL_HEIGHT := 0.25
const DEPTH := 0.8
const SKIN := 0.04 ## How thick the ice is to the building rules: thin, so that being partly in it never rules a prop out.

## From terrace to terrace. `from` and `to` are the ends in Z. `gaps` are [start, end, drop] in Z and metres.
## Slopes ease off toward the bottom: a jump at full speed must not become a fall that knocks people out.
const TRACKS: Array[Dictionary] = [
	{shape = Shape.GULLY, x = 0.0, half = 5.5, bend = -6.0, from = 96.0, to = 43.0, top = 32.0, drop = 10.0, gaps = []},
	{shape = Shape.SPINE, x = -5.24, half = 5.0, bend = 0.0, from = 24.0, to = -21.0, top = 20.0, drop = 6.0, gaps = []},
	{shape = Shape.GULLY, x = 5.24, half = 5.0, bend = 6.0, from = 24.0, to = -21.0, top = 20.0, drop = 6.0, gaps = []},
	{shape = Shape.SNAKE, x = 0.0, half = 5.5, bend = 4.5, from = -40.0, to = -101.0, top = 12.0, drop = 8.0,
		gaps = [[-58.0, -60.5, 0.5], [-79.0, -81.5, 0.5]]},
]
const COLUMNS: Array[float] = [-1.0, -0.68, -0.36, 0.0, 0.36, 0.68, 1.0] ## Across, in half widths.
const ROW := 3.0 ## Metres.
const EASE := 0.6 ## How much steeper than the average a track starts, and how much flatter it ends.
const BANK := 1.7 ## How high the sides curl up.
const RIDGE := 1.5 ## How far the sides of the spine fall away.
const FADE := 8.0 ## Metres in which a track takes its shape.

const ASSIST_INTERVAL := 0.15
const ASSIST_STEP := 1.65

var tracks := TRACKS ## Frostbite Descent has others.

var _next_assist := 0
var _recovering: Dictionary[int, bool] = {}

var _frost := SurfaceTool.new()
var _snow := SurfaceTool.new()
var _blocks := SurfaceTool.new()
var _ice := PhysicsMaterial.new()


func _ready() -> void:
	if has_node("Ice"):
		return
	_ice.friction = 0.02
	for surface in [_frost, _snow, _blocks]:
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)

	for track in tracks:
		_track(track)
	_furnish()
	_finish(_frost, ICE, "Ice")
	_finish(_snow, SNOW, "Snow")
	_finish(_blocks, GLACIER, "Blocks")
	if not Engine.is_editor_hint():
		NetworkTime.after_tick_loop.connect(_assist_riders)


## The map leaves the tree before it is freed. On a client, ticks can still run in between, and without the tree
## there is no `multiplayer`: asking that anything crashes a released game.
func _exit_tree() -> void:
	if not Engine.is_editor_hint() and NetworkTime.after_tick_loop.is_connected(_assist_riders):
		NetworkTime.after_tick_loop.disconnect(_assist_riders)


func _furnish() -> void:
	# Low walls round the start and finish, open toward the course.
	_walls(Vector3(0, 32, 102), Vector2(16, 12), 1, 1.0, 1.0)
	_arrow(Vector3(0, 32, 98), Vector3.RIGHT, Vector3.FORWARD, EDGE)
	# The one behind the finish is tall enough to stop anyone who comes in flying.
	_walls(Vector3(0, 0, -114), Vector2(16, 20), -1, 1.25, 7.0)


# Decide once on the server, after rollback. Player.add_event schedules the
# impulse for the next tick and replays it with the rest of the movement.
func _assist_riders() -> void:
	if not multiplayer.is_server() or NetworkTime.tick < _next_assist:
		return
	_next_assist = NetworkTime.tick + maxi(2, roundi(ASSIST_INTERVAL / NetworkTime.ticktime))
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game == null or game.map != get_parent():
		return
	var recovering: Dictionary[int, bool] = {}
	for player: Player in game.player_holder.get_children():
		if not player.alive or player.form != Player.Form.ALIVE or player.is_stuck() or player.is_knocked_out() or player.is_inside():
			continue
		if player.grapple_active or player.jetpacking or player.stance == Player.Stance.MANTLE or player.stance == Player.Stance.SLIDE:
			continue
		if not player.is_on_floor() or player.velocity.y > 0.1 or player.input.jump:
			continue
		var id := player.get_instance_id()
		var push := _recovery_push(player.velocity, _recovering.has(id) or player.input.descend)
		if push == Vector3.ZERO:
			continue
		var floor_body := player.ground_below(Player.SOLID_MASK) as StaticBody3D
		if floor_body == null or floor_body.get_parent() != self or floor_body.physics_material_override != _ice:
			continue
		player.add_event({velocity = push})
		recovering[id] = true
	_recovering = recovering


## All tracks descend toward -Z. Keep lateral steering and stop once sliding is possible.
## `helping` is for those already being pushed, or crouching because they want to slide.
static func _recovery_push(speed: Vector3, helping: bool) -> Vector3:
	var flat := Vector2(speed.x, speed.z).length()
	var threshold := Player.SLIDE_MIN_SPEED if helping else Player.SLIDE_END_SPEED
	if flat >= threshold or is_equal_approx(flat, threshold):
		return Vector3.ZERO
	var target := Player.SLIDE_MIN_SPEED + 0.6
	var forward := sqrt(target * target - speed.x * speed.x)
	return Vector3.FORWARD * minf(ASSIST_STEP, forward + speed.z)


func _finish(surface: SurfaceTool, texture: Texture2D, label: String) -> void:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = texture
	material.albedo_color = Color(0.96, 0.98, 1.0) # Pick it by the Forward+ renderer: others show it far brighter.
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.metallic_specular = 0.15
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var visual := MeshInstance3D.new()
	visual.name = label
	visual.mesh = surface.commit()
	visual.material_override = material
	add_child(visual)


## How far a track's middle is to the side at this Z.
static func middle(track: Dictionary, z: float) -> float:
	var t: float = inverse_lerp(track.from, track.to, z)
	var swing := pow(sin(PI * t), 2.0)
	if track.shape == Shape.SNAKE:
		swing = sin(TAU * t)
	elif track.shape == Shape.CURVE:
		swing = sin(TAU * t) * sin(PI * t) * 1.3
	return track.x + track.bend * swing


## How high the middle of a track is at this Z.
static func height(track: Dictionary, z: float) -> float:
	var t: float = inverse_lerp(track.from, track.to, z)
	var y: float = track.top - track.drop * t * (1.0 + EASE - EASE * t)
	for gap: Array in track.gaps:
		if z < gap[0]:
			y -= gap[2]
	return y


## The unbroken stretches of a track, as [from, to] in Z.
static func stretches(track: Dictionary) -> Array[Array]:
	var result: Array[Array] = []
	var from: float = track.from
	for gap: Array in track.gaps:
		result.append([from, gap[0]])
		from = gap[1]
	result.append([from, track.to])
	return result


## The corners of a stretch, row by row.
static func corners(track: Dictionary, from: float, to: float) -> Array[PackedVector3Array]:
	var rows: Array[PackedVector3Array] = []
	var count := roundi((from - to) / ROW)
	for i in count + 1:
		var z := lerpf(from, to, float(i) / count)
		var shaped := smoothstep(0.0, FADE, from - z)
		var t: float = inverse_lerp(track.from, track.to, z)
		var bending := sin(TAU * t)
		if track.shape == Shape.CURVE:
			bending = (cos(PI * t) - 9.0 * cos(3.0 * PI * t)) / 9.5
		var row := PackedVector3Array()
		for u in COLUMNS:
			var curl: float = [0.0, 0.0, 0.35, 1.0][absi(COLUMNS.find(u) - 3)]
			var rise := BANK * curl
			if track.shape == Shape.SPINE:
				rise = -RIDGE * absf(u)
			elif track.shape != Shape.GULLY:
				rise *= clampf(bending * signf(u) * 1.5, 0.0, 1.0)
			row.append(Vector3(middle(track, z) + u * track.half, height(track, z) + rise * shaped, z))
		rows.append(row)
	return rows


## How high the ice of one stretch, as its `corners`, is at this X and Z, or -INF beside it.
static func ice_at(rows: Array, at: Vector2) -> float:
	var along: float = inverse_lerp(rows[0][0].z, rows[-1][0].z, at.y) * (rows.size() - 1)
	if along < 0.0 or along > rows.size() - 1:
		return -INF
	var i := mini(int(along), rows.size() - 2)
	for j in COLUMNS.size() - 1:
		var left: Vector3 = rows[i][j].lerp(rows[i + 1][j], along - i)
		var right: Vector3 = rows[i][j + 1].lerp(rows[i + 1][j + 1], along - i)
		if at.x >= left.x and at.x <= right.x:
			return lerpf(left.y, right.y, inverse_lerp(left.x, right.x, at.x))
	return -INF


func _track(track: Dictionary) -> void:
	for stretch in stretches(track):
		var rows := corners(track, stretch[0], stretch[1])
		var faces := PackedVector3Array()
		var body := StaticBody3D.new()
		body.name = "Track%d" % get_child_count()
		body.collision_mask = 0
		body.physics_material_override = _ice
		body.add_to_group(&"frostfall_ice")
		add_child(body)
		var last := COLUMNS.size() - 1
		var drop := Vector3.DOWN * DEPTH
		for i in rows.size() - 1:
			var near := rows[i]
			var far := rows[i + 1]
			for j in last:
				var a := near[j]
				var b := near[j + 1]
				var c := far[j + 1]
				var d := far[j]
				_patch(_frost, faces, [a, b, c, d], Vector3.UP, Color.WHITE)
				_patch(_blocks, faces, [a + drop, b + drop, c + drop, d + drop], Vector3.DOWN, FOOT)
				# Props go by these volumes. Players don't bump into them, or their joins would catch.
				for corner: PackedVector3Array in [[a, b, c], [a, c, d]] as Array[PackedVector3Array]:
					var volume := CollisionShape3D.new()
					var hull := ConvexPolygonShape3D.new()
					hull.points = corner + Transform3D(Basis.IDENTITY, Vector3.DOWN * SKIN) * corner
					volume.shape = hull
					volume.disabled = true
					body.add_child(volume)
			for side: int in [-1, 1]:
				var j := 0 if side < 0 else last
				# The rail grows out of the ice, so that nobody runs into its end.
				var up_near := Vector3.UP * (0.0 if i == 0 else RAIL_HEIGHT)
				var up_far := Vector3.UP * RAIL_HEIGHT
				var out := Vector3.RIGHT * side
				var wide := out * 0.24
				_patch(_blocks, faces, [near[j], far[j], far[j] + up_far, near[j] + up_near], -out, Color.WHITE)
				_patch(_snow, faces, [near[j] + up_near, far[j] + up_far, far[j] + up_far + wide, near[j] + up_near + wide], Vector3.UP, Color.WHITE)
				_patch(_blocks, faces, [near[j] + up_near + wide, far[j] + up_far + wide, far[j] + drop, near[j] + drop], out, EDGE)
		for j in last:
			var end := rows[-1]
			_patch(_blocks, faces, [end[j], end[j + 1], end[j + 1] + drop, end[j] + drop], Vector3.FORWARD, EDGE)
			# Where a track leaves a terrace, a face in the seam could trip people.
			var start := rows[0]
			if stretch[0] != track.from:
				_patch(_blocks, faces, [start[j], start[j + 1], start[j + 1] + drop, start[j] + drop], Vector3.BACK, EDGE)
		var skin := ConcavePolygonShape3D.new()
		skin.set_faces(faces)
		var collision := CollisionShape3D.new()
		collision.shape = skin
		body.add_child(collision)


## Four corners in order, as two triangles that face `toward`, to see and to stand on.
func _patch(surface: SurfaceTool, faces: PackedVector3Array, at: Array[Vector3], toward: Vector3, tint: Color) -> void:
	for corner: Array[Vector3] in [[at[0], at[1], at[2]], [at[0], at[2], at[3]]] as Array[Array]:
		var normal := (corner[2] - corner[0]).cross(corner[1] - corner[0]).normalized()
		if normal == Vector3.ZERO:
			continue
		if normal.dot(toward) < 0:
			normal = -normal
			corner.reverse()
		for point in corner:
			faces.append(point)
			surface.set_color(tint)
			surface.set_normal(normal)
			var flat := Vector2(point.x, point.z)
			if absf(normal.y) < 0.5:
				flat = Vector2(point.z if absf(normal.x) > 0.7 else point.x, -point.y)
			surface.set_uv(flat / TEXTURE_SIZE)
			surface.add_vertex(point)


## Walls just inside the edges of a terrace, all but the one toward the course. `back` is where the back one is in Z.
func _walls(center: Vector3, size: Vector2, back: int, side_height: float, back_height: float) -> void:
	for hand: int in [-1, 1]:
		_wall(center + Vector3.RIGHT * hand * (size.x / 2 - 0.4), Vector3.BACK, size.y, side_height)
	_wall(center + Vector3.BACK * back * (size.y / 2 - 0.4), Vector3.RIGHT, size.x - 1.6, back_height)


func _arrow(at: Vector3, lateral: Vector3, forward: Vector3, tint: Color) -> void:
	for side in [-1, 1]:
		var wing: Vector3 = lateral * 1.4 * side
		_stripe(at + wing, forward - wing, forward * 0.55, tint)


func _stripe(at: Vector3, width: Vector3, length: Vector3, tint: Color) -> void:
	at += Vector3.UP * 0.025
	if width.cross(length).y < 0:
		_quad(_blocks, at, length, width, tint)
	else:
		_quad(_blocks, at, width, length, tint)


func _wall(center: Vector3, axis: Vector3, length: float, height: float) -> void:
	var width := Vector3(axis.z, 0, axis.x)
	# One continuous collider beneath the individual ice blocks and snow cap.
	var shape := BoxShape3D.new()
	shape.size = axis * length + width * 0.8 + Vector3.UP * height
	_collider(center + Vector3.UP * height * 0.5, shape)
	var block_height := height - 0.24
	var step := length / 6.0
	for i in 6:
		var tint := Color("d4dce8") if i % 2 else Color.WHITE
		var at := center + axis * (i - 2.5) * step
		_block(at + Vector3.UP * block_height * 0.5, axis * (step - 0.025) + width * 0.7 + Vector3.UP * block_height, tint, _blocks)
	_block(center + Vector3.UP * (height - 0.12), axis * length + width * 0.8 + Vector3.UP * 0.24, Color.WHITE, _snow, _snow)


func _block(center: Vector3, size: Vector3, side: Color, top: SurfaceTool, sides := _blocks) -> void:
	var a := center + Vector3(-size.x, size.y, size.z) * 0.5
	var u := Vector3.RIGHT * size.x
	var v := Vector3.FORWARD * size.z
	var drop := Vector3.DOWN * size.y
	_quad(top, a, u, v, side if top == _blocks else Color.WHITE)
	_quad(sides, a + drop, v, u, side)
	for edge in [[a, v], [a + v, u], [a + v + u, -v], [a + u, -u]]:
		_quad(sides, edge[0], edge[1], drop, side)


func _collider(at: Vector3, volume: Shape3D) -> void:
	var body := StaticBody3D.new()
	body.name = "Section%d" % get_child_count()
	body.collision_mask = 0
	var shape := CollisionShape3D.new()
	shape.shape = volume
	body.position = at
	body.add_child(shape)
	add_child(body)


func _quad(surface: SurfaceTool, at: Vector3, u: Vector3, v: Vector3, tint := Color.WHITE) -> void:
	var normal := u.cross(v).normalized()
	# Every face starts somewhere else in the texture, by where it stands, so that neighbours don't look alike.
	var start := Vector2(at.x + at.z, at.y + at.z) / TEXTURE_SIZE
	var size := Vector2(u.length(), v.length()) / TEXTURE_SIZE
	for corner: Vector2 in [Vector2.ZERO, Vector2.DOWN, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.RIGHT]:
		surface.set_normal(normal)
		surface.set_color(tint)
		surface.set_uv(start + corner * size)
		surface.add_vertex(at + u * corner.x + v * corner.y)
