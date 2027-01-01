@tool
extends Node3D
## Everything round the farm that nobody can touch: the fence, wheat, grass, trees and hills.

const PUFF := preload("res://content/maps/cloud_turrets/puff.obj")
const LEAVES := preload("res://content/maps/cloud_turrets/clouds.gdshader")

@export var yard := Rect2(-20, -40, 44, 76) ## Inside the fence, as x and z.
@export var houses: Array[Rect2] = [Rect2(-14, -31, 31, 20), Rect2(0, 20, 8, 8)]
@export var track := Rect2(-0.2, -40, 4.4, 76) ## Where no grass grows.

var _rng := RandomNumberGenerator.new()
var _greens := {light = Color("8fa552"), middle = Color("6f8b45"), dim = Color("51703c"), dark = Color("395634")}


func _ready() -> void:
	_rng.seed = 5
	_plant_fence()
	_plant_crops()
	_plant_trees()


func _plant_fence() -> void:
	var spots: Array[Transform3D] = []
	for i in int(yard.size.x / Grid.TILE):
		for z: float in [yard.position.y, yard.end.y]:
			spots.append(Transform3D(Basis.IDENTITY, Vector3(yard.position.x + (i + 0.5) * Grid.TILE, 0, z)))
	for i in int(yard.size.y / Grid.TILE):
		for x: float in [yard.position.x, yard.end.x]:
			spots.append(Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3(x, 0, yard.position.y + (i + 0.5) * Grid.TILE)))
	_scatter(preload("res://content/maps/farm/fence.obj"), _textured(preload("res://content/maps/farm/fence.png")), spots, true)


func _plant_crops() -> void:
	var wheat: Array[Transform3D] = []
	var field := yard.grow(26.0)
	var x := field.position.x
	while x < field.end.x:
		var z := field.position.y
		while z < field.end.y:
			var at := Vector2(x, z) + Vector2(_rng.randf(), _rng.randf()) * 0.5
			if not yard.grow(1.2).has_point(at):
				wheat.append(_somehow(Vector3(at.x, 0, at.y), 0.85, 1.15))
			z += 1.3
		x += 1.3
	_scatter(preload("res://content/maps/farm/wheat.obj"), _textured(preload("res://content/maps/farm/wheat.png")), wheat, false)
	var grass: Array[Transform3D] = []
	for i in 900:
		var at := yard.position + yard.size * Vector2(_rng.randf(), _rng.randf())
		if not track.has_point(at) and not houses.any(func(house: Rect2) -> bool: return house.has_point(at)):
			grass.append(_somehow(Vector3(at.x, 0, at.y), 0.7, 1.4))
	_scatter(preload("res://content/maps/farm/grass.obj"), _textured(preload("res://content/maps/farm/grass.png")), grass, false)


func _plant_trees() -> void:
	var trunks: Array[Transform3D] = []
	var leaves: Array[Transform3D] = []
	var middle := yard.get_center()
	for i in 46:
		var way := _rng.randf() * TAU
		var at := Vector3(middle.x, 0, middle.y) + Vector3(cos(way) * (yard.size.x / 2.0 + 12.0), 0, sin(way) * (yard.size.y / 2.0 + 12.0)) * _rng.randf_range(1.0, 2.6)
		var size := _rng.randf_range(0.9, 1.5)
		trunks.append(Transform3D(Basis(Vector3.UP, way).scaled(Vector3.ONE * size), at))
		for k in 5:
			var out := Vector3(1.5, 0, 0).rotated(Vector3.UP, k * TAU / 4.0 + way) if k < 4 else Vector3.UP * 1.5
			leaves.append(_somehow(at + (out + Vector3.UP * (4.4 + _rng.randf())) * size, 1.6 * size, 2.2 * size))
	_scatter(preload("res://content/maps/farm/trunk.obj"), _textured(preload("res://content/maps/farm/trunk.png")), trunks, true)
	_scatter(PUFF, _leafy(1.0, 13.0, 0.12), leaves, true)
	var hills: Array[Transform3D] = []
	for i in 34:
		var way := i * TAU / 34.0
		var size := Vector3(_rng.randf_range(38, 62), _rng.randf_range(14, 30), _rng.randf_range(38, 62))
		hills.append(Transform3D(Basis.from_scale(size), Vector3(cos(way), 0, sin(way)) * _rng.randf_range(190, 250)))
	_scatter(PUFF, _leafy(-10.0, 50.0, 0.0), hills, false)


## Turned any way round, and a little bigger or smaller.
func _somehow(at: Vector3, smallest: float, biggest: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3.ONE * _rng.randf_range(smallest, biggest)), at)


func _textured(texture: Texture2D) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_texture = texture
	material.metallic_specular = 0.1
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	return material


## The clouds' flat tones, in green.
func _leafy(low: float, high: float, sway: float) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = LEAVES
	var tones := _greens.merged({low = low, high = high, swell = sway})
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
