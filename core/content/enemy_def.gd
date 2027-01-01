class_name EnemyDef
extends Resource
## What makes an animal, see ItemDef.animal_health, hunt players and friendly creatures, but not other enemies. Nobody can pick it up. PropDef.spawns brings them into the round.

@export var sight := 10.0 ## Metres at which it notices anyone that it has a clear view of.
@export var speed := 6.0 ## While it chases someone. Players run at 7.
@export var hop := 1.1 ## How high it can jump when something is in its way.
@export var bite: AttackDef ## Done to whoever is within `reach` of its middle, every `duration` seconds.
## What it sounds like when it dies or is knocked out, from content/sounds. ItemDef.cry is for when it is only hurt.
@export var death_cry := &""
@export var knockout_cry := &""
## Its body: how thick, which is also twice the height of its middle, and how long.
@export var radius := 0.12
@export var length := 0.5
