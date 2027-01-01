extends TestSuite
## Checks every prop and map folder, so new content is tested for free.


func test_there_is_content() -> void:
	check(not Registry.props.is_empty(), "no props")
	check(Registry.modes.has(Match.DEFAULT_MODE), "no default mode")
	check(not Registry.maps.is_empty(), "no maps")


func test_props_fit_their_footprint() -> void:
	for def: PropDef in Registry.props.values():
		check(def.scene != null and def.display_name != "", "%s: missing scene or name" % def.id)
		check(def.health > 0 and not def.bounds_at(Vector3i.ZERO, 0).is_empty(), "%s: needs health and a solid body" % def.id)
		var root := def.scene.instantiate()
		var room := AABB(Vector3(-0.5, 0, -0.5) * Grid.CELL, Vector3(def.size) * Grid.CELL).grow(0.05)
		if def.is_small:
			room = AABB(Vector3(-0.5, 0, -0.5), def.small_size).grow(0.05)
		if def.is_wall or def.fills_tile:
			room = AABB(Vector3(-0.5, 0, -0.5) * Grid.TILE, Vector3.ONE * Grid.TILE).grow(0.2)
		if def.is_floor:
			room = AABB(Vector3(-0.5, 0, -0.5) * Grid.TILE, Vector3(1, 0, 1) * Grid.TILE).grow(0.2)
			for shape: CollisionShape3D in root.find_children("*", "CollisionShape3D", true, false):
				if shape.is_in_group(FlatSurfaces.BULK): # A thick floor hangs down as far as it is solid, but no wider.
					room = room.expand(Vector3(0, shape.position.y - (shape.shape as BoxShape3D).size.y / 2.0 - 0.1, 0))
		if def.goes_over_floors: # What stands on it.
			room = room.expand(Vector3.UP)
		if def.flies > 0:
			room = room.expand(Vector3.DOWN * 0.5)
		if def.is_slab:
			room = AABB(Vector3(-0.5, 0, -0.5) * Grid.CELL, Vector3(def.size.x, 0, def.size.z) * Grid.CELL).grow(0.2)
		for mesh: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			if def.swings and mesh.get_parent().name == "Swing" or mesh.name.begins_with("LongBlade"): # They reach out of it.
				continue
			var box := mesh.get_aabb()
			var node: Node = mesh
			while node != root:
				if node is Node3D:
					box = node.transform * box
				node = node.get_parent()
			if def.weak_spot.has_volume(): # A balloon, its rope and what it is tied to.
				room = room.merge(AABB(Vector3(def.weak_spot.position.x, 0, def.weak_spot.position.z), Vector3(def.weak_spot.size.x, def.weak_spot.end.y, def.weak_spot.size.z)).grow(0.05))
			check(room.encloses(box), "%s: %s sticks out of its footprint" % [def.id, mesh.name])
		root.free()


func test_maps_have_spawns() -> void:
	for def: MapDef in Registry.maps.values():
		var root := def.scene.instantiate()
		check(root is MapRoot, "%s: root must use map_root.gd" % def.id)
		check(root.has_node("SpawnPoints") and root.get_node("SpawnPoints").get_child_count() >= 8, "%s: needs 8 spawns" % def.id)
		root.free()


func test_achievement_cosmetics_stay_out_of_chests() -> void:
	for id in Collection.missing():
		check_equal(Registry.cosmetics[id].achievement, &"")


func test_achievement_cosmetics_are_listed() -> void:
	for def: CosmeticDef in Registry.cosmetics.values():
		check(def.achievement == &"" or Collection.ACHIEVEMENTS.has(def.achievement), "%s: no such achievement" % def.id)
		check(def.other_achievement == &"" or Collection.ACHIEVEMENTS.has(def.other_achievement), "%s: no such achievement" % def.id)


func test_winning_fast_food_feud_gives_the_uniform_of_that_side() -> void:
	var given: Array[StringName] = Registry.maps[&"fast_food_feud"].team_achievements
	check_equal(given, [&"win_ivory_keep", &"win_colbys"] as Array[StringName])
	for team in 2:
		var chain: String = ["ivory_keep", "colbys"][team]
		for piece: String in ["%s_visor" % chain, "%s_polo" % chain, "khakis", "female/%s_polo" % chain, "female/khakis"]:
			check(Registry.cosmetics[StringName(piece)].given_by(given[team]), "%s: not given by %s" % [piece, given[team]])


func test_a_killing_spree_on_fast_food_feud_gives_the_mascot_of_that_side() -> void:
	var given: Array[StringName] = Registry.maps[&"fast_food_feud"].kill_achievements
	check_equal(given, [&"spree_ivory_keep", &"spree_colbys"] as Array[StringName])
	for team in 2:
		var mascot: String = ["knight_onesie", "custard_cone"][team]
		check(Registry.cosmetics[StringName(mascot)].given_by(given[team]) and Registry.cosmetics[StringName("female/" + mascot)].given_by(given[team]), "%s: not given by %s" % [mascot, given[team]])
		check(Collection.ACHIEVEMENTS[given[team]].description.contains(" %d kills" % MatchState.KILLING_SPREE), "%s: says another number" % given[team])


func test_cosmetics_fit_the_body() -> void:
	var bodies: Array[Node] = [Ragdoll.CHARACTER.instantiate(), CharacterModel.FEMALE.instantiate()]
	for def: CosmeticDef in Registry.cosmetics.values():
		var skeleton: Skeleton3D = bodies[int(def.female)].find_child("Skeleton3D")
		check((def.scene != null or def.slot == &"face" or Outfit.FALLBACK.has(def.slot)) and (def.skin != null) == (def.slot in [&"under", &"face", &"skin"] and def.bones == null) and (def.her_skin != null) == (def.slot == &"skin" and def.bones == null) and (def.her_bones != null) == (def.bones != null) and (def.bones == null or def.slot == &"skin") and def.display_name != "", "%s: missing scene, skin or name" % def.id)
		check(def.bone == &"" or skeleton.find_bone(def.bone) >= 0, "%s: no bone called %s" % [def.id, def.bone])
		check(def.slot != &"hat" or Registry.items.has(def.id), "%s: a hat needs an item with the same name" % def.id)
		if def.slot == &"hair" and def.scene and not def.base in [&"shaved", &"buzz_cut", &"female/shaved"]: # Those are too thin to need it.
			var hair := def.scene.instantiate()
			check(CosmeticDef.fit_together(hair, null, CosmeticDef.HairFit.SQUEEZED), "%s: hair needs an under_hat shape" % def.id)
			hair.free()
		check(def.colors.is_empty() or def.swatches.size() == def.colors.size() + 1, "%s: needs a swatch per colour" % def.id)
		check((def.tones.size() == 4) == (def.slot == &"hair_color") and (def.slot == &"hair_color" or def.tones.is_empty()), "%s: hair colours need four tones, and nothing else has any" % def.id)
		check(def.slot not in [&"hair", &"beard"] or def.colors.is_empty(), "%s: hair takes the hair colour, so it has no colours of its own" % def.id)
		for part in def.hides:
			check(skeleton.has_node(NodePath(part)), "%s: the body has no part called %s" % [def.id, part])
	for def: CosmeticDef in Registry.cosmetics.values():
		check_equal(def.female, def.id.begins_with("female/"))
		check(def.shared == (def.slot in [&"hat", &"skin", &"eyes", &"hair_color"]) and not (def.shared and def.female), "%s: hats, and skin, eye and hair colours have to be shared, and nothing else can be" % def.id)
	for item: ItemDef in Registry.items.values():
		if item.is_hat:
			check(Registry.cosmetics.has(item.id) and Registry.cosmetics[item.id].slot == &"hat", "%s: no hat to wear with this name" % item.id)
			check(not item.fits_on_back, "%s: hats don't go on the back" % item.id)
	check_equal(Outfit.cleaned(Outfit.DEFAULT), Outfit.DEFAULT)
	check_equal(Outfit.cleaned(Outfit.DEFAULT_FEMALE), Outfit.DEFAULT_FEMALE)
	check_equal(Outfit.cleaned({female = true, upper = &"linen_shirt", hair = &"shaved"}), Outfit.DEFAULT_FEMALE)
	check_equal(Outfit.cleaned({female = true, hat = &"bucket.1"}).hat, &"bucket.1") # Shared, in every colour.
	for slot in Outfit.SLOTS:
		for id: StringName in [Outfit.DEFAULT[slot], Outfit.FALLBACK.get(slot, &""), Outfit.DEFAULT_FEMALE[slot], Outfit.FALLBACK_FEMALE.get(slot, &"")]:
			check(id == &"" or Registry.cosmetics[id].starter, "%s: worn from the start, so it must be a starter" % id)
	check_equal(Outfit.cleaned({hat = &"bucket.1", upper = &"linen_shirt.9"}), {female = false, hide_under = false, hat = &"bucket.1", upper = &"", lower = &"", under = &"thrall", hair_color = &"hair_brown", hair = &"bald", beard = &"", face = &"", eyes = &"eyes", skin = &"skin"})
	check_equal(Outfit.cleaned({hat = &"buzz_cut", hair = 5}), {female = false, hide_under = false, hat = &"", upper = &"", lower = &"", under = &"thrall", hair_color = &"hair_brown", hair = &"bald", beard = &"", face = &"", eyes = &"eyes", skin = &"skin"})
	check_equal(Outfit.cleaned({hide_under = true}).hide_under, true)
	var old := {hair = &"female/bob.2", beard = &"stubble.1"} # From before hair colours were a choice of their own.
	Outfit._split_hair_color(old)
	check_equal(old, {hair = &"female/bob", beard = &"stubble", hair_color = &"hair_blond"})
	for body in bodies:
		body.free()


## The editor can switch textures to VRAM compression by itself, which tints and smears pixel art.
func test_textures_stay_uncompressed() -> void:
	var folders: Array[String] = ["res://content", "res://core"]
	while not folders.is_empty():
		var folder: String = folders.pop_back()
		for inner in DirAccess.get_directories_at(folder):
			folders.append(folder.path_join(inner))
		for file in DirAccess.get_files_at(folder):
			if not file.ends_with(".import"):
				continue
			var settings := ConfigFile.new()
			settings.load(folder.path_join(file))
			if settings.get_value("remap", "importer", "") == "texture":
				check(settings.get_value("params", "compress/mode") != 2 and settings.get_value("params", "detect_3d/compress_to") == 0,
					"%s: set compress/mode=0 and detect_3d/compress_to=0 in its .import" % file)


## The match calls this on every loose animal when a fight starts.
func test_pig_and_princess_can_be_untucked() -> void:
	for id: StringName in [&"pig", &"princess"]:
		var model: PigModel = Registry.items[id].scene.instantiate()
		model.tuck_in(false)
		check(not model.has_node(^"Legs") or model.get_node(^"Legs").visible, "%s hides its legs" % id)
		model.free()


## A cut princess in someone's arms has wounds like this, with a material over the whole mesh and none of its own.
func test_ghosts_can_carry_meshes_without_a_material() -> void:
	var model := CharacterModel.new()
	model._skeleton = Skeleton3D.new()
	var wounds := MeshInstance3D.new()
	wounds.mesh = BoxMesh.new()
	wounds.material_override = StandardMaterial3D.new()
	model._skeleton.add_child(wounds)
	var next := MeshInstance3D.new()
	next.mesh = BoxMesh.new()
	next.mesh.material = StandardMaterial3D.new()
	model._skeleton.add_child(next)
	model.set_ghost(true)
	var faded := next.get_surface_override_material(0) as ShaderMaterial
	check(faded != null and faded.shader == CharacterModel.GHOST, "what comes after the wounds turns ghostly too")
	model.set_ghost(true)
	check(next.get_surface_override_material(0) == faded, "and stays the same ghost")
	model.set_ghost(false)
	check(next.get_surface_override_material(0) is BaseMaterial3D, "and turns back")
	model._skeleton.free()
	for modifier: Node in [model._twist, model._arm, model._get_up, model._half_turns]:
		modifier.free()
	model.free()


func test_modes_have_what_the_website_shows() -> void:
	for mode: GameMode in Registry.modes.values():
		check(mode.description != "" and mode.icon != null, "%s: no description or icon" % mode.id)
		for setting in mode.settings:
			check(int(mode.rules.get(setting)) in MatchRules.SETTINGS[setting].choices, "%s: its own %s is not a choice" % [mode.id, setting])


func test_a_robot_has_no_hair_or_face() -> void:
	var shown := Outfit.shown(Outfit.cleaned({skin = &"robot", hair = &"wolf_cut", beard = &"long_beard", hat = &"bucket", upper = &"linen_shirt"}))
	for slot: StringName in [&"hair_color", &"hair", &"beard", &"face", &"under"]:
		check_equal(shown[slot], &"")
	check_equal([shown.skin, shown.hat, shown.upper, shown.eyes], [&"robot", &"bucket", &"linen_shirt", &"eyes"]) # Its lens has the eye colour.
