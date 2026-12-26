@tool
extends MultiMeshInstance3D
## Draws the Spikes prop four times on every tile that has a shape in the "Base" next to this.


func _ready() -> void:
	var tiles := $"../Base".get_children()
	var spikes := MultiMesh.new()
	spikes.transform_format = MultiMesh.TRANSFORM_3D
	spikes.mesh = preload("res://content/props/spikes/spikes.obj")
	spikes.instance_count = tiles.size() * 4
	for i in spikes.instance_count:
		@warning_ignore("integer_division")
		var middle: Vector3 = tiles[i / 4].position * Vector3(1, 0, 1)
		var corner := Vector3(1, 0, 1).rotated(Vector3.UP, i % 4 * PI / 2.0)
		spikes.set_instance_transform(i, Transform3D(Basis.IDENTITY, middle + corner))
	multimesh = spikes
