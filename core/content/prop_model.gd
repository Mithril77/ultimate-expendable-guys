class_name PropModel
## A prop's looks without its workings, for previews, icons and the dice tray.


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


static func bounds(root: Node3D) -> AABB:
	var parts := meshes(root)
	var box := AABB()
	for mesh in parts:
		var part := parts[mesh] * mesh.get_aabb()
		box = box.merge(part) if box.has_volume() else part
	return box
