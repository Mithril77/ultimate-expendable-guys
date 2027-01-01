extends Node3D
## Two rows of five wooden houses along a street that leads into the open ground south of them, and the canyon round it all.

const Kit := preload("res://content/modes/racers/kit.gd")
const BOARDS := preload("res://content/maps/dust_gulch/boards.png")
const ROCK := preload("res://content/maps/dust_gulch/sandstone.png")
const PAINT := preload("res://content/maps/downtown_dash/paint.png")
const FONT := preload("res://core/ui/theme/fonts/pirata_one.ttf")

const HALF := 4.0 ## A house is two tiles wide and deep,
const ROOF := 4.0 ## and one high.
const THICK := 0.2
const TABLE := Vector3(-2.7, 1.0, -2.2) ## The middle of its top, in a house.
const DOOR := 2.5 ## The height of doors and windows.

const WOOD := Color("a98a66")
const TRIM := Color("e0d2b4")
const OLD_WOOD := Color("7d6248")
const IRON := Color("4a4440")
const CACTUS := Color("6d8049")
const BONE := Color("e6dcc0")
const CLOTH := Color("d9cba8")
const SANDSTONE := Color("e0a06c")

## [name, Z, whether it is on the west side, paint, shape of its front]
const HOUSES: Array[Array] = [
	["Saloon", -8, true, Color("b5654a"), 1],
	["Bank", -20, true, Color("cdbb94"), 2],
	["Sheriff", -32, true, Color("8a8f86"), 0],
	["Hotel", -44, true, Color("c99a55"), 1],
	["Smithy", -56, true, Color("8c6a4e"), 2],
	["Undertaker", -8, false, Color("77706d"), 2],
	["Barber", -20, false, Color("c7c3b2"), 0],
	["General Store", -32, false, Color("7f9276"), 1],
	["Gunsmith", -44, false, Color("a5573f"), 0],
	["Stables", -56, false, Color("b08a5c"), 2],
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
	kit = Kit.new({boards = BOARDS, rock = ROCK, paint = PAINT})
	add_child(kit.body)
	for house in HOUSES:
		_house(place_of(house), house[0], house[3], house[4])
		kit.finish(self)
	for thing in THINGS:
		call("_" + thing[0], Transform3D(Basis(Vector3.UP, deg_to_rad(thing[3])), Vector3(thing[1], 0, thing[2])), float(thing[4]))
	kit.finish(self)
	_canyon()
	kit.finish(self, false)


## The middle of a house's floor, turned to face the street.
static func place_of(house: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, PI / 2.0 if house[2] else -PI / 2.0), Vector3(-12 if house[2] else 16, 0, house[1]))


## A box to see and to bump into.
func _box(look: StringName, place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(look, place, at, size, tint)
	kit.solid_box(place, at, size)


# --- Houses. They face +Z of `place`. ---

func _house(place: Transform3D, title: String, tint: Color, shape: int) -> void:
	_box(&"boards", place, Vector3.ZERO, Vector3(HALF * 2.0, 0.1, HALF * 2.0), WOOD)
	_box(&"boards", place, Vector3(0, ROOF - THICK, 0), Vector3(HALF * 2.0, THICK, HALF * 2.0), OLD_WOOD)
	_wall(place, 0.0, tint, [[-3.1, -1.7, 1.1], [-0.8, 0.8, 0.0], [1.7, 3.1, 1.1]])
	_wall(place, PI / 2.0, tint, [[-0.8, 0.8, 1.1]])
	_wall(place, -PI / 2.0, tint, [[-0.8, 0.8, 1.1]])
	_wall(place, PI, tint, [[1.0, 2.6, 0.0]])
	for x: float in [-1.0, 1.0]:
		for z: float in [-1.0, 1.0]:
			kit.box(&"boards", place, Vector3(x * 3.92, 0, z * 3.92), Vector3(0.26, ROOF - 0.01, 0.26), TRIM)
	_front(place, title, tint, shape)
	_porch(place, tint)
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
		_box(&"boards", place, Vector3((from + hole[0]) / 2.0, 0, z), Vector3(hole[0] - from, DOOR, THICK), tint)
		from = hole[1]
		var wide: float = hole[1] - hole[0]
		if wide <= 0.0:
			continue
		var middle: float = (hole[0] + hole[1]) / 2.0
		if hole[2] > 0.0:
			_box(&"boards", place, Vector3(middle, 0, z), Vector3(wide, hole[2], THICK), tint)
			kit.box(&"boards", place, Vector3(middle, hole[2] - 0.08, z + 0.05), Vector3(wide + 0.3, 0.1, THICK + 0.1), TRIM)
		for x: float in [hole[0] - 0.07, hole[1] + 0.07]:
			kit.box(&"boards", place, Vector3(x, hole[2], z), Vector3(0.14, DOOR - hole[2], THICK + 0.08), TRIM)
		kit.box(&"boards", place, Vector3(middle, DOOR, z), Vector3(wide + 0.3, 0.16, THICK + 0.08), TRIM)
	_box(&"boards", place, Vector3(0, DOOR, z), Vector3(half * 2.0, ROOF - THICK - DOOR, THICK), tint)


## The tall false front with the name on it: flat, stepped or peaked.
func _front(place: Transform3D, title: String, tint: Color, shape: int) -> void:
	var at := Vector3(0, 3.3, HALF + 0.1)
	var top: float = [6.2, 5.6, 5.6][shape]
	_box(&"boards", place, at, Vector3(8.3, top - at.y, THICK), tint)
	kit.box(&"boards", place, Vector3(0, top, at.z), Vector3(8.6, 0.18, 0.44), TRIM)
	if shape == 1:
		_box(&"boards", place, Vector3(0, top + 0.18, at.z), Vector3(4.6, 1.0, THICK), tint)
		kit.box(&"boards", place, Vector3(0, top + 1.18, at.z), Vector3(4.9, 0.18, 0.44), TRIM)
	elif shape == 2:
		var peak := Kit.corners_of(Vector3(7.0, 1.3, THICK), Vector2(0.9, THICK))
		kit.block(&"boards", place.translated_local(Vector3(0, top + 0.18, at.z)), peak, tint)
		kit.solid(place.translated_local(Vector3(0, top + 0.18, at.z)), peak)
	kit.box(&"boards", place, Vector3(0, 4.15, at.z + 0.13), Vector3(5.6, 1.15, 0.1), OLD_WOOD)
	var text := Label3D.new()
	text.text = title
	text.font = FONT
	text.font_size = 96
	text.pixel_size = 0.0088
	text.modulate = Color("f0dfb4")
	text.outline_size = 0
	text.shaded = true
	text.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	text.transform = place.translated_local(Vector3(0, 4.72, at.z + 0.2))
	add_child(text)


func _porch(place: Transform3D, tint: Color) -> void:
	_box(&"boards", place, Vector3(0, 0, HALF + 1.3), Vector3(HALF * 2.0, 0.1, 2.6), WOOD)
	_box(&"boards", place, Vector3(0, 2.9, HALF + 1.4), Vector3(8.4, 0.12, 2.8), tint.darkened(0.25))
	for x: float in [-3.8, -1.5, 1.5, 3.8]:
		_box(&"boards", place, Vector3(x, 0.1, HALF + 2.4), Vector3(0.18, 2.8, 0.18), TRIM)
	for x: float in [-2.65, 2.65]:
		_box(&"boards", place, Vector3(x, 0.8, HALF + 2.4), Vector3(2.3, 0.1, 0.1), TRIM)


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
