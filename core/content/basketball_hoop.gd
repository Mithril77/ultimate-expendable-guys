class_name BasketballHoop
extends Area3D
## Forgiving scoring zone on top of a Pig Basketball hoop. Server-only: any pig (awake, knocked out
## or dead) entering the top of the hoop is sucked cleanly through the rim and awards 1 point,
## or 2 points if thrown from at least `two_point_distance` metres away.

@export var scoring_team := 0
@export var two_point_distance := 12.0 ## 3 tiles.
@export var rim_y := 6.0


func _ready() -> void:
	collision_layer = 0
	collision_mask = Pig.LAYER
	monitorable = false
	body_entered.connect(_try_score)


func _physics_process(_delta: float) -> void:
	if not multiplayer.is_server():
		return
	for body in get_overlapping_bodies():
		_try_score(body)


func _try_score(body: Node3D) -> void:
	if not multiplayer.is_server():
		return
	var pig := body as Pig
	if pig == null or pig.def.enemy or pig.linear_velocity.y > 0.2 or pig.global_position.y > rim_y:
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game == null:
		return
	var points := 1
	if pig.thrown_from.is_finite():
		var dist := Vector2(pig.thrown_from.x - global_position.x, pig.thrown_from.z - global_position.z).length()
		if dist >= two_point_distance:
			points = 2
	if game.score_basket(scoring_team, global_position, points):
		# Pull the pig cleanly down through the net once it enters the rim opening.
		pig.global_position = Vector3(global_position.x, minf(pig.global_position.y, rim_y - 0.15), global_position.z)
		pig.linear_velocity = Vector3(0.0, -7.0, 0.0)
