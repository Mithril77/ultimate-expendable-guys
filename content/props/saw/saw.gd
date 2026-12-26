extends Node3D
## Slides the Log Saw's blade up and down its track, worked out from the clock so that it is
## in the same place on every machine.

const NEAR_END := 0.45
const FAR_END := 6.55
const SPEED := 3.5
const SPIN := 14.0 ## Radians per second.

var _hum: Node

@onready var _blade: Node3D = $Blade


func _physics_process(delta: float) -> void:
	if _hum == null: # Not in _ready(), or pictures of it would hum too.
		_hum = Sfx.loop(&"saw_loop", self)
	var time := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime
	position.z = NEAR_END + pingpong(time * SPEED, FAR_END - NEAR_END)
	_blade.rotate_x(SPIN * delta)
