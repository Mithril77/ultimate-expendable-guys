class_name GameMode
extends Resource
## One big button on the laptop's website, and a page of its own there. Lives at content/modes/<id>/def.tres

const LAST := 100

@export var display_name := ""
@export var description := ""
@export var icon: Texture2D
## Where it comes on the page of all modes, lowest first. Normal is always first, at 0, and Debug Testing last, at LAST.
## A new mode gets 10 more than the newest one, which an ad on the website features.
@export var order := 50
## Which of MatchRules.SETTINGS the host can change.
@export var settings: Array[StringName] = []
@export var rules: MatchRules
## A script extending Objective: decides when a fight ends and who scores.
@export var objective: Script
## Played on the maps that have this set too, and only on those.
@export var last_standing := false

var id := &""
