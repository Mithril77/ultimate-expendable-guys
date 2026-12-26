class_name MenuStage
extends SubViewportContainer
## The torchlit yard behind the menus, with the player's character standing in it.

const VIEWS: Dictionary[StringName, Vector3] = {
	menu = Vector3(1.35, 1.35, -4.6),
	body = Vector3(-1.25, 1.2, -4.6),
	face = Vector3(-0.42, 1.72, -1.5),
}
const HER_FACE := Vector3(0, -0.13, 0) ## Hers is lower.

@onready var model: CharacterModel = $View/Character
@onready var _camera: Camera3D = $View/Camera
@onready var _torch: Light3D = $View/Torch
@onready var _torch_energy := _torch.light_energy

var _move: Tween


func _ready() -> void:
	model.setup(null)
	model.set_process(false) # It would follow a player.
	model.get_node(^"Model/AnimationPlayer").play(&"idle")
	# The match behind the stage can't be seen, so don't draw it.
	var fire := Sfx.loop(&"torch_loop", self)
	visibility_changed.connect(func() -> void: fire.stream_paused = not visible)
	visibility_changed.connect(func() -> void: get_viewport().disable_3d = visible)
	get_viewport().disable_3d = visible


func _process(_delta: float) -> void:
	if visible:
		var time := Time.get_ticks_msec() / 1000.0
		_torch.light_energy = _torch_energy * (1.0 + 0.06 * sin(time * 9.0) + 0.05 * sin(time * 23.0))


func dress(outfit: Dictionary) -> void:
	model.set_body(outfit.female)
	model.get_node(^"Model/AnimationPlayer").play(&"idle")
	for slot in Outfit.SLOTS:
		model.put_on(slot, outfit[slot])


## Glides to one of the VIEWS, and turns the character to face it.
func look(view: StringName) -> void:
	if _move:
		_move.kill()
	_move = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_move.tween_property(_camera, ^"position", VIEWS[view] + (HER_FACE if view == &"face" and model.female else Vector3.ZERO), 0.6)
	_move.tween_property(model, ^"rotation:y", 0.0, 0.6)
