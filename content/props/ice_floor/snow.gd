extends "res://content/maps/frostfall_surf/snow_cover.gd"
## The same snow as on the ice maps, on a single tile. Only for show.

const NEAR := 4.0 ## Metres from the middle. Anything further off can't touch it.
const WIDTH := 4.375 ## As far as the ice overhangs, in whole pixels. Where two tiles overlap they draw the same.
const TOP := 0.148 ## Of what is solid.


func _ready() -> void:
	if can_process(): # Or it is only a picture or a preview.
		area = Rect2(Vector2(global_position.x, global_position.z) - Vector2.ONE * WIDTH / 2.0, Vector2.ONE * WIDTH)
		super()
	else:
		set_process(false)


func _cover() -> void:
	($Layer as MeshInstance3D).set_surface_override_material(0, _make_material(true))


func _is_used() -> bool:
	return true


func _is_near(thing: Node3D) -> bool:
	return thing.global_position.distance_squared_to(global_position) < NEAR * NEAR


func ground_at(at: Vector2) -> float:
	return global_position.y + TOP if area.grow(PLAYER_RADIUS).has_point(at) else -INF
