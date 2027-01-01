# Lobby tape player

**Task:** a black VFD radio in the lobby that plays the five poster bands' tracks for everyone.

**Decisions**
- The server picks tracks and keeps time by the clock, not by its own audio; each machine plays its own copy. Late joiners get the elapsed time.
- The change sound plays first, then the track starts as it ends (owner asked for the sound at each start; the order was Claude's pick).
- Music goes on during matches, but can only be changed at the tape player, in the lobby. The server checks that whoever asks is near it.
- "Music" is an audio bus (`default_bus_layout.tres`) with its own slider. Everything that `Sfx` plays is on the "SFX" bus, which has one too. Tracks are at -8 LUFS, loud on purpose: the owner wants players to turn them down. A limiter on the Master bus keeps them from crackling together with the sound effects.
- It stands near the end of the long table with a cassette per band in front of it (`tapes()` in `tools/build_maps.py`; a new band needs a line in `TAPES`). Two cans and a potion made room for it.
- Play, pause and stop are synced, and pause holds the track for everyone. The menu is laid out like the model; change both together.

**Files:** `core/match/music.gd`, `core/ui/tape_menu.gd`, `core/ui/vfd.gdshader`, `content/maps/lobby/tape_deck.*`, `tape_player()` in `tools/build_maps.py` and `tools/build_ui.py`, `content/music/`, `tests/test_music.gd`.

**State:** works between two local copies: joining mid-track or while paused, pausing, choosing and stopping from a client, the next track, and going into a match. Nobody has listened to it in the game yet.

**Adding a track:** an Ogg at -8 LUFS in `content/music/` and a line in `Music.TRACKS`. A new artist gets a playlist by itself.
