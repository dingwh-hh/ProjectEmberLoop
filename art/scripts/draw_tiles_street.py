# -*- coding: utf-8 -*-
"""IT-003 S6 rework A: street 5 tiles re-draw (32x32, procedural PIL, top-down 90deg).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_tiles_subway_qwen.py（仅 subway；street 5 张 3.3.0 已废止））

Re-generates the 5 street tiles in place (same name / path, 32x32, no new files):
  client/Art/Sprites/Tiles/tile_street_floor_01.png  cyber street asphalt + dashed lane line + neon reflections
  client/Art/Sprites/Tiles/tile_street_floor_02.png  asphalt variant: manhole / cracks / neon reflections
  client/Art/Sprites/Tiles/tile_street_wall_01.png   street-side building facade: window bays + neon sign / light strip
  client/Art/Sprites/Tiles/tile_street_decor_01.png  street lamp (top view)
  client/Art/Sprites/Tiles/tile_street_decor_02.png  guardrail segment (top view)

Spec: art/ART.md 3.2.0 §4.3 / §6.2, docs/design/roguelike-assets.md 0.7.0 §8.2.
Subway 5 tiles are untouched (subway wall: brighten_wall_tiles.py; subway decor: draw_tiles_decor.py).

Brightness metric (art/ART.md §4.3, fixed): mean of WCAG relative luminance x255 over opaque pixels,
  L = 255 * (0.2126*R_lin + 0.7152*G_lin + 0.0722*B_lin), sRGB linearised;
  neon pixel = opaque pixel with max(R, G, B) >= 200.
Targets (art/ART.md 3.2.0 §4.3):
  floor: 100% opaque, seamless wrap (col 31 == col 0, row 31 == row 0), darkest layer (mean < wall),
         neon <= 20%;
  wall : 100% opaque, seamless wrap, mean in [24.0, 25.1) AND > every floor mean;
  decor: transparent allowed, safe margin >= 1 px, mean <= 18, neon <= 20%, colors 8-24.
All tiles: RGBA, binary alpha, 8-24 colors. Deterministic (same output every run).
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Tiles"

WALL_MEAN_MIN = 24.0
WALL_MEAN_MAX = 25.1
DECOR_MEAN_MAX = 18.0
NEON_CHANNEL = 200
NEON_PCT_MAX = 20.0
MIN_COLORS = 8
MAX_COLORS = 24


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Shared pixel-neon palette (art/ART.md §4.1) + street-family derived tones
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

# Street asphalt tones
ASPHALT = C("#0b0b1a")
ASPHALT_B = C("#1b1440")
ASPHALT_C = C("#24204a")
ASPHALT_D = C("#2a1d5a")
LANE = C("#ffe14d")
LANE_D = C("#8a7a2c")
CRACK = C("#3a1f6e")

# Street facade tones (building wall: mean 24.0-25.1)
BRICK = C("#614db0")     # L 28.0
BRICK_D = C("#5340a2")   # L 20.7
BRICK_S = C("#44318a")   # L 13.4
TRIM = C("#6e52c0")      # L 33.6
TRIM_D = C("#5e44ac")    # L 24.2
FRAME = C("#44318a")     # L 13.4
GLASS_D = C("#0b0b1a")   # L 1.0
GLASS_C = C("#2a1d5a")   # L 5.4
SIGN_BG = C("#1b1440")
CYAN_M = C("#00a4b0")    # L 75.7

# Street decor tones (kept <= 18 mean, neon <= 20%)
LAMP_HALO = C("#5a0f45")
LAMP_OUT = C("#8a1d60")
LAMP_MID = C("#a01560")
LAMP_DIM = C("#c41c76")
LAMP_CORE = C("#ff2e97")
LAMP_HI = C("#ff8ac4")
POLE = C("#3a1f6e")
POLE_D = C("#1b1440")
POLE_L = C("#5c2a8f")
RAIL = C("#2a1d5a")
RAIL_L = C("#5c2a8f")
RAIL_D = C("#1b1440")
REFLECT_Y = C("#a8902e")
REFLECT_C = C("#00a4b0")


def new_canvas():
    return np.zeros((32, 32, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def rect(a, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(a, x, y, c)


def _hash(x, y, seed):
    v = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFFFFFFFF


def wrap_edges(a):
    """Make the tile seamless: last column == first column, last row == first row."""
    a[:, 31, :] = a[:, 0, :]
    a[31, :, :] = a[0, :, :]


def tile_metrics(a):
    """WCAG relative luminance x255 mean over opaque pixels + neon pixel percentage."""
    opaque = a[a[:, :, 3] == 255][:, :3]
    c = opaque.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    mean = float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())
    neon = float((opaque.max(axis=1) >= NEON_CHANNEL).mean() * 100.0)
    return mean, neon


# ---------------------------------------------------------------- floor_01: asphalt + dashed lane line
def street_floor_01():
    a = new_canvas()
    for y in range(32):
        for x in range(32):
            h = _hash(x, y, 11) % 100
            if h < 12:
                c = ASPHALT_C
            elif h < 38:
                c = ASPHALT_B
            elif h < 44:
                c = ASPHALT_D
            else:
                c = ASPHALT
            put(a, x, y, c)

    # wet-road neon reflections (dim tones only -> no extra neon pixels)
    for x in range(32):
        if (x + 1) % 16 < 10:          # same dash phase as the lane line below
            put(a, x, 4, MAG_DD)
            put(a, x, 25, MAG_DD)
        if x % 8 in (1, 2, 3):
            put(a, x, 10, CYAN_DD)
        if x % 8 in (5, 6, 7):
            put(a, x, 27, MAG_DD)
    for x in (3, 4, 5, 6, 18, 19, 20):
        put(a, x, 11, CYAN_DD)

    # dashed neon-yellow lane line (y 15 highlight / y 16 dim edge); phase keeps col 31 == col 0
    for x in range(32):
        if (x + 1) % 16 < 10:
            put(a, x, 15, LANE)
            put(a, x, 16, LANE_D)

    # small asphalt cracks
    for (x, y) in ((2, 21), (3, 22), (4, 22), (5, 23), (21, 6), (22, 7), (23, 7), (24, 8), (25, 8)):
        put(a, x, y, CRACK)

    wrap_edges(a)
    return a


# ---------------------------------------------------------------- floor_02: asphalt variant + manhole / cracks
def street_floor_02():
    a = new_canvas()
    for y in range(32):
        for x in range(32):
            h = _hash(x, y, 29) % 100
            if h < 12:
                c = ASPHALT_C
            elif h < 38:
                c = ASPHALT_B
            elif h < 44:
                c = ASPHALT_D
            else:
                c = ASPHALT
            put(a, x, y, c)

    # manhole cover, centre (16, 16), radius 5
    for y in range(32):
        for x in range(32):
            dx, dy = x - 16, y - 16
            d2 = dx * dx + dy * dy
            if d2 <= 25:
                if d2 > 18:
                    c = PURP_D        # rim ring
                elif dx == 0 or dy == 0 or abs(dx) == 2 and abs(dy) <= 2 or abs(dy) == 2 and abs(dx) <= 2:
                    c = MID2          # grid ribs
                else:
                    c = MID           # cover plate
                put(a, x, y, c)
    put(a, 16, 16, PURP)
    put(a, 15, 15, PURP)
    put(a, 17, 17, PURP_D)

    # cracks running off the cover
    for (x, y) in ((10, 12), (9, 11), (8, 10), (7, 10), (6, 9), (5, 9),
                   (22, 20), (23, 21), (24, 21), (25, 22), (26, 22), (27, 23),
                   (20, 10), (21, 9), (22, 9)):
        put(a, x, y, CRACK)
        put(a, x, y - 1 if (x + y) % 2 else y + 1, MID)

    # worn lane line continuation (dim yellow, same dash phase / rows as floor_01)
    for x in range(32):
        if (x + 1) % 16 < 10:
            put(a, x, 15, LANE_D)

    # neon reflection puddle (dim tones) top-right + bottom-left
    for x in range(22, 29):
        put(a, x, 4, MAG_DD if x % 2 else CYAN_DD)
    for x in range(23, 27):
        put(a, x, 5, MAG_DD)
    for x in range(3, 8):
        put(a, x, 26, CYAN_DD)
    for x in range(4, 10):
        put(a, x, 27, CYAN_DD)
    for x in range(5, 8):
        put(a, x, 28, MAG_DD)

    wrap_edges(a)
    return a


# ---------------------------------------------------------------- wall_01: street-side building facade
def _window_bay(a, y0, glass_rows, states):
    """Draw 4 window bays across the 32 px facade (bay period 8, pilasters at x%8 in {0,7})."""
    for bay in range(4):
        x0 = bay * 8
        st = states[bay]
        for lx in range(1, 7):
            put(a, x0 + lx, y0, FRAME)
        for gy in range(1, glass_rows + 1):
            y = y0 + gy
            put(a, x0 + 1, y, FRAME)
            put(a, x0 + 6, y, FRAME)
            for lx in range(2, 6):
                x = x0 + lx
                if st == "dark":
                    c = GLASS_D if (lx + gy) % 5 else GLASS_C
                elif st == "cyan":
                    c = CYAN_D if (lx + gy) % 4 else CYAN_M
                    if lx == 2 and gy == 1:
                        c = CYAN_L
                else:  # magenta lit
                    c = MAG_D if (lx + gy) % 4 else MAG
                    if lx == 2 and gy == 1:
                        c = MAG_L
                put(a, x, y, c)
        for lx in range(1, 7):
            put(a, x0 + lx, y0 + glass_rows + 1, TRIM)


def street_wall_01():
    a = new_canvas()
    # brickwork facade: pilaster shadow at bay edges (x%8 in {0,7}), brick body inside
    for y in range(32):
        for x in range(32):
            if x % 8 in (0, 7):
                c = BRICK_S
            else:
                c = BRICK
            put(a, x, y, c)
    # mortar courses on brick bands
    for y in (3, 12, 19, 29):
        for x in range(32):
            if x % 8 not in (0, 7):
                put(a, x, y, BRICK_D)
    for y in (2, 13, 20, 30):
        for x in range(32):
            if x % 8 not in (0, 7) and (x + y) % 4 == 0:
                put(a, x, y, BRICK_D)

    # cornice rows; row 31 == row 0 keeps the tile seamless vertically
    for x in range(32):
        put(a, x, 0, TRIM_D)
        put(a, x, 1, TRIM if x % 8 in (1, 2, 3, 4, 5, 6) else TRIM_D)
        put(a, x, 31, TRIM_D)

    # window row 1 (y 4..11) and row 2 (y 21..28)
    _window_bay(a, 4, 6, ["cyan", "dark", "mag", "dark"])
    _window_bay(a, 21, 6, ["dark", "cyan", "dark", "mag"])

    # neon signboard on bays 0-1 (x 1..14, y 14..18)
    rect(a, 1, 14, 14, 18, MAG)
    rect(a, 2, 15, 13, 17, SIGN_BG)
    # abstract neon glyphs (no readable text): bar / T / H blocks
    put(a, 3, 15, MAG_L); put(a, 3, 16, MAG); put(a, 3, 17, MAG)
    put(a, 4, 15, MAG_D); put(a, 4, 17, MAG_D)
    put(a, 6, 15, MAG_L); put(a, 7, 15, MAG_L); put(a, 8, 15, MAG_L)
    put(a, 7, 16, CYAN); put(a, 7, 17, CYAN_M)
    put(a, 10, 15, MAG); put(a, 10, 16, MAG); put(a, 10, 17, MAG)
    put(a, 11, 16, MAG_L)
    put(a, 12, 15, MAG); put(a, 12, 16, MAG); put(a, 12, 17, MAG)

    # cyan vertical light strip on bay 3 (x 23..24, y 14..18)
    for y in range(14, 19):
        put(a, 23, y, CYAN_M)
        put(a, 24, y, CYAN)
    put(a, 24, 16, CYAN_L)
    put(a, 23, 16, CYAN_M)
    for y in range(14, 19):
        put(a, 25, y, BRICK_S)
        put(a, 22, y, BRICK_S)

    wrap_edges(a)
    return a


# ---------------------------------------------------------------- decor_01: street lamp (top view)
def street_decor_01():
    a = new_canvas()
    # base plate + pole (top-down: small square base at lower-left, arm to lamp head)
    rect(a, 8, 20, 13, 25, DEEP)
    rect(a, 9, 21, 12, 24, DARK)
    rect(a, 10, 22, 11, 23, POLE)
    put(a, 10, 22, POLE_L)
    # arm: 2 px wide diagonal from (12, 20) to (19, 14)
    for i in range(8):
        x, y = 12 + i, 20 - i
        put(a, x, y, POLE)
        put(a, x + 1, y, POLE_D)
        if i > 0:
            put(a, x, y + 1, POLE_D)

    # lamp head: radial light disc, centre (21, 13)
    for y in range(32):
        for x in range(32):
            dx, dy = x - 21, y - 13
            d2 = dx * dx + dy * dy
            if d2 <= 25:
                if d2 > 18:
                    c = LAMP_HALO
                elif d2 > 10:
                    c = LAMP_OUT
                elif d2 > 4:
                    c = LAMP_MID
                elif d2 > 2:
                    c = LAMP_DIM
                elif d2 > 0:
                    c = LAMP_CORE
                else:
                    c = LAMP_HI
                put(a, x, y, c)
    return a


# ---------------------------------------------------------------- decor_02: guardrail segment (top view)
def street_decor_02():
    a = new_canvas()
    # drop shadow (down-right)
    rect(a, 6, 20, 29, 22, DEEP)
    # rail bar (x 4..27, y 13..18)
    rect(a, 4, 13, 27, 18, DEEP)
    for y in range(14, 18):
        for x in range(5, 27):
            if y == 14:
                c = RAIL_L
            elif y == 17:
                c = RAIL_D
            elif y in (15, 16) and (x + y) % 6 < 2:
                c = REFLECT_Y
            else:
                c = RAIL
            put(a, x, y, c)
    # posts / end caps at both ends
    for px0 in (3, 24):
        rect(a, px0, 10, px0 + 4, 21, DEEP)
        rect(a, px0 + 1, 11, px0 + 3, 20, POLE)
        for y in range(11, 20):
            put(a, px0 + 1, y, POLE_L)
            put(a, px0 + 3, y, POLE_D)
        put(a, px0 + 2, 12, REFLECT_C)
        put(a, px0 + 2, 13, REFLECT_C)
        put(a, px0 + 2, 19, CYAN_DD)
    return a


TILES = {
    "tile_street_floor_01.png": (street_floor_01, "floor"),
    "tile_street_floor_02.png": (street_floor_02, "floor"),
    "tile_street_wall_01.png": (street_wall_01, "wall"),
    "tile_street_decor_01.png": (street_decor_01, "decor"),
    "tile_street_decor_02.png": (street_decor_02, "decor"),
}


def check_common(name, a):
    assert a.shape == (32, 32, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255][:, :3]
    assert len(opaque) > 0, (name, "empty")
    colors = len(set(map(tuple, opaque)))
    assert MIN_COLORS <= colors <= MAX_COLORS, (name, "colors out of range", colors)
    return opaque, colors


def check_tile(name, a, kind):
    opaque, colors = check_common(name, a)
    mean, neon = tile_metrics(a)
    alpha = a[:, :, 3]
    info = {"colors": colors, "mean": mean, "neon": neon, "opaque_px": int(len(opaque))}
    if kind in ("floor", "wall"):
        assert np.all(alpha == 255), (name, "not 100% opaque")
        assert np.array_equal(a[:, 31, :], a[:, 0, :]), (name, "left/right wrap mismatch")
        assert np.array_equal(a[31, :, :], a[0, :, :]), (name, "top/bottom wrap mismatch")
    else:
        ys, xs = np.where(alpha == 255)
        margins = (int(xs.min()), int(ys.min()), 31 - int(xs.max()), 31 - int(ys.max()))
        assert min(margins) >= 1, (name, "safe margin", margins)
        info["margins"] = margins
    if kind == "floor":
        assert neon <= NEON_PCT_MAX, (name, "floor neon > 20%", neon)
    elif kind == "wall":
        assert WALL_MEAN_MIN <= mean < WALL_MEAN_MAX, (name, "wall mean out of 24.0-25.1", mean)
    else:
        assert mean <= DECOR_MEAN_MAX, (name, "decor mean > 18", mean)
        assert neon <= NEON_PCT_MAX, (name, "decor neon > 20%", neon)
    return info


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    built = {}
    for name, (fn, kind) in TILES.items():
        a = fn()
        built[name] = (a, kind)

    # wall must also beat every floor mean (street + subway floors read from disk when present)
    floor_means = [tile_metrics(built[n][0])[0] for n in built if built[n][1] == "floor"]
    for subway_floor in ("tile_subway_floor_01.png", "tile_subway_floor_02.png"):
        p = OUT_DIR / subway_floor
        if p.exists():
            floor_means.append(tile_metrics(np.array(Image.open(p).convert("RGBA")))[0])
    floor_max = max(floor_means)
    for name, (a, kind) in built.items():
        info = check_tile(name, a, kind)
        if kind == "wall":
            assert info["mean"] > floor_max, (name, "wall mean <= floor_max", info["mean"], floor_max)
        path = OUT_DIR / name
        Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
        tail = " margins=%s" % (info["margins"],) if "margins" in info else ""
        print("%s size=32x32 kind=%s colors=%d mean=%.2f neon=%.1f%%%s"
              % (name, kind, info["colors"], info["mean"], info["neon"], tail))
    print("floor_max_mean= %.2f" % floor_max)
    print("street_tiles_written= 5")


if __name__ == "__main__":
    main()
