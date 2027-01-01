class_name Outfit
extends RefCounted
## What a player chose to wear: slot -> cosmetic id, or &"" for nothing, and whether their body is
## `female`. Kept as a plain dictionary so it can travel over the network. Each body has an outfit
## of its own, from its own set of cosmetics and the shared hats, and skin, eye and hair colours.

const SLOTS: Array[StringName] = [&"hat", &"upper", &"lower", &"under", &"hair_color", &"hair", &"beard", &"face", &"eyes", &"skin"]
const DEFAULT := {female = false, hide_under = false, hat = &"", upper = &"", lower = &"", under = &"thrall", hair_color = &"hair_brown", hair = &"shaved", beard = &"", face = &"", eyes = &"eyes", skin = &"skin"}
const DEFAULT_FEMALE := {female = true, hide_under = false, hat = &"", upper = &"", lower = &"", under = &"female/thrall", hair_color = &"hair_brown", hair = &"female/shaved", beard = &"", face = &"", eyes = &"eyes", skin = &"skin"}
## Slots that can't be left empty, and what goes there instead.
const FALLBACK := {under = &"thrall", hair_color = &"hair_brown", hair = &"bald", eyes = &"eyes", skin = &"skin"}
const FALLBACK_FEMALE := {under = &"female/thrall", hair_color = &"hair_brown", hair = &"female/shaved", eyes = &"eyes", skin = &"skin"}
## What the numbers after a hairstyle's id meant, when each came in colours of its own.
const OLD_HAIR_COLORS: Array[StringName] = [&"hair_brown", &"hair_black", &"hair_blond", &"hair_red"]
const FILE := "user://outfit.cfg"


## Everything owned that fits in a slot, starting with nothing if that is allowed, then from common to rare. Without their colours.
static func options(slot: StringName, female: bool) -> Array[StringName]:
	var found: Array[StringName] = []
	if not FALLBACK.has(slot):
		found.append(&"")
	for rarity in PropDef.RARITY_COLORS.size():
		for def: CosmeticDef in Registry.cosmetics.values():
			if def.slot == slot and def.rarity == rarity and def.suits(female) and not def.base in found and Collection.owns(def.id):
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
	var hide_under: bool = outfit.get("hide_under") is bool and outfit.hide_under
	var result := {female = female, hide_under = hide_under}
	for slot in SLOTS:
		var id := StringName(str(outfit.get(slot, "")))
		var def: CosmeticDef = Registry.cosmetics.get(id)
		result[slot] = id if def and def.slot == slot and def.suits(female) else _fallback(slot, female)
	return result


## What shows of an outfit: without what a whole costume takes the place of. The choices themselves are kept for when it comes off.
static func shown(outfit: Dictionary) -> Dictionary:
	var result := outfit.duplicate()
	for slot in SLOTS:
		if is_replaced(outfit, slot):
			result[slot] = &""
	return result


## Whether they wear a costume, or a skin that is no human's, that leaves no room for anything in this slot.
static func is_replaced(outfit: Dictionary, slot: StringName) -> bool:
	for wearing: String in ["upper", "skin"]:
		var def: CosmeticDef = Registry.cosmetics.get(outfit.get(wearing, &""))
		if def and slot in def.replaces:
			return true
	return false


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
	var outfit := {female = female, hide_under = file.get_value(_section(female), "hide_under", false)}
	for slot in SLOTS:
		outfit[slot] = file.get_value(_section(female), slot, (DEFAULT_FEMALE if female else DEFAULT)[slot])
	if not file.has_section_key(_section(female), "hair_color"):
		_split_hair_color(outfit)
	outfit = cleaned(outfit)
	for slot in SLOTS:
		if outfit[slot] != &"" and not Collection.owns(outfit[slot]):
			outfit[slot] = _fallback(slot, female)
	return outfit


## Hair used to be saved together with its colour, like `bob.2`.
static func _split_hair_color(outfit: Dictionary) -> void:
	var old := str(outfit.hair)
	var color := int(old.get_slice(".", 1)) if "." in old else 0
	if old == "bald.3":
		old = "bald_no_brows"
		color = 0
	outfit.hair = StringName(old.get_slice(".", 0))
	outfit.beard = StringName(str(outfit.beard).get_slice(".", 0))
	outfit.hair_color = OLD_HAIR_COLORS[clampi(color, 0, OLD_HAIR_COLORS.size() - 1)]


## Also selects the body it is for. The other body keeps what it wore.
static func save(outfit: Dictionary) -> void:
	var file := _load()
	file.set_value("body", "female", outfit.female)
	file.set_value(_section(outfit.female), "hide_under", outfit.get("hide_under", false))
	for slot in SLOTS:
		file.set_value(_section(outfit.female), slot, outfit[slot])
	file.save(FILE)


static func _section(female: bool) -> String:
	return "outfit_female" if female else "outfit"


static func _load() -> ConfigFile:
	var file := ConfigFile.new()
	file.load(FILE)
	return file
