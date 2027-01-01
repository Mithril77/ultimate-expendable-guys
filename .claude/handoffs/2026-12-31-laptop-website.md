# The laptop is an early 2000s website

**Task:** Redo the laptop menu as a mock web browser on the game's own website, with sub pages. Remove the red button and readying up.

**Decisions**
- Pages: main, Select Mode, one per mode (map, settings, Start), Host and Join. Clicking a mode also selects it.
- Start begins the match with the server's next tick. There is no countdown in the lobby and nothing to cancel.
- "Relevant settings" was left open, so each mode lists in its `def.tres` which of `MatchRules.SETTINGS` it offers. Changes are kept in `MatchState.settings`, travel in the snapshot, and go when the host changes mode. The modes' own `rules.tres` never change.
- A mode now also has a `description` and an `icon` for its button.
- The page is built in code, and again whenever what it shows changes. Typing a name doesn't rebuild it, or the field would lose focus.

**Files:** `core/ui/website/`, `tools/build_website.py`, `core/ui/ui.gd`, `core/match/`, `content/modes/*/def.tres`, `content/maps/lobby/` (rebuilt without the button's plate), docs.

**State:** On `next`. Clicked through alone, up to a match starting. Hosting over Steam, joining from the new page, and changed settings with a second player are untested.

**Next steps:** Verte tries it.

**Merged with Racers:** it got a page too. As its rounds can be changed, its goal is now the points for winning them all (`MatchState.win_goal()`), which is still 15 for 3 rounds.

**Added after:** modes are sorted by `order` in their `def.tres`. A random ad from `core/ui/website/ads.gd` pops up beside the main page; its `effect` is handled in `ui.gd` (`_click_ad`). The first one sets off a real bomb where the host stands, so friends close by are hit too.
