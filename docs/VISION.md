# Vision: the design contract

Read this before any visual, design or music work. Every rule here can be checked with yes or no.

- The values are what the game used on 2026-12-31, taken from the code. They stand until the owner changes them here. When one changes, change the game to match.
- **Open** marks what the game doesn't settle. Ask the owner, and never invent a value.
- If a request breaks a rule here, say so and ask before going ahead.

## Color palette

New UI colours come only from these tables. A few one-off tones in the game, such as the sniper scope's, are not listed. Most live in `core/ui/theme/menu_theme.tres`, and the painted parts in `tools/build_ui.py`.

| Role | Hex | Used for |
|---|---|---|
| Text, borders of what is chosen | `#DED1B8` | Labels, buttons, focus and the active slot |
| Text, highlighted | `#FFF5DB` | A button under the mouse or in focus |
| Text, pressed | `#BAA887` | A button held down |
| Text, disabled | `#857359` | Anything that can't be used now |
| Outline | `#17110F` | Round button text in the menus, 6 px |
| Background | `#211A17` | Popups |
| Background, hovered row | `#5C4233` | The row under the mouse |
| Border, scroll bar | `#6B4F3B` | Popup borders; `#99785C` when hovered |
| Slider fill | `#9E733D` | How far a slider is set |
| Danger | `#B02A22` | Health at 20% or less (its middle tone) |
| Health | `#43902D` | Health above 20% (its middle tone) |
| Call to act | `#FFD959` | "Pick a Prop!" |

| Set | Hex, dark to light |
|---|---|
| Wood: buttons, panels, frames | `#17110F` `#271C19` `#3A2A24` `#4E3A30` `#654C3C` `#7D604A` `#96775B` `#B09371` |
| Steel: metal trim | `#16161A` `#25272C` `#383B41` `#4D5157` `#656A70` `#81868B` |
| Cream | `#2A241B` `#473D2D` `#665842` `#857459` `#A28F70` `#BBA888` `#CFBEA0` `#DFD1B7` |
| Score scroll ink | `#2A1D17` normal, `#9C2F24` red |

- Rarity: common `#FFFFFF`, uncommon `#4DE659`, rare `#5999FF`. Always read it from `PropDef.RARITY_COLORS`.
- Each status has its own colour in its `def.tres`.
- HUD text over the game has a black `#000000` outline, so it can be read on any map.
- **Open:** one colour for destructive buttons, such as Leave. They look like every other button now.

## Typography

No other fonts in the UI, except on the laptop (see Visual style). They are in `core/ui/theme/fonts/`.

| Use | Font | Size |
|---|---|---|
| Screen titles | Pirata One | 48 px |
| Body and buttons | Jersey 15 | 30 px, the default |
| Big calls and the lobby code | Jersey 15 | 72 px |
| Name of what a loot chest gave | Jersey 15 | 52 px |
| Ammo | Jersey 15 | 36 px |
| HUD text, health number, statuses | Jersey 15 | 24 px |
| Small hints | Jersey 15 | 20 px |
| Names and keys on slots | Jersey 15 | 14 px |

- The score scroll draws its own text, in sizes set in `core/ui/score_scroll.gd`.
- Sizes are for a 1280 x 720 window; the game scales them up.
- **Open:** whether to cut these down to fewer sizes.

## UI spacing

- UI art is painted in pixels 3 screen pixels wide (`SCALE` in `tools/build_ui.py`). Every painted edge, border and texture margin is a multiple of 3 px.
- Menu buttons are 48 px high, and small square ones 48 x 48 px. Item slots are 96 x 96 px.
- Lists of buttons have 12 px between them.
- HUD parts stay 16 px from the edge of the screen. Only the ammo count is 24 px from the right.
- **Open:** one step for all gaps. The game mixes 6, 8, 10, 12, 16, 18 and 20 px. The owner suggested multiples of 8, which doesn't divide by the 3 px art. Until this is settled, copy the gap of the nearest similar screen.

## Animation timing

| What | Duration | Easing |
|---|---|---|
| Things popping up, like the dice tray | 0.35 s | Back, ease-out |
| Menu camera moving between screens | 0.6 s | Cubic, ease-out |
| Score scroll | 0.7 s to open, 0.3 s to close | |
| Dark after a round clearing | 0.6 s | |
| Hit marker | 0.25 s | |
| Button hover and press | Instant, the picture is swapped | None |
| Character going from one animation to another | 0.15 s | Linear |

- **Open:** one timing for plain UI transitions. The owner suggested 0.2 s ease-out; nothing uses it yet.
- Character timing is for how a body looks only. How fast players really move is a gameplay number, and changing it follows the multiplayer rules in `AGENTS.md`.

## Visual style

- Low-poly models with pixel textures at 128 pixels per metre on everything, shaded in a few flat tones, in a pseudo-gritty medieval fantasy look (settled in `docs/DECISIONS.md`).
- The website on the lobby's laptop is an exception to the palette, fonts, sizes and spacing here, by the owner's choice (2026-12-31): an early 2000s homepage in loud colours, with bevelled buttons, Comic Neue on the page and Arimo in the browser round it. Its looks are in `core/ui/website/` and `tools/build_website.py`, and stay on the laptop.
- The tape player's menu is another exception, by the owner's choice (2027-01-01): a black plastic tape player with blue-green vacuum fluorescent displays, `#6FFFE6` lit, `#1C5952` unlit, on `#04100F` glass. It looks like the model on the lobby's table. Its looks are in `core/ui/tape_menu.gd` and `tape_player()` in `tools/build_ui.py`, and stay on the tape player.
- Menus look like carved wood with steel trim, scores like ink on a paper scroll, and picking like a dice tray.
- UI pixel art is drawn sharp, never blurred: nearest filtering.
- The build scripts in `tools/` make the UI art, props and cosmetics. Reuse the colour sets in them before adding one.
- Still placeholder: whatever `docs/DECISIONS.md` lists under "Open", such as the character and map art. Don't polish it unless asked.
- Gore is part of the look: blood sprays, and some deaths take limbs off.
- **Open:** what must never appear.
- **Open:** reference games or images for the look. `docs/DECISIONS.md` names inspirations for how it plays, not how it looks.

## Music

Lobby music is by the bands on the game's posters. The owner hears a track before it goes in the game. The tape player in the lobby plays them, from `content/music/`. The scripts that make the first five are in the Claude project's shared folder under `music/`.

Every track:

- Is electronic, made in code, including any "live" instruments.
- Runs about 2 to 3.5 minutes, changes as it goes, and ends in a long fade or a quiet tail.
- Has melodies that develop. No short, piercing hook on repeat (bells were rejected for this).
- Sounds distinct from the other bands.
- Has no noise effect that can be mistaken for something rude (low buzzing frog croaks were).

| Band | Style | Signature sounds | Tempo and key of the first track |
|---|---|---|---|
| Void Casserole | Bassy house trance with a mystic side | Rolling off-beat bass, wordless choir, gliding lead, santur-like hammered strings, Eastern-sounding scale | 124 BPM, F Phrygian dominant |
| Rat Tribunal | Electronic prog rock and metal, long builds in the manner of Godspeed You! Black Emperor, dungeon synth | Movements instead of verse and chorus, 7/8 against 4/4, distorted riffs, tremolo strings, organ, gavels, drips, muttering | 132 BPM, D minor |
| Goosefist | Upbeat electric pop-punk and emo | Twinkly tapped guitar, palm-muted verses, big choruses with gang "whoa" shouts, half-time bridge, last chorus up a key, goose honks | 168 BPM, E major |
| Sir Mildew | Swamp-medieval EDM | Harpsichord, recorder, war horns carrying a knight's tune, squelchy and wobble bass, tabor, bubbles, high frog whistles | 128 BPM, G minor |
| Wizard Tax | Electro-swing and acid jazz | Swung walking upright bass, muted trumpet, sax, Rhodes, vibraphone solos, finger snaps, ride cymbal, adding-machine clicks, coins | 114 BPM, D minor |

- Wizard Tax has no brush swishes and no rising harp or mallet runs: the owner found both awkward.
- Every track is at -16 LUFS, and has a playlist of its band on the tape player.
