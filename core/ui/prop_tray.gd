class_name PropTray
extends Control
## The pick phase: a dice tray seen from above. This round's props are dumped into it, roll
## around and settle, and then players click the one they want.
##
## Every machine rolls its own tray from the same seed, so they look about the same. Only an
## offer's number counts, never where it landed.

## Above this many props they shrink so that they still fit.
const ROOMY_COUNT := 5.0
const POP_SECONDS := 0.35
const MASK_LAYER := 2
const KNOCK_SPEED := 0.8 ## Slower bumps are silent.
const LINE_WIDTH := 3.0 ## On a 720 pixel high screen.

var game: Match

var _open := false
var _bodies: Array[RigidBody3D] = []
var _masks: Array[StandardMaterial3D] = []
var _hovered := -1
var _tween: Tween
var _call_tween: Tween

@onready var _picture: TextureRect = $Picture
@onready var _view: SubViewport = $View
@onready var _camera: Camera3D = $View/Camera
@onready var _items: Node3D = $View/Items
@onready var _mask_view: SubViewport = $Mask
@onready var _name: Label = $Name
@onready var _call: Label = $Call


func _ready() -> void:
	_mask_view.world_3d = _view.find_world_3d()
	$Mask/Camera.transform = _camera.transform
	$Mask/Camera.fov = _camera.fov
	_picture.texture = _view.get_texture()
	_picture.material.set_shader_parameter(&"mask", _mask_view.get_texture())
	_picture.material.set_shader_parameter(&"rarity_colors", PropDef.RARITY_COLORS)
	resized.connect(_fit)
	_fit()
	_set_running(false)


func setup(for_match: Match) -> void:
	game = for_match
	game.changed.connect(_refresh)


func is_open() -> bool:
	return _open


func _is_runner_tray() -> bool:
	return game != null and game.state.is_runner(multiplayer.get_unique_id())


func _is_item_tray() -> bool:
	return _is_runner_tray() or game != null and game.state.is_weapon_pick()


## A builder's own draw in Builder vs Runners, which they take several props from.
func _is_builder_tray() -> bool:
	return game != null and game.state.is_builder(multiplayer.get_unique_id()) and not game.state.is_weapon_pick()


func _offers() -> Array:
	if _is_builder_tray():
		return game.local_player_data().get("draw", [])
	return game.state.runner_offers if _is_runner_tray() else game.state.offers


func _can_pick_now() -> bool:
	return game.state.can_pick_runner() if _is_runner_tray() else game.state.can_pick()


func _refresh() -> void:
	var runner := _is_runner_tray()
	var me := game.local_player_data()
	var picking := false
	if runner:
		picking = game.state.phase in [MatchState.Phase.PICK, MatchState.Phase.PLACE] and not me.is_empty() and not me.picked_item and not game.state.runner_offers.is_empty()
	else:
		picking = game.state.phase == MatchState.Phase.PICK and not game.state.rules.pick_any and not me.is_empty()
	var list := _offers()
	if _open:
		for i in mini(_bodies.size(), list.size()):
			if list[i].taken_by != 0 and _bodies[i]:
				_take(i)
	if picking and not _open:
		_deal()
	elif not picking and _open:
		_close()


func _deal() -> void:
	_open = true
	_clear()
	_set_running(true)
	var list := _offers()
	var ids := list.map(func(offer: Dictionary) -> StringName: return offer.id)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([game.state.round_number, game.state.placement_round, _is_item_tray(), ids])
	var shrink := minf(1.0, sqrt(ROOMY_COUNT / ids.size()))
	for i in ids.size():
		_add_prop(Registry.props[ids[i]], i, shrink)
		var body := _bodies[i]
		# Tipped out in pairs from the left, one pair above the other.
		body.position = Vector3(rng.randf_range(-3.2, -2.2), 4.0 + 1.5 * (i / 2), rng.randf_range(0.6, 1.4) * (1 if i % 2 else -1))
		body.basis = Basis.from_euler(Vector3(rng.randf(), rng.randf(), rng.randf()) * TAU)
		body.linear_velocity = Vector3(rng.randf_range(1, 9), -3, rng.randf_range(-3, 3))
		body.angular_velocity = Vector3(rng.randf_range(-8, 8), rng.randf_range(-4, 4), rng.randf_range(-12, -4))
	Sfx.play_flat(&"tray_open")
	_picture.pivot_offset = size / 2.0
	_picture.scale = Vector2.ONE * 0.5
	modulate.a = 0.0
	_animate(Vector2.ONE, 1.0, Tween.TRANS_BACK, Tween.EASE_OUT)


func _close() -> void:
	_open = false
	_name.text = ""
	Sfx.play_flat(&"tray_close")
	_animate(Vector2.ONE * 0.5, 0.0, Tween.TRANS_QUAD, Tween.EASE_IN)
	_tween.finished.connect(func() -> void:
		_clear()
		_set_running(false))


func _animate(to_scale: Vector2, to_alpha: float, trans: Tween.TransitionType, easing: Tween.EaseType) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel().set_trans(trans).set_ease(easing)
	_tween.tween_property(_picture, ^"scale", to_scale, POP_SECONDS)
	_tween.tween_property(self, ^"modulate:a", to_alpha, POP_SECONDS)


func _add_prop(def: PropDef, index: int, shrink: float) -> void:
	var model := PropModel.create(def)
	if _is_item_tray() or not def.is_the_point():
		# Just the item, without the prop it lies on.
		model.free()
		model = Node3D.new()
		model.add_child(Registry.items[def.item].lay_out(Vector3.ZERO, 0.0))
	var box := PropModel.bounds(model)
	# Big props stay bigger than small ones, but not by as much as they really are.
	var longest := box.size[box.size.max_axis_index()]
	var fit := Transform3D().scaled(Vector3.ONE * shrink * 1.05 * pow(longest, 0.35) / longest) * Transform3D(Basis(), -box.get_center())
	var body := RigidBody3D.new()
	body.gravity_scale = 2.5
	body.continuous_cd = true
	body.angular_damp = 1.0
	body.contact_monitor = true
	body.max_contacts_reported = 2
	body.body_entered.connect(func(_other: Node) -> void:
		var speed := body.linear_velocity.length()
		if speed > KNOCK_SPEED:
			Sfx.play_flat("tray_" + def.sound_material, linear_to_db(minf(speed / 8.0, 1.0))))
	body.physics_material_override = PhysicsMaterial.new()
	body.physics_material_override.friction = 0.35 # So that they slide down flat, not lean on the rim.
	var mask := StandardMaterial3D.new()
	mask.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	# Numbers start at 4 because very dark shades don't survive the trip through 8-bit colour.
	mask.albedo_color = Color((index + 4) / 32.0, def.rarity / 8.0, 0.0)
	var parts := PropModel.meshes(model)
	for mesh in parts:
		var hull := mesh.mesh.create_convex_shape()
		hull.points = fit * parts[mesh] * hull.points
		var shape := CollisionShape3D.new()
		shape.shape = hull
		body.add_child(shape)
		var flat := MeshInstance3D.new()
		flat.mesh = mesh.mesh
		flat.layers = MASK_LAYER
		flat.material_override = mask
		flat.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh.add_child(flat)
	model.transform = fit
	body.add_child(model)
	_items.add_child(body)
	_bodies.append(body)
	_masks.append(mask)


## Lifts a prop out of the tray, showing who took it.
func _take(index: int) -> void:
	var body := _bodies[index]
	_bodies[index] = null
	body.freeze = true
	body.collision_layer = 0
	body.collision_mask = 0
	var list := _offers()
	var mine: bool = list[index].taken_by == multiplayer.get_unique_id()
	Sfx.play_flat(&"tray_grab" if mine else &"tray_taken")
	var label := _name.duplicate()
	label.text = game.state.players.get(list[index].taken_by, {name = ""}).name
	label.modulate = Color.WHITE
	add_child(label)
	_put_label(label, body)
	var lift := create_tween().set_parallel()
	lift.tween_property(body, ^"position:y", 5.0, POP_SECONDS)
	lift.tween_property(body.get_child(-1), ^"scale", Vector3.ONE * 0.001, POP_SECONDS).set_ease(Tween.EASE_IN)
	lift.tween_property(label, ^"modulate:a", 0.0, 1.0).set_delay(0.5)
	lift.finished.connect(label.queue_free)
	# Whatever leaned on it has to notice that it is gone.
	for other in _bodies:
		if other:
			other.sleeping = false


func _clear() -> void:
	for node in _items.get_children():
		node.queue_free()
	_bodies.clear()
	_masks.clear()
	_hovered = -1


func _process(_delta: float) -> void:
	if not _open:
		return
	var me := game.local_player_data()
	var runner := _is_runner_tray()
	var weapon_pick := game.state.is_weapon_pick()
	var ready := _can_pick_now()
	var free: bool = ready and not me.is_empty() and (not me.picked_item if runner or weapon_pick else me.hand.size() < game.state.builder_draw if _is_builder_tray() else me.prop == &"" and not me.placed)
	_hover(_prop_at(get_local_mouse_position()) if free else -1)
	if runner:
		_call_out("Rolling Gear..." if not ready else "Pick a Weapon or Potion!" if free else "")
	elif weapon_pick:
		_call_out("Rolling Weapons..." if not ready else "Pick a Weapon!" if free else "")
	elif _is_builder_tray() and not me.is_empty() and game.state.builder_draw > 1:
		_call_out("Rolling Props..." if not ready else "Pick %d Props!" % (game.state.builder_draw - me.hand.size()) if free else "")
	else:
		_call_out("Rolling Props..." if not ready else "Pick a Prop!" if free else "")


## The big text above the tray. It pops when picking opens.
func _call_out(text: String) -> void:
	if text == _call.text:
		return
	var ready := _can_pick_now()
	_call.text = text
	_call.modulate = Color(1.0, 0.85, 0.35) if ready else Color.WHITE
	_call.pivot_offset = _call.size / 2.0
	if _call_tween:
		_call_tween.kill()
	_call.scale = Vector2.ONE * (1.8 if ready else 1.0)
	_call_tween = create_tween()
	_call_tween.tween_property(_call, ^"scale", Vector2.ONE, POP_SECONDS).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _hovered >= 0:
		game.request_pick(_hovered)


func _hover(index: int) -> void:
	if index != _hovered:
		if index >= 0:
			Sfx.play_flat(&"hover")
		for i in _masks.size():
			_masks[i].albedo_color.b = 1.0 if i == index else 0.0
	_hovered = index
	mouse_default_cursor_shape = CURSOR_POINTING_HAND if index >= 0 else CURSOR_ARROW
	_name.text = ""
	if index >= 0:
		var def: PropDef = Registry.props[_offers()[index].id]
		_name.text = Registry.items[def.item].display_name if _is_item_tray() else def.display_name + (" (Enemy)" if def.category == PropDef.Category.ENEMY else "")
		_name.modulate = PropDef.RARITY_COLORS[def.rarity]
		_put_label(_name, _bodies[index])


## The number of the offer under a point on the screen, or -1.
func _prop_at(point: Vector2) -> int:
	var pixel := point * _view.size.y / size.y
	var from := _camera.project_ray_origin(pixel)
	var query := PhysicsRayQueryParameters3D.create(from, from + _camera.project_ray_normal(pixel) * 30.0)
	var hit := _view.find_world_3d().direct_space_state.intersect_ray(query)
	return _bodies.find(hit.collider) if hit.get("collider") is RigidBody3D else -1


func _put_label(label: Label, body: Node3D) -> void:
	label.reset_size()
	label.position = _camera.unproject_position(body.position) * size.y / _view.size.y - label.size / 2.0


## Renders at the window's real resolution, which the stretched interface doesn't have.
func _fit() -> void:
	var pixels := Vector2i(size * get_viewport().get_stretch_transform().get_scale()).maxi(2)
	_view.size = pixels
	_mask_view.size = pixels
	_picture.pivot_offset = size / 2.0
	_picture.material.set_shader_parameter(&"width", LINE_WIDTH * pixels.y / 720.0)


func _set_running(on: bool) -> void:
	visible = on
	var mode := SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	_view.render_target_update_mode = mode
	_mask_view.render_target_update_mode = mode
