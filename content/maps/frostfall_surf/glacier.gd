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
const PLATEAUS := [
	Vector3(-20, 96, 72), Vector3(20, 84, 52),
	Vector3(-20, 68, 24), Vector3(20, 56, 0),
	Vector3(-20, 40, -24), Vector3(20, 32, -44),
	Vector3(-20, 16, -68), Vector3(20, 8, -88),
]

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
	# A distant skyline, then nearer peaks following the descent.
	for i in 32:
		var angle := TAU * i / 32
		var foot := Vector3(157 * cos(angle), -32, 228 * sin(angle))
		_peak(foot, _rng.randf_range(43, 74), _rng.randf_range(105, 203))
	for side: int in [-1, 1]:
		for i in 11:
			var z := 140.0 - i * 29 + _rng.randf_range(-7, 7)
			var width := _rng.randf_range(26, 45)
			var foot := Vector3(side * (width + _rng.randf_range(28, 40)), -32, z)
			_peak(foot, width, 94 + z * 0.5 + _rng.randf_range(0, 52))
	_peak(Vector3(-9, -32, 153), 46, 174)
	_peak(Vector3(7, -32, -181), 47, 88)
	_peak(Vector3(-18, -32, -144), 21, 55)
	_peak(Vector3(3, -32, -140), 16, 48)
	_peak(Vector3(-7, -32, -138), 13, 42)
	_outcrop(104, 102, -1)
	_outcrop(-120, -2, 1)
	for center: Vector3 in PLATEAUS:
		_plateau(center)
	var built := ArrayMesh.new()
	for i in LOOKS.size():
		_surfaces[i].set_material(_material(LOOKS[i][0], true))
		_surfaces[i].commit(built)
	_tops.set_material(_material(LOOKS[SNOW][0], false))
	mesh = _tops.commit(built)


func _material(texture: Texture2D, baked: bool) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	if baked:
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		material.albedo_color = Color(0.72, 0.74, 0.78) # As in course.gd.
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
	limits.position = -position
	add_child(limits)
	for side: int in [-1, 1]:
		_barrier(limits, Vector3(side * 27, 52, -8), Vector3(2, 136, 244))
		_barrier(limits, Vector3(0, 52, -8 + side * 121), Vector3(52, 136, 2))
	_barrier(limits, Vector3(0, 121, -8), Vector3(56, 2, 244))


func _barrier(limits: StaticBody3D, at: Vector3, size: Vector3) -> void:
	var collision := _box(limits, at, size)
	# Invisible limits stop flight but must never support traps or walls.
	collision.add_to_group(FlatSurfaces.RULES_ONLY)
	collision.add_to_group(FlatSurfaces.BULK)


func _box(body: StaticBody3D, at: Vector3, size: Vector3) -> CollisionShape3D:
	var box := BoxShape3D.new()
	box.size = size
	var collision := CollisionShape3D.new()
	collision.position = at
	collision.shape = box
	body.add_child(collision)
	return collision


func _plateau(center: Vector3) -> void:
	# Layout is in map coordinates. The glacier itself is offset from the grid.
	var top := center - position
	var depth := center.y + 32.0
	var body := StaticBody3D.new()
	body.name = "Plateau%d" % int(center.y)
	body.position = top
	body.collision_mask = 0
	add_child(body)
	_box(body, Vector3.DOWN * depth * 0.5, Vector3(8, depth, 8))

	# One continuous collision surface under four subtly alternating snow tiles.
	var corner := top + Vector3(-4, 0, -4)
	var x := Vector3.RIGHT * 4
	var z := Vector3.BACK * 4
	for i in 2:
		for j in 2:
			var a := corner + x * i + z * j
			for corner_at: Vector3 in [a, a + x, a + x + z, a, a + x + z, a + z]:
				_tops.set_normal(Vector3.UP)
				_tops.set_color(Color.WHITE if i == j else Color("e2eaf4"))
				_tops.set_uv(Vector2(corner_at.x, corner_at.z) / TEXTURE_SIZE)
				_tops.add_vertex(corner_at)
	var corners := [corner, corner + 2 * x, corner + 2 * (x + z), corner + 2 * z]
	for i in 4:
		var a: Vector3 = corners[i]
		var b: Vector3 = corners[(i + 1) % 4]
		var lip := Vector3.DOWN * 0.6
		var seam := Vector3.DOWN * 6.0
		var base := Vector3.DOWN * depth
		_panel(a, b, b + lip, a + lip, SNOW, FROST)
		_panel(a + lip, b + lip, b + seam, a + seam, ICE, FROST)
		_panel(a + seam, b + seam, b + base, a + base, BLUE, ROCK)
	# Fins beyond the perimeter join the shelf to the mountain backdrop.
	for i in 3:
		var tip := top + Vector3(signf(center.x) * (9 + i), 3 + i * 3, (i - 1) * 5)
		_spire(tip, 5 + i, 6, 2, depth + 12)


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
	for i in SIDES:
		var a := rings[i]
		var b := rings[(i + 1) % SIDES]
		_panel(a[0], b[0], b[1], a[1], ROCK, BLUE)
		_panel(a[1], b[1], b[2], a[2], BLUE, ICE)
		_tri(a[2], b[2], tip, SNOW)


func _outcrop(z: float, low: float, into: int) -> void:
	# Continue the underside of the terrace into a fluted glacier face.
	var lip := Vector3(-0.5, low - 0.72, z)
	var across := Vector3(-12, 0, 0)
	var along := Vector3(0, 0, into * 12)
	var bottom := Vector3(0, -low - 27, 0)
	_panel(lip, lip + across, lip + across + bottom, lip + bottom, ICE, BLUE)
	_panel(lip + along, lip, lip + bottom, lip + along + bottom, BLUE, ROCK)
	_panel(lip + across, lip + across + along, lip + across + along + bottom,
		lip + across + bottom, BLUE, ROCK)
	for i in 6:
		var edge := Vector3(-1.5 - i * 2, low, z)
		var inset := _rng.randf_range(5, 9)
		var top := edge + Vector3(0, -1.5, into * inset)
		_spire(top, 1.6, 1.6, 0.7, top.y + 32)
		var back := edge + Vector3(0, -1.6, -into * 2.0)
		_spire(back, 2.2, 2.2, 1.0, back.y + 32)
	for side: int in [-1, 1]:
		var x := -6.5 + side * 10
		var level := low
		for j in 7:
			var foot := Vector3(x + side * _rng.randf_range(0, 2), level, z + into * (j * 2 - 5))
			var rise := _rng.randf_range(3, 11) * (1.0 - j * 0.09)
			_spire(foot + Vector3.UP * rise, 3.4, 3.6, 1.8, level + rise + 32)


func _spire(top: Vector3, rx: float, rz: float, bevel: float, depth: float) -> void:
	var phase := _rng.randf_range(0, TAU)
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
