class_name MapDef
extends Resource
## One map. Lives at content/maps/<id>/def.tres
## The scene's root must use map_root.gd.

@export var display_name := ""
@export var scene: PackedScene
## What its floors sound like: wood, stone or metal.
@export var sound_material := &"stone"
## A looping sound from content/sounds heard all over the map, or none.
@export var ambience := &""

var id := &""
