class_name StatusDef
extends Resource
## A buff or debuff that players and pigs can have for a while. Lives at content/statuses/<id>/def.tres
## Give it with Match.give_status(). Getting it again starts its time over.

@export var display_name := ""
@export var icon: Texture2D
## Of its name on the screen of whoever has it.
@export var color := Color.WHITE
@export var seconds := 3.0
## Done every `interval` seconds, the first time after one of them. 0 for none.
@export var damage := 0
@export var interval := 1.0
## How they die if that kills them.
@export var death := MatchState.Death.NORMAL
## Shown on whoever has it, with its origin at the middle of their body.
@export var effect: PackedScene
## Loops while they have it, from content/sounds.
@export var loop_sound := &""

## Folder name, filled in by Registry.
var id := &""
