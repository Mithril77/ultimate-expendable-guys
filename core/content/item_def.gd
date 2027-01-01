class_name ItemDef
extends Resource
## Something players carry in one of their slots. Lives at content/items/<id>/def.tres
##
## The scene's origin is where the hand grips it, and the item points up +Y.

@export var display_name := ""
@export var scene: PackedScene:
	get:
		if scene == null and places != &"": # Not before somebody has one.
			scene = PropModel.miniature(Registry.props[places])
		return scene
@export var icon: Texture2D
## Too big otherwise: swapping away from it drops it.
@export var fits_on_back := true
## Worn on the head as the cosmetic with the same id. `light` is how it is thrown.
@export var is_hat := false
## What a hat sounds like when it lands: wood, metal or cloth.
@export var sound_material := &"wood"
## Carried in both hands by someone who can't attack meanwhile. Its scene stands on its origin. Once moved, it is a LooseItem.
@export var in_arms := false
## A chest. Whoever brings it to the finish keeps it, to open in the menu.
@export var is_loot := false
## A potion: left click drinks it, which uses it up and gives one of these at random, from content/statuses.
## Right click throws it, and where it breaks it gives that to everyone in the splash.
@export var drinks: Array[StringName] = []
@export var liquid := Color.WHITE ## The colour of a potion's splash.
## Relative chance of each PropDef.Rarity coming out of a chest, common first.
@export var loot_chances: Array[float] = [70.0, 30.0, 0.0, 0.0]
## If set, this is a bomb that goes off this long after it is first picked up. Its scene uses bomb_fuse.gd.
@export var fuse_seconds := 0.0
## Thrown with one hand, which is what lights its fuse. Its scene uses bomb_fuse.gd too.
@export var is_grenade := false
@export var blast: BlastDef ## For bombs, grenades and C4.
@export var releases := &"" ## An enemy from content/items that jumps out of that blast.
## If above 0, an uncarried item can take damage and break when it hits 0; with `blast`, it explodes.
@export var health := 0
## C4: right click throws its brick, which sticks to what it hits, and leaves this item in hand. Left click blows it up, thrown or not.
@export var trigger := &""
## What is left of C4 in the hand. In MatchState its `fired` is the uid of the brick it sets off.
@export var is_trigger := false
## Stands for whoever a player has over their shoulder, so that bodies follow the same rules as chests. No scene.
@export var is_body := false

## If above 0 this is an animal with that much health: awake, it wanders around by itself. Its scene uses pig_model.gd.
@export var animal_health := 0
## The Princess: an animal that stands, keeps away from danger and hardly wanders, and goes over the shoulder like a body.
## Once someone brings her to the finish alive, her prop is empty for good. Its scene uses princess_model.gd.
@export var is_person := false
## A rideable animal: pressing E while awake mounts it for speed and jump height; crouch dismounts. Knocked out or dead, it is carried like a pig and drops when it wakes up.
@export var is_mount := false
## If set, this animal hunts players and friendly animals, and can't be picked up alive.
@export var enemy: EnemyDef
@export var cry := &"pig_squeal" ## What an animal sounds like when it is hurt or thrown, from content/sounds.
@export var complaint := &"" ## What it says when someone picks it up awake, if anything.
@export var thanks := &"" ## What it says when someone brings it to the finish alive, if anything.

@export var light: AttackDef ## Left click.
@export var heavy: AttackDef ## Right click. Every throw is here, so that right click always throws.

## Held in both hands, pointing where its holder looks. Points up +Y like the rest, with its top towards +X.
@export var is_aimed := false
## Held out in one hand instead of two, when `is_aimed` is set.
@export var is_pistol := false
## True for ranged weapons that track loaded ammo and max ammo instead of disappearing when empty.
@export var uses_ammo := false
## Loaded capacity / shots (0 = infinite).
@export var shots := 1
## Keeps shooting for as long as left click is held.
@export var full_auto := false
## Seconds it takes to reload.
@export var reload_seconds := 1.5
## The sounds of reloading it: &"magazine", &"shells", or none.
@export var reload_style: StringName = &""
## If above 0, holding right click zooms into a scope at this vertical FOV.
@export var scope_fov := 0.0
## If above 0, holding right click zooms in to this vertical FOV, with no scope.
@export var zoom_fov := 0.0
## For guns: how far off the crosshair a shot from the hip can go, in degrees.
@export var spread := 0.0
## For shotguns: how many bullets leave at once. Each does what `light` says by itself.
@export var pellets := 1
## For guns: how many metres a bullet flies before it is gone, or 0 for as far as it likes.
@export var shot_range := 0.0
## Optional model shown while an ammo weapon has 0 loaded ammo.
@export var empty_scene: PackedScene
## Darts: right click throws one of its `shots`, by `heavy`. They stay stuck where they hit, and nobody can pick them up again.
## They start each round stuck in their board.
@export var is_dart := false
## Loaded or empty: worn flat on the belt.
@export var is_slingshot := false
## A slingshot's stone. If set, it shoots these instead of arrows, which fall like darts but are gone once they hit something.
@export var stone: PackedScene
## Shoots an arrow that flies faster than a crossbow's and falls a little. Its scene uses bow_model.gd.
@export var is_bow := false
## A bullet: flies dead straight, much faster than an arrow, and is gone once it hits something.
@export var bullet: PackedScene
## A jetpack: worn on the back, fires upward and directional thrust using `shots`% fuel.
@export var is_jetpack := false
## Propane jetpack: fires automatically whenever selected in the active slot (weaker and sputters).
@export var jetpack_auto := false
## Chance (0..1) to explode when fuel hits 0% (requires `blast`).
@export var jetpack_explode_chance := 0.0
## Right click steps on it and off again: see Skating. Points up +Y like the rest, with the top of its deck towards +Z.
@export var is_skateboard := false
## Gloves: the right one, worn on both hands, which punch in turn. It points its fingers up +Y, with the back of the hand towards +Z.
## `scene` is the pair of them, for when nobody wears them.
@export var glove: PackedScene

const DART_SPOTS: Array[Vector3] = [Vector3(0.04, 0, -0.12), Vector3(-0.17, 0, 0.06), Vector3(0.13, 0, 0.17)]
const DART_DEPTH := 0.03

## Folder name, filled in by Registry.
var id := &""
## The prop that left click puts up, for those that are carried like an item. Its scene is a small copy of that.
var places := &""


## A prop as something to carry around. In MatchState its `fired` is how many of its placements are gone.
static func for_prop(def: PropDef) -> ItemDef:
	var item := ItemDef.new()
	item.places = def.id
	item.id = def.carried_id()
	item.display_name = def.display_name
	item.sound_material = def.sound_material
	return item


func attack(is_heavy: bool) -> AttackDef:
	return heavy if is_heavy else light


## For animals: how high their middle is above their feet.
func animal_middle() -> float:
	return enemy.radius if enemy and not enemy.stands else MatchState.PIG_MIDDLE


## For animals: whether it stands on two feet.
func is_upright() -> bool:
	return is_person or enemy != null and enemy.stands


## Whether attacking with it throws it.
func is_thrown() -> bool:
	return is_hat or is_grenade or in_arms or is_body


## Whether throwing is all there is to do with it, which leaves left click free to aim.
func is_only_thrown() -> bool:
	return is_dart or is_grenade or in_arms or is_body


func is_c4() -> bool:
	return trigger != &"" or is_trigger


## For items with `health`: how high their middle is as they stand or lie,
func middle() -> float:
	return MatchState.BOMB_MIDDLE if in_arms else MatchState.LAID_MIDDLE


## and how far from it they can be hit.
func radius() -> float:
	return MatchState.BOMB_RADIUS if in_arms else MatchState.SMALL_ITEM_RADIUS


## Whether using it leaves this other item in the hand.
func turns_into(other: StringName) -> bool:
	return other != &"" and other == trigger


## Whether attacking with it uses up one of its shots.
func shoots() -> bool:
	return uses_ammo or is_dart


## The 3D scene to show, using `empty_scene` when an ammo weapon has 0 loaded ammo.
func model_scene(empty := false) -> PackedScene:
	return empty_scene if empty and empty_scene else scene


## Whether right click throws it, as it does a knife.
func is_thrown_heavily() -> bool:
	return heavy != null and heavy.throw_speed > 0.0


## One dart, flying towards -Z with its tip at the origin, or a stone or bullet.
func dart_model() -> Node3D:
	if bullet:
		return bullet.instantiate()
	if stone:
		return stone.instantiate()
	var model: Node3D = scene.instantiate()
	var tip := (model.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).get_aabb().end.y
	model.transform = Transform3D(Basis(Vector3.RIGHT, -PI / 2.0), Vector3.BACK * tip)
	return model


## A model of this lying flat, or standing if it is a potion or held in both arms, with its middle on `at`.
## Darts stick in what is there instead, which can be a wall: `side` is a `rot` from Grid.SIDES, and `fired` how many are gone.
func lay_out(at: Vector3, yaw: float, side := 0, fired := 0) -> Node3D:
	if is_dart:
		var bunch := Node3D.new()
		bunch.transform = Transform3D(Grid.side_transform(Vector3i.ZERO, side).basis * Basis(Vector3.UP, yaw), at)
		for i in shots - fired:
			var dart := dart_model()
			var tilt := Basis(Vector3.UP, i * 2.0) * Basis(Vector3.RIGHT, -PI / 2.0 + 0.16)
			dart.transform = Transform3D(tilt, DART_SPOTS[i] + Vector3.DOWN * DART_DEPTH) * dart.transform
			bunch.add_child(dart)
		return bunch
	var model: Node3D = model_scene(uses_ammo and shots > 0 and fired >= shots).instantiate()
	if in_arms: # Standing up, square with the prop it comes on.
		model.transform = Transform3D(Basis(Vector3.UP, yaw + PI / 4.0), at)
		return model
	if is_jetpack:
		model.transform = Transform3D(Basis(Vector3.UP, yaw), at)
		return model
	var box: AABB = (model.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).get_aabb()
	if not drinks.is_empty():
		model.transform = Transform3D(Basis(Vector3.UP, yaw), at + Vector3.DOWN * box.position.y)
		return model
	var lying := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, PI / 2.0)
	var height := box.size.x
	if not is_aimed and box.size.z < box.size.x: # A blade lies on its flat side, not its edge.
		lying *= Basis(Vector3.UP, PI / 2.0)
		height = box.size.z
	model.transform = Transform3D(lying, at + Vector3.UP * height / 2.0 - lying * box.get_center())
	return model
