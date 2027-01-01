# The lobby is the main menu

**Task:** Players start in a lobby of their own instead of on a menu screen, and host from the laptop there.

**Decisions**
- Alone is a real ENet server on 127.0.0.1, on any free port, that refuses connections (`Session.play_alone()`). netfox ignores Godot's offline peer, so this needed no special cases.
- Hosting swaps the connection under the running game (`Session._serve()`, signal `opened`). Leaving or losing a connection ends the game and starts one alone two frames later, so that netfox notices.
- What the menu held: name, host, Steam and join are on the laptop, only while alone. Character and loot chests were in the room already. Settings stay behind Escape.
- The laptop can still start a match alone, as hosting alone could.

**Files:** `core/session.gd`, `core/ui/ui.gd`, `core/ui/ui.tscn`, `core/ui/esc_menu.gd`, `core/match/match.gd`, docs.

**State:** On `next`. Steam hosting, joining and invites from a lobby alone are untested: they need Steam.

**Next steps:** Verte tries it. **Quit game** is in the Escape menu, added on request.
