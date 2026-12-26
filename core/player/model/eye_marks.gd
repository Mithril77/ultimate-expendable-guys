class_name EyeMarks
extends BoneAttachment3D
## Cartoon marks over the eyes: yellow stars when knocked out, black Xs when dead.

const STAR: Array[String] = [
	".............",
	"......o......",
	".....oyo.....",
	".....oyo.....",
	"....oyyyo....",
	".oooyyyyyooo.",
	"oyyyyyyyyyyyo",
	".oyyyyyyyyyo.",
	"..oyyyyyyyo..",
	"..oyyyyyyyo..",
	".oyyyyoyyyyo.",
	".oyyoo.ooyyo.",
	"..oo.....oo..",
]
const CROSS: Array[String] = [
	"xx.......xx",
	"xxx.....xxx",
	"xxxx...xxxx",
	".xxxx.xxxx.",
	"..xxxxxxx..",
	"...xxxxx...",
	"..xxxxxxx..",
	".xxxx.xxxx.",
	"xxxx...xxxx",
	"xxx.....xxx",
	"xx.......xx",
]
const COLORS: Dictionary[String, Color] = {y = Color("ffd21f"), o = Color("6b3f0a"), x = Color("060607")}
## The right eye on the body in its rest pose, just clear of the face.
const EYE := Vector3(0.046, 1.683, -0.122)
const TURN := deg_to_rad(18.0) ## Outwards, to follow the face.
const CLEAR := 0.012


## A hat that hides the eyes, like the bucket, gets the marks on its outside. `hat` can be null.
static func create(skeleton: Skeleton3D, dead: bool, hat: CosmeticDef) -> EyeMarks:
	var marks := EyeMarks.new()
	skeleton.add_child(marks)
	marks.bone_name = &"head"
	var from_body := skeleton.get_bone_global_rest(skeleton.find_bone("head")).affine_inverse()
	for side: float in [1.0, -1.0]:
		var sprite := Sprite3D.new()
		sprite.texture = _draw(CROSS if dead else STAR)
		sprite.pixel_size = 1.0 / 128.0 # The same as every texture in the game.
		sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		sprite.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		var at := EYE * Vector3(side, 1, 1)
		if hat:
			at.z = minf(at.z, _front_of(hat, at) - CLEAR)
		sprite.transform = from_body * Transform3D(Basis(Vector3.UP, PI - side * TURN), at)
		marks.add_child(sprite)
	return marks


static func _draw(rows: Array[String]) -> ImageTexture:
	var image := Image.create_empty(rows[0].length(), rows.size(), false, Image.FORMAT_RGBA8)
	for y in rows.size():
		for x in rows[y].length():
			image.set_pixel(x, y, COLORS.get(rows[y][x], Color.TRANSPARENT))
	return ImageTexture.create_from_image(image)


## How far forward the hat reaches in front of this eye, or INF if it doesn't cover it.
static func _front_of(hat: CosmeticDef, eye: Vector3) -> float:
	var front := INF
	var model: Node3D = hat.scene.instantiate()
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var to_body := Transform3D.IDENTITY
		var node: Node = mesh
		while node is Node3D:
			to_body = (node as Node3D).transform * to_body
			node = node.get_parent()
		var hit := mesh.mesh.generate_triangle_mesh().intersect_segment(
			to_body.affine_inverse() * (eye + Vector3.FORWARD), to_body.affine_inverse() * eye)
		if not hit.is_empty():
			front = minf(front, (to_body * hit.position).z)
	model.free()
	return front
