extends Node3D
## The tape player in the lobby. Its display shows what Music is playing, letter by letter if that is too long for it.

const LETTERS := 24 ## That fit on the display.
const STEP := 0.25 ## Seconds to a letter.
const BAR := 0.46 ## Metres.

@onready var _game: Match = get_tree().get_first_node_in_group(&"match")


func _process(_delta: float) -> void:
	if _game == null:
		return
	var text := _game.music.now_playing()
	if text.length() > LETTERS:
		text += "   "
		text = (text + text).substr(int(Time.get_ticks_msec() / 1000.0 / STEP) % text.length(), LETTERS)
	$Text.text = text
	var share := _game.music.progress()
	$Bar.visible = share > 0.0
	$Bar.scale.x = maxf(share, 0.001)
	$Bar.position.x = BAR * (share - 1.0) / 2.0
