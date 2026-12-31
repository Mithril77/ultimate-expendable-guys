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
const LIST_ROW := 36.0
const LIST_HEIGHT := 380.0
const LIST_MARGIN := 8.0 ## To the edge of the screen.
const TURN_SPEED := 0.01 ## Radians per pixel dragged.

@onready var _outfit: Dictionary = Outfit.load_saved() # Once the Registry is filled.

@export var stage: MenuStage

## Slot -> [its choice, its swatches]
var _rows: Dictionary[StringName, Array] = {}
var _beard: Control ## Its whole section. Only for the male.
var _face: Control ## Its whole section. Not for a skeleton.
var _hide_under: CheckBox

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
	_hide_under.set_pressed_no_signal(_outfit.hide_under)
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
	var choice := Button.new()
	choice.theme_type_variation = &"SmallButton"
	choice.custom_minimum_size = Vector2(300, 48)
	choice.pressed.connect(_list.bind(slot))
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

	if slot == &"under":
		var hide_under := CheckBox.new()
		hide_under.text = "Hide under clothes"
		hide_under.toggled.connect(_set_hide_under)
		var center := HBoxContainer.new()
		center.alignment = BoxContainer.ALIGNMENT_CENTER
		center.add_child(hide_under)
		section.add_child(center)
		_hide_under = hide_under

	page.add_child(section)
	_rows[slot] = [choice, swatches]
	if slot == &"beard":
		_beard = section
	elif slot == &"face":
		_face = section


func _set_hide_under(hide: bool) -> void:
	_outfit.hide_under = hide
	for cover: StringName in [&"upper", &"lower"]:
		stage.model.put_on(cover, _outfit[cover])
	stage.model.set_hide_under(hide)
	Outfit.save(_outfit)


## What is worn in this slot, without its colour.
func _worn_base(slot: StringName) -> StringName:
	return Registry.cosmetics[_outfit[slot]].base if _outfit[slot] != &"" else &""


func _step(slot: StringName, by: int) -> void:
	var options := Outfit.options(slot, _outfit.female)
	_pick(slot, options[posmod(options.find(_worn_base(slot)) + by, options.size())])


## Drops down a list of everything owned for this slot.
func _list(slot: StringName) -> void:
	var choice: Button = _rows[slot][0]
	var popup := PopupPanel.new()
	popup.add_theme_stylebox_override(&"panel", get_theme_stylebox(&"panel", &"PopupMenu"))
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var names := VBoxContainer.new()
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	names.add_theme_constant_override(&"separation", 0)
	scroll.add_child(names)
	popup.add_child(scroll)
	var lit := get_theme_stylebox(&"hover", &"PopupMenu")
	var worn: Button
	for base in Outfit.options(slot, _outfit.female):
		var item := Button.new()
		item.text = Registry.cosmetics[base].display_name if base != &"" else "None"
		item.custom_minimum_size.y = LIST_ROW
		_tint(item, base)
		for state: StringName in [&"normal", &"hover", &"pressed", &"focus"]:
			item.add_theme_stylebox_override(state, lit if state == &"hover" or base == _worn_base(slot) and state != &"focus" else StyleBoxEmpty.new())
		item.pressed.connect(func() -> void:
			popup.hide()
			_pick(slot, base))
		names.add_child(item)
		if base == _worn_base(slot):
			worn = item
	add_child(popup)
	popup.popup_hide.connect(popup.queue_free)
	# Under the choice if there is room for a few names, or else above it.
	var spot := choice.get_global_rect()
	var room := get_viewport_rect().size.y - spot.end.y - LIST_MARGIN
	var is_below := room >= LIST_ROW * 6.0
	var tall := minf(names.get_child_count() * LIST_ROW + 24.0, minf(LIST_HEIGHT, room if is_below else spot.position.y - LIST_MARGIN))
	popup.popup(Rect2i(spot.position, Vector2(spot.size.x, tall)))
	popup.position = Vector2(spot.get_center().x - popup.size.x / 2.0, spot.end.y if is_below else spot.position.y - tall)
	await get_tree().process_frame
	if is_instance_valid(worn):
		scroll.ensure_control_visible(worn)


## Colours a name by its rarity.
func _tint(button: Button, id: StringName) -> void:
	for state: StringName in [&"font_color", &"font_hover_color", &"font_pressed_color", &"font_hover_pressed_color", &"font_focus_color"]:
		button.add_theme_color_override(state, PropDef.RARITY_COLORS[Registry.cosmetics[id].rarity] if id != &"" else Color.WHITE)


## Puts on something else, in the same colour if they own it in that.
func _pick(slot: StringName, base: StringName) -> void:
	var colors := Outfit.colors(base)
	var same_color := StringName(base + _outfit[slot].trim_prefix(_worn_base(slot)))
	_choose(slot, same_color if same_color in colors else colors[0] if not colors.is_empty() else &"")


func _choose(slot: StringName, id: StringName) -> void:
	var choice: Button = _rows[slot][0]
	var swatches: Container = _rows[slot][1]
	var def: CosmeticDef = Registry.cosmetics.get(id)
	choice.text = def.display_name if def else "None"
	_tint(choice, id)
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
	if slot == &"skin":
		_face.visible = def.bones == null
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
