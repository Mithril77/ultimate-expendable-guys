class_name Match
extends Node3D
## Connects MatchState (the rules) to the network and the scene.
## Server: runs the rules, then broadcasts a full snapshot after every change.
## Everyone: rebuilds players and props from the latest snapshot.

signal changed

const PLAYER_SCENE := preload("res://core/player/player.tscn")
## Used until the host picks one, and by --host.
const DEFAULT_MODE := &"solo_debug"
const PICK_UP_REACH := 2.0
## Forgives requests that arrive a little early, because lag varies.
const LAG_SLACK := 0.1

var state: MatchState
var mode_id := &""
var map: MapRoot

var _dirty := false
## Server only: peer id -> the tick their current swing ends.
var _busy_until: Dictionary[int, int] = {}

@onready var map_holder: Node3D = $Map
@onready var prop_holder: Node3D = $Props
@onready var item_holder: Node3D = $Items
@onready var player_holder: Node3D = $Players


func _ready() -> void:
	add_to_group(&"match")
	set_mode(DEFAULT_MODE)
	# Placeholder choice: the first map found.
	map = Registry.maps.values()[0].scene.instantiate()
	map_holder.add_child(map)
	Session.started.connect(_on_session_started)
	Session.ended.connect(_on_session_ended)
	multiplayer.peer_disconnected.connect(_on_peer_left)


func _physics_process(delta: float) -> void:
	if not Session.is_online():
		return
	if not multiplayer.is_server():
		state.time_left -= delta
		return
	var before := state.phase
	if state.tick(delta, Registry.props):
		_dirty = true
		if before != state.phase and state.phase == MatchState.Phase.FIGHT:
			_respawn_everyone(Player.Form.ALIVE)
		elif before != state.phase and state.phase == MatchState.Phase.PLACE:
			_respawn_everyone(Player.Form.GHOST)
		elif before != state.phase and state.phase in [MatchState.Phase.PICK, MatchState.Phase.LOBBY]:
			for player: Player in player_holder.get_children():
				player.stop()
	for id: int in state.living_ids():
		var player := get_player(id)
		if player and player.is_settled() and player.global_position.y < map.kill_height:
			damage(id, state.rules.max_health)
		if player and player.is_settled() and map.is_at_finish(player.global_position) and state.finish(id):
			_dirty = true
	if _dirty:
		_dirty = false
		_receive_state.rpc(mode_id, state.to_dict())


## Starts from a clean slate with this mode's rules. Call before hosting.
func set_mode(id: StringName) -> void:
	mode_id = id
	var mode: GameMode = Registry.modes[id]
	var rules := mode.rules
	if Session.options.has("fast"):
		rules = rules.duplicate()
		rules.rounds = 2
		rules.pick_seconds = 3.0
		rules.place_seconds = 4.0
		rules.fight_seconds = 8.0
		rules.score_seconds = 1.0
	state = MatchState.new(rules, mode.objective.new())


func get_player(id: int) -> Player:
	return player_holder.get_node_or_null(str(id)) as Player


func local_player_data() -> Dictionary:
	return state.players.get(multiplayer.get_unique_id(), {})


# --- Requests from clients -------------------------------------------------

func request_start() -> void:
	if multiplayer.is_server() and state.start_match(Registry.props):
		_dirty = true


func request_pick(index: int) -> void:
	_server_pick.rpc_id(1, index)


func request_place(cell: Vector3i, rot: int) -> void:
	_server_place.rpc_id(1, cell, rot)


func request_swap(slot: int) -> void:
	_server_swap.rpc_id(1, slot)


func request_pick_up() -> void:
	_server_pick_up.rpc_id(1)


func request_attack(heavy: bool) -> void:
	_server_attack.rpc_id(1, heavy)


@rpc("any_peer", "call_local", "reliable")
func _server_register(player_name: String) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	if not state.players.has(id):
		state.add_player(id, player_name.strip_edges().left(20))
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_pick(index: int) -> void:
	if multiplayer.is_server() and state.pick_prop(multiplayer.get_remote_sender_id(), index):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_place(cell: Vector3i, rot: int) -> void:
	if multiplayer.is_server() and state.place_prop(multiplayer.get_remote_sender_id(), cell, rot, map):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_swap(slot: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if _is_free(id) and state.swap_to(id, slot, get_player(id).drop_spot(), get_player(id).rotation.y):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_pick_up() -> void:
	var id := multiplayer.get_remote_sender_id()
	if not _is_free(id):
		return
	var item := item_in_reach(get_player(id))
	if not item.is_empty() and state.pick_up(id, item.uid, get_player(id).drop_spot(), get_player(id).rotation.y):
		_dirty = true


@rpc("any_peer", "call_local", "reliable")
func _server_attack(heavy: bool) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not _is_free(id):
		return
	var attack := state.attack_of(id, heavy)
	_busy_until[id] = NetworkTime.tick + roundi((attack.duration - LAG_SLACK) / NetworkTime.ticktime)
	_show_attack.rpc(id, heavy)
	await get_tree().create_timer(attack.hit_delay).timeout
	if Session.is_online() and state.can_act(id) and state.attack_of(id, heavy) == attack:
		_hit_in_arc(id, attack)


# --- Server-only game actions ----------------------------------------------

## The one way to hurt a player. Hazards call this. `by` is the attacker or whoever placed the hazard, or 0.
## Returns true if it did.
func damage(player_id: int, amount: int, push := Vector3.ZERO, by := 0) -> bool:
	if multiplayer.is_server() and state.damage(player_id, amount, push, by):
		_dirty = true
		var player := get_player(player_id)
		if player and not state.players[player_id].alive:
			state.drop_all(player_id, player.drop_spot(), player.rotation.y)
		return true
	return false


func _is_free(id: int) -> bool:
	return multiplayer.is_server() and state.can_act(id) and get_player(id) != null and NetworkTime.tick >= _busy_until.get(id, 0)


func _hit_in_arc(attacker_id: int, attack: AttackDef) -> void:
	var attacker := get_player(attacker_id)
	for id: int in state.living_ids():
		var target := get_player(id)
		if id == attacker_id or target == null or not attack.reaches(attacker.global_transform, target.global_position):
			continue
		if attacker.can_reach(target):
			var push := attacker.global_position.direction_to(target.global_position) * attack.knockback
			if damage(id, attack.damage, push, attacker_id) and state.players[id].alive:
				target.knock_back(push)


func _respawn_everyone(form: Player.Form) -> void:
	var spawns := map.spawn_transforms()
	spawns.shuffle()
	var index := 0
	for id: int in state.players:
		get_player(id).respawn(spawns[index % spawns.size()], form)
		index += 1


# --- Messages from the server ----------------------------------------------

@rpc("authority", "call_local", "reliable")
func _receive_state(mode: StringName, data: Dictionary) -> void:
	if not multiplayer.is_server():
		if mode != mode_id:
			set_mode(mode)
		state.from_dict(data)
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
	for placed: Dictionary in state.props:
		wanted[str(placed.uid)] = placed
	for node in prop_holder.get_children():
		if not wanted.has(str(node.name)):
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
		node.transform = def.transform_at(placed.cell, placed.rot)
		prop_holder.add_child(node)


func _sync_items() -> void:
	var wanted := {}
	for item: Dictionary in state.items:
		wanted[str(item.uid)] = item
	for node in item_holder.get_children():
		if not wanted.has(str(node.name)):
			item_holder.remove_child(node)
			node.queue_free()
	for key: String in wanted:
		if not item_holder.has_node(key):
			var item: Dictionary = wanted[key]
			var node: Node3D = Registry.items[item.id].lay_out(item.at, item.yaw)
			node.name = key
			item_holder.add_child(node)


## The nearest item a player could pick up, or an empty dictionary.
func item_in_reach(player: Player) -> Dictionary:
	var nearest := {}
	var distance := PICK_UP_REACH
	for item: Dictionary in state.items:
		var gap := (player.global_position + Vector3.UP).distance_to(item.at)
		if gap < distance:
			nearest = item
			distance = gap
	return nearest


func _on_session_started() -> void:
	_server_register.rpc_id(1, Session.player_name)


func _on_session_ended(_reason: String) -> void:
	set_mode(DEFAULT_MODE)
	_sync_players()
	_sync_props()
	_sync_items()
	changed.emit()


func _on_peer_left(id: int) -> void:
	if multiplayer.is_server() and state.players.has(id):
		state.remove_player(id)
		_dirty = true
