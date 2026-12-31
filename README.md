# Ultimate Expendable Guys (working title)

A party game for Steam: everyone places a prop on the map, then you fight on what you built. Repeat.

This is the bare foundation. The art is grey boxes and the numbers are placeholders.

## Play it

1. Install **Godot 4.8 stable**, the standard version (not .NET). Everyone must use the same version.
2. In Godot's Project Manager choose **Import** and pick `project.godot`.
3. Press **F5**, walk to the laptop and press **Start**. One player is enough.

To try it with two players on one computer, use **Debug > Customize Run Instances** to open two windows. Host in one and join `127.0.0.1` from the other.
For that, untick **Play over Steam** before hosting.
Over the internet, start Steam first, host with **Play over Steam** ticked and send your friends the code shown in the lobby. Without Steam, the host must forward UDP port 24565.

| Control | Placing | Fighting |
|---|---|---|
| WASD | Fly | Move |
| Mouse | Aim the prop | Aim |
| Left click | Place | Nothing yet |
| R | Rotate | |
| Space | Fly up | Jump; hold near a ledge to climb it; press beside a wall in the air to jump off it |
| Shift | | Sprint |
| Ctrl | Fly down | Crouch; slide if running |
| V | Swap first / third person | Swap first / third person |
| Esc | Free the mouse | Free the mouse |

## Work on it

- `AGENTS.md`: rules for everyone, human or AI. Read this first.
- `docs/ARCHITECTURE.md`: how the pieces fit together.
- `docs/DECISIONS.md`: what is settled and what is still open.
- `docs/CONTENT_RULES.md`: how to add props, cosmetics, maps and other content.
- `docs/VISION.md`: the design contract for anything visual.
