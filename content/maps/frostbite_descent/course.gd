@tool
extends "res://content/maps/frostfall_surf/course.gd"
## One long winding track, with a flat shelf halfway and gaps near the bottom.


func _init() -> void:
	tracks = [
		{shape = Shape.CURVE, x = 0.0, half = 5.5, bend = 13.0, from = 148.0, to = 8.0, top = 40.0, drop = 18.0, gaps = []},
		{shape = Shape.CURVE, x = 0.0, half = 5.5, bend = 13.0, from = -8.0, to = -152.0, top = 20.0, drop = 17.0,
			gaps = [[-101.0, -104.0, 0.5], [-117.0, -120.5, 0.5], [-134.0, -138.0, 0.5]]},
	]


func _furnish() -> void:
	# From the ice to the front corners of the runners' tower.
	for hand: int in [-1, 1]:
		_wall(Vector3(hand * 5.6, 40, 152), Vector3.BACK, 8.0, 1.0)
	# Round the finish, as on Frostbite Run.
	_walls(Vector3(0, 0, -162), Vector2(16, 20), -1, 1.25, 7.0)
