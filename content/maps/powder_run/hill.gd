extends "res://content/modes/racers/course.gd"
## An old road of ice down a gorge: a narrow winding chute with steep banks, timber ramps, fallen logs, and barricades of
## stakes that guide the turns. Its looks are those of Frostbite Run and the castles.
## The ground is one surface: ground() says how high it is anywhere. U is how far somewhere is from the middle of the chute.

const Barricade := preload("res://content/maps/powder_run/stun_fence.gd")
const Peaks := preload("res://content/maps/powder_run/peaks.gd")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")
const ICE := preload("res://content/maps/frostfall_surf/ice.png")
const ROCK := preload("res://content/maps/frostfall_surf/rock.png")
const GLACIER := preload("res://content/maps/frostfall_surf/glacier.png")
const TIMBER := preload("res://content/maps/powder_run/timber.png")
const MASONRY := preload("res://content/maps/powder_run/masonry.png")
const TURRET := preload("res://content/maps/cloud_turrets/turret.obj")
const LOOKOUT := preload("res://content/maps/cloud_turrets/lookout.obj")
const START := preload("res://content/banners/start_banner/start_banner.tscn")
const FINISH_BANNER := preload("res://content/banners/finish_banner/finish_banner.tscn")

const FINISH := -556.0
const FLAT := 3.5 ## Half as wide as the bottom of the chute.
const CURVE_END := 8.5 ## Up to here the banks get steeper,
const LIP := 11.0 ## and here they end in a ledge of snow.
const FENCE := 14.5 ## Nobody gets past this.
const CLIFF := 16.0 ## The sides of the gorge, from here
const CLIFF_END := 19.0 ## to here.
const BANK := 0.9 ## How steep the banks get. Beyond 1 nobody can ride there.
const SWING := 13.0 ## How far the turns go to the side,
const TURN := 150.0 ## and how long a left and a right one are together.
const ROW := 2.0
const COLUMNS: Array[float] = [-78.0, -58.0, -42.0, -30.0, -19.0, -16.0, -14.5, -11.6, -11.0, -8.5, -6.8, -5.2, -3.5, 0.0, 3.5, 5.2, 6.8, 8.5, 11.0, 11.6, 14.5, 16.0, 19.0, 30.0, 42.0, 58.0, 78.0]
const PIECE := 40 ## Rows in one mesh.

## Rows of humps right across the bottom: [first Z, how many]. Each is HUMP long.
const ROLLERS: Array[Array] = [[-96, 3], [-244, 3], [-404, 3]]
const HUMP := 11.0
const HUMP_HEIGHT := 0.42

const SPIKED_AT := 3.0 ## Coming down on the points of a barricade this fast kills. Less than on spikes on the ground, as they are higher up.

const PLANK := Color.WHITE
const BARK := Color("9a8a7c")
const OLD_STONE := Color("c9cdd6")
const DEEP := Color("9fb6cc") ## The banks, a little darker than the bottom, so that their shape shows.

## [what, U, Z].
const THINGS: Array[Array] = [
	["ramp", 1.3, -18], ["log", -2.3, -38], ["log", 2.3, -38],
	["wall", 2.0, -84], ["ramp", -1.0, -134], ["log", 2.0, -174],
	["ramp", 1.6, -236], ["log", -2.4, -290], ["log", 2.4, -290],
	["bridge", -1.0, -306], ["wall", 0, -392], ["wall", 2.2, -438],
	["bridge", 1.0, -450], ["log", -2.4, -502], ["log", 2.4, -502], ["ramp", 0, -514],
]
## Barricades that reach in from the side: [U and Z of the outer end, U and Z of the inner end].
const BARRICADES: Array[Array] = [
	[-9.5, -56.0, -1.8, -68.0], [9.5, -108.0, 1.8, -120.0], [-9.5, -190.0, -1.8, -203.0], [9.5, -216.0, 1.8, -228.0],
	[-9.5, -266.0, -1.8, -278.0], [9.5, -346.0, 1.8, -357.0], [-9.5, -368.0, -1.8, -380.0], [9.5, -412.0, 1.8, -425.0], [-9.5, -478.0, -1.8, -490.0],
]
## Ruined watchtowers along the edge of the gorge: [U, Z].
const WATCHTOWERS: Array[Array] = [[17.5, -72], [-17.5, -146], [17.5, -206], [-17.5, -262], [17.5, -330], [-17.5, -398], [17.5, -462]]


func _init() -> void:
	top = 84.0
	soften = 3.0
	profile = [[24, 0], [52, 12], [24, 0], [56, 12], [24, 0], [52, 12], [24, 0], [52, 12], [24, 0], [52, 12], [24, 0], [52, 12], [24, 0], [52, 12], [64, 0]]


func _ready() -> void:
	kit = Kit.new({snow = SNOW, ice = ICE, rock = ROCK, glacier = GLACIER, timber = TIMBER, masonry = MASONRY})
	add_child(kit.body)
	add_child(Peaks.new())
	_lay_ground()
	for thing in THINGS:
		call("_" + thing[0], _at(thing[1], thing[2]))
	for line in BARRICADES:
		_barricade(line)
	kit.finish(self)
	_fences()
	kit.finish(self, false)
	_gatehouse(0.0, START, 0.35)
	start_lights(0.6, middle(0.0)) # In front of the beams.
	_gatehouse(FINISH, FINISH_BANNER, 0.35)
	for spot in WATCHTOWERS:
		_model(LOOKOUT, _spot(spot[0], spot[1]) + Vector3.UP * 2.0)
	kit.finish(self)
	_plant()
	add_footing(FENCE, FLAT + 1.0, 2.0) # The banks begin so gently that the first metre still looks flat.


# --- The ground ------------------------------------------------------------

func middle(z: float) -> float:
	return SWING * sin(TAU * (z + 30.0) / TURN) * smoothstep(-30.0, -80.0, z) * smoothstep(FINISH, FINISH + 70.0, z)


## The share of a step to the side that also counts as away from the middle, where the pipe runs at an angle.
func _squareness(z: float) -> float:
	var turn := (middle(z + 0.5) - middle(z - 0.5))
	return 1.0 / sqrt(1.0 + turn * turn)


func ground(x: float, z: float) -> float:
	return _snow_at((x - middle(z)) * _squareness(z), z)


func _snow_at(u: float, z: float) -> float:
	var a := absf(u)
	var y := height(z)
	var tall := smoothstep(-2.0, -34.0, z) * smoothstep(FINISH, FINISH + 36.0, z) # Level at the start and the finish.
	if a > FLAT:
		var up := BANK * pow(minf(a, CURVE_END) - FLAT, 2.0) / (2.0 * (CURVE_END - FLAT))
		up += BANK * clampf(a - CURVE_END, 0.0, LIP - CURVE_END)
		y += (up + 0.3 * clampf(a - LIP, 0.0, 0.6)) * tall
	if a > CLIFF: # In uneven steps, with snow on top.
		y += clampf((a - CLIFF) / (CLIFF_END - CLIFF), 0.0, 1.0) * (6.0 + 2.5 * sin(z * 0.11 + signf(u)) + 1.5 * sin(z * 0.37 + a))
		y += maxf(a - CLIFF_END, 0.0) * (0.3 + 0.12 * sin(z * 0.05 + signf(u) * 2.0))
	if a < FLAT + 2.5:
		y += _hump(z) * (1.0 - smoothstep(FLAT, FLAT + 2.5, a))
	return y


func _hump(z: float) -> float:
	for row in ROLLERS:
		var along: float = (row[0] - z) / HUMP
		if along > 0.0 and along < row[1]:
			return HUMP_HEIGHT * (1.0 - cos(TAU * along))
	return 0.0


func _spot(u: float, z: float) -> Vector3:
	return Vector3(middle(z) + u / _squareness(z), _snow_at(u, z), z)


## Standing on the snow, facing the way the pipe goes.
func _at(u: float, z: float) -> Transform3D:
	var spot := _spot(u, z)
	return on_ground(spot.x, z, atan2(middle(z + 0.5) - middle(z - 0.5), 1.0))


func _lay_ground() -> void:
	var rows: Array[PackedVector3Array] = []
	var end: float = stretches(true)[-1][1]
	for i in int((from - end) / ROW) + 1:
		var z := from - i * ROW
		var row := PackedVector3Array()
		for u in COLUMNS:
			row.append(_spot(u, z))
		rows.append(row)
	var body := StaticBody3D.new()
	body.name = "Ground"
	body.collision_mask = 0
	add_child(body)
	var left := COLUMNS.find(-FENCE)
	var right := COLUMNS.find(FENCE)
	for first in range(0, rows.size() - 1, PIECE):
		var faces := PackedVector3Array()
		var surfaces: Dictionary[Texture2D, SurfaceTool] = {}
		for look: Texture2D in [ICE, SNOW, GLACIER, ROCK]:
			surfaces[look] = SurfaceTool.new()
			surfaces[look].begin(Mesh.PRIMITIVE_TRIANGLES)
			surfaces[look].set_smooth_group(0 if look == ICE else -1) # The rest is faceted, like the mountains.
		for i in range(first, mini(first + PIECE, rows.size() - 1)):
			for j in COLUMNS.size() - 1:
				var at: Array[Vector3] = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
				var u := (COLUMNS[j] + COLUMNS[j + 1]) / 2.0
				var cliff := absf(u) > CLIFF and absf(u) < CLIFF_END
				var look := ICE if absf(u) < LIP else (GLACIER if (i / 7 + j) % 3 else ROCK) if cliff else SNOW
				for k: int in [0, 2, 1, 0, 3, 2]:
					var edge := absf(COLUMNS[j + (1 if k in [1, 2] else 0)])
					surfaces[look].set_color(Color.WHITE.lerp(DEEP, smoothstep(FLAT, CURVE_END, edge)) if look == ICE else OLD_STONE if look == ROCK else Color.WHITE)
					surfaces[look].set_uv(Vector2(at[k].z, -at[k].y) / Kit.TEXTURE_SIZE if cliff else Vector2(at[k].x, at[k].z) / Kit.TEXTURE_SIZE)
					surfaces[look].add_vertex(at[k])
					if j >= left and j < right:
						faces.append(at[k])
			for j: int in [left, right]: # Nobody gets over the fences.
				var a := rows[i][j]
				var b := rows[i + 1][j]
				var up := Vector3.UP * 30.0
				faces.append_array([a, b, b + up, a, b + up, a + up])
		var mesh := ArrayMesh.new()
		for look in surfaces:
			surfaces[look].generate_normals()
			surfaces[look].set_material(Kit._material(look))
			surfaces[look].commit(mesh)
		var visual := MeshInstance3D.new()
		visual.mesh = mesh
		add_child(visual)
		var skin := ConcavePolygonShape3D.new()
		skin.set_faces(faces)
		skin.backface_collision = true
		var collision := CollisionShape3D.new()
		collision.shape = skin
		body.add_child(collision)
	for z: float in [from, end]:
		barrier(Vector3(0, height(z) + 15.0, z), Vector3(FENCE * 2.5, 40.0, 1.0))
		for i in 12: # Fallen rocks close off the road.
			var x := (i - 5.5) * 3.2
			var tall := 3.5 + (i * 7 % 4) * 0.9
			var place := Transform3D(Basis(Vector3.UP, i * 0.7), Vector3(x, ground(x, z) - 0.6, z + signf(z) * 1.6))
			kit.block(&"rock", place, Kit.corners_of(Vector3(4.4, tall, 3.6), Vector2(2.8, 2.0), Vector2(0.4, 0.2)), OLD_STONE)
			kit.block(&"snow", place, Transform3D(Basis.IDENTITY, Vector3(0.4, tall - 0.05, 0.2)) * Kit.corners_of(Vector3(2.9, 0.35, 2.1), Vector2(2.3, 1.5)))


# --- What to ride on -------------------------------------------------------

## Planks on a frame of beams.
func _ramp(place: Transform3D) -> void:
	_boards(place, 3.4, 5.5, 1.5)


func _boards(place: Transform3D, wide: float, long: float, tall: float) -> void:
	wedge(&"timber", place.translated_local(Vector3.DOWN * 0.03), wide, long, tall, PLANK)
	var slope := place * Transform3D(Basis(Vector3.RIGHT, atan(tall / long)), Vector3.ZERO)
	var deep := depth(place, wide, 0.0, -long)
	var far := sqrt(long * long + tall * tall)
	for side: int in [-1, 1]:
		kit.box(&"timber", slope, Vector3(side * (wide / 2.0 + 0.06), -0.25, -far / 2.0), Vector3(0.2, 0.3, far), BARK)
		kit.box(&"timber", place, Vector3(side * (wide / 2.0 + 0.06), -deep, -long + 0.12), Vector3(0.24, tall + deep - 0.04, 0.24), BARK)


## Up, along and down again, or right over it.
func _bridge(place: Transform3D) -> void:
	_boards(place, 4.4, 6.5, 1.7)
	var deck := Vector3(4.4, 0.25, 5.0)
	kit.box(&"timber", place, Vector3(0, 1.45, -9.0), deck, PLANK)
	var deep := depth(place, 4.4, -6.5, -11.5)
	kit.solid_box(place, Vector3(0, -deep, -9.0), Vector3(4.4, 1.7 + deep, 5.0))
	kit.box(&"masonry", place, Vector3(0, -deep, -9.0), Vector3(4.0, 1.45 + deep, 4.8), OLD_STONE)
	_boards(place * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -18.0)), 4.4, 6.5, 1.7)


## A fallen tree without its branches, with snow left on top of its ends.
func _log(place: Transform3D) -> void:
	var trunk := place * Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3.UP * 0.34)
	kit.drum(&"timber", trunk, 0.34, 9.0, BARK)
	for x: float in [-2.6, 0.9, 3.0]:
		kit.box(&"timber", trunk, Vector3(x, -0.1, 0.3), Vector3(0.16, 0.2, 0.42), BARK)
	kit.solid_box(place, Vector3.DOWN * 0.2, Vector3(0.36, 0.88, 9.0))
	_way_up(place, 4.5, 0.68)


## What is left of a wall, just high enough to hop on.
func _wall(place: Transform3D) -> void:
	kit.box(&"masonry", place, Vector3.DOWN * 0.3, Vector3(1.0, 0.85, 7.0), OLD_STONE)
	kit.box(&"masonry", place, Vector3.UP * 0.55, Vector3(1.16, 0.12, 7.1), Color.WHITE)
	for i in 3: # Stones that came off.
		var stone := place.translated_local(Vector3(0.95 if i % 2 else -0.95, -0.08, 2.4 - i * 2.3)).rotated_local(Vector3.UP, i * 0.8)
		kit.box(&"masonry", stone, Vector3.ZERO, Vector3(0.5, 0.34, 0.4), OLD_STONE)
	kit.solid_box(place, Vector3.DOWN * 0.3, Vector3(1.0, 0.97, 7.0))
	_way_up(place, 3.5, 0.67)


## A few planks up onto the near end of something, so that nobody at speed runs into it head on.
func _way_up(place: Transform3D, near: float, tall: float) -> void:
	wedge(&"timber", place.translated_local(Vector3(0, -0.03, near + 2.6)), 1.3, 2.7, tall + 0.04, PLANK)


## Sharpened stakes, tied to a beam, with torn red cloth so that people see them coming.
func _barricade(line: Array) -> void:
	var a := _spot(line[0], line[1])
	var b := _spot(line[2], line[3])
	var flat := Vector3(b.x - a.x, 0, b.z - a.z)
	var turn := Basis(Vector3.UP, atan2(-flat.z, flat.x))
	var count := roundi(flat.length() / 0.75)
	var points: Array[Vector3] = []
	for i in count + 1:
		var at := a.lerp(b, float(i) / count)
		points.append(Vector3(at.x, ground(at.x, at.z), at.z))
		var tall := 1.25 + (i * 5 % 4) * 0.13
		var stake := Transform3D(turn * Basis(Vector3.BACK, (i * 7 % 5 - 2) * 0.05) * Basis(Vector3.RIGHT, 0.12 if i % 2 else -0.12), points[i] + Vector3.DOWN * 0.3)
		kit.box(&"timber", stake, Vector3.ZERO, Vector3(0.26, tall, 0.26), BARK)
		kit.block(&"timber", stake.translated_local(Vector3.UP * tall), Kit.corners_of(Vector3(0.26, 0.42, 0.26), Vector2.ONE * 0.03), PLANK)
	for i in range(0, count, 4):
		var c := points[i]
		var d := points[mini(i + 4, count)]
		var slant := Basis.looking_at(d - c, Vector3.UP) * Basis(Vector3.UP, PI / 2.0) # Its X goes along the stakes, up and down hill too.
		var long := c.distance_to(d)
		var place := Transform3D(slant, (c + d) / 2.0)
		kit.box(&"timber", place, Vector3(0, 0.62, 0), Vector3(long + 0.2, 0.18, 0.4), PLANK)
		kit.solid_box(place, Vector3.DOWN * 0.3, Vector3(long, 1.5, 0.2))
		kit.block(&"snow", place, PackedVector3Array([Vector3(-0.55, 0.12, 0.24), Vector3(0.35, 0.3, 0.24), Vector3(0.35, 0.3, -0.24), Vector3(-0.55, 0.12, -0.24),
			Vector3(-0.6, 0.84, 0.22), Vector3(0.6, 0.84, 0.22), Vector3(0.6, 0.84, -0.22), Vector3(-0.6, 0.84, -0.22)]), Color("a8322a"))
		var points_on_top := HazardArea.new() # As wide as what people stand on up there, so that nobody at its side touches it.
		points_on_top.collision_layer = 0
		points_on_top.collision_mask = 2 # Players.
		points_on_top.damage = 1000
		points_on_top.min_fall_speed = SPIKED_AT
		points_on_top.impales = true
		var top_shape := BoxShape3D.new()
		top_shape.size = Vector3(long, 0.6, 0.2)
		var top_collision := CollisionShape3D.new()
		top_collision.shape = top_shape
		top_collision.position.y = 1.4
		points_on_top.add_child(top_collision)
		points_on_top.transform = place
		add_child(points_on_top)
		var area := Barricade.new()
		var shape := BoxShape3D.new()
		shape.size = Vector3(long + 0.1, 1.2, 1.7)
		var collision := CollisionShape3D.new()
		collision.shape = shape
		collision.position.y = 0.45
		area.add_child(collision)
		area.transform = place
		add_child(area)


# --- The surroundings ------------------------------------------------------

## Rough posts and rails along both edges.
func _fences() -> void:
	var step := 5.0
	for side: int in [-1, 1]:
		for i in int((from - FINISH) / step) + 4:
			var z := from - i * step
			var a := _spot(side * FENCE, z)
			var b := _spot(side * FENCE, z - step)
			var lean := Transform3D(Basis(Vector3.BACK, (i * 5 % 7 - 3) * 0.03), a)
			kit.box(&"timber", lean, Vector3.DOWN * 0.3, Vector3(0.24, 1.7, 0.24), BARK)
			kit.block(&"snow", lean.translated_local(Vector3.UP * 1.38), Kit.corners_of(Vector3(0.34, 0.16, 0.34), Vector2.ONE * 0.16))
			var way := Transform3D(Basis.looking_at(b - a), (a + b) / 2.0)
			for y: float in [0.45, 1.0]:
				kit.box(&"timber", way, Vector3(0, y, 0), Vector3(0.1, 0.16, a.distance_to(b) + 0.3), PLANK)


## Two towers with a bridge of beams between them, and a banner on it.
func _gatehouse(z: float, banner: PackedScene, forward: float) -> void:
	var x := middle(z)
	var y := height(z)
	for side: int in [-1, 1]:
		var at := Vector3(x + side * 15.4, y + 6.0, z)
		_model(TURRET, at)
		kit.solid_box(Transform3D(Basis.IDENTITY, at), Vector3.DOWN * 8.0, Vector3(11.0, 12.0, 11.0))
	var place := Transform3D(Basis.IDENTITY, Vector3(x, y, z))
	for back: float in [-0.7, 0.7]:
		kit.box(&"timber", place, Vector3(0, 5.6, back), Vector3(20.0, 0.45, 0.35), BARK)
		kit.box(&"timber", place, Vector3(0, 7.0, back), Vector3(20.0, 0.25, 0.25), BARK)
		for i in 9:
			kit.box(&"timber", place, Vector3((i - 4) * 2.4, 6.0, back), Vector3(0.22, 1.05, 0.22), BARK)
	for i in 5: # The deck, in lengths of plank.
		kit.box(&"timber", place, Vector3((i - 2) * 4.0, 6.0, 0), Vector3(3.96, 0.12, 1.7), PLANK)
	for side: int in [-1, 1]:
		var flag := banner.instantiate() as Node3D
		flag.position = Vector3(x + side * 7.6, y, z + forward)
		add_child(flag)
	for i in 24: # The line itself, laid in stone.
		kit.ground(&"masonry", [place * Vector3(i * 0.8 - 9.6, 0.03, 0.4), place * Vector3(i * 0.8 - 8.8, 0.03, 0.4),
			place * Vector3(i * 0.8 - 8.8, 0.03, -0.4), place * Vector3(i * 0.8 - 9.6, 0.03, -0.4)], Color.WHITE if i % 2 else Color("6f7078"))


func _model(mesh: Mesh, at: Vector3) -> void:
	var visual := MeshInstance3D.new()
	visual.mesh = mesh
	visual.material_override = Kit._material(load(mesh.resource_path.replace(".obj", ".png")))
	visual.position = at
	add_child(visual)


## Dark firs and boulders on top of the gorge.
func _plant() -> void:
	var tree := Kit.new({snow = SNOW, timber = TIMBER, rock = ROCK})
	tree.body.free()
	tree.box(&"timber", Transform3D.IDENTITY, Vector3.DOWN * 0.6, Vector3(0.45, 1.8, 0.45), BARK)
	for i in 4:
		var place := Transform3D(Basis(Vector3.UP, i * 0.6), Vector3.UP * (0.9 + i * 1.15))
		var wide := 3.2 - i * 0.68
		tree.block(&"rock", place, Kit.corners_of(Vector3(wide, 1.5, wide), Vector2.ONE * wide * (0.38 if i < 3 else 0.02)), Color("5c7a66"))
		tree.block(&"snow", place.translated_local(Vector3(0.1, 0.98, 0.1)), Kit.corners_of(Vector3(wide * 0.56, 0.56, wide * 0.56), Vector2.ONE * wide * (0.34 if i < 3 else 0.02)))
	_scatter(tree, 230, Vector2(21.0, 74.0), Vector2(1.1, 2.3), 5)
	var boulder := Kit.new({snow = SNOW, rock = ROCK})
	boulder.body.free()
	boulder.block(&"rock", Transform3D.IDENTITY, Kit.corners_of(Vector3(2.4, 1.6, 2.0), Vector2(1.4, 1.0), Vector2(0.3, -0.1)), OLD_STONE)
	boulder.block(&"rock", Transform3D(Basis(Vector3.UP, 0.7), Vector3(1.2, 0, 0.5)), Kit.corners_of(Vector3(1.5, 0.9, 1.4), Vector2(0.8, 0.7)), OLD_STONE)
	boulder.block(&"snow", Transform3D(Basis.IDENTITY, Vector3(0.3, 1.55, -0.1)), Kit.corners_of(Vector3(1.5, 0.22, 1.1), Vector2(1.1, 0.7)))
	_scatter(boulder, 90, Vector2(20.0, 44.0), Vector2(0.8, 2.2), 9)


## Draws one mesh in many places outside the fences, between these distances from the middle.
func _scatter(what: Kit, count: int, away: Vector2, sizes: Vector2, seed_number: int) -> void:
	var holder := Node3D.new()
	var mesh := what.finish(holder).mesh
	holder.free()
	var random := RandomNumberGenerator.new()
	random.seed = seed_number
	var spots: Array[Transform3D] = []
	for i in count:
		var at := _spot(random.randf_range(away.x, away.y) * (1 if i % 2 else -1), random.randf_range(from, stretches(true)[-1][1]))
		spots.append(Transform3D(Basis(Vector3.UP, random.randf() * TAU).scaled(Vector3.ONE * random.randf_range(sizes.x, sizes.y)), at + Vector3.DOWN * 0.5))
	# In a few groups, so that those out of sight aren't drawn.
	spots.sort_custom(func(a: Transform3D, b: Transform3D) -> bool: return a.origin.z > b.origin.z)
	for first in range(0, spots.size(), 50):
		var group := spots.slice(first, first + 50)
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = mesh
		many.instance_count = group.size()
		for i in group.size():
			many.set_instance_transform(i, group[i])
		var visual := MultiMeshInstance3D.new()
		visual.multimesh = many
		add_child(visual)
