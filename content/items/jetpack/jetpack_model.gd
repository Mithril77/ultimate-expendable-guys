class_name JetpackModel
extends Node3D
## Shows flickering rocket flames under the jetpack's nozzles while firing.

var _firing := false
@onready var _flames: Node3D = $Flames


func _ready() -> void:
	_flames.visible = false


func set_firing(on: bool) -> void:
	_firing = on
	if _flames:
		_flames.visible = on


func _process(_delta: float) -> void:
	if not _firing or _flames == null:
		return
	var t := Time.get_ticks_msec() * 0.04
	for i in _flames.get_child_count():
		var flame := _flames.get_child(i) as Node3D
		var pulse := 0.85 + 0.35 * sin(t + i * 2.3) + 0.15 * sin(t * 2.7 + i)
		flame.scale = Vector3(0.9 + 0.15 * sin(t * 1.9 + i), pulse, 0.9 + 0.15 * cos(t * 1.7 + i))
