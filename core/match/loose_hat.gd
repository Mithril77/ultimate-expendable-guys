class_name LooseHat
extends RigidBody3D
## A hat or lit bomb nobody has, tumbling around. Only the server simulates it; clients glide to
## wherever the server says it is. Its origin is the middle of the hat.

signal landed ## Server only: it bumped into something, hard enough to hear.

const GLIDE_RATE := 20.0
const HEARD_SPEED := 1.5

## Server only: it has come to rest, and everyone has been told where.
var is_settled := false

var _goal := Transform3D.IDENTITY


## `item` is an entry of MatchState.items.
static func create(item: Dictionary, simulated: bool) -> LooseHat:
	var hat := LooseHat.new()
	hat.collision_layer = 0
	hat.collision_mask = Player.SOLID_MASK
	hat.continuous_cd = true
	hat.angular_damp = 1.0
	var model: Node3D = Registry.items[item.id].scene.instantiate()
	if Registry.items[item.id].is_hat:
		model.free()
		model = Registry.cosmetics[item.id].scene.instantiate()
		Registry.cosmetics[item.id].paint(model)
	if model is BombFuse:
		model.light(item.fuse)
	var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D")[0]
	var in_model := model.transform * mesh.transform
	var middle := in_model * mesh.get_aabb().get_center()
	model.position -= middle
	hat.add_child(model)
	hat.transform = Transform3D(Basis(item.turn), item.at)
	hat._goal = hat.transform
	hat.freeze = not simulated
	if simulated:
		var shape := CollisionShape3D.new()
		shape.shape = mesh.mesh.create_convex_shape()
		shape.transform = in_model.translated(-middle)
		hat.add_child(shape)
		hat.contact_monitor = true
		hat.max_contacts_reported = 1
		hat.body_entered.connect(func(_body: Node) -> void:
			if hat.linear_velocity.length() > HEARD_SPEED:
				hat.landed.emit())
		hat.linear_velocity = item.push
		hat.angular_velocity = Vector3.UP.cross(item.push).limit_length(4.0) + hat.basis.x * 3.0
	return hat


func _ready() -> void:
	set_process(freeze) # Only here: entering the tree switches it back on.


func glide_to(at: Vector3, turn: Quaternion) -> void:
	_goal = Transform3D(Basis(turn), at)


func _process(delta: float) -> void:
	transform = transform.interpolate_with(_goal, 1.0 - exp(-GLIDE_RATE * delta))
