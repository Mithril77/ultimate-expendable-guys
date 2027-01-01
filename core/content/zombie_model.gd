class_name ZombieModel
extends SkeletonModel
## The Zombie: a player's body with rotten skin, shambling like the Skeleton with its arms out. It climbs out of the ground,
## or gets up from where a player died, in their clothes. It goes limp like a ragdoll. Only for show: each machine works out its own.

const SKIN: CosmeticDef = preload("res://content/items/zombie/skin.tres")
const IRIS := Color("7dff4a")
const HIS_EYE := Vector3(0.0395, 1.680, -0.1) ## Where its right eye is, standing.
const HER_EYE := Vector3(0.039, 1.562, -0.056)
## What those from a grave wear. `look` in its state picks one.
const LOOKS: Array[Dictionary] = [
	{female = false, upper = &"ragged_tunic", lower = &"ragged_trousers", under = &"thrall", hair_color = &"hair_dark_grey", hair = &"shaggy_hair"},
	{female = false, upper = &"roadworn_tunic", lower = &"ragged_trousers", under = &"thrall", hair_color = &"hair_brown", hair = &"bald"},
	{female = true, upper = &"", lower = &"female/ragged_skirt", under = &"female/thrall", hair_color = &"hair_black", hair = &"female/long_straight"},
	{female = false, upper = &"", lower = &"roadworn_trousers", under = &"thrall", hair_color = &"hair_black", hair = &"monk_cut"},
]
const DEPTH := 1.85 ## Metres that it climbs.
const STRETCH := 1.3 ## Seconds that it takes to get up from where it lay.
const NEAR := 4.0 ## It can only have been a body this close.
const KNOCKED_OVER := 2.0 ## A sudden gain in speed like this is a blow or a blast, in m/s.
const LIMP := {turn = 0.0, arm = Vector3(0.3, -0.9, -0.25), fore = Vector3(0.05, -0.75, -0.65)}
const ARMS_OUT := {turn = 0.0, arm = Vector3(0.22, -0.12, -1.0), fore = Vector3(0.0, 0.12, -1.0)}
const CLAWING := {turn = 0.0, arm = Vector3(0.3, 1.0, -0.3), fore = Vector3(0.0, 1.0, -0.35)}

var _pig := {}
var _female := false
var _outfit: Array[CosmeticDef] = []
var _doll: Ragdoll ## Only while it is limp.
var _get_up := GetUp.new()
var _half_turns := HalfTurns.new()
var _climb := INF ## Seconds since it began to climb out of the ground.


func _enter_tree() -> void:
	if has_node(^"Model"):
		return
	var outfit: Dictionary = LOOKS[int(_pig.get("look", 0)) % LOOKS.size()]
	var was := _who()
	if was:
		outfit = (get_tree().get_first_node_in_group(&"match") as Match).state.players[was.player_id].outfit
	_female = outfit.female
	var costumed := Outfit.is_replaced(outfit, &"hat")
	for slot: StringName in [&"hair_color", &"under", &"upper", &"lower", &"hair", &"beard", &"face"]:
		if outfit.get(slot, &"") != &"" and not (costumed and slot in [&"hair", &"beard"]):
			_outfit.append(Registry.cosmetics[outfit[slot]])
	_outfit.push_front(SKIN)
	var body: Node3D = (CharacterModel.FEMALE if _female else Ragdoll.CHARACTER).instantiate()
	body.name = "Model"
	add_child(body)
	body.owner = self # Or find_children() passes over it.


func _ready() -> void:
	_dangling = LIMP.duplicate()
	_reaching = ARMS_OUT
	_twitch = Vector2(0.8, 2.6)
	_twitch_rate = 5.0
	_hunch = 8.0
	_eye_at = HER_EYE if _female else HIS_EYE
	_ember = Color("9dff5c")
	_halo = Color(0.2, 1.0, 0.08)
	_skeleton.add_child(_get_up)
	_skeleton.add_child(_half_turns)
	_get_up.seconds = STRETCH
	_get_up.active = false
	for part: NodePath in CosmeticDef.BODY_PARTS: # An own copy of the skin.
		var mesh: MeshInstance3D = _skeleton.get_node(part)
		for surface in mesh.mesh.get_surface_count():
			mesh.set_surface_override_material(surface, mesh.mesh.surface_get_material(surface).duplicate())
	for cosmetic in _outfit:
		cosmetic.attach(_skeleton, _female)
	var face: ShaderMaterial = (_skeleton.get_node(^"Body") as MeshInstance3D).get_surface_override_material(0)
	face.set_shader_parameter(&"iris", IRIS)
	face.set_shader_parameter(&"iris_shade", IRIS * 0.8)
	for drape: Drape in _skeleton.find_children("*", "Drape", false, false):
		_skeleton.move_child(drape, -1) # After the body has moved.
	_light_eyes()
	_start_moving()
	if mood == Mood.AWAKE:
		_rise()


func show_pig(pig: Dictionary) -> void:
	_pig = pig
	super(pig)


func snap() -> void:
	super()
	Sfx.play(&"zombie_attack", global_position + Vector3.UP * 1.4)


## The player it was, or null.
func _who() -> Player:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	return game.get_player(_pig.who) if game and _pig.has("who") and game.state.players.has(_pig.who) else null


func _process(delta: float) -> void:
	_get_up.advance(delta)
	_climb += delta
	var out := smoothstep(0.1, _def().rise, _climb) if mood == Mood.AWAKE else 1.0
	($Model as Node3D).position.y = -DEPTH * (1.0 - out)
	for part: String in ["arm", "fore"]:
		_dangling[part] = (CLAWING[part] as Vector3).normalized().slerp((LIMP[part] as Vector3).normalized(), smoothstep(0.55, 1.0, out))
	$Dirt.emitting = out > 0.02 and out < 0.85
	super(delta)


func _physics_process(delta: float) -> void:
	if mood == Mood.AWAKE:
		return
	if _doll == null:
		_go_limp()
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
	if Ragdoll.is_sprung(change, speed) or speed.length() - was > KNOCKED_OVER: # All of it goes at once. Landings it does by itself.
		change.y = maxf(0.0, speed.y - _doll.speed().y)
		_doll.knock(change)
	_doll.keep_with(null if body.freeze else body, body.global_position + Vector3.UP * (Ragdoll.MIDDLE - MatchState.PIG_MIDDLE), speed, delta)


func _go_limp() -> void:
	_doll = Ragdoll.new()
	add_child(_doll)
	_doll.start(_skeleton, null, _outfit, null, _female)
	_doll.wear_face(_skeleton)
	_doll.mark(mood == Mood.DEAD)
	_skeleton.hide()
	var body := get_parent() as Pig
	if body:
		_led = body.speed()
		_doll.knock(_led)
	if mood == Mood.DEAD:
		_die()


## Gets up from wherever it, or the player that it was, lies. Otherwise it comes out of the ground.
func _rise() -> void:
	_attack = INF
	var was := _who()
	if _doll:
		_get_up.start(_doll.bone_transforms())
		_doll.queue_free()
		_doll = null
	elif was and was.limp_model() and was.global_position.distance_to(global_position) < NEAR:
		_get_up.start(was.limp_model().bone_transforms())
	else:
		_climb = 0.0
	_skeleton.show()
	Sfx.play(&"zombie_rise", global_position + Vector3.UP * 0.5)


func _fall_apart() -> void:
	pass # It goes limp in _physics_process().


func _die() -> void:
	if _doll == null:
		return
	_doll.mark(true)
	if _pig.has("cut"):
		_doll.dismember(_pig.cut)
	if _pig.has("burned"):
		_doll.burn()
