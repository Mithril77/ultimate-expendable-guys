extends Node3D
## Root script for the effect of a status that colours the whole body of whoever has it, steadily or in flashes.

const LOOK_EVERY := 0.25 ## Seconds between looks for new clothes, items and ragdolls.

@export var color := Color(1, 0.15, 0.05, 0.6)
## Flashes per second at first and at the end of `seconds`. 0 for no flashing.
@export var first_rate := 0.0
@export var last_rate := 0.0
@export var seconds := 5.0

var _paint := StandardMaterial3D.new()
var _age := 0.0
var _phase := 0.0
var _next_look := 0.0


func _ready() -> void:
	_paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED if first_rate > 0.0 else BaseMaterial3D.SHADING_MODE_PER_PIXEL
	_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_paint.albedo_color = color


func _process(delta: float) -> void:
	_age += delta
	_phase += delta * lerpf(first_rate, last_rate, clampf(_age / seconds, 0.0, 1.0)) * TAU
	_paint.albedo_color.a = color.a if first_rate == 0.0 or sin(_phase) > 0.2 else 0.0
	_next_look -= delta
	if _next_look <= 0.0:
		_next_look = LOOK_EVERY
		_cover(_paint)


func _exit_tree() -> void:
	_cover(null)


## The body is what the StatusLooks sits on.
func _cover(paint: Material) -> void:
	for mesh: MeshInstance3D in get_parent().get_parent().find_children("*", "MeshInstance3D", true, false):
		if mesh.material_overlay == null or mesh.material_overlay == _paint:
			mesh.material_overlay = paint
