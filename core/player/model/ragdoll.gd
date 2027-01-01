class_name Ragdoll
extends Node3D
## A body going limp: free physics, with nothing steering it unless it strays from where it really is. Each machine simulates
## its own, so poses can differ. On the server the real body goes wherever the ragdoll ends up once it has hit something.

const CHARACTER := preload("res://core/player/model/character.glb")
const SOLID_MASK := 0b101
const LAYER := 0b100000 ## Only ragdolls touch ragdolls: others, and their own arms and legs.
## Bone -> width and depth of its box. A torso of round parts would roll away.
const BOXES: Dictionary[String, Vector2] = {hips = Vector2(0.30, 0.20), spine = Vector2(0.26, 0.17), chest = Vector2(0.32, 0.21)}
const STIFFNESS := 7.0 ## How quickly joints stop swinging, per second. The body as a whole keeps turning.

## Bone (or its name without _l / _r) -> [length, radius, mass, swing in degrees].
## Knees and elbows are hinges, so they list [min, max] bend instead, measured
## from the rest pose; negative is forward.
const PARTS := {
	hips = [0.14, 0.14, 12.0, 0.0],
	spine = [0.18, 0.13, 10.0, 20.0],
	chest = [0.26, 0.16, 16.0, 20.0],
	head = [0.30, 0.10, 5.0, 40.0],
	upper_arm = [0.262, 0.065, 3.0, 80.0],
	forearm = [0.267, 0.05, 2.0, [-110.0, 30.0]],
	hand = [0.18, 0.045, 1.0, 35.0],
	thigh = [0.36, 0.08, 8.0, 65.0],
	shin = [0.40, 0.06, 4.0, [0.0, 140.0]],
	foot = [0.2, 0.045, 1.5, 25.0],
}

const LEAD_RATE := 10.0 ## How firmly it is steered to where they really are, per second, at FAR from there. Nothing steers it at NEAR.
const NEAR := 0.25
const FAR := 1.0
const LOST := 2.5 ## So far from the real body, it comes to that, and not the other way round.
const HELD_UP := 0.5 ## Further from the ragdoll than this, the real body is stuck behind an edge and gets lifted over it.
const STOPPED := 2.0 ## Being this much slower or faster than the real body means that it hit something.
const PIN_RATE := 20.0 ## How firmly spikes hold what is stuck on them, per second.
const IMPALED_AT := 1.0 ## The least speed to get stuck at, in m/s.
const CATCH_UP := 3.0 ## Extra speed per metre that it lies from where they really are.
const TOPPLE := 0.35 ## How much harder throws hit per metre above the hips, and softer below.
const SPRUNG := 6.0 ## Suddenly going up this fast means a bouncy pad. Slower is only the real body bumping along.
const THUD_SPEED := 2.5 ## Falls that end from this speed can be heard, in m/s.
const MIDDLE := 0.7 ## Above the feet: halfway between lying and standing up, so that neither is out of
const FALL_SLACK := 0.8 ## this reach.
const FLING := 3.0 ## How fast cut off limbs fly, in m/s,
const FLING_SPIN := 9.0 ## and turn, in radians per second.
## Over the left shoulder, seen by the carrier: legs in front, head behind, face down.
const SHOULDER := Vector3(-0.24, 1.52, 0.02)
const OVER_SHOULDER := Basis(Vector3(-1, 0, 0), Vector3(0, 0, 1), Vector3(0, 1, 0))
## Which way the other parts droop. Heads, hands and feet just dangle.
const DROOP: Dictionary[String, Vector3] = {
	spine = Vector3(0, -0.35, 0.93), chest = Vector3(0, -0.8, 0.6), thigh_l = Vector3(0, -0.8, -0.6), thigh_r = Vector3(0, -0.8, -0.6),
	shin_l = Vector3(0, -1, -0.1), shin_r = Vector3(0, -1, -0.1), upper_arm_l = Vector3(-0.15, -1, 0.1), upper_arm_r = Vector3(0.15, -1, 0.1),
	forearm_l = Vector3(0, -1, 0), forearm_r = Vector3(0, -1, 0),
}

## The player this belongs to. Their real speed carries the body along, so both end up in the same place.
var follow: Player
## Things that come off if the player dies.
var loose: Array[Node3D] = []
var gear: Dictionary[Node3D, ItemDef] = {} ## The items among those.

var _hair: Node3D
var _covered: Array[Node3D] = [] ## Hair and beard that a helmet hides until it comes off.
var _stars: StarRing
var _simulator: PhysicalBoneSimulator3D
var _half_turns := HalfTurns.new()
var _lost: Array[PhysicalBone3D] = [] ## Parts of limbs that were cut off. They lie wherever they land.
var _was_carried := false
var _was_inside := false
var _has_hit := false ## Whether it touched anything since it was last thrown.
var _joined: Array[Array] = [] ## [part, the part it hangs from, share of a turn between them that goes to the first]
var _fall_speed := 0.0
var _pins: Dictionary[PhysicalBone3D, Array] = {} ## Parts of the torso stuck on spikes -> [the spikes, where].
var _among: Dictionary[PhysicalBone3D, bool] = {} ## The ones that were that deep in spikes already.
var _led := Vector3.ZERO ## The player's speed a moment ago,
var _events_seen := 0 ## and how many events had happened to them.


func _physics_process(delta: float) -> void:
	_stiffen(delta)
	if follow == null:
		return
	if held_still(follow.is_inside(), follow.global_position + Vector3.UP * 0.9):
		_led = Vector3.ZERO
		_pins.clear()
		return
	var carrier := follow.carrier()
	var change := follow.velocity - _led
	var thrown := follow.events_taken != _events_seen or is_sprung(change, follow.velocity)
	if follow.events_taken == _events_seen: # The ragdoll may have landed a little sooner or later.
		change.y = maxf(0.0, follow.velocity.y - (_simulator.get_node(^"hips") as PhysicalBone3D).linear_velocity.y)
	_led = follow.velocity
	_events_seen = follow.events_taken
	if thrown and not carrier and not _was_carried:
		knock(change)
	for part in _attached():
		_touch(part, carrier == null) # Don't snag on things while carried.
		if _was_carried and not carrier:
			part.linear_velocity = follow.velocity # Leaves with the toss.
	_was_carried = carrier != null
	var hips: PhysicalBone3D = _simulator.get_node(^"hips")
	_fall_speed = maxf(_fall_speed, -hips.linear_velocity.y)
	if -hips.linear_velocity.y < _fall_speed * 0.4:
		if carrier == null and _fall_speed > THUD_SPEED:
			Sfx.play(&"body_fall", hips.global_position)
		_fall_speed = 0.0
	if carrier:
		var low := Player.EYE_HEIGHT - carrier.eye_height()
		_pins.clear()
		hang_on(carrier.global_transform.translated(Vector3.DOWN * low), carrier.velocity, delta)
	else:
		keep_with(follow.loose_body(), follow.global_position + Vector3.UP * MIDDLE, follow.velocity, delta)
		if not follow.alive:
			_impale()


## The dead get stuck on spikes that they come down on, until something throws them off or someone picks them up.
func _impale() -> void:
	var away := follow.global_position - _middle()
	if follow.loose_body() == null and Vector2(away.x, away.z).length() > FAR: # They are really somewhere else.
		_pins.clear()
	var space := get_world_3d().direct_space_state
	for part: PhysicalBone3D in [_part(^"hips"), _part(^"spine"), _part(^"chest")]:
		var spikes := HazardArea.spikes_at(space, part.global_position)
		if spikes and not _among.get(part, false) and part.linear_velocity.y < -IMPALED_AT:
			if _pins.is_empty():
				Dismember.splash(get_parent(), part.global_position)
			_pins[part] = [spikes, part.global_position]
		_among[part] = spikes != null
		if not _pins.has(part):
			continue
		if not is_instance_valid(_pins[part][0]): # They broke.
			_pins.erase(part)
			continue
		part.linear_velocity = (_pins[part][1] - part.global_position) * PIN_RATE
		part.angular_velocity = Vector3.ZERO


## While something has swallowed it, keeps it there without any speed, so that it comes out with none of its own.
## Returns whether that is so.
func held_still(inside: bool, at: Vector3) -> bool:
	if inside or _was_inside: # Once more when it is let out, because that is somewhere else.
		var move := at - _middle()
		for part in _attached():
			var body := part.get_rid()
			var now: Transform3D = PhysicsServer3D.body_get_state(body, PhysicsServer3D.BODY_STATE_TRANSFORM)
			PhysicsServer3D.body_set_state(body, PhysicsServer3D.BODY_STATE_TRANSFORM, now.translated(move))
			part.linear_velocity = Vector3.ZERO
			part.angular_velocity = Vector3.ZERO
			_touch(part, not inside)
	_was_inside = inside
	return inside


static func is_sprung(change: Vector3, velocity: Vector3) -> bool:
	return minf(change.y, velocity.y) > SPRUNG


## Keeps the ragdoll and what it stands for together, whose middle is `at`. `body` is the real one, on the server only.
func keep_with(body: RigidBody3D, at: Vector3, velocity: Vector3, delta: float) -> void:
	if body and (body.get_contact_count() > 0 or (_middle_speed() - body.linear_velocity).length() > STOPPED):
		_has_hit = true
	if body == null or not _has_hit or body.global_position.distance_to(_middle()) > LOST:
		lead(at, velocity, delta)
		return
	var gap := _middle() - body.global_position
	var fix := _middle_speed() + gap * CATCH_UP * 2.0 - body.linear_velocity
	if gap.length() < HELD_UP:
		fix.y = 0.0 # It lies on the ground by itself.
	body.linear_velocity += fix * (1.0 - exp(-LEAD_RATE * delta))


func _middle() -> Vector3:
	return (_part(^"hips").global_position + _part(^"spine").global_position + _part(^"chest").global_position) / 3.0


func _middle_speed() -> Vector3:
	return (_part(^"hips").linear_velocity + _part(^"spine").linear_velocity + _part(^"chest").linear_velocity) / 3.0


func _part(part_name: NodePath) -> PhysicalBone3D:
	return _simulator.get_node(part_name)


## Slows down how fast parts turn against each other, as flesh does, without slowing the whole body.
func _stiffen(delta: float) -> void:
	var much := 1.0 - exp(-STIFFNESS * delta)
	for joint in _joined:
		var part: PhysicalBone3D = joint[0]
		var above: PhysicalBone3D = joint[1]
		var turning := (part.angular_velocity - above.angular_velocity) * much
		if part not in _lost and turning.length() > 0.02:
			part.angular_velocity -= turning * joint[2]
			above.angular_velocity += turning * (1.0 - joint[2])


func _touch(part: PhysicalBone3D, solid: bool) -> void:
	part.collision_layer = LAYER if solid else 0
	part.collision_mask = SOLID_MASK | LAYER if solid else 0


## Steers all of it to whatever it belongs to, whose middle is `at`, the harder the further it is from there.
func lead(at: Vector3, velocity: Vector3, delta: float) -> void:
	var gap := at - _middle()
	if absf(gap.y) < FALL_SLACK:
		gap.y = 0.0
	var much := clampf(inverse_lerp(NEAR, FAR, gap.length()), 0.0, 1.0)
	if much == 0.0:
		return
	var fix := velocity + gap * CATCH_UP - _middle_speed()
	if gap.y == 0.0:
		fix.y = 0.0 # Falls and bumps along by itself.
	for part in _attached():
		part.linear_velocity += fix * (1.0 - exp(-LEAD_RATE * much * delta))


## How fast its middle goes.
func speed() -> Vector3:
	return (_simulator.get_node(^"hips") as PhysicalBone3D).linear_velocity


## Changes the speed of the whole body, the upper half most, to topple it.
func knock(change: Vector3) -> void:
	_has_hit = false
	_pins.clear()
	var middle: float = _simulator.get_node(^"hips").global_position.y
	for part in _attached():
		part.linear_velocity += change * (1.0 + TOPPLE * clampf(part.global_position.y - middle, -1.0, 1.0))


## Holds the hips on the shoulder of someone standing at `place` and lets the rest dangle.
func hang_on(place: Transform3D, velocity: Vector3, delta: float) -> void:
	var hips: PhysicalBone3D = _simulator.get_node(^"hips")
	for part in _attached():
		_touch(part, false) # Don't snag on things.
	var gap := place * SHOULDER - hips.global_position
	hips.linear_velocity = velocity + gap * 0.4 / delta
	_turn_part(hips, (place.basis * OVER_SHOULDER * hips.global_basis.orthonormalized().inverse()).get_rotation_quaternion(), delta)
	for part_name in DROOP:
		var part: PhysicalBone3D = _simulator.get_node(part_name)
		if part in _lost:
			continue
		_turn_part(part, Quaternion(part.global_basis.y.normalized(), (place.basis * DROOP[part_name]).normalized()), delta)


func _turn_part(part: PhysicalBone3D, turn: Quaternion, delta: float) -> void:
	if turn.w < 0.0:
		turn = -turn
	if turn.get_angle() > 0.01:
		part.angular_velocity = turn.get_axis() * turn.get_angle() * 0.25 / delta


func _attached() -> Array[PhysicalBone3D]:
	var parts: Array[PhysicalBone3D] = []
	for part: PhysicalBone3D in _simulator.get_children():
		if part not in _lost:
			parts.append(part)
	return parts


## Cuts off a limb or a few. The same `luck` picks the same ones on every machine.
func dismember(luck: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck
	var skeleton: Skeleton3D = _simulator.get_parent()
	var middle: Vector3 = _simulator.get_node(^"spine").global_position
	var bones: Array[int] = []
	for bone_name in Dismember.pick(rng):
		var bone := skeleton.find_bone(bone_name)
		bones.append(bone)
		_half_turns.cut.append(bone_name)
		var limb: PhysicalBone3D = _simulator.get_node(bone_name)
		# Choosing no joint would leave the old one in place, so use one that holds nothing.
		limb.joint_type = PhysicalBone3D.JOINT_TYPE_6DOF
		for axis: String in ["x", "y", "z"]:
			limb.set("joint_constraints/%s/linear_limit_enabled" % axis, false)
			limb.set("joint_constraints/%s/angular_limit_enabled" % axis, false)
		var away := ((limb.global_position - middle) * Vector3(1, 0, 1)).normalized() * FLING + Vector3.UP * FLING
		var spin := Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * FLING_SPIN
		for part: PhysicalBone3D in _simulator.get_children():
			var up := part.get_bone_id()
			while up >= 0 and up != bone:
				up = skeleton.get_bone_parent(up)
			if up == bone:
				_lost.append(part)
				_touch(part, true)
				part.linear_velocity += away
				part.angular_velocity += spin
	Dismember.cut(skeleton, bones)
	for bone in bones:
		Dismember.bleed(skeleton, bone)


## Takes away what dismember() cut off.
func lose_limbs() -> void:
	for part in _lost:
		_touch(part, false)
		part.gravity_scale = 0.0
		part.linear_velocity = Vector3.ZERO
		part.global_position += Vector3.DOWN * 1000.0


## Chars the body and everything on it, and leaves it smoking.
func burn() -> void:
	var skeleton: Skeleton3D = _simulator.get_parent()
	Burn.blacken(skeleton)
	Burn.smoke(skeleton)


## Takes away the copies of items they no longer have.
func keep_only(items: Array) -> void:
	for node: Node3D in gear.keys():
		if gear[node] not in items:
			loose.erase(node)
			gear.erase(node)
			node.queue_free()


## They died: leave the hat and items to the game.
func let_go() -> void:
	gear.clear()
	for node in loose:
		node.queue_free()
	loose.clear()
	CosmeticDef.fit_together(_hair, null, CosmeticDef.HairFit.LOOSE)
	for node in _covered:
		node.show()
	_covered.clear()
	mark(true)


## Gives it the same face as `source`.
func wear_face(source: Skeleton3D) -> void:
	var own: MeshInstance3D = _simulator.get_parent().get_node(^"Body")
	own.set_surface_override_material(0, (source.get_node(^"Body") as MeshInstance3D).get_surface_override_material(0).duplicate())


## Closed eyes and circling stars for the knocked out, black Xs for eyes for the dead.
func mark(dead: bool) -> void:
	var face: MeshInstance3D = _simulator.get_parent().get_node(^"Body")
	face.get_surface_override_material(0).set_shader_parameter(&"eyes", 2 if dead else 1)
	for material in CosmeticDef.lenses(_simulator.get_parent()):
		material.set_shader_parameter(&"eyes", 2 if dead else 1)
	if dead and _stars:
		_stars.queue_free()
	elif not dead:
		_stars = StarRing.new()
		_stars.head = _simulator.get_node(^"head")
		add_child(_stars)


## Bone -> where it is in the world.
func bone_transforms() -> Dictionary[int, Transform3D]:
	var found: Dictionary[int, Transform3D] = {}
	for part: PhysicalBone3D in _simulator.get_children():
		found[part.get_bone_id()] = part.global_transform * part.body_offset.affine_inverse()
	return found


## Copies the pose of `source`, then lets go, moving as fast as `player` was. Later knocks reach it through them.
## Without a player it only moves with lead() and hang_on(). `body` is its model, if it isn't a player's.
func start(source: Skeleton3D, twist: TorsoTwist, worn: Array, player: Player, female := false, body: PackedScene = null) -> void:
	follow = player
	if player:
		_led = player.velocity
		_events_seen = player.events_taken
	top_level = true
	var model: Node3D = (body if body else CharacterModel.FEMALE if female else CHARACTER).instantiate()
	add_child(model)
	model.get_node("AnimationPlayer").queue_free()
	var skeleton: Skeleton3D = model.find_child("Skeleton3D")
	global_transform = source.global_transform * (global_transform.affine_inverse() * skeleton.global_transform).affine_inverse()

	var hat: Node3D
	var beard: Node3D
	var hides_beard := false
	var fit := CosmeticDef.HairFit.LOOSE
	for cosmetic: CosmeticDef in worn:
		var holder := cosmetic.attach(skeleton, female)
		if cosmetic.slot == &"hat":
			loose.append(holder)
			hat = holder
			fit = cosmetic.hair_fit
			hides_beard = cosmetic.hides_beard
		elif &"hat" in cosmetic.replaces:
			fit = cosmetic.hair_fit
			hides_beard = cosmetic.hides_beard
		elif cosmetic.slot == &"hair":
			_hair = holder
		elif cosmetic.slot == &"beard":
			beard = holder
	if worn.any(func(cosmetic: CosmeticDef) -> bool: return cosmetic.bares_chest):
		for part in CosmeticDef.BODY_PARTS:
			((skeleton.get_node(part) as MeshInstance3D).get_surface_override_material(0) as ShaderMaterial).set_shader_parameter(&"under_upper", null)
	if CosmeticDef.fit_together(_hair, hat, fit) and fit == CosmeticDef.HairFit.BUZZED:
		_covered.append(_hair)
	if beard and hides_beard:
		_covered.append(beard)
	for node in _covered:
		node.hide()

	# Built in the rest pose, because joint limits are measured from it.
	var simulator := PhysicalBoneSimulator3D.new()
	_simulator = simulator
	skeleton.add_child(simulator)
	for bone in skeleton.get_bone_count():
		if skeleton.get_bone_name(bone).trim_suffix("_l").trim_suffix("_r") in PARTS:
			simulator.add_child(_make_part(skeleton, bone))
	_join_parts(skeleton)
	skeleton.add_child(_half_turns)
	for drape: Drape in skeleton.find_children("*", "Drape", false, false):
		drape.on_feet = false
		skeleton.move_child(drape, -1) # After the body has moved.

	for bone in skeleton.get_bone_count():
		skeleton.set_bone_pose(bone, source.get_bone_pose(bone))
	if twist:
		twist.apply(skeleton)
	# Collarbones have no body of their own, so they go back to rest while the arms keep pointing the same way.
	for side: String in ["_l", "_r"]:
		var arm := skeleton.find_bone("upper_arm" + side)
		var collarbone := skeleton.find_bone("clavicle" + side)
		var turn := skeleton.get_bone_pose_rotation(collarbone) * skeleton.get_bone_pose_rotation(arm)
		skeleton.reset_bone_pose(collarbone)
		skeleton.set_bone_pose_rotation(arm, skeleton.get_bone_pose_rotation(collarbone).inverse() * turn)
	simulator.physical_bones_start_simulation()
	if player:
		knock(player.velocity)


## Lists what hangs from what, and lets parts that touch in the rest pose pass through each other, or they would push apart.
func _join_parts(skeleton: Skeleton3D) -> void:
	var parts := _attached()
	for part in parts:
		var up := skeleton.get_bone_parent(part.get_bone_id())
		while up >= 0 and not _simulator.has_node(skeleton.get_bone_name(up)):
			up = skeleton.get_bone_parent(up)
		if up >= 0:
			var above := _part(skeleton.get_bone_name(up))
			_joined.append([part, above, _heft(above) / (_heft(above) + _heft(part))])
		var info := _info(part.name)
		var rest := skeleton.get_bone_global_rest(part.get_bone_id())
		for other in parts:
			if other.get_index() <= part.get_index():
				continue
			var its_rest := skeleton.get_bone_global_rest(other.get_bone_id())
			var near := Geometry3D.get_closest_points_between_segments(rest.origin, rest * (Vector3.UP * info[0]), its_rest.origin, its_rest * (Vector3.UP * _info(other.name)[0]))
			if near[0].distance_to(near[1]) < info[1] + _info(other.name)[1] + 0.03:
				part.add_collision_exception_with(other)


## How hard a part is to turn, roughly.
func _heft(part: PhysicalBone3D) -> float:
	var info := _info(part.name)
	return part.mass * (info[0] * info[0] + info[1] * info[1])


func _info(bone_name: String) -> Array:
	return PARTS[bone_name.trim_suffix("_l").trim_suffix("_r")]


func _make_part(skeleton: Skeleton3D, bone: int) -> PhysicalBone3D:
	var bone_name := skeleton.get_bone_name(bone)
	var info := _info(bone_name)
	var part := PhysicalBone3D.new()
	part.name = bone_name
	part.bone_name = bone_name
	_touch(part, true)
	part.mass = info[2]
	part.friction = 0.7
	part.bounce = LimpBody.BOUNCE
	part.gravity_scale = Player.LIMP_GRAVITY / float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	part.angular_damp = 0.1
	# Bones run along their own +Y.
	var middle: Vector3 = Vector3.UP * info[0] / 2.0
	part.body_offset = Transform3D(Basis.IDENTITY, middle)

	var shape := CollisionShape3D.new()
	if BOXES.has(bone_name):
		var box := BoxShape3D.new()
		box.size = Vector3(BOXES[bone_name].x, info[0] + 0.06, BOXES[bone_name].y)
		shape.shape = box
		var turned := skeleton.get_bone_global_rest(bone).basis.orthonormalized() # Its width goes from side to side.
		shape.basis = turned.inverse() * Basis(turned.y.cross(Vector3.BACK).normalized(), turned.y, turned.y.cross(Vector3.BACK).normalized().cross(turned.y))
	else:
		var capsule := CapsuleShape3D.new()
		capsule.radius = info[1]
		capsule.height = maxf(info[0], info[1] * 2.0)
		shape.shape = capsule
	part.add_child(shape)

	if info[3] is Array:
		# Hinges turn around their Z, which is set to the axis that bends the limb forward.
		var rest := skeleton.get_bone_global_rest(bone).basis.orthonormalized()
		var axis := rest.y.cross(Vector3.FORWARD).normalized()
		part.joint_offset = Transform3D(rest.inverse() * Basis(rest.y, axis.cross(rest.y), axis), -middle)
		part.joint_type = PhysicalBone3D.JOINT_TYPE_HINGE
		part.set(&"joint_constraints/angular_limit_enabled", true)
		part.set(&"joint_constraints/angular_limit_lower", info[3][0])
		part.set(&"joint_constraints/angular_limit_upper", info[3][1])
	elif info[3] > 0.0:
		# Cones point along their X.
		part.joint_offset = Transform3D(Basis(Vector3.UP, Vector3.LEFT, Vector3.BACK), -middle)
		part.joint_type = PhysicalBone3D.JOINT_TYPE_CONE
		part.set(&"joint_constraints/swing_span", info[3])
		part.set(&"joint_constraints/twist_span", 25.0)
	return part
