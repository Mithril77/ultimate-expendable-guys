class_name MatchState
extends RefCounted
## The rules of a match as plain data: no nodes, no networking, fully testable.
## Only the server changes it. Clients receive copies through from_dict().

## What an empty hand attacks with.
const UNARMED := preload("res://core/player/unarmed.tres")
const LOOSE_DROP_HEIGHT := 1.0
const CHEST_MIDDLE := 0.22 ## Above its bottom, and about a bomb's.
const BOMB_MIDDLE := 0.43 ## Middle of a standing bomb barrel above its bottom.
const BOMB_RADIUS := 0.35
const SMALL_ITEM_RADIUS := 0.25
const LAID_MIDDLE := 0.15 ## Of a weapon that lies on something.
const PIG_MIDDLE := 0.36 ## Above its feet.
const BODY := &"body" ## In the slot of someone carrying a body. Match knows whose.
## The most of a prop that may be inside the map. Above 0 because the map's edges are ragged.
const MAX_INSIDE := 0.3

const TURN_SECONDS := 2.0 ## That the infected lie dead before they get up as an enemy.
const CROWDED := 0.45 ## Metres between enemies that come out at the same spot.
const LOBBY_RESPAWN := 2.0 ## Seconds until someone who fell out of the lobby is back.
const KILLING_SPREE := 8 ## Kills by one player in a match that a map can have an achievement for. Team Deathmatch has 5 rounds without respawns, so about 5 is usual.

enum Phase { LOBBY, PICK, PLACE, FIGHT, SCORE, MATCH_OVER }
## How a body dies. Normal ones just go limp; dismembered ones lose a limb or a few first; burned ones turn to smoking charcoal.
enum Death { NORMAL, DISMEMBERED, BURNED }

const BUILDER_PICK_SECONDS := 4.0 ## Added to the pick time for each prop after a builder's first.

var rules: MatchRules
var objective: Objective
var phase := Phase.LOBBY
var round_number := 0
## Which pick and place this is before the round's fight, from 1 to `rules.placement_rounds`.
var placement_round := 0
## Seconds left in the phase. Zero or less means the phase has no timer.
var time_left := 0.0
## In the lobby: the map the host has chosen, and what they have changed in the rules, by name.
var next_map := &""
var settings: Dictionary[StringName, float] = {}
## The host has pressed start, so the next tick begins the match. Only the server knows.
var starting := false
## peer id -> {name, score, earned, health, alive, death, finished, kills, prop, laid, placed, slots, fired, active, outfit, hat, chest_from, looted, bomb, pig, brought, statuses, turning, back, draw, hand, held}
## draw: a builder's own offers in Builder vs Runners. hand: what they took from it, as {id, laid}, &"" once all put up. held: the one being placed.
## earned: where their score came from: [[round, kind, points]], with the kinds in ScoreScroll.KINDS.
## slots: the items they carry, as many as `rules.slots`, &"" for none. fired: how many shots, or placements of a prop, each of them has used, or the uid of the brick that a C4 trigger sets off. active: the slot in hand. An empty hand is "unarmed".
## prop: what they picked last. laid: how many of it they have placed. placed: they are done placing. hat: the item on their head, &"" for none.
## chest_from: uid of the prop the chest or princess in hand came from. looted: the chest they got this round, or &"".
## bomb: {fuse, by} while they hold a lit one: seconds left, and who lit it. Otherwise empty.
## statuses: the buffs and debuffs they have: id -> {left, wait, by}: seconds left, seconds until it next hurts, and who gave it. See StatusDef.
## An infection also has {home}, like the enemy it came from. turning: {id, left, by, home} of the dead who become an enemy: which, and in how many seconds. Otherwise empty.
## pig: {health, out, statuses} of the pig in hand, and the look of a princess, a random number that picks her colours. She is `caged` until someone smashes her cage. out: seconds left knocked out. Otherwise empty. brought: the pig or princess they finished with, alive, or &"".
## death: what kind their last one was.
## ready: they have pressed the button in the lobby. back: seconds until they are, after falling out of it.
## outfit: see Outfit. Everyone gets their own hat back each round.
var players: Dictionary = {}
var spectators := {} ## Those sitting this match out, kept out of `players` so that no rule counts them.
## This round's choices: [{id, taken_by}], where taken_by is 0 while free.
var offers: Array = []
## [{uid, id, cell, rot, owner, health}]. Broken ones, with no health, stay listed: they return next round.
## `looted` is true once someone has got the chest that stood on it. Those that grow also have {kills}: how many players died infected by their enemies in this match.
var props: Array = []
## Items lying around to be picked up: [{uid, id, at, yaw}]
## Chests also have {from}: uid of the prop they came from.
## Used crossbows also have {fired}: how many shots are gone.
## Lit bombs and thrown grenades also have {fuse, by}, as in players, and `thrown` if they go off when they hit something. So do thrown potions, but no fuse.
## Thrown C4 also has {armed, by}: who threw it. Nobody can pick that up.
## Pigs also have {pig}, as in players. Enemies are pigs that also have {owner}: who placed the prop they came out of,
## and {home}, its uid, if it grows. {who} in the {pig} of an enemy is the dead player that it was.
## Anything a Magic Cannon has swallowed also has {inside}, and a pig in the barrel of a Pig Cannon {loaded}, the uid of that.
## Awake pigs, and everything that has been let go of or knocked off its prop, also have {turn, push}: at is their middle, and Match keeps
## at and turn up to date while they tumble. push is the speed they start with.
var items: Array = []
## Seconds until everyone is dealt another item, in modes that do.
var next_deal := 0.0
## Seconds of fighting this match in modes that hand out items, which is what raises their rarity. Only the server rolls.
var dealing_seconds := 0.0
## Seconds left before players may move or act at the start of a fight.
var hold_left := 0.0
## Builder vs Runners: peer ids of the builders, the runners' collective score and history, the target score,
## and this round's gear pool for runners.
var builder_ids: Array = []
var builder_draw := 0 ## How many props each builder takes from their draw this round.
var team_score := 0
var team_earned: Array = []
var score_goal := 0
var runner_offers: Array = []
var runner_pick_left := 0.0
var weapon_pick := false
## Modes with teams: [Red, Blue] scores and score histories, and which team scored or won this round (-1 until one does).
var team_scores: Array = [0, 0]
var teams_earned: Array = [[], []]
var scored_team := -1
var scored_points := 0
## Server only: how many players this fight began with.
var fighters := 0
## Server only. 0 until someone finishes this round.
var first_finisher := 0
## Everyone who has finished this round alive, in order.
var finishers: Array = []

## Server only: prop uid -> the uids of the props touching it.
var _joined: Dictionary[int, Array] = {}
## Server only: uids of the props that touch the map, or float.
var _anchors: Dictionary[int, bool] = {}
var _next_uid := 1
var _rng := RandomNumberGenerator.new()


func _init(match_rules: MatchRules = null, match_objective: Objective = null) -> void:
	rules = match_rules if match_rules else MatchRules.new()
	objective = match_objective if match_objective else LastStandingObjective.new()


func add_player(id: int, player_name: String, outfit: Dictionary = Outfit.DEFAULT) -> void:
	# Anyone joining mid-match waits for the next round.
	players[id] = {
		name = player_name, score = 0, earned = [], team = -1, health = 0, alive = false, death = Death.NORMAL, finished = false, kills = 0, prop = &"", laid = 0, placed = true,
		picked_item = false, in_round = false,
		slots = _per_slot(&""), fired = _per_slot(0), active = 0, outfit = outfit, hat = outfit.hat,
		chest_from = 0, looted = &"", bomb = {}, pig = {}, brought = &"", statuses = {}, turning = {}, back = 0.0, skating = false, sit_out = false,
		tricks = 0, trick = "", draw = [], hand = [], held = 0,
	}
	if rules.team_deathmatch and phase != Phase.LOBBY:
		_join_team(players[id])
	if phase == Phase.LOBBY:
		_wake_in_lobby(players[id])


func _per_slot(what: Variant) -> Array:
	var all := []
	all.resize(rules.slots)
	all.fill(what)
	return all


func remove_player(id: int) -> void:
	players.erase(id)
	spectators.erase(id)


## Sitting out takes effect when the next match starts, and they are back in the lobby after it.
func sit_out(id: int, out: bool) -> bool:
	var player: Dictionary = players.get(id, spectators.get(id, {}))
	if player.is_empty() or player.sit_out == out:
		return false
	player.sit_out = out
	return true


## How many of those in the lobby would play a match started now.
func playing_count() -> int:
	return players.values().filter(func(player: Dictionary) -> bool: return not player.sit_out).size()


func living_ids() -> Array:
	return players.keys().filter(func(id: int) -> bool: return players[id].alive)


func is_builder(id: int) -> bool:
	return rules.builder_vs_runners and id in builder_ids


func is_runner(id: int) -> bool:
	return rules.builder_vs_runners and not builder_ids.is_empty() and players.has(id) and id not in builder_ids


## Whether they are behind the gate while the builder builds. That ends with the countdown before the gate opens.
func is_waiting_runner(id: int) -> bool:
	return is_runner(id) and phase in [Phase.PICK, Phase.PLACE]


## The builders who are still in the match.
func present_builder_ids() -> Array:
	return builder_ids.filter(func(id: int) -> bool: return players.has(id))


func builder_names() -> String:
	var names := PackedStringArray()
	for id: int in present_builder_ids():
		names.append(players[id].name)
	return " & ".join(names) if not names.is_empty() else "Builder"


func runner_ids() -> Array:
	return players.keys().filter(is_runner)


func team_of(id: int) -> int:
	return players.get(id, {}).get("team", -1)


func team_ids(team: int) -> Array:
	return players.keys().filter(func(id: int) -> bool: return players[id].get("team", -1) == team)


static func team_name(team: int) -> String:
	return "Red" if team == 0 else "Blue"


func placement_limit() -> int:
	return 1 if rules.builder_vs_runners else rules.placement_rounds # Builders take all their props in one go.


func win_goal() -> int:
	if rules.race: # Only winning every round gets there, so all of them are raced.
		return (rules.place_points[0] + rules.trick_points) * rules.rounds
	if rules.deal_seconds > 0.0 and rules.rounds > 0: # The same for being the last one standing.
		return rules.win_points * rules.rounds
	if rules.team_deathmatch and not rules.first_to_score:
		return 0 # The rounds just run out.
	return score_goal if rules.builder_vs_runners else rules.win_score


func runners_won() -> bool:
	return rules.builder_vs_runners and team_score >= score_goal


func award(id: int, kind: StringName, points: int) -> void:
	if points > 0:
		players[id].score += points
		players[id].earned.append([round_number, kind, points])


## Kills in all the rounds of this match that have been scored.
func kills_in_match(id: int) -> int:
	return players[id].earned.filter(func(entry: Array) -> bool: return entry[1] == &"kill").size()


func award_team(kind: StringName, points: int) -> void:
	if points > 0:
		team_score += points
		team_earned.append([round_number, kind, points])


func award_side(team: int, kind: StringName, points: int) -> void:
	if points > 0 and team in [0, 1]:
		team_scores[team] += points
		teams_earned[team].append([round_number, kind, points])


## Records a basket for `team` (0 = Red, 1 = Blue) during a Pig Basketball fight.
func score_basket(team: int, points := 1) -> bool:
	if not rules.pig_basketball or phase != Phase.FIGHT or hold_left > 0.0 or scored_team >= 0 or team not in [0, 1]:
		return false
	scored_team = team
	scored_points = maxi(1, points)
	return true


## Spawns a live wandering pig at `at` (ground level), used at the start of each Pig Basketball round.
func spawn_pig(at: Vector3, yaw := 0.0) -> void:
	_add_item(&"pig", at + Vector3.UP * PIG_MIDDLE, yaw)
	_loosen(items[-1], Vector3.ZERO)


## Spawns one random weapon or potion at each spot once `round_number >= rules.gear_from_round`.
func spawn_court_gear(prop_defs: Dictionary, spots: Array[Vector3]) -> void:
	if rules.gear_from_round <= 0 or round_number < rules.gear_from_round or spots.is_empty():
		return
	var gear := {}
	for id: StringName in prop_defs:
		if is_weapon_or_potion(prop_defs[id]):
			gear[id] = prop_defs[id]
	if gear.is_empty():
		return
	for spot in spots:
		var prop_id := _random_prop(gear)
		_add_item(prop_defs[prop_id].item, spot + Vector3.UP * LAID_MIDDLE, 0.0)
		_loosen(items[-1], Vector3.ZERO)


## Which of the two teams leads, or -1 if tied.
func winning_team() -> int:
	if team_scores[0] > team_scores[1]:
		return 0
	if team_scores[1] > team_scores[0]:
		return 1
	return -1


## Who has the most points, or 0 if that is a draw or nobody has any.
func winner() -> int:
	var best := 0
	var leader := 0
	for id: int in players:
		if players[id].score > best:
			best = players[id].score
			leader = id
		elif players[id].score == best:
			leader = 0
	return leader


## Every player who won the match and earns a prize chest.
func winners() -> Array[int]:
	var result: Array[int] = []
	if rules.builder_vs_runners:
		if runners_won():
			result.assign(runner_ids())
		else:
			result.assign(present_builder_ids())
		return result
	if rules.has_teams():
		var lead := winning_team()
		if lead >= 0:
			result.assign(team_ids(lead))
		return result
	var leader := winner()
	if leader != 0:
		result.append(leader)
	return result


## Who won the round that just ended: the last one standing, or a whole side in Builder vs Runners, where the runners need
## someone to make it alive. Only for modes with `round_chests`.
func round_winners() -> Array[int]:
	var result: Array[int] = []
	if rules.builder_vs_runners:
		if runner_ids().any(func(id: int) -> bool: return players[id].finished and players[id].alive):
			result.assign(runner_ids())
		else:
			result.assign(present_builder_ids())
	elif rules.deal_seconds > 0.0 and living_ids().size() == 1:
		result.assign(living_ids())
	return result


func has_winner() -> bool:
	if rules.builder_vs_runners:
		return team_score >= score_goal
	if rules.pig_basketball:
		return team_scores[0] >= rules.win_score or team_scores[1] >= rules.win_score
	if rules.team_deathmatch: # Both can get there in the same round. If that is a tie, they play on.
		return rules.first_to_score and team_scores.max() >= rules.win_score and winning_team() >= 0
	return players.values().any(func(p: Dictionary) -> bool: return p.score >= win_goal())


func is_last_round() -> bool:
	return rules.rounds > 0 and round_number >= rules.rounds and not (rules.team_deathmatch and rules.first_to_score)


## Counts a landed combo towards this round's trick points. `text` says what was in it.
func add_tricks(player_id: int, points: int, text: String) -> void:
	players[player_id].tricks += points
	players[player_id].trick = text


## Everyone who finished this race with the most trick points, usually just one. Nobody, if there were none.
func best_tricksters() -> Array:
	var racers := finishers.filter(func(id: int) -> bool: return players.has(id))
	var most: int = racers.reduce(func(top: int, id: int) -> int: return maxi(top, players[id].tricks), 0)
	return racers.filter(func(id: int) -> bool: return most > 0 and players[id].tricks == most)


## What finishing a race in this place is worth, counting from 1.
func points_for_place(place: int) -> int:
	return rules.place_points[mini(place, rules.place_points.size()) - 1]


## Clears the board and brings everyone to the lobby.
func open_lobby() -> void:
	props.clear()
	items.clear()
	offers.clear()
	_forget_teams()
	_joined.clear()
	_anchors.clear()
	starting = false
	players.merge(spectators)
	spectators.clear()
	for player: Dictionary in players.values():
		_wake_in_lobby(player)
	_set_phase(Phase.LOBBY, 0.0)


## Clears everything that only the modes with teams use.
func _forget_teams() -> void:
	runner_offers.clear()
	runner_pick_left = 0.0
	weapon_pick = false
	builder_ids.clear()
	team_score = 0
	team_earned.clear()
	score_goal = 0
	team_scores = [0, 0]
	teams_earned = [[], []]
	scored_team = -1
	scored_points = 0
	for player: Dictionary in players.values():
		player.team = -1


func _wake_in_lobby(player: Dictionary) -> void:
	player.merge({health = rules.max_health, alive = true, finished = false, prop = &"", placed = true, picked_item = false, in_round = false, slots = _per_slot(&""), fired = _per_slot(0),
		active = 0, hat = player.outfit.hat, bomb = {}, pig = {}, statuses = {}, turning = {}, back = 0.0, draw = [], hand = [], held = 0}, true)


## Changes one of MatchRules.SETTINGS for as long as the host stays in this mode.
func change_setting(setting: StringName, value: float) -> void:
	if settings.get(setting) == value:
		return
	if settings.is_empty():
		rules = rules.duplicate() # The mode's own stay as they are.
	settings[setting] = value
	rules.set(setting, value)


## Starts the match with the next tick.
func request_start() -> bool:
	if phase != Phase.LOBBY or starting or not can_start():
		return false
	starting = true
	return true


## Only in the lobby, or right after it for someone who was still at the wardrobe when the match began.
func dress(player_id: int, outfit: Dictionary) -> bool:
	var player: Dictionary = players.get(player_id, spectators.get(player_id, {}))
	if player.is_empty() or phase != Phase.LOBBY and not (phase == (Phase.FIGHT if rules.deal_seconds > 0.0 else Phase.PICK) and round_number == 1):
		return false
	player.outfit = outfit
	player.hat = outfit.hat
	return true


## Counts down for those who fell out of the lobby. Returns the ids of those who are back.
func revive(delta: float) -> Array[int]:
	var revived: Array[int] = []
	if phase != Phase.LOBBY:
		return revived
	for id: int in players:
		var player: Dictionary = players[id]
		if player.alive:
			continue
		player.back -= delta
		if player.back <= 0.0:
			_wake_in_lobby(player)
			revived.append(id)
	return revived


## How dark the screen is after a fight, from 0 to 1. The scores come up once it is 1.
func darkness() -> float:
	if phase == Phase.SCORE:
		return 1.0 - clampf((time_left - rules.score_seconds) / maxf(rules.fade_seconds, 0.01), 0.0, 1.0)
	return 1.0 if phase == Phase.MATCH_OVER else 0.0


func can_start() -> bool:
	return phase in [Phase.LOBBY, Phase.MATCH_OVER] and playing_count() >= rules.min_players


func start_match(prop_defs: Dictionary) -> bool:
	if not can_start():
		return false
	props.clear()
	_joined.clear()
	_anchors.clear()
	round_number = 0
	dealing_seconds = 0.0
	_forget_teams()
	for id: int in players.keys():
		if players[id].sit_out:
			spectators[id] = players[id]
			players.erase(id)
	if rules.builder_vs_runners:
		var ids := players.keys()
		for i in clampi(rules.builders, 1, maxi(1, ids.size() - 1)):
			builder_ids.append(ids.pop_at(_rng.randi_range(0, ids.size() - 1)))
		score_goal = rules.win_score * maxi(1, runner_ids().size())
	for player: Dictionary in players.values():
		player.score = 0
		player.earned = []
	if rules.has_teams():
		var ids := players.keys()
		for i in range(ids.size() - 1, 0, -1):
			var j := _rng.randi_range(0, i)
			var swap: Variant = ids[i]
			ids[i] = ids[j]
			ids[j] = swap
		var rest: Array = []
		for id: int in ids: # Whoever is dressed for a side goes there, while there is room. The others fill up the teams.
			var side := dressed_for(players[id].outfit)
			if side >= 0 and team_ids(side).size() < ceili(ids.size() / 2.0):
				players[id].team = side
			else:
				rest.append(id)
		for id: int in rest:
			players[id].team = _smaller_team(players[id])
	_begin_pick(prop_defs)
	return true


## Advances timers. Returns true when something changed that clients must hear about.
func tick(delta: float, prop_defs: Dictionary) -> bool:
	if phase == Phase.LOBBY:
		if not starting:
			return false
		starting = false
		return start_match(prop_defs)
	if players.size() < rules.min_players or rules.builder_vs_runners and present_builder_ids().is_empty():
		open_lobby()
		return true
	if phase == Phase.FIGHT and hold_left > 0.0:
		hold_left = maxf(hold_left - delta, 0.0)
		return hold_left <= 0.0
	var gear_changed := false
	if rules.builder_vs_runners and phase in [Phase.PICK, Phase.PLACE] and runner_pick_left > 0.0:
		runner_pick_left = maxf(runner_pick_left - delta, 0.0)
		if runner_pick_left <= 0.0:
			gear_changed = _assign_leftover_gear()
	time_left -= delta
	match phase:
		Phase.PICK:
			if time_left <= 0.0 or players.keys().all(_is_done_picking):
				if is_weapon_pick():
					_begin_fight()
				else:
					_begin_place()
				return true
		Phase.PLACE:
			if time_left <= 0.0 or players.values().all(func(p: Dictionary) -> bool: return p.placed):
				if placement_round < placement_limit():
					_deal(prop_defs)
				elif (rules.builder_vs_runners or rules.team_deathmatch) and _deal_weapons(prop_defs):
					pass
				else:
					_begin_fight()
				return true
		Phase.FIGHT:
			if rules.fight_seconds > 0.0 and time_left <= 0.0 or objective.is_fight_over(self):
				objective.award_points(self)
				_set_phase(Phase.SCORE, rules.fade_seconds + rules.score_seconds)
				return true
		Phase.SCORE:
			if time_left <= 0.0:
				if is_last_round() or has_winner():
					_set_phase(Phase.MATCH_OVER, rules.over_seconds)
				else:
					_begin_pick(prop_defs)
				return true
		Phase.MATCH_OVER:
			if time_left <= 0.0:
				open_lobby()
				return true
	return gear_changed


## False while the props are still rolling around in the tray.
func can_pick() -> bool:
	return phase == Phase.PICK and time_left <= pick_time()


## How long there is to pick. Builders get longer, the more props they take.
func pick_time() -> float:
	var extra := maxi(0, builder_draw - 1) if rules.builder_vs_runners and not weapon_pick else 0
	return rules.pick_seconds + extra * BUILDER_PICK_SECONDS


## True during the weapon roll after the prop placements: the builder's, or everyone's in Team Deathmatch.
func is_weapon_pick() -> bool:
	return phase == Phase.PICK and weapon_pick


## False while the runners' weapons and potions are still rolling around in their tray.
func can_pick_runner() -> bool:
	return rules.builder_vs_runners and phase in [Phase.PICK, Phase.PLACE] and not runner_offers.is_empty() and runner_pick_left <= rules.pick_seconds


## Whether this prop brings something that can drop straight into a runner's inventory: a weapon, a potion, or something
## to get around with, like a jetpack.
func is_runner_gear(def: PropDef) -> bool:
	if def.weight <= 0.0 or def.item == &"" or not Registry.items.has(def.item):
		return false
	var item: ItemDef = Registry.items[def.item]
	return not item.in_arms and not item.is_loot and item.animal_health <= 0


func is_weapon_or_potion(def: PropDef) -> bool:
	return is_runner_gear(def) and (Registry.items[def.item].light != null or Registry.items[def.item].heavy != null or not Registry.items[def.item].drinks.is_empty())


## Whether this prop brings a weapon (not a potion) for the builder's weapon roll.
func is_builder_weapon(def: PropDef) -> bool:
	return is_weapon_or_potion(def) and Registry.items[def.item].drinks.is_empty()


## First come, first served. Returns false if the choice isn't allowed.
func pick_prop(player_id: int, index: int) -> bool:
	if is_runner(player_id):
		return pick_runner_item(player_id, index)
	if not can_pick() or not players.has(player_id) or _is_done_picking(player_id):
		return false
	if is_builder(player_id) and not is_weapon_pick():
		return _pick_from_draw(player_id, index)
	if index < 0 or index >= offers.size() or offers[index].taken_by != 0:
		return false
	if is_weapon_pick():
		offers[index].taken_by = player_id
		_grant_gear(player_id, offers[index].id)
		return true
	if not rules.pick_any:
		offers[index].taken_by = player_id
	players[player_id].prop = offers[index].id
	return true


func _pick_from_draw(player_id: int, index: int) -> bool:
	var player: Dictionary = players[player_id]
	if index < 0 or index >= player.draw.size() or player.draw[index].taken_by != 0:
		return false
	player.draw[index].taken_by = player_id
	player.hand.append({id = player.draw[index].id, laid = 0})
	return true


## Switches to another of the props a builder still has to place.
func hold_prop(player_id: int, index: int) -> bool:
	if phase != Phase.PLACE or not players.has(player_id):
		return false
	var player: Dictionary = players[player_id]
	if player.placed or index < 0 or index >= player.hand.size() or index == player.held or player.hand[index].id == &"":
		return false
	player.hand[player.held].laid = player.laid
	_take_in_hand(player, index)
	return true


func _take_in_hand(player: Dictionary, index: int) -> void:
	player.held = index
	player.prop = player.hand[index].id
	player.laid = player.hand[index].laid


## Lets a runner pick a weapon or potion from this round's special pool, straight into their inventory.
func pick_runner_item(player_id: int, index: int) -> bool:
	if not can_pick_runner() or not is_runner(player_id) or players[player_id].picked_item:
		return false
	if index < 0 or index >= runner_offers.size() or runner_offers[index].taken_by != 0:
		return false
	runner_offers[index].taken_by = player_id
	_grant_gear(player_id, runner_offers[index].id)
	if runner_ids().all(func(id: int) -> bool: return players[id].picked_item):
		runner_pick_left = 0.0
	return true


func _grant_gear(player_id: int, prop_id: StringName) -> void:
	_grant_item(player_id, Registry.props[prop_id].item)


func _grant_item(player_id: int, item_id: StringName) -> void:
	var player: Dictionary = players[player_id]
	player.picked_item = true
	player.slots[0] = item_id
	player.fired[0] = 0
	player.active = 0


func _finish_weapon_pick() -> void:
	for id: int in players:
		if is_runner(id) or players[id].picked_item:
			continue
		for offer: Dictionary in offers:
			if offer.taken_by == 0:
				offer.taken_by = id
				_grant_gear(id, offer.id)
				break


func _assign_leftover_gear() -> bool:
	var gave := false
	for id: int in runner_ids():
		if players[id].picked_item:
			continue
		for offer: Dictionary in runner_offers:
			if offer.taken_by == 0:
				offer.taken_by = id
				_grant_gear(id, offer.id)
				gave = true
				break
	return gave


func can_place(def: PropDef, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	var taken := {}
	for placed: Dictionary in props:
		if placed.health <= 0:
			continue
		var placed_def: PropDef = Registry.props[placed.id]
		if placed_def.is_wall:
			taken[Grid.wall_edge(placed.cell, placed.rot)] = true
			continue
		if placed_def.is_floor:
			for used in placed_def.floor_cells(placed.cell, placed.rot):
				taken[Grid.floor_side(used)] = not placed_def.is_plain_floor() or taken.get(Grid.floor_side(used), false)
			for used in placed_def.weak_cells(placed.cell, placed.rot):
				taken[used] = placed.uid
			continue
		for used in placed_def.small_cells(placed.cell, placed.rot):
			taken[used] = placed.uid
	for used in map.protected_cells():
		for small in Grid.small_cells(used):
			taken[small] = 0
		if def.is_floor and used in def.floor_cells(cell, rot):
			return false
	if def.is_floor:
		for covered in def.floor_cells(cell, rot):
			if taken.get(Grid.floor_side(covered), false) or taken.has(Grid.floor_side(covered)) and not def.goes_over_floors:
				return false
			# Not through the middle of something tall.
			for small in Grid.small_cells(covered):
				if small.y == covered.y * 2 and taken.has(small) and taken[small] == taken.get(small + Vector3i.DOWN):
					return false
	var weak := def.weak_cells(cell, rot)
	for wanted in weak:
		if taken.has(wanted) or posmod(wanted.y, 2) == 0 and wanted + Vector3i.DOWN in weak \
				and taken.has(Grid.floor_side(Vector3i(wanted.x >> 1, wanted.y >> 1, wanted.z >> 1))):
			return false
	var middles := PackedVector3Array(weak.map(func(used: Vector3i) -> Vector3: return (Vector3(used) + Vector3.ONE / 2.0) * Grid.SMALL))
	if FlatSurfaces.share_inside(middles, map.solids()) > 0.0:
		return false
	if def.is_wall and taken.has(Grid.wall_edge(cell, rot)):
		return false
	var covers := def.small_cells(cell, rot)
	for wanted in covers:
		# Walls and floors only take up one side of a tile, so they may touch anything.
		if not def.is_wall and not def.is_floor:
			if taken.has(wanted):
				return false
			if posmod(wanted.y, 2) == 0 and wanted + Vector3i.DOWN in covers \
					and taken.has(Grid.floor_side(Vector3i(wanted.x >> 1, wanted.y >> 1, wanted.z >> 1))):
				return false
		for axis in 3:
			if wanted[axis] < map.build_min[axis] * 2 or wanted[axis] >= map.build_max[axis] * 2:
				return false
	var samples := def.samples_at(cell, rot)
	for clear in map.keep_clear:
		for point in samples:
			if clear.has_point(point) or def.flies > 0 and clear.has_point(point + Vector3(def.flight(rot)) * Grid.TILE):
				return false
	if not def.is_wall and not def.is_floor or def.goes_over_floors:
		# Things that stand on the map sink a little into floors that are proud of their cell.
		samples = Transform3D(Basis.IDENTITY, Vector3(def.outward(rot)) * FlatSurfaces.TOLERANCE) * samples
	if FlatSurfaces.share_inside(samples, map.solids()) > MAX_INSIDE:
		return false
	if def.swings and not WreckingBall.has_room(def.transform_at(cell, rot), map):
		return false
	if def.flies > 0 and not def.has_clear_path(cell, posmod(rot, def.turns()), map.solids()):
		return false
	return on_floor(def, cell, rot, map) if def.needs_floor else is_held(def, cell, rot, map)


## True if this would touch the map or another prop. Nothing else can hang in mid-air, unless it floats.
func is_held(def: PropDef, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	return def.floats or _touches_map(def, cell, rot, map) or props.any(_touches.bind(def, cell, rot))


func _touches_map(def: PropDef, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	return FlatSurfaces.touch(def.solids(), def.transform_at(cell, rot), map.solids(), Transform3D.IDENTITY)


func _touches(placed: Dictionary, def: PropDef, cell: Vector3i, rot: int) -> bool:
	var other: PropDef = Registry.props[placed.id]
	if def.stands_alone or other.stands_alone or placed.health <= 0:
		return false
	return FlatSurfaces.touch(def.solids(), def.transform_at(cell, rot), other.solids(), other.transform_at(placed.cell, placed.rot))


## True if a flat surface lies under everything this prop covers, or behind it if it is on a wall.
func on_floor(def: PropDef, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	return _is_on(_surfaces(map), def, cell, rot)


## The `rot` for every floor, wall or ceiling round a cell that could hold a prop that goes on any of them.
func sides_for(def: PropDef, cell: Vector3i, map: MapRoot) -> Array[int]:
	var boxes := _surfaces(map)
	var found: Array[int] = []
	for side in Grid.SIDES.size():
		if _is_on(boxes, def, cell, side * 4):
			found.append(side * 4)
	return found


func _surfaces(map: MapRoot) -> Array[AABB]:
	var boxes := map.solid_boxes().duplicate()
	for placed: Dictionary in props:
		var placed_def: PropDef = Registry.props[placed.id]
		if placed_def.stands_alone or placed.health <= 0:
			continue
		for box in placed_def.solid_boxes():
			boxes.append(placed_def.transform_at(placed.cell, placed.rot) * box)
	return boxes


func _is_on(boxes: Array[AABB], def: PropDef, cell: Vector3i, rot: int) -> bool:
	var covered := def.small_cells(cell, rot)
	var out := def.outward(rot)
	return covered.all(func(used: Vector3i) -> bool:
		return used - out in covered or FlatSurfaces.carries(boxes, used, out))


## Places the prop this player picked. Returns false if it isn't allowed.
func place_prop(player_id: int, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	if phase != Phase.PLACE or not players.has(player_id):
		return false
	var player: Dictionary = players[player_id]
	if player.placed or not can_place(Registry.props[player.prop], cell, rot, map):
		return false
	_put_up(player.prop, cell, rot, player_id, map)
	player.laid += 1
	if player.laid < Registry.props[player.prop].placements:
		return true
	# On to the next one in the hand, if there is one.
	if not player.hand.is_empty():
		player.hand[player.held].id = &""
		for i in player.hand.size():
			var next: int = (player.held + i) % player.hand.size()
			if player.hand[next].id != &"":
				_take_in_hand(player, next)
				return true
	player.placed = true
	return true


## Places the prop in a living player's hand, which uses up one of its placements. Returns false if it isn't allowed.
func place_held(player_id: int, cell: Vector3i, rot: int, map: MapRoot) -> bool:
	var held := held_item(player_id) if can_act(player_id) else null
	if held == null or held.places == &"" or not can_place(Registry.props[held.places], cell, rot, map):
		return false
	var lying := items.size()
	_put_up(held.places, cell, rot, player_id, map)
	for item: Dictionary in items.slice(lying):
		if item.has("pig") and not item.has("loaded"):
			loosen(item)
	var player: Dictionary = players[player_id]
	player.fired[player.active] += 1
	if player.fired[player.active] >= Registry.props[held.places].placements:
		player.slots[player.active] = &""
		player.fired[player.active] = 0
	return true


func _put_up(id: StringName, cell: Vector3i, rot: int, owner: int, map: MapRoot) -> void:
	var def: PropDef = Registry.props[id]
	props.append({uid = _next_uid, id = id, cell = cell, rot = posmod(rot, def.turns()), owner = owner, health = def.health})
	_next_uid += 1
	_join_up(props[-1], map)
	_lay_out_item(props[-1])
	if phase == Phase.FIGHT:
		_let_out(props[-1])


## Brings in the enemies that live in a prop.
func _let_out(placed: Dictionary) -> void:
	var def: PropDef = Registry.props[placed.id]
	var spots := def.spawn_spots.size()
	for i in def.grows_from + int(placed.get("kills", 0)) if def.grows_from > 0 else spots:
		var spot := def.spawn_spots[i % spots]
		if i >= spots: # Round those that came first.
			spot += Vector3.RIGHT.rotated(Vector3.UP, i / spots * 2.4) * CROWDED
		var at: Vector3 = def.transform_at(placed.cell, placed.rot) * spot + Vector3.UP * Registry.items[def.spawns].animal_middle()
		add_enemy(def.spawns, at, placed.rot * PI / 2.0, placed.owner)
		if def.grows_from > 0:
			items[-1].home = placed.uid
			items[-1].pig.look = i
		if Registry.items[def.spawns].enemy.circles > 0.0:
			items[-1].den = def.transform_at(placed.cell, placed.rot).origin
		if def.bones_from != Vector3.ZERO:
			items[-1].bones_from = def.bones_from


## Brings in an enemy with its middle at `at`, that kills for `by`.
func add_enemy(id: StringName, at: Vector3, yaw: float, by: int, push := Vector3.ZERO) -> void:
	_add_item(id, at, yaw)
	items[-1].owner = by
	_loosen(items[-1], push)


## Call it after an enemy has hurt a player, with its entry in `items`: an infection remembers where it came from, and whoever it killed turns into one of its kind.
func note_bite(player_id: int, biter: Dictionary) -> void:
	var player: Dictionary = players[player_id]
	var id: StringName = Registry.items[biter.id].enemy.bite.status
	if id == &"" or Registry.statuses[id].turns_into == &"":
		return
	var home: int = biter.get("home", 0)
	if not player.alive:
		if player.turning.is_empty(): # They weren't infected yet.
			_infect_to_death(player, Registry.statuses[id].turns_into, biter.get("owner", 0), home)
	elif player.statuses.has(id) and home != 0:
		player.statuses[id].home = home


## Has a dead player become an enemy soon, which also adds one to those that come out of the prop where it began, from the next round on.
func _infect_to_death(player: Dictionary, id: StringName, by: int, home: int) -> void:
	player.turning = {id = id, left = TURN_SECONDS, by = by, home = home}
	for placed: Dictionary in props:
		if placed.uid == home:
			placed.kills = placed.get("kills", 0) + 1


## Counts down for a dead player whose body lies at `at`. Returns true when they have become an enemy, and the body has to go.
func turn(player_id: int, at: Vector3, yaw: float, delta: float) -> bool:
	var player: Dictionary = players[player_id]
	if phase != Phase.FIGHT or player.alive or player.turning.is_empty():
		return false
	player.turning.left -= delta
	if player.turning.left > 0.0:
		return false
	add_enemy(player.turning.id, at + Vector3.UP * Registry.items[player.turning.id].animal_middle(), yaw, player.turning.by)
	items[-1].pig.who = player_id
	items[-1].home = player.turning.home
	player.turning = {}
	return true


## Notes what a new prop touches, so nothing has to be measured when one breaks.
func _join_up(placed: Dictionary, map: MapRoot) -> void:
	var def: PropDef = Registry.props[placed.id]
	_joined[placed.uid] = []
	for other: Dictionary in props:
		if other.uid != placed.uid and _touches(other, def, placed.cell, placed.rot):
			_joined[placed.uid].append(other.uid)
			_joined[other.uid].append(placed.uid)
	if def.floats or _touches_map(def, placed.cell, placed.rot, map):
		_anchors[placed.uid] = true


## Returns true if the prop took damage. Breaking one also breaks everything it was holding up.
## Appends {prop, uid, by, at} to `blasts` for each newly broken prop that explodes.
func damage_prop(uid: int, amount: int, by := 0, blasts: Array[Dictionary] = []) -> bool:
	var index := props.find_custom(func(placed: Dictionary) -> bool: return placed.uid == uid)
	if phase != Phase.FIGHT or index < 0 or amount <= 0 or props[index].health <= 0:
		return false
	props[index].health = maxi(0, props[index].health - amount)
	if props[index].health == 0:
		var broken: Array[Dictionary] = [props[index]]
		broken.append_array(_collapse())
		_open_cages()
		for placed in broken:
			var def: PropDef = Registry.props[placed.id]
			if def.blast:
				blasts.append({prop = placed.id, uid = placed.uid, by = by if by != 0 else placed.owner, at = def.center_at(placed.cell, placed.rot)})
	return true


## Hurts a destructible item lying around. Returns true if it took damage.
## If it breaks and has a `blast`, removes it and appends {id, by, at} to `blasts`.
func damage_item(uid: int, amount: int, by := 0, at := Vector3.INF, blasts: Array[Dictionary] = []) -> bool:
	var index := items.find_custom(func(item: Dictionary) -> bool: return item.uid == uid)
	if phase != Phase.FIGHT or index < 0 or amount <= 0 or items[index].get("health", 0) <= 0 or items[index].has("inside"):
		return false
	var item: Dictionary = items[index]
	item.health = maxi(0, item.health - amount)
	if item.health == 0:
		items.remove_at(index)
		var def: ItemDef = Registry.items[item.id]
		if def.blast:
			var spot: Vector3 = at if at.is_finite() else item.at + (Vector3.ZERO if item.has("turn") else Vector3.UP * def.middle())
			blasts.append({id = item.id, by = by if by != 0 else item.get("by", item.get("owner", 0)), at = spot})
	return true


## Hurts the bomb barrel a player is holding. Returns true if it took damage.
## If it breaks, removes it from their hand and appends {id, by, holder} to `blasts`.
func damage_held_bomb(player_id: int, amount: int, by := 0, blasts: Array[Dictionary] = []) -> bool:
	if phase != Phase.FIGHT or amount <= 0 or not players.has(player_id):
		return false
	var player: Dictionary = players[player_id]
	var held := held_item(player_id)
	if not player.alive or player.finished or held == null or held.health <= 0 or player.bomb.is_empty():
		return false
	var health: int = player.bomb.get("health", held.health)
	if health <= 0:
		return false
	health = maxi(0, health - amount)
	player.bomb.health = health
	if health == 0:
		var bomber: int = by if by != 0 else player.bomb.get("by", player_id)
		player.bomb = {}
		player.slots[player.active] = &""
		if held.blast:
			blasts.append({id = held.id, by = bomber, holder = player_id})
	return true


func _open_cages() -> void:
	for item: Dictionary in items:
		if item.has("pig") and item.pig.has("caged") and not props.any(func(placed: Dictionary) -> bool: return placed.uid == item.from and placed.health > 0):
			item.pig.erase("caged")


## Breaks every prop no longer joined, through others, to one that stands by itself. Returns the ones that just fell.
func _collapse() -> Array[Dictionary]:
	var whole := {}
	for placed: Dictionary in props:
		if placed.health > 0:
			whole[placed.uid] = true
	var held := {}
	var next: Array = _anchors.keys()
	while not next.is_empty():
		var uid: int = next.pop_back()
		if whole.has(uid) and not held.has(uid):
			held[uid] = true
			next.append_array(_joined[uid])
	var fallen: Array[Dictionary] = []
	for placed: Dictionary in props:
		if placed.health > 0 and not held.has(placed.uid):
			placed.health = 0
			fallen.append(placed)
	return fallen


## Marks a player as having reached the finish. They are safe for the rest of the round.
## The dead can finish too, if someone gets their body there.
func finish(player_id: int) -> bool:
	if phase != Phase.FIGHT or not players.has(player_id) or is_builder(player_id):
		return false
	var player: Dictionary = players[player_id]
	# Without a prop (or not in this round) they joined too late to be in this round.
	var joined_late: bool = not player.get("in_round", false) if rules.builder_vs_runners else player.prop == &""
	if player.finished or not player.alive and (joined_late or rules.race):
		return false
	player.finished = true
	if first_finisher == 0 and player.alive:
		first_finisher = player_id
	if player.alive:
		finishers.append(player_id)
	var held := held_item(player_id)
	if held and held.is_loot:
		player.looted = held.id
		player.slots[player.active] = &""
		_empty_prop(player.chest_from)
	if held and held.animal_health > 0:
		player.brought = held.id if player.pig.health > 0 else &""
		if held.is_person and player.pig.health > 0:
			_empty_prop(player.chest_from)
		player.pig = {}
		player.slots[player.active] = &""
	player.statuses = {}
	return true


## The hat a player is wearing if they came without it, or &"".
func stolen_hat(player_id: int) -> StringName:
	var player: Dictionary = players[player_id]
	return player.hat if player.hat != player.outfit.hat else &""


func load_pig(item: Dictionary, cannon: int, barrel: Transform3D) -> void:
	item.merge({loaded = cannon, at = barrel.origin, turn = barrel.basis.get_rotation_quaternion()}, true)


## The pig in the barrel of this cannon, as in `items`, or nothing.
func pig_loaded_in(cannon: int) -> Dictionary:
	for item: Dictionary in items:
		if item.get("loaded", 0) == cannon:
			return item
	return {}


## Whether what this item is stuck to is still whole.
func is_on_prop(item: Dictionary) -> bool:
	return props.any(func(placed: Dictionary) -> bool: return placed.uid == item.get("on", item.get("loaded", 0)) and placed.health > 0)


## What came on this prop never comes back.
func _empty_prop(uid: int) -> void:
	for placed: Dictionary in props:
		if placed.uid == uid:
			placed.looted = true


## Whether a player may use, swap and pick up items.
func can_act(player_id: int) -> bool:
	return phase == Phase.FIGHT and hold_left <= 0.0 and players.has(player_id) and players[player_id].alive and not players[player_id].finished


## What a player has in hand, or null when unarmed.
func held_item(player_id: int) -> ItemDef:
	var player: Dictionary = players[player_id]
	return Registry.items.get(player.slots[player.active])


## What a player attacks with: the item in hand, or their fists.
func attack_of(player_id: int, heavy: bool) -> AttackDef:
	if is_riding(player_id) or is_skating(player_id):
		return null
	var held := held_item(player_id)
	if held and held.uses_ammo and held.shots > 0 and not heavy and ammo_of(player_id) <= 0:
		return null
	return (held if held else UNARMED).attack(heavy)


## The attack of theirs that has to be charged, or null.
func charge_of(player_id: int) -> AttackDef:
	for heavy: bool in [false, true]:
		var attack := attack_of(player_id, heavy)
		if attack and attack.charge_seconds > 0.0:
			return attack
	return null


func is_riding(player_id: int) -> bool:
	if not players.has(player_id):
		return false
	var held := held_item(player_id)
	return held != null and held.is_mount and bool(players[player_id].pig.get("ridden", false))


## Whether they stand on the skateboard that they have in hand.
func is_skating(player_id: int) -> bool:
	if not players.has(player_id) or not players[player_id].skating:
		return false
	var held := held_item(player_id)
	return held != null and held.is_skateboard


## Steps on the skateboard in hand, or off it.
func toggle_skating(player_id: int) -> bool:
	if not can_act(player_id):
		return false
	var held := held_item(player_id)
	if held == null or not held.is_skateboard:
		return false
	players[player_id].skating = not players[player_id].skating
	return true


func is_holding_hat(player_id: int) -> bool:
	var held := held_item(player_id)
	return held != null and held.is_hat


## Counts down every lit bomb. Returns the ones that go off now, already gone from the game, as
## {id, by} with either {at} or {holder}.
func burn_fuses(delta: float) -> Array[Dictionary]:
	var blasts: Array[Dictionary] = []
	if phase != Phase.FIGHT:
		return blasts
	for id: int in players:
		var player: Dictionary = players[id]
		if player.bomb.is_empty():
			continue
		player.bomb.fuse -= delta
		if player.bomb.fuse <= 0.0:
			blasts.append({id = player.slots[player.active], by = player.bomb.by, holder = id})
			player.bomb = {}
			player.slots[player.active] = &"" # Too big to be anywhere else.
	for item: Dictionary in items.duplicate():
		if item.has("fuse"):
			item.fuse -= delta
			if item.fuse <= 0.0:
				blasts.append({id = item.id, by = item.by, at = item.at})
				items.erase(item)
	return blasts


## Sets off a thrown bomb or potion that hit something at `at`. Returns {id, by, at} with it gone from the game,
## or nothing if it can't go off.
func detonate(uid: int, at: Vector3) -> Dictionary:
	var index := items.find_custom(func(item: Dictionary) -> bool: return item.uid == uid)
	if phase != Phase.FIGHT or index < 0 or not items[index].has("thrown"):
		return {}
	var bomb: Dictionary = items[index]
	items.remove_at(index)
	return {id = bomb.id, by = bomb.by, at = at}


## Hurts a pig, held or not. Returns false if it can't be, or is dead already. `death` is how it dies if this kills it. Only explosions go `through_bars`.
func hurt_pig(pig: Dictionary, amount: int, knocks_out := false, death := Death.NORMAL, through_bars := false) -> bool:
	if phase != Phase.FIGHT or pig.health <= 0 or pig.has("caged") and not through_bars:
		return false
	pig.health = maxi(0, pig.health - _softened(pig, amount))
	if pig.health == 0:
		pig.statuses = {}
	if pig.health == 0 and death == Death.BURNED:
		pig.burned = true
	elif pig.health == 0 and death == Death.DISMEMBERED:
		pig.cut = randi() # Picks the legs, see PigModel.
	if knocks_out and pig.out <= 0.0:
		pig.out = rules.knockout_seconds
	return true


## Gives a player or pig, as they are in here, a status for its full time. `by` is who gets the credit, or 0.
## Returns false for the dead and finished.
func give_status(holder: Dictionary, id: StringName, by := 0) -> bool:
	if phase != Phase.FIGHT or holder.health <= 0 or holder.get("finished", false) or holder.has("caged"):
		return false
	var def: StatusDef = Registry.statuses[id]
	var wait: float = holder.statuses[id].wait if holder.statuses.has(id) else def.interval
	var home: int = holder.statuses[id].get("home", 0) if holder.statuses.has(id) else 0
	holder.statuses[id] = {left = def.seconds, wait = wait, by = by}
	if home != 0: # A potion on top doesn't undo what a graveyard did.
		holder.statuses[id].home = home
	return true


## Counts down every status. Returns what became of them: {player} or {pig}, and the {amount} it hurts them,
## {by} whom and which {death} that is. The amount is 0 for one that just ended or healed them.
## {blast} is the item to blow up like, if that is how it ends.
func run_statuses(delta: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if phase != Phase.FIGHT:
		return events
	for id: int in players:
		events.append_array(_run_statuses_of(players[id], {player = id}, delta))
		if not players[id].pig.is_empty():
			events.append_array(_run_statuses_of(players[id].pig, {pig = players[id].pig}, delta))
	for item: Dictionary in items:
		if item.has("pig"):
			events.append_array(_run_statuses_of(item.pig, {pig = item.pig}, delta))
	return events


func _run_statuses_of(holder: Dictionary, whom: Dictionary, delta: float) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	for id: StringName in holder.statuses.keys():
		var def: StatusDef = Registry.statuses[id]
		var status: Dictionary = holder.statuses[id]
		if not def.endless:
			status.left -= delta
		status.wait -= delta
		if def.damage > 0 and status.wait <= 0.0:
			status.wait += def.interval
			events.append(whom.merged({amount = def.damage, by = status.by, death = def.death, status = id}))
		elif def.heal > 0 and status.wait <= 0.0:
			status.wait += def.interval
			holder.health = mini(max_health(whom.get("player", 0)), holder.health + def.heal)
			events.append(whom.merged({amount = 0, by = 0, death = Death.NORMAL}))
		if status.left <= 0.0:
			holder.statuses.erase(id)
			events.append(whom.merged({amount = 0, by = status.by, death = Death.NORMAL}))
			if def.ends_in_blast != &"":
				events[-1].blast = def.ends_in_blast
	return events


## What is left of some damage after statuses like ironskin.
func _softened(holder: Dictionary, amount: int) -> int:
	var share := 1.0
	for id: StringName in holder.statuses:
		share *= Registry.statuses[id].damage_scale
	return ceili(amount * share)


## Uses up the potion in hand. Returns the status it gives, picked at random, or &"" if there is none.
func drink(player_id: int) -> StringName:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or held.drinks.is_empty():
		return &""
	players[player_id].slots[players[player_id].active] = &""
	return held.drinks[_rng.randi_range(0, held.drinks.size() - 1)]


## Brings a knocked out pig closer to coming round. Returns true when it does.
func rest_pig(pig: Dictionary, delta: float) -> bool:
	if pig.out <= 0.0:
		return false
	pig.out = maxf(0.0, pig.out - delta)
	return pig.out == 0.0


## Whether an item is a thrown grenade about to go off, or thrown C4. Nobody can pick those up.
func is_live_grenade(item: Dictionary) -> bool:
	return item.has("armed") or item.has("fuse") and Registry.items[item.id].is_grenade


## Throws the hat, chest, bomb, grenade or pig in hand. `at` is where it starts. Pigs are knocked out by it.
func throw_item(player_id: int, at: Vector3, push: Vector3, yaw := 0.0) -> bool:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or not (held.is_thrown() or held.is_thrown_heavily()) or held.is_body:
		return false
	var player: Dictionary = players[player_id]
	var was_pig: bool = not player.pig.is_empty()
	if was_pig:
		player.pig.out = rules.knockout_seconds
	_let_go(player, player.active, at, yaw, push)
	if was_pig:
		items[-1].thrown_from = at
	if held.is_grenade: # The throw lights it. It bounces until the fuse runs out.
		items[-1].merge({fuse = held.fuse_seconds, by = player_id})
	elif items[-1].has("fuse"):
		items[-1].thrown = true
	elif not held.drinks.is_empty():
		items[-1].merge({thrown = true, by = player_id})
	return true


## Throws the brick of the C4 in hand, which leaves its trigger there.
func throw_brick(player_id: int, at: Vector3, push: Vector3, yaw := 0.0) -> bool:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or held.trigger == &"":
		return false
	var player: Dictionary = players[player_id]
	_let_go(player, player.active, at, yaw, push)
	items[-1].merge({armed = true, by = player_id})
	player.slots[player.active] = held.trigger
	player.fired[player.active] = items[-1].uid
	return true


## Sets off the C4 in hand, or the brick that the trigger in hand belongs to, and uses it up. Returns {id, by} with either {at}
## or {holder}, or nothing if the brick is gone.
func blow_up(player_id: int) -> Dictionary:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or not held.is_c4():
		return {}
	var player: Dictionary = players[player_id]
	var brick: int = player.fired[player.active]
	player.slots[player.active] = &""
	player.fired[player.active] = 0
	if not held.is_trigger:
		return {id = held.id, by = player_id, holder = player_id}
	var index := items.find_custom(func(item: Dictionary) -> bool: return item.uid == brick)
	if index < 0:
		return {}
	var blast := {id = items[index].id, by = player_id, at = items[index].at}
	items.remove_at(index)
	return blast


## Loaded ammo in `slot` of `player_id` (active slot by default), or 0 if not an ammo weapon.
func ammo_of(player_id: int, slot := -1) -> int:
	var player: Dictionary = players[player_id]
	var index: int = player.active if slot < 0 else slot
	var item: ItemDef = Registry.items.get(player.slots[index])
	if item == null or not item.uses_ammo:
		return 0
	return maxi(0, item.shots - player.fired[index])


## Remaining jetpack fuel percentage (0..100) in `slot` of `player_id` (active slot by default).
func jetpack_fuel_of(player_id: int, slot := -1) -> int:
	if not players.has(player_id):
		return 0
	var player: Dictionary = players[player_id]
	var index: int = player.active if slot < 0 else slot
	var item: ItemDef = Registry.items.get(player.slots[index])
	if item == null or not item.is_jetpack:
		return 0
	return clampi(item.shots - int(player.fired[index]), 0, item.shots)


## Updates remaining jetpack fuel percentage on the active jetpack. Returns true if it changed.
## When fuel drops from above 0 to 0, rolls `held.jetpack_explode_chance` to blow up the jetpack.
func set_jetpack_fuel(player_id: int, fuel: int, blasts: Array[Dictionary] = [], roll := -1.0) -> bool:
	if not players.has(player_id):
		return false
	var held := held_item(player_id)
	if held == null or not held.is_jetpack:
		return false
	var player: Dictionary = players[player_id]
	var prev_fuel := clampi(held.shots - int(player.fired[player.active]), 0, held.shots)
	var used := clampi(held.shots - fuel, 0, held.shots)
	if int(player.fired[player.active]) == used:
		return false
	player.fired[player.active] = used
	if prev_fuel > 0 and used >= held.shots and held.blast != null and held.jetpack_explode_chance > 0.0:
		var chance := randf() if roll < 0.0 else roll
		if chance < held.jetpack_explode_chance:
			player.slots[player.active] = &""
			player.fired[player.active] = 0
			blasts.append({id = held.id, by = player_id, holder = player_id})
	return true


## Max ammo for `item`, or 0 if it is not an ammo weapon.
func max_ammo_of(item: ItemDef) -> int:
	return item.shots if item != null and item.uses_ammo else 0


## Whether `player_id` can reload the ammo weapon in their hand.
func can_reload(player_id: int) -> bool:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or not held.uses_ammo:
		return false
	return ammo_of(player_id) < max_ammo_of(held)


## Refills the ammo weapon in hand, as often as wanted. Returns true if it did.
func reload(player_id: int) -> bool:
	if not can_reload(player_id):
		return false
	var player: Dictionary = players[player_id]
	player.fired[player.active] = 0
	return true


## Uses up a shot of what a player has in hand. Returns true if it had one.
func shoot(player_id: int) -> bool:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or not held.shoots():
		return false
	if held.shots <= 0:
		return true
	var player: Dictionary = players[player_id]
	if held.uses_ammo:
		if ammo_of(player_id) <= 0:
			return false
		player.fired[player.active] += 1
		return true
	player.fired[player.active] += 1
	if player.fired[player.active] >= held.shots:
		player.fired[player.active] = 0
		player.slots[player.active] = &""
	return true


## Puts on the hat in hand, unless a costume covers the head. A hat already on the head goes into the hand.
func wear_hat(player_id: int) -> bool:
	if not can_act(player_id) or not is_holding_hat(player_id):
		return false
	var player: Dictionary = players[player_id]
	if Outfit.is_replaced(player.outfit, &"hat"):
		return false
	var worn: StringName = player.hat
	player.hat = player.slots[player.active]
	player.slots[player.active] = worn
	return true


## Knocks a player's hat off their head.
func lose_hat(player_id: int, at: Vector3, push: Vector3, yaw := 0.0) -> void:
	var player: Dictionary = players[player_id]
	if player.hat != &"":
		_add_item(player.hat, at, yaw)
		_loosen(items[-1], push)
		player.hat = &""


## Leaves everything a player carries at `spot`, for others to pick up.
func drop_all(player_id: int, spot: Vector3, yaw := 0.0) -> void:
	var player: Dictionary = players[player_id]
	for i in player.slots.size():
		if player.slots[i] != &"":
			_drop(player, i, spot, yaw + i * PI / 2.0)


## Counts down to the next deal, in modes that have them, and hands everyone alive something random. Those with their hands
## full find it at their feet: `spots` is where each player is. Returns true if it did.
func hand_out(delta: float, prop_defs: Dictionary, spots: Dictionary) -> bool:
	if phase != Phase.FIGHT or rules.deal_seconds <= 0.0 or hold_left > 0.0:
		return false
	dealing_seconds += delta
	next_deal -= delta
	if next_deal > 0.0:
		return false
	next_deal += rules.deal_seconds
	for id: int in living_ids():
		give_item(id, _random_item(prop_defs), spots.get(id, Vector3.ZERO))
	return true


## Puts an item in the first empty slot, or drops it at `spot` if there is none.
func give_item(player_id: int, id: StringName, spot: Vector3) -> void:
	var player: Dictionary = players[player_id]
	var slot: int = player.slots.find(&"")
	if slot >= 0:
		player.slots[slot] = id
		player.fired[slot] = 0
		return
	_add_item(id, spot + Vector3.UP * LOOSE_DROP_HEIGHT, 0.0)
	_loosen(items[-1], Vector3.ZERO)


## A prop to place, or the weapon or potion itself if that is what the prop is for.
func _random_item(prop_defs: Dictionary) -> StringName:
	var def: PropDef = prop_defs[_random_prop(prop_defs)]
	return def.carried_id() if def.is_the_point() or Registry.items[def.item].in_arms else def.item


## Brings a slot into the player's hands. What they held goes on their back, or
## is dropped at `spot` if it doesn't fit there.
func swap_to(player_id: int, slot: int, spot: Vector3, yaw := 0.0) -> bool:
	if not can_act(player_id) or slot < 0 or slot >= players[player_id].slots.size() or players[player_id].active == slot:
		return false
	var held := held_item(player_id)
	if held and not held.fits_on_back:
		_drop_held(player_id, spot, yaw)
	players[player_id].active = slot
	return true


## Fills the empty hand first, then the other slots. With all full, it replaces what is
## in hand, which is dropped at `spot`.
func pick_up(player_id: int, uid: int, spot: Vector3, yaw := 0.0) -> bool:
	var index := items.find_custom(func(item: Dictionary) -> bool: return item.uid == uid)
	if not can_act(player_id) or index < 0 or is_live_grenade(items[index]) or items[index].get("pig", {}).has("caged") or is_wild(items[index]):
		return false
	var player: Dictionary = players[player_id]
	var id: StringName = items[index].id
	var chest_from: int = items[index].get("from", 0)
	var fuse: float = items[index].get("fuse", Registry.items[id].fuse_seconds)
	var health: int = items[index].get("health", 0)
	var pig: Dictionary = items[index].get("pig", {})
	var fired: int = items[index].get("fired", 0)
	items.remove_at(index)
	var slot := _make_room(player_id, id, spot, yaw)
	player.slots[slot] = id
	player.fired[slot] = fired
	if chest_from != 0:
		player.chest_from = chest_from
	if not pig.is_empty():
		if Registry.items[id].is_mount and pig.health > 0 and pig.out <= 0.0:
			pig.ridden = true
		else:
			pig.erase("ridden")
		player.pig = pig
	if fuse > 0.0 and not Registry.items[id].is_grenade: # Picking it up lights it. Whoever had it last gets the credit.
		player.bomb = {fuse = fuse, by = player_id}
		if health > 0:
			player.bomb.health = health
	return true


## Whether an item is an enemy that nobody can pick up, now or ever.
static func is_wild(item: Dictionary) -> bool:
	var enemy: EnemyDef = Registry.items[item.id].enemy
	return enemy != null and not (enemy.leaves_body and item.pig.health <= 0)


## Takes a body over the shoulder, by the same rules as anything else that is too big for the back.
func carry_body(player_id: int, spot: Vector3, yaw := 0.0) -> bool:
	if not can_act(player_id):
		return false
	players[player_id].slots[_make_room(player_id, BODY, spot, yaw)] = BODY
	return true


func is_carrying_body(player_id: int) -> bool:
	return players[player_id].slots.has(BODY)


func put_down_body(player_id: int) -> void:
	if players.has(player_id) and is_carrying_body(player_id):
		var slots: Array = players[player_id].slots
		slots[slots.find(BODY)] = &""


## Returns the slot a new item goes in, after dropping whatever is in its way.
func _make_room(player_id: int, id: StringName, spot: Vector3, yaw: float) -> int:
	var player: Dictionary = players[player_id]
	var slot: int = player.active
	if player.slots[slot] != &"":
		if player.slots.has(&""):
			slot = player.slots.find(&"")
		else:
			_drop_held(player_id, spot, yaw)
	# Something too big for the back has to be carried in hand.
	if not Registry.items[id].fits_on_back:
		swap_to(player_id, slot, spot, yaw)
	return slot


## Drops what a player has in hand. Match puts bodies down itself.
func drop_held(player_id: int, spot: Vector3, yaw := 0.0) -> bool:
	var held := held_item(player_id)
	if not can_act(player_id) or held == null or held.is_body:
		return false
	_drop_held(player_id, spot, yaw)
	return true


## Someone knocked out lets go of everything in every slot, apart from what their role can't do without: the weapon a map
## gives its builder, and a racer's skateboard. Match puts bodies down itself. Returns true if anything was dropped.
func drop_on_knockout(player_id: int, spot: Vector3, yaw := 0.0) -> bool:
	if not can_act(player_id):
		return false
	var map_def: MapDef = Registry.maps.get(next_map)
	var player: Dictionary = players[player_id]
	var dropped := false
	for i in player.slots.size():
		var id: StringName = player.slots[i]
		var item: ItemDef = Registry.items.get(id)
		if item == null or item.is_body:
			continue
		if rules.race and item.is_skateboard or is_builder(player_id) and map_def and id == map_def.builder_weapon:
			continue
		_drop(player, i, spot, yaw + i * PI / 2.0)
		dropped = true
	return dropped


## Forces a held item (such as a mount) onto the ground even when the holder is knocked out or dead.
func release_held(player_id: int, spot: Vector3, yaw := 0.0) -> bool:
	if not players.has(player_id):
		return false
	var held := held_item(player_id)
	if held == null or held.is_body:
		return false
	_drop_held(player_id, spot, yaw)
	return true


func _drop_held(player_id: int, spot: Vector3, yaw: float) -> void:
	var player: Dictionary = players[player_id]
	_drop(player, player.active, spot, yaw)


## Falls from about the height of their hands, or ground level when dismounting.
func _drop(player: Dictionary, slot: int, spot: Vector3, yaw: float) -> void:
	var id: StringName = player.slots[slot]
	var height := PIG_MIDDLE if id != &"" and Registry.items.has(id) and Registry.items[id].is_mount and player.pig.get("ridden", false) else LOOSE_DROP_HEIGHT
	_let_go(player, slot, spot + Vector3.UP * height, yaw)


## Match puts bodies down itself, once it sees that they are no longer in hand.
func _let_go(player: Dictionary, slot: int, at: Vector3, yaw: float, push := Vector3.ZERO) -> void:
	var id: StringName = player.slots[slot]
	var fired: int = player.fired[slot]
	player.slots[slot] = &""
	player.fired[slot] = 0
	if id == BODY:
		return
	_add_item(id, at, yaw)
	if fired > 0:
		items[-1].fired = fired
	_loosen(items[-1], push)
	if Registry.items[id].is_loot or Registry.items[id].is_person:
		items[-1].from = player.chest_from
	if not player.bomb.is_empty() and Registry.items[id].fuse_seconds > 0.0 and not Registry.items[id].is_grenade:
		items[-1].merge(player.bomb, true)
		player.bomb = {}
	if Registry.items[id].animal_health > 0:
		player.pig.erase("ridden")
		items[-1].pig = player.pig
		player.pig = {}


## Knocks an item off whatever it lay on, or lets a pig walk off.
func loosen(item: Dictionary) -> void:
	if not Registry.items[item.id].in_arms:
		item.at += Vector3.UP * LAID_MIDDLE
		_loosen(item, Vector3.ZERO)
		return
	item.at += Vector3.UP * (PIG_MIDDLE if item.has("pig") else CHEST_MIDDLE)
	item.yaw += PI / 4.0 # They stand at an angle to their prop, see ItemDef.lay_out().
	_loosen(item, Vector3.ZERO)


func _loosen(item: Dictionary, push: Vector3) -> void:
	item.turn = Quaternion(Vector3.UP, item.yaw)
	var def: ItemDef = Registry.items[item.id]
	if push == Vector3.ZERO and not def.is_thrown() and def.drinks.is_empty() and def.places == &"": # Weapons fall flat, or they could end up standing.
		item.turn *= Quaternion(Vector3.BACK, PI * 0.4)
	item.push = push


func _lay_out_item(placed: Dictionary) -> void:
	var def: PropDef = Registry.props[placed.id]
	if def.item == &"" or placed.get("looted", false):
		return
	_add_item(def.item, def.transform_at(placed.cell, placed.rot) * def.item_at, (0.0 if def.on_any_side else placed.rot * PI / 2.0) - PI / 4.0)
	if def.in_barrel:
		_loosen(items[-1], Vector3.ZERO)
		load_pig(items[-1], placed.uid, def.transform_at(placed.cell, placed.rot) * def.barrel(placed.rot))
	if def.on_any_side: # It stays on the wall for as long as this does.
		items[-1].merge({side = placed.rot, on = placed.uid})
	if Registry.items[def.item].is_loot or Registry.items[def.item].is_person:
		items[-1].from = placed.uid
	if Registry.items[def.item].health > 0:
		items[-1].owner = placed.owner
	if Registry.items[def.item].is_person:
		if not placed.has("look"): # The same one comes back every round.
			placed.look = randi()
		items[-1].pig.look = placed.look
		items[-1].pig.caged = true # Until her cage is smashed. Nobody can take her before that, and only explosions hurt her.


## The newest item's, or that of the newest prop.
func last_uid() -> int:
	return _next_uid - 1


func _add_item(id: StringName, at: Vector3, yaw: float) -> void:
	items.append({uid = _next_uid, id = id, at = at, yaw = yaw})
	if Registry.items[id].health > 0:
		items[-1].health = Registry.items[id].health
	if Registry.items[id].animal_health > 0:
		items[-1].pig = {health = Registry.items[id].animal_health, out = 0.0, statuses = {}}
	_next_uid += 1


## Returns true if the player took damage.
## `by` is the attacker or whoever placed the trap, or 0. `death` is how they die if this kills them.
func damage(player_id: int, amount: int, by := 0, death := Death.NORMAL) -> bool:
	if phase not in [Phase.FIGHT, Phase.LOBBY] or phase == Phase.FIGHT and hold_left > 0.0 or not players.has(player_id) or not players[player_id].alive:
		return false
	var player: Dictionary = players[player_id]
	if player.finished:
		return false
	player.health = maxi(0, player.health - _softened(player, amount))
	player.alive = player.health > 0
	if not player.alive:
		player.death = death
		player.back = LOBBY_RESPAWN
		for id: StringName in player.statuses:
			if Registry.statuses[id].turns_into != &"":
				_infect_to_death(player, Registry.statuses[id].turns_into, player.statuses[id].by, player.statuses[id].get("home", 0))
		player.statuses = {}
	if not player.alive and by != player_id and players.has(by):
		if rules.team_deathmatch and team_of(by) == team_of(player_id):
			pass # Hurting your own side is possible, but never pays.
		elif not rules.builder_vs_runners or is_builder(player_id) and is_runner(by):
			players[by].kills += 1
	return true


func to_dict() -> Dictionary:
	return {
		phase = phase, finishers = finishers.duplicate(), round_number = round_number, placement_round = placement_round, time_left = time_left, next_deal = next_deal, hold_left = hold_left, next_map = next_map, settings = settings.duplicate(),
		builder_ids = builder_ids.duplicate(), builder_draw = builder_draw, team_score = team_score, team_earned = team_earned.duplicate(true), score_goal = score_goal,
		runner_offers = runner_offers.duplicate(true), runner_pick_left = runner_pick_left, weapon_pick = weapon_pick,
		team_scores = team_scores.duplicate(true), teams_earned = teams_earned.duplicate(true), scored_team = scored_team, scored_points = scored_points,
		players = players.duplicate(true), spectators = spectators.duplicate(true), props = props.duplicate(true),
		offers = offers.duplicate(true), items = items.duplicate(true),
	}


func from_dict(data: Dictionary) -> void:
	phase = data.phase
	round_number = data.round_number
	placement_round = data.placement_round
	time_left = data.time_left
	next_deal = data.next_deal
	hold_left = data.hold_left
	next_map = data.next_map
	for setting: StringName in data.settings:
		change_setting(setting, data.settings[setting])
	builder_ids = data.get("builder_ids", [])
	builder_draw = data.get("builder_draw", 0)
	team_score = data.get("team_score", 0)
	team_earned = data.get("team_earned", [])
	score_goal = data.get("score_goal", 0)
	runner_offers = data.get("runner_offers", [])
	runner_pick_left = data.get("runner_pick_left", 0.0)
	weapon_pick = data.get("weapon_pick", false)
	team_scores = data.get("team_scores", [0, 0])
	teams_earned = data.get("teams_earned", [[], []])
	scored_team = data.get("scored_team", -1)
	scored_points = data.get("scored_points", 0)
	finishers = data.get("finishers", [])
	players = data.players
	spectators = data.get("spectators", {})
	props = data.props
	offers = data.offers
	items = data.items


func _is_done_picking(player_id: int) -> bool:
	# "placed" is already true for anyone sitting this round out.
	if is_weapon_pick():
		return players[player_id].placed or players[player_id].picked_item
	if is_builder(player_id):
		return players[player_id].placed or players[player_id].hand.size() >= builder_draw
	return players[player_id].placed or players[player_id].prop != &""


func _begin_pick(prop_defs: Dictionary) -> void:
	round_number += 1
	placement_round = 0
	if rules.team_deathmatch:
		_even_out_teams()
	for id: int in players:
		var player: Dictionary = players[id]
		var runner := is_runner(id)
		player.alive = runner
		if runner:
			player.health = max_health(id)
		player.finished = false
		player.kills = 0
		player.picked_item = false
		player.in_round = true
		player.slots = _per_slot(&"")
		player.fired = _per_slot(0)
		player.active = 0
		player.looted = &""
		player.bomb = {}
		player.pig = {}
		player.brought = &""
		player.statuses = {}
		player.turning = {}
		player.hat = player.outfit.hat
		if rules.pig_basketball and player.get("team", -1) < 0:
			player.team = _smaller_team(player)
	items.clear()
	runner_offers.clear()
	runner_pick_left = 0.0
	weapon_pick = false
	if rules.deal_seconds > 0.0 or rules.pig_basketball:
		props.clear()
		offers.clear()
		_joined.clear()
		_anchors.clear()
		_begin_fight()
		return
	# Everything goes back where it came from.
	for placed: Dictionary in props:
		placed.health = Registry.props[placed.id].health
		_lay_out_item(placed)
	first_finisher = 0
	finishers.clear()
	if rules.builder_vs_runners:
		_deal_runner_gear(prop_defs)
	_deal(prop_defs)


## Fills the runners' special pool of weapons, potions and ways to get around at the start of a Builder vs Runners round.
func _deal_runner_gear(prop_defs: Dictionary) -> void:
	var gear := {}
	for id: StringName in prop_defs:
		if is_runner_gear(prop_defs[id]):
			gear[id] = prop_defs[id]
	if gear.is_empty():
		return
	for i in runner_ids().size() + 2:
		runner_offers.append({id = _random_prop(gear), taken_by = 0})
	runner_pick_left = rules.roll_seconds + rules.pick_seconds


func _join_team(player: Dictionary) -> void:
	player.team = _smaller_team(player)


## The team whose clothes someone wears on the next map, or -1 for neither or both. Those are what only that side can
## earn there, so what either side gives, like the khakis of Fast Food Feud, doesn't count.
func dressed_for(outfit: Dictionary) -> int:
	var map: MapDef = Registry.maps.get(next_map)
	if map == null:
		return -1
	var worn: Array[bool] = [false, false]
	for slot in Outfit.SLOTS:
		var def: CosmeticDef = Registry.cosmetics.get(outfit.get(slot, &""))
		if def == null:
			continue
		var given: Array[bool] = [false, false]
		for achievements: Array[StringName] in [map.team_achievements, map.kill_achievements]:
			for team in achievements.size():
				given[team] = given[team] or def.given_by(achievements[team])
		if given[0] != given[1]:
			worn[given.find(true)] = true
	return -1 if worn[0] == worn[1] else worn.find(true)


## Where someone without a team goes. If both are as big, to the one they are dressed for.
func _smaller_team(player: Dictionary) -> int:
	var more_blue := team_ids(1).size() - team_ids(0).size()
	return maxi(dressed_for(player.outfit), 0) if more_blue == 0 else 0 if more_blue > 0 else 1


## Moves whoever joined last over, for as long as people leaving has made one team two or more bigger. Rather someone who isn't dressed for it.
func _even_out_teams() -> void:
	while absi(team_ids(0).size() - team_ids(1).size()) > 1:
		var bigger := 0 if team_ids(0).size() > team_ids(1).size() else 1
		var movable := team_ids(bigger).filter(func(id: int) -> bool: return dressed_for(players[id].outfit) != bigger)
		players[(movable if movable else team_ids(bigger))[-1]].team = 1 - bigger


## Fills the tray with weapons for the builder after their prop rounds, or for everyone in Team Deathmatch. The builder
## gets the map's fixed weapon instead, if it has one.
func _deal_weapons(prop_defs: Dictionary) -> bool:
	var fixed: StringName = Registry.maps[next_map].builder_weapon if Registry.maps.has(next_map) else &""
	if fixed != &"" and Registry.items.has(fixed):
		for id: int in present_builder_ids():
			_grant_item(id, fixed)
		return false
	var weapons := {}
	for id: StringName in prop_defs:
		if is_builder_weapon(prop_defs[id]):
			weapons[id] = prop_defs[id]
	if weapons.is_empty():
		return false
	weapon_pick = true
	placement_round += 1
	offers.clear()
	for i in (present_builder_ids().size() if rules.builder_vs_runners else players.size()) + rules.spare_offers:
		offers.append({id = _random_prop(weapons), taken_by = 0})
	for id: int in players:
		var player: Dictionary = players[id]
		player.prop = &""
		player.laid = 0
		player.placed = is_runner(id)
		player.hand = []
		player.draw = []
		if not is_runner(id):
			player.picked_item = false
	_set_phase(Phase.PICK, rules.roll_seconds + rules.pick_seconds)
	return true


## Fills the tray for the next pick. A round can have several before its fight.
func _deal(prop_defs: Dictionary) -> void:
	weapon_pick = false
	placement_round += 1
	if rules.race:
		var pieces := {}
		for id: StringName in prop_defs:
			if prop_defs[id].item == &"":
				pieces[id] = prop_defs[id]
		prop_defs = pieces
	elif rules.team_deathmatch: # There is no finish to bring chests or the Princess to.
		var useful := {}
		for id: StringName in prop_defs:
			var item: ItemDef = Registry.items.get(prop_defs[id].item)
			if item == null or not item.is_loot and not item.is_person:
				useful[id] = prop_defs[id]
		prop_defs = useful
	offers.clear()
	if rules.builder_vs_runners:
		_deal_builders(prop_defs)
		return
	if rules.pick_any:
		for id: StringName in prop_defs:
			offers.append({id = id, taken_by = 0})
	else:
		for i in players.size() + rules.spare_offers:
			offers.append({id = _random_prop(prop_defs), taken_by = 0})
	for id: int in players:
		var player: Dictionary = players[id]
		player.prop = &""
		player.laid = 0
		player.placed = is_runner(id)
	_set_phase(Phase.PICK, rules.roll_seconds + rules.pick_seconds)


## Each builder gets a draw of their own, with a few more in it than they may take: one prop for each runner.
func _deal_builders(prop_defs: Dictionary) -> void:
	builder_draw = maxi(1, runner_ids().size())
	for id: int in players:
		var player: Dictionary = players[id]
		player.prop = &""
		player.laid = 0
		player.placed = is_runner(id)
		player.draw = []
		player.hand = []
		player.held = 0
		if is_builder(id):
			for i in builder_draw + rules.spare_offers:
				player.draw.append({id = _random_prop(prop_defs), taken_by = 0})
	_set_phase(Phase.PICK, rules.roll_seconds + pick_time())


func _begin_place() -> void:
	# Anyone too slow gets whatever is left.
	for id: int in players:
		if is_runner(id):
			continue
		for i in players[id].draw.size() if is_builder(id) else offers.size():
			if pick_prop(id, i) and _is_done_picking(id):
				break
		if not players[id].hand.is_empty():
			_take_in_hand(players[id], 0)
	_set_phase(Phase.PLACE, rules.place_seconds * (builder_draw if rules.builder_vs_runners else 1))


func _begin_fight() -> void:
	if rules.builder_vs_runners:
		_assign_leftover_gear()
		runner_offers.clear()
		runner_pick_left = 0.0
	if weapon_pick:
		_finish_weapon_pick()
		weapon_pick = false
	scored_team = -1
	scored_points = 0
	fighters = players.size()
	next_deal = 0.0
	for id: int in players:
		var player: Dictionary = players[id]
		player.health = max_health(id)
		player.alive = true
		player.in_round = true
		player.hand = []
		player.draw = []
		player.tricks = 0
		if rules.race:
			player.slots[0] = &"skateboard"
	for item: Dictionary in items:
		if item.has("pig") and not item.has("loaded"):
			loosen(item)
	for placed: Dictionary in props:
		_let_out(placed)
	_set_phase(Phase.FIGHT, rules.fight_seconds)


func _set_phase(next: Phase, seconds: float) -> void:
	phase = next
	time_left = seconds
	hold_left = rules.countdown_seconds if next == Phase.FIGHT else 0.0


## What a player's health starts at and heals up to this round.
func max_health(id := 0) -> int:
	var base := rules.builder_max_health if rules.builder_max_health > 0 and is_builder(id) else rules.max_health
	return base + rules.health_per_round * maxi(round_number - 1, 0)


## Rolls for a tier first, then for a prop within it. Rarer tiers get likelier as the match goes on.
func _random_prop(prop_defs: Dictionary) -> StringName:
	var tiers := {}
	for id: StringName in prop_defs:
		if prop_defs[id].weight > 0.0:
			tiers.get_or_add(prop_defs[id].rarity, []).append(id)
	var by_rarity := rules.rarity_chances_at(int(dealing_seconds / rules.rarity_step_seconds) if rules.deal_seconds > 0.0 else maxi(round_number - 1, 0))
	var chances := tiers.keys().map(func(rarity: int) -> float: return by_rarity[rarity])
	var tier: Array = tiers.values()[_rng.rand_weighted(chances)]
	return tier[_rng.rand_weighted(tier.map(func(id: StringName) -> float: return prop_defs[id].weight))]
