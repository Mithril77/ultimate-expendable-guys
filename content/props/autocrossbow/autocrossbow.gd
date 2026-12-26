extends Node3D
## Shoots an arrow every second while the round is on. The server decides when.

const INTERVAL := 1.0

var _wait := INTERVAL

@onready var _muzzle: Marker3D = $Muzzle


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game.state.phase != MatchState.Phase.FIGHT:
		_wait = INTERVAL
		return
	_wait -= delta
	if _wait <= 0.0:
		_wait += INTERVAL
		game.shoot_arrow(_muzzle.global_transform, get_meta(&"placed_by", 0))
