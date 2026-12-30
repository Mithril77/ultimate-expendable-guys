@tool
extends Node3D
## Each strip uses the same four corners for its riding surface and collision.
## Travel is toward -Z. The narrow gold stripes mark the two takeoffs.

const ICE := preload("res://content/props/ice_floor/ice_floor.png")
const STONE := preload("res://content/props/stone_floor/stone_floor.png")
const SNOW := Color("e7ffff")
const EDGE := Color("204364")
const GOLD := Color("ffb637")
const DEPTH := 0.8

var _frost := SurfaceTool.new()
var _rock := SurfaceTool.new()
var _paint := SurfaceTool.new()
var _ice := PhysicsMaterial.new()


func _ready() -> void:
	if has_node("Ice"):
		return
	_ice.friction = 0.02
	for surface in [_frost, _rock, _paint]:
		surface.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Dry run-up, then three descents with alternating high banks.
	_deck(84, 64, 36, false)
	_chute(64, 36, 5, 3)
	_deck(36, 28, 26, true, true)
	_deck(24, 8, 24, true)
	_chute(8, 24, 3, 5)
	_deck(-20, -28, 14, true, true)
	_deck(-32, -48, 12, true)
	_chute(-48, 12, 5, 5)
	_deck(-76, -100, 2, false)

	_finish(_frost, ICE, "Ice")
	_finish(_rock, STONE, "Stone")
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


func _chute(z: float, height: float, left: float, right: float) -> void:
	var start := Vector3(-4, height, z)
	var down := Vector3(0, -10, -28)
	var across := Vector3.RIGHT * 8
	var bank := Vector3(8, -left, 0)
	_strip(start - bank, bank, down, true)
	_strip(start, across, down, true)
	_strip(start + across, Vector3(8, right, 0), down, true)
	for side in [-1, 1]:
		var lift: float = left if side < 0 else right
		var ridge := Vector3(12 * side, height + lift, z)
		_stripe(ridge, Vector3(-0.26 * side, -0.26 * lift / 8.0, 0), down, SNOW)
		_stripe(Vector3(3.9 * side, height, z), Vector3(-0.11 * side, 0, 0), down, EDGE)
	for step in [0.14, 0.46, 0.78]:
		_arrow(start + across * 0.5 + down * step, down / 28.0, SNOW)


func _deck(z: float, end: float, height: float, icy: bool, launch := false) -> void:
	var start := Vector3(-8, height, z)
	var across := Vector3.RIGHT * 16
	var down := Vector3.FORWARD * (z - end)
	_strip(start, across, down, icy)
	for side in [-1, 1]:
		_stripe(Vector3(8 * side, height, z), Vector3(-0.26 * side, 0, 0), down, GOLD if launch else SNOW)
	if launch:
		for x in [-4, 0, 4]:
			_arrow(Vector3(x, height, end + 4), Vector3.FORWARD, GOLD)
		for offset in [0.35, 1.05]:
			_stripe(start + down + Vector3.BACK * offset, across, Vector3.FORWARD * 0.28, GOLD)
	else:
		_arrow(Vector3(0, height, z - 7), Vector3.FORWARD, SNOW)


func _arrow(at: Vector3, forward: Vector3, tint: Color) -> void:
	for side in [-1, 1]:
		_stripe(at + Vector3.RIGHT * side * 1.4, Vector3.LEFT * side * 1.4 + forward, forward * 0.55, tint)


func _stripe(at: Vector3, width: Vector3, length: Vector3, tint: Color) -> void:
	at += Vector3.UP * 0.025
	if width.cross(length).y < 0:
		_quad(_paint, at, length, width, tint)
	else:
		_quad(_paint, at, width, length, tint)


func _strip(at: Vector3, across: Vector3, down: Vector3, icy: bool) -> void:
	var body := StaticBody3D.new()
	body.name = "Section%d" % get_child_count()
	body.collision_mask = 0
	if icy:
		body.physics_material_override = _ice
	var shape := CollisionShape3D.new()
	var drop := Vector3.DOWN * DEPTH
	if across.y == 0 and down.y == 0:
		# The placement system discovers horizontal box tops.
		var box := BoxShape3D.new()
		box.size = Vector3(across.x, DEPTH, -down.z)
		shape.shape = box
		shape.position = (across + down + drop) * 0.5
	else:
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
			_quad(_frost if icy else _rock, tile, u, v, tint)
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
