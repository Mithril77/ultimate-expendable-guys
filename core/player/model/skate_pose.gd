class_name SkatePose
extends SkeletonModifier3D
## Stands the body sideways on a skateboard: feet on the deck, knees bent, arms out. Seen from the model,
## the board rolls towards -X, so the left foot leads. Purely cosmetic.

const DECK := 0.124 ## From the ground to the top of the board.
const FRONT_FOOT := Vector3(-0.27, 0.0, 0.03)
const BACK_FOOT := Vector3(0.25, 0.0, 0.03)
const BLEND_RATE := 9.0
const PUSH_SECONDS := 0.75
const STAND_DROP := 0.1 ## How far the hips come down: rolling along,
const PUMP_DROP := 0.36 ## with bent knees,
const GRAB_DROP := 0.44 ## and holding the board.
const GRIND_DROP := 0.24 ## Balancing along an edge.
const GRIND_SINK := 0.1 ## So that the deck lies on the edge, with the wheels to either side.
const TUCK := 0.22 ## How far the board comes up to the hands meanwhile.

var skate := 0 ## Player.skate.
var lift := 0.0 ## How far the board is off the ground because of the tuck, or below it in a grind.
var backwards := false ## Riding with the back foot in front.
var thin := false ## Grinding on something narrow, that fits between the wheels.

var _pump := 0.0
var _grab := 0.0
var _push := 0.0
var _air := 0.0
var _grind := 0.0
var _sink := 0.0
var _time := 0.0
var _wobble := 0.0


func _init() -> void:
	influence = 0.0


func advance(delta: float) -> void:
	influence = move_toward(influence, 1.0 if skate else 0.0, BLEND_RATE * delta)
	_pump = _ease(_pump, Skating.PUMP, delta)
	_grab = _ease(_grab, Skating.GRAB, delta)
	_air = _ease(_air, Skating.AIR, delta)
	_time = _time + delta if skate & Skating.PUSH or _push > 0.0 else 0.0
	_push = _ease(_push, Skating.PUSH, delta)
	_grind = _ease(_grind, Skating.GRIND, delta)
	_sink = move_toward(_sink, 0.0 if not skate & Skating.GRIND else GRIND_SINK if thin else GRIND_SINK * 0.4, delta)
	lift = TUCK * smoothstep(0.0, 1.0, _grab) - _sink
	_wobble += delta


func _ease(now: float, flag: int, delta: float) -> float:
	return move_toward(now, 1.0 if skate & flag else 0.0, BLEND_RATE * delta)


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	var pump := smoothstep(0.0, 1.0, _pump)
	var grab := smoothstep(0.0, 1.0, _grab)
	var push := smoothstep(0.0, 1.0, _push)
	var grind := smoothstep(0.0, 1.0, _grind)
	var deck := DECK + lift
	var drop := lerpf(lerpf(STAND_DROP + 0.06 * push + 0.08 * _air + GRIND_DROP * grind, PUMP_DROP, pump), GRAB_DROP, grab)

	var hips := skeleton.find_bone("hips")
	var hips_at := skeleton.get_bone_global_rest(hips).origin + Vector3(-0.05 * push, deck - drop, 0.05 + 0.1 * maxf(pump, grab))
	skeleton.set_bone_global_pose(hips, Transform3D(skeleton.get_bone_global_rest(hips).basis, hips_at))

	# Over the board, while still looking where they looked.
	var head := skeleton.find_bone("head")
	var looking := skeleton.get_bone_global_pose(head).basis
	var bend := deg_to_rad(6.0 + 24.0 * pump + 40.0 * grab + 8.0 * push + 14.0 * grind)
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		_turn(skeleton, bone, Basis(Vector3.RIGHT, -bend / 2.0) * skeleton.get_bone_global_pose(bone).basis)
	_turn(skeleton, head, looking)

	_plant(skeleton, "_l", FRONT_FOOT + Vector3.UP * deck, 0.35)
	_plant(skeleton, "_r", (BACK_FOOT + Vector3.UP * deck).lerp(_kick(), push), -0.1)

	var wave := sin(_time * TAU / PUSH_SECONDS) * push
	_pose_arm(skeleton, "_l", Vector3(-0.8, -0.62 + 0.25 * _air, -0.15 - 0.35 * wave), Vector3(-0.75, -0.2 + 0.3 * _air, -0.5))
	_pose_arm(skeleton, "_r", Vector3(0.8, -0.62 + 0.25 * _air, 0.1 + 0.35 * wave), Vector3(0.75, -0.25 + 0.3 * _air, -0.45))
	if grind > 0.0: # Arms high and wide, see-sawing for balance.
		var tip := 0.22 * sin(_wobble * 7.0) + 0.1 * sin(_wobble * 11.3)
		_spread_arm(skeleton, "_l", Vector3(-1.0, 0.12 + tip, -0.1), Vector3(-0.9, 0.3 + tip, -0.35), grind)
		_spread_arm(skeleton, "_r", Vector3(1.0, 0.12 - tip, 0.05), Vector3(0.9, 0.3 - tip, -0.25), grind)
	if grab > 0.0: # The back hand holds the edge by the toes, between the feet.
		_reach(skeleton, "_r", Vector3(0.04, deck + 0.03, -0.16), grab)


## Where the back foot is as it kicks: down beside the board, back along the ground, and round again.
func _kick() -> Vector3:
	var phase := fposmod((-_time if backwards else _time) / PUSH_SECONDS, 1.0)
	if phase < 0.5:
		return Vector3(lerpf(-0.12, 0.5, phase * 2.0), 0.0, -0.24)
	var back := phase * 2.0 - 1.0
	return Vector3(lerpf(0.5, -0.12, smoothstep(0.0, 1.0, back)), 0.2 * sin(back * PI), -0.24)


## Puts the sole of a foot on `spot`, turned out by `out`.
func _plant(skeleton: Skeleton3D, side: String, spot: Vector3, out: float) -> void:
	var foot := skeleton.find_bone("foot" + side)
	var rest := skeleton.get_bone_global_rest(foot)
	var knee := Vector3(-0.35 if side == "_l" else 0.35, 0.0, -1.0)
	_bend(skeleton, "thigh" + side, "shin" + side, rest.origin.y * Vector3.UP + spot, knee, "foot" + side)
	_turn(skeleton, foot, Basis(Vector3.UP, out) * rest.basis)


func _reach(skeleton: Skeleton3D, side: String, spot: Vector3, weight: float) -> void:
	var hand := skeleton.find_bone("hand" + side)
	var now := skeleton.get_bone_global_pose(hand).origin
	_bend(skeleton, "upper_arm" + side, "forearm" + side, now.lerp(spot + Vector3.UP * 0.08, weight), Vector3(0.7, 0.2, -0.6), "hand" + side)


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


## The same, but only `weight` of the way there.
func _spread_arm(skeleton: Skeleton3D, side: String, arm_way: Vector3, fore_way: Vector3, weight: float) -> void:
	var at := func(bone: String) -> Vector3: return skeleton.get_bone_global_pose(skeleton.find_bone(bone + side)).origin
	var arm_now: Vector3 = at.call("upper_arm").direction_to(at.call("forearm"))
	var fore_now: Vector3 = at.call("forearm").direction_to(at.call("hand"))
	_pose_arm(skeleton, side, arm_now.slerp(arm_way.normalized(), weight), fore_now.slerp(fore_way.normalized(), weight))


## Turns a bone from its rest so that the one after it lies in direction `way`.
func _point(skeleton: Skeleton3D, bone: int, next: int, way: Vector3) -> void:
	var rest := skeleton.get_bone_global_rest(bone)
	var before := rest.origin.direction_to(skeleton.get_bone_global_rest(next).origin)
	_turn(skeleton, bone, Basis(Quaternion(before, way.normalized())) * rest.basis)


func _turn(skeleton: Skeleton3D, bone: int, basis_now: Basis) -> void:
	skeleton.set_bone_global_pose(bone, Transform3D(basis_now, skeleton.get_bone_global_pose(bone).origin))
