class_name PlayerInput
extends BaseNetInput
## Reads the local player's controls once per network tick. Owned by that player;
## these values are the only thing a client sends about its character.

const MAX_PITCH := 1.55 ## How far up and down players can look, in radians.
const SENSITIVITY := 0.003

var movement := Vector3.ZERO
var yaw := 0.0
var pitch := 0.0
## Held to mantle. Climbs, as a ghost.
var jump := false
## Crouches, or slides at speed. Goes down, as a ghost.
var descend := false
var sprint := false
var fire := false

var _board_yaw := 0.0
var _on_board := false

@onready var player: Player = get_parent()


## Replaces BaseNetInput's version, which errors when a player leaves mid-tick.
func _ready() -> void:
	NetworkTime.before_tick_loop.connect(_before_tick_loop)


func _before_tick_loop() -> void:
	if is_inside_tree() and is_multiplayer_authority():
		_gather()


## On a skateboard or a pony the view turns along with it, in spins too, and the mouse looks around from there.
func _process(delta: float) -> void:
	if not is_multiplayer_authority():
		return
	if not _on_board:
		_board_yaw = player.skate_heading + player.skate_spin
	_on_board = player.skate != 0 or player.carrying == Player.MOUNT
	if _on_board:
		var turn := wrapf(player.skate_heading + player.skate_spin - _board_yaw, -PI, PI) * (1.0 - exp(-10.0 * delta))
		_board_yaw += turn
		yaw = wrapf(yaw + turn, -PI, PI)


func _unhandled_input(event: InputEvent) -> void:
	if not is_multiplayer_authority():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var sens: float = SENSITIVITY * player.camera_rig.aim_scale()
		yaw = wrapf(yaw - event.relative.x * sens, -PI, PI)
		pitch = clampf(pitch - event.relative.y * sens, -MAX_PITCH, MAX_PITCH)
	elif event.is_action_pressed(&"toggle_camera"):
		player.camera_rig.toggle_mode()
	elif event.is_action_pressed(&"fire") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.camera_rig.watch_next()


func _gather() -> void:
	var active := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	var move := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back") if active else Vector2.ZERO
	movement = Vector3(move.x, 0, move.y)
	jump = active and Input.is_action_pressed(&"jump")
	descend = active and Input.is_action_pressed(&"descend")
	sprint = active and Input.is_action_pressed(&"sprint")
	fire = active and Input.is_action_pressed(&"fire")
