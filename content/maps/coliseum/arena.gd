extends Node3D
## The Coliseum's arena: an oval of SEGMENTS straight pieces of wall with the stands on top. Behind four pieces on either long side are the
## cells where players start, and behind the one at each end a den. Each piece has a space of its own: see place_of().

const Kit := preload("res://content/modes/racers/kit.gd")
const STONE := preload("res://content/maps/coliseum/ashlar.png")
const BOARDS := preload("res://content/maps/dust_gulch/boards.png")
const PAINT := preload("res://content/maps/downtown_dash/paint.png")
const PILLAR_GALLOWS := [preload("res://content/maps/coliseum/pillar_gallows.obj"), preload("res://content/maps/coliseum/pillar_gallows.png")]
const PILLAR_TALL := [preload("res://content/maps/coliseum/pillar_tall.obj"), preload("res://content/maps/coliseum/pillar_tall.png")]
const PILLAR_SHORT := [preload("res://content/maps/coliseum/pillar_short.obj"), preload("res://content/maps/coliseum/pillar_short.png")]
const GIBBET := [preload("res://content/maps/coliseum/gibbet.obj"), preload("res://content/maps/coliseum/gibbet.png")]
const FURNITURE: Array[Array] = [
	[preload("res://content/maps/coliseum/cell_0.obj"), preload("res://content/maps/coliseum/cell_0.png")],
	[preload("res://content/maps/coliseum/cell_1.obj"), preload("res://content/maps/coliseum/cell_1.png")],
	[preload("res://content/maps/coliseum/cell_2.obj"), preload("res://content/maps/coliseum/cell_2.png")],
	[preload("res://content/maps/coliseum/cell_3.obj"), preload("res://content/maps/coliseum/cell_3.png")],
]
const GLOW := [preload("res://content/maps/coliseum/cell_glow.obj"), preload("res://content/maps/coliseum/cell_glow.png")]

const OVAL := Vector2(30, 21) ## Half of its length and width.
const SEGMENTS := 24
const CELLS: Array[int] = [3, 5, 7, 9, 15, 17, 19, 21] ## In the order of the spawn points.
const DENS: Array[int] = [0, 12]
const WALL := 6.6 ## Its height,
const THICK := 1.0 ## and thickness.
const DOOR := Vector2(3.2, 3.2)
const ROOM := Vector3(5.2, 3.5, 5.0) ## Behind the wall.
const TABLE := Vector3(-2.16, 0.92, 3.5) ## The middle of its top, in the space of a cell's piece of wall. The same in tools/build_maps.py, cell().
const LID := 30.0 ## Nobody gets higher than this, or into the stands.

## The ones with a hanging cage, and which way its beam points. Cages hang 2 m from them, in the middle of a cell of the build grid.
const GALLOWS: Array[Array] = [
	[Vector2(7, 5), 1], [Vector2(-7, 5), -1], [Vector2(7, -5), 1], [Vector2(-7, -5), -1],
	[Vector2(19, 9), -1], [Vector2(-19, 9), 1], [Vector2(19, -9), -1], [Vector2(-19, -9), 1],
]
const TALL: Array[Vector2] = [Vector2(0, 11), Vector2(0, -11), Vector2(14, 0), Vector2(-14, 0), Vector2(22.5, 4), Vector2(-22.5, 4), Vector2(22.5, -4), Vector2(-22.5, -4)]
const SHORT: Array[Vector2] = [
	Vector2(0, 3.5), Vector2(0, -3.5), Vector2(5.5, 14), Vector2(-5.5, 14), Vector2(5.5, -14), Vector2(-5.5, -14),
	Vector2(13, 6.5), Vector2(-13, 6.5), Vector2(13, -6.5), Vector2(-13, -6.5),
]

const LIGHT := Color("fff3df")
const SHADE := Color("cfc3b4")
const DARK := Color("8b7f76")
const PITCH := Color("2c2624")
const RED := Color("8c2f2a")
const GOLD := Color("c29a4a")
const IRON := Color("3c3a3d")
const WOOD := Color("8a6f58")

static var _corners: PackedVector2Array = []

var kit: Kit


## The corners of the oval, all equally far apart along it. Piece i goes from corner i to i + 1.
static func corners() -> PackedVector2Array:
	if _corners.is_empty():
		var fine := PackedVector2Array()
		var along := PackedFloat32Array([0.0])
		for i in 2881:
			fine.append(Vector2.from_angle(TAU * i / 2880.0) * OVAL)
			if i > 0:
				along.append(along[-1] + fine[i].distance_to(fine[i - 1]))
		for i in SEGMENTS:
			var at := along.bsearch(fposmod((i - 0.5) / SEGMENTS, 1.0) * along[-1])
			_corners.append(fine[at].snapped(Vector2.ONE * 0.001))
	return _corners


## The middle of a piece of wall, at the foot of its inner side. +Z goes out, away from the arena.
static func place_of(i: int) -> Transform3D:
	var a := corners()[i]
	var b := corners()[(i + 1) % SEGMENTS]
	var out := (b - a).orthogonal().normalized()
	if out.dot(a) < 0.0:
		out = -out
	return Transform3D(Basis(Vector3.UP, atan2(out.x, out.y)), Vector3((a.x + b.x) / 2.0, 0, (a.y + b.y) / 2.0))


## Every pillar's middle.
static func pillars() -> Array[Vector2]:
	var found: Array[Vector2] = []
	for one in GALLOWS:
		found.append(one[0])
	return found + TALL + SHORT


## The middle of each hanging cage, on the ground.
static func cages() -> Array[Vector2]:
	var found: Array[Vector2] = []
	for one in GALLOWS:
		found.append(one[0] + Vector2(2.0 * one[1], 0))
	return found


func _ready() -> void:
	kit = Kit.new({stone = STONE, boards = BOARDS, paint = PAINT})
	add_child(kit.body)
	for i in SEGMENTS:
		_segment(i)
	kit.finish(self)
	for i in CELLS.size():
		_room(place_of(CELLS[i]), LIGHT)
		_furnish(place_of(CELLS[i]), i % FURNITURE.size())
	for i in DENS:
		_room(place_of(i), DARK)
		_add_light(place_of(i) * Vector3(0, 2.6, 4.5), Color(1.0, 0.35, 0.2), 0.9)
	kit.finish(self)
	_put_pillars()


## A box to see and to bump into.
func _box(look: StringName, place: Transform3D, at: Vector3, size: Vector3, tint: Color) -> void:
	kit.box(look, place, at, size, tint)
	kit.solid_box(place, at, size)


# --- The wall and the stands ---

## Where corner i is once the wall has gone `out` metres outwards.
func _corner(i: int, out: float, y: float) -> Vector3:
	var n := place_of(posmod(i - 1, SEGMENTS)).basis.z
	var m := place_of(posmod(i, SEGMENTS)).basis.z
	var at := corners()[posmod(i, SEGMENTS)]
	return Vector3(at.x, y, at.y) + (n + m) / (1.0 + n.dot(m)) * out


## A stretch of something that goes all the way round, between two distances out and two heights.
func _course(i: int, near: float, far: float, low: float, high: float, tint: Color, without: Array[int] = []) -> PackedVector3Array:
	var place := place_of(i)
	var back := place.affine_inverse()
	var shape := PackedVector3Array()
	# Seen from the arena, corner i is on one side or the other of +X, but it is the same for all of them.
	var left := i if (back * _corner(i, 0, 0)).x < 0.0 else i + 1
	var right := i + i + 1 - left
	for y: float in [low, high]:
		for at: Array in [[left, far], [right, far], [right, near], [left, near]]:
			shape.append(back * _corner(at[0], at[1], y))
	kit.block(&"stone", place, shape, tint, without)
	return shape


func _segment(i: int) -> void:
	var place := place_of(i)
	var long := corners()[i].distance_to(corners()[(i + 1) % SEGMENTS])
	var has_door := i in CELLS or i in DENS
	if has_door:
		var half := (long - DOOR.x) / 2.0
		for side: float in [-1.0, 1.0]:
			_box(&"stone", place, Vector3(side * (DOOR.x + half) / 2.0, 0, THICK / 2.0), Vector3(half, WALL, THICK), SHADE)
		_box(&"stone", place, Vector3(0, DOOR.y, THICK / 2.0), Vector3(DOOR.x, WALL - DOOR.y, THICK), SHADE)
		_doorway(place, i in DENS)
	else:
		kit.solid(place, _course(i, 0.0, THICK, 0.0, WALL, SHADE))
		_hanging(place)
	# A plinth, a string course and the edge of the stands.
	if not has_door:
		_course(i, -0.12, 0.1, 0.0, 0.5, LIGHT)
	_course(i, -0.1, 0.1, 4.5, 4.75, LIGHT)
	_course(i, -0.22, THICK, WALL, WALL + 0.35, LIGHT)
	# A pilaster on each corner.
	var at := _corner(i, 0.0, 0.0)
	var way := Transform3D(Basis(Vector3.UP, atan2(at.x / OVAL.x / OVAL.x, at.z / OVAL.y / OVAL.y)), at)
	_box(&"stone", way, Vector3(0, 0, 0.1), Vector3(0.95, WALL, 0.7), LIGHT)
	kit.box(&"stone", way, Vector3(0, 0, 0.1), Vector3(1.15, 0.5, 0.9), SHADE)
	kit.box(&"stone", way, Vector3(0, 4.45, 0.1), Vector3(1.1, 0.35, 0.85), SHADE)
	kit.box(&"stone", way, Vector3(0, WALL - 0.25, 0.1), Vector3(1.2, 0.7, 1.0), LIGHT)
	# The stands: rows of seats, with a stair on every other corner.
	var high := WALL
	for row in 6:
		_course(i, THICK + row * 1.1, THICK + (row + 1) * 1.1 + 0.1, high - 0.6, high, LIGHT if row % 2 else SHADE, [1])
		_course(i, THICK + row * 1.1 - 0.06, THICK + row * 1.1 + 0.4, high, high + 0.1, LIGHT)
		if i % 2 == 0:
			var step := _corner(i, THICK + row * 1.1 + 0.15, high + 0.1)
			kit.box(&"stone", Transform3D(way.basis, step), Vector3.ZERO, Vector3(1.0, 0.25, 0.5), DARK)
		high += 0.62
	# The arcade round the top: dark openings between piers, and a pole with a pennant.
	var out := THICK + 6.6
	_course(i, out, out + 0.5, high - 1.0, high + 0.5, SHADE)
	_course(i, out + 1.4, out + 1.9, high + 0.5, high + 4.2, PITCH)
	_course(i, out - 0.1, out + 1.9, high + 3.4, high + 4.4, SHADE)
	_course(i, out - 0.3, out + 2.0, high + 4.4, high + 4.75, LIGHT)
	var wide := _corner(i, out, 0).distance_to(_corner(i + 1, out, 0))
	for j in 3:
		var x := (j - 1) * wide / 3.0 + wide / 6.0
		var foot := Vector3(x, high + 0.5, out + 0.35)
		kit.box(&"stone", place, foot, Vector3(0.75, 3.0, 0.7), LIGHT)
		kit.box(&"stone", place, foot + Vector3.UP * 2.1, Vector3(1.0, 0.22, 0.85), SHADE)
		for side: float in [-1.0, 1.0]: # What makes the openings round, as near as blocks get to it.
			kit.block(&"stone", place.translated_local(foot + Vector3(side * 0.37, 2.3, 0)), _bracket(side), SHADE)
	if i % 2 == 0:
		var mast := Transform3D(way.basis, _corner(i, out + 0.8, high + 4.7))
		kit.box(&"boards", mast, Vector3.ZERO, Vector3(0.14, 3.4, 0.14), WOOD)
		kit.box(&"paint", mast, Vector3(0.62, 2.3, 0), Vector3(1.1, 0.8, 0.04), RED if i % 4 else GOLD)
	kit.solid(place, _curtain(i))


## Nobody can see it. It keeps everyone out of the stands.
func _curtain(i: int) -> PackedVector3Array:
	var back := place_of(i).affine_inverse()
	var shape := PackedVector3Array()
	for y: float in [WALL, LID]:
		for at: Array in [[i, 0.0], [i + 1, 0.0], [i + 1, 1.0], [i, 1.0]]:
			shape.append(back * _corner(at[0], at[1], y))
	return shape


func _bracket(side: float) -> PackedVector3Array:
	var shape := PackedVector3Array()
	for y: float in [0.0, 1.15]:
		var reach := 0.04 if y == 0.0 else 0.62
		for at: Vector2 in [Vector2(0, 1), Vector2(1, 1), Vector2(1, -1), Vector2(0, -1)]:
			shape.append(Vector3(at.x * side * reach, y, at.y * 0.33))
	return shape


## Dressed stones round an opening, and a lantern on either side. A den has a skull over it too.
func _doorway(place: Transform3D, den: bool) -> void:
	var tint := DARK if den else LIGHT
	for side: float in [-1.0, 1.0]:
		for i in 7: # A little into the opening, or they flicker.
			var wide := 0.42 if i % 2 else 0.6
			kit.box(&"stone", place, Vector3(side * (DOOR.x / 2.0 - 0.03 + wide / 2.0), i * DOOR.y / 7.0 + 0.01, 0.4), Vector3(wide, DOOR.y / 7.0 - 0.02, 0.98), tint)
		# A lantern on a bracket.
		var lamp := Vector3(side * 2.55, 2.5, -0.3)
		kit.box(&"paint", place, lamp + Vector3(0, 0.42, 0.14), Vector3(0.07, 0.07, 0.4), IRON)
		kit.box(&"paint", place, lamp, Vector3(0.2, 0.3, 0.2), Color("f2c46a") if not den else Color("e0603a"))
		for y: float in [-0.06, 0.3]:
			kit.box(&"paint", place, lamp + Vector3.UP * y, Vector3(0.28, 0.07, 0.28), IRON)
	for i in 5: # Wedges over it, with a bigger one in the middle.
		var middle := i == 2
		kit.box(&"stone", place, Vector3((i - 2) * 0.84, DOOR.y - 0.03, 0.38), Vector3(0.82, 0.72 if middle else 0.52, 1.02 if middle else 0.96), tint if i % 2 else SHADE)
	kit.box(&"paint", place, Vector3(0, DOOR.y - 0.05, 0.5), Vector3(DOOR.x, 0.04, 0.3), PITCH) # The slot that the gate goes up through.
	if den:
		_horns(place.translated_local(Vector3(0, DOOR.y + 1.0, -0.14)))


## The skull of something big, over a den.
func _horns(at: Transform3D) -> void:
	var bone := Color("d8cdb2")
	kit.block(&"paint", at, Kit.corners_of(Vector3(0.34, 0.75, 0.3), Vector2(0.62, 0.34)), bone)
	for x: float in [-1.0, 1.0]:
		kit.box(&"paint", at, Vector3(x * 0.17, 0.42, -0.1), Vector3(0.14, 0.14, 0.16), PITCH)
		var root := at * Transform3D(Basis(Vector3.BACK, -x * 1.25), Vector3(x * 0.26, 0.62, 0))
		kit.block(&"paint", root, Kit.corners_of(Vector3(0.2, 0.6, 0.2), Vector2(0.14, 0.14)), bone)
		kit.block(&"paint", root * Transform3D(Basis(Vector3.BACK, x * 0.9), Vector3(0, 0.56, 0)), Kit.corners_of(Vector3(0.14, 0.5, 0.14), Vector2(0.03, 0.03)), bone.darkened(0.15))


## Red cloth down the wall, with a sword on it.
func _hanging(place: Transform3D) -> void:
	kit.box(&"boards", place, Vector3(0, 6.1, -0.16), Vector3(2.5, 0.12, 0.12), WOOD)
	kit.box(&"paint", place, Vector3(0, 1.7, -0.12), Vector3(2.1, 4.45, 0.05), RED)
	for x: float in [-0.95, 0.95]:
		kit.box(&"paint", place, Vector3(x, 1.7, -0.14), Vector3(0.1, 4.45, 0.05), GOLD)
	for x: float in [-0.7, 0.0, 0.7]:
		kit.block(&"paint", place * Transform3D(Basis(Vector3.BACK, PI), Vector3(x, 1.72, -0.12)), Kit.corners_of(Vector3(0.7, 0.55, 0.05), Vector2(0.02, 0.05)), RED.darkened(0.15))
	for part: Array in [[Vector3(0, 2.7, -0.15), Vector3(0.16, 1.7, 0.05)], [Vector3(0, 4.4, -0.16), Vector3(0.85, 0.14, 0.06)], [Vector3(0, 4.54, -0.15), Vector3(0.12, 0.45, 0.05)], [Vector3(0, 4.95, -0.16), Vector3(0.22, 0.2, 0.06)]]:
		kit.box(&"paint", place, part[0], part[1], GOLD)


# --- Cells and dens ---

func _room(place: Transform3D, tint: Color) -> void:
	var half := ROOM.x / 2.0
	var middle := THICK + ROOM.z / 2.0
	kit.box(&"stone", place, Vector3(0, 0, (THICK + ROOM.z) / 2.0), Vector3(ROOM.x, 0.02, THICK + ROOM.z), tint.darkened(0.25))
	_box(&"stone", place, Vector3(0, ROOM.y, middle), Vector3(ROOM.x + 0.8, 0.4, ROOM.z + 0.4), tint.darkened(0.3))
	_box(&"stone", place, Vector3(0, 0, THICK + ROOM.z + 0.2), Vector3(ROOM.x + 0.8, ROOM.y, 0.4), tint.darkened(0.12))
	for side: float in [-1.0, 1.0]:
		_box(&"stone", place, Vector3(side * (half + 0.2), 0, middle), Vector3(0.4, ROOM.y, ROOM.z), tint.darkened(0.12))
	for z: float in [THICK + 0.9, middle, THICK + ROOM.z - 0.9]: # Beams under the ceiling.
		kit.box(&"boards", place, Vector3(0, ROOM.y - 0.24, z), Vector3(ROOM.x, 0.24, 0.26), WOOD)


func _furnish(place: Transform3D, look: int) -> void:
	_show(FURNITURE[look], place)
	var glow := _show(GLOW, place)
	glow.material_override = glow.material_override.duplicate()
	glow.material_override.emission_enabled = true
	glow.material_override.emission_texture = GLOW[1]
	glow.material_override.emission_energy_multiplier = 0.35
	_add_light(place * Vector3(-1.5, 2.3, 4.9), Color(1, 0.74, 0.45), 1.5)
	kit.solid_box(place, Vector3(-2.16, 0, 3.4), Vector3(0.84, 0.9, 1.6))
	kit.solid_box(place, Vector3(2.17, 0, 4.7), Vector3(0.84, 0.56, 2.0))


func _add_light(at: Vector3, color: Color, energy: float) -> void:
	var light := OmniLight3D.new()
	light.position = at
	light.light_color = color
	light.light_energy = energy
	light.omni_range = 7.0
	add_child(light)


func _show(model: Array, place: Transform3D) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = model[0]
	node.material_override = _painted(model[1])
	node.transform = place
	add_child(node)
	return node


func _painted(picture: Texture2D) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = picture
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.metallic_specular = 0.1
	return material


# --- Pillars ---

func _put_pillars() -> void:
	var gallows: Array[Transform3D] = []
	var tall: Array[Transform3D] = []
	var short: Array[Transform3D] = []
	var beams: Array[Transform3D] = []
	for one in GALLOWS:
		var place := Transform3D(Basis(Vector3.UP, 0.0 if one[1] > 0 else PI), Vector3(one[0].x, 0, one[0].y))
		gallows.append(place)
		beams.append(place.translated(Vector3.UP * 4.0))
		kit.solid_box(place, Vector3(1.5, 10.0, 0), Vector3(1.7, 0.24, 0.24))
	for i in TALL.size():
		tall.append(Transform3D(Basis(Vector3.UP, i % 2 * PI / 2.0), Vector3(TALL[i].x, 0, TALL[i].y)))
	for i in SHORT.size():
		short.append(Transform3D(Basis(Vector3.UP, i % 2 * PI / 2.0), Vector3(SHORT[i].x, 0, SHORT[i].y)))
	for group: Array in [[PILLAR_GALLOWS, gallows, 10.6], [PILLAR_TALL, tall, 6.6], [PILLAR_SHORT, short, 3.3]]:
		_show_many(group[0], group[1])
		for place: Transform3D in group[1]: # Its foot, its shaft and its head.
			kit.solid_box(place, Vector3.ZERO, Vector3(1.48, 0.4, 1.48))
			kit.solid_box(place, Vector3.UP * 0.4, Vector3(1.22, group[2] - 0.73, 1.26))
			kit.solid_box(place, Vector3.UP * (group[2] - 0.33), Vector3(1.5, 0.33, 1.5))
	_show_many(GIBBET, beams)


func _show_many(model: Array, places: Array[Transform3D]) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = model[0]
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, places[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = _painted(model[1])
	add_child(node)
