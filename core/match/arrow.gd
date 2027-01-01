class_name Arrow
extends Node3D
## An arrow or a puck in flight, dead straight, or a dart or stone, which falls a little. All but stones and pucks stick in what they hit. Every machine flies its own, but only the server's hurts anything.
## Its origin is its tip, and it flies towards -Z.

const MODEL := preload("res://content/props/autocrossbow/arrow.tscn")
const SPEED := 60.0
const LIFETIME := 4.0
const STUCK_TIME := 1.0 ## How long it stays in whatever it hit, if a prop shot it. A player's stays for the round.

const PUCK := &"hockey_launcher" ## The kind of shot that is a puck.
const PUCK_MODEL := preload("res://content/props/hockey_launcher/puck.tscn")
const PUCK_HIT := preload("res://content/props/hockey_launcher/puck.tres")
const PUCK_SPEED := 90.0
const SMALL_PUCK := 0.6 ## How big a hockey stick's puck is next to the launcher's.

const DART_SPEED := 22.0
const BOW_SPEED := 90.0
const BOW_FALL := 6.0
const SLINGSHOT_SPEED := 48.0
const BULLET_SPEED := 180.0
const BULLET_MUZZLE_AHEAD := 0.65 ## How far ahead of the eye plane a hand-fired bullet tracer starts.
const BULLET_STREAK_LENGTH := 0.9 ## Matches the Streak cylinder height in bullet.tscn.
const DART_FALL := 9.8
const ARROW_DEPTH := 0.08 ## How far past the middle of a bone an arrow's gets.
const SKIN := 0.05 ## How far from the middle of a bone the tip of a dart stops.

var by := 0
var by_hand := false
var jumping_no_scope := false ## Only on the server: from a scoped rifle, by someone in the air who wasn't looking through the scope.
var dart: ItemDef ## Or a slingshot, longbow or gun, whose shots fly the same way. Null for arrows and pucks.
var is_puck := false
var attack: AttackDef
var _game: Match
var _velocity := Vector3.ZERO
var _origin := Vector3.ZERO
var _model: Node3D
var _streak: Node3D
## What it is stuck in, the bone if that is a player, and where in there.
var _holder: Node3D
var _bone := -1
var _place := Transform3D.IDENTITY
var _left := LIFETIME
var _is_stuck := false


static func create(game: Match, from: Transform3D, shot_by: int, shot_by_hand: bool, kind := &"") -> Arrow:
	var arrow := Arrow.new()
	arrow.dart = Registry.items.get(kind)
	arrow.is_puck = kind == PUCK
	arrow.attack = PUCK_HIT if arrow.is_puck else arrow.dart.attack(arrow.dart.is_dart) if arrow.dart else Registry.items[&"crossbow"].light if shot_by_hand else Match.ARROW_HIT
	arrow._model = PUCK_MODEL.instantiate() if arrow.is_puck else arrow.dart.dart_model() if arrow.dart and not arrow.dart.is_bow else MODEL.instantiate()
	if arrow.is_puck and shot_by_hand:
		arrow._model.scale = Vector3.ONE * SMALL_PUCK
	arrow.add_child(arrow._model)
	var speed := BULLET_SPEED if arrow.dart and arrow.dart.bullet else SLINGSHOT_SPEED if arrow.dart and arrow.dart.stone else BOW_SPEED if arrow.dart and arrow.dart.is_bow else DART_SPEED if arrow.dart else PUCK_SPEED if arrow.is_puck else SPEED
	arrow._velocity = -from.basis.z * speed
	arrow._origin = from.origin
	arrow.transform = from
	arrow.by = shot_by
	arrow.by_hand = shot_by_hand
	arrow._game = game
	if arrow.dart and arrow.dart.bullet:
		arrow._streak = arrow._model.get_node_or_null(^"Streak")
		arrow._update_tracer()
	return arrow


func _ready() -> void:
	if not by_hand: # Whoever shot it makes the sound, without waiting for the server.
		Sfx.play(&"puck" if is_puck else &"arrow", position)
	elif dart and dart.stone: # Slingshot snaps when the stone leaves, not on click.
		Sfx.play(&"slingshot", position)


## Every machine does this for itself, so it follows what it is stuck in wherever that is here.
func _process(_delta: float) -> void:
	if not _is_stuck:
		return
	if not is_instance_valid(_holder) or not _holder.is_inside_tree():
		queue_free()
	elif _bone >= 0:
		global_transform = (_holder as Player).bones().get(_bone, _holder.global_transform) * _place
		visible = _holder.is_seen()
	else:
		global_transform = _holder.global_transform * _place


## Leaves it in a player or an animal, with its tip about at `spot`.
func stick_in(struck: Node3D, spot: Vector3) -> void:
	var inside := struck.global_transform
	if struck is Player:
		var nearest := INF
		var bones: Dictionary[int, Transform3D] = struck.bones()
		for bone in bones:
			var along := bones[bone].basis.y.normalized()
			var on_bone := bones[bone].origin + along * clampf((spot - bones[bone].origin).dot(along), 0.05, 0.3)
			if on_bone.distance_to(spot) < nearest:
				nearest = on_bone.distance_to(spot)
				_bone = bone
				inside = bones[bone]
				global_position = on_bone + global_basis.z.normalized() * (SKIN if dart and not dart.is_bow else -ARROW_DEPTH)
	else:
		global_position = spot
	_stay_in(struck, inside)


func _stay_in(holder: Node3D, inside: Transform3D) -> void:
	if is_puck or dart and (dart.stone or dart.bullet):
		queue_free()
		return
	_is_stuck = true
	_left = INF if by_hand else STUCK_TIME # Until the round is over.
	_holder = holder
	_place = inside.affine_inverse() * global_transform


func _physics_process(delta: float) -> void:
	_left -= delta
	if _left <= 0.0 or _game.state.phase != MatchState.Phase.FIGHT:
		queue_free()
	if _is_stuck or is_queued_for_deletion():
		return
	var from := position
	if dart and not dart.bullet:
		_velocity += Vector3.DOWN * (BOW_FALL if dart.is_bow else DART_FALL) * delta
		if absf(_velocity.normalized().y) < 0.999:
			basis = Basis.looking_at(_velocity)
	var to := from + _velocity * delta
	var is_spent := dart != null and dart.shot_range > 0.0 and _origin.distance_to(to) >= dart.shot_range
	if is_spent:
		to = _origin + _velocity.normalized() * dart.shot_range
	var hit := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, Player.SOLID_MASK))
	if not hit.is_empty():
		to = hit.position
	position = to
	if dart and dart.bullet:
		_update_tracer()
	if multiplayer.is_server() and _game.hit_with_arrow(self, from, to):
		return
	if not hit.is_empty() and hit.collider.get_parent().is_in_group(&"swallows"):
		if multiplayer.is_server():
			hit.collider.get_parent().take_arrow(by, dart.id if dart else PUCK if is_puck else &"")
		queue_free()
	elif not hit.is_empty():
		_stay_in(hit.collider, hit.collider.global_transform)
		Sfx.play(land_sound(), position)
		if multiplayer.is_server():
			_game.hit_prop_with_arrow(hit.collider, prop_damage(), by)
	elif is_spent:
		queue_free()


## The item or prop that it came from.
func cause() -> StringName:
	return dart.id if dart else (&"hockey_stick" if by_hand else PUCK) if is_puck else &"crossbow" if by_hand else &"autocrossbow"


## What it does to pieces and to items that can break.
func prop_damage() -> int:
	return attack.damage if dart or is_puck else Match.ARROW_PROP_DAMAGE


func land_sound() -> StringName:
	return &"puck_land" if is_puck else &"bullet_land" if dart and dart.bullet else &"slingshot_land" if dart and dart.stone else &"arrow_land"


func _update_tracer() -> void:
	var start := BULLET_MUZZLE_AHEAD if by_hand else 0.0
	var ahead := _origin.distance_to(position) - start
	_model.visible = ahead > 0.0
	if _streak and ahead > 0.0:
		var share := clampf(ahead / BULLET_STREAK_LENGTH, 0.0, 1.0)
		_streak.scale.y = share
		_streak.position.z = BULLET_STREAK_LENGTH * 0.5 * share
