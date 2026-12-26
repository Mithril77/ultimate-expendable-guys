class_name PropDef
extends Resource
## One placeable prop. Lives at content/props/<id>/def.tres

@export var display_name := ""
@export var scene: PackedScene
## Footprint in grid cells before rotation.
@export var size := Vector3i.ONE
## Stands on the gridline at one side of its tile and ignores `size`.
@export var is_wall := false
## Lies flat on the bottom of its tile and ignores `size`.
@export var is_floor := false
## Fills a whole tile and ignores `size`.
@export var fills_tile := false
## Relative chance of being dealt.
@export var weight := 1.0

## Folder name, filled in by Registry.
var id := &""


func snaps_to_tile() -> bool:
	return is_wall or is_floor or fills_tile


## Every cell this covers. Walls and floors only take up one side of theirs.
func cells(cell: Vector3i, rot: int) -> Array[Vector3i]:
	if fills_tile:
		return Grid.occupied_cells(Vector3i.ONE * 2, Grid.cell_to_tile(cell) * 2, 0)
	return Grid.occupied_cells(size, cell, rot)
