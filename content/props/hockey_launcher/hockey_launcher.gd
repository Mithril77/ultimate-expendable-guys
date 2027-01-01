extends "res://content/props/autocrossbow/autocrossbow.gd"
## Like the Autocrossbow, but every five seconds a stick slaps a puck off. It beeps and winds up while its laser is on.
## The stick and the puck lying there are only for show, timed so that it hits just as the real one comes, see Match.shoot_arrow().

const REST := 0.35 ## Turns of the stick round its tower, in radians. At 0 it touches the puck, and above that it is behind it.
const WOUND_UP := 1.75
const FOLLOW_THROUGH := -0.7
const WIND_UP_TIME := 0.5
const SLAP_TIME := 0.12 ## From all the way back to the puck.
const SPARE_AT := Vector3(-0.58, 0.77, 0.12) ## The top of the spare pucks.

var _swing: Tween

@onready var _stick: Node3D = $Stick
@onready var _puck: Node3D = $Puck
@onready var _puck_at := _puck.position


func _ready() -> void:
	_interval = 5.0
	_laser_time = 0.8
	_range = Arrow.PUCK_SPEED * Arrow.LIFETIME
	_shot = Arrow.PUCK
	_wait = _interval


func set_off() -> void:
	super()
	Sfx.play(&"puck_beep", _muzzle.global_position)
	if _swing:
		_swing.kill()
	_puck.position = _puck_at
	_puck.show()
	_swing = create_tween()
	_swing.tween_property(_stick, ^"rotation:y", WOUND_UP, WIND_UP_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_swing.tween_interval(_laser_time - WIND_UP_TIME - SLAP_TIME)
	_swing.tween_property(_stick, ^"rotation:y", 0.0, SLAP_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_swing.tween_callback(_puck.hide)
	_swing.tween_property(_stick, ^"rotation:y", FOLLOW_THROUGH, 0.1).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_swing.tween_property(_stick, ^"rotation:y", REST, 0.7).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT).set_delay(0.15)
	_swing.tween_callback(_puck.show)
	_swing.tween_property(_puck, ^"position", _puck_at, 0.4).from(SPARE_AT).set_trans(Tween.TRANS_SINE)
