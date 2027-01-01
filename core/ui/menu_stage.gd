class_name MenuStage
extends SubViewportContainer
## Where the player's character stands behind the menus: a torchlit yard, a little wooden
## room while they choose their look, or another one full of treasure for the loot chests.

const VIEWS: Dictionary[StringName, Vector3] = {
	menu = Vector3(1.35, 1.35, -4.6),
	loot = Vector3(0, 1.0, -4.2),
	body = Vector3(-1.25, 1.2, -4.6),
	face = Vector3(-0.42, 1.72, -1.5),
}
## Which set each view is in, besides the yard.
const ROOMS: Dictionary[StringName, StringName] = {body = &"Room", face = &"Room", loot = &"Vault"}
const AMBIENT := 0.55
const YARD_LIGHT := Color(0.5, 0.56, 0.8)
const ROOM_LIGHT := Color(0.7, 0.64, 0.66)
## The torch in each. The room's is nearly white, so that colours look right.
const YARD_TORCH := Color(1, 0.78, 0.55)
const ROOM_TORCH := Color(1, 0.92, 0.84)
const ROOM_TORCH_SHARE := 0.6
const HER_FACE := Vector3(0, -0.13, 0) ## Hers is lower.

@onready var model: CharacterModel = $View/Character
@onready var chest_show: Node3D = $View/Chest
@onready var _camera: Camera3D = $View/Camera
@onready var _torch: Light3D = $View/Torch
@onready var _torch_energy := _torch.light_energy

var _move: Tween
var _room := &"" ## Empty for the yard.
## From 0 to 1, to make the light of an opened chest stand out.
var dim := 0.0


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
		$View/Environment.environment.ambient_light_energy = AMBIENT * (1.0 - 0.5 * dim)
		_torch.light_energy = _torch_energy * (1.0 - 0.65 * dim) * (ROOM_TORCH_SHARE if _room != &"" else 1.0) * (1.0 + 0.06 * sin(time * 9.0) + 0.05 * sin(time * 23.0))


func dress(outfit: Dictionary) -> void:
	model.set_body(outfit.female)
	model.set_hide_under(outfit.get("hide_under", false))
	model.get_node(^"Model/AnimationPlayer").play(&"idle")
	var shown := Outfit.shown(outfit)
	for slot in Outfit.SLOTS:
		model.put_on(slot, shown[slot])


## Opens a chest in front of the camera. See chest_show.gd.
func open_chest(chest: StringName, prize: CosmeticDef) -> void:
	if _move:
		_move.kill()
	_camera.position = VIEWS.loot
	chest_show.open(chest, prize)


## Goes to one of the VIEWS, gliding if it is in the same place, and turns the character to face it.
func look(view: StringName) -> void:
	if _move:
		_move.kill()
	var target := VIEWS[view] + (HER_FACE if view == &"face" and model.female else Vector3.ZERO)
	var room: StringName = ROOMS.get(view, &"")
	var indoors := room != &""
	chest_show.stop()
	model.visible = room != &"Vault"
	if room != _room: # Somewhere else, so don't glide there.
		_room = room
		_camera.position = target
		$View/Room.visible = room == &"Room"
		$View/Vault.visible = room == &"Vault"
		for part: Node3D in [$View/Set, $View/Moon, $View/DoorGlow]:
			part.visible = not indoors
		$View/Environment.environment.ambient_light_color = ROOM_LIGHT if indoors else YARD_LIGHT
		_torch.light_color = ROOM_TORCH if indoors else YARD_TORCH
	_move = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_move.tween_property(_camera, ^"position", target, 0.6)
	_move.tween_property(model, ^"rotation:y", 0.0, 0.6)
