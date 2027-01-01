extends Control
## The front of the arcade machine from up close, round its screen: the lit sign, the red sides and the joystick and button.
## Painted in squares of PIXEL. Sized for a window of 1280 x 720, and goes on to the edges of any other.

const PIXEL := 3.0
const SIGN := Rect2(160, 6, 960, 72)
const SCREEN := Rect2(160, 90, 960, 540)
const PANEL := 642.0 ## Where the panel with the joystick starts.
const STICK := Vector2(280, 696)
const JUMP := Vector2(400, 690)
const FONT := preload("res://core/ui/theme/fonts/jersey_15.ttf")
const INK := Color("17110f")
const BLACK := Color("16161a")
const IRON := Color("25272c")
const EDGE := Color("4d5157")
const SHINE := Color("81868b")
const RED := Color("b02a22")
const GOLD := Color("ffd959")
const CREAM := Color("ded1b8")

var stick_label := ""
var button_label := ""


func _process(_delta: float) -> void:
	if is_visible_in_tree():
		queue_redraw()


func _draw() -> void:
	# The window may be wider or taller than 1280 x 720, which this is in the middle of.
	var spare := (get_viewport_rect().size - size) / 2.0
	var left := -spare.x
	var right := size.x + spare.x
	var above := -spare.y
	var below := size.y + spare.y
	draw_rect(Rect2(left, above, right - left, below - above), BLACK)
	for side: float in [-1.0, 1.0]: # The sides, striped like the machine in the lobby.
		var inner := 99.0 if side < 0.0 else size.x - 99.0
		var outer := left if side < 0.0 else right
		draw_rect(Rect2(minf(inner, outer), above, absf(inner - outer), below - above), RED)
		for stripe: Array in [[330.0, 48.0, GOLD], [396.0, 15.0, CREAM]]:
			var wide := absf(inner - outer)
			for i in ceili(wide / PIXEL):
				var x := inner + side * (i + (1 if side < 0.0 else 0)) * PIXEL
				draw_rect(Rect2(x, stripe[0] + i * PIXEL, PIXEL, stripe[1]), stripe[2])
		draw_rect(Rect2(inner - 6.0, above, 12, below - above), INK)
		draw_rect(Rect2(inner - 3.0, above, 3, below - above), EDGE)
	_draw_sign()
	draw_rect(SCREEN.grow(12), INK)
	draw_rect(SCREEN.grow(9), IRON)
	draw_rect(SCREEN.grow(3), INK)
	_draw_panel(left, right, below)


func _draw_sign() -> void:
	draw_rect(SIGN.grow(3), INK)
	draw_rect(SIGN, RED)
	draw_rect(Rect2(SIGN.position + Vector2(0, 24), Vector2(SIGN.size.x, 24)), RED.lightened(0.12)) # The lamp behind it.
	var chase := int(Time.get_ticks_msec() / 200.0)
	for i in 40:
		for y: float in [SIGN.position.y + 6, SIGN.end.y - 12]:
			draw_rect(Rect2(SIGN.position.x + 9 + i * 24, y, 6, 6), GOLD if (i + chase) % 3 else RED.darkened(0.4))
	var wide := FONT.get_string_size("ARCADE", HORIZONTAL_ALIGNMENT_LEFT, -1, 72).x
	var at := Vector2(roundf(SIGN.get_center().x - wide / 2.0), SIGN.get_center().y + 21)
	draw_string(FONT, at + Vector2(3, 3), "ARCADE", HORIZONTAL_ALIGNMENT_LEFT, -1, 72, INK)
	draw_string(FONT, at, "ARCADE", HORIZONTAL_ALIGNMENT_LEFT, -1, 72, GOLD)


func _draw_panel(left: float, right: float, below: float) -> void:
	draw_rect(Rect2(left, PANEL, right - left, below - PANEL), IRON)
	draw_rect(Rect2(left, PANEL, right - left, 3), SHINE)
	draw_rect(Rect2(left, PANEL + 3, right - left, 3), EDGE)
	var down := Input.is_action_pressed(&"jump") or Input.is_action_pressed(&"fire")
	disc(self, STICK, Vector2(36, 15), INK)
	disc(self, STICK, Vector2(24, 9), EDGE)
	var lean := (Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back") + Input.get_vector(&"ui_left", &"ui_right", &"ui_up", &"ui_down")).limit_length(1.0)
	var knob := STICK + (Vector2(0, -39) + lean * Vector2(18, 6)).snappedf(PIXEL)
	for i in 12:
		draw_rect(Rect2(STICK.lerp(knob, i / 12.0).snappedf(PIXEL) + Vector2(-3, -3), Vector2(6, 6)), SHINE)
	disc(self, knob, Vector2(18, 18), INK)
	disc(self, knob, Vector2(15, 15), RED)
	draw_rect(Rect2(knob + Vector2(-9, -9), Vector2(6, 6)), RED.lightened(0.5))
	draw_string(FONT, Vector2(110, JUMP.y + 6), stick_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, CREAM)
	round_button(self, JUMP, RED, down)
	draw_string(FONT, JUMP + Vector2(48, 6), button_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 24, CREAM)


## A button like those on the machine, seen from a little above.
static func round_button(on: CanvasItem, at: Vector2, color: Color, down: bool) -> void:
	disc(on, at + Vector2(0, 3), Vector2(36, 21), INK)
	disc(on, at, Vector2(33, 18), color.darkened(0.6))
	var top := at - Vector2(0, 0 if down else 9)
	if not down:
		disc(on, at - Vector2(0, 3), Vector2(27, 15), color.darkened(0.35))
	disc(on, top, Vector2(27, 15), color)
	on.draw_rect(Rect2(top + Vector2(-15, -9), Vector2(15, 3)), color.lightened(0.45))


## An oval out of squares.
static func disc(on: CanvasItem, middle: Vector2, radius: Vector2, color: Color) -> void:
	var rows := int(radius.y / PIXEL)
	for row in range(-rows, rows):
		var half := snappedf(radius.x * sqrt(1.0 - pow((row + 0.5) / rows, 2.0)), PIXEL)
		on.draw_rect(Rect2(middle.x - half, middle.y + row * PIXEL, half * 2.0, PIXEL), color)
