class_name PonyModel
extends PigModel
## The Pony: walks, trots, canters and gallops by how fast it goes, and rears up. Its hooves are put where they belong, and the legs bend to
## reach them. Loose, it works that out from its own movement; ridden, CharacterModel tells it. Only for show.

## By speed in m/s: strides per second, how much of one each hoof is on the ground, how high the hooves come, and when each lands.
const SPEEDS: Array[float] = [0.0, 1.5, 4.0, 8.0, 14.0]
const RATES: Array[float] = [0.9, 1.3, 2.1, 2.1, 2.5]
const ON_GROUND: Array[float] = [0.66, 0.62, 0.46, 0.36, 0.27]
const LIFTS: Array[float] = [0.05, 0.09, 0.15, 0.17, 0.2]
const LANDS: Array[Array] = [[0.25, 0.25, 0.5, 0.36, 0.5], [0.75, 0.75, 1.0, 0.68, 0.62], [0.0, 0.0, 0.0, 0.0, 0.0], [0.5, 0.5, 0.5, 0.33, 0.12]] ## By leg first.
const BOBS: Array[float] = [0.0, 0.008, 0.0, 0.035, 0.05]
const ROCKS: Array[float] = [0.0, 0.008, 0.0, 0.07, 0.1] ## Radians that its whole body tips back and forth.
const TROT_BOB := 0.028 ## Twice a stride.
const NECKS: Array[float] = [0.0, -0.06, 0.04, -0.12, -0.34] ## How far the neck stretches forward, in radians.
const LONGEST_STEP := 0.34 ## Metres that a hoof gets ahead of or behind where it stands.
const TURN_STEPS := 0.45 ## Turning on the spot at one radian per second takes steps like walking this fast.
const REAR := 0.82 ## Radians that it stands up,
const REAR_SINK := 0.1 ## on bent hind legs,
const HAUNCH := Vector3(0, 0.6, 0.34) ## turning about here.
const HOOF := 0.11 ## Height of the fetlock.
const FORE := Vector2(0.25, 0.2) ## Lengths of the upper and lower part of a leg, in front
const HIND := Vector2(0.27, 0.24) ## and behind.
const FORE_STANDS := -0.28 ## Where the hooves are, standing.
const HIND_STANDS := 0.4
const HANDS := Vector3(0.075, 1.13, -0.31) ## Where a rider holds the reins.
const BIT := Vector3(0.055, 0.24, -0.59) ## From the foot of its neck.

var ridden := false
var seat := Transform3D.IDENTITY ## How its body moves, for whoever sits on it.
var stride_at := 0.0 ## How far into a stride it is, from 0 to 1.
var gait := 0.0 ## Metres per second that its legs go at.
var reared := 0.0 ## From 0 to 1.
var airborne := 0.0

var _turning := 0.0
var _rise := 0.0
var _flying := false
var _squash := 0.0 ## Legs giving after a landing,
var _squash_speed := 0.0 ## and springing back.
var _clock := randf() * 10.0
var _rests: Dictionary[Node3D, Transform3D] = {}
var _reins: Array[MeshInstance3D] = []


func _ready() -> void:
	var parts: Array[Node3D] = [$Body, $Head]
	parts.append_array($Legs.get_children())
	for part in parts:
		_rests[part] = part.transform
	var leather := StandardMaterial3D.new()
	leather.albedo_color = Color("271810")
	for side in 2:
		var rein := MeshInstance3D.new()
		rein.mesh = BoxMesh.new()
		rein.mesh.size = Vector3(0.006, 0.02, 1.0)
		rein.material_override = leather
		add_child(rein)
		_reins.append(rein)
	if mood == Mood.AWAKE:
		_stand()
	else:
		_go_slack()


## What its rider has it do. `speed` is negative going backwards, and `rear` goes from 0 to 1.
func drive(speed: float, turning: float, rear: float, rise: float, flying: bool, delta: float) -> void:
	ridden = true
	gait = lerpf(gait, speed, 1.0 - exp(-12.0 * delta))
	_turning = turning
	if rear > 0.25 and reared <= 0.25 and rear > reared:
		Sfx.play(&"pony_neigh", global_position)
	reared = lerpf(reared, smoothstep(0.0, 1.0, rear), 1.0 - exp(-14.0 * delta))
	if _flying and not flying:
		_squash_speed += clampf(-_rise * 0.11, 0.0, 1.6)
	_rise = rise
	_flying = flying


func show_pig(pig: Dictionary) -> void:
	super(pig)
	if mood != Mood.AWAKE and not _rests.is_empty():
		_go_slack()


func _physics_process(delta: float) -> void:
	super(delta)
	_hold_reins()


func _move_parts(delta: float) -> void:
	_clock += delta
	if not ridden:
		gait = 4.0 if held else _speed
		_turning = 0.0
	var pace := maxf(absf(gait), minf(absf(_turning) * TURN_STEPS, 1.2))
	stride_at = fposmod(stride_at + delta * _of(RATES, pace) * (-1.0 if gait < -0.1 else 1.0) * smoothstep(0.0, 0.5, pace), 1.0)
	airborne = move_toward(airborne, 1.0 if _flying else 0.0, delta * 6.0)
	for i in 2: # Two half steps, or it shakes at a low frame rate.
		_squash_speed += (-170.0 * _squash - 17.0 * _squash_speed) * minf(delta, 0.05) / 2.0
		_squash = clampf(_squash + _squash_speed * minf(delta, 0.05) / 2.0, -0.04, 0.16)
	_stand()
	if _snap_left > 0.0:
		_snap_left -= delta


## Puts everything where it is at this point of its stride.
func _stand() -> void:
	var pace := maxf(absf(gait), minf(absf(_turning) * TURN_STEPS, 1.2))
	var moving := smoothstep(0.0, 0.8, pace)
	var grounded := (1.0 - airborne) * (1.0 - reared)
	var trot := 1.0 - clampf(absf(pace - 4.0) / 2.5, 0.0, 1.0)
	var breath := sin(_clock * 1.7) * (1.0 - moving)

	# The hind legs land first, with the front up, and it hangs in the air after pushing off with the front ones.
	var rock := _of(ROCKS, pace) * cos(TAU * (stride_at - 0.12)) * grounded
	var bob := (_of(BOBS, pace) * cos(TAU * (stride_at - 0.88)) + TROT_BOB * trot * cos(TAU * 2.0 * (stride_at - 0.98))) * grounded
	var tip := rock + reared * (REAR + 0.05 * sin(_clock * 5.0)) + airborne * clampf(_rise * 0.022, -0.22, 0.3)
	var drop := Vector3(0, bob - _squash - REAR_SINK * reared + 0.003 * breath, 0.06 * reared)
	seat = Transform3D(Basis(Vector3.RIGHT, tip), HAUNCH + drop) * Transform3D(Basis.IDENTITY, -HAUNCH)
	$Body.transform = seat * _rests[$Body as Node3D]

	# The neck nods against the body, stretches out at speed, and arches as it rears.
	var nod := _of(NECKS, pace) * grounded - rock * 0.9 - reared * 0.42 - airborne * clampf(_rise * 0.012, -0.12, 0.2) + 0.02 * breath
	nod += 0.05 * moving * (1.0 - clampf(pace / 3.0, 0.0, 1.0)) * sin(TAU * 2.0 * stride_at)
	if _snap_left > 0.0:
		nod += sin(TAU * (1.0 - _snap_left / SNAP)) * SNAP_BEND
	var look := clampf(_turning * 0.16, -0.3, 0.3)
	$Head.transform = seat * _rests[$Head as Node3D] * Transform3D(Basis(Vector3.UP, look) * Basis(Vector3.RIGHT, nod), Vector3.ZERO)

	for i in 4:
		_step_leg(i, pace, moving)
	_hold_reins()


func _step_leg(i: int, pace: float, moving: float) -> void:
	var front := i < 2
	var leg: Node3D = $Legs.get_child(i)
	var rest := _rests[leg].origin
	var share := _of(ON_GROUND, pace)
	var phase := fposmod(stride_at - _of(LANDS[i], pace), 1.0)
	var reach := minf(pace * share / _of(RATES, pace) / 2.0, LONGEST_STEP) * moving
	var at := Vector3(0, HOOF, FORE_STANDS if front else HIND_STANDS)
	var curl := 0.0 # How far the hoof hangs back.
	if phase < share: # On the ground, which goes by underneath.
		var passed := phase / share
		at.z += lerpf(-reach, reach, passed)
		curl = -0.35 * smoothstep(0.7, 1.0, passed) * moving
		at.y += 0.03 * smoothstep(0.75, 1.0, passed) * moving
	else:
		var swung := (phase - share) / (1.0 - share)
		at.z += lerpf(reach, -reach, smoothstep(0.0, 1.0, swung))
		at.y += (sin(PI * swung) * _of(LIFTS, pace) + 0.03 * (1.0 - swung)) * moving
		curl = (-1.25 * sin(PI * minf(swung * 1.15, 1.0)) - 0.35 * (1.0 - swung)) * moving

	# In the air the legs fold up, and reach for the ground on the way down.
	if airborne > 0.0:
		var falling := clampf(0.5 - _rise * 0.06, 0.0, 1.0)
		var tucked := (Vector3(0, 0.33, -0.43) if front else Vector3(0, 0.24, 0.62)).lerp(Vector3(0, 0.17, -0.44) if front else Vector3(0, 0.19, 0.34), falling)
		at = at.lerp(seat * tucked, airborne)
		curl = lerpf(curl, lerpf(-1.3, -0.2, falling) if front else lerpf(-1.1, -0.4, falling), airborne)
	if reared > 0.0:
		if front: # Pawing at the air, one after the other.
			var paw := sin(_clock * 9.0 + PI * i)
			at = at.lerp(seat * Vector3(0, 0.36 + 0.07 * paw, -0.47 - 0.05 * paw), reared)
			curl = lerpf(curl, -1.15 + 0.3 * paw, reared)
		else: # Planted under its weight, one a little ahead.
			at = at.lerp(Vector3(0, HOOF, 0.3 + (0.1 if i == 2 else -0.02)), reared)
			curl = lerpf(curl, 0.0, reared)

	var hip := seat * rest
	var size := FORE if front else HIND
	var gap := Vector2(at.z - hip.z, at.y - hip.y)
	var far := clampf(gap.length(), absf(size.x - size.y) + 0.02, size.x + size.y - 0.001)
	var way := atan2(-gap.x, -gap.y) # 0 is straight down, and more is ahead.
	var bend := acos(clampf((size.x * size.x + far * far - size.y * size.y) / (2.0 * size.x * far), -1.0, 1.0))
	var below := acos(clampf((size.y * size.y + far * far - size.x * size.x) / (2.0 * size.y * far), -1.0, 1.0))
	var fold := 1.0 if front else -1.0 # Knees point ahead, and hocks back.
	var upper := way + bend * fold
	var lower := way - below * fold
	leg.transform = Transform3D(Basis(Vector3.RIGHT, upper), hip)
	var shank: Node3D = leg.get_child(0)
	shank.rotation = Vector3(lower - upper, 0, 0)
	(shank.get_child(0) as Node3D).rotation = Vector3(curl - lower, 0, 0)


## Out cold: everything hangs from where it was built, half bent.
func _go_slack() -> void:
	seat = Transform3D.IDENTITY
	for part in _rests:
		if part not in _limp:
			part.transform = _rests[part]
	for i in 4:
		var shank: Node3D = $Legs.get_child(i).get_child(0)
		shank.rotation = Vector3(-0.35 if i < 2 else 0.5, 0, 0)
		(shank.get_child(0) as Node3D).rotation = Vector3(-0.3, 0, 0)


## From the bit to the rider's hands, or else to the saddle.
func _hold_reins() -> void:
	for side in _reins.size():
		var out := Vector3(-1.0 if side == 0 else 1.0, 1, 1)
		var from: Vector3 = $Head.transform * (BIT * out)
		var to := seat * (HANDS * out if ridden else Vector3(0.05, 1.02, -0.16) * out)
		_reins[side].transform = Transform3D(Basis.looking_at(to - from) * Basis.from_scale(Vector3(1, 1, from.distance_to(to))), (from + to) / 2.0)


## What `values` come to at a speed.
func _of(values: Array, pace: float) -> float:
	for k in SPEEDS.size() - 1:
		if pace < SPEEDS[k + 1]:
			return lerpf(values[k], values[k + 1], inverse_lerp(SPEEDS[k], SPEEDS[k + 1], pace))
	return values[-1]
