extends Node3D
## Shoots an arrow every second while the round is on, and shows a laser along its path just before. The server decides when.

const INTERVAL := 1.0
const LASER_TIME := 0.3 ## How long before each arrow the laser lights up.

var _wait := INTERVAL
var _laser: Laser
var _laser_left := 0.0

@onready var _muzzle: Marker3D = $Muzzle


func _physics_process(delta: float) -> void:
	if _laser_left > 0.0:
		_laser_left -= delta
		_aim_laser()
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game.state.phase != MatchState.Phase.FIGHT:
		_wait = INTERVAL
		return
	if _wait > LASER_TIME and _wait - delta <= LASER_TIME:
		game.set_off(str(name).to_int())
	_wait -= delta
	if _wait <= 0.0:
		_wait += INTERVAL
		game.shoot_arrow(_muzzle.global_transform, get_meta(&"placed_by", 0))


## Everyone sees the laser. The arrow comes by itself, see Match.shoot_arrow().
func set_off() -> void:
	if _laser == null:
		_laser = Laser.new()
		add_child(_laser)
	_laser_left = LASER_TIME
	_aim_laser()


## As far as the arrow would fly.
func _aim_laser() -> void:
	_laser.visible = _laser_left > 0.0
	_laser.aim(_muzzle.global_position, _muzzle.to_global(Vector3.FORWARD * Arrow.SPEED * Arrow.LIFETIME))
