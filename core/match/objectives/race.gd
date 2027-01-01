class_name RaceObjective
extends ReachFinishObjective
## Ends when everyone still alive has crossed the finish line. The order they did that in scores, and the best tricks.


func award_points(state: MatchState) -> void:
	for i in state.finishers.size():
		if state.players.has(state.finishers[i]):
			state.award(state.finishers[i], &"first" if i == 0 else &"finish", state.points_for_place(i + 1))
	for id: int in state.best_tricksters():
		state.award(id, &"tricks", state.rules.trick_points)


func is_too_easy(_state: MatchState) -> bool:
	return false
