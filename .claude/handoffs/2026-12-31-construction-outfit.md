# Construction outfit

**Task:** a hi-vis vest for him (open, bare chest), a hard hat and a traffic cone hat for both bodies.

**Decisions**
- The cone is a hat, not a prop.
- Hats sit just above the eyes. Any lower covers them.
- The colours are faded, with dirt and no shine: Johnathan found the first bright neon too bright and shiny next to the older cosmetics.
- The cone is straight and rigid, and only its top moves slightly, as Johnathan asked after trying floppier versions. `cone_motion.gd` bends it with four blend shapes, driven by `Dangle`. `BEND` and `STIFF` in `traffic_cone()` say how far and from what height.

**Files:** `tools/build_cosmetics.py` (`hi_vis_vest`, `hard_hat`, `traffic_cone` and their palettes), `content/cosmetics/{hi_vis_vest,hard_hat,traffic_cone}`, `content/items/{hard_hat,traffic_cone}`.

**State:** on `next`. Checked in renders only, standing, running and crouching. Untested in a real match and as a ragdoll.

**Next steps:** Johnathan's verdict on the colours and the wobble.

**Dead ends:** a cone that leans at rest or bends all the way down. Bands painted by height on it came out jagged, so they follow the model's own edges.
