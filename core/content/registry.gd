extends Node
## Autoload "Registry". Finds content by folder, so adding a prop, item, map, mode or cosmetic
## never means editing a shared list (and never causes a merge conflict).

var props: Dictionary[StringName, Resource] = {}
var items: Dictionary[StringName, Resource] = {}
var maps: Dictionary[StringName, Resource] = {}
var modes: Dictionary[StringName, Resource] = {}
var cosmetics: Dictionary[StringName, Resource] = {}
var statuses: Dictionary[StringName, Resource] = {}


func _ready() -> void:
	props = _scan("res://content/props/")
	items = _scan("res://content/items/")
	maps = _scan("res://content/maps/")
	modes = _scan("res://content/modes/")
	if not OS.is_debug_build():
		modes.erase(&"debug_testing") # Not in what friends get.
	for def: PropDef in props.values():
		var carried := ItemDef.for_prop(def)
		items[carried.id] = carried
	statuses = _scan("res://content/statuses/")
	cosmetics = _scan("res://content/cosmetics/")
	var hers := _scan("res://content/cosmetics_female/", "female/")
	for id in hers:
		hers[id].female = true
		cosmetics[id] = hers[id]
	for def: CosmeticDef in cosmetics.values():
		_add_colors(def)


## The ids of the maps a match in this mode can be played on.
func playable_maps(mode: StringName) -> Array[StringName]:
	var rules: MatchRules = modes[mode].rules
	return maps.keys().filter(func(id: StringName) -> bool:
		return not maps[id].is_lobby and maps[id].last_standing == modes[mode].last_standing and maps[id].builder_vs_runners == rules.builder_vs_runners and maps[id].pig_basketball == rules.pig_basketball and maps[id].race == rules.race and maps[id].team_deathmatch == rules.team_deathmatch)


## Every colour is a cosmetic of its own, and for hats an item too, so that whatever
## carries the id around carries the colour with it.
func _add_colors(def: CosmeticDef) -> void:
	def.base = def.id
	if not def.swatches.is_empty():
		def.swatch = def.swatches[0]
	for i in def.swatches.size() - 1:
		var variant: CosmeticDef = def.duplicate()
		variant.id = StringName("%s.%d" % [def.id, i + 1])
		variant.base = def.id
		variant.female = def.female # Not exported, so not copied.
		variant.swatch = def.swatches[i + 1]
		variant.texture = def.colors[i] if i < def.colors.size() else null
		variant.texture_upper = def.colors_upper[i] if i < def.colors_upper.size() else null
		cosmetics[variant.id] = variant
		if items.has(def.id):
			var item: ItemDef = items[def.id].duplicate()
			item.id = variant.id
			items[item.id] = item


func _scan(root: String, prefix := "") -> Dictionary[StringName, Resource]:
	var found: Dictionary[StringName, Resource] = {}
	# ResourceLoader (not DirAccess) so this also works in exported builds.
	var folders := Array(ResourceLoader.list_directory(root))
	folders.sort()
	for folder: String in folders:
		var path := root + folder.trim_suffix("/") + "/def.tres"
		if not ResourceLoader.exists(path):
			continue
		var def := load(path)
		def.id = StringName(prefix + folder.trim_suffix("/"))
		found[def.id] = def
	return found
