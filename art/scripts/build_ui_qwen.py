# -*- coding: utf-8 -*-
"""IT-009 S4-B2: build the 12 UI sprites from Qwen base art + art_postprocess (plan-1 10-colour palette).

Pipeline per asset:
  1. AI base -> aspect crop -> BOX downsample to the fixed canvas (docs/design/roguelike-assets.md §9.2);
  2. nearest-colour quantise to the 10-colour UI palette (art/ART.md §4.1.1);
  3. rebuild the stretchable middle from the cap (9-slice / 3-slice, 1 unique column + row) and,
     for the 3 fill strips, enforce the flat row profile (highlight / body / dark line, XP 16 px segments);
  4. alpha = 255 everywhere; 1 px corner chamfer on the 9 frame assets, fully opaque fills;
  5. hard-edge binary alpha, palette + mid + corner assertions (AC-A18 equivalent).

Usage:
    python art/scripts/build_ui_qwen.py --selection .cache/evidence/IT-009/b2/ui_selection.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art_postprocess as ap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
UI_DIR = ROOT / "client" / "Art" / "Sprites" / "UI"

PALETTE = ["#0a0e14", "#141b25", "#1d2836", "#24313f", "#4fd6de",
           "#7d95a8", "#e3c98f", "#e6eef3", "#39ff88", "#ff3b5c"]
BG = (0x0A, 0x0E, 0x14)
TEXT = (0xE6, 0xEE, 0xF3)
HP = (0xFF, 0x3B, 0x5C)
XP = (0x4F, 0xD6, 0xDE)
WARM = (0xE3, 0xC9, 0x8F)

# name: (w, h, kind, (left, right, top, bottom))  kind: frame9 / frame1 / fill / xp
SPECS = {
    "ui_hud_bar_frame": (128, 16, "frame9", (5, 12, 0, 0)),
    "ui_hud_bar_fill_hp": (64, 8, "fill", None),
    "ui_hud_bar_fill_xp": (64, 8, "xp", None),
    "ui_hud_boss_bar_frame": (160, 16, "frame1", None),
    "ui_hud_boss_bar_fill": (64, 8, "fill", None),
    "ui_choice_card": (96, 128, "frame9", (12, 12, 12, 12)),
    "ui_choice_badge": (16, 16, "frame1", None),
    "ui_shop_panel": (160, 128, "frame9", (24, 24, 24, 24)),
    "ui_shop_row": (128, 16, "frame9", (12, 12, 7, 7)),
    "ui_end_panel": (128, 96, "frame9", (16, 16, 16, 40)),
    "ui_end_banner_victory": (128, 32, "frame9", (8, 8, 0, 0)),
    "ui_end_banner_defeat": (128, 32, "frame9", (8, 8, 0, 0)),
}
FILL_BODY = {"ui_hud_bar_fill_hp": HP, "ui_hud_boss_bar_fill": WARM, "ui_hud_bar_fill_xp": XP}
# IT-011 4a: face colour of the two card/row assets moves from #24313f to #1d2836
FACE_FIX = {"ui_choice_card", "ui_shop_row"}
FACE_OLD = (0x24, 0x31, 0x3F)
FACE_NEW = (0x1D, 0x28, 0x36)
FACE_MIN_PCT = 70.0
FACE_OLD_MAX_PCT = 10.0


def _arr(im):
    return np.array(im.convert("RGBA"), dtype=np.uint8)


def _img(arr):
    return Image.fromarray(np.ascontiguousarray(arr, dtype=np.uint8), "RGBA")


def _crop_to_aspect(im, tw, th):
    w, h = im.size
    target = tw / float(th)
    cur = w / float(h)
    if cur > target:
        nw = int(round(h * target))
        x0 = (w - nw) // 2
        return im.crop((x0, 0, x0 + nw, h))
    nh = int(round(w / target))
    y0 = (h - nh) // 2
    return im.crop((0, y0, w, y0 + nh))


def build_one(name, raw_path):
    w, h, kind, margins = SPECS[name]
    im = Image.open(raw_path).convert("RGB")
    im = _crop_to_aspect(im, w, h)
    im = im.resize((w, h), Image.BOX).convert("RGBA")
    q = ap.quantize_palette(im, palette=PALETTE)
    a = _arr(q)
    a[:, :, 3] = 255
    if name in FACE_FIX:
        old = np.all(a[:, :, :3] == np.array(FACE_OLD, dtype=np.uint8), axis=2)
        a[old, :3] = FACE_NEW

    if kind == "frame9":
        l, r, t, b = margins
        if t == 0 and b == 0:
            # horizontal 3-slice: stretchable columns [l, w-r) replicate cap column l-1
            a[:, l:w - r, :] = a[:, l - 1:l, :]
        else:
            # 9-slice: stretchable centre rectangle = single pixel (l-1, t-1)
            a[t:h - b, l:w - r, :] = a[t - 1, l - 1, :]
    if kind in ("frame9", "frame1"):
        a = _arr(ap.chamfer_corners(_img(a), 1))
    elif kind == "fill":
        body = FILL_BODY[name]
        a[:, :, 0:3] = body
        a[0, :, 0:3] = TEXT
        a[6:8, :, 0:3] = BG
        a[:, :, 3] = 255
    elif kind == "xp":
        body = FILL_BODY[name]
        a[:, :, 0:3] = body
        a[0, :, 0:3] = TEXT
        a[6:8, :, 0:3] = BG
        for k in range(4):
            a[1:6, 16 * k + 15, 0:3] = BG
        a[:, :, 3] = 255
    return a


def verify_all(images):
    hex_of = lambda c: "#%02x%02x%02x" % tuple(int(v) for v in c[:3])
    pal = set(PALETTE)
    cs = {}
    for n, a in images.items():
        cs[n] = {hex_of(c) for c in a[a[:, :, 3] > 0][:, :3]}
    mid = {
        "ui_hud_bar_frame": (5, 115, 0, 15, 0),
        "ui_end_banner_victory": (8, 119, 0, 31, 0),
        "ui_end_banner_defeat": (8, 119, 0, 31, 0),
        "ui_choice_card": (12, 83, 12, 115, 1),
        "ui_shop_panel": (24, 135, 24, 103, 1),
        "ui_shop_row": (12, 115, 7, 8, 1),
        "ui_end_panel": (16, 111, 16, 55, 1),
        "ui_hud_bar_fill_hp": (0, 63, 0, 7, 0),
        "ui_hud_boss_bar_fill": (0, 63, 0, 7, 0),
    }

    def nc(a, x0, x1, y0, y1):
        return len({a[y0:y1 + 1, x].tobytes() for x in range(x0, x1 + 1)})

    def nr(a, x0, x1, y0, y1):
        return len({a[y, x0:x1 + 1].tobytes() for y in range(y0, y1 + 1)})

    mo = 0
    for n, (x0, x1, y0, y1, r) in mid.items():
        a = images[n]
        ok = nc(a, x0, x1, y0, y1) == 1 and (not r or nr(a, x0, x1, y0, y1) == 1)
        mo += int(ok)
    xp = images["ui_hud_bar_fill_xp"]
    seg = all(nc(xp, 16 * k, 16 * k + 14, 0, 7) == 1 for k in range(4))
    colors_ok = sum(1 for n in images if len(cs[n]) <= 10)
    palette_ok = sum(1 for n in images if cs[n] <= pal)
    # corner / fill transparency
    corner_ok = 0
    for n, (w, h, kind, _) in SPECS.items():
        alpha = images[n][:, :, 3]
        transparent = int((alpha == 0).sum())
        if kind in ("fill", "xp"):
            ok = transparent == 0 and bool((alpha == 255).all())
        else:
            corners = (int(alpha[0, 0]), int(alpha[0, w - 1]), int(alpha[h - 1, 0]), int(alpha[h - 1, w - 1]))
            neigh = (int(alpha[0, 1]), int(alpha[1, 0]), int(alpha[0, w - 2]), int(alpha[1, w - 1]),
                     int(alpha[h - 1, 1]), int(alpha[h - 2, 0]), int(alpha[h - 1, w - 2]), int(alpha[h - 2, w - 1]))
            ok = all(c == 0 for c in corners) and all(v == 255 for v in neigh) and transparent == 4
        corner_ok += int(ok)
    ui_quality = int(all(len(cs[n]) <= 10 for n in images) and all(cs[n] <= pal for n in images)
                     and mo == 9 and seg)
    # IT-011 4a: face colour share on the two reworked assets (#1d2836 >= 70%, #24313f <= 10%)
    ui_face_ok = 0
    for n in sorted(FACE_FIX):
        a = images[n]
        op = a[a[:, :, 3] > 0][:, :3]
        new_pct = 100.0 * int((op == np.array(FACE_NEW, dtype=np.uint8)).all(axis=1).sum()) / len(op)
        old_pct = 100.0 * int((op == np.array(FACE_OLD, dtype=np.uint8)).all(axis=1).sum()) / len(op)
        face_ok = new_pct >= FACE_MIN_PCT and old_pct <= FACE_OLD_MAX_PCT
        ui_face_ok += int(face_ok)
        print("ui_face %s #1d2836=%.1f%% #24313f=%.1f%% -> %s"
              % (n, new_pct, old_pct, "OK" if face_ok else "FAIL"))
    print("ui_colors_ok= %d" % colors_ok)
    print("ui_palette_ok= %d" % palette_ok)
    print("ui_mid_ok= %d" % (mo + int(seg)))
    print("corner_ok= %d" % corner_ok)
    print("ui_face_ok= %d" % ui_face_ok)
    print("ui_quality= %d" % ui_quality)
    return bool(ui_quality and corner_ok == 12 and ui_face_ok == len(FACE_FIX))


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON {asset: raw png path}")
    ap_.add_argument("--out-dir", default=str(UI_DIR))
    args = ap_.parse_args()
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    images = {}
    for name in SPECS:
        a = build_one(name, sel[name])
        images[name] = a
        Image.fromarray(a, "RGBA").save(out_dir / (name + ".png"), format="PNG")
    ok = verify_all(images)
    print("ui_written= 12")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
