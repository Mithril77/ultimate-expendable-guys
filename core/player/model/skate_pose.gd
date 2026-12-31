class_name SkatePose
extends SkeletonModifier3D
## Stands the body sideways on a skateboard: feet on the deck, knees bent, arms out. Seen from the model,
## the board rolls towards -X, so the left foot leads. Purely cosmetic.

const DECK := 0.124 ## From the ground to the top of the board.
const FRONT_FOOT := Vector3(-0.27, 0.0, 0.03)
const BACK_FOOT := Vector3(0.25, 0.0, 0.03)
const BLEND_RATE := 7.0
const STROKE := 0.95 ## Seconds for one push with the back foot. One that has begun is always finished.
const STAND_DROP := 0.12 ## How far the hips come down: rolling along,
const FAST_DROP := 0.17 ## at speed as well,
const PUMP_DROP := 0.37 ## with bent knees,
const GRAB_DROP := 0.44 ## and holding the board.
const GRIND_DROP := 0.22 ## Balancing along an edge.
const GRIND_SINK := 0.1 ## So that the deck lies on the edge, with the wheels to either side.
const TUCK := 0.22 ## How far the board comes up to the hands in a grab,
const AIR_TUCK := 0.16 ## and at the top of any jump.
const SPRING := 190.0 ## The knees: how hard they push back,
const DAMPING := 17.0 ## and how soon they stop bouncing.
const LANDING_GIVE := 0.55 ## How much of the speed of a fall they take up.
const DEEPEST := 0.34
const POP := 0.62 ## How far the nose comes up as the tail kicks off, in radians.
const FLIP_SECONDS := 0.46

var skate := 0 ## Player.skate.
var speed := 0.0 ## Along the board.
var rise := 0.0 ## Up or down.
var lean := 0.0 ## Into a turn, from -1 to the right to 1 to the left.
var thin := false ## Grinding on something narrow, that fits between the wheels.

var _pump := 0.0
var _grab := 0.0
var _push := 0.0
var _air := 0.0
var _grind := 0.0
var _brake := 0.0
var _fast := 0.0
var _sink := 0.0
var _stroke := -1.0 ## Seconds into the push, or below 0.
var _squash := 0.0 ## How much further the knees give,
var _squash_speed := 0.0 ## springing back.
var _arms := 0.0 ## How far they have floated up. They lag behind the body.
var _nose := 0.0
var _flip := 1.0 ## How much of a kickflip is done.
var _clock := 0.0
var _was_airborne := false
var _fall := 0.0


func _init() -> void:
	influence = 0.0


func advance(delta: float) -> void:
	influence = move_toward(influence, 1.0 if skate else 0.0, BLEND_RATE * delta)
	_clock += delta
	_pump = _ease(_pump, Skating.PUMP, delta)
	_grab = _ease(_grab, Skating.GRAB, delta)
	_air = _ease(_air, Skating.AIR, delta)
	_grind = _ease(_grind, Skating.GRIND, delta)
	_brake = _ease(_brake, Skating.BRAKE, delta)
	_fast = lerpf(_fast, clampf((absf(speed) - 8.0) / 12.0, 0.0, 1.0), 1.0 - exp(-4.0 * delta))
	_sink = move_toward(_sink, 0.0 if not skate & Skating.GRIND else GRIND_SINK if thin else GRIND_SINK * 0.4, delta)

	var busy := skate == 0 or skate & (Skating.AIR | Skating.GRIND | Skating.BRAKE | Skating.PUMP) != 0
	if _stroke >= 0.0:
		_stroke += delta
		if _stroke >= STROKE:
			_stroke = _stroke - STROKE if skate & Skating.PUSH else -1.0
	elif skate & Skating.PUSH:
		_stroke = 0.0
	_push = move_toward(_push, 1.0 if _stroke >= 0.0 and not busy else 0.0, BLEND_RATE * delta)
	if busy and _push == 0.0:
		_stroke = -1.0

	var airborne := skate & Skating.AIR != 0
	if airborne and not _was_airborne:
		_fall = 0.0
		if rise > PlayerSounds.JUMP_RISE: # They push off, rather than rolling over an edge.
			_nose = maxf(_nose, 0.1)
			_squash_speed = -2.6
			if rise > Skating.JUMP_SPEED * 1.15:
				_flip = 0.0
	elif _was_airborne and not airborne:
		_squash_speed += _fall * LANDING_GIVE
	_was_airborne = airborne
	_fall = maxf(-rise, 0.0) if airborne else 0.0
	for i in 2: # Two half steps, or it shakes at a low frame rate.
		_squash_speed += (-SPRING * _squash - DAMPING * _squash_speed) * minf(delta, 0.05) / 2.0
		_squash = clampf(_squash + _squash_speed * minf(delta, 0.05) / 2.0, -0.08, DEEPEST)
	_arms = lerpf(_arms, clampf(-rise * 0.05, -0.35, 0.6) if airborne else -_squash * 1.2, 1.0 - exp(-7.0 * delta))

	# The nose comes up as they rise, and levels out at the top.
	var nose := clampf(rise / Skating.JUMP_SPEED, -0.18, 1.0) * POP * (1.0 - _grab) if airborne else 0.0
	_nose = lerpf(_nose, nose, 1.0 - exp(-(16.0 if absf(nose) > absf(_nose) else 10.0) * delta))
	_flip = minf(_flip + delta / FLIP_SECONDS * (1.0 if airborne and _grab < 0.1 else 3.0), 1.0)


func _ease(now: float, flag: int, delta: float) -> float:
	return move_toward(now, 1.0 if skate & flag else 0.0, BLEND_RATE * delta)


## Where the top of the deck is, off the ground.
func _deck() -> float:
	var top := (1.0 - smoothstep(0.0, Skating.JUMP_SPEED, absf(rise))) * smoothstep(0.0, 1.0, _air)
	return DECK - _sink + lerpf(AIR_TUCK * top, TUCK, smoothstep(0.0, 1.0, _grab))


## Moves the board from flat on the ground to under the feet.
func board() -> Transform3D:
	var middle := Vector3.UP * (_deck() - 0.04)
	var turned := Basis(Vector3.FORWARD, _nose) * Basis(Vector3.LEFT, TAU * smoothstep(0.0, 1.0, _flip))
	return Transform3D(turned, middle) * Transform3D(Basis.IDENTITY, Vector3.DOWN * (DECK - 0.04))


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	var pump := smoothstep(0.0, 1.0, _pump)
	var grab := smoothstep(0.0, 1.0, _grab)
	var grind := smoothstep(0.0, 1.0, _grind)
	var brake := smoothstep(0.0, 1.0, _brake)
	var air := smoothstep(0.0, 1.0, _air)
	var phase := clampf(_stroke / STROKE, 0.0, 1.0)
	var push := smoothstep(0.0, 1.0, _push) * smoothstep(0.0, 0.16, phase) * (1.0 - smoothstep(0.62, 1.0, phase))
	var deck := _deck()
	var breath := sin(_clock * 1.9)

	var drop := STAND_DROP + FAST_DROP * _fast + 0.1 * push + 0.07 * air + GRIND_DROP * grind + 0.16 * brake + 0.06 * absf(lean) + 0.006 * breath
	drop = minf(lerpf(lerpf(drop, PUMP_DROP, pump), GRAB_DROP, grab) + _squash, 0.5)
	var bent := clampf(drop / GRAB_DROP, 0.0, 1.0)

	# Hips over the board, turned a little towards the nose, and further to push. In a turn they sink in, towards the toes or the heels.
	var looking := skeleton.get_bone_global_pose(skeleton.find_bone("head")).basis
	var hips := skeleton.find_bone("hips")
	var hips_at := skeleton.get_bone_global_rest(hips).origin + Vector3(-0.09 * push + 0.05 * _nose, deck - drop, 0.03 + 0.12 * bent + 0.1 * lean * (1.0 - bent * 0.5))
	var open := 0.22 + 0.6 * push - 0.15 * grab
	skeleton.set_bone_global_pose(hips, Transform3D(Basis(Vector3.UP, open) * skeleton.get_bone_global_rest(hips).basis, hips_at))

	# The back bends over the toes to stay in balance, and towards the nose at speed.
	var bend := deg_to_rad(5.0 + 34.0 * bent + 16.0 * grab + 12.0 * lean)
	var ahead := deg_to_rad(4.0 + 7.0 * _fast + 14.0 * push - 6.0 * grind)
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		_turn(skeleton, bone, Basis(Vector3.BACK, ahead / 2.0) * Basis(Vector3.RIGHT, -bend / 2.0) * skeleton.get_bone_global_pose(bone).basis)
	_turn(skeleton, skeleton.find_bone("head"), looking)

	# The feet stay on the board as it tips, and come up out of its way as it flips.
	var hop := 0.2 * sin(PI * smoothstep(0.0, 1.0, _flip))
	var tip := tan(_nose)
	var front := FRONT_FOOT + Vector3.UP * (deck + hop - FRONT_FOOT.x * tip)
	var back := BACK_FOOT + Vector3.UP * (deck + hop * 0.8 - BACK_FOOT.x * tip)
	_plant(skeleton, "_l", front, 0.45, _nose)
	_plant(skeleton, "_r", back.lerp(_kick(phase, back), smoothstep(0.0, 1.0, _push)), lerpf(-0.1, 1.2, push), _nose * (1.0 - push))

	# Loose arms, low and out to the sides. They float up in a fall, and counter turns and pushes.
	var swing := sin(phase * TAU) * smoothstep(0.0, 1.0, _push)
	var float_up := _arms + 0.03 * breath + 0.25 * _fast * 0.5
	_pose_arm(skeleton, "_l", Vector3(-0.72, -0.78 + float_up + 0.22 * lean + 0.2 * brake, -0.2 + 0.4 * swing), Vector3(-0.6, -0.42 + float_up * 1.3 + 0.25 * lean + 0.2 * brake, -0.55 + 0.35 * swing))
	_pose_arm(skeleton, "_r", Vector3(0.68, -0.8 + float_up - 0.22 * lean + 0.3 * brake, 0.12 - 0.45 * swing), Vector3(0.62, -0.45 + float_up * 1.3 - 0.25 * lean + 0.3 * brake, -0.4 - 0.4 * swing))
	if grind > 0.0: # High and wide, see-sawing for balance.
		var see := 0.16 * sin(_clock * 5.3) + 0.08 * sin(_clock * 8.9)
		_spread_arm(skeleton, "_l", Vector3(-1.0, 0.1 + see, -0.1), Vector3(-0.9, 0.28 + see, -0.35), grind)
		_spread_arm(skeleton, "_r", Vector3(1.0, 0.1 - see, 0.05), Vector3(0.9, 0.28 - see, -0.25), grind)
	if grab > 0.0: # The back hand holds the edge by the toes, between the feet, and the other one is thrown up behind.
		_spread_arm(skeleton, "_l", Vector3(-0.75, 0.35, 0.35), Vector3(-0.55, 0.8, 0.1), grab)
		_reach(skeleton, "_r", Vector3(0.04, deck + 0.03, -0.16), grab)


## Where the back foot is during a push: down beside the front one, back along the ground, and round up onto the board again.
func _kick(phase: float, board_spot: Vector3) -> Vector3:
	var plant := Vector3(-0.16, 0.02, -0.25)
	var off := Vector3(0.62, 0.06, -0.25)
	if phase < 0.2:
		var down := smoothstep(0.0, 0.2, phase)
		return board_spot.lerp(plant, down) + Vector3(0.0, 0.08, -0.1) * sin(PI * down)
	if phase < 0.56:
		return plant.lerp(off, (phase - 0.2) / 0.36)
	var up := smoothstep(0.56, 0.95, phase)
	return off.lerp(board_spot, up) + Vector3(0.05, 0.16, -0.06) * sin(PI * up)


## Puts the sole of a foot on `spot`, turned out by `out` and tipped up towards the nose of the board by `tip`.
func _plant(skeleton: Skeleton3D, side: String, spot: Vector3, out: float, tip: float) -> void:
	var foot := skeleton.find_bone("foot" + side)
	var rest := skeleton.get_bone_global_rest(foot)
	var knee := Vector3(-0.35 if side == "_l" else 0.35, 0.0, -1.0)
	_bend(skeleton, "thigh" + side, "shin" + side, rest.origin.y * Vector3.UP + spot, knee, "foot" + side)
	_turn(skeleton, foot, Basis(Vector3.FORWARD, tip) * Basis(Vector3.UP, out) * rest.basis)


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
