extends MapRoot
## A map for races: from a row of spawns down -Z to a finish line that goes right across, at the node "Finish".
## Keep the start and the finish outside the buildable area, so that nobody can wall them off.


func is_at_finish(feet: Vector3) -> bool:
	return feet.z <= $Finish.position.z


func protected_cells() -> Array[Vector3i]:
	return []
