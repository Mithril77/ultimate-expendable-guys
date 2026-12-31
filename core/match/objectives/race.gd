class_name RaceObjective
extends ReachFinishObjective
## Ends when everyone still alive has crossed the finish line. Only the order they did that in scores.


func award_points(state: MatchState) -> void:
	for i in state.finishers.size():
		if state.players.has(state.finishers[i]):
			state.award(state.finishers[i], &"first" if i == 0 else &"finish", state.points_for_place(i + 1))


func is_too_easy(_state: MatchState) -> bool:
	return false
