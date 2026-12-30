class_name Pig
extends LooseItem
## A pig nobody holds. Awake, it wanders around by itself; knocked out or dead, it tumbles like any
## other loose item. Only the server simulates it. The Princess is one too, but she stands up, and only takes a few steps unless she has to get away from danger.

signal fell(distance: float) ## Server only: it landed.

const LAYER := 0b1000 ## What hazards look for. Players walk through it, but nudge it aside.
const WALK_SPEED := 1.6
const ACCEL := 25.0
const TURN_RATE := 4.0
const LOOK_AHEAD := 0.75 ## From its middle.
const DEEPEST_STEP := 1.0 ## It turns back at bigger drops than this.
const UPRIGHT_RATE := 9.0
const STILL_SPEED := 1.0
const BOUNCE := 0.6 ## Share of its speed that it keeps when it hits something, unless it is awake.
const NUDGE_REACH := 0.75
const NUDGE_SPEED := 4.0
const FLEE_SPEED := 3.2 ## For the Princess,
const SAFE := 6.0 ## who wants to be this far from danger.
const STROLL_SPEED := 1.8 ## With nothing to fear she takes a few steps now and then,
const STROLL_TIME := Vector2(0.5, 1.3) ## for this many seconds,
const STROLL_EVERY := Vector2(3.0, 8.0) ## after standing around for this many,
const STROLL_FAR := 2.5 ## and stays this close to where she was.
const LOOK_ROUND := 0.25 ## Seconds between looking where to go.
const WAYS := 16 ## How many ways she considers.
const WORTH_IT := 0.15 ## How much safer a step has to be.
const PERSON_DAMP := 6.0 ## Flops down instead of rolling on like a barrel.
const SENT_EVERY := 2.0 / 60.0 ## Seconds between the server's updates.
const PERSON_TOP := 1.15 ## Above the middle, for things that fly past her.

## See MatchState.players.
var pig: Dictionary
var def: ItemDef
var nudge := Vector3.ZERO ## Server only: how fast players push it aside.
var stuck := 0.0 ## Server only: seconds until a trap lets go of it.
var fall_speed := 0.0 ## The most it had within the last HazardArea.FALL_MEMORY.
var thrown_from := Vector3.INF ## Server only: where it was thrown from, for 2-point baskets.

var _model: PigModel
var _looks := StatusLooks.new()
var _mood := -1
var _glide_speed := Vector3.ZERO ## Clients only: how fast it goes, from the last two updates,
var _glided := 0 ## and when the last one came, in ms.
var _standing := CollisionShape3D.new()
var _lying := CollisionShape3D.new()
var _surface := PhysicsMaterial.new()
var _yaw := 0.0
var _goal_yaw := 0.0
var _is_walking := false
var _next_whim := 0.0
var _is_strolling := false
var _stroll_left := 0.0 ## Seconds until she stops, or below 0, since she did.
var _next_stroll := randf_range(STROLL_EVERY.x, STROLL_EVERY.y)
var _home := Vector3.INF
var _since_fall := 0.0
var _last_rise := 0.0
var _spikes: HazardArea ## Server only: what it is stuck on, dead.
var _fall_top := -INF


static func create_pig(item: Dictionary, simulated: bool) -> Pig:
	var loose := Pig.new()
	loose.def = Registry.items[item.id]
	loose.thrown_from = item.get("thrown_from", Vector3.INF)
	loose._model = loose.def.scene.instantiate()
	loose._model.position = Vector3.DOWN * MatchState.PIG_MIDDLE
	loose.add_child(loose._model)
	loose.add_child(loose._looks)
	loose.transform = Transform3D(Basis(item.turn), item.at)
	loose._goal = loose.transform
	loose.freeze = not simulated or item.has("loaded")
	loose.collision_layer = LAYER if simulated else 0
	loose.collision_mask = Player.SOLID_MASK
	if simulated:
		loose._add_shapes()
		loose.linear_velocity = item.push
	loose._glide_speed = item.push
	loose._glided = Time.get_ticks_msec()
	loose.show_pig(item.pig)
	if simulated and loose._mood != PigModel.Mood.AWAKE:
		loose.angular_velocity = Vector3.UP.cross(item.push).limit_length(7.0)
	return loose


func _add_shapes() -> void:
	var capsule := CapsuleShape3D.new()
	capsule.radius = MatchState.PIG_MIDDLE
	capsule.height = 1.25 if def.is_mount else 1.0
	_standing.shape = capsule
	_standing.rotation.x = PI / 2.0
	if def.is_person: # Upright, with its bottom as low as a pig's.
		capsule.radius = 0.3
		capsule.height = 1.6
		_standing.rotation.x = 0.0
		_standing.position.y = 0.8 - MatchState.PIG_MIDDLE
	var box := BoxShape3D.new()
	box.size = Vector3(0.48, 0.56, 0.96) if def.is_mount else Vector3(0.44, 0.46, 0.74) # Only its body: the head and legs hang loose, see PigModel.
	_lying.shape = box
	_lying.position = Vector3(0, 0.22, 0.0) if def.is_mount else Vector3(0, 0.07, 0.06)
	if def.is_person:
		var body := CapsuleShape3D.new() # Across, or it would stick in the ground when she drops.
		body.radius = LimpBody.RADIUS
		body.height = 1.2
		_lying.shape = body
		_lying.position = Vector3.ZERO
		_lying.rotation.x = PI / 2.0
	add_child(_standing)
	add_child(_lying)
	continuous_cd = true
	angular_damp = PERSON_DAMP if def.is_person else 1.0
	physics_material_override = _surface
	contact_monitor = true
	max_contacts_reported = 8
	body_entered.connect(func(_body: Node) -> void:
		if _mood != PigModel.Mood.AWAKE and linear_velocity.length() > HEARD_SPEED:
			landed.emit())


func _ready() -> void:
	set_process(freeze) # Clients only.


## Server only. Holds it still in the barrel of a cannon.
func load_in(barrel: Transform3D) -> void:
	freeze = true
	is_settled = true
	global_transform = barrel
	_model.tuck_in(true)


## Server only. The other way round.
func come_loose() -> void:
	set_process(false)
	freeze = false
	_model.tuck_in(false)
	_mood = -1 # What it does next depends on what became of it meanwhile.
	show_pig(pig)


func tuck_in(tucked: bool) -> void:
	_model.tuck_in(tucked)


## Call whenever `now` has changed.
func show_pig(now: Dictionary) -> void:
	pig = now
	_looks.follow(now.statuses)
	var mood := PigModel.mood_of(now)
	if mood == _mood:
		return
	_mood = mood
	if mood == PigModel.Mood.DEAD:
		stuck = 0.0
	_model.show_pig(now)
	if freeze:
		return
	var awake := mood == PigModel.Mood.AWAKE
	lock_rotation = awake
	can_sleep = mood == PigModel.Mood.DEAD
	is_settled = false
	sleeping = false
	gravity_scale = (Player.GRAVITY if awake else Player.LIMP_GRAVITY) / float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	_standing.set_deferred(&"disabled", not awake)
	_lying.set_deferred(&"disabled", awake)
	_surface.friction = 0.8 if def.is_person else 0.6
	_surface.bounce = 0.0 if awake else LimpBody.BOUNCE if def.is_person else BOUNCE
	if awake:
		_yaw = atan2(basis.z.x, basis.z.z)
		_goal_yaw = _yaw
		_is_walking = false
		_next_whim = randf_range(0.5, 1.5)


## The Princess, on her feet.
func is_standing_person() -> bool:
	return def.is_person and _mood == PigModel.Mood.AWAKE


## How fast it goes, on any machine.
func speed() -> Vector3:
	if not freeze:
		return linear_velocity
	return _glide_speed if Time.get_ticks_msec() - _glided < 150 else Vector3.ZERO


func glide_to(at: Vector3, turn: Quaternion) -> void:
	if not at.is_equal_approx(_goal.origin):
		var now := Time.get_ticks_msec()
		var updates := maxf(roundf((now - _glided) / 1000.0 / SENT_EVERY), 1.0) # Some get lost, and none come at quite the right time.
		_glide_speed = (at - _goal.origin) / (updates * SENT_EVERY)
		_glided = now
	super(at, turn)


func is_still() -> bool:
	return linear_velocity.length() < STILL_SPEED


## Server only.
func knock(push: Vector3) -> void:
	is_settled = false
	sleeping = false
	_spikes = null
	var limp := _mood != PigModel.Mood.AWAKE
	if limp:
		push.y *= Player.LIMP_LIFT
		angular_velocity += Vector3.UP.cross(push).limit_length(7.0)
	linear_velocity = Vector3(linear_velocity.x + push.x, maxf(linear_velocity.y, push.y), linear_velocity.z + push.z)


## Makes room for a player whose feet are at `feet`.
func nudge_from(feet: Vector3) -> void:
	var gap := position - feet
	if absf(gap.y) < 1.5:
		gap.y = 0.0
		if gap.length() < NUDGE_REACH:
			nudge += gap.normalized() * NUDGE_SPEED


func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	var speed := state.linear_velocity
	var ground: Node = null
	for i in state.get_contact_count():
		if state.get_contact_local_normal(i).y > 0.6:
			ground = state.get_contact_collider_object(i) as Node
	_since_fall += state.step
	if -speed.y >= fall_speed or _since_fall > HazardArea.FALL_MEMORY:
		fall_speed = maxf(-speed.y, 0.0)
		_since_fall = 0.0
	var surface: PhysicsMaterial = ground.physics_material_override if ground is StaticBody3D else null
	if surface and surface.bounce > 0.0 and _last_rise < -Player.BOUNCE_MIN_FALL:
		speed.y = Player.BOUNCE_SPEED if _mood == PigModel.Mood.AWAKE else Player.LIMP_BOUNCE_SPEED
		_fall_top = position.y
	elif ground:
		if _fall_top - position.y > 1.0:
			fell.emit(_fall_top - position.y)
		_fall_top = position.y
	else:
		_fall_top = maxf(_fall_top, position.y)
	_last_rise = speed.y
	if _mood == PigModel.Mood.AWAKE:
		speed = _wander(state, speed, ground != null, Player.ICE_GRIP if surface and surface.friction < Player.ICE_FRICTION else 1.0)
	elif def.is_person and ground and speed.length() < LimpBody.REST_SPEED: # Comes to rest instead of rolling on.
		var slower := exp(-LimpBody.REST_DAMP * state.step)
		speed *= Vector3(slower, 1.0, slower)
		state.angular_velocity *= slower
	if _mood == PigModel.Mood.DEAD and _spikes == null and maxf(-speed.y, fall_speed) > Ragdoll.IMPALED_AT: # It may have landed just now.
		_spikes = HazardArea.spikes_at(state.get_space_state(), state.transform.origin)
		if _spikes:
			var game: Match = get_tree().get_first_node_in_group(&"match")
			game.splash.call_deferred(state.transform.origin)
	if is_instance_valid(_spikes):
		speed = -state.total_gravity * state.step # Held up.
		state.angular_velocity = Vector3.ZERO
	if stuck > 0.0:
		stuck -= state.step
		speed = Vector3(0, minf(speed.y, 0.0), 0)
	state.linear_velocity = speed


## Turns to wherever the most danger is left behind, or stays if this is as good as it gets.
func _flee(state: PhysicsDirectBodyState3D) -> void:
	_next_whim = LOOK_ROUND
	_is_walking = false
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game == null:
		return
	var dangers := game.dangers()
	var least := _threat(state.transform.origin, dangers) - WORTH_IT
	if least <= 0.0:
		_stroll(state, dangers)
		return
	_is_strolling = false
	for i in WAYS:
		var yaw := TAU * i / WAYS
		var ahead := Vector3.FORWARD.rotated(Vector3.UP, yaw)
		var threat := _threat(state.transform.origin + ahead, dangers)
		if threat < least and _is_clear(state, ahead):
			least = threat
			_goal_yaw = yaw
			_is_walking = true
	if _is_walking:
		_home = Vector3.INF
	else: # As safe as it gets.
		_stroll(state, dangers)


## A few steps some way or other now and then, but never closer to danger.
func _stroll(state: PhysicsDirectBodyState3D, dangers: Array[AABB]) -> void:
	var at := state.transform.origin
	if at.distance_to(_home) > STROLL_FAR * 2.0: # Someone brought her here.
		_home = at
	_stroll_left -= LOOK_ROUND
	if not _is_strolling and -_stroll_left > _next_stroll:
		var yaw := randf() * TAU
		if at.distance_to(_home) > STROLL_FAR:
			yaw = atan2(at.x - _home.x, at.z - _home.z) # Back again.
		_goal_yaw = yaw
		_is_strolling = true
		_stroll_left = randf_range(STROLL_TIME.x, STROLL_TIME.y)
		_next_stroll = randf_range(STROLL_EVERY.x, STROLL_EVERY.y)
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, _goal_yaw)
	if _is_strolling and (_stroll_left <= 0.0 or not _is_clear(state, ahead) or _threat(at + ahead, dangers) > _threat(at, dangers) + 0.01):
		_is_strolling = false
		_stroll_left = minf(_stroll_left, 0.0)
	_is_walking = _is_strolling


## 0 if nothing is too close.
func _threat(at: Vector3, dangers: Array[AABB]) -> float:
	var sum := 0.0
	for box in dangers:
		sum += pow(maxf(SAFE - at.distance_to(at.clamp(box.position, box.end)), 0.0), 2.0)
	return sum


## Stands, turns and walks as it pleases. Returns its new speed.
func _wander(state: PhysicsDirectBodyState3D, speed: Vector3, grounded: bool, grip: float) -> Vector3:
	_next_whim -= state.step
	if _next_whim <= 0.0 and def.is_person:
		_flee(state)
	elif _next_whim <= 0.0:
		_is_walking = randf() < 0.65
		_next_whim = randf_range(1.5, 4.0) if _is_walking else randf_range(1.0, 3.0)
		_goal_yaw = _yaw + randf_range(-2.0, 2.0)
	if grounded:
		_yaw = rotate_toward(_yaw, _goal_yaw, TURN_RATE * (2.5 if def.is_person else 1.0) * state.step)
	var ahead := Vector3.FORWARD.rotated(Vector3.UP, _yaw)
	var going := _is_walking and grounded and absf(angle_difference(_yaw, _goal_yaw)) < 0.5
	if going and not _is_clear(state, ahead):
		if not def.is_person:
			_goal_yaw = _yaw + randf_range(1.5, PI) * (1.0 if randf() < 0.5 else -1.0)
		going = false
	_surface.friction = 0.0 if going or not grounded or nudge != Vector3.ZERO else 1.0
	var upright := Basis(Vector3.UP, _yaw)
	state.transform.basis = state.transform.basis.orthonormalized().slerp(upright, 1.0 - exp(-UPRIGHT_RATE * state.step))
	state.angular_velocity = Vector3.ZERO
	if not grounded:
		return speed
	var flat := Vector3(speed.x, 0, speed.z).move_toward((ahead * (STROLL_SPEED if _is_strolling else FLEE_SPEED if def.is_person else WALK_SPEED) if going else Vector3.ZERO) + nudge, ACCEL * grip * state.step)
	return Vector3(flat.x, speed.y, flat.z)


## Whether there is no wall ahead and something to walk on.
func _is_clear(state: PhysicsDirectBodyState3D, ahead: Vector3) -> bool:
	var space := state.get_space_state()
	var middle := state.transform.origin
	var spot := middle + ahead * LOOK_AHEAD
	var wall := space.intersect_ray(PhysicsRayQueryParameters3D.create(middle, spot, Player.SOLID_MASK))
	if not wall.is_empty() and wall.normal.y < 0.5:
		return false
	var deepest: Vector3 = Vector3.DOWN * (MatchState.PIG_MIDDLE + DEEPEST_STEP)
	return not space.intersect_ray(PhysicsRayQueryParameters3D.create(spot + Vector3.UP * 0.6, spot + deepest, Player.SOLID_MASK)).is_empty()
