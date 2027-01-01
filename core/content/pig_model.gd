class_name PigModel
extends Node3D
## Root script for the pig's scene: moves its legs, changes its eyes, and oinks. Unless it is awake, its
## head and legs hang loose from its body. Only for show: each machine simulates its own.

enum Mood { AWAKE, OUT, DEAD }

const KICKING := 16.0 ## Radians of leg swing per second, in someone's arms.
const SWING := 0.6

const MOST_CUT := 3 ## Legs, when it is dismembered.
const HEAD_MASS := 6.0
const LEG_MASS := 2.0
const HEAD_BEND := 45.0 ## Degrees that they can swing from how it stands.
const LEG_BEND := 80.0
const SNAP := 0.28 ## Seconds that a bite takes: its head goes up and then down,
const SNAP_BEND := 0.75 ## this far, in radians.
const JUMPED := 0.6 ## If its body moves this far at once it was put there, so the rest goes along.

@export var skins: Array[Material] = [] ## By mood. Only the eyes differ.
@export var idle_sound := &"pig_oink" ## Played now and then while awake.
@export var leg_length := 0.24 ## Used for limp leg physics.
@export var stride := 9.0 ## Radians of leg swing per metre. Less for longer steps.
@export var thickness := 1.0 ## Of its limp head and legs, and its wounds, next to the pig's.
@export var swing_scale := 1.0 ## Multiplies leg swing range when walking or galloping.

var mood := Mood.AWAKE
var held := false

var _shown := false
var _cut := false ## Whether it still has to lose its legs.
var _anchor: RigidBody3D ## Goes where its body is, for the rest to hang from. Only there while it is limp.
var _limp: Dictionary[Node3D, RigidBody3D] = {} ## Head or leg -> what it follows.
var _stars: StarRing
var _phase := 0.0
var _snap_left := 0.0 ## Seconds of a bite still to go.
var _speed := 0.0
var _was_at := Vector3.INF
var _next_oink := randf_range(1.0, 7.0)


## `pig` is {health, out}, plus `burned` if fire killed it, or `cut`, a random number, if it was dismembered, as in MatchState.
static func mood_of(pig: Dictionary) -> Mood:
	return Mood.DEAD if pig.health <= 0 else Mood.OUT if pig.out > 0.0 else Mood.AWAKE


func show_pig(pig: Dictionary) -> void:
	if _shown and mood == mood_of(pig):
		return
	mood = mood_of(pig)
	$Head/Mesh.set_surface_override_material(0, skins[mood])
	if has_node(^"Head/Eyes"): # Round ones stick out. Shut or dead, they are painted on.
		$Head/Eyes.visible = mood == Mood.AWAKE
	if pig.has("cut"):
		_lose_legs(pig.cut, _shown) # If not, this one lost them before somebody picked it up or dropped it.
	_shown = true
	if pig.has("burned"):
		Burn.blacken(self)
		var smoke := Burn.plume()
		smoke.position = $Body.position
		add_child(smoke)
	if mood == Mood.OUT and _stars == null:
		_stars = StarRing.new()
		_stars.head = $Head/Crown
		add_child(_stars)
	elif mood != Mood.OUT and _stars:
		_stars.queue_free()
		_stars = null


## Bites at whatever is in front of it.
func snap() -> void:
	_snap_left = SNAP


## In a barrel only its head shows.
func tuck_in(tucked: bool) -> void:
	$Legs.visible = not tucked


func _process(delta: float) -> void:
	var step := (global_position - _was_at) * Vector3(1, 0, 1) if _was_at.is_finite() else Vector3.ZERO
	_was_at = global_position
	_speed = lerpf(_speed, step.length() / maxf(delta, 0.001), 1.0 - exp(-10.0 * delta))
	for part in _limp:
		# Only turned, so that nothing comes apart when it is swung around.
		part.basis = _anchor.global_basis.orthonormalized().inverse() * _limp[part].global_basis.orthonormalized()
	if mood == Mood.AWAKE:
		_move_parts(delta)
	_next_oink -= delta
	if _next_oink <= 0.0:
		_next_oink = randf_range(3.0, 9.0)
		if mood == Mood.AWAKE and idle_sound != &"":
			Sfx.play(idle_sound, global_position)


## Its legs and head while it is awake.
func _move_parts(delta: float) -> void:
	_phase += delta * (KICKING if held else _speed * stride)
	var motion := 1.0 if held else clampf(_speed / 1.5, 0.0, 1.25)
	var swing := SWING * swing_scale * motion
	for i in 4:
		var leg: Node3D = $Legs.get_child(i)
		var leg_phase := _phase + PI * float(i == 0 or i == 3)
		var goal := Quaternion(Vector3.RIGHT, sin(leg_phase) * swing)
		leg.quaternion = leg.quaternion.slerp(goal, 1.0 - exp(-20.0 * delta))
		var lower := leg.get_node_or_null(^"Lower") as Node3D
		if lower:
			# Front knees tuck backward (-X) as the leg lifts; hind hocks flex forward (+X) slightly.
			var lift := maxf(0.0, cos(leg_phase)) * motion
			var bend := (-1.15 if i < 2 else 0.75) * lift
			lower.quaternion = lower.quaternion.slerp(Quaternion(Vector3.RIGHT, bend), 1.0 - exp(-20.0 * delta))
	if _snap_left > 0.0:
		_snap_left -= delta
		$Head.quaternion = Quaternion(Vector3.RIGHT, sin(TAU * (1.0 - maxf(_snap_left, 0.0) / SNAP)) * SNAP_BEND)
	else:
		$Head.quaternion = $Head.quaternion.slerp(Quaternion.IDENTITY, 1.0 - exp(-10.0 * delta))


func _physics_process(delta: float) -> void:
	if mood == Mood.AWAKE:
		if _anchor:
			_limp.clear()
			_anchor.queue_free()
			_anchor = null
		return
	if _anchor == null:
		_go_limp()
	var at := global_transform.orthonormalized()
	var moved := at * _anchor.global_transform.affine_inverse()
	if at.origin.distance_to(_anchor.global_position) > JUMPED + 40.0 * delta:
		for part in _limp:
			_limp[part].global_transform = moved * _limp[part].global_transform
	_anchor.global_transform = at
	if _cut:
		_cut = false
		for leg: Node3D in $Legs.get_children():
			if leg not in _limp:
				_drop_leg(leg)


func _go_limp() -> void:
	_anchor = _make_body(CapsuleShape3D.new(), Vector3.ZERO)
	_anchor.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC
	_anchor.freeze = true
	_anchor.collision_mask = 0
	add_child(_anchor)
	_anchor.global_transform = global_transform.orthonormalized()
	var skull := CapsuleShape3D.new()
	skull.radius = 0.15 * thickness
	skull.height = 0.34 * thickness
	_hang($Head, _make_body(skull, Vector3(0, 0.03, -0.16) * thickness, PI / 2.0), HEAD_MASS, HEAD_BEND, Basis(Vector3.FORWARD, Vector3.UP, Vector3.RIGHT))
	for leg: Node3D in $Legs.get_children():
		if leg.visible and not leg.has_meta(&"cut"):
			_hang(leg, _make_leg(), LEG_MASS, LEG_BEND, Basis(Vector3.DOWN, Vector3.RIGHT, Vector3.BACK))


func _make_leg() -> RigidBody3D:
	var shape := CapsuleShape3D.new()
	shape.radius = 0.055 * thickness
	shape.height = leg_length + 0.04 * thickness
	return _make_body(shape, Vector3(0, -leg_length * 0.42, 0))


func _make_body(shape: Shape3D, middle: Vector3, pitch := 0.0) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.top_level = true
	body.collision_layer = 0
	body.collision_mask = 0 if held else Player.SOLID_MASK # Don't snag on things while carried.
	body.gravity_scale = Player.LIMP_GRAVITY / float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	body.angular_damp = 1.0
	var holder := CollisionShape3D.new()
	holder.shape = shape
	holder.position = middle
	holder.rotation.x = pitch
	body.add_child(holder)
	return body


## Joints point along their X, which `along` turns the way this part does. Built standing, because bends are measured from there.
func _hang(part: Node3D, body: RigidBody3D, mass: float, bend: float, along: Basis) -> void:
	body.mass = mass
	body.can_sleep = false
	_anchor.add_child(body)
	var rest := Transform3D(Basis.IDENTITY, ($Legs.transform if part != $Head else Transform3D.IDENTITY) * part.position)
	body.global_transform = _anchor.global_transform * rest
	var joint := ConeTwistJoint3D.new()
	joint.swing_span = deg_to_rad(bend)
	joint.twist_span = deg_to_rad(25.0)
	joint.top_level = true
	_anchor.add_child(joint)
	joint.global_transform = body.global_transform * Transform3D(along)
	joint.node_a = joint.get_path_to(_anchor)
	joint.node_b = joint.get_path_to(body)
	_limp[part] = body
	if get_parent() is RigidBody3D:
		body.linear_velocity = get_parent().linear_velocity


## Takes off one to three legs, the same ones on every machine. They only fly if it happened `just_now`.
func _lose_legs(luck: int, just_now: bool) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = luck
	var legs := $Legs.get_children()
	for i in rng.randi_range(1, MOST_CUT):
		var leg: MeshInstance3D = legs.pop_at(rng.randi_range(0, legs.size() - 1))
		leg.set_meta(&"cut", true)
		leg.visible = just_now
		var wound := _make_wound(0.075, 0.05)
		wound.position = leg.position + Vector3(signf(leg.position.x) * 0.01, -0.035, 0) * thickness
		wound.rotation.z = signf(leg.position.x) * 0.5
		add_child(wound)
		if just_now:
			var blood := Dismember.blood(26)
			blood.position = wound.position
			blood.rotation.z = -signf(leg.position.x) * 2.0 # Out and down.
			add_child(blood)
			blood.emitting = true
	_cut = just_now


## Throws a cut off leg away. It stays where it lands until the round is over.
func _drop_leg(leg: MeshInstance3D) -> void:
	if not leg.has_meta(&"cut") or not leg.visible:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	var body := _make_leg()
	body.collision_mask = Player.SOLID_MASK
	(game.debris as Node if game else get_parent()).add_child(body)
	body.global_transform = leg.global_transform.orthonormalized()
	var loose: MeshInstance3D = leg.duplicate()
	leg.hide()
	loose.transform = Transform3D.IDENTITY
	body.add_child(loose)
	var wound := _make_wound(0.06, 0.02)
	wound.position.y = 0.055 * thickness
	loose.add_child(wound)
	var blood := Dismember.blood(12)
	loose.add_child(blood)
	blood.emitting = true
	var away: Vector3 = (body.global_position - $Body.global_position) * Vector3(1, 0, 1)
	body.linear_velocity = away.normalized() * Ragdoll.FLING + Vector3.UP * Ragdoll.FLING
	body.angular_velocity = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * Ragdoll.FLING_SPIN


func _make_wound(radius: float, height: float) -> MeshInstance3D:
	var flesh := CylinderMesh.new()
	flesh.top_radius = radius * thickness
	flesh.bottom_radius = radius * thickness
	flesh.height = height * thickness
	flesh.radial_segments = 8
	flesh.rings = 0
	flesh.material = StandardMaterial3D.new()
	flesh.material.albedo_color = Dismember.FLESH
	flesh.material.roughness = 1.0
	var wound := MeshInstance3D.new()
	wound.mesh = flesh
	return wound
