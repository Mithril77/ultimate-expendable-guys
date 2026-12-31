extends "res://content/modes/racers/course.gd"
## A snowboard hill: a winding half-pipe with ramps, rollers and rails, and orange fences that guide the turns.
## The snow is one surface: ground() says how high it is anywhere. U is how far somewhere is from the middle of the pipe.

const Fence := preload("res://content/maps/powder_run/stun_fence.gd")
const Peaks := preload("res://content/maps/powder_run/peaks.gd")
const SNOW := preload("res://content/maps/frostfall_surf/snow.png")

const FINISH := -556.0
const FLAT := 7.0 ## Half as wide as the bottom of the pipe.
const CURVE_END := 16.0 ## Up to here the sides get steeper,
const LIP := 17.2 ## and here they end in a ledge
const LEDGE := 20.5 ## this wide. Behind it the snow goes up to the net.
const NET := 27.0
const WALL := 0.85 ## How steep the sides get. Beyond 1 nobody can ride there.
const SWING := 12.0 ## How far the turns go to the side,
const TURN := 150.0 ## and how long a left and a right one are together.
const ROW := 2.0
const COLUMNS: Array[float] = [-78.0, -58.0, -42.0, -33.0, -27.0, -20.5, -17.2, -16.0, -14.0, -12.0, -9.5, -7.0, 0.0, 7.0, 9.5, 12.0, 14.0, 16.0, 17.2, 20.5, 27.0, 33.0, 42.0, 58.0, 78.0]
const PIECE := 40 ## Rows in one mesh.

## Rows of humps right across the bottom: [first Z, how many]. Each is HUMP long.
const ROLLERS: Array[Array] = [[-96, 3], [-248, 4], [-404, 3]]
const HUMP := 11.0
const HUMP_HEIGHT := 0.42

const ORANGE := Color("f0641e")
const BLUE := Color("2f6fb5")
const RED := Color("c93a34")
const PACKED := Color("a4c6e6") ## Ice that is ridden smooth: the sides of the pipe and the ramps, so that their shape shows.

## [what, U, Z].
const THINGS: Array[Array] = [
	["kicker", 0, -22], ["rail", -4, -40], ["rail", 4, -40],
	["kicker", -4.5, -84], ["box", 4, -86], ["kicker", 0, -134],
	["rail", 0, -166], ["rail", 5, -178], ["box", 0, -206],
	["kicker", 0, -240], ["kicker", -4.5, -268], ["rail", -5, -300], ["rail", 5, -300],
	["table", 0, -322], ["rail", -4, -350], ["box", 0, -366], ["kicker", 3, -380],
	["rail", 0, -396], ["kicker", 4.5, -438], ["box", -4, -440],
	["table", 0, -457], ["rail", -4.5, -496], ["rail", 0, -500], ["rail", 4.5, -496], ["kicker", 0, -512],
]
## Fences that reach in from the side: [U and Z of its outer end, U and Z of its inner end].
const FENCES: Array[Array] = [
	[-10.0, -56.0, -1.0, -68.0], [10.0, -108.0, 1.0, -120.0], [-10.0, -190.0, -0.5, -203.0], [10.0, -216.0, 1.0, -228.0],
	[-10.0, -268.0, 0.0, -282.0], [10.0, -346.0, 1.0, -357.0], [-10.0, -366.0, -1.0, -378.0], [10.0, -412.0, 1.0, -425.0], [-10.0, -478.0, -1.0, -490.0],
]


func _init() -> void:
	top = 92.0
	soften = 3.0
	profile = [[24, 0], [56, 12], [16, 0], [64, 12], [12, 0], [64, 16], [16, 0], [64, 12], [12, 0], [64, 12], [16, 0], [56, 12], [16, 0], [64, 16], [56, 0]]


func _ready() -> void:
	kit = Kit.new({snow = SNOW, paint = PAINT})
	add_child(kit.body)
	add_child(Peaks.new())
	_lay_snow()
	for thing in THINGS:
		call("_" + thing[0], _at(thing[1], thing[2]))
	for fence in FENCES:
		_fence(_spot(fence[0], fence[1]), _spot(fence[2], fence[3]))
	kit.finish(self)
	_nets()
	kit.finish(self, false)
	_lift()
	gate(0.0, 12.0, ORANGE, middle(0.0))
	start_lights(0.0, middle(0.0))
	gate(FINISH, 12.0, BLUE, middle(FINISH))
	kit.finish(self)
	_plant_trees()
	add_footing(LEDGE, FLAT, 4.0)


# --- The snow --------------------------------------------------------------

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
	var tall := lerpf(0.35, 1.0, smoothstep(0.0, -36.0, z) * smoothstep(FINISH - 8.0, FINISH + 40.0, z))
	if a > FLAT:
		var up := WALL * pow(minf(a, CURVE_END) - FLAT, 2.0) / (2.0 * (CURVE_END - FLAT))
		up += WALL * clampf(a - CURVE_END, 0.0, LIP - CURVE_END)
		up += 0.42 * maxf(a - LEDGE, 0.0)
		if a > NET:
			up += (a - NET) * (0.12 + 0.1 * sin(z * 0.05 + signf(u) * 2.0))
		y += up * tall
	if a < 9.5:
		y += _hump(z) * (1.0 - smoothstep(FLAT, 9.5, a))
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


func _lay_snow() -> void:
	var rows: Array[PackedVector3Array] = []
	var end: float = stretches(true)[-1][1]
	for i in int((from - end) / ROW) + 1:
		var z := from - i * ROW
		var row := PackedVector3Array()
		for u in COLUMNS:
			row.append(_spot(u, z))
		rows.append(row)
	var body := StaticBody3D.new()
	body.name = "Snow"
	body.collision_mask = 0
	add_child(body)
	var net_left := COLUMNS.find(-NET)
	var net_right := COLUMNS.find(NET)
	for first in range(0, rows.size() - 1, PIECE):
		var faces := PackedVector3Array()
		var surface := SurfaceTool.new()
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
		surface.set_smooth_group(0)
		for i in range(first, mini(first + PIECE, rows.size() - 1)):
			for j in COLUMNS.size() - 1:
				var at: Array[Vector3] = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
				for k: int in [0, 2, 1, 0, 3, 2]:
					var u := COLUMNS[j + (1 if k in [1, 2] else 0)]
					surface.set_color(Color.WHITE.lerp(PACKED, smoothstep(FLAT, CURVE_END, absf(u)) if absf(u) <= LIP else 0.0))
					surface.set_uv(Vector2(at[k].x, at[k].z) / Kit.TEXTURE_SIZE)
					surface.add_vertex(at[k])
					if j >= net_left and j < net_right:
						faces.append(at[k])
			for j: int in [net_left, net_right]: # Nobody gets over the nets.
				var a := rows[i][j]
				var b := rows[i + 1][j]
				var up := Vector3.UP * 30.0
				faces.append_array([a, b, b + up, a, b + up, a + up])
		surface.generate_normals()
		surface.set_material(Kit._material(SNOW))
		var visual := MeshInstance3D.new()
		visual.mesh = surface.commit()
		add_child(visual)
		var skin := ConcavePolygonShape3D.new()
		skin.set_faces(faces)
		skin.backface_collision = true
		var collision := CollisionShape3D.new()
		collision.shape = skin
		body.add_child(collision)
	for z: float in [from, end]:
		barrier(Vector3(0, height(z) + 15.0, z), Vector3(NET * 2.5, 40.0, 1.0))
		for i in 14: # A bank of snow behind it.
			var x := (i - 6.5) * 4.2
			kit.block(&"snow", Transform3D(Basis.IDENTITY, Vector3(x, ground(x, z) - 0.5, z + signf(z) * 0.8)), Kit.corners_of(Vector3(4.3, 2.2 + (i * 7 % 3) * 0.4, 3.0), Vector2(3.4, 1.2)))


# --- What to ride on -------------------------------------------------------

func _kicker(place: Transform3D) -> void:
	wedge(&"snow", place.translated_local(Vector3.DOWN * 0.03), 4.6, 5.5, 1.5, PACKED)
	_edge_paint(place, 4.6, 5.5, 1.5, BLUE)


## A line of paint at the top of a ramp, so that people see it coming.
func _edge_paint(place: Transform3D, wide: float, long: float, tall: float, tint: Color) -> void:
	var slope := place * Transform3D(Basis(Vector3.RIGHT, atan(tall / long)), Vector3.ZERO)
	for side: int in [-1, 1]:
		kit.box(&"paint", slope, Vector3(side * (wide / 2.0 - 0.1), -0.02, -long / 2.0), Vector3(0.14, 0.03, long), tint)
	kit.box(&"paint", slope, Vector3(0, -0.02, -sqrt(long * long + tall * tall) + 0.25), Vector3(wide, 0.03, 0.4), tint)


## Up, along and down again, or right over it.
func _table(place: Transform3D) -> void:
	place = place.translated_local(Vector3.DOWN * 0.03)
	wedge(&"snow", place, 7.0, 6.5, 1.7, PACKED)
	_edge_paint(place, 7.0, 6.5, 1.7, RED)
	kit.box(&"snow", place, Vector3(0, -0.5, -9.0), Vector3(7.0, 2.2, 5.0), PACKED)
	kit.solid_box(place, Vector3(0, -0.5, -9.0), Vector3(7.0, 2.2, 5.0))
	wedge(&"snow", place * Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, -18.0)), 7.0, 6.5, 1.7, PACKED)


func _rail(place: Transform3D) -> void:
	rail(place, 9.0, 0.65, ORANGE)


## A wide wooden box to slide along.
func _box(place: Transform3D) -> void:
	kit.box(&"paint", place, Vector3.DOWN * 0.3, Vector3(1.2, 0.85, 7.0), BLUE)
	kit.box(&"paint", place, Vector3.UP * 0.55, Vector3(1.24, 0.06, 7.04), Color.WHITE)
	kit.solid_box(place, Vector3.DOWN * 0.3, Vector3(1.2, 0.91, 7.0))


## Orange netting between poles with flags, from one spot to another.
func _fence(a: Vector3, b: Vector3) -> void:
	var tall := 1.2
	var flat := Vector3(b.x - a.x, 0, b.z - a.z)
	var count := roundi(flat.length() / 2.2)
	var turn := Basis(Vector3.UP, atan2(-flat.z, flat.x))
	var points: Array[Vector3] = []
	for i in count + 1:
		var at := a.lerp(b, float(i) / count)
		points.append(Vector3(at.x, ground(at.x, at.z), at.z))
	for i in count:
		var from_here := points[i] - turn.z * 0.08
		var to_there := points[i + 1] - turn.z * 0.08
		var low := Vector3.DOWN * 0.2
		var up := Vector3.UP * tall
		var thick := turn.z * 0.16
		kit.solid(Transform3D.IDENTITY, PackedVector3Array([from_here + low, to_there + low, from_here + up, to_there + up,
			from_here + low + thick, to_there + low + thick, from_here + up + thick, to_there + up + thick]))
		_netting(points[i], points[i + 1], tall, ORANGE)
	for i in count + 1:
		var place := Transform3D(turn, points[i])
		kit.box(&"paint", place, Vector3.DOWN * 0.2, Vector3(0.09, tall + 0.35, 0.09), DARK)
		if i % 2 == 0 or i == count:
			_flag(points[i], ORANGE, 3.0 if i == count else 2.3)
	var area := Fence.new()
	var shape := BoxShape3D.new()
	var slant := Basis.looking_at(b - a, Vector3.UP) * Basis(Vector3.UP, PI / 2.0) # Its X goes along the fence, up and down hill too.
	shape.size = Vector3(a.distance_to(b) + 0.3, tall, 1.7)
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position.y = tall / 2.0 - 0.15
	area.add_child(collision)
	area.transform = Transform3D(slant, (a + b) / 2.0)
	add_child(area)


## Bands with gaps, which look like a net from any distance.
func _netting(a: Vector3, b: Vector3, tall: float, tint: Color) -> void:
	var side := (b - a).cross(Vector3.UP).normalized() * 0.03
	for i in 4:
		var low := Vector3.UP * (0.12 + i * (tall - 0.12) / 4.0)
		var high := low + Vector3.UP * (tall - 0.12) / 4.0 * 0.72
		for hand: float in [-1.0, 1.0]:
			kit.face(&"paint", [a + low + side * hand, b + low + side * hand, b + high + side * hand, a + high + side * hand], side * hand, tint,
				[Vector2(0, 0), Vector2(2, 0), Vector2(2, 0.3), Vector2(0, 0.3)])


func _flag(at: Vector3, tint: Color, tall: float) -> void:
	var place := Transform3D(Basis.IDENTITY, at)
	kit.box(&"paint", place, Vector3.DOWN * 0.2, Vector3(0.07, tall + 0.2, 0.07), Color.WHITE)
	kit.block(&"paint", place.translated_local(Vector3(0.45, tall - 0.62, 0)), PackedVector3Array([Vector3(-0.42, 0, 0.02), Vector3(0.4, 0.22, 0.02), Vector3(0.4, 0.22, -0.02), Vector3(-0.42, 0, -0.02),
		Vector3(-0.42, 0.6, 0.02), Vector3(0.4, 0.4, 0.02), Vector3(0.4, 0.4, -0.02), Vector3(-0.42, 0.6, -0.02)]), tint)


## Along both sides of the whole hill, with flags in turn.
func _nets() -> void:
	var step := 8.0
	for side: int in [-1, 1]:
		for i in int((from - FINISH) / step) + 3:
			var z := from - i * step
			var a := _spot(side * (NET - 0.1), z)
			_netting(a, _spot(side * (NET - 0.1), z - step), 1.5, ORANGE)
			kit.box(&"paint", Transform3D(Basis.IDENTITY, a), Vector3.DOWN * 0.3, Vector3(0.1, 1.9, 0.1), DARK)
			if i % 3 == 0:
				_flag(_spot(side * LEDGE, z), RED if side < 0 else BLUE, 2.6)


# --- The surroundings ------------------------------------------------------

## A chairlift up the side of the hill.
func _lift() -> void:
	var tops: Array[Vector3] = []
	for i in 10:
		var z := 10.0 - i * 64.0
		var foot := _spot(38.0, z)
		foot.x = 44.0
		foot.y = ground(44.0, z)
		var place := Transform3D(Basis.IDENTITY, foot)
		kit.box(&"paint", place, Vector3.DOWN, Vector3(0.6, 12.0, 0.6), Color("6d7681"))
		kit.box(&"paint", place, Vector3(0, 10.8, 0), Vector3(5.4, 0.35, 0.45), Color("6d7681"))
		tops.append(foot + Vector3.UP * 11.2)
	for i in tops.size() - 1:
		for side: int in [-1, 1]:
			var out := Vector3.RIGHT * side * 2.5
			var a := tops[i] + out
			var b := tops[i + 1] + out
			var place := Transform3D(Basis.looking_at(b - a), a)
			kit.box(&"paint", place, Vector3(0, 0, -a.distance_to(b) / 2.0), Vector3(0.07, 0.07, a.distance_to(b)), DARK, [1])
			for j in 3:
				var chair := Transform3D(Basis.IDENTITY, a.lerp(b, (j + 0.5) / 3.0))
				kit.box(&"paint", chair, Vector3.DOWN * 2.2, Vector3(0.07, 2.2, 0.07), DARK)
				kit.box(&"paint", chair, Vector3.DOWN * 2.3, Vector3(1.8, 0.1, 0.6), RED)
				kit.box(&"paint", chair, Vector3(0, -2.2, 0.3), Vector3(1.8, 0.7, 0.08), RED)
	kit.finish(self, false)


## One mesh of a snowy fir, drawn wherever there is room outside the nets.
func _plant_trees() -> void:
	var tree := Kit.new({snow = SNOW, paint = PAINT})
	tree.body.free()
	tree.box(&"paint", Transform3D.IDENTITY, Vector3.DOWN * 0.6, Vector3(0.45, 1.8, 0.45), Color("4b3629"))
	for i in 3:
		var place := Transform3D(Basis(Vector3.UP, i * 0.6), Vector3.UP * (0.9 + i * 1.5))
		var wide := 3.4 - i * 0.85
		tree.block(&"paint", place, Kit.corners_of(Vector3(wide, 1.5, wide), Vector2.ONE * wide * 0.42), Color("2f4a3c"))
		tree.block(&"snow", place.translated_local(Vector3.UP * 1.1), Kit.corners_of(Vector3(wide * 0.62, 0.75, wide * 0.62), Vector2.ONE * wide * (0.3 if i < 2 else 0.03)))
	var holder := Node3D.new()
	var mesh := tree.finish(holder).mesh
	holder.free()
	var random := RandomNumberGenerator.new()
	random.seed = 5
	var spots: Array[Transform3D] = []
	for i in 260:
		var z := random.randf_range(from, stretches(true)[-1][1])
		var u := random.randf_range(31.0, 74.0) * (1 if i % 2 else -1)
		var at := _spot(u, z)
		if absf(at.x - 44.0) < 5.0:
			continue
		at.y -= 0.6
		spots.append(Transform3D(Basis(Vector3.UP, random.randf() * TAU).scaled(Vector3.ONE * random.randf_range(1.1, 2.3)), at))
	# In a few groups, so that those out of sight aren't drawn.
	spots.sort_custom(func(a: Transform3D, b: Transform3D) -> bool: return a.origin.z > b.origin.z)
	for first in range(0, spots.size(), 50):
		var group := spots.slice(first, first + 50)
		var trees := MultiMesh.new()
		trees.transform_format = MultiMesh.TRANSFORM_3D
		trees.mesh = mesh
		trees.instance_count = group.size()
		for i in group.size():
			trees.set_instance_transform(i, group[i])
		var visual := MultiMeshInstance3D.new()
		visual.multimesh = trees
		add_child(visual)
