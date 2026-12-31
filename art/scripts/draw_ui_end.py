# -*- coding: utf-8 -*-
"""IT-004 S4: end-page UI sprites (plan 1 "Cold Cyan Craft", 10-color palette).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_ui_qwen.py）

Regenerates (same names / paths / canvases):
  client/Art/Sprites/UI/ui_end_panel.png           128x96  9-slice L16 T16 R16 B40
  client/Art/Sprites/UI/ui_end_banner_victory.png  128x32  3-slice caps L8 / R8
  client/Art/Sprites/UI/ui_end_banner_defeat.png   128x32  3-slice caps L8 / R8

Spec: docs/design/roguelike-assets.md 1.0.0 §9.2 / §9.3.1 / §9.3.5 / §12.1 AC-A18,
      art/ART.md 3.5.0 §3.1 / §4.1.1 / §6.2.
Pure PIL/numpy, deterministic, hard edges, binary alpha, no text.
Run from repo root: python art/scripts/draw_ui_end.py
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
ACCENT2 = C("#7d95a8") # 顶 1 px 高光
GREEN = C("#39ff88")   # 语义绿（胜利）
RED = C("#ff3b5c")     # 语义红（失败）


def new_canvas(w, h):
    return np.zeros((h, w, 4), dtype=np.uint8)


def rect(a, x0, y0, x1, y1, c):
    """Inclusive integer rectangle."""
    a[y0:y1 + 1, x0:x1 + 1] = c


def chamfer_rect(a, x0, y0, x1, y1, c):
    """Filled rectangle with 1 px chamfered corners (4 corner pixels left transparent)."""
    rect(a, x0 + 1, y0, x1 - 1, y0, c)
    rect(a, x0, y0 + 1, x1, y1 - 1, c)
    rect(a, x0 + 1, y1, x1 - 1, y1, c)


def corner_brackets(a, x0, y0, x1, y1, length, c):
    """L-shaped corner brackets, arm length `length`, at the 4 corners of (x0,y0)-(x1,y1)."""
    l = length - 1
    for bx, by, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        rect(a, min(bx, bx + dx * l), by, max(bx, bx + dx * l), by, c)
        rect(a, bx, min(by, by + dy * l), bx, max(by, by + dy * l), c)


# ---------------------------------------------------------------- end panel (128x96)
def build_end_panel():
    """9-slice margins L16 T16 R16 B40.

    Top cap 16 rows / middle 40 rows (flat face #141b25) / bottom cap 40 rows
    (1:1, contains the bottom 32 px decorative band zone at rows 64..95).
    Frame: outer stroke #4fd6de + 1 px dark #0a0e14 + face #141b25 +
    top 1 px highlight #7d95a8 + inset-4 hairline #24313f + 6 px L brackets #4fd6de.
    Band body: (4, 64)-(123, 91) 28 px tall -> row 64 hairline #24313f, rows 65..91 #0a0e14.
    """
    w, h = 128, 96
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, w - 1, h - 1, ACCENT)   # 1 px outer stroke, 1 px chamfered corners
    rect(a, 1, 1, w - 2, h - 2, BG)               # 1 px dark line
    rect(a, 2, 2, w - 3, h - 3, PANEL)            # face
    rect(a, 8, 2, w - 9, 2, ACCENT2)              # top 1 px highlight
    # inset 4 hairline (rect outline)
    rect(a, 4, 4, w - 5, 4, HAIR)
    rect(a, 4, h - 5, w - 5, h - 5, HAIR)
    rect(a, 4, 4, 4, h - 5, HAIR)
    rect(a, w - 5, 4, w - 5, h - 5, HAIR)
    # bottom 32 px decorative band zone (texture rows 64..95): band body rows 64..91
    rect(a, 4, 64, w - 5, 91, BG)                 # dark band body
    rect(a, 4, 64, w - 5, 64, HAIR)               # band top 1 px hairline
    corner_brackets(a, 4, 4, w - 5, h - 5, 6, ACCENT)
    return a


# ---------------------------------------------------------------- end banners (128x32)
def build_banner(col):
    """3-slice horizontal: left cap 8 px (x 0..7), right cap 8 px (x 120..127).

    Result-color 1 px chamfered stroke + dark base #0a0e14 + solid 8 px caps
    (1 px dark seam at column 4 of each cap, rows 9..22) + top/bottom 1 px hairline
    #24313f across the middle (x 8..119).
    Middle column vector: [col, hair, bg x28, hair, col].
    """
    w, h = 128, 32
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, w - 1, h - 1, col)      # 1 px result-color stroke, 1 px chamfered corners
    rect(a, 1, 1, w - 2, h - 2, BG)               # dark base
    rect(a, 1, 1, 7, h - 2, col)                  # left cap solid (x 1..7, stroke at x 0)
    rect(a, 4, 9, 4, 22, BG)                      # left cap seam (column 4, rows 9..22)
    rect(a, w - 8, 1, w - 2, h - 2, col)          # right cap solid (x 120..126, stroke at x 127)
    rect(a, w - 5, 9, w - 5, 22, BG)              # right cap seam (column 123, rows 9..22)
    rect(a, 8, 1, w - 9, 1, HAIR)                 # top 1 px hairline
    rect(a, 8, h - 2, w - 9, h - 2, HAIR)         # bottom 1 px hairline
    return a


# ---------------------------------------------------------------- checks
def check_common(name, a, w, h):
    assert a.shape == (h, w, 4), (name, "shape", a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    assert (alpha == 255).any(), (name, "empty")
    opaque = a[alpha == 255][:, :3]
    colors = {tuple(int(v) for v in c) for c in opaque}
    assert len(colors) <= 10, (name, "unique colors > 10", len(colors))
    hexes = {"#%02x%02x%02x" % c for c in colors}
    assert hexes <= PALETTE, (name, "off-palette colors", sorted(hexes - PALETTE))
    transparent = {(x, y) for y in range(h) for x in range(w) if alpha[y, x] == 0}
    corners = {(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)}
    assert transparent == corners, (name, "chamfer mismatch", sorted(transparent ^ corners)[:8])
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
        ("ui_end_panel", build_end_panel(), (128, 96), "panel"),
        ("ui_end_banner_victory", build_banner(GREEN), (128, 32), "banner"),
        ("ui_end_banner_defeat", build_banner(RED), (128, 32), "banner"),
    ]
    for name, a, (w, h), kind in items:
        colors = check_common(name, a, w, h)
        if kind == "panel":
            # 9-slice margins L16 T16 R16 B40 -> middle cols 16..111, rows 16..55 uniform
            check_mid_columns(name, a, 16, 111, 16, 55)
            check_mid_rows(name, a, 16, 111, 16, 55)
        else:
            # 3-slice caps L8 / R8 -> middle cols 8..119 identical (full height 0..31)
            check_mid_columns(name, a, 8, 119, 0, 31)
        out = OUT_DIR / (name + ".png")
        Image.fromarray(a, "RGBA").save(out, format="PNG", optimize=False)
        dig = md5(out.read_bytes()).hexdigest()
        print("%s.png size=%dx%d colors=%d alpha=binary md5=%s" % (name, w, h, len(colors), dig))


if __name__ == "__main__":
    main()
