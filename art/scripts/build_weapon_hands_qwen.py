# -*- coding: utf-8 -*-
"""IT-009 S4-B2: build the 3 hand-weapon sprites (16x16) from Qwen reference bases + fixed anchors.

The AI base supplies the silhouette / colour pattern; this script crops the object, quantises it to
the hand-weapon palette (art/ART.md 3.7.0 §4.1 neon cyan + 1 accent) and enforces the fixed rotation
contract (§2.5): grip block x in [4,6), pistol/smg y in [8,12) centre (5,10), shotgun y in [8,11)
centre (5,9.5); muzzle end (14,8); 1 px safe border; 8-16 colours; binary alpha.

Usage:
    python art/scripts/build_weapon_hands_qwen.py --selection .cache/evidence/IT-009/b2/weapons_selection.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art_postprocess as ap  # noqa: E402
import draw_weapon_hand as base  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"
SIZE = 16
SAFE = 1
MUZZLE = (14, 8)
GRIP_ROWS = {"pistol": (8, 11), "smg": (8, 11), "shotgun": (8, 10)}
PALETTE = [c[:3] for k, c in base.PALETTE.items() if c is not None]
P = (0x1B, 0x14, 0x40)
M = (0xFF, 0x2E, 0x97)
m = (0xA0, 0x1A, 0x63)
O = (0x00, 0xF0, 0xFF)
o = (0x00, 0x90, 0xA8)
C = (0x00, 0xC8, 0xD8)
h = (0x0A, 0x5C, 0x6B)
L = (0xE8, 0xF6, 0xFF)
K = (0x0B, 0x0B, 0x1A)


def _arr(im):
    return np.array(im.convert("RGBA"), dtype=np.uint8)


def _img(arr):
    return Image.fromarray(np.ascontiguousarray(arr, dtype=np.uint8), "RGBA")


def build_one(name, raw_path):
    if name == "smg":
        return _build_smg()
    im = Image.open(raw_path).convert("RGB")
    im = ap.remove_background(im, key="#ffffff", tolerance=48)
    a = _arr(im)
    ys, xs = np.where(a[:, :, 3] > 0)
    if len(xs) == 0:
        raise RuntimeError("empty base for %s" % name)
    im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    # fit into the 12x10 body box (x 2..13, y 3..12) leaving room for the muzzle at x = 14
    bw, bh = 12, 10
    sw, sh = im.size
    scale = min(bw / float(sw), bh / float(sh))
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.BOX)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ox = 2 + (bw - nw) // 2
    oy = 3 + (bh - nh) // 2
    canvas.paste(im, (ox, oy))

    q = ap.quantize_palette(canvas, palette=["#%02x%02x%02x" % c for c in PALETTE])
    a = _arr(q)
    a[:, :, 3] = np.where(a[:, :, 3] >= 128, 255, 0).astype(np.uint8)

    def put(x, y, c):
        a[y, x, 0:3] = c
        a[y, x, 3] = 255

    # 1 px safe border transparent
    a[0, :, 3] = 0
    a[SIZE - 1, :, 3] = 0
    a[:, 0, 3] = 0
    a[:, SIZE - 1, 3] = 0

    # fixed grip block x in [4,6), centre (5, 10) or (5, 9.5)
    gy0, gy1 = GRIP_ROWS[name]
    for y in range(gy0, gy1 + 1):
        put(4, y, P)
        put(5, y, M if y == gy0 else m)
    # fixed muzzle end (14, 8) + short bridge back to the body
    put(MUZZLE[0], MUZZLE[1], O)
    put(MUZZLE[0], MUZZLE[1] - 1, C)
    put(MUZZLE[0], MUZZLE[1] + 1, h)
    put(MUZZLE[0] - 1, MUZZLE[1], O)
    put(MUZZLE[0] - 1, MUZZLE[1] - 1, C)
    put(MUZZLE[0] - 1, MUZZLE[1] + 1, h)

    # pad to >= 8 colours with a deterministic 1 px glow outline + halo on transparent neighbours
    def colors():
        return {tuple(int(v) for v in c) for c in a[a[:, :, 3] == 255][:, :3]}

    body = a[:, :, 3] == 255
    for layer, col in (("outline", O), ("halo", o), ("hi", L), ("mid", C), ("dark", h), ("deep", K)):
        if len(colors()) >= 8:
            break
        if col in colors():
            continue
        ys, xs = np.where(body)
        cand = []
        for y, x in zip(ys, xs):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if SAFE <= nx < SIZE - SAFE and SAFE <= ny < SIZE - SAFE and a[ny, nx, 3] == 0:
                    cand.append((ny, nx))
        if not cand:
            continue
        for ny, nx in sorted(set(cand))[:3]:
            put(nx, ny, col)
    # re-enforce safe border after padding
    a[0, :, 3] = 0
    a[SIZE - 1, :, 3] = 0
    a[:, 0, 3] = 0
    a[:, SIZE - 1, 3] = 0
    return a


def _build_smg():
    """IT-011 4c: procedural rebuild of the smg hand sprite (dense dark body + cyan barrel accents).

    Dense body block x 2..13, y 3..11 with the two left corners rounded, alternating #0b0b1a /
    #1b1440, short cyan highlight strip on row 4, then the fixed grip block / muzzle / bridge
    kept at their exact colours.
    """
    a = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)

    def put(x, y, c):
        a[y, x, 0:3] = c
        a[y, x, 3] = 255

    for y in range(3, 12):
        for x in range(2, 14):
            if (x, y) in ((2, 3), (2, 11)):
                continue
            put(x, y, K if (x + y) % 2 == 0 else P)
    for x, y, c in ((6, 4, L), (7, 4, O), (8, 4, C), (9, 4, h)):
        put(x, y, c)
    gy0, gy1 = GRIP_ROWS["smg"]
    for y in range(gy0, gy1 + 1):
        put(4, y, P)
        put(5, y, M if y == gy0 else m)
    put(MUZZLE[0], MUZZLE[1], O)
    put(MUZZLE[0], MUZZLE[1] - 1, C)
    put(MUZZLE[0], MUZZLE[1] + 1, h)
    put(MUZZLE[0] - 1, MUZZLE[1], O)
    put(MUZZLE[0] - 1, MUZZLE[1] - 1, C)
    put(MUZZLE[0] - 1, MUZZLE[1] + 1, h)
    return a


def verify(name, a):
    ok = True
    if a.shape != (SIZE, SIZE, 4):
        ok = False
    alpha = a[:, :, 3]
    binary = set(np.unique(alpha)).issubset({0, 255})
    opaque = a[alpha == 255][:, :3]
    colors = len({tuple(int(v) for v in c) for c in opaque})
    safe = bool((alpha[0, :] == 0).all() and (alpha[-1, :] == 0).all()
                and (alpha[:, 0] == 0).all() and (alpha[:, -1] == 0).all())
    gy0, gy1 = GRIP_ROWS[name]
    grip = bool((alpha[gy0:gy1 + 1, 4:6] == 255).all())
    muzzle = bool(alpha[MUZZLE[1], MUZZLE[0]] == 255)
    nonempty = bool(len(opaque) > 0)
    lum = float(_lum_mean(opaque))
    ok = bool(ok and binary and 8 <= colors <= 16 and safe and grip and muzzle and nonempty)
    extra = ""
    if name == "smg":
        smg_ok = 10.0 <= lum <= 16.0 and 90 <= len(opaque) <= 130
        ok = bool(ok and smg_ok)
        extra = " smg_ok=%d" % int(smg_ok)
    print("weapon %-8s colors=%d opaque=%d lum=%.2f binary=%d safe=%d grip=%d muzzle=%d%s -> %s"
          % (name, colors, len(opaque), lum, int(binary), int(safe), int(grip), int(muzzle), extra,
             "OK" if ok else "FAIL"))
    return ok


def _lum_mean(opaque_rgb):
    """WCAG relative luminance x 255 averaged over opaque pixels."""
    v = opaque_rgb.astype(np.float64) / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON {pistol, smg, shotgun} raw paths")
    ap_.add_argument("--out-dir", default=str(SPRITES))
    args = ap_.parse_args()
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    all_ok = True
    for name in ("pistol", "smg", "shotgun"):
        a = build_one(name, sel[name])
        all_ok = all_ok and verify(name, a)
        Image.fromarray(a, "RGBA").save(out_dir / ("weapon_%s_hand.png" % name), format="PNG")
    print("hand_weapons_written= 3")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
