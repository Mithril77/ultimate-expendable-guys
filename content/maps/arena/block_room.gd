@tool
extends MultiMeshInstance3D
## Draws a room walled with Testing Blocks, one block thick. The map holds the matching collision.
## The blocks cast no shadows, so the sun still lights the closed room.

## Inside size in tiles.
@export var room := Vector3i(10, 10, 10)


func _ready() -> void:
	var spots: Array[Vector3] = []
	for x in range(-1, room.x + 1):
		for y in range(-1, room.y + 1):
			for z in range(-1, room.z + 1):
				var inside := x >= 0 and x < room.x and y >= 0 and y < room.y and z >= 0 and z < room.z
				if not inside:
					spots.append(Vector3(x + 0.5 - room.x / 2.0, y, z + 0.5 - room.z / 2.0) * Grid.TILE)
	var blocks := MultiMesh.new()
	blocks.transform_format = MultiMesh.TRANSFORM_3D
	blocks.mesh = preload("res://content/props/testing_block/testing_block.obj")
	blocks.instance_count = spots.size()
	for i in spots.size():
		blocks.set_instance_transform(i, Transform3D(Basis.IDENTITY, spots[i]))
	multimesh = blocks
