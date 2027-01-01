# Pony rework

**Task:** a less cartoony pony, momentum riding like the horses of Breath of the Wild, and new animations for pony and rider.

**Decisions** (rules are in `docs/DECISIONS.md`)
- Riding has its own step, like the skateboard: `core/player/riding.gd`, with all its numbers at the top. It shares `skate_heading` and `skate_turn`, and adds the synced `rear`.
- Top speed is what sprinting on it used to be (15 m/s), now without Sprint. The jump is as high as before.
- `core/content/pony_model.gd` places the hooves by gait and bends the legs to reach them; the numbers for each gait are in the tables at the top. `core/player/model/ride_pose.gd` seats the rider. Poses for riding share `limb_pose.gd`.
- Knocked out or dead, it now falls on its side.

**State:** unit tests pass. Ridden alone on flat ground by a script. Never played by a person, on slopes and along walls, or over a network.

**Next:** the owner's verdict on speed, turning and braking, and the Multiplayer check.
