extends Node3D
## Only the server resolves hits and moves bodies. Peers draw the cable from
## the same item and player transforms the match already replicates.

const HOOK := preload("res://content/items/grapple_hook/hook.tscn")
const REACH := 20.0
const LAUNCH_SPEED := 26.0
const REEL_SPEED := 19.0
const REEL_ACCEL := 110.0
const COOLDOWN_MS := 1100
const STOP_DISTANCE := 1.15

@onready var game := get_parent() as Match

var _pending: Dictionary[int, float] = {}
var _ready_at: Dictionary[int, int] = {}
var _reeling: Dictionary[int, int] = {} # Shooter -> loose item uid.
var _expires: Dictionary[int, int] = {}
var _cables: Dictionary[int, Dictionary] = {}


func _ready() -> void:
	Session.ended.connect(_reset)


func _reset(_reason: String) -> void:
	_pending.clear()
	_ready_at.clear()
	_reeling.clear()
	_expires.clear()
	for id: int in _cables.keys():
		_cut(id)


func _active_player(id: int) -> Player:
	if not game.state.can_act(id):
		return null
	var player := game.get_player(id)
	if not player or player.is_knocked_out() or player.is_inside() or player.is_stuck():
		return null
	return player


func _holder(id: int) -> Player:
	var player := _active_player(id)
	if not player:
		return null
	var held := game.state.held_item(id)
	return player if held and held.id == &"grapple_hook" else null


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed(&"fire") or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or not Session.is_online():
		return
	var player := _holder(multiplayer.get_unique_id())
	if player and not player.visual.is_attacking():
		_request.rpc_id(1, player.camera_rig.aside())


@rpc("any_peer", "call_local", "reliable")
func _request(aside: float) -> void:
	if not multiplayer.is_server() or not is_finite(aside):
		return
	var id := multiplayer.get_remote_sender_id()
	if Time.get_ticks_msec() < _ready_at.get(id, 0) or _reeling.has(id) or not _holder(id):
		return
	_pending[id] = clampf(aside, 0.0, 0.7)


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	for id: int in _pending:
		var player := _holder(id)
		if player and game._is_able(id):
			_ready_at[id] = Time.get_ticks_msec() + COOLDOWN_MS
			_fire(player, _pending[id])
	_pending.clear()
	for id: int in _reeling.keys():
		if not _reel(id, delta):
			_reeling.erase(id)
			_expires.erase(id)
			_cut.rpc(id)


func _ray(player: Player, start: Vector3, end: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(start, end, Player.SOLID_MASK | 2, [player.get_rid()])
	return get_world_3d().direct_space_state.intersect_ray(query)


func _loose(item: Dictionary) -> LooseItem:
	if not item.has("turn") or item.has("loaded") or item.has("inside") or item.has("thrown"):
		return null
	if item.has("fuse") or item.has("armed") or item.get("pig", {}).has("caged"):
		return null
	var body := game.item_holder.get_node_or_null(str(item.uid)) as LooseItem
	if not body or body.freeze or body.is_stuck or not body.visible:
		return null
	if body is Pig and body.stuck > 0.0:
		return null
	return body


func _fire(player: Player, aside: float) -> void:
	var shot := player.shot_from(aside)
	var start := shot.origin
	var end := start - shot.basis.z * REACH
	var hit := _ray(player, start, end)
	var sight := player._crosshair_line(aside)
	if not hit.is_empty():
		end = hit.position

	# Loose items have no collision layer. Find the closest visible centre
	# within the hook's width, stopping the search at the first solid hit.
	var uid := -1
	var closest := start.distance_to(end)
	var target := end
	for item: Dictionary in game.state.items:
		var body := _loose(item)
		if not body:
			continue
		var point := body.global_position
		var standing: bool = body is Pig and body.is_standing_person()
		if standing:
			# Test the upright body along the crosshair line. The muzzle is
			# lower and farther in than the shoulder camera.
			var near := Geometry3D.get_closest_points_between_segments(
				sight.origin, sight.origin - sight.basis.z * REACH,
				point, point + Vector3.UP * Pig.PERSON_TOP)
			if near[0].distance_to(near[1]) > Player.BODY_RADIUS:
				continue
			point = near[1]
		var depth := (point - start).dot(-shot.basis.z)
		if depth <= 0.0 or depth > closest or start.distance_to(point) > REACH:
			continue
		if not standing and point.distance_to(start - shot.basis.z * depth) > (0.5 if body is Pig else 0.35):
			continue
		if not _ray(player, start, point).is_empty():
			continue
		closest = depth
		target = point
		uid = item.uid

	var id := player.player_id
	if uid >= 0 and uid in _reeling.values():
		return

	# Consume the equipped copy on the server, even on a miss. The reel
	# belongs to the match and can finish after the launcher disappears.
	var inventory: Dictionary = game.state.players[id]
	inventory.slots[inventory.active] = &""
	inventory.fired[inventory.active] = 0
	game._dirty = true

	if uid >= 0:
		_reeling[id] = uid
		_expires[id] = Time.get_ticks_msec() + 1700
		_cast.rpc(id, target, uid, 1.7, true)
	elif hit.is_empty() or hit.collider is Player or closest < STOP_DISTANCE:
		_cast.rpc(id, end, -1, 0.16, false)
	else:
		# Player events add horizontal velocity but take the higher vertical
		# speed. Account for gravity once and let normal movement resume.
		var offset := end - (player.global_position + Vector3.UP)
		var flight := clampf(offset.length() / LAUNCH_SPEED, 0.18, 0.8)
		var speed := offset / flight + Vector3.UP * (0.5 * Player.GRAVITY * flight)
		speed.x -= player.velocity.x
		speed.z -= player.velocity.z
		player.add_event({velocity = speed})
		_cast.rpc(id, end, -1, flight, true)


func _anchor(body: LooseItem) -> Vector3:
	if body is Pig and body.is_standing_person():
		return body.global_position + Vector3.UP * 0.65
	return body.global_position


func _reel(id: int, delta: float) -> bool:
	var player := _active_player(id)
	if not player or Time.get_ticks_msec() >= _expires[id]:
		return false
	for item: Dictionary in game.state.items:
		if item.uid != _reeling[id]:
			continue
		var body := _loose(item)
		if not body:
			return false
		var chest := player.global_position + Vector3.UP
		var offset := chest - body.global_position
		var distance := offset.length()
		if distance > REACH + 1.0 or not _ray(player, chest, _anchor(body)).is_empty():
			return false
		if distance <= STOP_DISTANCE:
			body.linear_velocity *= 0.15
			_guide_princess(body, delta)
			return false
		body.is_settled = false
		body.sleeping = false
		var speed := minf(REEL_SPEED, (distance - STOP_DISTANCE + 0.2) * 10.0)
		body.linear_velocity = body.linear_velocity.move_toward(offset.normalized() * speed, REEL_ACCEL * delta)
		_guide_princess(body, delta)
		return true
	return false


# Once grounded, the Princess's ragdoll drives her capsule. Pull the
# attached bones with it so the stationary ragdoll cannot undo the reel.
func _guide_princess(body: LooseItem, delta: float) -> void:
	if not body is Pig:
		return
	var princess := (body as Pig)._model as PrincessModel
	if not princess or princess.mood != PigModel.Mood.OUT or not princess._doll:
		return
	var doll := princess._doll
	var gap := body.global_position - doll._middle()
	var goal := body.linear_velocity + gap.limit_length(1.0) * 6.0
	for part in doll._attached():
		part.linear_velocity = part.linear_velocity.move_toward(goal, REEL_ACCEL * delta)


@rpc("authority", "call_local", "reliable")
func _cast(id: int, target: Vector3, uid: int, seconds: float, latched: bool) -> void:
	_cut(id)
	var tip := HOOK.instantiate() as MeshInstance3D
	tip.visible = false
	add_child(tip)
	var player := game.get_player(id)
	if player:
		Sfx.play(&"arrow", player.global_position + Vector3.UP)
	var rope := MeshInstance3D.new()
	var wire := BoxMesh.new()
	wire.size = Vector3(0.028, 0.028, 1.0)
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = Color("cda875")
	wire.material = material
	rope.mesh = wire
	rope.visible = false
	add_child(rope)
	_cables[id] = {rope = rope, tip = tip, latched = latched, target = target, uid = uid, left = seconds, age = 0.0}


@rpc("authority", "call_local", "reliable")
func _cut(id: int) -> void:
	if _cables.has(id):
		if is_instance_valid(_cables[id].get("reel")):
			_cables[id].reel.queue_free()
		_cables[id].rope.queue_free()
		_cables[id].tip.queue_free()
		_cables.erase(id)


func _process(delta: float) -> void:
	for id: int in _cables.keys():
		var cable := _cables[id]
		cable.left -= delta
		cable.age += delta
		var player := game.get_player(id)
		if not player or cable.left <= 0.0:
			_cut(id)
			continue
		if cable.uid >= 0:
			var body := game.item_holder.get_node_or_null(str(cable.uid)) as LooseItem
			if body:
				cable.target = _anchor(body)
		var start := player.global_position + Vector3.UP * (player.eye_height() - 0.3) + player.global_basis.x * 0.25
		var end := start.move_toward(cable.target, cable.age * 160.0)
		if cable.latched and not cable.has("reel") and end.is_equal_approx(cable.target):
			Sfx.play(&"hit_metal", end, -4.0)
			cable.reel = Sfx.loop(&"grapple_reel_loop", player)
		var rope: MeshInstance3D = cable.rope
		var length := start.distance_to(end)
		rope.visible = length > 0.05
		var tip: MeshInstance3D = cable.tip
		tip.visible = length > 0.32
		if rope.visible:
			rope.global_position = (start + end) * 0.5
			var up := Vector3.RIGHT if absf(start.direction_to(end).y) > 0.99 else Vector3.UP
			rope.look_at(end, up)
			tip.global_position = end - start.direction_to(end) * 0.566
			tip.global_basis = rope.global_basis.orthonormalized() * Basis(Vector3.RIGHT, -PI / 2.0)
			var wire_length := maxf(0.01, length - 0.30)
			rope.global_position = start + start.direction_to(end) * wire_length * 0.5
			rope.scale = Vector3(1, 1, wire_length)
