class_name LastStandingObjective
extends Objective
## Ends when one player is left. Nobody scores if time runs out.


func is_fight_over(state: MatchState) -> bool:
	return state.living_ids().size() <= 1


func award_points(state: MatchState) -> void:
	var living := state.living_ids()
	if living.size() == 1:
		state.award(living[0], &"win", state.rules.win_points)
