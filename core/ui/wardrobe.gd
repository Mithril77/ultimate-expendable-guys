extends Control
## The character screen in the menu: clothes on one tab and looks on the other, next to the
## model on the menu stage wearing them. Each slot has a choice and its colours.
## Every change is saved at once and used the next time you host or join.

signal closed

const SLOT_NAMES: Dictionary[StringName, String] = {hat = "Hat", upper = "Upper", lower = "Lower", hair = "Hair", beard = "Beard", eyes = "Eyes"}
const LOOKS: Array[StringName] = [&"hair", &"beard", &"eyes"]
const SWATCH := Vector2(44, 24)
const NOTHING := Color(0.2, 0.18, 0.18)
const CROSS := Color(0.8, 0.16, 0.13)
const TURN_SPEED := 0.01 ## Radians per pixel dragged.

@onready var _outfit: Dictionary = Outfit.load_saved() # Once the Registry is filled.

@export var stage: MenuStage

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
	stage.model.put_on(&"hat", &"" if close else _outfit.hat)


func _add_row(slot: StringName, rows: Container) -> void:
	var title := Label.new()
	title.text = SLOT_NAMES[slot]
	var back := Button.new()
	back.text = "<"
	back.theme_type_variation = &"SmallButton"
	back.custom_minimum_size = Vector2(48, 48)
	var choice := Label.new()
	choice.custom_minimum_size.x = 260
	choice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var next := Button.new()
	next.text = ">"
	next.theme_type_variation = &"SmallButton"
	next.custom_minimum_size = Vector2(48, 48)
	var swatches := HBoxContainer.new()
	swatches.custom_minimum_size.y = SWATCH.y
	swatches.alignment = BoxContainer.ALIGNMENT_CENTER
	swatches.add_theme_constant_override(&"separation", 10)
	back.pressed.connect(_step.bind(slot, -1, choice, swatches))
	next.pressed.connect(_step.bind(slot, 1, choice, swatches))
	var cells := [title, back, choice, next, Control.new(), Control.new(), swatches, Control.new()]
	if Outfit.FALLBACK.has(slot) and Outfit.options(slot).size() == 1: # Nothing to choose but the colour.
		for node: Control in [back, choice, next]:
			node.hide()
		cells = [title, Control.new(), swatches, Control.new(), back, choice, next]
	for node: Control in cells:
		rows.add_child(node)
	_choose(slot, _outfit[slot], choice, swatches)


## Goes to the next thing for this slot, in the same colour if it comes in that.
func _step(slot: StringName, by: int, choice: Label, swatches: Container) -> void:
	var worn: StringName = _outfit[slot]
	var base: StringName = Registry.cosmetics[worn].base if worn != &"" else &""
	var options := Outfit.options(slot)
	var next := options[posmod(options.find(base) + by, options.size())]
	var same_color := StringName(next + worn.trim_prefix(base))
	_choose(slot, same_color if Registry.cosmetics.has(same_color) else next, choice, swatches)


func _choose(slot: StringName, id: StringName, choice: Label, swatches: Container) -> void:
	var def: CosmeticDef = Registry.cosmetics.get(id)
	choice.text = def.display_name if def else "None"
	choice.modulate = PropDef.RARITY_COLORS[def.rarity] if def else Color.WHITE
	for swatch in swatches.get_children():
		swatch.queue_free()
	if def and slot != &"beard": # That takes the hair's colour.
		var colors := Outfit.colors(def.base)
		for i in mini(colors.size(), def.swatches.size()):
			swatches.add_child(_make_swatch(def.swatches[i], colors[i] == id, _choose.bind(slot, colors[i], choice, swatches)))
	stage.model.put_on(slot, id)
	if id != _outfit[slot]:
		_outfit[slot] = id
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
