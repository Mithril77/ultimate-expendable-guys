class_name PrincessModel
extends PigModel
## The Princess: the female skeleton with a body, gown and hat of her own. She stands and runs like a player, kicks and
## pounds over someone's shoulder, and goes limp like a ragdoll. Only for show: each machine works out its own.

const HAIR: CosmeticDef = preload("res://content/cosmetics_female/half_up/def.tres")
const GOWN: CosmeticDef = preload("res://content/items/princess/gown/gown.tres")
const HAT: CosmeticDef = preload("res://content/items/princess/hat/hat.tres")
const SHIFT: CosmeticDef = preload("res://content/items/princess/shift/shift.tres")
## What `look` in her state picks from. The first of each is for pictures.
const HAIR_COLORS: Array[CosmeticDef] = [
	preload("res://content/cosmetics/hair_gold/def.tres"), preload("res://content/cosmetics/hair_platinum/def.tres"),
	preload("res://content/cosmetics/hair_brown/def.tres"), preload("res://content/cosmetics/hair_black/def.tres"),
	preload("res://content/cosmetics/hair_red/def.tres"),
]
const GOWN_COLORS: Array[Texture2D] = [
	preload("res://content/items/princess/gown/gown_texture.png"), preload("res://content/items/princess/gown/gown_blue.png"),
	preload("res://content/items/princess/gown/gown_green.png"), preload("res://content/items/princess/gown/gown_violet.png"),
	preload("res://content/items/princess/gown/gown_red.png"), preload("res://content/items/princess/gown/gown_yellow.png"),
]
const HAT_COLORS: Array[Texture2D] = [ ## In the same order.
	preload("res://content/items/princess/hat/hat_texture.png"), preload("res://content/items/princess/hat/hat_blue.png"),
	preload("res://content/items/princess/hat/hat_green.png"), preload("res://content/items/princess/hat/hat_violet.png"),
	preload("res://content/items/princess/hat/hat_red.png"), preload("res://content/items/princess/hat/hat_yellow.png"),
]
const SHIFT_COLORS: Array[Texture2D] = [ ## In the same order.
	preload("res://content/items/princess/shift/shift_rose.png"), preload("res://content/items/princess/shift/shift_blue.png"),
	preload("res://content/items/princess/shift/shift_green.png"), preload("res://content/items/princess/shift/shift_violet.png"),
	preload("res://content/items/princess/shift/shift_red.png"), preload("res://content/items/princess/shift/shift_yellow.png"),
]
const HERS := preload("res://content/items/princess/princess.glb")
const RUN_SPEED := 5.2 ## What her running animation is made for, in m/s.
const HAIR_BACK := -35.0 ## Degrees.
const KICK_RATE := 13.0 ## Radians per second.
const WAVE_TIME := 2.8 ## Seconds that she waves for help,
const WAVE_EVERY := Vector2(5.0, 12.0) ## after standing still for this long.
const WAVE_RATE := 15.0 ## Radians per second.
const BOUNCE := 0.07 ## Metres, up on her toes.
const QUIET := 1.5 ## Seconds without whining after she said something else.
const KNOCKED := 2.0 ## A sudden gain in speed like this is a throw or a blow, in m/s.
const HANDED_OVER := 0.5 ## Seconds in which the next one can take over the pose of the last, as she is picked up or thrown.

var carrier: Player ## Whoever has her over the shoulder.

var _doll: Ragdoll ## Only while she is limp.
var _get_up := GetUp.new()
var _half_turns := HalfTurns.new()
var _pig := {}
var _look := 0
var _worn: Array[Node3D] = [] ## What is on her, in the order of _outfit().
var _next_wave := randf_range(2.0, WAVE_EVERY.y)
var _waved := -1.0 ## Seconds since she began, or below 0.
var _speed_now := Vector3.ZERO
var _led := Vector3.ZERO ## How fast she went a moment ago, while limp.
var _bones: Dictionary[int, Transform3D] = {} ## Where they were a moment ago, while carried or limp,
var _bones_at := Vector3.ZERO ## and the hips.

static var _last := {} ## {bones, at, when} of the last one that left.

@onready var _skeleton: Skeleton3D = find_children("*", "Skeleton3D")[0]
@onready var _animation: AnimationPlayer = find_children("*", "AnimationPlayer")[0]


func _ready() -> void:
	for part: MeshInstance3D in _skeleton.find_children("*", "MeshInstance3D", false, false):
		for surface in part.mesh.get_surface_count(): # An own copy, for her eyes.
			part.set_surface_override_material(surface, part.mesh.surface_get_material(surface).duplicate())
	for cosmetic in _outfit():
		_worn.append(cosmetic.attach(_skeleton, true))
	for part: Dangle in _skeleton.find_children("*", "Dangle", true, false):
		if part.clear_of: # Hair that swings further back than this stays on end while she is face down.
			part.worn_limits.x = HAIR_BACK
	_skeleton.add_child(_get_up)
	_skeleton.add_child(_half_turns)
	_get_up.active = false
	_half_turns.active = false
	for drape: Drape in _skeleton.find_children("*", "Drape", false, false):
		_skeleton.move_child(drape, -1) # After the body has moved.
	for clip: String in ["idle", "run", "fall"]:
		_animation.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	_animation.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL # _process() adds to it.
	_animation.play(&"idle")
	_animation.advance(randf() * 4.0)


## Only pigs are loaded into barrels, and she has none of the parts this hides.
func tuck_in(_tucked: bool) -> void:
	pass


func _exit_tree() -> void:
	if not _bones.is_empty():
		_last = {bones = _bones, at = _bones_at, when = Time.get_ticks_msec()}


## Everything she wears, in her own colours. They are the same every time for the same `look`.
func _outfit() -> Array[CosmeticDef]:
	var dye := _look % GOWN_COLORS.size()
	var gown: CosmeticDef = GOWN.duplicate()
	var hat: CosmeticDef = HAT.duplicate()
	gown.texture = GOWN_COLORS[dye]
	hat.texture = HAT_COLORS[dye]
	var shift: CosmeticDef = SHIFT.duplicate()
	shift.texture = SHIFT_COLORS[dye]
	gown.female = true
	hat.female = true
	return [HAIR_COLORS[_look / GOWN_COLORS.size() % HAIR_COLORS.size()], HAIR, gown, hat, shift]


## For when she was dressed before anyone knew which princess she is.
func _change_colors() -> void:
	var outfit := _outfit()
	_skeleton.set_meta(&"hair_color", outfit[0])
	HAIR.paint(_worn[1].get_child(0), _skeleton)
	(_worn[2] as MeshInstance3D).get_surface_override_material(0).set_shader_parameter(&"albedo", outfit[2].texture)
	outfit[3].paint(_worn[3].get_child(0))
	outfit[4].attach(_skeleton, true).queue_free() # Only paint.


func show_pig(pig: Dictionary) -> void:
	var is_new := _pig.is_empty() # Just picked up or thrown: nothing happened to her.
	_pig = pig
	if pig.get("look", 0) != _look:
		_look = pig.look
		if is_node_ready():
			_change_colors()
	var before := mood
	mood = mood_of(pig)
	if is_new:
		_next_oink = maxf(_next_oink, QUIET)
	if mood != before and not is_new: # What a player would sound like.
		Sfx.play([&"get_up", &"knockout", &"death"][mood], global_position + Vector3.UP)
	if _doll and mood == Mood.DEAD and before != Mood.DEAD:
		_die(true)


func _process(delta: float) -> void:
	var moved := (global_position - _was_at) / maxf(delta, 0.001) if _was_at.is_finite() else Vector3.ZERO
	_was_at = global_position
	_speed_now = _speed_now.lerp(moved, 1.0 - exp(-10.0 * delta))
	_get_up.advance(delta)
	_half_turns.active = _get_up.active or carrier != null or _waved >= 0.0
	if mood == Mood.AWAKE:
		_next_oink -= delta
		if _next_oink <= 0.0:
			_next_oink = randf_range(1.5, 4.0) if carrier else randf_range(5.0, 12.0)
			Sfx.play(&"princess_whine", global_position)
	if _doll or carrier:
		_waved = -1.0
	if _doll:
		return
	if carrier:
		_phase += delta * KICK_RATE
		_kick()
		return
	var running := Vector2(_speed_now.x, _speed_now.z).length()
	if absf(_speed_now.y) > 2.5:
		_animation.play(&"fall", 0.15)
	elif running > 0.4:
		_animation.play(&"run", 0.15, running / RUN_SPEED)
	else:
		_animation.play(&"idle", 0.25)
	_skeleton.reset_bone_poses()
	_animation.advance(delta)
	if running > 0.4 or absf(_speed_now.y) > 0.5 or _get_up.active:
		_waved = -1.0
		_next_wave = maxf(_next_wave, 1.0)
	elif _waved < 0.0:
		_next_wave -= delta
		if _next_wave <= 0.0:
			_next_wave = randf_range(WAVE_EVERY.x, WAVE_EVERY.y)
			_waved = 0.0
			_next_oink = maxf(_next_oink, WAVE_TIME)
			Sfx.play(&"princess_help", global_position + Vector3.UP * 1.5)
	else:
		_waved += delta
		_wave(smoothstep(0.0, 0.3, _waved) * smoothstep(WAVE_TIME, WAVE_TIME - 0.4, _waved))
		if _waved >= WAVE_TIME:
			_waved = -1.0


func _physics_process(delta: float) -> void:
	if _doll or carrier:
		_bones = _bones_now()
		_bones_at = _bones[_skeleton.find_bone("hips")].origin
	if mood == Mood.AWAKE:
		if _doll:
			if carrier == null:
				_get_up.start(_doll.bone_transforms())
			_doll.queue_free()
			_doll = null
			_skeleton.show()
		return
	if _doll == null:
		_go_limp()
	if carrier:
		_doll.hang_on(_shoulder(), carrier.velocity, delta)
		return
	var body := get_parent() as Pig
	if body == null:
		return
	if _doll.held_still(not body.visible, body.global_position):
		_led = Vector3.ZERO
		return
	var speed := body.speed()
	var change := speed - _led
	var was := _led.length()
	_led = speed
	if Ragdoll.is_sprung(change, speed) or speed.length() - was > KNOCKED: # All of her goes at once. Landings she does by herself.
		change.y = maxf(0.0, speed.y - _doll.speed().y)
		_doll.knock(change)
	_doll.keep_with(null if body.freeze else body, body.global_position + Vector3.UP * (Ragdoll.MIDDLE - MatchState.PIG_MIDDLE), speed, delta) # From its middle, because it tumbles.


## The carrier's place, lowered as they crouch.
func _shoulder() -> Transform3D:
	return carrier.global_transform.translated(Vector3.DOWN * (Player.EYE_HEIGHT - carrier.eye_height()))


func _go_limp() -> void:
	if not _last.is_empty() and Time.get_ticks_msec() - int(_last.when) < HANDED_OVER * 1000.0 and (carrier.global_position if carrier else global_position).distance_to(_last.at) < 4.0:
		_pose_like(_last.bones)
	_doll = Ragdoll.new()
	add_child(_doll)
	_doll.start(_skeleton, null, _outfit(), null, true, HERS)
	_doll.wear_face(_skeleton)
	_doll.mark(false)
	_skeleton.hide()
	var body := get_parent() as Pig
	if body:
		_led = body.speed()
		_doll.knock(_led)
	if mood == Mood.DEAD:
		_die(false)


func _die(just_now: bool) -> void:
	_doll.mark(true)
	if _pig.has("cut"):
		_doll.dismember(_pig.cut)
		if not just_now: # They flew off before she was picked up or thrown.
			_doll.lose_limbs()
	if _pig.has("burned"):
		_doll.burn()


## Legs in front, knees bending in turn, while the fists beat on the carrier's back.
func _kick() -> void:
	var there := _shoulder()
	var kick := sin(_phase)
	var beat := sin(_phase * 0.7)
	var to_model := _skeleton.global_transform.affine_inverse() * there
	_skeleton.reset_bone_poses()
	_skeleton.set_bone_global_pose(_skeleton.find_bone("hips"), to_model * Transform3D(Ragdoll.OVER_SHOULDER, Ragdoll.SHOULDER))
	_point("spine", Vector3(0.05 * kick, -0.25, 1), to_model.basis)
	_point("chest", Vector3(0.08 * beat, -0.45, 0.9), to_model.basis)
	_point("head", Vector3(0.14 * beat, -0.3, 1), to_model.basis)
	for side: String in ["_l", "_r"]:
		var way := 1.0 if side == "_r" else -1.0 # Face down, her right is on the carrier's left.
		var up := 0.5 + 0.5 * kick * way
		_point("thigh" + side, Vector3(0, -0.75 + 0.4 * up, -0.85), to_model.basis)
		_point("shin" + side, Vector3(0, lerpf(-1.0, 0.75, up), -0.6), to_model.basis)
		var hit := 0.5 + 0.5 * beat * way
		_point("upper_arm" + side, Vector3(-0.35 * way, -0.75, 0.3 + 0.5 * hit), to_model.basis)
		_point("forearm" + side, Vector3(0.1 * way, lerpf(-0.9, 0.2, hit), lerpf(-0.6, 0.6, hit)), to_model.basis)


## Both hands over her head, swaying apart and together, while she bounces on her toes. `much`: 0 to 1, over her idle pose.
func _wave(much: float) -> void:
	var up := much * absf(sin(_waved * WAVE_RATE * 0.5))
	var sway := sin(_waved * WAVE_RATE)
	var hips := _skeleton.find_bone("hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_pose_position(hips) + Vector3.UP * up * BOUNCE)
	for side: String in ["_l", "_r"]:
		var out := 1.0 if side == "_r" else -1.0
		_lean_to("upper_arm" + side, Vector3(out * (0.5 + 0.08 * sway), 1, 0), much, Vector3.FORWARD) # As people do: the elbow's crease stays in front,
		_lean_to("forearm" + side, Vector3(out * (0.05 + 0.45 * sway), 1, 0), much, Vector3(-out, 0, -1)) # and the thumb turns in,
		_lean_to("hand" + side, Vector3(out * (0.05 + 0.8 * sway), 1, 0), much, Vector3(-out, 0, 0)) # so the palm faces forward.
		_lean_to("fingers" + side, Vector3(out * (0.05 + 0.8 * sway), 1, -0.1), much) # Open hands.
		_lean_to("foot" + side, Vector3.DOWN, up * 0.38) # The toes stay on the ground.


## Turns a bone part of the way towards `along`. What is at its front in the rest pose, like the thumb, turns to `front`.
func _lean_to(bone_name: String, along: Vector3, much: float, front := Vector3.ZERO) -> void:
	var bone := _skeleton.find_bone(bone_name)
	var now := _skeleton.get_bone_global_pose(bone).basis.y.normalized()
	_point(bone_name, now.slerp(along.normalized(), much), Basis.IDENTITY)
	if front == Vector3.ZERO:
		return
	var pose := _skeleton.get_bone_global_pose(bone).basis.orthonormalized()
	var ahead := pose * (_skeleton.get_bone_global_rest(bone).basis.orthonormalized().inverse() * Vector3.FORWARD)
	var twist := ahead.slide(pose.y).signed_angle_to(front.slide(pose.y), pose.y)
	_skeleton.set_bone_pose_rotation(bone, _skeleton.get_bone_pose_rotation(bone) * Quaternion(Vector3.UP, twist * much))


func _point(bone_name: String, along: Vector3, frame: Basis) -> void:
	var bone := _skeleton.find_bone(bone_name)
	var pose := _skeleton.get_bone_global_pose(bone)
	var turn := Quaternion(pose.basis.y.normalized(), (frame * along).normalized())
	_skeleton.set_bone_global_pose(bone, Transform3D(Basis(turn) * pose.basis, pose.origin))


## Bone -> where it is in the world.
func _bones_now() -> Dictionary[int, Transform3D]:
	if _doll:
		return _doll.bone_transforms()
	var found: Dictionary[int, Transform3D] = {}
	for bone in _skeleton.get_bone_count():
		if _skeleton.get_bone_name(bone).trim_suffix("_l").trim_suffix("_r") in Ragdoll.PARTS:
			found[bone] = _skeleton.global_transform * _skeleton.get_bone_global_pose(bone)
	return found


func _pose_like(bones: Dictionary[int, Transform3D]) -> void:
	_animation.pause()
	var to_model := _skeleton.global_transform.affine_inverse()
	bones.sort() # Parents come first.
	for bone in bones:
		var pose := to_model * bones[bone]
		if _skeleton.get_bone_name(bone) != "hips":
			pose.origin = _skeleton.get_bone_global_pose(bone).origin
		_skeleton.set_bone_global_pose(bone, pose.orthonormalized())
