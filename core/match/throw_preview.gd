extends MultiMeshInstance3D
## The dashed line that shows where something would fly if thrown or slung now, up to the first thing in the way.

const STEP := 1.0 / 60.0
const STEPS := 180
const START := 0.8 ## Metres along the way, so the line doesn't fill the screen.
const DASH := 0.5
const GAP := 0.6
const WIDTH := 0.035
const OPACITY := 0.5
const MOST_DASHES := 90


func _init() -> void:
	var dash := BoxMesh.new()
	dash.size = Vector3(WIDTH, WIDTH, 1.0) # Stretched to each dash's length.
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.albedo_color = Color(1, 1, 1, OPACITY)
	dash.material = paint
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = dash
	multimesh.instance_count = MOST_DASHES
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
	var path := PackedVector3Array([at])
	for i in STEPS:
		velocity *= 1.0 - damp * STEP
		velocity += Vector3.DOWN * fall * STEP
		var to := at + velocity * STEP
		var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(at, to, Player.SOLID_MASK, [player.get_rid()]))
		if not hit.is_empty():
			path.append(hit.position)
			break
		at = to
		path.append(at)
	_dash(path)
	visible = true


func _dash(path: PackedVector3Array) -> void:
	var dashes := 0
	var travelled := 0.0
	var next := START ## Where the next dash starts or the one under way ends.
	var from := Vector3.INF ## Where the dash under way started.
	for i in path.size() - 1:
		var length := path[i].distance_to(path[i + 1])
		while next <= travelled + length and dashes < MOST_DASHES:
			var point := path[i].lerp(path[i + 1], (next - travelled) / length)
			if from == Vector3.INF:
				from = point
				next += DASH
			else:
				_place(dashes, from, point)
				dashes += 1
				from = Vector3.INF
				next += GAP
		travelled += length
	if from != Vector3.INF and dashes < MOST_DASHES: # Cut short by what it hits.
		_place(dashes, from, path[-1])
		dashes += 1
	multimesh.visible_instance_count = dashes


func _place(index: int, from: Vector3, to: Vector3) -> void:
	var along := to - from
	var up := Vector3.UP if absf(along.normalized().y) < 0.999 else Vector3.RIGHT
	var facing := Basis.looking_at(along, up).scaled_local(Vector3(1, 1, along.length()))
	multimesh.set_instance_transform(index, Transform3D(facing, (from + to) / 2.0))
