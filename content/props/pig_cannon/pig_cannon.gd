extends Node3D
## Holds a pig in its barrel until someone fires it, and takes in the next one that comes close. The pig stays an item of the
## match all along, see `loaded` in MatchState.items. The server decides.

const SPEED := 20.0 ## Limp things fall slowly, so this takes it about 35 m.
const SPARE_TIME := 1.0 ## How long the pig it fired is left alone.
const BOX := AABB(Vector3(-1, 0, -1), Vector3.ONE * 2.0) ## A pig that touches this gets loaded.
const PIG_SIZE := 0.4

var _spared: Pig
var _spare_left := 0.0

@onready var _muzzle: Marker3D = $Muzzle ## Just clear of the barrel, pointing out of it (-Z).


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	_spare_left -= delta
	var game: Match = get_tree().get_first_node_in_group(&"match")
	var uid := str(name).to_int()
	if game.state.phase != MatchState.Phase.FIGHT or not game.state.pig_loaded_in(uid).is_empty():
		return
	for node in game.item_holder.get_children():
		if node is Pig and not node.def.is_person and not node.def.enemy and (node != _spared or _spare_left <= 0.0):
			var at := to_local(node.global_position)
			if at.distance_to(at.clamp(BOX.position, BOX.end)) < PIG_SIZE:
				game.load_pig(node, uid, global_transform * (get_meta(&"def") as PropDef).barrel(get_meta(&"rot")))
				return


## Server only. Hits by the pig count for `by`.
func fire(by: int) -> void:
	var game: Match = get_tree().get_first_node_in_group(&"match")
	var item := game.state.pig_loaded_in(str(name).to_int())
	if item.is_empty():
		return
	_spared = game.item_holder.get_node(str(item.uid))
	_spare_left = SPARE_TIME
	var spot := _muzzle.global_position
	var wall := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(item.at, spot, Player.SOLID_MASK, [$Body.get_rid()]))
	if not wall.is_empty():
		spot = (item.at as Vector3).lerp(wall.position, 0.5)
	game.release_item(item.uid, spot, -_muzzle.global_basis.z * SPEED, by)
	game.set_off(str(name).to_int())


## Everyone sees and hears it fire.
func set_off() -> void:
	Sfx.play(&"cannon_fire", _muzzle.global_position)
	$Flash.restart()
	$Smoke.restart()
	$Lamp.light_energy = 8.0
	create_tween().tween_property($Lamp, ^"light_energy", 0.0, 0.4)
