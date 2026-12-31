# Vision: the design contract

Read this before any visual or design work. Every rule here can be checked with yes or no.

- **Fill in** marks a value only the owner decides. Until it is filled in, match what the game already does, and never invent a value.
- **Example** marks a value the owner suggested but has not confirmed. Ask before building on it.
- If a request breaks a rule here, say so and ask before going ahead.

## Color palette

UI colours come only from this table. Today's live in `core/ui/theme/menu_theme.tres`.

| Role | Hex | Used for |
|---|---|---|
| Primary | `#XXXXXX` (fill in) | Main buttons, selected things |
| Secondary | `#XXXXXX` (fill in) | Other buttons, borders |
| Background | `#XXXXXX` (fill in) | Panels and menus |
| Text | `#XXXXXX` (fill in) | Body text and labels |
| Text, disabled | `#XXXXXX` (fill in) | Anything that can't be used now |
| Danger | `#XXXXXX` (fill in) | Damage, low health, destructive buttons |
| Success | `#XXXXXX` (fill in) | Confirmations, healing |

## Typography

No other fonts or sizes in the UI. Today's fonts are in `core/ui/theme/fonts/`.

| Use | Font | Size |
|---|---|---|
| Titles | [font name] (fill in) | [size] px (fill in) |
| Headers | [font name] (fill in) | [size] px (fill in) |
| Body and buttons | [font name] (fill in) | [size] px (fill in) |
| Small labels | [font name] (fill in) | [size] px (fill in) |

## UI spacing

- Margins, padding and gaps are multiples of [N] px only (fill in). Example: 8 px. Today's theme is painted in pixels 3 screen pixels wide, and most of its margins are multiples of 3, so choosing 8 means redoing it.
- Smallest gap between two things that can be clicked: [N] px (fill in).
- Smallest distance from the edge of the screen: [N] px (fill in).

## Animation timing

| What | Duration | Easing |
|---|---|---|
| UI transitions | 0.2 s (example) | ease-out (example) |
| Character movement animations | 0.15 s (example) | linear (example) |
| Button hover and press | [N] s (fill in) | [easing] (fill in) |

Character timing is for how a body looks only. How fast players really move is a gameplay number, and changing it follows the multiplayer rules in `AGENTS.md`.

## Visual style

- Settled in `docs/DECISIONS.md`: low-poly models, pixel textures at 128 pixels per metre on everything, shaded in a few flat tones, in a pseudo-gritty medieval fantasy look.
- Still placeholder: whatever `docs/DECISIONS.md` lists under "Open", such as the character and map art. Don't polish it unless asked.
- Never: [things that must not appear] (fill in).
- References: [games or images to match] (fill in).
