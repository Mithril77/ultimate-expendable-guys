class_name Blast
extends Node3D
## An explosion: fire filling the range that kills, smoke out to where the damage ends, and a shock
## wave that stops exactly there. Only for show; Match does the damage. Set the ranges before adding it.

const FIRE: Array[Color] = [Color("ffe9a0"), Color("ffb43c"), Color("f0701e"), Color("b8341a")]
const SMOKE := Color("2b2728")
const FIRE_PUFFS := 34
const SMOKE_PUFFS := 70
const SPREAD_TIME := 0.3

var reach := 7.0
var deadly := 2.6


func _ready() -> void:
	Sfx.play(&"explosion", position, 3.0, reach * 3.0)
	var tween := create_tween().set_parallel()
	var lamp := OmniLight3D.new()
	lamp.light_color = FIRE[1]
	lamp.light_energy = 14.0
	lamp.omni_range = reach * 2.0
	add_child(lamp)
	tween.tween_property(lamp, ^"light_energy", 0.0, 0.7)
	_add_wave(tween)
	for i in FIRE_PUFFS:
		var size := randf_range(0.5, 0.9) * deadly
		_add_puff(tween, randf() * (deadly - size / 2.0), size, FIRE[i % 3], 0.45)
	for i in SMOKE_PUFFS:
		var size := randf_range(0.12, 0.26) * reach
		_add_puff(tween, lerpf(deadly, reach - size / 2.0, sqrt(randf())), size, FIRE[2 + i % 2], 0.12)
	tween.finished.connect(queue_free)


## A see-through ball whose edge shows where the damage ends.
func _add_wave(tween: Tween) -> void:
	var wave := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radial_segments = 24
	ball.rings = 11
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	paint.albedo_color = Color(FIRE[0], 0.35)
	ball.material = paint
	wave.mesh = ball
	wave.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wave.scale = Vector3.ONE * 0.1
	add_child(wave)
	tween.tween_property(wave, ^"scale", Vector3.ONE * reach * 2.0, SPREAD_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(paint, ^"albedo_color:a", 0.0, 0.35).set_delay(SPREAD_TIME * 0.7)


## A chunk of fire that flies `distance` out and turns to smoke after `burn` seconds.
func _add_puff(tween: Tween, distance: float, size: float, color: Color, burn: float) -> void:
	var puff := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radial_segments = 6
	ball.rings = 3
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = color
	ball.material = paint
	puff.mesh = ball
	puff.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	puff.rotation = Vector3(randf(), randf(), randf()) * TAU
	puff.scale = Vector3.ONE * 0.3
	add_child(puff)
	var away := Vector3(randf_range(-1, 1), randf_range(-0.1, 0.9), randf_range(-1, 1)).normalized() * distance
	tween.tween_property(puff, ^"position", away, SPREAD_TIME).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	tween.tween_property(puff, ^"scale", Vector3.ONE * size, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(paint, ^"albedo_color", SMOKE, 0.4).set_delay(burn)
	tween.tween_property(puff, ^"scale", Vector3.ONE * 0.01, 0.8).set_delay(0.5 + randf() * 0.4)
