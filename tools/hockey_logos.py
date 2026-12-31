"""The hockey teams: the mascots of the lobby's five bands, see band_prints.py, drawn again as the logos of hockey teams.

TEAMS, by band: the jersey's colour, the second colour, the light one and the dark one, and what the logo uses more.
logo() draws one, in the few pixels that a chest has. sticker() draws a small one for the side of a helmet.
"""
import numpy as np
from PIL import Image, ImageDraw

TEAMS = {
    "GOOSEFIST": ("a67d28", "1f1a17", "cfc2a6", "15110f", "c9682a"),
    "SIR MILDEW": ("1d2b4f", "3f8773", "b8ad96", "0e1526", "a8433a"),
    "VOID CASSEROLE": ("43295f", "b9662c", "cdb691", "120c1c", "d99a3c"),
    "RAT TRIBUNAL": ("28262a", "9a3324", "c4b8a2", "100e10", "b08a3a"),
    "WIZARD TAX": ("a59c86", "8a2024", "d8cfba", "1c1a22", "b08a3a"),
}
SIZE = 28, 28


def _edged(image, rings):
    """Puts rings of colour round everything drawn so far."""
    cells = np.array(image)
    for code in rings:
        padded = np.pad(cells, 1)
        near = np.max([padded[1 + y:padded.shape[0] - 1 + y, 1 + x:padded.shape[1] - 1 + x] for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))], 0)
        cells = np.where((cells == 0) & (near > 0), code, cells)
    return cells


def logo(team):
    """Rows from the top, as seen: 0 is the jersey, 1 to 5 the team's colours."""
    MAIN, SECOND, LIGHT, DARK, MORE = range(1, 6)
    image = Image.new("L", SIZE)
    d = ImageDraw.Draw(image)

    def stick(a, b, blade, color=LIGHT):
        d.line((a, b), color, 2)
        d.line((b, blade), color, 3)

    if team == "GOOSEFIST":  # Charging, with its head down and its wing up like a fist.
        stick((25, 3), (9, 24), (3, 24))
        d.polygon([(12, 25), (9, 19), (11, 8), (17, 7), (17, 14), (25, 11), (26, 15), (23, 23), (18, 26)], DARK)
        d.ellipse((8, 3, 17, 12), DARK)
        d.polygon([(9, 6), (1, 9), (2, 11), (9, 11)], MORE)
        d.line(((3, 10), (8, 9)), DARK)
        d.rectangle((10, 6, 12, 7), LIGHT)
        d.line(((9, 5), (13, 5)), DARK)
        d.point((10, 7), MORE)
        for k in range(3):
            d.line(((16 + k * 2, 21 - k), (22 + k, 14 + k * 2)), LIGHT)
        return _edged(image, (LIGHT, SECOND))
    if team == "SIR MILDEW":  # A mushroom that scowls from under its cap, over crossed sticks.
        stick((14, 16), (6, 25), (1, 25), MORE)
        stick((13, 16), (21, 25), (26, 25), MORE)
        d.polygon([(7, 11), (20, 11), (20, 21), (17, 25), (10, 25), (7, 21)], LIGHT)
        d.pieslice((1, 0, 26, 22), 180, 360, SECOND)
        d.rectangle((2, 11, 25, 12), SECOND)
        d.line(((4, 13), (23, 13)), DARK)
        for box in ((12, 2, 15, 5), (5, 7, 7, 9), (20, 7, 22, 9), (10, 8, 11, 9), (16, 8, 17, 9)):
            d.rectangle(box, LIGHT)
        d.polygon([(8, 14), (12, 16), (12, 17), (8, 16)], DARK)
        d.polygon([(19, 14), (15, 16), (15, 17), (19, 16)], DARK)
        d.rectangle((9, 17, 11, 18), MORE)
        d.rectangle((16, 17, 18, 18), MORE)
        d.rectangle((10, 21, 17, 23), DARK)
        d.point(((11, 21), (13, 21), (14, 21), (16, 21), (12, 23), (15, 23)), LIGHT)
        return _edged(image, (DARK, LIGHT))
    if team == "VOID CASSEROLE":  # The eye, flying ahead of its own flames.
        for y, x in ((3, 25), (8, 27), (13, 26), (18, 27), (23, 25)):
            d.polygon([(13, y - 2), (x, y), (13, y + 3)], SECOND)
        d.ellipse((1, 3, 21, 23), DARK)
        d.polygon([(3, 12), (8, 9), (20, 14), (14, 18), (8, 17)], MORE)
        d.line(((3, 9), (19, 13)), SECOND, 2)
        d.ellipse((8, 10, 13, 16), DARK)
        d.rectangle((9, 12, 10, 13), LIGHT)
        return _edged(image, (LIGHT, DARK))
    if team == "RAT TRIBUNAL":  # The judge in the middle, over crossed sticks.
        stick((24, 5), (6, 25), (1, 25))
        stick((3, 5), (21, 25), (26, 25))
        for x in (3, 18):
            d.ellipse((x, 7, x + 6, 13), SECOND)
            d.rectangle((x + 2, 9, x + 4, 11), DARK)
        d.polygon([(6, 11), (21, 11), (22, 16), (16, 24), (11, 24), (5, 16)], SECOND)
        d.polygon([(8, 10), (7, 2), (11, 6), (13, 1), (14, 1), (16, 6), (20, 2), (19, 10)], MORE)
        d.line(((7, 13), (11, 15)), DARK, 2)
        d.line(((20, 13), (16, 15)), DARK, 2)
        d.point(((9, 16), (10, 16), (17, 16), (18, 16)), LIGHT)
        d.rectangle((12, 20, 15, 21), DARK)
        d.rectangle((12, 23, 15, 25), LIGHT)
        return _edged(image, (DARK, LIGHT))
    stick((24, 5), (6, 25), (1, 25), MORE)  # WIZARD TAX: the wizard scowls from under the hat, over crossed sticks.
    stick((3, 5), (21, 25), (26, 25), MORE)
    d.polygon([(8, 15), (19, 15), (19, 20), (14, 26), (13, 26), (8, 20)], LIGHT)
    d.polygon([(7, 13), (10, 4), (17, 0), (15, 4), (20, 13)], SECOND)
    d.ellipse((2, 11, 25, 15), SECOND)
    d.line(((8, 11), (19, 11)), DARK)
    d.rectangle((12, 10, 15, 12), MORE)
    d.line(((9, 16), (12, 17)), DARK)
    d.line(((18, 16), (15, 17)), DARK)
    d.point(((10, 18), (11, 18), (16, 18), (17, 18)), SECOND)
    d.line(((11, 21), (16, 21)), DARK)
    return _edged(image, (DARK, LIGHT))


def sticker(team):
    """The logo at half the size, or only the head of the goose, which gets lost in that."""
    rows = logo(team)
    if team == "GOOSEFIST":
        return rows[2:16, 0:18]
    result = np.zeros((SIZE[1] // 2, SIZE[0] // 2), int)
    for y in range(result.shape[0]):
        for x in range(result.shape[1]):
            found = rows[y * 2:y * 2 + 2, x * 2:x * 2 + 2].ravel()
            if (found > 0).sum() >= 2:
                result[y, x] = np.bincount(found[found > 0]).argmax()
    if team == "SIR MILDEW":  # Its scowl is too thin to last.
        result[8, 4:10] = 3, 4, 3, 3, 4, 3
        result[10, 5:9] = 4
    return result
