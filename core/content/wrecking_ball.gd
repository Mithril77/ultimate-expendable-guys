class_name WreckingBall
extends Node3D
## The root of a prop that a ball swings below, see PropDef.swings. Where the ball is comes from the clock, so that it is in the same
## place on every machine. While the round is on, it breaks every prop it touches, and throws and knocks out everyone.

const PIVOT := Vector3(0, 0.45, 0)
const LENGTH := 5.0 ## From there to the middle of the ball: 4 m of chain and its own radius.
const RADIUS := 1.0
const SWING := PI / 3.0 ## To either side.
const PERIOD := 4.0 ## Seconds there and back.
const SPARED_TICKS := 30 ## How long it leaves whoever it just hit alone.
const HIT := preload("res://content/props/wrecking_ball/hit.tres")
const GRAZE := 0.05

var _spared := {} ## Server only. See Match.hit_with_ball().
var _side := 0.0
var _creak: Node

@onready var _swing: Node3D = $Swing


## Where the middle of the ball is, in the prop's scene.
static func ball_at(angle: float) -> Vector3:
	return PIVOT + Vector3.DOWN.rotated(Vector3.RIGHT, angle) * LENGTH


## A box round everywhere it goes.
static func room() -> AABB:
	var wide := sin(SWING) * LENGTH + RADIUS
	var high := PIVOT.y - cos(SWING) * LENGTH + RADIUS
	var low := PIVOT.y - LENGTH - RADIUS
	return AABB(Vector3(-RADIUS, low, -wide), Vector3(RADIUS * 2.0, high - low, wide * 2.0))


## Whether the ball can swing there without touching the map, the start or the finish.
static func has_room(place: Transform3D, map: MapRoot) -> bool:
	var around := place * room()
	var solids := map.solids().filter(func(solid: Dictionary) -> bool: return solid.box.intersects(around))
	var kept := map.protected_cells().map(func(cell: Vector3i) -> AABB: return AABB(Vector3(cell) * Grid.CELL, Vector3.ONE * Grid.CELL))
	for i in 25:
		var middle := place * ball_at(lerpf(-SWING, SWING, i / 24.0))
		for solid: Dictionary in solids:
			if solid.planes.all(func(plane: Plane) -> bool: return plane.distance_to(middle) < RADIUS - GRAZE):
				return false
		for box: AABB in kept:
			if middle.distance_to(middle.clamp(box.position, box.end)) < RADIUS - GRAZE:
				return false
	return true


func _physics_process(_delta: float) -> void:
	if _creak == null: # Not in _ready(), or pictures of it would creak too.
		_creak = Sfx.loop(&"creak_loop", $Swing/Mesh)
	var phase := (NetworkTime.tick + NetworkTime.tick_factor) * NetworkTime.ticktime / PERIOD * TAU
	_swing.rotation.x = sin(phase) * SWING
	var at := global_transform * ball_at(_swing.rotation.x)
	if signf(sin(phase)) != _side: # At its fastest.
		_side = signf(sin(phase))
		Sfx.play(&"heavy_swing", at)
	if not Session.is_online() or not multiplayer.is_server():
		return
	var game: Match = get_tree().get_first_node_in_group(&"match")
	if game.state.phase != MatchState.Phase.FIGHT:
		_spared.clear()
		return
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = SphereShape3D.new()
	query.shape.radius = RADIUS - GRAZE
	query.transform.origin = at
	query.collision_mask = 0b100
	for hit in get_world_3d().direct_space_state.intersect_shape(query):
		if not is_ancestor_of(hit.collider):
			game.smash_prop(hit.collider, get_meta(&"placed_by", 0))
	var heading := global_basis * Vector3.FORWARD * signf(cos(phase))
	game.hit_with_ball(at, heading, HIT, get_meta(&"placed_by", 0), _spared, get_meta(&"prop_id", &""))


## For the preview: everywhere the ball goes.
func zone_mesh() -> Mesh:
	var rings: Array[PackedVector3Array] = []
	var add_ring := func(angle: float, ahead: float, wide: float) -> void:
		var along := Vector3.FORWARD.rotated(Vector3.RIGHT, angle)
		var out := Vector3.DOWN.rotated(Vector3.RIGHT, angle)
		var ring := PackedVector3Array()
		for i in 13:
			var way := TAU * i / 12.0
			ring.append(ball_at(angle) + along * ahead + (Vector3.RIGHT * cos(way) + out * sin(way)) * wide)
		rings.append(ring)
	for i in range(0, 5):
		add_ring.call(-SWING, -cos(i * PI / 8.0) * RADIUS, sin(i * PI / 8.0) * RADIUS)
	for i in range(1, 16):
		add_ring.call(lerpf(-SWING, SWING, i / 16.0), 0.0, RADIUS)
	for i in range(4, -1, -1):
		add_ring.call(SWING, cos(i * PI / 8.0) * RADIUS, sin(i * PI / 8.0) * RADIUS)
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in rings.size() - 1:
		for j in 12:
			for corner: Vector3 in [rings[i][j], rings[i + 1][j], rings[i][j + 1], rings[i][j + 1], rings[i + 1][j], rings[i + 1][j + 1]]:
				tool.add_vertex(corner)
	return tool.commit()
