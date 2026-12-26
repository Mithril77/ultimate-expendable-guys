class_name CosmeticDef
extends Resource
## Something worn on the base body, as its own model. One per folder in content/cosmetics.
##
## Build the model in place on the body in its rest pose, feet at the origin. It then
## follows `bone` rigidly, or bends with the body if `bone` is empty and it has the
## body's skeleton.

const SKIN := preload("res://core/player/model/skin.gdshader")

@export var display_name := ""
@export var slot := &"hair" ## hair, hat, upper (shirt and gloves) or lower (pants and shoes). Wearing something replaces whatever is in the same slot.
@export var bone := &"head"
@export var scene: PackedScene
@export var hides: Array[StringName] = [] ## Parts of the body it covers completely, so they can't poke through: Torso, Legs.

var id := &"" ## The folder name. Set by the Registry.


## Returns the node to free to take it off again.
func attach(skeleton: Skeleton3D) -> Node3D:
	for part in hides:
		(skeleton.get_node(NodePath(part)) as Node3D).hide()
	if bone == &"":
		return _attach_skinned(skeleton)
	var holder := BoneAttachment3D.new()
	skeleton.add_child(holder)
	holder.bone_name = bone
	var model: Node3D = scene.instantiate()
	model.transform = skeleton.get_bone_global_rest(skeleton.find_bone(bone)).affine_inverse() * model.transform
	holder.add_child(model)
	return holder


func _attach_skinned(skeleton: Skeleton3D) -> MeshInstance3D:
	var model: Node = scene.instantiate()
	var mesh: MeshInstance3D = model.find_children("*", "MeshInstance3D")[0]
	mesh.owner = null
	mesh.get_parent().remove_child(mesh)
	model.free()
	skeleton.add_child(mesh)
	mesh.skeleton = ^".."
	for surface in mesh.mesh.get_surface_count():
		var painted: BaseMaterial3D = mesh.mesh.surface_get_material(surface)
		var material := ShaderMaterial.new() # Keeps bent polygons flat, like the body's.
		material.shader = SKIN
		material.set_shader_parameter(&"albedo", painted.albedo_texture)
		mesh.set_surface_override_material(surface, material)
	return mesh
