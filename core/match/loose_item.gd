class_name LooseItem
extends RigidBody3D
## Anything someone has let go of or knocked off its prop, and pigs, tumbling around. Only the server simulates it; clients glide to
## wherever the server says it is. Its origin is its middle.

signal landed ## Server only: it bumped into something, hard enough to hear.
signal bumped ## Server only: it touched something, however gently.

const GLIDE_RATE := 20.0
const HEARD_SPEED := 1.5
const HEAVY_BOUNCE := 0.45 ## Share of their speed that chests, bombs and grenades keep when they hit something.

## Server only: it has come to rest, and everyone has been told where.
var is_settled := false

var _goal := Transform3D.IDENTITY
## Server only: what it is stuck to, the bone if that is a player, and where on there.
var _holder: Node3D
var _bone := -1
var _place := Transform3D.IDENTITY
var is_stuck := false


## `item` is an entry of MatchState.items.
static func create(item: Dictionary, simulated: bool) -> LooseItem:
	if item.has("pig"):
		return Pig.create_pig(item, simulated)
	var loose := LooseItem.new()
	loose.collision_layer = 0
	loose.collision_mask = Player.SOLID_MASK
	loose.continuous_cd = true
	loose.angular_damp = 1.0
	var def: ItemDef = Registry.items[item.id]
	var empty: bool = def.uses_ammo and def.shots > 0 and int(item.get("fired", 0)) >= def.shots
	var model: Node3D = (Registry.cosmetics[item.id].scene if def.is_hat else def.model_scene(empty)).instantiate()
	if def.is_hat:
		Registry.cosmetics[item.id].paint(model)
	if model is BombFuse and item.has("fuse"):
		model.light(item.fuse)
	var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D")[0]
	var in_model := model.transform * mesh.transform
	var middle := in_model * mesh.get_aabb().get_center()
	model.position -= middle
	if def.is_dart: # However many are left, side by side.
		for i in range(1, def.shots - item.get("fired", 0)):
			var another: MeshInstance3D = mesh.duplicate()
			another.position.x += i * 0.04
			model.add_child(another)
	loose.add_child(model)
	loose.transform = Transform3D(Basis(item.turn), item.at)
	loose._goal = loose.transform
	loose.freeze = not simulated
	if simulated:
		var shape := CollisionShape3D.new()
		shape.shape = mesh.mesh.create_convex_shape()
		shape.transform = in_model.translated(-middle)
		loose.add_child(shape)
		if def.in_arms or def.is_grenade:
			loose.physics_material_override = PhysicsMaterial.new()
			loose.physics_material_override.bounce = HEAVY_BOUNCE
		loose.contact_monitor = true
		loose.max_contacts_reported = 1
		loose.body_entered.connect(func(_body: Node) -> void:
			loose.bumped.emit()
			if loose.linear_velocity.length() > HEARD_SPEED:
				loose.landed.emit())
		loose.linear_velocity = item.push
		loose.angular_velocity = Vector3.UP.cross(item.push).limit_length(10.0 if def.is_hat else 18.0 if def.is_thrown_heavily() else 4.0) + (loose.basis.x * 3.0 if def.is_hat else Vector3.ZERO)
	return loose


func _ready() -> void:
	set_process(freeze) # Only here: entering the tree switches it back on.


## Server only. From now on it goes wherever `holder` does, see follow().
func stick_to(holder: Node3D, spot: Transform3D) -> void:
	is_stuck = true
	freeze = true
	transform = spot
	_holder = holder
	_bone = -1
	if holder is Player:
		var bones: Dictionary[int, Transform3D] = holder.bones()
		for bone in bones:
			if _bone < 0 or bones[bone].origin.distance_to(spot.origin) < bones[_bone].origin.distance_to(spot.origin):
				_bone = bone
	_place = _held_at().affine_inverse() * spot


func come_unstuck() -> void:
	is_stuck = false
	is_settled = false
	freeze = false
	sleeping = false


## Server only, every tick. It is settled for as long as what it is stuck to keeps still, and falls if that is gone.
func follow() -> void:
	if not is_stuck:
		return
	if not is_instance_valid(_holder) or not _holder.is_inside_tree() or _holder.is_queued_for_deletion():
		come_unstuck()
		return
	var now := (_held_at() * _place).orthonormalized()
	is_settled = now.is_equal_approx(transform)
	transform = now


func _held_at() -> Transform3D:
	return (_holder as Player).bones().get(_bone, _holder.global_transform) if _holder is Player else _holder.global_transform


func glide_to(at: Vector3, turn: Quaternion) -> void:
	_goal = Transform3D(Basis(turn), at)


func _process(delta: float) -> void:
	transform = transform.interpolate_with(_goal, 1.0 - exp(-GLIDE_RATE * delta))
