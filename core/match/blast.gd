class_name Blast
extends Node3D
## An explosion: a flash, chunks of fire that turn to smoke, and a light. Only for show; Match does the damage.

const FIRE: Array[Color] = [Color("ffe9a0"), Color("ffb43c"), Color("f0701e"), Color("b8341a")]
const SMOKE := Color("2b2728")
const PUFFS := 40


func _ready() -> void:
	var lamp := OmniLight3D.new()
	lamp.light_color = FIRE[1]
	lamp.light_energy = 12.0
	lamp.omni_range = 14.0
	add_child(lamp)
	var tween := create_tween().set_parallel()
	tween.tween_property(lamp, ^"light_energy", 0.0, 0.5)
	for i in PUFFS:
		var puff := MeshInstance3D.new()
		var ball := SphereMesh.new()
		ball.radial_segments = 6
		ball.rings = 3
		var paint := StandardMaterial3D.new()
		paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paint.albedo_color = FIRE[i % FIRE.size()]
		ball.material = paint
		puff.mesh = ball
		puff.rotation = Vector3(randf(), randf(), randf()) * TAU
		puff.scale = Vector3.ONE * 0.3
		add_child(puff)
		var away := Vector3(randf_range(-1, 1), randf_range(-0.2, 1), randf_range(-1, 1)).normalized() * randf_range(0.6, 3.2)
		var size := randf_range(0.5, 1.5)
		tween.tween_property(puff, ^"position", away, 0.35).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
		tween.tween_property(puff, ^"scale", Vector3.ONE * size, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tween.tween_property(paint, ^"albedo_color", SMOKE, 0.4).set_delay(0.3)
		tween.tween_property(puff, ^"position", away * 1.3 + Vector3.UP, 0.7).set_delay(0.35)
		tween.tween_property(puff, ^"scale", Vector3.ONE * 0.01, 0.6).set_delay(0.4 + randf() * 0.25)
	tween.finished.connect(queue_free)
