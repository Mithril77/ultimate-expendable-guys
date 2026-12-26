class_name GameMode
extends Resource
## One button on the host's setup page. Lives at content/modes/<id>/def.tres

@export var display_name := ""
@export var rules: MatchRules
## A script extending Objective: decides when a fight ends and who scores.
@export var objective: Script

var id := &""
