class_name PigModel
extends Node3D
## Root script for the pig's scene: moves its legs, changes its eyes, and oinks. Only for show.

enum Mood { AWAKE, OUT, DEAD }

const STRIDE := 9.0 ## Radians of leg swing per metre.
const KICKING := 16.0 ## And per second, in someone's arms.
const SWING := 0.6

@export var skins: Array[Material] = [] ## By mood. Only the eyes differ.

var mood := Mood.AWAKE
var held := false

var _stars: StarRing
var _phase := 0.0
var _speed := 0.0
var _was_at := Vector3.INF
var _next_oink := randf_range(1.0, 7.0)


## `pig` is {health, out}, plus `burned` if fire killed it, as in MatchState.
static func mood_of(pig: Dictionary) -> Mood:
	return Mood.DEAD if pig.health <= 0 else Mood.OUT if pig.out > 0.0 else Mood.AWAKE


func show_pig(pig: Dictionary) -> void:
	mood = mood_of(pig)
	$Body.set_surface_override_material(0, skins[mood])
	if pig.has("burned"):
		Burn.blacken(self)
		var smoke := Burn.plume()
		smoke.position = $Body.position
		add_child(smoke)
	if mood == Mood.OUT and _stars == null:
		_stars = StarRing.new()
		_stars.head = $Head
		add_child(_stars)
	elif mood != Mood.OUT and _stars:
		_stars.queue_free()
		_stars = null


func _process(delta: float) -> void:
	var step := (global_position - _was_at) * Vector3(1, 0, 1) if _was_at.is_finite() else Vector3.ZERO
	_was_at = global_position
	_speed = lerpf(_speed, step.length() / maxf(delta, 0.001), 1.0 - exp(-10.0 * delta))
	_phase += delta * (KICKING if held else _speed * STRIDE)
	var swing := SWING * (1.0 if held else clampf(_speed, 0.0, 1.0))
	for i in 4:
		var leg: Node3D = $Legs.get_child(i)
		var limp := 0.5 if i < 2 else -0.5 # Front ones forwards, back ones backwards.
		var goal := sin(_phase + PI * float(i == 0 or i == 3)) * swing if mood == Mood.AWAKE else limp
		leg.rotation.x = lerpf(leg.rotation.x, goal, 1.0 - exp(-20.0 * delta))
	_next_oink -= delta
	if _next_oink <= 0.0:
		_next_oink = randf_range(3.0, 9.0)
		if mood == Mood.AWAKE:
			Sfx.play(&"pig_oink", global_position)
