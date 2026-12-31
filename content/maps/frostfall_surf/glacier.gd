@tool
extends MeshInstance3D
## Faceted terrain, solid building shelves and the limits of the flight area.

enum {ROCK, BLUE, ICE, FROST, SNOW}
const LOOKS: Array[Array] = [ # Texture and tint of each.
	[preload("res://content/maps/frostfall_surf/rock.png"), Color("c4cbdc")],
	[preload("res://content/maps/frostfall_surf/glacier.png"), Color("b4bccc")],
	[preload("res://content/maps/frostfall_surf/glacier.png"), Color.WHITE],
	[preload("res://content/maps/frostfall_surf/snow.png"), Color("ccd8e4")],
	[preload("res://content/maps/frostfall_surf/snow.png"), Color.WHITE],
]
const TEXTURE_SIZE := 4.0 ## Metres.
const LIGHT := Vector3(0.55, 0.76, 0.35)
const SIDES := 9
const Course := preload("res://content/maps/frostfall_surf/course.gd")
const FLOOR := -32.0 ## Where the ice goes down to, below the clouds.
## Middles of the tops people can stand and build on, and their sizes. All in line with the tiles.
const TERRACES: Array[Array] = [
	[Vector3(0, 32, 102), Vector2(16, 12)], # The start
	[Vector3(0, 20, 32), Vector2(24, 16)],
	[Vector3(0, 12, -32), Vector2(24, 16)],
	[Vector3(0, 0, -114), Vector2(16, 20)], # The finish
]
## Close beside the tracks, about level with their edges.
const PLATEAUS: Array[Vector3] = [
	Vector3(-16, 28, 72), Vector3(8, 28, 72),
	Vector3(-16, 16, 4),
	Vector3(20, 20, 16), Vector3(20, 16, -12),
	Vector3(-8, 8, -60), Vector3(16, 8, -60),
	Vector3(-16, 4, -88), Vector3(8, 4, -88),
]

var terraces := TERRACES ## Frostbite Descent has its own of these three.
var plateaus := PLATEAUS
var fins_at := 29.0 ## How far to the side the fins beyond the perimeter stand.

var _rng := RandomNumberGenerator.new()
var _surfaces: Array[SurfaceTool] = []
var _tops := SurfaceTool.new() ## The snow people stand on, which takes shadows.


func _ready() -> void:
	if has_node("FlightLimits"):
		return
	_flight_limits()
	_rng.seed = 117
	for look in LOOKS:
		_surfaces.append(SurfaceTool.new())
	for surface: SurfaceTool in _surfaces + [_tops]:
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	_mountains()
	for terrace in terraces:
		_shelf(terrace[0], terrace[1])
	for center in plateaus:
		_shelf(center, Vector2(8, 8))
		# Fins beyond the perimeter are part of the mountain backdrop.
		for i in 3:
			var tip := Vector3(signf(center.x) * (fins_at + i), center.y + 3 + i * 3, center.z + (i - 1) * 5)
			var wide := minf(5 + i, _room(tip, 6.0))
			if wide > 1.0:
				_spire(tip, wide, 6, 2, tip.y - FLOOR)
	# Pillars of ice hold up the tracks.
	for track: Dictionary in get_parent().get_node(^"Course").tracks:
		for stretch in Course.stretches(track):
			var pillars := maxi(1, roundi((stretch[0] - stretch[1]) / 45.0))
			for i in pillars:
				var z := lerpf(stretch[0], stretch[1], (i + 0.5) / pillars)
				var top := Vector3(Course.middle(track, z), Course.height(track, z) - 1.6, z)
				_spire(top, 2.6, 2.6, 1.0, top.y - FLOOR)
	var built := ArrayMesh.new()
	for i in LOOKS.size():
		_surfaces[i].set_material(_material(LOOKS[i][0], true))
		_surfaces[i].commit(built)
	_tops.set_material(_material(LOOKS[SNOW][0], false))
	mesh = _tops.commit(built)


func _mountains() -> void:
	# A distant skyline, then nearer peaks following the descent.
	for i in 32:
		var angle := TAU * i / 32
		var foot := Vector3(157 * cos(angle), -32, 228 * sin(angle))
		_peak(foot, _rng.randf_range(43, 74), _rng.randf_range(80, 150))
	for side: int in [-1, 1]:
		for i in 11:
			var z := 140.0 - i * 29 + _rng.randf_range(-7, 7)
			var width := _rng.randf_range(26, 45)
			var foot := Vector3(side * (width + _rng.randf_range(28, 40)), -32, z)
			_peak(foot, width, 52 + z * 0.15 + _rng.randf_range(0, 45))
	_peak(Vector3(-9, -32, 160), 46, 112)
	_peak(Vector3(7, -32, -181), 47, 88)
	_peak(Vector3(-18, -32, -148), 21, 55)
	_peak(Vector3(3, -32, -146), 16, 52)
	_peak(Vector3(-7, -32, -143), 13, 46)


func _material(texture: Texture2D, baked: bool) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	if baked:
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		material.albedo_color = Color(0.96, 0.98, 1.0) # As in course.gd.
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = texture
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.metallic_specular = 0.1
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	return material


func _flight_limits() -> void:
	# The four walls continue below kill_height. Leave the bottom open for falls.
	var limits := StaticBody3D.new()
	limits.name = "FlightLimits"
	limits.collision_mask = 0
	add_child(limits)
	for side: int in [-1, 1]:
		_barrier(limits, Vector3(side * 27, 26, -8), Vector3(2, 84, 244))
		_barrier(limits, Vector3(0, 26, -8 + side * 121), Vector3(52, 84, 2))
	_barrier(limits, Vector3(0, 69, -8), Vector3(56, 2, 244))


## How far something can reach to either side of here without getting into the ice. `along` is half its length in Z.
func _room(at: Vector3, along: float) -> float:
	var room := INF
	for track: Dictionary in get_parent().get_node(^"Course").tracks:
		for step in range(-ceili(along), ceili(along) + 1):
			var z := at.z + step
			if z <= track.from and z >= track.to:
				room = minf(room, absf(at.x - Course.middle(track, z)) - track.half - 0.4)
	return room


func _barrier(limits: StaticBody3D, at: Vector3, size: Vector3) -> void:
	var collision := _box(limits, at, size)
	# Invisible limits stop flight but must never support traps or walls.
	collision.add_to_group(FlatSurfaces.RULES_ONLY)
	collision.add_to_group(FlatSurfaces.BULK)


func _solid(shape: Shape3D, label: String) -> void:
	var body := StaticBody3D.new()
	body.name = "%s%d" % [label, get_child_count()]
	body.collision_mask = 0
	var collision := CollisionShape3D.new()
	collision.shape = shape
	body.add_child(collision)
	add_child(body)


## Whether these triangles come inside the flight limits.
func _is_in_reach(faces: PackedVector3Array) -> bool:
	var walls := get_node(^"FlightLimits").get_children()
	var reach := AABB(walls[0].position, Vector3.ZERO)
	for wall: CollisionShape3D in walls:
		var size: Vector3 = wall.shape.size
		reach = reach.merge(AABB(wall.position - size / 2.0, size))
	for i in range(0, faces.size(), 3):
		if AABB(faces[i], Vector3.ZERO).expand(faces[i + 1]).expand(faces[i + 2]).intersects(reach):
			return true
	return false


func _box(body: StaticBody3D, at: Vector3, size: Vector3) -> CollisionShape3D:
	var box := BoxShape3D.new()
	box.size = size
	var collision := CollisionShape3D.new()
	collision.position = at
	collision.shape = box
	body.add_child(collision)
	return collision


## A solid block of glacier with snow on top.
func _shelf(top: Vector3, size: Vector2) -> void:
	var depth := top.y - FLOOR
	var body := StaticBody3D.new()
	body.name = "Shelf%d" % get_child_count()
	body.position = top
	body.collision_mask = 0
	add_child(body)
	_box(body, Vector3.DOWN * depth * 0.5, Vector3(size.x, depth, size.y))

	# One continuous collision surface under the snow.
	var corner := top - Vector3(size.x, 0, size.y) / 2
	var x := Vector3.RIGHT * 4
	var z := Vector3.BACK * 4
	var tiles := Vector2i(size / 4)
	for i in tiles.x:
		for j in tiles.y:
			var a := corner + x * i + z * j
			for corner_at: Vector3 in [a, a + x, a + x + z, a, a + x + z, a + z]:
				_tops.set_normal(Vector3.UP)
				_tops.set_color(Color.WHITE)
				_tops.set_uv(Vector2(corner_at.x, corner_at.z) / TEXTURE_SIZE)
				_tops.add_vertex(corner_at)
	var corners := [corner, corner + tiles.x * x, corner + tiles.x * x + tiles.y * z, corner + tiles.y * z]
	for i in 4:
		var a: Vector3 = corners[i]
		var b: Vector3 = corners[(i + 1) % 4]
		var lip := Vector3.DOWN * 0.6
		var seam := Vector3.DOWN * 6.0
		var base := Vector3.DOWN * depth
		# One look on each flat side, or it would show the two triangles it is made of.
		_panel(a, b, b + lip, a + lip, SNOW, SNOW)
		_panel(a + lip, b + lip, b + seam, a + seam, ICE, ICE)
		_panel(a + seam, b + seam, b + base, a + base, BLUE, BLUE)


func _peak(base: Vector3, radius: float, height: float) -> void:
	var lean := Vector3(_rng.randf_range(-0.24, 0.24), 0, _rng.randf_range(-0.25, 0.25))
	var tip := base + lean * radius + Vector3.UP * height
	var rings: Array[PackedVector3Array] = []
	var phase := _rng.randf_range(0, TAU)
	for i in SIDES:
		var angle := phase + TAU * i / SIDES
		var ray := Vector3(cos(angle), 0, sin(angle)) * radius * _rng.randf_range(0.8, 1.0)
		var shoulder := _rng.randf_range(0.48, 0.63)
		var cap := _rng.randf_range(0.66, 0.87)
		rings.append(PackedVector3Array([base + ray,
			base.lerp(tip, shoulder) + ray * 0.67,
			base.lerp(tip, cap) + ray * (1.0 - cap) * 1.45,
			tip]))
	var faces := PackedVector3Array()
	for i in SIDES:
		var a := rings[i]
		var b := rings[(i + 1) % SIDES]
		_panel(a[0], b[0], b[1], a[1], ROCK, BLUE)
		_panel(a[1], b[1], b[2], a[2], BLUE, ICE)
		_tri(a[2], b[2], tip, SNOW)
		faces.append_array([a[0], b[0], b[1], a[0], b[1], a[1], a[1], b[1], b[2], a[1], b[2], a[2], a[2], b[2], tip])
	# Most only stand in the distance.
	if _is_in_reach(faces):
		var shape := ConcavePolygonShape3D.new()
		shape.set_faces(faces)
		shape.backface_collision = true
		_solid(shape, "Peak")


func _spire(top: Vector3, rx: float, rz: float, bevel: float, depth: float) -> void:
	var phase := _rng.randf_range(0, TAU)
	var points := PackedVector3Array()
	for i in 6:
		var u := phase + TAU * i / 6
		var v := phase + TAU * (i + 1) / 6
		var a := Vector3(rx * cos(u), 0, rz * sin(u))
		var b := Vector3(rx * cos(v), 0, rz * sin(v))
		var left := top + a - Vector3.UP * bevel
		var right := top + b - Vector3.UP * bevel
		_tri(top, top + a * 0.72, top + b * 0.72, SNOW)
		_panel(top + a * 0.72, top + b * 0.72, right, left, SNOW, FROST)
		_panel(left, right, top + b * 0.8 - Vector3.UP * depth,
			top + a * 0.8 - Vector3.UP * depth, ICE, BLUE)
		points.append_array([top + a * 0.72, left, top + a * 0.8 - Vector3.UP * depth])
	var shape := ConvexPolygonShape3D.new()
	shape.points = points
	_solid(shape, "Spire")


func _panel(a: Vector3, b: Vector3, c: Vector3, d: Vector3, first: int, second: int) -> void:
	_tri(a, b, c, first)
	_tri(a, c, d, second)


func _tri(a: Vector3, b: Vector3, c: Vector3, look: int) -> void:
	var normal := (b - a).cross(c - a).normalized()
	if normal.y < 0:
		normal = -normal
	var shade := snappedf(clampf(normal.dot(LIGHT), 0, 1), 0.25)
	var tint: Color = LOOKS[look][1]
	# Laid along the face, upright, and level with the faces beside it.
	var along := Vector3.UP.cross(normal).normalized() if normal.y < 0.99 else Vector3.RIGHT
	var up := normal.cross(along)
	for point: Vector3 in [a, b, c]:
		_surfaces[look].set_color(tint.lerp(tint * Color("91acce"), 1.0 - shade))
		_surfaces[look].set_uv(Vector2(point.dot(along), -point.dot(up)) / TEXTURE_SIZE)
		_surfaces[look].add_vertex(point)
