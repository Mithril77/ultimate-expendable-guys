class_name Grid
## Build-grid maths. Props are stored as (id, cell, rotation), never as free
## transforms, so they are tiny to sync and identical on every machine.

## A full tile: the size of a wall and of the floor markings. Climbed by jump and mantle.
const TILE := 4.0
## Half a tile: the size of a block and what props snap to. A comfortable jump.
const CELL := 2.0
## Half a cell: what small props snap to. Occupied space is tracked at this size.
const SMALL := 1.0
## Which way things on the floor, the ceiling and the four walls point, away from it.
## For props that go on any of them, `rot` counts through these: 0 to 3 on the floor, 4 to 7 on the ceiling and so on.
const SIDES: Array[Vector3i] = [Vector3i.UP, Vector3i.DOWN, Vector3i.RIGHT, Vector3i.LEFT, Vector3i.BACK, Vector3i.FORWARD]


static func world_to_cell(point: Vector3) -> Vector3i:
	return Vector3i((point / CELL).floor())


## Bottom-centre of a cell. Prop scenes have their origin here.
static func cell_to_world(cell: Vector3i) -> Vector3:
	return Vector3(cell.x + 0.5, cell.y, cell.z + 0.5) * CELL


static func rotation_basis(rot: int) -> Basis:
	return Basis(Vector3.UP, posmod(rot, 4) * PI / 2.0)


## Every cell a prop of `size` covers when its origin cell is `cell`.
static func occupied_cells(size: Vector3i, cell: Vector3i, rot: int) -> Array[Vector3i]:
	var cells: Array[Vector3i] = []
	for x in size.x:
		for y in size.y:
			for z in size.z:
				var offset := Vector3i(x, y, z)
				for i in posmod(rot, 4):
					offset = Vector3i(offset.z, offset.y, -offset.x)
				cells.append(cell + offset)
	return cells


## The eight small cells that make up a cell.
static func small_cells(cell: Vector3i) -> Array[Vector3i]:
	return occupied_cells(Vector3i.ONE * 2, cell * 2, 0)


## The tile a cell is in.
static func cell_to_tile(cell: Vector3i) -> Vector3i:
	return Vector3i((Vector3(cell) * CELL / TILE).floor())


## Where a placed prop's scene goes. `whole_tile` props belong to a tile, the rest to a cell.
static func prop_transform(cell: Vector3i, rot: int, whole_tile: bool) -> Transform3D:
	var origin := cell_to_world(cell)
	if whole_tile:
		var tile := cell_to_tile(cell)
		origin = Vector3(tile.x + 0.5, tile.y, tile.z + 0.5) * TILE
	return Transform3D(rotation_basis(rot), origin)


static func outward(rot: int) -> Vector3i:
	return SIDES[posmod(rot, SIDES.size() * 4) / 4]


## Where the scene of a prop goes that can be on any side of its cell. `step` is the size of that: CELL or SMALL.
static func side_transform(cell: Vector3i, rot: int, step := CELL) -> Transform3D:
	var out := Vector3(outward(rot))
	var turned := Basis.IDENTITY
	if out == Vector3.DOWN:
		turned = Basis(Vector3.RIGHT, PI)
	elif out != Vector3.UP:
		turned = Basis(Vector3.UP.cross(out), PI / 2.0)
	return Transform3D(turned * rotation_basis(rot), (Vector3(cell) + Vector3.ONE / 2.0 - out / 2.0) * step)


## The gridline segment a wall covers, as (x, y, z, axis) in tiles. Unrotated, a wall stands
## on its tile's -Z side. Neighbouring tiles share a side, so both must give the same answer.
static func wall_edge(cell: Vector3i, rot: int) -> Vector4i:
	var tile := cell_to_tile(cell)
	match posmod(rot, 4):
		1: return Vector4i(tile.x, tile.y, tile.z, 0)
		2: return Vector4i(tile.x, tile.y, tile.z + 1, 2)
		3: return Vector4i(tile.x + 1, tile.y, tile.z, 0)
	return Vector4i(tile.x, tile.y, tile.z, 2)


## The side of a cell a floor covers, in the same form as `wall_edge` so the two never clash.
static func floor_side(cell: Vector3i) -> Vector4i:
	return Vector4i(cell.x, cell.y, cell.z, 1)
