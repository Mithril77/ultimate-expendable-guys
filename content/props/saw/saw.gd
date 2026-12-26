extends MeshInstance3D
## Slides the Log Saw's blade up and down its track, worked out from the clock so that it is
## in the same place on every machine. Only the half above the track exists, so it can't really
## turn: it spins by swapping models, each turned a little further.

const NEAR_END := 0.45
const FAR_END := 6.55
const SPEED := 3.5
const SPIN := 5.0 ## Radians per second. Much faster looks like it stands still or turns backwards.
const FRAME_TURN := PI / 60.0
const FRAMES: Array[Mesh] = [
	preload("res://content/props/saw/blade/0.obj"),
	preload("res://content/props/saw/blade/1.obj"),
	preload("res://content/props/saw/blade/2.obj"),
	preload("res://content/props/saw/blade/3.obj"),
	preload("res://content/props/saw/blade/4.obj"),
	preload("res://content/props/saw/blade/5.obj"),
	preload("res://content/props/saw/blade/6.obj"),
	preload("res://content/props/saw/blade/7.obj"),
	preload("res://content/props/saw/blade/8.obj"),
	preload("res://content/props/saw/blade/9.obj"),
]

var _hum: Node


func _physics_process(_delta: float) -> void:
	if _hum == null: # Not in _ready(), or pictures of it would hum too.
		_hum = Sfx.loop(&"saw_loop", self)
	var time := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime
	position.z = NEAR_END + pingpong(time * SPEED, FAR_END - NEAR_END)
	mesh = FRAMES[int(time * SPIN / FRAME_TURN) % FRAMES.size()]
