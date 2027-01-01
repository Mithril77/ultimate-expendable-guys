extends Node3D
## Snow that flies up behind whoever is moving fast over it. Only for show.

const LEAST_SPEED := 5.0

var _sprays: Dictionary[Player, CPUParticles3D] = {}
var _flake := BoxMesh.new()


func _ready() -> void:
	if DisplayServer.get_name() == "headless":
		set_process(false)
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_color = Color("dfe7f1")
	_flake.size = Vector3.ONE * 0.06
	_flake.material = paint


func _process(_delta: float) -> void:
	var game := get_tree().get_first_node_in_group(&"match") as Match
	if game == null or game.map != get_parent():
		return
	for player: Player in game.player_holder.get_children():
		var speed := player.velocity.length()
		var flying := player.is_seen() and player.form in [Player.Form.ALIVE, Player.Form.FINISHED] and speed > LEAST_SPEED and player.skate & Skating.GRIND == 0 and player.ground_below(Player.SOLID_MASK) != null
		if not _sprays.has(player):
			if not flying:
				continue
			_sprays[player] = _make_spray()
			player.tree_exiting.connect(func() -> void:
				_sprays[player].queue_free()
				_sprays.erase(player))
		var spray := _sprays[player]
		spray.emitting = flying
		if flying:
			spray.global_position = player.global_position + Vector3.UP * 0.1
			spray.direction = player.velocity.normalized() + Vector3.UP * 1.4
			spray.initial_velocity_min = speed * 0.15
			spray.initial_velocity_max = speed * 0.45


func _make_spray() -> CPUParticles3D:
	var spray := CPUParticles3D.new()
	spray.mesh = _flake
	spray.amount = 22
	spray.lifetime = 0.6
	spray.spread = 40.0
	spray.scale_amount_min = 0.4
	spray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spray.local_coords = false
	spray.emitting = false
	add_child(spray)
	return spray
