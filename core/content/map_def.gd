class_name MapDef
extends Resource
## One map. Lives at content/maps/<id>/def.tres
## The scene's root must use map_root.gd.

@export var display_name := ""
@export var scene: PackedScene

var id := &""
