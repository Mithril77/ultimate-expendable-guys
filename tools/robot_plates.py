"""The steel plates of the Robot skin: seams, rivets, joints and a few wires, painted over the bare body in steel tones.

Front and back of the trunk are seen straight on. Arms and legs are unrolled: across is how far round the limb a spot is, 0 on
the outside and more towards the front. Up and down is the height, or for arms how far down from the shoulder. Everything is
placed on his body, and spots on hers are brought to where they would be on him.
"""
import numpy as np

import build_character as body
import tattoos

FINE = 2  # This many times finer than the rest of the game's pixels, so that seams are thin.
STEEL = ["3b4148", "565e67", "717a84", "89929b", "a0a8b0"]  # Dark to light, in place of the skin's.
SEAM, EDGE, HOLE, JOINT, RIB = "1d2125", "b9c1c7", "0f1113", "373c42", "24282d"
WIRES = ["9c3430", "c29a35", "3a7ba3"]
MOUTH = {"m": "2b3035", "n": "5b636c", "o": "69727b"}
WIDE = .0021  # Half of a seam.

FRONT = [  # Seams.
    ((0, 1.440), (0, 1.298)),
    ((0, 1.298), (.060, 1.290), (.130, 1.303), (.165, 1.335), (.178, 1.400), (.170, 1.450)),
    ((.062, 1.291), (.062, 1.235), (.076, 1.200), (.076, 1.062), (.050, 1.036), (0, 1.036)),
    ((0, 1.216), (.069, 1.216)), ((0, 1.128), (.076, 1.128)), ((.076, 1.200), (.240, 1.186)), ((.076, 1.078), (.240, 1.084)),
    ((0, .952), (.060, .968), (.130, 1.018), (.240, 1.030)), ((0, .952), (0, .836)), ((.050, .858), (.100, .905), (.165, .965)),
]
COLLAR = ((0, 1.440), (.050, 1.424), (.100, 1.434), (.160, 1.470))
BACK = [
    ((.022, 1.462), (.022, 1.000)), *(((0, z), (.022, z)) for z in np.arange(1.02, 1.46, .040)),
    ((.022, 1.436), (.100, 1.440), (.152, 1.402), (.140, 1.330), (.062, 1.288), (.022, 1.288)), ((.140, 1.330), (.240, 1.318)),
    ((.022, 1.200), (.240, 1.186)), ((.022, 1.084), (.240, 1.084)), ((0, 1.000), (.060, 1.002), (.240, 1.030)), ((0, 1.000), (0, .840)),
    ((.022, .885), (.090, .872), (.170, .890)),
]
ROUND = .36
ARM = [
    *(((-ROUND, v), (ROUND, v)) for v in (.088, .222, .292, .470, .512, .600, .676, .712)),
    ((0, .088), (0, .222)), ((-.110, .088), (-.100, .222)), ((-.110, .155), (0, .155)),
    ((.056, .292), (.040, .470)), ((-.096, .292), (-.080, .470)), ((-.088, .385), (.048, .385)),
]
LEG = [
    *(((-.5, z), (.5, z)) for z in (.585, .450, .142)),
    ((0, .850), (0, .585)), ((.190, .800), (.120, .585)), ((-.190, .800), (-.120, .585)), ((0, .705), (.158, .705)), ((-.160, .745), (0, .745)),
    ((.050, .450), (.040, .142)), ((.150, .450), (.110, .142)), ((-.056, .450), (-.046, .142)), ((-.5, .310), (-.050, .310)), ((.046, .250), (.130, .250)),
    ((.070, .585), (.062, .548), (.072, .500), (.084, .450)), ((.146, .585), (.156, .548), (.146, .500), (.130, .450)),
]
RIVETS = {
    "front": ((.018, 1.424), (.018, 1.314), (.150, 1.420), (.148, 1.330), (.060, 1.052), (.016, 1.052), (.092, 1.182), (.092, 1.094), (.016, .972), (.100, 1.016), (.016, 1.200), (.016, 1.144)),
    "back": ((.038, 1.420), (.130, 1.402), (.124, 1.336), (.038, 1.304), (.038, 1.184), (.120, 1.176), (.038, 1.100), (.120, 1.100), (.018, .984), (.110, .992)),
    "arm": tuple((u, v) for v in (.104, .206, .308, .454) for u in (-.026, .026, .120, -.130)),
    "leg": tuple((u, z) for z in (.825, .602, .434, .158) for u in (-.022, .022, .100, -.100)),
}
# Where a plate is missing and wires show: the sheet, its corners, and the side it is on, or 0 for both.
HOLES = (("front", (.096, 1.096), (.140, 1.168), -1), ("arm", (.060, .232), (.110, .282), 0), ("leg", (-.138, .478), (-.078, .556), 0))


def near(u, v, path, scale):
    """How far spots are from a line, in metres on this body."""
    found, spots = np.full(len(u), np.inf), np.stack([u, v], 1) * scale
    for a, b in zip(path, path[1:]):
        a, b = np.array(a) * scale, np.array(b) * scale
        t = np.clip((spots - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        found = np.minimum(found, np.linalg.norm(spots - a - t[:, None] * (b - a), axis=1))
    return found


def plates(fit, head):
    """What gives the colour and the cover at spots on a body. fit: HIS or HERS of the tattoos. head: brings spots on its head to his."""
    widths, (his, own) = fit["widths"], [np.append(h, top) for h, top in zip(fit["heights"], (1.575, head["top"]))]
    arms, legs = (np.array(fit["joints"][name], float) for name in ("arm", "leg"))
    reach = np.linalg.norm(np.diff(arms[:3], axis=0), axis=1).sum() / .524
    scales = {"front": (widths[0], 1), "back": (widths[0], 1), "arm": (widths[2], reach), "leg": (widths[1], 1)}
    rgb = lambda code: np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)], float)

    def spots(p, n):
        """Which sheet each spot is on, and where."""
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        at, found = np.stack([side, forward, z], 1), {}
        arm = fit["on_arm"](p)
        best, u, v, start = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros(len(p)), 0.0
        for i, (a, b) in enumerate(zip(arms, arms[1:])):
            long = np.linalg.norm(b - a)
            t = (at - a) @ (b - a) / long
            far = np.linalg.norm(at - a - np.clip(t, 0, long)[:, None] * (b - a) / long, axis=1)
            held = np.clip(t, -1 if i == 0 else 0, long if i < len(arms) - 2 else 9)
            out, closer = at - a - held[:, None] * (b - a) / long, far < best
            best[closer], v[closer] = far[closer], (start + held)[closer] / reach
            u[closer] = (np.arctan2(out[:, 1], out[:, 0]) * .055)[closer]
            start += long
        high = np.interp(z, own, his)
        leg = ~arm & (z < .84) & (high < .86)
        found["arm"] = arm, u, v
        middle = [np.interp(z, legs[::-1, 2], legs[::-1, k]) for k in (0, 1)]
        found["leg"] = leg & (z > .10), np.arctan2(forward - middle[1], side - middle[0]) * np.interp(z, (.15, .45, .60, .80), (.055, .065, .080, .100)), z
        trunk = ~arm & ~leg & (z < own[-1])
        flank = (np.abs(n[:, 0]) > np.abs(n[:, 1])) * np.maximum(.065 * widths[0] - np.abs(forward), 0)
        for name, here in (("front", forward > 0), ("back", forward <= 0)):
            found[name] = trunk & here, (side + flank) / widths[0], high
        return found

    def lines(p, n, wide):
        """Whether there is a seam."""
        found = np.zeros(len(p), bool)
        for name, (here, u, v) in spots(p, n).items():
            far = np.min([near(u, v, path, scales[name]) for path in {"front": [*FRONT, head["collar"]], "back": BACK, "arm": ARM, "leg": LEG}[name]], 0)
            found |= here & (far < wide)
        side, forward, z = head["to_his"](p)
        # Head: a cap, a face plate that ends before the ears, a jaw that hinges, and the back in two halves.
        on = z > 1.575
        found |= on & (np.abs(z - 1.738) < wide) | (z > 1.738) & (side < wide)
        sideways = np.abs(n[:, 0]) > .5
        found |= on & sideways & (near(forward, z, ((.046, 1.738), (.050, 1.690), (.038, 1.650), (.046, 1.560)), (1, 1)) < wide)
        found |= on & sideways & (forward < .04) & (near(forward, z, ((.038, 1.650), (-.100, 1.625)), (1, 1)) < wide)
        found |= on & (n[:, 1] > .25) & (near(side, z, ((.034, 1.625), (.030, 1.600), (.034, 1.555)), (1, 1)) < wide)
        found |= on & (n[:, 1] > .25) & (near(side, z, ((.034, 1.625), (.060, 1.640), (.090, 1.650)), (1, 1)) < wide)
        found |= on & (n[:, 1] < -.4) & (side < wide)
        # Feet: across the toes, over the instep, and round the heel.
        foot = p[:, 2] < .10
        for far in (head["toes"], head["toes"] * .45):
            found |= foot & (np.abs(p[:, 1] - far) < wide)
        found |= foot & (np.abs(p[:, 2] - .030) < wide) & (p[:, 1] < head["toes"] * .45)
        return found

    def paint(p, n):
        color, cover = np.zeros((len(p), 3)), np.zeros(len(p))

        def put(where, code, share=1.0):
            color[where], cover[where] = rgb(code), share

        cell = np.floor(p * 128 * FINE + .5)
        noise = lambda *by: np.modf(np.abs(np.sin(sum(c * k for c, k in zip(by, (12.9898, 78.233, 37.719)))) * 43758.5453))[0]
        # Brushed steel: short streaks up and down, and now and then a scuff.
        streak = noise(np.abs(cell[:, 0]), cell[:, 1], np.floor(cell[:, 2] / 7))
        put(streak > .84, EDGE, .25)
        put(streak < .12, SEAM, .12)
        where = spots(p, n)
        joints = {"arm": ((.222, .292), (.470, .512)), "leg": ((.450, .470),)}
        for name, bands in joints.items():
            here, _, v = where[name]
            for low, high in bands:
                band = here & (v > low) & (v < high)
                put(band, JOINT)
                put(band & (np.mod(np.round(v * 256 * scales[name][1]), 4) < 1), RIB)
        for name in ("front", "back"):  # The neck.
            here, u, v = where[name]
            neck = here & (v > 1.488) & (u < .110) & (np.abs(n[:, 2]) < .60)
            put(neck, JOINT)
            put(neck & (np.mod(cell[:, 2] * 1.0, 5) < 1.5), RIB)
            for i, middle in enumerate((.030, .046)):  # Hers is behind the middle of the body.
                put(neck & (n[:, 1] > .1) & (np.abs(u - middle - .004 * np.sin(v * 70 + i * 2)) * widths[0] < .0036), WIRES[i])
        put(lines(p + [0, 0, WIDE * 1.7], n, WIDE), EDGE, .55)
        put(lines(p, n, WIDE), SEAM)
        for name, points in RIVETS.items():
            here, u, v = where[name]
            for spot in points:
                far = np.hypot((u - spot[0]) * scales[name][0], (v - spot[1]) * scales[name][1])
                put(here & (far < .0062), EDGE, .6)
                put(here & (far < .0038), SEAM, .85)
        for name, (left, low), (right, high), only in HOLES:
            here, u, v = where[name]
            here = here & (p[:, 0] * only >= 0)
            k, m = scales[name]
            inside = np.minimum(np.minimum(u - left, right - u) * k, np.minimum(v - low, high - v) * m)
            put(here & (inside > -.0040), EDGE, .7)
            put(here & (inside > 0), HOLE)
            for i, code in enumerate(WIRES):
                middle = left + (right - left) * (.24 + .26 * i) + .0045 * np.sin(v * 75 + i * 2.3)
                put(here & (inside > 0) & (np.abs(u - middle) * k < .0042), code)
        # The eyes and the mouth stay as they are.
        side, _, z = head["to_his"](p)
        put((n[:, 1] > .35) & (side < .072) & (z > 1.660) & (z < 1.712) | (n[:, 1] > .35) & (side < .030) & (z > 1.590) & (z < 1.622), SEAM, 0)
        return color, cover

    return paint


def his_head():
    return dict(to_his=lambda p: (np.abs(p[:, 0]), p[:, 1], p[:, 2]), top=1.575, toes=.125, collar=COLLAR)


def her_head(female):
    base, size = np.array(body.HEAD_BASE), female.HEAD
    off = np.array([0, female.FORWARD - female.HEAD_BACK, female.LONGER - female.DOWN])

    def to_his(p):
        q = (p - off - base) / size + base
        return np.abs(q[:, 0]), q[:, 1], q[:, 2]
    return dict(to_his=to_his, top=base[2] + off[2], toes=.080, collar=((0, 1.474), (.050, 1.462), (.110, 1.474), (.160, 1.490)))  # Above her bust.


def draw(sheet, uvs, points, polygons, unwrap, paint):
    """The body's texture in steel tones, finer, with the plates on it. Both come from unwrap()."""
    fine = sheet.repeat(FINE, 0).repeat(FINE, 1).astype(float)
    size = (fine.shape[1], fine.shape[0])
    pass_ = lambda get: unwrap(points, polygons, [False] * len(polygons), lambda p, n, *_: get(*paint(p, n)), atlas=(uvs, size))[0].astype(float)
    color, cover = pass_(lambda color, _: color), pass_(lambda _, cover: np.repeat(np.round(cover * 255)[:, None], 3, 1)) / 255
    return np.round(fine * (1 - cover) + color * cover).astype(np.uint8)
