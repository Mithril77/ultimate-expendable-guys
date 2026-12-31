# Construction outfit

**Task:** a hi-vis vest for him (open, bare chest), a hard hat and a traffic cone hat for both bodies.

**Decisions**
- The cone is a hat, not a prop.
- Hats sit just above the eyes. Any lower covers them.
- The colours are faded, with dirt and no shine: Johnathan found the first bright neon too bright and shiny next to the older cosmetics.
- The cone leans at rest, and bends with four blend shapes that `cone_motion.gd` drives from `Dangle`, like the animal hats' ears. Johnathan asked for less wobble than the first version: how far it bends is `FURTHER` in `traffic_cone()`, and how quickly it settles is `drag` in `traffic_cone.tscn`.

**Files:** `tools/build_cosmetics.py` (`hi_vis_vest`, `hard_hat`, `traffic_cone` and their palettes), `content/cosmetics/{hi_vis_vest,hard_hat,traffic_cone}`, `content/items/{hard_hat,traffic_cone}`.

**State:** on `next`. Checked in renders only, standing, running and crouching. Untested in a real match and as a ragdoll.

**Next steps:** Johnathan's verdict on the colours and the wobble.

**Dead ends:** bands painted by height on the bent cone come out jagged. They follow the model's own edges instead.
