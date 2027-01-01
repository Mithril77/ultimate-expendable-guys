class_name Skating
extends RefCounted
## How a player moves while standing on a skateboard, in place of Player._step_body(). Called only from
## Player._rollback_tick(), so it follows the same rule: synced state, input and the tick number decide everything.

## Flags in Player.skate, which is 0 off the board.
const ON := 1
const PUMP := 2 ## Knees bent.
const GRAB := 4 ## Holding the board in the air. Only then can they spin.
const PUSH := 8 ## Kicking off with one foot.
const AIR := 16
const GRIND := 32 ## Sliding along an edge, with the board across it.
const STRAIGHTEN := 64 ## Turning back in line with the way they are going, after a grind.
const BRAKE := 128 ## Skidding to a stop.

const PUSH_SPEED := 12.0 ## The fastest that pushing gets anyone. Slopes and pumping go beyond it,
const MAX_SPEED := 26.0 ## up to this.
const PUSH_ACCEL := 11.0 ## From a standstill,
const PUSH_ACCEL_FAST := 5.0 ## and close to PUSH_SPEED.
const BRAKING := 16.0
const SKID_SPEED := 3.0 ## Slower than this they just stop.
const DRAG := 0.8 ## Rolling on without a push.
const SIDE_GRIP := 38.0 ## How quickly the wheels stop it from drifting sideways.
const TURN_SLOW := 2.8 ## Radians per second, standing still
const TURN_FAST := 1.5 ## and at MAX_SPEED.
const TURN_AIR := 1.0
const TURN_EASE := 13.0 ## How quickly they lean into a turn and out of it, in radians per second, per second.
const GRAVITY := 30.0 ## Less than on foot, for time to do something up there.
const SLOPE_PULL := 26.0
const SLOPE_FLATNESS := 0.985 ## Cosine of 10 degrees: anything steeper is a slope to pump on.
const PUMP_ACCEL := 9.0
const CHARGE_TIME := 0.4 ## Seconds of bent knees on the flat for the highest jump,
const CHARGE_FADE := 0.25 ## and how long that lasts after letting go.
const JUMP_SPEED := 11.5 ## 2.2 m high,
const CHARGED_JUMP := 1.35 ## and with this much more speed 4 m.
const SPIN_SPEED := 7.0 ## Half a turn fits in a plain jump, and a full one in a charged jump. Faster makes the view dizzying.
const SPIN_EASE := 45.0 ## How quickly a spin gets going,
const SPIN_STOP := 90.0 ## and stops, in radians per second, per second.
const SETTLE_RATE := 11.0 ## Straightening out after a good landing: the share per second of what is left.
const LANDING_SLACK := deg_to_rad(75.0) ## Landing a spin further off than this from the way they are going, or straight backwards, throws them off,
const LANDING_SPEED := 4.0 ## unless they are slower than this.
const TRICK_BOOST := 1.5 ## Speed gained by landing each half turn of a spin, and for jumping off a grind,
const TRICK_SPEED := 18.0 ## up to this.
const TRICK_SLACK := deg_to_rad(55.0) ## How far short of a half turn still counts as one.
const CRASH_SPEED := 16.0 ## Riding straight into something at this speed, well above PUSH_SPEED, throws them off,
const CRASH_DAMAGE := 10 ## and hurts this much.
const DEFLECT_RATE := 12.0 ## How quickly the board turns along a wall that it scrapes past.
const GRIND_REACH := 1.2 ## How far to the side of the feet an edge may be,
const GRIND_SNAP := 12.0 ## and how quickly they are pulled onto it, in m/s.
const GRIND_DRAG := 0.5
const GRIND_MIN_SPEED := 2.0
const GRIND_ALONG := 0.5 ## Cosine of how far off the edge's direction they may be going.
const GRIND_TURN := deg_to_rad(30.0) ## How far the board has to be turned from the way they are going.
const GRIND_DROP := 0.25 ## Lower steps than this aren't edges.
const LAUNCH := 2.0 ## Rising this much faster than the ground does means leaving it.
const GROUND_REACH := 0.35
const STEEPEST := 0.6 ## Cosine. Anything steeper is a wall.


## Rolls on after the finish of a race, whatever they press.
static func coast(player: Player, delta: float) -> void:
	player.skate = ON if player.is_on_floor() else ON | AIR
	player.skate_spin = _settle(player.skate_spin, delta)
	player.skate_charge = 0.0
	player.skate_turn = 0.0
	player.skate_spun = 0.0


static func forward(heading: float) -> Vector3:
	return Vector3(-sin(heading), 0.0, -cos(heading))


## Which way the board points for someone stepping on: the way they are going, or else looking.
static func heading_for(velocity: Vector3, yaw: float) -> float:
	return atan2(-velocity.x, -velocity.z) if Vector2(velocity.x, velocity.z).length() > 2.0 else yaw


## The slope right under `player`, or zero in the air.
static func slope_under(player: Player) -> Vector3:
	var hit := player._ray(player.global_position + Vector3.UP * 0.5, player.global_position + Vector3.DOWN * GROUND_REACH)
	return hit.normal if not hit.is_empty() and hit.normal.y > STEEPEST else Vector3.ZERO


static func step(player: Player, delta: float, tick: int, knocked: bool) -> void:
	var input := player.input
	var was_grabbing := player.skate & GRAB != 0
	var was_grinding := player.skate & GRIND != 0
	var was_airborne := player.skate & AIR != 0
	player.skate = ON | player.skate & STRAIGHTEN
	player.stance = Player.Stance.STAND if player.stance == Player.Stance.STAND or player._has_headroom() else Player.Stance.CROUCH
	player._fit_shape()
	player._refresh_floor()
	var flat := Vector3(player.velocity.x, 0.0, player.velocity.z)
	if not knocked and (was_grinding or _is_across(player, flat)) and _grind(player, flat, was_grinding, delta, tick):
		return
	if was_grinding: # Off its end, or stopped.
		player.skate |= STRAIGHTEN
	if player.skate & STRAIGHTEN:
		player.skate_spin = _settle(player.skate_spin, delta)
		if player.skate_spin == 0.0:
			player.skate &= ~STRAIGHTEN
	var under := slope_under(player)
	var normal := under if under != Vector3.ZERO else Vector3.UP
	var leaving := knocked or player.velocity.y > maxf(_climb(flat, normal), 0.0) + LAUNCH
	var rolling := under != Vector3.ZERO and tick - player.ground_tick <= 1
	var grounded := not leaving and (player.is_on_floor() or rolling)
	if grounded and player._falls_unconscious(tick):
		player._step_limp(delta, tick, false)
		return
	if grounded or player.velocity.y >= 0.0:
		player.fall_top = player.global_position.y
	if grounded and player.skate_spin != 0.0 and player.skate & STRAIGHTEN == 0:
		if was_airborne and _lands_badly(flat, player.skate_heading + player.skate_spin, player.skate_spin):
			_fall_off(player, tick)
			player._step_limp(delta, tick, false)
			return
		if flat.length() < LANDING_SPEED: # Hardly moving, so they just face the new way.
			player.skate_heading = wrapf(player.skate_heading + player.skate_spin, -PI, PI)
			player.skate_spin = 0.0
		elif absf(player.skate_spin) > PI / 2.0: # Half a turn: they roll on the same way, facing back, until they push off.
			player.skate_heading = wrapf(player.skate_heading + PI, -PI, PI)
			player.skate_spin = wrapf(player.skate_spin + PI, -PI, PI)
		player.skate_spin = _settle(player.skate_spin, delta)
	if grounded and player.skate_spun != 0.0:
		var halves := floorf((absf(player.skate_spun) + TRICK_SLACK) / PI)
		var fast := flat.length()
		if fast > LANDING_SPEED:
			flat *= maxf(minf(fast + halves * TRICK_BOOST, TRICK_SPEED), fast) / fast
		player.skate_spun = 0.0

	var steer := -input.movement.x
	if was_grabbing and (grounded or not input.fire): # Letting go ends the spin, and it never turns into steering.
		player.skate_turn = 0.0
	var rise := player.velocity.y
	if grounded:
		player.ground_tick = tick
		player.skate_touched = tick
		player.wall_jumped = false
		player.air_jumped = false
		flat = _roll(player, flat, normal, steer, delta, tick)
		rise = 0.0 # Like walking, or it would snag where a slope begins.
	else:
		player.skate |= AIR
		if knocked or rise > JUMP_SPEED * CHARGED_JUMP: # Thrown or bounced off the ground.
			player.ground_tick = Player.LONG_AGO
		if not knocked:
			rise -= GRAVITY * delta
		if input.fire and (was_grabbing or not player.fire_held):
			player.skate |= GRAB
			var want := signf(steer) * SPIN_SPEED if absf(steer) > Player.STEP_DEADZONE else 0.0
			if want != 0.0:
				player.skate &= ~STRAIGHTEN
			player.skate_turn = move_toward(player.skate_turn if was_grabbing else 0.0, want, (SPIN_EASE if want != 0.0 else SPIN_STOP) * delta)
			player.skate_spun += player.skate_turn * delta
			player.skate_spin = wrapf(player.skate_spin + player.skate_turn * delta, -PI, PI)
		else:
			player.skate_turn = move_toward(player.skate_turn, steer * TURN_AIR, TURN_EASE * delta)
			var turn := player.skate_turn * delta
			player.skate_heading = wrapf(player.skate_heading + turn, -PI, PI)
			flat = flat.rotated(Vector3.UP, turn)

	if player._is_tangled():
		flat = flat.move_toward(flat.limit_length(Player.TANGLE_SPEED), Player.TANGLE_BRAKE * delta)

	var jump_wanted := tick - player.jump_tick <= player._to_ticks(Player.JUMP_BUFFER)
	if jump_wanted and tick - player.ground_tick <= player._to_ticks(Player.COYOTE_TIME) and player._has_headroom():
		rise = JUMP_SPEED * lerpf(1.0, CHARGED_JUMP, player.skate_charge) + (maxf(_climb(flat, normal), 0.0) * 0.5 if grounded else 0.0)
		player.jump_tick = Player.LONG_AGO
		player.ground_tick = Player.LONG_AGO
		player.skate_charge = 0.0
	player._move(flat, rise)
	if not knocked and _crashes(player, flat):
		_fall_off(player, tick, true)
		return
	if not knocked:
		_deflect(player, flat, delta)
	if rise == 0.0 and grounded and player.velocity.y < 1.0: # Keeps going up when the slope ends.
		player.velocity.y = maxf(_climb(player.velocity, normal), 0.0)


## Whether they are coming down with the board turned enough from the way they are going, which starts a grind on an edge.
static func _is_across(player: Player, flat: Vector3) -> bool:
	return player.velocity.y <= 0.0 and player.skate & STRAIGHTEN == 0 and flat.length() > GRIND_MIN_SPEED \
		and absf(flat.normalized().dot(forward(player.skate_heading + player.skate_spin))) < cos(GRIND_TURN)


## One tick of sliding along the nearest edge, or false if there is none, or it is time to get off.
static func _grind(player: Player, flat: Vector3, was_grinding: bool, delta: float, tick: int) -> bool:
	var way := forward(player.skate_heading) if was_grinding else flat.normalized()
	var fall := maxf(-player.velocity.y, 0.0) * delta
	var edge := edge_under(player, way, fall)
	if edge.is_empty():
		return false
	var along: Vector3 = edge.along
	var climb := _climb(along, edge.normal)
	var speed: float = flat.length() - (GRIND_DRAG + climb * SLOPE_PULL * edge.normal.y * edge.normal.y) * delta
	if speed < GRIND_MIN_SPEED:
		return false
	speed = minf(speed, MAX_SPEED)
	var feet := player.global_position
	var aside: Vector3 = edge.at - feet
	aside = Vector3(aside.x, 0.0, aside.z).slide(along).limit_length(GRIND_SNAP * delta)
	var goal: Vector3 = feet + aside + along * speed * delta
	goal.y = edge.at.y + climb * speed * delta
	var from := feet + Vector3.UP * 0.05
	if not was_grinding and goal.y > feet.y: # Came down just beside the top of a wall: up first, then over.
		if not player._is_clear(from, Vector3.UP * (goal.y - feet.y)):
			return false
		from.y += goal.y - feet.y
	if not player._is_clear(from, goal + Vector3.UP * 0.05 - from):
		return false # Something is in the way.
	if not was_grinding:
		player.skate_spin = PI / 2.0 if forward(player.skate_heading + player.skate_spin).dot(along.cross(Vector3.UP)) < 0.0 else -PI / 2.0
	player.skate_heading = atan2(-along.x, -along.z)
	player.global_position = goal
	player.velocity = along * speed + Vector3.UP * maxf(climb * speed, 0.0)
	player.fall_top = goal.y
	player.skate |= GRIND
	player.skate_charge = 0.0
	player.skate_turn = 0.0
	player.skate_spun = 0.0
	player.wall_jumped = false
	player.air_jumped = false
	player.ground_tick = Player.LONG_AGO
	if tick - player.jump_tick <= player._to_ticks(Player.JUMP_BUFFER) and player._has_headroom():
		player.velocity = along * maxf(minf(speed + TRICK_BOOST, TRICK_SPEED), speed) + Vector3.UP * (JUMP_SPEED + player.velocity.y * 0.5)
		player.jump_tick = Player.LONG_AGO
		player.skate = ON | AIR | STRAIGHTEN
	return true


## The edge nearest to the feet of someone heading `way`, up to `fall` metres further down: {at, along, normal, out, thin}. `out` is the
## side it drops off on. The top of a thin wall counts as one edge along its middle. Empty if there is none.
static func edge_under(player: Player, way: Vector3, fall := 0.0) -> Dictionary:
	var feet := player.global_position
	var side := way.cross(Vector3.UP).normalized()
	var top := {}
	for aside: float in [0.0, 0.2, -0.2, 0.4, -0.4, 0.6, -0.6, 0.8, -0.8, 1.0, -1.0, 1.15, -1.15]:
		var from := feet + side * aside
		var hit := player._ray(from + Vector3.UP * 0.5, from + Vector3.DOWN * (GROUND_REACH + fall))
		if not hit.is_empty() and hit.normal.y > STEEPEST:
			top = hit
			break
	if top.is_empty():
		return {}
	var best := {}
	var nearest := GRIND_REACH
	for turn: float in [0.0, 0.5, -0.5]:
		var out := side.rotated(Vector3.UP, turn)
		var found: Array[Dictionary] = []
		for sign_: float in [1.0, -1.0]:
			var face := _side_of(player, top, out * sign_)
			if not face.is_empty():
				found.append(face)
		for face in found:
			var along: Vector3 = face.normal.cross(Vector3.UP).normalized()
			along *= signf(along.dot(way))
			var far := Vector2(face.position.x - feet.x, face.position.z - feet.z).length()
			if absf(along.dot(way)) < GRIND_ALONG or far > nearest:
				continue
			nearest = far
			var at: Vector3 = face.position
			var thin: bool = found.size() == 2 and found[0].position.distance_to(found[1].position) < 0.45
			if thin:
				at = (found[0].position + found[1].position) / 2.0
			at.y = top.position.y
			best = {at = at, along = along, normal = top.normal, out = Vector3(face.normal.x, 0.0, face.normal.z).normalized(), thin = thin}
	return best


## The side that the floor at `top` has towards `out`, or empty if it goes on, or something stands on it there.
static func _side_of(player: Player, top: Dictionary, out: Vector3) -> Dictionary:
	var over: Vector3 = top.position + Vector3.UP * 0.25
	for far: float in [0.6, GRIND_REACH + 0.45]: # Close by first, because further on there may be something else.
		var beyond := over + out * far
		if not player._ray(over, beyond).is_empty():
			return {}
		if not player._ray(beyond, beyond + Vector3.DOWN * (0.25 + GRIND_DROP)).is_empty():
			continue
		var below := Vector3.DOWN * 0.31
		var hit := player._ray(beyond + below, over + below)
		if not hit.is_empty() and absf(hit.normal.y) < 0.3:
			return hit
	return {}


## Knocks them out. Match sees that, and that they are off the board, and drops it.
static func _fall_off(player: Player, tick: int, crashed := false) -> void:
	player.crashed = crashed
	player.skate = 0
	player.skate_spin = 0.0
	player.skate_charge = 0.0
	player.skate_turn = 0.0
	player.skate_spun = 0.0
	player.out_until = tick + player._to_ticks(player._match.state.rules.knockout_seconds)


## Whether moving like `flat` just now ended against something upright. Other players don't count, because where they are is a guess
## until the server says so.
static func _crashes(player: Player, flat: Vector3) -> bool:
	var into := _wall_hit(player)
	return (flat - player.velocity).dot(into) >= CRASH_SPEED and flat.dot(into) >= CRASH_SPEED


## Turns the board along a wall that they scrape past, or the wheels would stop them there.
static func _deflect(player: Player, flat: Vector3, delta: float) -> void:
	var along := Vector3(player.velocity.x, 0.0, player.velocity.z)
	if flat.dot(_wall_hit(player)) < 0.3 or along.length() < 1.0:
		return
	if along.dot(forward(player.skate_heading)) < 0.0: # Rolling backwards.
		along = -along
	player.skate_heading = wrapf(rotate_toward(player.skate_heading, atan2(-along.x, -along.z), DEFLECT_RATE * delta), -PI, PI)


## The level direction into the upright thing that they just moved against, or zero.
static func _wall_hit(player: Player) -> Vector3:
	for i in player.get_slide_collision_count():
		var hit := player.get_slide_collision(i)
		var normal := hit.get_normal()
		if not hit.get_collider() is Player and absf(normal.y) < 0.5:
			return -Vector3(normal.x, 0.0, normal.z).normalized()
	return Vector3.ZERO


## Quick at first, and then ever slower.
static func _settle(spin: float, delta: float) -> float:
	return move_toward(spin, 0.0, maxf(absf(spin) * SETTLE_RATE, 1.0) * delta)


## Whether someone who comes down facing `facing`, after turning by `spin`, has the board across the way they are going.
static func _lands_badly(flat: Vector3, facing: float, spin: float) -> bool:
	if absf(cos(spin)) >= cos(LANDING_SLACK) or flat.length() < LANDING_SPEED:
		return false
	return absf(flat.normalized().dot(forward(facing))) < cos(LANDING_SLACK)


## Pushing, steering, slowing down and pumping. The wheels only roll the way they point.
static func _roll(player: Player, flat: Vector3, normal: Vector3, steer: float, delta: float, tick: int) -> Vector3:
	var input := player.input
	var speed := flat.dot(forward(player.skate_heading))
	var side := flat - forward(player.skate_heading) * speed
	side = side.move_toward(Vector3.ZERO, SIDE_GRIP * player._grip() * delta)
	player.skate_turn = move_toward(player.skate_turn, steer * lerpf(TURN_SLOW, TURN_FAST, minf(absf(speed) / MAX_SPEED, 1.0)), TURN_EASE * delta)
	player.skate_heading = wrapf(player.skate_heading + player.skate_turn * delta, -PI, PI)
	var ahead := forward(player.skate_heading)
	speed += Vector3(normal.x, 0.0, normal.z).dot(ahead) * normal.y * SLOPE_PULL * delta

	var push_speed := PUSH_SPEED * (player.speed_scale if tick < player.quick_until else 1.0)
	if input.movement.z > Player.STEP_DEADZONE:
		if absf(speed) > SKID_SPEED:
			player.skate |= BRAKE
		speed = move_toward(speed, 0.0, BRAKING * delta)
	elif input.movement.z < -Player.STEP_DEADZONE and speed < push_speed + 0.05 and not input.fire:
		speed = minf(speed + lerpf(PUSH_ACCEL, PUSH_ACCEL_FAST, clampf(speed / push_speed, 0.0, 1.0)) * delta, push_speed)
		if speed < push_speed - 0.2: # Then they just roll along.
			player.skate |= PUSH
	else:
		speed = move_toward(speed, 0.0, DRAG * delta)

	var on_slope := normal.y < SLOPE_FLATNESS
	if input.fire:
		player.skate |= PUMP
		if on_slope:
			speed += signf(speed) * PUMP_ACCEL * delta
	player.skate_charge = clampf(player.skate_charge + (delta / CHARGE_TIME if input.fire and not on_slope else -delta / CHARGE_FADE), 0.0, 1.0)
	return ahead * clampf(speed, -MAX_SPEED, MAX_SPEED) + side


## How fast the ground rises under someone moving over it like this.
static func _climb(flat: Vector3, normal: Vector3) -> float:
	return -(flat.x * normal.x + flat.z * normal.z) / normal.y
