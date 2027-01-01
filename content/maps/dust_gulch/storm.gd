extends Node3D
## A round wall of sand that forms about the whole town, then closes in on the open ground beside it. Whoever is outside of the
## circle is in the storm: it hurts them, and the wind pushes them back in. Where it is depends only on the tick at which it started.

const Wind := preload("res://content/maps/dust_gulch/wind.gd")

const FORMS := 15.0 ## Seconds until the first circle is there.
## [seconds it waits, seconds it takes to close in, X and Z of the new middle, its radius, damage per second from then on].
## Every circle lies inside the one before.
const START := Vector3(0, -8, 64) ## X, Z and radius.
const START_DAMAGE := 4
const STAGES: Array[Array] = [
	[15.0, 45.0, Vector2(0, 30), 26.0, 4],
	[25.0, 30.0, Vector2(0, 30), 11.0, 7],
	[20.0, 20.0, Vector2(0, 30), 4.5, 12],
]
const STRAY := 13.0 ## How far from the middle of the open ground the last two circles may be.
const TALL := 48.0
const HAZE := 0.075 ## Fog density inside of it.
const NEVER := -1

var started := NEVER ## The tick.

var _clock := 0.0
var _clear := 0.0 ## Fog density outside of it.
var _deep := 0.0 ## How far into it the camera is, from 0 to 1.
var _air: Environment
var _howl: AudioStreamPlayer

@onready var _wall: MeshInstance3D = $Wall
@onready var _sand: MeshInstance3D = $Sand


func _ready() -> void:
	_wall.hide()
	_sand.hide()
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game == null or game.map != get_parent():
		set_process(false)
		set_physics_process(false)
		return
	for i in Wind.SIDES:
		var wind := Wind.new()
		wind.storm = self
		wind.side = i
		add_child(wind)
	var sky: WorldEnvironment = $"../Sky"
	_air = sky.environment.duplicate()
	sky.environment = _air
	_clear = _air.fog_density
	var flat := Node.new() # So that it is heard everywhere.
	add_child(flat)
	_howl = Sfx.loop(&"wind_loop", flat)
	_howl.volume_linear = 0.0
	if Session.is_online() and not multiplayer.is_server():
		_ask.rpc_id(1)


## For those who join in the middle of a fight.
@rpc("any_peer", "call_remote", "reliable")
func _ask() -> void:
	if multiplayer.is_server() and started != NEVER:
		_begin.rpc_id(multiplayer.get_remote_sender_id(), started)


@rpc("authority", "call_remote", "reliable")
func _begin(tick: int) -> void:
	started = tick


func seconds(tick: float) -> float:
	return -1.0 if started == NEVER else (tick - started) * NetworkTime.ticktime


## The safe circle at a tick: X and Z of its middle, and its radius.
func circle(tick: float) -> Vector3:
	var now := START
	var left := seconds(tick) - FORMS
	for i in STAGES.size():
		left -= STAGES[i][0]
		if left <= 0.0:
			break
		var middle: Vector2 = STAGES[i][2]
		if i > 0: # Nobody knows beforehand where it ends.
			middle += Vector2.from_angle(rand_from_seed(started)[0] % 360 * TAU / 360.0) * STRAY
		now = now.lerp(Vector3(middle.x, middle.y, STAGES[i][3]), minf(left / STAGES[i][1], 1.0))
		left -= STAGES[i][1]
		if left <= 0.0:
			break
	return now


func is_in(at: Vector3, tick: float) -> bool:
	if seconds(tick) < FORMS:
		return false
	var safe := circle(tick)
	return Vector2(at.x - safe.x, at.z - safe.y).length() > safe.z


## Whether someone is climbing onto a ledge here. The wind would carry the ledge off.
func is_ledge(at: Vector3) -> bool:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	return game.player_holder.get_children().any(func(player: Player) -> bool: return player.stance == Player.Stance.MANTLE and player.mantle_to.is_equal_approx(at))


func _damage() -> int:
	var left := seconds(NetworkTime.tick) - FORMS
	var amount := START_DAMAGE
	for stage in STAGES:
		left -= stage[0]
		if left > 0.0:
			amount = stage[4]
		left -= stage[1]
	return amount


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game.state.phase != MatchState.Phase.FIGHT:
		return
	if started == NEVER:
		if game.state.hold_left <= 0.0:
			started = NetworkTime.tick + 1
			_begin.rpc(started)
		return
	_clock += delta
	if _clock < 1.0:
		return
	_clock -= 1.0
	for id: int in game.state.living_ids():
		var player := game.get_player(id)
		if player and player.is_settled() and is_in(player.global_position, NetworkTime.tick):
			game.damage(id, _damage(), Vector3.ZERO, 0, MatchState.Death.NORMAL, &"sandstorm")


func _process(delta: float) -> void:
	var tick := NetworkTime.tick + NetworkTime.tick_factor
	var camera := get_viewport().get_camera_3d()
	var thick := clampf(seconds(tick) / FORMS, 0.0, 1.0)
	_wall.visible = thick > 0.0
	if camera == null or thick <= 0.0:
		return
	var safe := circle(tick)
	_wall.position = Vector3(safe.x, TALL / 2.0 - 1.0, safe.y)
	_wall.scale = Vector3(safe.z, 1.0, safe.z)
	(_wall.material_override as ShaderMaterial).set_shader_parameter(&"thick", thick)
	var out := Vector2(camera.global_position.x - safe.x, camera.global_position.z - safe.y).length() - safe.z
	_deep = move_toward(_deep, thick * clampf(out / 2.0 + 0.5, 0.0, 1.0), delta * 3.0)
	_sand.visible = _deep > 0.3
	_air.fog_density = lerpf(_clear, HAZE, _deep)
	_air.fog_sky_affect = _deep
	_howl.volume_linear = maxf(_deep, 0.5 * clampf(1.0 + out / 15.0, 0.0, 1.0) * thick) * 1.6
