extends Node3D
## Two rows of five wooden houses along a street that leads into the open ground south of them, and the canyon round it all.

const Kit := preload("res://content/modes/racers/kit.gd")
const Furniture := preload("res://content/maps/dust_gulch/furniture.gd")
const BOX := preload("res://content/props/box/box.tscn")
const BARREL := preload("res://content/props/barrel/barrel.tscn")
const BOARDS := preload("res://content/maps/dust_gulch/boards.png")
const ROCK := preload("res://content/maps/dust_gulch/sandstone.png")
const SIGNS := preload("res://content/maps/dust_gulch/signs.png")
const PAINT := preload("res://content/maps/downtown_dash/paint.png")

const HALF := 4.0 ## A house is two tiles wide and deep,
const ROOF := 4.0 ## and one high.
const THICK := 0.2
const TABLE := Vector3(-3.35, 1.0, 0.0) ## The middle of its top, in a house.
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

## The room and where things stand in it are the same in all of them, and furniture.gd has what suits each. `z` is the middle, and `west` the side of the street. `front` is the shape of the false front and `top` its
## height. `windows` are those beside the front door, as [from, to, sill], and `left` and `right` how far forward those in the sides are:
## never the same as the one they look out at, or the one opposite. `sign` is how long the sign is and `tilt` how crooked, in degrees.
const HOUSES: Array[Dictionary] = [
	{name = "Saloon", z = -8, west = true, paint = Color("b5654a"), front = &"steps", top = 5.7, porch = &"full", windows = [[-3.3, -1.3, 0.9], [1.5, 2.9, 1.1]], left = 1.9, right = -2.3, sign = 4.6, tilt = 0.6, extras = [&"lamps", &"bench"]},
	{name = "Bank", z = -20, west = true, paint = Color("cdbb94"), front = &"peak", top = 5.9, porch = &"small", windows = [[-3.0, -2.0, 1.1], [1.4, 2.4, 1.1]], left = -0.3, right = 1.9, sign = 4.0, tilt = -0.5, extras = [&"bars"]},
	{name = "Sheriff", z = -32, west = true, paint = Color("8a8f86"), front = &"flat", top = 6.0, porch = &"slant", windows = [[1.3, 3.2, 1.1]], left = -2.3, right = -0.3, sign = 4.3, tilt = 0.8, extras = [&"bars", &"bench", &"pipe"]},
	{name = "Hotel", z = -44, west = true, paint = Color("c99a55"), front = &"steps", top = 6.5, porch = &"balcony", windows = [[-2.6, -1.3, 0.9], [2.0, 3.3, 0.9]], left = 1.9, right = -2.3, sign = 4.2, tilt = -0.7, extras = [&"shutters", &"lamps"]},
	{name = "Smithy", z = -56, west = true, paint = Color("8c6a4e"), front = &"shed", top = 5.5, porch = &"slant", windows = [[-3.4, -1.4, 1.1]], left = -0.3, right = 1.9, sign = 4.1, tilt = -1.5, extras = [&"pipe", &"patches"]},
	{name = "Undertaker", z = -8, west = false, paint = Color("77706d"), front = &"peak", top = 5.6, porch = &"slant", windows = [[-2.2, -1.2, 1.1], [2.3, 3.3, 1.1]], left = -2.3, right = 1.9, sign = 5.3, tilt = 1.0, extras = [&"coffin", &"patches"]},
	{name = "Barber", z = -20, west = false, paint = Color("c7c3b2"), front = &"round", top = 5.8, porch = &"small", windows = [[-3.4, -1.4, 0.8], [2.2, 3.0, 1.2]], left = 1.9, right = -0.3, sign = 4.4, tilt = -0.8, extras = [&"pole", &"shutters"]},
	{name = "General Store", z = -32, west = false, paint = Color("7f9276"), front = &"flat", top = 6.4, porch = &"full", windows = [[-3.2, -1.3, 0.8], [1.3, 3.2, 0.8]], left = -0.3, right = -2.3, sign = 5.5, tilt = 0.4, extras = [&"goods", &"lamps"]},
	{name = "Gunsmith", z = -44, west = false, paint = Color("a5573f"), front = &"shed", top = 5.6, porch = &"small", windows = [[1.6, 3.4, 1.0]], left = -2.3, right = 1.9, sign = 4.9, tilt = -1.0, extras = [&"shutters", &"pipe"]},
	{name = "Stables", z = -56, west = false, paint = Color("b08a5c"), front = &"round", top = 5.5, porch = &"full", windows = [[-3.3, -2.3, 1.1]], left = 1.9, right = -0.3, sign = 4.2, tilt = 1.3, extras = [&"hay", &"patches"]},
]
## [what, X, Z, degrees to the left, size]
const THINGS: Array[Array] = [
	# The street, and round the town.
	["well", 2, -32, 90, 1], ["wagon", 4.5, -15, 110, 1], ["wagon", 0, -51, 15, 1], ["water_tower", -10, -68, 90, 1], ["water_tower", 14, 4, 90, 1],
	["hitch", -3.5, -20, 90, 1], ["hitch", 7.5, -44, 90, 1], ["barrel", -7, -24.8, 90, 1], ["barrel", -7.3, -25.9, 90, 1], ["crate", -6.6, -50, 100, 1],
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
	# Out in the desert.
	["arch", 48, -32, 82, 1], ["graves", 34, -13, 0, 1], ["corral", 32, -56, 0, 1], ["wind_pump", -35, -50, 30, 1], ["track", -50, -9, 90, 1],
	["spire", -52, -30, 20, 1.1], ["spire", -58, 8, 75, 0.8], ["spire", 56, 2, 140, 1.0], ["spire", -50, 36, 200, 0.9], ["spire", 48, 40, 60, 1.2], ["spire", 46, -58, 110, 0.8], ["spire", 12, 63, 30, 0.7],
	["tree", -30, -66, 0, 1.1], ["tree", 29, -34, 130, 1], ["tree", -42, 22, 60, 1.2], ["tree", 40, 27, 200, 1], ["tree", -27, 11, 280, 0.9], ["tree", 24, 58, 20, 1], ["tree", 40, -16, 310, 1.1],
]

var kit: Kit
var _crates: Array[Transform3D] = []
var _barrels: Array[Transform3D] = []


func _ready() -> void:
	kit = Kit.new({boards = BOARDS, rock = ROCK, paint = PAINT, signs = SIGNS})
	add_child(kit.body)
	for house in HOUSES:
		_house(place_of(house), house)
		kit.finish(self)
	for thing in THINGS:
		call("_" + thing[0], Transform3D(Basis(Vector3.UP, deg_to_rad(thing[3])), Vector3(thing[1], 0, thing[2])), float(thing[4]))
	kit.finish(self)
	_show_props(BOX, _crates)
	_show_props(BARREL, _barrels)
	_canyon()
	kit.finish(self, false)
	_scatter()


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
			kit.box(&"boards", place, Vector3(x * 3.95, 0, z * 3.95), Vector3(0.26, ROOF - 0.01, 0.26), TRIM)
	_front(place, house)
	_sign(place, house)
	_porch(place, house.porch, tint)
	for extra: StringName in house.extras:
		call("_add_" + extra, place, house)
	Furniture.new(kit, _barrel).fill(place, house, TABLE)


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
		for x: float in [hole[0] - 0.06, hole[1] + 0.06]: # A little into the opening, or the two flicker.
			kit.box(&"boards", place, Vector3(x, hole[2], z), Vector3(0.14, DOOR - hole[2], THICK + 0.08), TRIM)
		kit.box(&"boards", place, Vector3(middle, DOOR - 0.015, z), Vector3(wide + 0.3, 0.16, THICK + 0.08), TRIM)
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


## Old boards nailed to two battens. signs.png has the boards, a picture and a name for each house.
func _sign(place: Transform3D, house: Dictionary) -> void:
	var i := HOUSES.find(house)
	var size := Vector2(house.sign, SIGN_CELL.y)
	var board := place * Transform3D(Basis(Vector3.BACK, deg_to_rad(house.tilt)), Vector3(0, 4.72, HALF + 0.24))
	for x: float in [-0.32, 0.32]:
		kit.box(&"boards", board, Vector3(x * size.x, -0.68, 0), Vector3(0.16, 1.36, 0.08), OLD_WOOD)
	kit.box(&"boards", board, Vector3(0, -size.y / 2.0, 0.08), Vector3(size.x, size.y, 0.08), OLD_WOOD, [2])
	var middle := Vector2(i % 2 + 0.5, i / 2 + 0.5) * SIGN_CELL
	var at: Array[Vector3] = []
	var spots: Array[Vector2] = []
	for corner: Vector2 in [Vector2(-0.5, 0.5), Vector2(0.5, 0.5), Vector2(0.5, -0.5), Vector2(-0.5, -0.5)]:
		at.append(board * Vector3(corner.x * size.x, -corner.y * size.y, 0.12))
		spots.append((middle + corner * size) / (SIGN_CELL * Vector2(2, 5)) * Kit.TEXTURE_SIZE)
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
	_crate(place.translated_local(Vector3(-3.4, 0.1, HALF + 0.65)))
	_crate(place.translated_local(Vector3(-2.3, 0.1, HALF + 0.6)))
	_barrel(place.translated_local(Vector3(3.4, 0.1, HALF + 0.65)))


func _add_hay(place: Transform3D, _house_def: Dictionary) -> void:
	for bale: Array in [[Vector3(2.9, 0.1, HALF + 0.6), 0.0], [Vector3(2.7, 0.7, HALF + 0.55), 0.15]]:
		var at := place * Transform3D(Basis(Vector3.UP, bale[1]), bale[0])
		_box(&"paint", at, Vector3.ZERO, Vector3(1.3, 0.6, 0.7), Color("c9a550"))
		for x: float in [-0.35, 0.35]:
			kit.box(&"paint", at, Vector3(x, -0.005, 0), Vector3(0.05, 0.62, 0.72), OLD_WOOD)


# --- Things. Each gets the place it stands on, and its size. ---

func _upright(place: Transform3D, middle: float) -> Transform3D: # For a drum that stands on its end.
	return place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, middle, 0))


func _crate(place: Transform3D, _size := 1.0) -> void:
	_crates.append(place)
	kit.solid_box(place, Vector3.ZERO, Vector3.ONE)


func _barrel(place: Transform3D, _size := 1.0) -> void:
	_barrels.append(place)
	kit.solid_box(place, Vector3.ZERO, Vector3.ONE)


## Draws all of the crates or barrels at once, with the model of the prop that players place. These can't be broken.
func _show_props(prop: PackedScene, places: Array[Transform3D]) -> void:
	var one := prop.instantiate()
	var model := one.find_child("Mesh") as MeshInstance3D
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = model.mesh
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = model.get_surface_override_material(0)
	add_child(node)
	one.free()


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


## A tapering beam between two points in `place`.
func _limb(look: StringName, place: Transform3D, from: Vector3, to: Vector3, thick: float, thin: float, tint: Color, without: Array[int] = []) -> void:
	var up := (to - from).normalized()
	var side := up.cross(Vector3.BACK if absf(up.z) < 0.9 else Vector3.RIGHT).normalized()
	kit.block(look, place * Transform3D(Basis(side, up, side.cross(up)), from), Kit.corners_of(Vector3(thick, from.distance_to(to), thick), Vector2(thin, thin)), tint, without)


func _tree(place: Transform3D, size: float) -> void:
	var fork := Vector3(0.25, 2.2, 0.1) * size
	_limb(&"boards", place, Vector3.DOWN * 0.1, fork, 0.5 * size, 0.34 * size, OLD_WOOD)
	for branch: Array in [[fork, Vector3(1.5, 3.7, 0.3), 0.28], [fork, Vector3(-0.9, 4.1, -0.5), 0.3], [Vector3(1.0, 3.05, 0.2), Vector3(1.3, 4.7, -0.5), 0.17], [Vector3(-0.45, 3.3, -0.25), Vector3(-1.9, 3.9, 0.3), 0.16], [Vector3(0.1, 1.5, 0.05), Vector3(-0.3, 2.1, 1.2), 0.15]]:
		var from: Vector3 = branch[0] * (1.0 if branch[0] == fork else size)
		_limb(&"boards", place, from, branch[1] * size, branch[2] * size, 0.06 * size, OLD_WOOD)
	kit.solid_box(place, Vector3(0.1, 0, 0) * size, Vector3(0.5, 2.6, 0.5) * size)


## A tall stack of worn rock with a wide cap on it.
func _spire(place: Transform3D, size: float) -> void:
	var at := Vector3.DOWN * 0.2
	for part: Array in [[5.2, 2.0, 4.0, 0.12], [3.4, 2.6, 2.5, 0.0], [2.6, 2.4, 2.2, 0.16], [2.2, 1.8, 1.7, 0.04], [3.3, 1.3, 2.7, 0.2]]:
		var turned := place * Transform3D(Basis(Vector3.UP, at.y * 0.5), at)
		var corners := Kit.corners_of(Vector3(part[0], part[1], part[0] * 0.85) * size, Vector2(part[2], part[2] * 0.85) * size)
		kit.block(&"rock", turned, corners, SANDSTONE.darkened(part[3]))
		kit.solid(turned, corners)
		at += Vector3(0.1, part[1], -0.06) * size


## A bridge of rock that wind has worn through. People can go under it, and up on it.
func _arch(place: Transform3D, _size: float) -> void:
	for part: Array in [
		[Vector3(-6.0, -0.2, 0), Vector3(4.6, 3.6, 4.2), Vector2(3.4, 3.4), Vector2(0.3, 0), 0.1], [Vector3(-5.6, 3.3, 0), Vector3(3.5, 3.2, 3.4), Vector2(4.4, 3.0), Vector2(0.9, 0), 0.0],
		[Vector3(6.2, -0.2, 0.3), Vector3(5.2, 2.6, 4.6), Vector2(3.8, 3.6), Vector2(-0.3, 0), 0.14], [Vector3(5.9, 2.3, 0.2), Vector3(3.8, 4.2, 3.5), Vector2(4.8, 3.0), Vector2(-1.1, 0), 0.03],
		[Vector3(0, 6.0, 0.1), Vector3(12.2, 1.9, 3.0), Vector2(11.0, 2.4), Vector2.ZERO, 0.08], [Vector3(-1.5, 7.8, 0.1), Vector3(6.5, 0.8, 2.2), Vector2(5.0, 1.6), Vector2.ZERO, 0.18]]:
		var corners := Kit.corners_of(part[1], part[2], part[3])
		kit.block(&"rock", place.translated_local(part[0]), corners, SANDSTONE.darkened(part[4]))
		kit.solid(place.translated_local(part[0]), corners)


## Posts with two rails, from one point to another.
func _fence(place: Transform3D, from: Vector3, to: Vector3) -> void:
	var long := from.distance_to(to)
	var line := place * Transform3D(Basis(Vector3.UP, -Vector2(to.x - from.x, to.z - from.z).angle()), (from + to) / 2.0)
	var count := ceili(long / 2.5)
	for i in count + 1:
		kit.box(&"boards", line, Vector3((float(i) / count - 0.5) * long, 0, 0), Vector3(0.16, 1.25 + 0.1 * (i % 2), 0.16), OLD_WOOD)
	for y: float in [0.45, 0.95]:
		kit.box(&"boards", line, Vector3(0, y, 0.1), Vector3(long, 0.13, 0.06), WOOD)
	kit.solid_box(line, Vector3.ZERO, Vector3(long, 1.15, 0.16))


func _corral(place: Transform3D, _size: float) -> void:
	var corners: Array[Vector3] = [Vector3(-6, 0, -1.5), Vector3(-6, 0, -5), Vector3(6, 0, -5), Vector3(6, 0, 5), Vector3(-6, 0, 5), Vector3(-6, 0, 1.5)]
	for i in 5: # Open on the side of the stables.
		_fence(place, corners[i], corners[i + 1])
	_box(&"boards", place, Vector3(3.6, 0, 4.1), Vector3(2.6, 0.6, 0.8), OLD_WOOD) # A trough.
	kit.box(&"paint", place, Vector3(3.6, 0.56, 4.1), Vector3(2.3, 0.06, 0.5), Color("4b6a70"))
	for at: Vector3 in [Vector3(4.8, 0, -3.9), Vector3(3.3, 0, -4.1)]:
		_box(&"paint", place, at, Vector3(1.3, 0.6, 0.8), Color("c9a550"))


## Where the undertaker's customers end up.
func _graves(place: Transform3D, _size: float) -> void:
	_fence(place, Vector3(5, 0, -4.5), Vector3(5, 0, 4.5))
	_fence(place, Vector3(-3, 0, -4.5), Vector3(5, 0, -4.5))
	for i in 7:
		var at := place * Transform3D(Basis(Vector3.BACK, 0.1 * sin(i * 2.4)), Vector3(i % 3 * 2.6 - 2.0, 0, i / 3 * 2.9 - 2.6))
		kit.block(&"rock", at.translated_local(Vector3(0, -0.05, 0.95)), Kit.corners_of(Vector3(0.9, 0.24, 1.7), Vector2(0.55, 1.3)), OLD_WOOD)
		if i % 2:
			kit.box(&"boards", at, Vector3.ZERO, Vector3(0.15, 1.35, 0.1), OLD_WOOD)
			kit.box(&"boards", at, Vector3(0, 0.85, 0), Vector3(0.8, 0.15, 0.11), OLD_WOOD)
		else:
			kit.block(&"rock", at, Kit.corners_of(Vector3(0.75, 0.75, 0.18)), Color("a39a90"))
			kit.block(&"rock", at.translated_local(Vector3.UP * 0.75), Kit.corners_of(Vector3(0.75, 0.22, 0.18), Vector2(0.35, 0.18)), Color("a39a90"))
		kit.solid_box(at, Vector3.ZERO, Vector3(0.75, 1.0, 0.18))


## It no longer turns.
func _wind_pump(place: Transform3D, _size: float) -> void:
	for x: float in [-1.0, 1.0]:
		for z: float in [-1.0, 1.0]:
			_limb(&"boards", place, Vector3(x * 1.4, 0, z * 1.4), Vector3(x * 0.3, 9.0, z * 0.3), 0.22, 0.16, OLD_WOOD)
	for y: float in [1.8, 4.2, 6.6]:
		var half := lerpf(1.4, 0.3, y / 9.0)
		for side: float in [-1.0, 1.0]:
			kit.box(&"boards", place, Vector3(0, y, side * half), Vector3(half * 2.0, 0.13, 0.1), OLD_WOOD)
			kit.box(&"boards", place, Vector3(side * half, y, 0), Vector3(0.1, 0.13, half * 2.0), OLD_WOOD)
	kit.solid_box(place, Vector3.ZERO, Vector3(2.0, 9.0, 2.0))
	var hub := place.translated_local(Vector3(0, 9.3, 0.7))
	kit.box(&"paint", place, Vector3(0, 9.2, -0.5), Vector3(0.16, 0.16, 2.6), IRON)
	kit.box(&"paint", place, Vector3(0, 8.8, -2.2), Vector3(0.06, 1.0, 1.3), Color("8f5a3c"))
	for i in 9:
		if i == 2 or i == 6: # Some have come off.
			continue
		var blade := hub * Transform3D(Basis(Vector3.BACK, i * TAU / 9.0), Vector3.ZERO)
		kit.block(&"paint", blade.translated_local(Vector3.UP * 0.25), Kit.corners_of(Vector3(0.18, 1.5, 0.05), Vector2(0.62, 0.05)), Color("a7a096").darkened(0.12 * (i % 2)))


## Rails from the mines, along Z, that the sand is taking back, with a cart on them.
func _track(place: Transform3D, _size: float) -> void:
	for i in 26:
		if i % 7 != 5:
			kit.box(&"boards", place * Transform3D(Basis(Vector3.UP, 0.08 * sin(i * 1.7)), Vector3(0.06 * sin(i * 2.9), -0.06, (i - 13) * 1.5)), Vector3.ZERO, Vector3(2.0, 0.14, 0.3), OLD_WOOD)
	for x: float in [-0.6, 0.6]:
		kit.box(&"paint", place, Vector3(x, 0.06, 0), Vector3(0.08, 0.1, 39.0), IRON)
	var cart := place.translated_local(Vector3(0, 0, 14))
	var tub := Kit.corners_of(Vector3(1.1, 0.9, 1.7), Vector2(1.5, 2.1))
	kit.block(&"boards", cart.translated_local(Vector3.UP * 0.5), tub, WOOD)
	kit.block(&"rock", cart.translated_local(Vector3.UP * 1.38), Kit.corners_of(Vector3(1.3, 0.4, 1.9), Vector2(0.5, 0.8)), OLD_WOOD)
	kit.solid(cart, Kit.corners_of(Vector3(1.3, 1.6, 1.9), Vector2(1.5, 2.1)))
	for x: float in [-0.6, 0.6]:
		for z: float in [-0.55, 0.55]:
			kit.drum(&"paint", cart.translated_local(Vector3(x, 0.38, z)), 0.26, 0.12, IRON)


## Dry grass, scrub and stones all over the ground. Each kind is drawn in one go, throws no shadows and is only to look at.
func _scatter() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 8
	# A tuft of blades, a low bush and a stone, each of a few blocks.
	for i in 5:
		var way := Vector3.RIGHT.rotated(Vector3.UP, i * TAU / 5.0 + sin(i * 9.0) * 0.4)
		_limb(&"paint", Transform3D.IDENTITY, way * 0.05, way * (0.16 + 0.05 * (i % 3)) + Vector3.UP * (0.34 + 0.1 * (i % 2)), 0.06, 0.01, Color("b89a55").darkened(0.16 * (i % 2)), [0, 1])
	var tuft := _take_mesh()
	for i in 6:
		var way := Vector3.RIGHT.rotated(Vector3.UP, i * 2.4)
		var end := way * (0.35 + 0.1 * (i % 3)) + Vector3.UP * (0.3 + 0.13 * (i % 4))
		_limb(&"paint", Transform3D.IDENTITY, Vector3.ZERO, end, 0.05, 0.03, OLD_WOOD, [0, 1])
		kit.block(&"paint", Transform3D(Basis(Vector3.UP, i * 1.1), end + Vector3.DOWN * 0.08), Kit.corners_of(Vector3(0.3, 0.2, 0.25), Vector2(0.14, 0.12)), Color("8a8a50").darkened(0.12 * (i % 3)), [1])
	var bush := _take_mesh()
	kit.block(&"rock", Transform3D.IDENTITY.translated(Vector3.DOWN * 0.03), Kit.corners_of(Vector3(0.36, 0.2, 0.28), Vector2(0.2, 0.15), Vector2(0.03, 0)), SANDSTONE.darkened(0.12), [1])
	var stone := _take_mesh()
	for kind: Array in [[tuft, 520, 0.8, 1.7], [bush, 130, 0.9, 2.0], [stone, 360, 0.5, 2.2]]:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = kind[0]
		many.instance_count = kind[1]
		var patch := Vector2.ZERO
		for i: int in kind[1]:
			var at := Vector2.ZERO
			while true: # They grow in patches. None in the houses or on the road.
				if i % 6 == 0 or at != Vector2.ZERO:
					patch = Vector2(random.randf_range(-72, 72), random.randf_range(-76, 68))
				at = patch + Vector2.from_angle(random.randf() * TAU) * random.randf() * 4.5
				if not (at.x > -18.5 and at.x < 22.5 and at.y > -62.0 and at.y < -2.0) and not (absf(at.x - 2.0) < 5.0 and at.y < 18.0):
					break
			many.set_instance_transform(i, Transform3D(Basis(Vector3.UP, random.randf() * TAU).scaled(Vector3.ONE * random.randf_range(kind[2], kind[3])), Vector3(at.x, 0, at.y)))
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)


## What was built last, without showing it.
func _take_mesh() -> Mesh:
	var made := kit.finish(self)
	remove_child(made)
	made.queue_free()
	return made.mesh


## Cliffs all round, outside of where anyone can get, in layers of their own colours, with rubble at their feet and higher mesas behind them.
func _canyon() -> void:
	var random := RandomNumberGenerator.new()
	random.seed = 21
	for row: Array in [[84.0, 24, 9.0, 17.0, 27.0], [135.0, 18, 24.0, 42.0, 52.0]]: # [how far out, how many, lowest, highest, width]
		for i: int in row[1]:
			var way: float = TAU * i / row[1]
			var out := Vector2.from_angle(way)
			out *= row[0] / maxf(absf(out.x), absf(out.y)) # Round a square.
			var place := Transform3D(Basis(Vector3.UP, random.randf_range(-0.25, 0.25) - way), Vector3(out.x, -1.0, out.y - 4.0))
			var tall := random.randf_range(row[2], row[3])
			var size := Vector3(14.0, 0, row[4])
			var y := 0.0
			for layer: Array in [[0.42, Color("c9805a"), 0.95], [0.14, Color("eabf8c"), 0.97], [0.3, Color("d98f62"), 0.9], [0.14, Color("b56a4c"), 0.97], [0.3, Color("e5ab78"), 0.86]]:
				size.y = tall * layer[0] * random.randf_range(0.8, 1.2)
				if layer[0] == 0.3 and y > tall * 0.7 and random.randf() < 0.35: # Not all have the last one.
					break
				kit.block(&"rock", place.translated_local(Vector3.UP * y), Kit.corners_of(size, Vector2(size.x, size.z) * layer[2]), layer[1])
				y += size.y
				size *= Vector3(layer[2], 1, layer[2]) * random.randf_range(0.86, 0.98) if layer[0] > 0.2 else Vector3(1.02, 1, 1.02)
			if row[1] == 24:
				for k in 4:
					var rubble := random.randf_range(1.2, 3.6)
					kit.block(&"rock", place * Transform3D(Basis(Vector3.UP, random.randf() * TAU), Vector3(-7.0 - random.randf() * 1.5, 0.8, random.randf_range(-12, 12))), Kit.corners_of(Vector3(1.3, 0.8, 1.0) * rubble, Vector2(0.8, 0.6) * rubble), SANDSTONE.darkened(random.randf() * 0.2))
