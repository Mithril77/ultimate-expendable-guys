class_name ArcadeGame
extends Control
## A game on the lobby's arcade machine. It draws itself on a screen of SIZE pixels, and stands still while the menu is down.

signal achieved(achievement: StringName)

const SIZE := Vector2i(320, 180)
const FILE := "user://arcade.cfg"

var status := "" ## At the top of the screen.
var message := "" ## Big, in the middle.
var stick_label := "" ## What the joystick and the red button do, written beside them.
var button_label := ""


func _init() -> void:
	size = SIZE
	texture_filter = TEXTURE_FILTER_NEAREST


func set_paused(paused: bool) -> void:
	process_mode = PROCESS_MODE_DISABLED if paused else PROCESS_MODE_INHERIT


## Where the mouse is, in the game's pixels.
func mouse() -> Vector2:
	var holder: SubViewportContainer = get_viewport().get_parent()
	return holder.get_local_mouse_position() / holder.stretch_shrink


static func clock(seconds: int) -> String:
	return "%d:%02d" % [seconds / 60, seconds % 60]


static func best(game: String) -> int:
	var file := ConfigFile.new()
	file.load(FILE)
	return file.get_value(game, "best", 0)


static func save_best(game: String, value: int) -> void:
	var file := ConfigFile.new()
	file.load(FILE)
	file.set_value(game, "best", value)
	file.save(FILE)
