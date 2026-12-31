# Restructure AGENTS.md for solo Claude

**Task:** Turn the multi-agent `AGENTS.md` into a short core for one Claude, with reference material in `docs/`.

**Decisions**
- `CLAUDE.md` was deleted, then brought back by the owner's choice, with only `@AGENTS.md`. Without it, a cloud session that starts in the folder above the repository did not load `AGENTS.md`: Claude Code's docs say a folder added that way loads only its `CLAUDE.md` (https://code.claude.com/docs/en/memory).
- The content rules moved word for word. The multiplayer rules, testing rules and git workflow are unchanged.
- `docs/VISION.md` first held placeholders. The owner then asked for it to be filled in with what is known, so its values now come from the code. What the game doesn't settle is marked **Open**, not invented.

**Files:** `AGENTS.md`, `README.md`, `docs/CONTENT_RULES.md`, `docs/VISION.md`.

**State:** Done, on `next`.

**Next steps:** The owner settles the **Open** points in `docs/VISION.md`.

**Dead ends:** Trusting the docs' general rule that `AGENTS.md` loads by itself. It holds only when the session starts inside the repository.
