# -*- coding: utf-8 -*-
"""IT-020 S5: build the 3 hand-weapon sprites (16x16) from AI raw images + fixed anchors.

Source (AI, art/ART.md §6.1/§6.3, §7 #23):
    docs/evidence/art/IT-020-frames/weapon_<id>_raw.jpg  (amr/nano-banana-3, 1024x1024)
Pipeline per weapon (deterministic, no procedural drawing):
    1. remove white background (distance to #ffffff > 45), keep largest 8-connected
       component, fill holes, crop to subject bbox;
    2. nearest-neighbour downscale to fit the target body box, centre on canvas;
    3. morphologically thicken the silhouette (dilate k px) so the 16x16 opaque
       count lands in [90, 130];
    4. map raw luminance to the dark weapon palette by percentiles (35/65/88):
       K #0b0b1a / P #1b1440 / h #0a5c6b / o #0090a8; add deterministic top-edge
       C #00c8d8 highlights and an o rim pixel;
    5. enforce the fixed anchors (art/ART.md §2.5): 1 px safe border, binary
       alpha, grip block x in [4,6): pistol/smg y in [8,12) centre (5,10),
       shotgun y in [8,11) centre (5,9.5); muzzle end (14,8) = #00f0ff with
       #00c8d8 bridge and #0090a8 pixel; include #00f0ff-like + #0090a8 halo.
Constraints checked before writing:
    16x16 RGBA, binary alpha, 1 px safe border, colours 8-16, luminance mean
    in [10, 16], opaque pixels in [90, 130], grip/muzzle/cyan anchors, 3 files
    pairwise distinct md5, palette contains #00f0ff and #0090a8.
Output:
    client/Art/Sprites/weapon_{pistol,smg,shotgun}_hand.png

Usage (from repo root):
    python art/scripts/build_weapon_hands_it020.py            # build + write + verify
    python art/scripts/build_weapon_hands_it020.py --verify   # recompute + md5 compare, no writes
"""
import argparse
import hashlib
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "docs" / "evidence" / "art" / "IT-020-frames"
OUT_DIR = ROOT / "client" / "Art" / "Sprites"
SIZE = 16
SAFE = 1
MUZZLE = (14, 8)
GRIP_ROWS = {"pistol": (8, 11), "smg": (8, 11), "shotgun": (8, 10)}  # inclusive
PALETTE = {
    "K": (0x0B, 0x0B, 0x1A), "P": (0x1B, 0x14, 0x40), "h": (0x0A, 0x5C, 0x6B),
    "o": (0x00, 0x90, 0xA8), "C": (0x00, 0xC8, 0xD8), "O": (0x00, 0xF0, 0xFF),
    "m": (0xA0, 0x1A, 0x63), "M": (0xFF, 0x2E, 0x97),
}
# subject fit box (w, h) and dilation passes, calibrated per raw silhouette
WEAPON_PARAMS = {
    "pistol": {"box": (13, 10), "thicken": 1},
    "smg": {"box": (13, 11), "thicken": 1},
    "shotgun": {"box": (13, 11), "thicken": 3},
}
LUM_RANGE = (10.0, 16.0)
OPAQUE_RANGE = (90, 130)
COLOR_RANGE = (8, 16)


def _dilate(mask):
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def build(name):
    params = WEAPON_PARAMS[name]
    im = Image.open(SRC_DIR / ("weapon_%s_raw.jpg" % name)).convert("RGB")
    arr = np.asarray(im).astype(np.float32)
    fg = np.sqrt(((arr - 255.0) ** 2).sum(axis=2)) > 45.0
    try:
        from scipy import ndimage
        lab, k = ndimage.label(fg, structure=np.ones((3, 3), dtype=int))
        if k:
            fg = lab == (int(np.argmax(np.bincount(lab.ravel())[1:])) + 1)
        fg = ndimage.binary_fill_holes(fg)
    except Exception as exc:  # scipy unavailable: keep raw mask (no component filter / hole fill)
        print("  [warn] scipy unavailable (%s); falling back to raw foreground mask" % exc, file=sys.stderr)
    ys, xs = np.where(fg)
    if len(xs) == 0:
        raise RuntimeError("empty subject in weapon_%s_raw.jpg" % name)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    rgb = arr[y0:y1 + 1, x0:x1 + 1]
    mask = fg[y0:y1 + 1, x0:x1 + 1]
    h, w = rgb.shape[:2]
    bw, bh = params["box"]
    scale = min(bw / float(w), bh / float(h))
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    small = np.asarray(Image.fromarray(rgb.astype(np.uint8)).resize((nw, nh), Image.NEAREST)).astype(np.float32)
    smask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((nw, nh), Image.NEAREST)) >= 128
    ox = 1 + (bw - nw) // 2
    oy = (SIZE - nh) // 2
    m = np.zeros((SIZE, SIZE), dtype=bool)
    m[oy:oy + nh, ox:ox + nw] = smask
    for _ in range(params["thicken"]):
        m = _dilate(m)
    m[0, :] = m[SIZE - 1, :] = m[:, 0] = m[:, SIZE - 1] = False
    m[SIZE - 2:, :] = False

    out = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    lumraw = 0.2126 * small[:, :, 0] + 0.7152 * small[:, :, 1] + 0.0722 * small[:, :, 2]
    vals = []
    for yy in range(nh):
        for xx in range(nw):
            gy, gx = oy + yy, ox + xx
            if 0 <= gy < SIZE and 0 <= gx < SIZE and m[gy, gx]:
                vals.append(lumraw[yy, xx])
    lo, mid, hi = np.percentile(np.array(vals), [35, 65, 88]) if vals else (0.0, 0.0, 0.0)
    for yy in range(nh):
        for xx in range(nw):
            gy, gx = oy + yy, ox + xx
            if 0 <= gy < SIZE and 0 <= gx < SIZE and m[gy, gx]:
                lv = lumraw[yy, xx]
                key = "K" if lv <= lo else "P" if lv <= mid else "h" if lv <= hi else "o"
                out[gy, gx, :3] = PALETTE[key]
                out[gy, gx, 3] = 255
    fill = m & (out[:, :, 3] == 0)
    out[fill, :3] = PALETTE["P"]
    out[fill, 3] = 255
    body = out[:, :, 3] == 255
    ty, tx = np.where(body)
    if len(ty):
        top = int(ty.min())
        txs = sorted(int(v) for v in tx[ty == top])
        for i in (len(txs) // 3, len(txs) // 3 + 1):
            if 0 <= i < len(txs):
                out[top, txs[i], :3] = PALETTE["C"]
        left = tx[tx == tx.min()]
        out[int(left[len(left) // 2]), int(tx.min()), :3] = PALETTE["o"]

    gy0, gy1 = GRIP_ROWS[name]
    for y in range(gy0, gy1 + 1):
        out[y, 4, :3] = PALETTE["P"]
        out[y, 4, 3] = 255
        out[y, 5, :3] = PALETTE["M"] if y == gy0 else PALETTE["m"]
        out[y, 5, 3] = 255
    for y in range(8, 11):
        if out[y, 6, 3] == 0:
            out[y, 6, :3] = PALETTE["K"]
            out[y, 6, 3] = 255
    mx, my = MUZZLE
    out[my, mx, :3] = PALETTE["O"]
    out[my, mx, 3] = 255
    out[my, mx - 1, :3] = PALETTE["C"]
    out[my, mx - 1, 3] = 255
    out[my - 1, mx - 1, :3] = PALETTE["o"]
    out[my - 1, mx - 1, 3] = 255
    out[0, :, 3] = out[SIZE - 1, :, 3] = out[:, 0, 3] = out[:, SIZE - 1, 3] = 0
    return out


def lum_mean(arr):
    op = arr[:, :, 3] == 255
    if not op.any():
        return 0.0
    v = arr[op][:, :3].astype(np.float64) / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())


def verify(name, arr):
    ok = True
    alpha = arr[:, :, 3]
    op = alpha == 255
    colors = {tuple(int(v) for v in c) for c in arr[op][:, :3]}
    n_colors = len(colors)
    lum = lum_mean(arr)
    opaque = int(op.sum())
    gy0, gy1 = GRIP_ROWS[name]
    grip = bool((alpha[gy0:gy1 + 1, 4:6] == 255).all())
    muzzle = bool(alpha[MUZZLE[1], MUZZLE[0]] == 255)
    safe = bool((alpha[0, :] == 0).all() and (alpha[-1, :] == 0).all()
                and (alpha[:, 0] == 0).all() and (alpha[:, -1] == 0).all())
    binary = set(np.unique(alpha).tolist()).issubset({0, 255})
    has_o = PALETTE["O"] in colors
    has_halo = PALETTE["o"] in colors
    ok = bool(arr.shape == (SIZE, SIZE, 4) and binary and safe and grip and muzzle
              and COLOR_RANGE[0] <= n_colors <= COLOR_RANGE[1]
              and LUM_RANGE[0] <= lum <= LUM_RANGE[1]
              and OPAQUE_RANGE[0] <= opaque <= OPAQUE_RANGE[1]
              and has_o and has_halo)
    print("weapon %-8s opaque=%d lum=%.2f colors=%d grip=%d muzzle=%d safe=%d binary=%d "
          "#00f0ff=%d #0090a8=%d -> %s"
          % (name, opaque, lum, n_colors, int(grip), int(muzzle), int(safe), int(binary),
             int(has_o), int(has_halo), "OK" if ok else "FAIL"))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verify", action="store_true", help="recompute and md5 compare, never writes")
    args = ap.parse_args(argv)
    ok_all = True
    digests = []
    for name in ("pistol", "smg", "shotgun"):
        arr = build(name)
        ok_all = verify(name, arr) and ok_all
        buf = io.BytesIO()
        Image.fromarray(arr, "RGBA").save(buf, format="PNG")
        png = buf.getvalue()
        digests.append((name, hashlib.md5(png).hexdigest()))
        out_path = OUT_DIR / ("weapon_%s_hand.png" % name)
        if args.verify:
            if not out_path.exists():
                print("  MISSING %s" % out_path)
                ok_all = False
            else:
                got = hashlib.md5(out_path.read_bytes()).hexdigest()
                want = hashlib.md5(png).hexdigest()
                if got != want:
                    print("  MISMATCH %s disk=%s expected=%s" % (out_path.name, got, want))
                    ok_all = False
        else:
            out_path.write_bytes(png)
    distinct = len({h for _, h in digests}) == 3
    print("weapon_distinct_ok= %d" % int(distinct))
    ok_all = ok_all and distinct
    if not args.verify:
        print("hand_weapons_written= 3")
    print("weapon_build= %s" % ("PASS" if ok_all else "FAIL"))
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
