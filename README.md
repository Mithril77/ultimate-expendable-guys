# Ultimate Expendable Guys (working title)

A party game for Steam: everyone places a prop on the map, then you fight on what you built. Repeat.

This is the bare foundation. The art is grey boxes and the numbers are placeholders.

## Play it

1. Install **Godot 4.8 stable**, the standard version (not .NET). Everyone must use the same version.
2. In Godot's Project Manager choose **Import** and pick `project.godot`.
3. Press **F5**, then **Host game**. You need at least two players.

To try it alone, use **Debug > Customize Run Instances** to open two windows. Host in one and join `127.0.0.1` from the other.
Over the internet, the host must forward UDP port 24565 until Steam networking is added.

| Control | Placing | Fighting |
|---|---|---|
| WASD | Pan camera | Move |
| Mouse | Choose a cell | Aim |
| Left click | Place | Shoot |
| R | Rotate | |
| Space | | Jump |
| V | | Swap first / third person |
| Esc | | Free the mouse |

## Work on it

- `AGENTS.md`: rules for everyone, human or AI. Read this first.
- `docs/ARCHITECTURE.md`: how the pieces fit together.
- `docs/DECISIONS.md`: what is settled and what is still open.
