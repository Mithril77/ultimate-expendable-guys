class_name SkeletonModel
extends PigModel
## The Skeleton: the bones of the Skeleton skin, on the player's animations. They fly together when it comes to life and drop
## in a heap when it is knocked out or dead. Only for show: each machine works out its own.

const BONES: CosmeticDef = preload("res://content/cosmetics/skeleton/def.tres")
const RUN_SPEED := 5.2 ## What the running animation is made for, in m/s.
const SHUFFLE := 0.45 ## How much shorter its steps are than in that animation.
const FLIGHT := 0.6 ## Seconds that each bone takes to get to its place.
const ARC := 0.35 ## Metres that it goes up on its way.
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
var _rising := INF ## Seconds since then.
var _led := Vector3.ZERO ## How fast it went a moment ago, while apart.
var _speed_now := Vector3.ZERO
var _arm := ItemPose.new()
var _burned := false
var _worn: MeshInstance3D

@onready var _skeleton: Skeleton3D = find_children("*", "Skeleton3D")[0]
@onready var _animation: AnimationPlayer = find_children("*", "AnimationPlayer")[0]


func _ready() -> void:
	_worn = BONES.attach(_skeleton)
	_skeleton.add_child(_arm)
	for clip: String in ["idle", "run", "fall"]:
		_animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_animation.play(&"idle")
	_animation.advance(randf() * 4.0)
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


func tuck_in(_tucked: bool) -> void:
	pass


func snap() -> void:
	_arm.start(_def().bite)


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
		_animation.play(&"run", 0.2, running / RUN_SPEED / (1.0 - SHUFFLE))
	else:
		_animation.play(&"idle", 0.25)
	_skeleton.reset_bone_poses()
	_animation.advance(delta)
	if _animation.current_animation == "run":
		_shorten_steps()
	_arm.advance(delta)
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


## Brings the legs closer to standing straight.
func _shorten_steps() -> void:
	var hips := _skeleton.find_bone("hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_pose_position(hips).lerp(_skeleton.get_bone_rest(hips).origin, SHUFFLE))
	for part: String in ["thigh", "knee", "shin", "foot"]:
		for side: String in ["_l", "_r"]:
			var bone := _skeleton.find_bone(part + side)
			_skeleton.set_bone_pose_rotation(bone, _skeleton.get_bone_pose_rotation(bone).slerp(_skeleton.get_bone_rest(bone).basis.get_rotation_quaternion(), SHUFFLE))


func _any_way() -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1))


## Starts to put itself together, from wherever its bones lie.
func _rise() -> void:
	_rising = 0.0
	_from.clear()
	for body in _pieces:
		body.freeze = true
		_from.append(body.global_transform)
	_skeleton.hide()
	_drop_stars()
	Sfx.play(&"bones_rise", global_position + Vector3.UP * 0.5)


## From the feet up, until all of them are in place.
func _fly() -> void:
	var last := maxf(_def().rise - FLIGHT, 0.0)
	for i in _pieces.size():
		var bone: int = _cut_up[i].bone
		var start := last * clampf(_skeleton.get_bone_global_rest(bone).origin.y / 1.5, 0.0, 1.0)
		var share := smoothstep(0.0, 1.0, (_rising - start) / FLIGHT)
		var goal := _place(i)
		var at := _from[i].interpolate_with(goal, share)
		at.origin += Vector3.UP * ARC * sin(PI * share)
		_pieces[i].global_transform = at
	if _rising >= _def().rise:
		for body in _pieces:
			body.queue_free()
		_pieces.clear()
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
	_stars.head = _pieces[_cut_up.find_custom(func(piece: Dictionary) -> bool: return _skeleton.get_bone_name(piece.bone) == "head")]
	add_child(_stars)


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
