extends Control
## Health bars on damaged props, players and creatures near the local player.

const RANGE := 3.0
const BAR := Vector2(96, 10)
const BACK := Color(0.07, 0.06, 0.06, 0.85)
const FILL := Color.WHITE

var game: Match


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var player := game.get_player(multiplayer.get_unique_id())
	var camera := get_viewport().get_camera_3d()
	if player == null or not player.alive or camera == null:
		return
	var body := player.global_position + Vector3.UP
	for placed: Dictionary in game.state.props:
		var def: PropDef = Registry.props[placed.id]
		if placed.health <= 0 or placed.health >= def.health:
			continue
		var parts := def.bounds_at(placed.cell, placed.rot)
		var box := parts[0]
		for part in parts:
			box = box.merge(part)
		var middle := box.get_center()
		if body.distance_to(body.clamp(box.position, box.end)) > RANGE or camera.is_position_behind(middle):
			continue
		_draw_bar(camera.unproject_position(middle), float(placed.health) / def.health)
	for item: Dictionary in game.state.items:
		var def: ItemDef = Registry.items[item.id]
		var health: int = item.get("health", 0)
		if def.health <= 0 or health <= 0 or health >= def.health or item.has("inside"):
			continue
		var node := game.item_holder.get_node_or_null(str(item.uid)) as Node3D
		var middle: Vector3 = node.position if node else item.at
		if not item.has("turn"): # It still lies on its prop.
			middle.y += def.middle()
		if body.distance_to(middle) > RANGE + def.radius() or camera.is_position_behind(middle):
			continue
		_draw_bar(camera.unproject_position(middle), float(health) / def.health)
	for id: int in game.state.players:
		var other: Dictionary = game.state.players[id]
		if not other.alive or other.bomb.is_empty():
			continue
		var held := game.state.held_item(id)
		var health: int = other.bomb.get("health", 0)
		if held == null or held.health <= 0 or health <= 0 or health >= held.health:
			continue
		var holder := game.get_player(id)
		if holder == null:
			continue
		var middle := holder.global_position + Vector3.UP * 1.15 + holder.global_basis * Vector3.FORWARD * 0.46
		if id != multiplayer.get_unique_id() and body.distance_to(middle) > RANGE + MatchState.BOMB_RADIUS or camera.is_position_behind(middle):
			continue
		_draw_bar(camera.unproject_position(middle), float(health) / held.health)

	for id: int in game.state.players:
		var other: Dictionary = game.state.players[id]
		var node := game.get_player(id)
		# A name that doesn't show means the player doesn't either.
		if id == multiplayer.get_unique_id() or node == null or not other.alive or not node.name_label.visible:
			continue
		var max_health := game.state.max_health(id)
		if other.health < max_health:
			_draw_over(camera, body, node.name_label.global_position, float(other.health) / max_health)
		var held := game.state.held_item(id)
		if not other.pig.is_empty() and held and other.pig.health > 0 and other.pig.health < held.animal_health:
			_draw_over(camera, body, node.global_position + Vector3.UP * 1.5, float(other.pig.health) / held.animal_health)
	for item: Dictionary in game.state.items:
		if not item.has("pig"):
			continue
		var def: ItemDef = Registry.items[item.id]
		var node := game.item_holder.get_node_or_null(str(item.uid)) as Pig
		if node and item.pig.health > 0 and item.pig.health < def.animal_health:
			var top := 1.5 if def.is_upright() or def.is_mount else def.enemy.radius + def.enemy.body_up + 0.3 if def.enemy else 0.8
			_draw_over(camera, body, node.global_position + Vector3.UP * top, float(item.pig.health) / def.animal_health)


func _draw_over(camera: Camera3D, body: Vector3, at: Vector3, share: float) -> void:
	if body.distance_to(at) <= RANGE + 1.0 and not camera.is_position_behind(at):
		_draw_bar(camera.unproject_position(at), share)

func _draw_bar(at: Vector2, share: float) -> void:
	var corner := (at - BAR / 2.0).round()
	draw_rect(Rect2(corner, BAR).grow(2.0), BACK)
	draw_rect(Rect2(corner, Vector2(BAR.x * share, BAR.y)), FILL)
