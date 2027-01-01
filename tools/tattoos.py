"""The tattoos of the Tattooed Skin, drawn as ink on flat sheets in metres and then wrapped round the body.

Front and back of the trunk are seen straight on. Arms and legs are unrolled: across is how far round the limb a spot is,
0 on the outside and more towards the front. Everything is placed on his body; `Sheet.warp` moves it to where it goes on hers,
without thinning the lines.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FINE = 4  # The ink is this many times finer than the rest of the game's pixels, or the line work wouldn't read.
DOTS = 2048  # Per metre of a sheet, before it is brought down to the texture's pixels.
INK = np.array([30, 27, 34])
LINE, THIN = .0031, .0021
SOLID, FAINT = 255, 130


def curve(*points, closed=False, steps=12):
    """A smooth line through the points."""
    p = np.array(points, float)
    p = np.vstack([p[-1], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    parts = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3) for a, b, c, d in zip(p, p[1:], p[2:], p[3:])]
    return np.vstack(parts + ([] if closed else [p[-2:-1]]))


def spiral(x, y, size, start, turns):
    """From the outside in, starting at an angle in degrees. Negative turns go clockwise."""
    t = np.linspace(0, 1, 40)
    angle = np.radians(start) + t * turns * 2 * np.pi
    return np.stack([x + size * (1 - .85 * t) * np.cos(angle), y + size * (1 - .85 * t) * np.sin(angle)], 1)


class Sheet:
    def __init__(self, wide, low, high, warp=lambda p: p):
        self.scale = warp(np.array([[1.0, 1.0]]))[0, 0]  # How wide things come out: small ones get fewer lines.
        self.wide, self.low, self.high, self.warp = wide, low, high, warp
        self.image = Image.new("L", (int(2 * wide * DOTS), int((high - low) * DOTS)))
        self.pen = ImageDraw.Draw(self.image)

    def dots(self, points):
        return (self.warp(np.array(points, float)) - [-self.wide, self.low]) * DOTS

    def fill(self, points, tone=0):
        self.pen.polygon([tuple(p) for p in self.dots(points)], fill=tone)

    def line(self, points, thick=LINE, tone=SOLID, start=1.0, end=1.0, swell=0.0):
        """A stroke whose ends can be thinner, by share of its thickness."""
        p = self.dots(points)
        for i in range(len(p) - 1):
            t = (i + .5) / (len(p) - 1)
            share = np.interp(t, (0, .45, 1), (start, 1, end)) + swell * np.sin(np.pi * t)
            r = max(thick * DOTS * share / 2, .5)
            way = (p[i + 1] - p[i]) / max(np.linalg.norm(p[i + 1] - p[i]), 1e-6) * r
            off = np.array([-way[1], way[0]])
            self.pen.polygon([tuple(q) for q in (p[i] + off, p[i + 1] + off, p[i + 1] - off, p[i] - off)], fill=tone)
            self.pen.ellipse((*(p[i] - r), *(p[i] + r)), fill=tone)

    def dot(self, x, y, size, tone=SOLID):
        (a, b), = self.dots([(x, y)])
        self.pen.ellipse((a - size * DOTS, b - size * DOTS, a + size * DOTS, b + size * DOTS), fill=tone)

    def tendril(self, *points, thick=.010):
        """A black lash that swells in the middle and ends in a point."""
        self.line(curve(*points), thick * .62, start=.2, end=.2)

    def leaf(self, x, y, angle, length, width, bend=0.0, tone=0, veins=1):
        """A petal or leaf from its root: outlined, with shading lines that start at the root."""
        way = np.radians(angle)
        along, across = np.array([np.cos(way), np.sin(way)]), np.array([-np.sin(way), np.cos(way)])
        put = lambda l, w: np.array([x, y]) + along * l * length + across * (w * width / 2 + bend * length * l * l)
        edge = curve(put(0, 0), put(.3, .75), put(.7, 1), put(.97, .35), put(1, -.1), put(.75, -1), put(.3, -.7), closed=True)
        self.fill(edge, tone)
        self.line(curve(put(.04, 0), put(.5, 0), put(.88, .05)), THIN, 190, end=.5)
        for w in np.linspace(-.66, .66, min(veins * 2, int(width * self.scale / .0065))):  # Shading from the root, and a few short lines from the tip.
            self.line(curve(put(.08, w * .3), put(.3, w * .8), put(.52, w)), THIN * .8, FAINT, end=.4)
        self.line(np.vstack([edge, edge[:1]]), LINE * .85)

    def petal(self, x, y, angle, length, width, tone=0, veins=5):
        """A broad petal with a ruffled rim, shaded with fine lines from its root and its rim."""
        way = np.radians(angle)
        along, across = np.array([np.cos(way), np.sin(way)]), np.array([-np.sin(way), np.cos(way)])
        put = lambda l, w: np.array([x, y]) + along * l * length + across * w * width / 2
        veins = min(veins, int(width * self.scale / .0065))
        edge = curve(put(0, -.1), put(.35, -.78), put(.72, -1), put(.93, -.62), put(.90, -.28), put(1.02, .06), put(.94, .42), put(.97, .70), put(.70, 1), put(.35, .76), put(0, .1), closed=True)
        self.fill(edge, tone)
        for i, w in enumerate(np.linspace(-.7, .7, veins)):
            self.line(curve(put(.10, w * .25), put(.36, w * .75), put(.60 if i % 2 else .74, w)), THIN * .8, 150, end=.4)
            self.line([put(.86, w * .95), put(.72, w * .97)], THIN * .7, FAINT, end=.4)
        self.line(np.vstack([edge, edge[:1]]), LINE * .9)

    def flower(self, x, y, size, turn=0.0):
        """A peony in four rings of ruffled petals, round a heart of stamens."""
        for count, length, width, offset, veins, tone in ((7, 1.0, .92, 0, 6, 0), (6, .74, .74, 26, 5, 0), (5, .50, .58, 8, 4, 30), (4, .30, .42, 40, 2, 60)):
            if size * length * self.scale < .0135:
                continue
            for i in range(count):
                self.petal(x, y, turn + offset + i * 360 / count, size * length * (1 - .10 * (i % 2)), size * width, tone, veins)
        self.dot(x, y, size * .09)
        for i in range(9):
            a = np.radians(turn + i * 40)
            self.line([(x, y), (x + size * .20 * np.cos(a), y + size * .20 * np.sin(a))], THIN)
            self.dot(x + size * .21 * np.cos(a), y + size * .21 * np.sin(a), .0016)

    def blossom(self, x, y, size, turn=0.0):
        """A small open flower with five petals."""
        for i in range(5):
            self.petal(x, y, turn + i * 72, size, size * .86, 0, 3)
        self.dot(x, y, size * .13)
        for i in range(5):
            a = np.radians(turn + 36 + i * 72)
            self.line([(x, y), (x + size * .38 * np.cos(a), y + size * .38 * np.sin(a))], THIN)
            self.dot(x + size * .40 * np.cos(a), y + size * .40 * np.sin(a), .0016)

    def sprig(self, *points, size=.022, leaves=6):
        """A thin stem with small leaves on both sides, ending in a bud."""
        stem = curve(*points)
        self.line(stem, LINE * .9, end=.6)
        for i in range(leaves):
            at = int((i + .6) / (leaves + .6) * (len(stem) - 2))
            way = np.degrees(np.arctan2(*(stem[at + 1] - stem[at])[::-1]))
            self.leaf(*stem[at], way + (48 if i % 2 else -48), size * (1 - .35 * i / leaves), size * .42, .1, 0, 1)
        way = np.degrees(np.arctan2(*(stem[-1] - stem[-3])[::-1]))
        for turn in (-24, 24, 0):
            self.petal(*stem[-1], way + turn, size * .85, size * .5, 0, 2)

    def acanthus(self, *points, size=.05, lobes=6, curl=1, both=True):
        """A scrolling leaf: lobes along a curve, from the root to a curled end."""
        spine = curve(*points)
        for i in range(lobes):
            t = i / lobes
            at = int(t * (len(spine) - 2))
            way = np.degrees(np.arctan2(*(spine[at + 1] - spine[at])[::-1]))
            long = size * (1 - .45 * t)
            for side in (1, -1) if both else (curl,):
                self.leaf(*spine[at], way + side * 46, long, long * .44, -side * .32, 0, 1)
        self.line(spine, LINE * 1.1, end=.6)
        x, y = spine[-1]
        way = np.degrees(np.arctan2(*(spine[-1] - spine[-3])[::-1]))
        r, a = size * .30, np.radians(way + 90 * curl)
        self.line(spiral(x + r * np.cos(a), y + r * np.sin(a), r, way - 90 * curl, 1.2 * curl), LINE * 1.2, end=.9)

    def cross(self, x, y, tall):
        """An ornament like a compass needle: long points up and down, short ones beside, and curls between."""
        for dx, dy in ((0, 1), (0, -1), (.56, 0), (-.56, 0)):
            tip = np.array([dx, dy]) * tall / 2
            self.line([(x, y), (x + tip[0], y + tip[1])], LINE * 1.2, end=.4)
        for end in (1, -1):
            for side in (1, -1):
                self.line(curve((x, y + end * tall * .30), (x + side * tall * .12, y + end * tall * .22), (x + side * tall * .13, y + end * tall * .10)), LINE * .9, end=.6)
        self.fill([(x, y + tall * .10), (x + tall * .08, y), (x, y - tall * .10), (x - tall * .08, y)], SOLID)

    def mirror(self):
        """Makes the left half match the right."""
        half = self.image.width // 2
        right = self.image.crop((half, 0, self.image.width, self.image.height))
        self.image.paste(right.transpose(Image.FLIP_LEFT_RIGHT), (self.image.width - half - right.width, 0))
        return self

    def at(self, u, v):
        """How much ink is at each spot, in a few flat steps, like the rest of the paint."""
        size = DOTS / 128 / FINE
        ink = np.asarray(self.image.filter(ImageFilter.BoxBlur((size - 1) / 2)), float) / 255
        x, y = ((u + self.wide) * DOTS).astype(int), ((v - self.low) * DOTS).astype(int)
        inside = (x >= 0) & (y >= 0) & (x < self.image.width) & (y < self.image.height)
        return np.where(inside, ink[np.clip(y, 0, self.image.height - 1), np.clip(x, 0, self.image.width - 1)], 0)


def front(warp):
    """A needle cross on the breastbone, an ornament with flowers under the chest, and another cross below the navel."""
    s = Sheet(.26, .75, 1.55, warp)
    # Flowers out to the ribs, with lashes that hang from them.
    s.tendril((.085, 1.245), (.100, 1.190), (.088, 1.135), (.062, 1.112))
    s.tendril((.105, 1.245), (.126, 1.195), (.120, 1.150), thick=.008)
    for angle, long in ((-100, .075), (-72, .085), (-46, .080)):
        s.leaf(.070, 1.268, angle, long, .030, .14, 0, 1)
    s.sprig((.090, 1.215), (.118, 1.165), (.108, 1.105), (.128, 1.060))
    s.sprig((.050, .965), (.085, .990), (.100, 1.040), size=.020, leaves=5)
    s.flower(.122, 1.258, .056, 15)
    s.blossom(.072, 1.238, .024, 40)
    s.blossom(.086, 1.150, .019, 10)
    s.tendril((.040, 1.290), (.095, 1.318), (.150, 1.312), (.188, 1.335), thick=.007)
    # The ornament between them.
    s.fill(curve((0, 1.325), (.030, 1.275), (.040, 1.235), (.022, 1.195), (0, 1.155)), 60)
    s.line(curve((.010, 1.375), (.020, 1.335), (.046, 1.292), (.080, 1.285)), LINE * 1.5, start=.5, end=.5)
    s.line(curve((0, 1.325), (.030, 1.275), (.040, 1.235), (.022, 1.195), (0, 1.150)), LINE * 1.3)
    s.line(spiral(.050, 1.222, .015, 150, -1.1), LINE * 1.2)
    s.line(spiral(.034, 1.180, .012, 150, -1.1), LINE * 1.1)
    s.fill([(0, 1.285), (.014, 1.255), (0, 1.222), (-.014, 1.255)], SOLID)
    s.fill([(0, 1.268), (.005, 1.255), (0, 1.240), (-.005, 1.255)])
    s.line([(0, 1.160), (0, 1.100)], LINE * 1.2, end=.5)
    s.dot(0, 1.136, .0060)
    # Collarbones.
    s.tendril((.030, 1.440), (.085, 1.466), (.165, 1.456), thick=.008)
    s.acanthus((.172, 1.385), (.140, 1.425), (.075, 1.428), size=.044, lobes=3, curl=1)
    s.blossom(.150, 1.418, .030, 20)
    s.blossom(.108, 1.440, .020, 50)
    s.cross(0, 1.415, .125)
    s.cross(0, .998, .120)
    return s.mirror()


def his_front(warp):
    """Ink along the edges of his muscles, which stay bare: under the chest, down both sides of the abs, and along the hip lines."""
    s = Sheet(.26, .75, 1.55, warp)
    # The abs: stems that follow the arch of the ribs down, and scrolls along the hip lines.
    s.sprig((.030, 1.282), (.070, 1.254), (.092, 1.205), (.094, 1.140), (.084, 1.085), size=.026, leaves=10)
    s.tendril((.108, 1.225), (.114, 1.165), (.102, 1.105), (.086, 1.060), thick=.008)
    s.acanthus((.158, 1.075), (.128, 1.022), (.088, .982), (.046, .962), size=.040, lobes=6, curl=-1)
    s.tendril((.140, 1.090), (.108, 1.035), (.066, 1.000), thick=.008)
    s.flower(.158, 1.072, .036, 20)
    s.blossom(.122, 1.108, .020, 40)
    # Under the chest: leaves that fan out along its lower edge, from the breastbone to the flower below the armpit.
    for x, z, angle, long in ((.046, 1.298, -28, .052), (.078, 1.296, -42, .054), (.108, 1.292, -62, .056), (.128, 1.262, -98, .070), (.160, 1.250, -84, .074)):
        s.leaf(x, z, angle, long, .024, .14, 0, 1)
    s.flower(.158, 1.278, .046, 15)
    s.blossom(.106, 1.288, .022, 40)
    for low, thick in ((0, .011), (-.010, .006)):
        s.tendril((.010, 1.385 + low), (.020, 1.345 + low), (.052, 1.322 + low), (.110, 1.316 + low), (.154, 1.320 + low), (.174, 1.346 + low), (.170, 1.388 + low), thick=thick)
    # Above it: along the collarbone, and down the groove beside the shoulder.
    s.tendril((.022, 1.438), (.070, 1.452), (.125, 1.465), (.164, 1.458), thick=.009)
    s.sprig((.060, 1.440), (.090, 1.446), (.122, 1.444), size=.018, leaves=5)
    s.acanthus((.162, 1.372), (.158, 1.405), (.140, 1.434), size=.030, lobes=3, curl=1)
    s.blossom(.146, 1.440, .022, 20)
    # Between the ribs: a narrow ornament, hung from the cross.
    gem = curve((0, 1.330), (.016, 1.292), (.020, 1.268), (.010, 1.238), (0, 1.212))
    s.fill(np.vstack([gem, gem[::-1] * [-1, 1]]), 60)
    s.line(gem, LINE * 1.3)
    s.fill([(0, 1.300), (.009, 1.272), (0, 1.244), (-.009, 1.272)], SOLID)
    s.fill([(0, 1.284), (.0035, 1.272), (0, 1.260), (-.0035, 1.272)])
    s.line(spiral(.030, 1.250, .009, 150, -1.1), LINE)
    s.line([(0, 1.214), (0, 1.160)], LINE * 1.2, end=.5)
    s.dot(0, 1.192, .0045)
    s.cross(0, 1.415, .125)
    s.cross(0, .998, .110)
    return s.mirror()


def back(warp):
    """A sword down the spine with bat wings, in scrolls of acanthus."""
    s = Sheet(.26, .75, 1.55, warp)
    s.tendril((.040, 1.080), (.085, 1.120), (.098, 1.170), (.070, 1.215), thick=.014)
    s.tendril((.120, 1.010), (.152, 1.060), (.140, 1.120), thick=.010)
    s.acanthus((.020, 1.180), (.050, 1.235), (.110, 1.262), size=.046, lobes=4, curl=1)
    s.acanthus((.175, .900), (.120, .985), (.060, 1.045), (.042, 1.110), (.075, 1.160), size=.062, lobes=7, curl=-1)
    s.sprig((.060, 1.215), (.105, 1.225), (.150, 1.200), (.172, 1.160), leaves=7)
    s.sprig((.030, 1.000), (.050, .965), (.095, .950), leaves=5)
    s.flower(.112, 1.010, .050, 30)
    s.flower(.062, 1.205, .036, 0)
    s.blossom(.152, 1.085, .026, 15)
    s.blossom(.046, 1.120, .020, 60)
    # The wing: fingers from the wrist, and the skin between them darker towards the sword.
    wrist, tips = (.105, 1.452), ((.196, 1.300), (.150, 1.262), (.092, 1.252), (.026, 1.290))
    edge = [(.020, 1.400), (.060, 1.418), wrist, (.160, 1.425), (.188, 1.370), tips[0]]
    for a, b in zip(tips, tips[1:]):
        edge += [((a[0] + b[0]) / 2 + (wrist[0] - (a[0] + b[0]) / 2) * .30, (a[1] + b[1]) / 2 + (wrist[1] - (a[1] + b[1]) / 2) * .30), b]
    s.fill(edge, 95)
    for share in np.linspace(.22, .92, 12):
        s.line(curve(*[(wrist[0] + (x - wrist[0]) * share, wrist[1] + (y - wrist[1]) * share) for x, y in tips]), THIN, 200)
    s.line(edge + edge[:1], LINE)
    for (x, y), bow in zip(tips, (.040, .022, .004, -.012)):
        bone = curve(wrist, ((wrist[0] + x) / 2 + bow, (wrist[1] + y) / 2 + .012), (x, y))
        s.line(bone, .0115, end=.5)
        s.line(bone, .0064, 0, end=.25)
    arm = curve((.020, 1.395), (.060, 1.408), wrist)
    s.line(arm, .0130)
    s.line(arm, .0078, 0)
    s.line(curve(wrist, (.112, 1.478), (.102, 1.492)), .007, end=.3)
    # The sword: a bare blade, and a black cross in a carved frame.
    s.fill([(-.019, 1.240), (.019, 1.240), (.019, 1.035), (0, .975), (-.019, 1.035)])
    s.line([(.019, 1.240), (.019, 1.035), (0, .975)], LINE * 1.2)
    s.line([(0, 1.230), (0, 1.010)], THIN, FAINT)
    frame = curve((0, 1.505), (.016, 1.478), (.022, 1.430), (.034, 1.402), (.085, 1.404), (.112, 1.386), (.085, 1.366), (.040, 1.366), (.026, 1.330), (.026, 1.262), (.030, 1.236), (0, 1.205))
    s.fill(np.vstack([frame, frame[::-1] * [-1, 1]]))
    s.line(frame, LINE * 1.3)
    for x, z, turn in ((.100, 1.386, 1), (.030, 1.415, -1), (.020, 1.225, 1)):  # Carving in the frame.
        s.line(spiral(x, z, .008, 90, turn), THIN)
    s.fill([(-.011, 1.475), (.011, 1.475), (.011, 1.394), (.078, 1.394), (.078, 1.376), (.011, 1.376), (.011, 1.245), (-.011, 1.245)], SOLID)
    return s.mirror()


def leg(warp):
    """Peonies over the hip and down the thigh with black lashes, then scrolls round the shin."""
    s = Sheet(.34, .05, 1.10, warp)
    for path in (((.010, .960), (.040, 1.010), (.080, 1.035)), ((-.010, .960), (-.030, 1.020), (-.075, 1.040)), ((.040, .760), (.075, .700), (.060, .630), (.030, .600)), ((.010, .745), (.030, .680), (.008, .610)), ((-.060, .760), (-.095, .700), (-.080, .640))):
        s.tendril(*path, thick=.012)
    for x, y, angle, long in ((.060, .935, 40, .085), (.070, .905, 12, .080), (-.060, .935, 140, .085), (-.070, .890, 175, .085), (.060, .770, -30, .085), (-.050, .745, -130, .085), (-.010, .740, -92, .090)):
        s.leaf(x, y, angle, long, .038, .16, 60, 2)
    s.flower(-.055, .800, .070, 40)
    s.flower(.020, .880, .088, 10)
    s.flower(.055, .775, .052, 70)
    s.acanthus((-.120, .560), (-.100, .640), (-.135, .720), size=.045, lobes=4, curl=1)
    s.flower(-.130, .690, .042, 20)
    s.flower(.155, .715, .042, 50)
    s.blossom(-.118, .600, .026, 0)
    s.blossom(.150, .610, .026, 30)
    s.blossom(.118, .840, .028, 10)
    s.blossom(-.130, .840, .030, 40)
    s.sprig((.030, .700), (.045, .640), (.030, .570), (.045, .510), leaves=8)
    s.sprig((-.050, .690), (-.045, .620), (-.060, .550), leaves=6)
    # Below the knee.
    s.acanthus((.085, .130), (.070, .230), (.095, .330), (.075, .430), size=.050, lobes=6, curl=-1)
    s.acanthus((-.040, .150), (-.075, .250), (-.040, .340), (-.085, .420), size=.052, lobes=6, curl=1)
    s.tendril((.020, .170), (.008, .260), (.014, .350), (-.006, .440), thick=.011)
    s.acanthus((.150, .590), (.172, .670), (.135, .745), (.165, .810), size=.046, lobes=5, curl=-1)
    s.cross(.105, .525, .105)
    s.flower(-.058, .345, .046, 15)
    s.flower(.080, .300, .036, 40)
    s.blossom(-.060, .215, .026, 10)
    s.blossom(.030, .410, .024, 30)
    s.blossom(.082, .165, .022, 0)
    return s


def arm(warp, flowers):
    """One sleeve. Down is how far below the shoulder a spot is, and below 0 from there to the hand."""
    s = Sheet(.20, -.72, .12, warp)
    if flowers:
        s.tendril((.020, -.110), (.050, -.170), (.030, -.225), thick=.010)
        s.tendril((-.020, -.110), (-.045, -.160), (-.030, -.215), thick=.009)
        for x, y, angle in ((.030, -.010, 50), (-.030, -.010, 130), (.030, -.085, -35), (-.030, -.085, -145), (0, -.100, -92)):
            s.leaf(x, y, angle, .062, .030, .14, 60, 1)
        s.flower(0, -.045, .064, 20)
        s.flower(.010, -.330, .046, 0)
        s.acanthus((-.010, -.375), (.020, -.430), (-.010, -.490), size=.036, lobes=5, curl=1)
        s.tendril((-.040, -.300), (-.055, -.360), (-.035, -.430), thick=.009)
    else:
        s.sprig((-.030, -.060), (-.050, -.120), (-.035, -.190))
        s.acanthus((.000, -.215), (.030, -.130), (-.015, -.050), (.020, .025), size=.052, lobes=7, curl=-1)
        s.tendril((-.045, -.200), (-.062, -.120), (-.045, -.040), thick=.011)
        s.tendril((.055, -.190), (.072, -.120), (.055, -.060), thick=.009)
        s.acanthus((.000, -.495), (-.025, -.420), (.015, -.350), (-.010, -.290), size=.042, lobes=6, curl=1)
        s.tendril((.045, -.460), (.056, -.390), (.040, -.320), thick=.009)
        s.flower(.005, -.020, .050, 10)
        s.flower(-.005, -.150, .036, 30)
        s.flower(0, -.350, .038, 0)
        s.blossom(-.010, -.450, .024, 20)
    s.tendril((.085, -.215), (.105, -.140), (.085, -.060), thick=.010)
    s.tendril((-.085, -.215), (-.105, -.140), (-.085, -.060), thick=.010)
    s.tendril((.075, -.470), (.092, -.390), (.070, -.300), thick=.009)
    for y, turn in ((-.095, 0), (-.400, 30)):
        s.blossom(.088, y, .024, turn)
        s.blossom(-.088, y, .024, turn + 20)
    s.sprig((.045, -.270), (.060, -.330), (.045, -.400), leaves=6)
    s.cross(0, -.255, .095)
    for y in (-.508, -.520):  # A band at the wrist.
        s.line([(-.2, y), (.2, y)], LINE)
    s.cross(0, -.580, .090)
    return s


def tattooed(joints, widths, heights, on_arm, front=front):
    """What gives the ink at spots on a body. joints are its arm and leg, from the top down; widths are how wide its trunk, legs and
    arms are next to his, and heights where on it his heights are."""
    trunk = lambda p: np.stack([p[:, 0] * widths[0], np.interp(p[:, 1], *heights)], 1)
    thin = lambda wide: lambda p: p * [wide, 1]
    shoulder, elbow, wrist = np.array(joints["arm"][:3])
    reach = (np.linalg.norm(elbow - shoulder) + np.linalg.norm(wrist - elbow)) / .524  # From the shoulder to the wrist, next to his.
    sleeve_warp = lambda p: p * [widths[2], reach]
    sheets = front(trunk), back(trunk), leg(thin(widths[1])), arm(sleeve_warp, True), arm(sleeve_warp, False)
    arms, legs = (np.array(joints[name], float) for name in ("arm", "leg"))
    ahead, behind, legs_sheet, flowers, scrolls = sheets

    def ink(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        at = np.stack([side, forward, z], 1)
        arm_here = on_arm(p)
        # Arms: from the nearest bone.
        best, round_, down = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros(len(p))
        start = 0.0
        for i, (a, b) in enumerate(zip(arms, arms[1:])):
            long = np.linalg.norm(b - a)
            t = (at - a) @ (b - a) / long
            held = np.clip(t, -1 if i == 0 else 0, long if i < len(arms) - 2 else 9)
            out = at - a - held[:, None] * (b - a) / long
            far = np.linalg.norm(at - a - np.clip(t, 0, long)[:, None] * (b - a) / long, axis=1)
            closer = far < best
            best[closer], down[closer] = far[closer], -(start + held)[closer]
            round_[closer] = (np.arctan2(out[:, 1], out[:, 0]) * .055 * widths[2])[closer]
            start += long
        sleeve = np.where(p[:, 0] > 0, flowers.at(round_, down), scrolls.at(round_, down))
        middle = [np.interp(z, legs[::-1, 2], legs[::-1, k]) for k in (0, 1)]
        around = np.arctan2(forward - middle[1], side - middle[0])
        wide = np.interp(z, (.15, .45, .60, .80), (.055, .065, .080, .100)) * widths[1]
        hips = legs_sheet.at(around * wide, z) * (z < 1.06)
        # The flanks carry on from the front and the back, or the ink would smear along them.
        flank = (np.abs(n[:, 0]) > np.abs(n[:, 1])) * np.maximum(.065 * widths[0] - np.abs(forward), 0)
        across = (side + flank) * np.sign(p[:, 0])
        trunk_ink = np.where(forward > 0, ahead.at(across, z), behind.at(across, z))
        found = np.where(arm_here, sleeve, np.maximum(hips, trunk_ink))
        found = np.where((z > heights[1][-1]) | (z < .05), 0, found)
        return np.round(np.clip((found - .12) * 1.45, 0, 1) * 4) / 4 * .94
    return ink


def his_arm(p):
    side, z = np.abs(p[:, 0]), p[:, 2]
    return (z > .68) & (z < 1.48) & (side > np.interp(z, (.70, 1.00, 1.20, 1.300, 1.335, 1.390, 1.480), (.33, .27, .235, .206, .190, .174, .164)))


HIS = dict(joints={"arm": [(.236, -.022, 1.408), (.316, -.030, 1.166), (.425, .049, .933), (.471, .083, .826)], "leg": [(.110, .004, .860), (.141, .004, .505), (.155, -.045, .370), (.172, -.050, .110)]},
    widths=(1, 1, 1), heights=((.75, 1.52), (.75, 1.52)), on_arm=his_arm, front=his_front)
HERS = dict(joints={"arm": [(.133, -.040, 1.332), (.154, -.046, 1.090), (.204, -.012, .881), (.237, .012, .804)], "leg": [(.085, .004, .860), (.044, -.014, .505), (.044, -.036, .370), (.044, -.030, .110)]},
    widths=(.74, .84, .72), heights=((.75, .95, 1.066, 1.310, 1.400, 1.520), (.75, .95, 1.022, 1.190, 1.270, 1.385)))


def draw(sheet, uvs, points, polygons, unwrap, ink):
    """The body's texture, finer, with the ink on it. Both come from unwrap()."""
    fine = sheet.repeat(FINE, 0).repeat(FINE, 1).astype(float)
    size = (fine.shape[1], fine.shape[0])
    cover = unwrap(points, polygons, [False] * len(polygons), lambda *spots: ink(*spots)[:, None] * [255, 255, 255], atlas=(uvs, size))[0][..., :1] / 255
    return np.round(fine * (1 - cover) + INK * cover).astype(np.uint8)
