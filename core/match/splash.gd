class_name Splash
extends Node3D
## A potion breaking: drops of it flying about, a mist that fills the range it works in, and bits of glass. Only for show; Match gives
## the statuses. Set the colour before adding it.

const REACH := 2.5
const GLASS := Color("bccbc6")
const TIME := 0.7

var color := Color.WHITE


func _ready() -> void:
	Sfx.play(&"potion_splash", position)
	_add_bits(70, 0.055, color, 3.0, 6.5)
	_add_bits(30, 0.09, color.lightened(0.3), 1.5, 4.5)
	_add_bits(12, 0.04, GLASS, 2.0, 5.0)
	var mist := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radial_segments = 24
	ball.rings = 11
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	paint.albedo_color = Color(color, 0.2)
	ball.material = paint
	mist.mesh = ball
	mist.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mist.scale = Vector3.ONE * 0.2
	add_child(mist)
	var tween := create_tween().set_parallel()
	tween.tween_property(mist, ^"scale", Vector3.ONE * REACH * 2.0, 0.2).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(paint, ^"albedo_color:a", 0.0, 0.5).set_delay(0.15)
	tween.tween_callback(queue_free).set_delay(TIME + 0.2)


func _add_bits(count: int, size: float, tint: Color, slowest: float, fastest: float) -> void:
	var ball := SphereMesh.new()
	ball.radius = size
	ball.height = size * 2.0
	ball.radial_segments = 6
	ball.rings = 3
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = tint
	ball.material = paint
	var bits := CPUParticles3D.new()
	bits.mesh = ball
	bits.amount = count
	bits.lifetime = TIME
	bits.one_shot = true
	bits.explosiveness = 1.0
	bits.direction = Vector3.UP
	bits.spread = 85.0
	bits.initial_velocity_min = slowest
	bits.initial_velocity_max = fastest
	bits.scale_amount_min = 0.5
	var shrink := Curve.new()
	shrink.add_point(Vector2(0.0, 1.0))
	shrink.add_point(Vector2(0.5, 0.9))
	shrink.add_point(Vector2(1.0, 0.0))
	bits.scale_amount_curve = shrink
	add_child(bits)
	bits.emitting = true
