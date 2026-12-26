extends Trap
## Snaps shut on the first living thing that steps in it and holds it by the leg. Stays shut until the next round.

const DAMAGE := 50
const HOLD_TIME := 5.0
const SHUT := deg_to_rad(76)

var _caught: Node3D ## Server only.
var _is_shut := false

@onready var _jaws: Array[Node] = [$JawA, $JawB]


func _ready() -> void:
	_recharge_time = INF


func _process(_delta: float) -> void:
	if not _is_shut:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game and game.state.phase != MatchState.Phase.FIGHT:
		_is_shut = false
		_caught = null
		for jaw: Node3D in _jaws:
			jaw.rotation.x = 0.0


## Breaking the trap frees whoever is in it.
func _exit_tree() -> void:
	if not is_instance_valid(_caught) or not _caught.is_inside_tree():
		return
	if _caught is Pig:
		_caught.stuck = 0.0
	else:
		_caught.stick(Vector3.ZERO, 0.0)


func hurt(body: Node3D, game: Match) -> void:
	if _caught:
		return
	_caught = body
	if body is Pig:
		if game.hurt_pig(body.pig, body, body.position, DAMAGE, false, MatchState.Death.DISMEMBERED) and body.pig.health > 0:
			body.stuck = HOLD_TIME
	elif game.damage(body.player_id, DAMAGE, Vector3.ZERO, get_meta(&"placed_by", 0), MatchState.Death.DISMEMBERED) and _is_living(body, game):
		body.stick(Vector3(global_position.x, body.global_position.y, global_position.z), HOLD_TIME)


## Bodies that are thrown over it, or lie on it, don't step in it.
func _is_living(body: Node3D, game: Match) -> bool:
	return super(body, game) and not (body is Player and body.is_limp())


func set_off() -> void:
	Sfx.play(&"bear_trap", global_position)
	_is_shut = true
	for jaw in _jaws:
		create_tween().tween_property(jaw, ^"rotation:x", SHUT, 0.05)
