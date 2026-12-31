class_name Dismember
## Cuts limbs off a ragdoll: splits its meshes at the joints, closes the wounds and lets blood fly.
## Purely cosmetic. The joints themselves come apart in Ragdoll.dismember().

## Each limb comes off at one of these bones, on a side.
const LIMBS: Array[Array] = [["upper_arm", "forearm"], ["thigh", "shin"]]
const MOST_LIMBS := 3
const FLESH := Color(0.5, 0.07, 0.07)
const BLOOD := Color(0.62, 0.05, 0.05)
const SPLASH := 40
const DROP_SIZE := 0.035


## Bones to cut at, a different limb each.
static func pick(rng: RandomNumberGenerator) -> Array[String]:
	var limbs: Array[String] = []
	for joints in LIMBS:
		for side: String in ["_l", "_r"]:
			limbs.insert(rng.randi_range(0, limbs.size()), joints[rng.randi_range(0, 1)] + side)
	return limbs.slice(0, rng.randi_range(1, MOST_LIMBS))


## Splits everything on the skeleton at these bones, so that nothing stretches between the pieces.
static func cut(skeleton: Skeleton3D, bones: Array[int]) -> void:
	# Bone -> the piece it is in: 0 for what stays, or 1 and up in the order of `bones`. Parents aren't always listed first.
	var piece_of: Array[int] = []
	for bone in skeleton.get_bone_count():
		var up := bone
		while up >= 0 and up not in bones:
			up = skeleton.get_bone_parent(up)
		piece_of.append(bones.find(up) + 1)

	var hollow: bool = skeleton.get_meta(&"hollow", false)
	var flesh := SurfaceTool.new()
	flesh.begin(Mesh.PRIMITIVE_TRIANGLES)
	var body_edges := {} # The parts of the body share their wounds; clothes have their own.
	for mesh: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", false, false):
		if not mesh.visible or mesh.mesh.get_blend_shape_count() > 0:
			continue
		var is_body := mesh.name in [&"Body", &"Torso", &"Legs"]
		var edges := body_edges if is_body else {}
		_split(mesh, skeleton, bones, piece_of, edges)
		if not is_body and not hollow:
			_close(flesh, edges, skeleton, bones)
	if hollow: # A skeleton has no flesh to close.
		return
	_close(flesh, body_edges, skeleton, bones)

	var wounds := MeshInstance3D.new()
	wounds.mesh = flesh.commit()
	var material := StandardMaterial3D.new()
	material.albedo_color = FLESH
	material.roughness = 1.0
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	wounds.material_override = material
	skeleton.add_child(wounds)
	wounds.skin = skeleton.create_skin_from_rest_transforms()
	wounds.skeleton = ^".."


## Gives every piece its own copy of the vertices, held only by its own bones. Notes in `edges` which
## pieces meet along each edge: [ends] -> [pieces as bits, one end, the other end].
static func _split(mesh: MeshInstance3D, skeleton: Skeleton3D, bones: Array[int], piece_of: Array[int], edges: Dictionary) -> void:
	var bind_bones: Array[int] = []
	for bind in mesh.skin.get_bind_count():
		var bone := mesh.skin.get_bind_bone(bind)
		bind_bones.append(bone if bone >= 0 else skeleton.find_bone(mesh.skin.get_bind_name(bind)))
	var result := ArrayMesh.new()
	for surface in mesh.mesh.get_surface_count():
		var arrays := mesh.mesh.surface_get_arrays(surface)
		if arrays.is_empty(): # Without a screen there may be nothing to cut.
			return
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var held_by: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var count := points.size()
		var per_point := held_by.size() / count

		var point_piece := PackedInt32Array()
		point_piece.resize(count)
		for i in held_by.size():
			if weights[i] > 0.5:
				point_piece[i / per_point] = piece_of[bind_bones[held_by[i]]]
		for corner in range(0, indices.size(), 3):
			# The ring of points around a joint belongs to what stays, so one point further down is enough.
			var piece := maxi(point_piece[indices[corner]], maxi(point_piece[indices[corner + 1]], point_piece[indices[corner + 2]]))
			for i in 3:
				var a := points[indices[corner + i]].snappedf(0.001)
				var b := points[indices[corner + (i + 1) % 3]].snappedf(0.001)
				var key := [a, b] if a < b else [b, a]
				if not edges.has(key):
					edges[key] = [0, a, b]
				edges[key][0] |= 1 << piece
			for i in 3:
				indices[corner + i] += piece * count
		arrays[Mesh.ARRAY_INDEX] = indices

		for type in Mesh.ARRAY_INDEX:
			if arrays[type] == null:
				continue
			var once: Variant = arrays[type].duplicate()
			for i in bones.size():
				arrays[type].append_array(once)
		var all_held: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		for i in all_held.size():
			var piece := i / (count * per_point) # Not held_by.size(): that is the same array, and has grown.
			var other := piece_of[bind_bones[all_held[i]]]
			if other != piece:
				var keeper := bones[piece - 1] if piece > 0 else skeleton.get_bone_parent(bones[other - 1])
				all_held[i] = bind_bones.find(keeper)
		arrays[Mesh.ARRAY_BONES] = all_held
		result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, mesh.mesh.surface_get_format(surface) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
		result.surface_set_material(surface, mesh.mesh.surface_get_material(surface))
	mesh.mesh = result


## Covers both sides of every cut.
static func _close(flesh: SurfaceTool, edges: Dictionary, skeleton: Skeleton3D, bones: Array[int]) -> void:
	for i in bones.size():
		var bit := 1 << (i + 1)
		var ring := edges.values().filter(func(edge: Array) -> bool: return edge[0] & bit and edge[0] != bit)
		if ring.is_empty():
			continue
		var middle := Vector3.ZERO
		for edge: Array in ring:
			middle += (edge[1] + edge[2]) / (2.0 * ring.size())
		var along := skeleton.get_bone_global_rest(bones[i]).basis.y.normalized()
		for side: Array in [[bones[i], -along], [skeleton.get_bone_parent(bones[i]), along]]:
			for edge: Array in ring:
				for point: Vector3 in [edge[1], edge[2], middle]:
					flesh.set_normal(side[1])
					flesh.set_bones(PackedInt32Array([side[0], 0, 0, 0]))
					flesh.set_weights(PackedFloat32Array([1, 0, 0, 0]))
					flesh.add_vertex(point)


## Blood out of both sides of the cut at this bone.
static func bleed(skeleton: Skeleton3D, bone: int) -> void:
	var rest := skeleton.get_bone_global_rest(bone)
	var parent := skeleton.get_bone_parent(bone)
	_spray(skeleton, parent, skeleton.get_bone_global_rest(parent).affine_inverse() * rest, 26)
	_spray(skeleton, bone, Transform3D(Basis(Vector3.RIGHT, PI), Vector3.ZERO), 12)


## Sprays along the +Y of `where`, which is relative to the bone.
static func _spray(skeleton: Skeleton3D, bone: int, where: Transform3D, amount: int) -> void:
	var holder := BoneAttachment3D.new()
	skeleton.add_child(holder)
	holder.bone_idx = bone
	var drops := blood(amount)
	drops.transform = where
	holder.add_child(drops)
	drops.emitting = true


## Blood flying up from a spot in the world.
static func splash(parent: Node, at: Vector3, amount := SPLASH) -> void:
	var drops := blood(amount)
	parent.add_child(drops)
	drops.global_position = at
	drops.finished.connect(drops.queue_free)
	drops.emitting = true


## A burst of blood along +Y, for whoever adds it to set off.
static func blood(amount: int) -> CPUParticles3D:
	var drops := CPUParticles3D.new()
	drops.emitting = false
	drops.one_shot = true
	drops.amount = amount
	drops.lifetime = 0.9
	drops.explosiveness = 0.6
	drops.local_coords = false
	drops.direction = Vector3.UP
	drops.spread = 35.0
	drops.initial_velocity_min = 1.5
	drops.initial_velocity_max = 4.5
	drops.gravity = Vector3.DOWN * 9.8
	drops.scale_amount_min = 0.5
	drops.scale_amount_max = 1.3
	drops.scale_amount_curve = Curve.new()
	drops.scale_amount_curve.add_point(Vector2(0, 1))
	drops.scale_amount_curve.add_point(Vector2(0.6, 1))
	drops.scale_amount_curve.add_point(Vector2(1, 0))
	var drop := BoxMesh.new()
	drop.size = Vector3.ONE * DROP_SIZE
	var material := StandardMaterial3D.new()
	material.albedo_color = BLOOD
	material.roughness = 1.0
	drop.material = material
	drops.mesh = drop
	return drops
