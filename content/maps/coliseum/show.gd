extends Node3D
## What happens in the Coliseum: the gates of the cells open a while after the start, cages full of creatures hang over the arena and drop one
## by one, and late in the round the dens at both ends let out monsters that find whoever is left. Only the server decides; the others are
## told at which tick it happens.

const Arena := preload("res://content/maps/coliseum/arena.gd")
const GATE := [preload("res://content/maps/coliseum/gate.obj"), preload("res://content/maps/coliseum/gate.png")]
const CAGE := &"hanging_cage"

const OPENS_AFTER := 5.0 ## Seconds after the countdown.
const HUNT_AFTER := 90.0 ## Seconds after that until the dens open.
const LIFT_SPEED := 5.0

## What is in the cages, each time in another order.
const CAPTIVES: Array[Array] = [[&"pig", &"pig"], [&"skeleton"], [&"zombie"], [&"rat", &"rat", &"rat"], [&"pony"], [&"skeleton", &"skeleton"], [&"wolf"], [&"zombie", &"rat"]]
const HANGS_AT := 2.0 ## The height of a cage's origin,
const FALL := 2.28 ## and how far it drops.
const FALL_SPEEDUP := 20.0 ## In m/s².
const FLOOR := 0.39 ## Of a cage, above its origin.
const WARNING := 1.4 ## Seconds that a cage shakes before it drops.
const DROPS_EVERY := Vector2(12, 22)

const HUNTERS := {&"rat": 3.0, &"zombie": 2.0, &"skeleton": 2.0, &"wolf": 1.0} ## How often the dens let out each.
const WAVES_EVERY := Vector2(11, 6) ## Seconds between them, at first and in the end.
const MOST_HUNTERS := 12 ## At once.
const MOST_DEAD := 8 ## The bodies of the others go away.
const STEER_EVERY := 0.2

const NEVER := -1

var opens := NEVER ## The tick at which the cells open.

var _drops: Dictionary[int, int] = {} ## uid of a cage -> the tick at which it starts to shake.
var _gates: Array[Node3D] = [] ## Those of the cells, then those of the dens.
var _is_up: Array[bool] = []
var _round := 0 ## Server only, like everything below: the one that it has hung the cages for.
var _next_drop := 0.0
var _next_wave := 0.0
var _waves := 0
var _next_steer := 0.0
var _captives: Array[int] = [] ## uids of what is in the cages.
var _hunters: Array[int] = [] ## uids of what came out of the dens.


func _ready() -> void:
	for i in Arena.CELLS + Arena.DENS:
		_gates.append(_make_gate(Arena.place_of(i).translated_local(Vector3(0, 0, 0.5))))
		_is_up.append(false)
	if Session.is_online() and not multiplayer.is_server():
		_ask.rpc_id(1)


func _make_gate(place: Transform3D) -> Node3D:
	var gate := Node3D.new()
	gate.transform = place
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	mesh.mesh = GATE[0]
	var material := StandardMaterial3D.new()
	material.albedo_texture = GATE[1]
	material.metallic_specular = 0.25
	material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	mesh.material_override = material
	gate.add_child(mesh)
	var body := StaticBody3D.new()
	body.name = "Body"
	body.collision_mask = 0
	body.set_meta(&"sound_material", &"metal")
	gate.add_child(body)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(Arena.DOOR.x, Arena.DOOR.y, 0.3)
	shape.position.y = Arena.DOOR.y / 2.0
	body.add_child(shape)
	add_child(gate)
	return gate


## For those who join in the middle of a fight.
@rpc("any_peer", "call_remote", "reliable")
func _ask() -> void:
	if multiplayer.is_server() and opens != NEVER:
		_begin.rpc_id(multiplayer.get_remote_sender_id(), opens)


@rpc("authority", "call_local", "reliable")
func _begin(tick: int) -> void:
	opens = tick
	_drops.clear()


@rpc("authority", "call_local", "reliable")
func _drop(cage: int, tick: int) -> void:
	_drops[cage] = tick


## Since a tick, or below 0 before it.
func _since(tick: int) -> float:
	return -1.0 if tick == NEVER else (NetworkTime.tick - tick) * NetworkTime.ticktime


func _physics_process(delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game == null or game.map != get_parent() or not Session.is_online():
		return
	for i in _gates.size():
		_move_gate(i, _since(opens) >= (0.0 if i < Arena.CELLS.size() else HUNT_AFTER), delta)
	if multiplayer.is_server():
		_run(game, delta)
	for cage in _drops:
		_show_drop(game, cage, _since(_drops[cage]))


func _move_gate(i: int, up: bool, delta: float) -> void:
	var mesh: Node3D = _gates[i].get_node(^"Mesh")
	if up != _is_up[i]:
		_is_up[i] = up
		(_gates[i].get_node(^"Body/Shape") as CollisionShape3D).disabled = up
		if up:
			Sfx.play(&"place_metal", _gates[i].global_position + Vector3.UP * 2.0)
			Sfx.play(&"spikes_up", _gates[i].global_position + Vector3.UP * 2.0)
	mesh.position.y = move_toward(mesh.position.y, Arena.DOOR.y if up else 0.0, LIFT_SPEED * delta)


## Shakes a cage, and then moves it down with everything in it.
func _show_drop(game: Match, cage: int, time: float) -> void:
	var node := game.prop_holder.get_node_or_null(str(cage)) as Node3D
	if node == null or time < 0.0:
		return
	var mesh: Node3D = node.get_node(^"Body/Mesh")
	if not mesh.has_meta(&"shook"):
		mesh.set_meta(&"shook", true)
		Sfx.play(&"hit_metal", node.global_position + Vector3.UP * 2.0)
	var fallen := _fallen(time)
	# It swings from the top of its chain.
	var swing := Basis(Vector3.BACK, 0.05 * sin(time * 32.0) * minf(time / WARNING, 1.0)) if fallen == 0.0 else Basis.IDENTITY
	mesh.transform = Transform3D(swing, Vector3.UP * 4.0 - swing * (Vector3.UP * 4.0))
	if fallen == 0.0:
		return
	(node.get_node(^"Body") as StaticBody3D).collision_layer = 0 # It can't get stuck in anyone.
	node.position.y = HANGS_AT - fallen
	for item: Dictionary in game.state.items:
		if item.get("pig", {}).has("caged") and item.get("from", 0) == cage:
			var body := game.item_holder.get_node_or_null(str(item.uid)) as Pig
			if body:
				var at: Vector3 = item.at + Vector3.DOWN * fallen
				body.glide_to(at, item.turn)
				body.position = at


func _fallen(time: float) -> float:
	return minf(0.5 * FALL_SPEEDUP * pow(maxf(time - WARNING, 0.0), 2.0), FALL)


# --- Server only ---

func _run(game: Match, delta: float) -> void:
	if game.state.phase != MatchState.Phase.FIGHT:
		if opens != NEVER:
			_begin.rpc(NEVER)
		_round = 0
		return
	if _round != game.state.round_number:
		_round = game.state.round_number
		_hang_cages(game)
		_hunters.clear()
		_waves = 0
		_next_wave = 0.0
		_next_drop = randf_range(DROPS_EVERY.x, DROPS_EVERY.y)
	_keep_caged(game)
	if opens == NEVER:
		if game.state.hold_left <= 0.0:
			_begin.rpc(NetworkTime.tick + roundi(OPENS_AFTER / NetworkTime.ticktime))
		return
	var time := _since(opens)
	if time < 0.0:
		return
	_next_drop -= delta
	if _next_drop <= 0.0:
		_next_drop = randf_range(DROPS_EVERY.x, DROPS_EVERY.y)
		_drop_one(game)
	for cage: int in _drops.keys():
		if _fallen(_since(_drops[cage])) >= FALL:
			_land(game, cage)
	if time < HUNT_AFTER:
		return
	_next_wave -= delta
	if _next_wave <= 0.0:
		_next_wave = maxf(WAVES_EVERY.x - _waves * 0.5, WAVES_EVERY.y)
		_waves += 1
		_let_out(game)
	_next_steer -= delta
	if _next_steer <= 0.0:
		_next_steer = STEER_EVERY
		for uid in _hunters:
			_steer(game, game.item_holder.get_node_or_null(str(uid)) as Pig)


func _hang_cages(game: Match) -> void:
	_captives.clear()
	var who := CAPTIVES.duplicate()
	who.shuffle()
	var spots := Arena.cages()
	for i in spots.size():
		var at := Vector3(spots[i].x, HANGS_AT, spots[i].y)
		game.state._put_up(CAGE, Grid.world_to_cell(at + Vector3.UP * 0.1), 0, 0, game.map)
		var cage := game.state.last_uid()
		for j: int in who[i].size():
			var id: StringName = who[i][j]
			var aside := Vector3.ZERO if who[i].size() == 1 else Vector3(0.34, 0, 0).rotated(Vector3.UP, j * TAU / who[i].size())
			var yaw := 0.0 if who[i].size() == 2 else randf() * TAU if who[i].size() > 2 else PI / 4.0 + randi_range(0, 3) * PI / 2.0 # A wolf only fits from corner to corner.
			# The little push keeps them upright, see MatchState._loosen().
			game.state.add_enemy(id, at + aside + Vector3.UP * (FLOOR + Registry.items[id].animal_middle()), yaw, 0, Vector3.UP * 0.01)
			_captives.append(game.state.last_uid())
			game.state.items[-1].from = cage
			game.state.items[-1].pig.caged = true # Nobody can take or hurt it, except with explosions.
	game._dirty = true


## Captives hold still, which also saves sending where they are, until their cage breaks.
func _keep_caged(game: Match) -> void:
	for item: Dictionary in game.state.items:
		if item.uid not in _captives:
			continue
		var body := game.item_holder.get_node_or_null(str(item.uid)) as Pig
		if body == null:
			continue
		if item.pig.has("caged"):
			body.freeze = true
			body.is_settled = true
		else:
			_captives.erase(item.uid)
			body.come_loose()
			body.sleeping = false


func _drop_one(game: Match) -> void:
	var left := game.state.props.filter(func(placed: Dictionary) -> bool: return placed.id == CAGE and placed.health > 0 and not _drops.has(placed.uid))
	if not left.is_empty():
		_drop.rpc(left.pick_random().uid, NetworkTime.tick + 1)


func _land(game: Match, cage: int) -> void:
	_show_drop(game, cage, WARNING + 10.0)
	_drops.erase(cage)
	var node := game.prop_holder.get_node_or_null(str(cage))
	if node == null: # Someone broke it on its way.
		return
	for item: Dictionary in game.state.items:
		if item.get("pig", {}).has("caged") and item.get("from", 0) == cage:
			item.at += Vector3.DOWN * FALL
	game.smash_prop(node.get_node(^"Body"))


## One from each den.
func _let_out(game: Match) -> void:
	var alive := 0
	var dead: Array[Dictionary] = []
	for item: Dictionary in game.state.items:
		if item.uid in _hunters:
			if item.pig.health > 0:
				alive += 1
			else:
				dead.append(item)
	for i in dead.size() - MOST_DEAD:
		game.state.items.erase(dead[i])
		_hunters.erase(dead[i].uid)
	for i in Arena.DENS:
		if alive >= MOST_HUNTERS:
			break
		alive += 1
		var id: StringName = HUNTERS.keys()[RandomNumberGenerator.new().rand_weighted(HUNTERS.values())]
		var place := Arena.place_of(i)
		game.state.add_enemy(id, place * Vector3(randf_range(-1.2, 1.2), Registry.items[id].animal_middle() + 0.05, 4.2), place.basis.get_euler().y, 0, Vector3.UP * 0.01)
		_hunters.append(game.state.last_uid())
	game._dirty = true


## Sends a monster that sees nobody towards the nearest player, wherever they hide.
func _steer(game: Match, body: Pig) -> void:
	if body == null or body.rise_left > 0.0 or PigModel.mood_of(body.pig) != PigModel.Mood.AWAKE or body._unseen < STEER_EVERY:
		return
	var goal := Vector3.INF
	for id: int in game.state.living_ids():
		var player := game.get_player(id)
		if player and player.form == Player.Form.ALIVE and not player.is_inside() and body.position.distance_to(player.global_position) < body.position.distance_to(goal):
			goal = player.global_position
	if goal.is_finite():
		body._prey_at = _way(body.position, goal)
		body._unseen = STEER_EVERY


## Where to go first to get somewhere: out of a room, to the door of another, or round a pillar.
func _way(from: Vector3, to: Vector3) -> Vector3:
	var here := _room_at(from)
	var there := _room_at(to)
	if here != there:
		if here >= 0:
			return Arena.place_of(here) * Vector3(0, from.y, -2.0)
		var place := Arena.place_of(there)
		var step := place.affine_inverse() * from
		if absf(step.x) > 0.9:
			to = place * Vector3(0, from.y, -1.5)
	var start := Vector2(from.x, from.z)
	var way := Vector2(to.x, to.z) - start
	var nearest := 6.0
	var goal := to
	for pillar in Arena.pillars():
		var ahead := (pillar - start).dot(way.normalized())
		var aside := (pillar - start).dot(way.normalized().orthogonal())
		if ahead > 0.0 and ahead < minf(nearest, way.length()) and absf(aside) < 1.3:
			nearest = ahead
			var round_it := pillar - way.normalized().orthogonal() * (1.0 if aside >= 0.0 else -1.0) * 1.8
			goal = Vector3(round_it.x, to.y, round_it.y)
	return goal


## The piece of wall whose cell or den this is in, or -1 in the arena.
func _room_at(at: Vector3) -> int:
	for i in Arena.CELLS + Arena.DENS:
		var spot := Arena.place_of(i).affine_inverse() * at
		if spot.z > -0.2 and absf(spot.x) < Arena.ROOM.x / 2.0 + 0.3:
			return i
	return -1
