# Working on Ultimate Expendable Guys

One person and several AI agents work on this at once; friends playtest the Windows builds. These rules keep them out of each other's way.

## Setup

- Engine: **Godot 4.8 stable, standard build**. Never open the project in another version: it rewrites files.
- Language: GDScript with static types. Tabs, `snake_case` files, `PascalCase` classes.
- After a fresh clone, run `tools/setup.sh`. It puts Godot at `/tmp/godot/godot` and imports the assets. After adding files: `/tmp/godot/godot --headless --path . --import`

## Keep it fast and lean

People are waiting, and tokens cost money. Do the task the most straightforward way, then stop.

- **Size the work to the request.** For a number, a colour, a rename or a small fix: search for it, change it, ship it. Aim for under 5 tool calls.
- **Read little, all at once.** Search first, then read the parts you need in one or two commands. Don't tour the repo, re-read files, or read whole big files (`match.gd`, `player.gd`, `match_state.gd`, `tools/build_*.py`) for one function.
- Read `docs/DECISIONS.md` only if the task changes how the game plays, and `docs/ARCHITECTURE.md` only for networking or a new system.
- Make the whole change in one go, then check it once. Several small requests in one message are one commit.
- Make the smallest change that works. No extra features, refactors, options or docs nobody asked for.
- Show the first good version. Don't polish in rounds before a person has seen it.
- Don't start subagents, web research or long plans unless asked.
- **Pictures:** only when you made or changed a model, texture or screen. Then one image with a couple of views, once, shown before you ship. For rules, numbers, controls, sounds and fixes: none. No videos unless a person asks.
- If an approach fails twice, stop and say what's blocking you.
- Finish with a sentence or two: what changed, and anything left untested.

## Testing

People playtest; `tools/ship.sh` runs the unit tests. **Let it.** Network matches with lag are not part of that: they run before a multiplayer playtest, when a person asks or starts **Multiplayer check** on GitHub's Actions tab, with `next` as the branch. If a change could affect syncing, say so when you finish. By default:

- Don't write throwaway scenes or scripts to play through a feature, and don't run the smoke test locally, unless a person asks or you are debugging a failure.
- Changed a script or scene? One quick local check is enough: `/tmp/godot/godot --headless --path . res://tests/run_tests.tscn`
- Changed only docs or numbers? No local check, and no need for `tools/setup.sh`.
- Add a test only for a new rule in `MatchState` or a bug that could come back.
- Never merge while the `test` check is failing, and never claim something was tested when it wasn't.

When a person does ask for thorough testing, run `python tools/smoke_test.py <path-to-godot>`. For movement, damage or syncing, add `--lag 60 --loss 2` and repeat it, because sync bugs are intermittent.

To see the game, run one copy with a window and `-- --host --autostart=2 --shots=<folder>`, and a second with `--headless` and `-- --join=127.0.0.1`. The first saves a picture of each phase. More options are in `docs/ARCHITECTURE.md`.

## How we share work

Finished changes gather on the branch `next`, where the owner tries them. `main` is the stable version that friends get. GitHub's free minutes are limited, and only pull requests and `main` use them.

1. Start from the latest `next`, in your own clone or `git worktree`: `git fetch origin +next:refs/remotes/origin/next && git checkout -B next origin/next`
2. Ship each finished change with `tools/ship.sh "Title" "What changed, and what is untested"`, with a 10 minute timeout. It commits, merges in the latest work, runs the unit tests and pushes to `next` as one commit. If it reports a conflict or a failure, fix it and run it again. Don't write your own version, and don't open pull requests.
3. Run `tools/release.sh`, with a 10 minute timeout, only when the owner says to ship or release the batch. It merges `next` into `main` as one pull request, and that makes a new Windows build. Never push to `main` yourself.
4. The owner's Claude may change `core/`, `project.godot` and `addons/` this way too. Anyone else asks first.
5. Don't make game-design decisions in code. If `docs/DECISIONS.md` lists it as open, ask.

## Where things go

| To add | Create | Edit anything shared? |
|---|---|---|
| Prop | `content/props/<id>/def.tres` and scene | No |
| Item | `content/items/<id>/def.tres` and scene, with the grip at the origin, pointing up +Y. To hand it out, set `item` on a prop. A hat sets `is_hat` and shares its id with a cosmetic | No |
| Map | `content/maps/<id>/def.tres` and scene. `is_lobby` is only for the room players wait in | No |
| Game mode | `content/modes/<id>/def.tres` and `rules.tres`; a new win condition goes in `core/match/objectives/` | No |
| Status (buff or debuff) | `content/statuses/<id>/def.tres`, with an icon and an effect scene, then `Match.give_status()` | No |
| Cosmetic | `content/cosmetics/<id>/def.tres` and scene, built in place on the body in its rest pose (`tools/build_cosmetics.py`) | No |
| Sound | A function in `tools/build_sounds.py`, which makes them all in code, then `Sfx.play(&"<name>", where)` | No |
| Balance numbers | `content/modes/<id>/rules.tres` | Yes, so keep the PR tiny |

Folders are discovered automatically and `tests/test_content.gd` checks them. Copy an existing one to start.

**Prop rules:** set `rarity` (0 common, 1 uncommon, 2 rare); it decides how often the prop is dealt. Set `health`: how much damage breaks it. Set `placements` if one pick gives several to place. Set `sound_material` if it isn't wood: stone or metal. The origin is the bottom centre of the first cell. A cell is 2 m, half a tile. Multi-cell props extend toward +X, +Y and +Z. Walls set `is_wall` and stand on the -Z side of a 4 m tile, with the origin at the tile's bottom centre; floors set `is_floor` and lie centred on that origin; ramps and anything else that needs a tile to itself set `fills_tile`. Floors smaller than a tile also set `is_slab` and lie centred on the bottom of their cells. Props that go by a 1 m grid set `is_small` and `small_size`, with the origin at the bottom centre of their first metre. A body whose physics material has almost no friction is ice, and one with bounce is a bouncy pad. Set `needs_floor` on anything that must stand on a flat surface; `FlatSurfaces` works those out from box collision shapes. Add `on_any_side` if it goes on walls and ceilings as well. The look of all three may overhang by 0.2 m to hide joins. A thicker floor keeps the usual 0.2 m box in the group `rules_only`, for what it joins, and adds its full depth as a box in `bulk`: see `magic_floor`. Set `is_danger` if it can hurt someone: the Princess keeps away from it. Set `floats` if it can hang in mid-air and hold up others. A floor that flies between two tiles sets `flies` and uses `flying_platform.gd`: see `magic_platform`. Solid bodies go on layer 3 (`props`). To hurt players, add an `Area3D` with `hazard_area.gd`; its `death` sets how they die, and its `status` what else they get. An area on layer 5 (`tangles`) slows players to a crawl. For one that goes off when stepped on, extend `trap.gd`.

**Female cosmetics** are a set of their own: `content/cosmetics_female/<id>/`, built by `tools/build_cosmetics_female.py` on the body from `tools/build_character_female.py`. The Registry puts `female/` in front of their ids, and loot chests only hold those for the body the player has selected. Every hat is for both bodies, because anyone can steal one: it sets `shared` and goes in `content/cosmetics/`. It is scaled to her head, and unlocking one counts for both. Her default hair is `shaved` and her default undergarments are `thrall`, like the male's.

**Her clothes** are made with `Cloth` from `tools/build_cosmetics.py`. A dress is two pieces: the bodice is an `upper`, the skirt and shoes a `lower`, in the same cloth colours. So that any two fit, every lower ends at the waist at 1.00 m, within 1 cm of her skin, and every upper hangs over it to 0.92 m or lower, unless it is cropped: then it hides nothing, and `Cloth.clear()` keeps her skin under it. The peasant and ranger sets meet higher, at 1.07 m, because their references do, so their tops show her stomach over any other lower. That is their style, not a rule for others. Thin, skintight cloth is made with `second_skin()` instead, about 3 mm off her skin, and then pulled straight over hollows, or hung loose from what sticks out, so that it doesn't look painted on: see `baby_tee()`. Only a dress without a waistline, like a gown or a robe, is one `upper` that hides the lower and brings its own shoes; the first of those needs a rule for it in the code. Skirts and loose ends swing: call `Cloth.strip()` for each strip of bones, named `skirt0`, `skirt1` and so on round from the front, or anything else for a loose end, and give the points weights on them. A `lower` for him that swings names them `skirt<id>0` and so on, because some of his uppers have a skirt of their own. `Drape` does the rest.

**Armor** is one model with the cloth under it, made with `Cloth` too: see `chainmail()` in `tools/build_cosmetics.py`. Its `plate()` puts every plate on a single bone, so steel never bends, and neighbouring plates overlap to hide the gaps as they turn. Over the shoulder those are `clavicle`, `shoulder` and `upper_arm`, from the top down.

**Undergarments** (slot `under`) are always painted on the body, never a 3D piece, so they have no scene. Their `skin` and `colors` hold only the cloth, see-through elsewhere, and go over the skin colour. They are made by `tools/build_undergarments.py` for both. Run it again after changing a body or its paint. A new one, and a new face, needs `mipmaps/generate=true` in its `.png.import`, or it shimmers from afar.

**Skin colours** (slot `skin`) are for both bodies, like hats: a cosmetic each in `content/cosmetics/`, with `shared`, `skin` for his bare body and `her_skin` for hers. To add one, add its palette to `SKINS` in `tools/build_undergarments.py`, run that, and copy `bronze/def.tres`. Never paint skin into anything else: hair that it shows through goes in `ON_SKIN` in `tools/build_cosmetics.py` and sets `on_skin`.

**Eye colours** (slot `eyes`) are for both bodies too, and set `shared`. The four in `eyes` are starters; one to unlock is a cosmetic of its own, with only a swatch.

**Hair colours** (slot `hair_color`) are for both bodies as well, and set `shared`. Hair, beards and eyebrows all take the one that is chosen, so a hairstyle or beard has no `colors` or `swatches`, and is painted only in `HAIR` from its build script. To add a colour, copy `content/cosmetics/hair_red/def.tres` and change its four `tones`, dark to light, and its swatch.

**Faces** (slot `face`) are painted on as well: makeup, scars, face paint or slight changes to the eyes, never the shape. Their `skin` and `colors` hold only the paint, on a clear background, made by `tools/build_faces.py`.

**Cosmetic rules:** set `rarity` (0 common, 1 uncommon, 2 rare, which only the Rare Loot Chest gives). `starter` means everyone owns it from the start; anything else has to be unlocked. `archived` takes it out of the loot chests, so only the debug key that unlocks everything gives it.

**Hair and hats:** never make a shape for one particular pair. Each hat sets `hair_fit`: loose if it only sits on top of the head, squeezed if it covers more, like the bucket, or buzzed if it covers the whole head, like the sallet. One that closes over the chin also sets `hides_beard`. A haircut with bare skin, like the Monk Cut, sets `bald_under_helmet` so that it goes bald there and never gains hair. Every hairstyle must have a single `under_hat` shape for squeezed, unless it is as thin as the buzz cut: `haircut()` in `tools/build_cosmetics.py` makes it for his, and `tools/build_cosmetics_female.py` for all of hers by itself. Long hair of his also gives `haircut()` a `reach`, which makes the `in_hood` shape that brings its locks out of the front of a hood. Parts that swing keep their shape, so hinge them below the hat, or give them a shape for under it too, like the root of the High Ponytail: they hold still there. Loose hats must sit over thick hair, and squeezed ones need at least the bucket's room inside. A squeezed hat that fits closely, like the bandana, is made to fit bare skin, with one `over_hair` shape that has that room.

## Rules that prevent multiplayer bugs

- The server decides everything. Clients send input and requests, never results.
- Rules live in `MatchState`, which has no nodes or networking. Add a test with every rule.
- Hurt players only through `Match.damage()`.
- Character movement happens only in `Player._rollback_tick()`. Old ticks get replayed, so the result may depend only on synced state, input and the tick number.
- Don't change a tick that has already been simulated. Schedule server events for `NetworkTime.tick + 1`.
- Only `core/session.gd` may know which network transport is in use.
- Don't edit `addons/`. It holds third-party code.
