class_name Objective
extends RefCounted
## Decides when a fight ends and who scores. Subclass this for a new game mode.


func is_fight_over(_state: MatchState) -> bool:
	return false


func award_points(_state: MatchState) -> void:
	pass
