class_name Burn
## Turns a ragdoll and all it wears, or a pig, to charcoal and lets it smoke. Purely cosmetic.

const CHAR := preload("res://core/player/model/char.png")
## Bones that smoke, spread over the body.
const SMOKING: Array[StringName] = [&"head", &"chest", &"hips", &"shin_l", &"shin_r"]
const SMOKE := Color(0.3, 0.29, 0.29, 0.35)


static func blacken(model: Node3D) -> void:
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for surface in mesh.mesh.get_surface_count():
			var old := mesh.get_active_material(surface)
			var texture: Texture2D
			if old is ShaderMaterial:
				if old.get_shader_parameter(&"hollow"): # Only undergarments round a skeleton, and those burn up.
					mesh.layers = 0 # Not hide(): bare feet go with the legs.
				texture = old.get_shader_parameter(&"albedo")
				if texture == null: # Thin hair.
					texture = old.get_shader_parameter(&"under")
			elif old is BaseMaterial3D:
				texture = old.albedo_texture
			var material := StandardMaterial3D.new()
			material.albedo_texture = CHAR
			material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
			material.roughness = 1.0
			material.metallic_specular = 0.1
			if texture: # Repeats, so that its pixels are as big as those it replaces.
				var size := texture.get_size() / CHAR.get_size()
				material.uv1_scale = Vector3(size.x, size.y, 1.0)
			mesh.set_surface_override_material(surface, material)


static func smoke(skeleton: Skeleton3D) -> void:
	for bone in SMOKING:
		var holder := BoneAttachment3D.new()
		skeleton.add_child(holder)
		holder.bone_name = bone
		holder.add_child(plume())


## Light smoke from one spot.
static func plume() -> CPUParticles3D:
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.vertex_color_use_as_albedo = true
	var puff := SphereMesh.new()
	puff.radius = 0.09
	puff.height = 0.18
	puff.radial_segments = 6
	puff.rings = 3
	puff.material = paint
	var growth := Curve.new()
	growth.add_point(Vector2(0, 0.3))
	growth.add_point(Vector2(1, 1))
	var fade := Gradient.new()
	fade.set_color(0, SMOKE)
	fade.set_color(1, Color(SMOKE, 0.0))
	var puffs := CPUParticles3D.new()
	puffs.amount = 5
	puffs.lifetime = 1.8
	puffs.randomness = 0.5
	puffs.local_coords = false
	puffs.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	puffs.emission_sphere_radius = 0.1
	puffs.spread = 180.0
	puffs.initial_velocity_max = 0.15
	puffs.gravity = Vector3.UP * 0.6
	puffs.scale_amount_min = 0.6
	puffs.scale_amount_max = 1.2
	puffs.scale_amount_curve = growth
	puffs.color_ramp = fade
	puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	puffs.mesh = puff
	return puffs
