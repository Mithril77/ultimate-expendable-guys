# Working on Ultimate Expendable Guys

One person, the owner, builds this with Claude; friends playtest the Windows builds. This is the only instruction file to edit. `CLAUDE.md` only imports it: keep it, or cloud sessions start without these rules.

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

**Exception:** for design or architecture tasks (new system, style change, major refactor), read `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, and `docs/VISION.md` first. The "read little" rule applies to small fixes, not design work.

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

## Rules that prevent multiplayer bugs

- The server decides everything. Clients send input and requests, never results.
- Rules live in `MatchState`, which has no nodes or networking. Add a test with every rule.
- Hurt players only through `Match.damage()`.
- Character movement happens only in `Player._rollback_tick()`. Old ticks get replayed, so the result may depend only on synced state, input and the tick number.
- Don't change a tick that has already been simulated. Schedule server events for `NetworkTime.tick + 1`.
- Only `core/session.gd` may know which network transport is in use.
- Don't edit `addons/`. It holds third-party code.

## Handoff

Only for big tasks (a new system, a style change, a major refactor, or work that another chat has to finish): before ending the chat, write a brief handoff to `.claude/handoffs/YYYY-MM-DD-task-name.md` covering: task, decisions made (and why), files touched, current state, next steps, dead ends. Keep it under 600 words. Write it before running `tools/ship.sh`, so that it ships with the change. New chats read the most recent handoff first.

## Read when needed

- For content-authoring rules (props, cosmetics, hair/hats), read `docs/CONTENT_RULES.md`.
- For visual, design or music work, read `docs/VISION.md` first.
