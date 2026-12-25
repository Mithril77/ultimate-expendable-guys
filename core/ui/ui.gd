extends CanvasLayer
## Placeholder menu, lobby and HUD. Reads Match; never changes game state itself.

@export var game: Match

@onready var _menu: Control = $Menu
@onready var _name: LineEdit = $Menu/Box/Name
@onready var _address: LineEdit = $Menu/Box/Address
@onready var _status: Label = $Menu/Box/Status
@onready var _start: Button = $Start
@onready var _top: Label = $Top
@onready var _scores: Label = $Scores
@onready var _health: Label = $Health
@onready var _crosshair: Label = $Crosshair


func _ready() -> void:
	_name.text = Session.player_name
	$Menu/Box/Host.pressed.connect(_host)
	$Menu/Box/Join.pressed.connect(_join)
	_start.pressed.connect(game.request_start)
	Session.ended.connect(func(reason: String) -> void: _status.text = reason)
	if Session.options.has("host"):
		_host()
	elif Session.options.has("join"):
		_address.text = Session.options.join
		_join()


func _host() -> void:
	Session.player_name = _name.text
	var error := Session.host(game.rules.max_players)
	_status.text = "" if error == OK else "Could not host: %s" % error_string(error)


func _join() -> void:
	Session.player_name = _name.text
	var error := Session.join(_address.text)
	_status.text = "Connecting..." if error == OK else error_string(error)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed and _is_fighting():
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _is_fighting() -> bool:
	return game.local_player_data().get("alive", false)


var _was_fighting := false


func _process(_delta: float) -> void:
	var state := game.state
	var me := game.local_player_data()
	var online := not me.is_empty()
	var fighting := _is_fighting()
	if fighting != _was_fighting:
		_was_fighting = fighting
		if not Session.options.has("bot"):
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if fighting else Input.MOUSE_MODE_VISIBLE
	_menu.visible = not online
	_start.visible = online and multiplayer.is_server() and state.phase in [MatchState.Phase.LOBBY, MatchState.Phase.MATCH_OVER]
	_start.disabled = not state.can_start()
	_top.visible = online
	_scores.visible = online
	_health.visible = fighting
	_crosshair.visible = fighting
	if not online:
		return
	_health.text = "Health %d" % me.health
	_top.text = _headline(state, me)
	var lines := PackedStringArray()
	for player: Dictionary in state.players.values():
		lines.append("%s  %d%s" % [player.name, player.score, "" if player.alive or state.phase != MatchState.Phase.FIGHT else "  (out)"])
	_scores.text = "\n".join(lines)


func _headline(state: MatchState, me: Dictionary) -> String:
	var clock := ceili(maxf(state.time_left, 0.0))
	match state.phase:
		MatchState.Phase.LOBBY:
			return "Lobby: %d of at least %d players" % [state.players.size(), state.rules.min_players]
		MatchState.Phase.PLACE:
			if me.placed:
				return "Round %d: waiting for others  %d" % [state.round_number, clock]
			return "Round %d: place your %s  %d\nClick to place, R to rotate, WASD to pan" % [state.round_number, Registry.props[me.prop].display_name, clock]
		MatchState.Phase.FIGHT:
			return "Fight!  %d" % clock
		MatchState.Phase.SCORE:
			return "Round %d over" % state.round_number
	return "Match over"
