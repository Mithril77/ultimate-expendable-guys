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
## Worn on the head as the cosmetic with the same id, and thrown instead of swung. When
## nobody has it, it tumbles around as a LooseHat.
@export var is_hat := false

@export_group("Swing")
@export var damage := 35
## How far it hits, in metres between the middles of both players.
@export var reach := 2.4
## The whole arc, centred on where the player faces.
@export var arc_degrees := 120.0
## Seconds into the swing when it hits.
@export var hit_delay := 0.18
## Seconds before the next swing or swap.
@export var swing_time := 0.6
## How hard it throws the body of someone it kills.
@export var push := 7.0

const MAX_HEIGHT_GAP := 1.5

## Folder name, filled in by Registry.
var id := &""


## Whether a swing from `from` catches someone whose feet are at `target`.
func reaches(from: Transform3D, target: Vector3) -> bool:
	var gap := target - from.origin
	if absf(gap.y) > MAX_HEIGHT_GAP:
		return false
	gap.y = 0.0
	return gap.length() <= reach and (-from.basis.z).angle_to(gap) <= deg_to_rad(arc_degrees / 2.0)


## A model of this lying flat, with its middle on `at`.
func lay_out(at: Vector3, yaw: float) -> Node3D:
	var model: Node3D = scene.instantiate()
	var box: AABB = (model.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).get_aabb()
	var lying := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI / 2.0)
	model.transform = Transform3D(lying, at + Vector3.UP * box.size.x / 2.0 - lying * box.get_center())
	return model
