extends StaticBody3D
## Shapes that only the building rules see, so that anything fits in a tile the sloping ice passes through, however
## much of it is under the ice. What needs a flat surface still does, and can't go on one that is under the ice.

const Course := preload("res://content/maps/frostfall_surf/course.gd")
const TILES: Array[int] = [1, 2, 4] ## Metres: what props snap to.
## Of the plate in the bottom of each such tile, which holds what goes in there but nothing in the tiles round it.
const LIFT := 0.11
const THICK := 0.06
const INSET := 0.11
const BURIED := 0.25 ## How far under the ice the bottom of something on a flat surface can be.


func _ready() -> void:
	collision_layer = 0
	collision_mask = 0
	var plates: Array[Dictionary] = [{}, {}, {}]
	var buried := {}
	for track: Dictionary in get_parent().get_node(^"Course").tracks:
		for stretch in Course.stretches(track):
			var rows := Course.corners(track, stretch[0], stretch[1])
			var left := INF
			var right := -INF
			for row in rows:
				left = minf(left, row[0].x)
				right = maxf(right, row[-1].x)
			for x in range(floori(left), ceili(right)):
				for z in range(floori(stretch[1]), ceili(stretch[0])):
					var middle := Course.ice_at(rows, Vector2(x + 0.5, z + 0.5))
					if middle > -INF:
						var top := ceili(middle - BURIED) - 1
						buried[Vector3i(x, top, z)] = true
						buried[Vector3i(x, top - 1, z)] = true
					for spot: Vector2 in [Vector2(0.05, 0.05), Vector2(0.95, 0.05), Vector2(0.5, 0.5), Vector2(0.05, 0.95), Vector2(0.95, 0.95)]:
						var ice := Course.ice_at(rows, Vector2(x, z) + spot)
						if ice > -INF:
							for i in TILES.size():
								plates[i][Vector3i((Vector3(x, ice, z) / TILES[i]).floor())] = true
	for i in TILES.size():
		for box in _merged(plates[i]):
			var size := box.size * TILES[i]
			_add(AABB(box.position * TILES[i] + Vector3(INSET, LIFT, INSET), Vector3(size.x - INSET * 2.0, THICK, size.z - INSET * 2.0)), FlatSurfaces.RULES_ONLY)
	# Through the middles of the cells, which makes them count as filled. Too thin to stand on.
	for box in _merged(buried):
		_add(AABB(box.position + Vector3.UP * 0.45, Vector3(box.size.x, 0.1, box.size.z)), FlatSurfaces.BULK)


## As few boxes as will do, one cell high, because the rules go through them all.
static func _merged(cells: Dictionary) -> Array[AABB]:
	var found: Array[AABB] = []
	for from: Vector3i in cells.keys():
		if not cells.has(from):
			continue
		var wide := 1
		while cells.has(from + Vector3i(wide, 0, 0)):
			wide += 1
		var long := 1
		while range(wide).all(func(i: int) -> bool: return cells.has(from + Vector3i(i, 0, long))):
			long += 1
		for i in wide:
			for j in long:
				cells.erase(from + Vector3i(i, 0, j))
		found.append(AABB(from, Vector3(wide, 1, long)))
	return found


func _add(box: AABB, group: StringName) -> void:
	var shape := BoxShape3D.new()
	shape.size = box.size
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position = box.get_center()
	collision.disabled = true
	collision.add_to_group(group)
	add_child(collision)
