class_name SirSquareRun
extends RefCounted
## One attempt at Sir Square's level: the rules and the level, without pictures or sound. Lengths are in tiles, y is up from the ground.
## It runs at a fixed step, and a set number of tiles passes in each beat of the song, so obstacles are placed by beat. A jump lasts one beat.

const BEAT := 60.0 / 140.0 ## Seconds. The song in tools/build_sounds.py has the same tempo.
const STEP := 1.0 / 240.0
const JUMP_HEIGHT := 2.2
const GRAVITY := 8.0 * JUMP_HEIGHT / (BEAT * BEAT)
const JUMP := GRAVITY * BEAT / 2.0
const BOUNCE := JUMP * 1.5 ## Off a pad, in the air for a beat and a half.
const SNAP := 0.3 ## How far below an edge still counts as landing on it.
const HARD := 108 ## The beat the second half starts on. From there five tiles pass in a beat.
const FINISH := 216.0 ## The beat of the song's last chord.

## The beats to jump on to get through. The level can be passed by these alone, and tests check that.
const CUES: Array[float] = [8, 12, 14, 16, 18, 20, 22, 24, 25, 26, 30, 32, 34, 35, 36, 38, 39, 40, 41, 42, 44, 46,
	56, 60, 62, 64, 66, 68, 69, 70, 72, 73, 74, 75, 76, 78, 79, 81, 84, 86, 87, 92, 94, 96, 97, 98, 99, 102, 104,
	110, 111, 113, 115, 116, 119, 121, 122,
	124, 125, 126.5, 128, 129, 130.5, 132, 135, 136, 137, 138, 139, 140, 141, 142.5, 143.5, 146, 147, 148, 149.5, 151, 152.5, 154,
	163, 164, 165.5, 169,
	173, 174, 175, 176.5, 178, 179, 180.5, 181.5, 184.5, 186, 187, 188, 189.5, 190.5, 191.5, 192.5, 194, 196.5, 197.5, 198.5, 200, 201, 202.5,
	204, 205, 206, 207, 208.5, 210, 211, 212.5]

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
var _passed := 0 ## How many spikes are behind him.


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
	_build_hard_half()
	spikes.sort()


## Three spikes in a row leave under a tenth of a second to jump in. The jumps off the beat, and the gates, are for those who just hold the button.
func _build_hard_half() -> void:
	for beat: float in [115, 116, 126.5, 163, 212.5]:
		_row(beat, 1)
	for beat: float in [110, 111, 121, 122, 129, 130.5, 152.5, 180.5]:
		_row(beat, 2)
	for beat: float in [113, 119, 124, 125, 128, 132, 135, 146, 147, 148, 149.5, 151, 154, 164, 165.5, 173, 174, 175, 176.5, 178, 179, 181.5, 184.5,
			196.5, 197.5, 198.5, 200, 201, 202.5, 204, 205, 206, 207, 208.5, 210, 211]:
		_row(beat, 3)
	_gate(117.35, 118.9)
	_gate(133.35, 134.9)
	_gate(182.85, 184.4)
	# Pillars over lava, each just big enough.
	_lava(136.4, 144.5)
	for pillar: Array in [[137, 1], [138, 2], [139, 3], [140, 3], [141, 3]]:
		_pillar(pillar[0] - 0.1, pillar[0] + 0.2, pillar[1])
	_pillar(142.0, 142.7, 2)
	_pillar(143.4, 143.7, 2)
	# From pad to pad, over pillars with spikes.
	_lava(157.4, 161.2)
	for beat: float in [157, 158.5, 160]:
		pads.append(Vector2(tile_at(beat) + 0.8, 0))
		if beat > 157:
			blocks.append(Rect2(tile_at(beat) - 0.5, -0.5, 2.5, 0.5))
		blocks.append(Rect2(tile_at(beat + 0.75), -3, 1, 5))
		spikes.append(Vector2(tile_at(beat + 0.75), 2))
	pads.append(Vector2(tile_at(167) + 0.8, 0))
	_lava(167.4, 171.0)
	_slab(tile_at(168), 15, 3)
	for i in 2:
		spikes.append(Vector2(tile_at(169) + 2 + i, 3))
	# Pillars up and down.
	_lava(186.4, 194.9)
	for pillar: Array in [[187, 1], [188, 2], [190.5, 2], [191.5, 3], [192.5, 3]]:
		_pillar(pillar[0] - 0.1, pillar[0] + 0.2, pillar[1])
	_pillar(189.0, 189.7, 1)
	_pillar(193.5, 194.2, 2)


## How many tiles he has run by a beat.
static func tile_at(beat: float) -> float:
	return beat * 4.0 + maxf(beat - HARD, 0.0)


## Goes on by one STEP.
func step(holding: bool) -> void:
	if dead or won:
		return
	if grounded and holding:
		speed_up = JUMP
	time += STEP
	x = tile_at(time / BEAT)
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
	while _passed < spikes.size() and spikes[_passed].x + 1.0 < x:
		_passed += 1
	for i in range(_passed, spikes.size()): # Kinder than they look.
		var spike := spikes[i]
		if spike.x > x + 1.0:
			break
		if x + 0.9 > spike.x + 0.3 and x + 0.1 < spike.x + 0.7 and y < spike.y + 0.6 and y + 1.0 > spike.y:
			dead = true
	won = not dead and time >= FINISH * BEAT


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


# --- For the second half, where a jump is five tiles ---

## Spikes side by side, in the middle of a jump on this beat.
func _row(beat: float, count: int) -> void:
	for i in count:
		spikes.append(Vector2(tile_at(beat) + 2.5 + i - (count - 1) / 2.0, 0))


func _lava(from: float, to: float) -> void:
	lava.append(Vector2(tile_at(from), tile_at(to)))


func _pillar(from: float, to: float, top: float) -> void:
	blocks.append(Rect2(tile_at(from), -3, tile_at(to) - tile_at(from), top + 3))


## Something low to run under, without jumping.
func _gate(from: float, to: float) -> void:
	blocks.append(Rect2(tile_at(from), 1.5, tile_at(to) - tile_at(from), 8))
