class_name PlayerInput
extends BaseNetInput
## Reads the local player's controls once per network tick. Owned by that player;
## these values are the only thing a client sends about its character.

const SENSITIVITY := 0.003

var movement := Vector3.ZERO
var yaw := 0.0
var pitch := 0.0
## Held to mantle. Climbs, as a ghost.
var jump := false
## Crouches, or slides at speed. Goes down, as a ghost.
var descend := false
var fire := false
## World point under the crosshair, so shots land there in either camera mode.
var aim_point := Vector3.FORWARD

@onready var player: Player = get_parent()


## Replaces BaseNetInput's version, which errors when a player leaves mid-tick.
func _ready() -> void:
	NetworkTime.before_tick_loop.connect(_before_tick_loop)


func _before_tick_loop() -> void:
	if is_inside_tree() and is_multiplayer_authority():
		_gather()


func _unhandled_input(event: InputEvent) -> void:
	if not is_multiplayer_authority() or Session.options.has("bot"):
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw = wrapf(yaw - event.relative.x * SENSITIVITY, -PI, PI)
		pitch = clampf(pitch - event.relative.y * SENSITIVITY, -1.4, 1.4)
	elif event.is_action_pressed(&"toggle_camera"):
		player.camera_rig.toggle_mode()


func _gather() -> void:
	if Session.options.has("bot"):
		_gather_bot()
		return
	var active := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	var move := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back") if active else Vector2.ZERO
	movement = Vector3(move.x, 0, move.y)
	jump = active and Input.is_action_pressed(&"jump")
	descend = active and Input.is_action_pressed(&"descend")
	fire = active and Input.is_action_pressed(&"fire")
	aim_point = player.camera_rig.aim_point()


## Test bot: wanders, and shoots at the nearest living player.
func _gather_bot() -> void:
	if randf() < 0.05:
		movement = Vector3(randf_range(-1, 1), 0, randf_range(-1, 0.2)).limit_length()
	# Held for a while, so bots mantle, crouch and slide too.
	jump = randf() < (0.85 if jump else 0.03)
	descend = randf() < (0.95 if descend else 0.02)
	fire = false
	var nearest := INF
	for other: Player in player.get_parent().get_children():
		var distance := other.global_position.distance_to(player.global_position)
		if other != player and other.alive and distance < nearest:
			nearest = distance
			aim_point = other.global_position + Vector3.UP
			var to := other.global_position - player.global_position
			yaw = atan2(-to.x, -to.z)
			fire = true
