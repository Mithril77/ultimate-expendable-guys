extends Node3D
## Lets the local player place their prop, as a ghost or from their hand, and owns the overhead camera used
## whenever they have no body. The green/red preview is only a hint; the server makes the real decision.

## How far in front of the character props are placed, in metres.
const REACH := 3.0

@export var game: Match

var _rot := 0
var _half := 0 ## 1 for another 45 degrees, for cannons and turrets.
var _tilt := 0 ## For cannons, and the paths of flying platforms. See PropDef.
var _cell := Vector3i.ZERO
var _side := 0 ## For props that go on walls and ceilings too. See Grid.SIDES.
var _paint := StandardMaterial3D.new() ## On the whole ghost.
var _ghost: Node3D
var _ghost_id := &""

@onready var _camera: Camera3D = $Camera


func _process(_delta: float) -> void:
	var data := game.local_player_data()
	var player := game.get_player(multiplayer.get_unique_id())
	_camera.current = (player == null or player.form == Player.Form.NONE) and not game.is_sitting_out()
	var placing: bool = game.state.phase == MatchState.Phase.PLACE and not data.is_empty() and not data.placed \
		and player != null and player.form == Player.Form.GHOST
	var held := _held()
	_set_ghost(data.prop if placing else held.places if held else &"")
	if _ghost == null:
		return
	var def: PropDef = Registry.props[_ghost_id]
	var aim: Vector3 = player.camera_rig.reach_point(REACH)
	_cell = def.cell_at(aim)
	_side = _nearest_side(def, aim) if def.on_any_side else 0
	var rot := _placed_rot()
	_ghost.transform = def.transform_at(_cell, rot)
	def.tilt(_ghost, rot)
	if _ghost is FlyingPlatform:
		_ghost.show_path(Vector3(def.flight(rot)) * Grid.TILE)
	_tint(_ghost, Color(0.2, 1, 0.3, 0.5) if _is_allowed() else Color(1, 0.2, 0.2, 0.5))


func _unhandled_input(event: InputEvent) -> void:
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or _ghost == null:
		return
	if _switch_prop(event):
		return
	if event.is_action_pressed(&"rotate_prop"):
		if Registry.props[_ghost_id].turns_halfway():
			_half = 1 - _half
		if _half == 0 or not Registry.props[_ghost_id].turns_halfway():
			_rot = (_rot + 1) % 4
		Sfx.play_flat(&"rotate")
	elif event.is_action_pressed(&"tilt_prop") and Registry.props[_ghost_id].tilts():
		_tilt = (_tilt + 1) % PropDef.TILTS.size()
		Sfx.play_flat(&"rotate")
	elif event.is_action_pressed(&"fire"):
		if not _is_allowed():
			Sfx.play_flat(&"denied")
		game.request_place(_cell, _placed_rot())


## Builders with several props to place switch between them like between items.
func _switch_prop(event: InputEvent) -> bool:
	var data := game.local_player_data()
	if game.state.phase != MatchState.Phase.PLACE or data.get("hand", []).is_empty() or data.placed:
		return false
	var count: int = data.hand.size()
	if event.is_action_pressed(&"swap_item"):
		var step := -1 if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_WHEEL_UP else 1
		for i in range(1, count):
			var next := posmod(data.held + step * i, count)
			if data.hand[next].id != &"":
				game.request_swap(next)
				break
		return true
	for i in count:
		if InputMap.has_action("slot_%d" % (i + 1)) and event.is_action_pressed("slot_%d" % (i + 1)):
			game.request_swap(i)
			return true
	return false


## The prop in the local player's hand while they are alive, or null.
func _held() -> ItemDef:
	var id := multiplayer.get_unique_id()
	var player := game.get_player(id)
	if player == null or not game.state.can_act(id) or player.is_knocked_out() or player.is_inside():
		return null
	var held := game.state.held_item(id)
	return held if held and held.places != &"" else null


func _is_allowed() -> bool:
	var held := _held()
	return game.state.can_place(Registry.props[_ghost_id], _cell, _placed_rot(), game.map) and (held == null or game.is_free_of_players(held, _cell, _placed_rot()))


## Walls start out facing the player, on the far side of the tile. Ramps start out rising away, and long things pointing away.
func _placed_rot() -> int:
	var def: PropDef = Registry.props[_ghost_id]
	if def.flies > 0: # Starts out flying away from the player, by 45 degrees.
		var eighths := posmod(_rot * 2 + _half + roundi(game.get_player(multiplayer.get_unique_id()).input.yaw / (PI / 4.0)), 8)
		return eighths / 2 + _tilt * 4 + eighths % 2 * def.turns() / 2
	if not def.is_wall and not def.fills_tile and not def.is_long():
		return _side + _rot + (_half * def.turns() / 2 if def.turns_halfway() else 0) + (_tilt * 4 if def.aims else 0)
	var player := game.get_player(multiplayer.get_unique_id())
	return posmod(_rot + roundi(player.input.yaw / (PI / 2.0)) + (2 if def.is_long() else 0), 4)


## The floor, wall or ceiling closest to the crosshair, out of those that can hold the prop if there are any.
func _nearest_side(def: PropDef, aim: Vector3) -> int:
	var sides := game.state.sides_for(def, _cell, game.map)
	if sides.is_empty():
		sides.assign(range(0, Grid.SIDES.size() * 4, 4))
	var gap := func(side: int) -> float:
		return (aim - def.transform_at(_cell, side).origin).dot(Vector3(Grid.outward(side)))
	return sides.reduce(func(best: int, side: int) -> int: return side if gap.call(side) < gap.call(best) else best)


func _set_ghost(prop_id: StringName) -> void:
	if prop_id == _ghost_id:
		return
	_ghost_id = prop_id
	if _ghost:
		_ghost.queue_free()
		_ghost = null
	if prop_id != &"":
		_ghost = PropModel.create(Registry.props[prop_id])
		PropModel.add_hints(_ghost)
		add_child(_ghost)


func _tint(root: Node, color: Color) -> void:
	_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_paint.albedo_color = color
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		if not mesh.is_in_group(PropModel.HINT):
			# Not with material_override: Godot loses track of the materials under it, and logs errors when they go.
			for surface in mesh.get_surface_override_material_count():
				mesh.set_surface_override_material(surface, _paint)
