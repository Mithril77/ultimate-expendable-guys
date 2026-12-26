# Decisions

## Settled

- A party shooter that alternates placing props with fighting, inspired by Ultimate Chicken Horse
- Godot, aiming for a Steam release
- Built so several people's AI agents can work on it together

## Technical defaults (changeable, but costly later)

- One player hosts; no dedicated servers
- Props snap to a 2 m grid
- Shots are visible projectiles, not instant hits

## Open: placeholders are in the code

| Question | What the code does for now |
|---|---|
| Final name | "Ultimate Expendable Guys" is the working title |
| First or third person | Both; V swaps them |
| How props are handed out | One random prop each |
| What you see while placing | Overhead camera; props appear as soon as they are placed |
| Does the map reset between rounds | No, props pile up until the match ends |
| Scoring | 1 point to the last one standing, none if time runs out |
| Rounds and timers | 5 rounds, 20 s to place, 60 s to fight |
| Player count | 2 to 8 |
| Weapons | One blaster for everyone |
| What eliminated players do | Watch from above |
| Other objectives | None yet |
| Art style | Grey boxes |

When something is decided, move it to Settled in the same pull request that builds it.
