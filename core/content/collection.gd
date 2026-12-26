class_name Collection
extends RefCounted
## The cosmetics this player owns, the starters and whatever they have unlocked since, and
## the loot chests they have yet to open. Saved on their machine. Owning a cosmetic means
## owning every colour of it, so ids here have no colour.

const FILE := "user://collection.cfg"


static func owns(base: StringName) -> bool:
	return Registry.cosmetics[base].starter or base in _load().get_value("collection", "unlocked", [])


static func missing() -> Array[StringName]:
	var found: Array[StringName] = []
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.id == def.base and not owns(def.id):
			found.append(def.id)
	return found


static func chests(id: StringName) -> int:
	return _load().get_value("chests", id, 0)


static func add_chest(id: StringName) -> void:
	var file := _load()
	file.set_value("chests", id, chests(id) + 1)
	file.save(FILE)


## Uses up a chest and unlocks something new. Returns what, or &"" if there is no chest or nothing left to get.
static func open_chest(id: StringName) -> StringName:
	var options := missing()
	if chests(id) == 0 or options.is_empty():
		return &""
	var found: StringName = options.pick_random()
	var file := _load()
	file.set_value("chests", id, chests(id) - 1)
	file.set_value("collection", "unlocked", file.get_value("collection", "unlocked", []) + [found])
	file.save(FILE)
	return found


static func _load() -> ConfigFile:
	var file := ConfigFile.new()
	file.load(FILE)
	return file
