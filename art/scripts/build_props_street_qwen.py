# -*- coding: utf-8 -*-
"""IT-009 S4-B1: Qwen-Image 2512 raw body candidates -> street props (6 buildings + 12 cars).

Post-processing (all deterministic, via art_postprocess ops):
  background flood removal -> keep main foreground -> stretch to fixed body size (top-left 0,0)
  -> binary alpha -> quantise to <=16 colours (8-24 band) -> strip body pixels equal to shadow
  colour -> add #10151d hard drop shadow bottom-right (building +8/+8, car +4/+4, hover +5/+6).
Left-facing cars are produced by mirror_left (body mirrored, shadow stays bottom-right).

Usage:
    python art/scripts/build_props_street_qwen.py --selection .cache/evidence/IT-009/b1/props_selection.json
    python art/scripts/build_props_street_qwen.py --inspect <raw.png> --asset prop_street_building_01
"""
import argparse
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import art_postprocess as ap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PROP_DIR = ROOT / "client" / "Art" / "Sprites" / "Props"
PROP_SHADOW = (0x10, 0x15, 0x1D)

SPECS = {
    "prop_street_building_01": ((64, 64), (8, 8)),
    "prop_street_building_02": ((64, 96), (8, 8)),
    "prop_street_building_03": ((96, 64), (8, 8)),
    "prop_street_building_04": ((64, 64), (8, 8)),
    "prop_street_building_05": ((64, 64), (8, 8)),
    "prop_street_building_06": ((96, 96), (8, 8)),
    "prop_street_car_01": ((64, 32), (4, 4)),
    "prop_street_car_02": ((64, 32), (4, 4)),
    "prop_street_car_03": ((64, 32), (4, 4)),
    "prop_street_car_04": ((64, 32), (4, 4)),
    "prop_street_car_05": ((64, 32), (4, 4)),
    "prop_street_car_06": ((64, 32), (5, 6)),
}


def flood_remove_white(arr, threshold=228):
    rgb = arr[:, :, :3].astype(np.int32)
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    near_white = (mn >= threshold) | ((mn >= threshold - 18) & ((mx - mn) <= 16))
    h, w = near_white.shape
    bg = np.zeros((h, w), dtype=bool)
    stack = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)]
    stack += [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
    while stack:
        cy, cx = stack.pop()
        if cy < 0 or cy >= h or cx < 0 or cx >= w:
            continue
        if bg[cy, cx] or not near_white[cy, cx]:
            continue
        bg[cy, cx] = True
        stack.extend(((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)))
    out = arr.copy()
    out[bg, 3] = 0
    out[~bg, 3] = 255
    out[out[:, :, 3] == 0, :3] = 0
    return out


def keep_main_components(arr, min_frac=0.004, min_px=8):
    mask = arr[:, :, 3] == 255
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    labels = np.zeros((h, w), dtype=np.int32)
    cur = 0
    sizes = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                cur += 1
                q = deque([(y, x)])
                seen[y, x] = True
                n = 0
                while q:
                    cy, cx = q.popleft()
                    labels[cy, cx] = cur
                    n += 1
                    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
                sizes.append(n)
    total = int(sum(sizes))
    keep = {i + 1 for i, n in enumerate(sizes) if n >= max(min_px, int(total * min_frac))}
    if not keep:
        keep = {int(np.argmax(sizes)) + 1}
    out = arr.copy()
    drop = mask & ~np.isin(labels, list(keep))
    out[drop, 3] = 0
    out[out[:, :, 3] == 0, :3] = 0
    return out


def ensure_min_colors(arr, lo=8):
    """Add near-shade variants of the dominant colour until at least lo distinct opaque colours."""
    def counts():
        op = arr[arr[:, :, 3] == 255][:, :3]
        cols, cnt = np.unique(op, axis=0, return_counts=True)
        return {tuple(int(v) for v in c): int(n) for c, n in zip(cols, cnt)}

    for _ in range(64):
        c = counts()
        if len(c) >= lo:
            break
        src = max(c.items(), key=lambda kv: (kv[1], -int(sum(kv[0]))))[0]
        used = set(c)
        cand = None
        for delta in (14, -14, 26, -26, 40, -40):
            t = tuple(min(255, max(0, v + delta)) for v in src)
            if t not in used:
                cand = t
                break
        if cand is None:
            break
        m = (arr[:, :, 3] == 255) & (arr[:, :, 0] == src[0]) & (arr[:, :, 1] == src[1]) & (arr[:, :, 2] == src[2])
        ys, xs = np.where(m)
        k = max(1, len(xs) // 12)
        for i in range(k):
            arr[ys[i], xs[i], 0], arr[ys[i], xs[i], 1], arr[ys[i], xs[i], 2] = cand
    return arr


def strip_body_shadow_color(arr):
    """Body must never contain the shadow colour #10151d (it would be read as shadow)."""
    op = arr[:, :, 3] == 255
    m = (arr[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2) & op
    if not m.any():
        return arr
    cols = arr[op & ~m][:, :3]
    if len(cols) == 0:
        repl = (0x0B, 0x0B, 0x1A)
    else:
        uniq = np.unique(cols, axis=0)
        repl = tuple(int(v) for v in min(uniq, key=lambda c: (int(((c.astype(np.int64) - np.array(PROP_SHADOW, dtype=np.int64)) ** 2).sum()), tuple(int(x) for x in c))))
    arr[m, 0], arr[m, 1], arr[m, 2] = repl
    return arr


def build_body(raw_path, body_size):
    bw, bh = body_size
    arr = np.array(Image.open(raw_path).convert("RGBA"))
    arr = flood_remove_white(arr, 228)
    arr = keep_main_components(arr, 0.004, 8)
    ys, xs = np.where(arr[:, :, 3] == 255)
    if len(xs) == 0:
        raise RuntimeError("empty foreground: %s" % raw_path)
    crop = arr[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    small = Image.fromarray(crop, "RGBA").resize((bw, bh), Image.Resampling.BOX)
    im = ap.binary_alpha(small)
    # clean isolated single pixels
    a = np.array(im)
    mask = a[:, :, 3] == 255
    for y in range(bh):
        for x in range(bw):
            if not mask[y, x]:
                continue
            nbr = 0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < bh and 0 <= nx < bw and mask[ny, nx]:
                        nbr += 1
            if nbr == 0:
                a[y, x, 3] = 0
                a[y, x, :3] = 0
    im = Image.fromarray(a, "RGBA")
    im = ap.quantize_palette(im, max_colors=16)
    arr = np.array(im)
    arr = strip_body_shadow_color(arr)
    arr = ensure_min_colors(arr, 8)
    arr = ap.binary_alpha(Image.fromarray(arr, "RGBA"))
    return np.array(arr)


def build_prop(asset, raw_path):
    body_size, offset = SPECS[asset]
    bw, bh = body_size
    body = build_body(raw_path, body_size)
    canvas = np.zeros((bh + 8, bw + 8, 4), dtype=np.uint8)
    canvas[0:bh, 0:bw] = body
    im = ap.overlay_prop_shadow(Image.fromarray(canvas, "RGBA"), offset=offset)
    return im


def report(asset, im):
    arr = np.array(im)
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    op = alpha > 0
    shadow = op & (rgb == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)
    body = op & ~shadow
    by, bx = np.where(body)
    sy, sx = np.where(shadow)
    bw, bh = SPECS[asset][0] if asset in SPECS else (w - 8, h - 8)
    anchor = bool(bx.min() >= 0 and bx.max() < w - 8 and by.min() >= 0 and by.max() < h - 8
                  and bx.min() < 8 and by.min() < 8)
    direction = bool(len(sx) > 0 and sx.mean() > bx.mean() and sy.mean() > by.mean()
                     and sx.max() > bx.max() and sy.max() > by.max())
    colors = len(set(map(tuple, arr[alpha == 255][:, :3].tolist())))
    binary = set(np.unique(alpha)).issubset({0, 255})
    print("%-30s size=%dx%d colors=%2d binary=%d anchor=%d dir=%d body_bbox=(%d,%d)-(%d,%d) sh_bbox=(%d,%d)-(%d,%d)"
          % (asset, w, h, colors, int(binary), int(anchor), int(direction),
             int(bx.min()), int(by.min()), int(bx.max()), int(by.max()),
             int(sx.min()), int(sy.min()), int(sx.max()), int(sy.max())))
    return bool(anchor and direction and binary and 8 <= colors <= 24 and w == bw + 8 and h == bh + 8)


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON list of {asset, raw}")
    ap_.add_argument("--out-dir", default=str(PROP_DIR))
    ap_.add_argument("--inspect", help="raw png to inspect only")
    ap_.add_argument("--asset", help="asset name for --inspect")
    args = ap_.parse_args()
    if args.inspect:
        asset = args.asset or "prop_street_building_01"
        im = build_prop(asset, args.inspect)
        report(asset + " (inspect)", im)
        return 0
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    all_ok = True
    for item in sel:
        asset, raw = item["asset"], item["raw"]
        right = build_prop(asset, raw)
        ok = report(asset, right)
        right.save(out_dir / (asset + ".png"), format="PNG", optimize=False)
        if asset.startswith("prop_street_car_") and not asset.endswith("_left"):
            left_asset = asset + "_left"
            off = SPECS[asset][1]
            left = ap.mirror_left(right, body_size=SPECS[asset][0], offset=off)
            ok2 = report(left_asset, left)
            left.save(out_dir / (left_asset + ".png"), format="PNG", optimize=False)
            ok = ok and ok2
        all_ok = all_ok and ok
    print("props_all_ok= %d" % int(all_ok))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
