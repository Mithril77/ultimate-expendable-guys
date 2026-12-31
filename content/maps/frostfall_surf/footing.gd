extends Node3D
## Lets props stand on the sloping ice. They only fit the build grid, so the ice gets level steps that the rules see
## but nobody bumps into, and a block of ice fills the gap under whatever is placed on one.

const Course := preload("res://content/maps/frostfall_surf/course.gd")
const STEPS: Array[int] = [1, 2] ## Metres, up and across: what small props snap to, and the others.
const SINK: Array[float] = [0.25, 0.3] ## How far each may sink into the ice before it goes a step up instead.
const THICK := 0.01 ## Thin, so that neither a floor lying on a step nor a box reaching up to one counts as inside it.
const RIM := 0.1 ## How far the block sticks out from under the prop.
const TALLEST := 2.5 ## Of the blocks.

var _tracks: Array[Array] = [] ## The rows of corners of each stretch of ice.
var _guides: Array[StaticBody3D] = [] ## For each of STEPS, what the crosshair meets while placing.
var _blocks: Dictionary[int, Node3D] = {} ## Uid of a prop -> what it stands on, or null.
var _game: Match
var _look := StandardMaterial3D.new()


func _ready() -> void:
	_look.albedo_texture = Course.GLACIER
	_look.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	_look.metallic_specular = 0.15
	_look.uv1_triplanar = true
	_look.uv1_world_triplanar = true
	_look.uv1_scale = Vector3.ONE / Course.TEXTURE_SIZE
	for track: Dictionary in get_parent().get_node(^"Course").tracks:
		for stretch in Course.stretches(track):
			_tracks.append(Course.corners(track, stretch[0], stretch[1]))
	var steps := StaticBody3D.new()
	steps.name = "Steps"
	steps.collision_layer = 0
	steps.collision_mask = 0
	add_child(steps)
	for i in STEPS.size():
		var guide := StaticBody3D.new()
		guide.name = "Guide%d" % i
		guide.collision_layer = 0
		guide.collision_mask = 0
		_guides.append(guide)
		for step in _steps(STEPS[i], SINK[i]):
			_add_box(steps, AABB(step.position + Vector3.DOWN * THICK, step.size + Vector3.UP * THICK), true)
			# Deep, so that nobody can aim in under it. Only the crosshair of someone placing meets it.
			_add_box(guide, AABB(step.position + Vector3.DOWN * 3.0, step.size + Vector3.UP * 3.0), false)


func _physics_process(_delta: float) -> void:
	if _game == null:
		_game = get_tree().get_first_node_in_group(&"match") as Match
	if _game == null or _game.map != get_parent():
		return
	_guide_crosshair()
	var standing: Dictionary[int, bool] = {}
	for placed: Dictionary in _game.state.props:
		if placed.health <= 0:
			continue
		standing[placed.uid] = true
		if not _blocks.has(placed.uid):
			_blocks[placed.uid] = _support(placed)
	for uid: int in _blocks.keys():
		if not standing.has(uid):
			if _blocks[uid]:
				_blocks[uid].queue_free()
			_blocks.erase(uid)


## The guides are only there while nobody has a body that could bump into them. Ghosts pass through.
func _guide_crosshair() -> void:
	var data := _game.local_player_data()
	var wanted := -1
	if _game.state.phase == MatchState.Phase.PLACE and not data.is_empty() and Registry.props.has(data.prop):
		var def: PropDef = Registry.props[data.prop]
		if not def.snaps_to_tile() and not def.swings:
			wanted = 0 if def.is_small else 1
	for i in _guides.size():
		_guides[i].collision_layer = 1 if i == wanted else 0
		if _guides[i].is_inside_tree() != (i == wanted):
			if i == wanted:
				add_child(_guides[i])
			else:
				remove_child(_guides[i])


func _exit_tree() -> void:
	for guide in _guides:
		if not guide.is_inside_tree():
			guide.queue_free()


func _ice_at(at: Vector2) -> float:
	for rows in _tracks:
		var ice := Course.ice_at(rows, at)
		if ice > -INF:
			return ice
	return -INF


## The level steps over the ice, `size` metres apart, as flat boxes. Equal neighbours are one box, which is less to go through.
func _steps(size: int, sink: float) -> Array[AABB]:
	var levels: Dictionary[Vector2i, int] = {}
	for rows in _tracks:
		var left := INF
		var right := -INF
		for row: PackedVector3Array in rows:
			left = minf(left, row[0].x)
			right = maxf(right, row[-1].x)
		for x in range(floori(left / size), ceili(right / size)):
			for z in range(floori(rows[-1][0].z / size), ceili(rows[0][0].z / size)):
				var ice := Course.ice_at(rows, (Vector2(x, z) + Vector2.ONE / 2.0) * size)
				if ice > -INF:
					levels[Vector2i(x, z)] = ceili((ice - sink) / size)
	var found: Array[AABB] = []
	for from: Vector2i in levels.keys():
		if not levels.has(from):
			continue
		var level := levels[from]
		var same := func(at: Vector2i) -> bool: return levels.has(at) and levels[at] == level
		var wide := 1
		while same.call(from + Vector2i(wide, 0)):
			wide += 1
		var long := 1
		while range(wide).all(func(i: int) -> bool: return same.call(from + Vector2i(i, long))):
			long += 1
		for i in wide:
			for j in long:
				levels.erase(from + Vector2i(i, j))
		found.append(AABB(Vector3(from.x, level, from.y) * size, Vector3(wide, 0, long) * size))
	return found


## `only_rules` is for the rules alone. The others are for the crosshair or for players, and the rules skip them.
func _add_box(body: StaticBody3D, box: AABB, only_rules: bool) -> void:
	var shape := BoxShape3D.new()
	shape.size = box.size
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position = box.get_center()
	collision.disabled = only_rules
	if not only_rules:
		collision.add_to_group(FlatSurfaces.RULES_ONLY)
		collision.add_to_group(FlatSurfaces.BULK)
	body.add_child(collision)


## A block of ice from the slope up to the bottom of a prop, or null if it needs none.
func _support(placed: Dictionary) -> Node3D:
	var def: PropDef = Registry.props[placed.id]
	if def.floats or def.flies > 0 or def.outward(placed.rot) != Vector3i.UP:
		return null
	var base := def.transform_at(placed.cell, placed.rot).origin.y
	var foot := AABB()
	for part in def.bounds_at(placed.cell, placed.rot):
		if part.position.y < base + 0.3:
			foot = foot.merge(part) if foot.has_volume() else part
	if not foot.has_volume():
		return null
	foot = foot.grow(RIM)
	var middle := Vector2(foot.get_center().x, foot.get_center().z)
	var under := _ice_at(middle)
	var bottom := PackedVector3Array()
	var lowest := INF
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		var at := middle + corner * Vector2(foot.size.x, foot.size.z) / 2.0
		var ice := _ice_at(at)
		if ice == -INF: # Out over the edge.
			ice = under
		lowest = minf(lowest, ice)
		bottom.append(Vector3(at.x, minf(ice, base) - 0.3, at.y))
	if lowest == -INF or base - lowest < 0.05 or base - lowest > TALLEST:
		return null
	var gap := AABB(Vector3(middle.x, lowest, middle.y), Vector3(0.01, base - lowest, 0.01))
	# What stands on another prop needs no ice.
	for other: Dictionary in _game.state.props:
		if other.uid == placed.uid or other.health <= 0:
			continue
		for part: AABB in (Registry.props[other.id] as PropDef).bounds_at(other.cell, other.rot):
			if part.position.y < base - 0.3 and part.intersects(gap):
				return null
	return _block(bottom, base)


## Upright sides from these four corners up to a level top.
func _block(bottom: PackedVector3Array, top: float) -> StaticBody3D:
	var corners := bottom.duplicate()
	for corner in bottom:
		corners.append(Vector3(corner.x, top, corner.z))
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_smooth_group(-1)
	var faces: Array[Array] = [[4, 5, 6, 7]]
	for i in 4:
		faces.append([i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4])
	for face in faces:
		for k: int in [0, 1, 2, 0, 2, 3]:
			surface.add_vertex(corners[face[k]])
	surface.generate_normals()
	surface.set_material(_look)
	var visual := MeshInstance3D.new()
	visual.mesh = surface.commit()
	var hull := ConvexPolygonShape3D.new()
	hull.points = corners
	var collision := CollisionShape3D.new()
	collision.shape = hull
	var body := StaticBody3D.new()
	body.collision_mask = 0
	body.add_child(collision)
	body.add_child(visual)
	add_child(body)
	return body
