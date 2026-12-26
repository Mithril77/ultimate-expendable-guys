# Architecture

One player hosts and is the server. Everyone, host included, runs the same `core/main.tscn`.

```
LOBBY -> PICK -> PLACE -> FIGHT -> SCORE -> (next round: PICK) ... -> MATCH_OVER -> PICK (play again)
```

| File | Job |
|---|---|
| `core/session.gd` (autoload `Session`) | Connect, host, leave. The only place that knows the transport |
| `core/content/registry.gd` (autoload `Registry`) | Finds props, weapons, maps and game modes by folder |
| `core/match/match_state.gd` | The rules, as plain data |
| `core/match/match.gd` | Runs the rules on the server, sends snapshots, builds the scene from them |
| `core/match/objectives/` | When a fight ends and who scores |
| `core/match/build_controller.gd` | Placing props, and the overhead camera |
| `core/player/` | Movement, input and camera |
| `core/ui/` | Placeholder menu and HUD |

## What travels over the network

- **Match state:** a full reliable snapshot after every change. It is small, and it makes late joining work with no extra code.
- **Movement:** netfox rollback at 30 ticks a second. Your own character responds at once and the server corrects it. netfox's `enable_diff_states` is **off on purpose**: with it on, about a quarter of test matches left players slightly out of place between machines. Full states cost more bandwidth, so measure the host's upload before raising the player count.
- **Shots:** the server announces each one and every machine flies its own copy. Only the server's copy deals damage. Your own shot therefore appears after a round trip; predicting it is a future improvement.

- **Ragdolls:** not synced. Each machine drops its own when a player dies, so bodies can settle differently and must never affect the game.

## Physics layers

1 `world`, 2 `players`, 3 `props`

## Command-line options

Put these after a bare `--`.

| Option | Effect |
|---|---|
| `--host` / `--join=<address[:port]>` | Skip the menu |
| `--name=<text>` | Player name |
| `--bot` | Play automatically |
| `--autostart=<n>` | Host starts once n players are in (never below the minimum) |
| `--arm=<weapon id>` | Host gives everyone this weapon each fight |
| `--fast` | Two very short rounds |
| `--shots=<folder>` | Save a picture of each phase (needs a window) |
| `--smoke` | Print the result and quit when the match ends |

## Adding Steam

1. Register on Steamworks and get an app ID (480 is Valve's public test ID).
2. Add the GodotSteam GDExtension for Godot 4.4+ and check it against 4.8. **This has not been tried yet.**
3. In `Session.host()` and `Session.join()`, create a `SteamMultiplayerPeer` in place of the ENet one, and add lobby invites. Keep ENet for the smoke test.

## Third-party code

`addons/netfox*` 1.49.12, MIT licence, unmodified. https://github.com/foxssake/netfox
