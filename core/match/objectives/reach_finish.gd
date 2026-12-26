class_name ReachFinishObjective
extends Objective
## Ends when everyone has reached the finish or died. Nobody scores yet.


func is_fight_over(state: MatchState) -> bool:
	return state.living_ids().all(func(id: int) -> bool: return state.players[id].finished)
