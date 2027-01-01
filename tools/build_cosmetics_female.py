"""Builds cosmetics for the female base body: content/cosmetics_female/<id>/<id>.glb, with their textures.

Run after editing, or after changing her body: python tools/build_cosmetics_female.py [id ...]
A set of its own, apart from the male's. Works like build_cosmetics.py.
"""
import math
import sys

import build_character_female as female  # First: it reshapes the body that build_cosmetics.py works on.
import build_cosmetics as cosmetics
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

body = female.base
Cloth = cosmetics.Cloth
body.verts = female.upright_verts  # Everything here is laid out on the upright body, and moved with her head at the end.
PLACE = Vector((0, female.FORWARD, female.LONGER))
cosmetics.COSMETICS = cosmetics.COSMETICS.with_name("cosmetics_female")
# Dark to light. The game swaps them for the hair colour: see CosmeticDef.HER_HAIR.
cosmetics.HAIR = ["321c15", "48291d", "613a29", "7c4f38"]
cosmetics.COLORS = {}
# Clothes: the cloth, then the leather or felt over it, then the sash. The skirt and the bodice match in every colour.
CREAM, MOSS, RUSSET = ["5f5444", "80735e", "a09480", "b9ad95", "c8bda5", "d6ccb6"], ["2d2b1f", "3e3c2a", "4f4c36", "5b583e", "67644a", "747154"], ["301f17", "422b20", "543729", "653f2e", "744a38", "845844"]
cosmetics.SKIRT = CREAM
cosmetics.BODICE = CREAM + ["1d1614", "2a201d", "382b27", "473832", "5a4841"] + ["131a10", "1f2a18", "2e3d22", "40522e", "8a5a2c"]
cosmetics.COLORS |= {
    "ragged_skirt": ("SKIRT", [MOSS, RUSSET]),
    "laced_bodice": ("BODICE", [MOSS + ["19110c", "271a12", "38261a", "4a3323", "604430"] + ["2a100c", "431a13", "5e271b", "783625", "b08a4a"],
                                RUSSET + ["0f0e10", "18171a", "232226", "302e33", "424046"] + ["3a2a10", "574019", "765925", "937234", "4a1f16"]]),
}
# The shirt, then its print. The pants, then the sneakers from dark to light, then their soles.
cosmetics.TEE = ["6f6854", "8b836c", "a19982", "b0a890", "bcb59e", "c9c3ae"] + ["1f1d1c"]
cosmetics.CARGOS = ["4a3d27", "655537", "806d49", "927e57", "a08c63", "b09d75"] + ["0d0d0f", "19191c", "26262a", "38383e", "55555c"] + ["1a1a1d", "2c2c30", "3f3f45"]
cosmetics.COLORS |= {
    "baby_tee": ("TEE", [["0e0e10", "161619", "1f1f23", "28282d", "313137", "3d3d44"] + ["b9b3a4"], ["5c3335", "774547", "905859", "a06868", "ad7877", "bb8a87"] + ["ded2c2"]]),  # Black, dusty rose.
    "band_tee": ("BAND", [band for band in cosmetics.BANDS if band != cosmetics.BAND]),
    "band_hoodie": ("BAND", [band for band in cosmetics.BANDS if band != cosmetics.BAND]),
    "baggy_jeans": ("JEANS", [cosmetics.JEANS_LIGHT, cosmetics.JEANS_GREY]),
    "baggy_cargos": ("CARGOS", [["131316", "1d1d21", "29292e", "34343a", "3e3e45", "4c4c54"] + ["6b675e", "8f8a7e", "aca698", "c2bcad", "d8d2c4"] + ["8a857a", "bdb7a9", "d5cfc1"],
                                ["23271a", "333925", "444b32", "50583b", "5b6445", "6b7453"] + ["2b1d15", "3f2c20", "543c2c", "6b4f3b", "87684f"] + ["8f8468", "b9ad8d", "cdc2a3"]]),  # Charcoal with pale sneakers, olive with brown ones.
}
# The long-sleeved shirt, its cuffs, and its print. The tiered skirt, then its belt and boots, then the steel on them.
cosmetics.LONGSLEEVE = ["332c22", "4d4436", "635949", "756a58", "7f7461", "8c816d"] + ["1f1512", "2d201b", "3b2b25"] + ["2b1f1a"]
cosmetics.TIERS = ["4a4335", "675e4d", "857b67", "9f957f", "b3a992", "c4baa4"] + ["0e0b0b", "191514", "26201e", "342c29", "463c38"] + ["5d626c", "959aa3", "cfd2d5"]
cosmetics.COLORS |= {
    "graphic_longsleeve": ("LONGSLEEVE", [["0c0c0e", "151518", "1d1d21", "26262b", "2d2d33", "38383f"] + ["2c1013", "40191e", "54252b"] + ["a89f8d"],
                                          ["1f0e12", "32181e", "442229", "542c34", "5f343d", "6e414a"] + ["0e0e10", "19191c", "26262a"] + ["b3a48c"]]),  # Black with wine cuffs, wine with black ones, both with a pale print.
    "tiered_skirt": ("TIERS", [["0c0c0e", "141417", "1d1d21", "27272b", "313136", "3e3e44"] + ["1d110b", "301d13", "472c1d", "5d3c29", "775038"] + ["5d626c", "959aa3", "cfd2d5"]]),  # Black, with brown leather.
}
# The peasant dress: linen, then the bodice and the skirt, then the embroidery and the trim, then leather.
PEASANT_LEATHER = ["150d09", "291a12", "3d281b", "523826", "6b4c35"]
cosmetics.PEASANT = ["4a4335", "675e4d", "857b67", "9f957f", "b3a992", "c4baa4"] + ["27110c", "3f1d14", "572a1d", "6b3625", "7a4230", "8b5140"] + ["7a2f1e", "b08546"] + PEASANT_LEATHER
OTHER_PEASANTS = [["47442f", "625e45", "7e795c", "989274", "aca588", "bcb69a"] + ["12170f", "1f281a", "2e3a26", "3a4830", "475639", "576647"] + ["3b5230", "b08f4c"] + PEASANT_LEATHER,
                  ["434240", "5e5c57", "7a7770", "959189", "aaa69d", "bbb7ae"] + ["10161f", "1c2634", "2a384b", "36475d", "43566d", "546880"] + ["33475f", "b3a37c"] + PEASANT_LEATHER]  # Forest green, dusty blue.
cosmetics.COLORS |= {name: ("PEASANT", OTHER_PEASANTS) for name in ("peasant_bodice", "peasant_skirt")}
# The hoodie, the sports bra, then the zip. The shorts, their trim, the sneakers and their soles.
STEEL_ZIP = ["6d7177", "c3c6c9"]
cosmetics.HOODIE = ["1b2111", "2a3419", "3b4824", "49592d", "556734", "647840"] + ["6f6d68", "93908a", "aeaba4", "bfbcb5"] + STEEL_ZIP
WHITE_SHOES = ["55524b", "7a766d", "9b968b", "b3aea2", "c4bfb3"] + ["6f6b62", "a39e92", "bcb7ab"]
cosmetics.SHORTS = ["0b0b0d", "121215", "1a1a1e", "232328", "2a2a30", "36363d"] + ["8d8a82", "bdb9b0"] + WHITE_SHOES
cosmetics.COLORS |= {
    "cropped_hoodie": ("HOODIE", [["0c0c0e", "151518", "1d1d21", "26262b", "2d2d33", "39393f"] + ["2c0f14", "45191f", "5a242c", "6b2f38"] + STEEL_ZIP, ["45423c", "615d55", "7b766c", "928c81", "a19b8f", "b0aa9e"] + ["101012", "1a1a1d", "26262a", "323237"] + STEEL_ZIP]),  # Black over wine, oatmeal over black.
    "athletic_shorts": ("SHORTS", [["2f3033", "434549", "585a5f", "6a6d72", "777a7f", "878a8f"] + ["0f0f11", "1c1c1f"] + ["0f0f11", "1a1a1d", "27272b", "35353a", "c4bfb3"] + ["6f6b62", "a39e92", "bcb7ab"],
                                   ["220c11", "35141a", "491f26", "5a2a32", "693640", "7b4550"] + ["8f8570", "c0b59c"] + WHITE_SHOES]),  # Grey with black, wine with cream.
}
# The cropped star hoodie: cloth (dark to light), star print, cord aglet.
cosmetics.STAR_HOODIE = ["6f6b64", "8f8a81", "aca79d", "c4bfb6", "d6d2ca", "e5e2dc"] + ["0e0e10", "1b1b1f"] + ["1d1d21"]
cosmetics.COLORS |= {
    "star_hoodie": ("STAR_HOODIE", [["0c0c0e", "151518", "1d1d21", "26262b", "2f2f36", "3b3b43"] + ["b8b3a8", "d6d2c8"] + ["c4bfb6"],
                                    ["3c3e42", "53565b", "6b6e74", "82858b", "94979d", "a7aab0"] + ["0e0e10", "1b1b1f"] + ["1d1d21"]]),  # Black with pale star, ash grey with black star.
}
# The ranger set: linen, then the cloth, then leather, brass, and the shorts under the skirt.
BRASS = ["5d4119", "94692a", "bf9348"]
cosmetics.RANGER = ["48433a", "676052", "867d6c", "9f9684", "b3aa97", "c3bba8"] + ["111a11", "1d2a1b", "2a3b26", "364a31", "42583b", "506848"] + ["170e0a", "2b1a12", "40281c", "553626", "6d4934"] + BRASS + ["141416", "212124"]
cosmetics.COLORS |= {name: ("RANGER", [["48433a", "676052", "867d6c", "9f9684", "b3aa97", "c3bba8"] + ["200b0f", "351319", "4a1d24", "5c272f", "6c323a", "7e3f47"] + ["0f0d0c", "1c1816", "2b2522", "3a322e", "4d443e"] + BRASS + ["141416", "212124"],
                                       ["414245", "5e6064", "7c7e82", "95979a", "a8aaac", "b9bbbc"] + ["0f1620", "1a2533", "273547", "334358", "3f5067", "4d6079"] + ["1b120c", "332217", "4b3323", "62452f", "7b5a40"] + ["4d5157", "7f848a", "b4b8bb"] + ["141416", "212124"]])
                     for name in ("ranger_corset", "ranger_skirt")}  # Wine with black leather, slate blue with steel.
cosmetics.CRIMSON = ["1f0709", "390e11", "561619", "701f21", "862b2a", "9b3d38"]
cosmetics.CRIMSON_LINEN = ["57534c", "7d7870", "a09b91", "b9b4a9", "cac5ba"]
cosmetics.COLORS |= {
    "crimson_plate": (None, [
        {"CRIMSON": ["1b0b24", "2e143d", "441f59", "5a2c73", "703b8c", "884fa3"], "CRIMSON_LINEN": ["565861", "7c7f8a", "a2a5b0", "bcc0c9", "d0d3db"], "KNIGHT_STEEL": cosmetics.DARK_STEEL, "KNIGHT_LEATHER": cosmetics.DARK_LEATHER},  # Royal purple with blackened steel.
        {"CRIMSON": ["0c1629", "152747", "1f3a66", "2a4d82", "37609c", "4a75b3"], "CRIMSON_LINEN": ["5d5648", "847b69", "a89f8b", "c2b9a4", "d4ccb8"], "KNIGHT_STEEL": cosmetics.GOLD_STEEL},  # Royal blue with burnished gold.
    ]),
    "crimson_greaves": (None, [
        {"KNIGHT_STEEL": cosmetics.DARK_STEEL, "GAMBESON_DARK": ["0c0810", "160f1c", "23182c", "30223d", "3e2d4d"]},  # Blackened steel.
        {"KNIGHT_STEEL": cosmetics.GOLD_STEEL, "GAMBESON_DARK": ["080d16", "0f1826", "182438", "22324c", "2d4060"]},  # Burnished gold.
    ]),
}
cosmetics.COLORS |= {name: ("TEAM", [team for team in cosmetics.HOCKEY_TEAMS if team != cosmetics.TEAM]) for name in ("hockey_jersey", "hockey_pants")}
cosmetics.COLORS |= {"oversized_hoodie": ("OVERSIZED", cosmetics.OTHER_OVERSIZED)}
BOOTS = ["120d0c", "1f1816", "2d2421", "3c312d", "524540"]
# Chained denim cutoffs: dark leather/denim (0-5), matte rubber sole (6-8), lace tights (9-10), hardware (11-13).
LACED_HARDWARE = ["4c515a", "8c919b", "cfd3d8"]
cosmetics.LACED_SHORTS = ["070709", "0d0d10", "151519", "202026", "2e2e36", "43434e"] + ["040406", "09090c", "121217"] + ["040305", "010102"] + LACED_HARDWARE
# Fishnet tank: ribbed tank (0-5), fishnet/cuffs (6-7), chain hardware (8-10), bat print (11).
TANK_SILVER = ["4c515a", "8e939d", "d2d6db"]
cosmetics.FISHNET_TANK = ["26090e", "380e16", "4b141d", "5c1a25", "6d222e", "822c39"] + ["09080a", "020203"] + TANK_SILVER + ["020203"]
cosmetics.ON_SKIN = (*cosmetics.ON_SKIN, "laced_shorts", "fishnet_tank", "alchemist_dress", "alchemist_boots", "azure_plate", "azure_greaves")
# Alchemist set: ivory linen (0-5), sky-blue vest/skirt (6-11), chestnut leather (12-16), crimson ribbon (17-20), brass (21-23), dark sole (24-25), elixir vial (26-27).
ALCHEMIST_IVORY = ["625a4c", "867c6a", "a69b87", "c0b5a0", "d4cab6", "e4dcd0"]
ALCHEMIST_BRASS = ["5c4119", "966e2c", "cba34e"]
cosmetics.ALCHEMIST = (
    ALCHEMIST_IVORY
    + ["24384c", "38536e", "4e7091", "668aad", "7fa3c4", "9ab9d4"]
    + ["1d100a", "331d12", "4d2c1b", "683e27", "865438"]
    + ["33090c", "591116", "7d1a20", "a3282e"]
    + ALCHEMIST_BRASS
    + ["0e0a09", "1e1714"]
    + ["2b8f8c", "7be0d6"]
)
OTHER_ALCHEMISTS = [
    # Burgundy rose vest/skirt, ivory linen, dark espresso leather, emerald ribbons, antique brass, amber elixir.
    ALCHEMIST_IVORY
    + ["300d15", "4a1622", "662231", "803042", "994356", "b35c6f"]
    + ["120c0b", "211714", "34241f", "49342c", "61473d"]
    + ["102619", "1b3f2b", "285b3f", "3b7856"]
    + ALCHEMIST_BRASS
    + ["0b0909", "181312"]
    + ["a86318", "f0b954"],
    # Noir slate-charcoal vest/skirt, silver-ivory linen, black leather, crimson ribbons, silver hardware, violet elixir.
    ["54545c", "767680", "9898a2", "b6b6bf", "ceced6", "e2e2e8"]
    + ["111318", "1c2028", "282e39", "363e4d", "465063", "59657a"]
    + ["0a0a0c", "141418", "1f1f25", "2d2d35", "3e3e48"]
    + ["38080c", "611018", "871923", "ad2834"]
    + ["4c525c", "868d98", "c8cdd4"]
    + ["070709", "121216"]
    + ["782468", "d66ec4"],
]
cosmetics.COLORS |= {
    "laced_shorts": ("LACED_SHORTS", [
        ["1c0a0e", "2c1117", "3e1921", "51222b", "662d38", "7e3c48"] + ["090607", "120c0e", "1c1316"] + ["060304", "020102"] + ["63461d", "a47a32", "d9b162"],  # Oxblood denim/leather with brass hardware.
        ["1a1c20", "25282e", "333740", "444954", "575d6b", "6e7585"] + ["0a0b0d", "131519", "1e2126"] + ["050507", "010102"] + LACED_HARDWARE,  # Slate grey denim/leather with silver hardware.
    ]),
    "fishnet_tank": ("FISHNET_TANK", [
        ["0c0c0f", "131317", "1b1b21", "24242c", "2e2e38", "3c3c48"] + ["09080a", "020203"] + TANK_SILVER + ["6b707c"],  # Black tank with silver-grey bat print and black fishnet.
        ["1e2026", "2a2d35", "373b45", "454a56", "555b69", "6a7182"] + ["09080a", "020203"] + ["63461d", "a47a32", "d9b162"] + ["020203"],  # Slate tank with brass chains.
        ["9e9b96", "b5b2ac", "c9c6c0", "d8d5cf", "e4e2dc", "efede8"] + ["09080a", "020203"] + TANK_SILVER + ["060608"],  # White tank with black bat print and black fishnet.
    ]),
    "alchemist_dress": ("ALCHEMIST", OTHER_ALCHEMISTS),
    "alchemist_boots": ("ALCHEMIST", OTHER_ALCHEMISTS),
}
cosmetics.COLORS |= {name: ("TUXEDO", cosmetics.OTHER_TUXEDOS) for name in ("tuxedo_jacket", "tuxedo_trousers")}
cosmetics.COLORS |= {name: ("RIDER", cosmetics.OTHER_RIDERS) for name in ("rider_jacket", "rider_pants")}
cosmetics.AZURE = ["101a33", "1a294e", "243a6c", "2e4b89", "3c5f9f", "5076b3"]
cosmetics.AZURE_TRIM = ["253552", "3a4f70", "51698c", "6d86a5", "93a8bd"]  # What is sewn on the blue.
cosmetics.AZURE_WHITE = ["6a6870", "918f95", "b4b1b3", "cecac8", "dfdcd7", "ece9e3"]
cosmetics.AZURE_LEATHER = ["22120f", "3a221d", "523229", "6b4438", "8a5e4c"]
cosmetics.COLORS |= {name: (None, [
    {"AZURE": ["1c080d", "320f18", "4c1825", "652334", "7d3143", "964458"], "AZURE_TRIM": ["3a2420", "5c3d33", "80594a", "a47b66", "c4a189"], "AZURE_WHITE": ["5f5b58", "87817c", "aca59e", "c9c2b9", "dcd6cc", "ebe6dd"],
     "AZURE_LEATHER": ["0c0b0c", "1a1718", "2a2627", "3b3637", "544d4e"], "KNIGHT_STEEL": cosmetics.DARK_STEEL},  # Wine with blackened steel and black leather.
    {"AZURE": ["0a1f19", "113228", "1a483a", "245f4c", "31765f", "468f76"], "AZURE_TRIM": ["3d3016", "5f4c24", "866d38", "ab8f52", "cbb279"], "AZURE_WHITE": ["6b6252", "92876f", "b6ab92", "d0c6ae", "e0d8c3", "ede7d6"],
     "AZURE_LEATHER": ["1d120b", "332014", "4b3120", "66462f", "836043"], "KNIGHT_STEEL": cosmetics.GOLD_STEEL},  # Emerald with burnished gold.
]) for name in ("azure_plate", "azure_greaves")}
cosmetics.FINE |= {"azure_plate": 2, "azure_greaves": 2}
# The northern outfit takes its leather, steel and linen from his.
cosmetics.NORTH_TEAL = ["0c1e23", "13303a", "1b424d", "24535f", "2f6470", "3e7883"]
cosmetics.NORTH_THREAD = ["5f7577", "93a5a3", "bfcac4"]
cosmetics.NORTH_WRAP = ["1a0b09", "2f1612", "46231c", "5c3128"]
cosmetics.NORTH_BOOT = ["17110c", "2c2218", "433526", "594936", "6f5d47"]
cosmetics.COLORS |= {name: (None, [
    {"NORTH_TEAL": ["240709", "3b0e11", "54171b", "6c2326", "833133", "9a4343"], "NORTH_THREAD": ["7f7466", "b0a48f", "dccfb5"], "NORTH_LEATHER": cosmetics.NORTH_BLACK_LEATHER, "NORTH_WRAP": cosmetics.NORTH_BLACK_LEATHER[:4], "NORTH_BOOT": cosmetics.NORTH_BLACK_LEATHER},
    {"NORTH_TEAL": ["111a0e", "1c2a17", "2a3c22", "394e2f", "49603d", "5c744e"], "NORTH_THREAD": ["7a5b2a", "a98747", "d6b875"], "NORTH_LEATHER": cosmetics.NORTH_TAN_LEATHER, "NORTH_STEEL": cosmetics.NORTH_BRASS, "NORTH_WRAP": cosmetics.NORTH_TAN_LEATHER[:4], "NORTH_BOOT": ["1c1009", "332013", "4c3220", "66462f", "805d41"]},
    {"NORTH_TEAL": ["121626", "1d233a", "2a3250", "394366", "4a557b", "5f6b91"], "NORTH_THREAD": ["6c717c", "a3a8b2", "d3d6da"], "NORTH_LEATHER": ["14100f", "241d1b", "372d2a", "4b3f3a", "62544d"], "NORTH_WRAP": ["14100f", "241d1b", "372d2a", "4b3f3a"], "NORTH_BOOT": ["101013", "1d1d22", "2d2d33", "3e3e45", "515159"]},
]) for name in ("northern_bodice", "northern_skirt")}  # Oxblood, moss green and dusk blue, to go with his.
CLOTHES = ["pig_onesie", "laced_bodice", "ragged_skirt", "baby_tee", "baggy_cargos", "graphic_longsleeve", "tiered_skirt", "peasant_bodice", "peasant_skirt", "cropped_hoodie", "star_hoodie", "athletic_shorts", "ranger_corset", "ranger_skirt", "crimson_plate", "crimson_greaves", "baggy_jeans", "band_tee", "laced_shorts", "fishnet_tank", "alchemist_dress", "alchemist_boots", "rider_jacket", "rider_pants", "oversized_hoodie", "band_hoodie", "hockey_jersey", "hockey_pants", "azure_plate", "azure_greaves", "northern_bodice", "northern_skirt", "hot_dog", "snow_jacket", "snow_tights", "snow_open_jacket", "snow_pants", "colbys_polo", "ivory_keep_polo", "khakis", "custard_cone", "knight_onesie", "jumpmaster_wraps", "jumpmaster_pants", "tuxedo_jacket", "tuxedo_trousers"]  # Laid out on her finished body instead of the upright one.
SILVER = ["5d626c", "959aa3", "cfd2d5"]

HANG = 1000  # Added to a height, to tell it from an angle.
MIDDLE = Vector((0, -.044, 1.585))  # Of the skull.
ears = {i for name, i in body.points.items() if name.startswith("ear")}
skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)])


def sheet(columns, locks, loose=.088):
    """Hair as one sheet from the crown down the outside, round the ends and back up underneath.

    columns: degrees round the head, 90 at the front to -90 at the back. locks: for each, its points from
    the crown to the inside, as (degrees above level, thickness), or (HANG + height, thickness) for the parts below the ears,
    which hang at least this far from the middle.
    """
    def spot(turn, down, thick):
        round_ = Vector((math.cos(math.radians(turn)) if abs(turn) != 90 else 0, math.sin(math.radians(turn)), 0))
        beside = Vector((1e-4, 0, 0))  # Only her right half is here, and a ray along the edge would miss.
        if down < HANG / 2:
            way = (round_ * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))).normalized() if down < 90 else Vector((0, 0, 1))
            return MIDDLE + way * (skull.ray_cast(MIDDLE + beside, way)[3] + thick)
        start = Vector((0, MIDDLE.y, down - HANG))
        far = skull.ray_cast(start + beside, round_)[3] or 0
        return start + round_ * (max(far, loose) + thick)  # Below the ears it hangs, and doesn't follow the neck.

    points, grid = [], []
    for row in zip(*locks):
        line = []
        for turn, (down, thick) in zip(columns, row):
            if down == 90 and line:
                line.append(line[0])
                continue
            line.append(len(points))
            points.append(spot(turn, down, thick))
        grid.append(line)
    polygons = []
    for high, low in zip(grid, grid[1:]):
        for a in range(len(columns) - 1):
            f = list(dict.fromkeys((high[a], high[a + 1], low[a + 1], low[a])))
            if len(f) == 4:  # Split so that it bulges. Dents would make it look crumpled.
                q = [points[v] for v in f]
                f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - MIDDLE).length < ((q[1] + q[3]) / 2 - MIDDLE).length else f
                polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
            else:
                polygons.append(tuple(f))
    return points, polygons


def tube(points, polygons, rings, cap=False):
    """Joins rings of points, and returns the middles of the new polygons. A ring that starts on her middle line is only
    its right half."""
    rows = [[points.append(Vector(p)) or len(points) - 1 for p in ring] for ring in rings]
    closed = abs(rings[0][0][0]) > 1e-6 or abs(rings[-1][0][0]) > 1e-6 or len({round(p[0], 6) for p in rings[0]}) == 1
    faces = [((high[k], high[(k + 1) % len(high)], low[(k + 1) % len(low)], low[k]), high + low)
             for high, low in zip(rows, rows[1:]) for k in range(len(high) - (not closed))]
    if cap:
        faces.append((tuple(rows[-1]), rows[-2] + rows[-1]))
    middles = []
    for f, inside in faces:
        q, core = [points[v] for v in f], sum((points[v] for v in inside), Vector()) / len(inside)
        if not closed:
            core.x = 0
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        middles.append(sum(q, Vector()) / len(q))
        polygons.append(f if normal.dot(middles[-1] - core) > 0 else f[::-1])
    return middles


HAT_SIZE, HAT_AT = Vector((.93, 1.023, .93)), Vector((0, -.0392, .001))  # From his head, which hats are made for, to hers. As TO_HER_HEAD in cosmetic_def.gd.


def under_hat(points, polygons, places):
    """Where the points of any thick hair go under a hat. Presses it between her head and what room_under_hat() leaves, and keeps what
    lies on top on top. Below the rim it comes out again. places: point -> where its own function wants it.
    Then it is let out wherever her skin would show through."""
    to_hat = lambda p: Vector((at + place - off) / size for at, place, off, size in zip(p, PLACE, HAT_AT, HAT_SIZE))
    from_hat = lambda p: Vector(at * size + off - place for at, place, off, size in zip(p, PLACE, HAT_AT, HAT_SIZE))
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    head = [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)]
    spread = [to_hat(v) for v in body.verts]
    hers, his = BVHTree.FromPolygons(spread, head), cosmetics.bare_skull()
    with_ears = BVHTree.FromPolygons(spread, [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f)])
    rim, up, beside = cosmetics.RIM, cosmetics.HAT_UP, Vector((1e-4, 0, 0))
    press = lambda t: t / (1 + t ** 1.5) ** (1 / 1.5)  # Never quite gets to 1.
    top, lid = hers.ray_cast(rim + beside, up)[3], .163
    before = [to_hat(p) for p in points]
    pressed, most = [], {}
    for i, p in enumerate(before):
        if i in places:
            pressed.append(to_hat(places[i]))
            continue
        height = (p - rim).dot(up)
        out = p - rim - up * height
        if height > top:
            height = top + (lid - top) * press((height - top) / (lid - top))
        if out.length > 1e-6 and height > -.12:
            way = Vector((abs(out.x), out.y, out.z)).normalized()
            skin = hers.ray_cast(rim + up * height + beside, way)[3] or 0
            room = max(cosmetics.room_under_hat(height, way, his) + max(-.015 - height, 0) * 1.2, skin + .003)
            if out.length > skin:
                out *= (skin + (room - skin) * press((out.length - skin) / (room - skin))) / out.length
            most[i] = room + .002
        pressed.append(rim + up * height + out)

    middle = to_hat(MIDDLE)

    def above(p):
        """How far off her skin, or her ear."""
        way = Vector((max(abs(p.x), 1e-4), p.y, p.z)) - middle
        outside = middle + way.normalized() * .3
        far = with_ears.ray_cast(outside, -way)[3]
        return way.length - .3 + far if far else 1

    shares = [(a / 5, b / 5, (5 - a - b) / 5) for a in range(6) for b in range(6 - a)]
    spots = []  # Of every triangle that lay on her head: which points, how much of each, and how far off it should stay.
    for f in polygons:
        for t in [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]:
            for share in shares:
                far = above(sum((before[v] * s for v, s in zip(t, share)), Vector()))
                if .0015 < far < .06:
                    spots.append((t, share, min(far, .003)))
    for _ in range(40):
        moves = {}
        for t, share, far in spots:
            short = far - above(sum((pressed[v] * s for v, s in zip(t, share)), Vector()))
            if short > .0002:
                for v, s in zip(t, share):
                    if s > .15:
                        moves[v] = max(moves.get(v, 0), short * min(1, s * 1.6))
        if not moves:
            break
        for v, by in moves.items():
            way = (pressed[v] - middle).normalized()
            pressed[v] += Vector((0 if abs(pressed[v].x) < 1e-5 else way.x, way.y, way.z)) * by
            axis = rim + up * (pressed[v] - rim).dot(up)
            out = pressed[v] - axis
            if out.length > most.get(v, 1):  # It has to stay under the hat.
                pressed[v] = axis + out * (most[v] / out.length)
    return [from_hat(p) for p in pressed]


# --- Cosmetics -----------------------------------------------------------------------


def shaved():
    """The default: stubble where the hair would grow, thinning out along the hairline.
    A thin copy of the skull's own polygons, so that no skin pokes through. Past the hairline it is painted as skin."""
    # How low the hair grows, by degrees round the head as in sheet().
    turns = [-90, -60, -42, -22, -14, 12, 18, 30, 38, 47, 60, 90]
    lows = [1.478, 1.480, 1.492, 1.535, 1.582, 1.584, 1.545, 1.545, 1.578, 1.594, 1.613, 1.627]
    round_ = lambda p: math.degrees(math.atan2(p.y - MIDDLE.y, max(p.x, 0)))
    scalp = [f for f in body.faces if all(set(body.weights[v]) == {"head"} for v in f) and not ears & set(f)
             and any(body.verts[v].z > np.interp(round_(body.verts[v]), turns, lows) - .004 for v in f) and all(body.verts[v].z > 1.45 for v in f)
             and max(body.verts[v].z for v in f) > (1.6 if sum(body.verts[v].y for v in f) / len(f) > .015 else 0)]
    spots = [v.copy() for v in body.verts]

    def cut(f):
        """The part of a polygon of the forehead or temple above a line just below the hairline, so that it covers no face paint."""
        level = lambda v: spots[v].z - np.interp(round_(spots[v]), (30, 47, 60, 90), (1.538, 1.588, 1.607, 1.621))
        if min(round_(spots[v]) for v in f) < -20 or all(level(v) > 0 for v in f):
            return f
        kept = []
        for a, b in zip(f, f[1:] + f[:1]):
            if level(a) > 0:
                kept.append(a)
            if (level(a) > 0) != (level(b) > 0):
                key = frozenset((a, b))
                if key not in cuts:
                    cuts[key] = len(spots)
                    low, high = sorted((a, b), key=level)
                    share = 0, 1
                    for _ in range(20):  # The line bends, so search for where it crosses the edge.
                        spots.append(spots[low].lerp(spots[high], sum(share) / 2))
                        share = (share[0], sum(share) / 2) if level(len(spots) - 1) > 0 else (sum(share) / 2, share[1])
                        place = spots.pop()
                    spots.append(place)
                kept.append(cuts[key])
        return tuple(kept)
    cuts = {}
    scalp = [f for f in map(cut, scalp) if len(f) > 2]
    used = sorted({v for f in scalp for v in f})
    facing, uses, polygons = {v: Vector() for v in used}, {}, []
    for f in scalp:
        q = [spots[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        if normal.dot(sum(q, Vector()) / len(q) - MIDDLE) < 0:
            f, normal = f[::-1], -normal
        polygons.append(tuple(used.index(v) for v in f))
        for a, b in zip(f, f[1:] + f[:1]):
            facing[a] += normal
            uses[frozenset((a, b))] = uses.get(frozenset((a, b)), 0) + 1
    rim = {v for edge, count in uses.items() if count == 1 and any(spots[v].x > 1e-6 for v in edge) for v in edge}
    points = []
    for v in used:  # The rim lies almost on the skin, so there is no step.
        out = Vector((0 if spots[v].x < 1e-6 else facing[v].x, facing[v].y, facing[v].z)).normalized()
        points.append(spots[v] + out * ((.0015 if spots[v].z > 1.52 else 0) if v in rim else .0055))
    # A bent polygon folds in or out as it likes, and not the same on both sides of the head. These always fold out.
    folded = []
    for f in polygons:
        q = [points[v] for v in f]
        heart = sum(q, Vector()) / len(q)
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        if len(f) == 4:
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - heart).dot(normal) < ((q[1] + q[3]) / 2 - heart).dot(normal) else f
            folded += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        elif len(f) > 4:
            points.append(heart + normal * max((p - heart).dot(normal) for p in q))
            folded += [(a, b, len(points) - 1) for a, b in zip(f, f[1:] + f[:1])]
        else:
            folded.append(f)
    polygons = folded

    def paint(p, n, soft, _):
        turn = np.degrees(np.arctan2(p[:, 1] - MIDDLE.y, np.abs(p[:, 0])))
        inside = p[:, 2] - np.interp(turn, turns, lows)
        bare = np.array(cosmetics.rgb(cosmetics.SKIN[3]))
        return np.where((inside < 0)[:, None], bare, cosmetics.stubbled(p, .14 + .32 * np.clip(inside / .022, 0, 1), .9))

    return points, polygons, paint


def bob():
    """A chin-length wavy bob, swept over from a parting on her right, with more hair on her left.
    One sheet like the wolf cut's, but all the way round, as it is not the same on both sides."""
    def around(turn, down, off):
        """A spot off the head: 90 degrees is ahead, 0 her right, 180 her left, -90 or 270 behind. Then as in sheet()."""
        way = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = MIDDLE.copy()
        if down < HANG / 2:
            way = way * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))
        else:
            start.z = down - HANG
        far = skull.ray_cast(start + Vector((1e-4, 0, 0)), Vector((abs(way.x), way.y, way.z)))[3] or 0
        return start + way * (max(far, .088 if down > HANG / 2 else 0) + off)

    front, crown = Vector((.024, .098, .045)), Vector((.012, -.034, .120))  # The ends of the parting, from the middle of the head.
    COUNT, ROWS = 27, 10
    grid, points = [], []
    for i in range(-1, COUNT + 1):
        edge = i in (-1, COUNT)  # An extra column at each end turns in to the skin beside the face.
        n = min(max(i, 0), COUNT - 1)
        to = 46 - 268 * n / (COUNT - 1)  # From beside her right eye, round the back, to beside her left.
        left = to < -90
        along = min(1, (COUNT - 1 - n if left else n) / 9)  # The same spots from both sides, so the parting closes.
        root = front.lerp(crown, along)
        ear = Vector((math.cos(math.radians(to)) * .99, math.sin(math.radians(to)) * .99, .14))
        full = 1.16 if left else 1
        # Every other column stands out, some more than others, which makes the locks.
        ridge = (1 if n % 2 else -1) * (.75 + .45 * math.sin(n * 2.4))
        end = 1.446 + .010 * math.sin(n * 1.7) - .009 * ridge + (.016 if n in (0, COUNT - 1) else 0) - (.006 if left else 0)
        line = []
        for row, (share, down, off, stand) in enumerate((
                (0, None, .003 + .019 * min(1, along * 2.5), 0), (.36, None, .032, .002), (.72, None, .038, .004), (1, 8, .034, .005),
                (1, HANG + 1.548, .033, .006), (1, HANG + 1.512, .036, .007), (1, HANG + 1.478, .036, .008), (1, HANG + end, .032, .012),
                (1, HANG + end + .007, .010, .004), (1, HANG + 1.520, -.003, 0))):
            # Waves run down the hair, in and out and from side to side, a little later on each lock.
            swing = min(1, row / 3) * (row < 8)
            wave = math.sin(row * 1.75 + n * .33)
            turn = to
            if down is None:  # Combed straight from the parting to the side.
                fold = max(0, 1 - (COUNT - 1 - n) / 4)  # On her left it crosses the middle and the corner of the forehead, and folds there.
                way = root.normalized().lerp(ear.normalized(), share + (0, -.18, -.27)[row] * fold)
                turn, down = math.degrees(math.atan2(way.y, way.x)), math.degrees(math.asin(way.normalized().z))
            turn += 5.5 * swing * math.cos(row * 1.75 + n * .33)
            away = off * (full if 0 < row < 8 else 1) + stand * ridge + .0075 * wave * swing
            if n in (0, COUNT - 1) and row:  # Beside the forehead it grows out of the skin as a wedge.
                away *= (.22, .28, .45)[row - 1] if row < 4 else .72
            elif n in (1, COUNT - 2) and 0 < row < 4:
                away *= (.62, .68, .82)[row - 1]
            if edge and row:
                turn, away = turn + (-2 if i < 0 else 2), -.012 if row > 3 else -.002
            line.append(len(points))
            points.append(around(turn, down, away))
        grid.append(line)
    polygons = []
    for right, other in zip(grid, grid[1:]):
        for k in range(ROWS - 1):
            f = [right[k], other[k], other[k + 1], right[k + 1]]
            q = [points[v] for v in f]
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - MIDDLE).length < ((q[1] + q[3]) / 2 - MIDDLE).length else f
            for three in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
                q = [points[v] for v in three]
                if (q[1] - q[0]).cross(q[2] - q[0]).length > 1e-9:
                    polygons.append(three)

    # Where every spot of the sheet lies on it: across, in columns, and down, in rows.
    spread = np.array([[list(points[v]) for v in line] for line in grid])
    STEPS = 5
    places = []
    for c in range((len(grid) - 1) * STEPS + 1):
        for d in range((ROWS - 1) * STEPS + 1):
            u, v = c / STEPS, d / STEPS
            i, k = min(int(u), len(grid) - 2), min(int(v), ROWS - 2)
            x, y = u - i, v - k
            places.append((spread[i, k] * (1 - x) * (1 - y) + spread[i + 1, k] * x * (1 - y) + spread[i, k + 1] * (1 - x) * y + spread[i + 1, k + 1] * x * y, u, v))
    tree = KDTree(len(places))
    for number, (spot, _, _) in enumerate(places):
        tree.insert(spot, number)
    tree.balance()

    def paint(p, n, soft, _):
        # Strands follow the waves down the sheet: dark by the parting and in the dips, shining over the bend, lighter at the tips.
        near = [places[tree.find(spot)[1]] for spot in p]
        u, v = np.array([place[1] for place in near]), np.array([place[2] for place in near])
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        strand = np.floor(u * 2.5)
        tone = 1 + (chance(strand, 1) > .64).astype(int) - (chance(strand, 2) > .84)
        tone += (v > 1.7 + .5 * chance(strand, 3)) & (v < 2.7 + .6 * chance(strand, 4)) & (chance(strand, 8) > .2)
        tone += (v > 5.2 + 1.2 * chance(strand, 5)) & (chance(strand, 7) > .35)
        tone -= v < .30 + .35 * chance(strand, 6)
        return cosmetics.dye(cosmetics.HAIR, np.where(v > 7.4, 0, np.clip(tone, 0, 3)))

    return points, polygons, paint, [False] * len(polygons), None, None, None, None, False


def long_locks(add, coil=1, lengths=(1.065, 1.085, 1.130)):
    """Five locks down the back, in two parts each, so that they swing. Returns where each part is hinged."""
    hinges = {}
    for number, (x, end) in enumerate(zip((0, .050, .094), lengths)):
        top, middle = 1.500, 1.300
        for lower in (False, True):
            start, stop = (middle + .012, end) if lower else (top, middle)
            wide = (.036, .040, .034, .015) if lower else (.026, .036, .040, .037)
            rings = []
            for k, w in enumerate(wide):
                z = start + (stop - start) * k / 3
                tucked = number == 2 and not lower and k == 0  # Under the rest, or its top sticks out beside the head.
                w *= .4 if tucked else 1
                turn = z * 32 + number * 2.3  # Each lock coils its own way.
                at = Vector((x * (.55 if tucked else .86 + .5 * (top - z)) + (.017 * coil * math.sin(turn) if number else 0), float(np.interp(z, (1.10, 1.33, 1.44, 1.50), (-.134, -.146, -.126, -.106))) + .010 * coil * math.cos(turn) - (.004 if number == 1 else 0), z))
                if number:
                    rings.append([at + Vector((math.cos(turn * .5 + a) * w, math.sin(turn * .5 + a) * w * .62, 0)) for a in (0, math.pi / 2, math.pi, math.pi * 1.5)])
                else:
                    rings.append([at + Vector((0, w * .6, 0)), at + Vector((w, 0, 0)), at + Vector((0, -w * .6, 0))])
            add(rings, (number, lower), cap=True)
            hinges[number, lower] = Vector((x, -.106 if not lower else -.142, start))
    return hinges


def swinging(owner, spots, hinges):
    """The parts that swing, for build(). owner tells which part a polygon belongs to, and spots where its middle is.
    Every lock has an upper and a lower part, (number, False) and (number, True). One can hang from a "root", that changes shape under a hat."""
    centres = np.array(spots)
    part_at = lambda at: owner[int(np.argmin(np.linalg.norm(centres - [abs(at.x), at.y, at.z], axis=1)))]
    dangles = []
    for number in sorted({number for number, _ in hinges}):
        name = f"curl_{number}" if number < 3 else "braid"
        for title, s in (("curl", 0),) if number == 0 else ((name + "_r", 1), (name + "_l", -1)):
            for lower in ("root", False, True):
                if at := hinges.get((number, lower)):
                    ends = {"root": "_root", False: "", True: "_end"}
                    above = None if lower == "root" else title if lower else title + "_root" if (number, "root") in hinges else None
                    dangles.append((title + ends[lower], lambda here, own=(number, lower), s=s: part_at(here) == own and here.x * s >= 0,
                                    Vector((at.x * s, at.y, at.z)) if s else at, above, *([True] if lower == "root" else [])))
    return dangles


def loose_hair():
    columns = [90, 74, 60, 48, 36, 20, 2, -18, -42, -66, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.568, 1.526, 1.492, 1.446, 1.452, 1.424, 1.436]
    locks = []
    for i, end in enumerate(ends):
        wave = .002 if i % 2 else -.002
        if end > 1.56:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .032), (62, .027), (angle(.45), .020 + wave), (angle(.72), .0125 + wave * .5), (angle(.90), .0055), (low, .0024), (low - 1, -.006)])  # It grows out of the skin as a wedge. The edge itself lies just above, as the skin folds differently on each side.
        else:
            locks.append([(90, .032), (62, .031), (34, .030 + wave), (8, .025 - wave * 2), (HANG + (1.560 + end) / 2, .031 + wave * 3), (HANG + end, .032 - wave * 2.5), (HANG + end + .012, .004)])
    return sheet(columns, locks)


def cascading_waves():
    """Parted curtains, a pair of loose spirals over the shoulders and five waves down to the waist."""
    points, polygons = loose_hair()
    crown = len(points)
    # A narrow part and a little lift on either side of it.
    for p in points:
        if p.z > 1.60:
            p.z += min(1, (p.z - 1.60) / .055) * float(np.interp(p.x, (0, .026, .066), (-.008, .009, .004)))

    # Ribbons in millimetres. The broad face rolls away from the part and flicks out at the temple.
    def sweep(path, out):
        centres = [Vector(row[:3]) / 1000 for row in path]
        rings = []
        for i, (at, (_, _, _, w, d)) in enumerate(zip(centres, path)):
            along = (centres[min(i + 1, len(path) - 1)] - centres[max(i - 1, 0)]).normalized()
            across = along.cross(Vector(out)).normalized()
            face = across.cross(along)
            rings.append([at + (across * (u * w) + face * (v * d)) / 1000
                          for u, v in ((-1, 0), (-.4, .90), (.28, 1), (1, 0), (0, -1))])
        tube(points, polygons, rings, cap=True)

    sweep([(10, 10, 1677, 7, 5), (34, 29, 1681, 22, 11), (65, 36, 1659, 29, 14),
           (88, 32, 1622, 32, 15), (100, 14, 1582, 26, 12), (106, -10, 1557, 19, 10),
           (99, -38, 1532, 11, 6), (85, -65, 1521, 1, 1)], (.6, 1, .55))
    sweep([(9, 38, 1653, 5, 5), (18, 63, 1655, 15, 12), (35, 81, 1632, 23, 13),
           (60, 77, 1600, 24, 13), (86, 62, 1578, 20, 11), (105, 39, 1563, 14, 8),
           (110, 20, 1544, 8, 5), (104, 8, 1529, 1, 1)], (.34, 1, .55))
    sweep([(16, 56, 1645, 5, 4), (19, 80, 1626, 9, 7), (31, 88, 1605, 11, 6),
           (49, 84, 1591, 9, 5), (61, 73, 1575, 1, 1)], (0, 1, .4))
    sweep([(74, 49, 1595, 5, 4), (96, 47, 1584, 7, 4), (113, 39, 1576, 5, 3),
           (127, 27, 1560, 3, 2), (128, 17, 1547, .6, .5)], (.4, 1, .3))
    # A curl behind the ear bridges the crown and the moving hair.
    ear_curl = len(points)
    sweep([(72, -46, 1604, 9, 7), (95, -58, 1568, 23, 13), (100, -67, 1521, 29, 19),
           (92, -76, 1488, 24, 16), (96, -92, 1452, 22, 14), (110, -103, 1418, 9, 6),
           (110, -112, 1394, 1, 1)], (1, -.3, .1))

    loose, owner, spots, hinges = [False] * len(polygons), {}, [], {}

    def fall(part, rows):
        # Each row is the centre and two radii. Only half of the central wave is needed.
        rings = []
        for i, (x, y, z, width, depth) in enumerate(rows):
            # Roll the section around the upturned tip so it doesn't fold back through itself.
            tilt = 0
            if part[0] and i >= len(rows) - 4:
                dx, _, dz = Vector(rows[min(i + 1, len(rows) - 1)][:3]) - Vector(rows[i - 1][:3])
                tilt = math.atan2(dx, -dz)
            across = Vector((math.cos(tilt), 0, math.sin(tilt))) * width
            angles = (90, 45, 0, -45, -90) if not part[0] else range(0, 360, 60)
            rings.append([(Vector((x, y + depth * math.sin(math.radians(a)), z)) + across * math.cos(math.radians(a))) / 1000 for a in angles])
        hinges.setdefault(part, Vector(rows[0][:3]) / 1000)
        middles = tube(points, polygons, rings, cap=True)
        owner.update({len(spots) + i: part for i in range(len(middles))})
        spots.extend(middles)
        loose.extend([True] * len(middles))

    # Overlap each hinge on the inward bend so the joint stays buried as the ends swing.
    fall((0, False), [(0, -119, 1500, 37, 26), (0, -140, 1450, 57, 37), (0, -164, 1388, 60, 38),
                      (0, -158, 1337, 51, 38), (0, -145, 1285, 46, 34), (0, -151, 1256, 38, 27)])
    fall((0, True), [(0, -146, 1298, 43, 29), (0, -159, 1249, 54, 36), (0, -174, 1196, 60, 39),
                     (0, -164, 1144, 50, 32), (0, -134, 1098, 38, 27), (0, -125, 1052, 23, 19),
                     (0, -142, 1018, 13, 11), (0, -166, 1004, 1, 1)])
    fall((1, False), [(47, -108, 1500, 29, 20), (61, -127, 1454, 43, 35), (80, -145, 1405, 50, 40),
                      (72, -149, 1356, 48, 42), (46, -139, 1308, 46, 39), (39, -139, 1270, 37, 32)])
    fall((1, True), [(47, -138, 1310, 41, 35), (43, -142, 1266, 49, 39), (68, -158, 1225, 52, 42),
                     (85, -164, 1175, 48, 38), (70, -154, 1126, 41, 34), (41, -148, 1085, 33, 28),
                     (36, -158, 1052, 20, 19), (53, -175, 1028, 12, 11), (76, -181, 1027, 1, 1)])
    fall((2, False), [(73, -80, 1484, 19, 16), (93, -93, 1445, 34, 32), (115, -103, 1401, 38, 34),
                      (120, -116, 1355, 43, 37), (102, -119, 1317, 41, 37), (88, -114, 1277, 35, 28)])
    fall((2, True), [(99, -117, 1321, 31, 27), (91, -118, 1280, 39, 35), (107, -125, 1239, 46, 38),
                     (134, -132, 1194, 40, 36), (130, -126, 1153, 32, 30), (109, -118, 1119, 24, 23),
                     (106, -119, 1087, 15, 13), (124, -133, 1072, 8, 7), (143, -141, 1086, 1, 1)])
    # The shoulder locks sweep forwards over the collar, turn in, then curl out again.
    fall((3, False), [(84, -26, 1536, 14, 12), (96, -17, 1495, 28, 22), (104, -3, 1450, 35, 27),
                      (109, 20, 1410, 37, 28), (104, 47, 1376, 35, 27), (84, 75, 1356, 30, 25),
                      (72, 97, 1335, 26, 22), (79, 118, 1314, 24, 20), (102, 131, 1294, 24, 18),
                      (111, 139, 1272, 19, 15), (103, 144, 1251, 13, 11), (84, 145, 1246, 8, 7), (70, 145, 1260, 1, 1)])
    fall((3, False), [(90, -3, 1477, 11, 9), (105, 18, 1424, 20, 17), (92, 52, 1382, 21, 17),
                      (66, 81, 1362, 15, 13), (53, 105, 1342, 10, 8), (54, 118, 1322, 6, 5), (66, 130, 1311, 1, 1)])

    def paint(p, n, soft, swings):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        nx = n[:, 0] * np.sign(p[:, 0])
        turn = np.arctan2(y - MIDDLE.y, x)
        # The curtains fan out over the brow. Carry the highlights round to the sides.
        front = (y > .012) & (z > 1.525)
        comb = np.where(front, x + .82 * (z - 1.60), .105 * turn + .013 * np.sin(32 * z))
        ridge = np.cos(comb * 134 + .9 * np.sin(comb * 55))
        light = nx * np.cos(turn) + n[:, 1] * np.sin(turn) + .7 * n[:, 2]
        tone = 1 + (ridge + .6 * light > .58).astype(int) - ((ridge < -.95) | (light < .1))
        tone += (np.abs(z - 1.636 + 3 * x * x) < .016) & (light > .5) & (ridge > -.25)
        tone -= (x < .009) & (y > -.03) & (z > 1.608)
        # Keep the short curls over the shoulders bright on their outward bends.
        phase = (z - 1.276) * 46
        flow = (x - .019 * np.cos(phase)) * 130
        streak = np.cos(flow + .55 * np.sin(flow * .61))
        facing = n[:, 1] + .38 * nx
        curl = 1 + (streak + facing > .91).astype(int) - ((facing < -.10) | (streak < -.96))
        curl += (np.cos(phase + .65 * np.sin(flow)) > .7) & (facing > .55) & (streak > -.34)

        # Sweep across the joins between the moving locks. Stagger the bends on either side
        # and let the smaller strands fade in and out, so no stripe runs the full length.
        side = p[:, 0]
        bend = (z - 1.18) * 29 + .65 * np.sin(side * 26 + .6)
        drift = .016 * np.sin(bend + side * 11) + .007 * np.sin(z * 46 - side * 19)
        across = np.where(swings, side, .116 * np.arctan2(side, MIDDLE.y - y))
        strand = (across - drift) * 153 + .65 * np.sin(across * 67 + z * 34)
        fine = np.sin(1.83 * strand + z * 23)
        brush = .45 * np.cos(strand) + .32 * fine + .38 * np.cos(bend + strand * .22)
        light = -soft[:, 1] + 4 * side * soft[:, 0] + .5 * soft[:, 2]
        back = 1 + (brush + .44 * light > .50).astype(int) - ((light < -.12) | (brush < -.96))
        back += (brush > .77) & (light > .5)
        # Carry the strands around the sides and underneath the moving locks. Keep the
        # deepest shade between strands, with just a few lighter tips on the exposed bends.
        behind = y < -.048
        inside = swings & np.where(behind, (n[:, 1] > -.12) | (light < -.12), n[:, 1] < .18)
        # Measure across each curl relative to its path as it comes over the shoulder.
        shoulder = np.interp(z, (1.25, 1.31, 1.36, 1.41, 1.50), (.145, .118, .070, .020, -.017))
        edge = y + .117 + .012 * np.cos(bend)
        under = np.where(behind, strand * .75 + 148 * edge, flow * .76 - 154 * (y - shoulder))
        wave = np.where(behind, bend, phase)
        glint = .63 * np.cos(under + .7 * np.sin(wave)) + .37 * np.sin(1.7 * under + wave)
        shadow = (glint > -.16).astype(int) + (glint > .52)
        outer = np.where(behind, back, np.where(swings, curl, tone))
        return cosmetics.dye(cosmetics.HAIR, np.where(inside, shadow, outer))

    fitted = under_hat(points, polygons, {})
    # Let the sheet flare over the ear, then tuck the curl below the rim. Pressing the
    # curl against the ear would stretch its root up through close-fitting hats.
    for i, p in enumerate(points[:crown]):
        if p.x > .110 and 1.50 < p.z < 1.54:
            fitted[i].x += .005
    for i in range(ear_curl, ear_curl + 5):
        fitted[i] = Vector((.084, -.050, 1.563)) + (points[i] - Vector((.072, -.046, 1.604))) * .5
        fitted[i + 5] = Vector((.094, -.055, 1.542)) + (points[i + 5] - Vector((.095, -.058, 1.568))) * .7
    return points, polygons, paint, loose, None, fitted, swinging(owner, spots, hinges)


def long_straight():
    """Plain, mostly straight center-parted hair just longer than shoulder length."""
    points, polygons = loose_hair()
    crown = len(points)
    for p in points:
        if p.z > 1.60:
            p.z += min(1, (p.z - 1.60) / .055) * float(np.interp(p.x, (0, .025, .065), (-.007, .007, .003)))

    def sweep(path, out):
        centres = [Vector(row[:3]) / 1000 for row in path]
        rings = []
        for i, (at, (_, _, _, w, d)) in enumerate(zip(centres, path)):
            along = (centres[min(i + 1, len(path) - 1)] - centres[max(i - 1, 0)]).normalized()
            across = along.cross(Vector(out)).normalized()
            face = across.cross(along)
            rings.append([at + (across * (u * w) + face * (v * d)) / 1000
                          for u, v in ((-1, 0), (-.4, .90), (.28, 1), (1, 0), (0, -1))])
        tube(points, polygons, rings, cap=True)

    # Airy center-parted curtains sweeping outward off the forehead and blending into the front edge of the side mass.
    sweep([(10, 14, 1676, 6, 4), (36, 30, 1676, 20, 10), (66, 32, 1650, 26, 12),
           (88, 22, 1608, 28, 13), (98, 6, 1556, 28, 13), (100, 2, 1498, 27, 13),
           (96, 8, 1442, 23, 12), (90, 14, 1396, 16, 10), (84, 18, 1356, 1, 1)], (.55, 1, .45))
    # Subtle outer face-framing sweep keeping brows, eyes, and cheeks completely open.
    sweep([(14, 42, 1652, 5, 4), (30, 62, 1644, 13, 8), (52, 62, 1614, 16, 9),
           (70, 48, 1574, 17, 9), (80, 32, 1528, 15, 8), (82, 18, 1478, 12, 7),
           (78, 10, 1432, 7, 5), (72, 6, 1396, 1, 1)], (.38, 1, .42))
    # Full bridge behind the cheek/ear so the side of the head reads seamlessly into the back drape.
    ear_bridge = len(points)
    sweep([(74, -18, 1614, 11, 8), (94, -30, 1568, 28, 16), (100, -40, 1516, 32, 18),
           (100, -46, 1466, 29, 17), (96, -50, 1422, 20, 12), (90, -54, 1390, 1, 1)], (1, -.2, .1))

    loose, owner, spots, hinges = [False] * len(polygons), {}, [], {}

    def fall(part, rows):
        rings = []
        for x, y, z, width, depth in rows:
            angles = (90, 45, 0, -45, -90) if not part[0] else range(0, 360, 60)
            rings.append([Vector((x + width * math.cos(math.radians(a)),
                                  y + depth * math.sin(math.radians(a)), z)) / 1000 for a in angles])
        hinges.setdefault(part, Vector(rows[0][:3]) / 1000)
        middles = tube(points, polygons, rings, cap=True)
        owner.update({len(spots) + i: part for i in range(len(middles))})
        spots.extend(middles)
        loose.extend([True] * len(middles))

    # One continuous straight curtain down the back and behind the shoulders, just past shoulder length.
    fall((0, False), [(0, -119, 1500, 40, 24), (0, -128, 1450, 54, 28), (0, -132, 1395, 56, 27),
                      (0, -129, 1345, 46, 21), (0, -124, 1308, 20, 10), (0, -121, 1294, 1, 1)])
    fall((1, False), [(46, -108, 1500, 32, 19), (56, -118, 1452, 42, 25), (60, -122, 1398, 44, 25),
                      (56, -120, 1348, 36, 19), (52, -114, 1315, 16, 9), (49, -111, 1302, 1, 1)])
    fall((2, False), [(74, -80, 1490, 24, 16), (90, -86, 1446, 34, 23), (96, -90, 1396, 36, 23),
                      (94, -88, 1350, 28, 18), (88, -82, 1322, 13, 8), (85, -79, 1310, 1, 1)])
    # Single fuller side drape deep enough to wrap smoothly from behind the ear onto the front of the shoulder.
    fall((3, False), [(88, -28, 1524, 24, 28), (100, -24, 1480, 32, 39), (104, -18, 1434, 34, 43),
                      (100, -14, 1388, 30, 38), (94, -10, 1350, 22, 28), (88, -6, 1324, 12, 15),
                      (84, -4, 1312, 1, 1)])

    def paint(p, n, soft, swings):
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        nx = n[:, 0] * np.sign(p[:, 0])
        turn = np.arctan2(y - MIDDLE.y, x)
        # Front curtains fan gently outward off the part with soft sheen around the curve of the head.
        front = (y > .004) & (z > 1.525)
        comb = np.where(front, x + .76 * (z - 1.60), .108 * turn + .009 * np.sin(26 * z))
        ridge = np.cos(comb * 136 + .75 * np.sin(comb * 54))
        light = nx * np.cos(turn) + n[:, 1] * np.sin(turn) + .7 * n[:, 2]
        tone = 1 + (ridge + .6 * light > .58).astype(int) - ((ridge < -.94) | (light < .10))
        tone += (np.abs(z - 1.635 + 2.8 * x * x) < .016) & (light > .50) & (ridge > -.24)
        tone -= (x < .009) & (y > -.03) & (z > 1.608)

        # Smooth, staggered waves sweeping across the locks down the back and sides (gentler than Cascading Waves).
        side = p[:, 0]
        bend = (z - 1.29) * 23 + .55 * np.sin(side * 24 + .5)
        drift = .012 * np.sin(bend + side * 10) + .005 * np.sin(z * 38 - side * 16)
        across = np.where(swings, side, .114 * np.arctan2(side, MIDDLE.y - y))
        strand = (across - drift) * 150 + .55 * np.sin(across * 64 + z * 28)
        fine = np.sin(1.80 * strand + z * 20)
        brush = .46 * np.cos(strand) + .32 * fine + .32 * np.cos(bend + strand * .20)
        b_light = -soft[:, 1] + 3.8 * side * soft[:, 0] + .5 * soft[:, 2]
        back = 1 + (brush + .44 * b_light > .50).astype(int) - ((b_light < -.12) | (brush < -.95))
        back += (brush > .76) & (b_light > .50)

        # Carry layered strand detail around the sides and underneath the moving hair.
        behind = y < -.042
        inside = swings & np.where(behind, (n[:, 1] > -.12) | (b_light < -.12), n[:, 1] < .16)
        edge = y + .112 + .010 * np.cos(bend)
        under = strand * .75 + 142 * edge
        glint = .63 * np.cos(under + .6 * np.sin(bend)) + .37 * np.sin(1.7 * under + bend)
        shadow = (glint > -.16).astype(int) + (glint > .52)
        side_flow = 1 + (brush + .48 * (n[:, 1] + .42 * nx) > .56).astype(int) - ((n[:, 1] < -.10) | (brush < -.95))
        side_flow += (np.cos(bend + .55 * np.sin(strand * .6)) > .72) & (n[:, 1] + .4 * nx > .50) & (brush > -.30)
        outer = np.where(behind, back, np.where(swings, side_flow, tone))
        return cosmetics.dye(cosmetics.HAIR, np.where(inside, shadow, outer))

    fitted = under_hat(points, polygons, {})
    for i, p in enumerate(points[:crown]):
        if p.x > .108 and 1.50 < p.z < 1.54:
            fitted[i].x += .005
    for i in range(ear_bridge, ear_bridge + 5):
        fitted[i] = Vector((.084, -.024, 1.563)) + (points[i] - Vector((.074, -.018, 1.614))) * .5
        fitted[i + 5] = Vector((.092, -.030, 1.542)) + (points[i + 5] - Vector((.094, -.030, 1.568))) * .7
    return points, polygons, paint, loose, None, fitted, swinging(owner, spots, hinges)


def half_up():
    """Swept back off the face into a twist from temple to temple, with long loose curls down the back.
    The curls are five locks of two lengths, each hinged at its top so that it swings: see half_up.tscn."""
    points, polygons = loose_hair()
    loose, owner, spots = [False] * len(polygons), {}, []

    def add(rings, part=None, cap=False):
        middles = tube(points, polygons, rings, cap)
        loose.extend([part is not None] * len(middles))
        if part is not None:
            owner.update({len(spots) + i: part for i in range(len(middles))})
            spots.extend(middles)

    # The twist: a rope lying on the hair, thick and thin by turns, dipping a little to the middle of the back.
    path = []
    for step in range(9):
        turn, height = 34 - 124 * step / 8, 1.618 - .050 * (step / 8) ** 1.5
        round_ = Vector((0 if step == 8 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = Vector((1e-4, MIDDLE.y, height))
        path.append((Vector((0, MIDDLE.y, height)) + round_ * (skull.ray_cast(start, round_)[3] + .018 + .010 * min(1, step / 3)), round_))
    rings = []
    for step, (at, out) in enumerate(path):
        thick = (.004, .010, .010, .017, .013, .021, .015, .024, .018)[step]
        rings.append([at + out * thick * .7, at + Vector((0, 0, thick)), at - out * thick, at - Vector((0, 0, thick))])
    add(rings)

    # A curl in front of each ear.
    add([[(.078 + .006 * math.sin(k * 1.9) + dx * w, .026 + .006 * math.cos(k * 1.9) + dy * w, 1.606 - .038 * k) for dx, dy in ((1, 0), (-.4, .9), (-.5, -.8))]
          for k, w in enumerate((.004, .009, .010, .009, .002))])

    dangles = swinging(owner, spots, long_locks(add))
    rope = np.array([at for at, _ in path])

    def paint(p, n, soft, swings):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        column, row = np.floor(side * cosmetics.DENSITY + .5), np.floor(z * cosmetics.DENSITY + .5)
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        turn = np.arctan2(ahead - MIDDLE.y, side)
        dip = 1.618 - .050 * np.clip((math.radians(34) - turn) / math.radians(124), 0, 1) ** 1.5
        # Above the twist the strands run back to it.
        lock = np.floor(np.arctan2(z - 1.555, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 + (chance(lock, 1) > .55).astype(int) - (chance(lock, 2) > .74) + ((z > 1.640) & (z < 1.668) & (chance(lock, 3) > .3))
        # The twist: slanting strands.
        near = np.linalg.norm(here[:, None] - rope[None], axis=2).min(1)
        twist = ~swings & (near < .024) & (np.abs(z - dip) < .020) & (np.abs(turn) < 9)
        along = np.floor((-turn * .115 + (z - dip) * .9) * cosmetics.DENSITY)
        tone = np.where(twist, np.choose(np.mod(along, 5).astype(int), [0, 2, 3, 2, 1]), tone)
        # Below it and in the curls: wavy strands, shining where they turn outwards.
        around = np.where(swings, side, (turn + np.pi / 2) * .115)  # From the middle of the back, so the waves run on from the hair above.
        strand = np.floor((around + .013 * np.sin(z * 34 + 2)) * cosmetics.DENSITY / 1.7 + (p[:, 0] < 0) * 40)
        shine = np.sin(z * 34 + 2 + chance(strand, 5) * 1.5) > .55
        falling = 1 + (chance(strand, 6) > .60).astype(int) - (chance(strand, 7) > .72) + (shine & (chance(strand, 8) > .3)) - (swings & (n[:, 1] > .35))
        tone = np.where(swings | (~twist & (z <= dip)), falling, tone)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        return cosmetics.dye(cosmetics.HAIR, np.where(~swings & ~twist & (out < -.1), 0, np.clip(tone, 0, 3)))

    return points, polygons, paint, loose, None, None, dangles


def plait(points, polygons, path, wide, long, strands):
    """A braid along a path of (place, which way is out): strands that slant in to the middle from either side by turns.
    Adds (the two ends of its ridge, way out, how wide) for each strand to strands, for painting."""
    lengths = [0]
    for (a, _), (b, _) in zip(path, path[1:]):
        lengths.append(lengths[-1] + (b - a).length)

    def at(t, over, off):
        """A spot this far along, this far to the side, this far out."""
        t = min(max(t, 0), lengths[-1])
        k = next(k for k in range(len(path) - 1) if t <= lengths[k + 1] + 1e-9)
        share = (t - lengths[k]) / (lengths[k + 1] - lengths[k])
        ahead = (path[k + 1][0] - path[k][0]).normalized()
        out = path[k][1].lerp(path[k + 1][1], share)
        out = (out - ahead * out.dot(ahead)).normalized()
        spot = path[k][0].lerp(path[k + 1][0], share) + ahead.cross(out) * over + out * off
        return Vector((max(spot.x, 0), spot.y, spot.z)), out

    for number in range(-1, max(1, round(lengths[-1] / long * 2 - 1))):
        s, t = 1 if number % 2 else -1, number * long / 2
        if t + .8 * long < 0:
            continue
        # Four corners lying on the head, and a ridge along the middle, so that each is a rounded roll.
        outline = ((-.20, .66, 0), (.42, 1.08, -.1), (1.18, .16, .05), (.46, -.30, .05), (.16, .56, .42), (.76, .22, .46))
        first = len(points)
        points += [at(t + along * long, s * over * wide, off * wide)[0] for along, over, off in outline]
        top, out = at(t + .46 * long, s * .39 * wide, .44 * wide)
        strands.append((points[first + 4], points[first + 5], out, wide))
        for f in ((0, 1, 4), (1, 5, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (3, 0, 4)):
            f = tuple(first + k for k in f)
            q = [points[v] for v in f]
            normal = (q[1] - q[0]).cross(q[2] - q[0])
            if normal.length > 1e-9:
                polygons.append(f if normal.dot(out) > 0 else f[::-1])


def braided_bun():
    """Smoothed back, with a braid from each temple running into a low bun of braids at the nape, and a silver pin over it."""
    columns = [90, 74, 60, 47, 30, 10, -12, -32, -56, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.584, 1.578, 1.560, 1.505, 1.480, 1.476]
    locks = []
    for i, end in enumerate(ends):
        wave = .0015 if i % 2 else -.0015
        if end > 1.54:
            low = math.degrees(math.atan2(end - MIDDLE.z, .105))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .028), (62, .024), (angle(.38), .020 + wave), (angle(.68), .0125 + wave * .5), (angle(.88), .0055), (low, .0024), (low - 1, -.006)])
        else:
            locks.append([(90, .028), (62, .026), (34, .025 + wave), (4, .020 + wave), (HANG + 1.535, .015), (HANG + end + .010, .006), (HANG + end, -.003)])
    points, polygons = sheet(columns, locks, 0)
    plain = len(polygons)

    def on_head(turn, height, off):
        round_ = Vector((0 if turn == -90 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
        start = Vector((0, MIDDLE.y, height))
        return start + round_ * (skull.ray_cast(start + Vector((1e-4, 0, 0)), round_)[3] + off), round_

    # The bun: a dark lump with three braids laid across it, one above the other.
    heart, ring = Vector((0, -.106, 1.500)), []
    for size, back in ((1, -.026), (.80, .036)):
        ring.append([len(points) + k for k in range(5)])
        points += [heart + Vector((math.cos(math.radians(90 - 45 * k)) * .080 * size if k in (1, 2, 3) else 0, -back, math.sin(math.radians(90 - 45 * k)) * .066 * size)) for k in range(5)]
    points.append(heart + Vector((0, -.052, 0)))
    for k in range(4):
        for f in ((ring[0][k], ring[0][k + 1], ring[1][k + 1], ring[1][k]), (ring[1][k], ring[1][k + 1], len(points) - 1)):
            q = [points[v] for v in f]
            polygons.append(f if (q[1] - q[0]).cross(q[2] - q[0]).dot(sum(q, Vector()) / len(q) - heart) > 0 else f[::-1])
    strands = []
    for z, back, wide, up in ((1.546, -.144, .070, .4), (1.503, -.159, .080, 0), (1.460, -.142, .066, -.5)):
        path = [(Vector((x, back + x * x * 7, z + x * x * 1.6)), Vector((x * 8, -1, up)).normalized()) for x in (0, wide / 3, wide * 2 / 3, wide)]
        plait(points, polygons, path, .0250, .056, strands)
    # From the temple, over the ear and down into the bun.
    sides = [on_head(*at) for at in ((46, 1.617, .003), (34, 1.612, .010), (18, 1.606, .017), (0, 1.598, .019), (-18, 1.582, .021), (-36, 1.562, .021), (-52, 1.545, .014))]
    plait(points, polygons, sides, .0165, .044, strands)
    braids = len(polygons)

    # Loose curls: one in front of the ear and one at the nape.
    for x, y, top, size in ((.079, .022, 1.600, .0075), (.068, -.086, 1.500, .0060)):
        tube(points, polygons, [[(x + .010 * math.sin(k * 2.1) + dx * w * size, y + .008 * math.cos(k * 2.1) + dy * w * size, top - (.030 if y > 0 else .020) * k) for dx, dy in ((1, 0), (-.5, .9), (-.5, -.9))]
                                for k, w in enumerate((.6, 1.1, 1.2, 1.1, .9, .2))])
    curls = len(polygons)

    # The pin: a rod through the hair, and a knot of silver loops on it.
    def pinned(x, z, off):
        start = Vector((x, MIDDLE.y, z))
        return Vector((x, start.y - (skull.ray_cast(start + Vector((1e-4, 0, 0)), Vector((0, -1, 0)))[3] + off), z))
    pin = Vector((0, 0, 1.588))
    tube(points, polygons, [[pinned(x, pin.z + .12 * x, .026) + Vector((0, dy, dz)) * w for dy, dz in ((-.003, 0), (.002, .003), (.002, -.003))]
                            for x, w in ((0, 1), (.045, 1), (.074, .5))], cap=True)
    for x, wide, tall, off, around in ((0, .015, .019, .034, (90, 45, 0, -45, -90)), (.023, .018, .012, .031, (180, 120, 60, 0, -60, -120, -180))):
        first = len(points)  # Loops that overlap: half of the one in the middle, and a whole one beside it.
        for turn in around:
            for size in (1, .58):
                across = math.cos(math.radians(turn)) * wide * size
                points.append(pinned(x + (0 if abs(turn) == 90 else across), pin.z + .004 + math.sin(math.radians(turn)) * tall * size, off))
        for k in range(len(around) - 1):
            f = tuple(first + 2 * k + i for i in (0, 2, 3, 1))
            q = [points[v] for v in f]
            polygons.append(f if (q[1] - q[0]).cross(q[2] - q[0]).y < 0 else f[::-1])
    second = [plain <= i < braids or i >= curls for i in range(len(polygons))]
    starts, stops, ways, wides = (np.array(part) for part in zip(*strands))

    def paint(p, n, soft, braided):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        # Strands run back over the head and down towards the bun.
        lock = np.floor(np.arctan2(z - 1.530, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 + (chance(lock, 1) > .55).astype(int) - (chance(lock, 2) > .74) + ((z > 1.632) & (z < 1.662) & (chance(lock, 3) > .3))
        turn = np.arctan2(ahead - MIDDLE.y, side)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        tone = np.where(~braided & (out < -.1), 0, tone)
        # Braids: each strand shines along its top and darkens to its edges.
        ridge = stops - starts
        t = np.clip(((here[:, None] - starts) * ridge).sum(2) / (ridge * ridge).sum(1), 0, 1)
        off = here[:, None] - starts - t[..., None] * ridge
        gap = np.linalg.norm(off, axis=2) / wides
        own = gap.argmin(1)
        nearest, deep = gap.min(1), -(off[np.arange(len(p)), own] * ways[own]).sum(1)
        strand = 3 - (nearest > .24) - (nearest > .52) - (nearest > .86)
        tone = np.where(braided, np.where(deep > .60 * wides[own], 0, strand), tone)
        result = cosmetics.dye(cosmetics.HAIR, np.clip(tone, 0, 3))
        # The silver pin, brighter above.
        silver = braided & (z > pin.z - .020) & (z < pin.z + .030) & (side < .080) & (ahead < -.134) & (nearest > 1.05)
        return np.where(silver[:, None], cosmetics.dye(SILVER, 1 + (z > pin.z + .001)), result)

    return points, polygons, paint, second


def pulled_back():
    columns = [90, 74, 60, 50, 42, 36, 30, 22, 5, -12, -32, -56, -90]
    ends = [1.618, 1.615, 1.603, 1.587, 1.562, 1.546, 1.550, 1.580, 1.581, 1.568, 1.512, 1.486, 1.482]  # Down the temples to a point in front of the ears, and over them.
    locks = []
    for i, end in enumerate(ends):
        wave = .001 if i % 2 else -.001
        if end > 1.54:
            low = math.degrees(math.atan2(end - MIDDLE.z, .105 if i < 4 else .086))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .022), (62, .019), (angle(.38), .018 + wave), (angle(.68), .013 + wave), (angle(.88), .0060), (low, .0024), (low - 1, -.006)])
        else:
            locks.append([(90, .022), (62, .022), (34, .021 + wave), (4, .018 + wave), (HANG + 1.535, .014), (HANG + end + .010, .005), (HANG + end, -.003)])
    return sheet(columns, locks, 0)


def high_bun():
    """A high twist with a side-swept fringe and loose, curved pieces beside the cheeks."""
    points, polygons = pulled_back()
    # Complete the cap here so the fringe can cross the centre line.
    mirror = {}
    for i, p in enumerate(points[:]):
        mirror[i] = i if p.x == 0 else len(points)
        if mirror[i] != i:
            points.append(Vector((-p.x, p.y, p.z)))
    polygons += [tuple(mirror[i] for i in reversed(f)) for f in polygons]
    cap = len(polygons)

    # Each lock has a broad, slightly ridged face and a narrow underside. Measurements in mm.
    def lock(path, out):
        centres = [Vector(row[:3]) / 1000 for row in path]
        rings = []
        for i, (at, (_, _, _, width, depth)) in enumerate(zip(centres, path)):
            along = (centres[min(i + 1, len(path) - 1)] - centres[max(i - 1, 0)]).normalized()
            across = along.cross(Vector(out)).normalized()
            face = across.cross(along)
            rings.append([at + (across * (u * width) + face * (v * depth)) / 1000
                          for u, v in ((-1, 0), (-.33, 1), (.58, .76), (1, 0), (0, -1))])
        tube(points, polygons, rings, cap=True)

    # Long temple pieces turn in towards the neck, then kick out at the ends.
    for s in (-1, 1):
        def side(path):
            lock([(x * s, y, z, w, d) for x, y, z, w, d in path], (.72 * s, .75, .25))
        side([(45, 18, 1661, 9, 6), (69, 29, 1635, 19, 10), (83, 33, 1594, 22, 10),
              (86, 35, 1554, 19, 9), (81, 36, 1506, 16, 8), (69, 37, 1464, 12, 6),
              (59, 43, 1433, 7, 4), (54 + s * 4, 55, 1405 + s * 8, .6, .5)])
        side([(67, 11, 1624, 8, 5), (89, 10, 1592, 10, 6), (96, 4, 1563, 6, 4),
              (92, 2, 1530, 4, 3), (81, 11, 1508, .6, .5)])
        side([(60, 42, 1611, 6, 4), (77, 55, 1571, 6, 4), (81, 57, 1531, 4, 3),
              (76, 56, 1494, 3, 2), (64, 60, 1468, .6, .5)])
        # A few hairs pulled free behind the ears.
        lock([(s * 76, -73, 1580, 4, 3), (s * 78, -81, 1545, 6, 4), (s * 68, -91, 1508, 4, 3),
              (s * 60, -89, 1482, 2, 2), (s * 63, -79, 1461, .5, .4)], (s * .8, -.6, 0))

    # A short fan on one side of the part, a much longer sweep across the brow on the other.
    front = (0, 1, .65)
    lock([(26, 22, 1662, 8, 5), (47, 46, 1651, 18, 10), (63, 60, 1626, 20, 11),
          (70, 63, 1594, 17, 9), (69, 64, 1567, 11, 6), (59, 65, 1541, .6, .5)], front)
    lock([(29, 32, 1654, 6, 5), (33, 63, 1649, 15, 9), (40, 78, 1618, 19, 11),
          (42, 78, 1590, 15, 8), (38, 78, 1572, .6, .5)], front)
    lock([(32, 21, 1662, 7, 5), (8, 40, 1670, 24, 10), (-27, 55, 1656, 27, 12),
          (-56, 59, 1631, 25, 12), (-73, 54, 1595, 18, 10), (-75, 53, 1558, 10, 6),
          (-65, 56, 1526, .6, .5)], front)
    lock([(32, 30, 1655, 5, 4), (10, 62, 1658, 19, 10), (-13, 80, 1638, 25, 12),
          (-34, 79, 1606, 22, 10), (-49, 72, 1582, 13, 7), (-61, 64, 1563, .6, .5)], front)
    lock([(27, 36, 1654, 5, 4), (21, 74, 1643, 16, 10), (13, 90, 1617, 21, 10),
          (5, 93, 1585, 17, 8), (-4, 93, 1563, 10, 6), (-14, 89, 1547, .6, .5)], front)
    lock([(27, 70, 1643, 5, 4), (25, 88, 1618, 8, 6), (22, 94, 1590, 6, 4),
          (15, 90, 1564, .5, .4)], front)
    fringe = len(polygons)

    # Twist the flutes round the bun, tucking the ends into a small hollow on top.
    axis = Vector((0, -.63, .78)).normalized()
    forward = Vector((0, axis.z, -axis.y))
    centre = Vector((0, -.111, 1.684))
    # Only the hair lying on the skull needs fitting. The bun hides completely inside it.
    fitted = under_hat(points, polygons, {})
    first = len(points)
    rings = []
    for h, r, twist in ((-61, 29, 0), (-37, 45, .2), (-11, 55, .48), (14, 55, .82),
                        (34, 45, 1.2), (46, 26, 1.65), (40, 6, 2.1)):
        ring = []
        for i in range(20):
            a = i * math.tau / 20 + twist
            radial = Vector((math.cos(a), 0, 0)) + forward * (.92 * math.sin(a))
            ring.append(centre + (radial * (r * (1 if i % 2 else .91)) + axis * (h + 3 * math.sin(3 * a))) / 1000)
        rings.append(ring)
    tube(points, polygons, rings[:-1])
    # The last ring dips back inside. Wind it from the outer rim into the hollow.
    rim, inner = len(points) - len(rings[-2]), len(points)
    points.extend(rings[-1])
    for i in range(len(rings[-1])):
        j = (i + 1) % len(rings[-1])
        polygons.append((rim + i, rim + j, inner + j, inner + i))
    polygons.append(tuple(range(inner, len(points))))
    # A tapered coil winds once around the base.
    rings = []
    for i in range(21):
        a = i * math.tau / 18
        radial = Vector((math.cos(a), 0, 0)) + forward * math.sin(a)
        at = centre + radial * (.038 + .011 * math.sin(math.pi * i / 20)) + axis * (-.048 + .0015 * i)
        rings.append([at + radial * x + axis * y for x, y in ((-.008, 0), (0, .011), (.007, .006), (.008, -.005), (0, -.010))])
    tube(points, polygons, rings, cap=True)
    fitted.extend(MIDDLE + (p - centre) * .3 for p in points[first:])

    def paint(p, n, soft, loose):
        x, y, z = p.T
        local = p - np.array(centre)
        height = local @ np.array(axis)
        along = local @ np.array(forward)
        # Like the ponytail, gather locks from the nape and temples towards the tie.
        pull = np.arctan2(x, along)
        comb = 12 * pull + 1.2 * np.sin(5 * pull) + 9 * height
        ridge = np.cos(comb) + .35 * np.cos(3 * comb + .7)
        tone = 1 + (ridge > .15).astype(int) - ((ridge < -.86) & (height < -.105))
        tone += (np.abs(height + .095 + .010 * np.sin(5 * pull)) < .016) & (ridge > -.45)
        tone -= (height > -.060) | (soft[:, 2] < -.38)

        # Follow the twist of the ten raised folds. Shade the tucked centre and the coil separately.
        bun = (height > -.054) & (x * x + along * along < .060 ** 2)
        angle = np.arctan2(along / .92, x)
        turn = np.interp(height, (-.037, -.011, .014, .034, .046), (.20, .48, .82, 1.20, 1.65))
        fold = -np.cos(10 * (angle - turn))
        wound = 1 + (fold > -.12).astype(int) + ((height > .004) & (height < .033) & (fold > .34))
        wound -= (height < -.012) | (x * x + along * along < .014 ** 2)
        wound = np.where(height < -.027, 1 + (n @ np.array(axis) > .18).astype(int), wound)
        tone = np.where(bun, wound, tone)

        # Keep a narrow gleam on the raised face of each bang, with darker edges between locks.
        facing = n[:, 1] + 8 * x * n[:, 0] + .45 * n[:, 2]
        arch = z - 1.625 + 2.8 * x * x + .005 * np.sin(114 * x)
        fringe_tone = 1 + (facing > .84).astype(int) - (facing < .20)
        fringe_tone += (np.abs(arch) < .012) & (facing > .62)
        fringe_tone -= (z < 1.482) | ((arch > .032) & (facing < .8))
        tone = np.where(loose, fringe_tone, tone)
        return cosmetics.dye(cosmetics.HAIR, np.clip(tone, 0, 3))

    return points, polygons, paint, [cap <= i < fringe for i in range(len(polygons))], None, fitted, None, None, False


def high_ponytail():
    """Pulled back smooth to a high ponytail with a lock wound round it, and two thin strands left out beside the face. The tail
    swings from the tie in three parts: see high_ponytail.tscn. Under a hat the first of those, the arch, becomes a low ponytail that comes out below
    the rim, and holds still."""
    points, polygons = pulled_back()
    loose, owner, spots = [False] * len(polygons), {}, []

    def add(rings, part=None, cap=False):
        middles = tube(points, polygons, rings, cap)
        loose.extend([part is not None] * len(middles))
        if part is not None:
            owner.update({len(spots) + i: part for i in range(len(middles))})
            spots.extend(middles)

    def oval(at, along, wide, thick):
        """The right half of a ring round a spot on her middle line."""
        out = Vector((0, along.z, -along.y)).normalized()
        return [at + Vector((0 if abs(a) == 90 else math.cos(math.radians(a)) * wide, 0, 0)) + out * math.sin(math.radians(a)) * thick for a in (90, 45, 0, -45, -90)]

    way = Vector((0, -.74, .67)).normalized()
    root = MIDDLE + way * (skull.ray_cast(MIDDLE + Vector((1e-4, 0, 0)), way)[3] + .008)
    # The lock that is wound round it.
    first = len(points)
    add([oval(root + way * up, way, wide, wide) for up, wide in ((-.004, .021), (.006, .0255), (.018, .0250), (.026, .019))])
    path = [(root + way * .010, .016, .015), (root + way * .028, .023, .021), (Vector((0, -.171, 1.688)), .031, .026), (Vector((0, -.192, 1.676)), .037, .030), (Vector((0, -.206, 1.648)), .041, .032),
            (Vector((0, -.210, 1.606)), .044, .032), (Vector((0, -.204, 1.556)), .046, .031), (Vector((0, -.190, 1.506)), .047, .029), (Vector((0, -.178, 1.468)), .047, .027)]
    middle_line = [at for at, _, _ in path]
    ways = [way, way] + [(b - a).normalized() for a, b in zip(middle_line[1:], middle_line[3:])] + [Vector((0, .1, -1)).normalized()]
    add([oval(at, along, wide, thick) for (at, wide, thick), along in zip(path, ways)], (0, "root"), cap=True)
    # Under a hat: the knot and the top of the arch hide inside her head, and the rest falls from the back of it into the tail.
    low = [(Vector((0, -.095, 1.590)), .010, .006)] * 9 + [(Vector((0, -.124, 1.566)), .034, .012), (Vector((0, -.150, 1.538)), .041, .021), (Vector((0, -.170, 1.506)), .046, .026), path[-1]]
    falls = [Vector((0, -.6, -1)).normalized()] * 10 + [Vector((0, -.8, -1)).normalized(), Vector((0, -.4, -1)).normalized(), ways[-1]]
    high_ponytail.hatted = dict(enumerate([p for (at, wide, thick), along in zip(low, falls) for p in oval(at, along, wide, thick)], first))
    down, hinges = Vector((0, .06, -1)).normalized(), {(0, "root"): root + way * .010}
    for lower, rows in ((False, ((1.484, .044, .025), (1.430, .049, .029), (1.375, .051, .030), (1.315, .049, .027))),
                        (True, ((1.330, .047, .025), (1.265, .046, .026), (1.200, .037, .021), (1.140, .010, .006)))):
        middle = lambda z: Vector((0, float(np.interp(z, (1.14, 1.32, 1.484), (-.166, -.174, -.182))), z))
        add([oval(middle(z), down, wide, thick) for z, wide, thick in rows], (0, lower), cap=True)
        hinges[0, lower] = middle(rows[0][0])
    # Strands beside the face: a long one from the parting to the jaw, and a short one behind it.
    for line in (((.012, .082, 1.622, .0012), (.044, .082, 1.606, .0032), (.068, .072, 1.580, .0036), (.079, .061, 1.545, .0036), (.077, .056, 1.508, .0032), (.066, .058, 1.472, .0026), (.055, .062, 1.446, .0006)),
                 ((.058, .062, 1.602, .0012), (.077, .050, 1.584, .0028), (.084, .040, 1.560, .0030), (.082, .036, 1.528, .0024), (.074, .036, 1.500, .0006))):
        add([[(x + dx * w, y + dy * w, z) for dx, dy in ((1, .2), (-.5, .9), (-.5, -.9))] for x, y, z, w in line])
    dangles = swinging(owner, spots, hinges)
    up = Vector((0, way.z, -way.y))
    centre = np.array([tuple(at) for at in middle_line])

    def paint(p, n, soft, swings):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        off = np.stack([side, ahead, z], 1) - np.array(root)
        tail = (ahead < -.158) | swings
        far = np.linalg.norm(off, axis=1)
        # On her head every strand runs to the tie, with a sheen across them halfway.
        lock = np.floor(np.degrees(np.arctan2(side, off @ np.array(up))) / 4.6)
        tone = 1 + (chance(lock, 1) > .56).astype(int) - (chance(lock, 2) > .76)
        tone += (far > .062 + .016 * chance(lock, 3)) & (far < .092 + .018 * chance(lock, 4)) & (chance(lock, 5) > .25)
        tone -= (far > .150) & (chance(lock, 6) > .5)
        # Down the tail they run lengthwise, straight, and it shines over the bend and again further down.
        wide = np.interp(z, (1.14, 1.205, 1.33, 1.565, 1.66), (.012, .038, .048, .043, .034))
        strand = np.floor(np.clip(side / wide, 0, 1.2) * 6 + (n[:, 1] > 0) * 9 + (p[:, 0] < 0) * 20)
        hung = 1 + (chance(strand, 7) > .55).astype(int) - (chance(strand, 8) > .70)
        hung += ((z > 1.600 + .020 * chance(strand, 9)) & (z < 1.655 + .02 * chance(strand, 10)) | (z > 1.375 + .04 * chance(strand, 11)) & (z < 1.440 + .04 * chance(strand, 12))) & (chance(strand, 13) > .25)
        hung -= (n[:, 1] > .4) | (z < 1.200) & (chance(strand, 14) > .55)
        tone = np.where(tail, hung, tone)
        # The wound lock slants round.
        height = off @ np.array(way)
        ring = ~swings & (height > -.006) & (height < .030) & (np.linalg.norm(off - height[:, None] * np.array(way), axis=1) > .0185) & (np.linalg.norm(off, axis=1) < .040)
        slant = np.mod(np.floor((height * 1.0 + np.arctan2(side, off @ np.array(up)) * .010) * cosmetics.DENSITY), 3)
        tone = np.where(ring, np.where(slant == 0, 0, 1 + (slant == 1)), tone)
        strandy = ~tail & (ahead > .030) & (z < 1.585)
        return cosmetics.dye(cosmetics.HAIR, np.clip(np.where(strandy, 1 + (n[:, 0] * np.sign(p[:, 0]) > .3), tone), 0, 3))

    return points, polygons, paint, loose, None, None, dangles


def pixie():
    """A short, shaggy cut in layers: a parted fringe down to the brows, tufts that flick out over the ears, and points down the nape."""
    columns = [90, 80, 70, 60, 50, 40, 29, 17, 4, -9, -23, -38, -54, -72, -90]
    ends = [1.606, 1.584, 1.597, 1.575, 1.586, 1.556, 1.530, 1.506, 1.532, 1.500, 1.506, 1.470, 1.486, 1.458, 1.472]
    locks = []
    for i, end in enumerate(ends):
        wave = .0035 if i % 2 else -.0030  # Every other lock stands out, over the ones beside it.
        if i < 6:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            dip = .007 if i == 0 else 0  # The parting.
            locks.append([(90, .030), (66, .030 - dip), (angle(.35), .025 + wave * .7 - dip), (angle(.66), .018 + wave - dip * .6), (angle(.88), .013 + wave), (low, .008 + wave * .5), (low + 5, .001)])
        else:
            locks.append([(90, .030), (66, .031), (36, .028 + wave), (10, .024 + wave), (HANG + (1.565 + end) / 2, .020 + wave * 1.3), (HANG + end, .006 + wave), (HANG + end + .016, .001)])
    points, polygons = sheet(columns, locks, .064)
    # Tufts lying on top, each a thin wedge that lifts off at its tip: where it starts, which way it runs from there, how long and wide.
    flat = len(polygons)
    for turn, down_, to, long, wide in ((74, 47, 9, .067, .0102), (60, 40, 13, .069, .0119), (45, 36, 10, .067, .0119), (31, 30, 3, .079, .0127), (15, 28, -3, .086, .0127), (-2, 24, -5, .079, .0127),
                                        (-19, 26, -5, .089, .0127), (-37, 20, -5, .084, .0127), (-56, 24, -4, .093, .0127), (-75, 18, 3, .086, .0119), (20, 62, -6, .060, .0119), (-40, 58, -5, .062, .0119)):
        out = Vector((math.cos(math.radians(turn)) * math.cos(math.radians(down_)), math.sin(math.radians(turn)) * math.cos(math.radians(down_)), math.sin(math.radians(down_))))
        level = Vector((-math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        fall = (out.cross(level) * (1 if out.cross(level).z < 0 else -1)).normalized()
        run = (fall * math.cos(math.radians(to * 2)) + level * math.sin(math.radians(to * 2))).normalized()
        beside = run.cross(out).normalized()
        start = MIDDLE + out * (skull.ray_cast(MIDDLE + Vector((1e-4, 0, 0)), out)[3] + float(np.interp(down_, (10, 36, 66), (.024, .028, .031))))
        rings = []
        for share, lift, size in ((0, -.012, .5), (.30, -.001, 1), (.72, .001, .85), (1, .007, .05)):
            at = start + run * long * share - out * (.5 * (long * share) ** 2 / .098) + out * lift
            ring = [at + beside * wide * size, at + out * .0050 * size, at - beside * wide * size, at - out * .010 * size]
            rings.append([Vector((max(q.x, .0008), q.y, q.z)) for q in ring])
        tube(points, polygons, rings)

    def paint(p, n, soft, tufted):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        turn = np.degrees(np.arctan2(ahead - MIDDLE.y, side))
        # Strands fall from the crown, a little wavy, in clumps, dark at the roots and the clumps' edges, lighter at the ends.
        strand = np.floor((turn + 5 * np.sin(z * 46 + turn * .05)) / 4.2)
        tone = 1 + (chance(strand, 1) > .54).astype(int) - (chance(strand, 2) > .72)
        tone += (z > 1.625 + .014 * chance(strand, 3)) & (z < 1.662 + .014 * chance(strand, 4)) & (chance(strand, 5) > .28)
        end = np.interp(turn, columns[::-1], ends[::-1])
        tone += (z - end < .026 * chance(strand, 6)) & (chance(strand, 7) > .35)
        tone -= (z > 1.695) & (chance(strand, 8) > .45) | (side < .005) & (ahead > -.02) & (z > 1.60)
        tone = np.where(tufted & (chance(strand, 9) > .75), tone + 1, tone)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(np.radians(turn)) + n[:, 1] * np.sin(np.radians(turn)) + .6 * n[:, 2]
        return cosmetics.dye(cosmetics.HAIR, np.where(~tufted & (out < -.1), 0, np.clip(tone, 0, 3)))

    return points, polygons, paint, [i >= flat for i in range(len(polygons))]


def viking_braids():
    """Five braids over the scalp from the hairline to the back, long loose hair behind, and a thin braid over each shoulder.
    The loose hair and the thin braids swing: see viking_braids.tscn."""
    columns = [90, 74, 60, 48, 36, 20, 2, -18, -42, -66, -90]
    ends = [1.627, 1.625, 1.611, 1.592, 1.568, 1.526, 1.492, 1.440, 1.446, 1.430, 1.436]
    locks = []
    for i, end in enumerate(ends):
        wave = .002 if i % 2 else -.002
        if end > 1.56:
            low = math.degrees(math.atan2(end - MIDDLE.z, .112))
            angle = lambda share: 62 + (low - 62) * share
            locks.append([(90, .0185), (62, .0195), (angle(.5), .0160 + wave * .5), (angle(.75), .0100), (angle(.91), .0045), (low, .0024), (low - 1, -.006)])
        else:
            locks.append([(90, .0185), (62, .0195), (30, .0185 + wave * .5), (4, .019 - wave * 2), (HANG + (1.550 + end) / 2, .027 + wave * 3), (HANG + end, .030 - wave * 2.5), (HANG + end + .012, .004)])
    points, polygons = sheet(columns, locks)
    loose, owner, spots = [False] * len(polygons), {}, []

    def belongs(middles, part):
        loose.extend([part is not None] * len(middles))
        if part is not None:
            owner.update({len(spots) + i: part for i in range(len(middles))})
            spots.extend(middles)

    add = lambda rings, part=None, cap=False: belongs(tube(points, polygons, rings, cap), part)
    strands = []

    def braid(path, wide, long, part=None):
        first = len(polygons)
        plait(points, polygons, path, wide, long, strands)
        belongs([sum((points[v] for v in f), Vector()) / 3 for f in polygons[first:]], part)

    def over(off, *ways):
        """A path over the head, through where these directions from its middle come out."""
        path = []
        for a, b in zip(ways, ways[1:]):
            for share in (0, .5):
                way = Vector(a).lerp(Vector(b), share).normalized()
                path.append((MIDDLE + way * (skull.ray_cast(MIDDLE + Vector((1e-4, 0, 0)), way)[3] + (off if path else .003)), way))
        return path  # It starts and ends in the hair.

    braid(over(.0165, (0, .080, .073), (0, .048, .098), (0, -.008, .115), (0, -.058, .096), (0, -.094, .052), (0, -.105, .004)), .0200, .054)
    braid(over(.0165, (.041, .072, .058), (.046, .044, .076), (.050, -.006, .086), (.048, -.054, .070), (.040, -.088, .034), (.032, -.100, -.008)), .0170, .050)
    braid(over(.0165, (.072, .050, .030), (.082, .032, .042), (.088, -.008, .040), (.082, -.046, .022), (.068, -.080, -.006), (.058, -.092, -.034)), .0165, .050)
    # A wisp in front of each ear.
    add([[(.080 + .005 * math.sin(k * 1.9) + dx * w, .028 + .006 * math.cos(k * 1.9) + dy * w, 1.602 - .036 * k) for dx, dy in ((1, 0), (-.4, .9), (-.5, -.8))]
          for k, w in enumerate((.004, .008, .009, .008, .002))])
    hinges = long_locks(add, .6, (1.090, 1.110, 1.150))
    # Over the shoulder, from behind the ear down to the chest: seen from all sides, so a lumpy rope with the braid painted on.
    hang = np.array([(.080, -.024, 1.530), (.089, -.006, 1.480), (.093, .030, 1.420), (.085, .070, 1.364), (.078, .090, 1.296)])
    rings = []
    for k in range(10):
        at = Vector([float(np.interp(k / 9, np.linspace(0, 1, 5), hang[:, axis])) for axis in range(3)])
        w = (.007, .014, .011, .014, .011, .0135, .0105, .013, .0085, .0095)[k]
        rings.append([at + Vector(spot) * w for spot in ((1, 0, 0), (0, 1, .4), (-1, 0, 0), (0, -1, -.4))])
    add(rings, (3, False), cap=True)
    hinges[3, False] = Vector(hang[0])
    starts, stops, ways, wides = (np.array(part) for part in zip(*strands))

    def paint(p, n, soft, swings):
        here = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, ahead, z = here.T
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        turn = np.arctan2(ahead - MIDDLE.y, side)
        # Between the braids the hair is combed back, and darker.
        lock = np.floor(np.arctan2(z - 1.525, side) * .11 * cosmetics.DENSITY / 1.5)
        tone = 1 - (chance(lock, 2) > .55).astype(int)
        # Loose hair: wavy strands, shining where they turn outwards.
        around = np.where(swings, side, (turn + np.pi / 2) * .115)
        strand = np.floor((around + .011 * np.sin(z * 30 + 2)) * cosmetics.DENSITY / 1.7 + (p[:, 0] < 0) * 40)
        shine = np.sin(z * 30 + 2 + chance(strand, 5) * 1.5) > .60
        falling = 1 + (chance(strand, 6) > .60).astype(int) - (chance(strand, 7) > .70) + (shine & (chance(strand, 8) > .3)) - (swings & (n[:, 1] > .35))
        tone = np.where(swings | (z < 1.560 + .040 * chance(strand, 9)), falling, tone)
        out = n[:, 0] * np.sign(p[:, 0]) * np.cos(turn) + n[:, 1] * np.sin(turn) + .6 * n[:, 2]
        tone = np.where(~swings & (out < -.1), 0, tone)
        # The braids over the shoulders: strands that slant in to the middle from either side by turns.
        rope = swings & (ahead > -.042)
        off = side - np.interp(-z, -hang[::-1, 2][::-1], hang[:, 0])
        slant = np.mod(np.floor(z * cosmetics.DENSITY + np.abs(np.where(np.abs(n[:, 1]) > .5, off, ahead)) * cosmetics.DENSITY + .5 + 2 * (off > 0)), 4).astype(int)
        tone = np.where(rope, np.choose(slant, [0, 2, 3, 2]) - (z < 1.306), tone)
        # Braids: each strand shines along its top and darkens to its edges. Around them lies a little shade.
        ridge = stops - starts
        t = np.clip(((here[:, None] - starts) * ridge).sum(2) / (ridge * ridge).sum(1), 0, 1)
        off = here[:, None] - starts - t[..., None] * ridge
        gap = np.linalg.norm(off, axis=2) / wides
        own = gap.argmin(1)
        nearest, deep = gap.min(1), -(off[np.arange(len(p)), own] * ways[own]).sum(1) / wides[own]
        tone = np.where((nearest < 1.3) & ~swings, 0, tone)
        tone = np.where((nearest < 1.02) & ~swings, np.where(deep > .46, 0, 3 - (nearest > .24).astype(int) - (nearest > .52) - (nearest > .86)), tone)
        return cosmetics.dye(cosmetics.HAIR, np.clip(tone, 0, 3))

    return points, polygons, paint, loose, None, None, swinging(owner, spots, hinges)


# The polygons of a top from the neck to under the bust, for points with these names.
CHEST = """
neck0 neck1 top1 top0
neck1 neck2 top2 top1
neck2 top3 top2
neck2 arm1p top3
neck2 neck3 arm1p
neck3 arm0q arm1p
neck3 neck4 arm0r arm0q
neck4 arm0s arm0r
neck4 neck5 arm0t arm0s
neck5 neck6 back7 back6
neck5 back6 arm0t
arm0t back6 arm1t
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
arm1t back6 blade6 arm2t
back6 back7 blade7 blade6
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade6 low6 low5
blade6 blade7 low7 low6
"""


def laced_bodice():
    """A blouse with a frilled neck and puffed sleeves, a laced bodice over it, and a sash with a long end."""
    cloth = Cloth()
    BLOUSE, VEST, SASH, RIBBON, LINING = range(5)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    # The torso in rings, from the front centre round to the back centre.
    def row(name, z, spots, weight):
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z[i] if isinstance(z, tuple) else z), weight[i] if isinstance(weight, list) else weight)

    row("top", 1.318, ((0, .088), (.036, .100), (.070, .104), (.108, .092)), chest)
    row("bust", 1.262, ((0, .122), (.034, .131), (.068, .136), (.129, .100)), chest)
    row("low", 1.222, ((0, .112), (.036, .122), (.070, .125), (.116, .096), (.122, -.004), (.106, -.056), (.066, -.099), (0, -.090)), {"chest": .85, "spine": .15})
    row("rib", 1.170, ((0, .102), (.036, .103), (.068, .099), (.101, .056), (.111, -.007), (.099, -.050), (.056, -.080), (0, -.070)), {"spine": .5, "chest": .5})
    row("waist", 1.100, ((0, .103), (.030, .102), (.056, .096), (.087, .055), (.097, -.006), (.088, -.041), (.050, -.064), (0, -.057)), {"spine": 1})
    row("navel", 1.050, ((0, .112), (.036, .111), (.072, .104), (.106, .058), (.120, -.005), (.106, -.053), (.060, -.084), (0, -.074)), {"spine": .72, "hips": .28})
    row("hip", .992, ((0, .127), (.045, .126), (.090, .119), (.134, .068), (.158, -.005), (.142, -.072), (.080, -.120), (0, -.108)), {"hips": .7, "spine": .3})
    row("hem", (.950, .893, .880, .918, .898, .916, .884, .902), ((0, .138), (.052, .150), (.104, .142), (.158, .084), (.194, -.005), (.174, -.090), (.094, -.154), (0, -.142)),
        [{"hips": 1 - leg, "thigh": leg} for leg in (0, .12, .15, .15, .15, .12, .08, 0)])
    row("tuck", (.972, .930, .920, .950, .935, .950, .920, .935), ((0, .122), (.048, .128), (.092, .122), (.140, .072), (.172, -.005), (.154, -.078), (.084, -.134), (0, -.122)), {"hips": 1})
    cloth.add("back6", (.080, -.130, 1.316), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.122, 1.312), chest)
    cloth.add("blade6", (.074, -.120, 1.264), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.110, 1.264), chest)

    # The shoulders move exactly like her skin.
    for name, out in {"arm0q": (.004, .012, .010), "arm0r": (.004, 0, .014), "arm0s": (.004, -.008, .017), "arm0t": (.002, -.014, .008), "arm1p": (.006, .018, .002), "arm1q": (.012, .018, .006),
                      "arm1r": (.022, 0, .012), "arm1s": (.016, -.014, .008), "arm1t": (.004, -.018, 0), "arm2p": (.010, .016, 0), "arm2t": (.004, -.016, 0), "arm2v": (.004, 0, -.006)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    for i, (at, weight) in enumerate((((0, .064, 1.338), chest), ((.036, .064, 1.346), chest), ((.068, .050, 1.374), chest), ((.086, .020, 1.401), held("clav2")),
                                      ((.090, -.045, 1.427), {"chest": .7, "clavicle": .3}), ((.070, -.104, 1.418), {"chest": .85, "clavicle": .15}), ((0, -.120, 1.392), chest))):
        cloth.add(f"neck{i}", at, weight)
    middle = (.02, -.010, 1.27)
    for line in CHEST.strip().splitlines():
        cloth.face(line, VEST, middle)
    for high, low in zip(("low", "rib", "waist", "navel", "hip"), ("rib", "waist", "navel", "hip", "hem")):
        for i in range(7):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))
    for i in range(7):
        cloth.face(f"hem{i} hem{i + 1} tuck{i + 1} tuck{i}", LINING, (0, 0, .93), True)

    # Sleeves: puffed out, more on the outside than against her body, gathered at the wrist and frilled below.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, weight=None, frill=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core = sum(at.values(), Vector()) / 6
        for i, (k, p) in enumerate(at.items()):
            if name + k not in cloth.points:
                way = (p - core).normalized()
                cloth.add(name + k, p + way * (by * (1 if name in ("tie", "wrist") else .72 + .38 * way.x) + frill * (-1) ** i), weight or held(source + k))
        return core

    spine = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5, ring("arm2", "arm2", .030), ring("arm3", "arm3", .032), ring("arm4", "arm4", .034), ring("arm5", "arm5", .042),
             ring("full", "arm5", .052, "arm6", .45, body.FORE), ring("sag", "arm5", .044, "arm6", .74, body.FORE), ring("tie", "arm5", .008, "arm6", .90, {"forearm": .8, "hand": .2}),
             ring("frill", "arm6", .024, "palm", .14, frill=.006), ring("wrist", "arm6", .001, "palm", .04)]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, BLOUSE, spine[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", BLOUSE, spine[1])
    rows = ["arm2", "arm3", "arm4", "arm5", "full", "sag", "tie", "frill", "wrist"]
    for i, (high, low) in enumerate(zip(rows, rows[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", LINING if low == "wrist" else BLOUSE, (spine[i] + spine[i + 1]) / 2, low == "wrist")

    # The frill round the neck.
    edge = []
    for i in range(6):
        a, b = f"neck{i}", f"neck{i + 1}"
        for t in (0, .5):
            edge.append((cloth.points[a].lerp(cloth.points[b], t), cloth.weights[a]))
    edge.append((cloth.points["neck6"], cloth.weights["neck6"]))
    for i, (at, weight) in enumerate(edge):
        away = Vector((at.x, at.y + .030, 0)).normalized()
        cloth.add(f"seam{i}", at + away * .002 - Vector((0, 0, .006)), weight)
        cloth.add(f"ruffle{i}", at + away * (.011 if i % 2 else .024) + Vector((0, 0, .015 if i % 2 else .006)), weight, .001)
        cloth.add(f"skin{i}", at - away * .014 + Vector((0, 0, -.004)), weight)
    for i in range(12):
        cloth.face(f"seam{i} seam{i + 1} ruffle{i + 1} ruffle{i}", BLOUSE, edge[i][0] + Vector((0, 0, .1)))
        cloth.face(f"ruffle{i} ruffle{i + 1} skin{i + 1} skin{i}", BLOUSE, edge[i][0] - Vector((0, 0, .1)))

    # The sash.
    for k, (z, out) in enumerate(((1.112, .001), (1.106, .010), (1.078, .015), (1.050, .012), (1.043, .001))):
        for i in range(8):
            high, low = cloth.points[f"waist{i}"], cloth.points[f"navel{i}"]
            at = high.lerp(low, (1.100 - z) / .050)
            away = Vector((at.x, at.y, 0)).normalized() * out
            cloth.add(f"sash{k}_{i}", (at.x + away.x, at.y + away.y, z), {"spine": .85, "hips": .15})
    for k in range(4):
        for i in range(7):
            cloth.face(f"sash{k}_{i} sash{k}_{i + 1} sash{k + 1}_{i + 1} sash{k + 1}_{i}", SASH, (0, 0, 1.078))

    # Half of the bow at the neck: a loop and an end.
    bow = Vector((0, .097, 1.334))
    for name, x, y, z in (("mid0", 0, .003, .005), ("mid1", 0, .003, -.006), ("loop0", .026, .001, .013), ("loop1", .029, .001, -.007), ("loop2", .016, .010, .002),
                          ("end0", .004, .001, -.003), ("end1", .013, .001, -.003), ("end2", .026, .009, -.044), ("end3", .016, .010, -.048)):
        cloth.add(name, bow + Vector((x, y, z)), chest)
    for line in ("mid0 loop0 loop2", "loop0 loop1 loop2", "loop1 mid1 loop2", "mid1 mid0 loop2", "end0 end1 end2 end3"):
        cloth.face(line, RIBBON, (.015, 0, 1.32))
    cloth.mirror()

    # The knot of the sash, on her left, and the end that hangs from it.
    knot = Vector((-.040, .124, 1.076))
    corners = {"n": (0, .002, .020), "e": (.021, 0, .002), "s": (.002, .002, -.020), "w": (-.021, -.003, -.002), "out": (0, .015, 0)}
    for name, at in corners.items():
        cloth.add("knot_" + name, knot + Vector(at), {"spine": .85, "hips": .15})
    for a, b in zip("nesw", "eswn"):
        cloth.face(f"knot_{a} knot_{b} knot_out", SASH, knot - Vector((0, .02, 0)))
    trail = ((1.066, .014, .128, 0, {"spine": .6, "hips": .4}), (.992, .019, .146, .002, {"hips": 1}), (.900, .021, .170, .005, {"trail_0": .5, "trail_1": .5}), (.800, .024, .181, .010, {"trail_1": 1}))
    cloth.strip("trail", [Vector((-.040 - .006 * i, trail[i][2] - .004, trail[i][0])) for i in (1, 2, 3)])
    for i, (z, wide, y, sway, weight) in enumerate(trail):
        x = -.040 - .006 * i
        for side, dx in (("a", wide), ("b", -wide)):
            slant = .012 if i == 3 and side == "a" else 0
            cloth.add(f"trail{i}{side}", (x + dx, y - (.006 if side == "b" else 0), z - slant), weight, sway)
            cloth.add(f"trail{i}{side}_in", (x + dx * .9, y - .008 - (.006 if side == "b" else 0), z - slant), weight, sway)
    for i in range(3):
        inside = (-.045, trail[i][2] - .004, (trail[i][0] + trail[i + 1][0]) / 2)
        cloth.face(f"trail{i}a trail{i}b trail{i + 1}b trail{i + 1}a", SASH, inside)
        cloth.face(f"trail{i}a_in trail{i}b_in trail{i + 1}b_in trail{i + 1}a_in", SASH, inside)
        for side in "ab":
            cloth.face(f"trail{i}{side} trail{i}{side}_in trail{i + 1}{side}_in trail{i + 1}{side}", SASH, inside)

    tie = spine[7]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front = forward > .012
        # The bodice is open down the front, wider at the top, and cut low. Behind it only shows the blouse's collar.
        gap = np.interp(z, (.95, 1.04, 1.11, 1.25, 1.318, 1.345, 1.40), (.026, .010, .011, .024, .038, .062, .074))
        blouse = (stuff == BLOUSE) | (stuff == VEST) & (front & (side < gap) | ~front & (z > 1.368) & (side < .078))
        pleat = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898) * 43758.5453))[0]
        tone = 4 - cosmetics.threads(column, deep, rows)
        tone = np.where((stuff == BLOUSE) & (n[:, 2] > .25), 5, np.where((stuff == BLOUSE) & (n[:, 2] < -.35), 3, tone))
        # Gathers above and below the ties at the wrists, and off the shoulders.
        height = z - tie.z
        gathered = (side > .13) & (stuff == BLOUSE) & ((np.abs(height) < .050) & (pleat > .55) | (z > 1.300) & (pleat > .72))
        tone = np.where(gathered, 2, tone)
        for low, high in ((1.150, 1.168), (1.015, 1.030)):  # Creases round the sleeve.
            tone = np.where((side > .125) & (stuff == BLOUSE) & (z > low) & (z < low + .008) & (pleat > .30), 2, tone)
        frilled = (stuff == BLOUSE) & (side < .13) & (z > 1.32)
        tone = np.where(frilled, 5 - 2 * (pleat > .6), tone)
        tone = np.where((stuff == VEST) & blouse, 3 - (np.mod(column, 3) == 0), tone)
        # The bodice: panels with seams, a stitched edge along the opening.
        felt = 2 + (n[:, 2] > .3) - (n[:, 2] < -.45)
        seam = np.interp(z, (.88, .99, 1.10, 1.26, 1.40), (.100, .086, .054, .070, .100))
        felt = np.where(np.abs(side - seam) < .0042, 1, felt)
        felt = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25), 1, felt)
        felt = np.where((~front) & (side < .004), 1, felt)
        felt = np.where(front & (side - gap < .009), 3, felt)
        felt = np.where(front & (side - gap < .009) & (z > 1.12) & (np.mod(rows, 6) < 1.5), 4, felt)  # Eyelets.
        colour = 6 + felt
        # The lacing: a zigzag over the blouse, from one row of eyelets to the other.
        laced = (stuff == VEST) & front & (z > 1.10) & (z < 1.322)
        climb = np.mod(z * cosmetics.DENSITY, 12) / 12
        for way in (1, -1):
            cord = way * (2 * np.abs(2 * climb - 1) - 1) * gap
            colour = np.where(blouse & laced & (np.abs(p[:, 0] - cord) < .0052), 6, np.where(blouse & ~(blouse & laced & (colour == 6)), tone, colour))
        colour = np.where(blouse & ~laced, tone, colour)
        colour = np.where((side > .13) & (stuff == BLOUSE) & (np.abs(height) < .0065), 6, colour)  # The ties at the wrists.
        # The sash: folds along it, and a pattern down the end.
        band = 13 - (np.mod(rows + np.floor((column + deep) / 7), 4) == 0) + (n[:, 2] > .35)
        end = (stuff == SASH) & (p[:, 0] < -.012) & (z < 1.045)
        across = p[:, 0] + .040 + .006 * np.interp(z, (.80, .90, .992, 1.066), (3, 2, 1, 0))
        diamond = np.abs(np.mod(rows, 10) - 5) + np.abs(np.floor(across * cosmetics.DENSITY + .5))
        figure = np.where(diamond < 1.5, 15, np.where(diamond < 3.5, 11, 13))
        band = np.where(end & (np.abs(n[:, 1]) > .5), np.where(np.abs(across) > .0135, 12, figure), band)
        band = np.where(end & (z < .808), 12 + 2 * (np.mod(column, 2) == 0), band)  # Its fringe.
        colour = np.select([stuff == SASH, stuff == RIBBON, stuff == LINING], [band, 6 + (n[:, 2] > .1), np.where(z < .96, 6, 1)], colour)
        return cosmetics.dye(cosmetics.BODICE, colour)

    return cloth.result(paint)


def shoe(cloth, shaft, upper, bottom, thick=.020, lift=0.0):
    """A sole, and an upper from the toe to the ankle, going round from the inside of the toe by the outside.

    shaft: rings from the ankle up, as name -> (height, spots, weight). The last one is the rim, inside the one before.
    """
    sole = ((.006, .150), (.030, .168), (.062, .160), (.090, .136), (.093, .060), (.086, -.015), (.076, -.070), (.046, -.086), (.017, -.074), (.004, -.026), (.003, .060), (.003, .120))
    tops = (.046, .046, .046, .050, .066, .072, .076, .078, .076, .072, .066, .050)
    middle = Vector((.046, .040))
    for i, at in enumerate(sole):
        inwards = (middle - Vector(at)).normalized()
        for name, z, inset in (("ground", -.006, .002), ("welt", thick, 0), ("vamp", thick + .001, .003), ("top", tops[i] + lift, .006)):
            x, y = Vector(at) + inwards * inset
            cloth.add(f"{name}{i}", (max(x, .002), y, z), body.FOOT)
    for name, (z, ring, held) in shaft.items():
        for i, (x, y) in enumerate(ring, 4):
            cloth.add(f"{name}{i}", (x, y, z), held)
    cloth.add("tongue0", (.026, .092, .072 + lift), body.FOOT)
    cloth.add("tongue1", (.066, .088, .072 + lift), body.FOOT)
    inside = (.046, .030, .030)
    for i in range(12):
        k = (i + 1) % 12
        for high, low, stuff in (("welt", "ground", bottom), ("top", "vamp", upper)):
            cloth.face(f"{high}{i} {high}{k} {low}{k} {low}{i}", stuff, inside)
        cloth.face(f"welt{i} welt{k} vamp{k} vamp{i}", bottom, (.046, .040, -1))
    cloth.face([f"ground{i}" for i in range(12)], bottom, inside)
    for line in ("top0 top1 top2 top3 tongue1 tongue0 top11", "top3 top4 tongue1", "top11 tongue0 top10", "tongue0 tongue1 ankle4 ankle10", "top4 ankle4 tongue1", "top10 tongue0 ankle10"):
        cloth.face(line, upper, inside)
    for i in range(4, 10):
        cloth.face(f"top{i} top{i + 1} ankle{i + 1} ankle{i}", upper, (.046, -.010, .060))
    names = list(shaft)
    for low, high in zip(names, names[1:]):
        for i in range(4, 11):
            k = 4 + (i - 3) % 7
            cloth.face(f"{low}{i} {low}{k} {high}{k} {high}{i}", upper, (.048, -.040, .2 if high == "rim" else (shaft[low][0] + shaft[high][0]) / 2))


def stockings(cloth, stuff, start):
    """Her own legs from this height up, in place of the skin. Where a long step pushes one through the skirt, it is only more cloth."""
    called = {i: name for name, i in body.points.items()}
    for i, f in enumerate(body.faces):
        if (i in body.boxer_faces or any({"thigh", "shin"} & set(body.weights[v]) for v in f)) and max(body.verts[v].z for v in f) > start:
            for v in f:
                if "leg_" + called[v] not in cloth.points:
                    cloth.add("leg_" + called[v], body.verts[v], body.weights[v])
            at = sum((body.verts[v] for v in f), Vector()) / len(f)
            level = np.interp(at.z, (.40, .50, .68, .84), (0, 1, 2, 3))
            core = (float(np.interp(level, (0, 1, 2, 3), (.048, .044, .060, .080))), float(np.interp(level, (0, 1, 2, 3), (-.040, -.010, -.002, 0))), at.z)
            cloth.face(["leg_" + called[v] for v in f], stuff, core if at.z < .86 else (0, 0, .96))


def waistband_weight(z):
    """For a waistband that goes on above a skirt, up under the top she wears with it."""
    spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
    return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}


def ragged_skirt():
    """Two layers of torn skirt over woollen stockings and a pair of tall boots. The skirt swings on ten strips of bones, below the hips."""
    cloth = Cloth()
    OVER, UNDER, LINING, BOOT, STOCKING, BELT = range(6)
    COLUMNS = 20
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts],
                                  [f for i, f in enumerate(body.faces) if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)] +
                                  [tuple(v + len(female.verts) for v in reversed(f)) for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)])

    def spot(column, z, out):
        """Close to her down to the hips, and wider and in deeper folds the lower it gets."""
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .880)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ([high, high - .02] if z < .95 else [high]))
        fall = max(0, .915 - z)
        flare = np.interp(fall, (0, .10, .25, .40, .60), (0, .030, .078, .108, .135))
        fold = (.5 if column % 2 else -.5) * np.interp(fall, (0, .10, .60), (0, .014, .040))
        return Vector((0, -.004, z)) + way * (near + out + flare + fold)

    JOINTS = (.930, .740, .540, .340)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0), (.12, .35)))
        if z > .950:
            return {"hips": 1 - spine, "spine": spine}
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):  # Bends softly at the joints.
            past = float(np.interp(z, (JOINTS[k] - .045, JOINTS[k] + .045), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        for strip in {column // 2, (column + 1) // 2 % (COLUMNS // 2)}:
            for k, part in enumerate(parts):
                if part * loose > .001:
                    held[f"skirt{strip}_{k}"] = part * loose * (.5 if column % 2 else 1)
        return held

    for c in range(0, COLUMNS, 2):
        cloth.strip(f"skirt{c // 2}", [spot(c, z, .012) for z in JOINTS])

    # How low each column of each layer hangs: torn into points.
    hems = {"over": (.60, .50, .58, .44, .55, .61, .52, .45, .57, .62, .50, .42, .55, .60, .49, .57, .43, .54, .61, .53),
            "under": (.41, .33, .43, .37, .30, .39, .43, .34, .38, .31, .42, .36, .29, .38, .43, .35, .31, .41, .36, .32)}
    layers = {"over": (.940, .020, (.900, .855, .780, .690), OVER), "under": (1.003, .007, (.985, .940, .890, .800, .690, .560), UNDER)}
    for layer, (start, out, levels, stuff) in layers.items():
        rows = [start, *levels, None]
        for i, level in enumerate(rows):
            for c in range(COLUMNS):
                z = hems[layer][c] if level is None else level
                at = spot(c, z, out if i or layer == "under" else .010)
                sway = float(np.interp(z, (.30, .75), (.013, 0)))
                cloth.add(f"{layer}{i}_{c}", at, weight(c, z), sway)
                centre = Vector((0, -.004, z))
                cloth.add(f"{layer}{i}_{c}_in", at + (centre - at).normalized() * .006, weight(c, z), sway)
        for i in range(len(rows) - 1):
            for c in range(COLUMNS):
                d = (c + 1) % COLUMNS
                quad = [f"{layer}{i}_{c}", f"{layer}{i}_{d}", f"{layer}{i + 1}_{d}", f"{layer}{i + 1}_{c}"]
                for suffix, own, inwards in (("", stuff, False), ("_in", LINING, True)):
                    q = [n + suffix for n in quad]
                    q = q if c % 2 else q[1:] + q[:1]  # Along the fold.
                    for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        middle = sum((cloth.points[n] for n in f), Vector()) / 3
                        cloth.face(f, own, (0, -.004, middle.z), inwards)
        for c in range(COLUMNS):  # Closes the waist, onto her skin.
            d = (c + 1) % COLUMNS
            cloth.face([f"{layer}0_{c}", f"{layer}0_{d}", f"{layer}0_{d}_in", f"{layer}0_{c}_in"], stuff, (0, -.004, start - .5))
    # A strip of leather, tied in front. Thin, and high enough to be hidden by the bodice's sash.
    place = lambda turn, up, out: spot(turn / 360 * COLUMNS, 1.010 + up, .004 + out)
    cosmetics.belt(cloth, "belt", BELT, place, lambda at: waistband_weight(at.z), .011, .005, 30)
    wide = Vector((1, 0, 0))
    cosmetics.ribbon(cloth, "knot", BELT, [(place(0, up, out), wide * .009, Vector((0, 1, 0))) for up, out in ((.014, .004), (.008, .010), (-.008, .010), (-.014, .004))], waistband_weight(1.010))
    for name, x, low in (("long", .007, .966), ("short", -.008, .976)):
        ends = [spot(0, z, out) + wide * x * by for z, out, by in ((1.000, .009, .6), ((1.000 + low) / 2, .012, 1.3), (low, .012, 1.9))]
        cosmetics.ribbon(cloth, name, BELT, [(at, wide * .005, Vector((0, 1, 0))) for at in ends], [weight(0, max(at.z, .951)) for at in ends], .003)
    belted = cloth.edges[BELT]
    skirt = dict(cloth.points), dict(cloth.weights), dict(cloth.sway), cloth.polygons, cloth.stuff, cloth.bones

    cloth = Cloth()
    shaft = {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
             "low": (.165, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
             "mid": (.270, ((.072, .012), (.092, -.033), (.076, -.080), (.048, -.087), (.021, -.080), (.004, -.043), (.032, .020)), body.SHIN),
             "calf": (.375, ((.084, .012), (.106, -.040), (.084, -.097), (.052, -.105), (.021, -.098), (.001, -.044), (.032, .024)), body.SHIN),
             "fold": (.398, ((.088, .016), (.111, -.040), (.088, -.101), (.052, -.110), (.019, -.102), (.001, -.044), (.030, .028)), body.SHIN),
             "rim": (.396, ((.074, -.004), (.092, -.041), (.074, -.085), (.052, -.092), (.031, -.087), (.007, -.044), (.036, .007)), body.SHIN)}
    shoe(cloth, shaft, BOOT, BOOT)

    stockings(cloth, STOCKING, .400)
    cloth.mirror()
    cloth.points |= skirt[0]
    cloth.weights |= skirt[1]
    cloth.sway |= skirt[2]
    cloth.polygons += skirt[3]
    cloth.stuff += skirt[4]
    cloth.bones = skirt[5]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        over = stuff == OVER
        hem = np.where(over, *(np.interp(round_, np.arange(COLUMNS + 1), (*hems[layer], hems[layer][0])) for layer in ("over", "under")))
        # Folds: lit along the ridges, dark in the valleys, which run out towards the waist.
        ridge = np.abs(np.mod(round_, 2) - 1)  # 0 on a ridge, 1 in a valley.
        strand = np.floor(round_ * 5)
        reach = .60 + .28 * chance(strand, 3)
        tone = np.where(over, 4, 3) - cosmetics.threads(column, deep, rows)
        tone = np.where((ridge < .16) & (z < .83), np.where(over, 5, 4), tone)
        tone = np.where((ridge > .80) & (z < reach + .15), np.where(over, 3, 2), tone)
        tone = np.where((ridge > .93) & (z < .80), np.where(over, 2, 1), tone)
        tone = np.where(~over & (z < .70) & (z > np.interp(round_, np.arange(COLUMNS + 1), (*hems["over"], hems["over"][0])) - .035), 1, tone)  # In the shade of the layer above.
        # Frayed at the ends, with a few threads pulled out further up.
        frayed = z - hem < .010 + .016 * chance(np.floor(round_ * 9), 7)
        tone = np.where(frayed, tone - 1, tone)
        tone = np.where(~over & (z > .962), 3 - 2 * (np.mod(column + deep, 4) == 0), tone)  # Gathered at the waistband.
        tone = np.where(stuff == LINING, 1 - (z > .62), tone)
        tone = np.where(stuff == STOCKING, 2 - (np.mod(column + deep, 3) == 0), tone)  # Ribbed.
        # Leather, darker at the sole, with laces up the front and a folded edge at the top.
        hide = 2 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        hide = np.where((z > .030) & (rows == 12) & (forward < .03), 1, hide)
        hide = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .024) & (z < .070), 1, hide)
        laces = (n[:, 1] > .35) & (side > .030) & (side < .068) & (z > .075) & (z < .360)
        hide = np.where(laces, 1, hide)
        hide = np.where(laces & (np.mod(rows, 4) == 0), 4, hide)
        hide = np.where((z > .372) & (np.abs(n[:, 2]) < .8), 3, hide)
        hide = np.where((z > .180) & (z < .215) & (chance(np.floor((column + deep) / 3), 5) > .5) & ~laces, 1, hide)  # Creased at the ankle.
        hide = np.where(z < .0205, 0, hide)
        hide = np.where(stuff == BELT, np.minimum(cosmetics.north_leather(p, n, belted, False) + 1, 4), hide)
        return np.where(((stuff == BOOT) | (stuff == BELT))[:, None], cosmetics.dye(BOOTS, hide), cosmetics.dye(cosmetics.SKIRT, tone))

    return cloth.result(paint)


def second_skin(chosen, thick, reshape, loose=0.0, side="rib3"):
    """Thin, skintight cloth: her own polygons, let out by `thick` metres, so that it moves exactly like her skin.

    chosen: which of the body's polygons. reshape gets name -> point and name -> weights, to move the ends. It can also leave points
    out and return polygons to go there instead, from the ones that are left and any new ones.
    loose: up to this height it hangs clear of her, so it gets an inside as well.
    side: one of the points on her side, to tell which way is out.
    """
    # Her polygons don't all go round the same way. Neighbours that do run along their shared edge in opposite directions.
    called = {i: name for name, i in body.points.items()}
    seed = next(f for f in chosen if body.points[side] in f)
    q = [body.verts[v] for v in seed]
    faces = [seed if sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).x > 0 else seed[::-1]]
    left = [f for f in chosen if f != seed]
    while left:
        sides = {e for f in faces for e in zip(f, f[1:] + f[:1])}
        found = [(f, own) for f in left for own in (f, f[::-1]) if any((b, a) in sides for a, b in zip(own, own[1:] + own[:1]))]
        assert found, "not in one piece"
        faces.append(found[0][1])
        left.remove(found[0][0])
    around = {}
    for f in faces:
        q = [body.verts[v] for v in f]
        for v in f:
            around.setdefault(v, []).append(sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized())
    points, weights, ways = {}, {}, {}
    for v, normals in around.items():  # As far from every polygon round it.
        flat = [list(n) for n in normals] + ([[-n.x, n.y, n.z] for n in normals] if body.verts[v].x == 0 else [])
        out = Vector(np.linalg.lstsq(np.array(flat), np.full(len(flat), thick), rcond=.3)[0])
        ways[called[v]] = sum(normals, Vector()).normalized()
        points[called[v]] = body.verts[v] + Vector((0 if body.verts[v].x == 0 else out.x, out.y, out.z))
        weights[called[v]] = dict(body.weights[v])
    panels = reshape(points, weights) or []
    for n, at in points.items():
        ways.setdefault(n, Vector((at.x, at.y + .010, 0)).normalized())

    def fold(f):
        """The triangles that take up the most room, so that bent polygons fold outwards."""
        options = [(0, [])] if len(f) < 3 else []
        for k in range(1, len(f) - 1):
            (one, before), (two, after) = fold(f[:k + 1]), fold(f[k:])
            options.append((one + two + points[f[0]].cross(points[f[k]]).dot(points[f[-1]]), before + after + [(f[0], f[k], f[-1])]))
        return max(options)

    polygons = [t for f in [tuple(called[v] for v in f) for f in faces] + panels if all(n in points for n in f) for t in fold(f)[1]]
    # Every open edge turns in to the skin.
    sides = {e for f in polygons for e in zip(f, f[1:] + f[:1])}
    for a, b in sorted(sides):
        if (b, a) in sides or points[a].x == points[b].x == 0:
            continue
        for v in (a, b):
            if v + "_in" not in points:
                at = points[v] - ways[v] * (thick + .004)
                points[v + "_in"], weights[v + "_in"] = Vector((0 if points[v].x == 0 else at.x, at.y, at.z)), weights[v]
        polygons.append((b, a, a + "_in", b + "_in"))
    for f in [f for f in polygons if all(points[n].z < loose and not n.endswith("_in") for n in f)]:
        for v in f:
            if v + "_lining" not in points:
                at = points[v] - ways[v] * .002
                points[v + "_lining"], weights[v + "_lining"] = Vector((0 if points[v].x == 0 else at.x, at.y, at.z)), weights[v]
        polygons.append(tuple(v + "_lining" for v in reversed(f)))
    order = {n: k for k, n in enumerate(points)}
    return list(points.values()), [tuple(order[n] for n in f) for f in polygons], list(weights.values())


def baby_tee():
    """A short T-shirt of thin cloth: tight on the shoulders and across the middle of the bust, and hanging straight down from there.
    Her skin stays under it, so it leaves her stomach bare."""
    THICK = .003
    parts = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "arm0", "arm1", "arm2", "arm3")
    called = {i: name for name, i in body.points.items()}
    chosen = [tuple(f) for f in body.faces if all(called[v].startswith(parts) for v in f)]
    necks, ends = [], {}

    def reshape(points, weights):
        def move(name, to, t):
            """Along the edge to another point."""
            points[name] = points[name].lerp(points[to], t)
            both = {**weights[name], **weights[to]}
            weights[name] = {bone: w for bone in both if (w := weights[name].get(bone, 0) * (1 - t) + weights[to].get(bone, 0) * t) > .001}

        for i in range(7):  # The collar, a little below the neck.
            move(f"base{i}", ("clav0", "clav1", "clav2", "trap0", "trap1", "blade0", "blade1")[i], .40)
        for k in "pqrstv":
            move("arm3" + k, "arm2" + k, .20)
        # Below the shoulders it doesn't follow every curve, or it would look painted on. Smooth panels, from the front round to the back:
        # tight straight across the bust, and hanging from it.
        for name in list(points):
            if name.startswith(("sternum", "pec", "under", "rib", "waist", "bust")):
                del points[name], weights[name]
        rows = {"high": (1.352, {"chest": 1}, ((0, .046), (.036, .054), (.074, .050))),
                "top": (1.316, {"chest": 1}, ((0, .084), (.036, .092), (.072, .095), (.108, .086))),
                "bust": (1.262, {"chest": 1}, ((0, .1240), (.036, .1262), (.080, .1272), (.1275, .0930))),
                "low": (1.215, {"chest": .85, "spine": .15}, ((0, .1240), (.036, .1265), (.080, .1275), (.123, .086), (.128, -.010), (.118, -.076), (.074, -.110), (0, -.100))),
                "hem": (1.150, {"chest": .5, "spine": .5}, ((0, .1230), (.036, .1255), (.079, .1260), (.120, .074), (.120, -.010), (.108, -.064), (.066, -.097), (0, -.088)))}
        for row, (z, weight, spots) in rows.items():
            for i, (x, y) in enumerate(spots):
                points[f"{row}{i}"], weights[f"{row}{i}"] = Vector((x, y, z)), weight
        panel = Cloth()
        panel.points = points
        for line in """
clav0 clav1 high1 high0
clav1 clav2 high2 high1
clav2 arm1p high2
high0 high1 top1 top0
high1 high2 top2 top1
high2 top3 top2
high2 arm1p top3
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade2 low6 low5
blade2 blade3 low7 low6
""".strip().splitlines() + [f"low{i} low{i + 1} hem{i + 1} hem{i}" for i in range(7)]:
            panel.face(line, 0, (.01, -.010, 1.25))
        panel.clear(0, 1.16, 1.385, THICK, arms=False)
        necks.extend(tuple(points[f"base{i}"]) for i in range(7))
        ends["shoulder"] = np.mean([body.verts[body.points["arm1" + k]] for k in "pqrst"], 0)
        ends["sleeve"] = np.mean([points["arm3" + k] for k in "pqrstv"], 0)
        return [tuple(f) for f in panel.polygons]

    points, polygons, weights = second_skin(chosen, THICK, reshape, 1.245)
    shoulder = ends["shoulder"]
    end = float(np.linalg.norm(ends["sleeve"] - shoulder))
    down = (ends["sleeve"] - shoulder) / end
    hem = float(np.mean([at.z for at in points if at.z < 1.17]))
    # The print: the initials of the game over a line. Each row from the top, read from the front.
    PRINT = """
#..#.####..###.
#..#.#....#....
#..#.###..#.##.
#..#.#....#..#.
#..#.#....#..#.
.##..####..###.
...............
###############
""".strip().splitlines()

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5).astype(int) for v in (side, forward, z))
        across = np.floor(p[:, 0] * cosmetics.DENSITY + .5).astype(int)
        front = n[:, 1] > .3
        tone = 4 + (n[:, 2] > .55) - (n[:, 2] < -.35)
        sleeve = side > .128
        # Soft folds: pulled tight across the bust from the armpits, and hanging from it.
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        for a, b in (((.122, 1.276), (.090, 1.268)), ((.118, 1.292), (.098, 1.282)), ((.074, 1.232), (.078, 1.186)), ((.040, 1.226), (.036, 1.190)), ((.104, 1.226), (.100, 1.196))):
            tone = np.where(front & ~sleeve & (near(a, b) < .0045), 3, tone)
        for a, b in (((.104, 1.290), (.070, 1.272)), ((.090, 1.235), (.040, 1.220)), ((.080, 1.200), (.030, 1.186))):
            tone = np.where((n[:, 1] < -.3) & ~sleeve & (near(a, b) < .0045), 3, tone)
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25) & ~sleeve, 2, tone)  # The side seam.
        # The ribbed collar, and a stitched seam round each hem.
        away = np.min([np.hypot(np.hypot(side - (a[0] + (b[0] - a[0]) * t), forward - (a[1] + (b[1] - a[1]) * t)), z - (a[2] + (b[2] - a[2]) * t))
                       for a, b in zip(necks, necks[1:]) for t in np.linspace(0, 1, 9)], 0)
        tone = np.where(away < .013, 3, tone)
        tone = np.where((z < hem + .018) & (z > hem + .010) & ~sleeve, 2, tone)
        along = (np.stack([side, forward, z], 1) - shoulder) @ down
        tone = np.where(sleeve & (np.abs(along - end + .014) < .004), 2, tone)
        for line, code in enumerate(PRINT):
            for spot, mark in enumerate(code):
                if mark == "#":
                    tone = np.where(front & (rows == 167 - line) & (across == 7 - spot), 6, tone)
        tone = np.where((n[:, 0] * p[:, 0] + n[:, 1] * (forward + .010) < 0) & (z < 1.214) & ~sleeve, 1, tone)  # Its inside.
        return cosmetics.dye(cosmetics.TEE, tone)

    return points, polygons, paint, None, weights


def fitted_tee(collar=(.40,) * 7, tucked=False):
    """A skintight T-shirt that ends right at the waistline, with short, snug sleeves. collar: how far below the neck it starts, from the front round.
    tucked: tighter still, and it goes on inside whatever she wears below.
    Returns its points, polygons and weights, the spots along the collar, and tee_tones() for it. It is pulled straight across the bust and follows her down to the waist, with her skin under it."""
    THICK = .003
    parts = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "arm0", "arm1", "arm2", "arm3") + (("navel", "band", "side") if tucked else ())
    called = {i: name for name, i in body.points.items()}
    chosen = [tuple(f) for f in body.faces if all(called[v].startswith(parts) for v in f)]
    necks, ends = [], {}

    def reshape(points, weights):
        def move(name, to, t):
            """Along the edge to another point."""
            points[name] = points[name].lerp(points[to], t)
            both = {**weights[name], **weights[to]}
            weights[name] = {bone: w for bone in both if (w := weights[name].get(bone, 0) * (1 - t) + weights[to].get(bone, 0) * t) > .001}

        for i in range(7):  # The collar, a little below the neck.
            move(f"base{i}", ("clav0", "clav1", "clav2", "trap0", "trap1", "blade0", "blade1")[i], collar[i])
        # The sleeves are snug, and only stand off a little at the end.
        for row, by, t in (("arm1", .005, 0), ("arm2", .011, 0), ("arm3", .009, 0)) if tucked else (("arm1", .004, 0), ("arm2", .007, 0), ("arm3", .012, .12)):
            here = {k: body.verts[body.points[row + k]].lerp(body.verts[body.points[row[:3] + str(int(row[3]) + 1) + k]], t) for k in "pqrstv" if row + k in points}
            middle = sum(here.values(), Vector()) / len(here)
            for k, at in here.items():
                way = (at - middle).normalized()
                points[row + k] = at + way * by * (1 if way.x > -.3 or tucked else .35) + Vector((by * .35, 0, by * .15 if way.x > .3 else 0))
        # Below the shoulders it doesn't follow every curve, or it would look painted on. Smooth panels, from the front round to the back:
        # tight straight across the bust, then along her ribs and waist, and over the top of whatever she wears below.
        for name in list(points):
            if name.startswith(("sternum", "pec", "under", "rib", "bust") if tucked else ("sternum", "pec", "under", "rib", "waist", "bust")):
                del points[name], weights[name]
        rows = {"high": (1.352, {"chest": 1}, ((0, .046), (.036, .054), (.074, .050))),
                "top": (1.316, {"chest": 1}, ((0, .084), (.036, .092), (.072, .095), (.108, .086))),
                "bust": (1.262, {"chest": 1}, ((0, .1250), (.036, .1272), (.080, .1282), (.1280, .0935))),
                "low": (1.215, {"chest": .9, "spine": .1}, ((0, .1120), (.037, .1135), (.088, .1090), (.123, .080), (.126, -.012), (.118, -.076), (.070, -.090), (0, -.086))),
                "rib": (1.165, {"chest": .55, "spine": .45}, ((0, .1030), (.036, .1020), (.074, .0940), (.104, .056), (.111, -.008), (.101, -.054), (.062, -.074), (0, -.070))),
                "mid": (1.120, {"spine": 1}, ((0, .1045), (.038, .1020), (.072, .0930), (.097, .054), (.1055, -.008), (.093, -.046), (.057, -.066), (0, -.061))),
                "hip": (1.078, {"hips": .15, "spine": .85}, ((0, .1125), (.042, .1090), (.084, .0970), (.113, .056), (.1220, -.008), (.108, -.054), (.071, -.083), (0, -.074))),
                "over": (1.030, {"hips": .45, "spine": .55}, ((0, .1180), (.046, .1170), (.094, .1060), (.127, .063), (.1390, -.008), (.125, -.064), (.079, -.100), (0, -.090))),
                "lap": (1.002, {"hips": .6, "spine": .4}, ((0, .1225), (.046, .1215), (.100, .1130), (.136, .071), (.1510, -.008), (.137, -.073), (.084, -.114), (0, -.103))),
                "hem": (.966, {"hips": .75, "spine": .25}, ((0, .1225), (.050, .1245), (.110, .1200), (.144, .082), (.158, -.007), (.146, -.080), (.087, -.127), (0, -.112)))}
        if tucked:
            for name in points:  # Closer to her skin towards the bottom, to stay inside what she wears below.
                if name.startswith(("waist", "navel", "band", "side")):
                    points[name] = points[name].lerp(body.verts[body.points[name]], .6)
            for row in ("rib", "mid", "hip", "over", "lap", "hem"):
                del rows[row]
            # Round over the bust, and then hanging a little clear of the hollow under it.
            rows |= {"up": (1.292, {"chest": 1}, ((0, .1060), (.036, .1120), (.078, .1135), (.120, .0900))),
                     "bust": (1.256, {"chest": 1}, ((0, .1230), (.036, .1265), (.080, .1275), (.1270, .0910))),
                     "below": (1.222, {"chest": 1}, ((0, .1200), (.036, .1230), (.080, .1215), (.1235, .0840))),
                     "low": (1.195, {"chest": .85, "spine": .15}, [(0, 0)] * 4 + [(.1165, -.010), (.104, -.062), (.063, -.078), (0, -.072)])}
            # From there to her waist: folding in a little under the bust, but in one even curve at its outer edges.
            # Row by row: how high, how far along it at the edges, how far in under the bust, and how far along for what starts lower, at her side and back.
            waist = [points[f"waist{i}"].xy for i in range(7)]
            waist.insert(1, (waist[0] + waist[1]) / 2)
            above, start = [Vector(at) for at in rows["below"][2]], [Vector(at) for at in rows["low"][2]]
            for row, z, weight, t, fold, late in (("low", 1.195, {"chest": .85, "spine": .15}, .11, .42, 0), ("slope", 1.163, {"chest": .55, "spine": .45}, .43, .76, .36), ("tight", 1.128, {"chest": .2, "spine": .8}, .80, .94, .76)):
                rows[row] = (z, weight, [(above[i].lerp(waist[i], t).x, above[i].lerp(waist[i], (fold, fold, fold * .8 + t * .2, t)[i]).y) if i < 4 else tuple(start[i].lerp(waist[i], late)) for i in range(8)])
        for row, (z, weight, spots) in rows.items():
            for i, (x, y) in enumerate(spots):
                points[f"{row}{i}"], weights[f"{row}{i}"] = Vector((x, y, z)), weight
        panel = Cloth()
        panel.points = points
        lines = """
clav0 clav1 high1 high0
clav1 clav2 high2 high1
clav2 arm1p high2
high0 high1 top1 top0
high1 high2 top2 top1
high2 top3 top2
high2 arm1p top3
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade2 low6 low5
blade2 blade3 low7 low6
""".strip()
        if tucked:  # Two more rows, over and under the bust.
            for old, new in (("top0 top1 bust1 bust0", "top0 top1 up1 up0\nup0 up1 bust1 bust0"), ("top1 top2 bust2 bust1", "top1 top2 up2 up1\nup1 up2 bust2 bust1"),
                             ("top2 top3 bust3 bust2", "top2 top3 up3 up2\nup2 up3 bust3 bust2"), ("top3 arm1p arm2p bust3", "top3 arm1p arm2p up3\nup3 arm2p bust3"),
                             ("bust0 bust1 low1 low0", "bust0 bust1 below1 below0\nbelow0 below1 low1 low0"), ("bust1 bust2 low2 low1", "bust1 bust2 below2 below1\nbelow1 below2 low2 low1"),
                             ("bust2 bust3 low3 low2", "bust2 bust3 below3 below2\nbelow2 below3 low3 low2"), ("bust3 arm2p low4 low3", "bust3 arm2p below3\nbelow3 arm2p low4 low3")):
                lines = lines.replace(old, new)
        for line in lines.splitlines() + ([f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}" for a, b in (("low", "slope"), ("slope", "tight")) for i in range(7)]
                                            + ["tight0 tight1 waist0", "tight1 tight2 waist1 waist0"] + [f"tight{i + 1} tight{i + 2} waist{i + 1} waist{i}" for i in range(1, 6)] if tucked else  # From there down, her own shape.
                                            [f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}" for a, b in (("low", "rib"), ("rib", "mid"), ("mid", "hip"), ("hip", "over"), ("over", "lap"), ("lap", "hem")) for i in range(7)]):
            panel.face(line, 0, (.01, -.010, 1.25))
        panel.clear(0, 1.11 if tucked else .97, 1.385, THICK, arms=False)
        necks.extend(tuple(points[f"base{i}"]) for i in range(7))
        ends["shoulder"] = np.mean([body.verts[body.points["arm1" + k]] for k in "pqrst"], 0)
        ends["sleeve"] = np.mean([points["arm3" + k] for k in "pqrstv"], 0)
        return [tuple(f) for f in panel.polygons]

    points, polygons, weights = second_skin(chosen, THICK, reshape, 1.260)
    return points, polygons, weights, necks, lambda p, n: cosmetics.tee_tones(p, n, necks, .900 if tucked else .966, .126, ends["shoulder"], ends["sleeve"])


def band_tee():
    """The fitted T-shirt, skintight and tucked in, with the print of a band from the lobby's posters."""
    points, polygons, weights, _, tones = fitted_tee(tucked=True)

    def paint(p, n, soft, _):
        flat = n.copy()
        flat[:, 2] = np.maximum(n[:, 2], -.3)  # Thin cloth: no painted shadow under the bust or across her back.
        tone, sleeve, along = tones(p, flat)
        tone = np.where((tone == 2) & ~sleeve & (n[:, 1] > .3) & (p[:, 2] > 1.1) & (p[:, 2] < 1.29), 3, tone)  # Nor folds, which would look like creases under it.
        return cosmetics.print_tee(p, n, (tone, sleeve, along), 167)

    return points, polygons, paint, None, weights


def work_polo(chain):
    """The fitted T-shirt with the folded collar of his."""
    points, polygons, weights, necks, tones = fitted_tee((.85, .45, .30, .30, .30, .30, .30))
    order = [min(range(len(points)), key=lambda i: (points[i] - Vector(at)).length) for at in necks]
    kinds = cosmetics.polo_collar(points, polygons, weights, order, .80)
    return points, polygons, cosmetics.polo_paint(chain, kinds, tones, necks[0][2], 171, 163, 8), kinds, weights


def colbys_polo():
    return work_polo("colbys")


def ivory_keep_polo():
    return work_polo("ivory_keep")


def baggy_cargos():
    """Wide, low-slung cargo pants with sagging side pockets on tie cords, bunched up over a pair of sneakers."""
    cloth = Cloth()
    CLOTH, POCKET, CORD, LINING, SHOE, SOLE = range(6)
    hips = lambda leg: {"hips": 1 - leg, "thigh": leg} if leg else {"hips": 1}

    # The seat, from the front centre round to the back centre.
    seat = {"edge": (.997, ((0, .097), (.058, .094), (.106, .062), (.126, -.005), (.113, -.054), (.064, -.092), (0, -.079)), [{"hips": .65, "spine": .35}] * 7),
            "waist": (1.001, ((0, .112), (.066, .108), (.120, .072), (.143, -.005), (.128, -.064), (.074, -.107), (0, -.093)), [{"hips": .65, "spine": .35}] * 7),
            "band": (.958, ((0, .115), (.074, .111), (.130, .075), (.158, -.006), (.149, -.073), (.085, -.129), (0, -.106)), [{"hips": .85, "spine": .15}] * 7),
            "hip": (.885, ((0, .124), (.085, .125), (.152, .084), (.182, -.006), (.168, -.082), (.096, -.143), (0, -.122)), [hips(leg) for leg in (0, .25, .35, .4, .35, .25, 0)])}
    for name, (z, spots, weights) in seat.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    for (high, _), (low, _) in zip(seat.items(), list(seat.items())[1:]):
        for i in range(6):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", CLOTH, (0, 0, .5 if high == "edge" else seat[low][0]))
    cloth.add("hip7", (0, -.055, .806), {"hips": 1})
    cloth.add("hip8", (0, .048, .812), {"hips": 1})

    # The legs, in rings that go on round the inside: front, outside, back, inside. Below they fall in folds over the shoes.
    corners = ((-.60, .88), (.06, 1), (.72, .72), (1, 0), (.74, -.72), (.08, -1), (-.60, -.88), (-1, -.36), (-1, .36))
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.770, .004, .192, .126, -.132, 0, body.THIGH), "thigh": (.665, .004, .190, .124, -.126, 0, body.THIGH), "over": (.575, .004, .184, .126, -.116, 0, body.THIGH),
             "knee": (.505, .003, .178, .130, -.106, 0, knee), "under": (.445, .003, .178, .114, -.116, .006, body.SHIN), "shin": (.350, .003, .180, .106, -.128, 0, body.SHIN),
             "calf": (.262, .003, .178, .100, -.130, .004, body.SHIN),
             "fold0": (.222, .001, .188, .118, -.146, .014, body.SHIN), "fold1": (.196, .006, .164, .096, -.122, .014, body.SHIN),
             "fold2": (.158, .001, .184, .120, -.144, -.010, body.SHIN), "fold3": (.132, .007, .160, .094, -.120, -.008, body.SHIN),
             "fold4": (.098, .001, .178, .124, -.142, .012, body.SHIN), "fold5": (.066, .003, .164, .110, -.130, .020, body.SHIN),
             "hem": (.044, .006, .150, .100, -.120, .022, body.SHIN), "inner": (.060, .018, .116, .062, -.088, .022, body.SHIN)}
    middles = {}
    for name, (z, near, far, front, back, tilt, weight) in rings.items():
        middle = Vector(((near + far) / 2, (front + back) / 2, z))
        middles[name] = middle
        for k, (u, v) in enumerate(corners):
            lean = .008 * math.sin(k * 2.4 + z * 40) if name.startswith("fold") else 0
            cloth.add(f"{name}{k}", middle + Vector((u * (far - near) / 2, v * (front - back) / 2, tilt * v + lean)), weight[k] if isinstance(weight, list) else weight)
    names = ["hip", *rings]
    for high, low in zip(names, names[1:]):
        for k in range(9):
            m = (k + 1) % 9
            inside = (middles.get(high, middles["crotch"] + Vector((0, 0, .06))) + middles[low]) / 2
            cloth.face(f"{high}{k} {high}{m} {low}{m} {low}{k}", LINING if low == "inner" else CLOTH, inside + Vector((0, 0, .3)) if low == "inner" else inside)

    # The side pockets: bags that sag at the bottom, gathered at the top.
    levels = sorted((z, name) for name, (z, *_) in rings.items() if z > .3)

    def side(turn, z, out):
        """A spot on the outside of the leg: turn goes by the numbers of the corners."""
        k, t = int(turn), turn - int(turn)
        spots = [cloth.points[f"{name}{k}"].lerp(cloth.points[f"{name}{k + 1}"], t) for _, name in levels]
        at = Vector([float(np.interp(z, [level for level, _ in levels], [spot[axis] for spot in spots])) for axis in range(3)])
        way = Vector((at.x - .070, at.y * .75, 0)).normalized()
        return Vector((at.x, at.y, z)) + way * out

    turns, grid = (2.10, 2.28, 3.0, 3.66, 3.84), []
    for i, (z, out) in enumerate(((.722, -.006), (.716, .013), (.692, .018), (.610, .032), (.545, .040), (.522, -.006))):
        grid.append([])
        for j, turn in enumerate(turns):
            edge = j in (0, 4)
            cloth.add(f"bag{i}_{j}", side(turn, z + (.006 if j == 2 and i in (0, 1) else 0) - (.006 if j == 2 and i > 3 else 0), -.006 if edge else out * (1.12 if j == 2 else 1)), body.THIGH)
            grid[-1].append(f"bag{i}_{j}")
    core = Vector((.110, 0, .620))
    for high, low in zip(grid, grid[1:]):
        for j in range(4):
            cloth.face([high[j], high[j + 1], low[j + 1], low[j]], POCKET, core)
    # A cord on either side of each, in a loop with a loose end.
    for name, turn in (("front", 2.20), ("back", 3.74)):
        spots, path = [], ((.706, .016, 0), (.668, .040, .12), (.560, .050, .20), (.462, .040, .30))
        for i, (z, out, more) in enumerate(path):
            at = side(turn + (-more if name == "front" else more), z, out)
            along = Vector((0, 1, 0)) if abs(at.x) > abs(at.y) else Vector((1, .6 if at.y < 0 else -.6, 0)).normalized()
            spots.append(at)
            for end, by in (("a", .007), ("b", -.007)):
                cloth.add(f"{name}{i}{end}", at + along * by, (body.THIGH, body.THIGH, {f"cord{name}r_0": .5, f"cord{name}r_1": .5}, {f"cord{name}r_1": 1})[i])
        cloth.strip(f"cord{name}r", spots[1:], "thigh_r")
        for i in range(len(path) - 1):
            q = f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a"
            cloth.face(q, CORD, core)
            cloth.face(q, CORD, core, True)

    cloth.clear(CLOTH, .945, .999)
    shoe(cloth, {"ankle": (.104, ((.070, .046), (.085, -.016), (.072, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.024, .048)), body.FOOT),
                 "collar": (.136, ((.068, .030), (.082, -.020), (.070, -.066), (.046, -.074), (.021, -.066), (.007, -.024), (.027, .032)), body.FOOT),
                 "rim": (.132, ((.056, .010), (.064, -.022), (.056, -.050), (.046, -.054), (.034, -.050), (.022, -.024), (.036, .010)), body.FOOT)}, SHOE, SOLE, thick=.034, lift=.012)
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        within = lambda v, low, high: (v > low) & (v < high)
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        line = lambda where, *ends, width=.0055: where & (near(*ends) < width)
        # Folds: deep in the bunch at the bottom, and hanging from the hips and the knees above.
        light = (n[:, 2] > .2) & (z < .27)
        dark = (n[:, 2] < -.22) & (z < .27)
        crease = dark & False
        for ends in (((.030, .850), (.100, .800)), ((.040, .790), (.090, .735)), ((.150, .860), (.120, .800)), ((.060, .690), (.100, .640)), ((.050, .420), (.120, .385)), ((.150, .400), (.100, .350)), ((.040, .330), (.110, .295))):
            crease |= line(front, *ends)
        for ends in (((.030, .830), (.110, .780)), ((.150, .800), (.090, .740)), ((.040, .540), (.140, .520)), ((.050, .490), (.150, .470)), ((.060, .400), (.140, .360)), ((.040, .320), (.120, .290))):
            crease |= line(back, *ends)
        # Darts at the knees, that make them stand out: a tuck from either side, above and below.
        tucks = [((.006, .548), (.066, .536)), ((.172, .556), (.112, .540)), ((.006, .462), (.070, .474)), ((.172, .452), (.108, .470))]
        for ends in tucks:
            dark |= line(n[:, 1] > .2, *ends, width=.0045)
            light |= line(n[:, 1] > .2, *((x, high + .009) for x, high in ends), width=.0045)
        # Seams: down the outside, the fly, and slanted hip pockets.
        dark |= outside & (deep == 0) & within(z, .27, .950)
        dark |= (column == 0) & within(z, .82, .955) | front & (column == 4) & within(z, .880, .955) | line(front, (.031, .880), (.004, .862), width=.004)
        dark |= line(~back & (z < .955), (.092, .955), (.150, .880), width=.004)
        tone = np.where(dark, 2, np.where(crease, 3, np.where(light, 5, 4)))
        # The coin pocket on her right hip, with a flap, and flat pockets behind.
        coin = front & within(p[:, 0], .052, .106) & within(z, .846, .918)
        tone = np.where(coin, 4, tone)
        tone = np.where(coin & (~within(p[:, 0], .059, .099) | (z < .853)), 2, tone)
        tone = np.where(coin & within(z, .887, .918), 5, tone)
        tone = np.where(coin & within(z, .880, .8875), 1, tone)
        tone = np.where(coin & within(z, .892, .901) & within(p[:, 0], .074, .084), 1, tone)
        seat = back & within(side, .036, .104) & within(z, .846, .925)
        tone = np.where(seat & (~within(side, .043, .097) | (z < .853) | within(z, .895, .902)), 2, tone)
        # The waistband, with loops and two buttons.
        belt = within(z, .957, 1.002)
        tone = np.where(belt, 4, tone)
        tone = np.where(within(z, .955, .963), 2, tone)
        tone = np.where(belt & (np.isin(column, (8, 9)) & (front | back) | outside & (np.abs(deep) < 1.5)), 5, tone)
        tone = np.where(belt & (np.isin(column, (7, 10)) & (front | back) | outside & (np.abs(deep) == 2)), 3, tone)
        tone = np.where(front & (column <= 0) & (np.isin(rows, (126, 119))), 1, tone)
        tone = np.where((n[:, 2] > .8) & (z > .985), 1, tone)
        # The side pockets: gathered under a hem at the top, darker underneath.
        bag = 4 + (n[:, 2] > .35) - (n[:, 2] < -.3) * 2
        bag = np.where(within(z, .694, .702), 2, bag)
        bag = np.where(within(z, .640, .694) & (np.mod(deep, 4) == 0), 3, bag)
        bag = np.where((np.abs(across) < .45) & (n[:, 2] < .6), 2, bag)
        bag = np.where(within(z, .528, .550) & (np.abs(n[:, 2]) < .7), 3, bag)
        tone = np.select([stuff == POCKET, stuff == CORD, stuff == LINING], [bag, np.where(z < .480, 2, 5), 0], tone)
        # Sneakers: a thick sole with a groove, a toe cap, a stripe down the side, and laces.
        canvas = 2 + (n[:, 2] > .5) - (n[:, 2] < -.3)
        canvas = np.where((np.floor((forward - .112) * cosmetics.DENSITY + .5) == 0) & (z > .040), 0, canvas)
        canvas = np.where((forward > .116) & (n[:, 2] > .3), 3, canvas)
        stripe = (np.abs(n[:, 0]) > .5) & (np.abs(z - .058 - (forward - .010) * .30) < .0065) & within(forward, -.030, .070)
        canvas = np.where(stripe, 4, canvas)
        canvas = np.where((np.floor((forward + .052) * cosmetics.DENSITY + .5) == 0) & (z < .100), 0, canvas)
        laces = within(side, .024, .070) & within(forward, .040, .106) & (n[:, 2] > .3)
        canvas = np.where(laces, np.where(np.mod(deep, 3) == 0, 4, 1), canvas)
        rubber = 2 - (np.abs(rows - 2) < .5) - (n[:, 2] < -.7)
        return cosmetics.dye(cosmetics.CARGOS, np.select([stuff == SHOE, stuff == SOLE], [6 + canvas, 11 + rubber], tone))

    return cloth.result(paint)


def jeans_cut(rings, collar, more=None):
    """Pants that fit at the waist and rest on a pair of shoes. rings: the legs from the top down, as name -> (height, inside, outside, front, back, tilt, weight).
    collar: how high the shoes reach. more: adds to the right half. Returns the cloth, and what its stuffs are."""
    cloth = Cloth()
    CLOTH, LINING, SHOE, SOLE = range(4)
    hips = lambda leg: {"hips": 1 - leg, "thigh": leg} if leg else {"hips": 1}

    # The seat, from the front centre round to the back centre.
    seat = {"edge": (.970, ((0, .098), (.060, .095), (.112, .063), (.136, -.005), (.124, -.060), (.072, -.104), (0, -.086)), [{"hips": .75, "spine": .25}] * 7),
            "waist": (.974, ((0, .110), (.068, .106), (.122, .071), (.147, -.005), (.136, -.068), (.078, -.118), (0, -.099)), [{"hips": .75, "spine": .25}] * 7),
            "band": (.928, ((0, .112), (.075, .110), (.132, .073), (.159, -.006), (.148, -.074), (.084, -.129), (0, -.108)), [hips(leg) for leg in (0, .1, .14, .16, .14, .1, 0)]),
            "hip": (.885, ((0, .114), (.082, .114), (.143, .076), (.171, -.006), (.158, -.079), (.090, -.138), (0, -.116)), [hips(leg) for leg in (0, .25, .35, .4, .35, .25, 0)])}
    for name, (z, spots, weights) in seat.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    for (high, _), (low, _) in zip(seat.items(), list(seat.items())[1:]):
        for i in range(6):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", CLOTH, (0, 0, .5 if high == "edge" else seat[low][0]))
    cloth.add("hip7", (0, -.055, .818), {"hips": 1})
    cloth.add("hip8", (0, .048, .824), {"hips": 1})

    # The legs, in rings that go on round the inside: front, outside, back, inside.
    corners = ((-.60, .88), (.06, 1), (.72, .72), (1, 0), (.74, -.72), (.08, -1), (-.60, -.88), (-1, -.36), (-1, .36))
    middles = {}
    for name, (z, near, far, front, back, tilt, weight) in rings.items():
        middle = Vector(((near + far) / 2, (front + back) / 2, z))
        middles[name] = middle
        for k, (u, v) in enumerate(corners):
            lean = .009 * math.sin(k * 2.4 + z * 40) if name.startswith("fold") else 0
            cloth.add(f"{name}{k}", middle + Vector((u * (far - near) / 2, v * (front - back) / 2, tilt * v + lean)), weight[k] if isinstance(weight, list) else weight)
    names = ["hip", *rings]
    for high, low in zip(names, names[1:]):
        for k in range(9):
            m = (k + 1) % 9
            inside = (middles.get(high, middles["crotch"] + Vector((0, 0, .06))) + middles[low]) / 2
            cloth.face(f"{high}{k} {high}{m} {low}{m} {low}{k}", LINING if low == "inner" else CLOTH, inside + Vector((0, 0, .3)) if low == "inner" else inside)
    cloth.clear(CLOTH, .84, .972, arms=False)
    shoe(cloth, {"ankle": (.104, ((.070, .046), (.085, -.016), (.072, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.024, .048)), body.FOOT),
                 "collar": (collar, ((.068, .030), (.082, -.020), (.070, -.066), (.046, -.074), (.021, -.066), (.007, -.024), (.027, .032)), body.FOOT),
                 "rim": (collar - .004, ((.056, .010), (.064, -.022), (.056, -.050), (.046, -.054), (.034, -.050), (.022, -.024), (.036, .010)), body.FOOT)}, SHOE, SOLE, thick=.032, lift=.012)
    if more:
        more(cloth)
    cloth.mirror()
    return cloth, LINING, SHOE, SOLE


def baggy_jeans():
    """Like his: they fit at the waist, get wider all the way down, and rest on a pair of high-top sneakers."""
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.775, .004, .178, .112, -.126, 0, body.THIGH), "thigh": (.665, .004, .178, .112, -.120, 0, body.THIGH), "over": (.575, .004, .181, .116, -.116, 0, body.THIGH),
             "knee": (.505, .003, .183, .120, -.114, 0, knee), "under": (.445, .003, .186, .116, -.124, .004, body.SHIN), "shin": (.340, .003, .194, .115, -.138, 0, body.SHIN),
             "calf": (.235, .002, .197, .115, -.144, .003, body.SHIN),
             "fold0": (.172, .001, .200, .122, -.149, -.014, body.SHIN), "fold1": (.152, .003, .192, .114, -.141, -.014, body.SHIN),
             "fold2": (.114, .001, .201, .126, -.150, .012, body.SHIN), "fold3": (.095, .003, .194, .118, -.143, .014, body.SHIN),
             "hem": (.043, .002, .199, .130, -.152, .036, body.SHIN), "inner": (.075, .018, .130, .070, -.095, .030, body.SHIN)}
    cloth, LINING, SHOE, SOLE = jeans_cut(rings, .150)

    def paint(p, n, stuff):
        result = cosmetics.denim(p, n, lambda z: np.full(len(z), .092), (.934, .974), (1, .152, (), .087, .0555), (-.086, .168, .046, .020, .032), stuff == SHOE, stuff == SOLE)
        return np.where((stuff == LINING)[:, None], cosmetics.dye(cosmetics.JEANS, np.full(len(p), 21)), result)

    return cloth.result(paint)


def khakis():
    """Like his: straight, with a crease ironed down the front, resting on a pair of black shoes."""
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.775, .004, .172, .108, -.122, 0, body.THIGH), "thigh": (.665, .004, .164, .104, -.110, 0, body.THIGH), "over": (.575, .004, .156, .102, -.100, 0, body.THIGH),
             "knee": (.505, .004, .151, .102, -.094, 0, knee), "under": (.445, .004, .150, .096, -.102, .003, body.SHIN), "shin": (.340, .004, .151, .088, -.114, 0, body.SHIN),
             "calf": (.210, .004, .150, .086, -.114, .002, body.SHIN), "fold0": (.122, .002, .154, .094, -.122, -.012, body.SHIN), "fold1": (.102, .005, .148, .088, -.116, -.012, body.SHIN),
             "hem": (.046, .003, .154, .104, -.126, .030, body.SHIN), "inner": (.075, .016, .122, .066, -.090, .026, body.SHIN)}
    cloth, LINING, SHOE, SOLE = jeans_cut(rings, .130)

    def paint(p, n, stuff):
        return cosmetics.paint_khakis(p, n, lambda z: np.full(len(z), .080), (.934, .974), (1, .084, .030), stuff == SHOE, stuff == SOLE, stuff == LINING)

    return cloth.result(paint)


def graphic_longsleeve():
    """A thin, fitted shirt with a wide, notched neckline, long sleeves with dark cuffs, and a faded print. It ends above the waist, so her skin stays under it."""
    THICK = .003
    parts = ("clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "arm", "palm")
    called = {i: name for name, i in body.points.items()}
    chosen = [tuple(f) for f in body.faces if all(called[v].startswith(parts) for v in f)]
    collar, ends = [], {}

    def reshape(points, weights):
        def move(name, to, t):
            """Along the edge to another point."""
            points[name] = points[name].lerp(points[to], t)
            both = {**weights[name], **weights[to]}
            weights[name] = {bone: w for bone in both if (w := weights[name].get(bone, 0) * (1 - t) + weights[to].get(bone, 0) * t) > .001}

        move("clav2", "arm0q", .30)
        for name in ("trap0", "trap1", "arm0q", "arm0r", "arm0s", "arm0t", "arm1q", "arm1r", "arm1s", "arm1t", "arm2q", "arm2r", "arm2s", "arm2t"):  # Room for the shoulder to turn.
            points[name] += (points[name] - Vector((.120, -.045, min(points[name].z, 1.320)))).normalized() * (.003 if name.startswith("trap") else .007)
        wrist = {k: points["arm6" + k].copy() for k in "pqrstv"}
        for ring, t, by in (("arm6", 0, .003), ("palm", .62, .006)):  # The cuffs stand off a little, over the back of her hand.
            for k in "pqrstv":
                points[ring + k] = points[ring + k].lerp(wrist[k], t)
            core = sum((points[ring + k] for k in "pqrstv"), Vector()) / 6
            for k in "pqrstv":
                points[ring + k] += (points[ring + k] - core).normalized() * by
        for k in "pqrstv":
            weights["palm" + k] = {"forearm": .3, "hand": .7}
        for name in list(points):  # Smooth panels in place of every curve, like the baby tee's.
            if name.startswith(("sternum", "pec", "under", "rib", "waist", "bust")) or name in ("clav0", "clav1"):
                del points[name], weights[name]
        rows = {"neck": ({"chest": 1}, ((0, .101, 1.282), (.011, .108, 1.303), (.050, .104, 1.314), (.090, .068, 1.336))),
                "bust": ({"chest": 1}, ((0, .1240, 1.262), (.036, .1262, 1.262), (.080, .1272, 1.262), (.1275, .0930, 1.262))),
                "low": ({"chest": .85, "spine": .15}, ((0, .113, 1.205), (.036, .115, 1.205), (.078, .112, 1.205), (.116, .068, 1.205), (.119, -.010, 1.205), (.109, -.070, 1.205), (.068, -.106, 1.205), (0, -.098, 1.205))),
                "rib": ({"spine": .6, "chest": .4}, ((0, .099, 1.150), (.036, .099, 1.150), (.066, .092, 1.150), (.096, .048, 1.150), (.100, -.009, 1.150), (.090, -.046, 1.150), (.054, -.070, 1.150), (0, -.062, 1.150))),
                "waist": ({"spine": 1}, ((0, .097, 1.100), (.030, .096, 1.100), (.056, .090, 1.100), (.084, .048, 1.100), (.091, -.006, 1.100), (.082, -.038, 1.100), (.048, -.057, 1.100), (0, -.050, 1.100))),
                "hem": ({"spine": .65, "hips": .35}, ((0, .106, 1.040), (.040, .106, 1.040), (.077, .099, 1.040), (.113, .054, 1.040), (.121, -.006, 1.040), (.109, -.053, 1.040), (.063, -.083, 1.040), (0, -.073, 1.040)))}
        for row, (weight, spots) in rows.items():
            for i, at in enumerate(spots):
                points[f"{row}{i}"], weights[f"{row}{i}"] = Vector(at), weight
        panel = Cloth()
        panel.points = points
        for line in """
neck0 neck1 bust1 bust0
neck1 neck2 bust1
neck2 bust2 bust1
neck2 neck3 bust2
neck3 bust3 bust2
neck3 clav2 arm1p
neck3 arm1p bust3
arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade2 low6 low5
blade2 blade3 low7 low6
""".strip().splitlines() + [f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}" for high, low in (("low", "rib"), ("rib", "waist"), ("waist", "hem")) for i in range(7)]:
            panel.face(line, 0, (.01, -.010, 1.25) if "bust" in line or "arm" in line or "blade" in line else (0, -.004, points[line.split()[-1]].z))
        panel.clear(0, 1.045, 1.33, THICK, arms=False)
        collar.extend(tuple(points[n]) for n in ("neck0", "neck1", "neck2", "neck3", "clav2", "trap0", "trap1", "blade0", "blade1"))
        ends["wrist"], ends["cuff"] = (np.mean([points[ring + k] for k in "pqrstv"], 0) for ring in ("arm6", "palm"))
        ends["elbow"] = np.mean([points["arm4" + k] for k in "pqrstv"], 0)
        # Her upper arm can fold along the other diagonal than the sleeve as it swings, so there the sleeve has both.
        both = [f"arm1{a} arm1{b} arm2{b} arm2{a}" for a, b in zip("pqrs", "qrst")] + [f"arm2{a} arm2{b} arm3{b} arm3{a}" for a, b in zip("pqrstv", "qrstvp")]
        for line in both:
            high = line[:4]
            panel.face(line, 0, sum((points[high + k] for k in "pqrst"), Vector()) / 5 - Vector((0, 0, .03)))
            q = panel.polygons.pop()
            size = lambda f: points[f[0]].cross(points[f[1]]).dot(points[f[2]])
            panel.polygons += min(((q[0], q[1], q[2]), (q[0], q[2], q[3])), ((q[1], q[2], q[3]), (q[1], q[3], q[0])), key=lambda pair: sum(map(size, pair)))
        return [tuple(f) for f in panel.polygons]

    points, polygons, weights = second_skin(chosen, THICK, reshape, 1.30)
    reach = float(np.linalg.norm(ends["cuff"] - ends["elbow"]))
    down = (ends["cuff"] - ends["elbow"]) / reach

    # The print: the game's name in crooked letters, over a skull between stars and scribbles.
    LETTERS = {"E": "### #.. ##. #.. ###", "X": "#.# #.# .#. #.# #.#", "P": "### #.# ### #.. #..", "N": "##. #.# #.# #.# #.#", "D": "##. #.# #.# #.# ##."}
    title = [""] * 7
    for spot, letter in enumerate("EXPEND"):
        shape = LETTERS[letter].split()
        for k, line in enumerate(["...", *shape, "..."] if spot % 2 else [*shape, "...", "..."]):
            title[k] += line + "."
    PRINT = title + """
........................
...#.....######.....#...
..###...########...###..
...#...##########...#...
.......##..##..##.......
####...##..##..##..#.##.
.......####..####.......
##.##...###..###...####.
.........######.........
.###.....#.##.#....##.#.
.........#.##.#.........
...#................#...
#######.##.####.########
........................
..####.###.##.######.#..
""".strip().splitlines()

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5).astype(int) for v in (side, forward, z))
        across = np.floor(p[:, 0] * cosmetics.DENSITY + .5).astype(int)
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        sleeve = side > np.interp(z, (1.10, 1.21, 1.26, 1.34, 1.40), (.115, .123, .131, .122, .108))
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        # Fine ribs all the way down.
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        tone = 4 - (np.mod(round_, 3) == 0) + (n[:, 2] > .6) - (n[:, 2] < -.35)
        # Pulled into small creases at the waist, across the bust and inside the elbows.
        for a, b in (((.092, 1.128), (.058, 1.118)), ((.088, 1.098), (.050, 1.090)), ((.096, 1.074), (.064, 1.080)), ((.112, 1.232), (.088, 1.222))):
            tone = np.where((front | back) & ~sleeve & (near(a, b) < .0042), 2, tone)
        for high, slant in ((1.135, .5), (1.112, -.5), (1.086, .5), (.985, -.4), (.950, .4)):
            tone = np.where(sleeve & (np.abs(z - high - slant * (side - .16)) < .0042), 2, tone)
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & ~sleeve & (z < 1.22), 2, tone)  # The side seam.
        # Slanted seams from the neck to the armpits.
        tone = np.where((front | back) & (near((.104, 1.378), (.122, 1.262)) < .0042) & (z < 1.372), 2, tone)
        tone = np.where((z > 1.049) & (z < 1.057) & ~sleeve, 2, tone)
        for line, code in enumerate(PRINT):
            for spot, mark in enumerate(code):
                if mark == "#":
                    tone = np.where(front & ~sleeve & (rows == 160 - line) & (across == 12 - spot), 9, tone)
        # The hem of the neck.
        away = np.min([np.hypot(np.hypot(side - (a[0] + (b[0] - a[0]) * t), forward - (a[1] + (b[1] - a[1]) * t)), z - (a[2] + (b[2] - a[2]) * t))
                       for a, b in zip(collar, collar[1:]) for t in np.linspace(0, 1, 9)], 0)
        tone = np.where(away < .008, 2, tone)
        along = (np.stack([side, forward, z], 1) - ends["elbow"]) @ down
        cuff = sleeve & (along > reach - .034)
        tone = np.where(sleeve & (along > reach - .042) & ~cuff, 1, tone)
        tone = np.where(cuff, 7 - (np.mod(round_, 3) == 0) + (n[:, 2] > .5), tone)
        inner = (n[:, 0] * p[:, 0] + n[:, 1] * (forward + .010) < 0) & ~sleeve & (z < 1.30)
        return cosmetics.dye(cosmetics.LONGSLEEVE, np.where(inner, 0, tone))

    return points, polygons, paint, None, weights


def tiered_skirt():
    """A short skirt of three gathered tiers, with a studded belt whose long end hangs down, and ankle boots of the same leather."""
    cloth = Cloth()
    TIER, LINING, BELT, STEEL, BOOT, SOLE = range(6)
    COLUMNS = 30
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)]
    count = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])

    def spot(column, z, out):
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .900)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in (high, high - .02))
        return Vector((0, -.004, z)) + way * (near + out)

    JOINTS = (.930, .800, .670)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0), (.12, .35)))
        if z > .945:
            return {"hips": 1 - spine, "spine": spine}
        loose, past = float(np.interp(z, (.895, .945), (1, 0))), float(np.interp(z, (.755, .845), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        at = column / 3 % 10
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate((1 - past, past)):
                if share * part * loose > .001:
                    held[f"skirt{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):
        cloth.strip(f"skirt{c}", [spot(c * 3, z, .012 + (.930 - z) * .15) for z in JOINTS])
    # Each tier from its seam, under the one above, to its hem: height, distance from her, depth of the gathers.
    tiers = (((1.003, .007, 0), (.945, .010, .002), (.876, .030, .009)), ((.898, .014, .002), (.835, .027, .006), (.764, .046, .011)), ((.788, .030, .003), (.730, .043, .007), (.668, .060, .013)))
    for t, tier in enumerate(tiers):
        for i, (z, out, fold) in enumerate(tier):
            for c in range(COLUMNS):
                wave = .5 - (c % 2) + .35 * math.sin(c * 2.7 + t * 1.9)
                low = z + (.006 * math.sin(c * 1.9 + t * 2.3) if i == 2 else 0)
                at = spot(c, low, out + fold * wave)
                sway = (.001, .003, .005)[t] if i == 2 else 0
                cloth.add(f"tier{t}_{i}_{c}", at, weight(c, low), sway)
                cloth.add(f"tier{t}_{i}_{c}_in", at + (Vector((0, -.004, low)) - at).normalized() * .005, weight(c, low), sway)
        for c in range(COLUMNS):
            d = (c + 1) % COLUMNS
            for i in range(2):
                quad = [f"tier{t}_{i}_{c}", f"tier{t}_{i}_{d}", f"tier{t}_{i + 1}_{d}", f"tier{t}_{i + 1}_{c}"]
                for suffix, stuff in (("", TIER), ("_in", LINING)):
                    q = [n + suffix for n in (quad if c % 2 else quad[1:] + quad[:1])]
                    for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        cloth.face(f, stuff, (0, -.004, sum(cloth.points[n].z for n in f) / 3), stuff == LINING)
            cloth.face([f"tier{t}_0_{c}", f"tier{t}_0_{d}", f"tier{t}_0_{d}_in", f"tier{t}_0_{c}_in"], TIER, (0, -.004, .5))

    # The belt, and the buckle in front.
    PIXEL = 1 / cosmetics.DENSITY
    LOW, HIGH = 121.5 * PIXEL, 126.5 * PIXEL
    for name, z, out in (("belt0_", HIGH, .004), ("belt1_", HIGH, .015), ("belt2_", LOW, .017), ("belt3_", LOW, .004)):
        for c in range(0, COLUMNS, 2):
            cloth.add(f"{name}{c}", spot(c, z, out), weight(c, .965))
    for high, low in (("belt0_", "belt1_"), ("belt1_", "belt2_"), ("belt2_", "belt3_")):
        for c in range(0, COLUMNS, 2):
            d = (c + 2) % COLUMNS
            cloth.face(f"{high}{c} {high}{d} {low}{d} {low}{c}", BELT, (0, -.004, (LOW + HIGH) / 2))
    front, middle, hips = max(cloth.points[n].y for n in ("belt1_0", "belt2_0")), (LOW + HIGH) / 2, weight(0, .965)
    for name, wide, tall, out in (("back", .031, .028, -.004), ("face", .029, .026, .007), ("hole", .019, .016, .007), ("deep", .019, .016, .001)):
        for k, (u, v) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            cloth.add(f"{name}{k}", (u * wide, front + out, middle + v * tall), hips)
    for k in range(4):
        m = (k + 1) % 4
        cloth.face(f"back{k} back{m} face{m} face{k}", STEEL, (0, front, middle))
        cloth.face(f"face{k} face{m} hole{m} hole{k}", STEEL, (0, front - .1, middle))
        cloth.face(f"hole{k} hole{m} deep{m} deep{k}", STEEL, (0, front, middle), True)
    for name, x, z, out in (("pin0", -.003, .004, .009), ("pin1", .022, .004, .009), ("pin2", .022, -.004, .009), ("pin3", -.018, -.004, .009), ("pin4", -.018, .004, .009)):
        cloth.add(name, (x, front + out, middle + z), hips)
    cloth.face("pin4 pin1 pin2 pin3", STEEL, (0, front - .1, middle))

    # Its long end, hanging on her left.
    TAIL = COLUMNS - 3.4
    path = ((.980, .020, {"hips": .9, "spine": .1}), (.920, .034, {"hips": 1}), (.850, .048, {"beltend_0": .5, "beltend_1": .5}), (.775, .064, {"beltend_1": 1}))
    spots = [spot(TAIL, z, out) for z, out, _ in path]
    across = Vector((spots[0].y + .004, -spots[0].x, 0)).normalized()
    cloth.strip("beltend", spots[1:])
    for i, (at, (_, _, held)) in enumerate(zip(spots, path)):
        out = Vector((at.x, at.y + .004, 0)).normalized()
        for end, by in (("a", 2.5 * PIXEL), ("b", -2.5 * PIXEL)):
            cut = Vector((0, 0, .014 if i == 3 and end == "a" else 0))
            cloth.add(f"tail{i}{end}", at + across * by + cut, held)
            cloth.add(f"tail{i}{end}_in", at + across * by * .92 + cut - out * .006, held)
    for i in range(3):
        core = (spots[i] + spots[i + 1]) / 2 - Vector((spots[i].x, spots[i].y, 0)).normalized() * .003
        cloth.face(f"tail{i}a tail{i}b tail{i + 1}b tail{i + 1}a", BELT, core)
        cloth.face(f"tail{i}a_in tail{i}b_in tail{i + 1}b_in tail{i + 1}a_in", BELT, core)
        for end in "ab":
            cloth.face(f"tail{i}{end} tail{i}{end}_in tail{i + 1}{end}_in tail{i + 1}{end}", BELT, core)
    cloth.face("tail3a tail3b tail3b_in tail3a_in", BELT, spots[2])
    skirt = cloth

    cloth = Cloth()
    shoe(cloth, {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
                 "low": (.160, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
                 "collar": (.205, ((.069, .018), (.087, -.028), (.073, -.073), (.046, -.080), (.019, -.073), (.004, -.034), (.030, .024)), body.SHIN),
                 "rim": (.198, ((.058, .000), (.070, -.030), (.060, -.060), (.046, -.064), (.032, -.060), (.018, -.034), (.036, .004)), body.SHIN)}, BOOT, SOLE, thick=.028)
    cloth.clear(BOOT, .03, .20, .005)
    cloth.mirror()
    assert not cloth.points.keys() & skirt.points.keys()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones
    ends = np.array([tuple(at) for at in spots])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        # Crinkled cloth: ridges lit, valleys dark, and gathers of uneven length below every seam.
        ridge = np.abs(np.mod(round_, 2) - 1)  # 1 in a valley.
        strand = np.floor(round_ * 3)
        tone = 4 - cosmetics.threads(column, deep, rows)
        tone = np.where(ridge < .22, 5, np.where(ridge > .86, 3, tone))
        for seam, hem in ((.945, None), (.876, .876), (.764, .764)):
            below = seam - z
            tone = np.where((below > 0) & (below < .018 + .040 * chance(strand, seam)) & (chance(strand, seam + 5) > .45), 3, tone)
            if hem:
                tone = np.where((below > -.004) & (below < .010) & (n[:, 2] < .9), 2, tone)  # In the shade of the tier above.
        for hem in (.876, .764, .668):
            tone = np.where((z - hem > .010) & (z - hem < .018), 3, tone)  # Stitched.
        tone = np.where(z > .985, 3 + (np.mod(column + deep, 2) == 0), tone)
        tone = np.where(stuff == LINING, 1, tone)
        # The belt: two rows of eyelets, and cloth loops over it. The same down its end.
        hide = 8 + (n[:, 2] > .5) - (n[:, 2] < -.5)
        flat = np.abs(n[:, 2]) < .5
        along = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        studs = np.isin(rows, (123, 125)) & (np.mod(along, 3) == 0)
        middle_x, middle_y = (np.interp(z, ends[::-1, 2], ends[::-1, k]) for k in (0, 1))
        over = (p[:, 0] - middle_x) * across.x + (forward - middle_y) * across.y
        tail = (stuff == BELT) & (np.abs(over) < 2.6 * PIXEL) & (forward > 0) & (p[:, 0] < 0) & ((z < LOW - .002) | (np.hypot(p[:, 0] - middle_x, forward - middle_y) < .0215) & (z < .981) & (forward > middle_y - .004 - np.abs(over)))
        lane = np.floor(over / PIXEL + .5)
        studs = np.where(tail, (np.abs(lane) == 1) & (np.mod(rows, 4) == 0) & (z > .790), studs)
        hide = np.where(flat, np.where(studs, 12, np.where(tail & (np.abs(lane) == 2), 9, hide)), hide)
        loop = ~tail & flat & ((forward > 0) & (np.isin(column, (8, 9))) | (forward < 0) & np.isin(column, (6, 7)))
        hide = np.where(loop, 4 - (np.isin(column, (9, 7))), hide)
        steel = 12 + (n[:, 2] > .3) - (n[:, 2] < -.3)
        steel = np.where((n[:, 1] > .8) & (z > middle + .012), 13, steel)
        # The boots: seams at the toe and the heel, laces, and a turned edge.
        boot = 8 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        boot = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .032) & (z < .075), 6, boot)
        boot = np.where((np.floor((forward + .050) * cosmetics.DENSITY + .5) == 0) & (z < .100), 7, boot)
        laces = (n[:, 1] > .3) & (side > .030) & (side < .064) & (z > .075) & (z < .185)
        boot = np.where(laces, np.where(np.mod(rows, 3) == 0, 10, 7), boot)
        boot = np.where((z > .190) & (np.abs(n[:, 2]) < .8), 9, boot)
        colour = np.select([stuff == BELT, stuff == STEEL, stuff == BOOT, stuff == SOLE], [hide, steel, boot, 6 + (rows == 3)], tone)
        return cosmetics.dye(cosmetics.TIERS, colour)

    return cloth.result(paint)


def peasant_bodice():
    """A low blouse with twice-puffed sleeves to the elbow, and a short, tight, laced bodice over it: cut square under the bust, which stays in the gathered linen, and ending at the waist. Her skin stays under it."""
    cloth = Cloth()
    BLOUSE, VEST, LINING, CORD = range(4)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    # The torso in rings, from the front centre round to the back centre.
    rows = {"top": (1.296, ((0, .108), (.036, .118), (.074, .121), (.116, .094)), chest),
            "bust": (1.262, ((0, .121), (.034, .134), (.070, .139), (.129, .100)), chest),
            "puff": (1.226, ((0, .110), (.036, .126), (.072, .128), (.119, .084)), chest),
            "low": (1.206, ((0, .094), (.036, .098), (.070, .095), (.106, .054), (.110, -.007), (.099, -.054), (.060, -.084), (0, -.076)), {"chest": .8, "spine": .2}),
            "rib": (1.160, ((0, .093), (.036, .092), (.060, .086), (.091, .046), (.099, -.008), (.089, -.044), (.051, -.068), (0, -.059)), {"spine": .55, "chest": .45}),
            "waist": (1.112, ((0, .095), (.030, .094), (.053, .088), (.081, .047), (.089, -.006), (.079, -.036), (.046, -.055), (0, -.048)), {"spine": 1}),
            "hem": ((1.056, 1.063, 1.071, 1.077, 1.077, 1.075, 1.074, 1.073), ((0, .112), (.036, .110), (.069, .102), (.105, .055), (.114, -.006), (.103, -.047), (.061, -.076), (0, -.066)), {"spine": .8, "hips": .2}),
            "tuck": ((1.066, 1.073, 1.081, 1.087, 1.087, 1.085, 1.084, 1.083), ((0, .104), (.034, .102), (.064, .095), (.098, .052), (.107, -.006), (.096, -.043), (.057, -.070), (0, -.060)), {"spine": .85, "hips": .15})}
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z[i] if isinstance(z, tuple) else z), weight)
    cloth.add("back6", (.080, -.128, 1.310), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.120, 1.308), chest)
    cloth.add("blade6", (.074, -.122, 1.262), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.112, 1.262), chest)
    # The shoulders move exactly like her skin.
    for name, out in {"arm0q": (.004, .012, .010), "arm0r": (.004, 0, .014), "arm0s": (.004, -.008, .015), "arm0t": (.002, -.014, .008), "arm1p": (.006, .018, .002), "arm1q": (.014, .018, .010),
                      "arm1r": (.026, 0, .016), "arm1s": (.018, -.014, .012), "arm1t": (.004, -.018, 0), "arm2p": (.010, .016, 0), "arm2t": (.004, -.016, 0), "arm2v": (.004, 0, -.006)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    # The neckline: low and nearly straight in front, up the straps, and round behind.
    for i, (at, weight) in enumerate((((0, .101, 1.316), chest), ((.038, .108, 1.319), chest), ((.080, .095, 1.327), chest), ((.096, .018, 1.394), held("clav2")),
                                      ((.110, -.047, 1.411), held("trap0")), ((.099, -.104, 1.399), held("trap1")), ((0, -.122, 1.342), chest))):
        cloth.add(f"neck{i}", at, weight)
    panels = CHEST.strip()
    for old, new in (("bust0 bust1 low1 low0", "bust0 bust1 puff1 puff0"), ("bust1 bust2 low2 low1", "bust1 bust2 puff2 puff1"), ("bust2 bust3 low3 low2", "bust2 bust3 puff3 puff2"), ("bust3 arm2p low4 low3", "bust3 arm2p puff3\narm2p low4 low3 puff3")):
        panels = panels.replace(old, new)
    for line in panels.splitlines() + [f"puff{i} puff{i + 1} low{i + 1} low{i}" for i in range(3)]:
        cloth.face(line, VEST, (.02, -.010, 1.27))
    for high, low in zip(("low", "rib", "waist"), ("rib", "waist", "hem")):
        for i in range(7):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))
    for i in range(7):
        cloth.face(f"hem{i} hem{i + 1} tuck{i + 1} tuck{i}", LINING, (0, 0, 1.5))

    # The sleeves: a puff to above the elbow, a tie, another puff, another tie, and a frill.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, weight=None, frill=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core = sum(at.values(), Vector()) / 6
        for i, (k, p) in enumerate(at.items()):
            if name + k not in cloth.points:
                way = (p - core).normalized()
                cloth.add(name + k, p + way * (by * (1 if by < .015 else .72 + .38 * way.x) + frill * (-1) ** i), weight or held(source + k))
        return core

    rings = {"arm2": ("arm2", .032), "puff0": ("arm3", .046), "puff1": ("arm3", .044, "arm4", .36), "tie0": ("arm3", .011, "arm4", .62), "puff2": ("arm4", .038), "puff3": ("arm5", .044),
             "puff4": ("arm5", .042, "arm6", .20), "tie1": ("arm5", .010, "arm6", .36), "frill": ("arm5", .032, "arm6", .54, None, .006), "wrist": ("arm5", .003, "arm6", .42)}
    middles = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5] + [ring(name, *spec) for name, spec in rings.items()]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, BLOUSE, middles[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", BLOUSE, middles[1])
    names = list(rings)
    for i, (high, low) in enumerate(zip(names, names[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", LINING if low == "wrist" else BLOUSE, (middles[i] + middles[i + 1]) / 2, low == "wrist")
    cloth.clear(VEST, 1.085, 1.40, .007, arms=False)

    # A small frill along the neckline, and an edge that turns in to her skin.
    edge = []
    for i in range(6):
        a, b = f"neck{i}", f"neck{i + 1}"
        edge += [(cloth.points[a].lerp(cloth.points[b], t), cloth.weights[a]) for t in (0, .5)]
    edge.append((cloth.points["neck6"], cloth.weights["neck6"]))
    for i, (at, weight) in enumerate(edge):
        away = Vector((at.x * .5, at.y + .030, 0)).normalized()
        if i < 5:
            cloth.add(f"seam{i}", at + away * .003 - Vector((0, 0, .005)), weight)
            cloth.add(f"ruffle{i}", at + away * (.006 if i % 2 else .014) + Vector((0, 0, .012 if i % 2 else .006)), weight)
        inwards = Vector((-.006 if 5 < i < 11 else 0, -away.y * .022 if i < 6 else .010, -.010))
        cloth.add(f"skin{i}", at + (Vector((0, inwards.y, inwards.z)) if at.x == 0 else inwards), weight)
    for i in range(12):
        if i < 4:
            cloth.face(f"seam{i} seam{i + 1} ruffle{i + 1} ruffle{i}", BLOUSE, edge[i][0] - Vector((0, .1, 0)))
            cloth.face(f"ruffle{i} ruffle{i + 1} skin{i + 1} skin{i}", BLOUSE, edge[i][0] - Vector((0, 0, .1)))
        else:
            cloth.add(f"rim{i}", edge[i][0], edge[i][1])
            if i == 11:
                cloth.add("rim12", edge[12][0], edge[12][1])
    for i in range(4, 12):
        cloth.face(f"rim{i} rim{i + 1} skin{i + 1} skin{i}", LINING, edge[i][0] - Vector((0, 0, .1)))

    # Half of the bow that ends the lacing, with a cord hanging from it.
    bow = Vector((0, max(cloth.points[n].y for n in ("waist0", "hem0")) + .003, 1.080))
    for name, x, y, z in (("mid0", 0, .003, .005), ("mid1", 0, .003, -.006), ("loop0", .024, .004, .010), ("loop1", .026, .004, -.008), ("loop2", .014, .012, .001),
                          ("end0", .002, .004, -.003), ("end1", .010, .004, -.003), ("end2", .017, .022, -.062), ("end3", .010, .023, -.064)):
        cloth.add(name, bow + Vector((x, y, z)), {"spine": .8, "hips": .2})
    for line in ("mid0 loop0 loop2", "loop0 loop1 loop2", "loop1 mid1 loop2", "mid1 mid0 loop2", "end0 end1 end2 end3"):
        cloth.face(line, CORD, (.012, 0, 1.01))
    cloth.mirror()
    ties = [middles[names.index(name) + 1] for name in ("tie0", "tie1")]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front = forward > .012
        pleat = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898) * 43758.5453))[0]
        # The linen: gathered at the neck, the shoulders and either side of the ties.
        linen = 4 - cosmetics.threads(column, deep, rows) + (n[:, 2] > .30) - (n[:, 2] < -.35)
        for tie in ties:
            linen = np.where((stuff == BLOUSE) & (side > .115) & (np.abs(z - tie.z) < .034) & (pleat > .5), 2, linen)
            linen = np.where((stuff == BLOUSE) & (side > .115) & (np.abs(z - tie.z) < .006), 1, linen)
        linen = np.where((stuff == BLOUSE) & (side > .115) & (z > 1.320) & (pleat > .62), 3, linen)
        linen = np.where((stuff == BLOUSE) & (side < .115) & (z > 1.25), 5 - 2 * (np.mod(column, 2) == 0), linen)
        # The bodice: cut square under the bust, with straps up past the sides of it and over the shoulders.
        edge = 1.211
        open_ = front & (z > edge) & (side < np.interp(z, (1.211, 1.262, 1.310, 1.360), (.108, .112, .097, .084)))
        sleeve = side > np.interp(z, (1.25, 1.29, 1.33, 1.42), (.300, .150, .126, .136))
        # Gathers of uneven length, from the neckline down and from the bodice up, with the bust smooth between them.
        long = np.modf(np.abs(np.sin(column * 12.9898 + 4) * 43758.5453))[0]
        full = 4 + (n[:, 2] > .30)
        full = np.where((z > 1.300 - .026 * long) & (long > .40), 3, full)
        full = np.where((z < 1.226 + .024 * long) & (long > .35), 3, full)
        full = np.where((z < 1.222) | (side < .005) & (z < 1.285), 2, full)
        linen = np.where((stuff == VEST) & open_, full, linen)
        felt = 9 + (n[:, 2] > .35) - (n[:, 2] < -.45)
        seam = np.interp(z, (1.06, 1.11, 1.21, 1.30), (.056, .048, .062, .080))
        felt = np.where(~front & ((np.abs(side - seam) < .0042) | (side < .004)) & (z < 1.33), 7, felt)
        felt = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25), 7, felt)
        # Embroidery: bands of little flowers beside the lacing, and a trimmed edge.
        band = np.round((side - np.interp(z, (1.06, 1.11, 1.21), (.032, .031, .038))) * cosmetics.DENSITY)
        step = np.mod(rows, 5)
        flower = (np.abs(band) + np.abs(step - 2) < 1.5) & ~((band == 0) & (step == 2)) | (np.abs(band) == 3)
        felt = np.where(front & (z < edge - .008) & flower, 13, felt)
        felt = np.where(front & (z < edge - .008) & (band == 0) & (step == 2), 12, felt)
        felt = np.where(front & (z <= edge) & (z > edge - .009) & (side < .108), 13 - 5 * (np.mod(column, 2) == 0), felt)
        felt = np.where((side > .084) & (side < .124) & (z > 1.30) & (np.mod(rows + deep, 4) == 0) & (column == 13), 13, felt)
        # The lacing.
        gap = np.interp(z, (1.08, 1.21), (.009, .014))
        laced = front & (z > 1.082) & (z < edge - .008)
        felt = np.where(laced & (side < gap), 3, felt)
        climb = np.mod(z * cosmetics.DENSITY, 8) / 8
        for way in (1, -1):
            felt = np.where(laced & (np.abs(p[:, 0] - way * (2 * np.abs(2 * climb - 1) - 1) * gap) < .0048), 7, felt)
        felt = np.where(laced & (side >= gap) & (side < gap + .007), np.where(np.mod(rows, 4) == 0, 13, 7), felt)
        hem = np.interp(np.degrees(np.arctan2(forward + .005, side)), (-90, -30, 0, 28, 56, 73, 90), (1.073, 1.075, 1.077, 1.077, 1.071, 1.063, 1.056))
        felt = np.where(z < hem + .009, 7, felt)
        torso = np.where(open_ | sleeve & (stuff == VEST), linen, felt)
        return cosmetics.dye(cosmetics.PEASANT, np.select([stuff == VEST, stuff == LINING, stuff == CORD], [torso, np.where(side > .115, 1, 7), 7 + 2 * (n[:, 2] > .1)], linen))

    return cloth.result(paint)


def peasant_skirt():
    """A long, full, high-waisted skirt with a linen apron embroidered along its hem, over stockings and ankle boots. It swings on ten strips of bones."""
    cloth = Cloth()
    SKIRT, APRON, LINING, STOCKING, BOOT, SOLE = range(6)
    COLUMNS = 30
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)]
    count = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])

    def spot(column, z, out, folded=True):
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .900)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.0 else (high, high - .02)))
        fall = max(0, .960 - z)
        flare = float(np.interp(fall, (0, .08, .25, .50, .85), (0, .026, .068, .112, .150)))
        fold = (.5 - column % 2 + .3 * math.sin(column * 2.7)) * float(np.interp(z, (.11, .86, 1.0, 1.06), (.034, .011, .004, .001)))
        return Vector((0, -.004, z)) + way * (near + out + flare + (fold if folded else 0))

    JOINTS = (.930, .680, .430, .180)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
        if z > .950:
            return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):  # Bends softly at the joints.
            past = float(np.interp(z, (JOINTS[k] - .055, JOINTS[k] + .055), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        at = column / 3 % 10
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate(parts):
                if share * part * loose > .001:
                    held[f"skirt{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):
        cloth.strip(f"skirt{c}", [spot(c * 3, z, .010, False) for z in JOINTS])

    # The skirt goes all the way round. The apron lies on it in front, in the same folds, longest in the middle.
    APRON_HEM = (.47, .39, .345, .315, .300, .295, .300, .310, .335, .37, .45)
    layers = {"skirt": (range(COLUMNS), (1.118, 1.094, 1.050, 1.000, .950, .890, .780, .640, .490, .320), .007, SKIRT), "apron": (range(-5, 6), (1.116, 1.090, 1.048, .998, .945, .885, .780, .640, .490), .013, APRON)}
    for layer, (columns, levels, out, stuff) in layers.items():
        for i in range(len(levels) + 1):
            for c in columns:
                z = levels[i] if i < len(levels) else .118 + .006 * math.sin(c * 1.9) if layer == "skirt" else APRON_HEM[c + 5]
                if layer == "apron" and i < len(levels):
                    z = max(z, APRON_HEM[c + 5] + .02 * (len(levels) - i))
                sway = float(np.interp(z, (.12, .70), (.010, 0)))
                at = spot(c, z, out - float(np.interp(z, (1.0, 1.06), (0, .001))) - float(np.interp(z, (1.050, 1.090, 1.116), (0, .005, .006) if layer == "apron" else (0, 0, .002))))  # Close to her under the bodice.
                cloth.add(f"{layer}{i}_{c}", at, weight(c, z), sway)
                cloth.add(f"{layer}{i}_{c}_in", at + (Vector((0, -.004, z)) - at).normalized() * .005, weight(c, z), sway)
        joined = [(c, (c + 1) % COLUMNS) for c in columns] if layer == "skirt" else list(zip(columns, columns[1:]))
        for i in range(len(levels)):
            for c, d in joined:
                quad = [f"{layer}{i}_{c}", f"{layer}{i}_{d}", f"{layer}{i + 1}_{d}", f"{layer}{i + 1}_{c}"]
                for suffix, own in (("", stuff), ("_in", LINING)):
                    if layer == "apron" and suffix and i < len(levels) - 2:
                        continue  # Never seen, against the skirt.
                    q = [n + suffix for n in (quad if c % 2 else quad[1:] + quad[:1])]
                    for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                        cloth.face(f, own, (0, -.004, sum(cloth.points[n].z for n in f) / 3), own == LINING)
            if layer == "apron":
                for c in (-5, 5):
                    cloth.face([f"apron{i}_{c}", f"apron{i + 1}_{c}", f"apron{i + 1}_{c}_in", f"apron{i}_{c}_in"], stuff, cloth.points[f"apron{i}_{c - c // abs(c)}"])
        for c, d in joined:
            cloth.face([f"{layer}0_{c}", f"{layer}0_{d}", f"{layer}0_{d}_in", f"{layer}0_{c}_in"], stuff, (0, -.004, .5))
    skirt = cloth

    cloth = Cloth()
    shoe(cloth, {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
                 "low": (.160, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
                 "collar": (.205, ((.069, .018), (.087, -.028), (.073, -.073), (.046, -.080), (.019, -.073), (.004, -.034), (.030, .024)), body.SHIN),
                 "rim": (.198, ((.058, .000), (.070, -.030), (.060, -.060), (.046, -.064), (.032, -.060), (.018, -.034), (.036, .004)), body.SHIN)}, BOOT, SOLE)
    cloth.clear(BOOT, .03, .20, .005)
    stockings(cloth, STOCKING, .200)
    cloth.mirror()
    assert not cloth.points.keys() & skirt.points.keys()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones
    # Twigs with leaves and berries: # is the dark thread, o the bright one.
    VINE = """
......o.......
.....#........
..o..#.#...o..
..#.###...#...
.##..#..#.##..
..#.##.##..#..
...##...##.#..
#...#....##..#
.###.####..##.
""".strip().splitlines()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        # Folds: lit along the ridges, dark in the valleys, which run out towards the hem. Gathers at the waist.
        ridge = np.abs(np.mod(round_, 2) - 1)  # 1 in a valley.
        strand = np.floor(round_ * 3)
        fold = 4 - cosmetics.threads(column, deep, rows)
        fold = np.where((ridge < .18) & (z < .90), 5, fold)
        fold = np.where((ridge > .78) & (z > .13 + .22 * chance(strand, 3)), 3, fold)
        fold = np.where((ridge > .91) & (z > .20), 2, fold)
        fold = np.where((z > 1.050 - .110 * chance(strand, 9)) & (chance(strand, 5) > .5), 2, fold)
        cloth_ = 5 + fold
        cloth_ = np.where((z > .148) & (z < .156), 7, cloth_)  # The hem.
        offset = np.where(round_ > COLUMNS / 2, round_ - COLUMNS, round_)
        hem = np.interp(offset, np.arange(-5, 6), APRON_HEM)
        cloth_ = np.where((np.abs(offset) < 5.15) & (z < hem) & (z > hem - .022), 7, cloth_)  # In the shade of the apron.
        # The apron: a stitched edge, with the vine over it all along the hem, and again above it at the sides.
        linen = np.maximum(fold, 3)
        above = np.floor((z - hem) * cosmetics.DENSITY)
        linen = np.where(above == 1, 2, linen)
        u = np.floor(offset * 6.5)
        for start, reach in ((3, 6), (13, 3.2), (23, 4.2)):
            for line, code in enumerate(VINE):
                for x, mark in enumerate(code):
                    if mark != ".":
                        here = (above == start + 8 - line) & (np.mod(u + start, 14) == x) & ((start == 3) | (np.abs(offset) > reach))
                        linen = np.where(here, 12 if mark == "#" else 13, linen)
        # The waistband, stitched in gold over skirt and apron alike. The bodice hides all of it.
        up = np.floor((z - 1.080) * cosmetics.DENSITY)
        band = np.select([up == 0, up == 2, up >= 4], [6, np.where(np.mod(np.floor(round_ * 3), 3) == 0, 13, 8), 10], 9)
        cloth_, linen = np.where(up >= 0, band, cloth_), np.where(up >= 0, band, linen)
        boot = 16 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        boot = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .024) & (z < .075), 14, boot)
        laces = (n[:, 1] > .3) & (side > .030) & (side < .064) & (z > .075) & (z < .185)
        boot = np.where(laces, np.where(np.mod(rows, 3) == 0, 18, 15), boot)
        return cosmetics.dye(cosmetics.PEASANT, np.select([stuff == APRON, stuff == LINING, stuff == STOCKING, stuff == BOOT, stuff == SOLE],
                                                          [linen, np.where(z > .30, 6, 7), 3 - (np.mod(column + deep, 3) == 0), boot, 14], cloth_))

    return cloth.result(paint)


def cropped_hoodie():
    """A short, boxy hoodie, unzipped over a sports bra, with its hood down and wide sleeves. Her skin stays under it."""
    cloth = Cloth()
    HOOD, RIB, LINING, BRA, CORD, BRA_IN = range(6)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    def line_inside(own, lining, parts=""):
        """The other side of every polygon of this stuff that has one of these parts, so that nobody sees through it from inside."""
        faces = [f for f, stuff in zip(cloth.polygons, cloth.stuff) if stuff == own and any(n.startswith(parts) for n in f)]
        ways = {}
        for f in faces:
            q = [cloth.points[n] for n in f]
            for n in f:
                ways[n] = ways.get(n, Vector()) + sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        for n, way in ways.items():  # Points of their own, or both sides would share their place on the texture.
            at = cloth.points[n] - way.normalized() * .0015
            cloth.add(n + "_back", (0 if cloth.points[n].x == 0 else at.x, at.y, at.z), cloth.weights[n])
        for f in faces:
            cloth.polygons.append([n + "_back" for n in reversed(f)])
            cloth.stuff.append(lining)

    # The bra: only what the open hoodie can show. Straight across the bust, and tight under it.
    low, band = {"chest": .85, "spine": .15}, {"chest": .6, "spine": .4}
    bra = {"neck": (chest, ((0, .098, 1.300), (.036, .103, 1.310), (.066, .096, 1.326), (.082, .048, 1.354), (.098, .008, 1.386), (.106, -.046, 1.404))),
           "bust": (chest, ((0, .1230, 1.262), (.036, .1262, 1.262), (.080, .1272, 1.262), (.1275, .0930, 1.262), (.126, .020, 1.258))),
           "low": (low, ((0, .101, 1.212), (.036, .108, 1.212), (.074, .107, 1.212), (.113, .064, 1.212), (.117, -.004, 1.212))),
           "band": (band, ((0, .093, 1.176), (.036, .092, 1.176), (.060, .087, 1.176), (.092, .046, 1.176), (.101, -.008, 1.176)))}
    for row, (weight, spots) in bra.items():
        for i, at in enumerate(spots):
            cloth.add(f"bra_{row}{i}", at, held("clav2") if row == "neck" and i == 4 else held("trap0") if row == "neck" and i == 5 else weight)
    for i, (at, weight) in enumerate((((.100, .076, 1.314), chest), ((.104, .034, 1.352), chest), ((.116, .000, 1.384), held("clav2")), ((.124, -.046, 1.401), held("trap0")))):
        cloth.add(f"bra_arm{i}", at, weight)
    for line in ("neck0 neck1 bust1 bust0", "neck1 neck2 bust2 bust1", "neck2 arm0 bust2", "arm0 bust3 bust2", "neck2 neck3 arm1 arm0", "neck3 neck4 arm2 arm1", "neck4 neck5 arm3 arm2", "arm0 arm1 bust4 bust3"):
        cloth.face(["bra_" + n for n in line.split()], BRA, (.05, -.040, 1.27))
    for a, b in (("bust", "low"), ("low", "band")):
        for i in range(4):
            cloth.face([f"bra_{a}{i}", f"bra_{a}{i + 1}", f"bra_{b}{i + 1}", f"bra_{b}{i}"], BRA, (0, -.010, 1.2))
    # Behind: straight across her back, for when the hoodie rides up.
    for row, weight, spots in (("bust", chest, ((.118, -.070, 1.258), (.072, -.103, 1.258), (0, -.100, 1.258))), ("low", low, ((.106, -.066, 1.212), (.068, -.082, 1.212), (0, -.080, 1.212))), ("band", band, ((.090, -.050, 1.176), (.056, -.066, 1.176), (0, -.063, 1.176)))):
        for i, at in enumerate(spots, 5):
            cloth.add(f"bra_{row}{i}", at, weight)
    for a, b in (("bust", "low"), ("low", "band")):
        for i in range(4, 7):
            cloth.face([f"bra_{a}{i}", f"bra_{a}{i + 1}", f"bra_{b}{i + 1}", f"bra_{b}{i}"], BRA, (0, -.010, 1.2))
    cloth.clear(BRA, 1.178, 1.40, .003, arms=False)
    line_inside(BRA, BRA_IN)
    rims = ([f"bra_neck{i}" for i in range(6)], [f"bra_band{i}" for i in range(8)], [f"bra_bust{i}" for i in range(4, 8)])
    for rim, down in zip(rims, (-.006, .004, -.004)):
        for n in rim:
            at = cloth.points[n]
            cloth.add(n + "_in", at + Vector((-at.x * .06, -.010, down)), cloth.weights[n])
        for a, b in zip(rim, rim[1:]):
            cloth.face([a, b, b + "_in", a + "_in"], BRA, cloth.points[a] - Vector((0, 0, down * 20)))

    # The body of the hoodie, from the open front round to the back centre.
    rows = {"top": (1.318, ((.056, .117), (.088, .124), (.128, .096)), chest),
            "bust": (1.262, ((.060, .147), (.097, .147), (.142, .108)), chest),
            "low": (1.200, ((.064, .143), (.102, .139), (.143, .088), (.143, -.008), (.128, -.082), (.080, -.126), (0, -.118)), low),
            "slack": (1.146, ((.066, .139), (.104, .134), (.142, .082), (.147, -.008), (.131, -.080), (.082, -.120), (0, -.110)), {"spine": .55, "chest": .45}),
            "gather": (1.126, ((.066, .127), (.100, .122), (.133, .073), (.137, -.008), (.122, -.071), (.075, -.105), (0, -.095)), {"spine": .7, "chest": .3}),
            "hem": (1.090, ((.066, .126), (.099, .121), (.132, .072), (.136, -.008), (.121, -.069), (.074, -.102), (0, -.092)), {"spine": 1})}
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weight)
    for name, at, weight in (("back5", (.082, -.138, 1.322), {"chest": .85, "clavicle": .15}), ("back6", (0, -.130, 1.318), chest), ("blade5", (.080, -.136, 1.262), {"chest": .9, "clavicle": .1}), ("blade6", (0, -.126, 1.262), chest)):
        cloth.add(name, at, weight)
    for name, out in {"arm0q": (.008, .016, .014), "arm0r": (.008, 0, .018), "arm0s": (.008, -.012, .020), "arm0t": (.004, -.022, .012), "arm1p": (.014, .050, .008), "arm1q": (.022, .034, .014),
                      "arm1r": (.034, 0, .014), "arm1s": (.026, -.022, .012), "arm1t": (.012, -.030, .002), "arm2p": (.022, .034, -.004), "arm2t": (.014, -.030, -.004), "arm2v": (.012, 0, -.022)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    collar = [((.054, .072, 1.350), chest), ((.080, .054, 1.392), chest), ((.092, .004, 1.418), held("clav2")), ((.090, -.052, 1.432), held("trap0")), ((.066, -.106, 1.426), {"chest": .85, "clavicle": .15}), ((0, -.124, 1.408), chest)]
    for i, (at, weight) in enumerate(collar):
        cloth.add(f"neck{i}", at, weight)
    core = (.06, -.020, 1.27)
    shell = """
neck0 neck1 top1 top0
neck1 arm1p top2 top1
neck1 neck2 arm0q arm1p
neck2 neck3 arm0r arm0q
neck3 arm0s arm0r
neck3 neck4 arm0t arm0s
neck4 back5 arm0t
neck4 neck5 back6 back5
arm0t back5 arm1t
arm1t back5 blade5 arm2t
back5 back6 blade6 blade5
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 arm1p arm2p bust2
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 arm2p low3 low2
arm2p arm2v low3
arm2v arm2t low4 low3
arm2t blade5 low5 low4
blade5 blade6 low6 low5
""".strip().splitlines() + [f"{high}{i} {high}{i + 1} {down}{i + 1} {down}{i}" for high, down in (("low", "slack"), ("slack", "gather"), ("gather", "hem")) for i in range(6)]
    for line in shell:
        cloth.face(line, RIB if "hem" in line else HOOD, core if cloth.points[line.split()[0]].z > 1.21 else (.02, -.010, cloth.points[line.split()[-1]].z))
    cloth.clear(HOOD, 1.10, 1.40, .014, arms=False)
    # Its inside, for the open front, and the edges between them.
    for line in shell:
        for n in line.split():
            if n + "_in" not in cloth.points and not n.startswith("arm"):
                at = cloth.points[n]
                inwards = (Vector((0 if at.x == 0 else at.x * .6, -.010, at.z)) - at).normalized() * .006
                cloth.add(n + "_in", at + inwards, cloth.weights[n])
        if "arm" not in line:
            cloth.face([n + "_in" for n in line.split()], LINING, core if cloth.points[line.split()[0]].z > 1.21 else (.02, -.010, cloth.points[line.split()[-1]].z), True)
    front = ["neck0", "top0", "bust0", "low0", "slack0", "gather0", "hem0"]
    for a, b in zip(front, front[1:]):
        cloth.face([a, b, b + "_in", a + "_in"], RIB if b == "hem0" else HOOD, (.2, .08, 1.2))
    for i in range(6):
        cloth.face([f"hem{i}", f"hem{i + 1}", f"hem{i + 1}_in", f"hem{i}_in"], RIB, (0, 0, 2))

    # The hood, lying down: it stands up round her neck, rolls over, and hangs in a bag behind.
    up, out, drop = (.012, .026, .036, .040, .040, .038), (.012, .024, .036, .044, .052, .058), (.012, .022, .034, .056, .096, .118)
    for i, (at, weight) in enumerate(collar):
        at = Vector(at)
        way = Vector((at.x, (at.y + .045) * (1.0 if i else .6), 0)).normalized()
        for name, by, z in (("inner", -.004, .006), ("stand", out[i] * .30, up[i]), ("roll", out[i] * .85, up[i] * .72), ("belly", out[i] * 1.12, -drop[i] * .45), ("bottom", out[i] * .55, -drop[i]), ("under", .002, -drop[i] * .75)):
            cloth.add(f"{name}{i}", at + way * by + Vector((0, 0, z)), weight)
    hood = ["inner", "stand", "roll", "belly", "bottom", "under"]
    for i in range(5):
        middle = sum((cloth.points[f"{name}{k}"] for name in hood for k in (i, i + 1)), Vector()) / 12
        for a, b in zip(hood, hood[1:]):
            cloth.face(f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}", LINING if a == "inner" else HOOD, middle)
        cloth.face(f"neck{i} neck{i + 1} neck{i + 1}_in neck{i}_in", LINING, (0, -.045, 1.2))
        cloth.face(f"neck{i} neck{i + 1} inner{i + 1} inner{i}", LINING, (0, -.045, 1.41), True)
    cloth.face([f"{name}0" for name in hood], HOOD, (.10, -.02, 1.38))

    # Its cords, one down either side of the front.
    path = ((.064, .092, 1.348, chest), (.076, .127, 1.316, chest), (.080, .156, 1.262, chest), (.084, .152, 1.200, low), (.085, .148, 1.172, low), (.085, .149, 1.158, low))
    for i, (x, y, z, weight) in enumerate(path):
        y = max(y, .004 + float(np.interp(z, (1.146, 1.200, 1.262, 1.318), [cloth.points[n + "0"].lerp(cloth.points[n + "1"], .5).y for n in ("slack", "low", "bust", "top")]))) if i else y
        for end, by in (("a", -.0045), ("b", .0045)):
            wide = by * (1.7 if i > 3 else 1)
            cloth.add(f"cord{i}{end}", (x + wide, y + .002, z), weight)
            cloth.add(f"cord{i}{end}_in", (x + wide, y - .006, z), weight)
    for i in range(len(path) - 1):
        middle = sum((cloth.points[f"cord{k}{end}{side}"] for k in (i, i + 1) for end in "ab" for side in ("", "_in")), Vector()) / 8
        cloth.face(f"cord{i}a cord{i}b cord{i + 1}b cord{i + 1}a", CORD, middle)
        for end in "ab":
            cloth.face(f"cord{i}{end} cord{i}{end}_in cord{i + 1}{end}_in cord{i + 1}{end}", CORD, middle)

    # The sleeves: wide from the armpit down, sagging over ribbed cuffs.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, weight=None, sag=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            if name + k not in cloth.points:
                way = (p - middle).normalized()
                cloth.add(name + k, p + way * (by * (1 if by < .016 else .76 + .36 * way.x)) - Vector((0, 0, sag * max(0, way.x))), weight or held(source + k))
        return middle

    HAND = {"forearm": .6, "hand": .4}
    rings = {"arm2": ("arm2", .036), "arm3": ("arm3", .042), "arm4": ("arm4", .048), "arm5": ("arm5", .054), "full": ("arm5", .060, "arm6", .40, body.FORE), "sag": ("arm5", .058, "arm6", .72, body.FORE, .012),
             "tie": ("arm5", .015, "arm6", .84, body.FORE), "cuff": ("arm6", .013, "palm", .10, HAND), "wrist": ("arm6", .004, "palm", .02, HAND)}
    middles = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5] + [ring(name, *spec) for name, spec in rings.items()]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, HOOD, middles[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", HOOD, middles[1])
    names = list(rings)
    for i, (high, down) in enumerate(zip(names, names[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {down}{b} {down}{a}", {"cuff": RIB, "wrist": LINING}.get(down, HOOD), (middles[i] + middles[i + 1]) / 2, down == "wrist")
    line_inside(HOOD, LINING, ("arm", "full", "sag"))
    cloth.mirror()
    tie = middles[-3]
    zipper = np.array([tuple(cloth.points[n]) for n in reversed(front)])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        sleeve = side > np.interp(z, (1.09, 1.20, 1.26, 1.33), (.150, .152, .150, .142))
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        tone = 4 + (n[:, 2] > .5) - (n[:, 2] < -.30)
        for a, b in (((.138, 1.240), (.112, 1.222)), ((.136, 1.200), (.104, 1.180)), ((.092, 1.170), (.094, 1.138)), ((.120, 1.166), (.118, 1.136)), ((.040, 1.180), (.044, 1.138))):
            tone = np.where((np.abs(n[:, 1]) > .3) & ~sleeve & (near(a, b) < .0045), 3, tone)
        # Heavy folds round the sleeve, closer together towards the cuff, and the seam where it is sewn on, off the shoulder.
        for high, slant in ((1.190, .5), (1.120, -.5), (1.086, .5), (1.036, -.4), (1.006, .5), (.974, -.4), (.950, .4)):
            tone = np.where(sleeve & (np.abs(z - high - slant * (side - .18) - .3 * (forward + .04)) < .0045), 2 + (high > 1.1), tone)
        tone = np.where((np.abs(z - 1.268) < .0042) & (side > .152), 2, tone)
        tone = np.where((z < tie.z + .018) & sleeve, 2, tone)
        # A slanted pocket in front.
        tone = np.where((n[:, 1] > .3) & (near((.098, 1.196), (.112, 1.142)) < .0042), 2, tone)
        edge = np.interp(z, zipper[:, 2], zipper[:, 0])
        zipped = (n[:, 1] > -.2) & (side < edge + .0065) & (z < 1.350) & (forward > .05)
        rib = np.where(np.mod(round_, 2) == 0, 4, 2)
        inside = 1 + (np.mod(rows, 9) == 0)
        top = 8 + (n[:, 2] > .45) - (n[:, 2] < -.35)
        top = np.where((z < 1.202) & (z > 1.195), 7, top)  # The band under the bust.
        cut = np.interp(side, (0, .036, .066, .084, .098, .106), (1.300, 1.310, 1.326, 1.354, 1.386, 1.404))
        top = np.where((z > cut - .009) & (z < 1.36), 7, top)
        colour = np.select([stuff == RIB, stuff == LINING, stuff == BRA, stuff == BRA_IN, stuff == CORD], [rib, inside, top, 6, np.where((np.abs(n[:, 0]) > .6) | (z < 1.176), 2, 5)], tone)
        colour = np.where(((stuff == HOOD) | (stuff == RIB)) & zipped, 10 + (np.mod(rows, 2) == 0), colour)
        return cosmetics.dye(cosmetics.HOODIE, colour)

    return cloth.result(paint, exact=True)


def star_hoodie():
    """A closed-front boxy cropped hoodie with a big five-pointed star on the chest, draped hood, drawstrings, and wide baggy sleeves."""
    cloth = Cloth()
    HOOD, RIB, LINING, CORD = range(4)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}
    low = {"chest": .85, "spine": .15}

    # The torso, closed across the front centre, hanging boxy and open at the cropped hem.
    rows = {"top": (1.316, ((0, .102), (.052, .112), (.085, .118), (.123, .092)), chest),
            "bust": (1.262, ((0, .137), (.058, .140), (.094, .140), (.136, .103)), chest),
            "low": (1.200, ((0, .135), (.062, .136), (.098, .132), (.137, .083), (.137, -.008), (.122, -.077), (.076, -.119), (0, -.112)), low),
            "slack": (1.148, ((0, .132), (.063, .133), (.100, .128), (.138, .079), (.142, -.008), (.126, -.075), (.078, -.113), (0, -.104)), {"spine": .55, "chest": .45}),
            "hem": (1.106, ((0, .133), (.063, .134), (.101, .129), (.139, .080), (.144, -.008), (.128, -.075), (.080, -.113), (0, -.104)), {"spine": .75, "chest": .25})}
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weight)
    for name, at, weight in (("back6", (.079, -.131, 1.322), {"chest": .85, "clavicle": .15}), ("back7", (0, -.124, 1.318), chest), ("blade6", (.077, -.129, 1.262), {"chest": .9, "clavicle": .1}), ("blade7", (0, -.120, 1.262), chest)):
        cloth.add(name, at, weight)
    for name, out in {"arm0q": (.006, .012, .010), "arm0r": (.006, 0, .013), "arm0s": (.006, -.010, .014), "arm0t": (.003, -.017, .009), "arm1p": (.010, .040, .006), "arm1q": (.016, .026, .010),
                      "arm1r": (.024, 0, .010), "arm1s": (.018, -.017, .009), "arm1t": (.009, -.023, .001), "arm2p": (.016, .026, -.003), "arm2t": (.010, -.023, -.003), "arm2v": (.009, 0, -.016)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    collar = [((0, .060, 1.338), chest), ((.048, .066, 1.352), chest), ((.076, .050, 1.392), chest), ((.090, .004, 1.418), held("clav2")), ((.088, -.050, 1.430), held("trap0")), ((.064, -.102, 1.424), {"chest": .85, "clavicle": .15}), ((0, -.119, 1.406), chest)]
    for i, (at, weight) in enumerate(collar):
        cloth.add(f"neck{i}", at, weight)
    core = (.06, -.020, 1.27)
    shell = """
neck0 neck1 top1 top0
neck1 neck2 top2 top1
neck2 arm1p top3 top2
neck2 neck3 arm0q arm1p
neck3 neck4 arm0r arm0q
neck4 arm0s arm0r
neck4 neck5 arm0t arm0s
neck5 back6 arm0t
neck5 neck6 back7 back6
arm0t back6 arm1t
arm1t back6 blade6 arm2t
back6 back7 blade7 blade6
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade6 low6 low5
blade6 blade7 low7 low6
""".strip().splitlines() + [f"{high}{i} {high}{i + 1} {down}{i + 1} {down}{i}" for high, down in (("low", "slack"), ("slack", "hem")) for i in range(7)]
    for line in shell:
        cloth.face(line, HOOD, core if cloth.points[line.split()[0]].z > 1.21 else (.02, -.010, cloth.points[line.split()[-1]].z))
    cloth.clear(HOOD, 1.11, 1.40, .011, arms=False)

    # Turned-in lining at the cropped bottom hem so it reads thick instead of paper-thin.
    for i in range(8):
        at = cloth.points[f"hem{i}"]
        inwards = (Vector((0 if at.x == 0 else at.x * .6, -.010, at.z)) - at).normalized() * .007
        cloth.add(f"hem{i}_in", at + inwards + Vector((0, 0, .004)), cloth.weights[f"hem{i}"])
        cloth.add(f"hem{i}_up", at + inwards + Vector((0, 0, .034)), cloth.weights[f"hem{i}"])
    for i in range(7):
        cloth.face(f"hem{i} hem{i + 1} hem{i + 1}_in hem{i}_in", HOOD, (0, 0, 2))
        cloth.face(f"hem{i}_in hem{i + 1}_in hem{i + 1}_up hem{i}_up", LINING, (0, -.010, 1.12), True)

    # The neck lining, and the relaxed hood draped wide behind her neck and shoulders.
    up, out, drop = (.006, .012, .022, .030, .032, .032, .030), (.006, .011, .020, .030, .038, .044, .050), (.005, .011, .020, .032, .050, .086, .106)
    for i, (at, weight) in enumerate(collar):
        at = Vector(at)
        way = Vector((at.x, (at.y + .045) * (1.0 if i > 1 else .65), 0)).normalized()
        cloth.add(f"neck{i}_in", at - way * .005 - Vector((0, 0, .008)), weight)
        for name, by, z in (("inner", -.003, .005), ("stand", out[i] * .30, up[i]), ("roll", out[i] * .85, up[i] * .72), ("belly", out[i] * 1.12, -drop[i] * .45), ("bottom", out[i] * .55, -drop[i]), ("under", .002, -drop[i] * .75)):
            cloth.add(f"{name}{i}", at + way * by + Vector((0, 0, z)), weight)
    hood = ["inner", "stand", "roll", "belly", "bottom", "under"]
    for i in range(6):
        middle = sum((cloth.points[f"{name}{k}"] for name in hood for k in (i, i + 1)), Vector()) / 12
        for a, b in zip(hood, hood[1:]):
            cloth.face(f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}", LINING if a == "inner" else HOOD, middle)
        cloth.face(f"neck{i} neck{i + 1} neck{i + 1}_in neck{i}_in", LINING, (0, -.045, 1.2))

    # Two thin drawstrings hanging from the front neck over the upper points of the star.
    chest_z = (1.148, 1.200, 1.262, 1.316)
    chest_y = [cloth.points[f"{n}0"].lerp(cloth.points[f"{n}1"], .62).y for n in ("slack", "low", "bust", "top")]
    path = ((.034, 1.338, chest), (.035, 1.312, chest), (.036, 1.264, chest), (.036, 1.224, chest), (.036, 1.198, low))
    for i, (x, z, weight) in enumerate(path):
        y = max(.076 if i == 0 else .0, float(np.interp(z, chest_z, chest_y)) + .009)
        for end, by in (("a", -.0036), ("b", .0036)):
            wide = by * (1.2 if i == len(path) - 1 else 1)
            cloth.add(f"cord{i}{end}", (x + wide, y + .003, z), weight)
            cloth.add(f"cord{i}{end}_in", (x + wide, y - .005, z), weight)
    for i in range(len(path) - 1):
        middle = sum((cloth.points[f"cord{k}{end}{side}"] for k in (i, i + 1) for end in "ab" for side in ("", "_in")), Vector()) / 8
        cloth.face(f"cord{i}a cord{i}b cord{i + 1}b cord{i + 1}a", CORD, middle)
        for end in "ab":
            cloth.face(f"cord{i}{end} cord{i}{end}_in cord{i + 1}{end}_in cord{i + 1}{end}", CORD, middle)

    # The sleeves: relaxed and gathered slightly over fitted ribbed cuffs.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, weight=None, sag=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            if name + k not in cloth.points:
                way = (p - middle).normalized()
                cloth.add(name + k, p + way * (by * (1 if by < .014 else .85 + .25 * way.x)) - Vector((0, 0, sag * max(0, way.x))), weight or held(source + k))
        return middle

    HAND = {"forearm": .6, "hand": .4}
    rings = {"arm2": ("arm2", .034), "arm3": ("arm3", .039), "arm4": ("arm4", .043), "arm5": ("arm5", .046), "full": ("arm5", .050, "arm6", .42, body.FORE), "sag": ("arm5", .048, "arm6", .74, body.FORE, .010),
             "tie": ("arm5", .013, "arm6", .84, body.FORE), "cuff": ("arm6", .011, "palm", .10, HAND), "wrist": ("arm6", .003, "palm", .02, HAND)}
    middles = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5] + [ring(name, *spec) for name, spec in rings.items()]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, HOOD, middles[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", HOOD, middles[1])
    names = list(rings)
    for i, (high, down) in enumerate(zip(names, names[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {down}{b} {down}{a}", {"cuff": RIB, "wrist": LINING}.get(down, HOOD), (middles[i] + middles[i + 1]) / 2, down == "wrist")
    cloth.mirror()
    tie = middles[-3]

    def in_star(x, z, cx, cz, outer, inner):
        angles = np.linspace(math.pi / 2, math.pi / 2 + 2 * math.pi, 11)[:-1]
        radii = np.where(np.arange(10) % 2 == 0, outer, inner)
        vx, vz = cx + radii * np.cos(angles), cz + radii * np.sin(angles)
        inside = np.zeros(len(x), dtype=bool)
        for i in range(10):
            j = (i - 1) % 10
            xi, zi, xj, zj = vx[i], vz[i], vx[j], vz[j]
            inside ^= ((zi > z) != (zj > z)) & (x < (xj - xi) * (z - zi) / (zj - zi + 1e-12) + xi)
        return inside

    def paint(p, n, stuff):
        x, side, forward, z = p[:, 0], np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        sleeve = side > np.interp(z, (1.10, 1.20, 1.26, 1.33), (.146, .148, .146, .137))
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        tone = 4 + (n[:, 2] > .5) - (n[:, 2] < -.30)
        # Soft fabric drape creases across the boxy torso and sleeves.
        for a, b in (((.138, 1.240), (.112, 1.216)), ((.134, 1.190), (.106, 1.158)), ((.092, 1.162), (.096, 1.118)), ((.120, 1.156), (.124, 1.118))):
            tone = np.where((np.abs(n[:, 1]) > .3) & ~sleeve & (near(a, b) < .0045), 3, tone)
        tone = np.where((z < 1.116) & ~sleeve & (stuff == HOOD), 3, tone)
        for high, slant in ((1.190, .4), (1.120, -.35), (1.060, .35), (1.006, -.30), (.956, .30)):
            tone = np.where(sleeve & (np.abs(z - high - slant * (side - .18) - .25 * (forward + .04)) < .0042), 3, tone)
        tone = np.where((np.abs(z - 1.268) < .0042) & (side > .152), 3, tone)
        tone = np.where((z < tie.z + .018) & sleeve, 3, tone)
        # Bold 5-pointed star centered on the chest front.
        star = (stuff == HOOD) & ~sleeve & (n[:, 1] > .25) & (forward > .08) & in_star(x, z, 0.0, 1.224, .086, .033)
        tone = np.where(star, np.where(n[:, 2] < -.30, 6, 7), tone)
        rib = np.where(np.mod(round_, 2) == 0, 4, 2)
        inside = 1 + (np.mod(rows, 9) == 0)
        cord = np.where(z < 1.212, 8, np.where(np.abs(n[:, 0]) > .55, 2, 5))
        colour = np.select([stuff == RIB, stuff == LINING, stuff == CORD], [rib, inside, cord], tone)
        return cosmetics.dye(cosmetics.STAR_HOODIE, colour)

    return cloth.result(paint)


def athletic_shorts():
    """Very short, soft shorts with a gathered waistband and piping that curves up at the sides, and sneakers with short socks."""
    THICK = .005
    called = {i: name for name, i in body.points.items()}
    wanted = {f"navel_edge{i}" for i in range(7)} | {f"smooth_edge{i}" for i in range(14, 21)}
    chosen = [tuple(f) for f in body.faces if all(called[v] in wanted or called[v].startswith(("band", "side", "groin", "seat", "fork", "top")) or called[v] in ["hem" + k for k in "abcdefg"] for v in f)]
    edge = []

    def reshape(points, weights):
        for name, at in points.items():  # Straight over the hollows, so that it doesn't look painted on.
            if at.x == 0 and at.y < -.05 and at.z > .875:
                at.y = min(at.y, -.108 if at.z < .985 else -.094)
        for name, y in (("seat0i", -.115), ("seat1i", -.117), ("seat2i", -.113), ("seat3i", -.104), ("groin0", .107), ("fork0", .084), ("fork1", .086)):
            points[name].y = y
        # The legs end in a curve, high at the sides, and stand off her a little.
        ends = {"a": (.846, .824), "b": (.858, .845), "c": (.880, .875), "d": (.851, .843), "e": (.834, .826), "f": (.838, .822), "g": (.842, .825)}
        for i, (k, (middle, end)) in enumerate(ends.items()):
            top, smooth, hem = points["top" + k], points[f"smooth_edge{14 + i}"], points["hem" + k]
            wide = Vector((hem.x - .080, hem.y, 0)).normalized() * (.002 if k in "fg" else .009)
            top.z = {"c": .892}.get(k, top.z)
            for at, z, by in ((smooth, middle, .5), (hem, end, 1)):
                at.x, at.y = (top.x + hem.x) / 2 + wide.x * by, (top.y + hem.y) / 2 + wide.y * by
                at.x, at.z = max(at.x, .003), z
        # Behind, it hangs from her hips more than from her thighs, or a raised leg would pull it forward underneath.
        for names, share in ((("seat2i", "seat2s", "seat2d", "seat2h"), .28), (("seat3i", "seat3s", "seat3d", "seat3h"), .34), (("seat4i", "seat4s", "seat4d"), .36), (("tope", "topd"), .38),
                             (("smooth_edge17", "smooth_edge18"), .40), (("hemd", "heme"), .42), (("topf", "smooth_edge19", "hemf"), .60)):
            for name in names:
                weights[name] = {"hips": 1 - share, "thigh": share}
                if share > .33 and share < .5:
                    points[name].y -= .009 if name.startswith(("hem", "smooth")) else .007

        edge.extend(tuple(points["hem" + k]) for k in ends)

    points, polygons, weights = second_skin(chosen, THICK, reshape, .890, "side1")
    edge.append(edge[0])

    # The cords at the waist, and the shoes: a sneaker each, with a sock that shows above it.
    cloth = Cloth()
    CORD, SHOE, SOLE = range(3)
    for i, (x, y, z) in enumerate(((.011, .116, .966), (.017, .118, .935), (.015, .117, .900))):
        for end, by in (("a", -.0042), ("b", .0042)):
            cloth.add(f"cord{i}{end}", (x + by, y, z), {"hips": 1})
            cloth.add(f"cord{i}{end}_in", (x + by, y - .006, z), {"hips": 1})
    for i in range(2):
        cloth.face(f"cord{i}a cord{i}b cord{i + 1}b cord{i + 1}a", CORD, (.015, 0, .93))
        cloth.face(f"cord{i}a cord{i}a_in cord{i + 1}a_in cord{i + 1}a", CORD, (.05, .113, .93))
        cloth.face(f"cord{i}b cord{i}b_in cord{i + 1}b_in cord{i + 1}b", CORD, (-.05, .113, .93))
    shoe(cloth, {"ankle": (.104, ((.070, .046), (.085, -.016), (.072, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.024, .048)), body.FOOT),
                 "collar": (.128, ((.068, .032), (.083, -.020), (.070, -.066), (.046, -.074), (.021, -.066), (.007, -.024), (.027, .034)), body.FOOT),
                 "sock": (.132, ((.064, .022), (.078, -.021), (.067, -.061), (.046, -.068), (.024, -.061), (.010, -.024), (.030, .024)), body.FOOT),
                 "cuff": (.178, ((.064, .015), (.081, -.025), (.068, -.063), (.045, -.070), (.021, -.063), (.007, -.030), (.030, .019)), body.SHIN),
                 "rim": (.174, ((.056, .002), (.068, -.028), (.059, -.054), (.046, -.058), (.033, -.054), (.020, -.030), (.036, .006)), body.SHIN)}, SHOE, SOLE, thick=.034, lift=.012)
    cloth.clear(SHOE, .040, .175, .004)
    order = {name: len(points) + k for k, name in enumerate(cloth.points)}
    points += cloth.points.values()
    weights += [{bone.removesuffix("_r"): w for bone, w in held.items()} for held in cloth.weights.values()]
    polygons += [tuple(order[name] for name in f) for f in cloth.polygons]

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .35, n[:, 1] < -.35
        round_ = np.where(front | back, column, deep)
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        tone = 4 + (n[:, 2] > .45) - (n[:, 2] < -.35)
        for a, b in (((.012, .872), (.050, .886)), ((.020, .852), (.060, .858))):
            tone = np.where((front | back) & (near(a, b) < .0042), 3, tone)
        tone = np.where((side < .0045) & (z < .955), 2, tone)
        # The waistband: gathered on elastic, with a seam under it.
        tone = np.where(z > .960, np.where(np.mod(round_, 2) == 0, 4, 2), tone)
        tone = np.where((z > .953) & (z <= .960), 1, tone)
        # The piping: round each leg, and up the sides to the waistband.
        away = np.min([np.linalg.norm(np.stack([side, forward, z], 1) - (np.array(a) + (np.array(b) - np.array(a)) * t), axis=1) for a, b in zip(edge, edge[1:]) for t in np.linspace(0, 1, 9)], 0)
        climb = (side > .10) & (np.abs(forward - np.interp(z, (.862, .890, .955), (.006, .024, .030))) < .0045) & (z < .955)
        tone = np.where((away < .0095) | climb, 7, tone)
        inner = (n[:, 0] * (side - .075) * np.sign(p[:, 0] + 1e-9) + n[:, 1] * forward < 0) & (z < .885) & (away >= .0095) & (n[:, 2] > -.6)
        tone = np.where(inner, 1, tone)
        cord = (forward > .1105) & (side < .024) & (z > .899) & (z < .967) & (np.abs(side - np.interp(z, (.900, .935, .966), (.015, .017, .011))) < .0060)
        tone = np.where(cord, 7, tone)
        # Sneakers with a stripe and laces, and white socks with a ring round them.
        canvas = 10 + (n[:, 2] > .5) - (n[:, 2] < -.3)
        canvas = np.where((np.floor((forward - .112) * cosmetics.DENSITY + .5) == 0) & (z > .040), 8, canvas)
        stripe = (np.abs(n[:, 0]) > .5) & (np.abs(z - .058 - (forward - .010) * .30) < .0065) & (forward > -.030) & (forward < .070)
        canvas = np.where(stripe, 3, canvas)
        laces = (side > .024) & (side < .070) & (forward > .040) & (forward < .106) & (n[:, 2] > .3)
        canvas = np.where(laces, np.where(np.mod(deep, 3) == 0, 12, 9), canvas)
        canvas = np.where(z > .1305, np.where(np.abs(z - .164) < .0042, 3, 15 - (np.mod(round_, 2) == 0)), canvas)
        canvas = np.where(z < .0345, 15 - (np.abs(rows - 2) < .5) - (n[:, 2] < -.7), canvas)
        return cosmetics.dye(cosmetics.SHORTS, np.where(z < .30, canvas, tone))

    return points, polygons, paint, None, weights


def ranger_corset():
    """A gathered blouse off the shoulders with striped sleeves tied into puffs, a short leather corset under the bust, laced in front and behind, and straps that cross up to a choker."""
    cloth = Cloth()
    BLOUSE, LINING, SLEEVE, STRAP = range(4)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}
    # Behind, everything dips in a V.
    rows = {"top": ((1.279, 1.286, 1.292, 1.284, 1.246, 1.238, 1.206, 1.176), ((0, .101), (.036, .112), (.074, .112), (.122, .086), (.123, -.026), (.112, -.080), (.066, -.088), (0, -.067)), chest),
            "bust": ((1.262, 1.262, 1.262, 1.258, 1.232, 1.224, 1.194, 1.166), ((0, .121), (.034, .134), (.070, .139), (.1265, .095), (.121, -.022), (.107, -.073), (.062, -.081), (0, -.063)), chest),
            "puff": ((1.222, 1.221, 1.221, 1.223, 1.218, 1.210, 1.182, 1.156), ((0, .110), (.036, .126), (.072, .128), (.115, .076), (.116, -.018), (.103, -.064), (.058, -.076), (0, -.061)), {"chest": .9, "spine": .1}),
            "low": ((1.206, 1.206, 1.206, 1.206, 1.204, 1.196, 1.170, 1.145), ((0, .095), (.036, .099), (.070, .096), (.107, .055), (.110, -.007), (.098, -.053), (.055, -.073), (0, -.059)), {"chest": .8, "spine": .2}),
            "rib": ((1.160, 1.160, 1.160, 1.160, 1.158, 1.150, 1.136, 1.122), ((0, .094), (.036, .093), (.060, .087), (.092, .047), (.100, -.008), (.090, -.044), (.051, -.066), (0, -.056)), {"spine": .55, "chest": .45}),
            "waist": (1.106, ((0, .096), (.030, .095), (.054, .089), (.082, .048), (.090, -.006), (.080, -.037), (.047, -.057), (0, -.051)), {"spine": 1}),
            "hem": ((1.052, 1.062, 1.071, 1.077, 1.077, 1.074, 1.069, 1.062), ((0, .115), (.037, .112), (.071, .104), (.107, .056), (.117, -.006), (.106, -.049), (.063, -.079), (0, -.070)), {"spine": .8, "hips": .2}),
            "tuck": ((1.064, 1.074, 1.082, 1.088, 1.088, 1.085, 1.080, 1.073), ((0, .106), (.035, .104), (.066, .097), (.100, .052), (.109, -.006), (.098, -.045), (.058, -.072), (0, -.063)), {"spine": .85, "hips": .15})}
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z[i] if isinstance(z, tuple) else z), weight)
    # Over the bust it follows her closely, with a soft dip in the middle: a point more between every two in front, and two rows more.
    for name, high, down in (("upper", "top", "bust"), ("lower", "bust", "puff")):
        for i in range(8):
            cloth.add(f"{name}{i}", cloth.points[f"{high}{i}"].lerp(cloth.points[f"{down}{i}"], .5), chest)
    figure = BVHTree.FromPolygons(female.verts, [f for f in body.faces if all("chest" in body.weights[v] for v in f)])
    fine = ["top", "upper", "bust", "lower", "puff", "low"]
    for name in fine:
        for i in range(3):
            cloth.add(f"{name}{i}m", cloth.points[f"{name}{i}"].lerp(cloth.points[f"{name}{i + 1}"], .5), cloth.weights[f"{name}{i}"])
        if name != "low":
            for i in ("2m", "2", "1m", "1", "0m"):
                at = cloth.points[name + i]
                hit = figure.ray_cast(Vector((at.x, .5, at.z)), Vector((0, -1, 0)))[0]
                at.y = hit.y + .005
            cloth.points[name + "0"].y = cloth.points[name + "0m"].y - .008
    columns = ["0", "0m", "1", "1m", "2", "2m", "3", "4", "5", "6", "7"]
    for high, down in zip(fine, fine[1:]):
        for a, b in zip(columns, columns[1:]):
            cloth.face(f"{high}{a} {high}{b} {down}{b} {down}{a}", BLOUSE, (0, -.008, cloth.points[down + "4"].z))
    coarse = ["low", "rib", "waist", "hem", "tuck"]
    for high, down in zip(coarse, coarse[1:]):
        for i in range(7):
            between = f"{high}{i}m" if high == "low" and i < 3 else ""
            cloth.face(f"{high}{i} {between} {high}{i + 1} {down}{i + 1} {down}{i}", LINING if down == "tuck" else BLOUSE, (0, 0, 1.5) if down == "tuck" else (0, -.008, cloth.points[down + "4"].z))
    cloth.clear(BLOUSE, 1.085, 1.29, .004, arms=False)
    # A frill along the top, that turns in to her skin.
    edge = [cloth.points[f"top{i}m"].copy() if t and i < 3 else cloth.points[f"top{i}"].lerp(cloth.points[f"top{i + 1}"], t) for i in range(7) for t in (0, .5)] + [cloth.points["top7"].copy()]
    for i, at in enumerate(edge):
        away = Vector((at.x, at.y + .010, 0)).normalized()
        cloth.add(f"seam{i}", at + away * .002 - Vector((0, 0, .004)), chest)
        cloth.add(f"ruffle{i}", at + away * (.003 if i % 2 else .008) + Vector((0, 0, .010 if i % 2 else .005)), chest)
        inwards = away * (.030 if i == 0 else .010)
        cloth.add(f"skin{i}", at - Vector((0 if at.x == 0 else inwards.x, inwards.y, .008)), chest)
    for i in range(14):
        cloth.face(f"seam{i} seam{i + 1} ruffle{i + 1} ruffle{i}", BLOUSE, (0, -.010, edge[i].z))
        cloth.face(f"ruffle{i} ruffle{i + 1} skin{i + 1} skin{i}", BLOUSE, edge[i] - Vector((0, 0, .1)))

    # Half of the bow that ends the lacing behind, with a cord hanging from it.
    for name, x, y, z in (("mid0", 0, -.078, 1.090), ("mid1", 0, -.078, 1.078), ("loop0", .026, -.080, 1.096), ("loop1", .029, -.080, 1.076), ("loop2", .015, -.089, 1.086),
                          ("end0", .002, -.079, 1.082), ("end1", .010, -.080, 1.082), ("end2", .021, -.104, 1.004), ("end3", .013, -.104, 1.000)):
        cloth.add("bow_" + name, (x, y, z), {"spine": .8, "hips": .2})
    for line in ("mid0 loop0 loop2", "loop0 loop1 loop2", "loop1 mid1 loop2", "mid1 mid0 loop2", "end0 end1 end2 end3"):
        cloth.face(["bow_" + n for n in line.split()], STRAP, (.012, 0, 1.07))
    # The choker.
    neck = {"chest": .3, "head": .7}
    for i in range(7):
        at = skin(f"throat{i}")
        away = Vector((at.x, at.y + .046, 0)).normalized()
        for end, z, by in (("in0", .008, 0), ("a", .008, .0055), ("b", -.008, .0065), ("in1", -.008, 0)):
            cloth.add(f"choker{i}{end}", at + (Vector((0, away.y * by, z)) if at.x == 0 else away * by + Vector((0, 0, z))), neck)
    for i in range(6):
        for a, b, inside in (("in0", "a", (0, -.046, 1.30)), ("a", "b", (0, -.046, 1.435)), ("b", "in1", (0, -.046, 1.55))):
            cloth.face(f"choker{i}{a} choker{i + 1}{a} choker{i + 1}{b} choker{i}{b}", STRAP, inside)
    cloth.clear(STRAP, 1.36, 1.45, .003, arms=False)

    # The sleeves: from a frill below the shoulder, tied into three puffs, and open like a bell at the end.
    letters = "pqrstv"

    def ring(name, source, by, towards=None, t=0.0, lift=0.0, frill=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        middle = sum(at.values(), Vector()) / 6
        for i, (k, p) in enumerate(at.items()):
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * (by * (1 if by < .016 else .72 + .38 * way.x) + frill * (-1) ** i) + Vector((0, 0, lift)), held(source + k))
        return middle + Vector((0, 0, lift))

    rings = {"lip": ("arm2", .003, None, 0, .006), "frill": ("arm2", .026, None, 0, .020, .004), "band": ("arm2", .013, None, 0, .002), "puff0": ("arm2", .036, "arm3", .50), "tie0": ("arm3", .013, "arm4", .06),
             "puff1": ("arm3", .036, "arm4", .42), "tie1": ("arm3", .012, "arm4", .80), "puff2": ("arm4", .036, "arm5", .55), "tie2": ("arm5", .012, "arm6", .12), "bell": ("arm5", .040, "arm6", .50), "inside": ("arm5", .005, "arm6", .30)}
    middles = [ring(name, *spec) for name, spec in rings.items()]
    names = list(rings)
    for i, (high, down) in enumerate(zip(names, names[1:])):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            inside = middles[i] - Vector((0, 0, .1)) if i == 0 else (middles[i] + middles[i + 1]) / 2
            cloth.face(f"{high}{a} {high}{b} {down}{b} {down}{a}", LINING if down == "inside" else SLEEVE, inside, down == "inside")
    cloth.mirror()

    # The straps, from the bust to the other side of the choker. Each is one flat ribbon, square to her skin all along, pulled straight over the hollows.
    count = len(female.verts)
    front = [f for f in body.faces if all(set(body.weights[v]) & {"chest", "head", "clavicle"} for v in f)]
    whole = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], front + [tuple(v + count for v in reversed(f)) for f in front])
    for way in (1, -1):
        spots, normals = [], []
        for x, z in ((.080, 1.288), (.060, 1.308), (.040, 1.327), (.020, 1.345), (0, 1.362), (-.013, 1.382), (-.021, 1.403), (-.026, 1.424)):
            at, normal, *_ = whole.ray_cast(Vector((x * way, .5, z)), Vector((0, -1, 0)))
            spots.append(at)
            normals.append(normal if normal.y > 0 else -normal)
        taut = [max([at.y] + [np.interp(at.z, (low.z, high.z), (low.y, high.y)) for low in spots[:i] for high in spots[i + 1:]]) for i, at in enumerate(spots)]
        for at, y in zip(spots, taut):
            at.y = y
        for i, at in enumerate(spots):
            along = (spots[min(i + 1, 7)] - spots[max(i - 1, 0)]).normalized()
            out = sum(normals[max(i - 1, 0):i + 2], Vector())
            out = (out - along * out.dot(along)).normalized()
            across = along.cross(out).normalized() * .0062
            head = float(np.interp(at.z, (1.362, 1.424), (0, .7)))
            for end, by in (("a", across), ("b", -across)):
                cloth.add(f"strap{way}_{i}{end}", at + by + out * (.0050 if way == 1 else .0030), {"chest": 1 - head, "head": head} if head else chest)
        for i in range(7):
            quad = [f"strap{way}_{i}a", f"strap{way}_{i}b", f"strap{way}_{i + 1}b", f"strap{way}_{i + 1}a"]
            inside = (spots[i] + spots[i + 1]) / 2 - (normals[i] + normals[i + 1]).normalized() * .1
            cloth.face(quad, STRAP, inside)
            cloth.face(quad, STRAP, inside, True)
    line = np.array([tuple(at) for at in reversed(middles[2:])])
    line = line[np.argsort(line[:, 2])]
    ties = [middles[names.index(name)].z for name in ("tie0", "tie1", "tie2")]
    end = middles[names.index("bell")].z

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front = forward > .012
        long = np.modf(np.abs(np.sin((column + deep) * 12.9898 + 4) * 43758.5453))[0]
        edge = np.where(forward > -.010, 1.211, np.interp(side, (0, .055, .098, .110), (1.150, 1.175, 1.201, 1.210)))  # Of the corset: a V behind.
        # The linen: gathered at the frill and down into the corset, smooth between them.
        linen = 4 + (n[:, 2] > .30) - (n[:, 2] < -.35)
        linen = np.where((z > 1.281 - .018 * long) & (long > .40) & front, 3, linen)
        linen = np.where((z < edge + .013 + .016 * long) & (long > .35), 3, linen)
        linen = np.where((z < edge + .006) | front & (side < .005) & (z < 1.260), 2, linen)
        bow = front & (z > 1.248) & (z < 1.280) & ((np.abs(np.abs(z - 1.272) - side * .5) < .0045) & (side < .020) | (np.abs(side - (1.272 - z) * .45) < .0045) & (z < 1.272))
        linen = np.where(bow, 10, linen)
        # The corset: panels with seams, a trimmed edge, lacing down the front, and a brass plate where that ends.
        hide = 14 + (n[:, 2] > .30) - (n[:, 2] < -.40)
        for seam in (np.interp(z, (1.06, 1.105, 1.21), (.038, .034, .044)), np.interp(z, (1.06, 1.105, 1.21), (.074, .062, .084))):
            hide = np.where((np.abs(side - seam) < .0042) & (np.abs(n[:, 1]) > .3), 13, hide)
        hide = np.where((np.abs(n[:, 0]) > .6) & (deep == -1), 13, hide)
        gap = np.where(front, np.interp(z, (1.08, 1.21), (.010, .017)), np.interp(z, (1.07, 1.15), (.009, .016)))
        laced = (n[:, 1] * forward > 0) & (z > np.where(front, 1.098, 1.078)) & (z < edge - .010)
        hide = np.where(laced & (side < gap), 12, hide)
        climb = np.mod(z * cosmetics.DENSITY, 8) / 8
        for way in (1, -1):
            hide = np.where(laced & (np.abs(p[:, 0] - way * (2 * np.abs(2 * climb - 1) - 1) * gap) < .0048), 16, hide)
        hide = np.where(laced & (side >= gap) & (side < gap + .008) & (np.mod(rows, 4) == 0), 18, hide)
        hem = np.interp(np.degrees(np.arctan2(forward + .005, side)), (-90, -48, -30, 0, 28, 56, 72, 90), (1.062, 1.069, 1.074, 1.077, 1.077, 1.071, 1.062, 1.052))
        hide = np.where((z < hem + .008) | (z > edge - .009), 16, hide)
        size = side + np.abs(z - 1.078) * .75
        hide = np.where(front & (size < .021), 18 + (z > 1.080) - (size > .015), hide)
        hide = np.where((np.abs(side - .054) < .0042) & np.isin(rows, (142, 147)) & (front | (z < edge - .012)), 18, hide)
        torso = np.where(z > edge, linen, hide)
        # The sleeves: striped lengthways, gathered at the ties, with a trimmed end.
        x, y = np.interp(z, line[:, 2], line[:, 0]), np.interp(z, line[:, 2], line[:, 1])
        stripe = np.mod(np.floor((np.degrees(np.arctan2(forward - y, side - x)) + 180) / 22.5), 2) == 0
        light = (n[:, 2] > .30).astype(int) - (n[:, 2] < -.35)
        sleeve = np.where(stripe & (z > ties[2]), 4, 10) + light
        for tie in ties:
            sleeve = np.where((np.abs(z - tie) < .016) & (long > .5), np.where(sleeve > 5, 8, 2), sleeve)
            sleeve = np.where(np.abs(z - tie) < .0055, 15, sleeve)
        sleeve = np.where(z > middles[2].z - .002, 4 - (np.mod(column + deep, 2) == 0), sleeve)
        sleeve = np.where(z < end + .010, 18, sleeve)
        colour = np.select([stuff == SLEEVE, stuff == LINING, stuff == STRAP], [sleeve, np.where(side > .115, 7, 12), 14 + (n[:, 2] > .3)], torso)
        return cosmetics.dye(cosmetics.RANGER, colour)

    return cloth.result(paint)


def ranger_skirt():
    """A long, high-waisted wrap skirt, open over her left leg, on a wide belt with a brass buckle. Under it short shorts, a strap round each thigh, and buckled boots."""
    cloth = Cloth()
    SKIRT, LINING, BELT, METAL, FLAP, SHORTS, STRAP, BOOT, SOLE, POUCH = range(10)
    COLUMNS, COUNT = 30, 20
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)]
    count = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])

    def spot(column, z, out, wave=0.0):
        """Columns go round from the front by her right. wave: from -1 to 1, how far this one is folded out."""
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .895)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.0 else (high, high - .02)))
        fall = max(0, .935 - z)
        return Vector((0, -.004, z)) + way * (near + out + float(np.interp(fall, (0, .10, .30, .55, .80), (0, .012, .038, .062, .080))) + wave * float(np.interp(fall, (0, .10, .80), (.001, .007, .018))))

    JOINTS = (.920, .680, .430, .180)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
        if z > .935:
            return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}
        loose = float(np.interp(z, (.880, .935), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):
            past = float(np.interp(z, (JOINTS[k] - .055, JOINTS[k] + .055), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        at = column / 3 % 10
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate(parts):
                if share * part * loose > .001:
                    held[f"skirt{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):
        cloth.strip(f"skirt{c}", [spot(c * 3, z, .010) for z in JOINTS])
    # The waist goes all the way round, down to under the belt.
    waist = ((1.107, .003), (1.094, .006), (1.045, .010), (1.000, .012), (.955, .013), (.912, .014))
    for i, (z, out) in enumerate(waist):
        for c in range(COLUMNS):
            fold = (.5 - c % 2) * float(np.interp(z, (.94, 1.0, 1.08), (0, .005, .001)))  # Gathered.
            cloth.add(f"yoke{i}_{c}", spot(c, z, out + fold), weight(c, max(z, .936)))
            if i in (0, 5):
                cloth.add(f"yoke{i}_{c}_in", spot(c, z, .002 if i else -.001), weight(c, max(z, .936)))
    for c in range(COLUMNS):
        d = (c + 1) % COLUMNS
        for i in range(5):
            cloth.face(f"yoke{i}_{c} yoke{i}_{d} yoke{i + 1}_{d} yoke{i + 1}_{c}", SKIRT, (0, -.004, waist[i + 1][0]))
        for i, z in ((0, .5), (5, 1.5)):
            cloth.face(f"yoke{i}_{c} yoke{i}_{d} yoke{i}_{d}_in yoke{i}_{c}_in", SKIRT, (0, -.004, z))
    # The wrap: from an edge that slants from the buckle to her right, round behind her, to her left hip.
    edge_at = lambda z: float(np.interp(z, (.20, .60, .930), (2.6, .9, -2.6)))
    LAST = 20.6
    hem_at = lambda u: float(np.interp(u, (0, .10, .28, .55, 1), (.30, .19, .150, .235, .330)))
    levels = (0, .08, .20, .38, .60, .80, 1)
    for i, t in enumerate(levels):
        for k in range(COUNT + 1):
            u = k / COUNT
            z = .932 + (hem_at(u) - .932) * t
            c = edge_at(z) + (LAST - edge_at(z)) * u
            at = spot(c, z, .014, (1 if k % 2 else -1) + .5 * math.sin(k * 2.3) if 0 < k < COUNT else 0)
            sway = float(np.interp(z, (.15, .70), (.009, 0)))
            cloth.add(f"wrap{i}_{k}", at, weight(c, z), sway)
            cloth.add(f"wrap{i}_{k}_in", at + (Vector((0, -.004, z)) - at).normalized() * .005, weight(c, z), sway)
    for i in range(len(levels) - 1):
        for k in range(COUNT):
            quad = [f"wrap{i}_{k}", f"wrap{i}_{k + 1}", f"wrap{i + 1}_{k + 1}", f"wrap{i + 1}_{k}"]
            for suffix, stuff in (("", SKIRT), ("_in", LINING)):
                q = [name + suffix for name in (quad if k % 2 else quad[1:] + quad[:1])]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, -.004, sum(cloth.points[m].z for m in f) / 3), stuff == LINING)
        for k, by in ((0, 1), (COUNT, COUNT - 1)):
            cloth.face([f"wrap{i}_{k}", f"wrap{i + 1}_{k}", f"wrap{i + 1}_{k}_in", f"wrap{i}_{k}_in"], SKIRT, cloth.points[f"wrap{i}_{by}"])

    # A linen flap that hangs from the belt over her left hip.
    for i, z in enumerate((.925, .850, .760)):
        for k in range(4):
            c = 21.0 + k * (1.15 + .08 * i)
            low = z - (.012 if i == 2 and k in (1, 2) else 0)
            at = spot(c, low, .019)
            cloth.add(f"flap{i}_{k}", at, weight(c, low), .001 * i)
            cloth.add(f"flap{i}_{k}_in", at + (Vector((0, -.004, low)) - at).normalized() * .005, weight(c, low), .001 * i)
    for i in range(2):
        for k in range(3):
            names = [f"flap{i}_{k}", f"flap{i}_{k + 1}", f"flap{i + 1}_{k + 1}", f"flap{i + 1}_{k}"]
            cloth.face(names, FLAP, (0, -.004, .85))
            cloth.face([name + "_in" for name in names], FLAP, (0, -.004, .85), True)
        for k, by in ((0, 1), (3, 2)):
            cloth.face([f"flap{i}_{k}", f"flap{i + 1}_{k}", f"flap{i + 1}_{k}_in", f"flap{i}_{k}_in"], FLAP, cloth.points[f"flap{i}_{by}"])
    # The belt, a little higher on her left, and its buckle.
    centre = lambda c: .928 - .011 * math.sin(math.radians(c * 360 / COLUMNS))
    for name, by, out in (("belt0", .018, .012), ("belt1", .018, .024), ("belt2", -.018, .026), ("belt3", -.018, .012)):
        for c in range(0, COLUMNS, 2):
            cloth.add(f"{name}_{c}", spot(c, centre(c) + by, out), {"hips": 1})
    for a, b in (("belt0", "belt1"), ("belt1", "belt2"), ("belt2", "belt3")):
        for c in range(0, COLUMNS, 2):
            d = (c + 2) % COLUMNS
            cloth.face(f"{a}_{c} {a}_{d} {b}_{d} {b}_{c}", BELT, (0, -.004, centre(c)))
    y = max(cloth.points[n].y for n in ("belt1_0", "belt2_0"))
    plate = ((-.040, .004), (-.024, .026), (.024, .026), (.040, .004), (.022, -.026), (-.022, -.026))
    for k, (u, v) in enumerate(plate):
        cloth.add(f"plate{k}", (u, y + .006, .926 + v), {"hips": 1})
        cloth.add(f"plate{k}_in", (u * 1.05, y - .010, .926 + v * 1.05), {"hips": 1})
    cloth.add("plate", (0, y + .013, .926), {"hips": 1})
    for k in range(6):
        m = (k + 1) % 6
        cloth.face(f"plate{k} plate{m} plate", METAL, (0, y - .1, .926))
        cloth.face(f"plate{k} plate{m} plate{m}_in plate{k}_in", METAL, (0, y, .926))
    # A pouch on the belt, behind her right hip.
    POUCH_AT = 11.6
    base, tip = spot(POUCH_AT, .900, .016), spot(POUCH_AT, .900, .050)
    out = (tip - base).normalized()
    across = Vector((-out.y, out.x, 0))
    for name, u, v, deep in (("tl", -1, 1, .9), ("tr", 1, 1, .9), ("br", 1, -1, 1), ("bl", -1, -1, 1)):
        at = base + across * u * (.028 if v > 0 else .032) + Vector((0, 0, .034 * v))
        cloth.add(f"pouch_{name}", at + out * .030 * deep, {"hips": 1})
        cloth.add(f"pouch_{name}_in", at, {"hips": 1})
    middle = base + out * .014
    names = ("tl", "tr", "br", "bl")
    cloth.face([f"pouch_{name}" for name in names], POUCH, middle)
    for a, b in zip(names, names[1:] + names[:1]):
        cloth.face(f"pouch_{a} pouch_{b} pouch_{b}_in pouch_{a}_in", POUCH, middle)
    skirt = cloth

    # Both legs: the shorts are her own polygons, a little further out.
    cloth = Cloth()
    called = {i: name for name, i in body.points.items()}
    wanted = {f"smooth_edge{i}" for i in range(14, 21)}
    for f in body.faces:
        names = [called[v] for v in f]
        if not all(name in wanted or name.startswith(("band", "side", "groin", "seat", "fork", "top")) for name in names):
            continue
        for v, name in zip(f, names):
            if "own_" + name not in cloth.points:
                at = body.verts[v].copy()
                way = Vector((at.x - (.080 if name in wanted or name.startswith("top") else 0), at.y, 0)).normalized() * .004
                cloth.add("own_" + name, (0 if at.x == 0 else max(.001, at.x + way.x), at.y + way.y, at.z), body.weights[v])
        at = sum((body.verts[v] for v in f), Vector()) / len(f)
        cloth.face(["own_" + name for name in names], SHORTS, (.080, 0, at.z) if at.z < .86 else (0, 0, .96))
    # A strap round the thigh, with a buckle.
    round_leg = "abcdefg"
    for name, t, by in (("in0", .62, 0), ("strap0", .62, .006), ("strap1", .84, .006), ("in1", .84, 0)):
        at = {k: body.verts[body.points["hem" + k]].lerp(body.verts[body.points["mid" + k]], t) for k in round_leg}
        middle = sum(at.values(), Vector()) / 7
        for k, q in at.items():
            cloth.add(f"thigh_{name}{k}", q + (q - middle).normalized() * by, body.THIGH)
    for a, b in (("in0", "strap0"), ("strap0", "strap1"), ("strap1", "in1")):
        for k, m in zip(round_leg, round_leg[1:] + round_leg[:1]):
            cloth.face(f"thigh_{a}{k} thigh_{a}{m} thigh_{b}{m} thigh_{b}{k}", STRAP, middle + Vector((0, 0, {"in0": -.1, "strap0": .01, "strap1": .1}[a])))
    shoe(cloth, {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
                 "low": (.165, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
                 "mid": (.270, ((.072, .012), (.092, -.033), (.076, -.080), (.048, -.087), (.021, -.080), (.004, -.043), (.032, .020)), body.SHIN),
                 "calf": (.375, ((.084, .012), (.106, -.040), (.084, -.097), (.052, -.105), (.021, -.098), (.001, -.044), (.032, .024)), body.SHIN),
                 "fold": (.405, ((.088, .016), (.111, -.040), (.088, -.101), (.052, -.110), (.019, -.102), (.001, -.044), (.030, .028)), body.SHIN),
                 "rim": (.398, ((.074, -.004), (.092, -.041), (.074, -.085), (.052, -.092), (.031, -.087), (.007, -.044), (.036, .007)), body.SHIN)}, BOOT, SOLE)
    cloth.clear(BOOT, .03, .39, .004)
    cloth.mirror()
    assert not cloth.points.keys() & skirt.points.keys()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        turn = np.where(round_ > 25, round_ - COLUMNS, round_)
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        begin = np.interp(z, (.20, .60, .930), (2.6, .9, -2.6))
        u = np.clip((turn - begin) / (LAST - begin), 0, 1)
        # The wrap: lit ridges and dark valleys, with a paler border along its edges and its hem.
        ridge = np.abs(np.mod(u * COUNT, 2) - 1)  # 0 in a valley, 1 on a ridge.
        strand = np.floor(u * COUNT * 1.5)
        cloth_ = 10 - cosmetics.threads(column, deep, rows)
        cloth_ = np.where((ridge > .80) & (z < .88), 11, cloth_)
        cloth_ = np.where((ridge < .22) & (z > .18 + .25 * chance(strand, 3)), 9, cloth_)
        cloth_ = np.where((ridge < .09) & (z > .30), 8, cloth_)
        hem = np.interp(u, (0, .10, .28, .55, 1), (.30, .19, .150, .235, .330))
        away = np.minimum(np.minimum((turn - begin) * .040, (LAST - turn) * .040), (z - hem) * .9)
        border = (stuff == SKIRT) & (z < .915)
        cloth_ = np.where(border & (away < .024), 8, cloth_)
        cloth_ = np.where(border & (away < .024) & (away > .016), 4, cloth_)
        # The belt: a stitched edge and brass studs. The buckle, with a dark rim.
        lift = (z - .928 + .011 * np.sin(np.radians(round_ * 360 / COLUMNS))) * cosmetics.DENSITY
        hide = np.where(np.abs(lift) > 1.6, 13, 15)
        hide = np.where((np.abs(lift) < .6) & (np.mod(np.floor(round_ * 4), 5) == 0), 18, hide)
        # The waist: gathers of uneven length under the corset.
        tuck = np.floor(round_ * 2)
        cloth_ = np.where((stuff == SKIRT) & (z > 1.060 - .100 * chance(tuck, 9)) & (chance(tuck, 5) > .45), 8, cloth_)
        # A band of studded leather like the belt's, all of it hidden by the corset.
        up = np.floor((z - 1.080) * cosmetics.DENSITY)
        band = np.select([up == 0, up == 2], [12, np.where(np.mod(np.floor(round_ * 3), 6) == 0, 18, 15)], 14)
        cloth_ = np.where((stuff == SKIRT) & (up >= 0), band, cloth_)
        bag = 14 + (n[:, 2] > .4) - (n[:, 2] < -.4)
        bag = np.where(z > .902, 15, bag)
        bag = np.where(np.abs(z - .901) < .0042, 12, bag)
        middle_ = np.hypot(p[:, 0] - tip.x, forward - tip.y)
        bag = np.where((middle_ < .026) & (np.abs(z - .905) < .0085) & (np.abs((p[:, 0] - base.x) * across.x + (forward - base.y) * across.y) < .0065), 18, bag)
        size = side / .040 + np.abs(z - .926) / .052
        metal = np.where(size > .80, 17, np.where((size > .30) & (size < .48), 17, 18 + (n[:, 2] > .05)))
        flap = 4 - cosmetics.threads(column, deep, rows)
        flap = np.where((z < .764) | (z > .895), 3, flap)
        flap = np.where((np.abs(z - .775) < .0042) & (np.mod(deep + column, 2) == 0), 1, flap)
        # The boots: linen over the shin, a leather foot, and straps with buckles.
        boot = 3 + (n[:, 2] > .40) - (n[:, 2] < -.35)
        boot = np.where((n[:, 1] > .5) & (np.abs(side - .048) < .0045) & (z > .110), 1, boot)
        boot = np.where(z < .100, 14 + (n[:, 2] > .45) - (n[:, 2] < -.3), boot)
        boot = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .024) & (z < .075), 12, boot)
        for strap in (.118, .205, .330):
            band = np.abs(z - strap) < .0125
            boot = np.where(band, 14 + (np.abs(z - strap) < .0045), boot)
            boot = np.where(band & (n[:, 1] > .2) & (np.abs(side - .066) < .0085), 18, boot)
        boot = np.where((z > .385) & (np.abs(n[:, 2]) < .8), 14, boot)
        thigh = 14 + (n[:, 2] > .3)
        thigh = np.where((n[:, 1] > .3) & (np.abs(side - .078) < .0090), 18, thigh)
        colour = np.select([stuff == LINING, stuff == BELT, stuff == METAL, stuff == FLAP, stuff == SHORTS, stuff == STRAP, stuff == BOOT, stuff == SOLE, stuff == POUCH],
                           [7, hide, metal, flap, 21 - (z < .826), thigh, boot, 12, bag], cloth_)
        return cosmetics.dye(cosmetics.RANGER, colour)

    return cloth.result(paint)


# Half of what is etched into her breastplate, from the middle out: a four-petalled flower on a blade, between leaves. # is cut deep, o is polished.
ROSE = """
.............
##...........
oo#..........
ooo#.##......
oo#o#oo#.....
o#ooo#oo#....
#oo#oooo#..#.
oo#.#oo#..#o#
o#.o.##..#o#.
#oo..#..#o#..
oo#.#o##o#...
o#.#ooo#.....
o#..###......
o#.#.........
o##o#........
o#oo#..#.....
o#.##.#o#....
o#...#o#.....
o#..#o#......
o#.#o#.......
o#..#........
o#...........
o#...........
#............
""".strip().splitlines()


def let_out(name, by, inside):
    """One of her own points, moved out from the polygons round it. inside: gives a spot under the skin next to another."""
    i = body.points[name]
    at, around = body.verts[i], Vector()
    for f in body.faces:
        if i in f:
            q = [body.verts[v] for v in f]
            normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
            around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
    out = at + around.normalized() * by
    return Vector((0 if at.x == 0 else max(out.x, .001), out.y, out.z))


def crimson_plate():
    """A fitted breastplate etched with a flower and a blade, over red cloth: a gorget with a ruff, layered shoulders, slashed sleeves bound with straps,
    and gauntlets. Two belts cross over a torn red tabard, with a plate hung in front and on each hip. Every plate hangs on a single bone."""
    cloth = Cloth()
    CLOTH, SLEEVE, WHITE, GLOVE, STRAP, BUCKLE, LINING, TABARD, DARK, GORGET, BREAST, BACK, PLACKART, TOP, CAP, LAME, LOWER, FOREARM, HAND, TASSET, HIPS = range(21)
    called = {i: name for name, i in body.points.items()}
    chest, letters, rivets = {"chest": 1}, "pqrstv", []
    vec = lambda rows: [[Vector(at) for at in row] for row in rows]

    # Red cloth under the steel, where her skin was.
    inside = lambda at: Vector((.145, -.045, min(at.z, 1.335))) if at.x > .118 and at.z > 1.20 else Vector((at.x * .45, -.012, at.z))
    kept = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "navel", "band", "side", "arm0", "arm1", "arm2")
    for f in body.faces:
        names = [called[v] for v in f]
        if all(name.startswith(kept) for name in names):
            for name in names:
                if "own_" + name not in cloth.points:
                    cloth.add("own_" + name, let_out(name, .003, inside), body.weights[body.points[name]])
            cloth.face(["own_" + name for name in names], CLOTH, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))

    # --- Steel: the neck, the breast, the back, and a plate round the waist that turns with her stomach.
    cloth.plate("gorget", vec((((0, .020, 1.434), (.022, .016, 1.436), (.042, -.002, 1.442), (.051, -.038, 1.449), (.045, -.078, 1.453), (.025, -.099, 1.454), (0, -.103, 1.454)),
                               ((0, .032, 1.410), (.028, .028, 1.413), (.053, .006, 1.423), (.063, -.040, 1.436), (.054, -.088, 1.440), (.030, -.113, 1.437), (0, -.119, 1.435)),
                               ((0, .064, 1.378), (.038, .062, 1.382), (.078, .036, 1.398), (.098, -.038, 1.419), (.083, -.106, 1.419), (.044, -.137, 1.407), (0, -.141, 1.401)),
                               ((0, .101, 1.338), (.046, .104, 1.344), (.096, .060, 1.376), (.124, -.038, 1.413), (.104, -.120, 1.396), (.052, -.151, 1.372), (0, -.153, 1.362)))), chest, GORGET, lambda at: Vector((0, -.040, at.z - .05)))
    cloth.plate("breast", vec((((0, .056, 1.366), (.026, .057, 1.370), (.050, .050, 1.379), (.072, .036, 1.391), (.092, .014, 1.402)),
                               ((0, .092, 1.330), (.030, .097, 1.333), (.062, .095, 1.337), (.098, .080, 1.342), (.119, .046, 1.348)),
                               ((0, .122, 1.296), (.034, .130, 1.296), (.070, .131, 1.296), (.113, .112, 1.298), (.135, .058, 1.302)),
                               ((0, .135, 1.260), (.036, .144, 1.260), (.074, .145, 1.260), (.120, .122, 1.260), (.143, .046, 1.258)),
                               ((0, .131, 1.222), (.036, .136, 1.222), (.072, .133, 1.222), (.115, .102, 1.222), (.137, .024, 1.222)),
                               ((0, .118, 1.186), (.036, .119, 1.186), (.067, .112, 1.186), (.101, .078, 1.186), (.119, .012, 1.186)),
                               ((0, .117, 1.150), (.034, .114, 1.156), (.063, .106, 1.162), (.094, .070, 1.166), (.110, .008, 1.166)))), chest, BREAST, lambda at: Vector((.02, -.040, at.z)))
    cloth.plate("back", vec((((0, -.128, 1.392), (.030, -.131, 1.396), (.058, -.126, 1.405), (.080, -.108, 1.413), (.094, -.076, 1.416)),
                             ((0, -.133, 1.345), (.034, -.138, 1.347), (.070, -.139, 1.350), (.100, -.129, 1.353), (.122, -.110, 1.352)),
                             ((0, -.133, 1.300), (.036, -.139, 1.300), (.074, -.139, 1.300), (.106, -.126, 1.298), (.127, -.102, 1.294)),
                             ((0, -.121, 1.255), (.036, -.127, 1.255), (.072, -.125, 1.255), (.106, -.104, 1.250), (.133, -.058, 1.240)),
                             ((0, -.104, 1.215), (.035, -.109, 1.215), (.068, -.104, 1.215), (.102, -.080, 1.213), (.129, -.026, 1.211)),
                             ((0, -.084, 1.172), (.033, -.088, 1.174), (.062, -.084, 1.178), (.093, -.062, 1.180), (.115, -.014, 1.182)),
                             ((0, -.079, 1.148), (.032, -.082, 1.154), (.059, -.078, 1.160), (.089, -.056, 1.164), (.109, -.012, 1.166)))), chest, BACK, lambda at: Vector((.02, -.030, at.z)))
    cloth.plate("plackart", vec((((0, .108, 1.174), (.035, .106, 1.174), (.064, .098, 1.174), (.095, .053, 1.174), (.105, -.008, 1.174), (.093, -.049, 1.174), (.054, -.073, 1.174), (0, -.064, 1.174)),
                                 ((0, .106, 1.142), (.032, .104, 1.142), (.060, .097, 1.142), (.091, .052, 1.142), (.100, -.007, 1.142), (.089, -.044, 1.142), (.052, -.068, 1.142), (0, -.059, 1.142)),
                                 ((0, .107, 1.108), (.032, .105, 1.108), (.058, .098, 1.108), (.089, .053, 1.108), (.098, -.006, 1.108), (.087, -.042, 1.108), (.051, -.063, 1.108), (0, -.057, 1.108)),
                                 ((0, .115, 1.076), (.036, .112, 1.076), (.068, .104, 1.076), (.101, .057, 1.076), (.111, -.006, 1.076), (.099, -.046, 1.076), (.058, -.071, 1.076), (0, -.062, 1.076)))), {"spine": 1}, PLACKART, lambda at: Vector((0, -.008, at.z)))
    for x, y, z in ((.040, .098, 1.352), (.088, .060, 1.386), (.108, .070, 1.352), (.120, .078, 1.296), (.124, .070, 1.250), (.098, .076, 1.176), (.060, .108, 1.172), (.108, .010, 1.090), (.060, .103, 1.092), (.050, -.140, 1.380), (.112, -.112, 1.330)):
        rivets.append((min((cloth.points[name] for name in cloth.points if name.startswith(("breast", "gorget", "back", "plackart")) and not name.endswith("_in")), key=lambda at: (at - Vector((x, y, z))).length), .0055))

    # The ruff: a band of linen standing up out of the gorget, folded all the way round.
    PLEATS = 14
    around = lambda i, wide: (lambda a: Vector((0 if i in (0, PLEATS) else math.sin(a) * wide * .92, -.040 + math.cos(a) * wide * (1.12 if math.cos(a) > 0 else 1.18), 1.440 + .010 * (1 - math.cos(a)) / 2)))(math.pi * i / PLEATS)
    for i in range(PLEATS + 1):
        fold = i % 2
        for name, wide, up, held in (("ruff0", .046, -.012, {"chest": .7, "head": .3}), ("ruff1", .052 + .009 * fold, .006, {"chest": .4, "head": .6}), ("ruff2", .055 + .019 * fold, .027 - .004 * fold, {"chest": .3, "head": .7}), ("ruff3", .038, .014, {"chest": .3, "head": .7})):
            cloth.add(f"{name}_{i}", around(i, wide) + Vector((0, 0, up)), held)
    for i in range(PLEATS):
        middle = Vector((0, -.040, 1.44))
        for a, b, spot_ in (("ruff0", "ruff1", middle), ("ruff1", "ruff2", middle), ("ruff2", "ruff3", middle - Vector((0, 0, .5)))):
            cloth.face(f"{a}_{i} {a}_{i + 1} {b}_{i + 1} {b}_{i}", WHITE, spot_)

    # --- The arms. Shoulders first: four plates that slide over each other, from the collarbone down.
    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, and how far to the front and back."""
        result = []
        for middle, out, far, wide in sections:
            out = Vector((out[0], 0, out[1])).normalized()
            row = []
            for degrees in (-94, -64, -32, 0, 32, 64, 94):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far + (.004 if degrees == 0 else 0)) - Vector((0, s * size * wide, 0)))
            result.append(row)
        return result

    under = lambda at: Vector((.142, -.043, 1.315))
    cloth.plate("top", arcs(((.098, -.043, 1.362), (.12, 1), .064, .078), ((.128, -.043, 1.354), (.45, 1), .082, .090), ((.142, -.043, 1.342), (1, 1), .088, .094)), {"clavicle": 1}, TOP, under, lining=LINING)
    cloth.plate("cap", arcs(((.138, -.043, 1.344), (.75, 1), .080, .086), ((.146, -.043, 1.334), (1, .60), .080, .089), ((.151, -.044, 1.318), (1, .26), .077, .087)), {"shoulder": 1}, CAP, under, lining=LINING)
    cloth.plate("lame", arcs(((.150, -.044, 1.324), (1, .34), .067, .079), ((.154, -.045, 1.298), (1, .30), .069, .079), ((.156, -.045, 1.276), (1, .30), .070, .079)), {"upper_arm": 1}, LAME, lambda at: Vector((.150, -.045, at.z)), lining=LINING)
    cloth.plate("lower", arcs(((.155, -.045, 1.286), (1, .30), .061, .072), ((.158, -.046, 1.258), (1, .31), .063, .072), ((.161, -.046, 1.226), (1, .33), .068, .075)), {"upper_arm": 1}, LOWER, lambda at: Vector((.152, -.046, at.z)), lining=LINING)
    for title in ("top1_", "cap1_", "lame1_", "lower1_"):
        rivets += [(cloth.points[f"{title}{c}"], .006) for c in (1, 5)]

    core = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None):
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * by * (1 if by < .016 else .70 + .38 * way.x), weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            for a, b in zip(letters, letters[1:] + letters[:1]):
                cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, (core[high] + core[low]) / 2)

    ring("red0", "arm2", .006)
    ring("red1", "arm3", .024)
    ring("red2", "arm3", .028, "arm4", .42)
    ring("tie0", "arm3", .012, "arm4", .78)
    ring("white0", "arm4", .027, "arm5", .12)
    ring("tie1", "arm4", .014, "arm5", .72)
    ring("white1", "arm5", .029, "arm6", .10, body.FORE)
    ring("tie2", "arm5", .013, "arm6", .30, body.FORE)
    ring("white2", "arm5", .024, "arm6", .44, body.FORE)
    ring("white3", "arm5", .008, "arm6", .62, body.FORE)
    sleeve(["red0", "red1", "red2", "tie0"], SLEEVE)
    sleeve(["tie0", "white0", "tie1", "white1", "tie2", "white2", "white3"], WHITE)
    bands = [core[name].z for name in ("tie0", "tie1", "tie2")]

    # Gloves, and the gauntlets over them.
    title = lambda name: name.split("_")[0].rstrip("0123456789") if "_" in name else "hand"
    hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
    middles = {}
    for f in hand:
        for v in f:
            middles.setdefault(title(called[v]), set()).add(v)
    middles = {name: sum((body.verts[v] for v in own), Vector()) / len(own) for name, own in middles.items()}
    for f in hand:
        own = title(called[f[0]])
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                cloth.add("glove_" + called[v], let_out(called[v], .002 if "_" in called[v] else .004, lambda at: middles[own]), body.weights[v])
        cloth.face(["glove_" + called[v] for v in f], GLOVE, middles[own])

    def tube(source, towards, *rows):
        """Rings round the arm, each a fraction of the way between two of its own, let out."""
        result = []
        for t, by in rows:
            at = [body.verts[body.points[source + k]].lerp(body.verts[body.points[towards + k]], t) for k in letters]
            middle = sum(at, Vector()) / 6
            result.append([p + (p - middle).normalized() * by for p in at])
        return result

    def along(rows):
        """The middle of the arm next to a spot."""
        a, b = (sum(row, Vector()) / len(row) for row in (rows[0], rows[-1]))
        return lambda at: a + (b - a) * max(0, min(1, (at - a).dot(b - a) / (b - a).length_squared))

    for name, of, weight, rows in (("forearm", FOREARM, body.FORE, tube("arm5", "arm6", (.47, .030), (.58, .019), (.78, .013), (.97, .014))),
                                   ("hand", HAND, {"hand": 1}, tube("arm6", "palm", (-.18, .021), (.10, .011), (.42, .007), (.76, .007)))):
        cloth.plate(name, rows, weight, of, along(rows), closed=True, lip=.008)
        rivets += [(cloth.points[f"{name}1_{c}"], .005) for c in (1, 3)]
    cloth.mirror()

    # --- The tabard: gathered under the belts, and torn into long points below the hips.
    COLUMNS = 30
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh"} for v in f)]
    count = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])

    def spot(column, z, out):
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .895)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.0 else (high, high - .02)))
        return Vector((0, -.004, z)) + way * (near + out + float(np.interp(max(0, .935 - z), (0, .10, .30, .60), (0, .012, .034, .056))))

    JOINTS = (.920, .740, .560, .380)

    def weight(column, z):
        spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
        if z > .935:
            return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}
        loose = float(np.interp(z, (.880, .935), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):
            past = float(np.interp(z, (JOINTS[k] - .045, JOINTS[k] + .045), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        at = column / 3 % 10
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate(parts):
                if share * part * loose > .001:
                    held[f"skirtsteel{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):  # Not plain skirt0 and so on: a skirt of hers may be under it.
        cloth.strip(f"skirtsteel{c}", [spot(c * 3, z, .018) for z in JOINTS])
    waist = ((1.086, .007), (1.045, .013), (1.000, .017), (.955, .019), (.915, .020))
    for i, (z, out) in enumerate(waist):
        for c in range(COLUMNS):
            cloth.add(f"waist{i}_{c}", spot(c, z, out + (.5 - c % 2) * (.005 if i in (2, 3) else .003)), weight(c, z))
    for i in range(4):
        for c in range(COLUMNS):
            d = (c + 1) % COLUMNS
            cloth.face(f"waist{i}_{c} waist{i}_{d} waist{i + 1}_{d} waist{i + 1}_{c}", TABARD, (0, -.004, waist[i + 1][0]))
    # Each strip: from where to where, how low it hangs, and to which side its point leans.
    STRIPS = ((.2, 2.5, .435, .8), (2.4, 4.7, .67, .2), (4.6, 7.2, .325, .75), (7.1, 9.6, .50, .3), (9.5, 12.1, .385, .7), (12.0, 14.6, .47, .25), (14.5, 17.1, .36, .6),
              (17.0, 19.6, .49, .8), (19.5, 21.9, .40, .3), (21.8, 24.1, .55, .7), (24.0, 26.3, .47, .25), (26.2, 28.1, .70, .75), (28.0, 29.8, .60, .3))
    for s, (start, end, low, lean) in enumerate(STRIPS):
        top = max(low + .13, .76)
        rows = [(.922, 0), (.875, 0), (top, .05), (top + (low - top) * .40, .16), (low + .050, .36), (low, .96)]
        for i, (z, narrow) in enumerate(rows):
            for k in range(3):
                a, b = start + (end - start) * narrow * lean, end - (end - start) * narrow * (1 - lean)
                c = a + (b - a) * k / 2
                at = spot(c, z, .020 + (.004 if s % 2 else 0) + (.005 if k == 1 else 0))
                sway = float(np.interp(z, (.33, .80), (.012, 0)))
                cloth.add(f"strip{s}_{i}_{k}", at, weight(c, z), sway)
                cloth.add(f"strip{s}_{i}_{k}_in", at + (Vector((0, -.004, z)) - at).normalized() * .004, weight(c, z), sway)
        for i in range(5):
            for k in range(2):
                quad = [f"strip{s}_{i}_{k}", f"strip{s}_{i}_{k + 1}", f"strip{s}_{i + 1}_{k + 1}", f"strip{s}_{i + 1}_{k}"]
                middle = (0, -.004, sum(cloth.points[name].z for name in quad) / 4)
                cloth.face(quad, TABARD, middle)
                cloth.face([name + "_in" for name in quad], LINING, middle, True)
            for k, by in ((0, 1), (2, 1)):
                cloth.face([f"strip{s}_{i}_{k}", f"strip{s}_{i + 1}_{k}", f"strip{s}_{i + 1}_{k}_in", f"strip{s}_{i}_{k}_in"], TABARD, cloth.points[f"strip{s}_{i}_{by}"])
    # Black cloth behind, as ragged, under the red.
    for i, z in enumerate((.918, .80, .64, .48, None)):
        for c in range(8, 23):
            low = .37 + .045 * (c % 2) + .025 * math.sin(c * 2.1) if z is None else z
            at = spot(c, low, .007)
            cloth.add(f"dark{i}_{c}", at, weight(c, low), .008 if z is None else 0)
            cloth.add(f"dark{i}_{c}_in", at + (Vector((0, -.004, low)) - at).normalized() * .004, weight(c, low), .008 if z is None else 0)
    for i in range(4):
        for c in range(8, 22):
            quad = [f"dark{i}_{c}", f"dark{i}_{c + 1}", f"dark{i + 1}_{c + 1}", f"dark{i + 1}_{c}"]
            cloth.face(quad, DARK, (0, -.004, .6))
            cloth.face([name + "_in" for name in quad], DARK, (0, -.004, .6), True)

    # The belts cross in front and behind.
    centre = lambda belt, c: (1.050 + .015 * math.sin(math.radians(c * 12)), 1.058 - .015 * math.sin(math.radians(c * 12)))[belt]
    for belt, out in enumerate((.020, .026)):
        for name, by, more in (("a", .0165, -.008), ("b", .0150, .003), ("c", -.0150, .003), ("d", -.0165, -.008)):
            for c in range(COLUMNS):
                z = centre(belt, c) + by
                cloth.add(f"belt{belt}{name}_{c}", spot(c, z, out + more), weight(c, centre(belt, c)))
        for a, b in ("ab", "bc", "cd"):
            for c in range(COLUMNS):
                d = (c + 1) % COLUMNS
                cloth.face(f"belt{belt}{a}_{c} belt{belt}{a}_{d} belt{belt}{b}_{d} belt{belt}{b}_{c}", STRAP, (0, -.004, centre(belt, c) + (0 if a == "b" else -.1 if a == "a" else .1)))
        c = (1.9, 28.0)[belt]
        z = centre(belt, c)
        middle = spot(c, z, out + .003)
        facing = Vector((middle.x, middle.y + .004, 0)).normalized()
        aside = Vector((facing.y, -facing.x, 0))
        for name, wide, tall, up in (("rim", .022, .021, .007), ("hole", .013, .012, .007), ("side", .022, .021, -.006)):
            for k, (u, v) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
                cloth.add(f"buckle{belt}{name}{k}", middle + facing * up + aside * u * wide + Vector((0, 0, v * tall)), weight(c, z))
        for k in range(4):
            m = (k + 1) % 4
            cloth.face(f"buckle{belt}rim{k} buckle{belt}rim{m} buckle{belt}hole{m} buckle{belt}hole{k}", BUCKLE, middle - facing * .1)
            cloth.face(f"buckle{belt}rim{k} buckle{belt}rim{m} buckle{belt}side{m} buckle{belt}side{k}", BUCKLE, middle)

    # Plates that hang from the belts, each with the cloth under it: a shield in front, and a scalloped one on either hip.
    rows = []
    for z, wide in ((1.022, .026), (.990, .046), (.945, .054), (.900, .042), (.866, .020), (.846, .0012)):
        middle = spot(0, z, .036)
        rows.append([Vector((wide * k / 3, middle.y + .006 * (1 - abs(k) / 3) - .030 * (wide * k / 3 / .054)**2, z)) for k in range(-3, 4)])
    cloth.plate("tasset", rows, {"skirtsteel0_0": 1}, TASSET, lambda at: Vector((0, -.05, at.z)), lining=LINING)
    rivets.append((rows[1][3], .0075))
    for way, bone in ((1, "skirtsteel2_0"), (-1, "skirtsteel8_0")):
        rows = []
        for i, (z, wide) in enumerate(((1.012, 1.5), (.975, 2.15), (.930, 2.35), (.888, 2.0), (.862, 1.7))):
            row = []
            for k in range(-3, 4):
                low = z - (.018 * (1 - abs(k) / 3) + .012 * (k % 2 == 0) if i == 4 else .006 * (1 - abs(k) / 3) if i == 3 else 0)
                at = spot((6 + wide * k / 3) * way, low, .036)
                row.append(at)
            rows.append(row)
        cloth.plate("hip" + ("r" if way > 0 else "l"), rows, {bone: 1}, HIPS, lambda at: Vector((0, -.004, at.z)), lining=LINING)
        if way > 0:
            rivets += [(rows[1][1], .006), (rows[1][5], .006)]
    edges = {of: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in own] for of, own in cloth.edges.items()}
    drawn = np.array([list(line) for line in ROSE])
    sown = []  # Where the crosses are, and which way the cloth runs there.
    for i, z in enumerate((.985, .895, .805, .715, .625, .535)):
        for k in range(10):
            c = 1.2 + k * 3 + 1.5 * (i % 2)
            at = spot(c, z, .020)
            sown.append((at, Vector((at.y + .004, -at.x, 0)).normalized()))
    dye = cosmetics.dye

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, np.floor(p[:, 0] * cosmetics.DENSITY + .5)), np.where(face == 2, deep, rows)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        long = chance(column + deep, 1)
        # The tabard, sown with little white crosses, frayed and darker towards the ends.
        ridge = np.abs(np.mod(round_, 2) - 1)
        tone = 3 + (ridge < .20) - (ridge > .82) - cosmetics.threads(column, deep, rows)
        tone = np.where((z > .97) & (chance(np.floor(round_ * 2), 9) > .5), tone - 1, tone)
        tone = np.where((z < .60) & (chance(np.floor(round_ * 3), np.floor(z * 14)) > .72), tone - 1, tone)
        result = dye(cosmetics.CRIMSON, np.maximum(tone, 1))
        cross = np.zeros(len(p), bool)
        for at, along_ in sown:
            x, y = np.abs((p[:, 0] - at.x) * along_.x + (forward - at.y) * along_.y), np.abs(z - at.z)
            close = np.abs((p[:, 0] - at.x) * along_.y - (forward - at.y) * along_.x) < .030
            cross |= close & ((x < .0062) & (y < .0200) | (y < .0062) & (x < .0200))
        result = np.where((cross & (stuff == TABARD))[:, None], dye(cosmetics.CRIMSON_LINEN, 3 - (ridge > .82)), result)
        # The sleeves: the same red, slashed and cut in points over the white.
        tone = 3 + shade - (long > .72)
        x, y = np.mod(deep + 40, 9) - 4, np.mod(rows, 10) - 5
        cross = (np.abs(x) + np.abs(y) <= 2) & ((x == 0) | (y == 0))
        cut = z < bands[0] + .010 + .007 * np.abs(np.mod(column + deep, 6) - 3)
        red = np.where((cross & (z > bands[0] + .035))[:, None], dye(cosmetics.CRIMSON_LINEN, 3 + shade), dye(cosmetics.CRIMSON, np.clip(tone, 0, 5)))
        linen = 3 + shade - (long > .60) * (np.min([np.abs(z - band) for band in bands], axis=0) < .020) * 2 - (long > .88)
        linen = np.where((z > 1.40) & (side < .10), 4 - 2 * (n[:, 2] < -.2) - (np.mod(column + deep, 3) == 0), linen)  # The ruff.
        linen = dye(cosmetics.CRIMSON_LINEN, np.clip(linen, 0, 4))
        red = np.where(cut[:, None], linen, red)
        result = np.where((stuff == SLEEVE)[:, None], red, result)
        result = np.where((stuff == WHITE)[:, None], linen, result)
        for band in bands:  # Straps round them, with a buckle outside.
            on = ((stuff == SLEEVE) | (stuff == WHITE)) & (np.abs(z - band - (side - .165) * .10) < .0085) & (z < 1.3)
            result = np.where(on[:, None], dye(cosmetics.KNIGHT_LEATHER, 2 + (np.abs(z - band - (side - .165) * .10) < .0040)), result)
            result = np.where((on & (np.abs(forward + .045) < .0085) & (n[:, 0] * np.sign(p[:, 0]) > .4))[:, None], dye(cosmetics.BRASS, np.full(len(p), 2)), result)
        result = np.where((stuff == CLOTH)[:, None], dye(cosmetics.CRIMSON, 2 + shade), result)
        out = n[:, 0] * np.sign(p[:, 0])
        result = np.where((stuff == GLOVE)[:, None], dye(cosmetics.GAMBESON_DARK, 2 + (out > .3)), result)
        scaled = (stuff == GLOVE) & (out > .25) & (z < .812)
        result = np.where(scaled[:, None], dye(cosmetics.KNIGHT_STEEL, np.where(np.mod(rows, 4) == 0, 1, np.where(np.mod(rows, 4) == 3, 4, 3))), result)
        result = np.where((stuff == LINING)[:, None], dye(cosmetics.CRIMSON, (z < .96) * 1), result)
        result = np.where((stuff == DARK)[:, None], dye(cosmetics.GAMBESON_DARK, 1 + (ridge < .25) + (n[:, 2] > .4)), result)
        # The belts: stitched along both edges, with holes.
        slope = .015 * np.sin(np.radians(round_ * 12))
        level = np.minimum(np.abs(z - 1.050 - slope), np.abs(z - 1.058 + slope))
        tone = np.where(level > .0125, 1, np.where((level > .007) & (np.mod(np.floor(round_ * 7), 4) == 0), 4, 2 + (level < .0040)))
        tone = np.where((level < .0040) & (np.mod(np.floor(round_ * 7), 14) == 0), 0, tone)
        result = np.where((stuff == STRAP)[:, None], dye(cosmetics.KNIGHT_LEATHER, tone), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(cosmetics.KNIGHT_STEEL, 4 + (n[:, 2] > .5) - 2 * (np.abs(n[:, 1]) < .5)), result)

        # Steel, etched.
        for own in (GORGET, BREAST, BACK, PLACKART, TOP, CAP, LAME, LOWER, FOREARM, HAND, TASSET, HIPS):
            result = np.where((stuff == own)[:, None], cosmetics.steel(p, n, own, edges, rivets, (u, v), own in (BACK, TOP, LOWER, FOREARM, TASSET, HIPS)), result)
        etch = lambda where, tones: np.where(where[:, None], dye(cosmetics.KNIGHT_STEEL, np.broadcast_to(tones, len(p))), result)
        across, down = column.astype(int), (171 - rows).astype(int)
        there = (stuff == BREAST) & (n[:, 1] > .2) & (across < drawn.shape[1]) & (down >= 0) & (down < drawn.shape[0])
        mark = np.where(there, drawn[np.clip(down, 0, drawn.shape[0] - 1), np.clip(across, 0, drawn.shape[1] - 1)], ".")
        result = etch(mark == "#", 0)
        result = etch(mark == "o", 5)
        # Two lines that follow the breast round to the side, and a ridge down the back.
        sweep = np.interp(side, (.050, .085, .120, .138), (1.196, 1.204, 1.226, 1.246))
        result = etch((stuff == BREAST) & (side > .052) & (np.abs(z - sweep) < .0042), 1)
        result = etch((stuff == BREAST) & (side > .052) & (np.abs(z - sweep - .009) < .0042), 4)
        result = etch((stuff == BACK) & (side < .0045), 4)
        result = etch((stuff == BACK) & (np.abs(side - np.interp(z, (1.15, 1.25, 1.38), (.022, .062, .030))) < .0042), 1)
        result = etch((stuff == PLACKART) & (np.mod(round_, 3) < .22) & (z < 1.150), 1)
        # A cross in a ring on every shoulder, and on the shield in front.
        for own, y0, z0 in ((CAP, -.043, 1.374), (LOWER, -.046, 1.258)):
            x, y = np.round((forward - y0) * cosmetics.DENSITY), np.round((z - z0) * cosmetics.DENSITY)
            on = (stuff == own) & (out > .3)
            result = etch(on & (np.abs(np.hypot(x, y) - 4) < .5), 1)
            result = etch(on & (np.minimum(np.abs(x), np.abs(y)) < .5) & (np.hypot(x, y) < 3.2), 0)
        x, y = column, np.round((z - .945) * cosmetics.DENSITY)
        on = stuff == TASSET
        result = etch(on & (np.minimum(np.abs(x), np.abs(y)) < .5) & (np.abs(x) + np.abs(y) < 4.5), 0)
        result = etch(on & ((x == 2) & (np.abs(y) == 2) | (x == 1) & (np.abs(y) == 4) | (x == 4) & (np.abs(y) == 1)), 0)
        result = etch(on & (x < .5) & (y < -5) & (y > -10), 0)
        result = etch(on & (x == np.round(-(y + 6) * .6 + 1)) & (y <= -5) & (y > -10), 5)
        flute = np.abs(np.mod(round_, 30) - 15)
        result = etch((stuff == HIPS) & (np.abs(np.mod(flute * 1.4, 1) - .5) < .10) & (z < .965) & (z > .888), 1)
        return result

    return cloth.result(paint)


def crimson_greaves():
    """Dark breeches under steel from the thighs to the toes: two plates on each thigh, a cop with a fan on the knee, greaves with a ridge, and pointed shoes
    of overlapping plates. Every plate hangs on a single bone."""
    cloth = Cloth()
    PANTS, LINING, CUISSE, SECOND, UPPER, KNEE, FAN, SHINS, GREAVE = range(9)
    SHOE = 9  # And up: one kind for each plate of the shoe.
    called, rivets = {i: name for name, i in body.points.items()}, []
    heights = (0, .155, .400, .506, .680, .850)
    leg = lambda z: Vector((float(np.interp(z, heights, (.045, .043, .050, .044, .060, .080))), float(np.interp(z, heights, (.020, -.024, -.042, -.012, 0, 0))), z))
    inside = lambda at: leg(at.z) if at.z < .865 else Vector((at.x * .45, -.004, at.z))
    for f in body.faces:
        names, z = [called[v] for v in f], [body.verts[v].z for v in f]
        if max(z) > 1.0 or max(z) < .09 or any(name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for name in names):
            continue
        for name in names:
            if "own_" + name not in cloth.points:
                cloth.add("own_" + name, let_out(name, .004 if body.verts[body.points[name]].z < .90 else .012 if body.verts[body.points[name]].y < -.05 else .008, inside), body.weights[body.points[name]])
        cloth.face(["own_" + name for name in names], PANTS, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))

    def wrap(z, wide, deep, spread, bulge=0.0, dip=.010, count=9):
        """An arc round the front of the leg. bulge: how far its middle sticks out, in a ridge."""
        row, middle = [], leg(z)
        for i in range(count):
            t = i / (count - 1) * 2 - 1
            a, more = math.radians(90 - t * spread), bulge * (1 - abs(t))**1.2
            row.append(Vector((max(.003, middle.x + math.cos(a) * (wide + more * .4)), middle.y + math.sin(a) * (deep + more), z - dip * abs(t))))
        return row

    middle = lambda at: leg(at.z)
    # The thighs. The top one rises to the outside, clear of her hip as it bends.
    high = wrap(.790, .084, .089, 112, .002, 0)
    high = [at + Vector((0, 0, .018 * (i / 8) - .010 * (1 - i / 8))) for i, at in enumerate(high)]
    cloth.plate("cuisse", [high, wrap(.745, .080, .086, 116, .004, 0), wrap(.695, .073, .080, 118, .006, 0), wrap(.645, .067, .073, 118, .007, .004)], {"thigh": 1}, CUISSE, middle, lining=LINING)
    cloth.plate("second", [wrap(.660, .064, .070, 116, .005, .004), wrap(.625, .061, .066, 116, .006, .004), wrap(.585, .056, .061, 114, .007, .006)], {"thigh": 1}, SECOND, middle, lining=LINING)
    cloth.plate("upper", [wrap(.600, .053, .058, 100, .006), wrap(.572, .054, .059, 104, .008), wrap(.545, .055, .061, 104, .010)], {"thigh": 1}, UPPER, middle, lining=LINING)
    cloth.plate("knee", [wrap(.558, .056, .062, 106, .010), wrap(.532, .058, .064, 110, .018), wrap(.508, .058, .065, 110, .024), wrap(.484, .057, .063, 108, .017), wrap(.462, .055, .060, 104, .008)], {"knee": 1}, KNEE, middle, lining=LINING)
    cloth.plate("shins", [wrap(.474, .054, .059, 100, .007), wrap(.450, .056, .061, 100, .008), wrap(.424, .058, .063, 98, .008)], {"shin": 1}, SHINS, middle, lining=LINING)
    hub = Vector((.106, -.014, .508))
    fan = []
    for wide, tall, out in ((.036, .042, .001), (.030, .036, .006), (.012, .014, .010), (.0005, .0008, .012)):
        fan.append([hub + Vector((out - 6 * (math.sin(math.radians(k * 36)) * wide)**2, math.sin(math.radians(k * 36)) * wide * (1.15 if 5 < k < 10 else 1), math.cos(math.radians(k * 36)) * tall)) for k in range(10)])
    cloth.plate("fan", fan, {"knee": 1}, FAN, lambda at: Vector((.044, -.014, .508)), closed=True, lip=.008, rims=(0,))
    rivets += [(hub + Vector((.012, 0, 0)), .007)] + [(cloth.points[f"{name}{c}"], .005) for name in ("cuisse1_", "second1_", "upper1_", "shins1_") for c in (1, 7)]

    # Greaves: closed round the shin, shaped like the calf, with a ridge down the front and flared over the foot.
    rows = []
    for z, x, y, wide, deep in ((.442, .050, -.026, .055, .060), (.415, .051, -.033, .055, .061), (.370, .052, -.044, .055, .062), (.300, .050, -.045, .049, .057), (.230, .047, -.038, .041, .049), (.170, .045, -.028, .035, .042), (.132, .045, -.023, .037, .046), (.106, .045, -.019, .043, .056)):
        rows.append([Vector((max(.003, x + math.cos(math.radians(k * 30)) * wide), y + math.sin(math.radians(k * 30)) * (deep + (.008 if k == 3 else 0)), z)) for k in range(12)])
    cloth.plate("greave", rows, {"shin": 1}, GREAVE, middle, closed=True, lip=.008)

    # The shoes: a heel, and plates that lap over each other down to a point.
    shape = ((-.090, .046, .020, .058), (-.076, .046, .035, .092), (-.030, .046, .041, .101), (.015, .046, .042, .101), (.048, .047, .043, .088), (.078, .047, .043, .067), (.108, .048, .042, .055), (.136, .049, .037, .045), (.162, .050, .028, .035), (.188, .051, .015, .026), (.208, .052, .002, .017))
    at_ = lambda y: [float(np.interp(y, [r[0] for r in shape], [r[k] for r in shape])) for k in (1, 2, 3)]

    def section(y, out=0.0):
        """Over the foot from the inside to the outside, with a ridge along the top."""
        x, wide, tall = at_(y)
        row = []
        for degrees in (180, 150, 118, 90, 62, 30, 0):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            row.append(Vector((max(.002, x + c * (wide + out)), y, max(s, 0)**.8 * (tall + out) + (.004 if degrees == 90 else 0))))
        return row

    joints = (-.090, .030, .060, .088, .115, .142, .208)
    for number, (start, end) in enumerate(zip(joints, joints[1:])):
        lap = .008 if number else 0
        inner = [r[0] for r in shape if start + .008 < r[0] < end - .008]
        out = max(.0045 - .0009 * number, 0)
        cloth.plate(f"shoe{number}", [section(y, out) for y in (start - lap, *inner, end + (.003 if number < 5 else 0))], body.FOOT, SHOE + number, lambda at: Vector((at_(at.y)[0], at.y, .01)), lip=.004)
    bottom = [(at_(r[0])[0], r[0], at_(r[0])[1] + .003) for r in shape]
    for i, (x, y, wide) in enumerate(bottom):
        for name, z in (("sole", -.004), ("welt", .010)):
            cloth.add(f"{name}{i}a", (max(.001, x - wide), y, z), body.FOOT)
            cloth.add(f"{name}{i}b", (x + wide, y, z), body.FOOT)
    for i in range(len(bottom) - 1):
        x, y, _ = bottom[i]
        cloth.face(f"sole{i}a sole{i}b sole{i + 1}b sole{i + 1}a", LINING, (x, y, 1))
        cloth.face(f"welt{i}a welt{i}b welt{i + 1}b welt{i + 1}a", LINING, (x, y, -1))
        for k in "ab":
            cloth.face(f"sole{i}{k} sole{i + 1}{k} welt{i + 1}{k} welt{i}{k}", LINING, (x, y + .008, .003))
    cloth.face("sole0a sole0b welt0b welt0a", LINING, (.046, 0, .003))
    cloth.face([f"shoe00_{c}" for c in range(7)], SHOE, (.046, 0, .04))
    cloth.mirror()
    edges = cloth.edges
    dye = cosmetics.dye

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, rows)
        front, outside = n[:, 1] > .35, np.where(p[:, 0] < 0, -1, 1) * n[:, 0] > .6
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        middle_ = np.interp(z, heights, (.045, .043, .050, .044, .060, .080))
        # The breeches: quilted lengthwise, with a belt at the waist. Only painted, because the tops leave no room for more.
        tone = 2 + shade - (np.mod(u, 5) == 0) - cosmetics.threads(column, deep, rows)
        up = np.floor((z - .9605) * cosmetics.DENSITY)
        result = dye(cosmetics.GAMBESON_DARK, np.where(up == 0, 0, np.maximum(tone, 0)))
        loop = (up >= 1) & (np.abs(np.abs(np.degrees(np.arctan2(side, forward + .004)) - 90) - 48) < 4)
        strap = np.select([up == 1, up >= 4], [1, 3], 2) - ((up > 1) & (np.mod(column * 3 + deep * 5, 11) == 0))
        result = np.where((up >= 1)[:, None], dye(cosmetics.KNIGHT_LEATHER, strap), result)
        result = np.where(loop[:, None], dye(cosmetics.GAMBESON_DARK, np.full(len(p), 2)), result)
        buckle = (up >= 1) & (n[:, 1] > 0) & (column <= 3)
        frame = (column >= 2) | (up == 1) | (up >= 4)
        result = np.where((buckle & frame)[:, None], dye(cosmetics.KNIGHT_STEEL, 3 + (up >= 4)), result)
        result = np.where((stuff == LINING)[:, None], dye(cosmetics.GAMBESON_DARK, np.zeros(len(p))), result)
        for own in (CUISSE, SECOND, UPPER, KNEE, FAN, SHINS, GREAVE, *range(SHOE, SHOE + 6)):
            plate = cosmetics.steel(p, n, own, edges, rivets, (u, v), own in (CUISSE, GREAVE))
            etch = lambda where, tone: np.where(where[:, None], dye(cosmetics.KNIGHT_STEEL, np.full(len(p), tone)), plate)
            if own < SHOE and own != FAN:  # Light along the ridge.
                plate = etch(front & (np.abs(side - middle_) < .0042) & (n[:, 2] > -.5), 4)
            if own == CUISSE:  # A long leaf on either side of it.
                leaf = np.interp(z, (.655, .690, .730, .765), (.002, .016, .020, .002))
                plate = etch(front & (z > .655) & (z < .765) & (np.abs(np.abs(side - middle_) - leaf) < .0040), 1)
            if own == KNEE:  # A cross, cut deep, with a point between its arms.
                x, y = np.abs(np.round((side - .044) * cosmetics.DENSITY)), np.round((z - .510) * cosmetics.DENSITY)
                plate = etch(front & (np.minimum(x, np.abs(y)) < .5) & (x + np.abs(y) < 5.5), 0)
                plate = etch(front & (x == 2) & (np.abs(y) == 2), 5)
                plate = etch(front & ((x == 1) & (np.abs(y) == 4) | (x == 4) & (np.abs(y) == 1)), 0)
            if own == FAN:
                turn = np.degrees(np.arctan2(forward + .014, z - .508))
                plate = etch((np.abs(np.mod(turn, 36) - 18) < 3.5) & (np.hypot(forward + .014, z - .508) > .014) & (np.hypot(forward + .014, z - .508) < .032), 1)
            if own == GREAVE:  # The hinge outside, and two lines under the knee.
                plate = etch(outside & (deep == -5) & (z > .17) & (z < .36), 0)
                leaf = np.interp(z, (.180, .235, .300, .360), (.002, .013, .019, .002))
                plate = etch(front & (z > .180) & (z < .360) & (np.abs(np.abs(side - middle_) - leaf) < .0040), 1)
                plate = etch((np.abs(z - .398) < .0042) | (np.abs(z - .148) < .0042), 1)
            if own >= SHOE:
                plate = etch((np.abs(side - np.interp(forward, [r[0] for r in shape], [r[1] for r in shape])) < .004) & (n[:, 2] > .3), 4)
            result = np.where((stuff == own)[:, None], plate, result)
        return result

    return cloth.result(paint)


# The azure knight is painted at twice the usual detail: see FINE.
def azure_pixels(p):
    """Which pixel of its finer texture each spot is in, from the middle out, forward and up."""
    return [np.floor(v * 2 * cosmetics.DENSITY + .5).astype(int) for v in (np.abs(p[:, 0]), p[:, 1], p[:, 2])]


def azure_lily(u, v, size):
    """Her emblem, a plain lily: a broad leaf between two that droop outwards, a band, and a short foot. Its middle is the band."""
    u, v = np.abs(u) / size, v / size
    mark = u < np.interp(v, (.02, .10, .50, 1.10), (0, .12, .25, 0))
    mark |= (np.abs(v) < .09) & (u < .34)
    mark |= u < np.interp(v, (-.62, -.60, -.16, -.10), (0, .24, .08, 0))
    at = np.stack([u, v], 1)
    for a, b, wide in (((.16, .16), (.42, .50), .10), ((.42, .50), (.60, .26), .10)):
        a, b = np.array(a), np.array(b)
        t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
        mark |= np.linalg.norm(at - a - t[:, None] * (b - a), axis=1) < wide
    return mark


def azure_steel(p, n, edges, trim=.009):
    """Tones for her plates: a bright rim, a darker border let in behind it, a fine line, and brushed steel with flat shades."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    column, deep, rows = azure_pixels(p)
    far = cosmetics.plate_edge(q, edges)
    chance = np.modf(np.abs(np.sin((column + deep) * 12.9898 + np.floor(rows / 7) * 78.233) * 43758.5453))[0]
    light = n[:, 2] * .9 + n[:, 1] * .25 + np.abs(n[:, 0]) * .1
    tone = np.select([light > .62, light > .02, light > -.45], [4, 3, 2], 1)
    tone = np.where(chance > .94, tone - 1, np.where(chance < .012, tone + 1, tone))
    tone = np.where(far < trim + .0085, np.minimum(tone + 1, 5), tone)
    tone = np.where(far < trim + .0045, 0, tone)
    tone = np.where(far < trim, 1 + (light > .3), tone)
    return np.where(far < .0042, 5 - (light < -.2), tone), far


def azure_figure(parts):
    """Her own skin where it moves with these bones, to lay things on."""
    chosen = [f for f in body.faces if all(set(body.weights[v]) & set(parts) for v in f)]
    count = len(female.verts)
    return BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts], chosen + [tuple(v + count for v in reversed(f)) for f in chosen])


def azure_plate():
    """A rare knight's top in blue, white and steel: a fitted breastplate cut low over the breasts, that ends high on her waist, a wing collar with a
    brooch over a pleated bib, heavy shoulders over puffed sleeves, gauntlets with frills, and three overlapping tails from the waist: blue on both sides over a
    white one in the middle. Every plate hangs on a single bone."""
    cloth = Cloth()
    BLUE, WHITE, SLEEVE, INNER, GLOVE, FRILL, GEM, TAIL, TAIL_IN, TRAIN, TRAIN_IN, LINING, BREAST, BACK, WAIST, FAULD, DROP, TOP, CAP, FIN, LAME, COUTER, DISC, FOREARM, HAND, BROOCH, BARE = range(27)
    PLATES = (BREAST, BACK, WAIST, FAULD, DROP, TOP, CAP, FIN, LAME, COUTER, DISC, FOREARM, HAND, BROOCH)
    called = {i: name for name, i in body.points.items()}
    chest, letters = {"chest": 1}, "pqrstv"
    vec = lambda rows: [[Vector(at) for at in row] for row in rows]
    skin, held = lambda name: body.verts[body.points[name]], lambda name: body.weights[body.points[name]]
    hips, trunk = azure_figure(("hips", "spine", "thigh", "chest", "clavicle")), azure_figure(("chest", "spine", "clavicle"))

    # Cloth under the steel, where her skin was: white on the arms, blue elsewhere. Her upper chest is bare.
    inside = lambda at: Vector((.145, -.045, min(at.z, 1.335))) if at.x > .118 and at.z > 1.20 else Vector((at.x * .45, -.012, at.z))
    kept = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "navel", "band", "side", "arm0", "arm1", "arm2")
    bare = ("bust", "sternum", "pec0", "clav0", "clav1", "base0", "base1")
    for f in body.faces:
        names = [called[v] for v in f]
        if all(name.startswith(kept) for name in names):
            own = "bare_" if all(name.startswith(bare) for name in names) else "own_"  # Her own skin again, over whatever undergarment is painted there.
            for name in names:
                if own + name not in cloth.points:
                    cloth.add(own + name, let_out(name, .0015 if own == "bare_" else .011 if name in ("base1", "base2", "clav1", "clav2") else .007 if skin(name).z > 1.34 or name.startswith("arm") else .0005 if name.startswith(("rib", "waist", "navel", "band", "side")) else .003, inside), held(name))
            cloth.face([own + name for name in names], BARE if own == "bare_" else BLUE, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))

    def on_chest(x, z, out):
        """A spot on her chest or shoulder, as seen from the front."""
        at, normal, *_ = trunk.ray_cast(Vector((x, .4, z)), Vector((0, -1, 0)))
        if at is None or at.y < -.045:
            at, normal, *_ = trunk.find_nearest(Vector((x, -.02, z)))
        return at + Vector((0, out, out * .35))

    # --- The neck: a pleated white bib with a blue yoke on either side of it, and a wing collar closed by a brooch.
    COLS = (0, .012, .024, .036, .048, .060)
    for r, (high, out) in enumerate(((1.388, .008), (1.374, .016), (1.358, .012), (1.343, .017), (1.326, .012))):
        for c, x in enumerate(COLS):
            x *= (1.0, 1.18, 1.3, 1.38, 1.44)[r]
            at = on_chest(x, high + (.012 * x / .06 if r == 4 else 0) - (.005 if r == 4 and c % 2 else 0), out + (.005 if c % 2 else 0))
            cloth.add(f"bib{r}_{c}", (x, at.y, at.z), {"chest": .85, "head": .15} if r == 0 else chest)
            cloth.add(f"bib{r}_{c}_in", (x, at.y - .007, at.z), {"chest": .85, "head": .15} if r == 0 else chest)
    for r in range(4):
        for c in range(5):
            cloth.face(f"bib{r}_{c} bib{r}_{c + 1} bib{r + 1}_{c + 1} bib{r + 1}_{c}", WHITE, (0, -.1, 1.34))
        cloth.face(f"bib{r}_5 bib{r + 1}_5 bib{r + 1}_5_in bib{r}_5_in", WHITE, (0, 0, 1.35))
    for c in range(5):
        cloth.face(f"bib4_{c} bib4_{c + 1} bib4_{c + 1}_in bib4_{c}_in", WHITE, (0, 0, 1.5))
    yoke = [[on_chest(x, low + (top - low) * t, out) for x, low, top in ((.038, 1.340, 1.392), (.070, 1.330, 1.396), (.090, 1.322, 1.398), (.110, 1.312, 1.398), (.126, 1.300, 1.392))] for t, out in ((1, .006), (.5, .010), (0, .011))]
    cloth.plate("yoke", yoke, chest, BLUE, lambda at: Vector((.06, -.06, 1.33)), lip=.012)

    def neck(k, t, out):
        """Round her neck from the front to the back, and up it."""
        b, top = skin(f"base{k}"), skin(f"neck{k}")
        at = b.lerp(top, t)
        away = Vector((at.x, at.y + .054 - .022 * t, 0)).normalized()
        return Vector((0 if k in (0, 6) else at.x + away.x * out, at.y + away.y * out, at.z))

    nod = lambda t: {"chest": .65 * (1 - t) + .05 * t, "head": .35 * (1 - t) + .95 * t}
    for k in range(7):
        wing = (0, .032, .038, .030, .023, .020, .018)[k]
        for name, t, out, up in (("col_b", 0, .011, -.014 if k < 4 else .004), ("col_m", .45, .008, 0), ("col_t", .88 if k else .62, .009 + wing * .3, .003), ("col_w", .62 if k else .55, .012 + wing, -.004), ("col_u", .55, .010 + wing * .35, -.002)):
            cloth.add(f"{name}{k}", neck(k, t, out) + Vector((0, 0, up)), nod(t))
    for k in range(6):
        for a, b, in_, inwards in (("col_b", "col_m", (0, -.045, 1.41), False), ("col_m", "col_t", (0, -.040, 1.44), False), ("col_t", "col_w", (0, -.040, 1.40), False), ("col_w", "col_u", (0, -.040, 1.60), False)):
            cloth.face(f"{a}{k} {a}{k + 1} {b}{k + 1} {b}{k}", WHITE, in_, inwards)
    # The brooch: a steel star with a blue stone, over two short ribbons.
    pin = on_chest(0, 1.388, .024)
    for name, rim, out in (("star", (.017, .010), .006), ("stone", (.0085, .0085), .0115)):
        for k in range(8):
            a, wide = math.pi * k / 4, rim[k % 2]
            for end, by in (("f", out), ("b", -.008)):
                if math.sin(a) > -1e-6:
                    cloth.add(f"{name}{end}{k}", pin + Vector((max(math.sin(a) * wide, 0) if k % 4 else 0, by, math.cos(a) * wide * 1.25)), {"chest": .8, "head": .2})
        for k in range(4):
            cloth.face(f"{name}f{k} {name}f{k + 1} {name}b{k + 1} {name}b{k}", BROOCH if name == "star" else GEM, pin)
        cloth.face([f"{name}f{k}" for k in range(5)], BROOCH if name == "star" else GEM, pin - Vector((0, .1, 0)))
    for r, (x, z, out) in enumerate((((.002, .010), 1.384, .018), ((.003, .026), 1.358, .024), ((.008, .034), 1.336, .025), ((.020, .022), 1.318, .022))):
        for k in (0, 1):
            cloth.add(f"ribbon{r}{k}", on_chest(x[k], z, out), chest)
    for r in range(3):
        cloth.face(f"ribbon{r}0 ribbon{r}1 ribbon{r + 1}1 ribbon{r + 1}0", GEM, (0, -.1, 1.35))

    # --- Steel on the body: cups that follow her, a back, a waist that turns with her stomach, and a skirt of steel that turns with her hips.
    cloth.plate("breast", vec((((0, .114, 1.262), (.022, .121, 1.288), (.046, .114, 1.305), (.072, .107, 1.312), (.098, .102, 1.308), (.122, .082, 1.298), (.131, .044, 1.286)),
                               ((0, .118, 1.250), (.026, .129, 1.266), (.050, .131, 1.268), (.076, .131, 1.268), (.104, .123, 1.268), (.129, .094, 1.264), (.136, .038, 1.256)),
                               ((0, .116, 1.232), (.026, .127, 1.238), (.050, .131, 1.238), (.076, .131, 1.238), (.102, .121, 1.238), (.125, .084, 1.236), (.130, .030, 1.232)),
                               ((0, .104, 1.210), (.026, .112, 1.212), (.048, .118, 1.212), (.074, .117, 1.212), (.097, .104, 1.212), (.115, .066, 1.210), (.121, .016, 1.208)),
                               ((0, .100, 1.188), (.025, .100, 1.188), (.047, .098, 1.188), (.070, .092, 1.188), (.090, .070, 1.188), (.105, .038, 1.188), (.111, .004, 1.188)),
                               ((0, .105, 1.150), (.024, .101, 1.158), (.045, .097, 1.164), (.066, .089, 1.168), (.085, .066, 1.170), (.099, .034, 1.170), (.105, .002, 1.170)))), chest, BREAST, lambda at: Vector((.03 if at.z > 1.2 else 0, -.040, at.z)))
    cloth.plate("back", vec((((0, -.122, 1.318), (.034, -.127, 1.312), (.068, -.130, 1.302), (.096, -.122, 1.290), (.119, -.104, 1.280)),
                             ((0, -.112, 1.262), (.034, -.118, 1.262), (.070, -.118, 1.262), (.103, -.102, 1.258), (.130, -.058, 1.246)),
                             ((0, -.092, 1.215), (.035, -.098, 1.215), (.067, -.095, 1.215), (.099, -.072, 1.213), (.124, -.022, 1.211)),
                             ((0, -.070, 1.184), (.032, -.077, 1.184), (.058, -.076, 1.184), (.088, -.053, 1.184), (.108, -.010, 1.184)),
                             ((0, -.072, 1.156), (.031, -.076, 1.160), (.055, -.073, 1.164), (.084, -.050, 1.168), (.103, -.008, 1.170)))), chest, BACK, lambda at: Vector((.02, -.030, at.z)))

    def spot(turn, z, out, tree=hips):
        """Beside her hips or waist: degrees from her front towards her right, and how far off her."""
        turn = math.radians(turn)
        way = Vector((math.sin(turn), math.cos(turn), 0))
        high = max(z, .895)
        near = max(((tree.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.0 else (high, high - .02)))
        at = Vector((0, -.004, z)) + way * (near + out)
        return Vector((0, at.y, z)) if abs(way.x) < 1e-6 else at

    TURNS = [15 * k for k in range(13)]
    dip = lambda t, low: low * max(0, 1 - t / 32)
    cloth.plate("waist", [[spot(t, z, out + (.003 if t == 0 else 0)) for t in TURNS] for z, out in ((1.184, .005), (1.150, .006), (1.114, .007), (1.080, .008), (1.052, .011))], {"spine": 1}, WAIST, lambda at: Vector((0, -.006, at.z)))
    cloth.plate("fauld", [[spot(t, z - dip(t, low) + (.5 - abs((t / 45) % 1 - .5)) * wave, out + (.004 if t == 0 else 0)) for t in TURNS]
                          for z, out, low, wave in ((1.074, .0125, .006, 0), (1.046, .014, .010, 0), (1.016, .016, .028, .004), (.984, .021, .058, .016))], {"hips": 1}, FAULD, lambda at: Vector((0, -.006, at.z)), lining=LINING)
    cloth.plate("drop", [[spot(36 + wide * k, z, out + .004 * (1 - abs(k))) for k in (-1, -.5, 0, .5, 1)] for z, wide, out in ((1.014, 7, .024), (.992, 12, .027), (.966, 12, .030), (.942, 7.5, .031), (.920, .6, .030))], {"hips": 1}, DROP, lambda at: Vector((0, -.006, at.z)), lining=LINING)

    # --- The shoulders: three plates that slide over each other, with a raised guard beside the neck.
    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, how far to the front and back, and how far the middle hangs down."""
        result = []
        for middle, out, far, wide, drop in sections:
            out, row = Vector((out[0], 0, out[1])).normalized(), []
            down = Vector((out.z, 0, -out.x))
            for degrees in (-96, -72, -48, -24, 0, 24, 48, 72, 96):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far + (.006 if degrees == 0 else 0)) - Vector((0, s * size * wide, 0)) + down * drop * max(0, 1 - abs(degrees) / 60))
            result.append(row)
        return result

    under = lambda at: Vector((.142, -.043, 1.315))
    cloth.plate("top", arcs(((.096, -.043, 1.362), (.10, 1), .068, .082, 0), ((.128, -.043, 1.356), (.45, 1), .086, .094, 0), ((.142, -.043, 1.344), (1, 1), .092, .098, .006)), {"clavicle": 1}, TOP, under, lining=LINING)
    cloth.plate("cap", arcs(((.134, -.043, 1.350), (.62, 1), .088, .090, 0), ((.146, -.043, 1.338), (1, .72), .091, .096, 0), ((.153, -.044, 1.320), (1, .30), .092, .098, .004), ((.160, -.044, 1.304), (1, .12), .099, .104, .018)), {"shoulder": 1}, CAP, under, lining=LINING)
    fin = []
    for lean, up in ((.000, -.010), (.004, .014), (.014, .036), (.026, .052)):
        fin.append([Vector((.112 + lean + .012 * (1 - (k / 3)**2), -.043 - k * .027, 1.428 + (up * (1 - .35 * (abs(k) / 3)**2)) - .022 * (abs(k) / 3)**2)) for k in range(-3, 4)])
    cloth.plate("fin", fin, {"clavicle": 1}, FIN, lambda at: at + Vector((-.1, 0, -.02)), lining=FIN)
    cloth.plate("lame", arcs(((.152, -.044, 1.322), (1, .30), .072, .084, 0), ((.157, -.045, 1.294), (1, .28), .077, .086, 0), ((.160, -.045, 1.268), (1, .24), .084, .091, .016)), {"upper_arm": 1}, LAME, lambda at: Vector((.150, -.045, at.z)), lining=LINING)

    # --- The sleeves: full and blue to above the elbow, open below, with a tight white one in them.
    middle_of = lambda source: sum((skin(source + k) for k in letters), Vector()) / 6
    start, end = middle_of("arm2"), middle_of("arm4")
    bell = []
    for r, (t, wide, deep) in enumerate(((.02, .038, .044), (.16, .056, .064), (.38, .072, .084), (.62, .081, .094), (.80, .085, .099))):
        row, at = [], start.lerp(end, t)
        bell.append(at)
        for k in range(16):
            a = math.pi * k / 8
            c, s = math.cos(a), math.sin(a)
            fold = (.005 if k % 2 else -.003) * min(1, t * 2.5)
            spread = Vector((c * (wide + fold) * (.62 if c < 0 else 1), s * (deep + fold), -.020 * max(c, 0) * t + (.008 if r == 4 and k % 4 == 2 else 0)))
            for name, by in (("bell", 1), ("bellin", .93)):
                if by == 1 or r > 1:
                    cloth.add(f"{name}{r}_{k}", at + Vector((spread.x * by, spread.y * by, spread.z)), {"upper_arm": 1})
    for r in range(4):
        for k in range(16):
            m = (k + 1) % 16
            cloth.face(f"bell{r}_{k} bell{r}_{m} bell{r + 1}_{m} bell{r + 1}_{k}", SLEEVE, (bell[r] + bell[r + 1]) / 2)
            if r > 1:
                cloth.face(f"bellin{r}_{k} bellin{r}_{m} bellin{r + 1}_{m} bellin{r + 1}_{k}", INNER, (bell[r] + bell[r + 1]) / 2, True)
    for k in range(16):
        cloth.face(f"bell4_{k} bell4_{(k + 1) % 16} bellin4_{(k + 1) % 16} bellin4_{k}", SLEEVE, bell[0])

    def tube(source, towards, *rows):
        """Rings round the arm, each a fraction of the way between two of its own, let out."""
        result = []
        for t, by in rows:
            at = [skin(source + k).lerp(skin(towards + k), t) for k in letters]
            middle = sum(at, Vector()) / 6
            at = [q for a, b in zip(at, at[1:] + at[:1]) for q in (a, middle + ((a + b) / 2 - middle) * 1.10)]
            result.append([q + (q - middle).normalized() * by for q in at])
        return result

    def along(rows):
        a, b = (sum(row, Vector()) / len(row) for row in (rows[0], rows[-1]))
        return lambda at: a + (b - a) * max(0, min(1, (at - a).dot(b - a) / (b - a).length_squared))

    own = tube("arm2", "arm3", (.6, .006), (1, .009)) + tube("arm3", "arm4", (.5, .012), (.85, .007)) + tube("arm4", "arm5", (0, .004), (1, .004)) + tube("arm5", "arm6", (.5, .004), (1, .003))
    holds = [{"upper_arm": 1}] * 4 + [{"elbow": 1}, body.FORE, body.FORE, {"forearm": .5, "hand": .5}]
    for r, (row, hold) in enumerate(zip(own, holds)):
        for k, at in enumerate(row):
            cloth.add(f"white{r}_{k}", at, hold)
    for r in range(7):
        core = along(own[r:r + 2])
        for k in range(12):
            m = (k + 1) % 12
            cloth.face(f"white{r}_{k} white{r}_{m} white{r + 1}_{m} white{r + 1}_{k}", FRILL, core((own[r][k] + own[r + 1][k]) / 2))

    # Gloves, and steel over them.
    title = lambda name: name.split("_")[0].rstrip("0123456789") if "_" in name else "hand"
    hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
    middles = {}
    for f in hand:
        for v in f:
            middles.setdefault(title(called[v]), set()).add(v)
    middles = {name: sum((body.verts[v] for v in own_), Vector()) / len(own_) for name, own_ in middles.items()}
    for f in hand:
        of = title(called[f[0]])
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                cloth.add("glove_" + called[v], let_out(called[v], .002 if "_" in called[v] else .004, lambda at: middles[of]), body.weights[v])
        cloth.face(["glove_" + called[v] for v in f], GLOVE, middles[of])
    upper, lower = tube("arm3", "arm4", (.78, .014), (.92, .018)), tube("arm4", "arm5", (.10, .020), (.55, .016), (.90, .017))
    cloth.plate("couter", upper + lower, {"elbow": 1}, COUTER, along(upper + lower), closed=True, lip=.008)
    for name, of, weight, rows in (("forearm", FOREARM, body.FORE, tube("arm5", "arm6", (.10, .021), (.22, .017), (.50, .013), (.74, .012), (.84, .017))),
                                   ("hand", HAND, {"hand": 1}, tube("arm6", "palm", (.14, .012), (.34, .008), (.60, .007), (.84, .009)))):
        cloth.plate(name, rows, weight, of, along(rows), closed=True, lip=.008)
    hub = upper[1][4].lerp(lower[0][4], .5)  # Outside her elbow: a fluted disc with a boss.
    hub = Vector((hub.x - .004, hub.y, hub.z))
    cloth.plate("disc", [[hub + Vector((out, math.sin(math.pi * k / 7) * wide * (1.14 if k % 2 == 0 else 1), math.cos(math.pi * k / 7) * wide * (1.14 if k % 2 == 0 else 1))) for k in range(14)] for wide, out in ((.036, .004), (.029, .010), (.013, .012), (.010, .018), (.0005, .021))], {"elbow": 1}, DISC, lambda at: hub - Vector((.03, 0, 0)), closed=True, lip=.010, rims=(0,))
    # A frill at the wrist.
    frill = tube("arm5", "arm6", (.86, .004), (.94, .016), (1.06, .020), (1.0, .004))
    for r, row in enumerate(frill):
        centre = sum(row, Vector()) / 12
        for k, at in enumerate(row):
            out = (at - centre).normalized() * ((.005 if k % 2 else -.004) if r in (1, 2) else 0)
            cloth.add(f"frill{r}_{k}", at + out, {"forearm": .6, "hand": .4})
    for r in range(3):
        for k in range(12):
            m, centre = (k + 1) % 12, sum(frill[0] + frill[2], Vector()) / 24
            cloth.face(f"frill{r}_{k} frill{r}_{m} frill{r + 1}_{m} frill{r + 1}_{k}", FRILL, centre if r < 2 else centre + Vector((0, 0, .2)))
    cloth.mirror()

    # --- The tails. Degrees from her front, the same on both sides. The blue ones lie over the white one.
    flare = lambda z: float(np.interp(.945 - z, (0, .10, .16, .30, .50, .78), (0, .014, .038, .100, .165, .225)))
    JOINTS, HOLDERS = (.945, .745, .545, .345), 10
    strip_at = lambda c: 48 + c * 264 / (HOLDERS - 1)
    for c in range(HOLDERS):
        cloth.strip(f"skirttail{c}", [spot(strip_at(c), z, .010 + flare(z)) for z in JOINTS])

    def weight(turn, z):
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):
            past = float(np.interp(z, (JOINTS[k] - .06, JOINTS[k] + .06), (1, 0)))
            parts[k], parts[k - 1] = parts[k - 1] * past, parts[k - 1] * (1 - past)
        at = max(0, min(HOLDERS - 1.001, (turn - 48) / 264 * (HOLDERS - 1)))
        for strip, share in ((int(at), 1 - at % 1), (int(at) + 1, at % 1)):
            for k, part in enumerate(parts):
                if share * part * loose > .001:
                    result[f"skirttail{strip}_{k}"] = share * part * loose
        return result

    FRONT, REAR, HEIGHTS = (64, 58, 50), (139, 138, 134), (.20, .60, .95)
    blue_hem = lambda s: np.interp(s, (0, .14, .36, .44, .62, 1), (.500, .350, .175, .185, .300, .400))
    white_hem = lambda turn: np.interp(np.abs(turn - 180), (0, 14, 30, 46, 62, 72), (.330, .375, .315, .365, .345, .400))

    def hang(name, count, rows, out, fold, hem, turn_at, stuff, lining, side=1):
        for r in range(rows + 1):
            t = max(0, (r - 2) / (rows - 2))
            for c in range(count + 1):
                s = c / count
                z = (1.010, .984)[r] if r < 2 else .952 + (float(hem(s)) - .952) * t
                turn = turn_at(s, z)
                loose = float(np.interp(z, (.45, .88), (1, 0)))
                held_in = float(np.interp(z, (.958, .984), (1, 0)))  # Under the steel at her waist.
                at = spot(turn, z, .009 + (out(turn) - .009) * held_in + flare(z) + fold(c, s) * loose)
                shown = Vector((at.x * side, at.y, at.z))
                sway = float(np.interp(z, (.25, .70), (.010, 0)))
                w = weight(turn if side > 0 else 360 - turn, z)
                cloth.add(f"{name}{r}_{c}", shown, w, sway)
                cloth.add(f"{name}{r}_{c}_in", shown - (shown - Vector((0, -.004, z))).normalized() * .005, w, sway)
        for r in range(rows):
            for c in range(count):
                quad = [f"{name}{r}_{c}", f"{name}{r}_{c + 1}", f"{name}{r + 1}_{c + 1}", f"{name}{r + 1}_{c}"]
                core = (0, -.004, sum(cloth.points[q].z for q in quad) / 4 + .05)
                cloth.face(quad, stuff, core)
                cloth.face([q + "_in" for q in quad], lining, core, True)
            for c, by in ((0, 1), (count, count - 1)):
                cloth.face([f"{name}{r}_{c}", f"{name}{r + 1}_{c}", f"{name}{r + 1}_{c}_in", f"{name}{r}_{c}_in"], stuff, cloth.points[f"{name}{r}_{by}"])
        for c in range(count):
            cloth.face([f"{name}{rows}_{c}", f"{name}{rows}_{c + 1}", f"{name}{rows}_{c + 1}_in", f"{name}{rows}_{c}_in"], stuff, cloth.points[f"{name}{rows - 1}_{c}"])

    blue_turn = lambda s, z: float(np.interp(z, HEIGHTS, FRONT) * (1 - s) + np.interp(z, HEIGHTS, REAR) * s)
    for side, name in ((1, "tailr"), (-1, "taill")):
        hang(name, 9, 11, lambda turn: float(np.interp(turn, (95, 118, 130), (.015, .030, .043))), lambda c, s: .013 * math.sin(s * math.pi * 3.2 + .5), blue_hem, blue_turn, TAIL, TAIL_IN, side)
    hang("train", 18, 9, lambda turn: float(np.interp(abs(turn - 180), (0, 40, 58, 72), (.034, .031, .014, .009))), lambda c, s: (.011 if c % 2 else -.011) - .010 - .020 * float(np.interp(abs(s - .5) * 144, (36, 44), (0, 1))), lambda s: white_hem(108 + 144 * s), lambda s, z: 108 + 144 * s, TRAIN, TRAIN_IN)

    edges = {of: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in own_] for of, own_ in cloth.edges.items()}
    dye, hub_at, pin_at = cosmetics.dye, np.array(hub), np.array(pin)
    bell_at = np.array(start), np.array(end)

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = azure_pixels(p)
        out = n[:, 0] * np.sign(p[:, 0])
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        weave = (np.mod(column + deep + 2 * rows, 6) == 0) & (np.mod(rows, 2) == 0)
        turn = np.degrees(np.arctan2(side, forward + .004))
        far = np.hypot(side, forward + .004)
        line = lambda off, wide=.0021: np.abs(off) < wide  # One pixel.

        bare_ = np.array(cosmetics.rgb(cosmetics.SKIN[2]), float)[None] * np.where((side < .004) & (z < 1.335) | (z < 1.300), .84, 1)[:, None]

        # Blue cloth: a twill with a stitched hem along the front of the yoke.
        tone = 3 + shade - weave
        edge = np.interp(side, (.050, .070, .090, .110, .126), (1.336, 1.330, 1.322, 1.312, 1.300))
        front = (n[:, 1] > .1) & (z < 1.40)
        up = np.where(front, z - edge, 9)
        result = dye(cosmetics.AZURE, np.clip(tone, 0, 5))
        result = np.where((up < .010)[:, None], dye(cosmetics.AZURE_TRIM, 2 - (up > .0065)), result)
        # White: pleats, and a shade under every fold.
        pleat = np.mod(column, 6)
        tone = 4 + shade - (pleat == 0) * 2 - (pleat == 5)
        tone = np.where(line(z - 1.366) | line(z - 1.350), 2, tone)
        tone = np.where(z < 1.3365 + side * .2, np.where(np.mod(column + rows, 3) == 0, 2, 5), tone)  # Lace.
        collar = z > 1.398
        tone = np.where(collar, 4 + shade - ((n[:, 2] < -.2) * 1) - line(z - 1.414), tone)
        result = np.where((stuff == WHITE)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(tone, 0, 5)), result)
        tone = 4 + shade - (np.mod(rows + (deep + column) // 3, 9) == 0) - (np.mod(column + deep, 5) == 0)
        result = np.where((stuff == FRILL)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(tone, 0, 5)), result)
        # The ribbon and the stone.
        x, y = p[:, 0], z - pin_at[2]
        stone = np.select([(x < -.001) & (y > .001), np.hypot(x, y) > .0066], [5, 1], 3)
        tone = np.where(y > -.013, stone, 3 + shade - line(side - .012 - (1.38 - z) * .2) * 2 - (z < 1.326))
        result = np.where((stuff == GEM)[:, None], dye(cosmetics.AZURE, tone), result)

        # Sleeves: shaded in folds, with a border and a row of lilies above the hem.
        t = (p * [1, 1, 1] * np.where(np.arange(3) == 0, np.sign(p[:, :1]), 1) - bell_at[0]) @ (bell_at[1] - bell_at[0]) / ((bell_at[1] - bell_at[0]) @ (bell_at[1] - bell_at[0]))
        middle = bell_at[0] + t[:, None] * (bell_at[1] - bell_at[0])
        round_ = np.degrees(np.arctan2(forward - middle[:, 1], side - middle[:, 0]))
        down = t - .11 * np.maximum(np.cos(np.radians(round_)), 0) * np.maximum(t, 0)
        fold = np.abs(np.mod(round_ + 22.5, 45) - 22.5)
        tone = 3 + (fold > 15) * 1 - (fold < 5) * 1 - weave + (n[:, 2] > .4)
        sleeve = dye(cosmetics.AZURE, np.clip(tone, 0, 5))
        border = down > .67
        sleeve = np.where(border[:, None], dye(cosmetics.AZURE_TRIM, np.clip(2 + (fold > 15) - (fold < 5), 0, 4)), sleeve)
        sleeve = np.where((np.abs(down - .67) < .014)[:, None], dye(cosmetics.AZURE_TRIM, 4), sleeve)
        sleeve = np.where((np.abs(down - .643) < .010)[:, None], dye(cosmetics.AZURE, 1), sleeve)
        u = (np.mod(round_ + 30, 60) - 30) * .00125
        mark = azure_lily(u, (.50 - down) * .17, .029)
        sleeve = np.where(mark[:, None], dye(cosmetics.AZURE_TRIM, 3), sleeve)
        result = np.where((stuff == SLEEVE)[:, None], sleeve, result)
        result = np.where((stuff == INNER)[:, None], dye(cosmetics.AZURE_WHITE, 2 - (fold < 8)), result)
        result = np.where((stuff == LINING)[:, None], dye(cosmetics.AZURE, np.full(len(p), 0)), result)

        # Gloves: pale leather, with scales of steel on the back of the fingers.
        tone = 3 + shade - (np.mod(rows, 11) == 0)
        result = np.where((stuff == GLOVE)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(tone, 0, 5)), result)
        scaled = (stuff == GLOVE) & (out > .15) & (z < .822)
        result = np.where(scaled[:, None], dye(cosmetics.KNIGHT_STEEL, np.select([np.mod(rows, 7) == 0, np.mod(rows, 7) == 6, np.mod(rows, 7) == 1], [0, 5, 2], 3)), result)

        # The blue tails: lighter on the ridges of the folds, with a broad border that widens into a leaf at the point, and lilies.
        first, last = np.interp(z, HEIGHTS, FRONT), np.interp(z, HEIGHTS, REAR)
        s = np.clip((turn - first) / (last - first), 0, 1)
        aside = np.radians(np.minimum(turn - first, last - turn)) * far
        above = z - blue_hem(s)
        slope = np.where(s < .36, 1.35, np.where(s < .62, 1.0, .5)) / np.maximum(far * np.radians(last - first) / .44, .6)
        rim = np.minimum(aside, above / np.hypot(1, slope))
        ridge = np.sin(s * np.pi * 3.2 + .5)
        loose = z < .86
        tone = 3 + ((ridge > .62) & loose) - ((ridge < -.55) & loose) - weave
        tone = np.where((ridge > .90) & (z < .62), tone + 1, tone)
        tail = dye(cosmetics.AZURE, np.clip(tone, 0, 5))
        tip = (above < .115 - .42 * np.abs(s - .36)) & (z < .46)
        border = (rim < .017) | tip
        tail = np.where(border[:, None], dye(cosmetics.AZURE_TRIM, np.clip(2 + (ridge > .5) - (ridge < -.5) - weave, 0, 4)), tail)
        tail = np.where(((rim < .0045) | line(rim - .019) & ~tip | (np.abs(above - .115 + .42 * np.abs(s - .36)) < .004) & (z < .46) & (rim > .017))[:, None], dye(cosmetics.AZURE_TRIM, 4), tail)
        tail = np.where((line(rim - .024) & ~tip)[:, None], dye(cosmetics.AZURE, 1), tail)
        wide = (s - .36) * np.radians(last - first) * far
        for height, size in ((.395, .058), (.62, .044), (.775, .034)):
            mark = azure_lily(wide if height < .7 else wide - .02, z - height, size)
            tail = np.where((mark & ~border)[:, None], dye(cosmetics.AZURE_TRIM, 3 + (ridge > .4)), tail)
        veins = tip & (line(wide, .0025) | line(np.abs(wide) - (above - .012) * .45) & (above > .02)) & (rim > .010)
        tail = np.where(veins[:, None], dye(cosmetics.AZURE_TRIM, 1), tail)
        result = np.where((stuff == TAIL)[:, None], tail, result)
        tone = np.where(rim < .010, 3, 1 + (ridge < -.3) - ((ridge > .6) & loose))
        result = np.where((stuff == TAIL_IN)[:, None], dye(cosmetics.AZURE, tone), result)
        # The white one: deep pleats, with a border of fine embroidery.
        ridge = 1 - 2 * np.abs(np.mod((turn - 108) / 8, 2) - 1)
        ridge = -ridge
        above = z - white_hem(turn)
        tone = 4 + (ridge > .45) - ((ridge < -.35) & loose) - ((ridge < -.75) & loose) - ((ridge < .3) & (z > .8)) * 0
        tone = np.where((above < .0045), 2, tone)
        tone = np.where(line(above - .030) | line(above - .036), 2, tone)
        u = (np.mod(turn - 108 + 8, 16) - 8) * .0055
        tone = np.where(azure_lily(u, above - .062, .020) & (above > .038), 2, tone)
        tone = np.where((above > .008) & (above < .026) & (np.mod(np.floor((turn - 108) * 1.0) + np.floor(above / .0045), 4) == 0), 2, tone)
        result = np.where((stuff == TRAIN)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(tone, 0, 5)), result)
        result = np.where((stuff == TRAIN_IN)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(3 - (ridge > .5) + (ridge < -.5) - (above < .006), 0, 5)), result)

        # Steel, each plate with its own engraving.
        for of in PLATES:
            own_ = stuff == of
            if not own_.any():
                continue
            tone, rim = azure_steel(p, n, edges.get(of, []), {BROOCH: 0, FIN: .006, HAND: .006, DISC: .005, DROP: .007, LAME: .007, COUTER: .006}.get(of, .009))
            inner = rim > .012
            cut = lambda where, t: np.where(where & inner, t, tone)
            if of == BREAST:
                # Cups outlined from below, a lily between them, and scrolls that follow the ribs.
                cup = np.hypot((side - .074) / .060, (z - 1.262) / .050)
                tone = cut((np.abs(cup - 1) < .045) & (z < 1.262), 1)
                tone = cut((np.abs(cup - 1.10) < .035) & (z < 1.262), 5)
                tone = cut(azure_lily(side, z - 1.196, .030), 0)
                for a, low in ((.112, 0), (.126, .0)):
                    tone = cut(line(z - 1.182 - .9 * (side - .030)**2 / .05 - (a - .112)) & (side > .030) & (side < .100), 1 if a == .112 else 5)
                tone = cut(np.abs(np.hypot(side - .036, z - 1.194) - .010) < .0024, 1)
            elif of == BACK:
                tone = cut(side < .0025, 5)
                tone = cut(line(side - np.interp(z, (1.15, 1.22, 1.30), (.016, .050, .078))), 1)
                tone = cut(azure_lily(side, z - 1.262, .034), 0)
            elif of == WAIST:
                flute = np.mod(turn + 9, 18) - 9
                tone = cut(np.abs(flute) < 1.5, 1)
                tone = cut(np.abs(flute - 2.6) < 1.2, 5)
                tone = cut((turn < 24) & (turn > -1), np.where(azure_lily(side, z - 1.118, .036), 0, 3 + (side < .003)))
            elif of == FAULD:
                flute = np.mod(turn, 30) - 15
                tone = cut(azure_lily(flute * .0022, z - 1.030, .016), 0)
            elif of == DROP:
                tone = np.where(azure_lily((turn - 36) * .0020, z - .964, .024) & (rim > .008), 0, tone)
            elif of in (TOP, CAP, LAME):
                height = {TOP: 1.405, CAP: 1.335, LAME: 1.262}[of]
                tone = cut(line(forward + .043), 5)
                tone = cut(line(np.abs(forward + .043) - .004), 1)
                for y0 in (-.005, -.081) if of != CAP else (.004, -.043, -.090):
                    tone = cut(azure_lily(forward - y0, z - height, .030 if of == CAP else .018), 0)
            elif of == FIN:
                tone = np.where(line(np.mod(forward + .043 + .012, .024) - .012) & (rim > .010), 1, tone)
            elif of == COUTER:
                tone = cut(line(z - hub_at[2]), 1)
            elif of == DISC:
                away, a = np.hypot(forward - hub_at[1], z - hub_at[2]), np.degrees(np.arctan2(forward - hub_at[1], z - hub_at[2]))
                tone = np.where((np.abs(np.mod(a, 360 / 14 * 2) - 360 / 14) < 4) & (away > .015), 1, tone)
                tone = np.where(np.abs(away - .0135) < .0024, 0, tone)
                tone = np.where(away < .0045, 5, tone)
            elif of == FOREARM:
                tone = cut((out > .2) & azure_lily(forward + .030, z - .985, .034), 0)
                tone = cut(line(z - 1.022 + (forward + .03) * .2) | line(z - .944 + (forward + .03) * .2), 1)
            elif of == HAND:
                tone = cut((out > .2) & line(forward - .01), 1)
            result = np.where(own_[:, None], dye(cosmetics.KNIGHT_STEEL, np.clip(tone, 0, 5)), result)
        return np.round(np.where((stuff == BARE)[:, None], bare_, result)).astype(np.uint8)

    return cloth.result(paint, exact=True)


def azure_greaves():
    """The lower half of the azure knight: white briefs over sheer white tights, leather guards on the hips, folded leather cuffs on the thighs, and steel from there to
    the toes. Every plate hangs on a single bone. The skin under the tights is the player's own: see ON_SKIN."""
    cloth = Cloth()
    TIGHTS, BRIEFS, BELT, GUARD, CUFF, LINING, CLASP, CUISSE, SECOND, KNEE, FAN, SHINS, GREAVE, STRAP = range(14)
    SHOE = 14  # And up: one kind for each plate of the shoe.
    called = {i: name for name, i in body.points.items()}
    hips = azure_figure(("hips", "spine", "thigh"))
    heights = (0, .155, .400, .506, .680, .850)
    leg = lambda z: Vector((float(np.interp(z, heights, (.045, .043, .050, .044, .060, .080))), float(np.interp(z, heights, (.020, -.024, -.042, -.012, 0, 0))), z))
    inside = lambda at: leg(at.z) if at.z < .865 else Vector((at.x * .45, -.004, at.z))

    # Tights all the way up, dark cloth under the steel.
    TOP = .640
    for f in body.faces:
        names, z = [called[v] for v in f], [body.verts[v].z for v in f]
        if max(z) > 1.0 or max(z) < .09 or any(name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for name in names):
            continue
        for name in names:
            if "own_" + name not in cloth.points:
                cloth.add("own_" + name, let_out(name, .002, inside), body.weights[body.points[name]])
        cloth.face(["own_" + name for name in names], TIGHTS, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))

    # The briefs: a second skin, pulled straight across the seat, and cut high on the hip.
    wanted = {f"navel_edge{i}" for i in range(7)}
    drop = {"seat1c", "seat1f", "seat1h", "seat1d", "seat2c", "seat2f", "seat2h", "seat2d", "seat3h", "seat3d", "seat4d"}
    chosen = [tuple(f) for f in body.faces if all((called[v] in wanted or called[v].startswith(("band", "side", "groin", "seat", "fork"))) and called[v] not in drop for v in f)]

    def reshape(points, weights):
        for name, at in points.items():
            if at.x == 0 and at.y < -.05 and .875 < at.z < 1.00:
                at.y = min(at.y, -.108 if at.z < .985 else -.094)
        for name, y in (("seat0i", -.112), ("seat1i", -.114), ("seat2i", -.110), ("seat3i", -.101), ("groin0", .105), ("fork0", .083), ("fork1", .085)):
            if name in points:
                points[name].y = y
        for names, share in ((("seat2i", "seat2s"), .20), (("seat3i", "seat3s"), .24), (("seat4i", "seat4s"), .28)):
            for name in names:
                if name in weights:
                    weights[name] = {"hips": 1 - share, "thigh": share}

    points, polygons, weights = second_skin(chosen, .0052, reshape, 0.0, "side1")
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"brief{i}", at, weight)
    for f in polygons:
        cloth.polygons.append([f"brief{i}" for i in f])
        cloth.stuff.append(BRIEFS)

    def spot(turn, z, out):
        turn = math.radians(turn)
        way = Vector((math.sin(turn), math.cos(turn), 0))
        at = hips.ray_cast(Vector((0, -.004, max(z, .88))) + way, -way)[0]
        at = Vector((0, -.004, z)) + way * ((at - Vector((0, -.004, at.z))).length + out)
        return Vector((0, at.y, z)) if abs(way.x) < 1e-6 else at

    # A belt, and a guard of padded leather on each hip, that goes along with the thigh like the skin under it.
    TURNS = [15 * k for k in range(13)]
    for r, (z, out) in enumerate(((1.006, -.002), (1.005, .0095), (.966, .0095), (.964, .003))):
        for k, turn in enumerate(TURNS):
            cloth.add(f"belt{r}_{k}", spot(turn, z - .004 * max(0, 1 - turn / 50), out + float(np.interp(turn, (130, 155, 180), (0, .005, .009 if r < 2 else .0065)))), {"hips": .75, "spine": .25})
    for r in range(3):
        for k in range(12):
            cloth.face(f"belt{r}_{k} belt{r}_{k + 1} belt{r + 1}_{k + 1} belt{r + 1}_{k}", BELT, (0, -.004, (.5, .985, 1.5)[r]))
    GUARD_ROWS = ((.985, 30, 104, .013), (.955, 27, 110, .019), (.915, 25, 113, .026), (.870, 28, 112, .037), (.828, 36, 107, .043), (.800, 46, 98, .043))
    COUNT = 8
    for r, (z, first, last, out) in enumerate(GUARD_ROWS):
        share = float(np.interp(z, (.80, .86, .90, .945), (.85, .65, .35, 0)))
        for c in range(COUNT + 1):
            s = c / COUNT
            low = z - (.016 * math.sin(math.pi * s) if r == 5 else 0) + .010 * (1 - s) * (r > 2)
            at = spot(first + (last - first) * s, low, out + .006 * math.sin(math.pi * s))
            cloth.add(f"guard{r}_{c}", at, {"hips": 1 - share, "thigh": share} if share else {"hips": 1})
            cloth.add(f"guard{r}_{c}_in", at - Vector((at.x, at.y + .004, 0)).normalized() * .008, {"hips": 1 - share, "thigh": share} if share else {"hips": 1})
    last_ = len(GUARD_ROWS) - 1
    for r in range(last_):
        for c in range(COUNT):
            quad = [f"guard{r}_{c}", f"guard{r}_{c + 1}", f"guard{r + 1}_{c + 1}", f"guard{r + 1}_{c}"]
            cloth.face(quad, GUARD, (0, -.004, .9))
            cloth.face([q + "_in" for q in quad], LINING, (0, -.004, .9), True)
        for c, by in ((0, 1), (COUNT, COUNT - 1)):
            cloth.face([f"guard{r}_{c}", f"guard{r + 1}_{c}", f"guard{r + 1}_{c}_in", f"guard{r}_{c}_in"], GUARD, cloth.points[f"guard{r}_{by}"])
    for r, by in ((0, 1), (last_, last_ - 1)):
        for c in range(COUNT):
            cloth.face([f"guard{r}_{c}", f"guard{r}_{c + 1}", f"guard{r}_{c + 1}_in", f"guard{r}_{c}_in"], GUARD, cloth.points[f"guard{by}_{c}"])
    guard_edges = [(cloth.points[a], cloth.points[b]) for a, b in [(f"guard{r}_{c}", f"guard{r + 1}_{c}") for r in range(last_) for c in (0, COUNT)] + [(f"guard{r}_{c}", f"guard{r}_{c + 1}") for r in (0, last_) for c in range(COUNT)]]

    def on_thigh(turn, z, out):
        """Round one thigh: degrees from the front towards the outside. Never over the middle, where the other one is."""
        middle, a = leg(z), math.radians(turn)
        way = Vector((math.sin(a), math.cos(a), 0))
        at = own.ray_cast(middle + way * .3, -way)[0]
        at = (at - middle).length + out
        return Vector((max(.002, middle.x + way.x * at), middle.y + way.y * at, z))

    own = BVHTree.FromPolygons([Vector(v) for v in female.verts], [f for f in body.faces if all("thigh" in body.weights[v] for v in f)])
    # The cuffs: leather, folded over outwards, cut in points below.
    ROUND = 16
    cuff = ((.726, .002), (.738, .012), (.728, .019), (.700, .020), (.668, .020), (.640, .023), (.650, .010))
    for r, (z, out) in enumerate(cuff):
        for k in range(ROUND):
            fold = .004 * (k % 2) * (r in (2, 3, 4, 5))
            low = (-.014 if k % 4 == 0 else .006 if k % 4 == 2 else 0) * (r == 5) + (.010 if k % 4 == 2 else 0) * (r in (0, 1, 2)) * .6
            cloth.add(f"cuff{r}_{k}", on_thigh(k * 360 / ROUND, z + low, out + fold), {"thigh": 1})
    for r in range(len(cuff) - 1):
        for k in range(ROUND):
            m = (k + 1) % ROUND
            z = (cuff[r][0] + cuff[r + 1][0]) / 2
            cloth.face(f"cuff{r}_{k} cuff{r}_{m} cuff{r + 1}_{m} cuff{r + 1}_{k}", CUFF if r < 5 else LINING, leg(z) + Vector((0, 0, -.06 if r == 0 else .2 if r == 5 else 0)))

    def wrap(z, wide, deep, spread, bulge=0.0, drop_=.010, count=9, point=0.0):
        """An arc round the front of the leg. bulge: how far its middle sticks out, in a ridge. point: how far that hangs down."""
        row, middle = [], leg(z)
        for i in range(count):
            t = i / (count - 1) * 2 - 1
            a, more = math.radians(90 - t * spread), bulge * (1 - abs(t))**1.2
            row.append(Vector((max(.003, middle.x + math.cos(a) * (wide + more * .4)), middle.y + math.sin(a) * (deep + more), z - drop_ * abs(t) - point * max(0, 1 - abs(t) * 2))))
        return row

    middle = lambda at: leg(at.z)
    # A clasp that holds the tights, in the middle of each thigh above the cuff.
    rows = []
    for z, wide in ((.800, .5), (.784, 8), (.762, 13), (.742, 12), (.722, 9)):
        rows.append([on_thigh(wide * k, z, .007 + .003 * (1 - abs(k))) for k in (-1, -.5, 0, .5, 1)])
    cloth.plate("clasp", rows, {"thigh": 1}, CLASP, middle, lip=.007)
    # Steel: two plates on the thigh, the knee with a disc on each side, and a closed greave with a ridge.
    cloth.plate("cuisse", [wrap(.690, .067, .073, 130, .004, 0), wrap(.655, .065, .071, 130, .006, 0), wrap(.618, .060, .066, 126, .008, .004), wrap(.590, .057, .063, 120, .008, .006, point=.016)], {"thigh": 1}, CUISSE, middle, lining=LINING)
    cloth.plate("second", [wrap(.606, .053, .058, 112, .006), wrap(.576, .054, .059, 110, .008), wrap(.548, .055, .061, 108, .010, point=.010)], {"thigh": 1}, SECOND, middle, lining=LINING)
    cloth.plate("knee", [wrap(.566, .053, .058, 100, .006, point=-.014), wrap(.545, .058, .064, 108, .016), wrap(.518, .060, .068, 112, .026), wrap(.490, .059, .066, 110, .020), wrap(.464, .056, .061, 104, .010, point=.014)], {"knee": 1}, KNEE, middle, lining=LINING)
    cloth.plate("shins", [wrap(.476, .054, .059, 104, .007), wrap(.448, .057, .062, 104, .008), wrap(.416, .060, .065, 102, .009, point=.022)], {"shin": 1}, SHINS, middle, lining=LINING)
    hubs = []
    for name, hub, size in (("fan", Vector((.108, -.012, .514)), 1.0), ("boss", Vector((.082, .046, .440)), .62)):
        way = Vector((1, 0, 0)) if name == "fan" else Vector((.62, .78, 0)).normalized()
        aside = Vector((-way.y, way.x, 0))
        rows = []
        for wide, out in ((.040, 0), (.034, .007), (.018, .009), (.014, .016), (.0005, .020)):
            rows.append([hub + way * out * size + (aside * math.sin(math.pi * k / 6) + Vector((0, 0, 1)) * math.cos(math.pi * k / 6)) * wide * size * (1.10 if k % 2 == 0 else 1) for k in range(12)])
        cloth.plate(name, rows, {"knee" if name == "fan" else "shin": 1}, FAN, lambda at, hub=hub, way=way: hub - way * .04, closed=True, lip=.010, rims=(0,))
        hubs.append((hub, aside, size))
    rows = []
    for z, x, y, wide, deep in ((.440, .050, -.027, .056, .061), (.413, .051, -.034, .056, .062), (.370, .052, -.044, .055, .062), (.300, .050, -.045, .049, .057), (.230, .047, -.038, .041, .049), (.190, .045, -.031, .037, .044)):
        rows.append([Vector((max(.003, x + math.cos(math.radians(k * 30)) * wide), y + math.sin(math.radians(k * 30)) * (deep + (.010 if k == 3 else 0)), z)) for k in range(12)])
    cloth.plate("greave", rows, {"shin": 1}, GREAVE, middle, closed=True, lip=.008)
    # A strap of leather folded round the ankle.
    strap = ((.205, .044, -.033, .028, .034), (.200, .045, -.032, .042, .050), (.172, .045, -.029, .043, .052), (.140, .045, -.024, .042, .051), (.118, .045, -.021, .047, .058), (.114, .045, -.020, .034, .044))
    for r, (z, x, y, wide, deep) in enumerate(strap):
        for k in range(12):
            a = math.radians(k * 30)
            by = .003 * (k % 2) * (0 < r < 5)
            cloth.add(f"strap{r}_{k}", (max(.003, x + math.cos(a) * (wide + by)), y + math.sin(a) * (deep + by), z - (.008 if r == 4 and k % 2 else 0)), {"shin": 1} if r < 3 else {"shin": .5, "foot": .5})
    for r in range(5):
        for k in range(12):
            m = (k + 1) % 12
            at = Vector((.045, -.028, (strap[r][0] + strap[r + 1][0]) / 2 + (-.1 if r == 0 else .1 if r == 4 else 0)))
            cloth.face(f"strap{r}_{k} strap{r}_{m} strap{r + 1}_{m} strap{r + 1}_{k}", STRAP, at)

    # The shoes: a heel, and plates that lap over each other down to a point.
    shape = ((-.090, .046, .020, .058), (-.076, .046, .035, .092), (-.030, .046, .041, .108), (.015, .046, .042, .108), (.048, .047, .043, .090), (.078, .047, .043, .067), (.108, .048, .042, .055), (.136, .049, .036, .046), (.164, .050, .026, .036), (.194, .051, .013, .027), (.220, .052, .002, .020))
    at_ = lambda y: [float(np.interp(y, [r[0] for r in shape], [r[k] for r in shape])) for k in (1, 2, 3)]

    def section(y, out=0.0):
        """Over the foot from the inside to the outside, with a ridge along the top."""
        x, wide, tall = at_(y)
        row = []
        for degrees in (180, 150, 118, 90, 62, 30, 0):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            row.append(Vector((max(.002, x + c * (wide + out)), y, max(s, 0)**.8 * (tall + out) + (.006 if degrees == 90 else 0))))
        return row

    joints = (-.090, .030, .060, .088, .115, .142, .220)
    for number, (start, end) in enumerate(zip(joints, joints[1:])):
        lap = .008 if number else 0
        inner = [r[0] for r in shape if start + .008 < r[0] < end - .008]
        out = max(.0045 - .0009 * number, 0)
        cloth.plate(f"shoe{number}", [section(y, out) for y in (start - lap, *inner, end + (.003 if number < 5 else 0))], body.FOOT, SHOE + number, lambda at: Vector((at_(at.y)[0], at.y, .01)), lip=.004)
    bottom = [(at_(r[0])[0], r[0], at_(r[0])[1] + .003) for r in shape]
    for i, (x, y, wide) in enumerate(bottom):
        for name, z in (("sole", -.004), ("welt", .010)):
            cloth.add(f"{name}{i}a", (max(.001, x - wide), y, z), body.FOOT)
            cloth.add(f"{name}{i}b", (x + wide, y, z), body.FOOT)
    for i in range(len(bottom) - 1):
        x, y, _ = bottom[i]
        cloth.face(f"sole{i}a sole{i}b sole{i + 1}b sole{i + 1}a", LINING, (x, y, 1))
        cloth.face(f"welt{i}a welt{i}b welt{i + 1}b welt{i + 1}a", LINING, (x, y, -1))
        for k in "ab":
            cloth.face(f"sole{i}{k} sole{i + 1}{k} welt{i + 1}{k} welt{i}{k}", LINING, (x, y + .008, .003))
    cloth.face("sole0a sole0b welt0b welt0a", LINING, (.046, 0, .003))
    cloth.face([f"shoe00_{c}" for c in range(7)], SHOE, (.046, 0, .04))
    cloth.mirror()
    edges, dye = cloth.edges, cosmetics.dye

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = azure_pixels(p)
        line = lambda off, wide=.0021: np.abs(off) < wide
        front, out = n[:, 1] > .35, n[:, 0] * np.sign(p[:, 0])
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        middle_x = np.interp(z, heights, (.045, .043, .050, .044, .060, .080))
        middle_y = np.interp(z, heights, (.020, -.024, -.042, -.012, 0, 0))
        q = np.stack([side, forward, z], 1)
        bare = np.array(cosmetics.rgb(cosmetics.SKIN[2]), float)

        # Sheer tights: her skin shows through white mesh, denser where it turns away, with a seam down the front and the back and a denser band on top.
        turn = np.degrees(np.arctan2(side - middle_x, forward - middle_y))
        cover = .40 + .10 * (np.mod(column + deep + rows, 2) == 0) + .10 * (np.abs(turn - 90) < 30) + .08 * (np.abs(turn) > 130)
        seam = line(side - middle_x - .004, .0026) & (z < .93)
        cover = np.where(seam, .85, cover)
        cover = np.where((z > .735) & (z < .760), .78, cover)
        white = dye(cosmetics.AZURE_WHITE, 4 - (seam & (forward < 0)) + shade * 0).astype(float)
        sheer = bare * (1 - cover[:, None]) + white * cover[:, None]
        cloth_ = dye(cosmetics.GAMBESON_DARK, np.clip(2 + shade - (np.mod(column + deep, 6) == 0) - (np.mod(rows, 6) == 0), 0, 4)).astype(float)
        result = np.where((z > TOP)[:, None], sheer, cloth_)

        # The briefs: solid white satin, with a piped edge, a seam down the middle and a small lily.
        leg_edge = cosmetics.plate_edge(q, brief_edges)
        tone = 4 + shade - ((np.mod(rows + column // 2, 8) == 0) & (np.mod(column, 3) > 0))
        tone = np.where(line(leg_edge - .0095) | (front & (side < .0025) & (z < .945)), 2, tone)
        tone = np.where(leg_edge < .0055, 5, tone)
        tone = np.where(front & azure_lily(side, z - .945, .012), 1, tone)
        result = np.where((stuff == BRIEFS)[:, None], dye(cosmetics.AZURE_WHITE, np.clip(tone, 0, 5)), result)

        # Leather: grained, stitched along its edges, with a pale lily on each hip.
        grain = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898 + np.floor(rows / 2) * 78.233) * 43758.5453))[0]
        hide = 2 + shade + (grain > .82) - (grain < .14)
        about = np.degrees(np.arctan2(side, forward + .004))
        tone = np.where(line(np.mod(rows, 999) * 0 + np.abs(z - .9855 + .004 * np.maximum(0, 1 - about / 50)) - .0135) & (np.mod(column + deep, 4) > 0), 4, hide)
        result = np.where((stuff == BELT)[:, None], dye(cosmetics.AZURE_LEATHER, np.clip(tone, 0, 4)), result)
        # Its buckle is only painted, because the tops leave no room for more.
        wide, tall = side / .024, np.abs(z - .9815) / .0165
        size = np.maximum(wide, tall)
        buckle = (stuff == BELT) & (forward > 0)
        result = np.where((buckle & (size < 1.15))[:, None], dye(cosmetics.AZURE_LEATHER, np.zeros(len(p))), result)
        result = np.where((buckle & (size < 1) & ((size > .68) | (tall < .14)))[:, None], dye(cosmetics.AZURE_WHITE, 3 + (z > .9815) + (z > .990)), result)
        rim = cosmetics.plate_edge(q, guard_edges)
        tone = hide + ((z < .90) & (z > .86)) * 0
        tone = np.where(rim < .0045, 4, np.where(rim < .010, 1, np.where(line(rim - .0145) & (np.mod(column + deep + rows, 4) > 1), 4, tone)))
        tone = np.where((rim > .017) & (rim < .020), 0, tone)
        guard = dye(cosmetics.AZURE_LEATHER, np.clip(tone, 0, 4))
        u, v = np.radians(about - 68) * np.hypot(side, forward + .004), z - .880
        mark, under = azure_lily(u, v, .038), azure_lily(u - .003, v + .004, .038)
        guard = np.where((under & ~mark)[:, None], dye(cosmetics.AZURE_LEATHER, 0), guard)
        guard = np.where(mark[:, None], dye(cosmetics.AZURE_WHITE, 2 + (v > 0)), guard)
        result = np.where((stuff == GUARD)[:, None], guard, result)
        fold = np.abs(np.mod(turn, 45) - 22.5)
        tone = hide + (fold < 5) - (fold > 19)
        hem = np.interp(np.abs(np.mod(turn + 45, 90) - 45), (0, 22.5, 45), (.626, .640, .646))
        tone = np.where(z - hem < .0045, 4, np.where(z - hem < .010, 0, np.where(line(z - hem - .015) & (np.mod(column + deep, 4) > 0), 4, tone)))
        tone = np.where((z > .722) & (n[:, 2] > .2), 4, tone)
        result = np.where((stuff == CUFF)[:, None], dye(cosmetics.AZURE_LEATHER, np.clip(tone, 0, 4)), result)
        tone = np.where(line(z - .190) | line(z - .136), 4, np.where(np.abs(z - .163) < .010, 1 + line(z - .163), hide))
        tone = np.where((np.abs(z - .163) < .012) & (np.mod(column + deep, 9) < 2), 4, tone)
        result = np.where((stuff == STRAP)[:, None], dye(cosmetics.AZURE_LEATHER, np.clip(tone, 0, 4)), result)
        result = np.where((stuff == LINING)[:, None], dye(cosmetics.AZURE_LEATHER, np.zeros(len(p))), result)

        for own_ in (CLASP, CUISSE, SECOND, KNEE, FAN, SHINS, GREAVE, *range(SHOE, SHOE + 6)):
            here = stuff == own_
            if not here.any():
                continue
            tone, rim = azure_steel(p, n, edges[own_], .0045 if own_ >= SHOE else {CLASP: .004, FAN: .004, SECOND: .006, SHINS: .007}.get(own_, .009))
            inner = rim > .010
            cut = lambda where, t: np.where(where & inner, t, tone)
            off = side - middle_x
            if own_ < SHOE and own_ not in (FAN, CLASP):
                tone = cut(front & (np.abs(off) < .0022) & (n[:, 2] > -.6), 5)
            if own_ == CLASP:
                tone = np.where((rim > .006) & line(turn, 2.5), 5, tone)  # Too small for a lily: a plain ridge.
            elif own_ == CUISSE:
                tone = cut(front & azure_lily(off, z - .634, .036), 0)
            elif own_ == KNEE:
                tone = cut(front & azure_lily(off, z - .512, .034), 0)
                tone = cut(line(np.hypot(off / 1.0, z - .514) - .040) & front, 1)
            elif own_ == FAN:
                for hub, aside, size in hubs:
                    gap = q - np.array(hub)
                    a, b = gap @ np.array(aside), gap[:, 2]
                    near, angle = np.hypot(a, b) / size, np.degrees(np.arctan2(a, b))
                    close = np.linalg.norm(gap, axis=1) < .052 * size
                    tone = np.where(close & (np.abs(np.mod(angle, 60) - 30) < 6) & (near > .020) & (near < .034), 1, tone)
                    tone = np.where(close & (np.abs(near - .0185) < .0030 / size), 0, tone)
                    tone = np.where(close & (near < .005), 5, tone)
            elif own_ == GREAVE:
                tone = cut(front & azure_lily(off, z - .345, .046), 0)
                leaf = np.interp(z, (.205, .240, .285), (.002, .014, .002))
                tone = cut(front & (z > .205) & (z < .285) & line(np.abs(off) - leaf), 1)
                tone = cut((out > .6) & line(forward + .040), 0)
                tone = cut((out > .6) & (np.abs(forward + .034) < .003) & (np.mod(rows, 24) < 3), 5)
                tone = cut(line(z - .418), 1)
            elif own_ >= SHOE:
                tone = np.where((np.abs(side - np.interp(forward, [r[0] for r in shape], [r[1] for r in shape])) < .0022) & (n[:, 2] > .3), 5, tone)
            result = np.where(here[:, None], dye(cosmetics.KNIGHT_STEEL, np.clip(tone, 0, 5)), result)
        return np.round(result).astype(np.uint8)

    # second_skin() turns every open edge in to the skin with a quad that starts there.
    brief_edges = [(points[a], points[b]) for f in polygons if len(f) == 4 for a, b in [f[:2]]]
    return cloth.result(paint, exact=True)


# The lace of the tights, over and over: flowers (#) with a net (:) between them.
LACE = """
.##.##.:...:...:
###.###.:.:.:.:.
##.#.##..:...:..
..###...:.:.:.:.
##.#.##:...:...:
###.###.:.:.:.:.
.##.##...:...:..
:.:.:.:.:.:.:.:.
...:...:.##.##.:
:.:.:.:.###.###.
.:...:..##.#.##.
:.:.:.:...###...
...:...:##.#.##:
:.:.:.:.###.###.
.:...:...##.##..
:.:.:.:.:.:.:.:.
""".split()


def north_bands(p):
    """Her skirt's folds, from 0 on a ridge to 1 in a valley."""
    round_ = np.mod(np.degrees(np.arctan2(p[:, 0], p[:, 1] + .004)), 360) / 12
    return round_, np.abs(np.mod(round_, 2) - 1)


def northern_bodice():
    """A linen blouse with long, full sleeves, and a teal vest wrapped over it from her left shoulder, with an embroidered edge. Over both a laced
    leather corset and two belts, whose ends hang down over the skirt. Her skin stays under it."""
    cloth = Cloth()
    BLOUSE, VEST, LINING, TRIM, CORD, WRAP, LEATHER, STEEL, CORSET, CAP = range(10)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest, LETTERS = {"chest": 1}, "pqrstv"
    TURNS = (0, 21, 42, 68, 95, 124, 152, 180)

    def hips(z):
        spine = float(np.interp(z, (.965, 1.0, 1.025, 1.063, 1.095), (.12, .35, .55, .78, 1)))
        return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}

    # The torso in rings, from the front centre round to the back centre. Below the bust they follow her waist and hips.
    rows = {"top": (1.300, ((0, .099), (.036, .111), (.073, .116), (.114, .090)), chest),
            "bust": (1.262, ((0, .114), (.034, .123), (.070, .129), (.126, .094)), chest)}
    for name, z, out, own in (("low", 1.200, .006, {"chest": .8, "spine": .2}), ("rib", 1.155, .005, {"spine": .55, "chest": .45}), ("waist", 1.100, .004, {"spine": 1}), ("lap", 1.020, .006, hips(1.020)), ("hem", .930, .014, hips(.930)), ("tuck", .936, .007, hips(.936))):
        rows[name] = z, [cosmetics.waist(turn, z, out).to_2d() for turn in TURNS], own
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (0 if i in (0, 7) and len(spots) > 4 or i == 0 else x, y, z), weight)
    cloth.add("back6", (.080, -.128, 1.310), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.120, 1.308), chest)
    cloth.add("blade6", (.074, -.122, 1.262), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.112, 1.262), chest)
    for name, out in {"arm0q": (.004, .012, .010), "arm0r": (.004, 0, .014), "arm0s": (.004, -.008, .015), "arm0t": (.002, -.014, .008), "arm1p": (.006, .018, .002), "arm1q": (.014, .018, .010),
                      "arm1r": (.022, 0, .014), "arm1s": (.018, -.014, .012), "arm1t": (.004, -.018, 0), "arm2p": (.010, .016, 0), "arm2t": (.008, -.024, -.006), "arm2v": (.004, 0, -.006)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))
    for i, (at, weight) in enumerate((((0, .088, 1.322), chest), ((.030, .076, 1.350), chest), ((.060, .056, 1.380), chest), ((.084, .012, 1.398), held("clav2")),
                                      ((.098, -.050, 1.418), held("trap0")), ((.090, -.104, 1.408), held("trap1")), ((0, -.124, 1.372), chest))):
        cloth.add(f"neck{i}", at, weight)
        cloth.add(f"skin{i}", Vector(at) + Vector((-.010 if 2 < i < 6 else 0, -.022 if i < 3 else .020 if i > 4 else 0, -.010)), weight)
    for line in CHEST.strip().splitlines():
        cloth.face(line, VEST, (.02, -.010, 1.27))
    for high, low in (("low", "rib"), ("rib", "waist"), ("waist", "lap"), ("lap", "hem")):
        for i in range(7):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))
    for i in range(7):
        cloth.face(f"hem{i} hem{i + 1} tuck{i + 1} tuck{i}", LINING, (0, 0, 1.5))
    for i in range(6):
        cloth.face(f"neck{i} neck{i + 1} skin{i + 1} skin{i}", BLOUSE, cloth.points[f"neck{i}"] - Vector((0, 0, .1)))

    # The sleeves: full to the wrist, tied there, with leather wound over the end.
    def ring(name, source, by, towards=None, t=0.0, droop=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in LETTERS}
        core = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            if name + k not in cloth.points:
                cloth.add(name + k, p + (p - core).normalized() * (by * (1 if by < .015 else .80 + .30 * (p - core).normalized().x)) - Vector((0, 0, droop)), held(source + k))
        return core

    rings = {"arm2": ("arm2", .013), "full0": ("arm3", .010), "full1": ("arm4", .010), "full2": ("arm5", .014), "full3": ("arm5", .026, "arm6", .22), "full4": ("arm5", .024, "arm6", .40, .008), "tie": ("arm5", .011, "arm6", .42),
             "wrap0": ("arm5", .012, "arm6", .46), "wrap1": ("arm5", .012, "arm6", .70), "wrap2": ("arm5", .011, "arm6", .95), "wrist": ("arm5", .002, "arm6", .94)}
    middles = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5] + [ring(name, *spec) for name, spec in rings.items()]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, CAP, middles[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", BLOUSE, middles[1])
    names = list(rings)
    for i, (high, low) in enumerate(zip(names, names[1:]), 1):
        stuff = WRAP if high in ("wrap0", "wrap1", "wrap2") or low == "wrap0" else BLOUSE
        for a, b in zip(LETTERS, LETTERS[1:] + LETTERS[:1]):
            inside = (middles[i] + middles[i + 1]) / 2
            if low == "wrist":
                inside = middles[i] + (middles[i - 1] - middles[i])
            elif low == "tie":
                inside = middles[i] + (middles[i - 1] - middles[i]) * .5
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, inside)
    cloth.clear(VEST, 1.085, 1.29, .004, arms=False)
    cloth.clear(VEST, 1.28, 1.40, .007, arms=False)

    # A frill round each shoulder. It starts flat on the shoulder, and falls over the top of the sleeve.
    seam = [cloth.points["arm1" + k].copy() for k in "pqrst"]
    above = [cloth.points[name].copy() for name in ("arm1p", "arm0q", "arm0r", "arm0s", "arm0t")]
    COLUMNS = 15

    def frill(r, c):
        t = c / (COLUMNS - 1) * 4
        i = min(int(t), 3)
        at, core = seam[i].lerp(seam[i + 1], t - i), middles[0]
        away = Vector((max(at.x - core.x, .012), at.y - core.y, 0)).normalized()
        end = min(1, .25 + 2.4 * min(c, COLUMNS - 1 - c) / (COLUMNS - 1))
        if r == 0:
            spot = at.lerp(above[i].lerp(above[i + 1], t - i), .75)
            spot += (spot - Vector((.075, -.045, 1.300))).normalized() * .009
        else:
            spot = at + away * ((.009, .019, .031)[r - 1] * end + .005 * (r - 1) * (-1) ** c) + Vector((0, 0, (.007, -.011, -.034)[r - 1] * end))
        return spot, spot - away * .004 - Vector((0, 0, .004))

    def frill_held(r, c):
        k = "pqrst"[round(c / (COLUMNS - 1) * 4)]
        return held("arm0" + k if r == 0 and k != "p" else "arm1" + k) if r < 2 else {"shoulder": .55, "upper_arm": .45}

    cosmetics.sheet_of(cloth, "frill", 4, COLUMNS, frill, frill_held, BLOUSE, BLOUSE, lambda at: middles[0] - Vector((0, 0, .06)))

    # The neckline's little bow.
    knot = cloth.points["neck0"] + Vector((0, .005, .002))
    for name, x, y, z in (("mid0", 0, .003, .005), ("mid1", 0, .003, -.006), ("loop0", .024, .004, .010), ("loop1", .026, .004, -.008), ("loop2", .014, .012, .001),
                          ("end0", .002, .004, -.003), ("end1", .010, .004, -.003), ("end2", .017, .018, -.040), ("end3", .010, .019, -.042)):
        cloth.add(name, knot + Vector((x, y, z)), chest)
    for line in ("mid0 loop0 loop2", "loop0 loop1 loop2", "loop1 mid1 loop2", "mid1 mid0 loop2", "end0 end1 end2 end3"):
        cloth.face(line, CORD, (.012, 0, 1.25))
    cloth.mirror()

    order = {n: i for i, n in enumerate(cloth.points)}
    bodice = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f, own in zip(cloth.polygons, cloth.stuff) if own in (VEST, CAP)])
    called, polygons = list(cloth.points), [f for f, own in zip(cloth.polygons, cloth.stuff) if own in (VEST, CAP)]

    def riding(index, at):
        """Moves like the piece of the vest under it."""
        near = {n: 1 / ((cloth.points[n] - at).length + .004) for n in polygons[index]}
        total = {}
        for n, w in near.items():
            for bone, own in cloth.weights[n].items():
                total[bone] = total.get(bone, 0) + own * w
        most = sorted(total.items(), key=lambda own: -own[1])[:4]
        return {bone: w / sum(w for _, w in most) for bone, w in most}

    # The edge of the vest is a sash: from the right of her waist over her left shoulder, and down across her back to the corset again.
    line = ((.032, 1.172), (.010, 1.205), (-.013, 1.240), (-.036, 1.275), (-.059, 1.310), (-.081, 1.343))
    EDGE_Z, EDGE_X = [z for _, z in line], [x for x, _ in line]
    route = [(Vector((x, .10, z)), Vector((0, 1, 0))) for x, z in line]  # Near each spot, and outwards from there.
    route += [(Vector(at), Vector(way).normalized()) for at, way in (((-.099, .040, 1.370), (0, .9, .5)), ((-.110, .012, 1.388), (0, .5, .9)), ((-.117, -.018, 1.400), (0, .15, 1)), ((-.119, -.050, 1.410), (0, -.05, 1)),
                                                                    ((-.116, -.082, 1.402), (0, -.3, 1)), ((-.108, -.106, 1.385), (0, -.75, .7)), ((-.094, -.120, 1.355), (0, -1, .25)))]
    route += [(Vector((x, -.10, z)), Vector((0, -1, 0))) for x, z in ((-.076, 1.318), (-.056, 1.280), (-.036, 1.242), (-.017, 1.205), (.003, 1.168))]
    hits = [(bodice.ray_cast(at + way * .12, -way), way) for at, way in route]
    spots, weights = [], []
    for i, ((hit, normal, index, _), way) in enumerate(hits):
        beside = [hits[k][1] for k in (max(i - 1, 0), i, min(i + 1, len(hits) - 1))]
        normal = sum(beside, Vector()).normalized()
        run = hits[min(i + 1, len(hits) - 1)][0][0] - hits[max(i - 1, 0)][0][0]
        across = run.cross(normal).normalized() * .0285
        ends = []
        for side_ in (-1, 1):
            beside = bodice.ray_cast(hit + across * side_ + normal * .08, -normal)[0]
            ends.append(beside if beside and abs((beside - hit).dot(normal)) < .03 else hit + across * side_)
        middle = (ends[0] + ends[1]) / 2
        middle += normal * max(0, (hit - middle).dot(normal))
        spots.append([middle, (ends[1] - ends[0]).normalized() * .0285, normal])
        weights.append(riding(index, hit))
    for i in [k for k in range(len(spots) - 1)] * 3:  # Everywhere at least this far off the vest, also between its rows.
        for t in np.linspace(0, 1, 9):
            middle, half, normal = (spots[i][k].lerp(spots[i + 1][k], t) for k in range(3))
            normal = normal.normalized()
            for u in np.linspace(-1, 1, 9):
                at = middle + half * u
                under = bodice.ray_cast(at + normal * .06, -normal, .09)[0]
                short = .008 - (at - under).dot(normal) if under else 0
                if short > 0:
                    spots[i][0] += spots[i][2] * short * (1 - t)
                    spots[i + 1][0] += spots[i + 1][2] * short * t
    cosmetics.ribbon(cloth, "trim", TRIM, spots, weights, .020)
    trim = [at for at, *_ in spots]

    # The corset, closed in front with a lace, and two belts over the seam with the skirt.
    belts = lambda middle, tilt, more: lambda turn, up, out: cosmetics.waist(turn, middle + up + tilt * math.sin(math.radians(turn + 20)), out + more)
    corset = belts(1.108, 0, .007)
    for r, (up, out) in enumerate(((.053, -.008), (.052, .006), (.020, .004), (-.020, .005), (-.052, .007), (-.053, -.008))):
        for k in range(32):
            turn = k * 11.25
            dip = .012 * max(0, math.cos(math.radians(turn))) ** 3 * (1 if r < 2 else -1 if r > 3 else 0)
            at = corset(turn, up + dip, out)
            cloth.add(f"corset{r}_{k}", at, hips(at.z) if at.z < 1.1 else {"spine": 1 - (at.z - 1.1) * 5, "chest": (at.z - 1.1) * 5} if at.z > 1.101 else {"spine": 1})
    for r in range(5):
        for k in range(32):
            j = (k + 1) % 32
            z = (cloth.points[f"corset{r}_{k}"].z + cloth.points[f"corset{r + 1}_{k}"].z) / 2
            cloth.face(f"corset{r}_{k} corset{r}_{j} corset{r + 1}_{j} corset{r + 1}_{k}", CORSET, (0, 0, z + (-.15, 0, 0, 0, .15)[r]))
    for r in (1, 4):
        cloth.edges.setdefault(CORSET, []).extend((cloth.points[f"corset{r}_{k}"].copy(), cloth.points[f"corset{r}_{(k + 1) % 32}"].copy()) for k in range(32))
    upper, lower = belts(1.030, .006, .009), belts(.962, -.022, .014)
    around = lambda at: hips(at.z)
    cosmetics.belt(cloth, "upper", LEATHER, upper, around, .019, .006)
    cosmetics.belt(cloth, "lower", LEATHER, lower, around, .024, .007)
    away = lambda turn: Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
    for title, place, turn, wide, tall in (("one", upper, -24, .024, .027), ("two", lower, -22, .028, .032)):
        at = place(turn, 0, .011)
        cosmetics.north_buckle(cloth, title, STEEL, at, away(turn), (0, 0, 1), wide, tall, hips(at.z))

    # Three ends hang over the skirt at her left, each with a pointed steel tip.
    for k, (turn, end, wide, lift) in enumerate(((-8, .640, .019, .022), (-25, .560, .021, .029), (-42, .600, .019, .022))):
        flat = Vector((math.cos(math.radians(turn)), -math.sin(math.radians(turn)), 0))
        levels = [.955, .955 - (.955 - end) * .36, .955 - (.955 - end) * .68, end + .045, end + .022, end]
        hang = [lower(turn, -.010, .006)] + [northern_drape(turn, z, lift) for z in levels[1:]]
        cloth.strip(f"northend{k}", [hang[i] for i in (0, 1, 2, 5)])
        cosmetics.ribbon(cloth, f"end{k}_", [LEATHER] * 3 + [STEEL] * 2, [(at, flat * w, away(turn)) for at, w in zip(hang, (wide, wide, wide, wide, wide * .9, .002))], [{f"northend{k}_{i}": 1} for i in (0, 1, 2, 2, 2, 2)], .007)

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        shade = (n[:, 2] > .35).astype(int) - (n[:, 2] < -.40)
        pleat = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898) * 43758.5453))[0]
        # Linen: gathered at the shoulder and above the wrist.
        linen = 4 - cosmetics.threads(column, deep, rows) + shade
        arm = (stuff == BLOUSE) & (side > .115)
        linen = np.where(arm & (z > 1.255) & (z < 1.32) & (pleat > .6), 3, linen)
        linen = np.where(arm & (z < 1.03) & (pleat > .55), 2, linen)
        linen = np.where(arm & (np.mod(rows + np.floor(column * .7), 13) < 1) & (z < 1.20) & (z > 1.06), 3, linen)
        linen = np.where((stuff == VEST) & (forward > 0) & (z < 1.345) & (np.mod(column, 4) == 0) & (pleat > .35), 3, linen)
        # The vest covers her left side in front, and her back.
        edge = np.interp(z, EDGE_Z, EDGE_X)
        teal = np.where(forward > -.035, p[:, 0] < edge, True) | (z < 1.10)
        wool = 2 + shade - cosmetics.threads(column, deep, rows)
        wool = np.where((forward < 0) & (np.abs(side - np.interp(z, (1.1, 1.3), (.050, .078))) < .0042), 1, wool)
        wool = np.where((stuff == CAP) & (np.abs(z - 1.352) < .004), 1, wool)
        cloth_ = np.where(teal[:, None], cosmetics.dye(cosmetics.NORTH_TEAL, wool), cosmetics.dye(cosmetics.NORTH_CREAM, np.where((stuff == VEST) & (forward > 0) & (p[:, 0] - edge < .034) & (p[:, 0] > edge), 2, linen)))
        # Silver thread on a darker band.
        far, where = cosmetics.along(p, trim)
        band = np.where(cosmetics.north_beads(far + .029, where, True)[:, None], cosmetics.dye(cosmetics.NORTH_THREAD, 1 + (n[:, 1] > .3)), cosmetics.dye(cosmetics.NORTH_TEAL, np.full(len(p), 1)))
        slant = np.mod(np.floor((z * .9 + (side * .5 + forward * .4)) * cosmetics.DENSITY), 5)
        wrap = cosmetics.dye(cosmetics.NORTH_WRAP, 2 + shade - 2 * (slant == 0) + (slant == 3))
        # The corset: boned, and laced over a gap in front.
        bone = np.mod(np.degrees(np.arctan2(p[:, 0], forward)) + 10, 20)
        stay = cosmetics.north_leather(p, n, cloth.edges[CORSET]) - 1 + (bone < 3) * (np.abs(p[:, 0]) > .040)
        laced, inside = (forward > .03) & (side < .0315), side < .0235
        stay = np.where(laced, 0, stay)
        hide = cosmetics.dye(cosmetics.NORTH_LEATHER, np.maximum(stay, 0))
        lace = cosmetics.drawn("##..## .####. ..##.. .####. ##..## ##..##".split(), np.floor(p[:, 0] * cosmetics.DENSITY) + 3, np.mod(rows, 6))
        hide = np.where((laced & inside & lace)[:, None], cosmetics.dye(cosmetics.NORTH_CREAM, np.full(len(p), 2)), hide)
        hide = np.where((laced & ~inside)[:, None], cosmetics.dye(cosmetics.NORTH_LEATHER, 3 + (np.mod(rows, 4) == 0)), hide)
        result = np.where(((stuff == VEST) | (stuff == CAP))[:, None], cloth_, cosmetics.dye(cosmetics.NORTH_CREAM, linen))
        for own, color in ((LINING, cosmetics.dye(cosmetics.NORTH_TEAL, np.zeros(len(p)))), (TRIM, band), (CORD, cosmetics.dye(cosmetics.NORTH_LEATHER, 1 + shade)), (WRAP, wrap), (CORSET, hide),
                           (LEATHER, cosmetics.dye(cosmetics.NORTH_LEATHER, cosmetics.north_leather(p, n, cloth.edges[LEATHER]))), (STEEL, cosmetics.dye(cosmetics.NORTH_STEEL, cosmetics.north_steel(p, n)))):
            result = np.where((stuff == own)[:, None], color, result)
        return result

    return cloth.result(paint)


def northern_drape(turn, z, out=0.0, folded=True):
    """Where her linen underskirt hangs, by degrees from the front. Straight between its folds, which are 12 degrees apart."""
    if not hasattr(northern_drape, "figure"):
        northern_drape.figure = azure_figure({"hips", "spine", "thigh"})

    def fold(k):
        way, high = Vector((math.sin(math.radians(k * 12)), math.cos(math.radians(k * 12)), 0)), max(z, .900)
        near = max(((northern_drape.figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.0 else (high, high - .02)))
        flare = float(np.interp(.960 - z, (.14, .28, .50, .78), (0, .014, .050, .092)))
        deep = (.5 - k % 2 + .3 * math.sin(k % 30 * 2.7)) * float(np.interp(z, (.18, .80, .95), (.032, .009, .001)))
        return Vector((0, -.004, z)) + way * (near + .004 + flare + (deep if folded else 0))

    k = math.floor(turn / 12)
    at = fold(k).lerp(fold(k + 1), turn / 12 - k)
    return at + Vector((at.x, at.y + .004, 0)).normalized() * out


def northern_skirt():
    """A long teal skirt, open at her left over a longer linen one, with silver embroidery along its edge and hem, over soft tall boots."""
    cloth = Cloth()
    TEAL, LINEN, LINING, STOCKING, BOOT, SOLE, BAND = range(7)
    JOINTS = (.930, .690, .450, .215)

    def weight(turn, z):
        spine = float(np.interp(z, (.965, 1.0), (.12, .35)))
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        if not loose:
            return {"hips": 1 - spine, "spine": spine}
        result = {"hips": 1 - loose} if loose < 1 else {}
        a, b = (float(np.interp(z, (JOINTS[k] - .055, JOINTS[k] + .055), (1, 0))) for k in (1, 2))
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            for part, w in enumerate((1 - a, a * (1 - b), a * b)):
                if own * w * loose > .001:
                    result[f"skirt{strip}_{part}"] = own * w * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [northern_drape(k * 36, z, .006, False) for z in JOINTS])
    sway = lambda at: float(np.interp(at.z, (.18, .70), (.009, 0)))
    centre = lambda at: Vector((0, -.004, at.z))

    def piece(title, levels, where, count, out, stuff):
        def place(r, c):
            turn = where(r, c)
            hidden = title == "linen" and -12 <= (turn + 90) % 360 - 90 <= 250  # Under the wool, so well inside it.
            at = northern_drape(turn, levels[r], -.007 if hidden and levels[r] > .26 else .003 if title == "linen" and levels[r] > .88 else out * float(np.interp(levels[r], (.80, .95), (1, .75))))
            return at, at + (centre(at) - at).normalized() * .005

        cosmetics.sheet_of(cloth, title, len(levels), count, place, lambda r, c: weight(where(r, c), levels[r]), stuff, LINING, centre, sway)

    # The linen goes all the way round, and meets behind under the wool.
    piece("linen", (1.000, .975, .950, .890, .780, .640, .490, .340, .235, .185), lambda r, c: 180 + c * 12, 31, 0, LINEN)
    LEVELS = (1.002, .975, .950, .890, .780, .640, .490, .360, .268)
    START, STOP = (lambda z: float(np.interp(z, (.268, .950), (-32, -38)))), (lambda z: float(np.interp(z, (.268, .950), (-88, -76))))
    turns = list(range(-24, 265, 12))
    piece("wool", LEVELS, lambda r, c: START(LEVELS[r]) if c == 0 else 360 + STOP(LEVELS[r]) if c == len(turns) + 1 else turns[c - 1], len(turns) + 2, .008, TEAL)
    edge = [cloth.points[f"wool{r}_0"].copy() for r in range(len(LEVELS))]
    hem = [cloth.points[f"wool{len(LEVELS) - 1}_{c}"].copy() for c in range(len(turns) + 2)]
    # The waistband goes on up from there, close enough to her to stay under the corset.
    rows = ((.994, 0), (1.005, .001), (1.034, 0), (1.033, -.005))
    for r, (z, out) in enumerate(rows):
        for c in range(30):
            cloth.add(f"band{r}_{c}", northern_drape(c * 12, z, out + (0, .002, .006, .006)[r] * max(0, math.cos(math.radians(min(abs(c * 12 - 140), abs(c * 12 - 220)) * 2))) ** 2 * (60 < c * 12 < 300), False), waistband_weight(z))  # Further out over the hollows behind.
    for r in range(3):
        for c in range(30):
            d = (c + 1) % 30
            cloth.face(f"band{r}_{c} band{r}_{d} band{r + 1}_{d} band{r + 1}_{c}", BAND, (0, -.004, .9 if r == 2 else 1.01))
    skirt = cloth

    cloth = Cloth()
    shoe(cloth, {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
                 "low": (.165, ((.066, .019), (.083, -.024), (.069, -.065), (.045, -.071), (.021, -.065), (.006, -.028), (.029, .022)), body.SHIN),
                 "mid": (.270, ((.074, .014), (.094, -.033), (.078, -.082), (.049, -.089), (.020, -.082), (.003, -.043), (.031, .022)), body.SHIN),
                 "calf": (.350, ((.084, .016), (.106, -.038), (.084, -.096), (.052, -.104), (.020, -.097), (.001, -.044), (.030, .026)), body.SHIN),
                 "rim": (.348, ((.074, .000), (.092, -.040), (.074, -.084), (.052, -.090), (.031, -.086), (.007, -.044), (.036, .009)), body.SHIN)}, BOOT, SOLE)
    cloth.clear(BOOT, .03, .34, .004)
    stockings(cloth, STOCKING, .340)
    cloth.mirror()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        chance = lambda lock, seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        round_, valley = north_bands(p)
        strand = np.floor(round_ * 3)
        fold = 3 - cosmetics.threads(column, deep, rows)
        fold = np.where((valley < .20) & (z < .88), 4, fold)
        fold = np.where((valley > .76) & (z > .20 + .22 * chance(strand, 3)), 2, fold)
        fold = np.where((valley > .90) & (z > .30), 1, fold)
        fold = np.where((z > .960 - .100 * chance(strand, 9)) & (chance(strand, 5) > .5), 1, fold)
        # The wool, with its embroidery: crossing strands round the hem, a fir branch up the open edge.
        wool = cosmetics.dye(cosmetics.NORTH_TEAL, fold)
        _, along_ = cosmetics.along(p, hem)
        beside, height = cosmetics.along(p, edge)
        corner = beside < .066
        knot = cosmetics.drawn(cosmetics.NORTH_KNOT, np.floor(along_ * cosmetics.DENSITY), np.floor((z - .280) * cosmetics.DENSITY)) & ~corner
        fir = cosmetics.north_beads(beside - .004, height)
        wool = np.where(((z < .380) & ~corner | corner)[:, None], cosmetics.dye(cosmetics.NORTH_TEAL, np.minimum(fold, 2) - (valley > .8)), wool)
        wool = np.where((knot | fir)[:, None], cosmetics.dye(cosmetics.NORTH_THREAD, 2 - (valley > .85).astype(int)), wool)
        linen = np.where((z > .222) & (z < .231), 2, fold + 1)
        linen = np.where((z < .222) & (chance(np.floor(round_ * 6), 7) > .55), 3, linen)
        boot = 2 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        boot = np.where((np.mod(rows + np.floor(side * 60), 9) == 0) & (z > .10) & (z < .24) & (n[:, 1] < .5), 1, boot)
        boot = np.where((np.floor((forward - .110) * cosmetics.DENSITY + .5) == 0) & (z > .024) & (z < .072) | (z > .326), 1, boot)
        boot = np.where((column == 6) & (n[:, 1] > .2) & (z > .08), 1, boot)
        up = np.floor((z - 1.003) * cosmetics.DENSITY)
        bead = (up == 2) & (np.mod(np.floor(round_ * 3), 3) != 0)
        band = np.where(bead[:, None], cosmetics.dye(cosmetics.NORTH_THREAD, np.full(len(p), 2)), cosmetics.dye(cosmetics.NORTH_TEAL, np.select([up <= 0, up >= 3], [0, 3], 1)))
        result = wool
        for own, color in ((BAND, band), (LINEN, cosmetics.dye(cosmetics.NORTH_CREAM, linen)), (LINING, cosmetics.dye(cosmetics.NORTH_CREAM, 1 + (z < .3))), (STOCKING, cosmetics.dye(cosmetics.NORTH_TEAL, 2 - (np.mod(column + deep, 3) == 0))), (BOOT, cosmetics.dye(cosmetics.NORTH_BOOT, boot)), (SOLE, cosmetics.dye(cosmetics.NORTH_BOOT, np.zeros(len(p))))):
            result = np.where((stuff == own)[:, None], color, result)
        return result

    return cloth.result(paint)


def laced_shorts():
    """Washed black denim cutoff shorts with a double-row grommet belt, layered silver chains and cross charms, dark sheer floral lace tights, and chunky platform multi-buckle boots."""
    THICK = .0035
    called = {i: name for name, i in body.points.items()}
    wanted = {f"navel_edge{i}" for i in range(14)} | {f"navel{i}" for i in range(7)} | {f"smooth_edge{i}" for i in range(14, 21)}
    chosen = [tuple(f) for f in body.faces if all(called[v] in wanted or called[v].startswith(("band", "side", "groin", "seat", "fork", "top")) or called[v] in ["hem" + k for k in "abcdefg"] for v in f)]
    edge = []

    def reshape(points, weights):
        for name, at in points.items():  # Smooth over hollows so denim hugs tightly.
            if at.x == 0 and at.y < -.05 and at.z > .875 and at.z < 1.00:
                at.y = min(at.y, -.108 if at.z < .985 else -.094)
        for name, y in (("seat0i", -.113), ("seat1i", -.115), ("seat2i", -.111), ("seat3i", -.102), ("groin0", .105), ("fork0", .082), ("fork1", .084)):
            points[name].y = y
        # Micro cutoff hem: sits right under the crotch (fork3=0.862) and angles up toward the outer hips.
        ends = {"a": (.858, .852), "b": (.880, .876), "c": (.896, .892), "d": (.878, .874), "e": (.854, .848), "f": (.848, .842), "g": (.850, .846)}
        for i, (k, (middle, end)) in enumerate(ends.items()):
            top, smooth, hem = points["top" + k], points[f"smooth_edge{14 + i}"], points["hem" + k]
            wide = Vector((hem.x - .080, hem.y, 0)).normalized() * (.001 if k in "fg" else .003)
            top.z = {"c": .902}.get(k, top.z)
            for at, z, by in ((smooth, middle, .5), (hem, end, 1)):
                at.x, at.y = (top.x + hem.x) / 2 + wide.x * by, (top.y + hem.y) / 2 + wide.y * by
                at.x, at.z = max(at.x, .003), z
        # Behind, hang more from hips than thighs so raising a leg doesn't pull the hem under.
        for names, share in ((("seat2i", "seat2s", "seat2d", "seat2h"), .28), (("seat3i", "seat3s", "seat3d", "seat3h"), .34), (("seat4i", "seat4s", "seat4d"), .36), (("tope", "topd"), .38),
                             (("smooth_edge17", "smooth_edge18"), .40), (("hemd", "heme"), .42), (("topf", "smooth_edge19", "hemf"), .60)):
            for name in names:
                weights[name] = {"hips": 1 - share, "thigh": share}
        edge.extend(tuple(points["hem" + k]) for k in ends)

    points, polygons, weights = second_skin(chosen, THICK, reshape, .890, "side1")
    edge.append(edge[0])

    cloth = Cloth()
    TIGHTS, BOOT, SOLE, STRAP, BUCKLE, CHAIN = range(6)

    # The sheer tights are her own legs, polygon for polygon, and take their place: def.tres hides Legs. So no skin can come through,
    # however far she bends. The skin between the lace is see-through paint: see ON_SKIN.
    tights_faces = [tuple(f) for i, f in enumerate(body.faces) if (i in body.boxer_faces or any({"thigh", "shin"} & set(body.weights[v]) for v in f)) and max(body.verts[v].z for v in f) > .355]
    t_points, t_polygons, t_weights = second_skin(tights_faces, 0, lambda _p, _w: None, 0.0, "midc")
    t_offset = len(points)
    points += t_points
    weights += t_weights
    polygons += [tuple(i + t_offset for i in f) for f in t_polygons]

    # Raised 3D front double-prong rectangular belt buckle, tilted slightly to match her belly contour.
    bx, bz0, bz1, by0, by1 = .029, 1.012, 1.062, .103, .098
    for tag, d in (("f", .008), ("b", 0.0)):
        cloth.add(f"bk0{tag}", (0.0, by0 + d, bz0), {"hips": 1})
        cloth.add(f"bk1{tag}", (bx, by0 + d, bz0), {"hips": 1})
        cloth.add(f"bk2{tag}", (bx, by1 + d, bz1), {"hips": 1})
        cloth.add(f"bk3{tag}", (0.0, by1 + d, bz1), {"hips": 1})
    cloth.face("bk0f bk1f bk2f bk3f", BUCKLE, (0, 0, 1.037))
    cloth.face("bk1f bk1b bk2b bk2f", BUCKLE, (0, .100, 1.037))
    cloth.face("bk2f bk2b bk3b bk3f", BUCKLE, (.015, .100, 1.026))
    cloth.face("bk0f bk0b bk1b bk1f", BUCKLE, (.015, .100, 1.050))

    # Chunky mid-calf platform boots with wide shaft & thick lug sole.
    shaft = {
        "ankle": (.118, ((.070, .048), (.086, -.016), (.073, -.072), (.046, -.081), (.020, -.072), (.005, -.020), (.024, .050)), body.FOOT),
        "low": (.172, ((.068, .026), (.084, -.024), (.070, -.068), (.045, -.074), (.021, -.068), (.006, -.028), (.028, .028)), body.SHIN),
        "mid": (.272, ((.076, .020), (.096, -.033), (.080, -.082), (.048, -.090), (.020, -.082), (.002, -.042), (.030, .026)), body.SHIN),
        "calf": (.368, ((.086, .018), (.108, -.040), (.087, -.098), (.052, -.107), (.020, -.099), (.001, -.044), (.031, .028)), body.SHIN),
        "fold": (.396, ((.090, .022), (.113, -.040), (.091, -.102), (.052, -.112), (.018, -.103), (.001, -.044), (.029, .032)), body.SHIN),
        "rim": (.388, ((.075, .000), (.093, -.041), (.076, -.086), (.052, -.093), (.030, -.088), (.006, -.044), (.035, .010)), body.SHIN),
    }
    shoe(cloth, shaft, BOOT, SOLE, thick=.044, lift=.022)

    # Three proud 3D buckle straps wrapping the boot shaft.
    def ring_at(z):
        if z <= .172:
            t = (z - .118) / (.172 - .118)
            a, b = shaft["ankle"][1], shaft["low"][1]
        elif z <= .272:
            t = (z - .172) / (.272 - .172)
            a, b = shaft["low"][1], shaft["mid"][1]
        else:
            t = (z - .272) / (.368 - .272)
            a, b = shaft["mid"][1], shaft["calf"][1]
        return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]

    for si, (zc, half) in enumerate(((.148, .014), (.236, .015), (.334, .016))):
        held = body.FOOT if zc < .16 else body.SHIN
        center = Vector((.048, -.032, zc))
        for tag, z, out in (("in0", zc - half, 0.0), ("out0", zc - half, .0065), ("out1", zc + half, .0065), ("in1", zc + half, 0.0)):
            for i, (rx, ry) in enumerate(ring_at(z)):
                way = Vector((rx - center.x, ry - center.y, 0)).normalized()
                cloth.add(f"st{si}_{tag}{i}", (max(.001, rx + way.x * out), ry + way.y * out, z), held)
        for i in range(7):
            k = (i + 1) % 7
            cloth.face(f"st{si}_in0{i} st{si}_in0{k} st{si}_out0{k} st{si}_out0{i}", STRAP, center + Vector((0, 0, .08)))
            cloth.face(f"st{si}_out0{i} st{si}_out0{k} st{si}_out1{k} st{si}_out1{i}", STRAP, center)
            cloth.face(f"st{si}_out1{i} st{si}_out1{k} st{si}_in1{k} st{si}_in1{i}", STRAP, center + Vector((0, 0, -.08)))

    cloth.clear(BOOT, .04, .385, .004)
    order = {name: len(points) + k for k, name in enumerate(cloth.points)}
    points += cloth.points.values()
    weights += [{bone.removesuffix("_r"): w for bone, w in held.items()} for held in cloth.weights.values()]
    polygons += [tuple(order[name] for name in f) for f in cloth.polygons]

    # Mirror the symmetrical shorts, tights, belt buckle, and boots manually so we can add asymmetric chains & cross charms.
    # cosmetics.build() calls body.on_side(w, "_r") on every vertex when mirror=False, so suffix left-side (-X) limb bones
    # with "_l" explicitly (which on_side leaves untouched) and keep right-side (+X) unsuffixed or "_r".
    mirrored = []
    for i, p in enumerate(list(points)):
        x, y, z = p
        has_limb = any(b.removesuffix("_r").removesuffix("_l") in body.LIMBS for b in weights[i])
        if abs(x) < 1e-5 and not has_limb:
            mirrored.append(i)
        else:
            mirrored.append(len(points))
            points.append(Vector((-x, y, z)))
            weights.append(body.on_side(weights[i], "_l"))
    polygons += [tuple(mirrored[i] for i in reversed(f)) for f in polygons]

    # Helper to add asymmetric 3D metallic chain strips & cross charms in front of the shorts.
    chain_pts = []  # Sample points along chain ribbons so paint() always colors them bright hardware.
    cross_boxes = []  # (cx, cy, cz, arm_w, h) for hanging cross charms.

    def add_chain(tag, path, width=.0048, depth=.0045):
        n = len(points)
        for i, (cx, cy, cz) in enumerate(path):
            chain_pts.append((cx, cy, cz))
            held = {"hips": 1.0} if cz > .89 else {"hips": .72, "thigh_r" if cx >= 0 else "thigh_l": .28}
            # Perpendicular in XZ for ribbon width.
            if i < len(path) - 1:
                dx, dz = path[i + 1][0] - cx, path[i + 1][2] - cz
            else:
                dx, dz = cx - path[i - 1][0], cz - path[i - 1][2]
            ln = max(math.hypot(dx, dz), 1e-5)
            nx, nz = -dz / ln * width, dx / ln * width
            points.extend([
                Vector((cx - nx, cy + depth, cz - nz)),
                Vector((cx + nx, cy + depth, cz + nz)),
                Vector((cx + nx, cy, cz + nz)),
                Vector((cx - nx, cy, cz - nz)),
            ])
            weights.extend([held] * 4)
        for i in range(len(path) - 1):
            a, b = n + i * 4, n + (i + 1) * 4
            polygons.extend([
                (a, a + 1, b + 1, b),
                (a + 2, a + 3, b + 3, b + 2),
                (a + 1, a + 2, b + 2, b + 1),
                (a + 3, a, b, b + 3),
            ])

    def add_cross(cx, cy, cz, wide=.013, tall=.030, bar_z=.006):
        """Small 3D hanging gothic cross charm facing +Y."""
        cross_boxes.append((cx, cy, cz, wide, tall))
        held = {"hips": .70, "thigh_r" if cx >= 0 else "thigh_l": .30}
        def box(x0, x1, z0, z1, y0, y1):
            b = len(points)
            points.extend([
                Vector((x0, y1, z0)), Vector((x1, y1, z0)), Vector((x1, y1, z1)), Vector((x0, y1, z1)),
                Vector((x0, y0, z0)), Vector((x1, y0, z0)), Vector((x1, y0, z1)), Vector((x0, y0, z1)),
            ])
            weights.extend([held] * 8)
            polygons.extend([
                (b, b + 1, b + 2, b + 3),
                (b + 5, b + 4, b + 7, b + 6),
                (b + 1, b + 5, b + 6, b + 2),
                (b + 4, b, b + 3, b + 7),
                (b + 3, b + 2, b + 6, b + 7),
                (b + 4, b + 5, b + 1, b),
            ])
        hw, ht = .0038, tall * .5
        box(cx - hw, cx + hw, cz - ht, cz + ht, cy, cy + .005)
        box(cx - wide, cx + wide, cz + bar_z - .0038, cz + bar_z + .0038, cy, cy + .005)

    # Upper draped chain from left hip belt loop across the front to the right hip belt loop.
    upper_chain = [
        (-.074, .088, 1.012), (-.050, .112, .974), (-.018, .122, .950),
        (.024, .121, .952), (.064, .108, .976), (.092, .082, 1.010),
    ]
    add_chain("upper", upper_chain)
    # Lower asymmetric swag chain draped across the viewer's left (character's right thigh, +X).
    lower_chain = [
        (.098, .072, 1.008), (.100, .106, .940), (.082, .120, .886),
        (.050, .124, .862), (.020, .124, .878), (-.008, .123, .944),
    ]
    add_chain("lower", lower_chain)
    # Vertical straight hanging chain drops on both sides of the hips/thighs.
    add_chain("drop_r", [(-.068, .092, 1.010), (-.076, .112, .936), (-.080, .112, .850), (-.081, .108, .766)], width=.0042)
    add_chain("drop_l", [(.120, .048, 1.008), (.136, .054, .934), (.144, .052, .850), (.146, .048, .770)], width=.0042)
    # Three hanging gothic cross charms matching the reference layout.
    add_cross(.056, .122, .932, wide=.010, tall=.026, bar_z=.004)  # Small cross on upper chain.
    add_cross(.014, .124, .846, wide=.013, tall=.032, bar_z=.005)  # Ornate cross on lower swag.
    add_cross(.084, .122, .860, wide=.012, tall=.028, bar_z=.005)  # Second cross on lower swag.

    # Sample chain segments densely for crisp hardware painting without bleeding onto denim.
    chain_samples = []
    for path in (upper_chain, lower_chain, [(-.068, .092, 1.010), (-.076, .112, .936), (-.080, .112, .850), (-.081, .108, .766)], [(.120, .048, 1.008), (.136, .054, .934), (.144, .052, .850), (.146, .048, .770)]):
        for a, b in zip(path, path[1:]):
            va, vb = np.array(a), np.array(b)
            for t in np.linspace(0, 1, 9):
                chain_samples.append(va + (vb - va) * t)
    chain_samples = np.array(chain_samples)

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .35, n[:, 1] < -.35
        round_ = np.where(front | back, column, deep)
        shade = (n[:, 2] > .42).astype(int) - (n[:, 2] < -.35).astype(int)
        near = lambda a, b: np.hypot(
            side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / max(math.dist(a, b) ** 2, 1e-8), 0, 1)) * (b[0] - a[0]),
            z - a[1] - t * (b[1] - a[1]),
        )
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]

        # --- Washed black distressed denim cutoff shorts ---
        thigh_ang = np.arctan2(forward + .004, side - .078)
        hem_cut = .842 + .050 * np.clip(np.cos(thigh_ang), 0.0, 1.0) ** 1.15
        # Subtle denim twill/washed mottling (brighter faded patches down the front thighs & seat).
        wash = chance(np.floor(column / 2), np.floor(rows / 2))
        denim = 2 + shade + (wash > .62).astype(int) - cosmetics.threads(column, deep, rows)
        fade_zone = (front | back) & (z > .875) & (z < .982) & (side > .028) & (side < .108)
        denim = np.where(fade_zone & (wash > .45), denim + 1, denim)
        # Front fly seam & curved scoop pockets + tiny rivets.
        denim = np.where(front & (side < .0045) & (z > .842) & (z < 1.012), 1, denim)
        pocket_f = front & (z > .930) & (z < 1.010) & (near((.032, 1.005), (.106, .954)) < .0048)
        denim = np.where(pocket_f, 0, denim)
        rivet_f = front & (np.hypot(side - .098, z - .958) < .0050)
        # Back patch pockets with stitched border.
        bp_edge = back & (
            (near((.026, .982), (.098, .982)) < .0045)
            | (near((.026, .982), (.028, .908)) < .0045)
            | (near((.098, .982), (.094, .908)) < .0045)
            | (near((.028, .908), (.061, .890)) < .0045)
            | (near((.094, .908), (.061, .890)) < .0045)
        )
        denim = np.where(bp_edge, 0, denim)
        # Raw frayed cutoff hem band with light distressed threads.
        fray = (z >= hem_cut) & (z < hem_cut + .015 + .008 * chance(round_, 7))
        denim = np.where(fray, np.where(np.mod(round_, 2) == 0, 5, 3), denim)
        # Inside of shorts stays matte dark.
        inner = (n[:, 0] * (side - .075) * np.sign(p[:, 0] + 1e-9) + n[:, 1] * forward < 0) & (z < .885) & (n[:, 2] > -.6)
        denim = np.where(inner, 0, denim)

        # Wide black leather double-row grommet belt (contoured high waist: z = 1.010 .. 1.064) + loops + double-prong buckle.
        belt = (z >= 1.010) & (z <= 1.068)
        denim = np.where(belt, 1 + (z > 1.054) - (np.abs(z - 1.011) < .0045), denim)
        angle = np.arctan2(forward, side)
        loop_hit = belt & (np.abs(np.mod(angle + .52, 1.04) - .52) < .042)
        denim = np.where(loop_hit, 3, denim)
        # Two neat horizontal rows of crisp round silver grommets along the belt.
        grommet_row = (np.abs(z - 1.026) < .0042) | (np.abs(z - 1.048) < .0042)
        grommet_belt = belt & grommet_row & (np.abs(np.mod(angle + .13, .26) - .13) < .042) & ~loop_hit & ~(front & (side < .036))
        # Double-prong rectangular silver buckle at center front.
        buckle_frame = front & (side < .029) & (z >= 1.012) & (z <= 1.062) & ((side > .021) | (z < 1.020) | (z > 1.054))
        buckle_prongs = front & (side < .013) & (side > .003) & (z >= 1.020) & (z <= 1.054) & ((np.abs(z - 1.028) < .0038) | (np.abs(z - 1.046) < .0038) | (side < .007))
        buckle = buckle_frame | buckle_prongs

        # Detect pixels belonging to the 3D draped chains or cross charms.
        on_chain = np.zeros(len(p), dtype=bool)
        if len(p):
            dists = np.linalg.norm(p[:, None, :] - chain_samples[None, :, :], axis=2).min(axis=1)
            on_chain = (dists < .0105) & ((forward > .04) | (side > .114))
        on_cross = np.zeros(len(p), dtype=bool)
        for cx, cy, cz, cw, ch in cross_boxes:
            on_cross |= (np.abs(p[:, 0] - cx) < cw + .004) & (np.abs(p[:, 2] - cz) < ch * .5 + .004) & (p[:, 1] > cy - .004)
        hardware_3d = (on_chain | on_cross) & ~belt
        link_alt = np.mod(np.floor((p[:, 0] + p[:, 2]) * cosmetics.DENSITY * 1.1), 2) == 0

        shorts_rgb = cosmetics.dye(cosmetics.LACED_SHORTS, np.clip(denim, 0, 5))
        silver_hi = (n[:, 2] > .15).astype(int)
        shorts_rgb = np.where((grommet_belt | rivet_f)[:, None], cosmetics.dye(cosmetics.LACED_SHORTS, 11 + silver_hi), shorts_rgb)
        shorts_rgb = np.where(buckle[:, None], cosmetics.dye(cosmetics.LACED_SHORTS, 11 + (z > 1.037).astype(int) + (side > .022).astype(int)), shorts_rgb)
        shorts_rgb = np.where(hardware_3d[:, None], cosmetics.dye(cosmetics.LACED_SHORTS, np.where(link_alt | on_cross, 12 + silver_hi, 11)), shorts_rgb)

        # --- Chunky platform multi-buckle boots ---
        boot_t = 2 + shade
        boot_t = np.where((n[:, 1] > .45) & (z > .055) & (z < .375) & (np.abs(side - .048) < .014), boot_t + 1, boot_t)
        boot_t = np.where((z > .160) & (z < .205) & (np.mod(rows, 2) == 0) & (side > .022), boot_t - 1, boot_t)
        boot_t = np.where((z > .372) & (np.abs(n[:, 2]) < .8), 4, boot_t)
        back_zip = (n[:, 1] < -.55) & (np.abs(side - .048) < .0042) & (z > .060) & (z < .388)
        tongue_strip = (n[:, 1] > .45) & (np.abs(side - .048) < .012) & (z > .085) & (z < .370)
        boot_t = np.where(tongue_strip, 1, boot_t)
        tongue_eyelet = tongue_strip & (np.abs(np.abs(side - .048) - .008) < .0038) & (np.mod(rows, 4) == 0)
        strap_band = (np.abs(z - .148) < .015) | (np.abs(z - .236) < .016) | (np.abs(z - .334) < .017)
        strap_mid = (np.abs(z - .148) < .0045) | (np.abs(z - .236) < .0045) | (np.abs(z - .334) < .0045)
        boot_t = np.where(strap_band, np.where(strap_mid, 3, 1), boot_t)
        boot_buckle = strap_band & (n[:, 1] > .18) & (side > .058) & (side < .078) & (strap_mid | (side > .072) | (side < .063))
        strap_grommet = strap_mid & (n[:, 1] > .3) & (side > .030) & (side < .052) & (np.abs(side - .041) < .0042)
        boot_rgb = cosmetics.dye(cosmetics.LACED_SHORTS, np.clip(boot_t, 0, 5))
        lug = np.where(np.mod(np.where(np.abs(n[:, 0]) > .5, deep, column), 2) == 0, 6, 7)
        lug = np.where(z > .034, 8, lug)
        boot_rgb = np.where((z < .046)[:, None], cosmetics.dye(cosmetics.LACED_SHORTS, lug), boot_rgb)
        boot_rgb = np.where((boot_buckle | tongue_eyelet | strap_grommet | back_zip)[:, None], cosmetics.dye(cosmetics.LACED_SHORTS, 11 + silver_hi), boot_rgb)

        # --- Sheer black tights with lace flowers, pixel by pixel ---
        lace = np.array([[".:#".index(c) for c in line] for line in LACE])
        round_leg = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep + 4).astype(int)
        thread = lace[-rows.astype(int) % len(LACE), round_leg % len(LACE[0])]
        alpha = np.array([.62, .84, 1.0])[thread]
        skin_rgb = np.array(cosmetics.rgb(cosmetics.SKIN[2]), dtype=float)
        lace_rgb = cosmetics.dye(cosmetics.LACED_SHORTS, np.where(thread == 2, 10, 9)).astype(float)
        tights_rgb = np.round(skin_rgb * (1.0 - alpha[:, None]) + lace_rgb * alpha[:, None]).astype(np.uint8)

        is_boot = z < .398
        on_tights = (z >= .355) & (z < hem_cut) & ~hardware_3d & ~belt & ~buckle
        result = np.where(is_boot[:, None], boot_rgb, np.where(on_tights[:, None], tights_rgb, shorts_rgb))
        return result

    return points, polygons, paint, [False] * len(polygons), weights, None, None, None, False


def fishnet_tank():
    """Skintight cropped ribbed tank top with a gothic bat graphic over a sheer black long-sleeve fishnet shirt extending onto the hands, plus full layered chain necklaces."""
    THICK = .003
    parts = ("clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "arm", "palm")
    called = {i: name for name, i in body.points.items()}
    chosen = [tuple(f) for f in body.faces if all(called[v].startswith(parts) for v in f)]
    collar, ends = [], {}

    def reshape(points, weights):
        def move(name, to, t):
            points[name] = points[name].lerp(points[to], t)
            both = {**weights[name], **weights[to]}
            weights[name] = {bone: w for bone in both if (w := weights[name].get(bone, 0) * (1 - t) + weights[to].get(bone, 0) * t) > .001}

        move("clav2", "arm0q", .30)
        for name in ("trap0", "trap1", "arm0q", "arm0r", "arm0s", "arm0t", "arm1q", "arm1r", "arm1s", "arm1t", "arm2q", "arm2r", "arm2s", "arm2t"):
            points[name] += (points[name] - Vector((.120, -.045, min(points[name].z, 1.320)))).normalized() * (.003 if name.startswith("trap") else .006)
        wrist = {k: points["arm6" + k].copy() for k in "pqrstv"}
        # Extend sleeves down over the backs of the hands to the knuckles, like fingerless mesh sleeves.
        for ring, t, by in (("arm6", 0, .0025), ("palm", .98, .0035)):
            for k in "pqrstv":
                points[ring + k] = points[ring + k].lerp(wrist[k], 1 - t)
            core = sum((points[ring + k] for k in "pqrstv"), Vector()) / 6
            for k in "pqrstv":
                points[ring + k] += (points[ring + k] - core).normalized() * by
        for k in "pqrstv":
            weights["palm" + k] = {"forearm": .15, "hand": .85}
        for name in list(points):
            if name.startswith(("sternum", "pec", "under", "rib", "waist", "bust")) or name in ("clav0", "clav1"):
                del points[name], weights[name]
        rows = {
            "neck": ({"chest": 1}, ((0, .101, 1.282), (.011, .108, 1.303), (.050, .104, 1.314), (.090, .068, 1.336))),
            "bust": ({"chest": 1}, ((0, .1240, 1.262), (.036, .1262, 1.262), (.080, .1272, 1.262), (.1275, .0930, 1.262))),
            "low": ({"chest": .85, "spine": .15}, ((0, .113, 1.205), (.036, .115, 1.205), (.078, .112, 1.205), (.116, .068, 1.205), (.119, -.010, 1.205), (.109, -.070, 1.205), (.068, -.106, 1.205), (0, -.098, 1.205))),
            "rib": ({"spine": .6, "chest": .4}, ((0, .099, 1.150), (.036, .099, 1.150), (.066, .092, 1.150), (.096, .048, 1.150), (.100, -.009, 1.150), (.090, -.046, 1.150), (.054, -.070, 1.150), (0, -.062, 1.150))),
            "waist": ({"spine": 1}, ((0, .097, 1.100), (.030, .096, 1.100), (.056, .090, 1.100), (.084, .048, 1.100), (.091, -.006, 1.100), (.082, -.038, 1.100), (.048, -.057, 1.100), (0, -.050, 1.100))),
            "hem": ({"spine": .65, "hips": .35}, ((0, .106, 1.045), (.040, .106, 1.045), (.077, .099, 1.045), (.113, .054, 1.045), (.121, -.006, 1.045), (.109, -.053, 1.045), (.063, -.083, 1.045), (0, -.073, 1.045))),
        }
        for row, (weight, spots) in rows.items():
            for i, at in enumerate(spots):
                points[f"{row}{i}"], weights[f"{row}{i}"] = Vector(at), weight
        panel = Cloth()
        panel.points = points
        for line in """
neck0 neck1 bust1 bust0
neck1 neck2 bust1
neck2 bust2 bust1
neck2 neck3 bust2
neck3 bust3 bust2
neck3 clav2 arm1p
neck3 arm1p bust3
arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade2 low6 low5
blade2 blade3 low7 low6
""".strip().splitlines() + [f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}" for high, low in (("low", "rib"), ("rib", "waist"), ("waist", "hem")) for i in range(7)]:
            panel.face(line, 0, (.01, -.010, 1.25) if "bust" in line or "arm" in line or "blade" in line else (0, -.004, points[line.split()[-1]].z))
        panel.clear(0, 1.050, 1.33, THICK, arms=False)
        collar.extend(tuple(points[n]) for n in ("neck0", "neck1", "neck2", "neck3", "clav2", "trap0", "trap1", "blade0", "blade1"))
        ends["wrist"], ends["cuff"] = (np.mean([points[ring + k] for k in "pqrstv"], 0) for ring in ("arm6", "palm"))
        ends["elbow"] = np.mean([points["arm4" + k] for k in "pqrstv"], 0)
        both = [f"arm1{a} arm1{b} arm2{b} arm2{a}" for a, b in zip("pqrs", "qrst")] + [f"arm2{a} arm2{b} arm3{b} arm3{a}" for a, b in zip("pqrstv", "qrstvp")]
        for line in both:
            high = line[:4]
            panel.face(line, 0, sum((points[high + k] for k in "pqrst"), Vector()) / 5 - Vector((0, 0, .03)))
            q = panel.polygons.pop()
            size = lambda f: points[f[0]].cross(points[f[1]]).dot(points[f[2]])
            panel.polygons += min(((q[0], q[1], q[2]), (q[0], q[2], q[3])), ((q[1], q[2], q[3]), (q[1], q[3], q[0])), key=lambda pair: sum(map(size, pair)))
        return [tuple(f) for f in panel.polygons]

    points, polygons, weights = second_skin(chosen, THICK, reshape, 1.30)
    reach = float(np.linalg.norm(ends["cuff"] - ends["elbow"]))
    down = (ends["cuff"] - ends["elbow"]) / reach

    # Build full 360-degree layered 3D chain necklaces centered around her real neck (y ≈ -0.048).
    # Right half only (x >= 0); mirrored cleanly to both sides by cosmetics.build().
    chain_arr = []

    def add_necklace(path, radius=.0034):
        pts_v = [Vector(pt) for pt in path]
        for a, b in zip(pts_v, pts_v[1:]):
            for t in np.linspace(0, 1, 9):
                chain_arr.append(tuple(a.lerp(b, t)))
        n = len(points)
        held = {"chest": 1.0}
        rings = []
        for i, c in enumerate(pts_v):
            if i == 0:
                tang = (pts_v[1] - c).normalized()
            elif i == len(pts_v) - 1:
                tang = (c - pts_v[i - 1]).normalized()
            else:
                tang = (pts_v[i + 1] - pts_v[i - 1]).normalized()
            # Build a stable 3D frame so the chain stays full thickness on front, side, AND back.
            out = Vector((c.x, c.y + .048, 0.0))
            if out.length < 1e-4:
                out = Vector((0.0, 1.0, 0.0))
            else:
                out.normalize()
            u = tang.cross(out)
            if u.length < 1e-4:
                u = tang.cross(Vector((0.0, 0.0, 1.0)))
            u.normalize()
            v = u.cross(tang).normalized()
            ring_i = []
            for d_u, d_v in ((1, 0), (0, 1), (-1, 0), (0, -1)):
                pos = c + (u * d_u + v * d_v) * radius
                if (i == 0 or i == len(pts_v) - 1) and abs(c.x) < 1e-4:
                    pos.x = max(0.0, pos.x)
                ring_i.append(len(points))
                points.append(pos)
                weights.append(held)
            rings.append(ring_i)
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(4):
                k2 = (k + 1) % 4
                polygons.append((r0[k], r0[k2], r1[k2], r1[k]))

    # 1. Snug O-ring chain choker wrapping 360° around her throat (front -> side -> back).
    choker = [
        (0.0, -.001, 1.422), (.022, -.007, 1.425), (.038, -.023, 1.432),
        (.044, -.047, 1.440), (.038, -.072, 1.445), (.022, -.087, 1.447), (0.0, -.091, 1.447),
    ]
    add_necklace(choker, radius=.0034)
    # Front silver O-ring medallion hanging directly off the front of the choker.
    ring_pts = [(.011 * math.sin(a), .003 + .001 * math.cos(a), 1.411 + .011 * math.cos(a)) for a in np.linspace(0, math.pi, 8)]
    add_necklace(ring_pts, radius=.0028)
    # 2. Chunky collarbone chain wrapping 360° around the base of her neck.
    collar_chain = [
        (0.0, .038, 1.356), (.028, .032, 1.364), (.051, .009, 1.380),
        (.064, -.026, 1.398), (.063, -.062, 1.414), (.049, -.095, 1.419),
        (.026, -.110, 1.415), (0.0, -.113, 1.413),
    ]
    hide = BVHTree.FromPolygons(body.verts, body.faces)

    def on_top(at, off=.004):
        """The same spot, but no longer sunk into her skin."""
        start = Vector((max(at[0], 1e-4), -.048, at[2]))
        way = (Vector((start.x, at[1], at[2])) - start).normalized()
        far = max((hide.ray_cast(start + way * .20, -way)[3] or 9, 0))
        return tuple(start + way * max((Vector(at) - start).length, .20 - far + off))[0:3] if far < .20 else at

    collar_chain = [Vector(a).lerp(Vector(b), t) for a, b in zip(collar_chain, collar_chain[1:]) for t in (0, .5)] + [Vector(collar_chain[-1])]
    collar_chain = [(0.0 if i in (0, len(collar_chain) - 1) else at[0], at[1], at[2]) for i, at in enumerate(map(on_top, collar_chain))]
    add_necklace(collar_chain, radius=.0042)
    # 3. Longer thin chain draping down over the upper chest (outside neckline/bust) and looping around the back.
    drop_chain = [
        (0.0, .112, 1.298), (.014, .106, 1.318), (.034, .086, 1.344),
        (.054, .042, 1.374), (.066, -.018, 1.396), (.064, -.064, 1.414),
        (.049, -.098, 1.420), (.025, -.112, 1.416), (0.0, -.115, 1.414),
    ]
    add_necklace(drop_chain, radius=.0028)
    chain_arr = np.array(chain_arr)

    # Build smooth outward-facing 3D shoulder strap ribbons (right half; mirrored automatically)
    # measured +5..6 mm proud of the real female Body shoulder surface from front bust over top to back.
    strap_nodes = [
        ((0.056, 0.098, 1.318), (0.088, 0.090, 1.310), {"chest": 1.0}),
        ((0.058, 0.065, 1.342), (0.088, 0.065, 1.335), {"chest": 0.90, "clavicle": 0.10}),
        ((0.058, 0.032, 1.376), (0.088, 0.032, 1.367), {"chest": 0.80, "clavicle": 0.20}),
        ((0.058, 0.000, 1.397), (0.088, 0.000, 1.391), {"chest": 0.65, "clavicle": 0.35}),
        ((0.060, -0.030, 1.413), (0.092, -0.030, 1.407), {"chest": 0.50, "clavicle": 0.50}),
        ((0.062, -0.060, 1.426), (0.096, -0.060, 1.417), {"chest": 0.50, "clavicle": 0.50}),
        ((0.060, -0.088, 1.414), (0.092, -0.088, 1.406), {"chest": 0.60, "clavicle": 0.40}),
        ((0.056, -0.112, 1.377), (0.086, -0.112, 1.369), {"chest": 0.75, "clavicle": 0.25}),
        ((0.054, -0.120, 1.342), (0.084, -0.120, 1.342), {"chest": 0.90, "clavicle": 0.10}),
    ]
    strap_samples = []
    strap_rows = []
    for (p_in, p_out, held) in strap_nodes:
        vin, vout = Vector(p_in), Vector(p_out)
        mid = (vin + vout) * 0.5
        out_n = (mid - Vector((0.0, -0.03, 1.25))).normalized()
        top_in, top_out = vin + out_n * .003, vout + out_n * .003
        bot_in, bot_out = vin - out_n * .006, vout - out_n * .006
        base_i = len(points)
        points.extend([top_in, top_out, bot_out, bot_in])
        weights.extend([held] * 4)
        strap_rows.append(base_i)
    for (a_in, a_out, _), (b_in, b_out, _) in zip(strap_nodes, strap_nodes[1:]):
        va_i, vb_i = Vector(a_in), Vector(b_in)
        va_o, vb_o = Vector(a_out), Vector(b_out)
        for t in np.linspace(0, 1, 5):
            qi, qo = va_i.lerp(vb_i, t), va_o.lerp(vb_o, t)
            strap_samples.extend([tuple(qi), tuple((qi + qo) * .5), tuple(qo)])
    for r0, r1 in zip(strap_rows, strap_rows[1:]):
        # Outward-facing winding: r0->r1 goes front->back (-Y), r0->r0+1 goes inner->outer (+X),
        # so (-Y) x (+X) = +Z (outward top face!).
        polygons.extend([
            (r0, r1, r1 + 1, r0 + 1),          # Top face (+Z / outward)
            (r0 + 1, r1 + 1, r1 + 2, r0 + 2),  # Outer side edge (+X)
            (r0, r0 + 3, r1 + 3, r1),          # Inner side edge (-X)
        ])
    strap_arr = np.array(strap_samples)

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5).astype(int) for v in (side, forward, z))
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        sym_p = np.stack([side, forward, z], axis=1)
        # Keep the top of the shoulder (z >= 1.36) in torso territory so straps stay distinct from sleeves.
        sleeve = side > np.interp(z, (1.10, 1.21, 1.26, 1.34, 1.375, 1.415), (.115, .123, .131, .124, .126, .138))
        sleeve |= (n[:, 0] * np.sign(p[:, 0]) < -.2) & (side > .105) & (z < 1.30)  # The inside of the arm, next to the tank.
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        shade = (n[:, 2] > .55).astype(int) - (n[:, 2] < -.35).astype(int)
        hash_n = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]

        # Detect pixels belonging to the smooth outward-facing 3D shoulder strap ribbons (symmetric across both sides).
        strap_d = np.linalg.norm(sym_p[:, None, :] - strap_arr[None, :, :], axis=2).min(axis=1) if len(p) else np.full(len(p), 9.0)
        on_strap_3d = (strap_d < .014) & (z > 1.308) & (side > .048) & (side < .106)

        # Tank top silhouette: scooped front neckline, slightly higher back neckline, smooth sweeping curved armhole.
        scoop_front = 1.278 + .095 * np.clip((side - .015) / .062, 0.0, 1.0) ** 1.5
        scoop_back = 1.328 + .056 * np.clip((side - .020) / .058, 0.0, 1.0) ** 1.5
        neck_cut = np.where(front, scoop_front, scoop_back)
        is_tank = ((~sleeve) & (z >= 1.062) & (z < neck_cut)) | on_strap_3d
        # Smooth concave curve along the side of the breast up into the outer edge of the shoulder strap (no 90° corner).
        t_arm = np.clip((z - 1.205) / .145, 0.0, 1.0)
        arm_edge_f = np.interp(t_arm, (0.0, .28, .58, .85, 1.0), (.128, .118, .106, .093, .088))
        arm_edge_b = np.interp(t_arm, (0.0, .35, .70, 1.0), (.128, .114, .098, .086))
        arm_edge = np.where(forward >= -0.02, arm_edge_f, arm_edge_b)
        armhole = ~sleeve & ~on_strap_3d & (z > 1.205) & (side > arm_edge)
        is_tank &= ~armhole

        # --- Skintight ribbed tank top ---
        rib = np.mod(round_, 2) == 0
        tank_t = 3 + shade - rib.astype(int)
        arm_trim = ~on_strap_3d & (z > 1.205) & (np.abs(side - arm_edge) < .0065)
        trim = ((z < 1.072) & (z >= 1.062)) | (~on_strap_3d & (np.abs(z - neck_cut) < .0065)) | arm_trim | (on_strap_3d & (np.abs(side - .074) > .013))
        tank_t = np.where(trim, 1, tank_t)
        tank_rgb = cosmetics.dye(cosmetics.FISHNET_TANK, np.clip(tank_t, 0, 5))

        # --- Large, ornate, rough distressed gothic bat graphic across the entire bust (matches reference) ---
        # Sweeps wide across both breasts and curves UP toward the shoulder straps.
        u_b, v_b = side, z
        # Upper arched wing crest rising sharply up toward the straps at side ~ .09-.115.
        w_top = 1.264 + .056 * np.clip((u_b - .022) / .078, 0.0, 1.0) ** 1.35 + .006 * np.sin(u_b * 90.0)
        # Rough jagged/scalloped lower wing boundary with ragged dripping threads.
        scallop = .016 * np.abs(np.sin((u_b - .015) * 48.0)) - .010 * (u_b > .072)
        drip = .018 * (hash_n(column, 13.0) > .62) * (hash_n(column * 3.0, 7.0))
        w_bot = 1.202 + .034 * np.clip((u_b - .025) / .082, 0.0, 1.0) ** 1.25 - scallop - drip
        in_wing = (u_b > .018) & (u_b < .118) & (v_b <= w_top) & (v_b >= w_bot)
        # Ornate bone-vein ribs & distressed tattered etching holes inside the wings.
        rib_ray = np.abs(np.sin(np.arctan2(v_b - 1.275, u_b - .022) * 14.0)) < .26
        vein_arc = np.abs(np.sin(np.hypot((u_b - .024) * 1.1, v_b - 1.265) * 160.0)) < .24
        wing_border = (np.abs(v_b - w_top) < .010) | (np.abs(v_b - w_bot) < .009)
        grit = hash_n(column * 1.7 + rows * 0.3, rows * 1.9 + column * 0.7)
        wing_ink = in_wing & (wing_border | rib_ray | vein_arc | (grit > .44))
        # Rough distressed holes near the middle of each wing so it looks screen-printed & messy.
        wing_ink &= ~(in_wing & ~wing_border & ~rib_ray & (grit < .24))

        # Ornate rough gothic bat head/body right at center bust (bigger, furrier, fierce eyes/brow cutout).
        head_r = np.hypot(u_b / .034, (v_b - 1.236) / .030)
        ear_l = (u_b > .010) & (u_b < .027) & (v_b > 1.250) & (v_b < 1.280 - np.abs(u_b - .019) * 2.2)
        in_head = (head_r < 1.05 + .18 * (grit - .5)) | ear_l
        # Rough dripping bottom fur edge under the bat body.
        fur_drip = (u_b < .030) & (v_b < 1.214) & (v_b > 1.186 - .014 * (hash_n(column, 29.0) > .55))
        head_ink = (in_head | fur_drip) & (grit > .18)
        # Cut out menacing glowing/bare eyes, brow line, and snarl slits so the face reads rough & ornate.
        eye_cut = (np.hypot((u_b - .013) / .0065, (v_b - 1.242) / .0048) < 1.0)
        fang_cut = (u_b < .015) & (np.abs(v_b - 1.224) < .0042) & (np.mod(column, 2) == 0)
        head_ink &= ~(eye_cut | fang_cut)

        # Tiny stray splatter / distressed dots around the wingtips & below the bat.
        splatter = (u_b < .116) & (v_b > 1.178) & (v_b < 1.320) & (v_b > w_bot - .020) & (v_b < w_top + .008) & (hash_n(column + 5.0, rows + 11.0) > .93)
        bat_hit = front & is_tank & (wing_ink | head_ink | splatter) & (z < neck_cut - .005)
        tank_rgb = np.where(bat_hit[:, None], cosmetics.dye(cosmetics.FISHNET_TANK, 11), tank_rgb)

        # --- Irregular twisted black fishnet sleeves & underlayer (bunches into darker overlapping patches like ref) ---
        # Subtle organic twist/warp on the mesh coordinates + gathered dark fold areas.
        warp_u = np.round(np.sin(z * 28.0 + forward * 34.0 + side * 22.0) * 0.7).astype(int)
        warp_v = np.round(np.cos(z * 24.0 - forward * 29.0 + side * 19.0) * 0.7).astype(int)
        net = np.mod((round_ + warp_u) + (rows + warp_v), 2) == 0
        # Organic multi-frequency bunching/folding field creating darker dense twisted bands across the arms.
        twist = (
            np.sin(z * 19.0 + forward * 26.0 + side * 14.0)
            + .65 * np.sin(z * 41.0 - forward * 33.0 + side * 21.0)
            + .35 * np.cos(z * 67.0 + forward * 47.0)
        )
        # Solid black cuff band right at the wrist/palm edge.
        reach_p = np.sum((p - ends["elbow"]) * down, axis=1)
        is_cuff = sleeve & (reach_p > reach - .018)
        # Small irregular stretched/frayed openings on outer upper arm (like the ref).
        fray_gap = sleeve & (np.abs(n[:, 0]) > .45) & (z > 1.242) & (z < 1.276) & (np.abs(forward + .018) < .014) & (hash_n(column, rows) > .35)
        # One darkest bunched crease right inside each elbow; other random twisted spots are noticeably softer.
        elbow_in = np.array(ends["elbow"]) + np.array([-.006, .018, 0.0])
        elbow_d = np.linalg.norm(sym_p - elbow_in, axis=1)
        inner_elbow = sleeve & (elbow_d < .042) & (n[:, 1] > -.10)
        soft_bunch = twist > .60
        hole_alpha = np.where(soft_bunch, .64, np.where(twist > .10, .52, .40))
        hole_alpha = np.where(inner_elbow, np.where(elbow_d < .026, .94, .78), hole_alpha)
        fish_alpha = np.where(net, .97, hole_alpha)
        fish_alpha = np.where(fray_gap, .16, fish_alpha)
        fish_alpha = np.where(is_cuff, 1.0, fish_alpha)
        skin_rgb = np.array(cosmetics.rgb(cosmetics.SKIN[2]), dtype=float)
        fish_rgb = cosmetics.dye(cosmetics.FISHNET_TANK, np.where(is_cuff | inner_elbow, 6, 7)).astype(float)
        net_rgb = np.round(skin_rgb * (1.0 - fish_alpha[:, None]) + fish_rgb * fish_alpha[:, None]).astype(np.uint8)

        # --- Full 360-degree layered chain necklaces (symmetric match using abs(x) so both halves match!) ---
        on_chain = np.zeros(len(p), dtype=bool)
        if len(p):
            dists = np.linalg.norm(sym_p[:, None, :] - chain_arr[None, :, :], axis=2).min(axis=1)
            on_chain = dists < .0068
        link_alt = np.mod(np.floor((side + forward + z) * cosmetics.DENSITY * 1.1), 2) == 0
        silver_hi = (n[:, 2] > .15).astype(int)
        chain_rgb = cosmetics.dye(cosmetics.FISHNET_TANK, np.where(link_alt, 9 + silver_hi, 8))

        result = np.where(is_tank[:, None], tank_rgb, net_rgb)
        result = np.where(on_chain[:, None], chain_rgb, result)
        return result

    return points, polygons, paint, None, weights


def alchemist_dress():
    """Rare alchemist dress: skintight tailored sky-blue vest over a high-collared cream blouse with crimson neck ribbon tie, slim shoulders sloping into elbow-puffed sleeves with tightly cloth-wrapped forearms and leather wrist wraps, high empire waist belt with brass gear jewelry, compact short splayed pleated skirt with hip peplum and embroidered apron, draped brass filigree hip chain, astrolabe pocket watch, and hanging glowing elixir vials."""
    cloth = Cloth()
    BLOUSE, VEST, SKIRT, APRON, PEPLUM, LINING, BELT, LEATHER, RIBBON, BRASS, VIAL = range(11)
    skin = lambda name: female.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    chest = {"chest": 1}

    # --- Skintight tailored torso: fitted sky-blue vest over a high-collared cream blouse ---
    rows = {
        "top": (1.318, ((0, .086), (.034, .098), (.070, .103), (.106, .079)), chest),
        "bust": (1.264, ((0, .114), (.034, .129), (.068, .133), (.116, .091)), chest),
        "puff": (1.224, ((0, .101), (.034, .118), (.067, .120), (.107, .077)), chest),
        "low": (1.198, ((0, .088), (.034, .092), (.066, .089), (.098, .049), (.102, -.007), (.091, -.050), (.055, -.079), (0, -.071)), {"chest": .8, "spine": .2}),
        "rib": (1.162, ((0, .083), (.030, .082), (.051, .076), (.079, .040), (.087, -.008), (.078, -.038), (.045, -.059), (0, -.051)), {"spine": .55, "chest": .45}),
        "waist": (1.132, ((0, .084), (.027, .083), (.047, .077), (.074, .042), (.082, -.006), (.072, -.033), (.042, -.051), (0, -.044)), {"spine": .9, "chest": .1}),
        "hem": (1.112, ((0, .086), (.028, .085), (.049, .079), (.076, .043), (.084, -.006), (.074, -.034), (.043, -.052), (0, -.045)), {"spine": 1}),
    }
    for name, (z, spots, weight) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weight)
    cloth.add("back6", (.075, -.120, 1.318), {"chest": .85, "clavicle": .15})
    cloth.add("back7", (0, -.113, 1.316), chest)
    cloth.add("blade6", (.069, -.114, 1.264), {"chest": .9, "clavicle": .1})
    cloth.add("blade7", (0, -.105, 1.264), chest)
    # Very slim, delicate shoulders so sleeves start narrow and slope smoothly down into the puff.
    for name, out in {"arm0q": (.002, .004, .003), "arm0r": (.002, 0, .004), "arm0s": (.002, -.003, .004), "arm0t": (.001, -.005, .003), "arm1p": (.003, .006, .001), "arm1q": (.005, .006, .003),
                      "arm1r": (.007, 0, .005), "arm1s": (.005, -.005, .004), "arm1t": (.002, -.006, .001), "arm2p": (.004, .006, 0), "arm2t": (.002, -.006, 0), "arm2v": (.002, 0, -.002)}.items():
        cloth.add(name, skin(name) + Vector(out), held(name))

    neck_pts = [
        ((0, .042, 1.378), {"chest": .70, "head": .30}),
        ((.029, .040, 1.382), {"chest": .70, "head": .30}),
        ((.062, .037, 1.389), {"chest": .80, "clavicle": .20}),
        ((.086, .010, 1.398), held("clav2")),
        ((.096, -.048, 1.416), held("trap0")),
        ((.076, -.100, 1.416), held("trap1")),
        ((0, -.112, 1.412), {"chest": .65, "head": .35}),
    ]
    for i, (at, weight) in enumerate(neck_pts):
        cloth.add(f"neck{i}", at, weight)

    panels = CHEST.strip()
    for old, new in (("bust0 bust1 low1 low0", "bust0 bust1 puff1 puff0"), ("bust1 bust2 low2 low1", "bust1 bust2 puff2 puff1"), ("bust2 bust3 low3 low2", "bust2 bust3 puff3 puff2"), ("bust3 arm2p low4 low3", "bust3 arm2p puff3\narm2p low4 low3 puff3")):
        panels = panels.replace(old, new)
    for line in panels.splitlines() + [f"puff{i} puff{i + 1} low{i + 1} low{i}" for i in range(3)]:
        cloth.face(line, VEST, (.02, -.010, 1.27))
    for high, low in zip(("low", "rib", "waist"), ("rib", "waist", "hem")):
        for i in range(7):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))

    # --- High tailored standing blouse collar rising smoothly up her neck (base0..6 -> neck0..6) ---
    def neck_ring_pt(k, t, out):
        b, n_p = skin(f"base{k}"), skin(f"neck{k}")
        p = b.lerp(n_p, t)
        cen = Vector((0, -.054 + .022 * t, p.z))
        away = Vector((p.x - cen.x, p.y - cen.y, 0))
        away = away.normalized() if away.length > 1e-5 else Vector((0, 1, 0))
        return Vector((0 if k in (0, 6) else p.x + away.x * out, p.y + away.y * out, p.z))

    for k in range(7):
        cloth.add(f"col_b{k}", neck_ring_pt(k, 0.0, .009) - Vector((0, 0, .016)), {"chest": .65, "head": .35})
        cloth.add(f"col_m{k}", neck_ring_pt(k, 0.44, .0065), {"chest": .32, "head": .68})
        cloth.add(f"col_t{k}", neck_ring_pt(k, 0.78, .0075), {"chest": .10, "head": .90})
        cloth.add(f"col_i{k}", neck_ring_pt(k, 0.74, .0015), {"chest": .10, "head": .90})
    for k in range(6):
        cloth.face(f"col_b{k} col_b{k + 1} col_m{k + 1} col_m{k}", BLOUSE, (0, -.045, 1.41))
        cloth.face(f"col_m{k} col_m{k + 1} col_t{k + 1} col_t{k}", BLOUSE, (0, -.038, 1.44))
        cloth.face(f"col_t{k} col_t{k + 1} col_i{k + 1} col_i{k}", BLOUSE, (0, -.038, 1.32))

    # Bridge the upper vest neckline directly into the collar base so the back/sides of the neck are completely closed.
    for i in range(6):
        cloth.add(f"n_in{i}", cloth.points[f"neck{i}"].lerp(Vector((0, -.054, cloth.points[f"neck{i}"].z - .004)), .45), cloth.weights[f"neck{i}"])
    cloth.add("n_in6", cloth.points["neck6"] + Vector((0, .035, -.004)), cloth.weights["neck6"])
    for i in range(6):
        cloth.face(f"neck{i} neck{i + 1} n_in{i + 1} n_in{i}", VEST, (0, -.054, 1.25))

    # --- Sleeves: small at shoulders -> gradual slope to elbow puff -> tight cloth-wrapped forearms -> leather wrist wraps ---
    letters = "pqrstv"

    def arm_ring(name, source, by, towards=None, t=0.0, weight=None):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            if name + k not in cloth.points:
                way = (p - core).normalized()
                scale = 1.0 if by < .014 else (.76 + .32 * max(way.x, 0.0))
                cloth.add(name + k, p + way * (by * scale), weight or held(source + k))
        return core

    # Small shoulders -> smooth gradual slope into lower-upper-arm puff -> snug elbow cinch -> tight cloth-wrapped forearm!
    sleeve_rings = {
        "arm2": ("arm2", .008),
        "slope": ("arm2", .018, "arm3", .50),
        "puff0": ("arm3", .032),
        "puff1": ("arm3", .042, "arm4", .54),
        "puff2": ("arm3", .024, "arm4", .86),
        "cinch": ("arm4", .0065, "arm5", .12),
        "wrp0": ("arm5", .0075),
        "wrp1": ("arm5", .0055, "arm6", .16),
        "wrp2": ("arm5", .0075, "arm6", .32),
        "wrp3": ("arm5", .0055, "arm6", .48),
        "wrp4": ("arm5", .0070, "arm6", .60),
    }
    middles = [sum((skin("arm1" + k) for k in "pqrst"), Vector()) / 5] + [arm_ring(n, *spec) for n, spec in sleeve_rings.items()]
    for line in ("arm1p arm1q arm0q", "arm0q arm1q arm1r arm0r", "arm0r arm1r arm1s arm0s", "arm0s arm1s arm1t arm0t"):
        cloth.face(line, BLOUSE, middles[0] - Vector((.02, 0, .03)))
    for a, b in zip("pqrs", "qrst"):
        cloth.face(f"arm1{a} arm1{b} arm2{b} arm2{a}", BLOUSE, middles[1])
    snames = list(sleeve_rings)
    for i, (high, low) in enumerate(zip(snames, snames[1:]), 1):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", BLOUSE, (middles[i] + middles[i + 1]) / 2)

    # Layered chestnut leather wrist wraps with stepped strap bands and brass cog clasp (clearly visible, bare hands!).
    cuff_w = {"forearm": .65, "hand": .35}
    cuff_specs = (
        ("cuf_in0", .54, .005, {"forearm": .85, "hand": .15}),
        ("cuf_b0", .56, .014, {"forearm": .85, "hand": .15}),
        ("cuf_b1", .65, .017, {"forearm": .78, "hand": .22}),
        ("cuf_m", .77, .0145, cuff_w),
        ("cuf_t0", .89, .0185, {"forearm": .55, "hand": .45}),
        ("cuf_t1", .98, .020, {"forearm": .50, "hand": .50}),
        ("cuf_in1", .95, .0035, {"forearm": .50, "hand": .50}),
    )
    cuff_cores = [arm_ring(n, "arm5", by, "arm6", t, w) for n, t, by, w in cuff_specs]
    for i, ((hi, *_), (lo, *_)) in enumerate(zip(cuff_specs, cuff_specs[1:])):
        mid_c = (cuff_cores[i] + cuff_cores[i + 1]) / 2
        inwards = lo == "cuf_in1"
        stuff = LINING if inwards else LEATHER
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{hi}{a} {hi}{b} {lo}{b} {lo}{a}", stuff, mid_c, inwards)

    # Octagonal 3D brass gear clasp on the outer wrist leather wrap.
    c_mid = cuff_cores[3]
    c_out = (cloth.points["cuf_mr"] - c_mid).normalized()
    c_dir = (cuff_cores[4] - cuff_cores[2]).normalized()
    c_side = c_dir.cross(c_out).normalized()
    cb = cloth.points["cuf_mr"] + c_out * .002
    for k in range(8):
        ang = k * math.pi / 4.0
        r_g = .0145 if k % 2 == 0 else .0115
        off = c_dir * (math.cos(ang) * r_g) + c_side * (math.sin(ang) * r_g)
        cloth.add(f"cg_f{k}", cb + off + c_out * .0065, cuff_w)
        cloth.add(f"cg_b{k}", cb + off - c_out * .002, cuff_w)
    cloth.face([f"cg_f{k}" for k in range(8)], BRASS, c_mid)
    for k in range(8):
        m = (k + 1) % 8
        cloth.face(f"cg_f{k} cg_f{m} cg_b{m} cg_b{k}", BRASS, cb)

    cloth.clear(VEST, 1.115, 1.385, .0035, arms=False)

    # --- 3D Crimson Ribbon Tie UP ON HER NECK (z ~ 1.42 .. 1.44), Brass Pin, and Draped Tails ---
    for k in range(7):
        w_rb = {"chest": .30, "head": .70}
        cloth.add(f"rb_lo{k}", neck_ring_pt(k, 0.36, .0095), w_rb)
        cloth.add(f"rb_hi{k}", neck_ring_pt(k, 0.56, .0095), w_rb)
    for k in range(6):
        cloth.face(f"rb_lo{k} rb_lo{k + 1} rb_hi{k + 1} rb_hi{k}", RIBBON, (0, -.042, 1.43))

    knot = neck_ring_pt(0, 0.46, .013)
    w_knot = {"chest": .35, "head": .65}
    for n, off in (("bk0", (0, .002, .006)), ("bk1", (0, .002, -.006)), ("bl0", (.025, .007, .011)), ("bl1", (.027, .007, -.008)), ("bl2", (.013, .013, .002))):
        cloth.add(n, knot + Vector(off), w_knot)
    for line in ("bk0 bl0 bl2", "bl0 bl1 bl2", "bl1 bk1 bl2", "bk1 bk0 bl2"):
        cloth.face(line, RIBBON, knot + Vector((.012, -.02, 0)))

    # Brass collar pin jewel centered on the neck bow knot.
    for tag, dy in (("b", .001), ("f", .0075)):
        for k, (x, z) in enumerate(((0, -.0055), (.0065, 0), (0, .0055))):
            cloth.add(f"cpin_{tag}{k}", knot + Vector((x, dy, z)), w_knot)
    cloth.face("cpin_f0 cpin_f1 cpin_f2", BRASS, knot - Vector((0, .04, 0)))
    for k in range(3):
        m = (k + 1) % 3
        cloth.face(f"cpin_f{k} cpin_f{m} cpin_b{m} cpin_b{k}", BRASS, knot)

    # Slim crimson ribbon tails draping cleanly down from the high neck knot over the upper blouse.
    tail_nodes = (
        (.002, .009, knot.y + .003, knot.z - .004, w_knot),
        (.004, .012, .052, 1.372, {"chest": .8, "head": .2}),
        (.006, .015, .098, 1.324, chest),
        (.007, .017, .122, 1.278, chest),
    )
    for ti, (x0, x1, y, z, tw) in enumerate(tail_nodes):
        cloth.add(f"rt_a{ti}", (x0, y + .0045, z), tw)
        cloth.add(f"rt_b{ti}", (x1, y + .0045, z), tw)
        cloth.add(f"rt_c{ti}", (x1, y, z), tw)
        cloth.add(f"rt_d{ti}", (x0, y, z), tw)
    for ti in range(len(tail_nodes) - 1):
        cloth.face(f"rt_a{ti} rt_b{ti} rt_b{ti + 1} rt_a{ti + 1}", RIBBON, (0, 0, 1.34))
        cloth.face(f"rt_b{ti} rt_c{ti} rt_c{ti + 1} rt_b{ti + 1}", RIBBON, (0, .08, 1.34))
        cloth.face(f"rt_d{ti} rt_a{ti} rt_a{ti + 1} rt_d{ti + 1}", RIBBON, (.05, .08, 1.34))
    cloth.face("rt_a3 rt_b3 rt_c3 rt_d3", RIBBON, (.01, .08, 1.34))

    # --- Ornate 3D Brass Cogwheel Chest Brooches + Draped Brass Filigree Collarbone Chain ---
    b_anchor = Vector((.055, .106, 1.314))
    for k in range(8):
        ang = k * math.pi / 4.0
        rg = .015 if k % 2 == 0 else .011
        off = Vector((math.cos(ang) * rg, 0, math.sin(ang) * rg))
        cloth.add(f"brch_f{k}", b_anchor + off + Vector((0, .007, 0)), chest)
        cloth.add(f"brch_b{k}", b_anchor + off + Vector((0, -.002, 0)), chest)
    cloth.face([f"brch_f{k}" for k in range(8)], BRASS, (0, 0, 1.31))
    for k in range(8):
        m = (k + 1) % 8
        cloth.face(f"brch_f{k} brch_f{m} brch_b{m} brch_b{k}", BRASS, b_anchor)

    b2_anchor = Vector((.074, .103, 1.298))
    for k in range(6):
        ang = k * math.pi / 3.0
        rg = .009 if k % 2 == 0 else .0068
        off = Vector((math.cos(ang) * rg, 0, math.sin(ang) * rg))
        cloth.add(f"bg2_f{k}", b2_anchor + off + Vector((0, .0065, 0)), chest)
        cloth.add(f"bg2_b{k}", b2_anchor + off + Vector((0, -.002, 0)), chest)
    cloth.face([f"bg2_f{k}" for k in range(6)], BRASS, (0, 0, 1.30))
    for k in range(6):
        m = (k + 1) % 6
        cloth.face(f"bg2_f{k} bg2_f{m} bg2_b{m} bg2_b{k}", BRASS, b2_anchor)

    ch_path = ((.051, .111, 1.312), (.035, .121, 1.292), (.018, .125, 1.280), (0.0, .125, 1.276))
    for ci, (cx, cy, cz) in enumerate(ch_path):
        cloth.add(f"cch_a{ci}", (cx, cy + .004, cz + .0035), chest)
        cloth.add(f"cch_b{ci}", (cx, cy + .004, cz - .0035), chest)
        cloth.add(f"cch_c{ci}", (cx, cy - .002, cz - .0035), chest)
        cloth.add(f"cch_d{ci}", (cx, cy - .002, cz + .0035), chest)
    for ci in range(len(ch_path) - 1):
        cloth.face(f"cch_a{ci} cch_b{ci} cch_b{ci + 1} cch_a{ci + 1}", BRASS, (0, 0, 1.29))
        cloth.face(f"cch_d{ci} cch_a{ci} cch_a{ci + 1} cch_d{ci + 1}", BRASS, (0, .10, 1.20))
        cloth.face(f"cch_b{ci} cch_c{ci} cch_c{ci + 1} cch_b{ci + 1}", BRASS, (0, .10, 1.38))

    # Small sculpted 3D crimson corset lacing bow & tails right at the bottom of the back corset opening (above the belt).
    bk_knot = Vector((0, -.074, 1.188))
    w_bk = {"chest": .35, "spine": .65}
    for n, off in (("cbk0", (0, -.002, .005)), ("cbk1", (0, -.002, -.005)), ("cbl0", (.022, -.007, .010)), ("cbl1", (.024, -.007, -.008)), ("cbl2", (.012, -.012, .001))):
        cloth.add(n, bk_knot + Vector(off), w_bk)
    for line in ("cbk0 cbl0 cbl2", "cbl0 cbl1 cbl2", "cbl1 cbk1 cbl2", "cbk1 cbk0 cbl2"):
        cloth.face(line, RIBBON, bk_knot + Vector((.010, .02, 0)))
    for ti, (x0, x1, y, z) in enumerate(((.002, .008, -.076, 1.184), (.006, .013, -.083, 1.158), (.009, .016, -.088, 1.132))):
        cloth.add(f"cbt_a{ti}", (x0, y - .004, z), w_bk)
        cloth.add(f"cbt_b{ti}", (x1, y - .004, z), w_bk)
        cloth.add(f"cbt_c{ti}", (x1, y, z), w_bk)
        cloth.add(f"cbt_d{ti}", (x0, y, z), w_bk)
    for ti in range(2):
        cloth.face(f"cbt_a{ti} cbt_b{ti} cbt_b{ti + 1} cbt_a{ti + 1}", RIBBON, (0, 0, 1.16))
        cloth.face(f"cbt_b{ti} cbt_c{ti} cbt_c{ti + 1} cbt_b{ti + 1}", RIBBON, (0, -.08, 1.16))
        cloth.face(f"cbt_d{ti} cbt_a{ti} cbt_a{ti + 1} cbt_d{ti + 1}", RIBBON, (.05, -.08, 1.16))
    cloth.face("cbt_a2 cbt_b2 cbt_c2 cbt_d2", RIBBON, (.01, -.08, 1.16))

    cloth.mirror()

    # --- Full-360° High-Waist Belt, Compact Short Splayed Mini-Skirt, Peplum, Apron & Alchemist Hip Gear ---
    skirt = Cloth()
    COLUMNS = 30
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "chest", "thigh"} for v in f)]
    vcount = len(female.verts)
    figure = BVHTree.FromPolygons([Vector(v) for v in female.verts] + [Vector((-v.x, v.y, v.z)) for v in female.verts],
                                  chosen + [tuple(v + vcount for v in reversed(f)) for f in chosen])

    def spot(column, z, out, flare_scale=1.0, fold=0.0):
        turn = math.radians(90 - column * 360 / COLUMNS)
        way = Vector((math.cos(turn), math.sin(turn), 0))
        high = max(z, .895)
        near = max(((figure.ray_cast(Vector((0, -.004, level)) + way, -way)[0] or Vector()) - Vector((0, -.004, level))).to_2d().length for level in ((high,) if z > 1.04 else (high, high - .02)))
        # Compact, jaunty A-line mini-skirt flare starting right under the high belt (z = 1.138), keeping wrists clearly visible!
        fall = max(0.0, 1.138 - z)
        flare = float(np.interp(fall, (0.0, .06, .14, .24, .37), (0.0, .012, .032, .056, .082))) * flare_scale
        return Vector((0, -.004, z)) + way * (near + out + flare + fold)

    JOINTS = (.985, .880, .775)

    def sk_weight(column, z):
        if z >= 1.145:
            ch = float(np.interp(z, (1.145, 1.195), (0.0, .42)))
            return {"spine": 1 - ch, "chest": ch} if ch > .01 else {"spine": 1}
        spine = float(np.interp(z, (.985, 1.035, 1.085, 1.140), (.10, .42, .80, 1.0)))
        if z > .985:
            return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}
        loose = float(np.interp(z, (.930, .985), (1, 0)))
        past = float(np.interp(z, (.825, .920), (1, 0)))
        held = {"hips": 1 - loose} if loose < 1 else {}
        at = (column % COLUMNS) / 3.0 % 10.0
        for strip, share in ((int(at), 1 - at % 1), ((int(at) + 1) % 10, at % 1)):
            for k, part in enumerate((1 - past, past)):
                if share * part * loose > .001:
                    held[f"skirt{strip}_{k}"] = share * part * loose
        return held

    for c in range(10):
        skirt.strip(f"skirt{c}", [spot(c * 3, z, .010, flare_scale=.88) for z in JOINTS])

    # 1. Shorter, compact splayed pleated sky-blue mini-skirt (starts tight under the thin high belt at z = 1.148, ends at z = 0.775).
    sk_levels = (1.148, 1.080, 1.005, .930, .852, .775)
    for i, z in enumerate(sk_levels):
        pleat_amp = float(np.interp(z, (.775, 1.02, 1.148), (.012, .004, .0008)))
        sway = float(np.interp(z, (.775, .96), (.006, 0.0)))
        w_out = float(np.interp(z, (.95, 1.148), (.009, .0045)))
        for c in range(COLUMNS):
            fold = (.5 - c % 2) * pleat_amp
            at = spot(c, z, w_out, flare_scale=1.0, fold=fold)
            skirt.add(f"sk{i}_{c}", at, sk_weight(c, z), sway)
            skirt.add(f"sk{i}_{c}_in", at + (Vector((0, -.004, z)) - at).normalized() * .0045, sk_weight(c, z), sway)
    for i in range(len(sk_levels) - 1):
        for c in range(COLUMNS):
            d = (c + 1) % COLUMNS
            quad = [f"sk{i}_{c}", f"sk{i}_{d}", f"sk{i + 1}_{d}", f"sk{i + 1}_{c}"]
            for suffix, stuff in (("", SKIRT), ("_in", LINING)):
                q = [n + suffix for n in (quad if c % 2 else quad[1:] + quad[:1])]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    skirt.face(f, stuff, (0, -.004, sum(skirt.points[n].z for n in f) / 3), stuff == LINING)
    for c in range(COLUMNS):
        d = (c + 1) % COLUMNS
        skirt.face([f"sk0_{c}", f"sk0_{d}", f"sk0_{d}_in", f"sk0_{c}_in"], SKIRT, (0, -.004, .5))
        skirt.face([f"sk5_{c}", f"sk5_{d}", f"sk5_{d}_in", f"sk5_{c}_in"], SKIRT, (0, -.004, 1.5))

    # 2. Compact high blue hip peplum / vest tails hugging tight at the waist and flaring gently below the belt.
    pep_cols = list(range(3, 28))
    pep_hem = lambda c: 1.045 - .062 * math.sin(math.pi * (c - 3) / 24.0) ** 0.72
    for i, t in enumerate((0.0, .35, .70, 1.0)):
        for c in pep_cols:
            z = 1.144 + (pep_hem(c) - 1.144) * t
            out = .010 + .014 * t
            sway = .0025 * t
            at = spot(c, z, out, flare_scale=1.04)
            skirt.add(f"pep{i}_{c}", at, sk_weight(c, z), sway)
            skirt.add(f"pep{i}_{c}_in", at + (Vector((0, -.004, z)) - at).normalized() * .0038, sk_weight(c, z), sway)
    for i in range(3):
        for c, d in zip(pep_cols, pep_cols[1:]):
            quad = [f"pep{i}_{c}", f"pep{i}_{d}", f"pep{i + 1}_{d}", f"pep{i + 1}_{c}"]
            for suffix, stuff in (("", PEPLUM), ("_in", LINING)):
                q = [n + suffix for n in quad]
                skirt.face(q, stuff, (0, -.004, sum(skirt.points[n].z for n in q) / 4), stuff == LINING)
        for c, inward_c in ((pep_cols[0], pep_cols[1]), (pep_cols[-1], pep_cols[-2])):
            skirt.face([f"pep{i}_{c}", f"pep{i + 1}_{c}", f"pep{i + 1}_{c}_in", f"pep{i}_{c}_in"], PEPLUM, skirt.points[f"pep{i}_{inward_c}"])
    for c, d in zip(pep_cols, pep_cols[1:]):
        skirt.face([f"pep3_{c}", f"pep3_{d}", f"pep3_{d}_in", f"pep3_{c}_in"], PEPLUM, (0, -.004, 1.5))

    # 3. Compact crisp pleated white front apron (z = 1.140 down to 0.834..0.862).
    apron_cols = list(range(-5, 6))
    APRON_HEM = (.862, .850, .842, .837, .834, .833, .834, .837, .842, .850, .862)
    ap_levels = (1.140, 1.074, 1.000, .922)
    for i in range(len(ap_levels) + 1):
        for idx, c in enumerate(apron_cols):
            z = ap_levels[i] if i < len(ap_levels) else APRON_HEM[idx]
            pleat = (.5 - c % 2) * float(np.interp(z, (.83, 1.08), (.0075, .0015)))
            ap_out = float(np.interp(z, (.95, 1.140), (.017, .010)))
            at = spot(c, z, ap_out, flare_scale=1.02, fold=pleat)
            sway = float(np.interp(z, (.83, 1.00), (.005, 0.0)))
            skirt.add(f"ap{i}_{c}", at, sk_weight(c, z), sway)
            skirt.add(f"ap{i}_{c}_in", at + (Vector((0, -.004, z)) - at).normalized() * .004, sk_weight(c, z), sway)
    for i in range(len(ap_levels)):
        for c, d in zip(apron_cols, apron_cols[1:]):
            quad = [f"ap{i}_{c}", f"ap{i}_{d}", f"ap{i + 1}_{d}", f"ap{i + 1}_{c}"]
            for suffix, stuff in (("", APRON), ("_in", LINING)):
                if suffix and i < len(ap_levels) - 2:
                    continue
                q = [n + suffix for n in (quad if c % 2 else quad[1:] + quad[:1])]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    skirt.face(f, stuff, (0, -.004, sum(skirt.points[n].z for n in f) / 3), stuff == LINING)
        for c, inward_c in ((-5, -4), (5, 4)):
            skirt.face([f"ap{i}_{c}", f"ap{i + 1}_{c}", f"ap{i + 1}_{c}_in", f"ap{i}_{c}_in"], APRON, skirt.points[f"ap{i}_{inward_c}"])
    for c, d in zip(apron_cols, apron_cols[1:]):
        skirt.face([f"ap4_{c}", f"ap4_{d}", f"ap4_{d}_in", f"ap4_{c}_in"], APRON, (0, -.004, 1.5))

    # 4. Thinner, snug High Empire-Waist Leather Belt (z = 1.134 .. 1.180, tight to her snatched waist!).
    B_LO, B_HI = 1.134, 1.180
    b_mid = (B_LO + B_HI) / 2
    belt_ring = (("b0_", B_HI, .002), ("b1_", B_HI, .0095), ("b2_", b_mid, .0110), ("b3_", B_LO, .0100), ("b4_", B_LO, .0025))
    for prefix, z, out in belt_ring:
        for c in range(0, COLUMNS, 2):
            skirt.add(f"{prefix}{c}", spot(c, z, out, flare_scale=0.0), sk_weight(c, z))
    for hi, lo in zip(belt_ring, belt_ring[1:]):
        for c in range(0, COLUMNS, 2):
            d = (c + 2) % COLUMNS
            skirt.face(f"{hi[0]}{c} {hi[0]}{d} {lo[0]}{d} {lo[0]}{c}", BELT, (0, -.004, b_mid))

    b_front = skirt.points["b2_0"].y
    bw = sk_weight(0, b_mid)
    for tag, xw, zh, dy in (("bk_b", .020, .018, -.002), ("bk_f", .018, .016, .007), ("bk_h", .011, .009, .007), ("bk_d", .011, .009, .001)):
        for k, (sx, sz) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            skirt.add(f"{tag}{k}", (sx * xw, b_front + dy, b_mid + sz * zh), bw)
    for k in range(4):
        m = (k + 1) % 4
        skirt.face(f"bk_b{k} bk_b{m} bk_f{m} bk_f{k}", BRASS, (0, b_front - .02, b_mid))
        skirt.face(f"bk_f{k} bk_f{m} bk_h{m} bk_h{k}", BRASS, (0, b_front - .05, b_mid))
        skirt.face(f"bk_h{k} bk_h{m} bk_d{m} bk_d{k}", BRASS, (0, b_front + .04, b_mid))
    for tag, dy in (("pg_b", .0015), ("pg_f", .007)):
        for k, (x, z) in enumerate(((-.011, -.003), (.007, -.003), (.007, .003), (-.011, .003))):
            skirt.add(f"{tag}{k}", (x, b_front + dy, b_mid + z), bw)
    skirt.face("pg_f0 pg_f1 pg_f2 pg_f3", BRASS, (0, b_front - .05, b_mid))

    for side_idx, col_m in enumerate((4, 26)):
        mc = spot(col_m, b_mid, .0125, flare_scale=0.0)
        m_out = Vector((mc.x, mc.y + .004, 0)).normalized()
        m_tan = Vector((-m_out.y, m_out.x, 0)).normalized()
        mw = sk_weight(col_m, b_mid)
        for k in range(8):
            ang = k * math.pi / 4.0
            rm = .011 if k % 2 == 0 else .0088
            off = m_tan * (math.cos(ang) * rm) + Vector((0, 0, math.sin(ang) * rm))
            skirt.add(f"bm{side_idx}_f{k}", mc + off + m_out * .0045, mw)
            skirt.add(f"bm{side_idx}_b{k}", mc + off - m_out * .002, mw)
        skirt.face([f"bm{side_idx}_f{k}" for k in range(8)], BRASS, mc - m_out * .04)
        for k in range(8):
            m = (k + 1) % 8
            skirt.face(f"bm{side_idx}_f{k} bm{side_idx}_f{m} bm{side_idx}_b{m} bm{side_idx}_b{k}", BRASS, mc)

    # 5. Draped 3D Brass Filigree Hip Chain right across the upper apron below the thin high belt.
    hip_cols = list(range(-5, 6))
    for idx, c in enumerate(hip_cols):
        dip = .016 * math.cos(math.pi * c / 10.0)
        z_ch = 1.092 - dip
        pt = spot(c, z_ch, .021, flare_scale=1.02)
        out_v = Vector((pt.x, pt.y + .004, 0)).normalized()
        hw = sk_weight(c, z_ch)
        skirt.add(f"hc_a{idx}", pt + out_v * .0038 + Vector((0, 0, .0038)), hw, .002)
        skirt.add(f"hc_b{idx}", pt + out_v * .0038 - Vector((0, 0, .0038)), hw, .002)
        skirt.add(f"hc_c{idx}", pt - out_v * .002 - Vector((0, 0, .0038)), hw, .002)
        skirt.add(f"hc_d{idx}", pt - out_v * .002 + Vector((0, 0, .0038)), hw, .002)
    for idx in range(len(hip_cols) - 1):
        mid_z = 1.076
        skirt.face(f"hc_a{idx} hc_b{idx} hc_b{idx + 1} hc_a{idx + 1}", BRASS, (0, -.004, mid_z))
        skirt.face(f"hc_d{idx} hc_a{idx} hc_a{idx + 1} hc_d{idx + 1}", BRASS, (0, -.004, mid_z - .15))
        skirt.face(f"hc_b{idx} hc_c{idx} hc_c{idx + 1} hc_b{idx + 1}", BRASS, (0, -.004, mid_z + .15))
    hcc = spot(0, 1.076, .024, flare_scale=1.02)
    hcw = sk_weight(0, 1.070)
    for k in range(6):
        ang = k * math.pi / 3.0
        off = Vector((math.cos(ang) * .013, 0, math.sin(ang) * .010))
        skirt.add(f"hcm_f{k}", hcc + off + Vector((0, .0055, 0)), hcw, .002)
        skirt.add(f"hcm_b{k}", hcc + off + Vector((0, -.002, 0)), hcw, .002)
    skirt.face([f"hcm_f{k}" for k in range(6)], BRASS, (0, 0, 1.07))
    for k in range(6):
        m = (k + 1) % 6
        skirt.face(f"hcm_f{k} hcm_f{m} hcm_b{m} hcm_b{k}", BRASS, hcc)

    # 6. Alchemist Tech/Gear Jewelry & Glowing Elixir Vials tucked neatly against the compact skirt!
    def add_hip_gear(tag, col, z_top, z_cen, radius, depth, strap_stuff, gear_teeth=True):
        pt_top = spot(col, z_top, .024, flare_scale=1.03)
        pt_mid = spot(col, (z_top + z_cen) / 2, .027, flare_scale=1.04)
        pt_cen = spot(col, z_cen, .030, flare_scale=1.05)
        out_v = Vector((pt_cen.x, pt_cen.y + .004, 0)).normalized()
        tan_v = Vector((-out_v.y, out_v.x, 0)).normalized()
        for si, (pt, z) in enumerate(((pt_top, z_top), (pt_mid, (z_top + z_cen) / 2), (pt_cen + Vector((0, 0, radius)), z_cen + radius))):
            hw = sk_weight(col, z)
            skirt.add(f"{tag}_sa{si}", pt - tan_v * .0048 + out_v * .0035, hw, .004)
            skirt.add(f"{tag}_sb{si}", pt + tan_v * .0048 + out_v * .0035, hw, .004)
            skirt.add(f"{tag}_sc{si}", pt + tan_v * .0048 - out_v * .0025, hw, .004)
            skirt.add(f"{tag}_sd{si}", pt - tan_v * .0048 - out_v * .0025, hw, .004)
        for si in range(2):
            skirt.face(f"{tag}_sa{si} {tag}_sb{si} {tag}_sb{si + 1} {tag}_sa{si + 1}", strap_stuff, pt_mid - out_v * .05)
            skirt.face(f"{tag}_sb{si} {tag}_sc{si} {tag}_sc{si + 1} {tag}_sb{si + 1}", strap_stuff, pt_mid - tan_v * .05)
            skirt.face(f"{tag}_sd{si} {tag}_sa{si} {tag}_sa{si + 1} {tag}_sd{si + 1}", strap_stuff, pt_mid + tan_v * .05)
        ww = sk_weight(col, z_cen)
        sides = 12 if gear_teeth else 8
        for k in range(sides):
            ang = k * 2 * math.pi / sides
            r = radius * (1.14 if (gear_teeth and k % 2 == 0) else 0.94 if gear_teeth else 1.0)
            off = tan_v * (math.cos(ang) * r) + Vector((0, 0, math.sin(ang) * r))
            skirt.add(f"{tag}_f{k}", pt_cen + off + out_v * depth, ww, .005)
            skirt.add(f"{tag}_b{k}", pt_cen + off - out_v * (depth * .65), ww, .005)
        skirt.face([f"{tag}_f{k}" for k in range(sides)], BRASS, pt_cen - out_v * .05)
        skirt.face([f"{tag}_b{k}" for k in range(sides)], BRASS, pt_cen + out_v * .05)
        for k in range(sides):
            m = (k + 1) % sides
            skirt.face(f"{tag}_f{k} {tag}_f{m} {tag}_b{m} {tag}_b{k}", BRASS, pt_cen)
        return pt_cen

    def add_vial(tag, col, z_top, height=.050, radius=.0115):
        base_top = spot(col, z_top, .026, flare_scale=1.04)
        out_v = Vector((base_top.x, base_top.y + .004, 0)).normalized()
        tan_v = Vector((-out_v.y, out_v.x, 0)).normalized()
        cen = base_top + out_v * .006
        rings = (
            ("cap1", 0.0, radius * .62, BRASS),
            ("cap0", -.010, radius * .68, BRASS),
            ("neck", -.014, radius * .52, BRASS),
            ("shld", -.020, radius, VIAL),
            ("body", -(height - .011), radius * 1.05, VIAL),
            ("bot0", -(height - .004), radius * .86, BRASS),
            ("bot1", -height, radius * .55, BRASS),
        )
        for rname, dz, r, _ in rings:
            vw = sk_weight(col, z_top + dz)
            for k in range(6):
                ang = k * math.pi / 3.0
                off = out_v * (math.cos(ang) * r) + tan_v * (math.sin(ang) * r)
                skirt.add(f"{tag}_{rname}{k}", cen + off + Vector((0, 0, dz)), vw, .004)
        for (a_n, a_dz, _, _), (b_n, b_dz, _, stf) in zip(rings, rings[1:]):
            mid_v = cen + Vector((0, 0, (a_dz + b_dz) / 2))
            for k in range(6):
                m = (k + 1) % 6
                skirt.face(f"{tag}_{a_n}{k} {tag}_{a_n}{m} {tag}_{b_n}{m} {tag}_{b_n}{k}", stf, mid_v)
        skirt.face([f"{tag}_cap1{k}" for k in range(6)], BRASS, cen + Vector((0, 0, -.04)))
        skirt.face([f"{tag}_bot1{k}" for k in range(6)], BRASS, cen + Vector((0, 0, .02)))

    # Left-front hip: brass astrolabe pocket-watch compass on crimson strap + glowing elixir vial right beside it.
    w_cen = add_hip_gear("pw", 24.5, 1.105, .895, .022, .0065, RIBBON, gear_teeth=True)
    add_vial("vl_l", 22.8, 1.095, height=.054, radius=.0115)
    # Right-front hip: brass clockwork cogwheel charm on brass chain + paired glowing mini alchemist flask.
    g_cen = add_hip_gear("rcg", 5.5, 1.105, .930, .018, .0055, BRASS, gear_teeth=True)
    add_vial("vl_r", 7.2, 1.090, height=.048, radius=.0105)

    assert not cloth.points.keys() & skirt.points.keys()
    cloth.points |= skirt.points
    cloth.weights |= skirt.weights
    cloth.sway |= skirt.sway
    cloth.polygons += skirt.polygons
    cloth.stuff += skirt.stuff
    cloth.bones = skirt.bones

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front = forward > .010
        round_ = np.mod(90 - np.degrees(np.arctan2(forward + .004, p[:, 0])), 360) / 360 * COLUMNS
        ridge = np.abs(np.mod(round_, 2) - 1)
        shade = (n[:, 2] > .38).astype(int) - (n[:, 2] < -.35).astype(int)
        weave = cosmetics.threads(column, deep, rows)
        pleat_n = np.modf(np.abs(np.sin(np.floor((column + deep) / 2) * 12.9898) * 43758.5453))[0]
        damask = (np.mod(column + rows, 6) == 0) & (np.mod(column - rows, 6) == 0)

        # 0..5: Cream ivory linen blouse, gathered elbow puff, and TIGHTLY CLOTH-WRAPPED FOREARMS (diagonal overlapping wraps!).
        blouse = np.clip(4 - weave + shade, 1, 5)
        blouse = np.where((side > .110) & (z > 1.29) & (pleat_n > .54), 3, blouse)
        blouse = np.where((side > .110) & (np.abs(z - 1.085) < .020) & (pleat_n > .42), 2, blouse)
        blouse = np.where((side > .110) & (np.abs(z - 1.085) < .007), 1, blouse)  # Elbow gather band.
        # Tightly wrapped forearm cloth bandages (z = 0.95 .. 1.078): diagonal spiral wrap seams & crisp highlights!
        fore_wrap = (side > .130) & (z < 1.078) & (z > .945)
        wrap_phase = np.mod((z * 48.0) + (forward * 14.0) + (side * 10.0), 1.0)
        wrap_tone = np.where(wrap_phase < .16, 1, np.where(wrap_phase < .30, 2, np.where(wrap_phase > .84, 5, 4)))
        blouse = np.where(fore_wrap, np.clip(wrap_tone + (n[:, 2] > .35).astype(int) - (n[:, 2] < -.35).astype(int), 1, 5), blouse)
        # High standing collar trim & subtle gold top piping.
        blouse = np.where((side < .070) & (z > 1.385) & (z < 1.396), 2, blouse)
        blouse = np.where((side < .070) & (z > 1.445) & (np.mod(column + deep, 2) == 0), 22, blouse)

        # 6..11: Tailored skintight sky-blue vest with damask weave, gold piping, brass placket buttons & open-skin laced corset back!
        v_cut = np.interp(z, (1.195, 1.255, 1.320, 1.380), (.012, .022, .033, .041))
        v_open = front & (z > 1.195) & (side < v_cut)
        vest_blue = np.clip(9 - weave + shade + damask.astype(int), 6, 11)
        p_seam = np.interp(z, (1.13, 1.19, 1.26, 1.35), (.038, .044, .057, .051))
        vest_blue = np.where((np.abs(side - p_seam) < .0045) & (z < 1.35), 7, vest_blue)
        vest_blue = np.where((np.abs(side - p_seam) < .0045) & (z < 1.34) & (np.mod(rows, 5) == 0), 22, vest_blue)
        v_edge = front & (z > 1.195) & (np.abs(side - v_cut) < .0060)
        vest_blue = np.where(v_edge, np.where(np.mod(rows, 2) == 0, 22, 11), vest_blue)
        v_btn = front & (z > 1.186) & (z <= 1.225) & (side < .008) & (np.mod(rows, 4) == 0)
        vest_blue = np.where(v_btn, 23, vest_blue)

        # Back laced corset closure (z = 1.180 .. 1.356): framed neatly below the closed back yoke, with solid crimson criss-cross laces over bare skin!
        back_face = (stuff == VEST) & (forward < -.015) & (n[:, 1] < -.25)
        c_gap = np.interp(z, (1.180, 1.235, 1.295, 1.345, 1.358), (.017, .023, .030, .031, .022))
        in_corset = back_face & (z >= 1.180) & (z <= 1.356) & (side < c_gap)
        # Tailored dark-blue boning strip & brass grommet eyelets framing the sides and top edge of the corset opening.
        c_border = back_face & (z >= 1.178) & (z <= 1.365) & (
            ((side >= c_gap) & (side < c_gap + .0095) & (z <= 1.358))
            | ((z > 1.356) & (z <= 1.365) & (side < c_gap + .0095))
        )
        c_eyelet = c_border & (z > 1.190) & (z < 1.352) & (np.abs(side - (c_gap + .0045)) < .0038) & (np.mod(rows, 4) == 0)
        vest_blue = np.where(c_border, 7, vest_blue)
        vest_blue = np.where(c_border & ((side > c_gap + .0070) | (z > 1.362)), 11, vest_blue)
        vest_blue = np.where(c_eyelet, 23, vest_blue)
        # Bold, solid crimson criss-cross corset laces (wide enough to stay 100% unbroken at pixel resolution!).
        c_climb = np.mod((z - 1.188) * cosmetics.DENSITY, 8) / 8.0
        c_wave = (2.0 * np.abs(2.0 * c_climb - 1.0) - 1.0) * (c_gap + .004)
        d_cord = np.minimum(np.abs(p[:, 0] - c_wave), np.abs(p[:, 0] + c_wave))
        c_cord = in_corset & (z > 1.184) & (z < 1.354) & (d_cord < .0080)
        c_cord_core = c_cord & (d_cord < .0042)
        corset_skin = in_corset & ~c_cord
        vest_blue = np.where(c_cord, np.where(c_cord_core, 19, 17), vest_blue)

        vest_open_blouse = np.clip(4 + (n[:, 2] > .25).astype(int) - (np.mod(column, 2) == 0).astype(int), 2, 5)
        vest_t = np.where(v_open, vest_open_blouse, vest_blue)

        # 6..11: Compact shorter splayed pleated sky-blue mini-skirt with ornate dark-blue & brass filigree hem border.
        sk_t = np.clip(9 - weave + shade + damask.astype(int), 6, 11)
        sk_t = np.where((ridge < .18) & (z < 1.06), 11, sk_t)
        sk_t = np.where((ridge > .76) & (z < 1.08), 7, sk_t)
        sk_t = np.where((ridge > .90) & (z < 1.06), 6, sk_t)
        sk_t = np.where((z > .782) & (z < .802), 7, sk_t)
        sk_t = np.where((z > .788) & (z < .798) & (np.mod(np.floor(round_ * 4), 2) == 0), 22, sk_t)
        sk_t = np.where((z > .806) & (z < .814), 11, sk_t)
        sk_t = np.where((z > .82) & (z < 1.04) & (forward > .05) & (side < .13), np.maximum(sk_t - 1, 6), sk_t)

        # 6..11: Compact raised hip peplum with brass-piped border & damask texture.
        pep_t = np.clip(9 - weave + shade + damask.astype(int), 6, 11)
        pep_hem_z = 1.045 - .062 * np.sin(np.pi * np.clip((round_ - 3.0) / 24.0, 0.0, 1.0)) ** 0.72
        pep_edge = (z < pep_hem_z + .013) & (z > pep_hem_z - .006)
        pep_t = np.where(pep_edge, np.where(np.mod(column + deep, 2) == 0, 22, 11), pep_t)

        # 0..5: Crisp short pleated white front apron with embroidered eyelet lace & gold hem trim.
        ap_t = np.clip(4 - weave + shade, 2, 5)
        ap_t = np.where(ridge < .22, 5, ap_t)
        ap_t = np.where(ridge > .76, 2, ap_t)
        ap_off = np.where(round_ > COLUMNS / 2, round_ - COLUMNS, round_)
        ap_hem_z = np.interp(ap_off, np.arange(-5, 6), APRON_HEM)
        ap_band = z - ap_hem_z
        ap_t = np.where((ap_band > .004) & (ap_band < .024) & (np.mod(column + rows, 2) == 0), 5, ap_t)
        ap_t = np.where((ap_band > .012) & (ap_band < .020) & (np.mod(column, 3) == 0), 22, ap_t)
        ap_t = np.where((ap_band > .024) & (ap_band < .031), 2, ap_t)

        # 12..16: Thinner high empire-waist leather belt (z = 1.134 .. 1.180) with crimson cinch strap & brass grommets.
        belt_t = np.clip(14 + shade, 12, 16)
        belt_t = np.where((z > 1.147) & (z < 1.167), np.clip(18 + shade, 17, 20), belt_t)
        belt_t = np.where((np.abs(z - 1.175) < .0035) | (np.abs(z - 1.139) < .0035), 12, belt_t)
        belt_stud = (np.abs(z - 1.157) < .005) & (side > .034) & (np.mod(column + deep, 5) == 0)
        belt_t = np.where(belt_stud, 23, belt_t)

        # 12..16: Layered leather wrist wraps with stitched wrap grooves & brass rivet trim.
        cuff_t = np.clip(14 + shade, 12, 16)
        cuff_t = np.where((np.mod(rows, 3) == 0) & (z > .890) & (z < .960), 12, cuff_t)
        cuff_t = np.where(((np.abs(z - .904) < .0055) | (np.abs(z - .950) < .0055)) & (np.mod(column + deep, 3) == 0), 22, cuff_t)

        # 17..20: Crimson neck ribbon bow & hip strap.
        rib_t = np.clip(18 + (n[:, 2] > .2).astype(int) + (n[:, 1] > .5).astype(int) - (n[:, 2] < -.3).astype(int), 17, 20)

        # 21..23: Burnished antique brass hardware (gears, brooches, chains, buckle, pocket watch dial).
        brass_t = np.clip(22 + (n[:, 2] > .22).astype(int) - (n[:, 2] < -.3).astype(int), 21, 23)
        pw_d = np.hypot(p[:, 0] - w_cen.x, z - w_cen.z)
        brass_t = np.where((stuff == BRASS) & (z < .96) & (p[:, 0] < 0) & (pw_d < .013), np.where(pw_d < .0045, 13, np.where(np.mod(column + rows, 2) == 0, 5, 27)), brass_t)
        cg_d = np.hypot(p[:, 0] - g_cen.x, z - g_cen.z)
        brass_t = np.where((stuff == BRASS) & (z < .98) & (p[:, 0] > 0) & (cg_d < .0075), 12, brass_t)

        # 26..27: Glowing alchemist elixir glass vials.
        vial_t = np.where((n[:, 2] > .15) | (np.mod(column + deep, 3) == 0), 27, 26)

        lining_t = np.where(z > 1.10, 1, 6)
        tone = np.select(
            [stuff == VEST, stuff == SKIRT, stuff == APRON, stuff == PEPLUM, stuff == LINING, stuff == BELT, stuff == LEATHER, stuff == RIBBON, stuff == BRASS, stuff == VIAL],
            [vest_t, sk_t, ap_t, pep_t, lining_t, belt_t, cuff_t, rib_t, brass_t, vial_t],
            blouse,
        )
        rgb_out = cosmetics.dye(cosmetics.ALCHEMIST, tone)
        skin_rgb = np.array(cosmetics.rgb(cosmetics.SKIN[2]), dtype=np.uint8)
        return np.where(corset_skin[:, None], skin_rgb, rgb_out)

    return cloth.result(paint)


def alchemist_boots():
    """Rare alchemist bottom: delicate ivory laced panties with sheer floral lace panels, brass eyelets and crimson ribbon lacing, lace-topped thigh-high cream stockings with studded crimson garter straps and brass buckles, and tall chunky layered-cuff heeled chestnut leather boots with alchemist brass gear/gauge cuff accents (no pistons)."""
    called = {i: name for name, i in body.points.items()}

    # --- 1. Laced panties via second_skin() (+2.4 mm flush on pelvis, high-cut outer hip with zero side droop) ---
    wanted = {f"navel_edge{i}" for i in range(14)} | {f"navel{i}" for i in range(7)}
    drop_hip = {"seat1c", "seat1f", "seat1h", "seat1d", "seat2c", "seat2f", "seat2h", "seat2d", "seat3h", "seat3d", "seat4d"}
    panty_faces = [tuple(f) for f in body.faces if all((called[v] in wanted or called[v].startswith(("band", "side", "groin", "seat", "fork"))) and called[v] not in drop_hip for v in f)]

    def reshape_panties(pts, wts):
        for name, at in pts.items():
            if at.x == 0 and at.y < -.05 and .875 < at.z < 1.00:
                at.y = min(at.y, -.108 if at.z < .985 else -.094)
        for name, y in (("seat0i", -.112), ("seat1i", -.114), ("seat2i", -.110), ("seat3i", -.101), ("groin0", .104), ("fork0", .082), ("fork1", .084)):
            if name in pts:
                pts[name].y = y
        for name, at in pts.items():
            if name.startswith("navel"):
                dip = .018 * max(0.0, 1.0 - at.x / .095) * (1.0 if at.y > 0 else .4)
                at.z = min(at.z, .996 - dip)
        for names, share in ((("seat2i", "seat2s"), .20), (("seat3i", "seat3s"), .24), (("seat4i", "seat4s"), .28)):
            for name in names:
                if name in wts:
                    wts[name] = {"hips": 1 - share, "thigh": share}

    points, polygons, weights = second_skin(panty_faces, .0024, reshape_panties, 0.0, "side1")

    # --- 2. Thigh-high cream stockings via second_skin() (+2.0 mm off skin, calf z=0.452 up to mid-thigh z=0.676) ---
    stocking_faces = [tuple(f) for i, f in enumerate(body.faces) if any({"thigh", "shin"} & set(body.weights[v]) for v in f) and min(body.verts[v].z for v in f) >= .44 and max(body.verts[v].z for v in f) <= .72]

    def reshape_stockings(pts, wts):
        for k, z_top in (("a", .660), ("b", .674), ("c", .676), ("d", .670), ("e", .660), ("f", .656), ("g", .658)):
            if "mid" + k in pts:
                pts["mid" + k].z = z_top

    s_pts, s_polys, s_wts = second_skin(stocking_faces, .0020, reshape_stockings, 0.0, "midc")
    s_off = len(points)
    points += s_pts
    weights += s_wts
    polygons += [tuple(i + s_off for i in f) for f in s_polys]

    # --- 3. 3D Crimson Garter Straps + Brass Buckles, and Tall Chunky Layered-Cuff Heeled Leather Boots (NO pistons!) ---
    cloth = Cloth()
    BOOT, SOLE, STRAP, BRASS, GARTER = range(5)
    brass_centers = []

    def add_cog(tag, center, out_v, tan_v, radius, depth, held, sides=8, cog=True):
        """Adds a crisp 3D brass cogwheel or octagonal boss on a boot or garter surface."""
        for k in range(sides):
            ang = k * 2 * math.pi / sides
            r = radius * (1.14 if (cog and k % 2 == 0) else 0.90 if cog else 1.0)
            off = tan_v * (math.cos(ang) * r) + Vector((0, 0, math.sin(ang) * r))
            cloth.add(f"{tag}_f{k}", center + off + out_v * depth, held)
            cloth.add(f"{tag}_b{k}", center + off - out_v * .002, held)
        cloth.face([f"{tag}_f{k}" for k in range(sides)], BRASS, center - out_v * .05)
        for k in range(sides):
            m = (k + 1) % sides
            cloth.face(f"{tag}_f{k} {tag}_f{m} {tag}_b{m} {tag}_b{k}", BRASS, center)
        brass_centers.append((center + out_v * (depth * .5), radius * 1.25))

    # Thigh cross-section at z = 0.646 for a snug raised crimson garter strap.
    skin = lambda name: female.verts[body.points[name]]
    g_ring = []
    for k in "abcdefg":
        p_hi, p_lo = skin("mid" + k), skin("cap" + k)
        t = (.646 - p_lo.z) / max(p_hi.z - p_lo.z, 1e-5)
        g_ring.append(p_lo.lerp(p_hi, t))
    g_center = sum(g_ring, Vector()) / len(g_ring)
    g_samples = []
    for tag, dz, out in (("in0", -.009, .001), ("out0", -.009, .0075), ("out1", .009, .0075), ("in1", .009, .001)):
        for i, gp in enumerate(g_ring):
            way = Vector((gp.x - g_center.x, gp.y - g_center.y, 0)).normalized()
            pt = Vector((max(.002, gp.x + way.x * out), gp.y + way.y * out, gp.z + dz))
            cloth.add(f"gar_{tag}{i}", pt, body.THIGH)
            if tag.startswith("out"):
                g_samples.append(tuple(pt))
    for i in range(7):
        k = (i + 1) % 7
        cloth.face(f"gar_in0{i} gar_in0{k} gar_out0{k} gar_out0{i}", GARTER, g_center + Vector((0, 0, .08)))
        cloth.face(f"gar_out0{i} gar_out0{k} gar_out1{k} gar_out1{i}", GARTER, g_center)
        cloth.face(f"gar_out1{i} gar_out1{k} gar_in1{k} gar_in1{i}", GARTER, g_center + Vector((0, 0, -.08)))

    # Raised 3D brass buckle on the front-outer thigh garter strap.
    gb_p = g_ring[1].lerp(g_ring[2], .42)
    gb_out = Vector((gb_p.x - g_center.x, gb_p.y - g_center.y, 0)).normalized()
    gb_tan = Vector((-gb_out.y, gb_out.x, 0)).normalized()
    gb_pos = gb_p + gb_out * .007
    for tag, d in (("b", -.002), ("f", .007)):
        for k, (u, v) in enumerate(((-.012, -.011), (.012, -.011), (.012, .011), (-.012, .011))):
            cloth.add(f"gbk_{tag}{k}", gb_pos + gb_tan * u + Vector((0, 0, v)) + gb_out * d, body.THIGH)
    cloth.face("gbk_f0 gbk_f1 gbk_f2 gbk_f3", BRASS, g_center)
    for k in range(4):
        m = (k + 1) % 4
        cloth.face(f"gbk_f{k} gbk_f{m} gbk_b{m} gbk_b{k}", BRASS, gb_pos)
    brass_centers.append((gb_pos + gb_out * .004, .017))

    # --- Sculpted Heeled Boot Foot & Sole (sleek almond toe, arched instep cutout, tapered fantasy heel) ---
    sole = (
        (.006, .154), (.030, .172), (.062, .164), (.090, .136), (.092, .058), (.084, -.014),
        (.074, -.070), (.046, -.086), (.018, -.074), (.006, -.026), (.004, .058), (.004, .122),
    )
    ground_z = (-.006, -.006, -.006, -.006, -.006, .024, -.006, -.006, -.006, .024, -.006, -.006)
    welt_z = (.014, .014, .014, .014, .016, .034, .020, .022, .020, .034, .016, .014)
    tops = (.048, .048, .048, .052, .068, .076, .080, .082, .080, .076, .068, .052)
    middle = Vector((.046, .040))
    for i, at in enumerate(sole):
        inwards = (middle - Vector(at)).normalized()
        heel_pinch = .009 if i in (6, 7, 8) else 0.0
        for name, z, inset in (("ground", ground_z[i], .002 + heel_pinch), ("welt", welt_z[i], heel_pinch * .45), ("vamp", welt_z[i] + .001, .003), ("top", tops[i], .006)):
            x, y = Vector(at) + inwards * inset
            cloth.add(f"{name}{i}", (max(x, .002), y, z), body.FOOT)
    cloth.add("tongue0", (.028, .088, .074), body.FOOT)
    cloth.add("tongue1", (.064, .084, .074), body.FOOT)

    # Slim lower boot shaft rising smoothly to the knee, ready for the layered double-tier leather cuff!
    shaft = {
        "ankle": (.110, ((.066, .040), (.080, -.016), (.068, -.066), (.046, -.074), (.024, -.066), (.010, -.020), (.028, .042)), body.FOOT),
        "low": (.185, ((.064, .014), (.078, -.026), (.066, -.064), (.046, -.070), (.025, -.064), (.011, -.028), (.031, .018)), body.SHIN),
        "mid": (.278, ((.072, .012), (.092, -.033), (.077, -.080), (.049, -.088), (.022, -.080), (.006, -.042), (.032, .020)), body.SHIN),
        "upper": (.358, ((.086, .018), (.106, -.038), (.088, -.096), (.052, -.106), (.020, -.098), (.002, -.044), (.032, .026)), body.SHIN),
        "knee": (.456, ((.084, .028), (.104, -.024), (.086, -.080), (.050, -.088), (.020, -.080), (.002, -.028), (.030, .032)), body.SHIN),
        "rim": (.448, ((.072, .014), (.088, -.024), (.074, -.068), (.050, -.074), (.030, -.068), (.010, -.028), (.036, .018)), body.SHIN),
    }
    for name, (z, ring, held) in shaft.items():
        for i, (x, y) in enumerate(ring, 4):
            cloth.add(f"{name}{i}", (x, y, z), held)

    inside = (.046, .030, .030)
    for i in range(12):
        k = (i + 1) % 12
        for hi, lo, stuff in (("welt", "ground", SOLE), ("top", "vamp", BOOT)):
            cloth.face(f"{hi}{i} {hi}{k} {lo}{k} {lo}{i}", stuff, inside)
        cloth.face(f"welt{i} welt{k} vamp{k} vamp{i}", SOLE, (.046, .040, -1))
    cloth.face("ground0 ground1 ground2 ground3 ground4 ground10 ground11", SOLE, inside)
    cloth.face("ground4 ground5 ground9 ground10", SOLE, (.046, .010, .060))
    cloth.face("ground5 ground6 ground7 ground8 ground9", SOLE, (.046, -.055, .040))

    for line in ("top0 top1 top2 top3 tongue1 tongue0 top11", "top3 top4 tongue1", "top11 tongue0 top10", "tongue0 tongue1 ankle4 ankle10", "top4 ankle4 tongue1", "top10 tongue0 ankle10"):
        cloth.face(line, BOOT, inside)
    for i in range(4, 10):
        cloth.face(f"top{i} top{i + 1} ankle{i + 1} ankle{i}", BOOT, (.046, -.010, .060))
    sh_names = list(shaft)
    for lo, hi in zip(sh_names, sh_names[1:]):
        for i in range(4, 11):
            k = 4 + (i - 3) % 7
            cloth.face(f"{lo}{i} {lo}{k} {hi}{k} {hi}{i}", BOOT, (.048, -.036, .2 if hi == "rim" else (shaft[lo][0] + shaft[hi][0]) / 2))

    # --- Secondary Lower Turned Leather Fold (z = 0.295 .. 0.352) + Chunky Upper Cuff (z = 0.345 .. 0.484) ---
    # Gives the boots the rich multi-layered flared leather silhouette from the reference (NO pistons!).
    lower_fold = (
        ("lf_in0", .290, shaft["mid"][1], .001),
        ("lf_bot", .302, shaft["mid"][1], .014),
        ("lf_top", .350, shaft["upper"][1], .016),
        ("lf_in1", .356, shaft["upper"][1], .002),
    )
    for lname, lz, base_ring, out in lower_fold:
        lc = Vector((.049, -.034, lz))
        for i, (rx, ry) in enumerate(base_ring):
            way = Vector((rx - lc.x, ry - lc.y, 0)).normalized()
            extra = out * (.60 if rx < .024 else 1.15 if rx > .076 else 1.0)
            cloth.add(f"{lname}{i}", (max(.002, rx + way.x * extra), ry + way.y * extra, lz), body.SHIN)
    for (a_n, a_z, *_), (b_n, b_z, *_) in zip(lower_fold, lower_fold[1:]):
        for i in range(7):
            k = (i + 1) % 7
            ref = Vector((.049, -.034, .2 if b_n == "lf_in1" else .7 if a_n == "lf_in0" else (a_z + b_z) / 2))
            cloth.face(f"{a_n}{i} {a_n}{k} {b_n}{k} {b_n}{i}", BOOT, ref)

    cuff_rings = (
        ("cf_in0", .342, shaft["upper"][1], .002),
        ("cf_bot", .352, shaft["upper"][1], .022),
        ("cf_mid", .412, shaft["knee"][1], .030),
        ("cf_top", .474, shaft["knee"][1], .035),
        ("cf_lip", .484, shaft["knee"][1], .022),
        ("cf_in1", .454, shaft["knee"][1], .002),
    )
    for cname, cz, base_ring, out in cuff_rings:
        cc = Vector((.050, -.028, cz))
        for i, (rx, ry) in enumerate(base_ring):
            way = Vector((rx - cc.x, ry - cc.y, 0)).normalized()
            extra = out * (.55 if rx < .024 else 1.18 if rx > .076 else 1.0)
            dz = .014 if cname in ("cf_top", "cf_lip") and ry > .0 else (-.008 if cname in ("cf_top", "cf_lip") and ry < -.06 else 0.0)
            cloth.add(f"{cname}{i}", (max(.002, rx + way.x * extra), ry + way.y * extra, cz + dz), body.SHIN)
    for (a_n, a_z, *_), (b_n, b_z, *_) in zip(cuff_rings, cuff_rings[1:]):
        for i in range(7):
            k = (i + 1) % 7
            ref = Vector((.050, -.028, .2 if b_n == "cf_in1" else .7 if a_n == "cf_in0" else (a_z + b_z) / 2))
            cloth.face(f"{a_n}{i} {a_n}{k} {b_n}{k} {b_n}{i}", BOOT, ref)

    # --- 3D Boot Straps & Rare Alchemist Brass Tech Hardware (NO pistons!) ---
    # 1. Ankle strap with octagonal brass gear-boss on outer ankle + subtle brass heel guard rim.
    ac = Vector((.046, -.022, .112))
    for tag, z, out in (("in0", .099, .001), ("out0", .099, .0075), ("out1", .125, .0075), ("in1", .125, .001)):
        for i, (rx, ry) in enumerate(shaft["ankle"][1]):
            way = Vector((rx - ac.x, ry - ac.y, 0)).normalized()
            cloth.add(f"as_{tag}{i}", (max(.002, rx + way.x * out), ry + way.y * out, z), body.FOOT)
    for i in range(7):
        k = (i + 1) % 7
        cloth.face(f"as_in0{i} as_in0{k} as_out0{k} as_out0{i}", STRAP, ac + Vector((0, 0, .08)))
        cloth.face(f"as_out0{i} as_out0{k} as_out1{k} as_out1{i}", STRAP, ac)
        cloth.face(f"as_out1{i} as_out1{k} as_in1{k} as_in1{i}", STRAP, ac + Vector((0, 0, -.08)))

    ab_p = cloth.points["as_out01"].lerp(cloth.points["as_out11"], .5)
    ab_out = Vector((ab_p.x - ac.x, ab_p.y - ac.y, 0)).normalized()
    ab_tan = Vector((-ab_out.y, ab_out.x, 0)).normalized()
    add_cog("abk", ab_p, ab_out, ab_tan, .0145, .0075, body.FOOT, sides=8, cog=True)

    # 2. Bold cuff cinch belt (z = 0.376 .. 0.412) + front-outer brass buckle + secondary outer brass gear-dial & gauge cap!
    cc_c = Vector((.050, -.028, .394))
    cf_mid_pts = [cloth.points[f"cf_mid{i}"] for i in range(7)]
    for tag, dz, out in (("in0", -.017, .000), ("out0", -.017, .0085), ("out1", .017, .0085), ("in1", .017, .000)):
        for i, cp in enumerate(cf_mid_pts):
            way = Vector((cp.x - cc_c.x, cp.y - cc_c.y, 0)).normalized()
            cloth.add(f"cs_{tag}{i}", (max(.002, cp.x + way.x * out), cp.y + way.y * out, .394 + dz), body.SHIN)
    for i in range(7):
        k = (i + 1) % 7
        cloth.face(f"cs_in0{i} cs_in0{k} cs_out0{k} cs_out0{i}", STRAP, cc_c + Vector((0, 0, .08)))
        cloth.face(f"cs_out0{i} cs_out0{k} cs_out1{k} cs_out1{i}", STRAP, cc_c)
        cloth.face(f"cs_out1{i} cs_out1{k} cs_in1{k} cs_in1{i}", STRAP, cc_c + Vector((0, 0, -.08)))

    # Prominent 3D brass frame buckle on front-outer cuff strap.
    cb_p = cloth.points["cs_out00"].lerp(cloth.points["cs_out11"], .5)
    cb_out = Vector((cb_p.x - cc_c.x, cb_p.y - cc_c.y, 0)).normalized()
    cb_tan = Vector((-cb_out.y, cb_out.x, 0)).normalized()
    for tag, d in (("b", -.002), ("f", .0085)):
        for k, (u, v) in enumerate(((-.017, -.019), (.017, -.019), (.017, .019), (-.017, .019))):
            cloth.add(f"cbk_{tag}{k}", cb_p + cb_tan * u + Vector((0, 0, v)) + cb_out * d, body.SHIN)
    cloth.face("cbk_f0 cbk_f1 cbk_f2 cbk_f3", BRASS, cc_c)
    for k in range(4):
        m = (k + 1) % 4
        cloth.face(f"cbk_f{k} cbk_f{m} cbk_b{m} cbk_b{k}", BRASS, cb_p)
    brass_centers.append((cb_p + cb_out * .005, .024))

    # Alchemist brass cogwheel dial mounted on the upper front-outer cuff fold (echoes the reference's ornate boot collar!).
    ct_p = cloth.points["cf_top0"].lerp(cloth.points["cf_top1"], .35)
    ct_out = Vector((ct_p.x - cc_c.x, ct_p.y - cc_c.y, 0)).normalized()
    ct_tan = Vector((-ct_out.y, ct_out.x, 0)).normalized()
    add_cog("ctb", ct_p, ct_out, ct_tan, .017, .008, body.SHIN, sides=10, cog=True)

    # Compact brass alchemist pressure-cap / finial stud perched atop the outer cuff rim (pure collar ornament, NO pistons!).
    fin_base = cloth.points["cf_top1"].lerp(cloth.points["cf_lip1"], .4) + Vector((.004, .004, .002))
    for r_tag, dz, rad in (("f0", -.004, .012), ("f1", .010, .013), ("f2", .014, .009), ("f3", .024, .009), ("f4", .027, .005)):
        for k in range(6):
            ang = k * math.pi / 3.0
            cloth.add(f"fin_{r_tag}{k}", fin_base + Vector((math.cos(ang) * rad, math.sin(ang) * rad, dz)), body.SHIN)
    for a_r, b_r, z_m in (("f0", "f1", .003), ("f1", "f2", .012), ("f2", "f3", .019), ("f3", "f4", .025)):
        for k in range(6):
            m = (k + 1) % 6
            cloth.face(f"fin_{a_r}{k} fin_{a_r}{m} fin_{b_r}{m} fin_{b_r}{k}", BRASS, fin_base + Vector((0, 0, z_m)))
    cloth.face([f"fin_f4{k}" for k in range(6)], BRASS, fin_base)
    brass_centers.append((fin_base + Vector((0, 0, .012)), .020))

    cloth.clear(BOOT, .04, .455, .004)
    garter_arr = np.array(g_samples)

    order = {name: len(points) + k for k, name in enumerate(cloth.points)}
    points += cloth.points.values()
    weights += [{bone.removesuffix("_r"): w for bone, w in h.items()} for h in cloth.weights.values()]
    polygons += [tuple(order[name] for name in f) for f in cloth.polygons]

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        sym_p = np.stack([side, forward, z], axis=1)
        column, deep, rows = (np.floor(v * cosmetics.DENSITY + .5).astype(int) for v in (side, forward, z))
        front = forward > -.01
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        shade = (n[:, 2] > .40).astype(int) - (n[:, 2] < -.35).astype(int)
        weave = cosmetics.threads(column, deep, rows)
        skin_rgb = np.array(cosmetics.rgb(cosmetics.SKIN[2]), dtype=float)

        # --- 1. Detailed Ivory Laced Panties (z >= 0.80): clean high-cut brief silhouette (no drooping sides!), floral lace, crimson bow & brass eyelets ---
        hip_ang = np.arctan2(side, forward + .01)
        scallop = .0045 * np.abs(np.sin(round_ * .95))
        waist_top = np.where(front, .992 - .016 * np.clip(1.0 - side / .095, 0.0, 1.0), .994)
        # Smooth high-cut leg trim following the trimmed 3D brief edge (z=0.944 on sides, zero droop!).
        leg_cut_f = np.interp(side, (0.0, .018, .052, .094, .132), (.858, .860, .898, .932, .945))
        leg_cut_b = np.interp(side, (0.0, .026, .068, .114, .140), (.854, .858, .886, .942, .945))
        leg_cut = np.where(front, leg_cut_f, leg_cut_b)

        u_l, v_l = hip_ang * .095, z
        cell_u, cell_v = .030, .030
        lu = np.mod(u_l + np.mod(np.floor(v_l / cell_v), 2) * (cell_u * .5), cell_u) - cell_u * .5
        lv = np.mod(v_l, cell_v) - cell_v * .5
        dist = np.hypot(lu, lv)
        theta = np.arctan2(lv, lu)
        petal = (dist < .0105 + .0032 * np.cos(theta * 5.0)) & (dist > .0042)
        dot = dist < .0038
        mesh = (np.abs(np.mod((u_l + v_l) * 125.0, 1.0) - .5) < .14) | (np.abs(np.mod((u_l - v_l) * 125.0, 1.0) - .5) < .14)

        sheer_panel = front & (side > .042) & (side < .134) & (z > leg_cut + .010) & (z < waist_top - .008)
        sheer_back = ~front & (z > waist_top - .022) & (z <= waist_top)
        sheer_band = (z > waist_top - .015) & (z <= waist_top)
        waist_trim = (np.abs(z - waist_top + .005) < .0050) | (z > waist_top - .005 - scallop)
        leg_trim = z < leg_cut + .009 + scallop * .5

        lace_alpha = np.where(petal | dot, .96, np.where(mesh, .80, .35))
        p_alpha = np.where(sheer_panel | sheer_band | sheer_back, lace_alpha, 1.0)
        p_alpha = np.where(waist_trim | leg_trim, .98, p_alpha)

        panty_t = np.clip(4 - weave + shade, 2, 5)
        panty_t = np.where(waist_trim | leg_trim, 5, panty_t)
        panty_t = np.where((sheer_panel | sheer_back) & (petal | dot), 5, panty_t)
        center_bow = front & (z > waist_top - .022) & (z < waist_top + .002) & (
            ((side < .017) & (np.abs(z - (waist_top - .009)) < .0055))
            | ((side > .003) & (side < .011) & (z < waist_top - .009))
        )
        bow_pin = front & (side < .0045) & (np.abs(z - (waist_top - .009)) < .0042)
        side_lace_zone = front & (np.abs(side - .092) < .013) & (z > .940) & (z < .988)
        climb = np.mod((z - .940) * cosmetics.DENSITY, 6) / 6.0
        cross_hit = side_lace_zone & (
            (np.abs((side - .092) - (2 * np.abs(2 * climb - 1) - 1) * .009) < .0036)
            | (np.abs((side - .092) + (2 * np.abs(2 * climb - 1) - 1) * .009) < .0036)
        )
        hip_eyelets = front & (np.abs(np.abs(side - .092) - .011) < .0038) & (z > .940) & (z < .988) & (np.mod(rows, 3) == 0)
        panty_ribbon = center_bow | cross_hit
        panty_t = np.where(panty_ribbon, np.clip(18 + shade, 17, 20), panty_t)
        panty_t = np.where(bow_pin | hip_eyelets, 22, panty_t)
        p_alpha = np.where(panty_ribbon | bow_pin | hip_eyelets, 1.0, p_alpha)
        panty_col = cosmetics.dye(cosmetics.ALCHEMIST, panty_t).astype(float)
        panty_rgb = np.round(skin_rgb * (1.0 - p_alpha[:, None]) + panty_col * p_alpha[:, None]).astype(np.uint8)

        # --- 2. Lace-Topped Thigh-High Cream Stockings + Studded Crimson Garter Straps ---
        stock_t = np.clip(4 - (np.mod(round_, 3) == 0).astype(int) + shade, 2, 5)
        # Delicate scalloped lace top band above the garter strap.
        stock_t = np.where(z > .656, np.where(np.mod(round_ + rows, 2) == 0, 5, 3), stock_t)
        stock_t = np.where(z < .492, np.maximum(stock_t - 1, 1), stock_t)
        stock_rgb = cosmetics.dye(cosmetics.ALCHEMIST, stock_t)

        on_garter = np.zeros(len(p), dtype=bool)
        if len(p):
            gd = np.linalg.norm(sym_p[:, None, :] - garter_arr[None, :, :], axis=2).min(axis=1)
            on_garter = (gd < .0115) & (z > .633) & (z < .660)
        garter_t = np.clip(18 + shade - ((np.abs(z - .637) < .0025) | (np.abs(z - .655) < .0025)).astype(int), 17, 20)
        garter_stud = on_garter & (np.abs(z - .646) < .0045) & (np.mod(round_, 5) == 0)
        garter_t = np.where(garter_stud, 22, garter_t)
        stock_rgb = np.where(on_garter[:, None], cosmetics.dye(cosmetics.ALCHEMIST, garter_t), stock_rgb)

        # --- 3. Tall Chunky Layered-Cuff Heeled Chestnut Leather Boots (NO pistons!) ---
        boot_t = np.clip(14 + shade, 12, 16)
        # Burnished front shin seam & stitched vamp cap.
        boot_t = np.where((n[:, 1] > .45) & (z > .05) & (z < .31) & (np.abs(side - .046) < .016), np.minimum(boot_t + 1, 16), boot_t)
        # Subtle front shin lacing seam & tiny brass eyelets running up the slim lower shaft!
        shin_seam = (n[:, 1] > .45) & (z > .125) & (z < .295) & (np.abs(side - .046) < .0065)
        boot_t = np.where(shin_seam, 12, boot_t)
        shin_eyelets = (n[:, 1] > .45) & (z > .130) & (z < .290) & (np.abs(np.abs(side - .046) - .0075) < .0038) & (np.mod(rows, 4) == 0)
        # Layered cuff creases & warm burnished rolled cuff top lip with brass edge studs.
        boot_t = np.where(((z > .292) & (z < .306)) | ((z > .342) & (z < .358)), 12, boot_t)
        boot_t = np.where((z > .462) & (n[:, 2] > .15), 16, boot_t)
        cuff_studs = (z > .448) & (z < .466) & (np.mod(column + deep, 5) == 0)
        # Contrast dark leather straps with brass grommets along the cuff cinch belt & ankle strap.
        on_bstrap = ((z > .099) & (z < .125)) | ((z > .377) & (z < .411))
        boot_t = np.where(on_bstrap, np.clip(13 + shade, 12, 15), boot_t)
        boot_t = np.where((np.abs(z - .112) < .0035) | (np.abs(z - .394) < .0045), 15, boot_t)
        strap_studs = ((np.abs(z - .394) < .0055) | (np.abs(z - .112) < .0045)) & (np.mod(column + deep, 5) == 0)
        # Stitched toe cap & brass heel-guard trim at back of heel.
        toe_stitch = (np.abs(forward - .095) < .0045) & (z > .020) & (z < .072)
        boot_t = np.where(toe_stitch, 12, boot_t)
        heel_trim = (forward < -.068) & (z > .022) & (z < .048) & (np.abs(side - .046) < .024)
        boot_t = np.where(shin_eyelets | cuff_studs | strap_studs | heel_trim, 22, boot_t)

        is_sole = (z < .020) | ((z < .035) & (forward > -.032) & (forward < .048))
        boot_rgb = np.where(is_sole[:, None], cosmetics.dye(cosmetics.ALCHEMIST, np.where(z < .005, 24, 25)), cosmetics.dye(cosmetics.ALCHEMIST, boot_t))

        # --- 4. Burnished Brass Gear/Gauge Hardware (garter buckle, ankle gear-boss, cuff buckle, cuff cog-dial & finial cap) ---
        on_brass = np.zeros(len(p), dtype=bool)
        for center_b, radius_b in brass_centers:
            on_brass |= np.linalg.norm(sym_p - np.array(center_b), axis=1) < radius_b
        brass_t = np.clip(22 + (n[:, 2] > .2).astype(int) - (n[:, 2] < -.3).astype(int), 21, 23)
        # Etched turquoise/ivory gauge dial face on the front-outer cuff cogwheel!
        dial_d = np.linalg.norm(sym_p - np.array(ct_p + ct_out * .006), axis=1)
        brass_t = np.where(dial_d < .0095, np.where(dial_d < .004, 13, 27), brass_t)
        brass_rgb = cosmetics.dye(cosmetics.ALCHEMIST, brass_t)

        # Clean region blend: panties (z >= 0.80), stockings (z >= 0.488, or inner thigh radius inside cuff overlap), else boot.
        calf_r = np.hypot(side - .050, forward + .028)
        is_stocking = (z > .488) & (z < .75) | ((z >= .446) & (z <= .488) & (calf_r < .050))
        result = np.where((z >= .80)[:, None], panty_rgb, np.where(is_stocking[:, None], stock_rgb, boot_rgb))
        result = np.where(on_brass[:, None], brass_rgb, result)
        return result

    return points, polygons, paint, [False] * len(polygons), weights


# Her breasts under the leather, each with its own shape and a shallow dip between them: height, and from her middle to her side.
RIDER_BUST = {"up": (1.318, ((0, .082), (.032, .091), (.064, .095), (.098, .068))),
              "mid": (1.290, ((0, .095), (.032, .110), (.067, .1165), (.104, .102))),
              "tip": (1.258, ((0, .102), (.032, .120), (.067, .1275), (.104, .1160), (.128, .086))),
              "low": (1.232, ((0, .099), (.032, .1165), (.067, .1240), (.102, .1110), (.122, .076))),
              "fold": (1.203, ((0, .095), (.033, .0975), (.066, .0995), (.098, .075), (.113, .046)))}


def rider_jacket():
    """His racing jacket, cut for her: it follows her breasts, ribs and waist, and is just wide enough at the hips to go over any pants."""
    chest, collar, share = {"chest": 1}, {"chest": .75, "clavicle": .25}, cosmetics.RIDER_SHARE
    bust = {f"{row}{i}": (Vector((x, y, z)), chest if row != "fold" else {"chest": .9, "spine": .1}) for row, (z, spots) in RIDER_BUST.items() for i, (x, y) in enumerate(spots)}
    lines = """
neck0 neck1 up1 up0
neck1 up2 up1
neck1 arm1p up2
arm1p up3 up2
up3 arm1p arm2p mid3
mid3 arm2p tip4
mid3 tip4 tip3
tip4 arm2p low4
arm2p arm2v ribs3 low4
low4 ribs3 ribs2 fold4
tip3 tip4 low4 low3
low3 low4 fold4 fold3
fold0 fold1 ribs0
fold1 fold2 ribs1 ribs0
fold2 fold3 ribs1
fold3 fold4 ribs2 ribs1
""" + "\n".join(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}" for high, low in zip(RIDER_BUST, list(RIDER_BUST)[1:]) for i in range(3))
    return cosmetics.rider_jacket(dict(
        trunk=Vector((.04, -.030, 1.300)), ball=Vector((.136, -.045, 1.320)), arm_from=.114, thick=.010, close=.004, cuff=.72, band=1.262,
        neck=(((0, .050, 1.352), chest), ((.034, .042, 1.360), chest), ((.062, .012, 1.386), collar), ((.078, -.045, 1.416), collar), ((.056, -.100, 1.412), collar), ((0, -.112, 1.402), chest)),
        collar=((0, .024, 1.402), (.030, .018, 1.407), (.053, -.012, 1.425), (.063, -.050, 1.448), (.050, -.102, 1.451), (0, -.118, 1.447)),
        own={}, more={"arm1p": .013, "arm0q": .013, "clav2": .015, "trap0": .013, "trap1": .013}, bust=(bust, lines),
        rows=[("ribs", 1.172, ((0, .0985), (.060, .0920), (.096, .052), (.107, -.009), (.102, -.066), (.062, -.084), (0, -.080)), [{"chest": .85, "spine": .15}] * 7),
              ("belly", 1.105, ((0, .1015), (.058, .093), (.086, .052), (.0955, -.008), (.086, -.043), (.050, -.063), (0, -.058)), [{"spine": 1}] * 7),
              ("belt", 1.030, ((0, .117), (.080, .110), (.123, .062), (.133, -.006), (.121, -.064), (.070, -.099), (0, -.087)), [{"spine": .6, "hips": .4}] * 7),
              ("hem", .945, ((0, .129), (.096, .123), (.146, .078), (.170, -.006), (.156, -.080), (.090, -.137), (0, -.119)), [share(x) for x in (0, .06, .08, .08, .05, .03, 0)]),
              ("band", .912, ((0, .131), (.098, .126), (.151, .081), (.177, -.006), (.161, -.083), (.093, -.141), (0, -.123)), [share(x) for x in (0, .15, .2, .15, .08, .05, 0)])]))


HER_RIDER_PANTS = dict(
    thick=(.005, .007), waist=1.000, stripe=.022, knee=((.560, .002), (.540, .008), (.508, .012), (.474, .008), (.450, .002)),
    middle=((0, .045, .020), (.155, .043, -.024), (.400, .050, -.042), (.506, .044, -.012), (.680, .060, 0), (.850, .080, 0)),
    sole=((.006, .150), (.030, .168), (.062, .160), (.090, .136), (.093, .060), (.086, -.015), (.076, -.070), (.046, -.086), (.017, -.074), (.004, -.026), (.003, .060), (.003, .120)), centre=(.046, .040),
    tops=(.048, .048, .048, .052, .066, .072, .076, .078, .076, .072, .066, .052), welt=.022, ground=-.006,
    ankle=((.070, .046), (.085, -.016), (.072, -.068), (.046, -.078), (.020, -.068), (.006, -.020), (.024, .048)), tongue=((.026, .092, .074), (.066, .088, .074)),
    shaft=((.365, .049, -.040, .059, .066), (.345, .049, -.040, .057, .064), (.285, .048, -.036, .051, .058), (.205, .045, -.030, .042, .050), (.145, .045, -.025, .039, .048), (.098, .045, -.019, .043, .058)),
    pad=.024, guard=.62, blade=(.029, .062, .55))


def rider_pants():
    """His racing pants and boots, cut for her."""
    return cosmetics.rider_pants(HER_RIDER_PANTS)


# Every length is in metres, on her upright. The rows go from the front centre round to the back centre.
HER_HOODIE = dict(
    trunk=(.04, -.030, 1.300), ball=(.136, -.045, 1.320), arm_from=.114, middle=-.045, thick=.010, clear=(.94, 1.40),
    more={"clav2": .014, "arm1p": .015, "arm1q": .012, "arm1r": .012, "arm1s": .011}, own={"pec0": (0, .136, 1.262), "pec1": (.074, .141, 1.260), "pec2": (.124, .076, 1.258)},
    armpit={"arm2p": (0, .008, -.008), "arm2v": (0, 0, -.008)},
    neck=[((0, .070, 1.352), {"chest": 1}), ((.044, .056, 1.362), {"chest": 1}), ((.074, .022, 1.390), {"chest": .75, "clavicle": .25}), ((.092, -.045, 1.418), {"chest": .75, "clavicle": .25}), ((.066, -.112, 1.414), {"chest": .75, "clavicle": .25}), ((0, -.130, 1.404), {"chest": 1})],
    rows={"ribs": (1.190, ((0, .137), (.064, .132), (.102, .085), (.119, -.006), (.108, -.066), (.063, -.108), (0, -.099)), [{"chest": .85, "spine": .15}] * 7),
            "belly": (1.100, ((0, .117), (.060, .113), (.096, .073), (.112, -.006), (.102, -.055), (.059, -.090), (0, -.082)), [{"spine": 1}] * 7),
            "belt": (1.020, ((0, .120), (.072, .116), (.115, .074), (.134, -.006), (.122, -.069), (.071, -.114), (0, -.104)), [{"spine": .45, "hips": .55}] * 7),
            "slack": (.962, ((0, .142), (.088, .137), (.140, .081), (.163, -.006), (.148, -.086), (.086, -.141), (0, -.128)), [cosmetics.RIDER_SHARE(x) for x in (0, .06, .08, .07, .05, .03, 0)]),
            "gather": (.946, ((0, .146), (.091, .141), (.145, .081), (.169, -.006), (.154, -.086), (.090, -.142), (0, -.129)), [cosmetics.RIDER_SHARE(x) for x in (0, .10, .13, .11, .07, .04, 0)]),
            "hem": (.906, ((0, .150), (.097, .145), (.155, .083), (.180, -.006), (.164, -.091), (.095, -.149), (0, -.136)), [cosmetics.RIDER_SHARE(x) for x in (0, .18, .23, .18, .11, .06, 0)])},
    sleeves={"arm2": ("arm2", .013), "arm3": ("arm3", .015), "arm4": ("arm4", .017), "arm5": ("arm5", .017), "full": ("arm5", .021, "arm6", .30, body.FORE), "pinch": ("arm5", .017, "arm6", .50, body.FORE), "sag": ("arm5", .022, "arm6", .74, body.FORE, .006),
             "tie": ("arm5", .010, "arm6", .86, body.FORE), "cuff": ("arm6", .008, "palm", .10, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .003, "palm", .04, {"forearm": .8, "hand": .2})},
    hood=((.013, .020, .032, .047, .066, .074), (.009, .016, .024, .029, .029, .026), (.009, .017, .029, .047, .072, .086)),
    cords=((.030, 1.342), (.034, 1.310), (.038, 1.262), (.040, 1.200), (.041, 1.165)), pocket=(.972, 1.075, .056, .088),
    creases=((((.112, 1.225), (.078, 1.185)), ((.116, .995), (.090, .960))),
             (((.108, 1.235), (.064, 1.190)), ((.050, 1.030), (.056, .965)))),
    folds=((1.170, -.5), (1.075, -.4), (1.030, .5), (.965, -.4)))


def oversized_hoodie():
    """The baggy sweatshirt with its hood down, in her size."""
    return cosmetics.oversized_hoodie(HER_HOODIE)


# Straighter at the waist, and flatter behind, than the plain one, so that a band's whole name fits across it.
HER_BAND_HOODIE = HER_HOODIE | dict(
    rows=HER_HOODIE["rows"] | {
        "ribs": (1.190, ((0, .137), (.074, .132), (.120, .085), (.134, -.006), (.122, -.094), (.076, -.118), (0, -.113)), [{"chest": .85, "spine": .15}] * 7),
        "belly": (1.100, ((0, .123), (.074, .119), (.118, .077), (.134, -.006), (.122, -.089), (.076, -.111), (0, -.105)), [{"spine": 1}] * 7),
        "belt": (1.020, ((0, .126), (.080, .122), (.128, .078), (.146, -.006), (.133, -.087), (.078, -.124), (0, -.115)), [{"spine": .45, "hips": .55}] * 7)},
    pocket=(.960, 1.030, .056, .088), cords=((.030, 1.342), (.035, 1.335), (.040, 1.328), (.043, 1.321), (.044, 1.314)), prints=(166, 163))


def band_hoodie():
    """His band hoodie, in her size."""
    return cosmetics.band_hoodie(HER_BAND_HOODIE)


HER_JERSEY = HER_HOODIE | dict(
    thick=.015, more={"clav2": .021, "arm1p": .024, "arm0q": .019, "arm1q": .023, "arm1r": .025, "arm1s": .022, "arm0r": .021, "arm0s": .018, "trap0": .016},
    rows={"ribs": (1.200, ((0, .143), (.078, .139), (.124, .090), (.142, -.004), (.128, -.080), (.075, -.118), (0, -.120)), [{"chest": .85, "spine": .15}] * 7),
          "belly": (1.105, ((0, .140), (.080, .136), (.128, .090), (.148, -.004), (.133, -.080), (.078, -.118), (0, -.120)), [{"spine": 1}] * 7),
          "belt": (1.010, ((0, .147), (.092, .143), (.148, .094), (.170, -.004), (.153, -.091), (.090, -.135), (0, -.136)), [{"spine": .45, "hips": .55}] * 7),
          "slack": (.930, ((0, .157), (.108, .152), (.173, .101), (.202, -.006), (.183, -.106), (.107, -.158), (0, -.156)), [cosmetics.RIDER_SHARE(x) for x in (0, .08, .11, .10, .07, .04, 0)]),
          "hem": (.850, ((0, .164), (.116, .160), (.186, .108), (.220, -.006), (.200, -.116), (.116, -.170), (0, -.166)), [cosmetics.RIDER_SHARE(x) for x in (0, .24, .30, .25, .17, .10, 0)])},
    sleeves={"arm2": ("arm2", .021), "arm3": ("arm3", .027), "arm4": ("arm4", .033), "arm5": ("arm5", .031), "mid": ("arm5", .033, "arm6", .40, body.FORE), "end": ("arm5", .032, "arm6", .84, body.FORE), "wrist": ("arm5", .014, "arm6", .80, body.FORE)},
    yoke=(1.312, .35), number=(1.212, 10, 18), logo=1.238)


def hockey_jersey():
    """His hockey jersey, cut for her."""
    return cosmetics.hockey_jersey(HER_JERSEY)


def hockey_pants():
    """His hockey pants, shin guards and roller blades, cut for her."""
    return cosmetics.hockey_pants(HER_RIDER_PANTS)


cosmetics.COLORS["hot_dog"] = ("HOT_DOG", cosmetics.OTHER_HOT_DOGS)
# The same rows as his. It follows her figure, and her arms are bare.
HER_HOT_DOG = dict(
    sausage=((.580, .084, .156, .098, .080), (.700, .092, .160, .093, .072), (.800, .104, .166, .080, .050), (.930, .112, .164, .060, .020), (1.090, .078, .140, .050, .010), (1.250, .108, .176, .076, 0), (1.310, .106, .170, .072, -.020), (1.370, .088, .140, .010, -.060), (1.440, .104, .100, -.020, -.145), (1.540, .117, .108, -.025, -.165), (1.660, .115, .100, -.030, -.165)),
    bun=((.700, .158, .088, -.160), (.920, .176, .094, -.182), (1.090, .121, .074, -.120), (1.220, .134, .122, -.160), (1.300, .142, .130, -.168), (1.345, .144, .104, -.172), (1.420, .152, .066, -.188), (1.510, .150, .056, -.192)),
    bottom=.580, hem=.715, top=1.510, crown=1.810, neck=(1.370, 1.450), face=(1.447, 1.655, .070), mustard=(.670, 1.325, .044, 7), waist=.950, yellow_shoes=True)


def hot_dog_legs(cloth, stuff, shoe_stuff):
    """Tights and short boots."""
    shoe(cloth, {"ankle": (.108, ((.068, .042), (.083, -.016), (.070, -.066), (.046, -.075), (.021, -.066), (.007, -.020), (.026, .044)), body.FOOT),
                 "low": (.165, ((.064, .017), (.080, -.024), (.067, -.062), (.044, -.068), (.022, -.062), (.008, -.028), (.030, .020)), body.SHIN),
                 "fold": (.205, ((.070, .018), (.087, -.028), (.073, -.073), (.046, -.080), (.018, -.073), (.003, -.032), (.028, .022)), body.SHIN),
                 "rim": (.203, ((.056, .002), (.070, -.030), (.060, -.058), (.046, -.062), (.032, -.058), (.017, -.032), (.036, .006)), body.SHIN)}, shoe_stuff, shoe_stuff)
    stockings(cloth, stuff, .200)


def hot_dog():
    """His hot dog, slimmer and cut like a short dress, with black tights and mustard yellow boots."""
    return cosmetics.hot_dog(HER_HOT_DOG, hot_dog_legs)


# The same rings as his. It lies close to her figure, without his round belly.
HER_PIG = HER_HOODIE | dict(
    more={"clav2": .012, "arm1p": .013, "arm1q": .010, "arm1r": .010, "arm1s": .010}, clear=(.94, 1.40),
    rows={"ribs": (1.190, ((0, .114), (.060, .114), (.097, .078), (.112, -.006), (.103, -.064), (.060, -.100), (0, -.090)), [{"chest": .85, "spine": .15}] * 7)},
    trunk_rings=(("belly", 1.090, .011, .009, .014), ("belt", 1.000, .012, .010, .013), ("seat", .945, .012, .010, .013), ("hem", .895, .012, .010, .013)),
    legs=((.795, .076, .002, .011, body.THIGH), (.670, .060, .000, .011, body.THIGH), (.570, .047, -.003, .011, body.THIGH), (.506, .044, -.012, .011, None), (.440, .046, -.030, .011, body.SHIN), (.340, .047, -.040, .012, body.SHIN),
          (.245, .045, -.030, .018, body.SHIN), (.190, .044, -.025, .027, body.SHIN), (.162, .043, -.024, .019, body.SHIN), (.130, .044, -.020, .022, body.SHIN)),
    crotch=.822, ground=-.006, splay=0, hoof=((0, .048, .038, .158, -.078), (.018, .048, .043, .165, -.084), (.055, .048, .043, .158, -.084), (.090, .047, .040, .106, -.078), (.122, .045, .036, .036, -.070), (.155, .044, .032, .012, -.060)),
    hooded=((1.440, .096, .092, -.149), (1.500, .109, .102, -.160), (1.560, .112, .102, -.165), (1.620, .107, .097, -.160), (1.664, .092, .078, -.143), (1.696, .068, .046, -.114), (1.716, .040, .012, -.082), (1.723, .014, -.018, -.052)),
    opening=(1.442, 1.636, .074), nod=(1.390, 1.460), face_deep=.080, snout=(1.680, .050, .034, .022), eyes=(54, 1.686, .0190), cheeks=(58, 1.530, .020), ears=(Vector((-.006, -.052, 1.682)), 1.0), tail=(.975, .80),
    neck=[((0, 0.096, 1.338), {"chest": 1}), ((0.046, 0.084, 1.348), {"chest": 1}), ((0.072, 0.03, 1.39), {"chest": 1}), ((0.1, -0.045, 1.421), {"chest": 1}), ((0.078, -0.112, 1.412), {"chest": 1}), ((0, -0.134, 1.4), {"chest": 1})],
    rounded=("pec1", "pec2"), own={"pec0": (0, .132, 1.262), "pec1": (.070, .136, 1.258), "pec2": (.120, .086, 1.256)},
    belly_patch=(1.040, .070, .150), zipper=(.880, 1.328))


def pig_onesie():
    """His pig onesie, slim and cut for her."""
    return cosmetics.pig_onesie(HER_PIG)


HER_CONE = dict(
    tiers=((1.147, 1.165, .150, .150, -.146), (1.165, 1.420, .168, .184, -.178), (1.420, 1.700, .134, .108, -.182), (1.700, 1.785, .108, .078, -.150), (1.785, 1.850, .072, .040, -.108), (1.850, 1.895, .042, .012, -.074)),
    cone=((1.155, .170, .176, -.164), (1.040, .172, .164, -.156), (.900, .168, .154, -.150), (.690, .112, .132, -.104), (.490, .014, .070, .038)), neck=(1.370, 1.450), face=(1.447, 1.655, .070), waist=.950, badge=(.975, .134, .054), curl=.85, drip=.85, ball=(.136, -.045, 1.320), puff=1.3)


def custard_cone():
    """His custard cone, slimmer, with tights and the same short boots as her hot dog."""
    def limbs(cloth, stuff, shoe_stuff):
        hot_dog_legs(cloth, stuff, shoe_stuff)
        cosmetics.tight_sleeves(cloth, stuff, 1.44, .004)

    return cosmetics.custard_cone(HER_CONE, limbs)


HER_KNIGHT = HER_PIG | dict(
    cleft=0, trunk_rings=(("belly", 1.090, .011, .009, .014), ("belt", 1.000, .012, .010, .013), ("seat", .945, .020, .020, .020), ("hem", .895, .026, .030, .026)),
    legs=((.795, .078, .002, .032, body.THIGH), (.670, .068, .000, .036, body.THIGH), (.570, .062, -.003, .037, body.THIGH), (.506, .060, -.012, .037, None), (.440, .061, -.030, .036, body.SHIN), (.340, .060, -.036, .040, body.SHIN),
          (.245, .056, -.030, .046, body.SHIN), (.190, .052, -.025, .046, body.SHIN), (.162, .046, -.024, .024, body.SHIN), (.130, .044, -.020, .022, body.SHIN)),
    visor=(1.620, .78), plume=(.84, .021), pads=.55, tabard=(.072, .088, .122, 1.000, .700), emblem=(1.200, False))


def knight_onesie():
    """His knight onesie, slim and cut for her."""
    return cosmetics.knight_onesie(HER_KNIGHT)


# Her snowboarding outfit is in his colours, with the first two the other way round.
swapped = lambda tones: tones[5:10] + tones[:5] + tones[10:]
cosmetics.SNOW = swapped(cosmetics.SNOW)
cosmetics.COLORS |= {name: cosmetics.snow_colors([swapped(tones) for tones in cosmetics.OTHER_SNOW]) for name in ("snow_jacket", "snow_tights", "snow_open_jacket", "snow_pants")}
HER_SNOW_JACKET = HER_HOODIE | dict(
    thick=.019, clear=(1.17, 1.40), more={"clav2": .022, "arm1p": .025, "arm0q": .020, "arm1q": .024, "arm1r": .026, "arm1s": .023, "trap0": .017},
    own={"pec0": (0, .148, 1.262), "pec1": (.078, .152, 1.260), "pec2": (.128, .086, 1.258)},
    rows={"ribs": (1.190, ((0, .154), (.080, .149), (.128, .098), (.148, -.006), (.134, -.084), (.078, -.126), (0, -.122)), [{"chest": .85, "spine": .15}] * 7),
          "belly": (1.100, ((0, .146), (.084, .142), (.134, .096), (.154, -.006), (.140, -.084), (.082, -.124), (0, -.122)), [{"spine": 1}] * 7),
          "belt": (1.010, ((0, .154), (.094, .148), (.152, .098), (.176, -.006), (.158, -.094), (.094, -.140), (0, -.140)), [{"spine": .45, "hips": .55}] * 7),
          "slack": (.930, ((0, .164), (.108, .159), (.172, .104), (.202, -.006), (.184, -.108), (.107, -.162), (0, -.158)), [cosmetics.RIDER_SHARE(x) for x in (0, .09, .12, .10, .07, .04, 0)]),
          "gather": (.884, ((0, .160), (.106, .155), (.169, .101), (.198, -.006), (.180, -.106), (.105, -.160), (0, -.156)), [cosmetics.RIDER_SHARE(x) for x in (0, .18, .23, .18, .11, .06, 0)]),
          "hem": (.858, ((0, .154), (.102, .149), (.163, .096), (.192, -.006), (.174, -.102), (.101, -.155), (0, -.151)), [cosmetics.RIDER_SHARE(x) for x in (0, .24, .30, .25, .16, .09, 0)])},
    sleeves={"arm2": ("arm2", .021), "arm3": ("arm3", .029), "arm4": ("arm4", .036), "arm5": ("arm5", .032), "full": ("arm5", .042, "arm6", .28, body.FORE, .006), "pinch": ("arm5", .032, "arm6", .46, body.FORE, .003),
             "sag": ("arm5", .043, "arm6", .72, body.FORE, .012), "tie": ("arm5", .020, "arm6", .86, body.FORE), "cuff": ("arm6", .017, "palm", .08, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .006, "palm", .02, {"forearm": .8, "hand": .2})},
    creases=((((.120, 1.225), (.076, 1.190)), ((.138, 1.110), (.090, 1.085)), ((.152, 1.030), (.100, .980)), ((.060, .960), (.046, .905)), ((.150, .975), (.136, .915))),
             (((.118, 1.235), (.062, 1.180)), ((.130, 1.120), (.080, 1.080)), ((.040, 1.040), (.052, .950)), ((.140, 1.000), (.112, .930)))),
    folds=((1.225, .5), (1.150, -.6), (1.095, .6), (1.040, -.5), (.995, .5), (.945, -.5)),
    collar=(.011, .054), yoke=1.235, pocket=((.078, 1.050), (.116, .950)), bands=(.036, .028), peak=(1.318, 1.0))
HER_SNOW_BOOT = dict(
    splay=0, count=14, lace=.028,
    rings=(("ground", -.006, -.006, .058, .056, .188, -.100, body.FOOT), ("welt", .036, .036, .058, .061, .196, -.106, body.FOOT), ("vamp", .037, .037, .058, .056, .189, -.101, body.FOOT),
           ("toe", .074, .078, .059, .066, .194, -.108, body.FOOT), ("loft", .110, .112, .058, .063, .164, -.106, body.FOOT), ("instep", .144, .140, .056, .057, .102, -.098, body.FOOT),
           ("crease0", .176, .168, .053, .050, .054, -.088, {"foot": .5, "shin": .5}), ("calf0", .208, .204, .053, .068, .054, -.104, body.SHIN), ("crease1", .242, .240, .051, .056, .034, -.096, body.SHIN),
           ("calf1", .274, .274, .052, .071, .046, -.112, body.SHIN), ("crease2", .306, .306, .051, .060, .034, -.102, body.SHIN), ("cuff0", .311, .311, .051, .073, .046, -.114, body.SHIN),
           ("cuff1", .336, .336, .051, .077, .050, -.118, body.SHIN), ("cuff2", .352, .352, .051, .067, .040, -.108, body.SHIN), ("cuff3", .338, .338, .050, .047, .018, -.086, body.SHIN)))


def snow_jacket():
    """His loose jacket, cut for her."""
    return cosmetics.snow_jacket(HER_SNOW_JACKET)


def snow_tights():
    """Skintight thermal tights in big snow boots, with slashes of colour down the sides, or for the modern ones only seams."""
    cloth = Cloth()
    TIGHTS, BOOT, SOLE, FUR, LINING = range(5)
    called = {i: name for name, i in body.points.items()}
    line = HER_RIDER_PANTS["middle"]
    leg = lambda z: Vector((*(float(np.interp(z, [m[0] for m in line], [m[k] for m in line])) for k in (1, 2)), z))
    inside = lambda at: leg(at.z) if at.z < .865 else Vector((at.x * .45, -.004, at.z))

    def let_out(i, by):
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                middle = sum(q, Vector()) / len(q)
                around += normal if normal.dot(middle - inside(middle)) > 0 else -normal
        out = at + around.normalized() * by
        return Vector((0 if at.x == 0 else max(out.x, .002), out.y, out.z))

    for f in body.faces:
        names, z = [called[v] for v in f], [body.verts[v].z for v in f]
        if max(z) > .999 or max(z) < .22 or any(name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for name in names):
            continue
        for v, name in zip(f, names):
            if name not in cloth.points:
                cloth.add(name, let_out(v, .003), body.weights[v])
        cloth.face(names, TIGHTS, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))
    for i in range(7):  # The waist ends at her skin.
        at = cloth.points[f"navel_edge{i}"]
        way = Vector((at.x, at.y + .005, 0)).normalized()
        cloth.add(f"rim{i}", at - way * .007 - Vector((0, 0, .001)), cloth.weights[f"navel_edge{i}"])
    for i in range(6):
        cloth.face(f"navel_edge{i} navel_edge{i + 1} rim{i + 1} rim{i}", LINING, (0, 0, .5))
    cosmetics.snow_boot(cloth, HER_SNOW_BOOT, BOOT, SOLE, FUR)
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * cosmetics.DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .45, n[:, 1] < -.45
        x, y = (np.interp(z, [m[0] for m in line], [m[k] for m in line]) for k in (1, 2))
        turn = np.degrees(np.arctan2(forward - y, side - x))  # 0 on the outside, 90 in front.
        tone = 2 + (n[:, 2] > .40) - (n[:, 2] < -.40)
        # Slashes that wrap round from the outside of the leg, each a stripe of two colours that tapers to a point.
        block = np.full(len(p), cosmetics.SNOW_SHIRT)  # The same as the shirt under the open jacket.
        for middle, tall, lean, first, second in ((.790, .150, .20, 0, 3), (.610, .130, .18, 1, 3), (.440, .110, .15, 0, 3)):
            reach = np.clip((np.abs(turn - 8)) / 128, 0, 1)
            centre = middle - lean * (turn - 8) / 96 * .5
            half = tall * .5 * (1 - reach)
            own = np.abs(z - centre) < half
            edge = own & (z - centre < -half * .30)
            block = np.where(own, np.where(edge, second, first), block)
        # Seams: a flat one down the inside and the middle, a high waistband, and shade behind the knee.
        tone = np.where((column == 0) & (z > .87) & (front | back), 1, tone)
        for (a, b) in (((.020, .498), (.072, .506)), ((.024, .482), (.066, .486))):
            tone = np.where(back & (np.abs(z - np.interp(side, (a[0], b[0]), (a[1], b[1]))) < .0042) & (side > a[0]) & (side < b[0]), 1, tone)
        if cosmetics.SNOW_PATTERN != "retro":  # One colour. Flat seams curve over the hip, along the thigh and round the knee and the calf.
            block = np.full(len(p), cosmetics.SNOW_SHIRT)
            flat = np.zeros(len(p), bool)
            path = lambda zs, turns, low, high: (z > low) & (z < high) & (np.abs(np.radians(np.mod(turn - np.interp(z, zs, turns) + 180, 360) - 180)) * np.hypot(side - x, forward - y) < .0042)
            flat |= path((.30, .46, .62, .80, .90), (38, 52, 40, 20, 6), .30, .90) | path((.30, .48, .66, .82), (-60, -96, -60, -18), .30, .82)
            flat |= (np.abs(z - .575 + .030 * np.sin(np.radians(turn))) < .0040) & (turn > 46) & (turn < 150)
            flat |= (np.abs(z - .455 - .024 * np.sin(np.radians(turn))) < .0040) & (turn > 52) & (turn < 150)
            flat |= back & (np.abs(z - (.845 + .25 * np.clip(side - .02, 0, 1))) < .0042)
            tone = np.where(flat, 1, tone)
        tone = np.where((z > .950) & (z <= .957), 0, tone)
        color = block * 5 + np.clip(tone, 0, 4)
        boot = cosmetics.boot_tones(cloth, HER_SNOW_BOOT, p, n, stuff == SOLE)
        color = np.select([stuff == TIGHTS, stuff == LINING], [color, 15], boot)
        return np.where((stuff == FUR)[:, None], cosmetics.dye(cosmetics.SNOW_FUR, cosmetics.fleece(p) - (n[:, 2] < -.3)), cosmetics.dye(cosmetics.SNOW, color))

    return cloth.result(paint)


def thermal_shirt():
    """A skintight shirt with a high neck, that ends just inside any waist. Only what an open jacket with sleeves can show."""
    THICK = .003
    parts = ("base", "throat", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "bust", "arm0", "arm1", "arm2")
    called = {i: name for name, i in body.points.items()}
    chosen = [tuple(f) for f in body.faces if all(called[v].startswith(parts) for v in f)]

    def reshape(points, weights):
        for i in range(7):  # The collar ends a little below her chin.
            points[f"throat{i}"] = points[f"throat{i}"].lerp(points[f"base{i}"], .30)
        for name in list(points):  # Tight across the bust in place of every curve, like the baby tee.
            if name.startswith(("sternum", "pec", "under", "rib", "waist", "bust")):
                del points[name], weights[name]
        rows = {"high": ({"chest": 1}, ((0, .046, 1.352), (.036, .054, 1.352), (.074, .050, 1.352))),
                "top": ({"chest": 1}, ((0, .084, 1.316), (.036, .092, 1.316), (.072, .090, 1.316), (.104, .074, 1.316))),
                "bust": ({"chest": 1}, ((0, .1240, 1.262), (.036, .1262, 1.262), (.080, .1272, 1.262), (.1275, .0930, 1.262))),
                "low": ({"chest": .85, "spine": .15}, ((0, .113, 1.205), (.036, .115, 1.205), (.078, .112, 1.205), (.116, .068, 1.205), (.119, -.010, 1.205), (.109, -.070, 1.205), (.068, -.106, 1.205), (0, -.098, 1.205))),
                "rib": ({"spine": .6, "chest": .4}, ((0, .099, 1.150), (.036, .099, 1.150), (.066, .092, 1.150), (.096, .048, 1.150), (.100, -.009, 1.150), (.090, -.046, 1.150), (.054, -.070, 1.150), (0, -.062, 1.150))),
                "waist": ({"spine": 1}, ((0, .097, 1.100), (.030, .096, 1.100), (.056, .090, 1.100), (.084, .048, 1.100), (.091, -.006, 1.100), (.082, -.038, 1.100), (.048, -.057, 1.100), (0, -.050, 1.100))),
                "navel": ({"spine": .65, "hips": .35}, ((0, .102, 1.040), (.040, .102, 1.040), (.073, .095, 1.040), (.108, .052, 1.040), (.116, -.006, 1.040), (.104, -.051, 1.040), (.060, -.079, 1.040), (0, -.069, 1.040))),
                "tuck": ({"hips": .65, "spine": .35}, ((0, .1075, .988), (.044, .1065, .988), (.083, .0985, .988), (.123, .053, .988), (.138, -.006, .988), (.123, -.060, .988), (.071, -.100, .988), (0, -.087, .988)))}
        for row, (weight, spots) in rows.items():
            for i, at in enumerate(spots):
                points[f"{row}{i}"], weights[f"{row}{i}"] = Vector(at), weight
        panel = Cloth()
        panel.points = points
        for line in """
clav0 clav1 high1 high0
clav1 clav2 high2 high1
clav2 arm1p high2
high0 high1 top1 top0
high1 high2 top2 top1
high2 top3 top2
high2 arm1p top3
top0 top1 bust1 bust0
top1 top2 bust2 bust1
top2 top3 bust3 bust2
top3 arm1p arm2p bust3
bust0 bust1 low1 low0
bust1 bust2 low2 low1
bust2 bust3 low3 low2
bust3 arm2p low4 low3
arm2p arm2v low4
arm2v arm2t low5 low4
arm2t blade2 low6 low5
blade2 blade3 low7 low6
""".strip().splitlines() + [f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}" for high, low in (("low", "rib"), ("rib", "waist"), ("waist", "navel"), ("navel", "tuck")) for i in range(7)]:
            panel.face(line, 0, (.01, -.010, 1.25) if points[line.split()[0]].z > 1.21 else (0, -.004, points[line.split()[-1]].z))
        panel.clear(0, 1.045, 1.385, THICK, arms=False)
        return [tuple(f) for f in panel.polygons]

    return second_skin(chosen, THICK, reshape)


def snow_open_jacket():
    """Her loose jacket, unzipped over a tight shirt."""
    shape = HER_SNOW_JACKET | dict(shirt=thermal_shirt(), pocket=((.106, 1.045), (.140, .945)), more=HER_SNOW_JACKET["more"] | {"arm1p": .030}, own={"pec0": (.060, .158, 1.262), "pec1": (.094, .152, 1.260), "pec2": (.130, .088, 1.258)})
    shape["neck"] = [((.052, .056, 1.362), {"chest": 1}), ((.066, .040, 1.376), {"chest": .9, "clavicle": .1}), *HER_SNOW_JACKET["neck"][2:]]
    fronts = {"ribs": ((.060, .156), (.094, .146)), "belly": ((.062, .150), (.098, .139)), "belt": ((.068, .154), (.110, .142)), "slack": ((.076, .164), (.124, .152)), "gather": ((.078, .160), (.124, .147)), "hem": ((.078, .154), (.120, .141))}
    shape["rows"] = {name: (z, (*fronts[name], *spots[2:]), weights) for name, (z, spots, weights) in HER_SNOW_JACKET["rows"].items()}
    return cosmetics.snow_jacket(shape)


def snow_pants():
    """Loose nylon pants like his, with a drawcord, that come down over the boots that go with her tights."""
    cloth = Cloth()
    PANTS, BOOT, SOLE, FUR = range(4)
    hips = lambda leg: {"hips": 1 - leg, "thigh": leg} if leg else {"hips": 1}
    # The seat, from the front centre round to the back centre.
    seat = {"edge": (.997, ((0, .097), (.058, .094), (.106, .062), (.126, -.005), (.113, -.054), (.064, -.092), (0, -.079)), [{"hips": .65, "spine": .35}] * 7),
            "waist": (1.001, ((0, .112), (.066, .109), (.120, .073), (.143, -.005), (.128, -.065), (.074, -.107), (0, -.093)), [{"hips": .65, "spine": .35}] * 7),
            "band": (.960, ((0, .114), (.074, .111), (.130, .075), (.156, -.006), (.147, -.072), (.084, -.127), (0, -.105)), [{"hips": .85, "spine": .15}] * 7),
            "hip": (.885, ((0, .126), (.087, .129), (.158, .088), (.188, -.006), (.173, -.085), (.098, -.146), (0, -.124)), [hips(leg) for leg in (0, .25, .35, .4, .35, .25, 0)])}
    for name, (z, spots, weights) in seat.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    for (high, _), (low, _) in zip(seat.items(), list(seat.items())[1:]):
        for i in range(6):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", PANTS, (0, 0, .5 if high == "edge" else seat[low][0]))
    cloth.add("hip7", (0, -.055, .806), {"hips": 1})
    cloth.add("hip8", (0, .048, .812), {"hips": 1})
    # The legs, in rings that go on round the inside: front, outside, back, inside. Below they bunch up, and lie on the boots in front.
    corners = ((-.60, .88), (.06, 1), (.72, .72), (1, 0), (.74, -.72), (.08, -1), (-.60, -.88), (-1, -.36), (-1, .36))
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.770, .004, .198, .128, -.136, 0, body.THIGH), "thigh": (.665, .004, .198, .126, -.132, 0, body.THIGH), "over": (.575, .004, .194, .126, -.124, 0, body.THIGH),
             "knee": (.505, .003, .190, .130, -.116, 0, knee), "under": (.440, .003, .190, .118, -.126, .006, body.SHIN), "calf": (.330, .003, .192, .108, -.138, 0, body.SHIN),
             "fold0": (.250, .001, .200, .116, -.150, .004, body.SHIN), "fold1": (.216, .005, .182, .102, -.134, .008, body.SHIN), "fold2": (.180, .001, .198, .118, -.148, .024, body.SHIN),
             "fold3": (.148, .005, .184, .110, -.136, .030, body.SHIN), "cuff": (.118, .001, .194, .126, -.146, .044, body.SHIN), "inner": (.132, .020, .130, .066, -.090, .044, body.SHIN)}
    middles = {}
    for name, (z, near, far, front, back, tilt, weight) in rings.items():
        middle = middles[name] = Vector(((near + far) / 2, (front + back) / 2, z))
        for k, (u, v) in enumerate(corners):
            lean = .007 * math.sin(k * 2.4 + z * 40) if name.startswith("fold") else 0
            cloth.add(f"{name}{k}", middle + Vector((u * (far - near) / 2, v * (front - back) / 2, tilt * v + lean)), weight[k] if isinstance(weight, list) else weight)
    names = ["hip", *rings]
    for high, low in zip(names, names[1:]):
        for k in range(9):
            m = (k + 1) % 9
            inside = (middles.get(high, middles["crotch"] + Vector((0, 0, .06))) + middles[low]) / 2
            cloth.face(f"{high}{k} {high}{m} {low}{m} {low}{k}", PANTS, inside + Vector((0, 0, .3)) if low == "inner" else inside)
    slim = {"loft": (.063, .055), "instep": (.062, .050), "crease0": (.060, .043), "calf0": (.062, .050), "crease1": (.060, .046)}  # To fit inside them.
    boot = HER_SNOW_BOOT | dict(rings=[(name, ahead, behind, *slim.get(name, (x, wide)), *rest) for name, ahead, behind, x, wide, *rest in HER_SNOW_BOOT["rings"][:9]])
    cosmetics.snow_boot(cloth, boot, BOOT, SOLE, FUR)
    cloth.mirror()
    legs = cosmetics.HIS_SNOW_LEGS | dict(
        creases=((((.020, .860), (.100, .815)), ((.030, .775), (.096, .742)), ((.030, .560), (.110, .530)), ((.176, .525), (.110, .492)), ((.040, .420), (.120, .385)), ((.180, .350), (.110, .308))),
                 (((.020, .850), (.110, .800)), ((.030, .545), (.140, .518)), ((.036, .490), (.120, .465)), ((.176, .400), (.090, .348)))),
        crotch=.85, cuff=(.074, .158), pocket=((.084, .935), (.122, .862)), band=.963, cord=(.885, .975))
    return cloth.result(cosmetics.snow_pants_paint(cloth, legs, boot, sorted((at.z, at.x, at.y) for at in middles.values()), (PANTS, SOLE, FUR)))


cosmetics.COLORS |= {name: (None, cosmetics.JUMP_COLORS) for name in ("jumpmaster_wraps", "jumpmaster_pants")}


def jumpmaster_wraps():
    """His wrapped hands, and the same cloth wound round her breasts."""
    return cosmetics.jumpmaster_wraps(False)


def jumpmaster_pants():
    """Like his: baggy down to just below the knee, and bound from there on."""
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.775, .004, .182, .114, -.128, 0, body.THIGH), "thigh": (.665, .004, .188, .118, -.124, 0, body.THIGH), "over": (.575, .003, .194, .124, -.122, 0, body.THIGH),
             "knee": (.505, .003, .196, .126, -.126, 0, knee), "under": (.452, .003, .192, .116, -.136, .004, body.SHIN), "bunch": (.412, .002, .172, .092, -.134, .012, body.SHIN),
             "fall": (.394, .002, .140, .058, -.116, .012, body.SHIN), "tuck": (.408, .005, .094, .010, -.084, 0, body.SHIN), "calf": (.370, .005, .094, .008, -.088, 0, body.SHIN),
             "mid": (.280, .004, .094, .012, -.088, 0, body.SHIN), "low": (.190, .010, .078, .012, -.066, 0, body.SHIN), "end": (.120, .010, .078, .020, -.064, 0, body.SHIN)}
    WRAP, METAL = 4, 5
    cloth, _, SHOE, SOLE = jeans_cut(rings, .130, lambda own: cosmetics.wind_legs(own, WRAP, (2, 3), .402, .100, 7, (.047, .020, .052), METAL))
    cloth.edges[WRAP] += [tuple(Vector((-at.x, at.y, at.z)) for at in edge) for edge in cloth.edges[WRAP]]
    cosmetics.wind_waist(cloth, WRAP, .952, 1.008, METAL)
    cosmetics.hang_charms(cloth, METAL, WRAP)
    upright = sorted((z, (near + far) / 2, (front + back) / 2) for z, near, far, front, back, *_ in list(rings.values())[:6]) + [(.885, .090, -.006), (.960, .080, -.006)]
    cut = dict(
        wrap=WRAP, bunch=(.388, .470), leg=lambda z: [np.interp(z, [spot[0] for spot in upright], [spot[k] for spot in upright]) for k in (1, 2)],
        creases=((((.020, .820), (.065, .795)), ((.150, .700), (.182, .676)), ((.020, .690), (.052, .672))), (((.020, .780), (.090, .745)), ((.030, .535), (.140, .510)), ((.060, .660), (.150, .630)))),
        knee=(.030, .150, .488, .592), pocket=[(.066, .940), (.076, .900), (.100, .868), (.140, .850)], panel=[(.088, .862), (.092, .760), (.098, .618)],
        yoke=[(0, .880), (.065, .900), (.140, .925)], back=[(.034, .865), (.104, .873), (.104, .800), (.069, .784), (.034, .796)], flap=[(.034, .843), (.069, .828), (.104, .849)])

    def paint(p, n, stuff):
        return cosmetics.jump_cloth(p, n, (stuff == WRAP, stuff == SHOE, stuff == SOLE, stuff == METAL), cloth, cut)

    return cloth.result(paint, exact=True)


HER_TUXEDO = cosmetics.HIS_TUXEDO | HER_HOODIE | dict(
    more={"clav2": .014, "arm1p": .015, "arm1q": .012, "arm1r": .011, "arm1s": .010}, own={"pec0": (0, .120, 1.262), "pec1": (.072, .137, 1.260), "pec2": (.125, .079, 1.258)},
    neck=[((0, .066, 1.352), {"chest": 1}), ((.040, .054, 1.361), {"chest": 1}), ((.070, .019, 1.389), {"chest": .75, "clavicle": .25}), ((.087, -.045, 1.418), {"chest": .75, "clavicle": .25}), ((.062, -.107, 1.413), {"chest": .75, "clavicle": .25}), ((0, -.122, 1.403), {"chest": 1})],
    collar=((0, .032, 1.396), (.030, .024, 1.402), (.055, -.010, 1.422), (.065, -.050, 1.446), (.052, -.104, 1.449), (0, -.120, 1.445)),
    rows={"ribs": (1.190, ((0, .121), (.064, .121), (.102, .076), (.113, -.006), (.105, -.066), (.062, -.096), (0, -.090)), [{"chest": .85, "spine": .15}] * 7),
          "belly": (1.095, ((0, .111), (.058, .106), (.091, .065), (.103, -.006), (.094, -.050), (.055, -.076), (0, -.069)), [{"spine": 1}] * 7),
          "belt": (1.010, ((0, .124), (.078, .119), (.125, .074), (.144, -.006), (.131, -.071), (.076, -.114), (0, -.102)), [{"spine": .45, "hips": .55}] * 7),
          "slack": (.945, ((0, .141), (.092, .136), (.148, .083), (.174, -.006), (.159, -.086), (.091, -.143), (0, -.128)), [cosmetics.RIDER_SHARE(x) for x in (0, .08, .11, .10, .07, .04, 0)]),
          "hem": (.875, ((0, .153), (.103, .148), (.166, .091), (.196, -.006), (.179, -.100), (.103, -.158), (0, -.146)), [cosmetics.RIDER_SHARE(x) for x in (0, .20, .26, .22, .14, .08, 0)])},
    sleeves={"arm2": ("arm2", .011), "arm3": ("arm3", .011), "arm4": ("arm4", .011), "arm5": ("arm5", .011), "full": ("arm5", .011, "arm6", .50, body.FORE), "end": ("arm5", .011, "arm6", .84, body.FORE),
             "cuff": ("arm6", .006, "palm", .06, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .002, "palm", .02, {"forearm": .8, "hand": .2})},
    button=1.085, lapel=.76, pockets=(.975, .084, .030))


def tuxedo_jacket():
    """His tuxedo jacket, shirt and tie, cut for her."""
    return cosmetics.tuxedo_jacket(HER_TUXEDO)


def tuxedo_trousers():
    """Like his: slim, with a satin stripe, over patent leather shoes."""
    knee = [body.KNEECAP if k < 3 else body.KNEE_CORNER if k in (3, 7, 8) else body.KNEE_CREASE for k in range(9)]
    rings = {"crotch": (.775, .004, .168, .106, -.120, 0, body.THIGH), "thigh": (.665, .004, .152, .096, -.102, 0, body.THIGH), "over": (.575, .004, .138, .088, -.088, 0, body.THIGH),
             "knee": (.505, .004, .129, .084, -.080, 0, knee), "under": (.445, .004, .126, .076, -.088, .003, body.SHIN), "shin": (.340, .004, .126, .066, -.100, 0, body.SHIN),
             "calf": (.210, .004, .122, .066, -.094, .002, body.SHIN), "fold0": (.122, .002, .124, .076, -.102, -.010, body.SHIN), "fold1": (.102, .005, .119, .070, -.096, -.010, body.SHIN),
             "hem": (.046, .003, .126, .090, -.108, .026, body.SHIN), "inner": (.075, .014, .108, .060, -.084, .024, body.SHIN)}
    cloth, LINING, SHOE, SOLE = jeans_cut(rings, .130)
    spots = sorted((z, (near + far) / 2, (front + back) / 2) for name, (z, near, far, front, back, *_) in rings.items() if name != "inner")
    middle = lambda z: tuple(np.interp(z, [s[0] for s in spots], [s[k] for s in spots]) for k in (1, 2))

    def paint(p, n, stuff):
        return cosmetics.paint_tuxedo(p, n, middle, (.934, .974), 1, stuff == SHOE, stuff == SOLE, stuff == LINING)

    return cloth.result(paint)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["shaved", "bob", "half_up", "cascading_waves", "long_straight", "braided_bun", "viking_braids", "high_ponytail", "high_bun", "pixie", *CLOTHES]:
        (cosmetics.COSMETICS / name).mkdir(parents=True, exist_ok=True)
        if name in CLOTHES:
            body.verts = female.verts
            female.use_her_paint()
            points, polygons, paint, *rest = globals()[name]()
            cosmetics.build(name, points, polygons, paint, *rest)
            body.verts = female.upright_verts
            continue
        points, polygons, paint, *rest = globals()[name]()
        rest += [None] * (3 - len(rest))
        if name != "shaved":  # Too thin to need it.
            hatted = getattr(globals()[name], "hatted", {})  # Where its function has a place of its own for a point.
            fitted = rest[2] or under_hat([Vector(p) for p in points], polygons, hatted)
            rest[2] = [p + PLACE for p in fitted]
        moved = lambda *args, paint=paint: paint(args[0] - np.array(PLACE), *args[1:])
        if len(rest) > 3 and rest[3]:
            rest[3] = [(part, lambda here, belongs=belongs: belongs(here - PLACE), at + PLACE, *more) for part, belongs, at, *more in rest[3]]
        cosmetics.build(name, [Vector(p) + PLACE for p in points], polygons, moved, *rest)
