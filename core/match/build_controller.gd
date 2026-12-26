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

@onready var _camera: Camera3D = $Camera


func _process(_delta: float) -> void:
	var data := game.local_player_data()
	var player := game.get_player(multiplayer.get_unique_id())
	_camera.current = player == null or player.form == Player.Form.NONE
	var placing: bool = game.state.phase == MatchState.Phase.PLACE and not data.is_empty() and not data.placed \
		and player != null and player.form == Player.Form.GHOST
	_set_ghost(data.prop if placing else &"")
	if not placing:
		return
	var def: PropDef = Registry.props[data.prop]
	_cell = def.cell_at(player.camera_rig.reach_point(REACH))
	var rot := _placed_rot()
	if def.needs_floor:
		_cell = _drop(def, _cell, rot)
	_ghost.transform = def.transform_at(_cell, rot)
	_tint(_ghost, Color(0.2, 1, 0.3, 0.5) if game.state.can_place(def, _cell, rot, game.map) else Color(1, 0.2, 0.2, 0.5))


func _unhandled_input(event: InputEvent) -> void:
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or _ghost == null:
		return
	if event.is_action_pressed(&"rotate_prop"):
		_rot = (_rot + 1) % 4
	elif event.is_action_pressed(&"fire"):
		game.request_place(_cell, _placed_rot())


## The first cell straight down that has a floor under it, or the same cell if there is none.
func _drop(def: PropDef, from: Vector3i, rot: int) -> Vector3i:
	for y in range(from.y, game.map.build_min.y - 1, -1):
		var cell := Vector3i(from.x, y, from.z)
		if game.state.on_floor(def, cell, rot, game.map):
			return cell
	return from


## Walls start out facing the player, on the far side of the tile. Ramps start out rising away.
func _placed_rot() -> int:
	var def: PropDef = Registry.props[_ghost_id]
	if not def.is_wall and not def.fills_tile:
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
