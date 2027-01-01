extends Node3D
## Camera for the local player. First or third person is still undecided, so both
## work and toggle_camera (V) swaps them while playing. The dead and those who have finished
## watch their own body, always in third person, and can click through whoever is still alive.

const THIRD_PERSON_LENGTH := 4.0
const SHOULDER := 0.7
const SIZE := 0.18 ## How far the camera keeps from walls. Less than a body does, so the head is always a clear place to start.
const SOLID_MASK := 0b101
const LET_OUT_SPEED := 8.0 ## It pulls in at once, but eases back out.
const SCOPE_SPEED := 22.0
const RUSH_FOV := 12.0 ## How much wider the view gets on a fast skateboard or pony,
const RUSH_FROM := 8.0 ## from this speed
const RUSH_TO := 22.0 ## to this one.
const CLICK_DELAY := 0.7 ## So that a last swing doesn't skip past your own body.

var first_person := false
var scope_fov := 0.0 ## Above 0 while holding right click on a scoped weapon.
var zoom_fov := 0.0 ## Above 0 while zoomed in without a scope, which stays in third person.
var watched: Player ## Whoever the camera follows.

var _player: Player
var _eye := Player.EYE_HEIGHT
var _watch_time := 0.0
var _rush := 0.0
var _length := THIRD_PERSON_LENGTH
var _default_fov := 75.0

@onready var _camera: Camera3D = $Camera


func _ready() -> void:
	_default_fov = _camera.fov


func setup(player: Player) -> void:
	_player = player
	watched = player
	top_level = true
	set_process(player.is_local())


func toggle_mode() -> void:
	first_person = not first_person


func is_scoped() -> bool:
	return scope_fov > 0.0 and not _player.is_spectating()


## Mouse sensitivity scale so aiming through a zoomed scope stays smooth.
func aim_scale() -> float:
	return minf(_camera.fov / _default_fov, 1.0) if _default_fov > 0.0 else 1.0


## The spot under the crosshair, at most `reach` metres past the character, pulled
## slightly out of whatever surface is there. Used for placing props.
func reach_point(reach: float) -> Vector3:
	var from := _camera.global_position
	var to := from - _camera.global_basis.z * (_camera.position.z + reach)
	var query := PhysicsRayQueryParameters3D.create(from, to, SOLID_MASK)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return to if hit.is_empty() else hit.position + hit.normal * 0.1


func _process(delta: float) -> void:
	_camera.current = _player.form != Player.Form.NONE
	var watching := _player.is_spectating()
	_watch_time = _watch_time + delta if watching else 0.0
	if not watching or not is_instance_valid(watched):
		watched = _player
	var rushing := clampf(inverse_lerp(RUSH_FROM, RUSH_TO, watched.velocity.length()), 0.0, 1.0) if watched.skate or watched.carrying == Player.MOUNT else 0.0
	_rush = lerpf(_rush, rushing, 1.0 - exp(-3.0 * delta))
	var target_fov := scope_fov if is_scoped() else zoom_fov if zoom_fov > 0.0 and not watching else _default_fov + RUSH_FOV * _rush
	_camera.fov = lerpf(_camera.fov, target_fov, 1.0 - exp(-SCOPE_SPEED * delta))
	_eye = lerpf(_eye, watched.eye_height(), 1.0 - exp(-12.0 * delta))
	global_position = watched.global_position + Vector3.UP * _eye
	if watching:
		global_position.y = maxf(global_position.y, _player.lowest_view())
	rotation = Vector3(_player.input.pitch, _player.input.yaw, 0)
	if (first_person or is_scoped()) and not watching:
		_camera.position = Vector3.ZERO
		return
	var room := room_for_camera(get_world_3d().direct_space_state, global_transform, _player.form == Player.Form.GHOST)
	_length = minf(room.z, lerpf(_length, room.z, 1.0 - exp(-LET_OUT_SPEED * delta)))
	_camera.position = Vector3(room.x, 0, _length)


## How far to the right of the head the crosshair's line runs.
func aside() -> float:
	return _camera.position.x


## True when it is pulled in so far that your own body would block the view.
func is_inside_head() -> bool:
	return (first_person or is_scoped()) and not _player.is_spectating() or _camera.position.length() < 0.6


## Where the camera fits behind a head, relative to it: first out to the shoulder, then back from there.
## Ghosts can be inside a wall, and then nothing holds it.
static func room_for_camera(space: PhysicsDirectSpaceState3D, head: Transform3D, ghost: bool) -> Vector3:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = SphereShape3D.new()
	query.shape.radius = SIZE
	query.collision_mask = SOLID_MASK
	query.transform.origin = head.origin
	if ghost and not space.intersect_shape(query, 1).is_empty():
		return Vector3(SHOULDER, 0, THIRD_PERSON_LENGTH)
	query.motion = head.basis.x * SHOULDER
	var aside := SHOULDER * space.cast_motion(query)[0]
	query.transform.origin += head.basis.x * aside
	query.motion = head.basis.z * THIRD_PERSON_LENGTH
	return Vector3(aside, 0, THIRD_PERSON_LENGTH * space.cast_motion(query)[0])


## Your own body, then everyone still alive, and round again. Does nothing while you play.
func watch_next() -> void:
	if _watch_time < CLICK_DELAY:
		return
	var choices: Array[Player] = [_player]
	choices.append_array(_player.others_alive())
	watched = choices[(choices.find(watched) + 1) % choices.size()]
