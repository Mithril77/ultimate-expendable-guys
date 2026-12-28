extends Node3D
## Turns the blade, worked out from the clock so that it is in the same place on every machine.

const TURN_TIME := 1.5 ## Seconds.
const REACH := 3.0
const HEIGHT := 1.0

var _turns := -1

@onready var _spin: Node3D = $Spin


func _physics_process(_delta: float) -> void:
	var turned := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime / TURN_TIME
	_spin.rotation.y = fmod(turned, 1.0) * TAU
	if int(turned) != _turns:
		_turns = int(turned)
		Sfx.play(&"slash", _spin.global_position)


## For the preview: everywhere the blade reaches.
func zone_mesh() -> Mesh:
	var disc := SurfaceTool.new()
	var flat := CylinderMesh.new()
	flat.top_radius = REACH
	flat.bottom_radius = REACH
	flat.height = 0.1
	flat.radial_segments = 24
	disc.append_from(flat, 0, Transform3D(Basis.IDENTITY, Vector3.UP * HEIGHT))
	return disc.commit()
