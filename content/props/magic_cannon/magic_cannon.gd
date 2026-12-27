extends Node3D
## Swallows any player, pig, loose item or arrow that touches it, and a second later shoots it out of its barrel.
## The server decides; see Player.is_inside() and Match.swallow_item().

const HOLD_TIME := 1.0
const SPEED := 35.0
const CREATURE_SPEED := 20.0 ## They go limp, which makes them fall slowly, so this still takes them about 35 m.
const SPARE_TIME := 0.5 ## How long something it shot is left alone.
const REACH := 0.12 ## From its surface.
const PLAYER_HEIGHTS: Array[float] = [0.4, 0.9, 1.4]

const BOB := 0.05 ## Metres up and down, only for show.
const BOB_RATE := 1.8 ## Radians per second.

var _game: Match
var _inside: Array[Dictionary] = [] ## {left, from} and either player, uid of an item, or arrow_by and dart.
var _spared: Dictionary[int, float] = {} ## Player id, or minus an item's uid -> seconds left.

@onready var _muzzle: Marker3D = $Muzzle ## Just clear of the barrel, pointing out of it (-Z).
@onready var _shapes: Array[Node] = $Body.find_children("*", "CollisionShape3D")


func _ready() -> void:
	var low: float = $Body/Iron.position.y # Not 0 if it is tilted.
	var phase := global_position.x + global_position.z # So that two of them don't move as one.
	var iron: StandardMaterial3D = $Body/Iron.get_active_material(0).duplicate()
	$Body/Iron.set_surface_override_material(0, iron)
	var hover := create_tween().set_loops()
	hover.tween_method(func(turn: float) -> void:
		$Body/Iron.position.y = low + sin(turn + phase) * BOB
		iron.emission_energy_multiplier = 1.6 + 0.9 * sin(turn + phase)
		$Pool.modulate.a = 0.75 + 0.25 * sin(turn + phase)
		$Hover.light_energy = 2.5 + 1.0 * sin(turn + phase), 0.0, TAU, TAU / BOB_RATE)


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	_game = get_tree().get_first_node_in_group(&"match")
	if _game.state.phase != MatchState.Phase.FIGHT:
		_inside.clear()
		_spared.clear()
		return
	for key: int in _spared.keys():
		_spared[key] -= delta
		if _spared[key] <= 0.0:
			_spared.erase(key)
	for player: Player in _game.player_holder.get_children():
		if player.can_be_swallowed() and not _spared.has(player.player_id) and not _holds(&"player", player.player_id):
			var at := player.global_position
			if PLAYER_HEIGHTS.any(func(height: float) -> bool: return _touches(at + Vector3.UP * height, 0.4, player.velocity)):
				player.go_inside(global_position + Vector3.UP, HOLD_TIME + 1.0)
				_swallow({player = player.player_id, from = at})
	for node in _game.item_holder.get_children():
		if node is LooseItem:
			take_item(node)
	for held: Dictionary in _inside.duplicate():
		held.left -= delta
		if held.left <= 0.0:
			_inside.erase(held)
			_shoot(held)


## Whatever is inside falls out when it breaks.
func _exit_tree() -> void:
	if not is_instance_valid(_game) or not _game.is_inside_tree() or _game.state.phase != MatchState.Phase.FIGHT:
		return
	for held in _inside:
		if held.has("player"):
			_game.release_player(held.player, held.from, Vector3.ZERO)
		elif held.has("uid"):
			_game.release_item(held.uid, held.from, Vector3.ZERO)


## Server only. Swallows a loose item if it touches the cannon.
func take_item(loose: LooseItem) -> bool:
	var uid := str(loose.name).to_int()
	if _spared.has(-uid) or not _touches(loose.global_position, 0.4 if loose is Pig else 0.25, loose.linear_velocity) or not _game.swallow_item(uid):
		return false
	_swallow({uid = uid, from = loose.global_position})
	return true


## Server only. The arrow itself is already gone, see Arrow.
func take_arrow(by: int, dart: StringName) -> void:
	_swallow({arrow_by = by, dart = dart, from = global_position})


## Everyone sees and hears it fire.
func set_off() -> void:
	Sfx.play(&"cannon_fire", _muzzle.global_position)
	$Flash.restart()
	$Lamp.light_energy = 8.0
	create_tween().tween_property($Lamp, ^"light_energy", 0.0, 0.4)


func _swallow(held: Dictionary) -> void:
	held.left = HOLD_TIME
	_inside.append(held)
	_game.hear(&"cannon_swallow", global_position + Vector3.UP * 2.0)


func _shoot(held: Dictionary) -> void:
	var is_creature: bool = held.has("player") or held.has("uid") and _game.item_holder.get_node_or_null(str(held.uid)) is Pig
	var speed := -_muzzle.global_basis.z * (CREATURE_SPEED if is_creature else SPEED)
	var spot := _muzzle.global_position
	var mouth := spot + _muzzle.global_basis.z * 0.9
	var wall := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(mouth, spot, Player.SOLID_MASK))
	if not wall.is_empty():
		spot = mouth.lerp(wall.position, 0.5)
	if held.has("player"):
		var player := _game.get_player(held.player)
		if player == null:
			return
		var feet := spot + Vector3.DOWN * 0.9
		_game.release_player(held.player, feet if player.fits_at(feet) else held.from, speed, get_meta(&"placed_by", 0))
		_spared[held.player] = SPARE_TIME
	elif held.has("uid"):
		_game.release_item(held.uid, spot, speed, get_meta(&"placed_by", 0))
		_spared[-held.uid] = SPARE_TIME
	else:
		_game.shoot_arrow(Transform3D(_muzzle.global_basis, spot), held.arrow_by, false, held.dart)
	_game.set_off(str(name).to_int())


func _holds(kind: StringName, id: int) -> bool:
	return _inside.any(func(held: Dictionary) -> bool: return held.get(kind, 0) == id)


## Whether a ball round `point` is at the cannon's surface, or will be within a tick.
func _touches(point: Vector3, radius: float, speed: Vector3) -> bool:
	var reach := radius + REACH + speed.length() * get_physics_process_delta_time()
	return _shapes.any(func(shape: CollisionShape3D) -> bool:
		var half: Vector3 = (shape.shape as BoxShape3D).size / 2.0
		var local := shape.global_transform.affine_inverse() * point
		return local.distance_to(local.clamp(-half, half)) < reach)
