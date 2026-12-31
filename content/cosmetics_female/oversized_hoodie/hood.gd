extends MeshInstance3D
## The hood of the oversized hoodie, for either body. It sits close over hair, gets wider over a helmet, and lies down behind the neck under
## a hat that it can't go over. While it is up, long hair comes out in front instead of hanging down the back.
## Only for looks: it goes by whatever else is on the same body.

enum Shape { HOOD_UP, OVER_HAT, HOOD_DOWN }

## Half the width, the height and how far back a hat may reach inside of each, in metres on the body.
@export var on_female := true
@export var hair_room := Vector3(0.105, 1.70, 0.19)
@export var hat_room := Vector3(0.145, 1.745, 0.28)
@export var rim := -0.02 ## Whatever is in front of this sticks out of the hood anyway.
## Where the top of the lock on the right comes out: beside the cheek, or from under a helmet.
@export var lock := Vector3(0.082, 1.625, -0.054)
@export var lock_under_hat := Vector3(0.078, 1.480, -0.068)
@export var lock_limits := Vector2(-80, -23) ## Degrees, away from the chest and towards it.
@export var lock_end_limits := Vector2(-88, -8)

var _shapes: Dictionary[String, Shape] = {} ## By the hat's scene.

var _body: Skeleton3D
var _locks: BoneAttachment3D
var _locks_of: Node3D ## The hair that they were copied from.
var _locks_under: Node3D ## And the hat they were made for.
var _waiting := false


func _enter_tree() -> void:
	_body = get_parent() as Skeleton3D
	if _body:
		_body.child_entered_tree.connect(_on_changed)
		_body.child_exiting_tree.connect(_on_changed)
		_on_changed(self)


func _exit_tree() -> void:
	if _body == null:
		return
	_body.child_entered_tree.disconnect(_on_changed)
	_body.child_exiting_tree.disconnect(_on_changed)
	_fit(false)
	_body = null


## Anything put on or taken off sets the hair's shape again, so this has to come after it.
func _on_changed(part: Node) -> void:
	if part != _locks and not _waiting:
		_waiting = true
		_refresh.call_deferred()


func _refresh() -> void:
	_waiting = false
	if _body:
		_fit(true)


func _fit(worn: bool) -> void:
	var hair: Node3D
	var hat: Node3D
	var fit := CosmeticDef.HairFit.LOOSE
	for holder in _body.get_children():
		if not holder is BoneAttachment3D or holder == _locks or holder.is_queued_for_deletion() or holder.get_child_count() == 0:
			continue
		var model := holder.get_child(0) as Node3D
		var def := _def_of(model)
		if def and def.slot == &"hat":
			hat = model
			fit = def.hair_fit
		elif def and def.slot == &"hair" and (hair == null or not def.on_skin): # Not the stand-in under a helmet.
			hair = model
	var shape := _shape_for(hat) if hat else Shape.HOOD_UP
	for i in Shape.size():
		set_blend_shape_value(i, 1.0 if i == shape else 0.0)
	var up := worn and shape != Shape.HOOD_DOWN
	if hair:
		var flows := CosmeticDef._set_shape(hair, &"in_hood", up) # His long hair has a shape of its own for this.
		CosmeticDef.fit_together(hair, null, CosmeticDef.HairFit.LOOSE if up and flows else CosmeticDef.HairFit.SQUEEZED if up else fit)
		for strand: Node3D in _strands(hair):
			strand.visible = not up
	if _locks and (not up or _locks_of != hair or _locks_under != hat):
		_locks.queue_free()
		_locks = null
	if up and hair and _locks == null:
		_pull_forward(hair, hat, shape)


static func _def_of(model: Node3D) -> CosmeticDef:
	if model == null or model.scene_file_path == "":
		return null
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.scene and def.slot in [&"hat", &"hair"] and def.scene.resource_path == model.scene_file_path:
			return def
	return null


## The parts that swing from the hairstyle itself, not from one another.
static func _strands(hair: Node3D) -> Array[Node]:
	return hair.find_children("*", "Dangle").filter(func(part: Node) -> bool: return not part.get_parent() is Dangle)


func _shape_for(hat: Node3D) -> Shape:
	if _shapes.has(hat.scene_file_path):
		return _shapes[hat.scene_file_path]
	var shape := Shape.HOOD_UP
	for part: MeshInstance3D in hat.find_children("*", "MeshInstance3D"):
		if part as Node3D is Dangle:
			continue # Hangs inside.
		var place := Transform3D.IDENTITY
		var node: Node = part
		while node != hat and node is Node3D:
			place = (node as Node3D).transform * place
			node = node.get_parent()
		place = (CosmeticDef.TO_HER_HEAD if on_female else Transform3D.IDENTITY) * place
		for surface in part.mesh.get_surface_count():
			for point: Vector3 in part.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				var at := place * point
				if at.z < rim:
					continue
				if absf(at.x) > hat_room.x or at.y > hat_room.y or at.z > hat_room.z:
					_shapes[hat.scene_file_path] = Shape.HOOD_DOWN
					return Shape.HOOD_DOWN
				if absf(at.x) > hair_room.x or at.y > hair_room.y or at.z > hair_room.z:
					shape = Shape.OVER_HAT
	_shapes[hat.scene_file_path] = shape
	return shape


## Copies the outer strands from her back to her front, turned round, so that this works for any long hair in any colour.
func _pull_forward(hair: Node3D, hat: Node3D, shape: Shape) -> void:
	_locks_of = hair
	_locks_under = hat
	var from_where := lock_under_hat if shape == Shape.OVER_HAT else lock
	_locks = BoneAttachment3D.new()
	_body.add_child(_locks)
	_locks.bone_name = &"head"
	var to_head := _body.get_bone_global_rest(_body.find_bone(&"head")).affine_inverse()
	# Turned round, the left one curls the way the right one should. A ponytail comes out on one side.
	for from: Array in [["curl_2_l", 1.0], ["curl_2_r", -1.0]] if hair.find_child("curl_2_l") else [["curl", 1.0]]:
		var strand := hair.find_child(from[0]) as Node3D as MeshInstance3D
		if strand == null:
			continue
		var copy := strand.duplicate() as Node3D
		var box := strand.mesh.get_aabb()
		var round := Basis(Vector3.UP, PI)
		var top := round * Vector3(box.get_center().x, box.end.y, box.get_center().z)
		# Short straight ones have to reach the chest, and longer ones start higher up here.
		var longer := 1.7 if copy.find_children("*", "Dangle", true, false).is_empty() else 1.2
		round = round.scaled(Vector3(1, longer, 1))
		top.y *= longer
		var pivot := Node3D.new()
		pivot.transform = to_head * Transform3D(round, from_where * Vector3(from[1], 1, 1) - top)
		copy.transform = Transform3D.IDENTITY
		copy.visible = true
		var parts: Array[Node] = copy.find_children("*", "Dangle", true, false)
		for part: Dangle in [copy] + parts:
			part.worn = true
			part.worn_limits = lock_limits if part == copy else lock_end_limits
		pivot.add_child(copy)
		_locks.add_child(pivot)
