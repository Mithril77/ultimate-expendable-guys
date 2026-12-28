class_name PropModel
## A prop's looks without its workings, for previews, icons and the dice tray.

const MINIATURE := 0.36 ## Metres along its longest side.
const HINT := &"hint" ## What add_hints() adds, which keeps its own colour.

## Includes the item lying on it, if any. Nothing in it collides or runs.
static func create(def: PropDef) -> Node3D:
	var root: Node3D = def.scene.instantiate()
	if def.in_barrel:
		var pig: PigModel = Registry.items[def.item].scene.instantiate()
		pig.tuck_in(true)
		pig.transform = def.barrel() * Transform3D(Basis.IDENTITY, Vector3.DOWN * MatchState.PIG_MIDDLE)
		pig.add_to_group(&"barrel")
		root.add_child(pig)
	elif def.item != &"":
		root.add_child(Registry.items[def.item].lay_out(def.item_at, -PI / 4.0))
	root.process_mode = Node.PROCESS_MODE_DISABLED
	for sparks: CPUParticles3D in root.find_children("*", "CPUParticles3D", true, false):
		sparks.local_coords = true # Or they would stay behind when a preview moves.
	for body: CollisionObject3D in root.find_children("*", "CollisionObject3D", true, false):
		body.collision_layer = 0
		body.collision_mask = 0
	return root


## For placing it: a see-through red zone where it goes off and hurts people, or else a red arrow where it shoots.
static func add_hints(root: Node3D) -> void:
	var muzzle := root.get_node_or_null(^"Muzzle")
	if root.has_method(&"zone_mesh"): # Its area is only a rough box around the real zone.
		_add_hint(root, root.zone_mesh(), Vector3.ZERO)
		return
	var has_zone := false
	for area in root.get_children():
		if not area is Area3D:
			continue
		has_zone = true
		for shape: CollisionShape3D in area.find_children("*", "CollisionShape3D", true, false):
			_add_hint(shape, _zone_mesh(shape.shape), Vector3.ZERO)
	if muzzle and not has_zone:
		_add_hint(muzzle, _cone(0.05, 0.05, 0.8), Vector3.FORWARD * 0.5)
		_add_hint(muzzle, _cone(0.17, 0.0, 0.35), Vector3.FORWARD * 1.075)


static func _add_hint(parent: Node, mesh: Mesh, at: Vector3) -> void:
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(1, 0.08, 0.05, 0.22)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED # So that it also shows from inside.
	var hint := MeshInstance3D.new()
	hint.mesh = mesh
	hint.material_override = material
	hint.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hint.position = at
	if mesh is CylinderMesh:
		hint.rotation.x = -PI / 2.0 # Its top toward -Z.
	hint.add_to_group(HINT)
	parent.add_child(hint)


## Zones are boxes, or cones that open toward -Z with the points of the narrow end first, like the Pyro Turret's.
static func _zone_mesh(shape: Shape3D) -> Mesh:
	if shape is ConvexPolygonShape3D:
		var near: Vector3 = shape.points[0]
		var far: Vector3 = shape.points[-1]
		return _cone(Vector2(near.x, near.y).length(), Vector2(far.x, far.y).length(), near.z - far.z)
	var box := BoxMesh.new()
	box.size = (shape as BoxShape3D).size
	return box


static func _cone(near: float, far: float, length: float) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.bottom_radius = near
	mesh.top_radius = far
	mesh.height = length
	mesh.radial_segments = 16
	return mesh


## Every mesh in a model, with where it sits relative to the root.
static func meshes(root: Node3D) -> Dictionary[MeshInstance3D, Transform3D]:
	var found: Dictionary[MeshInstance3D, Transform3D] = {}
	for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var at := Transform3D.IDENTITY
		var node: Node = mesh
		while node != root:
			if node is Node3D:
				at = node.transform * at
			node = node.get_parent()
		found[mesh] = at
	return found


## A small copy to carry in one hand, as a single mesh that stands on its origin.
static func miniature(def: PropDef) -> PackedScene:
	var root := create(def)
	var box := bounds(root)
	var share := MINIATURE / box.size[box.size.max_axis_index()]
	var small := Transform3D(Basis.from_scale(Vector3.ONE * share), -Vector3(box.get_center().x, box.position.y, box.get_center().z) * share)
	var merged := ArrayMesh.new()
	var parts := meshes(root)
	for part in parts:
		for i in part.mesh.get_surface_count():
			var surface := SurfaceTool.new()
			surface.append_from(part.mesh, i, small * parts[part])
			surface.commit(merged)
			merged.surface_set_material(merged.get_surface_count() - 1, part.get_active_material(i))
	root.free()
	var holder := Node3D.new()
	var mesh := MeshInstance3D.new()
	mesh.mesh = merged
	holder.add_child(mesh)
	mesh.owner = holder
	var scene := PackedScene.new()
	scene.pack(holder)
	holder.free()
	return scene


static func bounds(root: Node3D) -> AABB:
	var parts := meshes(root)
	var box := AABB()
	for mesh in parts:
		var part := parts[mesh] * mesh.get_aabb()
		box = box.merge(part) if box.has_volume() else part
	return box
