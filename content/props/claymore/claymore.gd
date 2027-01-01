extends Trap
## Blows up at the first living thing close in front of it (-Z), all at once and only forwards. Spent until the next round.

const DAMAGE := 200
const PROP_DAMAGE := 2000
const REACH := 6.0
const SENSOR_REACH := REACH / 2.0
const TIP := 0.5 ## The pyramid's point is this far behind the mine.
const FADE := 8.0 ## Damage would fade to nothing this far out, so at REACH a quarter is left.
const HALF_ANGLE := deg_to_rad(35.0)
const PUSH := 22.0
const LIFT := 6.0

var _is_spent := false
var _lasers: Array[Laser] = [] ## Along the bottom corners of where it goes off, until it does.

@onready var _muzzle: Marker3D = $Muzzle


func _ready() -> void:
	_recharge_time = INF


func _process(_delta: float) -> void:
	_aim_lasers()
	if not _is_spent:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game and game.state.phase != MatchState.Phase.FIGHT:
		_is_spent = false
		$Body/Mine.show()


func _is_triggered(game: Match) -> bool:
	return _harm.get_overlapping_bodies().any(func(body: Node3D) -> bool: return _is_living(body, game) and _is_ahead(body, SENSOR_REACH) and _sees(body))


## Only in the instant it goes off, and not behind it, to its sides or through walls.
func _reaches(body: Node3D) -> bool:
	return _since <= 0.0 and _is_ahead(body, REACH) and _sees(body, true)


## Whether it is in the pyramid that opens in front of the mine and ends `reach` ahead, cut off at the mine's floor.
func _is_ahead(body: Node3D, reach: float) -> bool:
	var at := to_local(_middle(body))
	var half := (TIP - at.z) * tan(HALF_ANGLE)
	return at.z >= -reach and absf(at.x) <= half and at.y >= 0.0 and at.y <= _muzzle.position.y + half


## Where it goes off, from the muzzle on. To show while placing it.
func zone_mesh() -> Mesh:
	var corners := _corners($Muzzle.position.z) + _corners(-SENSOR_REACH)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for corner: int in [0, 1, 3, 0, 3, 2, 4, 5, 7, 4, 7, 6, 0, 1, 5, 0, 5, 4, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 3, 7, 1, 7, 5]:
		tool.add_vertex(corners[corner])
	return tool.commit()


## Of the pyramid, at `z`.
func _corners(z: float) -> Array[Vector3]:
	var half := (TIP - z) * tan(HALF_ANGLE)
	var low := 0.03 # Just clear of the floor, or it would flicker.
	var high: float = $Muzzle.position.y + half
	return [Vector3(-half, low, z), Vector3(half, low, z), Vector3(-half, high, z), Vector3(half, high, z)]


## Not in previews, which don't run this.
func _aim_lasers() -> void:
	var from := _corners(0.0)
	var to := _corners(-SENSOR_REACH)
	for i in 2: # Only the bottom ones.
		if _lasers.size() <= i:
			_lasers.append(Laser.new())
			add_child(_lasers[i])
		_lasers[i].visible = not _is_spent
		if not _is_spent:
			_lasers[i].aim(to_global(from[i]), to_global(to[i]))


func hurt(body: Node3D, game: Match) -> void:
	var share := _share(_middle(body))
	var push := (_muzzle.global_position.direction_to(_middle(body)) * PUSH + Vector3.UP * LIFT) * share
	if body is Pig:
		if game.hurt_pig(body.pig, body, body.position, ceili(DAMAGE * share), true, MatchState.Death.DISMEMBERED, true):
			body.knock(push)
		return
	var held: Dictionary = game.state.players[body.player_id].pig
	var carried := game.carried_on(body.player_id)
	game.hurt_held_bomb(body.player_id, ceili(PROP_DAMAGE * share), get_meta(&"placed_by", 0))
	if game.damage(body.player_id, ceili(DAMAGE * share), push, get_meta(&"placed_by", 0), MatchState.Death.DISMEMBERED, get_meta(&"prop_id", &"")):
		var stunned: bool = _is_living(body, game) and not body.is_knocked_out()
		body.knock_back(push, game.state.rules.knockout_seconds if stunned else 0.0)
	if not held.is_empty(): # Whatever they carry gets it too.
		game.hurt_pig(held, null, _middle(body), ceili(DAMAGE * share), true, MatchState.Death.DISMEMBERED)
	if carried:
		hurt(carried, game)


## Whatever pieces stand in the way, each once. Never aims down, or it would always break its own floor.
func _go_off(game: Match) -> void:
	var hit := {}
	for x in range(-3, 4):
		for y in range(0, 4):
			var way := Vector3(tan(HALF_ANGLE * x / 3.0), tan(HALF_ANGLE * y / 3.0), -1.0) * REACH
			var found := _ray(_muzzle.global_position + global_basis * way)
			if not found.is_empty() and _share(found.position) > hit.get(found.collider, 0.0):
				hit[found.collider] = _share(found.position)
	for part: Node in hit:
		if part.get_parent() != self:
			game.hit_prop_with_arrow(part, ceili(PROP_DAMAGE * hit[part]), get_meta(&"placed_by", 0))


func is_spent() -> bool:
	return _is_spent


func set_off() -> void:
	Sfx.play(&"explosion", global_position)
	_is_spent = true
	$Body/Mine.hide()
	$Blast.restart()
	$Smoke.restart()
	$Lamp.light_energy = 12.0
	create_tween().tween_property($Lamp, ^"light_energy", 0.0, 0.35)


func _share(at: Vector3) -> float:
	return maxf(1.0 - _muzzle.global_position.distance_to(at) / FADE, 0.0)


func _middle(body: Node3D) -> Vector3:
	return body.global_position + (Vector3.ZERO if body is Pig else Vector3.UP * 0.9)


func _sees(body: Node3D, through_bars := false) -> bool:
	var bars: Array[RID] = []
	if through_bars and body is Pig:
		bars = (get_tree().get_first_node_in_group(&"match") as Match).cage_of(body.pig)
	return _ray(_middle(body), bars).is_empty()


func _ray(to: Vector3, ignored: Array[RID] = []) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(_muzzle.global_position, to, Player.SOLID_MASK, ignored))
