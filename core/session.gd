extends Node
## Autoload "Session". Owns the network connection and nothing else.
## Games run over Steam lobbies, joined by code, or directly by IP address.
## No other file should know which transport is in use.
## Steam is only reached by name, so the game still runs without the GodotSteam
## add-on or with Steam closed; then only addresses work.

signal started
signal ended(reason: String)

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


func host(max_players: int, port := PORT) -> Error:
	var peer := ENetMultiplayerPeer.new()
	var error := peer.create_server(port, max_players - 1)
	if error == OK:
		multiplayer.multiplayer_peer = peer
		started.emit()
	return error


## Opens a Steam lobby. "started" follows once Steam has made it, or "ended" if it can't.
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
		multiplayer.multiplayer_peer = peer
	return error


func leave(reason := "") -> void:
	if multiplayer.multiplayer_peer is OfflineMultiplayerPeer:
		return
	multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	_leave_lobby()
	# netfox only notices when the host goes away, not when we leave.
	NetworkTime.stop()
	ended.emit(reason)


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
	if _use_steam_peer(&"host_with_lobby"):
		started.emit()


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
		_lobby = lobby
		lobby_code = _steam.call(&"getLobbyData", lobby, "code")
		_use_steam_peer(&"connect_to_lobby")


## "Join game" on a friend, or an accepted invite, while the game is running.
func _on_join_requested(lobby: int, _friend: int) -> void:
	leave()
	_steam.call(&"joinLobby", lobby)


func _use_steam_peer(method: StringName) -> bool:
	var peer: MultiplayerPeer = ClassDB.instantiate(&"SteamMultiplayerPeer")
	var error: Error = peer.call(method, _lobby)
	if error != OK:
		_fail("Could not connect over Steam: %s" % error_string(error))
		return false
	multiplayer.multiplayer_peer = peer
	return true


func _leave_lobby() -> void:
	if _lobby != 0:
		_steam.call(&"leaveLobby", _lobby)
	_lobby = 0
	lobby_code = ""


## For when it goes wrong before there is a connection to leave.
func _fail(reason: String) -> void:
	_leave_lobby()
	ended.emit(reason)
