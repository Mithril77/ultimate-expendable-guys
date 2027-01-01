class_name ItemPose
extends SkeletonModifier3D
## Holds up the right arm while there is an item in hand, and plays attacks, on top of
## the playing animation. Purely cosmetic.

## Where the item sits on the hand and chest bones.
const GRIP := Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3(-0.036, 0.08, 0))
const ON_HAND := Transform3D(Basis(Vector3.FORWARD, Vector3.UP, Vector3.RIGHT), Vector3(-0.036, 0.08, 0)) ## The right one of a pair of gloves.
const ON_BACK := Transform3D(Basis(Vector3(-0.82, 0.57, 0), Vector3(-0.57, -0.82, 0), Vector3(0, 0, 1)), Vector3(0.2, 0.36, 0.2))
const GRIP_AIMED := Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(-0.036, 0.08, 0))
const ON_BACK_AIMED := Transform3D(Basis(Vector3(0, 0, 1), Vector3(-0.57, -0.82, 0), Vector3(0.82, -0.57, 0)), Vector3(0.1, 0.24, 0.2))
const ON_BACK_JETPACK := Transform3D(Basis.IDENTITY, Vector3(0.0, -0.1, 0.24)) ## Strapped upright on the back.
const ON_BACK_BOARD := Transform3D(Basis(Vector3(0.82, -0.57, 0), Vector3(-0.57, -0.82, 0), Vector3(0, 0, -1)), Vector3(0.045, 0.24, 0.17)) ## Skateboards, wheels out.
const ON_BACK_BOW := Transform3D(Basis(Vector3(0.82, -0.57, 0), Vector3(-0.57, -0.82, 0), Vector3(0, 0, -1)), Vector3(0, 0.08, 0.19)) ## Flat across it.
const ON_BACK_GLOVES := Transform3D(Basis(Vector3.LEFT, Vector3.DOWN, Vector3.BACK), Vector3(0, -0.1, 0.22)) ## Hanging by their laces.
const ON_BELT := Transform3D(Basis.IDENTITY, Vector3(0.12, -0.1, 0.17)) ## Grenades and potions, also on the chest bone.
const ON_BELT_DOWN := Transform3D(Basis(Vector3.LEFT, Vector3.DOWN, Vector3.BACK), Vector3(0.12, -0.1, 0.17)) ## Knives and darts, point down.
const ON_BELT_FLAT := Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(0.12, -0.1, 0.17)) ## Slingshots, fork up, and C4.
const IN_ARMS := Transform3D(Basis(Vector3.LEFT, Vector3.UP, Vector3.FORWARD), Vector3(0, -0.3, -0.46)) ## On the chest bone, in both arms.
const PIG_IN_ARMS := Transform3D(Basis(Vector3.BACK, Vector3.UP, Vector3.LEFT), Vector3(0, -0.32, -0.56)) ## The same, but sideways.
const BLEND_RATE := 14.0

## Directions seen by the player: x right, y up, z backwards. `turn` is the chest's, in degrees to the left.
const HOLD := {turn = 0.0, arm = Vector3(0.35, -0.9, 0.25), fore = Vector3(0.1, 0.45, -0.9), item = Vector3(0.25, 0.95, 0.1)}
const HUG := {turn = 0.0, arm = Vector3(0.4, -0.85, -0.2), fore = Vector3(0.0, 0.0, -1.0), both = 1.0}
const REINS := {turn = 0.0, arm = Vector3(0.26, -0.78, -0.56), fore = Vector3(-0.18, -0.05, -0.98), both = 1.0}
## Share of the swing -> pose. The hit lands as the item passes straight ahead.
const SWING := {
	0.0: HOLD,
	0.17: {turn = -40.0, arm = Vector3(0.85, -0.15, 0.5), fore = Vector3(0.6, 0.6, 0.5), item = Vector3(0.3, 0.5, 0.8)},
	0.3: {turn = 5.0, arm = Vector3(0.6, -0.2, -0.75), fore = Vector3(0.15, 0.0, -1.0), item = Vector3(0.75, 0.05, -0.65)},
	0.43: {turn = 45.0, arm = Vector3(-0.1, -0.25, -0.95), fore = Vector3(-0.6, 0.0, -0.8), item = Vector3(-0.75, 0.05, -0.65)},
	0.6: {turn = 45.0, arm = Vector3(-0.1, -0.35, -0.9), fore = Vector3(-0.85, 0.1, -0.5), item = Vector3(-0.75, 0.2, 0.6)},
	1.0: HOLD,
}

const GUARD := {turn = 0.0, arm = Vector3(0.35, -0.9, 0.15), fore = Vector3(-0.1, 0.5, -0.85)}
const PUNCH := {
	0.0: GUARD,
	0.18: {turn = -25.0, arm = Vector3(0.6, -0.6, 0.55), fore = Vector3(0.0, 0.25, -1.0)},
	0.35: {turn = 30.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	0.5: {turn = 30.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	1.0: GUARD,
}
## With gloves on: both fists up at the chin. The one that isn't punching stays there.
const BOXING := {turn = 0.0, arm = Vector3(0.3, -0.85, -0.45), fore = Vector3(-0.2, 0.75, -0.65)}
const BOX := {
	0.0: BOXING,
	0.18: {turn = -28.0, arm = Vector3(0.6, -0.6, 0.45), fore = Vector3(0.0, 0.3, -1.0)},
	0.35: {turn = 35.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	0.5: {turn = 35.0, arm = Vector3(0.05, -0.05, -1.0), fore = Vector3(-0.1, 0.05, -1.0)},
	1.0: BOXING,
}

## Slow to start and to recover.
const HEAVY_SWING := {
	0.0: HOLD,
	0.2: {turn = -65.0, arm = Vector3(0.7, 0.05, 0.8), fore = Vector3(0.3, 0.7, 0.8), item = Vector3(-0.1, 0.5, 0.9)},
	0.38: {turn = -70.0, arm = Vector3(0.7, 0.05, 0.8), fore = Vector3(0.3, 0.7, 0.8), item = Vector3(-0.1, 0.5, 0.9)},
	0.46: {turn = 5.0, arm = Vector3(0.6, -0.2, -0.75), fore = Vector3(0.15, 0.0, -1.0), item = Vector3(0.75, 0.05, -0.65)},
	0.55: {turn = 60.0, arm = Vector3(-0.1, -0.25, -0.95), fore = Vector3(-0.6, 0.0, -0.8), item = Vector3(-0.75, 0.05, -0.65)},
	0.8: {turn = 65.0, arm = Vector3(-0.1, -0.35, -0.9), fore = Vector3(-0.85, 0.1, -0.5), item = Vector3(-0.75, 0.2, 0.6)},
	1.0: HOLD,
}
## `two` is how much the left hand reaches for the handle, below the right one. `face` is where the item's +X points, so that
## the hammer's head leads.
const HAMMER_HOLD := {turn = 0.0, arm = HOLD.arm, fore = HOLD.fore, item = HOLD.item, face = Vector3(0.0, 0.0, -1.0)}
const HAMMER_SWING := {
	0.0: HAMMER_HOLD,
	0.17: {turn = -50.0, arm = Vector3(0.6, -0.75, 0.3), fore = Vector3(0.35, 0.35, -0.6), item = Vector3(0.75, 0.6, 0.5), face = Vector3(0.5, 0.0, -0.75), two = 1.0},
	0.31: {turn = -60.0, arm = Vector3(0.65, -0.7, 0.4), fore = Vector3(0.45, 0.35, -0.5), item = Vector3(0.75, 0.45, 0.7), face = Vector3(0.7, 0.0, -0.75), two = 1.0},
	0.4: {turn = 0.0, arm = Vector3(0.3, -0.6, -0.6), fore = Vector3(-0.1, 0.1, -1.0), item = Vector3(0.3, 0.0, -0.95), face = Vector3(-0.95, 0.0, -0.3), two = 1.0},
	0.5: {turn = 50.0, arm = Vector3(-0.1, -0.5, -0.85), fore = Vector3(-0.7, 0.05, -0.65), item = Vector3(-0.95, 0.05, -0.2), face = Vector3(-0.2, 0.0, 0.95), two = 1.0},
	0.68: {turn = 55.0, arm = Vector3(-0.1, -0.5, -0.85), fore = Vector3(-0.75, 0.1, -0.55), item = Vector3(-0.9, 0.2, 0.2), face = Vector3(0.2, 0.0, 0.9), two = 1.0},
	1.0: HAMMER_HOLD,
}
## A skateboard, by both edges near its tail, up beside the shoulder. The left hand reaches across it, towards its +X, instead of
## down a handle. It is swung from the right to the left, flat side first, and the hands always stay out in front of the chest, or
## the arms would go through it.
const BOARD_HOLD := {turn = -14.0, arm = Vector3(0.3, -0.85, -0.45), fore = Vector3(-0.3, 0.12, -0.95), item = Vector3(0.62, 0.78, -0.05), face = Vector3(-0.75, 0.6, -0.2), two = 1.0}
const BOARD_SWING := {
	0.0: BOARD_HOLD,
	0.2: {turn = -56.0, arm = Vector3(0.6, -0.75, -0.2), fore = Vector3(0.45, 0.3, -0.85), item = Vector3(0.8, 0.6, 0.3), face = Vector3(-0.45, -0.35, -0.85), two = 1.0},
	0.27: {turn = -62.0, arm = Vector3(0.65, -0.75, -0.15), fore = Vector3(0.5, 0.35, -0.8), item = Vector3(0.75, 0.55, 0.45), face = Vector3(-0.45, -0.4, -0.8), two = 1.0},
	0.38: {turn = 0.0, arm = Vector3(0.25, -0.55, -0.8), fore = Vector3(-0.3, 0.05, -0.95), item = Vector3(0.25, 0.05, -0.95), face = Vector3(-0.45, -0.9, -0.15), two = 1.0},
	0.5: {turn = 52.0, arm = Vector3(-0.35, -0.6, -0.75), fore = Vector3(-0.9, 0.05, -0.4), item = Vector3(-0.95, -0.15, -0.25), face = Vector3(-0.1, -1.0, 0.1), two = 1.0},
	0.64: {turn = 60.0, arm = Vector3(-0.4, -0.65, -0.7), fore = Vector3(-0.95, 0.1, -0.25), item = Vector3(-0.9, -0.05, 0.25), face = Vector3(-0.1, -1.0, 0.0), two = 1.0},
	1.0: BOARD_HOLD,
}
const BOARD_WIDTH := 0.224 ## From one hand to the other.
## Heaved up over the head, held there, and brought down in front.
const SLAM := {
	0.0: HAMMER_HOLD,
	0.22: {turn = -15.0, arm = Vector3(0.35, 0.5, -0.75), fore = Vector3(-0.3, 0.9, -0.1), item = Vector3(0.0, 0.8, 0.6), face = Vector3(0.0, 0.6, -0.8), two = 1.0},
	0.43: {turn = -20.0, arm = Vector3(0.35, 0.85, -0.4), fore = Vector3(-0.35, 0.8, 0.3), item = Vector3(0.0, 0.2, 1.0), face = Vector3(0.0, 1.0, -0.2), two = 1.0},
	0.465: {turn = -5.0, arm = Vector3(0.2, 0.3, -0.9), fore = Vector3(-0.3, 0.5, -0.8), item = Vector3(0.0, 0.9, -0.5), face = Vector3(0.0, -0.5, -0.9), two = 1.0},
	0.5: {turn = 10.0, arm = Vector3(0.1, -0.7, -0.7), fore = Vector3(-0.3, -0.35, -0.9), item = Vector3(0.0, -0.45, -0.9), face = Vector3(0.0, -0.9, 0.45), two = 1.0},
	0.7: {turn = 10.0, arm = Vector3(0.1, -0.75, -0.65), fore = Vector3(-0.3, -0.4, -0.85), item = Vector3(0.0, -0.5, -0.85), face = Vector3(0.0, -0.85, 0.5), two = 1.0},
	1.0: HAMMER_HOLD,
}
## Wound up like a hammer swing, then the whole body turns once, SPIN_START to SPIN_END, with the blade held out.
const SPIN := {
	0.0: HAMMER_HOLD,
	0.2: {turn = -50.0, arm = Vector3(0.6, -0.75, 0.3), fore = Vector3(0.35, 0.2, -0.6), item = Vector3(0.8, 0.25, 0.5), face = Vector3(0.5, 0.0, -0.75), two = 1.0},
	0.42: {turn = -65.0, arm = Vector3(0.65, -0.75, 0.4), fore = Vector3(0.45, 0.1, -0.5), item = Vector3(0.75, 0.05, 0.75), face = Vector3(0.7, 0.0, -0.75), two = 1.0},
	0.52: {turn = 0.0, arm = Vector3(0.3, -0.6, -0.6), fore = Vector3(-0.1, 0.05, -1.0), item = Vector3(0.2, 0.0, -1.0), face = Vector3(-1.0, 0.0, -0.2), two = 1.0},
	0.74: {turn = 20.0, arm = Vector3(0.2, -0.6, -0.7), fore = Vector3(-0.3, 0.05, -0.95), item = Vector3(-0.3, 0.0, -0.95), face = Vector3(-0.95, 0.0, 0.3), two = 1.0},
	1.0: HAMMER_HOLD,
}
## Back over the shoulder, held there, and thrown. It leaves the hand just as the arm is straight.
const THROW_KNIFE := {
	0.0: HOLD,
	0.25: {turn = -45.0, arm = Vector3(0.75, 0.25, 0.6), fore = Vector3(0.0, 1.0, 0.25), item = Vector3(0.0, 0.45, 0.9)},
	0.46: {turn = -55.0, arm = Vector3(0.7, 0.3, 0.75), fore = Vector3(0.0, 0.9, 0.5), item = Vector3(0.0, 0.2, 1.0)},
	0.56: {turn = 15.0, arm = Vector3(0.3, 0.15, -0.95), fore = Vector3(0.0, 0.2, -1.0), item = Vector3(0.0, 0.7, -0.7)},
	0.72: {turn = 40.0, arm = Vector3(-0.05, -0.45, -0.9), fore = Vector3(-0.35, -0.4, -0.85), item = Vector3(-0.2, -0.3, -0.95)},
	1.0: HOLD,
}
## Held out in front while the left hand draws the band back to the cheek, and lets go halfway. `draw` is how much the left arm does.
const SLING_HOLD := {turn = 0.0, arm = HOLD.arm, fore = HOLD.fore, item = HOLD.item, face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.2, -0.6, -0.8), left_fore = Vector3(0.5, 0.3, -0.8)}
const SLING := {
	0.0: SLING_HOLD,
	0.22: {turn = 15.0, arm = Vector3(0.1, -0.1, -1.0), fore = Vector3(-0.1, 0.12, -1.0), item = Vector3(0.0, 1.0, 0.0), face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.1, -0.35, -0.95), left_fore = Vector3(0.6, 0.35, -0.75), draw = 1.0},
	0.42: {turn = 40.0, arm = Vector3(0.1, -0.05, -1.0), fore = Vector3(-0.05, 0.1, -1.0), item = Vector3(0.0, 1.0, 0.0), face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.95, -0.15, 0.1), left_fore = Vector3(0.85, 0.35, -0.45), draw = 1.0},
	0.5: {turn = 42.0, arm = Vector3(0.1, -0.05, -1.0), fore = Vector3(-0.05, 0.1, -1.0), item = Vector3(0.0, 1.0, 0.0), face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.95, -0.15, 0.15), left_fore = Vector3(0.85, 0.35, -0.4), draw = 1.0},
	0.6: {turn = 38.0, arm = Vector3(0.1, -0.1, -1.0), fore = Vector3(-0.05, 0.0, -1.0), item = Vector3(0.0, 0.95, -0.3), face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.95, -0.15, 0.3), left_fore = Vector3(0.4, 0.8, -0.1), draw = 1.0},
	1.0: SLING_HOLD,
}
## A hockey stick, drawn back while it is charged and then swept low past the feet, where the puck lies, and up again in front.
## As with the hammer, `face` is where it hits.
const SLAP_BACK := {turn = -55.0, arm = Vector3(0.75, -0.6, 0.35), fore = Vector3(0.5, 0.0, -0.55), item = Vector3(0.8, 0.35, 0.65), face = Vector3(0.1, -0.9, -0.3), two = 1.0}
const SLAP_CHARGE := {
	0.0: HAMMER_HOLD,
	0.4: {turn = -15.0, arm = Vector3(0.3, -0.85, -0.3), fore = Vector3(0.1, -0.45, -0.85), item = Vector3(0.3, -0.9, -0.25), face = Vector3(0.0, 0.0, -1.0), two = 1.0},
	1.0: SLAP_BACK,
}
const SLAP_SHOT := {
	0.0: SLAP_BACK,
	0.2: {turn = 5.0, arm = Vector3(0.2, -0.85, -0.45), fore = Vector3(0.0, -0.5, -0.85), item = Vector3(0.25, -0.9, -0.3), face = Vector3(0.0, 0.0, -1.0), two = 1.0},
	0.4: {turn = 45.0, arm = Vector3(-0.1, -0.5, -0.85), fore = Vector3(-0.5, 0.0, -0.85), item = Vector3(-0.55, 0.15, -0.8), face = Vector3(-0.6, 0.6, 0.5), two = 1.0},
	0.65: {turn = 50.0, arm = Vector3(-0.1, -0.5, -0.85), fore = Vector3(-0.6, 0.15, -0.75), item = Vector3(-0.7, 0.4, -0.6), face = Vector3(-0.5, 0.5, 0.7), two = 1.0},
	1.0: HAMMER_HOLD,
}
## A bow, lifted and then drawn with the other hand on its string, and let go. All of it is played in a mirror, see `_pose_bow`:
## the bow is in the left hand.
const BOW_DRAWN := {turn = 72.0, arm = Vector3(-0.6, 0.06, -0.8), fore = Vector3(-0.5, 0.16, -0.87), item = Vector3(0.0, 1.0, 0.0), face = Vector3(0.0, 0.0, -1.0), left_arm = Vector3(-0.35, -0.1, 0.9), left_fore = Vector3(-0.1, 0.2, -1.0), two = 1.0}
const BOW_CHARGE := {
	0.0: SLING_HOLD,
	BowModel.RAISING: {turn = 35.0, arm = Vector3(-0.2, -0.2, -1.0), fore = Vector3(-0.3, 0.14, -0.95), item = Vector3(0.0, 1.0, 0.0), face = Vector3(0.0, 0.0, -1.0), left_arm = SLING_HOLD.left_arm, left_fore = SLING_HOLD.left_fore, two = 1.0},
	1.0: BOW_DRAWN,
}
const LOOSE := {
	0.0: {turn = 72.0, arm = BOW_DRAWN.arm, fore = BOW_DRAWN.fore, item = BOW_DRAWN.item, face = BOW_DRAWN.face, left_arm = BOW_DRAWN.left_arm, left_fore = BOW_DRAWN.left_fore, draw = 1.0},
	0.3: {turn = 74.0, arm = BOW_DRAWN.arm, fore = BOW_DRAWN.fore, item = Vector3(0.0, 1.0, -0.12), face = BOW_DRAWN.face, left_arm = Vector3(-0.35, -0.1, 0.95), left_fore = Vector3(-0.35, 0.75, -0.3), draw = 1.0},
	1.0: SLING_HOLD,
}
const UNWIND_TIME := 0.25 ## Seconds to lower it again when a charge is called off.
## Holds it out and squeezes.
const PRESS := {
	0.0: HOLD,
	0.35: {turn = 5.0, arm = Vector3(0.3, -0.55, -0.75), fore = Vector3(0.0, 0.5, -0.85), item = Vector3(0.1, 1.0, -0.15)},
	0.6: {turn = 5.0, arm = Vector3(0.3, -0.6, -0.7), fore = Vector3(0.0, 0.42, -0.9), item = Vector3(0.1, 1.0, -0.3)},
	1.0: HOLD,
}
const SPIN_START := 0.42
const SPIN_END := 0.74
## Tips it up to the mouth, holds it there and puts it down.
const DRINK := {
	0.0: HOLD,
	0.3: {turn = 0.0, arm = Vector3(0.3, -0.25, -0.9), fore = Vector3(-0.45, 0.75, 0.35), item = Vector3(-0.15, 0.25, 0.95)},
	0.75: {turn = 0.0, arm = Vector3(0.3, -0.15, -0.9), fore = Vector3(-0.45, 0.75, 0.35), item = Vector3(-0.15, -0.15, 1.0)},
	1.0: HOLD,
}
## `both` is how much the left arm mirrors the right one.
const SHOVE := {
	0.0: GUARD,
	0.15: {turn = 0.0, arm = Vector3(0.45, -0.8, 0.4), fore = Vector3(0.05, 0.5, -0.9), both = 1.0},
	0.32: {turn = 0.0, arm = Vector3(0.15, -0.1, -1.0), fore = Vector3(-0.05, 0.15, -1.0), both = 1.0},
	0.55: {turn = 0.0, arm = Vector3(0.15, -0.1, -1.0), fore = Vector3(-0.05, 0.15, -1.0), both = 1.0},
	1.0: GUARD,
}
const AIM := {turn = -35.0, arm = Vector3(0.5, -0.85, 0.1), fore = Vector3(-0.2, 0.5, -0.85), item = Vector3.UP, left_arm = Vector3(-0.1, -0.7, -0.7), left_fore = Vector3(0.85, 0.5, -0.65)}
## The kick of a crossbow. The arrow is gone at once.
const SHOOT := {
	0.0: AIM,
	0.15: {turn = -45.0, arm = Vector3(0.55, -0.75, 0.4), fore = Vector3(-0.2, 0.7, -0.7), item = Vector3(0, 1, 0.25), left_arm = Vector3(-0.1, -0.75, -0.5), left_fore = Vector3(0.85, 0.75, -0.5)},
	1.0: AIM,
}
## One-handed pistol aim, arm extended forward.
const PISTOL := {turn = -20.0, arm = Vector3(0.05, -0.15, -1.0), fore = Vector3(-0.05, 0.15, -1.0), item = Vector3.UP}
## The kick of a pistol: muzzle snaps up and back.
const PISTOL_SHOOT := {
	0.0: PISTOL,
	0.15: {turn = -28.0, arm = Vector3(0.08, 0.05, -0.95), fore = Vector3(-0.05, 0.55, -0.8), item = Vector3(0.0, 0.85, 0.5)},
	1.0: PISTOL,
}
## The left arm, holding the legs of whoever is over the shoulder.
const CARRY_ARM := Vector3(-0.35, -0.75, -0.45)
const CARRY_FORE := Vector3(0.2, 0.35, -0.9)
const MOVES: Dictionary[StringName, Dictionary] = {swing = SWING, board_swing = BOARD_SWING, heavy_swing = HEAVY_SWING, punch = PUNCH, box = BOX, shove = SHOVE, shoot = SHOOT, pistol_shoot = PISTOL_SHOOT, hammer_swing = HAMMER_SWING, slam = SLAM, spin = SPIN, throw_knife = THROW_KNIFE, sling = SLING, loose = LOOSE, press = PRESS, drink = DRINK, slap_shot = SLAP_SHOT}
const PITCHED_MOVES: Array[StringName] = [&"swing", &"board_swing", &"heavy_swing", &"punch", &"box", &"shove", &"hammer_swing", &"slam", &"sling", &"loose", &"throw_knife"]

## Bends in degrees: at the knuckles, mid-finger, and the thumb's across the palm and away from it.
const FIST := {fingers = 85.0, tips = 95.0, thumb = 55.0, thumb_out = 14.0}
const WRAP := {fingers = 50.0, tips = 56.0, thumb = 40.0, thumb_out = 34.0} ## Round the handle of an item.
const LOWER_GRIP := 0.2 ## Metres down the handle from the right hand to the left one.
const COMBO_TIME := 1.5 ## Seconds from one punch to the next for it to come from the other hand.
const FLAT := {fingers = -6.0, tips = -36.0, thumb = 0.0, thumb_out = 0.0}

## Null when unarmed.
var item: ItemDef:
	set(value):
		var just_shot := item != null and value != null and item.turns_into(value.id)
		if item != value:
			charging = null
			_charge = 0.0
		item = value
		if value and not just_shot: # A throw goes on after the item has left the hands.
			_time = INF
## The attack that they are winding up for, or null.
var charging: AttackDef
## True with someone over the left shoulder.
var carrying := false
## True while riding a mount.
var riding := false
## The player's level facing, seen from the model.
var facing := Basis.IDENTITY
## How far the player looks up, for what is aimed.
var pitch := 0.0
## False while the arms are needed for something else, like climbing.
var free := true

var _attack: AttackDef
var _is_left := false ## Punching with the left hand.
var _carry_weight := 0.0
var _ride_weight := 0.0
var _charge := 0.0 ## How far it is wound up, from 0 to 1.
var _time := INF ## Seconds into the attack.


func _init() -> void:
	influence = 0.0


static func on_back(stowed: ItemDef) -> Transform3D:
	return ON_BACK_BOW if stowed.is_bow else ON_BACK_GLOVES if stowed.glove else ON_BACK_JETPACK if stowed.is_jetpack else ON_BACK_BOARD if stowed.is_skateboard else ON_BACK_AIMED if stowed.is_aimed else ON_BELT if stowed.is_grenade or not stowed.drinks.is_empty() else ON_BELT_FLAT if stowed.is_slingshot or stowed.is_c4() else ON_BELT_DOWN if stowed.is_thrown_heavily() or stowed.is_dart else ON_BACK


func start(attack: AttackDef) -> void:
	var is_combo := attack != null and _attack != null and attack.move in [&"punch", &"box"] and _attack.move == attack.move and _time < COMBO_TIME
	_is_left = is_combo and not _is_left
	_attack = attack
	_time = 0.0
	_charge = 0.0


func is_attacking() -> bool:
	return _attack != null and _time < _attack.duration


## How far a charged attack is wound up, from 0 to 1.
func wound_up() -> float:
	return _charge


func advance(delta: float) -> void:
	_time += delta
	_charge = move_toward(_charge, 1.0 if charging else 0.0, delta / (charging.charge_seconds if charging else UNWIND_TIME))
	_carry_weight = move_toward(_carry_weight, 1.0 if carrying else 0.0, BLEND_RATE * delta)
	_ride_weight = move_toward(_ride_weight, 1.0 if riding else 0.0, BLEND_RATE * delta)
	influence = move_toward(influence, 1.0 if free and (item or carrying or riding or is_attacking()) else 0.0, BLEND_RATE * delta)


func _process_modification_with_delta(_delta: float) -> void:
	var in_arms := item != null and item.in_arms
	var aimed := item != null and item.is_aimed
	var pistol := item != null and item.is_pistol
	var gloved := item != null and item.glove != null
	var bow := item != null and item.is_bow
	var move_name: StringName = &"pistol_shoot" if pistol and _attack != null and _attack.move == &"shoot" else _attack.move if _attack != null else &""
	var pose: Dictionary = _pose_at(MOVES[move_name], _time / _attack.duration) if is_attacking() else _pose_at(BOW_CHARGE if bow else SLAP_CHARGE, _charge) if _charge > 0.0 else SLING_HOLD if bow else REINS if riding else HUG if in_arms else PISTOL if pistol else AIM if aimed else BOARD_HOLD if item and item.is_skateboard else BOXING if gloved else HOLD if item else GUARD
	var level := facing
	var pitched := aimed or bow and _charge > 0.0 or (is_attacking() and _attack.move in PITCHED_MOVES)
	if pitched:
		facing *= Basis(Vector3.RIGHT, clampf(pitch, TorsoTwist.MIN_PITCH, TorsoTwist.MAX_PITCH))
	if is_attacking() and _attack.move == &"spin":
		var spin := Basis(Vector3.UP, TAU * smoothstep(SPIN_START, SPIN_END, _time / _attack.duration))
		var root := get_skeleton().get_parentless_bones()[0]
		get_skeleton().set_bone_global_pose(root, Transform3D(spin) * get_skeleton().get_bone_global_pose(root))
		facing = spin * facing
	var is_left := _is_left and (item == null or gloved)
	var turn: float = -pose.turn if is_left or bow else pose.turn
	var skeleton := get_skeleton()
	var head := skeleton.find_bone("head")
	var looking := skeleton.get_bone_global_pose(head).basis
	for bone_name: String in ["spine", "chest"]:
		var bone := skeleton.find_bone(bone_name)
		_turn(skeleton, bone, Basis(Vector3.UP, deg_to_rad(turn) / 2.0) * skeleton.get_bone_global_pose(bone).basis)
	_turn(skeleton, head, looking)

	if _ride_weight > 0.0:
		for side: String in ["_l", "_r"]:
			var s := -1.0 if side == "_l" else 1.0
			var thigh := skeleton.find_bone("thigh" + side)
			var shin := skeleton.find_bone("shin" + side)
			var thigh_rest := skeleton.get_bone_global_rest(thigh).basis
			var shin_rest := skeleton.get_bone_global_rest(shin).basis
			var thigh_goal := _aim(thigh_rest, Vector3(s * 0.56, -0.56, -0.60))
			var shin_goal := _aim(thigh_goal * thigh_rest.inverse() * shin_rest, Vector3(s * 0.16, -0.96, 0.22))
			for pair in [[thigh, thigh_goal], [shin, shin_goal]]:
				var bone: int = pair[0]
				var goal: Basis = pair[1]
				var from := skeleton.get_bone_global_pose(bone).basis.get_rotation_quaternion()
				_turn(skeleton, bone, Basis(from.slerp(goal.get_rotation_quaternion(), _ride_weight)))

	var shoving := _attack != null and _attack.move == &"shove"
	if _carry_weight > 0.0:
		_pose_arm(skeleton, "_l", CARRY_ARM, CARRY_FORE, _carry_weight, false)
		if item == null and not is_attacking():
			facing = level
			return # The right arm is free to swing along.
	if bow:
		_pose_bow(skeleton, pose)
		facing = level
		return
	if gloved and not carrying:
		var side := "_r" if is_left else "_l"
		var flip := Vector3(1.0 if is_left else -1.0, 1, 1)
		_pose_arm(skeleton, side, BOXING.arm * flip, BOXING.fore * flip, 1.0, false)
		_pose_fingers(skeleton, side, FIST, 1.0)
	if is_left:
		_pose_arm(skeleton, "_l", pose.arm * Vector3(-1, 1, 1), pose.fore * Vector3(-1, 1, 1), 1.0, false)
		_pose_fingers(skeleton, "_l", FIST, 1.0)
		facing = level
		return
	_pose_arm(skeleton, "_r", pose.arm, pose.fore, 1.0, shoving)
	_pose_fingers(skeleton, "_r", FIST if riding else FLAT if in_arms else WRAP if item and not gloved else FLAT if shoving else FIST, 1.0)
	if pose.get("both", 0.0) > 0.0:
		var mirror := Vector3(-1, 1, 1)
		_pose_arm(skeleton, "_l", pose.arm * mirror, pose.fore * mirror, pose.both, shoving)
		_pose_fingers(skeleton, "_l", FIST if riding else FLAT, pose.both)
	var draw: float = 0.0 if carrying else 1.0 if aimed and not pistol else pose.get("draw", 0.0)
	if draw > 0.0:
		_pose_arm(skeleton, "_l", pose.left_arm, pose.left_fore, draw, false)
		_pose_fingers(skeleton, "_l", WRAP, draw)
	if item and not in_arms and not gloved:
		# The fist closes round the item, so the item's direction decides the hand's.
		var up: Vector3 = (facing * pose.item).normalized()
		var ahead := skeleton.get_bone_global_pose(skeleton.find_bone("forearm_r")).basis.y.slide(up).normalized()
		if aimed:
			ahead = (facing * Vector3.FORWARD).slide(up).normalized()
		elif pose.has("face"):
			ahead = (facing * pose.face).slide(up).normalized()
		_turn(skeleton, skeleton.find_bone("hand_r"), Basis(ahead, up, ahead.cross(up)) * GRIP.basis.inverse())
		if pose.get("two", 0.0) > 0.0 and not carrying:
			_reach_handle(skeleton, skeleton.get_bone_global_pose(skeleton.find_bone("hand_r")) * GRIP.origin + (ahead * BOARD_WIDTH if item.is_skateboard else -up * LOWER_GRIP), pose.two)
	facing = level


## The left hand holds the bow and the right one draws it, which leaves that free otherwise.
func _pose_bow(skeleton: Skeleton3D, pose: Dictionary) -> void:
	var mirror := Vector3(-1, 1, 1)
	if pose.get("draw", 0.0) > 0.0:
		_pose_arm(skeleton, "_r", pose.left_arm * mirror, pose.left_fore * mirror, pose.draw, false)
		_pose_fingers(skeleton, "_r", WRAP, pose.draw)
	_pose_fingers(skeleton, "_l", WRAP, 1.0)
	if carrying:
		return # That arm has their legs to hold.
	_pose_arm(skeleton, "_l", pose.arm * mirror, pose.fore * mirror, 1.0, false)
	var up: Vector3 = (facing * (pose.item * mirror)).normalized()
	var ahead: Vector3 = (facing * (pose.face * mirror)).slide(up).normalized()
	var hand := skeleton.find_bone("hand_l")
	var grip := grip_left(skeleton)
	_turn(skeleton, hand, Basis(ahead, up, ahead.cross(up)) * grip.basis.inverse())
	if pose.get("two", 0.0) > 0.0:
		var nock := skeleton.get_bone_global_pose(hand) * grip.origin + up * BowModel.NOCK_HEIGHT - ahead * BowModel.string_at(_charge)
		_reach_handle(skeleton, nock, pose.two, "_r")


## GRIP for the left hand.
static func grip_left(skeleton: Skeleton3D) -> Transform3D:
	var rest := func(bone: String) -> Transform3D: return skeleton.get_bone_global_rest(skeleton.find_bone(bone))
	var flipped := Transform3D(Basis.from_scale(Vector3(-1, 1, 1)))
	return rest.call("hand_l").affine_inverse() * flipped * rest.call("hand_r") * GRIP * Transform3D(Basis.from_scale(Vector3(1, 1, -1)))


## Brings one hand to `grip`, such as further down what the other one holds.
func _reach_handle(skeleton: Skeleton3D, grip: Vector3, weight: float, side := "_l") -> void:
	var at := func(bone: String) -> Vector3: return skeleton.get_bone_global_pose(skeleton.find_bone(bone + side)).origin
	var shoulder: Vector3 = at.call("upper_arm")
	var upper: float = shoulder.distance_to(at.call("forearm"))
	var lower: float = at.call("forearm").distance_to(at.call("hand"))
	var gap := grip - shoulder
	var reach := clampf(gap.length() - GRIP.origin.y, absf(upper - lower) + 0.01, upper + lower - 0.01) # The wrist stops short of it.
	var way := gap.normalized()
	var along := (upper * upper - lower * lower + reach * reach) / (2.0 * reach)
	var out := (facing * _elbow_way()).slide(way).normalized() # Where the elbow goes.
	var elbow := way * along + out * sqrt(maxf(upper * upper - along * along, 0.0))
	_pose_arm(skeleton, side, facing.inverse() * elbow, facing.inverse() * (way * reach - elbow), weight, false)
	_pose_fingers(skeleton, side, WRAP, weight)


## A board is held close across the chest, so there the left elbow stays well out in front of it. Bows are drawn with the right arm.
func _elbow_way() -> Vector3:
	if item.is_bow:
		return Vector3(0.7, 0.1, 1.0)
	return Vector3(-0.6, -1.0, 0.0) if not item.is_skateboard else Vector3(-0.75, -0.7, -0.7)


## Points one arm. `weight` is how far to go there from the playing animation. `palm_out` turns
## the fingers up and the palm forward.
func _pose_arm(skeleton: Skeleton3D, side: String, arm_way: Vector3, fore_way: Vector3, weight: float, palm_out: bool) -> void:
	var arm := skeleton.find_bone("upper_arm" + side)
	var fore := skeleton.find_bone("forearm" + side)
	var hand := skeleton.find_bone("hand" + side)
	var arm_rest := skeleton.get_bone_global_rest(arm).basis
	var fore_rest := skeleton.get_bone_global_rest(fore).basis
	var arm_now := _aim(arm_rest, facing * arm_way)
	var fore_now := _aim(arm_now * arm_rest.inverse() * fore_rest, facing * fore_way)
	var goals: Dictionary[int, Basis] = {arm: arm_now, fore: fore_now, hand: fore_now * fore_rest.inverse() * skeleton.get_bone_global_rest(hand).basis}
	if palm_out:
		var hand_rest := skeleton.get_bone_global_rest(hand).basis
		var fingers := hand_rest.y.normalized()
		var palm := (Vector3.LEFT if side == "_r" else Vector3.RIGHT).slide(fingers).normalized()
		var from_rest := Basis(fingers, palm, fingers.cross(palm)).inverse()
		goals[hand] = facing * Basis(Vector3.UP, Vector3.FORWARD, Vector3.UP.cross(Vector3.FORWARD)) * from_rest * hand_rest
	for bone in goals:
		var from := skeleton.get_bone_global_pose(bone).basis.get_rotation_quaternion()
		goals[bone] = Basis(from.slerp(goals[bone].get_rotation_quaternion(), weight))
	for bone in goals:
		_turn(skeleton, bone, goals[bone])
	# These helper bones turn half as far as the limb below them.
	for helper: String in ["shoulder", "elbow"]:
		var bone := skeleton.find_bone(helper + side)
		var below := arm if helper == "shoulder" else fore
		var rest := skeleton.get_bone_rest(below).basis.get_rotation_quaternion()
		var turned := skeleton.get_bone_pose_rotation(below) * rest.inverse()
		skeleton.set_bone_pose_rotation(bone, Quaternion.IDENTITY.slerp(turned, 0.5) * skeleton.get_bone_rest(bone).basis.get_rotation_quaternion())


func _pose_fingers(skeleton: Skeleton3D, side: String, shape: Dictionary, weight: float) -> void:
	var inward := Vector3.FORWARD if side == "_r" else Vector3.BACK # Turning about this closes the hand.
	var turns: Dictionary[String, Basis] = {
		fingers = Basis(inward, deg_to_rad(shape.fingers)),
		tips = Basis(inward, deg_to_rad(shape.tips)),
		thumb = Basis(inward, deg_to_rad(shape.thumb_out)) * Basis(Vector3.LEFT, deg_to_rad(shape.thumb)),
	}
	for part in turns:
		var bone := skeleton.find_bone(part + side)
		var rest := skeleton.get_bone_global_rest(bone).basis.orthonormalized()
		var turn := (rest.inverse() * turns[part] * rest).get_rotation_quaternion()
		skeleton.set_bone_pose_rotation(bone, skeleton.get_bone_rest(bone).basis.get_rotation_quaternion() * Quaternion.IDENTITY.slerp(turn, weight))


func _pose_at(moves: Dictionary, share: float) -> Dictionary:
	var times := moves.keys()
	var next := 1
	while times[next] < share:
		next += 1
	var from: Dictionary = moves[times[next - 1]]
	var to: Dictionary = moves[times[next]]
	var weight := smoothstep(times[next - 1], times[next], share)
	var pose := {turn = lerpf(from.turn, to.turn, weight), both = lerpf(from.get("both", 0.0), to.get("both", 0.0), weight), two = lerpf(from.get("two", 0.0), to.get("two", 0.0), weight), draw = lerpf(from.get("draw", 0.0), to.get("draw", 0.0), weight)}
	for part: String in ["arm", "fore", "item", "face", "left_arm", "left_fore"]:
		if from.has(part):
			pose[part] = from[part].normalized().slerp(to[part].normalized(), weight)
	return pose


## The shortest turn that points a bone, which runs along its own +Y, in a direction.
func _aim(from: Basis, direction: Vector3) -> Basis:
	return Basis(Quaternion(from.y.normalized(), direction.normalized())) * from


func _turn(skeleton: Skeleton3D, bone: int, basis_now: Basis) -> void:
	skeleton.set_bone_global_pose(bone, Transform3D(basis_now, skeleton.get_bone_global_pose(bone).origin))
