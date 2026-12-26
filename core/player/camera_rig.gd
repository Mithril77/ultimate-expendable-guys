extends Node3D
## Camera for the local player. First or third person is still undecided, so both
## work and toggle_camera (V) swaps them while playing. The dead watch their own body, always
## in third person, and can click through whoever is still alive.

const THIRD_PERSON_LENGTH := 4.0
const SHOULDER := 0.7
const CLICK_DELAY := 0.7 ## So that a last swing doesn't skip past your own body.

var first_person := false
var watched: Player ## Whoever the camera follows.

var _player: Player
var _eye := Player.EYE_HEIGHT
var _dead_time := 0.0

@onready var _arm: SpringArm3D = $Arm
@onready var _camera: Camera3D = $Arm/Camera


func setup(player: Player) -> void:
	_player = player
	watched = player
	top_level = true
	set_process(player.is_local())
	_arm.add_excluded_object(player.get_rid())
	_apply_mode()


func toggle_mode() -> void:
	first_person = not first_person
	_apply_mode()


## The spot under the crosshair, at most `reach` metres past the character, pulled
## slightly out of whatever surface is there. Used for placing props.
func reach_point(reach: float) -> Vector3:
	var from := _camera.global_position
	var to := from - _camera.global_basis.z * (_arm.get_hit_length() + reach)
	var query := PhysicsRayQueryParameters3D.create(from, to, 0b101)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return to if hit.is_empty() else hit.position + hit.normal * 0.1


func _process(delta: float) -> void:
	_camera.current = _player.form != Player.Form.NONE
	var dead := _player.form == Player.Form.DEAD
	if dead != (_dead_time > 0.0):
		_apply_mode()
	_dead_time = _dead_time + delta if dead else 0.0
	if not dead or not is_instance_valid(watched):
		watched = _player
	_eye = lerpf(_eye, watched.eye_height(), 1.0 - exp(-12.0 * delta))
	global_position = watched.global_position + Vector3.UP * _eye
	if dead:
		global_position.y = maxf(global_position.y, _player.lowest_view())
	rotation = Vector3(_player.input.pitch, _player.input.yaw, 0)


## Your own body, then everyone still alive, and round again. Does nothing while you live.
func watch_next() -> void:
	if _dead_time < CLICK_DELAY:
		return
	var choices: Array[Player] = [_player]
	choices.append_array(_player.others_alive())
	watched = choices[(choices.find(watched) + 1) % choices.size()]


func _apply_mode() -> void:
	var close := first_person and _player.form != Player.Form.DEAD
	_arm.spring_length = 0.0 if close else THIRD_PERSON_LENGTH
	_arm.position.x = 0.0 if close else SHOULDER
