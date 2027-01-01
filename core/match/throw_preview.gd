extends MultiMeshInstance3D
## The dotted line that shows where something would fly if thrown or slung now, up to the first thing in the way.

const STEP := 1.0 / 60.0
const STEPS := 180
const FIRST_DOT := 0.8 ## Metres along the way, so the dots don't fill the screen.
const GAP := 0.45
const RADIUS := 0.035
const MOST_DOTS := 150


func _init() -> void:
	var dot := SphereMesh.new()
	dot.radius = RADIUS
	dot.height = RADIUS * 2.0
	dot.radial_segments = 8
	dot.rings = 4
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dot.material = paint
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = dot
	multimesh.instance_count = MOST_DOTS
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	visible = false


func draw(player: Player, held: ItemDef) -> void:
	var throw := player.throw_of(held, player.camera_rig.aside())
	var at := throw[0]
	var velocity := throw[1]
	# Darts and stones fly by Arrow's rules, the rest are rigid bodies.
	var by_arrow := held.is_dart or held.stone != null
	var fall: float = Arrow.DART_FALL if by_arrow else ProjectSettings.get_setting("physics/3d/default_gravity")
	var damp: float = 0.0 if by_arrow else ProjectSettings.get_setting("physics/3d/default_linear_damp")
	var space := player.get_world_3d().direct_space_state
	var dots := 0
	var travelled := 0.0
	var next := FIRST_DOT
	for i in STEPS:
		velocity *= 1.0 - damp * STEP
		velocity += Vector3.DOWN * fall * STEP
		var to := at + velocity * STEP
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, to, Player.SOLID_MASK, [player.get_rid()]))
		if not hit.is_empty():
			to = hit.position
		var length := at.distance_to(to)
		while next <= travelled + length and dots < MOST_DOTS:
			multimesh.set_instance_transform(dots, Transform3D(Basis.IDENTITY, at.lerp(to, (next - travelled) / length)))
			dots += 1
			next += GAP
		travelled += length
		at = to
		if not hit.is_empty() or dots == MOST_DOTS:
			break
	multimesh.visible_instance_count = dots
	visible = true
