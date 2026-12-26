extends Trap
## Iron points shoot up and kill whoever is over them.

const DAMAGE := 1000
const HIDDEN := 0.14 ## Scale that leaves only the tips showing. Any lower than the base would poke through a floor.

@onready var _points: MeshInstance3D = $Points


func hurt(body: Node3D, game: Match) -> void:
	var is_hit := false
	if body is Pig:
		is_hit = game.hurt_pig(body.pig, body, body.position, DAMAGE)
	else:
		is_hit = game.damage(body.player_id, DAMAGE, Vector3.ZERO, get_meta(&"placed_by", 0))
	if is_hit:
		game.hear(&"spike", body.global_position)


func set_off() -> void:
	Sfx.play(&"spikes_up", global_position)
	var tween := create_tween()
	tween.tween_property(_points, ^"scale:y", 1.0, 0.07)
	tween.tween_interval(ACTIVE_TIME - 0.07)
	tween.tween_property(_points, ^"scale:y", HIDDEN, 0.5)
