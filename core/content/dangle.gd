class_name Dangle
extends Node3D
## Swings from its origin like a pendulum, forward and back and, if allowed, sideways. Only for looks: every computer
## works it out for itself, and nothing in the match may depend on it.

const LENGTH := 0.15
const TELEPORT := 1.0 ## Metres in one frame that are no real movement.
## Her back at rest, from the nape down: how far behind her middle, and how high.
const BACK: Array[Vector2] = [Vector2(0.076, 1.47), Vector2(0.09, 1.44), Vector2(0.107, 1.41), Vector2(0.112, 1.38),
	Vector2(0.112, 1.35), Vector2(0.11, 1.31), Vector2(0.105, 1.27), Vector2(0.095, 1.22), Vector2(0.085, 1.16), Vector2(0.08, 1.1)]
const FALL_IN := 35.0 ## Degrees past hanging along her back that the ends may swing, until they touch it.
const PAST := 0.035 ## Metres behind her back where a lock that comes over her shoulders turns down.
const SHORTEST := 0.55
const BEHIND := -30.0 ## What may swing further back than this hangs down the back. The rest hangs in front.

@export var limits := Vector2(-80, 80) ## Degrees back and forward.
@export var worn_limits := Vector2(-8, 25) ## The same while it is worn, to keep out of the body.
@export var side_limits := Vector2.ZERO ## Degrees left and right.
@export var drag := 3.0
@export var wind := 0.0 ## How hard the air pushes it back as it moves. For cloth.
@export var gap := 0.02 ## The most room it keeps off her back. Less than its thickness, so that it lies on her rather than over her.
@export var clear_of := &"" ## A bone. The worn limits then count from where this bone hangs, not from the hinge: long hair stays off the chest's back however the head turns.

var worn := false
var held := false ## Stays as it was made. For hair that a hat presses down.

var _angle := 0.0
var _side := 0.0
var _tip := Vector3.INF
var _last_tip := Vector3.INF
var _last_hinge := Vector3.INF

var _body: Skeleton3D
var _bone: BoneAttachment3D ## Follows clear_of as it is drawn. The skeleton itself only tells how it was before the aim bent it.
var _bone_rest := Transform3D.IDENTITY
var _gaps: Array[float] = [] ## How far this hangs from each spot of BACK at rest.
var _length := 0.0 ## Down to the tip of the last part.
var _own_length := 0.0
var _squash := 1.0 ## How much of its length shows while it comes over her shoulders, so that it turns down right behind them.

@onready var _rest := transform


func _ready() -> void:
	var above := get_parent()
	while clear_of and above and _body == null:
		_body = above as Skeleton3D
		above = above.get_parent()
	if _body == null:
		return
	_bone_rest = _body.get_bone_global_rest(_body.find_bone(clear_of))
	var mesh := self as Node3D as MeshInstance3D
	if mesh == null or worn_limits.x > BEHIND:
		return
	_length = -mesh.get_aabb().position.y
	_own_length = _length
	for part: Dangle in find_children("*", "Dangle", false):
		_length += part._length # So that the next part down starts clear of her too.
	var made := transform
	above = get_parent()
	while above is not BoneAttachment3D:
		if above == _body:
			return
		made = (above as Node3D).transform * made
		above = above.get_parent()
	made = _body.get_bone_global_rest(_body.find_bone((above as BoneAttachment3D).bone_name)) * made
	for spot in BACK:
		_gaps.append(minf(gap, -(made.affine_inverse() * Vector3(made.origin.x, spot.y, spot.x)).z))


func _process(delta: float) -> void:
	var rest := _rest
	var above := get_parent() as Node3D as Dangle
	if above:
		rest.basis = Basis.from_scale(Vector3(1, 1 / above._squash, 1)) * rest.basis
	var hinge := (get_parent() as Node3D).global_transform * rest
	if held:
		transform = _rest
		_squash = 1.0
		_tip = Vector3.INF
		return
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
	if worn and _body:
		if _bone == null:
			_bone = _follow()
		var body := _bone.global_transform * _bone_rest.affine_inverse()
		between += Vector2.ONE * rad_to_deg(_lean(hinge, body))
		var off_back := rad_to_deg(_off_back(hinge, body))
		if get_parent() is Dangle and off_back < 180.0: # The ends fall back in against her.
			between.y = maxf(between.y, minf(off_back, between.y + FALL_IN))
		between.y = minf(between.y, off_back + worn_limits.y)
		between.x = minf(between.x, between.y)
	_angle = clampf(_angle + angle_difference(_angle, atan2(-pull.z, -pull.y)), deg_to_rad(between.x), deg_to_rad(between.y))
	_side = clampf(atan2(pull.x, Vector2(pull.y, pull.z).length()), deg_to_rad(side_limits.x), deg_to_rad(side_limits.y))
	var swing := Basis(Vector3.RIGHT, _angle) * Basis(Vector3.BACK, _side)
	_tip = hinge * (swing * Vector3.DOWN * LENGTH)
	_squash = _reach(hinge, swing) if worn and _bone and _length > _own_length else 1.0
	transform = rest * Transform3D(swing * Basis.from_scale(Vector3(1, _squash, 1)))


## What follows the bone, shared by everything that hangs off this body.
func _follow() -> BoneAttachment3D:
	var title := "ClearOf_" + clear_of
	var bone := _body.get_node_or_null(title) as BoneAttachment3D
	if bone == null:
		bone = BoneAttachment3D.new()
		bone.name = title
		bone.bone_name = clear_of
		_body.add_child(bone)
	return bone


## How far the body leans forward, in radians, as seen from the hinge.
func _lean(hinge: Transform3D, body: Transform3D) -> float:
	var down := hinge.basis.inverse() * (body.basis * Vector3.DOWN)
	return atan2(-down.z, -down.y)


## The furthest forward this can hang, in radians, and still lie on her back instead of in it. The hinge itself
## comes forward over her shoulders when she looks down.
func _off_back(hinge: Transform3D, body: Transform3D) -> float:
	var furthest := INF
	var from := body.affine_inverse() * hinge.origin
	for i in _gaps.size():
		if BACK[i].y > from.y:
			continue
		var spot := hinge.affine_inverse() * (body * Vector3(from.x, BACK[i].y, BACK[i].x))
		var away := Vector2(spot.y, spot.z).length()
		var room := minf(_gaps[i], maxf(from.z - BACK[i].x, away * 0.5)) # Spots right at the hinge would fling it out otherwise.
		if away < _length:
			furthest = minf(furthest, atan2(-spot.z, -spot.y) - asin(clampf(room / away, -1.0, 1.0)))
	return furthest


## The share of its length that takes it just behind her back, if it hangs from over her shoulders.
func _reach(hinge: Transform3D, swing: Basis) -> float:
	var body := (_bone.global_transform * _bone_rest.affine_inverse()).affine_inverse()
	var from := (body * hinge.origin).z
	var along := (body.basis * hinge.basis * swing * Vector3.DOWN).z
	if along < 0.01:
		return 1.0
	var share := clampf((BACK[3].x + PAST - from) / along / _own_length, SHORTEST, 1.0)
	return lerpf(1.0, share, smoothstep(0.09, 0.04, from))
