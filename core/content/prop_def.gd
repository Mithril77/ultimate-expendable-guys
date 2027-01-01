class_name PropDef
extends Resource
## One placeable prop. Lives at content/props/<id>/def.tres

enum Rarity { COMMON, UNCOMMON, RARE, EPIC }
const RARITY_COLORS: PackedColorArray = [Color.WHITE, Color(0.3, 0.9, 0.35), Color(0.35, 0.6, 1.0), Color(0.75, 0.35, 1.0)]

enum Category { NORMAL, ENEMY } ## Enemies bring creatures that hunt players. They are dealt like any other prop.

const WEAK_SPOT := &"weak_spot"

@export var display_name := ""
@export var scene: PackedScene
@export var category := Category.NORMAL
## Footprint in grid cells before rotation.
@export var size := Vector3i.ONE
## Stands on the gridline at one side of its tile and ignores `size`.
@export var is_wall := false
## Lies flat on the bottom of its tile and ignores `size`.
@export var is_floor := false
## With `is_floor`: covers `size` in cells instead of a whole tile, and can lie half a wall high too.
@export var is_slab := false
## With `is_floor`: can also go over a plain floor in the same place, and hides it. What stands on it and the spots where its
## enemies come out are kept free of other props.
@export var goes_over_floors := false
## Fills a whole tile and ignores `size`.
@export var fills_tile := false
## Goes by a 1 m grid. Its cell counts in those smaller steps, and it uses `small_size` instead of `size`.
@export var is_small := false
## Footprint in metres before rotation.
@export var small_size := Vector3i.ONE
## Can only be placed on a flat surface: the ground, a floor, the top of a box.
@export var needs_floor := false
## Holds itself up, and whatever is joined to it, so it can go in mid-air.
@export var floats := false
## With `floats`: nothing else can be built off it.
@export var stands_alone := false
## The box round a balloon over the middle of this floor. Any damage to it breaks the whole prop, and nothing can be built
## in the middle of the tile, from the floor to its top. In the scene it is a body in the group WEAK_SPOT.
@export var weak_spot := AABB()
## The Princess keeps away from it.
@export var is_danger := false
## With `needs_floor`: can go on walls and ceilings just the same. Its `rot` then says which, see Grid.SIDES.
@export var on_any_side := false
## A cannon that can be turned in steps of 45 degrees, and tilted to TILTS. Its `rot` is the quarter turns, plus 4 for each tilt,
## plus 12 for another 45 degrees. What tilts are the nodes in the group "barrel" of its scene, which is built at 45 degrees up,
## round `tilt_pivot`. It has to fit its cells either way.
@export var aims := false
## Can be turned in steps of 45 degrees too, but not tilted. Its `rot` is the quarter turns, plus 4 for another 45 degrees. It has to
## fit its cells either way.
@export var half_turns := false
@export var tilt_pivot := Vector3.ZERO
## A floor that flies to and fro between two tiles this many tiles apart, straight or diagonally, see FlyingPlatform. Its `rot` is
## like that of `aims`, but tilts its path: level, 45 degrees up or straight up. Both ends are kept free of other floors.
@export var flies := 0
## A ball swings below it, see WreckingBall. Its whole arc has to be clear of the map, the start and the finish.
@export var swings := false
## How many of it a player gets to place each time they pick it.
@export var placements := 1
## An item that lies on top of this at the start of each round, from content/items.
@export var item := &""
@export var item_at := Vector3.ZERO
## An enemy from content/items that comes out at the start of each fight, one at each of these spots at its feet, facing -Z.
@export var spawns := &""
@export var spawn_spots := PackedVector3Array()
## If set, this many come out in its first round instead, and from then on one more for each player that they turned in this match.
@export var grows_from := 0
## Where the bones of a Skeleton come from, next to its feet. If not set, from where the Box of Bones has its crate.
@export var bones_from := Vector3.ZERO
## A cannon that `item`, a pig, comes loaded in: its middle at `item_at`, facing 45 degrees up. Its scene uses pig_cannon.gd.
@export var in_barrel := false
## How much damage it takes before it breaks. It is whole again the next round.
@export var health := 1500
## If set, breaking this prop sets off an explosion here.
@export var blast: BlastDef
## What it sounds like when touched: wood, stone or metal.
@export var sound_material := &"wood"
## How often its tier comes up is `rarity_chances` in the mode's rules.
@export var rarity := Rarity.COMMON
## Chance of being dealt relative to others of the same rarity. 0 is never.
@export var weight := 1.0

const TILTS: Array[float] = [0.0, PI * 40.0 / 180.0, -PI / 4.0] ## From 45 degrees up. Straight up leans 5 degrees, so that what it fires doesn't land back on it.

## Folder name, filled in by Registry.
var id := &""
var _boxes: Array[AABB] = []
var _boxes_found := false
var _solids: Array[Dictionary] = []
var _samples := PackedVector3Array()
var _paths: Dictionary[int, Dictionary] = {}


## Whether pictures of it are about the whole prop, and not just the item it brings.
func is_the_point() -> bool:
	return item == &"" or on_any_side or in_barrel


## The id of the item that stands for this in someone's slots.
func carried_id() -> StringName:
	return StringName("prop/" + id)


## How many different `rot` this has.
func turns() -> int:
	return Grid.SIDES.size() * 4 if on_any_side else TILTS.size() * 8 if tilts() else 8 if half_turns else 4


## Whether it turns by 45 degrees instead of 90. The second half of its `rot` are the ones in between.
func turns_halfway() -> bool:
	return tilts() or half_turns


func tilts() -> bool:
	return aims or flies > 0


## From where this is placed to the other end of its flight, in tiles.
func flight(rot: int) -> Vector3i:
	var turned := posmod(rot, turns())
	var tilted := turned / 4 % TILTS.size()
	if flies == 0 or tilted == 2:
		return Vector3i.UP * flies
	var ahead := Vector3i(Vector3.FORWARD.rotated(Vector3.UP, (turned % 4 * 2 + turned / (turns() / 2)) * PI / 4.0).round())
	return (ahead + Vector3i.UP * tilted) * flies


## Whether it can fly from one end to the other without going through the map.
func has_clear_path(cell: Vector3i, rot: int, map_solids: Array[Dictionary]) -> bool:
	if not _paths.has(rot):
		_paths[rot] = FlatSurfaces.swept(solids()[0], transform_at(Vector3i.ZERO, rot), Vector3(flight(rot)) * Grid.TILE)
	return not FlatSurfaces.cuts(_paths[rot], transform_at(cell, rot).origin - transform_at(Vector3i.ZERO, rot).origin, map_solids)


## Tilts the barrel of its scene, or of a preview of that, to go with `rot`.
func tilt(root: Node3D, rot: int) -> void:
	if not aims:
		return
	for part: Node3D in root.find_children("*", "Node3D", true, false):
		if part.is_in_group(&"barrel"):
			if not part.has_meta(&"untilted"):
				part.set_meta(&"untilted", part.transform)
			part.transform = _tilted(rot) * part.get_meta(&"untilted")


func _tilted(rot: int) -> Transform3D:
	return Transform3D(Basis(Vector3.RIGHT, TILTS[posmod(rot, turns()) / 4 % TILTS.size()] if aims else 0.0), tilt_pivot) * Transform3D(Basis.IDENTITY, -tilt_pivot)


## Where the middle of a pig in its barrel is, in its scene.
func barrel(rot := 0) -> Transform3D:
	return _tilted(rot) * Transform3D(Basis(Vector3.RIGHT, PI / 4.0), item_at)


func snaps_to_tile() -> bool:
	return is_wall or is_floor and not is_slab or fills_tile


## Reaches well past its first cell, so it is easier to place starting out pointing away.
func is_long() -> bool:
	return size.z > 1 or small_size.z > 1


## The scene's solid boxes, for FlatSurfaces.
func solid_boxes() -> Array[AABB]:
	if not _boxes_found and scene:
		var root: Node3D = scene.instantiate()
		_boxes = FlatSurfaces.solid_boxes(root)
		root.free()
	_boxes_found = true
	return _boxes


## The exact form of each solid part, for working out what holds what up.
func solids() -> Array[Dictionary]:
	if _solids.is_empty() and scene:
		var root: Node3D = scene.instantiate()
		_solids = FlatSurfaces.solids(root)
		root.free()
	return _solids


## A box round each solid part once placed.
func bounds_at(cell: Vector3i, rot: int) -> Array[AABB]:
	var placed: Array[AABB] = []
	for solid in solids():
		placed.append(transform_at(cell, rot) * solid.box)
	return placed


## The middle of its solid parts once placed.
func center_at(cell: Vector3i, rot: int) -> Vector3:
	var parts := bounds_at(cell, rot)
	if parts.is_empty():
		return transform_at(cell, rot).origin
	var box := parts[0]
	for part in parts:
		box = box.merge(part)
	return box.get_center()


## Points spread through it once placed, for working out how much of it is inside the map.
func samples_at(cell: Vector3i, rot: int) -> PackedVector3Array:
	if _samples.is_empty():
		_samples = FlatSurfaces.samples(solids())
	return transform_at(cell, rot) * _samples


## The cell to place this in when aiming at a point.
func cell_at(point: Vector3) -> Vector3i:
	return Vector3i((point / Grid.SMALL).floor()) if is_small else Grid.world_to_cell(point)


## Where the scene goes when placed in a cell.
func transform_at(cell: Vector3i, rot: int) -> Transform3D:
	if on_any_side:
		return Grid.side_transform(cell, rot, Grid.SMALL if is_small else Grid.CELL)
	if is_small:
		return Transform3D(Grid.rotation_basis(rot), (Vector3(cell) + Vector3(0.5, 0, 0.5)) * Grid.SMALL)
	var half := PI / 4.0 if turns_halfway() and posmod(rot, turns()) >= turns() / 2 else 0.0
	return Grid.prop_transform(cell, rot, snaps_to_tile()) * Transform3D(Basis(Vector3.UP, half))


## Away from the surface it is on.
func outward(rot: int) -> Vector3i:
	return Grid.outward(rot) if on_any_side else Vector3i.UP


## Whether something that `goes_over_floors` can hide this.
func is_plain_floor() -> bool:
	return is_floor and not goes_over_floors and flies == 0 and not weak_spot.has_volume()


## The small cells that a balloon needs, and under it two by two for its rope. Or those of what stands on a floor and comes out of it.
func weak_cells(cell: Vector3i, rot: int) -> Array[Vector3i]:
	var cells: Array[Vector3i] = []
	if goes_over_floors:
		for box in bounds_at(cell, rot):
			if box.size.y > 0.4:
				cells.append(Vector3i((box.get_center() / Grid.SMALL).floor()))
		for spot in spawn_spots:
			var feet := Vector3i((transform_at(cell, rot) * spot / Grid.SMALL).floor())
			cells.append_array([feet, feet + Vector3i.UP])
	if weak_spot.has_volume():
		var middle := Vector3i((transform_at(cell, rot).origin / Grid.SMALL).round())
		for y in ceili(weak_spot.end.y / Grid.SMALL):
			var half := ceili(weak_spot.end.x / Grid.SMALL) if y + 1 > weak_spot.position.y / Grid.SMALL else 1
			cells.append_array(Grid.occupied_cells(Vector3i(half * 2, 1, half * 2), middle + Vector3i(-half, y, -half), 0))
	return cells


## Every small cell this covers. Walls and floors only take up one side of theirs.
func small_cells(cell: Vector3i, rot: int) -> Array[Vector3i]:
	if is_small and on_any_side and small_size.y > 1: # Its height goes away from the wall.
		var stacked: Array[Vector3i] = []
		for up in small_size.y:
			stacked.append_array(Grid.occupied_cells(Vector3i(small_size.x, 1, small_size.z), cell + outward(rot) * up, 0))
		return stacked
	if is_small:
		# Nothing may be built on top of an item. What is stuck in something on a wall fits in the same cell.
		return Grid.occupied_cells(small_size + (Vector3i.UP if item != &"" and not on_any_side else Vector3i.ZERO), cell, rot)
	var covered := Grid.occupied_cells(size, cell, rot)
	if fills_tile:
		covered = Grid.occupied_cells(Vector3i.ONE * 2, Grid.cell_to_tile(cell) * 2, 0)
	var result: Array[Vector3i] = []
	if flies > 0:
		covered.append(cell + flight(rot) * 2)
	for used in covered:
		result.append_array(Grid.small_cells(used))
	return result


## The cells whose bottom this floor covers.
func floor_cells(cell: Vector3i, rot: int) -> Array[Vector3i]:
	if is_slab:
		return Grid.occupied_cells(size, cell, rot)
	var cells := Grid.occupied_cells(Vector3i(2, 1, 2), Grid.cell_to_tile(cell) * 2, 0)
	if flies > 0:
		cells.append_array(Grid.occupied_cells(Vector3i(2, 1, 2), (Grid.cell_to_tile(cell) + flight(rot)) * 2, 0))
	return cells
