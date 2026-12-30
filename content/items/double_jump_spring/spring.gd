extends Node3D

# Only the server's equipped model supplies the existing rollback air-jump event.
# A short grant also expires on its own if a player disappears.
const GRANT_TICKS := 60
var _player: Player
var _game: Match
var _sent_at := -1


func _ready() -> void:
	set_physics_process(false)
	var grip := get_parent() as BoneAttachment3D
	if not grip or grip.bone_name != &"hand_r" or not multiplayer.is_server():
		return
	var node := grip.get_parent()
	while node and not node is Player:
		node = node.get_parent()
	if not node:
		return
	_player = node as Player
	_game = _player.get_parent().get_parent() as Match
	if _game:
		set_physics_process(true)
		_refresh()


func _held() -> bool:
	if not _game.state.players.has(_player.player_id):
		return false
	var item := _game.state.held_item(_player.player_id)
	return item != null and item.id == &"double_jump_spring"


func _physics_process(_delta: float) -> void:
	_refresh()


func _refresh() -> void:
	if not _held() or not _game.state.can_act(_player.player_id):
		return
	# Leave a longer potion buff alone. Never reset the jump already spent in midair.
	if _player.air_jump_until <= NetworkTime.tick + 5 and (_sent_at < 0 or NetworkTime.tick > _sent_at + 1):
		_player.add_event({air_jump = GRANT_TICKS})
		_sent_at = NetworkTime.tick


func _exit_tree() -> void:
	if not is_instance_valid(_game) or not is_instance_valid(_player) or _held():
		return
	# Removing the spring must not cancel a Mystery Potion.
	var data: Dictionary = _game.state.players.get(_player.player_id, {})
	var potion: Dictionary = data.get("statuses", {}).get(&"double_jump", {})
	var seconds := float(potion.get("left", 0.0))
	_player.add_event({air_jump = roundi(seconds / NetworkTime.ticktime)})
