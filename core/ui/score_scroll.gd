class_name ScoreScroll
extends Control
## The scoreboard: a scroll that unrolls after each round. Every player has a bar of drawn
## blocks, each as wide as the points it was worth, and this round's are drawn in one kind at a time. Only for show.

## In the order they are drawn in.
const KINDS: Dictionary[StringName, Dictionary] = {
	&"finish": {label = "Finished", art = preload("res://core/ui/theme/score_finish.png")},
	&"post_mortem": {label = "Post-mortem", art = preload("res://core/ui/theme/score_post_mortem.png")},
	&"first": {label = "First", art = preload("res://core/ui/theme/score_first.png")},
	&"tricks": {label = "Best tricks", art = preload("res://core/ui/theme/score_tricks.png")},
	&"pig": {label = "Pig", art = preload("res://core/ui/theme/score_pig.png")},
	&"pony": {label = "Pony", art = preload("res://core/ui/theme/score_pony.png")},
	&"princess": {label = "Princess", art = preload("res://core/ui/theme/score_princess.png")},
	&"kill": {label = "Kill", art = preload("res://core/ui/theme/score_kill.png")},
	&"win": {label = "Last standing", art = preload("res://core/ui/theme/score_win.png")},
}
const PAPER := preload("res://core/ui/theme/scroll_paper.png")
const ROD := preload("res://core/ui/theme/scroll_rod.png")
const TITLE_FONT := preload("res://core/ui/theme/fonts/pirata_one.ttf")
const TEXT_FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")
const INK := Color("2a1d17")
const FAINT_INK := Color(0.165, 0.114, 0.09, 0.22)
const RED_INK := Color("9c2f24")

const PIXEL := 3.0 ## Screen pixels per painted pixel, as in tools/build_ui.py.
const BLOCK := Vector2(24, 36) ## One point.
const END := 9.0 ## The widest a block's rounded end gets.
const OPEN_SECONDS := 0.7
const CLOSE_SECONDS := 0.3
const POINT_SECONDS := 0.13 ## How long one point takes to draw.
const KIND_GAP := 0.3
const NAMES_X := 48.0
const BARS_X := 222.0
const BARS_WIDTH := 672.0
const ROWS_Y := 154.0
const FOOTER := 84.0
const SPARE_COLUMNS := 3 ## Room past the winning line.

var _open := 0.0
var _time := 0.0
var _wanted := false
var _title := ""
var _subtitle := ""
var _win_score := 1
var _columns := 1
## [{name, blocks: [{kind, points, at}]}], where `at` is when the block starts being drawn.
var _rows: Array[Dictionary] = []
var _unheard: Array[float] = []

@onready var _paper: Control = $Paper
@onready var _rods: Control = $Rods


func _ready() -> void:
	_paper.draw.connect(_draw_paper)
	_rods.draw.connect(_draw_rods)
	hide()


## Call every frame. Opens while the match shows scores, and rolls up again after.
func follow(state: MatchState, online: bool) -> void:
	var wanted := online and state.darkness() >= 1.0
	if wanted and not _wanted:
		_read(state)
		_open = 0.0
		_time = 0.0
		show()
		Sfx.play_flat(&"scroll_open")
	_wanted = wanted
	if wanted:
		_write_title(state)
	elif not online:
		hide()


func _read(state: MatchState) -> void:
	_win_score = state.win_goal() # 0 if only the rounds run out.
	_columns = _win_score + SPARE_COLUMNS
	_rows.clear()
	_unheard.clear()
	var sources: Array[Dictionary] = []
	if state.rules.builder_vs_runners:
		sources.append({name = "Runners", earned = state.team_earned})
	elif state.rules.has_teams():
		sources.append({name = "Red", earned = state.teams_earned[0]})
		sources.append({name = "Blue", earned = state.teams_earned[1]})
	else:
		for player: Dictionary in state.players.values():
			sources.append({name = player.name, earned = player.earned})
	for source in sources:
		var blocks: Array[Dictionary] = []
		for entry: Array in source.earned:
			if entry[0] != state.round_number:
				_add_block(blocks, entry, -INF)
		_rows.append({name = source.name, blocks = blocks})
	var start := OPEN_SECONDS + KIND_GAP
	for kind in KINDS:
		var most := 0
		for row in sources.size():
			var points := 0
			for entry: Array in sources[row].earned:
				if entry[0] == state.round_number and entry[1] == kind:
					_add_block(_rows[row].blocks, entry, start + points * POINT_SECONDS)
					points += entry[2]
			most = maxi(most, points)
		for i in most:
			_unheard.append(start + i * POINT_SECONDS)
		if most > 0:
			start += most * POINT_SECONDS + KIND_GAP
	for row in _rows:
		_columns = maxi(_columns, row.blocks.reduce(func(sum: int, block: Dictionary) -> int: return sum + block.points, 0))


func _add_block(blocks: Array[Dictionary], entry: Array, at: float) -> void:
	blocks.append({kind = entry[1], points = entry[2], at = at})


func _write_title(state: MatchState) -> void:
	_write_result(state)
	if state.rules.round_chests and state.phase == MatchState.Phase.MATCH_OVER:
		_subtitle = "Every round won gave a %s!" % Registry.items[Match.WIN_CHEST].display_name


func _write_result(state: MatchState) -> void:
	if state.rules.builder_vs_runners:
		var builder_name := state.builder_names()
		var several := state.present_builder_ids().size() > 1
		if state.phase == MatchState.Phase.MATCH_OVER:
			if state.runners_won():
				_title = "Runners win!"
				_subtitle = "The prize is a %s each!" % Registry.items[Match.WIN_CHEST].display_name
			else:
				_title = ("%s win!" if several else "%s wins!") % builder_name
				_subtitle = "The %s held them off — prize: %s!" % ["builders" if several else "builder", Registry.items[Match.WIN_CHEST].display_name]
		else:
			_title = "Round %d of %d" % [state.round_number, state.rules.rounds]
			_subtitle = "%s: %s   |   Runners need %d points" % ["Builders" if several else "Builder", builder_name, _win_score]
		return
	if state.rules.has_teams():
		if state.phase == MatchState.Phase.MATCH_OVER:
			var lead := state.winning_team()
			_title = "%s wins!" % MatchState.team_name(lead) if lead >= 0 else "It's a draw!"
			_subtitle = "The prize is a %s each!" % Registry.items[Match.WIN_CHEST].display_name if lead >= 0 else "Final score"
		else:
			if state.rules.team_deathmatch:
				_title = "%s wins the round!" % MatchState.team_name(state.scored_team) if state.scored_team >= 0 else "Nobody wins the round!"
			elif state.scored_team >= 0:
				_title = "%s scored 2 points!" % MatchState.team_name(state.scored_team) if state.scored_points >= 2 else "%s scored!" % MatchState.team_name(state.scored_team)
			else:
				_title = "Round %d" % state.round_number
			_subtitle = "First team to %d wins" % _win_score if _win_score > 0 else "Round %d of %d. The most points wins" % [state.round_number, state.rules.rounds]
		return
	_title = "Round %d" % state.round_number
	_subtitle = "First to %d wins" % _win_score
	if state.rules.race or state.rules.deal_seconds > 0.0:
		_title = "Round %d of %d" % [state.round_number, state.rules.rounds]
		_subtitle = "The most %s after %d rounds wins" % ["points" if state.rules.race else "wins", state.rules.rounds]
	if state.phase == MatchState.Phase.MATCH_OVER:
		var winner := state.winner()
		_title = "%s wins!" % state.players[winner].name if winner != 0 else "It's a draw!"
		_subtitle = "The prize is a %s!" % Registry.items[Match.WIN_CHEST].display_name if winner != 0 else "Final score"
	elif state.objective is ReachFinishObjective and state.objective.is_too_easy(state):
		_subtitle = "Too easy! Everyone made it, so no points for finishing."
	elif state.is_last_round():
		_subtitle = "That was the last round!"


func _process(delta: float) -> void:
	if not visible:
		return
	_time += delta
	_open = move_toward(_open, 1.0 if _wanted else 0.0, delta / (OPEN_SECONDS if _wanted else CLOSE_SECONDS))
	if _open == 0.0 and not _wanted:
		hide()
	while not _unheard.is_empty() and _time >= _unheard[0]:
		_unheard.pop_front()
		if _wanted:
			Sfx.play_flat(&"score_block")
	var full := ROWS_Y + _rows.size() * _row_height() + FOOTER
	var rod := ROD.get_size()
	# Leaves room for the buttons below when the match is over.
	var top := maxf(18.0, (size.y - 84.0 - full - rod.y) / 2.0)
	_paper.position = Vector2((size.x - PAPER.get_width()) / 2.0, top + rod.y / 2.0).snappedf(PIXEL)
	_paper.size = Vector2(PAPER.get_width(), snappedf(full * ease(_open, 0.4), PIXEL))
	_paper.queue_redraw()
	_rods.queue_redraw()


func _row_height() -> float:
	return clampf(336.0 / maxi(_rows.size(), 1), 42.0, 57.0)


func _draw_rods() -> void:
	var at := _paper.position + Vector2((_paper.size.x - ROD.get_width()) / 2.0, -ROD.get_height() / 2.0).snappedf(PIXEL)
	_rods.draw_texture(ROD, at)
	_rods.draw_texture(ROD, at + Vector2(0, _paper.size.y))


func _draw_paper() -> void:
	var width := _paper.size.x
	_paper.draw_texture(PAPER, Vector2.ZERO)
	_paper.draw_string(TITLE_FONT, Vector2(0, 72), _title, HORIZONTAL_ALIGNMENT_CENTER, width, 54, INK)
	_paper.draw_string(TEXT_FONT, Vector2(0, 102), _subtitle, HORIZONTAL_ALIGNMENT_CENTER, width, 27, INK)
	var row_height := _row_height()
	var bottom := ROWS_Y + _rows.size() * row_height
	var cell := minf(BLOCK.x, BARS_WIDTH / _columns)
	var span := _win_score if _win_score > 0 else _columns
	var step := 5 if span <= 50 else 10 if span <= 100 else 25
	for mark in range(0, span, step):
		var x := BARS_X + mark * cell
		_paper.draw_rect(Rect2(x - PIXEL, ROWS_Y, PIXEL, bottom - ROWS_Y), INK if mark == 0 else FAINT_INK)
		if mark > 0 and (_win_score == 0 or _win_score - mark > step / 2):
			_paper.draw_string(TEXT_FONT, Vector2(x - 30, ROWS_Y - 6), str(mark), HORIZONTAL_ALIGNMENT_CENTER, 60, 21, Color(INK, 0.5))
	for i in _rows.size():
		_draw_row(_rows[i], ROWS_Y + i * row_height, row_height, cell)
	_draw_legend(bottom + 15.0)
	if _win_score == 0:
		return
	# The winning line goes on top, dashed.
	var goal := BARS_X + _win_score * cell
	for y in range(int(ROWS_Y), int(bottom), 15):
		_paper.draw_rect(Rect2(goal - PIXEL, y, PIXEL * 2, minf(9.0, bottom - y)), RED_INK)
	_paper.draw_string(TEXT_FONT, Vector2(goal - 40, ROWS_Y - 6), str(_win_score), HORIZONTAL_ALIGNMENT_CENTER, 80, 33, RED_INK)


func _draw_row(row: Dictionary, y: float, height: float, cell: float) -> void:
	var baseline := y + height / 2.0 + 9.0
	var block_y := snappedf(y + (height - BLOCK.y) / 2.0, PIXEL)
	_paper.draw_string(TEXT_FONT, Vector2(NAMES_X, baseline), row.name, HORIZONTAL_ALIGNMENT_RIGHT, BARS_X - NAMES_X - 15.0, 27, INK)
	var total := 0
	var x := BARS_X
	for block: Dictionary in row.blocks:
		var drawn := clampf((_time - block.at) / POINT_SECONDS, 0.0, block.points)
		total += floori(drawn)
		_draw_block(block.kind, block.points, Vector2(x, block_y), cell, drawn)
		x += block.points * cell
	_paper.draw_string(TEXT_FONT, Vector2(BARS_X + BARS_WIDTH + 6.0, baseline + 3.0), str(total), HORIZONTAL_ALIGNMENT_CENTER, 72, 39, INK)


## Drawn from left to right, `drawn` points of it so far. Each picture holds a block's two rounded
## ends, a middle that repeats, and the symbol that goes in the centre. A squeezed block is
## narrower but its pixels stay square: it shows less of each, and drops what no longer fits.
func _draw_block(kind: StringName, points: int, at: Vector2, cell: float, drawn: float) -> void:
	var art: Texture2D = KINDS[kind].art
	var left := snappedf(at.x, PIXEL)
	var full := maxf(snappedf(at.x + points * cell, PIXEL) - left, PIXEL)
	var shown := full if drawn >= points else minf(snappedf(drawn * cell, PIXEL), full)
	# Narrower ends round less, and under three pixels there is only colour.
	var end := minf(END, floorf(full / 2.0 / PIXEL) * PIXEL) if full >= PIXEL * 3.0 else 0.0
	var parts: Array[Vector3] = [] # Where it goes, where it is in the picture, and its width.
	for i in ceili(full / BLOCK.x):
		var from := maxf(i * BLOCK.x, end)
		parts.append(Vector3(from, BLOCK.x + from - i * BLOCK.x, minf((i + 1) * BLOCK.x, full - end) - from))
	parts.append(Vector3(0, 0, end))
	parts.append(Vector3(full - end, BLOCK.x - end, end))
	if full >= BLOCK.x:
		parts.append(Vector3(snappedf((full - BLOCK.x) / 2.0, PIXEL), BLOCK.x * 2.0, BLOCK.x))
	for part in parts:
		var width := minf(part.z, shown - part.x)
		if width > 0.0:
			_paper.draw_texture_rect_region(art, Rect2(left + part.x, at.y, width, BLOCK.y), Rect2(part.y, 0, width, BLOCK.y))


## Only names the kinds whose blocks are on the scoreboard by now.
func _draw_legend(y: float) -> void:
	var legend := KINDS.keys().filter(func(kind: StringName) -> bool:
		return _rows.any(func(row: Dictionary) -> bool:
			return row.blocks.any(func(block: Dictionary) -> bool:
				return block.kind == kind and block.at <= _time)))
	if legend.is_empty():
		return
	var widths := legend.map(func(kind: StringName) -> float:
		return BLOCK.x + 9.0 + TEXT_FONT.get_string_size(KINDS[kind].label, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x)
	var gap := 36.0
	var x: float = (_paper.size.x - widths.reduce(func(sum: float, w: float) -> float: return sum + w) - gap * (widths.size() - 1)) / 2.0
	for i in legend.size():
		_draw_block(legend[i], 1, Vector2(x, y).snappedf(PIXEL), BLOCK.x, 1.0)
		_paper.draw_string(TEXT_FONT, Vector2(x + BLOCK.x + 9.0, y + 26.0), KINDS[legend[i]].label, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, INK)
		x += widths[i] + gap
