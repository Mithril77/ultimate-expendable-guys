extends MapRoot
## The room players wait in between matches. Lights up its button once the host has called for everyone, pushes it
## in once the local player is ready, and shows the settings on the laptop.

const PUSHED := 0.08 ## How far in the button goes.

var _was_called := false

@onready var _game: Match = get_tree().get_first_node_in_group(&"match")
@onready var _cap: MeshInstance3D = $ReadyButton/Cap
@onready var _glow: StandardMaterial3D = _cap.mesh.material
@onready var _text: Label3D = $ScreenText


func _process(delta: float) -> void:
	if _game == null:
		return
	var state := _game.state
	var ready_up: bool = state.called and _game.local_player_data().get("ready", false)
	var calling := state.called and not ready_up
	if state.called and not _was_called:
		Sfx.play(&"tray_ready", $ReadyButton.global_position)
	_was_called = state.called
	_glow.emission_energy_multiplier = 1.2 + 0.7 * sin(Time.get_ticks_msec() * 0.006) if calling else 0.0
	_cap.position.z = move_toward(_cap.position.z, -PUSHED if ready_up else 0.0, delta)
	_text.text = "%s\n%s\n%s" % [Registry.maps[state.next_map].display_name, Registry.modes[_game.mode_id].display_name, "Waiting for players" if state.called else "> Start"]
