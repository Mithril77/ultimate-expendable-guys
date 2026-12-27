class_name EscMenu
extends Control
## The menu behind Escape during a game: back to it, settings, or leave. The game goes on meanwhile.
## Also applies the settings when the game starts.

signal closed

const FILE := "user://settings.cfg"

@onready var _main: Control = $Center/Main
@onready var _settings: Control = $Center/Settings
@onready var _volume: HSlider = $Center/Settings/Box/Volume/Slider


func _ready() -> void:
	$Center/Main/Box/Resume.pressed.connect(close)
	$Center/Main/Box/Settings.pressed.connect(_show_settings.bind(true))
	$Center/Main/Box/Leave.pressed.connect(Session.leave)
	$Center/Settings/Box/Back.pressed.connect(_show_settings.bind(false))
	_volume.value_changed.connect(_set_volume)
	_volume.drag_ended.connect(func(_changed: bool) -> void: Sfx.play_flat(&"click")) # To hear how loud it is now.
	var file := ConfigFile.new()
	file.load(FILE)
	_volume.set_value_no_signal(clampf(file.get_value("sound", "volume", 100.0), 0.0, 100.0))
	_set_volume(_volume.value)
	visibility_changed.connect(_save)


func open() -> void:
	_show_settings(false)
	show()


func close() -> void:
	hide()
	closed.emit()


## What Escape does while this is open.
func back() -> void:
	if _settings.visible:
		_show_settings(false)
	else:
		close()


func _show_settings(shown: bool) -> void:
	_settings.visible = shown
	_main.visible = not shown


func _set_volume(percent: float) -> void:
	AudioServer.set_bus_volume_linear(0, percent / 100.0)
	$Center/Settings/Box/Volume/Percent.text = "%d%%" % percent


func _save() -> void:
	if visible:
		return
	var file := ConfigFile.new()
	file.set_value("sound", "volume", _volume.value)
	file.save(FILE)
