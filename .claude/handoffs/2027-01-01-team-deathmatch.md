# Team Deathmatch

**Task:** a new mode: two teams, a prop draw, a weapons-only draw, a fight without respawns, points for kills and 5 for winning the round. First map: a rework of the Farm with the house in the middle and a shed on either side.

**Decisions** (rules are in `docs/DECISIONS.md`)
- The host picks rounds or points with the setting `first_to_score`; the laptop hides the setting that makes no difference. With rounds, the most points wins, not the most rounds won, so that kills count.
- Chosen without asking, so the owner may change them: friendly fire is on (as in Builder vs Runners), a timeout gives nobody the round, 3 minutes a round, 30 points.
- The weapon draw is the builder's from Builder vs Runners, made general: `weapon_pick`, `_deal_weapons()`, `_finish_weapon_pick()`.
- Teams and scores are Pig Basketball's: `team_scores`, `teams_earned`, `scored_team`, `rules.has_teams()`.
- `MapRoot.keep_clear` holds boxes that nothing can be placed in, walls included; `protected_cells()` lets walls through. `core/content/team_map.gd`, the root of every Team Deathmatch map, shows them as glowing walls while props are placed.
- The second map, `fast_food_feud`, is built in code by `feud.gd`, with the kit of Downtown Dash. Its signs come from `feud()` in `tools/build_maps.py`.
- The third map, `cloud_clash`, is made of the pieces of Cloud Turrets. Its tower is `twin_keep()` in `tools/build_maps.py`: the keep with stairs on both sides.
- The old Farm is unchanged. `field.gd` and `ground.gdshader` now take the yard's size, so both maps share them.

**Files:** `core/match/match_state.gd`, `core/match/objectives/team_deathmatch.gd`, `core/match/match.gd`, `core/ui/` (ui, score_scroll, website), `content/modes/team_deathmatch/`, `content/maps/farm_fight/`, `team_shed()` in `tools/build_maps.py`, tests at the end of `tests/test_match_state.gd`.

**State:** unit tests pass. Never played, alone or over a network.

**Next:** a playtest with at least two players, and the Multiplayer check, as both draws and the team spawns are new to syncing. Balance: the house's ways in differ a little between the sides.

**Dead ends:** the sheds' texture needs a 4096 sheet, because the shared rafters painting is wider than 2048.
