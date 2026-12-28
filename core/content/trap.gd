class_name Trap
extends Node3D
## Goes off when something living is in its `Harm`, an Area3D, and for a second catches whatever is in there. The server decides when, and who gets hurt.

const ACTIVE_TIME := 1.0

var _recharge_time := 1.5
var _at_rest := INF
var _since := INF ## Seconds since it last went off, or `_at_rest` between rounds.
var _hurt: Array[Node3D] = [] ## Each body only once every time.

@onready var _harm: Area3D = $Harm


func _ready() -> void:
	if not is_on_floor():
		$Body/Mesh.scale.y = 2.0 # Or the planks and bricks of a wall stick out through it.


func is_on_floor() -> bool:
	return global_basis.y.y > 0.9


func _physics_process(delta: float) -> void:
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game.state.phase != MatchState.Phase.FIGHT:
		_since = _at_rest
		return
	_since += delta
	if _since >= ACTIVE_TIME + _recharge_time and _is_triggered(game):
		_since = 0.0
		_hurt.clear()
		game.set_off(str(name).to_int())
		_go_off(game)
	if _since >= ACTIVE_TIME:
		return
	for body in _harm.get_overlapping_bodies():
		if body in _hurt or not _is_living(body, game) or not _reaches(body):
			continue
		_hurt.append(body)
		hurt(body, game)


## On the server, once for each living body that is caught.
func hurt(_body: Node3D, _game: Match) -> void:
	pass


## Everyone sees and hears this. See Match.set_off().
func set_off() -> void:
	pass


## Whether this trap has already used up its charge this round.
func is_spent() -> bool:
	return false


func _is_triggered(game: Match) -> bool:
	return _harm.get_overlapping_bodies().any(_is_living.bind(game))


## Whatever else happens on the server when it goes off.
func _go_off(_game: Match) -> void:
	pass


func _reaches(_body: Node3D) -> bool:
	return true


func _is_living(body: Node3D, game: Match) -> bool:
	return body.pig.health > 0 if body is Pig else body is Player and body.player_id in game.state.living_ids()
