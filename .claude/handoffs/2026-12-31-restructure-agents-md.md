# Restructure AGENTS.md for solo Claude

**Task:** Turn the multi-agent `AGENTS.md` into a short core for one Claude, with reference material in `docs/`.

**Decisions**
- `CLAUDE.md` is deleted. Claude Code 2.1.277 and later reads `AGENTS.md` by itself when there is no `CLAUDE.md` or `CLAUDE.local.md` in the folder or above it (https://code.claude.com/docs/en/memory). Adding either one stops that.
- The content rules moved word for word. The multiplayer rules, testing rules and git workflow are unchanged.
- `docs/VISION.md` first held placeholders. The owner then asked for it to be filled in with what is known, so its values now come from the code. What the game doesn't settle is marked **Open**, not invented.

**Files:** `AGENTS.md`, `CLAUDE.md` (deleted), `README.md`, `docs/CONTENT_RULES.md`, `docs/VISION.md`.

**State:** `docs/VISION.md` is filled in. One problem is open: with `CLAUDE.md` gone, a cloud session that starts in the folder above the repository did not load `AGENTS.md`. Claude Code's docs say a folder added that way loads only its `CLAUDE.md`. `main` still has `CLAUDE.md`, so nothing breaks until the next release.

**Next steps:** The owner decides whether the one-line `CLAUDE.md` comes back, before the next release, and settles the **Open** points in `docs/VISION.md`.

**Dead ends:** Trusting the docs' general rule that `AGENTS.md` loads by itself. It holds only when the session starts inside the repository.
