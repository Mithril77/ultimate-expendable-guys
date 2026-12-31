extends MeshInstance3D
## The hood of the oversized hoodie, for either body. No headgear shows with it, and long hair comes out in front instead of hanging down
## the back. Only for looks: it goes by whatever else is on the same body.

## Where the top of the lock on the right comes out, beside the cheek, in metres on the body.
@export var lock := Vector3(0.082, 1.625, -0.054)
@export var lock_limits := Vector2(-80, -23) ## Degrees, away from the chest and towards it.
@export var lock_end_limits := Vector2(-88, -8)

var _body: Skeleton3D
var _locks: BoneAttachment3D
var _locks_of: Node3D ## The hair that they were copied from.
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
	var stand_in: Node3D ## The thin hair that shows under a helmet instead.
	var beard: Node3D
	var hat: Node3D
	var hat_def: CosmeticDef
	for holder in _body.get_children():
		if not holder is BoneAttachment3D or holder == _locks or holder.is_queued_for_deletion() or holder.get_child_count() == 0:
			continue
		var model := holder.get_child(0) as Node3D
		var def := _def_of(model)
		if def == null:
			continue
		if def.slot == &"hat":
			hat = model
			hat_def = def
		elif def.slot == &"beard":
			beard = model
		elif hair == null:
			hair = model
		else: # It is always put on after the hair itself.
			stand_in = model
	var fit := hat_def.hair_fit if hat_def and not worn else CosmeticDef.HairFit.LOOSE
	if hat:
		(hat.get_parent() as Node3D).visible = not worn
	if beard:
		(beard.get_parent() as Node3D).visible = worn or hat_def == null or not hat_def.hides_beard
	if stand_in:
		(stand_in.get_parent() as Node3D).visible = not worn
	if hair:
		var flows := CosmeticDef._set_shape(hair, &"in_hood", worn) # His long hair has a shape of its own for this.
		var is_thick := CosmeticDef.fit_together(hair, null, CosmeticDef.HairFit.SQUEEZED if worn and not flows else fit)
		(hair.get_parent() as Node3D).visible = not is_thick or fit != CosmeticDef.HairFit.BUZZED
		for strand: Node3D in _strands(hair):
			strand.visible = not worn
	if _locks and (not worn or _locks_of != hair):
		_locks.queue_free()
		_locks = null
	if worn and hair and _locks == null:
		_pull_forward(hair)


static func _def_of(model: Node3D) -> CosmeticDef:
	if model == null or model.scene_file_path == "":
		return null
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.scene and def.slot in [&"hat", &"hair", &"beard"] and def.scene.resource_path == model.scene_file_path:
			return def
	return null


## The parts that swing from the hairstyle itself, not from one another.
static func _strands(hair: Node3D) -> Array[Node]:
	return hair.find_children("*", "Dangle").filter(func(part: Node) -> bool: return not part.get_parent() is Dangle)


## Copies the outer strands from her back to her front, turned round, so that this works for any long hair in any colour.
func _pull_forward(hair: Node3D) -> void:
	_locks_of = hair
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
		pivot.transform = to_head * Transform3D(round, lock * Vector3(from[1], 1, 1) - top)
		copy.transform = Transform3D.IDENTITY
		copy.visible = true
		var parts: Array[Node] = copy.find_children("*", "Dangle", true, false)
		for part: Dangle in [copy] + parts:
			part.worn = true
			part.worn_limits = lock_limits if part == copy else lock_end_limits
		pivot.add_child(copy)
		_locks.add_child(pivot)
