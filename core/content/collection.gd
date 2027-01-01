class_name Collection
extends RefCounted
## The cosmetics this player owns, the starters and whatever they have unlocked since, and
## the loot chests they have yet to open. Saved on their machine. All colours of a
## cosmetic are unlocked together.

const FILE := "user://collection.cfg"
## What the website on the laptop lists. A cosmetic's `achievement` is one of these. Not each of them gives one.
const ACHIEVEMENTS: Dictionary[StringName, Dictionary] = {
	&"extract_pig": {title = "Bring Home the Bacon", description = "Reach the finish alive with the pig."},
	&"extract_pony": {title = "Ride Off into the Sunset", description = "Reach the finish alive with the pony."},
	&"play_match": {title = "Kicked the Bucket", description = "Play a match to the end."},
	&"win_match": {title = "Top of the Pot", description = "Win a match."},
	&"click_ad": {title = "100% Real", description = "Click the ad for free skins."},
	&"finish_parkour": {title = "Head in the Clouds", description = "Finish the lobby parkour and press the red button."},
	&"killed_by_skeleton": {title = "Bone Appetit", description = "Get killed by a skeleton."},
	&"jumping_no_scope": {title = "Hack3r", description = "Hit a player in the head with a scoped rifle, in mid-air and without scoping in."},
	&"beat_sir_square": {title = "Fair and Square", description = "Finish Sir Square on the arcade machine."},
	&"survive_pig_panic": {title = "Hog Wild", description = "Last 6 minutes in Pig Panic on the arcade machine."},
	&"win_ivory_keep": {title = "King of the Castle", description = "Win Fast Food Feud for Ivory Keep, on the red team."},
	&"win_colbys": {title = "Employee of the Month", description = "Win Fast Food Feud for Colby's, on the blue team."},
	&"spree_ivory_keep": {title = "Knight Shift", description = "Get 8 kills in one match of Fast Food Feud for Ivory Keep, on the red team."},
	&"spree_colbys": {title = "Brain Freeze", description = "Get 8 kills in one match of Fast Food Feud for Colby's, on the blue team."},
}


static func owns(id: StringName) -> bool:
	var def: CosmeticDef = Registry.cosmetics[id]
	var file := _load()
	var owned: Array = file.get_value("collection", "owned", [])
	# "unlocked" is from an earlier format. Any colour owned from before unlocks the whole group too.
	if def.starter or def.base in file.get_value("collection", "unlocked", []):
		return true
	var base_name := String(def.base)
	return owned.any(func(entry: StringName) -> bool: return String(entry).get_slice(".", 0) == base_name)


## For the body they have selected. Leaves out what is archived, and what only an achievement gives.
static func missing() -> Array[StringName]:
	var found: Array[StringName] = []
	var female := Outfit.female_selected()
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.id == def.base and def.suits(female) and not def.archived and def.achievement == &"" and not owns(def.id):
			found.append(def.id)
	return found


## What a kind of chest could still give.
static func left_in(chest: StringName) -> Array[StringName]:
	return missing().filter(func(id: StringName) -> bool: return Registry.items[chest].loot_chances[Registry.cosmetics[id].rarity] > 0.0)


static func all_chests() -> int:
	var total := 0
	for item: ItemDef in Registry.items.values():
		if item.is_loot:
			total += chests(item.id)
	return total


static func chests(id: StringName) -> int:
	return _load().get_value("chests", id, 0)


static func add_chest(id: StringName) -> void:
	var file := _load()
	file.set_value("chests", id, chests(id) + 1)
	file.save(FILE)


## Returns false if they owned it already.
static func unlock(id: StringName) -> bool:
	if owns(id):
		return false
	var base: StringName = Registry.cosmetics[id].base
	var file := _load()
	file.set_value("collection", "owned", file.get_value("collection", "owned", []) + [base])
	file.save(FILE)
	return true


static func achieved(achievement: StringName) -> bool:
	return achievement in _load().get_value("collection", "achieved", [])


## The names of what this achievement gives. His and hers share one.
static func rewards(achievement: StringName) -> String:
	var found: Dictionary[String, bool] = {}
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.given_by(achievement) and def.id == def.base:
			found[def.display_name] = true
	return ", ".join(found.keys())


## Notes it down and unlocks whatever it gives. Returns what is new, or &"".
static func achieve(achievement: StringName) -> StringName:
	if not achieved(achievement):
		var file := _load()
		file.set_value("collection", "achieved", file.get_value("collection", "achieved", []) + [achievement])
		file.save(FILE)
	var found := &""
	for def: CosmeticDef in Registry.cosmetics.values():
		if def.given_by(achievement) and def.id == def.base and unlock(def.id):
			found = def.id
	return found


## Uses up a chest and unlocks something new. Returns what, or &"" if there is no chest or nothing left to get.
static func open_chest(id: StringName) -> StringName:
	var options := left_in(id)
	if chests(id) == 0 or options.is_empty():
		return &""
	# A tier first, out of those with something left to get, then anything in it.
	var tiers := {}
	for option in options:
		tiers.get_or_add(Registry.cosmetics[option].rarity, []).append(option)
	var chances := tiers.keys().map(func(rarity: int) -> float: return Registry.items[id].loot_chances[rarity])
	var found: StringName = tiers.values()[RandomNumberGenerator.new().rand_weighted(chances)].pick_random()
	var file := _load()
	file.set_value("chests", id, chests(id) - 1)
	file.set_value("collection", "owned", file.get_value("collection", "owned", []) + [found])
	file.save(FILE)
	return found


## For debugging: everything, for both bodies.
static func grant_all() -> void:
	var file := _load()
	file.set_value("collection", "owned", Registry.cosmetics.keys())
	file.save(FILE)


static func _load() -> ConfigFile:
	var file := ConfigFile.new()
	file.load(FILE)
	return file
