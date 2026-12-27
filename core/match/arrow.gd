class_name Arrow
extends Node3D
## An arrow in flight, dead straight. Every machine flies its own, but only the server's hurts anything.
## Its origin is its tip, and it flies towards -Z.

const MODEL := preload("res://content/props/autocrossbow/arrow.tscn")
const SPEED := 25.0
const LIFETIME := 4.0
const STUCK_TIME := 1.0 ## How long it stays in whatever solid it hit.

var by := 0
var by_hand := false
var _game: Match
var _left := LIFETIME
var _is_stuck := false


static func create(game: Match, from: Transform3D, shot_by: int, shot_by_hand: bool) -> Arrow:
	var arrow := Arrow.new()
	arrow.add_child(MODEL.instantiate())
	arrow.transform = from
	arrow.by = shot_by
	arrow.by_hand = shot_by_hand
	arrow._game = game
	return arrow


func _ready() -> void:
	if not by_hand: # Whoever shot it makes the sound, without waiting for the server.
		Sfx.play(&"arrow", position)


func _physics_process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0 or _game.state.phase != MatchState.Phase.FIGHT:
		queue_free()
	if _is_stuck or is_queued_for_deletion():
		return
	var from := position
	var to := from - basis.z * SPEED * delta
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Player.SOLID_MASK))
	if not hit.is_empty():
		to = hit.position
	position = to
	if multiplayer.is_server() and _game.hit_with_arrow(self, from, to):
		return
	if not hit.is_empty() and hit.collider.get_parent().is_in_group(&"swallows"):
		if multiplayer.is_server():
			hit.collider.get_parent().take_arrow(by)
		queue_free()
	elif not hit.is_empty():
		_is_stuck = true
		_left = STUCK_TIME
		Sfx.play(&"arrow_land", position)
		if multiplayer.is_server():
			_game.hit_prop_with_arrow(hit.collider)
