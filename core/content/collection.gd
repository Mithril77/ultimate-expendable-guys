class_name Collection
extends RefCounted
## The cosmetics this player owns: the starters, and whatever they have unlocked since. Saved
## on their machine. Owning one means owning every colour of it, so ids here have no colour.

const FILE := "user://collection.cfg"


static func owns(base: StringName) -> bool:
	return Registry.cosmetics[base].starter or base in _unlocked()


static func unlock(base: StringName) -> void:
	if owns(base):
		return
	var file := ConfigFile.new()
	file.set_value("collection", "unlocked", _unlocked() + [base])
	file.save(FILE)


static func _unlocked() -> Array:
	var file := ConfigFile.new()
	file.load(FILE)
	return file.get_value("collection", "unlocked", [])
