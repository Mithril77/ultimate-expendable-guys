class_name Outfit
extends RefCounted
## What a player chose to wear: slot -> cosmetic id, or &"" for nothing. Kept as a plain
## dictionary so it can travel over the network.

const SLOTS: Array[StringName] = [&"hat", &"upper", &"lower", &"under", &"hair", &"beard", &"face", &"eyes"]
const DEFAULT := {hat = &"", upper = &"", lower = &"", under = &"thrall", hair = &"shaved", beard = &"", face = &"", eyes = &"eyes"}
## Slots that can't be left empty, and what goes there instead.
const FALLBACK := {under = &"thrall", hair = &"bald", eyes = &"eyes"}
const FILE := "user://outfit.cfg"


## Everything owned that fits in a slot, starting with nothing if that is allowed. Without their colours.
static func options(slot: StringName) -> Array[StringName]:
	var found: Array[StringName] = []
	if not FALLBACK.has(slot):
		found.append(&"")
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.slot == slot and not def.base in found and Collection.owns(def.id):
			found.append(def.base)
	return found


## A cosmetic in every colour of it that is owned.
static func colors(base: StringName) -> Array[StringName]:
	var found: Array[StringName] = []
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.base == base and Collection.owns(def.id):
			found.append(def.id)
	return found


## Leaves out anything that doesn't exist or is in the wrong slot.
static func cleaned(outfit: Dictionary) -> Dictionary:
	var result := {}
	for slot in SLOTS:
		var id := StringName(str(outfit.get(slot, "")))
		var def: CosmeticDef = Registry.cosmetics.get(id)
		result[slot] = id if def and def.slot == slot else FALLBACK.get(slot, &"")
	return result


## Only what is owned.
static func load_saved() -> Dictionary:
	var file := ConfigFile.new()
	file.load(FILE)
	var outfit := {}
	for slot in SLOTS:
		outfit[slot] = file.get_value("outfit", slot, DEFAULT[slot])
	outfit = cleaned(outfit)
	for slot in SLOTS:
		if outfit[slot] != &"" and not Collection.owns(outfit[slot]):
			outfit[slot] = FALLBACK.get(slot, &"")
	return outfit


static func save(outfit: Dictionary) -> void:
	var file := ConfigFile.new()
	for slot in SLOTS:
		file.set_value("outfit", slot, outfit[slot])
	file.save(FILE)
