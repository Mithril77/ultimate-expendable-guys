class_name ItemDef
extends Resource
## Something players carry in one of their two slots. Lives at content/items/<id>/def.tres
##
## The scene's origin is where the hand grips it, and the item points up +Y.

@export var display_name := ""
@export var scene: PackedScene
@export var icon: Texture2D
## Too big otherwise: swapping away from it drops it.
@export var fits_on_back := true

@export var light: AttackDef ## Left click.
@export var heavy: AttackDef ## Right click.

## Folder name, filled in by Registry.
var id := &""


func attack(is_heavy: bool) -> AttackDef:
	return heavy if is_heavy else light


## A model of this lying flat, with its middle on `at`.
func lay_out(at: Vector3, yaw: float) -> Node3D:
	var model: Node3D = scene.instantiate()
	var box: AABB = (model.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).get_aabb()
	var lying := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI / 2.0)
	model.transform = Transform3D(lying, at + Vector3.UP * box.size.x / 2.0 - lying * box.get_center())
	return model
