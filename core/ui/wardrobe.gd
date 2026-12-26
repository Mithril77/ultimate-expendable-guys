extends Control
## The character screen in the menu: clothes on one tab and looks on the other, next to the
## model on the menu stage wearing them. Each slot has a choice and its colours.
## Every change is saved at once and used the next time you host or join.

signal closed

const SLOT_NAMES: Dictionary[StringName, String] = {hat = "Hat", upper = "Upper", lower = "Lower", under = "Undergarments", hair = "Hair", beard = "Beard", face = "Face", eyes = "Eyes"}
const LOOKS: Array[StringName] = [&"hair", &"beard", &"face", &"eyes"]
const SWATCH := Vector2(44, 24)
const NOTHING := Color(0.2, 0.18, 0.18)
const CROSS := Color(0.8, 0.16, 0.13)
const TURN_SPEED := 0.01 ## Radians per pixel dragged.

@onready var _outfit: Dictionary = Outfit.load_saved() # Once the Registry is filled.

@export var stage: MenuStage

## Slot -> [its choice, its swatches]
var _rows: Dictionary[StringName, Array] = {}

@onready var _tabs: TabContainer = $Panel/Choices/Tabs


func _ready() -> void:
	$Panel/Choices/Back.pressed.connect(closed.emit)
	for slot in Outfit.SLOTS:
		_add_row(slot, _tabs.get_node(^"Appearance" if slot in LOOKS else ^"Outfit"))
	_tabs.tab_changed.connect(_show.unbind(1))
	visibility_changed.connect(_show)


## Looks are seen up close, without a hat in the way.
func _show() -> void:
	var close := visible and _tabs.get_current_tab_control().name == &"Appearance"
	stage.look(&"face" if close else &"body" if visible else &"menu")
	if visible: # They may have opened chests since.
		for slot in Outfit.SLOTS:
			_choose(slot, _outfit[slot])
	stage.model.put_on(&"hat", &"" if close else _outfit.hat)


func _add_row(slot: StringName, rows: Container) -> void:
	var title := Label.new()
	title.text = SLOT_NAMES[slot]
	var back := Button.new()
	back.text = "<"
	back.theme_type_variation = &"SmallButton"
	back.custom_minimum_size = Vector2(48, 48)
	var choice := MenuButton.new()
	choice.flat = false
	choice.theme_type_variation = &"SmallButton"
	choice.custom_minimum_size = Vector2(300, 48)
	choice.about_to_popup.connect(_list.bind(slot))
	choice.get_popup().index_pressed.connect(func(index: int) -> void: _pick(slot, Outfit.options(slot)[index]))
	var next := Button.new()
	next.text = ">"
	next.theme_type_variation = &"SmallButton"
	next.custom_minimum_size = Vector2(48, 48)
	var swatches := HBoxContainer.new()
	swatches.custom_minimum_size.y = SWATCH.y
	swatches.alignment = BoxContainer.ALIGNMENT_CENTER
	swatches.add_theme_constant_override(&"separation", 10)
	back.pressed.connect(_step.bind(slot, -1))
	next.pressed.connect(_step.bind(slot, 1))
	var cells := [title, back, choice, next, Control.new(), Control.new(), swatches, Control.new()]
	if Outfit.FALLBACK.has(slot) and Outfit.options(slot).size() == 1: # Nothing to choose but the colour.
		for node: Control in [back, choice, next]:
			node.hide()
		cells = [title, Control.new(), swatches, Control.new(), back, choice, next]
	for node: Control in cells:
		rows.add_child(node)
	_rows[slot] = [choice, swatches]
	_choose(slot, _outfit[slot])


## What is worn in this slot, without its colour.
func _worn_base(slot: StringName) -> StringName:
	return Registry.cosmetics[_outfit[slot]].base if _outfit[slot] != &"" else &""


func _step(slot: StringName, by: int) -> void:
	var options := Outfit.options(slot)
	_pick(slot, options[posmod(options.find(_worn_base(slot)) + by, options.size())])


## Fills the dropdown with everything owned for this slot.
func _list(slot: StringName) -> void:
	var popup: PopupMenu = _rows[slot][0].get_popup()
	popup.clear()
	for base in Outfit.options(slot):
		popup.add_radio_check_item(Registry.cosmetics[base].display_name if base != &"" else "None")
		popup.set_item_checked(-1, base == _worn_base(slot))


## Puts on something else, in the same colour if they own it in that.
func _pick(slot: StringName, base: StringName) -> void:
	var colors := Outfit.colors(base)
	var same_color := StringName(base + _outfit[slot].trim_prefix(_worn_base(slot)))
	_choose(slot, same_color if same_color in colors else colors[0] if not colors.is_empty() else &"")


func _choose(slot: StringName, id: StringName) -> void:
	var choice: MenuButton = _rows[slot][0]
	var swatches: Container = _rows[slot][1]
	var def: CosmeticDef = Registry.cosmetics.get(id)
	choice.text = def.display_name if def else "None"
	for state: StringName in [&"font_color", &"font_hover_color", &"font_pressed_color"]:
		choice.add_theme_color_override(state, PropDef.RARITY_COLORS[def.rarity] if def else Color.WHITE)
	for swatch in swatches.get_children():
		swatch.queue_free()
	if def:
		for color in Outfit.colors(def.base):
			swatches.add_child(_make_swatch(Registry.cosmetics[color].swatch, color == id, _choose.bind(slot, color)))
	stage.model.put_on(slot, id)
	if id != _outfit[slot]:
		_outfit[slot] = id
		for cover: StringName in [&"upper", &"lower"]: # Out of the way while they choose what is under them.
			stage.model.put_on(cover, &"" if slot == &"under" else _outfit[cover])
		Outfit.save(_outfit)


func _make_swatch(color: Color, chosen: bool, on_press: Callable) -> Button:
	var button := Button.new()
	button.custom_minimum_size = SWATCH
	var box := StyleBoxFlat.new()
	box.bg_color = color if color.a > 0.0 else NOTHING
	box.border_color = Color(0.87, 0.82, 0.72) if chosen else Color(0.3, 0.27, 0.25)
	box.set_border_width_all(3 if chosen else 1)
	for state: StringName in [&"normal", &"hover", &"pressed"]:
		button.add_theme_stylebox_override(state, box)
	if color.a == 0.0: # Crossed out: none at all.
		button.draw.connect(func() -> void: button.draw_line(Vector2(3, SWATCH.y - 3), Vector2(SWATCH.x - 3, 3), CROSS, 3.0, true))
	button.pressed.connect(on_press)
	return button


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		stage.model.rotation.y += event.relative.x * TURN_SPEED
