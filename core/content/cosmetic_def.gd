class_name CosmeticDef
extends Resource
## Something worn on the base body, as its own model. One per folder in content/cosmetics.
##
## Build the model in place on the body in its rest pose, feet at the origin. It then
## follows `bone` rigidly.

@export var display_name := ""
@export var slot := &"hair" ## Wearing something replaces whatever is in the same slot.
@export var bone := &"head"
@export var scene: PackedScene

var id := &"" ## The folder name. Set by the Registry.


func attach(skeleton: Skeleton3D) -> BoneAttachment3D:
	var holder := BoneAttachment3D.new()
	skeleton.add_child(holder)
	holder.bone_name = bone
	var model: Node3D = scene.instantiate()
	model.transform = skeleton.get_bone_global_rest(skeleton.find_bone(bone)).affine_inverse() * model.transform
	holder.add_child(model)
	return holder
