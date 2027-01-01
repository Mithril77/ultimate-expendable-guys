"""Every sound effect but hurt_male, hurt_female and princess_hey, _help, _hurt, _thanks and _whine, which are clips the owner supplied, made by code. The instruments follow
StreetWizard HexBrawl's make_sounds.py, plus wood, stone and metal ones.

    python3 tools/build_sounds.py [name ...]     (needs numpy, scipy and ffmpeg)

Writes content/sounds/<name>.ogg, or <name>_1.ogg, <name>_2.ogg... for variants, which Sfx
picks from at random. A name ending in _loop repeats. Each sound has its own random seed, so
changing one leaves the rest alone. `level` is how loud it is next to the others, 0 to 1.
"""
import os, subprocess, sys, zlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "sounds")
SOUNDS = {}
rg = np.random.default_rng(0)


def sound(name, level=0.6, count=1):
    """Registers a function that makes one sound. It gets the variant's number, from 0."""
    def add(make):
        SOUNDS[name] = (make, level, count)
        return make
    return add


# ---- instruments
def tt(d): return np.arange(int(SR * d)) / SR
def noise(d): return rg.normal(size=int(SR * d))
def near(x, by=0.06): return x * rg.uniform(1 - by, 1 + by)
def pitch(note): return 440 * 2 ** ((note - 69) / 12)

def filt(x, f, kind, order=2):
    return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output="sos"), x)

def burst(d, low, high, fall):
    """A puff of noise between two pitches."""
    return filt(noise(d), [low, high], "band") * np.exp(-tt(d) * fall)

def modes(d, parts):
    """Something solid ringing: (pitch, loudness, how fast it dies)."""
    t = tt(d)
    return sum(a * np.sin(2 * np.pi * near(f, 0.03) * t + rg.random() * 0.6) * np.exp(-t * k) for f, a, k in parts)

def thump(d=0.3, low=55, drop=60, fall=14):
    """A soft, deep blow whose pitch falls."""
    t = tt(d)
    return np.tanh(1.8 * np.sin(2 * np.pi * (low * t + drop * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * fall))

def boom(d=1.4):
    t = tt(d)
    return np.tanh(6 * filt(noise(d), 420, "low", 3) * np.exp(-t * 3.2)) + 0.3 * burst(d, 1500, 7000, 14)

def whoosh(d, low, high, peak=0.55):
    """Air rushing by, brightest at `peak`, a share of its length."""
    t = tt(d) / d
    shape = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)
    dull = filt(noise(d), [low, (low + high) / 2.5], "band")
    bright = filt(noise(d), [(low + high) / 3, high], "band")
    return dull * shape + bright * shape ** 3

def bell(f, d=2.0):
    return modes(d, [(f, 0.5, 2.2), (f * 2.0, 0.25, 3.4), (f * 2.76, 0.2, 4.5), (f * 5.4, 0.1, 8)])

def pluck(f, d=1.2):
    """A lute string."""
    n = int(SR / f)
    b = filt(rg.uniform(-1, 1, n), 3500, "low", 1)
    out = np.empty(int(SR * d))
    for i in range(0, len(out), n):
        out[i:i + n] = b[:len(out[i:i + n])]
        b = 0.5 * (b + np.roll(b, 1)) * 0.995
    return out * np.exp(-tt(d) * 1.8)

def horn(f, d, attack=0.05):
    """A battered war horn: brighter the louder it is, with a scoop up to the note."""
    t = tt(d)
    e = np.minimum(1, t / attack) * np.minimum(1, (d - t) / 0.12)
    phase = 2 * np.pi * np.cumsum(f * (1 - 0.06 * np.exp(-t * 22)) * (1 + 0.004 * np.sin(2 * np.pi * 5 * t))) / SR
    x = sum(np.sin(phase * n) / n * e ** (0.6 + n * 0.35) for n in range(1, 11))
    return np.tanh(1.5 * x) * 0.6 + 0.03 * filt(noise(d), [400, 3000], "band") * e

def snare(d=0.25):
    return np.tanh(1.5 * (0.7 * burst(d, 900, 8000, 16) + 0.6 * modes(d, [(185, 1, 22)])))

WOOD = [(1, 1, 26), (2.31, 0.6, 38), (3.9, 0.35, 55), (6.2, 0.2, 80)]
STONE = [(1, 0.6, 45), (1.7, 0.6, 60), (2.9, 0.4, 85), (5.1, 0.3, 120)]
METAL = [(1, 0.6, 7), (1.58, 0.5, 9), (2.24, 0.45, 11), (2.92, 0.35, 13), (4.16, 0.25, 18), (5.43, 0.15, 24)]

def knock(material, f, d=0.4, hard=1.0):
    """Something striking wood, stone or metal. `hard` is how much of a click it has."""
    if material == "wood":
        return np.tanh(1.5 * modes(d, [(f * r, a, k) for r, a, k in WOOD])) + 0.6 * hard * burst(d, 500, 3500, 90)
    if material == "stone":
        return modes(d, [(f * 2 * r, a, k) for r, a, k in STONE]) + 1.6 * hard * burst(d, 1200, 7000, 65) + 1.5 * burst(d, 250, 1100, 35)
    return 0.6 * modes(d, [(f * 2.2 * r, a, k) for r, a, k in METAL]) + 0.6 * hard * burst(d, 2000, 9000, 110) + 0.3 * modes(d, [(f * 0.6, 1, 25)])

def crumbs(x, material, start, end, count, low, high, loud):
    """Scatters small knocks, thinning out towards the end."""
    for _ in range(count):
        at = start + (end - start) * rg.random() ** 1.7
        x.put(knock(material, rg.uniform(low, high), 0.25), at, loud * rg.uniform(0.3, 1) * (1.15 - (at - start) / (end - start)))
    return x

def cloth(d=0.2):
    t = tt(d)
    return filt(noise(d), [700, 5000], "band") * np.sin(np.pi * t / d) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * near(28) * t))

def grunt(f, d, fall=0.35):
    """A wordless "oof": a buzzing throat through two vowel peaks."""
    t = tt(d)
    buzz = 2 * ((np.cumsum(f * (1 - fall * t / d) * (1 + 0.02 * filt(noise(d), 30, "low", 1))) / SR) % 1) - 1
    e = np.minimum(1, t / 0.02) * (1 - t / d) ** 1.3
    return (filt(buzz, [380, 720], "band") + 0.5 * filt(buzz, [850, 1300], "band") + 0.1 * filt(noise(d), [600, 3000], "band")) * e

def looped(d, shape):
    """Noise that repeats without a seam. `shape` gives the loudness of each pitch."""
    n = int(SR * d)
    f = np.fft.rfftfreq(n, 1 / SR)
    spectrum = shape(np.maximum(f, 1)) * np.exp(2j * np.pi * rg.random(len(f)))
    x = np.fft.irfft(spectrum, n)
    return x / x.std()

def peak(f, middle, width):
    return np.exp(-(np.log2(f / middle) / width) ** 2)


class Mix:
    def __init__(self, d):
        self.dry = np.zeros(int(SR * d))
        self.wet = np.zeros(int(SR * d))

    def put(self, x, at=0.0, loud=1.0, echo=0.0):
        i = int(at * SR)
        n = min(len(x), len(self.dry) - i)
        if n > 0:
            self.dry[i:i + n] += x[:n] * loud
            self.wet[i:i + n] += x[:n] * loud * echo
        return self

    def done(self, room=0.8, drive=1.1):
        x = self.dry.copy()
        if self.wet.any():
            n = int(SR * room)
            tail = np.random.default_rng(9).normal(size=n) * np.exp(-np.arange(n) / SR * 6.2 / room)
            x += filt(fftconvolve(self.wet, tail / np.sqrt((tail ** 2).sum()))[:len(x)], [180, 6000], "band") * 0.9
        return np.tanh(x / np.percentile(abs(x), 99.9) * drive)


# ---- moving about
for m, low in (("wood", 150), ("stone", 210), ("metal", 170)):
    @sound(f"step_{m}", 0.3, 4)
    def _(i, m=m, low=low):
        return Mix(0.3).put(thump(0.12, 85, 60, 45), 0, 0.35).put(knock(m, near(low, 0.12), 0.25, 0.5), 0.004, 0.8).put(burst(0.1, 900, 4000, 50), 0.02, 0.45).done()

    @sound(f"land_{m}", 0.55, 2)
    def _(i, m=m, low=low):
        return Mix(0.6).put(thump(0.3, 60, 90, 18), 0, 0.7).put(knock(m, near(low * 0.8), 0.4), 0.003, 1, 0.1).put(knock(m, near(low), 0.3), 0.05, 0.5).put(cloth(0.18), 0.03, 0.15).done(0.4)

# Testing Blocks are too thick to ring, so these replace the metal ones with a dull tap.
@sound("step_metal", 0.13, 4)
def _(i): return Mix(0.2).put(thump(0.1, near(85), 50, 50), 0, 0.8).put(burst(0.08, 250, 1400, 70), 0, 1).put(burst(0.07, 900, 2600, 60), 0.02, 0.3).done()

@sound("land_metal", 0.35, 2)
def _(i): return Mix(0.4).put(thump(0.25, 60, 80, 20)).put(burst(0.15, 200, 1400, 40), 0, 1.1).put(cloth(0.18), 0.03, 0.15).done()

@sound("step_grass", 0.16, 4)
def _(i): return Mix(0.25).put(thump(0.1, near(75), 40, 50), 0, 0.5).put(burst(0.14, 1200, 6000, 32), 0, 0.8).put(burst(0.1, 2000, 7500, 45), 0.05, 0.5).done()

@sound("land_grass", 0.4, 2)
def _(i): return Mix(0.45).put(thump(0.28, 55, 80, 18)).put(burst(0.25, 900, 5000, 18), 0, 0.7).put(cloth(0.18), 0.03, 0.15).done()

@sound("jump", 0.32, 2)
def _(i): return Mix(0.35).put(whoosh(0.24, 350, 2600, 0.3), 0, 1).put(cloth(0.12), 0, 0.3).put(thump(0.1, 80, 30, 45), 0, 0.5).done()

@sound("mantle", 0.45, 2)
def _(i): return Mix(0.5).put(knock("wood", near(230), 0.15, 0.4), 0, 0.35).put(cloth(0.24), 0.03, 0.6).put(grunt(near(135), 0.16, 0.1), 0.05, 0.9).put(thump(0.12, 70, 40, 40), 0.24, 0.6).done()

@sound("slide_loop", 0.4)
def _(i):
    x = looped(1.5, lambda f: peak(f, 900, 1.3) + 0.5 * peak(f, 3200, 0.8) + 0.8 * peak(f, 180, 0.7))
    return x * (1 + 0.25 * looped(1.5, lambda f: (f < 40) * (f > 3)))

@sound("skate_loop", 0.34)
def _(i):
    """Wooden wheels with iron rims rumbling over the ground, with a rattle from the axles."""
    x = looped(2.0, lambda f: peak(f, 150, 0.8) + 0.55 * peak(f, 620, 0.7) + 0.3 * peak(f, 2300, 0.6))
    x = x * (1 + 0.35 * looped(2.0, lambda f: (f < 28) * (f > 8)))
    for k in range(24):
        at, pop = int((k + rg.uniform(-.2, .2)) * len(x) / 24), modes(0.05, [(near(410), 0.5, 90), (near(1240), 0.3, 130)]) * rg.uniform(0.3, 1.1)
        x[(at + np.arange(len(pop))) % len(x)] += pop
    return x

@sound("skate_grind_loop", 0.36)
def _(i):
    """Iron axles scraping along an edge."""
    x = looped(1.6, lambda f: peak(f, 1500, 0.5) + 0.7 * peak(f, 3400, 0.45) + 0.5 * peak(f, 420, 0.7))
    return x * (1 + 0.45 * looped(1.6, lambda f: (f < 45) * (f > 9)))

@sound("skate_pop", 0.5, 2)
def _(i): return Mix(0.35).put(knock("wood", near(330), 0.16), 0, 1).put(burst(0.06, 900, 5000, 80), 0, 0.5).put(thump(0.12, 80, 60, 40), 0, 0.5).done()

@sound("skate_land", 0.5, 2)
def _(i): return Mix(0.4).put(knock("wood", near(240), 0.18), 0, 1).put(burst(0.05, 700, 3800, 90), 0, 0.5).put(knock("wood", near(300), 0.14), 0.035, 0.6).put(thump(0.14, 75, 50, 35), 0, 0.7).done()

@sound("skate_skid_loop", 0.34)
def _(i):
    """Wheels dragged sideways."""
    x = looped(1.2, lambda f: peak(f, 900, 0.35) + 0.5 * peak(f, 2100, 0.4) + 0.4 * peak(f, 300, 0.7))
    return x * (1 + 0.5 * looped(1.2, lambda f: (f < 60) * (f > 14)))

@sound("ghost", 0.45)
def _(i):
    t = tt(1.1)
    wail = np.sin(2 * np.pi * np.cumsum(420 + 260 * t + 14 * np.sin(2 * np.pi * 6 * t)) / SR) * np.sin(np.pi * t / 1.1) ** 2
    return Mix(1.8).put(wail, 0, 0.35, 0.8).put(whoosh(1.0, 400, 3500, 0.4), 0, 0.6, 0.4).done(1.4)

@sound("ghost_fly_loop", 0.3)
def _(i):
    x = looped(3.0, lambda f: peak(f, 520, 0.35) + 0.35 * peak(f, 1250, 0.3))
    return x * (1 + 0.3 * np.sin(2 * np.pi * tt(3.0)))


# ---- fighting: each attack through the air, then landing on someone
@sound("punch", 0.3, 2)
def _(i): return Mix(0.3).put(whoosh(0.2, 500, 3500), 0, 1).put(cloth(0.1), 0.02, 0.2).done()

@sound("shove", 0.4)
def _(i): return Mix(0.45).put(whoosh(0.3, 250, 2000), 0, 1).put(cloth(0.2), 0.04, 0.35).put(grunt(125, 0.18, 0.1), 0.06, 0.5).done()

@sound("swing", 0.42, 2)
def _(i): return Mix(0.4).put(whoosh(near(0.3), 380, 4200), 0, 1).done()

@sound("heavy_swing", 0.6)
def _(i): return Mix(0.6).put(whoosh(0.4, 160, 2600, 0.5), 0, 1).put(whoosh(0.3, 900, 5500), 0.06, 0.5).put(grunt(115, 0.22, 0.2), 0.02, 0.5).done()

@sound("throw", 0.4)
def _(i): return Mix(0.45).put(whoosh(0.22, 450, 3600), 0, 1).put(whoosh(0.2, 700, 3000), 0.14, 0.4).put(cloth(0.12), 0, 0.3).done()

@sound("throw_soft", 0.35)
def _(i): return Mix(0.4).put(whoosh(0.2, 450, 3000), 0, 0.7).put(cloth(0.3), 0.03, 0.8).done()

@sound("throw_soft_hit", 0.5, 2)
def _(i): return Mix(0.4).put(burst(0.12, 700, 5000, 40), 0, 1).put(cloth(0.2), 0.02, 0.6).put(grunt(near(145), 0.14), 0.03, 0.4).done()

@sound("punch_hit", 0.6, 3)
def _(i): return Mix(0.4).put(thump(0.22, near(90), 120, 26), 0, 0.8).put(burst(0.12, 700, 4500, 45), 0, 1.6).done()

@sound("shove_hit", 0.55, 2)
def _(i): return Mix(0.5).put(thump(0.3, 60, 50, 18)).put(cloth(0.2), 0, 0.5).put(grunt(near(125, 0.1), 0.24), 0.03, 0.7).done()

@sound("swing_hit", 0.75, 3)
def _(i): return Mix(0.6).put(thump(0.28, 65, 100, 18), 0, 0.7).put(knock("wood", near(310, 0.1), 0.3), 0, 1.2, 0.15).put(burst(0.12, 900, 5000, 45), 0, 0.6).done(0.5)

@sound("heavy_swing_hit", 0.95, 2)
def _(i): return Mix(1.2).put(thump(0.6, 42, 130, 8), 0, 1, 0.2).put(knock("wood", near(240), 0.4), 0, 0.8, 0.3).put(boom(0.6), 0, 0.45, 0.2).done(0.9, 1.3)

@sound("throw_hit", 0.6, 2)
def _(i): return Mix(0.6).put(knock("wood", near(420), 0.3), 0, 0.8, 0.15).put(thump(0.15, 80, 70, 30), 0, 0.7).put(grunt(near(145), 0.16), 0.03, 0.4).done(0.5)

@sound("hit_marker", 0.5)
def _(i):
    """A short dry tick, only for whoever landed the hit."""
    return Mix(0.16).put(burst(0.05, 2200, 7000, 90), 0, 1).put(knock("wood", 1150, 0.07), 0, 0.9).put(knock("wood", 1700, 0.05), 0.03, 0.5).done()

@sound("knockout", 0.7)
def _(i):
    """A clonk, then birds round the head."""
    x = Mix(1.7).put(knock("wood", 520, 0.3), 0, 0.8, 0.3).put(bell(pitch(67), 1.0), 0.01, 0.6, 0.4)
    for k in range(6):
        t = tt(0.09)
        chirp = np.sin(2 * np.pi * np.cumsum(2300 + 1500 * np.sin(np.pi * t / 0.09)) / SR) * np.sin(np.pi * t / 0.09)
        x.put(chirp, 0.32 + k * 0.15 + 0.03 * (k % 2), 0.28 - 0.03 * k, 0.4)
    return x.done(0.9)

@sound("get_up", 0.4)
def _(i): return Mix(0.6).put(cloth(0.35), 0, 0.6).put(grunt(120, 0.3, -0.25), 0.08, 1).done()

@sound("death", 0.8, 2)
def _(i): return Mix(1.6).put(thump(0.7, 38, 110, 6), 0, 0.8, 0.2).put(pluck(pitch(38), 1.2), 0.02, 0.9, 0.5).put(pluck(pitch(39), 1.2), 0.02, 0.6, 0.5).done(1.2)

@sound("fall_death", 0.75)
def _(i):
    """Shrinking away into the clouds, then a puff."""
    t = tt(0.9)
    whistle = np.sin(2 * np.pi * np.cumsum(1500 * np.exp(-t * 1.6)) / SR) * np.minimum(1, t / 0.03) * (1 - t / 0.9) ** 0.7
    return Mix(1.8).put(whistle, 0, 0.45, 0.4).put(boom(0.6), 0.86, 0.6, 0.4).put(whoosh(0.7, 200, 1800, 0.2), 0.84, 0.8, 0.3).done(1.2)

@sound("spike", 0.85)
def _(i): return Mix(0.8).put(knock("wood", 380, 0.2), 0, 0.5).put(burst(0.2, 1500, 8000, 28), 0, 0.8).put(burst(0.35, 250, 1500, 14), 0.03, 0.8).put(thump(0.3, 55, 90, 16), 0.01, 0.8).done(0.5, 1.3)

@sound("body_fall", 0.5, 3)
def _(i): return Mix(0.6).put(thump(0.3, near(48), 50, 16)).put(burst(0.2, 150, 900, 25), 0, 0.6).put(thump(0.2, near(60), 40, 22), rg.uniform(0.07, 0.12), 0.5).put(cloth(0.2), 0.03, 0.2).done()

def squeal(d, low, high):
    """A shrill, rasping throat that shoots up and sinks again."""
    t = tt(d)
    f = low + (high - low) * np.sin(np.pi * np.minimum(1, t / d * 1.25)) ** 0.7
    buzz = 2 * ((np.cumsum(f * (1 + 0.05 * np.sin(2 * np.pi * near(34) * t))) / SR) % 1) - 1
    return (filt(buzz, [900, 2200], "band") + 0.6 * filt(buzz, [2600, 4200], "band") + 0.15 * filt(noise(d), [1500, 5000], "band")) * np.minimum(1, t / 0.03) * (1 - t / d) ** 0.7

@sound("pig_oink", 0.35, 3)
def _(i):
    x = Mix(0.8)
    for at, d, f in (((0, 0.16, 115), (0.2, 0.22, 95)), ((0, 0.26, 105),), ((0, 0.12, 125), (0.15, 0.12, 120), (0.31, 0.24, 98)))[i]:
        snort = filt(noise(d), [500, 2200], "band") * (np.sin(2 * np.pi * 42 * tt(d)) > 0) * np.sin(np.pi * tt(d) / d)
        x.put(grunt(f, d, -0.2), at, 1).put(snort, at, 0.35)
    return x.done()

@sound("pig_squeal", 0.55, 2)
def _(i): return Mix(1.0).put(squeal([0.55, 0.4][i], [480, 560][i], [1050, 1250][i]), 0, 1, 0.2).done(0.5)

@sound("rat_squeak", 0.3, 3)
def _(i):
    x = Mix(0.5)
    for at, d in (((0, 0.07), (0.1, 0.09)), ((0, 0.12),), ((0, 0.05), (0.08, 0.05), (0.16, 0.08)))[i]:
        x.put(squeal(d, near(2100), near(3300)), at, 1)
    return x.done()

@sound("rat_hurt", 0.45, 2)
def _(i): return Mix(0.5).put(squeal(near(0.28), near(1900), near(3800))).done()

@sound("rat_out", 0.45, 2)
def _(i): # A yelp that trails off.
    x = Mix(0.8).put(squeal(0.14, near(2300), near(3600)), 0, 1)
    for k in range(3):
        x.put(squeal(0.1, near(1500 - 250 * k), near(1900 - 300 * k)), 0.17 + 0.12 * k, 0.5 - 0.13 * k)
    return x.done()

@sound("rat_death", 0.55, 2)
def _(i):
    d = near(0.6)
    t = tt(d)
    f = 3900 * np.exp(-t * 2.4) * (1 + 0.06 * np.sin(2 * np.pi * 28 * t))
    buzz = 2 * ((np.cumsum(f) / SR) % 1) - 1
    cry = (filt(buzz, [900, 2600], "band") + 0.7 * filt(buzz, [2600, 6000], "band")) * np.minimum(1, t / 0.01) * (1 - t / d)
    return Mix(0.9).put(cry, 0, 1).put(burst(0.08, 1200, 5000, 50), 0, 0.5).done()

@sound("rat_bite_hit", 0.55, 2)
def _(i): return Mix(0.4).put(burst(0.06, 1800, 7000, 60), 0, 1).put(burst(0.12, 500, 2600, 35), 0.02, 0.8).put(thump(0.12, near(110), 70, 30), 0.01, 0.5).put(squeal(0.1, near(1700), near(2600)), 0.05, 0.3).done()

def bones(x, start, end, count, loud=1.0):
    """Dry, hollow clacks."""
    for at in np.sort(rg.uniform(start, end, count)):
        f = rg.uniform(700, 1500)
        x.put(modes(0.12, [(f, 1, 55), (f * 2.3, 0.6, 75), (f * 3.9, 0.35, 95)]) + 0.5 * burst(0.12, 2000, 7000, 130), at, loud * rg.uniform(0.4, 1))
    return x

@sound("bones_rattle", 0.25, 3)
def _(i): return bones(Mix(0.5), 0, 0.25 + 0.08 * i, 4 + i).done()

@sound("bones_hurt", 0.5, 2)
def _(i): return bones(Mix(0.45).put(knock("wood", near(520), 0.12), 0, 0.8), 0, 0.18, 6).done()

@sound("bones_fall", 0.6, 2)
def _(i): return bones(bones(Mix(1.3).put(thump(0.15, 90, 50, 35), 0.05, 0.4), 0, 0.45, 20), 0.4, 1.05, 9, 0.5).done()

@sound("bones_rise", 0.5)
def _(i): # A whirl of them that all snap in at the end.
    x = bones(Mix(1.4).put(whoosh(1.0, 200, 2200, 0.85), 0, 0.45), 0, 0.5, 14, 0.5)
    return bones(x, 0.4, 1.0, 20, 0.9).put(knock("wood", 620, 0.15), 0.98, 0.9).done()

def groan(f, d, rasp=1.0, rise=0.5):
    """A rotten throat: a low, rattling moan that swells and sinks."""
    t = tt(d)
    along = t / d
    line = f * (1 + 0.28 * np.sin(np.pi * along ** rise) - 0.25 * along) * (1 + 0.05 * filt(noise(d), 14, "low", 1) * 6)
    phase = np.cumsum(line) / SR
    buzz = 2 * (phase % 1) - 1 + 0.6 * (2 * ((phase / 2) % 1) - 1)  # And an octave below it, cracked.
    rattle = 0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(near(23) + 8 * np.sin(2 * np.pi * 1.7 * t)) / SR))
    low, high = filt(buzz, [300, 620], "band"), filt(buzz, [780, 1250], "band")
    open_mouth = np.sin(np.pi * along) ** 1.2
    breath = filt(noise(d), [500, 2600], "band") * rattle
    return (low + high * open_mouth * 0.9 + 0.22 * rasp * breath) * np.minimum(1, t / 0.07) * np.minimum(1, (d - t) / 0.25) * (0.75 + 0.25 * rattle)

@sound("zombie_groan", 0.32, 4)
def _(i): return Mix(1.7).put(groan([82, 70, 95, 76][i], [1.3, 1.5, 0.95, 1.15][i], 1.0, [0.5, 0.8, 0.4, 1.2][i]), 0, 1, 0.12).done(0.6)

@sound("zombie_attack", 0.5, 2)
def _(i): return Mix(0.7).put(groan(near(128), 0.5, 1.8, 0.35), 0, 1).put(whoosh(0.3, 250, 2200), 0.12, 0.35).done()

@sound("zombie_hurt", 0.5, 2)
def _(i): return Mix(0.5).put(groan(near(112), 0.38, 1.4, 0.3), 0, 1).put(burst(0.1, 300, 1800, 45), 0, 0.7).done()

@sound("zombie_fall", 0.6, 2)
def _(i): return Mix(1.5).put(groan(near(98), 1.1, 1.6, 0.25), 0, 1, 0.1).put(thump(0.25, 60, 50, 20), 0.62, 0.9).put(cloth(0.2), 0.6, 0.4).done(0.6)

@sound("zombie_rise", 0.5)
def _(i): # Earth breaking open, and a long moan.
    x = crumbs(Mix(2.0).put(filt(noise(1.2), [90, 700], "band") * np.sin(np.pi * tt(1.2) / 1.2) ** 1.5, 0, 0.8), "stone", 0.05, 1.3, 16, 120, 320, 0.25)
    return x.put(groan(74, 1.5, 1.2, 0.9), 0.35, 1, 0.15).done(0.7)

@sound("pony_whinny", 0.35, 2)
def _(i):
    """Soft nasal whicker / snort while wandering."""
    d = [0.42, 0.34][i]
    t = tt(d)
    rate = len(t) / d
    f = np.linspace([340, 390][i], [210, 250][i], len(t)) + 28 * np.sin(2 * np.pi * 16 * t)
    voice = filt(np.sin(2 * np.pi * np.cumsum(f) / rate), [220, 1600], "band") * np.sin(np.pi * t / d) ** 0.7
    breath = filt(noise(d), [400, 1800], "band") * np.sin(np.pi * t / d) * 0.25
    return Mix(d + 0.1).put(voice, 0, 0.9).put(breath, 0, 0.6).done()

@sound("pony_neigh", 0.55, 2)
def _(i):
    """Bright wavering whinny when hurt or startled."""
    d = [0.65, 0.52][i]
    t = tt(d)
    rate = len(t) / d
    curve = np.interp(t / d, [0, 0.18, 0.65, 1.0], [[520, 760, 480, 240], [580, 840, 520, 280]][i])
    f = curve + 45 * np.sin(2 * np.pi * 14 * t)
    ph = 2 * np.pi * np.cumsum(f) / rate
    voice = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * np.sin(np.pi * t / d) ** 0.6
    return Mix(d + 0.15).put(filt(voice, [260, 2600], "band"), 0, 1.0, 0.15).done(0.5)

@sound("lift", 0.5)
def _(i): return Mix(0.6).put(cloth(0.3), 0, 0.7).put(grunt(110, 0.32, -0.15), 0.05, 1).put(thump(0.15, 60, 30, 30), 0.3, 0.7).done()

@sound("toss", 0.5)
def _(i): return Mix(0.5).put(grunt(140, 0.2, 0.1), 0, 0.8).put(whoosh(0.35, 250, 2200, 0.4), 0.02, 1).done()


@sound("explosion", 1.0, 2)
def _(i):
    """Big enough to match a blast 14 m across: a crack, a long deep boom and debris raining down."""
    x = Mix(4.5).put(burst(0.25, 1200, 9000, 26), 0, 1.0, 0.5).put(boom(3.2), 0, 1.1, 0.7).put(thump(2.2, near(26), 170, 2.4), 0, 1.5, 0.3)
    x.put(filt(noise(3.5), [35, 240], "band") * np.exp(-tt(3.5) * 1.5), 0.05, 1.4, 0.3)
    x.put(whoosh(1.2, 120, 1400, 0.2), 0.05, 0.6, 0.4)
    return crumbs(x, "wood", 0.5, 3.2, 26, 150, 600, 0.22).done(2.4, 1.8)

@sound("fire_jets", 0.8, 2)
def _(i):
    """A click underfoot, then a second of roaring flame that gutters out."""
    t = tt(1.4)
    roar = np.minimum(t / 0.05, 1) * np.where(t < 0.95, 1, np.exp(-(t - 0.95) * 9))
    x = Mix(1.6).put(knock("metal", near(300), 0.15), 0, 0.6).put(filt(noise(1.4), [70, 700], "band") * roar, 0.03, 1.3)
    return x.put(filt(noise(1.4), [900, 5000], "band") * roar * (0.7 + 0.3 * np.sin(2 * np.pi * near(17) * t)), 0.03, 0.5).put(whoosh(0.35, 200, 3000, 0.3), 0.02, 0.9).done()

@sound("spikes_up", 0.8, 2)
def _(i):
    """A click underfoot, then sixteen points scraping out of their holes and stopping dead."""
    x = Mix(0.8).put(knock("wood", near(210), 0.2), 0, 0.7).put(whoosh(0.12, 900, 6000), 0.01, 0.9).put(burst(0.12, 2500, 9000, 30), 0.02, 0.8)
    return x.put(knock("metal", near(330), 0.3), 0.07, 0.9).put(modes(0.6, [(near(2100), 0.5, 9), (near(3300), 0.35, 12), (near(4700), 0.2, 15)]), 0.06, 0.3).done()

@sound("bear_trap", 0.85, 2)
def _(i):
    """A spring letting go and two iron jaws clapping shut."""
    x = Mix(0.8).put(modes(0.2, [(near(620), 0.6, 20), (near(1500), 0.4, 26)]), 0, 0.5).put(whoosh(0.08, 500, 4000), 0, 0.6)
    return x.put(knock("metal", near(240), 0.4), 0.05, 1.2).put(burst(0.08, 1500, 8000, 60), 0.05, 1).put(modes(0.6, [(near(1250), 0.5, 9), (near(2700), 0.35, 12)]), 0.05, 0.35).done()

@sound("cannon_swallow", 0.7)
def _(i): return Mix(0.8).put(whoosh(0.45, 180, 3000, 0.8), 0, 1.2).put(thump(0.3, 60, 90, 14), 0.3, 0.9).put(bell(pitch(50), 0.8), 0.28, 0.25, 0.4).done()

@sound("cannon_fire", 0.95, 2)
def _(i): return Mix(1.6).put(thump(0.7, near(48), 160, 7), 0, 1.3, 0.3).put(burst(0.15, 500, 5000, 30), 0, 1.0, 0.3).put(boom(0.9), 0, 0.6, 0.3).put(bell(pitch(57), 1.2), 0.02, 0.3, 0.5).put(whoosh(0.4, 500, 4000, 0.15), 0.03, 0.7).done(0.8, 1.3)

@sound("drink", 0.7)
def _(i):
    """A cork, then three gulps."""
    x = Mix(1.0).put(burst(0.04, 600, 3500, 90), 0, 0.8).put(thump(0.06, 260, 160, 60), 0, 0.5)
    for k in range(3):
        x.put(thump(0.11, near(150), 110, 34), 0.17 + k * 0.17, 0.8).put(burst(0.07, 300, 1100, 45), 0.18 + k * 0.17, 0.5)
    return x.done()

@sound("balloon_pop", 0.8)
def _(i): return Mix(0.4).put(burst(0.05, 900, 9000, 90), 0, 1.6).put(thump(0.12, 150, 160, 40), 0, 0.6).done()

@sound("slash", 0.5, 2)
def _(i):
    """A blade through the air: thinner and brighter than the bat, with a faint ring."""
    return Mix(0.45).put(whoosh(near(0.27), 900, 7500), 0, 1).put(modes(0.35, [(2900, 0.5, 14), (4350, 0.3, 18)]), 0.1, 0.1).done()

@sound("slash_hit", 0.75, 3)
def _(i): return Mix(0.5).put(burst(0.16, 1600, 8000, 30), 0, 1.3).put(thump(0.18, near(75), 90, 26), 0, 0.7).put(modes(0.3, [(near(2300), 0.5, 16), (near(3700), 0.3, 22)]), 0, 0.2).done()

@sound("arrow", 0.5, 2)
def _(i):
    """A crossbow going off: the string's snap, a clack of its workings and the arrow leaving."""
    return Mix(0.5).put(pluck(near(105), 0.3), 0, 0.9).put(knock("wood", near(260), 0.2), 0, 0.9).put(knock("metal", near(420), 0.15), 0.03, 0.25).put(whoosh(0.22, 700, 5000, 0.25), 0.01, 0.7).done()

@sound("arrow_hit", 0.7, 2)
def _(i): return Mix(0.4).put(thump(0.2, near(85), 110, 28), 0, 0.9).put(burst(0.1, 900, 5500, 55), 0, 1.4).done()

@sound("puck_beep", 0.5)
def _(i):
    """Three quick beeps, the last one higher, just before the puck."""
    made = Mix(0.8)
    for n, f in enumerate((1250, 1250, 1700)):
        t = tt(0.11)
        made.put((np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)) * np.minimum(1, np.minimum(t, 0.11 - t) / 0.006), 0.25 * n, 0.5)
    return made.done()

@sound("puck", 0.75, 2)
def _(i):
    """A slap shot: a hard crack, the machine's thump and the puck hissing off."""
    return Mix(0.5).put(knock("wood", near(520), 0.15), 0, 1).put(thump(0.2, near(75), 130, 24), 0, 1).put(burst(0.05, 1500, 8000, 70), 0, 0.8).put(whoosh(0.28, 900, 6500, 0.2), 0.01, 0.8).done()

@sound("puck_hit", 0.8, 2)
def _(i): return Mix(0.45).put(thump(0.25, near(70), 130, 22), 0, 1.1).put(burst(0.1, 500, 4000, 50), 0, 1.2).put(knock("wood", near(380), 0.12), 0, 0.5).done()

@sound("puck_land", 0.65, 2)
def _(i):
    """Hard rubber banging into the boards."""
    return Mix(0.45).put(knock("wood", near(210), 0.25), 0, 1).put(thump(0.16, near(95), 90, 32), 0, 0.9).put(burst(0.05, 900, 4500, 80), 0, 0.5).done()

@sound("slingshot", 0.45, 2)
def _(i):
    """The band stretching, let go with a rubbery snap."""
    return Mix(0.4).put(pluck(near(190), 0.2), 0, 0.9).put(burst(0.05, 900, 5500, 80), 0, 0.9).put(whoosh(0.16, 900, 5500, 0.3), 0.01, 0.6).done()

@sound("slingshot_hit", 0.7, 2)
def _(i): return Mix(0.4).put(thump(0.14, near(120), 130, 36), 0, 0.9).put(knock("stone", near(420), 0.12), 0, 0.6).put(burst(0.07, 900, 5000, 70), 0, 0.8).done()

@sound("slingshot_land", 0.45, 2)
def _(i): return Mix(0.4).put(knock("stone", near(620), 0.12), 0, 1).put(knock("stone", near(760), 0.1), 0.09, 0.35).done()

@sound("flintlock", 0.9, 2)
def _(i):
    """A black-powder crack: flint spark, sharp blast, deep thump and lingering smoke hiss."""
    return Mix(1.1).put(knock("metal", near(1600), 0.04), 0, 0.5).put(burst(0.14, 700, 9000, 26), 0.005, 1.3, 0.25).put(thump(0.45, near(58), 180, 10), 0.005, 1.3, 0.25).put(boom(0.65), 0.01, 0.55, 0.25).put(whoosh(0.32, 600, 4800, 0.15), 0.03, 0.55).done(0.85, 1.25)

@sound("flintlock_hit", 0.85, 2)
def _(i): return Mix(0.55).put(thump(0.24, near(72), 140, 22), 0, 1.2).put(burst(0.12, 900, 6500, 45), 0, 1.2).done()

@sound("bullet_land", 0.6, 2)
def _(i): return Mix(0.45).put(knock("stone", near(900), 0.1), 0, 1.0).put(modes(0.22, [(near(2400), 0.5, 22), (near(3900), 0.3, 28)]), 0.01, 0.4).done()

@sound("glock", 0.8, 2)
def _(i):
    """A crisp, snappy semi-auto pistol crack with a sharp slide clack."""
    return Mix(0.45).put(burst(0.08, 1100, 9500, 42), 0, 1.25, 0.2).put(thump(0.18, near(88), 150, 22), 0, 1.1, 0.2).put(knock("metal", near(1900), 0.05), 0.025, 0.45).done(0.85, 1.2)

@sound("glock_hit", 0.75, 2)
def _(i): return Mix(0.35).put(thump(0.15, near(95), 120, 32), 0, 1.0).put(burst(0.08, 1100, 6800, 60), 0, 1.0).done()

@sound("uzi", 0.6, 3)
def _(i):
    """One round of a burst: a short, dry pop with the bolt rattling, so that many in a row stay clear."""
    return Mix(0.2).put(burst(0.05, 900, 7500, 60), 0, 1.2, 0.1).put(thump(0.1, near(115), 130, 38), 0, 1.0, 0.1).put(knock("metal", near(1500), 0.04), 0.03, 0.5).done(0.5, 1.2)

@sound("uzi_hit", 0.5, 2)
def _(i): return Mix(0.2).put(thump(0.1, near(120), 110, 42), 0, 1.0).put(burst(0.05, 1200, 6500, 75), 0, 0.9).done()

@sound("fal", 0.88, 2)
def _(i):
    """A heavy self-loading rifle: a hard crack with some chest to it, then the bolt slamming home."""
    return Mix(0.8).put(burst(0.1, 1000, 9000, 32), 0, 1.3, 0.2).put(thump(0.28, near(68), 180, 14), 0, 1.25, 0.2).put(boom(0.5), 0.01, 0.4, 0.2).put(knock("metal", near(1300), 0.06), 0.06, 0.45).done(0.7, 1.25)

@sound("fal_hit", 0.82, 2)
def _(i): return Mix(0.45).put(thump(0.2, near(80), 135, 26), 0, 1.15).put(burst(0.1, 1000, 6800, 50), 0, 1.1).done()

@sound("m16", 0.68, 3)
def _(i):
    """One round of a burst, sharper and fuller than the uzi's."""
    return Mix(0.3).put(burst(0.07, 1100, 9500, 46), 0, 1.3, 0.15).put(thump(0.15, near(88), 160, 26), 0, 1.1, 0.15).put(knock("metal", near(1800), 0.04), 0.035, 0.35).done(0.6, 1.2)

@sound("m16_hit", 0.6, 2)
def _(i): return Mix(0.28).put(thump(0.13, near(100), 120, 35), 0, 1.0).put(burst(0.07, 1100, 6800, 62), 0, 1.0).done()

@sound("double_barrel", 0.95, 2)
def _(i):
    """A wide, booming blast, more roar than crack."""
    return Mix(1.0).put(burst(0.2, 400, 6500, 18), 0, 1.4, 0.3).put(thump(0.45, near(48), 170, 9), 0, 1.45, 0.25).put(boom(0.7), 0.01, 0.7, 0.3).put(knock("metal", near(1100), 0.05), 0.02, 0.3).done(0.85, 1.35)

@sound("double_barrel_hit", 0.85, 2)
def _(i): return Mix(0.5).put(thump(0.24, near(70), 140, 22), 0, 1.2).put(burst(0.14, 700, 5500, 36), 0, 1.2).done()

@sound("spas_12", 0.9, 2)
def _(i):
    """Tighter than the double barrel's blast, with the action cycling after it."""
    return Mix(0.9).put(burst(0.14, 550, 7500, 25), 0, 1.35, 0.25).put(thump(0.32, near(58), 175, 12), 0, 1.35, 0.25).put(boom(0.5), 0.01, 0.5, 0.25).put(knock("metal", near(1400), 0.05), 0.09, 0.45).put(knock("metal", near(1050), 0.05), 0.17, 0.4).done(0.75, 1.3)

@sound("spas_12_hit", 0.8, 2)
def _(i): return Mix(0.45).put(thump(0.2, near(78), 135, 25), 0, 1.15).put(burst(0.12, 800, 6000, 42), 0, 1.15).done()

@sound("scar", 0.74, 3)
def _(i):
    """One round of a burst, deeper and harder than the M16's."""
    return Mix(0.35).put(burst(0.08, 900, 9000, 40), 0, 1.3, 0.15).put(thump(0.18, near(72), 175, 21), 0, 1.3, 0.15).put(boom(0.2), 0.005, 0.3, 0.1).put(knock("metal", near(1500), 0.04), 0.035, 0.3).done(0.65, 1.25)

@sound("scar_hit", 0.65, 2)
def _(i): return Mix(0.3).put(thump(0.15, near(88), 125, 32), 0, 1.1).put(burst(0.08, 1000, 6800, 56), 0, 1.0).done()

@sound("awp", 1.0, 2)
def _(i):
    """The biggest shot there is: a whip crack, a deep boom that rolls away, then the bolt being worked."""
    return Mix(1.5).put(burst(0.14, 1100, 10500, 20), 0, 1.4, 0.25).put(thump(0.55, near(42), 210, 7), 0, 1.5, 0.25).put(boom(1.1), 0.01, 0.85, 0.3).put(whoosh(0.5, 600, 5000, 0.12), 0.02, 0.5).put(knock("metal", near(1500), 0.06), 0.62, 0.3).put(knock("metal", near(1150), 0.06), 0.86, 0.35).done(0.9, 1.35)

@sound("awp_hit", 0.95, 2)
def _(i): return Mix(0.6).put(thump(0.3, near(58), 155, 18), 0, 1.35).put(burst(0.14, 900, 7000, 36), 0, 1.3).done()

@sound("desert_eagle", 0.92, 2)
def _(i):
    """A hand cannon: a big flat bang with a heavy slide slamming behind it."""
    return Mix(0.9).put(burst(0.11, 900, 9500, 28), 0, 1.4, 0.2).put(thump(0.34, near(60), 190, 12), 0, 1.4, 0.2).put(boom(0.55), 0.01, 0.5, 0.25).put(knock("metal", near(1700), 0.06), 0.05, 0.5).done(0.75, 1.3)

@sound("desert_eagle_hit", 0.85, 2)
def _(i): return Mix(0.45).put(thump(0.22, near(74), 145, 24), 0, 1.25).put(burst(0.11, 1000, 7000, 46), 0, 1.15).done()

@sound("longbow", 0.6, 2)
def _(i):
    """The string's deep twang, the limbs' thud and the arrow leaving."""
    return Mix(0.6).put(pluck(near(92), 0.5), 0, 0.9, 0.1).put(knock("wood", near(260), 0.1), 0, 0.7).put(whoosh(0.3, 500, 5200, 0.1), 0.01, 0.9).done(0.5)

@sound("longbow_ready", 0.28)
def _(i):
    """A slight ding, for whoever has the bow fully drawn."""
    return Mix(0.7).put(bell(pitch(88), 0.6), 0, 1.0, 0.15).done(0.3)

@sound("longbow_hit", 0.8, 2)
def _(i): return Mix(0.5).put(thump(0.2, near(80), 130, 26), 0, 1.1).put(knock("wood", near(480), 0.15), 0, 0.7).put(burst(0.07, 1200, 6000, 60), 0, 0.7).done()

@sound("hunting_rifle", 0.95, 2)
def _(i):
    """A high-powered bolt-action rifle crack with deep punch and lingering tail."""
    return Mix(1.25).put(burst(0.12, 1200, 10000, 24), 0, 1.35, 0.2).put(thump(0.42, near(52), 200, 9), 0, 1.35, 0.2).put(boom(0.85), 0.01, 0.65, 0.25).put(whoosh(0.4, 700, 5200, 0.12), 0.02, 0.45).done(0.85, 1.3)

@sound("hunting_rifle_hit", 0.9, 2)
def _(i): return Mix(0.55).put(thump(0.26, near(65), 150, 20), 0, 1.25).put(burst(0.12, 1000, 7000, 42), 0, 1.25).done()

@sound("c4_press", 0.45)
def _(i): return Mix(0.4).put(knock("wood", 700, 0.08, 0.6), 0, 0.8).put(np.sin(2 * np.pi * 1900 * tt(0.09)) * np.exp(-tt(0.09) * 12), 0.03, 0.5).done()

@sound("c4_stick", 0.55, 2)
def _(i):
    """A heavy lump of putty slapped on, and a beep to say it is armed."""
    return Mix(0.5).put(thump(0.14, near(95), 80, 36), 0, 1).put(burst(0.09, 300, 2200, 50), 0, 0.9).put(np.sin(2 * np.pi * 1500 * tt(0.08)) * np.exp(-tt(0.08) * 14), 0.16, 0.35).done()

@sound("potion_splash", 0.65, 2)
def _(i):
    """A flask smashing, and what was in it going everywhere."""
    x = Mix(0.8).put(burst(0.08, 2500, 10000, 60), 0, 1.0).put(modes(0.35, [(near(3100), 0.4, 18), (near(4700), 0.3, 22), (near(6300), 0.2, 26)]), 0, 0.8)
    for _ in range(6):
        x.put(modes(0.12, [(rg.uniform(3500, 7500), 0.3, 40)]), rg.uniform(0.04, 0.3), 0.5)
    return x.put(burst(0.3, 350, 2600, 14), 0.02, 1.2).put(thump(0.15, near(90), 60, 30), 0, 0.6).done()

@sound("throw_knife", 0.4)
def _(i): return Mix(0.4).put(whoosh(0.18, 700, 6000), 0, 1).put(cloth(0.1), 0, 0.3).done()

@sound("throw_knife_hit", 0.7, 2)
def _(i): return Mix(0.4).put(thump(0.16, near(95), 110, 34), 0, 0.8).put(burst(0.09, 1200, 6500, 60), 0, 1.5).done()

@sound("arrow_land", 0.5, 2)
def _(i):
    """Stuck fast, with the shaft still quivering."""
    t = tt(0.25)
    return Mix(0.4).put(knock("wood", near(340), 0.2), 0, 1).put(np.sin(2 * np.pi * near(95) * t) * np.sin(2 * np.pi * 24 * t) * np.exp(-t * 14), 0.02, 0.5).done()

@sound("fuse_loop", 0.3)
def _(i):
    x = looped(1.5, lambda f: peak(f, 5200, 0.7) + 0.3 * peak(f, 2200, 0.6))
    return x * (1 + 0.6 * looped(1.5, lambda f: (f < 60) * (f > 8)))

@sound("bounce", 0.75, 2)
def _(i):
    """A spring let go: a wobbling twang that climbs."""
    t = tt(0.7)
    twang = np.sin(2 * np.pi * np.cumsum(near(150) * (1 + 1.1 * t) * (1 + 0.22 * np.sin(2 * np.pi * 17 * t) * np.exp(-t * 4))) / SR)
    return Mix(1.0).put(np.tanh(2.5 * twang) * np.exp(-t * 5.5), 0, 0.7, 0.2).put(thump(0.2, 80, 70, 24), 0, 0.8).put(knock("metal", 300, 0.4), 0, 0.3).put(whoosh(0.35, 350, 2600, 0.3), 0.03, 0.5).done(0.5)

@sound("saw_loop", 0.45)
def _(i):
    """A whirring blade: a buzz that repeats exactly, so there is no seam."""
    t = tt(1.0)
    buzz = sum(np.sin(2 * np.pi * 86 * n * t + n * n) / n ** 0.7 for n in range(1, 24))
    return 0.35 * buzz * (1 + 0.3 * np.sin(2 * np.pi * 11 * t)) + 0.8 * looped(1.0, lambda f: peak(f, 3800, 0.7) + 0.6 * peak(f, 900, 0.5))


# ---- items
@sound("pick_up", 0.45)
def _(i): return Mix(0.4).put(cloth(0.12), 0, 0.4).put(knock("wood", 480, 0.2, 0.5), 0.05, 0.6).put(knock("wood", 640, 0.2, 0.5), 0.12, 0.6).done()

@sound("drop", 0.45)
def _(i): return Mix(0.6).put(knock("wood", 300, 0.3), 0, 0.9, 0.1).put(knock("wood", 340, 0.25), 0.13, 0.45, 0.1).put(knock("wood", 370, 0.2), 0.21, 0.25).done(0.4)

@sound("swap", 0.35)
def _(i): return Mix(0.35).put(whoosh(0.18, 500, 3000), 0, 0.6).put(cloth(0.14), 0.02, 0.5).put(knock("wood", 520, 0.12, 0.4), 0.13, 0.4).done()

@sound("wear", 0.45)
def _(i): return Mix(0.4).put(cloth(0.16), 0, 0.6).put(thump(0.12, 110, 40, 35), 0.12, 0.8).put(knock("wood", 260, 0.15, 0.3), 0.12, 0.4).done()

for m, f in (("wood", 330), ("metal", 360)):
    @sound(f"hat_{m}", 0.45, 3)
    def _(i, m=m, f=f):
        return Mix(1.0).put(knock(m, near(f, 0.1), 0.7), 0, 1, 0.15).put(knock(m, near(f * 1.1), 0.4), 0.07, 0.3).done(0.5)

@sound("hat_cloth", 0.3, 2)
def _(i): return Mix(0.3).put(cloth(0.2), 0, 1).put(thump(0.1, 90, 30, 40), 0.05, 0.4).done()


# ---- building and breaking
for m, f in (("wood", 170), ("stone", 150), ("metal", 130)):
    @sound(f"place_{m}", 0.7)
    def _(i, m=m, f=f):
        return Mix(0.9).put(thump(0.3, 55, 80, 16), 0, 0.6).put(knock(m, f, 0.5), 0, 1.1, 0.2).put(knock(m, f * 1.5, 0.3), 0.11, 0.5, 0.2).put(knock(m, f * 1.6, 0.3), 0.2, 0.35, 0.2).done(0.6)

    @sound(f"hit_{m}", 0.6, 3)
    def _(i, m=m, f=f):
        return crumbs(Mix(0.7).put(knock(m, near(f * 1.3, 0.1), 0.45), 0, 1, 0.15).put(thump(0.15, 80, 80, 28), 0, 0.4), m, 0.06, 0.4, 4, f * 3, f * 6, 0.18).done(0.5)

    @sound(f"break_{m}", 0.95, 2)
    def _(i, m=m, f=f):
        x = Mix(2.0).put(boom(1.0), 0, 0.6, 0.2).put(thump(0.5, 40, 120, 9), 0, 0.8)
        for k in range(5):  # Cracks, one after the other.
            x.put(knock(m, near(f * (1.6 - k * 0.15), 0.15), 0.4), k * rg.uniform(0.02, 0.05), 0.9 - k * 0.1, 0.2)
        return crumbs(x, m, 0.15, 1.5, 26, f * 1.5, f * 5, 0.45).done(0.8, 1.3)

@sound("rotate", 0.35)
def _(i): return Mix(0.25).put(knock("wood", 420, 0.1), 0, 0.7).put(knock("wood", 560, 0.12), 0.06, 0.8).done()

@sound("denied", 0.45)
def _(i): return Mix(0.45).put(knock("wood", 150, 0.18, 0.3), 0, 1).put(knock("wood", 125, 0.22, 0.3), 0.12, 1).put(horn(pitch(38), 0.2, 0.01), 0.02, 0.2).done()


# ---- the dice tray
@sound("tray_open", 0.6)
def _(i): return Mix(1.0).put(whoosh(0.35, 250, 2500, 0.7), 0, 0.7).put(thump(0.3, 60, 60, 16), 0.26, 0.9).put(knock("wood", 140, 0.4), 0.26, 0.9, 0.2).done(0.5)

@sound("tray_close", 0.45)
def _(i): return Mix(0.5).put(knock("wood", 170, 0.2), 0, 0.5).put(whoosh(0.35, 250, 2500, 0.3), 0, 0.9).done()

for m, f in (("wood", 380), ("stone", 330), ("metal", 400)):
    @sound(f"tray_{m}", 0.5, 4)
    def _(i, m=m, f=f):
        return Mix(0.35).put(knock(m, near(f, 0.15), 0.25), 0, 1).put(thump(0.1, 110, 40, 45), 0, 0.5).done()

@sound("tray_ready", 0.5)
def _(i): return Mix(1.2).put(pluck(pitch(69), 0.9), 0, 0.8, 0.3).put(pluck(pitch(76), 0.9), 0.09, 0.9, 0.3).done(0.7)

@sound("tray_grab", 0.55)
def _(i): return Mix(0.9).put(knock("wood", 430, 0.2), 0, 0.7).put(whoosh(0.25, 500, 4000, 0.4), 0.02, 0.5).put(pluck(pitch(81), 0.7), 0.05, 0.6, 0.3).done(0.6)

@sound("tray_taken", 0.4)
def _(i): return Mix(0.4).put(knock("wood", 340, 0.2), 0, 0.7).put(whoosh(0.25, 400, 2500, 0.4), 0.02, 0.5).done()


# ---- menus
@sound("hover", 0.16)
def _(i): return Mix(0.1).put(knock("wood", 620, 0.08, 0.5)).done()

@sound("click", 0.6)
def _(i): return Mix(0.25).put(knock("wood", 300, 0.18)).put(knock("wood", 460, 0.12), 0.045, 0.5).put(thump(0.08, 100, 40, 50), 0, 0.5).done()

@sound("type", 0.2, 3)
def _(i): return Mix(0.12).put(burst(0.08, 1800, 6500, 70)).put(knock("wood", near(700, 0.1), 0.08, 0.4), 0, 0.4).done()


# ---- the match
@sound("countdown", 0.4)
def _(i): return Mix(0.4).put(knock("wood", 760, 0.15), 0, 0.9, 0.2).put(knock("wood", 380, 0.15), 0, 0.5).done(0.4)

@sound("scroll_open", 0.5)
def _(i):
    m = Mix(1.0).put(whoosh(0.6, 600, 4500, 0.4), 0, 0.5).put(knock("wood", 260, 0.2), 0, 0.5).put(knock("wood", 190, 0.25), 0.62, 0.7, 0.1)
    for at in np.linspace(0.03, 0.58, 14):  # Paper crackling as it turns.
        m.put(burst(0.05, 1500, 7000, 70), at + rg.uniform(0, 0.03), rg.uniform(0.2, 0.6))
    return m.done(0.4)

@sound("score_block", 0.35, 3)
def _(i): return Mix(0.25).put(filt(noise(0.09), [2200, 7000], "band") * np.sin(np.pi * tt(0.09) / 0.09), 0, 0.5).put(knock("wood", near(560), 0.14, 0.5), 0.06, 0.8).done()

@sound("place_start", 0.55)
def _(i): return Mix(1.3).put(horn(pitch(57), 0.18), 0, 0.7, 0.4).put(horn(pitch(62), 0.45), 0.2, 0.8, 0.4).done(1.0)

@sound("fight_start", 0.8)
def _(i):
    x = Mix(2.2).put(thump(0.5, 45, 90, 8), 0, 0.8, 0.3).put(snare(), 0, 0.5, 0.3)
    for f, loud in ((50, 0.6), (57, 0.7), (62, 0.7)):
        x.put(horn(pitch(f), 1.0), 0, loud, 0.5)
    return x.done(1.6)

@sound("round_over", 0.65)
def _(i): return Mix(2.6).put(bell(pitch(50), 2.4), 0, 1, 0.4).put(bell(pitch(57), 2.0), 0.0, 0.3, 0.4).put(thump(0.4, 50, 60, 10), 0, 0.6).done(1.4)

@sound("finish", 0.7)
def _(i):
    x = Mix(1.9)
    for k, n in enumerate((62, 66, 69, 74)):
        x.put(horn(pitch(n), 0.14 if k < 3 else 0.6, 0.02), k * 0.11, 0.6, 0.4).put(pluck(pitch(n + 12), 1.0), k * 0.11, 0.6, 0.4)
    return x.done(1.1)

@sound("finish_other", 0.4)
def _(i): return Mix(1.3).put(pluck(pitch(69), 0.9), 0, 0.8, 0.4).put(pluck(pitch(74), 0.9), 0.1, 0.8, 0.4).done(0.9)

@sound("victory", 0.8)
def _(i):
    x = Mix(3.4)
    for at, d, chord in ((0, 0.13, (62, 66)), (0.17, 0.13, (62, 66)), (0.34, 0.13, (62, 66)), (0.51, 0.4, (66, 69)), (0.98, 0.2, (64, 69)), (1.22, 1.2, (62, 66, 69, 74))):
        for n in chord:
            x.put(horn(pitch(n), d, 0.02), at, 0.55, 0.5)
        x.put(snare(), at, 0.3, 0.3)
    return x.put(thump(0.6, 42, 90, 7), 1.22, 0.9, 0.3).done(1.5)

@sound("match_over", 0.65)
def _(i):
    x = Mix(2.8)
    for at, d, n in ((0, 0.3, 62), (0.36, 0.3, 60), (0.72, 1.1, 57)):
        x.put(horn(pitch(n), d), at, 0.7, 0.5).put(horn(pitch(n - 12), d), at, 0.5, 0.4)
    return x.done(1.4)

@sound("chest_open", 0.65)
def _(i):
    """A latch, a creaking lid and a glimmer from inside."""
    t = tt(0.5)
    creak = np.sin(2 * np.pi * np.cumsum(28 + 45 * t) / SR) > 0.93
    x = Mix(2.2).put(knock("metal", 420, 0.3), 0, 0.6, 0.2).put(filt(creak * noise(0.5), [500, 2600], "band"), 0.08, 1.6, 0.2).put(knock("wood", 150, 0.4), 0.58, 1, 0.3)
    for k, n in enumerate((74, 78, 81, 86)):
        x.put(pluck(pitch(n), 1.2), 0.6 + k * 0.08, 0.6, 0.5)
    return x.done(1.2)

@sound("join", 0.45)
def _(i): return Mix(0.9).put(knock("wood", 200, 0.3), 0, 0.8, 0.2).put(knock("wood", 200, 0.3), 0.14, 0.8, 0.2).put(pluck(pitch(74), 0.6), 0.26, 0.6, 0.3).done(0.6)

@sound("leave", 0.45)
def _(i): return Mix(1.0).put(modes(0.35, [(330, 0.3, 6), (505, 0.2, 8)]) * np.sin(np.pi * tt(0.35) / 0.35), 0, 0.3).put(knock("wood", 120, 0.5), 0.32, 1, 0.3).put(thump(0.3, 50, 50, 16), 0.32, 0.8).done(0.6)


# ---- places
@sound("wind_loop", 0.14)
def _(i):
    n = tt(12.0)
    gusts = lambda k, p: 1 + 0.45 * np.sin(2 * np.pi * n * k / 12 + p) + 0.25 * np.sin(2 * np.pi * n * (2 * k + 1) / 12 + 2 * p)
    return looped(12.0, lambda f: peak(f, 260, 0.9)) * gusts(1, 0) + 0.35 * looped(12.0, lambda f: peak(f, 750, 0.25)) * gusts(2, 1.5) ** 2

def scattered(x, d, puts):
    """Lays short sounds over a loop, carrying any that run past its end over to its start."""
    for at, y in puts:
        np.add.at(x, (int(at * SR) + np.arange(len(y))) % int(SR * d), y)
    return x

def breeze(d, middle, width):
    n = tt(d)
    return looped(d, lambda f: peak(f, middle, width)) * (1 + 0.4 * np.sin(2 * np.pi * n * 2 / d) + 0.25 * np.sin(2 * np.pi * n * 5 / d + 2))

@sound("muffled_wind_loop", 0.1)
def _(i): return breeze(16.0, 190, 0.8)

def bird(kind):
    """A short phrase of whistles, far off."""
    x = Mix(2.6)
    base, at = rg.uniform(2700, 4200), 0.0
    for k in range(rg.integers(2, 5) if kind else rg.integers(5, 10)):
        d = rg.uniform(0.12, 0.2) if kind else rg.uniform(0.045, 0.075)
        t = tt(d) / d
        f = base * (rg.uniform(0.85, 1.15) + (rg.uniform(-0.2, 0.2) * t if kind else 0.25 * (1 - t) ** 2))
        x.put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t) ** 1.5, at, 0.5, 0.35)
        at += d + (rg.uniform(0.05, 0.12) if kind else 0.05)
    x = x.dry + 0.6 * fftconvolve(x.wet, np.random.default_rng(9).normal(size=SR) * np.exp(-tt(1.0) * 7) / 60)[:len(x.dry)]
    return x * np.minimum(1, tt(2.6)[::-1] / 0.2)

@sound("meadow_loop", 0.12)
def _(i):
    d = 30.0
    n = tt(d)
    x = 0.32 * breeze(d, 420, 1.1)
    chirr = np.maximum(0, np.sin(2 * np.pi * 17 * n)) ** 2 * np.maximum(0, np.sin(2 * np.pi * n * 4 / d + 1)) ** 2
    x += 0.16 * looped(d, lambda f: peak(f, 5200, 0.12)) * chirr
    return scattered(x, d, [((k + rg.uniform(0.1, 0.8)) * d / 9, bird(k % 3 == 0) * rg.uniform(0.7, 2.2)) for k in range(9)])

@sound("creak_loop", 0.3)
def _(i):
    """Old timbers shifting, now and then."""
    def creak():
        d = rg.uniform(0.6, 1.1)
        t = tt(d) / d
        ticks = np.diff(np.floor(np.cumsum(rg.uniform(22, 34) + 45 * np.sin(np.pi * t) ** 2) / SR), prepend=0)
        return fftconvolve(ticks * rg.uniform(0.6, 1, len(ticks)), modes(0.12, [(near(310), 1, 45), (near(690), 0.7, 60), (near(1250), 0.35, 90)]))[:len(t)] * np.sin(np.pi * t)
    return scattered(np.zeros(int(SR * 25.0)), 25.0, [(at, creak() * rg.uniform(0.5, 1)) for at in (2.0, 10.5, 11.8, 19.0)])

@sound("flag_loop", 0.2)
def _(i):
    """Cloth snapping in the wind."""
    d, at, puts = 14.0, 0.0, []
    while at < d - 0.2:
        gust = 0.55 + 0.45 * np.sin(2 * np.pi * at * 3 / d)
        flap = rg.uniform(0.12, 0.22)
        puts.append((at, (filt(noise(flap), [180, 1500], "band") + 0.35 * cloth(flap)[:int(SR * flap)]) * np.sin(np.pi * tt(flap) / flap) ** 3 * gust * rg.uniform(0.5, 1)))
        at += rg.uniform(0.14, 0.26) / (0.5 + gust * 0.6)
    return scattered(np.zeros(int(SR * d)), d, puts)

@sound("crackle_loop", 0.22)
def _(i):
    """A small flame close by."""
    x = 0.05 * breeze(14.0, 260, 0.9)
    return scattered(x, 14.0, [(rg.uniform(0, 14), burst(0.05, 500, 3800, rg.uniform(120, 280)) * rg.uniform(0.2, 1) ** 2) for _ in range(75)])

@sound("hum_loop", 0.07)
def _(i):
    """Machinery behind the walls, and the air it moves."""
    n = tt(12.0)
    hum = sum(a * np.sin(2 * np.pi * f * n + p) * (1 + 0.2 * np.sin(2 * np.pi * n * k / 12 + p)) for f, a, p, k in ((60, 1, 0, 1), (120, 0.8, 1, 2), (120.25, 0.4, 2, 1), (180, 0.35, 3, 3), (240, 0.2, 4, 2)))
    return hum + 0.35 * looped(12.0, lambda f: peak(f, 480, 0.9))

@sound("torch_loop", 0.05)
def _(i):
    x = looped(12.0, lambda f: peak(f, 220, 0.9))
    for _ in range(16):  # A few soft crackles.
        at, pop = rg.integers(len(x)), burst(0.04, 500, 2200, rg.uniform(120, 250)) * rg.uniform(0.8, 2.5)
        x[(at + np.arange(len(pop))) % len(x)] += pop
    return x

@sound("jetpack_loop", 0.55)
def _(i):
    """Roaring rocket thruster loop: deep rumble + fierce turbulent exhaust hiss."""
    d = 4.0
    n = tt(d)
    rumble = looped(d, lambda f: peak(f, 130, 0.95)) * (1 + 0.15 * np.sin(2 * np.pi * n * 6 / d))
    roar = looped(d, lambda f: peak(f, 520, 1.1)) * (1 + 0.12 * np.sin(2 * np.pi * n * 11 / d + 1))
    hiss = looped(d, lambda f: peak(f, 1850, 0.9))
    return 1.2 * rumble + 0.95 * roar + 0.55 * hiss


@sound("grapple_reel_loop", 0.27)
def _(i):
    """Hemp sliding through the barrel, with the pawl ticking over the spool."""
    rope = 0.06 * looped(0.8, lambda f: peak(f, 950, 0.85))
    clicks = []
    for tooth in range(16):
        tick = modes(0.06, [(780, 0.45, 110), (1830, 0.32, 145), (3170, 0.18, 180)])
        tick += burst(0.06, 1200, 4900, 140)
        clicks.append((tooth * 0.05 + rg.uniform(0, 0.003), tick * (1 if tooth % 4 == 0 else 0.72)))
    return scattered(rope, 0.8, clicks)


# ---- the arcade machine's own
def chip(note, d, duty=0.5, fall=3.0):
    """A note from an old sound chip."""
    t = tt(d)
    wave = np.where((t * pitch(note)) % 1 < duty, 1.0, -1.0) + 1 - 2 * duty
    return filt(wave, 9000, "low", 1) * np.exp(-t * fall) * np.minimum(1, (d - t) / 0.01) * np.minimum(1, t / 0.002)

def chip_bass(note, d):
    t = tt(d)
    return (4 * abs((t * pitch(note)) % 1 - 0.5) - 1) * np.minimum(1, (d - t) / 0.015) * np.minimum(1, t / 0.003)

@sound("sir_square_song", 0.4)
def _(i):
    """55 bars at 140 beats a minute, the tempo in sir_square_run.gd. The level gets hard on beat 108, and ends with the last chord, on beat 216."""
    beat = 60 / 140
    x = np.zeros(int(SR * beat * 224))

    def put(at, part, loud):
        n = int(at * beat * SR)
        x[n:n + len(part)] += part[:len(x) - n] * loud

    am, f, c, g, e7 = (57, 60, 64), (53, 57, 60), (48, 55, 64), (55, 59, 62), (52, 56, 59)
    up = lambda notes: tuple(n and n + 2 for n in notes)  # A tone higher, for the last stretch.
    bars = [am, f, c, g] * 3 + [f, g, am, am] + [am, c, g, f] * 2 + [f, g, am]
    bars += [am, am, f, e7] + [am, f, c, g, am, f, g, e7] + [f, c, g, e7] + [up(chord) for chord in (am, c, g, f, am, f, g, e7, f, g, e7)]
    tune = {  # By bar, in eighths or sixteenths. 0 holds the note before it.
        4: (69, 0, 72, 76, 0, 74, 72, 0), 5: (77, 0, 76, 72, 0, 69, 72, 0), 6: (76, 0, 79, 0, 76, 74, 72, 0), 7: (74, 0, 71, 74, 79, 0, 74, 0),
        8: (81, 0, 79, 76, 0, 74, 76, 0), 9: (77, 0, 76, 77, 0, 81, 77, 0), 10: (79, 0, 76, 72, 76, 0, 79, 0), 11: (74, 76, 74, 71, 67, 0, 71, 0),
        12: (69, 0, 0, 0, 72, 0, 0, 0), 13: (74, 0, 0, 0, 71, 0, 0, 0), 14: (76, 0, 0, 0, 0, 0, 74, 72), 15: (69, 0, 71, 0, 72, 0, 76, 0),
        16: (81, 81, 0, 84, 0, 83, 81, 79), 17: (79, 79, 0, 84, 0, 79, 76, 0), 18: (83, 83, 0, 86, 0, 83, 79, 0), 19: (81, 0, 84, 81, 77, 0, 81, 0),
        20: (81, 81, 0, 84, 0, 88, 86, 84), 21: (84, 0, 79, 84, 0, 79, 76, 79), 22: (83, 0, 86, 83, 0, 79, 83, 0), 23: (84, 83, 81, 77, 81, 0, 83, 0),
        24: (81, 0, 77, 81, 84, 0, 81, 0), 25: (83, 0, 79, 83, 86, 0, 83, 0), 26: (88, 0, 84, 0, 81, 0, 76, 0),
        27: (69, 69, 0, 69, 72, 0, 69, 0), 28: (69, 69, 0, 69, 74, 0, 72, 0), 29: (77, 77, 0, 77, 81, 0, 77, 0), 30: (76, 76, 80, 80, 83, 83, 88, 88)}
    riffs = {"am": (81, 0, 81, 84, 0, 81, 88, 0, 86, 0, 84, 81, 0, 84, 86, 0), "f": (77, 0, 77, 81, 0, 77, 84, 0, 83, 0, 81, 77, 0, 81, 84, 0),
        "c": (79, 0, 79, 84, 0, 79, 88, 0, 86, 0, 84, 79, 0, 84, 86, 0), "g": (83, 0, 83, 86, 0, 83, 91, 0, 88, 0, 86, 83, 0, 79, 83, 0),
        "g2": (83, 86, 91, 86, 83, 86, 91, 86, 88, 86, 83, 79, 83, 0, 86, 0), "e": (80, 83, 88, 83, 80, 83, 88, 83, 92, 0, 88, 0, 83, 0, 80, 0),
        "f2": (77, 81, 84, 81, 77, 81, 84, 81, 89, 0, 84, 0, 81, 84, 81, 77)}
    tune |= {31 + k: riffs[name] for k, name in enumerate(("am", "f", "c", "g", "am", "f2", "g2", "e"))}
    tune |= {39: (84, 0, 0, 0, 81, 0, 0, 0), 40: (79, 0, 0, 0, 76, 0, 79, 0), 41: (83, 0, 0, 0, 79, 0, 0, 0), 42: (80, 0, 83, 0, 88, 0, 0, 0)}
    tune |= {43 + k: up(riffs[name]) for k, name in enumerate(("am", "c", "g2", "f2", "am", "f2", "g2", "e", "f2", "g2", "e"))}
    for bar, chord in enumerate(bars):
        full, quiet = not (bar < 4 or 12 <= bar < 16 or 27 <= bar < 31 or 39 <= bar < 43), 12 <= bar < 16 or 39 <= bar < 43
        hard = full and bar >= 31
        for s in range(16):
            put(bar * 4 + s / 4, chip(chord[(0, 1, 2, 1)[s % 4]] + (24 if s % 8 == 6 else 12), beat / 4, 0.25, 9), 0.16 if full else 0.24)
        for e in range(8):
            if hard:  # A growling bass in sixteenths.
                for half in (0, 0.25):
                    put(bar * 4 + e / 2 + half, chip(chord[0] - (24 if chord[0] > 54 else 12) + (12 if e % 4 == 3 else 0), beat / 4 * 0.9, 0.5, 5), 0.3)
            elif bar >= 2 and not (quiet and e % 4):
                put(bar * 4 + e / 2, chip_bass(chord[0] - 12 - (12 if chord[0] > 54 else 0) + (12 if e % 2 else 0), beat * (1.9 if quiet else 0.45)), 0.5)
            if full:
                put(bar * 4 + e / 2, burst(0.05, 6000, 12000, 90 if e % 2 else 140), 0.35)
        for b in range(4):
            if full or bar in (3, 15, 42) or 27 <= bar < 31:
                put(bar * 4 + b, thump(0.2, 50, 140, 18), 0.75)
            if hard and b % 2:  # A kick before each snare.
                put(bar * 4 + b + 0.5, thump(0.2, 50, 140, 18), 0.75)
            if full and b % 2:
                put(bar * 4 + b, burst(0.16, 900, 7000, 26), 0.6)
        if bar in (3, 15, 30, 42, 50):  # A roll into what comes next.
            for s in range(8):
                put(bar * 4 + 2 + s / 4, burst(0.1, 900, 7000, 34), 0.15 + 0.06 * s)
        notes = tune.get(bar, ())
        slot = 4 / max(len(notes), 1)
        for e, note in enumerate(notes):
            if note:
                length = next((k for k in range(1, len(notes) - e) if notes[e + k]), len(notes) - e)
                put(bar * 4 + e * slot, chip(note, beat * length * slot * 0.95, 0.5, 1.6), 0.3)
                if hard:
                    put(bar * 4 + e * slot, chip(note - 12, beat * length * slot * 0.95, 0.25, 2), 0.16)
                put(bar * 4 + e * slot + 0.75, chip(note, beat * length * slot * 0.7, 0.25, 3), 0.07)  # An echo.
    for note in up((45, 57, 64, 69, 72, 76, 81)):
        put(216, chip(note, beat * 6, 0.5, 1.3), 0.2)
    put(216, thump(0.4, 45, 140, 9), 0.9)
    return np.tanh(x * 0.9)

@sound("pig_panic_loop", 0.3)
def _(i):
    """A barn dance for Pig Panic: 32 bars at 150 beats a minute, with no seam where it starts over."""
    beat = 60 / 150
    x = np.zeros(round(SR * beat * 128))

    def put(at, part, loud):
        np.add.at(x, (int(at * beat * SR) + np.arange(len(part))) % len(x), part * loud)

    chords = {"G": (55, 59, 62), "C": (48, 52, 55), "D": (50, 54, 57), "e": (52, 55, 59), "a": (57, 60, 64), "B": (47, 51, 54)}
    first = ((79, 0, 74, 76, 79, 0, 83, 0), (81, 79, 76, 74, 76, 0, 74, 0), (72, 0, 76, 79, 84, 0, 83, 79), (81, 0, 78, 0, 74, 76, 78, 0),
        (79, 0, 74, 76, 79, 0, 83, 0), (86, 0, 83, 79, 76, 0, 79, 0), (84, 83, 81, 79, 78, 81, 74, 78), (79, 0, 79, 79, 79, 0, 0, 0))
    dark = ((76, 0, 76, 79, 83, 0, 79, 0), (78, 0, 75, 78, 83, 0, 0, 0), (76, 79, 83, 88, 86, 0, 83, 0), (84, 83, 79, 76, 79, 0, 0, 0),
        (81, 0, 81, 84, 88, 0, 84, 0), (83, 0, 79, 83, 88, 0, 83, 0), (84, 0, 81, 78, 81, 0, 78, 0), (87, 0, 83, 0, 78, 0, 75, 0))
    parts = [("GGCDGeDG", first), ("GGCDGeDG", first), ("eBeCaeDB", dark), ("GGCDGeDG", first)]
    for bar in range(32):
        names, tune = parts[bar // 8]
        chord, notes, start, grim = chords[names[bar % 8]], tune[bar % 8], bar * 4, bar // 8 == 2
        for b in range(4):  # Oom-pah.
            put(start + b, chip_bass(chord[0] - (12 if chord[0] > 50 else 0) + (7 if b == 2 else 0), beat * 0.45), 0.6)
            for note in chord:
                put(start + b + 0.5, chip(note + 12, beat * 0.3, 0.25, 12), 0.13)
            put(start + b, thump(0.16, 55, 140, 22), 0.6 if b % 2 == 0 or grim else 0.25)
            put(start + b + 0.5, burst(0.05, 5000, 11000, 110), 0.3)
            if b % 2:
                put(start + b, burst(0.13, 900, 7000, 30), 0.5)
        for e, note in enumerate(notes):
            if note:
                length = next((k for k in range(1, 8 - e) if notes[e + k]), 8 - e)
                put(start + e / 2, chip(note, beat * length / 2 * 0.9, 0.25 if grim else 0.5, 3), 0.28)
                if bar >= 24 or grim:  # A second fiddle below.
                    put(start + e / 2, chip(note - 12, beat * length / 2 * 0.9, 0.5, 4), 0.14)
        if bar % 8 == 7:
            for s in range(4):
                put(start + 3 + s / 4, burst(0.09, 900, 7000, 36), 0.25 + 0.07 * s)
    return np.tanh(x * 0.9)

@sound("arcade_pick", 0.18)
def _(i):
    return np.concatenate([chip(83, 0.04, 0.5, 4), chip(88, 0.1, 0.5, 18)])

@sound("arcade_level", 0.35)
def _(i):
    return np.concatenate([chip(note, 0.07, 0.5, 4) for note in (67, 71, 74, 79, 83)] + [chip(86, 0.4, 0.5, 7)])

@sound("arcade_crash", 0.4)
def _(i):
    """Sir Square falling to pieces."""
    t = tt(0.45)
    fall = np.sign(np.sin(2 * np.pi * np.cumsum(90 + 620 * np.exp(-t * 9)) / SR))
    grit = np.repeat(rg.uniform(-1, 1, len(t) // 12 + 1), 12)[:len(t)]
    return (0.6 * fall + 0.8 * grit) * np.exp(-t * 8)


def save(name, x, level, loop):
    if not loop:
        loud = np.convolve(abs(x), np.ones(441) / 441, "same")
        x = x[:np.where(loud > 0.004)[0][-1] + 1000].copy()
        fade = min(len(x) // 3, int(SR * 0.1))
        x[-fade:] *= np.linspace(1, 0, fade)
        x[:30] *= np.linspace(0, 1, 30)  # No click.
    x = x / abs(x).max() * level
    path = os.path.join(OUT, name)
    wavfile.write(path + ".tmp.wav", SR, (x * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".tmp.wav", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
        "-c:a", "libvorbis", "-q:a", "5", path + ".ogg"], check=True)
    os.remove(path + ".tmp.wav")


os.makedirs(OUT, exist_ok=True)
for name in sys.argv[1:] or SOUNDS:
    make, level, count = SOUNDS[name]
    for i in range(count):
        full = name if count == 1 else f"{name}_{i + 1}"
        rg = np.random.default_rng(zlib.crc32(full.encode()))
        save(full, make(i), level, name.endswith("_loop"))
print(len(os.listdir(OUT)), "files")
