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
## Relative chance of being dealt.
@export var weight := 1.0

## Folder name, filled in by Registry.
var id := &""
