class_name ReachFinishObjective
extends Objective
## Ends when everyone has reached the finish or died. Scores finishing, being first, and kills,
## by hand or by trap. If everyone makes it, the course was too easy and finishing is worth nothing.


func is_fight_over(state: MatchState) -> bool:
	return state.living_ids().all(func(id: int) -> bool: return state.players[id].finished)


func award_points(state: MatchState) -> void:
	var too_easy := is_too_easy(state)
	for id: int in state.players:
		var player: Dictionary = state.players[id]
		for i: int in player.kills:
			state.award(id, &"kill", state.rules.kill_points)
		if player.brought != &"":
			state.award(id, player.brought, state.rules.princess_points if player.brought == &"princess" else state.rules.pig_points)
		if player.finished and not player.alive:
			state.award(id, &"post_mortem", state.rules.post_mortem_points)
		elif player.finished and not too_easy:
			state.award(id, &"finish", state.rules.finish_points)
			if id == state.first_finisher and state.players.size() > 1:
				state.award(id, &"first", state.rules.first_points)


## Never true for someone playing alone, or they could never score.
func is_too_easy(state: MatchState) -> bool:
	# Anyone who joined during the fight has no prop and never ran.
	var runners := state.players.values().filter(func(p: Dictionary) -> bool: return p.alive or p.prop != &"")
	return runners.size() > 1 and runners.all(func(p: Dictionary) -> bool: return p.finished and p.alive)
