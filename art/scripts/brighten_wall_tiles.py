# -*- coding: utf-8 -*-
"""IT-003 S4-A / S6 rework A: brighten the subway wall tile to the art/ART.md §4.3 target.

Run from the repo root:
    python art/scripts/brighten_wall_tiles.py

IT-003 S6 rework A: only tile_subway_wall_01.png is handled here; the street wall tile
(tile_street_wall_01.png) is re-drawn by art/scripts/draw_tiles_street.py and is never written
by this script.

Brightness metric (art/ART.md §4.3, fixed):
    mean of WCAG relative luminance x255 over opaque pixels,
    L = 255 * (0.2126*R_lin + 0.7152*G_lin + 0.0722*B_lin), sRGB linearised (IEC 61966-2-1).
Neon pixel = opaque pixel with max(R, G, B) >= 200.

Targets (art/ART.md 3.2.0 §4.3):
    wall mean >= 24 AND > every floor tile mean (floor max is 20.3) AND < 25.1 (lowest actor mean,
    keeps 地面最暗 < 墙体 < 角色);
    subway wall neon ratio unchanged (0 px = 0.0%);
    32x32 RGBA, binary alpha (100% opaque), colors <= 24, seamless wrap (col 31 == col 0, row 31 == row 0).

The original IT-001 9-colour 32x32 pattern is embedded below (palette + char rows) so a deleted
wall tile can be rebuilt deterministically. The lift is a per-colour linear-light gain of 3.50
with channels clipped at 199 so no colour becomes "neon".
Idempotent: an existing wall tile that already meets the target is left untouched (no double lift).
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TILE_DIR = ROOT / "client" / "Art" / "Sprites" / "Tiles"

WALL_MEAN_MIN = 24.0
WALL_MEAN_MAX = 25.1       # lowest actor mean in art/ART.md §4.3 target table (enemy_c 25.1)
FLOOR_MAX_FALLBACK = 20.3  # floor max mean documented in art/ART.md §4.3
NEON_CHANNEL = 200
MAX_COLORS = 24

FLOOR_TILES = (
    "tile_street_floor_01.png",
    "tile_street_floor_02.png",
    "tile_subway_floor_01.png",
    "tile_subway_floor_02.png",
)

WALLS = {
    "tile_subway_wall_01.png": {
        "source_palette": {
            "A": "#0a5566", "B": "#0b0b1a", "C": "#0b8ea0", "D": "#1b1440", "E": "#2a1d5a",
            "F": "#3a1f6e", "G": "#5a0f45", "H": "#5c2a8f", "I": "#a01560",
        },
        # linear-light lift x3.50 (sRGB linearised, clip 199) -> keeps 0 neon pixels
        "bright_palette": {
            "A": "#1a99b6", "B": "#1c1c35", "C": "#1cc7c7", "D": "#372b75", "E": "#503aa1",
            "F": "#6b3ec3", "G": "#a1237e", "H": "#a550c7", "I": "#c72dab",
        },
        "expected_neon_px": 0,
        "rows": (
            "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
            "BHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEB",
            "BACCCCCCCCCCCCCCCCCCCCCCCCCCCCCB",
            "BAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BDEEEEEEEEEEEEEEEDDEEEEFFFFFEEEB",
            "BFHHHHHHFGHHHFGGGGGFHHHHHHHHHHHB",
            "BGGGGGGGGGGGGGGGGGGEGGGGGGGGGGGB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BEEDEDDEEDEDDEEDEEDEDEEDEDEEDEEB",
            "BEDEEDEEEEEEEEEEEEEEDEEEDEEEEEEB",
            "BEDEEDEEEDEEDEDDEDDDDEEEDEEDEEDB",
            "BEDEEEEDEEEEEDEEEEEEDEEEEEEEEEEB",
            "BDDEDEEDDDDDDDEEDDEDDEEDEDDEDEEB",
            "BDDDDDDDDDDDDDEDDDDDDDEDDDDDDDDB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BIIIIIIIIIIIHIIIIIIIIIIIIIIIIIIB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BDEDDDDEEDDDDEEEEEDEEDEDEEDDDEEB",
            "BEEEEEEEEEEEEEEEEEEEEEEEEEEEEEEB",
            "BHHHHHHHHHHHHHHHHHFHHHHHHHHHHHHB",
            "BCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BDEEEEEEEDEEEEEEEEEEEEEEEEEEEEAB",
            "BHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHB",
            "BDDDDDEEDDDDDDDDDDDDDDDDEDEEDDDB",
            "BDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDB",
            "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB",
        ),
    },
}


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def tile_metrics(a):
    """Return (WCAG luminance x255 mean, neon pixel count, opaque color count)."""
    opaque = a[a[:, :, 3] == 255][:, :3]
    c = opaque.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    mean = float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())
    neon_px = int((opaque.max(axis=1) >= NEON_CHANNEL).sum())
    return mean, neon_px, len(set(map(tuple, opaque)))


def floor_max_mean():
    means = []
    for name in FLOOR_TILES:
        path = TILE_DIR / name
        if path.exists():
            arr = np.array(Image.open(path).convert("RGBA"))
            means.append(tile_metrics(arr)[0])
    return max(means) if means else FLOOR_MAX_FALLBACK


def build_wall(spec, palette_key="bright_palette"):
    lut = {ch: hex_rgb(spec[palette_key][ch]) for ch in spec["source_palette"]}
    a = np.zeros((32, 32, 4), dtype=np.uint8)
    for y, row in enumerate(spec["rows"]):
        assert len(row) == 32, (y, len(row))
        for x, ch in enumerate(row):
            r, g, b = lut[ch]
            a[y, x] = (r, g, b, 255)
    return a


def wall_ok(a, spec, fmax):
    if a.shape != (32, 32, 4):
        return False
    if not np.all(a[:, :, 3] == 255):
        return False
    if not (np.array_equal(a[:, 31, :], a[:, 0, :]) and np.array_equal(a[31, :, :], a[0, :, :])):
        return False
    mean, neon_px, colors = tile_metrics(a)
    if colors > MAX_COLORS or neon_px != spec["expected_neon_px"]:
        return False
    return WALL_MEAN_MIN <= mean < WALL_MEAN_MAX and mean > fmax


def main():
    fmax = floor_max_mean()
    print("floor_max_mean= %.2f wall_target=[%.1f, %.1f) neon_channel=%d"
          % (fmax, WALL_MEAN_MIN, WALL_MEAN_MAX, NEON_CHANNEL))
    for name, spec in WALLS.items():
        a = build_wall(spec)
        assert wall_ok(a, spec, fmax), (name, "built wall misses target", tile_metrics(a))
        path = TILE_DIR / name
        if path.exists():
            cur = np.array(Image.open(path).convert("RGBA"))
            if wall_ok(cur, spec, fmax):
                mean, neon_px, colors = tile_metrics(cur)
                print("%s skip (already meets target) mean=%.2f neon=%.1f%% colors=%d"
                      % (name, mean, neon_px / 10.24, colors))
                continue
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
        mean, neon_px, colors = tile_metrics(a)
        print("%s rebuilt mean=%.2f neon=%.1f%% colors=%d" % (name, mean, neon_px / 10.24, colors))
    print("wall_tiles_ok= 1")


if __name__ == "__main__":
    main()
