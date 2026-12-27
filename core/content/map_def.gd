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
## Where players wait between matches, rather than a map to play on.
@export var is_lobby := false

var id := &""
