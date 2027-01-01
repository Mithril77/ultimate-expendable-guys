extends Node
## Turns the local player's clicks and keys into requests to swap, pick up, drop, use and wear items.

const ThrowPreview := preload("res://core/match/throw_preview.gd")
const GIVE_UP_SECONDS := 5.0 ## How long the key has to be held.

@export var game: Match

## Action -> the attack that goes on for as long as it is held down, or null for throws and single shots.
var _repeating: Dictionary[StringName, AttackDef] = {}
var give_up_time := 0.0 ## Seconds the key has been held.
var _cooling_until: Dictionary[StringName, int] = {} ## Move -> milliseconds on the clock.
var _preview := ThrowPreview.new()
var _charging_since := -1 ## Milliseconds on the clock, or -1.
var _has_rung := false ## Whether they heard that the bow or slingshot is fully drawn.


func _ready() -> void:
	add_child(_preview)


func _process(delta: float) -> void:
	var id := multiplayer.get_unique_id()
	var captured := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	var can_act := game.state.can_act(id)
	var player := game.get_player(id)
	if player:
		var held := game.state.held_item(id) if can_act else null
		var scoping := captured and held != null and held.scope_fov > 0.0 and Input.is_action_pressed(&"alt_fire") and not player.is_knocked_out() and not player.is_inside()
		player.camera_rig.scope_fov = held.scope_fov if scoping else 0.0
		# Holding left click aims whatever has nothing else to do than be thrown. The slingshot is aimed by right click.
		var aiming := held != null and (held.is_only_thrown() and game.state.attack_of(id, true) != null and Input.is_action_pressed(&"fire") or held.is_slingshot and game.state.attack_of(id, false) != null and Input.is_action_pressed(&"alt_fire"))
		var zooming := captured and held != null and held.zoom_fov > 0.0 and Input.is_action_pressed(&"alt_fire") and not player.is_knocked_out() and not player.is_inside()
		player.camera_rig.zoom_fov = held.zoom_fov if zooming else 0.0
		if captured and aiming and not player.is_knocked_out() and not player.is_inside():
			_preview.draw(player, held)
		else:
			_preview.visible = false
		_follow_charge(id, player, captured and can_act)
	else:
		_preview.visible = false
		_charging_since = -1
	var holding := Input.is_action_pressed(&"give_up") and captured and can_act
	give_up_time = give_up_time + delta if holding else 0.0
	if give_up_time >= GIVE_UP_SECONDS:
		give_up_time = 0.0
		game.request_give_up()
	for action: StringName in _repeating.keys():
		if not Input.is_action_pressed(action) or not can_act:
			_repeating.erase(action)
		elif captured and _repeating[action] and game.state.attack_of(id, action == &"alt_fire") == _repeating[action]:
			_attack(id, action == &"alt_fire")


## Holding a click charges what can be, and letting go shoots it, or calls it off if that was too soon.
func _follow_charge(id: int, player: Player, can_act: bool) -> void:
	var attack := game.state.charge_of(id) if can_act and not player.is_knocked_out() and not player.is_inside() else null
	var is_heavy := attack != null and attack == game.state.attack_of(id, true)
	var is_holding := attack != null and Input.is_action_pressed(&"alt_fire" if is_heavy else &"fire")
	var now := Time.get_ticks_msec()
	if _charging_since < 0:
		if is_holding and not player.visual.is_attacking() and now >= _cooling_until.get(attack.move, 0) and (is_heavy or game.reload_left() <= 0.0):
			_charging_since = now
			_has_rung = false
			player.visual.charge(attack)
			game.request_charge(true)
		return
	var is_ready := attack != null and now - _charging_since >= attack.charge_seconds * 1000.0
	if is_holding:
		if is_ready and not _has_rung and not is_heavy:
			_has_rung = true
			Sfx.play_flat(&"longbow_ready")
		return
	_charging_since = -1
	player.visual.charge(null)
	if is_ready:
		_attack(id, is_heavy, true)
	else:
		game.request_charge(false)


## How far the local player has charged their attack, from 0 to 1.
func charge_share() -> float:
	var attack := game.state.charge_of(multiplayer.get_unique_id()) if _charging_since >= 0 else null
	return clampf((Time.get_ticks_msec() - _charging_since) / (attack.charge_seconds * 1000.0), 0.0, 1.0) if attack else 0.0


func _attack(id: int, heavy: bool, charged := false) -> void:
	var player := game.get_player(id)
	var attack := game.state.attack_of(id, heavy)
	var now := Time.get_ticks_msec()
	if attack == null or attack.charge_seconds > 0.0 and not charged or player.visual.is_attacking() or player.is_knocked_out() or now < _cooling_until.get(attack.move, 0):
		return
	var held := game.state.held_item(id)
	if not heavy and held != null and held.uses_ammo and game.reload_left() > 0.0:
		return
	_cooling_until[attack.move] = now + roundi(attack.cooldown * 1000.0)
	player.visual.attack(heavy)
	game.request_attack(heavy, player.camera_rig.aside(), player.camera_rig.is_scoped() or player.camera_rig.zoom_fov > 0.0)


func _unhandled_input(event: InputEvent) -> void:
	var id := multiplayer.get_unique_id()
	if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED or not game.state.can_act(id):
		return
	var held := game.state.held_item(id)
	for action: StringName in [&"fire", &"alt_fire"]:
		if event.is_action_pressed(action):
			var repeats := held == null or not held.is_thrown() and (held.full_auto or not held.shoots()) and held.drinks.is_empty()
			_repeating[action] = game.state.attack_of(id, action == &"alt_fire") if repeats else null
	var visual := game.get_player(id).visual
	if visual.is_attacking() or game.get_player(id).is_knocked_out() or game.get_player(id).is_inside():
		return
	if held and held.is_hat and event.is_action_pressed(&"fire"):
		game.request_wear()
	elif held and held.is_skateboard and event.is_action_pressed(&"alt_fire"):
		game.request_skate()
	elif event.is_action_pressed(&"fire") or event.is_action_pressed(&"alt_fire"):
		_attack(id, event.is_action_pressed(&"alt_fire"))
	elif event.is_action_pressed(&"swap_item"): # The mouse wheel.
		var step := -1 if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_WHEEL_UP else 1
		game.request_swap(posmod(game.state.players[id].active + step, game.state.players[id].slots.size()))
	elif event.is_action_pressed(&"pick_up"):
		game.request_pick_up()
	elif event.is_action_pressed(&"drop_item") or (event.is_action_pressed(&"descend") and game.state.is_riding(id)):
		game.request_drop()
	elif event.is_action_pressed(&"reload") and game.state.can_reload(id):
		game.request_reload()
	else:
		for i: int in game.state.players[id].slots.size():
			if event.is_action_pressed("slot_%d" % (i + 1)):
				game.request_swap(i)
