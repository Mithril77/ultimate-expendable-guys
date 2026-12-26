extends Node
## Turns the local player's clicks and keys into requests to swap, pick up, use and wear items.

@export var game: Match


func _unhandled_input(event: InputEvent) -> void:
	var id := multiplayer.get_unique_id()
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or not game.state.can_act(id):
		return
	var visual := game.get_player(id).visual
	if visual.is_attacking() or game.get_player(id).is_knocked_out():
		return
	if game.get_player(id).carrying != 0:
		if event.is_action_pressed(&"fire"):
			if game.state.held_item(id) == null:
				visual.attack(true) # Shoves them off.
			game.request_attack(false)
		return
	var held := game.state.held_item(id)
	if held and held.is_hat and event.is_action_pressed(&"alt_fire"):
		game.request_wear()
	elif event.is_action_pressed(&"fire") or event.is_action_pressed(&"alt_fire"):
		var heavy := event.is_action_pressed(&"alt_fire")
		visual.attack(heavy)
		game.request_attack(heavy)
	elif event.is_action_pressed(&"slot_1"):
		game.request_swap(0)
	elif event.is_action_pressed(&"slot_2"):
		game.request_swap(1)
	elif event.is_action_pressed(&"swap_item"):
		game.request_swap(1 - game.state.players[id].active)
	elif event.is_action_pressed(&"pick_up"):
		game.request_pick_up()
	elif event.is_action_pressed(&"carry"):
		game.request_carry()
