class_name Stats
extends RefCounted
## This player's tallies for the website's stats page, saved on their machine: one section for each game mode, and in it
## a number for each key. Keys with a dot are a group and what in it, such as "kill.bomb" or "map_won.farm".
## The server does the counting, see Match._count().

const FILE := "user://stats.cfg"
## The section for what belongs to no game mode: the arcade and the parkour.
const MISC := &"misc"
## Causes of death that no item, prop or status has a name for.
const CAUSES: Dictionary[String, String] = {"fall": "Falling", "out_of_map": "Out of the map", "gave_up": "Giving up", "skateboard": "Skateboard crash", "other": "Mishaps"}


static func add(mode: StringName, counts: Dictionary) -> void:
	var file := _load()
	for key: String in counts:
		file.set_value(mode, key, file.get_value(mode, key, 0) + counts[key])
	file.save(FILE)


## Every key's number in this mode, or in all of them for &"".
static func totals(mode: StringName = &"") -> Dictionary[String, int]:
	var file := _load()
	var found: Dictionary[String, int] = {}
	for section in file.get_sections():
		if mode == &"" or section == mode:
			for key in file.get_section_keys(section):
				found[key] = found.get(key, 0) + file.get_value(section, key)
	return found


static func cause_name(id: StringName) -> String:
	for list: Dictionary in [Registry.items, Registry.props, Registry.statuses]:
		if list.has(id):
			return list[id].display_name
	return CAUSES.get(String(id), String(id).capitalize())


static func _load() -> ConfigFile:
	var file := ConfigFile.new()
	file.load(FILE)
	return file
