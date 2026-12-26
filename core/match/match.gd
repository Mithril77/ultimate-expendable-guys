class_name Match
extends Node3D
## Connects MatchState (the rules) to the network and the scene.
## Server: runs the rules, then broadcasts a full snapshot after every change.
## Everyone: rebuilds players and props from the latest snapshot.

signal changed

const PLAYER_SCENE := preload("res://core/player/player.tscn")
const PROJECTILE_SCRIPT := preload("res://core/match/projectile.gd")

var state: MatchState
var mode_id := &""
var map: MapRoot

var _last_shot: Dictionary[int, int] = {}
var _dirty := false

@onready var map_holder: Node3D = $Map
@onready var prop_holder: Node3D = $Props
@onready var player_holder: Node3D = $Players
@onready var shot_holder: Node3D = $Shots


func _ready() -> void:
	add_to_group(&"match")
	set_mode(&"default")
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
			if Session.options.has("arm"):
				for id: int in state.players:
					state.give_item(id, StringName(Session.options.arm))
		elif before != state.phase and state.phase == MatchState.Phase.PLACE:
			_respawn_everyone(Player.Form.GHOST)
		elif before != state.phase and state.phase in [MatchState.Phase.PICK, MatchState.Phase.LOBBY]:
			for player: Player in player_holder.get_children():
				player.stop()
	for id: int in state.living_ids():
		var player := get_player(id)
		if player and player.is_settled() and player.global_position.y < map.kill_height:
			damage(id, state.rules.max_health)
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


# --- Server-only game actions ----------------------------------------------

## The one way to hurt a player. Hazards and weapons both call this.
func damage(player_id: int, amount: int, push := Vector3.ZERO) -> void:
	if multiplayer.is_server() and state.damage(player_id, amount, push):
		_dirty = true


## Called by PickupArea when a player touches it.
func take_item(player_id: int, prop_uid: int, item: StringName) -> void:
	if multiplayer.is_server() and state.take_item(player_id, prop_uid, item):
		_dirty = true


## Called by Player on the server for each tick the trigger is held. Uses whatever
## is in the shooter's slot; unarmed does nothing.
func try_fire(shooter_id: int, origin: Vector3, direction: Vector3, tick: int) -> void:
	if state.phase != MatchState.Phase.FIGHT or not state.players[shooter_id].alive:
		return
	var weapon: WeaponDef = Registry.weapons.get(state.players[shooter_id].item)
	if weapon == null:
		return
	var wait := int(ceil(weapon.cooldown * NetworkTime.tickrate))
	if tick - _last_shot.get(shooter_id, -wait) < wait:
		return
	_last_shot[shooter_id] = tick
	_spawn_shot.rpc(weapon.id, origin, direction, shooter_id)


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
	if state.phase != MatchState.Phase.FIGHT:
		for shot in shot_holder.get_children():
			shot.queue_free()
	changed.emit()


@rpc("authority", "call_local", "reliable")
func _spawn_shot(weapon_id: StringName, origin: Vector3, direction: Vector3, shooter_id: int) -> void:
	var def: WeaponDef = Registry.weapons[weapon_id]
	var shot: Node3D = PROJECTILE_SCRIPT.new()
	shot_holder.add_child(shot)
	shot.launch(self, def, origin, direction, shooter_id)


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
		var node: Node3D = Registry.props[placed.id].scene.instantiate()
		node.name = key
		node.transform = Grid.prop_transform(placed.cell, placed.rot, Registry.props[placed.id].is_wall)
		prop_holder.add_child(node)


func _on_session_started() -> void:
	_server_register.rpc_id(1, Session.player_name)


func _on_session_ended(_reason: String) -> void:
	set_mode(&"default")
	_last_shot.clear()
	_sync_players()
	_sync_props()
	changed.emit()


func _on_peer_left(id: int) -> void:
	if multiplayer.is_server() and state.players.has(id):
		state.remove_player(id)
		_dirty = true
