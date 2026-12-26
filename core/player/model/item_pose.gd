class_name ItemPose
extends SkeletonModifier3D
## Holds up the right arm while there is an item in hand, and swings it from right to
## left, on top of the playing animation. Without an item it punches. Purely cosmetic.

## Where the item sits on the hand and chest bones.
const GRIP := Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3(-0.025, 0.085, 0))
const ON_BACK := Transform3D(Basis(Vector3(-0.82, 0.57, 0), Vector3(-0.57, -0.82, 0), Vector3(0, 0, 1)), Vector3(0.2, 0.36, 0.2))
const BLEND_RATE := 14.0

## Directions seen by the player: x right, y up, z backwards. `turn` is the chest's, in degrees to the left.
const HOLD := {turn = 0.0, arm = Vector3(0.35, -0.9, 0.25), fore = Vector3(0.1, 0.45, -0.9), item = Vector3(0.25, 0.95, 0.1)}
## Share of the swing -> pose. The hit lands as the item passes straight ahead.
const SWING := {
	0.0: HOLD,
	0.17: {turn = -40.0, arm = Vector3(0.85, -0.15, 0.5), fore = Vector3(0.6, 0.6, 0.5), item = Vector3(0.3, 0.5, 0.8)},
	0.3: {turn = 5.0, arm = Vector3(0.6, -0.2, -0.75), fore = Vector3(0.15, 0.0, -1.0), item = Vector3(0.75, 0.05, -0.65)},
	0.43: {turn = 45.0, arm = Vector3(-0.1, -0.25, -0.95), fore = Vector3(-0.6, 0.0, -0.8), item = Vector3(-0.75, 0.05, -0.65)},
	0.6: {turn = 45.0, arm = Vector3(-0.1, -0.35, -0.9), fore = Vector3(-0.85, 0.1, -0.5), item = Vector3(-0.75, 0.2, 0.6)},
	1.0: HOLD,
}

const GUARD := {turn = 0.0, arm = Vector3(0.35, -0.9, 0.15), fore = Vector3(-0.1, 0.5, -0.85)}
const PUNCH := {
	0.0: GUARD,
	0.18: {turn = -25.0, arm = Vector3(0.6, -0.6, 0.55), fore = Vector3(0.0, 0.25, -1.0)},
	0.35: {turn = 30.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	0.5: {turn = 30.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	1.0: GUARD,
}

## Null when unarmed.
var item: ItemDef:
	set(value):
		item = value
		_time = INF
## The player's level facing, seen from the model.
var facing := Basis.IDENTITY
## False while the arms are needed for something else, like climbing.
var free := true

var _time := INF ## Seconds into the swing.


func _init() -> void:
	influence = 0.0


func swing() -> void:
	_time = 0.0


func is_swinging() -> bool:
	return _time < _swing_time()


func _swing_time() -> float:
	return item.swing_time if item else MatchState.UNARMED.swing_time


func advance(delta: float) -> void:
	_time += delta
	influence = move_toward(influence, 1.0 if free and (item or is_swinging()) else 0.0, BLEND_RATE * delta)


func _process_modification_with_delta(_delta: float) -> void:
	var pose := _pose_at(SWING if item else PUNCH, minf(_time / _swing_time(), 1.0))
	var skeleton := get_skeleton()
	var head := skeleton.find_bone("head")
	var looking := skeleton.get_bone_global_pose(head).basis
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		_turn(skeleton, bone, Basis(Vector3.UP, deg_to_rad(pose.turn) / 2.0) * skeleton.get_bone_global_pose(bone).basis)
	_turn(skeleton, head, looking)

	var arm := skeleton.find_bone("upper_arm_r")
	var fore := skeleton.find_bone("forearm_r")
	var arm_rest := skeleton.get_bone_global_rest(arm).basis
	var arm_now := _aim(arm_rest, facing * pose.arm)
	var fore_now := _aim(arm_now * arm_rest.inverse() * skeleton.get_bone_global_rest(fore).basis, facing * pose.fore)
	# Helper bones first: they sit between these and turn half as far.
	_turn(skeleton, arm, arm_now)
	_turn(skeleton, fore, fore_now)
	for helper: String in ["shoulder", "elbow"]:
		var bone := skeleton.find_bone(helper + "_r")
		var below := arm if helper == "shoulder" else fore
		var rest := skeleton.get_bone_rest(below).basis.get_rotation_quaternion()
		var turned := skeleton.get_bone_pose_rotation(below) * rest.inverse()
		skeleton.set_bone_pose_rotation(bone, Quaternion.IDENTITY.slerp(turned, 0.5) * skeleton.get_bone_rest(bone).basis.get_rotation_quaternion())
	var hand := skeleton.find_bone("hand_r")
	if item == null:
		_turn(skeleton, hand, fore_now * skeleton.get_bone_global_rest(fore).basis.inverse() * skeleton.get_bone_global_rest(hand).basis)
		return
	# The fist closes round the item, so the item's direction decides the hand's.
	var up: Vector3 = (facing * pose.item).normalized()
	var ahead := fore_now.y.slide(up).normalized()
	_turn(skeleton, hand, Basis(ahead, up, ahead.cross(up)) * GRIP.basis.inverse())


func _pose_at(moves: Dictionary, share: float) -> Dictionary:
	var times := moves.keys()
	var next := 1
	while times[next] < share:
		next += 1
	var from: Dictionary = moves[times[next - 1]]
	var to: Dictionary = moves[times[next]]
	var weight := smoothstep(times[next - 1], times[next], share)
	var pose := {turn = lerpf(from.turn, to.turn, weight)}
	for part: String in from:
		if part != "turn":
			pose[part] = from[part].normalized().slerp(to[part].normalized(), weight)
	return pose


## The shortest turn that points a bone, which runs along its own +Y, in a direction.
func _aim(from: Basis, direction: Vector3) -> Basis:
	return Basis(Quaternion(from.y.normalized(), direction.normalized())) * from


func _turn(skeleton: Skeleton3D, bone: int, basis_now: Basis) -> void:
	skeleton.set_bone_global_pose(bone, Transform3D(basis_now, skeleton.get_bone_global_pose(bone).origin))
