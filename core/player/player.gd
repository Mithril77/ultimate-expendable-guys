class_name Player
extends CharacterBody3D
## A character. Movement is server-authoritative with client prediction: all
## movement code must stay inside _rollback_tick, which netfox may re-run.

const SPEED := 7.0
const JUMP_SPEED := 8.0
const GRAVITY := 20.0
const EYE_HEIGHT := 1.5
const NEVER := 0x7fffffff

var player_id := 0
var alive := false
## Synced. Goes up by one per respawn, so clients know to snap, not glide.
var spawn_count := 0
## Synced. The simulation's own copy of `alive`, so replayed ticks give the same result.
var can_move := false

var _match: Match
var _spawn_target := 0
var _spawn_transform := Transform3D.IDENTITY
var _spawn_tick := 0
var _death_tick := NEVER
var _seen_spawns := 0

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
	var material := StandardMaterial3D.new()
	material.albedo_color = Color.from_hsv(hue, 0.65, 0.95)
	$Visual/Body.material_override = material


func is_local() -> bool:
	return player_id == multiplayer.get_unique_id()


func apply_data(data: Dictionary) -> void:
	if alive and not data.alive:
		# Never change a tick that may already have been simulated and sent.
		_death_tick = NetworkTime.tick + 1
	alive = data.alive
	name_label.text = data.name
	visual.visible = alive
	name_label.visible = alive and not is_local()
	_shape.set_deferred(&"disabled", not alive)


## Server only. Takes effect on the next simulated tick.
func respawn(where: Transform3D) -> void:
	_spawn_transform = where
	_spawn_tick = NetworkTime.tick + 1
	_death_tick = NEVER
	_spawn_target += 1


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
		can_move = true
		return
	if multiplayer.is_server() and tick >= _death_tick:
		can_move = false
	if not can_move:
		velocity = Vector3.ZERO
		return
	rotation.y = input.yaw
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


## After a rollback is_on_floor() is stale, so refresh it without moving.
func _refresh_floor() -> void:
	var kept := velocity
	velocity = Vector3.ZERO
	move_and_slide()
	velocity = kept


func _after_tick_loop() -> void:
	if _seen_spawns != spawn_count:
		_seen_spawns = spawn_count
		_interpolator.teleport()
		if is_local():
			# Start each round facing the middle of the map.
			input.yaw = atan2(global_position.x, global_position.z)
			input.pitch = 0.0
