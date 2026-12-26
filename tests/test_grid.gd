extends TestSuite


func test_world_and_cell_agree() -> void:
	for cell: Vector3i in [Vector3i.ZERO, Vector3i(-3, 2, 5)]:
		check_equal(Grid.world_to_cell(Grid.cell_to_world(cell) + Vector3.UP * 0.1), cell)


## The cells we reserve must be the ones the rotated scene really covers.
func test_rotated_footprint_matches_scene_rotation() -> void:
	var size := Vector3i(2, 1, 3)
	for rot in 4:
		var cells := Grid.occupied_cells(size, Vector3i.ZERO, rot)
		check_equal(cells.size(), 6)
		for x in size.x:
			for z in size.z:
				var turned := Grid.rotation_basis(rot) * Vector3(x, 0, z)
				check(Vector3i(turned.round()) in cells, "rot %d misses %s" % [rot, turned])


func test_wall_edge_matches_scene_rotation_and_is_shared() -> void:
	for rot in 4:
		var side := Vector3i((Grid.rotation_basis(rot) * Vector3.FORWARD).round())
		check_equal(Grid.wall_edge(Vector3i.ZERO, rot), Grid.wall_edge(side * 2, rot + 2))
