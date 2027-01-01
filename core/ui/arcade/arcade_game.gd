class_name ArcadeGame
extends Control
## A game on the lobby's arcade machine. It draws itself on a screen of SIZE pixels, and stands still while the menu is down.

const SIZE := Vector2i(320, 180)
const FILE := "user://arcade.cfg"

var status := "" ## At the top of the screen.
var message := "" ## Big, in the middle.


func _init() -> void:
	size = SIZE


func set_paused(paused: bool) -> void:
	process_mode = PROCESS_MODE_DISABLED if paused else PROCESS_MODE_INHERIT


static func best(game: String) -> int:
	var file := ConfigFile.new()
	file.load(FILE)
	return file.get_value(game, "best", 0)


static func save_best(game: String, value: int) -> void:
	var file := ConfigFile.new()
	file.load(FILE)
	file.set_value(game, "best", value)
	file.save(FILE)
