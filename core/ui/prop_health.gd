extends Control
## Health bars on damaged props near the local player.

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
		var corner := (camera.unproject_position(middle) - BAR / 2.0).round()
		draw_rect(Rect2(corner, BAR).grow(2.0), BACK)
		draw_rect(Rect2(corner, Vector2(BAR.x * placed.health / def.health, BAR.y)), FILL)
	for item: Dictionary in game.state.items:
		var def: ItemDef = Registry.items[item.id]
		var health: int = item.get("health", 0)
		if def.health <= 0 or health <= 0 or health >= def.health or item.has("inside"):
			continue
		var node := game.item_holder.get_node_or_null(str(item.uid)) as Node3D
		var middle: Vector3 = (node.position if node is LooseItem else node.position + Vector3.UP * MatchState.BOMB_MIDDLE) if node else (item.at if item.has("turn") else item.at + Vector3.UP * MatchState.BOMB_MIDDLE)
		if body.distance_to(middle) > RANGE + MatchState.BOMB_RADIUS or camera.is_position_behind(middle):
			continue
		var corner := (camera.unproject_position(middle) - BAR / 2.0).round()
		draw_rect(Rect2(corner, BAR).grow(2.0), BACK)
		draw_rect(Rect2(corner, Vector2(BAR.x * health / def.health, BAR.y)), FILL)
