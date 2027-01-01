extends RefCounted
## Collects blocks into a few big meshes, one per texture, and their collision into one body. For building race maps in code.

const TEXTURE_SIZE := 4.0 ## Metres. Every texture has the usual 128 pixels per metre.
## The corners of each side of a block, facing out. Corners 0 to 3 go round the bottom, from the back left, and 4 to 7 round the top.
const SIDES: Array[Array] = [[4, 5, 6, 7], [3, 2, 1, 0], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]

static var _materials: Dictionary[Texture2D, StandardMaterial3D] = {}

var looks: Dictionary[StringName, Texture2D]
var body := StaticBody3D.new()
var _surfaces: Dictionary[StringName, SurfaceTool] = {}


func _init(textures: Dictionary[StringName, Texture2D]) -> void:
	looks = textures
	body.name = "Things"
	body.collision_mask = 0


## Four corners in order round a face, that is seen from the side `toward`. `spots` are where they are in the texture, in metres.
func face(look: StringName, at: Array[Vector3], toward: Vector3, tint: Color, spots: Array[Vector2]) -> void:
	if not _surfaces.has(look):
		_surfaces[look] = SurfaceTool.new()
		_surfaces[look].begin(Mesh.PRIMITIVE_TRIANGLES)
	var surface := _surfaces[look]
	for three: Array in [[0, 1, 2], [0, 2, 3]]:
		var normal := (at[three[2]] - at[three[0]]).cross(at[three[1]] - at[three[0]]).normalized()
		if normal == Vector3.ZERO:
			continue
		if normal.dot(toward) < 0.0:
			normal = -normal
			three.reverse()
		for i: int in three:
			surface.set_normal(normal)
			surface.set_color(tint)
			surface.set_uv(spots[i] / TEXTURE_SIZE)
			surface.add_vertex(at[i])


## A piece of ground, with its texture laid straight down on it.
func ground(look: StringName, at: Array[Vector3], tint := Color.WHITE) -> void:
	var spots: Array[Vector2] = []
	for corner in at:
		spots.append(Vector2(corner.x, corner.z))
	face(look, at, Vector3.UP, tint, spots)


## Any solid with eight corners, see SIDES. `corners` are relative to `place`.
func block(look: StringName, place: Transform3D, corners: PackedVector3Array, tint := Color.WHITE, without: Array[int] = []) -> void:
	var middle := Vector3.ZERO
	for corner in corners:
		middle += corner / 8.0
	for i in SIDES.size():
		if i in without:
			continue
		var at: Array[Vector3] = []
		var spots: Array[Vector2] = []
		var center := Vector3.ZERO
		for j: int in SIDES[i]:
			center += corners[j] / 4.0
		var normal := (corners[SIDES[i][2]] - corners[SIDES[i][0]]).cross(corners[SIDES[i][3]] - corners[SIDES[i][1]]).abs()
		for j: int in SIDES[i]:
			at.append(place * corners[j])
			var spot := corners[j]
			spots.append(Vector2(spot.x, spot.z) if normal.y >= maxf(normal.x, normal.z) else Vector2(spot.z, -spot.y) if normal.x > normal.z else Vector2(spot.x, -spot.y))
		face(look, at, place.basis * (center - middle), tint, spots)


## A block that gets narrower or shorter upwards: `top` is the size of its top, and `lean` how far that is moved.
static func corners_of(size: Vector3, top := Vector2(-1, -1), lean := Vector2.ZERO) -> PackedVector3Array:
	if top.x < 0.0:
		top = Vector2(size.x, size.z)
	var low := Vector2(size.x, size.z) / 2.0
	var high := top / 2.0
	var corners := PackedVector3Array()
	for way: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		corners.append(Vector3(low.x * way.x, 0.0, low.y * way.y))
	for way: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		corners.append(Vector3(high.x * way.x + lean.x, size.y, high.y * way.y + lean.y))
	return corners


## A box standing at `at` in `place`: the middle of its bottom.
func box(look: StringName, place: Transform3D, at: Vector3, size: Vector3, tint := Color.WHITE, without: Array[int] = []) -> void:
	block(look, place.translated_local(at), corners_of(size), tint, without)


## A wheel, drum or post with eight sides, along the X axis of `place`.
func drum(look: StringName, place: Transform3D, radius: float, width: float, tint: Color, sides := 8) -> void:
	for i in sides:
		var a := TAU * (i + 0.5) / sides
		var b := TAU * (i + 1.5) / sides
		var one := Vector3(0, cos(a), sin(a)) * radius
		var two := Vector3(0, cos(b), sin(b)) * radius
		var out := Vector3.RIGHT * width / 2.0
		var long := one.distance_to(two)
		face(look, [place * (one - out), place * (one + out), place * (two + out), place * (two - out)], place.basis * (one + two), tint,
			[Vector2(i * long, 0), Vector2(i * long, width), Vector2((i + 1) * long, width), Vector2((i + 1) * long, 0)])
		for hand: float in [-1.0, 1.0]:
			face(look, [place * (out * hand), place * (one + out * hand), place * (two + out * hand), place * (two + out * hand)], place.basis * (out * hand), tint,
				[Vector2.ZERO, Vector2(one.z, one.y), Vector2(two.z, two.y), Vector2(two.z, two.y)])


## Something to bump into, standing at `at` in `place`.
func solid_box(place: Transform3D, at: Vector3, size: Vector3) -> CollisionShape3D:
	var shape := BoxShape3D.new()
	shape.size = size
	return _add(shape, place.translated_local(at + Vector3.UP * size.y / 2.0))


func solid(place: Transform3D, corners: PackedVector3Array) -> CollisionShape3D:
	var shape := ConvexPolygonShape3D.new()
	shape.points = corners
	return _add(shape, place)


func _add(shape: Shape3D, place: Transform3D) -> CollisionShape3D:
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.transform = place
	body.add_child(collision)
	return collision


## Puts everything so far into the scene as one mesh, and starts on the next. Small ones can be left out when nobody sees them.
func finish(parent: Node3D, shadows := true) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	for look in _surfaces:
		_surfaces[look].set_material(_material(looks[look]))
		_surfaces[look].commit(mesh)
	_surfaces.clear()
	var visual := MeshInstance3D.new()
	visual.mesh = mesh
	if not shadows:
		visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(visual)
	return visual


static func _material(texture: Texture2D) -> StandardMaterial3D:
	if not _materials.has(texture):
		var material := StandardMaterial3D.new()
		material.vertex_color_use_as_albedo = true
		material.vertex_color_is_srgb = true
		material.albedo_texture = texture
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
		material.metallic_specular = 0.1
		_materials[texture] = material
	return _materials[texture]
