# Powder Run remade

**Task:** Johnathan didn't like how Powder Run looked: fit the game's own theme and less like other snowboarding games, more banked sides, a narrower path, and the skateboard instead of a snowboard.

**Decisions**
- An old road of ice down a gorge. Ice, rock, snow and mountains are Frostbite Run's, the towers Cloud Turrets', the banners the usual ones. New are two repeating textures, `timber` and `masonry`, made by `tools/build_maps.py`.
- Gone: the chairlift, nets, coloured flags, snow kickers and the Snowboard item, with `race_board` and `glides` in core/ that only it used.
- 22 m from lip to lip instead of 34, 7 m of flat bottom instead of 14. The banks begin sooner and reach 42 degrees; in some bends the slope adds up to more than people can walk up, but they can ride there.
- Barricades of stakes stun, as the orange fences did. They stop 1.8 m short of the middle, since at 26 m/s a wider one is hard to miss.
- Logs and walls have planks up to their near end, or riders crash into it head on.
- Level stretches are 24 m now, for traps.

**Files:** `content/maps/powder_run/`, `tools/build_maps.py`, `tools/build_props.py`, `tests/test_racers.gd`, small removals in core/.

**State:** On `next`. A bot rode it to the finish in 27 s without a crash, and in 32 s going from bank to bank. Not tested: several players, lag, frame rate on a real graphics card.

**Dead ends:** Barricades up to the middle knocked the bot out nearly every time.
