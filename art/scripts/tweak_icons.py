# -*- coding: utf-8 -*-
"""IT-011 4b: deterministic post-processing for the 13 skill / buff icons.

Converges each icon to the unified band (art/ART.md 4.1.0 §4.4 group 4b):
  - luminance mean (WCAG relative luminance x 255, opaque pixels) in [40, 90];
  - neon share (opaque pixels with max(R,G,B) >= 200) in [10%, 40%];
  - 8-24 colours, 2 px transparent safe border, binary alpha.

Method (no AI re-generation, fully deterministic):
  1. if an icon already satisfies every constraint it is left byte-for-byte untouched;
  2. otherwise uniformly rescale the opaque RGB so luminance lands near 60;
  3. if the neon share is too high, rescale the smallest neon colour class so its max
     channel drops below 200; if too low, rescale the closest-to-200 dark class so its
     max channel reaches 200 (repeat until inside the band).
  Alpha is never modified, so the safe border and binary alpha are preserved by construction.

Usage:
    python art/scripts/tweak_icons.py            # transform in place (idempotent)
    python art/scripts/tweak_icons.py --check    # report only, write nothing
    python art/scripts/tweak_icons.py --out-dir <dir>
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"

LUM_RANGE = (40.0, 90.0)
NEON_RANGE = (10.0, 40.0)
COLOR_RANGE = (8, 24)
SAFE_MARGIN = 2
TARGET_LUM = 60.0
NEON_HIGH = 38.0
NEON_LOW = 12.0


def arr_of(path):
    return np.array(Image.open(path).convert("RGBA"), dtype=np.uint8)


def lum_mean(a):
    op = a[a[:, :, 3] == 255][:, :3].astype(np.float64) / 255.0
    if len(op) == 0:
        return 0.0
    lin = np.where(op <= 0.04045, op / 12.92, ((op + 0.055) / 1.055) ** 2.4)
    return float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())


def neon_pct(a):
    op = a[a[:, :, 3] == 255][:, :3]
    if len(op) == 0:
        return 0.0
    return float((op.max(axis=1) >= 200).mean() * 100.0)


def color_count(a):
    op = a[a[:, :, 3] == 255][:, :3]
    return len({tuple(int(v) for v in c) for c in op})


def safe_border_ok(a):
    h, w = a.shape[:2]
    al = a[:, :, 3]
    return bool((al[:SAFE_MARGIN, :] == 0).all() and (al[-(SAFE_MARGIN):, :] == 0).all()
                and (al[:, :SAFE_MARGIN] == 0).all() and (al[:, -(SAFE_MARGIN):] == 0).all())


def binary_alpha_ok(a):
    return bool(set(np.unique(a[:, :, 3])).issubset({0, 255}))


def metrics(a):
    return {
        "lum": lum_mean(a),
        "neon": neon_pct(a),
        "colors": color_count(a),
        "safe": safe_border_ok(a),
        "binary": binary_alpha_ok(a),
    }


def compliant(m):
    return bool(LUM_RANGE[0] <= m["lum"] <= LUM_RANGE[1]
                and NEON_RANGE[0] <= m["neon"] <= NEON_RANGE[1]
                and COLOR_RANGE[0] <= m["colors"] <= COLOR_RANGE[1]
                and m["safe"] and m["binary"])


def _rescale_all(rgb, target):
    lo, hi = 0.01, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if lum_mean_rgb(np.clip(np.round(rgb * mid), 0, 255)) < target:
            lo = mid
        else:
            hi = mid
    return np.clip(np.round(rgb * ((lo + hi) / 2.0)), 0, 255).astype(np.uint8)


def lum_mean_rgb(rgb):
    v = rgb.astype(np.float64) / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return float((255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])).mean())


def _classes(out, op):
    o = out[op][:, :3]
    return Counter(tuple(int(v) for v in c) for c in o)


def _recolor_class(out, op, old, new):
    mask = np.all(out[:, :, :3] == np.array(old, dtype=np.uint8), axis=2) & op
    out[mask, :3] = new


def transform(a):
    """Return (out_array, changed). Leaves already-compliant icons untouched."""
    if compliant(metrics(a)):
        return a, False
    out = a.copy()
    op = out[:, :, 3] == 255
    n = int(op.sum())
    out[op, :3] = _rescale_all(out[op][:, :3], TARGET_LUM)

    # phase 2: reduce neon share when it is too high (smallest neon class first)
    guard = 0
    while neon_pct(out) > NEON_HIGH and guard < 60:
        guard += 1
        cs = [(c, k) for c, k in _classes(out, op).items() if max(c) >= 200]
        if not cs:
            break
        cs.sort(key=lambda t: (t[1], -max(t[0])))
        c, _ = cs[0]
        f = 195.0 / max(c)
        nc = tuple(int(min(255, round(v * f))) for v in c)
        _recolor_class(out, op, c, nc)

    # phase 3: raise neon share when it is too low (closest-to-200 class first)
    guard = 0
    while neon_pct(out) < NEON_LOW and guard < 60:
        guard += 1
        cs = [(c, k) for c, k in _classes(out, op).items() if 0 < max(c) < 200]
        if not cs:
            break
        cs.sort(key=lambda t: (-max(t[0]), -t[1]))
        chosen = None
        for c, k in cs:
            if neon_pct(out) + 100.0 * k / n <= 39.0:
                chosen = c
                break
        if chosen is None:
            chosen = cs[0][0]
        c = chosen
        f = 200.0 / max(c)
        nc = tuple(int(min(255, round(v * f))) for v in c)
        _recolor_class(out, op, c, nc)

    return out, bool(not np.array_equal(out, a))


def icon_paths():
    files = sorted(SPRITES.glob("skill_*.png")) + sorted(SPRITES.glob("buff_*.png"))
    return files


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--check", action="store_true", help="report only, write nothing")
    ap_.add_argument("--out-dir", default=None, help="write transformed icons here instead of in place")
    args = ap_.parse_args()

    files = icon_paths()
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir is not None and not args.check:
        out_dir.mkdir(parents=True, exist_ok=True)

    all_ok = bool(files)
    changed = 0
    for p in files:
        a = arr_of(p)
        before = metrics(a)
        out, ch = transform(a)
        after = metrics(out)
        ok = compliant(after)
        all_ok = all_ok and ok
        # F-01: write only after the compliance verdict; a failing icon is left untouched
        if not args.check and ok and (ch or out_dir is not None):
            dest = (out_dir / p.name) if out_dir is not None else p
            Image.fromarray(out, "RGBA").save(dest, format="PNG")
            if ch:
                changed += 1
        print("icon %-30s lum=%6.2f->%6.2f neon=%5.1f%%->%5.1f%% colors=%2d->%2d safe=%d binary=%d -> %s"
              % (p.name, before["lum"], after["lum"], before["neon"], after["neon"],
                 before["colors"], after["colors"], int(after["safe"]), int(after["binary"]),
                 "OK" if ok else "FAIL (not written)"))
    print("icons_ok= %d" % int(all_ok))
    print("changed= %d" % changed)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
