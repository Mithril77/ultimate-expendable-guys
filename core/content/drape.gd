class_name Drape
extends SkeletonModifier3D
## Lets cloth swing: skirts, and the loose ends of sashes. The cloth's model brings strips of bones for it, called
## <name>_0, <name>_1 and so on from the top down. They hang from the hips or another bone, trail behind in the air, and get pushed
## out by the legs. Only for looks: every computer works it out for itself, and nothing in the match may depend on it.

const TELEPORT := 1.0 ## Metres in one frame that are no real movement.
const PULL: Array[float] = [0.0, 110.0, 80.0, 60.0] ## Back to how the cloth was cut, by how far down the strip.
const REACH: Array[float] = [0.0, 0.09, 0.21, 0.36] ## Metres it may swing away from that. Legs can push it further.
const AIR := 0.85 ## How hard the air holds it back, per second.
const SETTLE := 14.0 ## How fast it stops swinging, per second. Heavy cloth: it follows, but hardly swings back.
const KICKED := 0.8 ## The most speed that a push from a leg leaves it with, in m/s.
const FOLLOW := 14.0 ## How fast it lies down on a leg that comes up under it, or slides off, per second.
const WOVEN := 0.5 ## How much of its swing each strip of a skirt takes over from the ones beside it,
const WEAVES := 2 ## this many times over.
const OPENS := 22.0 ## How fast a skirt gives way to a leg, per second,
const FALLS := 7.0 ## and how slowly it sinks back. In between steps it stays open, instead of flapping.
const GRAVITY := 24.0 ## More than it should be, so that stiff cloth still sinks to the ground around someone lying down.
const LEG := 0.075 ## Radius of the thigh. The skin is this far from the bone or less.
const HIS_LEG := 0.11 ## The same for the male, in his pants.
const ROOM := 0.02 ## Between leg and cloth.
const LAID := 0.12 ## Metres that a leg has to push before the cloth lies on it instead of hanging.
const SHORT := 0.3 ## Metres. A skirt no longer than this starts at the crease of a raised leg, or all of it would end up behind the leg.
const KNEE := 0.55 ## Metres. A skirt no longer than this shows bare legs.
const GROUND := 0.03


class Strip:
	var bones: Array[int] = []
	var rest: Array[Vector3] = [] ## Where each bone starts, on the body in its rest pose.
	var out := Vector3.ZERO ## Away from the body.
	var is_skirt := false
	var holder := 0 ## The body's bone that it hangs from.
	var legs: Array[Dictionary] = [] ## For each bone, the leg bones that push it -> how close they may come.
	var at: Array[Vector3] = [] ## In the world, like the rest.
	var speed: Array[Vector3] = []
	var home: Array[Vector3] = [] ## Where it would hang if it were stiff.
	var lift: Array[Vector3] = [] ## How far the legs hold it up from hanging straight, as seen from the hips.
	var shown: Array[Vector3] = [] ## Where it is drawn, as seen from the hips.


var on_feet := true ## The ground is where the model starts. For ragdolls it is just under the lowest part of the legs.

var _strips: Array[Strip] = []
var _names: Array[String] = []
var _ground := 0.0
var _moved: Dictionary[int, Transform3D] = {} ## Body bone -> from the rest pose to where it is in the world.


## Whether a bone belongs to cloth and not to the body.
static func is_cloth(bone_name: String) -> bool:
	return bone_name.get_slice("_", 1).is_valid_int()


## Gives the body the cloth's own bones, and something to move them. Returns null if it has none.
static func add_to(body: Skeleton3D, cloth: Skeleton3D, leg_radius := LEG) -> Drape:
	var drape := Drape.new()
	for i in cloth.get_bone_count():
		var bone_name := cloth.get_bone_name(i)
		if not is_cloth(bone_name):
			continue
		var bone := body.find_bone(bone_name) # Bones can't be removed, so another skirt may have left them.
		if bone < 0:
			bone = body.add_bone(bone_name)
		body.set_bone_parent(bone, body.find_bone(cloth.get_bone_name(cloth.get_bone_parent(i))))
		body.set_bone_rest(bone, cloth.get_bone_rest(i))
		body.reset_bone_pose(bone)
		var strip_name := bone_name.get_slice("_", 0)
		if strip_name not in drape._names:
			drape._names.append(strip_name)
	if drape._names.is_empty():
		drape.free()
		return null
	for strip_name in drape._names:
		drape._strips.append(_make_strip(body, strip_name, leg_radius))
	var others := body.find_children("*", "Drape", false, false)
	body.add_child(drape)
	if drape._strips[0].is_skirt and others: # What lies on a skirt has to know where the skirt went.
		body.move_child(drape, others[0].get_index())
	return drape


static func _make_strip(body: Skeleton3D, strip_name: String, leg_radius: float) -> Strip:
	var strip := Strip.new()
	strip.is_skirt = strip_name.begins_with("skirt")
	while body.find_bone("%s_%d" % [strip_name, strip.bones.size()]) >= 0:
		var bone := body.find_bone("%s_%d" % [strip_name, strip.bones.size()])
		strip.bones.append(bone)
		strip.rest.append(body.get_bone_global_rest(bone).origin)
	strip.holder = body.get_bone_parent(strip.bones[0])
	var last := strip.rest[-1]
	if body.get_bone_name(strip.holder) != "hips": # A cord on the side of a limb.
		strip.out = Vector3(signf(snappedf(last.x, 0.001)), 0, 0) # One in the middle, like a plume on the head, swings every way.
		for point in strip.rest:
			strip.legs.append({})
		return strip
	strip.out = Vector3(last.x if strip.is_skirt else 0.0, 0, last.z).normalized()
	for point in strip.rest:
		var near: Dictionary[int, float] = {}
		for side: String in ["_r", "_l"]:
			if strip.out.x * (1.0 if side == "_r" else -1.0) < -0.2:
				continue
			var joints: Array[int] = [body.find_bone("thigh" + side), body.find_bone("shin" + side), body.find_bone("foot" + side)]
			var on_shin := point.y < body.get_bone_global_rest(joints[1]).origin.y - 0.05
			var top := body.get_bone_global_rest(joints[1 if on_shin else 0]).origin
			var bottom := body.get_bone_global_rest(joints[2 if on_shin else 1]).origin
			var middle := top.lerp(bottom, clampf(inverse_lerp(top.y, bottom.y, point.y), 0.0, 1.0))
			near[joints[1 if on_shin else 0]] = maxf(0.0, (point - middle).dot(strip.out) - leg_radius - ROOM)
		strip.legs.append(near)
	return strip


func _process_modification_with_delta(delta: float) -> void:
	var skeleton := get_skeleton()
	var world := skeleton.global_transform.orthonormalized()
	var step := minf(delta, 0.05)
	_moved.clear()
	for bone_name: String in ["hips", "thigh_r", "thigh_l", "shin_r", "shin_l"]:
		var bone := skeleton.find_bone(bone_name)
		var now := world * _from_rest(bone)
		var above := skeleton.get_bone_parent(bone)
		var joint := skeleton.get_bone_global_rest(bone).origin
		if above < 0 or _moved.has(above) and (now * joint).distance_to(_moved[above] * joint) < 0.2: # Or it was cut off.
			_moved[bone] = now
	var hips := _moved[skeleton.find_bone("hips")]
	_ground = world.origin.y + GROUND
	if not on_feet:
		_ground = INF
		for bone: int in _moved:
			var end := skeleton.find_bone(skeleton.get_bone_name(bone).replace("shin", "foot").replace("thigh", "shin"))
			_ground = minf(_ground, (_moved[bone] * skeleton.get_bone_global_rest(end).origin).y - LEG)
	for strip in _strips:
		var held := world * _from_rest(strip.holder)
		_swing(strip, held, step)
	for repeat in WEAVES:
		_weave(step)
	for strip in _strips:
		var held := world * _from_rest(strip.holder)
		var at := _ease(strip, held, step)
		for i in strip.bones.size() - 1:
			var was := held.basis * (strip.rest[i + 1] - strip.rest[i])
			var turned := Basis(Quaternion(was.normalized(), (at[i + 1] - at[i]).normalized())) * held.basis
			var now := Transform3D(turned, at[i] - turned * strip.rest[i])
			skeleton.set_bone_global_pose(strip.bones[i], world.affine_inverse() * now * skeleton.get_bone_global_rest(strip.bones[i]))


func _from_rest(bone: int) -> Transform3D:
	return get_skeleton().get_bone_global_pose(bone) * get_skeleton().get_bone_global_rest(bone).affine_inverse()


func _swing(strip: Strip, held: Transform3D, step: float) -> void:
	var home: Array[Vector3] = []
	for i in strip.rest.size():
		home.append(_lift(strip, i, held))
	if strip.lift.size() != home.size():
		strip.lift.assign(home.map(func(_point: Vector3) -> Vector3: return Vector3.ZERO))
	for i in home.size():
		var down := held * strip.rest[i]
		strip.lift[i] = strip.lift[i].lerp(held.basis.inverse() * (home[i] - down), 1.0 - exp(-FOLLOW * step))
		home[i] = down + held.basis * strip.lift[i]
	if strip.at.is_empty() or home[0].distance_to(strip.home[0]) > TELEPORT:
		strip.at = home.duplicate()
		strip.speed.assign(home.map(func(_point: Vector3) -> Vector3: return Vector3.ZERO))
		strip.home = home
	var before := strip.at.duplicate()
	var weight := (Vector3.DOWN - held.basis * Vector3.DOWN) * GRAVITY # It was cut to hang from someone upright.
	strip.at[0] = home[0]
	if step > 0.0:
		for i in range(1, home.size()):
			var speed := strip.speed[i] * exp(-AIR * step)
			var carried := (home[i] - strip.home[i]) / step
			speed = carried + (speed - carried) * exp(-SETTLE * step)
			speed += (weight + (home[i] - strip.at[i]) * PULL[i]) * step
			strip.at[i] = home[i] + (strip.at[i] + speed * step - home[i]).limit_length(REACH[i])
	for repeat in 2:
		for i in range(1, home.size()):
			strip.at[i] = _keep_out(strip, i, held, strip.at[i])
			strip.at[i].y = maxf(strip.at[i].y, _ground)
			var along := strip.at[i] - strip.at[i - 1]
			strip.at[i] = strip.at[i - 1] + along.normalized() * strip.rest[i].distance_to(strip.rest[i - 1])
	if step > 0.0:
		for i in home.size():
			var carried := (home[i] - strip.home[i]) / step
			strip.speed[i] = carried + ((strip.at[i] - before[i]) / step - carried).limit_length(KICKED)
	strip.home = home


## Where to draw a strip: heavy cloth takes a moment to get to where it is pushed.
func _ease(strip: Strip, held: Transform3D, step: float) -> Array[Vector3]:
	if not strip.is_skirt:
		return strip.at
	var check_legs := strip.out.z < -0.1 or strip.rest[0].y - strip.rest[-1].y < KNEE
	var check_seat := strip.out.z > 0.1
	var to_rest := held.affine_inverse()
	var fresh := strip.shown.size() != strip.at.size()
	var drawn: Array[Vector3] = [strip.at[0]]
	for i in strip.at.size():
		var goal := to_rest * strip.at[i]
		if fresh:
			strip.shown.append(goal)
		var opens := (goal - strip.shown[i]).dot(strip.out) > 0.0
		strip.shown[i] = strip.shown[i].lerp(goal, 1.0 - exp(-(OPENS if opens else FALLS) * step))
		if i == 0:
			continue
		var parent := drawn[i - 1]
		var at := parent + (held * strip.shown[i] - parent).normalized() * strip.rest[i].distance_to(strip.rest[i - 1])
		# Smoothing and restoring the segment length can both undo the solver's leg contact.
		var clear := _keep_out(strip, i, held, at) if check_legs else at
		if i == 1 and check_seat:
			# The first segment can fold into the seat as the thighs rotate away from it.
			var away := held.basis * strip.out
			var edge := minf(0.0, (strip.rest[i] - strip.rest[0]).dot(strip.out))
			clear += away * maxf(0.0, edge - (clear - drawn[0]).dot(away))
		strip.shown[i] += to_rest.basis * (clear - at)
		drawn.append(clear)
	return drawn


## Evens out how far the strips of a skirt have swung, because it is one piece of cloth.
func _weave(step: float) -> void:
	var skirt := _strips.filter(func(strip: Strip) -> bool: return strip.is_skirt)
	if skirt.size() < 3 or step <= 0.0:
		return
	var swung := skirt.map(func(strip: Strip) -> Array: return range(strip.at.size()).map(func(i: int) -> Vector3: return strip.at[i] - strip.home[i]))
	for k in skirt.size():
		var strip: Strip = skirt[k]
		for i in range(1, strip.at.size()):
			var beside: Vector3 = (swung[k - 1][i] + swung[(k + 1) % skirt.size()][i]) / 2.0
			var at: Vector3 = strip.at[i] + (beside - (swung[k][i] as Vector3)) * WOVEN
			strip.at[i] = strip.at[i - 1] + (at - strip.at[i - 1]).normalized() * strip.rest[i].distance_to(strip.rest[i - 1])


## Where a spot hangs if it doesn't swing: straight down, or lying on the leg that is raised the furthest under it.
func _lift(strip: Strip, i: int, hips: Transform3D) -> Vector3:
	var down := hips * strip.rest[i]
	var lifted := down
	var most := 0.0
	for leg in strip.legs[i]:
		var share := clampf(_overlap(strip, i, hips, leg, down) / LAID, 0.0, 1.0)
		if share > most:
			most = share
			var laid: Vector3 = _moved[leg] * (strip.rest[i] - strip.out * strip.legs[i][leg])
			if strip.is_skirt and strip.rest[0].y - strip.rest[-1].y < SHORT:
				var joint := get_skeleton().get_bone_global_rest(leg).origin
				var raised := maxf(0.0, (_moved[leg].basis * strip.out).dot(hips.basis.y))
				laid -= _moved[leg].basis.y * raised * ((strip.rest[i] - joint).dot(strip.out) + strip.rest[0].y - joint.y)
			lifted = down.lerp(laid, share)
	return lifted


## How far a spot is inside a leg, along the way that it gets pushed out.
func _overlap(strip: Strip, i: int, hips: Transform3D, leg: int, at: Vector3) -> float:
	if not _moved.has(leg):
		return 0.0
	var way := _moved[leg].basis * strip.out
	var inside: float = -(at - _moved[leg] * strip.rest[i]).dot(way) - strip.legs[i][leg]
	if strip.out.z > 0.1: # Behind her. A foot kicked up high slips out from under the cloth.
		inside *= clampf(way.dot(hips.basis * strip.out) / 0.3, 0.0, 1.0)
	return maxf(0.0, inside)


## Pushes a spot out of the legs, and what isn't a skirt also off the body and the skirt.
func _keep_out(strip: Strip, i: int, hips: Transform3D, at: Vector3) -> Vector3:
	var point := strip.rest[i]
	for leg in strip.legs[i]:
		at += _overlap(strip, i, hips, leg, at) * (hips.basis * strip.out if not _moved.has(leg) else _moved[leg].basis * strip.out)
	if not strip.is_skirt:
		at += hips.basis * strip.out * maxf(0.0, -(at - hips * point).dot(hips.basis * strip.out))
		if strip.legs[i].is_empty(): # Not in front of the hips.
			return at
		var skirt := _skirt_at(point)
		var way := (skirt.basis * strip.out).normalized()
		at += way * maxf(0.0, -(at - skirt * point).dot(way))
	return at


## From the rest pose to where the skirt under this spot is in the world. If there is no skirt, where the hips are.
func _skirt_at(point: Vector3) -> Transform3D:
	var skeleton := get_skeleton()
	var found: Array[Transform3D] = []
	var sides: Array[float] = []
	for bone_name: String in ["skirt0_0", "skirt9_0" if point.x < 0.0 else "skirt1_0"]:
		var bone := skeleton.find_bone(bone_name)
		if bone < 0:
			return _moved[skeleton.find_bone("hips")]
		found.append(skeleton.global_transform * _from_rest(bone))
		sides.append(skeleton.get_bone_global_rest(bone).origin.x)
	return found[0].interpolate_with(found[1], clampf(inverse_lerp(sides[0], sides[1], point.x), 0.0, 1.0))
