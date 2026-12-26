class_name PickupArea
extends Area3D
## Drop into any prop scene with a CollisionShape3D child to hand out an item on
## touch. Put the item's model under this node: it hides once taken.
## Collision mask must include layer 2 (players).

## A weapon's folder name, such as "pistol".
@export var item := &""


func _physics_process(_delta: float) -> void:
	var game: Match = get_tree().get_first_node_in_group(&"match")
	# Match names each placed prop's root node after its uid.
	var uid := str(owner.name).to_int()
	visible = not game.state.is_taken(uid)
	if not visible or not Session.is_online() or not multiplayer.is_server():
		return
	for body in get_overlapping_bodies():
		if body is Player:
			game.take_item(body.player_id, uid, item)
