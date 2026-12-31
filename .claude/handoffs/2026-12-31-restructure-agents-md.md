# Restructure AGENTS.md for solo Claude

**Task:** Turn the multi-agent `AGENTS.md` into a short core for one Claude, with reference material in `docs/`.

**Decisions**
- `CLAUDE.md` is deleted. Claude Code 2.1.277 and later reads `AGENTS.md` by itself when there is no `CLAUDE.md` or `CLAUDE.local.md` in the folder or above it (https://code.claude.com/docs/en/memory). Adding either one stops that.
- The content rules moved word for word. The multiplayer rules, testing rules and git workflow are unchanged.
- `docs/VISION.md` keeps the owner's sample numbers marked as examples, because 8 px spacing doesn't match today's 3 px theme. Its style section follows `docs/DECISIONS.md`, where the art style is already settled, instead of calling all art placeholder.

**Files:** `AGENTS.md`, `CLAUDE.md` (deleted), `README.md`, `docs/CONTENT_RULES.md`, `docs/VISION.md`.

**State:** Done. That a new session loads `AGENTS.md` was checked in the official docs, not by starting one.

**Next steps:** The owner fills in the values in `docs/VISION.md`.

**Dead ends:** None.
