extends ArcadeGame
## Pig Panic: a pig in a pen full of rats, and later skeletons. It lasts as long as it can, and gets better at it on the way.

const GAME := "pig_panic"
const FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")
const AGAIN_AFTER := 1.0
const GOAL := 360.0 ## Seconds to last for the achievement.
const CARD := Vector2(92, 84)
const NOTICE := 2.5 ## Seconds that a warning stays.
const INK := Color("17110f")
const GOLD := Color("ffd959")
const CREAM := Color("ded1b8")
const RED := Color("b02a22")
const GREEN := Color("43902d")
const MUD := Color("4c3524")
const MUD_DARK := Color("3b281b")
const MUD_LIGHT := Color("5e432e")
const WOOD := Color("7d604a")
const WOOD_DARK := Color("4e3a30")
## The letters of the pictures below.
const INKS: Dictionary[String, Color] = {
	k = INK, p = Color("d3988b"), l = Color("e3b0a2"), d = Color("a5645c"), n = Color("824944"),
	r = Color("7e6d61"), s = Color("564941"), t = Color("b0756e"), e = Color("e0392f"), y = GOLD, w = CREAM, b = Color("d0c6ac"), g = Color("7d725b"),
	o = Color("43902d"), a = Color("b02a22"), c = Color("d9702a"), m = Color("70523a")}
## All look to the right. The last line of each is there for its second step.
const PICTURES: Dictionary[StringName, Array] = {
	pig = ["..........kk.kk.", "...kkkkkkkkpkpk.", "k.kllllllllpppk.", "kkklpppppppkpkpk", ".kppppppppppppnn", ".kpppppppppppdnn", ".kpppppppppppppk", ".kdpppppppppddk.",
		"..kdddddddddkk..", "..kdk.kdk.kdk...", "...kdk...kdk...."],
	rat = [".......kk...", "...kkkkrrkk.", "..krrrrrrrrk", ".ksrrrrrrerk", "tkssrrrrrrrt", "t.kkskkkskk.", ".t..k...k...", ".t.k.....k.."],
	king = ["...........y.y.y..", "...........yyyyy..", "....kkkkkkkkrrrkk.", "...krrrrrrrrrrrrk.", "..krrrrrrrrrrrerrk", "..krrrrrrrrrrrrrtt", "t.ksrrrrrrrrrrrwk.", "t.kssrrrrrrrsskk..",
		".tkksssssssssk....", "...kksk...ksk.....", "....ksk..ksk......"],
	skeleton = ["..kkkkkk..", ".kbbbbbbk.", ".kbbbbbbk.", ".kbekbekk.", ".kbbkkbbk.", "..kbkbbk..", "...kbbk...", ".kbbbbbbk.", "kbkgkkgkbk", "kbkkbbkkbk", "kwkgbbgkwk", "..kbkkbk..", "..kbkkbk..", "...kk.kbk."],
	apple = ["...ko..", ".kkkok.", "kaalaak", "kalaaak", "kaaaaak", ".kaaak.", "..kkk.."],
	acorn = [".kkk.", "kmmmk", "kyyyk", ".kyk.", "..k.."],
	sack = ["..kkk..", ".kyyyk.", "kylyyyk", "kyyyyyk", "kyyyyyk", ".kkkkk."],
	carrot = ["....o.o", "...kook", "..kccko", ".kccck.", "kccck..", "kkk...."],
	ball = [".kkk.", "kmlmk", "kmmmk", "kmmmk", ".kkk."],
	heart = [".kk.kk.", "kaakaak", "kalaaak", "kaaaaak", ".kaaak.", "..kak..", "...k..."],
	trotter = [".kkkk..", ".kppk..", ".kppk..", ".kpppk.", "kppppdk", "knnknnk", "kkkkkkk"],
	snout = [".kkkkkkk.", "kpppppppk", "kpnppp.pk", "kpnpppnpk", "kpnpppnpk", "kpppppppk", ".kkkkkkk."],
	temper = ["kk...kk", "krk.krk", ".kakak.", "..kak..", ".kakak.", "krk.krk", "kk...kk"],
	oink = ["..w....w.", "w..w....w", ".w.w.w..w", ".w.w.w..w", ".w.w.w..w", "w..w....w", "..w....w."],
	stink = ["..o...o..", ".o...o...", "..o...o..", "...o...o.", "..o...o..", ".kkkkkkk.", "kmmmmmmmk"],
}
const UPGRADE_PICTURES: Dictionary[StringName, StringName] = {mud = &"ball", oink = &"oink", apples = &"apple", stink = &"stink", trotters = &"trotter",
	hide = &"heart", snout = &"snout", temper = &"temper", slops = &"carrot"}
const SOUNDS: Dictionary[StringName, StringName] = {bite = &"pig_squeal", oink = &"pig_oink", rat = &"rat_death", bones = &"bones_fall", acorn = &"arcade_pick",
	carrot = &"arcade_pick", level = &"arcade_level", king = &"rat_squeak", skeletons = &"bones_rise"}
const QUIETER: Dictionary[StringName, float] = {rat = -14.0, bones = -12.0, acorn = -8.0, oink = -8.0, bite = -6.0} ## There are many of them.

static var _textures: Dictionary[StringName, Array] = {}

var _run: PigPanicRun
var _best := ArcadeGame.best(GAME)
var _owed := 0.0
var _chosen := 0
var _over := 0.0 ## Seconds since it ended, or since the upgrades were offered.
var _notice := ""
var _notice_left := 0.0
var _last_mouse := Vector2.ZERO
var _song: AudioStreamPlayer


func _ready() -> void:
	stick_label = "Move (WASD)"
	button_label = "Choose (Space)"
	if _best >= GOAL: # From before there was an achievement for it.
		achieved.emit(&"survive_pig_panic")
	if _textures.is_empty():
		for id in PICTURES:
			_textures[id] = _paint(PICTURES[id], id in [&"pig", &"rat", &"king", &"skeleton"])
	_start()


func set_paused(paused: bool) -> void:
	super(paused)
	if is_instance_valid(_song):
		_song.stream_paused = paused


func _start() -> void:
	_run = PigPanicRun.new()
	Stats.add(Stats.MISC, {"pig_panic.plays": 1})
	_owed = 0.0
	_over = 0.0
	_say("WASD to run!")
	message = ""
	if is_instance_valid(_song):
		_song.queue_free()
	_song = Sfx.loop(&"pig_panic_loop", self)


func _process(delta: float) -> void:
	var pressed := Input.is_action_just_pressed(&"jump") or Input.is_action_just_pressed(&"fire")
	if _run.dead:
		_over += delta
		if _over >= AGAIN_AFTER and pressed:
			_start()
	elif _run.offers:
		_over += delta
		_choose(pressed)
	else:
		_play(delta)
	status = "%s      Level %d      %d squashed      Best %s" % [clock(int(_run.time)), _run.level, _run.squashed, clock(_best)]
	queue_redraw()


func _play(delta: float) -> void:
	var way := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back")
	if way == Vector2.ZERO:
		way = Input.get_vector(&"ui_left", &"ui_right", &"ui_up", &"ui_down")
	_notice_left -= delta
	_owed += minf(delta, 0.1)
	var before := _run.time
	while _owed >= PigPanicRun.STEP:
		_owed -= PigPanicRun.STEP
		_run.step(way)
	if _run.time >= GOAL and before < GOAL:
		achieved.emit(&"survive_pig_panic")
		Stats.add(Stats.MISC, {"pig_panic.goals": 1})
	for event in _run.events:
		if event in SOUNDS:
			Sfx.play_flat(SOUNDS[event], QUIETER.get(event, 0.0))
		if event == &"king":
			_say("Here comes a King Rat!")
		elif event == &"skeletons":
			_say("The skeletons are up!")
	_run.events.clear()
	_over = 0.0
	if _run.offers:
		_chosen = 0
		_last_mouse = mouse()
	elif _run.dead:
		_end()


func _end() -> void:
	_song.queue_free()
	Sfx.play_flat(&"arcade_crash")
	var record := _save()
	Stats.add(Stats.MISC, {"pig_panic.squashed": _run.squashed})
	var by := "a skeleton" if _run.killer == PigPanicRun.Kind.SKELETON else "a King Rat" if _run.killer == PigPanicRun.Kind.KING_RAT else "the rats"
	message = "Eaten by %s!\nYou lasted %s%s\nSpace to play again" % [by, clock(int(_run.time)), ", a new best!" if record else ""]


## Also when the match starts in the middle of it.
func _exit_tree() -> void:
	if not _run.dead: # Or they were counted when it ended.
		Stats.add(Stats.MISC, {"pig_panic.squashed": _run.squashed})
	_save()


## Whether it is a new best.
func _save() -> bool:
	if int(_run.time) <= _best:
		return false
	_best = int(_run.time)
	ArcadeGame.save_best(GAME, _best)
	return true


func _say(text: String) -> void:
	_notice = text
	_notice_left = NOTICE


func _choose(pressed: bool) -> void:
	var count := _run.offers.size()
	if Input.is_action_just_pressed(&"move_left") or Input.is_action_just_pressed(&"ui_left"):
		_chosen = posmod(_chosen - 1, count)
	if Input.is_action_just_pressed(&"move_right") or Input.is_action_just_pressed(&"ui_right"):
		_chosen = posmod(_chosen + 1, count)
	var at := mouse()
	var clicked := Input.is_action_just_pressed(&"fire")
	var over_card := false
	for i in count:
		if _card(i).has_point(at):
			over_card = true
			if at != _last_mouse:
				_chosen = i
	_last_mouse = at
	if _over > 0.3 and pressed and (over_card or not clicked): # Not by accident, while still fleeing.
		_run.choose(_chosen)


func _card(i: int) -> Rect2:
	var count := _run.offers.size()
	var wide := count * CARD.x + (count - 1) * 8.0
	return Rect2(Vector2((SIZE.x - wide) / 2.0 + i * (CARD.x + 8.0), 62), CARD)


# --- Pictures --------------------------------------------------------------

## Each step in both directions: right, right, left, left.
static func _paint(rows: Array, walks: bool) -> Array:
	var found := []
	for flipped: bool in [false, true]:
		for step in 2:
			var high := rows.size() - (1 if walks else 0)
			var image := Image.create_empty(rows[0].length(), high, false, Image.FORMAT_RGBA8)
			for y in high:
				var row: String = rows[-1] if walks and step == 1 and y == high - 1 else rows[y]
				for x in row.length():
					if row[x] in INKS:
						image.set_pixel(x, y, INKS[row[x]])
			if flipped:
				image.flip_x()
			found.append(ImageTexture.create_from_image(image))
	return found


## With its feet at `at`.
func _stand(id: StringName, at: Vector2, look: float, step: int, color := Color.WHITE) -> void:
	var texture: Texture2D = _textures[id][step + (2 if look < 0.0 else 0)]
	var wide := texture.get_width()
	draw_rect(Rect2((at + Vector2(-wide / 2.0 + 2, -1)).round(), Vector2(wide - 4, 3)), Color(INK, 0.35))
	draw_texture(texture, (at - Vector2(wide / 2.0, texture.get_height())).round(), color)


func _draw() -> void:
	var camera := (_run.pig - Vector2(SIZE) / 2.0).clamp(PigPanicRun.PEN.position - Vector2(24, 44), PigPanicRun.PEN.end - Vector2(SIZE) + Vector2(24, 20)).round()
	draw_set_transform(-camera)
	_draw_pen(camera)
	for puddle in _run.puddles:
		var size_ := Vector2(18, 10) * minf(puddle.z * 2.0, 1.0)
		draw_rect(Rect2((Vector2(puddle.x, puddle.y) - size_ / 2.0).round(), size_.round()), Color(GREEN, 0.55))
	for drop in _run.drops:
		var texture: Texture2D = _textures[&"carrot" if drop.z == 0.0 else &"acorn" if drop.z < 5.0 else &"sack"][0]
		draw_texture(texture, (Vector2(drop.x, drop.y) - texture.get_size() / 2.0).round())
	if _run.oink_age < 0.3:
		for wide: float in [3.0, 1.0]:
			draw_arc(_run.pig, _run.oink_radius() * _run.oink_age / 0.3, 0.0, TAU, 40, INK if wide > 1.0 else CREAM, wide)
	var beat := int(_run.time * 7.0)
	var standing := _run.enemies.duplicate()
	standing.sort_custom(func(a: PigPanicRun.Enemy, b: PigPanicRun.Enemy) -> bool: return a.at.y < b.at.y)
	var pig_drawn := false
	for i in standing.size():
		var enemy: PigPanicRun.Enemy = standing[i]
		if not pig_drawn and enemy.at.y > _run.pig.y:
			_draw_pig(beat)
			pig_drawn = true
		var id: StringName = [&"rat", &"king", &"skeleton"][enemy.kind]
		var feet: float = PigPanicRun.ENEMIES[enemy.kind].radius
		_stand(id, enemy.at + Vector2(0, feet), enemy.facing, (beat + enemy.get_instance_id() / 64) % 2, Color(3, 3, 3) if enemy.flash > 0.0 else Color.WHITE)
	if not pig_drawn:
		_draw_pig(beat)
	for ball in _run.balls:
		draw_texture(_textures[&"ball"][0], (ball.at - Vector2(2.5, 2.5)).round())
	for i in _run.level_of(&"apples"):
		draw_texture(_textures[&"apple"][0], (_run.apple_at(i) - Vector2(3.5, 3.5)).round())
	_draw_fence(PigPanicRun.PEN.end.y + 8.0)
	if not _run.dead:
		_draw_health()
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(60, 20, 200, 4), INK)
	draw_rect(Rect2(61, 21, 198.0 * minf(float(_run.acorns) / _run.acorns_needed(), 1.0), 2), GOLD)
	if _notice_left > 0.0 and not _run.offers and not _run.dead:
		_write(_notice, 44, SIZE.x / 2.0, GOLD)
	if _run.offers:
		_draw_offers()
	elif _run.dead:
		draw_rect(Rect2(Vector2.ZERO, SIZE), Color(INK, 0.6))


func _draw_pig(beat: int) -> void:
	if _run.dead:
		return
	var at := _run.pig + Vector2(0, 5)
	_stand(&"pig", at, _run.facing, beat % 2 if _run.moving else 0, Color(1, 0.45, 0.4) if _run.hurt > 0.0 and int(_run.hurt * 20.0) % 2 else Color.WHITE)


## Over everything in the pen, so that it can always be read.
func _draw_health() -> void:
	var at := _run.pig + Vector2(0, 5)
	var bar := Rect2((at + Vector2(-9, 4)).round(), Vector2(18, 4))
	draw_rect(bar, INK)
	var share := _run.health / _run.max_health
	draw_rect(Rect2(bar.position + Vector2.ONE, Vector2(ceilf(16.0 * share), 2)), RED if share <= 0.2 else GREEN)


## Mud in broad patches, with some straw, the same every time.
func _draw_pen(camera: Vector2) -> void:
	var pen := PigPanicRun.PEN
	draw_rect(Rect2(camera, SIZE), Color("2c3d1f"))
	for i in 60:
		var tuft := Vector2(posmod(i * 97, int(pen.size.x) + 60) - 30, -16 - i * 7 % 30 if i % 2 else pen.end.y + 14 + i * 5 % 12)
		draw_rect(Rect2(tuft, Vector2(5, 2)), Color("384a28"))
	draw_rect(pen.grow(6), MUD)
	for i in 26:
		var at := Vector2(posmod(i * 173, int(pen.size.x) - 70), posmod(i * 89 + i * i * 7, int(pen.size.y) - 30))
		var wide := 34 + i * 13 % 34
		var patch := MUD_DARK if i % 3 else MUD_LIGHT
		draw_rect(Rect2(at + Vector2(6, 0), Vector2(wide - 12, 20)), patch)
		draw_rect(Rect2(at + Vector2(0, 4), Vector2(wide, 12)), patch)
	for i in 40:
		var at := Vector2(posmod(i * 131 + 17, int(pen.size.x) - 8), posmod(i * 71 + i * i * 3, int(pen.size.y) - 4))
		draw_rect(Rect2(at, Vector2(5, 1) if i % 2 else Vector2(1, 4)), Color("b5903c"))
	_draw_fence(-6.0)
	for x: float in [-10.0, pen.end.x + 5.0]:
		draw_rect(Rect2(x, -14, 5, pen.size.y + 20), INK)
		draw_rect(Rect2(x + 1, -13, 3, pen.size.y + 18), WOOD)


func _draw_fence(y: float) -> void:
	var wide := PigPanicRun.PEN.size.x + 16.0
	for rail: float in [-10.0, -4.0]:
		draw_rect(Rect2(-8, y + rail, wide, 4), INK)
		draw_rect(Rect2(-8, y + rail + 1, wide, 2), WOOD)
	for i in int(wide / 26.0) + 1:
		draw_rect(Rect2(-10 + i * 26, y - 15, 6, 17), INK)
		draw_rect(Rect2(-9 + i * 26, y - 14, 4, 15), WOOD)
		draw_rect(Rect2(-6 + i * 26, y - 14, 1, 15), WOOD_DARK)


func _draw_offers() -> void:
	draw_rect(Rect2(Vector2.ZERO, SIZE), Color(INK, 0.65))
	_write("Level %d!  Pick one" % _run.level, 50, SIZE.x / 2.0, GOLD)
	for i in _run.offers.size():
		var id := _run.offers[i]
		var box := _card(i)
		var middle := box.get_center().x
		draw_rect(box, GOLD if i == _chosen else Color("6b4f3b"))
		draw_rect(box.grow(-2), Color("3a2a24") if i == _chosen else Color("211a17"))
		var texture: Texture2D = _textures[UPGRADE_PICTURES[id]][0]
		draw_texture_rect(texture, Rect2(Vector2(middle, box.position.y + 20) - texture.get_size(), texture.get_size() * 2.0), false)
		var slops := id == PigPanicRun.SLOPS
		_write("Slops" if slops else PigPanicRun.UPGRADES[id].name, box.position.y + 49, middle, CREAM)
		_write("Heals the pig" if slops else PigPanicRun.UPGRADES[id].text, box.position.y + 63, middle, Color("b09371"))
		for dot in 0 if slops else PigPanicRun.MOST_LEVELS:
			draw_rect(Rect2(middle - 17 + dot * 7, box.position.y + 71, 5, 5), GOLD if dot <= _run.level_of(id) else INK)


func _write(text: String, y: float, middle: float, color: Color) -> void:
	var wide := FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	var at := Vector2(roundf(middle - wide / 2.0), y)
	draw_string_outline(FONT, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 2, INK)
	draw_string(FONT, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, color)
