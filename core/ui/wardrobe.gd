extends Control
## The character screen in the menu: looks on one tab and clothes on the other, next to the
## model on the menu stage wearing them. Each slot has a choice and its colours. The switch in
## the corner picks the body, and each body keeps an outfit of its own.
## Every change is saved at once and used the next time you host or join.

signal closed

const SLOT_NAMES: Dictionary[StringName, String] = {skin = "Skin Color", eyes = "Eye Color", hair_color = "Hair Color", hair = "Hair", beard = "Beard", face = "Face", hat = "Hat", upper = "Upper", lower = "Lower", under = "Undergarments"}
const LOOKS: Array[StringName] = [&"skin", &"eyes", &"hair_color", &"hair", &"beard", &"face"]
const CLOTHES: Array[StringName] = [&"hat", &"upper", &"lower", &"under"]
const ONLY_COLORS: Array[StringName] = [&"skin", &"eyes", &"hair_color"]
const NO_COLORS: Array[StringName] = [&"hair", &"beard"] ## They take the hair colour.
const SWATCH := Vector2(44, 24)
const NOTHING := Color(0.2, 0.18, 0.18)
const CROSS := Color(0.8, 0.16, 0.13)
const TURN_SPEED := 0.01 ## Radians per pixel dragged.

@onready var _outfit: Dictionary = Outfit.load_saved() # Once the Registry is filled.

@export var stage: MenuStage

## Slot -> [its choice, its swatches]
var _rows: Dictionary[StringName, Array] = {}
var _beard: Control ## Its whole section. Only for the male.

@onready var _tabs: TabContainer = $Panel/Choices/Tabs


func _ready() -> void:
	$Panel/Choices/Back.pressed.connect(closed.emit)
	$Body/Male.pressed.connect(_select_body.bind(false))
	$Body/Female.pressed.connect(_select_body.bind(true))
	for slot in LOOKS:
		_add_section(slot, $Panel/Choices/Tabs/Appearance/Sections)
	for slot in CLOTHES:
		_add_section(slot, $Panel/Choices/Tabs/Outfit/Sections)
	_refresh()
	_tabs.tab_changed.connect(_show.unbind(1))
	visibility_changed.connect(_show)


func _select_body(female: bool) -> void:
	if female == _outfit.female:
		return
	_outfit = Outfit.load_body(female)
	Outfit.save(_outfit)
	_show()


func _refresh() -> void:
	(($Body/Female if _outfit.female else $Body/Male) as Button).set_pressed_no_signal(true)
	_beard.visible = not _outfit.female
	stage.dress(_outfit)
	for slot in Outfit.SLOTS:
		_choose(slot, _outfit[slot])


## Looks are seen up close, without a hat in the way.
func _show() -> void:
	var close := visible and _tabs.get_current_tab_control().name == &"Appearance"
	if visible: # They may have opened chests since.
		_refresh()
	stage.look(&"face" if close else &"body" if visible else &"menu")
	stage.model.put_on(&"hat", &"" if close else _outfit.hat)


## A slot's title, choice and colours, below a line that parts it from the one before.
func _add_section(slot: StringName, page: Container) -> void:
	var section := VBoxContainer.new()
	section.add_theme_constant_override(&"separation", 12)
	if page.get_child_count() > 0:
		section.add_child(HSeparator.new())
	var title := Label.new()
	title.text = SLOT_NAMES[slot]
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	section.add_child(title)

	var back := Button.new()
	back.text = "<"
	back.theme_type_variation = &"SmallButton"
	back.custom_minimum_size = Vector2(48, 48)
	back.pressed.connect(_step.bind(slot, -1))
	var choice := MenuButton.new()
	choice.flat = false
	choice.theme_type_variation = &"SmallButton"
	choice.custom_minimum_size = Vector2(300, 48)
	choice.about_to_popup.connect(_list.bind(slot))
	choice.get_popup().index_pressed.connect(func(index: int) -> void: _pick(slot, Outfit.options(slot, _outfit.female)[index]))
	var next := Button.new()
	next.text = ">"
	next.theme_type_variation = &"SmallButton"
	next.custom_minimum_size = Vector2(48, 48)
	next.pressed.connect(_step.bind(slot, 1))
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override(&"separation", 12)
	for node: Control in [back, choice, next]:
		row.add_child(node)
	row.visible = slot not in ONLY_COLORS
	section.add_child(row)

	var swatches := HFlowContainer.new() # Goes on in another row when full.
	swatches.custom_minimum_size.y = SWATCH.y
	swatches.alignment = FlowContainer.ALIGNMENT_CENTER
	swatches.add_theme_constant_override(&"h_separation", 10)
	swatches.add_theme_constant_override(&"v_separation", 10)
	section.add_child(swatches)

	swatches.visible = slot not in NO_COLORS

	page.add_child(section)
	_rows[slot] = [choice, swatches]
	if slot == &"beard":
		_beard = section


## What is worn in this slot, without its colour.
func _worn_base(slot: StringName) -> StringName:
	return Registry.cosmetics[_outfit[slot]].base if _outfit[slot] != &"" else &""


func _step(slot: StringName, by: int) -> void:
	var options := Outfit.options(slot, _outfit.female)
	_pick(slot, options[posmod(options.find(_worn_base(slot)) + by, options.size())])


## Fills the dropdown with everything owned for this slot.
func _list(slot: StringName) -> void:
	var popup: PopupMenu = _rows[slot][0].get_popup()
	popup.clear()
	for base in Outfit.options(slot, _outfit.female):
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
		swatches.remove_child(swatch)
		swatch.queue_free()
	if def:
		var bases: Array[StringName] = [def.base]
		if slot in ONLY_COLORS: # Each skin colour is a cosmetic of its own.
			bases = Outfit.options(slot, _outfit.female)
		for base in bases:
			for color in Outfit.colors(base):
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


## Alt+K grants every cosmetic. Not in release builds.
func _unhandled_key_input(event: InputEvent) -> void:
	if OS.is_debug_build() and is_visible_in_tree() and event.is_pressed() and not event.is_echo() and event.keycode == KEY_K and event.alt_pressed:
		Collection.grant_all()
		_show()
		get_viewport().set_input_as_handled()
