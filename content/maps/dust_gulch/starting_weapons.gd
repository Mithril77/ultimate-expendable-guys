extends Node
## Lays one random weapon on the table of each room that someone starts in, by the usual rarity chances. Empty ones get none. Other maps extend this.

const Town := preload("res://content/maps/dust_gulch/town.gd")
const NEAR := 3.0 ## Metres from the middle of a room that still count as starting there.

var _armed: Dictionary[int, bool] = {} ## Player ids, this round.


## The middle of each room's floor, turned the way the room is.
func rooms() -> Array[Transform3D]:
	var found: Array[Transform3D] = []
	for house in Town.HOUSES:
		found.append(Town.place_of(house))
	return found


## The middle of the table's top, in a room.
func table() -> Vector3:
	return Town.TABLE


func _physics_process(_delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game == null or game.map != get_parent() or not Session.is_online() or not multiplayer.is_server():
		return
	if game.state.phase != MatchState.Phase.FIGHT:
		_armed.clear()
		return
	for id: int in game.state.living_ids():
		var player := game.get_player(id)
		if _armed.has(id) or player == null or not player.is_settled():
			continue
		for place in rooms():
			if player.global_position.distance_to(place.origin) < NEAR:
				_armed[id] = true
				_lay_weapon(game, place)


func _lay_weapon(game: Match, place: Transform3D) -> void:
	var crates := {}
	for id: StringName in Registry.props:
		if game.state.is_builder_weapon(Registry.props[id]) and not Registry.items[Registry.props[id].item].is_skateboard:
			crates[id] = Registry.props[id]
	var weapon: StringName = Registry.props[game.state._random_prop(crates)].item
	game.state._add_item(weapon, place * table(), place.basis.get_euler().y + PI / 2.0) # Along the table.
	game._dirty = true
