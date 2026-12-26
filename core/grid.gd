class_name Grid
## Build-grid maths. Props are stored as (id, cell, rotation), never as free
## transforms, so they are tiny to sync and identical on every machine.

## One tile. Half of it is a comfortable jump; a full one has to be mantled.
const CELL := 2.0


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


## The gridline segment a wall covers, as (x, y, z, axis). Unrotated, a wall stands on
## its cell's -Z side. Neighbouring cells share a side, so both must give the same answer.
static func wall_edge(cell: Vector3i, rot: int) -> Vector4i:
	match posmod(rot, 4):
		1: return Vector4i(cell.x, cell.y, cell.z, 0)
		2: return Vector4i(cell.x, cell.y, cell.z + 1, 2)
		3: return Vector4i(cell.x + 1, cell.y, cell.z, 0)
	return Vector4i(cell.x, cell.y, cell.z, 2)
