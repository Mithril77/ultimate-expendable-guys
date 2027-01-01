extends Node3D
## Five lamps that go red one by one as a race counts down, and then all green. Only for show.

const COUNT := 5
const OFF := Color("3a2226")
const RED := Color("ff3b2f")
const GREEN := Color("4dff6a")

var _paints: Array[StandardMaterial3D] = []


func _ready() -> void:
	for i in COUNT:
		var paint := StandardMaterial3D.new()
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_paints.append(paint)
		var lamp := MeshInstance3D.new()
		var bulb := CylinderMesh.new()
		bulb.top_radius = 0.42
		bulb.bottom_radius = 0.42
		bulb.height = 0.25
		bulb.radial_segments = 8
		bulb.rings = 0
		bulb.material = paint
		lamp.mesh = bulb
		lamp.rotation.x = PI / 2.0
		lamp.position.x = (i - (COUNT - 1) / 2.0) * 1.2
		add_child(lamp)


func _process(_delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	var racing := game != null and game.state.phase == MatchState.Phase.FIGHT
	for i in COUNT:
		var color := OFF
		if racing:
			color = GREEN if game.state.hold_left <= 0.0 else RED if i <= COUNT - ceili(game.state.hold_left) else OFF
		_paints[i].albedo_color = color
