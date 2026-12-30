extends Node3D
## Only the server resolves hits, reels loose targets and attaches grapple swings.
## Peers draw swinging ropes from synced Player grapple state, and reel/miss
## cables from the match RPCs.

const HOOK := preload("res://content/items/grapple_hook/hook.tscn")
const REACH := 20.0
const REEL_SPEED := 19.0
const REEL_ACCEL := 110.0
const PLAYER_PULL_MAX := 28.0
const COOLDOWN_MS := 600
const REEL_GRACE_MS := 150
const STOP_DISTANCE := 1.15

@onready var game := get_parent() as Match

var _pending: Dictionary[int, float] = {}
var _ready_at: Dictionary[int, int] = {}
var _reeling: Dictionary[int, int] = {} # Shooter -> loose item uid.
var _expires: Dictionary[int, int] = {}
var _reel_started: Dictionary[int, int] = {}
var _reel_held: Dictionary[int, bool] = {}
var _anchors: Dictionary[int, Dictionary] = {} # Shooter -> {collider, since_tick}
var _cables: Dictionary[int, Dictionary] = {} # Non-swing cables (items, players, misses).
var _swing_cables: Dictionary[int, Dictionary] = {} # Active geometry-swing ropes driven by Player.grapple_active.


func _ready() -> void:
	Session.ended.connect(_reset)


func _reset(_reason: String) -> void:
	_pending.clear()
	_ready_at.clear()
	_reeling.clear()
	_expires.clear()
	_reel_started.clear()
	_reel_held.clear()
	_anchors.clear()
	for id: int in _cables.keys():
		_cut(id)
	for id: int in _swing_cables.keys():
		_free_swing_cable(id)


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
	if not held or held.id != &"grapple_hook" or game.state.ammo_of(id) <= 0:
		return null
	return player


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed(&"fire") or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or not Session.is_online():
		return
	var player := _holder(multiplayer.get_unique_id())
	if player and not player.visual.is_attacking() and not player.grapple_active:
		_request.rpc_id(1, player.camera_rig.aside())


@rpc("any_peer", "call_local", "reliable")
func _request(aside: float) -> void:
	if not multiplayer.is_server() or not is_finite(aside):
		return
	var id := multiplayer.get_remote_sender_id()
	var player := _holder(id)
	if Time.get_ticks_msec() < _ready_at.get(id, 0) or _reeling.has(id) or not player or player.grapple_active:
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
			_reel_started.erase(id)
			_reel_held.erase(id)
			_cut.rpc(id)
	for id: int in _anchors.keys():
		var anchor: Dictionary = _anchors[id]
		var player := game.get_player(id)
		if not player:
			_anchors.erase(id)
			continue
		if not is_instance_valid(anchor.collider):
			player.add_event({grapple = false})
			_anchors.erase(id)
		elif NetworkTime.tick >= anchor.since_tick and not player.grapple_active:
			_anchors.erase(id)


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


## Returns the scene node for any item the grappler can pull, including items
## still sitting on their spawn pad or box.
func _pullable(item: Dictionary) -> Node3D:
	if item.has("loaded") or item.has("inside") or item.has("thrown"):
		return null
	if item.has("fuse") or item.has("armed") or item.get("pig", {}).has("caged"):
		return null
	var node := game.item_holder.get_node_or_null(str(item.uid)) as Node3D
	if not node or not node.visible:
		return null
	if node is LooseItem:
		if node.freeze or node.is_stuck:
			return null
		if node is Pig and node.stuck > 0.0:
			return null
	return node


func _item_point(item: Dictionary, node: Node3D) -> Vector3:
	if node is LooseItem:
		return node.global_position
	var def: ItemDef = Registry.items[item.id]
	var lift := MatchState.PIG_MIDDLE if item.has("pig") else MatchState.CHEST_MIDDLE if def.in_arms else MatchState.LAID_MIDDLE
	return item.at + Vector3.UP * lift


func _fire(player: Player, aside: float) -> void:
	var shot := player.shot_from(aside)
	var start := shot.origin
	var end := start - shot.basis.z * REACH
	var hit := _ray(player, start, end)
	var sight := player._crosshair_line(aside)
	if not hit.is_empty():
		end = hit.position

	# Items have no solid collision layer. Find the closest visible item (loose
	# or still on its spawn pad/box) within the hook's width.
	var uid := -1
	var hit_item: Dictionary = {}
	var closest := start.distance_to(end)
	var target := end
	for item: Dictionary in game.state.items:
		var node := _pullable(item)
		if not node:
			continue
		var point := _item_point(item, node)
		var standing: bool = (node is Pig and node.is_standing_person()) or node is PrincessModel
		if standing:
			var base: Vector3 = node.global_position if node is LooseItem else item.at
			# Test the upright body along the crosshair line. The muzzle is
			# lower and farther in than the shoulder camera.
			var near := Geometry3D.get_closest_points_between_segments(
				sight.origin, sight.origin - sight.basis.z * REACH,
				base, base + Vector3.UP * Pig.PERSON_TOP)
			if near[0].distance_to(near[1]) > Player.BODY_RADIUS:
				continue
			point = near[1]
		var depth := (point - start).dot(-shot.basis.z)
		var margin := 0.35 if not item.has("turn") else 0.0
		if depth <= 0.0 or depth > closest + margin or start.distance_to(point) > REACH:
			continue
		var is_animal: bool = node is Pig or item.has("pig")
		if not standing and point.distance_to(start - shot.basis.z * depth) > (0.5 if is_animal else 0.4):
			continue
		if not _ray(player, start, point).is_empty():
			continue
		closest = depth
		target = point
		uid = item.uid
		hit_item = item

	var id := player.player_id
	if uid >= 0 and uid in _reeling.values():
		return

	# Spend one shot from the grappler's ammo pool (6 max), even on a miss.
	if not game.state.shoot(id):
		return
	game._dirty = true

	if uid >= 0:
		if not hit_item.has("turn"):
			game.state.loosen(hit_item)
			hit_item.erase("on")
			hit_item.erase("side")
			game._sync_items()
		var now := Time.get_ticks_msec()
		_reeling[id] = uid
		_expires[id] = now + 1700
		_reel_started[id] = now
		_reel_held[id] = player.input.fire
		_cast.rpc(id, target, uid, 0, 1.7, true)
	elif not hit.is_empty() and hit.collider is Player and closest >= STOP_DISTANCE:
		var victim := hit.collider as Player
		if victim != player and victim.form == Player.Form.ALIVE:
			var to_shooter := (player.global_position + Vector3.UP) - (victim.global_position + Vector3.UP)
			var flight := clampf(to_shooter.length() / REEL_SPEED, 0.2, 0.7)
			var pull := to_shooter / flight + Vector3.UP * (0.5 * Player.GRAVITY * flight * 0.5)
			pull = pull.limit_length(PLAYER_PULL_MAX)
			pull.x -= victim.velocity.x
			pull.z -= victim.velocity.z
			victim.add_event({velocity = pull, grapple = false})
			_cast.rpc(id, hit.position, -1, victim.player_id, flight, true)
		else:
			_cast.rpc(id, end, -1, 0, 0.16, false)
	elif hit.is_empty() or closest < STOP_DISTANCE:
		_cast.rpc(id, end, -1, 0, 0.16, false)
	else:
		# Attach a swinging rope to solid geometry. Player._rollback_tick()
		# runs the pendulum physics while `fire` is held and syncs grapple state.
		var chest := player.global_position + Vector3.UP * Player.GRAPPLE_ATTACH_HEIGHT
		var length := clampf(chest.distance_to(end), Player.GRAPPLE_MIN_LENGTH, REACH)
		player.add_event({grapple = end, grapple_length = length})
		_anchors[id] = {collider = hit.collider, since_tick = NetworkTime.tick + 2}


func _anchor(body: LooseItem) -> Vector3:
	if body is Pig and body.is_standing_person():
		return body.global_position + Vector3.UP * 0.65
	return body.global_position


func _reel(id: int, delta: float) -> bool:
	var player := _active_player(id)
	var now := Time.get_ticks_msec()
	if not player or now >= _expires[id]:
		return false
	if player.input.fire:
		_reel_held[id] = true
	elif _reel_held.get(id, false) or now - _reel_started.get(id, now) >= REEL_GRACE_MS:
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


func _make_cable() -> Dictionary:
	var tip := HOOK.instantiate() as MeshInstance3D
	tip.visible = false
	add_child(tip)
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
	return {rope = rope, tip = tip, age = 0.0}


func _position_cable(cable: Dictionary, start: Vector3, end: Vector3) -> void:
	var rope: MeshInstance3D = cable.rope
	var tip: MeshInstance3D = cable.tip
	var length := start.distance_to(end)
	rope.visible = length > 0.05
	tip.visible = length > 0.32
	if rope.visible:
		var dir := start.direction_to(end)
		var up := Vector3.RIGHT if absf(dir.y) > 0.99 else Vector3.UP
		rope.global_position = (start + end) * 0.5
		rope.look_at(end, up)
		tip.global_position = end - dir * 0.566
		tip.global_basis = rope.global_basis.orthonormalized() * Basis(Vector3.RIGHT, -PI / 2.0)
		var wire_length := maxf(0.01, length - 0.30)
		rope.global_position = start + dir * wire_length * 0.5
		rope.scale = Vector3(1, 1, wire_length)


func _hand_origin(player: Player) -> Vector3:
	return player.global_position + Vector3.UP * (player.eye_height() - 0.3) + player.global_basis.x * 0.25


@rpc("authority", "call_local", "reliable")
func _cast(id: int, target: Vector3, uid: int, target_player: int, seconds: float, latched: bool) -> void:
	_cut(id)
	var cable := _make_cable()
	var player := game.get_player(id)
	if player:
		Sfx.play(&"arrow", player.global_position + Vector3.UP)
	cable.latched = latched
	cable.target = target
	cable.uid = uid
	cable.target_player = target_player
	cable.left = seconds
	_cables[id] = cable


@rpc("authority", "call_local", "reliable")
func _cut(id: int) -> void:
	if _cables.has(id):
		if is_instance_valid(_cables[id].get("reel")):
			_cables[id].reel.queue_free()
		_cables[id].rope.queue_free()
		_cables[id].tip.queue_free()
		_cables.erase(id)


func _free_swing_cable(id: int) -> void:
	if _swing_cables.has(id):
		if is_instance_valid(_swing_cables[id].get("reel")):
			_swing_cables[id].reel.queue_free()
		_swing_cables[id].rope.queue_free()
		_swing_cables[id].tip.queue_free()
		_swing_cables.erase(id)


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
		elif cable.target_player > 0:
			var victim := game.get_player(cable.target_player)
			if victim:
				cable.target = victim.global_position + Vector3.UP * Player.GRAPPLE_ATTACH_HEIGHT
		var start := _hand_origin(player)
		var end := start.move_toward(cable.target, cable.age * 160.0)
		if cable.latched and not cable.has("reel") and end.is_equal_approx(cable.target):
			Sfx.play(&"hit_metal", end, -4.0)
			cable.reel = Sfx.loop(&"grapple_reel_loop", player)
		_position_cable(cable, start, end)

	var active_swingers: Dictionary[int, bool] = {}
	for node in game.player_holder.get_children():
		var player := node as Player
		if not player or not player.grapple_active:
			continue
		var id := player.player_id
		active_swingers[id] = true
		if not _swing_cables.has(id):
			var swing := _make_cable()
			swing.latched_sfx = false
			Sfx.play(&"arrow", player.global_position + Vector3.UP)
			_swing_cables[id] = swing
		var cable: Dictionary = _swing_cables[id]
		cable.age += delta
		var start := _hand_origin(player)
		var target := player.grapple_point
		var end := start.move_toward(target, cable.age * 160.0)
		if not cable.latched_sfx and end.is_equal_approx(target):
			cable.latched_sfx = true
			Sfx.play(&"hit_metal", target, -4.0)
		if cable.latched_sfx and player.input.sprint:
			if not is_instance_valid(cable.get("reel")):
				cable.reel = Sfx.loop(&"grapple_reel_loop", player)
		elif is_instance_valid(cable.get("reel")):
			cable.reel.queue_free()
			cable.erase("reel")
		_position_cable(cable, start, end)
	for id: int in _swing_cables.keys():
		if not active_swingers.has(id):
			_free_swing_cable(id)
