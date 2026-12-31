# -*- coding: utf-8 -*-
"""IT-004 S4: choice-page UI sprites (plan 1 "Cold Cyan Craft", 10-color palette).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_ui_qwen.py）

Regenerates (same names / paths / canvases):
  client/Art/Sprites/UI/ui_choice_card.png    96x128  9-slice L12 T12 R12 B12
  client/Art/Sprites/UI/ui_choice_badge.png   16x16   pixel badge (drawn 2x nearest -> 32x32)

Spec: docs/design/roguelike-assets.md 1.0.0 §9.2 / §9.3.1 / §9.3.3 / §12.1 AC-A18,
      art/ART.md 3.5.0 §3.1 / §4.1.1 / §6.2.
Pure PIL/numpy, deterministic, hard edges, binary alpha, no text.
Run from repo root: python art/scripts/draw_ui_choice.py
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
CARD = C("#1d2836")    # 面 2（抬升）
HAIR = C("#24313f")    # 描边 2 / 细线
ACCENT2 = C("#7d95a8") # 顶 1 px 高光
WARM = C("#e3c98f")    # 暖点缀（徽标）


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


def corner_brackets(a, x0, y0, x1, y1, length, c):
    """L-shaped corner brackets, arm length `length`, at the 4 corners of (x0,y0)-(x1,y1)."""
    l = length - 1
    for bx, by, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        rect(a, min(bx, bx + dx * l), by, max(bx, bx + dx * l), by, c)
        rect(a, bx, min(by, by + dy * l), bx, max(by, by + dy * l), c)


# ---------------------------------------------------------------- choice card (96x128)
def build_choice_card():
    """9-slice margins L12 T12 R12 B12 (middle 72 x 104 is flat face #1d2836).

    Frame: outer stroke #24313f + 1 px dark #0a0e14 + face #1d2836 +
    top 1 px highlight #7d95a8 + inset-4 hairline #24313f + 6 px L brackets #24313f.
    """
    w, h = 96, 128
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, w - 1, h - 1, HAIR)     # 1 px outer stroke, 1 px chamfered corners
    rect(a, 1, 1, w - 2, h - 2, BG)               # 1 px dark line
    rect(a, 2, 2, w - 3, h - 3, CARD)             # face
    rect(a, 8, 2, w - 9, 2, ACCENT2)              # top 1 px highlight
    # inset 4 hairline (rect outline)
    rect(a, 4, 4, w - 5, 4, HAIR)
    rect(a, 4, h - 5, w - 5, h - 5, HAIR)
    rect(a, 4, 4, 4, h - 5, HAIR)
    rect(a, w - 5, 4, w - 5, h - 5, HAIR)
    corner_brackets(a, 4, 4, w - 5, h - 5, 6, HAIR)
    return a


# ---------------------------------------------------------------- choice badge (16x16)
def build_choice_badge():
    """16x16 pixel badge: warm chamfered frame #e3c98f + dark line #0a0e14 +
    face #1d2836 + four 1 px warm corner dots (drawn 2x nearest -> 32x32 in engine).
    """
    w, h = 16, 16
    a = new_canvas(w, h)
    chamfer_rect(a, 0, 0, 15, 15, WARM)           # warm chamfered frame (1 px transparent corners)
    chamfer_rect(a, 1, 1, 14, 14, BG)             # dark line (inner corners stay warm)
    rect(a, 2, 2, 13, 13, CARD)                   # face
    for px, py in ((2, 2), (13, 2), (2, 13), (13, 13)):
        put(a, px, py, WARM)                      # four 1 px warm dots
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


def check_mid(name, a, x0, x1, y0, y1):
    cols = {a[y0:y1 + 1, x, :].tobytes() for x in range(x0, x1 + 1)}
    assert len(cols) == 1, (name, "middle columns not identical", len(cols))
    rows = {a[y, x0:x1 + 1, :].tobytes() for y in range(y0, y1 + 1)}
    assert len(rows) == 1, (name, "middle rows not identical", len(rows))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    items = [
        ("ui_choice_card", build_choice_card(), (96, 128)),
        ("ui_choice_badge", build_choice_badge(), (16, 16)),
    ]
    for name, a, (w, h) in items:
        colors = check_common(name, a, w, h)
        if name == "ui_choice_card":
            # 9-slice margins L12 T12 R12 B12 -> middle cols 12..83, rows 12..115 uniform
            check_mid(name, a, 12, 83, 12, 115)
        out = OUT_DIR / (name + ".png")
        Image.fromarray(a, "RGBA").save(out, format="PNG", optimize=False)
        dig = md5(out.read_bytes()).hexdigest()
        print("%s.png size=%dx%d colors=%d alpha=binary md5=%s" % (name, w, h, len(colors), dig))


if __name__ == "__main__":
    main()
