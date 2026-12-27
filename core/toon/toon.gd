extends Node
## The toon look: light with a hard edge, and thin ink outlines. On trial, so it is all put on from here as
## things enter the scene. To drop it, remove this autoload and the toon lines in skin.gdshaderinc and farm/ground.gdshader.

const INK := preload("res://core/toon/ink.gdshader")
const EDGE := 0.05 ## How soft the line between light and shade is. Toon light takes it from the roughness.
const SUN := 0.85 ## Toon light is as bright at a slant as head on, so the sun is dimmed to match.


func _enter_tree() -> void:
	if DisplayServer.get_name() != "headless":
		get_tree().node_added.connect(_on_node_added)


func _on_node_added(node: Node) -> void:
	if node is GeometryInstance3D:
		_shade(node.material_override)
		var mesh: Mesh = node.mesh if node is MeshInstance3D else node.multimesh.mesh if node is MultiMeshInstance3D and node.multimesh else null
		if mesh:
			for surface in mesh.get_surface_count():
				_shade(mesh.surface_get_material(surface))
				if node is MeshInstance3D:
					_shade(node.get_surface_override_material(surface))
	elif node is DirectionalLight3D and not node.has_meta(&"toon"):
		node.set_meta(&"toon", true)
		node.light_energy *= SUN
	elif node is WorldEnvironment:
		_ink.call_deferred(node)


func _shade(material: Material) -> void:
	var paint := material as BaseMaterial3D
	if paint and paint.diffuse_mode != BaseMaterial3D.DIFFUSE_TOON and paint.metallic < 0.3:
		paint.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON
		paint.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		paint.metallic_specular = 0.0
		paint.roughness = EDGE


## One sheet over the screen for each world: every map and the menu's yard have one environment.
func _ink(world: WorldEnvironment) -> void:
	if world.has_node(^"Ink"):
		return
	var sheet := MeshInstance3D.new()
	sheet.name = "Ink"
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	quad.material = ShaderMaterial.new()
	quad.material.shader = INK
	quad.material.render_priority = Material.RENDER_PRIORITY_MIN
	sheet.mesh = quad
	sheet.extra_cull_margin = 16000.0
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(sheet)
