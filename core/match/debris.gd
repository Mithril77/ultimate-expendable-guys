class_name Debris
extends Node3D
## What is left of broken props. Only for looks: nothing touches it, and each machine
## drops its own. Bits are cut from the prop's model, along its boards and stones.

## Small boards and stones stick to bigger ones until this many bits are left...
const LUMPS := 16
## ...then the longest are cut in two until there are this many.
const BITS := 24
const SHORTEST_CUT := 0.4
## The oldest bits go first beyond this.
const MOST_BODIES := 800
const SCATTER := 1.5

## Prop id -> [[mesh, shape, middle]]
var _bits: Dictionary[StringName, Array] = {}


## Cuts a prop up ahead of time, so the game doesn't stutter when it breaks.
func prepare(def: PropDef) -> void:
	if _bits.has(def.id):
		return
	var made := []
	var root: Node3D = def.scene.instantiate()
	var parts := PropModel.meshes(root)
	for part in parts:
		if part.get_parent().is_in_group(PropDef.WEAK_SPOT):
			continue # A popped balloon leaves nothing.
		for lump in _cut(_lumps(part.mesh, parts[part])):
			made.append(_make_bit(lump, part.get_active_material(0)))
	root.free()
	_bits[def.id] = made


func shatter(def: PropDef, at: Transform3D) -> void:
	prepare(def)
	for body: RigidBody3D in get_children():
		body.sleeping = false # It may have lain on this.
	for bit: Array in _bits[def.id]:
		var body := RigidBody3D.new()
		body.collision_layer = 0
		body.collision_mask = Player.SOLID_MASK
		body.continuous_cd = true
		body.angular_damp = 1.0
		var model := MeshInstance3D.new()
		model.mesh = bit[0]
		body.add_child(model)
		var shape := CollisionShape3D.new()
		shape.shape = bit[1]
		body.add_child(shape)
		body.transform = at.translated_local(bit[2])
		body.linear_velocity = Vector3(randf_range(-1, 1), randf_range(0, 1), randf_range(-1, 1)) * SCATTER
		body.angular_velocity = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * SCATTER
		add_child(body)
	for i in get_child_count() - MOST_BODIES:
		get_child(i).queue_free()


func clear() -> void:
	for body in get_children():
		body.queue_free()


# A lump is [a list of solids, the box round them], a solid a list of polygons, and a polygon a list of
# [position, normal, uv]. Solids are convex, so cut ends are easy to close.

## Splits a model into its separate boards and stones, then joins the smallest to their neighbours.
func _lumps(mesh: Mesh, at: Transform3D) -> Array:
	var data := mesh.surface_get_arrays(0)
	var points: PackedVector3Array = at * (data[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var normals: PackedVector3Array = Transform3D(at.basis, Vector3.ZERO) * (data[Mesh.ARRAY_NORMAL] as PackedVector3Array)
	var uvs: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
	var order: PackedInt32Array = data[Mesh.ARRAY_INDEX] if data[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(points.size()))
	# Each triangle points at another one of the same solid, or at itself. Following that ends at the one that stands for them all.
	var joined := PackedInt32Array(range(order.size() / 3))
	var seen: Dictionary[Vector3, int] = {} # Corner -> a triangle there.
	for i in order.size():
		var corner := points[order[i]].snappedf(0.001)
		var here := i / 3
		var other: int = seen.get_or_add(corner, here)
		while joined[here] != here:
			joined[here] = joined[joined[here]]
			here = joined[here]
		while joined[other] != other:
			joined[other] = joined[joined[other]]
			other = joined[other]
		joined[other] = here
	var solids: Dictionary[int, Array] = {}
	for i in joined.size():
		var main := i
		while joined[main] != main:
			main = joined[main]
		var polygon := []
		for k in 3:
			var n := order[i * 3 + k]
			polygon.append([points[n], normals[n], uvs[n]])
		if solids.has(main):
			solids[main].append(polygon)
		else:
			solids[main] = [polygon]
	var lumps := solids.values().map(func(solid: Array) -> Array: return [[solid], _box([solid])])
	lumps.sort_custom(func(a: Array, b: Array) -> bool: return a[1].grow(0.01).get_volume() > b[1].grow(0.01).get_volume())
	while lumps.size() > LUMPS:
		var small: Array = lumps.pop_back()
		var middle: Vector3 = small[1].get_center()
		var nearest: Array = lumps[0]
		var distance := INF
		for lump: Array in lumps:
			var box: AABB = lump[1]
			var gap := middle.distance_squared_to(middle.clamp(box.position, box.end))
			if gap < distance:
				nearest = lump
				distance = gap
				if gap == 0.0:
					break
		nearest[0].append_array(small[0])
		nearest[1] = nearest[1].merge(small[1])
	return lumps


func _cut(lumps: Array) -> Array:
	while lumps.size() < BITS:
		var longest := 0
		for i in lumps.size():
			if lumps[i][1].get_longest_axis_size() > lumps[longest][1].get_longest_axis_size():
				longest = i
		var box: AABB = lumps[longest][1]
		if box.get_longest_axis_size() < SHORTEST_CUT:
			break
		var axis := box.get_longest_axis_index()
		var where := box.position[axis] + box.size[axis] * randf_range(0.4, 0.6)
		var lump: Array = lumps.pop_at(longest)
		for side: float in [-1.0, 1.0]:
			var half := []
			for solid: Array in lump[0]:
				var kept := _clip(solid, axis, where, side)
				if not kept.is_empty():
					half.append(kept)
			if not half.is_empty():
				lumps.append([half, _box(half)])
	return lumps


## The part of a solid on one side of a level cut across `axis`, with the cut end closed.
func _clip(solid: Array, axis: int, where: float, side: float) -> Array:
	var kept := []
	var rim := []
	for polygon: Array in solid:
		var left := []
		for i in polygon.size():
			var a: Array = polygon[i]
			var b: Array = polygon[(i + 1) % polygon.size()]
			var from: float = (a[0][axis] - where) * side
			var to: float = (b[0][axis] - where) * side
			if from >= 0.0:
				left.append(a)
			if (from >= 0.0) != (to >= 0.0):
				var share := from / (from - to)
				left.append([a[0].lerp(b[0], share), a[1], a[2].lerp(b[2], share)])
				rim.append(left[-1])
		if left.size() >= 3:
			kept.append(left)
	if rim.size() < 3:
		return kept
	var middle := Vector3.ZERO
	for vertex: Array in rim:
		middle += vertex[0] / rim.size()
	var angle := func(vertex: Array) -> float:
		var out: Vector3 = vertex[0] - middle
		return atan2(out[(axis + 2) % 3], out[(axis + 1) % 3]) * side
	rim.sort_custom(func(a: Array, b: Array) -> bool: return angle.call(a) < angle.call(b))
	var normal := Vector3.ZERO
	normal[axis] = -side
	# One spot of the texture is enough for something this small.
	var uv: Vector2 = rim[0][2]
	kept.append(rim.map(func(vertex: Array) -> Array: return [vertex[0], normal, uv]))
	return kept


func _make_bit(lump: Array, material: Material) -> Array:
	var box: AABB = lump[1]
	var middle := box.get_center()
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for solid: Array in lump[0]:
		for polygon: Array in solid:
			for i in range(1, polygon.size() - 1):
				for vertex: Array in [polygon[0], polygon[i], polygon[i + 1]]:
					tool.set_normal(vertex[1])
					tool.set_uv(vertex[2])
					tool.add_vertex(vertex[0] - middle)
	tool.set_material(material)
	var shape := BoxShape3D.new()
	shape.size = box.size.max(Vector3.ONE * 0.05)
	return [tool.commit(), shape, middle]


func _box(solids: Array) -> AABB:
	var box := AABB(solids[0][0][0][0], Vector3.ZERO)
	for solid: Array in solids:
		for polygon: Array in solid:
			for vertex: Array in polygon:
				box = box.expand(vertex[0])
	return box
