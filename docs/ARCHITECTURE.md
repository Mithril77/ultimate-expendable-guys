# Architecture

One player hosts and is the server. Everyone, host included, runs the same `core/main.tscn`.

```
LOBBY -> PICK -> PLACE -> FIGHT -> SCORE -> (next round: PICK) ... -> MATCH_OVER -> PICK (play again)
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
| `core/content/outfit.gd` | What a player chose to wear, saved on their machine and checked by the server |
| `core/content/collection.gd` | Which cosmetics a player owns and their unopened loot chests, saved on their machine. The server does not check it yet |
| `core/ui/prop_tray.gd` | The dice tray players pick props from |
| `core/ui/` | Placeholder menu, outfit screen and HUD |

## What travels over the network

- **Match state:** a full reliable snapshot after every change. It is small, and it makes late joining work with no extra code.
- **Movement:** netfox rollback at 30 ticks a second. Your own character responds at once and the server corrects it. netfox's `enable_diff_states` is **off on purpose**: with it on, about a quarter of test matches left players slightly out of place between machines. Full states cost more bandwidth, so measure the host's upload before raising the player count.
- **Loose hats and pigs:** the server simulates them and sends their positions, unreliably, 30 times a second while they move. The match state has where they came to rest.
- **Bodies:** while a player is knocked out or dead, the server has a real physics body for them (`limp_body.gd`), notes where it is every tick, and the player follows those notes, so that replayed ticks agree. Clients guess with a simple slide until they hear from it.
- **The dice tray:** not synced. Each machine rolls its own from the same seed; a pick is sent as the offer's number.
- **Sounds:** worked out on each machine from what it sees. Only what the server alone notices, such as a hit landing, is sent, unreliably, with `Match.hear()`.
- **Debris:** not synced. Each machine breaks its own copy of a destroyed prop, so it must never affect the game.
- **Ragdolls:** not synced. Each machine drops its own when a player dies, so bodies can settle differently and must never affect the game. A knocked out or dead player's real position is still simulated and synced; their ragdoll is only pulled along with it.

## Physics layers

1 `world`, 2 `players`, 3 `props`, 4 `animals`

## Command-line options

Put these after a bare `--`.

| Option | Effect |
|---|---|
| `--host` / `--join=<address[:port]>` | Skip the menu |
| `--map=<id>` | Host on this map |
| `--name=<text>` | Player name |
| `--autostart=<n>` | Host starts once n players are in (never below the minimum) |
| `--fast` | Two very short rounds |
| `--shots=<folder>` | Save a picture of each phase (needs a window) |
| `--smoke` | Print the result and quit when the match ends |

## Adding Steam

1. Register on Steamworks and get an app ID (480 is Valve's public test ID).
2. Add the GodotSteam GDExtension for Godot 4.4+ and check it against 4.8. **This has not been tried yet.**
3. In `Session.host()` and `Session.join()`, create a `SteamMultiplayerPeer` in place of the ENet one, and add lobby invites. Keep ENet for the smoke test.

## Third-party code

`addons/netfox*` 1.49.12, MIT licence, unmodified. https://github.com/foxssake/netfox
