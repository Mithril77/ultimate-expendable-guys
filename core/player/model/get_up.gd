class_name GetUp
extends SkeletonModifier3D
## Eases the body from where a ragdoll lay back into the playing animation. Purely cosmetic.

const TIME := 0.55

var seconds := TIME ## That it takes.
var _from: Dictionary[int, Transform3D] = {} ## Bone -> where it lay, in the world.
var _time := INF


## `lying`: Ragdoll.bone_transforms().
func start(lying: Dictionary[int, Transform3D]) -> void:
	_from = lying
	_from.sort() # Parents come before the bones that hang from them.
	_time = 0.0


func advance(delta: float) -> void:
	_time += delta
	active = _time < seconds


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	var weight := smoothstep(0.0, seconds, _time)
	var to_model := skeleton.global_transform.affine_inverse()
	var goals: Dictionary[int, Transform3D] = {}
	for bone in _from:
		goals[bone] = skeleton.get_bone_global_pose(bone)
	for bone in _from:
		var lay := to_model * _from[bone]
		var turn := lay.basis.get_rotation_quaternion().slerp(goals[bone].basis.get_rotation_quaternion(), weight)
		var at := skeleton.get_bone_global_pose(bone).origin
		if skeleton.get_bone_name(bone) == "hips":
			at = lay.origin.lerp(goals[bone].origin, weight)
		skeleton.set_bone_global_pose(bone, Transform3D(Basis(turn), at))
