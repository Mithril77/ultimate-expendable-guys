extends Control
## Where players open the loot chests they carried to the finish. The menu makes way for a chest that opens on the
## stage, and comes back once they have claimed what was in it.

signal closed

@export var stage: MenuStage

## Chest id -> [its label, its button]
var _rows: Dictionary[StringName, Array] = {}

const TURN_SPEED := 0.01 ## Radians per pixel dragged.

@onready var _prize: Control = $Prize


func _ready() -> void:
	for item: ItemDef in Registry.items.values():
		if item.is_loot:
			_add_chest(item)
	$Panel/Box/Back.pressed.connect(closed.emit)
	$Prize/Claim.pressed.connect(_show)
	visibility_changed.connect(_show)
	stage.chest_show.revealed.connect(_prize.show)


## Every kind of chest has a prop with the same name.
func _add_chest(item: ItemDef) -> void:
	var column := VBoxContainer.new()
	var icon := PropIcon.new()
	icon.custom_minimum_size = Vector2(215, 170)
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
	stage.look(&"loot" if visible else &"menu")
	$Panel.show()
	_prize.hide()
	stage.dress(Outfit.load_saved())
	_refresh()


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
	var def: CosmeticDef = Registry.cosmetics[id]
	var is_new := Outfit.colors(def.base).size() == 1
	$Prize/Found.text = def.display_name if is_new else "%s (new color)" % def.display_name
	$Prize/Found.modulate = PropDef.RARITY_COLORS[def.rarity]
	$Panel.hide()
	stage.dress(_wearing_only(def))
	stage.open_chest(chest, def)


## Their own head and skin, and nothing else but the basic undergarments and this.
func _wearing_only(def: CosmeticDef) -> Dictionary:
	var own := Outfit.load_saved()
	var outfit := {female = own.female}
	for slot: StringName in [&"hair", &"hair_color", &"beard", &"eyes", &"skin"]:
		outfit[slot] = own[slot]
	outfit = Outfit.cleaned(outfit)
	outfit[def.slot] = def.id
	return outfit


func _gui_input(event: InputEvent) -> void:
	if _prize.visible and event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		stage.chest_show.turning = false
		stage.model.rotation.y += event.relative.x * TURN_SPEED
