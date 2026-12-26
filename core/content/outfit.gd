class_name Outfit
extends RefCounted
## What a player chose to wear: slot -> cosmetic id, or &"" for nothing. Kept as a plain
## dictionary so it can travel over the network.

const SLOTS: Array[StringName] = [&"hat", &"hair", &"upper", &"lower"]
const DEFAULT := {hat = &"bucket", hair = &"buzz_cut", upper = &"linen_shirt", lower = &"linen_pants"}
const FILE := "user://outfit.cfg"


## Everything that fits in a slot, starting with nothing.
static func options(slot: StringName) -> Array[StringName]:
	var found: Array[StringName] = [&""]
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.slot == slot:
			found.append(def.id)
	return found


## Leaves out anything that doesn't exist or is in the wrong slot.
static func cleaned(outfit: Dictionary) -> Dictionary:
	var result := {}
	for slot in SLOTS:
		var id := StringName(str(outfit.get(slot, "")))
		result[slot] = id if id in options(slot) else &""
	return result


static func load_saved() -> Dictionary:
	var file := ConfigFile.new()
	file.load(FILE)
	var outfit := {}
	for slot in SLOTS:
		outfit[slot] = file.get_value("outfit", slot, DEFAULT[slot])
	return cleaned(outfit)


static func save(outfit: Dictionary) -> void:
	var file := ConfigFile.new()
	for slot in SLOTS:
		file.set_value("outfit", slot, outfit[slot])
	file.save(FILE)
