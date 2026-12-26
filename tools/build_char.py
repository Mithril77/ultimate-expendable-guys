"""Builds the burnt look of dead bodies: cracked charcoal that repeats in both directions.

Run: python tools/build_char.py
Saves core/player/model/char.png.
"""
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 128  # Pixels, and so 1 m.
FLAKES = 130
# Cracks, then flakes from dark to light, then ash.
TONES = ["060505", "100e0e", "191616", "231f1e", "4a4543"]

rng = np.random.default_rng(4)
y, x = np.mgrid[:SIZE, :SIZE]
spots = rng.random((FLAKES, 2)) * SIZE
gap = np.abs(np.stack([x, y], -1)[:, :, None] - spots)
gap = np.sort(np.hypot(*np.moveaxis(np.minimum(gap, SIZE - gap), -1, 0)), axis=2), np.argmin(np.hypot(*np.moveaxis(np.minimum(gap, SIZE - gap), -1, 0)), axis=2)
edge = gap[0][:, :, 1] - gap[0][:, :, 0]
tone = rng.integers(1, 4, FLAKES)[gap[1]]
tone = np.where((edge > 2.2) & (rng.random(edge.shape) < 0.06), np.clip(tone + 1, 1, 3), tone)
tone[(edge < 2.6) & (edge >= 1.1) & (rng.random(edge.shape) < 0.16)] = 4
tone[edge < 1.1] = 0
colors = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in TONES], np.uint8)
Image.fromarray(colors[tone]).save(Path(__file__).resolve().parent.parent / "core/player/model/char.png")
