@tool
extends Node3D
## Forest clearing outside the stone dungeon: fence, grass tufts, dense encircling trees, and the wooded hillside over the tunnel.

const CLEARING := Rect2(-10.0, 24.4, 20.0, 17.6) ## Runner spawn clearing, as x and z.
const PUFF := preload("res://content/maps/cloud_turrets/puff.obj")
const LEAVES := preload("res://content/maps/cloud_turrets/clouds.gdshader")

var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 77
	_plant_fence()
	_plant_grass()
	_plant_forest()


func _plant_fence() -> void:
	var spots: Array[Transform3D] = []
	# South fence behind the runners.
	for i in 5:
		spots.append(Transform3D(Basis.IDENTITY, Vector3(-8.0 + i * 4.0, 0.0, 42.0)))
	# West and east fences closing the clearing into the stone curtain walls.
	for i in 4:
		for x: float in [-10.0, 10.0]:
			spots.append(Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(x, 0.0, 26.8 + i * 4.0)))
	_scatter(preload("res://content/maps/farm/fence.obj"), _textured(preload("res://content/maps/farm/fence.png")), spots, true)


func _plant_grass() -> void:
	var grass: Array[Transform3D] = []
	for i in 480:
		var at := CLEARING.position + CLEARING.size * Vector2(_rng.randf(), _rng.randf())
		if absf(at.x) > 2.2 or at.y > 36.2:
			grass.append(_somehow(Vector3(at.x, 0.0, at.y), 0.75, 1.45))
	_scatter(preload("res://content/maps/farm/grass.obj"), _textured(preload("res://content/maps/farm/grass.png")), grass, false)


func _plant_forest() -> void:
	var trunks: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	# Dense trees ringing the clearing and lining the hillside beside the dungeon.
	for i in 72:
		var at := Vector3.ZERO
		if i < 42:
			var way := _rng.randf_range(-0.2, PI + 0.2)
			var dist := _rng.randf_range(1.0, 2.8)
			at = Vector3(cos(way) * 14.5 * dist, 0.0, 29.0 + sin(way) * 16.5 * dist)
		else:
			var side := -1.0 if i % 2 == 0 else 1.0
			at = Vector3(side * _rng.randf_range(12.5, 42.0), 0.0, _rng.randf_range(-88.0, 24.0))
		if CLEARING.grow(1.8).has_point(Vector2(at.x, at.z)):
			continue
		if at.x > -11.5 and at.x < 19.5 and at.z > -84.0 and at.z < 26.5:
			continue
		var size := _rng.randf_range(1.0, 1.75)
		var way := _rng.randf() * TAU
		trunks.append(Transform3D(Basis(Vector3.UP, way).scaled(Vector3.ONE * size), at))
		for k in 5:
			var out := Vector3(1.5, 0, 0).rotated(Vector3.UP, k * TAU / 4.0 + way) if k < 4 else Vector3.UP * 1.5
			leaves.append(_somehow(at + (out + Vector3.UP * (4.4 + _rng.randf())) * size, 1.7 * size, 2.3 * size))
	# Trees perched up on the wooded hillside over the dungeon roof.
	for i in 32:
		var at := Vector3(_rng.randf_range(-11.0, 14.0), 13.8, _rng.randf_range(-78.0, 14.0))
		var size := _rng.randf_range(0.95, 1.45)
		var way := _rng.randf() * TAU
		trunks.append(Transform3D(Basis(Vector3.UP, way).scaled(Vector3.ONE * size), at))
		for k in 4:
			var out := Vector3(1.3, 0, 0).rotated(Vector3.UP, k * TAU / 3.0 + way) if k < 3 else Vector3.UP * 1.4
			leaves.append(_somehow(at + (out + Vector3.UP * 4.2) * size, 1.6 * size, 2.1 * size))
	_scatter(preload("res://content/maps/farm/trunk.obj"), _textured(preload("res://content/maps/farm/trunk.png")), trunks, true)
	_scatter(PUFF, _leafy(1.0, 18.0, 0.1), leaves, true)

	# Mossy wooded hillside burying the flanks and roof of the 104 m dungeon (strictly outside x = -8.8..16.8 and above y = 12.8).
	var mounds: Array[Transform3D] = []
	for z: float in [-78.0, -64.0, -50.0, -36.0, -22.0, -8.0, 6.0, 16.0]:
		mounds.append(Transform3D(Basis.from_scale(Vector3(16.0, 3.0, 10.5)), Vector3(2.0, 16.0, z)))
	for z: float in [-76.0, -60.0, -44.0, -28.0, -12.0, 4.0, 16.5]:
		mounds.append(Transform3D(Basis.from_scale(Vector3(8.2, 11.5, 11.0)), Vector3(-17.8, 2.5, z)))
		mounds.append(Transform3D(Basis.from_scale(Vector3(8.2, 11.5, 11.0)), Vector3(25.8, 2.5, z)))
	# Back hill behind the finish wall (z < -81).
	mounds.append(Transform3D(Basis.from_scale(Vector3(22.0, 14.0, 9.0)), Vector3(2.0, 2.0, -90.5)))
	for i in 30:
		var way := i * TAU / 30.0
		var size := Vector3(_rng.randf_range(36, 58), _rng.randf_range(16, 32), _rng.randf_range(36, 58))
		mounds.append(Transform3D(Basis.from_scale(size), Vector3(cos(way), 0.0, sin(way)) * _rng.randf_range(150, 210)))
	_scatter(PUFF, _leafy(-4.0, 36.0, 0.0), mounds, false)


func _somehow(at: Vector3, smallest: float, biggest: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(smallest, biggest)), at)


func _textured(texture: Texture2D) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = texture
	material.metallic_specular = 0.1
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	return material


func _leafy(low: float, high: float, sway: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = LEAVES
	var tones := {light = Color("7b9648"), middle = Color("5a783a"), dim = Color("3f5c31"), dark = Color("2a4227"),
		low = low, high = high, swell = sway}
	for tone: String in tones:
		material.set_shader_parameter(tone, tones[tone])
	return material


func _scatter(mesh: Mesh, material: Material, spots: Array[Transform3D], shadows: bool) -> void:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = mesh
	many.instance_count = spots.size()
	for i in spots.size():
		many.set_instance_transform(i, spots[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = many
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)
