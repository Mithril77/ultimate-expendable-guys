class_name Player
extends CharacterBody3D
## A character. Movement is server-authoritative with client prediction: all
## movement code must stay inside _rollback_tick, which netfox may re-run.

## NONE: hidden and frozen. GHOST: flying around to place props. ALIVE: fighting. DEAD: a body on the floor.
enum Form { NONE, GHOST, ALIVE, DEAD, FINISHED }
## What a living character's body is doing.
enum Stance { STAND, CROUCH, SLIDE, MANTLE }
enum Step { FORWARD = 1, BACK = 2, LEFT = 4, RIGHT = 8, SPRINT = 16 }

# Movement started out as StreetWizard Hexbrawl's MovementConfig at 0.32 m per stud.
# Metres and seconds. A jump clears a 2 m block; a 4 m wall has to be mantled.
const NAME_SIZE := 26.0 ## Text height of a name NAME_NEAR away, on a 720 pixel high screen.
const NAME_NEAR := 6.0
const NAME_SHRINK := 0.45 ## 1 would shrink like everything else.
const NAME_BIGGEST := 2.0 ## Times NAME_SIZE, right up close.
const NAME_SMALLEST := 15.0 ## Smaller than this the pixel font can't be read.
const NAME_FADES := 35.0 ## Metres away where names start to fade,
const NAME_GONE := 40.0 ## and where they are gone.
const NAME_FOV := 75.0 ## What those distances are for.
const NAME_LIFT := 8.0
const SPEED := 7.0
const SPRINT_SPEED := 10.5
const GHOST_SPEED := 10.0
const GHOST_SPRINT_SPEED := 40.0
const JUMP_SPEED := 13.0 ## 2.4 m high
const GRAVITY := 39.0
const LIMP_GRAVITY := 12.0 ## For bodies and their ragdolls. The living's would yank them down.
const GROUND_ACCEL := 32.0
const SPRINT_ACCEL := 12.0 ## From SPEED up.
const GROUND_BRAKE := 45.0 ## Setting off, and turning back.
const GROUND_TURN := 60.0 ## Sideways, so the faster you go, the wider you turn. Turning costs no speed.
const GROUND_DECEL := 28.0 ## Letting go of the keys.
const GROUND_OVERSPEED_DECEL := 10.0 ## How fast extra momentum bleeds off.
const LIMP_DECEL := 12.0
const AIR_ACCEL := 16.0
const AIR_OVERSPEED_DECEL := 1.0
const CARRY_SPEED := 0.8 ## Share of the normal speed while carrying a body or a chest.
const CHEST := -1 ## In `carrying`, for a chest or pig.
const BOMB := -2 ## And for a bomb, which doesn't slow anyone but is still too heavy to climb with.
const MOUNT := -3 ## And for riding a pony: see Riding.
const COYOTE_TIME := 0.15 ## A jump still works this long after running off an edge.
const JUMP_BUFFER := 0.15 ## And when pressed this long before landing or reaching a ledge.
const WALL_JUMP_SPEED := 12.0 ## 1.8 m up.
const WALL_JUMP_PUSH := 7.0 ## Away from the wall. Speed along it is kept.
const WALL_SLIDE_SPEED := 3.0 ## Falling while pushing into a wall slows down to this,
const WALL_SLIDE_BRAKE := 60.0 ## this quickly.
const WALL_SLIDE_FACING := 0.5 ## How directly you must push into the wall, 1 is dead on.
const WALL_REACH := 0.75 ## From the middle of the body.
const LONG_AGO := -100000 ## A tick, for things that haven't happened.
const FLOOR_SNAP := 0.4 ## Keeps slides on the ground down slopes.

const TANGLE_MASK := 0b10000 ## Areas that slow players down, like barbed wire.
const TANGLE_SPEED := 2.0 ## The fastest anyone gets through them,
const TANGLE_BRAKE := 90.0 ## and how quickly they slow down to that.

const CROUCH_SPEED := 3.2
const SLIDE_MIN_SPEED := 8.5 ## Crouching at this speed or faster slides instead, above normal running.
const SLIDE_START_SPEED := 10.0
const SLIDE_MAX_START_SPEED := 19.0
const SLIDE_BOOST := 1.5 ## Extra speed from starting a slide,
const SLIDE_BOOST_LIMIT := 12.0 ## but never beyond this, or chained slides would keep getting faster.
const SLIDE_MAX_SPEED := 27.0
const SLIDE_END_SPEED := 3.8
const SLIDE_FRICTION := 5.1
const SLIDE_SLOPE_PULL := 31.0
const SLIDE_STEER := 2.5
const SLIDE_COOLDOWN := 0.6

const MANTLE_MIN_HEIGHT := 0.3 ## Ledge height above the feet.
const MANTLE_MAX_HEIGHT := 2.55 ## With a jump, just short of a 5 m stack.
const MANTLE_REACH := 1.5
const MANTLE_LOOKS: Array[float] = [0.15, 0.7, 1.2, 1.7, 2.2] ## Heights above the feet to look for a wall at.
const MANTLE_SIDES: Array[float] = [0.0, -0.3, 0.3] ## And how far to the side.
const MANTLE_FLAT_TOP := 0.95 ## Tops found from above have to be this level, so jumping up a ramp isn't a climb.
const MANTLE_INSET := 0.4
const MANTLE_THIN_INSET := 0.1
const MANTLE_MIN_FLATNESS := 0.53 ## Cosine of the steepest top, 58 degrees.
const MANTLE_FACING := 0.25 ## How directly you must head for the ledge, 1 is dead on.
const MANTLE_BACKWARDS := -0.5 ## Heading further back than this from the aim is backing away.
const MANTLE_MIN_TIME := 0.26 ## For the lowest ledges,
const MANTLE_MAX_TIME := 0.42 ## and for the highest.
const MANTLE_RISE := 0.65 ## Share of the time in which the body gets up to the ledge's height.
const MANTLE_PULL := 0.3 ## When it starts moving in over the ledge.
const MANTLE_EXIT_SPEED := 2.0
const MANTLE_EXIT_SHARE := 0.75 ## Of the running or sprinting speed, if still holding a direction.

const PUT_DOWN_DISTANCE := 0.85 ## Just clear of the carrier.
const TOSS_SPEED := 13.0
const TOSS_HEIGHT := 0.9
const TOSS_AIM_RANGE := 30.0 ## Metres along the crosshair's line that heavy throws look for something to aim at.
const TOSS_AIM_NEAREST := 2.0 ## Closer than this, they just go the way the player looks.

## Knockback lifts people off the floor, or friction would stop them at once.
const KNOCK_LIFT := 2.0
const KNOCK_LIFT_SHARE := 0.25 ## Extra lift per m/s of push.
const LIMP_LIFT := 0.6 ## Share of the lift for the knocked out, who fall more slowly.

const ICE_GRIP := 0.08 ## Share of the normal control on ice.
const STEP_DEADZONE := 0.3 ## How far a stick must lean to count as a held key.
const ICE_FRICTION := 0.1 ## Anything whose physics material has less friction than this is ice.
const BOUNCE_SPEED := 22.0 ## Off a bouncy pad: 6 m high.
const BOUNCE_MIN_FALL := 3.0
const LIMP_BOUNCE_SPEED := 12.2 ## The same height for bodies, who fall more slowly.
const LIMP_REBOUND := 0.15 ## Share of their speed that bodies keep off any other floor or wall,
const LIMP_REBOUND_MIN := 4.0 ## when they hit it at least this fast.
const SPRINGING_SHARE := 0.9 ## Rising at this much of a bounce's speed means still coming off the pad.
const SPRINGING := BOUNCE_SPEED * SPRINGING_SHARE

const JETPACK_UP_ACCEL := 105.0 ## Beats GRAVITY (39.0) by 66 m/s^2 for strong, wild lift.
const JETPACK_MAX_UP := 34.0 ## Much faster than a bouncy pad.
const JETPACK_SIDE_ACCEL := 70.0 ## Strong directional rocket acceleration while holding a move key.
const JETPACK_MAX_SPEED := 36.0 ## High top speed; momentum makes it hard to control.
const JETPACK_CLICK_UP := 14.0 ## Strong initial upward kick on left click.
const JETPACK_CLICK_SIDE := 14.0 ## Strong initial sideways kick on left click while moving.
const JETPACK_CLICK_FUEL := 3.0 ## Extra fuel burst on ignition so tap-spamming still costs fuel.
const JETPACK_BURN_RATE := 25.0 ## Percent of fuel burned per second (4 seconds total).
const PROPANE_UP_ACCEL := 72.0 ## Half the net lift of the rare jetpack (72 - 39 = 33 m/s^2).
const PROPANE_MAX_UP := 18.0
const PROPANE_SIDE_ACCEL := 35.0 ## Half the sideways acceleration of the rare jetpack.
const PROPANE_MAX_SPEED := 19.0
const PROPANE_SPUTTER_SECONDS := 0.18 ## Length of each deterministic sputter window.
const PROPANE_SPUTTER_CHANCE := 0.18 ## Share of windows where the propane jetpack briefly cuts out.

const GRAPPLE_MIN_LENGTH := 1.8 ## Shortest the rope can be reeled in, in metres.
const GRAPPLE_ATTACH_HEIGHT := 1.1 ## Chest height where the rope pulls on the player.
const GRAPPLE_SWING_ACCEL := 26.0 ## Air steering acceleration to pump a swing with WASD.
const GRAPPLE_REEL_SPEED := 11.0 ## How fast holding sprint shortens the rope.
const GRAPPLE_PULL_MAX := 22.0 ## Max speed the rope pulls to take up slack or reel in.
const GRAPPLE_MAX_SPEED := 32.0 ## Speed cap while swinging.
const GRAPPLE_INITIAL_TUG := 6.0 ## Small pull toward the anchor when latching on.
const GRAPPLE_RELEASE_BOOST := 5.5 ## Extra upward kick when jumping off a swing.

const BODY_MEMORY := 128 ## Ticks. Replays never go back this far.
const FLOOR_REACH := 0.35 ## This close to the ground still looks and sounds like standing on it.

const EYE_HEIGHT := 1.5
const LOW_EYE_HEIGHT := 1.05
const HEIGHT := 1.8
const LOW_HEIGHT := 1.3
const SOLID_MASK := 0b101
const NEVER := 0x7fffffff
const CRY_GAP := 300 ## Milliseconds. A hit that also knocks out is one cry, not two.

var player_id := 0
var alive := false
## Synced. Goes up by one per respawn, so clients know to snap, not glide.
var spawn_count := 0
## Synced. What the simulation treats this player as, so replayed ticks agree.
var form := Form.NONE
## Synced for show: how far up the player is looking, in radians.
var look_pitch := 0.0
## The rest is synced too: the simulation reads it back when ticks are replayed.
var stance := Stance.STAND
var jump_held := false
var jump_tick := LONG_AGO ## When jump was last pressed, unless that press has been used.
var wall_slide := Vector3.ZERO ## Which way the wall being slid down faces, or zero.
var steps := 0 ## Movement keys held while free to walk, as Step flags. Synced for show: clients never get each other's input.
var fall_top := 0.0 ## Where the current fall began.
var wall_jumped := false ## Since the feet last touched the ground.
var ground_tick := LONG_AGO ## When the feet were last on the ground, unless they jumped off it.
var slide_ready_tick := 0
var mantle_tick := 0
var mantle_from := Vector3.ZERO
var mantle_to := Vector3.ZERO
var events_taken := 0 ## How many of the server's `_events` have been applied.
var out_until := 0 ## The tick a knocked out player comes round.
var carrying := 0 ## Whose body is on this player's shoulder, CHEST, BOMB, or 0.
var carried_by := 0
var stuck_until := 0 ## The tick a trap lets go of the player.
var speed_scale := 1.0 ## From a status, until `quick_until`.
var quick_until := 0
var air_jump_until := 0 ## While a status lets the player jump again in the air.
var air_jumped := false ## Since the feet last touched the ground.
var inside_until := 0 ## While something has swallowed the player: out of sight, out of reach and not moving.
var jetpack_fuel := -1.0 ## Remaining jetpack fuel (0..100) while holding one, or -1 when not.
var jetpacking := false ## True on ticks where the jetpack is actively firing.
var jetpack_mode := 0 ## 0: none, 1: rare jetpack (click), 2: propane jetpack (auto, weaker, sputters).
var fire_held := false ## Whether fire was held on the previous tick (for jetpack click impulse).
var grapple_active := false ## True while tethered to world geometry on a grapple rope.
var grapple_point := Vector3.ZERO ## World-space anchor point of the active grapple rope.
var grapple_length := 0.0 ## Current rope length in metres.
var skate := 0 ## Flags from Skating while standing on a skateboard, or 0.
var skate_heading := 0.0 ## Which way the board or the pony points, however the player looks.
var skate_spin := 0.0 ## How far rider and board are turned from that by a grab.
var skate_turn := 0.0 ## How fast they are steering round, or spinning in a grab, in radians per second.
var skate_spun := 0.0 ## How far they have spun since taking off.
var crashed := false ## Server only: whether they last fell off the board by hitting something, not by a bad landing.
var fall_damage := 0 ## Server only: what the last landing cost, until Match has dealt it.
var _fall_damage_tick := LONG_AGO ## Server only: so that a replayed landing only costs once.
var skate_touched := 0 ## The last tick in which the wheels were on the ground. Not synced: only the server's judging of tricks reads it.
var skate_charge := 0.0 ## From 0 to 1: how much higher bent knees make the next jump.
var rear := 0.0 ## From 0 to 1: how far the pony stands up on its hind legs.

var _match: Match
var _health := 0 ## As it was in the last snapshot.
var _cried_at := -CRY_GAP
var _spawn_target := 0
var _spawn_transform := Transform3D.IDENTITY
var _spawn_form := Form.NONE
var _spawn_tick := 0
var _spawn_stuck := 0
var _stop_tick := NEVER
var _stop_form := Form.NONE
var _events: Array[Dictionary] = [] ## Server only: everything done to this player so far, as {tick} and any of velocity, out (in ticks), stuck (in ticks), inside (in ticks), quick and air_jump (in ticks), speed_scale, at, carrying and carried_by.
var _seen_spawns := 0
var _body: LimpBody ## Server only: there while knocked out or dead, unless carried.
var _body_events := 0 ## How many of the `_events` it has felt.
var _body_track: Dictionary[int, Array] = {} ## Tick -> where it was and how fast, so that replays agree.
var _body_spot := Vector3.ZERO ## The last place it was with room to get up.
var _ragdoll: Ragdoll
var _limp: Ragdoll ## While knocked out.
var _looks := StatusLooks.new()

@onready var input: PlayerInput = $Input
@onready var visual: CharacterModel = $Visual
@onready var camera_rig: Node3D = $CameraRig
@onready var name_label: Label3D = $NameLabel
## Slightly slimmer than the body and clear of the floor, for checking free space.
var _probe := CapsuleShape3D.new()
## The same for a crouching one.
var _low_probe := CapsuleShape3D.new()
## Just as slim, so that walls beside the body don't count as ground.
var _feet := SphereShape3D.new()

@onready var _shape: CollisionShape3D = $Shape
@onready var _interpolator: TickInterpolator = $TickInterpolator


## Call before adding to the tree.
func setup(id: int, game: Match) -> void:
	player_id = id
	_match = game
	name = str(id)
	set_multiplayer_authority(1)
	$Input.set_multiplayer_authority(id)
	# Park off-stage until the first respawn.
	position = Vector3(0, 100, 0)


func _ready() -> void:
	NetworkTime.after_tick_loop.connect(_after_tick_loop)
	platform_floor_layers = 0 # See _ride().
	_probe.radius = 0.36
	_probe.height = 1.6
	_low_probe.radius = _probe.radius
	_low_probe.height = 1.1
	_feet.radius = _probe.radius
	camera_rig.setup(self)
	visual.setup(self)
	add_child(PlayerSounds.new())
	add_child(_looks)
	_set_sync_schema()


func _set_sync_schema() -> void:
	var sync := $RollbackSynchronizer as RollbackSynchronizer
	sync.set_schema({
		":global_position": NetworkSchemas.vec3f32(),
		":velocity": NetworkSchemas.vec3f32(),
		":rotation": NetworkSchemas.vec3f32(),
		":look_pitch": NetworkSchemas.float16(),
		":spawn_count": NetworkSchemas.uint16(),
		":form": NetworkSchemas.uint8(),
		":stance": NetworkSchemas.uint8(),
		":jump_held": NetworkSchemas.bool8(),
		":jump_tick": NetworkSchemas.int32(),
		":ground_tick": NetworkSchemas.int32(),
		":wall_jumped": NetworkSchemas.bool8(),
		":fall_top": NetworkSchemas.float32(),
		":wall_slide": NetworkSchemas.vec3f16(),
		":steps": NetworkSchemas.uint8(),
		":slide_ready_tick": NetworkSchemas.int32(),
		":mantle_tick": NetworkSchemas.int32(),
		":mantle_from": NetworkSchemas.vec3f32(),
		":mantle_to": NetworkSchemas.vec3f32(),
		":events_taken": NetworkSchemas.int32(),
		":out_until": NetworkSchemas.int32(),
		":stuck_until": NetworkSchemas.int32(),
		":inside_until": NetworkSchemas.int32(),
		":speed_scale": NetworkSchemas.float16(),
		":quick_until": NetworkSchemas.int32(),
		":air_jump_until": NetworkSchemas.int32(),
		":air_jumped": NetworkSchemas.bool8(),
		":carrying": NetworkSchemas.int32(),
		":carried_by": NetworkSchemas.int32(),
		":jetpack_fuel": NetworkSchemas.float32(),
		":jetpacking": NetworkSchemas.bool8(),
		":jetpack_mode": NetworkSchemas.uint8(),
		":fire_held": NetworkSchemas.bool8(),
		":grapple_active": NetworkSchemas.bool8(),
		":grapple_point": NetworkSchemas.vec3f32(),
		":grapple_length": NetworkSchemas.float32(),
		":skate": NetworkSchemas.uint8(),
		":skate_heading": NetworkSchemas.float32(),
		":skate_spin": NetworkSchemas.float32(),
		":skate_charge": NetworkSchemas.float32(),
		":skate_turn": NetworkSchemas.float32(),
		":skate_spun": NetworkSchemas.float32(),
		":rear": NetworkSchemas.float32(),
		"Input:movement": NetworkSchemas.vec3f16(),
		"Input:yaw": NetworkSchemas.float32(),
		"Input:pitch": NetworkSchemas.float16(),
		"Input:jump": NetworkSchemas.bool8(),
		"Input:descend": NetworkSchemas.bool8(),
		"Input:sprint": NetworkSchemas.bool8(),
		"Input:fire": NetworkSchemas.bool8(),
	})


func _exit_tree() -> void:
	if NetworkTime.after_tick_loop.is_connected(_after_tick_loop):
		NetworkTime.after_tick_loop.disconnect(_after_tick_loop)


func is_local() -> bool:
	return player_id == multiplayer.get_unique_id()


## Everyone else still in the round, for the dead to watch.
func others_alive() -> Array[Player]:
	var others: Array[Player] = []
	for id: int in _match.state.players:
		var other := _match.get_player(id)
		if other and other != self and other.alive and other.form == Form.ALIVE:
			others.append(other)
	return others


## The lowest a camera should follow anyone who fell off the map.
func lowest_view() -> float:
	return _match.map.kill_height + 7.0


func surface_sound(collider: Node) -> StringName:
	return _match.sound_material_of(collider)


## What is under any part of the feet, or null in the air. Unlike is_on_floor(), it also works for
## other players, whom clients don't simulate.
func ground_below(mask: int) -> Node:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _feet
	query.collision_mask = mask
	query.exclude = [get_rid()]
	query.transform.origin = global_position + Vector3.UP * (_feet.radius - FLOOR_REACH)
	var hits := get_world_3d().direct_space_state.intersect_shape(query, 1)
	return null if hits.is_empty() else hits[0].collider


## How the legs should move, in m/s, seen from the body: with the ground, or on ice with
## the movement keys, however the player is really sliding.
func stride() -> Vector3:
	if _grip() >= 1.0:
		var local := global_basis.inverse() * velocity
		return Vector3(local.x, 0.0, local.z)
	var way := Vector3(
		signf(steps & Step.RIGHT) - signf(steps & Step.LEFT), 0.0,
		signf(steps & Step.BACK) - signf(steps & Step.FORWARD))
	var pace := CROUCH_SPEED if stance == Stance.CROUCH else SPRINT_SPEED if steps & Step.SPRINT else SPEED
	return way.normalized() * pace * _carry_share()


func _steps_held() -> int:
	var way := input.movement
	var held := 0
	if way.x < -STEP_DEADZONE:
		held |= Step.LEFT
	elif way.x > STEP_DEADZONE:
		held |= Step.RIGHT
	if way.z < -STEP_DEADZONE:
		held |= Step.FORWARD
	elif way.z > STEP_DEADZONE:
		held |= Step.BACK
	if input.sprint and held & Step.FORWARD:
		held |= Step.SPRINT
	return held


func eye_height() -> float:
	return EYE_HEIGHT if stance == Stance.STAND else LOW_EYE_HEIGHT


func apply_data(data: Dictionary) -> void:
	# Before a ragdoll copies what he is wearing.
	visual.set_body(data.outfit.female)
	visual.set_hide_under(data.outfit.get("hide_under", false))
	for slot in Outfit.SLOTS:
		visual.put_on(slot, data.hat if slot == &"hat" else data.outfit[slot])
	if alive and data.health < _health:
		_cry_out()
	_health = data.health
	if alive and not data.alive:
		# Health is left over when a round simply ends.
		stop(Form.DEAD if data.health <= 0 else Form.NONE)
		if data.health <= 0:
			_drop_ragdoll()
			if data.death == MatchState.Death.DISMEMBERED:
				_ragdoll.dismember(hash([player_id, _match.state.round_number]))
			elif data.death == MatchState.Death.BURNED:
				_ragdoll.burn()
			var fell := global_position.y < _match.map.kill_height + 1.0
			Sfx.play(&"fall_death" if fell else &"death", global_position + Vector3.UP * (6.0 if fell else 1.0))
	alive = data.alive
	_looks.follow(data.statuses)
	var held_item: ItemDef = Registry.items.get(data.slots[data.active])
	var held_empty: bool = held_item != null and held_item.uses_ammo and held_item.shots > 0 and int(data.fired[data.active]) >= held_item.shots
	var stowed_slot := _on_back_slot(data)
	var stowed_item: ItemDef = Registry.items.get(data.slots[stowed_slot]) if stowed_slot >= 0 else null
	var stowed_empty: bool = stowed_item != null and stowed_item.uses_ammo and stowed_item.shots > 0 and int(data.fired[stowed_slot]) >= stowed_item.shots
	visual.carry(held_item, stowed_item, held_empty, stowed_empty)
	if _limp: # Items dropped since going down.
		_limp.keep_only([held_item, stowed_item])
	if not data.bomb.is_empty():
		visual.burn(data.bomb.fuse)
	if not data.pig.is_empty():
		visual.hold_pig(data.pig)
	name_label.text = "%s (Builder)" % data.name if _match.state.is_builder(player_id) else data.name
	var team := _match.state.team_of(player_id)
	name_label.modulate = Color(1.0, 0.38, 0.32) if _match.state.rules.has_teams() and team == 0 else Color(0.38, 0.68, 1.0) if _match.state.rules.has_teams() and team == 1 else Color.WHITE
	_shape.set_deferred(&"disabled", not alive and _ragdoll == null)


## The index of the first item in their other slots that shows on their back, or -1. Props are small enough to put away.
func _on_back_slot(data: Dictionary) -> int:
	for i: int in data.slots.size():
		var item: ItemDef = Registry.items.get(data.slots[i])
		if i != data.active and item and item.places == &"":
			return i
	return -1


## Server only. Takes effect on the next simulated tick.
func respawn(where: Transform3D, as_form: Form, hold_seconds := 0.0) -> void:
	_spawn_transform = where
	_spawn_form = as_form
	_spawn_tick = NetworkTime.tick + 1
	_spawn_stuck = _to_ticks(hold_seconds)
	_stop_tick = NEVER
	_spawn_target += 1


func is_stuck() -> bool:
	return form == Form.ALIVE and NetworkTime.tick < stuck_until


func is_knocked_out() -> bool:
	return alive and form == Form.ALIVE and (NetworkTime.tick < out_until or carried_by != 0)


## Dead or at the finish: the player only watches from now on.
func is_spectating() -> bool:
	return form in [Form.DEAD, Form.FINISHED]


func is_inside(tick := NetworkTime.tick) -> bool:
	return form in [Form.ALIVE, Form.DEAD] and tick < inside_until


## Not while on someone's shoulder: those go wherever their carrier goes.
func can_be_swallowed() -> bool:
	return is_settled() and form in [Form.ALIVE, Form.DEAD] and carried_by == 0 and not is_inside()


## Server only. Hides the player at `at` until leave_inside(), or for `seconds` if that never comes.
func go_inside(at: Vector3, seconds: float) -> void:
	add_event({at = at, inside = _to_ticks(seconds), stuck = 0})


## Server only. Puts the player's feet at `at`, flying at `speed` and knocked out for `out_seconds`.
func leave_inside(at: Vector3, speed: Vector3, out_seconds := 0.0) -> void:
	add_event({at = at, velocity = speed, inside = 0, out = _to_ticks(out_seconds)})


## Server only. Starts whatever a status does to movement.
func boost(status: StatusDef) -> void:
	if status.speed_scale != 1.0:
		add_event({speed_scale = status.speed_scale, quick = _to_ticks(status.seconds)})
	if status.double_jump:
		add_event({air_jump = _to_ticks(status.seconds)})


func fits_at(feet: Vector3) -> bool:
	return get_world_3d().direct_space_state.intersect_shape(_probe_at(feet, true), 1).is_empty()


## True for a body that someone could pick up.
func is_limp() -> bool:
	return form == Form.DEAD or is_knocked_out()


func carrier() -> Player:
	return _match.get_player(carried_by) if carried_by != 0 else null


## Server only. See `_events`. Takes effect on the next simulated tick.
func add_event(event: Dictionary) -> void:
	event.tick = NetworkTime.tick + 1
	_events.append(event)


## Where someone this player carries goes, `lift` above the floor.
func put_down_spot(lift := 0.0) -> Vector3:
	var up := Vector3.UP * lift
	if not _is_clear(global_position, up):
		up = Vector3.ZERO
	var ahead := Basis(Vector3.UP, rotation.y) * Vector3.FORWARD * PUT_DOWN_DISTANCE
	return global_position + up + (ahead if _is_clear(global_position + up, ahead) else Vector3.ZERO)


## Server only. Throws the player on the next simulated tick, and knocks them out for `out_seconds`.
func knock_back(push: Vector3, out_seconds := 0.0) -> void:
	var flat := Vector3(push.x, 0, push.z)
	var lift := (KNOCK_LIFT + flat.length() * KNOCK_LIFT_SHARE) * (LIMP_LIFT if out_seconds > 0.0 or is_limp() or not _match.state.players[player_id].alive else 1.0)
	add_event({velocity = flat + Vector3.UP * maxf(lift, push.y), out = _to_ticks(out_seconds)})


## Hides and freezes the player until the next respawn, or leaves their body lying there.
func stop(as_form := Form.NONE) -> void:
	_stop_form = as_form
	# Never change a tick that may already have been simulated and sent.
	_stop_tick = NetworkTime.tick + 1


## Bone -> where it is in the world, limp or not.
func bones() -> Dictionary[int, Transform3D]:
	var limp := _ragdoll if _ragdoll else _limp
	return limp.bone_transforms() if limp else visual.bones()


## What lies there in place of a limp player, or null.
func limp_model() -> Ragdoll:
	return _ragdoll if _ragdoll else _limp


## Whether their body shows on this machine.
func is_seen() -> bool:
	return visual.visible or _ragdoll != null or _limp != null


## How fast they are really going, along with any platform they are riding.
func travel() -> Vector3:
	var speed := velocity
	for platform: FlyingPlatform in get_tree().get_nodes_in_group(FlyingPlatform.GROUP):
		if _is_on(platform, NetworkTime.tick):
			speed += platform.step(NetworkTime.tick) / NetworkTime.ticktime
	return speed


const MUZZLE_SIDE := 0.28 ## Right-hand projectile spawn offset from the centre line.
const MUZZLE_DROP := 0.15 ## Below eye height, matching the held weapon.
const SHOT_AIM_RANGE := 80.0
const PUCK_AT := Vector3(0.6, 0.036, -0.71) ## Where a puck lies while a hockey stick is wound up, seen from the feet.
const PUCK_LIFT := 0.1 ## How much higher it flies off, to clear bumps.
const SHOT_AIM_NEAREST := 2.0 ## Closer than this, fire straight ahead instead of bending sideways.
const MAX_SHOT_BEND := deg_to_rad(15.0) ## Most a close crosshair hit can steer a shot off forward.


## The crosshair's ray starting at this player's eye plane (never behind them at the camera).
func _crosshair_line(aside: float) -> Transform3D:
	var aim := Basis.from_euler(Vector3(look_pitch, rotation.y, 0.0))
	var eyes := global_position + Vector3.UP * eye_height()
	var start := eyes + aim.x * clampf(aside, 0.0, camera_rig.SHOULDER)
	if not _ray(eyes, start).is_empty():
		start = eyes
	return Transform3D(aim, start)


## What the crosshair's line hits first, or nothing.
func _under_crosshair(line: Transform3D) -> Dictionary:
	var far := line.origin - line.basis.z * SHOT_AIM_RANGE
	var query := PhysicsRayQueryParameters3D.create(line.origin, far, SOLID_MASK | collision_layer, [get_rid()])
	return get_world_3d().direct_space_state.intersect_ray(query)


## Where a puck leaves a hockey stick: low in front of the feet, towards whatever is under the crosshair.
## With something in the way down there, like the slope of a ramp, it leaves like any other shot.
func puck_from(aside: float) -> Transform3D:
	var start := global_transform * (PUCK_AT + Vector3.UP * PUCK_LIFT)
	if not _ray(global_position + Vector3.UP * eye_height(), start).is_empty():
		return shot_from(aside)
	var line := _crosshair_line(aside)
	var hit := _under_crosshair(line)
	var goal: Vector3 = line.origin - line.basis.z * SHOT_AIM_RANGE if hit.is_empty() else hit.position
	var way := start.direction_to(goal)
	if start.distance_to(goal) < 1.0 or way.dot(-line.basis.z) < 0.5: # Too close to steer onto.
		way = -line.basis.z
	return Transform3D(Basis.looking_at(way, line.basis.y), start)


## Where a bolt, stone, dart, knife, hat or grenade leaves this player: from the hand/weapon,
## steered onto whatever is under the crosshair within a tight forward cone.
func shot_from(aside: float) -> Transform3D:
	var line := _crosshair_line(aside)
	var eyes := global_position + Vector3.UP * eye_height()
	var muzzle := eyes + line.basis.x * minf(clampf(aside, 0.0, camera_rig.SHOULDER), MUZZLE_SIDE) - line.basis.y * MUZZLE_DROP
	if not _ray(eyes, muzzle).is_empty():
		muzzle = eyes
	var forward := -line.basis.z
	var far := line.origin + forward * SHOT_AIM_RANGE
	var hit := _under_crosshair(line)
	var dir := forward
	if hit.is_empty():
		dir = muzzle.direction_to(far)
	elif line.origin.distance_to(hit.position) >= SHOT_AIM_NEAREST:
		dir = muzzle.direction_to(hit.position)
	var bend := forward.angle_to(dir)
	if bend > MAX_SHOT_BEND:
		dir = forward.slerp(dir, MAX_SHOT_BEND / bend).normalized()
	return Transform3D(Basis.looking_at(dir, line.basis.y), muzzle)


## How fast something this player throws starts out: exactly along `aim`, or running and jumping would throw it off.
## Moving that way already only makes it faster.
func throw_velocity(aim: Vector3, speed: float) -> Vector3:
	return aim * (speed + maxf(velocity.dot(aim), 0.0))


## Where something thrown or slung by hand starts out and how fast, as [position, velocity]: a dart, a slingshot's
## stone, a grenade, or something heavy from the arms.
func throw_of(held: ItemDef, aside: float) -> Array[Vector3]:
	if held.is_dart or held.stone or held.is_grenade:
		var from := shot_from(aside)
		var velocity := throw_velocity(-from.basis.z, Match.GRENADE_THROW_SPEED)
		if held.is_dart or held.stone:
			velocity = -from.basis.z * (Arrow.DART_SPEED if held.is_dart else Arrow.SLINGSHOT_SPEED)
		return [from.origin, velocity]
	var spot := put_down_spot(TOSS_HEIGHT)
	return [spot, throw_velocity(toss_direction(spot, aside), TOSS_SPEED)]


## Which way something heavy leaves this player's arms at `spot`, which are well below the crosshair's line: towards
## whatever is under the crosshair.
func toss_direction(spot: Vector3, aside: float) -> Vector3:
	var line := _crosshair_line(aside)
	var far := line.origin - line.basis.z * TOSS_AIM_RANGE
	var query := PhysicsRayQueryParameters3D.create(line.origin, far, SOLID_MASK | collision_layer, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return spot.direction_to(far)
	return spot.direction_to(hit.position) if line.origin.distance_to(hit.position) > TOSS_AIM_NEAREST else -line.basis.z


const BODY_RADIUS := 0.4
const MELEE_AIM_TURN := deg_to_rad(45.0) ## Most a crosshair target can steer a swing away from facing.
const MELEE_AIM_PITCH := deg_to_rad(65.0) ## Steepest up or down a melee swing tilts.
const MELEE_AIM_MIN := 0.25 ## Closer than this on the crosshair line, converge at reach instead.


func chest_height() -> float:
	return 1.1 if stance == Stance.STAND else 0.75


func body_height() -> float:
	if form == Form.DEAD or is_knocked_out():
		return 0.6
	return 1.8 if stance == Stance.STAND else 1.25


## Origin and aimed direction of a melee swing: at the chest, steered towards whatever
## is under the crosshair (accounting for third-person shoulder offset) within a forward cone.
func melee_from(reach: float, aside: float, level := false) -> Transform3D:
	var chest := global_position + Vector3.UP * chest_height()
	if level:
		return Transform3D(Basis(Vector3.UP, rotation.y), chest)
	var line := _crosshair_line(aside)
	var far := line.origin - line.basis.z * (reach + 1.0)
	var query := PhysicsRayQueryParameters3D.create(line.origin, far, SOLID_MASK | collision_layer, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var focus := line.origin - line.basis.z * reach
	if not hit.is_empty() and line.origin.distance_to(hit.position) >= MELEE_AIM_MIN:
		focus = hit.position
	var to_focus := focus - chest
	if to_focus.length_squared() < 0.001:
		return Transform3D(Basis.from_euler(Vector3(clampf(look_pitch, -MELEE_AIM_PITCH, MELEE_AIM_PITCH), rotation.y, 0.0)), chest)
	var dir := to_focus.normalized()
	var yaw := rotation.y
	if Vector2(dir.x, dir.z).length_squared() > 0.01:
		yaw += clampf(angle_difference(rotation.y, atan2(-dir.x, -dir.z)), -MELEE_AIM_TURN, MELEE_AIM_TURN)
	var pitch := clampf(asin(clampf(dir.y, -1.0, 1.0)), -MELEE_AIM_PITCH, MELEE_AIM_PITCH)
	return Transform3D(Basis.from_euler(Vector3(pitch, yaw, 0.0)), chest)


## False if there is a wall between this player's chest and a point.
func can_reach(point: Vector3) -> bool:
	return _ray(global_position + Vector3.UP * chest_height(), point).is_empty()


## When hurt, killed or knocked out.
func _cry_out() -> void:
	var now := Time.get_ticks_msec()
	if now - _cried_at < CRY_GAP:
		return
	_cried_at = now
	var female: bool = _match.state.players[player_id].outfit.female
	Sfx.play(&"hurt_female" if female else &"hurt_male", global_position + Vector3.UP * eye_height())


func _drop_ragdoll() -> void:
	_clear_ragdoll()
	if _limp: # Already on the floor.
		_ragdoll = _limp
		_limp = null
		_ragdoll.let_go()
	else:
		_ragdoll = visual.drop_ragdoll()


func _clear_ragdoll() -> void:
	if _ragdoll:
		_ragdoll.queue_free()
		_ragdoll = null


## False while a respawn is still waiting to be simulated.
func is_settled() -> bool:
	return spawn_count == _spawn_target


## Server only: how many events have been scheduled on this player so far.
func event_count() -> int:
	return _events.size()


func _rollback_tick(delta: float, tick: int, _is_fresh: bool) -> void:
	wall_slide = Vector3.ZERO
	steps = 0
	jetpacking = false
	# Server decisions are keyed by tick: netfox replays old ticks when late input
	# arrives, and each replay has to reach the same answer.
	if multiplayer.is_server() and spawn_count != _spawn_target and tick >= _spawn_tick:
		spawn_count = _spawn_target
		global_position = _spawn_transform.origin
		velocity = Vector3.ZERO
		form = _spawn_form
		stance = Stance.STAND
		jump_tick = LONG_AGO
		ground_tick = LONG_AGO
		wall_jumped = false
		fall_top = global_position.y
		events_taken = _events.size()
		out_until = 0
		stuck_until = _spawn_tick + _spawn_stuck if _spawn_stuck > 0 else 0
		inside_until = 0
		quick_until = 0
		air_jump_until = 0
		air_jumped = false
		carrying = 0
		carried_by = 0
		jetpack_fuel = -1.0
		jetpacking = false
		jetpack_mode = 0
		fire_held = false
		grapple_active = false
		grapple_point = Vector3.ZERO
		grapple_length = 0.0
		skate = 0
		skate_spin = 0.0
		skate_charge = 0.0
		skate_turn = 0.0
		skate_spun = 0.0
		rear = 0.0
		return
	if multiplayer.is_server() and tick >= _stop_tick:
		form = _stop_form
	if form == Form.NONE:
		velocity = Vector3.ZERO
		grapple_active = false
		return
	var knocked := form != Form.GHOST and _take_events(tick)
	_fit_collision(tick)
	if carried_by != 0:
		grapple_active = false
		_step_carried()
		return
	if is_inside(tick):
		grapple_active = false
		velocity = Vector3.ZERO
		fall_top = global_position.y
		jump_tick = LONG_AGO
		if form == Form.ALIVE:
			rotation.y = input.yaw
			look_pitch = input.pitch
		jump_held = input.jump
		fire_held = input.fire
		return
	var ride := null if form == Form.GHOST else _ride(tick)
	if form == Form.FINISHED and _match.state.rules.race and tick >= stuck_until:
		grapple_active = false
		_coast(delta)
		jump_held = input.jump
		fire_held = input.fire
		return
	if form == Form.FINISHED or form == Form.ALIVE and tick < stuck_until:
		grapple_active = false
		_step_stuck(delta, tick)
		jump_held = input.jump
		fire_held = input.fire
		return
	if form == Form.DEAD or form == Form.ALIVE and tick < out_until:
		grapple_active = false
		_step_limp(delta, tick, knocked)
		jump_held = input.jump
		fire_held = input.fire
		return
	rotation.y = input.yaw
	look_pitch = input.pitch
	if form == Form.GHOST:
		grapple_active = false
		_fly(delta)
		return
	steps = _steps_held()
	if input.jump and not jump_held:
		jump_tick = tick
	if stance == Stance.MANTLE:
		grapple_active = false
		_step_mantle(tick)
	elif grapple_active:
		_step_grapple(delta, tick)
	elif skate:
		Skating.step(self, delta, tick, knocked)
	elif carrying == MOUNT:
		Riding.step(self, delta, tick, knocked)
	else:
		_step_body(delta, tick, knocked)
	_change_rides(ride, tick)
	jump_held = input.jump
	fire_held = input.fire


## Moves along with a flying platform during this tick, or gets shoved by one. Returns the one being ridden.
## They have already moved when this is called, and where they are depends only on the tick.
func _ride(tick: int) -> FlyingPlatform:
	var ridden: FlyingPlatform = null
	for platform: FlyingPlatform in get_tree().get_nodes_in_group(FlyingPlatform.GROUP):
		var step := platform.step(tick)
		if stance == Stance.MANTLE:
			if platform.carries(mantle_to, tick):
				mantle_from += step
				mantle_to += step
				fall_top += step.y
				ridden = platform
			continue
		var riding := _is_on(platform, tick)
		if riding or _is_inside_of(platform):
			add_collision_exception_with(platform.body)
			collision_mask = SOLID_MASK # Whoever else is on it moves along too.
			var hit := move_and_collide(step)
			if hit:
				move_and_collide(hit.get_remainder().slide(hit.get_normal()))
			_fit_collision(tick)
			fall_top += step.y
		# Anyone it would squash against something passes through it instead.
		if not _is_inside_of(platform):
			remove_collision_exception_with(platform.body)
			if riding:
				ridden = platform
	return ridden


func _is_on(platform: FlyingPlatform, tick: int) -> bool:
	return velocity.y < 1.0 and platform.carries(global_position, tick)


func _is_inside_of(platform: FlyingPlatform) -> bool:
	if not platform.is_near(global_position):
		return false
	var query := _probe_at(global_position, stance != Stance.STAND)
	query.collision_mask = platform.body.collision_layer
	return get_world_3d().direct_space_state.intersect_shape(query).any(func(hit: Dictionary) -> bool: return hit.collider == platform.body)


## Speed is relative to the platform while on one, so jumping off keeps its momentum.
func _change_rides(ridden: FlyingPlatform, tick: int) -> void:
	if stance == Stance.MANTLE:
		return
	var now: FlyingPlatform = null
	for platform: FlyingPlatform in get_tree().get_nodes_in_group(FlyingPlatform.GROUP):
		if _is_on(platform, tick + 1):
			now = platform
	if now == ridden:
		return
	if ridden:
		var speed := ridden.step(tick) / NetworkTime.ticktime
		velocity += Vector3(speed.x, maxf(speed.y, 0.0), speed.z)
	if now:
		var speed := now.step(tick) / NetworkTime.ticktime
		velocity -= Vector3(speed.x, 0.0, speed.z)


## Counting them in synced state makes replays apply each one exactly once. Returns true if one was a knock.
func _take_events(tick: int) -> bool:
	var knocked := false
	while multiplayer.is_server() and events_taken < _events.size() and tick >= _events[events_taken].tick:
		var event := _events[events_taken]
		events_taken += 1
		carrying = event.get("carrying", carrying)
		if event.get("carrying", 0) == MOUNT:
			skate_heading = Skating.heading_for(velocity, rotation.y)
			skate_turn = 0.0
			rear = 0.0
		carried_by = event.get("carried_by", carried_by)
		if event.has("at"):
			global_position = event.at
			velocity = Vector3.ZERO
		if event.has("velocity") and form != Form.FINISHED:
			velocity = Vector3(velocity.x + event.velocity.x, event.velocity.y if event.has("at") else maxf(velocity.y, event.velocity.y), velocity.z + event.velocity.z)
			stance = Stance.STAND # Lets go of a ledge.
			knocked = true
		if event.get("out", 0) > 0:
			out_until = event.tick + event.out
		if event.has("stuck"):
			stuck_until = event.tick + event.stuck
		if event.has("inside"):
			inside_until = event.tick + event.inside
		if event.has("quick"):
			speed_scale = event.speed_scale
			quick_until = event.tick + event.quick
		if event.has("air_jump"):
			air_jump_until = event.tick + event.air_jump
		if event.has("jetpack_fuel"):
			jetpack_fuel = event.jetpack_fuel
		if event.has("jetpack_mode"):
			jetpack_mode = event.jetpack_mode
		if event.has("skate"):
			skate = Skating.ON if event.skate else 0
			skate_heading = Skating.heading_for(velocity, rotation.y)
			skate_spin = 0.0
			skate_charge = 0.0
			skate_turn = 0.0
			skate_spun = 0.0
			if event.skate and stance == Stance.MANTLE:
				stance = Stance.CROUCH # Stands up if there is headroom.
		if event.has("grapple"):
			if event.grapple is Vector3:
				grapple_active = true
				grapple_point = event.grapple
				grapple_length = maxf(GRAPPLE_MIN_LENGTH, float(event.get("grapple_length", GRAPPLE_MIN_LENGTH)))
				stance = Stance.STAND
				ground_tick = LONG_AGO
				var chest := global_position + Vector3.UP * GRAPPLE_ATTACH_HEIGHT
				var to_anchor := grapple_point - chest
				if to_anchor.length_squared() > 0.01:
					velocity += to_anchor.normalized() * GRAPPLE_INITIAL_TUG
					if is_on_floor() and velocity.y < 4.5:
						velocity.y = 4.5
			else:
				grapple_active = false
	return knocked


## Swings from `grapple_point` on a rope of `grapple_length` while `fire` is held.
## Releasing `fire` lets go cleanly, jump launches off, sprint reels in, and WASD pumps the swing.
func _step_grapple(delta: float, tick: int) -> void:
	_fit_shape()
	_refresh_floor()
	var jump_wanted := tick - jump_tick <= _to_ticks(JUMP_BUFFER)
	if jump_wanted:
		grapple_active = false
		jump_tick = LONG_AGO
		ground_tick = LONG_AGO
		fall_top = global_position.y
		_move(Vector3(velocity.x, 0.0, velocity.z), maxf(velocity.y + GRAPPLE_RELEASE_BOOST, JUMP_SPEED))
		return
	if not input.fire or input.descend:
		grapple_active = false
		fall_top = global_position.y
		_move(Vector3(velocity.x, 0.0, velocity.z), velocity.y - GRAVITY * delta)
		return
	if stance != Stance.STAND and _has_headroom():
		stance = Stance.STAND
	fall_top = global_position.y
	wall_jumped = false
	air_jumped = false
	if input.sprint:
		grapple_length = maxf(GRAPPLE_MIN_LENGTH, grapple_length - GRAPPLE_REEL_SPEED * delta)
	var chest := global_position + Vector3.UP * GRAPPLE_ATTACH_HEIGHT
	var to_anchor := grapple_point - chest
	var dist := to_anchor.length()
	var vel := velocity
	var grounded := is_on_floor() and velocity.y < SPRINGING
	vel.y -= GRAVITY * delta
	var wish := (Basis(Vector3.UP, input.yaw) * input.movement).limit_length()
	if not wish.is_zero_approx():
		vel += wish * GRAPPLE_SWING_ACCEL * delta
	if grounded and dist < grapple_length - 0.1:
		var flat := _run(Vector3(vel.x, 0.0, vel.z), wish * _top_speed(), _grip() * delta)
		vel = Vector3(flat.x, maxf(vel.y, 0.0), flat.z)
	if dist > 0.01:
		var dir := to_anchor / dist
		var next_dist := (chest + vel * delta).distance_to(grapple_point)
		if next_dist > grapple_length:
			var outward := -vel.dot(dir)
			if outward > 0.0:
				vel += dir * outward
		if dist > grapple_length:
			var stretch := dist - grapple_length
			vel += dir * minf(stretch / delta, GRAPPLE_PULL_MAX)
		elif input.sprint:
			vel += dir * minf(GRAPPLE_REEL_SPEED, dist / delta) * 0.35
	vel = vel.limit_length(GRAPPLE_MAX_SPEED)
	_move(Vector3(vel.x, 0.0, vel.z), vel.y)


## Held by the foot in a trap: can look around and fight, unless knocked out, but not go anywhere.
## Those at the finish just stand there.
func _step_stuck(delta: float, tick: int) -> void:
	rear = 0.0
	if form != Form.FINISHED and tick < out_until:
		stance = Stance.CROUCH
		look_pitch = 0.0
	else:
		if form != Form.FINISHED: # The mouse turns their camera instead.
			rotation.y = input.yaw
			look_pitch = input.pitch
		if _has_headroom():
			stance = Stance.STAND
	jump_tick = LONG_AGO
	fall_top = global_position.y
	_fit_shape()
	_refresh_floor()
	_move(Vector3.ZERO, 0.0 if is_on_floor() else minf(velocity.y, 0.0) - GRAVITY * delta)


## Over the line in a race: nobody steers any more, but they keep the speed they had until it runs out.
func _coast(delta: float) -> void:
	if _has_headroom():
		stance = Stance.STAND
	jump_tick = LONG_AGO
	fall_top = global_position.y
	_fit_shape()
	_refresh_floor()
	var flat := Vector3(velocity.x, 0.0, velocity.z)
	if is_on_floor():
		flat = flat.move_toward(Vector3.ZERO, (Skating.DRAG if skate else LIMP_DECEL * _grip()) * delta)
	if skate:
		Skating.coast(self, delta)
	_move(flat, 0.0 if is_on_floor() and velocity.y <= 0.0 else velocity.y - GRAVITY * delta)


## Server only. Holds the player at `at` for `seconds`, or lets go if that is 0.
func stick(at: Vector3, seconds: float) -> void:
	add_event({at = at, stuck = _to_ticks(seconds)} if seconds > 0.0 else {stuck = 0})


## Goes wherever the carrier goes.
func _step_carried() -> void:
	stance = Stance.CROUCH
	look_pitch = 0.0
	var by := carrier()
	if by:
		global_position = by.global_position
		velocity = by.velocity
	fall_top = global_position.y


## Knocked out: tumbles and falls, whatever the player presses. The server has a real body for it;
## others only guess, with a simple slide, until they hear from it.
func _step_limp(delta: float, tick: int, knocked: bool) -> void:
	fall_top = global_position.y
	stance = Stance.CROUCH # Takes up less room, and stands up afterwards if there is headroom.
	look_pitch = 0.0
	_fit_shape()
	if multiplayer.is_server():
		_follow_body(tick, knocked)
		return
	_refresh_floor(LIMP_BOUNCE_SPEED)
	if is_on_floor() and velocity.y <= -LIMP_REBOUND_MIN: # Landed without quite touching.
		velocity.y *= -LIMP_REBOUND
	var grounded := is_on_floor() and not knocked and velocity.y < LIMP_REBOUND_MIN * LIMP_REBOUND * SPRINGING_SHARE
	var flat := Vector3(velocity.x, 0, velocity.z)
	if grounded:
		flat = flat.move_toward(Vector3.ZERO, LIMP_DECEL * _grip() * delta)
	var rise := 0.0 if grounded else velocity.y if knocked else velocity.y - LIMP_GRAVITY * delta
	_move(flat, rise, LIMP_BOUNCE_SPEED)
	_rebound(Vector3(flat.x, rise, flat.z))


## Server only. Goes wherever the body went during this tick.
func _follow_body(tick: int, knocked: bool) -> void:
	if _body and events_taken > _body_events: # Never true in a replay.
		_body_events = events_taken
		if knocked:
			_body.push(velocity)
			_catch_up(tick)
	if not _body_track.has(tick):
		if _body == null:
			_body = LimpBody.new()
			_body.top_level = true
			add_child(_body)
			var thrown: bool = events_taken > 0 and _events[events_taken - 1].has("at") and _events[events_taken - 1].tick == tick
			_body.place(global_position, rotation.y, thrown)
			_body.push(velocity)
			_body_events = events_taken
			_body_spot = global_position
		_catch_up(tick)
	global_position = _body_track[tick][0]
	velocity = _body_track[tick][1]
	if form == Form.ALIVE and tick + 1 >= out_until: # About to get up.
		global_position = _body_track[tick][2]
	fall_top = global_position.y


## Lagging players are simulated late. Flies the body on to where it would be by now.
func _catch_up(from_tick: int) -> void:
	_note_body(from_tick)
	for tick in range(from_tick + 1, NetworkTime.tick + 1):
		var step := _body.linear_velocity * NetworkTime.ticktime
		if _is_clear(_body.feet(), step, true):
			_body.position += step
			_body.linear_velocity += Vector3.DOWN * LIMP_GRAVITY * NetworkTime.ticktime
		_note_body(tick)


func _note_body(tick: int) -> void:
	var feet := _body.feet()
	if get_world_3d().direct_space_state.intersect_shape(_probe_at(feet, true), 1).is_empty():
		_body_spot = feet
	_body_track[tick] = [feet, _body.linear_velocity, _body_spot]
	_body_track.erase(tick - BODY_MEMORY)


## Server only: the loose body, if there is one.
func loose_body() -> LimpBody:
	return _body


## Bounces a body off whatever it just hit, having moved at `before`.
func _rebound(before: Vector3) -> void:
	for i in get_slide_collision_count():
		var normal := get_slide_collision(i).get_normal()
		var into := -before.dot(normal)
		if into >= LIMP_REBOUND_MIN:
			velocity += normal * maxf(0.0, into * LIMP_REBOUND - velocity.dot(normal))


func _step_body(delta: float, tick: int, knocked: bool) -> void:
	_fit_shape()
	_refresh_floor()
	var grounded := is_on_floor() and not knocked and velocity.y < SPRINGING
	var grip := _grip() if grounded else 1.0
	var wish := (Basis(Vector3.UP, input.yaw) * input.movement).limit_length()
	var fastest := _top_speed() * (speed_scale if tick < quick_until else 1.0)
	var flat := Vector3(velocity.x, 0, velocity.z)
	var rise := 0.0 if grounded else velocity.y if knocked else velocity.y - GRAVITY * delta

	if _is_tangled():
		fastest = minf(fastest, TANGLE_SPEED)
		flat = flat.move_toward(flat.limit_length(TANGLE_SPEED), TANGLE_BRAKE * delta)

	if grounded and _falls_unconscious(tick):
		_step_limp(delta, tick, false)
		return
	# Only counts once going down, and starts over on a wall slide.
	if grounded or velocity.y >= 0.0:
		fall_top = global_position.y

	if grounded:
		ground_tick = tick
	elif knocked or velocity.y > JUMP_SPEED: # Thrown or bounced off the ground.
		ground_tick = LONG_AGO

	if is_on_floor() and not knocked: # Bouncy pads count too.
		wall_jumped = false
		air_jumped = false

	var is_propane := jetpack_mode == 2
	var wants_thrust := jetpack_fuel > 0.0 and (is_propane or input.fire)
	var thrusting := wants_thrust and not (is_propane and _propane_sputters(tick))
	var ignited := thrusting and not is_propane and not fire_held
	if thrusting:
		jetpacking = true
		jetpack_fuel = maxf(0.0, jetpack_fuel - JETPACK_BURN_RATE * delta - (JETPACK_CLICK_FUEL if ignited else 0.0))
		var base_rise := maxf(velocity.y, 0.0) if grounded else velocity.y
		grounded = false
		ground_tick = LONG_AGO
		var kick_up := JETPACK_CLICK_UP if ignited else 0.0
		var up_accel := PROPANE_UP_ACCEL if is_propane else JETPACK_UP_ACCEL
		var max_up := PROPANE_MAX_UP if is_propane else JETPACK_MAX_UP
		rise = minf(base_rise + kick_up + (up_accel - GRAVITY) * delta, max_up)
		if rise >= 0.0:
			fall_top = global_position.y
		if stance != Stance.STAND and _has_headroom():
			stance = Stance.STAND

	if not thrusting:
		# Holding jump doesn't repeat it. Jumping out of a slide keeps the momentum.
		var jump_wanted := tick - jump_tick <= _to_ticks(JUMP_BUFFER)
		if jump_wanted and tick - ground_tick <= _to_ticks(COYOTE_TIME) and _has_headroom():
			grounded = false
			rise = JUMP_SPEED
			jump_tick = LONG_AGO
			ground_tick = LONG_AGO
		elif not grounded and (input.jump or jump_wanted) and _try_mantle(wish, tick):
			return
		elif not grounded and jump_wanted and carrying == 0 and not _is_landing():
			var away := Vector3.ZERO if wall_jumped else _wall_beside()
			if away != Vector3.ZERO:
				flat = flat.slide(away) + away * maxf(flat.dot(away), WALL_JUMP_PUSH)
				rise = WALL_JUMP_SPEED
				wall_jumped = true
				jump_tick = LONG_AGO
			elif tick < air_jump_until and not air_jumped:
				rise = JUMP_SPEED
				air_jumped = true
				jump_tick = LONG_AGO

	var low := grounded and input.descend
	if stance == Stance.SLIDE and not low:
		slide_ready_tick = tick + _to_ticks(SLIDE_COOLDOWN)
	if not low:
		stance = Stance.STAND if stance == Stance.STAND or _has_headroom() else Stance.CROUCH
	elif stance != Stance.SLIDE:
		stance = Stance.CROUCH
		if flat.length() >= SLIDE_MIN_SPEED and tick >= slide_ready_tick:
			stance = Stance.SLIDE
			var boosted := maxf(flat.length(), minf(flat.length() + SLIDE_BOOST, SLIDE_BOOST_LIMIT))
			flat = flat.normalized() * clampf(boosted, SLIDE_START_SPEED, SLIDE_MAX_START_SPEED)

	if thrusting:
		if not wish.is_zero_approx():
			var kick_side := JETPACK_CLICK_SIDE if ignited else 0.0
			var side_accel := PROPANE_SIDE_ACCEL if is_propane else JETPACK_SIDE_ACCEL
			var max_speed := PROPANE_MAX_SPEED if is_propane else JETPACK_MAX_SPEED
			flat = (flat + wish * (kick_side + side_accel * delta)).limit_length(maxf(flat.length(), max_speed))
	elif stance == Stance.SLIDE:
		flat = _slide(flat, wish, grip, delta)
		if flat.length() < SLIDE_END_SPEED:
			stance = Stance.CROUCH
			slide_ready_tick = tick + _to_ticks(SLIDE_COOLDOWN)
	elif grounded:
		flat = _run(flat, wish * (CROUCH_SPEED * _carry_share() if stance == Stance.CROUCH else fastest), grip * delta)
	else:
		if not wish.is_zero_approx():
			flat = flat.move_toward(wish * maxf(fastest, flat.length()), AIR_ACCEL * delta)
		if flat.length() > fastest:
			flat = flat.limit_length(maxf(fastest, flat.length() - AIR_OVERSPEED_DECEL * delta))
		if rise < 0.0 and carrying == 0 and not knocked and not wish.is_zero_approx():
			var away := _wall_beside()
			if wish.normalized().dot(-away) > WALL_SLIDE_FACING:
				wall_slide = away
				fall_top = global_position.y
				rise = maxf(rise, minf(velocity.y + WALL_SLIDE_BRAKE * delta, -WALL_SLIDE_SPEED))

	_fit_shape()
	_move(flat, rise)


## Deterministic per-window sputter for the propane jetpack so rollback replays agree.
func _propane_sputters(tick: int) -> bool:
	var window := tick / maxi(1, _to_ticks(PROPANE_SPUTTER_SECONDS))
	return rand_from_seed(hash([player_id, window, 77]))[0] / float(0xffffffff) < PROPANE_SPUTTER_CHANCE


## Server only. Whether landing now knocks the player out, noting what it costs. The roll depends
## only on the tick, so that replays agree.
func _falls_unconscious(tick: int) -> bool:
	var rules := _match.state.rules
	var tier := rules.fall_tier(fall_top - global_position.y)
	if not multiplayer.is_server() or tier < 0:
		return false
	if absi(tick - _fall_damage_tick) > _to_ticks(0.5): # A replay may land a tick or so apart.
		_fall_damage_tick = tick
		fall_damage = rules.fall_damages[tier]
	if rand_from_seed(hash([player_id, tick]))[0] / float(0xffffffff) >= rules.fall_knockout_chances[tier]:
		return false
	out_until = tick + _to_ticks(rules.knockout_seconds)
	return true


## Whether a jump pressed now had better wait for the ground.
func _is_landing() -> bool:
	return velocity.y < 0.0 and not _ray(global_position + Vector3.UP * 0.1, global_position + Vector3.UP * velocity.y * JUMP_BUFFER).is_empty()


## Which way the nearest wall within reach faces, or zero if there is none.
func _wall_beside() -> Vector3:
	var nearest := INF
	var away := Vector3.ZERO
	for height: float in [0.3, 1.0]:
		var from := global_position + Vector3.UP * height
		for i in 8:
			var hit := _ray(from, from + Vector3.FORWARD.rotated(Vector3.UP, i * PI / 4.0) * WALL_REACH)
			if not hit.is_empty() and absf(hit.normal.y) < 0.3 and from.distance_to(hit.position) < nearest:
				nearest = from.distance_to(hit.position)
				away = Vector3(hit.normal.x, 0, hit.normal.z).normalized()
	return away


func _carry_share() -> float:
	return 1.0 if carrying == 0 or carrying == BOMB else CARRY_SPEED


## Sprinting only works forwards, straight or diagonally.
func _is_tangled() -> bool:
	var query := _probe_at(global_position, stance != Stance.STAND)
	query.collision_mask = TANGLE_MASK
	query.collide_with_areas = true
	query.collide_with_bodies = false
	return not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _top_speed() -> float:
	return (SPRINT_SPEED if input.sprint and input.movement.z < -0.3 else SPEED) * _carry_share()


## Speed builds up and dies down gradually, and steering bends it instead of using it up.
## `grip` is the control the ground gives during this tick.
func _run(flat: Vector3, goal: Vector3, grip: float) -> Vector3:
	var speed := flat.length()
	if goal.is_zero_approx():
		return flat.move_toward(Vector3.ZERO, (GROUND_DECEL if speed < SPRINT_SPEED + 0.15 else GROUND_OVERSPEED_DECEL) * grip)
	if flat.dot(goal) <= 0.0:
		return flat.move_toward(goal, GROUND_BRAKE * grip)
	var turn := GROUND_TURN * grip / speed
	var heading := flat.rotated(Vector3.UP, clampf(flat.signed_angle_to(goal, Vector3.UP), -turn, turn)).normalized()
	var rate := GROUND_ACCEL if speed < SPEED else SPRINT_ACCEL
	if speed > goal.length() + 0.15:
		rate = GROUND_OVERSPEED_DECEL
	return heading * move_toward(speed, goal.length(), rate * grip)


func _move(flat: Vector3, rise: float, bounce := BOUNCE_SPEED) -> void:
	velocity = Vector3(flat.x, rise, flat.z)
	# move_and_slide() assumes a physics frame; netfox ticks are a different length.
	velocity *= NetworkTime.physics_factor
	floor_snap_length = FLOOR_SNAP
	move_and_slide()
	velocity /= NetworkTime.physics_factor
	_try_bounce(rise, bounce)


## Springs back up after coming down on a bouncy pad.
func _try_bounce(rise: float, bounce: float) -> void:
	if rise < -BOUNCE_MIN_FALL and is_on_floor():
		var pad := ground_below(SOLID_MASK) as StaticBody3D
		if pad and pad.physics_material_override and pad.physics_material_override.bounce > 0.0:
			velocity.y = bounce


## How much control the ground gives: 1, or far less on ice.
func _grip() -> float:
	var ground: StaticBody3D = _ray(global_position + Vector3.UP * 0.3, global_position + Vector3.DOWN * 0.3).get("collider") as StaticBody3D
	var icy := ground and ground.physics_material_override and ground.physics_material_override.friction < ICE_FRICTION
	return ICE_GRIP if icy else 1.0


## Slopes speed a slide up or slow it down; friction always slows it.
func _slide(flat: Vector3, wish: Vector3, grip: float, delta: float) -> Vector3:
	var normal := get_floor_normal()
	flat += Vector3(normal.x, 0, normal.z) * normal.y * SLIDE_SLOPE_PULL * delta
	var speed := clampf(flat.length() - SLIDE_FRICTION * grip * delta, 0.0, SLIDE_MAX_SPEED)
	return (flat.normalized() + wish * SLIDE_STEER * delta).normalized() * speed


## Starts climbing if there is a ledge where you're heading, or else where you're facing.
## Nobody can climb with their arms full.
func _try_mantle(wish: Vector3, tick: int) -> bool:
	if carrying != 0:
		return false
	var facing := Basis(Vector3.UP, input.yaw) * Vector3.FORWARD
	if wish.is_zero_approx():
		return _try_climb(facing, tick)
	var along := wish.normalized().dot(facing)
	if along > MANTLE_BACKWARDS and _try_climb(wish.normalized(), tick):
		return true
	return along > 0.3 and along < 0.99 and _try_climb(facing, tick)


func _try_climb(forward: Vector3, tick: int) -> bool:
	var right := forward.cross(Vector3.UP)
	for height in MANTLE_LOOKS:
		for side in MANTLE_SIDES:
			var from := global_position + Vector3.UP * height + right * side
			var wall := _ray(from, from + forward * MANTLE_REACH)
			if wall.is_empty() or absf(wall.normal.y) > 0.3 or forward.dot(-wall.normal) < MANTLE_FACING:
				continue
			# The second, shallower try finds the top of a thin wall.
			for inset: float in [MANTLE_INSET, MANTLE_THIN_INSET]:
				if _try_ledge(wall.position + forward * inset, tick):
					return true
	# The edge of a floor is too thin for those, so look down on it from above.
	for ahead: float in [0.55, 0.9, 1.2, MANTLE_REACH]:
		if _try_ledge(global_position + forward * ahead, tick, MANTLE_FLAT_TOP):
			return true
	return false


func _try_ledge(above: Vector3, tick: int, min_flatness := MANTLE_MIN_FLATNESS) -> bool:
	var feet := global_position
	above.y = feet.y + MANTLE_MAX_HEIGHT
	var ledge := _ray(above, above + Vector3.DOWN * (MANTLE_MAX_HEIGHT - MANTLE_MIN_HEIGHT))
	if ledge.is_empty() or ledge.normal.y < min_flatness:
		return false
	# On a slope the round bottom of the body rests a little above the point it stands on.
	var target: Vector3 = ledge.position + Vector3.UP * (0.02 + 0.4 * (1.0 / ledge.normal.y - 1.0))
	var up := Vector3.UP * (target.y - feet.y)
	# Don't grab a ledge this jump will clear by itself, such as a block.
	if velocity.y > 0.0 and velocity.y * (velocity.y / GRAVITY - NetworkTime.ticktime) / 2.0 > up.y + 0.1:
		return false
	if not _is_clear(feet, up, true) or not _is_clear(feet + up, target - feet - up, true):
		return false
	stance = Stance.MANTLE
	mantle_tick = tick
	mantle_from = feet
	mantle_to = target
	velocity = Vector3.ZERO
	jump_tick = LONG_AGO
	ground_tick = LONG_AGO
	fall_top = target.y
	return true


## Up, and in over the ledge before the rise is quite done, ending in a crouch on top.
func _step_mantle(tick: int) -> void:
	var progress := minf(float(tick - mantle_tick) / _to_ticks(mantle_seconds()), 1.0)
	var pull := clampf(inverse_lerp(MANTLE_PULL, 1.0, progress), 0.0, 1.0)
	# Half eased, so that it runs on into the exit speed.
	global_position = mantle_from.lerp(mantle_to, (pull + smoothstep(0.0, 1.0, pull)) / 2.0)
	global_position.y = lerpf(mantle_from.y, mantle_to.y, smoothstep(0.0, MANTLE_RISE, progress))
	velocity = Vector3.ZERO
	if progress >= 1.0:
		stance = Stance.CROUCH # Stands up next tick if there is headroom.
		var forward := Vector3(mantle_from.x, mantle_to.y, mantle_from.z).direction_to(mantle_to)
		# Stop on top of a thin wall instead of being pushed off the far side.
		var ahead := mantle_to + forward * 0.4
		if not _ray(ahead, ahead + Vector3.DOWN * 0.5).is_empty():
			velocity = forward * (MANTLE_EXIT_SPEED if input.movement.is_zero_approx() else _top_speed() * MANTLE_EXIT_SHARE)


## Higher ledges take longer.
func mantle_seconds() -> float:
	return lerpf(MANTLE_MIN_TIME, MANTLE_MAX_TIME, clampf((mantle_to.y - mantle_from.y) / MANTLE_MAX_HEIGHT, 0.0, 1.0))


func _to_ticks(seconds: float) -> int:
	return roundi(seconds / NetworkTime.ticktime)


func _ray(from: Vector3, to: Vector3) -> Dictionary:
	return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, SOLID_MASK))


func _probe_at(feet: Vector3, low := false) -> PhysicsShapeQueryParameters3D:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _low_probe if low else _probe
	query.collision_mask = SOLID_MASK
	query.transform.origin = feet + Vector3.UP * (0.7 if low else 0.95)
	return query


## Whether a standing or `low` body can move from `feet` by `motion`.
func _is_clear(feet: Vector3, motion: Vector3, low := false) -> bool:
	var query := _probe_at(feet, low)
	query.motion = motion
	return get_world_3d().direct_space_state.cast_motion(query)[0] >= 1.0


func _has_headroom() -> bool:
	return get_world_3d().direct_space_state.intersect_shape(_probe_at(global_position), 1).is_empty()


## The dead, the carried and the swallowed don't get in anyone's way.
func _fit_collision(tick := NetworkTime.tick) -> void:
	var solid := form == Form.ALIVE and carried_by == 0 and not is_inside(tick)
	collision_layer = 2 if solid else 0
	collision_mask = 7 if solid else SOLID_MASK


## Crouching, sliding and climbing make a smaller target.
func _fit_shape() -> void:
	var height := HEIGHT if stance == Stance.STAND else LOW_HEIGHT
	var capsule: CapsuleShape3D = _shape.shape
	if capsule.height != height:
		capsule.height = height
		_shape.position.y = height / 2.0


## Ghosts pass through everything but stay inside the buildable area, so not behind a room's walls.
func _fly(delta: float) -> void:
	var direction := Basis(Vector3.UP, input.yaw) * input.movement
	direction.y = float(input.jump) - float(input.descend)
	velocity = direction.limit_length() * (GHOST_SPRINT_SPEED if input.sprint else GHOST_SPEED)
	var low := Vector3(_match.map.build_min) * Grid.CELL + Vector3(0.5, 0, 0.5)
	var high := Vector3(_match.map.build_max) * Grid.CELL - Vector3(0.5, 2, 0.5)
	global_position = (global_position + velocity * delta).clamp(low, high)
	fall_top = global_position.y


## After a rollback is_on_floor() is stale, so refresh it without moving.
func _refresh_floor(bounce := BOUNCE_SPEED) -> void:
	var kept := velocity
	# Barely any snap: a stale "on floor" must not pull a jumping character down.
	floor_snap_length = 0.05
	velocity = Vector3.ZERO
	move_and_slide()
	velocity = kept
	_try_bounce(kept.y, bounce) # Already close enough to count as landed.


func _after_tick_loop() -> void:
	# Other players aren't simulated here, so take their size from synced state.
	_fit_shape()
	_fit_collision()
	if _body:
		if carried_by != 0 or is_stuck() or is_inside() or form != Form.DEAD and (form != Form.ALIVE or NetworkTime.tick >= out_until):
			_body.queue_free()
			_body = null
		elif not _body_track.has(NetworkTime.tick): # Even if this player's input is late.
			_note_body(NetworkTime.tick)
	var ghost := form == Form.GHOST
	visual.set_ghost(ghost)
	var hidden := is_inside() or carrier() != null and carrier().is_inside()
	var out := is_knocked_out()
	if out and _limp == null:
		_limp = visual.drop_ragdoll(true)
		Sfx.play(&"knockout", global_position + Vector3.UP)
		_cry_out()
	elif not out and _limp:
		if alive and form in [Form.ALIVE, Form.FINISHED]:
			visual.get_up(_limp)
			Sfx.play(&"get_up", global_position + Vector3.UP)
		_limp.queue_free()
		_limp = null
	# The ragdoll takes over the moment you die, even if `form` hasn't caught up.
	visual.visible = (ghost or form in [Form.ALIVE, Form.FINISHED] and alive) and not out and not hidden and not (is_local() and camera_rig.is_inside_head())
	_looks.visible = not hidden
	_looks.position.y = 0.4 if out else 0.9 if stance == Stance.STAND else 0.65
	for body: Ragdoll in [_limp, _ragdoll]:
		if body:
			body.visible = not hidden
	name_label.visible = (ghost or form in [Form.ALIVE, Form.FINISHED] and carried_by == 0) and not hidden and not is_local()
	if name_label.visible:
		_size_name()
	if _seen_spawns != spawn_count:
		_seen_spawns = spawn_count
		_interpolator.teleport()
		_clear_ragdoll()
		if is_local():
			# Start each round facing the middle of the map.
			input.yaw = atan2(global_position.x, global_position.z)
			input.pitch = 0.0


## Names are drawn at the size they show on screen, so that they stay sharp. Far away they shrink
## slower than everything else, and then fade out.
func _size_name() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	var zoom := tan(deg_to_rad(camera.fov) / 2.0)
	# A scope brings names closer too.
	var away := camera.global_position.distance_to(name_label.global_position) * zoom / tan(deg_to_rad(NAME_FOV) / 2.0)
	var alpha := clampf((NAME_GONE - away) / (NAME_GONE - NAME_FADES), 0.0, 1.0)
	name_label.modulate.a = alpha
	name_label.outline_modulate.a = alpha
	var height := float(get_viewport().size.y)
	var size := clampf(NAME_SIZE * pow(NAME_NEAR / maxf(away, 0.1), NAME_SHRINK), NAME_SMALLEST, NAME_SIZE * NAME_BIGGEST) * height / 720.0
	name_label.font_size = maxi(roundi(size), 1)
	name_label.outline_size = maxi(roundi(size / 4.0), 2)
	name_label.pixel_size = 2.0 * zoom / height # One pixel of text to one of screen.
	name_label.offset = Vector2(0, NAME_LIFT * height / 720.0) # Room for a health bar.
