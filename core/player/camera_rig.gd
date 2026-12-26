extends Node3D
## Camera for the local player. First or third person is still undecided, so both
## work and toggle_camera (V) swaps them while playing.

const AIM_RANGE := 200.0
const THIRD_PERSON_LENGTH := 4.0
const SHOULDER := 0.7

var first_person := false

var _player: Player
var _eye := Player.EYE_HEIGHT

@onready var _arm: SpringArm3D = $Arm
@onready var _camera: Camera3D = $Arm/Camera


func setup(player: Player) -> void:
	_player = player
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


func aim_point() -> Vector3:
	var from := _camera.global_position
	var to := from - _camera.global_basis.z * AIM_RANGE
	var query := PhysicsRayQueryParameters3D.create(from, to, 0b111, [_player.get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	# Ignore anything between the camera and the character.
	if hit.is_empty() or hit.position.distance_to(from) < _arm.get_hit_length() + 0.5:
		return to
	return hit.position


func _process(delta: float) -> void:
	_camera.current = _player.form != Player.Form.NONE
	_eye = lerpf(_eye, _player.eye_height(), 1.0 - exp(-12.0 * delta))
	global_position = _player.global_position + Vector3.UP * _eye
	rotation = Vector3(_player.input.pitch, _player.input.yaw, 0)


func _apply_mode() -> void:
	_arm.spring_length = 0.0 if first_person else THIRD_PERSON_LENGTH
	_arm.position.x = 0.0 if first_person else SHOULDER
