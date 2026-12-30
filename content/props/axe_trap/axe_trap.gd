extends Node3D
## The network clock keeps the blade in the same part of its cycle for every player.

const CYCLE := 4.0
const DROP := 2.2
const IMPACT := 2.55
const LIFT := 2.75
const DOWN_ANGLE := -61.0 * PI / 180.0 ## The enlarged edge stops just above the floor.

var _last_phase := -1.0

@onready var _axe: Node3D = $Axe
@onready var _edge: HazardArea = $Axe/Edge


func _ready() -> void:
	_edge.set_physics_process(false)


func _physics_process(_delta: float) -> void:
	var time := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime
	var phase := fposmod(time, CYCLE)
	if phase < DROP:
		_axe.rotation.x = 0.0
	elif phase < IMPACT:
		var fall := (phase - DROP) / (IMPACT - DROP)
		_axe.rotation.x = DOWN_ANGLE * fall * fall
	elif phase < LIFT:
		_axe.rotation.x = DOWN_ANGLE
	else:
		_axe.rotation.x = lerpf(DOWN_ANGLE, 0.0, smoothstep(LIFT, CYCLE, phase))
	_edge.set_physics_process(phase >= DROP and phase < LIFT)
	if _last_phase >= 0.0 and _last_phase < IMPACT and phase >= IMPACT:
		Sfx.play(&"land_metal", _axe.to_global(Vector3(0, 0.93, -0.89)))
	_last_phase = phase


## For placement, follow the head's arc with a hull of the hitbox at sampled angles.
func zone_mesh() -> Mesh:
	var axe: Node3D = $Axe
	var edge_shape: CollisionShape3D = $Axe/Edge/Shape
	var outline := (edge_shape.shape as ConvexPolygonShape3D).points
	var points := PackedVector2Array()
	var half_width := 0.0
	for vertex in outline:
		half_width = maxf(half_width, absf(vertex.x))
	for step in 13:
		var angle := DOWN_ANGLE * step / 12.0
		for vertex in outline:
			points.append(Vector2(vertex.y, vertex.z).rotated(angle))
	var hull := Geometry2D.convex_hull(points)
	hull.resize(hull.size() - 1) # The hull repeats its first vertex at the end.
	var left := PackedVector3Array()
	var right := PackedVector3Array()
	for point in hull:
		left.append(axe.position + Vector3(-half_width, point.x, point.y))
		right.append(axe.position + Vector3(half_width, point.x, point.y))
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in hull.size():
		var next := (i + 1) % hull.size()
		surface.add_triangle_fan(PackedVector3Array([left[i], right[i], right[next], left[next]]))
	surface.add_triangle_fan(left)
	right.reverse()
	surface.add_triangle_fan(right)
	return surface.commit()
