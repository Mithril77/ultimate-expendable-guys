class_name PigBasketballObjective
extends Objective
## Ends as soon as a team scores a basket (or everyone dies). The scoring team earns a point.


func is_fight_over(state: MatchState) -> bool:
	return state.scored_team >= 0 or state.living_ids().is_empty()


func award_points(state: MatchState) -> void:
	if state.scored_team >= 0:
		state.award_side(state.scored_team, &"pig", maxi(1, state.scored_points))
