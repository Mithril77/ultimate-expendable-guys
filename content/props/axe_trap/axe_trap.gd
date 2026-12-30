extends Node3D
## The network clock keeps the blade in the same part of its cycle for every player.

const CYCLE := 4.0
const DROP := 2.3
const IMPACT := 2.55
const LIFT := 2.75
const RAISED := 2.38
const LOWERED := 0.96

var _last_phase := -1.0

@onready var _axe: Node3D = $Axe
@onready var _edge: HazardArea = $Axe/Edge


func _ready() -> void:
	_edge.set_physics_process(false)


func _physics_process(_delta: float) -> void:
	var time := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime
	var phase := fposmod(time, CYCLE)
	if phase < DROP:
		_axe.position.y = RAISED
	elif phase < IMPACT:
		var fall := (phase - DROP) / (IMPACT - DROP)
		_axe.position.y = lerpf(RAISED, LOWERED, fall * fall)
	elif phase < LIFT:
		_axe.position.y = LOWERED
	else:
		_axe.position.y = lerpf(LOWERED, RAISED, smoothstep(LIFT, CYCLE, phase))
	_edge.set_physics_process(phase >= DROP and phase < LIFT)
	if _last_phase >= 0.0 and _last_phase < IMPACT and phase >= IMPACT:
		Sfx.play(&"land_metal", _axe.to_global(Vector3(0, -0.94, -2.16)))
	_last_phase = phase


## For placement, show the volume swept out by the cutting head.
func zone_mesh() -> Mesh:
	var edge_shape: CollisionShape3D = $Axe/Edge/Shape
	var box := BoxMesh.new()
	box.size = (edge_shape.shape as BoxShape3D).size + Vector3.UP * (RAISED - LOWERED)
	var surface := SurfaceTool.new()
	var centre := edge_shape.position + Vector3.UP * ((RAISED + LOWERED) * 0.5)
	surface.append_from(box, 0, Transform3D(Basis.IDENTITY, centre))
	return surface.commit()
