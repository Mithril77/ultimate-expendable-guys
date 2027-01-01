extends Camera3D
## The view of the local player while they sit a match out: themselves, invisible and flying
## freely, or over the shoulder of someone playing. Only on this machine: nothing of it is sent.

const CameraRig := preload("res://core/player/camera_rig.gd")
const SPEED := 12.0
const FAST := 5.0 ## Times as fast with sprint held.

var game: Match
var watched: Player ## Whoever it follows, or null while flying.

var _at := Vector3.ZERO ## Where their own invisible self is.
var _yaw := 0.0
var _pitch := 0.0
var _on := false


func _process(delta: float) -> void:
	if not game.is_sitting_out():
		_on = false
		watched = null
		current = false
		return
	if not _on:
		_on = true
		var spawn := game.map.spawn_transforms()[0]
		_at = spawn.origin + Vector3.UP * 3.0
		_yaw = spawn.basis.get_euler().y
		_pitch = -0.3
	current = true
	if not is_instance_valid(watched) or watched.form == Player.Form.NONE:
		watched = null
	rotation = Vector3(_pitch, _yaw, 0)
	if watched:
		var head := Transform3D(Basis.from_euler(rotation), watched.global_position + Vector3.UP * watched.eye_height())
		var room := CameraRig.room_for_camera(get_world_3d().direct_space_state, head, watched.form == Player.Form.GHOST)
		global_position = head * Vector3(room.x, 0, room.z)
		return
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var move := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back")
		var rise := Input.get_axis(&"descend", &"jump")
		var fast := FAST if Input.is_action_pressed(&"sprint") else 1.0
		_at += (Basis(Vector3.UP, _yaw) * Vector3(move.x, rise, move.y)) * SPEED * fast * delta
	global_position = _at


func _unhandled_input(event: InputEvent) -> void:
	if not _on or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return
	if event is InputEventMouseMotion:
		_yaw = wrapf(_yaw - event.relative.x * PlayerInput.SENSITIVITY, -PI, PI)
		_pitch = clampf(_pitch - event.relative.y * PlayerInput.SENSITIVITY, -PlayerInput.MAX_PITCH, PlayerInput.MAX_PITCH)
	elif event.is_action_pressed(&"fire"):
		watch_next()


## Flying, then everyone with a body still in it, and round again.
func watch_next() -> void:
	var choices: Array = [null]
	for id: int in game.state.players:
		var player := game.get_player(id)
		if player and player.form in [Player.Form.ALIVE, Player.Form.GHOST]:
			choices.append(player)
	watched = choices[(choices.find(watched) + 1) % choices.size()]
