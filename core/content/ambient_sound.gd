extends Node3D
## A quiet sound that goes on at one spot of a map, such as a crackling candle.
## Only during a session, as the menu has a map behind it too.

@export var sound := &""
## At full volume up to here, in metres.
@export var full_volume_range := 3.0
@export var hearing_range := 20.0

var _player: AudioStreamPlayer3D


func _process(_delta: float) -> void:
	if Session.is_online() == (_player != null):
		return
	if _player:
		_player.queue_free()
		_player = null
		return
	_player = Sfx.loop(sound, self)
	_player.unit_size = full_volume_range
	_player.max_distance = hearing_range
	_player.play(randf() * _player.stream.get_length()) # So that two of them don't go in step.
