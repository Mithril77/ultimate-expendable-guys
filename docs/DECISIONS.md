# Decisions

## Settled

- A party shooter that alternates placing props with fighting, inspired by Ultimate Chicken Horse
- Godot, aiming for a Steam release
- Built so several people's AI agents can work on it together
- The host picks a game mode, each with its own settings, before hosting
- Each round: pick from a shared random assortment, place, play, show scores
- Players place props as flying ghosts of their own character
- Players start unarmed, with one inventory slot for a weapon or item
- Movement follows StreetWizard Hexbrawl: momentum, one button to crouch or slide, hold jump to mantle. No stamina yet, so no dash or double jump
- The map is made of grid tiles, marked on the floor. A full tile is 4 m, taller than a person, and takes a jump and mantle. A block is a 2 m cube, half a tile, and is a comfortable jump
- Walls are thin, one tile in size, and stand along gridlines
- Weapons and items come from placed props, such as a box with a pistol on top

## Technical defaults (changeable, but costly later)

- One player hosts; no dedicated servers
- Props snap to a 2 m grid (half tiles); walls snap to whole 4 m tiles
- Shots are visible projectiles, not instant hits

## Open: placeholders are in the code

| Question | What the code does for now |
|---|---|
| Final name | "Ultimate Expendable Guys" is the working title |
| First or third person | Both; V swaps them |
| How many props are on offer | One per player plus two spare; slow pickers get a leftover |
| Hiding placements | No; props appear as soon as they are placed |
| Does the map reset between rounds | No, props pile up until the match ends |
| Scoring | 1 point to the last one standing, none if time runs out |
| Rounds and timers | 5 rounds, 15 s to pick, 20 s to place, 60 s to fight |
| Player count | 2 to 8 |
| Pickup rules | Touch to take, first come; each prop refills every round; a full slot takes nothing; no dropping |
| What eliminated players do | Watch from above |
| Other objectives | None yet |
| Art style | Plain low-poly body in brown boxers, the same for every player; everything else is grey boxes |

When something is decided, move it to Settled in the same pull request that builds it.
