class_name Ragdoll
extends Node3D
## A dead body going limp. Each machine simulates its own, so where it lands can
## differ slightly. Nothing in the game may depend on it.

const CHARACTER := preload("res://core/player/model/character.glb")
const SOLID_MASK := 0b101

## Bone (or its name without _l / _r) -> [length, radius, mass, swing in degrees].
## Knees and elbows are hinges, so they list [min, max] bend instead, measured
## from the rest pose; negative is forward.
const PARTS := {
	hips = [0.14, 0.14, 12.0, 0.0],
	spine = [0.18, 0.13, 10.0, 20.0],
	chest = [0.26, 0.16, 16.0, 20.0],
	head = [0.30, 0.10, 5.0, 40.0],
	upper_arm = [0.262, 0.065, 3.0, 80.0],
	forearm = [0.267, 0.05, 2.0, [-110.0, 30.0]],
	hand = [0.18, 0.045, 1.0, 35.0],
	thigh = [0.36, 0.08, 8.0, 65.0],
	shin = [0.40, 0.06, 4.0, [0.0, 140.0]],
	foot = [0.2, 0.045, 1.5, 25.0],
}

const PULL := 30.0
const SLACK := 0.3 ## How far the hips may lie from the player before being pulled along.
const FALL_SLACK := 0.8

## The knocked out player this belongs to. The body is pulled along to stay near them.
var follow: Player
## Things that come off if the player dies.
var loose: Array[Node3D] = []

var _simulator: PhysicalBoneSimulator3D


func _physics_process(delta: float) -> void:
	if follow == null:
		return
	var gap: Vector3 = follow.global_position + Vector3.UP * 0.2 - _simulator.get_node(^"hips").global_position
	if absf(gap.y) < FALL_SLACK:
		gap.y = 0.0
	if gap.length() > SLACK:
		for part: String in ["hips", "spine", "chest"]:
			_simulator.get_node(part).linear_velocity += gap * PULL * delta


## They died: stop following, and leave the hat and items to the game.
func let_go(push: Vector3) -> void:
	follow = null
	for node in loose:
		node.queue_free()
	loose.clear()
	for part: PhysicalBone3D in _simulator.get_children():
		part.linear_velocity += push * 0.5


## Bone -> where it is in the world.
func bone_transforms() -> Dictionary[int, Transform3D]:
	var found: Dictionary[int, Transform3D] = {}
	for part: PhysicalBone3D in _simulator.get_children():
		found[part.get_bone_id()] = part.global_transform * part.body_offset.affine_inverse()
	return found


## Copies the pose of `source`, then lets go. `push` hits the upper body hardest, to topple it.
func start(source: Skeleton3D, twist: TorsoTwist, worn: Array, velocity: Vector3, push: Vector3) -> void:
	top_level = true
	var model: Node3D = CHARACTER.instantiate()
	add_child(model)
	model.get_node("AnimationPlayer").queue_free()
	var skeleton: Skeleton3D = model.find_child("Skeleton3D")
	global_transform = source.global_transform * (global_transform.affine_inverse() * skeleton.global_transform).affine_inverse()

	for cosmetic: CosmeticDef in worn:
		var holder := cosmetic.attach(skeleton)
		if cosmetic.slot == &"hat":
			loose.append(holder)

	# Built in the rest pose, because joint limits are measured from it.
	var simulator := PhysicalBoneSimulator3D.new()
	_simulator = simulator
	skeleton.add_child(simulator)
	for bone in skeleton.get_bone_count():
		if skeleton.get_bone_name(bone).trim_suffix("_l").trim_suffix("_r") in PARTS:
			simulator.add_child(_make_part(skeleton, bone))
	skeleton.add_child(HalfTurns.new())

	for bone in skeleton.get_bone_count():
		skeleton.set_bone_pose(bone, source.get_bone_pose(bone))
	twist.apply(skeleton)
	# Collarbones have no body of their own, so they go back to rest while the arms keep pointing the same way.
	for side: String in ["_l", "_r"]:
		var arm := skeleton.find_bone("upper_arm" + side)
		var collarbone := skeleton.find_bone("clavicle" + side)
		var turn := skeleton.get_bone_pose_rotation(collarbone) * skeleton.get_bone_pose_rotation(arm)
		skeleton.reset_bone_pose(collarbone)
		skeleton.set_bone_pose_rotation(arm, skeleton.get_bone_pose_rotation(collarbone).inverse() * turn)
	simulator.physical_bones_start_simulation()
	for part: PhysicalBone3D in simulator.get_children():
		var height := (part.global_position - global_position).dot(Vector3.UP)
		part.linear_velocity = velocity + push * clampf(height, 0.2, 1.6)


func _make_part(skeleton: Skeleton3D, bone: int) -> PhysicalBone3D:
	var bone_name := skeleton.get_bone_name(bone)
	var info: Array = PARTS[bone_name.trim_suffix("_l").trim_suffix("_r")]
	var part := PhysicalBone3D.new()
	part.name = bone_name
	part.bone_name = bone_name
	part.collision_layer = 0
	part.collision_mask = SOLID_MASK
	part.mass = info[2]
	part.friction = 0.8
	part.angular_damp = 1.0
	# Bones run along their own +Y.
	var middle: Vector3 = Vector3.UP * info[0] / 2.0
	part.body_offset = Transform3D(Basis.IDENTITY, middle)

	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = info[1]
	shape.shape.height = maxf(info[0], info[1] * 2.0)
	part.add_child(shape)

	if info[3] is Array:
		# Hinges turn around their Z, which is set to the axis that bends the limb forward.
		var rest := skeleton.get_bone_global_rest(bone).basis.orthonormalized()
		var axis := rest.y.cross(Vector3.FORWARD).normalized()
		part.joint_offset = Transform3D(rest.inverse() * Basis(rest.y, axis.cross(rest.y), axis), -middle)
		part.joint_type = PhysicalBone3D.JOINT_TYPE_HINGE
		part.set(&"joint_constraints/angular_limit_enabled", true)
		part.set(&"joint_constraints/angular_limit_lower", info[3][0])
		part.set(&"joint_constraints/angular_limit_upper", info[3][1])
	elif info[3] > 0.0:
		# Cones point along their X.
		part.joint_offset = Transform3D(Basis(Vector3.UP, Vector3.LEFT, Vector3.BACK), -middle)
		part.joint_type = PhysicalBone3D.JOINT_TYPE_CONE
		part.set(&"joint_constraints/swing_span", info[3])
		part.set(&"joint_constraints/twist_span", 25.0)
	return part
