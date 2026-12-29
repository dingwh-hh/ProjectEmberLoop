# -*- coding: utf-8 -*-
"""IT-002 A2: top-down (90deg) decor tiles re-draw (32x32, procedural PIL).

Re-generates the 4 decor tiles in place (same name / path):
  client/Art/Sprites/Tiles/tile_street_decor_01.png  neon signboard (top view, no readable text)
  client/Art/Sprites/Tiles/tile_street_decor_02.png  street barricade (top view)
  client/Art/Sprites/Tiles/tile_subway_decor_01.png  fare gate / turnstile (top view)
  client/Art/Sprites/Tiles/tile_subway_decor_02.png  platform bench (top view)

Spec: art/ART.md 3.0.0 §4.3, docs/design/roguelike-assets.md 0.8.2.
Transparent RGBA, binary alpha, 8-24 colors, no text; palette matches the theme floor/wall tiles.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Tiles"


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Shared neon palette (same values as the existing street / subway tiles)
DEEP = C("#0b0b1a")
DARK = C("#1b1440")
MID = C("#2a1d5a")
MID2 = C("#3a1f6e")
MAG = C("#ff2e97")
MAG_D = C("#a01560")
MAG_DD = C("#5a0f45")
MAG_L = C("#ff8ac4")
CYAN = C("#00f0ff")
CYAN_D = C("#0b8ea0")
CYAN_DD = C("#0a5566")
CYAN_L = C("#9df7ff")
PURP = C("#9d4edd")
PURP_D = C("#5c2a8f")
PURP_L = C("#c77dff")


def new_canvas():
    return np.zeros((32, 32, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def rect(a, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(a, x, y, c)


def outline(a, x0, y0, x1, y1, c):
    for x in range(x0, x1 + 1):
        put(a, x, y0, c)
        put(a, x, y1, c)
    for y in range(y0, y1 + 1):
        put(a, x0, y, c)
        put(a, x1, y, c)


# ---------------------------------------------------------------- street decor_01: neon signboard
def street_decor_01():
    a = new_canvas()
    # drop shadow (down-right offset, top-down depth cue)
    rect(a, 5, 8, 27, 23, DEEP)
    # mounting bracket / pole stub at the top edge
    rect(a, 14, 4, 17, 6, MID)
    rect(a, 15, 4, 16, 5, MID2)
    put(a, 14, 6, DEEP)
    put(a, 17, 6, DEEP)
    # sign body housing (x 4..26, y 7..22)
    rect(a, 4, 7, 26, 22, MID)          # outer bevel border
    rect(a, 5, 8, 25, 21, DARK)         # face
    for x in range(5, 26):              # top bevel highlight
        put(a, x, 8, MID2)
    for y in range(8, 22):              # left bevel highlight
        put(a, 5, y, MID2)
    # inner neon panel: magenta glow halo ring + dark face
    rect(a, 6, 9, 24, 20, MAG_DD)
    rect(a, 7, 10, 23, 19, DEEP)
    # corner lamps (cyan)
    for (cx, cy) in ((6, 9), (24, 9), (6, 20), (24, 20)):
        put(a, cx, cy, CYAN)
    # 4-point neon star glyph (no text), centre (15, 15)
    cx, cy = 15, 15
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            r = abs(dx) + abs(dy)
            x, y = cx + dx, cy + dy
            if r <= 4 and 7 <= x <= 23 and 10 <= y <= 19:
                put(a, x, y, MAG)
                if r <= 2:
                    put(a, x, y, MAG_L)
    put(a, cx, cy, CYAN_L)
    return a


# ---------------------------------------------------------------- street decor_02: barricade
def street_decor_02():
    a = new_canvas()
    # support feet (top-down: bars running north-south under the barrier)
    for (fx0, fx1) in ((7, 10), (21, 24)):
        rect(a, fx0, 7, fx1, 24, DEEP)
        rect(a, fx0 + 1, 8, fx1 - 1, 23, MID)
        rect(a, fx0 + 1, 8, fx1 - 1, 8, MID2)
        rect(a, fx0 + 1, 23, fx1 - 1, 23, DARK)
    # bar shadow (down-right)
    rect(a, 4, 12, 29, 19, DEEP)
    # barrier bar (x 3..28, y 11..18)
    rect(a, 3, 11, 28, 18, DEEP)
    for y in range(12, 18):
        for x in range(4, 28):
            v = (x + y) % 8
            if v == 0:
                c = MAG_L
            elif v < 4:
                c = MAG
            else:
                c = DARK
            put(a, x, y, c)
    # cyan end caps with light strips
    for (c0, c1, light_col) in ((3, 5, 4), (26, 28, 27)):
        for y in range(11, 19):
            for x in range(c0, c1 + 1):
                put(a, x, y, CYAN_D)
        for x in range(c0, c1 + 1):
            put(a, x, 11, DEEP)
            put(a, x, 18, DEEP)
        put(a, c0, 12, CYAN_DD)
        put(a, c1, 12, CYAN_DD)
        put(a, c0, 17, CYAN_DD)
        put(a, c1, 17, CYAN_DD)
        for y in range(12, 18):
            put(a, light_col, y, CYAN)
        put(a, light_col, 12, CYAN_L)
        put(a, light_col, 13, CYAN_L)
    return a


# ---------------------------------------------------------------- subway decor_01: fare gate
def subway_decor_01():
    a = new_canvas()
    # pedestal shadows
    rect(a, 4, 9, 12, 24, DEEP)
    rect(a, 21, 9, 29, 24, DEEP)
    # flap arm between pedestals (x 12..19, y 14..18)
    rect(a, 12, 14, 19, 18, DEEP)
    rect(a, 12, 15, 19, 17, PURP_D)
    rect(a, 12, 16, 19, 16, PURP)
    rect(a, 14, 16, 17, 16, PURP_L)
    # tall side pedestals
    for px0 in (3, 20):
        rect(a, px0, 8, px0 + 8, 23, DEEP)
        rect(a, px0 + 1, 9, px0 + 7, 22, DARK)
        # top face
        rect(a, px0 + 1, 9, px0 + 7, 20, MID)
        outline(a, px0 + 1, 9, px0 + 7, 20, MID2)
        # cyan indicator strip
        rect(a, px0 + 2, 11, px0 + 6, 12, CYAN_D)
        rect(a, px0 + 2, 11, px0 + 6, 11, CYAN)
        put(a, px0 + 4, 11, CYAN_L)
        # purple trim + sensor
        rect(a, px0 + 2, 15, px0 + 6, 15, PURP_D)
        rect(a, px0 + 2, 16, px0 + 6, 16, PURP)
        put(a, px0 + 4, 16, PURP_L)
        # bottom face
        rect(a, px0 + 1, 21, px0 + 7, 22, DARK)
        put(a, px0 + 4, 22, CYAN_DD)
    return a


# ---------------------------------------------------------------- subway decor_02: bench
def subway_decor_02():
    a = new_canvas()
    # drop shadow (down-right)
    rect(a, 4, 10, 29, 23, DEEP)
    # bench outline (x 3..28, y 9..22)
    rect(a, 3, 9, 28, 22, DEEP)
    # horizontal slats (x 6..25): rows 10..21
    for y in range(10, 22):
        ry = (y - 10) % 4
        if ry == 3 or y == 21:
            c = DEEP  # gap between slats / bottom seam
        elif ry == 0:
            c = MID2
        elif ry == 1:
            c = MID
        else:
            c = DARK
        for x in range(6, 26):
            put(a, x, y, c)
    # armrests / end frames
    for y in range(10, 22):
        put(a, 3, y, DEEP)
        put(a, 4, y, PURP)
        put(a, 5, y, PURP_D)
        put(a, 26, y, PURP_D)
        put(a, 27, y, PURP)
        put(a, 28, y, DEEP)
    put(a, 4, 10, PURP_L)
    put(a, 27, 10, PURP_L)
    # cyan neon strip along the back edge (y 8)
    for x in range(6, 26):
        if x in (15, 16):
            c = CYAN_L
        elif x % 4 < 2:
            c = CYAN
        else:
            c = CYAN_D
        put(a, x, 8, c)
    return a


TILES = {
    "tile_street_decor_01.png": (street_decor_01, 8, 24),
    "tile_street_decor_02.png": (street_decor_02, 8, 24),
    "tile_subway_decor_01.png": (subway_decor_01, 8, 24),
    "tile_subway_decor_02.png": (subway_decor_02, 8, 24),
}


def check_tile(name, a):
    assert a.shape == (32, 32, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255][:, :3]
    assert len(opaque) > 0, (name, "empty")
    ys, xs = np.where(alpha == 255)
    margins = (int(xs.min()), int(ys.min()), 31 - int(xs.max()), 31 - int(ys.max()))
    assert min(margins) >= 1, (name, "safe margin", margins)
    return len(set(map(tuple, opaque))), margins


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, (fn, cmin, cmax) in TILES.items():
        a = fn()
        colors, margins = check_tile(name, a)
        assert cmin <= colors <= cmax, (name, "colors out of range", colors)
        path = OUT_DIR / name
        Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
        print("%s size=32x32 colors=%d margins=%s" % (name, colors, margins))
    print("decor_tiles_written= 4")


if __name__ == "__main__":
    main()
