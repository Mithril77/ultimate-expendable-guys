extends CanvasLayer
## Placeholder lobby, laptop and HUD. The lobby is the main menu. Reads Match; never changes game state itself.

const NAME_FILE := "user://player.cfg" ## Next to the unlocks.

@export var game: Match
@export var slot_style: StyleBox
@export var active_slot_style: StyleBox

const CLEAR_SECONDS := 0.6 ## For the dark after a round to go away.

var _dark := ColorRect.new()
var _feed := KillFeed.new()
var _tricks := TrickCounter.new()
var _arcade := Arcade.new()
var _tape_menu := TapeMenu.new()

@onready var _stage: Control = $Stage
@onready var _logo: Control = $Logo
@onready var _status: Label = $Status
@onready var _website: Website = $Website
@onready var _wardrobe: Control = $Wardrobe
@onready var _loot: Control = $LootScreen
@onready var _scroll: ScoreScroll = $ScoreScroll
@onready var _leave: Button = $Leave
@onready var _top: Label = $Top
@onready var _code: Label = $Code
@onready var _scores: Label = $Scores
@onready var _health: TextureRect = $Health
@onready var _ammo: Label = $Ammo
@onready var _slots: Container = $Slots
@onready var _prop_slot: Control = $PropSlot
@onready var _prompt: Label = $Prompt
@onready var _crosshair: Label = $Crosshair
@onready var _reload_ring := $ReloadRing
@onready var _esc_menu: EscMenu = $EscMenu


func _ready() -> void:
	_dark.color = Color(0, 0, 0, 0)
	_dark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_dark)
	_dark.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	move_child(_dark, _scroll.get_index()) # Over everything but the scores and the menus.
	if not Session.options.has("name"):
		var file := ConfigFile.new()
		file.load(NAME_FILE)
		var last: String = file.get_value("player", "name", "")
		if last.strip_edges() != "":
			Session.player_name = last.left(Website.NAME_LENGTH)
	_wardrobe.closed.connect(_leave_wardrobe)
	_loot.closed.connect(func() -> void: _looting = false)
	_leave.pressed.connect(Session.leave)
	_esc_menu.closed.connect(func() -> void:
		if _in_body():
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED)
	_esc_menu.sit_out_toggled.connect(game.request_sit_out)
	_website.game = game
	_website.name_typed.connect(_save_name)
	_website.host_pressed.connect(_host)
	_website.join_pressed.connect(_join)
	_website.closed.connect(func() -> void: _using_laptop = false)
	_website.ad_clicked.connect(_click_ad)
	_website.start_pressed.connect(func() -> void:
		game.request_start()
		_using_laptop = false)
	game.changed.connect(_refresh_slots)
	add_child(_feed)
	move_child(_feed, _dark.get_index()) # Goes dark with the rest.
	game.killed.connect(_feed.add)
	add_child(_tricks)
	move_child(_tricks, _dark.get_index())
	add_child(_arcade)
	move_child(_arcade, _website.get_index())
	_arcade.achieved.connect(game.earn)
	_arcade.closed.connect(func() -> void: _at_arcade = false)
	_tape_menu.music = game.music
	add_child(_tape_menu)
	move_child(_tape_menu, _website.get_index())
	_tape_menu.closed.connect(func() -> void: _at_tapes = false)
	var popups := AchievementPopups.new() # Last, so that it shows over the menus too.
	add_child(popups)
	game.achieved.connect(popups.pop)
	game.hit_landed.connect($Crosshair/HitMarker.flash)
	$PropTray.setup(game)
	$PropPicker.setup(game)
	$PropHealth.game = game
	Session.started.connect(func() -> void:
		if not Session.alone: # Back alone, it still says why.
			_status.text = ""
		_close_screens())
	Session.opened.connect(func() -> void:
		_status.text = ""
		_using_laptop = false)
	Session.connecting.connect(func() -> void: _status.text = "Connecting...")
	Session.failed.connect(func(reason: String) -> void: _status.text = reason)
	Session.ended.connect(func(reason: String) -> void:
		_status.text = reason
		_close_screens())
	if Session.options.has("host"):
		_website.over_steam = Session.has_steam()
		_host()
	elif Session.options.has("join"):
		_website.address = Session.options.join
		_join()
	Session.play_alone()


func _click_ad(effect: StringName) -> void:
	match effect:
		&"blow_up":
			_using_laptop = false
			game.blow_up_host()


func _save_name(text: String) -> void:
	Session.player_name = text # For joining by a Steam invite, which skips the laptop.
	game.change_name()
	var file := ConfigFile.new()
	file.set_value("player", "name", text)
	file.save(NAME_FILE)


func _host() -> void:
	if _website.over_steam:
		if not Session.find_steam():
			_status.text = "No room code without Steam. Start Steam and press Host again.\n(%s)" % Session.steam_problem
			return
		_status.text = "Opening a Steam lobby..."
		Session.host_on_steam(game.state.rules.max_players)
		return
	var error := Session.host(game.state.rules.max_players)
	_status.text = "" if error == OK else "Could not host: %s" % error_string(error)


func _join() -> void:
	var error := Session.join(_website.address)
	_status.text = "Connecting..." if error == OK else "Codes need Steam to be running" if error == ERR_UNAVAILABLE else error_string(error)


## Before anything else gets it, so that Escape works while typing too.
func _input(event: InputEvent) -> void:
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		if _esc_menu.visible:
			_esc_menu.back()
		elif _using_laptop:
			_using_laptop = false
		elif _at_arcade:
			_at_arcade = _arcade.back()
		elif _at_tapes:
			_at_tapes = false
		elif Session.is_online() and _dressing:
			_leave_wardrobe()
		elif Session.is_online() and _looting:
			_looting = false
		else:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			_esc_menu.open()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and _in_body() \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed(&"pick_up") and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		match _spot():
			&"Laptop":
				_using_laptop = true
				_website.open()
				_status.text = ""
			&"Arcade":
				_at_arcade = true
				_arcade.open()
			&"TapePlayer":
				_at_tapes = true
			&"Wardrobe":
				_dressing = true
			&"Chests":
				_looting = true
			&"ParkourButton":
				game.press_parkour_button()


func _leave_wardrobe() -> void:
	_dressing = false
	if Session.is_online():
		game.change_outfit()


func _close_screens() -> void:
	_dressing = false
	_looting = false


## What E would do in the lobby, or while waiting to run. The laptop, the arcade machine, the tape player, the wardrobe or the chests, if the local player is near it and has a use for it.
func _spot() -> StringName:
	var player := game.get_player(multiplayer.get_unique_id())
	var spot := game.spot_in_reach(player) if player else &""
	return spot if game.has_use_for(spot) else &""


## True while the local player steers a character or watches one, so the mouse aims.
func _in_body() -> bool:
	var player := game.get_player(multiplayer.get_unique_id())
	var has_view := game.is_sitting_out() or player != null and player.form != Player.Form.NONE
	return has_view and game.state.phase != MatchState.Phase.MATCH_OVER and not (_using_laptop or _at_arcade or _at_tapes or _dressing or _looting or $PropTray.is_open())


func _spectator_prompt() -> String:
	var watched := game.spectator_camera.watched
	if is_instance_valid(watched):
		return "Watching %s      Left click  Switch view" % watched.name_label.text
	return "WASD  Fly      Space / Ctrl  Up / down      Shift  Faster      Left click  Watch a player"


func _prompt_for(player: Player) -> String:
	if player.is_spectating():
		var watched: Player = player.camera_rig.watched
		var watching := "" if watched == player else "Watching %s" % watched.name_label.text
		var click := "" if watched == player and player.others_alive().is_empty() else "Left click  Switch view"
		return "      ".join(PackedStringArray([watching, click])).strip_edges()
	if game.state.phase == MatchState.Phase.LOBBY or game.state.is_waiting_runner(player.player_id):
		return {&"Laptop": "E  Use the laptop", &"Arcade": "E  Play the arcade machine", &"TapePlayer": "E  Use the tape player", &"Wardrobe": "E  Change your look",
			&"Chests": "E  Open loot chests (%d)" % Collection.all_chests(), &"ParkourButton": "E  Press the button"}.get(_spot(), "")
	if player.is_knocked_out():
		return ""
	var lines := PackedStringArray()
	var held := game.state.held_item(player.player_id)
	var has_finish := game.map.has_node(^"Finish")
	var riding := game.state.is_riding(player.player_id)
	if held and held.is_loot and has_finish:
		lines.append("Carry it to the finish!")
	if held and held.animal_health > 0 and has_finish and game.state.players[player.player_id].pig.health > 0 and not riding:
		lines.append("Carry %s to the finish for bonus points!" % ("her" if held.is_person else "it"))
	if riding:
		lines.append("S  Rein in")
		lines.append("Ctrl  Dismount")
	elif held and held.is_only_thrown():
		lines.append("Left click (hold)  Aim")
		lines.append("Right click  Throw")
	if game.state.is_skating(player.player_id):
		lines.append("Space  Jump off" if player.skate & Skating.GRIND else "A / D  Spin" if player.skate & Skating.GRAB else "Left click  Grab" if player.skate & Skating.AIR else "Left click  Pump")
		lines.append("Right click  Get off")
	elif held and held.is_skateboard:
		lines.append("Right click  Ride")
	if held and held.is_hat:
		lines.append("Left click  Put on")
		lines.append("Right click  Throw")
	if held and held.places != &"":
		lines.append("Left click  Place")
		lines.append("R  Rotate")
		if Registry.props[held.places].tilts():
			lines.append("T  Tilt")
		lines.append("F  Drop")
	if held and held.trigger != &"":
		lines.append("Right click  Throw")
	if held and held.is_c4():
		lines.append("Left click  Blow it up")
	if held and not held.drinks.is_empty():
		lines.append("Left click  Drink")
		lines.append("Right click  Throw")
	if held and held.zoom_fov > 0.0:
		lines.append("Right click (hold)  Aim")
	if held and held.heavy and held.heavy.charge_seconds > 0.0:
		lines.append("Right click (hold, then let go)  Shoot a puck")
	if held and held.light and held.light.charge_seconds > 0.0:
		lines.append("Left click (hold, then let go)  Shoot")
	if held and held.scope_fov > 0.0:
		lines.append("Right click (hold)  Scope")
	if game.state.can_reload(player.player_id):
		lines.append("R  Reload")
	var item := game.item_in_reach(player)
	var body := game.body_in_reach(player)
	if body == 0 and not game.loaded_in_reach(player).is_empty():
		lines.append("E  Fire the pig")
	elif body != 0:
		lines.append("E  Carry %s" % game.state.players[body].name)
	elif not item.is_empty():
		var item_def: ItemDef = Registry.items[item.id]
		var mount_awake := item_def.is_mount and item.has("pig") and PigModel.mood_of(item.pig) == PigModel.Mood.AWAKE
		lines.append("E  %s %s" % ["Ride" if mount_awake else "Pick up", item_def.display_name])
	return "      ".join(lines)


func _refresh_slots() -> void:
	var me := game.local_player_data()
	if me.is_empty():
		return
	# Ghosts have a single slot, holding the prop they are about to place.
	var prop: StringName = &"" if me.placed else me.prop
	$PropSlot/Icon.show_prop(prop)
	$PropSlot/Name.text = Registry.props[prop].display_name if prop != &"" else ""
	# While placing, a builder's slots hold their props instead.
	var hand: Array = me.get("hand", []) if game.state.phase == MatchState.Phase.PLACE else []
	var count: int = me.slots.size() if hand.is_empty() else hand.size()
	while _slots.get_child_count() < count:
		var another := _slots.get_child(1).duplicate()
		_slots.add_child(another)
		another.get_node(^"Key").text = str(_slots.get_child_count())
	for i in _slots.get_child_count():
		var slot := _slots.get_child(i)
		slot.visible = i < count
		if not slot.visible:
			continue
		if not hand.is_empty():
			var held_prop: StringName = hand[i].id
			slot.get_node(^"Icon").texture = null
			_show_prop_in(slot, held_prop)
			var def: PropDef = Registry.props.get(held_prop)
			var left: int = def.placements - (me.laid if i == me.held else hand[i].laid) if def else 0
			slot.get_node(^"Name").text = "" if def == null else def.display_name if def.placements <= 1 else "%s x%d" % [def.display_name, left]
			slot.add_theme_stylebox_override(&"panel", active_slot_style if i == me.held and not me.placed else slot_style)
			continue
		var item: ItemDef = Registry.items.get(me.slots[i])
		slot.get_node(^"Icon").texture = item.icon if item else null
		_show_prop_in(slot, item.places if item else &"")
		slot.get_node(^"Name").text = "" if item == null else item.display_name if _uses(item) <= 1 else "%s x%d" % [item.display_name, _uses(item) - me.fired[i]]
		slot.add_theme_stylebox_override(&"panel", active_slot_style if i == me.active else slot_style)


## How many darts or placements it comes with. Ammo weapons show their count in the bottom right instead.
func _uses(item: ItemDef) -> int:
	return Registry.props[item.places].placements if item.places != &"" else item.shots if item.is_dart else 1


func _show_prop_in(slot: Control, id: StringName) -> void:
	var picture: PropIcon = slot.get_node_or_null(^"Prop")
	if picture == null and id != &"":
		picture = PropIcon.new()
		picture.name = "Prop"
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_child(picture)
		slot.move_child(picture, 1) # Under the text.
	if picture:
		picture.visible = id != &""
		picture.show_prop(id)


var _using_laptop := false
var _at_arcade := false
var _at_tapes := false
var _dressing := false
var _looting := false
var _was_in_body := false


func _process(delta: float) -> void:
	var state := game.state
	var me := game.local_player_data()
	var spectating := game.is_sitting_out()
	var online := spectating or not me.is_empty()
	var mine: Dictionary = state.spectators.get(multiplayer.get_unique_id(), me)
	_esc_menu.show_sit_out(online and not Session.alone, mine.get("sit_out", false))
	var in_lobby := state.phase == MatchState.Phase.LOBBY
	_using_laptop = _using_laptop and online and in_lobby
	_at_arcade = _at_arcade and online and (in_lobby or state.is_waiting_runner(multiplayer.get_unique_id()) and not $PropTray.is_open())
	if online and not in_lobby: # The match has begun without them.
		_looting = false
		if _dressing:
			_leave_wardrobe()
	_at_tapes = _at_tapes and online and in_lobby
	var tray_open: bool = $PropTray.is_open()
	var fighting: bool = me.get("alive", false) and not me.finished and not in_lobby and not tray_open
	var in_body := _in_body()
	if in_body != _was_in_body:
		_was_in_body = in_body
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if in_body and not _esc_menu.visible else Input.MOUSE_MODE_VISIBLE
	var scoring := state.darkness() >= 1.0
	_darken(state.darkness() if online else 0.0, delta if online else INF)
	_stage.visible = not online or _dressing or _looting
	_logo.visible = Session.alone and in_lobby and not _stage.visible and not _using_laptop and not _at_arcade and not _at_tapes
	_status.visible = not online or in_lobby and not _stage.visible and not _using_laptop and not _at_arcade and not _at_tapes
	_esc_menu.can_leave = not (Session.alone and in_lobby)
	_wardrobe.visible = _dressing
	_loot.visible = _looting
	_website.visible = _using_laptop and not _esc_menu.visible
	_arcade.visible = _at_arcade
	_tape_menu.visible = _at_tapes
	_website.status = _status.text
	_scroll.follow(state, online)
	_leave.visible = online and state.phase == MatchState.Phase.MATCH_OVER
	_top.visible = online and not scoring and not _stage.visible and not _at_arcade and not _at_tapes
	_scores.visible = _top.visible and not (Session.alone and in_lobby)
	_code.visible = _top.visible and in_lobby and not Session.alone
	_code.text = "Room code: " + Session.lobby_code if Session.lobby_code != "" else "No room code: not on Steam"
	_top.position.y = 92.0 if _code.visible else 16.0
	var watching := in_body and not spectating and game.get_player(multiplayer.get_unique_id()).is_spectating()
	var watched: Dictionary = {}
	var watched_id := 0
	if watching:
		var local := game.get_player(multiplayer.get_unique_id())
		if is_instance_valid(local.camera_rig.watched) and local.camera_rig.watched != local:
			watched_id = local.camera_rig.watched.player_id
			watched = state.players.get(watched_id, {})
	if spectating and is_instance_valid(game.spectator_camera.watched):
		watched_id = game.spectator_camera.watched.player_id
		watched = state.players.get(watched_id, {})
	var shown: Dictionary = me if fighting else watched if watched.get("alive", false) and not watched.finished and not in_lobby else {}
	_health.visible = not shown.is_empty()
	$Statuses.visible = fighting
	var building: bool = state.phase == MatchState.Phase.PLACE and not me.get("hand", []).is_empty() and not me.get("placed", true)
	_slots.visible = fighting or building and not spectating
	var local_id := multiplayer.get_unique_id()
	var local_player := game.get_player(local_id) if online else null
	var held_ammo: ItemDef = state.held_item(local_id) if fighting else null
	if held_ammo != null and held_ammo.is_jetpack:
		_ammo.visible = true
		var fuel: int = ceili(local_player.jetpack_fuel) if local_player != null and local_player.jetpack_fuel >= 0.0 else state.jetpack_fuel_of(local_id)
		_ammo.text = "%d%%" % clampi(fuel, 0, 100)
	elif held_ammo != null and held_ammo.uses_ammo and held_ammo.shots > 0:
		_ammo.visible = true
		_ammo.text = "%d/%d" % [state.ammo_of(local_id), state.max_ammo_of(held_ammo)]
	else:
		_ammo.visible = false
	_reload_ring.left = game.reload_left() if held_ammo != null and held_ammo.uses_ammo else 0.0
	_reload_ring.charge = $"../ItemController".charge_share() if online else 0.0
	_prop_slot.visible = online and in_body and not building and state.phase == MatchState.Phase.PLACE and not spectating and (not state.rules.builder_vs_runners or state.is_builder(local_id))
	_prompt.visible = online and not scoring and (watching or spectating and in_body or (in_lobby or state.is_waiting_runner(local_id)) and in_body or state.can_act(local_id))
	var scoped: bool = in_body and not watching and local_player != null and local_player.camera_rig.is_scoped()
	$ScopeOverlay.visible = scoped
	_crosshair.visible = in_body and not watching and not spectating and not scoped
	if not online:
		_tricks.follow({})
		return
	if _prompt.visible:
		var held_for: float = $"../ItemController".give_up_time
		if spectating:
			_prompt.text = _spectator_prompt()
		elif held_for > 0.0:
			_prompt.text = "Giving up... %d" % ceili($"../ItemController".GIVE_UP_SECONDS - held_for)
		else:
			_prompt.text = _prompt_for(game.get_player(local_id))
	if _health.visible:
		_health.follow(shown.health, state.max_health(multiplayer.get_unique_id() if fighting else watched_id))
	$Statuses.follow(me.get("statuses", {}))
	_top.text = _headline(state, me)
	_tricks.follow(me if state.rules.race and state.phase == MatchState.Phase.FIGHT and state.hold_left <= 0.0 and _top.visible else {})
	_tricks.position.y = _top.position.y + _top.get_minimum_size().y
	var lines := PackedStringArray()
	if not in_lobby and state.rules.builder_vs_runners:
		lines.append("Runners  %d / %d" % [state.team_score, state.win_goal()])
		lines.append("Round  %d / %d" % [state.round_number, state.rules.rounds])
		for id: int in state.present_builder_ids():
			var builder: Dictionary = state.players[id]
			lines.append("%s (Builder)%s" % [builder.name, "  (out)" if state.phase == MatchState.Phase.FIGHT and not builder.alive else ""])
		for id: int in state.runner_ids():
			var runner: Dictionary = state.players[id]
			lines.append("%s%s" % [runner.name, "" if state.phase != MatchState.Phase.FIGHT else "  (finished)" if runner.finished else "" if runner.alive else "  (out)"])
	elif not in_lobby and state.rules.has_teams():
		var goal := " / %d" % state.win_goal() if state.win_goal() > 0 else ""
		lines.append("Red  %d%s   |   Blue  %d%s" % [state.team_scores[0], goal, state.team_scores[1], goal])
		for team in 2:
			for id: int in state.team_ids(team):
				var member: Dictionary = state.players[id]
				lines.append("[%s] %s%s" % [MatchState.team_name(team), member.name, "" if state.phase != MatchState.Phase.FIGHT or member.alive else "  (out)"])
	else:
		for player: Dictionary in state.players.values():
			if in_lobby:
				lines.append(player.name + ("  (sitting out)" if player.sit_out else ""))
				continue
			lines.append("%s  %d%s" % [player.name, player.score, "" if state.phase != MatchState.Phase.FIGHT else "  (finished)" if player.finished else "" if player.alive else "  (out)"])
	_scores.text = "\n".join(lines)
	_feed.position.y = _scores.position.y + _scores.get_minimum_size().y + 16.0 # Under them, however many there are.


## Goes dark as fast as the match says, and clears up again by itself. The headline stays readable.
func _darken(darkness: float, delta: float) -> void:
	_dark.color.a = maxf(darkness, move_toward(_dark.color.a, 0.0, delta / CLEAR_SECONDS))
	_dark.visible = _dark.color.a > 0.0
	_top.z_index = 1 if _dark.visible else 0


func _headline(state: MatchState, me: Dictionary) -> String:
	var clock := ceili(maxf(state.time_left, 0.0))
	var local_id := multiplayer.get_unique_id()
	var is_bvr := state.rules.builder_vs_runners
	var round_name := "Round %d of %d" % [state.round_number, state.rules.rounds] if is_bvr or state.rules.race or state.rules.deal_seconds > 0.0 or state.rules.team_deathmatch and not state.rules.first_to_score else "Round %d" % state.round_number
	var limit := state.placement_limit()
	if limit > 1 and not state.is_weapon_pick() and (not is_bvr or state.is_builder(local_id)):
		round_name += ", prop %d of %d" % [state.placement_round, limit]
	if game.is_sitting_out():
		return "You're sitting this one out\n%s" % round_name
	match state.phase:
		MatchState.Phase.LOBBY:
			var next := "%s, %s" % [Registry.maps[state.next_map].display_name, Registry.modes[game.mode_id].display_name]
			if state.playing_count() < state.rules.min_players:
				var why := "\nYou're sitting out (change it in the Escape menu)" if me.get("sit_out", false) else ""
				return "%s\n%d of at least %d players%s" % [next, state.playing_count(), state.rules.min_players, why]
			if Session.alone:
				return "%s\nUse the laptop to play alone, host or join" % next
			return "%s\n%s" % [next, "Use the laptop to start the match" if multiplayer.is_server() else "Waiting for the host to start"]
		MatchState.Phase.PICK:
			if is_bvr and state.is_runner(local_id):
				return _runner_build_headline(state, me, round_name)
			if not state.can_pick():
				return round_name
			if state.is_weapon_pick():
				return "%s: %s  %d" % [round_name, "grab a weapon!" if not me.picked_item else "waiting for others", clock]
			if state.is_builder(local_id):
				var left: int = state.builder_draw - me.hand.size()
				return "%s: %s  %d" % [round_name, "waiting for others" if left <= 0 else "grab a prop!" if state.builder_draw == 1 else "grab %d more prop%s!" % [left, "" if left == 1 else "s"], clock]
			return "%s: %s  %d" % [round_name, "grab a prop!" if me.prop == &"" else "waiting for others", clock]
		MatchState.Phase.PLACE:
			if is_bvr and state.is_runner(local_id):
				return _runner_build_headline(state, me, round_name)
			if me.placed:
				return "%s: waiting for others  %d" % [round_name, clock]
			var def: PropDef = Registry.props[me.prop]
			var left := " (%d left)" % (def.placements - me.laid) if def.placements > 1 else ""
			var switch := "Scroll or number keys to switch props, " if me.get("hand", []).size() > 1 else ""
			return "%s: place your %s%s  %d\nClick to place, R to rotate, %s%sSpace / Ctrl to fly up / down, Shift to go faster" % [round_name, def.display_name, left, clock, "T to tilt, " if def.tilts() else "", switch]
		MatchState.Phase.FIGHT:
			if me.finished and game.new_hat != &"":
				var also := " So is the %s!" % Registry.items[me.looted].display_name if me.looted != &"" else ""
				return "You made it, and the %s is yours to keep!%s  %d" % [Registry.cosmetics[game.new_hat].display_name, also, clock]
			if me.looted != &"":
				return "You made it, and the %s is yours!  %d" % [Registry.items[me.looted].display_name, clock]
			if me.brought != &"":
				return ("You saved the Princess!  %d" if me.brought == &"princess" else "You made it, pony and all!  %d" if me.brought == &"pony" else "You made it, pig and all!  %d") % clock
			if state.rules.race and state.hold_left <= 0.0:
				if not me.alive:
					return "You're out!  %d" % clock
				var place := game.race_place(local_id)
				if me.finished:
					return "You finished %s!  +%d  %d" % [_ordinal(place), state.points_for_place(place), clock]
				return "%s of %d  %d" % [_ordinal(place), state.players.values().filter(func(player: Dictionary) -> bool: return player.in_round).size(), clock]
			if me.finished:
				return ("You made it!  %d" if me.alive else "You made it, post-mortem!  %d") % clock
			if state.hold_left > 0.0:
				if is_bvr:
					var goal := "Stop the runners!" if state.is_builder(local_id) else "Reach the finish!"
					return "%s\nGate opens in %d" % [goal, ceili(state.hold_left)]
				if state.rules.pig_basketball:
					var target := "Blue" if state.team_of(local_id) == 0 else "Red"
					return "Throw the pig into the %s hoop!\nStarting in %d" % [target, ceili(state.hold_left)]
				if state.rules.team_deathmatch:
					return "%s: wipe out the %s team!\nStarting in %d" % [round_name, MatchState.team_name(1 - state.team_of(local_id)), ceili(state.hold_left)]
				var goal := "Last one standing wins!" if state.rules.deal_seconds > 0.0 else "First to the finish line!" if state.rules.race else "Reach the finish!" if state.objective is ReachFinishObjective else "Fight!"
				if state.rules.deal_seconds > 0.0 and state.rules.rounds > 1:
					goal = "%s: %s" % [round_name, goal]
				return "%s\nStarting in %d" % [goal, ceili(state.hold_left)]
			if state.rules.deal_seconds > 0.0:
				var goal := "Last one standing wins!" if me.alive else "You're out!"
				return "%s\nNext item in %d" % [goal, ceili(maxf(state.next_deal, 0.0))]
			if state.rules.pig_basketball:
				var target := "Blue" if state.team_of(local_id) == 0 else "Red"
				return ("Score in the %s hoop!  %d" if me.alive else "You're out!  %d") % ([target, clock] if me.alive else [clock])
			if state.rules.team_deathmatch:
				return "Wipe out the %s team!  %d" % [MatchState.team_name(1 - state.team_of(local_id)), clock] if me.alive else "You're out!  %d" % clock
			if is_bvr and state.is_builder(local_id):
				return ("Stop the runners!  %d" if me.alive else "You're out!  %d") % clock
			return ("Reach the finish!  %d" if state.objective is ReachFinishObjective or is_bvr else "Fight!  %d") % clock
		MatchState.Phase.SCORE:
			return "Round over!" if game.new_hat == &"" else "Round over!  The %s is yours to keep!" % Registry.cosmetics[game.new_hat].display_name
	return ""


func _ordinal(place: int) -> String:
	return ["1st", "2nd", "3rd"][place - 1] if place <= 3 else "%dth" % place


func _runner_build_headline(state: MatchState, me: Dictionary, round_name: String) -> String:
	if not me.picked_item and not state.runner_offers.is_empty():
		if not state.can_pick_runner():
			return round_name
		return "%s: grab a weapon or potion!  %d" % [round_name, ceili(maxf(state.runner_pick_left, 0.0))]
	var names := state.builder_names()
	var verb := "are" if state.present_builder_ids().size() > 1 else "is"
	if state.is_weapon_pick():
		return "%s: %s %s picking a weapon" % [round_name, names, verb]
	return "%s: %s %s %s" % [round_name, names, verb, "building" if state.phase == MatchState.Phase.PLACE else "picking props"]
