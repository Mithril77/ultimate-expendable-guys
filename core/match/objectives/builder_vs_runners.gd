class_name BuilderVsRunnersObjective
extends Objective
## Ends when every runner has reached the finish or died. Runners score together for finishing,
## post-mortem finishes, pigs, princesses and killing the builder.


func is_fight_over(state: MatchState) -> bool:
	var living_runners: Array = state.runner_ids().filter(func(id: int) -> bool: return state.players[id].alive)
	return living_runners.all(func(id: int) -> bool: return state.players[id].finished)


func award_points(state: MatchState) -> void:
	for id: int in state.runner_ids():
		var player: Dictionary = state.players[id]
		for i: int in player.kills:
			state.award_team(&"kill", state.rules.kill_points)
		if player.brought != &"":
			state.award_team(player.brought, state.rules.princess_points if player.brought == &"princess" else state.rules.pig_points)
		if player.finished and not player.alive:
			state.award_team(&"post_mortem", state.rules.post_mortem_points)
		elif player.finished:
			state.award_team(&"finish", state.rules.finish_points)
