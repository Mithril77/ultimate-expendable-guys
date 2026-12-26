extends Control
## Where players open the loot chests they carried to the finish. The character on the menu
## stage tries on whatever comes out.

signal closed

@export var stage: MenuStage

## Chest id -> [its label, its button]
var _rows: Dictionary[StringName, Array] = {}

@onready var _found: Label = $Panel/Box/Found


func _ready() -> void:
	for item: ItemDef in Registry.items.values():
		if item.is_loot:
			_add_chest(item)
	$Panel/Box/Back.pressed.connect(closed.emit)
	visibility_changed.connect(_show)


## Every kind of chest has a prop with the same name.
func _add_chest(item: ItemDef) -> void:
	var column := VBoxContainer.new()
	var icon := PropIcon.new()
	icon.custom_minimum_size = Vector2(230, 180)
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	var title := Label.new()
	title.text = item.display_name
	title.modulate = PropDef.RARITY_COLORS[Registry.props[item.id].rarity]
	var count := Label.new()
	for label: Label in [title, count]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var open := Button.new()
	open.text = "Open one"
	open.custom_minimum_size.y = 48
	open.pressed.connect(_open_one.bind(item.id))
	for part: Control in [icon, title, count, open]:
		column.add_child(part)
	$Panel/Box/Chests.add_child(column)
	icon.show_prop(item.id)
	_rows[item.id] = [count, open]


func _show() -> void:
	stage.look(&"body" if visible else &"menu")
	_found.text = ""
	_dress()
	_refresh()


func _dress() -> void:
	var outfit := Outfit.load_saved()
	for slot in Outfit.SLOTS:
		stage.model.put_on(slot, outfit[slot])


func _refresh() -> void:
	for id in _rows:
		var chests := Collection.chests(id)
		var empty := Collection.left_in(id).is_empty()
		_rows[id][0].text = "You own all it can hold!" if empty else "%d to open" % chests if chests > 0 else "None yet"
		_rows[id][1].disabled = chests == 0 or empty


func _open_one(chest: StringName) -> void:
	var id := Collection.open_chest(chest)
	if id == &"":
		return
	Sfx.play_flat(&"chest_open")
	var def: CosmeticDef = Registry.cosmetics[id]
	var is_new := Outfit.colors(def.base).size() == 1
	_found.text = def.display_name if is_new else "%s (new color)" % def.display_name
	_found.modulate = PropDef.RARITY_COLORS[def.rarity]
	_dress()
	if def.slot == &"under": # Or it could not be seen.
		stage.model.take_off(&"upper")
		stage.model.take_off(&"lower")
	stage.model.put_on(def.slot, id)
	_refresh()
