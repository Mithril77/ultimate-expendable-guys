extends MapRoot
## The room players wait in between matches. Lights up its button once the host has called for everyone, pushes it
## in once the local player is ready, and shows the settings on the laptop.

const PUSHED := 0.08 ## How far in the button goes.

## The wardrobe and the laptop are part of bigger models. These boxes hold just them, so that they can get outlines of their own.
const WARDROBE := AABB(Vector3(-1.1, 0.11, -0.42), Vector3(1.95, 2.8, 1.45))
const LAPTOP := AABB(Vector3(-0.34, 1.001, -0.35), Vector3(0.68, 0.55, 0.7))

var _was_called := false

@onready var _game: Match = get_tree().get_first_node_in_group(&"match")
@onready var _cap: MeshInstance3D = $ReadyButton/Cap
@onready var _text: Label3D = $ScreenText


func _ready() -> void:
	_cut_out(find_child("Decor").get_node(^"Mesh"), Transform3D(Basis(Vector3.UP, PI / 8.0), Vector3(-3.366, 0, -8.125)), WARDROBE, $Wardrobe)
	_cut_out(find_child("Room").get_node(^"Mesh"), Transform3D(Basis(Vector3.UP, -PI / 4.0), Vector3(5.445, 0, -5.445)), LAPTOP, $Laptop)


## Moves the triangles inside a box, which is in the space of `where`, to a model of their own under `parent`.
func _cut_out(source: MeshInstance3D, where: Transform3D, box: AABB, parent: Node3D) -> void:
	var arrays := source.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var to_box := where.affine_inverse() * source.global_transform
	var inside := PackedByteArray()
	for point in points:
		inside.append(box.has_point(to_box * point))
	var stay := PackedInt32Array()
	var go := PackedInt32Array()
	var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i in range(0, corners.size(), 3):
		var triangle := corners.slice(i, i + 3)
		(go if inside[triangle[0]] and inside[triangle[1]] and inside[triangle[2]] else stay).append_array(triangle)
	var material := source.get_active_material(0)
	var part := MeshInstance3D.new()
	parent.add_child(part)
	part.global_transform = source.global_transform
	for half: Array in [[source, stay], [part, go]]:
		arrays[Mesh.ARRAY_INDEX] = half[1]
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		half[0].mesh = mesh
		half[0].set_surface_override_material(0, material)


func _process(delta: float) -> void:
	if _game == null:
		return
	var state := _game.state
	var ready_up: bool = state.called and _game.local_player_data().get("ready", false)
	var calling := state.called and not ready_up
	if state.called and not _was_called:
		Sfx.play(&"tray_ready", $ReadyButton.global_position)
	_was_called = state.called
	(_cap.get_active_material(0) as StandardMaterial3D).emission_energy_multiplier = 1.2 + 0.7 * sin(Time.get_ticks_msec() * 0.006) if calling else 0.0
	_cap.position.z = move_toward(_cap.position.z, -PUSHED if ready_up else 0.0, delta)
	_text.text = "%s\n%s\n%s" % [Registry.maps[state.next_map].display_name, Registry.modes[_game.mode_id].display_name, "Waiting for players" if state.called else "> Start"]
