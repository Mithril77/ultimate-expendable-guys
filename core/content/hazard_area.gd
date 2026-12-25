class_name HazardArea
extends Area3D
## Drop into any prop scene with a CollisionShape3D child to make it hurt.
## Collision mask must include layer 2 (players).

@export var damage := 25
## Seconds between hits on the same player.
@export var interval := 0.5

var _ready_at: Dictionary[int, float] = {}
var _clock := 0.0


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	_clock += delta
	var game: Match = get_tree().get_first_node_in_group(&"match")
	for body in get_overlapping_bodies():
		if body is Player and _clock >= _ready_at.get(body.player_id, 0.0):
			_ready_at[body.player_id] = _clock + interval
			game.damage(body.player_id, damage)
