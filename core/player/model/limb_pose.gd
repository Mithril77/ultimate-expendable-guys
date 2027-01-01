class_name LimbPose
extends SkeletonModifier3D
## What poses for riding things share: pointing arms and legs, and bending them to reach a spot.


## Bends a limb of two bones so that `tip` gets to `goal`, with the joint in between towards `pole`.
func _bend(skeleton: Skeleton3D, upper: String, lower: String, goal: Vector3, pole: Vector3, tip: String) -> void:
	var a := skeleton.find_bone(upper)
	var b := skeleton.find_bone(lower)
	var rest_b := skeleton.get_bone_global_rest(b).origin
	var long_a := skeleton.get_bone_global_rest(a).origin.distance_to(rest_b)
	var long_b := rest_b.distance_to(skeleton.get_bone_global_rest(skeleton.find_bone(tip)).origin)
	var from := skeleton.get_bone_global_pose(a).origin
	var way := from.direction_to(goal)
	var reach := clampf(from.distance_to(goal), absf(long_a - long_b) + 0.01, long_a + long_b - 0.002)
	var along := (long_a * long_a - long_b * long_b + reach * reach) / (2.0 * reach)
	var joint := way * along + pole.slide(way).normalized() * sqrt(maxf(long_a * long_a - along * along, 0.0))
	_point(skeleton, a, b, joint)
	_point(skeleton, b, skeleton.find_bone(tip), way * reach - joint)


func _pose_arm(skeleton: Skeleton3D, side: String, arm_way: Vector3, fore_way: Vector3) -> void:
	var arm := skeleton.find_bone("upper_arm" + side)
	var fore := skeleton.find_bone("forearm" + side)
	_point(skeleton, arm, fore, arm_way)
	_point(skeleton, fore, skeleton.find_bone("hand" + side), fore_way)


## Turns a bone from its rest so that the one after it lies in direction `way`.
func _point(skeleton: Skeleton3D, bone: int, next: int, way: Vector3) -> void:
	var rest := skeleton.get_bone_global_rest(bone)
	var before := rest.origin.direction_to(skeleton.get_bone_global_rest(next).origin)
	_turn(skeleton, bone, Basis(Quaternion(before, way.normalized())) * rest.basis)


func _turn(skeleton: Skeleton3D, bone: int, basis_now: Basis) -> void:
	skeleton.set_bone_global_pose(bone, Transform3D(basis_now, skeleton.get_bone_global_pose(bone).origin))
