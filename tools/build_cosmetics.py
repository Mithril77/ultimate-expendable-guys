"""Builds cosmetics that fit the base body: content/cosmetics/<id>/<id>.glb, with their textures.

Run after editing, or after changing the body: python tools/build_cosmetics.py [id ...]
Each one is a function at the bottom that returns the right half of a mesh, in the same axes and
place as the body in build_character.py, and a paint function like the one in paint_character.py.
Clothes also return which polygons are the second material, and each point's bone weights.
"""
import math
import sys
from pathlib import Path

import build_character as body
from band_prints import BACKS, BANDS
import bmesh
import bpy
import numpy as np
from hockey_logos import TEAMS as HOCKEY_TEAMS, logo as hockey_logo
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from PIL import Image

import paint_character
from paint_character import BLOOD, DENSITY, SKIN, color as paint_skin, see_through, unwrap

COSMETICS = Path(__file__).resolve().parent.parent / "content/cosmetics"
# Dark to light.
# Every hairstyle and beard is painted in these four. The game swaps them for the hair colour: see CosmeticDef.HIS_HAIR.
HAIR = ["2b1c15", "3b281d", "4c3527", "5d4332"]
LINEN = ["5f523f", "7d6e55", "988869", "a59475", "ad9c7c", "bbab8b"]
PALE_LINEN = ["5a5141", "796e5a", "978b72", "aca085", "b7ab90", "c5b99f"]
WOOD = ["271c19", "3a2a24", "4e3a30", "654c3c", "7d604a", "96775b"]  # As in build_props.py.
CARGO = ["40371f", "5b4e33", "75654a", "877653", "93825d", "a5946d"]
COMPRESSION = ["0c0c0e", "131316", "1a1a1e", "222227", "2c2c32", "383840"]
BANDANA = ["08080a", "101013", "1b1b1f", "27272c", "b9b4a6"]  # The last is the print.
IRON = ["1a191b", "2d2c2f", "434246", "5e5c5e"]
STEEL = ["222327", "3d3f44", "5b5e63", "797c80", "95989a", "b3b5b4"] + ["5b5e63", "797c80", "95989a"]  # The last three are 2 to 4 again, where rust gathers.
POT = ["2a2d32", "4f545a", "7c8187", "a2a6aa", "c3c6c8", "e6e8e8"] * 2  # The second six are where rust gathers.
ON_SKIN = ("shaved", "stubble", "warrior_cut")  # The skin shows through these, so their textures are see-through there. Their def.tres sets on_skin.
# Other colours: which palette above to swap, and what for. Each becomes <id>_<number>.png.
FINE = {}  # Cosmetics with a finer texture: how many times DENSITY. Their paint functions have to go by that too.
COLORS = {
    "bandana": ("BANDANA", [["2c0c0d", "461415", "661f1f", "7c2a28", "c4bba9"], ["10182a", "18243d", "24365a", "2f456f", "bcbab0"], ["1b2014", "2a311f", "3e472e", "4d573a", "bfb99f"]]),  # Red, navy, olive.
    "linen_pants": ("LINEN", [["29281c", "383625", "45432f", "4c4a33", "504e36", "58563c"], ["2a1f17", "392a1f", "473527", "4e3a2b", "523d2d", "5a4332"]]),  # Olive, umber.
    "linen_shirt": ("PALE_LINEN", [["2d2b1f", "3e3c2a", "4f4c36", "5b583e", "625f43", "6b6849"], ["301f17", "422b20", "543729", "623f2f", "694433", "734a38"]]),  # Moss, russet.
    "cargo_pants": ("CARGO", [["1f1610", "31241a", "433225", "503d2d", "5a4634", "6a5441"], ["1b2015", "2a3120", "3a432d", "465036", "505a3e", "606b4b"]]),  # Brown, green.
    "compression_shirt": ("COMPRESSION", [["77787a", "929392", "acaba8", "bfbdb8", "cccac4", "d9d6d0"], ["101a2e", "182641", "213355", "2b4068", "364e7a", "456090"], ["2c0d0e", "421415", "591b1b", "6d2121", "802a29", "953a36"]]),  # White, blue, red.
    "chainmail": ("PADDING", [["161c2b", "232e47", "2f3f60", "394b6e"]]),  # Blue.
    "ragged_tunic": ("RAGS", [["0f120e", "191e17", "242c22", "30392c", "3b4435", "495140"], ["160d0d", "251414", "371e1d", "472726", "56322f", "663f3b"]]),  # Green, red.
    "ragged_trousers": ("PANTS", [["12130f", "1d1f16", "282c21", "333729", "3e4232", "4b4e3d"], ["160f0f", "231817", "322322", "402d2b", "4c3834", "5a4540"]]),  # Green, red.
    "kilt": ("KILT", [["0e0909", "280f10", "4a1817", "766337", "1a2730", "0e0c0c", "1c1817", "2d2624", "40372f", "57493d"], ["090b10", "121929", "1f2c45", "6f7373", "71572b", "4e473e", "776d5f", "9c917f", "bcb19d", "d6ccb8"], ["130e09", "342514", "604722", "8a7953", "571b16", "26120b", "462013", "6b331c", "8d4a28", "ab693d"]]),  # Red with black fur, blue with white, ochre with fox.
    "gambeson": ("GAMBESON", [["1e0c0f", "37141a", "531d25", "6d2731", "83343e", "9b4c51"], ["091e1f", "103335", "174a4c", "216566", "2e7d7b", "4e9793"]]),  # Maroon, teal.
    "gambeson_breeches": ("GAMBESON", [["1e0c0f", "37141a", "531d25", "6d2731", "83343e", "9b4c51"], ["091e1f", "103335", "174a4c", "216566", "2e7d7b", "4e9793"]]),  # Maroon, teal.
    "scout_vest": ("SCOUT", [["171f29", "27333f", "384757", "4b5c6d", "617283", "2f3236", "5a5f65", "7e8388", "a0a5a9", "bdc1c3", "1b1715", "312b26", "473f38", "5c5349", "73685d", "55534c", "7a776e", "9d998f", "bcb9ae"]]),  # Grey-blue, silver, grey-brown.
    "scout_trousers": ("SCOUT", [["171f29", "27333f", "384757", "4b5c6d", "617283", "2f3236", "5a5f65", "7e8388", "a0a5a9", "bdc1c3", "1b1715", "312b26", "473f38", "5c5349", "73685d", "55534c", "7a776e", "9d998f", "bcb9ae"]]),  # Grey-blue, silver, grey-brown.
    "bucket": ("WOOD", [["211f1c", "322f2b", "45413b", "59544c", "6d675d", "837c70"], ["180e0b", "271712", "37221a", "472d22", "56382b", "694838"]]),  # Weathered grey, tarred.
    "kettle_helm": ("STEEL", [["1b1716", "302a28", "49413d", "5e544e", "726760", "877b71"] + ["482b1f", "643f2b", "7c5137"]]),  # Rusty.
    "pot": ("POT", [["211c1a", "3a322e", "554b45", "6c615a", "82766d", "9a8d82"] + ["24150f", "3a2219", "50301f", "693e28", "7e4e32", "8f6040"]]),  # Rusty.
    "bunny_ears": ("BUNNY_EARS", [
        # Pure white fur all the way to tips (0-5, 9-11), soft pink inner ear (6-8), pearl-white headband (12-14).
        ["8f939c", "b2b6bf", "d0d4dc", "e4e7ed", "f2f4f7", "fcfdfe"] + ["d87a90", "f09cb0", "fac2cf"] + ["e4e7ed", "f2f4f7", "fcfdfe"] + ["aeb2ba", "d4d8df", "eceff4"],
        # Cocoa brown fur (0-5), warm cream-peach inner ear (6-8), espresso tips (9-11), dark leather headband (12-14).
        ["2e1c14", "472c1f", "623f2c", "7a533c", "946a4f", "ad8366"] + ["9c6858", "c48b78", "e0b09e"] + ["140c09", "241610", "382319"] + ["1d100a", "3a2114", "5a3521"],
        # Black fur (0-5, 9-11), rosy-pink inner ear (6-8), black headband (12-14).
        ["0b0c10", "14161d", "1f222c", "2d313e", "3e4354", "52586c"] + ["a84d62", "cf6d84", "eb94a8"] + ["0e1016", "191c25", "282c38"] + ["0a0a0d", "181820", "292934"],
        # Warm cinnamon-fawn fur (0-5), blush-cream inner ear (6-8), chocolate tips (9-11), tan headband (12-14).
        ["663f22", "85552f", "a66e3e", "c48952", "dba26c", "edbc8a"] + ["b87868", "dc9c8c", "f2c2b4"] + ["3d2111", "59321b", "7a4829"] + ["4a2c16", "6b4122", "8c5830"],
        # Pastel pink fur all the way to tips (0-5, 9-11), deeper rose inner ear (6-8), soft pink headband (12-14).
        ["9e6372", "bd7e8e", "d99cac", "eab5c3", "f5ccd7", "fde2e9"] + ["b8506b", "d96c88", "f294ad"] + ["eab5c3", "f5ccd7", "fde2e9"] + ["b57c8b", "d69dab", "edc0cc"],
    ]),
}
# Bunny ears: ivory-cream fur (0-5), soft peach-pink inner ear (6-8), smoky charcoal tips (9-11), slim chestnut headband (12-14).
BUNNY_EARS = ["6a6052", "8e8372", "b0a491", "cac0ae", "ded6c6", "ede7dc"] + ["a66a60", "cb8c80", "e6b2a6"] + ["1d2129", "343b47", "555f6e"] + ["26150e", "47281a", "683d27"]
# Six for denim, its stitches, three for the belt, two for the buckle, three for white leather, three for coloured leather, two for the sole's side, its bottom, and the dark inside.
JEANS = ["10131a", "191e28", "222937", "2c3546", "394456", "4b586b"] + ["191e28"] + ["20130c", "38210f", "4f3119"] + ["6c6a66", "a5a29a"] + ["8f8d88", "b8b5ae", "d6d3cb"] + ["4a0d10", "751417", "931c1e"] + ["a09c92", "c6c2b7"] + ["6a1316", "0a0f1a"]
JEANS_LIGHT = ["333d47", "45535f", "586a78", "6a8090", "8197a5", "9badb8"] + ["4c5b68"] + ["0c0c0d", "19191b", "2a2a2d"] + ["6c6a66", "a5a29a"] + ["8f8d88", "b8b5ae", "d6d3cb"] + ["0b0b0c", "161618", "232326"] + ["a09c92", "c6c2b7"] + ["111113", "1c2733"]
JEANS_GREY = ["2b2b29", "3b3a37", "4c4b47", "5e5d58", "716f69", "878580"] + ["3b3a37"] + ["0c0c0d", "19191b", "2a2a2d"] + ["6c6a66", "a5a29a"] + ["8f8d88", "b8b5ae", "d6d3cb"] + ["12244a", "1a3468", "254580"] + ["a09c92", "c6c2b7"] + ["182f5e", "171716"]
COLORS["baggy_jeans"] = ("JEANS", [JEANS_LIGHT, JEANS_GREY])
BAND = "GOOSEFIST"
COLORS["band_tee"] = ("BAND", [band for band in BANDS if band != BAND])
MAIL_TONES = ["18181b", "2b2b2f", "434348", "5f5f64", "7b7b7f", "909091"]
PADDING = ["2e1512", "47201b", "5b2b24", "68352c"]
PLATE = ["19191b", "303236", "494c50", "62656a", "7c7f82", "a0a19f"]  # Duller than the hats' steel.
GLOVES = ["17120f", "261e19", "362b24", "453831"]
RAGS = ["0e1217", "181e26", "232b35", "2d3542", "36404d", "434e5a"]  # Drab blue.
PANTS = ["0f1216", "191d22", "242930", "2e353d", "383f48", "444c55"]  # The trousers to go with it.
RAGS_DIRT = ["1a1512", "2b231d", "3b3027", "4a3d31"]
RAGS_SASH = ["26272a", "3b3d40", "52555a", "6a6d71"]
RAG_WRAPS = ["0d0d0e", "19191b", "272729", "363638", "454547"]
OLD_LINEN = ["3a3228", "50463a", "685b4a", "7f705a", "91816a", "a19179"]
KILT = ["0b0e0c", "141f17", "203727", "646f59", "662722"] + ["1f1d1c", "37332f", "534d47", "716a62", "938b80"]  # Tartan: two dark bands crossing, one, the ground, a pale line, a bright one. Then the fur, here grey.
SHIN_RAGS = ["17110e", "2a201a", "3b2e26", "4b3c32"]
SCOUT = ["3a1b0d", "5c2f17", "7c4420", "965829", "ad6d3a", "1b191c", "343138", "4f4b53", "6a656d", "89848c", "190d07", "301a0e", "4a2a18", "633c23", "7d4f32", "665031", "8a7047", "a98e5d", "c4ab78"]  # Five for the vest, five for the plates, five for the leather and the trousers, and four for the fur.
SCOUT_LINEN = ["4c4a46", "706d67", "8d8a82", "a8a49b", "bcb8ae", "cbc7bd"]
KNIGHT_BLUE = ["111926", "1a2539", "26344c", "32435e", "42546d"]
KNIGHT_PALE = ["5f6b7c", "8b939d", "b9bec2", "d0d4d6"]
KNIGHT_STEEL = ["2f3236", "5a5f65", "7e8388", "a0a5a9", "bdc1c3", "d6d8d8"]  # Like the scout's silver plates.
DARK_STEEL = ["121317", "21242b", "333842", "494f5c", "646b78", "8c93a0"]  # Blackened steel.
GOLD_STEEL = ["33230f", "5a401b", "826029", "a6803e", "c5a35e", "e0c78b"]  # Burnished gold plate.
KNIGHT_LEATHER = ["170c07", "2a180e", "422718", "5a3824", "755036"]
DARK_LEATHER = ["0c0b0c", "181618", "262326", "363236", "4a454a"]
KNIGHT_CREAM = ["7d6d50", "a6936e", "cab891", "e0d1ae"]
COLORS |= {
    "close_helm": ("KNIGHT_STEEL", [DARK_STEEL, GOLD_STEEL]),  # Blackened steel, burnished gold.
    "knight_surcoat": (None, [
        {"KNIGHT_BLUE": ["24080a", "3d0f12", "58171b", "732124", "8c3030"], "KNIGHT_PALE": KNIGHT_CREAM, "KNIGHT_STEEL": DARK_STEEL, "KNIGHT_LEATHER": DARK_LEATHER},  # Crimson with blackened steel.
        {"KNIGHT_BLUE": ["0e1c11", "172e1d", "22432a", "2e5838", "3e6d48"], "KNIGHT_PALE": KNIGHT_CREAM, "KNIGHT_STEEL": GOLD_STEEL},  # Forest green with burnished gold.
    ]),
    "knight_greaves": (None, [
        {"KNIGHT_STEEL": DARK_STEEL, "GAMBESON_DARK": ["0c0708", "160c0e", "241417", "321c20", "40252a"], "KNIGHT_LEATHER": DARK_LEATHER},  # Blackened steel.
        {"KNIGHT_STEEL": GOLD_STEEL, "GAMBESON_DARK": ["0a100b", "111c14", "1b2a1e", "253829", "304735"]},  # Burnished gold.
    ]),
}
GAMBESON = ["412911", "6e471c", "986727", "bb8634", "cf9f45", "d8b666"]  # Yellow.
GAMBESON_DARK = ["090909", "101012", "1a1a1b", "242425", "2e2e2f"]
GAMBESON_CORD = ["2b251e", "3b342b", "4d4337", "5e5343", "6b5f4e", "776b5a"]
GAMBESON_STEEL = ["151517", "282a2d", "3d4043", "525559", "686b6d", "868786"]
GAMBESON_STRAP = ["140d09", "22140e", "321e14", "442a1b", "573824"]
GAUNTLETS = ["120d0b", "1e1612", "2c211b", "392c25", "49392f"]  # Everything on the gambeson set that isn't the colour.
# The motorcycle rider: leather (0-5), the coloured panels (6-9), the stripes beside them (10-12), steel (13-15), and the visor (16-19).
RIDER = ["0b0b0d", "151517", "202023", "2c2c30", "3a3a3f", "4c4c52"] + ["3a0f10", "561618", "741f20", "8e2c2a"] + ["77736a", "a39f95", "c4bfb4"] + ["3d3f44", "797c80", "b3b5b4"] + ["0b0d12", "161b24", "27303d", "5d6f82"]
OTHER_RIDERS = [["1a0f0a", "2b1a11", "3e271a", "523524", "684632", "7f5a43"] + ["6b5f4a", "8d7f66", "ab9c80", "c3b597"] + ["141112", "221d1c", "312a27"] + ["3d3f44", "797c80", "b3b5b4"] + ["140d07", "2b1b0c", "4d3113", "a0762f"],
                ["3b3d40", "5a5d61", "7d8084", "96989b", "acadae", "c2c2c1"] + ["101c33", "19294a", "243a63", "33507f"] + ["0d0d0f", "1a1a1d", "28282c"] + ["3d3f44", "797c80", "d6d8d8"] + ["0b0d12", "161b24", "27303d", "5d6f82"]]  # Brown with cream, pale grey with blue.
COLORS |= {name: ("RIDER", OTHER_RIDERS) for name in ("rider_helmet", "rider_jacket", "rider_pants")}
# The bomber jacket: nylon (0-5), the ribbed ends (6-8), the lining (9-10) and the zips (11-12).
BOMBER = ["15180f", "20251a", "2e3526", "3c4431", "4a533d", "5b654b"] + ["1b1f15", "2a3022", "394130"] + ["6b3216", "8f4a22"] + ["797c80", "b3b5b4"]
COLORS["bomber_jacket"] = (None, [
    {"BOMBER": ["0a0a0c", "121215", "1c1c20", "27272c", "323238", "414148"] + ["0c0c0e", "17171a", "232327"] + ["3a1013", "561a1d"] + ["797c80", "b3b5b4"], "COMPRESSION": ["77787a", "929392", "acaba8", "bfbdb8", "cccac4", "d9d6d0"]},  # Black, lined with red, over white.
    {"BOMBER": ["1c090c", "2c1014", "40181e", "532128", "652b33", "7a3942"] + ["0f0d0e", "1b1819", "282425"] + ["6f6450", "93866c"] + ["797c80", "b3b5b4"], "COMPRESSION": ["2f3033", "434549", "585a5f", "6a6d72", "777a7f", "878a8f"]},  # Burgundy, lined with cream, over grey.
])
# The oversized hoodie: cloth (0-5), its inside (6-7), and the cords and their ends (8-9).
OVERSIZED = ["171d27", "222b38", "303b4b", "3e4b5e", "4b5a6e", "5b6b80"] + ["141922", "1c232e"] + ["a9a498", "5d626c"]
OTHER_OVERSIZED = [["34201f", "4b3130", "664544", "7f5a58", "926b68", "a57e7a"] + ["2b1a1a", "3a2524"] + ["cfc6b8", "5d626c"], ["0f0f11", "19191c", "242428", "2f2f34", "3a3a40", "47474e"] + ["0b0b0d", "121215"] + ["a9a498", "5d626c"]]  # Faded rose, charcoal.
COLORS["oversized_hoodie"] = ("OVERSIZED", OTHER_OVERSIZED)
COLORS["band_hoodie"] = ("BAND", [band for band in BANDS if band != BAND])
# The skate helmet: shell (0-5), lining (6-7), and the rubber edge (8-9).
SKATE = ["16282b", "22403f", "315a58", "437572", "5b908a", "7dada4"] + ["17181a", "26282b"] + ["141416", "222326"]
COLORS["skate_helmet"] = ("SKATE", [["0e0e10", "18181b", "242428", "323237", "44444a", "5c5c63"] + SKATE[6:], ["35120f", "511c18", "712a23", "8f3a31", "a85147", "c0736a"] + SKATE[6:], ["2f2d29", "7f796e", "9b9589", "b0a99c", "c3bdb0", "d5d0c5"] + SKATE[6:]])  # Black, red, bone.
TEAM = "GOOSEFIST"  # Whose hockey jersey, pants and helmet.
COLORS |= {name: ("TEAM", [team for team in HOCKEY_TEAMS if team != TEAM]) for name in ("hockey_jersey", "hockey_pants", "hockey_helmet")}
# The construction worker: faded neon cloth (0-5), the strips under the tape (6-8), the tape (9-12), and black hems with a pen (13-14, 14 is lighter).
NEON_GREEN = ["2a3313", "46541b", "667826", "84973a", "9daf52", "b3c270"]
NEON_ORANGE = ["3f1a0d", "6b2d15", "95441f", "b55a2c", "c87443", "d69264"]
TAPE = ["55534d", "74716a", "918d84", "a8a49a"] + ["1a1a1c", "2b2b2e"]
HI_VIS = NEON_GREEN + NEON_ORANGE[1:4] + TAPE
COLORS["hi_vis_vest"] = ("HI_VIS", [NEON_ORANGE + ["6b7a2c", "93a447", "a9b862"] + TAPE])
# The hard hat: shell (0-5), and lining (6-8). The cone: plastic (0-5), its inside (6-7), and the bands (8-10).
HARD_HAT = ["3f2c0f", "6a4b18", "957026", "b28b36", "c2a04f", "cfb471"] + ["121213", "1d1d1f", "2a2a2d"]
COLORS["hard_hat"] = ("HARD_HAT", [NEON_ORANGE + HARD_HAT[6:], NEON_GREEN + HARD_HAT[6:], ["4a4740", "7a756a", "9b9589", "b0a99c", "c3bdb0", "d0cabd"] + HARD_HAT[6:]])  # Orange, green, white.
DUNCE = ["15130f", "2a2620", "6d6555", "8f8672", "aea48d", "c4bba4", "d3cbb6"]  # Ink, then paper.
# The main yarn, the pale stripes and the one between them, each dark to light, then the lining. With two colours, the one between is the main yarn.
KNIT = ["141c2b", "1f2b40", "2b3a53", "94724a", "b8935f", "d0ae7a", "13231c", "1d3429", "294738", "10151f"]  # Navy, tan and green.
COLORS["knit_hat"] = ("KNIT", [
    ["2f0e11", "481619", "5f2022", "9a8d75", "beb195", "d6cbb0", "2f0e11", "481619", "5f2022", "1f0a0c"],  # Maroon and cream.
    ["17181b", "26282c", "36393e", "8f918f", "b4b6b3", "cfd0cb", "6b2c14", "8f3f1e", "aa552e", "101113"],  # Charcoal, pale grey and rust.
    ["18261a", "253826", "344b33", "9a8660", "bda87d", "d4c19a", "18261a", "253826", "344b33", "101a11"]])  # Forest green and oat.
CONE_TONES = NEON_ORANGE + ["1c0b04", "3a1506"] + ["77736a", "a39f95", "b8b3a7"]
COLORS["traffic_cone"] = ("CONE_TONES", [NEON_GREEN + ["0c1604", "1c3207"] + CONE_TONES[8:]])
BASCINET = ["222327", "3d3f44", "5b5e63", "797c80", "95989a", "b3b5b4"] * 2  # The second six are where rust gathers.
COLORS["bascinet"] = ("BASCINET", [DARK_STEEL * 2, GOLD_STEEL * 2, ["10161f", "1d2a3b", "2d4058", "405874", "5b7592", "8fa6bb"] * 2,
                                   ["1f1c1b", "37322f", "514a46", "6a625c", "827970", "9a9188"] + ["24150f", "3a2219", "50301f", "693e28", "7e4e32", "8f6040"]])  # Blackened, burnished gold, blued, rusty.
# The uniforms of the restaurants in Fast Food Feud. The polo: cloth, trim and the edges of the trim, each five tones dark to light, and the colours of its prints.
COLBY_BLUE, COLBY_NAVY, COLBY_CREAM = ["142c50", "1d3f70", "285592", "326bb0", "4680c2"], ["0b1526", "12223c", "1a3056", "223e6c", "2e4f84"], ["6f6a5c", "948d7b", "bdb5a0", "dbd2bd", "e9e1cf"]
IVORY_CLOTH, IVORY_RED = ["6c675b", "938d7d", "b9b2a0", "d8d1bf", "e7e1d1"], ["360d0e", "541516", "782120", "982c29", "ac3d37"]
POLOS = {"colbys": dict(cloth=COLBY_BLUE, trim=COLBY_NAVY, edge=COLBY_CREAM, inks={"w": "e6decb", "n": "1a3056", "o": "c08a45", "s": "8fb6dc"}, tag=("e6decb", "1a3056")),
         "ivory_keep": dict(cloth=IVORY_CLOTH, trim=IVORY_RED, edge=IVORY_CLOTH, inks={"r": "982c29", "g": "d0a038"}, tag=("982c29", "e7e1d1"))}
POLO_LOGOS = {"colbys": """
...wwwww...
.wwnnnnnww.
.wnnnwnnnw.
wnnnwwwnnnw
wnnwwwwwnnw
wnnnooonnnw
.wnnooonnw.
.wwnnonnww.
...wwwww...
""", "ivory_keep": """
r.r.....r.r
rrr.r.r.rrr
rrr.rrr.rrr
rrrrrrrrrrr
rrrrr.rrrrr
rrrr...rrrr
rrrr...rrrr
"""}
POLO_BACKS = {"colbys": """
............w............
...........www...........
..........wwwww..........
..........wwwws..........
.........wwwwwss.........
........wwwwwwwww........
........wwwwwwsss........
.........ooooooo.........
.........ononono.........
..........ooooo..........
..........nonon..........
...........ooo...........
...........non...........
............o............
.........................
www.www.w...ww..w.w.w.www
w...w.w.w...w.w.w.w.w.w..
w...w.w.w...ww..www...www
w...w.w.w...w.w..w......w
www.www.www.ww...w....www
.........................
sssssssssssssssssssssssss
""", "ivory_keep": """
......r..........r.......
......rgg........rgg.....
......r..........r.......
....r.r.r......r.r.r.....
....rrrrr.r..r.rrrrr.....
....rrrrr.rr.r.rrrrr.....
....rr.rrrrrrrrrr.rr.....
....rr.rrrrrrrrrr.rr.....
....rrrrrrr..rrrrrrr.....
....rrrrrr....rrrrrr.....
....rrrrrr....rrrrrr.....
.........................
....r.r.r.rrr.rr..r.r....
....r.r.r.r.r.r.r.r.r....
....r.r.r.r.r.rr...r.....
....r.r.r.r.r.r.r..r.....
....r..r..rrr.r.r..r.....
.........................
.....r.r.rrr.rrr.rrr.....
.....r.r.r...r...r.r.....
.....rr..rr..rr..rrr.....
.....r.r.r...r...r.......
.....r.r.rrr.rrr.r.......
"""}
# Khakis: cloth (0-5), the belt (6-8) and its buckle (9-10), black work shoes (11-14) and their soles (15-16).
KHAKI = ["4b3d29", "6b5a3e", "8d7954", "a8936a", "b8a37a", "c8b58d"] + ["0f0d0c", "1c1917", "2b2623"] + ["6c6a66", "a5a29a"] + ["0d0d0f", "18181b", "26262a", "3c3c42"] + ["0f0f10", "1d1d1f"]
HEADSET = ["0b0b0d", "151517", "202023", "2f2f33", "434348"]
# The tuxedo: wool (0-5), satin (6-9), the shirt (10-13), the tie (14-17), two spare, and patent leather (20-23).
TUXEDO = ["08080a", "0f0f12", "17171b", "202025", "2b2b31", "37373e"] + ["0b0b0d", "26262c", "35353c", "4c4c55"] + ["77736a", "9b968b", "bdb7aa", "d0cabd"] + ["0a0a0c", "17171a", "25252a", "34343a"] + ["77736a", "a39f95"] + ["070708", "121214", "222226", "55555c"]
OTHER_TUXEDOS = [["0a0e18", "111827", "192338", "22304a", "2d3d5a", "3a4b6a"] + ["080b12", "141b2a", "1e2739", "36425a"] + TUXEDO[10:14] + ["2b0c0f", "4a1519", "652024", "7d2e2f"] + TUXEDO[18:],
                 ["4f4a40", "7d7666", "9f9786", "b5ad9b", "c6bfae", "d5cfc0"] + TUXEDO[6:10] + ["77736a", "a09b90", "c6c1b5", "dad5c9"] + TUXEDO[14:]]  # Midnight blue with a dark red tie, ivory with black satin.
COLORS |= {name: ("TUXEDO", OTHER_TUXEDOS) for name in ("tuxedo_jacket", "tuxedo_trousers")}
# The plate carrier and its helmet: cloth or shell (0-5), webbing and soft patches (6-8), black plastic (9-12), and the lenses (13-15).
CARRIER = ["2b2516", "41381f", "5b4e33", "75654a", "877653", "978763", "4b4029", "665839", "7d6c4c", "0c0c0d", "19191b", "2b2b2e", "3e3e42"]
TACTICAL = CARRIER + ["0c1f14", "1f4a2c", "6fa06a"]
CARRIERS = [["151a11", "20271a", "2f3826", "3f4a33", "4d5940", "5d694e", "262e1e", "36402b", "465239", "0c0c0d", "19191b", "2b2b2e", "3e3e42"], ["0a0a0c", "121214", "1b1b1e", "27272b", "333338", "404046", "141417", "202024", "2d2d32", "0c0c0d", "19191b", "2b2b2e", "3e3e42"]]  # Green, black.
COLORS["ballistic_vest"] = (None, [{"CARRIER": CARRIERS[0]}, {"CARRIER": CARRIERS[1], "COMPRESSION": ["2f3033", "434549", "585a5f", "6a6d72", "777a7f", "878a8f"]}])  # The black one over a grey shirt.
COLORS["tactical_helmet"] = ("TACTICAL", [tones + TACTICAL[13:] for tones in CARRIERS])
BRASS = ["4a3518", "7a5b2a", "a08044"]
LEATHER = ["1d120d", "301d14", "472b1c", "613c26", "7c5033"]

rgb = lambda code: [int(code[i:i + 2], 16) for i in (0, 2, 4)]


def build(name, points, polygons, paint, second=None, weights=None, under_hat=None, hinge=None, over_hair=None, mirror=True, sway=None, bones=None, morphs=None, apart=None):
    """mirror: whether this is only the right half. If not, second has to be given.
    under_hat: where the points go while a hat is worn. The game knows it as a blend shape.
    over_hair: the same for a hat that fits closely, while there is thick hair under it.
    sway: how far the air moves each point, in metres. The shader reads it from the second UV.
    bones: more bones, that Drape swings, as name -> (parent, head, tail).
    apart: (name, whether a polygon with these points belongs to it), for an object of its own that bends with the body too.
    hinge: makes the second material an object of its own, "dangle", that can swing from here.
    For several, a list of (name, whether a polygon with this middle belongs to it, hinge, parent), and True after that for one that takes
    the shape under a hat as well. The game holds it still there."""
    corners, mirrored = [tuple(p) for p in points], []
    for i, (x, y, z) in enumerate(corners[:]):
        lone = not mirror or abs(x) < 1e-5
        mirrored.append(i if lone else len(corners))
        if not lone:
            corners.append((-x, y, z))
    if mirror:
        polygons = polygons + [tuple(mirrored[i] for i in reversed(f)) for f in polygons]
    second = second or [False] * (len(polygons) // 2)
    second = (second * 2)[:len(polygons)]
    fine = FINE.get(name, 1)
    wide = (256 if weights else 128) * fine
    paint_character.DENSITY = DENSITY * fine
    draw = lambda: unwrap(corners, polygons, second, paint, wide)[0]
    painted = (lambda: see_through(draw)) if name in ON_SKIN else draw
    uvs, sheet = unwrap(corners, polygons, second, paint, wide)[1], painted()

    if name in COLORS:
        palette, others = COLORS[name]
        for number, tones in enumerate(others, 1):
            swaps = tones if isinstance(tones, dict) else {palette: tones}
            own = {k: globals()[k] for k in swaps}
            globals().update(swaps)
            Image.fromarray(painted()[::-1]).save(COSMETICS / name / f"{name}_{number}.png")
            globals().update(own)
    paint_character.DENSITY = DENSITY

    if weights:  # Bends with the body, so it comes with the body's skeleton.
        rig, naked = body.build()
        for part in [o for o in bpy.data.objects if o.type == "MESH"]:
            bpy.data.objects.remove(part)
        if bones:
            bpy.context.view_layer.objects.active = rig
            bpy.ops.object.mode_set(mode="EDIT")
            for bone, (parent, head, tail) in bones.items():
                own = rig.data.edit_bones.new(bone)
                own.head, own.tail, own.parent = head, tail, rig.data.edit_bones[parent]
            bpy.ops.object.mode_set(mode="OBJECT")
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], polygons)
    layer = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        for loop, uv in zip(polygon.loop_indices, uvs[polygon.index]):
            layer.data[loop].uv = uv
    if sway:
        second_layer = mesh.uv_layers.new()
        for polygon in mesh.polygons:
            for loop, i in zip(polygon.loop_indices, polygon.vertices):
                second_layer.data[loop].uv = (0, 1 + sway[i])  # Exporting turns it over, so it ends up below 0, where the body's never is.
    image = bpy.data.images.new("texture", sheet.shape[1], sheet.shape[0], alpha=name in ON_SKIN)
    image.pixels.foreach_set((np.dstack([sheet, np.full(sheet.shape[:2], 255)])[..., :4] / 255).astype(np.float32).ravel())
    image.pack()
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_backface_culling = True
    nodes = material.node_tree.nodes
    texture = nodes.new("ShaderNodeTexImage")
    texture.image, texture.interpolation = image, "Closest"
    material.node_tree.links.new(texture.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
    if name in ON_SKIN:  # Or exporting would drop it.
        material.node_tree.links.new(texture.outputs["Alpha"], nodes["Principled BSDF"].inputs["Alpha"])
    nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    mesh.materials.append(material)
    model = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(model)
    reshaped = [(model, Vector())]
    if hinge:
        dangles = hinge if isinstance(hinge, list) else [("dangle", lambda at: True, hinge, None)]
        whole, made = mesh.copy(), {None: (model, Vector())}

        def keep(part, wanted):
            shape = bmesh.new()
            shape.from_mesh(part.data)
            shape.faces.ensure_lookup_table()
            unwanted = [f for f in shape.faces if not wanted(second[f.index], f.calc_center_median())]
            bmesh.ops.delete(shape, geom=unwanted, context="FACES_ONLY" if under_hat or over_hair else "FACES")  # A shape needs every point.
            shape.to_mesh(part.data)

        keep(model, lambda is_second, at: not is_second)
        for title, belongs, at, parent, *shaped in dangles:
            part = bpy.data.objects.new(title, whole.copy())
            bpy.context.scene.collection.objects.link(part)
            keep(part, lambda is_second, middle: is_second and belongs(middle))
            part.data.transform(Matrix.Translation(-at))
            part.parent, above = made[parent]  # Under the model, so the model stays the first mesh.
            part.location = at - above
            made[title] = part, at
            if shaped:
                reshaped.append((part, at))
    for part, at in reshaped:
        shapes = {}
        if under_hat or over_hair:
            shapes["under_hat" if under_hat else "over_hair"] = under_hat or over_hair
        if morphs and part == model:
            shapes.update(morphs)
        if shapes:
            part.shape_key_add(name="Basis")
        for title, coords in shapes.items():
            shape = part.shape_key_add(name=title)
            for i, (x, y, z) in enumerate(coords):
                shape.data[i].co = Vector((x, y, z)) - at
                if mirrored[i] != i:
                    shape.data[mirrored[i]].co = Vector((-x, y, z)) - at
    if weights:
        model.parent = rig
        groups = [body.on_side(w, "_r") for w in weights] + [None] * (len(corners) - len(points))
        for i, w in enumerate(weights):
            if mirrored[i] != i:
                groups[mirrored[i]] = body.on_side(w, "_l")
        for i, group in enumerate(groups):
            for bone, value in group.items():
                (model.vertex_groups.get(bone) or model.vertex_groups.new(name=bone)).add([i], value, "REPLACE")
        model.modifiers.new("Skeleton", "ARMATURE").object = rig
    if apart:
        title, belongs = apart
        part = model.copy()
        part.name, part.data = title, mesh.copy()
        bpy.context.scene.collection.objects.link(part)
        for owner, wanted in ((model, False), (part, True)):
            shape = bmesh.new()
            shape.from_mesh(owner.data)
            bmesh.ops.delete(shape, geom=[f for f in shape.faces if belongs([v.index for v in f.verts]) != wanted], context="FACES")
            shape.to_mesh(owner.data)
    folder = COSMETICS / name
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(folder / f"{name}.glb"), export_format="GLB", export_yup=True)
    print(f"{name}: {sum(len(f) - 2 for f in polygons)} triangles")


class Cloth:
    """Collects the points and polygons of something worn on the body. Give only the right half, and then mirror() it."""

    def __init__(self):
        self.points, self.weights, self.sway, self.bones, self.polygons, self.stuff = {}, {}, {}, {}, [], []
        self.edges = {}  # Of every kind of plate, for painting.

    def add(self, name, at, weight, sway=0.0):
        assert name not in self.points, f"two points called {name}"
        self.points[name], self.weights[name], self.sway[name] = Vector(at), body.on_side(weight, "_r"), sway

    def face(self, names, stuff, inside, inwards=False):
        """Faces away from the spot `inside`, or towards it."""
        names = names.split() if isinstance(names, str) else list(names)
        q = [self.points[n] for n in names]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if (normal.dot(sum(q, Vector()) / len(q) - Vector(inside)) < 0) != inwards:
            names.reverse()
        self.polygons.append(names)
        self.stuff.append(stuff)

    def round_off(self, around):
        """Splits the triangles at these points in four, and at the points that adds, and curves them between the normals of their corners."""
        cross = lambda f: sum(((self.points[a] - self.points[f[0]]).cross(self.points[b] - self.points[f[0]]) for a, b in zip(f[1:], f[2:])), Vector())
        around = [n for n in self.points if set(n.split("~")) & set(around)]
        normals = {n: Vector() for n in self.points}
        for f in self.polygons:
            for n in f:
                normals[n] += cross(f)
        for n, normal in normals.items():
            if self.points[n].x == 0:
                normal.x = 0
            normal.normalize()
        own = [i for i, f in enumerate(self.polygons) if len(f) == 3 and set(f) & set(around)]
        edges = {}
        for f in self.polygons:
            for a, b in zip(f, f[1:] + f[:1]):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        mine = {}
        for i in own:
            f = self.polygons[i]
            for a, b in zip(f, f[1:] + f[:1]):
                mine[frozenset((a, b))] = mine.get(frozenset((a, b)), 0) + 1
        half = {}
        for edge, count in mine.items():
            a, b = sorted(edge)
            p, q = self.points[a], self.points[b]
            middle = (p + q) / 2
            if count == edges[edge] and count > 1:  # Not where it meets a whole polygon, or there would be a gap.
                flat = lambda at, n: at - normals[n] * (at - self.points[n]).dot(normals[n])
                middle = middle.lerp((flat(middle, a) + flat(middle, b)) / 2, float(np.interp(normals[a].dot(normals[b]), (.1, .6), (.3, .9))))  # Less into a hollow, like the armpit.
            if p.x == 0 and q.x == 0:
                middle.x = 0
            half[edge] = f"{a}~{b}".replace("~~", "~") if f"{a}~{b}" not in self.points else f"{a}~{b}~"
            self.points[half[edge]], self.sway[half[edge]] = middle, 0.0
            self.weights[half[edge]] = {bone: (self.weights[a].get(bone, 0) + self.weights[b].get(bone, 0)) / 2 for bone in self.weights[a] | self.weights[b]}
        for i, f in enumerate(self.polygons):
            if i not in own:
                self.polygons[i] = [n for a, b in zip(f, f[1:] + f[:1]) for n in (a, half.get(frozenset((a, b)))) if n]
        for i in own:
            a, b, c = self.polygons[i]
            ab, bc, ca = (half[frozenset(pair)] for pair in ((a, b), (b, c), (c, a)))
            self.polygons[i] = [ab, bc, ca]
            self.polygons += [[a, ab, ca], [ab, b, bc], [ca, bc, c]]
            self.stuff += [self.stuff[i]] * 3

    def strip(self, name, joints, holder="hips"):
        """A strip of bones from the top down, that Drape swings from the hips, or from another bone. If that one is on the right,
        end the name with an r, for mirror()."""
        for k, at in enumerate(joints):
            below = joints[k + 1] if k + 1 < len(joints) else at + (at - joints[k - 1]) * .2
            self.bones[f"{name}_{k}"] = (f"{name}_{k - 1}" if k else holder, at, below)

    def clear(self, stuff, low, high, margin=.005, arms=True, over=None):
        """Moves this stuff out until the skin between these heights is this far under it, wherever it covers it.
        arms: whether to mind those too. Not for what only covers the torso, next to them.
        over: spots on other cloth, as (place, way out), to cover instead of the skin."""
        if not over:
            body.build()
        skin = list(over or [])
        for part in [] if over else [o for o in bpy.data.objects if o.type == "MESH"]:
            arm = {g.index for g in part.vertex_groups if g.name.startswith(("upper_arm", "shoulder", "elbow", "forearm", "hand"))}
            for polygon in part.data.polygons:
                if not arms and any(g.group in arm and g.weight > .4 for v in polygon.vertices for g in part.data.vertices[v].groups):
                    continue
                q = [part.data.vertices[v].co.copy() for v in polygon.vertices]
                if min(p.x for p in q) > -1e-5 and max(p.z for p in q) > low and min(p.z for p in q) < high:
                    middle = sum(q, Vector()) / len(q)
                    skin += [(at, polygon.normal.copy()) for a, b in zip(q, q[1:] + q[:1]) for at in (a.lerp(middle, .02), a.lerp(b, .5).lerp(middle, .02), a.lerp(middle, .5))] + [(middle, polygon.normal.copy())]
        own, deep = [f for f, of in zip(self.polygons, self.stuff) if of == stuff], .025
        order = {n: i for i, n in enumerate(self.points)}
        for _ in range(40):
            tree = BVHTree.FromPolygons(list(self.points.values()), [[order[n] for n in f] for f in own])
            moves = {}
            for at, way in skin:
                _, facing, index, far = tree.ray_cast(at - way * deep, way, deep + margin)
                if index is not None and facing.dot(way) > .2 and far < deep + margin - 1e-4:
                    for n in own[index]:
                        if far < moves.get(n, (9,))[0]:
                            moves[n] = far, way
            for n, (far, way) in moves.items():
                x = self.points[n].x
                self.points[n] += way * (deep + margin - far) * .6
                self.points[n].x = 0 if x == 0 else max(self.points[n].x, .001) if x > 0 else min(self.points[n].x, -.001)
            if not moves:
                return
        print(f"still {len(moves)} points too close to the skin")

    def plate(self, title, rows, held, stuff, inside, closed=False, lining=None, thick=.005, lip=.010, rims=None):
        """A stiff plate from rows of points, on one bone. closed: each row goes all the way round. lining: what its back is
        made of, for where it can be seen. rims: which rows are edges, if not the first and the last. Ends on the centre line aren't."""
        count, last = len(rows[0]), len(rows) - 1
        rims = (0, last) if rims is None else rims
        ends = [] if closed else [c for c in (0, count - 1) if any(abs(row[c].x) > 1e-5 for row in rows)]
        columns = [(c, (c + 1) % count) for c in range(count if closed else count - 1)]
        normals = [[Vector() for _ in row] for row in rows]
        for r in range(last):
            for a, b in columns:
                spots = ((r, a), (r, b), (r + 1, b), (r + 1, a))
                q = [rows[i][k] for i, k in spots]
                normal = sum((u.cross(v) for u, v in zip(q, q[1:] + q[:1])), Vector())
                middle = sum(q, Vector()) / 4
                if normal.dot(middle - inside(middle)) < 0:
                    normal = -normal
                for i, k in spots:
                    normals[i][k] += normal.normalized()
        for r, row in enumerate(rows):
            for c, at in enumerate(row):
                normal = normals[r][c]
                if at.x == 0 and c not in ends:
                    normal.x = 0
                self.add(f"{title}{r}_{c}", at, held)
                on_rim = r in rims or c in ends
                if lining is not None or on_rim:
                    self.add(f"{title}{r}_{c}_in", at - normal.normalized() * (thick if lining is not None else lip), held)
        border = [(r, a, r, b, 1 if r == 0 else last - 1, a) for r in rims for a, b in columns]
        border += [(r, c, r + 1, c, r, abs(c - 1)) for r in range(last) for c in ends]
        for r in range(last):
            for a, b in columns:
                names = [f"{title}{r}_{a}", f"{title}{r}_{b}", f"{title}{r + 1}_{b}", f"{title}{r + 1}_{a}"]
                middle = sum((self.points[n] for n in names), Vector()) / 4
                self.face(names, stuff, inside(middle))
                if lining is not None:
                    self.face([n + "_in" for n in names], lining, inside(middle), True)
        for r, a, r2, b, away, across in border:
            self.face([f"{title}{r}_{a}", f"{title}{r2}_{b}", f"{title}{r2}_{b}_in", f"{title}{r}_{a}_in"], stuff, rows[away][across])
            self.edges.setdefault(stuff, []).append((rows[r][a], rows[r2][b]))

    def mirror(self):
        other = {n: n if abs(p.x) < 1e-5 else n + "*" for n, p in self.points.items()}
        left = lambda bone: bone.replace("r_", "l_") if bone in self.bones else bone[:-2] + "_l" if bone.endswith("_r") else bone
        for n, twin in other.items():
            if twin != n:
                x, y, z = self.points[n]
                self.points[twin], self.sway[twin] = Vector((-x, y, z)), self.sway[n]
                self.weights[twin] = {left(bone): w for bone, w in self.weights[n].items()}
        self.polygons += [[other[n] for n in reversed(f)] for f in self.polygons]
        self.stuff += self.stuff
        self.bones |= {left(bone): (left(parent), *(Vector((-x, y, z)) for x, y, z in ends)) for bone, (parent, *ends) in self.bones.items() if left(bone) != bone}

    def result(self, paint, exact=False):
        """What build() needs. paint also gets what each spot is made of.
        exact: takes that from the very polygon, and not from the nearest one. For cloth with a lining right behind it."""
        order = {n: i for i, n in enumerate(self.points)}
        points, polygons = list(self.points.values()), [tuple(order[n] for n in f) for f in self.polygons]
        tree, stuff = BVHTree.FromPolygons(points, polygons), np.array(self.stuff)

        def painted(p, n, soft, _):
            def under(at, way):  # Where polygons cross, the one that faces the right way.
                return min(tree.find_nearest_range(Vector(at), .004) or [tree.find_nearest(Vector(at))], key=lambda hit: (round(1 - hit[1].dot(Vector(way)), 3) > .002, hit[3]))[2]

            return paint(p, n, stuff[_] if exact else stuff[[under(at, way) for at, way in zip(p, n)]])

        painted.by_polygon = exact
        return points, polygons, painted, [False] * len(polygons), list(self.weights.values()), None, None, None, False, list(self.sway.values()), self.bones


# --- Cosmetics -----------------------------------------------------------------------


def buzz_cut(thickness=.0075):
    """A thin shell over the skull, equally thick all over, following the head's own edges."""
    on_head = lambda *p: body.HEAD_BASE + (Vector(p) - body.HEAD_BASE) * body.HEAD_SIZE
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)]
    surface = BVHTree.FromPolygons(body.verts, skull)

    # The skull's own corners, then the hairline from the forehead round the ear to the nape.
    names = "cap0 cap1 cap2 line0 line1 line2 line3 line4 brow3 brow4 brow5 occiput0 occiput1".split()
    points = {name: body.verts[body.points[name]].copy() for name in names}
    hairline = {
        "front0": (0, .092, 1.7285), "front1": (.0510, .0695, 1.7285), "temple0": (.061, .046, 1.7285), "temple1": (.066, .0369, 1.6885),
        "burn0": (.068, .0328, 1.6705), "burn1": (.068, .0295, 1.6560), "burn2": (.068, .0160, 1.6560), "burn3": (.072, .0150, 1.6785),
        "over0": (.074, .0140, 1.6880), "over1": (.0755, -.004, 1.687), "over2": (.066, -.028, 1.6865),
        "nape0": (.0557, -.0440, 1.6340), "nape1": (.0505, -.0576, 1.6340), "nape2": (0, -.0711, 1.6340)}
    for name, at in hairline.items():
        if name != "over1":  # That one is brow3.
            near = surface.find_nearest(on_head(*at))[0]
            points[name] = Vector((0, near.y, near.z)) if at[0] == 0 else near
    faces = """
cap0 cap1 cap2
line0 line1 cap1 cap0
line1 line2 cap1
line2 line3 cap1
line3 line4 cap2 cap1
front0 front1 line1 line0
front1 temple0 temple1 over0 brow3 line2 line1
temple1 burn0 burn3 over0
burn0 burn1 burn2 burn3
brow3 over2 brow4 line3 line2
brow4 brow5 line4 line3
over2 nape0 occiput0 brow4
nape0 nape1 occiput0
brow4 occiput0 occiput1 brow5
nape1 nape2 occiput1 occiput0
"""
    order = list(points)
    polygons = [tuple(order.index(n) for n in line.split()) for line in faces.split("\n") if line]
    centre = on_head(0, 0, 1.69)
    facing = {name: [] for name in order}
    for i, f in enumerate(polygons):
        q = [points[order[v]] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if normal.dot(sum(q, Vector()) / len(q) - centre) < 0:
            polygons[i], normal = tuple(reversed(f)), -normal
        for v in f:
            facing[order[v]].append(normal.normalized())
    edge = "front0 front1 temple0 temple1 burn0 burn1 burn2 burn3 over0 brow3 over2 nape0 nape1 nape2".split()
    # Each corner moves so that every polygon round it ends up the same distance from the skin.
    out = {}
    for name in order:
        around = [list(n) for n in facing[name]] + [[-n.x, n.y, n.z] for n in facing[name] if points[name].x == 0]
        out[name] = Vector(np.linalg.lstsq(np.array(around), np.full(len(around), thickness), rcond=.15)[0])
        if points[name].x == 0:
            out[name].x = 0
    outer = [points[name] + out[name] for name in order]
    # A bent quad can fold either way. Fold it outwards, or the head shows through.
    shell = []
    for f in polygons:
        if len(f) == 4 and ((outer[f[0]] + outer[f[2]]) / 2 - centre).length < ((outer[f[1]] + outer[f[3]]) / 2 - centre).length:
            f = f[1:] + f[:1]
        shell += [(f[0], f[1], f[2]), (f[0], f[2], f[3])] if len(f) == 4 else [f]
    polygons = shell[:]
    # The hairline is a small step down into the skin.
    inner = [points[name] - out[name].normalized() * .004 for name in edge]
    for i in range(len(edge) - 1):
        a, b = order.index(edge[i]), order.index(edge[i + 1])
        # Neighbouring polygons run along a shared edge in opposite directions. That makes the strip
        # face outwards too; facing in, it would be invisible and the skin would show.
        forwards = any((a, b) in zip(f, f[1:] + f[:1]) for f in shell)
        i, k = (i, i + 1) if forwards else (i + 1, i)
        a, b = (a, b) if forwards else (b, a)
        polygons.append((b, a, len(order) + i, len(order) + k))

    def paint(p, n, soft, _):
        at = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        cell = np.floor(at * DENSITY + .5)
        grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
        tone = 1 + (n[:, 2] > .5) - (n[:, 2] < -.6) + (grain > .92)
        return np.array([rgb(c) for c in HAIR])[np.clip(tone, 0, len(HAIR) - 1)]

    return outer + inner, polygons, paint


RIM, HAT_UP = Vector((0, .012, 1.664)), Vector((0, math.sin(math.radians(7)), math.cos(math.radians(7))))  # Of the bucket, on his head.
BAND_ROOM = .0085  # How thick hair may be under the bandana.


def bare_skull():
    """His head without the ears, for measuring."""
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    verts, faces, weights = getattr(body, "HIS", (body.verts, body.faces, body.weights))  # For her, the body is another.
    return BVHTree.FromPolygons(verts, [f for f in faces if all(weights[v] == body.HEAD for v in f) and not ears & set(f)])


def room_under_hat(height, way, skull):
    """How far from the middle hair may reach: into the bucket, which is the tightest there is, and flat where the bandana goes,
    which all the others cover. height: above the bucket's rim. skull: his, from bare_skull()."""
    room = (.1335 - .0912 * max(height, 0)) * .966 - .006
    axis = RIM + HAT_UP * height
    if skin := skull.ray_cast(axis + Vector((1e-4, 0, 0)), way)[3]:
        z = (axis + way * (skin + BAND_ROOM)).z
        room = min(room, skin + BAND_ROOM + max(1.698 - z, 0) * 2.5 + max(z - 1.772, 0) * 1.5)
    return room


def squeeze(points):
    """Where thick hair goes under a hat."""
    skull, squeezed = bare_skull(), []
    for p in points:
        p = Vector(p)
        height = (p - RIM).dot(HAT_UP)
        if height > -.015:
            axis = RIM + HAT_UP * height
            out = p - axis
            room = room_under_hat(height, Vector((abs(out.x), out.y, out.z)).normalized(), skull)
            p = axis + out * min(1, room / max(out.length, 1e-6)) - HAT_UP * max(height - .160, 0)
        squeezed.append(p)
    return squeezed


def haircut(columns, rows):
    """Thick hair as one sheet, wrapped from its top edge down the outside and back up underneath.

    columns: degrees round the head, 90 at the front to -90 at the back. rows: for each, a function
    from the column's number to (how far down, thickness). How far down is a height, or degrees above
    level if it is over 2.
    """
    middle = Vector((0, -.005, 1.70))
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])

    def spot(turn, down, thick):
        round_ = Vector((math.cos(math.radians(turn)) if abs(turn) != 90 else 0, math.sin(math.radians(turn)), 0))
        if down > 2:
            start, way = middle, (round_ * math.cos(math.radians(down)) + Vector((0, 0, math.sin(math.radians(down))))).normalized()
            if down >= 90:
                way = Vector((0, 0, 1))
        else:
            start, way = Vector((0, middle.y, down)), round_
        far = skull.ray_cast(start, way)[3] or 0
        # Below the ears it hangs straight down instead of following the neck.
        if down < 1.66:
            far = max(far, .088)
        return start + way * (far + thick)

    points, grid = [], []
    for row in rows:
        line = []
        for number, turn in enumerate(columns):
            down, thick = row(number)
            if down >= 90 and line:
                line.append(line[0])
                continue
            line.append(len(points))
            points.append(spot(turn, down, thick))
        grid.append(line)
    polygons = []
    for high, low in zip(grid, grid[1:]):
        for a in range(len(columns) - 1):
            f = [high[a], high[a + 1], low[a + 1], low[a]]
            f = [v for i, v in enumerate(f) if v not in f[:i]]
            # Split so that it bulges. Dents would make it look crumpled.
            if len(f) == 4:
                q = [points[v] for v in f]
                f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - middle).length < ((q[1] + q[3]) / 2 - middle).length else f
                polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
            else:
                polygons.append(tuple(f))

    squeezed = squeeze(points)

    def paint(p, n, soft, _):
        # Locks running down from the crown, each one flat tone, with a few dark gaps between them.
        side, ahead = np.abs(p[:, 0]), p[:, 1] - middle.y
        turn = np.arctan2(ahead, side) + .05 * np.sin(p[:, 2] * 95)
        lock = np.floor(turn * .11 * DENSITY / 2)
        chance = lambda seed: np.modf(np.abs(np.sin(lock * 12.9898 + seed * 78.233) * 43758.5453))[0]
        length = np.floor((p[:, 2] + .03 * chance(3)) * DENSITY / 9)
        tone = 1 + (n[:, 2] > .45) - (n[:, 2] < -.5) + (chance(length) > .74) - (chance(length + 40) > .84)
        return dye(HAIR, tone)

    return points, polygons, paint, None, None, squeezed


def monk_cut():
    """A bald crown in a thick ring of hair, cut straight round like a bowl."""
    ends = [1.719, 1.718, 1.713, 1.690, 1.676, 1.660, 1.652]
    full = [.017, .018, .021, .029, .029, .022, .018]  # Enough at the sides to cover the tops of the ears.
    return haircut([90, 62, 36, 8, -22, -56, -90], [
        lambda i: (48, -.004), lambda i: (45, .011), lambda i: (24, full[i] + .003),
        lambda i: (ends[i], full[i]), lambda i: (ends[i] + .003, -.004)])


def shaggy_hair():
    """Medium length and wavy: parted in the middle, off the forehead but for a few loose locks, over the ears."""
    columns = [90, 78, 66, 54, 43, 31, 16, 0, -16, -34, -52, -71, -90]
    ends = [1.768, 1.733, 1.752, 1.708, 1.690, 1.612, 1.642, 1.594, 1.630, 1.586, 1.622, 1.582, 1.606]
    fringe = 5  # The first columns end on the forehead.

    def between(share, thick, wave):
        def row(i):
            end = math.degrees(math.atan2(ends[i] - 1.70, .10))
            angle = 58 + (end - 58) * share
            z = 1.70 + .10 * math.tan(math.radians(angle))
            return (angle if angle > 12 else z), (.013 if i == 0 else thick) + (wave if i % 2 else -wave)
        return row

    return haircut(columns, [
        lambda i: (90, .018), lambda i: (58, .013 if i == 0 else .028),
        between(.34, .031, .005), between(.60, .030, -.007), between(.82, .027, .007),
        lambda i: (ends[i], .013 if i < fringe else (.027 if i % 2 else .016)),
        lambda i: (ends[i] + .004, -.002 if i < fringe else .002),
        lambda i: (ends[i] + .012 if i < fringe else 1.69, -.006)])


def wolf_cut():
    """Down to the neck in two flicked-out layers, with a middle part and long bangs swept off the face."""
    columns = [90, 80, 68, 56, 45, 33, 18, 2, -16, -34, -52, -71, -90]
    upper = [1.772, 1.754, 1.716, 1.680, 1.634, 1.618, 1.634, 1.606, 1.628, 1.604, 1.626, 1.602, 1.618]
    lower = [0, 0, 0, 0, 0, 1.578, 1.556, 1.530, 1.550, 1.524, 1.546, 1.522, 1.540]
    bangs = 5  # The first columns have no lower layer.

    def between(share, thick, wave):
        def row(i):
            end = math.degrees(math.atan2(upper[i] - 1.70, .10))
            angle = 60 + (end - 60) * share
            z = 1.70 + .10 * math.tan(math.radians(angle))
            return (angle if angle > 12 else z), (.015 if i == 0 else thick) + (wave if i % 2 else -wave)
        return row

    return haircut(columns, [
        lambda i: (90, .036), lambda i: (60, .024 if i == 0 else .037),
        between(.34, .036, .004), between(.64, .032, -.005), between(.86, .029, .004),
        lambda i: (upper[i], .013 if i < 2 else (.052 if i % 2 else .032)),
        lambda i: (upper[i] + .004, -.002 if i < bangs else .016),
        lambda i: (upper[i] + .008, -.004) if i < bangs else ((upper[i] + lower[i]) / 2, .010),
        lambda i: (upper[i] + .010, -.005) if i < bangs else (lower[i], .050 if i % 2 else .026),
        lambda i: (upper[i] + .011, -.005) if i < bangs else (lower[i] + .004, .002),
        lambda i: (upper[i] + .012 if i < bangs else 1.69, -.006)])


def stubbled(p, amount, patchy=.9):
    """Hair so short that the skin shows between: amount is 0 for bare skin to 1 for all hair."""
    cell = np.floor(np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1) * DENSITY + .5)
    grain = np.modf(np.abs(np.sin(cell @ [12.9898, 78.233, 37.719]) * 43758.5453))[0]
    bare, hair = np.array(rgb(SKIN[3])), np.array(rgb(HAIR[1]))
    shades = np.array([bare + (hair - bare) * share for share in (0, .22, .42, .62, .82, 1)])
    return shades[np.clip(np.floor(amount * 5 + grain * patchy), 0, 5).astype(int)]


def shaved():
    """The default: stubble where the hair would grow, thinning out along the hairline. The edge lies almost on the skin, so there is no step."""
    points, polygons, _ = buzz_cut(.0045)
    edge = 14  # buzz_cut() puts the foot of its edge last, .004 below the skin, and the edge itself before that, in the same order but for one.
    feet, polygons = points[-edge:], [f for f in polygons if max(f) < len(points) - edge]
    points = [Vector(p) for p in points[:-edge]]
    hairline = []
    for foot in feet:
        i = min(range(len(points)), key=lambda i: (points[i] - foot).length)
        up = (points[i] - foot).normalized()
        points[i] = foot + up * .0055
        hairline.append(i)
    # One with many corners gets cut up here, from the corner that makes the best triangles. Exporting would do it another way on each side.
    def fan(f, start):
        f = f[start:] + f[:start]
        return [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)]

    normal = lambda t: (points[t[1]] - points[t[0]]).cross(points[t[2]] - points[t[0]])
    whole = lambda f: sum((normal(t) for t in fan(f, 0)), Vector())
    polygons = [t for f in polygons for t in max((fan(f, start) for start in range(len(f))), key=lambda ts: min(normal(t).dot(whole(f)) for t in ts))]
    # The skin bends between the corners, so let the stubble out wherever that would come through.
    # A bent polygon of the head folds in or out, not the same on both sides, so mind both.
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    folds = [(f[k], f[(k + 1) % len(f)], f[(k + 2) % len(f)]) for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f) for k in range(len(f))]
    skull, middle = BVHTree.FromPolygons(body.verts, folds), Vector((1e-4, -.005, 1.70))
    outermost = lambda way: .3 - (skull.ray_cast(middle + way * .3, -way)[3] or .3)
    for _ in range(40):
        for f in polygons:
            for share in [(a / 6, b / 6, (6 - a - b) / 6) for a in range(7) for b in range(7 - a)]:
                way = sum((points[v] * by for v, by in zip(f, share)), Vector()) - middle
                far = outermost(way.normalized())
                if way.length < far + .0012:
                    for v, by in zip(f, share):
                        push = way.normalized() * (far + .0012 - way.length) * by
                        points[v] += Vector((0, push.y, push.z)) if points[v].x == 0 else push
    hairline = [np.array(points[i]) for i in hairline]

    def paint(p, n, soft, _):
        at = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        far = np.full(len(p), np.inf)
        for a, b in zip(hairline, hairline[1:]):
            t = np.clip((at - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            far = np.minimum(far, np.linalg.norm(at - a - t[:, None] * (b - a), axis=1))
        return stubbled(p, .16 + .30 * np.clip(far / .022, 0, 1), .9)

    return points, polygons, paint


def warrior_cut():
    """Short and choppy on top, brushed forward into a rough fringe, over sides that fade to skin."""
    sides, under, _ = buzz_cut(.004)
    columns = [90, 79, 68, 57, 46, 34, 20, 4, -14, -32, -50, -70, -90]
    ends = [1.742, 1.766, 1.738, 1.764, 1.741, 1.757, 1.744, 1.752, 1.743, 1.750, 1.741, 1.748, 1.740]
    rough = lambda i, by: by if i % 2 else -by
    top, over, _, _, _, squeezed = haircut(columns, [
        lambda i: (90, .022), lambda i: (68 + rough(i, 4), .025 + rough(i, .006)),
        lambda i: (50 + rough(i, 3), .028 - rough(i, .006)),
        lambda i: (37, (.027 if i < 6 else .021) + rough(i, .005)),
        lambda i: (ends[i], (.022 if i < 6 else .012) - rough(i, .003)),
        lambda i: (ends[i] + .004, -.003)])

    def paint(p, n, soft, side):
        across, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # The fade: hair at the ridge of the head, skin by the ears, lower down at the back.
        bare = np.interp(ahead, [-.07, -.03, .03], [1.650, 1.676, 1.694])
        fade = stubbled(p, np.clip((z - bare) / (1.752 - bare), 0, 1) ** 1.2)
        # Short tufts, all lying forwards.
        tuft = np.floor(across * DENSITY / 3 + .7 * np.sin(ahead * 70))
        chance = lambda seed: np.modf(np.abs(np.sin(tuft * 12.9898 + seed * 78.233) * 43758.5453))[0]
        piece = np.floor((ahead - z + .04 * chance(3)) * DENSITY / 5)
        tone = 1 + (n[:, 2] > .55) - (n[:, 2] < -.4) + (chance(piece) > .72) - (chance(piece + 40) > .78)
        return np.where(side[:, None], fade, dye(HAIR, tone))

    points = [Vector(p) for p in sides] + top
    polygons = under + [tuple(v + len(sides) for v in f) for f in over]
    return points, polygons, paint, [True] * len(under) + [False] * len(over), None, [Vector(p) for p in sides] + squeezed


def suave_cut():
    """Swept up off the forehead and over to his left in long waves, above short, neat sides."""
    half, under, _ = buzz_cut(.009)
    half = [Vector(p) for p in half]
    for corner, towards, share in ((14, 4, .50), (15, 5, .22)):  # The hairline arches up at the temples.
        step = (half[towards] - half[corner]) * share
        half[corner] += step
        half[corner + len(half) - 27] += step
    base = [Vector(p) for p in half] + [Vector((-p[0], p[1], p[2])) for p in half]
    under = under + [tuple(v + len(half) for v in reversed(f)) for f in under]
    middle = Vector((0, -.005, 1.70))
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])
    across = [0, .15, .3, .5, .7, .85, 1]  # From his right to his left, for the three lines the locks run through.
    front = [(.080, .040, 1.750), (.068, .072, 1.757), (.042, .100, 1.762), (0, .107, 1.757), (-.042, .100, 1.762), (-.068, .072, 1.755), (-.080, .038, 1.742)]
    top = [(.090, -.005, 1.762), (.068, .010, 1.790), (.036, .014, 1.802), (-.012, .014, 1.802), (-.050, .010, 1.797), (-.078, .004, 1.776), (-.090, -.008, 1.744)]
    back = [(.082, -.050, 1.742), (.062, -.078, 1.730), (.036, -.092, 1.720), (-.004, -.097, 1.714), (-.040, -.092, 1.718), (-.064, -.078, 1.726), (-.082, -.050, 1.732)]
    LOCKS, STEPS = 12, [0, .05, .13, .25, .39, .54, .69, .84, 1]

    def spot(c, r, sink=False):
        ridge = .0062 * (1 if round(c * LOCKS) % 2 else -1) * min(1, r * 9) * (1 - .85 * r)
        c += .20 * math.sin(math.pi * c) * min(1, r * 1.7)  # Over to his left.
        a, b, d = (np.array([np.interp(c, across, [p[k] for p in line]) for k in range(3)]) for line in (front, top, back))
        way = (1 - r) * (1 - 2 * r) * a + 4 * r * (1 - r) * b + r * (2 * r - 1) * d - np.array(middle)
        inside = math.sin(math.pi * c)
        way[0] += .009 * inside * math.sin(r * 8.5 + c * 2)  # The waves.
        way = Vector(way).normalized()
        thick = np.interp(c, [0, .1, .25, .45, .7, .9, 1], [.012, .020, .034, .042, .038, .030, .016])
        thick *= np.interp(r, [0, .13, .32, .55, .8, 1], [.30, 1.0, 1.04, .74, .48, .20])
        return middle + way * ((skull.ray_cast(middle, way)[3] or .09) + (-.004 if sink else max(thick + ridge, .0098)))

    points, rows = [], []
    for j in range(-1, len(STEPS) + 1):
        rows.append([])
        for i in range(-1, LOCKS + 2):  # One more all round, down into the head.
            c, r = min(max(i / LOCKS, 0), 1), STEPS[min(max(j, 0), len(STEPS) - 1)]
            rows[-1].append(len(points))
            points.append(spot(c, r, i in (-1, LOCKS + 1) or j in (-1, len(STEPS))))
    polygons = []
    for high, low in zip(rows, rows[1:]):
        for i in range(LOCKS + 2):
            f = [high[i], low[i], low[i + 1], high[i + 1]]
            q = [points[v] for v in f]
            if ((q[0] + q[2]) / 2 - middle).length < ((q[1] + q[3]) / 2 - middle).length:
                f = f[1:] + f[:1]
            polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    q = [points[v] for v in polygons[len(polygons) // 2]]
    if (q[1] - q[0]).cross(q[2] - q[0]).dot(q[0] - middle) < 0:
        polygons = [tuple(reversed(f)) for f in polygons]

    marks = [(c, r) for c in np.linspace(0, 1, 113) for r in np.linspace(0, 1, 46)]
    near = KDTree(len(marks))
    for i, (c, r) in enumerate(marks):
        near.insert(spot(c, r), i)
    near.balance()

    def paint(p, n, soft, is_top):
        c, r = np.array([marks[near.find(Vector(q))[1]] for q in p]).T
        # On top, strands that follow the locks, dark between them, with a band of light where they turn over.
        lock = c * LOCKS / 2
        strand = np.floor(lock * 3)
        chance = lambda seed, of: np.modf(np.abs(np.sin(of * 12.9898 + seed * 78.233) * 43758.5453))[0]
        piece = np.floor((r + .25 * chance(3, strand)) * 3)
        deep = np.abs(np.modf(lock)[0] - .5) > .40
        shine = np.abs(r - .30 - .10 * (chance(5, strand) - .5)) < .075
        swept = 1 + ((r > .10) & (r < .62) & ~deep) + (shine & ~deep) - (deep & (r < .8)) - (chance(9, strand + piece * 31) > .88)
        # The sides are combed back, and get darker towards the edge.
        comb = np.floor((p[:, 2] + .35 * p[:, 1]) * DENSITY / 2)
        run = np.floor((p[:, 1] + .05 * chance(7, comb)) * DENSITY / 5)
        sides = 1 - (p[:, 2] < 1.672) + (chance(11, comb + run * 17) > .80) * (p[:, 2] > 1.69)
        return dye(HAIR, np.where(is_top, swept, sides))

    every = base + points
    polygons = under + [tuple(v + len(base) for v in f) for f in polygons]
    return every, polygons, paint, [False] * len(under) + [True] * (len(polygons) - len(under)), None, base + squeeze(points), None, None, False


def beard(cheeks, moustache, thick, drop=None, streaks=False):
    """A beard in columns, from the middle of the chin round the jaw to the ear.

    cheeks: the height of the top edge for each column; fewer than seven end it sooner.
    moustache: (x, top, bottom) from the middle outwards. If it reaches the third column's top, they join.
    thick: how far out it stands at the top edge, halfway, at the jaw, and on the moustache.
    drop: the points of two more rows below the jaw, for a long beard. streaks: paint it in locks.
    """
    ears = {i for name, i in body.points.items() if name.startswith("ear")}
    skull = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.weights[v] == body.HEAD for v in f) and not ears & set(f)])
    corner = lambda name: body.verts[body.points[name]]
    ahead = lambda x, z: skull.ray_cast(Vector((x, .3, z)), Vector((0, -1, 0)))[0]
    beside = lambda y, z: skull.ray_cast(Vector((.3, y, z)), Vector((-1, 0, 0)))[0]
    on_skin = [lambda z, x=x: ahead(x, z) for x in (0, .017, .036, .053)] + [lambda z, y=y: beside(y, z) for y in (.062, .037, .019)]
    jaw = [corner("chin0"), corner("chin0").lerp(corner("chin1"), .55), corner("chin1"), corner("chin1").lerp(corner("jaw1"), .5),
           corner("jaw1"), corner("jaw1").lerp(corner("jaw0"), .5), corner("jaw1").lerp(corner("jaw0"), .82)]
    neck = [corner("neck" + k) for k in "0112233"]
    points, sunk, polygons = [], [], []

    def add(at, by, down=0.0):
        """A point standing off the skin, and its partner under the skin for where the beard ends."""
        way = Vector((at.x, at.y - .01, 0)).normalized() + Vector((0, 0, -down))
        points.append(Vector((0 if at.x == 0 else at.x + way.x * by, at.y + way.y * by, at.z + way.z * by)))
        sunk.append(Vector((at.x, at.y, at.z)) - Vector((way.x, way.y, 0)) * .004)
        return len(points) - 1

    count = len(cheeks)
    grid = [[add(on_skin[i](z), thick[0]) for i, z in enumerate(cheeks)],
            [add(on_skin[i]((z + jaw[i].z) / 2), thick[1]) for i, z in enumerate(cheeks)],
            [add(jaw[i], thick[2], .6) for i in range(count)]]
    for row in drop or ():
        grid.append([add(Vector(at), 0) for at in row])
    grid.append([add(jaw[i].lerp(neck[i], .45) + Vector((0, 0, -.004)), 0) for i in range(count)])
    for i, index in enumerate(grid[-1]):
        sunk[index] = points[index] + Vector((0, 0, .010))
    strips = list(zip(grid, grid[1:]))
    top = [add(ahead(x, high), thick[3]) for x, high, _ in moustache]
    joined = moustache[-1][2] == cheeks[2]
    low = [add(ahead(x, z), thick[3]) for x, _, z in (moustache[:-1] if joined else moustache)]
    if joined:
        low.append(grid[0][2])
        polygons.append((top[-1], grid[0][3], grid[0][2]))
    middle = Vector((0, .03, 1.60))
    for high, below in strips + [(top, low)]:
        for a in range(len(high) - 1):
            f = [high[a], high[a + 1], below[a + 1], below[a]]
            q = [points[v] for v in f]
            f = f[1:] + f[:1] if ((q[0] + q[2]) / 2 - middle).length < ((q[1] + q[3]) / 2 - middle).length else f
            polygons += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
    # They all run the same way round. Turn them over if that is inwards.
    a, b, c = (points[v] for v in polygons[-1])
    if (b - a).cross(c - a).y < 0:
        polygons = [f[::-1] for f in polygons]
    # Every open edge turns in to the skin.
    sides = {e for f in polygons for e in zip(f, f[1:] + f[:1])}
    turned = {}
    for a, b in sorted(sides):
        if (b, a) in sides or points[a].x == points[b].x == 0:
            continue
        for v in (a, b):
            if v not in turned:
                turned[v] = len(points)
                points.append(sunk[v])
        polygons.append((b, a, turned[a], turned[b]))

    def paint(p, n, soft, _):
        side = np.abs(p[:, 0])
        cell = np.floor(np.stack([side, p[:, 1], p[:, 2]], 1) * DENSITY + .5)
        noise = lambda v: np.modf(np.abs(np.sin(v) * 43758.5453))[0]
        grain = noise(cell @ [12.9898, 78.233, 37.719])
        tone = 1 + (n[:, 2] > .5) - (n[:, 2] < -.6)
        if streaks:
            # Locks running down to the tip, some light and some dark.
            lock = np.floor((side + .3 * np.maximum(.06 - p[:, 1], 0)) * DENSITY / 1.5 / (.55 + .45 * np.clip((p[:, 2] - 1.46) / .1, 0, 1)) + .6 * np.sin(p[:, 2] * 110))
            chance = noise(lock * 12.9898 + np.floor((p[:, 2] + .03 * noise(lock * 3.7)) * DENSITY / 7) * 78.233)
            tone = tone + (chance > .66) - (chance < .2)
        else:
            tone = tone + (grain > .88) - (grain < .10)
        return dye(HAIR, tone)

    return points, polygons, paint


def short_beard():
    """Full but trimmed close, from the sideburns round the mouth."""
    return beard([1.590, 1.585, 1.603, 1.618, 1.630, 1.668, 1.668], [(0, 1.632, 1.609), (.018, 1.634, 1.609), (.037, 1.622, 1.603)], (.006, .009, .010, .008))


def stubble():
    """A few days' growth: painted skin, too thin to stand out."""
    cheeks = [1.590, 1.585, 1.603, 1.622, 1.636, 1.668, 1.668]
    points, polygons, _ = beard(cheeks, [(0, 1.634, 1.609), (.018, 1.636, 1.609), (.037, 1.626, 1.603)], (.0025, .0035, .003, .0025))

    def paint(p, n, soft, _):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # Thins out up the cheeks and under the jaw. Thickest on the lip and the chin.
        edge = np.interp(ahead, [.019, .037, .062, .090, .112], [1.690, 1.676, 1.638, 1.624, 1.640])
        amount = .30 * np.clip((edge - z) / .030, 0, 1)
        amount = np.where((side < .044) & (ahead > .09), .45, amount)
        amount = np.where(n[:, 2] < -.6, .2, amount)
        return stubbled(p, amount, 1.7 * np.clip(amount / .2, 0, 1))

    return points, polygons, paint


def van_dyke():
    """A moustache that turns down at the ends, over a separate pointed chin beard with a soul patch."""
    return beard([1.593, 1.580, 1.576, 1.571], [(0, 1.629, 1.610), (.018, 1.635, 1.609), (.034, 1.624, 1.603), (.045, 1.608, 1.597)], (.006, .010, .012, .010))


def long_beard():
    """Thick and grown out to a rough point over the collar, with a heavy moustache."""
    return beard([1.594, 1.590, 1.594, 1.624, 1.636, 1.668, 1.668], [(0, 1.632, 1.600), (.018, 1.636, 1.598), (.037, 1.624, 1.594)], (.010, .018, .024, .016), [
        [(0, .150, 1.520), (.022, .144, 1.518), (.045, .126, 1.522), (.062, .098, 1.530), (.073, .066, 1.544), (.079, .036, 1.566), (.083, .018, 1.582)],
        [(0, .138, 1.452), (.016, .136, 1.468), (.030, .120, 1.466), (.045, .096, 1.494), (.056, .068, 1.508), (.068, .038, 1.546), (.076, .020, 1.572)]], True)


def bandana():
    """A folded bandana tied round the head, with a knot at the back and two loose tails."""
    middle = Vector((0, -.005, 0))
    skull = bare_skull()
    turns = [90, 70, 50, 30, 10, -10, -30, -50, -70, -90]
    # Height, how far off the skin, and whether it is one of the edges tucked in against the head.
    rows = [(1.768, -.004, True), (1.768, .0035, False), (1.755, .0065, False), (1.725, .0065, False), (1.712, .0035, False), (1.712, -.004, True)]
    # Over thick hair it needs the room that squeezed hair takes up: see room_under_hat().
    points, over, polygons, tail, spots, reach = [], [], [], [], {}, {}
    direction = lambda turn: Vector((0 if abs(turn) == 90 else math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0))
    at_reach = lambda i, j, more=0: middle + Vector((0, 0, rows[i][0])) + direction(turns[j]) * (reach[i, j] + more)

    def add(at, wide=None):
        points.append(Vector(at))
        over.append(Vector(wide or at))
        return len(points) - 1

    def face(f, inside, is_tail=False):
        q = [points[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        polygons.append(tuple(f) if normal.dot(sum(q, Vector()) / len(q) - inside) > 0 else tuple(f[::-1]))
        tail.append(is_tail)

    for i, (z, by, tucked) in enumerate(rows):
        for j, turn in enumerate(turns):
            far = skull.ray_cast(middle + Vector((0, 0, z)), direction(turn))[3]
            reach[i, j] = far + by
    for _ in range(40):  # The corners of his head may not come through between two points. Hers is a little wider here and there.
        for i, j in [(i, j) for i in range(1, 4) for j in range(len(turns) - 1)]:
            for a, b in [(a / 6, b / 4) for a in range(7) for b in range(5)]:
                parts = {(i, j): (1 - a) * (1 - b), (i, j + 1): a * (1 - b), (i + 1, j): (1 - a) * b, (i + 1, j + 1): a * b}
                at = sum((at_reach(*k) * share for k, share in parts.items()), Vector())
                start = Vector((0, middle.y, at.z))
                far = skull.ray_cast(start + Vector((1e-4, 0, 0)), Vector((max(at.x, 1e-4), at.y - middle.y, 0)).normalized())[3]
                short = far + .0080 - (at - start).length
                if short > 0:
                    for k, share in parts.items():
                        reach[k] += short * share
    for i, (z, by, tucked) in enumerate(rows):
        for j in range(len(turns)):
            spots[i, j] = add(at_reach(i, j), at_reach(i, j, 0 if tucked else BAND_ROOM - .0030))
    for i in range(len(rows) - 1):
        for j in range(len(turns) - 1):
            face([spots[i, j], spots[i, j + 1], spots[i + 1, j + 1], spots[i + 1, j]], Vector((0, -.005, 1.74)) if i in (0, 4) else middle + Vector((0, 0, 1.74)))

    for j in range(len(turns) - 1):  # The inside, for when nobody wears it.
        f = [spots[0, j], spots[0, j + 1], spots[5, j + 1], spots[5, j]]
        at = sum((points[v] for v in f), Vector()) / 4
        face(f, at + Vector((at.x, at.y + .005, 0)))

    # The knot, a rounded lump.
    heart = Vector((0, -.124, 1.738))
    rings = [[add(heart + Vector((x * wide, y, z * wide))) for x, z in ((0, .021), (.018, .016), (.025, 0), (.018, -.016), (0, -.021))] for y, wide in ((.022, .8), (-.002, .95), (-.012, .55))]
    for near, back in zip(rings, rings[1:]):
        for j in range(4):
            face([near[j], near[j + 1], back[j + 1], back[j]], heart)
    face(rings[-1], heart)

    # A tail in two lengths, each hinged at its top. They overlap, so no gap opens when they bend.
    flat = lambda x, z, y: Vector((x, y, z))
    knots = Vector((.010, -.134, 1.728)), Vector((.030, -.137, 1.655))
    for outline in ([(.003, 1.730), (.017, 1.733), (.046, 1.655), (.040, 1.648), (.022, 1.648), (.015, 1.657)],
                    [(.016, 1.659), (.045, 1.657), (.066, 1.592), (.040, 1.574), (.027, 1.600)]):
        lower = outline[0][1] < 1.7
        half = .0012 if lower else .0016
        front, back = ([add(flat(x, z, -.137 + s * half)) for x, z in outline] for s in (1, -1))
        core = sum((points[v] for v in front + back), Vector()) / (len(front) * 2)
        face(front, core, True)
        face(back, core, True)
        for j in range(len(front)):
            k = (j + 1) % len(front)
            face([front[j], front[k], back[k], back[j]], core, True)

    def paint(p, n, soft, loose):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, ahead, z))
        along = np.where(np.abs(n[:, 0]) > np.abs(n[:, 1]), deep, column)
        # Flowers and dots by turns, between two dotted lines.
        step, level = np.mod(along + 4, 8) - 4, row - 223
        flower = (np.abs(step) + np.abs(level) == 1)
        dot = (step == -4) & (np.abs(level) == 1)
        border = (np.abs(level) == 3) & (np.mod(along, 2) == 0)
        band = (ahead > -.118) & (z > 1.7) & (np.abs(n[:, 2]) < .7) & ~loose
        tone = 2 + (n[:, 2] > .3) - (n[:, 2] < -.3)
        tone = np.where(band & (flower | dot | border), 4, tone)
        # The tails: the same dots, and a hem.
        pattern = loose & (np.abs(n[:, 1]) > .7) & (np.mod(column + 2 * row, 5) == 0) & (np.mod(row, 2) == 0) & (z < 1.70)
        tone = np.where(pattern, 4, tone)
        tone = np.where(~loose & (ahead < -.118) & (np.mod(column + row, 4) == 0), 1, tone)  # Creases in the knot.
        return dye(BANDANA, tone)

    mirror = lambda at, s: Vector((at.x * s, at.y, at.z))
    dangles = []
    for title, s in (("tail_r", 1), ("tail_l", -1)):
        dangles += [(title, lambda at, s=s: at.x * s > 0 and at.z > 1.6525, mirror(knots[0], s), None),
                    (title + "_end", lambda at, s=s: at.x * s > 0 and at.z <= 1.6525, mirror(knots[1], s), title)]
    return points, polygons, paint, tail, None, None, dangles, over


def threads(column, deep, row):
    """Where linen shows a short thick thread, barely darker than the cloth."""
    chance = np.modf(np.abs(np.sin(np.floor((column + deep) / 4) * 12.9898 + row * 78.233) * 43758.5453))[0]
    return (chance > .84) & (np.mod(row, 3) == 0)


def dye(codes, tone):
    return np.array([rgb(c) for c in codes])[np.clip(tone, 0, len(codes) - 1).astype(int)]


def trousers(legs, folds, paint, panels=(), waist=.992):
    """Pants bunched up round the ankles, over a pair of leather boots.

    legs and folds: the rings of the legs, from the top down, as `ring` takes them.
    panels: raised pieces on the legs, as (name, angles, rows), a row being (z, how far out, weight).
    waist: how high they reach. Below .966 there is no skin under them.
    """
    points, weights, polygons, leather = {}, {}, [], []

    def add(name, at, weight):
        assert name not in points, f"two points called {name}"
        points[name], weights[name] = Vector(at), weight

    def face(names, boot=False):
        polygons.append(names.split())
        leather.append(boot)

    # The seat is the boxers' own polygons, let out.
    seat = [f for i, f in enumerate(body.faces) if i in body.boxer_faces]
    called = {i: name for name, i in body.points.items()}
    around = {}
    for f in seat:
        q = [body.verts[v] for v in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        for v in f:
            around.setdefault(v, []).append(normal)
    flip = 1 if sum((n for n in around[body.points["side1"]]), Vector()).x > 0 else -1
    for v, normals in around.items():
        name, at = called[v], body.verts[v].copy()
        out = flip * sum(normals, Vector()).normalized()
        if name.startswith("hem"):
            continue
        at += out * (.012 if at.z > .95 else .020)
        if body.verts[v].x == 0:
            at.x = 0
        elif at.x < .006:
            at.x = .006
        add(name, at, body.weights[v])
    for f in seat:
        names = [called[v] for v in f]
        polygons.append(names if flip > 0 else names[::-1])
        leather.append(False)
    # The waistband: straight up from there, then in to the skin.
    top = "band0 band1 side0 side1 side2 side3 side4".split()
    for i, name in enumerate(top):
        x, y, _ = points[name]
        add(f"waist{i}", (x * .985, y * .985 - .001, waist), {"hips": .72, "spine": .28})
        add(f"rim{i}", (x * .86, y * .84, waist - .002), {"hips": .72, "spine": .28})
    for i in range(6):
        face(f"{top[i]} {top[i + 1]} waist{i + 1} waist{i}")
        face(f"waist{i} waist{i + 1} rim{i + 1} rim{i}")

    # The legs hang in rings, lettered like the body's: a inner front, b outer front, c outside,
    # d outer back, e inner back, f inside, g between inside and front.
    turns = dict(zip("abcdefg", (112, 62, 5, -52, -118, 180, 146)))

    def ring(name, z, centre, wide, deep, weight, sag=0.0, towards=0, uneven=()):
        """sag lowers the side at the angle `towards`. uneven moves single corners out."""
        for letter, angle in turns.items():
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            more = 1 + dict(uneven).get(letter, 0)
            x = max(centre[0] + c * wide * more, .006)
            add(name + letter, (x, centre[1] + s * deep * more, z - sag * math.cos(math.radians(angle - towards))), weight(letter) if callable(weight) else weight)

    for name, *spec in legs:
        ring(name, *spec)
    for i, (z, wide, deep, sag, towards, uneven) in enumerate(folds):
        ring(f"fold{i}", z, (.166, -.050 + .002 * i), wide, deep, body.SHIN, sag, towards, uneven)
    ring("cuff", .124, (.168, -.046), .052, .058, body.SHIN)
    rows = [spec[0] for spec in legs] + [f"fold{i}" for i in range(len(folds))] + ["cuff"]
    for high, low in zip(rows, rows[1:]):
        for a, b in zip("abcdefg", "bcdefga"):
            face(f"{high}{a} {high}{b} {low}{b} {low}{a}")

    cloth = BVHTree.FromPolygons(list(points.values()), [[list(points).index(n) for n in f] for f in polygons])
    panel_middle = {}
    for name, angles, lines in panels:
        for i, (z, by, weight) in enumerate(lines):
            axis = Vector((*leg_middle(legs, z), z))
            for j, angle in enumerate(angles):
                way = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
                near = axis + way * cloth.ray_cast(axis, way)[3]
                add(f"{name}_{i}_{j}", near + way * by, weight)
                if i in (0, len(lines) - 1) or j in (0, len(angles) - 1):
                    add(f"{name}_{i}_{j}_in", near - way * .006, weight)
        grid = [[f"{name}_{i}_{j}" for j in range(len(angles))] for i in range(len(lines))]
        panel_middle[name] = sum((points[n] for line in grid for n in line), Vector()) / (len(lines) * len(angles))
        panel_middle[name] = panel_middle[name].lerp(Vector((*leg_middle(legs, panel_middle[name].z), panel_middle[name].z)), .3)
        for high, low in zip(grid, grid[1:]):
            for j in range(len(angles) - 1):
                face(f"{high[j]} {high[j + 1]} {low[j + 1]} {low[j]}")
        border = grid[0] + [line[-1] for line in grid[1:]] + grid[-1][-2::-1] + [line[0] for line in grid[-2:0:-1]]
        for one, two in zip(border, border[1:] + border[:1]):
            face(f"{one} {two} {two}_in {one}_in")

    # The boots: a sole, and an upper that rises from the toe to the ankle. Both go round from the
    # inside of the toe, by the outside and the heel, back along the inside.
    sole = ((.146, .206), (.186, .220), (.232, .208), (.264, .160), (.252, .060), (.243, -.040), (.222, -.118), (.178, -.134), (.134, -.118), (.112, -.040), (.120, .070), (.128, .160))
    middle = Vector((.182, .040))
    upper = (.052, .050, .052, .054, .070, .075, .078, .080, .078, .075, .070, .054)
    for i, at in enumerate(sole):
        inwards = (middle - Vector(at)).normalized()
        for name, z, inset in (("ground", 0, .003), ("welt", .024, 0), ("vamp", .025, .008), ("top", upper[i], .012)):
            if name == "ground" and i in (4, 5, 9, 10):
                z = .008  # The arch, in front of the heel.
            x, y = Vector(at) + inwards * inset
            add(f"{name}{i}", (x, y, z), body.FOOT)
    shaft = {4: (.216, .030), 5: (.224, -.040), 6: (.208, -.092), 7: (.176, -.108), 8: (.146, -.092), 9: (.124, -.040), 10: (.142, .030)}
    for i, (x, y) in shaft.items():
        add(f"ankle{i}", (x, y, .100 if i in (4, 10) else .110), body.FOOT)
        add(f"shaft{i}", (x + (.172 - x) * .12, min(y, .012), .170), body.FOOT)
    add("tongue0", (.150, .082, .076), body.FOOT)
    add("tongue1", (.208, .080, .076), body.FOOT)
    for i in range(12):
        k = (i + 1) % 12
        face(f"ground{i} ground{k} welt{k} welt{i}", True)
        face(f"welt{i} welt{k} vamp{k} vamp{i}", True)
        face(f"vamp{i} vamp{k} top{k} top{i}", True)
    face(" ".join(f"ground{i}" for i in range(12)), True)
    for line in """
top0 top1 top2 top3 tongue1 tongue0 top11
top3 top4 tongue1
top11 tongue0 top10
tongue0 tongue1 ankle4 ankle10
top4 ankle4 tongue1
top10 tongue0 ankle10
ankle4 shaft4 shaft10 ankle10
shaft4 shaft5 shaft6 shaft7 shaft8 shaft9 shaft10
""".strip().splitlines():
        face(line, True)
    for i, k in zip(range(4, 10), range(5, 11)):
        face(f"top{i} top{k} ankle{k} ankle{i}", True)
        face(f"ankle{i} ankle{k} shaft{k} shaft{i}", True)

    # Turn every polygon outwards: away from the leg, or the foot, inside it.
    order = list(points)
    result = []
    for names, boot in zip(polygons, leather):
        q = [points[n] for n in names]
        at = sum(q, Vector()) / len(q)
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        if boot:
            inside = Vector((.180, min(max(at.y, -.05), .14), .04 if at.z < .09 else at.z - .01))
            if names[0].startswith("welt"):
                inside = at - Vector((0, 0, 1))
        elif names[0].split("_")[0] in panel_middle:
            inside = panel_middle[names[0].split("_")[0]]
        elif names[0] in top or names[0].startswith("waist"):
            inside = Vector((0, 0, .96))
        else:
            inside = None  # The seat already does, and the leg's rings run round it the right way.
        if inside is not None and normal.dot(at - inside) < 0:
            names = names[::-1]
        result.append(tuple(order.index(n) for n in names))

    return [points[n] for n in order], result, paint, leather, [weights[n] for n in order]


def leg_middle(legs, z):
    """Where the middle of a leg is at a height, sideways and forwards."""
    rings = sorted((spec[1], spec[2]) for spec in legs)
    return [float(np.interp(z, [r[0] for r in rings], [r[1][k] for r in rings])) for k in (0, 1)]


KNEE_WEIGHTS = lambda k: body.KNEECAP if k in "ab" else body.KNEE_CREASE if k in "de" else body.KNEE_CORNER


def high_waist(cloth, wool, strap, buckle=None, middle=1.012, half=.016, top=1.040, out=.007, thick=.006, loops=(28, 80, 140, -28, -80, -140)):
    """Trousers go on up from the hips to a belt round the waist, with loops over it if it has a buckle, so that they look finished
    without a top. Close to him, to fit under the tops that have belts of their own. Call it after mirror()."""
    ROUND = 36
    for r, z in enumerate((.955, .985, 1.015, top, top - .002)):
        for k in range(ROUND):
            cloth.add(f"waist{r}_{k}", waist(k * 360 / ROUND, z, .013 if r == 0 else out if r < 4 else -.004), waist_weight(z))
    for r in range(4):
        for k in range(ROUND):
            j = (k + 1) % ROUND
            cloth.face(f"waist{r}_{k} waist{r}_{j} waist{r + 1}_{j} waist{r + 1}_{k}", wool, (0, 0, 0 if r == 3 else cloth.points[f"waist{r}_{k}"].z))
    place = lambda turn, up, away: waist(turn, middle + up, out + away)
    belt(cloth, "belt", strap, place, lambda at: waist_weight(at.z), half, thick, ROUND)
    if buckle is None:
        return
    north_buckle(cloth, "buckle", buckle, place(0, 0, .002), (0, 1, 0), (0, 0, 1), .025, .023, waist_weight(middle))
    for turn in loops:
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        ribbon(cloth, f"loop{turn}", wool, [(place(turn, up, lift), Vector((way.y, -way.x, 0)) * .007, way) for up, lift in ((-half - .008, .002), (-half - .001, thick + .003), (half + .001, thick + .003), (half + .008, .002))], waist_weight(middle), .005)


def buckle_tone(n):
    return 1 + (n[:, 2] > -.2) + (n[:, 2] > .5) - (n[:, 2] < -.6)


def with_waist(made, add, colours):
    """Puts more on trousers that are made of plain points and polygons. add: adds it to a Cloth, with stuff from 1 and up, and 0 for more
    of the trousers. colours: (places, ways they face, stuff, edges) -> what to paint the rest."""
    points, polygons, paint, boots, weights = made
    cloth = Cloth()
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, weight)
    for f, boot in zip(polygons, boots):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(-1 if boot else 0)
    cloth.mirror()
    add(cloth)
    stuff = np.array(cloth.stuff)

    def painted(p, n, soft, polygon):
        own = stuff[polygon]
        result = paint(p, n, soft, own == -1)
        return np.where((own > 0)[:, None], colours(p, n, own, cloth.edges), result)

    painted.by_polygon = True
    result = list(cloth.result(lambda p, n, own: None))
    result[2] = painted
    return tuple(result)


def linen_pants():
    """Loose linen pants, bunched up round the ankles."""
    legs = [("hem", .765, (.116, .000), .112, .124, body.THIGH),
            ("thigh", .640, (.128, -.002), .098, .112, body.THIGH),
            ("over", .556, (.139, .002), .086, .100, body.THIGH),
            ("knee", .508, (.144, .006), .083, .096, KNEE_WEIGHTS),
            ("under", .458, (.147, -.006), .084, .096, body.SHIN),
            ("calf", .345, (.155, -.036), .090, .100, body.SHIN)]
    # The bunch: three folds of cloth sagging onto each other, each hanging lowest on another side.
    folds = [(.262, .086, .098, .006, 90, ()), (.216, .102, .114, .020, 60, (("d", -.06), ("a", .05))), (.200, .087, .097, .018, 60, ()),
             (.172, .103, .114, .018, 230, (("b", -.05), ("e", .05))), (.158, .088, .098, .014, 230, ()),
             (.130, .101, .114, .010, 20, (("g", .05), ("d", .04))), (.112, .090, .100, .006, 90, ())]

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        line = lambda a, b, u, v, width: np.abs((u - a[0]) * (b[1] - a[1]) - (v - a[1]) * (b[0] - a[0])) / math.dist(a, b) < width / 2
        within = lambda v, low, high: (v > low) & (v < high)

        # Linen: loose folds hanging from the crotch and the knee, and deep ones in the bunch.
        light = (n[:, 2] > .2) & (z < .24) & (np.mod(column - deep, 9) > 2)  # Gathers running down the folds.
        dark = (n[:, 2] < -.25) & (z < .27)
        crease = lambda a, b, where: where & line(a, b, side, z, .012) & within(side, min(a[0], b[0]), max(a[0], b[0]))
        for a, b in (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.150, .640), (.200, .610)), ((.085, .492), (.150, .470)), ((.120, .440), (.185, .412)), ((.105, .330), (.175, .300))):
            dark |= crease(a, b, front)
        for a, b in (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452)), ((.115, .330), (.200, .300))):
            dark |= crease(a, b, back)
        dark |= outside & (deep == 0) & within(z, .30, .955)  # The side seam.
        dark |= (column == 0) & within(z, .84, .955)
        tone = 4 - threads(column, deep, row)
        tone = np.where(light, 5, np.where(dark, 2, tone))
        # The waistband, gathered, with a drawstring.
        band = (z > .958) & (z < .991)
        tone = np.where(band, 4 - 2 * (np.mod(column + deep, 4) == 0), tone)
        tone = np.where((row == 123) & (np.abs(n[:, 2]) < .8), 1, tone)
        string = front & ((column == 2) & within(z, .905, .975) | (column == 1) & within(z, .965, .980) | (column == 3) & within(z, .900, .915))
        tone = np.where(string, 5, tone)
        tone = np.where((z > .9905) | (n[:, 2] > .9) & (z > .985), 1, tone)

        # Leather: a dark sole and heel, a pale welt stitch, a toe cap, laces.
        shine = (n[:, 2] > .45) & within(forward, .12, .20)
        hide = 2 + shine * 1 + ((soft[:, 2] > .5) & (z > .03)) * 1 - (soft[:, 2] < -.4)
        cap = np.floor((forward - .135) * DENSITY + .5) == 0
        hide = np.where(cap & (z > .026), 1, hide)
        hide = np.where((np.floor((forward + .062) * DENSITY + .5) == 0) & within(z, .026, .085), 1, hide)
        laces = within(side, .152, .206) & within(forward, .030, .100) & (n[:, 2] > .3)
        hide = np.where(laces, 1, hide)
        hide = np.where(laces & (np.mod(deep, 3) == 0), 4, hide)
        hide = np.where(z < .0245, 0, hide)
        hide = np.where((row == 3) & (np.mod(column + deep, 2) == 0) & (np.abs(n[:, 2]) < .7), 3, hide)
        return np.where(boot[:, None], dye(LEATHER, hide), dye(LINEN, tone))

    return trousers(legs, folds, paint)


def cargo_pants():
    """Sturdy cargo pants: a webbing belt, a flapped pocket on each thigh, and padded knees."""
    legs = [("hem", .765, (.116, .000), .108, .122, body.THIGH),
            ("thigh", .640, (.128, -.002), .099, .112, body.THIGH),
            ("over", .556, (.139, .002), .089, .101, body.THIGH),
            ("knee", .508, (.144, .006), .085, .097, KNEE_WEIGHTS),
            ("under", .458, (.147, -.006), .084, .095, body.SHIN),
            ("calf", .345, (.155, -.036), .086, .097, body.SHIN)]
    folds = [(.240, .080, .092, .004, 90, ()), (.196, .088, .100, .012, 60, (("d", -.05), ("a", .04))), (.180, .082, .092, .010, 60, ()),
             (.118, .091, .104, .006, 20, ()), (.103, .083, .094, .004, 90, ())]
    pocket = (52, 5, -34)
    panels = [("pocket", pocket, [(.752, .013, body.THIGH), (.612, .016, body.THIGH)]),
              ("flap", (55, 5, -37), [(.768, .016, body.THIGH), (.724, .023, body.THIGH)]),
              ("pad", (118, 88, 55), [(.572, .009, body.THIGH), (.508, .013, body.KNEECAP), (.440, .009, body.SHIN)])]

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        within = lambda v, low, high: (v > low) & (v < high)
        near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
        line = lambda where, *ends, width=.0055: where & (near(*ends) < width)
        middle = [np.interp(z, sorted(leg[1] for leg in legs), [leg[2][k] for leg in sorted(legs, key=lambda leg: leg[1])]) for k in (0, 1)]
        angle = np.degrees(np.arctan2(forward - middle[1], side - middle[0]))

        light = (n[:, 2] > .2) & (z < .22)
        dark = (n[:, 2] < -.25) & (z < .25)
        # Creases at the crotch, behind the knee and down the shin.
        for ends in (((.030, .850), (.105, .812)), ((.045, .800), (.095, .752)), ((.100, .410), (.165, .385)), ((.125, .320), (.190, .296))):
            dark |= line(front, *ends)
        for ends in (((.030, .815), (.120, .775)), ((.085, .528), (.190, .512)), ((.095, .484), (.180, .464)), ((.120, .320), (.200, .296))):
            dark |= line(back, *ends)
        # Seams: the fly, down the outside, slanted hip pockets, the seat, and round the leg either side of the knee.
        dark |= outside & (deep == 0) & within(z, .24, .950)
        dark |= (column == 0) & within(z, .84, .950) | front & (column == 4) & within(z, .872, .950) | line(front, (.031, .872), (.004, .852), width=.004)
        dark |= line(~back, (.105, .950), (.165, .868), width=.004) | line(back, (0, .895), (.150, .930), width=.004)
        dark |= ((row == 75) | (row == 54)) & (z < .7)
        tone = np.where(light, 5, np.where(dark, 2, 4))

        # The thigh pocket: a stitched flap in shade underneath, and a pleat down the middle.
        pocket = within(angle, -38, 56) & within(z, .608, .772)
        tone = np.where(pocket & (row <= 92), 4, tone)
        tone = np.where(pocket & (np.abs(angle - 5) < 3.2) & (z < .724), 2, tone)
        tone = np.where(pocket & within(z, .704, .7235), 2, tone)
        tone = np.where(pocket & (z > .7235), 5, tone)
        tone = np.where(pocket & (row == 94), 3, tone)
        tone = np.where(pocket & (np.abs(n[:, 2]) > .7), 2, tone)
        # The knee pad: quilted in level ribs, inside a plain edge.
        pad = within(angle, 53, 120) & within(z, .438, .574) & (n[:, 1] > .2)
        tone = np.where(pad, 3 - (np.mod(row, 3) == 0), tone)
        tone = np.where(pad & ((row >= 72) | (row <= 57)), 3, tone)

        # The belt: dark webbing with a steel buckle, held by loops.
        belt = within(z, .951, .991)
        tone = np.where(belt, 1 - (np.abs(row - 124.5) > 1.6), tone)
        tone = np.where(belt & (np.isin(column, (9, 10)) & (front | back) | outside & (np.abs(deep) < 1.5)), 3, tone)
        tone = np.where((z > .9905) | (n[:, 2] > .9) & (z > .985), 0, tone)
        cloth = dye(CARGO, tone)
        buckle = belt & front & (column <= 4)
        cloth = np.where(buckle[:, None], dye(IRON, 2 + (row == 126) - (column == 2) - (row <= 122)), cloth)

        # Boots: a dark sole, a toe cap and laces.
        hide = 1 + (n[:, 2] > .45) * 1 + ((soft[:, 2] > .5) & (z > .03)) * 1 - (soft[:, 2] < -.4)
        hide = np.where((np.floor((forward - .135) * DENSITY + .5) == 0) & (z > .026), 0, hide)
        laces = within(side, .152, .206) & within(forward, .030, .100) & (n[:, 2] > .3)
        hide = np.where(laces, np.where(np.mod(deep, 3) == 0, 3, 0), hide)
        hide = np.where(z < .0245, 0, hide)
        return np.where(boot[:, None], dye(LEATHER, hide), cloth)

    return trousers(legs, folds, paint, panels)


def denim(p, n, middle, waist, hips, foot, shoe, sole):
    """Paints jeans with a belt, and high-top sneakers. For both bodies.

    middle: where the middle of the leg is at each height. waist: the bottom and top of the waistband.
    hips: how much broader than hers, how far out the side seam is, where the seat turns the corner to the side, as height, sideways and forwards, if its pockets reach that far, and the middle and half the width of the pockets behind.
    foot: the heel, the toe, where the laces run, how wide, and the height of the sole.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
    across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
    front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
    within = lambda v, low, high: (v > low) & (v < high)
    near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
    line = lambda where, *ends, width=.0050: where & (near(*ends) < width)
    chance = lambda *seeds: np.modf(np.abs(np.sin(sum(v * by for v, by in zip(seeds, (12.9898, 78.233)))) * 43758.5453))[0]
    core = middle(z)
    broad, seam, corner, pockets, half = hips
    aside = np.hypot(seam - side, forward)  # How far from the side seam, going round.
    behind, seated = side, back
    if corner:  # How far from the centre line behind, along the cloth.
        x, y = (np.interp(z, [at[0] for at in corner], [at[k] for at in corner]) for k in (1, 2))
        behind, seated = np.where(side > x, x + np.hypot(side - x, forward - y), side), (forward < -.02) & (n[:, 1] < -.2)
    # Denim: worn pale down the front of the thighs, on the knees and the seat, with a few loose threads.
    worn = np.hypot((side - core) / (.050 * broad), (z - .680) / .150)
    worn = np.where(front, np.minimum(worn, np.hypot((side - core) / (.055 * broad), (z - .480) / .070)), np.where(back, np.hypot((side - .080) / .060, (z - .850) / .080), 9))
    tone = 3 + (worn + .35 * chance(column, row) < 1.0)
    tone = tone - (chance(column + deep, np.floor(row / 4)) > .98)
    # Creases: whiskers at the hips, a few behind the knee, and the folds where it rests on the shoe.
    dark = line(front, (.030, .862), (.100 * broad, .832)) | line(front, (.040, .828), (.095 * broad, .790)) | line(back, (.035, .752), (.110 * broad, .730))
    for high, slant in ((.520, -.018), (.470, .020)):
        dark |= back & (np.abs(z - high - slant * (side - core) / .06) < .0045) & (np.abs(side - core) < .055)
    tone = tone - dark + ((n[:, 2] > .2) & (z < .26)) - (n[:, 2] < -.22) * (z < .26)
    # Seams with stitches: down the outside, the fly, the pockets in front and the yoke and pockets behind.
    dashed = np.mod(row, 3) > 0
    tone = np.where(outside & (deep == 0) & (z < waist[0]), 1, tone)
    tone = np.where((column == 0) & within(z, .82, waist[0]) & (front | back), 1, tone)
    stitch = front & (column == 4) & within(z, .880, waist[0]) & dashed | line(front, (.031, .880), (.004, .860), width=.004)
    scoop = np.hypot(aside / (.097 * broad), (z - waist[0]) / .062)
    hip = (forward > .004) & within(z, .8, waist[0]) & (np.abs(n[:, 2]) < .8)
    tone = np.where(hip & (scoop < .93), 2, tone)
    stitch |= hip & within(scoop, .93, 1.05)
    yoke = np.interp(aside, (0, seam * 1.25), (.918, .892))
    tone = np.where((forward < -.004) & (np.abs(z - yoke) < .0042), 1, tone)
    # The pockets behind are big, with a pointed flap that buttons down, all sewn in the colour of the denim.
    off = np.abs(behind - pockets)
    low, flap = .760 + off * .0178 / half, .838 + off * .0278 / half
    pocket = seated & (off < half) & within(z, low, .888)
    tone = np.where(pocket, 3 + (np.hypot(off / (half * .70), (z - .806) / .030) + .3 * chance(column, row) < 1), tone)
    tone = np.where(pocket & (z > flap), 4, tone)
    tone = np.where(pocket & (np.abs(z - flap + .004) < .0055), 2, tone)
    tone = np.where(pocket & ((off > half - .0075) | (z < low + .008) | (z > .881)), 2, tone)
    tone = np.where(stitch, 6, tone)
    tone = np.where(pocket & (off < .0042 * (1.35 if corner else 1)) & (np.abs(z - .857) < .0042), 11, tone)
    # The waistband, with a belt through its loops.
    band = within(z, waist[0], waist[1])
    belt = band & within(z, waist[0] + .007, waist[1] - .007)
    tone = np.where(band, 2, tone)
    tone = np.where(belt, 8 + (np.abs(z - sum(waist) / 2) < .005), tone)
    loop = np.isin(column - np.round(9 * (broad - 1)), (9, 10)) & (front | back) | outside & (np.abs(deep) < 1.5) | back & (column == 0)
    tone = np.where(band & loop, 4, tone)
    buckle = band & front & (column <= 3)
    tone = np.where(buckle, np.where((column == 3) | ~belt, 11, np.where(column == 0, 10, 7)), tone)
    tone = np.where((n[:, 2] > .8) & (z > waist[1] - .006), 1, tone)

    # The sneakers: white, with coloured leather round the toe and the heel, along the laces and up the ankle.
    heel, toe, laced, wide, thick = foot
    t = (forward - heel) / (toe - heel)
    top = n[:, 2] > .45
    white = 13 + top - (n[:, 2] < -.2)
    colour = 16 + top - (n[:, 2] < -.2)
    tip = (t > .84) & ~top | (t > .955)
    shoe_tone = np.where(tip | (t < .24 + .10 * (z > .060)) | (z > .088), colour, white)
    shoe_tone = np.where(top & within(t, .80, .92) & (np.mod(column, 2) == 0) & (np.mod(deep, 2) == 0) & (np.abs(side - laced) < wide), 12, shoe_tone)  # Holes over the toes.
    lane = np.abs(side - laced)
    shoe_tone = np.where(within(t, .40, .76) & (n[:, 2] > .25) & (lane < wide * 1.45), colour, shoe_tone)
    shoe_tone = np.where(within(t, .44, .74) & (n[:, 2] > .25) & (lane < wide * .8), np.where(np.mod(deep, 3) == 0, 14, 15), shoe_tone)
    shoe_tone = np.where(~top & within(t, .24, .84) & (np.abs(z - thick - .012 - .030 * np.abs(t - .54)) < .004), 12, shoe_tone)  # A seam along the side.
    sole_tone = np.where((z < .0085) | (n[:, 2] < -.7), 20, 19 - (np.abs(z - thick + .004) < .004))
    return dye(JEANS, np.select([sole, shoe], [sole_tone, shoe_tone], np.clip(tone, 0, 11)))


def baggy_jeans():
    """Jeans that fit at the waist and get wider all the way down, where they rest on a pair of high-top sneakers."""
    legs = [("hem", .765, (.116, .000), .106, .120, body.THIGH),
            ("thigh", .640, (.128, -.002), .106, .118, body.THIGH),
            ("over", .556, (.139, .000), .106, .117, body.THIGH),
            ("knee", .508, (.144, .002), .107, .118, KNEE_WEIGHTS),
            ("under", .458, (.147, -.010), .110, .120, body.SHIN),
            ("calf", .345, (.155, -.032), .114, .126, body.SHIN)]
    folds = [(.205, .119, .132, .012, 50, ()), (.162, .124, .139, .024, 110, (("d", -.04),)), (.142, .117, .131, .024, 100, ()),
             (.108, .126, .143, .020, -40, (("a", .03),)), (.090, .121, .137, .022, -60, ()), (.050, .128, .148, .040, -90, ())]

    def paint(p, n, soft, boot):
        boot = np.array(boot, dtype=bool)
        middle = lambda z: np.interp(z, [leg[1] for leg in legs][::-1], [leg[2][0] for leg in legs][::-1])
        return denim(p, n, middle, (.936, .976), (1.25, .186, ((.765, .181, -.095), (.828, .151, -.107), (.888, .108, -.145)), .130, .071), (-.134, .220, .180, .028, .030), boot, boot & (p[:, 2] < .0300))

    return trousers(legs, folds, paint, waist=.976)


def compression_shirt():
    """A tight, short-sleeved shirt: the body's own polygons, let out a little, so it moves just like the skin."""
    called = {i: name for name, i in body.points.items()}
    parts = ("base", "clav", "trap", "blade", "sternum", "pec", "under", "rib", "waist", "navel", "band", "side", "arm0", "arm1", "arm2", "arm3")
    skin = [f for i, f in enumerate(body.faces) if i not in body.boxer_faces and all(called[v].startswith(parts) for v in f)]
    corner = lambda f: [body.verts[v] for v in f]
    facing = lambda q: sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
    flip = 1 if facing(corner(next(f for f in skin if body.points["waist3"] in f))).x > 0 else -1
    around = {}
    for f in skin:
        for v in f:
            around.setdefault(v, []).append(flip * facing(corner(f)))
    # Each corner moves so that every polygon round it ends up the same distance from the skin, less at the bottom so that it tucks into pants.
    order, points, weights = list(around), [], []
    for v in order:
        at, normals = body.verts[v], [list(n) for n in around[v]]
        if at.x == 0:
            normals += [[-x, y, z] for x, y, z in normals]
        out = Vector(np.linalg.lstsq(np.array(normals), np.full(len(normals), .009 if at.z > 1.04 else .004), rcond=.3)[0])
        points.append(Vector((0 if at.x == 0 else at.x + out.x, at.y + out.y, at.z + out.z)))
        weights.append(body.weights[v])
    # The sleeves end most of the way from the armpit to the next ring.
    for letter in "pqrstv":
        low, high = order.index(body.points["arm3" + letter]), order.index(body.points["arm2" + letter])
        t = .72
        points[low] = points[high].lerp(points[low], t)
        weights[low] = {bone: w for bone in {**weights[low], **weights[high]} if (w := weights[high].get(bone, 0) * (1 - t) + weights[low].get(bone, 0) * t) > .001}
    # Bent polygons fold outwards, whichever way the skin's fold, or it would poke through.
    def fold(f):
        """The triangles that take up the most room."""
        if len(f) < 3:
            return 0, []
        options = []
        for i in range(1, len(f) - 1):
            (one, left), (two, right) = fold(f[:i + 1]), fold(f[i:])
            a, b, c = points[f[0]], points[f[i]], points[f[-1]]
            options.append((one + two + a.cross(b).dot(c), left + right + [(f[0], f[i], f[-1])]))
        return max(options)

    polygons = [triangle for f in skin for triangle in fold(tuple(order.index(v) for v in (f if flip > 0 else f[::-1])))[1]]
    # Every open edge turns in to the skin.
    sides = {e for f in polygons for e in zip(f, f[1:] + f[:1])}
    turned = {}
    for a, b in sorted(sides):
        if (b, a) in sides or points[a].x == points[b].x == 0:
            continue
        for v in (a, b):
            if v not in turned:
                turned[v] = len(points)
                away = sum((Vector(n) for n in around[order[v]]), Vector()).normalized()
                at = points[v] - away * .014
                points.append(Vector((0 if points[v].x == 0 else at.x, at.y, at.z)))
                weights.append(weights[v])
        polygons.append((b, a, turned[a], turned[b]))
    elbow, shoulder = Vector((.316, -.030, 1.166)), Vector((.236, -.022, 1.408))

    def paint(p, n, soft, _):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        # The muscles underneath show through: the skin's own light and dark, a step up or down.
        ramp = np.array([rgb(c) for c in SKIN])
        ramp = np.concatenate([ramp, ramp * .78 + BLOOD * .22])
        under = paint_skin(p, n, soft, np.zeros(len(p), bool)).astype(float)
        tone = np.argmin(np.linalg.norm(under[:, None] - ramp[None], axis=2), axis=1) % len(SKIN)
        deep = np.floor(forward * DENSITY + .5)
        tone = np.where((np.hypot(side, z - 1.066) < .02) & (n[:, 1] > .3), 3, tone)  # But no navel.
        down = ((np.stack([side, forward, z], 1) - shoulder) @ (elbow - shoulder)) / (elbow - shoulder).length_squared
        tone = np.where((side < .2) & (np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.28), 1, tone)  # The side seam.
        tone = np.where((side > .215) & (down > .47) & (down < .50), 1, tone)
        tone = np.where((side < .075) & (z > 1.455) & (np.hypot(side / 1.05, (forward + .012) * .95) < .083), 1, tone)  # The collar.
        return dye(COMPRESSION, tone)

    return points, polygons, paint, None, weights


def loose_shirt(neck, sleeves, hang, folds, laced=False):
    """A shirt that hangs from the shoulders.

    neck: from the front round to the back of the neck, as (spot, weight). sleeves: rings, as `ring` takes them, the first two arm2 and one further down.
    hang: the body, as (name, height, how wide, how far to the front and the back, weights), from "ribs" to "hem". folds: how far the corners of one move out.
    laced: closes a V-neck with string. Returns the points, the polygons, which of those are string, and the weights.
    """
    points, weights, polygons, string = {}, {}, [], []

    def add(name, at, weight):
        assert name not in points, f"two points called {name}"
        points[name], weights[name] = Vector(at), weight

    def face(names, is_string=False):
        polygons.append(names.split())
        string.append(is_string)

    # Points are given on the skin, then let out from it.
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        if normal.dot(near - inside(near)) < 0:
            normal = -normal
        near = near + normal * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    # The V and the collar, from the bottom of the V round to the back of the neck. Each point has
    # a partner under the skin, so the edge has thickness and no gap opens when he moves his head.
    chest = {"chest": 1}
    for i, (at, weight) in enumerate(neck):
        add(f"neck{i}", off_skin(*at, .014), weight)
        add(f"lining{i}", off_skin(*at, -.008 if i < 2 else -.030), weight)
    for i in range(len(neck) - 1):
        face(f"neck{i} neck{i + 1} lining{i + 1} lining{i}")

    # Shoulders: the body's own corners, let out, so they move exactly like it.
    for name in ([] if laced else ["pec0"]) + "pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * ({"arm1r": .007, "arm1s": .004, "clav2": .022, "arm1p": .022, "arm0q": .018} if laced else {"arm1r": .007, "arm1s": .006, "clav2": .016, "arm1p": .024, "arm0q": .013, "pec0": .013, "pec2": .024}).get(name, .015 if laced else .010)
        add(name, (0 if body.verts[i].x == 0 else at.x, at.y, at.z), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[i])  # Or a raised arm makes a flap.
    for line in """
neck0 neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        face(line)

    # Sleeves: the arm's rings, let out further towards the wrist, then gathered into a cuff.
    def ring(name, source, by, weight=None, towards=None, t=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in "pqrstv"}
        middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            add(name + k, p + (p - middle).normalized() * by, weight or body.weights[body.points[source + k]])

    for name, *spec in sleeves:
        ring(name, *spec)
    if not laced:
        points["arm2p"] += Vector((-.004, .016, -.012))  # Or his skin shows through at the armpit.
        points["arm2v"] += Vector((0, 0, -.030))
        points["arm3v"] += Vector((-.010, 0, -.010))
        points["arm3p"] += Vector((-.008, .004, -.004))
    rows = [name for name, *_ in sleeves]
    for high, low in zip(rows, rows[1:]):
        for a, b in zip("pqrstv", "qrstvp"):
            face(f"{high}{a} {high}{b} {low}{b} {low}{a}")

    # The body hangs straight from the chest.
    for name, z, wide, front, back, weight in hang:
        fold = folds.get(name, [0] * 7)
        for i, (x, y) in enumerate(((0, front), (.52, front * .97), (.86, front * .62), (1, -.004), (.90, back * .66), (.52, back * .98), (0, back))):
            out = Vector((x * wide, y)).normalized() * fold[i]
            add(f"{name}{i}", (x * wide + out.x, y + out.y, z), weight[i])
    for i in range(7):
        x, y, z = points[f"hem{i}"]
        add(f"under{i}", (x * .88, y * .88, z + .012), weights[f"hem{i}"])
    for line in ("neck0 pec1 ribs1 ribs0" if laced else "neck0 pec1 pec0\npec0 pec1 ribs1 ribs0").splitlines() + """
pec1 pec2 ribs2 ribs1
pec2 arm2p arm2v ribs3 ribs2
arm2v arm2t ribs4 ribs3
arm2t blade2 ribs5 ribs4
blade2 blade3 ribs6 ribs5
""".strip().splitlines():
        face(line)
    rows = [name for name, *_ in hang] + ["under"]
    for high, low in zip(rows, rows[1:]):
        for i in range(6):
            face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}")

    # The string crosses the V twice, and its ends hang down either side.
    def on_edge(t):
        i = min(int(t), 1)
        return points[f"neck{i}"].lerp(points[f"neck{i + 1}"], t - i) + Vector((.004, .003, 0))

    def strip(name, path):
        """A flat string facing forwards."""
        path = [Vector(p) for p in path]
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = Vector((along.z, 0, -along.x)).normalized() * .0045
            add(f"{name}{i}a", p + across, chest)
            add(f"{name}{i}b", p - across, chest)
        for i in range(len(path) - 1):
            face(f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a", True)

    other_side = lambda p: Vector((-p.x, p.y, p.z))
    if laced:
        holes = [on_edge(t) for t in (.42, .95, 1.42)]
        strip("cross", (holes[0], other_side(holes[1])))
        strip("lace", (holes[1], other_side(holes[2])))
        end = lambda x, z: off_skin(x, .13, z, .024)
        strip("tail", (holes[2], end(.062, 1.400), end(.056, 1.345)))

    # Turn every polygon outwards: neighbours run along a shared edge in opposite directions.
    order = list(points)
    result = [[order.index(n) for n in f] for f in polygons]
    edges = {}
    for i, f in enumerate(result):
        for a, b in zip(f, f[1:] + f[:1]):
            edges.setdefault(frozenset((a, b)), []).append(i)
    sides = lambda f: set(zip(f, f[1:] + f[:1]))
    done, queue = set(), [polygons.index("belly2 belly3 belt3 belt2".split())]
    normal = lambda f: sum((points[order[a]].cross(points[order[b]]) for a, b in sides(f)), Vector())
    if normal(result[queue[0]]).x < 0:
        result[queue[0]].reverse()
    while queue:
        i = queue.pop()
        done.add(i)
        for a, b in list(sides(result[i])):
            for k in edges[frozenset((a, b))]:
                if k != i and k not in done and k not in queue:
                    if (a, b) in sides(result[k]):
                        result[k].reverse()
                    queue.append(k)
    for i, f in enumerate(result):
        assert string[i] or i in done, "loose polygon"
        if string[i] and normal(f).y < 0:
            f.reverse()

    return points, [tuple(f) for f in result], string, weights


def linen_shirt():
    """A loose linen shirt: a low V-neck laced with leather string, full sleeves, a hem worn out."""
    chest, collar = {"chest": 1}, {"chest": .75, "clavicle": .25}
    neck = [((0, .160, 1.338), chest), ((.034, .13, 1.405), chest), ((.066, .06, 1.478), collar), ((.092, -.008, 1.512), collar),
            ((.066, -.084, 1.500), collar), ((0, -.105, 1.486), chest)]
    sleeves = [("arm2", "arm2", .015), ("arm3", "arm3", .018), ("arm4", "arm4", .020), ("arm5", "arm5", .017), ("full", "arm5", .028, body.FORE, "arm6", .62),
               ("gather", "arm5", .012, body.FORE, "arm6", .84), ("cuff", "arm6", .011), ("wrist", "arm6", .001)]
    # It flares a little over the pants.
    share = lambda leg: {"hips": 1 - leg, "thigh": leg}
    hang = [("ribs", 1.215, .196, .166, -.128, [{"chest": .6, "spine": .4}] * 7),
            ("belly", 1.095, .188, .165, -.126, [{"spine": .9, "hips": .1}] * 7),
            ("belt", .985, .198, .172, -.152, [{"hips": .72, "spine": .28}] * 7),
            ("seat", .915, .216, .182, -.168, [share(x) for x in (0, .15, .15, .1, .05, .05, 0)]),
            ("hem", .850, .232, .192, -.182, [share(x) for x in (0, .35, .35, .25, .15, .15, 0)])]
    folds = {"hem": (-.004, .014, -.010, .012, -.010, .014, -.006), "seat": (0, .004, -.004, .004, -.002, .004, 0)}
    points, polygons, string, weights = loose_shirt(neck, sleeves, hang, folds, laced=True)
    edge = [points[f"neck{i}"] for i in range(3)]

    def paint(p, n, soft, cord):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .45, n[:, 1] < -.45
        trunk = (side < .235) & (z < 1.36)
        near = lambda a, b, u, v: np.hypot(u - a[0] - (t := np.clip(((u - a[0]) * (b[0] - a[0]) + (v - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), v - a[1] - t * (b[1] - a[1]))
        crease = lambda where, *ends, width=.0055: where & (near(*ends, side, z) < width)

        dark = np.zeros(len(p), bool)
        # Folds pulled from the armpits, and long ones hanging to the hem.
        for ends in (((.168, 1.330), (.120, 1.265)), ((.176, 1.285), (.140, 1.215)), ((.070, 1.010), (.085, .880)), ((.130, .985), (.150, .870))):
            dark |= crease(front & trunk, *ends)
        for ends in (((.150, 1.340), (.095, 1.270)), ((.170, 1.270), (.120, 1.190)), ((.050, 1.000), (.060, .880)), ((.115, .985), (.135, .870))):
            dark |= crease(back & trunk, *ends)
        dark |= trunk & (np.abs(n[:, 0]) > .6) & (deep == 0) & (z < 1.25)  # The side seam.
        # Sleeves: creases inside the elbow, and gathers above the cuff.
        elbow, wrist = Vector((.316, -.030, 1.166)), Vector((.425, .049, .933))
        down = ((np.stack([side, forward, z], 1) - elbow) @ (wrist - elbow)) / (wrist - elbow).length_squared
        arm = ~trunk & (z < 1.36) & (side > .235)
        dark |= arm & (np.abs(down + .10) < .022) & (forward > -.03) | arm & (np.abs(down - .10) < .022) & (forward > .0)
        gather = arm & (down > .66) & (down < .84)
        dark |= gather & (np.mod(column + deep, 5) == 0)
        tone = np.where(dark, 2, 4 - threads(column, deep, row))
        # Bound edges: the cuff, the hem, and a band along the V and collar.
        tone = np.where(arm & (np.abs(down - .85) < .016), 1, tone)
        tone = np.where((row == 111) & trunk, 2, tone)
        band = np.minimum(near(edge[0].xz, edge[1].xz, side, z), near(edge[1].xz, edge[2].xz, side, z))
        band = np.where((forward > .03) & (z > 1.32), band, 1)
        tone = np.where(band < .013, 3, tone)
        tone = np.where((n[:, 2] < -.75) & (z < .87), 1, tone)
        return np.where(cord[:, None], dye(LEATHER, np.full(len(p), 3)), dye(PALE_LINEN, tone))

    return list(points.values()), polygons, paint, string, [weights[n] for n in points]


def tee_tones(p, n, neck, hem, trunk, shoulder, cuff):
    """The folds and seams of a T-shirt, as tones from 0 to 4, which of it is the sleeves, and how far down them. For both bodies.

    neck: spots along the collar. hem: how high it ends. trunk: how far out the sleeves start. shoulder and cuff: the middles of the ends of a sleeve.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    deep = np.floor(forward * DENSITY + .5).astype(int)
    front, back = n[:, 1] > .3, n[:, 1] < -.3
    shoulder, cuff, q = np.array(shoulder), np.array(cuff), np.stack([side, forward, z], 1)
    end = np.linalg.norm(cuff - shoulder)
    along = (q - shoulder) @ (cuff - shoulder) / end
    sleeve = (side > trunk) & (along > 0) & (along < end + .015)
    axis = q - shoulder - along[:, None] * (cuff - shoulder) / end
    sleeve &= ~((n[:, 0] * np.sign(p[:, 0]) > .5) & (axis[:, 0] < 0))  # That is the side of the shirt, behind the arm.
    near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
    tone = 3 + (n[:, 2] > .55) - (n[:, 2] < -.35)
    # Long, soft folds from the armpits and up from the hem.
    pit = shoulder[2] - .065
    for a, b in (((.98, 0), (.70, -.050)), ((1, -.040), (.78, -.100)), ((.72, hem - pit + .015), (.66, hem - pit + .100)), ((.30, hem - pit + .015), (.26, hem - pit + .070))):
        tone = np.where((front | back) & ~sleeve & (near((a[0] * trunk, pit + a[1]), (b[0] * trunk, pit + b[1])) < .0045), 2, tone)
    tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < pit) & ~sleeve, 1, tone)  # The side seam.
    # The ribbed collar, and a stitched seam round each end.
    away = np.min([np.linalg.norm(q - (np.array(a) + (np.array(b) - np.array(a)) * t), axis=1) for a, b in zip(neck, neck[1:]) for t in np.linspace(0, 1, 9)], 0)
    tone = np.where(away < .0155, 2, tone)
    tone = np.where(~sleeve & (z < hem + .024) & (z > hem + .0165), 1, tone)
    tone = np.where(sleeve & (np.abs(along - end + .020) < .004), 1, tone)
    tone = np.where(~sleeve & (n[:, 2] < -.6) & (z < hem + .03), 0, tone)
    tone = np.where(sleeve & (n[:, 0] * np.sign(p[:, 0]) * axis[:, 0] + n[:, 1] * axis[:, 1] + n[:, 2] * axis[:, 2] < 0), 0, tone)  # Up the sleeves.
    return np.clip(tone, 0, 4), sleeve, along - end


def stamp(picture, line, letter):
    """Which mark of a picture is at each spot, "." outside it."""
    picture = picture.split()
    on = (line >= 0) & (line < len(picture)) & (letter >= 0) & (letter < len(picture[0]))
    return np.where(on, np.array([list(l) for l in picture])[np.clip(line, 0, len(picture) - 1), np.clip(letter, 0, len(picture[0]) - 1)], ".")


def print_tee(p, n, tones, top):
    """Paints a T-shirt with the print of a band, BAND, from the row `top` down. tones: what tee_tones() gives."""
    across, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 0], p[:, 2]))
    tone, sleeve, _ = tones
    cloth, ink, spot, picture = BANDS[BAND]
    result = np.array([np.clip(np.array(rgb(cloth)) * by, 0, 255) for by in (.42, .60, .80, 1, 1.12)])[tone]
    marks = np.where((n[:, 1] > .3) & ~sleeve, stamp(picture, top - row, len(picture.split()[0]) // 2 - across), ".")
    for mark, code in (("#", ink), ("o", spot)):
        result = np.where((marks == mark)[:, None], np.array(rgb(code)) * np.where(tone < 3, .86, 1)[:, None], result)  # The folds go through the print.
    return result


def loose_tee(neck):
    """A T-shirt that follows him loosely. neck: as in loose_shirt(). Returns its points, polygons and weights, and tee_tones() for it."""
    sleeves = [("arm2", "arm2", .017), ("arm3", "arm3", .021), ("cuff", "arm3", .025, None, "arm4", .36), ("inner", "arm3", .020, None, "arm4", .32), ("lining", "arm3", .012), ("end", "arm2", .006)]
    share = lambda leg: {"hips": 1 - leg, "thigh": leg}
    hang = [("ribs", 1.215, .197, .165, -.129, [{"chest": .6, "spine": .4}] * 7),
            ("belly", 1.095, .181, .158, -.116, [{"spine": .9, "hips": .1}] * 7),
            ("belt", .985, .187, .162, -.140, [{"hips": .72, "spine": .28}] * 7),
            ("hem", .905, .204, .172, -.162, [share(x) for x in (0, .15, .2, .15, .08, .05, 0)])]
    points, polygons, _, weights = loose_shirt(neck, sleeves, hang, {"hem": (0, .004, -.004, .004, -.003, .004, 0)})
    cuff = sum((points["cuff" + k] for k in "pqrstv"), Vector()) / 6
    spots = [points[f"neck{i}"] for i in range(6)]
    shoulder = sum((points["arm1" + k] for k in "pqrst"), Vector()) / 5
    return points, polygons, weights, lambda p, n: tee_tones(p, n, spots, .905, .200, shoulder, cuff)


def band_tee():
    """A skintight T-shirt, tucked in like the compression shirt, with the print of a band from the lobby's posters."""
    points, polygons, _, second, weights = compression_shirt()
    for i, at in enumerate(points):  # Closer to his skin at the waist, to stay inside a belt.
        if at.z < 1.12:
            points[i] = at.lerp(min(body.verts, key=lambda skin: (skin - at).length), .5)
    neck = [(body.verts[body.points[f"base{i}"]]) for i in range(6)]
    shoulder = sum((body.verts[body.points["arm1" + k]] for k in "pqrst"), Vector()) / 5
    cuff = sum((body.verts[body.points["arm2" + k]].lerp(body.verts[body.points["arm3" + k]], .72) for k in "pqrstv"), Vector()) / 6

    def paint(p, n, soft, _):
        flat = n.copy()
        flat[:, 2] = np.maximum(n[:, 2], -.3)  # Thin cloth: no painted shadow under the chest.
        return print_tee(p, n, tee_tones(p, flat, neck, .905, .200, shoulder, cuff), 176)

    return points, polygons, paint, second, weights


def plate_edge(p, segments):
    """How far each spot is from the nearest of these lines."""
    far = np.full(len(p), np.inf)
    for a, b in segments:
        a, b = np.array(a), np.array(b)
        t = np.clip(((p - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1)
        far = np.minimum(far, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1))
    return far


def chainmail():
    """A mail shirt over a padded one, with a belt, gloves, steel forearms, a neck guard and one armoured shoulder.
    Cloth and mail bend with him. Every plate of steel hangs on a single bone, so it only turns and slides over its neighbours."""
    cloth = Cloth()
    MAIL, PAD, STRAP, GLOVE, LINING, BUCKLE, STEEL_FROM = range(7)
    rivets = []
    HIPS, CHEST = {"hips": 1}, {"chest": 1}

    # --- What bends: mail, padding, belt and gloves
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        if normal.dot(near - inside(near)) < 0:
            normal = -normal
        near = near + normal * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        """One of the body's own corners, moved out from the skin."""
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None):
        names = names.split() if isinstance(names, str) else names
        middle = sum((cloth.points[n] for n in names), Vector()) / len(names)
        cloth.face(names, stuff, centre or inside(middle))

    # The neck ends under the neck guard.
    neck = [(0, .095, 1.448), (.046, .085, 1.460), (.086, .045, 1.485), (.094, -.010, 1.510), (.070, -.082, 1.503), (0, -.102, 1.495)]
    for i, at in enumerate(neck):
        cloth.add(f"neck{i}", at, CHEST)
    for name in "pec0 pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .010, "arm1s": .007, "clav2": .018, "arm1p": .022, "arm0q": .018, "trap0": .010, "trap1": .010}.get(name, .015)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])

    around_arm = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in "pqrstv"}
        around_arm[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            cloth.add(name + k, p + (p - middle).normalized() * by, weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            for a, b in zip("pqrstv", "qrstvp"):
                centre = (around_arm[high] + around_arm[low]) / 2
                if around_arm[high] == around_arm[low]:  # The edge of an opening.
                    centre += Vector((-.1, 0, .3))
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, centre)

    ring("arm2", "arm2", .017)
    ring("sleeve", "arm3", .022)
    ring("wide", "arm3", .030, "arm4", .40, body.UPPER)
    ring("open", "arm3", .040, "arm4", .82, body.UPPER)
    ring("opening", "arm3", .008, "arm4", .82, body.UPPER)
    ring("pad1", "arm3", .004)
    ring("pad2", "arm4", .010)
    ring("pad3", "arm5", .009)
    ring("pad4", "arm5", .007, "arm6", .6, body.FORE)
    for line in """
neck0 neck1 pec1 pec0
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, MAIL)
    sleeve(["arm2", "sleeve"], MAIL)
    sleeve(["sleeve", "wide", "open", "opening"], MAIL)  # On his left only. The other arm has plates there.
    sleeve(["pad1", "pad2", "pad3", "pad4"], PAD)

    LEVELS = ((1.215, .196, .168, .132), (1.100, .194, .172, .130), (1.045, .197, .178, .136), (1.005, .183, .163, .127), (.975, .187, .165, .137),
              (.915, .218, .184, .172), (.850, .240, .196, .194), (.780, .256, .204, .206), (.700, .268, .210, .214))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.6 + abs(c)**2.6)**(-1 / 2.6)
        at = Vector((s * size * wide, c * size * (front if c > 0 else back), z))
        return at + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.215, {"chest": .6, "spine": .4}), ("belly", 1.100, {"spine": .9, "hips": .1}), ("blouse", 1.045, {"spine": .5, "hips": .5}), ("tucked", 1.000, HIPS))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z, {"blouse": (0, .006, -.003, .004, -.003, .006, 0)[i]}.get(name, 0))
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z), weight)
    for line in ("pec0 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, MAIL)
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", MAIL, (0, 0, cloth.points[low + "0"].z))

    # Gloves: his hands, let out a little, up under the steel on his forearms.
    hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
    middles = {}
    for f in hand:
        for v in f:
            title = called[v].split("_")[0].rstrip("0123456789") if "_" in called[v] else "hand"
            middles.setdefault(title, set()).add(v)
    middles = {title: sum((body.verts[v] for v in own), Vector()) / len(own) for title, own in middles.items()}
    title_of = lambda f: called[f[0]].split("_")[0].rstrip("0123456789") if "_" in called[f[0]] else "hand"
    for f in hand:
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                cloth.add("glove_" + called[v], let_out(called[v], .004 if "_" in called[v] else .007, lambda at, title=title_of(f): middles[title]), body.weights[v])
        quad(["glove_" + called[v] for v in f], GLOVE, middles[title_of(f)])
    ring("gauntlet", "arm5", .012, "arm6", .70, body.FORE)
    for a, b in zip("pqrstv", "qrstvp"):
        quad(f"gauntlet{a} gauntlet{b} glove_arm6{b} glove_arm6{a}", GLOVE, around_arm["gauntlet"] + Vector((.008, .012, -.035)))

    # Straps that hold the neck guard, from its corners to under the arms.
    path = [off_skin(*at, by) for at, by in (((.120, .11, 1.425), .024), ((.150, .13, 1.375), .026), ((.172, .11, 1.325), .024), ((.192, .07, 1.290), .012))]
    held = (CHEST, {"chest": .85, "clavicle": .15}, {"chest": .9, "clavicle": .1}, {"chest": .8, "clavicle": .1, "spine": .1})
    for i, at in enumerate(path):
        along = (path[min(i + 1, 3)] - path[max(i - 1, 0)]).normalized()
        across = along.cross((at - inside(at)).normalized()).normalized() * .013
        cloth.add(f"strap{i}a", at + across, held[i])
        cloth.add(f"strap{i}b", at - across, held[i])
    for i in range(3):
        quad(f"strap{i}a strap{i}b strap{i + 1}b strap{i + 1}a", STRAP)

    # --- What doesn't: plates
    plate, edges = lambda *what, lined=False, **how: cloth.plate(*what, lining=LINING if lined else None, **how), cloth.edges
    GUARD, FOREARM, TOP, CAP, LAME, UPPER_ARM, COUTER = range(STEEL_FROM, STEEL_FROM + 7)
    # The neck guard: a collar with a plate below it that comes to a point on his chest and back.
    collar = [[Vector(at) for at in row] for row in (
        ((0, .100, 1.496), (.047, .090, 1.505), (.083, .050, 1.526), (.097, -.005, 1.545), (.084, -.066, 1.550), (.048, -.106, 1.546), (0, -.117, 1.543)),
        ((0, .109, 1.470), (.051, .099, 1.479), (.091, .054, 1.500), (.106, -.006, 1.520), (.092, -.074, 1.522), (.053, -.118, 1.516), (0, -.129, 1.513)))]
    collar.append([off_skin(*at, .034) for at in ((0, .12, 1.425), (.068, .11, 1.440), (.128, .055, 1.470), (.146, -.015, 1.497), (.128, -.092, 1.480), (.070, -.120, 1.462), (0, -.115, 1.452))])
    collar.append([off_skin(*at, by) for at, by in (((0, .16, 1.352), .026), ((.075, .14, 1.392), .028), ((.142, .080, 1.440), .028), ((.170, -.015, 1.490), .026), ((.146, -.110, 1.455), .026), ((.080, -.125, 1.425), .026), ((0, -.12, 1.392), .026))])
    plate("guard", collar, CHEST, GUARD, lambda at: Vector((0, -.010, at.z - .06)))
    for x, y, z in ((.105, .10, 1.432), (.022, .15, 1.385), (.118, -.11, 1.455)):
        rivets.append((off_skin(x, y, z, .030), .008))

    def tube(source, towards, *rows):
        """Rings round the arm, each a fraction of the way between two of its own, let out."""
        result = []
        for t, by in rows:
            at = [body.verts[body.points[source + k]].lerp(body.verts[body.points[towards + k]], t) for k in "pqrstv"]
            middle = sum(at, Vector()) / 6
            result.append([p + (p - middle).normalized() * by for p in at])
        return result

    def along(rows):
        """The middle of the arm next to a spot."""
        a, b = (sum(row, Vector()) / len(row) for row in (rows[0], rows[-1]))
        return lambda at: a + (b - a) * max(0, min(1, (at - a).dot(b - a) / (b - a).length_squared))

    rows = tube("arm5", "arm6", (.12, .022), (.30, .017), (.86, .017), (.98, .026))
    plate("forearm", rows, body.FORE, FOREARM, along(rows), closed=True, lip=.012)

    cloth.mirror()
    # The other sleeve ends under the plates.
    keep = [i for i, f in enumerate(cloth.polygons) if not any(n.startswith(("wide", "open")) and not n.endswith("*") for n in f)]
    cloth.polygons, cloth.stuff = [cloth.polygons[i] for i in keep], [cloth.stuff[i] for i in keep]

    # The armoured shoulder, on his right. The top plate goes with the collarbone, the cap turns half as far as the arm, the rest with the arm.
    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, and how far to the front and back."""
        result = []
        for middle, out, far, wide in sections:
            out = Vector((out[0], 0, out[1])).normalized()
            row = []
            for degrees in (-98, -66, -33, 0, 33, 66, 98):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far) - Vector((0, s * size * wide, 0)))
            result.append(row)
        return result

    under = lambda at: Vector((.225, -.022, 1.36))
    plate("top", arcs(((.148, -.020, 1.440), (.10, 1), .088, .106), ((.200, -.020, 1.425), (.45, 1), .126, .127), ((.222, -.020, 1.405), (1, 1), .137, .134)), {"clavicle_r": 1}, TOP, under, lined=True)
    plate("cap", arcs(((.215, -.020, 1.405), (.75, 1), .122, .124), ((.232, -.020, 1.385), (1, .55), .124, .127), ((.240, -.022, 1.355), (1, .22), .118, .124)), {"shoulder_r": 1}, CAP, under, lined=True)
    plate("lame", arcs(((.240, -.022, 1.365), (1, .30), .104, .113), ((.254, -.025, 1.310), (1, .30), .104, .110), ((.268, -.028, 1.268), (1, .33), .104, .106)), {"upper_arm_r": 1}, LAME, lambda at: Vector((.255, -.025, at.z)), lined=True)
    rows = tube("arm3", "arm4", (-.25, .024), (.10, .020), (.62, .018), (.74, .023))
    plate("upper", rows, {"upper_arm_r": 1}, UPPER_ARM, along(rows), closed=True, lip=.012)
    # A cup with a point over the elbow.
    joint, out = Vector(body.ELBOW), Vector((.62, -.74, .06)).normalized()
    aside = out.cross(Vector((.32, -.03, -.95))).normalized()
    down = aside.cross(out)
    cup = [[joint + out * (deep + (.012 if k in (0, 4) else 0)) + aside * (math.cos(math.radians(k * 45)) * wide) + down * (math.sin(math.radians(k * 45)) * wide * 1.05) for k in range(8)]
           for deep, wide in ((.012, .076), (.052, .063), (.078, .034), (.092, .004))]
    plate("couter", cup, {"elbow_r": 1}, COUTER, lambda at: joint - out * .05, closed=True, lined=True)
    for title, columns in (("top1_", (1, 5)), ("cap1_", (1, 5)), ("lame1_", (1, 5))):
        rivets += [(cloth.points[f"{title}{c}"], .008) for c in columns]

    # --- The skirts of both shirts, on ten strips of bones, and the belt over their tops
    JOINTS = (.930, .835, .735)

    def held(turn, z):
        if z > .950:
            return HIPS
        loose = float(np.interp(z, (.880, .950), (1, 0)))
        low = float(np.interp(z, (JOINTS[1] - .04, JOINTS[1] + .04), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        first, share = int(turn // 36), turn % 36 / 36
        for strip, own in ((first % 10, 1 - share), ((first + 1) % 10, share)):
            for k, part in enumerate((1 - low, low)):
                if own * part * loose > .001:
                    result[f"skirt{strip}_{k}"] = own * part * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])
    slit = .870  # The mail is open at the sides from here down, and shows the padding.
    for title, stuff, out, levels in (("skirt", MAIL, .006, (1.004, .950, .905, slit, .800, .728)), ("padding", PAD, -.006, (.960, .905, slit, .800, .738))):
        columns = [k * 18 for k in range(20)]
        for i, z in enumerate(levels):
            for k, turn in enumerate(columns):
                fold = (.5 if k % 2 else -.5) * float(np.interp(z, (.73, .92), (.012, 0)))
                spots = {"": turn}
                if stuff == MAIL and z < slit and k in (5, 15):  # The two sides of the slit.
                    wide = float(np.interp(z, (.728, slit), (11, 0))) * (1 if k == 5 else -1)
                    spots = {"_front": turn - wide, "_back": turn + wide}
                for side, own in spots.items():
                    at = spot(own, z, out + fold)
                    cloth.add(f"{title}{i}_{k}{side}", at, held(own, z))
                    cloth.add(f"{title}{i}_{k}{side}_in", spot(own, z, out + fold - .005), held(own, z))
        for i, (z, low) in enumerate(zip(levels, levels[1:])):
            for k in range(20):
                j = (k + 1) % 20
                name = lambda row, at, next_to: f"{title}{row}_{at}" + ("" if f"{title}{row}_{at}" in cloth.points else "_front" if (next_to < at) == (at == 5) else "_back")
                q = [name(i, k, j), name(i, j, k), name(i + 1, j, k), name(i + 1, k, j)]
                q = q if k % 2 else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, low))
                    if z < .93:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, low), True)
                if i == len(levels) - 2:
                    a, b = name(i + 1, k, j), name(i + 1, j, k)
                    cloth.face([a, b, b + "_in", a + "_in"], stuff, (0, 0, 2))
    belt = [[spot(k * 24, z, out) for k in range(15)] for z, out in ((1.024, .013), (.976, .013))]
    plate("belt", belt, HIPS, STRAP, lambda at: Vector((0, 0, at.z)), closed=True, lip=.016)
    buckle = [[spot(turn, z, .021) for turn in (-9, 9)] for z in (1.030, .970)]
    plate("buckle", buckle, HIPS, BUCKLE, lambda at: Vector((0, 0, at.z)), lip=.012)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edges = {stuff: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in lines] for stuff, lines in edges.items()}

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        # Mail: rows of rings that lean one way and then the other, with dark gaps between them.
        band, lean = np.mod(v, 3), np.where(np.mod(np.floor(v / 3), 2) == 0, 1, -1)
        gap = np.mod(u + lean * band, 3)
        ring = np.where(gap == 0, 4, np.where(gap == 1, 3 - (band == 0), np.where(band == 1, 0, 1)))
        shade = (n[:, 2] < -.35) | (np.abs(z - 1.034) < .008) & (side < .22) | (z < .962) & (z > .940)  # Below his chest, and either side of the belt.
        light = (n[:, 2] > .45) & (ring == 4)
        chance = np.modf(np.abs(np.sin(np.floor(u / 4) * 12.9898 + np.floor(v / 4) * 78.233) * 43758.5453))[0]
        result = dye(MAIL_TONES, np.maximum(ring - shade - (chance > .93) + light, 0))
        # Padding: stitched in lengthwise rows.
        around = np.where(z > .93, np.where(face == 0, deep, column) + np.round((1.2 - z) * 60), u)
        tone = np.where(np.mod(around, 6) == 0, 0, np.where(np.mod(around, 6) == 3, 3, 2)) - (n[:, 2] < -.5)
        result = np.where((stuff == PAD)[:, None], dye(PADDING, np.maximum(tone, 0)), result)
        # Leather: darker stitched edges.
        belted = (z > .96) & (z < 1.04) & (side < .23)
        tone = np.where(belted & ((z > 1.016) | (z < .984)), 1, 2 + (chance > .8))
        tone = np.where(belted & (np.abs(row - 128) < 1) & (np.mod(u, 7) == 3) & (n[:, 1] > .5) & (side > .05), 0, tone)
        result = np.where((stuff == STRAP)[:, None], dye(LEATHER, tone), result)
        # Gloves: creases over the knuckles and the joints of the fingers, and a seam down each side.
        creased = np.isin(row, (105, 98)) & (face != 2)
        tone = np.where(creased, 1, 2 + (n[:, 0] * np.sign(p[:, 0]) > .3)) - (n[:, 2] < -.6)
        tone = np.where((np.abs(z - .875) < .012) & (np.mod(deep, 4) == 0) & (n[:, 0] * np.sign(p[:, 0]) > .3), 1, tone)
        result = np.where((stuff == GLOVE)[:, None], dye(GLOVES, tone), result)
        result = np.where((stuff == LINING)[:, None], dye(PLATE, np.zeros(len(p))), result)
        # Steel: worn bright along the edges with a dark line inside, a little dented, darker below.
        for own in edges:
            far = plate_edge(q, edges[own])
            if own == BUCKLE:
                hollow = (far > .012) & ~((np.abs(row - 128) < 1) & (p[:, 0] > -.015))
                result = np.where((stuff == own)[:, None], np.where(hollow[:, None], dye(LEATHER, np.full(len(p), 1)), dye(BRASS, 1 + (far < .006))), result)
                continue
            if own < STEEL_FROM:
                continue
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.15, 1, 2))
            tone = np.where((chance > .93) & (np.mod(u + v, 4) == 0), tone - 1, tone)
            tone = np.where((far > .008) & (far < .016), 1, np.where(far <= .008, 4, tone))
            for at, wide in rivets:
                gap = np.linalg.norm(q - np.array(at), axis=1)
                tone = np.where(gap < wide * 1.7, 1, tone)
                tone = np.where(gap < wide * .9, 5, tone)
            result = np.where((stuff == own)[:, None], dye(PLATE, tone), result)
        return result

    return cloth.result(paint)


def grime(p, edge, reach=.075):
    """Where cloth is dirty: more and more of it towards an edge this far away, in small blocks."""
    blocks = [np.floor(p[:, k] * DENSITY / 2) for k in range(3)]
    chance = np.modf(np.abs(np.sin(blocks[0] * 12.9898 + blocks[1] * 37.719 + blocks[2] * 78.233) * 43758.5453))[0]
    return chance > .25 + edge / reach


def slashes(p, where, ends, wide=.0045):
    """Tears and creases, as pairs of (x, z), on one side of him only."""
    result = np.zeros(len(p), bool)
    flat = p * (1, 0, 1)
    for (x, z), (x2, z2) in ends:
        result |= where & (plate_edge(flat, [((x, 0, z), (x2, 0, z2))]) < wide)
    return result


def ragged_tunic(roadworn=False):
    """A torn tunic with wide short sleeves, laced over a dirty undershirt and tied with a sash, and fingerless gloves.
    What hangs below the sash swings: a long torn piece in front and behind, over the end of the undershirt."""
    cloth = Cloth()
    TUNIC, SHIRT, SASH, GLOVE, LACE, LINING, STRAP = range(7)
    HIPS, CHEST, letters = {"hips": 1}, {"chest": 1}, "pqrstv"
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        if normal.dot(near - inside(near)) < 0:
            normal = -normal
        near = near + normal * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # The neck: the undershirt up to his neck, and the tunic's wide opening over it, which ends in a V.
    collar = {"chest": .75, "clavicle": .25}
    opening = (((0, .160, 1.318), CHEST), ((.046, .135, 1.400), CHEST), ((.104, .070, 1.462), collar), ((.132, -.012, 1.500), collar), ((.098, -.095, 1.478), collar), ((0, -.112, 1.452), CHEST))
    throat = ((0, .100, 1.436), (.046, .088, 1.456), (.080, .046, 1.486), (.088, -.010, 1.514), (.066, -.082, 1.507), (0, -.102, 1.495))
    for i, ((at, weight), top) in enumerate(zip(opening, throat)):
        cloth.add(f"neck{i}", off_skin(*at, .029 if roadworn else .014), weight)
        cloth.add(f"seam{i}", off_skin(*at, .023 if roadworn else .007), weight)
        out = Vector((top[0], top[1] + .01, 0)).normalized()
        outer = Vector(top) + out * (.031 if roadworn else .010) + Vector((0, 0, .004))
        inner = outer - out * .008 - Vector((0, 0, .005)) if roadworn else Vector(top) - out * .020
        cloth.add(f"collar{i}", outer, CHEST)
        cloth.add(f"throat{i}", inner, CHEST)
    for i in range(5):
        quad(f"neck{i} neck{i + 1} seam{i + 1} seam{i}", TUNIC, cloth.points[f"neck{i}"] - Vector((0, 0, 1)))
        quad(f"seam{i} seam{i + 1} collar{i + 1} collar{i}", SHIRT)
        quad(f"collar{i} collar{i + 1} throat{i + 1} throat{i}", SHIRT, (0, 0, 0))

    def tent(names, by, centre):
        """A polygon with a point in its middle, let out. Where the skin under it folds as an arm moves, it stays covered."""
        names = names.split()
        q = [cloth.points[n] for n in names]
        middle = sum(q, Vector()) / len(q)
        way = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
        held = {}
        for n in names:
            for bone, w in cloth.weights[n].items():
                bone = bone[:-2] if bone.endswith("_r") else bone
                held[bone] = held.get(bone, 0) + w / len(names)
        cloth.add("tent_" + names[0] + names[1], middle + way * (by if way.dot(middle - Vector(centre)) > 0 else -by), held)
        for a, b in zip(names, names[1:] + names[:1]):
            quad([a, b, "tent_" + names[0] + names[1]], TUNIC, centre)

    # The shoulders move exactly like his skin.
    for name in "pec1 pec2 under2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .009, "arm1s": .007, "clav2": .015, "arm1p": .018, "arm0q": .014, "under2": .018, "pec2": .020}.get(name, .012)
        cloth.add(name, let_out(name, by + (.008 if roadworn else 0)), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    core = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None, torn=None, outer=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out, more on the outside by `outer`.
        torn: how far down the arm each point of the edge hangs, with one more point between each two."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        along = (body.verts[body.points[(towards or source) + "s"]] - body.verts[body.points[source + "s"]]).normalized()
        spots = dict(at)
        if torn:
            for a, b in zip(letters, letters[1:] + letters[:1]):
                spots[a + b] = (at[a] + at[b]) / 2 + ((at[a] + at[b]) / 2 - middle).normalized() * .010
        for i, (k, p) in enumerate(spots.items()):
            way = (p - middle).normalized()
            p = p + way * (by + outer * max(0, way.x * .8 + way.z * .4)) + (along * torn[i] if torn else Vector())
            held = weight or body.weights[body.points[source + k[0]]]
            cloth.add(name + k, p, held)
            if torn:
                cloth.add(name + k + "_in", p - way * .004, held)

    ring("arm2", "arm2", .021 if roadworn else .012)
    cloth.points["arm2v"] = body.verts[body.points["arm2v"]] + Vector((.006, 0, -.028 if roadworn else -.019))  # Straight below his armpit, so that no skin shows there.
    cloth.points["arm2p"] += Vector((-.003, .009, -.003))
    for line in """
neck0 neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        if line == "pec1 pec2 arm2p arm1p":
            tent(line, .012, (.06, -.01, 1.34))
        else:
            quad(line, TUNIC)

    def sleeve(rows, stuff, lined):
        """The last of the rows is torn. lined: from which row on its inside can be seen."""
        for i, (high, low) in enumerate(zip(rows, rows[1:])):
            for a, b in zip(letters, letters[1:] + letters[:1]):
                names = [high + a, high + b, low + b] + ([low + a + b] if low == rows[-1] else []) + [low + a]
                quad(names, stuff, (core[high] + core[low]) / 2)
                if low == rows[-1]:
                    quad([f"{high}{a}_lined", f"{high}{b}_lined", f"{low}{b}_in", f"{low}{a}{b}_in", f"{low}{a}_in"], lined, (core[high] + core[low]) / 2, True)
                    for c, d in ((a, a + b), (a + b, b)):
                        quad([low + c, low + d, f"{low}{d}_in", f"{low}{c}_in"], stuff, core[high])

    def line_ring(name, by):
        for k in letters:
            p = cloth.points[name + k]
            cloth.add(f"{name}{k}_lined", p - (p - core[name]).normalized() * by, cloth.weights[name + k])

    ring("cape", "arm3", .017, outer=.006)
    line_ring("cape", .004)
    ring("capehem", "arm3", .024, "arm4", .40, body.UPPER, torn=(.004, -.004, .012, 0, .014, .004, .022, -.012, .028, -.008, .024, .010), outer=.026)
    sleeve(["arm2", "cape", "capehem"], TUNIC, LINING)
    ring("under1", "arm3", .006)
    ring("under2", "arm3", .013, "arm4", .60, body.UPPER)
    ring("under3", "arm4", .008)
    if not roadworn:
        ring("under4", "arm4", .014, "arm5", .50, body.FORE)
        line_ring("under4", .006)
        ring("under5", "arm4", .011, "arm5", .92, body.FORE, torn=(0, .010, -.006, .008, 0, .006, -.014, .016, -.010, .020, -.012, .014))
        sleeve(["under1", "under2", "under3", "under4", "under5"], SHIRT, SHIRT)

    # The trunk, loose above the sash and pulled in under it.
    LEVELS = ((1.215, .191, .162, .124), (1.110, .170, .155, .104), (1.070, .172, .157, .108), (1.035, .166, .152, .098), (.985, .184, .158, .128),
              (.915, .202, .166, .158), (.850, .230, .166, .162), (.780, .234, .166, .164), (.700, .238, .168, .166), (.500, .248, .174, .176))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.6 + abs(c)**2.6)**(-1 / 2.6)
        return Vector((s * size * wide, c * size * (front if c > 0 else back), z)) + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.215, None), ("belly", 1.110, {"spine": .9, "hips": .1}), ("blouse", 1.068, {"spine": .65, "hips": .35}), ("tucked", 1.030, HIPS))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z, (0, .005, -.002, .004, -.002, .005, 0)[i] if name == "blouse" else 0)
            sag = (.006, -.004, .008, 0, .008, -.004, .004)[i] if name == "blouse" else 0
            own = body.weights[body.points[f"rib{i}"]] if name == "ribs" else weight
            if roadworn and name in ("blouse", "tucked"):
                at = waist(turn, z - sag, .020)
                own = waist_weight(z - sag)
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z - sag), own)
    for line in ("neck0 pec1 ribs1 ribs0", "pec1 pec2 under2 ribs2 ribs1", "under2 arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, TUNIC, (.06, -.01, 1.25))
    tent("pec2 arm2p arm2v under2", .014, (.06, -.01, 1.29))
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", TUNIC, (0, 0, cloth.points[low + "0"].z))

    # Gloves without fingertips, and a strap round each wrist.
    if roadworn:
        # The undersleeve flows into the bindings. Stop at the wrist so hand poses stay clear.
        ring("wrap0", "arm4", .019, "arm5", .36, body.FORE)
        ring("wrapmid", "arm5", .018, "arm6", .14, body.FORE)
        ring("wrap1", "arm5", .015, "arm6", .75, body.FORE)
        ring("wrapend", "arm5", .014, "arm6", .93, body.FORE)
        ring("wrapin", "arm5", .004, "arm6", .89, body.FORE)
        for rows, material in ((("under1", "under2", "under3", "wrap0"), SHIRT),
                               (("wrap0", "wrapmid", "wrap1", "wrapend"), GLOVE)):
            for high, low in zip(rows, rows[1:]):
                middle = (core[high] + core[low]) / 2
                for a, b in zip(letters, letters[1:] + letters[:1]):
                    quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", material, middle)
        for a, b in zip(letters, letters[1:] + letters[:1]):
            quad(f"wrapend{a} wrapend{b} wrapin{b} wrapin{a}", GLOVE, core["wrap1"])
    else:
        title = lambda name: name.split("_")[0].rstrip("0123456789") if "_" in name else "hand"
        hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
        middles = {}
        for f in hand:
            for v in f:
                middles.setdefault(title(called[v]), set()).add(v)
        middles = {name: sum((body.verts[v] for v in own), Vector()) / len(own) for name, own in middles.items()}
        for f in hand:
            own = title(called[f[0]])
            if own != "hand" and any({"tips", "thumb"} & set(body.weights[v]) for v in f):
                continue
            for v in f:
                if "glove_" + called[v] not in cloth.points:
                    cloth.add("glove_" + called[v], let_out(called[v], .003 if "_" in called[v] else .005, lambda at: middles[own]), body.weights[v])
            quad(["glove_" + called[v] for v in f], GLOVE, middles[own])
        ring("wrap0", "arm5", .008, "arm6", .62, body.FORE)
        ring("wrap1", "arm5", .007, "arm6", .80, body.FORE)
        ring("wrapin", "arm5", -.002, "arm6", .62, body.FORE)
        for a, b in zip(letters, letters[1:] + letters[:1]):
            quad(f"wrap0{a} wrap0{b} wrapin{b} wrapin{a}", GLOVE, core["wrap0"] + Vector((.03, .04, -.12)))
            quad(f"wrap0{a} wrap0{b} wrap1{b} wrap1{a}", GLOVE, (core["wrap0"] + core["wrap1"]) / 2)
            quad(f"wrap1{a} wrap1{b} glove_arm6{b} glove_arm6{a}", GLOVE, core["wrap1"] + Vector((.008, .012, -.035)))

    # The laces across the V, and their ends.
    def on_edge(t):
        i = min(int(t), 1)
        return cloth.points[f"neck{i}"].lerp(cloth.points[f"neck{i + 1}"], t - i) + Vector((.003, .004, 0))

    def lace(name, path):
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = Vector((along.z, 0, -along.x)).normalized() * .0045
            cloth.add(f"{name}{i}a", p + across, CHEST)
            cloth.add(f"{name}{i}b", p - across, CHEST)
        for i in range(len(path) - 1):
            quad(f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a", LACE, path[i] - Vector((0, 1, 0)))

    over = lambda p: Vector((-p.x, p.y + .002, p.z))
    holes = [on_edge(t) for t in (.30, .62, .95)]
    lace("cross", [holes[0], over(holes[1])])
    lace("cross_", [holes[1], over(holes[2])])
    lace("end", [holes[2], off_skin(.064, .13, 1.360, .019), off_skin(.058, .13, 1.290, .018)])
    if roadworn:
        cloth.mirror()
        return finish_roadworn_tunic(cloth, (TUNIC, SHIRT, GLOVE, LACE, LINING), core)

    cloth.mirror()
    cloth.clear(SHIRT, 1.38, 1.50, .003, arms=False)
    cloth.clear(TUNIC, 1.04, 1.50, .006, arms=False)

    # Below the sash: ten strips of bones, as Drape wants them.
    JOINTS = (.915, .625)  # One stiff length, or it folds up in front of him as he runs. Short enough for Drape to start it at the crease of a raised leg.

    def held(turn, z, name="skirt", joints=JOINTS):
        if z > .950:
            return HIPS
        loose = float(np.interp(z, (.880, .950), (1, 0)))
        low = float(np.interp(z, (joints[1] - .04, joints[1] + .04), (1, 0))) if len(joints) > 2 else 0.0
        result = {"hips": 1 - loose} if loose < 1 else {}
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)) if name == "skirt" else (("", 1),):
            for k, part in enumerate((1 - low, low)):
                if own * part * loose > .001:
                    result[f"{name}{strip}_{k}"] = own * part * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])

    def hanging(name, stuff, columns, levels, hem, out, closed=False, fold=.009):
        """A piece with a torn end. hem: how low each column hangs."""
        count = len(columns)
        for i, level in enumerate((*levels, None)):
            for c, turn in enumerate(columns):
                z = hem[c] if level is None else level
                more = out + (.5 if c % 2 else -.5) * float(np.interp(z, (.70, .93), (fold, 0)))
                sway = float(np.interp(z, (.55, .85), (.010, 0)))
                cloth.add(f"{name}{i}_{c}", spot(turn, z, more), held(turn, z), sway)
                cloth.add(f"{name}{i}_{c}_in", spot(turn, z, more - .003), held(turn, z), sway)
        for i in range(len(levels)):
            for c in range(count if closed else count - 1):
                d = (c + 1) % count
                q = [f"{name}{i}_{c}", f"{name}{i}_{d}", f"{name}{i + 1}_{d}", f"{name}{i + 1}_{c}"]
                q = q if c % 2 else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, cloth.points[f[0]].z))
                    cloth.face([n + "_in" for n in f], LINING if stuff == TUNIC else stuff, (0, 0, cloth.points[f[0]].z), True)
                if i == len(levels) - 1:
                    a, b = f"{name}{i + 1}_{c}", f"{name}{i + 1}_{d}"
                    cloth.face([a, b, b + "_in", a + "_in"], stuff, (0, 0, 2))
            for c, beside in () if closed else ((0, 1), (count - 1, count - 2)):
                a, b = f"{name}{i}_{c}", f"{name}{i + 1}_{c}"
                cloth.face([a, b, b + "_in", a + "_in"], stuff, cloth.points[f"{name}{i}_{beside}"])

    torn = {"front": ([-58 + k * 14.5 for k in range(9)], (.710, .625, .665, .595, .640, .615, .680, .635, .740)),
            "back": ([122 + k * 14.5 for k in range(9)], (.680, .590, .625, .530, .575, .505, .590, .545, .660))}
    shirt = [.800, .835, .775, .820, .790, .845, .770, .825, .795, .840, .780, .815, .790, .835, .765, .820, .800, .840, .775, .830]
    hanging("shirt", SHIRT, [k * 18 for k in range(20)], (1.035, .985, .940, .890), shirt, -.002, True)
    for name, (columns, hem) in torn.items():
        hanging(name, TUNIC, columns, (1.010, .950, .895, .830, .755), hem, .006)

    # The sash: twice round him, once level and once slung low on his left, a knot, and two loose ends.
    def band(name, *lines):
        count = 16
        for r, (high, slope, out) in enumerate(lines):
            for k in range(count):
                turn = k * 360 / count
                z = high + slope * math.sin(math.radians(turn))
                cloth.add(f"{name}{r}_{k}", spot(turn, z, out), HIPS)
        for r in range(len(lines) - 1):
            for k in range(count):
                j = (k + 1) % count
                cloth.face([f"{name}{r}_{k}", f"{name}{r}_{j}", f"{name}{r + 1}_{j}", f"{name}{r + 1}_{k}"], SASH, (0, 0, cloth.points[f"{name}{r}_{k}"].z + (.03 if r == len(lines) - 2 else -.03 if r == 0 else 0)))

    band("sling", (1.018, .034, .002), (1.012, .034, .015), (.990, .036, .018), (.968, .038, .014), (.962, .038, .000))
    band("sash", (1.062, 0, -.006), (1.056, 0, .009), (1.034, .002, .013), (1.010, .004, .011), (1.004, .004, -.004))
    knot = spot(17, 1.026, .014)
    for name, at in {"n": (0, 0, .027), "e": (.030, -.004, .004), "s": (.003, .002, -.030), "w": (-.029, .001, -.004), "out": (0, .014, 0)}.items():
        cloth.add("knot_" + name, knot + Vector(at), HIPS)
    for a, b in zip("nesw", "eswn"):
        cloth.face([f"knot_{a}", f"knot_{b}", "knot_out"], SASH, knot - Vector((0, .03, 0)))
    for name, turn, lean, ends, wide, out in (("trail", 14, -3, (1.010, .950, .880, .800, .720, .640), .024, .021), ("tail", 25, 4, (1.010, .950, .890, .830, .765), .021, .017)):
        joints = (.930, .800, ends[-1] + .02) if name == "trail" else (.930, .850, ends[-1] + .02)
        cloth.strip(name, [spot(turn, z, out) for z in joints])
        for i, z in enumerate(ends):
            at = spot(turn + lean * i / 2, z, out)
            across = Vector((math.cos(math.radians(turn)), -math.sin(math.radians(turn)), 0)) * (wide * (.8 + .1 * i))
            for side, way in (("a", 1), ("b", -1)):
                low = z - (.030 if i == len(ends) - 1 and side == "a" else 0)
                for suffix, back in (("", 0), ("_in", -.004)):
                    cloth.add(f"{name}{i}{side}{suffix}", spot(turn + lean * i / 2, low, out + back) + across * way + Vector((0, .004 * (-1) ** i * way, 0)), held(turn, low, name, joints), .002 * i)
        for i in range(len(ends) - 1):
            middle = sum((cloth.points[f"{name}{r}{s}{x}"] for r in (i, i + 1) for s in "ab" for x in ("", "_in")), Vector()) / 8
            for one, two in (("a", "b"), ("a_in", "b_in"), ("a", "a_in"), ("b", "b_in")):
                cloth.face([f"{name}{i}{one}", f"{name}{i}{two}", f"{name}{i + 1}{two}", f"{name}{i + 1}{one}"], SASH, middle)
        last = f"{name}{len(ends) - 1}"
        cloth.face([last + "a", last + "b", last + "b_in", last + "a_in"], SASH, middle)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edge = [cloth.points[f"neck{i}"].copy() for i in range(6)]
    cape, sleeve_end = core["capehem"], core["under5"]
    elbow, wrist = np.array(body.ELBOW), np.array(core["wrap1"])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        front, back, trunk = n[:, 1] > .40, n[:, 1] < -.40, side < .215
        turn = np.degrees(np.arctan2(p[:, 0], forward))
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        weave = threads(np.abs(column), deep, row)

        # The tunic: heavy cloth in deep folds, torn and mended.
        tone = 3 + shade - weave
        hung = z < 1.0
        far = np.full(len(p), 1.0)
        for own, (columns, hem) in torn.items():
            at = turn if own == "front" else np.mod(turn, 360)
            here = hung & ((forward > 0) == (own == "front"))
            far = np.where(here, z - np.interp(at, columns, hem), far)
            fold = np.abs(np.mod((at - columns[0]) / 14.5, 2) - 1)  # 1 on a ridge.
            tone = np.where(here & (fold > .84) & (z < .93), 4, np.where(here & (fold < .14) & (z < .95), 1, np.where(here & (fold < .30) & (z < .90), 2, tone)))
        sleeves = ~trunk & (z > 1.1) & (z < 1.36)
        down = np.linalg.norm(q - np.array(cape), axis=1)
        far = np.where(sleeves & (z < 1.30), np.maximum(z - 1.195 - .16 * (side - .22), 0), far)
        creased = slashes(q, trunk & front & (z < 1.36), (((.165, 1.330), (.105, 1.255)), ((.178, 1.270), (.120, 1.190)), ((.060, 1.170), (.075, 1.085)), ((.120, 1.150), (.112, 1.080)), ((.018, 1.140), (.022, 1.078))), .0055)
        creased |= slashes(q, trunk & back & (z < 1.40), (((.150, 1.350), (.085, 1.270)), ((.172, 1.275), (.110, 1.185)), ((.050, 1.180), (.055, 1.080)), ((.115, 1.150), (.105, 1.080)), ((.020, 1.330), (.030, 1.210))), .0055)
        creased |= sleeves & (np.mod(np.round(turn / 9), 3) == 0) & (z < 1.33) & (chance(np.round(turn / 9), 3) > .35)
        tone = np.where(creased, 1, tone)
        tone = np.where((np.abs(z - 1.074) < .008) & (stuff == TUNIC), 1, tone)  # In under the sash.
        # Tears on one side only, each with a lit edge, and a patch sewn on.
        cuts = (((.062, 1.262), (.088, 1.236)), ((-.150, 1.225), (-.118, 1.200)), ((-.095, .840), (-.060, .815)), ((.100, .760), (.118, .725)))
        cut = slashes(p, front, cuts) | slashes(p, back, (((.080, 1.300), (.118, 1.262)), ((-.100, 1.180), (-.070, 1.150)), ((.045, .800), (.080, .770))))
        lit = slashes(p + (0, 0, .008), front, cuts, .004)
        tone = np.where(lit, 5, tone)
        tone = np.where(cut, 0, tone)
        for x, high, wide, tall, facing in ((-.110, 1.140, .030, .026, front), (-.045, .705, .030, .034, front), (.085, 1.215, .036, .034, back)):
            off = np.maximum(np.abs(p[:, 0] - x) / wide, np.abs(z - high) / tall)
            patch = facing & (off < 1)
            tone = np.where(patch, 4 - weave, tone)
            tone = np.where(facing & (np.abs(off - 1) < .13) & (np.mod(u + v, 3) != 0), 0, tone)
        band = plate_edge(q, list(zip(edge, edge[1:]))) < .012
        tone = np.where(band & (z > 1.29), 1 + (np.mod(u + v, 3) == 0) * 2, tone)
        tone = np.where(far < .010 + .012 * chance(u, 7), 1, tone)  # Frayed.
        dirty = (stuff == TUNIC) & grime(p, far) & (far < .09)
        result = np.where(dirty[:, None], dye(RAGS_DIRT, np.clip(tone, 0, 3)), dye(RAGS, tone))
        result = np.where((stuff == LINING)[:, None], dye(RAGS, (z > .80) * 0 + (chance(u, v) > .9)), result)

        # The undershirt: old linen, stained, with holes and stitches.
        tone = 4 + shade - weave
        tone = np.where((chance(np.floor(u / 3), np.floor(v / 2)) > .88), tone - 1, tone)
        hem = np.interp(np.mod(turn, 360), [k * 18 for k in range(21)], shirt + shirt[:1])
        end = np.where(hung, z - hem, np.where(side > .2, np.maximum(z - sleeve_end.z + .012, 0), 1))
        bunch = (side > .2) & (np.mod(np.round((z + forward * .3) * 60), 4) == 0) & (chance(np.floor(u / 5), np.round(z * 15)) > .3)
        tone = np.where(bunch, 2, tone)
        tone = np.where(hung & (np.mod(np.round(np.mod(turn, 360) / 9), 2) == 0) & (z < .93), tone - 1, tone)
        tone = np.where(end < .008 + .010 * chance(u, 5), 1, tone)
        near = plate_edge(q, list(zip(edge, edge[1:])))
        tone = np.where(trunk & (z > 1.25) & (near < .020), 2, tone)  # In the shade of the tunic.
        tone = np.where(trunk & (z > 1.25) & front & (np.abs(column) < 1) & (near > .02), 2, tone)
        filthy = grime(p, end, .06) & (end < .07)
        linen = np.where(filthy[:, None], dye(RAGS_DIRT, np.clip(tone, 1, 3)), dye(OLD_LINEN, tone))
        result = np.where((stuff == SHIRT)[:, None], linen, result)

        # The sash, wrung into folds along it.
        ends = (p[:, 0] > .012) & (z < 1.0) & (n[:, 1] > .2)
        along = np.where(z < .955, np.mod(column + np.floor(row / 9), 4), np.mod(row + np.floor((column + deep) / 9), 4))
        tone = 2 + (n[:, 2] > .3) - (n[:, 2] < -.3) - (along == 0) + (along == 2)
        tone = np.where((z < .780) & (chance(u, v) > .8), tone - 1, tone)
        result = np.where((stuff == SASH)[:, None], dye(RAGS_SASH, tone), result)
        # Gloves: wrapped at the wrist with a strap, worn over the knuckles.
        tone = 2 + (n[:, 0] * np.sign(p[:, 0]) > .5) - (n[:, 2] < -.5)
        tone = np.where(np.mod(row + np.floor(deep / 3), 5) == 0, 1, tone)
        height = (q - elbow) @ (wrist - elbow) / ((wrist - elbow) @ (wrist - elbow))
        tone = np.where((stuff == GLOVE) & (z < .800), 0, tone)
        result = np.where((stuff == GLOVE)[:, None], dye(RAG_WRAPS, tone), result)
        result = np.where(((stuff == GLOVE) & (np.abs(height - .93) < .032))[:, None], dye(LEATHER, 2 + (np.mod(u, 5) == 0)), result)
        return np.where((stuff == LACE)[:, None], dye(LEATHER, np.full(len(p), 2)), result)

    return cloth.result(paint)


def ragged_trousers():
    """Patched trousers tucked into soft boots of wrapped rags, whose torn tops hang down over the shins."""
    legs = [("hem", .765, (.116, .000), .099, .112, body.THIGH),
            ("thigh", .640, (.128, -.002), .086, .101, body.THIGH),
            ("over", .556, (.139, .002), .076, .090, body.THIGH),
            ("knee", .508, (.144, .006), .073, .086, KNEE_WEIGHTS),
            ("under", .462, (.147, -.006), .081, .094, body.SHIN),
            ("bunch", .422, (.149, -.014), .087, .100, body.SHIN),
            ("tuck", .398, (.151, -.020), .075, .087, body.SHIN),
            ("calf", .335, (.156, -.038), .078, .091, body.SHIN)]
    folds = [(.262, .075, .086, .006, 90, ()), (.226, .081, .092, .012, 60, (("d", -.06), ("a", .05))), (.206, .070, .079, .012, 60, ()),
             (.176, .079, .090, .014, 230, (("b", -.05), ("e", .05))), (.158, .068, .078, .012, 230, ()),
             (.132, .076, .087, .008, 20, (("g", .05), ("d", .04))), (.112, .067, .077, .006, 90, ())]
    drop = (.300, .340, .275, .325, .345, .262, .330, .290, .345, .310, .268, .335, .305, .350)
    points, polygons, _, boots, weights = trousers(legs, folds, None)

    # The tops of the boots, folded over.
    count, first = len(drop), len(points)
    for z, wide, deep, middle in ((.402, .072, .084, (.151, -.020)), (.418, .089, .101, (.151, -.020)), (.408, .092, .104, (.151, -.021)), (.360, .091, .103, (.153, -.030)), (None, .092, .104, (.156, -.038)), (None, .088, .100, (.156, -.038)), (.360, .087, .099, (.153, -.030))):
        for i in range(count):
            turn = math.radians(i * 360 / count)
            ruffle = 1 + (.05 if i % 2 else -.03) * (z is None or z < .40)
            points.append(Vector((middle[0] + math.cos(turn) * wide * ruffle, middle[1] + math.sin(turn) * deep * ruffle, z or drop[i])))
            weights.append(body.SHIN)
    for r in range(6):
        for i in range(count):
            j = (i + 1) % count
            polygons.append(tuple(first + k for k in ((r + 1) * count + i, (r + 1) * count + j, r * count + j, r * count + i)))
            boots.append(True)

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across, right = np.where(p[:, 0] < 0, -1, 1) * n[:, 0], p[:, 0] > 0
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
        face = np.argmax(np.abs(n), axis=1)
        u = np.where(face == 0, deep, column)
        q = np.stack([side, forward, z], 1)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        weave = threads(column, deep, row)
        within = lambda v, low, high: (v > low) & (v < high)

        tone = 3 - weave + (n[:, 2] > .3) - (n[:, 2] < -.25)
        creased = slashes(q, front, (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.150, .640), (.200, .610)), ((.085, .492), (.150, .470)), ((.110, .455), (.190, .432)), ((.150, .478), (.205, .460))), .006)
        creased |= slashes(q, back, (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452)), ((.120, .700), (.180, .660))), .006)
        creased |= outside & (deep == 0) & within(z, .43, .955) | (column == 0) & within(z, .84, .955)
        creased |= within(z, .405, .450) & (np.mod(column + deep, 6) == 0)
        tone = np.where(creased, 1, tone)
        cuts = (((.150, .720), (.185, .700)), ((.110, .600), (.135, .580)), ((-.160, .545), (-.120, .530)), ((-.095, .690), (-.075, .655)))
        tone = np.where(slashes(p + (0, 0, .008), front, cuts, .004), 4, tone)
        tone = np.where(slashes(p, front, cuts), 0, tone)
        # Patches sewn on: his right knee, his left thigh, and the seat.
        for x, high, wide, tall, facing in ((.146, .515, .042, .042, front), (-.110, .745, .034, .036, front), (.085, .840, .040, .040, back), (-.150, .480, .036, .040, back)):
            off = np.maximum(np.abs(p[:, 0] - x) / wide, np.abs(z - high) / tall)
            tone = np.where(facing & (off < 1), 5 - weave, tone)
            tone = np.where(facing & (np.abs(off - 1) < .12) & (np.mod(u + row, 3) != 0), 0, tone)
        tone = np.where(z > .958, 2 - (np.mod(column + deep, 4) == 0), tone)
        dirty = grime(p, z - .40, .20) & (z < .60)
        cloth = np.where(dirty[:, None], dye(RAGS_DIRT, np.clip(tone, 0, 3)), dye(PANTS, tone))
        # Rags tied round his left thigh.
        slant = z - .632 + .12 * (side - .13) * np.sign(n[:, 1])
        for shift in (0, .036):
            tied = ~right & (np.abs(slant - shift) < .015)
            cloth = np.where(tied[:, None], dye(RAGS_SASH, 2 - (np.abs(slant - shift) > .010) + (np.mod(u + row, 7) == 0)), cloth)

        # The boots: strips wound round, crossing each other, and a sole.
        wound = np.mod(np.round((z + .25 * (side - .16) * np.where(n[:, 1] > 0, 1, -1)) * DENSITY), 7)
        hide = 2 + (n[:, 2] > .3) - (n[:, 2] < -.3)
        hide = np.where((wound == 0) & (z < .27) & (z > .03), 0, np.where((wound == 1) & (z < .27) & (z > .03), 3, hide))
        flap = boot & (z > .20)
        turned = np.mod(np.degrees(np.arctan2(forward + .030, side - .153)), 360) / 360 * count
        torn = np.interp(turned, range(count + 1), drop + drop[:1])
        hide = np.where(flap, 2 + (np.mod(np.round(turned), 2) == 1) - (chance(np.floor(turned * 4), 2) > .75), hide)
        hide = np.where(flap & (z - torn < .012), 1, hide)
        hide = np.where(flap & (z > .404), 4, hide)
        hide = np.where(z < .0245, 0, hide)
        shoes = dye(RAG_WRAPS, hide)
        muddy = grime(p, z - .02, .07) & (z < .09) & (z > .0245)
        shoes = np.where(muddy[:, None], dye(RAGS_DIRT, np.clip(hide - 1, 0, 2)), shoes)
        return np.where((boot | (z < .400))[:, None], shoes, cloth)

    def tie(cloth):
        """A strip of rag, knotted in front. Flat, because his tunic is tight there."""
        high_waist(cloth, 0, 1, None, 1.006, .010, 1.022, .0045, .003)
        wide, out = Vector((1, 0, 0)), Vector((0, 1, 0))
        ribbon(cloth, "knot", 1, [(waist(0, 1.006 + up, by), wide * .010, out) for up, by in ((.013, .006), (.008, .009), (-.008, .009), (-.013, .006))], waist_weight(1.006))
        for name, x, low in (("long", .010, .942), ("short", -.011, .958)):
            ends = [waist(0, z, by) + wide * x * more for z, by, more in ((.998, .009, .6), (.975, .014, 1.2), (low, .0165, 1.7))]
            ribbon(cloth, name, 1, [(at, wide * .007, out) for at in ends], [waist_weight(at.z) for at in ends], .003)

    def rag(p, n, stuff, edges):
        column, deep, row = (np.floor(v * DENSITY + .5) for v in p.T)
        return dye(RAGS_SASH, 2 + (n[:, 2] > .3) - (n[:, 2] < -.3) - (np.mod(column + deep + row * 2, 7) == 0) - (plate_edge(p, edges[1]) < .003))

    return with_waist((points, polygons, paint, boots, weights), tie, rag)


def kilt():
    """One long tartan cloth wrapped round him in layers: gathered behind, folded across the front, drawn up and tied at his left hip.
    A single pelt goes round the waist over it and hangs down in front, under two thick belts, up to his navel. The same fur on his shins, bound with leather straps, over soft
    leather shoes.
    His knees are bare, so it hides nothing."""
    cloth = Cloth()
    INNER, BACK, OVER, TUCK, LINING, FUR, STRAP, BUCKLE, SHOE, CROSSED = range(10)
    HIPS = {"hips": 1}
    half = [Vector(v) for v in body.verts]
    lower = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "thigh", "knee", "shin", "foot"} for v in f)]
    figure = BVHTree.FromPolygons(half + [Vector((-v.x, v.y, v.z)) for v in half], lower + [tuple(v + len(half) for v in reversed(f)) for f in lower])
    leg = BVHTree.FromPolygons(half, lower)

    # Fur round his shins, folded over below the knee.
    AXIS = ((.09, .177, -.045), (.150, .170, -.052), (.250, .155, -.055), (.360, .150, -.052), (.460, .145, -.012))
    shin = lambda z: [np.interp(z, [a[0] for a in AXIS], [a[k] for a in AXIS]) for k in (1, 2)]

    def on_shin(name, turn, z, out):
        """Over the skin of his shin, by degrees. As far out as the skin gets anywhere near here, so that none of its corners stick out."""
        way, middle = Vector((math.cos(math.radians(turn)), math.sin(math.radians(turn)), 0)), Vector((*map(float, shin(z)), z))
        beside = [(leg.ray_cast(middle + Vector((0, 0, up)), Matrix.Rotation(math.radians(by), 3, "Z") @ way)[3] or 0) * math.cos(math.radians(by)) for by in (-20, -10, 0, 10, 20) for up in (-.012, 0, .012)]
        at = middle + way * (max(beside) + out)
        cloth.add(name, (max(at.x, .004), at.y, at.z), body.SHIN)

    count = 14
    cuff = [.392 + (.020 if i % 2 else 0) + .006 * math.sin(i * 2.4) for i in range(count)]
    rows = [(None, .004), (None, .013), (.428, .017), (.448, .015), (.460, .007), (.452, -.004)], [(.430, .008), (.400, .009), (.370, .008), (.345, .008), (.320, .008), (.270, .006), (.220, .005), (.170, .005), (.132, .005), (.106, .006)]
    for title, own in zip(("cuff", "shin"), rows):
        for r, (z, out) in enumerate(own):
            for i in range(count):
                on_shin(f"{title}{r}_{i}", i * 360 / count, z or cuff[i] + (.012 if r == 0 else 0), out + (.003 if title == "shin" and (i + r) % 2 else 0))
        for r in range(len(own) - 1):
            for i in range(count):
                j = (i + 1) % count
                z = cloth.points[f"{title}{r}_{i}"].z
                cloth.face(f"{title}{r}_{i} {title}{r}_{j} {title}{r + 1}_{j} {title}{r + 1}_{i}", FUR, (*map(float, shin(z)), z if 0 < r < 4 or title == "shin" else 2 if r == 0 else 0))
    # Two straps wound down over it in opposite directions from behind, so that they cross in Xs.
    # They fall steeply across the front, and hardly at all behind.
    TOP, PITCH, WIDE, TURNS = .388, .100, .0115, 2.75
    fallen = lambda share: np.interp(share, (0, .25, .75, 1), (0, .006, .094, PITCH))  # By how much of a turn it is from behind.
    steps = int(TURNS * count)
    for title, way, stuff, more in (("wound", 1, STRAP, 0), ("crossed", -1, CROSSED, .004)):
        for k in range(steps + 1):
            z = TOP - PITCH * (k // count) - float(fallen(k % count / count))
            for name, up, out in (("a", WIDE, .006), ("b", WIDE - .002, .017 + more), ("c", .002 - WIDE, .017 + more), ("d", -WIDE, .006)):
                on_shin(f"{title}{name}{k}", 270 + way * k * 360 / count, z + up, out)
        for k in range(steps):
            for high, low, z in (("a", "b", -.1), ("b", "c", 0), ("c", "d", .1)):
                at = cloth.points[f"{title}{high}{k}"].z
                cloth.face(f"{title}{high}{k} {title}{high}{k + 1} {title}{low}{k + 1} {title}{low}{k}", stuff, (*map(float, shin(at)), at + z))

    # The same shoes as under his trousers.
    points, polygons, _, shoes, weights = trousers([("hem", .765, (.116, 0), .1, .11, body.THIGH), ("calf", .345, (.155, -.036), .08, .09, body.SHIN)], [], None)
    for f, own in zip(polygons, shoes):
        if own:
            for i in f:
                if f"shoe{i}" not in cloth.points:
                    cloth.add(f"shoe{i}", points[i] if points[i].z > .01 else (*points[i].xy, -.004), weights[i])  # Just under his own soles.
            cloth.polygons.append([f"shoe{i}" for i in f])
            cloth.stuff.append(SHOE)
    cloth.clear(SHOE, .012, .10, .002, arms=False)
    cloth.mirror()

    LEVELS = ((1.127, .152, .142, .084), (1.030, .156, .144, .084), (.990, .170, .138, .112), (.950, .174, .142, .124), (.900, .194, .145, .134), (.830, .218, .146, .138), (.740, .225, .144, .138), (.650, .226, .144, .140), (.450, .230, .146, .152))

    def spot(turn, z, out=0.0):
        """Round his hips, by degrees from the front: close to the skin, and boxier than an ellipse."""
        wide, front, back = (np.interp(z, [level[0] for level in LEVELS][::-1], [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        boxy = float(np.interp(z, (.74, .88), (2.6, 2.2)))
        size = (abs(s)**boxy + abs(c)**boxy)**(-1 / boxy)
        at, way = Vector((s * size * wide, c * size * (front if c > 0 else back), 0)), Vector((s, c, 0))
        near = figure.ray_cast(Vector((0, 0, z)) + at.normalized(), -at.normalized())[0] if z > .80 else None
        if near and near.to_2d().length + .004 > at.length:
            at = at.normalized() * (near.to_2d().length + .004)
        return at + way * out + Vector((0, 0, z))

    # One stiff length for each strip, like the tunic's. Their own names, because the skirt of a tunic can hang over them.
    JOINTS = (.905, .615)

    def held(turn, z):
        if z > .950:
            spine = float(np.interp(z, (.962, 1.017, 1.127), (.15, .55, 1)))  # Like the skin there.
            return {"hips": 1 - spine, "spine": spine}
        loose = float(np.interp(z, (.850, .915), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            if own * loose > .001:
                result[f"skirtkilt{strip}_0"] = own * loose
        return result

    for k in range(10):
        cloth.strip(f"skirtkilt{k}", [spot(k * 36, z) for z in JOINTS])

    # The layers of the cloth, each as (turn, how low it hangs there, how far out it folds), from the inside out.
    def layer(name, stuff, columns, top, out, rows=5, closed=False):
        count = len(columns)
        for r in range(rows + 1):
            for c, (turn, hem, fold) in enumerate(columns):
                t = r / rows
                z = top + (hem - top) * t
                sway = float(np.interp(z, (.50, .80), (.008, 0)))
                more = out * min(1, .35 + t * 1.6) + fold * min(1, t * 1.6)  # Flat where the belt holds it.
                cloth.add(f"{name}{r}_{c}", spot(turn, z, more), held(turn, z), sway)
                cloth.add(f"{name}{r}_{c}_in", spot(turn, z, more - (.003 if r else .012)), held(turn, z), sway)
        for c in range(count if closed else count - 1):
            d = (c + 1) % count
            for r in range(rows):
                q = [f"{name}{r}_{c}", f"{name}{r}_{d}", f"{name}{r + 1}_{d}", f"{name}{r + 1}_{c}"]
                z = cloth.points[q[3]].z
                q = q if columns[c][2] > columns[d][2] else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, z))
                    if z < .84:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, z), True)
            cloth.face([f"{name}{rows}_{c}", f"{name}{rows}_{d}", f"{name}{rows}_{d}_in", f"{name}{rows}_{c}_in"], stuff, (0, 0, 2))
            cloth.face([f"{name}0_{c}", f"{name}0_{d}", f"{name}0_{d}_in", f"{name}0_{c}_in"], stuff, (0, 0, 0))
        for c, beside in () if closed else ((0, 1), (count - 1, count - 2)):
            for r in range(rows):
                cloth.face([f"{name}{r}_{c}", f"{name}{r + 1}_{c}", f"{name}{r + 1}_{c}_in", f"{name}{r}_{c}_in"], stuff, cloth.points[f"{name}{r}_{beside}"])

    inner = [(turn, .562 + .008 * math.sin(turn * .11), .004 * math.sin(turn * .16)) for turn in range(-120, 121, 15)]
    # Behind, the cloth is gathered into knife pleats, and hangs lower than in front.
    behind = [(turn + (4 if k % 2 else 0), float(np.interp(abs(turn - 180), (0, 60, 105), (.480, .500, .585))) + (.007 if k % 2 else 0), .017 if k % 2 else .001) for k, turn in enumerate(range(76, 285, 8))]
    # In front, the end goes over from his right thigh, and its lower edge is drawn up to the left hip.
    front = [(-70, .860, .002), (-61, .822, .010), (-52, .785, .003), (-42, .742, .010), (-31, .700, .003), (-19, .660, .008), (-6, .628, .001), (8, .604, .005), (22, .588, .001), (36, .578, .006), (50, .570, .001), (62, .560, .010)]
    # The top end is folded down over that at his right hip, and what is left of the cloth falls from the knot at the left one.
    fold = [(6, .850, .001), (18, .806, .006), (31, .762, .002), (45, .722, .012), (59, .690, .003), (73, .662, .014), (87, .676, .003), (101, .716, .013), (115, .770, .003), (128, .840, .002)]
    fall = [(-50, .830, .002), (-59, .735, .022), (-67, .760, .003), (-76, .640, .030), (-85, .668, .005), (-95, .555, .030), (-105, .610, .005), (-115, .690, .022), (-127, .810, .002)]
    layer("inner", INNER, inner, .985, 0)
    layer("back", BACK, behind, .990, .002, 6)
    layer("over", OVER, front, .985, .006)
    layer("fall", TUCK, fall, .925, .008)
    layer("fold", TUCK, fold, .925, .010, 4)
    # The knot that holds it up.
    knot = spot(-58, .858, .022)
    away, aside = Vector((knot.x, knot.y, 0)).normalized(), Vector((-knot.y, knot.x, 0)).normalized()
    for name, at in {"n": Vector((0, 0, .026)), "e": aside * .028 + Vector((0, 0, .006)), "s": Vector((0, 0, -.028)), "w": aside * -.028 - Vector((0, 0, .004)), "out": away * .018}.items():
        cloth.add("knot_" + name, knot + at, held(-60, .868))
    for a, b in zip("nesw", "eswn"):
        cloth.face([f"knot_{a}", f"knot_{b}", "knot_out"], TUCK, knot - away * .03)

    # The pelt: all the way round under the belt, with a ragged edge, and longer in front.
    TUFTS = 44
    pelt = []
    for c in range(TUFTS):
        turn = c * 360 / TUFTS
        off = abs((turn + 180) % 360 - 180)
        pelt.append(float(np.interp(off, (0, 9, 18, 28, 40, 60, 180), (.715, .735, .775, .825, .868, .884, .880))) + (.016 if c % 2 else 0) + .006 * math.sin(c * 2.4))
    for c, hem in enumerate(pelt):
        turn = c * 360 / TUFTS
        below = lambda t: .922 + (hem - .922) * t
        top = 1.048 + (.009 if c % 2 else 0)
        for r, (z, out) in enumerate(((top - .012, -.002), (top, .004), (1.037, .003), (.999, .003), (.984, .009), (.968, .005), (.922, .006), (below(.35), .014), (below(.75), .017), (hem, .014), (hem + .012, .007))):
            cloth.add(f"pelt{r}_{c}", spot(turn, z, out + (.003 if c % 2 else 0)), held(turn, z), float(np.interp(z, (.72, .86), (.006, 0))))
    for c in range(TUFTS):
        d = (c + 1) % TUFTS
        for r in range(10):
            cloth.face(f"pelt{r}_{c} pelt{r}_{d} pelt{r + 1}_{d} pelt{r + 1}_{c}", FUR, (0, 0, .5 if r == 0 else 2 if r == 9 else cloth.points[f"pelt{r + 1}_{c}"].z))

    # Two thick belts over it, each with a big open buckle, one to either side.
    BELTS = ((.948, .022, .036), (1.018, .021, -.040))
    for b, (middle, half_wide, x) in enumerate(BELTS):
        for r, (up, out) in enumerate(((half_wide + .001, .003), (half_wide, .010), (-half_wide, .010), (-half_wide - .001, .003))):
            for k in range(24):
                cloth.add(f"belt{b}{r}_{k}", spot(k * 15, middle + up, out), held(k * 15, middle + up))
        for r in range(3):
            for k in range(24):
                j = (k + 1) % 24
                cloth.face(f"belt{b}{r}_{k} belt{b}{r}_{j} belt{b}{r + 1}_{j} belt{b}{r + 1}_{k}", STRAP, (0, 0, middle + (-.15, 0, .15)[r]))

        def on_belt(name, across, up, out):
            at = spot(math.degrees(math.atan2(x + across, .150)), middle, .010 + out)
            cloth.add(name, (x + across, at.y, middle + up), held(0, middle))

        for ring, wide, tall, out in (("base", .046, .037, -.006), ("rim", .046, .037, .004), ("lip", .029, .022, .005), ("hole", .029, .022, -.003)):
            for i, (across, up) in enumerate(((-1, .6), (-.7, 1), (.7, 1), (1, .6), (1, -.6), (.7, -1), (-.7, -1), (-1, -.6))):
                on_belt(f"{ring}{b}_{i}", across * wide, up * tall, out)
        ahead = cloth.points[f"rim{b}_1"].lerp(cloth.points[f"rim{b}_2"], .5).y - .004
        for i in range(8):
            k = (i + 1) % 8
            cloth.face(f"base{b}_{i} base{b}_{k} rim{b}_{k} rim{b}_{i}", BUCKLE, (x, ahead, middle))
            cloth.face(f"rim{b}_{i} rim{b}_{k} lip{b}_{k} lip{b}_{i}", BUCKLE, (0, 0, middle))
            cloth.face(f"lip{b}_{i} lip{b}_{k} hole{b}_{k} hole{b}_{i}", BUCKLE, (x, ahead, middle), True)
        for name, across, thick in (("a", -.033, .0055), ("b", .037, .0045)):
            on_belt(f"prong{b}_{name}0", across, thick, .007)
            on_belt(f"prong{b}_{name}1", across, -thick, .007)
        cloth.face(f"prong{b}_a0 prong{b}_b0 prong{b}_b1 prong{b}_a1", BUCKLE, (0, 0, middle))

    def paint(p, n, stuff):
        forward, z = p[:, 1], p[:, 2]
        side = np.abs(p[:, 0])
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        u = np.where(np.argmax(np.abs(n), axis=1) == 0, deep, column)
        turn = np.mod(np.degrees(np.arctan2(p[:, 0], forward)), 360)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        swatch = np.array([rgb(c) for c in KILT], float)

        # The tartan: broad dark bands both ways, darkest where they cross, with a pale and a bright line between them.
        def tartan(a, b):
            a, b = np.mod(a, 16), np.mod(b, 16)
            band = lambda v: ((v < 5) | (v >= 8) & (v < 9.2)).astype(int)
            line = lambda v, at: (v >= at) & (v < at + 1.02)
            result = swatch[2 - band(a) - band(b)]
            for at, tone in ((2, 4), (12, 3)):
                for v, other in ((a, b), (b, a)):
                    worn = line(v, at)[:, None]
                    result = np.where(worn, swatch[tone] * np.where(band(other), .72, 1)[:, None], result)
            return result

        way = np.mod(turn + 180, 360) - 180  # From -180 to 180, and 0 in front.
        a, b = turn / 360 * 160 + 6, row + 3.0
        fray = lambda hem: np.where(z - hem < .008, 1.30, np.where(z - hem < .017, .60, 1))  # A lit, rolled edge.
        under = lambda hem, where: np.where(where & (z < hem) & (z > hem - .034), .50, 1)  # In the shade of the layer above.
        low = lambda columns: np.interp(way, *zip(*sorted((c[0], c[1]) for c in columns)))

        # Under the others: plain, and dark in the shade of what hangs over it.
        edge = low(front)
        light = under(edge, way > -72) * under(low(fall), way < -48) * np.where(np.abs(np.mod(way + z * 40, 26) - 13) < 1.4, .72, 1)
        result = tartan(a, b) * (light * fray(low(inner)))[:, None]
        # Behind: knife pleats, dark on the side that goes in under the next.
        step = np.mod(turn - 76, 16)
        light = np.where(step < 3, .52, np.where((step > 10) & (step < 13.5), 1.12, .90)) * np.where(z > .86, .85, 1)
        hem = np.interp(turn, [c[0] for c in behind], [c[1] for c in behind])
        result = np.where((stuff == BACK)[:, None], tartan(a + 5, b + 4) * (light * fray(hem))[:, None], result)
        # Across the front: the cloth lies a little askew, with creases that fan out from the knot.
        pull = np.degrees(np.arctan2(.900 - z, (way + 66) * .0034))
        crease = np.mod(pull + 2, 15)
        light = np.where((crease < 2.4) & (way < 34) & (z < .88), .66, np.where((crease < 5) & (way < 26) & (z < .88), 1.13, 1))
        light = np.where((way > 57) & (z < .74), 1.25, light) * np.where((way > 53) & (way < 57), .62, 1) * under(low(fold), way > 6)
        result = np.where((stuff == OVER)[:, None], tartan(a + 3, b - np.round(way * .11) + 9) * (light * fray(edge))[:, None], result)
        # What hangs at his hips: turned on the bias, light on the folds and dark between them.
        ridges = np.zeros(len(p))
        for columns in (fall, fold):
            turns, folds = zip(*sorted((c[0], c[2]) for c in columns))
            here = (way >= turns[0] - 1) & (way <= turns[-1] + 1)
            ridges = np.where(here, np.interp(way, turns, folds) / max(folds), ridges)
        hem = np.where(way < 0, low(fall), low(fold))
        light = np.where(ridges > .75, 1.14, np.where(ridges < .32, .55, .88)) * fray(hem)
        tied = np.linalg.norm(p - np.array(knot), axis=1) < .036
        light = np.where(tied, np.where(np.mod(row + column, 4) == 0, .6, 1 + .15 * (n[:, 2] > 0)), light)
        result = np.where((stuff == TUCK)[:, None], tartan(a + 9, b + np.round(np.abs(way) * .30) + 2) * light[:, None], result)
        result = np.where((stuff == LINING)[:, None], tartan(a, b) * .42, result)

        # Fur: long tufts, each dark at the root and pale at the tip, darker down the sides.
        hair = np.where(z < .5, u, column)  # The tufts on his shins run down all the way round.
        tuft = np.floor((row + 8 * chance(hair, 3)) / 8)
        within = np.mod(row + np.floor(8 * chance(hair, 3)), 8)
        tone = 1 + (chance(hair, tuft) > .35) + (within < 3) + (chance(np.floor(hair / 2), tuft + 7) > .72) - (within == 7)
        end = np.interp(turn, [c * 360 / TUFTS for c in range(TUFTS + 1)], pelt + pelt[:1])
        # On his shins: dark beside the strap, which presses it in, and at the edge of the fold.
        middle = shin(z)
        around = np.mod(np.degrees(np.arctan2(forward - middle[1], side - middle[0])), 360) / 360
        straps = [np.abs(np.mod(TOP - fallen(np.mod(way * (around - .75), 1)) - z + PITCH / 2, PITCH) - PITCH / 2) for way in (1, -1)]
        beside = np.minimum(*straps)
        folded = np.interp(around * count, range(count + 1), cuff + cuff[:1])
        bound = (z < .5) & ((z < folded) & (beside < WIDE + .007) | (z > folded) & (z < folded + .012))
        tone = np.where(bound | (z > .5) & (z - end < .016), tone - 1, tone)
        tone = np.where((z < .926) & (z > .908) | (z < .998) & (z > .990) | (z > .969) & (z < .977), tone - 1, tone)  # Pressed in by the belt.
        result = np.where((stuff == FUR)[:, None], swatch[5 + np.clip(tone, 0, 4).astype(int)], result)

        # The belts: thick leather with a stitched line along both edges, and holes in front.
        upper = z > .984
        level = np.where(upper, np.abs(z - BELTS[1][0]), np.abs(z - BELTS[0][0]))
        tone = np.where(level > .0185, 1, 2 + (chance(np.floor(u / 5), 1) > .75))
        tone = np.where((level > .010) & (level < .0175) & (np.mod(u, 3) != 0), 4, tone)
        tone = np.where((level < .005) & (n[:, 1] > .5) & (np.where(upper, -1, 1) * p[:, 0] > .085) & (np.mod(column, 5) == 0), 0, tone)
        result = np.where((stuff == STRAP)[:, None], dye(LEATHER, tone - (n[:, 2] < -.5)), result)
        for own, far in zip((STRAP, CROSSED), straps):
            tone = np.where(far > WIDE - .004, 1, 2 + (chance(np.floor(around * 16), own) > .7))
            result = np.where(((stuff == own) & (z < .5))[:, None], dye(LEATHER, tone), result)
        # The buckles: worn brass, bright along the outside.
        outer = np.min([np.maximum(np.abs(p[:, 0] - x) / .046, np.abs(z - middle) / .037) for middle, _, x in BELTS], axis=0)
        tone = np.where((n[:, 1] > .5) & ((outer > .84) | (outer < .55)), 2, 1)
        tone = np.where((n[:, 2] < -.4) | (n[:, 1] < .2) & (n[:, 2] < .4), 0, tone)
        result = np.where((stuff == BUCKLE)[:, None], dye(BRASS, tone), result)

        # Shoes: soft dark leather, sewn round the toes, with a strap over the foot.
        tone = 2 + (n[:, 2] > .45) - (n[:, 2] < -.3) - (chance(np.floor(column / 3), np.floor(deep / 2)) > .85)
        seam = np.abs(np.hypot((side - .186) * 1.15, forward - .105) - .062) < .005
        tone = np.where(seam & (forward > .09) & (z > .035), np.where(np.mod(column + deep, 3) == 0, 3, 0), tone)
        shoe = dye(SHIN_RAGS, np.where(z < .0245, 0, tone))
        across = np.abs(forward - .052 + .25 * (side - .18))
        strap = (across < .015) & (z > .0245)
        shoe = np.where(strap[:, None], dye(LEATHER, np.where(across > .010, 1, 2)), shoe)
        result = np.where((stuff == SHOE)[:, None], shoe, result)
        return np.clip(result, 0, 255)

    return cloth.result(paint)


def gambeson():
    """A quilted gambeson set with small steel studs, open down the chest over a dark high-necked shirt. It is split in front below
    a belt with a pouch, and the shirt's skirt hangs out under it. Quilted leather gauntlets."""
    cloth = Cloth()
    QUILT, SHIRT, GLOVE, STRAP, POUCH, METAL, CORD, LINING = range(8)
    HIPS, CHEST, letters = {"hips": 1}, {"chest": 1}, "pqrstv"
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        near = near + (normal if normal.dot(near - inside(near)) > 0 else -normal) * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # The opening down the chest, and the shirt inside it, up to a standing collar.
    held_neck = {"chest": .75, "clavicle": .25}
    opening = (((0, .155, 1.235), {"chest": .7, "spine": .3}), ((.022, .155, 1.335), CHEST), ((.042, .13, 1.410), CHEST), ((.066, .066, 1.478), held_neck), ((.092, -.008, 1.512), held_neck), ((.068, -.084, 1.503), held_neck), ((0, -.104, 1.490), CHEST))
    top = ((0, .088, 1.476), (.022, .084, 1.481), (.043, .078, 1.490), (.075, .042, 1.514), (.086, -.008, 1.538), (.068, -.076, 1.542), (0, -.100, 1.538))
    for i, ((at, weight), high) in enumerate(zip(opening, top)):
        cloth.add(f"neck{i}", off_skin(*at, .020), weight)
        cloth.add(f"seam{i}", off_skin(*at, .008), weight)
        cloth.add(f"collar{i}", high, CHEST)
        cloth.add(f"throat{i}", Vector(high) - Vector((high[0], high[1] + .01, 0)).normalized() * .016 - Vector((0, 0, .012)), CHEST)
    for i in range(7):
        cloth.add(f"chest{i}", off_skin(*cloth.points[f"seam{i}"].lerp(cloth.points[f"collar{i}"], .5), .009), CHEST)
    for i in range(6):
        quad(f"neck{i} neck{i + 1} seam{i + 1} seam{i}", QUILT, cloth.points[f"neck{i}"] - Vector((0, 0, 1)))
        quad(f"seam{i} seam{i + 1} chest{i + 1} chest{i}", SHIRT, (0, -.01, 1.40))
        quad(f"chest{i} chest{i + 1} collar{i + 1} collar{i}", SHIRT, (0, -.01, 1.42))
        quad(f"collar{i} collar{i + 1} throat{i + 1} throat{i}", SHIRT, (0, 0, 0))

    # The shoulders move exactly like his skin.
    for name in "pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .013, "arm1s": .010, "clav2": .022, "arm1p": .024, "arm0q": .020}.get(name, .017)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    core = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None, outer=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out, more on the outside by `outer`."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * (by + outer * max(0, way.x * .8 + way.z * .4)), weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            centre = (core[high] + core[low]) / 2
            if low.endswith("in"):  # The edge of an opening, from below or from above.
                centre = core[high] + (Vector((-.1, 0, .3)) if low == "hemin" else Vector((.1, .03, -.3)))
            for a, b in zip(letters, letters[1:] + letters[:1]):
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, centre)

    ring("arm2", "arm2", .017)
    ring("wide", "arm3", .023, outer=.008)
    ring("hem", "arm3", .030, "arm4", .50, body.UPPER, .014)
    ring("hemin", "arm3", .010, "arm4", .46, body.UPPER)
    for line in """
neck1 neck2 arm1p pec1
neck2 neck3 clav2 arm1p
neck3 neck4 trap0 clav2
neck4 neck5 trap1 trap0
neck5 blade0 arm0t trap1
neck5 neck6 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, QUILT)
    sleeve(["arm2", "wide", "hem", "hemin"], QUILT)
    ring("shirt1", "arm3", .006)
    ring("shirt2", "arm3", .013, "arm4", .60, body.UPPER)
    ring("shirt3", "arm4", .008)
    ring("shirt4", "arm4", .015, "arm5", .50, body.FORE)
    ring("shirt5", "arm5", .006, "arm6", .30, body.FORE)
    sleeve(["shirt1", "shirt2", "shirt3", "shirt4", "shirt5"], SHIRT)

    # Gauntlets: his whole hand, let out a little, and a flared cuff.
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
                cloth.add("glove_" + called[v], let_out(called[v], .003 if "_" in called[v] else .006, lambda at: middles[own]), body.weights[v])
        quad(["glove_" + called[v] for v in f], GLOVE, middles[own])
    ring("cuffin", "arm5", .008, "arm6", .16, body.FORE)
    ring("cuff0", "arm5", .024, "arm6", .10, body.FORE)
    ring("cuff1", "arm5", .019, "arm6", .45, body.FORE)
    ring("cuff2", "arm5", .009, "arm6", .84, body.FORE)
    sleeve(["cuff0", "cuffin"], GLOVE)
    sleeve(["cuff0", "cuff1", "cuff2"], GLOVE)
    for a, b in zip(letters, letters[1:] + letters[:1]):
        quad(f"cuff2{a} cuff2{b} glove_arm6{b} glove_arm6{a}", GLOVE, core["cuff2"] + Vector((.008, .012, -.035)))

    # The trunk, close to him down to the belt.
    LEVELS = ((1.215, .194, .167, .128), (1.110, .178, .164, .114), (1.055, .176, .163, .114), (1.015, .172, .158, .110), (.975, .188, .163, .136),
              (.915, .206, .170, .160), (.850, .232, .172, .166), (.780, .238, .172, .170), (.700, .242, .174, .172), (.500, .250, .180, .180))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.6 + abs(c)**2.6)**(-1 / 2.6)
        return Vector((s * size * wide, c * size * (front if c > 0 else back), z)) + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.200, None), ("belly", 1.110, {"spine": .9, "hips": .1}), ("blouse", 1.045, {"spine": .5, "hips": .5}), ("tucked", 1.005, HIPS))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z)
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z), weight or body.weights[body.points[f"rib{i}"]])
    for line in ("neck0 neck1 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, QUILT, (.06, -.01, 1.25))
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", QUILT, (0, 0, cloth.points[low + "0"].z))
    cloth.clear(SHIRT, 1.24, 1.50, .005, arms=False)
    cloth.clear(QUILT, 1.24, 1.46, .007, arms=False)
    cloth.mirror()

    # Two cords tied across the opening, each with a knot and two ends.
    def strip(name, stuff, path, wide, weight):
        for i, p in enumerate(path):
            along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            across = Vector((along.z, 0, -along.x)).normalized() * wide
            cloth.add(f"{name}{i}a", p + across, weight)
            cloth.add(f"{name}{i}b", p - across, weight)
        for i in range(len(path) - 1):
            quad(f"{name}{i}a {name}{i}b {name}{i + 1}b {name}{i + 1}a", stuff, path[i] - Vector((0, 1, 0)))

    for number, own in enumerate(("neck1", "neck2")):
        edge = cloth.points[own] + Vector((.014, .004, 0))
        knot = Vector((0, edge.y + .003, edge.z - .004))
        strip(f"tie{number}", CORD, [edge, knot, Vector((-edge.x, edge.y, edge.z))], .0048, CHEST)
        for way in (1, -1):
            strip(f"end{number}{way}", CORD, [knot + Vector((0, .002, 0)), knot + Vector((way * .012, .005, -.046))], .0042, CHEST)

    # Below the belt: one stiff length for each of ten strips of bones, as in the ragged tunic.
    JOINTS = (.915, .625)

    def held(turn, z):
        if z > .950:
            return HIPS
        loose = float(np.interp(z, (.880, .950), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            if own * loose > .001:
                result[f"skirt{strip}_0"] = own * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])

    def hanging(name, stuff, count, levels, out, fold, gap=None):
        """gap: how far open it is in front at each height, in degrees to either side. None if it goes all the way round."""
        for i, z in enumerate(levels):
            for c in range(count):
                turn = c * 360 / count if gap is None else gap(z) + c * (360 - 2 * gap(z)) / (count - 1)
                more = out + (.5 if c % 2 else -.5) * float(np.interp(z, (.65, .92), (fold, 0)))
                sway = float(np.interp(z, (.60, .85), (.006, 0)))
                cloth.add(f"{name}{i}_{c}", spot(turn, z, more), held(turn, z), sway)
                cloth.add(f"{name}{i}_{c}_in", spot(turn, z, more - .006), held(turn, z), sway)
        for i in range(len(levels) - 1):
            for c in range(count if gap is None else count - 1):
                d = (c + 1) % count
                q = [f"{name}{i}_{c}", f"{name}{i}_{d}", f"{name}{i + 1}_{d}", f"{name}{i + 1}_{c}"]
                q = q if c % 2 else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, cloth.points[f[0]].z))
                    if levels[i] < .94:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, cloth.points[f[0]].z), True)
                if i == len(levels) - 2:
                    a, b = f"{name}{i + 1}_{c}", f"{name}{i + 1}_{d}"
                    cloth.face([a, b, b + "_in", a + "_in"], stuff, (0, 0, 2))
            for c, beside in () if gap is None else ((0, 1), (count - 1, count - 2)):
                a, b = f"{name}{i}_{c}", f"{name}{i + 1}_{c}"
                cloth.face([a, b, b + "_in", a + "_in"], stuff, cloth.points[f"{name}{i}_{beside}"])

    HEM, LOW = .728, .640
    split = lambda z: float(np.interp(z, (HEM, .960), (15, 2)))
    hanging("shirttail", SHIRT, 24, (1.000, .930, .860, .760, LOW), -.004, .014)
    hanging("skirts", QUILT, 24, (1.010, .940, .880, .800, HEM), .007, .003, split)

    # The belt, a ring for a buckle with the end of the belt hanging from it, and a pouch on his right hip.
    belt = [[spot(k * 20, z, .013) for k in range(18)] for z in (1.012, .972)]
    cloth.plate("belt", belt, HIPS, STRAP, lambda at: Vector((0, 0, at.z)), closed=True, lip=.014)
    ahead = spot(0, .990, .017)
    for name, size, out in (("outer", .025, .003), ("inner", .014, .004)):
        for k in range(8):
            c, s = math.cos(math.radians(k * 45)), math.sin(math.radians(k * 45))
            cloth.add(f"{name}{k}", ahead + Vector((c * size, out, s * size)), HIPS)
    for k in range(8):
        cloth.face(f"outer{k} outer{(k + 1) % 8} inner{(k + 1) % 8} inner{k}", METAL, (0, 0, .990))
    path = [spot(turn, z, out) for turn, z, out in ((-3, .984, .019), (-5, .925, .019), (-8, .860, .018), (-9, .800, .018))]
    for i, p in enumerate(path):
        for side, way in (("a", .012), ("b", -.012)):
            for suffix, back in (("", 0), ("_in", .005)):
                cloth.add(f"tail{i}{side}{suffix}", p + Vector((way, -back, 0)), held(-8, p.z), .001 * i)
    for i in range(3):
        middle = (path[i] + path[i + 1]) / 2 - Vector((0, .0025, 0))
        for one, two in (("a", "b"), ("a_in", "b_in"), ("a", "a_in"), ("b", "b_in")):
            cloth.face([f"tail{i}{one}", f"tail{i}{two}", f"tail{i + 1}{two}", f"tail{i + 1}{one}"], STRAP, middle)
    cloth.face("tail3a tail3b tail3b_in tail3a_in", STRAP, (path[2] + path[3]) / 2)
    TURN = 56
    out, aside = Vector((math.sin(math.radians(TURN)), math.cos(math.radians(TURN)), 0)), Vector((math.cos(math.radians(TURN)), -math.sin(math.radians(TURN)), 0))
    base = spot(TURN, .900, .006)
    bag = held(TURN, .890)
    for r, (z, wide, deep) in enumerate(((.965, .036, .012), (.950, .042, .030), (.905, .047, .038), (.862, .045, .034), (.850, .036, .022))):
        for c, (x, y) in enumerate(((-1, 0), (-.82, 1), (.82, 1), (1, 0))):
            cloth.add(f"bag{r}_{c}", Vector((base.x, base.y, z)) + aside * (x * wide) + out * (y * deep), bag)
    hub = Vector((base.x, base.y, .905))
    for r in range(4):
        for c in range(3):
            cloth.face(f"bag{r}_{c} bag{r}_{c + 1} bag{r + 1}_{c + 1} bag{r + 1}_{c}", POUCH, hub)
    cloth.face("bag0_0 bag0_1 bag0_2 bag0_3", POUCH, hub)
    cloth.face("bag4_0 bag4_1 bag4_2 bag4_3", POUCH, hub)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edge = [tuple(cloth.points[f"neck{i}"]) for i in range(7)]
    shoulder, elbow = np.array((.236, -.022, 1.40)), np.array(core["hem"])
    cuffs = [np.array(core[name]) for name in ("cuff0", "cuff2")]
    sleeve_end = float(np.linalg.norm(elbow - shoulder))

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u = np.where(face == 0, deep, column)
        q = np.stack([side, forward, z], 1)
        turn = np.mod(np.degrees(np.arctan2(p[:, 0], forward)), 360)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        front = n[:, 1] > .35

        # Quilting: narrow padded channels that run up and down the body, and along the sleeves.
        way = (elbow - shoulder) / sleeve_end
        along = (q - shoulder) @ way
        arm = (side > .222) & (z > 1.10) & (stuff == QUILT) & (along > -.02)
        off = q - shoulder - along[:, None] * way
        round_arm = np.degrees(np.arctan2(off[:, 1], off @ np.cross(way, (0, 1, 0)))) / 360 * 56 + 28
        s = np.where(z < 1.012, turn / 360 * 160, np.where(arm, round_arm, np.where(face == 0, deep + 64, np.abs(column) + 2)))
        up = np.where(arm, np.floor(along * DENSITY), row)
        channel = np.floor(np.mod(s, 4))
        tone = np.where(channel == 0, 2, np.where(channel == 2, 4, 3)) + np.minimum(shade, 0)
        tone = np.where((channel == 0) & (np.mod(up, 3) == 0), 1, tone)  # The stitches.
        rumpled = (chance(np.floor(s / 4), np.floor(up / 3)) > .86) & (channel != 0)
        tone = np.where(rumpled, tone - 1, tone)
        # Edges bound in the same cloth, and the seam down the middle under the opening.
        opened = plate_edge(q, list(zip(edge, edge[1:])))
        slit = np.minimum(turn, 360 - turn) - np.interp(z, (HEM, .960), (15, 2))
        bound = (opened < .011) | (z < HEM + .010) | (z < .965) & (slit < 3.2) | arm & (along > sleeve_end - .010)
        tone = np.where(bound, 4 + shade, tone)
        tone = np.where((opened > .011) & (opened < .018) | (z > HEM + .010) & (z < HEM + .018) | arm & (along < sleeve_end - .010) & (along > sleeve_end - .018), 1, tone)
        middle_seam = front & (np.abs(column) < 1) & (z > 1.01) & (z < 1.24)
        tone = np.where(middle_seam, 0, tone)
        tone = np.where((z > 1.012) & (z < 1.022) | (z < .972) & (z > .960), 1, tone)  # Pulled in by the belt.
        sewn = (z > 1.33) & (np.abs(side - .214) < .005)  # Where the sleeve joins.
        result = dye(GAMBESON, np.where(sewn, 1, tone))
        # Small round studs, staggered, each with a glint and a shadow.
        pair = np.floor(s / 12)
        across, down = np.floor(np.mod(s, 12)) - 5, np.mod(up + np.where(np.mod(pair, 2) == 0, 0, 6), 12) - 5
        clear = ~bound & ~sewn & ~middle_seam & (opened > .020) & (z > HEM + .022) & (np.abs(z - .990) > .030) & (~arm | (along < sleeve_end - .020)) & ((z > 1.0) | (slit > 6))
        stud = clear & (across >= 0) & (across < 2) & (down >= 0) & (down < 2)
        below = clear & (across >= 0) & (across < 3) & (down == -1)
        result = np.where((below & ~stud)[:, None], dye(GAMBESON, np.zeros(len(p))), result)
        result = np.where(stud[:, None], dye(GAMBESON_STEEL, np.where((across == 0) & (down == 1), 5, np.where((across == 1) & (down == 0), 2, 4))), result)
        # Clasps that close it below the opening.
        for high in (1.196, 1.090):
            clasp = front & (z > 1.0) & (side < .022) & (np.abs(z - high) < .0045)
            result = np.where(clasp[:, None], dye(GAMBESON_STEEL, 4 - (side < .005) * 2), result)

        # The shirt: dark wool, with woven stripes along its hem.
        tone = 2 + shade - threads(np.abs(column), deep, row)
        fold = np.abs(np.mod(turn / 15, 2) - 1)
        tone = np.where((z < .95) & (fold > .75), 1, np.where((z < .95) & (fold < .2), 3, tone))
        tone = np.where((side > .25) & (np.mod(np.round((z + forward * .3) * 60), 4) == 0) & (chance(np.floor(u / 5), np.round(z * 15)) > .3), 1, tone)
        tone = np.where((z < HEM + .004) & (z > HEM - .022) & ((turn > 17) & (turn < 343)), 0, tone)  # In the shade of the gambeson.
        tone = np.where((z > 1.2) & (opened < .016) & (side < .2), 0, tone)
        tone = np.where((z > 1.28) & (side < .005) & (n[:, 1] > .3), 1, tone)
        wool = dye(GAMBESON_DARK, tone)
        stripe = (z < .95) & (np.isin(row - np.floor(LOW * DENSITY + .5), (2, 5, 6)))
        wool = np.where(stripe[:, None], dye(GAMBESON_CORD, 1 + (np.mod(u, 3) == 0) - (fold > .75)), wool)
        result = np.where((stuff == SHIRT)[:, None], wool, result)
        result = np.where((stuff == LINING)[:, None], dye(GAMBESON_DARK, np.zeros(len(p))), result)

        # Gauntlets: plain hands, and cuffs quilted in diamonds with a rolled edge.
        t = (q - cuffs[0]) @ (cuffs[1] - cuffs[0]) / ((cuffs[1] - cuffs[0]) @ (cuffs[1] - cuffs[0]))
        creased = np.isin(row, (105, 98)) & (face != 2)
        tone = np.where(creased, 1, 2 + (n[:, 0] * np.sign(p[:, 0]) > .3)) - (n[:, 2] < -.6)
        length = np.floor(t * .125 * DENSITY)
        diamond = (np.mod(u + length, 6) == 0) | (np.mod(u - length, 6) == 0)
        tone = np.where(t < .97, np.where(diamond, 1, 2 + (n[:, 2] > .2)), tone)
        tone = np.where((t < .08) | (np.abs(t - .97) < .05), 3, tone)
        result = np.where((stuff == GLOVE)[:, None], dye(GAUNTLETS, tone), result)

        # Belt, pouch, buckle and cords.
        tone = np.where((z > .966) & (np.abs(z - .992) > .013), 1, 2)
        tone = np.where((z < .960) & (np.mod(row, 7) == 0), 0, tone) + (chance(np.floor(u / 5), 2) > .8)
        result = np.where((stuff == STRAP)[:, None], dye(GAMBESON_DARK, tone), result)
        flap = .886 + 1.6 * np.abs((p - np.array(base)) @ np.array(aside)) ** 2 * 4
        tone = np.where(z > flap, 3, 2) + np.minimum(shade, 0)
        tone = np.where(np.abs(z - flap) < .005, 1, np.where((np.abs(z - flap - .012) < .004) & (np.mod(u, 2) == 0), 4, tone))
        result = np.where((stuff == POUCH)[:, None], dye(GAUNTLETS, tone), result)
        button = np.linalg.norm((p - np.array(base)) @ np.array([aside, (0, 0, 1)]).T - (0, -.004), axis=1) < .008
        result = np.where(((stuff == POUCH) & button)[:, None], dye(GAMBESON_STEEL, np.full(len(p), 4)), result)
        result = np.where((stuff == METAL)[:, None], dye(GAMBESON_STEEL, 3 + (z > .990) * 2), result)
        return np.where((stuff == CORD)[:, None], dye(GAMBESON_CORD, 4 + (n[:, 2] > 0)), result)

    return cloth.result(paint)


def gambeson_breeches():
    """Dark breeches gathered below the knee, coloured wraps tied round the shins, and low pointed boots with a torn, turned-out top."""
    legs = [("hem", .765, (.116, .000), .102, .115, body.THIGH),
            ("thigh", .640, (.128, -.002), .092, .106, body.THIGH),
            ("over", .556, (.139, .002), .086, .100, body.THIGH),
            ("knee", .508, (.144, .006), .085, .098, KNEE_WEIGHTS),
            ("under", .462, (.147, -.006), .092, .104, body.SHIN),
            ("bunch", .430, (.149, -.014), .090, .102, body.SHIN),
            ("tuck", .410, (.151, -.020), .070, .083, body.SHIN),
            ("calf", .335, (.156, -.038), .076, .089, body.SHIN)]
    folds = [(.262, .070, .080, 0, 90, ()), (.200, .060, .070, 0, 90, ()), (.150, .054, .062, 0, 90, ())]
    points, polygons, _, boots, weights = trousers(legs, folds, None)
    count, first = 12, len(points)
    tips = (.196, .214, .200, .236, .204, .216, .192, .208, .190, .212, .194, .222)
    for up, wide, deep in ((.140, .054, .066), (.172, .062, .074), (None, .080, .092), (None, .077, .089), (.168, .054, .066)):
        for i in range(count):
            turn = math.radians(i * 360 / count)
            points.append(Vector((.171 + math.cos(turn) * wide, -.044 + math.sin(turn) * deep, up or tips[i])))
            weights.append(body.FOOT if up == .140 else {"foot": .5, "shin": .5})
    for r in range(4):
        for i in range(count):
            j = (i + 1) % count
            polygons.append(tuple(first + k for k in ((r + 1) * count + i, (r + 1) * count + j, r * count + j, r * count + i))[::-1])
            boots.append(True)

    def paint(p, n, soft, boot):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .35, n[:, 1] < -.35, across > .6
        u = np.where(np.argmax(np.abs(n), axis=1) == 0, deep, column)
        q = np.stack([side, forward, z], 1)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        within = lambda v, low, high: (v > low) & (v < high)

        # The breeches.
        tone = 2 - threads(column, deep, row) + (n[:, 2] > .3) - (n[:, 2] < -.3)
        creased = slashes(q, front, (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.150, .640), (.205, .610)), ((.080, .560), (.130, .530)), ((.105, .500), (.185, .480)), ((.120, .470), (.150, .440))), .006)
        creased |= slashes(q, back, (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452))), .006)
        creased |= outside & (deep == 0) & within(z, .45, .955) | (column == 0) & within(z, .84, .955) | within(z, .412, .448) & (np.mod(column + deep, 5) == 0)
        tone = np.where(creased, 0, tone)
        tone = np.where(slashes(p + (0, 0, .012), front, (((.105, .500), (.185, .480)), ((-.105, .500), (-.185, .480)), ((.150, .640), (.205, .610)), ((-.150, .640), (-.205, .610))), .005), 3, tone)
        tone = np.where(z > .958, 1 + (np.mod(column + deep, 4) == 0), tone)
        cloth = dye(GAMBESON_DARK, tone)

        # The wraps: strips of the same cloth as the gambeson, one over the other, tied with pale cord.
        wound = np.mod(np.round((z + .16 * (side - .16) * np.where(n[:, 1] > 0, 1, -1)) * DENSITY), 7)
        tone = np.where(wound == 0, 2, 3) - (z > .396) * 1 - threads(column, deep, row)
        wraps = dye(GAMBESON, tone)
        lines = (((.080, .372), (.240, .372)), ((.090, .286), (.240, .286)), ((.225, .364), (.095, .294)), ((.095, .278), (.225, .212)))
        rounds = (np.abs(z - .372) < .0055) | (np.abs(z - .286) < .0055)
        cord = rounds | slashes(q, front, lines, .0055)
        shadow = slashes(q + (0, 0, .009), front, lines, .005) | (np.abs(z - .363) < .004) | (np.abs(z - .277) < .004)
        wraps = np.where((shadow & ~cord)[:, None], dye(GAMBESON, np.ones(len(p))), wraps)
        wraps = np.where(cord[:, None], dye(GAMBESON_CORD, np.full(len(p), 5)), wraps)
        wraps = np.where((z < .185)[:, None], dye(GAMBESON_DARK, np.zeros(len(p))), wraps)  # Down in the boots.
        cloth = np.where((z < .409)[:, None], wraps, cloth)

        # The boots: black leather, a seam over the toes, a brown strap round the ankle, and a pale lining where the top turns out.
        hide = 1 + (n[:, 2] > .45) + ((soft[:, 2] > .5) & (z > .03)) - (soft[:, 2] < -.4)
        hide = np.where((column == 23) & (forward > .06) & (n[:, 2] > .3), 0, hide)
        hide = np.where((np.floor((forward - .115) * DENSITY + .5) == 0) & (z > .026), 0, hide)
        hide = np.where(z < .0245, 0, hide)
        shoes = dye(GAMBESON_DARK, hide)
        strap = (np.abs(z - .105 - .35 * np.minimum(forward, .03)) < .008) & (forward < .06) | (np.abs(forward - .058) < .008) & (z > .026)
        shoes = np.where((strap & (z < .14))[:, None], dye(GAMBESON_STRAP, np.full(len(p), 3)), shoes)
        away = (side - .171) * across + (forward + .044) * n[:, 1]
        lined = boot & (z > .165) & (away < 0)
        shoes = np.where(lined[:, None], dye(GAMBESON_CORD, 3 + (z > .195)), shoes)
        return np.where(boot[:, None], shoes, cloth)

    def belted(p, n, stuff, edges):
        return np.where((stuff == 1)[:, None], dye(GAMBESON_STRAP, north_leather(p, n, edges[1], False)), dye(NORTH_STEEL, buckle_tone(n)))

    return with_waist((points, polygons, paint, boots, weights), lambda cloth: high_waist(cloth, 0, 1, 2, top=1.034, out=.005, thick=.004, loops=(28, 80, -28, -80)), belted)


def waist(turn, z, out):
    """A spot round his bare waist or hips, by degrees from the front, this far off the skin."""
    if not hasattr(waist, "skin"):
        half = [Vector(v) for v in body.verts]
        faces = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "chest", "thigh"} for v in f)]
        waist.skin = BVHTree.FromPolygons(half + [Vector((-v.x, v.y, v.z)) for v in half], faces + [tuple(v + len(half) for v in reversed(f)) for f in faces])
    way, middle = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)), Vector((0, .005, z))
    near = max((waist.skin.ray_cast(middle + Matrix.Rotation(math.radians(by), 3, "Z") @ way, -(Matrix.Rotation(math.radians(by), 3, "Z") @ way))[0] - middle).length * math.cos(math.radians(by)) for by in (-5, 0, 5))
    return middle + way * (near + out)


def waist_weight(z):
    """How the skin of his waist moves at this height."""
    spine = float(np.interp(z, (.962, 1.017, 1.127), (.15, .55, 1)))
    return {"hips": 1 - spine, "spine": spine} if spine < 1 else {"spine": 1}


def scout_vest():
    """A short leather vest trimmed with fur, over a striped linen shirt that is tucked in, with full sleeves
    drawn tight by the bracers. Two straps hold it shut. Both shoulders have
    steel plates, each on a single bone, and the forearms leather bracers that leave the fingers bare."""
    cloth = Cloth()
    VEST, SHIRT, FUR, HIDE, STRAP, BUCKLE, LINING, TOP, CAP, LAME = range(10)
    HIPS, CHEST, letters = {"hips": 1}, {"chest": 1}, "pqrstv"
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        near = near + (normal if normal.dot(near - inside(near)) > 0 else -normal) * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # The opening: the shirt's collar inside it, and a rolled collar of fur round it.
    held_neck = {"chest": .75, "clavicle": .25}
    opening = (((0, .155, 1.296), CHEST), ((.026, .155, 1.348), CHEST), ((.056, .12, 1.425), CHEST), ((.078, .060, 1.480), held_neck), ((.096, -.008, 1.512), held_neck), ((.072, -.086, 1.500), held_neck), ((0, -.106, 1.488), CHEST))
    top = ((0, .088, 1.472), (.022, .084, 1.478), (.043, .078, 1.488), (.075, .042, 1.512), (.086, -.008, 1.536), (.068, -.076, 1.540), (0, -.100, 1.536))
    for i, ((at, weight), high) in enumerate(zip(opening, top)):
        cloth.add(f"neck{i}", off_skin(*at, .018), weight)
        cloth.add(f"seam{i}", off_skin(*at, .007), weight)
        cloth.add(f"collar{i}", high, CHEST)
        cloth.add(f"throat{i}", Vector(high) - Vector((high[0], high[1] + .01, 0)).normalized() * .016 - Vector((0, 0, .012)), CHEST)
        cloth.add(f"chest{i}", off_skin(*cloth.points[f"seam{i}"].lerp(cloth.points[f"collar{i}"], .5), .008), CHEST)
    for i in range(6):
        quad(f"neck{i} neck{i + 1} seam{i + 1} seam{i}", VEST, cloth.points[f"neck{i}"] - Vector((0, 0, 1)))
        quad(f"seam{i} seam{i + 1} chest{i + 1} chest{i}", SHIRT, (0, -.01, 1.40))
        quad(f"chest{i} chest{i + 1} collar{i + 1} collar{i}", SHIRT, (0, -.01, 1.42))
        quad(f"collar{i} collar{i + 1} throat{i + 1} throat{i}", SHIRT, (0, 0, 0))
    outside = ((0, .158, 1.250), (.056, .15, 1.330), (.096, .11, 1.410), (.120, .055, 1.462), (.136, -.010, 1.496), (.104, -.105, 1.468), (0, -.12, 1.446))
    lift = (.002, .004, .012, .022, .028, .030, .030)
    for c in range(13):
        i, j = c // 2, (c + 1) // 2
        near = [(Vector(own[i]) + Vector(own[j])) / 2 for own in ([at for at, _ in opening], outside)]
        weight = opening[i][1]
        cloth.add(f"fur0_{c}", off_skin(*near[0], .009), weight)
        cloth.add(f"fur1_{c}", off_skin(*near[0].lerp(near[1], .25), .030) + Vector((0, 0, (lift[i] + lift[j]) / 2)), weight)
        cloth.add(f"fur2_{c}", off_skin(*near[0].lerp(near[1], .75), .033) + Vector((0, 0, (lift[i] + lift[j]) / 5)), weight)
        cloth.add(f"fur3_{c}", off_skin(*near[1], .018) + Vector((0, 0, .010 if c % 2 else -.004)), weight)
    for c in range(12):
        for r in range(3):
            core_at = off_skin(*(sum((cloth.points[f"fur{k}_{c}"] for k in (0, 3)), Vector()) / 2), .008)
            quad(f"fur{r}_{c} fur{r}_{c + 1} fur{r + 1}_{c + 1} fur{r + 1}_{c}", FUR, core_at)

    # The shoulders move exactly like his skin. The vest ends where the arms begin.
    for name in "pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .009, "arm1s": .007, "clav2": .018, "arm1p": .020, "arm0q": .014}.get(name, .015)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    core = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None, outer=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out, more on the outside by `outer`."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * (by + outer * max(0, way.x * .8 + way.z * .4)), weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            centre = (core[high] + core[low]) / 2
            if low.endswith("in"):  # The edge of an opening, from below or from above.
                centre = core[high] + (Vector((.1, .03, -.3)))
            for a, b in zip(letters, letters[1:] + letters[:1]):
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, centre)

    ring("arm2", "arm2", .013)
    for line in """
neck1 neck2 arm1p pec1
neck2 neck3 clav2 arm1p
neck3 neck4 trap0 clav2
neck4 neck5 trap1 trap0
neck5 blade0 arm0t trap1
neck5 neck6 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, SHIRT if all(name.startswith("arm") for name in line.split()) else VEST)
    ring("full1", "arm3", .008, outer=.014)
    ring("full2", "arm3", .016, "arm4", .60, body.UPPER, .012)
    ring("full3", "arm4", .019)
    ring("full4", "arm4", .033, "arm5", .42, body.FORE)
    ring("full5", "arm4", .036, "arm5", .86, body.FORE)
    ring("full6", "arm5", .004, "arm6", .05, body.FORE)
    sleeve(["arm2", "full1", "full2", "full3", "full4", "full5", "full6"], SHIRT)

    # Bracers, down over the backs of the hands.
    title = lambda name: name.split("_")[0].rstrip("0123456789") if "_" in name else "hand"
    hand = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)]
    middles = {}
    for f in hand:
        for v in f:
            middles.setdefault(title(called[v]), set()).add(v)
    middles = {name: sum((body.verts[v] for v in own), Vector()) / len(own) for name, own in middles.items()}
    for f in hand:
        own = title(called[f[0]])
        if own != "hand" and any({"tips", "thumb"} & set(body.weights[v]) for v in f):
            continue
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                cloth.add("glove_" + called[v], let_out(called[v], .003 if "_" in called[v] else .006, lambda at: middles[own]), body.weights[v])
        quad(["glove_" + called[v] for v in f], HIDE, middles[own])
    ring("bracerin", "arm5", .004, "arm6", .06, body.FORE)
    ring("bracer0", "arm5", .011, "arm6", .03, body.FORE)
    ring("bracer1", "arm5", .008, "arm6", .22, body.FORE)
    ring("bracer2", "arm5", .007, "arm6", .84, body.FORE)
    sleeve(["bracer0", "bracerin"], HIDE)
    sleeve(["bracer0", "bracer1", "bracer2"], HIDE)
    for a, b in zip(letters, letters[1:] + letters[:1]):
        quad(f"bracer2{a} bracer2{b} glove_arm6{b} glove_arm6{a}", HIDE, core["bracer2"] + Vector((.008, .012, -.035)))

    # The trunk of the vest.
    LEVELS = ((1.215, .192, .165, .126), (1.110, .176, .160, .110), (1.055, .172, .158, .108), (1.000, .182, .161, .136), (.950, .197, .164, .156), (.900, .210, .165, .162))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
        return Vector((s * size * wide, c * size * (front if c > 0 else back), z)) + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    hem = lambda turn: float(np.interp(abs((turn + 180) % 360 - 180), (0, 24, 60, 180), (1.108, 1.090, 1.083, 1.083)))
    rows = (("ribs", 1.200, None), ("belly", 1.145, {"spine": .95, "chest": .05}), ("skirt", None, {"spine": .85, "hips": .15}))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z or hem(turn))
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, at.z), weight or body.weights[body.points[f"rib{i}"]])
    for line in ("neck0 neck1 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, VEST, (.06, -.01, 1.25))
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", VEST, (0, 0, cloth.points[low + "3"].z))
    cloth.clear(SHIRT, 1.24, 1.50, .005, arms=False)
    cloth.clear(VEST, 1.24, 1.46, .007, arms=False)

    # Shoulder plates. The top one goes with the collarbone, the next turns half as far as the arm, the last with the arm.
    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, and how far to the front and back."""
        result = []
        for middle, out, far, wide in sections:
            out = Vector((out[0], 0, out[1])).normalized()
            row = []
            for degrees in (-92, -62, -31, 0, 31, 62, 92):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far) - Vector((0, s * size * wide, 0)))
            result.append(row)
        return result

    under = lambda at: Vector((.225, -.022, 1.36))
    cloth.plate("top", arcs(((.168, -.020, 1.432), (.20, 1), .082, .098), ((.204, -.020, 1.420), (.50, 1), .112, .114), ((.222, -.020, 1.402), (1, 1), .122, .122)), {"clavicle": 1}, TOP, under, lining=LINING)
    cloth.plate("cap", arcs(((.215, -.020, 1.400), (.75, 1), .110, .112), ((.232, -.020, 1.380), (1, .55), .110, .116), ((.242, -.022, 1.345), (1, .22), .112, .118)), {"shoulder": 1}, CAP, under, lining=LINING)
    cloth.plate("lame", arcs(((.240, -.022, 1.360), (1, .30), .094, .104), ((.254, -.025, 1.310), (1, .30), .098, .106), ((.272, -.028, 1.258), (1, .33), .108, .112)), {"upper_arm": 1}, LAME, lambda at: Vector((.255, -.025, at.z)), lining=LINING)
    cloth.mirror()

    # Fur down the front where it closes and along the hem, and the end of the shirt under it.
    held = lambda z: {"chest": .6, "spine": .4} if z > 1.19 else {"spine": .85, "hips": .15}
    heights = [1.262 - k * .0195 for k in range(9)]
    for r, z in enumerate(heights):
        for c, (x, out) in enumerate(((-.020, .002), (-.008, .013), (.008, .013), (.020, .002))):
            jag = (.004 if r % 2 else -.003) * (1 if x > 0 else -1) if abs(x) > .01 else 0
            cloth.add(f"close{r}_{c}", (x + jag, spot(0, z).y + out, z), held(z))
    for r in range(len(heights) - 1):
        for c in range(3):
            cloth.face(f"close{r}_{c} close{r}_{c + 1} close{r + 1}_{c + 1} close{r + 1}_{c}", FUR, (0, 0, heights[r]))
    count = 36
    for c in range(count):
        turn = c * 360 / count
        z = hem(turn)
        for r, (up, out) in enumerate(((.022, .001), (.012, .012), (-.004, .013), (-.018 + (.009 if c % 2 else 0), .006), (-.006, -.006))):
            cloth.add(f"edge{r}_{c}", spot(turn, z + up, out), {"spine": .85, "hips": .15})
        for r, z in enumerate((1.105, 1.060, 1.010, .965, .930)):
            cloth.add(f"tail{r}_{c}", waist(turn, z, .003 if r < 4 else -.004), waist_weight(z))
    for c in range(count):
        d = (c + 1) % count
        for r in range(4):
            cloth.face(f"edge{r}_{c} edge{r}_{d} edge{r + 1}_{d} edge{r + 1}_{c}", FUR, (0, 0, 2 if r == 3 else 1.08))
            cloth.face(f"tail{r}_{c} tail{r}_{d} tail{r + 1}_{d} tail{r + 1}_{c}", SHIRT, (0, 0, cloth.points[f"tail{r}_{c}"].z - .02))

    # Two straps right round, with steel buckles off to his right.
    BANDS = (1.206, 1.140)
    for b, middle in enumerate(BANDS):
        def around(turn, up, out):
            off = abs((turn + 180) % 360 - 180)
            return spot(turn, middle + up, out + .011 * max(0, 1 - off / 16))
        for k in range(24):
            for r, (up, out) in enumerate(((.0135, .001), (.012, .005), (-.012, .005), (-.0135, .001))):
                cloth.add(f"band{b}{r}_{k}", around(k * 15, up, out), held(middle))
        for k in range(24):
            j = (k + 1) % 24
            for r, z in enumerate((-.1, 0, .1)):
                cloth.face(f"band{b}{r}_{k} band{b}{r}_{j} band{b}{r + 1}_{j} band{b}{r + 1}_{k}", STRAP, (0, 0, middle + z))
        for title, wide, tall, out in (("rim", 7.5, .021, .008), ("hole", 4.2, .011, .009), ("side", 7.5, .021, .001)):
            for c, (x, z) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
                cloth.add(f"{title}{b}_{c}", around(25 + x * wide, z * tall, out), held(middle))
        hub = around(25, 0, 0)
        for c in range(4):
            d = (c + 1) % 4
            cloth.face(f"rim{b}_{c} rim{b}_{d} hole{b}_{d} hole{b}_{c}", BUCKLE, (0, 0, middle))
            cloth.face(f"rim{b}_{c} rim{b}_{d} side{b}_{d} side{b}_{c}", BUCKLE, hub)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edges = cloth.edges
    shoulder, elbow = np.array((.236, -.022, 1.40)), np.array(core["full3"])
    ends = [np.array(core[name]) for name in ("bracer0", "bracer2")]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        front, back, trunk = n[:, 1] > .40, n[:, 1] < -.40, side < .215
        swatch = np.array([rgb(c) for c in SCOUT])
        pick = lambda first, tone, last: swatch[first + np.clip(tone, 0, last).astype(int)]

        # The vest: soft leather, with panel seams and a few long creases.
        tone = 2 + shade - threads(np.abs(column), deep, row)
        creased = slashes(q, trunk & front & (z < 1.36), (((.160, 1.320), (.105, 1.250)),), .0055)
        creased |= slashes(q, trunk & back & (z < 1.40), (((.150, 1.350), (.085, 1.270)),), .0055)
        tone = np.where(creased, 1, tone)
        tone = np.where(slashes(q + (0, 0, .010), trunk & (front | back) & (z < 1.36), (((.160, 1.320), (.105, 1.250)),)), 3, tone)
        seam = np.interp(z, (.95, 1.05, 1.20, 1.34, 1.45), (.105, .088, .105, .125, .110))
        tone = np.where((front | back) & (np.abs(side - seam) < .0042), 1, tone)
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25), 1, tone)
        for middle in BANDS:  # In the shade of the straps.
            tone = np.where((z < middle - .012) & (z > middle - .021), 0, tone)
        result = pick(0, tone, 4)

        # The shirt: pale linen with thin stripes that run down the body and along the sleeves.
        way = (elbow - shoulder) / np.linalg.norm(elbow - shoulder)
        off = q - shoulder - ((q - shoulder) @ way)[:, None] * way
        round_arm = np.degrees(np.arctan2(off[:, 1], off @ np.cross(way, (0, 1, 0)))) / 360 * 60
        fore = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
        below = q - elbow - ((q - elbow) @ fore)[:, None] * fore
        round_fore = np.degrees(np.arctan2(below[:, 1], below @ np.cross(fore, (0, 1, 0)))) / 360 * 60
        arm = side > .20
        s = np.where(arm, np.where(z > elbow[2], round_arm, round_fore), np.where(face == 0, deep, np.abs(column)))
        tone = 4 + shade
        tone = np.where(arm & (np.abs(z - elbow[2] - .3 * forward) < .012) & (chance(np.floor(s / 4), 2) > .35), 3, tone)
        height = (q - ends[0]) @ (ends[0] - ends[1]) / np.linalg.norm(ends[0] - ends[1])
        tone = np.where(arm & (z < elbow[2]) & (height < .050) & (np.mod(np.floor(s), 4) < 2), 2 + (height > .025), tone)  # Gathered into the bracer.
        tone = np.where(np.floor(np.mod(s, 5)) == 0, tone - 2, tone)
        tone = np.where(~arm & (z > 1.27) & (row == 189), 2, tone)
        result = np.where((stuff == SHIRT)[:, None], dye(SCOUT_LINEN, tone), result)

        # Fur: short tufts.
        tuft = np.floor((v + 5 * chance(u, 3)) / 5)
        tone = 1 + (chance(u, tuft) > .35) + (n[:, 2] > .2) - (n[:, 2] < -.45) - (np.mod(v + np.floor(5 * chance(u, 3)), 5) == 4)
        result = np.where((stuff == FUR)[:, None], pick(15, tone, 3), result)

        # Bracers: plain leather, a rolled edge, and two dark straps.
        t = (q - ends[0]) @ (ends[1] - ends[0]) / ((ends[1] - ends[0]) @ (ends[1] - ends[0]))
        tone = 2 + (n[:, 0] * np.sign(p[:, 0]) > .4) - (n[:, 2] < -.5) - (chance(np.floor(u / 5), np.floor(row / 5)) > .88)
        tone = np.where((t < .10) | (np.abs(t - 1.02) < .05), 3, np.where((t < .28) & (t > .23), 1, tone))
        tone = np.where((z < .800), 1, tone)
        result = np.where((stuff == HIDE)[:, None], pick(10, tone, 4), result)
        bound = (stuff == HIDE) & ((np.abs(t - .16) < .075) | (np.abs(t - .60) < .065))
        result = np.where(bound[:, None], dye(GAMBESON_DARK, 1 + shade + (np.mod(u, 7) == 0)), result)
        # The straps, their buckles, and the plates: worn bright along the edges with a dark line inside.
        tone = 2 - (np.min([np.abs(np.abs(z - middle) - .012) for middle in BANDS], axis=0) < .004)
        result = np.where((stuff == STRAP)[:, None], dye(GAMBESON_DARK, tone + (chance(np.floor(u / 5), 1) > .8)), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(PLATE, 4 + (n[:, 2] > .3) - (n[:, 2] < -.3) * 2), result)
        result = np.where((stuff == LINING)[:, None], pick(5, np.zeros(len(p)), 4), result)
        for own in (TOP, CAP, LAME):
            far = plate_edge(q, edges[own])
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.10, 1, 2))
            tone = np.where((chance(np.floor(u / 4), np.floor(v / 4)) > .93), tone - 1, tone)
            tone = np.where((far > .008) & (far < .016), 1, np.where(far <= .008, 4, tone))
            result = np.where((stuff == own)[:, None], pick(5, tone, 4), result)
        return result

    return cloth.result(paint)


def scout_trousers(roadworn=False):
    """Baggy trousers that fall straight, with a high belt and a pouch, square steel knee pads that hang on a single bone each, and leather boots
    with a dark band round the top."""
    legs = [("hem", .765, (.119, .000), .108, .122, body.THIGH),
            ("thigh", .640, (.133, -.004), .104, .116, body.THIGH),
            ("over", .556, (.142, -.002), .102, .113, body.THIGH),
            ("knee", .508, (.146, -.004), .101, .111, KNEE_WEIGHTS),
            ("under", .462, (.150, -.012), .102, .111, body.SHIN),
            ("bunch", .400, (.154, -.026), .103, .112, body.SHIN),
            ("tuck", .366, (.156, -.034), .093, .102, body.SHIN),
            ("band", .360, (.156, -.036), .099, .108, body.SHIN)]
    folds = [(.268, .095, .104, 0, 90, ()), (.262, .072, .082, 0, 90, ()), (.205, .063, .073, 0, 90, ()), (.160, .059, .068, 0, 90, ())]
    if roadworn:
        legs[-3:] = [
            ("bunch", .416, (.153, -.023), .101, .110, body.SHIN),
            ("tuck", .409, (.155, -.028), .093, .105, body.SHIN),
            ("band", .401, (.155, -.030), .114, .124, body.SHIN),
        ]
        folds[:2] = [(.277, .109, .119, .008, 60, ()), (.263, .078, .087, 0, 90, ())]
    points, polygons, _, boots, weights = trousers(legs, folds, None)
    cloth = Cloth()
    PANTS, BOOT, STRAP, HIDE, BUCKLE, PAD = range(6)
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, weight)
    for f, own in zip(polygons, boots):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(BOOT if own else PANTS)
    # Knee pads: a raised block on a flat rim, bent a little round the knee.
    middle, knee = Vector((.146, .095, .510)), Vector((.146, .0, .510))
    outline = ((1, 0), (1, .74), (.74, 1), (0, 1), (-.74, 1), (-1, .74), (-1, 0), (-1, -.74), (-.74, -1), (0, -1), (.74, -1), (1, -.74))
    if roadworn:
        middle.y += .028
        outline = tuple((math.sin(k * math.tau / 12), math.cos(k * math.tau / 12)) for k in range(12))
        profiles = ((.078, .097, -.005), (.076, .094, .005), (.064, .081, .009), (.049, .063, .023),
                    (.026, .039, .031), (.0006, .001, .034))
    else:
        profiles = ((.060, .078, .000), (.054, .072, .012), (.044, .060, .012), (.034, .048, .021), (.0006, .0010, .024))
    pad = [[middle + Vector((x * wide, out - 4.5 * (x * wide)**2, z * tall)) for x, z in outline] for wide, tall, out in profiles]
    cloth.plate("pad", pad, {"knee": 1}, PAD, lambda at: knee, closed=True, lip=.014, rims=(0,))
    cloth.mirror()

    # The waist goes on up from the hips, close to him, with the belt round the top, a flat buckle, and a pouch on his right.
    ROUND = 36
    for r, z in enumerate((.955, .990, 1.030, 1.074, 1.072)):
        for k in range(ROUND):
            cloth.add(f"waist{r}_{k}", waist(k * 360 / ROUND, z, .013 if r == 0 else .009 if r < 4 else -.004), waist_weight(z))
    for r in range(4):
        for k in range(ROUND):
            j = (k + 1) % ROUND
            cloth.face(f"waist{r}_{k} waist{r}_{j} waist{r + 1}_{j} waist{r + 1}_{k}", PANTS, (0, 0, 0 if r == 3 else cloth.points[f"waist{r}_{k}"].z))
    spot = lambda turn, z, out: waist(turn, z, (.025 if roadworn else .009) + out)
    BELT = 1.044
    HELD = waist_weight(BELT)
    for k in range(24):
        for r, (up, out) in enumerate(((.018, .000), (.016, .007), (-.016, .007), (-.018, .000))):
            cloth.add(f"belt{r}_{k}", spot(k * 15, BELT + up, out), HELD)
    for k in range(24):
        j = (k + 1) % 24
        for r, z in enumerate((-.1, 0, .1)):
            cloth.face(f"belt{r}_{k} belt{r}_{j} belt{r + 1}_{j} belt{r + 1}_{k}", STRAP, (0, 0, BELT + z))
    ahead = max(spot(turn, BELT, .007).y for turn in (-12, 0, 12))
    for c, (x, z) in enumerate(((-1, .7), (-.8, 1), (.8, 1), (1, .7), (1, -.7), (.8, -1), (-.8, -1), (-1, -.7))):
        cloth.add(f"buckle{c}", (x * .032, ahead + .007, BELT + z * .021), HELD)
        cloth.add(f"buckle{c}_in", (x * .032, ahead - .006, BELT + z * .021), HELD)
    cloth.face([f"buckle{c}" for c in range(8)], BUCKLE, (0, 0, BELT))
    for c in range(8):
        d = (c + 1) % 8
        cloth.face([f"buckle{c}", f"buckle{d}", f"buckle{d}_in", f"buckle{c}_in"], BUCKLE, (0, ahead, BELT))
    TURN = 53 if roadworn else 74
    out, aside = Vector((math.sin(math.radians(TURN)), math.cos(math.radians(TURN)), 0)), Vector((math.cos(math.radians(TURN)), -math.sin(math.radians(TURN)), 0))
    base = spot(TURN, .965, .000)
    for r, (z, wide, deep) in enumerate(((1.022, .038, .010), (1.006, .045, .028), (.955, .050, .038), (.912, .048, .034), (.900, .038, .020))):
        for c, (x, y) in enumerate(((-1, 0), (-.82, 1), (.82, 1), (1, 0))):
            cloth.add(f"bag{r}_{c}", Vector((base.x, base.y, z)) + aside * (x * wide) + out * (y * deep), {"hips": 1})
    hub = Vector((base.x, base.y, .960))
    for r in range(4):
        for c in range(3):
            cloth.face(f"bag{r}_{c} bag{r}_{c + 1} bag{r + 1}_{c + 1} bag{r + 1}_{c}", HIDE, hub)
    for r in (0, 4):
        cloth.face([f"bag{r}_{c}" for c in range(4)], HIDE, hub)

    pad_edges = cloth.edges[PAD]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .35, n[:, 1] < -.35, across > .6
        u = np.where(np.argmax(np.abs(n), axis=1) == 0, deep, column)
        q = np.stack([side, forward, z], 1)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        within = lambda v, low, high: (v > low) & (v < high)
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        swatch = np.array([rgb(c) for c in SCOUT])
        pick = lambda first, tone, last: swatch[first + np.clip(tone, 0, last).astype(int)]

        # The trousers, with a stitched double front, and creases at the crotch and the knees.
        tone = 2 + shade - threads(column, deep, row)
        creased = slashes(q, front, (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.085, .440), (.170, .420)), ((.120, .392), (.215, .408)), ((.150, .620), (.225, .600))), .006)
        creased |= slashes(q, back, (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452)), ((.100, .420), (.190, .400))), .006)
        creased |= outside & (deep == 0) & within(z, .37, 1.02) | (column == 0) & within(z, .84, 1.02)
        tone = np.where(creased, 1 if roadworn else 0, tone)
        if not roadworn:
            tone = np.where(front & (np.abs(z - .668) < .004), np.where(np.mod(column, 3) == 0, 0, 3), tone)
        tone = np.where(within(z, BELT - .028, BELT - .015), 0, tone)
        if roadworn:
            wool = dye(ROADWORN_WOOL, tone + 1)
            wool_wear = np.maximum(0, (cloth_wear(p, seed=1.7) - .39) * .64)
            rubbed = dye(ROADWORN_WOOL, tone + 2)
            cloth = np.round(wool + wool_wear[:, None] * (rubbed - wool))
        else:
            cloth = pick(10, tone, 4)
        # Straps that hold the knee pads, and the band over the boots.
        strapped = within(z, .372, .60) & ((np.abs(z - .545) < .0095) | (np.abs(z - .474) < .0095))
        if roadworn:
            slant = .10 * np.minimum(forward, .07)
            strapped = (np.abs(z - .556 - slant) < .0105) | (np.abs(z - .464 + slant) < .0105)
        cloth = np.where(strapped[:, None], dye(GAMBESON_DARK, 1 + (np.abs(row - np.where(z > .51, 70, 61)) < 1)), cloth)
        banded = within(z, .263, .406 if roadworn else .3635)
        if not roadworn:
            tone = np.where((z > .350) | (z < .274), 3, 2 - (np.mod(column + deep, 9) == 0))
            cloth = np.where(banded[:, None], dye(GAMBESON_DARK, tone), cloth)

        # The boots.
        tone = 2 + (n[:, 2] > .45) - (n[:, 2] < -.35)
        tone = np.where(slashes(q, front | outside | back, (((.120, .200), (.215, .180)), ((.130, .160), (.215, .148))), .005), 1, tone)
        tone = np.where((np.floor((forward - .120) * DENSITY + .5) == 0) & within(z, .026, .09), 1, tone)
        tone = np.where((np.floor((forward + .062) * DENSITY + .5) == 0) & within(z, .026, .085), 1, tone)
        tone = np.where(within(z, .250, .263), 0, np.where(z < .0245, 0, tone))
        boots = dye(ROADWORN_HIDE, tone + 1) if roadworn else pick(10, tone, 4)
        if roadworn:
            cuff_edge = z - (.277 - .008 * np.cos(np.arctan2(forward + .05, side - .166) - math.radians(60)))
            cuff_rim = np.abs(cuff_edge - .010) < .005
            cuff_stitch = cuff_rim & (np.mod(column + deep, 3) != 0)
            cuffs = 3 + shade + (cuff_edge < .018) - (np.abs(z - .393) < .005)
            cuffs = np.where(cuff_stitch, cuffs - 2, cuffs)
            boots = np.where(banded[:, None], dye(ROADWORN_HIDE, cuffs), boots)
            mud_height = np.where(forward > .055, .047, .035)
            caked = z < mud_height + .041 * cloth_wear(q, seed=2.4)
            boots = np.where(caked[:, None], dye(ROADWORN_DIRT, tone - 1), boots)
        boot_region = (stuff == BOOT) | (z < .263) | (banded & roadworn)
        result = np.where(boot_region[:, None], boots, cloth)

        # Belt, buckle, pouch and pads.
        tone = np.where(np.abs(z - BELT) > .011, 1, 2)
        result = np.where((stuff == STRAP)[:, None], dye(GAMBESON_DARK, tone + (chance(np.floor(u / 5), 1) > .8)), result)
        framed = (side > .024) | (np.abs(z - BELT) > .014)
        result = np.where((stuff == BUCKLE)[:, None], dye(PLATE, np.where(framed, 4, 2)), result)
        flap = .960 + 5 * ((p - np.array(base)) @ np.array(aside))**2
        tone = np.where(z > flap, 3, 2) + np.minimum(shade, 0)
        tone = np.where(np.abs(z - flap) < .005, 1, np.where((np.abs(z - flap - .012) < .004) & (np.mod(u, 2) == 0), 4, tone))
        button = np.linalg.norm((p - np.array(base)) @ np.array([aside, (0, 0, 1)]).T - (0, .018), axis=1) < .008
        result = np.where((stuff == HIDE)[:, None], np.where(button[:, None], dye(PLATE, np.full(len(p), 4)), pick(10, tone, 4)), result)
        far = np.maximum(np.abs(side - .146) / .060, np.abs(z - .510) / .078)
        tone = np.where(far > .88, 4, np.where(far > .74, 1, np.where(n[:, 2] > .30, 4, np.where(n[:, 2] < -.30, 1, 3 - (far > .5)))))
        if roadworn:
            wool = (stuff == PANTS) & ~banded & ~strapped & (z > .37) & (z < 1.02)
            dust_line = .407 + .069 * cloth_wear(p, seed=.4)
            dust = np.clip((dust_line - z) / .046, 0, .62) * wool
            result = np.round(result + dust[:, None] * (dye(ROADWORN_DIRT, 1 + shade) - result))
            result = roadworn_patch(result, p, wool & front, (-.171, .670), (.034, .043), ROADWORN_WOOL)
            result = roadworn_patch(result, p, wool & back, (.115, .674), (.034, .040), ROADWORN_WOOL)
            far = plate_edge(q, pad_edges)
            iron = roadworn_iron(q, n, far)
            return np.where((stuff == PAD)[:, None], iron, result)
        return np.where((stuff == PAD)[:, None], pick(5, tone, 4), result)

    return cloth.result(paint)


ROADWORN_LINEN = ["493d2f", "645441", "7c6b53", "988468", "b39f80", "c4b294"]
ROADWORN_WOOL = ["191d24", "262e3a", "333e4e", "434f60", "546374", "667484"]
ROADWORN_HIDE = ["251b17", "36261f", "4a352b", "604639", "795b47", "95765b"]
ROADWORN_DIRT = ["342820", "4a3b2c", "62503b", "7c674d", "998465"]
ROADWORN_IRON = ["2d2d32", "43434b", "5a5a63", "797981", "98989b", "aeadae"]


def cloth_wear(p, seed):
    """Small broad patches with pixel-stepped edges at the scale of the other clothes."""
    sample = np.floor(p * DENSITY + .5) / DENSITY
    return (.46 + .23 * np.sin(sample @ (46, 38, 61) + seed)
            + .16 * np.sin(sample @ (-75, 57, 26) - seed) + .10 * np.cos(sample @ (127, 76, -97)))


def roadworn_patch(result, p, where, centre, size, palette):
    """A skewed cloth repair with roughly spaced stitches and a dark seam."""
    x, z = p[:, 0] - centre[0], p[:, 2] - centre[1]
    u, v = (x + .18 * z) / size[0], (z - .16 * x) / size[1]
    edge = np.maximum(np.abs(u), np.abs(v))
    panel = dye(palette, 3 + threads(*(np.floor(p.T * DENSITY + .5))))
    along = np.where(np.abs(u) > np.abs(v), v * size[1], u * size[0])
    stitched = (np.abs(edge - .92) < .12) & (np.mod(along * DENSITY, 2.7) < 1)
    panel = np.where((edge > .84)[:, None], dye(palette, np.ones(len(p))), panel)
    thread = np.round(.53 * np.array(rgb(palette[4])) + .47 * np.array(rgb("aa9271")))
    panel = np.where(stitched[:, None], thread, panel)
    return np.where((where & (edge < 1.05))[:, None], panel, result)


def roadworn_iron(p, n, edge):
    """A broad highlight, rolled edge and a few scratches, like the scout's plate."""
    shade = np.where(n[:, 2] > .32, 4, np.where(n[:, 2] < -.16, 1, 2))
    shade += ((n[:, 1] > .55) & (n[:, 2] > .04) & (n[:, 2] <= .32)).astype(int)
    wear = cloth_wear(p, seed=1.1)
    shade = np.where(wear < .19, shade - 1, shade)
    shade = np.where(edge < .008, 4 + (n[:, 2] > .38), np.where(edge < .017, 1, shade))
    scratches = slashes(p, n[:, 1] > .3, (((.254, 1.484), (.310, 1.457)), ((.267, 1.468), (.297, 1.454)),
                                          ((.119, .552), (.164, .536)), ((.139, .517), (.167, .506))), .004)
    return dye(ROADWORN_IRON, np.where(scratches, np.maximum(shade, 4), shade))


def finish_roadworn_tunic(cloth, materials, core):
    """Finish the short linen tunic with a riven hem, harness and a single pauldron."""
    LINEN, COLLAR, WRAPS, CORD, LINING = materials
    STRAP, IRON, PAD = range(7, 10)
    # Stay above the thigh crease and leave room over the waistband and seat.
    count = 36
    hem = [.965 + .006 * math.cos(k * math.tau / count) + (.003, -.003, .002, .007, -.004, .002)[k % 6]
           for k in range(count)]
    for c, low in enumerate(hem):
        turn = c * 360 / count
        pleat = (.000, .005, .002, -.003, .002, .004)[c % 6]
        for r, (z, out) in enumerate(((1.035, .018), (1.018, .025), (.995, .043 + pleat),
                                      (low, .062 + pleat), (low + .004, .053 + pleat))):
            cloth.add(f"roadhem{r}_{c}", waist(turn, z, out), waist_weight(z))
    for c in range(count):
        d = (c + 1) % count
        for r in range(4):
            centre = (0, .005, hem[c] + .06 if r == 3 else 1)
            cloth.face(f"roadhem{r}_{c} roadhem{r}_{d} roadhem{r + 1}_{d} roadhem{r + 1}_{c}", LINING if r == 3 else LINEN, centre)

    order = {name: i for i, name in enumerate(cloth.points)}
    shirt = BVHTree.FromPolygons(list(cloth.points.values()), [[order[name] for name in face] for face in cloth.polygons])
    strap_edges, fastener = [], []
    for side in (1, -1):
        path = ((-.127, 1.044), (-.091, 1.112), (-.047, 1.174), (.006, 1.241),
                (.059, 1.298), (.105, 1.356), (.143, 1.416), (.162, 1.469))
        width = .018
        for r, (x, z) in enumerate(path):
            held = {"hips": 1} if r == 0 else {"spine": 1} if r == 1 else (
                {"spine": .55, "chest": .45} if r == 2 else {"chest": 1} if r < 6 else {"chest": .55, "clavicle_r": .45})
            for c, across in enumerate((-width, width)):
                cx = x + across
                ray = (cx, side * .50, z - across * .67)
                hit = shirt.ray_cast(ray, (0, -side, 0))[0]
                if hit is None:
                    hit = cloth.points["clav2"].copy()
                    hit.x, hit.z = ray[0], ray[2] - .008
                hit.y += side * (.022 if r == 0 else .012)
                cloth.add(f"roadstrap{side}_{r}_{c}", hit, held)
        for r in range(len(path) - 1):
            a, b = f"roadstrap{side}_{r}_", f"roadstrap{side}_{r + 1}_"
            cloth.face([a + "0", a + "1", b + "1", b + "0"], STRAP, (0, 0, 1.20))
            strap_edges.extend((cloth.points[a + c], cloth.points[b + c]) for c in "01")
        if side == 1:
            fastener = [cloth.points[f"roadstrap1_{r}_{c}"].copy() for r in (3, 4) for c in (0, 1)]
    cloth.face(["roadstrap1_7_0", "roadstrap1_7_1", "roadstrap-1_7_1", "roadstrap-1_7_0"], STRAP, (0, 0, 1.36))
    a, b, c, d = fastener
    centre = (a + b + c + d) / 4 + Vector((0, .005, 0))
    along, across = ((c + d - a - b) / 2).normalized(), ((b - a + d - c) / 2).normalized()
    for r, (wide, tall) in enumerate(((.019, .022), (.012, .015))):
        for k, (u, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            cloth.add(f"roadbuckle{r}_{k}", centre + along * v * tall + across * u * wide, {"chest": 1})
    for k in range(4):
        d = (k + 1) % 4
        cloth.face(f"roadbuckle0_{k} roadbuckle0_{d} roadbuckle1_{d} roadbuckle1_{k}", IRON, centre - Vector((0, .10, 0)))

    def pauldrons_rows(profiles):
        return [[Vector((x + math.cos(t) * radius * dx, -.020 + math.sin(t) * wide,
                         z + math.cos(t) * radius * dz)) for t in np.linspace(-1.54, 1.54, 9)]
                for x, z, dx, dz, radius, wide in profiles]

    dome = ((.143, 1.437, .13, .99, .099, .097), (.189, 1.417, .50, .88, .136, .117),
            (.223, 1.390, .78, .65, .143, .131), (.245, 1.354, .96, .30, .138, .132),
            (.257, 1.320, .99, .12, .129, .119))
    under = lambda at: Vector((.226, -.020, min(1.36, at.z - .035)))
    cloth.plate("roadshoulder", pauldrons_rows(dome), {"shoulder": 1}, IRON, under, lining=PAD)
    cuff = ((.244, 1.340, .98, .15, .117, .114), (.262, 1.305, .99, .12, .116, .114),
            (.277, 1.281, 1, .07, .107, .108))
    cloth.plate("roadshoulderpad", pauldrons_rows(cuff), {"upper_arm": 1}, PAD, under, lining=LINING)

    used = {name for f in cloth.polygons for name in f}
    for data in (cloth.points, cloth.weights, cloth.sway):
        for name in set(data) - used:
            del data[name]
    iron_edges = cloth.edges[IRON]
    sleeve_end = np.array(core["capehem"])
    elbow, wrist = np.array(body.ELBOW), np.array(core["wrap1"])
    axis = (wrist - elbow) / np.linalg.norm(wrist - elbow)

    def paint(p, n, stuff):
        x, y, z = p.T
        side = np.abs(x)
        q = np.stack((side, y, z), axis=1)
        front, back = n[:, 1] > .36, n[:, 1] < -.36
        column, deep, row = np.floor(p.T * DENSITY + .5)
        weave = threads(column, deep, row)
        shade = (n[:, 2] > .40).astype(int) - (n[:, 2] < -.30)
        sleeve = (side > .22) & (z > 1.19)
        hem_line = np.interp(np.mod(np.degrees(np.arctan2(x, y)), 360),
                             np.linspace(0, 360, count + 1), (*hem, hem[0]))
        end = np.where(sleeve, np.maximum((q - sleeve_end) @ -axis, 0), z - hem_line)
        folds = (((.173, 1.326), (.101, 1.259)), ((.189, 1.279), (.114, 1.218)),
                 ((.150, 1.144), (.100, 1.079)), ((.065, 1.151), (.050, 1.104)))
        back_folds = (((.175, 1.326), (.117, 1.273)), ((.142, 1.239), (.089, 1.166)),
                      ((.120, 1.143), (.110, 1.079)))
        shadow = slashes(q, front, folds, .008) | slashes(q, back, back_folds, .007)
        raised = q + (0, 0, -.011)
        ridge = slashes(raised, front, folds, .006) | slashes(raised, back, back_folds, .005)
        wear = cloth_wear(p, seed=.3)
        tone = 4 + shade - weave - shadow + ridge - ((wear < .23) & (end < .12))
        worn_edge = end < .009 + .013 * wear
        stitching = (np.abs(end - .026) < .005) & (np.mod(column + deep, 3) == 0)
        result = dye(ROADWORN_LINEN, tone - worn_edge - stitching)
        dusty = (end < .045 * wear) & (wear > .42)
        result = np.where(dusty[:, None], dye(ROADWORN_LINEN, tone - 2), result)
        tear = (((-.143, 1.226), (-.110, 1.203)), ((.117, 1.107), (.153, 1.084)))
        ripped = slashes(p, front & ~sleeve, tear, .0045)
        loose_thread = slashes(p + (0, 0, .009), front & ~sleeve, tear, .0055)
        result = np.where(loose_thread[:, None], dye(ROADWORN_LINEN, tone + 1), result)
        result = np.where(ripped[:, None], dye(ROADWORN_DIRT, shade + 1), result)
        result = roadworn_patch(result, p, front & (stuff == LINEN), (-.120, 1.167), (.035, .030), ROADWORN_LINEN)

        wraps = np.mod((q - elbow) @ axis * DENSITY + .32 * deep, 4.8)
        undersleeve = (stuff == COLLAR) & (side > .23)
        gathered = undersleeve & (np.mod(deep + .31 * column, 5) < 1.1)
        result = np.where(undersleeve[:, None], dye(OLD_LINEN, 4 + shade - gathered - weave), result)
        strap_edge = plate_edge(p, strap_edges)
        leather = np.where(strap_edge < .006, 4, 2 + shade)
        leather = np.where((strap_edge < .010) & (np.mod(row + column, 3) < 1), 5, leather)
        for material, colors, index in (
            (CORD, ROADWORN_HIDE, 4 + shade),
            (WRAPS, ROADWORN_HIDE, 2 + shade + (wraps > 3.7) - (wraps < .85)),
            (LINING, OLD_LINEN, 1 + shade), (PAD, ROADWORN_HIDE, 2 + shade - weave),
            (STRAP, ROADWORN_HIDE, leather),
        ):
            result = np.where((stuff == material)[:, None], dye(colors, index), result)
        collar = (stuff == COLLAR) & ~undersleeve
        result = np.where(collar[:, None], dye(OLD_LINEN, 3 + shade - weave - (wear < .23)), result)
        return np.where((stuff == IRON)[:, None], roadworn_iron(p, n, plate_edge(p, iron_edges)), result)

    return cloth.result(paint)


def roadworn_tunic():
    return ragged_tunic(roadworn=True)


def roadworn_trousers():
    return scout_trousers(roadworn=True)


EMBER_WOOL = ["221416", "371b1d", "4c2426", "612c2d", "7a3c38", "96514a"]
EMBER_LINEN = ["594f46", "7a6e5e", "9f9180", "b9ae9a", "d2c7b5", "e1d7c7"]
EMBER_HIDE = ["211b1b", "302524", "453430", "5c4540", "765a4d"]
EMBER_IRON = ["222529", "30353c", "414953", "555f6b", "727d87", "969a9a"]
EMBER_PEWTER = ["51473c", "786858", "a18b71", "c3ad8e", "dac6a9"]


def emberguard_iron(p, n, edge):
    """Blackened plate with a broad bevel and rubbed corners."""
    shade = np.where(n[:, 2] > .36, 3, np.where(n[:, 2] < -.22, 1, 2))
    shade = np.where(edge < .009, 4 + (n[:, 2] > .63), np.where(edge < .017, 1, shade))
    return dye(EMBER_IRON, shade - (cloth_wear(p, seed=2.1) < .13))


def emberguard_mantle():
    """A riding mantle over a buff split coat, with one pauldron and a lined cape."""
    cloth = Cloth()
    LINEN, BINDING, VEST, MANTLE, CAPE, REVERSE, TAIL, LEATHER, IRON, PAD, PEWTER = range(11)
    CUIRASS, CHEST_PLATE, HARNESS, POUCH = range(11, 15)
    chest = {"chest": 1}
    collar = {"chest": .75, "clavicle": .25}
    neck = [((0, .099, 1.449), chest), ((.044, .087, 1.452), chest), ((.073, .042, 1.488), collar),
            ((.094, -.009, 1.511), collar), ((.066, -.084, 1.500), collar), ((0, -.106, 1.486), chest)]
    sleeves = [("arm2", "arm2", .018), ("arm3", "arm3", .028), ("elbow", "arm4", .024),
               ("full", "arm4", .038, body.FORE, "arm5", .38),
               ("gather", "arm4", .022, body.FORE, "arm5", .76),
               ("binding", "arm5", .017), ("bracer", "arm5", .016, body.FORE, "arm6", .55),
               ("wrist", "arm5", .013, body.FORE, "arm6", .91),
               ("inner", "arm5", .005, body.FORE, "arm6", .88)]
    hang = [("ribs", 1.215, .202, .178, -.140, [{"chest": .65, "spine": .35}] * 7),
            ("belly", 1.112, .187, .163, -.121, [{"spine": .91, "hips": .09}] * 7),
            ("belt", 1.049, .183, .163, -.123, [waist_weight(1.049)] * 7),
            ("hem", .982, .213, .184, -.162, [waist_weight(.982)] * 7)]
    points, faces, _, weights = loose_shirt(neck, sleeves, hang, {}, laced=False)
    order = list(points)
    for name in order:
        cloth.add(name, points[name], weights[name])
    for face in faces:
        names = [order[i] for i in face]
        wrap = all(name.startswith(("gather", "binding", "bracer", "wrist", "inner")) for name in names)
        cloth.polygons.append(names)
        cloth.stuff.append(BINDING if wrap else LINEN)

    def arm_plate():
        """Ridge at the crown, and a second plate attached to the upper arm."""
        def arc(x, z, dx, dz, radius, width):
            return [Vector((x + math.cos(t) * dx * radius, -.021 + math.sin(t) * width,
                            z + math.cos(t) * dz * radius)) for t in np.linspace(-1.50, 1.50, 9)]
        profiles = ((.157, 1.453, .14, .99, .098, .093), (.202, 1.436, .54, .84, .125, .115),
                    (.231, 1.397, .83, .60, .130, .126), (.246, 1.350, .97, .25, .125, .118))
        cuff = ((.243, 1.370, .94, .27, .108, .113), (.258, 1.335, .96, .22, .111, .115),
                (.273, 1.302, .99, .14, .114, .108))
        below = lambda at: Vector((.230, -.020, min(1.367, at.z - .04)))
        cloth.plate("emberpauldron", [arc(*profile) for profile in profiles], {"shoulder": 1}, IRON, below, lining=PAD)
        cloth.plate("emberlame", [arc(*profile) for profile in cuff], body.UPPER, IRON, below, lining=PAD)

    # Bracer plates follow the same forearm bone as the wraps.
    rows = []
    for t, by in ((.12, .027), (.24, .035), (.61, .031), (.88, .020)):
        hand = [body.verts[body.points["arm5" + letter]].lerp(body.verts[body.points["arm6" + letter]], t)
                for letter in "pqrstv"]
        axis = sum(hand, Vector()) / len(hand)
        rows.append([p + (p - axis).normalized() * by for p in hand[1:5]])
    cloth.plate("emberbracer", rows, body.FORE, IRON, lambda at: Vector((.360, .036, at.z)), lining=PAD)
    cloth.mirror()
    arm_plate()

    # The cuirass follows the shirt, with a pointed oxblood body and a steel plate over the left chest.
    order = {name: i for i, name in enumerate(cloth.points)}
    shirt = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f]
                                  for f, material in zip(cloth.polygons, cloth.stuff) if material == LINEN])

    def shirt_front(x, z):
        hit = shirt.ray_cast((x, .45, z), (0, -1, 0))[0]
        return hit.y if hit is not None else .099

    def chest_panel(name, outline, profiles, material, base):
        cx = sum(x for x, _ in outline) / len(outline)
        cz = sum(z for _, z in outline) / len(outline)
        rows = []
        for scale, lift in profiles:
            ring = []
            for vx, vz in outline:
                x, z = cx + (vx - cx) * scale, cz + (vz - cz) * scale
                ring.append(Vector((x, base(x, z) + lift, z)))
            rows.append(ring)
        cloth.plate(name, rows, chest, material, lambda at: Vector((cx, 0, cz)),
                    closed=True, lining=PAD, thick=.006, rims=(0,))
        cloth.face([f"{name}{len(rows) - 1}_{k}" for k in range(len(outline))], material, (cx, 0, cz))

    cuirass = ((-.169, 1.279), (-.150, 1.372), (-.105, 1.429), (-.052, 1.416), (.010, 1.383),
               (.076, 1.425), (.132, 1.413), (.167, 1.359), (.174, 1.282), (.143, 1.217),
               (.057, 1.208), (.045, 1.173), (-.007, 1.159), (-.051, 1.177), (-.059, 1.211), (-.134, 1.221))
    chest_panel("cuirass", cuirass, ((1, .010), (.96, .022), (.89, .026), (.55, .031), (.12, .032)), CUIRASS, shirt_front)
    order = {name: i for i, name in enumerate(cloth.points)}
    cuirass_surface = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f]
                                           for f, material in zip(cloth.polygons, cloth.stuff) if material == CUIRASS])

    def over_cuirass(x, z):
        hit = cuirass_surface.ray_cast((x, .45, z), (0, -1, 0))[0]
        return max(shirt_front(x, z), hit.y) if hit is not None else shirt_front(x, z)

    # Each strap crosses the chest, passes over a shoulder and returns around the opposite ribs.
    torso = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f]
                                for f, material in zip(cloth.polygons, cloth.stuff)
                                if material == LINEN and max(abs(cloth.points[n].x) for n in f) < .222])
    return_path = (
        ((.132, .029, 1.485), (0, .28, 1)), ((.132, -.054, 1.484), (0, -.29, 1)),
        ((.128, -.098, 1.469), (0, -.93, .36)), ((.087, -.124, 1.402), (.10, -1, 0)),
        ((.018, -.131, 1.356), (0, -1, 0)), ((-.065, -.130, 1.319), (-.18, -1, 0)),
        ((-.147, -.102, 1.275), (-.57, -.83, 0)), ((-.181, -.052, 1.254), (-.90, -.44, 0)),
        ((-.193, .012, 1.249), (-1, 0, 0)), ((-.186, .072, 1.250), (-.83, .55, 0)),
    )
    strap_edges = []
    for name, front, width, lift, side in (
        ("crosslow", ((-.175, 1.258), (-.107, 1.285), (-.017, 1.317), (.076, 1.371), (.116, 1.427)), .044, .008, 1),
        ("crosshigh", ((.166, 1.258), (.096, 1.274), (.006, 1.313), (-.079, 1.356), (-.135, 1.419)), .050, .015, -1),
    ):
        route = [(Vector((x, over_cuirass(x, z), z)), Vector((0, 1, 0))) for x, z in front]
        route += [(Vector((side * x, y, z)), Vector((side * dx, dy, dz)).normalized())
                  for (x, y, z), (dx, dy, dz) in return_path]
        for i, (at, out) in enumerate(route):
            tangent = route[(i + 1) % len(route)][0] - route[i - 1][0]
            normal = tangent.cross(out).normalized()
            for k, across in enumerate((-.5, -.38, .38, .5)):
                pos = at + normal * (across * width)
                if i < len(front):
                    pos.y = over_cuirass(pos.x, pos.z)
                elif i >= len(front) + 2:  # The two shoulder points tuck under the cowl.
                    hit = torso.ray_cast(pos + out * .21, -out, .27)[0]
                    if hit is not None:
                        pos += out * max(0, (hit - pos).dot(out))
                pos += out * (lift + (.005 if k in (1, 2) else 0))
                cloth.add(f"{name}{i}_{k}", pos, chest)
        for i, (at, outward) in enumerate(route):
            j = (i + 1) % len(route)
            below = at.lerp(route[j][0], .5) - (outward + route[j][1]).normalized() * .12
            for k in range(3):
                cloth.face(f"{name}{i}_{k} {name}{i}_{k+1} {name}{j}_{k+1} {name}{j}_{k}", HARNESS, below)
            strap_edges.extend((cloth.points[f"{name}{i}_{k}"], cloth.points[f"{name}{j}_{k}"]) for k in (0, 3))

    badge_center = (-.089, 1.324)
    badge_scale = .72
    shield_outline = ((-.112, 1.407), (-.174, 1.346), (-.169, 1.318), (-.093, 1.248),
                      (-.065, 1.251), (-.005, 1.301), (-.005, 1.327), (-.083, 1.404))
    shield = [(badge_center[0] + (x - badge_center[0]) * badge_scale,
               badge_center[1] + (z - badge_center[1]) * badge_scale) for x, z in shield_outline]
    chest_panel("chestshield", shield, ((1, .018), (.98, .023), (.83, .027), (.67, .031), (.19, .034)), CHEST_PLATE, over_cuirass)

    # Turn a wide fold down over the shoulder seams and over the upper edge of the hanging cloak.
    turns = np.linspace(0, math.tau, 40, endpoint=False)
    collar_rows = (
        # Half width, front/back depth, and height at the side, clasp and nape.
        (.077, .101, .093, 1.548, 1.486, 1.559),
        (.112, .132, .121, 1.573, 1.503, 1.582),
        (.147, .149, .146, 1.550, 1.474, 1.563),
        (.181, .163, .168, 1.521, 1.449, 1.532),
        (.211, .186, .186, 1.518, 1.440, 1.521),
        (.249, .205, .203, 1.492, 1.419, 1.495),
        (.280, .210, .216, 1.461, 1.398, 1.462),
        (.284, .206, .214, 1.448, 1.390, 1.449),
        (.271, .196, .201, 1.447, 1.398, 1.455),
    )
    order = {name: i for i, name in enumerate(cloth.points)}
    shoulders = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f]
                                    for f, material in zip(cloth.polygons, cloth.stuff)
                                    if material in (LINEN, CUIRASS, HARNESS, CHEST_PLATE)])
    for r, (wide, ahead, behind, height, low_front, low_back) in enumerate(collar_rows):
        for c, turn in enumerate(turns):
            side, front = math.sin(turn), math.cos(turn)
            gathers = math.sin(3 * turn + .21) * math.sin(turn / 2 + .24)**2
            x = wide * side
            y = -.013 + (ahead if front > 0 else behind) * front
            z = height + (low_front - height) * max(0, front)**2.1 + (low_back - height) * max(0, -front)**1.6
            if r >= 2:
                x *= 1 - .10 * max(0, side)
                x += .011 * gathers
                y += .011 * gathers * front
                z += .014 * gathers
                # Fit over the sleeves and tuck the right fold under the pauldron.
                tuck = max(0, (side - .52) / .48)**2 * min(1, (r - 2) / 3)
                z -= .022 * tuck
                at = Vector((x, y, z))
                out = Vector((.24 * side, .86 * front, .85 - .49 * abs(front))).normalized()
                hit = shoulders.ray_cast(at + out * .22, -out, .28)[0]
                if hit is not None:
                    clearance = (.013, .012, .026, .023, .016, .014, .007)[r - 2]
                    at += out * max(0, (hit - at).dot(out) + clearance)
                x, y, z = at
            load = float(np.interp(r, (2, 8), (0, .44))) * abs(side)**2
            suffix = "_r" if side > 0 else "_l"
            held = {"chest": 1 - load, "clavicle" + suffix: .71 * load, "shoulder" + suffix: .29 * load} if load > .001 else chest
            cloth.add(f"cowl{r}_{c}", (x, y, z), held)
    collar_faces = []
    for r in range(len(collar_rows) - 1):
        for c in range(len(turns)):
            d = (c + 1) % len(turns)
            face = [f"cowl{r}_{c}", f"cowl{r}_{d}", f"cowl{r+1}_{d}", f"cowl{r+1}_{c}"]
            centre = sum((cloth.points[n] for n in face), Vector()) / 4
            radial = Vector((centre.x, centre.y + .013, 0)).normalized()
            up = Vector((0, 0, 1))
            outward = up - radial if r == 0 else -up if r == 7 else up + radial
            cloth.face(face, MANTLE, centre - outward)
            collar_faces.append(face)
    fold_edges = [(cloth.points[f"cowl{r}_{c}"], cloth.points[f"cowl{r}_{(c+1) % len(turns)}"])
                  for r in (3, 6) for c in range(len(turns))]
    lip_edges = [(cloth.points[f"cowl7_{c}"], cloth.points[f"cowl7_{(c+1) % len(turns)}"]) for c in range(len(turns))]
    order = {name: i for i, name in enumerate(cloth.points)}
    folded_collar = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in collar_faces])
    clasp = Vector((-.036, .208, 1.408))
    snug = folded_collar.ray_cast((clasp.x, .48, clasp.z), (0, -1, 0))[0]
    if snug is not None:
        clasp.y = snug.y + .008
    for r, (radius, depth) in enumerate(((.017, -.009), (.019, 0), (.012, .003))):
        for c in range(8):
            angle = c * math.tau / 8
            cloth.add(f"mantlepin{r}_{c}", clasp + Vector((radius * math.sin(angle), depth, radius * math.cos(angle))), chest)
    for c in range(8):
        d = (c + 1) % 8
        for r in (0, 1):
            cloth.face(f"mantlepin{r}_{c} mantlepin{r}_{d} mantlepin{r + 1}_{d} mantlepin{r + 1}_{c}", PEWTER, clasp - Vector((0, 1, 0)))
    cloth.face([f"mantlepin2_{c}" for c in range(8)], IRON, clasp - Vector((0, 1, 0)))

    order = {name: i for i, name in enumerate(cloth.points)}
    waistband = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons
                                      if all(n.startswith(("belly", "belt", "hem", "under")) for n in f)])

    def coat(turn, z, extra=0):
        angle = math.radians(turn)
        s, c = math.sin(angle), math.cos(angle)
        shape = (abs(s)**2.45 + abs(c)**2.45)**(-1 / 2.45)
        wide = float(np.interp(z, (.51, .67, .85, 1.008), (.268, .253, .235, .204)))
        deep = float(np.interp(z, (.51, .67, .85, 1.008), (.209, .205, .199, .178)))
        loose = Vector((s * wide * shape, c * deep * shape, z))
        direction = Vector((s, c, 0))
        if z > .945:
            centre = Vector((0, -.012, max(z, .989)))
            hit = waistband.ray_cast(centre + direction * .32, -direction)[0]
            if hit is not None:
                snug = Vector((hit.x, hit.y, z)) + direction * .004
                loose = loose.lerp(snug, min(1, (z - .945) / .057))
        return loose + direction * extra

    # Split knees free for running. Adjacent strips share skin weights and use the game's cloth solver.
    joints = (.938, .761, .607, .513)
    for k in range(10):
        cloth.strip(f"skirtember{k}", [coat(36 * k, z) for z in joints])

    def fold_weights(turn, z):
        loose = float(np.interp(z, (.896, .961), (1, 0)))
        if not loose:
            return waist_weight(z)
        strip = turn % 360 / 36
        first, fraction = int(strip), strip % 1
        a = float(np.interp(z, (.735, .797), (1, 0)))
        b = float(np.interp(z, (.579, .638), (1, 0)))
        weights = {"hips": 1 - loose} if loose < 1 else {}
        for k, blend in ((first, 1 - fraction), ((first + 1) % 10, fraction)):
            for j, span in enumerate((1 - a, a * (1 - b), a * b)):
                own = blend * span * loose
                if own > .001:
                    weights[f"skirtember{k}_{j}"] = own
        return weights

    hem_edges = []
    for title, start, stop, lows, stuff in (
        ("coatright", 5, 68, (.548, .548, .555, .563, .580, .593, .608, .634, .645), TAIL),
        ("coatleft", -6, -64, (.535, .534, .543, .551, .566, .580, .595, .614, .637), TAIL),
        ("coatback", 75, 285, (.606, .595, .566, .562, .552, .552, .562, .566, .591, .606), VEST),
    ):
        count = len(lows)
        for c, low in enumerate(lows):
            angle = start + (stop - start) * c / (count - 1)
            for r in range(8):
                f = r / 7
                turn = angle + (1 if start > 0 else -1) * (4 * f if abs(angle) < 15 else 0)
                z = 1.010 + (low - 1.010) * f
                offset = .017 * f * math.sin(c * 2.2)
                at = coat(turn, z, offset)
                weight = fold_weights(turn, z)
                sway = max(0, (f - .48) * .009)
                cloth.add(f"{title}{r}_{c}", at, weight, sway)
                cloth.add(f"{title}{r}_{c}_in", coat(turn, z, offset - .008), weight, sway)
        for r in range(7):
            for c in range(count - 1):
                names = [f"{title}{r}_{c}", f"{title}{r}_{c+1}", f"{title}{r+1}_{c+1}", f"{title}{r+1}_{c}"]
                centre = (0, 0, cloth.points[names[-1]].z)
                cloth.face(names, stuff, centre)
                cloth.face([n + "_in" for n in names], VEST, centre, True)
        rim = ([f"{title}7_{c}" for c in range(count)] + [f"{title}{r}_{count-1}" for r in range(6, -1, -1)]
               + [f"{title}0_{c}" for c in range(count - 2, -1, -1)] + [f"{title}{r}_0" for r in range(1, 7)])
        for a, b in zip(rim, rim[1:] + rim[:1]):
            middle = (cloth.points[a] + cloth.points[b]) / 2
            cloth.face([a, b, b + "_in", a + "_in"], stuff, middle + (Vector((0, 0, .1)) if a.startswith(title + "7") else Vector()))
            if stuff == TAIL:
                hem_edges.append((cloth.points[a], cloth.points[b]))

    # A close waist belt built on the same contour as the roots of the coat tails.
    belt_z = 1.040
    belt_profile = ((.038, -.002), (.038, .010), (.031, .018), (-.031, .019), (-.038, .012), (-.038, -.002))
    for r, (height, extra) in enumerate(belt_profile):
        z = belt_z + height
        for c in range(36):
            cloth.add(f"emberbelt{r}_{c}", coat(c * 10, z, extra), waist_weight(z))
    for r in range(len(belt_profile) - 1):
        for c in range(36):
            d = (c + 1) % 36
            level, _ = belt_profile[r]
            hub = (0, 0, belt_z + level + (.1 if r >= 3 else -.1))
            cloth.face(f"emberbelt{r}_{c} emberbelt{r}_{d} emberbelt{r+1}_{d} emberbelt{r+1}_{c}", LEATHER, hub)

    frame = ((-.70, 1), (.70, 1), (1, .70), (1, -.70), (.70, -1), (-.70, -1), (-1, -.70), (-1, .70))
    buckle_x = .021
    for r, (width, height, depth) in enumerate(((.043, .036, .024), (.042, .035, .033), (.029, .024, .035),
                                               (.027, .022, .025))):
        for c, (u, v) in enumerate(frame):
            x, z = buckle_x + u * width, belt_z + v * height
            cloth.add(f"beltframe{r}_{c}", (x, shirt_front(x, z) + depth, z), waist_weight(z))
    for r in range(3):
        for c in range(8):
            d = (c + 1) % 8
            cloth.face(f"beltframe{r}_{c} beltframe{r}_{d} beltframe{r+1}_{d} beltframe{r+1}_{c}", PEWTER, (buckle_x, 0, belt_z))
    for c, (x, z) in enumerate(((-.013, -.006), (.032, -.005), (.037, .001), (.028, .006), (-.013, .006))):
        x, z = x + buckle_x, z + belt_z
        cloth.add(f"belttongue{c}", (x, shirt_front(x, z) + .043, z), waist_weight(z))
    cloth.face([f"belttongue{c}" for c in range(5)], PEWTER, (0, 0, belt_z))

    # The pouch hangs from the new belt and follows the coat at the hip.
    turn = -53
    bearing = math.radians(turn)
    outward = Vector((math.sin(bearing), math.cos(bearing), 0))
    across_hip = Vector((math.cos(bearing), -math.sin(bearing), 0))
    for r, (z, width, depth) in enumerate(((1.055, .037, .012), (1.022, .043, .035), (.955, .047, .043), (.928, .036, .030))):
        anchor = coat(turn, z, .016)
        for c, (u, v) in enumerate(((-1, 0), (-.79, 1), (.79, 1), (1, 0))):
            cloth.add(f"emberbag{r}_{c}", anchor + across_hip * (u * width) + outward * (v * depth), waist_weight(z))
    for r in range(3):
        for c in range(3):
            cloth.face(f"emberbag{r}_{c} emberbag{r}_{c+1} emberbag{r+1}_{c+1} emberbag{r+1}_{c}",
                       POUCH, coat(turn, .975) - outward * .028)
    for r in (0, 3):
        cloth.face([f"emberbag{r}_{c}" for c in range(4)], POUCH, coat(turn, .988) - outward * .018)

    # A merlot riding cape, with a blue-grey lining. Its upper piece follows the torso.
    cape_rows = ((1.497, .187, -.195), (1.403, .208, -.215), (1.275, .240, -.227), (1.115, .261, -.242),
                 (.966, .285, -.253), (.798, .307, -.276), (.665, .321, -.287), (.537, .326, -.296),
                 (.433, .333, -.318), (.300, .337, -.337))
    cape_rag = (.026, -.022, .018, -.008, .024, .045, .004, .019, .008, .049, .030, -.008, .027, -.017, .021)
    columns = len(cape_rag)

    def cape_point(r, c):
        z, wide, y = cape_rows[r]
        u = (2 * c / (columns - 1) - 1)
        fold = math.cos(c * math.pi * .61) * (.003 + .013 * r / 9)
        arc = (.064 if r == 0 else .034 + .046 * r / 9) * u**2
        worn = cape_rag[c] - .040 * max(0, u) if r == 9 else 0
        return Vector((wide * u, y + arc + fold, z - (.010 * u**2 if r < 3 else 0) + worn))

    for i in range(5):
        c = round(i * (columns - 1) / 4)
        cloth.strip(f"embercape{i}", [cape_point(r, c) for r in (4, 6, 8, 9)])
    for r in range(len(cape_rows)):
        for c in range(columns):
            p = cape_point(r, c)
            if r < 4:
                spine = (0, .13, .58, .79)[r]
                weights = {"chest": 1} if not spine else {"chest": 1 - spine, "spine": spine}
            else:
                segment = (0, 0, 1, 1, 2, 2)[r - 4]
                k = 4 * c / (columns - 1)
                base = min(int(k), 3)
                weights = {f"embercape{base+i}_{segment}": w for i, w in enumerate((1 - (k - base), k - base)) if w > .001}
            sway = max(0, r - 2) * .0017
            cloth.add(f"embercape{r}_{c}", p, weights, sway)
            cloth.add(f"embercape{r}_{c}_in", p + Vector((0, .009, 0)), weights, sway)
    cape_edges = []
    for r in range(9):
        for c in range(columns - 1):
            names = [f"embercape{r}_{c}", f"embercape{r}_{c+1}", f"embercape{r+1}_{c+1}", f"embercape{r+1}_{c}"]
            cloth.face(names, CAPE, (0, .25, 1))
            cloth.face([n + "_in" for n in names], REVERSE, (0, -.75, 1))
    rim = ([f"embercape9_{c}" for c in range(columns)] + [f"embercape{r}_{columns-1}" for r in range(8, -1, -1)]
           + [f"embercape0_{c}" for c in range(columns - 2, -1, -1)] + [f"embercape{r}_0" for r in range(1, 9)])
    for a, b in zip(rim, rim[1:] + rim[:1]):
        cloth.face([a, b, b + "_in", a + "_in"], MANTLE, (0, -.24, .89))
        cape_edges.append((cloth.points[a], cloth.points[b]))

    iron_edges = cloth.edges[IRON]
    pin = np.array(clasp)
    cloak_wool = ["140b10", "200e16", "2e141c", "3b1b25", "4b2330", "5a2c38"]
    cloak_lining = ["192124", "243235", "303f42", "3c4f51", "526563"]

    def paint(p, n, stuff):
        x, y, z = p.T
        q = np.stack([np.abs(x), y, z], axis=1)
        shade = (n[:, 2] > .38).astype(int) - (n[:, 2] < -.27)
        row = np.round(z * DENSITY)
        across = np.round((x + .6 * y) * DENSITY)
        weave = threads(np.round(x * DENSITY), np.round(y * DENSITY), row)
        front = n[:, 1] > .34
        fold = slashes(q, front, (((.172, 1.330), (.113, 1.258)), ((.160, 1.254), (.111, 1.178)),
                                 ((.148, 1.113), (.104, 1.061)), ((.077, .946), (.101, .614)), ((.164, .895), (.142, .619))), .007)
        shade_cloth = shade - weave - fold
        edge = plate_edge(p, hem_edges)
        hem = (stuff == TAIL) & (edge < .027)
        ivory = dye(EMBER_LINEN, 4 + shade_cloth - ((z < .70) & (cloth_wear(p, 1.6) > .66)))
        trim = dye(EMBER_PEWTER, np.where(edge < .009, 1, 3) - (np.mod(row + across, 5) == 0))
        result = np.where(hem[:, None], trim, ivory)

        vest = dye(EMBER_WOOL, 2 + shade_cloth - (z < 1.252))
        result = np.where((stuff == VEST)[:, None], vest, result)
        rim = plate_edge(p, cloth.edges[CUIRASS])
        engraved = slashes(q, front, (((.079, 1.374), (.141, 1.288)), ((.142, 1.288), (.098, 1.237)),
                                      ((.039, 1.204), (.018, 1.180))), .006)
        shell = np.where(rim < .010, 1, np.where(rim < .017, 4, 2 + shade - engraved))
        shell = dye(EMBER_WOOL, shell)
        edge_strap = plate_edge(p, strap_edges)
        saddle_stitch = (edge_strap > .004) & (edge_strap < .012) & (np.mod(across + row, 4) < 1)
        straps = dye(EMBER_HIDE, 2 + shade - (edge_strap < .006) + saddle_stitch)
        shield_edge = plate_edge(p, cloth.edges[CHEST_PLATE])
        shield_tone = np.where(shield_edge < .007, 1, np.where(shield_edge < .014, 4, 2 + shade))
        shield_color = dye(EMBER_IRON, shield_tone)
        # A small stylized ember set into the plate.
        u, v = (x - badge_center[0]) / badge_scale, (z - badge_center[1]) / badge_scale
        ember = (np.abs(u + .20 * v) < .020 - 5.5 * v**2) & (v > -.021) & (v < .034)
        hollow = (np.abs(u - .002) < .006) & (v > -.018) & (v < .008)
        emblem = ember & ~hollow & (shield_edge > .015)
        shield_color = np.where(emblem[:, None], dye(EMBER_PEWTER, 1 + shade), shield_color)
        lap = np.mod(np.round((z + .36 * y + .19 * np.abs(x)) * DENSITY), 6)
        binding = dye(EMBER_HIDE, 2 + shade - (lap == 0) + (lap == 3))
        result = np.where((stuff == BINDING)[:, None], binding, result)

        over = plate_edge(p, cape_edges)
        pleat = np.cos(x * (39 + 11 * (1 - z)) + 3.4 * z + .47 * np.sin(x * 43 - z * 4))
        faded = (over < .035) & (z < .55) & (cloth_wear(p, 4.3) > .28)
        crease = plate_edge(p, fold_edges)
        lip = plate_edge(p, lip_edges)
        folds = 3 + shade + (n[:, 2] > .54) - 2 * (crease < .012) - (lip < .005)
        fold_ridge = (crease > .014) & (crease < .024) & (n[:, 2] > .20)
        mantle = dye(cloak_wool, folds + fold_ridge)
        cloth_color = dye(cloak_wool, 3 + shade - faded)
        fold_color = dye(cloak_wool, 3 + shade - faded + np.sign(pleat).astype(int))
        outward = np.round(cloth_color + (.63 * np.abs(pleat))[:, None] * (fold_color - cloth_color))
        inward = dye(cloak_lining, 3 + shade + (pleat < -.5) - (pleat > .5))
        outward = np.where(((over > .014) & (over < .024))[:, None], dye(cloak_wool, 4 + shade), outward)
        inward = np.where((over < .022)[:, None], dye(cloak_wool, 1 + shade), inward)
        belt_edge = np.abs(z - belt_z)
        belt_stitch = (np.abs(belt_edge - .026) < .004) & (np.mod(across, 3) == 0)
        belt = dye(EMBER_HIDE, 2 + shade + belt_stitch - (belt_edge > .033))
        flap_line = .996 + .14 * (x + .15)
        pouch = dye(EMBER_HIDE, 2 + shade + (z > flap_line) - (np.abs(z - flap_line) < .005))
        clasp_at = np.abs(p - pin)
        device = (clasp_at[:, 0] + .70 * clasp_at[:, 2] < .0085) & (clasp_at[:, 1] < .010)
        iron = np.where(device[:, None], dye(EMBER_PEWTER, 3 + shade), emberguard_iron(q, n, plate_edge(q, iron_edges)))
        for material, color in ((MANTLE, mantle), (CAPE, outward), (REVERSE, inward), (IRON, iron), (LEATHER, belt),
                                (PEWTER, dye(EMBER_PEWTER, 3 + shade)), (PAD, dye(EMBER_HIDE, 1 + shade)),
                                (CUIRASS, shell), (CHEST_PLATE, shield_color), (HARNESS, straps), (POUCH, pouch)):
            result = np.where((stuff == material)[:, None], color, result)
        return result

    return cloth.result(paint)


def emberguard_breeches():
    """Fitted wine breeches, fluted knee plates and oxblood leather boot panels."""
    legs = [("hem", .765, (.117, .000), .096, .104, body.THIGH),
            ("thigh", .648, (.130, -.003), .084, .099, body.THIGH),
            ("over", .562, (.142, -.004), .076, .094, body.THIGH),
            ("knee", .510, (.147, -.005), .075, .088, KNEE_WEIGHTS),
            ("under", .462, (.150, -.013), .075, .087, body.SHIN),
            ("calf", .403, (.156, -.025), .077, .089, body.SHIN),
            ("tuck", .349, (.160, -.039), .071, .084, body.SHIN)]
    folds = [(.273, .062, .075, .005, 55, ()), (.218, .061, .071, 0, 90, ()),
             (.169, .054, .065, 0, 90, ())]
    points, faces, _, boots, weights = trousers(legs, folds, None)
    cloth = Cloth()
    WOOL, LEATHER, KNEE, BOOT_GUARD, LINING, BELT, BUCKLE = range(7)
    for i, (at, held) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, held)
    for f, leather in zip(faces, boots):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(LEATHER if leather else WOOL)

    outline = ((0, 1), (.61, .92), (.97, .53), (1, -.21), (.69, -.75), (0, -1), (-.69, -.75), (-1, -.21), (-.97, .53), (-.61, .92))
    centre = Vector((.149, .103, .508))
    rows = [[centre + Vector((u * w, forward - 3 * (u * w)**2, v * h)) for u, v in outline]
            for w, h, forward in ((.076, .091, 0), (.073, .086, .008), (.061, .072, .015),
                                   (.036, .048, .027), (.001, .001, .034))]
    cloth.plate("embercop", rows, {"knee": 1}, KNEE, lambda at: Vector((.147, 0, .513)), closed=True, rims=(0,), lip=.012)

    rows = []
    for z, x, width, y, deep in ((.386, .157, .091, -.031, .104), (.366, .158, .090, -.036, .101),
                                 (.299, .164, .077, -.047, .092), (.205, .167, .066, -.044, .077),
                                 (.159, .169, .062, -.042, .072)):
        rows.append([Vector((x + width * math.sin(t), y + deep * math.cos(t),
                             z - .013 * abs(math.sin(t)) if z > .36 else z)) for t in np.linspace(-1.32, 1.32, 9)])
    cloth.plate("bootguard", rows, body.SHIN, BOOT_GUARD, lambda at: Vector((.164, -.047, at.z)), lining=LINING, thick=.006)
    cloth.mirror()
    rim = cloth.edges[BOOT_GUARD]
    knee = cloth.edges[KNEE]
    high_waist(cloth, WOOL, BELT, BUCKLE)

    def paint(p, n, stuff):
        x, y, z = p.T
        q = np.stack((np.abs(x), y, z), axis=1)
        side = q[:, 0]
        shade = (n[:, 2] > .38).astype(int) - (n[:, 2] < -.26)
        front = n[:, 1] > .36
        row = np.round(z * DENSITY)
        thread = threads(np.round(x * DENSITY), np.round(y * DENSITY), row)
        creases = slashes(q, front, (((.033, .818), (.110, .763)), ((.162, .709), (.214, .652)),
                                     ((.125, .594), (.194, .572)), ((.121, .451), (.191, .427))), .006)
        wool = dye(EMBER_WOOL, 2 + shade - thread - creases)
        kneestrap = (np.abs(z - .554 + .06 * y) < .012) | (np.abs(z - .460 - .09 * y) < .012)
        wool = np.where(kneestrap[:, None], dye(EMBER_HIDE, 1 + shade), wool)
        hide = dye(EMBER_HIDE, 2 + shade - (z < .029) - (np.abs(z - .216 - .18 * y) < .007))
        toe = front & (y > .103) & (z > .026)
        hide = np.where(toe[:, None], dye(EMBER_WOOL, 2 + shade), hide)
        result = np.where(((stuff == LEATHER) | (z < .374))[:, None], hide, wool)
        edge = plate_edge(q, rim)
        ridge = np.abs(side - .162) < .012
        panel = dye(EMBER_WOOL, 2 + shade + ridge - (cloth_wear(p, 2.6) > .71))
        piping = np.where(edge < .009, 3, 1)
        guard = np.where((edge < .020)[:, None], dye(EMBER_HIDE, piping), panel)
        result = np.where((stuff == BOOT_GUARD)[:, None], guard, result)
        result = np.where((stuff == LINING)[:, None], dye(EMBER_HIDE, 1 + shade), result)
        result = np.where((stuff == BELT)[:, None], dye(EMBER_HIDE, north_leather(p, n, cloth.edges[BELT], False)), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(EMBER_PEWTER, buckle_tone(n)), result)
        return np.where((stuff == KNEE)[:, None], emberguard_iron(q, n, plate_edge(q, knee)), result)

    return cloth.result(paint)


def steel(p, n, own, edges, rivets, spots, fluted=False):
    """Tones for plates of steel: bright along the edges, then a dark line, with a few scratches. rivets: (spot, size). fluted: another fine line inside, for big plates."""
    u, v = spots
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    chance = np.modf(np.abs(np.sin(np.floor(u / 4) * 12.9898 + np.floor(v / 4) * 78.233) * 43758.5453))[0]
    far = plate_edge(q, edges[own])
    tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.12, 1, 2))
    tone = np.where((chance > .95) & (np.mod(v, 4) == 1), tone - 1, tone)
    tone = np.where((far > .006) & (far < .013), 1, np.where(far <= .006, 4, tone))
    if fluted:
        tone = np.where((far > .020) & (far < .027), tone + 1, tone)
    for at, wide in rivets:
        gap = np.linalg.norm(q - np.array((abs(at[0]), at[1], at[2])), axis=1)
        tone = np.where(gap < wide * 1.7, 1, tone)
        tone = np.where(gap < wide * .9, 5, tone)
    return dye(KNIGHT_STEEL, tone)


# Half of a stag's head, from the middle out and from the top down. One letter is one pixel.
STAG = """
...........#.....
......#....#...#.
......##..##..##.
..#...##..##..##.
..##..##..##.###.
..##..##..#####..
..###.##.#####...
...##.#######....
...#########.....
....#######......
....#####........
...#####.........
..####...........
..###.....####...
####...#######...
############.....
##########.......
#######..........
######...........
######...........
#####............
#####............
####.............
####.............
####.............
###..............
###..............
##...............
##...............
#................
""".split()


def knight_surcoat():
    """A blue surcoat with a stag's head over a mail shirt, split in front with a pale border. Steel over it: a neck guard, layered
    shoulders, forearms and hands. Every plate hangs on a single bone. Two belts with pouches, and a strap across the chest."""
    cloth = Cloth()
    SURCOAT, MAIL, SHIRT, GLOVE, STRAP, BUCKLE, POUCH, LINING, CREST, GUARD, TOP, CAP, LAME, LOWER, FOREARM, HAND = range(16)
    rivets = []
    HIPS, CHEST, letters = {"hips": 1}, {"chest": 1}, "pqrstv"
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        near = near + (normal if normal.dot(near - inside(near)) > 0 else -normal) * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # The neck ends under the neck guard, and a dark padded collar stands up inside that, close round his neck to just under the jaw.
    neck = [(0, .095, 1.448), (.046, .085, 1.460), (.086, .045, 1.485), (.094, -.010, 1.510), (.070, -.082, 1.503), (0, -.102, 1.495)]
    for i, at in enumerate(neck):
        cloth.add(f"neck{i}", at, CHEST)
    stand = [(0, .084, 1.512), (.042, .076, 1.522), (.073, .043, 1.545), (.084, -.007, 1.562), (.072, -.062, 1.566), (.041, -.094, 1.562), (0, -.103, 1.560)]
    high = [(0, .063, 1.559), (.040, .055, 1.560), (.059, .028, 1.566), (.066, -.008, 1.579), (.063, -.043, 1.585), (.044, -.071, 1.586), (0, -.078, 1.586)]
    for i, at in enumerate(stand):
        out = Vector((at[0], at[1] + .01, 0)).normalized()
        cloth.add(f"stand0_{i}", Vector(at) - Vector((0, 0, .035)) + out * .004, CHEST)
        cloth.add(f"stand1_{i}", at, {"chest": .8, "head": .2})
        cloth.add(f"stand2_{i}", high[i], {"chest": .3, "head": .7})
        cloth.add(f"stand3_{i}", Vector(high[i]) - out * .018 - Vector((0, 0, .002)), {"chest": .1, "head": .9})
    for i in range(6):
        for r in range(3):
            quad(f"stand{r}_{i} stand{r}_{i + 1} stand{r + 1}_{i + 1} stand{r + 1}_{i}", SHIRT, (0, -.01, 1.53 if r < 2 else 1.0))
    for name in "pec0 pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .009, "arm1s": .007, "clav2": .010, "arm1p": .016, "arm0q": .012, "trap0": .008, "trap1": .008, "blade0": .009, "blade1": .009}.get(name, .013)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    core = {}

    def ring(name, source, by, towards=None, t=0.0, weight=None, outer=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out, more on the outside by `outer`."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * (by + outer * max(0, way.x * .8 + way.z * .4)), weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff):
        for high, low in zip(rows, rows[1:]):
            centre = (core[high] + core[low]) / 2
            if low.endswith("in"):  # The edge of an opening, from below or from above.
                centre = core[high] + (Vector((.1, .03, -.3)))
            for a, b in zip(letters, letters[1:] + letters[:1]):
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, centre)

    ring("arm2", "arm2", .014)
    for line in """
neck0 neck1 pec1 pec0
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, MAIL if all(name.startswith("arm") for name in line.split()) else SURCOAT)
    # The sleeves of the mail end in points under the shoulder plates.
    ring("mail1", "arm3", .018)
    ring("mail2", "arm3", .024, "arm4", .46, body.UPPER)
    sleeve(["arm2", "mail1"], MAIL)
    down = (core["mail2"] - core["mail1"]).normalized()
    pairs = list(zip(letters, letters[1:] + letters[:1]))
    for a, b in pairs:
        p, q_, middle = cloth.points["mail2" + a], cloth.points["mail2" + b], core["mail2"]
        for name, at in ((a, p), (a + "1", p.lerp(q_, .33)), (a + "2", p.lerp(q_, .67))):
            way = (at - middle).normalized()
            at = middle + way * max((at - middle).length, (p - middle).length * .97) + down * (.020 if name.endswith("1") else 0)
            cloth.add("point" + name, at, body.UPPER)
            cloth.add("point" + name + "_in", at - way * .005, body.UPPER)
        cloth.add("mail1" + a + "_in", cloth.points["mail1" + a] - (cloth.points["mail1" + a] - core["mail1"]).normalized() * .006, cloth.weights["mail1" + a])
    for a, b in pairs:
        low = ["point" + a, "point" + a + "1", "point" + a + "2", "point" + b]
        middle = (core["mail1"] + core["mail2"]) / 2
        quad(["mail1" + b, "mail1" + a] + low, MAIL, middle)
        quad(["mail1" + b + "_in", "mail1" + a + "_in"] + [n + "_in" for n in low], LINING, middle, True)
        for one, two in zip(low, low[1:]):
            quad([one, two, two + "_in", one + "_in"], MAIL, core["mail1"])
    ring("shirt1", "arm3", .006)
    ring("shirt2", "arm3", .014, "arm4", .62, body.UPPER)
    ring("shirt3", "arm4", .009)
    ring("shirt4", "arm4", .019, "arm5", .50, body.FORE)
    ring("shirt5", "arm5", .008, "arm6", .22, body.FORE)
    sleeve(["shirt1", "shirt2", "shirt3", "shirt4", "shirt5"], SHIRT)

    # Gloves, under the steel.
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
                cloth.add("glove_" + called[v], let_out(called[v], .003 if "_" in called[v] else .006, lambda at: middles[own]), body.weights[v])
        quad(["glove_" + called[v] for v in f], GLOVE, middles[own])

    # The trunk.
    LEVELS = ((1.215, .193, .167, .128), (1.110, .176, .162, .112), (1.055, .172, .159, .110), (1.000, .180, .160, .124), (.950, .197, .165, .152), (.900, .211, .169, .164),
              (.850, .230, .171, .169), (.780, .238, .173, .174), (.700, .242, .175, .178), (.340, .264, .190, .200))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.5 + abs(c)**2.5)**(-1 / 2.5)
        return Vector((s * size * wide, c * size * (front if c > 0 else back), z)) + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.215, None), ("belly", 1.120, {"spine": .95, "hips": .05}), ("blouse", 1.050, waist_weight(1.050)), ("tucked", .985, waist_weight(.985)))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z)
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z), weight or body.weights[body.points[f"rib{i}"]])
    for line in ("pec0 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, SURCOAT, (.06, -.01, 1.25))
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", SURCOAT, (0, 0, cloth.points[low + "0"].z))
    cloth.clear(SURCOAT, 1.22, 1.46, .006, arms=False)

    # --- Steel on both sides
    guard = [[Vector(at) for at in row] for row in (
        ((0, .102, 1.488), (.047, .092, 1.498), (.083, .052, 1.522), (.097, -.005, 1.543), (.084, -.066, 1.548), (.048, -.106, 1.544), (0, -.117, 1.541)),
        ((0, .108, 1.466), (.051, .098, 1.476), (.090, .054, 1.498), (.105, -.006, 1.518), (.092, -.074, 1.520), (.053, -.116, 1.514), (0, -.127, 1.511)))]
    guard.append([off_skin(*at, .034 if at[1] > -.05 else .042) for at in ((0, .12, 1.425), (.068, .11, 1.440), (.128, .055, 1.470), (.146, -.015, 1.497), (.128, -.092, 1.480), (.070, -.120, 1.462), (0, -.115, 1.452))])
    guard.append([off_skin(*at, by) for at, by in (((0, .16, 1.332), .031), ((.080, .14, 1.378), .032), ((.146, .080, 1.432), .032), ((.170, -.015, 1.490), .036), ((.146, -.110, 1.450), .040), ((.080, -.125, 1.415), .036), ((0, -.12, 1.380), .031))])
    cloth.plate("guard", guard, CHEST, GUARD, lambda at: Vector((0, -.010, at.z - .06)))
    for x, y, z in ((.108, .10, 1.424), (.052, .14, 1.392), (.118, -.11, 1.450)):
        rivets.append((off_skin(x, y, z, .026), .008))

    def arcs(*sections):
        """Arcs from front to back over the arm: middle, which way is outwards, how far, and how far to the front and back."""
        result = []
        for middle, out, far, wide in sections:
            out = Vector((out[0], 0, out[1])).normalized()
            row = []
            for degrees in (-92, -62, -31, 0, 31, 62, 92):
                s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
                size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
                row.append(Vector(middle) + out * (c * size * far) - Vector((0, s * size * wide, 0)))
            result.append(row)
        return result

    under = lambda at: Vector((.225, -.022, 1.36))
    cloth.plate("top", arcs(((.150, -.020, 1.440), (.12, 1), .084, .102), ((.198, -.020, 1.424), (.45, 1), .121, .122), ((.222, -.020, 1.403), (1, 1), .131, .130)), {"clavicle": 1}, TOP, under, lining=LINING)
    cloth.plate("cap", arcs(((.215, -.020, 1.405), (.75, 1), .118, .120), ((.232, -.020, 1.388), (1, .60), .119, .124), ((.240, -.022, 1.360), (1, .26), .115, .122)), {"shoulder": 1}, CAP, under, lining=LINING)
    cloth.plate("lame", arcs(((.238, -.022, 1.372), (1, .34), .104, .114), ((.250, -.024, 1.338), (1, .30), .106, .112), ((.256, -.025, 1.314), (1, .30), .106, .111)), {"upper_arm": 1}, LAME, lambda at: Vector((.252, -.025, at.z)), lining=LINING)
    cloth.plate("lower", arcs(((.254, -.025, 1.326), (1, .30), .098, .106), ((.262, -.026, 1.294), (1, .31), .101, .106), ((.272, -.028, 1.262), (1, .33), .106, .108)), {"upper_arm": 1}, LOWER, lambda at: Vector((.262, -.026, at.z)), lining=LINING)
    for title, columns in (("top1_", (1, 5)), ("cap1_", (1, 5)), ("lame1_", (1, 5)), ("lower1_", (1, 5))):
        rivets += [(cloth.points[f"{title}{c}"], .0075) for c in columns]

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

    for title, of, weight, rows in (("forearm", FOREARM, body.FORE, tube("arm5", "arm6", (.10, .024), (.24, .015), (.60, .014), (.92, .015))),
                                    ("hand", HAND, {"hand": 1}, tube("arm6", "palm", (-.22, .023), (.10, .013), (.45, .009), (.74, .009)))):
        cloth.plate(title, rows, weight, of, along(rows), closed=True, lip=.010)
        rivets += [(cloth.points[f"{title}1_{c}"], .007) for c in (1, 3)]
    cloth.mirror()

    # --- What hangs below the belts, on long strips of bones
    JOINTS = (.930, .750, .570, .400)

    def held(turn, z):
        if z > .950:
            return waist_weight(z)
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):  # Bends softly at the joints.
            past = float(np.interp(z, (JOINTS[k] - .045, JOINTS[k] + .045), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            for k, part in enumerate(parts):
                if own * part * loose > .001:
                    result[f"skirt{strip}_{k}"] = own * part * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])

    def layer(name, stuff, columns, top, out, rows=5, closed=False):
        """columns: (turn, how low it hangs there, how far out it folds). A turn may depend on the height."""
        count = len(columns)
        for r in range(rows + 1):
            for c, (turn, hem, fold) in enumerate(columns):
                t = r / rows
                z = top + (hem - top) * t
                turn = turn(z) if callable(turn) else turn
                sway = float(np.interp(z, (.50, .80), (.008, 0)))
                more = out * min(1, .35 + t * 1.6) + fold * min(1, t * 1.6)  # Flat where the belt holds it.
                cloth.add(f"{name}{r}_{c}", spot(turn, z, more), held(turn, z), sway)
                cloth.add(f"{name}{r}_{c}_in", spot(turn, z, more - (.003 if r else .012)), held(turn, z), sway)
        for c in range(count if closed else count - 1):
            d = (c + 1) % count
            for r in range(rows):
                q = [f"{name}{r}_{c}", f"{name}{r}_{d}", f"{name}{r + 1}_{d}", f"{name}{r + 1}_{c}"]
                z = cloth.points[q[3]].z
                q = q if columns[c][2] > columns[d][2] else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, z))
                    if z < .84:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, z), True)
            cloth.face([f"{name}{rows}_{c}", f"{name}{rows}_{d}", f"{name}{rows}_{d}_in", f"{name}{rows}_{c}_in"], stuff, (0, 0, 2))
            cloth.face([f"{name}0_{c}", f"{name}0_{d}", f"{name}0_{d}_in", f"{name}0_{c}_in"], stuff, (0, 0, 0))
        for c, beside in () if closed else ((0, 1), (count - 1, count - 2)):
            for r in range(rows):
                cloth.face([f"{name}{r}_{c}", f"{name}{r + 1}_{c}", f"{name}{r + 1}_{c}_in", f"{name}{r}_{c}_in"], stuff, cloth.points[f"{name}{r}_{beside}"])

    MAIL_HEMS = [.700 if c % 2 else .668 for c in range(40)]
    layer("shirttail", MAIL, [(c * 9, hem, .002 if c % 2 else 0) for c, hem in enumerate(MAIL_HEMS)], .985, -.008, 5, True)
    # The surcoat: two long pieces in front, which part below a point over his left leg, and one behind. The mail shows at the sides.
    SPLIT = .845
    right_edge, left_edge = (lambda z: float(np.interp(z, (.36, .60, SPLIT), (7, 1, -10.5)))), (lambda z: float(np.interp(z, (.34, .60, SPLIT), (-31, -23, -10.5))))
    share = lambda edge, side, t: lambda z: edge(z) + (side - edge(z)) * t
    right = [(share(right_edge, 66, c / 8), hem, .013 if c % 2 else 0) for c, hem in enumerate((.372, .384, .392, .400, .404, .410, .412, .420, .424))]
    left = [(share(left_edge, -66, c / 6), hem, .013 if c % 2 else 0) for c, hem in enumerate((.338, .362, .380, .392, .398, .408, .416))]
    behind = [(112 + c * 8.5, .404 + .020 * abs(c - 8) / 8, .016 if c % 2 else 0) for c in range(17)]
    layer("right", SURCOAT, right, .992, .004, 9)
    layer("left", SURCOAT, left, .992, .003, 9)
    layer("behind", SURCOAT, behind, .992, .003, 8)

    # Two belts, the lower one a little askew, and a thin one slung under them. The ends hang down from the buckles.
    BELTS = ((1.066, .016, .000, .007, 14), (1.018, .016, .005, .009, -13), (.956, .009, .026, .014, None))
    height = lambda b, turn: BELTS[b][0] + BELTS[b][2] * math.sin(math.radians(turn - 30))
    for b, (z, tall, _, out, buckle) in enumerate(BELTS):
        for j in range(24):
            for r, (up, more) in enumerate(((tall + .001, -.006), (tall, 0), (-tall, 0), (-tall - .001, -.006))):
                high = height(b, j * 15) + up
                cloth.add(f"belt{b}{r}_{j}", spot(j * 15, high, out + more), waist_weight(z))
        for j in range(24):
            d = (j + 1) % 24
            for r, at in enumerate((-.1, 0, .1)):
                cloth.face(f"belt{b}{r}_{j} belt{b}{r}_{d} belt{b}{r + 1}_{d} belt{b}{r + 1}_{j}", STRAP, (0, 0, z + at))
        if buckle is None:
            continue
        for title, wide, high, more in (("back", 9.5, .025, -.003), ("rim", 9.5, .025, .006), ("lip", 5.8, .015, .007), ("hole", 5.8, .015, .001)):
            for i, (x, up) in enumerate(((-1, .6), (-.7, 1), (.7, 1), (1, .6), (1, -.6), (.7, -1), (-.7, -1), (-1, -.6))):
                cloth.add(f"{title}{b}_{i}", spot(buckle + x * wide, height(b, buckle) + up * high, out + more), waist_weight(z))
        hub = spot(buckle, height(b, buckle), out)
        for i in range(8):
            d = (i + 1) % 8
            cloth.face(f"back{b}_{i} back{b}_{d} rim{b}_{d} rim{b}_{i}", BUCKLE, hub)
            cloth.face(f"rim{b}_{i} rim{b}_{d} lip{b}_{d} lip{b}_{i}", BUCKLE, (0, 0, z))
            cloth.face(f"lip{b}_{i} lip{b}_{d} hole{b}_{d} hole{b}_{i}", BUCKLE, hub, True)
        for name, x, up in (("a", -7.5, .003), ("b", 8, .003)):
            for side, way in ((0, 1), (1, -1)):
                cloth.add(f"prong{b}_{name}{side}", spot(buckle + x, height(b, buckle) + up * way, out + .009), waist_weight(z))
        cloth.face(f"prong{b}_a0 prong{b}_b0 prong{b}_b1 prong{b}_a1", BUCKLE, (0, 0, z))
    for name, turn, ends in (("tailA", 27, (1.010, .950, .885, .820)), ("tailB", -27, (1.000, .930, .860, .790, .735))):
        for i, z in enumerate(ends):
            at, across = spot(turn, z, .021), Vector((math.cos(math.radians(turn)), -math.sin(math.radians(turn)), 0)) * .0115
            for side, way in (("a", 1), ("b", -1)):
                low = Vector((0, 0, .012 if i == len(ends) - 1 and side == "a" else 0))
                cloth.add(f"{name}{i}{side}", at + across * way + low, held(turn, z), .001 * i)
                cloth.add(f"{name}{i}{side}_in", at + across * way + low - Vector((0, .005, 0)), held(turn, z), .001 * i)
        for i in range(len(ends) - 1):
            middle = sum((cloth.points[f"{name}{r}{side}{x}"] for r in (i, i + 1) for side in "ab" for x in ("", "_in")), Vector()) / 8
            for one, two in (("a", "b"), ("a_in", "b_in"), ("a", "a_in"), ("b", "b_in")):
                cloth.face([f"{name}{i}{one}", f"{name}{i}{two}", f"{name}{i + 1}{two}", f"{name}{i + 1}{one}"], STRAP, middle)
        last = f"{name}{len(ends) - 1}"
        cloth.face([last + "a", last + "b", last + "b_in", last + "a_in"], STRAP, middle)

    # A drawstring pouch on his right hip, and a small box behind it.
    BAG = 60
    base = spot(BAG, .920, .012)
    bagged = held(BAG, .905)
    count = 10
    for r, (z, wide) in enumerate(((.980, .022), (.966, .013), (.948, .030), (.915, .043), (.880, .044), (.856, .031), (.850, .002))):
        for i in range(count):
            a = math.radians(i * 360 / count)
            out, aside = Vector((math.sin(math.radians(BAG)), math.cos(math.radians(BAG)), 0)), Vector((math.cos(math.radians(BAG)), -math.sin(math.radians(BAG)), 0))
            cloth.add(f"bag{r}_{i}", Vector((base.x, base.y, z)) + out * (.012 + math.sin(a) * wide * .75) + aside * (math.cos(a) * wide), bagged)
    for r in range(6):
        for i in range(count):
            d = (i + 1) % count
            cloth.face(f"bag{r}_{i} bag{r}_{d} bag{r + 1}_{d} bag{r + 1}_{i}", POUCH, base + out * .012 + Vector((0, 0, cloth.points[f"bag{r + 1}_{i}"].z + (.02 if r > 3 else 0) - base.z)))
    BOX = 92
    box = spot(BOX, .950, .002)
    out, aside = Vector((math.sin(math.radians(BOX)), math.cos(math.radians(BOX)), 0)), Vector((math.cos(math.radians(BOX)), -math.sin(math.radians(BOX)), 0))
    for r, (z, wide, deep) in enumerate(((.995, .034, .010), (.985, .038, .028), (.930, .038, .030), (.915, .032, .020))):
        for i, (x, y) in enumerate(((-1, 0), (-.85, 1), (.85, 1), (1, 0))):
            cloth.add(f"box{r}_{i}", Vector((box.x, box.y, z)) + aside * (x * wide) + out * (y * deep), HIPS)
    for r in range(3):
        for i in range(3):
            cloth.face(f"box{r}_{i} box{r}_{i + 1} box{r + 1}_{i + 1} box{r + 1}_{i}", POUCH, box)
    for r in (0, 3):
        cloth.face([f"box{r}_{i}" for i in range(4)], POUCH, box)

    # A broad strap from his left shoulder to his right hip, front and back, lying on the surcoat.
    order = {n: i for i, n in enumerate(cloth.points)}
    chest = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f, of in zip(cloth.polygons, cloth.stuff) if of == SURCOAT and all(cloth.points[n].z > .98 for n in f)])

    def lying(turn, z, out):
        way, middle = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)), Vector((0, -.010, z))
        return middle + way * (chest.ray_cast(middle, way)[3] + out)

    path = [(-52, 1.420), (-38, 1.385), (-22, 1.340), (-6, 1.293), (10, 1.250), (26, 1.212), (44, 1.176), (64, 1.146), (86, 1.130), (108, 1.140), (130, 1.172), (150, 1.220), (168, 1.275), (186, 1.330), (204, 1.385), (220, 1.420)]
    trunk = lambda z: {"chest": 1} if z > 1.30 else {"chest": .7, "spine": .3} if z > 1.22 else {"chest": .35, "spine": .65} if z > 1.16 else {"spine": 1}
    for i, (turn, z) in enumerate(path):
        before, after = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        slope = Vector(((after[0] - before[0]) * .0030, after[1] - before[1])).normalized()
        for side, way in (("a", 1), ("b", -1)):
            own = (turn - slope.y * way * .016 / .0030, z + slope.x * way * .016)
            cloth.add(f"sling{i}{side}", lying(*own, .012), trunk(z))
            cloth.add(f"sling{i}{side}_in", lying(*own, .0005), trunk(z))
    for i in range(len(path) - 1):
        middle = Vector((0, -.01, path[i][1]))
        cloth.face(f"sling{i}a sling{i}b sling{i + 1}b sling{i + 1}a", STRAP, middle)
        for side, z in (("a", -.2), ("b", .2)):
            cloth.face(f"sling{i}{side} sling{i + 1}{side} sling{i + 1}{side}_in sling{i}{side}_in", STRAP, middle + Vector((0, 0, z)))
    a, b, over = path[4], path[6], .013
    for i, (t, w) in enumerate(((0, 1), (0, -1), (1, -1), (1, 1))):
        at = Vector(path[4 + (0 if t == 0 else 1)])
        slope = Vector(((b[0] - a[0]) * .0030, b[1] - a[1])).normalized()
        for title, by, more in (("clasp", .023, .017), ("claspin", .014, .0175), ("claspout", .023, .002)):
            shrink = .55 if title == "claspin" else 1
            centre = (18, 1.231)
            x, up = (t * 2 - 1) * .020 * shrink, w * by
            cloth.add(f"{title}{i}", lying(centre[0] + (x * slope.x - up * slope.y) / .0030, centre[1] + x * slope.y + up * slope.x, more), trunk(1.231))
    for i in range(4):
        d = (i + 1) % 4
        cloth.face(f"clasp{i} clasp{d} claspin{d} claspin{i}", BUCKLE, (0, -.01, 1.23))
        cloth.face(f"clasp{i} clasp{d} claspout{d} claspout{i}", BUCKLE, lying(18, 1.231, 0))

    # A little shield with his colours, riveted on the front of his left shoulder.
    hub, facing = Vector((-.184, .117, 1.402)), Vector((-.34, 1, .22)).normalized()
    aside = facing.cross(Vector((0, 0, 1))).normalized()
    up = aside.cross(facing)
    outline = ((-1, .85), (0, 1), (1, .85), (1, -.05), (.62, -.62), (0, -1), (-.62, -.62), (-1, -.05))
    for title, size, out in (("crest", 1, .006), ("crestin", 1, -.012)):
        for i, (x, y) in enumerate(outline):
            cloth.add(f"{title}{i}", hub + aside * (x * .030 * size) + up * (y * .040 * size) + facing * out, {"clavicle_l": 1})
    cloth.add("crest", hub + facing * .012, {"clavicle_l": 1})
    for i in range(8):
        d = (i + 1) % 8
        cloth.face(f"crest{i} crest{d} crest", CREST, hub - facing)
        cloth.face(f"crest{i} crest{d} crestin{d} crestin{i}", CREST, hub)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edges = {of: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in own] for of, own in cloth.edges.items()}
    hems = []
    for name, rows_, columns in (("right", 9, 9), ("left", 9, 7), ("behind", 8, 17)):
        spots = [[cloth.points[f"{name}{r}_{c}"] for c in range(columns)] for r in range(rows_ + 1)]
        sides = [[row[c] for row in spots] for c in (0, columns - 1)]
        for line in (spots[-1], *sides):
            hems += [(one, two) for one, two in zip(line, line[1:]) if line is not sides[0] or name == "behind" or one.z < SPLIT + .02 and two.z < SPLIT]
    stag = np.array([[letter == "#" for letter in line] for line in STAG])
    bow = np.array([lying(path[i][0], path[i][1], .004) for i in range(len(path))])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        turn = np.mod(np.degrees(np.arctan2(p[:, 0], forward)), 360)
        way = np.mod(turn + 180, 360) - 180
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        front, back, trunk_ = n[:, 1] > .35, n[:, 1] < -.35, side < .215

        # The surcoat: good wool, with long folds below the belts and a few creases over the chest.
        tone = 2 + shade - threads(np.abs(column), deep, row)
        creased = slashes(q, trunk_ & (front | back) & (z < 1.36) & (z > 1.0), (((.168, 1.320), (.125, 1.255)), ((.172, 1.260), (.130, 1.200)), ((.150, 1.160), (.125, 1.095)), ((.095, 1.135), (.090, 1.085))), .005)
        tone = np.where(creased, 1, tone)
        tone = np.where(slashes(q + (.009, 0, .004), trunk_ & (front | back) & (z < 1.36) & (z > 1.0), (((.168, 1.320), (.125, 1.255)), ((.172, 1.260), (.130, 1.200)), ((.150, 1.160), (.125, 1.095))), .004), 3, tone)
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == -1) & (z < 1.25) & (z > 1.0), 1, tone)
        edge_right, edge_left = np.interp(z, (.36, .60, SPLIT), (7, 1, -10.5)), np.interp(z, (.34, .60, SPLIT), (-31, -23, -10.5))
        hung = z < .985
        on_right, on_left = hung & (way >= (edge_right + edge_left) / 2) & (np.abs(way) < 90), hung & (way < (edge_right + edge_left) / 2) & (np.abs(way) < 90)
        ridge = np.where(on_right, (way - edge_right) / (66 - edge_right) * 8, np.where(on_left, (way - edge_left) / (-66 - edge_left) * 6, (turn - 112) / 8.5))
        fold = np.abs(np.mod(ridge, 2) - 1)  # 0 on a ridge.
        deepens = np.interp(z, (.55, .93), (.42, .16))
        tone = np.where(hung, np.where(fold < deepens * .55, 3, np.where(fold > 1 - deepens * .35, 0, np.where(fold > 1 - deepens, 1, tone))), tone)
        for b in (1, 2):
            low = BELTS[b][0] + BELTS[b][2] * np.sin(np.radians(turn - 30)) - BELTS[b][1]
            tone = np.where((z < low) & (z > low - .012), 0, tone)
        result = dye(KNIGHT_BLUE, tone)
        # Its pale border, equally wide along every edge, with a dark line inside.
        trim = np.where(hung & (z < .955), plate_edge(p, hems), 1)
        result = np.where((trim < .024)[:, None], dye(KNIGHT_BLUE, np.zeros(len(p))), result)
        result = np.where((trim < .0175)[:, None], dye(KNIGHT_PALE, 2 + (trim < .009)), result)
        # The stag, with a dark outline.
        x, y = np.abs(column).astype(int), (173 - row).astype(int)
        drawn = lambda x, y: np.where((x < stag.shape[1]) & (y >= 0) & (y < stag.shape[0]), stag[np.clip(y, 0, stag.shape[0] - 1), np.clip(x, 0, stag.shape[1] - 1)], False)
        near = np.any([drawn(np.abs(x + dx), y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)], axis=0)
        chested = front & (z > 1.09)
        result = np.where((chested & near)[:, None], dye(KNIGHT_BLUE, np.zeros(len(p))), result)
        result = np.where((chested & drawn(x, y))[:, None], dye(KNIGHT_PALE, np.full(len(p), 3)), result)
        sash = plate_edge(p, list(zip(bow, bow[1:])))
        result = np.where(((stuff == SURCOAT) & (sash < .027) & (z > 1.0))[:, None], dye(KNIGHT_BLUE, np.zeros(len(p))), result)  # In the shade of the strap.

        # Mail: rows of rings that lean one way and then the other.
        band, lean = np.mod(v, 3), np.where(np.mod(np.floor(v / 3), 2) == 0, 1, -1)
        ring_ = np.mod(u + lean * band, 3)
        links = np.where(ring_ == 0, 4, np.where(ring_ == 1, 3 - (band == 0), np.where(band == 1, 0, 1)))
        links = np.maximum(links - (n[:, 2] < -.35) - (hung & (np.abs(way) < 40) & (z > .78)), 0)
        result = np.where((stuff == MAIL)[:, None], dye(MAIL_TONES, links), result)
        # The padded shirt: quilted along the arms, and round the collar.
        tone = 2 + shade - (np.mod(np.where(side > .2, np.round((z + forward * .3) * 60), u), 4) == 0)
        result = np.where((stuff == SHIRT)[:, None], dye(GAMBESON_DARK, tone), result)
        # Gloves of dark leather, with steel scales down the backs of the fingers.
        out = n[:, 0] * np.sign(p[:, 0])
        result = np.where((stuff == GLOVE)[:, None], dye(KNIGHT_LEATHER, 1 + (out > .3)), result)
        scaled = (stuff == GLOVE) & (out > .25) & (z < .835)
        result = np.where(scaled[:, None], dye(KNIGHT_STEEL, np.where(np.mod(row, 4) == 0, 1, np.where(np.mod(row, 4) == 3, 4, 3))), result)

        # Leather: stitched along both edges, with holes near the buckles.
        tone = 2 + (chance(np.floor(u / 5), np.floor(v / 5)) > .8)
        for b, (_, tall, slope, *_rest) in enumerate(BELTS):
            level = np.abs(z - BELTS[b][0] - slope * np.sin(np.radians(turn - 30)))
            on = level < tall + .004
            tone = np.where(on & (level > tall - .004), 1, np.where(on & (level > tall - .010) & (np.mod(u, 3) != 0) & (b < 2), 4, tone))
            tone = np.where(on & (b < 2) & (level < .004) & (np.mod(u, 5) == 0) & front, 0, tone)
        slung = z > 1.10
        tone = np.where(slung & (sash > .011), 1, np.where(slung & (sash > .006) & (np.mod(u, 3) != 0), 4, tone))
        result = np.where((stuff == STRAP)[:, None], dye(KNIGHT_LEATHER, tone), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(BRASS, 1 + (n[:, 2] > -.2) * (n[:, 1] > .3) - (n[:, 2] < -.6)), result)
        tone = 2 + shade + (chance(np.floor(u / 3), 5) > .7) - (np.abs(z - .966) < .006) * 2
        flap = (side > .19) & (forward < .055)
        tone = np.where(flap, np.where(np.abs(z - .957) < .004, 0, np.where(z > .957, 3, 1)), tone)
        result = np.where((stuff == POUCH)[:, None], dye(KNIGHT_LEATHER, tone), result)
        result = np.where((stuff == LINING)[:, None], np.where((z < .95)[:, None], dye(KNIGHT_BLUE, (chance(u, v) > .9) * 1), dye(KNIGHT_STEEL, np.zeros(len(p)))), result)

        # Steel, with an engraved diamond and scrolls on the neck guard.
        for own in (GUARD, TOP, CAP, LAME, LOWER, FOREARM, HAND):
            result = np.where((stuff == own)[:, None], steel(p, n, own, edges, rivets, (u, v), own in (GUARD, TOP, FOREARM)), result)
        engraved = (stuff == GUARD) & front & (z < 1.452) & (z > 1.36)
        a, b = np.abs(column), row - 181
        diamond = np.abs(a) + np.abs(b)
        scroll = (b == 0) & (a > 5) & (a < 12) | (b == 1) & (a > 9) & (a < 14) | (np.abs(b) == 2) & (a > 3) & (a < 7)
        result = np.where((engraved & ((diamond == 4) | (diamond == 0) | scroll))[:, None], dye(KNIGHT_STEEL, np.zeros(len(p))), result)
        result = np.where((engraved & (diamond > 0) & (diamond < 4))[:, None], dye(KNIGHT_BLUE, 2 + (b > 0)), result)
        # The little shield.
        across, high = (p - np.array(hub)) @ np.array(aside), (p - np.array(hub)) @ np.array(up)
        rim = np.min([np.abs((across - x0 * .030) * (y1 - y0) * .040 - (high - y0 * .040) * (x1 - x0) * .030) / math.hypot((x1 - x0) * .030, (y1 - y0) * .040) for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])], axis=0)
        cx, cy = np.abs(np.round(across * DENSITY)), np.round(high * DENSITY)
        badge = (cy == cx - 1) | (cy == cx - 2)  # A chevron.
        tone = np.where(rim < .007, 4, 0)
        device = np.where(badge[:, None], dye(KNIGHT_PALE, np.full(len(p), 3)), dye(KNIGHT_BLUE, 2 + (across > 0)))
        return np.where((stuff == CREST)[:, None], np.where((rim < .007)[:, None], dye(KNIGHT_STEEL, tone), device), result)

    return cloth.result(paint)


def knight_greaves():
    """Dark padded breeches with a thick belt at the waist and a turned-up cuff, and steel from the knees down: knee cops with a wing on the outside, greaves
    with a ridge, and pointed shoes of overlapping plates. Every plate hangs on a single bone."""
    legs = [("hem", .765, (.117, .000), .104, .117, body.THIGH),
            ("thigh", .660, (.128, -.003), .098, .110, body.THIGH),
            ("roll", .648, (.129, -.003), .107, .119, body.THIGH),
            ("rolled", .598, (.134, .000), .106, .118, body.THIGH),
            ("under", .592, (.135, .000), .088, .100, body.THIGH),
            ("over", .556, (.139, .002), .080, .093, body.THIGH),
            ("knee", .508, (.144, .006), .074, .087, KNEE_WEIGHTS),
            ("below", .462, (.147, -.006), .072, .084, body.SHIN),
            ("calf", .345, (.155, -.036), .066, .078, body.SHIN)]
    points, polygons, _, boots, weights = trousers(legs, [(.262, .056, .064, 0, 90, ())], None)
    cloth = Cloth()
    PANTS, STRAP, BUCKLE, LINING, UPPER, KNEE, WING, SHINS, GREAVE = range(9)
    SHOE = 9  # And up: one kind for each plate of the shoe.
    rivets = []
    for f, own in zip(polygons, boots):
        if not own and max(points[i].z for i in f) > .47:  # The greaves are closed.
            for i in f:
                if f"p{i}" not in cloth.points:
                    cloth.add(f"p{i}", points[i], weights[i])
            cloth.polygons.append([f"p{i}" for i in f])
            cloth.stuff.append(PANTS)

    def wrap(centre, z, wide, deep, spread, bulge=0.0, count=9):
        """An arc round the front of the leg. bulge: how far its middle sticks out, in a ridge."""
        row = []
        for i in range(count):
            t = i / (count - 1) * 2 - 1
            a = math.radians(90 - t * spread)
            more = bulge * (1 - abs(t))**1.2
            row.append(Vector((centre[0] + math.cos(a) * (wide + more * .4), centre[1] + math.sin(a) * (deep + more), z - .010 * abs(t))))
        return row

    # Knees: one plate on the thigh, the cop on the knee, which turns half as far, and one on the shin.
    inside = lambda at: Vector((.146, -.02, at.z))
    cloth.plate("upper", [wrap((.142, .000), .612, .088, .101, 96, .004), wrap((.143, .001), .582, .090, .104, 100, .006), wrap((.143, .002), .552, .091, .105, 100, .008)], {"thigh": 1}, UPPER, inside, lining=LINING)
    cloth.plate("knee", [wrap((.144, .003), .566, .093, .106, 104, .008), wrap((.145, .003), .536, .095, .108, 108, .020), wrap((.145, .002), .508, .095, .108, 108, .026), wrap((.146, .000), .480, .093, .105, 106, .017), wrap((.146, -.002), .456, .090, .101, 102, .006)],
                {"knee": 1}, KNEE, inside, lining=LINING)
    cloth.plate("shins", [wrap((.147, -.003), .470, .086, .096, 100, .006), wrap((.148, -.007), .444, .087, .097, 100, .007), wrap((.149, -.010), .420, .088, .098, 98, .008)], {"shin": 1}, SHINS, inside, lining=LINING)
    hub = Vector((.246, -.012, .508))
    wing = [[hub + Vector((out - 1.5 * (math.sin(math.radians(k * 36)) * wide)**2 * 4, math.sin(math.radians(k * 36)) * wide, math.cos(math.radians(k * 36)) * tall)) for k in range(10)] for wide, tall, out in ((.050, .056, .002), (.042, .048, .008), (.018, .020, .013), (.0006, .0010, .015))]
    cloth.plate("wing", wing, {"knee": 1}, WING, lambda at: Vector((.146, -.012, .508)), closed=True, lip=.010, rims=(0,))
    rivets += [(hub + Vector((.015, 0, 0)), .010), (cloth.points["upper1_1"], .007), (cloth.points["upper1_7"], .007), (cloth.points["shins1_1"], .007), (cloth.points["shins1_7"], .007)]

    # Greaves: closed round the shin, shaped like the calf, with a ridge down the front and flared over the foot.
    rows = []
    for z, x, y, wide, deep in ((.448, .149, -.016, .080, .090), (.425, .150, -.022, .078, .088), (.370, .153, -.046, .080, .090), (.310, .157, -.056, .073, .083), (.240, .163, -.056, .060, .070), (.180, .168, -.052, .053, .062), (.140, .171, -.048, .055, .064), (.112, .173, -.044, .064, .075)):
        rows.append([Vector((x + math.cos(math.radians(k * 30)) * wide, y + math.sin(math.radians(k * 30)) * (deep + (.010 if k == 3 else 0)), z)) for k in range(12)])
    middle = lambda at: Vector((float(np.interp(at.z, (.11, .45), (.173, .149))), float(np.interp(at.z, (.11, .18, .31, .45), (-.044, -.052, -.056, -.016))), at.z))
    cloth.plate("greave", rows, {"shin": 1}, GREAVE, middle, closed=True, lip=.010)
    # A strap over each end of the greaves, with a buckle on the outside.
    for name, z, wide, deep, x, y in (("high", .392, .083, .093, .1515, -.036), ("low", .158, .0565, .0655, .1695, -.050)):
        for k in range(12):
            c, s = math.cos(math.radians(k * 30)), math.sin(math.radians(k * 30))
            for r, (up, out) in enumerate(((.012, -.004), (.011, .003), (-.011, .003), (-.012, -.004))):
                cloth.add(f"{name}{r}_{k}", (x + c * (wide + out), y + s * (deep + out + (.010 if k == 3 else 0)), z + up), body.SHIN)
        for k in range(12):
            j = (k + 1) % 12
            for r, up in enumerate((-.1, 0, .1)):
                cloth.face(f"{name}{r}_{k} {name}{r}_{j} {name}{r + 1}_{j} {name}{r + 1}_{k}", STRAP, (x, y, z + up))
        at = Vector((x + wide * .93, y + deep * .30, z))
        for title, size, out in (("rim", 1, .010), ("hole", .5, .010), ("side", 1, -.004)):
            for i, (a, b) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
                cloth.add(f"{name}{title}{i}", at + Vector((out - .25 * a * .016 * size, a * .016 * size, b * .017 * size)), body.SHIN)
        for i in range(4):
            j = (i + 1) % 4
            cloth.face(f"{name}rim{i} {name}rim{j} {name}hole{j} {name}hole{i}", BUCKLE, (x, y, z))
            cloth.face(f"{name}rim{i} {name}rim{j} {name}side{j} {name}side{i}", BUCKLE, at)

    # The shoes: a heel, and plates that lap over each other down to a point.
    shape = ((-.128, .176, .030, .080), (-.110, .176, .046, .120), (-.050, .177, .053, .132), (.010, .181, .057, .126), (.055, .185, .062, .100), (.100, .190, .067, .080), (.140, .195, .069, .066), (.178, .199, .064, .055), (.215, .203, .048, .045), (.252, .208, .025, .034), (.286, .213, .003, .020))
    at_ = lambda y: [float(np.interp(y, [r[0] for r in shape], [r[k] for r in shape])) for k in (1, 2, 3)]

    def section(y, out=0.0):
        """Over the foot from the inside to the outside, with a ridge along the top."""
        x, wide, tall = at_(y)
        row = []
        for degrees in (180, 150, 118, 90, 62, 30, 0):
            c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
            row.append(Vector((x + c * (wide + out) * (1.0 if degrees in (0, 180) else 1.02), y, max(s, 0)**.8 * (tall + out) + (.004 if degrees == 90 else 0))))
        return row

    joints = (-.128, .042, .082, .120, .157, .192, .286)
    for number, (start, end) in enumerate(zip(joints, joints[1:])):
        lap = .010 if number else 0
        inner = [r[0] for r in shape if start + .012 < r[0] < end - .012]
        out = .0055 - .0011 * number
        rows = [section(y, max(out, 0)) for y in (start - lap, *inner, end + (.004 if number < 5 else 0))]
        cloth.plate(f"shoe{number}", rows, body.FOOT, SHOE + number, lambda at: Vector((at_(at.y)[0], at.y, .01)), lip=.004)
    bottom = [(at_(y)[0], y, at_(y)[1] + .004) for y in [r[0] for r in shape]]
    for i, (x, y, wide) in enumerate(bottom):
        cloth.add(f"sole{i}a", (x - wide, y, -.003), body.FOOT)
        cloth.add(f"sole{i}b", (x + wide, y, -.003), body.FOOT)
        cloth.add(f"welt{i}a", (x - wide, y, .012), body.FOOT)
        cloth.add(f"welt{i}b", (x + wide, y, .012), body.FOOT)
    for i in range(len(bottom) - 1):
        x, y, _ = bottom[i]
        cloth.face(f"sole{i}a sole{i}b sole{i + 1}b sole{i + 1}a", LINING, (x, y, 1))
        for side in "ab":
            cloth.face(f"sole{i}{side} sole{i + 1}{side} welt{i + 1}{side} welt{i}{side}", LINING, (x, y + .01, .005))
        cloth.face(f"welt{i}a welt{i}b welt{i + 1}b welt{i + 1}a", LINING, (x, y, -1))
    cloth.face("sole0a sole0b welt0b welt0a", LINING, (.176, 0, .005))
    heel = [f"shoe0{0}_{c}" for c in range(7)]
    cloth.face(heel, SHOE, (.176, 0, .04))
    cloth.mirror()

    # The waist goes on up from the hips, close to him, under a broad thick belt with a big buckle.
    ROUND, BELT = 36, 1.030
    for r, z in enumerate((.955, .990, 1.030, 1.072, 1.070)):
        for k in range(ROUND):
            cloth.add(f"waist{r}_{k}", waist(k * 360 / ROUND, z, .013 if r == 0 else .006 if r < 4 else -.004), waist_weight(z))
    for r in range(4):
        for k in range(ROUND):
            j = (k + 1) % ROUND
            cloth.face(f"waist{r}_{k} waist{r}_{j} waist{r + 1}_{j} waist{r + 1}_{k}", PANTS, (0, 0, 0 if r == 3 else cloth.points[f"waist{r}_{k}"].z))
    for k in range(ROUND):
        for r, (up, out) in enumerate(((.036, .003), (.034, .010), (-.034, .010), (-.036, .003))):
            cloth.add(f"belt{r}_{k}", waist(k * 360 / ROUND, BELT + up, out), waist_weight(BELT + up))
    for k in range(ROUND):
        j = (k + 1) % ROUND
        for r, up in enumerate((-.1, 0, .1)):
            cloth.face(f"belt{r}_{k} belt{r}_{j} belt{r + 1}_{j} belt{r + 1}_{k}", STRAP, (0, 0, BELT + up))
    ahead = waist(0, BELT, .010).y
    for title, wide, tall, out in (("back", .052, .045, -.008), ("frame", .052, .045, .003), ("lip", .034, .028, .004), ("hole", .034, .028, -.001)):
        for k, (x, up) in enumerate(((-1, .6), (-.7, 1), (.7, 1), (1, .6), (1, -.6), (.7, -1), (-.7, -1), (-1, -.6))):
            cloth.add(f"{title}{k}", (x * wide, ahead + out - 3 * (x * wide)**2, BELT + up * tall), waist_weight(BELT))
    for k in range(8):
        j = (k + 1) % 8
        cloth.face(f"back{k} back{j} frame{j} frame{k}", BUCKLE, (0, ahead, BELT))
        cloth.face(f"frame{k} frame{j} lip{j} lip{k}", BUCKLE, (0, 0, BELT))
        cloth.face(f"lip{k} lip{j} hole{j} hole{k}", BUCKLE, (0, ahead, BELT), True)
    for name, x in (("a", -.038), ("b", .043)):
        for k, up in enumerate((.005, -.005)):
            cloth.add(f"prong_{name}{k}", (x, ahead + .005 - 3 * x * x, BELT + up), waist_weight(BELT))
    cloth.face("prong_a0 prong_b0 prong_b1 prong_a1", BUCKLE, (0, 0, BELT))
    edges = {of: [(Vector((abs(a.x), a.y, a.z)), Vector((abs(b.x), b.y, b.z))) for a, b in own] for of, own in cloth.edges.items()}

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        front, back, outside = n[:, 1] > .35, n[:, 1] < -.35, across > .6
        q = np.stack([side, forward, z], 1)
        within = lambda v, low, high: (v > low) & (v < high)
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))

        # The breeches: quilted lengthwise, with a stitched, turned-up cuff.
        tone = 2 + shade - (np.mod(u, 5) == 0) - threads(column, deep, row)
        creased = slashes(q, front, (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.150, .720), (.205, .690))), .006)
        creased |= slashes(q, back, (((.030, .815), (.120, .770)), ((.090, .720), (.170, .700))), .006)
        tone = np.where(creased | outside & (deep == 0) & within(z, .65, .955), 0, tone)
        cuffed = within(z, .5975, .650)
        tone = np.where(cuffed, np.where((z > .642) | (z < .606), 3, np.where((np.abs(z - .632) < .004) & (np.mod(u, 2) == 0), 4, 2)), tone)
        tone = np.where(within(z, .650, .660), 0, tone)
        tone = np.where(z > .958, 1 + (np.mod(column + deep, 4) == 0), tone)
        result = dye(GAMBESON_DARK, tone)
        tone = np.where(np.min([np.abs(np.abs(z - at) - .010) for at in (.392, .158)], axis=0) < .004, 1, 2 + (np.mod(u, 5) == 0) * 2 * (np.min([np.abs(z - at) for at in (.392, .158)], axis=0) < .004))
        level = np.abs(z - BELT)
        chance = np.modf(np.abs(np.sin(np.floor(u / 5) * 12.9898 + np.floor(row / 4) * 78.233) * 43758.5453))[0]
        belted = np.where(level > .0295, 1, np.where((level > .019) & (level < .0275) & (np.mod(u, 3) != 0), 4, 2 + (chance > .8)))
        belted = np.where((level < .005) & front & (side > .055) & (np.mod(column, 6) == 0), 0, belted) - (n[:, 2] < -.5)
        result = np.where((stuff == STRAP)[:, None], dye(KNIGHT_LEATHER, np.where(z > .9, belted, tone)), result)
        framed = np.maximum(side / .052, level / .045)
        brass = np.where(z > .9, np.where((n[:, 1] > .5) & ((framed > .84) | (framed < .5)), 2, 1), 1 + (across > .3))
        result = np.where((stuff == BUCKLE)[:, None], dye(BRASS, brass), result)
        result = np.where((stuff == LINING)[:, None], dye(GAMBESON_DARK, np.zeros(len(p))), result)
        for own in (UPPER, KNEE, WING, SHINS, GREAVE, *range(SHOE, SHOE + 6)):
            plate = steel(p, n, own, edges, rivets, (u, v), own == GREAVE)
            if own == GREAVE:  # The hinge on the outside, and light along the ridge.
                ridge = np.abs(side - np.interp(z, (.11, .45), (.173, .149))) < .005
                plate = np.where((ridge & front)[:, None], dye(KNIGHT_STEEL, np.full(len(p), 4)), plate)
                plate = np.where((outside & (deep == -7) & within(z, .19, .36))[:, None], dye(KNIGHT_STEEL, np.full(len(p), 0)), plate)
            if own in (KNEE, UPPER, SHINS):
                plate = np.where((front & (np.abs(side - .145) < .005) & (n[:, 2] > -.5))[:, None], dye(KNIGHT_STEEL, np.full(len(p), 4)), plate)
            if own >= SHOE:
                plate = np.where((np.abs(side - np.interp(forward, [r[0] for r in shape], [r[1] for r in shape])) < .004)[:, None] & (n[:, 2] > .3)[:, None], dye(KNIGHT_STEEL, np.full(len(p), 4)), plate)
            result = np.where((stuff == own)[:, None], plate, result)
        return result

    return cloth.result(paint)


def bucket():
    """A wooden bucket, upside down on his head and tipped forward over his eyes."""
    sides, tip, rim = 12, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down to the rim, up over two hoops, to the middle
    # of the sunken bottom: height above the rim, and radius.
    outline = [(.170, 0), (.170, .118), (0, .1335), (0, .146), (.026, .1435), (.027, .149), (.052, .147), (.053, .141),
               (.150, .132), (.151, .1375), (.174, .1355), (.175, .1300), (.235, .1245), (.235, .1125), (.212, .1140), (.212, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    points, polygons, handle = [], [], []

    def face(corners, facing, is_handle=False):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        polygons.append(tuple(range(len(points), len(points) + len(corners)))[::1 if normal.dot(facing) > 0 else -1])
        points.extend(corners)
        handle.append(is_handle)

    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.
    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0 or r2 == 0:  # A flat round end.
            face([on(h, max(r, r2), a) for a in turns], place(0, 0, 1 if r2 == 0 else -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b), on(h2, r2, b), on(h2, r2, a)], facing)

    # The handle has swung down behind his neck.
    swing, reach, thick = math.radians(42), .155, .0055
    pivot = place(.147, 0, .040)
    path = []
    for i in range(5):
        a = math.pi / 2 * i / 4
        path.append(Vector((0 if i == 4 else pivot.x * math.cos(a), pivot.y - math.sin(swing) * reach * math.sin(a), pivot.z - math.cos(swing) * reach * math.sin(a))))
    flat = Vector((0, math.cos(swing), -math.sin(swing)))  # Straight out of the handle's plane.
    for i in range(4):
        ends = []
        for k in (i, i + 1):
            along = Vector((-1, 0, 0)) if k == 4 else (path[k + 1] - path[max(k - 1, 0)]).normalized()
            out = along.cross(flat).normalized() * thick
            ends.append([path[k] + out, path[k] + flat * thick, path[k] - out, path[k] - flat * thick])
            if k == 4:
                for corner in ends[-1]:
                    corner.x = 0
        for j in range(4):
            corners = [ends[0][j], ends[0][(j + 1) % 4], ends[1][(j + 1) % 4], ends[1][j]]
            face(corners, sum(corners, Vector()) / 4 - (path[i] + path[i + 1]) / 2, True)

    # Join up corners that share a spot, so the outside is one piece of texture.
    spots, merged = {}, []
    for p in points:
        merged.append(spots.setdefault(tuple(round(v, 5) for v in p), len(spots)))
    polygons = [tuple(merged[i] for i in f) for f in polygons]

    def paint(p, n, soft, iron):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        turn, radius = np.arctan2(across, ahead), np.hypot(across, ahead)
        up = n[:, 2] * math.cos(tip) + n[:, 1] * math.sin(tip)
        stave = np.pi / (sides // 2)
        from_edge = np.abs(turn / stave - np.round(turn / stave)) * stave * radius * DENSITY
        grain, level = np.floor(turn * .14 * DENSITY + .5), np.floor(height * DENSITY + .5)
        chance = np.modf(np.abs(np.sin(grain * 12.9898 + np.floor((level + grain * 3) / 6) * 78.233) * 43758.5453))[0]
        # Staves, each a little lighter or darker, with long grain, and a dark gap between them.
        tone = 3 + np.array([1, 0, 1, 0, 1, 0, 1])[np.clip((turn / stave).astype(int), 0, 6)] - (chance > .80)
        tone = np.where(from_edge < .55, 1, tone)
        tone = np.where((height > .222) & (radius > .108), tone + 1, tone)  # The worn end.
        tone = np.where((height < .008) & (up > -.5), tone - 1, tone)
        # The bottom: planks, in shade where they meet the wall.
        board = (up > .8) & (height < .220)
        planks = 3 - (np.mod(np.floor(across * DENSITY + .5), 7) == 3) * 2 - (radius > .100)
        tone = np.where(board, planks, tone)
        inner = (n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1] < -.01) & (height < .2) | (up < -.8) & (height > .1)
        tone = np.where(inner, 0 + (from_edge > .55) * (height < .03), tone)
        # Hoops: a lit top edge, and a rivet on every other stave.
        hoop = ((height > .0255) & (height < .0535) | (height > .1495) & (height < .1755)) & (radius > .125)
        rivet = (np.abs(np.mod(turn / stave, 2) - .5) * stave * radius * DENSITY < 1.05) & (np.abs(np.minimum(np.abs(height - .039), np.abs(height - .162))) < .008)
        metal = np.where(rivet, 3, 1 + ((height > .046) & (height < .06) | (height > .168)))
        metal = np.where(iron, 1 + (soft[:, 2] > .3), metal)
        return np.where((hoop | iron)[:, None], dye(IRON, metal), dye(WOOD, tone))

    return [Vector(s) for s in spots], polygons, paint, handle


def pot():
    """A stainless steel stockpot, upside down on his head, with its rim just below his eyes and a loop handle on both sides."""
    sides, tip, rim = 16, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down to the rolled rim, up the wall, to the middle of the thick base:
    # height above the bucket's rim, and radius.
    outline = [(.180, 0), (.180, .1355), (.010, .1355), (.006, .1400), (.008, .1475), (.018, .1475), (.020, .1415),
               (.226, .1415), (.228, .1445), (.246, .1445), (.254, .1370), (.254, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    spots, polygons = {}, []
    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.

    def face(corners, facing):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        numbers = tuple(spots.setdefault(tuple(round(v, 5) for v in c), len(spots)) for c in corners)
        polygons.append(numbers[::1 if normal.dot(facing) > 0 else -1])

    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0 or r2 == 0:  # A flat round end.
            face([on(h, max(r, r2), a) for a in turns], place(0, 0, 1 if r2 == 0 else -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b), on(h2, r2, b), on(h2, r2, a)], facing)

    # The handle: a bent rod that comes out of the wall, dips towards the rim and goes back in.
    body_faces, thick = len(polygons), .0062
    path = [(.131, -.050, .056), (.164, -.046, .050), (.183, -.030, .045), (.183, .030, .045), (.164, .046, .050), (.131, .050, .056)]
    rings = []
    for i, at in enumerate(path):
        along = (Vector(path[min(i + 1, 5)]) - Vector(path[max(i - 1, 0)])).normalized()
        flat = (Vector((0, 0, 1)) - along * along.z).normalized()
        out = along.cross(flat)
        rings.append([Vector(at) + way * thick for way in (out, flat, -out, -flat)])
    for i in range(5):
        for j in range(4):
            corners = [rings[i][j], rings[i][(j + 1) % 4], rings[i + 1][(j + 1) % 4], rings[i + 1][j]]
            facing = sum(corners, Vector()) / 4 - (Vector(path[i]) + Vector(path[i + 1])) / 2
            face([place(*c) for c in corners], place(*facing) - rim)

    def paint(p, n, soft, handle):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        radius, up = np.hypot(across, ahead), n[:, 2] * math.cos(tip) + n[:, 1] * math.sin(tip)
        out = n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]
        # The room mirrored in the wall: clean upright bands, with one nearly black and one nearly white. Not the same on both sides.
        turn = np.degrees(np.arctan2(q[:, 0], ahead)) % 360
        starts = [0, 14, 22, 40, 48, 66, 92, 112, 124, 150, 172, 184, 206, 232, 246, 268, 292, 312, 322, 342]
        bands = [3, 2, 0, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 4, 5, 4]
        tone = np.array(bands)[np.searchsorted(starts, turn, side="right") - 1]
        wall = (height > .020) & (height < .226)
        # The rim and the thick base catch the light along their edges, over a dark line where they meet the wall.
        tone = np.where(wall & ((height < .0285) | (height > .2185)), np.maximum(tone - 2, 0), tone)
        tone = np.where(~wall, np.clip(tone + 1, 3, 5), tone)
        # The bottom, on top now: brushed in rings, with a groove near the edge.
        top = (up > .8) & (height > .24)
        ring = np.floor(radius * DENSITY + .5)
        tone = np.where(top, 3 + (np.mod(ring, 6) < 3) - 2 * (ring == 14), tone)
        # Where the handle is welded on: a plate at each end with a rivet in it.
        off = np.abs(np.abs(ahead) - .050)
        plate = wall & (across > .10) & (off < .0165) & (np.abs(height - .056) < .0165)
        tone = np.where(plate, np.where((off < .0085) & (np.abs(height - .056) < .0085), 5, 3), tone)
        tone = np.where(plate & (height < .0440), 1, tone)
        inner = (out < -.01) & (height < .19) & (height > .009) | (up < -.8) & (height > .1)
        tone = np.where(inner, 0 + (height < .030), tone)
        tone = np.where(handle, 2 + (soft[:, 2] > -.3) + 2 * (soft[:, 2] > .4), tone)
        # Rust, only seen on the rusty one: it eats up from the rim, runs down from the base and spreads round the handles.
        around = np.floor(turn / 360 * 28)
        chance = lambda seed: np.modf(np.abs(np.sin(around * 12.9898 + seed * 78.233) * 43758.5453))[0]
        rust = (height < .030 + .055 * chance(1) ** 2) | (height > .205 - .110 * chance(2) ** 2) & ~top
        rust |= wall & (across > .10) & (np.hypot(off, (height - .062) * .8) < .030) | handle & (np.abs(ahead) > .034)
        rust |= top & ((radius > .118) | (np.hypot(q[:, 0] - .035, ahead + .025) < .038))
        return dye(POT, np.where(rust, 6 + np.clip(tone, 0, 5), tone))

    return [Vector(s) for s in spots], polygons, paint, [i >= body_faces for i in range(len(polygons))]


def kettle_helm():
    """A steel helmet with a wide brim that slopes down over his eyes. As roomy as the bucket."""
    sides, tip, rim = 12, math.radians(7), Vector((0, .012, 1.664))
    # The outline from the middle of the inside, down under the brim, back up over it and the band
    # that holds it on, to the top: height above the bucket's rim, and radius.
    outline = [(.170, 0), (.170, .1185), (.046, .1335), (.002, .217), (.008, .223), (.054, .1455), (.068, .1450), (.069, .1400),
               (.122, .1360), (.168, .1235), (.210, .0800), (.246, 0)]
    place = lambda x, y, h: rim + Vector((x, y * math.cos(tip) + h * math.sin(tip), h * math.cos(tip) - y * math.sin(tip)))
    spots, polygons = {}, []
    turns = [math.pi * i / (sides // 2) for i in range(sides // 2 + 1)]  # From the front round to the back.

    def face(corners, facing):
        normal = sum((a.cross(b) for a, b in zip(corners, corners[1:] + corners[:1])), Vector())
        numbers = tuple(spots.setdefault(tuple(round(v, 5) for v in c), len(spots)) for c in corners)
        polygons.append(numbers[::1 if normal.dot(facing) > 0 else -1])

    on = lambda h, r, a: place(0 if a in (0, math.pi) else r * math.sin(a), r * math.cos(a), h)
    for (h, r), (h2, r2) in zip(outline, outline[1:]):
        if r == 0:
            face([on(h2, r2, a) for a in turns], place(0, 0, -1) - rim)
            continue
        for a, b in zip(turns, turns[1:]):
            middle = (a + b) / 2
            facing = place((h2 - h) * math.sin(middle), (h2 - h) * math.cos(middle), r - r2) - rim
            face([on(h, r, a), on(h, r, b)] + ([on(h2, 0, 0)] if r2 == 0 else [on(h2, r2, b), on(h2, r2, a)]), facing)

    # A leather strap in a loose loop under his chin, on a hinge on both sides, hanging straight down.
    helm = len(polygons)
    hinge = place(0, .0615, .044)
    path = [Vector((x, -down)) for x, down in ((.1150, 0), (.1060, .058), (.0860, .106), (.0480, .146), (0, .158))]
    ends = []
    for i, at in enumerate(path):
        along = Vector((-1, 0)) if i == 4 else (path[i + 1] - path[max(i - 1, 0)]).normalized()
        out = Vector((-along.y, along.x)) * -.0028
        ends.append([hinge + Vector((0 if i == 4 else at.x + s * out.x, w, at.y + s * out.y)) for s, w in ((1, .008), (1, -.008), (-1, -.008), (-1, .008))])
    for a, b in zip(ends, ends[1:]):
        for j in range(4):
            corners = [a[j], a[(j + 1) % 4], b[(j + 1) % 4], b[j]]
            face(corners, sum(corners, Vector()) / 4 - sum(a + b, Vector()) / 8)

    def paint(p, n, soft, strap):
        q = p - np.array(rim)
        height = q[:, 2] * math.cos(tip) + q[:, 1] * math.sin(tip)
        across, ahead = np.abs(q[:, 0]), q[:, 1] * math.cos(tip) - q[:, 2] * math.sin(tip)
        turn, radius = np.arctan2(across, ahead), np.hypot(across, ahead)
        out = n[:, 0] * q[:, 0] + n[:, 1] * q[:, 1]
        dome, band, brim = height > .0685, (height > .0535) & (height <= .0685), height <= .0535
        # The dome shines across the shoulder and darkens down by the band. The brim is worn bright along its edge.
        tone = np.full(len(p), 3)
        tone = np.where(dome & (height > .118) & (height < .160), 4, tone)
        tone = np.where(dome & (height < .084) | brim & (radius < .160), 2, tone)
        tone = np.where(brim & (radius > .212), 4, tone)
        # Rust creeps out from the band and in from the brim's edge, the same on both sides.
        uneven = np.modf(np.abs(np.sin(np.floor(turn / np.pi * 20) * 12.9898) * 43758.5453))[0]
        rust = dome & (height < .082 + .046 * uneven) | brim & ((radius > .206 - .026 * uneven) | (radius < .154 + .016 * uneven))
        tone = np.where(rust, tone + 4, tone)
        # Where the two halves meet, from front to back: a thin raised strip with a dark line along it.
        seam = across * DENSITY
        rivet = lambda level: np.abs(height - level) * DENSITY < 1.05
        tone = np.where(dome & (seam < 2.05), 1, tone)
        tone = np.where(dome & (seam < 1.05), 4, tone)
        tone = np.where(dome & (seam > 3) & (seam < 5) & (rivet(.100) | rivet(.150)), 5, tone)
        # The band, with a rivet in the middle of every side.
        side = np.pi / (sides // 2)
        tone = np.where(band, 2 + (height > .061), tone)
        tone = np.where(band & (np.abs(np.mod(turn / side, 1) - .5) * side * radius * DENSITY < 1.05) & rivet(.061), 5, tone)
        # The inside, and the shade under the brim.
        tone = np.where((out < 0) | (n[:, 2] < -.3), 0 + (radius > .150), tone)
        return np.where(strap[:, None], dye(LEATHER, 2 + (p[:, 1] > hinge.y)), dye(STEEL, tone))

    return [Vector(s) for s in spots], polygons, paint, [i >= helm for i in range(len(polygons))], None, None, hinge


def sallet():
    """A knight's helmet: a round skull that sweeps out into a pointed tail over his nape, and a visor with a thin slit
    for his eyes. It ends above the chin. All of it turns with the head."""
    cloth = Cloth()
    LINING, SKULL, TAIL, VISOR = range(4)
    HEAD, core = {"head": 1}, lambda at: Vector((0, .010, min(max(at.z, 1.60), 1.76)))
    around = lambda at: Vector((0, .010, at.z))

    def row(turns, wide, front, heights, point=0.0, back=0.0):
        """Round the head, by degrees from the front. point: how much further out the middle of the front is."""
        result = []
        for turn, z in zip(turns, heights):
            s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            result.append(Vector((0 if turn in (0, 180) else s * wide, .008 + c * (front if c > 0 else back) + (point if turn == 0 else 0), z)))
        return result

    turns = (0, 30, 60, 90, 120, 150, 180)
    level = lambda z: [z] * len(turns)
    rows = [row(turns, .113, .130, (1.716, 1.716, 1.704, 1.676, 1.672, 1.668, 1.666), .003, .136),
            row(turns, .112, .124, level(1.758), .004, .139), row(turns, .094, .096, level(1.806), .006, .114), row(turns, .054, .046, level(1.838), .008, .068)]
    rows.append([Vector((0, y, z)) for y, z in ((.050, 1.846), (.034, 1.851), (.016, 1.854), (-.006, 1.855), (-.026, 1.853), (-.044, 1.849), (-.058, 1.844))])
    cloth.plate("skull", rows, HEAD, SKULL, core, lining=LINING, rims=())
    behind = turns[3:]
    tail = [rows[0][3:], row(behind, .112, 0, (1.638, 1.635, 1.631, 1.629), back=.139), row(behind, .114, 0, (1.612, 1.606, 1.599, 1.595), back=.158),
            row(behind, .121, 0, (1.592, 1.581, 1.567, 1.558), back=.200)]
    tail[2][3].y -= .008  # It comes to a point.
    tail[3][3].y -= .030
    cloth.plate("tail", tail, HEAD, TAIL, around, lining=LINING, rims=(3,))
    # The visor, above and below the slit. The two are one plate beyond the ends of it.
    ahead = (0, 20, 40, 60, 82, 103)
    beside = (1.687, 1.687, 1.688)
    cloth.plate("above", [row(ahead, .122, .152, (1.695, 1.695, 1.694) + beside, .008), row(ahead, .122, .146, (1.714, 1.714, 1.713, 1.710, 1.706, 1.702), .006),
                          row(ahead, .119, .117, (1.794, 1.791, 1.776, 1.748, 1.730, 1.720), .005)], HEAD, VISOR, around, lining=LINING)
    cloth.plate("below", [row(ahead, .122, .152, (1.680, 1.680, 1.681) + beside, .008), row(ahead, .119, .144, (1.642, 1.642, 1.642, 1.643, 1.644, 1.645), .010),
                          row(ahead, .125, .157, (1.588, 1.589, 1.592, 1.595, 1.597, 1.598), .014)], HEAD, VISOR, around, lining=LINING)
    named = [(line, frozenset(tuple(round(x, 4) for x in at) for at in line)) for line in cloth.edges[VISOR]]
    cloth.edges[VISOR] = [line for line, ends in named if sum(ends == other for _, other in named) == 1]
    cloth.mirror()

    rivets = [((.122, .000, 1.708), .009)]
    for turn, z, back in ((112, 1.650, .138), (132, 1.650, .138), (156, 1.648, .138), (112, 1.622, .150), (132, 1.620, .150)):
        rivets.append((row((turn,), .112, 0, (z,), back=back)[0], .006))

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        face = np.argmax(np.abs(n), axis=1)
        u, v = (np.floor(np.where(face == k, a, b) * DENSITY + .5) for k, a, b in ((0, forward, side), (2, forward, z)))
        chance = np.modf(np.abs(np.sin(np.floor(u / 4) * 12.9898 + np.floor(v / 4) * 78.233) * 43758.5453))[0]
        q, result = np.stack([side, forward, z], 1), dye(PLATE, np.zeros(len(p)))
        for own in (SKULL, TAIL, VISOR):
            far = plate_edge(q, cloth.edges.get(own, []))
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.15, 1, 2))
            tone = np.where((chance > .94) & (np.mod(u + v, 4) == 0), tone - 1, tone)
            tone = np.where((own != VISOR) & (side < .005), 4, tone)  # The comb.
            tone = np.where((far > .008) & (far < .016), 1, np.where(far <= .008, 4, tone))
            for at, wide in rivets:
                gap = np.linalg.norm((q - np.array(at)) * (.5, 1, 1), axis=1)
                tone = np.where(gap < wide * 1.7, 1, tone)
                tone = np.where(gap < wide, 5, tone)
            result = np.where((stuff == own)[:, None], dye(PLATE, tone), result)
        return result

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


def close_helm():
    """A knight's close helmet, all wedge: flat plates that meet in a sharp ridge down the front, from a blade of a crest over a
    peaked brow to a pointed chin. The slit narrows to a point on either side. All of it turns with the head."""
    cloth = Cloth()
    LINING, SKULL, BROW, JAW, SIDE, HINGE, CREST = range(7)
    HEAD, around = {"head": 1}, lambda at: Vector((0, -.020, at.z))
    core = lambda at: Vector((0, .010, min(max(at.z, 1.60), 1.76)))

    def row(turns, wide, front, back, heights):
        """Round the head, by degrees from the front."""
        result = []
        for turn, z in zip(turns, heights if hasattr(heights, "__len__") else [heights] * len(turns)):
            s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            result.append(Vector((0 if turn in (0, 180) else s * wide, .008 + c * (front if c > 0 else back), z)))
        return result

    # The skull: a plain dome, drawn in at the nape and turned out again below it.
    turns = (0, 25, 50, 75, 100, 125, 152, 180)
    rows = [row(turns, .115, .118, .132, (1.716, 1.716, 1.712, 1.700, 1.612, 1.578, 1.562, 1.552)), row(turns, .110, .118, .117, (1.722, 1.722, 1.718, 1.708, 1.646, 1.622, 1.612, 1.606)),
            row(turns, .113, .118, .129, (1.730, 1.730, 1.728, 1.722, 1.700, 1.692, 1.688, 1.686)), row(turns, .111, .115, .130, 1.752), row(turns, .096, .098, .112, 1.796),
            row(turns, .064, .066, .076, 1.827), row(turns, .030, .032, .038, 1.841)]
    rows.append([Vector((0, y, z)) for y, z in ((.034, 1.843), (.028, 1.844), (.020, 1.8445), (.010, 1.845), (.002, 1.845), (-.006, 1.8445), (-.014, 1.844), (-.020, 1.843))])
    cloth.plate("skull", rows, HEAD, SKULL, core, lining=LINING, rims=(0,))

    # The visor. Every row goes from the ridge in front straight back to the temple, with hardly a bend halfway.
    points = lambda *spots: [Vector(at) for at in spots]
    cloth.plate("brow", [points((0, .207, 1.690), (.041, .162, 1.691), (.082, .110, 1.693), (.130, .026, 1.698), (.130, -.012, 1.700)),
                         points((0, .190, 1.708), (.038, .149, 1.708), (.076, .101, 1.709), (.123, .023, 1.711), (.124, -.012, 1.712)),
                         points((0, .158, 1.812), (.036, .122, 1.786), (.071, .083, 1.763), (.119, .020, 1.740), (.120, -.012, 1.736))], HEAD, BROW, around, lining=LINING)
    cloth.plate("jaw", [points((0, .188, 1.660), (.038, .147, 1.664), (.076, .101, 1.671), (.123, .023, 1.692), (.123, -.012, 1.694)),
                        points((0, .193, 1.622), (.038, .148, 1.629), (.075, .100, 1.638), (.119, .020, 1.654), (.119, -.012, 1.658)),
                        points((0, .172, 1.518), (.032, .129, 1.544), (.063, .086, 1.569), (.105, .014, 1.606), (.108, -.012, 1.614))], HEAD, JAW, around, lining=LINING)
    for name, z in (("dark0", 1.722), ("dark1", 1.650)):  # Only darkness behind the slit.
        for c, (x, y) in enumerate(((0, .172), (.040, .131), (.077, .089), (.118, .018), (.118, -.012))):
            cloth.add(f"{name}_{c}", (x, y, z), HEAD)
    for c in range(4):
        cloth.face(f"dark0_{c} dark0_{c + 1} dark1_{c + 1} dark1_{c}", LINING, (0, -.02, 1.69))
    # What it hangs on: a riveted plate down each side, and a block at the temple.
    cloth.plate("side", [points((.128, .004, 1.742), (.117, -.036, 1.738)), points((.133, .006, 1.700), (.116, -.042, 1.700)), points((.126, .002, 1.650), (.110, -.046, 1.650)), points((.114, -.002, 1.604), (.108, -.050, 1.586))],
                HEAD, SIDE, around, lining=LINING)
    corners = [(math.cos(math.radians(k * 45 + 22.5)), math.sin(math.radians(k * 45 + 22.5))) for k in range(8)]
    cloth.plate("hinge", [points(*((x, -.030 + a * size, 1.716 + b * size * 1.15) for a, b in corners)) for x, size in ((.118, .030), (.143, .027), (.146, .016), (.146, .0006))], HEAD, HINGE, lambda at: Vector((.110, -.030, 1.716)), closed=True, lip=.004, rims=(1,))

    # The crest: a blade that goes on up from the peak of the brow to a point, and drops off behind.
    blade = ((.160, 1.804), (.147, 1.842), (.126, 1.876), (.096, 1.906), (.070, 1.886), (.044, 1.862), (.010, 1.846))
    foot = ((.006, .128, 1.776), (.014, .112, 1.788), (.021, .094, 1.804), (.023, .074, 1.817), (.021, .054, 1.827), (.014, .032, 1.835), (.004, .008, 1.842))
    for k, ((y, z), base) in enumerate(zip(blade, foot)):
        top, base = Vector((0, y, z)), Vector(base)
        cloth.add(f"blade{k}", top, HEAD)
        middle = base.lerp(top, .45)
        middle.x = base.x * .42  # Hollow ground.
        cloth.add(f"hollow{k}", middle, HEAD)
        cloth.add(f"foot{k}", base, HEAD)
    for k in range(len(blade) - 1):
        for low, high in (("foot", "hollow"), ("hollow", "blade")):
            cloth.face(f"{low}{k} {low}{k + 1} {high}{k + 1} {high}{k}", CREST, (-.06, blade[k][0] - .02, blade[k][1] - .03))
        cloth.edges.setdefault(CREST, []).append((cloth.points[f"blade{k}"], cloth.points[f"blade{k + 1}"]))

    cloth.mirror()

    rivets = [((.1315, .002, 1.722), .0065), ((.124, .024, 1.724), .0065), ((.108, .046, 1.726), .0065), ((.128, -.014, 1.676), .0065), ((.123, -.018, 1.650), .0065), ((.119, -.022, 1.624), .0065), ((.146, -.030, 1.716), .008)]
    holes = ((.027, 1.590), (.044, 1.611), (.061, 1.632), (.049, 1.588), (.066, 1.609), (.083, 1.630))
    marks = ((.034, 1.752), (.060, 1.735))

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        face = np.argmax(np.abs(n), axis=1)
        u, v = (np.floor(np.where(face == k, a, b) * DENSITY + .5) for k, a, b in ((0, forward, side), (2, forward, z)))
        q, result = np.stack([side, forward, z], 1), dye(KNIGHT_STEEL, np.zeros(len(p))) * .45
        for own in (SKULL, BROW, JAW, SIDE, HINGE, CREST):
            far = plate_edge(q, cloth.edges.get(own, []))
            tone = np.where(n[:, 2] > .45, 3, np.where(n[:, 2] < -.15, 1, 2))
            if own == SKULL:  # A polished patch high up, and a crease on either side of the crest.
                shine = np.hypot((side - .060) / .030, (z - 1.792) / .026) + .25 * np.abs(forward - .03) / .05
                tone = np.where(shine < 1, 4, np.where(z < 1.625, 1, tone))
                tone = np.where(np.abs(side - .034 + .10 * (forward - .05)) < .0042, np.where(forward > -.02, 1, tone), tone)
            if own in (BROW, JAW):  # Flat plates, brightest next to the ridge, with a broad streak of light across them.
                streak = np.abs(side + (z - 1.68) * .55 - .062) < .012
                tone = np.where(side < .020, 3, np.where(streak, 3, 2)) - ((z < 1.60) & (side > .03) & (own == JAW))
            if own == BROW:
                tone = np.where((z > 1.703) & (z < 1.712), 1, np.where(z <= 1.703, 4, tone))
            if own == CREST:
                tone = np.where(far < .022, 3, 1 + (z > 1.83))
            tone = np.where((far > .006) & (far < .013) & (own != CREST), 1, np.where(far <= .006, 5 if own in (CREST, JAW, BROW) else 4, tone))
            if own in (BROW, JAW):
                tone = np.where(side < .0065, 5, tone)  # The ridge.
                spots = holes if own == JAW else marks
                gap = np.min([np.hypot(side - x, z - high) for x, high in spots], axis=0)
                tone = np.where(gap < .0062, 0, tone)
            for at, wide in rivets:
                gap = np.linalg.norm(q - np.array(at), axis=1)
                tone = np.where(gap < wide * 1.7, 1, tone)
                tone = np.where(gap < wide, 5, tone)
            result = np.where((stuff == own)[:, None], dye(KNIGHT_STEEL, tone), result)
        return result

    points_, polygons, painted, second, *_ = cloth.result(paint)
    return points_, polygons, painted, second, None, None, None, None, False


def patchwork_stitches(strokes, path, count, length):
    """Space running stitches along a path on the cloth."""
    points = np.array(path)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    for t in (np.arange(count) + .5) * along[-1] / count:
        ends = np.array([np.interp((t - length / 2, t + length / 2), along, axis) for axis in points.T]).T
        strokes.append(ends)


def patchwork_cloth(p, tone, patches, hem=1.545):
    """Wears in the canvas of an animal hat like the other clothes: pulled threads, grubby at the neck, and mended with sewn-on patches.

    `patches` are (degrees round the head from the front, height, half width, half height, tone).
    Returns the new tones, and where the patches' thread shows."""
    round_, z = np.arctan2(p[:, 0], p[:, 1] + .004), p[:, 2]
    column, row = (np.floor(v * DENSITY + .5) for v in (round_ * .115, z))
    noise = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
    long = np.floor((column + 5 * np.mod(row, 3)) / 5)
    tone = tone - (noise(long, row) > .90) + (noise(long + 31, row) > .95)
    tone = tone - (z < hem + .022 * noise(np.floor(column / 3), 7) + .012)
    thread = np.zeros(len(p), bool)
    for degrees, high, wide, tall, shade in patches:
        u, v = (round_ - math.radians(degrees) + math.pi) % math.tau - math.pi, z - high
        u, v = np.abs(u * .115), np.abs(v)
        inside = (u < wide) & (v < tall)
        rim = np.maximum(u - wide, v - tall)
        tone = np.where(inside, 3 + shade - (noise(column, np.floor(row / 4)) > .86), np.where((rim < .009) & (rim >= 0), tone - 1, tone))
        thread |= (np.abs(rim) < .0085) & (np.mod(np.where(u - wide > v - tall, row, column), 5) < 1) & (np.minimum(wide - u, tall - v) < .004) & ((u < wide - .006) | (v < tall - .006))
    return tone, thread


def patchwork_hood(cloth, canvas, hem):
    """Build the straight canvas hood used by both animal hats."""
    centre = Vector((0, -.002, 1.694))
    angles = np.linspace(0, math.tau, 24, endpoint=False)

    # A full cloth head, open and lined at the neck. The panels clear the face and ears.
    rows = (
        (1.510, .110, .142, .105), (1.536, .110, .142, .105), (1.611, .110, .142, .105),
        (1.663, .114, .151, .109), (1.724, .109, .154, .113), (1.773, .100, .145, .105),
        (1.818, .077, .115, .090), (1.843, .043, .073, .052), (1.850, .012, .028, .021),
    )
    for r, (z, wide, front, back) in enumerate(rows):
        for c, angle in enumerate(angles):
            span, face = math.sin(angle), math.cos(angle)
            x = span * wide
            y = -.004 + face * (front if face >= 0 else back)
            cloth.add(f"hood{r}_{c}", (x, y, z), body.HEAD)
            if r == 0:
                cloth.add(f"necklining{c}", (x * .83, y * .85, z), body.HEAD)
                cloth.add(f"neckturn{c}", (x * .83, y * .85, z + .019), body.HEAD)
    for c in range(len(angles)):
        d = (c + 1) % len(angles)
        for r in range(len(rows) - 1):
            cloth.face(f"hood{r}_{c} hood{r}_{d} hood{r+1}_{d} hood{r+1}_{c}", hem if r == 0 else canvas, centre)
        cloth.face(f"hood0_{c} hood0_{d} necklining{d} necklining{c}", hem, centre)
        cloth.face(f"necklining{c} necklining{d} neckturn{d} neckturn{c}", hem, (0, -.004, 1.52), inwards=True)
    cloth.face([f"hood8_{c}" for c in range(len(angles))], canvas, centre)
    hem_trace = [cloth.points[f"hood0_{c}"].lerp(cloth.points[f"hood1_{c}"], .57) for c in range(len(angles))]
    return hem_trace


def rooster_hat():
    """A hand-stitched rooster hood with a stuffed comb, felt patches and a folded beak."""
    cloth = Cloth()
    CANVAS, HEM, COMB, CHEEK, EYE, BILL, WATTLE, PATCH = range(8)
    canvas = ["75634e", "988266", "b8a387", "d3c2a6", "e7dbc3", "f0e5d1"]
    red = ["4a252a", "703238", "93454b", "ab575b", "c66e6c", "d6857d"]
    yellow = ["674527", "8a6332", "af8541", "cfa251", "e9bc62", "f0ca7d"]
    eye = ["171319", "272027", "392c31", "4e393b"]
    mend = ["686154", "837867", "a1917b", "bcaa90", "d3c0a4"]
    stitch_runs = {material: [] for material in (CANVAS, HEM, COMB)}
    bill_edges = []
    attachment_stitches = []

    hem_trace = patchwork_hood(cloth, CANVAS, HEM)
    patchwork_stitches(stitch_runs[HEM], hem_trace + hem_trace[:1], 12, .028)
    for c, top, count in ((0, 7, 5), (12, 7, 5), (6, 6, 4), (18, 6, 4)):
        patchwork_stitches(stitch_runs[CANVAS], [cloth.points[f"hood{r}_{c}"] for r in range(2, top + 1)], count, .027)

    order = {name: i for i, name in enumerate(cloth.points)}
    hood = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons])

    def on_hood(at, out):
        hit = hood.ray_cast(Vector(at) + out * .105, -out, .21)[0]
        return hit if hit is not None else Vector(at)

    front_normal = Vector((0, 1, 0))

    # Seat the comb into the canvas from brow to nape, even where the tips sweep back.
    comb_rows = (
        (12, .142, 1.803, .010), (21, .127, 1.857, .017), (30, .108, 1.826, .021),
        (39, .093, 1.886, .025), (48, .073, 1.909, .026), (57, .059, 1.873, .024),
        (66, .044, 1.934, .029), (75, .019, 1.980, .029), (84, -.002, 1.976, .027),
        (94, -.017, 1.925, .028), (104, -.035, 1.951, .030), (114, -.060, 1.992, .026),
        (124, -.086, 2.018, .028), (135, -.104, 2.012, .026), (146, -.115, 1.950, .024),
        (158, -.128, 1.920, .022), (170, -.141, 1.916, .021), (181, -.147, 1.867, .018),
        (191, -.150, 1.823, .012),
    )
    shape = ((0, 0), (-.73, .07), (-1, .37), (-.70, .72), (-.27, .93), (0, 1),
             (.28, .93), (.75, .73), (1, .37), (.73, .07))
    comb_centres = []
    comb_seat = ([], [])
    sideways, pitch = Vector((0, 1, 0)), Vector((1, 0, 0))
    bends = (("comb_left", sideways, -52), ("comb_right", sideways, 52),
             ("comb_forward", pitch, -22), ("comb_back", pitch, 22))
    targets = {name: {} for name, *_ in bends}
    for i, (degrees, y, tip, width) in enumerate(comb_rows):
        angle = math.radians(degrees)
        out = Vector((0, math.cos(angle), math.sin(angle)))
        for sign, trace in zip((-1, 1), comb_seat):
            hem = hood.ray_cast((sign * (width + .013), -.004, 1.736), out, .30)[0]
            assert hem is not None, "comb seam misses the hood"
            trace.append(hem)
        for c, (u, v) in enumerate(shape):
            x = u * width
            sewn_to = hood.ray_cast((x, -.004, 1.736), out, .30)[0]
            assert sewn_to is not None, "comb section misses the hood"
            root = sewn_to - out * .008
            crest = Vector((x + .006 * math.sin(i * .54), y - .019, tip))
            # The seam is fixed. The padded fabric bends progressively more towards each tip.
            flex = max(0, (v - .12) / .88)
            lever = Matrix.Rotation(math.radians(8) * flex, 3, sideways) @ ((crest - root) * v)
            point = f"comb{i}_{c}"
            cloth.add(point, root + lever, body.HEAD)
            for name, axis, travel in bends:
                targets[name][point] = root + Matrix.Rotation(math.radians(travel) * flex, 3, axis) @ lever
        comb_centres.append(sum((cloth.points[f"comb{i}_{c}"] for c in range(len(shape))), Vector()) / len(shape))
    for i in range(len(comb_rows) - 1):
        middle = comb_centres[i].lerp(comb_centres[i+1], .5)
        for c in range(len(shape)):
            d = (c + 1) % len(shape)
            cloth.face(f"comb{i}_{c} comb{i}_{d} comb{i+1}_{d} comb{i+1}_{c}", COMB, middle)
    for trace in comb_seat:
        patchwork_stitches(attachment_stitches, trace, 14, .012)
    for seam in (2, 8):
        patchwork_stitches(stitch_runs[COMB], [cloth.points[f"comb{i}_{seam}"] for i in range(1, len(comb_rows) - 1)], 4, .032)
    for i, beside in ((0, 1), (len(comb_rows) - 1, len(comb_rows) - 2)):
        cloth.face([f"comb{i}_{c}" for c in range(len(shape))], COMB, comb_centres[beside])

    # The red binding and the recessed dark eye share one outline.
    eye_outline = ((-.038, -.056), (-.055, -.033), (-.057, .009), (-.039, .042), (-.006, .061),
                   (.030, .055), (.056, .028), (.059, -.001), (.041, -.036), (.007, -.053))
    eye_rings = ((1, .002), (.93, .015), (.71, .020), (.65, .010))
    for sign in (-1, 1):
        tag = "left" if sign > 0 else "right"
        face_normal = Vector((sign * .66, .75, 0)).normalized()
        right = Vector((sign * .75, -.66, 0))
        eye_base = Vector((sign * .071, .121, 1.711))

        def cheek_point(u, v):
            return on_hood(eye_base + right * u + Vector((0, 0, v)), face_normal)

        for r, (scale, depth) in enumerate(eye_rings):
            for c, (u, v) in enumerate(eye_outline):
                cloth.add(f"eye_{tag}{r}_{c}", cheek_point(u * scale, v * scale) + face_normal * depth, body.HEAD)
        for r in range(len(eye_rings) - 1):
            for c in range(len(eye_outline)):
                d = (c + 1) % len(eye_outline)
                cloth.face(f"eye_{tag}{r}_{c} eye_{tag}{r}_{d} eye_{tag}{r+1}_{d} eye_{tag}{r+1}_{c}", CHEEK, eye_base - face_normal)
        cloth.face([f"eye_{tag}3_{c}" for c in range(len(eye_outline))], EYE, eye_base - face_normal)
        trace = [cheek_point(u * 1.18, v * 1.18) for u, v in eye_outline]
        patchwork_stitches(attachment_stitches, trace + trace[:1], 14, .011)

    # A mustard canvas beak with a tucked lower bill and a folded crease on each side.
    bill_rows = ((.117, 1.648, .066, .044, .032), (.158, 1.651, .069, .042, .036),
                 (.201, 1.640, .057, .034, .026), (.242, 1.624, .033, .021, .015), (.267, 1.617, .009, .009, .007))
    profile = ((0, 1), (.74, .70), (1, .04), (.73, -.71), (0, -1), (-.75, -.68), (-1, .04), (-.70, .70))
    for r, (y, z, width, dome, jaw) in enumerate(bill_rows):
        for c, (u, v) in enumerate(profile):
            cloth.add(f"bill{r}_{c}", (u * width, y, z + (dome if v > 0 else jaw) * v), body.HEAD)
    for r in range(len(bill_rows) - 1):
        for c in range(len(profile)):
            d = (c + 1) % len(profile)
            cloth.face(f"bill{r}_{c} bill{r}_{d} bill{r+1}_{d} bill{r+1}_{c}", BILL, (0, bill_rows[r][0], bill_rows[r][1]))
        for c in (2, 6):
            bill_edges.append((cloth.points[f"bill{r}_{c}"], cloth.points[f"bill{r+1}_{c}"]))
    cloth.face([f"bill4_{c}" for c in range(len(profile))], BILL, (0, .219, 1.630))
    bill_seat = [on_hood((u * .076, .143, 1.649 + v * (.053 if v > 0 else .042)), front_normal) for u, v in profile]
    patchwork_stitches(attachment_stitches, bill_seat + bill_seat[:1], 14, .012)

    # Padded wattles hang just under the beak. Stuffed fabric feathers fan out behind the head.
    for side in (-1, 1):
        tag = "r" if side > 0 else "l"
        low = 1.534 if side > 0 else 1.546
        loops = ((1.636, .128, .024, .016, .012), (1.603, .141, .027, .021, .014),
                 (1.565, .153, .031, .021, .013), (low + .021, .151, .035, .017, .010), (low, .149, .034, .007, .006))
        for r, (z, y, x, wide, thick) in enumerate(loops):
            for c, angle in enumerate(np.linspace(0, math.tau, 10, endpoint=False)):
                cloth.add(f"wattle{tag}{r}_{c}", (side * x + wide * math.sin(angle), y + thick * math.cos(angle), z), body.HEAD)
        for r in range(4):
            for c in range(10):
                d = (c + 1) % 10
                cloth.face(f"wattle{tag}{r}_{c} wattle{tag}{r}_{d} wattle{tag}{r+1}_{d} wattle{tag}{r+1}_{c}",
                           WATTLE, (side * loops[r][2], loops[r][1], loops[r][0]))
        cloth.face([f"wattle{tag}4_{c}" for c in range(10)], WATTLE, (side * .034, .15, low + .1))
        wattle_seat = [on_hood((side * x, .14, z), front_normal)
                       for x, z in ((.058, 1.626), (.055, 1.608), (.047, 1.588), (.031, 1.578))]
        patchwork_stitches(attachment_stitches, wattle_seat, 4, .011)

        feather_seat = Vector((side * .065, -.077, 1.665))
        outward = Vector((side * .66, -.75, 0)).normalized()
        tangent = Vector((side * .75, .66, 0))
        trace = [on_hood(feather_seat + tangent * (.034 * math.cos(t)) + Vector((0, 0, .063 * math.sin(t))), outward)
                 for t in np.linspace(0, math.tau, 25)]
        patchwork_stitches(attachment_stitches, trace, 13, .012)
        for i, (root, tip, size) in enumerate((
            ((.065, -.073, 1.698), (.109, -.155, 1.714), .90),
            ((.065, -.077, 1.666), (.119, -.177, 1.660), 1.0),
            ((.064, -.079, 1.625), (.112, -.166, 1.596), .92),
        )):
            origin, end = (Vector((side * x, y, z)) for x, y, z in (root, tip))
            along = (end - origin).normalized()
            upright = Vector((0, 0, 1))
            around = along.cross(upright).normalized()
            across = around.cross(along).normalized()
            title = f"feather{tag}{i}"
            rings = ((0, .019, .008), (.30, .032, .016), (.58, .031, .019), (.82, .021, .014), (1, .006, .006))
            for j, (t, wide, thick) in enumerate(rings):
                middle = origin.lerp(end, t)
                for c, angle in enumerate(np.linspace(0, math.tau, 8, endpoint=False)):
                    at = middle + size * (across * (math.cos(angle) * wide) + around * (math.sin(angle) * thick))
                    cloth.add(f"{title}{j}_{c}", at, body.HEAD)
            for j in range(len(rings) - 1):
                inside = origin.lerp(end, (rings[j][0] + rings[j + 1][0]) / 2)
                for c in range(8):
                    d = (c + 1) % 8
                    cloth.face(f"{title}{j}_{c} {title}{j}_{d} {title}{j+1}_{d} {title}{j+1}_{c}", PATCH, inside)
            cloth.face([f"{title}4_{c}" for c in range(8)], PATCH, origin)

    def paint(p, n, stuff):
        shade = (n[:, 2] > .38).astype(int) - (n[:, 2] < -.29)
        base = 3 + shade
        worn, mended = patchwork_cloth(p, base + 1, ((66, 1.590, .044, .032, -1), (-72, 1.60, .038, .040, -1)))
        result = np.zeros((len(p), 3), dtype=int)
        for own, palette, tone in (
            (CANVAS, canvas, worn), (HEM, canvas, base - 1), (COMB, red, base),
            (CHEEK, red, base - 1), (EYE, eye, 1 + shade), (BILL, yellow, base - (n[:, 2] < -.1)),
            (WATTLE, red, base - 1), (PATCH, mend, base + 1),
        ):
            mask = stuff == own
            result[mask] = dye(palette, tone[mask])
        bill = stuff == BILL
        crease = plate_edge(p[bill], bill_edges) < .009
        result[bill] = dye(yellow, (base - (n[:, 2] < -.1))[bill] - crease)
        for own, color in ((CANVAS, "7f5c3f"), (HEM, "75573d"), (COMB, "ebba99")):
            mask = stuff == own
            strand = plate_edge(p[mask], stitch_runs[own]) < .008
            result[mask] = np.where(strand[:, None], rgb(color), result[mask])
        canvas_mask = stuff == CANVAS
        result[canvas_mask & mended] = rgb("7f5c3f")
        tacking = plate_edge(p[canvas_mask], attachment_stitches) < .0055
        result[canvas_mask] = np.where(tacking[:, None], rgb("ad8964"), result[canvas_mask])
        return result

    points, faces, painted, second, *_ = cloth.result(paint)
    morphs = {name: [changed.get(n, at) for n, at in cloth.points.items()] for name, changed in targets.items()}
    return points, faces, painted, second, None, None, None, None, False, None, None, morphs


def floppy_ears(cloth, ears, forward=40):
    """Shapes that ear_motion.gd bends the ears of an animal hat with, more towards the tip, and `forward` by that many degrees. `ears` are side -> (start of its points' names, root, tip)."""
    shapes = {}
    for side, (title, root, tip) in ears.items():
        root, tip = Vector(root), Vector(tip)
        outward = 1 if tip.x > 0 else -1
        for way, axis, degrees in (("forward", "X", -forward), ("back", "X", 40), ("left", "Y", -14 if outward > 0 else -36), ("right", "Y", 36 if outward > 0 else 14)):
            moved = []
            for name, at in cloth.points.items():
                if name.startswith(title):
                    flex = min(1, max(0, (at - root).dot(tip - root) / (tip - root).length_squared))
                    at = root + Matrix.Rotation(math.radians(degrees) * flex, 3, axis) @ (at - root)
                moved.append(at)
            shapes[f"ear_{side}_{way}"] = moved
    return shapes


def patchwork_pig():
    """A patchwork pig hood with a padded snout and folded ears."""
    cloth = Cloth()
    CLOTH, HEM, EAR, SNOUT, EYE_RIM, EYE, NOSTRIL = range(7)
    pink = ["5c302d", "824944", "a5645c", "c07f74", "d3988b", "e3b0a2"]  # The Pig's own, from build_props.py.
    lining = ["4a2628", "6f3a3b", "8f5250", "aa6a64", "c07f74"]
    muzzle = ["5c302d", "824944", "a5645c", "b87368", "cd9084"]
    dark = ["241d25", "392a32", "52343e", "62434b"]
    hem = patchwork_hood(cloth, CLOTH, HEM)
    stitches, tacks, eye_tacks = [], [], []
    patchwork_stitches(stitches, hem + hem[:1], 12, .028)

    order = {name: i for i, name in enumerate(cloth.points)}
    hood = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons])

    def on_canvas(at, out):
        hit = hood.ray_cast(Vector(at) + out * .10, -out, .20)[0]
        return hit if hit is not None else Vector(at)

    # The ears are stuffed felt panels, folded forwards at the tips.
    ear_piping = []
    for sign, tag in ((1, "r"), (-1, "l")):
        edge = [
            Vector((sign * x, y, z - (.017 if sign < 0 else 0) * max(0, (z - 1.807) / .155)))
            for x, y, z in ((.039, .009, 1.800), (.038, .026, 1.852), (.062, .052, 1.893),
                            (.110, .079, 1.925), (.149, .090, 1.909), (.160, .073, 1.880),
                            (.143, .036, 1.842), (.106, .005, 1.798), (.069, -.006, 1.786))
        ]
        middle = sum(edge, Vector()) / len(edge)
        rings = [[middle.lerp(point, size) + Vector((0, puff, 0)) for point in edge]
                 for size, puff in ((1, 0), (.89, .013), (.72, .023), (.38, .028), (.025, .026))]
        title = "pigear" + tag
        cloth.plate(title, rings, body.HEAD, EAR, lambda at: middle - Vector((0, .08, 0)),
                    closed=True, lining=CLOTH, thick=.014, rims=(0,))
        cloth.face([f"{title}4_{i}" for i in range(len(edge))], EAR, middle - Vector((0, .08, 0)))
        cloth.face([f"{title}4_{i}_in" for i in range(len(edge))], CLOTH, middle + Vector((0, 1, 0)))
        ear_piping.extend(zip(rings[1], rings[1][1:] + rings[1][:1]))
        patchwork_stitches(stitches, rings[1] + rings[1][:1], 6, .013)
        ear_seam = [on_canvas((sign * x, y, 1.81), Vector((0, 0, 1)))
                    for x, y in ((.032, -.016), (.046, .031), (.075, .063), (.112, .046), (.109, .004), (.081, -.026), (.032, -.016))]
        patchwork_stitches(tacks, ear_seam, 9, .012)

        # Dark fabric eyes inset into a smaller, matching oval patch.
        normal = Vector((sign * .55, .84, 0)).normalized()
        across = Vector((sign * .84, -.55, 0))
        base = Vector((sign * .076, .119, 1.741))
        outline = [(math.cos(t) * .044, math.sin(t) * .050) for t in np.linspace(0, math.tau, 16, endpoint=False)]

        def eye_point(u, v):
            return on_canvas(base + across * u + Vector((0, 0, v)), normal)

        title = "pigeye" + tag
        for r, (size, depth) in enumerate(((1, .002), (.94, .013), (.82, .016), (.73, .010))):
            for c, (u, v) in enumerate(outline):
                cloth.add(f"{title}{r}_{c}", eye_point(u * size, v * size) + normal * depth, body.HEAD)
        for r in range(3):
            for c in range(len(outline)):
                d = (c + 1) % len(outline)
                cloth.face(f"{title}{r}_{c} {title}{r}_{d} {title}{r+1}_{d} {title}{r+1}_{c}", EYE_RIM, base - normal)
        centre = title + "_centre"
        cloth.add(centre, eye_point(0, 0) + normal * .013, body.HEAD)
        for c in range(len(outline)):
            d = (c + 1) % len(outline)
            cloth.face([f"{title}3_{c}", f"{title}3_{d}", centre], EYE, base - normal)
        trace = [eye_point(.051 * math.cos(t), .058 * math.sin(t)) for t in np.linspace(-1.06, 1.78, 13)]
        patchwork_stitches(eye_tacks, trace, 6, .011)

    # The snout is a short, broad cushion with two inset nostrils on its front panel.
    front = Vector((0, 1, 0))
    snout_z = 1.651
    outline = [(math.sin(t), math.cos(t)) for t in np.linspace(0, math.tau, 16, endpoint=False)]
    for r, (y, z, width, tall) in enumerate(((.117, snout_z + .006, .070, .043),
                                               (.161, snout_z + .004, .080, .049),
                                               (.194, snout_z, .085, .050),
                                               (.213, snout_z, .080, .046),
                                               (.226, snout_z, .067, .037))):
        for c, (u, v) in enumerate(outline):
            cloth.add(f"snout{r}_{c}", (u * width, y, z + v * tall), body.HEAD)
    for r in range(4):
        for c in range(len(outline)):
            d = (c + 1) % len(outline)
            cloth.face(f"snout{r}_{c} snout{r}_{d} snout{r+1}_{d} snout{r+1}_{c}", SNOUT, (0, .162, snout_z))
    # Join each half of the front to an oval rim, then turn that rim into the snout.
    divider = []
    for c, offset in enumerate((-.018, 0, .018)):
        name = f"snout_divide{c}"
        cloth.add(name, (0, .226, snout_z + offset), body.HEAD)
        divider.append(name)
    for side, tag in ((1, "r"), (-1, "l")):
        edge = [f"snout4_{(side * c) % len(outline)}" for c in range(9)] + divider
        middle = Vector((side * .031, .226, snout_z - .002))
        inside = middle - Vector((0, .060, 0))
        for c, vertex in enumerate(edge):
            heading = cloth.points[vertex] - middle
            angle = math.atan2(heading.z, heading.x)
            for r, (wide, tall, depth) in enumerate(((.016, .021, 0), (.012, .016, -.008))):
                oval = Vector((wide * math.cos(angle), depth, tall * math.sin(angle)))
                cloth.add(f"nostril{tag}{r}_{c}", middle + oval, body.HEAD)
        for c, vertex in enumerate(edge):
            d = (c + 1) % len(edge)
            cloth.face([vertex, edge[d], f"nostril{tag}0_{d}", f"nostril{tag}0_{c}"], SNOUT, inside)
            cloth.face(f"nostril{tag}0_{c} nostril{tag}0_{d} nostril{tag}1_{d} nostril{tag}1_{c}", SNOUT, inside)
        cloth.face([f"nostril{tag}1_{c}" for c in range(len(edge))], NOSTRIL, inside)
    seam = [cloth.points[f"snout3_{c}"] for c in range(len(outline))]
    patchwork_stitches(stitches, seam + seam[:1], 14, .014)
    rim = [on_canvas((u * .082, .14, snout_z + .005 + v * .054), front) for u, v in outline]
    patchwork_stitches(tacks, rim + rim[:1], 15, .011)

    def paint(p, n, stuff):
        shade = (n[:, 2] > .32).astype(int) - (n[:, 2] < -.28)
        worn, mended = patchwork_cloth(p, 3 + shade, ((112, 1.625, .048, .046, -1), (-140, 1.71, .050, .040, -1), (-66, 1.595, .034, .030, 1)))
        result = np.zeros((len(p), 3), dtype=int)
        for own, colors, tone in ((CLOTH, pink, worn), (HEM, pink, 1 + shade),
                                  (EAR, lining, 3 + shade), (SNOUT, muzzle, 3 + shade),
                                  (EYE_RIM, lining, np.full(len(p), 3)), (EYE, dark, np.full(len(p), 1)),
                                  (NOSTRIL, dark, np.full(len(p), 2))):
            mask = stuff == own
            result[mask] = dye(colors, tone[mask])
        ear = stuff == EAR
        piping = plate_edge(p[ear], ear_piping) < .010
        result[ear] = np.where(piping[:, None], dye(pink, 4 + shade[ear]), result[ear])
        result[(stuff == CLOTH) & mended] = rgb("e3c9b0")
        main_threads = np.isin(stuff, (HEM, EAR, SNOUT)) & (plate_edge(p, stitches) < .007)
        base_threads = (stuff == CLOTH) & (plate_edge(p, tacks) < .005)
        eye_threads = (stuff == CLOTH) & (plate_edge(p, eye_tacks) < .0055)
        thread = np.where((stuff == HEM)[:, None], rgb("d9b8a0"), rgb("824944"))
        result = np.where(main_threads[:, None], thread, result)
        result = np.where(eye_threads[:, None], rgb("6f3a3b"), result)
        return np.where(base_threads[:, None], rgb("6f3a3b"), result)

    points, faces, painted, second, *_ = cloth.result(paint)
    morphs = floppy_ears(cloth, {side: ("pigear" + side, (sign * .072, .002, 1.796), (sign * .149, .090, 1.917)) for sign, side in ((1, "r"), (-1, "l"))}, 18)
    return points, faces, painted, second, None, None, None, None, False, None, None, morphs


def patchwork_horse():
    """A chestnut fabric horse hood with a blaze and a stuffed mane."""
    cloth = Cloth()
    CANVAS, HEM, BRIDGE, NOSE, EAR, MANE, EYE_RIM, EYE, NOSTRIL = range(9)
    chestnut = ["422313", "5c321b", "774224", "91542f", "a9683d", "be7f50"]  # The Pony's own, from build_props.py.
    tan = ["514035", "6b5041", "8c6b57", "ae8a70", "c5a489"]
    mane = ["221a1c", "332622", "46332b", "594337", "725648"]
    dark = ["1c161a", "2f2326", "493134"]
    ivory = ["807058", "a49576", "cbb995", "e0d1ae", "eee1c3"]
    hem = patchwork_hood(cloth, CANVAS, HEM)
    stitches, tacks = [], []
    patchwork_stitches(stitches, hem + hem[:1], 12, .027)
    order = {name: i for i, name in enumerate(cloth.points)}
    hood = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons])
    forward = Vector((0, 1, 0))

    def on_canvas(at, out):
        hit = hood.ray_cast(Vector(at) + out * .10, -out, .20)[0]
        return hit if hit is not None else Vector(at)

    # A straight, stuffed muzzle with a rounded end panel.
    outline = [(math.sin(t), math.cos(t)) for t in np.linspace(0, math.tau, 16, endpoint=False)]
    muzzle_height = 1.652
    rows = ((.102, .073, .086), (.141, .078, .074), (.173, .076, .068),
            (.204, .079, .066), (.237, .084, .063), (.254, .081, .059),
            (.265, .068, .050))
    for r, (y, wide, tall) in enumerate(rows):
        for c, (u, v) in enumerate(outline):
            cloth.add(f"muzzle{r}_{c}", (u * wide, y, muzzle_height + v * tall), body.HEAD)
    for r, (y, _, _) in enumerate(rows[:-1]):
        for c in range(len(outline)):
            d = (c + 1) % len(outline)
            cloth.face(f"muzzle{r}_{c} muzzle{r}_{d} muzzle{r+1}_{d} muzzle{r+1}_{c}",
                       BRIDGE if r < 3 else NOSE, (0, y, muzzle_height))

    # Turn the muzzle fabric inward at both nostrils, so their contours remain clean at item scale.
    tip_y = rows[-1][0]
    split = []
    for i, offset in enumerate((-.025, 0, .025)):
        name = f"muzzle_divide{i}"
        cloth.add(name, (0, tip_y, muzzle_height + offset), body.HEAD)
        split.append(name)
    for sign, tag in ((1, "r"), (-1, "l")):
        edge = [f"muzzle6_{(sign * i) % 16}" for i in range(9)] + split
        centre = Vector((sign * .034, tip_y, muzzle_height + .009))
        inside = centre - forward * .06
        for c, vertex in enumerate(edge):
            at = cloth.points[vertex] - centre
            angle = math.atan2(at.z, at.x)
            for r, (wide, tall, depth) in enumerate(((.018, .020, 0), (.014, .015, -.009))):
                x, z = wide * math.cos(angle), tall * math.sin(angle)
                cloth.add(f"nostril{tag}{r}_{c}", centre + Vector((x, depth, z + .27 * sign * x)), body.HEAD)
        for c, vertex in enumerate(edge):
            d = (c + 1) % len(edge)
            cloth.face([vertex, edge[d], f"nostril{tag}0_{d}", f"nostril{tag}0_{c}"], NOSE, inside)
            cloth.face(f"nostril{tag}0_{c} nostril{tag}0_{d} nostril{tag}1_{d} nostril{tag}1_{c}", NOSE, inside)
        cloth.face([f"nostril{tag}1_{c}" for c in range(len(edge))], NOSTRIL, inside)
    seam = [cloth.points[f"muzzle3_{c}"].lerp(cloth.points[f"muzzle4_{c}"], .32) for c in range(len(outline))]
    patchwork_stitches(stitches, seam + seam[:1], 14, .017)

    for sign, side in ((1, "r"), (-1, "l")):
        # Tapered cloth ears, upright and cupped in the centre.
        edge = [Vector((sign * x, y, z + (.012 if sign > 0 else -.008) * (z - 1.79) / .16))
                for x, y, z in ((.044, -.018, 1.796), (.041, -.014, 1.866), (.054, .001, 1.917),
                                (.075, .024, 1.956), (.093, .029, 1.938), (.108, .016, 1.904),
                                (.119, -.006, 1.857), (.103, -.022, 1.801), (.067, -.032, 1.786))]
        centre = sum(edge, Vector()) / len(edge)
        ear = [[centre.lerp(point, scale) + Vector((0, roundness, 0)) for point in edge]
               for scale, roundness in ((1, 0), (.87, .011), (.66, .017), (.024, .012))]
        title = "horseear" + side
        front_of_ear = centre - forward * .08
        cloth.plate(title, ear, body.HEAD, EAR, lambda at: front_of_ear, closed=True, lining=CANVAS, thick=.011, rims=(0,))
        cloth.face([f"{title}3_{c}" for c in range(len(edge))], EAR, front_of_ear)
        cloth.face([f"{title}3_{c}_in" for c in range(len(edge))], CANVAS, centre + forward)
        patchwork_stitches(stitches, ear[1] + ear[1][:1], 6, .013)

        # Oval eyes sit high on the cheeks and use a single felt outline.
        normal = Vector((sign * .76, .65, 0)).normalized()
        across = Vector((sign * .65, -.76, 0))
        base = Vector((sign * .082, .110, 1.740))
        eye_outline = [(math.cos(t) * .033, math.sin(t) * .042) for t in np.linspace(0, math.tau, 14, endpoint=False)]

        def eye_point(u, v):
            return on_canvas(base + across * u + Vector((0, 0, v)), normal)

        title = "horseeye" + side
        for r, (scale, puff) in enumerate(((1, .002), (.93, .012), (.74, .013), (.65, .009))):
            for c, (u, v) in enumerate(eye_outline):
                cloth.add(f"{title}{r}_{c}", eye_point(u * scale, v * scale) + normal * puff, body.HEAD)
        for r in range(3):
            for c in range(len(eye_outline)):
                d = (c + 1) % len(eye_outline)
                cloth.face(f"{title}{r}_{c} {title}{r}_{d} {title}{r+1}_{d} {title}{r+1}_{c}", EYE_RIM, base - normal)
        middle = title + "_centre"
        cloth.add(middle, eye_point(0, 0) + normal * .011, body.HEAD)
        for c in range(len(eye_outline)):
            cloth.face([f"{title}3_{c}", f"{title}3_{(c + 1) % len(eye_outline)}", middle], EYE, base - normal)
        trace = [eye_point(.041 * math.cos(t), .050 * math.sin(t)) for t in np.linspace(-1.08, 1.77, 12)]
        patchwork_stitches(tacks, trace, 5, .012)

    # One stuffed panel forms the forelock and dark strip down the nape.
    mane_rows = ((-.030, .115, 1.801, .019, .013, (0, .82, .56)),
                 (-.029, .075, 1.831, .044, .029, (0, .57, .82)),
                 (-.007, .023, 1.846, .058, .050, (0, .15, .99)),
                 (.004, -.028, 1.834, .056, .054, (0, -.37, .93)),
                 (-.012, -.072, 1.807, .056, .050, (0, -.72, .69)),
                 (-.028, -.097, 1.759, .063, .047, (0, -.96, .27)),
                 (-.035, -.105, 1.704, .060, .050, (0, -1, 0)),
                 (-.033, -.107, 1.649, .052, .047, (0, -1, 0)),
                 (-.029, -.104, 1.602, .042, .044, (0, -1, 0)),
                 (-.021, -.103, 1.563, .024, .023, (0, -1, 0)))
    shape = ((-1, .24), (-.90, .66), (-.56, .93), (0, 1), (.58, .86),
             (.89, .57), (1, .17), (.53, -.19), (-.62, -.19))
    for r, (x, y, z, wide, thick, way) in enumerate(mane_rows):
        at, outward = Vector((x, y, z)), Vector(way)
        for c, (u, v) in enumerate(shape):
            cloth.add(f"mane{r}_{c}", at + Vector((u * wide, 0, 0)) + outward * (v * thick), body.HEAD)
    for r in range(len(mane_rows) - 1):
        for c in range(len(shape)):
            d = (c + 1) % len(shape)
            cloth.face(f"mane{r}_{c} mane{r}_{d} mane{r+1}_{d} mane{r+1}_{c}", MANE, mane_rows[r][:3])
    for r, inside in ((0, 1), (len(mane_rows) - 1, len(mane_rows) - 2)):
        cloth.face([f"mane{r}_{c}" for c in range(len(shape))], MANE, mane_rows[inside][:3])
    for c in (1, 5):
        patchwork_stitches(stitches, [cloth.points[f"mane{r}_{c}"] for r in range(len(mane_rows))], 8, .020)

    def paint(p, n, stuff):
        x, y, z = p.T
        shade = (n[:, 2] > .36).astype(int) - (n[:, 2] < -.29)
        worn, mended = patchwork_cloth(p, 3 + shade, ((104, 1.625, .046, .046, -1), (-100, 1.66, .044, .040, 1), (-62, 1.585, .032, .026, -1)))
        tones = (
            (CANVAS, chestnut, worn), (HEM, chestnut, 1 + shade), (BRIDGE, chestnut, 3 + shade),
            (NOSE, tan, 3 + shade), (EAR, tan, 2 + shade), (MANE, mane, 2 + shade),
            (EYE_RIM, chestnut, np.full(len(p), 1)), (EYE, dark, np.ones(len(p))), (NOSTRIL, dark, np.full(len(p), 2)),
        )
        result = np.zeros((len(p), 3), dtype=int)
        for material, palette, tone in tones:
            mask = stuff == material
            result[mask] = dye(palette, tone[mask])
        # The blaze follows the forehead onto the nose bridge with a small, irregular taper.
        offset = np.interp(z, (1.633, 1.707, 1.770, 1.816), (.004, -.008, -.006, .013))
        width = np.interp(z, (1.637, 1.688, 1.752, 1.797, 1.828), (.008, .018, .027, .018, .004))
        blaze = np.isin(stuff, (CANVAS, BRIDGE)) & (y > .078) & (z > 1.637) & (z < 1.828) & (np.abs(x - offset) < width)
        result = np.where(blaze[:, None], dye(ivory, 3 + shade), result)
        result[(stuff == CANVAS) & mended & ~blaze] = rgb("c9a57e")
        sewn = np.isin(stuff, (HEM, EAR, MANE, NOSE)) & (plate_edge(p, stitches) < .007)
        thread = np.where((stuff == HEM)[:, None], rgb("af8262"), rgb("9e775a"))
        result = np.where(sewn[:, None], thread, result)
        small_stitches = (stuff == CANVAS) & (plate_edge(p, tacks) < .006)
        return np.where(small_stitches[:, None], rgb("785642"), result)

    points, faces, painted, second, *_ = cloth.result(paint)
    # Bend past the fixed seam, with the nose panel and nostrils moving together.
    seam_y = rows[1][0]
    pivot = Vector((0, seam_y, muzzle_height))
    morphs = {}
    for shape_name, degrees in (("muzzle_up", 12), ("muzzle_down", -12)):
        rotation = Matrix.Rotation(math.radians(degrees), 3, "X")
        moved = []
        for name, at in cloth.points.items():
            if name.startswith(("muzzle", "nostril")):
                flex = min(1, max(0, (at.y - seam_y) / (rows[-2][0] - seam_y)))
                at = at.lerp(pivot + rotation @ (at - pivot), flex)
            moved.append(at)
        morphs[shape_name] = moved
    return points, faces, painted, second, None, None, None, None, False, None, None, morphs


def patchwork_rat():
    """A grey patchwork rat hood with a pointed snout, big round ears, buck teeth and whiskers."""
    cloth = Cloth()
    CANVAS, HEM, SNOUT, EAR, NOSE, TEETH, WHISKER, EYE_RIM, EYE = range(9)
    fur = ["2b2422", "41372f", "584b40", "706152", "8a7a67", "a4937f"]
    pink = ["5c302d", "824944", "a5645c", "bd7e74", "d3988b", "e3b0a2"]
    ivory = ["807058", "a49576", "cbb995", "e0d1ae", "eee1c3"]
    dark = ["1c161a", "2f2326", "493134"]
    hem = patchwork_hood(cloth, CANVAS, HEM)
    stitches, tacks = [], []
    patchwork_stitches(stitches, hem + hem[:1], 12, .028)
    order = {name: i for i, name in enumerate(cloth.points)}
    hood = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons])
    forward = Vector((0, 1, 0))

    def on_canvas(at, out):
        hit = hood.ray_cast(Vector(at) + out * .10, -out, .20)[0]
        return hit if hit is not None else Vector(at)

    def stuffed(title, rows, count, stuff):
        """A closed cushion of oval rings from back to front, each (y, height, half width, half height)."""
        for r, (y, z, wide, tall) in enumerate(rows):
            for c, t in enumerate(np.linspace(0, math.tau, count, endpoint=False)):
                cloth.add(f"{title}{r}_{c}", (math.sin(t) * wide, y, z + math.cos(t) * tall), body.HEAD)
        for r, ((y, z, *_), (y2, z2, *_)) in enumerate(zip(rows, rows[1:])):
            for c in range(count):
                d = (c + 1) % count
                cloth.face(f"{title}{r}_{c} {title}{r}_{d} {title}{r+1}_{d} {title}{r+1}_{c}", stuff, (0, (y + y2) / 2, (z + z2) / 2))
        cloth.face([f"{title}{len(rows) - 1}_{c}" for c in range(count)], stuff, (0, rows[0][0], rows[0][1]))

    # The snout narrows to a round pink nose, with two teeth under it.
    stuffed("snout", ((.095, 1.672, .082, .084), (.146, 1.668, .074, .070), (.196, 1.660, .059, .054),
                      (.242, 1.652, .044, .040), (.274, 1.648, .032, .029), (.288, 1.647, .020, .019)), 14, SNOUT)
    stuffed("nose", ((.274, 1.660, .014, .013), (.284, 1.660, .025, .022), (.299, 1.660, .027, .024), (.312, 1.660, .018, .015)), 10, NOSE)
    for r in (1, 3):
        ring = [cloth.points[f"snout{r}_{c}"] for c in range(14)]
        patchwork_stitches(stitches, ring + ring[:1], 12 if r == 1 else 7, .013)
    rim = [on_canvas((math.sin(t) * .084, .14, 1.670 + math.cos(t) * .082), forward) for t in np.linspace(0, math.tau, 17)]
    patchwork_stitches(tacks, rim, 15, .011)
    for sign, side in ((1, "r"), (-1, "l")):
        middle = Vector((sign * .0125, .262, 1.605))
        for x, y, z in np.ndindex(2, 2, 2):
            tip = (1 - z) * .0015
            cloth.add(f"tooth{side}{x}{y}{z}", middle + Vector(((2 * x - 1) * (.0115 - tip), (2 * y - 1) * (.007 - tip), .026 if z else -.026 - (.004 if sign > 0 else 0))), body.HEAD)
        for corners in ("000 100 110 010", "001 101 111 011", "000 100 101 001", "010 110 111 011", "000 010 011 001", "100 110 111 101"):
            cloth.face([f"tooth{side}{corner}" for corner in corners.split()], TEETH, middle)

        # Three stiff threads on each cheek.
        for k, (rise, sweep) in enumerate(((.040, -.030), (.006, -.012), (-.030, -.022))):
            root = Vector((sign * .036, .232, 1.655 + (1 - k) * .012))
            tip = root + Vector((sign * .118, sweep, rise))
            for r, (at, thick) in enumerate(((root, .0040), (root.lerp(tip, .55) + Vector((0, 0, .008)), .0032), (tip, .0016))):
                for c, t in enumerate((.5, 2.6, 4.7)):
                    cloth.add(f"whisker{side}{k}{r}_{c}", at + Vector((0, math.cos(t), math.sin(t))) * thick, body.HEAD)
            for r in range(2):
                for c in range(3):
                    d = (c + 1) % 3
                    names = [f"whisker{side}{k}{r}_{c}", f"whisker{side}{k}{r}_{d}", f"whisker{side}{k}{r+1}_{d}", f"whisker{side}{k}{r+1}_{c}"]
                    cloth.face(names, WHISKER, sum((cloth.points[f"whisker{side}{k}{i}_{j}"] for i in (r, r + 1) for j in range(3)), Vector()) / 6)

        # Big round ears, cupped in the middle. The left one has a bite out of it.
        hub = Vector((sign * .116, .002, 1.858 + (.006 if sign > 0 else -.006)))
        out, up = Vector((sign * .93, -.28, .22)).normalized(), Vector((-sign * .24, 0, .97)).normalized()
        edge = []
        for c, t in enumerate(np.linspace(0, math.tau, 14, endpoint=False)):
            size = .74 if sign < 0 and c == 2 else 1
            edge.append(hub + (out * math.cos(t) * (.066 + .014 * math.sin(t)) + up * math.sin(t) * .084) * size)
        ear = [[hub.lerp(point, scale) + forward * roundness for point in edge]
               for scale, roundness in ((1, 0), (.88, .006), (.70, .003), (.40, -.003), (.03, -.005))]
        title = "ratear" + side
        front_of_ear = hub - forward * .4
        cloth.plate(title, ear, body.HEAD, EAR, lambda at: front_of_ear, closed=True, lining=CANVAS, thick=.012, rims=(0,))
        cloth.face([f"{title}4_{c}" for c in range(len(edge))], EAR, front_of_ear)
        cloth.face([f"{title}4_{c}_in" for c in range(len(edge))], CANVAS, hub + forward)
        patchwork_stitches(stitches, ear[1] + ear[1][:1], 11, .013)

        # Small, beady eyes, each in a felt ring.
        normal = Vector((sign * .60, .80, 0)).normalized()
        across = Vector((sign * .80, -.60, 0))
        base = Vector((sign * .074, .120, 1.762))
        outline = [(math.cos(t) * .031, math.sin(t) * .033) for t in np.linspace(0, math.tau, 14, endpoint=False)]

        def eye_point(u, v):
            return on_canvas(base + across * u + Vector((0, 0, v)), normal)

        title = "rateye" + side
        for r, (scale, puff) in enumerate(((1, .002), (.93, .011), (.76, .013), (.70, .012))):
            for c, (u, v) in enumerate(outline):
                cloth.add(f"{title}{r}_{c}", eye_point(u * scale, v * scale) + normal * puff, body.HEAD)
        for r in range(3):
            for c in range(len(outline)):
                d = (c + 1) % len(outline)
                cloth.face(f"{title}{r}_{c} {title}{r}_{d} {title}{r+1}_{d} {title}{r+1}_{c}", EYE_RIM, base - normal)
        cloth.add(title + "_centre", eye_point(0, 0) + normal * .021, body.HEAD)
        for c in range(len(outline)):
            cloth.face([f"{title}3_{c}", f"{title}3_{(c + 1) % len(outline)}", title + "_centre"], EYE, base - normal)
        trace = [eye_point(.039 * math.cos(t), .041 * math.sin(t)) for t in np.linspace(-.6, 2.4, 12)]
        patchwork_stitches(tacks, trace, 5, .011)

    def paint(p, n, stuff):
        shade = (n[:, 2] > .34).astype(int) - (n[:, 2] < -.28)
        worn, mended = patchwork_cloth(p, 3 + shade, ((100, 1.63, .046, .048, 1), (-118, 1.69, .048, .042, -1), (-64, 1.590, .034, .028, 1)))
        result = np.zeros((len(p), 3), dtype=int)
        for own, colors, tone in ((CANVAS, fur, worn), (HEM, fur, 1 + shade), (SNOUT, fur, 4 + shade), (EAR, pink, 3 + shade),
                                  (NOSE, pink, 3 + shade), (TEETH, ivory, 3 + shade), (WHISKER, ivory, np.full(len(p), 1)),
                                  (EYE_RIM, fur, np.full(len(p), 1)), (EYE, dark, (n[:, 2] > .3).astype(int))):
            mask = stuff == own
            result[mask] = dye(colors, tone[mask])
        result[(stuff == CANVAS) & mended] = rgb("c4b195")
        sewn = np.isin(stuff, (HEM, EAR, SNOUT)) & (plate_edge(p, stitches) < .0065)
        thread = np.where((stuff == EAR)[:, None], rgb("824944"), np.where((stuff == HEM)[:, None], rgb("a4937f"), rgb("41372f")))
        result = np.where(sewn[:, None], thread, result)
        small_stitches = (stuff == CANVAS) & (plate_edge(p, tacks) < .0055)
        return np.where(small_stitches[:, None], rgb("2b2422"), result)

    points, faces, painted, second, *_ = cloth.result(paint)
    morphs = floppy_ears(cloth, {side: ("ratear" + side, (sign * .098, .002, 1.790), (sign * .136, .002, 1.940)) for sign, side in ((1, "r"), (-1, "l"))})
    return points, faces, painted, second, None, None, None, None, False, None, None, morphs


def bunny_ears():
    """Tall sculpted rabbit ears on a slim skull-hugging headband. Built as a loose hat so thick hair stays un-squished and mostly hides the band."""
    cloth = Cloth()
    BAND, EAR_OUT, EAR_IN = range(3)

    # --- 1. Slim skull-hugging headband (from right temple over crown to left temple) ---
    # Hugs tight to the male skull (only +1.5..5.5 mm off bare head, 13 mm wide) so thick hair naturally covers it.
    arc_right = (
        (.088, -.003, 1.706), (.087, -.003, 1.740), (.082, -.003, 1.773),
        (.069, -.003, 1.795), (.050, -.003, 1.808), (.025, -.003, 1.812), (0.0, -.003, 1.813),
    )
    arc = list(arc_right) + [(-x, y, z) for x, y, z in reversed(arc_right[:-1])]
    head_c = Vector((0.0, -.003, 1.700))
    for i, pt in enumerate(arc):
        p = Vector(pt)
        out_v = Vector((p.x, 0.0, p.z - head_c.z)).normalized()
        for tag, dy, dr in (("a", .0065, .0055), ("b", -.0065, .0055), ("c", -.0065, .0010), ("d", .0065, .0010)):
            cloth.add(f"hb_{tag}{i}", p + Vector((0.0, dy, 0.0)) + out_v * dr, body.HEAD)
    for i in range(len(arc) - 1):
        mid = (Vector(arc[i]) + Vector(arc[i + 1])) * .5
        cloth.face(f"hb_a{i} hb_b{i} hb_b{i + 1} hb_a{i + 1}", BAND, head_c)
        cloth.face(f"hb_c{i} hb_d{i} hb_d{i + 1} hb_c{i + 1}", BAND, mid + (mid - head_c).normalized() * .1)
        cloth.face(f"hb_d{i} hb_a{i} hb_a{i + 1} hb_d{i + 1}", BAND, mid - Vector((0, .05, 0)))
        cloth.face(f"hb_b{i} hb_c{i} hb_c{i + 1} hb_b{i + 1}", BAND, mid + Vector((0, .05, 0)))
    for idx, side_ref in ((0, (.04, -.003, 1.73)), (len(arc) - 1, (-.04, -.003, 1.73))):
        cloth.face(f"hb_a{idx} hb_b{idx} hb_c{idx} hb_d{idx}", BAND, side_ref)

    # --- 2. Two tall rounded rabbit ears turned slightly outward with subtle natural asymmetry ---
    # Each ear has 8 rings vertically with a soft concave cupped inner-ear channel and plump rounded back/tip.
    # Right ear (+X): turned slightly outward (+yaw), slightly more tilted out.
    # Left ear (-X): turned slightly outward (-yaw), slightly taller & straighter.
    ear_specs = (
        ("er", Vector((.045, -.002, 1.795)), .244, .21, .28, .004),
        ("el", Vector((-.043, -.002, 1.796)), .252, -.13, -.34, .002),
    )
    # (t_height, half_width, half_depth, scoop_depth) — fuller upper oval & softly rounded dome tip.
    profile = (
        (0.00, .017, .014, .000),
        (0.14, .026, .016, .003),
        (0.34, .034, .017, .006),
        (0.56, .036, .017, .006),
        (0.75, .033, .016, .005),
        (0.88, .026, .013, .003),
        (0.96, .017, .009, .001),
        (1.00, .008, .0055, .000),
    )
    # 8 ring points around the ear cross-section: plump rounded oval with a narrower inner cup so pink stays well inside the fur rim.
    ring_uv = (
        (0.00, 0.50, True),    # 0: front center (recessed concave inner hollow)
        (0.40, 0.86, True),    # 1: front-outer rounded ridge (fur border begins here)
        (1.00, 0.30, False),   # 2: outer furry edge
        (0.72, -0.74, False),  # 3: back-outer
        (0.00, -1.00, False),  # 4: back furry spine
        (-0.72, -0.74, False), # 5: back-inner
        (-1.00, 0.30, False),  # 6: inner furry edge
        (-0.40, 0.86, True),   # 7: front-inner rounded ridge (fur border begins here)
    )
    ear_axes = []
    for tag, root, length, tilt_x, yaw, back_curve in ear_specs:
        # Local frame: up axis tilted outward along X and slightly forward along +Y.
        up_dir = Vector((math.sin(tilt_x), .09, math.cos(tilt_x))).normalized()
        fwd_base = Vector((math.sin(yaw), math.cos(yaw), 0.0)).normalized()
        side_dir = fwd_base.cross(up_dir).normalized()
        fwd_dir = up_dir.cross(side_dir).normalized()
        ear_axes.append((root, up_dir, fwd_dir, side_dir, length))
        centers = []
        for ri, (t, w, d, scoop) in enumerate(profile):
            # Subtle graceful curve outward near top and slight forward sweep.
            bend_x = math.sin(t * math.pi * .65) * (.010 if tilt_x > 0 else -.006)
            bend_y = (t ** 1.8) * back_curve
            cen = root + up_dir * (t * length) + Vector((bend_x, bend_y, 0.0))
            centers.append(cen)
            for k, (u, v, is_front) in enumerate(ring_uv):
                local_y = v * d - (scoop if k == 0 else scoop * .22 if k in (1, 7) else 0.0)
                pt = cen + side_dir * (u * w) + fwd_dir * local_y
                cloth.add(f"{tag}_{ri}_{k}", pt, body.HEAD)
        for ri in range(len(profile) - 1):
            mid = (centers[ri] + centers[ri + 1]) * .5
            for k in range(8):
                m = (k + 1) % 8
                # Front recessed hollow quads (k=0 and k=7) tagged EAR_IN for rosy-pink inner ear painting.
                stf = EAR_IN if (k in (0, 7) and 1 <= ri <= 5) else EAR_OUT
                cloth.face(f"{tag}_{ri}_{k} {tag}_{ri}_{m} {tag}_{ri + 1}_{m} {tag}_{ri + 1}_{k}", stf, mid)
        cloth.face([f"{tag}_7_{k}" for k in range(8)], EAR_OUT, centers[6])
        cloth.face([f"{tag}_0_{k}" for k in range(8)], EAR_OUT, centers[1])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, rows = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        shade = (n[:, 2] > .42).astype(int) - (n[:, 2] < -.32).astype(int)
        # Fine vertical fur-strand texture along the tall ears.
        strand = np.floor((p[:, 0] + forward * .6) * DENSITY * .85)
        fur_n = np.modf(np.abs(np.sin(strand * 12.9898 + 3.7) * 43758.5453))[0]
        fur_grain = (np.mod(column + deep, 2) == 0).astype(int)

        # Normalized height t along each ear (0 at crown base -> 1 at ear tip).
        t_ear = np.clip((z - 1.795) / .246, 0.0, 1.0)

        # 0..5: Warm ivory-cream fluffy rabbit fur, shaded softly near the base & outer edges.
        fur_t = np.clip(4 + shade - (fur_n > .62).astype(int) * fur_grain - (t_ear < .18).astype(int), 1, 5)
        # Soft creamy highlight along front fur rim bordering the inner ear.
        fur_t = np.where((n[:, 1] > .35) & (t_ear > .18) & (t_ear < .78), np.minimum(fur_t + 1, 5), fur_t)

        # 9..11: Smoky charcoal-slate gradient on the ear tips (feathered fur-tuft transition; white/pink variants remap 9..11 to fur).
        tip_cut = .74 + .10 * (fur_n - .5)
        tip_deep = .86 + .07 * (fur_n - .5)
        is_tip = (stuff != BAND) & (t_ear > tip_cut)
        tip_t = np.where(t_ear > tip_deep, 9, np.where(t_ear > (tip_cut + tip_deep) * .5, 10, 11))
        # Left ear (-X) has slightly deeper smoky tip shading on the back like the reference.
        left_smoky = (p[:, 0] < 0) & (stuff != BAND) & (t_ear > tip_cut - .05) & (n[:, 1] < .20)
        tip_t = np.where(left_smoky & (t_ear > .78), np.maximum(tip_t - 1, 9), tip_t)

        # 6..8: Soft rosy-peach inner ear hollow (warm center, slightly deeper shaded crease down middle).
        in_t = np.where(t_ear < .28, 6, np.where(fur_n > .45, 7, 8))
        in_t = np.where(t_ear > .74, 6, in_t)

        # 12..14: Slim chestnut leather headband (hidden under thick hair, clean & neat when visible).
        band_t = np.clip(13 + (n[:, 2] > .35).astype(int) - (n[:, 2] < -.25).astype(int), 12, 14)

        tone = np.where(stuff == BAND, band_t, np.where(is_tip | left_smoky, tip_t, np.where(stuff == EAR_IN, in_t, fur_t)))
        return dye(BUNNY_EARS, tone)

    points_, polygons, painted, second, *_ = cloth.result(paint)
    return points_, polygons, painted, second, None, None, None, None, False


def rider_helmet():
    """A modern full-face motorcycle helmet: a round shell that bulges out over the chin, a dark visor on a pivot either side,
    a vent in the chin, and a small spoiler behind. All of it turns with the head."""
    cloth = Cloth()
    LINING, SHELL, VISOR, PIVOT, VENT, SPOILER = range(6)
    HEAD, MIDDLE = {"head": 1}, .010
    core, around = lambda at: Vector((0, MIDDLE, min(max(at.z, 1.60), 1.76))), lambda at: Vector((0, MIDDLE, at.z))
    # From the rim up: height, how wide, how far to the front and the back, and how much further the middle of the front.
    SHAPE = ((1.546, .100, .138, .112, .004), (1.572, .115, .160, .128, .007), (1.618, .123, .168, .139, .008), (1.655, .125, .158, .143, .004), (1.700, .127, .150, .146, .002),
             (1.745, .125, .142, .146, 0), (1.785, .113, .124, .132, 0), (1.818, .087, .094, .103, 0), (1.840, .053, .058, .064, 0), (1.848, .020, .022, .026, 0))

    def spot(turn, z, out=0.0):
        """Round the shell, by degrees from the front."""
        wide, front, back, point = (float(np.interp(z, [r[0] for r in SHAPE], [r[k] for r in SHAPE])) for k in (1, 2, 3, 4))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        return Vector((0 if turn in (0, 180) else s * (wide + out), MIDDLE + c * ((front if c > 0 else back) + out) + point * max(0, 1 - turn / 22), z))

    turns = (0, 22, 45, 67, 90, 112, 135, 157, 180)
    rows = [[spot(turn, z + (.010 * (1 - math.cos(math.radians(turn))) if k == 0 else 0)) for turn in turns] for k, (z, *_) in enumerate(SHAPE)]
    cloth.plate("shell", rows, HEAD, SHELL, core, lining=LINING, rims=(0,), thick=.008)
    cloth.add("top", (0, MIDDLE, 1.850), HEAD)
    for c in range(8):
        cloth.face(f"shell9_{c} shell9_{c + 1} top", SHELL, core(Vector((0, 0, 1.7))))
    ahead = (0, 22, 45, 67, 84)
    lift = lambda turn: (turn / 84)**2
    cloth.plate("visor", [[spot(turn, z, out) for turn in ahead for z in (low + rise * lift(turn),)] for low, rise, out in ((1.656, .022, .003), (1.668, .018, .007), (1.700, 0, .008), (1.738, -.006, .007), (1.752, -.014, .003))], HEAD, VISOR, around)
    for size, out, name in ((.024, .002, 0), (.022, .012, 1), (.010, .014, 2), (.0006, .014, 3)):
        for k in range(8):
            a = math.radians(k * 45 + 22.5)
            cloth.add(f"pivot{name}_{k}", (.125 + out, .006 + math.cos(a) * size, 1.704 + math.sin(a) * size), HEAD)
    for r in range(3):
        for k in range(8):
            cloth.face(f"pivot{r}_{k} pivot{r}_{(k + 1) % 8} pivot{r + 1}_{(k + 1) % 8} pivot{r + 1}_{k}", PIVOT, (.110, .006, 1.704))
    cloth.plate("vent", [[spot(turn, z, out) for turn in (0, 14, 27)] for z, out in ((1.588, .002), (1.596, .010), (1.616, .010), (1.628, .002))], HEAD, VENT, around)
    cloth.plate("spoiler", [[spot(turn, z, out * (1 if turn > 125 else .3)) for turn in (112, 135, 157, 180)] for z, out in ((1.806, .002), (1.786, .014), (1.768, .026), (1.758, .022), (1.752, .002))], HEAD, SPOILER, around)
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, row = (np.floor(v * DENSITY + .5) for v in (side, z))
        q, turn = np.stack([side, forward, z], 1), np.degrees(np.arctan2(side, forward - MIDDLE))
        shade = np.where(n[:, 2] > .55, 1, np.where(n[:, 2] < -.25, -1, 0))
        tone = 2 + shade + ((n[:, 2] > .75) & (forward > .02))
        # A broad stripe over the top, and one along each side that climbs to the back.
        over = (z > 1.742) & (side < .045)
        tone = np.where(over, 11, tone)
        tone = np.where(over & (side < .034), 8 + shade, tone)
        climb = z - (1.592 + .075 * np.clip((turn - 30) / 130, 0, 1)**1.4)
        wide = .024 * np.clip((turn - 24) / 40, 0, 1)
        tone = np.where((turn > 24) & (np.abs(climb) < wide + .008) & (z < 1.72), 11 + np.minimum(shade, 0), tone)
        tone = np.where((turn > 24) & (np.abs(climb) < wide) & (z < 1.72), 8 + np.minimum(shade, 0), tone)
        tone = np.where((z < 1.562 + .010 * (1 - np.cos(np.radians(turn)))), 0, tone)  # The rubber round the opening.
        # The visor, with a seam round it and a slanted glint on one side.
        seam = (stuff == SHELL) & (turn < 92) & (z > 1.646) & (z < 1.762)
        tone = np.where(seam, 0, tone)
        far = plate_edge(q, cloth.edges[VISOR])
        slant = p[:, 0] + (z - 1.70) * .7
        glass = 17 + (z > 1.712) - (z < 1.675)
        glass = np.where((np.abs(slant - .052) < .010) | (np.abs(slant - .074) < .004), 19, glass)
        glass = np.where(far < .007, 16, glass)
        away = np.hypot(forward - .006, z - 1.704)
        pivot = np.where(away < .010, 14, np.where(away < .014, 1, 4 + (n[:, 2] > .4)))
        vent = np.where((z > 1.598) & (z < 1.616), np.where(np.mod(column, 3) == 0, 3, 0), 4)
        spoiler = np.where(z > 1.768, 3 + (z > 1.785), 1)
        spoiler = np.where((np.abs(side - .040) < .006) & (z > 1.768), 11, np.where((side < .034) & (z > 1.768), 8, spoiler))
        return dye(RIDER, np.select([stuff == LINING, stuff == VISOR, stuff == PIVOT, stuff == VENT, stuff == SPOILER], [0, glass, pivot, vent, spoiler], tone))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


def skate_helmet():
    """A plain helmet for a skateboard or a bicycle: a round shell with a rubber edge, that comes down behind the ears, with vents.
    As roomy as the bucket."""
    cloth = Cloth()
    LINING, SHELL = range(2)
    HEAD, MIDDLE, WIDEST = {"head": 1}, .010, 1.760
    core = lambda at: Vector((0, MIDDLE, min(at.z, 1.754)))
    turns = (0, 22, 45, 67, 90, 112, 135, 157, 180)
    edge = lambda turn: np.interp(turn, (0, 45, 67, 90, 112, 135, 180), (1.724, 1.720, 1.706, 1.688, 1.664, 1.644, 1.634))

    def spot(turn, z, out=0.0):
        wide = float(np.interp(z, (1.629, 1.674, 1.714, WIDEST, 1.792, 1.820, 1.844, 1.862, 1.872), (.128, .132, .1345, .1350, .1275, .1100, .0810, .0470, .0180))) + out
        a = math.radians(turn)
        return Vector((0 if turn in (0, 180) else math.sin(a) * wide, MIDDLE + math.cos(a) * wide * 1.09, z))

    rows = [[spot(turn, edge(turn) + up, out) for turn in turns] for up, out in ((0, .002), (.004, .005), (.012, .005), (.015, .001))]
    rows += [[spot(turn, edge(turn) + (WIDEST - edge(turn)) * .62) for turn in turns]]
    rows += [[spot(turn, z) for turn in turns] for z in (WIDEST, 1.792, 1.820, 1.844, 1.862, 1.872)]
    cloth.plate("shell", rows, HEAD, SHELL, core, lining=LINING, rims=(0,), thick=.007)
    cloth.add("top", (0, MIDDLE, 1.874), HEAD)
    for c in range(8):
        cloth.face(f"shell{len(rows) - 1}_{c} shell{len(rows) - 1}_{c + 1} top", SHELL, (0, MIDDLE, 1.674))
    cloth.mirror()

    def paint(p, n, stuff):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1] - MIDDLE, p[:, 2]
        turn = np.degrees(np.arctan2(side, ahead / 1.09))
        above = z - edge(turn)
        tone = 3 + (n[:, 2] > .62).astype(int) - (above < .024)
        tone = np.where((n[:, 2] > .55) & (n[:, 2] < .72) & (np.abs(turn - 38) < 13), 5, tone)  # A dull shine on the shoulder.
        # Vents: long ones over the top, and round ones along the sides. Dark, with the light on the lower lip.
        long = lambda x, y, half, size, by: np.hypot(side - x, np.maximum(np.abs(ahead - y + by) - half, 0)) < size
        up = n[:, 2] > .42
        for x, y, half in ((.028, .066, .018), (.028, -.004, .018), (.028, -.074, .018)):
            tone = np.where(up & long(x, y, half, .0125, 0), 5 if y > 0 else 4, tone)
            tone = np.where(up & long(x, y, half, .0095, .002), 0, tone)
        reach = .137 * np.radians(turn)
        for at, level in ((62, 1.764), (90, 1.757), (118, 1.750)):
            away = lambda by: np.hypot(reach - .137 * np.radians(at), z - level + by)
            tone = np.where(~up & (away(0) < .0170), 5, tone)
            tone = np.where(~up & (away(-.002) < .0132), 0, tone)
        tone = np.where(above < .0135, np.where(above > .009, 9, 8), tone)
        return dye(SKATE, np.where(stuff == LINING, 6 + (n[:, 2] < -.5), tone))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


def rider_edges(p, edges, plain):
    """An armour pad: dark next to its edge, which catches the light."""
    far = plate_edge(p, edges)
    return np.where(far < .0062, 5, np.where(far < .0135, 0, plain))


RIDER_SHARE = lambda leg: {"hips": 1 - leg, "thigh": leg}
# Everything about the jacket that depends on the body: his here, hers in build_cosmetics_female.py.
HIS_RIDER_JACKET = dict(
    trunk=Vector((.06, -.01, 1.40)), ball=Vector((.236, -.022, 1.40)), arm_from=.19, thick=.013, cuff=1, band=1.292,
    neck=(((0, .10, 1.446), {"chest": 1}), ((.044, .09, 1.452), {"chest": 1}), ((.074, .04, 1.484), {"chest": .75, "clavicle": .25}), ((.092, -.008, 1.508), {"chest": .75, "clavicle": .25}),
          ((.066, -.084, 1.500), {"chest": .75, "clavicle": .25}), ((0, -.105, 1.486), {"chest": 1})),
    collar=((0, .092, 1.496), (.036, .084, 1.501), (.068, .046, 1.519), (.080, -.008, 1.538), (.064, -.078, 1.542), (0, -.100, 1.538)),
    own={}, more={"arm1r": .009, "arm1s": .008, "clav2": .018, "arm1p": .024, "arm0q": .015, "pec2": .024},
    rows=[(name, z, [(0, front), (.52 * wide, front * .97), (.86 * wide, front * .62), (wide, -.004), (.90 * wide, back * .66), (.52 * wide, back * .98), (0, back)], weights) for name, z, wide, front, back, weights in (
        ("ribs", 1.215, .197, .167, -.131, [{"chest": .6, "spine": .4}] * 7), ("belly", 1.095, .183, .160, -.118, [{"spine": .9, "hips": .1}] * 7), ("belt", .985, .191, .165, -.143, [{"hips": .72, "spine": .28}] * 7),
        ("hem", .935, .203, .172, -.160, [RIDER_SHARE(x) for x in (0, .08, .1, .08, .05, .03, 0)]), ("band", .900, .206, .174, -.165, [RIDER_SHARE(x) for x in (0, .15, .2, .15, .08, .05, 0)]))])


def rider_jacket(shape=HIS_RIDER_JACKET):
    """A leather racing jacket: zipped up to a stand collar, with pads on the shoulders and elbows, and gauntlet gloves."""
    cloth = Cloth()
    BODY, SLEEVE, LINING, COLLAR, SHOULDER, ELBOW, GLOVE, CUFF = range(8)
    letters, thick, small = "pqrstv", shape["thick"], shape["cuff"]
    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((shape["trunk"].x, shape["trunk"].y, min(at.z, shape["trunk"].z))) if at.x < shape["arm_from"] else shape["ball"]

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        near = near + (normal if normal.dot(near - inside(near)) > 0 else -normal) * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by, inside=inside):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # The collar stands up from the base of the neck, and its lining goes back down to the skin.
    for i, ((at, weight), high) in enumerate(zip(shape["neck"], shape["collar"])):
        high = Vector(high)
        cloth.add(f"neck{i}", off_skin(*at, thick), weight)
        cloth.add(f"collar{i}", high, weight)
        cloth.add(f"throat{i}", high - Vector((high.x, high.y - shape["trunk"].y + .010, 0)).normalized() * .009, weight)
        cloth.add(f"deep{i}", off_skin(*at, -.004), weight)
    core = {"neck": Vector((0, shape["trunk"].y, shape["neck"][3][0][2]))}
    for i in range(5):
        quad(f"neck{i} neck{i + 1} collar{i + 1} collar{i}", COLLAR, core["neck"])
        quad(f"collar{i} collar{i + 1} throat{i + 1} throat{i}", COLLAR, (0, 0, 0))
        quad(f"throat{i} throat{i + 1} deep{i + 1} deep{i}", LINING, core["neck"], True)

    for name in "pec0 pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        held = {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]]
        cloth.add(name, shape["own"].get(name) or let_out(name, shape["more"].get(name, thick)), held)

    def ring(name, source, by, towards=None, t=0.0, weight=None):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, and let out."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            cloth.add(name + k, p + (p - middle).normalized() * by, weight or body.weights[body.points[source + k]])

    def sleeve(rows, stuff, inwards=False):
        for high, low in zip(rows, rows[1:]):
            for a, b in zip(letters, letters[1:] + letters[:1]):
                quad(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, (core[high] + core[low]) / 2, inwards)

    ring("arm2", "arm2", thick + .002)
    for name, by in (("arm3", thick + .002), ("arm4", thick), ("arm5", thick)):
        ring(name, name, by)
    ring("end", "arm5", .009, "arm6", .60, body.FORE)
    # Her chest has a finer shape of its own, in place of the polygons between these points.
    bust, bust_lines = shape.get("bust", ({}, ""))
    for name, (at, weight) in bust.items():
        cloth.add(name, at, weight)
    plain = lambda line: not (bust and {"pec0", "pec1", "pec2"} & set(line.split()))
    for line in """
neck0 pec1 pec0
neck0 neck1 pec1
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
""".strip().splitlines():
        if plain(line):
            quad(line, SLEEVE if all(n.startswith("arm") for n in line.split()) else BODY)
    sleeve(["arm2", "arm3", "arm4", "arm5", "end"], SLEEVE)

    # The trunk, down over the top of the pants, where a wide band closes it.
    for name, z, spots, weights in shape["rows"]:
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    last = shape["rows"][-1][0]
    for i in range(7):
        x, y, z = cloth.points[f"{last}{i}"]
        cloth.add(f"under{i}", (x * .90, y * .90, z + .014), cloth.weights[f"{last}{i}"])
    for line in "pec0 pec1 ribs1 ribs0\npec1 pec2 ribs2 ribs1\npec2 arm2p arm2v ribs3 ribs2\narm2v arm2t ribs4 ribs3\narm2t blade2 ribs5 ribs4\nblade2 blade3 ribs6 ribs5".splitlines():
        if plain(line):
            quad(line, BODY, Vector((shape["trunk"].x, shape["trunk"].y, 1.25)))
    for line in bust_lines.strip().splitlines():
        quad(line, BODY, Vector((shape["trunk"].x, shape["trunk"].y, 1.25)))
    names = [row[0] for row in shape["rows"]]
    for high, low in zip(names, names[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", BODY, (0, -.01, cloth.points[low + "0"].z))
    for i in range(6):
        quad(f"{last}{i} {last}{i + 1} under{i + 1} under{i}", LINING, (0, 0, 2))
    cloth.clear(BODY, shape["rows"][1][1], shape["neck"][3][0][2] - .01, shape.get("close", .006), arms=False)

    # Gloves: the whole hand, let out a little, with a gauntlet over the end of the sleeve.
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
                cloth.add("glove_" + called[v], let_out(called[v], (.003 if "_" in called[v] else .006) * small, lambda at: middles[own]), body.weights[v])
        quad(["glove_" + called[v] for v in f], GLOVE, middles[own])
    for name, by, t in (("cuffin", .008, .42), ("cuff0", .024, .36), ("cuff1", .019, .62), ("cuff2", .010, .88)):
        ring(name, "arm5", by * (small if name != "cuffin" else 1), "arm6", t, body.FORE)
    for a, b in zip(letters, letters[1:] + letters[:1]):
        quad(f"cuff0{a} cuff0{b} cuffin{b} cuffin{a}", CUFF, core["cuff2"])
        quad(f"cuff2{a} cuff2{b} glove_arm6{b} glove_arm6{a}", GLOVE, core["cuff2"])
    sleeve(["cuff0", "cuff1", "cuff2"], CUFF)

    # The pads, laid over the leather.
    order = {n: i for i, n in enumerate(cloth.points)}
    leather = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f, of in zip(cloth.polygons, cloth.stuff) if of in (BODY, SLEEVE)])

    def over(at, way, out):
        way = way.normalized()
        hit = leather.ray_cast(at + way * .25, -way)[0]
        return hit + way * out

    ball = (sum((cloth.points["arm1" + k] for k in "qrs"), Vector()) / 3).lerp(core["arm2"], .5)
    polar = lambda high, turn: Vector((math.cos(math.radians(high)) * math.cos(math.radians(turn)), math.cos(math.radians(high)) * math.sin(math.radians(turn)), math.sin(math.radians(high))))
    cloth.plate("shoulder", [[over(ball, polar(high, turn), out if abs(turn) < 40 else .003) for turn in (-52, -30, 0, 30, 52)] for high, out in ((70, .003), (50, .010), (22, .013), (-6, .010), (-22, .003))], {"shoulder": 1}, SHOULDER, lambda at: ball, lip=.012)
    joint, down = core["arm4"], (core["arm5"] - core["arm3"]).normalized()
    back = Vector((.45, -1, 0))
    back = (back - down * back.dot(down)).normalized()
    beside = back.cross(down)
    long = (core["arm3"] - core["arm4"]).length
    cloth.plate("elbow", [[over(joint + down * (t * long), back * math.cos(math.radians(turn)) + beside * math.sin(math.radians(turn)), out if abs(turn) < 40 else .002) for turn in (-58, -30, 0, 30, 58)]
                          for t, out in ((-.50, .002), (-.32, .009), (0, .014), (.32, .009), (.52, .002))], {"elbow": 1}, ELBOW, lambda at: joint + down * (at - joint).dot(down), lip=.010)
    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    cloth.mirror()
    hem, belt, chest, high = shape["rows"][-2][1], shape["rows"][-3][1], shape["band"], shape["neck"][0][0][2]
    bones = [np.array(core[name]) for name in ("arm2", "arm4", "end")]
    wide = shape["rows"][1][2][3][0]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        q, outward = np.stack([side, forward, z], 1), n[:, 0] * np.sign(p[:, 0])
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        line = lambda where, a, b, width=.0045: slashes(q, where, ((a, b),), width)
        # Leather, with a soft light down the front panels and creases at the waist.
        tone = 2 + shade
        tone = np.where(front & (np.abs(side - .55 * wide) < .012) & (z < chest - .040) & (z > belt), 3, tone)
        for a, b in (((.92, .30), (.62, .24)), ((.95, .16), (.60, .20)), ((.90, .04), (.55, .08))):
            tone = np.where(line(front | back, (a[0] * wide, belt + a[1] * (chest - belt)), (b[0] * wide, belt + b[1] * (chest - belt))), 1, tone)
        ribbed = (outward > .55) & (z < chest - .060) & (z > hem)  # Stretch panels down the sides.
        tone = np.where(ribbed, 1 + (np.mod(row, 3) == 0), tone)
        for a, b in (((.80, .86), (.66, .30)), ((.66, .30), (.72, -.35))):  # The seams of the front and the back.
            tone = np.where(line(front | back, (a[0] * wide, belt + a[1] * (chest - belt)), (b[0] * wide, belt + b[1] * (chest - belt)), .0040), 0, tone)
        # A stripe across the chest and the back, that dips in the middle.
        dip = z - chest - .16 * side
        tone = np.where(np.abs(dip) < .029, 11 + np.minimum(shade, 0), tone)
        tone = np.where(np.abs(dip) < .021, 8 + np.minimum(shade, 0), tone)
        # Pockets, closed with zips, then the band at the hem.
        pocket = line(front, (.42 * wide, belt + .10 * (chest - belt)), (.74 * wide, belt + .34 * (chest - belt)), .0045)
        tone = np.where(line(front, (.42 * wide, belt + .10 * (chest - belt) - .009), (.74 * wide, belt + .34 * (chest - belt) - .009)), 0, np.where(pocket, 13 + (np.mod(column, 2) == 0), tone))
        tone = np.where(z < hem, 1 + (np.mod(round_, 3) != 0), tone)
        tone = np.where((z < hem + .004) & (z > hem - .005), 0, tone)
        # The zip up the middle, on a flap.
        flap = front & (side < .021)
        tone = np.where(flap, np.where(side > .013, 0, 3), tone)
        tone = np.where(front & (side < .0065), 13 + (np.mod(row, 2) == 0), tone)
        # Sleeves: a stripe down the outside, and stretch panels inside the elbow.
        reach = [np.linalg.norm(b - a) for a, b in zip(bones, bones[1:])]
        upper, lower = (((q - a) @ (b - a)) / r**2 for a, b, r in zip(bones, bones[1:], reach))
        t = np.where(upper < 1, upper, 1 + lower)
        axis = np.where((upper < 1)[:, None], bones[0] + upper[:, None] * (bones[1] - bones[0]), bones[1] + lower[:, None] * (bones[2] - bones[1]))
        off = q - axis
        off /= np.maximum(np.linalg.norm(off, axis=1), 1e-6)[:, None]
        way = np.array((.94, .34, 0))
        lit = off @ way
        arm = 2 + shade
        arm = np.where((np.abs(t - .93) < .16) & (forward > axis[:, 1]) & (lit < .55), 1 + (np.mod(row, 3) == 0), arm)
        for spot, slant in ((.45, .5), (1.35, -.5), (1.60, .5)):
            arm = np.where(np.abs(t - spot - slant * off[:, 1] * .15) < .022, 1, arm)
        arm = np.where((lit > .74) & (t > -.1), 11 + np.minimum(shade, 0), arm)
        arm = np.where((lit > .86) & (t > -.1), 8 + np.minimum(shade, 0), arm)
        # The collar: a darker roll at the top, and a tab across the zip.
        collar = np.where(n[:, 2] > .6, 4, 2 + np.minimum(shade, 0))
        collar = np.where(front & (side < .0065), 14, collar)
        collar = np.where(front & (side < .026) & (np.abs(z - high - .030) < .010), 3, collar)
        collar = np.where(front & (np.hypot(side - .017, z - high - .030) < .0055), 15, collar)
        shoulder = rider_edges(q, cloth.edges[SHOULDER], 8 + shade)
        elbow = rider_edges(q, cloth.edges[ELBOW], 3 + shade)
        elbow = np.where((elbow >= 2) & (elbow <= 4) & (np.mod(row, 4) == 0), 1, elbow)
        glove = 2 + shade - ((np.mod(row, 7) == 0) & (n[:, 2] < .5) & (outward > -.3))
        knuckles = (outward > .35) & (np.abs(z - body.verts[body.points["palmr"]].z - .012 * small) < .013 * small)
        glove = np.where(knuckles, 11, glove)
        cuff = np.where(off @ way > .62, 8, 3) + np.minimum(shade, 0)
        top = np.abs((q - np.array(core["cuff0"])) @ np.array((core["cuff2"] - core["cuff0"]).normalized()))
        cuff = np.where(top < .007, 4, np.where(np.abs(top - .032 * small) < .006, 0, cuff))
        return dye(RIDER, np.select([stuff == LINING, stuff == SLEEVE, stuff == COLLAR, stuff == SHOULDER, stuff == ELBOW, stuff == GLOVE, stuff == CUFF], [0, arm, collar, shoulder, elbow, glove, cuff], tone))

    return cloth.result(paint)


HIS_RIDER_PANTS = dict(
    thick=(.010, .012), waist=.992, stripe=.032, knee=((.572, .002), (.548, .010), (.514, .015), (.478, .010), (.450, .002)),
    middle=((.10, .172, -.042), (.153, .170, -.046), (.362, .150, -.050), (.460, .142, -.014), (.510, .140, .000), (.556, .136, -.002), (.690, .118, -.002), (.840, .100, 0)),
    sole=((.146, .206), (.186, .220), (.232, .208), (.264, .160), (.252, .060), (.243, -.040), (.222, -.118), (.178, -.134), (.134, -.118), (.112, -.040), (.120, .070), (.128, .160)), centre=(.182, .040),
    tops=(.052, .050, .052, .054, .070, .075, .078, .080, .078, .075, .070, .054), welt=.026, ground=0,
    ankle=((.216, .030), (.224, -.040), (.208, -.092), (.176, -.108), (.146, -.092), (.124, -.040), (.142, .030)), tongue=((.150, .082, .076), (.208, .080, .076)),
    shaft=((.350, .151, -.050, .108, .112), (.330, .152, -.050, .104, .109), (.270, .157, -.049, .088, .097), (.200, .164, -.047, .070, .081), (.145, .169, -.045, .059, .071), (.098, .172, -.040, .062, .078)),
    pad=.040, guard=1, blade=(.034, .073, .55))


def rider_pants(shape=HIS_RIDER_PANTS):
    """Tight leather racing pants with knee pads, in tall riding boots with a plate down the shin."""
    cloth = Cloth()
    PANTS, LINING, KNEE, BOOT, SOLE, SHINS = range(6)
    called = {i: name for name, i in body.points.items()}
    heights = [m[0] for m in shape["middle"]]
    leg = lambda z: Vector((*(float(np.interp(z, heights, [m[k] for m in shape["middle"]])) for k in (1, 2)), z))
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

    # His or her own legs, let out, down into the boots.
    for f in body.faces:
        names, z = [called[v] for v in f], [body.verts[v].z for v in f]
        if max(z) > 1.0 or max(z) < .30 or any(name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for name in names):
            continue
        for v, name in zip(f, names):
            if name not in cloth.points:
                z = body.verts[v].z
                cloth.add(name, let_out(v, -.006 if z < .30 else shape["thick"][z > .90]), body.weights[v])
        cloth.face(names, PANTS, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))
    top = "band0 band1 side0 side1 side2 side3 side4".split()
    for i, name in enumerate(top):
        low, high = body.verts[body.points[name]], body.verts[body.points[f"navel{i}"]]
        at = low.lerp(high, (shape["waist"] - low.z) / (high.z - low.z))
        way = Vector((at.x, at.y + .005, 0)).normalized()
        for title, by, drop in (("waist", .009, 0), ("rim", -.004, .002)):
            spot = at + way * by - Vector((0, 0, drop))
            cloth.add(f"{title}{i}", (0 if at.x == 0 else spot.x, spot.y, spot.z), {"hips": .7, "spine": .3})
    for i in range(6):
        cloth.face(f"{top[i]} {top[i + 1]} waist{i + 1} waist{i}", PANTS, (0, 0, .97))
        cloth.face(f"waist{i} waist{i + 1} rim{i + 1} rim{i}", LINING, (0, 0, .5))

    # The knee pads.
    order = {n: i for i, n in enumerate(cloth.points)}
    leather = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in cloth.polygons])

    def over(z, turn, out):
        """On the leather, by degrees from the front to the outside."""
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        hit = leather.ray_cast(leg(z), way)[0] + way * out
        return Vector((max(hit.x, .002), hit.y, z))

    cloth.plate("knee", [[over(z, turn, out if abs(turn - 6) < 40 else .002) for turn in (-46, -24, 6, 36, 58)] for z, out in shape["knee"]], {"knee": 1}, KNEE, lambda at: leg(at.z), lip=.010)

    # The boots: a thick sole, a foot, a shaft that closes round the shin, and a plate down its front.
    centre, ground = Vector(shape["centre"]), shape["ground"]
    for i, at in enumerate(shape["sole"]):
        inwards = (centre - Vector(at)).normalized()
        for name, z, inset in (("ground", ground + (.008 if i in (4, 5, 9, 10) else 0), .003), ("welt", shape["welt"], 0), ("vamp", shape["welt"] + .001, .006), ("top", shape["tops"][i], .010)):
            x, y = Vector(at) + inwards * inset
            cloth.add(f"{name}{i}", (max(x, .002), y, z), body.FOOT)
    for i, (x, y) in enumerate(shape["ankle"], 4):
        cloth.add(f"ankle{i}", (x, y, .112), body.FOOT)
    for i, at in enumerate(shape["tongue"]):
        cloth.add(f"tongue{i}", at, body.FOOT)
    deep = Vector((centre.x, .030, .035))
    for i in range(12):
        k = (i + 1) % 12
        cloth.face(f"welt{i} welt{k} ground{k} ground{i}", SOLE, deep)
        cloth.face(f"top{i} top{k} vamp{k} vamp{i}", BOOT, deep)
        cloth.face(f"welt{i} welt{k} vamp{k} vamp{i}", SOLE, (centre.x, centre.y, -1))
    cloth.face([f"ground{i}" for i in range(12)], SOLE, deep)
    for line in ("top0 top1 top2 top3 tongue1 tongue0 top11", "top3 top4 tongue1", "top11 tongue0 top10", "tongue0 tongue1 ankle4 ankle10", "top4 ankle4 tongue1", "top10 tongue0 ankle10"):
        cloth.face(line, BOOT, deep)
    for i in range(4, 10):
        cloth.face(f"top{i} top{i + 1} ankle{i + 1} ankle{i}", BOOT, (centre.x, -.030, .060))
    ellipse = lambda z, x, y, wide, long, turn, out=0.0: Vector((max(.002, x + math.sin(math.radians(turn)) * (wide + out)), y + math.cos(math.radians(turn)) * (long + out), z))
    cloth.plate("shaft", [[ellipse(*row, k * 30) for k in range(12)] for row in shape["shaft"]], {"shin": 1}, BOOT, lambda at: leg(at.z), closed=True, lip=.018, rims=(0,))
    cloth.plate("shin", [[ellipse(*row, turn, .003 if r in (0, 4) or abs(turn) > 40 else .010) for turn in (-52, -30, 0, 30, 52)] for r, row in enumerate(shape["shaft"][:5])], {"shin": 1}, SHINS, lambda at: leg(at.z), lip=.008)
    cloth.mirror()
    kneecap = shape["knee"][2][0]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        q, outward = np.stack([side, forward, z], 1), n[:, 0] * np.sign(p[:, 0])
        front, back = n[:, 1] > .35, n[:, 1] < -.35
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))
        x, y = (np.interp(z, heights, [m[k] for m in shape["middle"]]) for k in (1, 2))
        tone = 2 + shade
        # A soft light down the front of the thigh, creases at the hips, and stretch panels above and behind the knee.
        tone = np.where(front & (np.abs(side - x) < .010) & (z > kneecap + .110) & (z < .84), 3, tone)
        wide = body.verts[body.points["side1"]].x
        for a, b in (((.16, .868), (.62, .835)), ((.22, .815), (.58, .795))):
            tone = np.where(slashes(q, front | back, (((a[0] * wide, a[1]), (b[0] * wide, b[1])),), .0045), 1, tone)
        stretch = front & (np.abs(z - kneecap - .086) < .020) | back & (np.abs(z - kneecap) < .050) | back & (np.abs(z - .945) < .022)
        tone = np.where(stretch, 1 + (np.mod(row, 3) == 0), tone)
        tone = np.where(front & (np.abs(z - kneecap - .112) < .004), 0, tone)
        # A stripe down the outside, from the hip into the boots.
        striped, off = (z < .955) & (side > x), np.abs(forward - y)
        tone = np.where(striped & (off < shape["stripe"] + .010), 11 + np.minimum(shade, 0), tone)
        tone = np.where(striped & (off < shape["stripe"]), 8 + np.minimum(shade, 0), tone)
        tone = np.where((column == 0) & (z > .85) & (z < .955), 0, tone)
        belt = z > .960
        tone = np.where(belt, 1 - (np.abs(z - .978) > .013), tone)
        tone = np.where(belt & front & (side < .024) & (np.abs(z - .977) < .014), np.where((side < .015) & (np.abs(z - .977) < .007), 1, 14), tone)
        # The pad: a coloured slider in a dark frame.
        pad = rider_edges(q, cloth.edges[KNEE], 3 + shade)
        slider = np.hypot((side - leg(kneecap).x - .008) / .034, (z - kneecap) / .040)
        pad = np.where(slider < 1.18, 0, pad)
        pad = np.where(slider < 1, 8 + shade, pad)
        pad = np.where((slider < .72) & (np.mod(row, 3) == 0), 7, pad)
        # Boots: straps with steel buckles, a band at the top, and a patch for the gear lever over the toes.
        boot = 2 + shade
        boot = np.where((stuff == BOOT) & (z < .120) & (forward > .5 * max(s[1] for s in shape["sole"])) & (z > shape["welt"]), 3 + shade, boot)
        gap = np.abs(forward - .5 * max(s[1] for s in shape["sole"])) < .005
        boot = np.where(gap & (z < .11), 0, boot)
        for high in (.140, .235):
            boot = np.where(np.abs(z - high) < .015, 0, boot)
            boot = np.where(np.abs(z - high) < .010, 3, boot)
            boot = np.where((np.abs(z - high) < .010) & (outward > .45) & (np.abs(forward - y) < .016), 14 + (row == np.floor(high * DENSITY + .5)), boot)
        boot = np.where(z > shape["shaft"][0][0] - .022, 8, boot)
        boot = np.where((z > shape["shaft"][0][0] - .030) & (z <= shape["shaft"][0][0] - .022), 0, boot)
        boot = np.where((stuff == BOOT) & (n[:, 2] > .95) & (z > .3), 0, boot)
        shins = rider_edges(q, cloth.edges[SHINS], 3 + shade)
        shins = np.where((shins > 0) & (shins < 5) & (np.abs(side - x) < .0065), 11, shins)
        sole = np.where(z < shape["welt"] - .010, np.mod(np.floor(round_ / 2), 2), 1)
        return dye(RIDER, np.select([stuff == LINING, stuff == KNEE, stuff == BOOT, stuff == SOLE, stuff == SHINS], [0, pad, boot, sole, shins], tone))

    return cloth.result(paint)


def bomber_jacket():
    """A nylon bomber jacket, open over the compression shirt: full sleeves and a blouse of cloth over a ribbed hem, with a ribbed
    collar and cuffs, a bright lining, slanted pockets, and a zipped one on the left arm."""
    cloth = Cloth()
    SHIRT, BODY, SLEEVE, RIB, LINING = range(5)
    letters, core = "pqrstv", {}
    # The shirt, as it is, but without the sides and the sleeves, which never show.
    points, polygons, shirt_paint, _, weights = compression_shirt()
    for f in polygons:
        if min(points[v].x for v in f) < .125:
            for v in f:
                if f"shirt{v}" not in cloth.points:
                    cloth.add(f"shirt{v}", points[v], weights[v])
            cloth.polygons.append([f"shirt{v}" for v in f])
            cloth.stuff.append(SHIRT)

    called = {i: name for name, i in body.points.items()}
    skin = [f for f in body.faces if all(called[v].startswith(("arm", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib")) for v in f)]
    surface = BVHTree.FromPolygons(body.verts, skin)
    inside = lambda at: Vector((.06, -.01, min(at.z, 1.40))) if at.x < .19 else Vector((.236, -.022, 1.40))

    def off_skin(x, y, z, by):
        near, normal, *_ = surface.find_nearest((x, y, z))
        near = near + (normal if normal.dot(near - inside(near)) > 0 else -normal) * by
        return Vector((0 if x == 0 else near.x, near.y, near.z))

    def let_out(name, by):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        at = at + around.normalized() * by
        return Vector((0 if body.verts[i].x == 0 else at.x, at.y, at.z))

    # The yoke, from the front edge round to the back.
    chest, held_neck = {"chest": 1}, {"chest": .75, "clavicle": .25}
    neck = (((.046, .088, 1.450), chest), ((.064, .066, 1.470), chest), ((.080, .036, 1.488), held_neck), ((.094, -.008, 1.508), held_neck), ((.068, -.084, 1.500), held_neck), ((0, -.105, 1.486), chest))
    collar = ((.050, .107, 1.482), (.070, .080, 1.496), (.086, .044, 1.516), (.096, -.008, 1.536), (.074, -.090, 1.540), (0, -.118, 1.536))
    for i, (at, weight) in enumerate(neck):
        cloth.add(f"neck{i}", off_skin(*at, .021), weight)
    for name in "pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"arm1r": .018, "arm1s": .016, "clav2": .026, "arm1p": .032, "arm0q": .022, "pec1": .030, "pec2": .032}.get(name, .021)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    cloth.add("pec0", (.064, .182, 1.335), chest)
    share = RIDER_SHARE
    rows = (("ribs", 1.215, .206, .182, -.142, [{"chest": .6, "spine": .4}] * 7), ("belly", 1.095, .206, .180, -.140, [{"spine": .9, "hips": .1}] * 7),
            ("slack", .995, .222, .190, -.172, [{"hips": .72, "spine": .28}] * 7), ("gather", .962, .206, .177, -.160, [share(x) for x in (0, .04, .05, .04, .03, .02, 0)]),
            ("hem", .905, .207, .176, -.166, [share(x) for x in (0, .15, .2, .15, .08, .05, 0)]))
    for name, z, wide, front, back, weights in rows:
        for i, (x, y) in enumerate(((.068, front), (.54 * wide, front * .96), (.87 * wide, front * .62), (wide, -.004), (.90 * wide, back * .66), (.52 * wide, back * .98), (0, back))):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])

    def ring(name, source, by, towards=None, t=0.0, weight=None, sag=0.0):
        """The arm's ring `source`, moved the fraction t to the ring `towards`, let out, and hanging down by `sag` outside."""
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[(towards or source) + k]], t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * by - Vector((0, 0, sag * max(0, way.x))), weight or body.weights[body.points[source + k]])

    for name, *spec in (("arm2", "arm2", .023), ("arm3", "arm3", .028), ("arm4", "arm4", .026), ("arm5", "arm5", .027), ("full", "arm5", .031, "arm6", .48, body.FORE, .006), ("sag", "arm5", .029, "arm6", .70, body.FORE, .010),
                        ("tie", "arm5", .013, "arm6", .76, body.FORE), ("cuff", "arm6", .011, "palm", .04), ("wrist", "arm6", .002, "palm", .02)):
        ring(name, *spec)
    for name, by in (("arm2p", (-.004, .012, -.012)), ("arm2v", (0, 0, -.026)), ("arm3v", (-.008, 0, -.008))):
        cloth.points[name] += Vector(by)  # Room at the armpit.
    shell = """
neck0 pec1 pec0
neck0 neck1 pec1
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
pec0 pec1 ribs1 ribs0
pec1 pec2 ribs2 ribs1
pec2 arm2p arm2v ribs3 ribs2
arm2v arm2t ribs4 ribs3
arm2t blade2 ribs5 ribs4
blade2 blade3 ribs6 ribs5
""".strip().splitlines()
    names = [row[0] for row in rows]
    shell += [f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}" for high, low in zip(names, names[1:]) for i in range(6)]
    middle = lambda f: sum((cloth.points[n] for n in f), Vector()) / len(f)
    centre = lambda f: Vector((0, -.01, middle(f).z)) if middle(f).z < 1.21 else Vector((.06, -.01, 1.25)) if any(n.startswith("ribs") for n in f) else Vector((.06, -.01, 1.33)) if any(n.startswith(("pec", "blade")) for n in f) else inside(middle(f))
    whole, shell = [line.split() for line in shell], []

    def fold(f, core):
        """The triangles that take up the most room, so that bent polygons fold outwards, or the shirt would poke through."""
        if len(f) < 3:
            return 0, []
        options = []
        for k in range(1, len(f) - 1):
            (one, before), (two, after) = fold(f[:k + 1], core), fold(f[k:], core)
            u, v, w = (cloth.points[n] - core for n in (f[0], f[k], f[-1]))
            options.append((one + two + u.cross(v).dot(w), before + after + [[f[0], f[k], f[-1]]]))
        return max(options)

    for f in whole:
        if any(n.startswith(("neck", "clav", "trap", "blade", "pec", "ribs")) for n in f):
            shell += max(fold(way, centre(f)) for way in (f, f[::-1]))[1]
        else:
            shell.append(f)
    for f in shell:
        cloth.face(f, SLEEVE if all(n.startswith("arm") for n in f) else RIB if any(n.startswith("hem") for n in f) else BODY, centre(f))
    cloth.clear(BODY, 1.10, 1.48, .015, arms=False)
    # The lining, and the edges down the front and round the hem.
    for f in shell:
        if any(n.startswith("arm") for n in f):
            continue
        for n in f:
            if n + "_in" not in cloth.points:
                at = cloth.points[n]
                way = Vector((at.x * .6, -.010, at.z)) - at
                cloth.add(n + "_in", at + Vector((0 if at.x == 0 else way.x, way.y, 0)).normalized() * .006, cloth.weights[n])
        cloth.face([n + "_in" for n in f], LINING, centre(f), True)
    front = ["neck0", "pec0"] + [name + "0" for name in names]
    for a, b in zip(front, front[1:]):
        cloth.face([a, b, b + "_in", a + "_in"], RIB if b == "hem0" else BODY, middle([a, b]) + Vector((.2, -.05, 0)))
    for i in range(6):
        cloth.face([f"hem{i}", f"hem{i + 1}", f"hem{i + 1}_in", f"hem{i}_in"], RIB, (0, 0, 2))
    # The collar stands up open.
    for i, ((_, weight), high) in enumerate(zip(neck, collar)):
        high = Vector(high)
        cloth.add(f"collar{i}", high, weight)
        cloth.add(f"throat{i}", high - Vector((high.x, high.y + .020, 0)).normalized() * .010 - Vector((0, 0, .002)), weight)
    for i in range(5):
        cloth.face(f"neck{i} neck{i + 1} collar{i + 1} collar{i}", RIB, (0, -.02, 1.49))
        cloth.face(f"collar{i} collar{i + 1} throat{i + 1} throat{i}", RIB, (0, 0, 0))
        cloth.face(f"throat{i} throat{i + 1} neck{i + 1}_in neck{i}_in", RIB, (0, -.02, 1.49), True)
    cloth.face("neck0 collar0 throat0 neck0_in", RIB, (.2, .02, 1.47))
    sleeves = ["arm2", "arm3", "arm4", "arm5", "full", "sag", "tie", "cuff", "wrist"]
    for high, low in zip(sleeves, sleeves[1:]):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            f = [f"{high}{a}", f"{high}{b}", f"{low}{b}", f"{low}{a}"]
            cloth.face(f, RIB if low in ("cuff", "wrist") else SLEEVE, core["arm5"] if low == "wrist" else (core[high] + core[low]) / 2)
    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edge = [tuple(cloth.points[n]) for n in front]
    cloth.mirror()
    bones = [np.array(core[name]) for name in ("arm2", "arm4", "tie")]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        q, outward = np.stack([side, forward, z], 1), n[:, 0] * np.sign(p[:, 0])
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        tone = 3 + shade
        # The blouse hangs in soft folds, gathered into the hem.
        dark = slashes(q, front, (((.176, 1.290), (.130, 1.225)), ((.184, 1.180), (.140, 1.140)), ((.110, 1.060), (.120, .985)), ((.165, 1.050), (.160, .990))), .0050)
        dark |= slashes(q, back, (((.165, 1.300), (.105, 1.235)), ((.172, 1.180), (.110, 1.130)), ((.045, 1.070), (.052, .985)), ((.120, 1.060), (.128, .985))), .0050)
        light = slashes(q + (0, 0, .010), front | back, (((.176, 1.290), (.130, 1.225)), ((.184, 1.180), (.140, 1.140)), ((.172, 1.180), (.110, 1.130))), .0045)
        gathered = (z < 1.000) & (np.mod(round_, 4) == 0)
        tone = np.where(light, 4, tone)
        tone = np.where(dark | gathered, 2, tone)
        tone = np.where((np.abs(outward) > .6) & (deep == 0) & (z < 1.25), 1, tone)  # The side seam.
        tone = np.where(back & (np.abs(z - 1.392) < .0042), 1, tone)  # And the yoke's.
        # A slanted pocket, with its flap in shade underneath.
        ends = ((.108, 1.120), (.150, 1.030))
        tone = np.where(slashes(q + (.010, 0, .004), front, (ends,), .0060), 1, tone)
        tone = np.where(slashes(q, front, (ends,), .0060), 5, tone)
        # The zip down either edge.
        far = plate_edge(q, list(zip(edge, edge[1:])))
        zipped = lambda tone: np.where(far < .0070, 11 + (np.mod(row, 2) == 0), np.where(far < .0145, 1, tone))
        tone = zipped(tone)

        # Sleeves: wide folds round them, closer together towards the cuff.
        reach = [np.linalg.norm(b - a) for a, b in zip(bones, bones[1:])]
        upper, lower = (((q - a) @ (b - a)) / r**2 for a, b, r in zip(bones, bones[1:], reach))
        t = np.where(upper < 1, upper, 1 + lower)
        axis = np.where((upper < 1)[:, None], bones[0] + upper[:, None] * (bones[1] - bones[0]), bones[1] + lower[:, None] * (bones[2] - bones[1]))
        off = q - axis
        off /= np.maximum(np.linalg.norm(off, axis=1), 1e-6)[:, None]
        arm = 3 + shade
        for spot, slant in ((.30, .6), (.68, -.6), (.92, .5), (1.12, -.5), (1.42, .6), (1.66, -.5), (1.84, .4)):
            bend = t - spot - slant * off[:, 1] * .16
            arm = np.where(np.abs(bend) < .020, 2, np.where((bend < -.020) & (bend > -.052), 4, arm))
        arm = np.where(np.abs(t + .22) < .018, 1, arm)  # Where it is sewn on.
        # The pocket on his left arm, with a zip across it.
        across = off @ np.array((-.34, .94, 0))
        patch = (p[:, 0] < 0) & (off @ np.array((.94, .34, 0)) > .5) & (np.abs(across) < .62) & (t > .22) & (t < .74)
        inner = patch & (np.abs(across) < .50) & (t > .26) & (t < .70)
        arm = np.where(patch, np.where(inner, 3, 1), arm)
        arm = np.where(inner & (np.abs(t - .38 - .10 * across) < .020), 11 + (np.mod(round_, 2) == 0), arm)

        rib = np.where(np.mod(round_, 2) == 0, 8, 6) - (n[:, 2] < -.5)
        rib = np.where((stuff == RIB) & (z < .95) & (side < .2) & front, zipped(rib), rib)
        lining = 10 - (np.mod(row, 8) == 0)
        result = dye(BOMBER, np.select([stuff == SLEEVE, stuff == RIB, stuff == LINING], [arm, rib, lining], tone))
        return np.where((stuff == SHIRT)[:, None], -1, result)  # Painted below, because it needs the soft normals.

    points, polygons, painted, *rest = cloth.result(paint)

    def dressed(p, n, soft, second):
        result = painted(p, n, soft, second)
        return np.where(result < 0, shirt_paint(p, n, soft, second), result)

    return points, polygons, dressed, *rest


# Every length is in metres. The rows go from the front centre round to the back centre.
HIS_HOODIE = dict(
    trunk=(.06, -.010, 1.400), ball=(.236, -.022, 1.400), arm_from=.19, middle=-.006, thick=.018, clear=(.94, 1.50),
    more={"clav2": .024, "arm1p": .030, "arm0q": .018, "arm1q": .022, "arm1r": .020, "arm1s": .018}, own={"pec0": (0, .186, 1.340), "pec1": (.124, .172, 1.330), "pec2": (.192, .120, 1.317)},
    armpit={"arm2p": (0, .008, -.010), "arm2v": (0, 0, -.024)},
    neck=[((0, 0.112, 1.452), {"chest": 1}), ((0.05, 0.103, 1.459), {"chest": 1}), ((0.082, 0.05, 1.506), {"chest": .75, "clavicle": .25}), ((0.102, -0.011, 1.535), {"chest": .75, "clavicle": .25}), ((0.072, -0.099, 1.52), {"chest": .75, "clavicle": .25}), ((0, -0.115, 1.493), {"chest": 1})],
    rows={"ribs": (1.230, ((0, .188), (.113, .181), (.183, .117), (.210, -.004), (.189, -.098), (.111, -.145), (0, -.148)), [{"chest": .7, "spine": .3}] * 7),
          "belly": (1.110, ((0, .184), (.111, .178), (.179, .114), (.206, -.004), (.185, -.096), (.109, -.143), (0, -.146)), [{"spine": .9, "hips": .1}] * 7),
          "belt": (1.010, ((0, .194), (.119, .187), (.191, .120), (.220, -.004), (.198, -.110), (.117, -.163), (0, -.166)), [{"spine": .35, "hips": .65}] * 7),
          "slack": (.938, ((0, .204), (.127, .197), (.205, .126), (.236, -.004), (.212, -.121), (.125, -.180), (0, -.184)), [RIDER_SHARE(x) for x in (0, .06, .08, .07, .05, .03, 0)]),
          "gather": (.918, ((0, .181), (.114, .175), (.184, .112), (.212, -.004), (.191, -.108), (.112, -.161), (0, -.164)), [RIDER_SHARE(x) for x in (0, .10, .13, .11, .07, .04, 0)]),
          "hem": (.872, ((0, .179), (.113, .173), (.183, .111), (.210, -.004), (.189, -.108), (.111, -.161), (0, -.164)), [RIDER_SHARE(x) for x in (0, .18, .23, .18, .11, .06, 0)])},
    sleeves={"arm2": ("arm2", .024), "arm3": ("arm3", .032), "arm4": ("arm4", .040), "arm5": ("arm5", .038), "full": ("arm5", .050, "arm6", .30, body.FORE, .006), "pinch": ("arm5", .032, "arm6", .50, body.FORE), "sag": ("arm5", .048, "arm6", .74, body.FORE, .016),
             "tie": ("arm5", .012, "arm6", .86, body.FORE), "cuff": ("arm6", .010, "palm", .10, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .003, "palm", .04, {"forearm": .8, "hand": .2})},
    hood=((.018, .032, .052, .076, .108, .120), (.012, .024, .036, .044, .044, .040), (.012, .026, .044, .070, .110, .132)),
    cords=((.034, 1.424), (.038, 1.390), (.043, 1.335), (.045, 1.270), (.046, 1.232)), pocket=(.952, 1.095, .088, .142),
    creases=((((.185, 1.270), (.125, 1.215)), ((.195, 1.180), (.138, 1.145)), ((.205, 1.050), (.150, .990)), ((.080, .985), (.088, .925)), ((.178, 1.000), (.184, .925))),
             (((.180, 1.300), (.100, 1.230)), ((.190, 1.180), (.112, 1.130)), ((.070, 1.040), (.080, .930)), ((.166, 1.020), (.174, .930)))),
    folds=((1.290, .5), (1.225, -.5), (1.170, .5), (1.120, -.4), (1.070, .5), (1.030, -.4), (.990, .4)))


def baggy_top(cloth, shape, BODY, SLEEVE, HEM, CUFF, LINING):
    """The loose shirt of the hoodie and the jersey, from the neck to the hem and the wrists, made of these stuffs. Returns the middles of the rings
    of the sleeve. shape: like HIS_HOODIE."""
    chest = {"chest": 1}
    skin = lambda name: body.verts[body.points[name]]
    held = lambda name: body.weights[body.points[name]]
    trunk, middle_y = Vector(shape["trunk"]), shape["middle"]
    inside = lambda at: Vector((trunk.x, trunk.y, min(at.z, trunk.z))) if at.x < shape["arm_from"] else Vector(shape["ball"])

    # The yoke, off her skin, and the loose body under it.
    def let_out(name, by):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        out = at + around.normalized() * by
        return Vector((0 if at.x == 0 else max(out.x, .001), out.y, out.z))

    neck = shape["neck"]
    for i, (at, weight) in enumerate(neck):
        cloth.add(f"neck{i}", at, weight)
        if "shirt" not in shape:
            cloth.add(f"deep{i}", Vector(at).lerp(Vector((0, middle_y, at[2] - .030)), .45), weight)
    for name in "clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = shape["more"].get(name, shape["thick"])
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else held(name))
    for name, at in shape["own"].items():
        cloth.add(name, at, held(name) if name != "pec2" else chest)
    rows = shape["rows"]
    for name, (z, spots, weights) in rows.items():
        for i, (x, y) in enumerate(spots):
            cloth.add(f"{name}{i}", (x, y, z), weights[i])
    for i in range(7):
        x, y, z = cloth.points[f"hem{i}"]
        cloth.add(f"under{i}", (x * .92, y * .92, z + .014), cloth.weights[f"hem{i}"])
    shell = """
neck0 pec1 pec0
neck0 neck1 pec1
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
pec0 pec1 ribs1 ribs0
pec1 pec2 ribs2 ribs1
pec2 arm2p arm2v ribs3 ribs2
arm2v arm2t ribs4 ribs3
arm2t blade2 ribs5 ribs4
blade2 blade3 ribs6 ribs5
""".strip().splitlines()

    # The sleeves: wide from the armpit down, sagging over ribbed cuffs that cover the start of her hands.
    letters, core = "pqrstv", {}

    def ring(name, source, by, towards=None, t=0.0, weight=None, sag=0.0):
        at = {k: skin(source + k).lerp(skin((towards or source) + k), t) for k in letters}
        core[name] = middle = sum(at.values(), Vector()) / 6
        for k, p in at.items():
            way = (p - middle).normalized()
            cloth.add(name + k, p + way * (by * (1 if by < .016 else .78 + .34 * way.x)) - Vector((0, 0, sag * max(0, way.x))), weight or held(source + k))

    rings = shape["sleeves"]
    for name, spec in rings.items():
        ring(name, *spec)
    for name, by in shape["armpit"].items():
        cloth.points[name] += Vector(by)  # Room at the armpit.

    middle = lambda f: sum((cloth.points[n] for n in f), Vector()) / len(f)
    centre = lambda f: Vector((trunk.x * .5, trunk.y * .7, trunk.z - .05)) if any(n.startswith("ribs") for n in f) else Vector((trunk.x, trunk.y, trunk.z - .03)) if any(n.startswith(("pec", "blade")) for n in f) else inside(middle(f))

    def fold(f, core):
        """The triangles that take up the most room, so that bent polygons fold outwards."""
        if len(f) < 3:
            return 0, []
        options = []
        for k in range(1, len(f) - 1):
            (one, before), (two, after) = fold(f[:k + 1], core), fold(f[k:], core)
            u, v, w = (cloth.points[n] - core for n in (f[0], f[k], f[-1]))
            options.append((one + two + u.cross(v).dot(w), before + after + [[f[0], f[k], f[-1]]]))
        return max(options)

    for f in [line.split() for line in shell]:
        for three in max(fold(way, centre(f)) for way in (f, f[::-1]))[1]:
            cloth.face(three, SLEEVE if all(n.startswith("arm") for n in f) else BODY, centre(f))
    names = list(rows)
    for high, low in zip(names, names[1:]):
        for i in range(6):
            cloth.face(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", HEM if low == "hem" else BODY, (0, -.010, rows[low][0]))
    for i in range(6):
        cloth.face(f"hem{i} hem{i + 1} under{i + 1} under{i}", LINING, (0, 0, 2))
    names = list(rings)
    for high, low in zip(names, names[1:]):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", {"cuff": CUFF, "wrist": LINING}.get(low, SLEEVE), (core[high] + core[low]) / 2, low == "wrist")
    cloth.clear(BODY, *shape["clear"], .012, arms=False)
    for i in range(0 if "shirt" in shape else 5):
        cloth.face(f"neck{i} neck{i + 1} deep{i + 1} deep{i}", LINING, (0, middle_y, neck[2][0][2] - .010), True)
    return core


def oversized_hoodie(shape=HIS_HOODIE, band=False):
    """A baggy sweatshirt with its hood down: loose cloth that bunches up over a ribbed hem and cuffs.
    shape: everything that depends on the body, as in HIS_HOODIE above, and HER_HOODIE in build_cosmetics_female.py.
    band: whether it is in the colours of a band, BAND, with its print."""
    cloth = Cloth()
    BODY, SLEEVE, RIB, HOOD, LINING, CORD = range(6)
    core, chest = baggy_top(cloth, shape, BODY, SLEEVE, RIB, RIB, LINING), {"chest": 1}
    neck, rows, middle_y = shape["neck"], shape["rows"], shape["middle"]

    # The hood, lying on the back.
    out, lift, drop = shape["hood"]
    lying = ["inner", "stand", "roll", "bag", "bottom", "beneath"]
    for i, (at, own) in enumerate(neck):
        at = Vector(at)
        way = Vector((at.x, at.y - middle_y, 0)).normalized()
        for name, by, z in (("inner", -.006, .004), ("stand", out[i] * .30, lift[i]), ("roll", out[i] * .90, lift[i] * .72), ("bag", out[i] * 1.15, -drop[i] * .45), ("bottom", out[i] * .70, -drop[i]), ("beneath", .000, -drop[i] * .75)):
            spot = at + way * by + Vector((0, 0, z))
            cloth.add(f"{name}{i}", (0 if at.x == 0 else spot.x, spot.y, spot.z), own)
    for i in range(5):
        core_ = sum((cloth.points[f"{name}{k}"] for name in lying for k in (i, i + 1)), Vector()) / 12
        for a, b in zip(lying, lying[1:]):
            cloth.face(f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}", LINING if a == "inner" else HOOD, core_)

    # Its cords.
    order = {n: i for i, n in enumerate(cloth.points)}
    surface = BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f, of in zip(cloth.polygons, cloth.stuff) if of == BODY])
    path = []
    for x, z in shape["cords"]:
        hit = surface.ray_cast(Vector((x, .4, z)), Vector((0, -1, 0)))[0]
        path.append(hit + Vector((0, .006, 0)))
    for i, at in enumerate(path):
        for end, by in (("a", -.0045), ("b", .0045)):
            cloth.add(f"cord{i}{end}", at + Vector((by * (1.6 if i == 4 else 1), 0, 0)), chest if at.z > rows["ribs"][0] + .01 else {"chest": .85, "spine": .15})
            cloth.add(f"cord{i}{end}_in", at + Vector((by, -.007, 0)), cloth.weights[f"cord{i}{end}"])
    for i in range(4):
        core_ = sum((cloth.points[f"cord{k}{end}{side}"] for k in (i, i + 1) for end in "ab" for side in ("", "_in")), Vector()) / 8
        cloth.face(f"cord{i}a cord{i}b cord{i + 1}b cord{i + 1}a", CORD, core_)
        for end in "ab":
            cloth.face(f"cord{i}{end} cord{i}{end}_in cord{i + 1}{end}_in cord{i + 1}{end}", CORD, core_)
    cloth.mirror()
    line = lambda name: [(cloth.points[f"{name}{i}"], cloth.points[f"{name}{i + 1}"]) for i in range(5)]
    seam, rim, fullest = line("neck"), line("stand"), line("bag")
    tie = core["tie"]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        slack = rows["slack"][0]
        column, deep, rows_ = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        q = np.stack([side, forward, z], 1)
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.30, -1, 0))
        crease = lambda where, *lines, width=.0048: slashes(q, where, lines, width)
        tone = 3 + shade
        # Heavy folds from the armpits, and down to the hem.
        dark = crease(front, *shape["creases"][0]) | crease(back, *shape["creases"][1])
        light = slashes(q + (0, 0, .010), front | back, [line for own in shape["creases"] for line in own if line[0][0] > line[1][0] * 1.2], .0048)
        tone = np.where(light, 4, tone)
        tone = np.where(dark, 2, tone)
        tone = np.where((z < slack) & (np.mod(round_, 4) == 0), 2, tone)  # Gathered into the hem.
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == 0) & (z < rows["ribs"][0] + .02), 2, tone)
        tone = np.where(~front & (z > neck[2][0][2]) & (plate_edge(q, seam) < .008), 1, tone)  # Where the hood is sewn on.
        # One big pocket across the front, open at both slanted sides.
        low, high, near, far = shape["pocket"]
        edge = np.interp(z, (low + .020, low + (high - low) * .70), (far, near))
        pocket = front & (z > low) & (z < high) & (side < edge)
        rimmed = pocket & ((side > edge - .0085) | (z > high - .0085) | (z < low + .0085))
        tone = np.where(pocket, np.where(rimmed, 2, 4 - (n[:, 2] < -.3)), tone)
        tone = np.where(front & (side >= edge) & (side < edge + .008) & (z > low + .015) & (z < low + (high - low) * .72), 1, tone)
        # Sleeves: folds all the way down, closer together towards the cuff.
        arm = 3 + shade
        for high, slant in shape["folds"]:
            bend = z - high - slant * (side - core["arm4"].x) - .3 * (forward - core["arm4"].y)
            arm = np.where(np.abs(bend) < .0045, 2, np.where((bend > .0045) & (bend < .0125), 4, arm))
        arm = np.where(z < tie.z + .014, 1, arm)
        # The hood: a seam down the middle, a stitched rim, and a fold under its fullest part.
        cap = 3 + shade
        cap = np.where((np.abs(plate_edge(q, fullest) - .016) < .0045) & (n[:, 2] < .3), 2, cap)
        cap = np.where((side < .0050) & back, 1, cap)
        far = plate_edge(q, rim)
        cap = np.where((far > .014) & (far < .021), 1, np.where(far <= .014, 4, cap))
        rib = np.where(np.mod(round_, 2) == 0, 4, 2)
        rib = np.where((stuff == RIB) & (z > rows["ribs"][0]), 4, rib)
        lining = 6 + (np.mod(rows_ + round_, 5) != 0)
        cord = np.where(z < shape["cords"][-1][1] + .015, 9, 8)
        tones = np.select([stuff == SLEEVE, stuff == RIB, stuff == HOOD, stuff == LINING, stuff == CORD], [arm, rib, cap, lining, cord], tone)
        if band:
            return print_hoodie(p, tones, (n[:, 1] > 0) & (stuff == BODY), (n[:, 1] < 0) & (stuff == BODY), *shape["prints"])
        return dye(OVERSIZED, tones)

    return cloth.result(paint)


def print_hoodie(p, tones, front, back, top, back_top):
    """Paints a hoodie in the colours of a band, BAND: its print on the chest, and another picture on the back.
    tones: as in OVERSIZED. top, back_top: the rows that the prints start at."""
    across, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 0], p[:, 2]))
    cloth, ink, spot, picture = BANDS[BAND]
    shades = [np.array(rgb(cloth)) * by for by in (.42, .60, .80, 1, 1.12, 1.24)] + [np.array(rgb(spot)) * by for by in (.55, .72, 1)] + [np.array(rgb(ink))]
    result = np.clip(np.array(shades), 0, 255)[tones.astype(int)]
    for where, drawn, start, way in ((front, picture, top, -1), (back, BACKS[BAND], back_top, 1)):
        marks = np.where(where, stamp(drawn, start - row, len(drawn.split()[0]) // 2 + way * across), ".")
        for mark, code in (("#", ink), ("o", spot)):
            result = np.where((marks == mark)[:, None], np.array(rgb(code)) * np.where(tones < 3, .86, 1)[:, None], result)
    return result


HIS_BAND_HOODIE = HIS_HOODIE | dict(
    pocket=(.952, 1.050, .088, .142), cords=((.034, 1.424), (.040, 1.405), (.045, 1.390), (.048, 1.377), (.049, 1.364)), prints=(172, 168))


def band_hoodie(shape=HIS_BAND_HOODIE):
    """The baggy sweatshirt as a band sells it: its print on the chest, another picture on the back, and a hood lined in its second colour."""
    return oversized_hoodie(shape, True)


def team_tones():
    """The colours of the TEAM: the jersey's (0-4), the second (5-8), the light one (9-11), the dark one (12-15), one more (16-18), steel (19-21),
    clear tape (22), and the plain five that a logo is made of (23-27)."""
    def shades(code, *by):
        return ["%02x%02x%02x" % tuple(int(min(255, v * k)) for v in rgb(code)) for k in by]

    main, second, light, dark, more = HOCKEY_TEAMS[TEAM]
    return (shades(main, .45, .64, .83, 1, 1.14) + shades(second, .62, .82, 1, 1.18) + shades(light, .66, .84, 1) + shades(dark, 1, 1.5, 2.0, 2.6)
            + shades(more, .6, .82, 1) + ["3d3f44", "797c80", "b3b5b4"] + ["8b8c8a"] + [main, second, light, dark, more][:5])


HIS_JERSEY = HIS_HOODIE | dict(
    thick=.020, more={"clav2": .028, "arm1p": .034, "arm0q": .026, "arm1q": .032, "arm1r": .034, "arm1s": .030, "arm0r": .028, "arm0s": .024, "trap0": .022},
    rows={"ribs": (1.230, ((0, .190), (.115, .183), (.187, .120), (.214, -.004), (.193, -.102), (.113, -.150), (0, -.153)), [{"chest": .7, "spine": .3}] * 7),
          "belly": (1.110, ((0, .190), (.117, .184), (.189, .120), (.218, -.004), (.196, -.104), (.115, -.153), (0, -.156)), [{"spine": .9, "hips": .1}] * 7),
          "belt": (1.000, ((0, .197), (.122, .190), (.197, .124), (.229, -.004), (.205, -.114), (.121, -.167), (0, -.170)), [{"spine": .35, "hips": .65}] * 7),
          "slack": (.920, ((0, .204), (.128, .197), (.207, .128), (.243, -.004), (.218, -.123), (.128, -.180), (0, -.183)), [RIDER_SHARE(x) for x in (0, .08, .11, .10, .07, .04, 0)]),
          "hem": (.838, ((0, .211), (.134, .205), (.219, .134), (.263, -.004), (.234, -.132), (.136, -.192), (0, -.194)), [RIDER_SHARE(x) for x in (0, .24, .30, .25, .17, .10, 0)])},
    sleeves={"arm2": ("arm2", .028), "arm3": ("arm3", .034), "arm4": ("arm4", .040), "arm5": ("arm5", .036), "mid": ("arm5", .038, "arm6", .40, body.FORE), "end": ("arm5", .036, "arm6", .84, body.FORE), "wrist": ("arm5", .016, "arm6", .80, body.FORE)},
    yoke=(1.385, .35), number=(1.262, 13, 22), logo=1.270)


def hockey_jersey(shape=HIS_JERSEY):
    """A loose hockey jersey over shoulder pads, with the logo of the TEAM in front and 00 on the back. The name above that is added in the game.
    shape: like HIS_HOODIE, and where the yoke, the number's top and size, and the logo's top go."""
    cloth = Cloth()
    BODY, SLEEVE, LINING = range(3)
    core = baggy_top(cloth, shape, BODY, SLEEVE, BODY, SLEEVE, LINING)
    neck, rows = shape["neck"], shape["rows"]
    cloth.mirror()
    line = lambda name: [(cloth.points[f"{name}{i}"], cloth.points[f"{name}{i + 1}"]) for i in range(5)]
    seam, joint, end = line("neck"), np.array(core["arm3"]), np.array(core["end"])
    long = np.linalg.norm(end - joint)
    hem, tie = rows["hem"][0], neck[0][0][2]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        across = np.floor(p[:, 0] * DENSITY + .5).astype(int)
        q, sleeve = np.stack([side, forward, z], 1), stuff == SLEEVE
        front, back = (n[:, 1] > .3) & ~sleeve, (n[:, 1] < -.3) & ~sleeve
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.30, -1, 0))
        # Long folds from the armpits, and round the arms.
        dark = slashes(q, front, shape["creases"][0], .0045) | slashes(q, back, shape["creases"][1], .0045)
        for high, slant in shape["folds"][::2]:
            dark |= sleeve & (np.abs(z - high - slant * (side - core["arm4"].x) - .3 * (forward - core["arm4"].y)) < .0042)
        shade = np.where(dark, -1, shade)
        tone = 3 + shade
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == 0) & ~sleeve & (z < rows["ribs"][0] + .02), 1, tone)  # The side seam.
        # The yoke over the shoulders, with a light edge.
        level, slope = shape["yoke"]
        over = z - level - slope * np.maximum(side - core["arm2"].x * .55, 0)
        over = np.where(sleeve, z - level - slope * core["arm2"].x * .45, over)
        tone = np.where(over > -.018, 10 + np.minimum(shade, 0) + (shade > 0), tone)
        tone = np.where(over > -.002, 7 + shade, tone)
        # Three stripes round the arms and over the hem.
        along = (q - joint) @ (end - joint) / long**2
        for away, on in (((along - .56) * long, sleeve), (z - hem - .060, ~sleeve)):
            tone = np.where(on & (np.abs(away) < .034), 10 + np.minimum(shade, 0) + (shade > 0), tone)
            tone = np.where(on & (np.abs(away) < .021), 7 + shade, tone)
        tone = np.where(~sleeve & (z < hem + .009) | sleeve & (along > .975), 1, tone)
        # The collar, and its lace.
        collar = plate_edge(q, seam)
        tone = np.where(~sleeve & (collar < .024), 10, tone)
        tone = np.where(~sleeve & (collar < .016), 6 + (shade > 0), tone)
        laced = front & (z < tie + .002) & (z > tie - .050) & (side < .020)
        tone = np.where(laced & (side < .0045), 12, tone)
        tone = np.where(laced & (np.abs(side - .012) < .0045) & (np.mod(row, 3) == 0), 12, tone)
        tone = np.where(laced & (side < .0125) & (np.mod(row, 3) == 1), 11, tone)
        # The logo in front, and the number on the back with an edge round it.
        top, picture = int(shape["logo"] * DENSITY), hockey_logo(TEAM)  # Again for each team.
        r, c = top - row, picture.shape[1] // 2 - across
        on = front & (r >= 0) & (r < picture.shape[0]) & (c >= 0) & (c < picture.shape[1])
        marks = np.where(on, picture[np.clip(r, 0, picture.shape[0] - 1), np.clip(c, 0, picture.shape[1] - 1)], 0)
        tone = np.where(marks > 0, 22 + marks, tone)
        high, wide, tall = shape["number"]
        x, y = column - 2, int(high * DENSITY) - row  # Two zeros, so both sides are alike.
        out = np.maximum(np.maximum(-x, x - wide + 1), np.maximum(-y, y - tall + 1))
        inner = np.minimum(np.minimum(x, wide - 1 - x), np.minimum(y, tall - 1 - y))
        corner = np.minimum(x, wide - 1 - x) + np.minimum(y, tall - 1 - y)
        ring = back & (out <= 0) & (corner >= 2)
        stroke = wide // 4
        tone = np.where(ring & (inner < stroke + 1) | back & ((out == 1) & (corner >= 1) | (out <= 0) & (corner == 1)), 12, tone)
        tone = np.where(ring & (inner < stroke), 10 + (shade >= 0), tone)
        return dye(team_tones(), np.where(stuff == LINING, 0, tone))

    return cloth.result(paint)


def hockey_pants(shape=HIS_RIDER_PANTS):
    """Padded hockey pants, striped socks over shin guards, and roller blades. For looks: the feet stay where they are, the boots stand higher.
    shape: like HIS_RIDER_PANTS. blade: the wheels' size and how far apart they are, and where the third of the four is from the middle of the foot."""
    cloth = Cloth()
    SHORTS, LINING, SOCK, BOOT, SOLE, CUFF, FRAME, WHEEL = range(8)
    called = {i: name for name, i in body.points.items()}
    heights = [m[0] for m in shape["middle"]]
    leg = lambda z: Vector((*(float(np.interp(z, heights, [m[k] for m in shape["middle"]])) for k in (1, 2)), z))
    inside = lambda at: leg(at.z) if at.z < .82 else Vector((at.x * .45, -.004, at.z))
    skin = lambda name: body.verts[body.points[name]]
    size, apart, first = shape["blade"]
    ground = shape["ground"]
    lift = ground + size * 2 + .004
    pad = shape["pad"]

    # The pants: her or his own hips and thighs, let out more and more.
    def let_out(at, by, faces):
        around = Vector()
        for f in faces:
            q = [body.verts[v] for v in f]
            normal, middle = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized(), sum(q, Vector()) / len(q)
            around += normal if normal.dot(middle - inside(middle)) > 0 else -normal
        out = at + around.normalized() * by
        return Vector((0 if at.x == 0 else max(out.x, .002), out.y, out.z))

    for f in body.faces:
        names, z = [called[v] for v in f], [body.verts[v].z for v in f]
        if max(z) > 1.0 or min(z) < .66 or any(name.startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for name in names):
            continue
        for v, name in zip(f, names):
            if name not in cloth.points:
                at = body.verts[v]
                cloth.add(name, let_out(at, float(np.interp(at.z, (.80, .90, .97), (pad, pad * .62, .010))), [own for own in body.faces if v in own]), body.weights[v])
        cloth.face(names, SHORTS, inside(sum((body.verts[v] for v in f), Vector()) / len(f)))
    top = "band0 band1 side0 side1 side2 side3 side4".split()
    for i, name in enumerate(top):
        low, high = skin(name), skin(f"navel{i}")
        at = low.lerp(high, (shape["waist"] - low.z) / (high.z - low.z))
        way = Vector((at.x, at.y + .005, 0)).normalized()
        for title, by, drop in (("waist", .009, 0), ("rim", -.004, .002)):
            spot = at + way * by - Vector((0, 0, drop))
            cloth.add(f"{title}{i}", (0 if at.x == 0 else spot.x, spot.y, spot.z), {"hips": .7, "spine": .3})
    for i in range(6):
        cloth.face(f"{top[i]} {top[i + 1]} waist{i + 1} waist{i}", SHORTS, (0, 0, .97))
        cloth.face(f"waist{i} waist{i + 1} rim{i + 1} rim{i}", LINING, (0, 0, .5))
    letters = "abcdefg"
    for title, t, by, up in (("end", .70, pad + .004, 0), ("in", .70, pad * .45, .012), ("up", .30, pad * .30, .0)):
        for k in letters:
            at = skin("mid" + k).lerp(skin("cap" + k), t)
            way = at - leg(at.z)
            way = Vector((way.x, way.y, 0)).normalized()
            spot = at + way * by
            cloth.add(title + k, (max(spot.x, .002), spot.y, at.z + up), {"thigh": 1})
    for high, low, stuff in (("mid", "end", SHORTS), ("end", "in", LINING), ("in", "up", LINING)):
        for a, b in zip(letters, letters[1:] + letters[:1]):
            at = skin("mid" + a).lerp(skin("cap" + a), .5)
            cloth.face(f"{high}{a} {high}{b} {low}{b} {low}{a}", stuff, leg(at.z) + (Vector((0, 0, .3)) if high == "end" else Vector()), high == "in")

    # The socks, over a guard with a cap for the knee.
    bare = BVHTree.FromPolygons(body.verts, [f for f in body.faces if all(body.verts[v].z < .87 and not called[v].startswith(("arm", "palm", "index", "middle", "ring", "little", "thumb")) for v in f)])

    def round_leg(z, turn, out, middle=None):
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        middle = middle or leg(z)
        hit = bare.ray_cast(middle, way)[0] or middle + way * .04
        spot = hit + way * out
        return Vector((max(spot.x, .003), spot.y, z))

    ahead = lambda turn: max(0, math.cos(math.radians(turn)))
    k = shape["guard"]
    guard = [(z, back * k, more * k, held) for z, back, more, held in (
        (.640, .010, .000, {"thigh": 1}), (.575, .012, .010, {"thigh": 1}), (.548, .013, .026, {"thigh": .6, "knee": .4}), (.512, .014, .032, {"knee": 1}), (.474, .013, .026, {"knee": .4, "shin": .6}),
        (.452, .013, .015, {"shin": 1}), (.400, .014, .022, {"shin": 1}), (.320, .015, .022, {"shin": 1}), (.250, .014, .016, {"shin": 1}), (.180, .008, .006, {"shin": 1}))]
    cloth.plate("sock", [[round_leg(z, turn, out + more * ahead(turn)) for turn in range(0, 360, 30)] for z, out, more, _ in guard], {"shin": 1}, SOCK, lambda at: leg(at.z), closed=True, rims=())
    for r, (*_, held) in enumerate(guard):
        for c in range(12):
            cloth.weights[f"sock{r}_{c}"] = body.on_side(held, "_r")

    # The boots, on a sole that stands on the frames. The cuff closes round the shin.
    centre, foot = Vector(shape["centre"]), body.FOOT
    for i, at in enumerate(shape["sole"]):
        at = centre + (Vector(at) - centre) * .93
        inwards = (centre - at).normalized()
        for name, z, inset in (("ground", lift, .010), ("welt", lift + .014, 0), ("vamp", lift + .015, .004), ("top", lift + .012 + shape["tops"][i] * .80, .010)):
            x, y = at + inwards * inset
            cloth.add(f"{name}{i}", (max(x, .002), y, z), foot)
    high = lift + .012
    for i, (x, y) in enumerate(shape["ankle"], 4):
        cloth.add(f"ankle{i}", (x, y, .100 + high), foot)
    for i, (x, y, z) in enumerate(shape["tongue"]):
        cloth.add(f"tongue{i}", (x, y - .006, z * .86 + high), foot)
    deep = Vector((centre.x, .030, high + .030))
    for i in range(12):
        b = (i + 1) % 12
        cloth.face(f"welt{i} welt{b} ground{b} ground{i}", SOLE, deep)
        cloth.face(f"top{i} top{b} vamp{b} vamp{i}", BOOT, deep)
        cloth.face(f"welt{i} welt{b} vamp{b} vamp{i}", SOLE, (centre.x, centre.y, -1))
    cloth.face([f"ground{i}" for i in range(12)], SOLE, deep)
    for line in ("top0 top1 top2 top3 tongue1 tongue0 top11", "top3 top4 tongue1", "top11 tongue0 top10", "tongue0 tongue1 ankle4 ankle10", "top4 ankle4 tongue1", "top10 tongue0 ankle10"):
        cloth.face(line, BOOT, deep)
    for i in range(4, 10):
        cloth.face(f"top{i} top{i + 1} ankle{i + 1} ankle{i}", BOOT, (centre.x, -.030, high + .050))
    cuff = []
    for z, out in ((.325, .024), (.318, .031), (.262, .029), (.205, .024), (high + .078, .019)):
        cuff.append([round_leg(z, turn, (out + (.010 if z > .2 else .014) * ahead(turn)) * (.55 + .45 * k)) for turn in range(0, 360, 30)])
    cloth.plate("cuff", cuff, {"shin": 1}, CUFF, lambda at: leg(at.z), closed=True, lip=.014)

    # The frame, a brake at the heel, and four wheels.
    def block(title, ends, stuff):
        """Between two outlines, each four corners round: its lower and its upper one."""
        for level, corners in zip("lh", ends):
            for i, at in enumerate(corners):
                cloth.add(f"{title}{level}{i}", at, foot)
        middle = sum((Vector(at) for corners in ends for at in corners), Vector()) / 8
        for level in "lh":
            cloth.face([f"{title}{level}{i}" for i in range(4)], stuff, middle)
        for i in range(4):
            cloth.face(f"{title}l{i} {title}l{(i + 1) % 4} {title}h{(i + 1) % 4} {title}h{i}", stuff, middle)

    x = centre.x
    spots = [centre.y + (i - 2 + first) * apart for i in range(4)]
    flat = lambda wide, back, front, z: [(max(x - wide, .001), back, z), (x + wide, back, z), (x + wide, front, z), (max(x - wide, .001), front, z)]
    thin = size * .42
    block("frame", (flat(thin + .005, spots[0] - .010, spots[3] + .010, ground + size * .80), flat(thin + .009, spots[0] - size, spots[3] + size * .6, lift + .002)), FRAME)
    block("brake", (flat(thin, spots[0] - size * 2.0, spots[0] - size * 1.15, ground + .010), flat(thin, spots[0] - size * 1.7, spots[0] - size * .7, lift + .002)), SOLE)
    for w, y in enumerate(spots):
        for r, (radius, wide) in enumerate(((size * .30, thin + .006), (size * .82, thin), (size, thin * .45))):
            for i in range(8):
                a = math.radians(i * 45 + 22.5)
                for s, title in ((-1, "l"), (1, "r")):
                    cloth.add(f"wheel{w}{title}{r}_{i}", (max(x + s * wide, .001), y + math.cos(a) * radius, ground + size + math.sin(a) * radius), foot)
        hub = Vector((x, y, ground + size))
        for i in range(8):
            b = (i + 1) % 8
            for title in "lr":
                for r in range(2):
                    cloth.face([f"wheel{w}{title}{r}_{i}", f"wheel{w}{title}{r}_{b}", f"wheel{w}{title}{r + 1}_{b}", f"wheel{w}{title}{r + 1}_{i}"], WHEEL, hub)
            cloth.face([f"wheel{w}l2_{i}", f"wheel{w}l2_{b}", f"wheel{w}r2_{b}", f"wheel{w}r2_{i}"], WHEEL, hub)
        for title in "lr":
            cloth.face([f"wheel{w}{title}0_{i}" for i in range(8)], WHEEL, hub)
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))
        outward = n[:, 0] * np.sign(p[:, 0])
        middle = np.interp(z, heights, [m[1] for m in shape["middle"]])
        middle_y = np.interp(z, heights, [m[2] for m in shape["middle"]])
        turn = np.degrees(np.arctan2(side - middle, forward - middle_y))
        # Dark pants, with the seams of the pads, and a stripe down the side.
        shorts = 14 + np.where(shade < 0, -1, 0) + (shade > 0)
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        for level, slant in ((.835, .25), (.735, -.12)):
            shorts = np.where((front | back) & (np.abs(z - level - slant * (side - .05)) < .0042), 12, shorts)
        shorts = np.where((side < .0045) & (front | back) & (z > .84), 12, shorts)
        beside = np.abs(forward - np.interp(z, (.60, .96), (middle_y.min() * 0 - .010, -.006)))
        out = (outward > .45) & (z < shape["waist"] - .034)
        shorts = np.where(out & (beside < .030 * k), 10 + np.minimum(shade, 0) + (shade > 0), shorts)
        shorts = np.where(out & (beside < .018 * k), 3 + shade, shorts)
        shorts = np.where(z > shape["waist"] - .030, np.where(front & (side < .010) & (np.mod(row, 2) == 0), 11, 13), shorts)
        shorts = np.where((z < .612) & (z > .606), 12, shorts)
        # The socks: broad stripes, and tape to hold the guards.
        sock = 3 + shade
        sock = np.where((np.mod(column + deep, 3) == 0) & (np.mod(row, 2) == 0) & (np.abs(n[:, 2]) < .5), sock - 1, sock)  # Knitted.
        for level, half, color in ((.405, .034, 10), (.405, .021, 7), (.345, .009, 10)):
            sock = np.where(np.abs(z - level) < half, color + np.minimum(shade, 0) + ((shade > 0) & (color == 7)), sock)
        rim = np.abs(np.hypot((z - .512) / 1.25, (side - middle) * 1.0) - .042 * (.5 + .5 * k))
        sock = np.where((np.cos(np.radians(turn)) > .55) & (rim < .0042) & (z > .46), 1, sock)
        sock = np.where(np.abs(z - .455) < .0065, np.where(np.mod(column + row, 5) == 0, 21, 22), sock)
        # The boots: dark, with a toe cap, laces, and the team's colours on the cuff.
        boot = 13 + shade
        toe = forward > centre.y + (shape["sole"][1][1] - centre.y) * .66
        boot = np.where(toe, 7 + shade, boot)
        boot = np.where(np.abs(forward - centre.y - (shape["sole"][1][1] - centre.y) * .66) < .0045, 11, boot)
        laced = (n[:, 2] > .25) & (np.abs(side - centre.x) < .020) & ~toe
        boot = np.where(laced, np.where(np.mod(deep, 3) == 0, 11, 12), boot)
        boot = np.where(~laced & ~toe & (np.abs(z - high - .030 - .25 * (forward + .05)) < .0055), 3, boot)
        cuffs = np.where(z > .312, 12, 7 + shade)
        cuffs = np.where((np.abs(z - .300) < .0045), 11, cuffs)
        strap = np.abs(z - .250) < .012
        cuffs = np.where(strap, 13 + (n[:, 2] > .5), cuffs)
        cuffs = np.where(strap & (np.abs(turn - 38) < 14), np.where(np.abs(z - .250) < .007, 21, 19), cuffs)
        sole = 12 + (n[:, 2] > .5)
        frame = 20 + (n[:, 2] > .3) - (n[:, 2] < -.3)
        frame = np.where((np.mod(deep, 7) < 3) & (np.abs(z - lift + .008) < .005) & (np.abs(n[:, 0]) > .5), 12, frame)
        far = np.min([np.hypot(forward - y, z - ground - size) for y in spots], 0)
        wheel = np.where(far > size * .80, 11, np.where(far > size * .34, 17 + (z > ground + size), np.where(far > size * .16, 12, 21)))
        wheel = np.where(np.abs(n[:, 0]) < .5, 10, wheel)
        return dye(team_tones(), np.select([stuff == LINING, stuff == SOCK, stuff == BOOT, stuff == SOLE, stuff == CUFF, stuff == FRAME, stuff == WHEEL], [12, sock, boot, sole, cuffs, frame, wheel], shorts))

    return cloth.result(paint)


def hockey_helmet():
    """A hockey helmet: two shells that overlap at the sides, with vents and half a visor, in the colours of the TEAM.
    As roomy as the bucket. The visor is a mesh of its own, made see-through by the scene."""
    cloth = Cloth()
    LINING, SHELL, RIDGE, REAR, MOUNT, VISOR = range(6)
    HEAD, MIDDLE, WIDEST = {"head": 1}, .010, 1.786
    DROP = Vector((0, 0, .030))  # How much lower it sits than it is laid out here.
    core = lambda at: Vector((0, MIDDLE, min(at.z, 1.78)))
    around = lambda at: Vector((0, MIDDLE, at.z))
    turns = (0, 20, 40, 60, 76, 90, 104, 122, 140, 160, 180)
    edge = lambda turn: np.interp(turn, (0, 40, 60, 76, 90, 104, 122, 140, 180), (1.758, 1.754, 1.742, 1.690, 1.682, 1.694, 1.670, 1.648, 1.644))

    def spot(turn, z, out=0.0):
        wide = float(np.interp(z, (1.640, 1.700, 1.740, WIDEST, 1.822, 1.852, 1.874, 1.888, 1.894), (.128, .133, .1350, .1355, .1300, .1140, .0860, .0520, .0200))) + out
        a = math.radians(turn)
        return Vector((0 if turn in (0, 180) else math.sin(a) * wide, MIDDLE + math.cos(a) * wide * 1.10, z))

    rows = [[spot(turn, edge(turn) + up, out) for turn in turns] for up, out in ((0, .002), (.005, .006), (.014, .005), (.018, .000))]
    rows += [[spot(turn, edge(turn) + (WIDEST - edge(turn)) * .62) for turn in turns]]
    rows += [[spot(turn, z) for turn in turns] for z in (WIDEST, 1.822, 1.852, 1.874, 1.888, 1.894)]
    cloth.plate("shell", rows, HEAD, SHELL, core, lining=LINING, rims=(0,), thick=.007)
    cloth.add("top", (0, MIDDLE, 1.896), HEAD)
    for c in range(len(turns) - 1):
        cloth.face(f"shell{len(rows) - 1}_{c} shell{len(rows) - 1}_{c + 1} top", SHELL, (0, MIDDLE, 1.7))
    # A raised ridge from the forehead over the top, and the rear shell over the front one.
    arc = [(turn, z) for turn, z in ((0, 1.778), (0, 1.806), (0, 1.836), (0, 1.866), (0, 1.886))]
    ridge = []
    for turn, z in arc:
        y = spot(turn, z).y
        ridge.append([Vector((x, y - x * x * 3 + (.002 if x > .04 else .008) * .8, z + (.0 if x > .04 else .006))) for x in (0, .026, .044)])
    ridge.append([Vector((x, MIDDLE, 1.896 + (.001 if x > .04 else .007) - x * x * 3)) for x in (0, .026, .044)])
    for turn, z in ((180, 1.886), (180, 1.866), (180, 1.836)):
        y = spot(turn, z).y
        ridge.append([Vector((x, y + x * x * 3 - (.002 if x > .04 else .008) * .8, z + (.0 if x > .04 else .006))) for x in (0, .026, .044)])
    cloth.plate("ridge", ridge, HEAD, RIDGE, lambda at: Vector((0, MIDDLE, 1.74)), lip=.012)
    cloth.plate("rear", [[spot(turn, z, out if turn > 124 else out * .7) for turn in (122, 134, 148, 164, 180)] for z, out in ((1.676, .003), (1.690, .010), (1.740, .010), (1.786, .009), (1.806, .008), (1.816, .001))], HEAD, REAR, around)
    cloth.plate("mount", [[spot(turn, z + .004 * (turn / 72)**2, out) for turn in (0, 18, 36, 54, 72)] for z, out in ((1.762, .003), (1.765, .012), (1.779, .012), (1.782, .003))], HEAD, MOUNT, around)
    cloth.plate("visor", [[spot(turn, max(z, 1.735), out) * 1 - Vector((0, 0, max(z, 1.735) - z - rise * (turn / 72)**3)) for turn in (0, 18, 36, 54, 72)] for z, out, rise in ((1.766, .009, .004), (1.725, .013, .010), (1.684, .013, .034))], HEAD, VISOR, around, rims=())
    cloth.mirror()
    for at in cloth.points.values():
        at -= DROP

    def paint(p, n, stuff):
        p = p + np.array(DROP)
        side, ahead, z = np.abs(p[:, 0]), p[:, 1] - MIDDLE, p[:, 2]
        deep = np.floor(p[:, 1] * DENSITY + .5).astype(int)
        turn = np.degrees(np.arctan2(side, ahead / 1.10))
        above = z - edge(turn)
        shade = (n[:, 2] > .62).astype(int) - (above < .024)
        tone = 3 + shade
        tone = np.where((n[:, 2] > .55) & (n[:, 2] < .72) & (np.abs(turn - 42) < 12), 11, tone)  # A dull shine.
        up = n[:, 2] > .42
        for x, y in ((.072, .052), (.078, .004), (.072, -.046)):  # Vents.
            slot = lambda wide, half, by=0: up & (np.abs(side - x) < wide) & (np.abs(ahead - y + by) < half)
            tone = np.where(slot(.0125, .0195), 1, tone)
            tone = np.where(slot(.0085, .0155, .001), 12, tone)
        tone = np.where(above < .0135, np.where(above > .009, 13, 12), tone)
        ridge = np.where(side > .0345, 10, 7 + (n[:, 2] > .9))
        ridge = np.where((side < .010) & (np.mod(deep, 6) < 3) & (n[:, 2] > .5), 12, ridge)
        rear = 7 - (z < 1.690) + (n[:, 2] > .5)
        rear = np.where((np.abs(z - 1.748) < .010) & (np.abs(side - .040) < .020) & (ahead < 0), 12, rear)
        rear = np.where(turn < 126, 10, rear)
        mount = np.where(np.abs(np.mod(turn, 40) - 20) < 3, 20, 13 + (n[:, 2] > .5))
        return dye(team_tones(), np.select([stuff == LINING, stuff == RIDGE, stuff == REAR, stuff == MOUNT, stuff == VISOR], [12 + (n[:, 2] > -.5), ridge, rear, mount, 21], tone))

    points, polygons, painted, _, *_ = cloth.result(paint)
    return points, polygons, painted, [of == VISOR for of in cloth.stuff], None, None, [("visor", lambda at: True, Vector(), None)], None, False



def hi_vis_vest():
    """A construction worker's vest that hangs open over his bare skin, with reflective tape."""
    cloth = Cloth()
    VEST, LINING, EDGE = range(3)
    trunk = lambda at: Vector((min(at.x * .55, .09), -.012, min(at.z, 1.40)))
    skin = [f for f in body.faces if all(any(name.startswith(own) for own in ("arm0", "arm1", "arm2", "clav", "trap", "blade", "base", "sternum", "pec", "under", "rib", "waist", "navel", "band", "side")) for name in ([n for n, i in body.points.items() if i == v][0] for v in f))]
    surface = BVHTree.FromPolygons(body.verts, skin)

    def off_skin(at, by):
        near, normal, *_ = surface.find_nearest(at)
        return near + (normal if normal.dot(near - trunk(near)) > 0 else -normal) * by

    chest, strap = {"chest": 1}, {"chest": .75, "clavicle": .25}
    held = lambda name: body.weights[body.points[name]]
    for name, at, weight in (
            ("neck0", (.086, -.012, 1.52), strap), ("neck1", (.080, .056, 1.478), strap), ("neck2", (.072, .115, 1.412), chest), ("neck3", (.066, .146, 1.338), chest), ("neck4", (.064, .140, 1.284), chest),
            ("out0", (.166, -.016, 1.50), held("trap0")), ("out1", (.166, .038, 1.468), held("clav2")), ("out2", (.176, .082, 1.392), held("clav2")), ("out3", (.174, .094, 1.317), held("pec2")),
            ("mid1", (.126, .092, 1.412), chest), ("pec1", (.133, .134, 1.330), held("pec1")), ("low1", (.113, .123, 1.274), held("under1")), ("low2", (.163, .085, 1.280), held("under2")),
            ("nape1", (.070, -.090, 1.498), strap), ("nape0", (0, -.106, 1.474), chest), ("back1", (.152, -.072, 1.488), held("trap1")), ("back2", (.176, -.102, 1.392), held("blade2")), ("back3", (.170, -.098, 1.300), held("blade2"))):
        spot = off_skin(Vector(at), .013)
        cloth.add(name, (0 if at[0] == 0 else spot.x, spot.y, spot.z), weight)
    for name in ("blade0", "blade1", "blade2", "blade3"):
        at = body.verts[body.points[name]]
        spot = off_skin(at, .014)
        cloth.add(name, (0 if at.x == 0 else spot.x, spot.y, spot.z), held(name))
    # Below the arms it hangs straight down, from the front edge round to the middle of the back.
    ribs = [body.verts[body.points[f"rib{i}"]] for i in range(7)]
    hips = [body.verts[body.points[n]] for n in ("band0", "band1", "side0", "side1", "side2", "side3", "side4")]
    levels = (("rib", 0, .014, {"spine": .4, "chest": .6}), ("waist", .36, .016, {"spine": 1}), ("navel", .74, .021, {"spine": .5, "hips": .5}), ("hem", 1.10, .029, {"hips": .9, "spine": .1}))
    for name, t, out, weight in levels:
        for i in range(7):
            at = ribs[i].lerp(hips[i], t)
            if i == 0:
                at = at.lerp(ribs[1].lerp(hips[1], t), .62 + .10 * t)
            way = Vector((at.x, at.y + .008, 0)).normalized()
            if i == 6:
                way = Vector((0, -1, 0))
            spot = at + way * out
            cloth.add(f"{name}{i}", (spot.x, spot.y, spot.z), weight)

    def panel(line):
        names = line.split()
        centre = trunk(sum((cloth.points[n] for n in names), Vector()) / len(names))
        if len(names) == 4:  # Folded outwards.
            a, b, c, d = names
            size = lambda *f: abs((cloth.points[f[0]] - centre).cross(cloth.points[f[1]] - centre).dot(cloth.points[f[2]] - centre))
            parts = [(a, b, c), (a, c, d)] if size(a, b, c) + size(a, c, d) > size(a, b, d) + size(b, c, d) else [(a, b, d), (b, c, d)]
        else:
            parts = [names]
        for part in parts:
            cloth.face(part, VEST, centre)

    for line in """
neck0 neck1 out1 out0
neck1 neck2 mid1 out1
out1 mid1 out2
neck2 neck3 pec1 mid1
mid1 pec1 out3 out2
neck3 neck4 low1 pec1
pec1 low1 low2 out3
neck4 rib0 rib1 low1
low1 rib1 rib2 low2
low2 rib2 rib3
out3 low2 rib3
neck0 out0 back1 nape1
nape1 blade0 blade1 nape0
nape1 back1 blade0
back1 back2 blade0
blade0 back2 blade2
blade0 blade2 blade3 blade1
back2 back3 blade2
back3 rib4 blade2
back3 rib3 rib4
blade2 rib4 rib5
blade2 rib5 rib6 blade3
""".strip().splitlines():
        panel(line)
    for (high, *_), (low, *_) in zip(levels, levels[1:]):
        for i in range(6):
            panel(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}")
    cloth.clear(VEST, .95, 1.52, .009, arms=False)

    # Its inside, and the hems between the two.
    outer = list(cloth.polygons)
    ways, sides = {n: Vector() for n in cloth.points}, {}
    for f in outer:
        a, b, c = (cloth.points[n] for n in f)
        for n in f:
            ways[n] += (b - a).cross(c - a).normalized()
        for a, b in zip(f, f[1:] + f[:1]):
            sides.setdefault(frozenset((a, b)), []).append(f)
    for n, way in ways.items():
        at = cloth.points[n] - way.normalized() * .005
        cloth.add(n + "_in", (0 if cloth.points[n].x == 0 else at.x, at.y, at.z), cloth.weights[n])
    for f in outer:
        middle = sum((cloth.points[n] for n in f), Vector()) / 3
        cloth.face([n + "_in" for n in f], LINING, trunk(middle), True)
    hems = []
    for edge, own in sides.items():
        a, b = edge
        if len(own) == 1 and not cloth.points[a].x == cloth.points[b].x == 0:
            cloth.face([a, b, b + "_in", a + "_in"], EDGE, sum((cloth.points[n] for n in own[0]), Vector()) / 3)
            hems.append((cloth.points[a], cloth.points[b]))
    cloth.mirror()

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        q, front, back = np.stack([side, forward, z], 1), n[:, 1] > .25, n[:, 1] < -.25
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.3, -1, 0))
        shade = np.where(slashes(q, front, (((.165, 1.255), (.120, 1.215)), ((.150, .985), (.126, .945))), .0045) | slashes(q, back, (((.165, 1.300), (.090, 1.235)), ((.060, 1.060), (.070, .950)), ((.150, 1.055), (.140, .950))), .0045), -1, shade)
        tone = 3 + shade
        # Mesh, that shows as rows of small darker holes.
        across = np.where(np.abs(n[:, 0]) > .7, deep, column)
        tone = np.where((np.mod(across + row, 4) == 0) & (np.mod(row, 2) == 0) & (shade == 0), 2, tone)
        # The tape: over both shoulders and twice round the waist, on strips of the other colour.
        middle = np.where(z > 1.10, .118 + .010 * np.clip((z - 1.40) / .1, 0, 1), 9)
        bands = [(np.abs(side - middle), (z > 1.108))] + [(np.abs(z - level), np.ones_like(side, bool)) for level in (1.125, 1.020)]
        for away, on in bands:
            tone = np.where(on & (away < .0315), 7 + shade, tone)
        for away, on in bands:
            tone = np.where(on & (away < .0195), 11 + shade - ((np.mod(row + across, 5) == 0) & (shade == 0)), tone)
        # A pocket on one side of his chest, with a pen in it.
        x = -p[:, 0]
        pocket = front & (np.abs(x - .118) < .0365) & (z > 1.185) & (z < 1.262)
        tone = np.where(pocket, 3 + shade, tone)
        tone = np.where(pocket & ((np.abs(x - .118) > .0290) | (z < 1.1925) | (np.abs(z - 1.245) < .0040)), 1, tone)
        tone = np.where(front & (np.abs(x - .132) < .0040) & (z > 1.247) & (z < 1.290), 14, tone)
        hem = plate_edge(q, hems)
        tone = np.where(hem < .0085, 13 + (shade > 0), tone)
        dirt = grime(p, z - .925, .11) & (tone < 13) & ~np.isin(tone, (0, 6, 9))
        tone = np.where(dirt, tone - 1, tone)
        lining = np.where(hem < .0085, 13, 1 + (np.mod(across + row, 4) == 0))
        return dye(HI_VIS, np.select([stuff == LINING, stuff == EDGE], [lining, 13], tone))

    return cloth.result(paint)


def hard_hat():
    """A construction worker's hard hat: a smooth dome with three ridges, and a brim that sticks out in front. As roomy as the bucket."""
    cloth = Cloth()
    LINING, SHELL, RIDGE, CREASE = range(4)
    HEAD, MIDDLE, LOWER = {"head": 1}, .010, 2 / DENSITY  # LOWER: how much further down it sits than the heights below say, in whole pixels.
    core = lambda at: Vector((0, MIDDLE, min(at.z, 1.75)))
    turns = (0, 15, 30, 45, 60, 75, 90, 112, 135, 157, 180)
    level = lambda turn: 1.722 - .012 * (1 - math.cos(math.radians(turn))) / 2

    def spot(turn, z, out=0.0, drop=0.0):
        wide = float(np.interp(z, (1.700, 1.756, 1.792, 1.824, 1.850, 1.866, 1.873), (.1385, .1365, .1300, .1130, .0850, .0500, .0190))) + out
        a = math.radians(turn)
        return Vector((0 if turn in (0, 180) else math.sin(a) * wide, MIDDLE + math.cos(a) * wide * 1.09, z - drop))

    peak = lambda turn: .017 + .046 * max(0, math.cos(math.radians(turn))) ** 1.5
    rows = [[spot(turn, level(turn), .001) for turn in turns],
            [spot(turn, level(turn), peak(turn), .012 * peak(turn) / .063 + .004) for turn in turns],
            [spot(turn, level(turn), peak(turn), .012 * peak(turn) / .063 - .003) for turn in turns],
            [spot(turn, level(turn) + .010, .004) for turn in turns], [spot(turn, level(turn) + .016) for turn in turns]]
    rows += [[spot(turn, z) for turn in turns] for z in (1.756, 1.792, 1.824, 1.850, 1.866, 1.873)]
    for r, row in enumerate(rows):
        for c, at in enumerate(row):
            cloth.add(f"shell{r}_{c}", at, HEAD)
    cloth.add("top", (0, MIDDLE, 1.875), HEAD)
    for r in range(len(rows) - 1):
        for c in range(len(turns) - 1):
            names = [f"shell{r}_{c}", f"shell{r}_{c + 1}", f"shell{r + 1}_{c + 1}", f"shell{r + 1}_{c}"]
            middle = sum((cloth.points[n] for n in names), Vector()) / 4
            under = r == 0
            cloth.face(names, CREASE if r == 3 else SHELL, middle + Vector((0, 0, 1)) if under else middle - Vector((0, 0, 1)) if r == 2 else core(middle))
    for c in range(len(turns) - 1):
        cloth.face(f"shell{len(rows) - 1}_{c} shell{len(rows) - 1}_{c + 1} top", SHELL, (0, MIDDLE, 1.7))
    inner = [[spot(turn, z if k else level(turn), -.007) - Vector((0, 0, .006 if k else 0)) for turn in turns] for k, z in enumerate((0, 1.756, 1.824, 1.866))]
    for r, row in enumerate([rows[0]] + inner):
        for c, at in enumerate(row):
            cloth.add(f"inner{r}_{c}", at, HEAD)
    cloth.add("ceiling", (0, MIDDLE, 1.864), HEAD)
    for c in range(len(turns) - 1):
        cloth.face(f"inner0_{c} inner0_{c + 1} inner1_{c + 1} inner1_{c}", SHELL, (0, MIDDLE, 9))
        for r in range(1, 4):
            cloth.face(f"inner{r}_{c} inner{r}_{c + 1} inner{r + 1}_{c + 1} inner{r + 1}_{c}", LINING, core(Vector((0, 0, 1.75))), True)
        cloth.face(f"inner4_{c} inner4_{c + 1} ceiling", LINING, (0, MIDDLE, 1.7), True)
    # The ridges, from the front over the top to the back: one in the middle, and one on either side.
    dome = BVHTree.FromPolygons([at for row in rows[4:] for at in row] + [Vector((0, MIDDLE, 1.875))], [(r * 11 + c, r * 11 + c + 1, r * 11 + c + 12, r * 11 + c + 11) for r in range(6) for c in range(10)] + [(66 + c, 67 + c, 77) for c in range(10)])
    for title, x, wide, high, angles in (("ridge", 0, .013, .009, (28, 42, 58, 74, 90, 106, 122, 138, 152)), ("side", .048, .008, .006, (36, 50, 66, 82, 98, 114, 130, 144))):
        strip = []
        for i, angle in enumerate(angles):
            way = Vector((0, math.cos(math.radians(angle)), math.sin(math.radians(angle))))
            lift = high if 0 < i < len(angles) - 1 else -.001
            row = []
            for across, up in ((-wide, -.001), (-wide * .5, lift), (wide * .5, lift), (wide, -.001)):
                if title == "ridge" and across < 0:
                    continue
                at = x + across
                hit = dome.ray_cast(Vector((max(at, 1e-4), MIDDLE, 1.735)) + way * .3, -way)[0]
                row.append(Vector((at, hit.y, hit.z)) + way * up)
            if title == "ridge":
                row.insert(0, Vector((0, row[0].y, row[0].z)))
            strip.append(row)
        cloth.plate(title, strip, HEAD, RIDGE, lambda at, x=x: Vector((x * .9, MIDDLE, 1.735)), rims=())
    cloth.mirror()
    for at in cloth.points.values():
        at.z -= LOWER

    def paint(p, n, stuff):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1] - MIDDLE, p[:, 2] + LOWER
        turn = np.degrees(np.arctan2(side, ahead / 1.09))
        above = z - (1.722 - .012 * (1 - np.cos(np.radians(turn))) / 2)
        tone = 3 + (n[:, 2] > .62).astype(int) - (n[:, 2] < .1)
        tone = np.where(grime(p, above - .012, .060) & (n[:, 2] > -.5), tone - 1, tone)  # Dirt that gathers above the brim.
        tone = np.where(stuff == CREASE, 1, tone)  # Where the brim starts.
        tone = np.where((n[:, 2] < -.5), 1, tone)
        # Scuffs, and a slot in each side.
        tone = np.where((np.hypot(ahead + .02, (z - 1.752) * 2.2) < .016) & (np.abs(n[:, 0]) > .6), 0, tone)
        tone = np.where((np.hypot(p[:, 0] - .085, (ahead - .05) * .5) < .009) & (n[:, 2] > .3), 1, tone)
        tone = np.where((np.hypot(p[:, 0] + .060, (ahead - .085) * .6) < .008) & (n[:, 2] > .3), 1, tone)
        ridge = 3 + (n[:, 2] > .75) - (n[:, 2] < .2)
        lining = 6 + (z < 1.742) + (n[:, 2] > -.2)
        return dye(HARD_HAT, np.select([stuff == LINING, stuff == RIDGE], [lining, ridge], tone))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


def traffic_cone():
    """A worn traffic cone as a hat, with two reflective bands. It is straight and rigid, but cone_motion.gd bends its top a little. As roomy as the bucket."""
    cloth = Cloth()
    LINING, FOOT, CONE, BAND = range(4)
    HEAD, MIDDLE, BASE, TALL = {"head": 1}, .010, 1.706, .500
    turns = (0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5, 180)
    radius = lambda h: .158 + (.030 - .158) * h / TALL

    def on(turn, wide, h, square=False):
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        if square:
            wide /= max(abs(s), abs(c))
            if turn in (45, 135):
                wide *= .93  # Corners cut off.
        return Vector((0 if turn in (0, 180) else s * wide, MIDDLE + c * wide, BASE + h))

    foot = [[on(t, .1500, 0) for t in turns], [on(t, .208, 0, True) for t in turns], [on(t, .204, .020, True) for t in turns], [on(t, .172, .026) for t in turns], [on(t, radius(.040), .040) for t in turns]]
    cone = [foot[-1]] + [[on(t, radius(h), h) for t in turns] for h in (.100, .150, .200, .255, .290, .325, .385, .440, TALL)]  # The bands end at some of them.
    tip = [cone[-1], [on(t, .020, TALL + .004) for t in turns], [on(t, .018, TALL - .030) for t in turns]]
    inner = [foot[0]] + [[on(t, radius(h) - .008, h) for t in turns] for h in (.150, .300)]
    for title, rows, stuff in (("foot", foot, FOOT), ("cone", cone, CONE), ("tip", tip, CONE), ("in", inner, LINING)):
        for r, row in enumerate(rows):
            for c, at in enumerate(row):
                cloth.add(f"{title}{r}_{c}", at, HEAD)
        for r in range(len(rows) - 1):
            for c in range(8):
                names = [f"{title}{r}_{c}", f"{title}{r}_{c + 1}", f"{title}{r + 1}_{c + 1}", f"{title}{r + 1}_{c}"]
                middle = sum((cloth.points[n] for n in names), Vector()) / 4
                centre, inwards = Vector((0, MIDDLE, middle.z - .05)), title == "in" or title == "tip" and r == 1
                if title == "foot":
                    way = Vector((middle.x, middle.y - MIDDLE, 0)).normalized()
                    centre = Vector((0, MIDDLE, BASE + .010)) + way * .165
                cloth.face(names, LINING if title == "tip" and r == 1 else BAND if title == "cone" and r in (2, 3, 6) else stuff, centre, inwards)
    cloth.face([f"tip2_{c}" for c in range(9)], LINING, (0, MIDDLE, 0))
    cloth.face([f"in2_{c}" for c in range(9)], LINING, (0, MIDDLE, 9))
    cloth.mirror()

    STIFF, BEND, STEPS = .300, 16, np.linspace(0, TALL + .02, 105)  # It bends from this height up, its tip by that many degrees.

    def bent(right, ahead):
        """Every point, with the top of the cone bent that way."""
        lean = np.clip((STEPS - STIFF) / (TALL - STIFF), 0, 1) ** 1.2 * math.radians(BEND)
        ups = np.outer(np.sin(lean), (right, ahead, 0)) + np.outer(np.cos(lean), (0, 0, 1))
        middles = (np.cumsum(ups, 0) - ups[0]) * STEPS[1]
        moved = {}
        for name, at in cloth.points.items():
            h = at.z - BASE
            k = min(int(round(h / STEPS[1])), len(STEPS) - 1)
            up = Vector(ups[k])
            moved[name] = at if h <= STIFF else Vector((0, MIDDLE, BASE)) + Vector(middles[k]) + up * (h - STEPS[k]) + Vector((0, 0, 1)).rotation_difference(up) @ Vector((at.x, at.y - MIDDLE, 0))
        return moved

    shapes = {f"cone_{title}": bent(right, ahead) for title, right, ahead in (("left", -1, 0), ("right", 1, 0), ("forward", 0, 1), ("back", 0, -1))}

    def paint(p, n, stuff):
        side, ahead, h = np.abs(p[:, 0]), p[:, 1] - MIDDLE, p[:, 2] - BASE
        turn = np.degrees(np.arctan2(p[:, 0], ahead))
        tone = 3 + (np.abs(turn + 35) < 24).astype(int) - (np.abs(turn) > 130)
        tone = np.where(stuff == BAND, 9 + (np.abs(turn + 35) < 24) - (np.abs(turn) > 130), tone)
        # Tyre marks and scrapes from a hard life.
        tone = np.where((np.abs(h - .100 - .0009 * np.abs(turn - 60)) < .0055) & (np.abs(turn - 60) < 34), 2 - (np.mod(np.floor(turn / 5), 3) == 0), tone)
        tone = np.where((np.abs(h - .290 + .0010 * (turn + 100)) < .0045) & (np.abs(turn + 100) < 22), 2, tone)
        tone = np.where(grime(p, h - .040, .13) & (tone != 8), tone - 1, tone)
        foot = 3 + (n[:, 2] > .5) - (np.abs(n[:, 2]) < .4) - 2 * (n[:, 2] < -.5)
        foot = np.where((n[:, 2] > .5) & (np.maximum(side, np.abs(ahead)) > .194), 4, foot)
        foot = np.where(grime(p, .205 - np.maximum(side, np.abs(ahead)), .06), foot - 1, foot)
        return dye(CONE_TONES, np.select([stuff == LINING, stuff == FOOT], [np.where(n[:, 2] < -.5, 6, 7), foot], tone))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False, None, None, {title: list(moved.values()) for title, moved in shapes.items()}


def dunce_cap():
    """A tall rolled paper cone that says DUNCE above the rim, tight round the head and tipped back, its tip a little bent."""
    cloth = Cloth()
    LINING, PAPER = range(2)
    HEAD, TALL, TIP = {"head": 1}, .500, math.radians(6)
    rim, turns = Vector((0, .010, 1.708)), [0, 22.5, 48, 67.5, 90, 112.5, 135, 157.5, 180, 202.5, 225, 247.5, 270, 292.5, 312, 337.5]  # The word fits between 312 and 48.
    STEPS = np.linspace(0, TALL, 101)
    lean = np.radians(np.interp(STEPS, (0, .395, .430, TALL), (0, 0, 10, 15)))
    ups = np.stack([np.sin(lean), -.35 * np.sin(lean), np.cos(lean)], 1)
    ups /= np.linalg.norm(ups, axis=1)[:, None]
    middles = np.cumsum(ups, 0) * STEPS[1] - ups[0] * STEPS[1]
    back = np.array(Matrix.Rotation(TIP, 3, "X"))

    def reach(turn):
        """How wide the rim is this way: as tight as a straight cone can be over any hair, all of which squeeze() presses flat."""
        ahead, side = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return (abs(side / .120) ** 2.6 + abs(ahead / (.146 if ahead > 0 else .126)) ** 2.6) ** (-1 / 2.6)

    def add(name, turn, h, less=0):
        k = min(int(round(h / STEPS[1])), len(STEPS) - 1)
        up, a = Vector(ups[k]), math.radians(turn)
        wide = reach(turn) + (.005 - reach(turn)) * h / TALL - less
        flat = Vector((0, 0, 1)).rotation_difference(up) @ Vector((math.sin(a) * wide, math.cos(a) * wide, 0))
        cloth.add(name, rim + Vector(back @ np.array(Vector(middles[k]) + flat)), HEAD)
        return cloth.points[name]

    outer, inner = [(h, 0) for h in (0, .100, .200, .300, .395, .430, TALL)], [(h, .005) for h in (0, .100, .200)]
    for title, heights, stuff in (("out", outer, PAPER), ("in", inner, LINING), ("edge", [outer[0], inner[0]], PAPER)):
        rows = [[add(f"{title}{r}_{c}", t, *height) for c, t in enumerate(turns)] for r, height in enumerate(heights)]
        for r in range(len(rows) - 1):
            for c in range(16):
                d = (c + 1) % 16
                names = [f"{title}{r}_{c}", f"{title}{r}_{d}", f"{title}{r + 1}_{d}", f"{title}{r + 1}_{c}"]
                centre = sum(rows[r] + rows[r + 1], Vector()) / 32
                cloth.face(names, stuff, centre + Vector((0, 0, 1)) if title == "edge" else centre, title == "in")
    cloth.face([f"out{len(outer) - 1}_{c}" for c in range(16)], PAPER, rim)
    cloth.face([f"in{len(inner) - 1}_{c}" for c in range(16)], LINING, (0, 0, 9))

    PAGE = ("11..1.1.1...1.111.111",
            "1.1.1.1.11..1.1...1..",
            "1.1.1.1.11..1.1...1..",
            "1.1.1.1.1.1.1.1...11.",
            "1.1.1.1.1.1.1.1...1..",
            "1.1.1.1.1..11.1...1..",
            "1.1.1.1.1..11.1...1..",
            "11..111.1...1.111.111")
    page = np.array([[spot == "1" for spot in row] for row in PAGE])

    def paint(p, n, stuff):
        q = (p - np.array(rim)) @ back
        away = q[:, None] - middles[None]
        k = np.argmin(np.abs((away * ups[None]).sum(2)), 1)
        off, h = away[np.arange(len(p)), k], STEPS[k]
        turn = np.degrees(np.arctan2(off[:, 0], off[:, 1]))
        tone = 5 + (np.abs(turn + 35) < 30) - (np.abs(turn) > 115)
        # Where the paper overlaps at the back, a faint crease where it bends, and a worn edge.
        tone = np.where(np.abs(turn - 158 + 40 * h) < np.degrees(.005 / np.maximum(.125 * (1 - h / TALL), .02)), 2, tone)
        tone = np.where((np.abs(h - .410) < .0045) & (off[:, 0] > .004), 4, tone)
        tone = np.where(grime(p, h, .05), tone - 1, tone)
        tone = np.where(h < .008, 3, tone)
        # The word is laid out on the texture's own pixels, as seen from straight ahead.
        across = np.floor(-p[:, 0] * DENSITY + .5).astype(int) + page.shape[1] // 2
        down = np.floor((rim.z + .098 - p[:, 2]) * DENSITY).astype(int)
        on = (n[:, 1] > .2) & (across >= 0) & (across < page.shape[1]) & (down >= 0) & (down < len(page))
        ink = on & page[np.clip(down, 0, len(page) - 1), np.clip(across, 0, page.shape[1] - 1)]
        return dye(DUNCE, np.where(stuff == LINING, 2, np.where(ink, 0, tone)))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


BOX_PAINT = ["3b2818", "5f462c", "7c5d3c", "957350", "a98761", "bd9c74", "cdb08a"] + ["100c0a", "1d1613"] + ["a87a1f", "cf9c2c", "ebbd42", "f6d368"] + ["6e1813", "8f211b", "ad2e25"] + ["cfc2a8", "e6dac2"] + ["8d99a3", "a9b4bc", "c2cbd1"]  # Cardboard, black, gold, red and cream paint, tape.


def sir_square_box():
    """A cardboard box over the whole head, painted by hand like Sir Square from the arcade machine: a gold helmet with a red top, and a black slit round to his left."""
    cloth = Cloth()
    BOX, FLAP, INSIDE, TAPE = range(4)
    HEAD, LOW, TALL, WIDE, FRONT, BACK = {"head": 1}, 1.540, .335, .166, .170, -.160
    # Bulging a little in the middle, and not quite square. Its corners are close to square, but worn.
    rows = [(0, 1.0), (.110, 1.018), (.225, 1.018), (.322, 1.0), (TALL, .972)]
    spots = [(0, FRONT + .004), (.5, FRONT + .004), (.95, FRONT), (1, FRONT - .010), (1.022, 0), (1, BACK + .010), (.95, BACK), (0, BACK - .003)]
    ring = [(x * WIDE, y) for x, y in spots] + [(-x * WIDE, y) for x, y in spots[-2:0:-1]]
    middle = Vector((0, .005, LOW + TALL / 2))

    def place(x, y, h, size):
        return Vector((x * size + .010 * (h / TALL) * (1 - y * 2), .005 + (y - .005) * size, LOW + h + .006 * x / WIDE * (h / TALL)))

    for title, levels, less in (("box", rows, 0), ("in", rows[:-1], .006)):
        for r, (h, size) in enumerate(levels):
            for c, (x, y) in enumerate(ring):
                cloth.add(f"{title}{r}_{c}", place(x, y, h, size - less / WIDE), HEAD)
        for r in range(len(levels) - 1):
            for c in range(len(ring)):
                d = (c + 1) % len(ring)
                cloth.face([f"{title}{r}_{c}", f"{title}{r}_{d}", f"{title}{r + 1}_{d}", f"{title}{r + 1}_{c}"], INSIDE if less else BOX, middle, bool(less))
    for c in range(len(ring)):
        d = (c + 1) % len(ring)
        cloth.face([f"box0_{c}", f"box0_{d}", f"in0_{d}", f"in0_{c}"], INSIDE, (0, 0, 9))
    cloth.face([f"in{len(rows) - 2}_{c}" for c in range(len(ring))], INSIDE, (0, 0, 9))
    cloth.face([f"box{len(rows) - 1}_{c}" for c in range(len(ring))], BOX, middle)

    def slab(title, corners, thick, stuff):
        """A flat piece with its four corners on top given, in order."""
        for k, at in enumerate(corners):
            cloth.add(f"{title}{k}", at, HEAD)
            cloth.add(f"{title}{k}_low", Vector(at) - Vector((0, 0, thick)), HEAD)
        core = sum((Vector(at) for at in corners), Vector()) / 4 - Vector((0, 0, thick / 2))
        cloth.face([f"{title}{k}" for k in range(4)], stuff, core)
        for k in range(4):
            cloth.face([f"{title}{k}", f"{title}{(k + 1) % 4}", f"{title}{(k + 1) % 4}_low", f"{title}{k}_low"], stuff, core)

    # The top flaps, not quite shut, and the tape that holds them.
    at = lambda x, y, up: place(x, y, TALL, .985) + Vector((0, 0, up))
    slab("flapr", [at(WIDE, FRONT, .004), at(WIDE, BACK, .004), at(.005, BACK, .012), at(.003, FRONT, .009)], .008, FLAP)
    slab("flapl", [at(-WIDE, FRONT, .004), at(-WIDE, BACK, .004), at(-.005, BACK, .009), at(-.004, FRONT, .013)], .008, FLAP)
    slab("tape", [at(.026, FRONT + .004, .0155), at(.023, BACK - .004, .0155), at(-.025, BACK - .004, .0150), at(-.022, FRONT + .004, .0165)], .007, TAPE)
    # The bottom flaps on both sides, hanging open over the shoulders, a little bent.
    for title, side, drop in (("lowr", 1, .020), ("lowl", -1, .032)):
        lines = [[place(side * WIDE * (1 + reach / WIDE), y, 0, 1) - Vector((0, 0, fall)) for y in (FRONT - .012 - narrow, BACK + .012 + narrow)] for reach, fall, narrow in ((.000, -.002, 0), (.055, drop * .42, .003), (.105, drop, .010))]
        for r, line in enumerate(lines):
            for k, at_ in enumerate(line):
                cloth.add(f"{title}{r}_{k}", at_, HEAD)
                cloth.add(f"{title}{r}_{k}_low", at_ - Vector((side * .003, 0, .006)), HEAD)
        for r in range(2):
            core = sum((cloth.points[f"{title}{i}_{k}{low}"] for i in (r, r + 1) for k in (0, 1) for low in ("", "_low")), Vector()) / 8
            for names, stuff in (((f"{r}_0", f"{r}_1", f"{r + 1}_1", f"{r + 1}_0"), FLAP), ((f"{r}_0_low", f"{r}_1_low", f"{r + 1}_1_low", f"{r + 1}_0_low"), INSIDE),
                                 ((f"{r}_0", f"{r + 1}_0", f"{r + 1}_0_low", f"{r}_0_low"), FLAP), ((f"{r}_1", f"{r + 1}_1", f"{r + 1}_1_low", f"{r}_1_low"), FLAP), *([((f"{r + 1}_0", f"{r + 1}_1", f"{r + 1}_1_low", f"{r + 1}_0_low"), FLAP)] if r else [])):
                cloth.face([title + name for name in names], stuff, core)
    for title, y, way, down in (("tapef", FRONT, 1, .052), ("tapeb", BACK, -1, .070)):
        names = []
        for k, (x, h, out) in enumerate(((.026, .016, .011), (.024, -down, .016), (-.021, -down - .006, .016), (-.023, .0155, .011))):
            cloth.add(f"{title}{k}", place(x, y, TALL + h, .985) + Vector((0, way * (out - .003), 0)), HEAD)
            names.append(f"{title}{k}")
        cloth.face(names, TAPE, (0, 0, LOW + TALL))

    def paint(p, n, stuff):
        x, y, h = p[:, 0], p[:, 1], p[:, 2] - LOW
        pixel = 1 / DENSITY
        noise = lambda a, b: np.modf(np.abs(np.sin(np.floor(a) * 12.9898 + np.floor(b) * 78.233) * 43758.5453))[0]
        ahead, behind, side = n[:, 1] > .6, n[:, 1] < -.6, np.abs(n[:, 0]) > .6
        across = np.where(side, y, x) * DENSITY
        row = np.floor(h * DENSITY)
        # Bare cardboard: faint ridges, and worn at the bottom.
        bare = 4 - (noise(across / 5, 3) > .8) + (n[:, 2] > .6) - (h < pixel * 1.5) - behind
        # How far round the box from the middle of the front, to his left, which is where Sir Square looks.
        u = np.where(ahead, -x, np.where(side, np.where(x < 0, 1, -1) * (WIDE + FRONT - y), 9)) * DENSITY
        v = (TALL - h) * DENSITY  # Down from the top edge.
        wobble = lambda k, size=3.0: np.round((noise(u / 6, k) - .5) * size)
        ragged = lambda k, size=3.0: np.round((noise(v / 4, k) - .5) * size)
        # Gold all over the front and most of the sides, in broad strokes that run out towards the back.
        reach = 35 + 9 * noise(v / 3, 11) + 5 * noise(v, 5)
        gold = (np.abs(u) < reach) & (v < 40 + wobble(1)) & (v > 1)
        stroke = noise(v / 2, np.floor((u + 7 * noise(v / 2, 2)) / 15))
        shade = 11 + (stroke > .80) - (stroke < .22)
        shade = np.where((np.abs(u) > reach - 12) & (noise(u / 3, v) > .62), bare, shade)  # Thin where the brush ran dry.
        color = np.where(gold, shade, bare)
        red = (np.abs(u) < reach - 2) & (v < 8 + wobble(2)) & (v > -1)
        drip = ((np.abs(u + 13.5) < 1) & (v < 14)) | ((np.abs(u - 31) < 1) & (v < 17)) | ((np.abs(u + 30) < 1) & (v < 12))
        color = np.where(red | (drip & (v > 0)), 14 + (noise(v / 2, u / 13) > .7) - (noise(v / 2, u / 11) < .15), color)
        # A rough black outline round the front, and the slit, which goes on round the corner.
        edge = np.maximum(np.abs(u + ragged(3, 1.6)), np.abs(v - 21.5 + wobble(4, 1.6)) * 21 / 21.5)
        ink = ahead & (edge > 18.6)
        slit = (u > -9 + ragged(6, 2)) & (u < 27 + ragged(7)) & (v > 13 + wobble(8, 2)) & (v < 24 + wobble(9, 2))
        holes = sum(((np.abs(u - a) < 1.3) & (v > 30 + b) & (v < 37 + c)).astype(int) for a, b, c in ((-4, 0, 1), (4, 1, 0), (12, 0, 0))) > 0
        color = np.where(ink | slit | (holes & ahead), 7 + (noise(u / 3, v / 2) > .82), color)
        eye = lambda middle, by: (np.abs(u - middle) < 3.1) & (np.abs(v - 18.5 + by) < 3.1) & ((np.abs(u - middle) < 2.1) | (np.abs(v - 18.5 + by) < 2.1))
        color = np.where(eye(2, 0) | eye(14, .8), 17 - (noise(u / 2, v) > .8), color)
        flap = 4 + (noise(x * DENSITY / 7, 4) > .75) + (n[:, 2] > .6) - (np.abs(x) < .012)
        flap = np.where((h < .1) & (np.abs(np.abs(x) - WIDE) < .009), 2, flap)  # Creased where it folds.
        flap = np.where((h > .1) & (n[:, 2] > .6) & (np.abs(x * DENSITY + 4 - 3 * noise(y * 32, 1)) < 22) & (y > FRONT - .02 - .035 * noise(x * 40, 3)), 14, flap)  # Where the red went over the edge.
        tape = 19 + (noise(y * 40, x * 90) > .7) - (np.abs(x) > .0195)
        inner = 2 + (h < .04)
        return dye(BOX_PAINT, np.select([stuff == FLAP, stuff == TAPE, stuff == INSIDE], [flap, tape, inner], color))

    points, polygons, painted, second, *_ = cloth.result(paint, exact=True)
    return points, polygons, painted, second, None, None, None, None, False


def knit_hat():
    """A chunky striped hat with a thick ribbed cuff, gathered at the top, and much lower at the back. One shape, tight over any squeezed hair."""
    cloth = Cloth()
    LINING, CUFF, CROWN = range(3)
    HEAD, TIP, RIBS = {"head": 1}, math.radians(8), 24
    rim, back = Vector((0, .012, 1.700)), np.array(Matrix.Rotation(TIP, 3, "X"))
    # How high the crown goes, and how wide it is there, as a share of the rim.
    PROFILE = [(.050, 1), (.090, .975), (.122, .89), (.150, .73), (.172, .50), (.186, .26), (.191, .08)]

    def reach(turn):
        ahead, side = math.cos(turn), math.sin(turn)
        return (abs(side / .117) ** 2.4 + abs(ahead / (.136 if ahead > 0 else .124)) ** 2.4) ** (-1 / 2.4)

    def drop(ahead, h):
        """How much lower the hat is there than if it only leaned back: most at the nape, and less the higher up the crown."""
        return .20 * (.145 - ahead) * np.clip((.191 - h) / .141, 0, 1)

    def place(across, ahead, h):
        return rim + Vector(back @ np.array((across, ahead, h))) - Vector((0, 0, drop(ahead, h)))

    def rows(title, heights, stuff, columns, centre=None, inwards=False):
        """heights: for each row its height, its share of the rim, how much further out, and how deep the ribs are."""
        for r, (h, share, more, deep) in enumerate(heights):
            for c in range(columns):
                turn = math.tau * c / columns
                wide = reach(turn) * share + more + deep * (1 if c % 2 == 0 else -1)
                cloth.add(f"{title}{r}_{c}", place(math.sin(turn) * wide, math.cos(turn) * wide, h), HEAD)
        for r in range(len(heights) - 1):
            for c in range(columns):
                d = (c + 1) % columns
                names = [f"{title}{r}_{c}", f"{title}{r}_{d}", f"{title}{r + 1}_{d}", f"{title}{r + 1}_{c}"]
                inside = place(0, 0, .03)
                if title == "cuff":  # It is a roll, so it faces away from its own middle.
                    at = sum((cloth.points[n] for n in names), Vector()) / 4 - rim
                    turn = math.atan2(at.x, at.y)
                    inside = place(math.sin(turn) * reach(turn), math.cos(turn) * reach(turn), .032)
                cloth.face(names, stuff, inside, inwards)
        return [f"{title}{len(heights) - 1}_{c}" for c in range(columns)]

    rows("cuff", [(.001, 1, -.001, 0), (-.003, 1, .007, .001), (.006, 1, .014, .0022), (.032, 1, .0165, .0025), (.056, 1, .014, .0022), (.065, 1, .008, .001), (.062, 1, -.001, 0)], CUFF, RIBS * 2)
    top = rows("crown", [(h, share, .001, deep) for (h, share), deep in zip(PROFILE, (0, .0010, .0022, .0036, .0042, .0030, 0))], CROWN, RIBS * 2)
    cloth.face(top, CROWN, rim)
    top = rows("in", [(.001, 1, -.001, 0), (.090, .96, -.003, 0), (.150, .68, -.003, 0)], LINING, RIBS, inwards=True)
    cloth.face(top, LINING, (0, 0, 9))

    # How far along the crown each spot is, from the cuff up, over the curve.
    outline = np.array([(share * .125, h) for h, share in PROFILE])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(outline, axis=0), axis=1))])
    fine = np.linspace(0, along[-1], 200)
    curve = np.stack([np.interp(fine, along, outline[:, k]) for k in (0, 1)], 1)
    # Where each stripe ends, and its yarn.
    ENDS, YARNS = np.array([.028, .046, .066, .084]), np.array([0, 1, 2, 1, 0])

    def paint(p, n, stuff):
        q = (p - np.array(rim)) @ back
        for _ in range(8):  # Undoes place().
            q = (p - np.array(rim) + np.outer(drop(q[:, 1], q[:, 2]), (0, 0, 1))) @ back
        turn = np.arctan2(q[:, 0], q[:, 1])
        share = np.hypot(q[:, 0], q[:, 1]) / np.array([reach(t) for t in turn])
        s = fine[np.argmin(np.hypot(share[:, None] * .125 - curve[None, :, 0], q[:, 2, None] - curve[None, :, 1]), 1)]
        rib = np.abs(np.mod(turn / math.tau * RIBS + .5, 1) - .5) * 2  # 0 on a rib, 1 between two.
        # Each stitch is a V, so the stripes zigzag.
        v = s - .009 * rib
        yarn = YARNS[np.searchsorted(ENDS, v)]
        stitch = np.mod(np.floor(v * DENSITY), 2) == 0
        tone = 1 + ((rib < .45) & stitch) - (rib > .78)
        crown = yarn * 3 + tone
        link = np.mod(np.floor((q[:, 2] - .008 * rib) * DENSITY), 3) == 0
        cuff = 1 + ((rib < .4) & ~link) - ((rib > .72) | (q[:, 2] < .002))
        edge = (q[:, 2] > .0585) & (n[:, 2] > -.2)
        cuff = np.where(edge, 3 + (rib < .8) + (rib < .35), cuff)
        return dye(KNIT, np.select([stuff == LINING, stuff == CUFF], [9, cuff], crown))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


# Every length is in metres. Each row is a height and then, for the sausage: half its width, its front, its middle and its back;
# for the bun: half its width, its front lip and its back. Between the rows it runs straight.
HOT_DOG = ["470e0f", "6b1717", "8d231f", "a93429", "c0503d", "d98a72"] + ["6a401f", "8d5c2e", "ae7a42", "c49458", "d4ad76"] + ["a48d68", "c4af88", "dccba6"] + ["87590f", "b9831f", "d9a636", "ecca6a"] + ["263d16", "3f5f20", "5f8230", "86a548"] + ["0b0b0d", "141416", "1d1d20", "29292d"] + ["2c0a0b"]
# The same parts in the other colours: the sausage, the bun and its crumb, what is squeezed on (and her boots), and what lies beside it.
OTHER_HOT_DOGS = [
    ["4a2415", "6f3a20", "96552f", "b87343", "cf9160", "e8bd94"] + HOT_DOG[6:14] + ["5c0c0c", "8f1512", "bd2419", "dd5440"] + ["8d7f96", "bdb0bd", "dfd6d6", "f4efe8"] + HOT_DOG[22:],  # A bratwurst with ketchup and onions.
    HOT_DOG[:14] + ["a59a80", "cfc6ac", "ebe4cf", "faf6e8"] + ["34122f", "55204b", "7b356b", "a25b90"] + HOT_DOG[22:],  # Mayonnaise and red cabbage.
    ["260f0b", "3d1a12", "57271a", "723724", "8c4c33", "b57a58"] + ["4a2a16", "67401f", "875a2e", "a0733f", "b58c56"] + HOT_DOG[11:14] + ["94430c", "c96a12", "ee9423", "fbbd58"] + ["2c0f08", "4c1c0e", "702d16", "944526"] + HOT_DOG[22:],  # Grilled dark, with cheese and chili.
]
COLORS["hot_dog"] = ("HOT_DOG", OTHER_HOT_DOGS)
HIS_HOT_DOG = dict(
    sausage=((.500, .126, .258, .150, .125), (.640, .136, .270, .145, .120), (.800, .148, .280, .120, .090), (1.000, .152, .285, .080, .020), (1.300, .150, .268, .050, -.040), (1.440, .142, .215, .030, -.080), (1.540, .134, .150, .010, -.124), (1.760, .134, .148, .010, -.126)),
    bun=((.650, .252, .150, -.205), (.900, .262, .150, -.225), (1.150, .248, .140, -.215), (1.300, .238, .160, -.205), (1.390, .236, .150, -.200), (1.500, .236, .125, -.195), (1.640, .225, .095, -.185)),
    bottom=.500, hem=.655, top=1.640, crown=1.930, neck=(1.470, 1.560), face=(1.545, 1.755, .080), mustard=(.610, 1.440, .066, 7), waist=.970)


def hot_dog(shape=HIS_HOT_DOG, limbs=None):
    """A stuffed costume worn alone: a sausage from the knees to over the head, with a hole for the face, in a bun on the back.
    shape: everything that depends on the body, as in HIS_HOT_DOG above. limbs: adds what is on the arms and legs, given the cloth and two stuffs."""
    cloth = Cloth()
    SAUSAGE, BUN, CRUMB, MUSTARD, LETTUCE, BLACK, SHOE, LINING = range(8)
    (limbs or hot_dog_limbs)(cloth, BLACK, SHOE)
    cloth.mirror()
    row_of = lambda rows, z: [float(np.interp(z, [r[0] for r in rows], [r[k] for r in rows])) for k in range(1, len(rows[0]))]
    low, high = shape["neck"]
    waist, chest = shape["waist"], low - .25

    def held(at, stuffed=False):
        """stuffed: for the bun and what lies in it, which the head doesn't move either. Nothing bends with the legs."""
        z = at.z
        if z > low and not stuffed:
            nod = float(np.interp(z, (low, high), (0, 1)))
            return {bone: w for bone, w in (("chest", 1 - nod), ("head", nod)) if w > .001}
        if z > waist:
            parts = np.interp(z, (waist, waist + .10, chest - .04, chest + .06), (0, 1, 1, 2))
            return {bone: w for bone, w in (("hips", 1 - min(parts, 1)), ("spine", 1 - abs(parts - 1)), ("chest", max(parts - 1, 0))) if w > .001}
        return {"hips": 1}

    def add(name, at):
        cloth.add(name, at, held(Vector(at), name.startswith(("bun", "lining", "leaf"))))

    def sausage(turn, z, size=1.0, out=0.0):
        """A spot on the sausage, `turn` degrees round from the front. size: how much of its width is left near the ends."""
        wide, front, middle, back = row_of(shape["sausage"], z)
        a = math.radians(turn)
        if math.cos(a) < 0:
            deep = middle - back
        else:
            deep = front - middle
        centre = (front + back) / 2
        x, y = math.sin(a) * (wide + out), middle + math.cos(a) * (deep + out)
        return Vector((x * size, centre + (y - centre) * size, z))

    def bun(z, size=1.0):
        """One row of the bun, from the lip on his right round the back to the other."""
        wide, lip, back = row_of(shape["bun"], z)
        own = row_of(shape["sausage"], z)[0]
        half = [sausage(66, z, 1, -.012).to_2d(), Vector(((own + wide) / 2 + .002, lip + .008)), Vector((wide - .010, lip - .012)), Vector((wide, lip - .050))]
        half += [Vector((wide * math.cos(a) ** .8, (lip - .060) - (lip - .060 - back) * math.sin(a) ** .9)) for a in (math.radians(d) for d in (18, 38, 58, 76))] + [Vector((0, back))]
        row = half + [Vector((-p.x, p.y)) for p in half[-2::-1]]
        # A crease down the back, where the two halves hold together.
        return [Vector((p.x * size, (p.y + .03) * size - .03, z)) for p in row]

    # --- The bun, rounded off at both ends, and its inside
    top, hem = shape["top"], shape["hem"]
    rows = [(top + .015, .36), (top, .62), (top - .025, .84), (top - .060, .96)] + [(float(z), 1) for z in np.linspace(top - .110, hem + .065, 8)] + [(hem + .025, .975), (hem + .004, .93), (hem, .89)]
    inner = [(hem, .89), (hem + .030, .87), (waist, .90)]
    for title, levels, inwards in (("bun", rows, False), ("lining", inner, True)):
        for r, (z, size) in enumerate(levels):
            for c, at in enumerate(bun(z, size)):
                add(f"{title}{r}_{c}", at)
        for r in range(len(levels) - 1):
            for c in range(16):
                names = [f"{title}{r}_{c}", f"{title}{r}_{c + 1}", f"{title}{r + 1}_{c + 1}", f"{title}{r + 1}_{c}"]
                lip = c in (0, 15)
                middle = sum((cloth.points[n] for n in names), Vector()) / 4
                # The roll of the lip faces away from its own middle, and the rest from the body.
                core = Vector((middle.x, -9, middle.z)) if lip else Vector((middle.x * .55, 0, middle.z - .002 * (r > 12) + .002 * (r < 3)))
                cloth.face(names, LINING if inwards else CRUMB if lip else BUN, core, inwards)

    # --- The sausage, with a hole for the face
    COLUMNS, (chin, brow, cheek) = 20, shape["face"]
    bottom, crown = shape["bottom"], shape["crown"]
    face_rows = [chin, chin + (brow - chin) * .22, (chin + brow) / 2, chin + (brow - chin) * .78, brow]
    levels = [(bottom, .30), (bottom + .010, .58), (bottom + .032, .82), (bottom + .070, .96)] + [(float(z), 1) for z in np.linspace(bottom + .130, low - .010, 9)] + [(z, 1) for z in face_rows]
    tall = crown - brow
    levels += [(brow + tall * share, size) for share, size in ((.28, .985), (.52, .90), (.74, .73), (.90, .48), (1, .22))]
    first = len(levels) - 5 - len(face_rows)
    # The edge of the hole: an oval of the grid's own points.
    half_tall, middle_z = (brow - chin) / 2, (chin + brow) / 2
    edge = {(0, -2): (-.50, -.90), (0, -1): (-.28, -.98), (0, 0): (0, -1), (1, -2): (-.88, -.56), (2, -2): (-1, 0), (3, -2): (-.90, .56), (4, -2): (-.52, .90), (4, -1): (-.28, .98), (4, 0): (0, 1)}
    edge |= {(r, -c): (-x, z) for (r, c), (x, z) in edge.items()}
    hole = {}
    for r, (z, size) in enumerate(levels):
        for c in range(COLUMNS):
            around = c if c <= 10 else c - COLUMNS
            name, at = f"dog{r}_{c}", sausage(around * 18, z, size)
            if (r - first, around) in edge:
                across, up = edge[r - first, around]
                wide = row_of(shape["sausage"], middle_z + up * half_tall)[0]
                at = sausage(math.degrees(math.asin(across * cheek / wide)), middle_z + up * half_tall)
                hole[name] = at
            add(name, at)
    for r in range(len(levels) - 1):
        for c in range(COLUMNS):
            d = (c + 1) % COLUMNS
            if first <= r < first + 4 and c in (18, 19, 0, 1):
                continue
            z, size = levels[r]
            wide, front, middle, back = row_of(shape["sausage"], z)
            core = Vector((0, (front + back) / 2, min(max((levels[r][0] + levels[r + 1][0]) / 2, bottom + .10), brow + .02)))
            cloth.face([f"dog{r}_{c}", f"dog{r}_{d}", f"dog{r + 1}_{d}", f"dog{r + 1}_{c}"], SAUSAGE, core)
    # The hole's rim, a padded roll that turns in to the cheeks.
    ring = sorted(hole, key=lambda n: math.atan2(hole[n].x, hole[n].z - middle_z))
    eye = Vector((0, 0, middle_z))
    for title, size, out in (("roll", 1.015, .011), ("lip", .93, .007), ("deep", .90, -.085)):
        for n in ring:
            at = hole[n]
            add(f"{title}_{n}", (at.x * size, at.y + out, middle_z + (at.z - middle_z) * size))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        around = (hole[a] + hole[b]) / 2
        core = Vector((around.x * .97, around.y - .004, middle_z + (around.z - middle_z) * .97))
        for one, two, stuff in (("", "roll_", SAUSAGE), ("roll_", "lip_", SAUSAGE)):
            cloth.face([one + a, one + b, two + b, two + a], stuff, core)
        cloth.face(["lip_" + a, "lip_" + b, "deep_" + b, "deep_" + a], LINING, (0, around.y - .04, middle_z), True)
    # The casing, tied off at both ends.
    for title, row, way in (("crown", len(levels) - 1, 1), ("tail", 0, -1)):
        end = [cloth.points[f"dog{row}_{c}"] for c in range(0, COLUMNS, 2)]
        hub = sum(end, Vector()) / 10
        tie = held(hub)
        for c in range(10):
            a = math.radians(c * 36)
            spread = Vector((math.sin(a), math.cos(a), 0))
            cloth.add(f"{title}0_{c}", hub + spread * .019 + Vector((0, 0, way * .010)), tie)
            tip = c % 2 == 0
            cloth.add(f"{title}1_{c}", hub + spread * (.056 if tip else .036) + Vector((0, 0, way * (.062 if tip else .044))), tie)
        cloth.add(f"{title}2", hub + Vector((0, 0, way * .026)), tie)
        for c in range(10):
            d = (c + 1) % 10
            cloth.face([f"dog{row}_{2 * c}", f"dog{row}_{2 * c + 1}", f"dog{row}_{2 * d}", f"{title}0_{d}", f"{title}0_{c}"], SAUSAGE, hub - Vector((0, 0, way)))
            cloth.face([f"{title}0_{c}", f"{title}0_{d}", f"{title}1_{d}", f"{title}1_{c}"], SAUSAGE, hub + Vector((0, 0, way * .030)))
            cloth.face([f"{title}1_{c}", f"{title}1_{d}", f"{title}2"], LINING, hub)

    # --- Mustard, squeezed on in waves, and lettuce down his left side
    start, end, swing, waves = shape["mustard"]
    path = []
    for i in range(waves * 10 + 1):
        t = i / (waves * 10)
        across = swing * math.sin(t * waves * math.tau) * min(1, .55 + 4 * t, .55 + 4 * (1 - t))
        z = start + (end - start) * t - .011 * math.sin(2 * t * waves * math.tau)
        path.append((across, z))

    def on_front(x, z, out):
        return sausage(math.degrees(math.asin(max(-.95, min(.95, x / row_of(shape["sausage"], z)[0])))), z, 1, out)

    for i, (x, z) in enumerate(path):
        (x0, z0), (x1, z1) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        long = math.hypot(x1 - x0, z1 - z0)
        nx, nz = -(z1 - z0) / long, (x1 - x0) / long
        thick = .6 if i in (0, len(path) - 1) else 1
        for k, (by, out) in enumerate(((-.021, -.006), (-.012, .013), (.012, .013), (.021, -.006))):
            add(f"mustard{i}_{k}", on_front(x + nx * by * thick, z + nz * by * thick, out))
    for i in range(len(path) - 1):
        core = on_front((path[i][0] + path[i + 1][0]) / 2, (path[i][1] + path[i + 1][1]) / 2, -.03)
        for k in range(3):
            cloth.face([f"mustard{i}_{k}", f"mustard{i}_{k + 1}", f"mustard{i + 1}_{k + 1}", f"mustard{i + 1}_{k}"], MUSTARD, core)
    for i in (0, len(path) - 1):
        cloth.face([f"mustard{i}_{k}" for k in range(4)], MUSTARD, on_front(*path[1 if i == 0 else -2], 0))
    leaves = int((top - hem - .13) / .030)
    for i in range(leaves + 1):
        z = hem + .035 + (top - hem - .13) * i / leaves
        inner_, lip = bun(z)[0], bun(z)[1]
        bump = .010 if i % 2 else -.004
        for k, (t, out) in enumerate(((-.25, -.020), (.25, .020 + bump), (.72, .024 - bump), (1.12, -.014))):
            at = inner_.lerp(lip, t)
            add(f"leaf{i}_{k}", (-at.x - (.005 if i % 3 else -.004) * (k == 2), at.y + out, z))
    for i in range(leaves):
        for k in range(3):
            q = [f"leaf{i}_{k}", f"leaf{i}_{k + 1}", f"leaf{i + 1}_{k + 1}", f"leaf{i + 1}_{k}"]
            q = q if i % 2 else q[1:] + q[:1]
            for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                middle = sum((cloth.points[n] for n in f), Vector()) / 3
                cloth.face(f, LETTUCE, middle - Vector((0, 1, 0)))

    def paint(p, n, stuff):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (x, y, z))
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        knot = (z > crown + .004) | (z < bottom - .004)
        # Shiny red cloth: a long soft highlight on one side, darker where it curves away.
        lit = n[:, 0] * -.45 + n[:, 1] * .80 + n[:, 2] * .40
        red = np.select([lit > .93, lit > .60, lit > .05], [4, 3, 2], 1)
        gleam = (np.abs(n[:, 0] + .62) < .055) & (n[:, 1] > .3) & (np.abs(n[:, 2]) < .5) & (z < low)
        red = np.where(gleam & (chance(np.floor(row / 9), 3) > .18), 5, red)
        angle = np.degrees(np.arctan2(x, y - .05))
        red = np.where(knot, np.where(np.mod(np.floor(angle / 18), 2) == 0, 3, 1), red)
        # Toasted: darkest at the back, paler towards the lips, and a seam down the middle.
        toast = np.select([y > .09, y > -.02, y > -.13], [4, 3, 2], 2) + (n[:, 2] > .5) - (n[:, 2] < -.4)
        mottled = chance(np.floor(column / 3) + np.floor(deep / 3) * 7, np.floor(row / 4))
        toast = np.where(mottled > .90, toast - 1, toast)
        toast = np.where((np.abs(x) < .006) & (y < 0), 0, toast)
        toast = np.where((y < 0) & (np.abs(np.abs(x) - .010) < .004), 1, toast)
        crumb = 2 - (chance(np.floor((column + deep) / 2), np.floor(row / 2)) > .86) - (n[:, 1] < .2)
        yellow = np.select([n[:, 2] > .45, n[:, 2] < -.35], [3, 1], 2)
        yellow = np.where(n[:, 1] < .3, np.minimum(yellow, 1), yellow)
        green = 2 + (n[:, 2] > .30) - (n[:, 2] < -.30)
        vein = chance(np.floor(row / 2), np.floor(column / 2))
        green = np.where(vein > .82, green + 1, np.where(vein < .12, green - 1, green))
        cloth_ = 1 + (n[:, 2] > .15) + (n[:, 1] > .8) - (n[:, 2] < -.35)
        shoe = np.where(z < .022, 0, 2 + (n[:, 2] > .5) - (n[:, 1] < -.5))
        return dye(HOT_DOG, np.select(
            [stuff == SAUSAGE, stuff == BUN, stuff == CRUMB, stuff == MUSTARD, stuff == LETTUCE, stuff == BLACK, stuff == SHOE],
            [np.clip(red, 0, 5), 6 + np.clip(toast, 0, 4), 11 + np.clip(crumb, 0, 2), 14 + np.clip(yellow, 0, 3), 18 + np.clip(green, 0, 3), 22 + np.clip(cloth_, 0, 3), (14 if shape.get("yellow_shoes") else 22) + np.clip(shoe, 0, 3)], 26))

    return cloth.result(paint, exact=True)


def tight_sleeves(cloth, stuff, top=1.56, thick=.007):
    """A shirt of their own skin from this height down to the wrists, let out a little. Only what a costume without sleeves can show."""
    body.build()  # Its polygons all face outwards.
    called = {tuple(round(v, 4) for v in body.verts[i]): name for name, i in body.points.items()}
    skip, normals, own = {"head", "hips", "thigh", "hand", "fingers", "tips", "thumb"}, {}, []
    for part in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Legs"]:
        for polygon in part.data.polygons:
            names = [called.get(tuple(round(v, 4) for v in part.data.vertices[v].co)) for v in polygon.vertices]
            if None in names or max(body.verts[body.points[n]].z for n in names) > top or any(sum(w for bone, w in body.weights[body.points[n]].items() if bone in skip) > .7 for n in names):
                continue
            own.append((names, polygon.center - polygon.normal))
            for n in names:
                normals[n] = normals.get(n, Vector()) + polygon.normal
    for n, out in normals.items():
        was = body.verts[body.points[n]]
        at = was + out.normalized() * thick
        cloth.add(f"shirt_{n}", (0 if was.x == 0 else max(at.x, .001), at.y, at.z), body.weights[body.points[n]])
    for names, inside in own:
        cloth.face([f"shirt_{n}" for n in names], stuff, inside)


def hot_dog_limbs(cloth, stuff, shoe):
    """The black shirt, trousers and shoes that he wears under it: the linen pants, and his own skin for the sleeves."""
    tight_sleeves(cloth, stuff)
    points, polygons, _, leather, weights, *_ = linen_pants()
    for i, at in enumerate(points):
        cloth.add(f"pants{i}", at, weights[i])
    for f, boot in zip(polygons, leather):
        cloth.polygons.append([f"pants{i}" for i in f])
        cloth.stuff.append(shoe if boot else stuff)


# The northern outfits, his and hers: what both are made with, and his.
PIG_PINK = ["7d4145", "a15c5e", "c37d7c", "d99693", "e8ada8", "f2c3bc"]
PIG_TONES = PIG_PINK + ["8c484c", "ad6263", "c67a79"] + ["c9938a", "dfb0a4", "edc8bb", "f6dacd"] + ["241a1b", "3a2a2a", "54403d", "715751"] + ["9a9fa5", "d6d9db"] + ["f6efe6"]  # Plush, its darker lining, the belly, hooves and eyes, the zip, a glint.
# Every length is in metres. trunk_rings: below the ribs, the height of each ring, and how far it is off the skin in front, at the side and behind. legs: the height of each
# ring, its middle, how far it is off the skin, and what holds it. hoof: height, middle, half its width, front and back. hood: height, half its width, front and back.
HIS_PIG = HIS_HOODIE | dict(
    trunk_rings=(("belly", 1.110, .056, .050, .040), ("belt", 1.000, .068, .056, .042), ("seat", .920, .052, .042, .046), ("hem", .860, .040, .034, .044)),
    legs=((.770, .112, .004, .032, body.THIGH), (.670, .121, .002, .032, body.THIGH), (.570, .135, .001, .032, body.THIGH), (.508, .141, .000, .032, None), (.440, .145, -.020, .034, body.SHIN), (.340, .152, -.048, .034, body.SHIN),
          (.245, .161, -.048, .046, body.SHIN), (.190, .168, -.046, .062, body.SHIN), (.160, .171, -.045, .040, body.SHIN), (.128, .172, -.040, .046, body.SHIN)),
    crotch=.775, ground=0, splay=.10, hoof=((0, .184, .070, .208, -.130), (.018, .184, .078, .216, -.138), (.060, .184, .078, .208, -.138), (.100, .182, .072, .150, -.130), (.135, .176, .062, .060, -.118), (.165, .171, .052, .020, -.104)),
    hooded=((1.545, .128, .142, -.134), (1.600, .143, .152, -.146), (1.660, .149, .153, -.150), (1.730, .145, .150, -.146), (1.782, .126, .132, -.128), (1.818, .094, .096, -.096), (1.839, .055, .055, -.058), (1.846, .018, .020, -.022)),
    opening=(1.548, 1.738, .086), nod=(1.500, 1.570), face_deep=.085, snout=(1.797, .060, .040, .026), eyes=(50, 1.806, .0225), cheeks=(58, 1.640, .024), ears=(Vector((.000, -.022, 1.802)), 1.2), tail=(.985, 1.0),
    neck=[((0, 0.15, 1.425), {"chest": 1}), ((0.06, 0.14, 1.436), {"chest": 1}), ((0.108, 0.07, 1.492), {"chest": 1}), ((0.146, -0.011, 1.526), {"chest": 1}), ((0.108, -0.118, 1.508), {"chest": 1}), ((0, -0.138, 1.484), {"chest": 1})],
    belly_patch=(1.075, .115, .165), zipper=(.900, 1.416), cuffs=(.172, 0))


def plush_suit(cloth, shape, stuffs):
    """What the plush onesies share: the right half of a loose suit in one piece, its soft feet, and a hood with a padded round opening.
    shape: like HIS_PIG. stuffs: what it is made of: the suit, its sleeves, cuffs, lining, hood, the roll round the opening and the feet.
    Returns on_hood(), the middle of the hood, the middles of the rings of the legs, the rows of the trunk and the edge of the opening."""
    PLUSH, SLEEVE, CUFF, LINING, HOOD, RIM, HOOF = stuffs
    # The body without its arms, to lie the cloth on.
    body.build()
    spots, skin_faces = [], []
    for part in [o for o in bpy.data.objects if o.type == "MESH"]:
        arm = {g.index for g in part.vertex_groups if g.name.startswith(("upper_arm", "shoulder", "elbow", "forearm", "hand", "fingers", "tips", "thumb"))}
        for polygon in part.data.polygons:
            if not any(g.group in arm and g.weight > .4 for v in polygon.vertices for g in part.data.vertices[v].groups):
                skin_faces.append([len(spots) + k for k in range(len(polygon.vertices))])
                spots += [part.data.vertices[v].co.copy() for v in polygon.vertices]
    skin = BVHTree.FromPolygons(spots, skin_faces)

    def off_skin(centre, turn, out):
        """Away from this spot, `turn` degrees round from the front to the outside, until this far off the skin."""
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        return centre + way * ((skin.ray_cast(centre, way)[3] or .05) + out)

    rows = {"ribs": shape["rows"]["ribs"]}  # The armpits are in the way there.
    held = {"belly": [{"spine": .9, "hips": .1}] * 7, "belt": [{"spine": .35, "hips": .65}] * 7,
            "seat": [RIDER_SHARE(x) for x in (0, .08, .11, .10, .11, .08, 0)], "hem": [RIDER_SHARE(x) for x in (0, .30, .42, .42, .42, .30, 0)]}
    for name, z, front, side, back in shape["trunk_rings"]:
        row = []
        for i in range(7):
            out = np.interp(i, (0, 3, 6), (front, side, back))
            centre, way = Vector((.002, .005, z)), Vector((math.sin(math.radians(i * 30)), math.cos(math.radians(i * 30)), 0))
            at = skin.ray_cast(centre + way * .6, -way)[0] + way * float(out)  # From outside, or it would find the gap between the legs.
            row.append((0 if i in (0, 6) else at.x, at.y))
        rows[name] = (z, row, held[name])
    baggy_top(cloth, shape | dict(rows=rows, shirt=True), PLUSH, SLEEVE, PLUSH, CUFF, LINING)
    for _ in range(2 if "rounded" in shape else 0):
        cloth.round_off(shape["rounded"])

    # The legs go on from the trunk, with a gusset between them.
    turns = (-28, 14, 52, 90, 128, 166, 208, 242, 298)
    names = [f"hem{i}" for i in range(7)]
    low = shape["crotch"]
    for name, y in (("gusset0", .035), ("gusset1", -.045)):
        cloth.add(name, (0, y, low + .012), body.HIPS)
    middles = []
    for r, (z, x, y, out, holds) in enumerate(shape["legs"]):
        middle = Vector((x, y, z))
        middles.append(middle)
        for k, turn in enumerate(turns):
            at = off_skin(middle, turn, out)
            holder = holds or (body.KNEECAP if k in (0, 1, 2) else body.KNEE_CREASE if k in (4, 5, 6, 7) else body.KNEE_CORNER)
            cloth.add(f"leg{r}_{k}", (max(at.x, .006), at.y, at.z), holder)
    for i in range(6):
        cloth.face([f"hem{i}", f"hem{i + 1}", f"leg0_{i + 1}", f"leg0_{i}"], PLUSH, (.05, 0, low + .10))
    for f in (["hem0", "gusset0", "leg0_8", "leg0_0"], ["gusset0", "gusset1", "leg0_7", "leg0_8"], ["gusset1", "hem6", "leg0_6", "leg0_7"]):
        cloth.face(f, PLUSH, (.06, 0, low + .12))
    for r in range(len(middles) - 1):
        for k in range(9):
            d = (k + 1) % 9
            cloth.face([f"leg{r}_{k}", f"leg{r}_{d}", f"leg{r + 1}_{d}", f"leg{r + 1}_{k}"], CUFF if r == len(middles) - 2 else PLUSH, (middles[r] + middles[r + 1]) / 2)
    ankle = len(middles) - 1
    for k in range(9):  # Turned in over the hooves.
        cloth.add(f"turned{k}", cloth.points[f"leg{ankle}_{k}"].lerp(middles[-1], .35) + Vector((0, 0, .016)), body.SHIN)
    for k in range(9):
        d = (k + 1) % 9
        cloth.face([f"leg{ankle}_{k}", f"leg{ankle}_{d}", f"turned{d}", f"turned{k}"], LINING, middles[-1] + Vector((0, 0, .2)))

    # Soft hooves, split in front.
    COUNT = 16
    hoof = shape["hoof"]
    for r, (h, x, wide, front, back) in enumerate(hoof):
        centre = (front + back) / 2
        for k in range(COUNT):
            s, c = math.sin(math.tau * k / COUNT), math.cos(math.tau * k / COUNT)
            size = (abs(s) ** 2.5 + abs(c) ** 2.5) ** (-1 / 2.5)
            y = centre + c * size * (front - centre) - (.040 * shape.get("cleft", 1) if k == 0 and r < 3 else .018 * shape.get("cleft", 1) if k == 0 and r == 3 else 0)
            cloth.add(f"hoof{r}_{k}", (x + s * size * wide + shape["splay"] * (y - centre) * (r < 4), y, shape["ground"] + h), body.FOOT if r < 4 else {"foot": .5, "shin": .5} if r == 4 else body.SHIN)
    for r in range(len(hoof) - 1):
        for k in range(COUNT):
            d = (k + 1) % COUNT
            y = float(np.clip((cloth.points[f"hoof{r}_{k}"].y + cloth.points[f"hoof{r}_{d}"].y) / 2, hoof[r + 1][4] + .05, hoof[r + 1][3] - .05))
            cloth.face([f"hoof{r}_{k}", f"hoof{r}_{d}", f"hoof{r + 1}_{d}", f"hoof{r + 1}_{k}"], HOOF, (hoof[r][1], y, shape["ground"] + hoof[r][0] - .01))
    cloth.face([f"hoof0_{k}" for k in range(COUNT)], HOOF, (hoof[0][1], .03, .1))

    # The hood, tucked into the neck, with a round opening for the face.
    hooded, (chin, brow, cheek) = shape["hooded"], shape["opening"]
    size_of = lambda z: [float(np.interp(z, [r[0] for r in hooded], [r[k] for r in hooded])) for k in (1, 2, 3)]

    def on_hood(turn, z, out=0.0):
        wide, front, back = size_of(z)
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        centre = (front + back) / 2
        size = (abs(s) ** 2.3 + abs(c) ** 2.3) ** (-1 / 2.3)
        return Vector((0 if turn in (0, 180) else s * size * (wide + out), centre + c * size * ((front - back) / 2 + out), z))

    def nodding(z):
        nod = float(np.interp(z, shape["nod"], (0, 1)))
        return {bone: w for bone, w in (("chest", 1 - nod), ("head", nod)) if w > .001}

    half = (brow - chin) / 2
    holes = [(chin + brow) / 2 + half * t for t in (-1, -.90, -.60, 0, .60, .90, 1)]
    levels = sorted([z for z, *_ in hooded if z > brow + .012] + holes)
    edge_turn = []
    for z in levels:
        t = min(abs(z - (chin + brow) / 2) / half, 1)
        target, turn = cheek * (1 - t ** 2.3) ** (1 / 2.3) if t < .999 else 0, 0
        while target and on_hood(turn, z).x < target:
            turn += .5
        edge_turn.append(turn)
    COLUMNS = 11
    neck = [cloth.points[f"neck{k}"] for k in range(6)]
    for c in range(COLUMNS):  # It starts right on the collar, on the body.
        t = c / (COLUMNS - 1) * 5
        at = neck[int(t)].lerp(neck[min(int(t) + 1, 5)], t - int(t))
        cloth.add(f"tuck{c}", at, {"chest": 1})
    around = [cloth.points[f"tuck{c}"] for c in range(COLUMNS)]
    shares = [math.atan2(at.x, at.y - shape["middle"]) / math.pi for at in around]  # So that the columns run straight up from the collar.
    for r, z in enumerate(levels):
        for c in range(COLUMNS):
            turn = edge_turn[r] + (180 - edge_turn[r]) * (c and shares[c])
            at = on_hood(turn if c < COLUMNS - 1 else 180, z)
            at.z += max(0, around[c].z + .035 - chin) * max(0, 1 - (z - chin) / (half * 1.2))  # Higher over the shoulders, so that the curve has room there.
            cloth.add(f"hood{r}_{c}", at, nodding(z))
    drape = ["tuck", "drape0_", "drape1_", "drape2_", "hood0_"]  # From there it curves up into the hood, without a step.
    for c in range(COLUMNS):
        low_, high_ = cloth.points[f"tuck{c}"], cloth.points[f"hood0_{c}"]
        bend = high_.lerp(low_, .12)
        bend.z = low_.z + .30 * (high_.z - low_.z)
        for name, t in zip(drape[1:4], (.28, .55, .80)):
            nod = cloth.weights[f"hood0_{c}"].get("head", 0) * t
            cloth.add(f"{name}{c}", low_.lerp(bend, t).lerp(bend.lerp(high_, t), t), {"chest": 1 - nod, "head": nod})
    axis = (size_of(1.0 * chin)[1] + size_of(chin)[2]) / 2
    core = lambda z: Vector((0, axis, z))
    for c in range(COLUMNS - 1):
        for below, above in zip(drape, drape[1:]):
            cloth.polygons.append([f"{above}{c}", f"{above}{c + 1}", f"{below}{c + 1}", f"{below}{c}"])  # Outwards, though some lean out and some lie almost flat.
            cloth.stuff.append(HOOD)
        for r in range(len(levels) - 1):
            cloth.face([f"hood{r}_{c}", f"hood{r}_{c + 1}", f"hood{r + 1}_{c + 1}", f"hood{r + 1}_{c}"], HOOD, core(min((levels[r] + levels[r + 1]) / 2, brow)))
    top = len(levels) - 1
    cloth.add("crown", (0, axis, levels[-1] + .004), body.HEAD)
    for c in range(COLUMNS - 1):
        cloth.face([f"hood{top}_{c}", f"hood{top}_{c + 1}", "crown"], HOOD, core(brow))
    # A soft roll round the opening, and the lining behind it.
    first, last = levels.index(holes[0]), levels.index(holes[-1])
    hole = core((chin + brow) / 2)
    opening = []
    for r in range(first, last + 1):
        at = cloth.points[f"hood{r}_0"]
        away = Vector((at.x, 0, at.z - hole.z)).normalized()
        opening.append(at)
        for name, out, ahead in (("roll0", .014, -.002), ("roll1", .010, .010), ("roll2", -.004, .008), ("roll3", -.007, -.008), ("roll4", -.024, -shape["face_deep"])):
            spot = at + away * out + Vector((0, ahead, 0))
            cloth.add(f"{name}_{r}", (0 if r in (first, last) else max(spot.x, .001), spot.y, spot.z), cloth.weights[f"hood{r}_0"] if r in (first, last) else nodding(at.z))
    for r in range(first, last):
        q = (cloth.points[f"roll0_{r}"] + cloth.points[f"roll0_{r + 1}"] + cloth.points[f"roll3_{r}"] + cloth.points[f"roll3_{r + 1}"]) / 4
        for k in range(3):
            cloth.face([f"roll{k}_{r}", f"roll{k}_{r + 1}", f"roll{k + 1}_{r + 1}", f"roll{k + 1}_{r}"], RIM, q - Vector((0, .004, 0)))
        cloth.face([f"roll3_{r}", f"roll3_{r + 1}", f"roll4_{r + 1}", f"roll4_{r}"], LINING, Vector((0, q.y, hole.z)), True)
    return on_hood, axis, middles, rows, opening


def pig_onesie(shape=HIS_PIG):
    """A plush pig worn alone: one piece from a sewn hood with floppy ears, button eyes and a felt snout down to hooves, with a zip, a pale belly and a curly tail.
    shape: everything that depends on the body, as in HIS_PIG above, and HER_PIG in build_cosmetics_female.py."""
    cloth = Cloth()
    PLUSH, SLEEVE, CUFF, LINING, HOOD, RIM, SNOUT, EYE, EAR, INNER_EAR, HOOF, TAIL = range(12)
    on_hood, axis, middles, rows, opening = plush_suit(cloth, shape, (PLUSH, SLEEVE, CUFF, LINING, HOOD, RIM, HOOF))
    hooded = shape["hooded"]

    # A flat, padded felt snout over the brow, and big buttons for eyes.
    high, wide, tall, long = shape["snout"]
    base = on_hood(0, high)  # It leans back with the slope of the hood there.
    upward = (on_hood(0, high + .010) - on_hood(0, high - .010)).normalized().lerp(Vector((0, 0, 1)), .35).normalized()
    outward = Vector((0, upward.z, -upward.y))
    on_snout = lambda across, rise, ahead: base + Vector((across, 0, 0)) + upward * rise + outward * ahead
    for r, (ahead, size) in enumerate(((-.022, 1.0), (long * .40, 1.04), (long * .85, .98), (long, .84))):
        for c in range(9):
            a = math.pi * c / 8
            cloth.add(f"snout{r}_{c}", on_snout(0 if c in (0, 8) else math.sin(a) * wide * size, math.cos(a) * tall * size, ahead), body.HEAD)
    for r in range(3):
        for c in range(8):
            cloth.face([f"snout{r}_{c}", f"snout{r}_{c + 1}", f"snout{r + 1}_{c + 1}", f"snout{r + 1}_{c}"], SNOUT, on_snout(0, 0, long / 3))
    cloth.face([f"snout3_{c}" for c in range(9)], SNOUT, on_snout(0, 0, -.03))
    turn, z, round_ = shape["eyes"]
    eye = on_hood(turn, z)
    out = (eye - Vector((0, axis, z - .035))).normalized()
    along = out.cross(Vector((0, 0, 1))).normalized()
    up = along.cross(out)
    for r, (size, lift) in enumerate(((.92, -.008), (1.0, .006), (.90, .009), (.72, .0065))):
        for c in range(10):
            a = math.tau * (c + .5) / 10
            cloth.add(f"eye{r}_{c}", eye + (along * math.cos(a) + up * math.sin(a)) * round_ * size + out * lift, body.HEAD)
    for r in range(3):
        for c in range(10):
            d = (c + 1) % 10
            cloth.face([f"eye{r}_{c}", f"eye{r}_{d}", f"eye{r + 1}_{d}", f"eye{r + 1}_{c}"], EYE, eye - out * .03)
    cloth.face([f"eye3_{c}" for c in range(10)], EYE, eye - out * .03)

    # Floppy felt ears: two pieces sewn together round the edge, that fold over forwards under their own weight.
    root, scale = shape["ears"]
    across = Vector((.046, -.006, -.020)) * scale
    ear = [(Vector(at) * scale + root, size) for at, size in (((.070, -.004, -.040), 1.0), ((.082, -.004, .002), 1.14), ((.094, .004, .034), 1.10), ((.106, .024, .047), .96), ((.117, .048, .034), .74), ((.125, .064, .006), .44), ((.128, .070, -.010), .16))]
    sewn = [[], []]
    for r, (at, size) in enumerate(ear):
        way = (ear[min(r + 1, len(ear) - 1)][0] - ear[max(r - 1, 0)][0]).normalized()
        facing = way.cross(across).normalized()
        facing = facing if r or facing.y > 0 else -facing
        puff = .0075 * scale * min(1, size + .2)
        for k, (side, by) in enumerate(((-1, 0), (-.62, 1), (.62, 1), (1, 0), (.62, -1), (-.62, -1))):
            cloth.add(f"ear{r}_{k}", at + across * side * size + facing * by * puff, body.HEAD)
        sewn[0].append(cloth.points[f"ear{r}_5"].lerp(cloth.points[f"ear{r}_0"], .15))
        sewn[1].append(cloth.points[f"ear{r}_4"].lerp(cloth.points[f"ear{r}_3"], .15))
    for r in range(len(ear) - 1):
        for k in range(6):
            d = (k + 1) % 6
            cloth.face([f"ear{r}_{k}", f"ear{r}_{d}", f"ear{r + 1}_{d}", f"ear{r + 1}_{k}"], INNER_EAR if k < 3 else EAR, (ear[r][0] + ear[r + 1][0]) / 2)
    cloth.face([f"ear{len(ear) - 1}_{k}" for k in range(6)], EAR, ear[-2][0])
    # Thick thread: round the snout, the face, the ears and the cheeks, and along the seams of the hood.
    threads = []
    patchwork_stitches(threads, [on_snout(math.sin(a) * wide * .82, math.cos(a) * tall * .82, long) for a in np.linspace(.12, math.pi - .12, 13)], 5, .013)
    for line in sewn:
        patchwork_stitches(threads, line, 7, .013)
    turn, z, cheek_size = shape["cheeks"]
    blush = on_hood(turn, z)
    patchwork_stitches(threads, [on_hood(94, z) for z in np.linspace(hooded[1][0] + .01, shape["eyes"][1] - .03, 12)], 9, .014)
    cloth.mirror()

    # The tail: a curl that starts on the seat.
    z, scale = shape["tail"]
    start = min((cloth.points[f"{name}6"] for name in rows), key=lambda at: abs(at.z - z)).y
    path = [Vector((0, start + .012, z))]
    for k in range(15):
        a, t = math.tau * 1.45 * k / 14, k / 14
        path.append(Vector((math.sin(a) * .030 * scale, start - .020 - .085 * t * scale, z + .006 + (.030 - math.cos(a) * .030) * scale)))
    for k, at in enumerate(path):
        way = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        one = way.cross(Vector((0, 1, .2))).normalized()
        two = way.cross(one)
        thick = float(np.interp(k, (0, len(path) - 3, len(path) - 1), (.0150, .0120, .006))) * scale
        for c in range(6):
            a = math.tau * c / 6
            cloth.add(f"tail{k}_{c}", at + (one * math.cos(a) + two * math.sin(a)) * thick, body.HIPS)
    for k in range(len(path) - 1):
        for c in range(6):
            d = (c + 1) % 6
            cloth.face([f"tail{k}_{c}", f"tail{k}_{d}", f"tail{k + 1}_{d}", f"tail{k + 1}_{c}"], TAIL, (path[k] + path[k + 1]) / 2)
    cloth.face([f"tail{len(path) - 1}_{c}" for c in range(6)], TAIL, path[-2])

    seams = {name: [(cloth.points[f"{name}{i}"], cloth.points[f"{name}{i + 1}"]) for i in range(5)] for name in ("neck",)}
    rim_line = list(zip(opening, opening[1:]))
    leg_line = [(m.z, m.x, m.y) for m in reversed(middles)]
    wrist = cloth.points["cuffp"].lerp(cloth.points["cuffs"], .5)

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        q = np.stack([side, forward, z], 1)
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        noise = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = (n[:, 2] > .42).astype(int) - (n[:, 2] < -.30)
        # Plush: one calm pink, with a few soft tufts.
        plush = 3 + shade
        tuft = noise(np.floor((round_ + 2 * np.mod(np.floor(row / 2), 2)) / 3), np.floor(row / 2))
        plush = np.where(tuft > .982, plush + 1, plush)
        tone = plush
        torso = z > shape["crotch"]
        for lines, where in zip(shape["creases"], (front & torso, back & torso)):
            tone = np.where(slashes(q, where, lines, .0044), 2, tone)
        x, y = (np.interp(z, [m[0] for m in leg_line], [m[k] for m in leg_line]) for k in (1, 2))
        knee = slashes(np.stack([side - x, forward, z], 1), back, (((-.045, .525), (.040, .508)), ((-.035, .492), (.045, .478))), .0042) | slashes(np.stack([side - x, forward, z], 1), front, (((-.060, .775), (.010, .745)), ((.060, .545), (.015, .530)), ((-.055, .300), (.005, .280))), .0042)
        tone = np.where(knee & (z < .80), 2, tone)
        # A seam down the back and the seat, and a pale belly with the zip down the middle.
        tone = np.where(back & (column == 0) & (z < shape["neck"][-1][0][2]), 1, tone)
        middle, half_wide, half_tall = shape["belly_patch"]
        far = np.hypot(side / half_wide, (z - middle) / half_tall)
        patch = front & (far < 1)
        tone = np.where(patch, 11 + shade + (tuft > .982), tone)
        tone = np.where(front & (np.abs(far - 1) < .0052 / half_wide), np.where(np.mod(np.floor(np.arctan2(z - middle, side) * 16), 2) == 0, 1, 2), tone)
        low, high = shape["zipper"]
        zip_ = (n[:, 1] > .1) & (z > low) & (z < high)
        tone = np.where(zip_ & (column <= 2), 7, tone)
        tone = np.where(zip_ & (column == 0), 17 + (np.mod(row, 2) == 0), tone)
        tone = np.where((n[:, 1] > .1) & (column <= 1) & (np.abs(z - high + .020) < .016), 18 - (z < high - .030), tone)
        arm = plush
        for high_, slant in shape["folds"][::2]:
            bend = z - high_ - slant * (side - wrist.x) - .3 * (forward - wrist.y)
            arm = np.where(np.abs(bend) < .0042, 2, arm)
        rib = np.where(np.mod(round_, 3) == 0, 1, 2) + (n[:, 2] > .5)
        sewn_ = plate_edge(q, threads) < .0046
        hood = 3 + shade
        hood = np.where((column == 0) & (back | (n[:, 2] > .5)) & (z > shape["opening"][1]), 2, hood)
        puff = np.linalg.norm(q - np.array(blush), axis=1)
        hood = np.where(puff < cheek_size, 8, hood)
        hood = np.where(sewn_, 6, hood)
        rolled = 4 + (n[:, 2] > .4) - (n[:, 2] < -.4)
        lining = 7 - (plate_edge(q, rim_line) > .05)
        snout = 4 + shade
        up_, across_, padded = (q - np.array(base)) @ np.array(upward), side, n @ np.array(outward) > .9
        nostril = padded & ((((across_ - .30 * wide) / (.13 * wide)) ** 2 + (up_ / (.30 * tall)) ** 2) < 1)
        snout = np.where(padded, 10, 9 + (n[:, 2] > -.2))
        snout = np.where(nostril | (sewn_ & padded), 6, snout)  # Embroidered.
        off = q - np.array(eye)
        u, v = off @ np.array(along), off @ np.array(up)
        eyes = np.where(np.hypot(u, v) > round_ * .74, 13, 14)
        eyes = np.where((np.minimum(np.abs(u), np.abs(v)) < .0040) & (np.hypot(u, v) < round_ * .50), 1, eyes)  # Sewn on with a cross.
        hooves = 14 + (n[:, 2] > .30) + (n[:, 2] > .75) - (n[:, 2] < -.4)
        hooves = np.where(z < shape["ground"] + .018, 13, hooves)
        hooves = np.where((z - shape["ground"] > .018) & (z - shape["ground"] < .027), 15, hooves)
        foot_x = shape["hoof"][0][1] + shape["splay"] * (forward - .04)
        hooves = np.where((np.abs(side - foot_x) < .0052) & (forward > .05) & (z - shape["ground"] < .125), 13, hooves)
        tail = np.where(noise(np.floor(forward * 80), 1) > .6, 3, 4) + (n[:, 2] > .5) - (n[:, 2] < -.5)
        ear = np.where(sewn_, 6, 3 + (n[:, 2] > .42) - (n[:, 2] < -.5))
        return dye(PIG_TONES, np.select(
            [stuff == SLEEVE, stuff == CUFF, stuff == LINING, stuff == HOOD, stuff == RIM, stuff == SNOUT, stuff == EYE, stuff == EAR, stuff == INNER_EAR, stuff == HOOF, stuff == TAIL],
            [arm, rib, lining, hood, rolled, snout, eyes, ear, np.full(len(p), 8), hooves, tail], tone))

    return cloth.result(paint, exact=True)


NORTH_FUR = ["6f6558", "93887a", "b2a796", "cac1b0", "dcd5c6", "ebe6da"]
NORTH_HIDE = ["1d1411", "2d201b", "3f2e27", "513c33", "644d41"]  # His sleeve, coat and cape.
NORTH_LEATHER = ["1b0f0a", "301b13", "48291c", "603a28", "7b523a"]  # Belts, straps and boots, his and hers.
NORTH_STEEL = ["3a3d41", "6a6f75", "9a9fa5", "cacdd0"]
NORTH_CREAM = ["72684f", "8e8369", "a89d82", "bdb298", "cbc1a9", "d6cdb8"]
NORTH_WOOL = ["0d1013", "15191d", "1e2328", "282e34", "333a41"]  # His trousers.
# Black wolf with oxblood hide, brown bear with moss green hide and brass, and grey wolf with dusk blue hide. Hers match, in this order.
NORTH_BLACK_LEATHER, NORTH_BRASS = ["0b0a0b", "19171a", "29262a", "39353a", "4d484e"], ["4a3518", "7a5b2a", "a58345", "cfb06f"]
NORTH_TAN_LEATHER = ["23160b", "3d2814", "5a3d20", "75522d", "916b3f"]
COLORS |= {name: (None, [
    {"NORTH_FUR": ["131215", "1f1d21", "2d2a2f", "3c393f", "4e4a50", "66616a"], "NORTH_HIDE": ["1f0809", "340f11", "4b181a", "622426", "7a3434"], "NORTH_LEATHER": NORTH_BLACK_LEATHER, "NORTH_WOOL": ["0c0b0c", "151315", "1f1c1f", "2a262a", "363136"]},
    {"NORTH_FUR": ["2a1a10", "40291a", "583a25", "714d33", "8b6344", "a67d5a"], "NORTH_HIDE": ["12170d", "1e2616", "2d3820", "3d4b2c", "50603b"], "NORTH_LEATHER": NORTH_TAN_LEATHER, "NORTH_STEEL": NORTH_BRASS, "NORTH_WOOL": ["17110c", "241b14", "33271d", "433427", "544333"]},
    {"NORTH_FUR": ["3c4147", "555b62", "70767d", "8b9197", "a6abaf", "c3c6c8"], "NORTH_HIDE": ["10131d", "1b2030", "282f45", "37405b", "495372"], "NORTH_LEATHER": ["14100f", "241d1b", "372d2a", "4b3f3a", "62544d"], "NORTH_WOOL": ["101013", "19191d", "242429", "303036", "3d3d44"]},
]) for name in ("northern_furs", "northern_boots")}


class Tufts:
    """Locks of fur: pointed, low pyramids that lie on something. Remembers where they are, to paint them from root to tip."""

    def __init__(self, cloth, stuff):
        self.cloth, self.stuff, self.count, self.spots = cloth, stuff, 0, []

    def add(self, at, way, out, held, long=.055, wide=.020, lift=.014, sway=0.0):
        """way: where it points. out: away from what it lies on."""
        cloth, name, chance = self.cloth, f"tuft{self.count}_", lambda seed: math.modf(abs(math.sin(self.count * 12.9898 + seed * 78.233) * 43758.5453))[0]
        self.count += 1
        out = Vector(out).normalized()
        way = (Vector(way) - out * Vector(way).dot(out)).normalized()
        side = way.cross(out)
        way = (way + side * (chance(1) - .5) * .7).normalized()
        side = way.cross(out)
        long, wide, lift = long * (.75 + .5 * chance(2)), wide * (.8 + .4 * chance(3)), lift * (.8 + .5 * chance(4))
        at = Vector(at) - out * .004
        for key, spot in (("a", at - side * wide), ("b", at + side * wide), ("top", at + way * long * .30 + out * (lift + .004)), ("tip", at + way * long + out * (lift * .45 + .004))):
            cloth.add(name + key, spot, held, sway)
        below = at + way * long * .4 - out * .02
        for corners in ("a top tip", "top b tip", "a b top"):
            cloth.face([name + k for k in corners.split()], self.stuff, below)
        cloth.face([name + k for k in ("a", "b", "tip")], self.stuff, below, True)
        for t in np.linspace(0, 1, 6):
            self.spots.append((at + way * long * t + out * lift * (.4 + .6 * t), t, side, chance(5)))

    def tone(self, p):
        """Dark at the roots and pale at the tips, in strands."""
        tree = KDTree(len(self.spots))
        for i, spot in enumerate(self.spots):
            tree.insert(spot[0], i)
        tree.balance()
        near = [tree.find(Vector(at)) for at in p]
        which = np.array([i for _, i, _ in near])
        root, reach, side, seed = (np.array([spot[k] for spot in self.spots], float)[which] for k in range(4))
        strand = np.floor(((p - root) * side).sum(1) * DENSITY + .5)
        hair = np.modf(np.abs(np.sin(strand * 12.9898 + seed * 78.233) * 43758.5453))[0]
        return np.clip(np.floor(1.3 + reach * 2.6 + hair * 1.5), 1, 5)


def skin_weights(at, reach=.055):
    """Moves like his or her skin around here, evened out."""
    at, total = Vector(at), {}
    for v, held in zip(body.verts, body.weights):
        for sign, end in ((1, "_r"), (-1, "_l")):
            far = (Vector((v.x * sign, v.y, v.z)) - at).length
            if far < reach * 3 and not {"head", "thigh", "hand"} & set(held):
                for bone, w in body.on_side(held, end).items():
                    total[bone] = total.get(bone, 0) + w * math.exp(-(far / reach)**2)
    most = sorted(total.items(), key=lambda own: -own[1])[:4]
    return {bone: w / sum(w for _, w in most) for bone, w in most}


def sheet_of(cloth, title, rows, columns, place, held, stuff, lining, inside, sway=lambda at: 0.0):
    """A piece of cloth with two sides and an edge. place: (row, column) -> (outside, inside). held: (row, column) -> weights."""
    name = lambda r, c: f"{title}{r}_{c}"
    for r in range(rows):
        for c in range(columns):
            at, under = place(r, c)
            cloth.add(name(r, c), at, held(r, c), sway(at))
            cloth.add(name(r, c) + "_in", under, held(r, c), sway(at))
    for r in range(rows - 1):
        for c in range(columns - 1):
            quad = [name(r, c), name(r, c + 1), name(r + 1, c + 1), name(r + 1, c)]
            quad = quad if (r + c) % 2 else quad[1:] + quad[:1]
            for f in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                middle = sum((cloth.points[n] for n in f), Vector()) / 3
                cloth.face(f, stuff, inside(middle))
                cloth.face([n + "_in" for n in f], lining, inside(middle), True)
    rim = [(r, 0) for r in range(rows)] + [(rows - 1, c) for c in range(1, columns)] + [(r, columns - 1) for r in range(rows - 2, -1, -1)] + [(0, c) for c in range(columns - 2, 0, -1)]
    centre = lambda r, c: cloth.points[name(min(max(r, 1), rows - 2) if rows > 2 else r, min(max(c, 1), columns - 2))]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        cloth.face([name(*a), name(*b), name(*b) + "_in", name(*a) + "_in"], stuff, (centre(*a) + centre(*b)) / 2)


def belt(cloth, title, stuff, place, held, half, thick, count=32):
    """All the way round. place: (degrees from the front, how far up from its middle, how far out) -> spot."""
    rows = ((half + .001, -.006), (half, thick), (-half, thick), (-half - .001, -.006))
    for r, (up, out) in enumerate(rows):
        for k in range(count):
            at = place(k * 360 / count, up, out)
            cloth.add(f"{title}{r}_{k}", at, held(at))
    for r in range(3):
        for k in range(count):
            j = (k + 1) % count
            z = (cloth.points[f"{title}{r}_{k}"].z + cloth.points[f"{title}{r + 1}_{k}"].z) / 2
            cloth.face(f"{title}{r}_{k} {title}{r}_{j} {title}{r + 1}_{j} {title}{r + 1}_{k}", stuff, (0, 0, z + (-.15, 0, .15)[r]))
            if r != 1:
                line = 1 if r == 0 else 2
                cloth.edges.setdefault(stuff, []).append((cloth.points[f"{title}{line}_{k}"].copy(), cloth.points[f"{title}{line}_{j}"].copy()))


def ribbon(cloth, title, stuff, spots, held, thick=.006):
    """A strap along spots of (middle, half its width as a vector, outwards). stuff: one, or one for each length. held: one, or one for each spot."""
    for r, (at, side, out) in enumerate(spots):
        own = held[r] if isinstance(held, list) else held
        out = Vector(out).normalized()
        for key, spot in (("a", at - side), ("b", at + side), ("c", at + side - out * thick), ("d", at - side - out * thick)):
            cloth.add(f"{title}{r}{key}", spot, own)
    for r in range(len(spots) - 1):
        own = stuff[r] if isinstance(stuff, list) else stuff
        middle = (spots[r][0] + spots[r + 1][0]) / 2 - (Vector(spots[r][2]).normalized() + Vector(spots[r + 1][2]).normalized()) * thick / 4
        for a, b in ("ab", "bc", "cd", "da"):
            cloth.face(f"{title}{r}{a} {title}{r}{b} {title}{r + 1}{b} {title}{r + 1}{a}", own, middle)
        for k in "ab":
            cloth.edges.setdefault(own, []).append((cloth.points[f"{title}{r}{k}"].copy(), cloth.points[f"{title}{r + 1}{k}"].copy()))
    for r, beside in ((0, 1), (len(spots) - 1, len(spots) - 2)):
        cloth.face([f"{title}{r}{k}" for k in "abcd"], stuff[-1 if r else 0] if isinstance(stuff, list) else stuff, spots[beside][0])


def north_buckle(cloth, title, stuff, at, out, up, wide, tall, held):
    """An open steel frame with a prong, lying on a strap."""
    out = Vector(out).normalized()
    up = (Vector(up) - out * Vector(up).dot(out)).normalized()
    side, count = up.cross(out), 8
    corners = ((-1, .6), (-.7, 1), (.7, 1), (1, .6), (1, -.6), (.7, -1), (-.7, -1), (-1, -.6))
    for ring, size, lift in (("base", 1, -.006), ("rim", 1, .008), ("lip", .62, .009), ("hole", .62, -.002)):
        for i, (x, y) in enumerate(corners):
            cloth.add(f"{title}{ring}{i}", at + side * x * wide * size + up * y * tall * size + out * lift, held)
    for i in range(count):
        k = (i + 1) % count
        cloth.face(f"{title}base{i} {title}base{k} {title}rim{k} {title}rim{i}", stuff, at)
        cloth.face(f"{title}rim{i} {title}rim{k} {title}lip{k} {title}lip{i}", stuff, at - out)
        cloth.face(f"{title}lip{i} {title}lip{k} {title}hole{k} {title}hole{i}", stuff, at, True)
    for key, x, y in (("0", -.75, .10), ("1", .85, .10), ("2", .85, -.10), ("3", -.75, -.10)):
        cloth.add(f"{title}prong{key}", at + side * x * wide + up * y * tall + out * .011, held)
    cloth.face([f"{title}prong{k}" for k in range(4)], stuff, at - out)


def along(p, path):
    """How far each spot is from a line through these points, and how far along it that is."""
    best, where, start = np.full(len(p), 9.0), np.zeros(len(p)), 0.0
    for a, b in zip(path, path[1:]):
        a, b = np.array(a), np.array(b)
        t = np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
        far, long = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1), np.linalg.norm(b - a)
        where, best = np.where(far < best, start + t * long, where), np.minimum(far, best)
        start += long
    return best, where


# Two strands that cross between two lines. Its lines are two pixels thick, or it breaks up.
NORTH_KNOT = "################ ................ ##............## .###........###. ...###....###... #....######....# #....######....# ...###....###... .###........###. ##............## ................ ################".split()


def drawn(code, column, row):
    """Whether a pixel is in this drawing, which repeats sideways. Row 0 is its last line."""
    marks = np.array([[c == "#" for c in line] for line in code[::-1]])
    return marks[np.clip(row, 0, len(marks) - 1).astype(int), np.mod(column, marks.shape[1]).astype(int)] & (row >= 0) & (row < len(marks))


def north_beads(across, where, slanted=False):
    """A row of squares between two lines, 6 cm wide. slanted: for a line that runs askew, where a square on its corner looks straight."""
    off, step = np.abs(across - .029), np.abs(np.mod(where, .047) - .0235)
    bead = off + step < .0155 if slanted else np.maximum(off, step) < .0112
    return bead | (np.abs(off - .0235) < .0052)


def north_leather(p, n, edges, stitched=True):
    """Tones for thick leather: a worn edge, a groove behind it and stitches along that."""
    column, deep, rows = (np.floor(v * DENSITY + .5) for v in p.T)
    chance = np.modf(np.abs(np.sin(np.floor((column + deep) / 3) * 12.9898 + np.floor(rows / 2) * 78.233) * 43758.5453))[0]
    tone = 2 + (n[:, 2] > .45) - (n[:, 2] < -.35) - (chance > .95) + (chance < .03)
    far = plate_edge(p, edges)
    tone = np.where((far > .012) & (far < .0195) & (np.mod(column + deep + rows, 3) != 0), 3, tone) if stitched else tone
    return np.where(far < .0055, 3, np.where(far < .0115, 1, tone))


def north_steel(p, n):
    return 1 + (n[:, 2] > -.35) + ((n[:, 2] > .25) | (np.abs(n[:, 1]) > .75) & (np.mod(np.floor(p[:, 2] * DENSITY), 5) == 0))


def north_fur(p):
    """The hide that the locks grow from: short hairs that run down."""
    column, deep, row = (np.floor(v * DENSITY + .5) for v in p.T)
    chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
    hair = column + deep
    return 1 + (chance(hair, np.floor((row + 7 * chance(hair, 3)) / 7)) > .35) + (chance(np.floor(hair / 2), np.floor(row / 5)) > .55)


def arm_rings(cloth, title, rings, stuff):
    """Tubes round his or her right arm: rings of (from, to, how far between them, how far out). stuff: one for each length."""
    middles = []
    for r, (source, towards, t, by) in enumerate(rings):
        at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[towards + k]], t) for k in "pqrstv"}
        core = sum(at.values(), Vector()) / 6
        middles.append(core)
        for k, spot in at.items():
            low, high = body.weights[body.points[source + k]], body.weights[body.points[towards + k]] if towards != "arm6" else body.FORE
            held = {bone: low.get(bone, 0) * (1 - t) + high.get(bone, 0) * t for bone in {**low, **high}}
            cloth.add(f"{title}{r}{k}", spot + (spot - core).normalized() * by, {bone: w for bone, w in held.items() if w > .001})
    for r in range(len(rings) - 1):
        for a, b in zip("pqrstv", "qrstvp"):
            middle = (middles[r] + middles[r + 1]) / 2
            if (middles[r] - middles[r + 1]).length < .012:  # A rim: it faces along the arm.
                middle = middles[r] + (middles[r] - middles[r + 1]) * 8 * (1 if rings[r + 1][3] > rings[r][3] else -1)
                cloth.face(f"{title}{r}{a} {title}{r}{b} {title}{r + 1}{b} {title}{r + 1}{a}", stuff[r], middles[r] * 2 - middle)
                continue
            cloth.face(f"{title}{r}{a} {title}{r}{b} {title}{r + 1}{b} {title}{r + 1}{a}", stuff[r], middle)
    return middles


def fur_cuff(tufts, t, by, source="arm5", towards="arm6", long=.040, count=14, held=None):
    """Locks round the right arm, or the left with a minus in count, pointing to the hand."""
    at = {k: body.verts[body.points[source + k]].lerp(body.verts[body.points[towards + k]], t) for k in "pqrstv"}
    core = sum(at.values(), Vector()) / 6
    way = (sum((body.verts[body.points[towards + k]] for k in "pqrstv"), Vector()) / 6 - core).normalized()
    flip = Vector((math.copysign(1, count), 1, 1))
    for i in range(abs(count)):
        k = i * 6 / abs(count)
        a, b = "pqrstv"[int(k)], "pqrstv"[(int(k) + 1) % 6]
        spot = at[a].lerp(at[b], k % 1)
        out = (spot - core).normalized()
        tufts.add((spot + out * by) * flip, (way + out * .25) * flip, out * flip, {bone + ("_r" if count > 0 else "_l"): w for bone, w in (held or body.FORE).items()}, long, .017, .013)


def northern_furs():
    """A great fur mantle over his right shoulder and a hide cape behind it, a split coat lined with the same fur below two belts,
    and bracers with fur at both ends. Only his right arm has a sleeve. His chest and left arm are bare, so it hides nothing."""
    cloth = Cloth()
    LOCK, FUR, INSIDE, SLEEVE, WRAP, LEATHER, STEEL, CREAM, PANEL, CAPE = range(10)
    tufts = Tufts(cloth, LOCK)

    # Both forearms, then what only one arm has.
    arm_rings(cloth, "bracer", [("arm5", "arm6", *at) for at in ((.17, .004), (.172, .020), (.34, .020), (.35, .013), (.56, .014), (.78, .012), (.79, .018), (.95, .016), (.952, .004))], [FUR, FUR, FUR, WRAP, WRAP, FUR, FUR, FUR])
    cloth.mirror()
    for way in (1, -1):
        fur_cuff(tufts, .18, .020, count=16 * way, long=.050)
        fur_cuff(tufts, .76, .014, count=14 * way, long=.042)
    arm_rings(cloth, "sleeve", [("arm2", "arm2", 0, .020), ("arm2", "arm3", .55, .026), ("arm3", "arm3", 0, .026), ("arm3", "arm4", .55, .027), ("arm4", "arm4", 0, .027), ("arm4", "arm5", .5, .028), ("arm5", "arm5", 0, .027), ("arm5", "arm6", .22, .024), ("arm5", "arm6", .222, .012)], [SLEEVE] * 8)
    left = Cloth()
    left.edges = {}
    arm_rings(left, "band", [("arm3", "arm4", *at) for at in ((.10, .001), (.102, .010), (.42, .010), (.422, .001))], [LEATHER] * 3)
    for name, at in left.points.items():
        cloth.add(name, (-at.x, at.y, at.z), {bone[:-2] + "_l": w for bone, w in left.weights[name].items()})
    cloth.polygons += [list(reversed(f)) for f in left.polygons]
    cloth.stuff += left.stuff
    for r in (1, 2):
        ring = [cloth.points[f"band{r}{k}"].copy() for k in "pqrstv"]
        cloth.edges.setdefault(LEATHER, []).extend(zip(ring, ring[1:] + ring[:1]))

    # The mantle, from the belt in front over the shoulder to behind it, each row from beside his neck out to the arm.
    grid = (((.004, .156, 1.075), (.040, .160, 1.075), (.075, .154, 1.075), (.112, .134, 1.075), (.146, .094, 1.075), (.164, .020, 1.075)),
            ((.006, .176, 1.170), (.050, .184, 1.168), (.095, .178, 1.165), (.138, .154, 1.162), (.172, .108, 1.160), (.190, .030, 1.160)),
            ((.014, .188, 1.300), (.068, .204, 1.298), (.126, .202, 1.290), (.180, .178, 1.280), (.222, .142, 1.268), (.246, .106, 1.256)),
            ((.036, .156, 1.425), (.098, .182, 1.428), (.170, .178, 1.412), (.246, .146, 1.378), (.308, .104, 1.324), (.336, .072, 1.262)),
            ((.060, .084, 1.520), (.124, .100, 1.530), (.206, .092, 1.512), (.290, .070, 1.462), (.350, .042, 1.380), (.374, .024, 1.290)),
            ((.074, -.010, 1.566), (.142, -.010, 1.578), (.226, -.016, 1.556), (.310, -.022, 1.498), (.366, -.028, 1.404), (.390, -.030, 1.308)),
            ((.060, -.100, 1.556), (.124, -.120, 1.562), (.206, -.122, 1.536), (.290, -.110, 1.480), (.346, -.092, 1.392), (.368, -.082, 1.306)),
            ((.030, -.160, 1.470), (.094, -.184, 1.466), (.168, -.188, 1.444), (.242, -.172, 1.404), (.300, -.146, 1.340), (.326, -.126, 1.276)),
            ((.006, -.172, 1.360), (.066, -.192, 1.350), (.130, -.196, 1.334), (.192, -.182, 1.312), (.236, -.156, 1.284), (.256, -.134, 1.256)))
    grid = np.array(grid)

    def spline(values, t):
        """Smoothly through the rows."""
        i = min(int(t), len(values) - 2)
        a, b, c, d = (values[min(max(i + k, 0), len(values) - 1)] for k in (-1, 0, 1, 2))
        t -= i
        return b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a)))

    mantle = lambda s, t: Vector(spline(np.array([spline(row, t) for row in grid]), s))

    def facing(s, t):
        d = .05
        normal = (mantle(min(s + d, 8), t) - mantle(max(s - d, 0), t)).cross(mantle(s, min(t + d, 5)) - mantle(s, max(t - d, 0))).normalized()
        return normal if normal.dot(mantle(s, t) - Vector((.13, 0, 1.33))) > 0 else -normal

    ROWS, ACROSS = 17, 9
    spot = lambda r, c: (r * 8 / (ROWS - 1), c * 5 / (ACROSS - 1))
    sheet_of(cloth, "mantle", ROWS, ACROSS, lambda r, c: (mantle(*spot(r, c)), mantle(*spot(r, c)) - facing(*spot(r, c)) * .010), lambda r, c: skin_weights(mantle(*spot(r, c))), FUR, INSIDE, lambda at: Vector((.13, -.005, min(at.z, 1.36))))
    # Locks all over it, which fall from the top of his shoulder, and out over its edges.
    for i, s in enumerate(np.arange(.9, 8.05, .46)):
        for t in np.arange(.05 + .22 * (i % 2), 5.01, .44):
            at, out = mantle(s, t), facing(s, t)
            way = Vector((.55 if s > 2.4 else .1, .35 * out.y, -1)) if 2 < s else Vector((-.05, 0, -1))
            if t < .3:
                way.x -= .9
            tufts.add(at, way, out, skin_weights(at), .072, .026, .020)

    # The hide cape hangs from under it, over the belts: higher on his right, across his back to the left hip.
    drop = ((1.440, .030, .285, -.150), (1.360, -.020, .290, -.160), (1.250, -.090, .285, -.168), (1.110, -.165, .285, -.172), (.966, -.205, .295, -.206),
            (.800, -.225, .310, -.240), (.650, -.240, .325, -.262), (.500, -.250, .335, -.278), (.370, -.258, .340, -.294), (.245, -.262, .342, -.312))
    COLUMNS = 13

    def cape(r, c, tear=True):
        z, low, high, y = drop[r]
        u = c / (COLUMNS - 1)
        x = low + (high - low) * u
        if r == 9 and tear:
            z += .016 * math.sin(c * 2.3)
        return Vector((x, y + .9 * x * x + (.004 + .011 * r / 9) * math.cos(c * 1.9), z - (.05 * max(0, u - .6) if r == 0 else 0)))

    for k in range(5):
        cloth.strip(f"northcape{k}", [cape(r, k * 3, False) for r in (4, 6, 8, 9)])

    def cape_held(r, c):
        if r < 4:
            return skin_weights(cape(r, c), .08) if r < 3 else {"spine": .8, "chest": .2}
        part, k = (0, 0, 1, 1, 2, 2)[r - 4], min(c // 3, 3)
        share = c / 3 - k
        return {f"northcape{k + i}_{part}": w for i, w in enumerate((1 - share, share)) if w > .001}

    def cape_place(r, c):
        return cape(r, c), cape(r, c) + Vector((0, .010, 0))

    sheet_of(cloth, "cape", 10, COLUMNS, cape_place, cape_held, CAPE, INSIDE, lambda at: Vector((at.x * .7, .6, at.z)), lambda at: max(0, 1.1 - at.z) * .012)
    def cape_between(r, c):
        """The weights between its points."""
        total = {}
        for row, down in ((int(r), 1 - r % 1), (min(int(r) + 1, 9), r % 1)):
            for column, across in ((int(c), 1 - c % 1), (min(int(c) + 1, COLUMNS - 1), c % 1)):
                for bone, w in cape_held(row, column).items():
                    total[bone] = total.get(bone, 0) + w * down * across
        most = sorted(total.items(), key=lambda own: -own[1])[:4]
        return {bone: w / sum(w for _, w in most) for bone, w in most if w > .001}

    # Its edges are fur.
    for r in np.arange(1.2, 9.01, .36):
        low = min(int(r), 8)
        for c, way in ((0, -1), (COLUMNS - 1, 1)):
            at = cape(low, c).lerp(cape(low + 1, c), r - low)
            tufts.add(at, (way * .55, -.1, -1), (way * .5, -1, 0), cape_between(float(r), c), .075, .024, .016)
    for c in np.arange(0, 12.01, .5):
        low = min(int(c), 11)
        at = cape(9, low).lerp(cape(9, low + 1), c - low)
        tufts.add(at + Vector((0, 0, .012)), (0, 0, -1), (0, -1, 0), cape_between(9, float(c)), .070, .022, .016)

    # The coat below the belts.
    def coat(turn, z, out=0.0):
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.4 + abs(c)**2.4)**(-1 / 2.4)
        levels = (.26, .45, .65, .85, 1.02)
        loose = Vector((s * size * float(np.interp(z, levels, (.325, .302, .276, .246, .206))), c * size * float(np.interp(z, levels, (.262, .244, .226, .206, .180))), z))
        snug = waist(turn, max(z, .900), .024)
        snug.z = z
        return loose.lerp(snug, float(np.interp(z, (.880, .965), (0, 1)))) + Vector((s, c, 0)) * out

    JOINTS = (.930, .700, .480, .280)
    for k in range(10):
        cloth.strip(f"skirtnorth{k}", [coat(k * 36, z) for z in JOINTS])

    def coat_held(turn, z):
        loose = float(np.interp(z, (.890, .955), (1, 0)))
        if not loose:
            return waist_weight(z)
        result = {"hips": 1 - loose} if loose < 1 else {}
        a, b = (float(np.interp(z, (JOINTS[k] - .05, JOINTS[k] + .05), (1, 0))) for k in (1, 2))
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            for part, w in enumerate((1 - a, a * (1 - b), a * b)):
                if own * w * loose > .001:
                    result[f"skirtnorth{strip}_{part}"] = own * w * loose
        return result

    def coat_piece(title, turns, tops, lows, out, stuff, rows=9, wave=.006):
        """turns: (turn at the belt, turn at the hem) for each column. lows: the hem of each."""
        def where(r, c):
            z = tops + (lows[c] - tops) * r / (rows - 1)
            return float(np.interp(z, (.30, 1.0), (turns[c][1], turns[c][0]))), z

        def place(r, c):
            turn, z = where(r, c)
            more = min(1, r / 3) * (out + wave * math.cos(c * math.pi))
            return coat(turn, z, more), coat(turn, z, more - .008)

        sheet_of(cloth, title, rows, len(turns), place, lambda r, c: coat_held(*where(r, c)), stuff, INSIDE, lambda at: Vector((0, 0, at.z)), lambda at: float(np.interp(at.z, (.3, .8), (.008, 0))))
        return where

    lerp = lambda a, b, count: [a + (b - a) * i / (count - 1) for i in range(count)]
    coat_piece("cloth", list(zip(lerp(-24, 24, 7), lerp(-22, 22, 7))), 1.0, (.700, .655, .670, .610, .655, .630, .690), -.004, CREAM, 6, .010)
    coat_piece("furright", list(zip(lerp(9, 112, 11), lerp(40, 122, 11))), 1.0, (.400, .345, .315, .300, .295, .290, .290, .290, .290, .290, .290), .012, FUR)
    coat_piece("furleft", list(zip(lerp(-7, -112, 11), lerp(-36, -122, 11))), 1.0, (.420, .355, .320, .300, .290, .285, .280, .280, .280, .280, .280), .012, FUR)
    panel_lows = (.560, .500, .465, .440, .430, .425, .425, .425)
    coat_piece("panel", list(zip(lerp(24, 112, 8), lerp(50, 122, 8))), 1.0, panel_lows, .034, PANEL, 8, .004)
    panel_edge = [cloth.points[f"panel{r}_0"].copy() for r in range(8)] + [cloth.points[f"panel7_{c}"].copy() for c in range(1, 8)]
    # Locks: all over his left side, and on his right only where the fur comes out from under the hide.
    for i, z in enumerate(np.arange(.925, .30, -.040)):
        for side in (1, -1):
            front = float(np.interp(z, (.30, 1.0), (40, 9))) if side > 0 else float(np.interp(z, (.30, 1.0), (36, 7)))
            hide = float(np.interp(z, (.30, 1.0), (50, 24)))
            for k, turn in enumerate(np.arange(front + 1 + 3 * (i % 2), 118, 7.5)):
                if side > 0 and z > np.interp(turn, lerp(50, 122, 8), panel_lows) - .005 and turn > hide:
                    continue
                if z < np.interp(turn, lerp(36, 122, 11), (.410, .350, .318, .300, .292, .288, .285, .285, .285, .285, .285)):
                    continue
                way = Vector((0, 0, -1))
                at, out = coat(side * turn, z, .012), Vector((side * math.sin(math.radians(turn)), math.cos(math.radians(turn)), .1))
                if k == 0:  # Over the edge in front.
                    way += Vector((-side * .8, .2, 0))
                tufts.add(at, way, out, coat_held(side * turn, z), .078, .027, .017)
    for side in (1, -1):
        for turn in np.arange(38, 121, 5.5):
            low = float(np.interp(turn, lerp(36, 122, 11), (.410, .350, .318, .300, .292, .288, .285, .285, .285, .285, .285)))
            tufts.add(coat(side * turn, low + .012, .012), (0, 0, -1), (side * math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0), coat_held(side * turn, low), .075, .026, .015)

    # A wide girdle, and a belt that hangs askew over it. Fur comes out above them at his bare side.
    cinch = lambda middle, tilt, more: lambda turn, up, out: waist(turn, middle + up + tilt * math.sin(math.radians(turn)), out + more)
    around = lambda at: waist_weight(at.z)
    girdle, low_belt = cinch(1.064, 0, .016), cinch(.992, .016, .033)
    belt(cloth, "girdle", LEATHER, girdle, around, .056, .009)
    belt(cloth, "middle", LEATHER, cinch(1.072, -.010, .022), around, .015, .009)
    belt(cloth, "low", LEATHER, low_belt, around, .025, .010)
    for turn in np.arange(-2, -172, -7.5):
        at = waist(turn, 1.108, .010)
        tufts.add(at, (0, 0, 1), (at.x, at.y, 0), skin_weights(at), .036, .018, .012)

    def on_belt(title, place, turn, out, wide, tall):
        at, away = place(turn, 0, out), Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        north_buckle(cloth, title, STEEL, at, away, (0, 0, 1), wide, tall, waist_weight(at.z))

    on_belt("big", low_belt, 8, .012, .040, .034)
    on_belt("small", cinch(1.072, -.010, .022), -18, .011, .026, .024)
    on_belt("side", low_belt, -34, .012, .024, .031)

    # The end of the belt hangs down in front, on bones of its own.
    TURN = -25
    flat = Vector((math.cos(math.radians(TURN)), -math.sin(math.radians(TURN)), 0))
    hang = [coat(TURN, z, .050) for z in (.975, .870, .760, .650, .615)]
    hang[0] = low_belt(TURN, -.005, .014)
    cloth.strip("northstrap", [hang[k] for k in (0, 1, 2, 4)])
    ribbon(cloth, "strap", [LEATHER] * 4, [(at, flat * w, flat.cross(Vector((0, 0, 1))) * -1) for at, w in zip(hang, (.019, .019, .019, .018, .003))], [{f"northstrap_{k}": 1} for k in (0, 1, 2, 2, 2)], .007)

    # A strap with three buckles lies on the hide at his right hip.
    TURN = 54
    places = [(TURN + (1 - z) * 12, z) for z in (.965, .880, .800, .720, .640, .605)]
    out_ = lambda turn: Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
    ribbon(cloth, "hipstrap", LEATHER, [(coat(t, z, .050), Vector((out_(t).y, -out_(t).x, 0)) * w, out_(t)) for (t, z), w in zip(places, (.021, .021, .021, .021, .020, .003))], [coat_held(t, z) for t, z in places], .012)
    for i, z in enumerate((.885, .785, .685)):
        t = TURN + (1 - z) * 12
        north_buckle(cloth, f"hip{i}", STEEL, coat(t, z, .053), out_(t), (0, 0, 1), .033, .026, coat_held(t, z))

    # A thong round his neck, and a thin strap from under the mantle across his bare chest.
    half = [Vector(v) for v in body.verts]
    chosen = [f for f in body.faces if all(set(body.weights[v]) & {"hips", "spine", "chest"} for v in f)]
    chest = BVHTree.FromPolygons(half + [Vector((-v.x, v.y, v.z)) for v in half], chosen + [tuple(v + len(half) for v in reversed(f)) for f in chosen])
    route = []
    for turn, z in ((14, 1.415), (2, 1.385), (-14, 1.345), (-32, 1.300), (-50, 1.258), (-70, 1.225), (-92, 1.205), (-115, 1.205), (-138, 1.220), (-160, 1.245), (-180, 1.275), (-200, 1.300)):
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        hit, normal, *_ = chest.ray_cast(Vector((0, 0, z)) + way * .5, -way)
        route.append((hit + way * .011, normal if normal.dot(way) > 0 else -normal))
    spots = []
    for i, (at, normal) in enumerate(route):
        run = (route[min(i + 1, len(route) - 1)][0] - route[max(i - 1, 0)][0]).normalized()
        spots.append((at, run.cross(normal).normalized() * .0125, normal))
    ribbon(cloth, "chest", LEATHER, spots, [skin_weights(at) for at, *_ in spots], .010)
    neck = [(body.verts[body.points[f"base{i}"]].lerp(body.verts[body.points[f"neck{i}"]], .10), body.weights[body.points[f"base{i}"]]) for i in range(7)]
    neck += [(Vector((-at.x, at.y, at.z)), held) for at, held in neck[5:0:-1]]
    middle = sum((at for at, _ in neck), Vector()) / len(neck)
    for r, (up, out) in enumerate(((.008, -.002), (.007, .009), (-.006, .011), (-.008, -.002))):
        for i, (at, held) in enumerate(neck):
            away = Vector((at.x - middle.x, at.y - middle.y, 0)).normalized()
            cloth.add(f"thong{r}_{i}", at + away * out + Vector((0, 0, up)), held)
    for r in range(3):
        for i in range(12):
            k = (i + 1) % 12
            z = cloth.points[f"thong1_{i}"].z + (-.1, 0, .1)[r]
            cloth.face(f"thong{r}_{i} thong{r}_{k} thong{r + 1}_{k} thong{r + 1}_{i}", WRAP, (middle.x, middle.y, z))
    for side in (1, -1):
        at = neck[0][0] + Vector((.004 * side, .012, -.002))
        ribbon(cloth, f"tie{side}", WRAP, [(at + Vector((side * x, y, -z)), Vector((w, 0, 0)), (0, 1, 0)) for x, y, z, w in ((0, 0, 0, .005), (.016, .010, .022, .006), (.026, .022, .048, .003))], {"chest": 1}, .005)

    edges, trim = cloth.edges[LEATHER], [Vector(p) for p in panel_edge]
    cape_edge = [cape(r, 0) for r in range(10)] + [cape(9, c) for c in range(1, COLUMNS)] + [cape(r, COLUMNS - 1) for r in range(8, -1, -1)]

    def paint(p, n, stuff):
        column, deep, rows = (np.floor(v * DENSITY + .5) for v in p.T)
        shade = (n[:, 2] > .4).astype(int) - (n[:, 2] < -.3)
        chance = np.modf(np.abs(np.sin(np.floor((column + deep) / 3) * 12.9898 + np.floor(rows / 3) * 78.233) * 43758.5453))[0]
        fur = dye(NORTH_FUR, north_fur(p))
        fur = np.where((stuff == LOCK)[:, None], dye(NORTH_FUR, tufts.tone(p) - (n[:, 2] < -.5)), fur)
        lining = dye(NORTH_FUR, north_fur(p) - 1)
        rough = 2 + shade - (chance > .87) + (chance < .08)
        turn = np.degrees(np.arctan2(p[:, 0], p[:, 1]))
        # The sleeve creases above the elbow. The wraps go round the forearms at a slant.
        sleeve = dye(NORTH_HIDE, rough - (np.mod(rows + np.floor(column * .5), 9) == 0) * ((p[:, 2] > 1.08) & (p[:, 2] < 1.27)))
        slant = np.mod(np.floor((p[:, 2] * .9 + (np.abs(p[:, 0]) * .55 + p[:, 1] * .35)) * DENSITY), 6)
        wrap = dye(NORTH_LEATHER, 2 + shade + (slant == 4) - 2 * (slant == 0) - (chance > .9))
        # The hide over his hip and the cape: a steel line along the edge, and the crossing strands inside it.
        far, where = along(p, trim)
        hide = dye(NORTH_HIDE, rough + (np.cos(np.radians(turn) * 21) > .6) * (p[:, 2] < .9))
        hide = np.where((far < .006)[:, None], dye(NORTH_HIDE, 4), hide)
        hide = np.where(north_beads(far - .010, where)[:, None], dye(NORTH_STEEL, 2), hide)
        far, where = along(p, cape_edge)
        pleat = np.cos(p[:, 0] * 46)
        back = dye(NORTH_HIDE, rough + (pleat > .7) - (pleat < -.75))
        back = np.where((north_beads(far - .045, where) & (p[:, 2] < 1.36))[:, None], dye(NORTH_STEEL, 2), back)
        linen = 3 + shade - threads(column, deep, rows) - (np.mod(turn + 4, 16) < 3.5) + (np.mod(turn - 5, 16) < 3)
        linen = np.where(p[:, 2] > .93, linen - (np.mod(column, 3) == 0), linen)
        result = dye(NORTH_LEATHER, north_leather(p, n, edges))
        for own, color in ((LOCK, fur), (FUR, fur), (INSIDE, lining), (SLEEVE, sleeve), (WRAP, wrap), (STEEL, dye(NORTH_STEEL, north_steel(p, n))), (CREAM, dye(NORTH_CREAM, linen)), (PANEL, hide), (CAPE, back)):
            result = np.where((stuff == own)[:, None], color, result)
        return result

    return cloth.result(paint)


def northern_boots():
    """Dark wool trousers, gathered under the knee with a leather band and fur, in tall boots with two buckled straps and a flap over the foot."""
    legs = [("hem", .765, (.118, .002), .102, .112, body.THIGH), ("thigh", .660, (.131, -.002), .092, .104, body.THIGH), ("over", .575, (.143, -.004), .086, .100, body.THIGH),
            ("knee", .512, (.149, -.005), .086, .096, KNEE_WEIGHTS), ("under", .466, (.151, -.012), .078, .090, body.SHIN), ("gather", .425, (.155, -.020), .072, .084, body.SHIN),
            ("puff", .382, (.158, -.032), .084, .096, body.SHIN), ("tuck", .335, (.161, -.040), .068, .080, body.SHIN)]
    folds = [(.273, .058, .068, 0, 90, ()), (.218, .055, .063, 0, 90, ()), (.169, .052, .060, 0, 90, ())]
    points, faces, _, shoes, weights = trousers(legs, folds, None)
    cloth = Cloth()
    WOOL, SHOE, BOOT, BAND, LEATHER, STEEL, LOCK, BELT = range(8)
    for i, (at, held) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, held)
    for f, own in zip(faces, shoes):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(SHOE if own else WOOL)
    tufts, COUNT = Tufts(cloth, LOCK), 14

    def leg(turn, z, wide, deep, x, y):
        return Vector((x + math.sin(math.radians(turn)) * wide, y + math.cos(math.radians(turn)) * deep, z))

    def tube(title, stuff, rings, held=body.SHIN):
        """Rings of (height, x, y, wide, deep, how much lower in front)."""
        for r, (z, x, y, wide, deep, dip) in enumerate(rings):
            for k in range(COUNT):
                turn = k * 360 / COUNT
                cloth.add(f"{title}{r}_{k}", leg(turn, z - dip * max(0, math.cos(math.radians(turn))), wide, deep, x, y), held)
        for r in range(len(rings) - 1):
            a, b = rings[r], rings[r + 1]
            for k in range(COUNT):
                j = (k + 1) % COUNT
                flat = abs(a[0] - b[0]) < .006
                z = cloth.points[f"{title}{r}_{k}"].z
                level = z + (.2 if b[3] < a[3] else -.2) * (1 if r else 1) if flat else (a[0] + b[0]) / 2
                if flat and r == 0:
                    level = z - .2
                cloth.face(f"{title}{r}_{k} {title}{r}_{j} {title}{r + 1}_{j} {title}{r + 1}_{k}", stuff, (a[1], a[2], level))
        for r in (1, len(rings) - 2):
            ring = [cloth.points[f"{title}{r}_{k}"].copy() for k in range(COUNT)]
            cloth.edges.setdefault(stuff, []).extend(zip(ring, ring[1:] + ring[:1]))

    tube("band", BAND, ((.486, .151, -.008, .074, .084, .004), (.484, .151, -.008, .090, .102, .004), (.452, .153, -.014, .088, .100, .010), (.424, .155, -.020, .085, .097, .004), (.421, .155, -.020, .070, .080, .004)))
    for k in range(18):
        turn = k * 20 + 5
        at = leg(turn, .436, .082, .094, .155, -.020)
        tufts.add(at, (0, 0, -1), (math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0), body.on_side(body.SHIN, "_r"), .062, .019, .016)
    tube("shaft", BOOT, ((.353, .161, -.038, .070, .080, 0), (.354, .161, -.038, .083, .095, 0), (.300, .164, -.043, .078, .090, 0), (.230, .167, -.046, .070, .082, 0), (.160, .169, -.043, .068, .082, 0), (.125, .172, -.036, .074, .094, .018), (.123, .172, -.036, .058, .072, .018)))
    for i, (z, x, y, wide, deep) in enumerate(((.318, .163, -.041, .081, .093), (.238, .167, -.046, .072, .084))):
        tube(f"strap{i}", LEATHER, ((z + .017, x, y, wide - .004, deep - .004, 0), (z + .016, x, y, wide + .008, deep + .008, 0), (z - .016, x, y, wide + .007, deep + .007, 0), (z - .017, x, y, wide - .004, deep - .004, 0)))
        turn = 42
        at = leg(turn, z, wide + .010, deep + .010, x, y)
        north_buckle(cloth, f"boot{i}", STEEL, at, (math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0), (0, 0, 1), .025, .023, body.SHIN)
    cloth.mirror()
    high_waist(cloth, WOOL, BELT, STEEL)

    def paint(p, n, stuff):
        q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, forward, z = q.T
        column, deep, rows = (np.floor(v * DENSITY + .5) for v in q.T)
        shade = (n[:, 2] > .4).astype(int) - (n[:, 2] < -.3)
        front = n[:, 1] > .25
        crease = slashes(q, front, (((.040, .850), (.110, .790)), ((.190, .740), (.130, .690)), ((.095, .640), (.165, .600)), ((.200, .560), (.140, .530)), ((.110, .575), (.150, .555)), ((.110, .400), (.140, .372)), ((.200, .402), (.180, .372))), .0055)
        wool = dye(NORTH_WOOL, 2 + shade - threads(column, deep, rows) - crease + ((forward > .05) & (side > .10) & (side < .16) & (z > .55) & (z < .80) & ~crease))
        shoe = np.where(z < .0245, 0, 1 + shade + (n[:, 2] > .8))
        shoe = np.where((np.abs(forward - .125 + 2 * (side - .18)**2) < .004) & (z > .0245), 3, shoe)
        boot = north_leather(q, n, cloth.edges[BOOT])
        boot = np.where((np.mod(rows + np.floor(side * 40), 11) == 0) & (z < .29) & (z > .15) & (np.abs(n[:, 1]) < .8), 1, boot)
        band = north_leather(q, n, cloth.edges[BAND], False) + (np.abs(z - .458 + .12 * forward) < .004)
        result = wool
        for own, color in ((BELT, dye(NORTH_LEATHER, north_leather(p, n, cloth.edges[BELT], False))), (SHOE, dye(NORTH_LEATHER, shoe)), (BOOT, dye(NORTH_LEATHER, boot)), (BAND, dye(NORTH_LEATHER, band + 1)), (LEATHER, dye(NORTH_LEATHER, north_leather(q, n, cloth.edges[LEATHER], False) - 1)), (STEEL, dye(NORTH_STEEL, north_steel(p, n)))):
            result = np.where((stuff == own)[:, None], color, result)
        locks = stuff == LOCK
        if locks.any():
            result = np.where(locks[:, None], dye(NORTH_FUR, tufts.tone(q)), result)
        return result

    return cloth.result(paint)


def bascinet():
    """A knight's helmet: a round bell of steel, turned out round the neck, with a ribbed visor over
    the brow, one wide angular slit, and a pointed chin. All of it turns with the head.
    Each border and groove is a strip of polygons wide enough for whole pixels, so that its line never breaks up."""
    cloth = Cloth()
    LINING, SKULL, BROW, JAW, CHIN, SHADE, RIM, LINE, RIDGE, DOWN, UP, HINGE = range(12)
    HEAD, around = {"head": 1}, lambda at: Vector((0, -.020, at.z))
    core = lambda at: Vector((0, .005, min(at.z, 1.76)))
    LIP, GAP = .0110, .0200  # How wide a border is, and how far the dark line inside it goes.

    def row(turns, wide, front, back, heights):
        """Round the head, by degrees from the front."""
        result = []
        for turn, z in zip(turns, heights if hasattr(heights, "__len__") else [heights] * len(turns)):
            s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
            result.append(Vector((0 if turn in (0, 180) else s * wide, .008 + c * (front if c > 0 else back), z)))
        return result

    def along(line, other, far):
        """This line of points, moved this far towards the other one."""
        return [a + (b - a).normalized() * far for a, b in zip(line, other)]

    def restuff(title, pick):
        """pick: what a polygon of this plate is made of, from its row and column, or None to leave it."""
        for k, names in enumerate(cloth.polygons):
            if all(n.startswith(title) and not n.endswith("_in") for n in names):
                spots = [tuple(int(v) for v in n[len(title):].split("_")) for n in names]
                stuff = pick(min(r for r, _ in spots), min(c for _, c in spots))
                cloth.stuff[k] = cloth.stuff[k] if stuff is None else stuff

    turns = (0, 22, 44, 66, 88, 112, 135, 158, 180)
    rows = [row(turns, .122, .122, .136, 1.716), row(turns, .121, .122, .136, 1.754), row(turns, .111, .113, .126, 1.800), row(turns, .088, .089, .101, 1.839),
            row(turns, .057, .058, .066, 1.863), row(turns, .026, .027, .031, 1.874)]
    rows.append([Vector((0, .008 + .0015 * math.cos(math.radians(turn)), 1.877)) for turn in turns])
    cloth.plate("skull", rows, HEAD, SKULL, core, lining=LINING, rims=())
    # Below the temples it opens for the face, further forward the lower it gets, and flares out to the edge.
    wall = []
    for first, wide, front, back, heights in ((66, .1232, .1232, .1372, (1.719,) * 6), (64, .123, .122, .133, (1.680, 1.678, 1.676, 1.674, 1.672, 1.672)), (60, .125, .121, .130, (1.642, 1.638, 1.634, 1.630, 1.627, 1.626)),
                                              (55, .135, .126, .139, (1.612, 1.604, 1.598, 1.592, 1.588, 1.586)), (51, .156, .140, .164, (1.592, 1.580, 1.570, 1.561, 1.555, 1.552))):
        at = row((first,) + turns[4:], wide, front, back, heights)
        ahead = (at[1] - at[0]).normalized()
        wall.append([at[0], at[0] + ahead * LIP, at[0] + ahead * GAP] + at[1:])
    wall[-1:] = [along(wall[-1], wall[-2], GAP), along(wall[-1], wall[-2], LIP), wall[-1]]
    last = len(wall) - 2
    cloth.plate("wall", wall, HEAD, SKULL, around, lining=LINING, rims=(last + 1,))
    restuff("wall", lambda r, c: RIM if r == last or c == 0 else LINE if c == 1 and r < last - 1 else SHADE if r == 2 else None)

    def spread(spots, ways):
        """Points along the line through these spots, at these shares of its length."""
        spots = [Vector(at) for at in spots]
        ends = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(spots, spots[1:])])])
        result = [Vector([float(np.interp(way * ends[-1], ends, [spot[k] for spot in spots])) for k in range(3)]) for way in ways]
        result[0].x = 0
        return result

    # The visor. Between its ribs are narrow grooves, each with a slope down and one up again.
    FLAT, SLOPE, RIBS = .096, .031, 4
    ways, kinds = [0, FLAT / 2], [RIDGE]
    for k in range(RIBS):
        ways += [ways[-1] + SLOPE, ways[-1] + SLOPE * 2]
        kinds += [DOWN, UP]
        if k < RIBS - 1:
            ways.append(ways[-1] + FLAT)
            kinds.append(RIDGE)
    ways += [.84, 1]
    deep = [c > 0 and kinds[c - 1] == DOWN if c <= len(kinds) else False for c in range(len(ways))]
    slit = spread(((0, .188, 1.682), (.043, .156, 1.688), (.084, .108, 1.695), (.129, .030, 1.701), (.129, -.010, 1.702)), ways)
    crease = spread(((0, .176, 1.704), (.042, .147, 1.709), (.081, .102, 1.715), (.112, .066, 1.718), (.126, .028, 1.719), (.126, -.010, 1.719)), ways)
    middle = spread(((0, .165, 1.752), (.042, .142, 1.751), (.083, .103, 1.748), (.114, .067, 1.744), (.129, .027, 1.740), (.128, -.010, 1.736)), ways)
    top = spread(((0, .139, 1.816), (.041, .126, 1.804), (.081, .099, 1.790), (.111, .066, 1.778), (.128, .026, 1.766), (.127, -.010, 1.758)), ways)
    top = [at - Vector((0, 0, .004)) if low else at for at, low in zip(top, deep)]

    def grooved(line, much):
        return [at - Vector((at.x, at.y + .02, 0)).normalized() * much if low else at for at, low in zip(line, deep)]

    brow = [slit, along(slit, crease, LIP), along(slit, crease, GAP), crease, grooved(along(crease, middle, .006), .002), grooved(middle, .002),
            grooved(along(top, middle, GAP), .002), grooved(along(top, middle, LIP), .001), top]
    cloth.plate("brow", brow, HEAD, BROW, around, lining=LINING)
    restuff("brow", lambda r, c: RIM if r in (0, 7) else LINE if r in (1, 6) else kinds[c] if r > 2 and c < len(kinds) else None)
    studs = [spread(along(crease, middle, .004), [0, way])[1] for way in (.158, .316, .474, .632)]  # One at the foot of every rib.

    edge = lambda *spots: [Vector(at) for at in spots]
    upper = edge((0, .186, 1.655), (.0065, .181, 1.656), (.043, .153, 1.663), (.086, .105, 1.676), (.118, .029, 1.697), (.114, -.010, 1.699))
    cheek = edge((0, .194, 1.622), (.0065, .1885, 1.623), (.042, .152, 1.630), (.083, .102, 1.641), (.113, .022, 1.657), (.110, -.010, 1.660))
    chin = edge((0, .172, 1.524), (.0065, .164, 1.529), (.033, .130, 1.548), (.066, .087, 1.573), (.103, .018, 1.604), (.104, -.010, 1.612))
    cloth.plate("jaw", [upper, along(upper, cheek, LIP), along(upper, cheek, GAP), cheek, along(chin, cheek, GAP), along(chin, cheek, LIP), chin], HEAD, JAW, around, lining=LINING)
    restuff("jaw", lambda r, c: RIM if r in (0, 5) or c == 0 else LINE if r in (1, 4) else CHIN if r == 3 else None)
    for name, z in (("dark0", 1.722), ("dark1", 1.645)):  # Only darkness behind the slit.
        for c, (x, y) in enumerate(((0, .168), (.040, .134), (.077, .091), (.112, .022), (.112, -.010))):
            cloth.add(f"{name}_{c}", (x, y, z), HEAD)
    for c in range(4):
        cloth.face(f"dark0_{c} dark0_{c + 1} dark1_{c + 1} dark1_{c}", LINING, (0, -.02, 1.69))
    # The bolt at the temple that the visor turns on, and the rivets that hold the padding in.
    corners = [(math.cos(math.radians(k * 45 + 22.5)), math.sin(math.radians(k * 45 + 22.5))) for k in range(8)]
    cloth.plate("hinge", [edge(*((x, -.004 + a * size, 1.738 + b * size) for a, b in corners)) for x, size in ((.118, .024), (.136, .023), (.139, .014), (.139, .0005))], HEAD, HINGE, lambda at: Vector((.110, -.004, 1.738)), closed=True, lip=.004, rims=(1,))
    restuff("hinge", lambda r, c: {0: LINE, 1: RIM}.get(r))
    rivets = [row((turn,), .1235, .121, .1305, (1.652,))[0] for turn in (84, 108, 132, 156)]
    cloth.mirror()

    TONES = {LINING: 0, BROW: 3, JAW: 3, CHIN: 2, SHADE: 1, RIM: 4, LINE: 1, RIDGE: 3, DOWN: 1, UP: 1, HINGE: 1}

    def paint(p, n, stuff):
        tone = np.where(n[:, 2] > .45, 3, 2)
        tone = np.where(np.hypot((p[:, 1] + .005) / .075, (p[:, 2] - 1.806) / .024) < 1, 4, tone)  # Light along the shoulder of the bell.
        for own, flat in TONES.items():
            tone = np.where(stuff == own, flat, tone)
        # Rivets: two pixels wide, whichever way the steel faces.
        q, face = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1), np.argmax(np.abs(n), axis=1)
        for at, ring, on in [(at, False, (RIDGE, BROW)) for at in studs] + [(at, True, (SKULL,)) for at in rivets] + [((.139, -.004, 1.738), False, (HINGE,))]:
            off = np.abs(np.floor(q * DENSITY + .5) - np.floor(np.array(at) * DENSITY) - .5)
            off[np.arange(len(p)), face] = 0
            near = np.isin(stuff, on) & (np.linalg.norm(q - np.array(at), axis=1) < .03)
            tone = np.where(near & ring & (off.max(1) < 2) & (off.sum(1) < 2.5), 1, tone)
            tone = np.where(near & (off.max(1) < 1), 5, tone)
        # Rust, only seen on the rusty one: it eats up from the edges, spreads round the rivets and runs down the bell in blotches.
        cell = lambda size, seed: np.modf(np.abs(np.sin(np.floor(q * DENSITY / size + .5) @ (12.9898, 78.233, 37.719) + seed) * 43758.5453))[0]
        side, forward, z = q.T
        uneven = .6 * cell(3, 1) + .4 * cell(1, 2)
        rust = np.isin(stuff, (SKULL, SHADE, RIM, LINE)) & (forward < .09) & (z < 1.585 + .075 * uneven)
        rust |= np.isin(stuff, (JAW, CHIN, RIM, LINE)) & (z < 1.560 + .30 * side + .060 * uneven)
        rust |= np.min([np.linalg.norm(q - np.array(at), axis=1) for at in rivets + studs], axis=0) < .010 + .016 * uneven
        rust |= np.isin(stuff, (DOWN, UP)) & (uneven > .35) | (stuff == HINGE)
        blotch = np.min([np.hypot(np.hypot(side - x, forward - y), (z - high) * .7) for x, y, high in ((.06, -.07, 1.815), (.10, .03, 1.79), (.03, .07, 1.845), (.118, -.06, 1.72), (.05, -.13, 1.73))], axis=0)
        rust |= (stuff == SKULL) & (blotch < .016 + .030 * uneven)
        tone = np.where(rust, tone + 6, tone)
        return dye(BASCINET, tone) * np.where(stuff == LINING, .45, 1)[:, None]

    points, polygons, painted, second, *_ = cloth.result(paint, exact=True)
    return points, polygons, painted, second, None, None, None, None, False


# The snowboarding outfits, his and hers, and the ushanka that goes with both. Five tones each for the main cloth, the one that goes
# with it, the stripes and the trim, then two for the zips, three for the soles, and four for the glass of the goggles.
SNOW_TEAL, SNOW_PINK = ["06474d", "0a6c70", "139390", "2cb5ab", "66d6c8"], ["64103f", "96195c", "c62a7b", "e24a9b", "f07fb9"]
SNOW_YELLOW, SNOW_PURPLE = ["86600f", "b98a1b", "e2b42c", "f3d14c", "f8e483"], ["24144b", "38216f", "513495", "6d4db3", "8f74cb"]
SNOW_SLATE, SNOW_ROSE = ["1d2126", "2b3037", "3b414a", "4b525c", "606873"], ["6b4848", "8b6261", "a97d7a", "bf9691", "d2afa9"]
SNOW_CREAM, SNOW_INK = ["837b6c", "a39a89", "c0b8a6", "d3ccbc", "e2dccf"], ["121317", "1b1d22", "272a30", "33373e", "444951"]
SNOW_SAGE, SNOW_SAND = ["343c31", "475142", "5c6855", "707d68", "89957f"], ["7b6a52", "988568", "b39f80", "c6b395", "d7c8ae"]
SNOW_RUST, SNOW_BARK = ["5a2c1a", "793f26", "985435", "af6b49", "c28764"], ["1d1a17", "2b2722", "3a352f", "4b453d", "60594f"]
SNOW_ZIP, SNOW_SOLE = ["797c80", "b9bbbd"], ["17181b", "26282c", "d5d2c8"]
SNOW_GLASS, SNOW_DARK_GLASS = ["8f2a12", "d9571c", "f59a2c", "ffe08a"], ["14181f", "273140", "44566b", "8fa3b5"]
SNOW = SNOW_TEAL + SNOW_PINK + SNOW_YELLOW + SNOW_PURPLE + SNOW_ZIP + SNOW_SOLE + SNOW_GLASS
OTHER_SNOW = [SNOW_SLATE + SNOW_ROSE + SNOW_CREAM + SNOW_INK + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS,  # Slate and dusty rose.
              SNOW_SAGE + SNOW_SAND + SNOW_RUST + SNOW_BARK + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS]  # Sage and sand.
# The modern ones are mostly one colour: the main cloth, its panels, a pale stripe, and the zips.
SNOW_CHARCOAL = ["191a1e", "26282d", "35373e", "44474f", "555962"]
SNOW_BLUSH, SNOW_WHITE, SNOW_CORAL = ["8a5a5e", "b07a7c", "cf9a9a", "e0b1af", "edc9c5"], ["8f9196", "b1b3b6", "d0d1d1", "e3e3e1", "f2f1ee"], ["7a1f2b", "a92f3c", "d44851", "e86d70", "f29a98"]
SNOW_GLACIER, SNOW_DEEP = ["3f757c", "5b979d", "7ab5b9", "97cacb", "b8dfde"], ["1c4650", "2a5f6a", "3a7884", "4e909b", "69a7b0"]
SNOW_LILAC, SNOW_PLUM = ["675682", "8875a6", "a794c4", "bdacd6", "d4c7e6"], ["3a2c50", "4f3e6a", "665385", "7d699c", "9784b3"]
SNOW_BLACK = ["08080a", "101013", "1b1b1f", "28282d", "38383e"]
MODERN_SNOW = [("panels", SNOW_BLUSH + SNOW_CHARCOAL + SNOW_WHITE + SNOW_CHARCOAL + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS),  # Blush with charcoal.
               ("panels", SNOW_GLACIER + SNOW_DEEP + SNOW_WHITE + SNOW_CORAL + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS),  # Glacier blue, with coral zips.
               ("stripe", SNOW_LILAC + SNOW_PLUM + SNOW_WHITE + SNOW_PLUM + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS),  # Lilac, with one white stripe.
               ("panels", SNOW_WHITE + SNOW_BLACK + SNOW_WHITE + SNOW_BLACK + SNOW_ZIP + SNOW_SOLE + SNOW_DARK_GLASS)]  # White with black.
SNOW_PATTERN = "retro"
SNOW_SHIRT = 2  # Which of them the shirt under an open jacket is. Black under the white one.
snow_colors = lambda others: (None, [{"SNOW": tones} for tones in others] + [{"SNOW": tones, "SNOW_PATTERN": pattern, "SNOW_SHIRT": 1 if tones[:5] == SNOW_WHITE else 2} for pattern, tones in MODERN_SNOW])
COLORS |= {name: snow_colors(OTHER_SNOW) for name in ("snow_jacket", "snow_pants", "snow_trunks")}
SNOW_FUR = ["8d8b8c", "aeabaa", "c9c6c2", "dddad5", "ebe9e4", "f6f5f1"]
# The hat: shell (0-4), the goggles' frame and strap (5-9), and their glass (10-13).
SNOW_HAT = SNOW_PURPLE + SNOW_TEAL + SNOW_GLASS
COLORS["snow_ushanka"] = (None, [
    {"SNOW_HAT": SNOW_SLATE + SNOW_INK + SNOW_DARK_GLASS, "SNOW_FUR": ["857c74", "a39a90", "bcb3a8", "cec6bb", "ddd6cc", "e9e4db"]},
    {"SNOW_HAT": SNOW_SAGE + SNOW_BARK + SNOW_DARK_GLASS, "SNOW_FUR": ["6b5138", "876a4b", "a28463", "b99c7a", "cab193", "d9c5aa"]},
    {"SNOW_HAT": SNOW_BLUSH + SNOW_CHARCOAL + ["5c2230", "93394a", "c9606a", "f3b8b0"]}, {"SNOW_HAT": SNOW_GLACIER + SNOW_WHITE + ["5a1a2c", "8f2c41", "cf5560", "f7b9a8"]}, {"SNOW_HAT": SNOW_LILAC + SNOW_WHITE + ["123a63", "1e5f94", "3f8fc2", "b5dff2"]}, {"SNOW_HAT": SNOW_BLACK + SNOW_WHITE + SNOW_DARK_GLASS}])


HIS_SNOW_JACKET = HIS_HOODIE | dict(
    thick=.024, clear=(1.20, 1.50), more={"clav2": .028, "arm1p": .034, "arm0q": .024, "arm1q": .030, "arm1r": .030, "arm1s": .026}, own={"pec0": (0, .194, 1.340), "pec1": (.126, .184, 1.330), "pec2": (.196, .130, 1.317)},
    rows={"ribs": (1.230, ((0, .200), (.120, .193), (.196, .126), (.222, -.004), (.200, -.106), (.118, -.156), (0, -.158)), [{"chest": .7, "spine": .3}] * 7),
          "belly": (1.120, ((0, .196), (.122, .191), (.202, .127), (.226, -.004), (.206, -.108), (.118, -.160), (0, -.162)), [{"spine": .9, "hips": .1}] * 7),
          "belt": (1.010, ((0, .208), (.128, .198), (.206, .132), (.240, -.004), (.214, -.122), (.128, -.174), (0, -.180)), [{"spine": .35, "hips": .65}] * 7),
          "slack": (.915, ((0, .212), (.136, .208), (.218, .136), (.250, -.004), (.228, -.130), (.132, -.192), (0, -.194)), [RIDER_SHARE(x) for x in (0, .08, .11, .09, .06, .04, 0)]),
          "gather": (.862, ((0, .206), (.132, .200), (.212, .131), (.243, -.004), (.220, -.126), (.129, -.186), (0, -.189)), [RIDER_SHARE(x) for x in (0, .18, .23, .18, .11, .06, 0)]),
          "hem": (.832, ((0, .198), (.127, .193), (.205, .126), (.236, -.004), (.213, -.121), (.124, -.180), (0, -.183)), [RIDER_SHARE(x) for x in (0, .24, .30, .25, .16, .09, 0)])},
    sleeves={"arm2": ("arm2", .028), "arm3": ("arm3", .040), "arm4": ("arm4", .050), "arm5": ("arm5", .042), "full": ("arm5", .056, "arm6", .28, body.FORE, .008), "pinch": ("arm5", .042, "arm6", .46, body.FORE, .004),
             "sag": ("arm5", .056, "arm6", .72, body.FORE, .018), "tie": ("arm5", .026, "arm6", .86, body.FORE), "cuff": ("arm6", .022, "palm", .08, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .008, "palm", .02, {"forearm": .8, "hand": .2})},
    creases=((((.190, 1.285), (.118, 1.235)), ((.204, 1.200), (.150, 1.172)), ((.212, 1.040), (.140, .985)), ((.090, .960), (.060, .900)), ((.196, .965), (.176, .905))),
             (((.186, 1.290), (.096, 1.215)), ((.198, 1.170), (.120, 1.120)), ((.052, 1.060), (.066, .960)), ((.176, 1.020), (.140, .930)))),
    folds=((1.300, .5), (1.215, -.6), (1.150, .6), (1.085, -.5), (1.040, .5), (.985, -.5)),
    collar=(.014, .066), yoke=1.285, pocket=((.112, 1.075), (.160, .955)), bands=(.045, .035), peak=(1.395, .95))


def snow_jacket(shape=HIS_SNOW_JACKET):
    """A loose nylon shell: baggy and smooth, creased where it hangs, with a stand-up collar, wide cuffs and a zip under a flap.
    Painted in zigzag blocks of colour, or for the modern ones mostly in one: see SNOW_PATTERN.
    shape: with a "shirt", its points, polygons and weights, it hangs open over that."""
    cloth = Cloth()
    BODY, SLEEVE, HEM, CUFF, LINING, COLLAR, SHIRT = range(7)
    core = baggy_top(cloth, shape, BODY, SLEEVE, HEM, CUFF, LINING)
    neck, rows, middle_y = shape["neck"], shape["rows"], shape["middle"]
    fat, tall = shape["collar"]
    # The collar: one fat roll, standing up round the neck.
    roll = ["neck"] + [f"collar{k}_" for k in range(6)]
    for i, (at, own) in enumerate(neck):
        at = Vector(at)
        way = Vector((at.x, at.y - middle_y, 0)).normalized()
        lean = -.20 if i < 2 else -.10  # It narrows towards the top.
        for k, (by, up) in enumerate(((fat, .22), (fat * 1.1, .62), (fat * .35, 1.0), (-fat * .55, .98), (-fat * .85, .55), (-fat * .6, 0))):
            spot = at + way * (by + lean * up * tall) + Vector((0, 0, up * tall))
            cloth.add(f"collar{k}_{i}", (0 if at.x == 0 else max(spot.x, .004), spot.y, spot.z), own)
    for i in range(5):
        middle = (Vector(neck[i][0]) + Vector(neck[i + 1][0])) / 2 + Vector((0, 0, tall * .5))
        for a, b in zip(roll, roll[1:]):
            cloth.face(f"{a}{i} {a}{i + 1} {b}{i + 1} {b}{i}", LINING if b in ("collar4_", "collar5_") else COLLAR, middle)
    front_edge = []
    if "shirt" in shape:  # Its inside, the edges down the front, and what is under it.
        points, polygons, weights = shape["shirt"]
        under = []
        for f in polygons:
            q = [Vector(points[v]) for v in f]
            way, middle = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized(), sum(q, Vector()) / len(q)
            if min(at.x for at in q) > -1e-5 and middle.z < neck[1][0][2] and way.y > -.2:
                under += [(at, way) for at in (middle, *(a.lerp(middle, .02) for a in q), *(a.lerp(b, .5).lerp(middle, .02) for a, b in zip(q, q[1:] + q[:1])))]
        cloth.clear(BODY, 0, 0, .012, over=under)
        own = [f for f, stuff in zip(cloth.polygons, cloth.stuff) if stuff in (BODY, HEM) and not any(n.startswith("arm") for n in f)]
        for n in {n: 0 for f in own for n in f}:
            at = cloth.points[n]
            inwards = (Vector((0 if at.x == 0 else at.x * .5, middle_y, at.z)) - at).normalized() * .006
            cloth.add(n + "_in", at + inwards, cloth.weights[n])
        for f in own:
            cloth.polygons.append([n + "_in" for n in reversed(f)])
            cloth.stuff.append(LINING)
        front_edge = ["neck0", "pec0"] + [f"{name}0" for name in rows]
        for a, b in zip(front_edge, front_edge[1:]):
            cloth.face([a, b, b + "_in", a + "_in"], BODY, cloth.points[a] + Vector((.2, -.02, 0)))
        cloth.face([f"{name}0" for name in roll], COLLAR, cloth.points["neck0"] + Vector((.2, -.05, .02)))
        for i in range(5):
            cloth.face(f"collar5_{i} collar5_{i + 1} neck{i + 1}_in neck{i}_in", LINING, (0, middle_y, neck[2][0][2]), True)
        for v, (at, weight) in enumerate(zip(points, weights)):
            cloth.add(f"shirt{v}", at, weight)
        cloth.polygons += [[f"shirt{v}" for v in f] for f in polygons]
        cloth.stuff += [SHIRT] * len(polygons)
        front_edge = [cloth.points[n] for n in ["hem0", *reversed(front_edge[:-1]), "collar0_0", "collar1_0", "collar2_0"]]
        front_edge = list(zip(front_edge, front_edge[1:]))
    cloth.mirror()

    hoop = lambda name: [(cloth.points[f"{name}{i}"], cloth.points[f"{name}{i + 1}"]) for i in range(6)]
    sewn = [(cloth.points[f"neck{i}"], cloth.points[f"neck{i + 1}"]) for i in range(5)]
    stitched, cord = hoop("gather"), [(cloth.points["tie" + a], cloth.points["tie" + b]) for a, b in zip("pqrstv", "qrstvp")]
    line = [np.array(core[name]) for name in core if name not in ("cuff", "wrist")]
    far_along = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(line, line[1:])])])
    stops = [far_along[list(core).index(name)] for name in ("arm3", "arm4")]
    creases, high = shape["creases"], shape["neck"][3][0][2] - .035

    def paint(p, n, stuff):
        q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, forward, z = q.T
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        arm = (stuff == SLEEVE) | (stuff == CUFF)
        shade = np.where(n[:, 2] > .55, 1, np.where(n[:, 2] < -.30, -1, 0))
        # How far down the sleeve, and round it: 1 on the outside, and 1 in front.
        t, best, outward, ahead = (np.full(len(q), 9.0) for _ in range(4))
        for a, b, start in zip(line, line[1:], far_along):
            share = np.clip((q - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
            off = q - a - share[:, None] * (b - a)
            away = np.linalg.norm(off, axis=1)
            near = away < best
            t, outward, ahead, best = np.where(near, start + share * np.linalg.norm(b - a), t), np.where(near, off[:, 0] / away, outward), np.where(near, off[:, 1] / away, ahead), np.minimum(away, best)

        # Thin nylon: sharp creases, each with a bright ridge beside it.
        tone = 2 + shade
        ridges = slashes(q - (0, 0, .011), front, creases[0], .0052) | slashes(q - (0, 0, .011), back, creases[1], .0052)
        body_, sleeve = (stuff == BODY) | (stuff == HEM), stuff == SLEEVE
        tone = np.where(body_ & ridges, 3 + (shade > 0), tone)
        tone = np.where(body_ & (slashes(q, front, creases[0], .0046) | slashes(q, back, creases[1], .0046)), 1, tone)
        for level, slant in shape["folds"]:
            bend = z - level - slant * (side - core["arm4"].x) - .3 * (forward - core["arm4"].y)
            tone = np.where(sleeve & (np.abs(bend) < .0045), 1, np.where(sleeve & (bend > .0045) & (bend < .0130), 3, tone))
        # Seams: the yoke, the sides, over the hem's cord, and above the cuffs.
        tone = np.where((stuff == BODY) & back & (np.abs(z - shape["yoke"] - .04) < .0042), 0, tone)
        tone = np.where(body_ & (np.abs(n[:, 0]) > .6) & (deep == 0) & (z < rows["ribs"][0]), 1, tone)
        tone = np.where((body_ & (plate_edge(q, stitched) < .0046)) | (arm & (plate_edge(q, cord) < .0046)), 0, tone)

        wide, under = shape["bands"]
        if SNOW_PATTERN == "retro":  # The yoke, a zigzag stripe with another under it, and the rest. The sleeves go the same way.
            reach = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), side, forward + .17)
            zigzag = shape["yoke"] - .085 + np.abs(np.mod(np.floor(reach * DENSITY + .5) / DENSITY / .140 + .5, 1) - .5) * .130
            block = np.where(z > zigzag, 0, np.where(z > zigzag - wide, 2, np.where(z > zigzag - wide - under, 3, 1)))
            block = np.where(arm, np.where(t < stops[0], 0, np.where(t < stops[1], 2, 1)), block)
            trim = 3
        elif SNOW_PATTERN == "panels":  # A dark yoke that comes down to the armpits, edged in white, and a dark panel along each forearm.
            peak, steep = shape["peak"]
            below = z - (peak - steep * side)
            block = np.where(below > 0, 1, np.where(below > -.0125, 2, 0))
            block = np.where((stuff == BODY) & (np.abs(n[:, 1]) < .3) & (z < rows["ribs"][0] + .02), 0, block)
            blade = (t - stops[1]) * 3.2 - .55
            block = np.where(arm, np.where(t < stops[0] * .55, 1, np.where((ahead < blade) & (outward > -.35), 1, 0)), block)
            trim = 1
        else:  # One colour, with a pale stripe that dips to a point on the chest and the back, and goes on round the sleeves.
            drop = z - (shape["yoke"] - .055 + .42 * side)
            block = np.where(np.abs(drop) < wide * .40, 2, 0)
            block = np.where(arm, np.where(np.abs(t - stops[0]) < wide * .40, 2, 0), block)
            trim = 0
        zips = 3
        # A flap down the front over the zip, and a slanted zip on either side.
        ends = shape["pocket"]
        slant = np.where(front & (stuff == BODY), plate_edge(q * (1, 0, 1), [((ends[0][0], 0, ends[0][1]), (ends[1][0], 0, ends[1][1]))]), 9)
        block, tone = np.where(slant < .0125, zips, block), np.where(slant < .0125, 2, tone)
        flap = front & (body_ | (stuff == COLLAR))
        gap = plate_edge(q, front_edge) if front_edge else side  # How far from the zip.
        zip_ = gap < .0050 if front_edge else column == 0
        collar = stuff == COLLAR
        block = np.where(collar, trim, block)
        tone = np.where(collar, np.where(plate_edge(q, sewn) < .006, 0, np.clip(2 + shade, 0, 4)), tone)
        if SNOW_PATTERN == "retro":
            block, tone = np.where(flap & (gap < .0200), 3, block), np.where(flap & (gap < .0200), 2 + (gap < .0120), tone)
        else:
            tone = np.where(flap & (gap < .0240) & (gap >= .0160), 0, np.where(flap & (gap < .0160), 2 + (shade > 0), tone))
        block = np.where(flap & zip_, zips, block)
        # Cuffs with a strap, and the hem.
        edge = (stuff == HEM) | (stuff == CUFF)
        block = np.where(edge & (SNOW_PATTERN == "retro"), 3, block)
        tone = np.where(edge, np.where(z < rows["hem"][0] + .009, 1, tone), tone)
        strap = (stuff == CUFF) & (outward > .1)
        block, tone = np.where(strap, 2 if SNOW_PATTERN == "retro" else 1, block), np.where(strap, 2 + (ahead > .2), tone)
        teeth = (flap & zip_) | (slant < .0042)
        color = np.where(teeth, 20 + (np.mod(row, 2) == 0), block * 5 + np.clip(tone, 0, 4))
        lining = 15 + (np.mod(row, 4) != 0) + (len(front_edge) > 0)
        # The shirt: skintight, with flat seams that curve under the bust and down the sides.
        arch = np.abs(z - shape["yoke"] + .030 - .55 * np.clip(side - .030, 0, 1)) < .0042
        flat = (front & arch & (side > .004)) | (front & (np.abs(side - np.interp(z, (1.00, 1.10, 1.20), (.074, .050, .066))) < .0042) & (z < shape["yoke"] - .022))
        flat |= back & (np.abs(side - np.interp(z, (1.00, 1.10, 1.30), (.060, .040, .074))) < .0042)
        shirt = SNOW_SHIRT * 5 + np.where(flat, 1, np.clip(2 + (n[:, 2] > .45) - (n[:, 2] < -.35), 0, 4))
        return dye(SNOW, np.select([stuff == LINING, stuff == SHIRT], [lining, shirt], color))

    return cloth.result(paint, exact="shirt" in shape)


HIS_SNOW_BOOT = dict(
    splay=.10, count=14, lace=.036,
    rings=(  # The height in front and behind, the middle and half the width, how far to the front and the back, and what holds it.
        ("ground", 0, 0, .184, .086, .232, -.146, body.FOOT), ("welt", .046, .046, .184, .091, .240, -.152, body.FOOT), ("vamp", .047, .047, .184, .085, .233, -.146, body.FOOT),
        ("toe", .088, .092, .184, .096, .238, -.154, body.FOOT), ("loft", .128, .130, .183, .092, .204, -.152, body.FOOT), ("instep", .166, .160, .180, .084, .130, -.142, body.FOOT),
        ("crease0", .200, .190, .174, .075, .076, -.128, {"foot": .4, "shin": .6}), ("calf0", .234, .230, .167, .084, .060, -.128, body.SHIN), ("crease1", .272, .270, .163, .078, .046, -.120, body.SHIN)))  # The pants hide the rest.


def snow_boot(cloth, shape, BOOT, SOLE, FUR):
    """A big, padded snow boot with a thick sole, a quilted shaft and a fleece cuff, in rings from the ground up."""
    count, rings = shape["count"], shape["rings"]
    for name, ahead, behind, x, wide, front, back, held in rings:
        middle = (front + back) / 2 + (.018 if name in ("ground", "welt", "vamp", "toe", "loft") else 0)
        for k in range(count):
            turn = math.tau * (k + .5) / count
            s, c = math.sin(turn), math.cos(turn)
            size = (abs(s) ** 2.4 + abs(c) ** 2.4) ** (-1 / 2.4)
            y = middle + c * size * ((front if c > 0 else back) - middle) * (1 if c > 0 else -1)
            cloth.add(f"{name}_{k}", (max(x + s * size * wide + shape["splay"] * (y - middle) * (ahead < .17), .003), y, ahead + (behind - ahead) * np.clip((front - y) / (front - back), 0, 1)), held)
    for (low, *a), (high, *b) in zip(rings, rings[1:]):
        for k in range(count):
            d = (k + 1) % count
            middle = Vector(((a[2] + b[2]) / 2, float(np.clip(sum(cloth.points[f"{low}_{j}"].y for j in (k, d)) / 2, b[5] + .06, b[4] - .06)), (a[0] + b[0]) / 2 - (.02 if high in ("loft", "instep", "crease0") else 0)))
            if high == "vamp":
                middle = Vector((a[2], .04, -1))
            elif high == "cuff3":
                middle.z = -1
            elif high == "cuff0":
                middle.z = 9
            cloth.face([f"{low}_{k}", f"{low}_{d}", f"{high}_{d}", f"{high}_{k}"], SOLE if high in ("welt", "vamp") else FUR if high.startswith("cuff") else BOOT, middle)
    cloth.face([f"ground_{k}" for k in range(count)], SOLE, (.05, .04, .05))


def boot_tones(cloth, shape, p, n, sole):
    """What snow_boot() is painted: everything but its fleece."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    side, forward, z = q.T
    column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
    rings = {own[0]: own for own in shape["rings"]}
    hoop = lambda name: [(cloth.points[f"{name}_{k}"], cloth.points[f"{name}_{(k + 1) % shape['count']}"]) for k in range(shape["count"])]
    tone = np.clip(2 + (n[:, 2] > .35) - (n[:, 2] < -.25) + (plate_edge(q, hoop("calf0") + (hoop("calf1") if "calf1" in rings else [])) < .0045), 0, 4)
    ankle, welt = rings["crease0"][1], rings["welt"][1]
    # The foot has a guard round it in the trim's colour, high at the toe and the heel.
    last = rings["crease2" if "crease2" in rings else "crease1"]
    dips = welt + .022 + .030 * np.clip(np.abs(forward - .030) / .15, 0, 1)**2 + .020 * (forward > rings["toe"][5] - .075)
    guard = z < dips
    block = np.where(guard, 3, 0)
    tone = np.where(~guard & (z < dips + .008), 0, tone)
    tone = np.where(plate_edge(q, [edge for name in rings if name.startswith("crease") for edge in hoop(name)]) < .0050, 0, tone)
    block = np.where((z > rings["crease1"][1]) & ~guard, 1, block)
    # Laces, crossing up the front over a tongue.
    x = side * np.sign(p[:, 0] * 1.0 + 1e-9) * np.sign(p[:, 0] + 1e-9) - np.interp(z, (.10, ankle, last[1]), (rings["loft"][3] + shape["splay"] * .08, rings["crease0"][3], last[3]))
    low, high = rings["loft"][1] + .004, last[1] - .006
    laced = (n[:, 1] > .25) & (z > low) & (z < high) & (np.abs(x) < shape["lace"])
    step = .054
    cross = np.abs(np.mod((z - low) / step + .5, 1) - .5) * 2  # 0 where the laces cross, 1 at the eyelets.
    lace = np.abs(np.abs(x) - shape["lace"] * .84 * cross) < .0062
    tone = np.where(laced, np.where(lace, 3, 1), tone)
    block = np.where(laced, np.where(lace, 2, 3 if SNOW_PATTERN == "retro" else 0), block)
    if SNOW_PATTERN != "retro":  # White boots, with a guard in the main colour and dark laces.
        block = np.array([2, 2, 1, 0])[block]
        tone = np.where(laced & ~lace, 2, tone)
    color = block * 5 + tone
    tread = np.where(z < .016, 22 + (np.mod(np.floor(np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep) / 2), 2) == 0), np.where(z > welt - .012, 24, 23))
    return np.where(sole, np.where(n[:, 2] < -.5, 22, tread), color)


def fleece(p):
    """Curly wool, in little clumps."""
    a, b, c = (np.floor(p[:, k] * DENSITY + .5) for k in range(3))
    clump = np.modf(np.abs(np.sin(np.floor(a / 2) * 12.9898 + np.floor(b / 2) * 37.719 + np.floor((c + np.mod(np.floor(a / 2) + np.floor(b / 2), 2)) / 2) * 78.233) * 43758.5453))[0]
    return np.where(clump > .72, 5, np.where(clump > .28, 4, np.where(clump > .10, 3, 2)))


HIS_SNOW_LEGS = dict(
    creases=((((.034, .850), (.120, .800)), ((.040, .770), (.110, .735)), ((.070, .560), (.150, .530)), ((.215, .520), (.150, .490)), ((.090, .420), (.170, .385)), ((.225, .350), (.160, .310))),
             (((.030, .830), (.130, .775)), ((.080, .540), (.190, .515)), ((.085, .490), (.170, .465)), ((.215, .400), (.130, .350)))),
    crotch=.84, zigzag=.220, cuff=(.082, .174), pocket=((.096, .945), (.140, .872)), band=.955)


def snow_pants_paint(cloth, shape, boot_shape, middles, stuffs):
    """Loose nylon and the boots under it. middles: the height of every ring of a leg, and where its middle is."""
    PANTS, SOLE, FUR = stuffs

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        outward = n[:, 0] * np.sign(p[:, 0])
        front, back = n[:, 1] > .45, n[:, 1] < -.45
        round_ = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        q = np.stack([side, forward, z], 1)
        tone = 2 + (n[:, 2] > .28) - (n[:, 2] < -.28)
        # Long, sharp creases from the crotch, across the knee and into the cuffs, with a bright ridge beside each.
        ahead, behind = shape["creases"]
        tone = np.where(slashes(q - (0, 0, .011), front, ahead, .0050) | slashes(q - (0, 0, .011), back, behind, .0050), 3, tone)
        tone = np.where(slashes(q, front, ahead, .0044) | slashes(q, back, behind, .0044), 1, tone)
        tone = np.where((column == 0) & (z > shape["crotch"]) & (front | back), 0, tone)
        x, y = (np.interp(z, [m[0] for m in middles], [m[k] for m in middles]) for k in (1, 2))
        turn = np.degrees(np.arctan2(forward - y, side - x))  # 0 on the outside, 90 in front.
        if SNOW_PATTERN == "retro":  # Down the outside a block in the other colour, with a zigzag edge and a stripe along it.
            edge = 30 + 42 * np.abs(np.mod((z - .352) / shape["zigzag"], 1) - .5) * 2
            block = np.where(np.abs(turn) < edge, 1, np.where(np.abs(turn) < edge + 11, 2, 3))
            block = np.where((z > .90) & (block != 3), 1, block)
        else:
            block = np.zeros(len(p), int)
            tone = np.where((np.abs(turn) < 2.6) & (z > .15), 0, tone)
            if SNOW_PATTERN == "panels":  # A dark wedge that runs from the hip to a point at the knee, and another up from the cuff.
                wedge = np.maximum(np.interp(z, (.470, .930), (0, 46)), np.interp(z, (.130, .400), (52, 0)))
                block = np.where(np.abs(turn - 14) < wedge, 1, np.where((np.abs(turn - 14) < wedge + 4.5) & (wedge > 1), 2, 0))
        cuff = np.interp(forward, (-.19, .11), shape["cuff"]) - shape.get("slant", 0) * (side - .144)
        tone = np.where((z < cuff + .010) & (z > cuff + .002), 1, tone)
        # A zip at each hip, and the waistband.
        hip = slashes(np.stack([side, forward, z], 1), front, (shape["pocket"],), .0095)
        teeth = slashes(np.stack([side, forward, z], 1), front, (shape["pocket"],), .0040)
        block, tone = np.where(hip, 2 if SNOW_PATTERN == "retro" else 3, block), np.where(hip, 1, tone)
        color = np.where(teeth, 20 + (np.mod(row, 2) == 0), block * 5 + tone)
        color = np.where(z > shape["band"], (15 if SNOW_PATTERN == "retro" else 0) + (np.mod(round_, 2) == 0) + (n[:, 2] < .8), color)
        if "cord" in shape:  # Tied in front, with both ends hanging down.
            low, high = shape["cord"]
            hanging = (n[:, 1] > .3) & (z > low) & (z < high) & (np.abs(side - np.interp(z, (low, high), (.026, .010))) < .0046)
            color = np.where(hanging, (2 if SNOW_PATTERN == "retro" else 1) * 5 + np.where(z < low + .018, 1, 3), color)
        boot = boot_tones(cloth, boot_shape, p, n, stuff == SOLE)
        return np.where((stuff == FUR)[:, None], dye(SNOW_FUR, fleece(p) - (n[:, 2] < -.3)), dye(SNOW, np.where(stuff == PANTS, color, boot)))

    return paint


def snow_pants():
    """Loose nylon pants that hang wide and straight, creased, and bunch up where they come down over big snow boots."""
    spec = lambda name, z, x, y, wide, held, long=1.10: (name, z, (x, y), wide, wide * long, held)
    legs = [spec("hem", .785, .121, 0, .116, body.THIGH), spec("thigh", .690, .131, 0, .124, body.THIGH), spec("over", .580, .142, .002, .121, body.THIGH), spec("knee", .508, .148, .004, .119, KNEE_WEIGHTS),
            spec("under", .440, .154, -.014, .121, body.SHIN), spec("calf", .335, .161, -.032, .126, body.SHIN)]
    # The height, how wide and how long, and how much lower it hangs on one side: behind, the last ones lie on the boot.
    folds = [(.262, .131, .145, .010, 10, (("b", .05),)), (.226, .120, .134, .008, 30, ()), (.190, .133, .146, -.026, 90, (("d", .04), ("a", .03))), (.156, .119, .134, -.030, 90, ()), (.128, .127, .146, -.046, 90, (("c", .04),))]
    points, polygons, _, leather, weights = trousers(legs, folds, None)
    cloth = Cloth()
    PANTS, BOOT, SOLE, FUR = range(4)
    for f, is_boot in zip(polygons, leather):
        if not is_boot:
            for v in f:
                if f"pants{v}" not in cloth.points:
                    cloth.add(f"pants{v}", points[v], weights[v])
            cloth.polygons.append([f"pants{v}" for v in f])
            cloth.stuff.append(PANTS)
    snow_boot(cloth, HIS_SNOW_BOOT, BOOT, SOLE, FUR)
    cloth.mirror()
    return cloth.result(snow_pants_paint(cloth, HIS_SNOW_LEGS, HIS_SNOW_BOOT, sorted((own[1], *own[2]) for own in legs), (PANTS, SOLE, FUR)))



# With nothing hanging over them: the same boots, with a taller shaft and a fleece cuff.
HIS_TALL_SNOW_BOOT = HIS_SNOW_BOOT | dict(rings=(("ground", -.006, -.006, *HIS_SNOW_BOOT["rings"][0][3:]), *HIS_SNOW_BOOT["rings"][1:7],
    ("calf0", .234, .230, .167, .092, .070, -.136, body.SHIN), ("crease1", .268, .266, .163, .081, .046, -.126, body.SHIN), ("calf1", .298, .298, .159, .098, .060, -.146, body.SHIN),
    ("crease2", .326, .326, .155, .092, .048, -.142, body.SHIN), ("cuff0", .331, .331, .154, .103, .060, -.153, body.SHIN), ("cuff1", .358, .358, .153, .107, .064, -.160, body.SHIN),
    ("cuff2", .378, .378, .153, .097, .050, -.150, body.SHIN), ("cuff3", .362, .362, .153, .062, .020, -.100, body.SHIN)))
HIS_TRUNKS = dict(
    creases=((((.034, .850), (.115, .805)), ((.215, .800), (.160, .765)), ((.085, .745), (.130, .725))), (((.030, .830), (.120, .785)), ((.200, .770), (.140, .740)))),
    crotch=.84, zigzag=.110, cuff=(.690, .690), slant=.11, pocket=((.110, .930), (.158, .868)), band=.955, cord=(.868, .955))


def snow_trunks():
    """Short, loose nylon swim trunks that tie in front, over bare legs in big snow boots. His legs show, so it hides nothing."""
    flat = (("b", .10), ("c", -.10), ("d", .08))  # Or the one corner on the outside sticks out.
    legs = [("hem", .785, (.128, 0), .112, .124, body.THIGH, 0, 0, flat), ("thigh", .682, (.139, .002), .106, .120, body.THIGH, .012, 0, flat), ("over", .580, (.142, .002), .114, .133, body.THIGH)]
    points, polygons, _, leather, weights = trousers(legs, [], None)
    cloth = Cloth()
    PANTS, BOOT, SOLE, FUR, LINING = range(5)
    for f, is_boot in zip(polygons, leather):
        if not is_boot and min(points[v].z for v in f) > .64:
            for v in f:
                if f"pants{v}" not in cloth.points:
                    cloth.add(f"pants{v}", points[v], weights[v])
            cloth.polygons.append([f"pants{v}" for v in f])
            cloth.stuff.append(PANTS)
    # One smooth taper from the waist to the hem, and straight down from the seat, instead of in and out with his body.
    for at in cloth.points.values():
        if at.x > .215:
            at.x = float(np.interp(at.z, (.670, .785, .854), (.241, .229, .216)))
        elif at.x > .13 and at.z < .87:  # The corners in front and behind too, or the legs step out from the seat like a shelf.
            at.x = float(np.interp(at.z, (.680, .785, .836), (.194, .182, .172)))
            at.y = float(np.interp(at.z, (.680, .785, .836), (.121, .116, .112) if at.y > 0 else (-.126, -.128, -.128)))
        elif at.z < .87 and at.y < -.05:
            at.y -= .024 if at.x > 0 else .012
    cloth.clear(PANTS, .66, .98, .008, arms=False)
    # Inside the openings the cloth goes up to his thighs.
    low = [n for n, at in cloth.points.items() if at.z < .72]
    middle = sum((cloth.points[n] for n in low), Vector()) / len(low)
    for n in low:
        at = middle.lerp(cloth.points[n], .55)
        cloth.add(n + "_in", (at.x, at.y, cloth.points[n].z + .018), body.THIGH)
    for a, b in zip(low, low[1:] + low[:1]):
        cloth.face([a, b, b + "_in", a + "_in"], LINING, middle + Vector((0, 0, 1)))
    snow_boot(cloth, HIS_TALL_SNOW_BOOT, BOOT, SOLE, FUR)
    cloth.clear(BOOT, .05, .33, .004, arms=False)
    cloth.clear(FUR, .31, .36, .004, arms=False)
    cloth.mirror()
    outside = snow_pants_paint(cloth, HIS_TRUNKS, HIS_TALL_SNOW_BOOT, sorted((own[1], *own[2]) for own in legs), (PANTS, SOLE, FUR))

    def paint(p, n, stuff):  # Dark inside, and in the gap between the legs.
        stuff = np.where((stuff == PANTS) & (np.abs(p[:, 0]) < .014) & (p[:, 2] < .815), LINING, stuff)
        return np.where((stuff == LINING)[:, None], dye(SNOW, np.full(len(p), 15 if SNOW_PATTERN == "retro" else 0)), outside(p, n, stuff))

    return cloth.result(paint)


def snow_ushanka():
    """A trapper hat of quilted nylon, lined with thick fur: a flap turned up in front, one over each ear and the nape, and ski goggles
    pushed up on it. One shape, tight over any squeezed hair."""
    cloth = Cloth()
    SHELL, LINING, FUR, FRAME, GLASS, STRAP, FOAM = range(7)
    HEAD, MIDDLE = {"head": 1}, .010
    core = lambda at: Vector((0, MIDDLE, min(at.z, 1.765)))

    def spot(turn, z, out=0.0):
        """Round the hat, by degrees from the front."""
        share = float(np.interp(z, (1.700, 1.755, 1.795, 1.830, 1.858, 1.878, 1.888), (1, 1.02, .97, .84, .62, .34, .10)))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        reach = (abs(s / .119) ** 2.4 + abs(c / (.134 if c > 0 else .130)) ** 2.4) ** (-1 / 2.4) * share + out
        return Vector((0 if turn in (0, 180) else s * reach, MIDDLE + c * reach, z))

    turns = (0, 18, 36, 52, 64, 78, 92, 106, 120, 140, 160, 180)
    # How far down it comes: to the brow, over the ears, and to the nape.
    rim = lambda turn: float(np.interp(turn, (0, 52, 64, 78, 92, 106, 120, 140, 180), (1.712, 1.708, 1.640, 1.588, 1.580, 1.592, 1.618, 1.630, 1.632)))
    flare = lambda turn: float(np.interp(turn, (52, 78, 106, 140, 180), (0, .004, .006, .010, .014)))
    rows = [[spot(turn, rim(turn) + (1.735 - rim(turn)) * t, .004 + flare(turn) * (1 - t)) for turn in turns] for t in (0, .35, .7, 1)]
    rows += [[spot(turn, z, .004) for turn in turns] for z in (1.765, 1.795, 1.830, 1.858, 1.878, 1.888)]
    cloth.plate("shell", rows, HEAD, SHELL, core, lining=LINING, rims=(0,), thick=.006)
    cloth.add("top", (0, MIDDLE, 1.896), HEAD)
    for c in range(len(turns) - 1):
        cloth.face(f"shell{len(rows) - 1}_{c} shell{len(rows) - 1}_{c + 1} top", SHELL, (0, MIDDLE, 1.70))
    # The flap in front stands against the crown, with its fur outwards.
    ahead = (0, 15, 30, 44, 56)
    high = lambda turn: float(np.interp(turn, (0, 30, 56), (1.862, 1.856, 1.816)))
    cloth.plate("flap", [[spot(turn, 1.703 + (high(turn) - 1.703) * t, out) for turn in ahead] for t, out in ((0, .006), (.06, .017), (.5, .021), (.92, .022 + .006), (1, .018))], HEAD, FUR, core, thick=.010)
    tufts = Tufts(cloth, FUR)
    for r, t in enumerate((.10, .36, .62, .86)):
        for k in range(5):
            turn = (k + (.15 if r % 2 else .6)) * 56 / 5
            at = spot(turn, 1.703 + (high(turn) - 1.703) * t, .020)
            tufts.add(at, (math.sin(math.radians(turn)) * .4, 0, 1), at - core(at), HEAD, long=.036, wide=.014, lift=.007)
    # Fur spills out all along the edge.
    for turn in np.arange(54, 180, 6.5):
        low = rim(turn)
        slope = (rim(turn + 3) - rim(turn - 3)) / .012
        for up, more, long in ((.026, .004, .040), (.004, -.002, .036)):
            at = spot(turn, low + up, .004 + flare(turn) + more)
            tufts.add(at, (0, .25 * np.clip(slope, -1, 1), -1), at - Vector((0, MIDDLE, at.z)), HEAD, long=long, wide=.015, lift=.009)

    # The goggles, resting on the flap, tipped up a little, and their strap round the back.
    def goggle(turn, z, out):
        lift = (z - 1.745) * .16
        return spot(turn, 1.755, 0) + Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0)) * (out * .82 - lift) + Vector((0, 0, z - 1.755))

    notch = lambda turn: .020 * max(0, 1 - turn / 13)
    ends = lambda turn, by: by * max(0, (turn - 20) / 13) ** 1.5
    across, low = (0, 8, 15, 23, 29, 33), 1.77  # As wide as the head.
    bow = lambda turn, z, by: notch(turn) * (z < low) + ends(turn, by if z < low + .008 else -by)
    around = lambda at: Vector((0, MIDDLE, min(max(at.z, 1.752), 1.806)))
    # Thick foam against the hat, a deep frame on it, and glass that bulges out of that.
    cloth.plate("foam", [[goggle(turn, z + bow(turn, z, .012), out) for turn in across] for z, out in ((1.732, .020), (1.728, .034), (1.727, .048), (1.833, .048), (1.832, .034), (1.828, .020))], HEAD, FOAM, around, thick=.004)
    cloth.plate("frame", [[goggle(turn, z + bow(turn, z, .012), out) for turn in across]
                          for z, out in ((1.726, .044), (1.720, .050), (1.720, .066), (1.727, .075), (1.738, .076), (1.822, .076), (1.833, .075), (1.840, .066), (1.840, .050), (1.834, .044))], HEAD, FRAME, around, thick=.004)
    cloth.plate("glass", [[goggle(turn, z + bow(turn, z, .010), out) for turn in across[:-1]]
                          for z, out in ((1.738, .074), (1.745, .084), (1.780, .090), (1.815, .084), (1.822, .074))], HEAD, GLASS, lambda at: Vector((0, MIDDLE, at.z)), thick=.003)
    cloth.plate("strap", [[spot(turn, z + .004 * math.cos(math.radians(turn)), max(.011, .046 - max(0, turn - 29) * .0010)) for turn in (29, 36, 44, 54, 64, 78, 92, 106, 120, 140, 160, 180)] for z in (1.758, 1.800)], HEAD, STRAP, core, thick=.006)
    cloth.mirror()

    def paint(p, n, stuff):
        q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
        side, forward, z = q.T
        row = np.floor(z * DENSITY + .5)
        turn = np.degrees(np.arctan2(side, forward - MIDDLE))
        # The shell: quilted in panels that meet at the top.
        tone = 2 + (n[:, 2] > .45) - (n[:, 2] < -.2)
        radius = np.hypot(side, forward - MIDDLE)
        gore = np.min([radius * np.abs(np.sin(np.radians(turn - at))) for at in (60, 100, 140, 180)], 0)
        tone = np.where((gore < .0045) & (z > 1.655) | (np.abs(z - 1.738) < .0042) & (turn > 50), 0, tone)
        tone = np.where((gore > .0045) & (gore < .0110) & (z > 1.742) & (np.mod(row, 3) == 0), 1, tone)
        tone = np.where(radius < .012, 1, tone)
        frame = 5 + np.clip(2 + (n[:, 2] > .35) - (n[:, 2] < -.35), 0, 4)
        frame = np.where(plate_edge(q, cloth.edges[GLASS]) < .0050, 5, frame)
        slant = p[:, 0] + (z - 1.780) * .8
        glass = np.where(z > 1.798, 10, np.where(z > 1.768, 11, 12))
        glass = np.where((np.abs(slant - .046) < .0095) | (np.abs(slant - .068) < .0042), 13, glass)
        strap = np.where((row == np.floor(1.779 * DENSITY + .5)), 9, 7)
        strap = np.where(plate_edge(q, cloth.edges[STRAP]) < .0050, 6, strap)
        shell = dye(SNOW_HAT, np.select([stuff == FRAME, stuff == GLASS, stuff == STRAP, stuff == FOAM], [frame, glass, strap, 5], tone))
        fur = np.where(stuff == LINING, 1 + (fleece(p) > 3), tufts.tone(q))
        return np.where(((stuff == FUR) | (stuff == LINING))[:, None], dye(SNOW_FUR, fur), shell)

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


def polo_collar(points, polygons, weights, neck, size=1.0):
    """Adds a folded collar to the right half of a shirt, open at the front. neck: which of its points run round from the front to the back.
    Returns what each polygon is: 0 for the shirt, 1 for the collar and 2 for the line round it, which is a strip of its own so that it comes out clean."""
    shirt, kinds = BVHTree.FromPolygons(points, polygons), [0] * len(polygons)
    made, axis = {}, Vector((0, sum(points[i].y for i in neck) / len(neck), 0))

    def on_shirt(at, by):
        near, normal, face, _ = shirt.find_nearest(at)
        if normal.dot(near - Vector((near.x * .35, axis.y, near.z - .05))) < 0:
            normal = -normal
        share = [1 / max((points[i] - near).length, 1e-4) for i in polygons[face]]
        held = {}
        for i, part in zip(polygons[face], share):
            for bone, w in weights[i].items():
                held[bone] = held.get(bone, 0) + w * part / sum(share)
        return near + normal * by, held, normal

    def add(name, at, held, c):
        middle = c == len(neck) - 1
        made[name, c] = len(points)
        points.append(Vector((0 if middle else max(at.x, .002), at.y, at.z)))
        weights.append(dict(held))

    for c, i in enumerate(neck):
        at, held = points[i].copy(), dict(weights[i])
        way = Vector((at.x - axis.x, at.y - axis.y, 0)).normalized()
        t = c / (len(neck) - 1)
        top = at + Vector((0, 0, float(np.interp(t, (0, .2, .5, 1), (.004, .016, .024, .028))) * size)) - way * .003
        aim = at + (Vector((.046, 0, -.044)) if c == 0 else way * .034 + Vector((0, 0, -.030))) * size
        low, low_held, normal = on_shirt(aim, .008)
        half, half_held, half_normal = on_shirt(at.lerp(low, .45), .012)
        mixed = {bone: (held.get(bone, 0) + half_held.get(bone, 0)) / 2 for bone in held | half_held}
        add("inner", at - way * .006 - Vector((0, 0, .012)), held, c)
        add("top", top, held, c)
        add("half", half, mixed, c)
        add("line", half.lerp(low, 1 - .0085 / (low - half).length), low_held, c)
        add("low", low, low_held, c)
        add("under", low - normal * .010, low_held, c)
        add("behind", half - half_normal * .014, mixed, c)

    def face(names, outwards, kind=1):
        kinds.append(kind)
        f = [made[n] for n in names]
        q = [points[i] for i in f]
        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector())
        polygons.append(tuple(f if normal.dot(outwards) > 0 else f[::-1]))

    for c in range(len(neck) - 1):
        k = c + 1
        middle = (points[made["top", c]] + points[made["top", k]]) / 2
        out = Vector((middle.x, middle.y - axis.y, 0)).normalized()
        face([("top", c), ("top", k), ("inner", k), ("inner", c)], -out)
        face([("top", c), ("top", k), ("half", k), ("half", c)], out + Vector((0, 0, 1)))
        face([("half", c), ("half", k), ("line", k), ("line", c)], out + Vector((0, 0, 1)))
        face([("line", c), ("line", k), ("low", k), ("low", c)], out + Vector((0, 0, 1)), 2)
        face([("low", c), ("low", k), ("under", k), ("under", c)], out - Vector((0, 0, 1)), 2)
    face([("top", 0), ("half", 0), ("behind", 0), ("inner", 0)], Vector((-1, .3, -.3)))
    face([("half", 0), ("line", 0), ("low", 0), ("under", 0), ("behind", 0)], Vector((-1, .3, -.3)))
    return kinds


def polo_paint(chain, kinds, tones, opening, yoke, top, logo):
    """The paint function for the polo of a restaurant in Fast Food Feud, for both bodies.

    kinds: from polo_collar(). tones: what tee_tones() gives. opening: how high the front opens. yoke: the row where the red shoulders of Ivory Keep's end. top: the first row of the prints. logo: how many pixels from the middle the one on the chest is.
    """
    def paint(p, n, soft, polygon):
        look, (tone, sleeve, left), kind = POLOS[chain], tones(p, n), np.array(kinds * 2)[polygon]
        across, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 0], p[:, 2]))
        front, back = (n[:, 1] > .3) & ~sleeve, (n[:, 1] < -.3) & ~sleeve
        result = dye(look["cloth"], tone)
        wear = lambda where, palette, tone: np.where(where[:, None], dye(palette, tone), result)
        if chain == "ivory_keep":  # Red from the shoulders down to the battlements of a white castle.
            result = wear(sleeve | (np.abs(p[:, 0]) > logo * .0139) & (p[:, 2] > opening - .085) | (np.abs(p[:, 0]) > logo * .0175) & (p[:, 2] > opening - .12) | (row > yoke + 3 * (np.mod(across + 2, 8) < 5)) & (p[:, 2] > 1.2), look["trim"], tone)
            result = wear(sleeve & (left > -.040) & (tone > 0), look["edge"], tone)
        else:  # Blue, with two pale stripes round the sleeves.
            result = wear(sleeve & (left > -.016) & (tone > 0), look["trim"], tone)
            result = wear(sleeve & ((np.abs(left + .028) < .0045) | (np.abs(left + .046) < .0045)), look["edge"], tone)
        # The buttoned strip down the front.
        strip = front & (np.abs(across) <= 2) & (p[:, 2] < opening + .01) & (p[:, 2] > opening - .105)
        result = wear(strip, look["trim"], tone - (np.abs(across) == 2) - (p[:, 2] < opening - .097))
        for down in (.030, .068):
            result = wear(strip & (across == 0) & (row == int((opening - down) * DENSITY)), look["edge"], np.full(len(p), 4))
        # The logo on the left of the chest, a name tag on the right, and the big print on the back.
        picture, big = POLO_LOGOS[chain], POLO_BACKS[chain]
        marks = np.where(front, stamp(picture, top - row, len(picture.split()[0]) // 2 - across - logo), ".")
        marks = np.where(back, stamp(big, top + 2 - row, len(big.split()[0]) // 2 + across), marks)
        for mark, code in look["inks"].items():
            result = np.where((marks == mark)[:, None], np.array(rgb(code)) * np.where(tone < 3, .86, 1)[:, None], result)  # The folds go through it.
        tag = np.where(front, stamp("""
#########
#.#.##.##
#########
    """, top - 2 - row, 4 - across + logo), " ")
        for mark, code in zip("#.", look["tag"]):
            result = np.where(((tag == mark) & front & (np.abs(across - logo) <= 4) & (np.abs(row - top + 3) <= 1))[:, None], rgb(code), result)
        fold = 3 + (n[:, 2] > .8) - (n[:, 2] < .1)
        return np.select([(kind == 1)[:, None], (kind == 2)[:, None]], [dye(look["trim"], fold), dye(look["edge"], fold)], result)

    paint.by_polygon = True
    return paint


def work_polo(chain):
    """A polo shirt that hangs like the band tee, with a folded collar."""
    chest, collar = {"chest": 1}, {"chest": .75, "clavicle": .25}
    neck = [((0, .13, 1.418), chest), ((.040, .09, 1.452), chest), ((.072, .04, 1.486), collar), ((.088, -.008, 1.510), collar),
            ((.064, -.084, 1.503), collar), ((0, -.105, 1.490), chest)]
    points, polygons, weights, tones = loose_tee(neck)
    opening, order = points["neck0"].z, list(points)
    points, weights = list(points.values()), [weights[n] for n in order]
    kinds = polo_collar(points, polygons, weights, [order.index(f"neck{i}") for i in range(6)])
    return points, polygons, polo_paint(chain, kinds, tones, opening, 178, 174, 12), kinds, weights


def colbys_polo():
    return work_polo("colbys")


def ivory_keep_polo():
    return work_polo("ivory_keep")


def paint_khakis(p, n, middle, waist, hips, shoe, sole, lining=False):
    """Pressed khakis with a black belt, over black work shoes. For both bodies.

    middle: where the crease down the middle of the leg is at each height. waist: the bottom and top of the waistband.
    hips: how much broader than hers, and the middle and half the width of the pockets behind.
    """
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
    across = np.where(p[:, 0] < 0, -1, 1) * n[:, 0]
    front, back, outside = n[:, 1] > .45, n[:, 1] < -.45, across > .6
    within = lambda v, low, high: (v > low) & (v < high)
    near = lambda a, b: np.hypot(side - a[0] - (t := np.clip(((side - a[0]) * (b[0] - a[0]) + (z - a[1]) * (b[1] - a[1])) / math.dist(a, b)**2, 0, 1)) * (b[0] - a[0]), z - a[1] - t * (b[1] - a[1]))
    line = lambda where, *ends, width=.0048: where & (near(*ends) < width)
    broad, pocket, half = hips
    core = np.floor(middle(z) * DENSITY + .5)
    tone = np.full(len(p), 3)
    # Creases at the hips, behind the knees and over the shoes, and the one ironed down the front.
    dark = line(front, (.026, .862), (.088 * broad, .836)) | line(front, (.036, .826), (.080 * broad, .792)) | line(back, (.030, .776), (.100 * broad, .752))
    for high, slant in ((.520, -.018), (.474, .020)):
        dark |= back & (np.abs(z - high - slant * (side - middle(z)) / .06) < .0045) & (np.abs(side - middle(z)) < .050)
    tone = tone - dark - ((n[:, 2] < -.22) & (z < .24)) + ((n[:, 2] > .25) & (z < .24))
    pressed = (front | back) & within(z, .10, .840)
    tone = np.where(pressed & (column == core), 5, np.where(pressed & (column == core + 1), 2, tone))
    # Seams: down the outside, the fly, the slanted pockets in front, and one with a button on either side behind.
    tone = np.where(outside & (deep == 0) & (z < waist[0]), 2, tone)
    tone = np.where((column == 0) & within(z, .82, waist[0]) & (front | back), 1, tone)
    tone = np.where(front & (column == 4) & within(z, .880, waist[0]) | line(front, (.031, .880), (.004, .860), width=.004), 2, tone)
    tone = np.where(line(~back & (z < waist[0]), (.094 * broad, waist[0]), (.136 * broad, waist[0] - .085), width=.004), 1, tone)
    welt = back & (np.abs(side - pocket) < half) & np.isin(row, np.floor(.872 * DENSITY) + np.arange(3))
    tone = np.where(welt, np.where(row == np.floor(.872 * DENSITY) + 1, 1, 2), tone)
    tone = np.where(back & (np.abs(side - pocket) < .0045) & (row == np.floor(.872 * DENSITY) - 2), 1, tone)
    # The waistband, with a belt through its loops.
    band = within(z, waist[0], waist[1])
    tone = np.where(band, 7 + (np.abs(z - sum(waist) / 2) < .006), tone)
    tone = np.where(band & (row == np.floor(waist[0] * DENSITY) + 1), 2, tone)
    loop = np.isin(column - np.round(9 * (broad - 1)), (9, 10)) & (front | back) | outside & (np.abs(deep) < 1.5) | back & (column == 0)
    tone = np.where(band & loop, 4, tone)
    tone = np.where(band & front & (column <= 3), np.where(column == 3, 9, np.where(np.abs(z - sum(waist) / 2) < .006, 7, 10)), tone)
    tone = np.where((n[:, 2] > .8) & (z > waist[1] - .006), 1, tone)
    tone = np.where(lining, 0, tone)
    # Plain shoes: a shine on the toe, and laces.
    toe, heel = .150 * broad, -.080 * broad
    black = 12 + (n[:, 2] > .5) - (n[:, 2] < -.3) + ((n[:, 2] > .55) & (forward > toe * .88) & (np.mod(column + deep, 3) > 0))
    lane = np.abs(side - (.046 if broad == 1 else .180))
    black = np.where((lane < .020) & within(forward, .040, .100) & (n[:, 2] > .25), np.where(np.mod(deep, 3) == 0, 14, 11), black)
    rubber = 15 + (row > 1)
    return dye(KHAKI, np.select([sole, shoe], [rubber, black], tone))


def khakis():
    """Straight work khakis with a crease ironed down the front, resting on a pair of black shoes."""
    legs = [("hem", .765, (.116, .000), .104, .119, body.THIGH),
            ("thigh", .640, (.128, -.002), .098, .111, body.THIGH),
            ("over", .556, (.139, .001), .092, .104, body.THIGH),
            ("knee", .508, (.144, .004), .090, .102, KNEE_WEIGHTS),
            ("under", .458, (.147, -.008), .091, .103, body.SHIN),
            ("calf", .345, (.155, -.034), .093, .107, body.SHIN)]
    folds = [(.200, .093, .112, .004, 90, ()), (.128, .096, .118, .016, 100, (("d", -.03),)), (.108, .091, .112, .016, 90, ()), (.056, .098, .126, .034, -90, ())]

    def paint(p, n, soft, boot):
        boot = np.array(boot, dtype=bool)
        middle = lambda z: np.interp(z, [.06] + [leg[1] for leg in legs][::-1], [.166] + [leg[2][0] for leg in legs][::-1])
        return paint_khakis(p, n, middle, (.936, .976), (1.25, .100, .034), boot, boot & (p[:, 2] < .0245))

    return trousers(legs, folds, paint, waist=.976)


VISORS = {"colbys": dict(band=COLBY_BLUE, brim=COLBY_NAVY, edge=COLBY_CREAM, accent=COLBY_BLUE, inks={"w": "e6decb", "n": "1a3056"}, logo="""
..wwwwwww..
.wwwnnnwww.
wwwnwwwwwww
wwwnwwwwwww
.wwwnnnwww.
..wwwwwww..
"""), "ivory_keep": dict(band=IVORY_CLOTH, brim=IVORY_RED, edge=IVORY_CLOTH, accent=IVORY_RED, inks={"r": "982c29"}, logo="""
r.r...r.r
rrr.r.rrr
rrrrrrrrr
rrrr.rrrr
rrr...rrr
""")}


def drive_thru_visor(chain):
    """A work visor with a headset over it. It sits right on the skin and leaves the hair alone, so thick hair covers parts of it."""
    cloth, look = Cloth(), VISORS[chain]
    BAND, LINING, BRIM, EDGE, PLASTIC, FOAM, SHELL = range(7)
    HEAD, MIDDLE, skull = {"head": 1}, -.005, bare_skull()
    turns = (0, 10, 20, 30, 42, 56, 72, 90, 108, 126, 144, 162, 180)  # From the front round to the back.
    way = lambda turn: Vector((0 if turn in (0, 180) else math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))

    def reach(turn, z):
        """How far the skin is, at its furthest round here."""
        return max(skull.ray_cast(Vector((1e-4, MIDDLE, z + up)), way(turn + aside + .01))[3] or 0 for up in (-.008, 0, .008) for aside in (-7, 0, 7))

    top = lambda turn: float(np.interp(turn, (0, 42, 90, 180), (1.772, 1.768, 1.755, 1.752)))
    low = lambda turn: float(np.interp(turn, (0, 42, 90, 180), (1.722, 1.722, 1.728, 1.728)))
    spot = lambda turn, z, by: Vector((0, MIDDLE, z)) + way(turn) * (by + max(reach(turn, low(turn)), reach(turn, (low(turn) + top(turn)) / 2)) - .10 * max(z - low(turn) - .015, 0))
    core = Vector((0, MIDDLE, 1.745))
    for c, turn in enumerate(turns):
        for name, z, by in (("low", low(turn), .006), ("top", top(turn), .006), ("lowin", low(turn), .001), ("topin", top(turn), .001)):
            cloth.add(f"{name}{c}", spot(turn, z, by), HEAD)
    for c in range(len(turns) - 1):
        cloth.face(f"low{c} low{c + 1} top{c + 1} top{c}", BAND, core)
        cloth.face(f"lowin{c} lowin{c + 1} topin{c + 1} topin{c}", LINING, core, True)
        cloth.face(f"top{c} top{c + 1} topin{c + 1} topin{c}", BAND, (0, 0, 0))
        cloth.face(f"low{c} low{c + 1} lowin{c + 1} lowin{c}", BAND, (0, 0, 9))
    if chain == "ivory_keep":  # Battlements along the front.
        for k, (a, b) in enumerate(((0, 6), (14, 26), (34, 46), (54, 66))):
            for end, turn in (("a", a), ("b", b)):
                for level, z in (("0", top(turn) - .002), ("1", top(turn) + .014)):
                    for face, by in (("out", .006), ("in", .001)):
                        at = spot(turn, top(turn), by)
                        cloth.add(f"merlon{k}{end}{level}{face}", (at.x, at.y, z), HEAD)
            m = f"merlon{k}"
            heart = spot((a + b) / 2, top(a), .0035) + Vector((0, 0, .006))
            cloth.face(f"{m}a0out {m}b0out {m}b1out {m}a1out", BAND, heart)
            cloth.face(f"{m}a0in {m}b0in {m}b1in {m}a1in", BAND, heart)
            cloth.face(f"{m}a1out {m}b1out {m}b1in {m}a1in", BAND, heart)
            cloth.face(f"{m}b0out {m}b1out {m}b1in {m}b0in", BAND, heart)
            if a:
                cloth.face(f"{m}a0out {m}a1out {m}a1in {m}a0in", BAND, heart)

    # The brim, arched from side to side.
    arc = (0, 12, 24, 36, 48, 60, 70)
    for c, turn in enumerate(arc):
        root = spot(turn, low(turn) + .005, .004)
        long = .074 * max(math.cos(math.radians(turn * 90 / 72)), 0) ** .55
        for r, t in enumerate((0, .55, 1 - .008 / max(long, .016), 1)):
            at = root + way(turn * .80) * long * t + Vector((0, 0, -.020 * t * t * long / .074 - .016 * math.sin(math.radians(turn)) ** 2 * t))
            cloth.add(f"brim{r}_{c}", at, HEAD)
            cloth.add(f"beneath{r}_{c}", at - Vector((0, 0, .005)), HEAD)
    for c in range(len(arc) - 1):
        for r in range(3):
            names = [f"brim{r}_{c}", f"brim{r}_{c + 1}", f"brim{r + 1}_{c + 1}", f"brim{r + 1}_{c}"]
            cloth.face(names, EDGE if r == 2 else BRIM, (0, .1, 0))
            cloth.face([n.replace("brim", "beneath") for n in names], BRIM, (0, .1, 9))
        cloth.face(f"brim3_{c} brim3_{c + 1} beneath3_{c + 1} beneath3_{c}", EDGE, core)

    # The headset: a strap over the top of the head, outside the band of the visor.
    strap = (0, 15, 30, 45, 60, 72, 82, 90)
    for c, angle in enumerate(strap):
        a = math.radians(angle)
        for s, y in (("f", .006), ("b", -.022)):
            ray = Vector((math.sin(a), 0, math.cos(a)))
            far = max(skull.ray_cast(Vector((1e-4, y + more, 1.700)), ray)[3] or 0 for more in (-.008, 0, .008))
            far += float(np.interp(angle, (0, 30, 50, 90), (.005, .008, .0125, .0125)))
            for name, by in (("over", .005), ("below", 0)):
                at = Vector((0, y, 1.700)) + ray * (far + by)
                cloth.add(f"{name}{c}{s}", (0 if c == 0 else at.x, at.y, at.z), HEAD)
    for c in range(len(strap) - 1):
        k = c + 1
        cloth.face(f"over{c}f over{k}f over{k}b over{c}b", PLASTIC, (0, 0, 1.70))
        cloth.face(f"below{c}f below{k}f below{k}b below{c}b", PLASTIC, (0, 0, 1.70), True)
        cloth.face(f"over{c}f over{k}f below{k}f below{c}f", PLASTIC, (.05, -1, 1.75))
        cloth.face(f"over{c}b over{k}b below{k}b below{c}b", PLASTIC, (.05, 1, 1.75))
    # A cup over each ear: foam, then a shell that narrows to a coloured cap.
    EAR, sides = Vector((0, -.008, 1.672)), 10
    rings = (("pad0", .082, .030, FOAM), ("pad1", .088, .039, FOAM), ("pad2", .101, .039, FOAM), ("cup0", .1015, .035, PLASTIC), ("cup1", .111, .033, PLASTIC), ("cap", .115, .023, SHELL))
    for name, x, wide, _ in rings:
        for k in range(sides):
            a = math.tau * (k + .5) / sides
            cloth.add(f"{name}_{k}", (x, EAR.y + math.cos(a) * wide * .92, EAR.z + math.sin(a) * wide), HEAD)
    for (name, _, _, _), (after, _, _, stuff) in zip(rings, rings[1:]):
        for k in range(sides):
            m = (k + 1) % sides
            cloth.face(f"{name}_{k} {name}_{m} {after}_{m} {after}_{k}", PLASTIC if stuff == SHELL else stuff, (.090, EAR.y, EAR.z))
    cloth.face([f"cap_{k}" for k in range(sides)], SHELL, (0, EAR.y, EAR.z))
    cloth.face([f"pad0_{k}" for k in range(sides)], FOAM, (1, EAR.y, EAR.z))
    cloth.mirror()

    # The microphone, only on the left: a thin arm from the cup to beside the mouth.
    path = [Vector(at) for at in ((-.108, .012, 1.660), (-.113, .040, 1.640), (-.108, .074, 1.620), (-.090, .108, 1.606), (-.064, .134, 1.600))]
    tip = [path[-1] + (path[-1] - path[-2]).normalized() * by for by in (-.002, .005, .017, .024)]

    def tube(title, spots, wides, stuff, count):
        for i, at in enumerate(spots):
            along = (spots[min(i + 1, len(spots) - 1)] - spots[max(i - 1, 0)]).normalized()
            up = (Vector((0, 0, 1)) - along * along.z).normalized()
            aside = along.cross(up)
            for k in range(count):
                a = math.tau * (k + .5) / count
                cloth.add(f"{title}{i}_{k}", at + (up * math.sin(a) + aside * math.cos(a)) * wides[i], HEAD)
        for i in range(len(spots) - 1):
            for k in range(count):
                m = (k + 1) % count
                cloth.face(f"{title}{i}_{k} {title}{i}_{m} {title}{i + 1}_{m} {title}{i + 1}_{k}", stuff, (spots[i] + spots[i + 1]) / 2)
        for i, inside in ((0, spots[1]), (len(spots) - 1, spots[-2])):
            cloth.face([f"{title}{i}_{k}" for k in range(count)], stuff, inside)

    tube("arm", path, [.0042] * len(path), PLASTIC, 4)
    tube("mic", tip, [.006, .0115, .0115, .006], FOAM, 6)

    def paint(p, n, stuff):
        across, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 0], p[:, 1], p[:, 2]))
        tone = 3 + (n[:, 2] > .7) - (n[:, 2] < -.4)
        band = dye(look["band"], np.where(row == 221, 2, tone))  # Sewn along the bottom.
        picture = look["logo"]
        marks = np.where(n[:, 1] > .6, stamp(picture, 226 - row, len(picture.split()[0]) // 2 - across), ".")
        for mark, code in look["inks"].items():
            band = np.where((marks == mark)[:, None], rgb(code), band)
        brim = dye(look["brim"], np.where(n[:, 2] < -.3, 1, tone - 1 + (n[:, 2] > .85)))
        plastic = dye(HEADSET, 2 + (n[:, 2] > .5) - (n[:, 2] < -.5))
        foam = dye(HEADSET, 1 - (np.mod(deep + across + row, 3) == 0))
        cap = dye(look["accent"], 3 + (row > 214) - (row < 213))
        return np.select([(stuff == kind)[:, None] for kind in (LINING, BRIM, EDGE, PLASTIC, FOAM, SHELL)], [dye(look["band"], np.full(len(p), 1)), brim, dye(look["edge"], np.full(len(p), 3)), plastic, foam, cap], band)

    points, polygons, painted, *_ = cloth.result(paint)
    return points, polygons, painted, [kind == EDGE for kind in cloth.stuff], None, None, None, None, False


def colbys_visor():
    return drive_thru_visor("colbys")


def ivory_keep_visor():
    return drive_thru_visor("ivory_keep")


# Custard (0-5), the waffle cone (6-10), the blue sleeves and legs (11-15), the shoes (16-19), the lining (20), and the badge: navy, white (21-22).
CONE_SUIT = ["93805a", "b5a179", "d2bf94", "e2d2aa", "ebdebd", "f4ead0"] + ["6b4220", "93602f", "b57d42", "cc9654", "dfb074"] + COLBY_BLUE + ["8f8d86", "b8b5ac", "d6d3c9", "ebe8de"] + ["5c4a33"] + ["1a3056", "efe8d6"]
# Each tier of custard: from where to where, half its width, its front and its back. The first is only what the drips hang from. The third goes round the head. cone: height, half its width, front and back.
HIS_CONE = dict(
    tiers=((1.195, 1.215, .246, .240, -.190), (1.215, 1.522, .292, .250, -.212), (1.522, 1.800, .172, .153, -.158), (1.800, 1.905, .140, .122, -.132), (1.905, 1.985, .092, .080, -.090), (1.985, 2.040, .052, .042, -.052)),
    cone=((1.204, .264, .254, -.202), (1.060, .254, .252, -.196), (.860, .214, .234, -.172), (.660, .142, .198, -.114), (.450, .020, .110, .066)), neck=(1.470, 1.560), face=(1.545, 1.755, .080), waist=.970, badge=(1.005, .138, .056), curl=1.0, drip=1.0, ball=(.236, -.022, 1.400), puff=1.0)


FLOPPY = .5  # How much of the swing of its bones the top of a mascot's costume takes over. The rest follows the head.


def custard_cone(shape=HIS_CONE, limbs=None):
    """The mascot of Colby's, a stuffed costume worn alone: tiers of custard from the ribs to over the head, with a hole for the face, in a stiff waffle cone that comes to a point between the knees. The legs come out of its sides.
    shape: everything that depends on the body, as in HIS_CONE above. limbs: as in hot_dog()."""
    cloth = Cloth()
    CUSTARD, WAFFLE, DRIP, LIMB, SHOE, LINING, RIM = range(7)
    (limbs or hot_dog_limbs)(cloth, LIMB, SHOE)
    # A short puffed sleeve of custard on each arm, that comes out of the middle of a roll.
    ring = lambda name: [body.verts[body.points[name + k]] for k in "pqrstv"]
    ball, elbow, thick = Vector(shape["ball"]), sum(ring("arm4"), Vector()) / 6, max((at - sum(ring("arm3"), Vector()) / 6).length for at in ring("arm3"))
    bare = [not any(n.startswith("shirt_") and cloth.points[n].z > ball.z - .035 for n in f) for f in cloth.polygons]  # Nothing may show through at the shoulder.
    cloth.polygons, cloth.stuff = [f for f, keep in zip(cloth.polygons, bare) if keep], [of for of, keep in zip(cloth.stuff, bare) if keep]
    thick *= shape["puff"]
    way = (elbow - ball).normalized()
    one = way.cross(Vector((0, 1, 0))).normalized()
    two = way.cross(one)
    for r, (along, size) in enumerate(((-.60, .95), (.0, 1.26), (.60, 1.36), (1.05, 1.34), (1.36, 1.20), (1.44, 1.04), (1.30, .80))):
        for c in range(12):
            a = math.tau * c / 12
            cloth.add(f"puff{r}_{c}", ball + way * along * thick + (one * math.cos(a) + two * math.sin(a)) * thick * size, {"shoulder": .3, "upper_arm": .7})
    for r in range(6):
        for c in range(12):
            d = (c + 1) % 12
            cloth.face([f"puff{r}_{c}", f"puff{r}_{d}", f"puff{r + 1}_{d}", f"puff{r + 1}_{c}"], LINING if r == 5 else DRIP, ball + way * thick * ((-.1, .3, .8, 1.0, 1.1, 1.44)[r]), r == 5)
    cloth.mirror()
    tiers, cone, (low, high), (chin, brow, cheek), waist = shape["tiers"], shape["cone"], shape["neck"], shape["face"], shape["waist"]
    hem, chest = cone[-1][0], low - .25
    floppy = (tiers[4][0], tiers[5][0], tiers[5][1], tiers[5][1] + .075 * shape["curl"])
    cloth.strip("curl", [Vector((0, (tiers[4][3] + tiers[4][4]) / 2, z)) for z in floppy], "head")  # The top swings with the head.

    def held(at):
        z = at.z
        if z > floppy[0] - .03:
            k = float(np.interp(z, (floppy[0] - .03, floppy[0] + .03, floppy[1] + .02, floppy[2] + .01), (0, 1, 2, 3)))
            swung = {bone: w * FLOPPY for i, bone in enumerate(("curl_0", "curl_1", "curl_2"), 1) if (w := max(1 - abs(k - i), 0)) > .001}
            return swung | {"head": 1 - sum(swung.values())}
        if z > low:
            nod = float(np.interp(z, (low, high), (0, 1)))
            return {bone: w for bone, w in (("chest", 1 - nod), ("head", nod)) if w > .001}
        parts = float(np.interp(z, (waist, waist + .10, chest - .04, chest + .06), (0, 1, 1, 2)))
        still = {bone: w for bone, w in (("hips", 1 - min(parts, 1)), ("spine", 1 - abs(parts - 1) if parts else 0), ("chest", max(parts - 1, 0))) if w > .001}
        return still

    add = lambda name, at: cloth.add(name, at, held(Vector(at)))

    def round_(turn, wide, front, back, z, size=1.0, out=0.0):
        a, middle = math.radians(turn), (front + back) / 2
        s, c = math.sin(a), math.cos(a)
        full = (abs(s) ** 2.2 + abs(c) ** 2.2) ** (-1 / 2.2)
        return Vector((s * full * (wide * size + out), middle + c * full * ((front - back) / 2 * size + out), z))

    # --- The custard. Every tier bulges out over the one below, and they lean to and fro, like something squeezed from a machine.
    COLUMNS = 20
    lean = lambda turn, z: float(np.interp(z, (tiers[0][0], tiers[1][0], low - .03, low, brow + .03, tiers[3][0], tiers[-1][1]), (0, .020, .012, 0, 0, .012, .016))) * math.sin(math.radians(turn + 40))
    bulge = (.95, 1, 1.03, 1, .95)  # The sides of the one round the head are rounder than its front, where the hole is.
    face_rows = [chin, chin + (brow - chin) * .22, (chin + brow) / 2, chin + (brow - chin) * .78, brow]
    levels = []
    for k, (start, end, *_) in enumerate(tiers):
        tall = end - start
        if k == 2:
            levels += [(start, .84, k), (start + .018, .91, k)]
            first = len(levels)
            levels += [(z, 1, k) for z in face_rows] + [(end - (end - brow) * .30, .84, k)]
        else:
            levels += [(start + tall * t, size, k) for t, size in (((0, .84), (.12, .95), (.34, 1), (.66, 1), (.89, .93)) if k == 1 else ((0, .90), (.14, .975), (.36, 1), (.64, .985), (.88, .90)))]  # The arms come out of the middle of the second, so it is full up to the shoulders.
    spot = lambda turn, z, size, k, out=0.0: round_(turn, *tiers[k][2:], z, size, out)
    half_tall, middle_z = (brow - chin) / 2, (chin + brow) / 2
    edge = {(0, -2): (-.50, -.90), (0, -1): (-.28, -.98), (0, 0): (0, -1), (1, -2): (-.88, -.56), (2, -2): (-1, 0), (3, -2): (-.90, .56), (4, -2): (-.52, .90), (4, -1): (-.28, .98), (4, 0): (0, 1)}
    edge |= {(r, -c): (-x, z) for (r, c), (x, z) in edge.items()}
    hole = {}
    for r, (z, size, k) in enumerate(levels):
        for c in range(COLUMNS):
            around = c if c <= 10 else c - COLUMNS
            name, at = f"tier{r}_{c}", spot(around * 18, z, size * (bulge[r - first] if 0 <= r - first < 5 and abs(around) > 2 else 1), k)
            if (r - first, around) in edge:
                across, up = edge[r - first, around]
                turn = 0
                while abs(spot(turn, z, 1, k).x) < abs(across * cheek):
                    turn += .5
                at = spot(math.copysign(turn, across), middle_z + up * half_tall, 1, k)
                hole[name] = at
            else:
                at.z += lean(around * 18, z)
            add(name, at)
    for r in range(len(levels) - 1):
        for c in range(COLUMNS):
            d = (c + 1) % COLUMNS
            if first <= r < first + 4 and c in (18, 19, 0, 1):
                continue
            z = (levels[r][0] + levels[r + 1][0]) / 2
            _, _, _, front, back = tiers[levels[r][2]]
            ledge = levels[r][2] != levels[r + 1][2]
            cloth.face([f"tier{r}_{c}", f"tier{r}_{d}", f"tier{r + 1}_{d}", f"tier{r + 1}_{c}"], CUSTARD, (0, (front + back) / 2, z - (.05 if ledge else 0)))
    # The curl on top, that droops to one side.
    top, by = levels[-1], shape["curl"]
    middle = (tiers[-1][3] + tiers[-1][4]) / 2
    path = [Vector((x * by, middle, top[0] + z * by)) for x, z in ((0, .022), (.004, .046), (.018, .066), (.040, .072), (.058, .060), (.066, .044))]
    for i, (at, thick) in enumerate(zip(path, (.040, .031, .024, .018, .012, .004))):
        way = (path[min(i + 1, 5)] - path[max(i - 1, 0)]).normalized()
        one = Vector((way.z, 0, -way.x))
        for c in range(10):
            a = math.radians(c * 36)
            cloth.add(f"curl{i}_{c}", at + (one * math.sin(a) + Vector((0, math.cos(a), 0))) * thick * by, held(Vector((0, 0, floppy[1] + .015 if i == 0 else floppy[2] + .01))))
    last = len(levels) - 1
    for c in range(10):
        d = (c + 1) % 10
        cloth.face([f"tier{last}_{2 * c}", f"tier{last}_{2 * c + 1}", f"tier{last}_{2 * d}", f"curl0_{d}", f"curl0_{c}"], CUSTARD, path[0] - Vector((0, 0, .06)))
        for i in range(5):
            cloth.face([f"curl{i}_{c}", f"curl{i}_{d}", f"curl{i + 1}_{d}", f"curl{i + 1}_{c}"], CUSTARD, (path[i] + path[i + 1]) / 2)
    cloth.face([f"curl5_{c}" for c in range(10)], CUSTARD, path[4])
    # The hole's rim, a padded roll that turns in to the cheeks.
    ring = sorted(hole, key=lambda n: math.atan2(hole[n].x, hole[n].z - middle_z))
    for title, size, out in (("roll", 1.05, .012), ("lip", .95, .010), ("deep", .90, -.085)):
        for n in ring:
            at = hole[n]
            add(f"{title}_{n}", (at.x * size, at.y + out, middle_z + (at.z - middle_z) * size))
    for a, b in zip(ring, ring[1:] + ring[:1]):
        around = (hole[a] + hole[b]) / 2
        core = Vector((around.x * .97, around.y - .004, middle_z + (around.z - middle_z) * .97))
        for one, two in (("", "roll_"), ("roll_", "lip_")):
            cloth.face([one + a, one + b, two + b, two + a], RIM, core)
        cloth.face(["lip_" + a, "lip_" + b, "deep_" + b, "deep_" + a], LINING, (0, around.y - .04, middle_z), True)

    # --- The cone, stuffed and stiff, with a blunt point, and drips of custard sewn on over the top of it
    size_at = lambda z: [float(np.interp(z, [c[0] for c in cone][::-1], [c[k] for c in cone][::-1])) for k in (1, 2, 3)]
    on_cone = lambda turn, z, out=0.0: round_(turn, *size_at(z), z, 1, out)
    SIDES, heights = 24, [float(z) for z in np.linspace(cone[0][0], hem, 13)]
    for r, z in enumerate(heights):
        for c in range(SIDES):
            add(f"cone{r}_{c}", on_cone(c * 360 / SIDES, z))
    for r in range(len(heights) - 1):
        for c in range(SIDES):
            d = (c + 1) % SIDES
            cloth.face([f"cone{r}_{c}", f"cone{r}_{d}", f"cone{r + 1}_{d}", f"cone{r + 1}_{c}"], WAFFLE, (0, (size_at(heights[r + 1])[1] + size_at(heights[r + 1])[2]) / 2, heights[r] + .02))
    add("tip", (0, (cone[-1][2] + cone[-1][3]) / 2, hem - .010))
    for c in range(SIDES):
        cloth.face([f"cone{len(heights) - 1}_{c}", f"cone{len(heights) - 1}_{(c + 1) % SIDES}", "tip"], WAFFLE, (0, (cone[-1][2] + cone[-1][3]) / 2, hem + .03))
    DROPS = 48
    long = [.030, .044, .066, .074, .060, .036, .028, .034, .048, .046, .032, .026, .040, .074, .096, .100, .082, .046]
    for c in range(DROPS):
        turn, reach = c * 360 / DROPS, long[c % len(long)] * shape["drip"] if c < DROPS - 6 else long[c % len(long) % 6 + 6] * shape["drip"]
        for r, (z, out) in enumerate(((tiers[0][0] + .060, -.040), (tiers[0][0] + .006, .020), (tiers[0][0] - reach * .70, .017), (tiers[0][0] - reach * .94, .012), (tiers[0][0] - reach, -.002))):
            add(f"drip{r}_{c}", on_cone(turn, z, out))
    for r in range(4):
        for c in range(DROPS):
            d = (c + 1) % DROPS
            q = [f"drip{r}_{c}", f"drip{r}_{d}", f"drip{r + 1}_{d}", f"drip{r + 1}_{c}"]
            at = sum((cloth.points[n] for n in q), Vector()) / 4
            cloth.face(q, DRIP, (at.x * .5, at.y * .5, at.z + (.03 if r > 1 else -.03 if r == 0 else 0)))
    creases = [(tiers[k][0], k) for k in range(1, len(tiers))]
    height, half_wide, half_tall_ = shape["badge"]
    letters = "\n".join(POLO_BACKS["colbys"].split()[15:20])

    def paint(p, n, stuff):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (x, y, z))
        flat = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        shade = (n[:, 2] > .40).astype(int) - (n[:, 2] < -.30)
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        # Felt custard: calm, with a few soft tufts, and darker in the creases, where the tiers are sewn together.
        custard = 3 + shade + (chance(np.floor((flat + 2 * np.mod(np.floor(row / 2), 2)) / 3), np.floor(row / 2)) > .985)
        turned = np.degrees(np.arctan2(x, y - middle * 0))
        for at, k in creases:
            up = z - at - np.array([lean(t, at) for t in turned])
            custard = np.where((up > -.004) & (up < .010), 1, np.where((up > .020) & (up < .0278) & (np.mod(flat, 6) < 3), 1, custard))
        custard = np.where((column == 0) & (y < 0) & (n[:, 2] < .7), 1, custard)  # The seam down the back.
        # Quilted waffle: lines both ways, with a light edge.
        corner = [int(.75 * v * DENSITY) for v in (cone[1][1], (cone[1][2] - cone[1][3]) / 2)]  # Round the corners, so that the lines go on there.
        ahead = deep - int((cone[1][2] + cone[1][3]) / 2 * DENSITY)
        round_to = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), np.where(n[:, 1] > 0, np.abs(column), 2 * corner[0] + 2 * corner[1] - np.abs(column)), corner[0] + corner[1] - ahead)
        one, two = np.mod(round_to + row, 12), np.mod(round_to - row, 12)
        waffle = 8 + (np.minimum(one, two) == 1) - 2 * ((one == 0) | (two == 0))
        waffle = np.where((n[:, 1] < -.3) & (column == 0), 6, waffle)
        # The badge: navy felt, sewn on with white thread.
        far = np.hypot(x / half_wide, (z - height) / half_tall_)
        front = n[:, 1] > .25
        badge = np.where(front & (far < 1), 21, waffle)
        badge = np.where(front & (far < 1) & (far > .88) & (np.mod(np.floor(np.arctan2((z - height) * 2, x) * 9), 2) == 0), 22, badge)
        marks = stamp(letters, int(height * DENSITY + .5) + 2 - row, 12 - column)
        badge = np.where(front & (marks == "w"), 22, badge)
        limb = 13 + (n[:, 2] > .35) - (n[:, 2] < -.35)
        shoe = np.where(z < .022, 16, 18 + (n[:, 2] > .5) - (n[:, 1] < -.5))
        drips = 3 + shade
        rolled = 4 + (n[:, 2] > .4) - (n[:, 2] < -.4) * 2
        return dye(CONE_SUIT, np.select([stuff == WAFFLE, stuff == DRIP, stuff == LIMB, stuff == SHOE, stuff == LINING, stuff == RIM], [badge, drips, limb, shoe, np.full(len(p), 20), rolled], np.clip(custard, 0, 5)))

    points, polygons, painted, _, *rest = cloth.result(paint, exact=True)
    return points, polygons, painted, cloth.stuff, *rest


# Grey felt (0-5), red felt (6-9), ivory (10-12), the lining and what is embroidered in black (13-14), the belt (15-17), gold buttons (18-19), and the flecks in the grey felt (20-23).
KNIGHT_PLUSH = ["4a4b50", "67686d", "828388", "97989c", "a9aaad", "bcbcbe"] + IVORY_RED[1:] + ["b9b2a0", "d8d1bf", "e7e1d1"] + ["202228", "33363e"] + ["432a18", "63401f", "85592f"] + ["a8802f", "d6b04f"] + ["7b7c81", "8d8e92", "a0a1a4", "b3b3b5"]
HIS_KNIGHT = HIS_PIG | dict(
    cleft=0, legs=(*HIS_PIG["legs"][:6], (.245, .161, -.048, .040, body.SHIN), (.190, .168, -.046, .050, body.SHIN), (.160, .171, -.045, .040, body.SHIN), (.128, .172, -.040, .046, body.SHIN)),
    visor=(1.722, 1.0), plume=(1.0, .026), pads=1.0, tabard=(.118, .150, .212, 1.000, .700), emblem=(1.330, True))


def knight_onesie(shape=HIS_KNIGHT):
    """The mascot of Ivory Keep, worn alone: a cartoon knight sewn from felt, with a stuffed helmet for a hood, its visor up, a red plume,
    padded shoulders, knees and gauntlets, and a red tabard with the castle on it. shape: like HIS_PIG, and how high the visor turns and how big it is,
    how big and thick the plume, how big the pads, the tabard's half width at the belt, the chest and the shoulders, its belt and hem, and the top of the castle, and if it is the big one."""
    cloth = Cloth()
    PLUSH, SLEEVE, CUFF, LINING, HOOD, RIM, BOOT, VISOR, PLUME, PAD, GAUNTLET, TABARD, BUTTON, SLIT, TRIM, THREAD = range(16)
    on_hood, axis, middles, _, opening = plush_suit(cloth, shape, (PLUSH, SLEEVE, CUFF, LINING, HOOD, RIM, BOOT))
    hooded, (chin, brow, cheek), pads = shape["hooded"], shape["opening"], shape["pads"]
    suit = BVHTree.FromPolygons(list(cloth.points.values()), [[list(cloth.points).index(n) for n in f] for f in cloth.polygons])

    def pad(title, rows, holds, stuff, core):
        """A stuffed piece from rows of points."""
        for r, row in enumerate(rows):
            for c, at in enumerate(row):
                cloth.add(f"{title}{r}_{c}", at, holds)
        for r in range(len(rows) - 1):
            for c in range(len(rows[0]) - 1):
                cloth.face([f"{title}{r}_{c}", f"{title}{r}_{c + 1}", f"{title}{r + 1}_{c + 1}", f"{title}{r + 1}_{c}"], stuff, core)

    # --- The helmet: a visor pushed up over the brow, with a button on either side that it turns on, and the plume
    turned_at, far = shape["visor"]
    slits = (5, 15, 25, 35, 45, 55)
    turns, tilt = (0, *(turn + side for turn in slits for side in (-2, 2)), 66, 78, 87), math.radians(40)
    heart = Vector((0, axis, turned_at))
    wide, ahead = on_hood(90, turned_at).x, on_hood(0, turned_at).y - axis

    def on_visor(turn, t, out):
        """It is made as if it was down over the face, and then turned up. t: from its lower edge, -1, to its upper one, 1."""
        a = math.radians(turn)
        s_, c_ = math.sin(a), math.cos(a)
        size, narrow = (abs(s_) ** 2.3 + abs(c_) ** 2.3) ** (-1 / 2.3), .30 + .70 * max(c_, 0) ** .8
        x, y = s_ * size * (wide + out * far), c_ * size * (ahead + out * far) + .010 * far * max(c_, 0) ** 6
        z = (t * .092 if t < 0 else t * .046) * narrow * far
        return Vector((x if turn else 0, axis + y * math.cos(tilt) - z * math.sin(tilt), turned_at + y * math.sin(tilt) + z * math.cos(tilt)))

    def on_hood_under(at):
        hit = suit.ray_cast(Vector((max(at.x, .002), at.y, at.z)), heart - at)[0] or at.lerp(heart, .3)
        hit = hit.lerp(heart, .05)
        return Vector((at.x and hit.x, hit.y, hit.z))

    rows = [[on_visor(turn, t, out) for turn in turns] for t, out in ((-1, .008), (-.96, .020), (-.84, .025), (-.56, .026), (.34, .024), (.86, .018), (1, .008))]
    rows = [[on_hood_under(at) for at in rows[0]]] + rows + [[on_hood_under(at) for at in rows[-1]]]
    for r, row in enumerate(rows):
        for c, at in enumerate(row):
            cloth.add(f"visor{r}_{c}", at, body.HEAD)
    for r in range(len(rows) - 1):
        for c in range(len(turns) - 1):
            under, over = r == 0, r == len(rows) - 2
            q = [f"visor{r}_{c}", f"visor{r}_{c + 1}", f"visor{r + 1}_{c + 1}", f"visor{r + 1}_{c}"]
            at = sum((cloth.points[n] for n in q), Vector()) / 4
            cloth.face(q, SLIT if r == 4 and c % 2 and c < 12 else LINING if under else VISOR, at + Vector((0, 0, .1)) if under else at - Vector((0, 0, .1)) if over else heart)
    hinge = on_hood(88, turned_at, .010 * far)
    out = Vector((hinge.x, (hinge.y - axis) * .5, 0)).normalized()
    along, up, big = out.cross(Vector((0, 0, 1))).normalized(), Vector((0, 0, 1)), .024 * far
    for r, (size, lift) in enumerate(((1, -.006), (1, .018), (.72, .026))):
        for c in range(10):
            a = math.tau * (c + .5) / 10
            cloth.add(f"hinge{r}_{c}", hinge + (along * math.cos(a) + up * math.sin(a)) * big * size + out * lift * far, body.HEAD)
    for r in range(2):
        for c in range(10):
            d = (c + 1) % 10
            cloth.face([f"hinge{r}_{c}", f"hinge{r}_{d}", f"hinge{r + 1}_{d}", f"hinge{r + 1}_{c}"], BUTTON, hinge - out * .03)
    cloth.face([f"hinge2_{c}" for c in range(10)], BUTTON, hinge - out * .03)
    # The plume: one big ostrich feather in a gold holder on the crown, that sweeps up and back and falls down behind. Its locks end in points.
    big, thick = shape["plume"]
    root = Vector((0, axis - .010, hooded[-1][0] - .004))
    curve = [root + Vector((0, y, z)) * big for y, z in ((0, 0), (-.004, .050), (-.030, .102), (-.080, .138), (-.140, .142), (-.196, .112), (-.234, .058), (-.252, -.004), (-.262, -.056), (-.284, -.088))]
    along_ = np.r_[0, np.cumsum([(b - a).length for a, b in zip(curve, curve[1:])])] / sum((b - a).length for a, b in zip(curve, curve[1:]))
    at_ = lambda t: Vector([float(np.interp(t, along_, [p[k] for p in curve])) for k in range(3)])
    smooth = lambda t: sum((at_(min(max(t + d, 0), 1)) for d in (-.06, -.03, 0, .03, .06)), Vector()) / 5
    SWINGS = (.10, .40, .70, 1)
    cloth.strip("plume", [smooth(t) for t in SWINGS], "head")
    LOCKS = 8
    steps = LOCKS * 2
    hearts = []
    for i in range(steps + 1):
        t = i / steps
        middle, ahead = smooth(t), (smooth(min(t + .04, 1)) - smooth(max(t - .04, 0))).normalized()
        out = Vector((0, -ahead.z, ahead.y))
        out = out if out.dot(middle - heart) > 0 else -out
        full = float(np.interp(t, (0, .10, .30, .60, .85, 1), (.20, .50, .92, 1, .72, .10)))
        lock = (1.14 if i % 2 else .80) if 0 < i < steps else 1  # Out to a point, and back in under the next one.
        part = float(np.interp(t, SWINGS, (0, 1, 2, 2)))
        holds = {f"plume_{k}": FLOPPY * min(1, t / .15) * max(0, 1 - abs(part - k)) for k in range(3)}
        holds = {bone: w for bone, w in holds.items() if w > .001}
        holds["head"] = 1 - sum(holds.values())
        hearts.append(middle)
        for c, (side, over) in enumerate(((0, 1), (.62, .62), (1, 0), (.62, -.62), (0, -1))):
            edge = abs(over) * (lock - 1) + 1
            cloth.add(f"plume{i}_{c}", middle + Vector((side * thick * full, 0, 0)) + out * over * .056 * big * full * edge + ahead * (.030 * big * abs(over) * full * (lock > 1)), holds)
    for i in range(steps):
        for c in range(4):
            cloth.face([f"plume{i}_{c}", f"plume{i + 1}_{c}", f"plume{i + 1}_{c + 1}", f"plume{i}_{c + 1}"], PLUME, (hearts[i] + hearts[i + 1]) / 2 - Vector((.02, 0, 0)))
    for r, (size, z) in enumerate(((.022, -.012), (.022, .012), (.016, .034), (.021, .044), (.010, .044))):
        for c in range(6):
            a = math.pi * c / 5
            cloth.add(f"holder{r}_{c}", (0 if c in (0, 5) else math.sin(a) * size * big, root.y + math.cos(a) * size * big, root.z + z * big), body.HEAD)
    for r in range(4):
        for c in range(5):
            cloth.face([f"holder{r}_{c}", f"holder{r}_{c + 1}", f"holder{r + 1}_{c + 1}", f"holder{r + 1}_{c}"], BUTTON, root + Vector((0, 0, .0 if r == 3 else .020 * big)))

    # --- Pads: two rolls over each shoulder, one on each knee, and a flared gauntlet
    ball = Vector(shape["ball"])
    rows = []
    for rise, by in ((84, -.004), (66, .024), (44, .034), (24, .028), (15, .014), (4, .030), (-14, .030), (-28, .018), (-33, -.006)):
        row = []
        for turn in (-82, -58, -30, 0, 30, 58, 82):
            a, b = math.radians(rise), math.radians(turn)
            way = Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)))
            hit = suit.ray_cast(ball + way * .5, -way)[0] or ball
            row.append(hit + way * (by if abs(turn) < 80 or by < 0 else -.004) * pads)
        rows.append(row)
    pad("shoulder", rows, {"shoulder": .5, "upper_arm": .5}, PAD, ball)
    z, x, y = min(((m.z, m.x, m.y) for m in middles), key=lambda m: abs(m[0] - .508))
    rows = []
    for rise, by in ((.082, -.004), (.066, .022), (.030, .034), (-.012, .036), (-.050, .024), (-.066, -.004)):
        row = []
        for turn in (-66, -48, -22, 6, 34, 60, 78):
            way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
            centre = Vector((x, y, z + rise * (.5 + .5 * pads)))
            hit = suit.ray_cast(centre + way * .3, -way)[0]
            row.append(hit + way * (by if -60 < turn < 70 or by < 0 else -.004) * pads)
        rows.append(row)
    pad("knee", rows, body.KNEECAP, PAD, (x, y, z))
    elbow, wrist = (sum((body.verts[body.points[f"{ring}{k}"]] for k in "pqrstv"), Vector()) / 6 for ring in ("arm5", "arm6"))
    way = (wrist - elbow).normalized()
    one = way.cross(Vector((0, 1, 0))).normalized()
    two = way.cross(one)
    for r, (t, by) in enumerate(((.66, -.002), (.40, .016), (.36, .030), (.42, .038), (.60, .026), (.86, .016), (.93, -.002))):
        centre = elbow.lerp(wrist, t)
        for c in range(10):
            a = math.tau * c / 10
            aside = one * math.cos(a) + two * math.sin(a)
            hit = suit.ray_cast(centre, aside)[3] or .05
            cloth.add(f"gauntlet{r}_{c}", centre + aside * (min(hit, .11) + by * (.45 + .55 * pads)), body.FORE)
    for r in range(6):
        for c in range(10):
            d = (c + 1) % 10
            middle = elbow.lerp(wrist, (.66, .46, .44, .50, .70, .84)[r])
            cloth.face([f"gauntlet{r}_{c}", f"gauntlet{r}_{d}", f"gauntlet{r + 1}_{d}", f"gauntlet{r + 1}_{c}"], LINING if r == 0 else GAUNTLET, middle - way * .2 if r == 0 else middle, r == 0)

    # --- The tabard hangs in front and behind, from the belt down. Above that it is sewn to the suit.
    half, half_chest, shoulder, belt, hem = shape["tabard"]
    # Above the belt it lies on the suit, up over the shoulders and round the neck to the back, in one piece with a rolled collar.
    on_neck = lambda f: all(n.startswith(("tuck", "drape0")) for n in f)  # The bottom of the hood, but not where it stands up.
    worn, names = BVHTree.FromPolygons(list(cloth.points.values()), [[list(cloth.points).index(n) for n in f] for f, of in zip(cloth.polygons, cloth.stuff) if of in (PLUSH, SLEEVE) or on_neck(f)]), [f for f, of in zip(cloth.polygons, cloth.stuff) if of in (PLUSH, SLEEVE) or on_neck(f)]
    throat = [cloth.points[f"drape0_{c}"].copy() for c in range(11)]
    ball_y = ball.y

    def lay(name, at, way, out):
        """On the suit under this spot, moving as the suit does there."""
        hit, _, index, _ = worn.ray_cast(Vector((max(at.x, .003), at.y, at.z)) + way * .09, -way)
        hit, _, index, _ = (hit, _, index, _) if hit else worn.find_nearest(at)
        near = [(1 / max((cloth.points[n] - hit).length, .002) ** 2, cloth.weights[n]) for n in names[index]]
        total, holds = sum(w for w, _ in near), {}
        for w, own in near:
            for bone, share in own.items():
                holds[bone] = holds.get(bone, 0) + w * share / total
        best = dict(sorted(holds.items(), key=lambda own: -own[1])[:4])
        spot = hit + way * out
        cloth.add(name, (at.x if at.x == 0 else max(spot.x, .001), spot.y, spot.z), {})
        cloth.weights[name] = {bone: w / sum(best.values()) for bone, w in best.items()}

    path = []  # The inner and the outer edge, and the way out from the suit.
    low_z = belt + .016
    for k in range(9):
        z = low_z + (throat[0].z - low_z) * k / 9
        path.append((Vector((0, .12, z)), Vector((half + (half_chest - half) * (z - belt) / (throat[0].z - belt), .10, z)), Vector((0, 1, 0))))
    for c in range(11):
        a = math.pi * c / 10
        way = Vector((0, math.cos(a), math.sin(a)))
        x = float(np.interp(c, (0, 2.5, 5, 7.5, 10), (half_chest, shoulder * .93, shoulder, shoulder * .93, half_chest)))
        reach_ = float(np.interp(abs(c - 5), (0, 5), (.06, .13)))
        outer = Vector((x, ball_y + way.y * reach_, throat[0 if c < 5 else 10].z * abs(way.y) + (ball.z + .07) * (1 - abs(way.y))))
        path.append((throat[c], outer, way))
    for k in range(8, -1, -1):
        z = low_z + (throat[10].z - low_z) * k / 9
        path.append((Vector((0, -.12, z)), Vector((half + (half_chest - half) * (z - belt) / (throat[10].z - belt), -.10, z)), Vector((0, -1, 0))))
    across_ = []
    for inner, outer, way in path:
        wide = (outer - inner).length
        across_.append([0, .25, .5, .75, 1 - .0185 / wide, 1 - .0100 / wide, 1, 1])
    for r, (inner, outer, way) in enumerate(path):
        end = r in (0, len(path) - 1)
        for c, t in enumerate(across_[r]):
            lay(f"tabard{r}_{c}", inner.lerp(outer, t), way, -.003 if c == 7 else .012)
            if c == 0 and 9 <= r < len(path) - 9:  # It ends under the collar.
                cloth.points[f"tabard{r}_0"] = inner + Vector((0, 0, -.006))
        if end:
            for c in range(8):
                cloth.points[f"tabard{r}_{c}"].y -= way.y * (.010 if c < 7 else 0)
    for r in range(len(path) - 1):
        for c in range(7):
            q = [f"tabard{r}_{c}", f"tabard{r}_{c + 1}", f"tabard{r + 1}_{c + 1}", f"tabard{r + 1}_{c}"]
            at = sum((cloth.points[n] for n in q), Vector()) / 4
            way = (path[r][2] + path[r + 1][2]).normalized()
            cloth.face(q, (TABARD, TABARD, TABARD, TABARD, THREAD, TRIM, TRIM)[c], at - way * .1 - Vector((.1 if c == 6 else 0, 0, 0)))
    for c in range(11):
        at = throat[c]
        out = Vector((at.x, at.y - axis, 0)).normalized()
        for k, (by, up_) in enumerate(((-.006, -.016), (.018, -.012), (.025, .002), (.018, .016), (-.006, .020))):
            spot = at + out * by + Vector((0, 0, up_))
            cloth.add(f"collar{k}_{c}", (0 if c in (0, 10) else spot.x, spot.y, spot.z), cloth.weights[f"drape0_{c}"])
    for c in range(10):
        for k in range(4):
            cloth.face([f"collar{k}_{c}", f"collar{k}_{c + 1}", f"collar{k + 1}_{c + 1}", f"collar{k + 1}_{c}"], TRIM, (throat[c] + throat[c + 1]) / 2)
    for title, side in (("front", 1), ("back", -1)):
        reach = lambda x, z: (suit.ray_cast(Vector((x, side * .6, z)), Vector((0, -side, 0)))[0] or Vector((0, 0, 0))).y * side
        far_ = max(reach(x, z) for x in (half * .5, half * .9) for z in np.linspace(belt - .03, hem, 8))
        for r, t in enumerate((0, .12, .35, .68, 1)):
            z = belt - .012 + (hem - belt + .012) * t
            for c, share in enumerate((0, .35, .70, 1)):
                flat = max(reach(max(half * share, .004), z) + .016, far_ * min(1, t * 2.2 + .55) + .012) if r else reach(max(half * share, .004), z) + .002
                leg = float(np.interp(t, (0, 1), (0, .42)))
                for layer, by in (("", .006), ("_in", 0)):
                    cloth.add(f"{title}{r}_{c}{layer}", (half * share * (1 + .10 * t), side * (flat + by - .010 * share ** 2), z), {"hips": 1 - leg, "thigh_r": leg * (.5 + .5 * share), "thigh_l": leg * (.5 - .5 * share)} if leg * (.5 - .5 * share) > .001 else {"hips": 1 - leg, "thigh_r": leg} if leg else {"hips": 1})
        for r in range(4):
            for c in range(3):
                q = [f"{title}{r}_{c}", f"{title}{r}_{c + 1}", f"{title}{r + 1}_{c + 1}", f"{title}{r + 1}_{c}"]
                cloth.face(q, TABARD, (0, side * -9, .8))
                cloth.face([k + "_in" for k in q], LINING, (0, side * 9, .8))
            cloth.face([f"{title}{r}_3", f"{title}{r + 1}_3", f"{title}{r + 1}_3_in", f"{title}{r}_3_in"], TABARD, (0, side * .1, .8))
        for c in range(3):
            cloth.face([f"{title}4_{c}", f"{title}4_{c + 1}", f"{title}4_{c + 1}_in", f"{title}4_{c}_in"], TABARD, (0, side * .1, 2))
    cloth.mirror()
    rim_line = list(zip(opening, opening[1:]))
    castle, big_one = shape["emblem"]
    castle_ = "\n".join(POLO_BACKS["ivory_keep"].split()[:11]) if big_one else POLO_LOGOS["ivory_keep"]
    ground = shape["ground"]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        q = np.stack([side, forward, z], 1)
        across, column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 0], side, forward, z))
        flat = np.where(np.abs(n[:, 1]) > np.abs(n[:, 0]), column, deep)
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = (n[:, 2] > .42).astype(int) - (n[:, 2] < -.30)
        noise = np.modf(np.abs(np.sin(np.floor((flat + 2 * np.mod(np.floor(row / 2), 2)) / 3) * 12.9898 + np.floor(row / 2) * 78.233) * 43758.5453))[0]
        felt = 3 + shade
        # Heather grey felt: flecks that are hardly darker, and a few soft creases where it bends.
        fleck = np.modf(np.abs(np.sin(np.floor((flat + np.mod(row, 2)) / 2) * 12.9898 + row * 78.233) * 43758.5453))[0] < .20
        heather = lambda tones: np.where(fleck & (tones >= 2) & (tones <= 5), tones + 18, tones)
        bent = slashes(q, front & (z < belt) & (z > .60), (((.045, .800), (.110, .815)), ((.150, .765), (.205, .785))), .0044) | slashes(q, back & (z > .40) & (z < .90), (((.080, .800), (.150, .790)), ((.100, .520), (.180, .505)), ((.110, .485), (.170, .475))), .0044)
        tone = np.where(bent, 2, felt)
        tone = np.where((z > belt) & (np.abs(n[:, 0]) > .6) & (deep == -1), 1, tone)
        # The tabard on the chest and the back, with an ivory edge, and the belt that holds it.
        cloth_ = np.where((stuff == PLUSH) | (stuff == TABARD), 8 + np.clip(shade, -1, 1), 0)
        on_it = stuff == TABARD
        wide = half * np.where(stuff == TABARD, 1 + .10 * np.clip((belt - z) / (belt - hem), 0, 1), 1)
        below = z < belt
        trim = below & ((side > wide - .010) | (z < hem + .010))
        wall = (stuff == TABARD) & (row < int(hem * DENSITY) + 7 + 3 * (np.mod(across + 3, 8) < 5))  # A wall with battlements along the bottom.
        cloth_ = np.where(trim | wall, 11 + np.clip(shade, -1, 1), cloth_)
        cloth_ = np.where((side > wide - .0185) & (side < wide - .010) & below & ~wall & (np.mod(row, 4) < 2), 6, cloth_)
        picture = castle_.split()
        letters = stamp(castle_, int(castle * DENSITY) - row, len(picture[0]) // 2 - across)
        cloth_ = np.where((front | back) & (letters == "r"), 12, np.where((front | back) & (letters == "g"), 19, cloth_))
        tone = np.where(on_it, cloth_, tone)
        strap = (stuff == PLUSH) & (z > belt - .018) & (z < belt + .020)
        tone = np.where(strap, 16 + (np.abs(z - belt - .001) < .010), tone)
        buckle = strap & front & (column <= 4)
        tone = np.where(buckle, np.where((column >= 3) | (np.abs(z - belt - .001) > .012), 19, 15), tone)
        sleeve = np.where((n[:, 2] < -.2) & (np.abs(n[:, 0]) < .5) & (row % 24 == 0), 2, felt)
        rib = np.where(np.mod(flat, 3) == 0, 1, 2) + (n[:, 2] > .5)
        # The helmet: a ridge down the middle, holes to breathe through on the cheeks, and a seam behind.
        hood = np.where((column == 0) & (back | (n[:, 2] > .5)) & (z > brow), 1, felt)
        low_ = z < (chin + brow) / 2 - .005
        holes = low_ & (z > chin + .010) & front & (side > cheek + .022) & (np.mod(column, 4) == 0) & (np.mod(row, 4) == 0)
        hood = np.where(holes, 13, hood)
        collar = (row == int((chin - .022) * DENSITY))
        hood = np.where(collar, 1, np.where((row == int((chin - .022) * DENSITY) + 2) & (np.mod(flat, 5) < 3), 2, hood))
        rolled = 4 + (n[:, 2] > .4) - (n[:, 2] < -.4) * 2
        lining = 14 - (plate_edge(q, rim_line) > .05)
        visor = 4 + (n[:, 2] > .55) - (n[:, 2] < -.35) * 2
        plume = 8 + (n[:, 2] > .45) - (n[:, 2] < -.45)
        quill = [(a, b) for a, b in zip(hearts[1:], hearts[2:-1])]
        line = plate_edge(q * (0, 1, 1), quill) < .0048  # The quill down the middle, and the vanes that lean away from it.
        nearest = np.argmin([np.hypot(forward - h.y, z - h.z) for h in hearts], 0)
        vanes = np.mod(np.floor(nearest * 0 + (np.arctan2(z - root.z + .02, forward - root.y + .11) * 26)), 4) == 0
        plume = np.where(line, 6, np.where(vanes, plume - 1, plume))
        padded = 4 + (n[:, 2] > .45) - (n[:, 2] < -.20) - (n[:, 2] < -.62)
        gauntlet = np.where(np.abs(n @ np.array(way)) > .8, 2, 4 + (n[:, 2] > .3) - (n[:, 2] < -.45) * 2)
        boot = np.where(z < ground + .018, 1, 3 + (n[:, 2] > .30) + (n[:, 2] > .75) - (n[:, 2] < -.4))
        boot = np.where((z > ground + .018) & (np.mod(deep, 14) == 9) & (forward > .02) & (n[:, 2] > -.2), 1, boot)
        button = 18 + (n[:, 0] * np.sign(p[:, 0]) > .8)
        kinds = (SLEEVE, CUFF, LINING, HOOD, RIM, BOOT, VISOR, PLUME, PAD, GAUNTLET, BUTTON, SLIT, TRIM, THREAD)
        return dye(KNIGHT_PLUSH, np.select([stuff == kind for kind in kinds], [heather(sleeve), rib, lining, heather(np.clip(hood, 0, 13)), rolled, heather(boot), heather(visor), np.clip(plume, 6, 9), heather(np.clip(padded, 0, 5)), heather(gauntlet), button, np.full(len(p), 13),
                                                                                   11 + (n[:, 2] > .4) - (n[:, 2] < -.4), np.where(np.mod(row + deep, 4) < 2, 6, 8)], heather(tone)))

    points, polygons, painted, _, *rest = cloth.result(paint, exact=True)
    return points, polygons, painted, cloth.stuff, *rest


GREEN_WOOL = ["0f1512", "18211b", "232f27", "2e3c32", "3a4a3e", "49594c"]
GREEN_TRIM = ["2e1f11", "4a341c", "65492a", "7c5d38", "96774a"]  # The woven borders.
GREEN_SLEEVE = ["25160c", "3a2413", "50341c", "664526", "7c5834"]
GREEN_OLIVE = ["1b1c12", "292b1b", "383b26", "474a31", "575a3d", "686b4b"]  # His trousers.
GREEN_LEATHER = ["1a0d08", "301910", "492819", "633a25", "805036"]
GREEN_GOLD = ["4a3518", "7a5b2a", "a98643", "d0ae68"]


def tree_of(cloth, stuffs, above=-1.0):
    """The cloth of these kinds, to lay things on. Only what is higher than `above`. Also returns its polygons."""
    order = {n: i for i, n in enumerate(cloth.points)}
    own = [f for f, of in zip(cloth.polygons, cloth.stuff) if of in stuffs and min(cloth.points[n].z for n in f) > above]
    return BVHTree.FromPolygons(list(cloth.points.values()), [[order[n] for n in f] for f in own]), own


def lay_strap(cloth, title, stuff, on, path, half, thick, closed=False):
    """A strap that lies on other cloth along this path, and moves as that does. on: what tree_of() gives."""
    tree, own = on
    middles = [tree.find_nearest(Vector(at)) for at in path]

    def held(at, index):
        total = {}
        for n in own[index]:
            near = 1 / ((cloth.points[n] - at).length + .004)
            for bone, w in cloth.weights[n].items():
                total[bone] = total.get(bone, 0) + w * near
        most = sorted(total.items(), key=lambda item: -item[1])[:4]
        return {bone: w / sum(w for _, w in most) for bone, w in most}

    count = len(path)
    for i, (at, normal, index, _) in enumerate(middles):
        before, after = (middles[(i + by) % count if closed else min(max(i + by, 0), count - 1)][0] for by in (-1, 1))
        side = (after - before).cross(normal).normalized() * half
        for key, way in (("a", 1), ("b", -1)):
            spot, away, face, _ = tree.find_nearest(at + side * way)
            away = (away + normal).normalized()
            flat = spot + away * max(thick, (at + normal * thick - spot).dot(away) * .8)
            cloth.add(f"{title}{i}{key}", flat, held(spot, face))
            cloth.add(f"{title}{i}{key}_in", spot - away * .003, held(spot, face))
    for i in range(count if closed else count - 1):
        k = (i + 1) % count
        middle = (middles[i][0] + middles[k][0]) / 2
        cloth.face(f"{title}{i}a {title}{i}b {title}{k}b {title}{k}a", stuff, middle - middles[i][1] * .05)
        for key in "ab":
            cloth.face(f"{title}{i}{key} {title}{k}{key} {title}{k}{key}_in {title}{i}{key}_in", stuff, middle)
            cloth.edges.setdefault(stuff, []).append((cloth.points[f"{title}{i}{key}"].copy(), cloth.points[f"{title}{k}{key}"].copy()))
    for i, beside in () if closed else ((0, 1), (count - 1, count - 2)):
        cloth.face(f"{title}{i}a {title}{i}b {title}{i}b_in {title}{i}a_in", stuff, middles[beside][0])
    return middles


def greenwood_tunic():
    """A sleeveless green wool tunic to above the knee, split in front and at the sides, with woven borders. A mail shirt under it, and under
    that brown sleeves rolled up at the elbows. Two belts, a strap across the chest, and a gilded bracer on his left arm."""
    cloth = Cloth()
    WOOL, TRIM, MAIL, SLEEVE, STRAP, BUCKLE, LINING, BRACER, RIM = range(9)
    CHEST, letters = {"chest": 1}, "pqrstv"
    inside = lambda at: Vector((.06, -.01, at.z)) if at.x < .19 else Vector((.236, -.022, 1.40))

    def let_out(name, by):
        i = body.points[name]
        at, around = body.verts[i], Vector()
        for f in body.faces:
            if i in f:
                q = [body.verts[v] for v in f]
                normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                around += normal if normal.dot(sum(q, Vector()) / len(q) - inside(at)) > 0 else -normal
        moved = at + around.normalized() * by
        return Vector((0 if at.x == 0 else moved.x, moved.y, moved.z))

    def quad(names, stuff, centre=None, inwards=False):
        names = names.split() if isinstance(names, str) else names
        cloth.face(names, stuff, centre or inside(sum((cloth.points[n] for n in names), Vector()) / len(names)), inwards)

    # --- The chest and shoulders
    neck = [(0, .095, 1.448), (.046, .085, 1.460), (.086, .045, 1.485), (.094, -.010, 1.510), (.070, -.082, 1.503), (0, -.102, 1.495)]
    for i, at in enumerate(neck):
        cloth.add(f"neck{i}", at, CHEST)
    for name in "pec0 pec1 pec2 clav2 trap0 trap1 blade0 blade1 blade2 blade3".split() + ["arm0" + k for k in "qrst"] + ["arm1" + k for k in "pqrst"]:
        by = {"clav2": .012, "trap0": .010, "trap1": .010, "blade0": .011, "blade1": .011, "blade2": .022, "arm1t": .024}.get(name, .018)
        cloth.add(name, let_out(name, by), {"shoulder": .6, "clavicle": .4} if name == "arm1s" else body.weights[body.points[name]])
    for k in letters:
        cloth.add("arm2" + k, let_out("arm2" + k, .024 if k == "t" else .018) if k != "v" else body.verts[body.points["arm2v"]] + Vector((.004, 0, -.016)), body.weights[body.points["arm2" + k]])
    for line in """
neck0 neck1 pec1 pec0
neck1 arm1p pec1
neck1 neck2 clav2 arm1p
neck2 neck3 trap0 clav2
neck3 neck4 trap1 trap0
neck4 blade0 arm0t trap1
neck4 neck5 blade1 blade0
pec1 pec2 arm2p arm1p
clav2 arm0q arm0r trap0
clav2 arm1p arm0q
trap0 arm0r arm0s trap1
trap1 arm0s arm0t
arm1p arm1q arm0q
arm1p arm2q arm1q
arm1p arm2p arm2q
arm0q arm1q arm1r arm0r
arm0r arm1r arm1s arm0s
arm0s arm1s arm1t arm0t
arm1q arm2q arm2r arm1r
arm1r arm2r arm2s arm1s
arm1s arm2s arm2t arm1t
arm2t blade2 arm1t
arm1t blade2 blade0 arm0t
blade0 blade2 blade3 blade1
""".strip().splitlines():
        quad(line, WOOL)

    # --- The arms: smooth rings round them, of 12 points or more
    cores = {}

    def hoop(name, source, towards, t, by, outer=0.0, count=12, jag=0.0, side=1):
        """A ring between two of the arm's own, let out, more on the outside by `outer`. jag: how far every other point hangs down. side: -1 for his left arm."""
        ends = [[body.verts[body.points[of + k]] for k in letters] for of in (source, towards)]
        at = [a.lerp(b, t) for a, b in zip(*ends)]
        middle = sum(at, Vector()) / 6
        down = (sum(ends[1], Vector()) - sum(ends[0], Vector())).normalized()
        flip = Vector((side, 1, 1))
        cores[name] = middle * flip
        for c in range(count):
            i, share = int(c * 6 / count), c * 6 / count % 1
            p0, p1, p2, p3 = (at[(i + k) % 6] for k in (-1, 0, 1, 2))
            spot = (p1 * 2 + (p2 - p0) * share + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * share**2 + (p1 * 3 - p0 - p2 * 3 + p3) * share**3) / 2
            way = (spot - middle).normalized()
            held = {}
            for of, much in ((source, 1 - t), (towards, t)):
                for k, part in ((letters[i], 1 - share), (letters[(i + 1) % 6], share)):
                    for bone, w in (body.FORE if of == "arm6" else body.weights[body.points[of + k]]).items():
                        held[bone] = held.get(bone, 0) + w * much * part
            held = dict(sorted(((bone, w) for bone, w in held.items() if w > .01), key=lambda item: -item[1])[:4])
            held = {bone + ("_l" if side < 0 else ""): w / sum(held.values()) for bone, w in held.items()}
            spot = spot + way * (by + outer * max(0, way.x * .8 + way.z * .4)) + down * (jag if c % 2 else 0)
            cloth.add(f"{name}_{c}", spot * flip, held)

    def tube(one, two, stuff, count=12, facing=None):
        """facing: 1 for a rim that faces the hand, -1 for one that faces the shoulder, 0 for a lining."""
        middle = (cores[one] + cores[two]) / 2
        if facing:
            middle = cores[one] + Vector((.35 * (1 if middle.x > 0 else -1), .15, -1)).normalized() * -.3 * facing
        for c in range(count):
            d = (c + 1) % count
            cloth.face(f"{one}_{c} {one}_{d} {two}_{d} {two}_{c}", stuff, middle, facing == 0)

    # The tunic stands out over the shoulders, like a short cap.
    hoop("cap", "arm2", "arm3", .30, .018, .015)
    hoop("capin", "arm2", "arm3", .26, .009, .010)
    for i, (a, b) in enumerate(zip(letters, letters[1:] + letters[:1])):
        quad([f"arm2{a}", f"arm2{b}", f"cap_{(i * 2 + 2) % 12}", f"cap_{i * 2 + 1}", f"cap_{i * 2}"], WOOL, cores["cap"] + Vector((0, 0, .02)))
    tube("cap", "capin", WOOL, facing=1)
    # Mail, wide over the sleeve, and ragged along the edge.
    hoop("mail1", "arm3", "arm4", .0, .017, .012)
    hoop("mail2", "arm3", "arm4", .58, .026, .016, 24, .011)
    hoop("mail2in", "arm3", "arm4", .58, .021, .016, 24, .011)
    hoop("mail1in", "arm3", "arm4", .0, .012, .010)
    tube("capin", "mail1", MAIL)  # Sewn to the cap, so that no skin shows between them when he moves his arm.
    for c in range(12):
        d = (c + 1) % 12
        for end, stuff, inwards in (("", MAIL, False), ("in", LINING, True)):
            cloth.face([f"mail1{end}_{c}", f"mail1{end}_{d}", f"mail2{end}_{d * 2}", f"mail2{end}_{c * 2 + 1}", f"mail2{end}_{c * 2}"], stuff, (cores["mail1"] + cores["mail2"]) / 2, inwards)
    tube("mail2", "mail2in", MAIL, 24, 1)
    # The sleeves, rolled up just below the elbow.
    for name, *spec in (("sleeve0", "arm3", "arm4", .30, .009), ("sleeve1", "arm4", "arm5", .0, .015), ("sleeve2", "arm4", "arm5", .22, .016), ("roll0", "arm4", "arm5", .20, .026),
                        ("roll1", "arm4", "arm5", .48, .030), ("roll2", "arm4", "arm5", .78, .027), ("rollin", "arm4", "arm5", .76, .016), ("sleevein", "arm4", "arm5", .40, .007)):
        hoop(name, *spec)
    tube("sleeve0", "sleeve1", SLEEVE)
    tube("sleeve1", "sleeve2", SLEEVE)
    tube("sleeve2", "roll0", SLEEVE, facing=-1)
    tube("roll0", "roll1", SLEEVE)
    tube("roll1", "roll2", SLEEVE)
    tube("roll2", "rollin", SLEEVE, facing=1)
    tube("rollin", "sleevein", LINING, facing=0)

    # --- The trunk, gathered a little over the belts
    LEVELS = ((1.215, .196, .170, .133), (1.120, .188, .170, .126), (1.085, .182, .172, .122), (1.050, .175, .172, .118), (1.000, .184, .177, .140), (.950, .201, .179, .178), (.900, .214, .180, .192),
              (.850, .228, .181, .194), (.780, .238, .184, .198), (.700, .246, .188, .202), (.560, .262, .202, .212))

    def spot(turn, z, out=0.0):
        """Round his trunk, by degrees from the front, over the pants. Boxier than an ellipse."""
        heights = [level[0] for level in LEVELS][::-1]
        wide, front, back = (np.interp(z, heights, [level[k] for level in LEVELS][::-1]) for k in (1, 2, 3))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        size = (abs(s)**2.5 + abs(c)**2.5)**(-1 / 2.5)
        return Vector((s * size * wide, c * size * (front if c > 0 else back), z)) + Vector((s, c, 0)) * out

    turns = (0, 32, 60, 92, 124, 151, 180)
    rows = (("ribs", 1.215, None), ("belly", 1.120, {"spine": .95, "hips": .05}), ("blouse", 1.085, waist_weight(1.085)), ("girt", 1.050, waist_weight(1.050)), ("tucked", .985, waist_weight(.985)))
    for name, z, weight in rows:
        for i, turn in enumerate(turns):
            at = spot(turn, z)
            cloth.add(f"{name}{i}", (0 if turn in (0, 180) else at.x, at.y, z), weight or body.weights[body.points[f"rib{i}"]])
    for line in ("pec0 pec1 ribs1 ribs0", "pec1 pec2 ribs2 ribs1", "pec2 arm2p arm2v ribs3 ribs2", "arm2v arm2t ribs4 ribs3", "arm2t blade2 ribs5 ribs4", "blade2 blade3 ribs6 ribs5"):
        quad(line, WOOL, (.06, -.01, 1.25))
    for (high, *_), (low, *_) in zip(rows, rows[1:]):
        for i in range(6):
            quad(f"{high}{i} {high}{i + 1} {low}{i + 1} {low}{i}", WOOL, (0, 0, cloth.points[low + "0"].z))
    cloth.clear(WOOL, 1.0, 1.47, .009, arms=False)

    # The collar stands up, open in front.
    low = [cloth.points["neck0"].lerp(cloth.points["neck1"], .45)] + [cloth.points[f"neck{i}"].copy() for i in range(1, 6)]
    high = [Vector(at) for at in ((.027, .084, 1.492), (.050, .077, 1.499), (.080, .042, 1.523), (.088, -.009, 1.545), (.068, -.074, 1.549), (0, -.101, 1.545))]
    for i, (a, b) in enumerate(zip(low, high)):
        out = Vector((a.x, a.y + .01, 0)).normalized()
        if i == 5:
            out = Vector((0, -1, 0))
        for name, at, held in (("foot", a + out * .003 - Vector((0, 0, .006)), CHEST), ("edge", b, {"chest": .85, "head": .15}), ("lip", b - out * .009, {"chest": .85, "head": .15}), ("root", a - out * .012 - Vector((0, 0, .008)), CHEST)):
            cloth.add(f"{name}{i}", at, held)
    for i in range(5):
        quad(f"foot{i} foot{i + 1} edge{i + 1} edge{i}", TRIM, (0, -.01, 1.50))
        quad(f"edge{i} edge{i + 1} lip{i + 1} lip{i}", TRIM, (0, -.01, 1.0))
        quad(f"lip{i} lip{i + 1} root{i + 1} root{i}", LINING, (0, -.01, 1.50), True)
    quad("foot0 edge0 lip0 root0", TRIM, (.08, .06, 1.47))
    # The border of the slit under it, in which the mail shows.
    SLIT = ((.029, 1.466), (.027, 1.430), (.024, 1.390), (.021, 1.348), (.020, 1.334))
    lay_strap(cloth, "slit", TRIM, tree_of(cloth, (WOOL,)), [(x + .009, .15, z) for x, z in SLIT], .0115, .006)
    cloth.mirror()
    lay_strap(cloth, "slitend", TRIM, tree_of(cloth, (WOOL,)), [(x, .16, 1.327) for x in (-.040, -.020, 0, .020, .040)], .0115, .007)

    # --- The skirts, on long strips of bones
    JOINTS = (.930, .800, .690, .590)

    def held(turn, z):
        if z > .950:
            return waist_weight(z)
        loose = float(np.interp(z, (.900, .950), (1, 0)))
        result = {"hips": 1 - loose} if loose < 1 else {}
        parts = [1.0, 0.0, 0.0]
        for k in (1, 2):  # Bends softly at the joints.
            past = float(np.interp(z, (JOINTS[k] - .045, JOINTS[k] + .045), (1, 0)))
            parts[k] = parts[k - 1] * past
            parts[k - 1] *= 1 - past
        first, share = int(turn % 360 // 36), turn % 36 / 36
        for strip, own in ((first, 1 - share), ((first + 1) % 10, share)):
            for k, part in enumerate(parts):
                if own * part * loose > .001:
                    result[f"skirt{strip}_{k}"] = own * part * loose
        return result

    for k in range(10):
        cloth.strip(f"skirt{k}", [spot(k * 36, z) for z in JOINTS])

    def layer(name, stuff, columns, hem, out, rows):
        """columns: (turn, how far out it folds there). A turn may depend on the height. hem: how low it hangs, or that for each column."""
        count = len(columns)
        for r in range(rows + 1):
            for c, (turn, fold) in enumerate(columns):
                t, low = r / rows, hem[c] if isinstance(hem, list) else hem
                z = .992 + (low - .992) * t
                turn = turn(z) if callable(turn) else turn
                sway = float(np.interp(z, (.60, .85), (.006, 0)))
                more = out * min(1, .35 + t * 1.6) + fold * min(1, t * 1.6)  # Flat where the belt holds it.
                cloth.add(f"{name}{r}_{c}", spot(turn, z, more), held(turn, z), sway)
                cloth.add(f"{name}{r}_{c}_in", spot(turn, z, more - (.004 if r else .012)), held(turn, z), sway)
        for c in range(count - 1):
            d = c + 1
            for r in range(rows):
                q = [f"{name}{r}_{c}", f"{name}{r}_{d}", f"{name}{r + 1}_{d}", f"{name}{r + 1}_{c}"]
                z = cloth.points[q[3]].z
                q = q if columns[c][1] > columns[d][1] else q[1:] + q[:1]
                for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    cloth.face(f, stuff, (0, 0, z))
                    if z < .84:
                        cloth.face([n + "_in" for n in f], LINING, (0, 0, z), True)
            cloth.face([f"{name}{rows}_{c}", f"{name}{rows}_{d}", f"{name}{rows}_{d}_in", f"{name}{rows}_{c}_in"], stuff, (0, 0, 2))
            cloth.face([f"{name}0_{c}", f"{name}0_{d}", f"{name}0_{d}_in", f"{name}0_{c}_in"], stuff, (0, 0, 0))
        for c, beside in ((0, 1), (count - 1, count - 2)):
            for r in range(rows):
                cloth.face([f"{name}{r}_{c}", f"{name}{r + 1}_{c}", f"{name}{r + 1}_{c}_in", f"{name}{r}_{c}_in"], stuff, cloth.points[f"{name}{r}_{beside}"])

    HEM, SPLIT, SIDE = .590, .945, 82
    layer("shirttail", MAIL, [(c * 9 - 117, 0) for c in range(27)], [.640 if c % 2 else .628 for c in range(27)], -.008, 5)  # Not behind him, where it would only poke through.
    right_edge, left_edge = (lambda z: np.interp(z, (HEM, SPLIT), (15, 2))), (lambda z: np.interp(z, (HEM, SPLIT), (-9, 2)))
    back_edge, mirrored = (lambda z: np.interp(z, (HEM, SPLIT), (SIDE + 11, SIDE + 1))), (lambda turn: lambda z: 360 - turn(z))
    share = lambda edge, side, t: lambda z: float(edge(z) + (side - edge(z)) * t)
    folds = lambda count: [.011 if c % 2 else 0 for c in range(count)]
    layer("right", WOOL, [(share(right_edge, SIDE, c / 8), fold) for c, fold in enumerate(folds(9))], HEM, .006, 7)
    layer("left", WOOL, [(share(left_edge, -SIDE, c / 8), fold) for c, fold in enumerate(folds(9))], HEM, .005, 7)
    layer("behind", WOOL, [(share(back_edge, 180, c / 10) if c < 10 else mirrored(share(back_edge, 180, 2 - c / 10)), fold) for c, fold in enumerate(folds(21))], HEM, .005, 7)
    hems = []
    for name, columns in (("right", 9), ("left", 9), ("behind", 21)):
        spots = [[cloth.points[f"{name}{r}_{c}"] for c in range(columns)] for r in range(8)]
        for line in (spots[-1], *([row[c] for row in spots] for c in (0, columns - 1))):
            hems += list(zip(line, line[1:]))

    # --- Two belts. The lower one hangs askew, down to his left, and is knotted there with its end hanging.
    around = lambda at: waist_weight(at.z)
    upper = lambda turn, up, out: spot(turn, 1.056 + up + .004 * math.sin(math.radians(turn)), out + .004)
    lower = lambda turn, up, out: spot(turn, .998 + up + .024 * math.sin(math.radians(turn)), out + .012)
    belt(cloth, "upper", STRAP, upper, around, .017, .009)
    belt(cloth, "lower", STRAP, lower, around, .018, .010)
    outwards = lambda turn: Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
    for title, place, turn, tall in (("bigbuckle", upper, 21, .025), ("lowbuckle", lower, -6, .027)):
        at = place(turn, 0, .010)
        north_buckle(cloth, title, BUCKLE, at, outwards(turn), (0, 0, 1), .025, tall, waist_weight(at.z))
    KNOT = -33
    aside = Vector((outwards(KNOT).y, -outwards(KNOT).x, 0))
    at = lower(KNOT, 0, .012)
    ribbon(cloth, "knot", STRAP, [(at + Vector((0, 0, up)) + outwards(KNOT) * out, aside * .016, outwards(KNOT) + Vector((0, 0, up * 20))) for up, out in ((.034, -.006), (.024, .010), (0, .016), (-.024, .010), (-.034, -.006))], waist_weight(at.z), .010)
    tail = [(KNOT - 1, .965, .030), (KNOT - 3, .915, .030), (KNOT - 7, .860, .027), (KNOT - 12, .800, .026), (KNOT - 18, .740, .026), (KNOT - 20, .722, .026)]
    ribbon(cloth, "tail", STRAP, [(spot(turn, z, out), (Vector((outwards(turn).y, -outwards(turn).x, 0)) + Vector((0, 0, -.45))).normalized() * wide, outwards(turn)) for (turn, z, out), wide in zip(tail, (.015, .016, .016, .016, .015, .005))],
           [held(turn, z) for turn, z, _ in tail], .007)

    # --- The strap from his left shoulder down to his right hip, and up again behind him
    path = []
    for turn, z in ((168, 1.285), (150, 1.225), (130, 1.175), (108, 1.140), (86, 1.128), (64, 1.140), (44, 1.172), (26, 1.212), (10, 1.252), (-6, 1.297), (-19, 1.338)):
        path.append(spot(turn, min(z, 1.215), -.01) + Vector((0, 0, max(0, z - 1.215))))
    path += [Vector(at) for at in ((-.088, .130, 1.378), (-.111, .110, 1.418), (-.126, .075, 1.455), (-.131, .030, 1.485), (-.129, -.020, 1.500), (-.121, -.070, 1.495), (-.102, -.110, 1.455), (-.072, -.135, 1.405), (-.034, -.140, 1.345))]
    path = [at for a, b in zip(path, path[1:] + path[:1]) for at in (a, (a + b) / 2)]
    sling = [at for at, *_ in lay_strap(cloth, "sling", STRAP, tree_of(cloth, (WOOL,), .99), path, .019, .012, closed=True)]
    at = sling[16]
    north_buckle(cloth, "clasp", BUCKLE, at + Vector((0, .013, 0)), (.12, 1, 0), sling[17] - sling[15], .024, .029, {"chest": .7, "spine": .3})

    # --- The bracer on his left arm: dark leather with steel rims
    for name, t, by in (("guard0", .26, .010), ("guard1", .26, .021), ("guard2", .33, .020), ("guard3", .62, .016), ("guard4", .90, .015), ("guard5", .98, .017), ("guard6", .98, .006)):
        hoop(name, "arm5", "arm6", t, by, side=-1)
    tube("guard0", "guard1", RIM, facing=-1)
    tube("guard1", "guard2", RIM)
    tube("guard2", "guard3", BRACER)
    tube("guard3", "guard4", BRACER)
    tube("guard4", "guard5", RIM)
    tube("guard5", "guard6", RIM, facing=1)

    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    edges = cloth.edges[STRAP]
    bow = list(zip(sling, sling[1:] + sling[:1]))
    first, last = np.array(cores["guard2"]), np.array(cores["guard4"])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (p[:, 0], forward, z))
        face = np.argmax(np.abs(n), axis=1)
        u, v = np.where(face == 0, deep, column), np.where(face == 2, deep, row)
        q = np.stack([side, forward, z], 1)
        turn = np.mod(np.degrees(np.arctan2(p[:, 0], forward)), 360)
        way = np.mod(turn + 180, 360) - 180
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        front, back, trunk = n[:, 1] > .35, n[:, 1] < -.35, side < .215

        # Wool, gathered above the belts and in long folds below them.
        tone = 2 + shade - threads(np.abs(column), deep, row)
        chested = trunk & (front | back) & (z < 1.37) & (z > 1.07)
        creases = (((.170, 1.325), (.120, 1.262)), ((.172, 1.262), (.128, 1.205)), ((.140, 1.150), (.128, 1.080)), ((.095, 1.140), (.090, 1.080)), ((.050, 1.125), (.052, 1.080)))
        tone = np.where(slashes(q + (.008, 0, .004), chested, creases, .004), 3, tone)
        tone = np.where(slashes(q, chested, creases, .0045), 1, tone)
        hung = z < .99
        start_right, start_left = right_edge(z), left_edge(z)
        on_right, on_left = (way >= (start_right + start_left) / 2) & (way < SIDE + 1.5), (way < (start_right + start_left) / 2) & (way > -SIDE - 1.5)
        ridge = np.where(on_right, (way - start_right) / (SIDE - start_right) * 8, np.where(on_left, (way - start_left) / (-SIDE - start_left) * 8, (np.abs(way) - back_edge(z)) / (180 - back_edge(z)) * 10))
        fold = np.abs(np.mod(ridge, 2) - 1)  # 0 on a ridge.
        deepens = np.interp(z, (.62, .93), (.34, .16))
        tone = np.where(hung, np.where(fold < deepens * .6, 3, np.where(fold > 1 - deepens * .35, 0, np.where(fold > 1 - deepens, 1, tone))), tone)
        low = .998 + .024 * np.sin(np.radians(turn)) - .018
        tone = np.where((z < low) & (z > low - .012) | (z > 1.056 + .017) & (z < 1.056 + .025), 0, tone)
        result = dye(GREEN_WOOL, tone)
        strapped = plate_edge(p, bow)
        result = np.where(((strapped < .027) & (z > 1.07))[:, None], dye(GREEN_WOOL, np.zeros(len(p))), result)  # In the shade of the strap.
        # The woven borders: a dark line on either side of a slanted weave.
        weave = np.where(np.mod(u + v, 4) < 2, 3, 2)
        trim = np.where(hung & (z < .975), plate_edge(p, hems), 1)
        result = np.where((trim < .034)[:, None], dye(GREEN_WOOL, np.zeros(len(p))), result)
        result = np.where((trim < .028)[:, None], dye(GREEN_TRIM, np.where((trim > .021) | (trim < .006), 1, weave)), result)

        # Mail: rows of rings that lean one way and then the other. It shows in the slit at his neck too.
        band, lean = np.mod(v, 3), np.where(np.mod(np.floor(v / 3), 2) == 0, 1, -1)
        gap = np.mod(u + lean * band, 3)
        links = np.where(gap == 0, 5, np.where(gap == 1, 3 - (band == 0), np.where(band == 1, 0, 1)))
        links = np.maximum(links - (n[:, 2] < -.35) - (hung & (z > .84)), 0)
        open_ = (stuff == WOOL) & front & (z > 1.33) & (side < np.interp(z, [s[1] for s in SLIT[::-1]], [s[0] + .006 for s in SLIT[::-1]]))
        result = np.where(((stuff == MAIL) | open_)[:, None], dye(MAIL_TONES, links), result)
        result = np.where((stuff == TRIM)[:, None], dye(GREEN_TRIM, weave + (n[:, 2] > .8) - (n[:, 2] < -.4)), result)

        # The sleeves, creased where they are rolled.
        rough = 2 + shade - threads(column, deep, row)
        rough = np.where((side > .2) & (np.mod(row + np.floor(column * .6), 7) == 0), 1, rough)
        result = np.where((stuff == SLEEVE)[:, None], dye(GREEN_SLEEVE, rough), result)
        result = np.where((stuff == LINING)[:, None], np.where((z < .95)[:, None], dye(GREEN_WOOL, np.zeros(len(p))), dye(GREEN_SLEEVE, np.zeros(len(p)))), result)
        result = np.where((stuff == STRAP)[:, None], dye(GREEN_LEATHER, north_leather(p, n, edges, False)), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(GREEN_GOLD, 1 + (n[:, 2] > -.2) + (n[:, 2] > .5) - (n[:, 2] < -.6)), result)

        # The bracer: two gilded strands that cross, on the outside and on the inside.
        axis = (last - first) / np.linalg.norm(last - first)
        long = (p - first) @ axis
        off = p - first - long[:, None] * axis
        ahead = np.array((-.8, 1, 0))
        ahead = ahead - axis * (ahead @ axis)
        ahead = ahead / np.linalg.norm(ahead)
        across = np.cross(axis, ahead)
        angle = np.arctan2(off @ across, off @ ahead)
        about = (np.mod(angle + math.pi / 2, math.pi) - math.pi / 2) * .055
        length = np.linalg.norm(last - first)
        wave = .024 * np.sin(long / length * math.pi * 2)
        strand = np.minimum(np.abs(about - wave), np.abs(about + wave)) < .0052
        framed = np.hypot(np.abs(about), np.abs(long - length / 2) - length / 4) < .0055  # A stud in each loop.
        tone = np.where(strand | framed, 2 + (n[:, 2] > -.1), -1)
        leather = dye(GREEN_LEATHER, 0 + (n[:, 2] > .3))
        result = np.where((stuff == BRACER)[:, None], np.where((tone >= 0)[:, None], dye(GREEN_GOLD, tone), leather), result)
        return np.where((stuff == RIM)[:, None], dye(KNIGHT_STEEL, 1 + (n[:, 2] > -.2) + (n[:, 2] > .3)), result)

    return cloth.result(paint, exact=True)


def greenwood_trousers():
    """Baggy olive trousers, bunched below the knee, and bound round the shins with crossed leather straps, over brown boots.
    The belt lies close to him, so that it fits under the tunic, which has belts of its own."""
    legs = [("hem", .765, (.119, .000), .106, .121, body.THIGH),
            ("thigh", .640, (.133, -.004), .104, .117, body.THIGH),
            ("over", .556, (.142, -.002), .104, .115, body.THIGH),
            ("knee", .508, (.146, -.004), .104, .115, KNEE_WEIGHTS),
            ("under", .455, (.150, -.014), .106, .117, body.SHIN),
            ("bunch", .412, (.153, -.024), .101, .112, body.SHIN),
            ("tuck", .382, (.155, -.032), .081, .094, body.SHIN),
            ("calf", .330, (.158, -.044), .082, .095, body.SHIN)]
    folds = [(.285, .073, .084, .006, 60, ()), (.240, .070, .080, .006, 240, ()), (.205, .062, .072, 0, 90, ()), (.172, .066, .076, .005, 90, ()), (.146, .057, .066, 0, 90, ())]
    points, polygons, _, boots, weights = trousers(legs, folds, None)
    cloth = Cloth()
    PANTS, BOOT, STRAP, BELT, BUCKLE = range(5)
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, weight)
    for f, own in zip(polygons, boots):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(BOOT if own else PANTS)
    on = tree_of(cloth, (PANTS,))
    middle = lambda z: (float(np.interp(z, (.15, .33, .40), (.166, .158, .153))), float(np.interp(z, (.15, .285, .33, .40), (-.046, -.049, -.044, -.028))))

    def round_leg(degrees, z):
        x, y = middle(z)
        return Vector((x + math.cos(math.radians(degrees)) * .085, y + math.sin(math.radians(degrees)) * .095, z))

    for title, z in (("top", .378), ("bottom", .158)):
        lay_strap(cloth, title, STRAP, on, [round_leg(k * 30, z) for k in range(12)], .009, .007, closed=True)
    for title, way in (("one", 1), ("two", -1)):  # They cross in front three times.
        lay_strap(cloth, title, STRAP, on, [round_leg(90 + way * (k * 30), .372 - .208 * k / 24) for k in range(25)], .0085, .005 if way > 0 else .0065)
    cloth.mirror()
    edges = cloth.edges[STRAP]

    MIDDLE = 1.012
    high_waist(cloth, PANTS, BELT, BUCKLE, MIDDLE)
    belted = cloth.edges[BELT]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        across = np.sign(p[:, 0]) * n[:, 0]
        column, deep, row = (np.floor(v * DENSITY + .5) for v in (side, forward, z))
        front, back, outside = n[:, 1] > .35, n[:, 1] < -.35, across > .6
        q = np.stack([side, forward, z], 1)
        within = lambda low, high: (z > low) & (z < high)
        shade = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
        tone = 2 + shade - threads(column, deep, row)
        creases = (((.030, .850), (.115, .800)), ((.040, .800), (.105, .735)), ((.075, .455), (.165, .432)), ((.140, .482), (.235, .455)), ((.150, .620), (.225, .596)), ((.070, .590), (.130, .570)))
        behind = (((.030, .815), (.120, .770)), ((.080, .520), (.190, .502)), ((.090, .478), (.170, .452)), ((.130, .440), (.220, .425)))
        tone = np.where(slashes(q - (0, 0, .008), front, creases, .004) | slashes(q - (0, 0, .008), back, behind, .004), 3, tone)
        tone = np.where(slashes(q, front, creases, .005) | slashes(q, back, behind, .005), 1, tone)
        tone = np.where(outside & (deep == 0) & within(.42, 1.02) | (column == 0) & within(.84, 1.02), 1, tone)
        gathered = within(.10, .392)  # Bunched up under the straps.
        ripple = np.mod(row + np.round(np.sin(np.arctan2(forward + .046, side - .162) * 2) * 2), 6)
        tone = np.where(gathered, np.where(ripple == 0, 0, np.where(ripple == 1, 1, np.where(ripple == 4, 3, 2))), tone)
        tone = np.where(within(.392, .404), 0, tone)
        result = dye(GREEN_OLIVE, tone)
        near = plate_edge(q, strap_lines)
        result = np.where(((near < .014) & gathered)[:, None], dye(GREEN_OLIVE, np.zeros(len(p))), result)

        tone = 2 + (n[:, 2] > .45) - (n[:, 2] < -.35)
        tone = np.where((np.floor((forward - .118) * DENSITY + .5) == 0) & within(.026, .09), 1, tone)
        tone = np.where((np.floor((forward - .110) * DENSITY + .5) == 0) & within(.026, .09), 3, tone)
        tone = np.where((np.floor((forward + .062) * DENSITY + .5) == 0) & within(.026, .12), 1, tone)
        tone = np.where(z < .0245, 0, np.where(within(.026, .034), 1, tone))
        result = np.where((stuff == BOOT)[:, None], dye(GREEN_LEATHER, tone), result)
        result = np.where((np.abs(z - MIDDLE + .020) < .005)[:, None] & (stuff == PANTS)[:, None] & (side < .2)[:, None], dye(GREEN_OLIVE, np.zeros(len(p))), result)  # In the shade of the belt.
        result = np.where((stuff == BELT)[:, None], dye(GREEN_LEATHER, north_leather(p, n, belted, False)), result)
        result = np.where((stuff == BUCKLE)[:, None], dye(GREEN_GOLD, 1 + (n[:, 2] > -.2) + (n[:, 2] > .5) - (n[:, 2] < -.6)), result)
        far = plate_edge(q, edges)
        return np.where((stuff == STRAP)[:, None], dye(GREEN_LEATHER, np.where(far < .004, 1, 2) + (n[:, 2] > .4)), result)

    strap_lines = [(a, b) for a, b in edges if a.x > 0]
    edges = strap_lines
    return cloth.result(paint, exact=True)


# The Jumpmaster's set. The cloth of the wraps (dark to light), the fabric of the trousers and shoes, and their soles.
JUMP_WRAP = ["2c090b", "4a0f12", "6b181a", "862222", "9c2d2a", "b03c35"]
JUMP_CLOTH = ["0c0908", "15100e", "1f1815", "29201c", "342924", "41342d"]
JUMP_SOLE = ["0a0807", "1b1512", "2c231e"]
JUMP_METAL = ["2e1f0b", "5c4118", "8f6a2c", "bd9346", "dcb96f", "f2dda3"]  # Brass.
JUMP_COLORS = [
    {"JUMP_WRAP": ["4b4337", "756a57", "9c8f78", "b9ac94", "cabea7", "d9cfba"], "JUMP_CLOTH": ["08080a", "0f0f12", "17171b", "202025", "2a2a30", "36363d"], "JUMP_METAL": ["2e1f0b", "66481a", "a37a2f", "cfa24a", "e6c574", "f7e6b0"]},  # Bone on black, with gold.
    {"JUMP_WRAP": ["0b1424", "13223c", "1d3457", "28466f", "345684", "446a99"], "JUMP_CLOTH": ["0c0d10", "15171b", "1f2227", "2a2e34", "353a41", "434950"], "JUMP_METAL": ["1b1d22", "3b4047", "656c76", "929aa4", "bcc3ca", "e2e7ea"]},  # Blue on dark slate, with silver.
    {"JUMP_WRAP": ["08080a", "111114", "1b1b1f", "26262b", "323238", "404047"], "JUMP_CLOTH": ["241f1b", "39322b", "50473d", "645a4e", "776b5d", "8a7e6e"], "JUMP_METAL": ["2a130c", "552717", "8a4628", "b56a41", "d59468", "efc19c"]},  # Black on ash brown, with copper.
]
FINE |= {name: 2 for name in ("jumpmaster_blindfold", "jumpmaster_wraps", "jumpmaster_pants")}
COLORS |= {name: (None, JUMP_COLORS) for name in ("jumpmaster_blindfold", "jumpmaster_wraps", "jumpmaster_pants")}


class Girth:
    """How far it is round something at each height, if cloth is pulled tight round it: straight over every hollow."""

    def __init__(self, polygons, mirrored=True):
        """polygons: lists of spots. mirrored: whether they are only the right half."""
        self.polygons, self.mirrored, self.known = [[Vector(p) for p in f] for f in polygons], mirrored, {}

    def hull(self, z):
        z = round(z, 4)
        if z not in self.known:
            spots = set()
            for f in self.polygons:
                for a, b in zip(f, f[1:] + f[:1]):
                    if (a.z - z) * (b.z - z) <= 0 and a.z != b.z:
                        at = a.lerp(b, (z - a.z) / (b.z - a.z))
                        spots |= {(at.x, at.y), (-at.x, at.y)} if self.mirrored else {(at.x, at.y)}
            spots, sides = sorted(spots), []
            for way in (spots, spots[::-1]):
                side = []
                for p in way:
                    while len(side) > 1 and (side[-1][0] - side[-2][0]) * (p[1] - side[-2][1]) - (side[-1][1] - side[-2][1]) * (p[0] - side[-2][0]) <= 0:
                        side.pop()
                    side.append(p)
                sides += side[:-1]
            xs, ys = [p[0] for p in sides], [p[1] for p in sides]
            self.known[z] = [Vector(p) for p in sides], Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2))
        return self.known[z]

    def spot(self, turn, z, out=0.0):
        """By degrees from the front."""
        hull, middle = self.hull(z)
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn))))
        far = 0
        for a, b in zip(hull, hull[1:] + hull[:1]):
            a, along = a - middle, b - a
            across = way.x * along.y - way.y * along.x
            if abs(across) > 1e-9:
                t, u = (a.x * along.y - a.y * along.x) / across, (a.x * way.y - a.y * way.x) / across
                if t > 0 and -1e-6 <= u <= 1 + 1e-6:
                    far = max(far, t)
        return Vector((*(middle + way * (far + out)), z))

    def snug(self, turn, z, out=0.0, by=.014):
        """The same, but it also stretches straight over what sticks out this far above and below."""
        middle, here = self.middle(z), self.spot(turn, z, out)
        most = max(((near := self.spot(turn, z + up)) - self.middle(z + up)).length + out - abs(up) * .25 for up in (-by, -by / 2, 0, by / 2, by))
        return middle + (here - middle).normalized() * most

    def middle(self, z):
        return Vector((*self.hull(z)[1], z))


def wind_on(cloth, title, stuff, place, middle, held, bands, count, tuck=None, thick=.007, even=False):
    """Strips of cloth wound round something. Each leans another way, and its lower edge lies over the next.
    place: (degrees, how far along, how far out) -> spot. bands: (from, to, lean, how far out). tuck: where the edges go, if not just under.
    even: whether the two ends of it all are level."""
    tuck = tuck or (lambda turn, t: place(turn, t, -.005))
    for b, (high, low, lean, out) in enumerate(bands):
        at = lambda k, t: t + lean * math.cos(math.radians(k * 360 / count - 50 - b * 70))
        for k in range(count):
            turn = k * 360 / count
            half = (high + low) / 2
            top, bottom = high if even and b == 0 else at(k, high), low if even and b == len(bands) - 1 else at(k, low)
            spots = (tuck(turn, top), place(turn, top, out + .003), place(turn, at(k, half), out + .002 + thick * .43), place(turn, bottom, out + thick), tuck(turn, bottom))
            for r, spot in enumerate(spots):
                cloth.add(f"{title}{b}_{r}_{k}", spot, held(spot, (top, top, at(k, half), bottom, bottom)[r]))
        for k in range(count):
            j = (k + 1) % count
            for r in range(4):
                names = [f"{title}{b}_{r}_{k}", f"{title}{b}_{r}_{j}", f"{title}{b}_{r + 1}_{j}", f"{title}{b}_{r + 1}_{k}"]
                beside = (cloth.points[f"{title}{b}_2_{k}"] + cloth.points[f"{title}{b}_2_{j}"]) / 2  # The edges face along it, away from the strip.
                cloth.face(names, stuff, beside if r in (0, 3) else middle((high + low) / 2))
            cloth.edges.setdefault(stuff, []).append((cloth.points[f"{title}{b}_3_{k}"].copy(), cloth.points[f"{title}{b}_3_{j}"].copy()))


TORSO = ("waist", "rib", "navel", "band", "side", "under", "pec", "blade", "sternum", "bust", "clav", "arm1p", "arm1t", "arm2p", "arm2t", "arm2v")


def torso_skin():
    """The polygons of his or her bare torso, and how the skin around a spot on it moves, evened out."""
    called = {i: name for name, i in body.points.items()}
    own = [f for f in body.faces if all(called[v].startswith(TORSO) for v in f)]
    used = sorted({v for f in own for v in f})

    def held(at, _=None):
        total = {}
        for v in used:
            for sign, end in ((1, "_r"), (-1, "_l")):
                far = (Vector((body.verts[v].x * sign, body.verts[v].y, body.verts[v].z)) - at).length
                if far < .12:
                    for bone, w in body.on_side(body.weights[v], end).items():
                        total[bone] = total.get(bone, 0) + w * math.exp(-(far / .035)**2)
        most = sorted(total.items(), key=lambda item: -item[1])[:4]
        return {bone: w / sum(w for _, w in most) for bone, w in most}

    return [[body.verts[v] for v in f] for f in own], held


def jump_wrap(p, n, edges):
    """Tones for wound cloth: dark under each edge, and worn pale along it."""
    column, deep, row = (np.floor(v * paint_character.DENSITY + .5) for v in p.T)
    chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
    far = plate_edge(p, edges)
    tone = 3 + (n[:, 2] > .5) - (n[:, 2] < -.35)
    tone = np.where(chance(np.floor((column + deep) / 6), row) > .88, tone - 1, tone)  # Creases along the strip.
    shaded = plate_edge(p + (0, 0, .0085), edges)  # Right under the edge of the strip above.
    tone = np.where((shaded < .0052) & (shaded < far), 1, tone)
    tone = np.where(far < .0042, 4, tone)
    return np.where(n[:, 2] < -.75, 1, tone)


def jumpmaster_wraps(him=True):
    """Cloth wound round his stomach, or her breasts, and round the forearms, wrists and palms. The fingers stay bare."""
    cloth = Cloth()
    WRAP, GLOVE = range(2)
    called, letters = {i: name for name, i in body.points.items()}, "pqrstv"

    # The glove under the strips, only over the palm and the back of the hand.
    title = lambda name: name.split("_")[0].rstrip("0123456789") if "_" in name else "hand"
    palm = [f for f in body.faces if all(called[v].startswith(("arm6", "palm", "index", "middle", "ring", "little", "thumb")) for v in f) and title(called[f[0]]) == "hand"]
    heart = sum((body.verts[v] for f in palm for v in f), Vector()) / sum(len(f) for f in palm)
    for f in palm:
        for v in f:
            if "glove_" + called[v] not in cloth.points:
                at, around = body.verts[v], Vector()
                for g in body.faces:
                    if v in g:
                        q = [body.verts[i] for i in g]
                        normal = sum((a.cross(b) for a, b in zip(q, q[1:] + q[:1])), Vector()).normalized()
                        around += normal if normal.dot(sum(q, Vector()) / len(q) - heart) > 0 else -normal
                cloth.add("glove_" + called[v], at + around.normalized() * (.004 if him else .003), body.weights[v])
        cloth.face(["glove_" + called[v] for v in f], GLOVE, heart)

    # Round the arm: 0 at the elbow's end of the forearm, 1 at the wrist, 2 at the knuckles.
    rings = [[body.verts[body.points[f"{ring}{k}"]] for k in letters] for ring in ("arm5", "arm6", "palm")]
    cores = [sum(ring, Vector()) / 6 for ring in rings]
    step = lambda t: (min(int(max(t, 0)), 1), t - min(int(max(t, 0)), 1))

    def core(t):
        i, part = step(t)
        return cores[i].lerp(cores[i + 1], part)

    def on_arm(turn, t, out):
        i, part = step(t)
        k = turn / 60
        a, b = int(k) % 6, (int(k) + 1) % 6
        spots = [rings[i][j].lerp(rings[i + 1][j], part) for j in (a, b)]
        at = spots[0].lerp(spots[1], k - int(k))
        way = (at - core(t)).normalized()
        return at + way * (out + (.003 if k != int(k) else 0))

    def arm_held(_, t):
        hand = float(np.interp(t, (.75, 1, 1.25), (0, .5, 1)))
        return {bone: w for bone, w in (("forearm", 1 - hand), ("hand", hand)) if w > 0}

    size = 1 if him else .6
    bands = [(s, s + .27, .045 * (1 if b % 2 else -1), (.003 + .0015 * (b % 2)) * size) for b, s in enumerate(np.linspace(.08, .86, 5))]
    bands += [(1.13, 1.45, .05, .006 * size), (1.40, 1.72, -.05, .0045 * size)]
    wind_on(cloth, "arm", WRAP, on_arm, core, arm_held, bands, 12)
    cloth.mirror()
    cloth.edges[WRAP] += [tuple(Vector((-at.x, at.y, at.z)) for at in edge) for edge in cloth.edges[WRAP]]

    skin, held = torso_skin()
    girth = Girth(skin)
    near = BVHTree.FromPolygons([p for f in skin for p in f] + [Vector((-p.x, p.y, p.z)) for f in skin for p in f],
                                [tuple(range(s, s + len(f))) for s, f in zip(np.cumsum([0] + [len(f) for f in skin]).tolist(), skin)] +
                                [tuple(range(s, s + len(f))) for s, f in zip((np.cumsum([0] + [len(f) for f in skin]) + sum(len(f) for f in skin)).tolist(), skin)])
    if him:
        # A little askew, because he leans while he stands idle. That is when it has to look level.
        low, high = lambda turn: 1.016, lambda turn: 1.205 - .010 * math.sin(math.radians(turn))
    else:  # Under the arms it has to be lower.
        low = lambda turn: float(np.interp(abs((turn + 180) % 360 - 180), (0, 40, 80, 180), (1.228, 1.226, 1.214, 1.222)))
        high = lambda turn: float(np.interp(abs((turn + 180) % 360 - 180), (0, 30, 80, 110, 180), (1.288, 1.298, 1.278, 1.270, 1.278)))
    height = lambda turn, t: high(turn) + (low(turn) - high(turn)) * t

    def round_her(turn, t, out):
        return girth.snug(turn, height(turn, t), out, .008)

    def to_skin(turn, t):
        at = round_her(turn, t, 0)
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        hit = near.ray_cast(at + way * .02, -way, .12)[0]
        return (hit or at) - way * .004

    count = 5 if him else 3
    lean = .026 if him else .050
    bands = [(t, t + 1.25 / count, lean * (1 if b % 2 else -1), .002 + .002 * (b % 2)) for b, t in enumerate(np.linspace(0, 1 - 1.25 / count, count))]
    wind_on(cloth, "body", WRAP, round_her, lambda t: Vector((0, 0, height(0, t))), held, bands, 32, to_skin, .007 if him else .009, True)
    spots = []
    for f in skin:
        normal = sum((a.cross(b) for a, b in zip(f, f[1:] + f[:1])), Vector()).normalized()
        heart_ = sum(f, Vector()) / len(f)
        normal = normal if normal.dot(heart_ - Vector((0, -.01, heart_.z))) > 0 else -normal
        for a, b in zip(f, f[1:] + f[:1]):
            for at in (a.lerp(heart_, .05), a.lerp(b, .5).lerp(heart_, .05), a.lerp(heart_, .5), heart_):
                turn = math.degrees(math.atan2(at.x, at.y))
                if low(turn) + .006 < at.z < high(turn) - .008:
                    spots += [(at, normal), (Vector((-at.x, at.y, at.z)), Vector((-normal.x, normal.y, normal.z)))]
    cloth.clear(WRAP, 0, 0, .004, over=spots)

    def paint(p, n, stuff):
        tone = jump_wrap(p, n, cloth.edges[WRAP])
        return dye(JUMP_WRAP, np.where(stuff == GLOVE, 1 + (n[:, 2] > .3), tone))

    return cloth.result(paint, exact=True)


def wind_legs(cloth, stuff, like, high, low, count, foot, metal):
    """Binds the shins, over this cloth and the shoes, and the insteps. Before mirror(). foot: (its middle, where the strip goes, how wide it is)."""
    called = {i: name for name, i in body.points.items()}
    shin = [[body.verts[v] for v in f] for f in body.faces if all(called[v].startswith(("calf", "shin", "bend", "low", "cuff", "knee", "cap")) for v in f)]
    girth = Girth([[cloth.points[n] for n in f] for f in cloth.polygons if max(cloth.points[n].z for n in f) < .41 and min(cloth.points[n].z for n in f) < .375] + shin, False)  # Not what hangs over them.
    tree = tree_of(cloth, like)

    def on_leg(turn, z, out):
        at = girth.snug(turn, z, out, .022)
        return Vector((max(at.x, .0015), at.y, at.z))

    wide = (high - low) / count
    bands = [(z, z - wide * 1.35, .007 * (1 if b % 2 else -1), .002 + .0015 * (b % 2)) for b, z in enumerate(np.linspace(high, low + wide * 1.35, count))]
    wind_on(cloth, "shin", stuff, on_leg, girth.middle, lambda at, z: body.SHIN, bands, 14)
    for i, z in enumerate((.345, .285, .225)):  # Clasps down the outside, towards the front.
        way = Vector((math.sin(math.radians(62)), math.cos(math.radians(62)), 0))
        boss(cloth, f"clasp{i}", metal, on_leg(62, z, .010), way, (0, 0, 1), CLASP, .009, body.SHIN, .72)
    x, y, across = foot
    lay_strap(cloth, "foot", stuff, tree, [Vector((x + math.cos(a) * across, y, .034 + math.sin(a) * .11)) for a in np.linspace(-.05, math.pi + .05, 9)], .024, .006)


def boss(cloth, title, stuff, at, out, up, outline, lift, held, dome=.6):
    """A raised piece of metal. outline: its corners, as (sideways, up), going round. dome: how big its flat top is."""
    out = Vector(out).normalized()
    up = (Vector(up) - out * Vector(up).dot(out)).normalized()
    side, count = up.cross(out), len(outline)
    for r, (size, by) in enumerate(((1, -.005), (1, lift * .55), (dome, lift))):
        for k, (x, y) in enumerate(outline):
            cloth.add(f"{title}{r}_{k}", at + (side * x + up * y) * size + out * by, held)
    for k in range(count):
        j = (k + 1) % count
        for r in range(2):
            cloth.face(f"{title}{r}_{k} {title}{r}_{j} {title}{r + 1}_{j} {title}{r + 1}_{k}", stuff, at - out * .01)
    cloth.face([f"{title}2_{k}" for k in range(count)], stuff, at - out * .01)


ROUND_METAL = lambda size, count=10: [(math.cos(math.tau * (k + .5) / count) * size, math.sin(math.tau * (k + .5) / count) * size) for k in range(count)]
CLASP = [(-.017, .005), (-.013, .009), (.013, .009), (.017, .005), (.017, -.005), (.013, -.009), (-.013, -.009), (-.017, -.005)]
FEATHER = [(0, .006), (.008, -.006), (.011, -.024), (.007, -.042), (0, -.056), (-.007, -.042), (-.011, -.024), (-.008, -.006)]


def hang_charms(cloth, metal, cord):
    """A chain slung over the hip from the belt, and two metal feathers on cords that swing beside it. After wind_waist()."""
    _, held = torso_skin()
    girth, top = cloth.waist, cloth.belt
    for i, (turn, long) in enumerate(((-30, .085), (-41, .130))):
        way = Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        side = Vector((way.y, -way.x, 0))
        levels = [top, top - long * .5, top - long, top - long - .06]
        spots = [Vector((*girth.snug(turn, z, .022)[:2], z)) for z in levels]
        name = f"jumpcharm{i}"
        cloth.strip(name, spots)
        ribbon(cloth, name + "cord", cord, [(at, side * .003, way) for at in spots[:3]], [{"hips": 1}, {f"{name}_0": .5, f"{name}_1": .5}, {f"{name}_1": .5, f"{name}_2": .5}], .004)
        boss(cloth, name + "bead", metal, spots[1].lerp(spots[2], .55), way, (0, 0, 1), ROUND_METAL(.0075, 6), .008, {f"{name}_1": 1})
        boss(cloth, name + "feather", metal, spots[2], way, (0, 0, 1), FEATHER, .007, {f"{name}_2": 1}, .45)
    LINKS, ends = 13, (-52, -112)  # The chain hangs in a bow.
    for i in range(LINKS):
        t = i / (LINKS - 1)
        turn, z = ends[0] + (ends[1] - ends[0]) * t, top - .012 - .075 * (1 - (2 * t - 1)**2)
        at, way = girth.snug(turn, z, .010), Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
        slope = .3 * (2 * t - 1) * -4 * .075 / .2
        flat = Vector((way.y, -way.x, slope * 1.6)).normalized()
        long, tall = (.0105, .0062) if i % 2 else (.0105, .0036)
        boss(cloth, f"link{i}", metal, at, way, flat.cross(way), [(-long, tall * .5), (-long * .6, tall), (long * .6, tall), (long, tall * .5), (long, -tall * .5), (long * .6, -tall), (-long * .6, -tall), (-long, -tall * .5)], .005, {"hips": 1})
    for turn in ends:
        boss(cloth, f"pin{turn}", metal, girth.snug(turn, top - .010, .012), (math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0), (0, 0, 1), ROUND_METAL(.010, 8), .009, {"hips": .8, "spine": .2})


def wind_waist(cloth, stuff, low, high, metal):
    """The belt: cloth wound round the waist, knotted beside the middle, with two ends that swing and a medal on the knot. After mirror()."""
    skin, held = torso_skin()
    girth = Girth(skin + [[cloth.points[n] for n in f] for f in cloth.polygons if max(cloth.points[n].z for n in f) > .60])
    wide = (high - low) * .62
    bands = [(high, high - wide, .004, .004), (low + wide, low, -.004, .006), ((high + low + wide) / 2, (high + low - wide) / 2, .008, .011)]
    cloth.waist, cloth.belt = girth, (low + high) / 2
    skin_held = lambda at, z: held(at) if z > .97 else {"hips": .85, "spine": .15}
    wind_on(cloth, "belt", stuff, girth.snug, lambda z: Vector((0, 0, z)), skin_held, bands, 32, lambda turn, z: girth.spot(turn, z, -.012))
    turn, z = 24, (low + high) / 2
    heart, way = girth.spot(turn, z, .016), Vector((math.sin(math.radians(turn)), math.cos(math.radians(turn)), 0))
    side = Vector((way.y, -way.x, 0))
    for r, (size, out) in enumerate(((1, -.012), (1.1, .010), (.60, .022))):
        for k in range(8):
            a = math.tau * (k + .5) / 8
            cloth.add(f"knot{r}_{k}", heart + (side * math.cos(a) * .025 + Vector((0, 0, math.sin(a) * .022))) * size + way * out, held(heart))
    for k in range(8):
        j = (k + 1) % 8
        for r in range(2):
            cloth.face(f"knot{r}_{k} knot{r}_{j} knot{r + 1}_{j} knot{r + 1}_{k}", stuff, heart - way * .006)
    cloth.face([f"knot2_{k}" for k in range(8)], stuff, heart - way * .006)
    boss(cloth, "medal", metal, heart + way * .018, way, (0, 0, 1), ROUND_METAL(.029, 12), .010, held(heart), .74)
    cloth.medal = heart + way * .018, side
    for i, (lean, long, lift) in enumerate(((.046, .25, .018), (-.024, .19, .024))):
        spots, rows = [], 7
        for r in range(rows):
            t = r / (rows - 1)
            level = z - .006 - long * t
            at = girth.spot(turn, max(level, .62), lift + .004 * math.sin(t * 7 + i * 2)) + side * lean * t
            spots.append(Vector((at.x, at.y, level)))
        name = f"jumpend{i}"
        cloth.strip(name, [spots[k] for k in (0, 2, 4, 6)])
        weights = []
        for r in range(rows):
            at = r / 2 - .5
            own = {f"{name}_{k}": max(0, 1 - abs(min(max(at, 0), 2) - k)) for k in range(3)}
            weights.append({"hips": 1} if r == 0 else {bone: w for bone, w in own.items() if w > .001})
        ribbon(cloth, name, stuff, [(at, side * (.017 + .005 * r / rows), way) for r, at in enumerate(spots)], weights, .005)
        tip = spots[-1]  # A metal end on each.
        boss(cloth, name + "tip", metal, tip + Vector((0, 0, .004)), way, (0, 0, 1), [(-.024, .009), (.024, .009), (.024, -.006), (.014, -.012), (-.014, -.012), (-.024, -.006)], .004, weights[-1], .8)


def jump_cloth(p, n, stuffs, cloth, cut):
    """Paints the trousers. stuffs: where the wraps, the shoes, their soles and the metal are. cut: where the seams go. Its `leg` gives the middle of a leg at a height."""
    wrap, shoe, sole, metal = stuffs
    D = paint_character.DENSITY
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    column, deep, row = (np.floor(v * D + .5) for v in (side, forward, z))
    front, back = n[:, 1] > .35, n[:, 1] < -.35
    q = np.stack([side, forward, z], 1)
    flat = q * (1, 0, 1)
    light = np.where(n[:, 2] > .45, 1, np.where(n[:, 2] < -.35, -1, 0))
    tone = 2 + light + threads(np.floor(column / 2), np.floor(deep / 2), row)

    def line(where, path, dashed=True):
        """A seam: a groove, with a row of stitches below it."""
        nonlocal tone
        lines = [((x, 0, h), (x2, 0, h2)) for (x, h), (x2, h2) in zip(path, path[1:])]
        far, beside = plate_edge(flat, lines), plate_edge(flat + (0, 0, .0105), lines)
        tone = np.where(where & (beside < .0024) & (np.mod(column + np.floor(row / 2), 4) < 2), 5, tone) if dashed else tone
        tone = np.where(where & (far < .0026), 0, tone)

    for where, lines in zip((front, back), cut["creases"]):
        tone = np.where(slashes(q - (0, 0, .006), where, lines, .003), 3, tone)
        tone = np.where(slashes(q, where, lines, .003), 0, tone)
    low, high = cut["bunch"]
    x, y = cut["leg"](z)
    turn = np.degrees(np.arctan2(forward - y, side - x)) % 360
    fold, number = np.mod(turn, 24), np.floor(turn / 24)
    top = low + (high - low) * (.45 + .55 * np.mod(number * .618, 1))  # The gathers reach up by turns.
    tone = np.where((z < top) & (fold < 4), 0, np.where((z < top - .008) & (fold > 10) & (fold < 15), 4, tone))

    # A quilted panel over each knee.
    left, right, bottom, over = cut["knee"]
    arch = over + .018 * (1 - ((side - (left + right) / 2) / ((right - left) / 2))**2)
    panel = front & (side > left) & (side < right) & (z > bottom) & (z < arch)
    quilt = np.minimum(np.mod(side + z, .030), np.mod(side - z, .030))
    tone = np.where(panel, np.where(quilt < .0036, 0, 3 + light), tone)
    edge = np.minimum(np.minimum(side - left, right - side), np.minimum(z - bottom, arch - z))
    tone = np.where(panel & (edge < .0115), 2, tone)
    tone = np.where(panel & (edge > .0055) & (edge < .0095) & (np.mod(column + row, 4) < 2), 5, tone)
    tone = np.where(front & (np.abs(edge) < .0030), 0, tone)

    line(front, cut["pocket"])
    line(front, [(a + .010, b + .012) for a, b in cut["pocket"]], False)
    line(front, cut["panel"])
    line(back, cut["yoke"])
    for one, two in zip(cut["back"], cut["back"][1:] + cut["back"][:1]):
        line(back, [one, two], False)
    line(back, cut["flap"])
    tone = np.where((front | back) & (side < .0022) & (z > .80), 0, tone)
    result = dye(JUMP_CLOTH, tone)
    # Studs at the ends of the pockets.
    for where, spots in ((front, [cut["pocket"][0], cut["pocket"][-1]]), (back, cut["flap"][:1] + cut["flap"][1:2] + cut["flap"][-1:])):
        for a, b in spots:
            far = np.hypot(side - a, z - b)
            result = np.where((where & (far < .0085))[:, None], dye(JUMP_CLOTH, np.zeros(len(p))), result)
            result = np.where((where & (far < .0062))[:, None], dye(JUMP_METAL, 3 + (z > b + .001)), result)

    # An embroidered stripe down the outside: arrows that point up, between two metal threads.
    off = np.abs(forward - y)
    stripe = (np.sign(p[:, 0]) * n[:, 0] > .55) & (off < .021) & (z > high - .010)
    arrow = np.mod(z + off * .9, .034)
    own = np.where(arrow[:, None] < .0125, dye(JUMP_METAL, np.where(arrow < .0045, 2, 3)), dye(JUMP_WRAP, 1 + (np.mod(row, 2) == 0)))
    own = np.where((off > .0125)[:, None], dye(JUMP_WRAP, np.full(len(p), 1)), own)
    own = np.where((off > .0155)[:, None], dye(JUMP_METAL, 2 + (np.mod(row, 3) == 0)), own)
    own = np.where((off > .0190)[:, None], dye(JUMP_CLOTH, np.zeros(len(p))), own)
    result = np.where(stripe[:, None], own, result)

    result = np.where(shoe[:, None], dye(JUMP_CLOTH, 1 + (n[:, 2] > .45) + ((np.mod(column, 9) == 0) & (z > .03))), result)
    result = np.where(sole[:, None], dye(JUMP_SOLE, 1 + (n[:, 2] > .3) - (n[:, 2] < -.5)), result)
    result = np.where(wrap[:, None], dye(JUMP_WRAP, jump_wrap(p, n, cloth.edges[cut["wrap"]])), result)
    shine = 2 + (n[:, 2] > -.2) + (n[:, 2] > .35) - (n[:, 2] < -.6) + ((np.mod(column + row, 7) == 0) & (n[:, 2] > -.2))
    middle, way = cloth.medal  # The same arrow on the medal, twice.
    here = p - np.array(middle)
    across, up = np.abs(here @ np.array(way)), here[:, 2]
    near = np.hypot(across, up) < .0205
    shine = np.where(near, np.where(((np.abs(up + across * .9 - .010) < .0032) | (np.abs(up + across * .9 + .003) < .0032)) & (across < .0135), 0, 3), shine)
    return np.where(metal[:, None], dye(JUMP_METAL, shine), result)


def jumpmaster_pants():
    """Baggy dark trousers that hang over the bindings just below the knee. From there cloth is wound tight round the shins and feet, over
    soft shoes, and more of it round the waist as a belt."""
    legs = [("hem", .765, (.120, .000), .112, .128, body.THIGH),
            ("thigh", .640, (.136, -.004), .120, .134, body.THIGH),
            ("over", .556, (.146, -.004), .126, .140, body.THIGH),
            ("knee", .508, (.150, -.008), .128, .142, KNEE_WEIGHTS),
            ("under", .455, (.153, -.022), .128, .140, body.SHIN),
            ("bunch", .412, (.154, -.036), .118, .128, body.SHIN, .012, -90),
            ("fall", .392, (.154, -.044), .102, .110, body.SHIN, .012, -90),
            ("tuck", .405, (.153, -.046), .080, .086, body.SHIN),
            ("calf", .370, (.151, -.050), .082, .088, body.SHIN),
            ("mid", .300, (.155, -.056), .074, .082, body.SHIN),
            ("low", .220, (.162, -.053), .056, .064, body.SHIN),
            ("end", .160, (.168, -.047), .048, .058, body.SHIN)]
    points, polygons, _, boots, weights = trousers(legs, [], None)
    cloth = Cloth()
    PANTS, SHOE, SOLE, WRAP, METAL = range(5)
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"p{i}", at, weight)
    for f, own in zip(polygons, boots):
        cloth.polygons.append([f"p{i}" for i in f])
        cloth.stuff.append(PANTS if not own else SOLE if max(points[i].z for i in f) < .0245 else SHOE)
    wind_legs(cloth, WRAP, (SHOE, SOLE), .405, .096, 7, (.180, .040, .085), METAL)
    cloth.mirror()
    cloth.edges[WRAP] += [tuple(Vector((-at.x, at.y, at.z)) for at in edge) for edge in cloth.edges[WRAP]]
    wind_waist(cloth, WRAP, .980, 1.042, METAL)
    hang_charms(cloth, METAL, WRAP)
    cut = dict(
        wrap=WRAP, bunch=(.385, .470), leg=lambda z: [np.interp(z, [leg[1] for leg in legs[6::-1]], [leg[2][k] for leg in legs[6::-1]]) for k in (0, 1)],
        creases=((((.030, .850), (.085, .815)), ((.190, .700), (.240, .672)), ((.040, .700), (.080, .680))), (((.030, .790), (.120, .750)), ((.080, .530), (.190, .508)), ((.140, .640), (.230, .610)))),
        knee=(.085, .215, .490, .600), pocket=[(.092, .958), (.104, .915), (.128, .880), (.166, .862)], panel=[(.118, .872), (.126, .760), (.150, .622)],
        yoke=[(0, .905), (.080, .922), (.170, .945)], back=[(.050, .885), (.128, .893), (.128, .815), (.089, .798), (.050, .812)], flap=[(.050, .862), (.089, .846), (.128, .868)])

    def paint(p, n, stuff):
        return jump_cloth(p, n, (stuff == WRAP, stuff == SHOE, stuff == SOLE, stuff == METAL), cloth, cut)

    return cloth.result(paint, exact=True)


def jumpmaster_blindfold():
    """A thick strip of cloth tied over the eyes, with two very long ends that stream from the knot behind and widen towards the bottom.
    It sits on the skin and leaves hair as it is, so thick hair falls over it."""
    cloth = Cloth()
    BAND, TIE = range(2)
    verts, faces, weights = getattr(body, "HIS", (body.verts, body.faces, body.weights))
    girth = Girth([[verts[v] for v in f] for f in faces if all(weights[v] == body.HEAD for v in f)])
    ROUND = 32
    middle = lambda turn: 1.709 - .028 * math.cos(math.radians(turn))  # Over the eyes, the tops of the ears, and higher behind.

    def at(turn, up, out):
        """Level slices, as high as the band is there."""
        return girth.spot(turn, middle(turn) + up, out)

    rows = ((.039, -.006), (.038, .009), (.026, .0145), (.011, .0150), (.006, .0110), (-.012, .0165), (-.026, .0150), (-.034, .0095), (-.035, -.006))
    for r, (up, out) in enumerate(rows):
        for k in range(ROUND):
            turn = k * 360 / ROUND
            cloth.add(f"band{r}_{k}", at(turn, up, out), body.HEAD)
    for k in range(ROUND):
        j = (k + 1) % ROUND
        level = middle(k * 360 / ROUND)
        for r in range(len(rows) - 1):
            inside = (0, .01, level - .2 if r == 0 else level + .2 if r == len(rows) - 2 else level)
            cloth.face(f"band{r}_{k} band{r}_{j} band{r + 1}_{j} band{r + 1}_{k}", BAND, inside)
        cloth.face(f"band0_{k} band0_{j} band{len(rows) - 1}_{j} band{len(rows) - 1}_{k}", BAND, (0, .01, level), True)  # The inside, for when nobody wears it.

    back = at(180, 0, .016)
    knot = back + Vector((0, -.006, 0))
    for r, (size, y) in enumerate(((.95, .020), (1.05, -.002), (.60, -.013))):
        for k in range(8):
            a = math.tau * (k + .5) / 8
            cloth.add(f"knot{r}_{k}", knot + Vector((math.cos(a) * .032 * size, y, math.sin(a) * .027 * size)), body.HEAD)
    for k in range(8):
        j = (k + 1) % 8
        for r in range(2):
            cloth.face(f"knot{r}_{k} knot{r}_{j} knot{r + 1}_{j} knot{r + 1}_{k}", BAND, knot)
    cloth.face([f"knot2_{k}" for k in range(8)], BAND, knot)

    # The ends, each in four lengths that hinge on one another.
    dangles, where = [], {}
    for side, sign, long in (("r", 1, .185), ("l", -1, .165)):
        line = lambda t: knot + Vector((sign * (.014 + .034 * min(t, 1) + .016 * t), -.010, -.008 - long * t))
        for i in range(4):
            name = f"tie_{side}" + (f"_{i}" if i else "")
            spots, last = [], i == 3
            for s in (-.03, .33, .67, 1.0):
                t = i + s
                half = float(np.interp(t, (0, .5, 2, 4), (.011, .018, .030, .052)))
                spots.append((line(max(t, 0)) + Vector((0, .0035 * math.sin(t * 4.2 + sign), 0)), Vector((half, 0, 0)), Vector((0, -1, 0))))
            start = len(cloth.polygons)
            ribbon(cloth, name, TIE, spots, body.HEAD, .0036 - .0003 * i)
            if last:  # Cut at a slant.
                for key in "ad":
                    cloth.points[f"{name}3{key}"].z += .030 * sign
            for f in cloth.polygons[start:]:
                spot = sum((cloth.points[n] for n in f), Vector()) / len(f)
                where[tuple(round(c, 4) for c in spot)] = name
            dangles.append((name, name, line(i), (f"tie_{side}" + (f"_{i - 1}" if i > 1 else "")) if i else None))
    spots = [(Vector(spot), name) for spot, name in where.items()]
    owner = lambda here: min(spots, key=lambda own: (own[0] - here).length)[1]
    hinges = [(name, lambda here, own=own: owner(here) == own, hinge, parent) for name, own, hinge, parent in dangles]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * paint_character.DENSITY + .5) for v in (side, forward, z))
        chance = lambda a, b: np.modf(np.abs(np.sin(a * 12.9898 + b * 78.233) * 43758.5453))[0]
        tone = 3 + (n[:, 2] > .45) - (n[:, 2] < -.3)
        level = z - (1.709 - .028 * (forward - .01) / np.maximum(np.hypot(side, forward - .01), 1e-6))
        lines = np.floor(level * paint_character.DENSITY + .5)
        tone = np.where((stuff == BAND) & (chance(np.floor((column + deep) / 6), lines) > .84), 2, tone)  # Folds that run round.
        tone = np.where((stuff == BAND) & (np.abs(level - .0075) < .004), 1, tone)
        tone = np.where((stuff == BAND) & (forward < -.122) & (np.mod(column + row, 3) == 0), 1, tone)  # The knot.
        tie = 3 + (chance(column, np.floor(row / 9)) > .75) - (chance(column + 3, np.floor(row / 7)) > .72)
        tie = np.where(np.abs(n[:, 1]) < .5, 2, tie)
        return dye(JUMP_WRAP, np.where(stuff == TIE, tie, tone))

    points, polygons, painted = cloth.result(paint, exact=True)[:3]
    return points, polygons, painted, [s == TIE for s in cloth.stuff], None, None, hinges, None, False


def on_cloth(cloth):
    """Lays things over the right half of what the cloth has so far. Returns where the cloth is nearest to a spot, `out` in front of it, and the weights there."""
    names = list(cloth.points)
    order, points = {n: i for i, n in enumerate(names)}, [p.copy() for p in cloth.points.values()]
    threes = [(f[0], f[k], f[k + 1]) for f in cloth.polygons for k in range(1, len(f) - 1)]
    tree = BVHTree.FromPolygons(points, [[order[n] for n in f] for f in threes])

    def lay(x, z, out, y=None):
        """y: near which depth. Otherwise, the front."""
        if y is None:
            at, normal, f, _ = tree.ray_cast((max(x, 1e-4), 1, z), (0, -1, 0))
        else:
            at, normal, f, _ = tree.find_nearest((max(x, 1e-4), y, z))
        corners = [cloth.points[n] for n in threes[f]]
        whole = (corners[1] - corners[0]).cross(corners[2] - corners[0]).length
        share = [(corners[k - 2] - at).cross(corners[k - 1] - at).length / whole for k in range(3)]
        weight = {}
        for n, part in zip(threes[f], share):
            for bone, w in cloth.weights[n].items():
                weight[bone] = weight.get(bone, 0) + w * part / sum(share)
        at = at + normal * out
        return Vector((0 if x == 0 else at.x, at.y, at.z)), weight

    return lay


def lay_strip(cloth, lay, title, rows, stuff, out, edges):
    """A strip of cloth that lies on what `lay` is from on_cloth(). Adds its long edges to `edges`. rows: across it, from the inside out, as (x, z) in front, or (x, y, z)."""
    between = lambda a, b: tuple((u + v) / 2 for u, v in zip(a, b))
    rows = [[row[c // 2] if c % 2 == 0 else between(row[c // 2], row[c // 2 + 1]) for c in range(2 * len(row) - 1)] for row in rows]  # Finer, to follow it.
    for r, row in enumerate(rows):
        for c, (x, *y, z) in enumerate(row):
            for more, by in (("", out), ("_in", -.002)):
                cloth.add(f"{title}{r}_{c}{more}", *lay(x, z, by, *y))
    last, end = len(rows) - 1, len(rows[0]) - 1
    ahead = lambda *n: sum((cloth.points[k] for k in n), Vector()) / len(n)
    for r in range(last):
        for c in range(end):
            names = [f"{title}{r}_{c}", f"{title}{r}_{c + 1}", f"{title}{r + 1}_{c + 1}", f"{title}{r + 1}_{c}"]
            cloth.face(names, stuff, ahead(*(n + "_in" for n in names)))
        for c in (0, end):
            a, b = f"{title}{r}_{c}", f"{title}{r + 1}_{c}"
            if cloth.points[a].x > 0 or cloth.points[b].x > 0:
                cloth.face([a, b, b + "_in", a + "_in"], stuff, ahead(f"{title}{r}_{1}" if c == 0 else f"{title}{r}_{end - 1}", f"{title}{r + 1}_{1}" if c == 0 else f"{title}{r + 1}_{end - 1}"))
                edges.append((cloth.points[a], cloth.points[b]))
    for r in (0, last):
        for c in range(end):
            a, b = f"{title}{r}_{c}", f"{title}{r}_{c + 1}"
            if cloth.points[b].x > 0 and not (title == "lapel" and r == last):
                cloth.face([a, b, b + "_in", a + "_in"], stuff, ahead(f"{title}{abs(r - 1)}_{c}", f"{title}{abs(r - 1)}_{c + 1}"))


# Every length is in metres. The rows go from the front centre round to the back centre. button: where the jacket closes. lapel: how wide, next to his.
TUX_ROW = lambda wide, front, back: ((0, front), (.54 * wide, front * .97), (.87 * wide, front * .62), (wide, -.004), (.90 * wide, back * .66), (.52 * wide, back * .98), (0, back))
HIS_TUXEDO = HIS_HOODIE | dict(
    shirt=True, thick=.013, more={"clav2": .018, "arm1p": .024, "arm0q": .016, "arm1r": .013, "arm1s": .012}, own={"pec0": (0, .171, 1.339), "pec1": (.132, .153, 1.331), "pec2": (.186, .113, 1.317)},
    armpit={"arm2p": (0, .004, -.006), "arm2v": (0, 0, -.014)},
    neck=[((0, .108, 1.447), {"chest": 1}), ((.046, .099, 1.455), {"chest": 1}), ((.078, .046, 1.494), {"chest": .75, "clavicle": .25}), ((.097, -.009, 1.520), {"chest": .75, "clavicle": .25}), ((.069, -.092, 1.510), {"chest": .75, "clavicle": .25}), ((0, -.111, 1.490), {"chest": 1})],
    collar=((0, .094, 1.492), (.036, .086, 1.498), (.068, .046, 1.519), (.080, -.008, 1.538), (.064, -.078, 1.542), (0, -.100, 1.538)),
    rows={"ribs": (1.220, TUX_ROW(.198, .169, -.134), [{"chest": .65, "spine": .35}] * 7), "belly": (1.100, TUX_ROW(.184, .162, -.120), [{"spine": .9, "hips": .1}] * 7), "belt": (.995, TUX_ROW(.193, .167, -.147), [{"spine": .3, "hips": .7}] * 7),
          "slack": (.925, TUX_ROW(.210, .177, -.165), [RIDER_SHARE(x) for x in (0, .08, .10, .08, .05, .03, 0)]), "hem": (.850, TUX_ROW(.230, .188, -.181), [RIDER_SHARE(x) for x in (0, .20, .26, .21, .13, .07, 0)])},
    sleeves={"arm2": ("arm2", .015), "arm3": ("arm3", .016), "arm4": ("arm4", .016), "arm5": ("arm5", .015), "full": ("arm5", .015, "arm6", .50, body.FORE), "end": ("arm5", .015, "arm6", .84, body.FORE),
             "cuff": ("arm6", .008, "palm", .06, {"forearm": .8, "hand": .2}), "wrist": ("arm6", .002, "palm", .02, {"forearm": .8, "hand": .2})},
    button=1.110, lapel=1, pockets=(.975, .104, .038))


def tuxedo_jacket(shape=HIS_TUXEDO):
    """A fitted tuxedo jacket, closed with one button: satin lapels that end in a peak, a white pleated shirt with a folded collar, and a long tie."""
    cloth = Cloth()
    BODY, SLEEVE, LINING, SHIRT, LAPEL, TIE = range(6)
    core = baggy_top(cloth, shape, BODY, SLEEVE, BODY, SHIRT, LINING)
    neck, rows, button, wide = shape["neck"], shape["rows"], shape["button"], shape["lapel"]
    tall = neck[0][0][2] - button
    lay = on_cloth(cloth)
    behind = Vector((0, shape["trunk"][1], neck[3][0][2]))

    # The shirt's collar: it stands up round the neck, and folds over outwards, down to a point on either side of the tie.
    for i, ((at, weight), high) in enumerate(zip(neck, shape["collar"])):
        high = Vector(high)
        out = Vector((high.x, high.y - behind.y, 0)).normalized()
        cloth.add(f"fold{i}", high, weight)
        cloth.add(f"throat{i}", high - out * .008 - Vector((0, 0, .003)), weight)
        cloth.add(f"deep{i}", Vector(at).lerp(Vector((0, behind.y, at[2] - .030)), .45), weight)
        at = Vector(at)
        tip = at.lerp(high, .28) + out * .009 if i > 1 else lay(.045 * wide, neck[0][0][2] - .022, .014)[0] if i else Vector((.011, high.y + .009, high.z - .010))
        cloth.add(f"leaf{i}", tip, weight)
    for i in range(5):
        cloth.face(f"neck{i} neck{i + 1} fold{i + 1} fold{i}", SHIRT, behind)
        cloth.face(f"fold{i} fold{i + 1} throat{i + 1} throat{i}", SHIRT, (0, 0, 0))
        cloth.face(f"throat{i} throat{i + 1} deep{i + 1} deep{i}", SHIRT, behind, True)
        cloth.face(f"fold{i} fold{i + 1} leaf{i + 1} leaf{i}", SHIRT, behind)
        cloth.face(f"leaf{i} leaf{i + 1} neck{i + 1} neck{i}", SHIRT, (0, 0, 9))

    edges = {LAPEL: [], TIE: []}

    strip = lambda title, rows, stuff, out: lay_strip(cloth, lay, title, rows, stuff, out, edges[stuff])

    # The lapels, from the button up to the peak, in to the notch, and on as the collar behind the neck. x is his, and height a share of the way up.
    front = [((.004, .00), (.010, .005), (.017, .01)), ((.018, .21), (.045, .24), (.074, .28)), ((.029, .43), (.066, .50), (.106, .56)), ((.034, .55), (.073, .605), (.118, .655)), ((.038, .66), (.080, .715), (.136, .79)), ((.042, .75), (.064, .750), (.086, .735)), ((.050, .90), (.076, .875), (.106, .84))]
    lapel = [[(x * wide, button + t * tall) for x, t in row] for row in front]
    for at, _ in neck[2:]:
        at = Vector(at)
        out = Vector((at.x, at.y - behind.y, 0)).normalized()
        lapel.append([(0 if at.x == 0 else (at + out * by * wide).x, (at + out * by * wide).y, at.z - .45 * by * wide) for by in (.002, .018, .036)])
    strip("lapel", lapel, LAPEL, .009)
    strip("tie", [[(0, button + t * tall), (x * wide, button + t * tall)] for t, x in ((.045, .019), (.30, .027), (.52, .023), (.67, .020), (.88, .012))], TIE, .010)
    lay = on_cloth(cloth)  # Over the collar too.
    strip("knot", [[(0, button + t * tall), (x * wide, button + t * tall)] for t, x in ((.84, .013), (.93, .021), (1.05, .022))], TIE, .007)
    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    cloth.mirror()
    inner = [row[0] for row in lapel[:7]]
    end, joint = np.array(core["end"]), np.array(core["arm4"])

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        q, left = np.stack([side, forward, z], 1), p[:, 0] < 0
        front, back = n[:, 1] > .3, n[:, 1] < -.3
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))
        hem, high, ribs = rows["hem"][0], neck[0][0][2], rows["ribs"][0]
        line = lambda where, a, b, width=.0045: slashes(q, where, ((a, b),), width)
        across = rows["belly"][1][3][0]
        # Plain wool: a dart down the front, a crease that pulls at the button, and the seams behind.
        tone = 3 + shade
        tone = np.where(line(front, (.16 * across, button + .022), (.60 * across, button + .060)), 2, tone)
        tone = np.where(line(front | back, (.66 * across, ribs - .010), (.58 * across, button - .100), .0040), 2, tone)
        tone = np.where(back & (column == 0), 1, tone)
        tone = np.where(back & (side < .009) & (z < hem + .130), 0, tone)  # The vent.
        tone = np.where((np.abs(n[:, 0]) > .6) & (deep == 0) & (z < ribs), 1, tone)
        # Below the button the fronts part in a curve, over the dark of the trousers.
        part = .052 * np.clip((button - .040 - z) / (button - .040 - hem), 0, 1) ** 1.7
        tone = np.where(front & (z < button) & (column == 0), 1, tone)
        tone = np.where(front & (part > .006) & (side < part + .008), 4, tone)
        tone = np.where(front & (part > .006) & (side < part), 0, tone)
        # Pockets with a satin welt, and one on his left breast with a folded handkerchief in it.
        level, at, half = shape["pockets"]
        slit = z - level
        tone = np.where(front & (np.abs(side - at) < half) & (np.abs(slit) < .0085), 8, tone)
        tone = np.where(front & (np.abs(side - at) < half) & (slit < -.0045) & (slit > -.0125), 1, tone)
        breast, spot = button + .53 * tall, .126 * wide
        x = side - spot
        tone = np.where(left & front & (np.abs(x) < .021 * wide) & (np.abs(z - breast - .15 * x) < .0055), 1, tone)
        peak = z - breast - .005
        folded = left & front & (peak > 0) & (peak < .022 * wide - np.abs(np.mod(x + .021 * wide, .021 * wide) - .0105 * wide) * .9) & (np.abs(x) < .018 * wide)
        tone = np.where(folded, 12 + (np.mod(column, 3) > 0), tone)
        # The shirt between the lapels, with pleats on either side of the buttons.
        reach = np.interp(z, [s[1] for s in inner], [s[0] for s in inner]) + .006
        opening = front & (z > button + .070 * tall) & (side < reach) | (stuff == BODY) & (z > high - .012) & (side < reach) & (forward > 0)
        linen = 12 + np.minimum(shade, 0) + (shade > 0)
        pleated = linen - ((np.mod(column, 3) == 0) & (side > .018 * wide))
        tone = np.where(opening, pleated, tone)
        tone = np.where(front & (np.hypot(side, z - button + .016) < .0125), 1, tone)
        tone = np.where(front & (np.hypot(side, z - button + .016) < .0085), 9, tone)

        # Sleeves: a few creases inside the elbow, and buttons at the back of the cuff.
        arm = 3 + shade
        along = ((q - joint) @ (end - joint)) / np.dot(end - joint, end - joint)
        for spot, slant in ((-.55, .5), (-.10, -.5), (.12, .5), (.40, -.4)):
            arm = np.where(np.abs(along - spot - slant * (forward - joint[1]) * 2.2) < .018, 2, arm)
        for spot in (.80, .87, .94):
            arm = np.where((n[:, 1] < -.5) & (np.abs(along - spot) < .020) & (np.abs(side - end[0]) < .0070), 9, arm)
        arm = np.where(along > .985, 1, arm)
        # Satin, with a soft light down the middle and a dark edge. A tie with fine slanted stripes.
        far = plate_edge(q, edges[LAPEL])
        satin = np.where(far < .0050, 6, 7 + (far > .016) + (n[:, 2] > .5))
        tie = 15 + (np.mod(row + np.where(left, -column, column), 6) < 2) + (n[:, 2] > .5)
        tie = np.where(plate_edge(q, edges[TIE]) < .0042, 14, tie)
        tie = np.where((z > button + .84 * tall) & (tie > 14), 16, tie)  # The knot.
        fold = linen - (plate_edge(q, seam) < .0055)
        return dye(TUXEDO, np.select([stuff == LINING, stuff == SLEEVE, stuff == SHIRT, stuff == LAPEL, stuff == TIE], [0, arm, fold, satin, tie], tone))

    seam = [(cloth.points[f"leaf{i}"], cloth.points[f"leaf{i + 1}"]) for i in range(5)]
    return cloth.result(paint)


def paint_tuxedo(p, n, middle, waist, hips, shoe, sole, lining=False):
    """Black dress trousers with a satin waistband and a satin stripe down the outside, over patent leather shoes. For both bodies, like paint_khakis().
    middle: where the middle of the leg is at each height, across and ahead. hips: how much broader than hers."""
    side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
    q, outward = np.stack([side, forward, z], 1), n[:, 0] * np.sign(p[:, 0])
    front, back = n[:, 1] > .45, n[:, 1] < -.45
    x, y = middle(z)
    tone = 3 + np.where(n[:, 2] > .6, 1, np.where(n[:, 2] < -.45, -1, 0))
    dark = slashes(q, front, (((.026 * hips, .862), (.088 * hips, .836)), ((.036 * hips, .826), (.080 * hips, .792))), .0045) | slashes(q, back, (((.030 * hips, .776), (.100 * hips, .752)),), .0045)
    for high, slant in ((.520, -.3), (.474, .3)):
        dark |= back & (np.abs(z - high - slant * (side - x)) < .0045) & (np.abs(side - x) < .050)
    tone = np.where(dark, 2, tone)
    tone = np.where((front | back) & (column == np.floor(x * DENSITY + .5)) & (z < .80) & (z > .14), np.where(front, 4, 2), tone)  # Ironed.
    tone = np.where((column == 0) & (z > .82) & (z < waist[0]), 1, tone)
    tone = np.where(front & (column == 4) & (z > .880) & (z < waist[0]), 2, tone)
    stripe = np.abs(forward - y)
    tone = np.where((outward > .5) & (side > x) & (stripe < .0165) & (z < waist[0]), 6, tone)
    tone = np.where((outward > .5) & (side > x) & (stripe < .0120) & (z < waist[0]), 8, tone)
    tone = np.where(z > waist[0], np.where(np.abs(z - waist[0]) < .005, 1, 7 + (row % 3 == 0)), tone)
    tone = np.where(lining | (n[:, 2] > .8) & (z > waist[1] - .006), 0, tone)
    # Patent leather, that catches the light along the toe, with laces.
    toe = float(np.max(forward[shoe])) if np.any(shoe) else .15
    patent = 21 + (n[:, 2] > .5) - (n[:, 2] < -.3)
    patent = np.where((n[:, 2] > .3) & (np.abs(forward - toe * .80) < .006) & (np.abs(side - x) < .020), 23, patent)
    patent = np.where((forward < toe * .62) & (forward > toe * .56) & (z > .02), 20, patent)
    return dye(TUXEDO, np.select([sole, shoe], [20, patent], tone))


def tuxedo_trousers():
    """Slim dress trousers with a satin stripe, resting on a pair of patent leather shoes."""
    legs = [("hem", .765, (.114, .000), .100, .115, body.THIGH), ("thigh", .640, (.127, -.002), .091, .104, body.THIGH), ("over", .556, (.138, .001), .083, .095, body.THIGH),
            ("knee", .508, (.143, .004), .080, .092, KNEE_WEIGHTS), ("under", .458, (.147, -.008), .080, .094, body.SHIN), ("calf", .345, (.155, -.034), .081, .096, body.SHIN)]
    folds = [(.200, .082, .101, .004, 90, ()), (.128, .084, .106, .012, 100, (("d", -.02),)), (.108, .081, .102, .012, 90, ()), (.056, .090, .118, .032, -90, ())]
    heights = [.06] + [leg[1] for leg in legs][::-1]
    middle = lambda z: (np.interp(z, heights, [.166] + [leg[2][0] for leg in legs][::-1]), np.interp(z, heights, [-.034] + [leg[2][1] for leg in legs][::-1]))

    def paint(p, n, soft, boot):
        boot = np.array(boot, dtype=bool)
        return paint_tuxedo(p, n, middle, (.936, .976), 1.25, boot, boot & (p[:, 2] < .0245))

    return trousers(legs, folds, paint, waist=.976)


def ballistic_vest():
    """A plate carrier over the compression shirt: a stiff plate in front and behind, straps over the shoulders, a wide band round the sides,
    and pouches for magazines."""
    cloth = Cloth()
    SHIRT, PLATE, POUCH, STRAP = range(4)
    points, polygons, shirt_paint, _, weights = compression_shirt()
    for i, (at, weight) in enumerate(zip(points, weights)):
        cloth.add(f"shirt{i}", at, weight)
    cloth.polygons += [[f"shirt{v}" for v in f] for f in polygons]
    cloth.stuff += [SHIRT] * len(polygons)
    lay, edges = on_cloth(cloth), {STRAP: []}
    strip = lambda title, rows, out: lay_strip(cloth, lay, title, rows, STRAP, out, edges[STRAP])

    # The straps, and the band round the sides. Both go under the plates at either end.
    over = ((.100, 1.370), (.085, 1.430), (.050, 1.486), (.010, 1.506), (-.035, 1.508), (-.080, 1.488), (-.112, 1.440), (-.125, 1.390))
    strip("strap", [[(x, y, z) for x in (.066, .112)] for y, z in over], .013)
    sides = ((.100, .125), (.140, .095), (.166, .050), (.180, -.008), (.166, -.065), (.130, -.100), (.095, -.115))
    strip("band", [[(x, y, z) for z in (1.255, 1.195, 1.135)] for x, y in sides], .013)

    # The plates, both on the chest, so that they never bend.
    CHEST = {"chest": 1}
    ahead = lambda x, z: float(np.interp(z, (1.110, 1.230, 1.340, 1.410), (.189, .195, .196, .168))) - 1.7 * x * x
    behind = lambda x, z: -float(np.interp(z, (1.110, 1.230, 1.340, 1.440, 1.465), (.146, .154, .164, .154, .144))) + .25 * x * x
    shares = (0, .34, .68, 1)
    front = [[Vector((x * t, ahead(x * t, z), z)) for t in shares] for z, x in ((1.408, .066), (1.385, .088), (1.335, .116), (1.235, .121), (1.140, .119), (1.112, .104))]
    back = [[Vector((x * t, behind(x * t, z), z)) for t in shares] for z, x in ((1.455, .070), (1.428, .094), (1.375, .122), (1.250, .126), (1.140, .123), (1.112, .106))]
    cloth.plate("front", front, CHEST, PLATE, lambda at: Vector((0, .02, at.z)), lip=.032)
    cloth.plate("back", back, CHEST, PLATE, lambda at: Vector((0, -.02, at.z)), lip=.030)

    def pouch(title, near, far, low, high, out, side=ahead):
        """A pouch on a plate, from one x to another."""
        way = 1 if side is ahead else -1
        rows = [[Vector((x, side(x, z) + way * by, z)) for x in (near, (near + far) / 2, far)] for z, by in ((high, out * .72), (high - .012, out), ((low + high) / 2, out * 1.06), (low + .008, out), (low, out * .8))]
        cloth.plate(title, rows, CHEST, POUCH, lambda at: Vector((at.x * .9, 0, at.z)), lip=out + .004)

    pouch("middle", 0, .0335, 1.122, 1.250, .027)
    pouch("outer", .0405, .1060, 1.126, 1.250, .025)
    pouch("admin", 0, .066, 1.286, 1.346, .013)
    pouch("pack", 0, .078, 1.165, 1.330, .024, behind)
    used = {n for f in cloth.polygons for n in f}
    for kept in (cloth.points, cloth.weights, cloth.sway):
        for n in set(kept) - used:
            del kept[n]
    cloth.mirror()
    hull, seams, rims = cloth.edges[PLATE], cloth.edges[POUCH], edges[STRAP]

    def paint(p, n, stuff):
        side, forward, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        column, deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (side, forward, z))
        q, front = np.stack([side, forward, z], 1), forward > 0
        round_ = np.where(np.abs(n[:, 0]) > .7, deep, column)
        shade = np.where(n[:, 2] > .5, 1, np.where(n[:, 2] < -.35, -1, 0))

        def webbing(tone, low, high):
            """Rows of webbing, sewn down every few centimetres."""
            on = (z > low) & (z < high)
            band = np.mod(row - int(low * DENSITY), 5)
            tone = np.where(on & (band < 3), 7 + (band == 2) + np.minimum(shade, 0), tone)
            return np.where(on & (band < 3) & (np.mod(round_, 5) == 0), 6, tone)

        worn = lambda tone, far: np.where(grime(p, far, .035) & (tone > 0) & (tone < 6), tone - 1, tone)
        # The plates: webbing, a soft patch for a badge on the chest, and a dark bound edge.
        plate = webbing(3 + shade, 1.120, 1.285)
        plate = np.where(~front, webbing(plate, 1.335, 1.405), plate)
        plate = np.where(front & (z > 1.352) & (z < 1.386) & (side < .052), np.where((z > 1.356) & (z < 1.382) & (side < .047), 6 + (np.mod(column + row, 2)), 1), plate)
        far = plate_edge(q, hull)
        plate = np.where(far < .0065, 1, plate)
        plate = worn(plate, far)
        plate = np.where(~front & (z > 1.420) & (side < .026), np.where((z < 1.432) | (side > .020), 1, 7), plate)  # A handle to drag him by.
        # The pouches: a flap with a pull tab, and a seam down the sides.
        far = plate_edge(q, seams)
        sack = 3 + shade
        low = front & (z < 1.26)
        sack = np.where(low & (z > 1.205), 4 + np.minimum(shade, 0), sack)
        sack = np.where(low & (np.abs(z - 1.2025) < .0042), 1, sack)
        middle = np.where(side < .037, 0, .0732)
        sack = np.where(low & (np.abs(side - middle) < .0085) & (z > 1.190) & (z < 1.226), np.where(z < 1.198, 10, 7), sack)
        sack = np.where(low & (np.abs(z - 1.155) < .0042), 2, sack)
        small = front & (z > 1.26)
        sack = np.where(small & (np.abs(z - 1.330) < .0042), np.where(np.mod(column, 2) == 0, 10, 9), sack)  # A zip.
        sack = np.where(~front & (np.abs(z - 1.300) < .0042), np.where(np.mod(column, 2) == 0, 10, 9), sack)
        sack = np.where(~front, webbing(sack, 1.185, 1.262), sack)
        sack = np.where(far < .0048, 2, sack)
        sack = worn(sack, far)
        # The straps: padded over the shoulder, with a buckle in front. The band: webbing again.
        strap = 3 + shade - (np.mod(deep, 5) == 0)
        strap = np.where(front & (z > 1.395) & (z < 1.424), np.where(np.abs(z - 1.4095) < .006, 11, 9), strap)
        strap = np.where(z < 1.27, webbing(3 + shade, 1.140, 1.250), strap)
        strap = np.where(plate_edge(q, rims) < .0050, 1, strap)
        result = dye(CARRIER, np.select([stuff == PLATE, stuff == POUCH], [plate, sack], strap))
        return np.where((stuff == SHIRT)[:, None], -1, result)  # Painted below, because it needs the soft normals.

    points, polygons, painted, *rest = cloth.result(paint)

    def dressed(p, n, soft, second):
        result = painted(p, n, soft, second)
        return np.where(result < 0, shirt_paint(p, n, soft, second), result)

    return points, polygons, dressed, *rest


def tactical_helmet():
    """A soldier's helmet, cut high over the ears, with rails at the sides and night vision goggles flipped up over the forehead. As roomy as the bucket."""
    cloth = Cloth()
    LINING, SHELL, RAIL, GEAR, TUBE, LENS = range(6)
    HEAD, MIDDLE, WIDEST = {"head": 1}, .010, 1.760
    core = lambda at: Vector((0, MIDDLE, min(at.z, 1.754)))
    around = lambda at: Vector((0, MIDDLE, at.z))
    turns = (0, 20, 40, 56, 70, 90, 108, 122, 140, 160, 180)
    edge = lambda turn: np.interp(turn, (0, 40, 56, 70, 108, 122, 140, 180), (1.714, 1.712, 1.714, 1.732, 1.730, 1.684, 1.660, 1.654))

    def spot(turn, z, out=0.0):
        wide = float(np.interp(z, (1.650, 1.674, 1.714, WIDEST, 1.792, 1.820, 1.844, 1.862, 1.872), (.131, .133, .1350, .1355, .1280, .1105, .0815, .0470, .0180))) + out
        a = math.radians(turn)
        return Vector((0 if turn in (0, 180) else math.sin(a) * wide, MIDDLE + math.cos(a) * wide * 1.09, z))

    rows = [[spot(turn, edge(turn) + up, out) for turn in turns] for up, out in ((0, .002), (.004, .004), (.011, .004), (.014, .001))]
    rows += [[spot(turn, z) for turn in turns] for z in (WIDEST, 1.792, 1.820, 1.844, 1.862, 1.872)]
    cloth.plate("shell", rows, HEAD, SHELL, core, lining=LINING, rims=(0,), thick=.007)
    cloth.add("top", (0, MIDDLE, 1.874), HEAD)
    for c in range(len(turns) - 1):
        cloth.face(f"shell{len(rows) - 1}_{c} shell{len(rows) - 1}_{c + 1} top", SHELL, (0, MIDDLE, 1.674))
    cloth.plate("rail", [[spot(turn, z + .010 * (turn - 90) / -40, out) for turn in (54, 64, 78, 92, 106, 120)] for z, out in ((1.746, .002), (1.749, .010), (1.765, .010), (1.768, .002))], HEAD, RAIL, around, lip=.008)
    cloth.plate("battery", [[spot(turn, z, out) for turn in (158, 168, 180)] for z, out in ((1.694, .003), (1.698, .017), (1.746, .017), (1.752, .003))], HEAD, GEAR, around, lip=.014)
    cloth.plate("shroud", [[spot(turn, z, out) for turn in (0, 6, 12)] for z, out in ((1.748, .002), (1.752, .010), (1.800, .012), (1.806, .002))], HEAD, GEAR, around, lip=.010)

    # The goggles: an arm from the shroud, a bridge, and two tubes that point up and ahead.
    ALONG = Vector((0, .80, .60)).normalized()
    UP = Vector((0, -ALONG.z, ALONG.y))
    start, apart = Vector((0, .103, 1.851)), .0325

    def block(title, centre, wide, along, up, stuff, near=0.0):
        """A box, from x = near to x = wide, given as half sizes along and up."""
        for i, x in enumerate((near, wide)):
            for j, a in enumerate((-along, along)):
                for k, u in enumerate((-up, up)):
                    cloth.add(f"{title}{i}{j}{k}", Vector((x, 0, 0)) + centre + ALONG * a + UP * u, HEAD)
        middle = centre + Vector(((near + wide) / 2, 0, 0))
        for line in ("100 110 111 101", "000 010 110 100", "001 011 111 101", "000 001 101 100", "010 011 111 110") + (("000 010 011 001",) if near else ()):
            cloth.face([title + n for n in line.split()], stuff, middle)

    block("bridge", start + ALONG * .030 + UP * .004, apart, .013, .009, GEAR)
    foot, head = spot(0, 1.790, .010), start + ALONG * .030
    for i, (at, by) in enumerate(((foot, .007), (foot.lerp(head, .55) + Vector((0, .012, 0)), .007), (head, .007))):
        for j, x in enumerate((0, .011)):
            for k, y in enumerate((-by, by)):
                cloth.add(f"arm{i}{j}{k}", at + Vector((x, y, -y * .6)), HEAD)
    for i in range(2):
        middle = sum((cloth.points[f"arm{r}{j}{k}"] for r in (i, i + 1) for j in (0, 1) for k in (0, 1)), Vector()) / 8
        for a, b in (("10", "11"), ("00", "10"), ("01", "11")):
            cloth.face(f"arm{i}{a} arm{i}{b} arm{i + 1}{b} arm{i + 1}{a}", GEAR, middle)
    count = 10
    rings = ((-.002, .0150, TUBE), (0, .0205, TUBE), (.020, .0205, TUBE), (.023, .0175, TUBE), (.044, .0185, TUBE), (.048, .0240, TUBE), (.078, .0250, TUBE), (.079, .0205, LENS), (.072, .0195, LENS))
    for r, (t, wide, _) in enumerate(rings):
        for c in range(count):
            a = math.tau * (c + .5) / count
            cloth.add(f"tube{r}_{c}", start + ALONG * t + Vector((apart + math.cos(a) * wide, 0, 0)) + UP * math.sin(a) * wide, HEAD)
    for r in range(len(rings) - 1):
        for c in range(count):
            d = (c + 1) % count
            inwards, stepped = r == len(rings) - 2, r == len(rings) - 3
            middle = start + Vector((apart, 0, 0)) + ALONG * (rings[r][0] + rings[r + 1][0]) / 2
            if abs(rings[r + 1][1] - rings[r][1]) > .002:  # A step faces along the tube.
                middle += ALONG * (.05 if rings[r + 1][1] > rings[r][1] else -.05)
            cloth.face(f"tube{r}_{c} tube{r}_{d} tube{r + 1}_{d} tube{r + 1}_{c}", TUBE, middle, inwards)
    cloth.face([f"tube0_{c}" for c in range(count)], TUBE, start + Vector((apart, 0, 0)) + ALONG * .05)
    cloth.face([f"tube{len(rings) - 1}_{c}" for c in range(count)], LENS, start + Vector((apart, 0, 0)))
    cloth.mirror()

    def paint(p, n, stuff):
        side, ahead, z = np.abs(p[:, 0]), p[:, 1] - MIDDLE, p[:, 2]
        deep, row = (np.floor(v * DENSITY + .5).astype(int) for v in (p[:, 1], z))
        turn = np.degrees(np.arctan2(side, ahead / 1.09))
        above = z - np.array([edge(t) for t in turn])
        tone = 3 + (n[:, 2] > .62).astype(int) - (n[:, 2] < .05)
        # Soft patches on the crown and behind the rails, to stick things on.
        up = n[:, 2] > .42
        patch = lambda x, y, wide, long: np.maximum(np.abs(side - x) - wide, np.abs(ahead - y) - long)
        for spec in ((0, -.020, .024, .052), (.070, -.010, .016, .036)):
            far = patch(*spec)
            tone = np.where(up & (far < 0), 7 + np.mod(deep + np.floor(side * DENSITY + .5).astype(int), 2), tone)
            tone = np.where(up & (far < .0035) & (far > -.0035), 1, tone)
        for t, level in ((30, 1.752), (134, 1.742)):  # Screws.
            tone = np.where(np.hypot((turn - t) * .0024, z - level) < .0062, 10, tone)
        tone = np.where(grime(p, above - .010, .050) & (tone > 0) & (tone < 6), tone - 1, tone)
        tone = np.where(above < .011, 9, tone)
        rail = 10 + (n[:, 2] > .5) - ((np.mod(np.floor(turn / 5), 2) == 0) & (np.abs(n[:, 2]) < .5))
        gear = 10 + (n[:, 2] > .5) - (n[:, 2] < -.3)
        gear = np.where((ahead < 0) & (np.abs(z - 1.722) < .004), 9, gear)
        q = np.stack([side, p[:, 1], z], 1) - np.array(start)
        t, off = q @ np.array(ALONG), np.hypot(side - apart, q @ np.array(UP))
        tube = 10 + (n[:, 2] > .6) - (n[:, 2] < -.2)
        tube = np.where((t > .052) & (t < .072) & (np.mod(np.floor(t * DENSITY * 1.01), 2) == 0), 9, tube)  # Ribs to grip.
        glint = np.hypot(side - apart + .006, q @ np.array(UP) - .007) < .0062
        lens = np.where(glint, 15, np.where(off < .010, 14, 13))
        return dye(TACTICAL, np.select([stuff == LINING, stuff == RAIL, stuff == GEAR, stuff == TUBE, stuff == LENS], [9 + (n[:, 2] < -.5), rail, gear, tube, lens], tone))

    points, polygons, painted, second, *_ = cloth.result(paint)
    return points, polygons, painted, second, None, None, None, None, False


if __name__ == "__main__":
    for name in sys.argv[1:] or ["shaved", "buzz_cut", "linen_pants", "linen_shirt", "band_tee", "bucket", "pot", "monk_cut", "shaggy_hair", "kettle_helm", "sallet", "close_helm", "bunny_ears", "rooster_hat", "sir_square_box", "pig_onesie", "patchwork_pig", "patchwork_horse", "patchwork_rat", "wolf_cut", "cargo_pants", "compression_shirt", "chainmail", "ragged_tunic", "ragged_trousers", "kilt", "gambeson", "gambeson_breeches", "scout_vest", "scout_trousers", "roadworn_tunic", "roadworn_trousers", "emberguard_mantle", "emberguard_breeches", "baggy_jeans", "knight_surcoat", "knight_greaves", "short_beard", "van_dyke", "long_beard", "warrior_cut", "suave_cut", "stubble", "bandana", "rider_helmet", "rider_jacket", "rider_pants", "bomber_jacket", "oversized_hoodie", "band_hoodie", "skate_helmet", "hockey_jersey", "hockey_pants", "hockey_helmet", "hi_vis_vest", "hard_hat", "traffic_cone", "dunce_cap", "knit_hat", "bascinet", "northern_furs", "northern_boots", "greenwood_tunic", "greenwood_trousers", "hot_dog", "snow_jacket", "snow_pants", "snow_trunks", "snow_ushanka", "colbys_polo", "ivory_keep_polo", "khakis", "colbys_visor", "ivory_keep_visor", "custard_cone", "knight_onesie", "jumpmaster_blindfold", "jumpmaster_wraps", "jumpmaster_pants", "tuxedo_jacket", "tuxedo_trousers", "ballistic_vest", "tactical_helmet"]:
        build(name, *globals()[name]())
