extends Node3D
## Shoots an arrow every second while the round is on, and shows a laser along its path just before. The server decides when.

const INTERVAL := 1.0
const LASER_TIME := 0.3 ## How long before each arrow the laser lights up.
const LASER_WIDTH := 0.025

var _wait := INTERVAL
var _laser: MeshInstance3D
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
		var material := StandardMaterial3D.new()
		material.albedo_color = Color(1, 0.08, 0.05, 0.8)
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_laser = MeshInstance3D.new()
		_laser.mesh = BoxMesh.new()
		_laser.mesh.size = Vector3(LASER_WIDTH, LASER_WIDTH, 1.0)
		_laser.material_override = material
		_laser.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_muzzle.add_child(_laser)
	_laser_left = LASER_TIME
	_aim_laser()


## As far as the arrow would fly: up to the first solid thing.
func _aim_laser() -> void:
	_laser.visible = _laser_left > 0.0
	var from := _muzzle.global_position
	var to := _muzzle.to_global(Vector3.FORWARD * Arrow.SPEED * Arrow.LIFETIME)
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Player.SOLID_MASK))
	var length := from.distance_to(to if hit.is_empty() else hit.position)
	_laser.scale.z = maxf(length, 0.01)
	_laser.position.z = -length / 2.0
