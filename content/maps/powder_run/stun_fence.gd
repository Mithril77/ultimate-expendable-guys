extends Area3D
## Knocks out whoever runs or rides into the fence that this is wrapped round, and throws them back a little. Along X, facing Z.

const LEAST_SPEED := 3.0 ## Metres per second, straight at it. Whoever leans on it or gets up beside it is fine.
const REST := 1.0 ## Seconds after getting up before it can do that to them again.
const PUSH := 7.0

var _ready_at: Dictionary[int, float] = {}
var _clock := 0.0


func _init() -> void:
	collision_layer = 0
	collision_mask = 2 # Players.


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	_clock += delta
	if not has_overlapping_bodies():
		return
	var game := get_tree().get_first_node_in_group(&"match") as Match
	for body in get_overlapping_bodies():
		var player := body as Player
		if player == null or player.is_knocked_out() or not game.state.can_act(player.player_id) or _clock < _ready_at.get(player.player_id, 0.0):
			continue
		var out := global_basis.z.normalized()
		out *= 1.0 if (player.global_position - global_position).dot(out) > 0.0 else -1.0
		if player.velocity.dot(out) > -LEAST_SPEED:
			continue
		var seconds: float = game.state.rules.knockout_seconds
		_ready_at[player.player_id] = _clock + seconds + REST
		if player.skate:
			game.damage(player.player_id, Skating.CRASH_DAMAGE)
		player.knock_back(out * (PUSH - player.velocity.dot(out)), seconds)
		game.hear(&"knockout", player.global_position + Vector3.UP)
