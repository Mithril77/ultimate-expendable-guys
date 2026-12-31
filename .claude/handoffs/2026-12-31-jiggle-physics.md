# Jiggle physics for the female body (archived)

**Status:** archived by the owner on 2026-12-31. They liked the second preview, but don't want it in the game yet. Nothing is implemented. Only start when they ask.

**What was approved:** a slight jiggle, where the whole breast moves as one, from the chest out. It fades only at the ribs, the breastbone and the fold underneath. The first preview moved only the front, and was turned down for that.

**The preview:** `2026-12-31-jiggle-physics-preview.gd.txt`, next to this file. It adds two bones to the `chest` bone while running, moves weights to them by position, and swings them as damped springs. To run it, copy it to `res://_jig.gd` on the root `Control` of a scene, and pass the cosmetics after `--`, like `female/band_tee,female/baggy_jeans`. It writes frames to `/tmp/jf/`, which has to exist. Don't commit the copy.

**Settings that were approved**
- `HZ` 2.8, `DAMP` 0.26, `LIMIT` 0.022: at most about 2 cm.
- `CENTER`, `RADII` and `raw()`: how much of each point moves.

**To build it for real**
1. Add the two bones in `tools/build_character_female.py`, and give her body weights with the same function as `raw()`.
2. Give the soft tops the same weights in `build()` in `tools/build_cosmetics.py`, so that skin and cloth move together. Armor and corsets stay stiff. Rebuild all of her tops and check each for skin coming through.
3. Swing the bones in a `SkeletonModifier3D`, like `core/content/drape.gd`.
4. Check ragdolls and the skeleton skin.

It is only for looks, so it needs no syncing.

**Checked so far:** only the Band Tee, in renders.
