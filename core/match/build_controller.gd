extends Node3D
## The local player's view during the PLACE phase: overhead camera plus a ghost.
## The green/red ghost is only a hint; the server makes the real decision.

const PAN_SPEED := 14.0

@export var game: Match

var _rot := 0
var _cell := Vector3i.ZERO
var _ghost: Node3D
var _ghost_id := &""
var _bot_wait := 0.5

@onready var _camera: Camera3D = $Camera


func _process(delta: float) -> void:
	var data := game.local_player_data()
	# Also the view for the menu, the lobby and eliminated players.
	_camera.current = data.is_empty() or not data.alive
	var placing: bool = game.state.phase == MatchState.Phase.PLACE and not data.is_empty() and not data.placed
	_set_ghost(data.prop if placing else &"")
	if not placing:
		return
	if Session.options.has("bot"):
		_bot_place(delta)
		return
	var pan := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back")
	_camera.position += Vector3(pan.x, 0, pan.y) * PAN_SPEED * delta
	_update_cell()
	var def: PropDef = Registry.props[data.prop]
	_ghost.transform = Transform3D(Grid.rotation_basis(_rot), Grid.cell_to_world(_cell))
	_tint(_ghost, Color(0.2, 1, 0.3, 0.5) if game.state.can_place(def, _cell, _rot, game.map) else Color(1, 0.2, 0.2, 0.5))


func _unhandled_input(event: InputEvent) -> void:
	if _ghost == null or Session.options.has("bot"):
		return
	if event.is_action_pressed(&"rotate_prop"):
		_rot = (_rot + 1) % 4
	elif event.is_action_pressed(&"fire"):
		game.request_place(_cell, _rot)


func _update_cell() -> void:
	var mouse := get_viewport().get_mouse_position()
	var from := _camera.project_ray_origin(mouse)
	var to := from + _camera.project_ray_normal(mouse) * 200.0
	var query := PhysicsRayQueryParameters3D.create(from, to, 0b101)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		_cell = Grid.world_to_cell(hit.position + hit.normal * 0.1)


func _set_ghost(prop_id: StringName) -> void:
	if prop_id == _ghost_id:
		return
	_ghost_id = prop_id
	if _ghost:
		_ghost.queue_free()
		_ghost = null
	if prop_id != &"":
		_ghost = Registry.props[prop_id].scene.instantiate()
		_ghost.process_mode = Node.PROCESS_MODE_DISABLED
		for body: CollisionObject3D in _ghost.find_children("*", "CollisionObject3D", true, false):
			body.collision_layer = 0
			body.collision_mask = 0
		add_child(_ghost)


func _tint(root: Node, color: Color) -> void:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		mesh.material_override = material


func _bot_place(delta: float) -> void:
	_bot_wait -= delta
	if _bot_wait <= 0.0:
		_bot_wait = 0.3
		game.request_place(Vector3i(randi_range(-6, 5), 0, randi_range(-6, 5)), randi() % 4)
