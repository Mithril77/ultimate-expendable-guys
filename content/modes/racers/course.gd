extends Node3D
## The way down a race map: level stretches at whole tiles, where traps can go, joined by slopes. Travel is toward -Z.
## Each map's own script extends this with its ground, its obstacles and its surroundings.

const Kit := preload("res://content/modes/racers/kit.gd")
const Lights := preload("res://content/modes/racers/start_lights.gd")
const Footing := preload("res://content/maps/frostfall_surf/footing.gd")
const PAINT := preload("res://content/maps/downtown_dash/paint.png")
const DARK := Color("2b2d33")
const SPARE := 0.6 ## How far above the ground the bottom of a building piece may be and still count as touching it.

## From the top down: [length, drop] in metres. Those without a drop are level.
var profile: Array[Array] = []
var from := 24.0 ## Where it begins, in Z,
var top := 0.0 ## and how high that is.
var soften := 0.0 ## How far to either side of a bend in the profile it is rounded off.
var kit: Kit


## How high the profile is at this Z.
func height(z: float) -> float:
	if soften == 0.0:
		return _sharp(z)
	var sum := 0.0
	for i in 5:
		sum += _sharp(z + soften * (i - 2) / 2.0)
	return sum / 5.0


func _sharp(z: float) -> float:
	var y := top
	var at := from
	for part in profile:
		if z >= at - part[0]:
			return y - part[1] * maxf(at - z, 0.0) / part[0]
		at -= part[0]
		y -= part[1]
	return y


## Every level stretch, or every slope, as [from, to, height at the top].
func stretches(level: bool) -> Array[Array]:
	var found: Array[Array] = []
	var y := top
	var at := from
	for part in profile:
		if (part[1] == 0.0) == level:
			found.append([at, at - part[0], y])
		at -= part[0]
		y -= part[1]
	return found


func ground(_x: float, z: float) -> float:
	return height(z)


## Standing on the ground here, square to it, with -Z ahead after turning by `yaw`.
func on_ground(x: float, z: float, yaw := 0.0) -> Transform3D:
	var reach := 0.8
	var up := Vector3(ground(x - reach, z) - ground(x + reach, z), 2.0 * reach, ground(x, z - reach) - ground(x, z + reach)).normalized()
	var right := Vector3.FORWARD.rotated(Vector3.UP, yaw).cross(up).normalized()
	return Transform3D(Basis(right, up, right.cross(up)), Vector3(x, ground(x, z), z))


## A long bar to grind on. Its collision goes down to the ground, because grinding looks for a side below the edge.
func rail(place: Transform3D, long: float, tall: float, tint: Color) -> void:
	kit.box(&"paint", place, Vector3(0, tall - 0.12, 0), Vector3(0.24, 0.12, long), tint)
	for i in 3:
		kit.box(&"paint", place, Vector3(0, 0, (i - 1) * (long / 2.0 - 0.3)), Vector3(0.12, tall - 0.12, 0.12), DARK)
	kit.solid_box(place, Vector3.DOWN * 0.2, Vector3(0.24, tall + 0.2, long))


## How far down something standing here has to go so that no gap shows under it where the ground falls away. It reaches from `near`
## to `far` in the Z of `place`.
func depth(place: Transform3D, wide: float, near: float, far: float) -> float:
	var gap := 0.0
	for i in 5:
		for j in 9:
			var at := place * Vector3((i / 4.0 - 0.5) * wide, 0.0, lerpf(near, far, j / 8.0))
			gap = maxf(gap, at.y - ground(at.x, at.z))
	return gap / place.basis.y.normalized().y + 0.4


## A wedge that rises ahead. Its origin is the middle of its foot.
func wedge(look: StringName, place: Transform3D, wide: float, long: float, tall: float, tint := Color.WHITE) -> void:
	var half := wide / 2.0
	var deep := depth(place, wide, 0.0, -long)
	var corners := PackedVector3Array([Vector3(-half, -deep, 0), Vector3(half, -deep, 0), Vector3(half, -deep, -long), Vector3(-half, -deep, -long),
		Vector3(-half, 0, 0), Vector3(half, 0, 0), Vector3(half, tall, -long), Vector3(-half, tall, -long)])
	kit.block(look, place, corners, tint)
	kit.solid(place, corners)


## Two posts and a beam right across, with chequers on it and on the ground. `half` is how far its posts are from the middle.
func gate(z: float, half: float, tint: Color, middle := 0.0) -> void:
	var y := height(z)
	var place := Transform3D(Basis.IDENTITY, Vector3(middle, y, z))
	for side: int in [-1, 1]:
		kit.box(&"paint", place, Vector3(side * half, 0, 0), Vector3(0.5, 7.2, 0.5), DARK)
		kit.solid_box(place, Vector3(side * half, 0, 0), Vector3(0.5, 7.2, 0.5))
	kit.box(&"paint", place, Vector3(0, 5.6, 0), Vector3(half * 2.0, 1.6, 0.3), tint)
	var count := roundi(half * 2.0 / 0.8)
	for i in count:
		for row in 2:
			var shade := Color.WHITE if (i + row) % 2 else DARK
			var x := (i + 0.5) * 0.8 - count * 0.4
			kit.box(&"paint", place, Vector3(x, 5.6 + row * 0.4, 0), Vector3(0.8, 0.4, 0.36), shade)
			if absf(x) < half - 0.4:
				kit.ground(&"paint", [place * Vector3(x - 0.4, 0.03, row * 0.8), place * Vector3(x + 0.4, 0.03, row * 0.8),
					place * Vector3(x + 0.4, 0.03, row * 0.8 - 0.8), place * Vector3(x - 0.4, 0.03, row * 0.8 - 0.8)], shade)


## Lamps on the back of the beam of a gate, that count down to the start.
func start_lights(z: float, middle := 0.0) -> void:
	var lights := Lights.new()
	lights.position = Vector3(middle, height(z) + 6.9, z + 0.35)
	add_child(lights)


## The walls that keep everyone in, which nothing can be built on.
func barrier(at: Vector3, size: Vector3) -> void:
	var collision := kit.solid_box(Transform3D(Basis.IDENTITY, at), Vector3.DOWN * size.y / 2.0, size)
	collision.add_to_group(FlatSurfaces.RULES_ONLY)
	collision.add_to_group(FlatSurfaces.BULK)


## Makes this build-friendly: anything fits in a tile that the ground passes through or nearly reaches, as on Frostbite Run, and traps can stand on the
## level parts. `half` is how far to either side of `middle` that goes, and `flat_half` how far the level parts are flat.
func add_footing(half: float, flat_half: float, spare := 0.0) -> void:
	var levels := stretches(true)
	for level in levels:
		for z in range(int(level[1] + spare), int(level[0] - spare)):
			var left := ceili(maxf(middle(z), middle(z + 1)) - flat_half)
			var right := floori(minf(middle(z), middle(z + 1)) + flat_half)
			var box := kit.solid_box(Transform3D.IDENTITY, Vector3((left + right) / 2.0, level[2] - 1.0, z + 0.5), Vector3(right - left, 1.0, 1.0))
			box.disabled = true # The ground itself is what people stand on.
			box.add_to_group(FlatSurfaces.BULK) # Only for what needs a flat surface. The rest just has to touch the ground.
	var footing := StaticBody3D.new()
	footing.name = "Footing"
	footing.collision_layer = 0
	footing.collision_mask = 0
	add_child(footing)
	var last: float = levels[-1][0]
	var plates: Array[Dictionary] = [{}, {}, {}]
	for z in range(int(last), 0):
		var row := middle(z + 0.5)
		for x in range(floori(row - half), ceili(row + half)):
			for spot: Vector2 in [Vector2(0.05, 0.05), Vector2(0.95, 0.05), Vector2(0.5, 0.5), Vector2(0.05, 0.95), Vector2(0.95, 0.95)]:
				var at := Vector3(x + spot.x, 0.0, z + spot.y)
				at.y = ground(at.x, at.z) + 0.001 # So that level ground is in the tile on top of it.
				for i in Footing.TILES.size():
					for above: float in [0.0, SPARE]:
						plates[i][Vector3i(((at + Vector3.UP * above) / Footing.TILES[i]).floor())] = true
	for i in Footing.TILES.size():
		for tiles in Footing._merged(plates[i]):
			var shape := BoxShape3D.new()
			var size := tiles.size * Footing.TILES[i]
			shape.size = Vector3(size.x - Footing.INSET * 2.0, Footing.THICK, size.z - Footing.INSET * 2.0)
			var collision := CollisionShape3D.new()
			collision.shape = shape
			collision.position = tiles.position * Footing.TILES[i] + Vector3(size.x / 2.0, Footing.LIFT + Footing.THICK / 2.0, size.z / 2.0)
			collision.disabled = true
			collision.add_to_group(FlatSurfaces.RULES_ONLY)
			footing.add_child(collision)


## Where the middle of the way down is, in X.
func middle(_z: float) -> float:
	return 0.0
