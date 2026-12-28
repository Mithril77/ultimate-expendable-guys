class_name Laser
extends MeshInstance3D
## A thin red line that shows where a trap aims. Only for show.

const WIDTH := 0.01 ## In metres, up close.


func _init() -> void:
	var material := ShaderMaterial.new()
	material.shader = preload("res://core/content/laser.gdshader")
	material.set_shader_parameter(&"width", WIDTH)
	material_override = material
	mesh = BoxMesh.new()
	mesh.size = Vector3(WIDTH, WIDTH, 1.0)
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Runs from one spot in the world towards another, up to the first solid thing.
func aim(from: Vector3, to: Vector3) -> void:
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Player.SOLID_MASK))
	var end: Vector3 = to if hit.is_empty() else hit.position
	var way := from.direction_to(to)
	var turn := Basis.looking_at(way, Vector3.UP if absf(way.y) < 0.99 else Vector3.RIGHT)
	global_transform = Transform3D(turn.scaled_local(Vector3(1, 1, maxf(from.distance_to(end), 0.01))), (from + end) / 2.0)
