# Trick points in Skate Racers

**Task:** Johnathan asked for trick points for what racers do and land, 2 match points for whoever finishes with the most, the total under the race position, and each gain under that.

**Decisions** (the numbers are Claude's, and in `docs/DECISIONS.md`)
- `core/match/trick_combo.gd` has all the numbers and adds up one racer's combo. Landing counts it, falling off loses it, crossing the line in the middle of it counts it.
- Only the server judges, in `Match._judge_tricks()`, from what the board already syncs. Totals go out with the match state (`tricks` and `trick` of a player).
- It measures air time by how far gravity has pulled and grinds by distance, never by a clock: a host who drops frames plays in slow motion, and got three times the points.
- `Player.skate_touched` catches a landing and the next jump within one look.
- Only racers who finish alive can win the 2 points. On a tie all of them get it. The goal line on the score scroll is 21 now.

**Files:** also `core/ui/trick_counter.gd`, `core/ui/ui.gd`, `core/ui/score_scroll.gd`, `core/match/objectives/race.gd`, `match_rules.gd`, `match_state.gd`, `tools/build_ui.py`, `tests/test_racers.gd`.

**State:** On `next`. Two bots raced over a local connection and both saw the same totals. Untested: lag, and how the numbers feel to people.

**Next steps:** Tune the numbers after a playtest. Hanging back to do tricks before finishing is possible on purpose for now.

**Dead end:** Running all of `tools/build_ui.py` changes every other UI picture a little; keep only the new one.
