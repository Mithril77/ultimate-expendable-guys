class_name Music
extends Node
## What the lobby's tape player plays. Everyone hears the same, equally loud everywhere, during matches too.
## The server picks the tracks and keeps the time; everyone plays their own copy.

const FOLDER := "res://content/music/"
## Each is at FOLDER/<id>.ogg, all equally loud. An artist gets a playlist by having a track here.
const TRACKS: Array[Dictionary] = [
	{id = "eye_of_the_ladle", title = "Eye of the Ladle", artist = "Void Casserole"},
	{id = "the_rats_have_reached_a_verdict", title = "The Rats Have Reached a Verdict", artist = "Rat Tribunal"},
	{id = "honk_if_you_miss_me", title = "Honk If You Miss Me", artist = "Goosefist"},
	{id = "joust_in_the_bog", title = "Joust in the Bog", artist = "Sir Mildew"},
	{id = "itemized_deductions", title = "Itemized Deductions", artist = "Wizard Tax"},
	{id = "second_helping_of_nothing", title = "Second Helping of Nothing", artist = "Void Casserole"},
	{id = "motion_to_dismiss_the_sun", title = "Motion to Dismiss the Sun", artist = "Rat Tribunal"},
	{id = "south_for_the_winter", title = "South for the Winter", artist = "Goosefist"},
	{id = "moat_party", title = "Moat Party", artist = "Sir Mildew"},
	{id = "offshore_cauldron", title = "Offshore Cauldron", artist = "Wizard Tax"},
	{id = "the_soup_stares_back", title = "The Soup Stares Back", artist = "Void Casserole"},
	{id = "hung_jury", title = "Hung Jury", artist = "Rat Tribunal"},
	{id = "i_wrote_this_in_a_pond", title = "I Wrote This in a Pond", artist = "Goosefist"},
	{id = "squire_in_wet_socks", title = "Squire in Wet Socks", artist = "Sir Mildew"},
	{id = "five_percent_forever", title = "Five Percent Forever", artist = "Wizard Tax"},
]
const STOPPED := -1
const REACH_SLACK := 1.0 ## Metres someone may have been pushed away from the tape player with its menu open.

var playlist := STOPPED ## An index in playlists().
var last_playlist := 0 ## What the play button starts.
var paused := false

var _track := STOPPED
var _started := 0 ## In milliseconds, when the track change was heard.
var _paused_at := 0.0 ## Seconds since the track change was heard.
var _begun := false ## Whether the track itself has started since.
var _queue: Array[int] = [] ## Server only: what is left of the playlist before it is shuffled again.
var _streams: Array[AudioStream] = []
var _change: AudioStream = load(FOLDER + "track_change.ogg") ## Heard before every track.
var _player := AudioStreamPlayer.new()
var _changer := AudioStreamPlayer.new()

@onready var _game: Match = get_parent()


func _ready() -> void:
	for track in TRACKS:
		_streams.append(load(FOLDER + track.id + ".ogg"))
	_changer.stream = _change
	for player: AudioStreamPlayer in [_player, _changer]:
		player.bus = &"Music"
		add_child(player)
	multiplayer.peer_connected.connect(_catch_up)
	Session.ended.connect(func(_reason: String) -> void: _hear(STOPPED, STOPPED, 0.0, false))


static func playlists() -> PackedStringArray:
	var names := PackedStringArray(["Shuffle All"])
	for track in TRACKS:
		if track.artist not in names:
			names.append(track.artist)
	return names


## The tracks of a playlist in a random order, which doesn't start with the one just heard if there is another.
static func shuffled(list: int, just_heard := STOPPED) -> Array[int]:
	var order: Array[int] = []
	for i in TRACKS.size():
		if list == 0 or TRACKS[i].artist == playlists()[list]:
			order.append(i)
	order.shuffle()
	if order.size() > 1 and order[0] == just_heard:
		order.append(order.pop_front())
	return order


## In capitals, for the tape player's display.
func now_playing() -> String:
	return "STOPPED" if _track == STOPPED else ("%s - %s" % [TRACKS[_track].title, TRACKS[_track].artist]).to_upper()


## How much of the track has been heard, from 0 to 1.
func progress() -> float:
	return 0.0 if _track == STOPPED else clampf(_heard() / _streams[_track].get_length(), 0.0, 1.0)


## Anyone at the tape player may start a playlist, or stop the music.
func choose(list: int) -> void:
	_server_choose.rpc_id(1, list)


## And hold it where it is, or go on from there.
func pause(on: bool) -> void:
	_server_pause.rpc_id(1, on)


func _process(_delta: float) -> void:
	if _track == STOPPED or paused:
		return
	if not _begun and _heard() >= 0.0:
		_begun = true
		_player.stream = _streams[_track]
		_player.play(_heard() if _heard() > 0.2 else 0.0)
	if _heard() >= _streams[_track].get_length() and Session.is_online() and multiplayer.is_server():
		_next()


## Seconds into the track. Below zero while the tape is still being changed.
func _heard() -> float:
	return _elapsed() - _change.get_length()


func _elapsed() -> float:
	return _paused_at if paused else (Time.get_ticks_msec() - _started) / 1000.0


func _next() -> void:
	if _queue.is_empty():
		_queue = shuffled(playlist, _track)
	_hear.rpc(playlist, _queue.pop_front(), 0.0, false)


## For whoever joins while something is playing.
func _catch_up(id: int) -> void:
	if multiplayer.is_server() and _track != STOPPED:
		_hear.rpc_id(id, playlist, _track, _elapsed(), paused)


@rpc("any_peer", "call_local", "reliable")
func _server_choose(list: int) -> void:
	if not _may_use(multiplayer.get_remote_sender_id()) or list < STOPPED or list >= playlists().size():
		return
	_queue.clear()
	if list == STOPPED:
		_hear.rpc(STOPPED, STOPPED, 0.0, false)
	else:
		playlist = list
		_next()


@rpc("any_peer", "call_local", "reliable")
func _server_pause(on: bool) -> void:
	if _may_use(multiplayer.get_remote_sender_id()) and _track != STOPPED and on != paused:
		_hear.rpc(playlist, _track, _elapsed(), on)


## On the server, whether someone is at the tape player.
func _may_use(id: int) -> bool:
	var player := _game.get_player(id) if multiplayer.is_server() else null
	return player != null and &"TapePlayer" in _game.spots_for(player) \
		and _game.map.get_node(^"TapePlayer").global_position.distance_to(player.global_position + Vector3.UP) <= Match.LOBBY_REACH + REACH_SLACK


@rpc("authority", "call_local", "reliable")
func _hear(list: int, track: int, elapsed: float, on_hold: bool) -> void:
	playlist = list
	if list != STOPPED:
		last_playlist = list
	_track = track
	_started = Time.get_ticks_msec() - roundi(elapsed * 1000.0)
	paused = on_hold
	_paused_at = elapsed
	_begun = false
	_player.stop()
	_changer.stop()
	if track != STOPPED and not paused and elapsed < _change.get_length():
		_changer.play(elapsed)
