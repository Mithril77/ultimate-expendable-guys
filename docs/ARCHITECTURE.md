# Architecture

One player hosts and is the server. Playing alone is hosting too, on a server closed to others (`Session.play_alone()`), and `Session.host()` swaps its connection for an open one without restarting the match state. Everyone, host included, runs the same `core/main.tscn`.

```
LOBBY -> PICK -> PLACE -> FIGHT -> SCORE -> (next round: PICK) ... -> MATCH_OVER -> LOBBY
```

| File | Job |
|---|---|
| `core/session.gd` (autoload `Session`) | Connect, host, leave. The only place that knows the transport |
| `core/content/registry.gd` (autoload `Registry`) | Finds props, items, maps, game modes and cosmetics by folder |
| `core/match/match_state.gd` | The rules, as plain data |
| `core/match/match.gd` | Runs the rules on the server, sends snapshots, builds the scene from them |
| `core/match/debris.gd` | Breaks a destroyed prop's model into falling bits |
| `core/match/objectives/` | When a fight ends and who scores |
| `core/match/build_controller.gd` | Placing props, and the overhead camera |
| `core/match/item_controller.gd` | Turns clicks and keys into requests to swap, pick up and use items |
| `core/player/` | Movement, input and camera |
| `core/sfx.gd` (autoload `Sfx`) | Plays sounds by name from `content/sounds`, and gives every button its clicks |
| `core/match/match_sounds.gd`, `core/player/player_sounds.gd` | Sounds for whatever changes in the match, and for how a player moves |
| `core/match/music.gd` | What the lobby's tape player plays, and the list of tracks. To add one, put an Ogg at -16 LUFS in `content/music` and a line in `TRACKS` |
| `core/content/outfit.gd` | What a player chose to wear, saved on their machine and checked by the server |
| `core/content/collection.gd` | Which cosmetics a player owns and their unopened loot chests, saved on their machine. The server does not check it yet |
| `core/ui/prop_tray.gd` | The dice tray players pick props from |
| `core/ui/website/` | The website on the lobby's laptop, where the host sets up and starts a match |
| `core/ui/arcade/` | The arcade machine in the lobby. A game extends `ArcadeGame` and is listed in `Arcade.GAMES` |
| `core/ui/` | Outfit screen and HUD |

## What travels over the network

- **Match state:** a full reliable snapshot after every change. It is small, and it makes late joining work with no extra code.
- **Movement:** netfox rollback at 30 ticks a second. Your own character responds at once and the server corrects it. netfox's `enable_diff_states` is **off on purpose**: with it on, about a quarter of test matches left players slightly out of place between machines. Full states cost more bandwidth, so measure the host's upload before raising the player count.
- **Loose items and pigs:** the server simulates them and sends their positions, unreliably, 30 times a second while they move. The match state has where they came to rest.
- **Bodies:** while a player is knocked out or dead, the server has a real physics body for them (`limp_body.gd`), notes where it is every tick, and the player follows those notes, so that replayed ticks agree. Clients guess with a simple slide until they hear from it.
- **The dice tray:** not synced. Each machine rolls its own from the same seed; a pick is sent as the offer's number.
- **Sounds:** worked out on each machine from what it sees. Only what the server alone notices, such as a hit landing, is sent, unreliably, with `Match.hear()`.
- **Music:** the server sends which track started and how far along it is, once per track and to whoever joins. Everyone plays their own copy.
- **Debris:** not synced. Each machine breaks its own copy of a destroyed prop, so it must never affect the game.
- **Ragdolls:** not synced. Each machine drops its own when a player dies, so poses can differ. They are free physics. A knocked out or dead player's real position is synced: on the server, the hidden body flies by itself until something is hit, and from then on is pulled along with the server's ragdoll. On clients, a ragdoll that strays too far from the real position is steered back.

## Physics layers

1 `world`, 2 `players`, 3 `props`, 4 `animals`, 5 `tangles`, 6 `ragdolls`, 7 `impalers`

## Command-line options

Put these after a bare `--`.

| Option | Effect |
|---|---|
| `--host` / `--join=<address[:port]>` | Host or join right away |
| `--map=<id>` | Host on this map |
| `--mode=<id>` | Host in this mode |
| `--name=<text>` | Player name |
| `--autostart=<n>` | Host starts once n players are in (never below the minimum) |
| `--fast` | Two very short rounds |
| `--shots=<folder>` | Save a picture of each phase (needs a window) |
| `--smoke` | Print the result and quit when the match ends |

## Steam

`Session` opens Steam lobbies through the GodotSteam GDExtension (4.24 or newer, for Godot 4.4+), which goes in `addons/godotsteam`. Without it, or with Steam closed, only IP addresses work.

- The host's lobby gets a five-letter code. Joining looks the code up in Steam's lobby list.
- It uses 480, Valve's public test ID. Set `STEAM_APP_ID` in `core/session.gd` once the game has its own.
- Two players need two Steam accounts on two computers. To test alone, untick "Play over Steam" and join `127.0.0.1`.
- Headless copies never start Steam, so the smoke test always runs over IP.

## Third-party code

`addons/netfox*` 1.49.12, MIT licence, unmodified. https://github.com/foxssake/netfox

`addons/godotsteam` 4.24, MIT licence, unmodified apart from leaving out the Android, ARM and 32-bit builds. https://codeberg.org/godotsteam/godotsteam
