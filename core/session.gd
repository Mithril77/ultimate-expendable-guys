extends Node
## Autoload "Session". Owns the network connection and nothing else.
## Steam goes in here: swap the peer made in host()/join() for a
## SteamMultiplayerPeer. No other file should know which transport is in use.

signal started
signal ended(reason: String)

const PORT := 24565

var player_name := "Player"
## Command-line options, for tests and agents. See docs/ARCHITECTURE.md
var options: Dictionary[String, String] = {}


func _init() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts := arg.trim_prefix("--").split("=", true, 1)
		options[parts[0]] = parts[1] if parts.size() > 1 else ""
	player_name = options.get("name", "Player %d" % randi_range(100, 999))


func _ready() -> void:
	multiplayer.connected_to_server.connect(func() -> void: started.emit())
	multiplayer.connection_failed.connect(leave.bind("Could not connect"))
	multiplayer.server_disconnected.connect(leave.bind("Host closed the game"))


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


## Accepts "address" or "address:port".
func join(address: String) -> Error:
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
	# netfox only notices when the host goes away, not when we leave.
	NetworkTime.stop()
	ended.emit(reason)
