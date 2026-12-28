extends Node
## Listens to the match and plays a sound for whatever changed since the last snapshot.

const COUNTDOWN := 5
const TIMED: Array[MatchState.Phase] = [MatchState.Phase.PICK, MatchState.Phase.PLACE, MatchState.Phase.FIGHT]

@export var game: Match

var _phase := MatchState.Phase.LOBBY
var _players: Dictionary = {} ## A copy of MatchState.players as it was.
var _clock := 0
var _could_pick := false
var _ambience: AudioStreamPlayer
var _high_ambience: AudioStreamPlayer
var _ambience_map: MapDef


func _ready() -> void:
	game.changed.connect(_compare)
	Session.ended.connect(_on_session_ended)


func _process(_delta: float) -> void:
	var state := game.state
	_set_ambience(Registry.maps[game.map_id] if Session.is_online() and not state.players.is_empty() else null)
	var camera := get_viewport().get_camera_3d()
	if _high_ambience and camera:
		var height := smoothstep(0.0, _ambience_map.high_at, camera.global_position.y)
		_ambience.volume_linear = sqrt(1.0 - height)
		_high_ambience.volume_linear = sqrt(height)
	var can_pick := state.can_pick()
	if can_pick and not _could_pick:
		Sfx.play_flat(&"tray_ready")
	_could_pick = can_pick
	var clock := ceili(state.time_left)
	if clock != _clock and clock > 0 and clock <= COUNTDOWN and state.phase in TIMED and (can_pick or state.phase != MatchState.Phase.PICK):
		Sfx.play_flat(&"countdown")
	_clock = clock


func _compare() -> void:
	var state := game.state
	if state.players.is_empty(): # Left the match.
		_players = {}
		_phase = state.phase
		return
	for id: int in state.players:
		if not _players.has(id):
			Sfx.play_flat(&"join")
		elif state.phase == MatchState.Phase.FIGHT and _phase == state.phase:
			_compare_player(id, _players[id], state.players[id])
	for id: int in _players:
		if not state.players.has(id):
			Sfx.play_flat(&"leave")
	if state.phase != _phase:
		_announce(state)
	_phase = state.phase
	_players = state.players.duplicate(true)


func _announce(state: MatchState) -> void:
	match state.phase:
		MatchState.Phase.PLACE:
			Sfx.play_flat(&"place_start")
			Sfx.play_flat(&"ghost")
		MatchState.Phase.FIGHT:
			Sfx.play_flat(&"fight_start")
		MatchState.Phase.SCORE:
			Sfx.play_flat(&"round_over")
		MatchState.Phase.MATCH_OVER:
			var best: int = state.players.values().map(func(player: Dictionary) -> int: return player.score).max()
			Sfx.play_flat(&"victory" if game.local_player_data().get("score", -1) == best else &"match_over")


func _compare_player(id: int, was: Dictionary, now: Dictionary) -> void:
	if now.finished and not was.finished:
		Sfx.play_flat(&"finish" if id == multiplayer.get_unique_id() else &"finish_other")
		return # A chest leaves their hands here, but isn't dropped.
	var player := game.get_player(id)
	if not now.alive or not was.alive or player == null:
		return
	var at := player.global_position + Vector3.UP
	if now.hat != was.hat and now.hat != &"":
		Sfx.play(&"wear", at)
	elif _count(now.slots) > _count(was.slots):
		Sfx.play(&"pick_up", at)
	elif _count(now.slots) < _count(was.slots):
		var held: ItemDef = Registry.items.get(was.slots[was.active])
		var threw_last: bool = held != null and held.is_dart and was.fired[was.active] == held.shots - 1
		if held == null or not held.tumbles() and not threw_last and held.drinks.is_empty(): # Those are heard when they are thrown and land.
			Sfx.play(&"drop", at)
	elif now.slots != was.slots and _just_shot(was, now):
		pass # Heard already.
	elif now.slots != was.slots: # Traded for one on the floor.
		Sfx.play(&"pick_up", at)
	elif now.active != was.active:
		Sfx.play(&"swap", at)


func _just_shot(was: Dictionary, now: Dictionary) -> bool:
	var held: ItemDef = Registry.items.get(was.slots[was.active])
	return held != null and held.spent != &"" and held.spent == now.slots[was.active]


func _count(slots: Array) -> int:
	return slots.size() - slots.count(&"")


func _set_ambience(map: MapDef) -> void:
	if map == _ambience_map:
		return
	_ambience_map = map
	for old: AudioStreamPlayer in [_ambience, _high_ambience]:
		if old:
			old.queue_free()
	_ambience = Sfx.loop(map.ambience, self) if map and map.ambience != &"" else null
	_high_ambience = Sfx.loop(map.high_ambience, self) if map and map.high_ambience != &"" else null


func _on_session_ended(reason: String) -> void:
	if reason != "":
		Sfx.play_flat(&"denied")
