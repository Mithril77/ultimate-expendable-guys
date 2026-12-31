extends "res://content/modes/racers/course.gd"
## A straight road of three lanes down a hill in the city, between tall apartment buildings, with level crossings on the way.

const ASPHALT := preload("res://content/maps/downtown_dash/asphalt.png")
const PAVEMENT := preload("res://content/maps/downtown_dash/pavement.png")
const FLATS := preload("res://content/maps/downtown_dash/flats.png")
const SHOPS := preload("res://content/maps/downtown_dash/shops.png")

const ROAD := 7.0 ## From the middle to the curb,
const CURB := 0.4 ## which is a slope this wide,
const SIDEWALK := 0.14 ## up to a sidewalk this high.
const EDGE := 12.0 ## From the middle to the house fronts.
const FINISH := -536.0

const BRICKS: Array[Color] = [Color("c0694f"), Color("d6bb92"), Color("9d9aa0"), Color("a9573f"), Color("e0d5bd"), Color("8f7a6b"), Color("b98a68")]
const PAINTS: Array[Color] = [Color("a8392f"), Color("3f6b8c"), Color("d8d4c8"), Color("4d7a58"), Color("55585f"), Color("c9803a")]
const YELLOW := Color("e3b23c")
const ORANGE := Color("e2672c")
const GLASS := Color("33424f")
const CONCRETE := Color("c4c0b8")
const WOOD := Color("a97c50")
const IRON := Color("3a3c42")

## [what, X, Z, degrees to the left, which paint]. Something is always free to ride past.
const THINGS: Array[Array] = [
	# First hill: a gentle start.
	["bench", -9.4, -10, 90], ["rail", 9.0, -20], ["car", 4.6, -26, 0, 0], ["wedge", -2.5, -34], ["planter", -9.2, -34],
	["bump", 0, -52], ["ledge", 0, -58],
	# Second.
	["car", -4.7, -72, 0, 1], ["car", -4.7, -79, 0, 2], ["bench", 9.4, -74, -90], ["wedge", 4.6, -84], ["rail", 4.6, -96], ["bin", -9, -90], ["cones", 0, -98],
	["taxi", 1.5, -116, 90], ["bump", 0, -108], ["dumpster", -9.6, -120],
	# Third: long and easy, with a line of rails down the middle.
	["rail", 0, -134], ["rail", 0, -146], ["rail", 0, -158], ["van", 4.8, -142, 0, 2], ["car", -4.8, -154, 0, 3], ["planter", 9.2, -150], ["barrier", 3.6, -168, 90], ["bench", -9.4, -166, 90],
	["bump", 0, -180], ["stand", 9.2, -186],
	# Fourth, the steepest so far, with the car hauler at its top.
	["hauler", 0, -196], ["car", 5, -206, 0, 5], ["car", -5, -216, 0, 0], ["rail", -9.0, -208], ["ledge", 9.0, -214], ["cones", 1, -232],
	["dumpster", 2.6, -250, 90], ["bump", 0, -258], ["planter", -9.2, -248],
	# Fifth: roadworks.
	["cones", -4.6, -268], ["barrier", -4.6, -272, 90], ["wedge", -1, -276], ["barrier", 3.4, -286, 0], ["barrier", 3.4, -290, 0], ["wedge", 4.8, -294], ["bin", 9, -280], ["ledge", -9.0, -286],
	["taxi", -3.5, -312, 80], ["bench", 9.4, -310, -90],
	# Sixth.
	["rail", 2.4, -330], ["rail", -2.4, -338], ["van", -4.8, -350, 0, 4], ["car", 4.8, -346, 0, 1], ["wedge", 0, -354], ["planter", 9.2, -340],
	["bump", 0, -372], ["ledge", 3, -380], ["ledge", -3, -380], ["stand", -9.2, -384],
	# Seventh: steep again, and the second hauler.
	["hauler", -4.6, -396], ["car", 4.8, -402, 0, 3], ["taxi", 4.8, -409], ["rail", 0, -418], ["rail", 9.0, -412], ["car", 0, -432, 0, 2], ["bench", -9.4, -424, 90],
	["bump", 0, -444], ["dumpster", 9.6, -450],
	# Eighth and last.
	["wedge", 3.6, -460], ["wedge", -3.6, -460], ["car", 0, -474, 0, 5], ["rail", 4.7, -480], ["rail", -4.7, -480], ["planter", -9.2, -470], ["barrier", 0, -494, 0],
	["ledge", 0, -520], ["bench", 9.4, -516, -90], ["bin", -9, -524],
]


func _init() -> void:
	top = 64.0
	profile = [[24, 0], [48, 8], [16, 0], [40, 8], [24, 0], [48, 4], [16, 0], [48, 12], [24, 0], [40, 4], [16, 0], [48, 8], [24, 0],
		[48, 12], [16, 0], [48, 8], [56, 0]]


func _ready() -> void:
	kit = Kit.new({asphalt = ASPHALT, pavement = PAVEMENT, flats = FLATS, shops = SHOPS, paint = PAINT})
	add_child(kit.body)
	_pave()
	var random := RandomNumberGenerator.new()
	random.seed = 12
	var blocks: Array[Array] = []
	blocks.append_array(stretches(false))
	blocks.append([from, 0.0, top])
	blocks.append(stretches(true)[-1])
	for block in blocks:
		_houses(block, random)
		kit.finish(self)
	for level in stretches(true).slice(1, -1):
		_crossing(level, random)
	for thing in THINGS:
		var place := on_ground(thing[1], thing[2], deg_to_rad(thing[3] if thing.size() > 3 else 0.0))
		call("_" + thing[0], place, thing[4] if thing.size() > 4 else 0)
	for z in range(-12, int(FINISH), -32):
		for side: int in [-1, 1]:
			_lamp(Vector3(side * 7.9, ground(side * 7.9, z), z), side)
	gate(0.0, 11.0, Color("3f8a55"))
	start_lights(0.0)
	gate(FINISH, 11.0, Color("a8392f"))
	kit.finish(self)
	add_footing(EDGE, EDGE)


func ground(x: float, z: float) -> float:
	return height(z) + SIDEWALK * clampf((absf(x) - ROAD) / CURB, 0.0, 1.0)


## The road and sidewalks, to see and to ride on alike. As few faces as will do, so that there are few joins.
func _pave() -> void:
	var faces := PackedVector3Array()
	var across: Array[float] = [-EDGE, -ROAD - CURB, -ROAD, ROAD, ROAD + CURB, EDGE]
	var ends: Array[float] = [from]
	for part in profile:
		ends.append(ends[-1] - part[0])
	for i in ends.size() - 1:
		for j in across.size() - 1:
			var at: Array[Vector3] = []
			for corner: Vector2 in [Vector2(across[j], ends[i]), Vector2(across[j + 1], ends[i]), Vector2(across[j + 1], ends[i + 1]), Vector2(across[j], ends[i + 1])]:
				at.append(Vector3(corner.x, ground(corner.x, corner.y), corner.y))
			kit.ground(&"asphalt" if j == 2 else &"pavement", at, Color.WHITE if j != 1 and j != 3 else Color("a39e96"))
			for k: int in [0, 2, 1, 0, 3, 2]: # Clockwise from above, which is the side that is solid.
				faces.append(at[k])
	for i in range(int(from), int(FINISH) - 16, -6): # The lines between the lanes.
		for x: float in [-ROAD / 3.0, ROAD / 3.0]:
			_stripe(x, i, 0.16, 3.0, YELLOW)
	for level in stretches(true).slice(1, -1): # Where people cross.
		for z: float in [level[0] - 2.5, level[1] + 2.5]:
			for i in 9:
				_stripe((i - 4) * 1.5, z + 1.25, 0.75, 2.5, Color.WHITE)
	var skin := ConcavePolygonShape3D.new()
	skin.set_faces(faces)
	skin.backface_collision = true
	var collision := CollisionShape3D.new()
	collision.shape = skin
	var body := StaticBody3D.new()
	body.name = "Road"
	body.collision_mask = 0
	body.add_child(collision)
	add_child(body)


func _stripe(x: float, z: float, wide: float, long: float, tint: Color) -> void:
	var at: Array[Vector3] = []
	for corner: Vector2 in [Vector2(x - wide / 2.0, z), Vector2(x + wide / 2.0, z), Vector2(x + wide / 2.0, z - long), Vector2(x - wide / 2.0, z - long)]:
		at.append(Vector3(corner.x, height(corner.y) + 0.02, corner.y))
	kit.ground(&"paint", at, tint.darkened(0.12))


## Rows of buildings on both sides of a stretch, and what keeps people from going through them.
func _houses(block: Array, random: RandomNumberGenerator) -> void:
	var long: float = block[0] - block[1]
	var low := height(block[1])
	for side: int in [-1, 1]:
		var z: float = block[0]
		while z > block[1] + 1.0:
			var wide := 4.0 * random.randi_range(3, 5)
			if z - wide - block[1] < 12.0: # The last one takes up what is left.
				wide = z - block[1]
			_house(side, z, wide, random)
			z -= wide
		kit.solid_box(Transform3D.IDENTITY, Vector3(side * (EDGE + 4.0), low - 4.0, block[0] - long / 2.0), Vector3(8.0, 60.0, long))
	if block[0] == from or block[1] < FINISH: # The road ends at a house, both ways.
		var back := 1 if block[0] == from else -1
		var z: float = from if back > 0 else block[1]
		_front(Transform3D(Basis(Vector3.UP, PI if back < 0 else 0.0), Vector3(0, height(z), z)), 24.0, 7, BRICKS[1 + back])
		kit.solid_box(Transform3D.IDENTITY, Vector3(0, height(z) - 4.0, z + back * 2.0), Vector3(EDGE * 2.0, 60.0, 4.0))


func _house(side: int, z: float, wide: float, random: RandomNumberGenerator) -> void:
	var foot := height(z)
	var floors := random.randi_range(5, 10)
	var tint := BRICKS[random.randi() % BRICKS.size()]
	var place := Transform3D(Basis(Vector3.UP, side * PI / 2.0), Vector3(side * EDGE, foot, z - wide / 2.0))
	_front(place, wide, floors, tint)
	# Below its ground floor, on a hill.
	var drop := foot - height(z - wide) + 0.3
	kit.box(&"pavement", place, Vector3(0, -drop, 7.0), Vector3(wide, drop, 14.0), tint.darkened(0.35), [0, 1])
	if random.randf() < 0.6: # An awning over a shop window.
		var cloth := PAINTS[random.randi() % 4]
		var bays := int(wide / 4.0)
		var bay := (random.randi() % bays - (bays - 1) / 2.0) * 4.0
		kit.block(&"paint", place.translated_local(Vector3(bay - 0.6, 2.75, -0.55)), Kit.corners_of(Vector3(2.8, 0.5, 1.1), Vector2(2.8, 0.1), Vector2(0, 0.5)), cloth)
	if random.randf() < 0.45:
		_fire_escape(place.translated_local(Vector3((random.randi() % int(wide / 4.0) - (int(wide / 4.0) - 1) / 2.0) * 4.0, 0, 0)), floors)
	if random.randf() < 0.4:
		_water_tower(place.translated_local(Vector3(0, floors * 4.0 + 1.0, 6.0)))


## A house of `floors` storeys, seen from -Z of `place`.
func _front(place: Transform3D, wide: float, floors: int, tint: Color) -> void:
	var tall := floors * 4.0
	var half := wide / 2.0
	for wall: Array in [[Vector3(-half, 0, 0), Vector3(half, 0, 0), Vector3.FORWARD], [Vector3(half, 0, 0), Vector3(half, 0, 12), Vector3.RIGHT], [Vector3(-half, 0, 12), Vector3(-half, 0, 0), Vector3.LEFT]]:
		var long: float = wall[0].distance_to(wall[1])
		for part: Array in [[&"shops", 0.0, 4.0], [&"flats", 4.0, tall]]:
			var up: Vector3 = Vector3.UP * part[2]
			var foot: Vector3 = Vector3.UP * part[1]
			var look: StringName = part[0] if wall[2] == Vector3.FORWARD else &"flats"
			kit.face(look, [place * (wall[0] + foot), place * (wall[1] + foot), place * (wall[1] + up), place * (wall[0] + up)], place.basis * wall[2], tint,
				[Vector2(long, part[2] - part[1]), Vector2(0, part[2] - part[1]), Vector2.ZERO, Vector2(long, 0)] as Array[Vector2])
	kit.box(&"paint", place, Vector3(0, tall, 5.8), Vector3(wide + 0.1, 0.9, 12.4), tint.darkened(0.25), [1, 4])
	kit.box(&"paint", place, Vector3(0, 3.9, -0.1), Vector3(wide, 0.3, 0.3), tint.lightened(0.35), [4])


func _fire_escape(place: Transform3D, floors: int) -> void:
	for i in range(1, floors):
		var y := i * 4.0 + 0.9
		kit.box(&"paint", place, Vector3(0, y, -0.5), Vector3(3.4, 0.08, 1.0), IRON)
		kit.box(&"paint", place, Vector3(0, y + 0.95, -0.97), Vector3(3.4, 0.06, 0.06), IRON)
		for x: float in [-1.67, 0.0, 1.67]:
			kit.box(&"paint", place, Vector3(x, y, -0.97), Vector3(0.06, 1.0, 0.06), IRON)
		if i > 1: # The ladder to the one below.
			var way := 1.0 if i % 2 else -1.0
			kit.box(&"paint", place * Transform3D(Basis(Vector3.BACK, way * 0.6), Vector3(way * 1.15, y - 4.0, -0.5)), Vector3.ZERO, Vector3(0.1, 4.8, 0.6), IRON)


func _water_tower(place: Transform3D) -> void:
	for x: float in [-1.2, 1.2]:
		for z: float in [-1.2, 1.2]:
			kit.box(&"paint", place, Vector3(x, 0, z), Vector3(0.2, 2.6, 0.2), IRON)
	kit.drum(&"paint", place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, 4.2, 0)), 1.9, 3.2, WOOD.darkened(0.2))
	kit.block(&"paint", place.translated_local(Vector3(0, 5.8, 0)), Kit.corners_of(Vector3(3.6, 1.3, 3.6), Vector2(0.2, 0.2)), IRON)


## A side street on both sides of a level stretch, closed off by barriers, with houses at its end.
func _crossing(level: Array, random: RandomNumberGenerator) -> void:
	var y: float = level[2]
	var middle_z: float = (level[0] + level[1]) / 2.0
	var long: float = level[0] - level[1]
	for side: int in [-1, 1]:
		var near := side * EDGE
		var far := side * 44.0
		kit.ground(&"asphalt", [Vector3(near, y + SIDEWALK, level[0]), Vector3(far, y + SIDEWALK, level[0]), Vector3(far, y + SIDEWALK, level[1]), Vector3(near, y + SIDEWALK, level[1])])
		_front(Transform3D(Basis(Vector3.UP, side * PI / 2.0), Vector3(far, y, middle_z)), long + 8.0, random.randi_range(5, 8), BRICKS[random.randi() % BRICKS.size()])
		for end: Array in [[level[0], 0.0], [level[1], PI]]: # The houses along it.
			_front(Transform3D(Basis(Vector3.UP, end[1]), Vector3(side * 34.0, y, end[0])), 20.0, random.randi_range(4, 7), BRICKS[random.randi() % BRICKS.size()])
		for i in int(long / 4.0):
			_roadblock(Vector3(near + side * 0.5, y + SIDEWALK, level[1] + 2.0 + i * 4.0))
		barrier(Vector3(side * (EDGE + 0.5), y + 25.0, middle_z), Vector3(1.0, 60.0, long))
	# Traffic lights over the lanes.
	var pole := Transform3D(Basis.IDENTITY, Vector3(0, y + SIDEWALK, level[1] + 0.6))
	kit.box(&"paint", pole, Vector3(-8.2, 0, 0), Vector3(0.25, 6.6, 0.25), IRON)
	kit.solid_box(pole, Vector3(-8.2, 0, 0), Vector3(0.25, 6.6, 0.25))
	kit.box(&"paint", pole, Vector3(-3.6, 6.4, 0), Vector3(9.4, 0.18, 0.18), IRON)
	for x: float in [-2.4, 1.0]:
		kit.box(&"paint", pole, Vector3(x, 5.3, 0.1), Vector3(0.45, 1.3, 0.35), YELLOW.darkened(0.15))
		for i in 3:
			kit.box(&"paint", pole, Vector3(x, 5.4 + i * 0.4, 0.3), Vector3(0.26, 0.26, 0.06), [Color("4fc36a"), Color("5c4a24"), Color("5a2622")][i])
	kit.finish(self)


func _roadblock(at: Vector3) -> void:
	var place := Transform3D(Basis.IDENTITY, at)
	for y: float in [0.45, 0.95]:
		for i in 6:
			kit.box(&"paint", place, Vector3(0, y, (i - 2.5) * 0.6), Vector3(0.08, 0.3, 0.6), ORANGE if i % 2 else Color.WHITE)
	for z: float in [-1.5, 1.5]:
		kit.box(&"paint", place, Vector3(0, 0, z), Vector3(0.5, 0.1, 0.12), IRON)
		kit.box(&"paint", place, Vector3(0, 0, z), Vector3(0.12, 1.3, 0.12), IRON)


func _lamp(at: Vector3, side: int) -> void:
	var place := Transform3D(Basis.IDENTITY, at)
	kit.box(&"paint", place, Vector3.ZERO, Vector3(0.3, 0.6, 0.3), IRON)
	kit.box(&"paint", place, Vector3.ZERO, Vector3(0.14, 6.2, 0.14), IRON)
	kit.box(&"paint", place, Vector3(-side * 0.8, 6.1, 0), Vector3(1.8, 0.12, 0.12), IRON)
	kit.box(&"paint", place, Vector3(-side * 1.5, 5.95, 0), Vector3(0.7, 0.16, 0.35), Color("ffe9b0"))
	kit.solid_box(place, Vector3.DOWN * 0.3, Vector3(0.3, 6.4, 0.3))


# --- What stands in the way. Each gets the place it stands on, with -Z ahead, and the number of a paint. ---

func _car(place: Transform3D, paint: int) -> void:
	_vehicle(place, PAINTS[paint])


func _taxi(place: Transform3D, _paint: int) -> void:
	_vehicle(place, YELLOW)
	kit.box(&"paint", place, Vector3(0, 1.45, 0.3), Vector3(0.9, 0.22, 0.3), Color.WHITE)
	for i in 8: # Chequers along its doors.
		for side: int in [-1, 1]:
			kit.box(&"paint", place, Vector3(side * 0.93, 0.62, (i - 3.5) * 0.3), Vector3(0.03, 0.15, 0.3), DARK if i % 2 else Color.WHITE)


func _vehicle(place: Transform3D, tint: Color) -> void:
	kit.box(&"paint", place, Vector3(0, 0.32, 0), Vector3(1.84, 0.5, 4.3), tint)
	var cabin := Kit.corners_of(Vector3(1.76, 0.62, 2.6), Vector2(1.45, 1.5), Vector2(0, 0.05))
	kit.block(&"paint", place.translated_local(Vector3(0, 0.82, 0.3)), cabin, GLASS)
	kit.box(&"paint", place, Vector3(0, 1.42, 0.35), Vector3(1.5, 0.06, 1.55), tint)
	for z: float in [-0.45, 0.4, 1.12]: # Between the windows.
		kit.box(&"paint", place, Vector3(0, 0.82, z), Vector3(1.68, 0.62, 0.1), tint)
	for end: float in [-1.0, 1.0]:
		kit.box(&"paint", place, Vector3(0, 0.3, end * 2.18), Vector3(1.86, 0.2, 0.16), IRON)
		for side: int in [-1, 1]:
			kit.box(&"paint", place, Vector3(side * 0.65, 0.56, end * 2.14), Vector3(0.36, 0.16, 0.06), Color("fff0c0") if end < 0 else Color("c23a30"))
			kit.drum(&"paint", place.translated_local(Vector3(side * 0.84, 0.34, end * 1.35)), 0.34, 0.24, DARK)
			kit.drum(&"paint", place.translated_local(Vector3(side * 0.97, 0.34, end * 1.35)), 0.18, 0.02, CONCRETE, 6)
	kit.solid_box(place, Vector3.ZERO, Vector3(1.84, 0.82, 4.4))
	kit.solid(place.translated_local(Vector3(0, 0.82, 0.3)), Kit.corners_of(Vector3(1.76, 0.66, 2.6), Vector2(1.5, 1.55), Vector2(0, 0.05)))


## Too tall to jump.
func _van(place: Transform3D, paint: int) -> void:
	kit.box(&"paint", place, Vector3(0, 0.6, 0.9), Vector3(2.2, 2.5, 4.4), Color("dcd7cb"))
	kit.box(&"paint", place, Vector3(0, 1.5, 0.9), Vector3(2.24, 0.5, 4.0), PAINTS[paint])
	kit.box(&"paint", place, Vector3(0, 0.4, 0.1), Vector3(1.9, 0.3, 5.7), IRON) # Smaller than what is round it, or the two flicker.
	var cab := Kit.corners_of(Vector3(2.0, 1.7, 1.7), Vector2(1.9, 1.1), Vector2(0, 0.3))
	kit.block(&"paint", place.translated_local(Vector3(0, 0.5, -2.2)), cab, PAINTS[paint])
	kit.block(&"paint", place * Transform3D(Basis(Vector3.RIGHT, 0.34), Vector3(0, 1.35, -2.83)), Kit.corners_of(Vector3(1.6, 0.65, 0.05)), GLASS)
	for z: float in [-2.1, 1.9]:
		for side: int in [-1, 1]:
			kit.drum(&"paint", place.translated_local(Vector3(side * 0.98, 0.45, z)), 0.45, 0.3, DARK)
	kit.solid_box(place, Vector3(0, 0, 0.9), Vector3(2.2, 3.1, 4.4))
	kit.solid_box(place, Vector3(0, 0, -2.2), Vector3(2.0, 2.2, 1.8))


## A car hauler with its ramp down: the biggest jump on the road. Its long sides are for grinding.
func _hauler(place: Transform3D, _paint: int) -> void:
	wedge(&"paint", place, 3.0, 7.0, 1.7, CONCRETE.darkened(0.2))
	for i in 8: # Yellow bars across the ramp.
		kit.box(&"paint", place * Transform3D(Basis(Vector3.RIGHT, atan(1.7 / 7.0)), Vector3(0, 0.02 + (i + 0.5) * 1.7 / 8.0, -(i + 0.5) * 7.0 / 8.0)), Vector3(0, -0.03, 0), Vector3(2.8, 0.05, 0.12), YELLOW)
	var bed := place.translated_local(Vector3(0, 0, -11.0))
	kit.box(&"paint", bed, Vector3(0, 1.3, 0), Vector3(3.0, 0.4, 8.0), ORANGE)
	kit.box(&"paint", bed, Vector3(0, 0.8, 0), Vector3(1.2, 0.5, 8.0), IRON)
	for z: float in [-3.0, -1.8, 2.6]:
		for side: int in [-1, 1]:
			kit.drum(&"paint", bed.translated_local(Vector3(side * 1.25, 0.5, z)), 0.5, 0.4, DARK)
	kit.solid_box(bed, Vector3.ZERO, Vector3(3.0, 1.7, 8.0))


## Planks on trestles.
func _wedge(place: Transform3D, _paint: int) -> void:
	wedge(&"paint", place, 3.2, 4.4, 1.15, WOOD)
	for x: float in [-1.45, 1.45]:
		kit.box(&"paint", place * Transform3D(Basis(Vector3.RIGHT, atan(1.15 / 4.4)), Vector3(x, 0.015, 0)), Vector3(0, 0, -2.25), Vector3(0.2, 0.03, 4.4), ORANGE)


func _bump(place: Transform3D, _paint: int) -> void:
	for i in 7:
		var part := place.translated_local(Vector3((i - 3) * 2.0, -0.02, 0))
		kit.block(&"paint", part, Kit.corners_of(Vector3(2.0, 0.16, 1.5), Vector2(2.0, 0.4)), YELLOW if i % 2 else DARK)
	kit.solid(place, Kit.corners_of(Vector3(14.0, 0.14, 1.5), Vector2(14.0, 0.4)))


func _bench(place: Transform3D, _paint: int) -> void:
	for z in 3:
		kit.box(&"paint", place, Vector3(0, 0.46, (z - 1) * 0.19), Vector3(2.4, 0.07, 0.16), WOOD)
	for y in 2:
		kit.box(&"paint", place, Vector3(0, 0.68 + y * 0.2, 0.33), Vector3(2.4, 0.15, 0.06), WOOD)
	for x: float in [-1.0, 1.0]:
		kit.box(&"paint", place, Vector3(x, 0, 0), Vector3(0.09, 0.46, 0.5), IRON)
		kit.box(&"paint", place, Vector3(x, 0.4, 0.38), Vector3(0.09, 0.62, 0.07), IRON)
	kit.solid_box(place, Vector3.ZERO, Vector3(2.4, 0.53, 0.6))
	kit.solid_box(place, Vector3(0, 0, 0.34), Vector3(2.4, 1.02, 0.2))


func _rail(place: Transform3D, _paint: int) -> void:
	rail(place, 8.0, 0.7, Color("d8dade"))


## A low concrete block with an iron edge.
func _ledge(place: Transform3D, _paint: int) -> void:
	kit.box(&"pavement", place, Vector3.DOWN * 0.2, Vector3(1.0, 0.78, 7.0), Color.WHITE)
	for side: int in [-1, 1]:
		kit.box(&"paint", place, Vector3(side * 0.47, 0.5, 0), Vector3(0.1, 0.1, 7.02), IRON)
	kit.solid_box(place, Vector3.DOWN * 0.2, Vector3(1.0, 0.8, 7.0))


func _planter(place: Transform3D, _paint: int) -> void:
	kit.box(&"pavement", place, Vector3.DOWN * 0.3, Vector3(1.4, 0.9, 4.0), CONCRETE)
	kit.box(&"paint", place, Vector3(0, 0.55, 0), Vector3(1.1, 0.08, 3.7), Color("4a3728"))
	for i in 3:
		kit.block(&"paint", place.translated_local(Vector3(0, 0.6, (i - 1) * 1.2)), Kit.corners_of(Vector3(0.9, 0.7, 1.0), Vector2(0.4, 0.5)), Color("5d7f45").darkened(0.08 * i))
	kit.solid_box(place, Vector3.DOWN * 0.3, Vector3(1.4, 0.92, 4.0))


## A concrete road barrier.
func _barrier(place: Transform3D, _paint: int) -> void:
	kit.block(&"pavement", place.translated_local(Vector3.DOWN * 0.1), Kit.corners_of(Vector3(0.7, 0.4, 3.4), Vector2(0.34, 3.4)), CONCRETE)
	kit.box(&"pavement", place, Vector3(0, 0.3, 0), Vector3(0.3, 0.6, 3.4), CONCRETE)
	for i in 3:
		kit.box(&"paint", place, Vector3(0, 0.55, (i - 1) * 1.1), Vector3(0.32, 0.2, 0.55), ORANGE)
	kit.solid_box(place, Vector3.DOWN * 0.1, Vector3(0.34, 1.0, 3.4))


func _dumpster(place: Transform3D, _paint: int) -> void:
	kit.block(&"paint", place.translated_local(Vector3.UP * 0.12), Kit.corners_of(Vector3(1.4, 1.1, 2.6), Vector2(1.7, 2.7)), PAINTS[3].darkened(0.2))
	kit.box(&"paint", place, Vector3(0, 1.2, 0), Vector3(1.8, 0.1, 2.8), DARK)
	kit.solid_box(place, Vector3.ZERO, Vector3(1.7, 1.3, 2.7))


func _bin(place: Transform3D, _paint: int) -> void:
	kit.drum(&"paint", place * Transform3D(Basis(Vector3.BACK, PI / 2.0), Vector3(0, 0.5, 0)), 0.36, 1.0, PAINTS[3].darkened(0.3))
	kit.solid_box(place, Vector3.ZERO, Vector3(0.6, 1.0, 0.6))


## Only to look at: they are too light to stop anyone.
func _cones(place: Transform3D, _paint: int) -> void:
	for i in 4:
		var spot := place.translated_local(Vector3((i - 1.5) * 1.1, 0, sin(i * 2.1) * 0.8))
		kit.box(&"paint", spot, Vector3.ZERO, Vector3(0.42, 0.05, 0.42), DARK)
		kit.block(&"paint", spot, Kit.corners_of(Vector3(0.32, 0.7, 0.32), Vector2(0.07, 0.07)), ORANGE)
		kit.block(&"paint", spot.translated_local(Vector3.UP * 0.3), Kit.corners_of(Vector3(0.24, 0.16, 0.24), Vector2(0.18, 0.18)), Color.WHITE)


## Hot dogs, under an umbrella.
func _stand(place: Transform3D, _paint: int) -> void:
	kit.box(&"paint", place, Vector3(0, 0.35, 0), Vector3(1.1, 0.75, 2.0), CONCRETE.lightened(0.3))
	kit.box(&"paint", place, Vector3(0, 0.6, 0), Vector3(1.14, 0.25, 2.04), PAINTS[0])
	for side: int in [-1, 1]:
		kit.drum(&"paint", place.translated_local(Vector3(side * 0.53, 0.3, 0.5)), 0.3, 0.1, DARK)
	kit.box(&"paint", place, Vector3(0, 1.1, 0), Vector3(0.07, 1.4, 0.07), IRON)
	kit.block(&"paint", place.translated_local(Vector3.UP * 2.3), Kit.corners_of(Vector3(2.4, 0.6, 2.4), Vector2(0.2, 0.2)), YELLOW)
	kit.solid_box(place, Vector3.ZERO, Vector3(1.1, 1.1, 2.0))
