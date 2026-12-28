extends "res://content/props/fire_trap/fire_trap.gd"
## The Fire Trap's flames, but shot straight ahead (-Z) every few seconds while the round is on.

const REACH := 2.0

@onready var _muzzle: Marker3D = $Muzzle
@onready var _lifetime := _jets.lifetime


func _ready() -> void:
	_recharge_time = 2.0
	_at_rest = ACTIVE_TIME


func _is_triggered(_game: Match) -> bool:
	return true


func _go_off(game: Match) -> void:
	var hit := _ahead()
	if not hit.is_empty():
		game.hit_prop_with_arrow(hit.collider, Match.ARROW_PROP_DAMAGE, get_meta(&"placed_by", 0)) # Wears it down just as much.


## Not through walls.
func _reaches(body: Node3D) -> bool:
	var middle := body.global_position + (Vector3.ZERO if body is Pig else Vector3.UP * 0.6)
	return _ray(middle).is_empty()


func set_off() -> void:
	var hit := _ahead()
	var reach := REACH if hit.is_empty() else _muzzle.global_position.distance_to(hit.position)
	_jets.lifetime = _lifetime * maxf(reach / REACH, 0.1)
	super()


## The first solid thing in the way of the fire.
func _ahead() -> Dictionary:
	return _ray(_muzzle.to_global(Vector3.FORWARD * REACH))


func _ray(to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(_muzzle.global_position, to, Player.SOLID_MASK))
