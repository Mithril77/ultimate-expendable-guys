extends Node3D
## A pair of gloves. On somebody's back it sways a little from the knot in its laces. Purely cosmetic.

const KNOT := Vector3(0, -0.36, -0.11)
const LENGTH := 0.36 ## From the knot to the middle of the gloves.
const PULL := 90.0
const DAMPING := 4.5
const LAG := 0.4 ## How much of a change in speed they don't follow at once.
const DRAG := 0.004 ## Metres that they trail behind, for each metre per second.
const MOST := 0.16 ## Radians to either side, and away from the back.
const MOST_INWARD := 0.03 ## Or they would go into the back.

var _offset := Vector3.ZERO ## In the world, from where they would hang still,
var _speed := Vector3.ZERO ## and how fast that changes.
var _last_spot: Vector3
var _last_velocity := Vector3.ZERO

@onready var _mesh: Node3D = $Mesh


func _ready() -> void:
	set_process(get_parent() is BoneAttachment3D) # Not on a crate.
	_last_spot = global_position


func _process(delta: float) -> void:
	if delta <= 0.0:
		return
	var velocity := (global_position - _last_spot) / delta
	if global_position.distance_to(_last_spot) > 2.0: # Just put on, or moved somewhere else.
		velocity = Vector3.ZERO
		_last_velocity = Vector3.ZERO
	_last_spot = global_position
	_speed -= (velocity - _last_velocity) * LAG
	_last_velocity = velocity
	var left := minf(delta, 0.1)
	while left > 0.0: # Small steps, so that it stays calm at a low frame rate.
		var step := minf(left, 1.0 / 60.0)
		_speed -= ((_offset + velocity * DRAG) * PULL + _speed * DAMPING) * step
		_offset += _speed * step
		left -= step
	var way := global_basis.orthonormalized().inverse() * _offset / LENGTH
	var out := MOST * tanh(way.z / MOST) if way.z > 0.0 else MOST_INWARD * tanh(way.z / MOST_INWARD)
	var turn := Basis(Vector3.RIGHT, out) * Basis(Vector3.BACK, -MOST * tanh(way.x / MOST))
	_mesh.transform = Transform3D(turn, KNOT - turn * KNOT)
