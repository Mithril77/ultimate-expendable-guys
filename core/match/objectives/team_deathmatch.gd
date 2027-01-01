class_name TeamDeathmatchObjective
extends Objective
## Ends when a team has nobody left alive. Every kill scores for the killer's team, and the team that still has someone
## alive scores for winning the round. If time runs out, or the last ones die together, nobody wins it.


func is_fight_over(state: MatchState) -> bool:
	return _standing(state).size() < 2


func award_points(state: MatchState) -> void:
	for id: int in state.players:
		for i: int in state.players[id].kills:
			state.award(id, &"kill", state.rules.kill_points)
			state.award_side(state.team_of(id), &"kill", state.rules.kill_points)
	var standing := _standing(state)
	if standing.size() == 1:
		state.scored_team = standing[0]
		state.award_side(standing[0], &"win", state.rules.win_points)


## The teams with someone alive.
func _standing(state: MatchState) -> Array:
	return [0, 1].filter(func(team: int) -> bool:
		return state.team_ids(team).any(func(id: int) -> bool: return state.players[id].alive))
