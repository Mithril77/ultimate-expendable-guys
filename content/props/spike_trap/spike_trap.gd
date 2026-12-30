extends Trap
## Iron points shoot up and kill whoever is over them.

const DAMAGE := 1000
const HIDDEN := 0.14 ## Scale that leaves only the tips showing. Any lower than the base would poke through a floor.

const HIDDEN_ON_WALL := 0.24 ## The base is thicker there.

@onready var _points: MeshInstance3D = $Points
@onready var _hidden := HIDDEN if is_on_floor() else HIDDEN_ON_WALL


func _ready() -> void:
	super()
	_points.scale.y = _hidden


func hurt(body: Node3D, game: Match) -> void:
	var is_hit := false
	if body is Pig:
		is_hit = game.hurt_pig(body.pig, body, body.position, DAMAGE)
	else:
		if game.state.is_riding(body.player_id):
			var mount: Dictionary = game.state.players[body.player_id].pig
			is_hit = game.hurt_pig(mount, null, body.global_position + Vector3.UP * 0.55, DAMAGE)
		is_hit = game.damage(body.player_id, DAMAGE, Vector3.ZERO, get_meta(&"placed_by", 0)) or is_hit
	if is_hit:
		game.hear(&"spike", body.global_position)
		game.splash(body.global_position + Vector3.UP * (0.0 if body is Pig else 0.7))


func set_off() -> void:
	Sfx.play(&"spikes_up", global_position)
	var tween := create_tween()
	tween.tween_property(_points, ^"scale:y", 1.0, 0.07)
	tween.tween_interval(ACTIVE_TIME - 0.07)
	tween.tween_property(_points, ^"scale:y", _hidden, 0.5)
