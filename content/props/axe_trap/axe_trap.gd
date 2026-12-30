extends Node3D
## The network clock keeps the blade in the same part of its cycle for every player.

const CYCLE := 4.0
const CUE := 1.55
const TIPPED := 1.78
const DROP := 1.98
const IMPACT := 2.32
const LIFT := 2.75
const RESET := 3.88
const CUE_ANGLE := -8.0 * PI / 180.0
const DOWN_ANGLE := -PI / 2.0 ## The haft ends parallel to the floor.

var _last_phase := -1.0

@onready var _axe: Node3D = $Axe
@onready var _edge: HazardArea = $Axe/Edge
@onready var _impact: CPUParticles3D = $Impact


func _ready() -> void:
	_edge.set_physics_process(false)


func _physics_process(_delta: float) -> void:
	var time := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime
	var phase := fposmod(time, CYCLE)
	if phase < DROP:
		_axe.rotation.x = CUE_ANGLE * smoothstep(CUE, TIPPED, phase)
	elif phase < IMPACT:
		var fall := (phase - DROP) / (IMPACT - DROP)
		_axe.rotation.x = lerpf(CUE_ANGLE, DOWN_ANGLE, fall * fall)
	elif phase < LIFT:
		_axe.rotation.x = DOWN_ANGLE
	else:
		_axe.rotation.x = lerpf(DOWN_ANGLE, 0.0, smoothstep(LIFT, RESET, phase))
	_edge.set_physics_process(phase >= DROP and phase < LIFT)
	if _last_phase >= 0.0:
		if _last_phase < CUE and phase >= CUE and phase < DROP:
			Sfx.play(&"hit_metal", _axe.global_position, -12.0, 4.0)
		if _last_phase < IMPACT and phase >= IMPACT and phase < LIFT:
			Sfx.play(&"heavy_swing_hit", _impact.global_position)
			_impact.restart()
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
		var angle := lerpf(CUE_ANGLE, DOWN_ANGLE, step / 12.0)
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
