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
## Another one that takes over from it with height, fully so at `high_at` metres. For tall maps.
@export var high_ambience := &""
@export var high_at := 40.0
## Where players wait between matches, rather than a map to play on.
@export var is_lobby := false
## For the modes that have this set too: everyone starts in a place of their own, and there is no finish.
@export var last_standing := false
## For Builder vs Runners: a runner spawn box with a gate and a long course to the finish where the builder starts.
@export var builder_vs_runners := false
## Optional fixed item id granted to the builder instead of a random weapon draw in Builder vs Runners.
@export var builder_weapon := &""
## For Pig Basketball: a court with two team sides, two hoops, and a center pig spawn.
@export var pig_basketball := false
## For Team Deathmatch: a place for each of two teams to start, and no finish.
@export var team_deathmatch := false
## What winning a match on it achieves, if that is special: for Red, then for Blue.
@export var team_achievements: Array[StringName] = []
## The same for MatchState.KILLING_SPREE kills in one match.
@export var kill_achievements: Array[StringName] = []

## For races: a long course from a starting row to a finish line.
@export var race := false

var id := &""
