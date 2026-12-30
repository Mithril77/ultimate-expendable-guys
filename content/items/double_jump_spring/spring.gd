extends Node3D

# Only the server's equipped model supplies the existing rollback air-jump event.
# A short grant also expires on its own if a player disappears.
const GRANT_TICKS := 60
var _player: Player
var _game: Match
var _cushion: LandingCushion
var _sent_at := -1


func _ready() -> void:
	set_physics_process(false)
	var grip := get_parent() as BoneAttachment3D
	if not grip or grip.bone_name != &"hand_r":
		return
	# The hand bone's +Y runs from wrist to knuckles. Keep the grip's palm offset.
	transform = Transform3D(Basis.IDENTITY, Vector3(position.x * 0.6, 0.0, 0.0))
	if not multiplayer.is_server():
		return
	var node := grip.get_parent()
	while node and not node is Player:
		node = node.get_parent()
	if not node:
		return
	_player = node as Player
	_game = _player.get_parent().get_parent() as Match
	if _game and _held():
		_cushion = LandingCushion.new()
		_player.add_child(_cushion)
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
	if is_instance_valid(_cushion):
		_cushion.end_tick = NetworkTime.tick + 1
	if not is_instance_valid(_game) or not is_instance_valid(_player) or _held():
		return
	# Removing the spring must not cancel a Mystery Potion.
	var data: Dictionary = _game.state.players.get(_player.player_id, {})
	var potion: Dictionary = data.get("statuses", {}).get(&"double_jump", {})
	var seconds := float(potion.get("left", 0.0))
	_player.add_event({air_jump = roundi(seconds / NetworkTime.ticktime)})


# Keep each equipped interval on the server until late inputs can no longer
# replay it. Swapping the spring out must not erase an unfinished fall.
class LandingCushion extends Node:
	var start_tick := NetworkTime.tick + 1
	var end_tick := -1
	var player: Player
	var saved_top := 0.0
	var protecting := false

	func _ready() -> void:
		player = get_parent() as Player
		NetworkRollback.after_prepare_tick.connect(_prepare)
		NetworkRollback.after_process_tick.connect(_finish)

	func _prepare(tick: int) -> void:
		if end_tick >= 0 and NetworkRollback.history_start >= end_tick:
			queue_free()
			return
		if tick < start_tick or (end_tick >= 0 and tick >= end_tick):
			return
		if player.form != Player.Form.ALIVE or player.fall_top <= player.global_position.y:
			return
		# Mask only the fall distance during the landing check, never out_until.
		saved_top = player.fall_top
		protecting = true
		player.fall_top = -INF

	func _finish(_tick: int) -> void:
		if not protecting:
			return
		protecting = false
		# A landing, wall slide or bounce already set a new fall origin.
		if player.fall_top == -INF:
			player.fall_top = saved_top
