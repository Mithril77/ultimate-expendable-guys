extends RefCounted
## What stands in the houses. The solid parts are in the same places in all of them, against the walls, so that no house is better than
## another and nothing is in the way: tall along the back, the weapon's table on the left, something low on the right, and the two front
## corners. What they look like suits the house. Everything else is only to look at. Nothing looks like a weapon that can be taken.

const Kit := preload("res://content/modes/racers/kit.gd")
const BACK := Vector3(2.0, 0.1, -3.55) ## The middle of where each goes, on the floor.
const BACK_SIZE := Vector3(3.4, 2.3, 0.5)
const SIDE := Vector3(3.45, 0.1, 0.2)
const SIDE_SIZE := Vector3(0.7, 0.9, 2.6)
const CORNER := Vector3(3.35, 0.1, 3.35)

const WOOD := Color("a98a66")
const PALE := Color("d9ba8c")
const DARK := Color("6b4f3a")
const IRON := Color("4a4440")
const BRASS := Color("c29a4a")
const PAPER := Color("dccfa6")
const CLOTH := Color("d9cba8")
const RED := Color("8f3d33")
const GLASS: Array[Color] = [Color("5d7a4c"), Color("8a5a2e"), Color("b9b49c"), Color("7d3a30"), Color("4b6a70")]

var kit: Kit
var barrel: Callable ## Puts one of the town's at a place.
var _random := RandomNumberGenerator.new()


func _init(with: Kit, put_barrel: Callable) -> void:
	kit = with
	barrel = put_barrel


func fill(place: Transform3D, house: Dictionary, table: Vector3) -> void:
	_random.seed = hash(house.name)
	# The table, along the wall.
	_wood(place, table + Vector3.DOWN * 0.1, Vector3(0.85, 0.1, 1.7), PALE)
	for x: float in [-0.3, 0.3]:
		for z: float in [-0.7, 0.7]:
			_wood(place, Vector3(table.x + x, 0.1, z + table.z), Vector3(0.12, 0.8, 0.12), DARK)
	kit.solid_box(place, Vector3(table.x, 0.1, table.z), Vector3(0.85, table.y - 0.1, 1.7))
	kit.solid_box(place, BACK, BACK_SIZE)
	kit.solid_box(place, SIDE, SIDE_SIZE)
	kit.solid_box(place, CORNER, Vector3(0.7, 0.75, 0.7))
	kit.solid_box(place, CORNER * Vector3(-1, 1, 1), Vector3(0.7, 0.75, 0.7))
	_lamp(place)
	# A chair on each side, and a cactus in the corner that is left.
	for chair: Array in [[Vector3(-3.5, 0.1, -1.5), PI / 2.0 - 0.15], [Vector3(-3.5, 0.1, 1.5), PI / 2.0 + 0.2], [Vector3(3.5, 0.1, -1.75), -PI / 2.0 + 0.12]]:
		_chair(place * Transform3D(Basis(Vector3.UP, chair[1]), chair[0]))
		kit.solid_box(place, chair[0], Vector3(0.5, 0.5, 0.5))
	_pot(place.translated_local(Vector3(-3.4, 0.1, -3.4)))
	kit.solid_box(place, Vector3(-3.4, 0.1, -3.4), Vector3(0.5, 1.2, 0.5))
	# Side things look into the room along their own +Z.
	call("_" + (house.name as String).to_snake_case().replace(" ", "_"), place,
		place.translated_local(BACK),
		place * Transform3D(Basis(Vector3.UP, -PI / 2.0), SIDE),
		place.translated_local(CORNER), place.translated_local(CORNER * Vector3(-1, 1, 1)),
		place * Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(-3.78, 1.5, _free(house.left))),
		place * Transform3D(Basis(Vector3.UP, -PI / 2.0), Vector3(3.78, 1.5, _free(house.right))))


## Where a side wall has room for a picture beside its window.
func _free(window: float) -> float:
	return 1.5 if window < -1.0 else 2.1 if window < 1.0 else -0.6


# --- The houses. Each gets its room, the places at the back, the right side and the right and left corners, and the two walls. ---

func _saloon(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, RED)
	_shelves(back, &"bottles")
	_counter(side, DARK)
	for x: float in [-0.9, -0.5, 0.2, 0.9]:
		_mug(side.translated_local(Vector3(x, 0.9, 0.05)))
	_bottle(side.translated_local(Vector3(0.55, 0.9, -0.15)), GLASS[1])
	_stool(right)
	_keg(left)
	_poster(wall, RED)
	_frame(other, Color("7c6a48"))


func _bank(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("4b5f45"))
	# The safe, between two cupboards.
	_paint(back, Vector3.ZERO, Vector3(1.7, 2.1, 0.48), IRON)
	_paint(back, Vector3(0, 0.15, 0.24), Vector3(1.4, 1.8, 0.06), Color("5d5751"))
	_wheel(back.translated_local(Vector3(0.15, 1.05, 0.33)), 0.28, BRASS)
	for y: float in [0.5, 1.5]:
		_paint(back, Vector3(-0.72, y, 0.26), Vector3(0.12, 0.3, 0.1), BRASS)
	for x: float in [-1.28, 1.28]:
		_cupboard(back.translated_local(Vector3(x, 0, 0)), 0.8, 2.2)
	_counter(side, DARK)
	for i in 9: # The teller's grille.
		_paint(side, Vector3(i * 0.3 - 1.2, 0.9, 0.1), Vector3(0.03, 0.7, 0.03), BRASS)
	_paint(side, Vector3(0, 1.6, 0.1), Vector3(2.5, 0.05, 0.06), BRASS)
	for x: float in [-0.75, -0.55, 0.9]:
		kit.drum(&"paint", _up(side.translated_local(Vector3(x, 0.96, 0.25))), 0.07, 0.12, BRASS, 6)
	_sack(right, CLOTH)
	_sack(left, CLOTH)
	_frame(wall, Color("5b6a70"))
	_frame(other, Color("7d5240"))


func _sheriff(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("56636b"))
	# The cell: a bunk behind bars.
	_paint(back, Vector3(0, 0, -0.22), Vector3(3.4, 2.3, 0.04), Color("35302c"))
	_wood(back, Vector3(-0.5, 0.45, -0.05), Vector3(2.0, 0.1, 0.34), DARK)
	_paint(back, Vector3(-0.5, 0.55, -0.05), Vector3(1.9, 0.1, 0.32), CLOTH.darkened(0.2))
	for i in 13:
		_paint(back, Vector3(i * 0.27 - 1.62, 0, 0.2), Vector3(0.05, 2.3, 0.05), IRON)
	for y: float in [0.0, 1.1, 2.22]:
		_paint(back, Vector3(0, y, 0.2), Vector3(3.4, 0.09, 0.08), IRON)
	_paint(back, Vector3(0.95, 0.95, 0.25), Vector3(0.2, 0.28, 0.08), BRASS)
	_desk(side)
	_papers(side.translated_local(Vector3(-0.5, 0.9, 0.05)))
	_mug(side.translated_local(Vector3(0.4, 0.9, 0.1)))
	_stool(right)
	_keg(left)
	for x: float in [-0.5, 0.15]:
		_poster(wall.translated_local(Vector3(x, 0.05 * signf(x), 0)), PAPER)
	_poster(other, PAPER)


func _hotel(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("7a3f3a"))
	# Pigeonholes with the keys.
	_wood(back, Vector3.ZERO, Vector3(3.4, 2.3, 0.3), DARK)
	for x in 7:
		for y in 4:
			_paint(back, Vector3(x * 0.46 - 1.38, 0.35 + y * 0.48, 0.145), Vector3(0.36, 0.36, 0.02), Color("2b211b"))
			if (x * 3 + y * 5) % 4:
				_paint(back, Vector3(x * 0.46 - 1.38, 0.42 + y * 0.48, 0.16), Vector3(0.05, 0.18, 0.03), BRASS)
	_wood(back, Vector3(0, 0, 0.15), Vector3(3.4, 0.28, 0.2), WOOD)
	# A bed.
	_wood(side, Vector3(0, 0.15, 0), Vector3(2.5, 0.22, 0.68), DARK)
	for x: float in [-1.26, 1.26]:
		_wood(side, Vector3(x, 0, 0), Vector3(0.08, 0.95 if x > 0.0 else 0.7, 0.7), DARK)
	_paint(side, Vector3(0, 0.37, 0), Vector3(2.4, 0.2, 0.64), CLOTH)
	_paint(side, Vector3(-0.35, 0.4, 0.01), Vector3(1.65, 0.2, 0.68), Color("5f7264"))
	kit.block(&"paint", side.translated_local(Vector3(0.9, 0.57, 0)), Kit.corners_of(Vector3(0.45, 0.14, 0.52), Vector2(0.32, 0.4)), Color("e6dcc4"))
	_trunk(right)
	_trunk(left)
	_frame(wall, Color("5f7a78"))
	_frame(other, Color("8a6a3c"))


func _smithy(_room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	# The forge, with its hood and a heap of coal.
	kit.box(&"rock", back, Vector3(-0.5, 0, 0), Vector3(2.4, 0.85, 0.5), Color("97877b"))
	_paint(back, Vector3(-0.5, 0.85, 0.02), Vector3(1.5, 0.06, 0.36), Color("e07a2c"))
	for i in 7:
		kit.block(&"paint", back.translated_local(Vector3(i * 0.2 - 1.1, 0.87, 0.05 * sin(i * 3.0))), Kit.corners_of(Vector3(0.18, 0.11, 0.2), Vector2(0.08, 0.1)), Color("2c2624") if i % 3 else Color("f0a848"))
	kit.block(&"rock", back.translated_local(Vector3(-0.5, 1.5, -0.03)), Kit.corners_of(Vector3(2.3, 0.8, 0.44), Vector2(0.9, 0.4)), Color("85776d"))
	kit.box(&"rock", back, Vector3(-0.5, 2.3, -0.05), Vector3(0.8, 1.4, 0.36), Color("85776d"))
	kit.block(&"paint", back.translated_local(Vector3(1.25, 0, 0)), Kit.corners_of(Vector3(0.85, 0.7, 0.48), Vector2(0.4, 0.3)), Color("2c2624"))
	_desk(side)
	_vise(side.translated_local(Vector3(-0.8, 0.9, 0.1)))
	for i in 4:
		_paint(side * Transform3D(Basis(Vector3.UP, 0.25 * sin(i * 4.0)), Vector3(i * 0.28, 0.9, 0)), Vector3.ZERO, Vector3(0.07, 0.05, 0.5), IRON)
	# An anvil on a stump, and a barrel of water.
	kit.drum(&"boards", _up(right.translated_local(Vector3.UP * 0.22)), 0.32, 0.44, DARK)
	_paint(right, Vector3(0, 0.44, 0), Vector3(0.26, 0.14, 0.3), IRON)
	_paint(right, Vector3(0, 0.58, 0), Vector3(0.26, 0.16, 0.62), IRON)
	_keg(left)
	for i in 3:
		_horseshoe(wall.translated_local(Vector3(i * 0.42 - 0.42, 0.1 * (i % 2), 0)))
	for i in 4:
		_paint(other, Vector3(i * 0.22 - 0.33, 0, 0.02), Vector3(0.05, 0.6, 0.04), IRON)
	_wood(other, Vector3(0, 0.6, 0), Vector3(1.1, 0.1, 0.06), DARK)


func _undertaker(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("3d3a42"))
	for i in 3: # Ready to go.
		var at := back.translated_local(Vector3(i * 1.12 - 1.12, 0, 0))
		var tint := [DARK, Color("4a403c"), WOOD.darkened(0.15)][i] as Color
		kit.block(&"boards", at, Kit.corners_of(Vector3(0.55, 1.5, 0.4), Vector2(0.95, 0.4)), tint)
		kit.block(&"boards", at.translated_local(Vector3.UP * 1.5), Kit.corners_of(Vector3(0.95, 0.7, 0.4), Vector2(0.5, 0.4)), tint)
		_paint(at, Vector3(0, 1.2, 0.2), Vector3(0.07, 0.6, 0.03), BRASS)
		_paint(at, Vector3(0, 1.54, 0.2), Vector3(0.32, 0.07, 0.03), BRASS)
	for x: float in [-0.8, 0.8]:
		_wood(side, Vector3(x, 0, 0), Vector3(0.12, 0.42, 0.6), WOOD)
	kit.box(&"boards", side, Vector3(0, 0.42, 0), Vector3(2.3, 0.42, 0.62), DARK)
	_wood(side, Vector3(0, 0.84, 0), Vector3(2.4, 0.06, 0.68), DARK.darkened(0.15))
	for x: float in [-0.7, 0.0, 0.7]:
		_paint(side, Vector3(x, 0.6, 0.32), Vector3(0.24, 0.05, 0.04), BRASS)
	_candles(right)
	_candles(left)
	_frame(wall, Color("57525a"))
	_paint(other, Vector3(0, -0.1, 0), Vector3(0.1, 0.8, 0.05), BRASS)
	_paint(other, Vector3(0, 0.38, 0), Vector3(0.5, 0.1, 0.05), BRASS)


func _barber(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("8b9a98"))
	# Mirrors over a washstand.
	_cupboard(back, 3.4, 0.9)
	for x: float in [-0.85, 0.85]:
		_wood(back, Vector3(x, 1.05, -0.18), Vector3(1.3, 1.2, 0.1), DARK)
		_paint(back, Vector3(x, 1.13, -0.13), Vector3(1.12, 1.04, 0.03), Color("a9c0c2"))
		kit.drum(&"paint", _up(back.translated_local(Vector3(x, 0.95, 0.03))), 0.2, 0.1, Color("e6dfd0"))
	for x: float in [-0.1, 0.05, 0.2, 1.5]:
		_bottle(back.translated_local(Vector3(x, 0.9, 0)), GLASS[_random.randi() % 5])
	# Two chairs, side by side.
	for x: float in [-0.7, 0.7]:
		kit.drum(&"paint", _up(side.translated_local(Vector3(x, 0.2, 0))), 0.16, 0.4, IRON)
		_paint(side, Vector3(x, 0.4, 0), Vector3(0.66, 0.16, 0.64), RED)
		_paint(side, Vector3(x, 0.5, -0.27), Vector3(0.62, 0.72, 0.13), RED)
		for arm: float in [-0.32, 0.32]:
			_wood(side, Vector3(x + arm, 0.56, 0), Vector3(0.08, 0.16, 0.55), DARK)
	_basket(right)
	_basket(left)
	_poster(wall, PAPER)
	_frame(other, Color("7a5548"))


func _general_store(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("7a6a3f"))
	_shelves(back, &"goods")
	_counter(side, WOOD)
	# A pair of scales.
	_paint(side, Vector3(-0.6, 0.9, 0), Vector3(0.3, 0.06, 0.2), BRASS)
	_paint(side, Vector3(-0.6, 0.96, 0), Vector3(0.05, 0.36, 0.05), BRASS)
	_paint(side, Vector3(-0.6, 1.3, 0), Vector3(0.6, 0.04, 0.04), BRASS)
	for x: float in [-0.88, -0.32]:
		kit.drum(&"paint", _up(side.translated_local(Vector3(x, 1.1, 0))), 0.13, 0.04, BRASS)
		_paint(side, Vector3(x, 1.12, 0), Vector3(0.02, 0.2, 0.02), BRASS)
	for x: float in [0.3, 0.55, 0.85]:
		_jar(side.translated_local(Vector3(x, 0.9, -0.05)), GLASS[int(x * 10) % 5])
	_sack(right, CLOTH)
	_sack(left, Color("a98f63"))
	_poster(wall, Color("b9a25e"))
	_poster(other, PAPER)


## His stock is locked away, so that nobody tries to pick it up.
func _gunsmith(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	_rug(room, Color("5c4636"))
	for x: float in [-1.14, 0.0, 1.14]:
		_cupboard(back.translated_local(Vector3(x, 0, 0)), 1.1, 2.25)
		_paint(back, Vector3(x, 1.0, 0.26), Vector3(1.0, 0.07, 0.05), IRON)
		_paint(back, Vector3(x, 0.92, 0.28), Vector3(0.16, 0.2, 0.06), BRASS)
	_desk(side)
	_vise(side.translated_local(Vector3(0.85, 0.9, 0.1)))
	for i in 5: # Cartridge boxes.
		_paint(side, Vector3(i % 3 * 0.24 - 0.95, 0.9 + (i / 3) * 0.13, -0.1), Vector3(0.21, 0.12, 0.16), RED if i % 2 else Color("6d7a4e"))
	_papers(side.translated_local(Vector3(0.15, 0.9, 0.05)))
	_trunk(right)
	_keg(left)
	# A target that has seen use.
	for ring: Array in [[0.46, CLOTH], [0.34, RED], [0.21, CLOTH], [0.09, RED]]:
		kit.drum(&"paint", wall * Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(0, 0.3, 0.1 - ring[0] * 0.15)), ring[0], 0.05, ring[1], 10)
	_poster(other, PAPER)


func _stables(room: Transform3D, back: Transform3D, side: Transform3D, right: Transform3D, left: Transform3D, wall: Transform3D, other: Transform3D) -> void:
	# A hay rack over a manger.
	_wood(back, Vector3.ZERO, Vector3(3.4, 0.7, 0.5), DARK)
	_paint(back, Vector3(0, 0.68, 0), Vector3(3.2, 0.1, 0.38), Color("c9a550"))
	_paint(back, Vector3(0, 1.3, -0.08), Vector3(3.1, 0.75, 0.26), Color("c9a550"))
	for i in 9:
		_wood(back * Transform3D(Basis(Vector3.RIGHT, 0.16), Vector3(i * 0.4 - 1.6, 1.15, 0.05)), Vector3.ZERO, Vector3(0.07, 1.05, 0.07), WOOD)
	for y: float in [1.15, 2.15]:
		_wood(back, Vector3(0, y, 0.05 if y < 2.0 else 0.2), Vector3(3.4, 0.1, 0.1), DARK)
	for bale: Array in [[-0.64, 0.0], [0.64, 0.0]]:
		_paint(side, Vector3(bale[0], 0, 0), Vector3(1.24, 0.6, 0.68), Color("c9a550"))
		for x: float in [-0.35, 0.35]:
			_paint(side, Vector3(bale[0] + x, -0.005, 0), Vector3(0.05, 0.62, 0.7), DARK)
	# A saddle on them.
	kit.block(&"paint", side.translated_local(Vector3(0.1, 0.6, 0)), Kit.corners_of(Vector3(0.75, 0.2, 0.6), Vector2(0.6, 0.3)), Color("6e4329"))
	for x: float in [-0.25, 0.3]:
		_paint(side, Vector3(0.1 + x, 0.76, 0), Vector3(0.1, 0.16, 0.26), Color("5a3520"))
	_sack(right, Color("a98f63"))
	_basket(left)
	for i in 3:
		_horseshoe(wall.translated_local(Vector3(i * 0.42 - 0.42, 0.1, 0)))
	_wood(other, Vector3(0, 0.55, 0), Vector3(1.0, 0.1, 0.08), DARK)
	for x: float in [-0.25, 0.25]: # Reins.
		_paint(other, Vector3(x, -0.05, 0.03), Vector3(0.05, 0.6, 0.03), Color("5a3520"))
	for spot: Vector2 in [Vector2(1, 1.2), Vector2(-1.2, 0.4), Vector2(0.3, -1.2)]: # Straw on the floor.
		_paint(room * Transform3D(Basis(Vector3.UP, spot.x * 2.0), Vector3(spot.x, 0.095, spot.y)), Vector3.ZERO, Vector3(1.3, 0.012, 0.9), Color("b8954a"))


# --- Parts. ---

func _wood(place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(&"boards", place, at, size, tint)


func _paint(place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(&"paint", place, at, size, tint)


func _up(place: Transform3D) -> Transform3D: # For a drum that stands on its end.
	return place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3.ZERO)


## Flat on the floor.
func _rug(room: Transform3D, tint: Color) -> void:
	_paint(room, Vector3(0, 0.095, 0.2), Vector3(3.2, 0.013, 4.4), tint)
	_paint(room, Vector3(0, 0.095, 0.2), Vector3(2.7, 0.018, 3.9), tint.lightened(0.16))
	_paint(room, Vector3(0, 0.095, 0.2), Vector3(2.4, 0.023, 3.6), tint)


## Under the ceiling, over everyone's head.
func _lamp(room: Transform3D) -> void:
	_paint(room, Vector3(0, 3.1, 0), Vector3(0.03, 0.72, 0.03), IRON)
	kit.drum(&"boards", _up(room.translated_local(Vector3(0, 3.08, 0))), 0.55, 0.07, DARK, 10)
	for i in 4:
		var at := Vector3.RIGHT.rotated(Vector3.UP, i * PI / 2.0 + 0.4) * 0.45 + Vector3.UP * 3.11
		_paint(room, at, Vector3(0.07, 0.16, 0.07), CLOTH)
		_paint(room, at + Vector3.UP * 0.16, Vector3(0.04, 0.08, 0.04), Color("ffc65c"))


func _shelves(back: Transform3D, kind: StringName) -> void:
	_wood(back, Vector3(0, 0, -0.21), Vector3(3.4, 2.3, 0.06), DARK)
	for x: float in [-1.67, 0.0, 1.67]:
		_wood(back, Vector3(x, 0, 0), Vector3(0.08, 2.3, 0.46), WOOD)
	for y: float in [0.05, 0.6, 1.15, 1.7, 2.24]:
		_wood(back, Vector3(0, y, 0), Vector3(3.3, 0.06, 0.46), WOOD)
	for y: float in [0.11, 0.66, 1.21, 1.76]:
		for i in 10:
			var at := back.translated_local(Vector3((i - 4.5) * 0.33 + (0.07 if i > 4 else -0.07) * 0.5, y, _random.randf_range(-0.05, 0.06)))
			var pick := _random.randf()
			if pick < 0.14: # Sold.
				continue
			if kind == &"bottles":
				_bottle(at, GLASS[_random.randi() % 5])
			elif pick < 0.45:
				_jar(at, GLASS[_random.randi() % 5])
			elif pick < 0.75:
				_paint(at, Vector3.ZERO, Vector3(0.27, _random.randf_range(0.18, 0.36), 0.26), [RED, PAPER, Color("6d7a4e"), Color("5b6a70")][_random.randi() % 4])
			else:
				kit.block(&"paint", at, Kit.corners_of(Vector3(0.3, 0.3, 0.28), Vector2(0.14, 0.14)), CLOTH.darkened(_random.randf() * 0.2))


func _bottle(at: Transform3D, tint: Color) -> void:
	kit.box(&"paint", at, Vector3.ZERO, Vector3(0.11, 0.2, 0.11), tint, [1])
	kit.block(&"paint", at.translated_local(Vector3.UP * 0.2), Kit.corners_of(Vector3(0.1, 0.14, 0.1), Vector2(0.04, 0.04)), tint, [1])


func _jar(at: Transform3D, tint: Color) -> void:
	kit.box(&"paint", at, Vector3.ZERO, Vector3(0.19, 0.24, 0.19), tint.lightened(0.15), [1])
	kit.box(&"paint", at, Vector3.UP * 0.24, Vector3(0.14, 0.05, 0.14), DARK, [1])


func _mug(at: Transform3D) -> void:
	kit.box(&"paint", at, Vector3.ZERO, Vector3(0.12, 0.16, 0.12), Color("9a8f7f"), [1])
	_paint(at, Vector3(0.09, 0.04, 0), Vector3(0.07, 0.08, 0.03), Color("9a8f7f"))


## A closed one, with a foot rail.
func _counter(side: Transform3D, tint: Color) -> void:
	_wood(side, Vector3.ZERO, Vector3(2.5, 0.82, 0.54), tint)
	_wood(side, Vector3(0, 0.82, 0), Vector3(2.6, 0.08, 0.7), PALE)
	for x: float in [-0.83, 0.0, 0.83]:
		_wood(side, Vector3(x, 0.16, 0.27), Vector3(0.66, 0.52, 0.03), tint.lightened(0.12))
	_paint(side, Vector3(0, 0.1, 0.33), Vector3(2.4, 0.04, 0.04), BRASS)


func _desk(side: Transform3D) -> void:
	_wood(side, Vector3(0, 0.82, 0), Vector3(2.6, 0.08, 0.7), PALE)
	for x: float in [-0.95, 0.95]:
		_wood(side, Vector3(x, 0, 0), Vector3(0.6, 0.82, 0.58), DARK)
		for y: float in [0.1, 0.45]:
			_wood(side, Vector3(x, y, 0.3), Vector3(0.48, 0.28, 0.03), WOOD)
			_paint(side, Vector3(x, y + 0.12, 0.32), Vector3(0.12, 0.04, 0.03), BRASS)
	_wood(side, Vector3(0, 0.2, -0.26), Vector3(1.3, 0.6, 0.05), DARK)


func _cupboard(place: Transform3D, wide: float, tall: float) -> void:
	_wood(place, Vector3.ZERO, Vector3(wide, tall, 0.46), DARK)
	var doors := maxi(1, roundi(wide / 0.6))
	for i in doors:
		var x := (i - (doors - 1) / 2.0) * wide / doors
		_wood(place, Vector3(x, 0.1, 0.22), Vector3(wide / doors - 0.08, tall - 0.18, 0.04), WOOD)
		_paint(place, Vector3(x + wide / doors * 0.3, tall * 0.5, 0.25), Vector3(0.05, 0.12, 0.04), BRASS)


## The prop that players place, clear of the walls. Only for the left corner: on the right it would narrow the way past the side.
func _keg(at: Transform3D) -> void:
	barrel.call(at.translated_local(Vector3(0.1, 0, -0.1)))


func _sack(at: Transform3D, tint: Color) -> void:
	kit.block(&"paint", at, Kit.corners_of(Vector3(0.66, 0.5, 0.6), Vector2(0.56, 0.5)), tint)
	kit.block(&"paint", at.translated_local(Vector3.UP * 0.5), Kit.corners_of(Vector3(0.56, 0.16, 0.5), Vector2(0.16, 0.16)), tint)
	kit.block(&"paint", at.translated_local(Vector3.UP * 0.66), Kit.corners_of(Vector3(0.14, 0.12, 0.14), Vector2(0.28, 0.24)), tint.darkened(0.12))


func _trunk(at: Transform3D) -> void:
	_wood(at, Vector3.ZERO, Vector3(0.7, 0.42, 0.62), DARK)
	kit.block(&"boards", at.translated_local(Vector3.UP * 0.42), Kit.corners_of(Vector3(0.72, 0.2, 0.64), Vector2(0.72, 0.4)), WOOD)
	for x: float in [-0.22, 0.22]:
		_paint(at, Vector3(x, 0, 0), Vector3(0.07, 0.44, 0.65), IRON)
	_paint(at, Vector3(0, 0.3, -0.32), Vector3(0.12, 0.14, 0.04), BRASS)


func _stool(at: Transform3D) -> void:
	_wood(at, Vector3(0, 0.5, 0), Vector3(0.56, 0.08, 0.56), WOOD)
	for x: float in [-0.2, 0.2]:
		for z: float in [-0.2, 0.2]:
			_wood(at, Vector3(x, 0, z), Vector3(0.08, 0.5, 0.08), DARK)


func _chair(at: Transform3D) -> void:
	_wood(at, Vector3(0, 0.44, 0), Vector3(0.48, 0.07, 0.46), PALE)
	for x: float in [-0.2, 0.2]:
		_wood(at, Vector3(x, 0, 0.18), Vector3(0.07, 0.44, 0.07), DARK)
		_wood(at, Vector3(x, 0, -0.2), Vector3(0.07, 1.1, 0.07), DARK)
	for y: float in [0.65, 0.92]:
		_wood(at, Vector3(0, y, -0.2), Vector3(0.4, 0.13, 0.04), PALE)


func _pot(at: Transform3D) -> void:
	kit.block(&"paint", at, Kit.corners_of(Vector3(0.34, 0.4, 0.34), Vector2(0.48, 0.48)), Color("b5694a"))
	_paint(at, Vector3(0, 0.38, 0), Vector3(0.4, 0.04, 0.4), Color("4f3a2c"))
	var green := Color("6d8049")
	kit.drum(&"paint", _up(at.translated_local(Vector3.UP * 0.8)), 0.12, 0.8, green)
	_paint(at, Vector3(0.18, 0.75, 0), Vector3(0.2, 0.11, 0.12), green)
	_paint(at, Vector3(0.24, 0.8, 0), Vector3(0.12, 0.28, 0.12), green)


## Of towels, or of old sacking.
func _basket(at: Transform3D) -> void:
	kit.block(&"boards", at, Kit.corners_of(Vector3(0.5, 0.5, 0.5), Vector2(0.68, 0.68)), WOOD)
	for i in 4:
		_paint(at * Transform3D(Basis(Vector3.UP, i * 0.9), Vector3(0.14 * (i % 2 * 2 - 1), 0.44, 0.13 * (i / 2 * 2 - 1))), Vector3.ZERO, Vector3(0.28, 0.18, 0.24), Color("e0d8c6").darkened(0.06 * i))


func _candles(at: Transform3D) -> void:
	_wood(at, Vector3.ZERO, Vector3(0.6, 0.5, 0.6), DARK)
	for i in 3:
		var spot := Vector3(0.15 * (i - 1), 0.5, 0.12 * (i % 2))
		_paint(at, spot, Vector3(0.09, 0.14 + 0.05 * i, 0.09), CLOTH)
		_paint(at, spot + Vector3.UP * (0.14 + 0.05 * i), Vector3(0.04, 0.07, 0.04), Color("ffc65c"))


func _papers(at: Transform3D) -> void:
	for i in 3:
		_paint(at * Transform3D(Basis(Vector3.UP, 0.4 * (i - 1)), Vector3(0.12 * i, 0.004 * i, 0.04 * i)), Vector3.ZERO, Vector3(0.24, 0.006, 0.32), PAPER.darkened(0.06 * i))


func _vise(at: Transform3D) -> void:
	_paint(at, Vector3.ZERO, Vector3(0.2, 0.1, 0.24), IRON)
	for z: float in [-0.07, 0.09]:
		_paint(at, Vector3(0, 0.1, z), Vector3(0.24, 0.12, 0.07), IRON)
	_paint(at, Vector3(0, 0.08, 0.2), Vector3(0.28, 0.03, 0.03), Color("8d8783"))


func _wheel(at: Transform3D, radius: float, tint: Color) -> void:
	for i in 3:
		_paint(at * Transform3D(Basis(Vector3.BACK, i * PI / 3.0), Vector3.ZERO), Vector3(0, -radius, 0), Vector3(0.05, radius * 2.0, 0.05), tint)
	kit.drum(&"paint", at * Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3.ZERO), radius * 0.45, 0.09, tint)


func _frame(wall: Transform3D, tint: Color) -> void:
	_wood(wall, Vector3.ZERO, Vector3(0.95, 0.75, 0.06), DARK)
	_paint(wall, Vector3(0, 0.08, 0.02), Vector3(0.79, 0.59, 0.04), tint)
	kit.block(&"paint", wall.translated_local(Vector3(0.05, 0.08, 0.035)), Kit.corners_of(Vector3(0.6, 0.3, 0.03), Vector2(0.2, 0.03)), tint.darkened(0.3)) # Hills.


func _poster(wall: Transform3D, tint: Color) -> void:
	var at := wall * Transform3D(Basis(Vector3.BACK, _random.randf_range(-0.06, 0.06)), Vector3.ZERO)
	_paint(at, Vector3.ZERO, Vector3(0.5, 0.7, 0.02), tint)
	_paint(at, Vector3(0, 0.55, 0.008), Vector3(0.38, 0.08, 0.02), Color("3a2c24"))
	_paint(at, Vector3(0, 0.22, 0.008), Vector3(0.26, 0.28, 0.02), tint.darkened(0.3))
	_paint(at, Vector3(0, 0.08, 0.008), Vector3(0.34, 0.05, 0.02), Color("3a2c24"))


func _horseshoe(at: Transform3D) -> void:
	for side: float in [-1.0, 1.0]:
		_paint(at, Vector3(side * 0.1, 0.08, 0), Vector3(0.05, 0.22, 0.04), Color("8d8783"))
	_paint(at, Vector3.ZERO, Vector3(0.24, 0.08, 0.04), Color("8d8783"))
