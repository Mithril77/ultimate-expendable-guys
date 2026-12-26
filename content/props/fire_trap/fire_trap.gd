extends Node3D
## Shoots up jets of fire when something living steps on it. The server decides when, and who gets burned.

const DAMAGE := 50
const BURN_TIME := 1.0
const RECHARGE_TIME := 1.5

var _since := INF ## Seconds since it last went off.
var _burned: Array[Node3D] = [] ## Each body only once every time.

@onready var _plate: Area3D = $Plate
@onready var _fire: Area3D = $Fire
@onready var _jets: CPUParticles3D = $Jets
@onready var _lamp: OmniLight3D = $Lamp


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game.state.phase != MatchState.Phase.FIGHT:
		_since = INF
		return
	_since += delta
	if _since >= BURN_TIME + RECHARGE_TIME and _plate.get_overlapping_bodies().any(_is_living.bind(game)):
		_since = 0.0
		_burned.clear()
		game.set_off(str(name).to_int())
	if _since >= BURN_TIME:
		return
	for body in _fire.get_overlapping_bodies():
		if body in _burned or not _is_living(body, game):
			continue
		_burned.append(body)
		if body is Pig:
			game.hurt_pig(body.pig, body, body.position, DAMAGE, false, true)
		else:
			game.damage(body.player_id, DAMAGE, Vector3.ZERO, get_meta(&"placed_by", 0), MatchState.Death.BURNED)


func _is_living(body: Node3D, game: Match) -> bool:
	return body.pig.health > 0 if body is Pig else body is Player and body.player_id in game.state.living_ids()


## Everyone sees and hears this. See Match.set_off().
func set_off() -> void:
	Sfx.play(&"fire_jets", global_position)
	_jets.emitting = true
	var tween := create_tween()
	tween.tween_property(_lamp, ^"light_energy", 5.0, 0.1)
	tween.tween_interval(BURN_TIME - 0.3)
	tween.tween_callback(_jets.set_emitting.bind(false))
	tween.tween_property(_lamp, ^"light_energy", 0.0, 0.3)
