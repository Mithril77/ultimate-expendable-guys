class_name RidePose
extends LimbPose
## Seats the body on a pony: feet in the stirrups, hands on the reins. It rises and falls in a trot, and stands in the stirrups, bent over the
## neck, in a gallop. Purely cosmetic.

const SADDLE := Vector3(0, 1.01, 0.03) ## Where the hips are, sitting. Like everything here, seen from the pony.
const STIRRUP := Vector3(0.25, 0.5, -0.055) ## The ankle of the right foot. Keep in step with pony_body() in tools/build_props.py.
const BLEND_RATE := 6.0
const POSTING := 0.06 ## How far they come up out of the saddle in every stride of a trot,
const STANDING := 0.05 ## and for good at full speed.
const SLOUCH := -0.05 ## Radians that the back leans: at a walk,
const RUSH := -0.85 ## at full speed,
const BACKING := 0.1 ## stopping,
const REARING := -0.12 ## and on a pony that rears, against level ground.
const SPRING := 120.0 ## Hips: how hard they follow the saddle,
const DAMPING := 15.0 ## and how soon they stop bouncing.

var pony: PonyModel ## Null on foot.
var lean := 0.0 ## Into a turn, from -1 to the right to 1 to the left.

var _seat := Transform3D.IDENTITY ## The pony's last one, for getting off.
var _fast := 0.0
var _slowing := 0.0
var _last_gait := 0.0
var _post := 0.0
var _high := 0.0 ## Where the saddle carries them,
var _lag := 0.0 ## how far they are off it,
var _lag_speed := 0.0


func _init() -> void:
	influence = 0.0


func advance(delta: float) -> void:
	influence = move_toward(influence, 1.0 if pony else 0.0, BLEND_RATE * delta)
	if pony == null:
		return
	_fast = lerpf(_fast, smoothstep(6.0, 13.0, pony.gait), 1.0 - exp(-5.0 * delta))
	var change := (pony.gait - _last_gait) / maxf(delta, 0.001)
	_last_gait = pony.gait
	_slowing = lerpf(_slowing, clampf(-change / 10.0, 0.0, 1.0), 1.0 - exp(-7.0 * delta))
	var trot := 1.0 - clampf(absf(pony.gait - 4.0) / 2.5, 0.0, 1.0)
	_post = trot * (0.5 - 0.5 * cos(TAU * pony.stride_at)) * (1.0 - pony.airborne)
	# Their weight lags behind when the saddle jolts up or down.
	var high := (pony.seat * SADDLE).y
	var jolt := clampf(high - _high, -0.06, 0.06)
	_high = high
	_lag = clampf(_lag - jolt * 0.7, -0.035, 0.09)
	for i in 2:
		_lag_speed += (-SPRING * _lag - DAMPING * _lag_speed) * minf(delta, 0.05) / 2.0
		_lag = clampf(_lag + _lag_speed * minf(delta, 0.05) / 2.0, -0.035, 0.09)


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton := get_skeleton()
	if pony:
		_seat = pony.seat
	var reared := pony.reared if pony else 0.0
	var air := pony.airborne if pony else 0.0
	var tip := _seat.basis.get_euler().x

	var up := maxf(POSTING * _post, STANDING * _fast) * (1.0 - reared) + 0.07 * air + _lag
	var hips := skeleton.find_bone("hips")
	var at := _seat * (SADDLE + Vector3(-0.04 * lean, up, -0.09 * _fast * (1.0 - reared) - 0.03 * _post + 0.04 * _slowing))
	var back := lerpf(lerpf(SLOUCH - 0.1 * _post, RUSH, _fast) + (BACKING + 0.2 * _fast) * _slowing - 0.25 * air, REARING, reared)
	var pelvis := lerpf(tip, back, 0.45)
	var looking := skeleton.get_bone_global_pose(skeleton.find_bone("head")).basis
	skeleton.set_bone_global_pose(hips, Transform3D(Basis(Vector3.BACK, 0.1 * lean) * Basis(Vector3.RIGHT, pelvis) * skeleton.get_bone_global_rest(hips).basis, at))
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		_turn(skeleton, bone, Basis(Vector3.BACK, 0.06 * lean) * Basis(Vector3.RIGHT, (back - pelvis) / 2.0) * skeleton.get_bone_global_pose(bone).basis)
	_turn(skeleton, skeleton.find_bone("head"), looking)

	for side: String in ["_l", "_r"]:
		var out := Vector3(-1.0 if side == "_l" else 1.0, 1, 1)
		_bend(skeleton, "thigh" + side, "shin" + side, _seat * (STIRRUP * out), _seat.basis * (Vector3(0.6, 0.25, -1.0) * out), "foot" + side)
		var foot := skeleton.find_bone("foot" + side)
		_turn(skeleton, foot, _seat.basis * Basis(Vector3.UP, -0.25 * out.x) * Basis(Vector3.RIGHT, 0.12) * skeleton.get_bone_global_rest(foot).basis)
		_bend(skeleton, "upper_arm" + side, "forearm" + side, _seat * (PonyModel.HANDS * out), Vector3(0.75, -0.8, 0.6) * out, "hand" + side)
		var hand := skeleton.find_bone("hand" + side)
		var fore := skeleton.find_bone("forearm" + side)
		_turn(skeleton, hand, skeleton.get_bone_global_pose(fore).basis * skeleton.get_bone_global_rest(fore).basis.inverse() * skeleton.get_bone_global_rest(hand).basis)
