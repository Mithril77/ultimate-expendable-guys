class_name TrickCombo
extends RefCounted
## Adds up the tricks that one racer does on a skateboard without touching the ground in between. Landing them makes them
## count, and falling off loses them. Only the server uses this. It never looks at a clock, because a host who drops frames
## plays in slow motion: gravity tells how long someone was in the air.

const GRAB_POINTS := 50 ## For holding the board without half a turn,
const GRAB_TIME := 0.4 ## at least this long.
const FLIP_POINTS := 100
const TURN_POINTS := 100 ## For half a turn. Every further half adds this much more than the one before: 100, 300, 600, 1000.
const BIG_AIR := 0.9 ## Seconds. A jump on the flat with straight legs takes 0.77.
const AIR_POINTS := 100.0 ## Per second of a big air.
const GRIND_POINTS := 50
const GRIND_METRE := 10.0
const SHORTEST_GRIND := 1.0 ## Metres.
const HOP := 0.25 ## Back on an edge within this many seconds is still the same grind.
const MOST_TIMES := 5 ## Every jump or grind with a trick in it makes the whole combo count once more, up to this.

var _tricks: Array[Array] = [] ## [name, points]
var _times := 0
var _was := 0
var _air := 0.0
var _held := 0.0
var _spun := 0.0
var _flipped := false
var _slid := 0.0
var _speed := Vector3.ZERO ## As they were last time,
var _at := Vector3.ZERO ## and where.


## Call after every tick with Player.skate, 0 for someone who is off their board or knocked out, Player.skate_spun, the velocity and the position.
## Returns {points, text} when a combo is landed, and otherwise nothing.
func follow(skate: int, spun: float, velocity: Vector3, at: Vector3) -> Dictionary:
	var landed := {}
	if skate == 0:
		_forget()
	elif skate & Skating.GRIND:
		if _air > 0.0:
			if _air >= HOP:
				_end_grind()
			_end_jump()
		if _was & Skating.GRIND:
			_slid += at.distance_to(_at)
	elif skate & Skating.AIR:
		var seconds := maxf(_speed.y - velocity.y, 0.0) / Skating.GRAVITY
		if _was & Skating.AIR == 0:
			_flipped = maxf(_speed.y, velocity.y) > Skating.JUMP_SPEED * 1.15 # As in skate_pose.gd.
		_air += seconds
		_spun = spun
		if skate & Skating.GRAB:
			_held += seconds
	elif _was != 0:
		landed = land()
	_was = skate
	_speed = velocity
	_at = at
	return landed


## Everything since they last touched the ground, as if they landed now.
func land() -> Dictionary:
	_end_grind()
	_end_jump()
	var sum := 0
	var names := PackedStringArray()
	for trick in _tricks:
		sum += trick[1]
		names.append(trick[0])
	var times := mini(_times, MOST_TIMES)
	_forget()
	return {} if sum == 0 else {points = sum * times, text = " + ".join(names) + ("  x%d" % times if times > 1 else "")}


func _end_grind() -> void:
	if _slid >= SHORTEST_GRIND:
		_tricks.append(["Grind", GRIND_POINTS + _tens(_slid * GRIND_METRE)])
		_times += 1
	_slid = 0.0


func _end_jump() -> void:
	var before := _tricks.size()
	var halves := floori((absf(_spun) + Skating.LANDING_SLACK) / PI)
	if halves > 0:
		_tricks.append(["%d Spin" % (halves * 180), TURN_POINTS * halves * (halves + 1) / 2])
	elif _held >= GRAB_TIME:
		_tricks.append(["Grab", GRAB_POINTS])
	if _flipped and _air >= HOP:
		_tricks.append(["Kickflip", FLIP_POINTS])
	if _air >= BIG_AIR:
		_tricks.append(["Big Air", _tens(_air * AIR_POINTS)])
	_times += int(_tricks.size() > before)
	_air = 0.0
	_held = 0.0
	_spun = 0.0
	_flipped = false


static func _tens(points: float) -> int:
	return floori(points / 10.0 + 0.01) * 10


func _forget() -> void:
	_tricks.clear()
	_times = 0
	_air = 0.0
	_held = 0.0
	_spun = 0.0
	_flipped = false
	_slid = 0.0
	_was = 0
