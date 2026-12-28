extends Node3D
## Entry scene. Only holds the pieces together, plus the automated-test hooks.

@onready var game: Match = $Match


func _ready() -> void:
	if Session.options.has("autostart"):
		game.changed.connect(_try_autostart)
	if Session.options.has("smoke"):
		game.changed.connect(_report_when_over)
		Session.started.connect(func() -> void: print("SMOKE connected at ", Time.get_ticks_msec()))
		Session.ended.connect(func(reason: String) -> void: print("SMOKE disconnected at ", Time.get_ticks_msec(), ": ", reason))
		multiplayer.peer_disconnected.connect(func(id: int) -> void: print("SMOKE peer left at ", Time.get_ticks_msec(), ": ", id))
	if Session.options.has("shots"):
		_take_screenshots()


func _try_autostart() -> void:
	if game.state.phase == MatchState.Phase.LOBBY and game.state.players.size() >= int(Session.options.autostart):
		game.request_start(true, true)


## Prints the final result for tools/smoke_test.py to compare across machines.
func _report_when_over() -> void:
	if game.state.phase != MatchState.Phase.MATCH_OVER:
		return
	game.changed.disconnect(_report_when_over)
	await get_tree().create_timer(1.0).timeout
	var result := game.state.to_dict()
	result.erase("time_left")
	result.positions = {}
	for id: int in game.state.players:
		var at := game.get_player(id).global_position
		result.positions[id] = [at.x, at.y, at.z]
	print("SMOKE_RESULT ", JSON.stringify(result, "", true))
	await get_tree().create_timer(1.0).timeout
	Sfx.hush()
	await get_tree().create_timer(1.0).timeout
	get_tree().quit()


## --shots=<folder>: saves one picture per phase, so agents can look at the game.
func _take_screenshots() -> void:
	var seen := {}
	while true:
		await get_tree().create_timer(1.0).timeout
		var phase := game.state.phase
		if not seen.has(phase) and (phase != MatchState.Phase.SCORE or game.state.darkness() >= 1.0):
			seen[phase] = true
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s.png" % [Session.options.shots, MatchState.Phase.keys()[phase].to_lower()])
