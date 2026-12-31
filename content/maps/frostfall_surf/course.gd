@tool
extends Node3D
## Each strip uses the same four corners for its riding surface and collision.
## Travel is toward -Z.

const ICE := preload("res://content/maps/frostfall_surf/ice.png")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")
const GLACIER := preload("res://content/maps/frostfall_surf/glacier.png")
const TEXTURE_SIZE := 4.0 ## Metres. Every texture here has the usual 128 pixels per metre.
const EDGE := Color("8a94ac") ## The dark sides of the banks.
const FOOT := Color("5c6684")
const RAIL_HEIGHT := 0.25
const DEPTH := 0.8

const ASSIST_INTERVAL := 0.15
const ASSIST_STEP := 1.65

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

	# Each transfer between the banks spans three metres.
	_bank(84, 97, -1)
	_bank(53, 80, 1)
	# Two mirrored faces share one high spine.
	_face(Vector3(-8, 61, 22), Vector3(8, 3, 0), -1)
	_face(Vector3(0, 64, 22), Vector3(8, -3, 0), 1)
	_bank(-9, 46, -1)
	_bank(-40, 29, 1)
	_bank(-71, 12, -1)

	_terrace(102, 92, 1)
	_terrace(-2, -108, -1)
	_finish(_frost, ICE, "Ice")
	_finish(_snow, SNOW, "Snow")
	_finish(_blocks, GLACIER, "Blocks")
	if not Engine.is_editor_hint():
		NetworkTime.after_tick_loop.connect(_assist_riders)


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
		var push := _recovery_push(player.velocity, _recovering.has(id))
		if push == Vector3.ZERO:
			continue
		var floor_body := player.ground_below(Player.SOLID_MASK) as StaticBody3D
		if floor_body == null or floor_body.get_parent() != self or floor_body.physics_material_override != _ice:
			continue
		player.add_event({velocity = push})
		recovering[id] = true
	_recovering = recovering


## All banks descend toward -Z. Keep lateral steering and stop once sliding is possible.
static func _recovery_push(speed: Vector3, recovering: bool) -> Vector3:
	var flat := Vector2(speed.x, speed.z).length()
	var threshold := Player.SLIDE_MIN_SPEED if recovering else Player.SLIDE_END_SPEED
	if flat >= threshold or is_equal_approx(flat, threshold):
		return Vector3.ZERO
	var target := Player.SLIDE_MIN_SPEED + 0.6
	var forward := sqrt(target * target - speed.x * speed.x)
	return Vector3.FORWARD * minf(ASSIST_STEP, forward + speed.z)


func _finish(surface: SurfaceTool, texture: Texture2D, label: String) -> void:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = texture
	material.albedo_color = Color(0.72, 0.74, 0.78) # Full sun would bleach the snow white.
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.metallic_specular = 0.15
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var visual := MeshInstance3D.new()
	visual.name = label
	visual.mesh = surface.commit()
	visual.material_override = material
	add_child(visual)


func _bank(z: float, height: float, side: int) -> void:
	var low := Vector3(0.5 * side, height, z)
	var rise := Vector3(12 * side, 5, 0)
	_face(low + rise if side < 0 else low, Vector3(12, 5 * side, 0))


func _face(at: Vector3, across: Vector3, outer_side := 0) -> void:
	var down := Vector3(0, -14, -28)
	_strip(at, across, down)
	# The two middle faces meet at an open ridge.
	if outer_side <= 0:
		_rail(at, down, -1)
	if outer_side >= 0:
		_rail(at + across, down, 1)


func _rail(edge: Vector3, down: Vector3, side: int) -> void:
	# Build outside the bank to keep the full riding width and both ends open.
	var across := Vector3.RIGHT * 0.24
	var at := edge - across if side < 0 else edge
	var up := Vector3.UP * RAIL_HEIGHT
	var hull := ConvexPolygonShape3D.new()
	hull.points = PackedVector3Array([Vector3.ZERO, across, down, down + across,
		up, up + across, up + down, up + down + across])
	_collider(at, hull, false)
	_quad(_snow, at + up, across, down)
	_quad(_blocks, at, down, across, EDGE)
	for pair in [[at, across], [at + across, down], [at + across + down, -across], [at + down, -down]]:
		_quad(_blocks, pair[0], pair[1], up)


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


func _terrace(height: float, mouth: float, side: int) -> void:
	var center := Vector3(-6.5, height, mouth + side * 6)
	# Exact binary fractions keep the finish top at zero when Grid floors its Y.
	_box(center - Vector3.UP * 0.375, Vector3(12, 0.75, 12), Color("c8d2e0"), _snow)
	if side > 0:
		_arrow(center + Vector3.FORWARD * 3.5, Vector3.RIGHT, Vector3.FORWARD, EDGE)
	# Leave the entire edge facing the course open.
	var wall_height := 1.0 if side > 0 else 1.25
	for hand: int in [-1, 1]:
		_wall(center + Vector3.RIGHT * hand * 5.6, Vector3.BACK, 12.0, wall_height)
	_wall(center + Vector3.BACK * side * 5.6, Vector3.RIGHT, 10.4, wall_height)
	# Ease the cross slope in over the transition, matching both edges of the bank.
	var faces := PackedVector3Array()
	var apron := StaticBody3D.new()
	apron.name = "StartApron" if side > 0 else "FinishApron"
	apron.collision_mask = 0
	apron.physics_material_override = _ice
	add_child(apron)
	apron.add_to_group(&"frostfall_ice")
	for row in 4:
		for col in 3:
			var a := _join_point(height, mouth, side, col, row)
			var b := _join_point(height, mouth, side, col + 1, row)
			var c := _join_point(height, mouth, side, col + 1, row + 1)
			var d := _join_point(height, mouth, side, col, row + 1)
			_wedge(apron, faces, a, b, c)
			_wedge(apron, faces, a, c, d)
			if col == 0:
				_quad(_blocks, a, d - a, Vector3.DOWN * DEPTH, EDGE)
			if col == 2:
				_quad(_blocks, c, b - c, Vector3.DOWN * DEPTH, EDGE)
	# A continuous skin avoids catching the player on internal wedge edges.
	var skin := ConcavePolygonShape3D.new()
	skin.set_faces(faces)
	var collision := CollisionShape3D.new()
	collision.shape = skin
	apron.add_child(collision)


func _join_point(height: float, mouth: float, side: int, col: int, row: int) -> Vector3:
	var fall := col if side > 0 else 3 - col
	var bank_z := 84.0 if side > 0 else -99.0
	var z := lerpf(mouth, bank_z, row / 4.0)
	return Vector3(-12.5 + col * 4, height - side * 5.0 * fall * row / 12.0, z)


func _wedge(apron: StaticBody3D, faces: PackedVector3Array, a: Vector3, b: Vector3, c: Vector3) -> void:
	var drop := Vector3.DOWN * DEPTH
	var hull := ConvexPolygonShape3D.new()
	hull.points = PackedVector3Array([a, b, c, a + drop, b + drop, c + drop])
	# FlatSurfaces reads convex volumes for prop placement, even when disabled.
	var volume := CollisionShape3D.new()
	volume.shape = hull
	volume.disabled = true
	apron.add_child(volume)
	var normal := (c - a).cross(b - a).normalized()
	var points := [a, b, c] if normal.y > 0 else [a, c, b]
	for point: Vector3 in points:
		faces.append(point)
		_frost.set_color(Color.WHITE)
		_frost.set_normal(normal if normal.y > 0 else -normal)
		_frost.set_uv(Vector2(point.x, point.z) / TEXTURE_SIZE)
		_frost.add_vertex(point)


func _wall(center: Vector3, axis: Vector3, length: float, height: float) -> void:
	var width := Vector3(axis.z, 0, axis.x)
	# One continuous collider beneath the individual ice blocks and snow cap.
	var shape := BoxShape3D.new()
	shape.size = axis * length + width * 0.8 + Vector3.UP * height
	_collider(center + Vector3.UP * height * 0.5, shape, false)
	var block_height := height - 0.24
	var step := length / 6.0
	for i in 6:
		var tint := Color("d4dce8") if i % 2 else Color.WHITE
		var at := center + axis * (i - 2.5) * step
		_block(at + Vector3.UP * block_height * 0.5, axis * (step - 0.025) + width * 0.7 + Vector3.UP * block_height, tint, _blocks)
	_block(center + Vector3.UP * (height - 0.12), axis * length + width * 0.8 + Vector3.UP * 0.24, Color.WHITE, _snow, _snow)


func _box(center: Vector3, size: Vector3, side: Color, top: SurfaceTool) -> void:
	var box := BoxShape3D.new()
	box.size = size
	_collider(center, box, false)
	_block(center, size, side, top)


func _block(center: Vector3, size: Vector3, side: Color, top: SurfaceTool, sides := _blocks) -> void:
	var a := center + Vector3(-size.x, size.y, size.z) * 0.5
	var u := Vector3.RIGHT * size.x
	var v := Vector3.FORWARD * size.z
	var drop := Vector3.DOWN * size.y
	_quad(top, a, u, v, side if top == _blocks else Color.WHITE)
	_quad(sides, a + drop, v, u, side)
	for edge in [[a, v], [a + v, u], [a + v + u, -v], [a + u, -u]]:
		_quad(sides, edge[0], edge[1], drop, side)


func _collider(at: Vector3, volume: Shape3D, icy: bool) -> void:
	var body := StaticBody3D.new()
	body.name = "Section%d" % get_child_count()
	body.collision_mask = 0
	if icy:
		body.physics_material_override = _ice
		body.add_to_group(&"frostfall_ice")
	var shape := CollisionShape3D.new()
	shape.shape = volume
	body.position = at
	body.add_child(shape)
	add_child(body)


func _strip(at: Vector3, across: Vector3, down: Vector3) -> void:
	var drop := Vector3.DOWN * DEPTH
	var hull := ConvexPolygonShape3D.new()
	hull.points = PackedVector3Array([Vector3.ZERO, across, down, across + down,
		drop, drop + across, drop + down, drop + across + down])
	_collider(at, hull, true)

	var cols := roundi(across.x / 4)
	var rows := roundi(-down.z / 4)
	var u := across / cols
	var v := down / rows
	for col in cols:
		for row in rows:
			var tile := at + u * col + v * row
			var tint := Color.WHITE if (row + col) % 2 == 0 else Color("e2eaf4")
			_quad(_frost, tile, u, v, tint)
	for edge in [[at, down], [at + down, across], [at + down + across, -down], [at + across, -across]]:
		_quad(_blocks, edge[0], edge[1], drop * 0.78, EDGE)
		_quad(_blocks, edge[0] + drop * 0.78, edge[1], drop * 0.22, FOOT)
	_quad(_blocks, at + drop, down, across, EDGE)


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
