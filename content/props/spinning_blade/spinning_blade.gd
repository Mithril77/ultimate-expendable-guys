extends Node3D
## Turns the two blades, worked out from the clock so that it is in the same place on every machine.

const TURN_TIME := 2.5 ## Seconds.
const REACH := 4.0
const HEIGHT := 1.0

var _passes := -1

@onready var _spin: Node3D = $Spin


func _physics_process(_delta: float) -> void:
	var turned := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime / TURN_TIME
	_spin.rotation.y = fmod(turned, 1.0) * TAU
	if int(turned * 2.0) != _passes: # Once for each blade.
		_passes = int(turned * 2.0)
		Sfx.play(&"slash", _spin.global_position)


## For the preview: everywhere the blades reach.
func zone_mesh() -> Mesh:
	var disc := SurfaceTool.new()
	var flat := CylinderMesh.new()
	flat.top_radius = REACH
	flat.bottom_radius = REACH
	flat.height = 0.1
	flat.radial_segments = 24
	disc.append_from(flat, 0, Transform3D(Basis.IDENTITY, Vector3.UP * HEIGHT))
	return disc.commit()
