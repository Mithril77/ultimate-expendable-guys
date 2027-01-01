extends MapRoot
## A map for Team Deathmatch. The first half of the spawn points are Red's, the rest Blue's, and `keep_clear` has the
## area round each that nobody can build in, in the same order. While props are being placed, glowing walls show where those are.

const WALL := preload("res://core/content/spawn_barrier.gdshader")
const SHOWN := 7.0 ## How high the walls glow. Nothing can be placed above that either.
const COLORS: Array[Color] = [Color(1.0, 0.38, 0.32), Color(0.38, 0.68, 1.0)]

var _walls := Node3D.new()


func _ready() -> void:
	_walls.name = "Barriers"
	_walls.hide()
	add_child(_walls)
	for i in keep_clear.size():
		var box := keep_clear[i]
		var material := ShaderMaterial.new()
		material.shader = WALL
		material.set_shader_parameter(&"color", COLORS[i % 2])
		material.set_shader_parameter(&"height", SHOWN)
		for side in 4:
			var quad := QuadMesh.new()
			quad.size = Vector2(box.size.x if side % 2 == 0 else box.size.z, SHOWN)
			quad.material = material
			var wall := MeshInstance3D.new()
			wall.mesh = quad
			wall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var out := Vector3.BACK.rotated(Vector3.UP, side * PI / 2.0)
			wall.position = box.get_center() + out * box.size / 2.0
			wall.position.y = SHOWN / 2.0
			wall.rotation.y = side * PI / 2.0
			_walls.add_child(wall)


func _process(_delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	_walls.visible = game != null and game.state.phase == MatchState.Phase.PLACE


func team_spawn_transforms(team: int) -> Array[Transform3D]:
	var all := spawn_transforms()
	return all.slice(team * all.size() / 2, (team + 1) * all.size() / 2)
