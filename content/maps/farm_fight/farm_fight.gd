extends MapRoot
## The farmhouse between two sheds, a team in each. The first half of the spawn points are Red's, the rest Blue's.


func team_spawn_transforms(team: int) -> Array[Transform3D]:
	var all := spawn_transforms()
	return all.slice(team * all.size() / 2, (team + 1) * all.size() / 2)
