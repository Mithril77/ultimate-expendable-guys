class_name PropIcon
extends TextureRect
## A picture of a prop, taken from its model, so props need no icon files.
## Renders props one at a time through one shared SubViewport and caches the images,
## because keeping a live 3D SubViewport per icon exhausts D3D12's sampler descriptor heap.

const PIXELS := 192

static var _cache: Dictionary[StringName, ImageTexture] = {}
static var _waiting: Dictionary[StringName, Array] = {}
static var _queue: Array[StringName] = []
static var _booth: SubViewport
static var _camera: Camera3D
static var _busy := false

var _shown := &""


## &"" shows nothing.
func show_prop(id: StringName) -> void:
	if id == _shown:
		return
	_shown = id
	if id == &"":
		texture = null
		return
	if _cache.has(id):
		texture = _cache[id]
		return
	texture = null
	if not _waiting.has(id):
		_waiting[id] = []
		_queue.append(id)
	_waiting[id].append(self)
	if not _busy:
		_drain()


static func _setup_booth(tree: SceneTree) -> void:
	_booth = SubViewport.new()
	_booth.size = Vector2i(PIXELS, PIXELS)
	_booth.own_world_3d = true
	_booth.transparent_bg = true
	_booth.msaa_3d = Viewport.MSAA_4X
	_booth.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_camera = Camera3D.new()
	_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	_camera.rotation_degrees = Vector3(-25, 30, 0)
	_camera.environment = Environment.new()
	_camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_camera.environment.ambient_light_color = Color.WHITE
	_camera.environment.ambient_light_energy = 0.6
	_booth.add_child(_camera)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 0, 0)
	_booth.add_child(sun)
	tree.root.add_child.call_deferred(_booth)


static func _drain() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if tree == null or DisplayServer.get_name() == "headless":
		_queue.clear()
		_waiting.clear()
		return
	_busy = true
	if not is_instance_valid(_booth):
		_setup_booth(tree)
		await tree.process_frame
	while not _queue.is_empty():
		if not is_instance_valid(_booth):
			break
		var id: StringName = _queue.pop_front()
		var model := PropModel.create(Registry.props[id])
		_booth.add_child(model)
		var box := PropModel.bounds(model)
		_camera.size = box.size.length()
		if not Registry.props[id].is_the_point():
			# Close up on the item, with just the top of what it lies on.
			var item: Node3D = model.get_child(-1)
			box = item.transform * PropModel.bounds(item)
			_camera.size = box.size.length() * 0.95
		_camera.position = box.get_center() + _camera.basis.z * 10.0
		_booth.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		if not is_instance_valid(_booth):
			break
		var image := _booth.get_texture().get_image()
		var tex: ImageTexture = ImageTexture.create_from_image(image) if image and not image.is_empty() else null
		if tex:
			_cache[id] = tex
		for icon: PropIcon in _waiting.get(id, []):
			if is_instance_valid(icon) and icon._shown == id:
				icon.texture = tex
		_waiting.erase(id)
		await tree.process_frame
		if is_instance_valid(model):
			if is_instance_valid(_booth):
				_booth.remove_child(model)
			model.queue_free()
	_busy = false
