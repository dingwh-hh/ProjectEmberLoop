# -*- coding: utf-8 -*-
"""IT-009 S4-B1: Qwen-Image 2512 raw candidates -> 32x32 subway tiles via art_postprocess ops.

Deterministic post-processing (palette quantise / seamless wrap / luminance band / neon-noise
cleanup / dark-base share / decor background removal). Never calls the model; the model output
path is supplied per asset in the selection JSON so every output traces back to a seed.

Usage:
    python art/scripts/build_tiles_subway_qwen.py --selection .cache/evidence/IT-009/b1/tiles_selection.json
    python art/scripts/build_tiles_subway_qwen.py --inspect <raw.png> --palette floor|wall|decor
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
TILE_DIR = ROOT / "client" / "Art" / "Sprites" / "Tiles"

DARK4 = ["#0b0b1a", "#1b1440", "#2a1d5a", "#3a1f6e"]
MIDPURPLE = "#5c2a8f"

PALETTES = {
    "floor": ["#0b0b1a", "#1b1440", "#2a1d5a", "#3a1f6e", "#5c2a8f", "#0a5566",
              "#0b8ea0", "#00f0ff", "#9d4edd", "#9df7ff", "#c77dff", "#e8f6ff"],
    "floor_02": ["#0b0b1a", "#1b1440", "#2a1d5a", "#3a1f6e", "#5c2a8f", "#0a5566",
                 "#0b8ea0", "#00f0ff", "#ffe14d", "#a01560", "#5a0f45", "#9df7ff"],
    "wall": ["#0b0b1a", "#1b1440", "#2a1d5a", "#3a1f6e", "#5c2a8f", "#0a5566",
             "#0b8ea0", "#00f0ff", "#9d4edd", "#9df7ff", "#c77dff", "#e8f6ff"],
    "decor": ["#0b0b1a", "#1b1440", "#2a1d5a", "#3a1f6e", "#5c2a8f", "#0a5566",
              "#0a6c7c", "#00a4b0", "#7a3bb8", "#7e3fc0", "#45b6c4", "#4b2376"],
}

NEON_CHANNEL = 200
T6B_DARK4_PCT = 70.0
T6B_MIDPURPLE_PCT = 30.0

def lum_of(rgb):
    c = np.array(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(255.0 * (0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]))


def hex_rgb(h):
    return ap.hex_rgb(h)


def lum_vec(arr):
    rgb = arr[:, :, :3].astype(np.float64) / 255.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[:, :, 0] + 0.7152 * lin[:, :, 1] + 0.0722 * lin[:, :, 2])


def measure(arr):
    alpha = arr[:, :, 3]
    opaque = arr[alpha == 255][:, :3]
    n = int(len(opaque))
    if n == 0:
        return {"mean": 0.0, "neon_pct": 0.0, "opaque_px": 0, "colors": 0}
    c = opaque.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lum = 255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])
    neon_px = int((opaque.max(axis=1) >= NEON_CHANNEL).sum())
    return {
        "mean": float(lum.mean()),
        "neon_pct": neon_px * 100.0 / n,
        "opaque_px": n,
        "colors": int(len(set(map(tuple, opaque)))),
    }


def cluster_sizes(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                q = deque([(y, x)])
                seen[y, x] = True
                cells = []
                while q:
                    cy, cx = q.popleft()
                    cells.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                q.append((ny, nx))
                out.append(cells)
    out.sort(key=len, reverse=True)
    return out


def neighbor_p90(arr):
    opaque = arr[:, :, 3] == 255
    lum = lum_vec(arr)
    diffs = []
    h, w = opaque.shape
    for y in range(h):
        for x in range(w):
            if not opaque[y, x]:
                continue
            if x + 1 < w and opaque[y, x + 1]:
                diffs.append(abs(lum[y, x] - lum[y, x + 1]))
            if y + 1 < h and opaque[y + 1, x]:
                diffs.append(abs(lum[y, x] - lum[y + 1, x]))
    return float(np.percentile(diffs, 90)) if diffs else 0.0


def color_counts(arr):
    opaque = arr[:, :, 3] == 255
    cols, cnt = np.unique(arr[opaque][:, :3], axis=0, return_counts=True)
    return {tuple(int(v) for v in c): int(n) for c, n in zip(cols, cnt)}


def remap_color(arr, src, dst, limit=None):
    """Replace opaque pixels of exact colour src with dst (optionally first `limit` in row-major)."""
    m = (arr[:, :, 3] == 255) & (arr[:, :, 0] == src[0]) & (arr[:, :, 1] == src[1]) & (arr[:, :, 2] == src[2])
    if limit is None:
        arr[m, 0], arr[m, 1], arr[m, 2] = dst
        return int(m.sum())
    ys, xs = np.where(m)
    k = min(int(limit), len(xs))
    for i in range(k):
        arr[ys[i], xs[i], 0], arr[ys[i], xs[i], 1], arr[ys[i], xs[i], 2] = dst
    return k


def nearest_of(rgb, candidates):
    c = np.array(rgb, dtype=np.int64)
    return min(candidates, key=lambda p: (int(((c - np.array(p, dtype=np.int64)) ** 2).sum()), p))


def flood_remove_white(arr, threshold=228):
    """Remove near-white background connected to the border; return RGBA array with binary alpha."""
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


def clean_neon_noise(arr, palette, dark_targets):
    """T3/T4 denoise: remap isolated (<=2 px) neon clusters and excess clusters to dark palette colours."""
    opaque = arr[:, :, 3] == 255
    neon = (arr[:, :, :3].max(axis=2) >= NEON_CHANNEL) & opaque
    clusters = cluster_sizes(neon)
    if not clusters:
        return arr
    to_fix = []
    isolated = [c for c in clusters if len(c) <= 2]
    to_fix.extend(isolated)
    remaining = len(clusters) - len(isolated)
    if remaining > 6:
        for c in sorted([c for c in clusters if len(c) > 2], key=len):
            if remaining <= 6:
                break
            to_fix.append(c)
            remaining -= 1
    for cells in to_fix:
        for (y, x) in cells:
            rgb = tuple(int(v) for v in arr[y, x, :3])
            dst = nearest_of(rgb, dark_targets)
            arr[y, x, 0], arr[y, x, 1], arr[y, x, 2] = dst
    return arr


def ensure_min_colors(arr, palette, lo=8, chunk=8):
    """Split a few pixels of the dominant colour into unused palette entries until >= lo colours.

    Unused palette entries are taken in palette order, so the DARK4 entries (listed first for
    floor/wall palettes) are filled before non-dark shades and the dark-base share is preserved.
    """
    pal = [hex_rgb(c) for c in palette]
    for _ in range(64):
        counts = color_counts(arr)
        if len(counts) >= lo:
            break
        used = set(counts)
        unused = [c for c in pal if c not in used]
        if not unused:
            break
        src = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
        if counts[src] <= chunk + 4:
            break
        remap_color(arr, src, unused[0], limit=chunk)
    return arr


def enforce_dark4(arr, palette, min_pct=70.0):
    """Remap non-dark4 pixels (lowest-luminance first) into dark4 until the share reaches min_pct."""
    dark_set = set(hex_rgb(c) for c in DARK4)
    opaque = arr[:, :, 3] == 255
    total = int(opaque.sum())
    counts = color_counts(arr)
    dark_px = sum(n for c, n in counts.items() if c in dark_set)
    need = int(np.ceil(min_pct / 100.0 * total)) - dark_px
    if need <= 0:
        return arr
    non_dark = [(lum_of(c), c) for c in counts if c not in dark_set]
    non_dark.sort()
    for _, c in non_dark:
        if need <= 0:
            break
        present = color_counts(arr).get(c, 0)
        if present == 0:
            continue
        dst = nearest_of(c, sorted(dark_set))
        k = remap_color(arr, c, dst, limit=min(present, need))
        need -= k
    return arr


def enforce_midpurple_max(arr, max_pct=30.0):
    opaque = arr[:, :, 3] == 255
    total = int(opaque.sum())
    mid = hex_rgb(MIDPURPLE)
    cnt = color_counts(arr).get(mid, 0)
    limit = int(np.floor(max_pct / 100.0 * total))
    if cnt <= limit:
        return arr
    dst = hex_rgb("#3a1f6e")
    remap_color(arr, mid, dst, limit=cnt - limit)
    return arr


def enforce_neon_max(arr, max_pct=20.0):
    """Remap neon-chan pixels to the dim cyan palette colour until neon share <= max_pct."""
    opaque = arr[:, :, 3] == 255
    total = int(opaque.sum())
    neon = (arr[:, :, :3].max(axis=2) >= NEON_CHANNEL) & opaque
    cnt = int(neon.sum())
    limit = int(np.floor(max_pct / 100.0 * total))
    if cnt <= limit:
        return arr
    ys, xs = np.where(neon)
    # remap brightest first (deterministic scan order by luminance then position)
    order = sorted(range(len(xs)), key=lambda i: (-float(lum_vec(arr)[ys[i], xs[i]]), int(ys[i]), int(xs[i])))
    dim = hex_rgb("#0b8ea0")
    for i in order[: cnt - limit]:
        y, x = ys[i], xs[i]
        rgb = tuple(int(v) for v in arr[y, x, :3])
        dst = nearest_of(rgb, [dim, hex_rgb("#3a1f6e"), hex_rgb("#2a1d5a")])
        arr[y, x, 0], arr[y, x, 1], arr[y, x, 2] = dst
    return arr


def adjust_mean(arr, lo, hi, palette, try_keep_colors=8):
    """Shift the WCAG mean into [lo, hi] by stepping pixels along the palette luminance ladder."""
    pal = [hex_rgb(c) for c in palette]
    pal_sorted = sorted(pal, key=lambda c: (lum_of(c), c))
    rank = {c: i for i, c in enumerate(pal_sorted)}
    for _ in range(4096):
        m = measure(arr)
        if lo <= m["mean"] <= hi:
            break
        counts = color_counts(arr)
        uniq = len(counts)
        cur = m["mean"]
        if cur < lo:
            present = [c for c in counts if c in rank and rank[c] + 1 < len(pal_sorted)]
            if not present:
                break
            # lowest-luminance colour with pixels; move one pixel at a time to next rank
            present.sort(key=lambda c: (rank[c], c))
            c = present[0]
            if counts[c] == 1 and uniq <= try_keep_colors:
                # don't drop below try_keep_colors distinct colours
                present = [x for x in present if counts[x] > 1]
                if not present:
                    break
                c = present[0]
            nxt = pal_sorted[rank[c] + 1]
        else:
            present = [c for c in counts if c in rank and rank[c] > 0]
            if not present:
                break
            present.sort(key=lambda c: (-rank[c], c))
            c = present[0]
            if counts[c] == 1 and uniq <= try_keep_colors:
                present = [x for x in present if counts[x] > 1]
                if not present:
                    break
                c = present[0]
            prv = pal_sorted[rank[c] - 1]
        remap_color(arr, c, nxt if cur < lo else prv, limit=1)
    return arr


def nudge_mean(arr, palette, lo, hi, keep=1):
    """Gently move the WCAG mean into [lo, hi] by remapping a minimal pixel subset between
    existing palette shades (never wipes a colour class; keeps >= 1 px per class)."""
    pal = [hex_rgb(c) for c in palette]
    pal_sorted = sorted(pal, key=lambda c: (lum_of(c), c))
    rank = {c: i for i, c in enumerate(pal_sorted)}
    total = int((arr[:, :, 3] == 255).sum())
    for _ in range(64):
        m = measure(arr)["mean"]
        if lo <= m <= hi:
            break
        target = lo if m < lo else hi
        need_abs = (target - m) * total
        counts = color_counts(arr)
        best = None
        for c, n in counts.items():
            if c not in rank or n <= keep:
                continue
            i = rank[c]
            rng = range(i + 1, len(pal_sorted)) if m < lo else range(i - 1, -1, -1)
            for j in rng:
                dst = pal_sorted[j]
                delta = abs(lum_of(dst) - lum_of(c))
                if delta <= 0:
                    continue
                k = int(np.ceil(need_abs / delta))
                if 1 <= k <= n - keep:
                    if best is None or k < best[0]:
                        best = (k, c, dst)
        if best is None:
            break
        k, c, dst = best
        remap_color(arr, c, dst, limit=k)
    return arr


def seam_safe_fix(arr, palette, lo=8):
    """Wrap-repair without losing distinct colours (ensure >= lo colours after the copy)."""
    for _ in range(6):
        arr = np.array(ap.fix_seamless(Image.fromarray(arr, "RGBA")))
        if len(color_counts(arr)) >= lo:
            break
        ensure_min_colors(arr, palette, lo)
    return arr


def build_floor_wall(raw_path, palette_key, kind, wall_range=(24.1, 24.95), target_shift=0.0):
    im = Image.open(raw_path).convert("RGBA")
    arr = np.array(im)
    h, w = arr.shape[:2]
    side = min(h, w)
    y0, x0 = (h - side) // 2, (w - side) // 2
    crop = arr[y0:y0 + side, x0:x0 + side]
    small = Image.fromarray(crop, "RGBA").resize((30, 30), Image.Resampling.BOX)
    sarr = np.array(small)
    sarr[:, :, 3] = 255
    canvas = np.zeros((32, 32, 4), dtype=np.uint8)
    canvas[:, :, :3] = hex_rgb("#0b0b1a")
    canvas[:, :, 3] = 255
    canvas[1:31, 1:31] = sarr
    if kind == "wall":
        # smooth luminance curve BEFORE palette quantise so the wall reaches [24.0, 25.1) without
        # collapsing the palette into a single flat colour
        canvas = np.array(ap.recalibrate_luminance(Image.fromarray(canvas, "RGBA"), target=25.5))
    im2 = ap.quantize_palette(Image.fromarray(canvas, "RGBA"), palette=PALETTES[palette_key])
    arr = np.array(im2)
    if kind == "floor":
        arr = enforce_dark4(arr, PALETTES[palette_key], T6B_DARK4_PCT)
        arr = enforce_midpurple_max(arr, T6B_MIDPURPLE_PCT)
        # keep dark4 after neon cleanup: clean to dark4 targets so share rises, not falls
        arr = clean_neon_noise(arr, PALETTES[palette_key], [hex_rgb(c) for c in DARK4])
        arr = ensure_min_colors(arr, PALETTES[palette_key], 8)
        arr = enforce_dark4(arr, PALETTES[palette_key], T6B_DARK4_PCT)
        arr = enforce_midpurple_max(arr, T6B_MIDPURPLE_PCT)
    elif kind == "wall":
        arr = nudge_mean(arr, PALETTES[palette_key], wall_range[0], wall_range[1])
        arr = enforce_neon_max(arr, 20.0)
        arr = clean_neon_noise(arr, PALETTES[palette_key], [hex_rgb("#0b8ea0"), hex_rgb("#5c2a8f")] + [hex_rgb(c) for c in DARK4[:2]])
        arr = ensure_min_colors(arr, PALETTES[palette_key], 8)
        arr = nudge_mean(arr, PALETTES[palette_key], wall_range[0], wall_range[1])
        arr = clean_neon_noise(arr, PALETTES[palette_key], [hex_rgb("#0b8ea0"), hex_rgb("#5c2a8f")] + [hex_rgb(c) for c in DARK4[:2]])
        # IT-010 group 2d: isolated opaque noise <= 5%; denoise lifts the mean, so re-calibrate the
        # wall mean into the [24.0, 25.1) band before the final seam fix.
        arr = np.array(ap.remove_isolated_noise(Image.fromarray(arr, "RGBA")))
        arr = np.array(ap.recalibrate_luminance(Image.fromarray(arr, "RGBA"), target=24.5))
        arr = seam_safe_fix(arr, PALETTES[palette_key], 8)
        arr = np.array(ap.remove_isolated_noise(Image.fromarray(arr, "RGBA")))
        arr = seam_safe_fix(arr, PALETTES[palette_key], 8)
        return arr
    # wrap-repair last so seam stays exact after palette/mean pixel remaps
    arr = seam_safe_fix(arr, PALETTES[palette_key], 8)
    return arr


def build_decor(raw_path):
    im = Image.open(raw_path).convert("RGBA")
    arr = np.array(im)
    arr = flood_remove_white(arr, 228)
    # crop to content bbox with a 4% padding
    ys, xs = np.where(arr[:, :, 3] == 255)
    if len(xs) == 0:
        raise RuntimeError("decor empty after background removal: %s" % raw_path)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = arr[y0:y1, x0:x1]
    small = Image.fromarray(crop, "RGBA").resize((26, 26), Image.Resampling.BOX)
    sarr = np.array(small)
    sarr[:, :, 3] = np.where(sarr[:, :, 3] >= 128, 255, 0)
    sarr[sarr[:, :, 3] == 0, :3] = 0
    canvas = np.zeros((32, 32, 4), dtype=np.uint8)
    canvas[3:29, 3:29] = sarr
    im2 = ap.binary_alpha(Image.fromarray(canvas, "RGBA"))
    im2 = ap.quantize_palette(im2, palette=PALETTES["decor"])
    arr = np.array(im2)
    arr = clean_neon_noise(arr, PALETTES["decor"], [hex_rgb("#2a1d5a"), hex_rgb("#3a1f6e"), hex_rgb("#0a5566")])
    arr = adjust_mean(arr, 2.0, 17.5, PALETTES["decor"])
    arr = ensure_min_colors(arr, PALETTES["decor"], 8)
    arr = adjust_mean(arr, 2.0, 17.5, PALETTES["decor"], try_keep_colors=8)
    arr = ensure_min_colors(arr, PALETTES["decor"], 8)
    # IT-010 group 2d: isolated opaque noise <= 5% (decor tiles).
    arr = np.array(ap.remove_isolated_noise(Image.fromarray(arr, "RGBA")))
    arr = ensure_min_colors(arr, PALETTES["decor"], 8)
    arr = np.array(ap.remove_isolated_noise(Image.fromarray(arr, "RGBA")))
    return arr


def isolated_noise_pct(arr):
    """IT-010 audit definition: opaque pixels whose 4-neighbours have no same-colour opaque pixel."""
    op = arr[:, :, 3] > 0
    rgb = arr[:, :, :3].astype(np.int32)
    h, w = op.shape
    iso = 0
    for y in range(h):
        for x in range(w):
            if not op[y, x]:
                continue
            nbr = 0
            same = 0
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and op[ny, nx]:
                    nbr += 1
                    if (rgb[ny, nx] == rgb[y, x]).all():
                        same += 1
            if nbr > 0 and same == 0:
                iso += 1
    return 100.0 * iso / max(1, int(op.sum()))


def report(name, arr, kind):
    m = measure(arr)
    neon = (arr[:, :, :3].max(axis=2) >= NEON_CHANNEL) & (arr[:, :, 3] == 255)
    clusters = cluster_sizes(neon)
    isolated = sum(1 for c in clusters if len(c) <= 2)
    p90 = neighbor_p90(arr)
    seam = bool(np.array_equal(arr[:, 31, :], arr[:, 0, :]) and np.array_equal(arr[31, :, :], arr[0, :, :]))
    counts = color_counts(arr)
    dark_set = set(hex_rgb(c) for c in DARK4)
    dark_pct = 100.0 * sum(n for c, n in counts.items() if c in dark_set) / max(1, m["opaque_px"])
    mid_pct = 100.0 * counts.get(hex_rgb(MIDPURPLE), 0) / max(1, m["opaque_px"])
    noise_pct = isolated_noise_pct(arr)
    print("%-26s kind=%-5s mean=%6.2f colors=%2d neon=%5.1f%% opaque=%4d seam=%d "
          "clusters=%d isolated=%d p90=%5.2f dark4=%5.1f%% mid=%5.1f%% iso_noise=%5.1f%%"
          % (name, kind, m["mean"], m["colors"], m["neon_pct"], m["opaque_px"], int(seam),
             len(clusters), isolated, p90, dark_pct, mid_pct, noise_pct))
    return {"mean": m["mean"], "colors": m["colors"], "neon_pct": m["neon_pct"], "opaque_px": m["opaque_px"],
            "seamless": seam, "clusters": len(clusters), "isolated": isolated, "p90": p90,
            "dark4_pct": dark_pct, "mid_purple_pct": mid_pct, "iso_noise_pct": noise_pct}


KIND = {
    "tile_subway_floor_01": ("floor", "floor"),
    "tile_subway_floor_02": ("floor_02", "floor"),
    "tile_subway_wall_01": ("wall", "wall"),
    "tile_subway_decor_01": ("decor", "decor"),
    "tile_subway_decor_02": ("decor", "decor"),
}


def build_one(asset, raw_path):
    palette_key, kind = KIND[asset]
    if kind == "decor":
        arr = build_decor(raw_path)
    elif kind == "wall":
        arr = build_floor_wall(raw_path, palette_key, "wall", wall_range=(24.1, 24.95))
    else:
        arr = build_floor_wall(raw_path, palette_key, "floor")
    return arr


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON list of {asset, raw} chosen candidates")
    ap_.add_argument("--out-dir", default=str(TILE_DIR))
    ap_.add_argument("--inspect", help="raw png to inspect only")
    ap_.add_argument("--asset", help="asset name for --inspect")
    args = ap_.parse_args()
    if args.inspect:
        asset = args.asset or "tile_subway_floor_01"
        arr = build_one(asset, args.inspect)
        report(asset + " (inspect)", arr, KIND[asset][1])
        return 0
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for item in sel:
        asset, raw = item["asset"], item["raw"]
        arr = build_one(asset, raw)
        Image.fromarray(arr, "RGBA").save(out_dir / (asset + ".png"), format="PNG", optimize=False)
        report(asset, arr, KIND[asset][1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
