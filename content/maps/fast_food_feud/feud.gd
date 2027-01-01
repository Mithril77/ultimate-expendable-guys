extends "res://content/maps/farm/field.gd"
## Two rival burger places across a highway from each other: Ivory Keep, a little white castle, in the west, and Colby's, with its
## blue roof and frozen custard, in the east. A truck of each stands in the middle of the highway. Everything that
## matters in a fight is the same for both, turned half round the middle of the map.

const Kit := preload("res://content/modes/racers/kit.gd")
const Street := preload("res://content/maps/downtown_dash/street.gd")
const TEXTURES: Dictionary[StringName, Texture2D] = {
	&"asphalt": preload("res://content/maps/downtown_dash/asphalt.png"), &"pavement": preload("res://content/maps/downtown_dash/pavement.png"),
	&"paint": preload("res://content/maps/downtown_dash/paint.png"), &"boards": preload("res://content/maps/dust_gulch/boards.png"),
	&"brick": preload("res://content/maps/fast_food_feud/brick.png"), &"signs": preload("res://content/maps/fast_food_feud/feud_signs.png"),
}

const ROAD := 12.0 ## From the middle of the highway to its edge.
const LOT := Rect2(16, -24, 32, 48) ## Colby's. The other is its mirror image.
const FRONT := 28.0 ## From the middle of the highway to the front doors.
const HALF := Vector2(8, 6) ## Of a restaurant: to its sides, and to its front and back.
const THICK := 0.2
const DOOR := 2.8 ## The height of doors and windows.
const ROOF := 4.0
const TRUCK := 4.5 ## From the middle of the highway to the trucks standing on it.

## Where things are in feud_signs.png, in metres.
const SIGN_SHEET := 16.0
const COLBYS := {name = "Colby's", sign = Rect2(0, 0, 8, 4), side = Rect2(0, 4, 12, 3), menu = Rect2(0, 10, 6, 2), wall = Color("eadcc0"), trim = Color("2a5596"), floor = Color("8fb0d0"), cab = Color("2a5596")}
const KEEP := {name = "Ivory Keep", sign = Rect2(8, 0, 8, 4), side = Rect2(0, 7, 12, 3), menu = Rect2(6, 10, 6, 2), wall = Color("dcd8cc"), trim = Color("a8342f"), floor = Color("c4605a"), cab = Color("a8342f")}
const EXIT := Rect2(0, 12, 8, 3)

const WHITE := Color("e2ddd0")
const YELLOW := Color("e3b23c")
const STEEL := Color("a9aeb4")
const IRON := Color("3a3c42")
const DARK := Color("2b2d33")
const GLASS := Color("33424f")
const WOOD := Color("a97c50")
const CUSTARD := Color("f3e2b4")
const STONE := Color("c9b79a")

## In the eastern lanes, and again in the western ones, turned half round: [what, X, Z, degrees to the left, which paint].
const TRAFFIC: Array[Array] = [
	["car", 3.9, -12, 8, 0], ["van", 8.6, 4, 0, 2], ["taxi", 4.4, 14, 24, 0], ["car", 8.4, -21, -6, 3], ["cones", 5.5, 10, 0, 0], ["car", 8.8, 24, 3, 5],
	["car", 25, 20, 0, 1], ["car", 37, 20, 180, 4], ["car", 31, -20, 180, 2], ["van", 42, -20, 0, 0],
]

var kit: Kit


func _ready() -> void:
	_rng.seed = 42
	kit = Kit.new(TEXTURES)
	add_child(kit.body)
	_pave()
	_restaurant(Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(-FRONT - HALF.y, 0, 0)), KEEP)
	kit.finish(self)
	_restaurant(Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(FRONT + HALF.y, 0, 0)), COLBYS)
	kit.finish(self)
	_semi(Transform3D(Basis.IDENTITY, Vector3(-TRUCK, 0, 0)), COLBYS)
	_semi(Transform3D(Basis(Vector3.UP, PI), Vector3(TRUCK, 0, 0)), KEEP)
	# More of them, jackknifed across both ends of the road.
	_semi(Transform3D(Basis(Vector3.UP, PI / 2.0 + 0.12), Vector3(1, 0, -37)), KEEP)
	_semi(Transform3D(Basis(Vector3.UP, -PI / 2.0 + 0.12), Vector3(-1, 0, 37)), COLBYS)
	kit.finish(self)
	_fill_road()
	_surround()
	kit.finish(self)
	_plant_trees()


## To see and to bump into.
func _box(look: StringName, place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(look, place, at, size, tint)
	kit.solid_box(place, at, size)


func _slab(look: StringName, place: Transform3D, corners: PackedVector3Array, tint: Color) -> void:
	kit.block(look, place, corners, tint)
	kit.solid(place, corners)


## A picture from feud_signs.png, seen from +Z of `place`, with its middle there.
func _picture(place: Transform3D, size: Vector2, from: Rect2) -> void:
	var at: Array[Vector3] = []
	var spots: Array[Vector2] = []
	for corner: Vector2 in [Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)]:
		at.append(place * Vector3((corner.x - 0.5) * size.x, (0.5 - corner.y) * size.y, 0))
		spots.append((from.position + corner * from.size) / SIGN_SHEET * Kit.TEXTURE_SIZE)
	kit.face(&"signs", at, place.basis.z, Color.WHITE, spots)


func _turned(place: Transform3D, angle: float, at: Vector3) -> Transform3D:
	return place * Transform3D(Basis(Vector3.UP, angle), at)


func _upright(place: Transform3D, at: Vector3) -> Transform3D: # For a drum that stands on its end.
	return place * Transform3D(Basis(Vector3.BACK, PI / 2.0), at)


# --- The ground ---

func _flat(look: StringName, area: Rect2, y: float, tint := Color.WHITE) -> void:
	kit.ground(look, [Vector3(area.position.x, y, area.end.y), Vector3(area.end.x, y, area.end.y), Vector3(area.end.x, y, area.position.y), Vector3(area.position.x, y, area.position.y)], tint)


func _pave() -> void:
	for i in 14: # Far off both ways.
		_flat(&"asphalt", Rect2(-ROAD, -280 + i * 40, ROAD * 2.0, 40), 0.0)
	for side: float in [-1.0, 1.0]:
		for line: Array in [[1.3, YELLOW], [10.7, WHITE]]:
			_flat(&"paint", Rect2(side * line[0] - 0.08, -280, 0.16, 560), 0.02, line[1].darkened(0.12))
		for i in 70:
			_flat(&"paint", Rect2(side * 6.0 - 0.08, -280 + i * 8, 0.16, 3), 0.02, WHITE.darkened(0.12))
		var lot := LOT if side > 0.0 else Rect2(-LOT.end.x, LOT.position.y, LOT.size.x, LOT.size.y)
		_flat(&"asphalt", lot, 0.0, Color("e2dfd8"))
		_flat(&"asphalt", Rect2(side * 14.0 - 2.0, -8, 4, 16), 0.0) # The way in.
		for end: float in [-1.0, 1.0]: # Parking spaces.
			for i in 9:
				_flat(&"paint", Rect2(side * (19.0 + i * 3.0) - 0.06, end * 20.0 - 2.6, 0.12, 5.2), 0.02, WHITE.darkened(0.1))
	_flat(&"pavement", Rect2(-0.9, -280, 1.8, 560), 0.01, STONE)


# --- The restaurants. They face +Z of `place`, and its origin is the middle of their floor. ---

func _restaurant(place: Transform3D, style: Dictionary) -> void:
	_box(&"paint", place, Vector3.ZERO, Vector3(HALF.x * 2.0, 0.1, HALF.y * 2.0), WHITE)
	for x in 16:
		for z in 12:
			if (x + z) % 2:
				var at := place * Vector3(x - 7.5, 0.11, z - 5.5)
				_flat(&"paint", Rect2(at.x - 0.5, at.z - 0.5, 1, 1), 0.11, style.floor)
	_box(&"paint", place, Vector3(0, ROOF - THICK, 0), Vector3(HALF.x * 2.0, THICK, HALF.y * 2.0), WHITE)
	# Ways in: the front door and windows, a side door, the drive-through window and the back door.
	_wall(place, 0.0, HALF, style, [[-6.3, -2.6, 0.9], [-1.1, 1.1, 0.0], [2.6, 6.3, 0.9]])
	_wall(place, PI, HALF, style, [[-0.9, 0.9, 0.0]])
	_wall(place, -PI / 2.0, Vector2(HALF.y - THICK, HALF.x), style, [[1.1, 2.9, 0.0]])
	_wall(place, PI / 2.0, Vector2(HALF.y - THICK, HALF.x), style, [[2.4, 4.6, 1.0]])
	_furnish(place, style)
	# Over the door.
	_box(&"brick", place, Vector3(0, ROOF, HALF.y - 0.3), Vector3(5.6, 2.9, 1.0), style.wall)
	_picture(place.translated_local(Vector3(0, ROOF + 1.45, HALF.y + 0.23)), Vector2(5.0, 2.5), style.sign)
	if style == KEEP:
		_crown_keep(place, style)
	else:
		_crown_colbys(place, style)
	# The menu at the drive-through, and the bins round the back.
	var order := _turned(place, PI / 2.0, Vector3(HALF.x + 3.2, 0, -3.5))
	_box(&"paint", order, Vector3(0, 0, -0.2), Vector3(3.3, 2.3, 0.3), style.trim)
	_picture(order.translated_local(Vector3(0, 1.5, -0.04)), Vector2(3.0, 1.0), style.menu)
	# The tall sign by the road.
	var pole := _turned(place, PI / 2.0, Vector3(22, 0, 16.5))
	for x: float in [-1.6, 1.6]:
		_box(&"paint", pole, Vector3(x, 0, 0), Vector3(0.4, 7.0, 0.4), STEEL)
	_box(&"paint", pole, Vector3(0, 7.0, 0), Vector3(8.4, 4.4, 0.6), style.trim)
	for turn: float in [0.0, PI]:
		_picture(_turned(pole, turn, Vector3(0, 9.2, 0.31 if turn == 0.0 else -0.31)), Vector2(8, 4), style.sign)
	var lamp := OmniLight3D.new()
	lamp.transform = place.translated_local(Vector3(0, 3.1, 0.5))
	lamp.light_color = Color(1, 0.92, 0.78)
	lamp.light_energy = 1.6
	lamp.omni_range = 11.0
	add_child(lamp)


## One side, turned `turn` from the front. `size` is half its length and how far out it stands. Each hole is [from, to, height of its sill].
func _wall(restaurant: Transform3D, turn: float, size: Vector2, style: Dictionary, holes: Array) -> void:
	var place := _turned(restaurant, turn, Vector3.ZERO)
	var z := size.y - THICK / 2.0
	var from := -size.x
	for hole: Array in holes + [[size.x, size.x, 0.0]]:
		_brick(place, Vector3((from + hole[0]) / 2.0, 0, z), Vector3(hole[0] - from, DOOR, THICK), style)
		from = hole[1]
		var wide: float = hole[1] - hole[0]
		if wide <= 0.0:
			continue
		var middle: float = (hole[0] + hole[1]) / 2.0
		if hole[2] > 0.0:
			_brick(place, Vector3(middle, 0, z), Vector3(wide, hole[2], THICK), style)
			kit.box(&"paint", place, Vector3(middle, hole[2] - 0.06, z), Vector3(wide + 0.3, 0.08, THICK + 0.16), style.trim)
		for x: float in [hole[0] + 0.03, hole[1] - 0.03]:
			kit.box(&"paint", place, Vector3(x, hole[2], z), Vector3(0.14, DOOR - hole[2], THICK + 0.08), style.trim)
		if style == COLBYS and wide > 1.5: # Awnings, where the Keep has nothing.
			kit.block(&"paint", place.translated_local(Vector3(middle, DOOR - 0.1, size.y + 0.5)), Kit.corners_of(Vector3(wide + 0.5, 0.55, 1.0), Vector2(wide + 0.5, 0.1), Vector2(0, -0.45)), style.trim)
	_brick(place, Vector3(0, DOOR, z), Vector3(size.x * 2.0, ROOF - THICK - DOOR, THICK), style)
	kit.box(&"paint", place, Vector3(0, 3.45, size.y), Vector3(size.x * 2.0 + 0.1, 0.3, 0.08), style.trim)


## A piece of wall: brick outside, painted inside.
func _brick(place: Transform3D, at: Vector3, size: Vector3, style: Dictionary) -> void:
	kit.box(&"brick", place, at + Vector3.BACK * 0.04, Vector3(size.x, size.y, THICK - 0.08), style.wall)
	kit.box(&"paint", place, at + Vector3.FORWARD * 0.06, Vector3(size.x, size.y, 0.08), style.wall.lerp(WHITE, 0.5))
	kit.solid_box(place, at, size)


func _furnish(place: Transform3D, style: Dictionary) -> void:
	# The counter, with its tills, and the menu over it.
	_box(&"paint", place, Vector3(0, 0.1, -1.7), Vector3(9.0, 0.95, 0.8), style.trim)
	kit.box(&"paint", place, Vector3(0, 1.05, -1.7), Vector3(9.2, 0.07, 0.95), STEEL)
	for x: float in [-2.6, 2.6]:
		kit.box(&"paint", place, Vector3(x, 1.12, -1.75), Vector3(0.5, 0.18, 0.5), DARK)
		kit.box(&"paint", place * Transform3D(Basis(Vector3.RIGHT, 0.3), Vector3(x, 1.28, -1.8)), Vector3.ZERO, Vector3(0.46, 0.34, 0.06), GLASS)
	kit.box(&"paint", place, Vector3(0, 2.2, -2.1), Vector3(4.8, 1.58, 0.12), DARK)
	_picture(place.translated_local(Vector3(0, 2.99, -2.03)), Vector2(4.56, 1.52), style.menu)
	# The kitchen: a grill and fryers under a hood, and a fridge.
	_box(&"paint", place, Vector3(4.2, 0.1, -5.35), Vector3(5.0, 0.9, 0.9), STEEL)
	kit.box(&"paint", place, Vector3(3.0, 1.0, -5.35), Vector3(2.2, 0.04, 0.7), DARK)
	for x: float in [4.8, 5.7]:
		kit.box(&"paint", place, Vector3(x, 1.0, -5.35), Vector3(0.7, 0.03, 0.6), YELLOW.darkened(0.3))
	for i in 6: # Burgers on the grill, round or square.
		var spot := place.translated_local(Vector3(2.3 + i % 3 * 0.6, 1.06, -5.52 + i / 3 * 0.34))
		if style == KEEP:
			kit.box(&"paint", spot, Vector3.ZERO, Vector3(0.18, 0.05, 0.18), Color("6b3d28"))
		else:
			kit.drum(&"paint", _upright(spot, Vector3.ZERO), 0.13, 0.06, Color("6b3d28"))
	kit.block(&"paint", place.translated_local(Vector3(4.2, 2.6, -5.3)), Kit.corners_of(Vector3(5.0, 0.9, 1.0), Vector2(3.6, 0.6)), STEEL.darkened(0.15))
	_box(&"paint", place, Vector3(-4.4, 0.1, -5.35), Vector3(3.4, 2.3, 0.9), STEEL.lightened(0.25))
	for x: float in [-4.5, -4.3]:
		kit.box(&"paint", place, Vector3(x, 1.0, -4.88), Vector3(0.05, 0.7, 0.06), IRON)
	# A booth in both front corners.
	for side: float in [-1.0, 1.0]:
		_box(&"paint", place, Vector3(side * 6.3, 0.75, 4.7), Vector3(0.9, 0.08, 1.7), WHITE)
		kit.box(&"paint", place, Vector3(side * 6.3, 0.1, 4.7), Vector3(0.14, 0.65, 0.14), IRON)
		for way: float in [-1.0, 1.0]:
			_box(&"paint", place, Vector3(side * 6.3 + way * 0.95, 0.1, 4.7), Vector3(0.6, 0.45, 1.7), style.trim)
			_box(&"paint", place, Vector3(side * 6.3 + way * 1.2, 0.55, 4.7), Vector3(0.14, 0.6, 1.7), style.trim.lightened(0.15))
		kit.box(&"paint", place, Vector3(side * 4.0, 3.74, 1.5), Vector3(2.4, 0.06, 0.6), Color("fff6dc"))


## Battlements all round, and a tower at both front corners.
func _crown_keep(place: Transform3D, style: Dictionary) -> void:
	for side: Array in [[0.0, HALF], [PI, HALF], [PI / 2.0, Vector2(HALF.y, HALF.x)], [-PI / 2.0, Vector2(HALF.y, HALF.x)]]:
		var at := _turned(place, side[0], Vector3.ZERO).translated_local(Vector3(0, ROOF, side[1].y - 0.15))
		_battlements(at, side[1].x * 2.0, style.wall)
	_battlements(place.translated_local(Vector3(0, ROOF + 2.9, HALF.y + 0.05)), 5.6, style.wall)
	for x: float in [-1.0, 1.0]:
		var tower := place.translated_local(Vector3(x * 8.7, 0, HALF.y + 0.7))
		_tower(tower, 1.5, 0.0, 6.2, style.wall)
		_tower(tower, 1.56, 5.0, 0.3, style.trim)
		_tower(tower, 1.75, 6.2, 0.4, style.wall)
		for i in 8:
			_box(&"brick", _turned(tower, i * PI / 4.0, Vector3.ZERO), Vector3(0, 6.6, 1.5), Vector3(0.6, 0.6, 0.3), style.wall)
		kit.box(&"paint", tower, Vector3(0, 6.6, 0), Vector3(0.1, 3.0, 0.1), IRON)
		kit.block(&"paint", tower * Transform3D(Basis(Vector3.BACK, -PI / 2.0), Vector3(0.05, 9.2, 0)), Kit.corners_of(Vector3(0.8, 1.5, 0.04), Vector2(0.05, 0.04)), style.trim)


func _battlements(place: Transform3D, long: float, tint: Color) -> void:
	_box(&"brick", place, Vector3.ZERO, Vector3(long, 0.5, 0.3), tint)
	var count := int(long / 1.6)
	for i in count:
		_box(&"brick", place, Vector3((i - (count - 1) / 2.0) * long / count, 0.5, 0), Vector3(0.9, 0.6, 0.3), tint)


func _tower(place: Transform3D, radius: float, foot: float, tall: float, tint: Color) -> void:
	kit.drum(&"brick", _upright(place, Vector3.UP * (foot + tall / 2.0)), radius, tall, tint)
	var corners := PackedVector3Array()
	for i in 8:
		for y: float in [foot, foot + tall]:
			corners.append(Vector3(cos(TAU * (i + 0.5) / 8.0) * radius, y, sin(TAU * (i + 0.5) / 8.0) * radius))
	kit.solid(place, corners)


## A blue roof that slopes up all round to a flat top, stone at the corners, and a giant frozen custard.
func _crown_colbys(place: Transform3D, style: Dictionary) -> void:
	_slab(&"boards", place.translated_local(Vector3.UP * ROOF), Kit.corners_of(Vector3(17.6, 1.5, 13.2), Vector2(14.4, 9.6)), style.trim.lightened(0.12))
	_slab(&"boards", place.translated_local(Vector3(0, ROOF + 2.9, HALF.y - 0.3)), Kit.corners_of(Vector3(6.4, 1.1, 1.6), Vector2(0.3, 1.6)), style.trim.lightened(0.12))
	for x: float in [-1.0, 1.0]:
		for z: float in [-1.0, 1.0]:
			_box(&"brick", place, Vector3(x * 7.95, 0, z * 5.95), Vector3(0.7, ROOF, 0.7), STONE.darkened(0.25))
	var cone := place.translated_local(Vector3(0, ROOF + 1.5, 0))
	_slab(&"boards", cone, Kit.corners_of(Vector3(1.0, 5.6, 1.0), Vector2(3.0, 3.0)), Color("d09a58"))
	kit.drum(&"boards", _upright(cone, Vector3.UP * 5.5), 2.0, 0.7, Color("d09a58"))
	for swirl: Array in [[5.8, 2.3, 1.0], [6.7, 1.9, 0.95], [7.55, 1.45, 0.9], [8.35, 0.95, 0.8]]: # How high, how wide and how thick.
		var at := _turned(cone, swirl[0], Vector3.UP * swirl[0])
		kit.drum(&"paint", _upright(at, Vector3.UP * swirl[2] * 0.5), swirl[1], swirl[2] * 0.6, CUSTARD)
		kit.drum(&"paint", _upright(at, Vector3.UP * swirl[2] * 0.5), swirl[1] * 0.86, swirl[2], CUSTARD.darkened(0.08))
		kit.solid_box(at, Vector3.ZERO, Vector3(swirl[1] * 1.7, swirl[2], swirl[1] * 1.7))
	_slab(&"paint", cone.translated_local(Vector3.UP * 9.1), Kit.corners_of(Vector3(0.9, 1.0, 0.9), Vector2(0.1, 0.1), Vector2(0.25, 0)), CUSTARD)


# --- The road ---

## A truck, 16 m long, with -Z ahead and its origin in the middle. Nobody gets through under it.
func _semi(place: Transform3D, style: Dictionary) -> void:
	kit.box(&"paint", place, Vector3(0, 1.0, 2.0), Vector3(2.6, 3.0, 12.0), WHITE)
	kit.box(&"paint", place, Vector3(0, 0.35, 1.0), Vector3(2.3, 0.7, 7.0), IRON)
	kit.box(&"paint", place, Vector3(0, 0.55, -4.2), Vector3(1.2, 0.4, 7.0), DARK)
	for side: float in [-1.0, 1.0]:
		_picture(_turned(place, side * PI / 2.0, Vector3(side * 1.315, 2.5, 2.0)), Vector2(11.2, 2.8), style.side)
		for z: float in [-7.0, -4.3, -3.1, 5.6, 6.8]:
			kit.drum(&"paint", place.translated_local(Vector3(side * 1.05, 0.5, z)), 0.5, 0.45, DARK)
			kit.drum(&"paint", place.translated_local(Vector3(side * 1.29, 0.5, z)), 0.26, 0.03, STEEL, 6)
		kit.drum(&"paint", _upright(place, Vector3(side * 1.32, 2.4, -4.35)), 0.11, 3.4, STEEL)
		kit.box(&"paint", place, Vector3(side * 0.85, 1.0, -8.03), Vector3(0.4, 0.3, 0.08), Color("fff0c0"))
		kit.box(&"paint", place, Vector3(side * 1.0, 1.0, 8.02), Vector3(0.3, 0.2, 0.06), Color("c23a30"))
		kit.box(&"paint", place, Vector3(side * 1.21, 2.0, -5.5), Vector3(0.04, 0.85, 0.9), GLASS)
	kit.box(&"paint", place, Vector3(0, 0.6, -5.3), Vector3(2.4, 2.1, 1.6), style.cab)
	kit.block(&"paint", place.translated_local(Vector3(0, 2.7, -5.3)), Kit.corners_of(Vector3(2.4, 0.9, 1.6), Vector2(2.2, 1.0), Vector2(0, 0.3)), style.cab)
	kit.box(&"paint", place, Vector3(0, 1.95, -6.1), Vector3(2.1, 0.75, 0.06), GLASS)
	kit.block(&"paint", place.translated_local(Vector3(0, 0.6, -7.0)), Kit.corners_of(Vector3(2.1, 1.25, 2.0), Vector2(1.9, 1.9)), style.cab)
	kit.box(&"paint", place, Vector3(0, 0.75, -8.0), Vector3(1.1, 0.9, 0.06), STEEL)
	kit.box(&"paint", place, Vector3(0, 0.3, -8.0), Vector3(2.4, 0.35, 0.25), STEEL)
	kit.solid_box(place, Vector3(0, 0, 2.0), Vector3(2.6, 4.0, 12.0))
	kit.solid_box(place, Vector3(0, 0, -5.05), Vector3(2.4, 3.5, 2.1))
	kit.solid_box(place, Vector3(0, 0, -7.05), Vector3(2.2, 1.85, 2.1))


func _fill_road() -> void:
	var cars := Street.new() # It knows how to make all sorts of them.
	cars.kit = kit
	for thing in TRAFFIC:
		for turn: float in [0.0, PI]:
			cars.call("_" + thing[0], Transform3D(Basis(Vector3.UP, turn)) * Transform3D(Basis(Vector3.UP, deg_to_rad(thing[3])), Vector3(thing[1], 0, thing[2])), thing[4])
	for side: float in [-1.0, 1.0]:
		for z: float in [6, 10, 14, 22, 26, 30]: # Down the middle, with gaps to run through.
			cars.call(&"_barrier", Transform3D(Basis.IDENTITY, Vector3(0, 0, side * z)), 0)
		for i in 7:
			cars.call(&"_barrier", Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3((i - 3) * 3.5, 0, side * 32.0)), 0)
		cars.call(&"_dumpster", Transform3D(Basis.IDENTITY, Vector3(side * 45.5, 0, side * -9.0)), 0)
		cars.call(&"_dumpster", Transform3D(Basis.IDENTITY, Vector3(side * 45.5, 0, side * -12.5)), 0)
	cars.free()
	# The sign over the road.
	var sign := Transform3D(Basis.IDENTITY, Vector3(0, 0, -28))
	for x: float in [-12.8, 12.8]:
		_box(&"paint", sign, Vector3(x, 0, 0), Vector3(0.4, 8.0, 0.4), STEEL)
	_box(&"paint", sign, Vector3(0, 7.2, 0), Vector3(25.2, 0.3, 0.3), STEEL)
	kit.box(&"paint", sign, Vector3(0, 5.6, 0), Vector3(8.1, 3.1, 0.16), IRON)
	for turn: float in [0.0, PI]:
		_picture(_turned(sign, turn, Vector3(0, 7.15, 0.17 if turn == 0.0 else -0.17)), Vector2(8, 3), EXIT)


## Guard rails where the map ends, and lamps.
func _surround() -> void:
	for side: float in [-1.0, 1.0]:
		_rail(Vector3(side * 48.7, 0, -32.6), Vector3(side * 48.7, 0, 32.6))
		for end: float in [-1.0, 1.0]:
			_rail(Vector3(side * 12.6, 0, end * 32.6), Vector3(side * 48.7, 0, end * 32.6))
			var lamp := Transform3D(Basis.IDENTITY, Vector3(side * 47.0, 0, end * 17.0))
			_box(&"paint", lamp, Vector3.ZERO, Vector3(0.25, 7.0, 0.25), IRON)
			kit.box(&"paint", lamp, Vector3(-side * 0.9, 6.9, 0), Vector3(2.0, 0.14, 0.4), Color("ffe9b0"))


func _rail(from: Vector3, to: Vector3) -> void:
	var long := from.distance_to(to)
	var place := Transform3D(Basis(Vector3.UP, 0.0 if is_zero_approx(from.z - to.z) else PI / 2.0), (from + to) / 2.0)
	for y: float in [0.45, 0.65]:
		kit.box(&"paint", place, Vector3(0, y, 0), Vector3(long, 0.14, 0.08), STEEL)
	for i in int(long / 3.0) + 1:
		kit.box(&"paint", place, Vector3((i / floorf(long / 3.0) - 0.5) * long, 0, 0.08), Vector3(0.12, 0.8, 0.12), IRON)


# --- Round it all ---

func _plant_trees() -> void:
	var trunks: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	while trunks.size() < 60:
		var at := Vector3(_rng.randf_range(-130, 130), 0, _rng.randf_range(-130, 130))
		if absf(at.x) < 20.0 or absf(at.x) < 56.0 and absf(at.z) < 40.0:
			continue
		var size := _rng.randf_range(0.9, 1.6)
		trunks.append(Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * size), at))
		for k in 5:
			var out := Vector3(1.5, 0, 0).rotated(Vector3.UP, k * TAU / 4.0) if k < 4 else Vector3.UP * 1.5
			leaves.append(_somehow(at + (out + Vector3.UP * (4.4 + _rng.randf())) * size, 1.6 * size, 2.2 * size))
	_scatter(preload("res://content/maps/farm/trunk.obj"), _textured(preload("res://content/maps/farm/trunk.png")), trunks, true)
	_scatter(PUFF, _leafy(1.0, 13.0, 0.12), leaves, true)
	var hills: Array[Transform3D] = []
	for i in 34:
		var way := (i + 0.5) * TAU / 34.0
		hills.append(Transform3D(Basis.from_scale(Vector3(_rng.randf_range(38, 62), _rng.randf_range(12, 26), _rng.randf_range(38, 62))), Vector3(cos(way), 0, sin(way)) * _rng.randf_range(270, 320)))
	_scatter(PUFF, _leafy(-10.0, 50.0, 0.0), hills, false)
