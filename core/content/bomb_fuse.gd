class_name BombFuse
extends Node3D
## Root script for bomb and grenade scenes. Once lit it sparks, hisses, and flashes red faster and faster. Only for show.

@export var tip := Vector3(0.14, 0.84, 0.03) ## The end of the fuse.
@export var spark_size := 0.08

var _left := 0.0
var _phase := 0.0
var _spark: MeshInstance3D
var _glow := StandardMaterial3D.new()


func light(seconds: float) -> void:
	_left = seconds
	if _spark:
		return
	_glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_glow.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_glow.albedo_color = Color(1.0, 0.15, 0.05, 0.0)
	$Mesh.material_overlay = _glow
	_spark = MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3.ONE * spark_size
	box.material = StandardMaterial3D.new()
	box.material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	box.material.albedo_color = Color(1.0, 0.85, 0.35)
	_spark.mesh = box
	_spark.position = tip
	var lamp := OmniLight3D.new()
	lamp.light_color = Color(1.0, 0.7, 0.3)
	lamp.omni_range = 3.0
	_spark.add_child(lamp)
	add_child(_spark)
	Sfx.loop(&"fuse_loop", self)


func _process(delta: float) -> void:
	if _spark == null:
		return
	_left -= delta
	_phase += delta * lerpf(8.0, 2.0, clampf(_left / 5.0, 0.0, 1.0)) * TAU
	_glow.albedo_color.a = 0.6 if sin(_phase) > 0.3 else 0.0
	_spark.scale = Vector3.ONE * randf_range(0.5, 1.4)
	_spark.rotation = Vector3(randf(), randf(), randf()) * TAU
