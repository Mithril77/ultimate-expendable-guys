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

    def shaded(self, outline, x, y, angle, length, width, bend, tones, rib):
        """A leaf or petal from its root: darkest there, with a crisp edge and a bare rib. outline is half of it, from root to tip."""
        way = np.radians(angle)
        along, across = np.array([np.cos(way), np.sin(way)]), np.array([-np.sin(way), np.cos(way)])
        half = np.array(outline, float)
        put = lambda q: np.array([x, y]) + along * q[:, :1] * length + across * (q[:, 1:] * width / 2 + bend * length * q[:, :1] ** 2)
        full = np.vstack([half, half[-2::-1] * [1, -1]])
        small = length * self.scale < .020
        for share, tone in zip((1, .74, .48), tones):
            self.fill(put(full * [share, share]), max(tone, 200) if small else tone)
        edge = put(full)
        self.line(np.vstack([edge, edge[:1]]), LINE * .75)
        if rib and not small:
            self.line(put(np.stack([np.linspace(.12, .86, 12), np.zeros(12)], 1)), THIN, 0, end=.4)

    def frond(self, x, y, angle, length, bend=0.0, width=.50):
        """An acanthus leaf with a toothed edge."""
        teeth = (0, .08), (.14, .42), (.37, 1), (.35, .52), (.61, .80), (.58, .38), (.83, .46), (.80, .18), (1, 0)
        self.shaded(teeth, x, y, angle, length, length * width, bend, (60, 130, 230), True)

    def petal(self, x, y, angle, length, width, tones=(40, 120, 225), rib=False):
        self.shaded(((0, .16), (.18, .60), (.40, .95), (.60, 1), (.80, .66), (.93, .24), (1, 0)), x, y, angle, length, width, 0, tones, rib)

    def rosette(self, x, y, size, turn=90.0):
        """A dark flower with eight pointed petals."""
        for offset, share in ((22.5, .94), (0, 1)) if size * self.scale > .016 else ((0, 1),):
            for i in range(4 if share < 1 or size * self.scale > .016 else 6):
                self.petal(x, y, turn + offset * 2 + i * (90 if size * self.scale > .016 else 60), size * share, size * .46, (90, 165, 250), True)
        self.dot(x, y, size * .20)
        self.dot(x, y, size * .11, 0)

    def rose(self, x, y, size, angle=90.0):
        """A rosebud seen from the side, opening towards an angle. x and y are its root."""
        for turn, long in ((100, .55), (-100, .55), (150, .42), (-150, .42)):
            self.frond(x, y, angle + turn, size * long, .15 if turn > 0 else -.15)
        for turn, long, wide in ((58, .78, .46), (-58, .78, .46), (0, 1.0, .60), (34, .96, .50), (-34, .96, .50), (15, .74, .46), (-15, .74, .46), (0, .56, .42)):
            self.petal(x, y, angle + turn, size * long, size * wide)
        way = np.radians(angle)
        self.line(spiral(x + np.cos(way) * size * .74, y + np.sin(way) * size * .74, size * .10, angle, 1.3), THIN)

    def vine(self, *points, thick=.0052, curl=0, size=.014, leaves=0, long=.034, sides=(1, -1)):
        """A stem that thins out. It can end in a curl, and bear leaves that take turns along its sides."""
        stem = curve(*points)
        way = lambda i: np.degrees(np.arctan2(*(stem[min(i + 1, len(stem) - 1)] - stem[i])[::-1]))
        for i in range(leaves):
            t = (i + .7) / (leaves + .4)
            at, side = int(t * (len(stem) - 2)), sides[i % len(sides)]
            self.frond(*stem[at], way(at) + side * 48, long * (1.1 - .35 * t), -side * .22)
        self.line(stem, thick, start=1.1, end=.55)
        if curl:
            x, y = stem[-1]
            a = np.radians(way(len(stem) - 2) + 90 * curl)
            line = spiral(x + size * np.cos(a), y + size * np.sin(a), size, np.degrees(a) - 180, 1.05 * curl)
            self.line(line, thick * .6, end=.7)
            self.dot(*line[-1], thick * .55)

    def palmette(self, x, y, size, angle=90.0):
        """A fan of five leaves over two curls."""
        for turn, long in ((84, .60), (-84, .60), (44, .76), (-44, .76), (0, 1)):
            self.frond(x, y, angle + turn, size * long, -.18 * np.sign(turn), .40)
        for side in (1, -1):
            a = np.radians(angle + side * 118)
            self.line(spiral(x + np.cos(a) * size * .24, y + np.sin(a) * size * .24, size * .17, angle - side * 60, side * 1.1), LINE)

    def star(self, x, y, tall, wide):
        """Four long points with hollow sides, and a bare heart if there is room."""
        for share, tone in ((1, SOLID), (.30, 0))[:2 if tall > .05 else 1]:
            a, b, c = tall / 2 * share, wide / 2 * share, min(tall, wide) * .15 * share
            self.fill([(x, y + a), (x + c, y + c), (x + b, y), (x + c, y - c), (x, y - a), (x - c, y - c), (x - b, y), (x - c, y + c)], tone)

    def beads(self, *points):
        """A fine chain of beads."""
        line = curve(*points)
        far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
        for i, at in enumerate(np.arange(0, far[-1], .0074)):
            self.dot(np.interp(at, far, line[:, 0]), np.interp(at, far, line[:, 1]), .0029 if i % 4 == 2 else .0019)

    def girdle(self):
        """Across the lower belly: thorned vines that sweep up from a star to the hips, hung with beads and little stars."""
        self.beads((.024, 1.008), (.036, .984), (.064, .976), (.088, .992), (.097, 1.026))
        self.beads((.104, 1.030), (.120, 1.006), (.142, 1.016), (.152, 1.060))
        self.beads((.014, 1.010), (.013, .985), (0, .970))
        self.star(.064, .966, .036, .020)
        self.star(.128, .990, .038, .021)
        for path in (((.034, 1.016), (.056, 1.028), (.060, 1.050)), ((.050, 1.020), (.074, 1.034), (.086, 1.056)), ((.092, 1.032), (.110, 1.048), (.112, 1.072)),
                ((.040, 1.014), (.062, 1.010), (.076, .994)), ((.096, 1.030), (.124, 1.030), (.146, 1.006)), ((.126, 1.056), (.150, 1.052), (.170, 1.030))):
            self.tendril(*path, thick=.0075)
        self.tendril((.004, 1.018), (.045, 1.014), (.088, 1.026), (.126, 1.054), (.148, 1.090), (.152, 1.130), thick=.012)
        for x, y, angle in ((.070, 1.022, 62), (.112, 1.044, -38), (.136, 1.072, 110)):
            self.frond(x, y, angle, .026, .15)
        self.star(.032, 1.046, .026, .017)
        self.star(.126, 1.090, .028, .018)
        self.line([(0, 1.060), (0, .925)], THIN)
        self.star(0, 1.018, .090, .060)
        self.star(0, .962, .034, .022)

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
    """Scrolls that cradle her breasts, over a pendant with a rosebud on each side."""
    s = Sheet(.26, .75, 1.55, warp)
    s.girdle()
    # Down the ribs to the waist.
    s.vine((.030, 1.262), (.074, 1.205), (.112, 1.160), (.104, 1.112), curl=-1, leaves=5)
    s.vine((.150, 1.262), (.168, 1.215), (.150, 1.165), curl=-1, leaves=3, long=.030)
    s.rose(.086, 1.236, .050, -28)
    # Under the breasts and up beside them.
    for x, y, angle, long in ((.046, 1.292, -62, .034), (.140, 1.292, -66, .040), (.168, 1.312, -40, .036)):
        s.frond(x, y, angle, long, .12)
    s.vine((.004, 1.345), (.022, 1.308), (.066, 1.290), (.122, 1.290), (.168, 1.316), (.186, 1.362), thick=.0064)
    s.vine((.010, 1.322), (.036, 1.282), (.064, 1.268), curl=-1, size=.010, thick=.0042)
    # The pendant.
    s.vine((0, 1.322), (.026, 1.278), (.024, 1.236), (0, 1.196), thick=.0046)
    s.rosette(0, 1.262, .024)
    s.palmette(0, 1.190, .052, -90)
    s.line([(0, 1.145), (0, 1.108)], LINE, end=.5)
    s.dot(0, 1.124, .0042)
    collar(s)
    s.rosette(.136, 1.424, .024)
    return s.mirror()


def collar(s, wide=1.0):
    """Along the collarbones, from a tall ornament on the breastbone."""
    s.vine((.012, 1.428), (.060 * wide, 1.440), (.105 * wide, 1.462), (.150 * wide, 1.456), leaves=5, long=.030)
    s.vine((.010, 1.415), (.045, 1.418), (.078, 1.428), curl=-1, size=.010, thick=.0042)
    s.palmette(0, 1.424, .050)
    s.palmette(0, 1.408, .042, -90)
    s.rosette(0, 1.416, .016)


def his_front(warp):
    """Ink along the edges of his muscles, which stay bare: round the chest, down both sides of the abs, and along the hip lines,
    which the girdle follows."""
    s = Sheet(.26, .75, 1.55, warp)
    s.girdle()
    s.rosette(.158, 1.108, .030)
    # Down the sides of the abs, along the arch of the ribs.
    s.vine((.016, 1.292), (.066, 1.256), (.092, 1.205), (.095, 1.140), (.084, 1.092), curl=1, size=.010, leaves=9, long=.032)
    s.vine((.140, 1.235), (.132, 1.185), (.140, 1.140), curl=1, size=.010, leaves=3, long=.030)
    # Under the chest, and up its outer edge.
    for x, y, angle, long in ((.050, 1.312, -50, .036), (.082, 1.308, -58, .042), (.116, 1.304, -66, .042)):
        s.frond(x, y, angle, long, .12)
    s.rose(.154, 1.296, .056, -66)
    s.vine((.006, 1.392), (.018, 1.345), (.056, 1.318), (.120, 1.310), (.172, 1.317), (.196, 1.346), (.192, 1.396), thick=.0066)
    s.vine((.012, 1.335), (.034, 1.302), (.058, 1.290), curl=-1, size=.009, thick=.0042)
    s.vine((.194, 1.376), (.190, 1.412), (.176, 1.440), leaves=3, long=.030)
    collar(s, 1.2)
    s.rosette(.172, 1.442, .024)
    # Between the ribs.
    s.rosette(0, 1.312, .018)
    s.palmette(0, 1.290, .046, -90)
    s.line([(0, 1.250), (0, 1.200)], LINE, end=.5)
    s.dot(0, 1.222, .0042)
    return s.mirror()


def back(warp):
    """One tall ornament down the spine, with a rosebud held in scrolls on each shoulder blade."""
    s = Sheet(.26, .75, 1.55, warp)
    # The shoulder blades: a great curl round each bud, and leaves off the outside of it.
    for x, y, angle, long in ((.088, 1.296, -58, .050), (.112, 1.318, -34, .052), (.126, 1.350, -8, .046), (.126, 1.392, 24, .046), (.060, 1.286, -84, .040)):
        s.frond(x, y, angle, long, .12)
    s.vine((.118, 1.332), (.150, 1.322), (.168, 1.348), curl=1, size=.011, thick=.0042)
    s.vine((.118, 1.415), (.146, 1.450), (.172, 1.448), thick=.0046, leaves=2, long=.030)
    s.rosette(.158, 1.410, .028)
    s.vine((.004, 1.262), (.050, 1.286), (.098, 1.308), (.124, 1.358), (.114, 1.420), (.080, 1.444), curl=1, size=.016, thick=.0070)
    s.vine((.010, 1.425), (.036, 1.440), (.062, 1.424), curl=-1, size=.011, thick=.0044)
    s.rose(.076, 1.338, .062, 80)
    # The spine.
    s.vine((0, 1.438), (.022, 1.408), (.042, 1.360), (.028, 1.305), (0, 1.262), thick=.0064)
    s.vine((.040, 1.370), (.052, 1.392), (.050, 1.415), thick=.0040)
    s.line([(0, 1.430), (0, 1.000)], LINE)
    s.rosette(0, 1.352, .032)
    s.palmette(0, 1.432, .072)
    for y, long in ((1.236, .078), (1.120, .058)):
        s.frond(.008, y, 6, long, .10)
        s.frond(.008, y - .010, -28, long * .62, -.10)
    for y, size in ((1.262, .015), (1.160, .013), (1.075, .012)):
        s.vine((.002, y - .030), (.020, y - .016), (.034, y), curl=1, size=size, thick=.0044)
    s.palmette(0, 1.215, .056, -90)
    s.palmette(0, 1.100, .050, -90)
    s.rosette(0, 1.040, .020)
    s.palmette(0, 1.020, .050, -90)
    # The small of the back and the flanks.
    s.vine((.010, 1.000), (.060, .990), (.112, 1.020), (.140, 1.075), (.122, 1.130), (.090, 1.140), curl=1, size=.013, leaves=7, long=.040, sides=(-1,), thick=.0062)
    s.rose(.078, 1.030, .050, 62)
    s.vine((.150, 1.120), (.166, 1.175), (.140, 1.222), curl=1, size=.011, leaves=4, long=.034)
    return s.mirror()


def leg(warp):
    """The same ornament down the outside, with vines down the front and the back of the leg."""
    s = Sheet(.34, .05, 1.10, warp)
    # The hip.
    for x, y, angle, long in ((.092, .822, -36, .060), (.106, .866, -4, .056), (.100, .912, 30, .056), (.060, .790, -66, .052)):
        s.frond(x, y, angle, long, .12)
    s.vine((.004, .760), (.060, .788), (.100, .842), (.098, .912), (.060, .948), curl=1, size=.020, thick=.0074)
    s.rose(0, .826, .092)
    s.rose(.148, .842, .050, 70)
    s.palmette(0, .960, .076)
    s.rosette(0, .952, .022)
    # Down the thigh.
    s.line([(0, .770), (0, .580)], LINE)
    s.palmette(0, .768, .072, -90)
    s.frond(.006, .690, 8, .060, .12)
    s.vine((.002, .640), (.028, .655), (.046, .680), curl=1, size=.013, thick=.0046)
    s.rosette(0, .664, .026)
    s.palmette(0, .640, .056, -90)
    s.vine((.168, .800), (.136, .742), (.164, .676), (.138, .600), curl=-1, leaves=8, long=.046, thick=.0060)
    s.rosette(.158, .716, .026)
    s.vine((.060, .745), (.082, .690), (.066, .630), curl=-1, leaves=4, long=.036)
    # The knee.
    s.rosette(.104, .525, .030)
    s.palmette(.104, .555, .036)
    s.palmette(.104, .496, .040, -90)
    # Below the knee.
    s.vine((.090, .125), (.072, .215), (.100, .310), (.084, .440), leaves=10, long=.042, thick=.0056)
    s.rosette(.092, .300, .024)
    s.line([(0, .430), (0, .130)], LINE)
    s.rose(0, .345, .062)
    s.vine((.002, .300), (.040, .328), (.044, .385), (.020, .420), curl=1, size=.011, thick=.0054)
    s.palmette(0, .425, .050)
    s.palmette(0, .312, .056, -90)
    s.frond(.004, .235, 20, .042, .12)
    s.rosette(0, .215, .022)
    s.palmette(0, .190, .050, -90)
    for y in (.108, .120):
        s.line([(-.34, y), (.34, y)], THIN)
    return s.mirror()


def arm(warp, roses):
    """One sleeve, with a rosebud or a rosette on the shoulder. Down is how far below the shoulder a spot is, and below 0 from there to the hand."""
    s = Sheet(.20, -.72, .12, warp)
    for x, y, angle, long in ((.056, -.078, -40, .040), (.064, -.042, 0, .038), (.054, -.008, 36, .038)):
        s.frond(x, y, angle, long, .12)
    s.vine((.002, -.108), (.040, -.090), (.062, -.045), (.046, .000), (.022, .012), curl=1, size=.011, thick=.0062)
    if roses:
        s.rose(0, -.076, .066)
    else:
        s.rosette(0, -.045, .040)
    s.palmette(0, .016, .050)
    s.line([(0, -.100), (0, -.500)], LINE)
    s.palmette(0, -.108, .054, -90)
    s.rosette(0, -.180, .022)
    s.palmette(0, -.196, .046, -90)
    s.vine((.088, -.040), (.070, -.100), (.094, -.160), (.076, -.225), curl=-1, size=.010, leaves=7, long=.034)
    # Below the elbow.
    if roses:
        s.rosette(0, -.325, .034)
    else:
        s.rose(0, -.350, .056)
    s.vine((.002, -.372), (.036, -.350), (.040, -.305), (.016, -.280), curl=1, size=.010, thick=.0054)
    s.palmette(0, -.282, .040)
    s.palmette(0, -.366, .048, -90)
    s.frond(.004, -.430, -24, .034, .12)
    s.palmette(0, -.440, .044, -90)
    s.vine((.078, -.285), (.064, -.350), (.080, -.420), (.066, -.480), leaves=7, long=.030)
    for y in (-.506, -.522):  # A band at the wrist.
        s.line([(-.2, y), (.2, y)], THIN)
    for x in np.arange(-.19, .2, .010):
        s.dot(x, -.514, .0019)
    s.palmette(0, -.545, .046, -90)
    return s.mirror()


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
        return np.round(np.clip((found - .12) * 1.45, 0, 1) * 6) / 6 * .94
    return ink


def his_arm(p):
    side, z = np.abs(p[:, 0]), p[:, 2]
    return (z > .68) & (z < 1.48) & (side > np.interp(z, (.70, 1.00, 1.20, 1.300, 1.335, 1.390, 1.480), (.33, .27, .235, .206, .206, .204, .206)))


HIS = dict(joints={"arm": [(.236, -.022, 1.408), (.316, -.030, 1.166), (.425, .049, .933), (.471, .083, .826)], "leg": [(.110, .004, .860), (.141, .004, .505), (.155, -.045, .370), (.172, -.050, .110)]},
    widths=(1, 1, 1), heights=((.75, 1.52), (.75, 1.52)), on_arm=his_arm, front=his_front)
HERS = dict(joints={"arm": [(.133, -.040, 1.332), (.154, -.046, 1.090), (.204, -.012, .881), (.237, .012, .804)], "leg": [(.085, .004, .860), (.044, -.014, .505), (.044, -.036, .370), (.044, -.030, .110)]},
    widths=(.74, .84, .72), heights=((.75, .95, 1.066, 1.310, 1.400, 1.520), (.75, .920, 1.022, 1.190, 1.270, 1.385)))


def draw(sheet, uvs, points, polygons, unwrap, ink):
    """The body's texture, finer, with the ink on it. Both come from unwrap()."""
    fine = sheet.repeat(FINE, 0).repeat(FINE, 1).astype(float)
    size = (fine.shape[1], fine.shape[0])
    cover = unwrap(points, polygons, [False] * len(polygons), lambda *spots: ink(*spots)[:, None] * [255, 255, 255], atlas=(uvs, size))[0][..., :1] / 255
    return np.round(fine * (1 - cover) + INK * cover).astype(np.uint8)
