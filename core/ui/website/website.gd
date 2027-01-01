class_name Website
extends Control
## What is on the lobby's laptop: a web browser, open on the game's own website, in the taste of the early 2000s.
## Its looks are its own, not the menu theme's. Guests only get the tabs to read, such as the achievements. Tells ui.gd what was pressed.

signal closed
signal start_pressed
signal host_pressed
signal join_pressed
signal name_typed(text: String)
signal ad_clicked(effect: StringName)

const FOLDER := "res://core/ui/website/"
const FONT := preload("res://core/ui/website/fonts/comic_neue_bold.ttf")
const BROWSER_FONT := preload("res://core/ui/website/fonts/arimo.ttf")
const NAME_LENGTH := 20
const ADDRESS := "http://www.ultimate-expendable-guys.web/"
const NEWS := "*** WELCOME to the OFFICIAL homepage of ULTIMATE EXPENDABLE GUYS!!! ***   Place props!   Dodge props!   Get flattened by props!   ***   Tell all your friends!   ***"
const Ads := preload("res://core/ui/website/ads.gd")
const AD_SIZE := Vector2(200, 420)
const AD_AFTER := 1.0 ## Seconds on the main page before one pops up.
const NEWS_SPEED := 110.0 ## Pixels a second.
const YELLOW := Color("ffff00")
const CYAN := Color("00ffff")
const PINK := Color("ff66cc")
const LIME := Color("00ff00")
const MODE_COLORS: Array[String] = ["blue", "pink", "green", "orange", "purple"]

var game: Match
## Whether to host over Steam.
var over_steam := true
## What was typed to join: a room code or an address.
var address := "127.0.0.1"
## Shown at the bottom of the browser.
var status := ""

var _page := &"index"
var _stats_mode := &"" ## Which mode the stats page shows, or &"" for all of them.
var _history: Array[StringName] = []
var _shown := [] ## What the page was built from. It is built again once that changes.
var _news: Label
var _sticker: Control
var _sidebar: Control ## Where the ads pop up.
var _ad_wait := 0.0

@onready var _title: Label = $Window/Box/TitleBar/Row/Title
@onready var _back: Button = $Window/Box/Tools/Row/Back
@onready var _address_bar: Label = $Window/Box/Tools/Row/Address
@onready var _scroll: ScrollContainer = $Window/Box/View/Scroll
@onready var _body: VBoxContainer = $Window/Box/View/Scroll/Margin/Body
@onready var _status: Label = $Window/Box/Status


func _ready() -> void:
	$Window/Box/TitleBar/Row/Close.pressed.connect(closed.emit)
	_back.pressed.connect(func() -> void: _page = _history.pop_back())
	$Window/Box/Tools/Row/Home.pressed.connect(_go.bind(&"index"))
	visibility_changed.connect(func() -> void:
		if not visible:
			get_viewport().gui_release_focus())


## Back to the main page, as when the laptop is opened.
func open() -> void:
	_page = &"index"
	_history.clear()
	_shown = []


func _go(page: StringName) -> void:
	if page != _page:
		_history.append(_page)
		_page = page


func _process(delta: float) -> void:
	if not visible:
		return
	var state := game.state
	var now := [_page, game.mode_id, state.next_map, state.settings.duplicate(), state.players.size(), state.playing_count(), Session.alone, Session.lobby_code, _stats_mode]
	if now != _shown:
		var same_page: bool = not _shown.is_empty() and _shown[0] == _page
		_shown = now
		_build()
		if not same_page:
			_scroll.scroll_vertical = 0
			_ad_wait = AD_AFTER
	_status.text = status.replace("\n", " ") if status != "" else "Done"
	if is_instance_valid(_news):
		_news.position.x -= NEWS_SPEED * delta
		if _news.position.x < -_news.size.x:
			_news.position.x = _news.get_parent().size.x
	if is_instance_valid(_sticker):
		_sticker.visible = Time.get_ticks_msec() % 1000 < 700
	_ad_wait -= delta
	if is_instance_valid(_sidebar) and _sidebar.get_child_count() == 0 and _ad_wait <= 0.0:
		_show_ad(Ads.LIST.pick_random())


func _build() -> void:
	for old in _body.get_children():
		_body.remove_child(old)
		old.queue_free()
	_back.disabled = _history.is_empty()
	var mode: GameMode = Registry.modes[game.mode_id]
	match _page:
		&"index":
			_open_page("Welcome!!", "index.html")
			_build_index(mode)
		&"modes":
			_open_page("Select Mode", "modes.html")
			_build_modes()
		&"mode":
			_open_page(mode.display_name, "modes/%s.html" % game.mode_id)
			_build_mode(mode)
		&"host":
			_open_page("Host a Game", "host.html")
			_build_host()
		&"achievements":
			_open_page("Achievements", "achievements.html")
			_build_achievements()
		&"stats":
			_open_page("My Stats", "stats.html")
			_build_stats()
		&"join":
			_open_page("Join a Game", "join.html")
			_build_join()
	_add_footer()


func _open_page(title: String, file: String) -> void:
	_title.text = "%s - Ultimate Expendable Guys Official Homepage" % title
	_address_bar.text = ADDRESS + file


# --- Pages -----------------------------------------------------------------

func _build_index(mode: GameMode) -> void:
	_add_news()
	var columns := _row(_body, 24)
	var page := VBoxContainer.new()
	page.add_theme_constant_override(&"separation", 14)
	page.size_flags_horizontal = SIZE_EXPAND_FILL
	columns.add_child(page)
	var hosting := multiplayer.is_server() # Guests only read: nothing to set up or click wrong.
	if hosting:
		_sidebar = Control.new()
		_sidebar.custom_minimum_size = AD_SIZE
		columns.add_child(_sidebar)
	var top := _row(page, 24)
	var logo := TextureRect.new()
	logo.texture = preload("res://core/ui/theme/logo.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.custom_minimum_size = Vector2(252, 180)
	top.add_child(logo)
	var choice := VBoxContainer.new()
	choice.alignment = BoxContainer.ALIGNMENT_CENTER
	choice.custom_minimum_size.x = 420
	top.add_child(choice)
	_text(choice, "~ Now playing ~", 22, PINK)
	_text(choice, mode.display_name, 40, YELLOW)
	_text(choice, "on %s" % Registry.maps[game.state.next_map].display_name, 26, CYAN)
	if not hosting:
		_add_tabs(_row(page, 24))
		return
	var plays := _row(page, 24)
	_add_start(plays, Vector2(380, 96))
	var select := _button(plays, "SELECT MODE", "pink", 40, Vector2(380, 96))
	select.pressed.connect(_go.bind(&"modes"))
	_sticker = TextureRect.new()
	_sticker.texture = preload("res://core/ui/website/new.png")
	_sticker.position = Vector2(300, -40)
	_sticker.mouse_filter = MOUSE_FILTER_IGNORE
	select.add_child(_sticker)
	_warn_if_short(page)
	if Session.alone:
		var online := _row(page, 24)
		_button(online, "HOST A GAME", "orange", 26, Vector2(245, 64)).pressed.connect(_go.bind(&"host"))
		_button(online, "JOIN A GAME", "blue", 26, Vector2(245, 64)).pressed.connect(_go.bind(&"join"))
		_add_tabs(online)
	else:
		_text(page, "You are HOSTING!  %s" % ("Room code: %s" % Session.lobby_code if Session.lobby_code != "" else "Friends can join by your address"), 28, LIME)
		_add_tabs(_row(page, 24))
	var guestbook := _row(page, 12)
	_text(guestbook, "Sign the guestbook!  Your name:", 22, Color.WHITE)
	var field := _field(guestbook, Session.player_name, "Your name", 280)
	field.max_length = NAME_LENGTH
	field.text_changed.connect(name_typed.emit)


## The pages that are for everyone, guests too. New ones go here.
func _add_tabs(parent: Control) -> void:
	_button(parent, "ACHIEVEMENTS", "purple", 26, Vector2(245, 64)).pressed.connect(_go.bind(&"achievements"))
	_button(parent, "STATS", "green", 26, Vector2(245, 64)).pressed.connect(_go.bind(&"stats"))


func _visit_mode(id: StringName) -> void:
	game.choose_mode(id)
	_go(&"mode")


## Starts a match right away: any mode but Debug Testing that there are enough players for,
## on any map it can be played on.
func _pick_random() -> void:
	var modes := Registry.modes.keys().filter(func(id: StringName) -> bool:
		return Registry.modes[id].order < GameMode.LAST and Registry.modes[id].rules.min_players <= game.state.playing_count())
	if modes.is_empty():
		return
	var mode_id: StringName = modes.pick_random()
	game.choose_mode(mode_id)
	game.choose_map(Registry.playable_maps(mode_id).pick_random())
	start_pressed.emit()


## The last one before Debug Testing, as they are in the order they were added.
func _newest_mode() -> StringName:
	var newest := Match.DEFAULT_MODE
	for id in Registry.modes:
		if Registry.modes[id].order > Registry.modes[newest].order and Registry.modes[id].order < GameMode.LAST:
			newest = id
	return newest


func _show_ad(ad: Dictionary) -> void:
	var button := _button(_sidebar, "", ad.color, 20, AD_SIZE)
	if ad.has("newest_mode"):
		var id := _newest_mode()
		ad = ad.merged({picture = Registry.modes[id].icon, bottom = Registry.modes[id].display_name})
		button.pressed.connect(_visit_mode.bind(id))
	else:
		button.pressed.connect(func() -> void: ad_clicked.emit(ad.effect))
	var words := VBoxContainer.new()
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 12)
	words.mouse_filter = MOUSE_FILTER_IGNORE
	button.add_child(words)
	_text(words, ad.top, 32, YELLOW).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var picture := TextureRect.new()
	picture.texture = ad.picture
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.custom_minimum_size.y = 150
	picture.mouse_filter = MOUSE_FILTER_IGNORE
	words.add_child(picture)
	_text(words, ad.bottom, 40, Color.WHITE).autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text(words, ad.small, 20, YELLOW)
	button.pivot_offset = AD_SIZE / 2.0
	button.scale = Vector2.ZERO
	button.create_tween().tween_property(button, ^"scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _build_modes() -> void:
	_heading("SELECT MODE")
	_text(_body, "Click on a game mode to visit its page!", 22, Color.WHITE)
	_button(_body, "RANDOM!", "orange", 40, Vector2(380, 96)).pressed.connect(_pick_random)
	var ids := Registry.modes.keys()
	ids.sort_custom(func(a: StringName, b: StringName) -> bool: return Registry.modes[a].order < Registry.modes[b].order)
	for i in ids.size():
		var mode: GameMode = Registry.modes[ids[i]]
		var button := _button(_body, "", MODE_COLORS[i % MODE_COLORS.size()], 20, Vector2(880, 144))
		button.pressed.connect(_visit_mode.bind(ids[i]))
		var row := HBoxContainer.new()
		row.add_theme_constant_override(&"separation", 24)
		row.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 16)
		button.add_child(row)
		var icon := TextureRect.new()
		icon.texture = mode.icon
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.custom_minimum_size.x = 112
		row.add_child(icon)
		var words := VBoxContainer.new()
		words.alignment = BoxContainer.ALIGNMENT_CENTER
		words.size_flags_horizontal = SIZE_EXPAND_FILL
		row.add_child(words)
		var title := mode.display_name + ("   << SELECTED!" if ids[i] == game.mode_id else "")
		for line: Label in [_text(words, title, 38, YELLOW), _text(words, mode.description, 22, Color.WHITE)]:
			line.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
			line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		for part: Control in [row, icon, words]:
			part.mouse_filter = MOUSE_FILTER_IGNORE


func _build_mode(mode: GameMode) -> void:
	_heading(mode.display_name)
	_text(_body, mode.description, 22, Color.WHITE)
	_text(_body, "~ Pick a map ~", 28, PINK)
	var maps := HFlowContainer.new()
	maps.alignment = FlowContainer.ALIGNMENT_CENTER
	maps.add_theme_constant_override(&"h_separation", 12)
	maps.add_theme_constant_override(&"v_separation", 12)
	_body.add_child(maps)
	for id in Registry.playable_maps(game.mode_id):
		var chosen := id == game.state.next_map
		_button(maps, ("> %s <" if chosen else "%s") % Registry.maps[id].display_name, "orange" if chosen else "blue", 24, Vector2(280, 56)).pressed.connect(game.choose_map.bind(id))
	if not mode.settings.is_empty():
		_text(_body, "~ Settings ~", 28, PINK)
	for setting in mode.settings:
		if &"first_to_score" in mode.settings and setting == (&"rounds" if game.state.rules.first_to_score else &"win_score"):
			continue # It makes no difference now.
		var choices: Array = MatchRules.SETTINGS[setting].choices
		var now := choices.find(int(game.state.rules.get(setting)))
		var row := _row(_body, 12)
		var title := _text(row, MatchRules.SETTINGS[setting].name + (" per runner" if setting == &"win_score" and game.state.rules.builder_vs_runners else ""), 24, CYAN)
		title.custom_minimum_size.x = 300
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		_step_button(row, "<", setting, choices, now - 1)
		_text(row, MatchRules.SETTINGS[setting].labels[now] if MatchRules.SETTINGS[setting].has("labels") else str(int(game.state.rules.get(setting))), 28, YELLOW).custom_minimum_size.x = 80
		_step_button(row, ">", setting, choices, now + 1)
	_warn_if_short(_body)
	_add_start(_row(_body, 0), Vector2(380, 96))


func _build_host() -> void:
	_heading("HOST A GAME")
	if not Session.alone:
		_text(_body, "You are HOSTING!", 28, LIME)
		return
	_text(_body, "Open your lobby and let your friends in!", 24, Color.WHITE)
	var steam := CheckBox.new()
	steam.text = "Play over Steam (gives you a room code to share)"
	steam.button_pressed = over_steam
	steam.size_flags_horizontal = SIZE_SHRINK_CENTER
	steam.toggled.connect(func(on: bool) -> void: over_steam = on)
	_body.add_child(steam)
	_button(_row(_body, 0), "HOST!", "orange", 40, Vector2(380, 96)).pressed.connect(host_pressed.emit)


func _build_join() -> void:
	_heading("JOIN A GAME")
	if not Session.alone:
		_text(_body, "You are HOSTING!", 28, LIME)
		return
	_text(_body, "Type in your friend's room code or address:", 24, Color.WHITE)
	var field := _field(_row(_body, 0), address, "Code or address", 380)
	field.text_changed.connect(func(text: String) -> void: address = text)
	field.text_submitted.connect(join_pressed.emit.unbind(1))
	_button(_row(_body, 0), "JOIN!", "blue", 40, Vector2(380, 96)).pressed.connect(join_pressed.emit)


## One bar each. Until it is earned, it is grey and only says its name.
func _build_achievements() -> void:
	_heading("ACHIEVEMENTS")
	for id in Collection.ACHIEVEMENTS:
		var done := Collection.achieved(id)
		var bar := PanelContainer.new()
		bar.custom_minimum_size = Vector2(880, 96)
		bar.size_flags_horizontal = SIZE_SHRINK_CENTER
		var box := _flat(Color("5a1e8c") if done else Color("4a4a4a"), YELLOW if done else Color("808080"), 3)
		box.set_content_margin_all(12)
		bar.add_theme_stylebox_override(&"panel", box)
		_body.add_child(bar)
		var words := VBoxContainer.new()
		words.alignment = BoxContainer.ALIGNMENT_CENTER
		bar.add_child(words)
		_text(words, Collection.ACHIEVEMENTS[id].title, 34, YELLOW if done else Color("a0a0a0"))
		if not done:
			continue
		_text(words, Collection.ACHIEVEMENTS[id].description, 22, Color.WHITE)
		if Collection.rewards(id) != "":
			_text(words, "Unlocked: %s" % Collection.rewards(id), 22, LIME)


## Plain tables of this player's own numbers, for one mode or all of them.
func _build_stats() -> void:
	_heading("MY STATS")
	var filters := HFlowContainer.new()
	filters.alignment = FlowContainer.ALIGNMENT_CENTER
	filters.add_theme_constant_override(&"h_separation", 8)
	filters.add_theme_constant_override(&"v_separation", 8)
	_body.add_child(filters)
	var ids: Array = [&""]
	ids.append_array(Registry.modes.keys().filter(func(id: StringName) -> bool: return Registry.modes[id].order < GameMode.LAST))
	ids.append(Stats.MISC)
	for id: StringName in ids:
		var label: String = "All modes" if id == &"" else "Misc" if id == Stats.MISC else Registry.modes[id].display_name
		_button(filters, label, "orange" if id == _stats_mode else "blue", 22, Vector2(210, 48)).pressed.connect(func() -> void: _stats_mode = id)
	var stats := Stats.totals(_stats_mode)
	var n := func(key: String) -> int: return stats.get(key, 0)
	if _stats_mode == Stats.MISC:
		_build_misc_stats(n)
		return
	var seconds: int = n.call("seconds")
	_table("Matches", [
		["Played", n.call("matches")], ["Won", n.call("wins")], ["Lost", n.call("losses")], ["Drawn", n.call("draws")],
		["Win rate", "%d%%" % roundi(100.0 * n.call("wins") / maxi(1, n.call("matches")))],
		["Rounds played", n.call("rounds")], ["Time played", "%dh %02dm" % [seconds / 3600, seconds / 60 % 60]],
	])
	_table("Fighting", [
		["Kills", n.call("kills")], ["Deaths", n.call("deaths")], ["Kills per death", "%.2f" % (float(n.call("kills")) / maxi(1, n.call("deaths")))],
		["Own goals", n.call("self_kills")], ["Team kills", n.call("team_kills")],
		["Damage dealt", n.call("damage_dealt")], ["Damage taken", n.call("damage_taken")],
		["Knockouts dealt", n.call("knockouts")], ["Times knocked out", n.call("knocked_out")],
		["Swings", n.call("swings")], ["Shots fired", n.call("shots")], ["Things thrown", n.call("throws")],
	])
	_table("Kills by weapon", _by_group(stats, "kill.", Stats.cause_name))
	var deaths := _by_group(stats, "death.", Stats.cause_name)
	if not deaths.is_empty():
		deaths.append_array([["(burned to a crisp)", n.call("deaths_burned")], ["(lost some limbs)", n.call("deaths_dismembered")]])
	_table("Deaths by cause", deaths)
	var points := [["Total", n.call("points")]]
	points.append_array(_by_group(stats, "score.", func(kind: StringName) -> String: return ScoreScroll.KINDS[kind].label if ScoreScroll.KINDS.has(kind) else String(kind).capitalize()))
	_table("Points scored", points)
	_table("Odds and ends", [
		["Finishes", n.call("finishes")], ["First places", n.call("first_places")],
		["Pigs brought home", n.call("brought.pig")], ["Ponies brought home", n.call("brought.pony")], ["Princesses rescued", n.call("brought.princess")],
		["Chests looted", n.call("chests")], ["Hats stolen", n.call("hats_stolen")], ["Hats put on", n.call("hats_worn")],
		["Props placed", n.call("placed")], ["Items picked up", n.call("pickups")], ["Potions drunk", n.call("drinks")],
	])
	var maps := []
	for key: String in stats:
		var id := StringName(key.get_slice(".", 1))
		if key.begins_with("map.") and Registry.maps.has(id):
			maps.append([Registry.maps[id].display_name, "%d played, %d won" % [stats[key], n.call("map_won.%s" % id)]])
	_table("Maps", maps)


## The arcade, the parkour and what has been collected.
func _build_misc_stats(n: Callable) -> void:
	_table("Sir Square", [
		["Best", "%d%%" % ArcadeGame.best("sir_square_2")], ["Attempts", n.call("sir_square.plays")], ["Times finished", n.call("sir_square.wins")],
	])
	_table("Pig Panic", [
		["Longest run", ArcadeGame.clock(ArcadeGame.best("pig_panic"))], ["Runs", n.call("pig_panic.plays")],
		["Times lasted 6 minutes", n.call("pig_panic.goals")], ["Rats squashed", n.call("pig_panic.squashed")],
	])
	_table("Lobby", [["Parkour completed", n.call("parkour")]])
	# One of each, not each colour. An archived one only counts for whoever has it, since nobody else can get it.
	var his := Vector2i.ZERO # Owned, of how many.
	var hers := Vector2i.ZERO
	var all := Vector2i.ZERO
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.id != def.base:
			continue
		var owned := Collection.owns(def.id)
		if def.archived and not owned:
			continue
		var one := Vector2i(int(owned), 1)
		all += one
		if def.suits(false):
			his += one
		if def.suits(true):
			hers += one
	var share := func(count: Vector2i) -> String: return "%d of %d (%d%%)" % [count.x, count.y, 100 * count.x / maxi(1, count.y)]
	var earned := Collection.ACHIEVEMENTS.keys().filter(Collection.achieved).size()
	_table("Collection", [
		["Cosmetics owned", share.call(all)], ["For him", share.call(his)], ["For her", share.call(hers)],
		["Achievements", share.call(Vector2i(earned, Collection.ACHIEVEMENTS.size()))], ["Chests to open", Collection.all_chests()],
	])


## Rows of [name, number] for the keys that start with `prefix`, the biggest first. `namer` names what follows it.
func _by_group(stats: Dictionary[String, int], prefix: String, namer: Callable) -> Array:
	var keys := stats.keys().filter(func(key: String) -> bool: return key.begins_with(prefix))
	keys.sort_custom(func(a: String, b: String) -> bool: return stats[a] > stats[b])
	return keys.map(func(key: String) -> Array: return [namer.call(StringName(key.trim_prefix(prefix))), stats[key]])


func _table(title: String, rows: Array) -> void:
	_text(_body, "~ %s ~" % title, 28, PINK)
	if rows.is_empty():
		_text(_body, "Nothing yet!", 22, Color.WHITE)
		return
	var grid := GridContainer.new()
	grid.columns = 2
	grid.size_flags_horizontal = SIZE_SHRINK_CENTER
	grid.add_theme_constant_override(&"h_separation", 24)
	_body.add_child(grid)
	for row: Array in rows:
		var label := _text(grid, row[0], 22, CYAN)
		label.custom_minimum_size.x = 360
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		var value := _text(grid, str(row[1]), 22, YELLOW)
		value.custom_minimum_size.x = 360
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT


# --- Parts -----------------------------------------------------------------

func _add_news() -> void:
	var strip := Panel.new()
	strip.add_theme_stylebox_override(&"panel", _flat(Color("cc0000"), YELLOW, 3))
	strip.custom_minimum_size.y = 36
	strip.clip_contents = true
	_body.add_child(strip)
	_news = _text(strip, NEWS, 22, YELLOW)
	_news.position = Vector2(40, 3)


func _add_start(parent: Control, least: Vector2) -> void:
	var start := _button(parent, "START", "green", 52, least)
	start.disabled = not game.state.can_start()
	start.pressed.connect(start_pressed.emit)


func _warn_if_short(parent: Control) -> void:
	if not game.state.can_start():
		_text(parent, "!! This mode needs at least %d players !!" % game.state.rules.min_players, 24, PINK)


func _step_button(parent: Control, text: String, setting: StringName, choices: Array, to: int) -> void:
	var button := _button(parent, text, "purple", 26, Vector2(56, 48))
	button.disabled = to < 0 or to >= choices.size()
	if not button.disabled:
		button.pressed.connect(game.change_setting.bind(setting, float(choices[to])))


func _add_footer() -> void:
	for picture: Texture2D in [preload("res://core/ui/website/rainbow.png"), preload("res://core/ui/website/construction.png")]:
		var strip := TextureRect.new()
		strip.texture = picture
		strip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		strip.stretch_mode = TextureRect.STRETCH_TILE
		strip.custom_minimum_size.y = picture.get_height()
		_body.add_child(strip)
	var row := _row(_body, 12)
	_text(row, "You are visitor number", 18, Color.WHITE)
	var counter := _text(row, " 0 0 1 3 3 7 ", 20, LIME)
	counter.add_theme_stylebox_override(&"normal", _flat(Color.BLACK, Color("808080"), 2))
	_text(row, "Best viewed with a sword in one hand", 18, Color.WHITE)


func _heading(text: String) -> void:
	var label := _text(_body, text, 56, YELLOW)
	label.add_theme_color_override(&"font_shadow_color", Color("ff0066"))
	label.add_theme_constant_override(&"shadow_offset_x", 4)
	label.add_theme_constant_override(&"shadow_offset_y", 4)


func _row(parent: Control, gap: int) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override(&"separation", gap)
	parent.add_child(row)
	return row


func _text(parent: Control, text: String, font_size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override(&"font_size", font_size)
	label.add_theme_color_override(&"font_color", color)
	parent.add_child(label)
	return label


func _button(parent: Control, text: String, color: String, font_size: int, least: Vector2) -> Button:
	var button := Button.new()
	button.text = text
	button.custom_minimum_size = least
	button.size_flags_horizontal = SIZE_SHRINK_CENTER
	button.add_theme_font_size_override(&"font_size", font_size)
	for look: String in ["normal", "hover", "pressed"]:
		var box := StyleBoxTexture.new()
		box.texture = load(FOLDER + "button_%s%s.png" % [color, "" if look == "normal" else "_" + look])
		box.set_texture_margin_all(5)
		button.add_theme_stylebox_override(look, box)
	parent.add_child(button)
	return button


func _field(parent: Control, text: String, hint: String, width: float) -> LineEdit:
	var field := LineEdit.new()
	field.text = text
	field.placeholder_text = hint
	field.custom_minimum_size = Vector2(width, 44)
	parent.add_child(field)
	return field


func _flat(color: Color, border: Color, width: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.border_color = border
	box.set_border_width_all(width)
	return box
