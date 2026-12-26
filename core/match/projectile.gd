extends Node3D
## A shot. Flies on every machine for looks; only the server's copy does damage.

const HIT_MASK := 0b111
## How hard a killing shot throws the body, in metres a second.
const BODY_PUSH := 5.0

var _match: Match
var _def: WeaponDef
var _velocity: Vector3
var _shooter_id: int
var _age := 0.0


func launch(game: Match, def: WeaponDef, origin: Vector3, direction: Vector3, shooter_id: int) -> void:
	_match = game
	_def = def
	_shooter_id = shooter_id
	_velocity = direction * def.projectile_speed
	global_position = origin
	add_child(def.projectile_scene.instantiate())


func _physics_process(delta: float) -> void:
	_age += delta
	if _age > _def.projectile_lifetime:
		queue_free()
		return
	var next := global_position + _velocity * delta
	var query := PhysicsRayQueryParameters3D.create(global_position, next, HIT_MASK)
	var shooter := _match.get_player(_shooter_id)
	if shooter:
		query.exclude = [shooter.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		global_position = next
		return
	if hit.collider is Player:
		_match.damage(hit.collider.player_id, _def.damage, _velocity.normalized() * BODY_PUSH)
	queue_free()
