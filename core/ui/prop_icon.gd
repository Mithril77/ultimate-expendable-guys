class_name PropIcon
extends TextureRect
## A picture of a prop, taken from its model, so props need no icon files.

const PIXELS := 192

var _shown := &""
var _view := SubViewport.new()
var _camera := Camera3D.new()
var _model: Node3D


func _ready() -> void:
	_view.size = Vector2i(PIXELS, PIXELS)
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.rotation_degrees = Vector3(-25, 30, 0)
	_camera.environment = Environment.new()
	_camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_camera.environment.ambient_light_color = Color.WHITE
	_camera.environment.ambient_light_energy = 0.6
	_view.add_child(_camera)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 0, 0)
	_view.add_child(sun)
	texture = _view.get_texture()


## &"" shows nothing.
func show_prop(id: StringName) -> void:
	if id == _shown:
		return
	_shown = id
	if _model:
		_view.remove_child(_model)
		_model.queue_free()
		_model = null
	if id != &"":
		_model = PropModel.create(Registry.props[id])
		_view.add_child(_model)
		var box := PropModel.bounds(_model)
		_camera.size = box.size.length()
		if Registry.props[id].item != &"" and not Registry.props[id].on_any_side:
			# Close up on the item, with just the top of what it lies on.
			var item: Node3D = _model.get_child(-1)
			box = item.transform * PropModel.bounds(item)
			_camera.size = box.size.length() * 0.95
		_camera.position = box.get_center() + _camera.basis.z * 10.0
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
