class_name FlyingPlatform
extends Node3D
## The root of a prop that flies to and fro between two tiles, see PropDef.flies. Where it is depends only on the tick, so that it is
## in the same place on every machine and in replays. Its Body is moved for each tick that is simulated, its Mesh smoothly in between.
## Players move along by themselves, see Player._ride(). The server takes everything else that lies on it along.

const GROUP := &"flying_platforms"
const SPEED := 3.5 ## On average. It starts and stops gently.
const PAUSE := 1.0 ## Seconds at either end.
const TOP := 0.1
const TO_SIDE := 2.0 ## From its middle to each of its eight sides.
const PATH_COLOR := Color(0.3, 1.0, 0.35)

var _way := Vector3.ZERO ## From one end to the other.
var _shown_at := Vector3.ZERO ## Where its Body was after the last loop, from the first end.
var _far_end: Node3D
var _line: MeshInstance3D

@onready var body: StaticBody3D = $Body
@onready var _mesh: MeshInstance3D = $Mesh


func _ready() -> void:
	if not can_process(): # Only a picture or a preview.
		return
	add_to_group(GROUP)
	_way = Vector3((get_meta(&"def") as PropDef).flight(get_meta(&"rot"))) * Grid.TILE
	NetworkRollback.on_prepare_tick.connect(_on_prepare_tick)
	NetworkRollback.after_loop.connect(_after_loop)
	_shown_at = flown(NetworkTime.tick)
	_put_body(NetworkTime.tick)


func _exit_tree() -> void:
	if NetworkRollback.on_prepare_tick.is_connected(_on_prepare_tick):
		NetworkRollback.on_prepare_tick.disconnect(_on_prepare_tick)
	if NetworkRollback.after_loop.is_connected(_after_loop):
		NetworkRollback.after_loop.disconnect(_after_loop)


func _on_prepare_tick(tick: int) -> void:
	_put_body(tick + 1)


## How far it is from its first end at a tick.
func flown(tick: float) -> Vector3:
	var trip := _way.length() / SPEED
	var time := fposmod(tick * NetworkTime.ticktime, (trip + PAUSE) * 2.0)
	var is_back := time > trip + PAUSE
	var share := smoothstep(0.0, trip, time - (trip + PAUSE if is_back else 0.0) - PAUSE)
	return _way * (1.0 - share if is_back else share)


## How far it goes during a tick.
func step(tick: int) -> Vector3:
	return flown(tick + 1) - flown(tick)


## Whether someone whose feet are here at a tick stands on it.
func carries(feet: Vector3, tick: int) -> bool:
	var away := feet - global_position - flown(tick)
	if away.y < TOP - 0.06 or away.y > TOP + 0.1:
		return false
	return range(8).all(func(i: int) -> bool: return away.dot(Vector3.FORWARD.rotated(Vector3.UP, i * PI / 4.0)) < TO_SIDE + 0.25)


func is_near(feet: Vector3) -> bool:
	return feet.distance_to(body.global_position) < TO_SIDE * 2.0


## Where the whole thing would be if it had been placed where it is now.
func now_at() -> Transform3D:
	return Transform3D(global_basis, _mesh.global_position)


func _put_body(tick: int) -> void:
	body.global_position = global_position + flown(tick)
	body.force_update_transform() # So that the physics engine knows at once.


func _after_loop() -> void:
	_put_body(NetworkTime.tick)
	var moved := flown(NetworkTime.tick) - _shown_at
	_shown_at += moved
	if not multiplayer.is_server() or moved == Vector3.ZERO:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	var loose: Array = game.item_holder.get_children().filter(func(item: Node) -> bool: return item is LooseItem and not item.freeze)
	loose.append_array(game.player_holder.get_children().map(func(player: Player) -> LimpBody: return player.loose_body()))
	for thing: RigidBody3D in loose:
		if thing and thing.global_position.y > body.global_position.y and body in thing.get_colliding_bodies():
			thing.global_position += moved
			thing.sleeping = false
			if thing is LooseItem:
				thing.is_settled = false


func _process(_delta: float) -> void:
	# Players are shown between the last two ticks as well.
	_mesh.global_position = global_position + flown(NetworkTime.tick - 1 + NetworkTime.tick_factor)


## For the preview: shows it at the other end too, `way` from here, with a line between them.
func show_path(way: Vector3) -> void:
	if _far_end == null:
		_far_end = _mesh.duplicate()
		add_child(_far_end)
		_line = MeshInstance3D.new()
		_line.mesh = BoxMesh.new()
		var material := StandardMaterial3D.new()
		material.albedo_color = PATH_COLOR
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.no_depth_test = true
		_line.material_override = material
		_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_line.add_to_group(PropModel.HINT)
		add_child(_line)
	_far_end.global_position = global_position + way
	(_line.mesh as BoxMesh).size = Vector3(0.05, 0.05, way.length())
	_line.global_transform = Transform3D(Basis.looking_at(way, Vector3.RIGHT if absf(way.normalized().y) > 0.99 else Vector3.UP), global_position + way / 2.0)
