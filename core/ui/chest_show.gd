extends Node3D
## A loot chest being opened on the menu stage: it lands, shakes, bursts open in the light of the rarity inside, and the
## character comes out wearing it. Its lock faces the camera.

signal revealed

const LANDING := 0.4
const SHAKES := 7
const SHAKE_SECONDS := 0.17
const RISE := 0.8
const SIZE := 1.5
const FEET := 0.47 ## Where the character ends up: on the light that fills the chest.
const LID_OPEN := -1.9
const LIGHT := 3.0
const DARK := 1.0 ## How dim the room gets while it shakes, and once it is open.
const DUSK := 0.4
## Where the camera ends up: close to a face, nearer for tops, or far enough to see it all.
const CLOSE := Vector3(0, 2.08, -2.1)
const NEAR := Vector3(0, 1.75, -3.7)
const WHOLE := Vector3(0, 1.3, -5.6)

var turning := false ## The character turns slowly until someone drags it.

var _run: Tween
var _time := 0.0

@onready var _stage: MenuStage = $"../.."
@onready var _body: MeshInstance3D = $Body
@onready var _lid: MeshInstance3D = $Lid
@onready var _fill: MeshInstance3D = $Fill
@onready var _light: OmniLight3D = $Light
@onready var _rays: MeshInstance3D = $Rays
@onready var _sparks: CPUParticles3D = $Sparks


func _process(delta: float) -> void:
	if turning:
		_time += delta
		_model().rotation.y = sin(_time * 0.8) * 0.6


func _model() -> CharacterModel:
	return $"../Character"


## Shows this kind of chest giving this cosmetic. The character should be wearing it already.
func open(chest: StringName, prize: CosmeticDef) -> void:
	stop()
	show()
	_dress_up(chest, PropDef.RARITY_COLORS[prize.rarity])
	var model := _model()
	model.hide()
	var camera: Camera3D = $"../Camera"
	var material: StringName = Registry.items[chest].sound_material
	_run = create_tween()
	position.y = 1.7
	_run.tween_property(self, ^"position:y", 0.0, LANDING).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	_run.parallel().tween_callback(Sfx.play_flat.bind("place_" + material)).set_delay(LANDING * 0.36)
	_run.tween_property(_stage, ^"dim", DARK, 0.25)
	for i in SHAKES: # Harder and harder.
		var force := 0.03 + 0.02 * i
		_run.tween_callback(Sfx.play_flat.bind("hit_" + material))
		_run.tween_property(self, ^"rotation:z", force * (1 if i % 2 else -1), SHAKE_SECONDS / 2.0)
		_run.parallel().tween_property(self, ^"position:y", force * 0.7, SHAKE_SECONDS / 2.0).set_ease(Tween.EASE_OUT)
		_run.parallel().tween_property(_lid, ^"rotation:x", -force * 0.9, SHAKE_SECONDS / 2.0)
		_run.tween_property(self, ^"position:y", 0.0, SHAKE_SECONDS / 2.0).set_ease(Tween.EASE_IN)
		_run.parallel().tween_property(_lid, ^"rotation:x", 0.0, SHAKE_SECONDS / 2.0)
	_run.tween_property(self, ^"rotation:z", 0.0, 0.12)
	_run.tween_interval(0.15)
	_run.tween_callback(_burst)
	_run.tween_property(_lid, ^"rotation:x", LID_OPEN, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_run.parallel().tween_property(_light, ^"light_energy", LIGHT, 0.2)
	_run.parallel().tween_property(_rays.mesh.material, ^"shader_parameter/strength", 1.0, 0.3)
	_run.tween_callback(model.show)
	_run.tween_method(_lift, 0.0, 1.0, RISE).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_run.parallel().tween_property(model, ^"rotation:y", 0.0, RISE).from(-TAU).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_run.parallel().tween_property(camera, ^"position", WHOLE, RISE).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_run.tween_interval(0.3)
	_run.tween_callback(func() -> void:
		_time = 0.0
		turning = true
		revealed.emit())
	var end := _view_of(prize.slot)
	if end != WHOLE:
		_run.tween_property(camera, ^"position", end, 0.8).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_run.parallel().tween_property(_rays.mesh.material, ^"shader_parameter/strength", 0.55, 0.8)
	_run.parallel().tween_property(_stage, ^"dim", DUSK, 0.8)


## Puts everything away, and the character back on the floor.
func stop() -> void:
	if _run:
		_run.kill()
	turning = false
	_stage.dim = 0.0
	hide()
	rotation.z = 0.0
	_lid.rotation = Vector3.ZERO
	_fill.hide()
	_rays.hide()
	_sparks.emitting = false
	_light.light_energy = 0.0
	_model().position = Vector3.ZERO
	_model().scale = Vector3.ONE


func _dress_up(chest: StringName, color: Color) -> void:
	for half: Array in [[_body, "body"], [_lid, "lid"]]:
		half[0].mesh = load("res://core/ui/vault/%s_%s.obj" % [chest, half[1]])
		half[0].material_override.albedo_texture = load("res://core/ui/vault/%s_%s.png" % [chest, half[1]])
	_light.light_color = color
	_fill.mesh.material.albedo_color = color.lerp(Color.WHITE, 0.35)
	_sparks.mesh.material.albedo_color = color.lerp(Color.WHITE, 0.2)
	_rays.mesh.material.set_shader_parameter(&"color", color)
	_rays.mesh.material.set_shader_parameter(&"strength", 0.0)


func _burst() -> void:
	Sfx.play_flat(&"chest_open")
	_fill.show()
	_rays.show()
	_sparks.restart()


func _lift(share: float) -> void:
	_model().position.y = lerpf(0.1, FEET, share)
	_model().scale = Vector3.ONE * maxf(share, 0.02)


func _view_of(slot: StringName) -> Vector3:
	var hers := MenuStage.HER_FACE if _model().female else Vector3.ZERO
	if slot in [&"hat", &"hair", &"hair_color", &"beard", &"face", &"eyes"]:
		return CLOSE + hers
	return NEAR + hers if slot == &"upper" else WHOLE
