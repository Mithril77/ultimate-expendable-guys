class_name Match
extends Node3D
## Connects MatchState (the rules) to the network and the scene.
## Server: runs the rules, then broadcasts a full snapshot after every change.
## Everyone: rebuilds players and props from the latest snapshot.

signal killed(who: String, cause: StringName, by: String) ## Someone died. `cause` is the item, prop or status that did it, or &"". `by` is who else did it, or "".
signal hit_landed ## The local player hit someone with a swing, a throw or a shot.
signal changed
signal achieved(achievement: StringName) ## The local player has just earned this for the first time.

var new_hat := &"" ## The hat the local player has just unlocked by finishing, until the round is over.

const PLAYER_SCENE := preload("res://core/player/player.tscn")
const SpectatorCamera := preload("res://core/match/spectator_camera.gd")
const GRAPPLE := preload("res://content/items/grapple_hook/grapple.gd")
## Used until the host picks one, and by --host.
const DEFAULT_MODE := &"normal"
const WIN_CHEST := &"loot_chest" ## For winning a match.
const DEFAULT_MAP := &"arena"
const LOBBY_MAP := &"lobby"
const CANNON_REACH := 2.4 ## From the middle of a player to the pig in it.
const LOBBY_REACH := 2.4 ## For everything in the lobby that can be used.
const PICK_UP_REACH := 2.0
const ITEMS_FIRST := 0.3 ## How much nearer than an item a body has to be to be picked up instead.
## Forgives requests that arrive a little early, because lag varies.
const LAG_SLACK := 0.1
const GONE_SECONDS := 3600.0 ## Longer than any round.
const FATAL := 100000 ## Damage that nothing can soften enough to live through.
const HAT_THROW_SPEED := 16.0
const GRENADE_THROW_SPEED := 20.0
const MOST_DROP_SPEED := 12.0
const STILL_LYING := 0.3 ## An item with ground no further below than this still has something to lie on.
## Where a worn hat's middle is, above the eyes.
const HAT_HEIGHT := 0.28
const HEAVY_HIT := preload("res://core/player/heavy_hit.tres") ## Being hit by a chest, bomb, pig or body.
const HEAVY_HIT_SPEED := 4.0
const HEAVY_HIT_REACH := 0.8
const OWN_THROW_GRACE := 0.5 ## Seconds before something heavy can land on whoever threw it.
## Slower thrown hats don't hit anyone any more.
const HAT_HIT_SPEED := 5.0
const HAT_HIT_REACH := 0.5 ## Between the middles of the hat and the body.
## How hard a hat flies off the dead: this share of the push that killed them, plus a hop up and to a random side.
const HAT_FLING := 1.6
const HAT_FLING_LIMIT := 24.0
const HAT_FLING_LIFT := 5.0
const HAT_FLING_SIDE := 1.5
const NECK_DROP := 0.15 ## Below the eyes.
## A bomb's damage and push in metres per second, right next to it. Both fade to nothing at its reach.
const ZOOMED_SPREAD := 0.05 ## How much of a gun's spread is left while zoomed in.
const ARROW_HIT := preload("res://content/props/autocrossbow/arrow.tres")
const ARROW_PROP_DAMAGE := 25
const BRICK_HALF := 0.03 ## Half as thick as C4 is.
const BRICK_ON_SKIN := 0.17 ## How far from the middle of whoever it is stuck to C4 sits.
const BRICK_FEEL := 0.25 ## How far from its middle C4 finds what it touches.
const STUCK_DEPTH := 0.12 ## How far from there an arrow or a dart ends up.
const ARROW_REACH := 0.45 ## From the middle of a pig or the line up the middle of a player.
const MOUNT_MIDDLE := 0.55 ## Of an animal being ridden, above its rider's feet.
const LOW_HIT_HEIGHT := 0.5 ## Where swings at props too low to face pass through.

var state: MatchState
var spectator_camera: SpectatorCamera
var mode_id := &""
var map_id := &""
var map: MapRoot

var _dirty := false
var _outfits_dirty := true ## Server only: whether the next snapshot must include full player outfits.
var _last_state_frame := -10 ## Server only: physics frame of the last state broadcast.
## Server only: peer id -> the tick their current swing ends.
var _busy_until: Dictionary[int, int] = {}
var _reloading: Dictionary[int, Dictionary] = {} ## On the server, who is reloading what.
var _reload_until := 0 ## When the local player's reload ends, in milliseconds.
var _reload_msec := 0
var _reload_sounds: Tween
var _cooling_until: Dictionary[Array, int] = {} ## [player id, move] -> the tick when they can do it again.
## Server only: active melee swings during their hit window, peer id -> swing state.
var _swings: Dictionary[int, Dictionary] = {}
var _charging: Dictionary[int, int] = {} ## Server only: peer id -> the tick they started to charge their attack, see AttackDef.charge_seconds.
## Server only: whatever has been thrown and is still in flight, uid -> [who threw it, its AttackDef, when, where it was]. Bodies have minus the player's id.
var _thrown: Dictionary[int, Array] = {}
## Server only: carrier -> the body on their shoulder.
var _carrying: Dictionary[int, int] = {}
## Server only: whoever has been told that they have a chest in their arms.
var _hauling: Dictionary[int, int] = {}
## Server only: active slot index when a player was last told they hold a jetpack, and the event count for that sync.
var _jetpacking: Dictionary[int, int] = {}
var _jetpack_event: Dictionary[int, int] = {}
var _skating: Dictionary[int, bool] = {} ## Server only: whether a player was last told they are on a skateboard.
## Server only: something broke, so items may have lost what they lay on.
var _items_unsettled := false
var _combos: Dictionary[int, TrickCombo] = {} ## Server only: what each racer is doing right now.
var _judged_tick := 0 ## And the last tick that was looked at for that.
var _on_the_line: Array = [] ## Server only: who has yet to step on their board at the start of a race.
var _arrows_shot := 0
var _arriving: Array[int] = [] ## Server only: who has to be put in the lobby.

@onready var map_holder: Node3D = $Map
@onready var prop_holder: Node3D = $Props
@onready var item_holder: Node3D = $Items
@onready var debris: Debris = $Debris
@onready var player_holder: Node3D = $Players
@onready var music: Music = $Music

const STATS_EVERY := 5.0 ## Seconds between sends of what has been counted.

var _tally: Dictionary[int, Dictionary] = {} ## Server only: peer id -> what to add to their stats, not sent yet.
var _stats_wait := STATS_EVERY


func _ready() -> void:
	add_to_group(&"match")
	var grapple := GRAPPLE.new()
	grapple.name = "Grapple"
	add_child(grapple)
	spectator_camera = SpectatorCamera.new()
	spectator_camera.game = self
	add_child(spectator_camera)
	set_mode(DEFAULT_MODE)
	set_map(LOBBY_MAP)
	Session.started.connect(_on_session_started)
	Session.ended.connect(_on_session_ended)
	multiplayer.peer_disconnected.connect(_on_peer_left)


func _physics_process(delta: float) -> void:
	if not Session.is_online():
		return
	if not multiplayer.is_server():
		state.time_left -= delta
		state.next_deal -= delta
		state.hold_left = maxf(state.hold_left - delta, 0.0)
		state.runner_pick_left = maxf(state.runner_pick_left - delta, 0.0)
		return
	_tick_reloads(delta)
	var before := state.phase
	_stats_wait -= delta
	if _stats_wait <= 0.0:
		_stats_wait += STATS_EVERY
		for id: int in state.players:
			_count(id, "seconds", roundi(STATS_EVERY))
		_send_stats()
	if state.tick(delta, Registry.props):
		_dirty = true
		if before == MatchState.Phase.LOBBY and state.phase != before:
			_sync_players() # Those sitting out lose their bodies before anything looks for them.
		if before != state.phase and state.phase == MatchState.Phase.SCORE:
			_count_round()
		if before != state.phase and state.phase == MatchState.Phase.MATCH_OVER:
			_count_match()
		if before != state.phase:
			_send_stats()
		if before != state.phase and state.phase == MatchState.Phase.SCORE and state.rules.round_chests:
			for id in state.round_winners():
				_receive_chest.rpc_id(id, WIN_CHEST)
		if before != state.phase and state.phase == MatchState.Phase.SCORE:
			var for_kills: Array[StringName] = Registry.maps[map_id].kill_achievements
			for id: int in state.players:
				if state.rules.has_teams() and not for_kills.is_empty() and state.team_of(id) >= 0 and state.kills_in_match(id) >= MatchState.KILLING_SPREE:
					_receive_achievement.rpc_id(id, for_kills[state.team_of(id)])
		if before != state.phase and state.phase == MatchState.Phase.MATCH_OVER:
			for id in state.winners():
				if not state.rules.round_chests:
					_receive_chest.rpc_id(id, WIN_CHEST)
				_receive_achievement.rpc_id(id, &"win_match")
				var for_team: Array[StringName] = Registry.maps[map_id].team_achievements
				if state.rules.has_teams() and not for_team.is_empty():
					_receive_achievement.rpc_id(id, for_team[state.team_of(id)])
			for id: int in state.players:
				_receive_achievement.rpc_id(id, &"play_match")
		if before != state.phase and state.phase == MatchState.Phase.FIGHT:
			set_map(state.next_map) # Not every mode has a pick phase before it.
			if state.rules.builder_vs_runners:
				_respawn_bvr_fight()
			elif state.rules.pig_basketball:
				_respawn_teams(state.hold_left)
				state.spawn_pig(map.pig_spawn_position())
				state.spawn_court_gear(Registry.props, map.gear_spawn_positions())
			elif state.rules.team_deathmatch:
				_respawn_teams(state.hold_left)
			else:
				_respawn_everyone(Player.Form.ALIVE, state.hold_left)
				if state.rules.race:
					_on_the_line = state.players.keys()
		elif before != state.phase and state.phase == MatchState.Phase.PLACE:
			if state.rules.builder_vs_runners:
				_respawn_builders(Player.Form.GHOST)
			elif state.rules.team_deathmatch:
				_respawn_teams(0.0, Player.Form.GHOST)
			else:
				_respawn_everyone(Player.Form.GHOST)
		elif before != state.phase and state.phase == MatchState.Phase.LOBBY:
			set_map(LOBBY_MAP)
			_forget_fight()
			_arriving.assign(state.players.keys())
			_outfits_dirty = true # Clients don't have those of anyone who sat out.
		elif before != state.phase and state.phase == MatchState.Phase.PICK:
			set_map(state.next_map)
			if state.rules.builder_vs_runners:
				for id: int in state.builder_ids:
					if get_player(id):
						get_player(id).stop()
				if state.placement_round == 1:
					_respawn_runners()
			else:
				for player: Player in player_holder.get_children():
					player.stop()
	if state.rules.race:
		_judge_tricks()
	for id: int in state.living_ids():
		if id in _arriving:
			continue
		var player := get_player(id)
		if player and player.is_settled() and player.global_position.y < map.kill_height:
			damage(id, FATAL, Vector3.ZERO, 0, MatchState.Death.NORMAL, &"out_of_map")
		if player and player.is_settled() and map.is_at_finish(player.global_position):
			_finish(id)
	for player: Player in player_holder.get_children():
		if player.form == Player.Form.DEAD and map.is_at_finish(player.global_position):
			_finish(player.player_id)
	_track_loose_items()
	for uid: int in _thrown.keys():
		if uid < 0 and NetworkTime.tick > _thrown[uid][2] + 1:
			var body := get_player(-uid).loose_body() if get_player(-uid) else null
			if body:
				_hit_with_thrown(uid, body)
			else:
				_thrown.erase(uid)
	_run_swings(delta)
	_check_charges()
	_tend_pigs(delta)
	for blast in state.burn_fuses(delta):
		_explode(blast)
	_run_statuses(delta)
	_turn_the_dead(delta)
	var spots := {}
	for player: Player in player_holder.get_children():
		spots[player.player_id] = player.global_position
	if state.hand_out(delta, Registry.props, spots):
		_dirty = true
	_settle_items()
	for id: int in _on_the_line.duplicate():
		if get_player(id) == null or state.can_act(id) and not get_player(id).is_stuck():
			_on_the_line.erase(id)
			_dirty = state.players.has(id) and state.toggle_skating(id) or _dirty
	_check_carriers()
	for id in state.revive(delta):
		_arriving.append(id)
		_dirty = true
	var frame := Engine.get_physics_frames()
	var urgent := before != state.phase or not _arriving.is_empty() or _outfits_dirty or state.phase != MatchState.Phase.FIGHT
	if _dirty and (urgent or frame - _last_state_frame >= 2):
		_dirty = false
		_last_state_frame = frame
		var snapshot := state.to_dict()
		if not _outfits_dirty:
			for player: Dictionary in snapshot.players.values():
				player.erase("outfit")
		_outfits_dirty = false
		_receive_state.rpc(mode_id, map_id, snapshot)
	if state.phase == MatchState.Phase.LOBBY: # Now that whoever just joined has a character.
		var spawns := map.spawn_transforms()
		for id in _arriving:
			if get_player(id):
				get_player(id).respawn(spawns[state.players.keys().find(id) % spawns.size()], Player.Form.ALIVE)
	_arriving.clear()


## Starts from a clean slate with this mode's rules, and the map that was chosen last.
func set_mode(id: StringName) -> void:
	if not _tally.is_empty(): # Counted in the old one.
		_send_stats()
	mode_id = id
	var next_map: StringName = state.next_map if state else StringName(Session.options.get("map", DEFAULT_MAP))
	state = MatchState.new(_rules_of(id), Registry.modes[id].objective.new())
	state.next_map = next_map


func _rules_of(id: StringName) -> MatchRules:
	var rules: MatchRules = Registry.modes[id].rules
	if Session.options.has("fast"):
		rules = rules.duplicate()
		rules.rounds = 2
		rules.roll_seconds = 1.0
		rules.pick_seconds = 3.0
		rules.place_seconds = 4.0
		rules.fight_seconds = 8.0
		rules.score_seconds = 1.0
	return rules


## Swaps the map. Clients follow the host.
func set_map(id: StringName) -> void:
	if id == map_id:
		return
	if map:
		map_holder.remove_child(map)
		map.queue_free()
	map_id = id
	map = Registry.maps[id].scene.instantiate()
	map_holder.add_child(map)


func get_player(id: int) -> Player:
	return player_holder.get_node_or_null(str(id)) as Player


func local_player_data() -> Dictionary:
	return state.players.get(multiplayer.get_unique_id(), {})


## True while the local player is only watching the match.
func is_sitting_out() -> bool:
	return state.spectators.has(multiplayer.get_unique_id())


# --- Requests from clients -------------------------------------------------

## These four are for the host only.
func choose_map(id: StringName) -> void:
	if multiplayer.is_server() and state.phase == MatchState.Phase.LOBBY and id in Registry.playable_maps(mode_id):
		state.next_map = id
		_dirty = true


func choose_mode(id: StringName) -> void:
	if multiplayer.is_server() and state.phase == MatchState.Phase.LOBBY and id != mode_id and Registry.modes.has(id):
		mode_id = id
		state.rules = _rules_of(id)
		state.settings.clear()
		state.objective = Registry.modes[id].objective.new()
		if state.next_map not in Registry.playable_maps(id):
			state.next_map = Registry.playable_maps(id)[0]
		_dirty = true


func change_setting(setting: StringName, value: float) -> void:
	if multiplayer.is_server() and state.phase == MatchState.Phase.LOBBY and setting in Registry.modes[mode_id].settings:
		state.change_setting(setting, value)
		_dirty = true


## What comes of clicking the wrong ad on the laptop: a bomb goes off where the host stands. They are back like after a fall.
func blow_up_host() -> void:
	if multiplayer.is_server() and state.phase == MatchState.Phase.LOBBY and get_player(multiplayer.get_unique_id()):
		_explode({id = &"bomb", by = 0, holder = multiplayer.get_unique_id()})
		_receive_achievement(&"click_ad")


## The red button at the top of the lobby's parkour path.
func press_parkour_button() -> void:
	_server_press_parkour_button.rpc_id(1)


## For what the local player achieves outside of a match, such as on the arcade machine.
func earn(achievement: StringName) -> void:
	_receive_achievement(achievement)


## Starts the match for everyone in the lobby.
func request_start() -> void:
	if multiplayer.is_server():
		state.request_start()


## For the host only, who can type a new name on the laptop.
func change_name() -> void:
	var me := local_player_data()
	if multiplayer.is_server() and not me.is_empty():
		me.name = Session.player_name.strip_edges().left(20)
		_dirty = true


## Puts on what was chosen at the wardrobe.
func change_outfit() -> void:
	_server_dress.rpc_id(1, Outfit.load_saved())


func request_sit_out(out: bool) -> void:
	_server_sit_out.rpc_id(1, out)


func request_pick(index: int) -> void:
	_server_pick.rpc_id(1, index)


func request_place(cell: Vector3i, rot: int) -> void:
	_server_place.rpc_id(1, cell, rot)


func request_swap(slot: int) -> void:
	_server_swap.rpc_id(1, slot)


func request_pick_up() -> void:
	_server_pick_up.rpc_id(1)


func request_drop() -> void:
	_server_drop.rpc_id(1)


func request_reload() -> void:
	_server_reload.rpc_id(1)


## `aside` is how far the crosshair's line runs to the right of the eyes.
func request_attack(heavy: bool, aside := 0.0, zoomed := false) -> void:
	_server_attack.rpc_id(1, heavy, aside, zoomed)


func request_charge(on: bool) -> void:
	_server_charge.rpc_id(1, on)


func request_wear() -> void:
	_server_wear.rpc_id(1)


## Steps on or off the skateboard in hand.
func request_skate() -> void:
	_server_skate.rpc_id(1)


## Dies on purpose, for anyone who is stuck.
func request_give_up() -> void:
	_server_give_up.rpc_id(1)


@rpc("any_peer", "call_local", "reliable")
func _server_register(player_name: String, outfit: Dictionary) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	if not state.players.has(id) and not state.spectators.has(id):
		state.add_player(id, player_name.strip_edges().left(20), Outfit.shown(Outfit.cleaned(outfit)))
		_arriving.append(id)
		_outfits_dirty = true
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_press_parkour_button() -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	var player := get_player(id)
	if player and state.phase == MatchState.Phase.LOBBY and spot_in_reach(player) == &"ParkourButton" and not player.is_knocked_out():
		var spawns := map.spawn_transforms()
		player.respawn(spawns[state.players.keys().find(id) % spawns.size()], Player.Form.ALIVE)
		hear(&"click", map.get_node(^"ParkourButton").global_position)
		_receive_stats.rpc_id(id, Stats.MISC, {"parkour": 1}) # The button is the end of the path.
		_receive_achievement.rpc_id(id, &"finish_parkour")


@rpc("any_peer", "call_local", "reliable")
func _server_sit_out(out: bool) -> void:
	if multiplayer.is_server() and state.sit_out(multiplayer.get_remote_sender_id(), out):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_dress(outfit: Dictionary) -> void:
	if multiplayer.is_server() and state.dress(multiplayer.get_remote_sender_id(), Outfit.shown(Outfit.cleaned(outfit))):
		_outfits_dirty = true
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_pick(index: int) -> void:
	if multiplayer.is_server() and state.pick_prop(multiplayer.get_remote_sender_id(), index):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_place(cell: Vector3i, rot: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if multiplayer.is_server() and state.place_prop(id, cell, rot, map):
		_dirty = true
		_count(id, "placed")
	elif _is_able(id) and is_free_of_players(state.held_item(id), cell, rot) and state.place_held(id, cell, rot, map):
		_dirty = true
		_count(id, "placed")


@rpc("any_peer", "call_local", "reliable")
func _server_swap(slot: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if state.hold_prop(id, slot): # A builder switching props.
		_dirty = true
		return
	_commit_jetpack_fuel(id)
	var last := state.last_uid()
	if _is_able(id) and state.swap_to(id, slot, get_player(id).global_position, get_player(id).rotation.y):
		_jetpacking[id] = -2
		_let_fall(id, last)
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_pick_up() -> void:
	var id := multiplayer.get_remote_sender_id()
	if not _is_able(id):
		return
	var body := body_in_reach(get_player(id))
	if body != 0:
		_carry(id, body)
		return
	var loaded := loaded_in_reach(get_player(id))
	if not loaded.is_empty():
		prop_holder.get_node(str(loaded.loaded)).fire(id)
		return
	var item := item_in_reach(get_player(id))
	_commit_jetpack_fuel(id)
	var last := state.last_uid()
	if not item.is_empty() and state.pick_up(id, item.uid, get_player(id).global_position, get_player(id).rotation.y):
		_jetpacking[id] = -2
		_let_fall(id, last)
		_dirty = true
		_count(id, "pickups")
		var def: ItemDef = Registry.items[item.id]
		if def.complaint != &"" and PigModel.mood_of(item.pig) == PigModel.Mood.AWAKE:
			hear(def.complaint, get_player(id).global_position + Vector3.UP * 1.5)


## Drops what is in hand, or puts down whoever is over the shoulder.
@rpc("any_peer", "call_local", "reliable")
func _server_drop() -> void:
	var id := multiplayer.get_remote_sender_id()
	if not _is_able(id):
		return
	_commit_jetpack_fuel(id)
	var last := state.last_uid()
	if state.is_carrying_body(id) and _carrying.has(id):
		_put_down(id, get_player(id).put_down_spot())
	elif state.drop_held(id, get_player(id).global_position, get_player(id).rotation.y):
		_jetpacking[id] = -2
		_let_fall(id, last)
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_skate() -> void:
	var id := multiplayer.get_remote_sender_id()
	if _is_able(id) and not get_player(id).is_stuck() and state.toggle_skating(id):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_reload() -> void:
	var id := multiplayer.get_remote_sender_id()
	if _is_able(id) and not is_reloading(id) and state.can_reload(id):
		_start_reload(id)


## On the server, whether `id` is in the middle of reloading.
func is_reloading(id: int) -> bool:
	return _reloading.has(id)


## How much of the local player's reload is still to come, from 1 to 0.
func reload_left() -> float:
	return clampf(float(_reload_until - Time.get_ticks_msec()) / maxi(_reload_msec, 1), 0.0, 1.0)


func _start_reload(id: int) -> void:
	var held := state.held_item(id)
	_reloading[id] = {item = held, slot = state.players[id].active, left = held.reload_seconds}
	hear(&"swap", get_player(id).global_position + Vector3.UP)
	_show_reload.rpc_id(id, held.reload_seconds)


@rpc("authority", "call_local", "reliable")
func _show_reload(seconds: float) -> void:
	_reload_msec = roundi(seconds * 1000.0)
	_reload_until = Time.get_ticks_msec() + _reload_msec
	_play_reload(seconds)


## The clicks of the local player's own reload, spread over the time it takes. 0 stops them.
func _play_reload(seconds: float) -> void:
	if _reload_sounds:
		_reload_sounds.kill()
	var held := state.held_item(multiplayer.get_unique_id())
	if seconds <= 0.0 or held == null or held.reload_style == &"":
		return
	var parts: Array[Array] = [[&"reload_out", 0.0], [&"reload_rack", seconds - 0.45]]
	if held.reload_style == &"shells":
		for i in floori((seconds - 1.0) / 0.35) + 1:
			parts.append([&"reload_shell", 0.4 + i * 0.35])
	else:
		parts.append([&"reload_in", seconds * 0.5])
	_reload_sounds = create_tween().set_parallel()
	for part in parts:
		_reload_sounds.tween_callback(Sfx.play_flat.bind(part[0])).set_delay(part[1])


## Starts a reload for anyone holding an empty weapon, and finishes those under way.
## Putting the weapon away or being knocked out means starting over.
func _tick_reloads(delta: float) -> void:
	for id: int in _reloading.keys():
		if not state.players.has(id):
			_reloading.erase(id)
	for id: int in state.players:
		var player := get_player(id)
		var able := player != null and state.can_act(id) and not player.is_knocked_out()
		if not _reloading.has(id):
			if able and state.can_reload(id) and state.ammo_of(id) <= 0:
				_start_reload(id)
			continue
		var reload: Dictionary = _reloading[id]
		if not able or state.held_item(id) != reload.item or state.players[id].active != reload.slot:
			_reloading.erase(id)
			_show_reload.rpc_id(id, 0.0)
			continue
		reload.left -= delta
		if reload.left <= 0.0:
			_reloading.erase(id)
			if state.reload(id):
				hear(&"swap", player.global_position + Vector3.UP)
				_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_charge(on: bool) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not on:
		_stop_charge(id)
	elif _is_able(id) and not _charging.has(id):
		if state.charge_of(id) and not is_reloading(id):
			_charging[id] = NetworkTime.tick
			_show_charge.rpc(id, true)


func _stop_charge(id: int) -> void:
	if _charging.erase(id):
		_show_charge.rpc(id, false)


## Whoever is knocked out, caught or has something else in hand has to start over.
func _check_charges() -> void:
	for id: int in _charging.keys():
		var player := get_player(id)
		if player == null or not state.can_act(id) or player.is_knocked_out() or player.is_inside() or state.charge_of(id) == null:
			_stop_charge(id)


@rpc("any_peer", "call_local", "reliable")
func _server_attack(heavy: bool, aside: float, zoomed: bool) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not _is_able(id):
		return
	var attack := state.attack_of(id, heavy)
	if attack == null or not heavy and is_reloading(id) and state.held_item(id) == _reloading[id].item:
		return
	if NetworkTime.tick < _cooling_until.get([id, attack.move], 0):
		return
	if attack.charge_seconds > 0.0:
		var charged := (NetworkTime.tick - _charging[id]) * NetworkTime.ticktime if _charging.has(id) else 0.0
		_stop_charge(id)
		if charged < attack.charge_seconds - LAG_SLACK:
			return
	_cooling_until[[id, attack.move]] = NetworkTime.tick + roundi((attack.cooldown - LAG_SLACK) / NetworkTime.ticktime)
	_busy_until[id] = NetworkTime.tick + roundi((attack.duration - LAG_SLACK) / NetworkTime.ticktime)
	_show_attack.rpc(id, heavy)
	await get_tree().create_timer(attack.hit_delay).timeout
	if not Session.is_online() or not state.can_act(id) or get_player(id).is_knocked_out() or state.attack_of(id, heavy) != attack:
		return
	var held := state.held_item(id)
	var player := get_player(id)
	if held and not held.drinks.is_empty() and not heavy:
		give_status(player, state.drink(id), id)
		_dirty = true
		_count(id, "drinks")
	elif state.shoot(id):
		_dirty = true
		_count(id, "shots")
		var from := player.shot_from(aside)
		var jumping_no_scope := held.scope_fov > 0.0 and not zoomed and not state.is_riding(id) and player.ground_below(Player.SOLID_MASK) == null
		for i in held.pellets:
			var aim := _scatter_shot(from.basis, held.spread * (ZOOMED_SPREAD if zoomed else 1.0)) if held.spread > 0.0 else from.basis
			shoot_arrow(Transform3D(aim, from.origin), id, true, held.id if held.is_dart or held.is_bow or held.stone or held.bullet else &"")
			if jumping_no_scope:
				(get_node("Arrow%d" % _arrows_shot) as Arrow).jumping_no_scope = true
		if attack.self_knockback:
			player.knock_back(from.basis.z * attack.knockback * held.pellets * attack.self_knockback_share)
	elif attack.shoots_puck:
		shoot_arrow(player.puck_from(aside), id, true, Arrow.PUCK)
	elif held and held.is_c4():
		_dirty = true
		if not heavy:
			var blast := state.blow_up(id)
			if not blast.is_empty():
				_explode(blast)
		else:
			var from := player.shot_from(aside)
			state.throw_brick(id, from.origin, player.throw_velocity(-from.basis.z, GRENADE_THROW_SPEED), player.rotation.y)
			_count(id, "throws")
	elif attack.throw_speed > 0.0:
		var from := player.shot_from(aside)
		if state.throw_item(id, from.origin, player.throw_velocity(-from.basis.z, attack.throw_speed), player.rotation.y + PI / 2.0): # Edge first.
			_thrown[state.items[-1].uid] = [id, attack, NetworkTime.tick, from.origin]
			_dirty = true
			_count(id, "throws")
	elif held == null or not held.is_thrown():
		_count(id, "swings")
		_begin_swing(id, attack, heavy, aside)
	elif held.is_hat:
		var from := player.shot_from(aside)
		if state.throw_item(id, from.origin, player.throw_velocity(-from.basis.z, HAT_THROW_SPEED), player.rotation.y):
			_thrown[state.items[-1].uid] = [id, attack, NetworkTime.tick, state.items[-1].at]
			_dirty = true
			_count(id, "throws")
	elif held.is_grenade: # Grenades only hurt when they go off.
		var throw := player.throw_of(held, aside)
		if state.throw_item(id, throw[0], throw[1], player.rotation.y):
			_dirty = true
			_count(id, "throws")
	else:
		var throw := player.throw_of(held, aside)
		var spot := throw[0]
		var push := throw[1]
		if held.is_body and _carrying.has(id):
			_thrown[-_carrying[id]] = [id, HEAVY_HIT, NetworkTime.tick + 1, spot]
			_put_down(id, spot, {velocity = push})
			_count(id, "throws")
		elif state.throw_item(id, spot, push, player.rotation.y + (PI / 2.0 if held.animal_health > 0 and not held.is_person else 0.0)):
			_thrown[state.items[-1].uid] = [id, HEAVY_HIT, NetworkTime.tick, spot]
			_dirty = true
			_count(id, "throws")
			if held.animal_health > 0 and state.items[-1].pig.health > 0:
				hear(held.cry, spot)


## Everything a player has let go of since the item `last` starts out as fast as they are going.
func _let_fall(id: int, last: int) -> void:
	for item: Dictionary in state.items:
		if item.uid > last:
			item.push = get_player(id).travel().limit_length(MOST_DROP_SPEED)


func _carry(id: int, body: int) -> void:
	if body not in _carrying.values():
		if _carrying.has(id):
			_put_down(id, get_player(id).put_down_spot())
		var last := state.last_uid()
		state.carry_body(id, get_player(id).global_position, get_player(id).rotation.y)
		_let_fall(id, last)
		_dirty = true
		_carrying[id] = body
		_thrown.erase(-body)
		get_player(id).add_event({carrying = body})
		get_player(body).add_event({carried_by = id})


@rpc("any_peer", "call_local", "reliable")
func _server_wear() -> void:
	var id := multiplayer.get_remote_sender_id()
	if _is_able(id) and state.wear_hat(id):
		_dirty = true
		_count(id, "hats_worn")


@rpc("any_peer", "call_local", "reliable")
func _server_give_up() -> void:
	var id := multiplayer.get_remote_sender_id()
	if multiplayer.is_server() and state.can_act(id):
		damage(id, FATAL, Vector3.ZERO, 0, MatchState.Death.NORMAL, &"gave_up")


## Whether the prop that this item places would not go through anyone alive there.
func is_free_of_players(held: ItemDef, cell: Vector3i, rot: int) -> bool:
	if held == null or held.places == &"":
		return false
	var def: PropDef = Registry.props[held.places]
	var size := Vector3(0.4, 1.3, 0.4)
	var body: Array[Dictionary] = [{box = AABB(-size / 2.0, size), planes = Geometry3D.build_box_planes(size / 2.0)}]
	return player_holder.get_children().all(func(player: Player) -> bool:
		return not player.alive or not FlatSurfaces.touch(def.solids(), def.transform_at(cell, rot), body, Transform3D(Basis.IDENTITY, player.global_position + Vector3.UP * 0.95)))


# --- Server-only game actions ----------------------------------------------

## The one way to hurt a player. Hazards call this. `push` only throws the hat of the dead. `by` is the attacker or whoever placed the hazard, or 0. `death` is how they die if this kills them.
## `cause` is the item, prop or status that did it, for the kill feed.
## Returns true if it did.
func damage(player_id: int, amount: int, push := Vector3.ZERO, by := 0, death := MatchState.Death.NORMAL, cause := &"") -> bool:
	var health: int = state.players.get(player_id, {}).get("health", 0)
	if multiplayer.is_server() and state.damage(player_id, amount, by, death):
		_dirty = true
		_count_hurt(player_id, health - state.players[player_id].health, by, death, cause)
		var player := get_player(player_id)
		if player and not state.players[player_id].alive:
			var last := state.last_uid()
			state.drop_all(player_id, player.global_position, player.rotation.y)
			_let_fall(player_id, last)
			var head := player.global_position + Vector3.UP * (player.eye_height() + HAT_HEIGHT)
			var fling := (push * HAT_FLING).limit_length(HAT_FLING_LIMIT) + Vector3.UP * HAT_FLING_LIFT
			fling += Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU) * HAT_FLING_SIDE
			state.lose_hat(player_id, head, player.velocity + fling, player.rotation.y)
			var killer: String = state.players[by].name if by != player_id and state.players.has(by) else ""
			_show_kill.rpc(state.players[player_id].name, cause, killer)
		return true
	return false


## Nobody earns anything after the finish. Called every frame, but looks once after every tick.
func _judge_tricks() -> void:
	if NetworkTime.tick == _judged_tick:
		return
	var before := _judged_tick
	_judged_tick = NetworkTime.tick
	if state.phase != MatchState.Phase.FIGHT or state.hold_left > 0.0:
		return
	for id: int in state.living_ids():
		var player := get_player(id)
		if player and not state.players[id].finished:
			if not _combos.has(id):
				_combos[id] = TrickCombo.new()
			# Several ticks can go by at once, with a landing and the next jump in them.
			if player.skate & Skating.AIR and player.skate_touched > before and player.skate_touched <= _judged_tick:
				_add_tricks(id, _combos[id].follow(Skating.ON, 0.0, player.velocity, player.global_position))
			_add_tricks(id, _combos[id].follow(0 if player.is_knocked_out() else player.skate, player.skate_spun, player.velocity, player.global_position))


func _add_tricks(id: int, landed: Dictionary) -> void:
	if not landed.is_empty():
		state.add_tricks(id, landed.points, landed.text)
		_dirty = true


## Takes whoever they carry along, or the round could end a moment before the body gets there.
func _finish(id: int) -> void:
	if _combos.has(id) and state.phase == MatchState.Phase.FIGHT and not state.players[id].finished: # Over the line in the middle of a trick still counts.
		_add_tricks(id, _combos[id].land())
	if state.finish(id):
		_dirty = true
		if state.players[id].alive:
			_count(id, "finishes")
			if state.first_finisher == id:
				_count(id, "first_places")
			if state.players[id].brought != &"":
				_count(id, "brought.%s" % state.players[id].brought)
			if state.stolen_hat(id) != &"":
				_count(id, "hats_stolen")
		if state.players[id].looted != &"":
			_count(id, "chests")
		if state.players[id].alive and get_player(id):
			get_player(id).stop(Player.Form.FINISHED)
		var brought: ItemDef = Registry.items.get(state.players[id].brought)
		if brought and brought.thanks != &"" and get_player(id):
			hear(brought.thanks, get_player(id).global_position + Vector3.UP * 1.5) # The clip waits a moment, for the finish sound.
		if state.players[id].looted != &"":
			_receive_chest.rpc_id(id, state.players[id].looted)
		if state.players[id].alive and state.stolen_hat(id) != &"":
			_receive_hat.rpc_id(id, state.stolen_hat(id))
		var animal: StringName = state.players[id].brought
		if state.players[id].alive and animal in [&"pig", &"pony"]:
			_receive_achievement.rpc_id(id, StringName("extract_%s" % animal))
		if _carrying.has(id):
			_finish(_carrying[id])


## Adds to a player's stats, to be sent with the next lot. Nothing counts in the lobby or while debug testing.
func _count(id: int, key: String, amount := 1) -> void:
	if amount <= 0 or not state.players.has(id) or state.phase == MatchState.Phase.LOBBY or Registry.modes[mode_id].order >= GameMode.LAST:
		return
	var counts: Dictionary = _tally.get_or_add(id, {})
	counts[key] = counts.get(key, 0) + amount


func _count_hurt(id: int, amount: int, by: int, death: MatchState.Death, cause: StringName) -> void:
	var other := by != id and state.players.has(by)
	_count(id, "damage_taken", amount)
	if other:
		_count(by, "damage_dealt", amount)
	if state.players[id].alive:
		return
	var what := String(cause) if cause != &"" else "other"
	_count(id, "deaths")
	_count(id, "death.%s" % what)
	if death == MatchState.Death.BURNED:
		_count(id, "deaths_burned")
	elif death == MatchState.Death.DISMEMBERED:
		_count(id, "deaths_dismembered")
	if by == id:
		_count(id, "self_kills")
	elif other and state.rules.team_deathmatch and state.team_of(by) == state.team_of(id):
		_count(by, "team_kills")
	elif other:
		_count(by, "kills")
		_count(by, "kill.%s" % what)


func _count_round() -> void:
	for id: int in state.players:
		var player: Dictionary = state.players[id]
		_count(id, "rounds")
		var earned: Array = player.earned
		if state.is_runner(id): # Their side scores together.
			earned = state.team_earned
		elif state.rules.pig_basketball and state.team_of(id) >= 0:
			earned = state.teams_earned[state.team_of(id)]
		for entry: Array in earned:
			if entry[0] == state.round_number:
				_count(id, "points", entry[2])
				_count(id, "score.%s" % entry[1], entry[2])


func _count_match() -> void:
	var winners := state.winners()
	for id: int in state.players:
		var result := "draws" if winners.is_empty() else "wins" if id in winners else "losses"
		_count(id, "matches")
		_count(id, result)
		_count(id, "map.%s" % map_id)
		if result == "wins":
			_count(id, "map_won.%s" % map_id)


func _send_stats() -> void:
	for id: int in _tally:
		_receive_stats.rpc_id(id, mode_id, _tally[id])
	_tally.clear()


func _is_able(id: int) -> bool:
	return multiplayer.is_server() and state.can_act(id) and get_player(id) != null and not get_player(id).is_knocked_out() and not get_player(id).is_inside() and NetworkTime.tick >= _busy_until.get(id, 0)


func _begin_swing(attacker_id: int, attack: AttackDef, heavy: bool, aside: float) -> void:
	var swing := {
		attack = attack,
		heavy = heavy,
		aside = aside,
		left = attack.hit_window,
		hit_players = {},
		hit_pigs = [],
		hit_items = {},
		hit_prop = false,
		cause = state.held_item(attacker_id).id if state.held_item(attacker_id) else &"",
	}
	_swings[attacker_id] = swing
	_step_swing(attacker_id, swing)
	if swing.left <= 0.0:
		_swings.erase(attacker_id)


func _run_swings(delta: float) -> void:
	for id: int in _swings.keys():
		var swing: Dictionary = _swings[id]
		var attacker := get_player(id)
		if attacker == null or not state.can_act(id) or attacker.is_knocked_out() or attacker.is_inside() or state.attack_of(id, swing.heavy) != swing.attack:
			_swings.erase(id)
			continue
		_step_swing(id, swing)
		swing.left -= delta
		if swing.left <= 0.0:
			_swings.erase(id)


func _step_swing(attacker_id: int, swing: Dictionary) -> void:
	var attacker := get_player(attacker_id)
	var attack: AttackDef = swing.attack
	var from := attacker.melee_from(attack.reach, swing.aside, attack.arc_degrees >= 360.0)
	for id: int in _hittable():
		if swing.hit_players.has(id):
			continue
		var target := get_player(id)
		if id == attacker_id or target == null or not attack.reaches(from, target.global_position, Player.BODY_RADIUS, target.body_height()):
			continue
		var aim_y := 0.4 if target.form == Player.Form.DEAD or target.is_knocked_out() else target.body_height() * 0.6
		if attacker.can_reach(target.global_position + Vector3.UP * aim_y):
			swing.hit_players[id] = true
			if _strike(id, attack, attacker.global_position.direction_to(target.global_position), attacker_id, attack.knockout_chance, -1, false, swing.cause):
				_confirm_hit(attacker_id)
	for found in _pigs():
		if swing.hit_pigs.any(func(hit_pig: Dictionary) -> bool: return is_same(hit_pig, found.pig)):
			continue
		if found.holder != attacker_id and attack.reaches(from, found.at + Vector3.DOWN * MatchState.PIG_MIDDLE, MatchState.PIG_MIDDLE, MatchState.PIG_MIDDLE + (Pig.PERSON_TOP if found.body and found.body.def.enemy and found.body.is_standing_person() else MatchState.PIG_MIDDLE)) and attacker.can_reach(found.at):
			swing.hit_pigs.append(found.pig)
			if _strike_pig(found, attack, attacker.global_position.direction_to(found.at), attack.knockout_chance):
				_confirm_hit(attacker_id)
	for found in _destructible_items():
		if swing.hit_items.has(found.uid):
			continue
		if attack.reaches(from, found.at + Vector3.DOWN * found.middle, found.middle, found.middle * 2.0) and attacker.can_reach(found.at):
			swing.hit_items[found.uid] = true
			if _hurt_item(found.uid, roundi(attack.damage * attack.prop_damage_scale), attacker_id, found.at):
				_dirty = true
				hear("hit_" + Registry.items[found.id].sound_material, found.at)
	if not swing.hit_prop and swing.hit_items.is_empty():
		var part := _prop_in_reach(attacker, from, attack.reach)
		if _hurt_prop(part, roundi(attack.damage * attack.prop_damage_scale), attacker_id):
			swing.hit_prop = true
			_dirty = true
			var ahead := -from.basis.z * attack.reach * 0.6
			hear("hit_" + sound_material_of(_prop_of(part)), from.origin + ahead)


## The body of the placed prop a swing hits, or null: the one being looked at, else whatever is in front of the legs.
func _prop_in_reach(player: Player, from: Transform3D, reach: float) -> Node:
	var low := player.global_position + Vector3.UP * LOW_HIT_HEIGHT
	var ahead := Basis(Vector3.UP, player.rotation.y) * Vector3.FORWARD * reach
	var part := _prop_along(from.origin, from.origin - from.basis.z * reach, false)
	if part == null:
		part = _prop_along(low, low + ahead, true)
	if part == null: # Spikes are nearly flat.
		part = _prop_along(low, player.global_position + ahead + Vector3.DOWN * 0.1, true)
	return part


## `past_floors` ignores floors, so that fighting on a bridge doesn't wear it down.
func _prop_along(from: Vector3, to: Vector3, past_floors: bool) -> Node:
	var query := PhysicsRayQueryParameters3D.create(from, to, Player.SOLID_MASK)
	while true:
		var hit := get_world_3d().direct_space_state.intersect_ray(query)
		if hit.is_empty() or not prop_holder.is_ancestor_of(hit.collider):
			return null
		if not past_floors or not _prop_of(hit.collider).get_meta(&"def").is_floor or hit.collider.is_in_group(PropDef.WEAK_SPOT):
			return hit.collider
		query.exclude = query.exclude + [hit.rid]
	return null


## The placed prop that a node is part of, or null.
func _prop_of(part: Node) -> Node:
	while part and part.get_parent() != prop_holder:
		part = part.get_parent()
	return part


## Damages the prop that a body is part of. Returns true if it took any. Weak spots break it at once.
func _hurt_prop(part: Node, amount: int, by := 0) -> bool:
	var prop := _prop_of(part)
	if prop == null:
		return false
	if amount > 0 and part.is_in_group(PropDef.WEAK_SPOT):
		amount = prop.get_meta(&"def").health
	var blasts: Array[Dictionary] = []
	if not state.damage_prop(str(prop.name).to_int(), amount, by, blasts):
		return false
	_detonate_props(blasts)
	return true


## Takes the body off a carrier's shoulder. Either of them may have left the game.
func _put_down(id: int, spot: Vector3, event := {}) -> void:
	var body := get_player(_carrying[id])
	_carrying.erase(id)
	state.put_down_body(id)
	_dirty = true
	if get_player(id):
		get_player(id).add_event({carrying = 0})
	if body:
		event.merge({carried_by = 0, at = spot})
		body.add_event(event)


## Drops whoever has come round, and everyone whose carrier can't hold them any more.
func _check_carriers() -> void:
	for id: int in _carrying.keys():
		var carrier := get_player(id)
		var body := get_player(_carrying[id])
		var awake: bool = body != null and state.players[_carrying[id]].alive and NetworkTime.tick >= body.out_until
		if carrier == null or body == null or awake or not state.can_act(id) or carrier.is_knocked_out() or not state.is_carrying_body(id):
			_put_down(id, carrier.put_down_spot() if carrier else body.global_position if body else Vector3.ZERO)
	# Movement can't look at slots, which aren't synced by tick, so it has to be told about chests, bombs, mounts, jetpacks and skateboards.
	for id: int in state.players:
		var player := get_player(id)
		var threw_off := state.is_skating(id) and player != null and player.is_knocked_out() and player.skate == 0
		if threw_off and player.crashed:
			damage(id, Skating.CRASH_DAMAGE, Vector3.ZERO, 0, MatchState.Death.NORMAL, &"skateboard")
		if player and player.fall_damage > 0:
			damage(id, player.fall_damage, Vector3.ZERO, 0, MatchState.Death.NORMAL, &"fall")
			player.fall_damage = 0
		if player and player.is_knocked_out():
			_commit_jetpack_fuel(id)
			var last := state.last_uid()
			if state.drop_on_knockout(id, player.global_position, player.rotation.y):
				_jetpacking[id] = -2
				_let_fall(id, last)
				_dirty = true
		elif state.is_riding(id) and (player == null or not state.can_act(id)):
			var last := state.last_uid()
			if state.release_held(id, player.global_position if player else Vector3.ZERO, player.rotation.y if player else 0.0):
				_let_fall(id, last)
				_dirty = true
		var held := state.held_item(id)
		var burden := 0 if held == null or not held.in_arms else Player.MOUNT if state.is_riding(id) else Player.CHEST if held.is_loot or held.animal_health > 0 else Player.BOMB
		if player and burden != _hauling.get(id, 0):
			_hauling[id] = burden
			player.add_event({carrying = burden if burden != 0 else _carrying.get(id, 0)})
		var jp_slot: int = state.players[id].active if state.can_act(id) and held and held.is_jetpack else -1
		if player and jp_slot != _jetpacking.get(id, -1):
			_jetpacking[id] = jp_slot
			var mode := 0 if jp_slot < 0 else (2 if held.jetpack_auto else 1)
			player.add_event({jetpack_fuel = float(state.jetpack_fuel_of(id)) if jp_slot >= 0 else -1.0, jetpack_mode = mode})
			_jetpack_event[id] = player.event_count()
		elif jp_slot >= 0:
			_commit_jetpack_fuel(id)
		var coasting: bool = state.rules.race and state.players[id].alive and state.players[id].finished # They roll on after the finish.
		var skating := player != null and (state.can_act(id) or coasting) and state.is_skating(id) and not player.is_knocked_out() and not player.is_inside() and not player.is_stuck()
		if state.players[id].skating and not skating:
			state.players[id].skating = false
			_dirty = true
		if player and skating != _skating.get(id, false):
			_skating[id] = skating
			player.add_event({skate = skating})


## Writes fuel burned in Player._rollback_tick back to MatchState so drops and swaps preserve it.
func _commit_jetpack_fuel(id: int) -> void:
	var player := get_player(id)
	if player == null or _jetpacking.get(id, -1) < 0 or player.events_taken < _jetpack_event.get(id, 0) or player.jetpack_fuel < 0.0:
		return
	var fuel := ceili(player.jetpack_fuel)
	if fuel < state.jetpack_fuel_of(id):
		var blasts: Array[Dictionary] = []
		state.set_jetpack_fuel(id, fuel, blasts)
		for blast in blasts:
			_jetpacking[id] = -2
			_explode(blast)


## Hurts the animal a player rides, if any. Returns true if it did.
func hurt_mount(rider: Player, amount: int, death := MatchState.Death.NORMAL, status := &"") -> bool:
	if not state.is_riding(rider.player_id):
		return false
	var mount: Dictionary = state.players[rider.player_id].pig
	if not hurt_pig(mount, null, rider.global_position + Vector3.UP * MOUNT_MIDDLE, amount, false, death):
		return false
	if status != &"":
		state.give_status(mount, status)
	return true


## Shows whoever landed a hit a hit marker, if they are still here.
func _confirm_hit(by: int) -> void:
	if state.players.has(by):
		_show_hit.rpc_id(by)


## The living, and the dead that lie around loose.
func _hittable() -> Array:
	return state.living_ids() + state.players.keys().filter(func(id: int) -> bool:
		var body := get_player(id)
		return not state.players[id].alive and body != null and body.form == Player.Form.DEAD and body.carried_by == 0 and not body.is_inside())


## Hurts, pushes and maybe knocks out one player. Returns true if it did. The dead are only pushed.
func _strike(id: int, attack: AttackDef, direction: Vector3, by: int, knockout_chance: float, bomb_damage := -1, on_head := false, cause := &"") -> bool:
	var push := direction * attack.knockback
	push.y = maxf(push.y, attack.lift)
	if not state.players[id].alive:
		hear(attack.sound_name() + "_hit", get_player(id).global_position)
		if attack.lifts:
			get_player(id).knock_back(push)
		return false
	var hit_damage := attack.head_damage if on_head and attack.head_damage > 0 else attack.damage
	var bomb_hit := bomb_damage if bomb_damage >= 0 else roundi(hit_damage * attack.prop_damage_scale)
	if hurt_held_bomb(id, bomb_hit, by) and not state.players[id].alive:
		hear(attack.sound_name() + "_hit", get_player(id).global_position + Vector3.UP)
		return true
	if not damage(id, hit_damage, push, by, attack.death, cause):
		return false
	var target := get_player(id)
	hear(attack.sound_name() + "_hit", target.global_position + Vector3.UP)
	var knocked_out: bool = state.players[id].alive and not target.is_knocked_out() and randf() < knockout_chance
	if knocked_out:
		_count(id, "knocked_out")
		if by != id:
			_count(by, "knockouts")
	if attack.lifts or knocked_out:
		target.knock_back(push, state.rules.knockout_seconds if knocked_out else 0.0)
	if attack.status != &"" and randf() < attack.status_chance:
		give_status(target, attack.status, by)
	return true


## The bars round a princess, for explosions to go through.
func cage_of(pig: Dictionary) -> Array[RID]:
	if pig.has("caged"):
		for item: Dictionary in state.items:
			if is_same(item.get("pig"), pig) and prop_holder.has_node(str(item.from)):
				return [(prop_holder.get_node(str(item.from)).get_node(^"Body") as CollisionObject3D).get_rid()]
	return []


## The player over someone's shoulder, or null.
func carried_on(id: int) -> Player:
	return get_player(_carrying[id]) if _carrying.has(id) else null


## Every pig there is, as {pig, body, at, holder}. body: its Pig, or null while a player holds it.
func _pigs() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for item: Dictionary in state.items:
		var body := item_holder.get_node_or_null(str(item.uid)) as Pig
		if body:
			found.append({pig = item.pig, body = body, at = body.position, holder = 0})
	for id: int in state.players:
		if not state.players[id].pig.is_empty() and get_player(id):
			var height := MOUNT_MIDDLE if state.is_riding(id) else 1.0
			found.append({pig = state.players[id].pig, body = null, at = get_player(id).global_position + Vector3.UP * height, holder = id})
	return found


## The stretch between `from` and `to` as it passes a pig, or someone standing: [nearest spot on it, nearest spot on them].
func _pass_pig(found: Dictionary, from: Vector3, to: Vector3) -> PackedVector3Array:
	if found.body and found.body.is_standing_person():
		return Geometry3D.get_closest_points_between_segments(from, to, found.at, found.at + Vector3.UP * Pig.PERSON_TOP)
	return [Geometry3D.get_closest_point_to_segment(found.at, from, to), found.at]


## The same for a dead player, by whichever part of them is nearest.
func _pass_dead(body: Player, from: Vector3, to: Vector3) -> PackedVector3Array:
	var best := PackedVector3Array([from, Vector3.INF])
	for bone: Transform3D in body.bones().values():
		var part := bone.origin + bone.basis.y.normalized() * 0.1
		var spot := Geometry3D.get_closest_point_to_segment(part, from, to)
		if spot.distance_to(part) < best[0].distance_to(best[1]):
			best = [spot, part]
	return best


## Every destructible item lying around (not inside a cannon), as {uid, id, node, at, middle, radius, tall}.
func _destructible_items() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for item: Dictionary in state.items:
		if item.get("health", 0) <= 0 or item.has("inside"):
			continue
		var node := item_holder.get_node_or_null(str(item.uid)) as Node3D
		if node == null:
			continue
		var def: ItemDef = Registry.items[item.id]
		var at := node.position if node is LooseItem else node.position + Vector3.UP * def.middle()
		found.append({uid = item.uid, id = item.id, node = node, at = at, middle = def.middle(), radius = def.radius(), tall = def.in_arms})
	return found


func _hurt_item(uid: int, amount: int, by := 0, at := Vector3.INF) -> bool:
	var blasts: Array[Dictionary] = []
	if not state.damage_item(uid, amount, by, at, blasts):
		return false
	if not blasts.is_empty():
		_thrown.erase(uid)
		for blast in blasts:
			_explode(blast)
	return true


## Server only. Hurts a bomb barrel a player is holding, detonating it in their hands at 0 health.
func hurt_held_bomb(player_id: int, amount: int, by := 0) -> bool:
	var blasts: Array[Dictionary] = []
	if not multiplayer.is_server() or not state.damage_held_bomb(player_id, amount, by, blasts):
		return false
	_dirty = true
	for blast in blasts:
		_explode(blast)
	return true


## Whatever a Wrecking Ball at `at` touches on its way along `heading`. `spared` is who it hit lately -> the tick until when.
func hit_with_ball(at: Vector3, heading: Vector3, attack: AttackDef, by: int, spared: Dictionary, cause := &"") -> void:
	var push_from := func(middle: Vector3) -> Vector3:
		return (heading.normalized() + ((middle - at) * Vector3(1, 0, 1)).normalized()).normalized()
	for id: int in _hittable():
		var target := get_player(id)
		if target == null or target.carried_by != 0 or target.is_inside() or spared.get(id, 0) > NetworkTime.tick:
			continue
		var low := target.global_position + Vector3.UP * 0.3
		var high := target.global_position + Vector3.UP * (0.3 if target.is_limp() else target.eye_height() - 0.1)
		if Geometry3D.get_closest_point_to_segment(at, low, high).distance_to(at) < WreckingBall.RADIUS + 0.35:
			spared[id] = NetworkTime.tick + WreckingBall.SPARED_TICKS
			_strike(id, attack, push_from.call(low), by, attack.knockout_chance, FATAL, false, cause)
	for found in _pigs():
		var key := str(found.body.name) if found.body else ""
		if found.body and not found.body.freeze and spared.get(key, 0) <= NetworkTime.tick \
				and _pass_pig(found, at, at + Vector3.UP * 0.01)[1].distance_to(at) < WreckingBall.RADIUS + 0.35:
			spared[key] = NetworkTime.tick + WreckingBall.SPARED_TICKS
			_strike_pig(found, attack, push_from.call(found.at), attack.knockout_chance)
	for found in _destructible_items():
		if found.at.distance_to(at) < WreckingBall.RADIUS + found.radius and _hurt_item(found.uid, FATAL, by, found.at):
			_dirty = true


## Breaks the prop that a body is part of at once.
func smash_prop(part: Node, by := 0) -> void:
	if _hurt_prop(part, FATAL, by):
		_dirty = true


## Boxes round everything that the Princess keeps away from: props that hurt, lit bombs, enemies that are awake, and players about to blow up or on fire.
func dangers() -> Array[AABB]:
	var found: Array[AABB] = []
	for placed: Dictionary in state.props:
		var def: PropDef = Registry.props[placed.id]
		if def.is_danger and placed.health > 0:
			found.append_array([def.transform_at(placed.cell, placed.rot) * WreckingBall.room()] if def.swings else def.bounds_at(placed.cell, placed.rot))
	for item: Dictionary in state.items:
		if item.has("fuse") or Registry.items[item.id].enemy and PigModel.mood_of(item.pig) == PigModel.Mood.AWAKE:
			found.append(AABB(item.at, Vector3.ZERO))
	for id: int in state.living_ids():
		var player: Dictionary = state.players[id]
		if get_player(id) and (not player.bomb.is_empty() or player.statuses.has(&"explosive") or player.statuses.has(&"burning")):
			found.append(AABB(get_player(id).global_position, Vector3.ZERO))
	return found


## The one way to hurt a pig. `body` is null while a player holds it. Returns true if it did.
func hurt_pig(pig: Dictionary, body: Pig, at: Vector3, amount: int, knocks_out := false, death := MatchState.Death.NORMAL, through_bars := false) -> bool:
	var mood := PigModel.mood_of(pig)
	if not multiplayer.is_server() or not state.hurt_pig(pig, amount, knocks_out, death, through_bars):
		return false
	_dirty = true
	var cry: StringName = body.def.cry if body else &"pig_squeal"
	var rider_id := 0
	for id: int in state.players: # Or whoever has it.
		if is_same(state.players[id].pig, pig) and state.held_item(id):
			cry = state.held_item(id).cry
			if state.is_riding(id):
				rider_id = id
	for item: Dictionary in state.items: # Or dropped it just now.
		if is_same(item.get("pig"), pig):
			cry = Registry.items[item.id].cry
	if body and body.def.enemy and PigModel.mood_of(pig) != mood:
		cry = body.def.enemy.death_cry if pig.health <= 0 else body.def.enemy.knockout_cry
	if rider_id != 0 and PigModel.mood_of(pig) != PigModel.Mood.AWAKE:
		var rider := get_player(rider_id)
		var last := state.last_uid()
		if state.release_held(rider_id, rider.global_position if rider else at, rider.rotation.y if rider else 0.0):
			_let_fall(rider_id, last)
	elif body:
		body.show_pig(pig)
	hear(cry, at)
	return true


func _strike_pig(found: Dictionary, attack: AttackDef, direction: Vector3, knockout_chance: float) -> bool:
	var push := Vector3(direction.x, 0, direction.z) * attack.knockback
	push += Vector3.UP * maxf(Player.KNOCK_LIFT + push.length() * Player.KNOCK_LIFT_SHARE, attack.lift)
	if found.pig.health <= 0 and found.body and not found.body.freeze and not found.pig.has("caged"): # Like dead players.
		hear(attack.sound_name() + "_hit", found.at)
		if attack.lifts:
			found.body.knock(push)
		return false
	if not hurt_pig(found.pig, found.body, found.at, attack.damage, randf() < knockout_chance, attack.death):
		return false
	hear(attack.sound_name() + "_hit", found.at)
	if attack.status != &"" and randf() < attack.status_chance:
		state.give_status(found.pig, attack.status)
	if found.body and attack.lifts:
		found.body.knock(push)
	return true


## Wakes the knocked out ones once they lie still, and has players nudge the others out of their way.
func _tend_pigs(delta: float) -> void:
	for found in _pigs():
		var body: Pig = found.body
		if (body == null or body.is_still()) and state.rest_pig(found.pig, delta):
			_dirty = true
			if body == null and found.holder != 0 and not state.is_riding(found.holder):
				var held := state.held_item(found.holder)
				if held and held.is_mount and PigModel.mood_of(found.pig) == PigModel.Mood.AWAKE:
					var holder := get_player(found.holder)
					var last := state.last_uid()
					if state.release_held(found.holder, holder.global_position if holder else found.at, holder.rotation.y if holder else 0.0):
						_let_fall(found.holder, last)
		if body == null:
			continue
		body.nudge = Vector3.ZERO
		if body.def.enemy:
			_tend_enemy(body, delta)
			continue
		for id: int in state.living_ids():
			var player := get_player(id)
			if player and player.form == Player.Form.ALIVE and player.carried_by == 0:
				body.nudge_from(player.global_position)


## Keeps enemies out of each other, and has them bite whoever is in reach.
func _tend_enemy(body: Pig, delta: float) -> void:
	body.bite_wait -= delta
	if body.freeze or body.rise_left > 0.0 or PigModel.mood_of(body.pig) != PigModel.Mood.AWAKE:
		return
	for other in item_holder.get_children():
		if other is Pig and other != body and other.def.enemy:
			var gap: Vector3 = (body.position - other.position) * Vector3(1, 0, 1)
			if gap.length() < body.def.enemy.length:
				body.nudge += gap.normalized() * 1.5
	var bite := body.def.enemy.bite
	var winding_up := body.bite_left > 0.0
	body.bite_left = maxf(body.bite_left - delta, 0.0)
	if body.bite_left > 0.0 or body.bite_wait > 0.0 and not winding_up:
		return
	var prey := prey_near(body.chest(), bite.reach)
	if prey == null:
		return
	if body.def.enemy.winds_up and not winding_up:
		body.bite_left = bite.hit_delay
		body.bite_wait = maxf(bite.duration, bite.cooldown)
		hear(bite.sound_name(), body.chest())
		_show_bite.rpc(body.name)
		return
	var biter := {}
	for item: Dictionary in state.items:
		if str(item.uid) == body.name:
			biter = item
	var way := body.position.direction_to(prey.global_position)
	var landed := false
	if prey is Pig:
		landed = _strike_pig({pig = prey.pig, body = prey, at = prey.position, holder = 0}, bite, way, bite.knockout_chance)
	else:
		landed = _strike((prey as Player).player_id, bite, way, biter.get("owner", 0), bite.knockout_chance, -1, false, body.def.id)
		if landed and body.def.id == &"skeleton" and not state.players[(prey as Player).player_id].alive:
			_receive_achievement.rpc_id((prey as Player).player_id, &"killed_by_skeleton")
		if landed and not biter.is_empty():
			state.note_bite((prey as Player).player_id, biter)
	if landed and not winding_up:
		body.bite_wait = maxf(bite.duration, bite.cooldown)
		body.knock(Vector3.UP * 3.0) # A little leap.
		_show_bite.rpc(body.name)


@rpc("authority", "call_local", "reliable")
func _show_bite(biter: String) -> void:
	var body := item_holder.get_node_or_null(biter) as Pig
	if body:
		body.snap()


## The nearest living player or friendly creature that an enemy at `from` can see within `reach`, or null. Nobody before the fight has started.
## A creature in someone's hands doesn't count, but whoever has it does.
func prey_near(from: Vector3, reach: float) -> Node3D:
	var nearest: Node3D = null
	if state.phase != MatchState.Phase.FIGHT or state.hold_left > 0.0:
		return nearest
	for id: int in state.living_ids():
		var player := get_player(id)
		if player == null or player.form != Player.Form.ALIVE or player.is_inside():
			continue
		var low := player.global_position + Vector3.UP * 0.2
		var high := player.global_position + Vector3.UP * (0.4 if player.is_limp() else player.body_height())
		var gap := Geometry3D.get_closest_point_to_segment(from, low, high).distance_to(from)
		var sight := PhysicsRayQueryParameters3D.create(from, low.lerp(high, 0.5), Player.SOLID_MASK)
		if gap < reach and get_world_3d().direct_space_state.intersect_ray(sight).is_empty():
			nearest = player
			reach = gap
	for found in _pigs():
		if found.body == null or found.body.def.enemy or found.body.freeze or found.pig.health <= 0:
			continue
		var spot := _pass_pig(found, from, from + Vector3.UP * 0.01)[1]
		var sight := PhysicsRayQueryParameters3D.create(from, spot, Player.SOLID_MASK)
		if spot.distance_to(from) < reach and get_world_3d().direct_space_state.intersect_ray(sight).is_empty():
			nearest = found.body
			reach = spot.distance_to(from)
	return nearest


func _on_pig_fell(distance: float, body: Pig) -> void:
	var tier := state.rules.fall_tier(distance)
	if tier < 0:
		return
	var knocks_out := randf() < state.rules.fall_knockout_chances[tier]
	if knocks_out or state.rules.fall_damages[tier] > 0:
		hurt_pig(body.pig, body, body.position, state.rules.fall_damages[tier], knocks_out)


func _is_spent_prop(uid: int) -> bool:
	var node := prop_holder.get_node_or_null(str(uid))
	return node is Trap and node.is_spent()


func _detonate_props(blasts: Array[Dictionary]) -> void:
	for blast in blasts:
		if not _is_spent_prop(blast.uid):
			_explode(blast)


## Solid bodies of props that broke this tick and haven't been removed yet, so blasts don't hit them as cover.
func _broken_prop_rids() -> Array[RID]:
	var rids: Array[RID] = []
	for placed: Dictionary in state.props:
		if placed.health > 0:
			continue
		var node := prop_holder.get_node_or_null(str(placed.uid))
		if node:
			for body: PhysicsBody3D in node.find_children("*", "PhysicsBody3D", true, false):
				rids.append(body.get_rid())
	return rids


## Hurts and throws everyone near a bomb or explosive prop, and maybe knocks out survivors, unless something solid is in between. Pieces take much more damage.
func _explode(first: Dictionary) -> void:
	_dirty = true
	var queue: Array[Dictionary] = [first]
	while not queue.is_empty():
		var blast: Dictionary = queue.pop_front()
		var at: Vector3 = blast.at if blast.has("at") else get_player(blast.holder).global_position + Vector3.UP
		var size: BlastDef = Registry.props[blast.prop].blast if blast.has("prop") else Registry.items[blast.id].blast
		var source: StringName = blast.prop if blast.has("prop") else blast.id
		var deadly := size.reach * maxf(1.0 - float(state.max_health()) / size.damage, 0.25) # Some fire even if it can't kill.
		_show_blast.rpc(at, size.reach, deadly)
		var broken := _broken_prop_rids()
		var pigs := _pigs() # Before whoever holds one dies and drops it.
		var chain: Array[Dictionary] = []
		for player: Player in player_holder.get_children():
			var middle := player.global_position + Vector3.UP * (0.9 if player.form == Player.Form.ALIVE else 0.3)
			var distance := middle.distance_to(at)
			var strength := 1.0 - distance / size.reach
			if strength <= 0.0 or not player.form in [Player.Form.ALIVE, Player.Form.DEAD]:
				continue
			var cover := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.2, middle, Player.SOLID_MASK, broken)
			if not get_world_3d().direct_space_state.intersect_ray(cover).is_empty():
				continue
			var close := maxf(1.0 - distance / size.close_reach, 0.0)
			state.damage_held_bomb(player.player_id, ceili(size.prop_damage * strength + size.close_prop_damage * close), blast.by, chain)
			var push := (at.direction_to(middle) * size.push + Vector3.UP * size.lift) * strength
			if damage(player.player_id, ceili(size.damage * strength), push, blast.by, MatchState.Death.BURNED, source) or player.form == Player.Form.DEAD:
				var alive: bool = state.players[player.player_id].alive
				var knocked_out := alive and not player.is_knocked_out() and randf() < strength
				if knocked_out or not alive or player.is_limp():
					push.y *= Player.LIMP_LIFT
				player.add_event({velocity = push, out = roundi(state.rules.knockout_seconds / NetworkTime.ticktime) if knocked_out else 0})
		for found in pigs:
			var strength: float = 1.0 - found.at.distance_to(at) / size.reach
			var cover := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.2, found.at, Player.SOLID_MASK, broken + cage_of(found.pig))
			if strength <= 0.0 or not get_world_3d().direct_space_state.intersect_ray(cover).is_empty():
				continue
			hurt_pig(found.pig, found.body, found.at, ceili(size.damage * strength), randf() < strength, MatchState.Death.BURNED, true)
			var push: Vector3 = (at.direction_to(found.at) * size.push + Vector3.UP * size.lift) * strength
			if found.body:
				found.body.knock(push)
			else: # If it was dropped just now, it isn't there yet.
				for item: Dictionary in state.items:
					if is_same(item.get("pig"), found.pig):
						item.push = push
		for placed: Dictionary in state.props:
			if placed.health <= 0:
				continue
			var gap := INF
			for box in Registry.props[placed.id].bounds_at(placed.cell, placed.rot):
				gap = minf(gap, at.distance_to(at.clamp(box.position, box.end)))
			var def: PropDef = Registry.props[placed.id]
			var weak := def.transform_at(placed.cell, placed.rot) * def.weak_spot
			if weak.has_volume() and at.distance_to(at.clamp(weak.position, weak.end)) < size.reach:
				state.damage_prop(placed.uid, def.health, blast.by, chain)
			elif gap < size.reach:
				var close := maxf(1.0 - gap / size.close_reach, 0.0)
				state.damage_prop(placed.uid, ceili(size.prop_damage * (1.0 - gap / size.reach) + size.close_prop_damage * close), blast.by, chain)
		for found in _destructible_items():
			var gap := maxf(at.distance_to(found.at) - found.radius, 0.0)
			if gap >= size.reach:
				continue
			var cover := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.2, found.at, Player.SOLID_MASK, broken)
			if not get_world_3d().direct_space_state.intersect_ray(cover).is_empty():
				continue
			var close := maxf(1.0 - gap / size.close_reach, 0.0)
			var before := chain.size()
			state.damage_item(found.uid, ceili(size.prop_damage * (1.0 - gap / size.reach) + size.close_prop_damage * close), blast.by, found.at, chain)
			if chain.size() > before:
				_thrown.erase(found.uid)
		var released: StringName = &"" if blast.has("prop") else Registry.items[blast.id].releases
		if released != &"":
			state.add_enemy(released, at + Vector3.UP * 0.1, randf() * TAU, blast.by, Vector3.UP * 6.0)
		for next_blast in chain:
			if not next_blast.has("uid") or not _is_spent_prop(next_blast.uid):
				queue.append(next_blast)


## Hides a loose item or pig from everyone until release_item(). Returns false if it is hidden already.
func swallow_item(uid: int) -> bool:
	var index := state.items.find_custom(func(item: Dictionary) -> bool: return item.uid == uid)
	if index < 0 or state.items[index].has("inside") or state.items[index].has("loaded"):
		return false
	state.items[index].inside = true
	_thrown.erase(uid)
	var loose := item_holder.get_node(str(uid)) as LooseItem
	loose.set_deferred(&"freeze", true)
	loose.hide()
	_dirty = true
	return true


## Puts a loose pig in the barrel of a cannon.
func load_pig(loose: Pig, cannon: int, barrel: Transform3D) -> void:
	var uid := str(loose.name).to_int()
	for item: Dictionary in state.items:
		if item.uid == uid and not item.has("inside") and not item.has("loaded"):
			state.load_pig(item, cannon, barrel)
			_thrown.erase(uid)
			loose.load_in(barrel)
			hear(&"place_metal", barrel.origin)
			_dirty = true


## Brings it back at `at`, flying at `speed`. It hits people like something thrown by `by`.
func release_item(uid: int, at: Vector3, speed: Vector3, by := 0) -> void:
	var index := state.items.find_custom(func(item: Dictionary) -> bool: return item.uid == uid)
	var loose := item_holder.get_node_or_null(str(uid)) as LooseItem
	if index < 0 or loose == null: # A bomb can go off in there.
		return
	state.items[index].erase("inside")
	state.items[index].erase("loaded")
	state.items[index].at = at
	loose.come_unstuck()
	if loose is Pig:
		loose.come_loose()
	loose.position = at
	loose.linear_velocity = speed
	loose.angular_velocity = Vector3.ZERO
	loose.sleeping = false
	loose.is_settled = false
	loose.show()
	if loose is Pig and speed != Vector3.ZERO:
		hurt_pig(loose.pig, loose, at, 0, true)
	var def: ItemDef = Registry.items[state.items[index].id]
	if speed != Vector3.ZERO and not def.is_grenade and not state.items[index].has("armed"):
		_thrown[uid] = [by, def.heavy if def.is_hat or def.is_thrown_heavily() else HEAVY_HIT, NetworkTime.tick, at]
	_dirty = true


## Brings back a player who was swallowed, feet at `at`. Being shot out knocks them out.
func release_player(id: int, at: Vector3, speed: Vector3, by := 0) -> void:
	var player := get_player(id)
	if player == null:
		return
	var shot := speed != Vector3.ZERO
	player.leave_inside(at, speed, state.rules.knockout_seconds if shot and player.form == Player.Form.ALIVE else 0.0)
	if shot:
		_thrown[-id] = [by, HEAVY_HIT, NetworkTime.tick + 1, at]


## Gives a player or a loose pig a buff or debuff from content/statuses. `by` is the attacker or whoever placed the trap, or 0.
func give_status(target: Node3D, id: StringName, by := 0) -> void:
	if not multiplayer.is_server():
		return
	var holder: Dictionary = target.pig if target is Pig else state.players.get((target as Player).player_id, {})
	if not holder.is_empty() and state.give_status(holder, id, by):
		_dirty = true
		if target is Player:
			target.boost(Registry.statuses[id])


func _run_statuses(delta: float) -> void:
	for event in state.run_statuses(delta):
		_dirty = true
		if event.has("blast") and event.has("player") and get_player(event.player):
			_explode({id = event.blast, by = event.by, at = get_player(event.player).global_position + Vector3.UP})
			damage(event.player, FATAL, Vector3.ZERO, event.by, MatchState.Death.BURNED, event.blast)
		if event.amount == 0:
			continue
		if event.has("player"):
			damage(event.player, event.amount, Vector3.ZERO, event.by, event.death, event.status)
			continue
		for found in _pigs():
			if is_same(found.pig, event.pig):
				hurt_pig(found.pig, found.body, found.at, event.amount, false, event.death)


## Has the infected dead get up as enemies, and takes their bodies away. Not while something holds the body.
func _turn_the_dead(delta: float) -> void:
	for id: int in state.players:
		var body := get_player(id)
		if body and body.form == Player.Form.DEAD and body.can_be_swallowed() and body.global_position.y > map.kill_height and state.turn(id, body.global_position, body.rotation.y, delta):
			body.go_inside(body.global_position, GONE_SECONDS)
			_dirty = true


## Gives one of a broken potion's statuses to everyone close by, its thrower too, unless something solid is in between.
func _break_potion(potion: Dictionary) -> void:
	_dirty = true
	var at: Vector3 = potion.at
	_show_splash.rpc(at, potion.id)
	var status: StringName = Registry.items[potion.id].drinks.pick_random()
	var caught: Dictionary[Node3D, Vector3] = {}
	for id: int in state.living_ids():
		if get_player(id) and not get_player(id).is_inside():
			var feet := get_player(id).global_position
			var top := 0.4 if get_player(id).is_limp() else get_player(id).eye_height()
			caught[get_player(id)] = Geometry3D.get_closest_point_to_segment(at, feet + Vector3.UP * 0.3, feet + Vector3.UP * top)
	for found in _pigs():
		if found.holder == 0 and found.body: # A caged princess can't get any.
			caught[found.body] = found.at
	for body in caught:
		if at.distance_to(caught[body]) > Splash.REACH:
			continue
		var cover := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.2, caught[body], Player.SOLID_MASK)
		if get_world_3d().direct_space_state.intersect_ray(cover).is_empty():
			give_status(body, status, potion.by)


## Sets off the thrown bomb or potion that is this item, if it still is one.
func _detonate(uid: int) -> void:
	var bomb := item_holder.get_node_or_null(str(uid)) as LooseItem
	if bomb == null:
		return
	for cannon in get_tree().get_nodes_in_group(&"swallows"): # It may only have bumped into one of these.
		if cannon.take_item(bomb):
			return
	var blast := state.detonate(uid, bomb.position)
	if not blast.is_empty():
		_thrown.erase(uid)
		if Registry.items[blast.id].drinks.is_empty():
			_explode(blast)
		else:
			_break_potion(blast)


## `aim` knocked off by a random amount, up to `degrees` from where it pointed.
func _scatter_shot(aim: Basis, degrees: float) -> Basis:
	var roll := Basis(Vector3.BACK, randf() * TAU)
	return aim * roll * Basis(Vector3.RIGHT, deg_to_rad(degrees) * sqrt(randf())) * roll.inverse()


## Shoots an arrow from `from` towards its -Z. `by` is whoever shot it, or placed what did.
## `by_hand` arrows can't hit them. `dart` is the item, if it is one of those or a slingshot instead, or Arrow.PUCK.
func shoot_arrow(from: Transform3D, by: int, by_hand := false, dart := &"") -> void:
	_arrows_shot += 1
	_show_arrow.rpc(_arrows_shot, from, by, by_hand, dart)


## Hits the first player or pig on the stretch an arrow just flew. Returns true if there was one.
func hit_with_arrow(arrow: Arrow, from: Vector3, to: Vector3) -> bool:
	var direction := from.direction_to(to)
	var nearest := INF
	var strike := Callable()
	var struck: Node3D
	var spot := Vector3.ZERO
	var in_the_head := false
	for id: int in _hittable():
		var target := get_player(id)
		if target == null or arrow.by_hand and id == arrow.by:
			continue
		var feet := target.global_position
		var top := 0.4 if target.is_limp() else target.eye_height() + 0.1
		var near := Geometry3D.get_closest_points_between_segments(from, to, feet + Vector3.UP * 0.4, feet + Vector3.UP * top)
		if target.form == Player.Form.DEAD:
			near = _pass_dead(target, from, to)
		if near[0].distance_to(near[1]) < ARROW_REACH and from.distance_to(near[0]) < nearest:
			nearest = from.distance_to(near[0])
			var on_head := not target.is_limp() and near[0].y > feet.y + target.eye_height() - NECK_DROP
			var ko := maxf(arrow.attack.head_knockout_chance, arrow.attack.knockout_chance) if on_head else arrow.attack.knockout_chance
			strike = _strike.bind(id, arrow.attack, direction, arrow.by, ko, arrow.prop_damage(), on_head, arrow.cause())
			struck = target
			in_the_head = on_head
			spot = near[1] + (near[0] - near[1]).limit_length(STUCK_DEPTH)
	for found in _pigs():
		var near := _pass_pig(found, from, to)
		if found.holder == 0 and near[0].distance_to(near[1]) < ARROW_REACH and from.distance_to(near[0]) < nearest:
			nearest = from.distance_to(near[0])
			strike = _strike_pig.bind(found, arrow.attack, direction, arrow.attack.knockout_chance)
			struck = found.body
			spot = near[1] + (near[0] - near[1]).limit_length(STUCK_DEPTH)
	for found in _destructible_items():
		var near := Geometry3D.get_closest_points_between_segments(from, to, found.at + Vector3.DOWN * 0.2, found.at + Vector3.UP * 0.2) if found.tall else PackedVector3Array([Geometry3D.get_closest_point_to_segment(found.at, from, to), found.at])
		if near[0].distance_to(near[1]) < found.radius and from.distance_to(near[0]) < nearest:
			nearest = from.distance_to(near[0])
			strike = func() -> bool:
				if _hurt_item(found.uid, arrow.prop_damage(), arrow.by, found.at):
					_dirty = true
				hear(arrow.land_sound(), near[0])
				return false
			struck = found.node
			spot = near[1] + (near[0] - near[1]).limit_length(STUCK_DEPTH)
	if strike.is_null():
		return false
	if strike.call() and arrow.by_hand: # Not for the autocrossbows they placed.
		_confirm_hit(arrow.by)
		if struck is Player and in_the_head and arrow.jumping_no_scope and state.players.has(arrow.by):
			_receive_achievement.rpc_id(arrow.by, &"jumping_no_scope")
	if struck is Player or struck is Pig or state.items.any(func(item: Dictionary) -> bool: return str(item.uid) == struck.name):
		_stick_arrow.rpc(arrow.name, struck is Player, struck.name, struck.global_transform.affine_inverse() * spot)
	else:
		_remove_arrow.rpc(arrow.name)
	return true


func hit_prop_with_arrow(collider: Node, amount := ARROW_PROP_DAMAGE, by := 0) -> void:
	if _hurt_prop(collider, amount, by):
		_dirty = true


## Checks the stretch something thrown just flew for players and pigs in the way.
func _hit_with_thrown(uid: int, hat: RigidBody3D) -> bool:
	var by: int = _thrown[uid][0]
	var attack: AttackDef = _thrown[uid][1]
	var from: Vector3 = _thrown[uid][3]
	_thrown[uid][3] = hat.position
	var heavy := attack == HEAVY_HIT
	var reach := HEAVY_HIT_REACH if heavy else HAT_HIT_REACH
	if hat.linear_velocity.length() < (HEAVY_HIT_SPEED if heavy else HAT_HIT_SPEED):
		if not heavy or hat.get_contact_count() > 0: # Heavy things thrown straight up slow down on the way.
			_thrown.erase(uid)
		return false
	var may_hit_thrower: bool = heavy and (NetworkTime.tick - _thrown[uid][2]) * NetworkTime.ticktime > OWN_THROW_GRACE
	for id: int in _hittable():
		var target := get_player(id)
		if id == -uid or target == null or id == by and not may_hit_thrower or heavy and target.is_limp():
			continue
		var feet := target.global_position
		var near := Geometry3D.get_closest_points_between_segments(from, hat.position,
			feet + Vector3.UP * 0.3, feet + Vector3.UP * (target.eye_height() + 0.2))
		if target.form == Player.Form.DEAD:
			near = _pass_dead(target, from, hat.position)
		if near[0].distance_to(near[1]) > reach:
			continue
		var on_head := near[0].y > feet.y + target.eye_height() - NECK_DROP
		var direction := (hat.linear_velocity * Vector3(1, 0, 1)).normalized()
		var thrown := &"body" # A carried player has no item of their own in the air.
		for item: Dictionary in state.items:
			if item.uid == uid:
				thrown = item.id
		if _strike(id, attack, direction, by, maxf(attack.head_knockout_chance, attack.knockout_chance) if on_head else attack.knockout_chance, -1, false, thrown) and id != by:
			_confirm_hit(by)
		_bounce_hat(uid, hat)
		return true
	for found in _pigs():
		var near := _pass_pig(found, from, hat.position)
		if found.holder == 0 and found.body != hat and (found.pig.health > 0 or not heavy) and near[0].distance_to(near[1]) < reach:
			if _strike_pig(found, attack, hat.linear_velocity.normalized(), attack.knockout_chance):
				_confirm_hit(by)
			_bounce_hat(uid, hat)
			return true
	return false


func _bounce_hat(uid: int, hat: RigidBody3D) -> void:
	hat.linear_velocity = hat.linear_velocity * -0.25 + Vector3.UP * 2.0
	_thrown.erase(uid)


## The server moves the hats and chests that are tumbling around and tells everyone where they are.
func _track_loose_items() -> void:
	var moved := {}
	for item: Dictionary in state.items.duplicate():
		var hat := item_holder.get_node_or_null(str(item.uid)) as LooseItem
		if hat == null or item.has("loaded"):
			continue
		var rested := hat.is_settled
		if item.has("armed") and not item.has("inside"):
			hat.follow()
			if not hat.is_stuck and not _stick_brick(item, hat):
				hat.can_sleep = false # It never lies loose.
		if rested and hat.is_settled:
			continue
		if _thrown.has(item.uid) and _hit_with_thrown(item.uid, hat) and item.has("thrown"):
			_detonate(item.uid)
			continue
		item.at = hat.position
		item.turn = hat.quaternion
		moved[item.uid] = [item.at, item.turn]
		if hat.sleeping or hat.is_settled:
			hat.is_settled = true
			_dirty = true # Reliable, in case the last update got lost.
		if item.at.y < map.kill_height:
			if item.has("pig") and item.pig.health > 0:
				hear(Registry.items[item.id].cry, item.at + Vector3.UP * 6.0)
			state.items.erase(item)
			_dirty = true
	if not moved.is_empty() and Engine.get_physics_frames() % 2 == 0:
		_move_loose_items.rpc(moved)


## Sticks thrown C4 to whatever is in its way: anyone but its thrower, a pig or something solid. Returns true if it did.
func _stick_brick(item: Dictionary, brick: LooseItem) -> bool:
	var from: Vector3 = item.at
	for id: int in state.living_ids():
		var target := get_player(id)
		if target == null or id == item.by or target.is_inside():
			continue
		var feet := target.global_position
		var top := 0.4 if target.is_limp() else target.eye_height() - 0.1
		var near := Geometry3D.get_closest_points_between_segments(from, brick.position, feet + Vector3.UP * 0.4, feet + Vector3.UP * top)
		if near[0].distance_to(near[1]) < ARROW_REACH:
			_stick_brick_to(target, near[1], near[1].direction_to(near[0]), BRICK_ON_SKIN, brick)
			return true
	for found in _pigs():
		var near := _pass_pig(found, from, brick.position)
		if found.holder == 0 and found.body and near[0].distance_to(near[1]) < ARROW_REACH:
			_stick_brick_to(found.body, near[1], near[1].direction_to(near[0]), BRICK_ON_SKIN, brick)
			return true
	var ways: Array[Vector3] = [brick.position + brick.linear_velocity * get_physics_process_delta_time() * 1.5 - from]
	if brick.get_contact_count() > 0: # Its middle may have missed what its edge hit.
		from = brick.position
		for side: Vector3 in [Vector3.DOWN, Vector3.UP, Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]:
			ways.append(side * BRICK_FEEL)
	for way in ways:
		var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way, Player.SOLID_MASK))
		if hit.is_empty():
			continue
		if hit.collider.get_parent().is_in_group(&"swallows"):
			hit.collider.get_parent().take_item(brick)
			return false
		_stick_brick_to(hit.collider, hit.position, hit.normal, BRICK_HALF, brick)
		return true
	return false


## Flat against a surface, `gap` from it.
func _stick_brick_to(holder: Node3D, at: Vector3, out: Vector3, gap: float, brick: LooseItem) -> void:
	out = out.normalized() if out.length() > 0.01 else Vector3.UP
	var up := (Vector3.UP if absf(out.y) < 0.9 else Vector3.FORWARD).slide(out).normalized()
	brick.stick_to(holder, Transform3D(Basis(out, up, out.cross(up)), at + out * gap))
	hear(&"c4_stick", brick.position)


## Drops items whose prop broke, once the physics engine knows it is gone.
func _settle_items() -> void:
	if not _items_unsettled:
		return
	_items_unsettled = false
	for item: Dictionary in state.items.duplicate():
		if item.has("loaded"):
			if not state.is_on_prop(item): # It broke.
				release_item(item.uid, item.at, Vector3.ZERO)
			continue
		if item.has("turn"):
			var hat := item_holder.get_node_or_null(str(item.uid)) as LooseItem
			if hat:
				hat.is_settled = false
				hat.sleeping = false
			continue
		if Registry.items[item.id].in_arms:
			state.loosen(item)
			continue
		if state.is_on_prop(item): # Maybe on a wall.
			continue
		var from: Vector3 = item.at + Vector3.UP * 0.1
		var ground := get_world_3d().direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(from, item.at + Vector3.DOWN * STILL_LYING, Player.SOLID_MASK))
		if ground.is_empty() or item.has("on"):
			item.erase("on")
			item.erase("side")
			state.loosen(item)
	_dirty = true


func _forget_fight() -> void:
	_thrown.clear()
	_busy_until.clear() # Ticks start over with every game that is hosted.
	_reloading.clear()
	_reload_until = 0
	_play_reload(0.0)
	_cooling_until.clear()
	_swings.clear()
	_charging.clear()
	_carrying.clear()
	_hauling.clear()
	_jetpacking.clear()
	_jetpack_event.clear()
	_skating.clear()
	_on_the_line.clear()
	_combos.clear()


func _respawn_everyone(form: Player.Form, hold_seconds := 0.0) -> void:
	_forget_fight()
	var spawns := map.spawn_transforms()
	var ids := state.players.keys()
	if state.rules.race: # Side by side in the middle, however few they are.
		spawns = spawns.slice(0, ids.size())
	spawns.shuffle()
	if Registry.modes[mode_id].last_standing: # Spread evenly round the ring instead.
		spawns = map.spawn_transforms()
		ids.shuffle()
		var first := randi() % spawns.size()
		spawns.assign(range(ids.size()).map(func(i: int) -> Transform3D: return spawns[(first + i * spawns.size() / ids.size()) % spawns.size()]))
	for i in ids.size():
		get_player(ids[i]).respawn(spawns[i % spawns.size()], form, hold_seconds)


## Which place someone is in during a race, or finished in, counting from 1.
func race_place(id: int) -> int:
	var place := state.finishers.find(id) + 1
	if place > 0:
		return place
	place = state.finishers.size() + 1
	for other: int in state.living_ids():
		if other not in state.finishers and other != id and get_player(other) and get_player(id) and get_player(other).global_position.z < get_player(id).global_position.z:
			place += 1
	return place


func _respawn_runners() -> void:
	_forget_fight()
	_respawn_at(state.runner_ids(), map.spawn_transforms())


func _respawn_bvr_fight() -> void:
	_forget_fight()
	_respawn_builders(Player.Form.ALIVE)
	# The other runners have been waiting at the start since the round began.
	_respawn_at(state.runner_ids().filter(func(id: int) -> bool: return get_player(id) and get_player(id).form != Player.Form.ALIVE), map.spawn_transforms())


## Side by side, so that several don't start inside each other.
func _respawn_builders(form: Player.Form) -> void:
	var at := map.builder_spawn_transform()
	var offsets: Array[float] = [0.0, 0.8, -0.8, 1.6]
	var ids := state.present_builder_ids()
	for i in ids.size():
		var player := get_player(ids[i])
		if player:
			player.respawn(at.translated_local(Vector3.RIGHT * offsets[i % offsets.size()]), form)


func _respawn_teams(hold_seconds := 0.0, form := Player.Form.ALIVE) -> void:
	_forget_fight()
	for team in 2:
		_respawn_at(state.team_ids(team), map.team_spawn_transforms(team), hold_seconds, form)


## Brings these players to life, or back as ghosts, each at a random one of `spawns`.
func _respawn_at(ids: Array, spawns: Array[Transform3D], hold_seconds := 0.0, form := Player.Form.ALIVE) -> void:
	spawns.shuffle()
	for i in ids.size():
		var player := get_player(ids[i])
		if player:
			player.respawn(spawns[i % spawns.size()], form, hold_seconds)


## Server only. Called by BasketballHoop when a pig (alive or dead) is sucked through the rim.
func score_basket(team: int, at: Vector3, points := 1) -> bool:
	if not multiplayer.is_server():
		return false
	if state.score_basket(team, points):
		hear(&"pig_oink", at)
		_dirty = true
		return true
	return false


## Plays a sound for everyone, for things only the server notices.
func hear(sound: StringName, at: Vector3) -> void:
	_hear.rpc(sound, at)


## Has a placed prop call its set_off() on every machine.
func set_off(uid: int) -> void:
	_set_off.rpc(uid)


## Server only. Everyone sees blood spray up from here.
func splash(at: Vector3) -> void:
	_splash.rpc(at)


# --- Messages from the server ----------------------------------------------

@rpc("authority", "call_local", "reliable")
func _set_off(uid: int) -> void:
	if prop_holder.has_node(str(uid)):
		prop_holder.get_node(str(uid)).set_off()


@rpc("authority", "call_local", "reliable")
func _show_hit() -> void:
	Sfx.play_flat(&"hit_marker")
	hit_landed.emit()


@rpc("authority", "call_local", "unreliable")
func _splash(at: Vector3) -> void:
	Dismember.splash(self, at)


@rpc("authority", "call_local", "reliable")
func _show_kill(who: String, cause: StringName, by: String) -> void:
	killed.emit(who, cause, by)


@rpc("authority", "call_local", "unreliable")
func _hear(sound: StringName, at: Vector3) -> void:
	Sfx.play(sound, at)


@rpc("authority", "call_local", "reliable")
func _show_blast(at: Vector3, reach: float, deadly: float) -> void:
	var blast := Blast.new()
	blast.position = at
	blast.reach = reach
	blast.deadly = deadly
	add_child(blast)


@rpc("authority", "call_local", "reliable")
func _show_splash(at: Vector3, id: StringName) -> void:
	var splash := Splash.new()
	splash.position = at
	splash.color = Registry.items[id].liquid
	add_child(splash)


@rpc("authority", "call_local", "reliable")
func _show_arrow(number: int, from: Transform3D, by: int, by_hand: bool, dart: StringName) -> void:
	var arrow := Arrow.create(self, from, by, by_hand, dart)
	arrow.name = "Arrow%d" % number
	add_child(arrow)


## Leaves an arrow or a dart in a player or an animal, at a spot seen from them.
@rpc("authority", "call_local", "reliable")
func _stick_arrow(arrow: String, in_player: bool, holder: String, spot: Vector3) -> void:
	var struck: Node3D = (player_holder if in_player else item_holder).get_node_or_null(holder)
	if has_node(arrow) and struck:
		(get_node(arrow) as Arrow).stick_in(struck, struck.global_transform * spot)
	else:
		_remove_arrow(arrow)


@rpc("authority", "call_local", "reliable")
func _remove_arrow(arrow: String) -> void:
	if has_node(arrow):
		get_node(arrow).queue_free()


## For whoever brought it to the finish, or won the match: theirs to open in the menu.
@rpc("authority", "call_local", "reliable")
func _receive_chest(id: StringName) -> void:
	Collection.add_chest(id)


## For whoever wore someone else's to the finish: theirs to wear from now on.
@rpc("authority", "call_local", "reliable")
func _receive_hat(id: StringName) -> void:
	if Collection.unlock(id):
		new_hat = id


@rpc("authority", "call_local", "reliable")
func _receive_stats(mode: StringName, counts: Dictionary) -> void:
	Stats.add(mode, counts)


@rpc("authority", "call_local", "reliable")
func _receive_achievement(achievement: StringName) -> void:
	if not Collection.achieved(achievement):
		achieved.emit(achievement)
	var id := Collection.achieve(achievement)
	if id != &"":
		new_hat = id


@rpc("authority", "call_local", "reliable")
func _receive_state(mode: StringName, map_name: StringName, data: Dictionary) -> void:
	if not multiplayer.is_server():
		var known := state.players # set_mode() starts a new state, and most snapshots leave out the outfits.
		if mode != mode_id:
			set_mode(mode)
		set_map(map_name)
		for id: int in data.players:
			if not data.players[id].has("outfit"):
				data.players[id].outfit = known[id].outfit if known.has(id) else Outfit.DEFAULT
		state.from_dict(data)
	if state.phase not in [MatchState.Phase.FIGHT, MatchState.Phase.SCORE]:
		new_hat = &""
	_sync_players()
	_sync_props()
	_sync_items()
	changed.emit()


## Whoever attacked has already seen it, because their own machine doesn't wait for the server.
@rpc("authority", "call_local", "reliable")
func _show_attack(player_id: int, heavy: bool) -> void:
	var player := get_player(player_id)
	if player and not player.is_local():
		player.visual.attack(heavy)


## Like _show_attack().
@rpc("authority", "call_local", "reliable")
func _show_charge(player_id: int, on: bool) -> void:
	var player := get_player(player_id)
	if player and not player.is_local():
		player.visual.charge(state.charge_of(player_id) if on else null)


## uid -> [position, rotation]
@rpc("authority", "call_remote", "unreliable_ordered")
func _move_loose_items(moved: Dictionary) -> void:
	for item: Dictionary in state.items:
		if moved.has(item.uid):
			item.at = moved[item.uid][0]
			item.turn = moved[item.uid][1]
			_glide_item(item)


# --- Scene sync ------------------------------------------------------------

func _sync_players() -> void:
	for node in player_holder.get_children():
		if not state.players.has(str(node.name).to_int()):
			player_holder.remove_child(node)
			node.queue_free()
	for id: int in state.players:
		var player := get_player(id)
		if player == null:
			player = PLAYER_SCENE.instantiate()
			player.setup(id, self)
			player_holder.add_child(player)
		player.apply_data(state.players[id])


func _sync_props() -> void:
	var wanted := {}
	var broken := {}
	for placed: Dictionary in state.props:
		if placed.health > 0:
			wanted[str(placed.uid)] = placed
		else:
			broken[str(placed.uid)] = true
	if state.phase not in [MatchState.Phase.FIGHT, MatchState.Phase.SCORE, MatchState.Phase.MATCH_OVER]:
		debris.clear()
	for node in prop_holder.get_children():
		if not wanted.has(str(node.name)):
			if broken.has(str(node.name)):
				debris.shatter(node.get_meta(&"def"), node.now_at() if node is FlyingPlatform else node.transform)
				Sfx.play("break_" + node.get_meta(&"def").sound_material, node.position)
				if node.get_meta(&"def").weak_spot.has_volume():
					Sfx.play(&"balloon_pop", node.position + Vector3.UP * 2.0)
				_items_unsettled = multiplayer.is_server()
			prop_holder.remove_child(node)
			node.queue_free()
	for key: String in wanted:
		if prop_holder.has_node(key):
			continue
		var placed: Dictionary = wanted[key]
		var def: PropDef = Registry.props[placed.id]
		var node: Node3D = def.scene.instantiate()
		node.name = key
		node.set_meta(&"placed_by", placed.owner)
		node.set_meta(&"prop_id", placed.id)
		node.set_meta(&"def", def)
		debris.prepare(def)
		node.set_meta(&"rot", placed.rot)
		node.transform = def.transform_at(placed.cell, placed.rot)
		def.tilt(node, placed.rot)
		prop_holder.add_child(node)
		# The last one to be placed arrives together with the fight or the next pick.
		if state.phase in [MatchState.Phase.PLACE, MatchState.Phase.FIGHT] or state.phase == MatchState.Phase.PICK and state.placement_round > 1:
			Sfx.play("place_" + def.sound_material, node.position)


func _sync_items() -> void:
	var wanted := {}
	for item: Dictionary in state.items:
		wanted[str(item.uid)] = item
	for node in item_holder.get_children():
		if not wanted.has(str(node.name)):
			item_holder.remove_child(node)
			node.queue_free()
	for key: String in wanted:
		var item: Dictionary = wanted[key]
		if item_holder.has_node(key) and item_holder.get_node(key).get_meta(&"at", item.at) != item.at:
			item_holder.get_node(key).free() # What it lay on broke.
		if item_holder.has_node(key):
			_glide_item(item)
		else:
			var node: Node3D = LooseItem.create(item, multiplayer.is_server()) if item.has("turn") else Registry.items[item.id].lay_out(item.at, item.yaw, item.get("side", 0), item.get("fired", 0))
			node.name = key
			if node is LooseItem and multiplayer.is_server():
				if node is Pig:
					node.landed.connect(func() -> void: hear(&"body_fall", node.position))
					node.fell.connect(_on_pig_fell.bind(node), CONNECT_DEFERRED)
				else:
					if item.has("thrown"):
						node.bumped.connect(_detonate.bind(item.uid), CONNECT_DEFERRED)
					node.landed.connect(func() -> void: hear(("hat_" if Registry.items[item.id].is_hat else "place_") + Registry.items[item.id].sound_material, node.position))
			if not item.has("turn"):
				node.set_meta(&"at", item.at)
				if node is PrincessModel:
					node.show_pig(item.pig)
			item_holder.add_child(node)
		item_holder.get_node(key).visible = not item.has("inside")
		if item_holder.get_node(key) is Pig:
			item_holder.get_node(key).show_pig(item.pig)
			item_holder.get_node(key).tuck_in(item.has("loaded"))


## Clients only: the server's loose items move by themselves.
func _glide_item(item: Dictionary) -> void:
	var hat := item_holder.get_node_or_null(str(item.uid)) as LooseItem
	if hat and not multiplayer.is_server():
		hat.glide_to(item.at, item.turn)


## What there is on the map for a player to use: everything in the lobby, and the arcade machine for runners who are waiting.
func spots_for(player: Player) -> Array[StringName]:
	if not player.alive:
		return []
	if state.phase == MatchState.Phase.LOBBY and map_id == LOBBY_MAP:
		return [&"Laptop", &"Arcade", &"Wardrobe", &"Chests", &"TapePlayer", &"ParkourButton"]
	if state.is_waiting_runner(player.player_id) and map.has_node(^"Arcade"):
		return [&"Arcade"]
	return []


## The nearest of those that the player can reach, or nothing.
func spot_in_reach(player: Player) -> StringName:
	var nearest := &""
	var distance := LOBBY_REACH
	for spot in spots_for(player):
		var gap: float = map.get_node(NodePath(spot)).global_position.distance_to(player.global_position + Vector3.UP)
		if gap < distance:
			nearest = spot
			distance = gap
	return nearest


## Whether the local player can do anything with one of those now.
func has_use_for(spot: StringName) -> bool:
	return spot != &""


## The nearest item a player could pick up, or an empty dictionary.
func item_in_reach(player: Player) -> Dictionary:
	var nearest := {}
	var distance := PICK_UP_REACH
	for item: Dictionary in state.items:
		var gap := (player.global_position + Vector3.UP).distance_to(item.at)
		if gap < distance and not state.is_live_grenade(item) and not item.has("inside") and not item.has("loaded") and not item.get("pig", {}).has("caged") and not MatchState.is_wild(item):
			nearest = item
			distance = gap
	return nearest


## The pig in the nearest cannon this player could fire, unless an item is nearer.
func loaded_in_reach(player: Player) -> Dictionary:
	var middle := player.global_position + Vector3.UP
	var item := item_in_reach(player)
	var nearest := {}
	var distance := CANNON_REACH if item.is_empty() else minf(CANNON_REACH, middle.distance_to(item.at))
	for loaded: Dictionary in state.items:
		if loaded.has("loaded") and middle.distance_to(loaded.at) < distance:
			nearest = loaded
			distance = middle.distance_to(loaded.at)
	return nearest


## The nearest knocked out or dead player someone could pick up, or 0 if an item is about as near.
func body_in_reach(player: Player) -> int:
	var nearest := 0
	var distance := PICK_UP_REACH
	var item := item_in_reach(player)
	if not item.is_empty(): # What the dead drop lies right on top of them.
		distance = (player.global_position + Vector3.UP).distance_to(item.at) - ITEMS_FIRST
	for body: Player in player_holder.get_children():
		var gap := (player.global_position + Vector3.UP).distance_to(body.global_position)
		if body != player and body.is_limp() and not body.is_stuck() and not body.is_inside() and body.carried_by == 0 and gap < distance:
			nearest = body.player_id
			distance = gap
	return nearest


## What a surface the player touches sounds like: wood, stone or metal, or whatever a part of the map says, like grass.
func sound_material_of(collider: Node) -> StringName:
	while collider and collider != self:
		if collider.has_meta(&"def"):
			return collider.get_meta(&"def").sound_material
		if collider.has_meta(&"sound_material"):
			return collider.get_meta(&"sound_material")
		collider = collider.get_parent()
	return Registry.maps[map_id].sound_material


func _on_session_started() -> void:
	if multiplayer.is_server() and Session.options.has("mode"):
		choose_mode(StringName(Session.options.mode))
	_server_register.rpc_id(1, Session.player_name, Outfit.load_saved())


func _on_session_ended(_reason: String) -> void:
	_tally.clear()
	set_mode(DEFAULT_MODE)
	set_map(LOBBY_MAP)
	_arriving.clear()
	_forget_fight()
	_sync_players()
	_sync_props()
	_sync_items()
	changed.emit()


func _on_peer_left(id: int) -> void:
	_swings.erase(id)
	_charging.erase(id)
	_tally.erase(id)
	if multiplayer.is_server() and (state.players.has(id) or state.spectators.has(id)):
		state.remove_player(id)
		_dirty = true
