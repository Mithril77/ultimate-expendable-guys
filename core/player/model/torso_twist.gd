class_name TorsoTwist
extends SkeletonModifier3D
## Turns the upper body partway back from the legs towards the aim, and points the
## head right at it, on top of the playing animation.

const FOLLOW := 0.45 ## Share of the legs' turn that the chest keeps on the move.
const FOLLOW_STANDING := 0.85
const BEND := 0.25 ## Share of looking up or down that the torso takes.
const MIN_PITCH := -0.8
const MAX_PITCH := 1.0
const HEAD_SWAY := 0.25 ## How much of the animation's own head movement is left.

## The aim's heading and pitch, and its level facing, seen from the model.
var angle := 0.0
var pitch := 0.0
var facing := Basis.IDENTITY
var follow := FOLLOW


func _process_modification_with_delta(_delta: float) -> void:
	apply(get_skeleton())


func apply(skeleton: Skeleton3D) -> void:
	var head := skeleton.find_bone("head")
	var head_rest := skeleton.get_bone_global_rest(head).basis
	var sway := (skeleton.get_bone_global_pose(head).basis * head_rest.inverse()).get_rotation_quaternion()
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		var turn := Basis(Vector3.UP, angle * (1.0 - follow) * 0.5)
		var bend := Basis(facing.x, pitch * BEND * 0.5)
		_set_basis(skeleton, bone, bend * turn * skeleton.get_bone_global_pose(bone).basis)
	var look := facing * Basis(Vector3.RIGHT, clampf(pitch, MIN_PITCH, MAX_PITCH))
	_set_basis(skeleton, head, look * Basis(Quaternion.IDENTITY.slerp(sway, HEAD_SWAY)) * head_rest)


func _set_basis(skeleton: Skeleton3D, bone: int, basis_now: Basis) -> void:
	skeleton.set_bone_global_pose(bone, Transform3D(basis_now, skeleton.get_bone_global_pose(bone).origin))
