# The Skeleton skin

**Task:** An unlockable skin colour that turns the whole body into a skeleton. Then: its feet stuck out through the roller blades.

**Decisions**
- It is a `skin` cosmetic with `bones` and `her_bones`. The body's own meshes stay, but `hollow` in the skin shader draws only their undergarments and irises, so eye colours and undergarments work.
- Clothes on it use `skin_hollow.gdshader`, which also draws their insides.
- It is rare (asked for). The Face section is hidden while it is on. The dead have dark sockets.
- The feet are a mesh of their own, `Feet`, shown only while the body's `Legs` are. Clothes that hide the legs bring shoes, and skates stand higher than bare feet.
- `Burn` clears `layers` instead of hiding the hollow body, because hiding `Legs` would hide the feet.

**Files:** `tools/build_skeleton.py`, `tools/build_cosmetics.py` (`apart` in `build()`), `content/cosmetics/skeleton/`, `core/content/cosmetic_def.gd`, `core/player/model/` (skin shaders, `burn.gd`, `dismember.gd`, `character_model.gd`), `core/ui/wardrobe.gd`.

**State:** On `next`. Every lower was looked at on it, standing. Only a few uppers were. A real match and multiplayer are untested.

**Next steps:** Look at the other uppers on it, for gaps at the collar and cuffs.
