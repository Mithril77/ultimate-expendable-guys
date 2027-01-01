extends Node
## Autoload "Sfx". Plays sounds by name from content/sounds, which tools/build_sounds.py makes.
## Only for show: nothing here may affect the game. Buttons get their clicks by themselves.

const FOLDER := "res://content/sounds/"
const MOST_AT_ONCE := 40
const REPEAT_GAP := 40 ## Milliseconds before the same sound may start again, or a pile of them would blare.
const PITCH_SPREAD := 0.06
const FULL_VOLUME_RANGE := 8.0
const BUS := &"SFX" ## Has its own slider in the settings.
const HEARING_RANGE := 60.0

## Name -> its variants. "punch_hit_2" is a variant of "punch_hit".
var _streams: Dictionary[StringName, Array] = {}
var _last_played: Dictionary[StringName, int] = {}
var _hushed := false


func _ready() -> void:
	for file in ResourceLoader.list_directory(FOLDER):
		if file.get_extension() != "ogg":
			continue
		var stream: AudioStreamOggVorbis = load(FOLDER + file)
		var sound := file.get_basename()
		stream.loop = sound.ends_with("_loop")
		var end := sound.get_slice("_", sound.get_slice_count("_") - 1)
		if end.is_valid_int():
			sound = sound.trim_suffix("_" + end)
		_streams.get_or_add(StringName(sound), []).append(stream)
	get_tree().node_added.connect(_on_node_added)


## Stops everything. Godot reports sounds that are still playing when the game quits as an
## error, so automated runs call this a moment before they do.
func hush() -> void:
	_hushed = true
	for type: String in ["AudioStreamPlayer", "AudioStreamPlayer3D"]:
		for player in get_tree().root.find_children("*", type, true, false):
			player.stop()


## Plays a sound somewhere in the world. Bigger things are at full volume, and heard, from further away.
func play(sound: StringName, at: Vector3, volume_db := 0.0, full_volume_range := FULL_VOLUME_RANGE) -> void:
	if not _may_play(sound):
		return
	var player := AudioStreamPlayer3D.new()
	player.position = at
	player.unit_size = full_volume_range
	player.max_distance = HEARING_RANGE * full_volume_range / FULL_VOLUME_RANGE
	player.pitch_scale = randf_range(1.0 - PITCH_SPREAD, 1.0 + PITCH_SPREAD)
	_start(player, sound, volume_db)


## Plays a sound in the player's ears, for menus and announcements.
func play_flat(sound: StringName, volume_db := 0.0) -> void:
	if _may_play(sound):
		_start(AudioStreamPlayer.new(), sound, volume_db)


## Plays a sound on a character, once `delay` seconds have passed.
func play_later(sound: StringName, on: Player, delay: float) -> void:
	if delay > 0.0:
		await get_tree().create_timer(delay).timeout
	if is_instance_valid(on):
		play(sound, on.global_position + Vector3.UP)


## Starts a sound that goes on until `parent` or the player it returns is freed.
## It comes from `parent` if that is a Node3D.
func loop(sound: StringName, parent: Node) -> Node:
	var player: Node
	if parent is Node3D:
		player = AudioStreamPlayer3D.new()
		player.unit_size = FULL_VOLUME_RANGE
		player.max_distance = HEARING_RANGE
	else:
		player = AudioStreamPlayer.new()
	player.stream = _streams[sound][0]
	player.autoplay = true
	player.bus = BUS
	parent.add_child(player)
	return player


func _may_play(sound: StringName) -> bool:
	if not _streams.has(sound):
		push_error("There is no sound called %s" % sound)
		return false
	var now := Time.get_ticks_msec()
	if _hushed or get_child_count() >= MOST_AT_ONCE or now - _last_played.get(sound, -REPEAT_GAP) < REPEAT_GAP:
		return false
	_last_played[sound] = now
	return true


func _start(player: Node, sound: StringName, volume_db: float) -> void:
	player.stream = _streams[sound].pick_random()
	player.volume_db = volume_db
	player.bus = BUS
	player.finished.connect(player.queue_free)
	add_child(player)
	player.play()


func _on_node_added(node: Node) -> void:
	if node is BaseButton:
		node.pressed.connect(play_flat.bind(&"click"))
	elif node is TabBar:
		node.tab_clicked.connect(play_flat.bind(&"click").unbind(1))
	elif node is LineEdit:
		node.text_changed.connect(play_flat.bind(&"type").unbind(1))
