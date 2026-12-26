class_name TorsoTwist
extends SkeletonModifier3D
## Turns the upper body against the hips, on top of the playing animation.

var angle := 0.0


func _process_modification_with_delta(_delta: float) -> void:
	twist(get_skeleton(), angle)


static func twist(skeleton: Skeleton3D, angle: float) -> void:
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		var pose := skeleton.get_bone_global_pose(bone)
		pose.basis = Basis(Vector3.UP, angle * 0.5) * pose.basis
		skeleton.set_bone_global_pose(bone, pose)
