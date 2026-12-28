extends Trap
## Blows up at the first living thing within its blast, in front of it (-Z), all at once and only forwards. Spent until the next round.

const DAMAGE := 200
const PROP_DAMAGE := 2000
const REACH := 6.0
const FADE := 8.0 ## Damage would fade to nothing this far out, so at REACH a quarter is left.
const HALF_ANGLE := deg_to_rad(35.0)
const PUSH := 22.0
const LIFT := 6.0

var _is_spent := false

@onready var _muzzle: Marker3D = $Muzzle


func _ready() -> void:
	_recharge_time = INF


func _process(_delta: float) -> void:
	if not _is_spent:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game and game.state.phase != MatchState.Phase.FIGHT:
		_is_spent = false
		$Body/Mine.show()


func _is_triggered(game: Match) -> bool:
	return _harm.get_overlapping_bodies().any(func(body: Node3D) -> bool: return _is_living(body, game) and _is_ahead(body) and _sees(body))


## Only in the instant it goes off, and not behind it, to its sides or through walls.
func _reaches(body: Node3D) -> bool:
	return _since <= 0.0 and _is_ahead(body) and _sees(body, true)


func _is_ahead(body: Node3D) -> bool:
	var way := to_local(_middle(body))
	return Vector2(way.x, way.z).length() <= REACH and absf(Vector2(-way.z + 0.5, way.x).angle()) <= HALF_ANGLE


## The fan that _is_ahead() allows, as high as `Harm`, to show while placing it.
func zone_mesh() -> Mesh:
	var outline: Array[Vector3] = [Vector3(-0.7 * tan(HALF_ANGLE), 0, -0.2)]
	for i in range(-8, 9):
		var angle := HALF_ANGLE * i / 8.0
		var length := 0.5 * cos(angle) + sqrt(REACH * REACH - pow(0.5 * sin(angle), 2.0))
		outline.append(Vector3(length * sin(angle), 0, 0.5 - length * cos(angle)))
	outline.append(outline[0] * Vector3(-1, 1, 1))
	var low := Vector3.UP * 0.03
	var high := Vector3.UP * 3.5
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in outline.size():
		var a := outline[i]
		var b := outline[(i + 1) % outline.size()]
		for point: Vector3 in [a + low, b + low, b + high, a + low, b + high, a + high,
				outline[0] + low, a + low, b + low, outline[0] + high, a + high, b + high]:
			tool.add_vertex(point)
	return tool.commit()


func hurt(body: Node3D, game: Match) -> void:
	var share := _share(_middle(body))
	var push := (_muzzle.global_position.direction_to(_middle(body)) * PUSH + Vector3.UP * LIFT) * share
	if body is Pig:
		if game.hurt_pig(body.pig, body, body.position, ceili(DAMAGE * share), true, MatchState.Death.DISMEMBERED, true):
			body.knock(push)
		return
	var held: Dictionary = game.state.players[body.player_id].pig
	var carried := game.carried_on(body.player_id)
	if game.damage(body.player_id, ceili(DAMAGE * share), push, get_meta(&"placed_by", 0), MatchState.Death.DISMEMBERED):
		var stunned: bool = _is_living(body, game) and not body.is_knocked_out()
		body.knock_back(push, game.state.rules.knockout_seconds if stunned else 0.0)
	if not held.is_empty(): # Whatever they carry gets it too.
		game.hurt_pig(held, null, _middle(body), ceili(DAMAGE * share), true, MatchState.Death.DISMEMBERED)
	if carried:
		hurt(carried, game)


## Whatever pieces stand in the way, each once.
func _go_off(game: Match) -> void:
	var hit := {}
	for x in range(-3, 4):
		for y in range(0, 4):
			var way := Vector3(0, 0, -REACH).rotated(Vector3.RIGHT, deg_to_rad(y * 8.0)).rotated(Vector3.UP, HALF_ANGLE * x / 3.0)
			var found := _ray(_muzzle.global_position + global_basis * way)
			if not found.is_empty() and _share(found.position) > hit.get(found.collider, 0.0):
				hit[found.collider] = _share(found.position)
	for part: Node in hit:
		if part.get_parent() != self:
			game.hit_prop_with_arrow(part, ceili(PROP_DAMAGE * hit[part]))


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
