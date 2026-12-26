extends TestSuite
## Checks every prop, weapon and map folder, so new content is tested for free.


func test_there_is_content() -> void:
	check(not Registry.props.is_empty(), "no props")
	check(not Registry.weapons.is_empty(), "no weapons")
	check(Registry.modes.has(&"default"), "no default mode")
	check(not Registry.maps.is_empty(), "no maps")


func test_props_fit_their_footprint() -> void:
	for def: PropDef in Registry.props.values():
		check(def.scene != null and def.display_name != "", "%s: missing scene or name" % def.id)
		var root := def.scene.instantiate()
		var room := AABB(Vector3(-0.5, 0, -0.5) * Grid.CELL, Vector3(def.size) * Grid.CELL).grow(0.05)
		if def.is_wall:
			room = AABB(Vector3(-0.5, 0, -0.5) * Grid.TILE, Vector3.ONE * Grid.TILE).grow(0.11)
		for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			var box := mesh.get_aabb()
			var node: Node = mesh
			while node != root:
				if node is Node3D:
					box = node.transform * box
				node = node.get_parent()
			check(room.encloses(box), "%s: %s sticks out of its footprint" % [def.id, mesh.name])
		root.free()


func test_pickups_hold_real_items() -> void:
	for def: PropDef in Registry.props.values():
		var root := def.scene.instantiate()
		for node in root.find_children("*", "Area3D", true, false):
			if node is PickupArea:
				check(Registry.weapons.has(node.item), "%s: unknown item '%s'" % [def.id, node.item])
		root.free()


func test_maps_have_spawns() -> void:
	for def: MapDef in Registry.maps.values():
		var root := def.scene.instantiate()
		check(root is MapRoot, "%s: root must use map_root.gd" % def.id)
		check(root.has_node("SpawnPoints") and root.get_node("SpawnPoints").get_child_count() >= 8, "%s: needs 8 spawns" % def.id)
		root.free()


func test_weapons_can_fire() -> void:
	for def: WeaponDef in Registry.weapons.values():
		check(def.projectile_scene != null, "%s: no projectile scene" % def.id)
