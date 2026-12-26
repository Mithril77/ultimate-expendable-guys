extends Node
## Autoload "Registry". Finds content by folder, so adding a prop, item, map, mode or cosmetic
## never means editing a shared list (and never causes a merge conflict).

var props: Dictionary[StringName, Resource] = {}
var items: Dictionary[StringName, Resource] = {}
var maps: Dictionary[StringName, Resource] = {}
var modes: Dictionary[StringName, Resource] = {}
var cosmetics: Dictionary[StringName, Resource] = {}


func _ready() -> void:
	props = _scan("res://content/props/")
	items = _scan("res://content/items/")
	maps = _scan("res://content/maps/")
	modes = _scan("res://content/modes/")
	cosmetics = _scan("res://content/cosmetics/")


func _scan(root: String) -> Dictionary[StringName, Resource]:
	var found: Dictionary[StringName, Resource] = {}
	# ResourceLoader (not DirAccess) so this also works in exported builds.
	var folders := Array(ResourceLoader.list_directory(root))
	folders.sort()
	for folder: String in folders:
		var path := root + folder.trim_suffix("/") + "/def.tres"
		if not ResourceLoader.exists(path):
			continue
		var def := load(path)
		def.id = StringName(folder.trim_suffix("/"))
		found[def.id] = def
	return found
