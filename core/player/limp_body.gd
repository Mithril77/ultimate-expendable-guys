class_name LimpBody
extends RigidBody3D
## Server only: what a knocked out or dead player really is, a loose capsule that tumbles like any other
## item. The player goes wherever it goes, see Player._follow_body(). Once their ragdoll has hit something, it pulls this along, so that both end up in the same place.

const RADIUS := 0.28
const LENGTH := 1.7
const BOUNCE := 0.15 ## Share of its speed that it keeps when it hits something.
const TOPPLE := 7.0 ## The fastest it starts turning over, in radians per second.
const MASS := 60.0
const REST_SPEED := 2.0 ## Slower than this on the ground, it stops rolling,
const REST_DAMP := 5.0 ## this quickly.

var _last_rise := 0.0


func _init() -> void:
	collision_layer = 0
	collision_mask = Player.SOLID_MASK
	continuous_cd = true
	can_sleep = false
	mass = MASS
	angular_damp = 2.0
	contact_monitor = true
	max_contacts_reported = 4
	gravity_scale = Player.LIMP_GRAVITY / float(ProjectSettings.get_setting("physics/3d/default_gravity"))
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = 0.8
	physics_material_override.bounce = BOUNCE
	var shape := CollisionShape3D.new()
	shape.shape = CapsuleShape3D.new()
	shape.shape.radius = RADIUS
	shape.shape.height = LENGTH
	add_child(shape)


## Puts it at `feet`, upright or lying across `yaw`.
func place(feet: Vector3, yaw: float, lying: bool) -> void:
	basis = Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI / 2.0 if lying else 0.0)
	position = feet + Vector3.UP * _half_height()


## Sets its speed, turning it over that way.
func push(speed: Vector3) -> void:
	linear_velocity = speed
	angular_velocity = Vector3.UP.cross(speed).limit_length(TOPPLE)
	if angular_velocity.length() < 1.5: # Nobody stays standing.
		angular_velocity = Vector3.RIGHT.rotated(Vector3.UP, randf() * TAU) * 1.5


## The point below its middle, level with its lowest part.
func feet() -> Vector3:
	return position + Vector3.DOWN * _half_height()


func _half_height() -> float:
	return RADIUS + absf(basis.y.y) * (LENGTH / 2.0 - RADIUS)


func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	for i in state.get_contact_count():
		var pad := state.get_contact_collider_object(i) as StaticBody3D
		if pad and pad.physics_material_override and pad.physics_material_override.bounce > 0.0 \
				and state.get_contact_local_normal(i).y > 0.6 and _last_rise < -Player.BOUNCE_MIN_FALL:
			state.linear_velocity.y = Player.LIMP_BOUNCE_SPEED
	if state.get_contact_count() > 0 and state.linear_velocity.length() < REST_SPEED:
		state.angular_velocity *= exp(-REST_DAMP * state.step)
		state.linear_velocity *= Vector3(exp(-REST_DAMP * state.step), 1.0, exp(-REST_DAMP * state.step))
	_last_rise = state.linear_velocity.y
