extends TestSuite
## The lobby's tape player.


func test_playlists_hold_their_tracks() -> void:
	var names := Music.playlists()
	check(names[0] == "Shuffle All" and Music.shuffled(0).size() == Music.TRACKS.size(), "the first playlist has every track")
	for i in range(1, names.size()):
		var tracks := Music.shuffled(i)
		check(not tracks.is_empty() and tracks.all(func(t: int) -> bool: return Music.TRACKS[t].artist == names[i]), "%s has only its own tracks" % names[i])


func test_shuffling_again_does_not_repeat_the_last_track() -> void:
	for i in 50:
		check(Music.shuffled(0, 2)[0] != 2, "the same track came twice in a row")
