extends Node
## Called by the player on every simulated tick, including multiplayer replays.
## No timers or cached velocities. The player already synchronizes velocity.

const PULL := 32.0
const BANK_SHARE := 0.24
const TURN := 1.95
const AIR_TURN := 1.4
const DRAG := 0.55
const MAX_SPEED := 27.0


func applies(player: Player, grounded: bool) -> bool:
	if grounded:
		var floor_body := player.ground_below(Player.SOLID_MASK)
		return floor_body != null and floor_body.is_in_group(&"frostfall_ice")
	# Keep momentum over the five gaps. Normal jumping still works on the decks.
	var pos := player.global_position
	return pos.z < 92.0 and pos.z > -108.0 and absf(pos.x) < 16.0 \
		and Vector2(player.velocity.x, player.velocity.z).length() >= Player.SPEED


## Turn the heading without spending forward speed. The longitudinal incline
## supplies most of the pull so an idle rider isn't swept sideways off a bank.
func advance(flat: Vector3, wish: Vector3, normal: Vector3, delta: float) -> Vector3:
	var incoming := flat.length()
	var on_ramp := normal != Vector3.ZERO
	if on_ramp:
		var slope := Vector3(normal.x * BANK_SHARE, 0, normal.z) * normal.y
		flat += slope * PULL * delta
	var speed := flat.length()
	if speed < 0.0001:
		return Vector3.ZERO
	var heading := flat / speed
	if not wish.is_zero_approx():
		var turn := (TURN if on_ramp else AIR_TURN) * delta * wish.length()
		heading = heading.rotated(Vector3.UP, clampf(heading.signed_angle_to(wish, Vector3.UP), -turn, turn))
	if on_ramp:
		speed = clampf(speed - DRAG * delta, 0.0, maxf(MAX_SPEED, incoming - DRAG * delta))
	return heading * speed
