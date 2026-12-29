class_name HazardArea
extends Area3D
## Drop into any prop scene with a CollisionShape3D child to make it hurt.
## Collision mask must include layer 2 (players).

@export var damage := 25
## If set, also gives them this, from content/statuses. It starts over with every hit.
@export var status := &""
## Seconds between hits on the same player.
@export var interval := 0.5
## If set, only hurts players who come down on it at least this fast, in metres per second.
@export var min_fall_speed := 0.0
## How players die if it kills them.
@export var death := MatchState.Death.NORMAL

## Upright spikes: blood sprays, and the dead who come down on them stay stuck on them.
@export var impales := false

## What everyone hears when it hurts someone, from content/sounds.
@export var sound := &"spike"

## Landing stops a player at once, so a fall still counts for this many seconds.
const FALL_MEMORY := 0.1
const IMPALERS := 0b1000000
const IMPALE_DEPTH := 0.35 ## How far below the top of its zone the middle of a body gets stuck.

var _ready_at: Dictionary[int, float] = {}
var _fell_at: Dictionary[int, float] = {}
var _clock := 0.0


func _ready() -> void:
	collision_mask |= Pig.LAYER # Whatever hurts players hurts pigs.
	if impales:
		collision_layer = IMPALERS


## The spikes that a part of a body here is stuck on, or null.
static func spikes_at(space: PhysicsDirectSpaceState3D, at: Vector3) -> HazardArea:
	var query := PhysicsPointQueryParameters3D.new()
	query.position = at + Vector3.UP * IMPALE_DEPTH
	query.collision_mask = IMPALERS
	query.collide_with_areas = true
	query.collide_with_bodies = false
	var hits := space.intersect_point(query, 1)
	return null if hits.is_empty() else hits[0].collider as HazardArea


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	_clock += delta
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if min_fall_speed > 0.0:
		for id: int in game.state.players:
			var player := game.get_player(id)
			if player and (player.is_limp() or not player.is_on_floor()) and player.velocity.y <= -min_fall_speed:
				_fell_at[id] = _clock
	for body in get_overlapping_bodies():
		if body is Pig:
			var key := -str(body.name).to_int() # Players have the positive ones.
			if body.fall_speed >= min_fall_speed and _clock >= _ready_at.get(key, 0.0):
				_ready_at[key] = _clock + interval
				if game.hurt_pig(body.pig, body, body.position, damage, false, death):
					game.hear(sound, body.global_position)
					if impales:
						game.splash(body.global_position)
					_give_status(body, game)
			continue
		if min_fall_speed > 0.0 and body is Player and _clock - _fell_at.get(body.player_id, -INF) > FALL_MEMORY:
			continue
		if body is Player and _clock >= _ready_at.get(body.player_id, 0.0):
			_ready_at[body.player_id] = _clock + interval
			var hit_rider := game.damage(body.player_id, damage, Vector3.ZERO, _placed_by(), death)
			var hit_mount := false
			if game.state.is_riding(body.player_id):
				var mount: Dictionary = game.state.players[body.player_id].pig
				hit_mount = game.hurt_pig(mount, null, body.global_position + Vector3.UP * 0.55, damage, false, death)
				if hit_mount and status != &"":
					game.state.give_status(mount, status)
			if hit_rider or hit_mount:
				game.hear(sound, body.global_position)
				if impales:
					game.splash(body.global_position + Vector3.UP * 0.4)
				if hit_rider:
					_give_status(body, game)


func _give_status(body: Node3D, game: Match) -> void:
	if status != &"":
		game.give_status(body, status, _placed_by())


func _placed_by() -> int:
	return owner.get_meta(&"placed_by", 0) if owner else 0
