class_name AttackDef
extends Resource
## One way to hit people, by hand or with an item.

@export var move := &"swing" ## The animation, from ItemPose.MOVES.
## Its sound, from content/sounds, and with "_hit" added for when it lands. The same as `move` if left empty.
@export var sound := &""
@export var damage := 35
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
## Seconds before a different attack or a swap.
@export var duration := 0.6
## Seconds before the same move again, if that is longer than `duration`.
@export var cooldown := 0.0
## How hard it throws whoever it hits, in metres per second. Dead bodies too.
@export var knockback := 7.0
## The chance that a hit knocks someone out, from 0 to 1.
@export var knockout_chance := 0.0
## The same for a thrown hat that hits the head.
@export var head_knockout_chance := 0.0
## What a hit may give, from content/statuses, and the chance of that from 0 to 1.
@export var status := &""
@export var status_chance := 1.0
## How people die if it kills them.
@export var death := MatchState.Death.NORMAL

const MAX_HEIGHT_GAP := 1.5


func sound_name() -> StringName:
	return sound if sound != &"" else move


## Whether an attack from `from` catches someone whose feet are at `target`.
func reaches(from: Transform3D, target: Vector3) -> bool:
	var gap := target - from.origin
	if absf(gap.y) > MAX_HEIGHT_GAP:
		return false
	gap.y = 0.0
	return gap.length() <= reach and (-from.basis.z).angle_to(gap) <= deg_to_rad(arc_degrees / 2.0)
