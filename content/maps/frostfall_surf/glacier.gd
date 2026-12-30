@tool
extends MeshInstance3D
## A single decorative mesh. The course owns all collisions.

const ROCK := Color("39527c")
const BLUE := Color("497da7")
const ICE := Color("70cde0")
const FROST := Color("b3ecf5")
const SNOW := Color("f4fcff")
const LIGHT := Vector3(0.55, 0.76, 0.35)
const SIDES := 9

var _rng := RandomNumberGenerator.new()
var _surface := SurfaceTool.new()


func _ready() -> void:
	_rng.seed = 117
	_surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	# A distant skyline, then nearer peaks following the descent.
	for i in 32:
		var angle := TAU * i / 32
		var foot := Vector3(157 * cos(angle), -32, 228 * sin(angle))
		_peak(foot, _rng.randf_range(43, 74), _rng.randf_range(105, 203))
	for side: int in [-1, 1]:
		for i in 11:
			var z := 140.0 - i * 29 + _rng.randf_range(-7, 7)
			var width := _rng.randf_range(26, 45)
			var foot := Vector3(side * (width + _rng.randf_range(17, 32)), -32, z)
			_peak(foot, width, 94 + z * 0.5 + _rng.randf_range(0, 52))
	_peak(Vector3(-9, -32, 133), 46, 174)
	_peak(Vector3(7, -32, -161), 47, 88)
	_peak(Vector3(-18, -32, -124), 21, 55)
	_peak(Vector3(3, -32, -120), 16, 48)
	_peak(Vector3(-7, -32, -118), 13, 42)
	_outcrop(84, 97, -1)
	_outcrop(-99, -2, 1)
	var ice := StandardMaterial3D.new()
	ice.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ice.vertex_color_use_as_albedo = true
	ice.cull_mode = BaseMaterial3D.CULL_DISABLED
	_surface.set_material(ice)
	mesh = _surface.commit()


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
	# Continue the underside of the bank into a fluted glacier face.
	var lip := Vector3(-0.5, low - 0.76, z)
	var across := Vector3(-12, 5, 0)
	var along := Vector3(0, into * 5, into * 10)
	var bottom := Vector3(0, -low - 27, 0)
	_panel(lip, lip + across, lip + across + bottom, lip + bottom, ICE, BLUE)
	_panel(lip + along, lip, lip + bottom, lip + along + bottom, BLUE, ROCK)
	_panel(lip + across, lip + across + along, lip + across + along + bottom,
		lip + across + bottom, BLUE, ROCK)
	for i in 6:
		var edge := Vector3(-1.5 - i * 2, low + (i + 0.5) * 5 / 6.0, z)
		var inset := _rng.randf_range(5, 9)
		var top := edge + Vector3(0, -1.5 - (inset * 0.5 if into < 0 else 0.0), into * inset)
		_spire(top, 1.6, 1.6, 0.7, top.y + 32)
		var back := edge + Vector3(0, -1.6, -into * 2.0)
		_spire(back, 2.2, 2.2, 1.0, back.y + 32)
	for side: int in [-1, 1]:
		var x := -6.5 + side * 10
		var level := low + (5 if side < 0 else 0)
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


func _panel(a: Vector3, b: Vector3, c: Vector3, d: Vector3, first: Color, second: Color) -> void:
	_tri(a, b, c, first)
	_tri(a, c, d, second)


func _tri(a: Vector3, b: Vector3, c: Vector3, tint: Color) -> void:
	var normal := (b - a).cross(c - a).normalized()
	if normal.y < 0:
		normal = -normal
	var shade := snappedf(clampf(normal.dot(LIGHT), 0, 1), 0.25)
	_surface.set_color(tint.lerp(tint * Color("91acce"), 1.0 - shade))
	_surface.add_vertex(a)
	_surface.add_vertex(b)
	_surface.add_vertex(c)
