class_name SirSquareRun
extends RefCounted
## One attempt at Sir Square's level: the rules and the level, without pictures or sound. Lengths are in tiles, y is up from the ground.
## It runs at a fixed step, and four tiles pass in each beat of the song, so obstacles are placed by beat. A jump lasts one beat.

const BEAT := 60.0 / 140.0 ## Seconds. The song in tools/build_sounds.py has the same tempo.
const SPEED := 4.0 / BEAT
const STEP := 1.0 / 240.0
const JUMP_HEIGHT := 2.2
const GRAVITY := 8.0 * JUMP_HEIGHT / (BEAT * BEAT)
const JUMP := GRAVITY * BEAT / 2.0
const BOUNCE := JUMP * 1.5 ## Off a pad, in the air for a beat and a half.
const SNAP := 0.3 ## How far below an edge still counts as landing on it.
const FINISH := 432.0 ## Beat 108, on the song's last chord.

## The beats to jump on to get through. The level can be passed by these alone, and tests check that.
const CUES: Array[float] = [8, 12, 14, 16, 18, 20, 22, 24, 25, 26, 30, 32, 34, 35, 36, 38, 39, 40, 41, 42, 44, 46,
	56, 60, 62, 64, 66, 68, 69, 70, 72, 73, 74, 75, 76, 78, 79, 81, 84, 86, 87, 92, 94, 96, 97, 98, 99, 102, 104]

var x := 0.0 ## Sir Square's left side. He is one tile big.
var y := 0.0
var speed_up := 0.0
var grounded := true
var dead := false
var won := false
var time := 0.0

var spikes: Array[Vector2] = [] ## The left bottom corner of each.
var blocks: Array[Rect2] = [] ## position.y is the bottom.
var lava: Array[Vector2] = [] ## From and to.
var pads: Array[Vector2] = []


func _init() -> void:
	for beat: int in [8, 12, 14, 16, 18, 22, 30, 34, 35, 36, 46, 60, 62, 68, 69, 70, 86, 87, 94, 96, 97, 98, 99, 104]:
		_spike(beat)
	for beat: int in [20, 32, 44, 64, 66, 84, 92, 102]:
		_two_spikes(beat)
	# Steps up, and stepping stones over lava.
	_stairs(24, 7)
	lava.append(Vector2(154, 171))
	for beat: int in [38, 39, 40, 41]:
		_slab(beat * 4 + 3, 3, 1)
	# The quiet part: two pads, each up to a high ledge.
	_pad(49, 6)
	_pad(54, 10)
	spikes.append(Vector2(226, 3))
	# Steps again, then down over lava.
	_stairs(72, 3)
	lava.append(Vector2(302, 327))
	_slab(303, 3, 3)
	_slab(307, 7, 2)
	_slab(315, 3, 2)
	_slab(319, 7, 1)
	_pad(88, 6)


## Goes on by one STEP.
func step(holding: bool) -> void:
	if dead or won:
		return
	if grounded and holding:
		speed_up = JUMP
	time += STEP
	x = time * SPEED
	speed_up -= GRAVITY * STEP
	y += speed_up * STEP
	grounded = false
	if y <= 0.0 and y > -SNAP and not lava.any(func(pit: Vector2) -> bool: return x >= pit.x and x + 1.0 <= pit.y):
		_land(0.0)
	elif y < -0.6:
		dead = true
	for block in blocks:
		if x + 1.0 <= block.position.x or x >= block.end.x or y >= block.end.y or y + 1.0 <= block.position.y:
			continue
		if speed_up <= 0.0 and y >= block.end.y - SNAP:
			_land(block.end.y)
		else:
			dead = true
	for pad in pads:
		if x + 0.8 >= pad.x and x <= pad.x + 0.8 and y < pad.y + 0.3 and y > pad.y - 0.5:
			speed_up = BOUNCE
			grounded = false
	for spike in spikes: # Kinder than they look.
		if x + 0.9 > spike.x + 0.3 and x + 0.1 < spike.x + 0.7 and y < spike.y + 0.6 and y + 1.0 > spike.y:
			dead = true
	won = not dead and x >= FINISH


func _land(height: float) -> void:
	y = height
	speed_up = 0.0
	grounded = true


func _spike(beat: int) -> void:
	spikes.append(Vector2(beat * 4 + 2, 0))


func _two_spikes(beat: int) -> void:
	spikes.append(Vector2(beat * 4 + 1.5, 0))
	spikes.append(Vector2(beat * 4 + 2.5, 0))


## Three steps up, to jump on a beat each. The last is `last` tiles long.
func _stairs(beat: int, last: float) -> void:
	for i in 3:
		var left := (beat + i) * 4 + 3
		blocks.append(Rect2(left, 0, last if i == 2 else 4.0, i + 1))


func _slab(left: float, wide: float, top: float) -> void:
	blocks.append(Rect2(left, top - 0.5, wide, 0.5))


## A pad that throws him over lava onto a ledge.
func _pad(beat: int, wide: float) -> void:
	pads.append(Vector2(beat * 4 + 0.8, 0))
	lava.append(Vector2(beat * 4 + 2, beat * 4 + 4 + wide))
	_slab(beat * 4 + 4, wide, 3)
