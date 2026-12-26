class_name StarRing
extends Node3D
## Small stars circling above the head of someone knocked out. Stays level while the body tumbles.

const STAR: Array[String] = [
	"....o....",
	"...oyo...",
	"oooyyyooo",
	"oyyyyyyyo",
	".oyyyyyo.",
	".oyyyyyo.",
	"oyyyoyyyo",
	"oyoo.ooyo",
	".o.....o.",
]
const COLORS: Dictionary[String, Color] = {y = Color("ffd21f"), o = Color("6b3f0a")}
const COUNT := 4
const RADIUS := 0.2
const HEIGHT := 0.36 ## Above the middle of the head, to clear a hat.
const TURNS_PER_SECOND := 0.7

var head: Node3D


func _ready() -> void:
	top_level = true
	var image := Image.create_empty(STAR[0].length(), STAR.size(), false, Image.FORMAT_RGBA8)
	for y in STAR.size():
		for x in STAR[y].length():
			image.set_pixel(x, y, COLORS.get(STAR[y][x], Color.TRANSPARENT))
	var texture := ImageTexture.create_from_image(image)
	for i in COUNT:
		var sprite := Sprite3D.new()
		sprite.texture = texture
		sprite.pixel_size = 1.0 / 128.0 # The same as every texture in the game.
		sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		sprite.position = Vector3.FORWARD.rotated(Vector3.UP, TAU * i / COUNT) * RADIUS
		add_child(sprite)
	_process(0.0)


func _process(delta: float) -> void:
	rotation = Vector3(0, rotation.y + TAU * TURNS_PER_SECOND * delta, 0)
	global_position = head.global_position + Vector3.UP * HEIGHT
