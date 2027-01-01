class_name MapRoot
extends Node3D
## Root script for map scenes. Needs a child "SpawnPoints" holding Marker3Ds, round the start banner.
## A child "Finish" marks where players are trying to get to.

## Matches the ring drawn round the banner.
const FINISH_RADIUS := 2.0

## Buildable area in grid cells: min is inclusive, max is exclusive.
## Keep them even, so they line up with whole tiles.
@export var build_min := Vector3i(-6, 0, -6)
@export var build_max := Vector3i(6, 4, 6)
## Anyone below this height is eliminated.
@export var kill_height := -10.0
## Whether nobody may build where players start.
@export var protects_start := true
## Nobody may put any part of a prop in these.
@export var keep_clear: Array[AABB] = []

var _solid: Array[AABB] = []
var _solids: Array[Dictionary] = []


## The map's own solid boxes, for finding flat surfaces.
func solid_boxes() -> Array[AABB]:
	if _solid.is_empty():
		_solid = FlatSurfaces.solid_boxes(self)
	return _solid


## The exact form of each solid part, to keep props out of them and work out which ones they hold up.
func solids() -> Array[Dictionary]:
	if _solids.is_empty():
		_solids = FlatSurfaces.solids(self)
	return _solids


## Relative to the map root, which always sits at the world origin.
func spawn_transforms() -> Array[Transform3D]:
	var result: Array[Transform3D] = []
	for marker: Node3D in $SpawnPoints.get_children():
		result.append($SpawnPoints.transform * marker.transform)
	return result


## Where the builder starts in Builder vs Runners: at BuilderSpawn if present, or at the Finish.
func builder_spawn_transform() -> Transform3D:
	if has_node("BuilderSpawn"):
		return $BuilderSpawn.transform
	if has_node("Finish"):
		return Transform3D(Basis.IDENTITY, $Finish.position + Vector3.UP * 0.05)
	return spawn_transforms()[0]


## Where team `team` (0 = Red, 1 = Blue) starts, in modes with teams.
func team_spawn_transforms(team: int) -> Array[Transform3D]:
	var node_name := "Team%dSpawns" % team
	if has_node(node_name):
		var holder := get_node(node_name) as Node3D
		var result: Array[Transform3D] = []
		for marker: Node3D in holder.get_children():
			result.append(holder.transform * marker.transform)
		if not result.is_empty():
			return result
	return spawn_transforms()


## Where the pig spawns at the start of each Pig Basketball round.
func pig_spawn_position() -> Vector3:
	if has_node("PigSpawn"):
		return ($PigSpawn as Node3D).position
	return Vector3.ZERO


## Optional spots (e.g. one per side) where random weapons/potions spawn in later rounds.
func gear_spawn_positions() -> Array[Vector3]:
	var result: Array[Vector3] = []
	if has_node("GearSpawns"):
		var holder := get_node("GearSpawns") as Node3D
		for marker: Node3D in holder.get_children():
			result.append(holder.transform * marker.position)
	return result


## True inside the finish banner's ring.
func is_at_finish(feet: Vector3) -> bool:
	if not has_node("Finish"):
		return false
	var away: Vector3 = feet - $Finish.position
	return Vector2(away.x, away.z).length() <= FINISH_RADIUS and away.y > -0.5 and away.y < 2.5


## Cells nobody may build in, so the start and finish can never be filled in.
func protected_cells() -> Array[Vector3i]:
	var cells: Array[Vector3i] = []
	for spawn in spawn_transforms() if protects_start else []:
		var cell := Grid.world_to_cell(spawn.origin + Vector3.UP * 0.1)
		cells.append(cell)
		cells.append(cell + Vector3i.UP)
	if has_node("BuilderSpawn"):
		var cell := Grid.world_to_cell($BuilderSpawn.position + Vector3.UP * 0.1)
		cells.append(cell)
		cells.append(cell + Vector3i.UP)
	if has_node("Finish"):
		for side: Vector3 in [Vector3(1, 0, 1), Vector3(1, 0, -1), Vector3(-1, 0, 1), Vector3(-1, 0, -1)]:
			var cell := Grid.world_to_cell($Finish.position + side + Vector3.UP * 0.1)
			cells.append(cell)
			cells.append(cell + Vector3i.UP)
	return cells
