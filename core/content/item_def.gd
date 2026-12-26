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
## Worn on the head as the cosmetic with the same id. `light` is how it is thrown. When
## nobody has it, it tumbles around as a LooseItem.
@export var is_hat := false
## What a hat sounds like when it lands: wood, metal or cloth.
@export var sound_material := &"wood"
## A chest, carried in both hands by someone who can't attack meanwhile. Whoever brings it to the
## finish keeps it, to open in the menu. Its scene stands on its origin. Once moved, it is a LooseItem.
@export var is_loot := false
## Stands for whoever a player has over their shoulder, so that bodies follow the same rules as chests. No scene.
@export var is_body := false

@export var light: AttackDef ## Left click.
@export var heavy: AttackDef ## Right click. None for hats, which are put on instead, and for chests and bodies.

## Folder name, filled in by Registry.
var id := &""


func attack(is_heavy: bool) -> AttackDef:
	return heavy if is_heavy else light


## Whether left click throws it.
func is_thrown() -> bool:
	return is_hat or is_loot or is_body


## A model of this lying flat, or standing if it is a chest, with its middle on `at`.
func lay_out(at: Vector3, yaw: float) -> Node3D:
	var model: Node3D = scene.instantiate()
	if is_loot: # Standing up, square with the prop it comes on.
		model.transform = Transform3D(Basis(Vector3.UP, yaw + PI / 4.0), at)
		return model
	var box: AABB = (model.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).get_aabb()
	var lying := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI / 2.0)
	model.transform = Transform3D(lying, at + Vector3.UP * box.size.x / 2.0 - lying * box.get_center())
	return model
