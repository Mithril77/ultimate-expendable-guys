# Decisions

## Settled

- A party shooter that alternates placing props with fighting, inspired by Ultimate Chicken Horse
- Godot, aiming for a Steam release
- Built so several people's AI agents can work on it together
- The host picks a game mode, each with its own settings, before hosting
- Each round: pick from a shared random assortment, place, play, show scores
- Every prop has a rarity, and the props on offer are drawn by it: common (the wooden pieces) and uncommon (the stone ones, rubble, spikes and the bat) so far
- Picking happens over a dice tray seen from above. The round's props are dumped in, roll around and settle, outlined by rarity (white common, green uncommon; only on this screen). Big text says "Rolling Props..." until, a moment later, "Pick a Prop!" pops up and players may click one to grab it. Placing starts once everyone has one, or when time runs out
- Players place props as flying ghosts of their own character. A ghost has one slot at the bottom of the screen, showing its prop
- Players start unarmed, with two inventory slots shown at the bottom of the screen. They swap between them; the other item hangs on their back, or is dropped if it is too big for that. An empty slot in hand is "unarmed": left click punches and right click shoves
- Movement follows StreetWizard Hexbrawl: momentum, one button to crouch or slide, hold jump to mantle. No stamina yet, so no dash or double jump
- The map is made of grid tiles, marked on the floor. A full tile is 4 m, taller than a person, and takes a jump and mantle. A block is a 2 m cube, half a tile, and is a comfortable jump
- Walls are thin, one tile in size, and stand along gridlines
- Floors are thin, one tile square, and lie level with the top or bottom of a wall
- A ramp fills one tile and climbs a full wall height. A box is a 1 m cube. A rubble pile is about as big and only goes on a flat surface: the ground, a floor or the top of a box. Spikes cover 2 m, stand 1 m tall, and follow the same rule. Walking through them is harmless; falling onto them, even from a jump, kills at once A half-wall is half a wall high
- Placed pieces can be destroyed, but it should be rare. They take a lot of damage, more the rarer and tougher they are. A white health bar shows on damaged pieces when near. Whatever a broken piece was holding up breaks too: anything no longer joined, through other pieces, to the map. Every piece has to touch the map or another piece when it is placed, along an edge or a side (a corner is not enough, so a ramp can't hang on sideways, nor a wall by one end of its foot), and nothing can go inside the map's own walls and floors. Broken pieces fall apart into debris that nobody can touch, which lies there until the round ends, and they are back whole the next round
- Weapons and items come from placed props. The only one so far is the Bat, lying on a wood crate: left click swings it, hurting everyone in an arc in front. Right click is a heavy swing, with a short delay before and after
- Every hit knocks people back: a punch a little, a bat swing a little more, a shove more than that, and a heavy bat swing the most
- The building pieces are wall, half-wall, window, door and floor in wood and stone, plus a wood ramp and box, a rubble pile and spikes. Windows and doors are empty openings. The Testing Block, a 4 m high-tech cube, is for building test maps and is never dealt, and stone plays the same as wood
- The host also picks the map: the Testing Room, or Cloud Turrets, a broken bridge between two castle turrets above the clouds. Falling into the clouds kills. Props can be placed all along the bridge
- Normal mode is the only game mode for now. Its rounds last up to 5 minutes, and one player is enough to start
- Every round starts at the green start banner, and players try to reach the red finish banner. Nobody can build on either. A round lasts until everyone has finished, died or run out of time, and nobody can be hurt once they finish
- Any hit can knock someone out: a punch, a shove, a bat, a heavy bat swing or a thrown hat, each with its own chance. They go limp, with closed eyes and small stars circling above the head, until it wears off, then get up. The dead have black Xs for eyes, painted on the face so that hair and hats cover them
- Players can carry anyone who is knocked out or dead over their shoulder, by the same rules as chests: it takes both hands and a slot, so there is no attacking, swapping drops the body, and left click throws it. Both slow the carrier a little. The knocked out are dropped when they come round
- The dead watch their own body, and click to switch between it and everyone still alive
- What a player carries drops where they die, for anyone to pick up. All items go back to where they came from after each round
- Hats are items. A dead player's hat flies off for anyone to pick up. Held in the hand, left click throws it and right click puts it on, swapping it with the hat being worn. Hats can't go on the back
- Scoring follows Ultimate Chicken Horse: 5 points for finishing, 1 more for being first, and 1 for each other player killed by you or your traps. If everyone finishes, finishing scores nothing, except when playing alone. A dead body that gets to the finish counts as finishing too, for a smaller post-mortem score. Being carried there knocked out scores in full
- Everything worn, such as hair, is its own model attached to the base body, so it can be swapped. The slots are hair, hat (any headwear), upper (shirt and gloves) and lower (pants and shoes). Players choose what goes in each, or nothing, on the character screen in the main menu, and everyone sees it. Its other tab is for looks: haircut (or bald), beard (or none), hair colour, which the eyebrows and beard match, and eye colour. Someone bald can also have no eyebrows. Each piece comes in three drab, earthy colours; leather stays leather. The kettle helm comes in two, steel and rusty
- Players collect cosmetics. They start with bald, the buzz cut, no beard, and every hair and eye colour, and have to unlock the rest from loot chests. The character screen only offers what they own, named in its rarity's colour. Cosmetics have the same rarities as props, common and uncommon so far
- A loot chest is an uncommon prop. The chest on it is carried in both hands: it can't go on the back, so swapping drops it, whoever has it can't attack, and left click throws it. Dropped and thrown chests tumble like hats. Brought to the finish it is theirs, and never comes back that match. Otherwise it is back where it stood the next round
- "Loot Chests" in the main menu is where players open the ones they got. Each holds a random cosmetic they don't own yet, more often a common one
- Art style: low-poly models with pixel textures at 128 pixels per metre on everything, shaded in a few flat tones, in a pseudo-gritty medieval fantasy look. `tools/build_props.py` makes the wooden props
- Sound effects are made in code by `tools/build_sounds.py`, like StreetWizard Hexbrawl's: no recordings and no AI audio. There is no music yet

## Technical defaults (changeable, but costly later)

- One player hosts; no dedicated servers
- Props snap to a 2 m grid (half tiles); boxes snap to a 1 m grid; walls, floors and ramps snap to whole 4 m tiles
- Shots are visible projectiles, not instant hits

## Open: placeholders are in the code

| Question | What the code does for now |
|---|---|
| Final name | "Ultimate Expendable Guys" is the working title |
| First or third person | Both; V swaps them |
| How many props are on offer | One per player plus two spare; slow pickers get a leftover |
| Hiding placements | No; props appear as soon as they are placed |
| Does the map reset between rounds | No, props pile up until the match ends |
| Rarity chances | 70% common, 30% uncommon, then any prop of that rarity alike |
| Rounds and timers | 5 rounds, 2 s for the tray to settle, 15 s to pick, 20 s to place, 5 minutes to fight |
| Player count | 1 to 8 |
| Pickup rules | E picks up the nearest item within 2 m. With both slots full it replaces the one in hand, which drops. |
| Carrying | E picks up a body within reach, unless an item is about as near. Bodies and chests slow the carrier to 80% speed. Being knocked out, dying or finishing drops the body. |
| Post-mortem finish | 2 points, never the bonus for being first. A round where someone died is never too easy |
| Item controls | 1, 2 or the mouse wheel to swap |
| Bat numbers | 35 damage of 100, 2.4 m reach, 120 degree arc. A swing takes 0.6 s; a heavy one hits after 0.5 s and takes 1.1 s |
| Unarmed numbers | Punch: 15 damage, 1.7 m reach, 70 degree arc, 0.4 s. Shove: no damage, 1.8 m, 80 degrees, 0.6 s. Punch kills score like item kills |
| Knockback | Punch 4 m/s, bat 7, shove 10, heavy bat 13 |
| Piece health | Wood: box 750, bat crate 1000, half-wall 1000, window and door 1250, wall, floor and ramp 1500. Rubble 2000, spikes 2500. Stone: half-wall 2250, window and door 3000, wall and floor 3500. A swing hits the one piece being looked at, or one in front of the legs, for its normal damage; shoves and hats do none. Bars show within 3 m |
| Hats | Everyone gets the hat they chose back each round. Thrown hats do no damage, but nudge whoever they hit at 2 m/s |
| Knockouts | Last 2.5 s. Chances: punch 10%, shove 20%, bat 25%, heavy bat 60%, thrown hat 20%, or always if it hits the head. The knocked out keep their items and hat, still take damage, and can't be knocked out again until they come round |
| What loot chests hold | 70% common, 30% uncommon, then anything of that rarity not owned yet alike. Once one rarity is all owned, always the other |
| Still carrying a chest when time runs out | It goes back, like one left lying around |
| Which cosmetics are uncommon | Kettle Helm, Wolf Cut, Warrior Cut, Van Dyke and Long Beard. The rest are common |
| Colours of cosmetics | Unlocking a piece unlocks all its colours |
| Fighting after finishing | Players who have finished can't use items |
| Other objectives | None yet |
| Character and map art | One low-poly body for every player, wearing the outfit they chose; the map is a closed 40 m room of Testing Blocks |

When something is decided, move it to Settled in the same pull request that builds it.
