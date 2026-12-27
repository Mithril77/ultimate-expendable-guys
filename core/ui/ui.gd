extends CanvasLayer
## Placeholder menu, lobby and HUD. Reads Match; never changes game state itself.

const NAME_FILE := "user://player.cfg" ## Next to the unlocks.

@export var game: Match
@export var slot_style: StyleBox
@export var active_slot_style: StyleBox

@onready var _stage: Control = $Stage
@onready var _menu: Control = $Menu
@onready var _name: LineEdit = $Menu/Box/Name
@onready var _address: LineEdit = $Menu/Box/JoinRow/Address
@onready var _status: Label = $Menu/Box/Status
@onready var _modes: Control = $Modes
@onready var _wardrobe: Control = $Wardrobe
@onready var _loot: Control = $LootScreen
@onready var _scroll: ScoreScroll = $ScoreScroll
@onready var _start: Button = $Start
@onready var _leave: Button = $Leave
@onready var _top: Label = $Top
@onready var _scores: Label = $Scores
@onready var _health: Label = $Health
@onready var _slots: Container = $Slots
@onready var _prop_slot: Control = $PropSlot
@onready var _prompt: Label = $Prompt
@onready var _crosshair: Label = $Crosshair
@onready var _esc_menu: EscMenu = $EscMenu


func _ready() -> void:
	if not Session.options.has("name"):
		var file := ConfigFile.new()
		file.load(NAME_FILE)
		var last: String = file.get_value("player", "name", "")
		if last.strip_edges() != "":
			Session.player_name = last.left(_name.max_length)
	_name.text = Session.player_name
	_name.text_changed.connect(_save_name)
	$Modes/Panel/Box/Steam.visible = Session.has_steam()
	$Menu/Box/Character.pressed.connect(func() -> void: _dressing = true)
	_wardrobe.closed.connect(func() -> void: _dressing = false)
	$Menu/Box/LootChests.pressed.connect(func() -> void: _looting = true)
	_loot.closed.connect(func() -> void: _looting = false)
	_menu.visibility_changed.connect(_count_chests)
	_count_chests()
	_leave.pressed.connect(Session.leave)
	_esc_menu.closed.connect(func() -> void:
		if _in_body():
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED)
	$Menu/Box/Host.pressed.connect(func() -> void: _choosing_mode = true)
	$Menu/Box/JoinRow/Join.pressed.connect(_join)
	$Modes/Panel/Box/Back.pressed.connect(func() -> void: _choosing_mode = false)
	_start.pressed.connect(game.request_start)
	$Modes/Panel/Box/Map/Previous.pressed.connect(_step_map.bind(-1))
	$Modes/Panel/Box/Map/Next.pressed.connect(_step_map.bind(1))
	_step_map(0)
	for id: StringName in Registry.modes:
		var button := Button.new()
		button.custom_minimum_size.y = 48
		button.text = Registry.modes[id].display_name
		button.pressed.connect(_host.bind(id))
		$Modes/Panel/Box/List.add_child(button)
	game.changed.connect(_refresh_slots)
	game.hit_landed.connect($Crosshair/HitMarker.flash)
	$PropTray.setup(game)
	$PropHealth.game = game
	Session.ended.connect(func(reason: String) -> void:
		_status.text = reason
		_step_map(0)) # The last host may have had another map.
	if Session.options.has("host"):
		_host(Match.DEFAULT_MODE)
	elif Session.options.has("join"):
		_address.text = Session.options.join
		_join()


func _save_name(text: String) -> void:
	Session.player_name = text # For joining by a Steam invite, which skips the menu.
	var file := ConfigFile.new()
	file.set_value("player", "name", text)
	file.save(NAME_FILE)


func _count_chests() -> void:
	var chests := Collection.all_chests()
	$Menu/Box/LootChests.text = "Loot Chests (%d)" % chests if chests > 0 else "Loot Chests"


func _step_map(by: int) -> void:
	var ids := Registry.maps.keys()
	game.set_map(ids[posmod(ids.find(game.map_id) + by, ids.size())])
	$Modes/Panel/Box/Map/Name.text = Registry.maps[game.map_id].display_name


func _host(mode: StringName) -> void:
	_choosing_mode = false
	Session.player_name = _name.text
	game.set_mode(mode)
	if $Modes/Panel/Box/Steam.visible and $Modes/Panel/Box/Steam.button_pressed:
		_status.text = "Opening a Steam lobby..."
		Session.host_on_steam(game.state.rules.max_players)
		return
	var error := Session.host(game.state.rules.max_players)
	_status.text = "" if error == OK else "Could not host: %s" % error_string(error)


func _join() -> void:
	Session.player_name = _name.text
	var error := Session.join(_address.text)
	_status.text = "Connecting..." if error == OK else "Codes need Steam to be running" if error == ERR_UNAVAILABLE else error_string(error)


## Before anything else gets it, so that Escape works while typing too.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _esc_menu.visible:
			_esc_menu.back()
		else:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			_esc_menu.open()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and _in_body() \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_viewport().set_input_as_handled()


## True while the local player steers a character or watches one, so the mouse aims.
func _in_body() -> bool:
	var player := game.get_player(multiplayer.get_unique_id())
	return player != null and player.form != Player.Form.NONE and game.state.phase != MatchState.Phase.MATCH_OVER


func _prompt_for(player: Player) -> String:
	if player.is_spectating():
		var watched: Player = player.camera_rig.watched
		var watching := "" if watched == player else "Watching %s" % watched.name_label.text
		var click := "" if watched == player and player.others_alive().is_empty() else "Left click  Switch view"
		return "      ".join(PackedStringArray([watching, click])).strip_edges()
	if player.is_knocked_out():
		return ""
	var lines := PackedStringArray()
	var held := game.state.held_item(player.player_id)
	if held and held.is_loot:
		lines.append("Carry it to the finish!")
	if held and held.animal_health > 0 and game.state.players[player.player_id].pig.health > 0:
		lines.append("Carry %s to the finish for bonus points!" % ("her" if held.is_person else "it"))
	if held and (held.in_arms or held.is_body or held.is_grenade):
		lines.append("Left click  Throw")
	if held and not held.drinks.is_empty():
		lines.append("Left click  Drink")
	var item := game.item_in_reach(player)
	var body := game.body_in_reach(player)
	if body != 0:
		lines.append("E  Carry %s" % game.state.players[body].name)
	elif not item.is_empty():
		lines.append("E  Pick up %s" % Registry.items[item.id].display_name)
	return "      ".join(lines)


func _refresh_slots() -> void:
	var me := game.local_player_data()
	if me.is_empty():
		return
	# Ghosts have a single slot, holding the prop they are about to place.
	var prop: StringName = &"" if me.placed else me.prop
	$PropSlot/Icon.show_prop(prop)
	$PropSlot/Name.text = Registry.props[prop].display_name if prop != &"" else ""
	for i in 2:
		var slot := _slots.get_child(i)
		var item: ItemDef = Registry.items.get(me.slots[i])
		slot.get_node(^"Icon").texture = item.icon if item else null
		slot.get_node(^"Name").text = "" if item == null else item.display_name if item.spent == &"" else "%s x%d" % [item.display_name, item.shots - me.fired[i]]
		slot.add_theme_stylebox_override(&"panel", active_slot_style if i == me.active else slot_style)


var _choosing_mode := false
var _dressing := false
var _looting := false
var _was_in_body := false


func _process(_delta: float) -> void:
	var state := game.state
	var me := game.local_player_data()
	var online := not me.is_empty()
	var fighting: bool = me.get("alive", false) and not me.finished
	var in_body := _in_body()
	if in_body != _was_in_body:
		_was_in_body = in_body
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if in_body and not _esc_menu.visible else Input.MOUSE_MODE_VISIBLE
	var scoring := state.phase in [MatchState.Phase.SCORE, MatchState.Phase.MATCH_OVER]
	_stage.visible = not online
	_menu.visible = not online and not _choosing_mode and not _dressing and not _looting
	_wardrobe.visible = not online and _dressing
	_loot.visible = not online and _looting
	_modes.visible = not online and _choosing_mode
	_scroll.follow(state, online)
	_leave.visible = online and state.phase in [MatchState.Phase.LOBBY, MatchState.Phase.MATCH_OVER]
	_start.visible = _leave.visible and multiplayer.is_server()
	_start.disabled = not state.can_start()
	_top.visible = online and not scoring
	_scores.visible = online and not scoring
	_health.visible = fighting
	$Statuses.visible = fighting
	_slots.visible = fighting
	_prop_slot.visible = online and in_body and state.phase == MatchState.Phase.PLACE
	var watching := in_body and game.get_player(multiplayer.get_unique_id()).is_spectating()
	_prompt.visible = online and not scoring and (watching or state.can_act(multiplayer.get_unique_id()))
	_crosshair.visible = in_body and not watching
	if not online:
		return
	if _prompt.visible:
		var held_for: float = $"../ItemController".give_up_time
		if held_for > 0.0:
			_prompt.text = "Giving up... %d" % ceili($"../ItemController".GIVE_UP_SECONDS - held_for)
		else:
			_prompt.text = _prompt_for(game.get_player(multiplayer.get_unique_id()))
	_health.text = "Health %d" % me.health
	$Statuses.follow(me.statuses)
	_top.text = _headline(state, me)
	if state.phase == MatchState.Phase.LOBBY and Session.lobby_code != "":
		_top.text += "\nCode: " + Session.lobby_code
	var lines := PackedStringArray()
	for player: Dictionary in state.players.values():
		lines.append("%s  %d%s" % [player.name, player.score, "" if state.phase != MatchState.Phase.FIGHT else "  (finished)" if player.finished else "" if player.alive else "  (out)"])
	_scores.text = "\n".join(lines)


func _headline(state: MatchState, me: Dictionary) -> String:
	var clock := ceili(maxf(state.time_left, 0.0))
	var round_name := "Round %d" % state.round_number
	if state.rules.placement_rounds > 1:
		round_name += ", prop %d of %d" % [state.placement_round, state.rules.placement_rounds]
	match state.phase:
		MatchState.Phase.LOBBY:
			return "Lobby: %d of at least %d players" % [state.players.size(), state.rules.min_players]
		MatchState.Phase.PICK:
			if not state.can_pick():
				return round_name
			return "%s: %s  %d" % [round_name, "grab a prop!" if me.prop == &"" else "waiting for others", clock]
		MatchState.Phase.PLACE:
			if me.placed:
				return "%s: waiting for others  %d" % [round_name, clock]
			var def: PropDef = Registry.props[me.prop]
			var left := " (%d left)" % (def.placements - me.laid) if def.placements > 1 else ""
			return "%s: place your %s%s  %d\nClick to place, R to rotate, Space / Ctrl to fly up / down, Shift to go faster" % [round_name, def.display_name, left, clock]
		MatchState.Phase.FIGHT:
			if me.looted != &"":
				return "You made it, and the %s is yours!  %d" % [Registry.items[me.looted].display_name, clock]
			if me.brought != &"":
				return ("You saved the Princess!  %d" if me.brought == &"princess" else "You made it, pig and all!  %d") % clock
			if me.finished:
				return ("You made it!  %d" if me.alive else "You made it, post-mortem!  %d") % clock
			return ("Reach the finish!  %d" if state.objective is ReachFinishObjective else "Fight!  %d") % clock
	return ""
