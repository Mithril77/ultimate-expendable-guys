class_name FlatSurfaces
## Finds level ground from the solid boxes in map and prop scenes, so anything built from boxes
## counts without being listed. Ramps are tilted and wall tops are too thin, so they don't.

## Groups for the collision shapes of something thicker than the tile rules allow for. What it joins
## goes by its RULES_ONLY shapes, and where things can stand by its BULK ones. Players bump into both.
const RULES_ONLY := &"rules_only"
const BULK := &"bulk"
## How far a surface may sit above the bottom of the cell it carries. Floors are 0.1 m proud.
const TOLERANCE := 0.15
## Solids this close, give or take, are joined.
const TOUCH_GAP := 0.05
const TOUCH_WIDTH := 0.15
## They also have to meet along at least this much. The low corner of a ramp turned sideways is 0.46.
const TOUCH_LENGTH := 0.6
## How far something that flies may graze the map.
const BRUSH := 0.12
## Roughly how far apart `samples` are.
const SAMPLE_GAP := 0.4


## Every upright solid box in a scene, relative to its root.
static func solid_boxes(root: Node3D) -> Array[AABB]:
	var boxes: Array[AABB] = []
	for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
		if not shape.shape is BoxShape3D or not shape.get_parent() is StaticBody3D or shape.is_in_group(RULES_ONLY):
			continue
		var place := _place_in(root, shape)
		if place.basis.y.normalized().y > 0.999:
			var size: Vector3 = shape.shape.size
			boxes.append(place * AABB(-size / 2.0, size))
	return boxes


## The exact form of every solid shape in a scene, relative to its root, as {box, planes facing out, points}.
static func solids(root: Node3D) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
		if not shape.get_parent() is StaticBody3D or shape.is_in_group(BULK):
			continue
		var points := PackedVector3Array()
		if shape.shape is BoxShape3D:
			for i in 8:
				points.append(AABB(-shape.shape.size / 2.0, shape.shape.size).get_endpoint(i))
		elif shape.shape is ConvexPolygonShape3D:
			points = shape.shape.points
		points = _place_in(root, shape) * points
		if not points.is_empty():
			found.append({box = _box_round(points), planes = _hull(points), points = points})
	return found


## Points spread evenly through solids, to measure how much of them is inside something else.
static func samples(some: Array[Dictionary]) -> PackedVector3Array:
	var points := PackedVector3Array()
	for solid in some:
		var box: AABB = solid.box
		var count := Vector3i((box.size / SAMPLE_GAP).ceil()).maxi(2)
		for x in count.x:
			for y in count.y:
				for z in count.z:
					var point := box.position + box.size * (Vector3(x, y, z) + Vector3.ONE / 2.0) / Vector3(count)
					if _is_inside(point, solid):
						points.append(point)
	return points


## The share of these points that lies inside any of the solids, from 0 to 1.
static func share_inside(points: PackedVector3Array, some: Array[Dictionary]) -> float:
	if points.is_empty():
		return 0.0
	var around := _box_round(points)
	var near := some.filter(func(solid: Dictionary) -> bool: return solid.box.intersects(around))
	var inside := 0
	for point in points:
		if near.any(func(solid: Dictionary) -> bool: return _is_inside(point, solid)):
			inside += 1
	return float(inside) / points.size()


static func _is_inside(point: Vector3, solid: Dictionary) -> bool:
	return solid.box.has_point(point) and solid.planes.all(func(plane: Plane) -> bool: return not plane.is_point_over(point))


static func _box_round(points: PackedVector3Array) -> AABB:
	var box := AABB(points[0], Vector3.ZERO)
	for point in points:
		box = box.expand(point)
	return box


## The sides of the convex shape round a few points: every plane through three of them with the rest behind it.
static func _hull(points: PackedVector3Array) -> Array[Plane]:
	var planes: Array[Plane] = []
	for a in points.size():
		for b in range(a + 1, points.size()):
			for c in range(b + 1, points.size()):
				var normal := (points[b] - points[a]).cross(points[c] - points[a]).normalized()
				if normal == Vector3.ZERO:
					continue
				for plane: Plane in [Plane(normal, points[a]), Plane(-normal, points[a])]:
					var is_side := true
					for point in points:
						if plane.distance_to(point) > 0.001:
							is_side = false
							break
					if is_side and not planes.any(plane.is_equal_approx):
						planes.append(plane)
	return planes


## True if any two of these solids touch along an edge or a side, once moved into place. Meeting at a corner is not enough.
static func touch(some: Array[Dictionary], some_at: Transform3D, others: Array[Dictionary], others_at: Transform3D) -> bool:
	for solid in some:
		var near: AABB = (some_at * solid.box).grow(TOUCH_GAP)
		for other in others:
			if not near.intersects((others_at * other.box).grow(TOUCH_GAP)):
				continue
			var sides: Array[Plane] = []
			for plane: Plane in solid.planes:
				sides.append(_pushed_out(some_at * plane))
			for plane: Plane in other.planes:
				sides.append(_pushed_out(others_at * plane))
			var corners := Geometry3D.compute_convex_mesh_points(sides)
			if corners.is_empty():
				continue
			var shared := _box_round(corners).size
			if shared[shared.max_axis_index()] > TOUCH_LENGTH and int(shared.x > TOUCH_WIDTH) + int(shared.y > TOUCH_WIDTH) + int(shared.z > TOUCH_WIDTH) >= 2:
				return true
	return false


## Everything a solid passes through on its way from `at` to `way` further on, as {box, planes}.
static func swept(solid: Dictionary, at: Transform3D, way: Vector3) -> Dictionary:
	var points: PackedVector3Array = at * (solid.points as PackedVector3Array)
	var sides: Array = solid.planes.map(func(plane: Plane) -> Plane: return at * plane)
	var normals: Array[Vector3] = []
	normals.assign(sides.map(func(plane: Plane) -> Vector3: return plane.normal))
	# The sides of the path itself run along the edges.
	for i in sides.size():
		for j in range(i + 1, sides.size()):
			var edge: Vector3 = sides[i].normal.cross(sides[j].normal)
			var shared := Array(points).filter(func(point: Vector3) -> bool: return sides[i].has_point(point, 0.001) and sides[j].has_point(point, 0.001))
			var normal := edge.cross(way).normalized()
			if shared.size() > 1 and normal != Vector3.ZERO:
				normals.append_array([normal, -normal])
	points.append_array(Transform3D(Basis.IDENTITY, way) * points)
	var planes: Array[Plane] = []
	for normal in normals:
		var far := -INF
		for point in points:
			far = maxf(far, normal.dot(point))
		var plane := Plane(normal, far)
		if not planes.any(plane.is_equal_approx) and planes.all(func(other: Plane) -> bool: return not other.normal.is_equal_approx(normal)):
			planes.append(plane)
	return {box = _box_round(points), planes = planes}


## True if something swept, moved by `by`, goes more than a little way into any of the solids.
static func cuts(path: Dictionary, by: Vector3, some: Array[Dictionary]) -> bool:
	var box: AABB = Transform3D(Basis.IDENTITY, by) * (path.box as AABB).grow(-BRUSH)
	var sides: Array[Plane] = []
	for plane: Plane in path.planes:
		sides.append(Plane(plane.normal, plane.d + plane.normal.dot(by) - BRUSH))
	return some.any(func(solid: Dictionary) -> bool:
		return box.intersects(solid.box) and not Geometry3D.compute_convex_mesh_points(sides + (solid.planes as Array[Plane])).is_empty())


static func _pushed_out(plane: Plane) -> Plane:
	return Plane(plane.normal, plane.d + TOUCH_GAP)


static func _place_in(root: Node3D, node: Node) -> Transform3D:
	var place := Transform3D.IDENTITY
	while node != root:
		if node is Node3D:
			place = node.transform * place
		node = node.get_parent()
	return place


## True if one level surface lies under the whole of a small cell, and nothing solid fills the cell.
## With another `out`, it is about a wall or ceiling at that side of the cell, facing that way.
static func carries(boxes: Array[AABB], cell: Vector3i, out := Vector3i.UP) -> bool:
	var axis := out.abs().max_axis_index()
	var a := (axis + 1) % 3
	var b := (axis + 2) % 3
	var corner := Vector3(cell) * Grid.SMALL
	var near := corner + Vector3.ONE * 0.01
	var far := corner + Vector3.ONE * (Grid.SMALL - 0.01)
	var found := false
	for box in boxes:
		if box.has_point(corner + Vector3.ONE * Grid.SMALL / 2.0):
			return false
		var step := box.end[axis] - corner[axis] if out[axis] > 0 else corner[axis] + Grid.SMALL - box.position[axis]
		if step > -0.01 and step < TOLERANCE and box.position[a] < near[a] and box.end[a] > far[a] \
				and box.position[b] < near[b] and box.end[b] > far[b]:
			found = true
	return found
