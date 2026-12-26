extends Control
## Where players open the loot chests they carried to the finish. The character on the menu
## stage tries on whatever comes out.

signal closed

const CHEST := &"loot_chest"

@export var stage: MenuStage

@onready var _count: Label = $Panel/Box/Count
@onready var _found: Label = $Panel/Box/Found
@onready var _open: Button = $Panel/Box/Open


func _ready() -> void:
	$Panel/Box/Icon.show_prop(CHEST)
	$Panel/Box/Back.pressed.connect(closed.emit)
	_open.pressed.connect(_open_one)
	visibility_changed.connect(_show)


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
	var chests := Collection.chests(CHEST)
	_count.text = "%d to open" % chests if chests > 0 else "None yet. Carry one to the finish!"
	_open.disabled = chests == 0
	if Collection.missing().is_empty():
		_open.disabled = true
		_count.text = "You own everything there is!"


func _open_one() -> void:
	var id := Collection.open_chest(CHEST)
	if id == &"":
		return
	Sfx.play_flat(&"chest_open")
	var def: CosmeticDef = Registry.cosmetics[id]
	_found.text = def.display_name
	_found.modulate = PropDef.RARITY_COLORS[def.rarity]
	_dress()
	stage.model.put_on(def.slot, id)
	_refresh()
