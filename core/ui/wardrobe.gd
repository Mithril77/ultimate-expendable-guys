extends Control
## The outfit screen in the menu: one row of choices per slot, next to a model wearing them.
## Every change is saved at once and used the next time you host or join.

signal closed

const SLOT_NAMES: Dictionary[StringName, String] = {hat = "Hat", hair = "Hair", upper = "Upper", lower = "Lower"}
const TURN_SPEED := 0.01 ## Radians per pixel dragged.

var _outfit: Dictionary = Outfit.load_saved()

@onready var _rows: GridContainer = $Center/Panel/Columns/Choices/Rows
@onready var _preview: Control = $Center/Panel/Columns/Preview
@onready var _model: CharacterModel = $Center/Panel/Columns/Preview/View/Character


func _ready() -> void:
	_model.setup(null)
	_model.set_process(false) # It would follow a player.
	_model.get_node(^"Model/AnimationPlayer").play(&"idle")
	_preview.gui_input.connect(_turn_model)
	$Center/Panel/Columns/Choices/Back.pressed.connect(closed.emit)
	for slot in Outfit.SLOTS:
		_add_row(slot)


func _add_row(slot: StringName) -> void:
	var title := Label.new()
	title.text = SLOT_NAMES[slot]
	var back := Button.new()
	back.text = "<"
	back.custom_minimum_size.x = 44
	var choice := Label.new()
	choice.custom_minimum_size.x = 260
	choice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var next := Button.new()
	next.text = ">"
	next.custom_minimum_size.x = 44
	back.pressed.connect(_step.bind(slot, -1, choice))
	next.pressed.connect(_step.bind(slot, 1, choice))
	for node: Control in [title, back, choice, next]:
		_rows.add_child(node)
	_step(slot, 0, choice)


func _step(slot: StringName, by: int, choice: Label) -> void:
	var options := Outfit.options(slot)
	var id := options[posmod(options.find(_outfit[slot]) + by, options.size())]
	choice.text = Registry.cosmetics[id].display_name if id != &"" else "None"
	_model.put_on(slot, id)
	if id != _outfit[slot]:
		_outfit[slot] = id
		Outfit.save(_outfit)


func _turn_model(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_model.rotation.y += event.relative.x * TURN_SPEED
