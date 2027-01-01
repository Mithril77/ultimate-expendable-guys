extends SceneTree
## Lays the bones of the Skeleton enemy in a heap: content/props/box_of_bones/bones.res. And scatters some over the Haunted Graveyard: content/props/haunted_graveyard/bones.res.
## Run after changing tools/build_skeleton.py: godot --headless --path . -s tools/build_bone_heap.gd

const OUT := "res://content/props/box_of_bones/bones.res"
const SCATTERED := "res://content/props/haunted_graveyard/bones.res"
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

	heap.clear() # Half sunk into the mud, which is 0.155 high.
	lay.call("head", Vector3(-0.95, 0.235, 0.95), Vector3(-12, 25, 16))
	lay.call("head", Vector3(0.95, 0.225, -1.1), Vector3(-25, -35, -50))
	lay.call("chest", Vector3(-1.35, 0.2, -0.85), Vector3(78, 35, 0))
	lay.call("hips", Vector3(0.15, 0.19, -0.85), Vector3(65, -30, 10))
	lay.call("hand_r", Vector3(0.75, 0.21, 0.95), Vector3(-75, 40, 0))
	lay.call("foot_l", Vector3(1.75, 0.19, 0.35), Vector3(10, 70, 80))
	for bone: Array in [["thigh_l", -0.6, 0.55, 20], ["shin_r", -0.75, 0.7, 75], ["forearm_l", -1.75, -0.4, 10], ["upper_arm_r", -1.0, -1.35, 110], ["thigh_r", 0.55, -0.6, 65],
			["shin_l", 1.1, 0.9, -40], ["forearm_r", 1.35, 1.6, 85], ["upper_arm_l", 0.25, -1.7, 30], ["shin_r", 1.75, -1.65, 5], ["forearm_l", -0.45, -0.3, -50]]:
		lay.call(bone[0], Vector3(bone[1], 0.17, bone[2]), Vector3(90 + rng.randf_range(-5, 5), bone[3], 0))
	print("scattered: ", ResourceSaver.save(heap.commit(), SCATTERED, ResourceSaver.FLAG_COMPRESS))
	quit()
