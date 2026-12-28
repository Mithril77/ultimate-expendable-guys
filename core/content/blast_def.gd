class_name BlastDef
extends Resource
## How hard something explodes. Everything fades with distance, down to nothing at `reach`.

@export var damage := 160 ## To players and pigs, right next to it.
@export var push := 26.0 ## Metres per second.
@export var lift := 9.0
@export var reach := 10.0
@export var prop_damage := 800 ## To placed props.
@export var close_prop_damage := 1000 ## Added to that close by, down to nothing at `close_reach`.
@export var close_reach := 4.0
