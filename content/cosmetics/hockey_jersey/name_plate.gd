extends MeshInstance3D
## Puts the name of whoever wears the hockey jersey on its back, above the number, for either body. Only for looks.

const HEIGHT := 0.075 ## In metres, for a name that fits. Longer ones get smaller.
const FONT: Font = preload("res://core/ui/theme/fonts/jersey_15.ttf")
const INK := Color("d8cfba")
const EDGE := Color("15110f")
const COLUMNS := 16
const ROWS := 3
const OFF := 0.008 ## How far it is in front of the cloth.

@export var bottom := 1.274 ## Where it starts and how far it may reach to each side, in metres on the body in its rest pose.
@export var half_width := 0.158

static var _backs := {} ## By mesh: how far back the cloth is at each spot.

var _holder: BoneAttachment3D
var _plate: MeshInstance3D
var _label: Label
var _title := ""
var _view: SubViewport


func _enter_tree() -> void:
	var body := get_parent() as Skeleton3D
	if body and _holder == null:
		_make.call_deferred(body)


func _exit_tree() -> void:
	if _holder:
		_holder.queue_free()
		_holder = null


func _process(_delta: float) -> void:
	if _holder:
		var title := _name_of_wearer()
		if title != _title:
			_write(title)
		var cloth := get_surface_override_material(0)
		_plate.visible = not (cloth is ShaderMaterial and cloth.shader == CharacterModel.SKIN_GHOST) # Ghosts have none.


func _name_of_wearer() -> String:
	var node := get_parent()
	while node:
		if node is Player:
			return (node as Player).name_label.text.trim_suffix(" (Builder)")
		node = node.get_parent()
	return Session.player_name # On the menu's stage.


func _make(body: Skeleton3D) -> void:
	if get_parent() != body or _holder:
		return
	_holder = BoneAttachment3D.new()
	body.add_child(_holder)
	_holder.bone_name = &"chest"
	_view = SubViewport.new()
	_view.disable_3d = true
	_view.transparent_bg = true
	_label = Label.new()
	_label.add_theme_font_override(&"font", FONT)
	_label.add_theme_font_size_override(&"font_size", 30)
	_label.add_theme_color_override(&"font_color", INK)
	_label.add_theme_color_override(&"font_outline_color", EDGE)
	_label.add_theme_constant_override(&"outline_size", 6)
	_view.add_child(_label)
	_holder.add_child(_view)
	_plate = MeshInstance3D.new()
	_plate.transform = body.get_bone_global_rest(body.find_bone(&"chest")).affine_inverse()
	var material := StandardMaterial3D.new()
	material.albedo_texture = _view.get_texture()
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	material.roughness = 1.0
	_plate.material_override = material # Whatever paints the body's clothes leaves this alone.
	_holder.add_child(_plate)
	_write(_name_of_wearer())


func _write(title: String) -> void:
	_title = title
	_label.text = title.to_upper()
	_label.reset_size()
	var size := _label.get_minimum_size().max(Vector2.ONE)
	_view.size = size
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	var share := minf(HEIGHT * size.x / size.y / 2.0, half_width)
	_plate.mesh = _strip(share, share * 2.0 * size.y / size.x)


## A strip that lies on the curve of the back.
func _strip(half: float, height: float) -> ArrayMesh:
	var build := SurfaceTool.new()
	build.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in COLUMNS + 1:
		var x := lerpf(-half, half, float(i) / COLUMNS)
		for k in ROWS + 1:
			var up := float(k) / ROWS
			var y := bottom + (HEIGHT - height) / 2.0 + height * up
			build.set_uv(Vector2(float(i) / COLUMNS, 1.0 - up))
			build.add_vertex(Vector3(x, y, _back(x, y) + OFF))
	var next := ROWS + 1
	for i in COLUMNS:
		for k in ROWS:
			for corner: int in [0, 1, next, next, 1, next + 1]:
				build.add_index(i * next + k + corner)
	build.generate_normals()
	return build.commit()


## How far back the cloth is here, in the rest pose.
func _back(x: float, y: float) -> float:
	var key := "%s %.3f %.3f" % [mesh.resource_path, x, y]
	if not _backs.has(key):
		var faces := mesh.get_faces()
		var far := 0.0
		for i in range(0, faces.size(), 3):
			var hit: Variant = Geometry3D.ray_intersects_triangle(Vector3(x, y, 0), Vector3.BACK, faces[i], faces[i + 1], faces[i + 2])
			if hit != null:
				far = maxf(far, (hit as Vector3).z)
		_backs[key] = far
	return _backs[key]
