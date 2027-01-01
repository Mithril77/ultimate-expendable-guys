extends Node
## A thin white outline on everything the local player could use with E, and a thicker one on what it would act on now.
## It gives their materials a roughness that nothing else has, which the ink shader looks for.

enum Level { NONE, THIN, THICK }

## In ink.gdshader too. Close to the toon edge's, so the shading doesn't change.
const MARKS: Dictionary[Level, float] = {Level.NONE: 0.05, Level.THIN: 0.08, Level.THICK: 0.125}
const LOOK_EVERY := 0.25 ## Seconds between looks for new clothes and moods.
const LOBBY_PARTS: Dictionary[StringName, Array] = {
	Laptop = [^"Laptop", ^"Screen"], Arcade = [^"Arcade"], Wardrobe = [^"Wardrobe"], Chests = [^"Chest", ^"RareChest", ^"CommonChest"],
	TapePlayer = [^"TapePlayer"], ParkourButton = [^"ParkourButton"]}

@export var game: Match

var _marked: Dictionary[Node, Level] = {}
var _next_look := 0.0
static var _copies: Dictionary[Material, Dictionary] = {} ## Plain material -> level -> its marked copy.


func _ready() -> void:
	set_process(DisplayServer.get_name() != "headless")


func _process(delta: float) -> void:
	_next_look -= delta
	var look_again := _next_look <= 0.0
	if look_again:
		_next_look = LOOK_EVERY
	var wanted := _usable()
	var still: Dictionary[Node, Level] = {} # Typed dictionaries can't erase what has been freed.
	for node: Variant in _marked.keys():
		if is_instance_valid(node):
			if wanted.has(node):
				still[node] = _marked[node]
			else:
				mark(node, Level.NONE)
	_marked = still
	for node in wanted:
		if look_again or _marked.get(node, Level.NONE) != wanted[node]:
			mark(node, wanted[node])
			_marked[node] = wanted[node]
	Toon.ink.set_shader_parameter(&"in_reach", wanted.values().has(Level.THICK))


func _usable() -> Dictionary[Node, Level]:
	var found: Dictionary[Node, Level] = {}
	var id := multiplayer.get_unique_id() if multiplayer.has_multiplayer_peer() else 0
	var player := game.get_player(id)
	if player == null:
		return found
	var spots := game.spots_for(player)
	if spots:
		var near := game.spot_in_reach(player)
		for spot in spots:
			if game.has_use_for(spot):
				for path: NodePath in LOBBY_PARTS[spot]:
					found[game.map.get_node(path)] = Level.THICK if spot == near else Level.THIN
	if not game.state.can_act(id) or player.is_knocked_out():
		return found
	# The same order as when E is pressed.
	var body := game.body_in_reach(player)
	var loaded := game.loaded_in_reach(player) if body == 0 else {}
	var item := game.item_in_reach(player) if body == 0 and loaded.is_empty() else {}
	for other: Dictionary in game.state.items:
		if other.has("inside") or game.state.is_live_grenade(other):
			continue
		var node := game.prop_holder.get_node_or_null(str(other.loaded)) if other.has("loaded") else game.item_holder.get_node_or_null(str(other.uid))
		if node:
			var near: bool = other.uid == item.get("uid", -1) or other.uid == loaded.get("uid", -1)
			found[node] = Level.THICK if near else Level.THIN
	for other: Player in game.player_holder.get_children():
		if other != player and other.is_limp() and not other.is_stuck() and not other.is_inside() and other.carried_by == 0 and other.limp_model():
			found[other.limp_model()] = Level.THICK if other.player_id == body else Level.THIN
	return found


static func mark(node: Node, level: Level) -> void:
	var meshes := node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D:
		meshes.append(node)
	for mesh: MeshInstance3D in meshes:
		for surface in mesh.mesh.get_surface_count() if mesh.mesh else 0:
			var material := mesh.get_active_material(surface)
			if material is ShaderMaterial and mesh.get_surface_override_material(surface): # The skin and clothes, which are its own.
				material.set_shader_parameter(&"outline_mark", MARKS[level])
			elif material is BaseMaterial3D and not mesh.material_override:
				mesh.set_surface_override_material(surface, _marked_copy(material, level))


static func _marked_copy(material: BaseMaterial3D, level: Level) -> Material:
	var plain: BaseMaterial3D = material.get_meta(&"plain", material)
	if level == Level.NONE:
		return plain
	var copies: Dictionary = _copies.get_or_add(plain, {})
	if not copies.has(level):
		var copy: BaseMaterial3D = plain.duplicate()
		copy.set_meta(&"plain", plain)
		copy.roughness = MARKS[level]
		copies[level] = copy
	return copies[level]
