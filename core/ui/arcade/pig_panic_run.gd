class_name PigPanicRun
extends RefCounted
## One attempt at Pig Panic: the rules, without pictures, sound or keys. Lengths are in the game's pixels, times in seconds.
## The pig fights by itself: the player only moves it, and picks an upgrade whenever it reaches a new level.

enum Kind { RAT, KING_RAT, SKELETON }

const STEP := 1.0 / 60.0
const PEN := Rect2(0, 0, 520, 340)
const PIG_SPEED := 62.0
const PIG_RADIUS := 6.0
const MOST_ENEMIES := 140
const HURT_PAUSE := 0.45 ## Seconds after a bite before the next one counts.
const CARROT_CHANCE := 0.015
const CARROT_HEAL := 20.0
const SKELETONS_FROM := 60.0
const KING_EVERY := 45.0
const PACK_EVERY := 30.0
const MOST_LEVELS := 5 ## Of each upgrade.
const CHOICES := 3

## health, speed, bite, radius, and what it is worth in acorns.
const ENEMIES: Dictionary[Kind, Dictionary] = {
	Kind.RAT: {health = 7.0, speed = 33.0, bite = 7.0, radius = 5.0, worth = 1},
	Kind.KING_RAT: {health = 90.0, speed = 27.0, bite = 16.0, radius = 9.0, worth = 12},
	Kind.SKELETON: {health = 26.0, speed = 24.0, bite = 13.0, radius = 6.0, worth = 3},
}
const UPGRADES: Dictionary[StringName, Dictionary] = {
	mud = {name = "Mud Balls", text = "One more ball"},
	oink = {name = "Big Oink", text = "Shoves them off"},
	apples = {name = "Apples", text = "Circle the pig"},
	stink = {name = "Stink", text = "Burns in its trail"},
	trotters = {name = "Trotters", text = "Runs faster"},
	hide = {name = "Thick Hide", text = "More health"},
	snout = {name = "Snout", text = "Sniffs further"},
	temper = {name = "Temper", text = "Hits harder"},
}
const SLOPS := &"slops" ## Offered once there is nothing left to upgrade.


class Enemy:
	var kind: Kind
	var at: Vector2
	var health: float
	var push := Vector2.ZERO
	var flash := 0.0 ## Seconds it still shows that it was hit.
	var apple_wait := 0.0
	var facing := 1.0


class Ball:
	var at: Vector2
	var speed: Vector2
	var left := 1.2


var rng := RandomNumberGenerator.new()
var time := 0.0
var dead := false
var pig := PEN.get_center()
var facing := 1.0
var moving := false
var health := 100.0
var max_health := 100.0
var hurt := 0.0 ## Seconds until it can be bitten again.
var level := 1
var acorns := 0
var squashed := 0
var killer := Kind.RAT
var levels: Dictionary[StringName, int] = {mud = 1}
var offers: Array[StringName] = [] ## What there is to choose from now. Everything waits until choose().
var enemies: Array[Enemy] = []
var balls: Array[Ball] = []
var puddles: Array[Vector3] = [] ## x, y and how long it stays.
var drops: Array[Vector3] = [] ## x, y and its worth, 0 for a carrot.
var spin := 0.0 ## Where the apples are, in radians.
var oink_age := INF ## Seconds since the last one.
var events: Array[StringName] = [] ## What there was to hear. Emptied by whoever plays it.

var _next_enemy := 1.0
var _next_ball := 0.6
var _next_puddle := 0.0


func level_of(upgrade: StringName) -> int:
	return levels.get(upgrade, 0)


func acorns_needed() -> int:
	return 1 + level * 4


func oink_radius() -> float:
	return 32.0 + 7.0 * level_of(&"oink")


func apple_at(i: int) -> Vector2:
	return pig + Vector2.from_angle(spin + i * TAU / level_of(&"apples")) * 30.0


## Goes on by one STEP. `way` is where to run, no longer than 1.
func step(way: Vector2) -> void:
	if dead or offers:
		return
	var before := time
	time += STEP
	moving = way.length() > 0.1
	if absf(way.x) > 0.1:
		facing = signf(way.x)
	pig += way * PIG_SPEED * (1.0 + 0.09 * level_of(&"trotters")) * STEP
	pig = pig.clamp(PEN.position + Vector2.ONE * PIG_RADIUS, PEN.end - Vector2.ONE * PIG_RADIUS)
	hurt -= STEP
	_send_enemies(before)
	_move_enemies()
	_fight()
	_bury()
	_pick_up()


func choose(index: int) -> void:
	var upgrade := offers[index]
	offers = []
	if upgrade == SLOPS:
		health = minf(health + 40.0, max_health)
		return
	levels[upgrade] = level_of(upgrade) + 1
	if upgrade == &"hide":
		max_health += 20.0
		health = minf(health + 35.0, max_health)


# --- Enemies ---------------------------------------------------------------

func _send_enemies(before: float) -> void:
	_next_enemy -= STEP
	if _next_enemy <= 0.0:
		_next_enemy += 1.0 / (0.75 + time / 38.0)
		_send(_pick_kind(), _edge(rng.randi() % 4))
	if fposmod(before, PACK_EVERY) > fposmod(time, PACK_EVERY): # All from one side.
		var side := rng.randi() % 4
		for i in 4 + int(time / 14.0):
			_send(_pick_kind(), _edge(side))
	if fposmod(before + 5.0, KING_EVERY) > fposmod(time + 5.0, KING_EVERY):
		for i in 1 + int(time / 150.0):
			_send(Kind.KING_RAT, _edge(rng.randi() % 4))
		events.append(&"king")
	if before < SKELETONS_FROM and time >= SKELETONS_FROM:
		for side in 4:
			for i in 2:
				_send(Kind.SKELETON, _edge(side))
		events.append(&"skeletons")


func _pick_kind() -> Kind:
	return Kind.SKELETON if rng.randf() < clampf((time - SKELETONS_FROM) / 240.0 + 0.12, 0.0, 0.65) and time >= SKELETONS_FROM else Kind.RAT


func _edge(side: int) -> Vector2:
	var along := rng.randf()
	match side:
		0: return Vector2(PEN.size.x * along, -8)
		1: return Vector2(PEN.size.x * along, PEN.size.y + 8)
		2: return Vector2(-8, PEN.size.y * along)
	return Vector2(PEN.size.x + 8, PEN.size.y * along)


func _send(kind: Kind, at: Vector2) -> void:
	if enemies.size() >= MOST_ENEMIES:
		return
	var enemy := Enemy.new()
	enemy.kind = kind
	enemy.at = at
	enemy.health = ENEMIES[kind].health * (1.0 + maxf(time - 30.0, 0.0) / 130.0)
	enemies.append(enemy)


func _move_enemies() -> void:
	var faster := 1.0 + minf(time / 500.0, 0.6)
	var spots: Dictionary[Vector2i, Enemy] = {} # One of them in each square, to keep the others off.
	for enemy in enemies:
		var stats: Dictionary = ENEMIES[enemy.kind]
		var to_pig := pig - enemy.at
		var gap := to_pig.length()
		if absf(to_pig.x) > 2.0:
			enemy.facing = signf(to_pig.x)
		enemy.at += (to_pig / maxf(gap, 0.01) * stats.speed * faster + enemy.push) * STEP
		enemy.push = enemy.push.move_toward(Vector2.ZERO, 400.0 * STEP)
		enemy.flash -= STEP
		enemy.apple_wait -= STEP
		var spot := Vector2i((enemy.at / 9.0).floor())
		var other: Enemy = spots.get(spot)
		if other:
			var apart := enemy.at - other.at
			enemy.at += (apart.normalized() if apart.length() > 0.1 else Vector2.from_angle(rng.randf() * TAU)) * 40.0 * STEP
		else:
			spots[spot] = enemy
		if hurt <= 0.0 and gap < stats.radius + PIG_RADIUS - 1.0:
			hurt = HURT_PAUSE
			health -= stats.bite
			events.append(&"bite")
			if health <= 0.0:
				health = 0.0
				dead = true
				killer = enemy.kind


# --- The pig's weapons -----------------------------------------------------

func _hit(enemy: Enemy, damage: float, push: Vector2) -> void:
	enemy.health -= damage * (1.0 + 0.2 * level_of(&"temper"))
	enemy.flash = 0.1
	enemy.push = push * (0.3 if enemy.kind == Kind.KING_RAT else 1.0)


func _fight() -> void:
	_next_ball -= STEP
	if _next_ball <= 0.0 and enemies:
		_next_ball = 0.75
		_throw_mud()
	for ball in balls:
		ball.at += ball.speed * STEP
		ball.left -= STEP
		for enemy in enemies:
			if enemy.health > 0.0 and enemy.at.distance_squared_to(ball.at) < pow(ENEMIES[enemy.kind].radius + 4.0, 2.0):
				_hit(enemy, 7.0, ball.speed * 0.4)
				ball.left = 0.0
				break
	balls = balls.filter(func(ball: Ball) -> bool: return ball.left > 0.0)

	oink_age += STEP
	if level_of(&"oink") > 0 and oink_age >= 2.6 - 0.15 * level_of(&"oink"):
		oink_age = 0.0
		events.append(&"oink")
		for enemy in enemies:
			var away := enemy.at - pig
			if away.length() < oink_radius():
				_hit(enemy, 3.0 + 3.0 * level_of(&"oink"), away.normalized() * 130.0)

	spin += 3.2 * STEP
	for i in level_of(&"apples"):
		var apple := apple_at(i)
		for enemy in enemies:
			if enemy.apple_wait <= 0.0 and enemy.at.distance_squared_to(apple) < pow(ENEMIES[enemy.kind].radius + 4.0, 2.0):
				_hit(enemy, 8.0, (enemy.at - pig).normalized() * 60.0)
				enemy.apple_wait = 0.4

	var stink := level_of(&"stink")
	_next_puddle -= STEP
	if stink > 0 and _next_puddle <= 0.0:
		_next_puddle = 0.3
		puddles.append(Vector3(pig.x, pig.y + 3.0, 1.0 + 0.5 * stink))
	for i in puddles.size():
		puddles[i].z -= STEP
	puddles = puddles.filter(func(puddle: Vector3) -> bool: return puddle.z > 0.0)
	if stink > 0:
		for enemy in enemies:
			for puddle in puddles:
				if absf(enemy.at.x - puddle.x) < 10.0 and absf(enemy.at.y - puddle.y) < 7.0:
					enemy.health -= (7.0 + 3.0 * stink) * (1.0 + 0.2 * level_of(&"temper")) * STEP # No flash, as it goes on all the time.
					break


## At the nearest ones, one each.
func _throw_mud() -> void:
	var near := enemies.filter(func(enemy: Enemy) -> bool: return enemy.at.distance_to(pig) < 130.0)
	near.sort_custom(func(a: Enemy, b: Enemy) -> bool: return a.at.distance_squared_to(pig) < b.at.distance_squared_to(pig))
	for i in mini(level_of(&"mud"), near.size()):
		var ball := Ball.new()
		ball.at = pig
		ball.speed = (near[i].at - pig).normalized() * 170.0
		balls.append(ball)
	if near:
		events.append(&"throw")


func _bury() -> void:
	for enemy in enemies:
		if enemy.health <= 0.0:
			squashed += 1
			events.append(&"bones" if enemy.kind == Kind.SKELETON else &"rat")
			var at := enemy.at.clamp(PEN.position + Vector2.ONE * 6.0, PEN.end - Vector2.ONE * 6.0)
			drops.append(Vector3(at.x, at.y, ENEMIES[enemy.kind].worth))
			if rng.randf() < CARROT_CHANCE or enemy.kind == Kind.KING_RAT:
				drops.append(Vector3(at.x + 6.0, at.y, 0))
	enemies = enemies.filter(func(enemy: Enemy) -> bool: return enemy.health > 0.0)


func _pick_up() -> void:
	var reach := 22.0 + 12.0 * level_of(&"snout")
	var left: Array[Vector3] = []
	for drop in drops:
		var gap := pig - Vector2(drop.x, drop.y)
		if gap.length() < 8.0:
			if drop.z > 0.0:
				acorns += int(drop.z)
				events.append(&"acorn")
			else:
				health = minf(health + CARROT_HEAL, max_health)
				events.append(&"carrot")
			continue
		if gap.length() < reach:
			var pull := gap.normalized() * 150.0 * STEP
			drop += Vector3(pull.x, pull.y, 0)
		left.append(drop)
	drops = left
	if acorns >= acorns_needed() and not dead:
		acorns -= acorns_needed()
		level += 1
		_offer()
		events.append(&"level")


func _offer() -> void:
	var open: Array[StringName] = []
	for upgrade in UPGRADES:
		if level_of(upgrade) < MOST_LEVELS:
			open.append(upgrade)
	for i in mini(CHOICES, open.size()):
		offers.append(open.pop_at(rng.randi() % open.size()))
	if offers.is_empty():
		offers.append(SLOPS)
