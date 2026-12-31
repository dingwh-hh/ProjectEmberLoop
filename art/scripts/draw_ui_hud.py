# -*- coding: utf-8 -*-
"""IT-004 S4: HUD UI sprites (plan 1 "Cold Cyan Craft", 10-color palette).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_ui_qwen.py）

Regenerates (same names / paths / canvases):
  client/Art/Sprites/UI/ui_hud_bar_frame.png       128x16  3-slice L5 / R12
  client/Art/Sprites/UI/ui_hud_bar_fill_hp.png      64x8   column-flat fill
  client/Art/Sprites/UI/ui_hud_bar_fill_xp.png      64x8   4 x 16 px segments
  client/Art/Sprites/UI/ui_hud_boss_bar_frame.png  160x16  1:1 frame
  client/Art/Sprites/UI/ui_hud_boss_bar_fill.png    64x8   column-flat fill

Spec: docs/design/roguelike-assets.md 1.0.0 §9.2 / §9.3.1 / §9.3.2 / §12.1 AC-A18,
      art/ART.md 3.5.0 §3.1 / §4.1.1 / §6.2.
Pure PIL/numpy, deterministic, hard edges, binary alpha, no text.
Run from repo root: python art/scripts/draw_ui_hud.py
"""
from hashlib import md5
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "UI"

PALETTE = {
    "#0a0e14", "#141b25", "#1d2836", "#24313f", "#4fd6de",
    "#7d95a8", "#e3c98f", "#e6eef3", "#39ff88", "#ff3b5c",
}


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


BG = C("#0a0e14")      # 底（最深）
PANEL = C("#141b25")   # 面 1
HAIR = C("#24313f")    # 描边 2 / 细线
ACCENT = C("#4fd6de")  # 主强调（青）
ACCENT2 = C("#7d95a8") # 次强调 / 顶 1 px 高光 / 刻度
WARM = C("#e3c98f")    # 暖点缀 / Boss 描边与填充
TEXT = C("#e6eef3")    # 文字主 / 填充条顶部 1 px 高光
RED = C("#ff3b5c")     # HP 填充


def new_canvas(w, h):
    return np.zeros((h, w, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = c


def rect(a, x0, y0, x1, y1, c):
    """Inclusive integer rectangle."""
    a[y0:y1 + 1, x0:x1 + 1] = c


def chamfer_rect(a, x0, y0, x1, y1, c):
    """Filled rectangle with 1 px chamfered corners (4 corner pixels left transparent)."""
    rect(a, x0 + 1, y0, x1 - 1, y0, c)
    rect(a, x0, y0 + 1, x1, y1 - 1, c)
    rect(a, x0 + 1, y1, x1 - 1, y1, c)


def diamond(a, cx, cy, r, c):
    for dy in range(-r, r + 1):
        w = r - abs(dy)
        rect(a, cx - w, cy + dy, cx + w, cy + dy, c)


# ---------------------------------------------------------------- HUD bar frame (128x16)
def build_hud_bar_frame():
    """3-slice horizontal: left cap 5 px (x 0..4), right cap 12 px (x 116..127).

    Vertical profile (16 rows):
      0 stroke #4fd6de | 1 dark #0a0e14 | 2 top highlight #7d95a8 |
      3 face #141b25 | 4..10 inner cavity (7 px, #0a0e14) | 11..13 face |
      14 dark #0a0e14 | 15 stroke #4fd6de
    Right cap holds 3 tick marks (1 x 6 px, #7d95a8) at x = 118 / 121 / 124.
    """
    w, h = 128, 16
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, w - 1, h - 1, ACCENT)   # 1 px outer stroke, 1 px chamfered corners
    rect(a, 1, 1, w - 2, h - 2, BG)               # 1 px dark line
    rect(a, 2, 2, w - 3, h - 3, PANEL)            # face
    rect(a, 5, 2, 115, 2, ACCENT2)                # top 1 px highlight (middle section)
    rect(a, 5, 4, 115, 10, BG)                    # inner cavity 111 x 7 (slot x+5, y+4)
    for tx in (118, 121, 124):                    # right cap: 3 tick marks
        rect(a, tx, 5, tx, 10, ACCENT2)
    return a


# ---------------------------------------------------------------- fills (64x8)
def build_fill_hp():
    """Rows: 0 #e6eef3, 1..5 #ff3b5c, 6 #0a0e14, 7 #0a0e14 (row 7 cropped when drawn)."""
    w, h = 64, 8
    a = new_canvas(w, h)
    rect(a, 0, 0, w - 1, 0, TEXT)
    rect(a, 0, 1, w - 1, 5, RED)
    rect(a, 0, 6, w - 1, 7, BG)
    return a


def build_fill_xp():
    """4 equal 16 px segments; last column of each segment (x 15/31/47/63) is a 1 px dark separator."""
    w, h = 64, 8
    a = new_canvas(w, h)
    rect(a, 0, 0, w - 1, 0, TEXT)
    rect(a, 0, 1, w - 1, 5, ACCENT)
    rect(a, 0, 6, w - 1, 7, BG)
    for k in range(4):
        rect(a, 16 * k + 15, 1, 16 * k + 15, 5, BG)
    return a


def build_boss_bar_fill():
    """Rows: 0 #e6eef3, 1..5 #e3c98f, 6 #0a0e14, 7 #0a0e14 (row 7 cropped when drawn)."""
    w, h = 64, 8
    a = new_canvas(w, h)
    rect(a, 0, 0, w - 1, 0, TEXT)
    rect(a, 0, 1, w - 1, 5, WARM)
    rect(a, 0, 6, w - 1, 7, BG)
    return a


# ---------------------------------------------------------------- boss bar frame (160x16, 1:1)
def build_boss_bar_frame():
    """1:1 frame; border L14 T4 R14 B5 -> inner cavity (14, 4, 132, 7).

    Warm stroke #e3c98f + top highlight #7d95a8 + 5x5 warm diamonds at both ends.
    """
    w, h = 160, 16
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, w - 1, h - 1, WARM)     # 1 px warm outer stroke, 1 px chamfered corners
    rect(a, 1, 1, w - 2, h - 2, BG)               # 1 px dark line
    rect(a, 2, 2, w - 3, h - 3, PANEL)            # face
    rect(a, 4, 2, w - 5, 2, ACCENT2)              # top 1 px highlight
    rect(a, 14, 4, 145, 10, BG)                   # inner cavity 132 x 7 (L14 T4 R14 B5)
    diamond(a, 6, 8, 2, WARM)                     # 5x5 diamond, left end
    diamond(a, w - 7, 8, 2, WARM)                 # 5x5 diamond, right end
    return a


# ---------------------------------------------------------------- checks
def check_common(name, a, w, h, chamfer):
    assert a.shape == (h, w, 4), (name, "shape", a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    assert (alpha == 255).any(), (name, "empty")
    opaque = a[alpha == 255][:, :3]
    colors = {tuple(int(v) for v in c) for c in opaque}
    assert len(colors) <= 10, (name, "unique colors > 10", len(colors))
    hexes = {"#%02x%02x%02x" % c for c in colors}
    assert hexes <= PALETTE, (name, "off-palette colors", sorted(hexes - PALETTE))
    if chamfer:
        transparent = {(x, y) for y in range(h) for x in range(w) if alpha[y, x] == 0}
        corners = {(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)}
        assert transparent == corners, (name, "chamfer mismatch", sorted(transparent ^ corners)[:8])
    else:
        # Fill strips sit inside the bar cavity; AC-A18 requires every column identical,
        # so fills are fully opaque (no corner chamfer).
        assert (alpha == 255).all(), (name, "fill must be fully opaque")
    return colors


def check_mid_columns(name, a, x0, x1, y0, y1):
    cols = {a[y0:y1 + 1, x, :].tobytes() for x in range(x0, x1 + 1)}
    assert len(cols) == 1, (name, "middle columns not identical", len(cols))


def check_mid_rows(name, a, x0, x1, y0, y1):
    rows = {a[y, x0:x1 + 1, :].tobytes() for y in range(y0, y1 + 1)}
    assert len(rows) == 1, (name, "middle rows not identical", len(rows))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        ("ui_hud_bar_frame", build_hud_bar_frame(), (128, 16), True),
        ("ui_hud_bar_fill_hp", build_fill_hp(), (64, 8), False),
        ("ui_hud_bar_fill_xp", build_fill_xp(), (64, 8), False),
        ("ui_hud_boss_bar_frame", build_boss_bar_frame(), (160, 16), True),
        ("ui_hud_boss_bar_fill", build_boss_bar_fill(), (64, 8), False),
    ]
    for name, a, (w, h), chamfer in items:
        colors = check_common(name, a, w, h, chamfer)
        if name == "ui_hud_bar_frame":
            # 3-slice: middle columns x 5..115 identical (full height 0..15)
            check_mid_columns(name, a, 5, 115, 0, 15)
        elif name == "ui_hud_bar_fill_xp":
            # each 16 px segment: body columns 16k..16k+14 identical (separator = 16k+15)
            for k in range(4):
                check_mid_columns(name, a, 16 * k, 16 * k + 14, 0, 7)
        elif name in ("ui_hud_bar_fill_hp", "ui_hud_boss_bar_fill"):
            check_mid_columns(name, a, 0, 63, 0, 7)
        out = OUT_DIR / (name + ".png")
        Image.fromarray(a, "RGBA").save(out, format="PNG", optimize=False)
        dig = md5(out.read_bytes()).hexdigest()
        print("%s.png size=%dx%d colors=%d alpha=binary md5=%s" % (name, w, h, len(colors), dig))


if __name__ == "__main__":
    main()
