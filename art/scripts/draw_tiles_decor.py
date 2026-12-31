# -*- coding: utf-8 -*-
"""IT-002 A2 / IT-003 S4-A / S6 rework A: top-down (90deg) subway decor tiles re-draw (32x32, PIL).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_tiles_subway_qwen.py）

Re-generates the 2 subway decor tiles in place (same name / path):
  client/Art/Sprites/Tiles/tile_subway_decor_01.png  fare gate / turnstile (top view)
  client/Art/Sprites/Tiles/tile_subway_decor_02.png  platform bench (top view)

Spec: art/ART.md 3.2.0 §4.3 (scene brightness correction; metric fixed there),
      docs/design/roguelike-assets.md 0.7.0.
Transparent RGBA, binary alpha, 8-24 colors, no text; palette matches the theme floor/wall tiles.
IT-003 S6 rework A: the 2 street decor tiles moved to art/scripts/draw_tiles_street.py;
this script no longer writes tile_street_decor_01/02.png.

Brightness (art/ART.md §4.3, fixed):
  metric = mean of WCAG relative luminance x255 over opaque pixels,
           L = 255 * (0.2126*R_lin + 0.7152*G_lin + 0.0722*B_lin), sRGB linearised;
  target: decor mean <= 18 AND <= same-theme wall mean; neon pixels (max channel >= 200) <= 20%.
  Drawing geometry is unchanged; DIM_GRADE only re-colours the output (alpha mask untouched).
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

# IT-003 S4-A / S6 rework A output colour grade (art/ART.md §4.3): dim the subway decor tiles so
# they stay <= 18 mean and <= same-theme wall mean, with neon pixels (max channel >= 200) <= 20%.
# Alpha mask is not touched -> transparent pixel positions are preserved.
DIM_GRADE = {
    "#00f0ff": "#00a4b0",  # CYAN   -> dim cyan    (L 177.3 -> 75.7)
    "#9df7ff": "#45b6c4",  # CYAN_L -> dim cyan highlight (max 196, not neon)
    "#0b8ea0": "#0a6c7c",  # CYAN_D -> dimmer cyan (L 56.0 -> 31.2)
    "#9d4edd": "#7a3bb8",  # PURP   -> dim purple  (L 45.5 -> 27.4)
    "#5c2a8f": "#4b2376",  # PURP_D -> dimmer purple
    "#c77dff": "#7e3fc0",  # PURP_L -> dim purple highlight (max 192, not neon)
}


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


def tile_metrics(a):
    """WCAG relative luminance x255 mean over opaque pixels + neon pixel percentage."""
    opaque = a[a[:, :, 3] == 255][:, :3]
    c = opaque.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    mean = float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())
    neon = float((opaque.max(axis=1) >= 200).mean() * 100.0)
    return mean, neon


def grade_output(a):
    out = a.copy()
    for old_h, new_h in DIM_GRADE.items():
        old, new = C(old_h), C(new_h)
        m = (out[:, :, 0] == old[0]) & (out[:, :, 1] == old[1]) & (out[:, :, 2] == old[2])
        out[m, 0], out[m, 1], out[m, 2] = new
    return out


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
    mean, neon = tile_metrics(a)
    assert mean <= 18.0, (name, "decor mean > 18", mean)
    assert neon <= 20.0, (name, "decor neon > 20%", neon)
    return len(set(map(tuple, opaque))), margins, mean, neon


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, (fn, cmin, cmax) in TILES.items():
        a = grade_output(fn())
        colors, margins, mean, neon = check_tile(name, a)
        assert cmin <= colors <= cmax, (name, "colors out of range", colors)
        path = OUT_DIR / name
        Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
        print("%s size=32x32 colors=%d margins=%s mean=%.2f neon=%.1f%%" % (name, colors, margins, mean, neon))
    print("decor_tiles_written= 2")


if __name__ == "__main__":
    main()
