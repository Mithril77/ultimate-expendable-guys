class_name HalfTurns
extends SkeletonModifier3D
## Keeps the helper bones at the shoulders, elbows and knees turned half as far as the limb below them, which
## gives the joints a hard corner. The animations already include this; a ragdoll needs it live.

const HELPERS: Dictionary[String, String] = {shoulder = "upper_arm", elbow = "forearm", knee = "shin"}

var cut: Array[String] = [] ## Limbs that came off, whose joints stay as they were built.


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	for helper in HELPERS:
		for side: String in ["_l", "_r"]:
			var bone := skeleton.find_bone(helper + side)
			if HELPERS[helper] + side in cut:
				skeleton.reset_bone_pose(bone)
				continue
			var below := skeleton.find_bone(HELPERS[helper] + side)
			var turn := skeleton.get_bone_pose_rotation(below) * skeleton.get_bone_rest(below).basis.get_rotation_quaternion().inverse()
			skeleton.set_bone_pose_rotation(bone, Quaternion.IDENTITY.slerp(turn, 0.5) * skeleton.get_bone_rest(bone).basis.get_rotation_quaternion())
