# -*- coding: utf-8 -*-
"""IT-002 A2: chapter themed doors (64x64, top-down 90deg, right-wall door).

Generates 4 PNGs into client/Art/Sprites/Doors/:
  door_street_closed.png, door_street_open.png,
  door_subway_closed.png, door_subway_open.png

Spec: art/ART.md 3.0.0 §2.6 / §3 / §4.1 / §6.2, docs/design/roguelike-assets.md 0.8.3.
Pure PIL/numpy, deterministic (same input -> same bytes), binary alpha, no text.
Door centre anchor (32, 32) aligns with rooms[].exit (right wall, opening faces west).
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Doors"


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Neon palette (art/ART.md §4.1 + derived dark/light shades, same family as Tiles/)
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
RED = C("#ff3b5c")
RED_D = C("#a01a35")
RED_L = C("#ff8a9a")
GREEN = C("#39ff88")
GREEN_D = C("#1a9950")
GREEN_L = C("#a8ffcf")


def new_canvas(w=64, h=64):
    return np.zeros((h, w, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def rect(a, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(a, x, y, c)


# ---------------------------------------------------------------- frame (shared by closed/open)
# Outer frame rect x,y in [4,59]; rings from outside in:
#   d=0 deep outline, d=1 theme dark, d=2..3 theme main (+ secondary accents), d=4 status inner rim
# Interior cavity: x,y in [9,54].
FX0, FY0, FX1, FY1 = 4, 4, 59, 59


def draw_frame(a, theme, status):
    if theme == "street":
        ring1 = MAG_D
        main, sec, sec_d = MAG, CYAN, CYAN_D
        hi, notch = MAG_L, MAG_DD
    else:
        ring1 = PURP_D
        main, sec, sec_d = CYAN, PURP, PURP_D
        hi, notch = CYAN_L, PURP_D

    for y in range(FY0, FY1 + 1):
        for x in range(FX0, FX1 + 1):
            dx = x - FX0
            dy = y - FY0
            d = min(dx, dy, (FX1 - FX0) - dx, (FY1 - FY0) - dy)
            if d == 0:
                c = DEEP
            elif d == 1:
                c = ring1
            elif d == 4:
                c = status
            else:  # d in (2, 3)
                on_h = (dy == d) or ((FY1 - FY0) - dy == d)  # top / bottom bar
                on_v = (dx == d) or ((FX1 - FX0) - dx == d)  # left / right bar
                if on_h and on_v:
                    # corner bracket: 1 px highlight dot at the very corner
                    c = hi if (d == 2) else main
                elif on_h:
                    if 22 <= x <= 41:
                        c = sec if d == 2 else sec_d
                    else:
                        c = main
                        if theme == "street" and d == 3 and x % 8 == 0:
                            c = notch  # iron-grate tick
                else:
                    if 22 <= y <= 41:
                        c = sec if d == 2 else sec_d
                    else:
                        c = main
                        if theme == "street" and d == 3 and y % 8 == 0:
                            c = notch
            put(a, x, y, c)


# ---------------------------------------------------------------- interiors
def _lock_bar(a):
    """Red energy/lock bar across the doorway (closed state)."""
    for x in range(11, 53):
        put(a, x, 30, RED_D)
        put(a, x, 31, RED)
        put(a, x, 32, RED)
        put(a, x, 33, RED_D)
    # centre emitter block
    rect(a, 28, 28, 35, 35, RED_D)
    rect(a, 29, 29, 34, 34, RED)
    rect(a, 30, 30, 33, 33, RED_L)
    rect(a, 31, 31, 32, 32, RED)


def _hazard_band(a, y0, y1):
    """Diagonal red/dark warning stripes."""
    for y in range(y0, y1 + 1):
        for x in range(9, 55):
            v = (x + y) % 6
            c = RED_D if v == 0 else (RED if v < 4 else DEEP)
            put(a, x, y, c)


def _green_side_bands(a, y0, y1):
    for y in range(y0, y1 + 1):
        put(a, 9, y, GREEN)
        put(a, 10, y, GREEN_D)
        put(a, 53, y, GREEN_D)
        put(a, 54, y, GREEN_D)


def _floor_recess(a, y0, y1):
    for y in range(y0, y1 + 1):
        for x in range(9, 55):
            seam = (x in (20, 32, 44)) or (y in (26, 37, 48) or y == 31)
            put(a, x, y, DARK if seam else DEEP)


def interior_street_closed(a):
    # horizontal roller-shutter slats
    for y in range(9, 55):
        ry = (y - 9) % 4
        c = (MID2, MID, DARK, DEEP)[ry]
        for x in range(9, 55):
            put(a, x, y, c)
    # side guide rails
    for y in range(9, 55):
        put(a, 9, y, MAG_DD)
        put(a, 10, y, MAG_D)
        put(a, 53, y, MAG_D)
        put(a, 54, y, MAG_DD)
    # warning stripes top / bottom
    _hazard_band(a, 9, 12)
    _hazard_band(a, 51, 54)
    # barrier / lock bar
    _lock_bar(a)


def interior_street_open(a):
    # open floor recess
    _floor_recess(a, 16, 54)
    # retracted roller shutter roll at the north side (y 9..14)
    roll = {9: DEEP, 10: MID, 11: MID2, 12: MID, 13: DARK, 14: MAG_DD}
    for y in range(9, 15):
        for x in range(9, 55):
            put(a, x, y, roll[y])
    # roll end caps
    for cx0 in (9, 52):
        rect(a, cx0, 9, cx0 + 2, 14, DEEP)
        rect(a, cx0, 10, cx0 + 2, 13, MAG_D)
        put(a, cx0 + 1, 10, MAG_L)
        put(a, cx0 + 1, 13, MAG_DD)
    # green glow bands along both inner sides
    _green_side_bands(a, 16, 54)
    # green floor light strip
    for x in range(12, 52):
        put(a, x, 42, GREEN if ((x - 12) % 6) < 3 else GREEN_D)
    put(a, 12, 42, GREEN_L)
    put(a, 51, 42, GREEN_L)


def interior_subway_closed(a):
    # base + two sliding screen-door panels
    for y in range(9, 55):
        for x in range(9, 55):
            put(a, x, y, DARK)
    for (px0, px1) in ((10, 30), (33, 53)):
        # panel 1 px purple frame
        for x in range(px0, px1 + 1):
            put(a, x, 10, PURP_D)
            put(a, x, 53, PURP_D)
        for y in range(10, 54):
            put(a, px0, y, PURP_D)
            put(a, px1, y, PURP_D)
        # vertical ribs
        for y in range(11, 53):
            for x in range(px0 + 1, px1):
                r = (x - px0) % 5
                if r == 0:
                    put(a, x, y, MID)
                elif r == 1:
                    put(a, x, y, MID2)
        # glass strip near the top
        for x in range(px0 + 1, px1):
            put(a, x, 15, CYAN_D)
            put(a, x, 16, CYAN_DD)
            put(a, x, 17, CYAN_DD)
        # purple bolts
        for (bx, by) in ((px0 + 2, 23), (px1 - 2, 23), (px0 + 2, 40), (px1 - 2, 40)):
            put(a, bx, by, PURP_L)
    # red energy seam between the two panels
    for y in range(11, 53):
        put(a, 31, y, RED if y % 5 == 2 else RED_D)
        put(a, 32, y, RED_L if y % 5 == 2 else RED)
    put(a, 31, 11, DEEP)
    put(a, 32, 11, DEEP)
    # warning stripes top / bottom
    _hazard_band(a, 9, 11)
    _hazard_band(a, 52, 54)


def interior_subway_open(a):
    # open floor recess
    _floor_recess(a, 15, 48)
    # retracted panels: narrow stacks at north (y 9..14) and south (y 49..54)
    north = {9: PURP_D, 10: MID2, 11: MID, 12: MID, 13: MID2, 14: CYAN}
    south = {49: CYAN, 50: MID2, 51: MID, 52: MID, 53: MID2, 54: PURP_D}
    for y in range(9, 15):
        for x in range(9, 55):
            c = north[y]
            if y == 14 and x % 6 == 0:
                c = CYAN_D  # dashed light band edge
            put(a, x, y, c)
    for y in range(49, 55):
        for x in range(9, 55):
            c = south[y]
            if y == 49 and x % 6 == 0:
                c = CYAN_D
            put(a, x, y, c)
    # green glow bands along both inner sides
    _green_side_bands(a, 15, 48)
    # green floor light strip
    for x in range(12, 52):
        put(a, x, 33, GREEN if ((x - 12) % 6) < 3 else GREEN_D)
    put(a, 12, 33, GREEN_L)
    put(a, 51, 33, GREEN_L)


# ---------------------------------------------------------------- build / verify
THEMES = {
    "street": {"closed": interior_street_closed, "open": interior_street_open},
    "subway": {"closed": interior_subway_closed, "open": interior_subway_open},
}
STATUS_COLOR = {"closed": RED, "open": GREEN}


def build_door(theme, state):
    a = new_canvas()
    draw_frame(a, theme, STATUS_COLOR[state])
    THEMES[theme][state](a)
    return a


def check_door(name, a):
    assert a.shape == (64, 64, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255]
    assert len(opaque) > 0, (name, "empty")
    assert len(set(map(tuple, opaque[:, :3]))) <= 16, (name, "too many colors")
    ys, xs = np.where(alpha == 255)
    margins = (int(xs.min()), int(ys.min()), 63 - int(xs.max()), 63 - int(ys.max()))
    assert min(margins) >= 1, (name, "safe margin", margins)
    return margins


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = {}
    for theme in ("street", "subway"):
        for state in ("closed", "open"):
            a = build_door(theme, state)
            name = "door_%s_%s.png" % (theme, state)
            margins = check_door(name, a)
            path = OUT_DIR / name
            Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=False)
            opaque = a[a[:, :, 3] == 255][:, :3]
            colors = len(set(map(tuple, opaque)))
            frames[(theme, state)] = a
            print("%s size=64x64 colors=%d margins=%s" % (name, colors, margins))
    # same-theme closed/open must share the identical frame geometry (d <= 3);
    # only the d == 4 inner rim changes with the status colour (red / green).
    for theme in ("street", "subway"):
        ca = frames[(theme, "closed")]
        oa = frames[(theme, "open")]
        diff = 0
        rim_bad = 0
        for y in range(FY0, FY1 + 1):
            for x in range(FX0, FX1 + 1):
                d = min(x - FX0, y - FY0, (FX1 - FX0) - (x - FX0), (FY1 - FY0) - (y - FY0))
                if d <= 3 and not np.array_equal(ca[y, x], oa[y, x]):
                    diff += 1
                if d == 4:
                    if tuple(int(v) for v in ca[y, x]) != (*RED, 255):
                        rim_bad += 1
                    if tuple(int(v) for v in oa[y, x]) != (*GREEN, 255):
                        rim_bad += 1
        assert diff == 0, (theme, "frame geometry differs between closed/open", diff)
        assert rim_bad == 0, (theme, "inner rim status colour wrong", rim_bad)
        print("frame_align_%s= ok" % theme)
    print("doors_written= 4")


if __name__ == "__main__":
    main()
