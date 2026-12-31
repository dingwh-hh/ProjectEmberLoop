# -*- coding: utf-8 -*-
"""IT-003 S6 rework A: street props 3 png (procedural PIL, top-down 90deg).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_props_street_qwen.py）

Generates (new files; client/Art/Sprites/Props/ is created when missing):
  client/Art/Sprites/Props/prop_street_car_01.png       64x32  magenta sports car (top view, nose right)
  client/Art/Sprites/Props/prop_street_car_02.png       64x32  cyan van / hatchback (top view, nose right)
  client/Art/Sprites/Props/prop_street_building_01.png  64x64  street building block (top-down roof + neon sign)

Spec: art/ART.md 3.2.0 §4.3 / §6.2, docs/design/roguelike-assets.md 0.7.0 §8.4.
Transparent RGBA, binary alpha, >= 1 px transparent safe border (outer 1 px transparent),
8-24 colors (opaque pixels only), centre anchor, palette = art/ART.md §4.1 neon palette.
Deterministic: same output bytes on every run.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Props"

MIN_COLORS = 8
MAX_COLORS = 24


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# art/ART.md §4.1 palette + street-derived tones
DEEP = C("#0b0b1a")
DARK = C("#1b1440")
MID = C("#2a1d5a")
MID2 = C("#3a1f6e")
PURP_D = C("#5c2a8f")
PURP = C("#9d4edd")
PURP_L = C("#c77dff")
MAG = C("#ff2e97")
MAG_D = C("#a01560")
MAG_DD = C("#5a0f45")
MAG_L = C("#ff8ac4")
CYAN = C("#00f0ff")
CYAN_M = C("#00c8d8")
CYAN_D = C("#0b8ea0")
CYAN_DD = C("#0a5566")
CYAN_L = C("#9df7ff")
YELLOW = C("#ffe14d")
RED = C("#ff3b5c")
WHITE = C("#e8f6ff")


def new_canvas(w, h):
    return np.zeros((h, w, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def rect(a, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(a, x, y, c)


def body_mask(w, h, x0, x1, y0, y1, cut=2):
    m = np.zeros((h, w), dtype=bool)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x < x0 + cut or x > x1 - cut) and (y < y0 + cut or y > y1 - cut):
                continue
            m[y, x] = True
    return m


def dilate(m):
    out = m.copy()
    out[1:, :] |= m[:-1, :]
    out[:-1, :] |= m[1:, :]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out


# ---------------------------------------------------------------- car_01: magenta sports car (nose right)
def car_01():
    a = new_canvas(64, 32)
    # tyres (protrude above/below the body)
    for x0 in (12, 43):
        rect(a, x0, 4, x0 + 6, 6, DEEP)
        rect(a, x0, 25, x0 + 6, 27, DEEP)
        rect(a, x0 + 1, 4, x0 + 5, 4, DARK)
        rect(a, x0 + 1, 27, x0 + 5, 27, DARK)

    mask = body_mask(64, 32, 4, 59, 6, 25, 2)
    outl = dilate(mask) & ~mask
    for y, x in zip(*np.where(outl)):
        put(a, x, y, DEEP)

    for y in range(32):
        for x in range(64):
            if not mask[y, x]:
                continue
            c = MAG
            if y in (6, 25):
                c = MAG_D
            if y in (15, 16) and not (16 <= x <= 22 or 36 <= x <= 43):
                c = MAG_L                      # racing stripe (overwritten by glass sections below)
            # nose x 54..59: headlights at the corners
            if x >= 56:
                if y in (8, 9) or y in (22, 23):
                    c = WHITE
                elif y in (10, 21):
                    c = CYAN
            # hood x 44..53 / roof x 23..35 / trunk x 5..15 keep body colour
            # pillars between roof and glass
            if x in (23, 35) and 7 <= y <= 24:
                c = MAG_D
            # windows
            if 36 <= x <= 43 and 7 <= y <= 24:  # windshield
                c = DEEP
                if (x + y) % 5 == 0:
                    c = CYAN_DD
                if (x + y) % 13 == 0:
                    c = CYAN
            if 16 <= x <= 22 and 8 <= y <= 23:  # rear window
                c = DEEP
                if (x + y) % 5 == 0:
                    c = MAG_DD
                if (x + y) % 11 == 0:
                    c = MAG_D
            # tail lights x 5..6
            if x <= 6 and (y in (8, 9, 10) or y in (21, 22, 23)):
                c = RED
            put(a, x, y, c)

    # side mirrors (top-down: small pods at the windshield front corners)
    for (y0, y1) in ((4, 5), (26, 27)):
        rect(a, 34, y0, 36, y1, DEEP)
        rect(a, 34, y0 + (0 if y0 == 4 else 1), 35, y0 + (0 if y0 == 4 else 1), MAG_D)
    return a


# ---------------------------------------------------------------- car_02: cyan van / hatchback (nose right)
def car_02():
    a = new_canvas(64, 32)
    for x0 in (12, 42):
        rect(a, x0, 5, x0 + 6, 7, DEEP)
        rect(a, x0, 24, x0 + 6, 26, DEEP)
        rect(a, x0 + 1, 5, x0 + 5, 5, DARK)
        rect(a, x0 + 1, 26, x0 + 5, 26, DARK)

    mask = body_mask(64, 32, 5, 58, 7, 24, 2)
    outl = dilate(mask) & ~mask
    for y, x in zip(*np.where(outl)):
        put(a, x, y, DEEP)

    for y in range(32):
        for x in range(64):
            if not mask[y, x]:
                continue
            c = CYAN_D
            if y in (7, 24):
                c = CYAN_DD
            if y in (15, 16) and not (15 <= x <= 19 or 42 <= x <= 47):
                c = PURP                      # purple racing stripe
            if 14 <= x <= 19 and 8 <= y <= 23:  # rear window
                c = DEEP
                if (x + y) % 4 == 0:
                    c = CYAN_DD
                if (x + y) % 9 == 0:
                    c = CYAN
            if 42 <= x <= 47 and 8 <= y <= 23:  # windshield
                c = DEEP
                if (x + y) % 4 == 0:
                    c = CYAN_DD
                if (x + y) % 9 == 0:
                    c = CYAN
            if 20 <= x <= 41:                   # long roof panel
                if y in (8, 23):
                    c = CYAN_DD
                elif y in (15, 16):
                    c = PURP
                else:
                    c = CYAN_M if 26 <= x <= 35 and 10 <= y <= 21 else CYAN_D
                if x in (20, 41):
                    c = CYAN_DD
            # front lights (x 55..57) yellow-white; rear lights (x 6..7) red
            if x >= 55 and (y in (9, 10, 11) or y in (20, 21, 22)):
                c = YELLOW if y in (10, 21) else WHITE
            if x <= 7 and (y in (9, 10, 11) or y in (20, 21, 22)):
                c = RED
            put(a, x, y, c)

    # roof vent / light bar (top-down highlight)
    rect(a, 28, 13, 33, 14, CYAN_L)
    return a


# ---------------------------------------------------------------- building_01: street building block (top-down roof)
def building_01():
    a = new_canvas(64, 64)
    # drop shadow (down-right offset)
    rect(a, 6, 6, 61, 61, DEEP)
    # roof slab: 1 px outline + roof surface
    rect(a, 4, 4, 59, 59, DEEP)
    rect(a, 5, 5, 58, 58, DARK)

    # roof panel seams (tile grid)
    for k in range(5, 59, 9):
        for i in range(5, 59):
            put(a, i, k, MID)
            put(a, k, i, MID)

    # neon roof edge strips: magenta top edge, cyan bottom edge, cyan vertical right edge
    for x in range(8, 56):
        put(a, x, 5, MAG)
        put(a, x, 6, MAG_D)
        put(a, x, 58, CYAN_M)
        put(a, x, 57, CYAN_DD)
    for y in range(8, 56):
        put(a, 5, y, MAG_D)
        put(a, 58, y, CYAN_M)
        put(a, 57, y, CYAN_DD)
    # corner accents
    for (cx, cy, c) in ((5, 5, MAG), (58, 5, CYAN), (5, 58, CYAN), (58, 58, MAG)):
        put(a, cx, cy, c)

    # skylight (glass roof panel) x 10..25, y 10..21
    rect(a, 10, 10, 25, 21, PURP_D)
    rect(a, 11, 11, 24, 20, CYAN_D)
    for x in range(11, 25):
        if x % 5 == 0:
            for y in range(11, 21):
                put(a, x, y, DARK)
    for y in range(11, 21):
        if y % 5 == 0:
            for x in range(11, 25):
                put(a, x, y, DARK)
    rect(a, 12, 12, 14, 13, CYAN_M)
    put(a, 13, 12, CYAN_L)

    # AC units / vents (x 34..45, y 10..18) and (x 48..55, y 10..16)
    rect(a, 34, 10, 45, 18, MID2)
    rect(a, 35, 11, 44, 17, MID)
    for y in range(12, 17):
        for x in range(37, 43):
            if (x + y) % 2 == 0:
                put(a, x, y, MID2)
    rect(a, 48, 10, 55, 16, MID2)
    rect(a, 49, 11, 54, 15, MID)
    put(a, 51, 13, PURP)
    put(a, 52, 13, PURP_D)

    # roof access hatch (x 10..21, y 30..41)
    rect(a, 10, 30, 21, 41, PURP_D)
    rect(a, 11, 31, 20, 40, MID2)
    rect(a, 13, 33, 18, 38, DARK)
    rect(a, 14, 34, 17, 37, MID)
    put(a, 15, 35, PURP)
    put(a, 16, 35, PURP_L)

    # round water tank / vent (centre 44, 34, radius 6)
    for y in range(64):
        for x in range(64):
            dx, dy = x - 44, y - 34
            d2 = dx * dx + dy * dy
            if d2 <= 36:
                if d2 > 25:
                    c = PURP_D
                elif d2 > 9:
                    c = MID2
                elif d2 > 1:
                    c = MID
                else:
                    c = PURP
                put(a, x, y, c)
    put(a, 42, 32, PURP_L)

    # rooftop neon billboard (top-down glowing sign panel), x 27..54, y 43..53
    rect(a, 27, 43, 54, 53, MAG)
    rect(a, 28, 44, 53, 52, DEEP)
    # abstract neon glyph blocks (no readable text)
    for (x0, x1, y0, y1, c) in (
        (30, 31, 46, 50, MAG_L), (33, 34, 46, 50, CYAN), (36, 38, 46, 47, MAG),
        (36, 38, 49, 50, MAG), (36, 37, 46, 50, MAG),
        (41, 42, 46, 50, CYAN_M), (44, 45, 46, 50, CYAN_M), (41, 45, 48, 49, CYAN),
        (48, 50, 46, 47, MAG_L), (48, 50, 49, 50, MAG_L), (49, 49, 46, 50, MAG),
    ):
        rect(a, x0, y0, x1, y1, c)

    # small roof vents / pipes dots
    for (x, y, c) in ((8, 47, MID2), (9, 47, MID2), (8, 48, MID2), (9, 48, MID2),
                      (50, 24, MID2), (51, 24, MID2), (50, 25, MID2), (51, 25, MID2),
                      (30, 27, PURP_D), (31, 27, PURP_D), (30, 28, PURP_D), (31, 28, PURP_D)):
        put(a, x, y, c)
    put(a, 8, 47, PURP)
    put(a, 50, 24, PURP)
    return a


PROPS = {
    "prop_street_car_01.png": (car_01, (64, 32)),
    "prop_street_car_02.png": (car_02, (64, 32)),
    "prop_street_building_01.png": (building_01, (64, 64)),
}


def check_prop(name, a, size):
    w, h = size
    assert a.shape == (h, w, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255][:, :3]
    assert len(opaque) > 0, (name, "empty")
    # outer 1 px ring must be fully transparent (>= 1 px safe border)
    assert not alpha[0, :].any() and not alpha[-1, :].any(), (name, "top/bottom safe border")
    assert not alpha[:, 0].any() and not alpha[:, -1].any(), (name, "left/right safe border")
    colors = len(set(map(tuple, opaque)))
    assert MIN_COLORS <= colors <= MAX_COLORS, (name, "colors out of range", colors)
    ys, xs = np.where(alpha == 255)
    margins = (int(xs.min()), int(ys.min()), w - 1 - int(xs.max()), h - 1 - int(ys.max()))
    return colors, int(len(opaque)), margins, alpha


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, (fn, size) in PROPS.items():
        a = fn()
        colors, opaque, margins, alpha = check_prop(name, a, size)
        path = OUT_DIR / name
        Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
        print("%s size=%dx%d colors=%d opaque=%d margins=%s"
              % (name, size[0], size[1], colors, opaque, margins))
    print("props_written= 3")


if __name__ == "__main__":
    main()
