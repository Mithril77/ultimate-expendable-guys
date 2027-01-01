extends TestSuite

const Phase := MatchState.Phase
const OUTFIT := {hat = &"bucket", upper = &"linen_shirt", lower = &"linen_pants", hair = &"buzz_cut", beard = &"", eyes = &"eyes"}


func _match_with(count: int) -> MatchState:
	var state := MatchState.new()
	for id in range(1, count + 1):
		state.add_player(id, "P%d" % id, OUTFIT)
	return state


## The Testing Room with a bare floor, so there is space to build anywhere.
func _map() -> MapRoot:
	var map: MapRoot = Registry.maps[&"arena"].scene.instantiate()
	map.get_node("Spikes").free()
	return map


func _to_fight(count: int) -> MatchState:
	var state := _match_with(count)
	_start_placing(state)
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	return state


func _start_placing(state: MatchState) -> void:
	state.start_match(Registry.props)
	state.tick(state.rules.roll_seconds + state.rules.pick_seconds + 1.0, Registry.props)


func test_needs_enough_players() -> void:
	check(not _match_with(1).start_match(Registry.props), "one player must not start")
	check(_match_with(2).start_match(Registry.props), "two players should start")


func test_picking_is_first_come_first_served() -> void:
	var state := _match_with(2)
	state.start_match(Registry.props)
	check_equal(state.offers.size(), 2 + state.rules.spare_offers)
	check(not state.pick_prop(1, 0), "still rolling")
	state.tick(state.rules.roll_seconds + 0.01, Registry.props)
	check(state.pick_prop(1, 0), "free offer")
	check(not state.pick_prop(2, 0), "already taken")
	check(not state.pick_prop(1, 1), "only one pick each")
	check(state.pick_prop(2, 1), "another free offer")
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.PLACE)


func test_rarity_ramps_up_over_a_match() -> void:
	var rules := MatchRules.new()
	check_equal(rules.rarity_chances_at(0), rules.rarity_chances)
	var late := rules.rarity_chances_at(rules.rarity_ramp)
	check_equal(late, rules.late_rarity_chances)
	check(late[2] > late[1] and late[1] > late[0], "rare ends up ahead, then uncommon")
	for steps in rules.rarity_ramp + 1:
		var chances := rules.rarity_chances_at(steps)
		check(chances[PropDef.Rarity.EPIC] > 0.0 and chances[PropDef.Rarity.EPIC] < chances[PropDef.Rarity.RARE], "epic stays rarer than rare")
	check_equal(rules.rarity_chances_at(100), late)


func test_team_deathmatch_max_health_grows_each_round() -> void:
	var state := MatchState.new(Registry.modes[&"team_deathmatch"].rules)
	state.round_number = 1
	check_equal(state.max_health(), 100)
	state.round_number = 3
	check_equal(state.max_health(), 150)
	state.add_player(1, "A")
	state.add_player(2, "B")
	state._begin_fight()
	check_equal(state.players[1].health, 150)


func test_rarity_decides_what_is_dealt() -> void:
	var state := MatchState.new()
	state.rules.rarity_chances = [0.0, 1.0, 0.0, 0.0]
	for i in 20:
		check_equal(Registry.props[state._random_prop(Registry.props)].rarity, PropDef.Rarity.UNCOMMON)
	state.rules.rarity_chances = [1.0, 0.0, 0.0, 0.0]
	for i in 20:
		var id := state._random_prop(Registry.props)
		check(Registry.props[id].rarity == PropDef.Rarity.COMMON and id != &"testing_block", "dealt %s" % id)


func test_slow_pickers_still_get_a_prop() -> void:
	var state := _match_with(4)
	_start_placing(state)
	for player: Dictionary in state.players.values():
		check(Registry.props.has(player.prop), "no prop dealt")


func test_fight_starts_early_once_all_have_placed() -> void:
	var state := _match_with(2)
	_start_placing(state)
	for player: Dictionary in state.players.values():
		player.placed = true
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	check_equal(state.living_ids().size(), 2)


func test_several_placement_rounds_before_the_fight() -> void:
	var state := _match_with(2)
	state.rules.placement_rounds = 2
	_start_placing(state)
	state.players[1].prop = &"bat_crate"
	state.players[2].prop = &"box"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a crate")
	for i in 3:
		check(not state.players[2].placed and state.place_prop(2, Vector3i(5 + i, 0, 3), 0, map), "box %d" % i)
	check(not state.place_prop(2, Vector3i(8, 0, 3), 0, map), "only three boxes")
	map.free()
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.round_number, state.placement_round], [Phase.PICK, 1, 2])
	check_equal([state.props.size(), state.items.size(), state.players[2].prop], [4, 1, &""])
	state.tick(100.0, Registry.props)
	state.tick(100.0, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	state._begin_pick(Registry.props)
	check_equal([state.round_number, state.placement_round], [2, 1])


func test_last_player_standing_scores() -> void:
	var state := _to_fight(3)
	state.damage(1, 999)
	state.damage(2, 999)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	check_equal(state.players[3].score, state.rules.win_points)
	check_equal(state.players[1].score, 0)


func test_round_runs_until_everyone_finishes_or_dies() -> void:
	var state := MatchState.new(null, ReachFinishObjective.new())
	for id in [1, 2, 3]:
		state.add_player(id, "P%d" % id, OUTFIT)
	_start_placing(state)
	check(not state.finish(1), "no finishing before the fight")
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	check(state.finish(1), "reaches the finish")
	check(not state.damage(1, 1000), "safe after finishing")
	state.damage(2, 1000)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	state.finish(3)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)


func test_only_someone_elses_hat_is_stolen() -> void:
	var state := _to_fight(2)
	state.players[1].outfit = OUTFIT.merged({hat = &"bucket"}, true)
	state.players[1].hat = &"bucket"
	check_equal(state.stolen_hat(1), &"")
	state.players[1].hat = &"pot"
	check_equal(state.stolen_hat(1), &"pot")
	state.players[1].hat = &""
	check_equal(state.stolen_hat(1), &"")


func test_finish_scoring() -> void:
	var state := MatchState.new(null, ReachFinishObjective.new())
	for id in [1, 2, 3]:
		state.add_player(id, "P%d" % id, OUTFIT)
	_start_placing(state)
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	state.finish(2)
	state.finish(1)
	state.damage(3, 1000, 1)
	state.tick(0.1, Registry.props)
	check_equal(state.players[1].score, state.rules.finish_points + state.rules.kill_points)
	check_equal(state.players[2].score, state.rules.finish_points + state.rules.first_points)
	check_equal(state.players[3].score, 0)
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 1.0, Registry.props)
	state.tick(state.rules.roll_seconds + state.rules.pick_seconds + 1.0, Registry.props)
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	for id in [1, 2, 3]:
		state.finish(id)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	check_equal(state.players[1].score, state.rules.finish_points + state.rules.kill_points)  # Too easy: nothing added.


func test_timeout_scores_nobody() -> void:
	var state := _to_fight(2)
	state.tick(state.rules.fight_seconds + 1.0, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	check_equal(state.players[1].score + state.players[2].score, 0)


func test_match_ends_once_someone_has_enough_points() -> void:
	var state := _to_fight(2)
	state.award(1, &"kill", state.rules.win_score)
	check_equal(state.players[1].earned, [[1, &"kill", state.rules.win_score]])
	state.damage(2, 999)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 1.0, Registry.props)
	check_equal(state.phase, Phase.MATCH_OVER)


func test_a_draw_has_no_winner() -> void:
	var state := _match_with(2)
	check_equal(state.winner(), 0)
	state.award(1, &"kill", 1)
	check_equal(state.winner(), 1)
	state.award(2, &"kill", 1)
	check_equal(state.winner(), 0)


func test_match_ends_after_all_rounds_and_can_restart() -> void:
	var state := _match_with(2)
	state.rules.rounds = 3
	state.start_match(Registry.props)
	for i in state.rules.rounds * 4:
		state.tick(1000.0, Registry.props)
	check_equal(state.phase, Phase.MATCH_OVER)
	check_equal(state.round_number, state.rules.rounds)
	check(state.start_match(Registry.props), "should be able to play again")


func test_match_stops_when_too_few_players_remain() -> void:
	var state := _to_fight(2)
	state.remove_player(2)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.LOBBY)


func test_no_damage_outside_the_fight() -> void:
	var state := _match_with(2)
	state.start_match(Registry.props)
	check(not state.damage(1, 10), "damage must be ignored while placing")


func test_placement_rules() -> void:
	var state := _match_with(2)
	_start_placing(state)
	Registry.props[&"cube"] = PropDef.new()
	Registry.props[&"cube"].scene = Registry.props[&"box"].scene
	state.players[1].prop = &"cube"
	state.players[2].prop = &"cube"
	var map := _map()
	check(not state.place_prop(1, Vector3i(50, 0, 0), 0, map), "outside the map")
	check(not state.place_prop(1, map.protected_cells()[0], 0, map), "on a spawn point")
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "free cell")
	check(not state.place_prop(1, Vector3i(4, 0, 3), 0, map), "only one prop each")
	check(not state.place_prop(2, Vector3i(3, 0, 3), 0, map), "cell already taken")
	map.free()
	Registry.props.erase(&"cube")


func test_walls_only_take_their_gridline() -> void:
	var state := _match_with(4)
	_start_placing(state)
	for id: int in state.players:
		state.players[id].prop = &"wall"
	Registry.props[&"cube"] = PropDef.new()
	Registry.props[&"cube"].scene = Registry.props[&"box"].scene
	state.players[4].prop = &"cube"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "free gridline")
	check(not state.place_prop(2, Vector3i(2, 0, 1), 2, map), "same gridline from the other side")
	check(state.place_prop(2, Vector3i(3, 0, 3), 1, map), "another side of the same tile")
	check(not state.place_prop(3, Vector3i(10, 0, 3), 1, map), "outside the map")
	check(state.place_prop(4, Vector3i(3, 0, 3), 0, map), "a cube beside walls")
	map.free()
	Registry.props.erase(&"cube")


func test_floors_only_take_the_bottom_of_their_tile() -> void:
	var state := _match_with(4)
	_start_placing(state)
	for id in [1, 2, 3]:
		state.players[id].prop = &"floor"
	state.players[4].prop = &"wall"
	var map := _map()
	check(not state.place_prop(1, map.protected_cells()[0], 0, map), "on a spawn point")
	check(not state.place_prop(1, Vector3i(2, 0, 2), 0, map), "in the ground")
	check(not state.place_prop(1, Vector3i(2, 2, 2), 0, map), "in mid-air")
	check(state.place_prop(4, Vector3i(2, 0, 2), 0, map), "a wall")
	check(state.place_prop(1, Vector3i(2, 2, 2), 0, map), "on the wall")
	check(not state.place_prop(2, Vector3i(3, 3, 3), 1, map), "same tile from another cell")
	check(state.place_prop(2, Vector3i(4, 2, 2), 1, map), "beside the first")
	map.free()


func test_ramps_fill_their_tile_and_boxes_a_metre() -> void:
	var state := _match_with(5)
	_start_placing(state)
	state.players[1].prop = &"ramp"
	state.players[2].prop = &"box"
	state.players[3].prop = &"wall"
	state.players[4].prop = &"floor"
	state.players[5].prop = &"box"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 1, map), "free tile")
	check(not state.place_prop(2, Vector3i(5, 1, 5), 0, map), "a box in the ramp's tile")
	check(state.place_prop(2, Vector3i(3, 0, 5), 0, map), "a box beside the ramp")
	check(not state.place_prop(5, Vector3i(3, 0, 5), 0, map), "a box in a box")
	check(state.place_prop(5, Vector3i(3, 1, 5), 0, map), "a box on a box")
	check(state.place_prop(3, Vector3i(2, 0, 2), 0, map), "a wall beside the ramp")
	check(state.place_prop(4, Vector3i(2, 2, 2), 0, map), "a floor above the ramp")
	map.free()


func test_traps_go_on_walls_and_ceilings() -> void:
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	var trap: PropDef = Registry.props[&"fire_trap"]
	var cell := Vector3i(0, 1, 0)
	check(state.sides_for(trap, cell, map).is_empty(), "nothing to hold it in mid-air")
	# A wall behind the cell and a floor over it.
	state.props.append({uid = 901, id = &"wall", cell = cell, rot = 0, owner = 1, health = 1})
	state.props.append({uid = 902, id = &"floor", cell = Vector3i(0, 2, 0), rot = 0, owner = 1, health = 1})
	state._joined = {901: [], 902: []}
	var ceiling := Grid.SIDES.find(Vector3i.DOWN) * 4
	var wall := Grid.SIDES.find(Vector3i.BACK) * 4
	check_equal(state.sides_for(trap, cell, map), [ceiling, wall] as Array[int])
	for rot: int in [ceiling, wall]:
		check(state.can_place(trap, cell, rot, map), "rot %d" % rot)
		check(state.is_held(trap, cell, rot, map), "falls with what it is on, rot %d" % rot)
	check(state.can_place(trap, cell + Vector3i.FORWARD, Grid.SIDES.find(Vector3i.FORWARD) * 4, map), "the other side of the wall")
	check(not state.can_place(trap, cell, 0, map), "no floor there")
	check(not state.can_place(Registry.props[&"spikes"], cell, wall, map), "others still need a floor")
	state.players[1].prop = &"fire_trap"
	check(state.place_prop(1, cell, wall, map) and state.props[-1].rot == wall, "placed on the wall")
	map.free()


func test_rubble_needs_a_flat_surface() -> void:
	var state := _match_with(7)
	_start_placing(state)
	var picks: Array[StringName] = [&"ramp", &"floor", &"box", &"wall", &"rubble", &"rubble", &"wall"]
	for id: int in state.players:
		state.players[id].prop = picks[id - 1]
	var map := _map()
	state.place_prop(1, Vector3i(2, 0, 2), 0, map)
	state.place_prop(7, Vector3i(-4, 0, 2), 0, map) # Holds up the floor.
	state.place_prop(2, Vector3i(-4, 2, 2), 0, map)
	state.place_prop(3, Vector3i(9, 0, 4), 0, map)
	state.place_prop(4, Vector3i(-4, 0, -4), 0, map)
	var rubble: PropDef = Registry.props[&"rubble"]
	for good: Vector3i in [Vector3i(9, 0, 6), Vector3i(-7, 4, 5), Vector3i(9, 1, 4)]:
		check(state.can_place(rubble, good, 0, map), "ground, floor and box: %s" % good)
	for bad: Vector3i in [Vector3i(9, 1, 6), Vector3i(5, 4, 4), Vector3i(-7, 4, -8), Vector3i(9, 0, 4)]:
		check(not state.can_place(rubble, bad, 0, map), "air, ramp, wall top, on a box's spot: %s" % bad)
	map.free()


func test_snapshot_round_trip() -> void:
	var state := _to_fight(3)
	var copy := MatchState.new()
	copy.from_dict(bytes_to_var(var_to_bytes(state.to_dict())))
	check_equal(copy.to_dict(), state.to_dict())


func _fighter_with(slots: Array) -> MatchState:
	var state := _to_fight(2)
	state.items = [{uid = 900, id = &"bat", at = Vector3.ZERO, yaw = 0.0}]
	state.players[1].slots = slots
	return state


func test_skateboard_is_ridden_from_the_hand_only() -> void:
	var state := _fighter_with([&"skateboard", &"bat"])
	check(state.attack_of(1, false) != null and state.attack_of(1, true) == null, "it can be swung, but only one way")
	check(state.toggle_skating(1) and state.is_skating(1), "on")
	check(state.attack_of(1, false) == null, "nobody swings what they stand on")
	check(state.toggle_skating(1) and not state.is_skating(1), "off")
	state.toggle_skating(1)
	state.swap_to(1, 1, Vector3.ZERO)
	check(not state.is_skating(1) and not state.toggle_skating(1), "put away")
	state.swap_to(1, 0, Vector3.ZERO)
	state.drop_held(1, Vector3.ZERO)
	check(not state.is_skating(1), "dropped")


func test_pick_up_fills_the_hand_then_the_back_then_replaces() -> void:
	var state := _fighter_with([&"", &""])
	check(state.pick_up(1, 900, Vector3.ZERO), "an item lying there")
	check_equal(state.players[1].slots, [&"bat", &""])
	check(not state.pick_up(2, 900, Vector3.ZERO), "already taken")
	state = _fighter_with([&"bat", &""])
	state.pick_up(1, 900, Vector3.ZERO)
	check_equal(state.players[1].slots, [&"bat", &"bat"])
	check(state.items.is_empty(), "nothing dropped while a slot was free")
	state = _fighter_with([&"bat", &"bat"])
	state.pick_up(1, 900, Vector3.ONE)
	check_equal(state.items.map(func(item: Dictionary) -> Vector3: return item.at), [Vector3(1, 2, 1)])


func test_a_crossbow_has_four_shots() -> void:
	var state := _fighter_with([&"crossbow", &"bat"])
	check_equal([state.ammo_of(1), state.max_ammo_of(state.held_item(1))], [4, 4])
	check(state.shoot(1) and state.shoot(1) and state.shoot(1), "loaded")
	check_equal(state.players[1].slots, [&"crossbow", &"bat"])
	check_equal(state.ammo_of(1), 1)
	state.drop_all(1, Vector3.ZERO)
	var dropped := state.items.find_custom(func(item: Dictionary) -> bool: return item.id == &"crossbow")
	state.pick_up(1, state.items[dropped].uid, Vector3.ZERO)
	state.players[1].slots[1] = &"bat"
	check(state.shoot(1), "one left after dropping it")
	check_equal(state.players[1].slots, [&"crossbow", &"bat"])
	check_equal(state.ammo_of(1), 0)
	check(not state.shoot(1), "nothing left to shoot")
	check(state.attack_of(1, false) == null, "empty ammo weapon does nothing")
	check(state.reload(1) and state.ammo_of(1) == 4, "an empty weapon reloads to full")


func test_ammo_weapons_reload_without_limit() -> void:
	var state := _fighter_with([&"flintlock", &"slingshot"])
	check_equal([state.ammo_of(1), state.max_ammo_of(state.held_item(1))], [1, 1])
	check(not state.can_reload(1), "already full")
	check(state.shoot(1) and state.ammo_of(1) == 0, "flintlock fires its single round")
	check(state.can_reload(1) and state.reload(1), "reloads back to max ammo")
	check_equal(state.ammo_of(1), 1)
	check(state.shoot(1) and state.reload(1), "can reload any number of times")
	check_equal(state.ammo_of(1), 1)


func test_only_what_is_loaded_can_be_charged() -> void:
	var state := _fighter_with([&"longbow", &"hockey_stick"])
	check_equal(state.charge_of(1), state.attack_of(1, false))
	check(state.shoot(1) and state.charge_of(1) == null, "no arrow, nothing to draw")
	check(state.reload(1) and state.charge_of(1) != null, "drawn again once reloaded")
	state.players[1].active = 1
	check_equal(state.charge_of(1), state.attack_of(1, true))


func test_three_darts_and_then_nothing() -> void:
	var state := _fighter_with([&"darts", &"bat"])
	check(state.shoot(1) and state.shoot(1), "two gone")
	check_equal(state.players[1].slots, [&"darts", &"bat"])
	check(state.shoot(1), "the last one")
	check_equal(state.players[1].slots, [&"", &"bat"])
	check(not state.shoot(1), "none left")


func test_small_props_go_on_walls() -> void:
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	var board: PropDef = Registry.props[&"dartboard"]
	state.props.append({uid = 901, id = &"wall", cell = Vector3i(0, 1, 0), rot = 0, owner = 1, health = 1})
	state._joined = {901: []}
	var out := Grid.SIDES.find(Vector3i.BACK) * 4
	var cell := Vector3i(1, 2, 0)
	check_equal(state.sides_for(board, cell, map), [out] as Array[int])
	state.players[1].prop = &"dartboard"
	check(state.place_prop(1, cell, out, map), "on the wall")
	check(state.items[-1].at.is_equal_approx(Vector3(1.5, 2.5, 0.09)) and state.is_on_prop(state.items[-1]), "darts in the board")
	check(not state.can_place(board, cell, out, map), "taken")
	check(state.can_place(board, cell + Vector3i.RIGHT, out, map), "right beside it")
	map.free()


func test_swapping_drops_what_does_not_fit_on_the_back() -> void:
	var state := _fighter_with([&"bat", &""])
	check(state.swap_to(1, 1, Vector3.ZERO), "swap")
	check(state.held_item(1) == null and state.players[1].slots[0] == &"bat", "unarmed, bat on the back")
	state.swap_to(1, 0, Vector3.ZERO)
	var bat: ItemDef = Registry.items[&"bat"]
	bat.fits_on_back = false
	state.swap_to(1, 1, Vector3.ZERO)
	check_equal(state.players[1].slots, [&"", &""])
	check_equal(state.items.size(), 2)
	bat.fits_on_back = true


func test_dropping_what_is_in_hand() -> void:
	var state := _fighter_with([&"bat", &""])
	check(state.drop_held(1, Vector3.ZERO), "drop it")
	check_equal([state.players[1].slots, state.items[-1].id], [[&"", &""], &"bat"])
	check(state.items[-1].has("turn"), "it tumbles")
	check(not state.drop_held(1, Vector3.ZERO), "nothing left to drop")


func test_a_thrown_knife_can_be_picked_up_again() -> void:
	var state := _fighter_with([&"throwing_knife", &""])
	check(state.throw_item(1, Vector3.ONE, Vector3.UP), "throw it")
	check_equal(state.players[1].slots, [&"", &""])
	check(state.items[-1].has("push"), "it flies")
	check(state.pick_up(2, state.items[-1].uid, Vector3.ZERO), "pick it up")
	check_equal(state.held_item(2).id, &"throwing_knife")


func test_items_return_each_round() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"bat_crate"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a crate")
	check(not state.can_place(Registry.props[&"box"], Vector3i(3, 1, 3), 0, map), "a box on top of the bat")
	map.free()
	state._begin_fight()
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state._begin_pick(Registry.props)
	check_equal(state.items.size(), 1)
	check_equal(state.players[1].slots, [&"", &""])


func test_a_chest_carried_to_the_finish_is_kept() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"loot_chest"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a chest")
	map.free()
	state._begin_fight()
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state.swap_to(1, 1, Vector3.ZERO)
	check_equal([state.items.size(), state.players[1].slots], [1, [&"", &""]]) # It doesn't fit on the back.
	check(state.items[0].has("turn"), "a dropped chest tumbles")
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	check(state.throw_item(1, Vector3.ONE, Vector3.UP), "throw it")
	check_equal([state.items[0].push, state.items[0].from], [Vector3.UP, state.props[0].uid])
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state._begin_pick(Registry.props) # Nobody finished with it.
	check_equal(state.items.size(), 1)
	state._begin_fight()
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state.swap_to(1, 1, Vector3.ZERO)
	state.pick_up(2, state.items[0].uid, Vector3.ZERO)
	state.finish(2)
	check_equal(state.players[2].looted, &"loot_chest")
	state._begin_pick(Registry.props)
	check_equal([state.items.size(), state.players[2].looted], [0, &""])


func test_swing_only_reaches_the_arc_in_front() -> void:
	var bat: AttackDef = Registry.items[&"bat"].light
	check(bat.reaches(Transform3D.IDENTITY, Vector3(1, 0, -1.5)), "in front, to the side")
	check(not bat.reaches(Transform3D.IDENTITY, Vector3(0, 0, 1.5)), "behind")
	check(not bat.reaches(Transform3D.IDENTITY, Vector3(0, 0, -3)), "too far")
	check(not bat.reaches(Transform3D.IDENTITY, Vector3(0, 2, -1)), "too high")

	var chest := Transform3D(Basis.IDENTITY, Vector3(0, 1.1, 0))
	var high_target := Vector3(0, 2.0, -1.8)
	check(not bat.reaches(chest, high_target, 0.4, 1.8), "level swing misses target on a 2 m ledge")
	var pitched_up := Transform3D(Basis(Vector3.RIGHT, deg_to_rad(40.0)), Vector3(0, 1.1, 0))
	check(bat.reaches(pitched_up, high_target, 0.4, 1.8), "looking up hits target on a 2 m ledge")

	var punch: AttackDef = MatchState.UNARMED.light
	var edge := Vector3(0.85, 0, -0.85) # 45 deg off center: outside 35 deg half-arc, inside with 0.4 m body radius.
	check(not punch.reaches(chest, edge, 0.0, 1.8), "point outside narrow punch arc misses")
	check(punch.reaches(chest, edge, 0.4, 1.8), "body width catches glancing punch")
	check(not punch.reaches(chest, Vector3(-0.7, 0, 0.7), 0.4, 1.8), "body width still does not hit behind left")

	var spin: AttackDef = Registry.items[&"greatsword"].heavy
	check(spin.reaches(chest, Vector3(0, 0, 1.8), 0.4, 1.8), "360 spin hits behind")


func test_the_dead_drop_everything_and_killers_score() -> void:
	var state := _fighter_with([&"bat", &"bat"])
	state.items.clear()
	state.damage(1, state.rules.max_health, 2)
	state.drop_all(1, Vector3.ONE)
	check_equal(state.items.map(func(item: Dictionary) -> Vector3: return item.at), [Vector3(1, 2, 1), Vector3(1, 2, 1)])
	check_equal(state.players[1].slots, [&"", &""])
	check_equal(state.players[2].kills, 1)
	check(state.pick_up(2, state.items[0].uid, Vector3.ZERO), "someone else takes one")
	check(state.attack_of(1, false) == MatchState.UNARMED.light, "empty hands punch")


func test_what_kills_decides_the_death() -> void:
	var state := _fighter_with([&"", &""])
	state.damage(1, 1, 0, MatchState.Death.DISMEMBERED)
	check_equal(state.players[1].death, MatchState.Death.NORMAL)
	state.damage(1, 999, 0, MatchState.Death.DISMEMBERED)
	check_equal(state.players[1].death, MatchState.Death.DISMEMBERED)


func test_hats_are_worn_thrown_and_never_go_on_the_back() -> void:
	var state := _fighter_with([&"bat", &""])
	state.players[1].hat = &""
	state.items = [{uid = 901, id = &"bucket", at = Vector3.ZERO, yaw = 0.0, turn = Quaternion.IDENTITY, push = Vector3.ZERO}]
	check(not state.wear_hat(1), "a bat is not a hat")
	state.pick_up(1, 901, Vector3.ZERO)
	check(state.held_item(1) == Registry.items[&"bucket"], "the hat goes in hand, the bat on the back")
	check(state.wear_hat(1), "onto a bare head")
	check_equal([state.players[1].hat, state.held_item(1)], [&"bucket", null])
	state.players[1].slots = [&"bat", &"bucket"]
	state.wear_hat(1)
	check_equal([state.players[1].hat, state.players[1].slots], [&"bucket", [&"bat", &"bucket"]])
	state.swap_to(1, 0, Vector3.ZERO)
	check_equal(state.items.size(), 1)
	check(state.items[0].has("turn"), "swapping away drops the hat, tumbling")
	state.players[1].slots = [&"bucket", &""]
	check(state.throw_item(1, Vector3.ONE, Vector3.UP), "throw")
	check_equal([state.items[1].at, state.items[1].push, state.held_item(1)], [Vector3.ONE, Vector3.UP, null])
	state.lose_hat(1, Vector3.ZERO, Vector3.UP)
	check_equal([state.items.size(), state.players[1].hat], [3, &""])
	state._begin_pick(Registry.props)
	check_equal([state.items.size(), state.players[1].hat], [0, OUTFIT.hat])


func test_whole_costumes_leave_no_room_for_a_hat() -> void:
	var outfit := Outfit.shown(OUTFIT.merged({upper = &"hot_dog", lower = &"kilt", hat = &"pot"}, true))
	check_equal([outfit.upper, outfit.lower, outfit.hat], [&"hot_dog", &"", &""])
	var state := _fighter_with([&"bucket", &""])
	state.players[1].outfit = outfit
	state.players[1].hat = &""
	check(not state.wear_hat(1), "the costume covers the head")
	check_equal([state.players[1].hat, state.players[1].slots[0]], [&"", &"bucket"])


func test_bodies_are_carried_like_chests() -> void:
	var state := _fighter_with([&"bat", &""])
	state.items.clear()
	check(state.carry_body(1, Vector3.ZERO), "pick up")
	check_equal(state.players[1].slots, [&"bat", MatchState.BODY]) # The bat goes on the back.
	check(state.attack_of(1, false) == null, "no attacking meanwhile")
	state.swap_to(1, 0, Vector3.ZERO)
	check(not state.is_carrying_body(1) and state.items.is_empty(), "swapping drops the body, which is no item")
	state.players[1].slots = [&"bat", &"bat"]
	state.carry_body(1, Vector3.ZERO)
	check_equal([state.players[1].slots, state.items.size()], [[MatchState.BODY, &"bat"], 1])


func test_the_dead_finish_for_fewer_points() -> void:
	var state := _to_fight(2)
	state.objective = ReachFinishObjective.new()
	state.damage(2, state.rules.max_health)
	check(state.finish(2), "a body at the finish")
	check(not state.finish(2), "only once")
	check(state.finish(1), "a living player after it")
	state.objective.award_points(state)
	check_equal(state.players[2].score, state.rules.post_mortem_points)
	check_equal(state.players[1].score, state.rules.finish_points + state.rules.first_points)
	state.add_player(3, "Late", OUTFIT)
	check(not state.finish(3), "someone who only just joined")


func test_cloud_turrets_can_be_bridged() -> void:
	var state := MatchState.new()
	var map: MapRoot = Registry.maps[&"cloud_turrets"].scene.instantiate()
	for z in [-8, -4, 2, 8]: # Beside the keep's stub, then against the piers and the start.
		check(state.can_place(Registry.props[&"floor"], Vector3i(0, 0, z), 0, map), "floor in the gap at %d" % z)
	check(state.can_place(Registry.props[&"rubble"], Vector3i(1, 0, 21), 0, map), "rubble on the bridge")
	check(not state.can_place(Registry.props[&"rubble"], Vector3i(1, 0, 9), 0, map), "rubble on thin air")
	check(not state.can_place(Registry.props[&"box"], Vector3i(1, -2, 30), 0, map), "box inside a turret")
	check(not state.can_place(Registry.props[&"floor"], Vector3i(0, -2, 14), 0, map), "floor inside a turret")
	for in_deck: Vector3i in [Vector3i(0, 0, 0), Vector3i(0, 0, 10), Vector3i(-2, 0, 14)]:
		check(not state.can_place(Registry.props[&"floor"], in_deck, 0, map), "floor in the map's own floor: %s" % in_deck)
	for in_air: Vector3i in [Vector3i(-4, 0, 0), Vector3i(0, 4, 2)]:
		check(not state.can_place(Registry.props[&"floor"], in_air, 0, map), "floor touching nothing: %s" % in_air)
	check(not state.can_place(Registry.props[&"wall"], Vector3i(0, 4, 2), 0, map), "wall touching nothing")
	check(state.can_place(Registry.props[&"spikes"], Vector3i(0, 0, 0), 0, map), "spikes on the bridge")
	# Beside the pier, a ramp has to meet it with its low end.
	for rot in 4:
		check_equal(state.can_place(Registry.props[&"ramp"], Vector3i(0, 0, 2), rot, map), rot == 2)
	map.free()


func test_cloud_turrets_decks_are_on_the_tile_grid() -> void:
	var map: Node3D = Registry.maps[&"cloud_turrets"].scene.instantiate()
	for paving: Node3D in map.find_children("Paving*", "", true, false):
		var at: Vector3 = (paving.get_parent() as Node3D).transform * paving.position
		var tile := Vector3((floorf(at.x / 4.0) + 0.5) * 4.0, roundf(at.y / 4.0) * 4.0, (floorf(at.z / 4.0) + 0.5) * 4.0)
		check(at.is_equal_approx(tile), "%s is off the grid at %s" % [paving.get_parent().name, at])
	map.free()


func test_small_props_fit_on_the_farmhouse_furniture() -> void:
	var state := MatchState.new()
	var map: MapRoot = Registry.maps[&"farm"].scene.instantiate()
	for x in 3:
		check(state.can_place(Registry.props[&"rubble"], Vector3i(-6 + x, 1, -25), 0, map), "on the table at %d" % x)
		check(state.can_place(Registry.props[&"rubble"], Vector3i(2 + x, 2, -28), 0, map), "on the mantelpiece at %d" % x)
	map.free()


func test_broken_props_take_down_what_they_hold_up_until_next_round() -> void:
	var state := _match_with(7)
	_start_placing(state)
	var map := _map()
	# A wall with a wall on it, a floor on that and another beside it; a wall beside them; a wall further off with a box on it.
	var spots := [[&"wall", Vector3i(2, 0, 2)], [&"wall", Vector3i(2, 2, 2)], [&"floor", Vector3i(2, 4, 2)],
		[&"wall", Vector3i(4, 0, 2)], [&"wall", Vector3i(-4, 0, 2)], [&"box", Vector3i(-7, 4, 4)], [&"floor", Vector3i(4, 4, 2)]]
	for i in spots.size():
		state.players[i + 1].prop = spots[i][0]
		check(state.place_prop(i + 1, spots[i][1], 0, map), "place %d" % i)
	var uids := state.props.map(func(placed: Dictionary) -> int: return placed.uid)
	var standing := func() -> Array: return state.props.map(func(placed: Dictionary) -> bool: return placed.health > 0)
	check(not state.damage_prop(uids[0], 10), "nothing breaks before the fight")
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	check(state.damage_prop(uids[0], 10) and state.props[0].health == Registry.props[&"wall"].health - 10, "takes damage")
	state.damage_prop(uids[0], 9999)
	check_equal(standing.call(), [false, false, false, true, true, true, false])
	check(not state.damage_prop(uids[0], 10), "already broken")
	state.damage_prop(uids[4], 9999)
	check_equal(standing.call(), [false, false, false, true, false, false, false])
	state._begin_pick(Registry.props)
	check(standing.call().all(func(whole: bool) -> bool: return whole), "back next round")
	map.free()


func test_the_magic_floor_floats_and_holds_others_up() -> void:
	var state := _match_with(3)
	_start_placing(state)
	var spots := [[&"magic_floor", Vector3i(2, 4, 2)], [&"wall", Vector3i(2, 4, 2)], [&"floor", Vector3i(4, 4, 2)]]
	var map := _map()
	for i: int in [1, 2]:
		check(not state.can_place(Registry.props[spots[i][0]], spots[i][1], 0, map), "%s in mid-air" % spots[i][0])
	for i in spots.size():
		state.players[i + 1].prop = spots[i][0]
		check(state.place_prop(i + 1, spots[i][1], 0, map), "place %s" % spots[i][0])
	var uids := state.props.map(func(placed: Dictionary) -> int: return placed.uid)
	var standing := func() -> Array: return state.props.map(func(placed: Dictionary) -> bool: return placed.health > 0)
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	state.damage_prop(uids[1], 9999)
	check_equal(standing.call(), [true, false, true])
	state.damage_prop(uids[0], 9999)
	check_equal(standing.call(), [false, false, false])
	map.free()


func test_nothing_goes_where_the_balloon_is() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"balloon_floor"
	state.players[2].prop = &"box"
	var map := _map()
	var box: PropDef = Registry.props[&"box"]
	check(state.place_prop(1, Vector3i(2, 4, 2), 0, map), "in mid-air")
	for y in 6:
		check(not state.can_place(box, Vector3i(5, 8 + y, 6), 0, map), "in the middle at %d" % y)
	check(state.place_prop(2, Vector3i(4, 8, 4), 0, map), "in the corner")
	check(not state.can_place(Registry.props[&"floor"], Vector3i(2, 6, 2), 0, map), "a floor through the rope")
	state.props.remove_at(0)
	check(state.can_place(Registry.props[&"balloon_floor"], Vector3i(2, 4, 2), 0, map), "round the box")
	state.props[0].cell = Vector3i(5, 10, 6)
	check(not state.can_place(Registry.props[&"balloon_floor"], Vector3i(2, 4, 2), 0, map), "where a box is")
	map.free()


func test_slabs_cover_cells_and_nothing_passes_through_them() -> void:
	var state := _match_with(5)
	_start_placing(state)
	var picks: Array[StringName] = [&"wall", &"narrow_floor", &"stone_narrow_floor", &"angel", &"saw"]
	for id: int in state.players:
		state.players[id].prop = picks[id - 1]
	var map := _map()
	check(state.place_prop(1, Vector3i(2, 0, 2), 0, map), "a wall to lean on")
	check(state.place_prop(2, Vector3i(2, 1, 2), 0, map), "a slab halfway up it")
	check(not state.can_place(Registry.props[&"stone_narrow_floor"], Vector3i(2, 1, 3), 0, map), "on the slab's far half")
	check(state.can_place(Registry.props[&"stone_narrow_floor"], Vector3i(3, 1, 2), 0, map), "beside it")
	check(not state.can_place(Registry.props[&"ramp"], Vector3i(2, 0, 2), 0, map), "a ramp through the slab")
	check(state.can_place(Registry.props[&"box"], Vector3i(4, 2, 4), 0, map), "a box on the slab")
	check(state.place_prop(4, Vector3i(9, 0, 9), 0, map), "a statue")
	check(not state.can_place(Registry.props[&"box"], Vector3i(9, 1, 9), 0, map), "in the statue's upper half")
	check(state.place_prop(5, Vector3i(-8, 0, -3), 0, map), "a saw")
	check(not state.can_place(Registry.props[&"box"], Vector3i(-8, 0, 4), 0, map), "at the far end of its track")
	map.free()


func test_bombs_burn_from_the_first_pick_up() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"bomb"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a bomb")
	map.free()
	state._begin_fight()
	check(state.burn_fuses(60.0).is_empty(), "not lit yet")
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	check(state.burn_fuses(3.0).is_empty(), "still burning")
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "thrown")
	check_equal([state.players[1].bomb, state.items[0].by], [{}, 1])
	state.pick_up(2, state.items[0].uid, Vector3.ZERO)
	check_equal(state.burn_fuses(2.1), [{id = &"bomb", by = 2, holder = 2}] as Array[Dictionary])
	check_equal([state.players[2].slots, state.items.size()], [[&"", &""], 0])
	state._begin_pick(Registry.props)
	check_equal(state.items.size(), 1) # Back, and not lit.
	check(not state.items[0].has("fuse"), "a fresh fuse")


func test_only_thrown_bombs_go_off_on_contact() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"bomb"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a bomb")
	map.free()
	state._begin_fight()
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state.drop_all(1, Vector3.ZERO)
	check(state.detonate(state.items[0].uid, Vector3.ZERO).is_empty(), "dropped, not thrown")
	state.pick_up(2, state.items[0].uid, Vector3.ZERO)
	check(state.throw_item(2, Vector3.UP, Vector3.FORWARD), "thrown")
	check_equal(state.detonate(state.items[0].uid, Vector3.ONE), {id = &"bomb", by = 2, at = Vector3.ONE})
	check(state.items.is_empty(), "gone off")


func test_burning_hurts_for_a_while_and_starts_over() -> void:
	var state := _to_fight(2)
	var burnt := func(seconds: float) -> int:
		var total := 0
		for i in roundi(seconds * 10.0):
			for event in state.run_statuses(0.1):
				total += event.amount
				if event.amount > 0:
					check_equal([event.player, event.by, event.death], [1, 2, MatchState.Death.BURNED])
		return total
	check(state.give_status(state.players[1], &"burning", 2), "on fire")
	check_equal(burnt.call(2.05), 20)
	state.give_status(state.players[1], &"burning", 2)
	check_equal(burnt.call(5.0), 30)
	check(state.players[1].statuses.is_empty(), "burnt out")
	state.give_status(state.players[1], &"burning", 2)
	state.damage(1, 9999, 2)
	check(state.players[1].statuses.is_empty() and not state.give_status(state.players[1], &"burning", 2), "not when dead")


func test_statuses_heal_soften_and_blow_up() -> void:
	var state := _to_fight(2)
	var me: Dictionary = state.players[1]
	state.damage(1, 20)
	state.give_status(me, &"healing")
	state.run_statuses(1.1)
	check_equal(me.health, 85)
	for i in 10:
		state.run_statuses(1.0)
	check_equal([me.health, me.statuses], [100, {}])
	state.give_status(me, &"ironskin")
	state.damage(1, 50)
	check_equal(me.health, 75)
	state.give_status(me, &"explosive", 1)
	check(state.run_statuses(4.0).is_empty(), "not yet")
	check_equal(state.run_statuses(1.5), [{player = 1, amount = 0, by = 1, death = MatchState.Death.NORMAL, blast = &"bomb"}] as Array[Dictionary])


func test_drinking_uses_up_the_potion() -> void:
	var state := _fighter_with([&"mystery_potion", &"bat"])
	check(state.drink(1) in Registry.items[&"mystery_potion"].drinks, "gives one of its statuses")
	check_equal(state.players[1].slots, [&"", &"bat"])
	check_equal(state.drink(1), &"")
	for id: StringName in Registry.items[&"mystery_potion"].drinks:
		check(Registry.statuses.has(id), "%s exists" % id)


func test_thrown_potions_break() -> void:
	var state := _fighter_with([&"poison_potion", &""])
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "thrown")
	check_equal(state.players[1].slots, [&"", &""])
	check_equal(state.detonate(state.items[-1].uid, Vector3.ONE), {id = &"poison_potion", by = 1, at = Vector3.ONE})
	check(state.items.all(func(item: Dictionary) -> bool: return item.id != &"poison_potion"), "gone")


func test_grenades_are_lit_by_the_throw() -> void:
	var state := _fighter_with([&"grenade", &""])
	check(state.burn_fuses(60.0).is_empty(), "not lit in hand")
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "thrown")
	var uid: int = state.items[-1].uid
	check(not state.pick_up(1, uid, Vector3.ZERO), "too late to pick it up")
	check(state.detonate(uid, Vector3.ZERO).is_empty(), "bounces instead of going off")
	check_equal(state.burn_fuses(60.0), [{id = &"grenade", by = 1, at = Vector3.UP}] as Array[Dictionary])
	check_equal(state.players[1].slots, [&"", &""])


func test_c4_goes_off_in_the_hand_or_by_its_trigger() -> void:
	var state := _fighter_with([&"c4", &""])
	check_equal(state.blow_up(1), {id = &"c4", by = 1, holder = 1})
	check_equal(state.players[1].slots, [&"", &""])
	state = _fighter_with([&"c4", &""])
	check(state.throw_brick(1, Vector3.UP, Vector3.FORWARD), "thrown")
	check_equal(state.players[1].slots, [&"c4_trigger", &""])
	check(not state.throw_brick(1, Vector3.UP, Vector3.FORWARD), "only one brick")
	check(not state.pick_up(1, state.items[-1].uid, Vector3.ZERO), "nobody can pick it up")
	state.drop_held(1, Vector3.ZERO)
	check(state.pick_up(1, state.items[-1].uid, Vector3.ZERO), "the trigger still can be")
	check_equal(state.blow_up(1), {id = &"c4", by = 1, at = Vector3.UP})
	check_equal(state.players[1].slots, [&"", &""])
	check(state.items.all(func(item: Dictionary) -> bool: return item.id != &"c4"), "gone")


func test_pigs_are_carried_thrown_and_scored() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"pig"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a pig")
	map.free()
	state._begin_fight()
	check(state.items[0].has("turn"), "walks off")
	check(state.hurt_pig(state.items[0].pig, 40, true), "hurt")
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	check(state.rest_pig(state.players[1].pig, 60.0), "comes round")
	check_equal([state.players[1].slots[0], state.players[1].pig], [&"pig", {health = 60, out = 0.0, statuses = {}}])
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "thrown")
	check_equal([state.players[1].pig, state.items[0].pig], [{}, {health = 60, out = state.rules.knockout_seconds, statuses = {}}])
	state.pick_up(2, state.items[0].uid, Vector3.ZERO)
	state.finish(2)
	check_equal([state.players[2].slots, state.items.size()], [[&"", &""], 0])
	ReachFinishObjective.new().award_points(state)
	check_equal(state.players[2].score, state.rules.finish_points + state.rules.first_points + state.rules.pig_points)
	state._begin_pick(Registry.props)
	check_equal([state.items[0].pig.health, state.players[2].brought], [100, &""])
	state._begin_fight()
	state.hurt_pig(state.items[0].pig, 100, false, MatchState.Death.BURNED)
	check(state.items[0].pig.burned and not state.items[0].pig.has("cut"), "charred by fire")
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state.finish(1)
	check(state.players[1].brought == &"", "a dead pig is worth nothing")


func test_rats_come_out_of_their_box_every_round() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"rat_box"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a rat box")
	map.free()
	check(state.items.is_empty(), "nobody is out yet")
	state._begin_fight()
	check_equal(state.items.map(func(item: Dictionary) -> Array: return [item.id, item.owner, item.has("turn")]), [[&"rat", 1, true], [&"rat", 1, true]])
	check(not state.pick_up(2, state.items[0].uid, Vector3.ZERO), "nobody can carry a rat")
	state.hurt_pig(state.items[0].pig, 1000)
	state._begin_pick(Registry.props)
	check(state.items.is_empty(), "gone after the round")
	state._begin_fight()
	check_equal(state.items.map(func(item: Dictionary) -> int: return item.pig.health), [Registry.items[&"rat"].animal_health, Registry.items[&"rat"].animal_health])


func test_a_skeleton_comes_out_of_its_box() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"box_of_bones"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a box of bones")
	map.free()
	state._begin_fight()
	check_equal(state.items.map(func(item: Dictionary) -> Array: return [item.id, item.owner, item.pig.health]), [[&"skeleton", 1, 60]])
	check(is_equal_approx(state.items[0].at.y, 0.03 + MatchState.PIG_MIDDLE), "on its feet")
	var punch: AttackDef = Registry.items[&"skeleton"].enemy.bite
	check_equal([punch.damage, punch.knockout_chance], [MatchState.UNARMED.light.damage, MatchState.UNARMED.light.knockout_chance])


func test_a_graveyard_goes_on_the_ground_or_over_a_floor() -> void:
	var state := _match_with(4)
	_start_placing(state)
	var map := _map()
	var graveyard: PropDef = Registry.props[&"haunted_graveyard"]
	check(state.can_place(graveyard, Vector3i(3, 0, 3), 0, map), "on the ground")
	var at := Vector3i(-10, 2, 2)
	check(state.can_place(graveyard, at, 0, map), "as a floor")
	state.players[1].prop = &"floor"
	check(state.place_prop(1, at, 0, map), "a floor")
	check(not state.can_place(Registry.props[&"stone_floor"], at, 0, map), "other floors don't cover it")
	check(state.can_place(Registry.props[&"ice_floor"], at, 0, map), "but ice does")
	var stone := Vector3i((graveyard.transform_at(at, 0) * Vector3(-1.5, 0.5, 1.5)).floor())
	state.players[2].prop = &"box"
	check(state.place_prop(2, stone, 0, map), "a box on it")
	check(not state.can_place(graveyard, at, 0, map), "a tombstone would be in the box")
	state.props.pop_back()
	state.players[3].prop = &"haunted_graveyard"
	check(state.place_prop(3, at, 0, map), "over the floor")
	check(not state.can_place(graveyard, at, 0, map), "but not over another")
	check(not state.can_place(Registry.props[&"floor"], at, 0, map), "and nothing under it")
	check(not state.can_place(Registry.props[&"box"], stone, 0, map), "nor in a tombstone")
	map.free()
	state._begin_fight()
	check_equal(state.items.map(func(item: Dictionary) -> StringName: return item.id), [&"skeleton", &"skeleton", &"skeleton"])


func test_only_dead_wolves_can_be_picked_up() -> void:
	var state := _to_fight(2)
	var map := MapRoot.new()
	state._put_up(&"wolf_pack", Vector3i(3, 0, 3), 0, 2, map)
	map.free()
	check_equal(state.items.map(func(item: Dictionary) -> StringName: return item.id), [&"wolf", &"wolf", &"wolf"])
	var wolf: Dictionary = state.items[0]
	check(wolf.has("den"), "circles the carcass")
	check(not state.pick_up(1, wolf.uid, Vector3.ZERO), "alive")
	state.hurt_pig(wolf.pig, 1, true)
	check(not state.pick_up(1, wolf.uid, Vector3.ZERO), "knocked out")
	state.hurt_pig(wolf.pig, 1000)
	check(state.pick_up(1, wolf.uid, Vector3.ZERO), "dead")
	check(state.throw_item(1, Vector3.ZERO, Vector3.FORWARD, 0.0), "thrown")
	check_equal([state.items[-1].id, state.items[-1].pig.health], [&"wolf", 0])
	state.add_enemy(&"rat", Vector3.ZERO, 0.0, 0)
	state.hurt_pig(state.items[-1].pig, 1000)
	check(not state.pick_up(1, state.items[-1].uid, Vector3.ZERO), "nobody wants a rat")


func test_an_infection_never_ends_and_makes_zombies() -> void:
	var state := _to_fight(3)
	var me: Dictionary = state.players[1]
	state.give_status(me, &"infected", 2)
	for i in 20:
		for event in state.run_statuses(1.0):
			check_equal([event.player, event.amount, event.by], [1, 3, 2])
	check(me.statuses.has(&"infected"), "still")
	check(not state.turn(1, Vector3.ZERO, 0.0, 60.0), "not alive")
	state.damage(1, 1000)
	check_equal(me.statuses, {})
	check(not state.turn(1, Vector3.ZERO, 0.0, 1.0), "lies there first")
	check(state.turn(1, Vector3.ZERO, 0.0, 1.5), "gets up")
	check_equal([state.items[-1].id, state.items[-1].owner, state.items[-1].pig.who], [&"zombie", 2, 1])
	check(not state.turn(1, Vector3.ZERO, 0.0, 60.0), "only once")
	state.damage(3, 1000)
	check(not state.turn(3, Vector3.ZERO, 0.0, 60.0), "was healthy")


func test_an_infested_graveyard_grows_by_whoever_it_turned() -> void:
	var state := _match_with(4)
	_start_placing(state)
	var map := _map()
	for at: Vector3i in [Vector3i(3, 0, 3), Vector3i(-10, 2, 2)]:
		state._put_up(&"infested_graveyard", at, 0, 4, map)
	state._begin_fight()
	state.hold_left = 0.0
	check_equal(state.items.map(func(item: Dictionary) -> StringName: return item.id), [&"zombie", &"zombie"])
	var zombie: Dictionary = state.items[0]
	state.damage(1, 1000, 4) # By its hands.
	state.note_bite(1, zombie)
	state.give_status(state.players[2], &"infected", 4) # Infected, and then by something else.
	state.note_bite(2, zombie)
	state.damage(2, 1000)
	check(state.turn(1, Vector3.ZERO, 0.0, 5.0) and state.turn(2, Vector3.ZERO, 0.0, 5.0), "both turn")
	state.give_status(state.players[3], &"infected", 4)
	state.note_bite(3, state.items[-1])
	state.damage(3, 1000, 4)
	state.note_bite(3, state.items[-1]) # Those count for it too.
	state._begin_pick(Registry.props)
	state._begin_fight()
	check_equal(state.items.map(func(item: Dictionary) -> int: return item.get("home", 0)).count(zombie.home), 4)
	check_equal(state.items.filter(func(item: Dictionary) -> bool: return item.id == &"zombie").size(), 5)
	map.free()


func test_infection_potions_do_not_grow_a_graveyard() -> void:
	var state := _match_with(3)
	_start_placing(state)
	var map := _map()
	state._put_up(&"infested_graveyard", Vector3i(3, 0, 3), 0, 3, map)
	map.free()
	state._begin_fight()
	state.hold_left = 0.0
	var potion: StringName = Registry.items[&"infection_potion"].drinks[0]
	state.give_status(state.players[1], potion, 2)
	state.damage(1, 1000)
	check(state.turn(1, Vector3.ZERO, 0.0, 5.0), "turns all the same")
	check_equal(state.props[0].get("kills", 0), 0)
	state.give_status(state.players[2], potion, 3)
	state.note_bite(2, state.items[0]) # By the graveyard's zombie,
	state.give_status(state.players[2], potion, 3) # and another potion,
	state.note_bite(2, state.items[-1]) # and the one that the potion made.
	state.damage(2, 1000)
	check_equal(state.props[0].get("kills", 0), 1)


func test_rat_grenades_leave_a_rat_that_kills_for_the_thrower() -> void:
	var state := _fighter_with([&"rat_grenade", &""])
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "thrown")
	var blasts := state.burn_fuses(60.0)
	check_equal(blasts.size(), 1)
	check_equal(Registry.items[blasts[0].id].releases, &"rat")
	state.add_enemy(&"rat", blasts[0].at, 0.0, blasts[0].by)
	check_equal([state.items[-1].id, state.items[-1].owner, state.items[-1].pig.health], [&"rat", 1, 30])


func test_every_animal_that_can_be_brought_to_the_finish_has_a_score_block() -> void:
	for id: StringName in Registry.items:
		if Registry.items[id].animal_health > 0 and not Registry.items[id].enemy:
			check(ScoreScroll.KINDS.has(id), "no score block for %s" % id)


func test_ponies_can_be_ridden_dismounted_and_carried_when_out() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"pony"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a pony")
	map.free()
	state._begin_fight()
	check_equal([state.items[0].id, state.items[0].pig.health], [&"pony", 120])
	# Picking up an awake pony mounts it, disables attacks, and dismounts at ground level.
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "mounted")
	check(state.is_riding(1), "riding awake pony")
	check(state.attack_of(1, false) == null and state.attack_of(1, true) == null, "hands occupied on reins")
	check(state.drop_held(1, Vector3(2, 0, 0)), "dismounted")
	check(not state.is_riding(1), "no longer riding")
	check(not state.items[0].pig.has("ridden"), "ridden flag cleared on dismount")
	check(is_equal_approx(state.items[0].at.y, MatchState.PIG_MIDDLE), "dismounts at ground level")
	# Picking up a knocked-out pony carries it like a pig (throwable, not riding).
	check(state.hurt_pig(state.items[0].pig, 20, true), "knocked out")
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "carried while out")
	check(not state.is_riding(1), "carrying KO pony, not riding")
	check(state.attack_of(1, true) != null, "can throw carried KO pony")
	# Waking up and releasing puts it back on the ground.
	check(state.rest_pig(state.players[1].pig, 60.0), "wakes up")
	check(state.release_held(1, Vector3(4, 0, 0)), "dropped when awake")
	check_equal([state.items[0].pig.health, state.items[0].pig.out], [100, 0.0])


func test_a_pig_cannon_starts_loaded_every_round() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"pig_cannon"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 1, map), "a cannon")
	map.free()
	var cannon: int = state.props[-1].uid
	state._begin_fight()
	var pig := state.pig_loaded_in(cannon)
	check(not pig.is_empty() and pig.pig.health > 0 and state.is_on_prop(pig), "loaded")
	pig.erase("loaded")
	check(state.pig_loaded_in(cannon).is_empty(), "fired")
	state._begin_pick(Registry.props)
	check(not state.pig_loaded_in(cannon).is_empty(), "loaded again")


func test_cannons_tilt() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"pig_cannon"
	state.players[2].prop = &"box"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 9, map) and state.props[-1].rot == 9, "level, turned once")
	var ahead := Basis(state.items[-1].turn as Quaternion) * Vector3.FORWARD
	check(ahead.is_equal_approx(Vector3.LEFT), "the pig faces along the barrel: %s" % ahead)
	check(state.place_prop(2, Vector3i(-3, 0, 3), 9, map) and state.props[-1].rot == 1, "nothing else tilts")
	var magic: PropDef = Registry.props[&"magic_cannon"]
	var way := -magic.transform_at(Vector3i.ZERO, 12 + 1).basis.z
	check(way.is_equal_approx(Vector3(-1, 0, 1).normalized()), "three eighths of a turn: %s" % way)
	state.props.append({uid = 950, id = &"magic_cannon", cell = Vector3i(3, 3, 3), rot = 12, owner = 1, health = 1})
	check(state.can_place(magic, Vector3i(5, 3, 3), 12, map), "in mid-air")
	for cell: Vector3i in [Vector3i(3, 4, 3), Vector3i(4, 3, 3), Vector3i(3, 2, 3)]:
		check(not state.can_place(Registry.props[&"box"], cell * 2, 0, map) and not state.is_held(Registry.props[&"stone_wall"], cell, 0, map), "nothing holds on to it")
	map.free()


func test_flying_platforms_land_on_tiles() -> void:
	var def: PropDef = Registry.props[&"magic_platform"]
	var far := def.flies
	check_equal([def.flight(0), def.flight(12), def.flight(1), def.flight(4), def.flight(16), def.flight(8)],
		[Vector3i(0, 0, -far), Vector3i(-far, 0, -far), Vector3i(-far, 0, 0), Vector3i(0, far, -far), Vector3i(-far, far, -far), Vector3i(0, far, 0)])
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	var start := Vector3i(-4, 2, 4)
	check(state.can_place(def, start, 0, map), "in mid-air")
	state.props.append({uid = 950, id = &"wall", cell = start + Vector3i(0, 0, -2), rot = 0, owner = 1, health = 1})
	check(state.can_place(def, start, 0, map), "through placed things")
	state.props.append({uid = 951, id = &"floor", cell = start + def.flight(0) * 2, rot = 0, owner = 1, health = 1})
	check(not state.can_place(def, start, 0, map), "the other end is taken")
	state.props.clear()
	state.props.append({uid = 952, id = &"magic_platform", cell = start, rot = 0, owner = 1, health = 1})
	check(not state.can_place(Registry.props[&"magic_floor"], start + def.flight(0) * 2, 0, map), "it keeps its other end free")
	state.props.clear()
	var block := AABB(Vector3(-7.5, 4.5, 1.0), Vector3(1, 1, 1))
	var planes: Array[Plane] = [Plane(Vector3.RIGHT, block.end.x), Plane(Vector3.LEFT, -block.position.x), Plane(Vector3.UP, block.end.y),
		Plane(Vector3.DOWN, -block.position.y), Plane(Vector3.BACK, block.end.z), Plane(Vector3.FORWARD, -block.position.z)]
	map.solids().append({box = block, planes = planes})
	check(state.can_place(def, start, 0, map), "over part of the map")
	block.position.y = 3.7
	map.solids()[-1] = {box = block, planes = [planes[0], planes[1], Plane(Vector3.UP, block.end.y), Plane(Vector3.DOWN, -block.position.y), planes[4], planes[5]] as Array[Plane]}
	check(not state.can_place(def, start, 0, map), "not through the map")
	map.free()


func test_wrecking_balls_need_room_to_swing() -> void:
	var def: PropDef = Registry.props[&"wrecking_ball"]
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	check(state.can_place(def, Vector3i(3, 3, 3), 4, map), "in mid-air")
	check(not state.can_place(def, Vector3i(3, 1, 3), 0, map), "it would hit the ground")
	state.props.append({uid = 950, id = &"wall", cell = Vector3i(3, 0, 3), rot = 0, owner = 1, health = 1})
	check(state.can_place(def, Vector3i(3, 3, 3), 0, map), "placed things may be in its way")
	map.free()


func test_tall_things_on_walls_stick_out_from_them() -> void:
	var def: PropDef = Registry.props[&"spinning_blade"]
	check_equal(def.small_cells(Vector3i(5, 5, 5), 0), [Vector3i(5, 5, 5), Vector3i(5, 6, 5)] as Array[Vector3i])
	check_equal(def.small_cells(Vector3i(5, 5, 5), 4), [Vector3i(5, 5, 5), Vector3i(5, 4, 5)] as Array[Vector3i])
	check_equal(def.small_cells(Vector3i(5, 5, 5), 8), [Vector3i(5, 5, 5), Vector3i(6, 5, 5)] as Array[Vector3i])


func test_the_princess_is_saved_only_once() -> void:
	var state := _match_with(2)
	_start_placing(state)
	state.players[1].prop = &"princess"
	var map := _map()
	check(state.place_prop(1, Vector3i(3, 0, 3), 0, map), "a princess")
	var look: int = state.items[0].pig.look
	map.free()
	state._begin_fight()
	check(not state.pick_up(1, state.items[0].uid, Vector3.ZERO) and not state.hurt_pig(state.items[0].pig, 10), "behind bars")
	check(state.hurt_pig(state.items[0].pig, 10, false, MatchState.Death.BURNED, true), "bombs reach her")
	state.damage_prop(state.props[0].uid, 100)
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	state.hurt_pig(state.players[1].pig, 1000)
	state.finish(1)
	check_equal(state.players[1].brought, &"")
	state._begin_pick(Registry.props)
	check_equal(state.items.size(), 1)
	check_equal(state.items[0].pig.look, look)
	state._begin_fight()
	check(not state.pick_up(1, state.items[0].uid, Vector3.ZERO) and not state.hurt_pig(state.items[0].pig, 10), "behind bars")
	state.damage_prop(state.props[0].uid, 100)
	state.pick_up(1, state.items[0].uid, Vector3.ZERO)
	check(state.throw_item(1, Vector3.UP, Vector3.FORWARD), "passed on")
	check_equal(state.items[0].pig.look, look)
	state.pick_up(2, state.items[0].uid, Vector3.ZERO)
	state.finish(2)
	ReachFinishObjective.new().award_points(state)
	check_equal(state.players[2].score, state.rules.finish_points + state.rules.first_points + state.rules.princess_points)
	state._begin_pick(Registry.props)
	check_equal([state.items.size(), state.players[2].brought], [0, &""])


func test_common_chests_only_hold_commons() -> void:
	for id in Collection.left_in(&"common_loot_chest"):
		check_equal(Registry.cosmetics[id].rarity, PropDef.Rarity.COMMON)


func test_rare_chests_hold_no_commons() -> void:
	for id in Collection.left_in(&"rare_loot_chest"):
		check(Registry.cosmetics[id].rarity != PropDef.Rarity.COMMON, "%s is common" % id)


func test_match_starts_when_the_host_says_so() -> void:
	var state := _match_with(3)
	check(not state.tick(0.1, Registry.props) and state.phase == Phase.LOBBY, "nobody has started it yet")
	check(state.request_start() and state.tick(0.1, Registry.props), "the host starts it")
	check_equal(state.phase, Phase.PICK)


func test_settings_reach_everyone_and_leave_the_mode_alone() -> void:
	var state := MatchState.new(Registry.modes[&"normal"].rules)
	var before := state.rules.win_score
	state.change_setting(&"win_score", 5)
	var other := MatchState.new(Registry.modes[&"normal"].rules)
	other.from_dict(state.to_dict())
	check(state.rules.win_score == 5 and other.rules.win_score == 5, "both play to 5")
	check_equal(Registry.modes[&"normal"].rules.win_score, before)


func test_the_screen_goes_dark_before_the_scores() -> void:
	var state := _to_fight(2)
	state.damage(2, 999)
	state.tick(0.1, Registry.props)
	check(state.phase == Phase.SCORE and state.darkness() == 0.0, "still light")
	state.tick(state.rules.fade_seconds, Registry.props)
	check(state.phase == Phase.SCORE and state.darkness() == 1.0, "dark")


func test_higher_falls_reach_higher_tiers() -> void:
	var rules := MatchRules.new()
	for fall: Array in [[7.0, -1], [8.0, 0], [16.0, 1], [24.0, 2], [60.0, 2]]:
		check(rules.fall_tier(fall[0]) == fall[1], "a %d m fall" % fall[0])


func test_falling_out_of_the_lobby_is_not_for_long() -> void:
	var state := _match_with(2)
	check(state.damage(2, 999) and not state.players[2].alive, "the fall kills")
	check(state.revive(state.LOBBY_RESPAWN / 2.0).is_empty(), "not back yet")
	check_equal(state.revive(state.LOBBY_RESPAWN), [2] as Array[int])
	check(state.players[2].alive, "back")


func test_everyone_is_back_in_the_lobby_after_a_match() -> void:
	var state := _to_fight(2)
	state.award(1, &"kill", state.rules.win_score)
	state.damage(2, 999)
	state.tick(0.1, Registry.props)
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 1.0, Registry.props)
	check_equal(state.phase, Phase.MATCH_OVER)
	state.tick(state.rules.over_seconds + 1.0, Registry.props)
	check_equal(state.phase, Phase.LOBBY)
	check(state.living_ids().size() == 2 and state.props.is_empty() and not state.starting, "a clean lobby")


func test_outfits_change_only_in_the_lobby() -> void:
	var state := _match_with(2)
	var other := OUTFIT.merged({hat = &"pot"}, true)
	check(state.dress(1, other) and state.players[1].hat == &"pot", "changed at the wardrobe")
	state = _to_fight(2)
	check(not state.dress(1, other), "too late")


func test_turrets_turn_by_45_degrees_and_stay_in_their_cell() -> void:
	for id: StringName in [&"autocrossbow", &"hockey_launcher", &"pyro_turret"]:
		var def: PropDef = Registry.props[id]
		var ways := {}
		for rot in def.turns():
			ways[posmod(roundi(rad_to_deg(def.transform_at(Vector3i.ZERO, rot).basis.get_euler().y)), 360)] = true
			for point in def.samples_at(Vector3i.ZERO, rot):
				check(AABB(Vector3.ZERO, Vector3.ONE * Grid.CELL).grow(0.01).has_point(point), "%s pokes out at %s" % [id, rot])
		check_equal(ways.size(), 8)
		for way: int in ways:
			check_equal(way % 45, 0)


func test_pick_any_offers_every_prop_to_everyone() -> void:
	var state := _match_with(2)
	state.rules = Registry.modes[&"debug_testing"].rules
	state.start_match(Registry.props)
	check_equal(state.offers.size(), Registry.props.size())
	check(state.pick_prop(1, 3) and state.pick_prop(2, 3), "two players should be able to pick the same prop")
	check_equal(state.players[2].prop, state.offers[3].id)


func test_dealing_goes_on_until_one_is_left() -> void:
	var state := MatchState.new(Registry.modes[&"last_standing"].rules, LastStandingObjective.new())
	for id in [1, 2]:
		state.add_player(id, "P%d" % id, OUTFIT)
	state.start_match(Registry.props)
	check_equal([state.phase, state.players[1].slots.size()], [Phase.FIGHT, 4])
	check_equal(state.hold_left, 5.0)
	check(not state.can_act(1), "frozen during countdown")
	check(not state.hand_out(0.0, Registry.props, {}), "no item during countdown")
	check(state.tick(state.rules.countdown_seconds, Registry.props), "countdown ends")
	check(state.can_act(1), "free after countdown")
	for i in 4:
		check(state.hand_out(state.rules.deal_seconds if i > 0 else 0.0, Registry.props, {}), "deal %d" % i)
	check(not state.hand_out(0.1, Registry.props, {}), "not yet")
	check(not state.players[1].slots.has(&"") and state.items.is_empty(), "one in every slot")
	check(state.hand_out(state.rules.deal_seconds, Registry.props, {}), "one more")
	check_equal(state.items.size(), 2) # At their feet.
	state.tick(10000.0, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	state.damage(1, 999)
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.winner()], [Phase.SCORE, 2])


func test_last_standing_over_several_rounds() -> void:
	var state := MatchState.new(Registry.modes[&"last_standing"].rules, LastStandingObjective.new())
	state.change_setting(&"rounds", 3)
	for id in [1, 2]:
		state.add_player(id, "P%d" % id, OUTFIT)
	state.start_match(Registry.props)
	for loser: int in [1, 2, 1]:
		check_equal([state.phase, state.living_ids().size()], [Phase.FIGHT, 2])
		state.tick(state.rules.countdown_seconds, Registry.props)
		check(state.hand_out(0.0, Registry.props, {}), "round %d: dealt at once" % state.round_number)
		state.damage(loser, 999)
		state.tick(0.1, Registry.props)
		check_equal(state.phase, Phase.SCORE)
		state.tick(100.0, Registry.props)
	check_equal([state.phase, state.round_number, state.winner()], [Phase.MATCH_OVER, 3, 2])
	check_equal([state.players[1].score, state.players[2].score], [1, 2])


func test_who_won_the_round() -> void:
	var state := MatchState.new(Registry.modes[&"last_standing"].rules, LastStandingObjective.new())
	for id in [1, 2]:
		state.add_player(id, "P%d" % id, OUTFIT)
	state.start_match(Registry.props)
	check_equal(state.round_winners().size(), 0) # Both still stand.
	state.tick(state.rules.countdown_seconds, Registry.props)
	state.damage(1, 999)
	check_equal(state.round_winners(), [2])
	state.damage(2, 999)
	check_equal(state.round_winners().size(), 0)
	var sides := _bvr_match(3)
	sides._begin_fight()
	check_equal(sides.round_winners(), [sides.builder_ids[0]])
	sides.tick(sides.rules.countdown_seconds, Registry.props)
	sides.finish(sides.runner_ids()[0])
	check_equal(sides.round_winners(), sides.runner_ids())


func test_what_is_dealt_can_be_put_away() -> void:
	var state := MatchState.new()
	for i in 300:
		var item: ItemDef = Registry.items[state._random_item(Registry.props)]
		check(not item.in_arms and item.fits_on_back, "dealt %s" % item.id)


func test_placing_from_the_hand() -> void:
	var state := _to_fight(2)
	var map := _map()
	state.players[1].slots = [&"prop/box", &"bat"]
	check(state.place_held(1, Vector3i(0, 0, 0), 0, map), "on the floor")
	check(not state.place_held(1, Vector3i(0, 0, 0), 0, map), "taken")
	check_equal([state.players[1].slots[0], state.players[1].fired[0]], [&"prop/box", 1])
	state.drop_held(1, Vector3.ZERO)
	check_equal([state.items[-1].id, state.items[-1].fired], [&"prop/box", 1])
	check(not state.place_held(1, Vector3i(2, 0, 0), 0, map), "nothing in hand")
	state.damage_prop(state.props[-1].uid, 99999)
	state.players[1].slots[0] = &"prop/pig"
	check(state.place_held(1, Vector3i(0, 0, 0), 0, map), "where something broke")
	check_equal(state.players[1].slots[0], &"")
	check(state.items[-1].has("turn"), "the pig walks off")
	map.free()


func test_props_can_be_carried() -> void:
	for id: StringName in Registry.props:
		var model: Node3D = Registry.items[Registry.props[id].carried_id()].scene.instantiate()
		var size: Vector3 = (model.get_child(0) as MeshInstance3D).get_aabb().size
		check(size[size.max_axis_index()] < 0.4 and size.length() > 0.2, "%s: carried at %s" % [id, size])
		model.free()


func test_explosive_props_blow_up_when_destroyed() -> void:
	var state := _match_with(3)
	_start_placing(state)
	var map := _map()
	state.players[1].prop = &"claymore"
	state.players[2].prop = &"magic_floor"
	state.players[3].prop = &"pyro_turret"
	check(state.place_prop(1, Vector3i(0, 0, 0), 0, map), "place claymore")
	check(state.place_prop(2, Vector3i(4, 2, 4), 0, map), "place floor")
	check(state.place_prop(3, Vector3i(4, 2, 4), 0, map), "place pyro turret on floor")
	var claymore: PropDef = Registry.props[&"claymore"]
	var turret: PropDef = Registry.props[&"pyro_turret"]
	check(claymore.blast != null and claymore.health <= 100, "claymore is low health and explosive")
	check(turret.blast != null and turret.health <= 100, "pyro turret is low health and explosive")
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	var blasts: Array[Dictionary] = []
	check(state.damage_prop(state.props[0].uid, 10, 2, blasts) and blasts.is_empty(), "chip damage doesn't explode")
	check(state.damage_prop(state.props[0].uid, claymore.health, 2, blasts), "breaks claymore")
	check_equal(blasts.size(), 1)
	check_equal([blasts[0].prop, blasts[0].by], [&"claymore", 2])
	check(blasts[0].at.is_equal_approx(claymore.center_at(state.props[0].cell, state.props[0].rot)), "blast at claymore center")
	blasts.clear()
	check(not state.damage_prop(state.props[0].uid, 10, 2, blasts) and blasts.is_empty(), "no second blast")
	# Breaking the floor holding the pyro turret collapses and detonates it too, crediting its owner when by == 0.
	check(state.damage_prop(state.props[1].uid, 99999, 0, blasts), "breaks supporting floor")
	check_equal(blasts.size(), 1)
	check_equal([blasts[0].prop, blasts[0].by], [&"pyro_turret", 3])
	state._begin_pick(Registry.props)
	check_equal([state.props[0].health, state.props[2].health], [claymore.health, turret.health])
	map.free()


func test_bomb_barrels_blow_up_when_destroyed() -> void:
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	state.players[1].prop = &"bomb"
	check(state.place_prop(1, Vector3i(0, 0, 0), 0, map), "place bomb")
	var bomb_def: ItemDef = Registry.items[&"bomb"]
	check(bomb_def.health > 0 and bomb_def.health <= 100 and bomb_def.blast != null, "bomb has low health and blast")
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	check_equal(state.items.size(), 1)
	check_equal(state.items[0].health, bomb_def.health)
	var uid: int = state.items[0].uid
	var blasts: Array[Dictionary] = []
	check(state.damage_item(uid, 20, 2, Vector3.INF, blasts) and blasts.is_empty(), "chip damage doesn't explode")
	check_equal(state.items[0].health, bomb_def.health - 20)
	# Picking up and dropping preserves remaining health.
	check(state.pick_up(1, uid, Vector3.ZERO), "pick up damaged bomb")
	check(state.drop_held(1, Vector3.ZERO), "drop damaged bomb")
	check_equal(state.items[0].health, bomb_def.health - 20)
	uid = state.items[0].uid
	check(state.damage_item(uid, bomb_def.health, 2, Vector3(1, 2, 3), blasts), "destroys dropped bomb")
	check_equal(blasts.size(), 1)
	check_equal([blasts[0].id, blasts[0].by, blasts[0].at], [&"bomb", 2, Vector3(1, 2, 3)])
	check(state.items.is_empty(), "removed when blown up")
	state._begin_pick(Registry.props)
	state._begin_fight()
	check_equal(state.items[0].health, bomb_def.health)
	# Taking damage while carried keeps hurting it and blows it up in hand at 0.
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "pick up fresh bomb")
	blasts.clear()
	check(state.damage_held_bomb(1, 20, 2, blasts) and blasts.is_empty(), "chip carried bomb")
	check_equal(state.players[1].bomb.health, bomb_def.health - 20)
	check(state.damage_held_bomb(1, bomb_def.health, 2, blasts), "detonate carried bomb")
	check_equal(blasts.size(), 1)
	check_equal([blasts[0].id, blasts[0].by, blasts[0].holder], [&"bomb", 2, 1])
	check(state.players[1].bomb.is_empty() and state.players[1].slots[0] == &"", "cleared from hand")
	map.free()


func test_grenades_and_c4_blow_up_when_destroyed_unless_held() -> void:
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	state.players[1].prop = &"grenade_crate"
	state.players[2].prop = &"c4_crate"
	check(state.place_prop(1, Vector3i(0, 0, 0), 0, map), "place grenade crate")
	check(state.place_prop(2, Vector3i(2, 0, 0), 0, map), "place c4 crate")
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	var grenade_def: ItemDef = Registry.items[&"grenade"]
	var c4_def: ItemDef = Registry.items[&"c4"]
	check(grenade_def.health > 0 and c4_def.health > 0, "grenade and c4 have health")
	# Blowing up a grenade lying on its crate works.
	var blasts: Array[Dictionary] = []
	check(state.damage_item(state.items[0].uid, grenade_def.health, 2, Vector3.INF, blasts), "breaks laid grenade")
	check_equal([blasts.size(), blasts[0].id, blasts[0].by], [1, &"grenade", 2])
	# Held C4 cannot be damaged while carried, but a thrown C4 brick can be destroyed and detonated.
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "pick up c4")
	blasts.clear()
	check(not state.damage_held_bomb(1, 999, 2, blasts) and blasts.is_empty(), "held c4 is not damaged")
	check(state.throw_brick(1, Vector3(1, 1, 1), Vector3.FORWARD * 5.0), "throw c4 brick")
	check(state.damage_item(state.items[0].uid, 10, 2, Vector3.INF, blasts) and blasts.is_empty(), "chip thrown c4")
	check(state.damage_item(state.items[0].uid, c4_def.health, 2, Vector3(2, 1, 0), blasts), "destroys thrown c4")
	check_equal([blasts.size(), blasts[0].id, blasts[0].by], [1, &"c4", 2])
	check(state.blow_up(1).is_empty(), "trigger does nothing after brick is destroyed")
	# Thrown live grenade can also be destroyed mid-fuse, while held grenade cannot.
	state._begin_pick(Registry.props)
	state._begin_fight()
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "pick up grenade")
	blasts.clear()
	check(not state.damage_held_bomb(1, 999, 2, blasts) and blasts.is_empty(), "held grenade is not damaged")
	check(state.throw_item(1, Vector3(1, 1, 1), Vector3.FORWARD * 5.0), "throw grenade")
	check(state.damage_item(state.items[-1].uid, grenade_def.health, 2, Vector3(3, 1, 0), blasts), "destroys thrown grenade")
	check_equal([blasts.size(), blasts[0].id, blasts[0].by], [1, &"grenade", 2])
	map.free()


func _bvr_match(player_count := 3, builders := 1) -> MatchState:
	var state := MatchState.new(Registry.modes[&"builder_vs_runners"].rules, BuilderVsRunnersObjective.new())
	for id in range(1, player_count + 1):
		state.add_player(id, "P%d" % id, OUTFIT)
	if builders != 1:
		state.change_setting(&"builders", builders)
	state.start_match(Registry.props)
	return state


func test_builders_have_more_health() -> void:
	var state := _bvr_match()
	state._begin_fight()
	for id: int in state.players:
		check_equal(state.players[id].health, 200 if state.is_builder(id) else 100)


func test_builder_vs_runners_each_builder_takes_their_own_draw() -> void:
	var state := _bvr_match(5, 2)
	check_equal([state.builder_ids.size(), state.runner_ids().size(), state.builder_draw], [2, 3, 3])
	check_equal(state.win_goal(), state.rules.win_score * 3)
	for id: int in state.builder_ids:
		check_equal(state.players[id].draw.size(), 3 + state.rules.spare_offers)
	state.tick(state.rules.roll_seconds, Registry.props)
	var first: int = state.builder_ids[0]
	for i in 3:
		check(state.pick_prop(first, i), "a builder picks a prop for each runner")
	check(not state.pick_prop(first, 3), "and no more")
	check_equal(state.phase, MatchState.Phase.PICK)
	state.tick(state.pick_time(), Registry.props)
	check_equal(state.phase, MatchState.Phase.PLACE)
	for id: int in state.builder_ids:
		check_equal(state.players[id].hand.size(), 3)
	check(state.hold_prop(first, 2), "props are placed in any order")
	check_equal(state.players[first].prop, state.players[first].hand[2].id)
	state.remove_player(state.builder_ids[1])
	state.tick(0.1, Registry.props)
	check(state.phase == MatchState.Phase.PLACE, "the match goes on while a builder is left")
	state.remove_player(first)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, MatchState.Phase.LOBBY)
	check_equal(_bvr_match(3, 4).builder_ids.size(), 2)


func test_builder_vs_runners_roles_gear_pool_and_placement_rounds() -> void:
	var state := _bvr_match(3)
	var b: int = state.builder_ids[0]
	var runners := state.runner_ids()
	check(state.is_builder(b) and runners.size() == 2, "one builder and two runners")
	check_equal([state.builder_draw, state.win_goal()], [2, state.rules.win_score * 2])
	check(not state.players[b].alive and runners.all(func(id: int) -> bool: return state.players[id].alive), "runners wait alive in clearing while builder picks")
	check(state.is_waiting_runner(runners[0]) and not state.is_waiting_runner(b), "only runners can play the arcade machine meanwhile")
	# Runners can also get ways to get around, which are no weapons for the builder.
	for id: StringName in [&"grapple_hook_crate", &"double_jump_spring_crate", &"propane_jetpack_crate"]:
		check(state.is_runner_gear(Registry.props[id]) and not state.is_builder_weapon(Registry.props[id]), "%s is only for runners" % id)
	check(state.is_runner_gear(Registry.props[&"skateboard_crate"]) and not state.is_runner_gear(Registry.props[&"pony"]), "a pony fits in no pocket")
	check_equal(state.runner_offers.size(), runners.size() + 2)
	for offer: Dictionary in state.runner_offers:
		check(state.is_runner_gear(Registry.props[offer.id]), "runner offer %s is gear" % offer.id)
	# Roll finishes; builder picks prop 1 and starts placing while runners can still pick gear.
	state.tick(state.rules.roll_seconds, Registry.props)
	for i in 2:
		check(state.pick_prop(b, i), "builder picks prop %d" % i)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.PLACE)
	var r0: int = runners[0]
	var r1: int = runners[1]
	check(state.pick_prop(r0, 0), "runner picks gear simultaneously during builder PLACE")
	check_equal(state.players[r0].slots[0], Registry.props[state.runner_offers[0].id].item)
	check(not state.pick_prop(r0, 1), "runner cannot pick twice")
	# The builder places both props, one after the other.
	var map := _map()
	state.players[b].hand = [{id = &"box", laid = 0}, {id = &"box", laid = 0}]
	state.players[b].prop = &"box"
	check(not state.place_prop(r0, Vector3i(0, 0, 0), 0, map), "runners never place blocks")
	for i in Registry.props[&"box"].placements * 2:
		check(state.place_prop(b, Vector3i(i * 2, 0, 0), 0, map), "builder places box %d" % i)
	check(state.players[b].placed, "both props are up")
	state.tick(0.1, Registry.props)
	# The builder gets a weapons-only roll before the fight begins.
	check(state.is_weapon_pick(), "builder rolls a weapon after prop placements")
	check_equal(state.offers.size(), 1 + state.rules.spare_offers)
	for offer: Dictionary in state.offers:
		check(state.is_builder_weapon(Registry.props[offer.id]), "builder weapon offer %s is a weapon" % offer.id)
	state.tick(state.rules.roll_seconds, Registry.props)
	var chosen_weapon: StringName = Registry.props[state.offers[0].id].item
	check(state.pick_prop(b, 0), "builder picks weapon")
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.hold_left, state.is_weapon_pick()], [Phase.FIGHT, 5.0, false])
	check_equal(state.players[b].slots[0], chosen_weapon)
	check(state.players[b].alive and state.players[r1].slots[0] != &"", "builder spawns with weapon and slow runner gets gear")
	check(not state.can_act(b) and not state.can_act(r0), "nobody acts during 5s gate countdown")
	check(not state.damage(r0, 50, b), "no damage during 5s gate countdown")
	check(state.tick(5.0, Registry.props), "gate countdown ends")
	check(state.can_act(b) and state.can_act(r0), "both sides act once gate opens")
	# Snapshot round-trip keeps all Builder vs Runners state.
	var copy := MatchState.new(state.rules, BuilderVsRunnersObjective.new())
	copy.from_dict(state.to_dict())
	check_equal([copy.builder_ids[0], copy.score_goal, copy.team_score, copy.weapon_pick], [b, state.score_goal, state.team_score, state.weapon_pick])
	map.free()


func test_builder_vs_runners_fixed_reloadable_weapon() -> void:
	var state := _bvr_match(2)
	state.next_map = &"sky_switchback"
	var b: int = state.builder_ids[0]
	var r: int = state.runner_ids()[0]
	state.tick(state.rules.roll_seconds + state.rules.pick_seconds + 0.1, Registry.props)
	check_equal(state.phase, Phase.PLACE)
	state.tick(state.rules.place_seconds + 0.1, Registry.props)
	check_equal([state.phase, state.is_weapon_pick()], [Phase.FIGHT, false])
	check_equal(state.players[b].slots[0], &"hunting_rifle")
	state.tick(state.rules.countdown_seconds, Registry.props)
	check_equal([state.ammo_of(b), state.max_ammo_of(state.held_item(b))], [4, 4])
	check(state.shoot(b), "builder hunting rifle fires its round")
	check_equal(state.ammo_of(b), 3)
	check(state.can_reload(b) and state.reload(b), "builder can reload")
	check_equal(state.ammo_of(b), 4)
	state.players[r].slots[0] = &"hunting_rifle"
	state.players[r].fired[0] = 1
	check(state.can_reload(r), "runners can reload too")


func test_knocked_out_drop_everything_but_what_their_role_needs() -> void:
	var state := _bvr_match(2)
	state.next_map = &"sky_switchback"
	state._begin_fight()
	state.tick(state.rules.countdown_seconds, Registry.props)
	var b: int = state.builder_ids[0]
	var r: int = state.runner_ids()[0]
	state.players[b].alive = true
	state.players[b].slots.assign([&"hunting_rifle", &"bat"])
	state.players[r].slots.assign([&"hunting_rifle", &"skateboard"])
	check(state.drop_on_knockout(b, Vector3.ZERO) and state.drop_on_knockout(r, Vector3.ZERO), "both drop something")
	check_equal(state.players[b].slots, [&"hunting_rifle", &""])
	check_equal(state.players[r].slots, [&"", &""])
	state.rules = Registry.modes[&"racers"].rules
	state.players[r].slots.assign([&"skateboard", &"bat"])
	state.drop_on_knockout(r, Vector3.ZERO)
	check_equal(state.players[r].slots, [&"skateboard", &""])


func test_builder_vs_runners_combat_kills_and_collective_scoring() -> void:
	var state := _bvr_match(4)
	var b: int = state.builder_ids[0]
	var runners := state.runner_ids()
	state._begin_fight()
	state.tick(state.rules.countdown_seconds, Registry.props)
	check(not state.finish(b), "builder cannot finish")
	# Friendly fire works, but does not award kill points.
	check(state.damage(runners[0], 100, runners[1]), "friendly fire kills teammate")
	check_equal(state.players[runners[1]].kills, 0)
	# Builder killing a runner does not award kill points.
	check(state.damage(runners[1], 100, b), "builder kills runner")
	check_equal(state.players[b].kills, 0)
	# Runner killing the builder awards a kill, and fight continues while a runner is still alive.
	check(state.damage(b, 200, runners[2]), "runner kills builder")
	check_equal(state.players[runners[2]].kills, 1)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.FIGHT)
	# Dead runner carried to finish still gets post-mortem credit even with no prop.
	check(state.finish(runners[0]), "dead runner finishes post-mortem")
	# Surviving runner finishes with a pig -> fight ends and collective points are awarded.
	state.players[runners[2]].slots[0] = &"pig"
	state.players[runners[2]].pig = {health = 100, out = 0.0, statuses = {}}
	check(state.finish(runners[2]), "living runner finishes with pig")
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.SCORE)
	var expected := state.rules.kill_points + state.rules.post_mortem_points + state.rules.finish_points + state.rules.pig_points
	check_equal(state.team_score, expected)
	# Next round clears previous round's runner weapon/potion.
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
	check_equal([state.phase, state.round_number], [Phase.PICK, 2])
	check(state.players[runners[2]].slots[0] == &"", "runner gear lasts one round only")


func test_builder_vs_runners_ten_rounds_and_winners() -> void:
	# Builder wins if runners fail to reach the goal after 10 rounds.
	var state := _bvr_match(2)
	var b: int = state.builder_ids[0]
	var r: int = state.runner_ids()[0]
	for round_i in 10:
		state._begin_fight()
		state.tick(state.rules.countdown_seconds, Registry.props)
		state.damage(r, 100, b)
		state.tick(0.1, Registry.props)
		check_equal(state.phase, Phase.SCORE)
		state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
	check_equal([state.phase, state.runners_won()], [Phase.MATCH_OVER, false])
	check_equal(state.winners(), [b])
	# Runners win early once collective points reach the goal (20 per runner = 40 -> 4 rounds for 2 runners).
	var win_state := _bvr_match(3)
	var wr := win_state.runner_ids()
	for round_i in 4:
		win_state._begin_fight()
		win_state.tick(win_state.rules.countdown_seconds, Registry.props)
		for id: int in wr:
			check(win_state.finish(id), "all runners finish without too-easy penalty")
		win_state.tick(0.1, Registry.props)
		win_state.tick(win_state.rules.fade_seconds + win_state.rules.score_seconds + 0.1, Registry.props)
	check_equal([win_state.phase, win_state.runners_won()], [Phase.MATCH_OVER, true])
	check_equal(win_state.winners().size(), wr.size())


func test_dungeon_allows_tunnel_floor_wall_and_ceiling_placement() -> void:
	var state := _bvr_match(2)
	var dungeon: MapRoot = Registry.maps[&"dungeon"].scene.instantiate()
	# First chokepoint (z = 8..20 -> cells 4..9), wide grand hall (z = -56..8 -> cells -28..3), and last chokepoint (z = -68..-56 -> cells -34..-29).
	check(state.can_place(Registry.props[&"spikes"], Vector3i(0, 0, 6), 0, dungeon), "spikes in first chokepoint")
	check(state.can_place(Registry.props[&"wall"], Vector3i(0, 0, -2), 0, dungeon), "wall on grand hall floor")
	check(not state.sides_for(Registry.props[&"fire_trap"], Vector3i(-4, 2, -2), dungeon).is_empty(), "trap on hall west wall")
	check(not state.sides_for(Registry.props[&"fire_trap"], Vector3i(3, 2, -2), dungeon).is_empty(), "trap on hall east wall")
	check(not state.sides_for(Registry.props[&"fire_trap"], Vector3i(0, 5, -2), dungeon).is_empty(), "trap on 12 m hall ceiling")
	check(state.can_place(Registry.props[&"spikes"], Vector3i(0, 0, -31), 0, dungeon), "spikes in last chokepoint")
	# Middle pit (z = -28..-20 -> cells -14..-11) has no floor, so spikes cannot sit over air.
	check(not state.can_place(Registry.props[&"spikes"], Vector3i(0, 0, -12), 0, dungeon), "no floor over middle pit")
	# 1-tile side tunnel (x = 12..16 -> cells 6..7, y = 0..4 -> cells 0..1, z = -40..-8 -> cells -20..-5) accepts props.
	check(state.can_place(Registry.props[&"spikes"], Vector3i(6, 0, -12), 0, dungeon), "spikes in side tunnel")
	check(not state.sides_for(Registry.props[&"fire_trap"], Vector3i(7, 1, -12), dungeon).is_empty(), "trap on side tunnel outer wall")
	# Solid rock pillar, clearing outside portcullis, and Finish are off-limits.
	check(not state.can_place(Registry.props[&"box"], Vector3i(10, 0, -24), 0, dungeon), "cannot build inside rock pillar")
	check(not state.can_place(Registry.props[&"box"], Vector3i(0, 0, 30), 0, dungeon), "cannot build in runner clearing")
	check(not state.can_place(Registry.props[&"box"], Vector3i(0, 0, -76), 0, dungeon), "cannot build on Finish")
	dungeon.free()


func test_pig_basketball_teams_scoring_and_match_win() -> void:
	check_equal(Registry.playable_maps(&"pig_basketball"), [&"dungeon_court"])
	check(&"dungeon_court" not in Registry.playable_maps(&"normal"), "court is only for Pig Basketball")
	var state := MatchState.new(Registry.modes[&"pig_basketball"].rules, PigBasketballObjective.new())
	for i in 4:
		state.add_player(i + 1, "P%d" % (i + 1))
	check(state.start_match(Registry.props), "starts with 4 players")
	check_equal(state.phase, Phase.FIGHT)
	check(state.props.is_empty() and state.offers.is_empty(), "no props or weapons dealt")
	check_equal([state.team_ids(0).size(), state.team_ids(1).size()], [2, 2])
	# Cannot score during countdown.
	check(not state.score_basket(0), "cannot score while held")
	state.tick(state.rules.countdown_seconds + 0.1, Registry.props)
	# Spawn center pig and kill it; scoring still works for a dead pig.
	state.spawn_pig(Vector3.ZERO)
	check_equal(state.items.size(), 1)
	state.hurt_pig(state.items[0].pig, 100)
	check_equal(state.items[0].pig.health, 0)
	check(state.score_basket(0), "Red scores basket")
	check(not state.score_basket(1), "only one basket per round")
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.team_scores[0], state.team_scores[1]], [Phase.SCORE, 1, 0])
	# State sync preserves teams and basketball scores.
	var copy := MatchState.new(state.rules, PigBasketballObjective.new())
	copy.from_dict(state.to_dict())
	check_equal([copy.team_scores, copy.scored_team, copy.team_of(1)], [state.team_scores, 0, state.team_of(1)])
	# Next round starts directly in FIGHT; if everyone dies mid-round, round ends with no point.
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
	check_equal([state.phase, state.round_number, state.scored_team], [Phase.FIGHT, 2, -1])
	state.tick(state.rules.countdown_seconds + 0.1, Registry.props)
	for id: int in state.players:
		state.damage(id, 100)
	check(state.living_ids().is_empty(), "no mid-round respawns")
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.team_scores[0], state.team_scores[1]], [Phase.SCORE, 1, 0])
	# No court gear before round 5; spawns one random weapon/potion per side from round 5 onward.
	var gear_spots: Array[Vector3] = [Vector3(0, 0, -7), Vector3(0, 0, 7)]
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
	state.tick(state.rules.countdown_seconds + 0.1, Registry.props)
	var thrower: int = state.team_ids(0)[0]
	state.spawn_pig(Vector3.ZERO)
	state.spawn_court_gear(Registry.props, gear_spots)
	check_equal(state.items.size(), 1) # Round 3: still only the pig.
	check(state.pick_up(thrower, state.last_uid(), Vector3.ZERO), "picks up pig")
	check(state.throw_item(thrower, Vector3(0, 1.5, 2.0), Vector3(0, 8, 10)), "throws pig")
	check_equal(state.items[-1].thrown_from, Vector3(0, 1.5, 2.0))
	check(state.score_basket(0, 2), "Red scores 2-pointer")
	state.tick(0.1, Registry.props)
	check_equal(state.team_scores[0], 3)
	# Rounds 4..7: score to reach 10 points, checking gear spawns starting at round 5.
	for pts: int in [2, 2, 2, 1]:
		state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
		state.tick(state.rules.countdown_seconds + 0.1, Registry.props)
		state.spawn_pig(Vector3.ZERO)
		state.spawn_court_gear(Registry.props, gear_spots)
		check_equal(state.items.size(), 3 if state.round_number >= 5 else 1)
		check(state.score_basket(0, pts), "Red scores")
		state.tick(0.1, Registry.props)
	state.tick(state.rules.fade_seconds + state.rules.score_seconds + 0.1, Registry.props)
	check_equal([state.phase, state.team_scores[0], state.winning_team()], [Phase.MATCH_OVER, 10, 0])
	check_equal(state.winners().size(), 2)
	for id: int in state.winners():
		check_equal(state.team_of(id), 0)


func test_jetpack_fuel() -> void:
	var state := _match_with(2)
	_start_placing(state)
	var map := _map()
	state.players[1].prop = &"jetpack_crate"
	check(state.place_prop(1, Vector3i(0, 0, 0), 0, map), "place jetpack crate")
	check_equal(Registry.props[&"jetpack_crate"].rarity, PropDef.Rarity.RARE)
	state.tick(state.rules.place_seconds + 1.0, Registry.props)
	check_equal(state.items.size(), 1)
	check(state.pick_up(1, state.items[0].uid, Vector3.ZERO), "pick up jetpack")
	check_equal(state.jetpack_fuel_of(1), 100)
	check(state.attack_of(1, false) == null and state.attack_of(1, true) == null, "jetpack has no melee attack")
	check(state.set_jetpack_fuel(1, 63), "burns fuel down to 63%")
	check_equal(state.jetpack_fuel_of(1), 63)
	check(not state.set_jetpack_fuel(1, 63), "unchanged fuel returns false")
	check(state.drop_held(1, Vector3.ZERO), "drop partially used jetpack")
	check_equal(state.jetpack_fuel_of(1), 0)
	check(state.pick_up(2, state.items[0].uid, Vector3.ZERO), "other player picks up jetpack")
	check_equal(state.jetpack_fuel_of(2), 63)
	var blasts: Array[Dictionary] = []
	check(state.set_jetpack_fuel(2, 0, blasts, 0.0), "rare jetpack reaches 0% without ever exploding")
	check(blasts.is_empty() and state.held_item(2).id == &"jetpack", "rare jetpack stays intact at 0%")
	check_equal(state.jetpack_fuel_of(2), 0)
	# Uncommon propane jetpack: auto-fires and has a 50% chance to explode at 0%.
	check_equal(Registry.props[&"propane_jetpack_crate"].rarity, PropDef.Rarity.UNCOMMON)
	check(Registry.items[&"propane_jetpack"].jetpack_auto, "propane jetpack auto-fires when selected")
	state.give_item(1, &"propane_jetpack", Vector3.ZERO)
	check(state.set_jetpack_fuel(1, 0, blasts, 0.5), "propane jetpack survives at roll 0.5")
	check(blasts.is_empty() and state.held_item(1).id == &"propane_jetpack", "stays intact on 0.5")
	state.drop_held(1, Vector3.ZERO)
	state.give_item(1, &"propane_jetpack", Vector3.ZERO)
	check(state.set_jetpack_fuel(1, 0, blasts, 0.49), "propane jetpack explodes at roll 0.49")
	check_equal(blasts.size(), 1)
	check_equal([blasts[0].id, blasts[0].by, blasts[0].holder], [&"propane_jetpack", 1, 1])
	check(state.held_item(1) == null, "exploded propane jetpack cleared from slot")
	map.free()


func test_sitting_out_of_a_match() -> void:
	var state := _match_with(3)
	check(state.sit_out(3, true), "asked to sit out")
	check_equal(state.playing_count(), 2)
	check(state.start_match(Registry.props), "the other two can play")
	check(not state.players.has(3) and state.spectators.has(3), "not in the match")
	check_equal(state.offers.size(), 2 + state.rules.spare_offers)
	state.remove_player(2)
	state.tick(0.1, Registry.props)
	check_equal(state.phase, Phase.LOBBY)
	check(state.players.has(3) and state.spectators.is_empty(), "back in the lobby")
	check(not state.can_start(), "still sitting out, so only one would play")


func _tdm_match(player_count := 4, by_score := false) -> MatchState:
	var state := MatchState.new(Registry.modes[&"team_deathmatch"].rules, TeamDeathmatchObjective.new())
	state.change_setting(&"first_to_score", float(by_score))
	for id in range(1, player_count + 1):
		state.add_player(id, "P%d" % id, OUTFIT)
	state.start_match(Registry.props)
	return state


## Runs both draws without anyone choosing, up to where the fight really starts.
func _tdm_fight(state: MatchState) -> void:
	state.tick(state.time_left + 0.1, Registry.props)
	state.tick(state.time_left + 0.1, Registry.props)
	state.tick(state.time_left + 0.1, Registry.props)
	state.tick(state.hold_left + 0.1, Registry.props)


func test_team_deathmatch_draws_props_then_weapons() -> void:
	check_equal(Registry.playable_maps(&"team_deathmatch"), [&"cloud_clash", &"farm_fight", &"fast_food_feud"])
	check(&"farm_fight" not in Registry.playable_maps(&"normal"), "only for Team Deathmatch")
	var state := _tdm_match()
	check_equal([state.phase, state.team_ids(0).size(), state.team_ids(1).size()], [Phase.PICK, 2, 2])
	for offer: Dictionary in state.offers:
		var item: ItemDef = Registry.items.get(Registry.props[offer.id].item)
		check(item == null or not item.is_loot and not item.is_person, "%s needs a finish" % offer.id)
	state.tick(state.time_left + 0.1, Registry.props)
	check_equal(state.phase, Phase.PLACE)
	state.add_player(5, "Late", OUTFIT)
	check(state.team_of(5) >= 0, "joining during the draws gives a team")
	state.tick(state.time_left + 0.1, Registry.props)
	check(state.is_weapon_pick() and state.offers.size() >= 5, "a weapon each")
	for offer: Dictionary in state.offers:
		check(state.is_builder_weapon(Registry.props[offer.id]), "%s is no weapon" % offer.id)
	state.tick(state.rules.roll_seconds + 0.1, Registry.props)
	check(state.pick_prop(1, 0) and not state.pick_prop(1, 1) and not state.pick_prop(2, 0), "one each, first come first served")
	check_equal(state.players[1].slots[0], Registry.props[state.offers[0].id].item)
	var copy := MatchState.new(state.rules, TeamDeathmatchObjective.new())
	copy.from_dict(state.to_dict())
	check(copy.is_weapon_pick() and copy.team_of(1) == state.team_of(1), "clients know all that")
	state.tick(state.time_left + 0.1, Registry.props)
	check(state.phase == Phase.FIGHT and not state.weapon_pick, "then they fight")
	check(state.players.values().all(func(p: Dictionary) -> bool: return p.slots[0] != &""), "the slow get what is left")


func test_clothes_of_a_chain_choose_the_team_on_fast_food_feud() -> void:
	var clothes := [{hat = &"ivory_keep_visor"}, {upper = &"female/custard_cone"}, {upper = &"colbys_polo", lower = &"khakis"}, {lower = &"khakis"}, {hat = &"colbys_visor", upper = &"ivory_keep_polo"}, {}]
	var state := MatchState.new(Registry.modes[&"team_deathmatch"].rules, TeamDeathmatchObjective.new())
	state.next_map = &"fast_food_feud"
	check_equal(clothes.map(state.dressed_for), [0, 1, 1, -1, -1, -1])
	for time in 10: # The split is random.
		for id in state.players.keys():
			state.remove_player(id)
		for i in clothes.size():
			state.add_player(i + 1, "P%d" % i, OUTFIT.merged(clothes[i], true))
		state.open_lobby()
		state.start_match(Registry.props)
		check_equal([state.team_of(1), state.team_of(2), state.team_of(3)], [0, 1, 1])
		check_equal(state.team_ids(0).size(), 3)
	# The teams stay even, also if everyone is dressed for the same one, and when some leave.
	for id in 3:
		state.players[id + 4].outfit = OUTFIT.merged(clothes[1], true)
	state.open_lobby()
	state.start_match(Registry.props)
	check_equal([state.team_of(1), state.team_ids(0).size()], [0, 3])
	state.next_map = &"farm_fight"
	check_equal(state.dressed_for(state.players[1].outfit), -1)


func test_team_deathmatch_scores_kills_and_rounds() -> void:
	var state := _tdm_match()
	_tdm_fight(state)
	var red := state.team_ids(0)
	var blue := state.team_ids(1)
	state.damage(red[0], 999, red[1])
	state.tick(0.1, Registry.props)
	check(state.phase == Phase.FIGHT and state.players[red[1]].kills == 0, "killing a teammate scores nothing")
	state.damage(blue[0], 999, red[1])
	state.damage(blue[1], 999)
	state.tick(0.1, Registry.props)
	check_equal([state.phase, state.scored_team, state.team_scores], [Phase.SCORE, 0, [6, 0]])
	# Time running out gives the kills, but nobody the round.
	state.tick(state.time_left + 0.1, Registry.props)
	check_equal([state.phase, state.round_number], [Phase.PICK, 2])
	_tdm_fight(state)
	state.damage(red[0], 999, blue[0])
	state.tick(state.time_left + 0.1, Registry.props)
	check_equal([state.phase, state.scored_team, state.team_scores], [Phase.SCORE, -1, [6, 1]])
	check_equal([state.kills_in_match(red[1]), state.kills_in_match(blue[0]), state.kills_in_match(red[0])], [1, 1, 0])


func test_team_deathmatch_ends_after_rounds_or_points() -> void:
	for by_score: bool in [false, true]:
		var state := _tdm_match(2, by_score)
		check_equal(state.win_goal(), state.rules.win_score if by_score else 0)
		while state.phase == Phase.PICK and state.round_number < 20:
			_tdm_fight(state)
			state.damage(state.team_ids(1)[0], 999, state.team_ids(0)[0])
			state.tick(0.1, Registry.props)
			state.tick(state.time_left + 0.1, Registry.props)
		check_equal([state.phase, state.round_number], [Phase.MATCH_OVER, ceili(state.rules.win_score / 6.0) if by_score else state.rules.rounds])
		check_equal(state.winners(), state.team_ids(0))


func test_team_deathmatch_evens_out_teams_and_keeps_sheds_clear() -> void:
	var state := _tdm_match(6)
	for id: int in state.team_ids(0).slice(0, 2):
		state.remove_player(id)
	_tdm_fight(state)
	state.tick(state.time_left + 0.1, Registry.props)
	state.tick(state.time_left + 0.1, Registry.props)
	check_equal([state.team_ids(0).size(), state.team_ids(1).size()], [2, 2])
	for id: StringName in Registry.playable_maps(&"team_deathmatch"):
		var map: MapRoot = Registry.maps[id].scene.instantiate()
		if map.has_node(^"Feud"):
			map.get_node(^"Feud").call(&"_ready") # It is built in code.
		for team in 2:
			var clear := map.keep_clear[team]
			check_equal(map.team_spawn_transforms(team).size(), 4)
			for spawn in map.team_spawn_transforms(team):
				check(clear.has_point(spawn.origin), "%s: nothing can be built where they start" % id)
			# From deep inside to well out in the open, towards the other team.
			var way := 1.0 if team == 0 else -1.0
			var edge := clear.end.x if team == 0 else clear.position.x
			var ramp: PropDef = Registry.props[&"ramp"]
			for z in [-10.0, -2.0, 6.0]:
				for x in [1.0, 5.0]:
					check(not state.can_place(ramp, ramp.cell_at(Vector3(edge - way * x, 0.02, z)), 0, map), "%s: %s m inside the barrier" % [id, x])
			var fits := 0
			for z in range(-14, 15, 4):
				fits += int(state.can_place(ramp, ramp.cell_at(Vector3(edge + way * 5.0, 0.02, z)), 0, map))
			check(fits >= 4, "%s: only %d places for a ramp outside of it" % [id, fits])
		map.free()
