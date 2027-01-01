class_name AttackDef
extends Resource
## One way to hit people, by hand or with an item.

@export var move := &"swing" ## The animation, from ItemPose.MOVES.
## Its sound, from content/sounds, and with "_hit" added for when it lands. The same as `move` if left empty.
@export var sound := &""
@export var damage := 35
## Damage on a headshot, if above 0; otherwise uses `damage`.
@export var head_damage := 0
## How many times that it does to placed props.
@export var prop_damage_scale := 1.0
## If set, it lets go of the item at this speed, in metres per second, and whoever that hits first takes the damage.
@export var throw_speed := 0.0
## How far it hits, in metres between the middles of both players.
@export var reach := 2.4
## The whole arc, centred on where the player faces.
@export var arc_degrees := 120.0
## Seconds into the move when it hits.
@export var hit_delay := 0.18
## Seconds the melee hit stays active after `hit_delay`.
@export var hit_window := 0.14
## Seconds before a different attack or a swap.
@export var duration := 0.6
## Seconds before the same move again, if that is longer than `duration`.
@export var cooldown := 0.0
## How hard it throws whoever it hits, in metres per second. Dead bodies too.
@export var knockback := 7.0
## Turn off for rapid fire, which would otherwise keep whoever it hits hopping in the air: even with no `knockback` a hit lifts them a little.
@export var lifts := true
## Lifts whoever it hits at least this fast, in metres per second. For pellets, whose lift doesn't add up as their push does.
@export var lift := 0.0
## Throws whoever fired this back with the same `knockback`, times the `pellets`, opposite to the shot.
@export var self_knockback := false
## How much of that whoever fired this gets, from 0 to 1.
@export var self_knockback_share := 1.0
## The chance that a hit knocks someone out, from 0 to 1.
@export var knockout_chance := 0.0
## The same for a thrown hat that hits the head.
@export var head_knockout_chance := 0.0
## What a hit may give, from content/statuses, and the chance of that from 0 to 1.
@export var status := &""
@export var status_chance := 1.0
## How people die if it kills them.
@export var death := MatchState.Death.NORMAL

## If above 0, the button has to be held this long first, and letting go attacks. Letting go sooner calls it off.
@export var charge_seconds := 0.0
## Slaps a puck off from just in front of the feet, which does what the Hockey Launcher's do, instead of hitting anyone by itself.
@export var shoots_puck := false

const MAX_HEIGHT_GAP := 1.5
const SWING_THICKNESS := 0.75 ## Half-height of the pitched swing plane when hitting a body with height.


func sound_name() -> StringName:
	return sound if sound != &"" else move


## Whether an attack from `from` (pitched with the attacker's aim) catches a vertical body
## standing on `target` with `radius` and `height`. With both at 0, checks a single point.
func reaches(from: Transform3D, target: Vector3, radius := 0.0, height := 0.0) -> bool:
	var inv := from.affine_inverse()
	var local: Vector3
	if height > 0.0:
		var low := inv * (target + Vector3.UP * minf(radius, height * 0.5))
		var high := inv * (target + Vector3.UP * maxf(height - radius, height * 0.5))
		var span := high.y - low.y
		var t := clampf(-low.y / span, 0.0, 1.0) if absf(span) > 0.001 else 0.5
		local = low.lerp(high, t)
	else:
		local = inv * target
	var height_limit := (SWING_THICKNESS + radius) if height > 0.0 else MAX_HEIGHT_GAP + radius
	if absf(local.y) > height_limit:
		return false
	if local.length() > reach:
		return false
	var flat := Vector2(local.x, local.z)
	if arc_degrees >= 360.0 or flat.length() <= maxf(radius, 0.001):
		return true
	var half_arc := deg_to_rad(arc_degrees / 2.0)
	var extra_arc := asin(clampf(radius / flat.length(), 0.0, 1.0)) if radius > 0.0 else 0.0
	return absf(Vector2(0.0, -1.0).angle_to(flat)) <= half_arc + extra_arc
