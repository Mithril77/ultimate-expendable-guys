class_name StatusLooks
extends Node3D
## Shows the effects of all the statuses someone has. Purely cosmetic.

var _shown: Dictionary[StringName, Node3D] = {}


## `statuses` as in MatchState.players.
func follow(statuses: Dictionary) -> void:
	for id: StringName in _shown.keys():
		if not statuses.has(id):
			_shown[id].queue_free()
			_shown.erase(id)
	for id: StringName in statuses:
		var def: StatusDef = Registry.statuses[id]
		if _shown.has(id) or def.effect == null:
			continue
		_shown[id] = def.effect.instantiate()
		add_child(_shown[id])
		if def.loop_sound != &"":
			Sfx.loop(def.loop_sound, _shown[id])
