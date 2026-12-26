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


## Copies the pose of `source`, then lets go. `push` hits the upper body hardest, to topple it.
func start(source: Skeleton3D, twist: TorsoTwist, worn: Array, velocity: Vector3, push: Vector3) -> void:
	top_level = true
	var model: Node3D = CHARACTER.instantiate()
	add_child(model)
	model.get_node("AnimationPlayer").queue_free()
	var skeleton: Skeleton3D = model.find_child("Skeleton3D")
	global_transform = source.global_transform * (global_transform.affine_inverse() * skeleton.global_transform).affine_inverse()

	for cosmetic: CosmeticDef in worn:
		if cosmetic.slot != &"hat":
			cosmetic.attach(skeleton)

	# Built in the rest pose, because joint limits are measured from it.
	var simulator := PhysicalBoneSimulator3D.new()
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
	for cosmetic: CosmeticDef in worn:
		if cosmetic.slot == &"hat":
			_throw_hat(cosmetic, skeleton, velocity + push * 1.6)


## Hats come off: this one starts where he wore it, then pops up and tumbles on its own.
func _throw_hat(cosmetic: CosmeticDef, skeleton: Skeleton3D, velocity: Vector3) -> void:
	var head := skeleton.find_bone(cosmetic.bone)
	var hat := RigidBody3D.new()
	hat.collision_layer = 0
	hat.collision_mask = SOLID_MASK
	hat.continuous_cd = true
	var model: Node3D = cosmetic.scene.instantiate()
	hat.add_child(model)
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D"):
		var shape := CollisionShape3D.new()
		shape.shape = mesh.mesh.create_convex_shape()
		shape.transform = model.transform * mesh.transform
		hat.add_child(shape)
	add_child(hat)
	hat.global_transform = skeleton.global_transform * skeleton.get_bone_global_pose(head) * skeleton.get_bone_global_rest(head).affine_inverse()
	hat.linear_velocity = velocity + Vector3.UP * 2.5
	hat.angular_velocity = Vector3.UP.cross(velocity).limit_length(4.0) + hat.global_basis.x * 3.0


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
