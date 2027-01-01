extends ArcadeGame
## Sir Square: a square knight runs to the beat by himself, and jumps over whatever is in the way. Hitting anything starts the level over.

const GAME := "sir_square_2" ## Another name whenever the level changes, as old results would not mean the same.
const TILE := 16.0
const GROUND := 140.0 ## Pixels from the top.
const AHEAD := 5.0 ## Tiles from the left of the screen to him.
const AGAIN_AFTER := 0.7
const TURN := PI / SirSquareRun.BEAT ## Half a turn a jump.
## From docs/VISION.md.
const INK := Color("17110f")
const GOLD := Color("ffd959")
const CREAM := Color("ded1b8")
const RED := Color("b02a22")
const GREEN := Color("43902d")
const WOOD := Color("654c3c")
const WOOD_DARK := Color("3a2a24")
const WOOD_LIGHT := Color("b09371")
const STEEL := Color("656a70")
## What is behind him, from which beat on: sky, castle.
const SKIES: Array[Array] = [[0, Color("25272c"), Color("16161a")], [16, Color("3a2a24"), Color("271c19")],
	[48, Color("383b41"), Color("25272c")], [64, Color("5c4233"), Color("3a2a24")], [96, Color("25272c"), Color("16161a")],
	[108, Color("3a2a24"), Color("17110f")], [124, Color("561511"), Color("2f0b09")], [156, Color("383b41"), Color("16161a")],
	[172, Color("6c1a15"), Color("36100d")], [204, Color("25272c"), Color("16161a")]]

var _run: SirSquareRun
var _attempt := 0
var _best := ArcadeGame.best(GAME)
var _owed := 0.0 ## Seconds that haven't been run yet.
var _pressed := false
var _angle := 0.0
var _over := 0.0 ## Seconds since he died or won.
var _song: AudioStreamPlayer


func _ready() -> void:
	button_label = "Jump (Space)"
	if _best >= 100: # From before there was an achievement for it.
		achieved.emit(&"beat_sir_square")
	_start()


func set_paused(paused: bool) -> void:
	super(paused)
	if is_instance_valid(_song):
		_song.stream_paused = paused


func _start() -> void:
	_attempt += 1
	Stats.add(Stats.MISC, {"sir_square.plays": 1})
	_run = SirSquareRun.new()
	_owed = 0.0
	_over = 0.0
	_angle = 0.0
	_pressed = false
	message = ""
	_hush()
	_song = Sfx.loop(&"sir_square_song", self)


func _hush() -> void:
	if is_instance_valid(_song):
		_song.queue_free()
	_song = null


func _process(delta: float) -> void:
	var pressed := Input.is_action_just_pressed(&"jump") or Input.is_action_just_pressed(&"fire")
	if _run.dead or _run.won:
		_over += delta
		if _run.dead and _over >= AGAIN_AFTER or _run.won and _over >= AGAIN_AFTER and pressed:
			_start()
	else:
		_play(delta, pressed)
	status = "Attempt %d      %d%%      Best %d%%" % [_attempt, _percent(), _best]
	queue_redraw()


func _play(delta: float, pressed: bool) -> void:
	_pressed = _pressed or pressed
	var holding := Input.is_action_pressed(&"jump") or Input.is_action_pressed(&"fire")
	_owed += minf(delta, 0.1)
	while _owed >= SirSquareRun.STEP:
		_owed -= SirSquareRun.STEP
		_run.step(holding or _pressed)
		_pressed = false
		_angle = snappedf(_angle, PI / 2.0) if _run.grounded else _angle + TURN * SirSquareRun.STEP
	if delta > 0.1 and _song: # The song went on through the hitch.
		_song.seek(_run.time)
	if _run.dead:
		_hush()
		Sfx.play_flat(&"arcade_crash")
	elif _run.won:
		message = "You made it!\nSpace to play again"
		Stats.add(Stats.MISC, {"sir_square.wins": 1})
	if _run.dead or _run.won:
		_save()


## Also when the match starts in the middle of it.
func _exit_tree() -> void:
	_save()


func _save() -> void:
	if _run.won:
		achieved.emit(&"beat_sir_square")
	if _percent() > _best:
		_best = _percent()
		ArcadeGame.save_best(GAME, _best)


func _percent() -> int:
	return 100 if _run.won else int(_done() * 100.0)


func _done() -> float:
	return minf(_run.time / (SirSquareRun.FINISH * SirSquareRun.BEAT), 1.0)


# --- Pictures --------------------------------------------------------------

func _at(x: float, y: float) -> Vector2:
	return Vector2(roundf((x - _run.x + AHEAD) * TILE), roundf(GROUND - y * TILE))


func _seen(from: float, to: float) -> bool:
	return to > _run.x - AHEAD - 1.0 and from < _run.x + SIZE.x / TILE


func _draw() -> void:
	var beat := _run.time / SirSquareRun.BEAT
	var sky: Array = SKIES[0]
	for other in SKIES:
		if beat >= other[0]:
			sky = other
	var pulse := (1.0 - fposmod(beat, 1.0)) * 0.12 if beat >= 16.0 else 0.0
	draw_rect(Rect2(Vector2.ZERO, SIZE), sky[1].lightened(pulse))
	_draw_castle(sky[2])
	_draw_ground()
	for block in _run.blocks:
		if _seen(block.position.x, block.end.x):
			_draw_block(block)
	for pad in _run.pads:
		var corner := _at(pad.x, pad.y)
		draw_rect(Rect2(corner + Vector2(0, -5), Vector2(16, 5)), INK)
		draw_rect(Rect2(corner + Vector2(1, -4), Vector2(14, 3)), GREEN.lightened(0.3))
	for spike in _run.spikes:
		if _seen(spike.x, spike.x + 1.0):
			var corner := _at(spike.x, spike.y)
			draw_colored_polygon([corner, corner + Vector2(8, -16), corner + Vector2(16, 0)], INK)
			draw_colored_polygon([corner + Vector2(3, -1), corner + Vector2(8, -12), corner + Vector2(13, -1)], CREAM)
	_draw_gate()
	if _run.dead:
		_draw_pieces()
	else:
		_draw_knight()
	draw_rect(Rect2(60, 20, 200, 4), INK)
	draw_rect(Rect2(61, 21, 198.0 * _done(), 2), GOLD)


## Towers far away, which go by more slowly.
func _draw_castle(color: Color) -> void:
	var shift := _run.x * TILE * 0.2
	for i in range(floori(shift / 48.0), floori((shift + SIZE.x) / 48.0) + 1):
		var high := 40.0 + posmod(i * 37, 50)
		var left := roundf(i * 48.0 - shift)
		draw_rect(Rect2(left, GROUND - high, 34, high), color)
		draw_rect(Rect2(left + 34, GROUND - 26, 14, 26), color)
		for tooth in 3:
			draw_rect(Rect2(left + tooth * 13, GROUND - high - 6, 8, 6), color)


func _draw_ground() -> void:
	draw_rect(Rect2(0, GROUND, SIZE.x, SIZE.y - GROUND), WOOD_DARK)
	for i in range(floori(_run.x - AHEAD), ceili(_run.x + SIZE.x / TILE)):
		if posmod(i, 2) == 0:
			draw_rect(Rect2(_at(i, 0) + Vector2(0, 2), Vector2(1, SIZE.y)), INK)
	draw_rect(Rect2(0, GROUND, SIZE.x, 2), WOOD_LIGHT)
	for pit in _run.lava:
		if _seen(pit.x, pit.y):
			var from := _at(pit.x, 0)
			var wide := (pit.y - pit.x) * TILE
			draw_rect(Rect2(from, Vector2(wide, SIZE.y - GROUND)), INK)
			draw_rect(Rect2(from + Vector2(0, 8), Vector2(wide, SIZE.y)), RED)
			for i in int(wide / 8.0):
				draw_rect(Rect2(from + Vector2(i * 8, 7 + (i + int(_run.time * 6.0)) % 2), Vector2(8, 2)), GOLD)


func _draw_block(block: Rect2) -> void:
	var box := Rect2(_at(block.position.x, block.end.y), block.size * TILE)
	draw_rect(box, INK)
	draw_rect(box.grow(-1), WOOD)
	for i in range(1, int(block.size.x)):
		draw_rect(Rect2(box.position + Vector2(i * TILE, 1), Vector2(1, box.size.y - 2)), WOOD_DARK)
	draw_rect(Rect2(box.position + Vector2(1, 1), Vector2(box.size.x - 2, 2)), WOOD_LIGHT)


func _draw_gate() -> void:
	var finish := SirSquareRun.tile_at(SirSquareRun.FINISH)
	if not _seen(finish, finish + 20.0):
		return
	var foot := _at(finish + 1.0, 0)
	draw_rect(Rect2(foot + Vector2(0, -96), Vector2(400, 96)), STEEL)
	for i in 20:
		draw_rect(Rect2(foot + Vector2(i * 16, -104), Vector2(9, 8)), STEEL)
	draw_rect(Rect2(foot + Vector2(0, -40), Vector2(32, 40)), INK)
	draw_rect(Rect2(foot + Vector2(8, -84), Vector2(16, 28)), RED)


func _draw_knight() -> void:
	draw_set_transform(_at(_run.x + 0.5, _run.y + 0.5), _angle)
	draw_rect(Rect2(-8, -8, 16, 16), INK)
	draw_rect(Rect2(-7, -7, 14, 14), GOLD)
	draw_rect(Rect2(-7, -7, 14, 2), RED)
	draw_rect(Rect2(-3, -3, 10, 4), INK) # The slit of his helmet.
	draw_rect(Rect2(0, -2, 2, 2), CREAM)
	draw_rect(Rect2(4, -2, 2, 2), CREAM)
	for i in 3:
		draw_rect(Rect2(-1 + i * 3, 3, 1, 3), INK)
	draw_set_transform(Vector2.ZERO)


func _draw_pieces() -> void:
	var middle := _at(_run.x + 0.5, _run.y + 0.5)
	for i in 12:
		var way := Vector2.from_angle(i * TAU / 12.0) * (30.0 + i * 7 % 5 * 12.0)
		var at := middle + way * _over * 2.0 + Vector2(0, 120.0 * _over * _over)
		draw_rect(Rect2(at.round(), Vector2(4, 4) if i % 2 else Vector2(3, 3)), [GOLD, RED, CREAM][i % 3])
