# Decisions

## Settled

- A party shooter that alternates placing props with fighting, inspired by Ultimate Chicken Horse
- Godot, aiming for a Steam release
- Built so several people's AI agents can work on it together
- The host picks a game mode, each with its own settings, before hosting
- Each round: pick from a shared random assortment and place, twice over, then play and show scores. The small building props, the wood box and the rubble pile, give three to place each time; everything else gives one
- Every prop has a rarity, and the props on offer are drawn by it: common (the wooden pieces, rubble, barbed wire, the Pig and the Common Loot Chest), uncommon (the stone ones, ice, spikes, the bat, shortsword, crossbow, Frag Grenade, Mystery Potion, Balloon Floor, bouncy pad, fire trap, spike trap, bear trap, pyro turret, autocrossbow, log saw, angel statue and Loot Chest) and rare (Old Stone, the sledgehammer, greatsword, bomb, Claymore, Magic Cannon, Magic Floor and Rare Loot Chest)
- Picking happens over a dice tray seen from above. The round's props are dumped in, roll around and settle, outlined by rarity (white common, green uncommon, blue rare; only on this screen). Big text says "Rolling Props..." until, a moment later, "Pick a Prop!" pops up and players may click one to grab it. Placing starts once everyone has one, or when time runs out
- Players place props as flying ghosts of their own character. Shift makes them fly twice as fast. A ghost has one slot at the bottom of the screen, showing its prop
- Players start unarmed, with two inventory slots shown at the bottom of the screen. They swap between them; the other item hangs on their back, or is dropped if it is too big for that. An empty slot in hand is "unarmed": left click punches and right click shoves
- Movement is built for parkour, and started from StreetWizard Hexbrawl: momentum, Shift to sprint (for now), one button to crouch or slide, hold jump to mantle. Jumps near edges and mantles are forgiving. A mantle climbs into a crouch on top of the ledge. Pushing into a wall while falling slides slowly down it. Pressing jump against a wall in the air jumps up and away from it, once until touching the ground again. Nobody can mantle, wall slide or wall jump with something heavy, meaning a chest, bomb or body. No stamina yet, so no dash or double jump
- The map is made of grid tiles, marked on the floor. A full tile is 4 m, taller than a person, and takes a jump and mantle. A block is a 2 m cube, half a tile, and is a comfortable jump
- Walls are thin, one tile in size, and stand along gridlines
- Floors are thin, one tile square, and lie level with the top or bottom of a wall
- A ramp fills one tile and climbs a full wall height. A box is a 1 m cube. A rubble pile is about as big and only goes on a flat surface: the ground, a floor or the top of a box. Spikes cover 2 m, stand 1 m tall, and follow the same rule. Walking through them is harmless; falling onto them, even from a jump, kills at once A half-wall is half a wall high
- Placed pieces can be destroyed, but it should be rare. They take a lot of damage, more the rarer and tougher they are. A white health bar shows on damaged pieces when near. Whatever a broken piece was holding up breaks too: anything no longer joined, through other pieces, to the map. Every piece has to touch the map or another piece when it is placed, along an edge or a side (a corner is not enough, so a ramp can't hang on sideways, nor a wall by one end of its foot), and nothing can go inside the map's own walls and floors. Broken pieces fall apart into debris that nobody can touch, which lies there until the round ends, and they are back whole the next round
- The Magic Floor is a stone floor with glowing runes that floats. It can go anywhere, touching nothing, and holds up whatever is joined to it until it breaks
- The Balloon Floor is a wood floor with a big red balloon tied to an iron eye in its middle. It floats and holds things up like the Magic Floor, but any damage at all to the balloon pops it, and that breaks the floor and whatever only it was holding up. The balloon is solid, and nothing can be built in its way
- Weapons and items come from placed props. The Bat lies on a wood crate: left click swings it, hurting everyone in an arc in front. Right click is a heavy swing, with a short delay before and after
- The Shortsword works like the Bat, with more damage and less knockback
- The Sledgehammer is very slow, but does three times its damage to placed pieces. Left click is a swing like the Bat's. Right click is an even slower overhead slam, that only hits what is right in front. It is carried in one hand and swung with both
- The Greatsword is as slow as the Sledgehammer and swung with both hands too, but does a lot of damage to people and no extra to pieces. Right click winds up and then spins all the way round, hitting everyone near
- The Mystery Potion stands on a barrel. Left click drinks it, which uses it up for the round and gives one of eight statuses, each as likely: burning, bleeding, explosive, poisoned, healing, quick, ironskin or double jump
- The Crossbow lies on a wood crate too, and is aimed with both hands. It has four arrows. Left click shoots one, which flies to the crosshair like an autocrossbow's and does the same. After the fourth it is spent, and does nothing until it is back, loaded, the next round
- Holding the button down keeps punching, shoving or swinging, as fast as the cooldown allows. Throws and shots take a click each
- Every hit knocks people back: a punch a little, a bat swing a little more, a shove more than that, and a heavy bat swing the most
- The building pieces are wall, half-wall, window, door and floor in wood and stone, plus a wood ramp and box, a rubble pile and spikes. Windows and doors are empty openings. The Testing Block, a 4 m high-tech cube, is for building test maps and is never dealt, and stone plays the same as wood
- The host also picks the map: the Testing Room, whose floor has spikes on every other tile, like a checkerboard; Cloud Turrets, a broken bridge between two castle turrets above the clouds, where falling into the clouds kills and props can be placed all along the bridge, past little towers and, halfway and off to one side, a big tower with two rooms and a deck to climb through; the Farm, from the roof of a shed across a field to the roof of a large medieval farmhouse, where the ground is safe to walk on. The house has two floors joined by a stair, with ways in from the ground and from the balcony upstairs; or the Wizard Tower, a climb from a small meadow up the outside of an eight-sided tower, 60 m high, to its deck under a pointed purple roof with wide eaves. It has no stairs, only a few small wooden platforms, each 8 m above the last, so nobody can get up without placed props. Halfway, the way up leads through a room with a doorway in the back and one in the front, and near the top the tower gets a tile wider all round. Its four straight walls are on the grid, two tiles wide, so props can be fixed to them anywhere
- Normal mode is the only game mode for now. Its rounds last up to 5 minutes, and one player is enough to start
- Every round starts at the green start banner, and players try to reach the red finish banner. Nobody can build on either. A round lasts until everyone has finished, died or run out of time, and nobody can be hurt once they finish. From the moment they enter its ring they only watch, like the dead: no moving, fighting, picking up or dropping. Their character stays standing there, in nobody's way
- Any hit can knock someone out: a punch, a shove, a bat, a heavy bat swing, a thrown hat, an arrow or a bomb, each with its own chance. They go limp, with closed eyes and small stars circling above the head, until it wears off, then get up. The dead have black Xs for eyes, painted on the face so that hair and hats cover them
- Landing after a fall of 8 m or more can knock someone out too. Sliding down a wall, climbing a ledge or hitting a bouncy pad breaks the fall
- Players can carry anyone who is knocked out or dead over their shoulder, by the same rules as chests: it takes both hands and a slot, so there is no attacking, swapping drops the body, and left click throws it. Both slow the carrier a little. The knocked out are dropped when they come round
- What kills someone decides how they die. A normal death just goes limp. A dismembered one, from the log saw, the Shortsword, the Greatsword, a Claymore or a bear trap, first loses one to three random arms or legs, at the shoulder, elbow, hip or knee, with a light spray of blood. The limbs stay where they land and are only for show. A burned one, from a bomb, a fire trap or a pyro turret, turns the body and everything on it to black charcoal that gives off light smoke
- Holding K for 5 s kills your own character during the fight, for anyone who gets stuck. It counts as a normal death, and nobody scores for it
- The dead, and those who have finished, watch their own body, and click to switch between it and everyone still playing
- What a player carries drops where they die, for anyone to pick up. All items go back to where they came from after each round
- Bodies keep the momentum they had, plus the knock that felled them, and tumble as far as that carries them
- Hats are items. A dead player's hat flings off, further the harder the hit, for anyone to pick up. Held in the hand, left click throws it and right click puts it on, swapping it with the hat being worn. Hats can't go on the back
- Scoring follows Ultimate Chicken Horse: 5 points for finishing, 1 more for being first, and 1 for each other player killed by you or your traps. If everyone finishes, finishing scores nothing, except when playing alone. A dead body that gets to the finish counts as finishing too, for a smaller post-mortem score. Being carried there knocked out scores in full
- Scores show on a scroll that unrolls after each round: a bar per player, made of drawn blocks, one for each thing that earned points, as wide as it was worth, counting up to the score that wins the match
- Everything worn, such as hair, is its own model attached to the base body, so it can be swapped. The slots are hair, hat (any headwear), upper (shirt and gloves), lower (pants and shoes) and undergarments. A dress is split into an upper and a lower, except one without a waistline, like a gown or a robe, which is an upper that hides the lower. Players choose what goes in each, or nothing (but always undergarments), on the character screen in the main menu, and everyone sees it. Its first tab is for looks: skin colour (the default, and Bronze and the freckled Ginger to unlock), eye colour, hair colour, which the beard and the eyebrows match, haircut (or bald), beard (or none), and face: makeup, scars, face paint or slight changes to the eyes, or none. These are painted on; the shape of the face never changes. So far only the female has any. Someone bald can also have no eyebrows. Each piece comes in three drab, earthy colours; leather stays leather. The kettle helm and the pot come in two, steel (shiny for the pot) and rusty
- Players choose a male or female body on the character screen. Each has a set of cosmetics of its own and remembers what it wore. Hats are the exception: anyone can steal one, so every hat fits both bodies, and is unlocked once for either. So are skin, eye and hair colours. A hair colour goes with any haircut and beard, and those are unlocked once, not per colour. Loot chests only give things the selected body can wear
- Players collect cosmetics. They start with bald, shaved (the default: stubble where the hair would grow), the buzz cut, no beard, the Thrall undergarments (cloth wraps, the default; painted on the body, so skintight), and the first four hair and eye colours, and have to unlock the rest from loot chests, one colour at a time. The character screen only offers what they own, named in its rarity's colour. Cosmetics have the same rarities as props, and only the Rare Loot Chest gives rare (blue) ones
- Narrow floors, in wood and stone, are 2 by 4 m, and the ice floor is 2 by 2 m. They can also lie halfway up a wall. Ice is slippery
- Rotten wood floors and walls break after very little damage, and have gaps to see through
- Barbed wire is a roll 1 m across and 2 m long that makes anyone who touches it bleed, and slows players to a crawl, in the air as well. It does no damage of its own, and the bleeding starts over for as long as they are in it
- A bouncy pad, 2 m square and 1 m tall, throws anyone who falls onto its top back up
- A fire trap is a flat iron plate, 2 m square, that goes on floors, walls and ceilings. When a living player or pig comes within 2 m straight out from it, jets of fire shoot out 2 m from all of it and burn everyone in them once. Then it takes a moment to recharge. Pigs killed by fire or by a bomb are charred too
- Players and pigs can have statuses, buffs or debuffs that last a while. Whoever has one sees its icon and name over their health, and everyone sees it on them. Getting one again starts its time over instead of adding up. Burning: the fire trap and pyro turret set whoever they hit on fire, which keeps hurting them, and whoever placed the trap gets the kill. Dying or finishing ends them all
- A spike trap is a flat plate with holes, 2 m square, that goes in the same places and is set off the same way as the fire trap, but its spikes shoot out 1 m and kill everyone in front of them at once. For the second they are out, walking into them kills too
- A bear trap is 1 m square. It snaps shut on the first living player or pig to step or fall in it, knocked out or not, hurts them, and holds them there for 5 s. They can still look around and fight. Being knocked out doesn't free them, and nobody can pick up a player it holds, but breaking the trap lets go. It stays shut until the next round
- A Claymore is a mine, 1 m square, that faces one way. The first living player or pig to come close in front of it sets it off, and a single blast tears through everyone and everything ahead of it, but not behind it or through walls. It is spent until the next round
- A Magic Cannon is a cast iron barrel that floats over a hollow wooden square, 2 m wide and tall. It goes on flat surfaces, and points up at 45 degrees along one of the four directions. Any player, pig, chest, bomb, hat, grenade or arrow that touches any part of it is sucked in, awake or not, and shot out of its barrel a second later. Players and pigs come out knocked out. Nobody can see, hurt or reach a player in there. Whatever is inside falls out if it breaks
- A pyro turret is a small machine like the autocrossbow, but every few seconds it shoots a blast of fire 2 m straight ahead, from 1.1 m up, in a cone that nearly reaches the ground at its far end. It burns like the fire trap, wears down the placed piece in front of it a little, and doesn't go through walls
- An autocrossbow is a small machine, 2 m square and about 1 m tall, that shoots an arrow straight ahead about once a second while the round is on. Arrows fly level until they hit something. They hurt players and pigs a lot, knock them back hard, and wear down placed pieces a little
- A log saw is a round blade sunk halfway into an 8 m track, so only its top half, about 1 m, sticks out. It slides back and forth. Touching it does 80 damage and causes bleeding, and again every half second
- A bomb is a small barrel held in both hands. Picking it up lights the fuse for good. When it runs out, or a thrown bomb hits something first, the bomb kills whoever is close, with damage that fades with distance, and throws everyone near it a long way. Something solid in between protects. The fire fills the range that kills, and the smoke and shock wave end where the damage does
- A Frag Grenade lies on a wood crate. Left click throws it, which lights its fuse and uses it up for the round. It bounces until it goes off, with a small blast that hurts and throws everyone near it, the thrower included. Nobody can pick it up once thrown
- The angel statue, 2 m tall, does nothing for now
- A loot chest is an uncommon prop, and the Common Loot Chest a common one that only holds commons. The Rare Loot Chest, made of steel, is a rare one that holds uncommon and rare cosmetics. The chest on it is carried in both hands: it can't go on the back, so swapping drops it, whoever has it can't attack, and left click throws it. Dropped and thrown chests tumble like hats. Brought to the finish it is theirs, and never comes back that match. Otherwise it is back where it stood the next round
- The Pig is a common prop: a mud pad, 2 m square, with a pig on it that wanders off when the round starts. It is hurt by whatever hurts players, and can be knocked out and killed the same way. Players carry it in both hands by the same rules as a chest, whether awake, knocked out or dead, and it coming round doesn't make them drop it. Throwing it knocks it out. Its head and legs flop around while it is limp, and whatever dismembers players takes off one to three of its legs. Finishing with it in hand, alive, gives a small bonus, and it is back on its pad the next round
- Winning a match gives a Loot Chest, the uncommon kind. A draw gives nobody one
- "Loot Chests" in the main menu is where players open the ones they got. Each holds a random cosmetic, in one colour, that they don't own yet, more often a common one
- Art style: low-poly models with pixel textures at 128 pixels per metre on everything, shaded in a few flat tones, in a pseudo-gritty medieval fantasy look. `tools/build_props.py` makes the wooden props
- Sound effects are made in code by `tools/build_sounds.py`, like StreetWizard Hexbrawl's. Only the cries of the hurt, killed and knocked out are clips the owner supplied: three for the male and three for the female, picked at random. There is no music yet

## Technical defaults (changeable, but costly later)

- One player hosts; no dedicated servers
- Props snap to a 2 m grid (half tiles); boxes snap to a 1 m grid; walls, floors and ramps snap to whole 4 m tiles
- Shots are visible projectiles, not instant hits

## Open: placeholders are in the code

| Question | What the code does for now |
|---|---|
| Final name | "Ultimate Expendable Guys" is the working title |
| First or third person | Both; V swaps them |
| How many props are on offer | One per player plus two spare, each time; slow pickers get a leftover |
| Hiding placements | No; props appear as soon as they are placed |
| Does the map reset between rounds | No, props pile up until the match ends |
| Rarity chances | 60% common, 30% uncommon, 10% rare, then any prop of that rarity alike |
| Winning the match | First to 25 points, checked after each round; most points wins if several get there. There is no limit on rounds for now |
| Rounds and timers | 8 s for scores, 2 s for the tray to settle, 15 s to pick, 45 s to place, 5 minutes to fight |
| Player count | 1 to 8 |
| Pickup rules | E picks up the nearest item within 2 m. With both slots full it replaces the one in hand, which drops. |
| Movement numbers | Run 7 m/s, sprint 10.5 (forwards only), building up over about half a second. A slide adds 1.5, up to 12. Jumps work up to 0.15 s after leaving an edge, or pressed 0.15 s before landing. Mantles reach ledges 1.5 m ahead and 2.55 m above the feet, and take 0.26 to 0.42 s. A wall slide falls at 3 m/s. A wall jump goes 1.8 m up and 7 m/s away; a ledge in reach is climbed instead. Hats don't count as heavy |
| Carrying | E picks up a body within reach, unless an item is about as near. Bodies and chests slow the carrier to 80% speed. Being knocked out, dying or finishing drops the body. |
| Throwing heavy things | Bodies, chests, bombs and pigs leave at 13 m/s, straight where the player aims, up and down included. They bounce off floors and walls, keeping a share of their speed: pigs 60%, bodies and chests 45%. Thrown bombs go off instead. Pigs that are awake don't bounce. The thrower's own speed is added. Anyone hit at 4 m/s or more is always knocked out, without damage, and so is the thrower if it comes back down on them |
| Post-mortem finish | 2 points, never the bonus for being first. A round where someone died is never too easy |
| Item controls | 1, 2 or the mouse wheel to swap |
| Bat numbers | 35 damage of 100, 2.4 m reach, 120 degree arc. One swing a second, 0.6 s long; a heavy one hits after 0.68 s and takes 1.5 s |
| Shortsword numbers | 50 damage. Knockback 4 m/s, heavy 7. Reach, arc, timing and knockout chances are the bat's. 10% chance of bleeding |
| Sledgehammer numbers | Swing: 30 damage, 90 to pieces, hits after 0.6 s, one every 1.8 s. Slam: 75 damage, 225 to pieces, 50 degree arc, hits after 1.2 s and takes 2.4 s. Reach 2.4 m. Knockback 9 m/s, slam 13. Knockout 35%, slam 75% |
| Greatsword numbers | Swing: 75 damage. Spin: 90 damage, all the way round. Timing is the Sledgehammer's. Reach 2.8 m. Knockback 6 m/s, spin 10. Knockout 25%, spin 60%. Bleeding 10% |
| Unarmed numbers | Punch: 15 damage, 1.7 m reach, 70 degree arc, one a second. Shove: no damage, 1.8 m, 80 degrees, hits after 0.45 s and takes 1.5 s. Punches in quick succession switch hands, starting with the right. Punch kills score like item kills |
| Knockback | Punch 4 m/s, bat 7, shove 10, heavy bat 13 |
| Piece health | Wood: box 750, barrel and Mystery Potion barrel 200, bat, shortsword, sledgehammer, greatsword and crossbow crates, bear trap and Claymore 1000, half-wall 1000, window and door 1250, wall, floor, Balloon Floor and ramp 1500. Rotten wood 60. Narrow floors 1000 in wood, 2500 in stone. Ice, barbed wire, bomb stand and common chest stand 1000, bouncy pad, autocrossbow and pyro turret 1500, rubble 2000, spikes, fire trap, spike trap and log saw 2500, Rare Loot Chest stand 2000, angel 3000. Stone: half-wall 2250, window and door 3000, wall and floor 3500. Magic Floor 3500. Old Stone: broken wall 2750, door 4000, wall and floor 4500. A swing hits the one piece being looked at, or one in front of the legs, for its normal damage; shoves and hats do none. Bars show within 3 m |
| Hats | Everyone gets the hat they chose back each round. Thrown hats do no damage, but nudge whoever they hit at 2 m/s |
| Knockouts | Last 2.5 s. Chances: punch 10%, shove 20%, bat and arrow 25%, heavy bat 60%, thrown hat 20%, or always if it hits the head, a fall of 8 m or more 50%, and a bomb from 100% right next to it to 0% at 10 m. The knocked out keep their items and hat, still take damage, and can't be knocked out again until they come round |
| Bombs | 5 s fuse, and a thrown one goes off on contact. 160 damage right next to it, fading to none at 10 m, so it kills within 3.75 m. Pieces take 800, fading the same way, plus up to 1000 more within 4 m. Tossed like a chest; kills go to whoever held it last |
| Frag Grenade | Goes off 2 s after the throw, at 16 m/s. 80 damage right next to it, fading to none at 5 m, so it can't kill anyone unhurt. Throws people at up to 15 m/s. Pieces take 200, plus up to 200 more within 2 m |
| Pyro turret | 50 damage, or 25 to pieces. A blast lasts 1 s, with 2 s between them |
| Spike trap | Kills outright. The spikes stay up 1 s, and can go off again 1.5 s later |
| Magic Cannon | Holds things for 1 s and shoots them at 35 m/s, or 20 for players and pigs, which knocks them out for the usual 2.5 s. Leaves them alone for 0.5 s after. 3000 health |
| Claymore | Sees 2.5 m ahead, 1.4 m wide. The blast is a 70 degree fan, 6 m long: 200 damage right in front, fading to 50 at the end, so it kills within about 4 m, and 2000 to pieces, fading the same way. Survivors are knocked out |
| Bear trap | 50 damage, once, and holds for 5 s |
| Bleeding | 5 damage a second for 8 s, so 40 in all. From barbed wire, swords and the log saw |
| Mystery Potion | Takes 0.9 s to work |
| Explosive | Flashes red, and after 5 s blows up like a bomb and dies, whatever their health |
| Poisoned | 3 damage a second for 15 s |
| Healing | 5 health a second for 10 s, up to full |
| Quick | Runs 1.5 times as fast for 10 s |
| Ironskin | Half of all damage for 15 s. Falling off the map and giving up still kill |
| Double jump | One more jump in the air for 15 s, back after touching the ground. Not while carrying something heavy |
| Burning | 10 damage a second for 3 s, on top of the 50 from the fire trap or pyro turret |
| Fire trap | 50 damage. The jets last 1 s, and it can go off again 1.5 s after they stop |
| Barbed wire, ice and bounces | Wire: only bleeding, and 2 m/s at most. Ice: 8% of normal grip. Bouncy pad: 6 m up |
| Pig | 100 health, walks at 1.6 m/s and turns back at drops of more than 1 m. 1 point for finishing with it alive, knocked out or not, even when everyone finishes. Slows its carrier like a chest. Killing it scores nothing. Its pad has 1000 health |
| Autocrossbow | One arrow a second, 25 m/s, from 0.8 m up, so they can be jumped but do hit pigs. 75 damage and 12 m/s of knockback to players and pigs, 25 damage to pieces. Kills count for whoever placed it. Only goes on flat surfaces |
| Log saw | 3.5 m/s. It can be placed as a bridge, because it only has to touch something |
| What loot chests hold | 70% common, 30% uncommon (always common from a Common Loot Chest; 70% uncommon and 30% rare from a Rare Loot Chest), then anything of that rarity not owned yet alike. Once one rarity is all owned, always the other |
| Still carrying a chest when time runs out | It goes back, like one left lying around |
| Which cosmetics are uncommon | Kettle Helm, Wolf Cut, Warrior Cut, Van Dyke and Long Beard. The rest are common |
| Other objectives | None yet |
| Character and map art | A male and a female low-poly body, wearing the outfit they chose; the map is a closed 40 m room of Testing Blocks |

When something is decided, move it to Settled in the same change that builds it.
