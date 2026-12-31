# -*- coding: utf-8 -*-
"""IT-003 scene redo: chapter themed doors — 32x64 top-down T1 double sliding doors.
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_doors_qwen.py）

Generates 4 PNGs into client/Art/Sprites/Doors/:
  door_street_closed.png, door_street_open.png,
  door_subway_closed.png, door_subway_open.png

Spec: art/ART.md 3.3.0 §2.6 / §3 / §4.3 / §6.2, docs/design/roguelike-assets.md 0.8.0 §8.3.
Top-down 90deg view; canvas 32x64 (w x h = 1 x 2 tiles); right-wall door, top-left corner (0, 0)
aligns to (exit.x + 28, exit.y - 32) -> occupies the full right wall band x 928..959, y 238..301
for exit = (900, 270). Fully opaque (transparent border 0 px <= 1 px), x = 31 is the outer wall edge.
Door type: T1 double sliding door — two 8 px thick metal panels (x 12..19) + centre seam + handle
grooves + guide rails (x 2..4 / 27..29) + door posts (y 3..6 / 57..60).
  closed: panels closed (y 7..31 / 32..56) + inner-side neon red status strip #ff3b5c (x 0..2, y 28..35);
  open  : panels retracted to both ends (y 7..16 / 47..56), doorway exposed (y 17..46) + neon green
          status strip #39ff88 (x 0..2, y 28..35).
Theme accent: street #4fd6de; subway #00f0ff + #9d4edd. Same frame pixels for closed/open of a theme
(only panel pixels and the status strip change -> switchable in place).
RGBA, binary alpha, non-empty, colors 8-16 (opaque only), deterministic (same bytes every run), no text.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Doors"

W, H = 32, 64


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def mix(c1, c2, t):
    a = C(c1) if isinstance(c1, str) else c1
    b = C(c2) if isinstance(c2, str) else c2
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# A "clean night city" palette (scene_street_01.png) + neon semantic colours (art/ART.md §4.1)
FLOOR = C("#1c2433")
ROOF_DARK = C("#232c3e")
METAL = C("#5a6678")
METAL_DARK = C("#3a4354")
METAL_HI = C("#7a889c")
PANEL_L = C("#4f5c72")
PANEL_R = C("#465267")
RED = C("#ff3b5c")
GREEN = C("#39ff88")
ACCENT = {"street": C("#4fd6de"), "subway": C("#00f0ff")}
ACCENT2 = {"street": mix(C("#4fd6de"), (255, 255, 255), 0.35), "subway": C("#9d4edd")}
STATUS = {"closed": RED, "open": GREEN}

BASE = mix(FLOOR, ROOF_DARK, 0.55)      # wall-band backing plate
VOID = mix(FLOOR, (0, 0, 0), 0.35)      # exposed doorway floor (dark recess)

# panels / aperture (x 12..19 = 8 px thick metal panels)
AP_X0, AP_X1 = 12, 19
AP_Y0, AP_Y1 = 7, 56
PANEL_TOP_CLOSED = (7, 31)
PANEL_BOT_CLOSED = (32, 56)
PANEL_TOP_OPEN = (7, 16)                # retracted 10 px visible at the north end
PANEL_BOT_OPEN = (47, 56)               # retracted 10 px visible at the south end
DOORWAY_OPEN = (17, 46)                 # exposed opening in the open state
STATUS_X0, STATUS_X1 = 0, 2
STATUS_CORE_Y = (28, 35)
STATUS_HALO_Y = (26, 37)


def new_canvas():
    return np.zeros((H, W, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def rect(a, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(a, x, y, c)


# ---------------------------------------------------------------- shared frame (closed / open identical)
def draw_frame(a, theme, status):
    accent = ACCENT[theme]
    accent2 = ACCENT2[theme]
    accent_dim = mix(accent, ROOF_DARK, 0.35)
    status_dim = mix(status, ROOF_DARK, 0.5)

    # wall-band backing plate (fully opaque; fills the 32x64 right-wall slot)
    rect(a, 0, 0, 31, 63, BASE)
    # top / bottom end frames
    rect(a, 0, 0, 31, 1, METAL)
    rect(a, 0, 2, 31, 2, METAL_DARK)
    rect(a, 0, 61, 31, 61, METAL_DARK)
    rect(a, 0, 62, 31, 63, METAL)
    # vertical guide rails: room side x 2..4, outer side x 27..29
    rect(a, 2, 3, 4, 60, METAL_DARK)
    rect(a, 3, 3, 3, 60, METAL_HI)
    rect(a, 27, 3, 29, 60, METAL_DARK)
    rect(a, 28, 3, 28, 60, METAL_HI)
    # room-facing accent line x = 1 (theme accent, dimmed)
    rect(a, 1, 4, 1, 59, accent_dim)
    # door posts (门垛) at both ends of the aperture, x 5..26
    rect(a, 5, 3, 26, 6, METAL)
    rect(a, 5, 3, 26, 3, METAL_HI)
    rect(a, 10, 5, 21, 5, accent)
    rect(a, 10, 6, 21, 6, accent2)
    rect(a, 5, 57, 26, 60, METAL)
    rect(a, 10, 57, 21, 57, accent2)
    rect(a, 10, 58, 21, 58, accent)
    rect(a, 5, 59, 26, 59, METAL_DARK)
    rect(a, 5, 60, 26, 60, METAL_DARK)
    # aperture jambs
    rect(a, 11, AP_Y0, 11, AP_Y1, METAL_DARK)
    rect(a, 20, AP_Y0, 20, AP_Y1, METAL_DARK)
    # inner-side status light strip: dim halo + neon core (x 0..2, y 28..35)
    rect(a, STATUS_X0, STATUS_HALO_Y[0], STATUS_X1, STATUS_HALO_Y[1], status_dim)
    rect(a, STATUS_X0, STATUS_CORE_Y[0], STATUS_X1, STATUS_CORE_Y[1], status)


# ---------------------------------------------------------------- door panels / doorway
def draw_panel(a, y0, y1, body):
    """8 px thick metal panel (x 12..19) with lit room-side edge and shaded outer edge."""
    rect(a, AP_X0, y0, AP_X1, y1, body)
    rect(a, AP_X0, y0, AP_X0, y1, METAL_HI)
    rect(a, AP_X1, y0, AP_X1, y1, METAL_DARK)
    rect(a, AP_X0 + 1, y0, AP_X1 - 1, y0, METAL_DARK)
    rect(a, AP_X0 + 1, y1, AP_X1 - 1, y1, METAL_DARK)


def interior_closed(a, theme):
    draw_panel(a, PANEL_TOP_CLOSED[0], PANEL_TOP_CLOSED[1], PANEL_L)
    draw_panel(a, PANEL_BOT_CLOSED[0], PANEL_BOT_CLOSED[1], PANEL_R)
    rect(a, 13, 31, 18, 32, METAL_DARK)          # centre seam between the two panels
    rect(a, 15, 25, 16, 28, METAL_DARK)          # handle groove (top panel)
    rect(a, 15, 35, 16, 38, METAL_DARK)          # handle groove (bottom panel)


def interior_open(a, theme):
    status = STATUS["open"]
    y0, y1 = DOORWAY_OPEN
    rect(a, AP_X0, y0, AP_X1, y1, VOID)          # exposed doorway floor recess
    rect(a, AP_X0, y0, AP_X0, y1, METAL_DARK)    # empty room-side guide track
    rect(a, AP_X1, y0, AP_X1, y1, METAL_DARK)    # empty outer-side guide track
    rect(a, 13, 24, 18, 24, BASE)                # floor seams across the opening
    rect(a, 13, 40, 18, 40, BASE)
    rect(a, 13, 31, 18, 32, mix(status, VOID, 0.55))  # lit green threshold strip
    draw_panel(a, PANEL_TOP_OPEN[0], PANEL_TOP_OPEN[1], PANEL_L)
    draw_panel(a, PANEL_BOT_OPEN[0], PANEL_BOT_OPEN[1], PANEL_R)
    rect(a, 15, 13, 16, 15, METAL_DARK)          # handle groove on retracted top panel
    rect(a, 15, 48, 16, 50, METAL_DARK)          # handle groove on retracted bottom panel


INTERIORS = {
    "street": {"closed": interior_closed, "open": interior_open},
    "subway": {"closed": interior_closed, "open": interior_open},
}


def build_door(theme, state):
    a = new_canvas()
    draw_frame(a, theme, STATUS[state])
    INTERIORS[theme][state](a, theme)
    return a


def check_door(name, a):
    assert a.shape == (H, W, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255]
    assert len(opaque) > 0, (name, "empty")
    colors = set(map(tuple, opaque[:, :3]))
    assert 8 <= len(colors) <= 16, (name, "colors out of 8-16", len(colors))
    ys, xs = np.where(alpha == 255)
    margins = (int(xs.min()), int(ys.min()), W - 1 - int(xs.max()), H - 1 - int(ys.max()))
    assert max(margins) <= 1, (name, "transparent border must be <= 1 px on all sides", margins)
    assert np.all(alpha[:, 31] == 255), (name, "outer edge x = 31 must be opaque")
    return len(colors), margins


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = {}
    for theme in ("street", "subway"):
        for state in ("closed", "open"):
            a = build_door(theme, state)
            name = "door_%s_%s.png" % (theme, state)
            colors, margins = check_door(name, a)
            Image.fromarray(a, "RGBA").save(OUT_DIR / name, format="PNG", optimize=False)
            frames[(theme, state)] = a
            print("%s size=%dx%d colors=%d margins=%s" % (name, W, H, colors, margins))

    # same-theme closed/open share identical frame pixels; only the aperture (panels / doorway)
    # and the status strip change -> the two states are switchable in place.
    for theme in ("street", "subway"):
        ca, oa = frames[(theme, "closed")], frames[(theme, "open")]
        for y in range(H):
            for x in range(W):
                if AP_X0 <= x <= AP_X1 and AP_Y0 <= y <= AP_Y1:
                    continue
                if STATUS_X0 <= x <= STATUS_X1 and STATUS_HALO_Y[0] <= y <= STATUS_HALO_Y[1]:
                    continue
                assert np.array_equal(ca[y, x], oa[y, x]), (theme, "frame differs", x, y)
        assert np.all(ca[STATUS_CORE_Y[0]:STATUS_CORE_Y[1] + 1, STATUS_X0:STATUS_X1 + 1, :3] == RED), \
            (theme, "closed status strip must be #ff3b5c")
        assert np.all(oa[STATUS_CORE_Y[0]:STATUS_CORE_Y[1] + 1, STATUS_X0:STATUS_X1 + 1, :3] == GREEN), \
            (theme, "open status strip must be #39ff88")
        cols = set(map(tuple, ca[ca[:, :, 3] == 255][:, :3]))
        assert ACCENT[theme] in cols and ACCENT2[theme] in cols, (theme, "theme accent missing")
        print("door_frame_align_%s= ok" % theme)
    print("doors_written= 4")


if __name__ == "__main__":
    main()
