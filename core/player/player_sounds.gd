class_name PlayerSounds
extends Node3D
## Footsteps, jumps, landings, slides and so on, worked out from the player's synced movement.

const STRIDE := 2.3 ## Metres per footstep.
const CROUCH_STRIDE := 1.4
const CROUCH_VOLUME := -9.0
const JUMP_RISE := 8.0 ## Knockback never lifts anyone this fast.
const LAND_AIR_TIME := 0.15
const HARD_LANDING := 14.0 ## Metres per second for a landing at full volume.

var _player: Player
var _slide: AudioStreamPlayer3D
var _fly: AudioStreamPlayer3D
var _jetpack: AudioStreamPlayer3D
var _roll: AudioStreamPlayer3D
var _grind: AudioStreamPlayer3D
var _skid: AudioStreamPlayer3D
var _skate := 0
var _stance := Player.Stance.STAND
var _was_on_floor := true
var _air_time := 0.0
var _fall_speed := 0.0
var _walked := 0.0
var _last_rise := 0.0
var _carrier := 0


func _ready() -> void:
	_player = get_parent()
	_slide = Sfx.loop(&"slide_loop", self)
	_slide.stream_paused = true
	_jetpack = Sfx.loop(&"jetpack_loop", self)
	_jetpack.stream_paused = true
	_roll = Sfx.loop(&"skate_loop", self)
	_roll.stream_paused = true
	_grind = Sfx.loop(&"skate_grind_loop", self)
	_grind.stream_paused = true
	_skid = Sfx.loop(&"skate_skid_loop", self)
	_skid.stream_paused = true
	if _player.is_local():
		_fly = Sfx.loop(&"ghost_fly_loop", self)
		_fly.stream_paused = true


func _physics_process(delta: float) -> void:
	var speed := Vector2(_player.velocity.x, _player.velocity.z).length()
	if _fly:
		_fly.stream_paused = _player.form != Player.Form.GHOST
		_fly.volume_db = lerpf(_fly.volume_db, lerpf(-24.0, 0.0, minf(_player.velocity.length() / Player.GHOST_SPEED, 1.0)), 0.15)
	_listen_for_carrying()
	var walking := _player.form == Player.Form.ALIVE and _player.alive and not _player.is_knocked_out()
	_jetpack.stream_paused = not (walking and _player.jetpacking)
	var sliding := walking and _player.stance == Player.Stance.SLIDE
	_slide.stream_paused = not sliding and not (walking and _player.wall_slide != Vector3.ZERO)
	if not _slide.stream_paused:
		_slide.volume_db = lerpf(-14.0, 0.0, clampf(speed / Player.SLIDE_START_SPEED, 0.0, 1.0))
	_listen_for_skating(walking, speed)
	if not walking:
		_was_on_floor = true
		_air_time = 0.0
		_stance = Player.Stance.STAND
		return
	if _player.stance == Player.Stance.MANTLE:
		if _stance != Player.Stance.MANTLE:
			Sfx.play(&"mantle", global_position + Vector3.UP)
		_air_time = 0.0
		_last_rise = 0.0
		_was_on_floor = true
		_stance = _player.stance
		return
	_stance = _player.stance
	if _player.velocity.y > (Player.SPRINGING if _player.skate else Player.SPRINGING - 3.0) and _last_rise < Player.JUMP_SPEED:
		Sfx.play(&"bounce", global_position)
	var jumped := not _player.skate and _player.velocity.y > JUMP_RISE and _player.velocity.y <= Player.JUMP_SPEED and _player.velocity.y > _last_rise + 1.0
	_last_rise = _player.velocity.y
	var ground := _player.ground_below(Player.SOLID_MASK)
	var on_floor := ground != null
	if not on_floor:
		if jumped:
			Sfx.play(&"jump", global_position)
		_air_time += delta
		_fall_speed = maxf(-_player.velocity.y, 0.0)
	else:
		var surface := _player.surface_sound(ground)
		if _air_time > LAND_AIR_TIME:
			Sfx.play("land_" + surface, global_position, linear_to_db(clampf(_fall_speed / HARD_LANDING, 0.3, 1.0)))
			_walked = 0.0
		_air_time = 0.0
		if not sliding and not _player.skate:
			var crouched := _stance == Player.Stance.CROUCH
			_walked += _player.stride().length() * delta
			if _walked > (CROUCH_STRIDE if crouched else STRIDE):
				_walked = 0.0
				Sfx.play("step_" + surface, global_position, CROUCH_VOLUME if crouched else 0.0)
	_was_on_floor = on_floor


## Wheels on the ground, and the tail knocking against it for a jump.
func _listen_for_skating(walking: bool, speed: float) -> void:
	var skate := _player.skate if walking else 0
	var held := _player.held()
	if skate and held and held.glides:
		_slide.stream_paused = skate & (Skating.AIR | Skating.GRIND) != 0 or speed < 0.4
		_slide.volume_db = lerpf(-20.0, -4.0, clampf(speed / Skating.PUSH_SPEED, 0.0, 1.0))
	_roll.stream_paused = skate == 0 or held and held.glides or skate & (Skating.AIR | Skating.GRIND) or speed < 0.4
	_grind.stream_paused = skate & Skating.GRIND == 0
	_skid.stream_paused = skate & Skating.BRAKE == 0
	if not _skid.stream_paused:
		_skid.volume_db = lerpf(-14.0, 0.0, clampf(speed / Skating.PUSH_SPEED, 0.0, 1.0))
	if not _roll.stream_paused:
		var share := clampf(speed / Skating.PUSH_SPEED, 0.0, 1.5)
		_roll.volume_db = lerpf(-16.0, 0.0, minf(share, 1.0))
		_roll.pitch_scale = 0.75 + 0.3 * share
	if skate & Skating.GRIND and not _skate & Skating.GRIND:
		Sfx.play(&"hit_metal", global_position, -6.0)
	if skate and (_skate == 0 or skate & Skating.AIR and not _skate & Skating.AIR and _player.velocity.y > JUMP_RISE):
		Sfx.play(&"skate_pop", global_position)
	if skate and _skate & Skating.AIR and not skate & (Skating.AIR | Skating.GRIND) and _air_time > LAND_AIR_TIME:
		Sfx.play(&"skate_land", global_position, linear_to_db(clampf(_fall_speed / HARD_LANDING, 0.3, 1.0)))
	_skate = skate


## Being picked up, and being tossed or dropped again.
func _listen_for_carrying() -> void:
	if _player.carried_by == _carrier:
		return
	if _carrier == 0:
		Sfx.play(&"lift", global_position + Vector3.UP)
	elif _player.form in [Player.Form.ALIVE, Player.Form.DEAD] and _player.velocity.length() > Player.TOSS_SPEED * 0.35:
		Sfx.play(&"toss", global_position + Vector3.UP)
	_carrier = _player.carried_by
