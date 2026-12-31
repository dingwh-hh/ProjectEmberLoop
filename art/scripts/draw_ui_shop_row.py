# -*- coding: utf-8 -*-
"""IT-003 S6 rework: shop item row bar (ui_shop_row.png, 128x16).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_ui_qwen.py）

Spec: art/ART.md 3.2.0 §4.2 / §3 / §9, docs/design/roguelike-assets.md 0.7.0
§9.2 / §9.3.4. New style (replaces old thick yellow-frame bar):
  - dark base plate (#0b0b1a / #1b1440) with 1 px top bevel (#2a1d5a)
  - 1 px neon cyan (#00f0ff) bottom stroke (with 1 px #0a5566 glow above)
  - 4 px neon yellow (#ffe14d) vertical bar on the left (x 0..3), no frame
  - 3-slice horizontal stretch: fixed end caps left 6 px (x 0..5) /
    right 8 px (x 120..127); middle columns x 6..119 are pixel-identical,
    so the middle can be stretched to 300 px without distortion.

Pure PIL/numpy, deterministic (same input -> same bytes), binary alpha, no text.
Run from repo root: python art/scripts/draw_ui_shop_row.py
"""
from hashlib import md5
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "UI"
OUT_PATH = OUT_DIR / "ui_shop_row.png"

W, H = 128, 16
LEFT_CAP, RIGHT_CAP = 6, 8
MID_X0, MID_X1 = LEFT_CAP, W - RIGHT_CAP - 1  # 6..119 (114 columns)


def C(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Neon palette (art/ART.md §4.1 + derived bevel / glow shades)
DEEP = C("#0b0b1a")      # base plate
DARK = C("#1b1440")      # base plate / rim
MID = C("#2a1d5a")       # top bevel
MID2 = C("#3a1f6e")      # cap bevel accent
CYAN = C("#00f0ff")      # neon cyan 1 px bottom stroke
CYAN_M = C("#0b8ea0")    # cyan glow accent (caps)
CYAN_D = C("#0a5566")    # cyan dark glow above the stroke
CYAN_L = C("#9df7ff")    # cyan highlight (right cap corner)
YEL = C("#ffe14d")       # neon yellow 4 px left bar


def new_canvas():
    return np.zeros((H, W, 4), dtype=np.uint8)


def put(a, x, y, c):
    a[y, x] = (c[0], c[1], c[2], 255)


def body_profile(y):
    """Uniform vertical profile of the middle stretch section (x 6..119)."""
    if y == 0:
        return MID
    if y == 1:
        return DARK
    if 2 <= y <= 12:
        return DEEP
    if y == 13:
        return DARK
    if y == 14:
        return CYAN_D
    return CYAN  # y == 15


def build():
    a = new_canvas()

    # Middle section: every column identical (clean 3-slice horizontal stretch).
    for x in range(MID_X0, MID_X1 + 1):
        for y in range(H):
            put(a, x, y, body_profile(y))

    # Left cap (x 0..5): 4 px neon yellow vertical bar + 1 px dark seam + body.
    for x in range(0, 4):
        for y in range(H):
            put(a, x, y, YEL)
    for y in range(H):
        if y == 0:
            c = MID2
        elif y == 15:
            c = CYAN
        elif y == 14:
            c = CYAN_M
        else:
            c = DARK
        put(a, 4, y, c)
    for y in range(H):
        put(a, 5, y, body_profile(y))

    # Right cap (x 120..127): body padding, dark seam, 2 px rounded end rim.
    for x in range(120, 125):
        for y in range(H):
            put(a, x, y, body_profile(y))
    # x = 125: dark seam column with a lit top bevel pixel
    for y in range(H):
        if y == 0:
            c = MID2
        elif y == 15:
            c = CYAN
        elif y == 14:
            c = CYAN_D
        else:
            c = DARK
        put(a, 125, y, c)
    # x = 126: inner rim (top-right corner chamfered, cyan bottom stays)
    for y in range(H):
        if y == 0:
            continue  # transparent chamfer
        if y == 1:
            c = CYAN_L
        elif y == 15:
            c = CYAN
        elif y == 14:
            c = CYAN_M
        else:
            c = DARK
        put(a, 126, y, c)
    # x = 127: outer rim (top-right / bottom-right corners chamfered)
    for y in range(H):
        if y in (0, 15):
            continue  # transparent chamfer
        c = CYAN_D if y == 14 else DARK
        put(a, 127, y, c)

    return a


def check(a):
    assert a.shape == (H, W, 4), a.shape
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), "alpha not binary"
    opaque = a[alpha == 255]
    assert len(opaque) > 0, "empty"
    rgb = opaque[:, :3]
    colors = sorted({tuple(int(v) for v in c) for c in rgb})
    assert 8 <= len(colors) <= 24, ("color count out of 8..24", len(colors))

    # 3-slice: middle columns x 6..119 must be pixel-identical
    ref = a[:, MID_X0, :]
    for x in range(MID_X0, MID_X1 + 1):
        assert np.array_equal(a[:, x, :], ref), ("middle column differs", x)

    # style invariants: left 4 px yellow bar, cyan 1 px bottom stroke, dark base
    for y in range(H):
        for x in range(0, 4):
            assert tuple(int(v) for v in a[y, x]) == (*YEL, 255), ("yellow bar", x, y)
    for x in range(MID_X0, MID_X1 + 1):
        assert tuple(int(v) for v in a[H - 1, x]) == (*CYAN, 255), ("cyan stroke", x)
    # no thick yellow frame: yellow only inside the left 4 px bar
    yellow = np.all(rgb == np.array(YEL, dtype=np.uint8), axis=1)
    ys, xs = np.where(alpha == 255)
    yellow_xs = xs[yellow]
    assert len(set(int(v) for v in yellow_xs)) <= 4 and int(yellow_xs.max()) <= 3, "yellow leaked"
    # dark base dominates (> 60% opaque pixels)
    dark = np.all((rgb == np.array(DEEP, dtype=np.uint8)) | (rgb == np.array(DARK, dtype=np.uint8)), axis=1)
    dark_ratio = float(dark.sum()) / float(len(rgb))
    assert dark_ratio >= 0.60, ("dark base ratio", dark_ratio)
    return colors, dark_ratio


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a = build()
    colors, dark_ratio = check(a)
    Image.fromarray(a, "RGBA").save(OUT_PATH, format="PNG", optimize=False)
    dig = md5(OUT_PATH.read_bytes()).hexdigest()
    print(
        "ui_shop_row.png size=%dx%d colors=%d alpha=binary nonempty=ok "
        "caps=L%d/R%d middle_uniform=1 dark_ratio=%.2f md5=%s"
        % (W, H, len(colors), LEFT_CAP, RIGHT_CAP, dark_ratio, dig)
    )


if __name__ == "__main__":
    main()
