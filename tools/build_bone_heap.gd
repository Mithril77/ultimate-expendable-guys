extends SceneTree
## Lays the bones of the Skeleton enemy in a heap: content/props/box_of_bones/bones.res.
## Run after changing tools/build_skeleton.py: godot --headless --path . -s tools/build_bone_heap.gd

const OUT := "res://content/props/box_of_bones/bones.res"
const SEED := 4


func _initialize() -> void:
	await process_frame
	var model: Node3D = load("res://content/items/skeleton/skeleton.tscn").instantiate()
	model.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(model) # Cuts itself up.
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D")[0]
	var pieces := {}
	for piece: Dictionary in model._cut_up:
		pieces[skeleton.get_bone_name(piece.bone)] = piece.mesh
	var heap := SurfaceTool.new()
	var lay := func(bone: String, at: Vector3, turn: Vector3) -> void:
		heap.append_from(pieces[bone], 0, Transform3D(Basis.from_euler(turn * PI / 180.0), at))
	for layer in 2: # Long ones lie flat, every which way.
		for bone: String in ["thigh_l", "shin_r", "upper_arm_l", "forearm_r", "thigh_r", "shin_l", "upper_arm_r", "forearm_l"]:
			lay.call(bone, Vector3(rng.randf_range(-0.14, 0.14), 0.24 + 0.1 * layer + rng.randf_range(-0.04, 0.04), rng.randf_range(-0.2, 0.2)),
				Vector3(90 + rng.randf_range(-12, 12), 90 + rng.randf_range(-35, 35), 0))
	lay.call("hips", Vector3(-0.17, 0.33, 0.08), Vector3(50, 30, 20))
	lay.call("chest", Vector3(0.15, 0.27, 0.08), Vector3(80, 20, 10))
	lay.call("hand_l", Vector3(0.27, 0.42, -0.1), Vector3(-20, 0, -50))
	lay.call("foot_r", Vector3(-0.27, 0.4, -0.1), Vector3(70, 40, 0))
	lay.call("thigh_r", Vector3(0.24, 0.48, 0.12), Vector3(20, 0, -35)) # Two stick out.
	lay.call("forearm_l", Vector3(-0.27, 0.46, 0.13), Vector3(-15, 0, 30))
	lay.call("head", Vector3(0.0, 0.47, -0.08), Vector3(12, 14, -8))
	print("bones: ", ResourceSaver.save(heap.commit(), OUT, ResourceSaver.FLAG_COMPRESS))
	quit()
