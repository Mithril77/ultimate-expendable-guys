extends Trap
## Shoots up jets of fire.

const DAMAGE := 50

@onready var _jets: CPUParticles3D = $Jets
@onready var _lamp: OmniLight3D = $Lamp


func hurt(body: Node3D, game: Match) -> void:
	if body is Pig:
		game.hurt_pig(body.pig, body, body.position, DAMAGE, false, MatchState.Death.BURNED)
	else:
		game.hurt_held_bomb(body.player_id, Match.ARROW_PROP_DAMAGE, get_meta(&"placed_by", 0))
		game.damage(body.player_id, DAMAGE, Vector3.ZERO, get_meta(&"placed_by", 0), MatchState.Death.BURNED, get_meta(&"prop_id", &""))
	game.give_status(body, &"burning", get_meta(&"placed_by", 0))


func set_off() -> void:
	Sfx.play(&"fire_jets", global_position)
	_jets.emitting = true
	var tween := create_tween()
	tween.tween_property(_lamp, ^"light_energy", 5.0, 0.1)
	tween.tween_interval(ACTIVE_TIME - 0.3)
	tween.tween_callback(_jets.set_emitting.bind(false))
	tween.tween_property(_lamp, ^"light_energy", 0.0, 0.3)
