@tool
extends Node3D
## Each strip uses the same four corners for its riding surface and collision.
## Travel is toward -Z. Gold chevrons point toward the next ramp.

const ICE := preload("res://content/props/ice_floor/ice_floor.png")
const SNOW := Color("e7ffff")
const EDGE := Color("204364")
const GOLD := Color("ffb637")
const DEPTH := 0.8

var _frost := SurfaceTool.new()
var _paint := SurfaceTool.new()
var _ice := PhysicsMaterial.new()


func _ready() -> void:
	if has_node("Ice"):
		return
	_ice.friction = 0.02
	for surface in [_frost, _paint]:
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Start and finish share the riding surfaces. Each transfer spans three metres.
	_bank(84, 97, -1, 1)
	_bank(53, 80, 1, -1)
	# Two mirrored faces share one high spine.
	_face(Vector3(-8, 61, 22), Vector3(8, 3, 0), -1)
	_face(Vector3(0, 64, 22), Vector3(8, -3, 0), -1)
	_bank(-9, 46, -1, 1)
	_bank(-40, 29, 1, -1)
	_bank(-71, 12, -1, 0)

	_finish(_frost, ICE, "Ice")
	_finish(_paint, null, "Markings")


func _finish(surface: SurfaceTool, texture: Texture2D, label: String) -> void:
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	material.albedo_texture = texture
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	material.metallic_specular = 0.15
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	var visual := MeshInstance3D.new()
	visual.name = label
	visual.mesh = surface.commit()
	visual.material_override = material
	add_child(visual)


func _bank(z: float, height: float, side: int, exit_side: int) -> void:
	var low := Vector3(0.5 * side, height, z)
	var rise := Vector3(12 * side, 5, 0)
	_face(low + rise if side < 0 else low, Vector3(12, 5 * side, 0), exit_side)


func _face(at: Vector3, across: Vector3, exit_side: int) -> void:
	var down := Vector3(0, -14, -28)
	var right := across / across.x
	var forward := down / 28.0
	_strip(at, across, down)
	_stripe(at, right * 0.22, down, SNOW)
	_stripe(at + across, -right * 0.22, down, SNOW)
	var middle := at + across * 0.5
	_arrow(middle + forward * 12, right, forward, SNOW)
	if exit_side == 0:
		return
	var aim := (forward + right * 0.65 * exit_side).normalized()
	var lateral := (right - forward * 0.65 * exit_side).normalized()
	for offset in [21, 24]:
		_arrow(middle + forward * offset, lateral, aim, GOLD)
	for offset in [0.35, 1.05]:
		_stripe(at + down - forward * offset, across, forward * 0.28, GOLD)


func _arrow(at: Vector3, lateral: Vector3, forward: Vector3, tint: Color) -> void:
	for side in [-1, 1]:
		var wing: Vector3 = lateral * 1.4 * side
		_stripe(at + wing, forward - wing, forward * 0.55, tint)


func _stripe(at: Vector3, width: Vector3, length: Vector3, tint: Color) -> void:
	at += Vector3.UP * 0.025
	if width.cross(length).y < 0:
		_quad(_paint, at, length, width, tint)
	else:
		_quad(_paint, at, width, length, tint)


func _strip(at: Vector3, across: Vector3, down: Vector3) -> void:
	var body := StaticBody3D.new()
	body.name = "Section%d" % get_child_count()
	body.collision_mask = 0
	body.physics_material_override = _ice
	var shape := CollisionShape3D.new()
	var drop := Vector3.DOWN * DEPTH
	var hull := ConvexPolygonShape3D.new()
	hull.points = PackedVector3Array([Vector3.ZERO, across, down, across + down,
		drop, drop + across, drop + down, drop + across + down])
	shape.shape = hull
	body.position = at
	body.add_child(shape)
	add_child(body)

	var cols := roundi(across.x / 4)
	var rows := roundi(-down.z / 4)
	var u := across / cols
	var v := down / rows
	for col in cols:
		for row in rows:
			var tile := at + u * col + v * row
			var tint := Color.WHITE if (row + col) % 2 == 0 else Color("d2ebff")
			_quad(_frost, tile, u, v, tint)
	for edge in [[at, down], [at + down, across], [at + down + across, -down], [at + across, -across]]:
		_quad(_paint, edge[0], edge[1], drop * 0.78, EDGE)
		_quad(_paint, edge[0] + drop * 0.78, edge[1], drop * 0.22, Color("102440"))
	_quad(_paint, at + drop, down, across, EDGE)


func _quad(surface: SurfaceTool, at: Vector3, u: Vector3, v: Vector3, tint: Color) -> void:
	var normal := u.cross(v).normalized()
	# Use the top tile from each existing atlas.
	var uv_size := Vector2(0.217, 0.455) if surface == _frost else Vector2(0.24, 0.233)
	for corner: Vector2 in [Vector2.ZERO, Vector2.DOWN, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.RIGHT]:
		surface.set_normal(normal)
		surface.set_color(tint)
		surface.set_uv(Vector2(0.006, 0.012) + corner * uv_size)
		surface.add_vertex(at + u * corner.x + v * corner.y)
