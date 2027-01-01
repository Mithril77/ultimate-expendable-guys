class_name SkeletonModel
extends PigModel
## The Skeleton: the bones of the Skeleton skin, on the player's crouching animations, hunched and twitching. They fly together when it comes to life and drop
## in a heap when it is knocked out or dead. Only for show: each machine works out its own.

const BONES: CosmeticDef = preload("res://content/cosmetics/skeleton/def.tres")
const WALK := 3.2 ## What the walking animation is made for, in m/s.
const RISEN := 0.74 ## How much its legs are straighter than in that one.
const TOES := 0.16 ## Metres that they are in front of its ankles.
const STEPS := 1.5 ## How much faster it takes them, because they are shorter.
const HUNCH := 13.0 ## Degrees that it bends forward at each of two places in its back,
const LUNGE := 4.0 ## and this much more at speed.
const SWAY := 9.0 ## Degrees that it lurches from side to side.
const TWITCH := Vector2(0.15, 1.3) ## Seconds between jerks of its head.
const CLAWS := {fingers = 38.0, tips = 42.0, thumb = 15.0, thumb_out = 20.0}
## Where the upper arm and the forearm point, for its right side. `turn` is degrees that its chest turns left.
const DANGLING := {turn = 0.0, arm = Vector3(0.55, -0.8, -0.1), fore = Vector3(-0.15, -0.55, -0.8)}
const REACHING := {turn = 0.0, arm = Vector3(0.45, -0.35, -0.8), fore = Vector3(-0.1, 0.3, -0.95)}
## Share of the attack -> pose: a rake from high behind its shoulder, down across the front.
const RAKE := {
	0.0: DANGLING,
	0.2: {turn = -35.0, arm = Vector3(0.75, 0.6, 0.35), fore = Vector3(0.15, 0.95, 0.1)},
	0.36: {turn = 20.0, arm = Vector3(0.15, 0.1, -1.0), fore = Vector3(-0.1, -0.05, -1.0)},
	0.55: {turn = 45.0, arm = Vector3(-0.3, -0.6, -0.75), fore = Vector3(-0.6, -0.65, -0.45)},
	1.0: DANGLING,
}
const SOCKET := Vector3(0.034, 1.683, -0.1) ## Where its right eye is, standing.
const FLIGHT := 0.45 ## Seconds that each bone takes to get to its place.
const SWIRL := 0.55 ## Metres that it strays on its way there.
const ORDERLY := 0.35 ## How much they go from the feet up, instead of at random.
const SCATTER := 1.6
const KNOCKED := 2.0 ## A sudden gain in speed like this is a blow or a blast, in m/s. It takes the heap along.
const HEAPED := Vector3(0.22, 0.12, 0.2) ## How far apart they start, from the middle.
## Smaller bones stay together with these. The rest of a name is its side.
const JOINED := {
	shoulder = "upper_arm", elbow = "forearm", thumb = "hand", fingers = "hand", tips = "hand", knee = "shin",
}

@export var heap := Vector3.ZERO ## Where its bones come from at first.

static var _cut_up: Array[Dictionary] = [] ## {bone, mesh, middle, size} of each piece, in the space of its bone.

var _pieces: Array[RigidBody3D] = [] ## In the order of _cut_up. Only there while they are apart.
var _from: Array[Transform3D] = [] ## Where each was when they began to fly together.
var _glow: Node3D ## The eyes of its loose skull, while it rises.
var _rising := INF ## Seconds since then.
var _led := Vector3.ZERO ## How fast it went a moment ago, while apart.
var _speed_now := Vector3.ZERO
var _wild: Array[Dictionary] = [] ## {late, way, turns, spin} of each: how it flies.
var _arm := ItemPose.new() ## Only for posing its arms: it does nothing by itself.
var _attack := INF ## Seconds since it last struck.
var _is_left := false ## With which hand.
var _reach := 0.0
var _jerk := Basis.IDENTITY ## How its head is cocked,
var _cocked := Basis.IDENTITY ## on its way there,
var _next_jerk := 0.0
var _burned := false
var _dangling: Dictionary = DANGLING ## How it holds its arms, and
var _reaching: Dictionary = REACHING ## when it is after someone.
var _twitch := TWITCH
var _twitch_rate := 28.0 ## How suddenly its head goes.
var _hunch := HUNCH
var _eye_at := SOCKET
var _ember := Color("ff2a12") ## What its eyes are like, and
var _halo := Color(1.0, 0.1, 0.03) ## what they shine.
var _worn: MeshInstance3D

@onready var _skeleton: Skeleton3D = find_children("*", "Skeleton3D")[0]
@onready var _animation: AnimationPlayer = find_children("*", "AnimationPlayer")[0]


func _ready() -> void:
	_start_moving()
	_worn = BONES.attach(_skeleton)
	_light_eyes()
	if _cut_up.is_empty():
		_cut_up = _split(_worn)
	if mood == Mood.AWAKE:
		_come_apart()
		for body in _pieces: # In its box.
			body.global_transform = global_transform * Transform3D(Basis.from_euler(Vector3(randf(), randf(), randf()) * TAU),
				heap + HEAPED * Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)))
		_rise()
	else:
		_fall_apart()


func _light_eyes() -> void:
	var holder := BoneAttachment3D.new()
	_skeleton.add_child(holder)
	holder.bone_name = "head"
	holder.add_child(_make_eyes(Vector3.ZERO))


func _start_moving() -> void:
	_skeleton.add_child(_arm)
	for clip: String in ["crouch", "crouch_walk", "fall"]:
		_animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_animation.play(&"crouch")
	_animation.advance(randf() * 4.0)


func tuck_in(_tucked: bool) -> void:
	pass


func snap() -> void:
	_attack = 0.0
	_is_left = not _is_left


func show_pig(pig: Dictionary) -> void:
	var before := mood
	mood = mood_of(pig)
	_burned = pig.has("burned")
	if not is_node_ready() or mood == before:
		return
	if mood == Mood.AWAKE:
		_rise()
	elif before == Mood.AWAKE:
		_fall_apart()
	if mood == Mood.DEAD:
		_die()


func _def() -> EnemyDef:
	return (get_parent() as Pig).def.enemy


func _process(delta: float) -> void:
	var moved := (global_position - _was_at) / maxf(delta, 0.001) if _was_at.is_finite() else Vector3.ZERO
	_was_at = global_position
	_speed_now = _speed_now.lerp(moved, 1.0 - exp(-10.0 * delta))
	if mood != Mood.AWAKE:
		return
	var running := Vector2(_speed_now.x, _speed_now.z).length()
	if absf(_speed_now.y) > 2.5:
		_animation.play(&"fall", 0.15)
	elif running > 0.4:
		_animation.play(&"crouch_walk", 0.15, running / WALK * STEPS)
	else:
		_animation.play(&"crouch", 0.25)
	_skeleton.reset_bone_poses()
	_animation.advance(delta)
	_stoop(delta, clampf(running / _def().speed, 0.0, 1.0))
	if not _pieces.is_empty():
		_rising += delta
		_fly()
		return
	_next_oink -= delta
	if _next_oink <= 0.0:
		_next_oink = randf_range(3.0, 9.0)
		Sfx.play(idle_sound, global_position + Vector3.UP)


func _physics_process(_delta: float) -> void:
	var body := get_parent() as Pig
	if mood == Mood.AWAKE or body == null:
		return
	var change := body.speed() - _led
	_led = body.speed()
	if change.length() > KNOCKED and _led.length() > KNOCKED: # Not when it lands.
		for piece in _pieces:
			piece.sleeping = false
			piece.linear_velocity += change * randf_range(0.5, 1.1)
			piece.angular_velocity += _any_way() * change.length()


## Makes a wretch of someone crouching. `hurry`: 0 to 1, how close it is to its top speed.
func _stoop(delta: float, hurry: float) -> void:
	var hips := _skeleton.find_bone("hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_pose_position(hips).lerp(_skeleton.get_bone_rest(hips).origin, RISEN))
	for part: String in ["hips", "thigh_l", "thigh_r", "knee_l", "knee_r", "shin_l", "shin_r", "foot_l", "foot_r"]:
		var bone := _skeleton.find_bone(part)
		_skeleton.set_bone_pose_rotation(bone, _skeleton.get_bone_pose_rotation(bone).slerp(_skeleton.get_bone_rest(bone).basis.get_rotation_quaternion(), RISEN))
	_plant_feet()
	_phase += delta * lerpf(1.7, 7.0, hurry)
	_attack += delta
	_reach = move_toward(_reach, hurry, 4.0 * delta)
	var share := _attack / _def().bite.duration
	var raking := share < 1.0
	var rake := _arm._pose_at(RAKE, share) if raking else _dangling
	var turn: float = -rake.turn if _is_left else rake.turn

	_next_jerk -= delta
	if _next_jerk <= 0.0:
		_next_jerk = randf_range(_twitch.x, _twitch.y)
		_jerk = Basis.from_euler(Vector3(randf_range(-0.15, 0.2), randf_range(-0.35, 0.35), randf_range(-0.55, 0.55)))
	_cocked = _cocked.slerp(_jerk, 1.0 - exp(-_twitch_rate * delta))
	var head := _skeleton.find_bone("head")
	var bent := Basis(Vector3.FORWARD, deg_to_rad(SWAY) * sin(_phase)) * Basis(Vector3.LEFT, deg_to_rad(_hunch + LUNGE * hurry + 2.0 * sin(_phase * 2.0)))
	for part: String in ["spine", "chest"]:
		var bone := _skeleton.find_bone(part)
		_arm._turn(_skeleton, bone, Basis(Vector3.UP, deg_to_rad(turn) / 2.0) * bent * _skeleton.get_bone_global_pose(bone).basis)
	_arm._turn(_skeleton, head, _cocked * _skeleton.get_bone_global_rest(head).basis) # Always at whoever is in front.

	for side: String in ["_l", "_r"]:
		var way := -1.0 if side == "_l" else 1.0
		var mirror := Vector3(way, 1, 1)
		var grope := 0.18 * sin(_phase * 1.3 + way)
		var arm: Vector3 = _dangling.arm.slerp(_reaching.arm.normalized(), _reach * (0.75 - 0.25 * way)) + Vector3(0, grope, 0)
		var fore: Vector3 = _dangling.fore.slerp(_reaching.fore.normalized(), _reach * (0.75 - 0.25 * way)) + Vector3(0, -grope, 0)
		if raking and (side == "_l") == _is_left:
			var much := smoothstep(0.0, 0.1, share) * smoothstep(1.0, 0.75, share)
			arm = arm.normalized().slerp(rake.arm.normalized(), much)
			fore = fore.normalized().slerp(rake.fore.normalized(), much)
		_arm._pose_arm(_skeleton, side, arm * mirror, fore * mirror, 1.0, false)
		_arm._pose_fingers(_skeleton, side, CLAWS, 1.0)


## Raises or lowers it until its lower foot is on the ground, now that its legs bend less than they were made to.
func _plant_feet() -> void:
	var lowest := INF
	for side: String in ["_l", "_r"]:
		var foot := _skeleton.find_bone("foot" + side)
		var rest := _skeleton.get_bone_global_rest(foot)
		var pose := _skeleton.get_bone_global_pose(foot)
		for sole: Vector3 in [Vector3(rest.origin.x, 0, rest.origin.z), Vector3(rest.origin.x, 0, rest.origin.z - TOES)]:
			lowest = minf(lowest, (pose * (rest.affine_inverse() * sole)).y)
	var hips := _skeleton.find_bone("hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_pose_position(hips) + Vector3.DOWN * lowest)


## Two burning points, for whatever its head is. `middle` is where that is in the space of its bone.
func _make_eyes(middle: Vector3) -> Node3D:
	var eyes := Node3D.new()
	eyes.transform = Transform3D(Basis.IDENTITY, -middle) * _skeleton.get_bone_global_rest(_skeleton.find_bone("head")).affine_inverse()
	var ember := StandardMaterial3D.new()
	ember.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ember.albedo_color = _ember
	var ball := SphereMesh.new()
	ball.radius = 0.011
	ball.height = 0.022
	ball.radial_segments = 8
	ball.rings = 4
	ball.material = ember
	var fade := Gradient.new()
	fade.set_color(0, Color(_halo, 0.75))
	fade.set_color(1, Color(_halo, 0.0))
	var picture := GradientTexture2D.new()
	picture.gradient = fade
	picture.width = 32
	picture.height = 32
	picture.fill = GradientTexture2D.FILL_RADIAL
	picture.fill_from = Vector2(0.5, 0.5)
	picture.fill_to = Vector2(0.5, 0.0)
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	glow.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	glow.albedo_texture = picture
	var halo := QuadMesh.new()
	halo.size = Vector2.ONE * 0.085
	halo.material = glow
	for side: float in [-1.0, 1.0]:
		for mesh: Mesh in [ball, halo]:
			var eye := MeshInstance3D.new()
			eye.mesh = mesh
			eye.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			eye.position = _eye_at * Vector3(side, 1, 1) + (Vector3.FORWARD * 0.01 if mesh == halo else Vector3.ZERO)
			eyes.add_child(eye)
	return eyes


func _any_way() -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1))


## Starts to put itself together, from wherever its bones lie.
func _rise() -> void:
	_rising = 0.0
	_attack = INF
	_from.clear()
	_wild.clear()
	for i in _pieces.size():
		_pieces[i].freeze = true
		_from.append(_pieces[i].global_transform)
		_wild.append({late = randf(), way = _any_way().normalized(), turns = randf_range(0.6, 1.6) * (1.0 if randf() < 0.5 else -1.0), spin = randf_range(6.0, 16.0)})
		if i == _skull():
			_glow = _make_eyes(_cut_up[i].middle)
			_pieces[i].add_child(_glow)
	_skeleton.hide()
	_drop_stars()
	Sfx.play(&"bones_rise", global_position + Vector3.UP * 0.5)


## Each whirls to its place at its own time, and snaps in.
func _fly() -> void:
	var last := maxf(_def().rise - FLIGHT, 0.0)
	for i in _pieces.size():
		var wild := _wild[i]
		var order := clampf(_skeleton.get_bone_global_rest(_cut_up[i].bone).origin.y / 1.5, 0.0, 1.0)
		var share := clampf((_rising - last * lerpf(wild.late, order, ORDERLY)) / FLIGHT, 0.0, 1.0)
		var there := ease(share, 2.2)
		var at := _from[i].interpolate_with(_place(i), there)
		var out: Vector3 = Vector3(wild.way.x, 0, wild.way.z).rotated(Vector3.UP, TAU * wild.turns * share)
		at.origin += (out + Vector3.UP * absf(wild.way.y)) * SWIRL * sin(PI * share)
		at.basis = at.basis * Basis(wild.way, wild.spin * share * (1.0 - there))
		_pieces[i].global_transform = at
	if _rising >= _def().rise:
		for body in _pieces:
			body.queue_free()
		_pieces.clear()
		_glow = null
		_skeleton.show()


## Where a piece is while it is on the body.
func _place(i: int) -> Transform3D:
	var piece := _cut_up[i]
	return (_skeleton.global_transform * _skeleton.get_bone_global_pose(piece.bone)).orthonormalized() * Transform3D(Basis.IDENTITY, piece.middle)


func _come_apart() -> void:
	for i in _cut_up.size():
		var body := RigidBody3D.new()
		body.top_level = true
		body.collision_layer = 0
		body.collision_mask = Player.SOLID_MASK
		body.angular_damp = 2.0
		body.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
		body.freeze = true
		var shape := CollisionShape3D.new()
		shape.shape = BoxShape3D.new()
		shape.shape.size = _cut_up[i].size
		body.add_child(shape)
		var model := MeshInstance3D.new()
		model.mesh = _cut_up[i].mesh
		model.set_surface_override_material(0, _worn.get_active_material(0))
		body.add_child(model)
		add_child(body)
		body.global_transform = _place(i)
		_pieces.append(body)


func _fall_apart() -> void:
	if _pieces.is_empty():
		_come_apart()
	_skeleton.hide()
	if _glow:
		_glow.queue_free()
		_glow = null
	var body := get_parent() as Pig
	_led = body.speed() if body else Vector3.ZERO
	for piece in _pieces:
		piece.freeze = false
		piece.linear_velocity = _led + _any_way() * SCATTER
		piece.angular_velocity = _any_way() * SCATTER * 3.0
	if mood == Mood.DEAD:
		_die()
		return
	_stars = StarRing.new()
	_stars.head = _pieces[_skull()]
	add_child(_stars)


func _skull() -> int:
	return _cut_up.find_custom(func(piece: Dictionary) -> bool: return _skeleton.get_bone_name(piece.bone) == "head")


func _die() -> void:
	_drop_stars()
	if _burned:
		_burned = false
		Burn.blacken(self)
		var smoke := Burn.plume()
		smoke.position.y = 0.2
		add_child(smoke)


func _drop_stars() -> void:
	if _stars:
		_stars.queue_free()
		_stars = null


## Every triangle goes to the bone that moves its first corner most.
func _split(worn: MeshInstance3D) -> Array[Dictionary]:
	var builders: Dictionary[int, Dictionary] = {}
	for part: MeshInstance3D in [worn] + worn.find_children("*", "MeshInstance3D", true, false):
		var data := part.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = data[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = data[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = data[Mesh.ARRAY_WEIGHTS]
		var order: PackedInt32Array = data[Mesh.ARRAY_INDEX]
		var each := bones.size() / points.size()
		for i in range(0, order.size(), 3):
			var first := order[i] * each
			var most := first
			for k in range(first, first + each):
				if weights[k] > weights[most]:
					most = k
			var bone := _main_bone(part.skin, bones[most])
			if not builders.has(bone):
				builders[bone] = {points = PackedVector3Array(), normals = PackedVector3Array(), uvs = PackedVector2Array(), uv2s = PackedVector2Array()}
			var to_bone := _skeleton.get_bone_global_rest(bone).affine_inverse()
			for k in 3:
				var n := order[i + k]
				builders[bone].points.append(to_bone * points[n])
				builders[bone].normals.append(to_bone.basis * data[Mesh.ARRAY_NORMAL][n])
				builders[bone].uvs.append(data[Mesh.ARRAY_TEX_UV][n])
				if data[Mesh.ARRAY_TEX_UV2] != null:
					builders[bone].uv2s.append(data[Mesh.ARRAY_TEX_UV2][n])
	var found: Array[Dictionary] = []
	for bone in builders:
		var built := builders[bone]
		var box := AABB(built.points[0], Vector3.ZERO)
		for point: Vector3 in built.points:
			box = box.expand(point)
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = Transform3D(Basis.IDENTITY, -box.get_center()) * (built.points as PackedVector3Array)
		arrays[Mesh.ARRAY_NORMAL] = built.normals
		arrays[Mesh.ARRAY_TEX_UV] = built.uvs
		if not built.uv2s.is_empty():
			arrays[Mesh.ARRAY_TEX_UV2] = built.uv2s
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		found.append({bone = bone, mesh = mesh, middle = box.get_center(), size = box.size.maxf(0.03)})
	return found


func _main_bone(skin: Skin, bind: int) -> int:
	var bone_name := String(skin.get_bind_name(bind))
	if bone_name == "":
		bone_name = _skeleton.get_bone_name(skin.get_bind_bone(bind))
	var side := bone_name.right(2) if bone_name.right(2) in ["_l", "_r"] else ""
	var main := bone_name.trim_suffix(side)
	if main == "clavicle":
		return _skeleton.find_bone("chest")
	return _skeleton.find_bone(JOINED.get(main, main) + side)
