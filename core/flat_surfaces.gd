class_name FlatSurfaces
## Finds level ground from the solid boxes in map and prop scenes, so anything built from boxes
## counts without being listed. Ramps are tilted and wall tops are too thin, so they don't.

## How far a surface may sit above the bottom of the cell it carries. Floors are 0.1 m proud.
const TOLERANCE := 0.15
## Solids this close, give or take, are joined.
const TOUCH_GAP := 0.05
const TOUCH_WIDTH := 0.15


## Every upright solid box in a scene, relative to its root.
static func solid_boxes(root: Node3D) -> Array[AABB]:
	var boxes: Array[AABB] = []
	for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
		if not shape.shape is BoxShape3D or not shape.get_parent() is StaticBody3D:
			continue
		var place := _place_in(root, shape)
		if place.basis.y.normalized().y > 0.999:
			var size: Vector3 = shape.shape.size
			boxes.append(place * AABB(-size / 2.0, size))
	return boxes


## A box round every solid shape in a scene, whatever its form, relative to its root.
static func bounds(root: Node3D) -> Array[AABB]:
	var boxes: Array[AABB] = []
	for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
		if not shape.get_parent() is StaticBody3D:
			continue
		var box := AABB()
		if shape.shape is BoxShape3D:
			box = AABB(-shape.shape.size / 2.0, shape.shape.size)
		elif shape.shape is ConvexPolygonShape3D:
			box.position = shape.shape.points[0]
			for point: Vector3 in shape.shape.points:
				box = box.expand(point)
		boxes.append(_place_in(root, shape) * box)
	return boxes


## True if any two of these boxes touch along an edge or a side. Meeting at a corner is not enough.
static func touch(some: Array[AABB], others: Array[AABB]) -> bool:
	for box in some:
		var near := box.grow(TOUCH_GAP)
		for other in others:
			if near.intersects(other):
				var shared := near.intersection(other.grow(TOUCH_GAP)).size
				if int(shared.x > TOUCH_WIDTH) + int(shared.y > TOUCH_WIDTH) + int(shared.z > TOUCH_WIDTH) >= 2:
					return true
	return false


static func _place_in(root: Node3D, node: Node) -> Transform3D:
	var place := Transform3D.IDENTITY
	while node != root:
		if node is Node3D:
			place = node.transform * place
		node = node.get_parent()
	return place


## True if one level surface lies under the whole of a small cell, and nothing solid fills the cell.
static func carries(boxes: Array[AABB], cell: Vector3i) -> bool:
	var corner := Vector3(cell) * Grid.SMALL
	var near := corner + Vector3.ONE * 0.01
	var far := corner + Vector3.ONE * (Grid.SMALL - 0.01)
	var found := false
	for box in boxes:
		if box.has_point(corner + Vector3.ONE * Grid.SMALL / 2.0):
			return false
		var step := box.end.y - corner.y
		if step > -0.01 and step < TOLERANCE and box.position.x < near.x and box.end.x > far.x \
				and box.position.z < near.z and box.end.z > far.z:
			found = true
	return found
