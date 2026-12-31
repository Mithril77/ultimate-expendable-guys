# Building in Racers

**Task:** Racers (Downtown Dash, Powder Run) was added on 2026-12-31. Then a playtester asked that building pieces only have to touch the ground there, as on Frostbite Descent.

**Decisions**
- Walls, floors, ramps and boxes fit in any tile that the ground passes through, level or sloping, however much is under it. Traps still need a level surface, as on the ice maps.
- The blocks under the level stretches are in the group `FlatSurfaces.BULK`: only traps go by them. Before, floors on level ground counted as inside them and were refused.
- Cars, ramps, rails and house fronts stay solid, so nothing goes through those.
- On Powder Run it now goes up to the ledge above the curved sides.

**Files:** `content/modes/racers/course.gd` (`add_footing`), `content/maps/powder_run/hill.gd`, `tests/test_racers.gd`.

**State:** On `next`. Checked by script against the building rules, not by placing by hand.

**Next steps:** Playtest Racers with several players. Few spots on Powder Run are level, so traps have little room there; more level stretches would fix that.
