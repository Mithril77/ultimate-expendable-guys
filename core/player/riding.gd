class_name Riding
extends RefCounted
## How a player moves while riding a pony, in place of Player._step_body(). Called only from Player._rollback_tick(), so it follows the same
## rule: synced state, input and the tick number decide everything. Which way the pony points is Player.skate_heading.

const TOP_SPEED := 15.0 ## As fast as sprinting on one used to be.
const ACCEL := 7.5 ## From a standstill,
const ACCEL_FAST := 3.5 ## and close to TOP_SPEED. Getting there takes 3 seconds.
const COASTING := 6.0 ## Slowing down when nothing is pressed,
const BRAKING := 15.0 ## and when S is.
const BACK_SPEED := 1.2
const BACK_ACCEL := 3.0
const TURN_SLOW := 2.7 ## Radians per second, standing still
const TURN_FAST := 0.95 ## and at TOP_SPEED: a circle 16 m wide to either side.
const TURN_AIR := 0.4 ## Share of that in the air.
const TURN_EASE := 9.0 ## How quickly it goes into a turn and out of it, in radians per second, per second.
const SIDE_GRIP := 38.0 ## How quickly its hooves stop it from drifting sideways.
const JUMP_SPEED := 17.2 ## 3.8 m high.
const AIR_ACCEL := 8.0 ## For a jump from a standstill to get somewhere,
const AIR_SPEED := 5.0 ## up to this.
const REAR_FROM := 2.0 ## Slower than this it just stops.
const REAR_UP := 4.5 ## Share of standing up that it does per second,
const REAR_DOWN := 2.2 ## and coming down.


static func step(player: Player, delta: float, tick: int, knocked: bool) -> void:
	player.stance = Player.Stance.STAND if player.stance == Player.Stance.STAND or player._has_headroom() else Player.Stance.CROUCH
	player._fit_shape()
	player._refresh_floor()
	var grounded := player.is_on_floor() and not knocked and player.velocity.y < Player.SPRINGING
	if grounded and player._falls_unconscious(tick):
		player._step_limp(delta, tick, false)
		return
	if grounded or player.velocity.y >= 0.0:
		player.fall_top = player.global_position.y
	if grounded:
		player.ground_tick = tick
		player.wall_jumped = false
		player.air_jumped = false
	elif knocked or player.velocity.y > JUMP_SPEED: # Thrown or bounced off the ground.
		player.ground_tick = Player.LONG_AGO

	var flat := Vector3(player.velocity.x, 0.0, player.velocity.z)
	var rise := 0.0
	var wish := -player.input.movement.z
	var grip := player._grip() if grounded else 1.0
	var speed := flat.dot(Skating.forward(player.skate_heading))
	var side := flat - Skating.forward(player.skate_heading) * speed
	var steer := clampf(-player.input.movement.x * sqrt(2.0), -1.0, 1.0) # Two keys at once count for less each.
	var turn := steer * turn_rate(speed) * (1.0 if grounded else TURN_AIR)
	player.skate_turn = move_toward(player.skate_turn, turn, TURN_EASE * delta)
	player.skate_heading = wrapf(player.skate_heading + player.skate_turn * delta, -PI, PI)
	var ahead := Skating.forward(player.skate_heading)
	if grounded:
		var top := TOP_SPEED * (player.speed_scale if tick < player.quick_until else 1.0)
		player.rear = rear_after(player.rear, speed, wish, delta)
		flat = ahead * speed_after(speed, wish, player.rear, top, delta * grip) + side.move_toward(Vector3.ZERO, SIDE_GRIP * grip * delta)
	else:
		rise = player.velocity.y if knocked else player.velocity.y - Player.GRAVITY * delta
		player.rear = rear_after(player.rear, 0.0, wish, delta)
		flat = flat.rotated(Vector3.UP, player.skate_turn * delta)
		if not knocked and absf(wish) > Player.STEP_DEADZONE and (speed < AIR_SPEED if wish > 0.0 else speed > 0.0):
			flat += ahead * signf(wish) * AIR_ACCEL * delta
	if player._is_tangled():
		flat = flat.move_toward(flat.limit_length(Player.TANGLE_SPEED), Player.TANGLE_BRAKE * delta)

	var jump_wanted := tick - player.jump_tick <= player._to_ticks(Player.JUMP_BUFFER)
	if jump_wanted and tick - player.ground_tick <= player._to_ticks(Player.COYOTE_TIME) and player._has_headroom():
		rise = JUMP_SPEED
		player.jump_tick = Player.LONG_AGO
		player.ground_tick = Player.LONG_AGO
	player._move(flat, rise)
	if not knocked and speed > 0.0: # Turns along walls that it scrapes past, or they would stop it.
		Skating._deflect(player, flat, delta)


## The faster it goes, the wider it turns. In radians per second.
static func turn_rate(speed: float) -> float:
	return lerpf(TURN_SLOW, TURN_FAST, clampf(absf(speed) / TOP_SPEED, 0.0, 1.0))


## Its speed a moment later. `wish` is 1 for W and -1 for S. It only backs up once it has all its hooves on the ground.
static func speed_after(speed: float, wish: float, rear: float, top: float, delta: float) -> float:
	if wish > Player.STEP_DEADZONE:
		if speed < 0.0:
			return minf(speed + BRAKING * delta, 0.0)
		if speed <= top:
			return minf(speed + lerpf(ACCEL, ACCEL_FAST, speed / top) * delta, top)
	elif wish < -Player.STEP_DEADZONE:
		if speed > 0.0:
			return maxf(speed - BRAKING * delta, 0.0)
		return move_toward(speed, -BACK_SPEED if rear == 0.0 else 0.0, BACK_ACCEL * delta)
	return move_toward(speed, 0.0, COASTING * delta)


## How far it stands up a moment later, from 0 to 1: while it brakes from more than a walk, and then it comes down again.
static func rear_after(rear: float, speed: float, wish: float, delta: float) -> float:
	var braking := wish < -Player.STEP_DEADZONE and (speed > REAR_FROM or rear > 0.0 and speed > 0.0)
	return move_toward(rear, 1.0 if braking else 0.0, (REAR_UP if braking else REAR_DOWN) * delta)
