extends FlyingPlatform
## The sandstorm's push on one side of it. To players it is a platform that they ride while they are in there, because those
## are part of Player._rollback_tick(): so the push is smooth, and the same on every machine and in replays.

const WIND := 3.0 ## Metres per second.
const SIDES := 8 ## How many of these there are round the storm.

var storm: Node3D
var side := 0


func _init() -> void: # Nothing to see or stand on.
	for part: Node3D in [StaticBody3D.new(), MeshInstance3D.new()]:
		part.name = "Body" if part is StaticBody3D else "Mesh"
		add_child(part)


func _ready() -> void:
	add_to_group(GROUP)


func _process(_delta: float) -> void:
	pass


func step(_tick: int) -> Vector3:
	return Vector3.LEFT.rotated(Vector3.DOWN, side * TAU / SIDES) * WIND * NetworkTime.ticktime


func carries(feet: Vector3, tick: int) -> bool:
	if not storm.is_in(feet, tick):
		return false
	var circle: Vector3 = storm.circle(tick)
	var way := Vector2(feet.x - circle.x, feet.z - circle.y).angle()
	return posmod(roundi(way / TAU * SIDES), SIDES) == side and not storm.is_ledge(feet)


func is_near(_feet: Vector3) -> bool:
	return false
