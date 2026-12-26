class_name FlatSurfaces
## Finds level ground from the solid boxes in map and prop scenes, so anything built from boxes
## counts without being listed. Ramps are tilted and wall tops are too thin, so they don't.

## How far a surface may sit above the bottom of the cell it carries. Floors are 0.1 m proud.
const TOLERANCE := 0.15


## Every upright solid box in a scene, relative to its root.
static func solid_boxes(root: Node3D) -> Array[AABB]:
	var boxes: Array[AABB] = []
	for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
		if not shape.shape is BoxShape3D or not shape.get_parent() is StaticBody3D:
			continue
		var place := Transform3D.IDENTITY
		var node: Node = shape
		while node != root:
			if node is Node3D:
				place = node.transform * place
			node = node.get_parent()
		if place.basis.y.normalized().y > 0.999:
			var size: Vector3 = shape.shape.size
			boxes.append(place * AABB(-size / 2.0, size))
	return boxes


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
