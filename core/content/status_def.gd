class_name StatusDef
extends Resource
## A buff or debuff that players and pigs can have for a while. Lives at content/statuses/<id>/def.tres
## Give it with Match.give_status(). Getting it again starts its time over.

@export var display_name := ""
@export var icon: Texture2D
## Of its name on the screen of whoever has it.
@export var color := Color.WHITE
@export var seconds := 3.0
## Lasts until they die or the round is over, whatever `seconds` says.
@export var endless := false
## An enemy from content/items that a player who dies with it becomes, a moment later.
@export var turns_into := &""
## Done every `interval` seconds, the first time after one of them. 0 for none.
@export var damage := 0
@export var interval := 1.0
## Health given back that often.
@export var heal := 0
## Share of all damage that still gets through.
@export var damage_scale := 1.0
## Times the normal running speed. Players only.
@export var speed_scale := 1.0
## Lets players jump once more in the air.
@export var double_jump := false
## If set, whoever still has it at the end blows up like this item, and dies.
@export var ends_in_blast := &""
## How they die if that kills them.
@export var death := MatchState.Death.NORMAL
## Shown on whoever has it, with its origin at the middle of their body.
@export var effect: PackedScene
## Loops while they have it, from content/sounds.
@export var loop_sound := &""

## Folder name, filled in by Registry.
var id := &""
