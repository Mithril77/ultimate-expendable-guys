extends Node3D
## Iron portcullis guarding the dungeon entrance. Stays shut during placement and the 5 s countdown,
## then raises smoothly when the fight goes live.

const LIFT_HEIGHT := 4.15
const LIFT_SPEED := 7.5

var _open := false

@onready var _mesh: MeshInstance3D = $Mesh
@onready var _shape: CollisionShape3D = $Body/Shape


func _physics_process(delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	var open := game != null and game.state.phase == MatchState.Phase.FIGHT and game.state.hold_left <= 0.0
	if open and not _open:
		_open = true
		_shape.disabled = true
		Sfx.play(&"place_metal", global_position + Vector3.UP * 2.0)
		Sfx.play(&"spikes_up", global_position + Vector3.UP * 2.0)
	elif not open and _open:
		_open = false
		_shape.disabled = false
		_mesh.position.y = 0.0
	if _open:
		_mesh.position.y = move_toward(_mesh.position.y, LIFT_HEIGHT, LIFT_SPEED * delta)
