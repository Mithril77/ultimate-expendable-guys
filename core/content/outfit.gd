class_name Outfit
extends RefCounted
## What a player chose to wear: slot -> cosmetic id, or &"" for nothing, and whether their body is
## `female`. Kept as a plain dictionary so it can travel over the network. Each body has an outfit
## of its own, from its own set of cosmetics and the shared hats and skin colours.

const SLOTS: Array[StringName] = [&"hat", &"upper", &"lower", &"under", &"hair", &"beard", &"face", &"eyes", &"skin"]
const DEFAULT := {female = false, hat = &"", upper = &"", lower = &"", under = &"thrall", hair = &"shaved", beard = &"", face = &"", eyes = &"eyes", skin = &"skin"}
const DEFAULT_FEMALE := {female = true, hat = &"", upper = &"", lower = &"", under = &"female/thrall", hair = &"female/shaved", beard = &"", face = &"", eyes = &"female/eyes", skin = &"skin"}
## Slots that can't be left empty, and what goes there instead.
const FALLBACK := {under = &"thrall", hair = &"bald", eyes = &"eyes", skin = &"skin"}
const FALLBACK_FEMALE := {under = &"female/thrall", hair = &"female/shaved", eyes = &"female/eyes", skin = &"skin"}
const FILE := "user://outfit.cfg"


## Everything owned that fits in a slot, starting with nothing if that is allowed. Without their colours.
static func options(slot: StringName, female: bool) -> Array[StringName]:
	var found: Array[StringName] = []
	if not FALLBACK.has(slot):
		found.append(&"")
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.slot == slot and def.suits(female) and not def.base in found and Collection.owns(def.id):
			found.append(def.base)
	return found


## A cosmetic in every colour of it that is owned.
static func colors(base: StringName) -> Array[StringName]:
	var found: Array[StringName] = []
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.base == base and Collection.owns(def.id):
			found.append(def.id)
	return found


## Leaves out anything that doesn't exist or is in the wrong slot or for the other body.
static func cleaned(outfit: Dictionary) -> Dictionary:
	var female: bool = outfit.get("female") is bool and outfit.female
	var result := {female = female}
	for slot in SLOTS:
		var id := StringName(str(outfit.get(slot, "")))
		var def: CosmeticDef = Registry.cosmetics.get(id)
		result[slot] = id if def and def.slot == slot and def.suits(female) else _fallback(slot, female)
	return result


static func _fallback(slot: StringName, female: bool) -> StringName:
	return (FALLBACK_FEMALE if female else FALLBACK).get(slot, &"")


## Whether they play as the female. Loot chests go by this too.
static func female_selected() -> bool:
	return _load().get_value("body", "female", false)


## What they wear on the body they have selected.
static func load_saved() -> Dictionary:
	return load_body(female_selected())


## What they last wore on this body. Only what is owned.
static func load_body(female: bool) -> Dictionary:
	var file := _load()
	var outfit := {female = female}
	for slot in SLOTS:
		outfit[slot] = file.get_value(_section(female), slot, (DEFAULT_FEMALE if female else DEFAULT)[slot])
	outfit = cleaned(outfit)
	for slot in SLOTS:
		if outfit[slot] != &"" and not Collection.owns(outfit[slot]):
			outfit[slot] = _fallback(slot, female)
	return outfit


## Also selects the body it is for. The other body keeps what it wore.
static func save(outfit: Dictionary) -> void:
	var file := _load()
	file.set_value("body", "female", outfit.female)
	for slot in SLOTS:
		file.set_value(_section(outfit.female), slot, outfit[slot])
	file.save(FILE)


static func _section(female: bool) -> String:
	return "outfit_female" if female else "outfit"


static func _load() -> ConfigFile:
	var file := ConfigFile.new()
	file.load(FILE)
	return file
