class_name Dangle
extends Node3D
## Swings from its origin like a pendulum, forward and back and, if allowed, sideways. Only for looks: every computer
## works it out for itself, and nothing in the match may depend on it.

const LENGTH := 0.15
const TELEPORT := 1.0 ## Metres in one frame that are no real movement.

@export var limits := Vector2(-80, 80) ## Degrees back and forward.
@export var worn_limits := Vector2(-8, 25) ## The same while it is worn, to keep out of the body.
@export var side_limits := Vector2.ZERO ## Degrees left and right.
@export var drag := 3.0
@export var wind := 0.0 ## How hard the air pushes it back as it moves. For cloth.

var worn := false

var _angle := 0.0
var _side := 0.0
var _tip := Vector3.INF
var _last_tip := Vector3.INF
var _last_hinge := Vector3.INF

@onready var _rest := transform


func _process(delta: float) -> void:
	var hinge := (get_parent() as Node3D).global_transform * _rest
	if _tip.distance_to(hinge.origin) > TELEPORT:
		_tip = hinge * (Vector3.DOWN * LENGTH)
		_last_tip = _tip
		_last_hinge = hinge.origin
	var carried := hinge.origin - _last_hinge
	var next := _tip + carried + (_tip - _last_tip - carried) * exp(-drag * delta) + Vector3.DOWN * 9.8 * delta * delta - carried * wind * delta
	_last_tip = _tip
	_last_hinge = hinge.origin
	var pull := hinge.affine_inverse() * next
	var between := worn_limits if worn else limits
	_angle = clampf(_angle + angle_difference(_angle, atan2(-pull.z, -pull.y)), deg_to_rad(between.x), deg_to_rad(between.y))
	_side = clampf(atan2(pull.x, Vector2(pull.y, pull.z).length()), deg_to_rad(side_limits.x), deg_to_rad(side_limits.y))
	var swing := Basis(Vector3.RIGHT, _angle) * Basis(Vector3.BACK, _side)
	_tip = hinge * (swing * Vector3.DOWN * LENGTH)
	transform = _rest * Transform3D(swing)
