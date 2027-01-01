extends "res://content/props/autocrossbow/autocrossbow.gd"
## Like the Autocrossbow, but shoots a puck every five seconds, and beeps while its laser is on.


func _ready() -> void:
	_interval = 5.0
	_laser_time = 0.8
	_range = Arrow.PUCK_SPEED * Arrow.LIFETIME
	_shot = Arrow.PUCK
	_wait = _interval


func set_off() -> void:
	super()
	Sfx.play(&"puck_beep", _muzzle.global_position)
