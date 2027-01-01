# -*- coding: utf-8 -*-
"""IT-009 S4-B1: Qwen-Image 2512 raw body candidates -> street props (6 buildings + 12 cars).

Post-processing (all deterministic, via art_postprocess ops):
  background flood removal -> keep main foreground -> stretch to fixed body size (top-left 0,0)
  -> binary alpha -> quantise to <=16 colours (8-24 band) -> strip body pixels equal to shadow
  colour -> canvas = body + transparent 8 px right / bottom margin (IT-013 4.3.0: no shadow).
Left-facing cars are produced by mirror_left (body mirrored, shadowless).

Usage:
    python art/scripts/build_props_street_qwen.py --selection .cache/evidence/IT-009/b1/props_selection.json
    python art/scripts/build_props_street_qwen.py --inspect <raw.png> --asset prop_street_building_01
    python art/scripts/build_props_street_qwen.py --cars --selection <cars_selection.json>
    python art/scripts/build_props_street_qwen.py --cars --car-raw prop_street_car_01=<raw.png> ...
    python art/scripts/build_props_street_qwen.py --buildings --selection <buildings_selection.json>
    python art/scripts/build_props_street_qwen.py --buildings --building-raw prop_street_building_01=<raw.png> ...

The --cars channel builds the 12 top-down car props (right + mirrored _left) and asserts the
IT-010 group 6 metrics (sym_tb >= 0.90, row_asym <= 0.05, half-region width ratio deviation
<= 0.10, body 64x32 on 72x40 canvas, IT-013 4.3.0 transparent right / bottom 8 px margin
(no opaque pixels) and zero #10151d pixels, mirror IoU 1.000, body
luminance in [6.0, 16.0], scene palette overlap >= 5); it exits non-zero and writes nothing
when any assertion fails.

The --buildings channel (IT-012 2c) builds the 6 top-down building props with the scene palette
alignment disabled (buildings keep their own palette, no 5-colour mapping) and asserts the
top-down metrics (sym_tb >= 0.90, row_asym <= 0.05, half_dev <= 0.10, body bbox == canvas minus
the 8 px margin, IT-013 4.3.0 transparent right / bottom 8 px margin (no opaque pixels) and
zero #10151d pixels, body luminance in [6.0, 16.0], 8-24
colours); it exits non-zero and writes nothing when any assertion fails.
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
SCENE_PATH = ROOT / "client" / "Art" / "Sprites" / "Scenes" / "scene_street_01.png"
PROP_SHADOW = (0x10, 0x15, 0x1D)

# IT-010 group 2c: body palette alignment. These 5 scene_street_01 colours are guaranteed to be
# present in the rebuilt scene (build_scene_street_qwen.py surface shades + fixed wall tone);
# every prop body maps 5 of its colour classes to them so the palette overlap reaches >= 5.
SHARED_SCENE_COLOURS = ("#112136", "#16293f", "#1c354b", "#1c3b50", "#2e394e")
CAR_ASSETS = tuple("prop_street_car_%02d" % i for i in range(1, 7))
CAR_BODY = (64, 32)
CAR_CANVAS = (72, 40)
BUILDING_ASSETS = tuple("prop_street_building_%02d" % i for i in range(1, 7))
# IT-014 4.4.0: natural shadow on the 6 buildings (light top-left -> shadow bottom-right).
BLD_SHADOW = (0x16, 0x1D, 0x2B)
BLD_SHADOW_OFFSET = (4, 4)
ROOF_OUTLINE_ASSETS = ("prop_street_building_01", "prop_street_building_04")
ROOF_EDGE_LUM_MIN = 8.0
ROOF_EDGE_DARK_LUM = 12.0
ROOF_EDGE_DARK_SHARE_MAX = 0.25
ROOF_HUE_MAX_DIFF = 10.0
ROOF_LUM_GAIN_MIN = 2.0


def _wcag_lum(rgb):
    c = np.array(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def scene_palette():
    arr = np.array(Image.open(SCENE_PATH).convert("RGBA"))
    return {tuple(int(v) for v in c) for c in np.unique(arr[:, :, :3].reshape(-1, 3), axis=0)}


def align_scene_palette(arr, shared=SHARED_SCENE_COLOURS):
    """Map 5 distinct body colour classes onto 5 colours present in the street scene.

    Deterministic: for each target colour pick the unused body class minimising
    count * |luminance difference| so the body luminance mean barely moves. Idempotent once all
    target colours are already present.
    """
    op = arr[:, :, 3] == 255
    if not op.any():
        return arr
    cols, cnt = np.unique(arr[op][:, :3], axis=0, return_counts=True)
    used = {tuple(int(v) for v in c) for c in cols}
    targets = [ap.hex_rgb(c) for c in shared if ap.hex_rgb(c) not in used]
    if not targets:
        return arr
    pairs = []
    for ti, t in enumerate(targets):
        t_lum = float(_wcag_lum(np.array(t, dtype=np.float64)))
        for ci, c in enumerate(cols):
            c_lum = float(_wcag_lum(c.astype(np.float64)))
            pairs.append((abs(t_lum - c_lum) * int(cnt[ci]), ti, ci))
    pairs.sort()
    taken_t, taken_c = set(), set()
    mapping = {}
    for _, ti, ci in pairs:
        if ti in taken_t or ci in taken_c:
            continue
        taken_t.add(ti)
        taken_c.add(ci)
        mapping[tuple(int(v) for v in cols[ci])] = targets[ti]
        if len(taken_t) == len(targets):
            break
    out = arr.copy()
    for src, dst in mapping.items():
        m = op & (arr[:, :, 0] == src[0]) & (arr[:, :, 1] == src[1]) & (arr[:, :, 2] == src[2])
        out[m, 0:3] = dst
    return out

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


def _rgb_hue(rgb):
    r, g, b = (float(v) / 255.0 for v in rgb[:3])
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d == 0:
        return 0.0
    if mx == r:
        h = ((g - b) / d) % 6.0
    elif mx == g:
        h = (b - r) / d + 2.0
    else:
        h = (r - g) / d + 4.0
    return h * 60.0


def _hue_diff(a, b):
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def body_main_colour(arr, bw, bh):
    """Most frequent opaque colour of the body region (top-left bw x bh); deterministic tie-break."""
    region = arr[0:bh, 0:bw]
    op = region[:, :, 3] == 255
    cols, cnt = np.unique(region[:, :, :3][op], axis=0, return_counts=True)
    best = None
    for c, n in zip(cols, cnt):
        key = (-int(n), tuple(int(v) for v in c))
        if best is None or key < best[0]:
            best = (key, tuple(int(v) for v in c))
    return best[1]


def roof_outline_colour(arr, bw, bh):
    """IT-014 4.4.0 roof bright outline: same hue (<=10 deg), lum >= main + 2.0 and >= 12.0."""
    main = body_main_colour(arr, bw, bh)
    mh = _rgb_hue(main)
    ml = float(_wcag_lum(np.array(main, dtype=np.float64)))
    need = max(ml + ROOF_LUM_GAIN_MIN, ROOF_EDGE_DARK_LUM)
    region = arr[0:bh, 0:bw]
    op = region[:, :, 3] == 255
    cols = np.unique(region[:, :, :3][op], axis=0)
    cands = []
    for c in cols:
        t = tuple(int(v) for v in c)
        if t == BLD_SHADOW:
            continue
        if _hue_diff(_rgb_hue(t), mh) <= ROOF_HUE_MAX_DIFF:
            l = float(_wcag_lum(np.array(t, dtype=np.float64)))
            if l >= need:
                cands.append((l, t))
    if cands:
        cands.sort()
        return cands[0][1]
    for step in range(1, 400):
        k = 1.0 + step * 0.05
        t = tuple(max(0, min(255, int(round(v * k)))) for v in main)
        if t == BLD_SHADOW:
            continue
        if _hue_diff(_rgb_hue(t), mh) <= ROOF_HUE_MAX_DIFF:
            l = float(_wcag_lum(np.array(t, dtype=np.float64)))
            if l >= need:
                return t
    raise RuntimeError("no roof outline colour for main=%r (need lum>=%.2f)" % (main, need))


def apply_roof_outline(arr, bw, bh):
    """Replace the outermost 1 px ring of the body with the bright same-hue outline colour."""
    out = arr.copy()
    col = roof_outline_colour(out, bw, bh)
    sub = out[0:bh, 0:bw]
    body = (sub[:, :, 3] == 255) & ~((sub[:, :, :3] == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2))
    ring = np.zeros((bh, bw), dtype=bool)
    ring[0, :] = True
    ring[bh - 1, :] = True
    ring[:, 0] = True
    ring[:, bw - 1] = True
    sub[body & ring, 0:3] = col
    return out


def add_building_shadow(canvas, bw, bh):
    """IT-014 4.4.0 natural shadow: body opaque mask shifted (4,4) px, intersected with margin."""
    h, w = canvas.shape[:2]
    body = np.zeros((h, w), dtype=bool)
    sub = canvas[0:bh, 0:bw]
    body[0:bh, 0:bw] = (sub[:, :, 3] == 255) & ~((sub[:, :, :3] == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2))
    ys, xs = np.where(body)
    nx = xs + BLD_SHADOW_OFFSET[0]
    ny = ys + BLD_SHADOW_OFFSET[1]
    keep = ((nx >= bw) | (ny >= bh)) & (nx >= 0) & (nx < w) & (ny >= 0) & (ny < h)
    out = canvas.copy()
    out[ny[keep], nx[keep], 0:3] = BLD_SHADOW
    out[ny[keep], nx[keep], 3] = 255
    return out


def build_body(raw_path, body_size, align_scene=True):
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
    arr = np.array(arr)
    if align_scene:
        arr = np.array(align_scene_palette(np.array(arr)))
    return arr


def build_prop(asset, raw_path, align_scene=None):
    body_size = SPECS[asset][0]
    bw, bh = body_size
    if align_scene is None:
        # IT-012 2c: buildings keep their own palette (no 5-colour scene mapping); cars keep it.
        align_scene = not asset.startswith("prop_street_building_")
    body = build_body(raw_path, body_size, align_scene=align_scene)
    # IT-013 4.3.0: canvas stays (bh+8, bw+8); body top-left.
    # IT-014 4.4.0: buildings get roof bright outline (01/04) + natural shadow (#161d2b on the
    # inner 4 px of the right / bottom 8 px margin, outer 4 px stays transparent); cars unchanged.
    canvas = np.zeros((bh + 8, bw + 8, 4), dtype=np.uint8)
    canvas[0:bh, 0:bw] = body
    if asset.startswith("prop_street_building_"):
        if asset in ROOF_OUTLINE_ASSETS:
            canvas = apply_roof_outline(canvas, bw, bh)
        canvas = add_building_shadow(canvas, bw, bh)
    return Image.fromarray(canvas, "RGBA")


def margin_and_shadow_px(arr, bw, bh):
    """IT-013 4.3.0: opaque pixels in the right / bottom margin (x >= bw or y >= bh) and #10151d px."""
    op = arr[:, :, 3] > 0
    margin = op.copy()
    margin[:min(bh, arr.shape[0]), :min(bw, arr.shape[1])] = False
    shadow = (arr[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2) & op
    return int(margin.sum()), int(shadow.sum())


def report(asset, im):
    arr = np.array(im)
    h, w = arr.shape[:2]
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    op = alpha > 0
    is_building = asset.startswith("prop_street_building_")
    shadow = op & (rgb == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)
    side = op & (rgb == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2)
    body = op & ~shadow & ~side
    bw, bh = SPECS[asset][0] if asset in SPECS else (w - 8, h - 8)
    body_box = body.copy()
    body_box[:, max(0, w - 8):] = False
    body_box[max(0, h - 8):, :] = False
    by, bx = np.where(body_box)
    anchor = bool(len(bx) and bx.min() == 0 and by.min() == 0 and bx.max() == bw - 1 and by.max() == bh - 1)
    if is_building:
        sh = building_shadow_stats(arr, bw, bh)
        margin_opaque = sh["margin_opaque"]
        shadow_px = sh["old_shadow"]
        direction = bool(sh["ok"])
    else:
        margin_opaque, shadow_px = margin_and_shadow_px(arr, bw, bh)
        direction = bool(margin_opaque == 0 and shadow_px == 0)
    colors = len(set(map(tuple, arr[alpha == 255][:, :3].tolist())))
    binary = set(np.unique(alpha)).issubset({0, 255})
    body_lum = float(_wcag_lum(rgb[body_box].astype(np.float64)).mean()) if body_box.any() else 0.0
    overlap = len(set(map(tuple, rgb[body_box].tolist())) & scene_palette())
    bbox_txt = ("(%d,%d)-(%d,%d)" % (int(bx.min()), int(by.min()), int(bx.max()), int(by.max()))
                if len(bx) else "(none)")
    print("%-30s size=%dx%d colors=%2d binary=%d anchor=%d dir=%d lum=%.2f overlap=%d "
          "body_bbox=%s margin_opaque=%d shadow_px=%d"
          % (asset, w, h, colors, int(binary), int(anchor), int(direction), body_lum, overlap,
             bbox_txt, margin_opaque, shadow_px))
    ok = bool(anchor and direction and binary and 8 <= colors <= 24 and w == bw + 8 and h == bh + 8)
    if is_building:
        # IT-012 2c: buildings keep their own palette, scene palette overlap is not required.
        ok = bool(ok and 6.0 <= body_lum <= 16.0)
    return ok


def _body_mask(arr):
    h, w = arr.shape[:2]
    op = arr[:, :, 3] == 255
    shadow = (arr[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)
    side = (arr[:, :, :3] == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2)
    body = op & ~shadow & ~side
    body[:, max(0, w - 8):] = False
    body[max(0, h - 8):, :] = False
    return body


def _iou(m1, m2):
    u = int((m1 | m2).sum())
    return float((m1 & m2).sum()) / float(u) if u else 0.0


def car_topdown_stats(asset, im):
    """ART.md 4.4 group 6a/6c: body top-down symmetry, row width asymmetry, half ratio, lum, overlap."""
    arr = np.array(im.convert("RGBA"))
    h, w = arr.shape[:2]
    body = _body_mask(arr)
    ys, xs = np.where(body)
    if len(xs) == 0:
        return dict(ok=False, asset=asset, reason="empty body")
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    m = body[bbox[1]:bbox[3] + 1, bbox[0]:bbox[2] + 1]
    mh, mw = m.shape
    rows = m.sum(axis=1) / float(mw)
    sym_tb = _iou(m, m[::-1, :])
    row_asym = float(np.abs(rows - rows[::-1]).mean())
    top_avg = float(rows[: mh // 2].mean())
    bot_avg = float(rows[mh // 2:].mean())
    half_dev = abs(top_avg / bot_avg - 1.0) if bot_avg > 0 else 99.0
    body_lum = float(_wcag_lum(arr[:, :, :3][body].astype(np.float64)).mean())
    overlap = len(set(map(tuple, arr[:, :, :3][body].tolist())) & scene_palette())
    colors = len(set(map(tuple, arr[arr[:, :, 3] == 255][:, :3].tolist())))
    alpha = arr[:, :, 3]
    binary = set(np.unique(alpha)).issubset({0, 255})
    shadow = (arr[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2) & (alpha == 255)
    margin_opaque, shadow_px = margin_and_shadow_px(arr, CAR_BODY[0], CAR_BODY[1])
    diag = dict(asset=asset, size=(w, h), bbox=bbox, sym_tb=sym_tb, row_asym=row_asym,
                top_avg=top_avg, bot_avg=bot_avg, half_dev=half_dev, lum=body_lum,
                overlap=overlap, colors=colors, binary=binary, margin_opaque=margin_opaque,
                shadow_px=int(shadow.sum()))
    ok = bool(w == CAR_CANVAS[0] and h == CAR_CANVAS[1] and bbox == (0, 0, CAR_BODY[0] - 1, CAR_BODY[1] - 1)
              and binary and 8 <= colors <= 24 and margin_opaque == 0 and int(shadow.sum()) == 0
              and sym_tb >= 0.90 and row_asym <= 0.05 and half_dev <= 0.10
              and 6.0 <= body_lum <= 16.0 and overlap >= 5)
    diag["ok"] = ok
    print("car    %-30s sym_tb=%.3f row_asym=%.3f half_dev=%.3f lum=%.2f overlap=%d "
          "colors=%d size=%dx%d bbox=%s margin_opaque=%d shadow_px=%d -> %s"
          % (asset, sym_tb, row_asym, half_dev, body_lum, overlap, colors, w, h,
             list(bbox), margin_opaque, int(shadow.sum()), "OK" if ok else "FAIL"))
    return diag


def mirror_iou(right, left):
    r = _body_mask(np.array(right.convert("RGBA")))
    l = _body_mask(np.array(left.convert("RGBA")))
    rf = np.zeros_like(r)
    rf[:, :CAR_BODY[0]] = np.fliplr(r[:, :CAR_BODY[0]])
    return _iou(rf, l)


def build_cars(args):
    """Top-down car channel: build 12 car props (right + mirrored _left) and assert ART.md 4.4 group 6."""
    items = {}
    if args.selection:
        raw_sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
        if not isinstance(raw_sel, list):
            print("car selection must be a JSON list of {asset, raw}")
            return 2
        for item in raw_sel:
            asset = item.get("asset", "")
            if asset.startswith("prop_street_car_") and not asset.endswith("_left"):
                items[asset] = item.get("raw", "")
    for spec in args.car_raw:
        if "=" not in spec:
            print("bad --car-raw (expect ASSET=RAW): %r" % spec)
            return 2
        asset, raw = spec.split("=", 1)
        items[asset.strip()] = raw.strip()
    if set(items) != set(CAR_ASSETS):
        print("car assets mismatch: need %s got %s" % (list(CAR_ASSETS), sorted(items)))
        return 2
    for asset in CAR_ASSETS:
        if not items[asset] or not Path(items[asset]).exists():
            print("missing raw for %s: %r" % (asset, items[asset]))
            return 2
    out_dir = Path(args.out_dir)
    built = []
    all_ok = True
    for asset in CAR_ASSETS:
        right = build_prop(asset, items[asset])
        left = ap.mirror_left(right, body_size=SPECS[asset][0], offset=SPECS[asset][1])
        d1 = car_topdown_stats(asset, right)
        d2 = car_topdown_stats(asset + "_left", left)
        mi = mirror_iou(right, left)
        print("car    %-30s mirror_iou=%.3f" % (asset + "_left", mi))
        ok = bool(d1.get("ok") and d2.get("ok") and mi >= 0.999)
        all_ok = all_ok and ok
        built.append((asset, right, left))
    print("car_topdown_ok= %d" % (12 if all_ok else 0))
    if not all_ok:
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    for asset, right, left in built:
        right.save(out_dir / (asset + ".png"), format="PNG", optimize=False)
        left.save(out_dir / (asset + "_left.png"), format="PNG", optimize=False)
    print("cars_written= 12")
    return 0


def building_shadow_stats(arr, bw, bh):
    """IT-014 4.4.0 building natural shadow gate helpers (#161d2b, right/down inner 4 px)."""
    h, w = arr.shape[:2]
    alpha = arr[:, :, 3]
    op = alpha > 0
    xx, yy = np.meshgrid(np.arange(w), np.arange(h))
    side = ((arr[:, :, :3] == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2)) & (alpha == 255)
    margin = op & ((xx >= bw) | (yy >= bh))
    margin_opaque = int(margin.sum())
    side_px = int(side.sum())
    right_band = int((side & (xx >= bw) & (yy < bh)).sum())
    bottom_band = int((side & (yy >= bh) & (xx < bw)).sum())
    lefttop = int((side & ((xx < 4) | (yy < 4))).sum())
    max_x = int(xx[side].max()) if side_px else -1
    max_y = int(yy[side].max()) if side_px else -1
    outer4_opaque = int((op & ((xx >= bw + 4) | (yy >= bh + 4))).sum())
    body_side = int((side & (xx < bw) & (yy < bh)).sum())
    old_shadow = int((((arr[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)) & (alpha == 255)).sum())
    ok = bool(margin_opaque > 0 and int((margin & ~side).sum()) == 0
              and right_band > 0 and bottom_band > 0 and lefttop == 0
              and max_x == bw + 3 and max_y == bh + 3
              and outer4_opaque == 0 and body_side == 0 and old_shadow == 0)
    return dict(ok=ok, margin_opaque=margin_opaque, side_px=side_px, right_band=right_band,
                bottom_band=bottom_band, lefttop=lefttop, max_x=max_x, max_y=max_y,
                outer4_opaque=outer4_opaque, body_side=body_side, old_shadow=old_shadow)


def building_topdown_stats(asset, im):
    """IT-012 2c + IT-014 4.4.0: building top-down symmetry, lum, natural shadow, roof outline."""
    arr = np.array(im.convert("RGBA"))
    h, w = arr.shape[:2]
    bw, bh = SPECS[asset][0]
    body = _body_mask(arr)
    ys, xs = np.where(body)
    if len(xs) == 0:
        return dict(ok=False, asset=asset, reason="empty body")
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    m = body[bbox[1]:bbox[3] + 1, bbox[0]:bbox[2] + 1]
    mh, mw = m.shape
    rows = m.sum(axis=1) / float(mw)
    sym_tb = _iou(m, m[::-1, :])
    row_asym = float(np.abs(rows - rows[::-1]).mean())
    top_avg = float(rows[: mh // 2].mean())
    bot_avg = float(rows[mh // 2:].mean())
    half_dev = abs(top_avg / bot_avg - 1.0) if bot_avg > 0 else 99.0
    body_lum = float(_wcag_lum(arr[:, :, :3][body].astype(np.float64)).mean())
    overlap = len(set(map(tuple, arr[:, :, :3][body].tolist())) & scene_palette())
    colors = len(set(map(tuple, arr[arr[:, :, 3] == 255][:, :3].tolist())))
    alpha = arr[:, :, 3]
    binary = set(np.unique(alpha)).issubset({0, 255})
    sh = building_shadow_stats(arr, bw, bh)
    roof_ok = True
    roof_mean = 0.0
    roof_dark = 0.0
    if asset in ROOF_OUTLINE_ASSETS:
        sub = arr[0:bh, 0:bw]
        ring = np.zeros((bh, bw), dtype=bool)
        ring[0, :] = True
        ring[-1, :] = True
        ring[:, 0] = True
        ring[:, -1] = True
        em = ring & (sub[:, :, 3] == 255) & ~((sub[:, :, :3] == np.array(BLD_SHADOW, dtype=np.uint8)).all(axis=2))
        el = _wcag_lum(sub[:, :, :3][em].astype(np.float64))
        roof_mean = float(el.mean()) if el.size else 0.0
        roof_dark = float((el < ROOF_EDGE_DARK_LUM).mean()) if el.size else 1.0
        ring_cols, ring_cnt = np.unique(sub[:, :, :3][em], axis=0, return_counts=True)
        out_col = tuple(int(v) for v in ring_cols[ring_cnt.argmax()]) if len(ring_cols) else None
        main = body_main_colour(arr, bw, bh)
        out_lum = float(_wcag_lum(np.array(out_col, dtype=np.float64))) if out_col else 0.0
        main_lum = float(_wcag_lum(np.array(main, dtype=np.float64)))
        hue_ok = bool(out_col is not None and _hue_diff(_rgb_hue(out_col), _rgb_hue(main)) <= ROOF_HUE_MAX_DIFF)
        gain_ok = bool(out_lum >= main_lum + ROOF_LUM_GAIN_MIN)
        roof_ok = bool(roof_mean >= ROOF_EDGE_LUM_MIN and roof_dark <= ROOF_EDGE_DARK_SHARE_MAX
                       and hue_ok and gain_ok)
    diag = dict(asset=asset, size=(w, h), bbox=bbox, sym_tb=sym_tb, row_asym=row_asym,
                top_avg=top_avg, bot_avg=bot_avg, half_dev=half_dev, lum=body_lum,
                overlap=overlap, colors=colors, binary=binary, shadow_ok=sh["ok"],
                roof_ok=roof_ok, margin_opaque=sh["margin_opaque"], side_px=sh["side_px"],
                roof_mean=roof_mean, roof_dark=roof_dark)
    ok = bool(w == bw + 8 and h == bh + 8 and bbox == (0, 0, bw - 1, bh - 1)
              and binary and 8 <= colors <= 24 and sh["ok"] and roof_ok
              and sym_tb >= 0.90 and row_asym <= 0.05 and half_dev <= 0.10
              and 6.0 <= body_lum <= 16.0)
    diag["ok"] = ok
    print("bldg   %-30s sym_tb=%.3f row_asym=%.3f half_dev=%.3f lum=%.2f overlap=%d(n/a) "
          "colors=%d size=%dx%d bbox=%s margin_opaque=%d side_px=%d roof_mean=%.2f roof_dark=%.1f%% -> %s"
          % (asset, sym_tb, row_asym, half_dev, body_lum, overlap, colors, w, h,
             list(bbox), sh["margin_opaque"], sh["side_px"], roof_mean, roof_dark * 100.0,
             "OK" if ok else "FAIL"))
    return diag


def build_buildings(args):
    """IT-012 2c: top-down building channel (original palette, no scene palette mapping)."""
    items = {}
    if args.selection:
        raw_sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
        if not isinstance(raw_sel, list):
            print("building selection must be a JSON list of {asset, raw}")
            return 2
        for item in raw_sel:
            asset = item.get("asset", "")
            if asset.startswith("prop_street_building_"):
                items[asset] = item.get("raw", "")
    for spec in args.building_raw:
        if "=" not in spec:
            print("bad --building-raw (expect ASSET=RAW): %r" % spec)
            return 2
        asset, raw = spec.split("=", 1)
        items[asset.strip()] = raw.strip()
    if set(items) != set(BUILDING_ASSETS):
        print("building assets mismatch: need %s got %s" % (list(BUILDING_ASSETS), sorted(items)))
        return 2
    for asset in BUILDING_ASSETS:
        if not items[asset] or not Path(items[asset]).exists():
            print("missing raw for %s: %r" % (asset, items[asset]))
            return 2
    out_dir = Path(args.out_dir)
    built = []
    all_ok = True
    for asset in BUILDING_ASSETS:
        im = build_prop(asset, items[asset])
        d = building_topdown_stats(asset, im)
        all_ok = all_ok and bool(d.get("ok"))
        built.append((asset, im))
    print("building_topdown_ok= %d" % (6 if all_ok else 0))
    if not all_ok:
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    for asset, im in built:
        im.save(out_dir / (asset + ".png"), format="PNG", optimize=False)
    print("buildings_written= 6")
    return 0


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON list of {asset, raw}")
    ap_.add_argument("--out-dir", default=str(PROP_DIR))
    ap_.add_argument("--inspect", help="raw png to inspect only")
    ap_.add_argument("--asset", help="asset name for --inspect")
    ap_.add_argument("--cars", action="store_true",
                     help="build the 12 top-down car props from --selection (car entries) or --car-raw list")
    ap_.add_argument("--car-raw", action="append", default=[], metavar="ASSET=RAW",
                     help="car raw entry for --cars (repeatable, e.g. prop_street_car_01=raw.png)")
    ap_.add_argument("--buildings", action="store_true",
                     help="build the 6 top-down building props from --selection (building entries) or --building-raw list")
    ap_.add_argument("--building-raw", action="append", default=[], metavar="ASSET=RAW",
                     help="building raw entry for --buildings (repeatable, e.g. prop_street_building_01=raw.png)")
    args = ap_.parse_args()
    if args.inspect:
        asset = args.asset or "prop_street_building_01"
        im = build_prop(asset, args.inspect)
        report(asset + " (inspect)", im)
        return 0
    if args.cars:
        return build_cars(args)
    if args.buildings:
        return build_buildings(args)
    if not args.selection:
        print("--selection is required (or use --inspect / --cars / --buildings)")
        return 2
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
