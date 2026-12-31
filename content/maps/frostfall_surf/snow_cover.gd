extends Node3D
## A thin layer of snow that players wear trails into. Only for show: every machine draws its own.
## Trails are painted onto one picture of the whole map, and only where somebody moves; the shader puts it on the ground.

const Course := preload("res://content/maps/frostfall_surf/course.gd")
const Glacier := preload("res://content/maps/frostfall_surf/glacier.gd")
const SHADER := preload("res://content/maps/frostfall_surf/snow_cover.gdshader")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")

const REACH := 0.35 ## How far above the ground something can be and still touch the snow.
const STEP := 0.15 ## Metres between two marks of a trail.
const JUMP := 5.0 ## Anything that moves further than this in a frame was put there.
const BRUSH := 1.7 ## Size of a mark with its ridge, for each metre of the trail's radius, on either side.
const PLAYER_RADIUS := 0.4
const LIMB_RADIUS := 0.13
const TORSO_RADIUS := 0.2
const PIG_RADIUS := 0.25
const FASTER := 1.2 ## An animal on its feet that goes this many times as fast as it can walk is sliding,
const ASTRAY := 0.8 ## and so is one that doesn't go where it faces: this is the cosine of the angle between.
const SLIDE_LEAST := 0.4 ## Metres per second.
const LYING := 0.12 ## How far above the ground the bottom of a loose thing can be and still drag through the snow.
const SPRAY_SPEED := 4.0

@export var area := Rect2(-28, -126, 56, 236) ## Everywhere there is snow, in X and Z.
@export var pixels := 16 ## Of the picture, per metre.

var _picture := SubViewport.new()
var _painter := Node2D.new()
var _brush: ImageTexture
var _marks: Array[Rect2] = [] ## To paint this frame.
var _tracks: Array[Array] = [] ## The rows of corners of each stretch of ice.
var _last: Dictionary[int, Vector3] = {} ## Instance id -> where its last mark is.
var _sprays: Dictionary[int, CPUParticles3D] = {}
var _game: Match

@onready var _glacier: Glacier = get_parent().get_node(^"Glacier")
var _round := -1
var _wipes := true ## Whether all trails go.
var _paints := false ## Whether the picture is due to be drawn. Godot also asks for it by itself, when nobody would see it.


func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		set_process(false)
		return
	_picture.size = Vector2i(area.size * pixels)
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
	# The ground is there already; this only repaints it.
	_glacier.set_surface_override_material(_glacier.mesh.get_surface_count() - 1, _make_material(false))
	(get_parent().get_node(^"Course/Ice") as MeshInstance3D).material_override = _make_material(true)
	for track: Dictionary in get_parent().get_node(^"Course").tracks:
		for stretch in Course.stretches(track):
			_tracks.append(Course.corners(track, stretch[0], stretch[1]))


func _make_material(on_ice: bool) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = SHADER
	material.set_shader_parameter(&"trail", _picture.get_texture())
	material.set_shader_parameter(&"snow", SNOW)
	material.set_shader_parameter(&"ice", Course.ICE)
	material.set_shader_parameter(&"on_ice", on_ice)
	material.set_shader_parameter(&"area", Vector4(area.position.x, area.position.y, area.size.x, area.size.y))
	return material


func _process(_delta: float) -> void:
	if _game == null:
		_game = get_tree().get_first_node_in_group(&"match") as Match
	if _game and _game.map == get_parent():
		if _game.state.round_number != _round:
			_round = _game.state.round_number
			_freshen()
		for player: Player in _game.player_holder.get_children():
			var shows := player.is_seen() and player.form != Player.Form.GHOST
			var limp := player.limp_model()
			if shows and limp:
				_drag_body(limp)
				_spray(player, _is_in_snow(player.global_position, REACH))
			else:
				_spray(player, shows and _plough(player, player.global_position, PLAYER_RADIUS))
		for item: Node3D in _game.item_holder.get_children():
			if item is Pig:
				_drag_pig(item)
			else:
				_drag(item)
		for bit: RigidBody3D in _game.debris.get_children():
			if not bit.sleeping:
				_drag(bit)
	if _marks or _wipes:
		if _wipes:
			_picture.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
			_wipes = false
		_paints = true
		_painter.queue_redraw()
		_picture.render_target_update_mode = SubViewport.UPDATE_ONCE


## New snow everywhere.
func _freshen() -> void:
	_marks.clear()
	_last.clear()
	_wipes = true


## Leaves a trail from where `thing` was last. Returns whether it is in the snow at all.
func _plough(thing: Node3D, at: Vector3, radius: float) -> bool:
	if not _is_in_snow(at, REACH):
		_last.erase(thing.get_instance_id())
		return false
	if not _last.has(thing.get_instance_id()):
		_mark(at, radius)
	_trail(thing, at, radius)
	return true


func _is_in_snow(at: Vector3, reach: float) -> bool:
	var ground := ground_at(Vector2(at.x, at.z))
	return at.y <= ground + reach and at.y >= ground - 1.0


func _trail(thing: Node3D, at: Vector3, radius: float) -> void:
	var id := thing.get_instance_id()
	var from: Vector3 = _last.get(id, at)
	var gone := from.distance_to(at)
	if gone > JUMP:
		from = at
	var step := minf(STEP, radius)
	for i in int(gone / step) if gone <= JUMP else 0:
		from = from.move_toward(at, step)
		_mark(from, radius)
	_last[id] = from


## Loose things only leave a trail while they slide or roll, and nothing where they just lie.
func _slide(thing: Node3D, middle: Vector3, below: float, radius: float) -> void:
	var bottom := middle + Vector3.DOWN * below
	if _is_in_snow(bottom, LYING):
		_trail(thing, bottom, radius)
	else:
		_last.erase(thing.get_instance_id())


func _has_moved(thing: Node3D) -> bool:
	var last: Vector3 = _last.get(thing.get_instance_id(), Vector3.INF)
	var at := thing.global_position
	return Vector2(at.x - last.x, at.z - last.z).length_squared() > 0.0025 or last == Vector3.INF


## An item or a bit of a broken prop, with a trail as wide as itself.
func _drag(thing: Node3D) -> void:
	if not _has_moved(thing):
		return
	if not thing.has_meta(&"snow_mesh"):
		thing.set_meta(&"snow_mesh", thing.find_children("*", "MeshInstance3D", true, false).front())
	var mesh: MeshInstance3D = thing.get_meta(&"snow_mesh")
	if mesh == null:
		return
	var box := mesh.global_transform * mesh.get_aabb()
	var size := mesh.get_aabb().size * mesh.global_basis.get_scale()
	var widths := [size.x, size.y, size.z]
	widths.sort()
	_slide(thing, box.get_center(), box.size.y / 2.0, clampf(widths[1] / 2.0, 0.1, 0.45))


## Pigs, ponies and the Princess, who leave no trail when they walk.
func _drag_pig(pig: Pig) -> void:
	if PigModel.mood_of(pig.pig) == PigModel.Mood.AWAKE and not _slips(pig):
		_last.erase(pig.get_instance_id())
	else:
		_slide(pig, pig.global_position, MatchState.PIG_MIDDLE, PIG_RADIUS)


## Whether an animal on its feet goes somewhere that it isn't walking to.
func _slips(pig: Pig) -> bool:
	var speed := pig.speed() * Vector3(1, 0, 1)
	var walk := Pig.FLEE_SPEED if pig.def.is_person else Pig.WALK_SPEED
	return speed.length() > walk * FASTER or speed.length() > SLIDE_LEAST and speed.normalized().dot(-pig.global_basis.z) < ASTRAY


## Each part of a limp body by itself, so that limbs draw lines of their own, also once they are cut off.
func _drag_body(body: Ragdoll) -> void:
	for part: PhysicalBone3D in body.find_children("*", "PhysicalBone3D", true, false):
		var is_torso: bool = Ragdoll.BOXES.has(String(part.name))
		_slide(part, part.global_position, 0.15, TORSO_RADIUS if is_torso else LIMB_RADIUS)


func _mark(at: Vector3, radius: float) -> void:
	var half := Vector2.ONE * radius * BRUSH
	_marks.append(Rect2(Vector2(at.x, at.z) - half, half * 2.0))


func _paint() -> void:
	if not _paints:
		return
	_paints = false
	_painter.draw_set_transform_matrix(Transform2D(0.0, Vector2.ONE * pixels, 0.0, -area.position * pixels))
	for mark in _marks:
		_painter.draw_texture_rect(_brush, mark, false)
	_marks.clear()


## Red up to the radius of the trail, green out to the end of its ridge.
func _make_brush() -> ImageTexture:
	const SIZE := 32
	var image := Image.create_empty(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	for x in SIZE:
		for y in SIZE:
			var away := (Vector2(x, y) + Vector2.ONE * 0.5).distance_to(Vector2.ONE * SIZE / 2.0) / (SIZE / 2.0) * BRUSH
			image.set_pixel(x, y, Color(1.0 - smoothstep(0.75, 1.1, away), 1.0 - smoothstep(1.0, 1.45, away), 0))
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
	flake.size = Vector3.ONE * 0.045
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = Color("dfe7f1")
	flake.material = paint
	var spray := CPUParticles3D.new()
	spray.mesh = flake
	spray.amount = 14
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
	for terrace: Array in _glacier.terraces:
		if absf(at.x - terrace[0].x) <= terrace[1].x / 2.0 and absf(at.y - terrace[0].z) <= terrace[1].y / 2.0:
			return terrace[0].y
	for center: Vector3 in _glacier.plateaus:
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
