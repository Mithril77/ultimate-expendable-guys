extends Node
## Lays one random weapon on the table of each house that someone starts in, by the usual rarity chances. Empty houses get none.

const Town := preload("res://content/maps/dust_gulch/town.gd")
const IN_HOUSE := 3.0 ## Metres from the middle of a house that still count as starting there.

var _armed: Dictionary[int, bool] = {} ## Player ids, this round.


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
		for house in Town.HOUSES:
			var place := Town.place_of(house)
			if player.global_position.distance_to(place.origin) < IN_HOUSE:
				_armed[id] = true
				_lay_weapon(game, place)


func _lay_weapon(game: Match, place: Transform3D) -> void:
	var crates := {}
	for id: StringName in Registry.props:
		if game.state.is_builder_weapon(Registry.props[id]) and not Registry.items[Registry.props[id].item].is_skateboard:
			crates[id] = Registry.props[id]
	var weapon: StringName = Registry.props[game.state._random_prop(crates)].item
	game.state._add_item(weapon, place * Town.TABLE, place.basis.get_euler().y + PI / 2.0) # Along the table.
	game._dirty = true
