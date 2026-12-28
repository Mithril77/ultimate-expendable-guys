class_name GameMode
extends Resource
## One button on the host's setup page. Lives at content/modes/<id>/def.tres

@export var display_name := ""
@export var rules: MatchRules
## A script extending Objective: decides when a fight ends and who scores.
@export var objective: Script
## Played on the maps that have this set too, and only on those.
@export var last_standing := false
## Asymmetric mode with one builder and a team of runners, on maps built for it.
@export var builder_vs_runners := false

var id := &""
