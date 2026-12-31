extends Node
## Autoload "Session". Owns the network connection and nothing else.
## Games run over Steam lobbies, joined by code, or directly by IP address.
## No other file should know which transport is in use.
## Steam is only reached by name, so the game still runs without the GodotSteam
## add-on or with Steam closed; then only addresses work.

signal started
signal ended(reason: String)
## The game that was played alone goes on, and now others can join it.
signal opened
## The game alone is over, and the one to join has yet to answer.
signal connecting
## Hosting or joining didn't work out. Whatever was going on still is.
signal failed(reason: String)

const PORT := 24565
## Valve's public test ID. Replace it with the game's own once it has one.
const STEAM_APP_ID := 480
## Everyone testing with ID 480 shares one lobby list, so ours are marked.
const STEAM_GAME := "ultimate-expendable-guys"
const CODE_LENGTH := 5
## Leaves out letters and digits that look alike.
const CODE_LETTERS := "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
# Values from the Steamworks SDK.
const _OK := 1
const _LOBBY_PUBLIC := 2
const _COMPARE_EQUAL := 0
const _DISTANCE_WORLDWIDE := 3

var player_name := "Player"
## Command-line options, for tests and agents. See docs/ARCHITECTURE.md
var options: Dictionary[String, String] = {}
## What friends type to join. Empty unless this game runs over Steam.
var lobby_code := ""
## Why Steam can't be used, in Steam's own words.
var steam_problem := ""
## True in the game everyone starts in, that nobody can join.
var alone := false

## The add-on's Steam singleton, or null when Steam can't be used.
var _steam: Object
var _lobby := 0


func _init() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1] if parts.size() > 1 else ""
	player_name = options.get("name", "Player %d" % randi_range(100, 999))


func _ready() -> void:
	multiplayer.connected_to_server.connect(func() -> void: started.emit())
	multiplayer.connection_failed.connect(leave.bind("Could not connect"))
	multiplayer.server_disconnected.connect(leave.bind("Host closed the game"))
	_start_steam()


func _process(_delta: float) -> void:
	if _steam:
		_steam.call(&"run_callbacks")


func has_steam() -> bool:
	return _steam != null


## Looks for Steam again, in case it was started after the game.
func find_steam() -> bool:
	if _steam == null:
		_start_steam()
	return has_steam()


func is_online() -> bool:
	var peer := multiplayer.multiplayer_peer
	return peer != null and not peer is OfflineMultiplayerPeer \
		and peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED


## Starts a game for one, unless there is a game already. It is a real server, only
## closed to everyone else, so that nothing in the game has to know the difference.
func play_alone() -> void:
	for i in 2: # netfox has to see the last game end first.
		await get_tree().process_frame
	if not multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		return
	var peer := ENetMultiplayerPeer.new()
	peer.set_bind_ip("127.0.0.1")
	var error := peer.create_server(0, 1) # On any free port.
	if error != OK:
		failed.emit("Could not start: %s" % error_string(error))
		return
	peer.refuse_new_connections = true
	multiplayer.multiplayer_peer = peer
	alone = true
	started.emit()


## Opens the game played alone to others, or starts one.
func host(max_players: int, port := PORT) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var error := peer.create_server(port, max_players - 1)
	if error == OK:
		_serve(peer)
	return error


## Opens a Steam lobby. "opened" follows once Steam has made it, or "failed" if it can't.
func host_on_steam(max_players: int) -> void:
	_steam.call(&"createLobby", _LOBBY_PUBLIC, max_players)


## Accepts a lobby code, "address" or "address:port".
func join(address: String) -> Error:
	var code := address.strip_edges().to_upper()
	if is_code(code):
		if not find_steam():
			return ERR_UNAVAILABLE
		_steam.call(&"addRequestLobbyListStringFilter", "game", STEAM_GAME, _COMPARE_EQUAL)
		_steam.call(&"addRequestLobbyListStringFilter", "code", code, _COMPARE_EQUAL)
		_steam.call(&"addRequestLobbyListDistanceFilter", _DISTANCE_WORLDWIDE)
		_steam.call(&"requestLobbyList")
		return OK
	var parts := address.strip_edges().split(":")
	var port := int(parts[1]) if parts.size() == 2 else PORT
	var peer := ENetMultiplayerPeer.new()
	var error := peer.create_client(parts[0], port)
	if error == OK:
		_end("")
		connecting.emit()
		multiplayer.multiplayer_peer = peer
	return error


## Back to a game alone.
func leave(reason := "") -> void:
	_end(reason)
	play_alone()


func _end(reason: String) -> void:
	if multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		return
	alone = false
	multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	_leave_lobby()
	# netfox only notices when the host goes away, not when we leave.
	NetworkTime.stop()
	ended.emit(reason)


## The one hosting keeps their id, so a game played alone just goes on with the new connection.
func _serve(peer: MultiplayerPeer) -> void:
	var before := multiplayer.multiplayer_peer
	multiplayer.multiplayer_peer = peer
	if alone:
		alone = false
		before.close()
		opened.emit()
	else:
		started.emit()


static func is_code(text: String) -> bool:
	if text.length() != CODE_LENGTH:
		return false
	for letter in text:
		if letter not in CODE_LETTERS:
			return false
	return true


static func make_code() -> String:
	var code := ""
	for i in CODE_LENGTH:
		code += CODE_LETTERS[randi() % CODE_LETTERS.length()]
	return code


func _start_steam() -> void:
	if DisplayServer.get_name() == "headless" or not Engine.has_singleton(&"Steam") \
			or not ClassDB.can_instantiate(&"SteamMultiplayerPeer"):
		steam_problem = "The Steam files next to the game are missing"
		return
	var steam := Engine.get_singleton(&"Steam")
	var result: Dictionary = steam.call(&"steamInitEx", STEAM_APP_ID, false)
	if result.status != 0:
		steam_problem = result.verbal
		print("Steam is off: ", result.verbal)
		return
	_steam = steam
	_steam.connect(&"lobby_created", _on_lobby_created)
	_steam.connect(&"lobby_match_list", _on_lobbies_found)
	_steam.connect(&"lobby_joined", _on_lobby_joined)
	_steam.connect(&"join_requested", _on_join_requested)


func _on_lobby_created(result: int, lobby: int) -> void:
	if result != _OK:
		_fail("Steam could not make a lobby")
		return
	_lobby = lobby
	lobby_code = make_code()
	_steam.call(&"setLobbyData", lobby, "game", STEAM_GAME)
	_steam.call(&"setLobbyData", lobby, "code", lobby_code)
	var peer := _make_steam_peer(&"host_with_lobby")
	if peer:
		_serve(peer)


func _on_lobbies_found(lobbies: Array) -> void:
	if lobbies.is_empty():
		_fail("No game has that code")
	elif _lobby == 0:
		_steam.call(&"joinLobby", lobbies[0])


## Steam also sends this to whoever made the lobby.
func _on_lobby_joined(lobby: int, _permissions: int, _locked: bool, response: int) -> void:
	if response != _OK:
		_fail("Could not join. The game may be full")
	elif _steam.call(&"getLobbyOwner", lobby) != _steam.call(&"getSteamID"):
		_end("")
		connecting.emit()
		_lobby = lobby
		lobby_code = _steam.call(&"getLobbyData", lobby, "code")
		var peer := _make_steam_peer(&"connect_to_lobby")
		if peer:
			multiplayer.multiplayer_peer = peer


## "Join game" on a friend, or an accepted invite, while the game is running.
func _on_join_requested(lobby: int, _friend: int) -> void:
	if not alone:
		leave()
	_steam.call(&"joinLobby", lobby)


func _make_steam_peer(method: StringName) -> MultiplayerPeer:
	var peer: MultiplayerPeer = ClassDB.instantiate(&"SteamMultiplayerPeer")
	var error: Error = peer.call(method, _lobby)
	if error != OK:
		_fail("Could not connect over Steam: %s" % error_string(error))
		return null
	return peer


func _leave_lobby() -> void:
	if _lobby != 0:
		_steam.call(&"leaveLobby", _lobby)
	_lobby = 0
	lobby_code = ""


## For when it goes wrong before there is a connection to leave.
func _fail(reason: String) -> void:
	_leave_lobby()
	failed.emit(reason)
	play_alone()
