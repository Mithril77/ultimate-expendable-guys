class_name Player
extends CharacterBody3D
## A character. Movement is server-authoritative with client prediction: all
## movement code must stay inside _rollback_tick, which netfox may re-run.

## NONE: hidden and frozen. GHOST: flying around to place props. ALIVE: fighting.
enum Form { NONE, GHOST, ALIVE }

const SPEED := 7.0
const GHOST_SPEED := 10.0
const JUMP_SPEED := 8.0
const GRAVITY := 20.0
const EYE_HEIGHT := 1.5
const NEVER := 0x7fffffff

var player_id := 0
var alive := false
## Synced. Goes up by one per respawn, so clients know to snap, not glide.
var spawn_count := 0
## Synced. What the simulation treats this player as, so replayed ticks agree.
var form := Form.NONE

var _match: Match
var _spawn_target := 0
var _spawn_transform := Transform3D.IDENTITY
var _spawn_form := Form.NONE
var _spawn_tick := 0
var _stop_tick := NEVER
var _seen_spawns := 0
var _material := StandardMaterial3D.new()

@onready var input: PlayerInput = $Input
@onready var visual: Node3D = $Visual
@onready var camera_rig: Node3D = $CameraRig
@onready var name_label: Label3D = $NameLabel
@onready var _shape: CollisionShape3D = $Shape
@onready var _interpolator: TickInterpolator = $TickInterpolator


## Call before adding to the tree.
func setup(id: int, game: Match) -> void:
	player_id = id
	_match = game
	name = str(id)
	set_multiplayer_authority(1)
	$Input.set_multiplayer_authority(id)
	# Park off-stage until the first respawn.
	position = Vector3(0, 100, 0)


func _ready() -> void:
	NetworkTime.after_tick_loop.connect(_after_tick_loop)
	camera_rig.setup(self)
	var hue := fmod(player_id * 0.618034, 1.0)
	_material.albedo_color = Color.from_hsv(hue, 0.65, 0.95)
	$Visual/Body.material_override = _material


func is_local() -> bool:
	return player_id == multiplayer.get_unique_id()


func apply_data(data: Dictionary) -> void:
	if alive and not data.alive:
		stop()
	alive = data.alive
	name_label.text = data.name
	_shape.set_deferred(&"disabled", not alive)


## Server only. Takes effect on the next simulated tick.
func respawn(where: Transform3D, as_form: Form) -> void:
	_spawn_transform = where
	_spawn_form = as_form
	_spawn_tick = NetworkTime.tick + 1
	_stop_tick = NEVER
	_spawn_target += 1


## Hides and freezes the player until the next respawn.
func stop() -> void:
	# Never change a tick that may already have been simulated and sent.
	_stop_tick = NetworkTime.tick + 1


## False while a respawn is still waiting to be simulated.
func is_settled() -> bool:
	return spawn_count == _spawn_target


func _rollback_tick(delta: float, tick: int, is_fresh: bool) -> void:
	# Server decisions are keyed by tick: netfox replays old ticks when late input
	# arrives, and each replay has to reach the same answer.
	if multiplayer.is_server() and spawn_count != _spawn_target and tick >= _spawn_tick:
		spawn_count = _spawn_target
		global_position = _spawn_transform.origin
		velocity = Vector3.ZERO
		form = _spawn_form
		return
	if multiplayer.is_server() and tick >= _stop_tick:
		form = Form.NONE
	if form == Form.NONE:
		velocity = Vector3.ZERO
		return
	rotation.y = input.yaw
	if form == Form.GHOST:
		_fly(delta)
		return
	_refresh_floor()
	if is_on_floor():
		velocity.y = JUMP_SPEED if input.jump else 0.0
	else:
		velocity.y -= GRAVITY * delta
	var direction := (Basis(Vector3.UP, input.yaw) * input.movement).limit_length()
	velocity.x = direction.x * SPEED
	velocity.z = direction.z * SPEED
	# move_and_slide() assumes a physics frame; netfox ticks are a different length.
	velocity *= NetworkTime.physics_factor
	move_and_slide()
	velocity /= NetworkTime.physics_factor

	if multiplayer.is_server() and is_fresh and input.fire:
		var origin := global_position + Vector3.UP * EYE_HEIGHT
		_match.try_fire(player_id, origin, origin.direction_to(input.aim_point), tick)


## Ghosts pass through everything but stay around the map.
func _fly(delta: float) -> void:
	var direction := Basis(Vector3.UP, input.yaw) * input.movement
	direction.y = float(input.jump) - float(input.descend)
	velocity = direction.limit_length() * GHOST_SPEED
	var low := Vector3(_match.map.build_min) * Grid.CELL - Vector3(6, 0, 6)
	var high := Vector3(_match.map.build_max) * Grid.CELL + Vector3(6, 4, 6)
	global_position = (global_position + velocity * delta).clamp(low, high)


## After a rollback is_on_floor() is stale, so refresh it without moving.
func _refresh_floor() -> void:
	var kept := velocity
	velocity = Vector3.ZERO
	move_and_slide()
	velocity = kept


func _after_tick_loop() -> void:
	var ghost := form == Form.GHOST
	_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if ghost else BaseMaterial3D.TRANSPARENCY_DISABLED
	_material.albedo_color.a = 0.4 if ghost else 1.0
	visual.visible = form != Form.NONE and not (is_local() and camera_rig.first_person)
	name_label.visible = form != Form.NONE and not is_local()
	if _seen_spawns != spawn_count:
		_seen_spawns = spawn_count
		_interpolator.teleport()
		if is_local():
			# Start each round facing the middle of the map.
			input.yaw = atan2(global_position.x, global_position.z)
			input.pitch = 0.0
