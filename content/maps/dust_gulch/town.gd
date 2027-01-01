extends Node3D
## Two rows of five wooden houses along a street that leads into the open ground south of them, and the canyon round it all.

const Kit := preload("res://content/modes/racers/kit.gd")
const BOARDS := preload("res://content/maps/dust_gulch/boards.png")
const ROCK := preload("res://content/maps/dust_gulch/sandstone.png")
const SIGNS := preload("res://content/maps/dust_gulch/signs.png")
const PAINT := preload("res://content/maps/downtown_dash/paint.png")

const HALF := 4.0 ## A house is two tiles wide and deep,
const ROOF := 4.0 ## and one high.
const THICK := 0.2
const TABLE := Vector3(-2.7, 1.0, -2.2) ## The middle of its top, in a house.
const SIGN_CELL := Vector2(5.5, 1.125) ## Metres that each has in signs.png.
const DOOR := 2.5 ## The height of doors and windows.

const WOOD := Color("a98a66")
const TRIM := Color("e0d2b4")
const OLD_WOOD := Color("7d6248")
const IRON := Color("4a4440")
const CACTUS := Color("6d8049")
const BONE := Color("e6dcc0")
const CLOTH := Color("d9cba8")
const SANDSTONE := Color("e0a06c")

## The room is the same in all of them. `z` is the middle, and `west` the side of the street. `front` is the shape of the false front and `top` its
## height. `windows` are those beside the front door, as [from, to, sill], and `left` and `right` how far forward those in the sides are:
## never the same as the one they look out at, or the one opposite. `sign` is how long the sign is and `tilt` how crooked, in degrees.
const HOUSES: Array[Dictionary] = [
	{name = "Saloon", z = -8, west = true, paint = Color("b5654a"), front = &"steps", top = 5.7, porch = &"full", windows = [[-3.3, -1.3, 0.9], [1.5, 2.9, 1.1]], left = 1.9, right = -2.3, sign = 4.6, tilt = 1.0, extras = [&"lamps", &"bench"]},
	{name = "Bank", z = -20, west = true, paint = Color("cdbb94"), front = &"peak", top = 5.9, porch = &"small", windows = [[-3.0, -2.0, 1.1], [1.4, 2.4, 1.1]], left = -0.3, right = 1.9, sign = 4.0, tilt = -0.6, extras = [&"bars"]},
	{name = "Sheriff", z = -32, west = true, paint = Color("8a8f86"), front = &"flat", top = 6.0, porch = &"slant", windows = [[1.3, 3.2, 1.1]], left = -2.3, right = -0.3, sign = 4.3, tilt = 1.6, extras = [&"bars", &"bench", &"pipe"]},
	{name = "Hotel", z = -44, west = true, paint = Color("c99a55"), front = &"steps", top = 6.5, porch = &"balcony", windows = [[-2.6, -1.3, 0.9], [2.0, 3.3, 0.9]], left = 1.9, right = -2.3, sign = 4.2, tilt = -1.2, extras = [&"shutters", &"lamps"]},
	{name = "Smithy", z = -56, west = true, paint = Color("8c6a4e"), front = &"shed", top = 5.5, porch = &"slant", windows = [[-3.4, -1.4, 1.1]], left = -0.3, right = 1.9, sign = 4.1, tilt = -4.5, extras = [&"pipe", &"patches"]},
	{name = "Undertaker", z = -8, west = false, paint = Color("77706d"), front = &"peak", top = 5.6, porch = &"slant", windows = [[-2.2, -1.2, 1.1], [2.3, 3.3, 1.1]], left = -2.3, right = 1.9, sign = 5.3, tilt = 2.2, extras = [&"coffin", &"patches"]},
	{name = "Barber", z = -20, west = false, paint = Color("c7c3b2"), front = &"round", top = 5.8, porch = &"small", windows = [[-3.4, -1.4, 0.8], [2.2, 3.0, 1.2]], left = 1.9, right = -0.3, sign = 4.4, tilt = -1.5, extras = [&"pole", &"shutters"]},
	{name = "General Store", z = -32, west = false, paint = Color("7f9276"), front = &"flat", top = 6.4, porch = &"full", windows = [[-3.2, -1.3, 0.8], [1.3, 3.2, 0.8]], left = -0.3, right = -2.3, sign = 5.5, tilt = 0.8, extras = [&"goods", &"lamps"]},
	{name = "Gunsmith", z = -44, west = false, paint = Color("a5573f"), front = &"shed", top = 5.6, porch = &"small", windows = [[1.6, 3.4, 1.0]], left = -2.3, right = 1.9, sign = 4.9, tilt = -2.0, extras = [&"shutters", &"pipe"]},
	{name = "Stables", z = -56, west = false, paint = Color("b08a5c"), front = &"round", top = 5.5, porch = &"full", windows = [[-3.3, -2.3, 1.1]], left = 1.9, right = -0.3, sign = 4.2, tilt = 3.2, extras = [&"hay", &"patches"]},
]
## [what, X, Z, degrees to the left, size]
const THINGS: Array[Array] = [
	# The street, and round the town.
	["well", 2, -32, 90, 1], ["wagon", 4.5, -15, 110, 1], ["wagon", 0, -51, 15, 1], ["water_tower", -10, -68, 90, 1], ["water_tower", 14, 4, 90, 1],
	["hitch", -3.5, -20, 90, 1], ["hitch", 7.5, -44, 90, 1], ["barrel", -7, -24.8, 90, 1], ["barrel", -7.6, -25.7, 90, 1], ["crate", -6.6, -50, 100, 1],
	["crate", 10.5, -38, 115, 1], ["barrel", 11, -62, 90, 1], ["crate", -7, -2, 130, 1], ["barrel", 13, -14, 90, 1],
	["cactus", 4, -74, 120, 1.2], ["cactus", -24, -36, 170, 1], ["cactus", -24, -18, 90, 1.1], ["cactus", -26, -52, 140, 0.9], ["rock", -32, -22, 110, 2.2], ["rock", -24, -74, 160, 2.6], ["rock", -28, -36, 90, 1.6],
	# Between the town and the open ground.
	["rock", 27, 0, 30, 1.5], ["rock", -24, 1, 60, 1.8], ["cactus", 23, 8, 0, 1], ["cactus", -11, 3, 60, 1.1],
	# The open ground.
	["ribs", -11, 27, 25, 1], ["rock", 0, 31, 15, 1.1], ["rock", 13, 20, 50, 1.6], ["rock", 15, 39, 10, 2.0], ["rock", -9, 45, 75, 1.5], ["rock", -19, 36, 40, 1.9], ["rock", -8, 13, 0, 1.3],
	["wagon", 5, 45, 115, 1], ["crate", 7, 28, 30, 1], ["crate", -4, 38, 70, 1], ["barrel", -3, 21, 0, 1], ["barrel", 11, 31, 0, 1],
	["cactus", 21, 28, 40, 1.2], ["cactus", -20, 20, 10, 1], ["cactus", 9, 53, 0, 1.1], ["cactus", -16, 54, 70, 0.9],
	# Beyond it.
	["rock", 36, 14, 20, 2.4], ["rock", -38, 16, 80, 2.7], ["rock", 32, 52, 40, 2.3], ["rock", -36, 50, 0, 2.5], ["cactus", 44, 34, 0, 1.2], ["cactus", -46, 32, 45, 1],
]

var kit: Kit


func _ready() -> void:
	kit = Kit.new({boards = BOARDS, rock = ROCK, paint = PAINT, signs = SIGNS})
	add_child(kit.body)
	for house in HOUSES:
		_house(place_of(house), house)
		kit.finish(self)
	for thing in THINGS:
		call("_" + thing[0], Transform3D(Basis(Vector3.UP, deg_to_rad(thing[3])), Vector3(thing[1], 0, thing[2])), float(thing[4]))
	kit.finish(self)
	_canyon()
	kit.finish(self, false)


## The middle of a house's floor, turned to face the street.
static func place_of(house: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI / 2.0 if house.west else -PI / 2.0), Vector3(-12 if house.west else 16, 0, house.z))


## A box to see and to bump into.
func _box(look: StringName, place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(look, place, at, size, tint)
	kit.solid_box(place, at, size)


# --- Houses. They face +Z of `place`. ---

func _house(place: Transform3D, house: Dictionary) -> void:
	var tint: Color = house.paint
	_box(&"boards", place, Vector3.ZERO, Vector3(HALF * 2.0, 0.1, HALF * 2.0), WOOD)
	_box(&"boards", place, Vector3(0, ROOF - THICK, 0), Vector3(HALF * 2.0, THICK, HALF * 2.0), OLD_WOOD)
	var holes: Array = house.windows + [[-0.8, 0.8, 0.0]]
	holes.sort()
	_wall(place, 0.0, tint, holes)
	_wall(place, PI / 2.0, tint, [[-house.right - 0.7, -house.right + 0.7, 1.1]])
	_wall(place, -PI / 2.0, tint, [[house.left - 0.7, house.left + 0.7, 1.1]])
	_wall(place, PI, tint, [[1.0, 2.6, 0.0]])
	for x: float in [-1.0, 1.0]:
		for z: float in [-1.0, 1.0]:
			kit.box(&"boards", place, Vector3(x * 3.92, 0, z * 3.92), Vector3(0.26, ROOF - 0.01, 0.26), TRIM)
	_front(place, house)
	_sign(place, house)
	_porch(place, house.porch, tint)
	for extra: StringName in house.extras:
		call("_add_" + extra, place, house)
	# What is inside, clear of the middle, where someone starts.
	_box(&"boards", place, TABLE + Vector3.DOWN * 0.1, Vector3(1.7, 0.1, 1.0), WOOD)
	for x: float in [-3.4, -2.0]:
		kit.box(&"boards", place, Vector3(x, 0.1, -2.2), Vector3(0.12, 0.8, 0.8), OLD_WOOD)
	_crate(place.translated_local(Vector3(3.1, 0.1, 1.0)), 0.9)
	_barrel(place.translated_local(Vector3(-3.2, 0.1, 2.9)), 1.0)


## One side of a house, turned `turn` from its front. Each hole is [from, to, height of its sill], and all end at DOOR.
func _wall(house: Transform3D, turn: float, tint: Color, holes: Array) -> void:
	var place := house * Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
	var z := HALF - THICK / 2.0
	var half := HALF if is_zero_approx(fposmod(turn, PI)) else HALF - THICK # Between the other two.
	var from := -half
	for hole: Array in holes + [[half, half, 0.0]]:
		_planks(place, Vector3((from + hole[0]) / 2.0, 0, z), Vector3(hole[0] - from, DOOR, THICK), tint)
		from = hole[1]
		var wide: float = hole[1] - hole[0]
		if wide <= 0.0:
			continue
		var middle: float = (hole[0] + hole[1]) / 2.0
		if hole[2] > 0.0:
			_planks(place, Vector3(middle, 0, z), Vector3(wide, hole[2], THICK), tint)
			kit.box(&"boards", place, Vector3(middle, hole[2] - 0.08, z + 0.05), Vector3(wide + 0.3, 0.1, THICK + 0.1), TRIM)
		for x: float in [hole[0] - 0.07, hole[1] + 0.07]:
			kit.box(&"boards", place, Vector3(x, hole[2], z), Vector3(0.14, DOOR - hole[2], THICK + 0.08), TRIM)
		kit.box(&"boards", place, Vector3(middle, DOOR, z), Vector3(wide + 0.3, 0.16, THICK + 0.08), TRIM)
	_planks(place, Vector3(0, DOOR, z), Vector3(half * 2.0, ROOF - THICK - DOOR, THICK), tint)


## A piece of wall: painted outside, and the same bare wood inside of every house.
func _planks(place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(&"boards", place, at + Vector3.BACK * 0.04, Vector3(size.x, size.y, THICK - 0.08), tint)
	kit.box(&"boards", place, at + Vector3.FORWARD * 0.06, Vector3(size.x, size.y, 0.08), WOOD)
	kit.solid_box(place, at, size)


## The tall false front.
func _front(place: Transform3D, house: Dictionary) -> void:
	var at := Vector3(0, 3.3, HALF + 0.1)
	var top: float = house.top
	var tint: Color = house.paint
	_box(&"boards", place, at, Vector3(8.3, top - at.y, THICK), tint)
	var above := place.translated_local(Vector3(0, top, at.z))
	match house.front:
		&"flat": # A heavy ledge on brackets.
			kit.box(&"boards", above, Vector3.ZERO, Vector3(8.7, 0.24, 0.7), TRIM)
			for i in 6:
				kit.box(&"boards", above, Vector3((i - 2.5) * 1.5, -0.34, 0.2), Vector3(0.16, 0.34, 0.3), TRIM)
		&"steps":
			for step: Array in [[8.6, 0.0], [4.9, 1.0]]:
				kit.box(&"boards", above, Vector3(0, step[1], 0), Vector3(step[0], 0.18, 0.44), TRIM)
			_box(&"boards", above, Vector3(0, 0.18, 0), Vector3(4.6, 0.82, THICK), tint)
		&"peak":
			kit.box(&"boards", above, Vector3.ZERO, Vector3(8.6, 0.18, 0.44), TRIM)
			_slab(above.translated_local(Vector3.UP * 0.18), Kit.corners_of(Vector3(7.0, 1.3, THICK), Vector2(0.9, THICK)), tint)
		&"round": # As near as boards get to it.
			kit.box(&"boards", above, Vector3.ZERO, Vector3(8.6, 0.16, 0.4), TRIM)
			for part: Array in [[0.16, 6.0, 0.5, 5.2], [0.66, 5.2, 0.45, 3.6], [1.11, 3.6, 0.25, 1.4]]:
				_slab(above.translated_local(Vector3.UP * part[0]), Kit.corners_of(Vector3(part[1], part[2], THICK), Vector2(part[3], THICK)), tint)
		&"shed": # Cut off at a slant.
			_slab(above, Kit.corners_of(Vector3(8.3, 1.1, THICK), Vector2(1.2, THICK), Vector2(-3.55, 0)), tint)
			var way := Vector2(-3.0, 1.1) - Vector2(4.2, 0.0)
			kit.box(&"boards", above * Transform3D(Basis(Vector3.BACK, way.angle() - PI), Vector3(0.6, 0.54, 0)), Vector3.ZERO, Vector3(way.length() + 0.2, 0.16, 0.44), TRIM)
			kit.box(&"boards", above, Vector3(-3.6, 1.08, 0), Vector3(1.4, 0.16, 0.44), TRIM)


## To see and to bump into, like _box().
func _slab(place: Transform3D, corners: PackedVector3Array, tint: Color) -> void:
	kit.block(&"boards", place, corners, tint)
	kit.solid(place, corners)


## Three old boards nailed to two battens, none of them quite straight. signs.png has a picture and a name for each house.
func _sign(place: Transform3D, house: Dictionary) -> void:
	var i := HOUSES.find(house)
	var long: float = house.sign
	var tall := SIGN_CELL.y / 3.0
	var board := place * Transform3D(Basis(Vector3.BACK, deg_to_rad(house.tilt)), Vector3(0, 4.72, HALF + 0.24))
	for x: float in [-0.32, 0.32]:
		kit.box(&"boards", board, Vector3(x * long, -0.68, 0), Vector3(0.16, 1.36, 0.08), OLD_WOOD)
	for j in 3:
		var off := 0.06 * sin(i * 5.0 + j * 2.3)
		var plank := board * Transform3D(Basis(Vector3.BACK, 0.009 * sin(i * 3.0 + j * 4.1)), Vector3(off, (1.0 - j) * tall, 0.08 + 0.015 * (j % 2)))
		var half := Vector2(long, tall - 0.012) / 2.0
		kit.box(&"boards", plank, Vector3(0, -half.y, 0), Vector3(long, half.y * 2.0, 0.07), OLD_WOOD, [2])
		var middle := Vector2(i % 2 + 0.5, i / 2) * SIGN_CELL + Vector2(0, (j + 0.5) * tall)
		var at: Array[Vector3] = []
		var spots: Array[Vector2] = []
		for corner: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			at.append(plank * Vector3(corner.x * half.x, -corner.y * half.y, 0.035))
			spots.append((middle + corner * half) / (SIGN_CELL * Vector2(2, 5)) * Kit.TEXTURE_SIZE)
		kit.face(&"signs", at, place.basis.z, Color.WHITE, spots)


func _porch(place: Transform3D, kind: StringName, tint: Color) -> void:
	var half := 2.3 if kind == &"small" else HALF
	_box(&"boards", place, Vector3(0, 0, HALF + 1.3), Vector3(half * 2.0, 0.1, 2.6), WOOD)
	var posts := 2.8
	if kind == &"slant":
		posts = 2.45
		_slab(place * Transform3D(Basis(Vector3.RIGHT, 0.2), Vector3(0, 2.78, HALF + 1.45)), Kit.corners_of(Vector3(8.4, 0.12, 2.9)), tint.darkened(0.25))
	else:
		_box(&"boards", place, Vector3(0, 2.9, HALF + 1.4), Vector3(half * 2.0 + 0.4, 0.12, 2.8), tint.darkened(0.25))
	var spots: Array[float] = [-half + 0.2, half - 0.2]
	if kind != &"small":
		spots += [-1.5, 1.5] as Array[float]
		for x: float in [-2.65, 2.65]:
			_box(&"boards", place, Vector3(x, 0.8, HALF + 2.4), Vector3(2.3, 0.1, 0.1), TRIM)
	for x in spots:
		_box(&"boards", place, Vector3(x, 0.1, HALF + 2.4), Vector3(0.18, posts, 0.18), TRIM)
	if kind == &"balcony": # A railing on top of it, low enough to see the sign over.
		for i in 9:
			kit.box(&"boards", place, Vector3(i - 4, 3.02, HALF + 2.7), Vector3(0.1, 0.7, 0.1), TRIM)
		_box(&"boards", place, Vector3(0, 3.7, HALF + 2.7), Vector3(8.3, 0.1, 0.14), TRIM)


# --- What sets the outsides apart. Each gets the house. ---

func _add_lamps(place: Transform3D, _house_def: Dictionary) -> void:
	for x: float in [-1.1, 1.1]:
		kit.box(&"paint", place, Vector3(x, 2.1, HALF + 0.14), Vector3(0.08, 0.34, 0.28), IRON)
		kit.box(&"paint", place, Vector3(x, 1.95, HALF + 0.26), Vector3(0.2, 0.3, 0.2), Color("f2c46a"))
		kit.box(&"paint", place, Vector3(x, 2.25, HALF + 0.26), Vector3(0.26, 0.06, 0.26), IRON)


func _add_bench(place: Transform3D, _house_def: Dictionary) -> void:
	kit.box(&"boards", place, Vector3(-2.3, 0.5, HALF + 0.35), Vector3(1.8, 0.08, 0.5), WOOD)
	for x: float in [-3.0, -1.6]:
		kit.box(&"boards", place, Vector3(x, 0.1, HALF + 0.35), Vector3(0.1, 0.4, 0.42), OLD_WOOD)
	kit.solid_box(place, Vector3(-2.3, 0.1, HALF + 0.35), Vector3(1.8, 0.48, 0.5))


## On the front windows. Only to look at, so that everyone can still get through.
func _add_bars(place: Transform3D, house: Dictionary) -> void:
	for hole: Array in house.windows:
		kit.box(&"paint", place, Vector3((hole[0] + hole[1]) / 2.0, DOOR - 0.5, HALF + 0.05), Vector3(hole[1] - hole[0], 0.06, 0.06), IRON)
		for i in 4:
			kit.box(&"paint", place, Vector3(lerpf(hole[0], hole[1], (i + 0.5) / 4.0), DOOR - 0.5, HALF + 0.05), Vector3(0.05, 0.5, 0.05), IRON)


func _add_shutters(place: Transform3D, house: Dictionary) -> void:
	var tint: Color = house.paint.darkened(0.45)
	for i: int in 2:
		var side := -1.0 if i == 0 else 1.0
		for end: float in [-1.0, 1.0]: # Beside the windows in the sides, one of them hanging loose.
			var z: float = (house.left if i == 0 else house.right) + end * 1.15
			if z + 0.3 > HALF:
				continue
			var turn := Basis(Vector3.RIGHT, 0.13 if end > 0.0 and i == 1 else 0.0)
			kit.box(&"boards", place * Transform3D(turn, Vector3(side * (HALF + 0.04), 1.1, z)), Vector3.ZERO, Vector3(0.07, 1.4, 0.56), tint)


## A stovepipe through the roof.
func _add_pipe(place: Transform3D, house: Dictionary) -> void:
	var at := place.translated_local(Vector3(2.4 if house.west else -2.4, 0, -2.0))
	kit.drum(&"paint", _upright(at, 4.9), 0.17, 1.9, IRON)
	kit.block(&"paint", at.translated_local(Vector3.UP * 5.95), Kit.corners_of(Vector3(0.6, 0.22, 0.6), Vector2(0.1, 0.1)), IRON)
	kit.solid_box(at, Vector3(0, ROOF, 0), Vector3(0.34, 1.9, 0.34))


## Odd boards nailed over holes in the walls.
func _add_patches(place: Transform3D, house: Dictionary) -> void:
	for patch: Array in [[-1.0, -house.left, 3.2, 0.2], [-1.0, -house.left * 0.9, 2.9, -0.13], [1.0, -house.right, 0.6, -0.24], [1.0, -house.right, 3.1, 0.1]]:
		kit.box(&"boards", place * Transform3D(Basis(Vector3.RIGHT, patch[3]), Vector3(patch[0] * (HALF + 0.03), patch[2], patch[1])), Vector3.ZERO, Vector3(0.06, 0.24, 1.5), WOOD)


func _add_coffin(place: Transform3D, _house_def: Dictionary) -> void:
	var at := place * Transform3D(Basis(Vector3.RIGHT, -0.12), Vector3(-2.8, 0.1, HALF + 0.5))
	for part: Array in [[0.0, 0.5, 1.35, 0.85], [1.35, 0.85, 0.55, 0.45]]:
		_slab(at.translated_local(Vector3.UP * part[0]), Kit.corners_of(Vector3(part[1], part[2], 0.36), Vector2(part[3], 0.36)), OLD_WOOD)


## Red and white, going round.
func _add_pole(place: Transform3D, _house_def: Dictionary) -> void:
	var at := place.translated_local(Vector3(1.5, 0, HALF + 0.3))
	for i in 6:
		kit.drum(&"paint", _upright(at, 1.1 + i * 0.2), 0.12, 0.2, Color("a8453a") if i % 2 else CLOTH)
	for y: float in [0.95, 2.35]:
		kit.drum(&"paint", _upright(at, y), 0.16, 0.12, IRON)
		kit.box(&"paint", at, Vector3(0, y - 0.04, -0.15), Vector3(0.08, 0.08, 0.3), IRON)


func _add_goods(place: Transform3D, _house_def: Dictionary) -> void:
	_crate(place.translated_local(Vector3(-3.3, 0.1, HALF + 0.55)), 0.7)
	_crate(place.translated_local(Vector3(-2.5, 0.1, HALF + 0.5)), 0.5)
	_barrel(place.translated_local(Vector3(3.4, 0.1, HALF + 0.6)), 0.9)


func _add_hay(place: Transform3D, _house_def: Dictionary) -> void:
	for bale: Array in [[Vector3(2.9, 0.1, HALF + 0.6), 0.0], [Vector3(2.7, 0.7, HALF + 0.55), 0.15]]:
		var at := place * Transform3D(Basis(Vector3.UP, bale[1]), bale[0])
		_box(&"paint", at, Vector3.ZERO, Vector3(1.3, 0.6, 0.7), Color("c9a550"))
		for x: float in [-0.35, 0.35]:
			kit.box(&"paint", at, Vector3(x, -0.005, 0), Vector3(0.05, 0.62, 0.72), OLD_WOOD)


# --- Things. Each gets the place it stands on, and its size. ---

func _upright(place: Transform3D, middle: float) -> Transform3D: # For a drum that stands on its end.
	return place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, middle, 0))


func _crate(place: Transform3D, size: float) -> void:
	_box(&"boards", place, Vector3.ZERO, Vector3.ONE * size, WOOD)
	for x: float in [-0.5, 0.5]:
		for z: float in [-0.5, 0.5]:
			kit.box(&"boards", place, Vector3(x, -0.01, z) * size * 0.9, Vector3(0.14, size + 0.04, 0.14), OLD_WOOD)


func _barrel(place: Transform3D, size: float) -> void:
	kit.drum(&"boards", _upright(place, 0.5 * size), 0.36 * size, size, WOOD)
	for y: float in [0.25, 0.75]:
		kit.drum(&"paint", _upright(place, y * size), 0.39 * size, 0.08, IRON)
	kit.solid_box(place, Vector3.ZERO, Vector3(0.66, 1.0, 0.66) * size)


func _well(place: Transform3D, _size: float) -> void:
	for side: float in [-0.95, 0.95]:
		_box(&"rock", place, Vector3(0, 0, side), Vector3(2.3, 0.95, 0.4), SANDSTONE)
		_box(&"rock", place, Vector3(side, 0, 0), Vector3(0.4, 0.95, 1.5), SANDSTONE)
	kit.box(&"paint", place, Vector3.ZERO, Vector3(1.5, 0.3, 1.5), Color("2c3a40"))
	for x: float in [-1.0, 1.0]:
		_box(&"boards", place, Vector3(x, 0.95, 0), Vector3(0.16, 1.6, 0.16), OLD_WOOD)
	kit.drum(&"boards", place.translated_local(Vector3.UP * 2.1), 0.1, 2.0, WOOD)
	var lid := Kit.corners_of(Vector3(2.8, 0.8, 2.2), Vector2(2.8, 0.1))
	kit.block(&"boards", place.translated_local(Vector3.UP * 2.5), lid, OLD_WOOD)
	kit.solid(place.translated_local(Vector3.UP * 2.5), lid)


func _hitch(place: Transform3D, _size: float) -> void:
	for x: float in [-1.5, 1.5]:
		kit.box(&"boards", place, Vector3(x, 0, 0), Vector3(0.16, 1.1, 0.16), OLD_WOOD)
	kit.box(&"boards", place, Vector3(0, 0.85, 0), Vector3(3.6, 0.13, 0.13), WOOD)
	kit.solid_box(place, Vector3.ZERO, Vector3(3.6, 1.05, 0.16))


## A covered wagon, along Z.
func _wagon(place: Transform3D, _size: float) -> void:
	_box(&"boards", place, Vector3(0, 0.75, 0), Vector3(1.8, 0.7, 3.8), WOOD)
	for z: float in [-1.25, 1.25]:
		for x: float in [-1.02, 1.02]:
			kit.drum(&"boards", place.translated_local(Vector3(x, 0.62, z)), 0.62, 0.14, OLD_WOOD, 10)
			kit.drum(&"paint", place.translated_local(Vector3(x, 0.62, z)), 0.14, 0.24, IRON, 6)
	kit.solid_box(place, Vector3.ZERO, Vector3(2.1, 0.75, 3.4))
	kit.box(&"boards", place, Vector3(0, 0.55, 2.8), Vector3(0.14, 0.14, 2.2), OLD_WOOD)
	var low := Kit.corners_of(Vector3(1.9, 0.9, 3.4), Vector2(1.9, 3.6))
	var high := Kit.corners_of(Vector3(1.9, 0.6, 3.6), Vector2(0.9, 3.7))
	for part: Array in [[1.45, low], [2.35, high]]:
		kit.block(&"paint", place.translated_local(Vector3.UP * part[0]), part[1], CLOTH)
		kit.solid(place.translated_local(Vector3.UP * part[0]), part[1])


func _water_tower(place: Transform3D, _size: float) -> void:
	for x: float in [-1.5, 1.5]:
		for z: float in [-1.5, 1.5]:
			_box(&"boards", place, Vector3(x, 0, z), Vector3(0.28, 6.0, 0.28), OLD_WOOD)
	for turn: float in [0.0, PI / 2.0, PI, -PI / 2.0]: # Braces.
		var side := place * Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
		kit.box(&"boards", side, Vector3(0, 2.8, 1.5), Vector3(3.0, 0.18, 0.14), OLD_WOOD)
		kit.box(&"boards", side * Transform3D(Basis(Vector3.BACK, 0.8), Vector3(1.5, 3.0, 1.5)), Vector3.ZERO, Vector3(0.14, 4.1, 0.1), OLD_WOOD)
	_box(&"boards", place, Vector3(0, 6.0, 0), Vector3(4.4, 0.2, 4.4), WOOD)
	kit.drum(&"boards", _upright(place, 7.7), 2.0, 3.0, WOOD, 10)
	for y: float in [6.7, 8.5]:
		kit.drum(&"paint", _upright(place, y), 2.05, 0.14, IRON, 10)
	kit.block(&"boards", place.translated_local(Vector3.UP * 9.2), Kit.corners_of(Vector3(4.0, 1.2, 4.0), Vector2(0.3, 0.3)), OLD_WOOD)
	kit.solid_box(place, Vector3(0, 6.2, 0), Vector3(3.5, 3.0, 3.5))


func _cactus(place: Transform3D, size: float) -> void:
	kit.drum(&"paint", _upright(place, 1.5 * size), 0.3 * size, 3.0 * size, CACTUS)
	kit.drum(&"paint", _upright(place, 3.05 * size), 0.2 * size, 0.2 * size, CACTUS)
	kit.solid_box(place, Vector3.ZERO, Vector3(0.5, 3.1, 0.5) * size)
	for arm: Vector2 in [Vector2(1, 1.3), Vector2(-1, 1.7)]:
		kit.drum(&"paint", place.translated_local(Vector3(arm.x * 0.5, arm.y, 0) * size), 0.18 * size, 0.7 * size, CACTUS)
		kit.drum(&"paint", _upright(place.translated_local(Vector3(arm.x * 0.8, 0, 0) * size), (arm.y + 0.4) * size), 0.19 * size, 1.1 * size, CACTUS)


## Two slabs of sandstone on top of each other. The lower one is easy to get up on.
func _rock(place: Transform3D, size: float) -> void:
	var foot := Kit.corners_of(Vector3(3.0, 0.9, 2.4) * size, Vector2(2.6, 2.0) * size, Vector2(0.1, 0.05) * size)
	var head := Kit.corners_of(Vector3(1.9, 0.85, 1.6) * size, Vector2(1.5, 1.2) * size, Vector2(-0.1, 0.1) * size)
	for part: Array in [[place.translated_local(Vector3.DOWN * 0.1), foot, 0.0], [place * Transform3D(Basis(Vector3.UP, 0.4), Vector3(0.25, 0.85, 0.05) * size), head, 0.08]]:
		kit.block(&"rock", part[0], part[1], SANDSTONE.darkened(part[2]))
		kit.solid(part[0], part[1])


## What is left of something enormous. Its ribs arch over Z.
func _ribs(place: Transform3D, _size: float) -> void:
	kit.box(&"paint", place, Vector3(0, 3.55, 0), Vector3(0.45, 0.4, 9.6), BONE)
	kit.solid_box(place, Vector3(0, 3.55, 0), Vector3(0.45, 0.4, 9.6))
	for i in 5:
		var wide := 2.7 - absf(i - 2) * 0.3
		for side: float in [-1.0, 1.0]:
			var spots: Array[Vector3] = [Vector3(0.1, 3.8, 0), Vector3(wide * 0.75, 3.3, 0), Vector3(wide, 1.9, 0), Vector3(wide * 0.8, -0.2, 0)]
			for j in 3:
				var from := spots[j] * Vector3(side, 1, 1)
				var way := spots[j + 1] * Vector3(side, 1, 1) - from
				var part := place * Transform3D(Basis(Vector3.BACK, Vector2(way.x, way.y).angle() - PI / 2.0), from + Vector3.BACK * (i - 2) * 1.9)
				_box(&"paint", part, Vector3.ZERO, Vector3(0.34 - j * 0.05, way.length() + 0.08, 0.34 - j * 0.04), BONE)
	# The skull.
	var skull := place.translated_local(Vector3(0, 0, 6.6))
	var brow := Kit.corners_of(Vector3(1.9, 1.5, 1.8), Vector2(1.5, 1.3))
	kit.block(&"paint", skull, brow, BONE)
	kit.solid(skull, brow)
	_box(&"paint", skull, Vector3(0, 0, 1.5), Vector3(1.1, 0.8, 1.6), BONE)
	for x: float in [-0.5, 0.5]:
		kit.box(&"paint", skull, Vector3(x, 0.75, 0.72), Vector3(0.4, 0.4, 0.24), Color("3a2c24"))
	for x: float in [-1.0, 1.0]:
		kit.block(&"paint", skull * Transform3D(Basis(Vector3.BACK, -x * 1.0), Vector3(x * 0.7, 1.1, 0)), Kit.corners_of(Vector3(0.4, 1.7, 0.4), Vector2(0.08, 0.08)), BONE.darkened(0.2))


## Cliffs all round, outside of where anyone can get, and higher mesas behind them.
func _canyon() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 21
	for row: Array in [[84.0, 24, 9.0, 17.0, 27.0], [135.0, 18, 24.0, 42.0, 52.0]]: # [how far out, how many, lowest, highest, width]
		for i: int in row[1]:
			var way: float = TAU * i / row[1]
			var out := Vector2.from_angle(way)
			out *= row[0] / maxf(absf(out.x), absf(out.y)) # Round a square.
			var place := Transform3D(Basis(Vector3.UP, random.randf_range(-0.25, 0.25) - way), Vector3(out.x, -1.0, out.y - 4.0))
			var size := Vector3(14.0, random.randf_range(row[2], row[3]), row[4])
			var shade := random.randf_range(0.0, 0.14)
			kit.block(&"rock", place, Kit.corners_of(size, Vector2(size.x, size.z) * 0.86), SANDSTONE.darkened(shade))
			var top := place.translated_local(Vector3(2.0, size.y, random.randf_range(-4.0, 4.0)))
			size *= Vector3(0.7, random.randf_range(0.2, 0.5), 0.6)
			kit.block(&"rock", top, Kit.corners_of(size, Vector2(size.x, size.z) * 0.85), SANDSTONE.darkened(shade + 0.05))
