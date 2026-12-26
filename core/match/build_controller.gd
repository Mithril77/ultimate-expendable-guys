extends Node3D
## Lets the local player place their prop, and owns the overhead camera used
## whenever they have no body. The green/red preview is only a hint; the server makes the real decision.

## How far in front of the character props are placed, in metres.
const REACH := 6.0

@export var game: Match

var _rot := 0
var _cell := Vector3i.ZERO
var _ghost: Node3D
var _ghost_id := &""
var _bot_wait := 0.5

@onready var _camera: Camera3D = $Camera


func _process(delta: float) -> void:
	var data := game.local_player_data()
	var player := game.get_player(multiplayer.get_unique_id())
	_camera.current = player == null or player.form == Player.Form.NONE
	if Session.options.has("bot") and game.state.phase == MatchState.Phase.PICK and not game.state.offers.is_empty():
		_bot_pick(delta)
	var placing: bool = game.state.phase == MatchState.Phase.PLACE and not data.is_empty() and not data.placed \
		and player != null and player.form == Player.Form.GHOST
	_set_ghost(data.prop if placing else &"")
	if not placing:
		return
	if Session.options.has("bot"):
		_bot_place(delta)
		return
	_cell = Grid.world_to_cell(player.camera_rig.reach_point(REACH))
	var def: PropDef = Registry.props[data.prop]
	var rot := _placed_rot()
	_ghost.transform = Transform3D(Grid.rotation_basis(rot), Grid.cell_to_world(_cell))
	_tint(_ghost, Color(0.2, 1, 0.3, 0.5) if game.state.can_place(def, _cell, rot, game.map) else Color(1, 0.2, 0.2, 0.5))


func _unhandled_input(event: InputEvent) -> void:
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or _ghost == null or Session.options.has("bot"):
		return
	if event.is_action_pressed(&"rotate_prop"):
		_rot = (_rot + 1) % 4
	elif event.is_action_pressed(&"fire"):
		game.request_place(_cell, _placed_rot())


## Walls start out facing the player, on the far side of the cell.
func _placed_rot() -> int:
	if not Registry.props[_ghost_id].is_wall:
		return _rot
	var player := game.get_player(multiplayer.get_unique_id())
	return posmod(_rot + roundi(player.input.yaw / (PI / 2.0)), 4)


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


func _bot_pick(delta: float) -> void:
	_bot_wait -= delta
	if _bot_wait <= 0.0:
		_bot_wait = 0.3
		game.request_pick(randi() % game.state.offers.size())
