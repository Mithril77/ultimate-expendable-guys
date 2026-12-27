class_name Ragdoll
extends Node3D
## A dead body going limp. Each machine simulates its own, so where it lands can
## differ slightly. Nothing in the game may depend on it.

const CHARACTER := preload("res://core/player/model/character.glb")
const SOLID_MASK := 0b101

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

const LEAD_RATE := 10.0 ## How firmly the torso keeps to the player's real speed, per second.
const CATCH_UP := 3.0 ## Extra speed per metre that it lies from where they really are.
const TOPPLE := 0.35 ## How much harder throws hit per metre above the hips, and softer below.
const SPRUNG := 1.0 ## A sudden gain in upward speed like this is a bounce.
const THUD_SPEED := 2.5 ## Falls that end from this speed can be heard, in m/s.
const SLACK := 0.6 ## How far the hips may lie from a player at rest before being pulled along.
const FALL_SLACK := 0.8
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

var _hair: Node3D
var _covered: Array[Node3D] = [] ## Hair and beard that a helmet hides until it comes off.
var _stars: StarRing
var _simulator: PhysicalBoneSimulator3D
var _half_turns := HalfTurns.new()
var _lost: Array[PhysicalBone3D] = [] ## Parts of limbs that were cut off. They lie wherever they land.
var _was_carried := false
var _fall_speed := 0.0
var _led := Vector3.ZERO ## The player's speed a moment ago,
var _events_seen := 0 ## and how many events had happened to them.


func _physics_process(delta: float) -> void:
	if follow == null:
		return
	var carrier := follow.carrier()
	var change := follow.velocity - _led
	var thrown := follow.events_taken != _events_seen or minf(change.y, follow.velocity.y) > SPRUNG # Not landings.
	if follow.events_taken == _events_seen: # The ragdoll may have landed a little sooner or later.
		change.y = maxf(0.0, follow.velocity.y - (_simulator.get_node(^"hips") as PhysicalBone3D).linear_velocity.y)
	_led = follow.velocity
	_events_seen = follow.events_taken
	if thrown and not carrier and not _was_carried:
		knock(change)
	for part in _attached():
		part.collision_mask = 0 if carrier else SOLID_MASK # Don't snag on things while carried.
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
		hang_on(carrier.global_transform.translated(Vector3.DOWN * low), carrier.velocity, delta)
	else:
		lead(follow.global_position + Vector3.UP * 0.2, follow.velocity, delta)


## Pulls the torso along with whatever it belongs to, whose middle is `at`.
func lead(at: Vector3, velocity: Vector3, delta: float) -> void:
	var hips: PhysicalBone3D = _simulator.get_node(^"hips")
	var gap := at - hips.global_position
	if absf(gap.y) < FALL_SLACK:
		gap.y = 0.0
	var moving := Vector3(velocity.x, 0, velocity.z).length() > 0.5
	if not moving and gap.length() <= SLACK:
		return
	var torso: Array[PhysicalBone3D] = [hips, _simulator.get_node(^"spine"), _simulator.get_node(^"chest")]
	var speed := (torso[0].linear_velocity + torso[1].linear_velocity + torso[2].linear_velocity) / 3.0
	var fix := velocity + gap * CATCH_UP - speed
	if gap.y == 0.0:
		fix.y = 0.0 # Falls and bumps along by itself.
	for part in torso:
		part.linear_velocity += fix * (1.0 - exp(-LEAD_RATE * delta))


## How fast its middle goes.
func speed() -> Vector3:
	return (_simulator.get_node(^"hips") as PhysicalBone3D).linear_velocity


## Changes the speed of the whole body, the upper half most, to topple it.
func knock(change: Vector3) -> void:
	var middle: float = _simulator.get_node(^"hips").global_position.y
	for part in _attached():
		part.linear_velocity += change * (1.0 + TOPPLE * clampf(part.global_position.y - middle, -1.0, 1.0))


## Holds the hips on the shoulder of someone standing at `place` and lets the rest dangle.
func hang_on(place: Transform3D, velocity: Vector3, delta: float) -> void:
	var hips: PhysicalBone3D = _simulator.get_node(^"hips")
	for part in _attached():
		part.collision_mask = 0 # Don't snag on things.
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
				part.collision_mask = SOLID_MASK
				part.linear_velocity += away
				part.angular_velocity += spin
	Dismember.cut(skeleton, bones)
	for bone in bones:
		Dismember.bleed(skeleton, bone)


## Takes away what dismember() cut off.
func lose_limbs() -> void:
	for part in _lost:
		part.collision_mask = 0
		part.gravity_scale = 0.0
		part.linear_velocity = Vector3.ZERO
		part.global_position += Vector3.DOWN * 1000.0


## Chars the body and everything on it, and leaves it smoking.
func burn() -> void:
	var skeleton: Skeleton3D = _simulator.get_parent()
	Burn.blacken(skeleton)
	Burn.smoke(skeleton)


## They died: leave the hat and items to the game.
func let_go() -> void:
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
		elif cosmetic.slot == &"hair":
			_hair = holder
		elif cosmetic.slot == &"beard":
			beard = holder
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


func _make_part(skeleton: Skeleton3D, bone: int) -> PhysicalBone3D:
	var bone_name := skeleton.get_bone_name(bone)
	var info: Array = PARTS[bone_name.trim_suffix("_l").trim_suffix("_r")]
	var part := PhysicalBone3D.new()
	part.name = bone_name
	part.bone_name = bone_name
	part.collision_layer = 0
	part.collision_mask = SOLID_MASK
	part.mass = info[2]
	part.friction = 0.4
	part.gravity_scale = Player.LIMP_GRAVITY / float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	part.angular_damp = 1.0
	# Bones run along their own +Y.
	var middle: Vector3 = Vector3.UP * info[0] / 2.0
	part.body_offset = Transform3D(Basis.IDENTITY, middle)

	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = info[1]
	shape.shape.height = maxf(info[0], info[1] * 2.0)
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
