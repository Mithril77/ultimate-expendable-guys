extends "res://content/maps/dust_gulch/starting_weapons.gd"
## The same for the cells under the Coliseum.

const Arena := preload("res://content/maps/coliseum/arena.gd")
const MIDDLE := Vector3(0, 0, 3.2) ## Of a cell, and where its player starts.


func rooms() -> Array[Transform3D]:
	var found: Array[Transform3D] = []
	for i in Arena.CELLS:
		found.append(Arena.place_of(i).translated_local(MIDDLE))
	return found


func table() -> Vector3:
	return Arena.TABLE - MIDDLE
