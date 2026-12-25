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
