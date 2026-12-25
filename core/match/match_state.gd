class_name MatchState
extends RefCounted
## The rules of a match as plain data: no nodes, no networking, fully testable.
## Only the server changes it. Clients receive copies through from_dict().

enum Phase { LOBBY, PLACE, FIGHT, SCORE, MATCH_OVER }

var rules: MatchRules
var objective: Objective
var phase := Phase.LOBBY
var round_number := 0
## Seconds left in the phase. Zero or less means the phase has no timer.
var time_left := 0.0
## peer id -> {name, score, health, alive, prop, placed}
var players: Dictionary = {}
## [{uid, id, cell, rot, owner}]
var props: Array = []

var _next_uid := 1
var _rng := RandomNumberGenerator.new()


func _init(match_rules: MatchRules = null, match_objective: Objective = null) -> void:
	rules = match_rules if match_rules else MatchRules.new()
	objective = match_objective if match_objective else LastStandingObjective.new()


func add_player(id: int, player_name: String) -> void:
	# Anyone joining mid-match waits for the next round.
	players[id] = {
		name = player_name, score = 0, health = 0, alive = false, prop = &"", placed = true,
	}


func remove_player(id: int) -> void:
	players.erase(id)


func living_ids() -> Array:
	return players.keys().filter(func(id: int) -> bool: return players[id].alive)


func can_start() -> bool:
	return phase in [Phase.LOBBY, Phase.MATCH_OVER] and players.size() >= rules.min_players


func start_match(prop_defs: Dictionary) -> bool:
	if not can_start():
		return false
	props.clear()
	round_number = 0
	for player: Dictionary in players.values():
		player.score = 0
	_begin_place(prop_defs)
	return true


## Advances timers. Returns true when something changed that clients must hear about.
func tick(delta: float, prop_defs: Dictionary) -> bool:
	if phase in [Phase.LOBBY, Phase.MATCH_OVER]:
		return false
	time_left -= delta
	if players.size() < rules.min_players:
		_set_phase(Phase.LOBBY, 0.0)
		return true
	match phase:
		Phase.PLACE:
			if time_left <= 0.0 or players.values().all(func(p: Dictionary) -> bool: return p.placed):
				_begin_fight()
				return true
		Phase.FIGHT:
			if time_left <= 0.0 or objective.is_fight_over(self):
				objective.award_points(self)
				_set_phase(Phase.SCORE, rules.score_seconds)
				return true
		Phase.SCORE:
			if time_left <= 0.0:
				if round_number >= rules.rounds:
					_set_phase(Phase.MATCH_OVER, 0.0)
				else:
					_begin_place(prop_defs)
				return true
	return false


func can_place(def: PropDef, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	var taken := {}
	for placed: Dictionary in props:
		var placed_def: PropDef = Registry.props[placed.id]
		for used in Grid.occupied_cells(placed_def.size, placed.cell, placed.rot):
			taken[used] = true
	for used in map.protected_cells():
		taken[used] = true
	for wanted in Grid.occupied_cells(def.size, cell, rot):
		if taken.has(wanted):
			return false
		for axis in 3:
			if wanted[axis] < map.build_min[axis] or wanted[axis] >= map.build_max[axis]:
				return false
	return true


## Places the prop this player was dealt. Returns false if it isn't allowed.
func place_prop(player_id: int, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	if phase != Phase.PLACE or not players.has(player_id):
		return false
	var player: Dictionary = players[player_id]
	if player.placed or not can_place(Registry.props[player.prop], cell, rot, map):
		return false
	props.append({uid = _next_uid, id = player.prop, cell = cell, rot = posmod(rot, 4), owner = player_id})
	_next_uid += 1
	player.placed = true
	return true


## Returns true if the player took damage.
func damage(player_id: int, amount: int) -> bool:
	if phase != Phase.FIGHT or not players.has(player_id) or not players[player_id].alive:
		return false
	var player: Dictionary = players[player_id]
	player.health = maxi(0, player.health - amount)
	player.alive = player.health > 0
	return true


func to_dict() -> Dictionary:
	return {
		phase = phase, round_number = round_number, time_left = time_left,
		players = players.duplicate(true), props = props.duplicate(true),
	}


func from_dict(data: Dictionary) -> void:
	phase = data.phase
	round_number = data.round_number
	time_left = data.time_left
	players = data.players
	props = data.props


func _begin_place(prop_defs: Dictionary) -> void:
	round_number += 1
	for player: Dictionary in players.values():
		player.prop = _deal(prop_defs)
		player.placed = player.prop == &""
		player.alive = false
	_set_phase(Phase.PLACE, rules.place_seconds)


func _begin_fight() -> void:
	for player: Dictionary in players.values():
		player.health = rules.max_health
		player.alive = true
	_set_phase(Phase.FIGHT, rules.fight_seconds)


func _set_phase(next: Phase, seconds: float) -> void:
	phase = next
	time_left = seconds


func _deal(prop_defs: Dictionary) -> StringName:
	var total := 0.0
	for def: PropDef in prop_defs.values():
		total += def.weight
	var roll := _rng.randf() * total
	for id: StringName in prop_defs:
		roll -= prop_defs[id].weight
		if roll <= 0.0:
			return id
	return &""
