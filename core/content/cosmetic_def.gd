class_name CosmeticDef
extends Resource
## Something worn on the base body, as its own model. One per folder in content/cosmetics,
## or content/cosmetics_female for the female body.
##
## Build the model in place on the body in its rest pose, feet at the origin. It then
## follows `bone` rigidly, or bends with the body if `bone` is empty and it has the
## body's skeleton.

## What a hat does to thick hair: nothing if it only sits on top, flattens it if it covers more,
## or swaps it for a buzz cut (or nothing, see `bald_under_helmet`) if it covers the whole head. Thin hair always stays as it is.
enum HairFit { LOOSE, SQUEEZED, BUZZED }

## What hairstyles and beards are painted in, dark to light, his and hers. The hair colour's `tones` take their place.
const HIS_HAIR: Array[Color] = [Color8(43, 28, 21), Color8(59, 40, 29), Color8(76, 53, 39), Color8(93, 67, 50)]
const HER_HAIR: Array[Color] = [Color8(50, 28, 21), Color8(72, 41, 29), Color8(97, 58, 41), Color8(124, 79, 56)]
const SKIN := preload("res://core/player/model/skin.gdshader")
const SKIN_HOLLOW := preload("res://core/player/model/skin_hollow.gdshader")
const BODY_PARTS: Array[NodePath] = [^"Body", ^"Torso", ^"Legs"]
## From the male's head to the female's, for hats picked up from him. Scaled about HEAD_BASE like hers in tools/build_character_female.py.
const TO_HER_HEAD := Transform3D(Basis(Vector3(0.93, 0, 0), Vector3(0, 0.93, 0), Vector3(0, 0, 1.023)), Vector3(0, 0.001, 0.0392)) ## Hers is narrower, but as deep.

@export var display_name := ""
@export var slot := &"hair" ## hair, hat, upper (shirt and gloves) lower (pants and shoes), under (undergarments), beard, face (makeup, scars and face paint), eyes, skin or hair_color. Wearing something replaces whatever is in the same slot.
@export var rarity := PropDef.Rarity.COMMON ## The same tiers as props.
@export var starter := false ## Everyone owns it from the start. Anything else has to be unlocked, one colour at a time.
@export var archived := false ## Out of the loot chests, so only the debug key gives it. Whoever has it already keeps it.
@export var achievement := &"" ## What unlocks it, instead of the loot chests. Match gives it out, through Collection.achieve().
@export var other_achievement := &"" ## Another that unlocks it too, for a piece that two sets share.
@export var bone := &"head"
@export var scene: PackedScene ## None if it is only a colour or painted on: eyes, skin, hair colours, faces, undergarments, or the eyebrows of someone bald.
@export var skin: Texture2D ## Only for what is painted on, which has no scene. Laid out like the body. For skin colours, the bare body. For undergarments and faces, only the cloth or the paint, see-through elsewhere.
@export var skin_upper: Texture2D ## Optional upper half for split undergarments, hidden when an upper item is worn with hide_under.
@export var her_skin: Texture2D ## Only for skin colours: the same for the female.
@export var bones: PackedScene ## Only for skin colours: a skeleton in place of the body, for the male. Only the eyes and undergarments of the body still show.
@export var her_bones: PackedScene ## The same for the female.
@export var lens := false ## Only for `bones`: they have a lens that glows in the eye colour, instead of the irises of the body.
@export var on_skin := false ## Only for thin hair: its textures are see-through where the skin shows.
@export var lid := Color.TRANSPARENT ## Only for faces: the colour of closed eyes, if they are painted.
@export var painted_lids := false ## Only for faces: closed eyes have the swatch's colour, so each colour has its own.
@export var brow := Color.TRANSPARENT ## Only for faces: the colour of the eyebrows, if they shouldn't match the hair.
@export var drawn_brows := false ## Only for faces: the paint has eyebrows, instead of the ones that match the hair.
@export var shared := false ## Only for hats, and skin, eye and hair colours, in content/cosmetics: the female can wear it too, and owning it counts for both.
@export var hair_fit := HairFit.LOOSE ## Only for hats, and costumes that replace them.
@export var replaces: Array[StringName] = [] ## For uppers that are whole costumes: hat, lower. For skins: what has no place on them. These slots stay empty while it is on, and the character screen leaves them out.
@export var bares_chest := false ## Only for uppers that take the place of a bra: the upper half of the undergarments doesn't show around them.
@export var hides_beard := false ## Only for hats that close over the chin, and costumes like that.
@export var bald_under_helmet := false ## Only for thick hair: for cuts with bare skin, where a buzz cut would add hair.
@export var hides: Array[StringName] = [] ## Parts of the body it covers completely, so they can't poke through: Torso, Legs.
@export var colors: Array[Texture2D] = [] ## Other textures it comes in. The Registry adds each as a cosmetic of its own.
@export var colors_upper: Array[Texture2D] = [] ## Matching upper halves for `colors` on split undergarments.
@export var swatches: Array[Color] = [] ## What to show when choosing a colour: the model's own first, then one per texture. A hair colour's is also for the eyebrows. Hair has none, unless it is see-through, which means no eyebrows.

@export var tones: Array[Color] = [] ## Only for hair colours: four, dark to light.

var female := false ## Which body it is for. Set by the Registry.
var id := &"" ## The folder name, after "female/" for hers, then ".1" and so on for its other colours. Set by the Registry.
var base := &"" ## The same without the colour.
var texture: Texture2D ## Null for the model's own.
var texture_upper: Texture2D ## Null for the model's own.
var swatch := Color.BLACK

static var _dyed: Dictionary[String, Texture2D] = {} ## Hair and beards in every colour seen so far.


func given_by(what: StringName) -> bool:
	return what != &"" and what in [achievement, other_achievement]


## Whether this body can choose it.
func suits(on_female: bool) -> bool:
	return shared or female == on_female


## Returns the node to free to take it off again.
func attach(skeleton: Skeleton3D, on_female := false) -> Node3D:
	for part in hides:
		(skeleton.get_node(NodePath(part)) as Node3D).hide()
	if slot == &"hair_color": # For the hair and the beard that go on after it.
		skeleton.set_meta(&"hair_color", self)
	elif slot == &"eyes":
		skeleton.set_meta(&"iris", swatch)
		for material in lenses(skeleton):
			material.set_shader_parameter(&"iris", swatch)
	elif slot == &"face":
		_paint_face(skeleton)
	elif skin or bones:
		_paint_body(skeleton, on_female)
		if bones:
			return _attach_bones(skeleton, her_bones if on_female else bones)
	if scene == null:
		var nothing := Node3D.new()
		skeleton.add_child(nothing)
		return nothing
	if bone == &"":
		return _attach_skinned(skeleton)
	var holder := BoneAttachment3D.new()
	skeleton.add_child(holder)
	holder.bone_name = bone
	var model: Node3D = scene.instantiate()
	if on_skin:
		_lay_on_skin(model, skeleton)
	else:
		paint(model, skeleton)
	if on_female and not female:
		model.transform = TO_HER_HEAD * model.transform
	model.transform = skeleton.get_bone_global_rest(skeleton.find_bone(bone)).affine_inverse() * model.transform
	for part: Dangle in model.find_children("*", "Dangle"):
		part.worn = true
	holder.add_child(model)
	return holder


## Frees what attach() returned. Godot logs errors for something put on and taken off within one frame if its materials go
## along with it, so it lets go of them first, and leaves the body before anything gives it new ones.
static func detach(holder: Node3D) -> void:
	holder.get_parent().remove_child(holder)
	for mesh: MeshInstance3D in holder.find_children("*", "MeshInstance3D", true, false) + ([holder] if holder is MeshInstance3D else []):
		for surface in mesh.get_surface_override_material_count():
			mesh.set_surface_override_material(surface, null)
	holder.queue_free()


## Squeezes thick hair under a hat that asks for it, and widens a close-fitting hat over thick hair.
## Either can be null. Hair is thick if it has a shape for being squeezed. Returns whether it is.
static func fit_together(hair: Node3D, hat: Node3D, fit: HairFit) -> bool:
	var is_thick := hair != null and _set_shape(hair, &"under_hat", fit == HairFit.SQUEEZED)
	if hat:
		_set_shape(hat, &"over_hair", is_thick)
	return is_thick


## Whether any part of the model has this shape.
static func _set_shape(model: Node3D, shape_name: StringName, on: bool) -> bool:
	var found := false
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var shape := mesh.find_blend_shape_by_name(shape_name)
		if shape >= 0:
			mesh.set_blend_shape_value(shape, 1.0 if on else 0.0)
			var swinging := mesh as Node3D as Dangle
			if swinging:
				swinging.held = on
			found = true
	return found


## Gives a copy of the model this colour. Hair takes the hair colour of whoever has this skeleton.
func paint(model: Node3D, skeleton: Skeleton3D = null) -> void:
	if texture == null and slot not in [&"hair", &"beard"]:
		return
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D"):
		for surface in mesh.mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.mesh.surface_get_material(surface).duplicate()
			material.albedo_texture = texture if texture else _dye(material.albedo_texture, skeleton)
			mesh.set_surface_override_material(surface, material)


## This hair's texture in the hair colour. Whatever isn't painted in the tones of hair, like a silver ring, stays as it is.
func _dye(own: Texture2D, skeleton: Skeleton3D) -> Texture2D:
	var color: CosmeticDef = skeleton.get_meta(&"hair_color") if skeleton and skeleton.has_meta(&"hair_color") else null
	if color == null or own == null or slot not in [&"hair", &"beard"]:
		return own
	var key := "%s %s" % [id, color.id]
	if _dyed.has(key):
		return _dyed[key]
	var image := own.get_image()
	if image == null: # On a server without a screen.
		return own
	image.clear_mipmaps()
	image.convert(Image.FORMAT_RGBA8)
	var pixels := image.get_data()
	var swaps: Dictionary[int, Color] = {}
	for i in range(0, pixels.size(), 4):
		var seen := pixels[i] << 16 | pixels[i + 1] << 8 | pixels[i + 2]
		if not swaps.has(seen):
			swaps[seen] = _swap(Color8(pixels[i], pixels[i + 1], pixels[i + 2]), color)
		var tone := swaps[seen]
		pixels[i] = tone.r8
		pixels[i + 1] = tone.g8
		pixels[i + 2] = tone.b8
	image.set_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, pixels)
	image.generate_mipmaps()
	_dyed[key] = ImageTexture.create_from_image(image)
	return _dyed[key]


## Thin hair is a little off its tones, because it is stored see-through.
func _swap(own: Color, color: CosmeticDef) -> Color:
	var painted := HER_HAIR if female else HIS_HAIR
	for i in painted.size():
		if absi(own.r8 - painted[i].r8) + absi(own.g8 - painted[i].g8) + absi(own.b8 - painted[i].b8) <= 12:
			return color.tones[i]
	return own


## Lets the skin colour show through a thin haircut or beard.
func _lay_on_skin(model: Node3D, skeleton: Skeleton3D) -> void:
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D"):
		for surface in mesh.mesh.get_surface_count():
			var material := ShaderMaterial.new()
			material.shader = SKIN
			material.set_shader_parameter(&"under", texture if texture else _dye((mesh.mesh.surface_get_material(surface) as BaseMaterial3D).albedo_texture, skeleton))
			material.set_shader_parameter(&"on_skin", true)
			if skeleton.has_meta(&"skin_tone"):
				material.set_shader_parameter(&"skin_tone", skeleton.get_meta(&"skin_tone"))
			mesh.set_surface_override_material(surface, material)


## The skin and the undergarments are two layers.
func _paint_body(skeleton: Skeleton3D, on_female: bool) -> void:
	var layer := &"albedo" if slot == &"skin" else &"under"
	var own := her_skin if slot == &"skin" and on_female else texture if texture else skin
	var upper := texture_upper if texture_upper else skin_upper
	for part in BODY_PARTS:
		var mesh: MeshInstance3D = skeleton.get_node(part)
		for surface in mesh.mesh.get_surface_count():
			if not mesh.get_surface_override_material(surface): # An own copy, or everyone would change.
				mesh.set_surface_override_material(surface, mesh.mesh.surface_get_material(surface).duplicate())
			var mat := mesh.get_surface_override_material(surface) as ShaderMaterial
			mat.set_shader_parameter(layer, own)
			if slot == &"skin":
				mat.set_shader_parameter(&"hollow", bones != null)
				mat.set_shader_parameter(&"eyeless", lens)
			if slot == &"under":
				mat.set_shader_parameter(&"under_upper", upper)
	if slot == &"skin": # Also for the eyelids, and hair that is already on.
		skeleton.set_meta(&"skin_tone", swatch)
		skeleton.set_meta(&"hollow", bones != null)
		for mesh: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
			var material := mesh.get_surface_override_material(0) as ShaderMaterial
			if material:
				material.set_shader_parameter(&"skin_tone", swatch)
				if material.shader in [SKIN, SKIN_HOLLOW]:
					material.shader = shader_on(skeleton)


func _paint_face(skeleton: Skeleton3D) -> void:
	var head: MeshInstance3D = skeleton.get_node(^"Body")
	if not head.get_surface_override_material(0):
		head.set_surface_override_material(0, head.mesh.surface_get_material(0).duplicate())
	var material: ShaderMaterial = head.get_surface_override_material(0)
	material.set_shader_parameter(&"paint", texture if texture else skin)
	material.set_shader_parameter(&"lid", swatch if painted_lids else lid if lid.a else null) # Null goes back to skin.
	material.set_shader_parameter(&"dyed_brow", brow)
	material.set_shader_parameter(&"drawn_brows", drawn_brows)


## For the body and clothes. On a skeleton there is no body to fill the clothes, so their insides show too.
static func shader_on(skeleton: Skeleton3D) -> Shader:
	return SKIN_HOLLOW if skeleton.get_meta(&"hollow", false) else SKIN


## The material of whatever on this skeleton has a lens for an eye.
static func lenses(skeleton: Skeleton3D) -> Array[ShaderMaterial]:
	var found: Array[ShaderMaterial] = []
	for mesh: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", false, false):
		var material := mesh.get_surface_override_material(0) as ShaderMaterial if mesh.get_surface_override_material_count() > 0 else null
		if material and material.get_shader_parameter(&"has_lens"):
			found.append(material)
	return found


## The feet are only there while the legs of the body would be. Clothes that hide those bring shoes, and not all shoes stand where bare feet do.
func _attach_bones(skeleton: Skeleton3D, from: PackedScene) -> MeshInstance3D:
	var rest := _attach_skinned(skeleton, from)
	if lens:
		var material: ShaderMaterial = rest.get_surface_override_material(0)
		material.set_shader_parameter(&"has_lens", true)
		if skeleton.has_meta(&"iris"):
			material.set_shader_parameter(&"iris", skeleton.get_meta(&"iris"))
	var feet := _attach_skinned(skeleton, from, "Feet")
	skeleton.remove_child(feet)
	rest.add_child(feet)
	feet.skeleton = ^"../.."
	var legs: Node3D = skeleton.get_node(^"Legs")
	feet.visible = legs.visible
	var follow := func() -> void: feet.visible = legs.visible
	legs.visibility_changed.connect(follow)
	feet.tree_exiting.connect(func() -> void: legs.visibility_changed.disconnect(follow))
	return rest


## `part` is only for a skeleton's feet.
func _attach_skinned(skeleton: Skeleton3D, from := scene, part := "") -> MeshInstance3D:
	var model: Node = from.instantiate()
	var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D").filter(func(own: Node) -> bool: return (own.name == &"Feet") == (part == "Feet"))[0]
	mesh.owner = null
	mesh.get_parent().remove_child(mesh)
	var drape := Drape.add_to(skeleton, model.find_children("*", "Skeleton3D")[0], Drape.LEG if female else Drape.HIS_LEG)
	if drape:
		mesh.tree_exited.connect(drape.queue_free)
	model.free()
	skeleton.add_child(mesh)
	mesh.skeleton = ^".."
	for surface in mesh.mesh.get_surface_count():
		var painted: BaseMaterial3D = mesh.mesh.surface_get_material(surface)
		var material := ShaderMaterial.new() # Keeps bent polygons flat, like the body's.
		material.shader = shader_on(skeleton)
		if on_skin:
			material.set_shader_parameter(&"under", texture if texture else painted.albedo_texture)
			material.set_shader_parameter(&"on_skin", true)
			if skeleton.has_meta(&"skin_tone"):
				material.set_shader_parameter(&"skin_tone", skeleton.get_meta(&"skin_tone"))
		else:
			material.set_shader_parameter(&"albedo", texture if texture else painted.albedo_texture)
		mesh.set_surface_override_material(surface, material)
	return mesh
