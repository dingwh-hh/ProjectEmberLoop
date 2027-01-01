# -*- coding: utf-8 -*-
"""IT-011 4b / IT-014 4b: deterministic post-processing for the 7 target icons.

IT-011 converged all 13 skill / buff icons to the unified band (art/ART.md 4.1.0
§4.4 group 4b):
  - luminance mean (WCAG relative luminance x 255, opaque pixels) in [40, 90];
  - neon share (opaque pixels with max(R,G,B) >= 200) in [10%, 40%];
  - 8-24 colours, 2 px transparent safe border, binary alpha.

IT-014 4.4.0 §4.4 4b only redraws / brightens the 7 dark icons and tightens the
target for those 7 (the other 6 skill icons stay byte-for-byte untouched):
  - luminance mean >= 55 and <= 90;
  - share of opaque pixels with luminance < 25 is <= 25%;
  - neon share [10%, 40%], 8-24 colours, 2 px safe border, binary alpha unchanged.

Method (no AI re-generation, fully deterministic):
  1. only the 7 TARGET_ICONS are processed; an icon already satisfying every
     target constraint is left byte-for-byte untouched (idempotent);
  2. lift every colour class below LIFT_FLOOR luminance to LIFT_FLOOR;
  3. if the neon share is too high, pull the smallest neon colour class down to
     max channel 199 (never dropping the dark share over DARK_SHARE_MAX);
  4. raise the mean luminance to TARGET_LUM without adding neon pixels: neon
     classes are scaled up (they stay neon), non-neon classes are desaturated
     toward their max channel (max stays < 200, luminance rises).
  Alpha is never modified, so the safe border and binary alpha are preserved by
  construction.  All colour classes are processed in sorted order, no randomness.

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

# IT-014 4.4.0 §4.4 4b: only these 7 icons are brightened; the other 6 skill icons
# stay byte-for-byte untouched.
TARGET_ICONS = (
    "skill_pierce.png",
    "skill_damage_percent.png",
    "skill_armor.png",
    "skill_fire_rate_percent.png",
    "buff_armor.png",
    "buff_max_hp.png",
    "buff_move_speed_percent.png",
)

LUM_RANGE = (55.0, 90.0)
NEON_RANGE = (10.0, 40.0)
COLOR_RANGE = (8, 24)
SAFE_MARGIN = 2
DARK_LUM = 25.0
DARK_SHARE_MAX = 25.0
TARGET_LUM = 68.0
LIFT_FLOOR = 30.0
NEON_HIGH = 38.0
NEON_LOW = 12.0
NEON_CHANNEL = 200
DESAT_STEP = 0.12
NEON_UP_STEP = 1.08


def arr_of(path):
    return np.array(Image.open(path).convert("RGBA"), dtype=np.uint8)


def _wcag(rgb):
    v = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def lum_rgb(c):
    return float(_wcag(np.array(c, dtype=np.float64)))


def lum_mean(a):
    op = a[a[:, :, 3] == 255][:, :3]
    if len(op) == 0:
        return 0.0
    return float(_wcag(op).mean())


def dark_pct(a):
    op = a[a[:, :, 3] == 255][:, :3]
    if len(op) == 0:
        return 0.0
    return float((_wcag(op) < DARK_LUM).mean() * 100.0)


def neon_pct(a):
    op = a[a[:, :, 3] == 255][:, :3]
    if len(op) == 0:
        return 0.0
    return float((op.max(axis=1) >= NEON_CHANNEL).mean() * 100.0)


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
        "dark": dark_pct(a),
        "neon": neon_pct(a),
        "colors": color_count(a),
        "safe": safe_border_ok(a),
        "binary": binary_alpha_ok(a),
    }


def compliant(m):
    return bool(LUM_RANGE[0] <= m["lum"] <= LUM_RANGE[1]
                and m["dark"] <= DARK_SHARE_MAX
                and NEON_RANGE[0] <= m["neon"] <= NEON_RANGE[1]
                and COLOR_RANGE[0] <= m["colors"] <= COLOR_RANGE[1]
                and m["safe"] and m["binary"])


# --- class-level helpers (operate on {rgb_tuple: pixel_count}) ---------------
def _class_counts(a):
    op = a[:, :, 3] == 255
    rgb = a[:, :, :3][op]
    cnt = Counter(tuple(int(v) for v in c) for c in rgb)
    return dict(cnt), int(op.sum())


def _collapse(items):
    out = {}
    for c, k in items:
        out[c] = out.get(c, 0) + k
    return out


def _scale_to_lum(c, target):
    """Smallest uniform sRGB multiplier that lifts colour c to luminance >= target."""
    if lum_rgb(c) >= target:
        return c
    lo, hi = 1.0, 20.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        nc = tuple(int(min(255, round(v * mid))) for v in c)
        if lum_rgb(nc) < target:
            lo = mid
        else:
            hi = mid
    m = (lo + hi) / 2.0
    return tuple(int(min(255, round(v * m))) for v in c)


def _desat(c, t):
    """Move the non-max channels toward the max channel (max channel unchanged)."""
    m = max(c)
    return tuple(int(round(v + (m - v) * t)) for v in c)


def _scale_max(c, new_max):
    m = max(c)
    if m == 0:
        return c
    f = float(new_max) / float(m)
    return tuple(int(min(255, round(v * f))) for v in c)


def _class_stats(classes, npx):
    lum = sum(lum_rgb(c) * k for c, k in classes.items()) / npx
    dark = sum(k for c, k in classes.items() if lum_rgb(c) < DARK_LUM) * 100.0 / npx
    neon = sum(k for c, k in classes.items() if max(c) >= NEON_CHANNEL) * 100.0 / npx
    return lum, dark, neon


def _build_mapping(orig_cnt, npx):
    """Deterministic original-colour -> final-colour map (or None if unchanged)."""
    # phase 1: lift dark colour classes to LIFT_FLOOR
    cur = {c: (_scale_to_lum(c, LIFT_FLOOR) if lum_rgb(c) < LIFT_FLOOR else c)
           for c in orig_cnt}
    classes = _collapse((cur[c], k) for c, k in sorted(orig_cnt.items()))

    # phase 2: reduce neon share when it is too high
    guard = 0
    while _class_stats(classes, npx)[2] > NEON_HIGH and guard < 80:
        guard += 1
        neon_classes = [(c, k) for c, k in classes.items() if max(c) >= NEON_CHANNEL]
        if not neon_classes:
            break
        # prefer the smallest class whose pull-down does not push dark share > limit
        cands = []
        for c, k in neon_classes:
            nc = _scale_max(c, NEON_CHANNEL - 1)
            trial = dict(classes)
            del trial[c]
            trial[nc] = trial.get(nc, 0) + k
            _, dark, _ = _class_stats(trial, npx)
            cands.append((k, -max(c), dark <= DARK_SHARE_MAX, c))
        cands.sort()
        pick = None
        for k, _, dark_ok, c in cands:
            if dark_ok:
                pick = c
                break
        if pick is None:
            pick = cands[0][3]
        k = classes.pop(pick)
        nc = _scale_max(pick, NEON_CHANNEL - 1)
        classes[nc] = classes.get(nc, 0) + k
        for oc in cur:
            if cur[oc] == pick:
                cur[oc] = nc

    # phase 3: raise mean luminance to TARGET_LUM without adding neon pixels
    for _ in range(400):
        lum, dark, neon = _class_stats(classes, npx)
        if lum >= TARGET_LUM:
            break
        new_items = []
        step_map = {}
        for c in sorted(classes):
            k = classes[c]
            if max(c) >= NEON_CHANNEL:
                m = min(NEON_UP_STEP, 255.0 / max(c)) if max(c) else 1.0
                nc = tuple(int(min(255, round(v * m))) for v in c)
            else:
                nc = _desat(c, DESAT_STEP)
            new_items.append((nc, k))
            step_map[c] = nc
        new_classes = _collapse(new_items)
        if new_classes == classes:
            break
        classes = new_classes
        for oc in cur:
            cur[oc] = step_map.get(cur[oc], cur[oc])

    return cur


def transform(a):
    """Return (out_array, changed). Leaves already-compliant icons untouched."""
    if compliant(metrics(a)):
        return a, False

    orig_cnt, npx = _class_counts(a)
    mapping = _build_mapping(orig_cnt, npx)
    out = a.copy()
    op = out[:, :, 3] == 255
    rgb = out[:, :, :3]
    for oc in sorted(orig_cnt):
        nc = mapping.get(oc, oc)
        if nc == oc:
            continue
        mask = (rgb == np.array(oc, dtype=np.uint8)).all(axis=2) & op
        out[mask, :3] = nc
    return out, bool(not np.array_equal(out, a))


def icon_paths():
    out = []
    for name in TARGET_ICONS:
        p = SPRITES / name
        if p.exists():
            out.append(p)
    return out


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--check", action="store_true", help="report only, write nothing")
    ap_.add_argument("--out-dir", default=None, help="write transformed icons here instead of in place")
    args = ap_.parse_args()

    files = icon_paths()
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir is not None and not args.check:
        out_dir.mkdir(parents=True, exist_ok=True)

    all_ok = bool(files) and len(files) == len(TARGET_ICONS)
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
        print("icon %-30s lum=%6.2f->%6.2f dark25=%5.1f%%->%5.1f%% neon=%5.1f%%->%5.1f%% "
              "colors=%2d->%2d safe=%d binary=%d -> %s"
              % (p.name, before["lum"], after["lum"], before["dark"], after["dark"],
                 before["neon"], after["neon"], before["colors"], after["colors"],
                 int(after["safe"]), int(after["binary"]),
                 "OK" if ok else "FAIL (not written)"))
    print("icons_ok= %d" % int(all_ok))
    print("changed= %d" % changed)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
