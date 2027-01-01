"""The wolf's face printed on the Wolf boxer briefs: drawn here in shapes and fur strokes, then shrunk to pixels."""
import numpy as np
from PIL import Image, ImageDraw

BIG = 12  # Drawn this many times larger, then shrunk. Widened by 1.15 on the way, to fill the cloth.
# Each half is mirrored. Corners are (out from the middle, down from the top) as shares of the height.
SHAPES = [
    ("57504c", [(0, .17), (.16, .13), (.30, .0), (.42, .02), (.46, .20), (.50, .36), (.56, .50), (.45, .56), (.42, .66), (.31, .68), (.25, .80), (.17, .95), (0, .99)]),  # The whole head.
    ("2c2625", [(.17, .15), (.30, .0), (.42, .02), (.46, .22), (.38, .26)]),  # Ear.
    ("9a7766", [(.26, .15), (.325, .05), (.385, .07), (.41, .20), (.35, .22)]),
    ("3d3635", [(0, .17), (.16, .14), (.34, .26), (.40, .38), (.30, .36), (.13, .30), (.05, .40), (0, .42)]),  # Forehead.
    ("8b7f76", [(.03, .19), (.10, .18), (.09, .30), (.04, .36)]),
    ("cfc6b8", [(.10, .345), (.16, .275), (.25, .285), (.32, .345), (.22, .325)]),  # Brow.
    ("e9e4da", [(.25, .50), (.36, .42), (.50, .38), (.56, .50), (.45, .56), (.42, .66), (.31, .68), (.25, .80), (.18, .86), (.17, .66)]),  # Cheek.
    ("8a7260", [(.33, .36), (.44, .32), (.48, .40), (.36, .46), (.27, .49)]),
    ("a98668", [(0, .34), (.06, .37), (.10, .48), (.13, .62), (.135, .80), (.09, .84), (0, .82)]),  # The top of the muzzle.
    ("c6a583", [(0, .40), (.035, .42), (.055, .60), (.06, .80), (0, .80)]),
    ("6b5547", [(.085, .44), (.12, .50), (.155, .66), (.145, .78), (.115, .66)]),
    ("f3efe6", [(.07, .83), (.135, .77), (.165, .82), (.155, .92), (.08, .985), (0, .99), (0, .9)]),  # Lips.
]
EYE = [
    ("171213", [(.060, .455), (.105, .385), (.175, .355), (.245, .365), (.262, .385), (.215, .435), (.145, .452), (.095, .445)]),
    ("e0982a", [(.118, .425), (.142, .380), (.182, .368), (.218, .380), (.205, .418), (.160, .437)]),
    ("f8cf58", [(.130, .422), (.150, .405), (.200, .402), (.200, .418), (.160, .432)]),
]
NOSE = [
    ("121013", [(0, .795), (.065, .795), (.108, .825), (.108, .868), (.060, .915), (.018, .935), (0, .935)]),
    ("454149", [(0, .806), (.055, .806), (.080, .828), (.04, .838), (0, .834)]),
    ("000000", [(.040, .868), (.075, .850), (.092, .866), (.070, .892)]),
    ("2a2020", [(0, .93), (.012, .93), (.014, .955), (.085, .945), (.145, .895), (.150, .908), (.095, .962), (0, .972)]),  # The mouth.
]


def wolf(tall):
    """The print as colours and cover, `tall` pixels high and a little wider, with the middle of the face in the middle."""
    half = int(tall * .6)
    size = ((half * 2 + 1) * BIG, tall * BIG)
    middle, scale = size[0] / 2, tall * BIG
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)

    def shapes(given):
        for color, corners in given:
            for side in (-1, 1):
                pen.polygon([(middle + side * x * scale, y * scale) for x, y in corners], fill="#" + color)

    shapes(SHAPES)
    # Fur: short strokes that run out and down from between the eyes, each in the colour it starts on, lighter or darker.
    chance = np.random.default_rng(7)
    under = np.array(image)
    for _ in range(5200):
        x, y = chance.uniform(-.56, .56), chance.uniform(0, 1)
        column, row = int(middle + x * scale), int(y * scale)
        if not (0 <= column < size[0] and under[row, column, 3]):
            continue
        way = np.array([x * 1.5, y - .30 if y > .30 else (y - .36) * 1.2])
        if abs(x) < .15 and y > .42:
            way = np.array([x * .6, .5])
        way = way / max(np.hypot(*way), .01) + chance.normal(0, .16, 2)
        long = chance.uniform(.025, .060) * scale * (.6 if y > .78 else 1)
        color = np.clip(under[row, column, :3] * chance.choice([.66, .82, 1.12, 1.28]), 0, 250).astype(int)
        end = (column + way[0] * long, row + way[1] * long)
        wide = np.array([-way[1], way[0]]) * scale * .007
        pen.polygon([(column - wide[0], row - wide[1]), (column + wide[0], row + wide[1]), end], fill=tuple(color) + (255,))
    shapes(EYE + NOSE)
    for side in (-1, 1):
        x, y, r = middle + side * .170 * scale, .400 * scale, .017 * scale
        pen.ellipse((x - r, y - r, x + r, y + r), fill="#0b0809")
        pen.rectangle((x - r * 1.2, y - r * 1.2, x - r * .2, y - r * .2), fill="#ffffff")
    small = np.array(image.convert("RGBa").resize((int(half * 1.15) * 2 + 1, tall), Image.BOX).convert("RGBA"))
    return small[..., :3], small[..., 3] > 110
