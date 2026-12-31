extends Node3D
## Loose snow that players plough trails through. Only for show: every machine draws its own, and nothing collides with it.
## Trails are painted onto one picture of the whole map, and only where somebody moves; the shader sinks the snow there.

const Course := preload("res://content/maps/frostfall_surf/course.gd")
const Glacier := preload("res://content/maps/frostfall_surf/glacier.gd")
const SHADER := preload("res://content/maps/frostfall_surf/snow_cover.gdshader")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")

const AREA := Rect2(-28, -126, 56, 236) ## Everywhere there is snow, in X and Z.
const PIXELS := 8 ## Of the picture, per metre.
const DEEP := 0.24 ## Metres of snow on the terraces.
const POWDER := 0.13 ## And on the ice.
const EASE := 6.0 ## Metres from the one to the other.
const NEAR := 38.0 ## Snow further away is drawn with far fewer triangles.
const REACH := 0.35 ## How far above the ground something can be and still touch the snow.
const STEP := 0.15 ## Metres between two marks of a trail.
const JUMP := 5.0 ## Anything that moves further than this in a frame was put there.
const BRUSH := 2.1 ## Size of a mark with its ridge, for each metre of the trail's radius, on either side.
const PLAYER_RADIUS := 0.45
const ITEM_RADIUS := 0.25
const SPRAY_SPEED := 4.0

var _material := ShaderMaterial.new()
var _picture := SubViewport.new()
var _painter := Node2D.new()
var _brush: ImageTexture
var _marks: Array[Rect2] = [] ## Round ones and square ones, to paint this frame.
var _clearings: Array[Rect2] = []
var _tracks: Array[Array] = [] ## The rows of corners of each stretch of ice.
var _last: Dictionary[int, Vector3] = {} ## Instance id -> where its last mark is.
var _sprays: Dictionary[int, CPUParticles3D] = {}
var _game: Match
var _round := -1
var _paints := false ## Whether the picture is due to be drawn. Godot also asks for it by itself, when nobody would see it.


func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		set_process(false)
		return
	_picture.size = Vector2i(AREA.size * PIXELS)
	_picture.disable_3d = true
	_picture.transparent_bg = true
	_picture.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
	_picture.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_picture)
	var adding := CanvasItemMaterial.new()
	adding.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_painter.material = adding
	_painter.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_painter.draw.connect(_paint)
	_picture.add_child(_painter)
	_brush = _make_brush()
	_material.shader = SHADER
	_material.set_shader_parameter(&"trail", _picture.get_texture())
	_material.set_shader_parameter(&"snow", SNOW)
	_material.set_shader_parameter(&"area", Vector4(AREA.position.x, AREA.position.y, AREA.size.x, AREA.size.y))
	_material.set_shader_parameter(&"full_depth", DEEP)
	for terrace in Glacier.TERRACES:
		_cover_shelf(terrace[0], terrace[1])
	for center in Glacier.PLATEAUS:
		_cover_shelf(center, Vector2(8, 8))
	for track in Course.TRACKS:
		for stretch in Course.stretches(track):
			_cover_ice(track, stretch)
	_freshen()


func _process(_delta: float) -> void:
	if _game == null:
		_game = get_tree().get_first_node_in_group(&"match") as Match
		if _game:
			_game.prop_holder.child_entered_tree.connect(_on_prop_added)
	if _game and _game.map == get_parent():
		if _game.state.round_number != _round:
			_round = _game.state.round_number
			_freshen()
		for player: Player in _game.player_holder.get_children():
			var ploughs := player.is_seen() and player.form != Player.Form.GHOST and _plough(player, player.global_position, PLAYER_RADIUS)
			_spray(player, ploughs)
		for item: Node3D in _game.item_holder.get_children():
			_plough(item, item.global_position, ITEM_RADIUS)
	if _marks or _clearings:
		_paints = true
		_painter.queue_redraw()
		_picture.render_target_update_mode = SubViewport.UPDATE_ONCE


## New snow, apart from round the banners and under what people have built.
func _freshen() -> void:
	_marks.clear()
	_clearings.clear()
	_last.clear()
	_picture.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	for banner: Node3D in [get_parent().get_node(^"Start"), get_parent().get_node(^"Finish")]:
		_mark(banner.position, 2.2)
	if _game:
		for prop: Node3D in _game.prop_holder.get_children():
			_clear_under(prop)


## Leaves a trail from where `thing` was last. Returns whether it is in the snow at all.
func _plough(thing: Node3D, at: Vector3, radius: float) -> bool:
	var id := thing.get_instance_id()
	var ground := ground_at(Vector2(at.x, at.z))
	if at.y > ground + REACH or at.y < ground - 1.0:
		_last.erase(id)
		return false
	var from: Vector3 = _last.get(id, at)
	var gone := from.distance_to(at)
	if gone > JUMP or not _last.has(id):
		_mark(at, radius)
		_last[id] = at
	elif gone >= STEP:
		var count := int(gone / STEP)
		for i in count:
			from = from.move_toward(at, STEP)
			_mark(from, radius)
		_last[id] = from
	return true


func _mark(at: Vector3, radius: float) -> void:
	var half := Vector2.ONE * radius * BRUSH
	_marks.append(Rect2(Vector2(at.x, at.z) - half, half * 2.0))


func _on_prop_added(prop: Node3D) -> void:
	_clear_under.call_deferred(prop)


## Nothing anyone builds may be hidden by the snow, least of all a trap.
func _clear_under(prop: Node3D) -> void:
	if not is_instance_valid(prop) or not prop.is_inside_tree():
		return
	for part: MeshInstance3D in prop.find_children("*", "MeshInstance3D", true, false):
		var box := part.global_transform * part.get_aabb()
		var ground := ground_at(Vector2(box.get_center().x, box.get_center().z))
		if box.position.y < ground + REACH and box.end.y > ground - 0.5:
			_clearings.append(Rect2(box.position.x, box.position.z, box.size.x, box.size.z).grow(0.15))


func _paint() -> void:
	if not _paints:
		return
	_paints = false
	_painter.draw_set_transform_matrix(Transform2D(0.0, Vector2.ONE * PIXELS, 0.0, -AREA.position * PIXELS))
	for mark in _marks:
		_painter.draw_texture_rect(_brush, mark, false)
	for clearing in _clearings:
		_painter.draw_rect(clearing, Color(1, 1, 0))
	_marks.clear()
	_clearings.clear()


## Red up to the radius of the trail, green out to the end of its ridge.
func _make_brush() -> ImageTexture:
	const SIZE := 32
	var image := Image.create_empty(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	for x in SIZE:
		for y in SIZE:
			var away := (Vector2(x, y) + Vector2.ONE * 0.5).distance_to(Vector2.ONE * SIZE / 2.0) / (SIZE / 2.0) * BRUSH
			image.set_pixel(x, y, Color(1.0 - smoothstep(0.8, 1.25, away), 1.0 - smoothstep(1.35, 2.0, away), 0))
	return ImageTexture.create_from_image(image)


func _spray(player: Player, ploughs: bool) -> void:
	var id := player.get_instance_id()
	var speed := player.velocity.length()
	var flying := ploughs and speed > SPRAY_SPEED
	if not _sprays.has(id):
		if not flying:
			return
		_sprays[id] = _make_spray()
		player.tree_exiting.connect(func() -> void:
			_sprays[id].queue_free()
			_sprays.erase(id))
	var spray := _sprays[id]
	spray.emitting = flying
	if flying:
		spray.global_position = player.global_position + Vector3.UP * 0.1
		spray.direction = player.velocity.normalized() + Vector3.UP * 1.2
		spray.initial_velocity_min = speed * 0.15
		spray.initial_velocity_max = speed * 0.4


func _make_spray() -> CPUParticles3D:
	var flake := BoxMesh.new()
	flake.size = Vector3.ONE * 0.07
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = Color("dfe7f1")
	flake.material = paint
	var spray := CPUParticles3D.new()
	spray.mesh = flake
	spray.amount = 28
	spray.lifetime = 0.55
	spray.spread = 40.0
	spray.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	spray.emission_sphere_radius = 0.3
	spray.scale_amount_min = 0.4
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spray.emitting = false
	add_child(spray)
	return spray


## How high the solid ground is here, or -INF where there is none.
func ground_at(at: Vector2) -> float:
	for terrace in Glacier.TERRACES:
		if absf(at.x - terrace[0].x) <= terrace[1].x / 2.0 and absf(at.y - terrace[0].z) <= terrace[1].y / 2.0:
			return terrace[0].y
	for center in Glacier.PLATEAUS:
		if absf(at.x - center.x) <= 4.0 and absf(at.y - center.z) <= 4.0:
			return center.y
	for rows in _tracks:
		var along: float = inverse_lerp(rows[0][0].z, rows[-1][0].z, at.y) * (rows.size() - 1)
		if along < 0.0 or along > rows.size() - 1:
			continue
		var i := mini(int(along), rows.size() - 2)
		for j in Course.COLUMNS.size() - 1:
			var left: Vector3 = rows[i][j].lerp(rows[i + 1][j], along - i)
			var right: Vector3 = rows[i][j + 1].lerp(rows[i + 1][j + 1], along - i)
			if at.x >= left.x and at.x <= right.x:
				return lerpf(left.y, right.y, inverse_lerp(left.x, right.x, at.x))
	return -INF


func _cover_shelf(top: Vector3, size: Vector2) -> void:
	# It thins out toward the edges, except where a track leads on.
	var depth := func(at: Vector3) -> float:
		if absf(at.x - top.x) >= size.x / 2.0 - 0.01:
			return 0.0
		if absf(at.z - top.z) >= size.y / 2.0 - 0.01:
			for track in Course.TRACKS:
				if is_equal_approx(at.z, track.from) and is_equal_approx(top.y, track.top) and absf(at.x - track.x) <= track.half:
					return DEEP
			return 0.0
		return DEEP
	var corner := top - Vector3(size.x, 0, size.y) / 2.0
	for i in int(size.x / 8):
		for j in ceili(size.y / 8):
			var patches: Array[Array] = []
			for x in 2:
				for z in mini(2, int(size.y / 4) - j * 2):
					var a := corner + Vector3(i * 8 + x * 4, 0, j * 8 + z * 4)
					patches.append([a, a + Vector3(4, 0, 0), a + Vector3(4, 0, 4), a + Vector3(0, 0, 4), 1.0 if (i * 2 + x + j * 2 + z) % 2 == 0 else 0.0])
			_add_chunk(patches, 16, 4, depth, 0.0)


func _cover_ice(track: Dictionary, stretch: Array) -> void:
	var rows := Course.corners(track, stretch[0], stretch[1])
	_tracks.append(rows)
	var depth := func(at: Vector3) -> float:
		if at.z <= stretch[1] + 0.01 or at.z >= stretch[0] - 0.01 and stretch[0] != track.from:
			return 0.0
		return lerpf(DEEP, POWDER, clampf((track.from - at.z) / EASE, 0.0, 1.0))
	for start in range(0, rows.size() - 1, 3):
		var patches: Array[Array] = []
		for i in range(start, mini(start + 3, rows.size() - 1)):
			for j in Course.COLUMNS.size() - 1:
				patches.append([rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j], float((i + j) % 2)])
		_add_chunk(patches, 8, 2, depth, 1.0)


## Each patch is four corners and its tone. Up close it is split into `fine` parts each way, far away into `coarse`.
func _add_chunk(patches: Array[Array], fine: int, coarse: int, depth: Callable, ice: float) -> void:
	for parts: int in [fine, coarse]:
		var points := PackedVector3Array()
		var colors := PackedColorArray()
		var indices := PackedInt32Array()
		for patch in patches:
			var a: Vector3 = patch[0]
			var b: Vector3 = patch[1]
			var c: Vector3 = patch[2]
			var d: Vector3 = patch[3]
			var first := points.size()
			for i in parts + 1:
				var t := float(i) / parts
				for j in parts + 1:
					var s := float(j) / parts
					# Along the same two triangles as the ground, or that would stick out.
					var at := a + (b - a) * s + (c - b) * t if s >= t else a + (d - a) * t + (c - d) * s
					points.append(at)
					colors.append(Color(depth.call(at) / DEEP, ice, patch[4]))
					if i < parts and j < parts:
						var k := first + i * (parts + 1) + j
						indices.append_array([k, k + 1, k + parts + 2, k, k + parts + 2, k + parts + 1])
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var chunk := MeshInstance3D.new()
		chunk.mesh = mesh
		chunk.material_override = _material
		chunk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		chunk.extra_cull_margin = 0.5
		if parts == fine:
			chunk.visibility_range_end = NEAR
		else:
			chunk.visibility_range_begin = NEAR
		add_child(chunk)
