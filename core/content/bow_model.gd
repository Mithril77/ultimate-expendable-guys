class_name BowModel
extends Node3D
## A bow, shooting towards +X with its grip on the origin. Its string and limbs bend as it is drawn. Purely cosmetic.

const BRACE := 0.15 ## Metres from the grip back to the string at rest.
const DRAW := 0.42 ## How much further back it goes.
const NOCK_HEIGHT := 0.05 ## Of the arrow over the middle of the grip.
const RAISING := 0.3 ## Share of the charge that it takes to lift the bow and reach for the string.
const LIMB_AT := 0.1 ## Where each limb starts, from the middle.
const TIP := Vector3(-0.15, 0.66, 0.0) ## The end of a limb, from there.
const BEND := 0.2 ## Radians each limb bends at full draw.

@export var is_loaded := true

@onready var _upper: Node3D = $Upper
@onready var _lower: Node3D = $Lower
@onready var _arrow: Node3D = $Arrow


func _ready() -> void:
	show_draw(0.0, true)


## How far behind the grip the string is, `charge` of the way through winding up.
static func string_at(charge: float) -> float:
	return BRACE + DRAW * clampf((charge - RAISING) / (1.0 - RAISING), 0.0, 1.0)


func show_draw(charge: float, has_arrow: bool) -> void:
	var back := string_at(charge)
	var bend := Basis(Vector3.BACK, BEND * (back - BRACE) / DRAW)
	_upper.transform = Transform3D(bend, Vector3.UP * LIMB_AT)
	_lower.transform = Transform3D(bend.inverse() * Basis(Vector3.RIGHT, PI), Vector3.DOWN * LIMB_AT)
	var nock := Vector3(-back, NOCK_HEIGHT, 0.0)
	_stretch($StringUpper, nock, _upper.transform * TIP)
	_stretch($StringLower, nock, _lower.transform * TIP)
	_arrow.visible = is_loaded and has_arrow
	_arrow.transform = Transform3D(Basis(Vector3.UP, -PI / 2.0), nock + Vector3.RIGHT * 0.79)


func _stretch(string: Node3D, from: Vector3, to: Vector3) -> void:
	var along := to - from
	var side := along.cross(Vector3.BACK).normalized()
	string.transform = Transform3D(Basis(side, along, Vector3.BACK), (from + to) / 2.0)
