class_name Splash
extends Node3D
## A potion breaking: lots of little drops flying about as far as it works, and bits of glass. Only for show; Match gives
## the statuses. Set the colour before adding it.

const REACH := 1.0 ## From the nearest part of a body.
const GLASS := Color("bccbc6")
const TIME := 0.6

var color := Color.WHITE


func _ready() -> void:
	Sfx.play(&"potion_splash", position)
	_add_bits(150, 0.022, color, 0.8, 3.2)
	_add_bits(80, 0.03, color.lightened(0.3), 0.5, 2.6)
	_add_bits(14, 0.02, GLASS, 1.0, 3.0)
	get_tree().create_timer(TIME + 0.2).timeout.connect(queue_free)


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
