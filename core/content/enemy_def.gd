class_name EnemyDef
extends Resource
## What makes an animal, see ItemDef.animal_health, hunt players and friendly creatures, but not other enemies. Nobody can pick it up, unless it `leaves_body`. PropDef.spawns brings them into the round.

@export var sight := 10.0 ## Metres at which it notices anyone that it has a clear view of.
@export var speed := 6.0 ## While it chases someone. Players run at 7.
@export var hop := 1.1 ## How high it can jump when something is in its way.
@export var bite: AttackDef ## Done to whoever is within `reach` of its middle, every `duration` or `cooldown` seconds, whichever is longer.
@export var winds_up := false ## The bite lands `hit_delay` seconds after it starts, if they are still in reach. It doesn't leap.
@export var stands := false ## On two feet, as big as the Princess. `radius` and `length` don't count then.
@export var rise := 0.0 ## Seconds that it takes to put itself together, each time it comes to life, before it does anything.
## What it sounds like when it dies or is knocked out, from content/sounds. ItemDef.cry is for when it is only hurt.
@export var death_cry := &""
@export var knockout_cry := &""
## Its body: how thick, which is also twice the height of its middle, and how long.
@export var radius := 0.12
@export var length := 0.5
@export var body_up := 0.0 ## How far its trunk is above the middle of that, for those with long legs. It lies on its trunk once it is limp.
## While it hunts nobody it walks round the middle of the prop that it came out of, this many metres from it. 0 to wander instead, as it also does without a prop.
@export var circles := 0.0
@export var leaves_body := false ## Dead, it can be picked up and thrown.
