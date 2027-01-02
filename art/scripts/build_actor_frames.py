# -*- coding: utf-8 -*-
"""IT-020 route-4 pipeline: AI pixel source JPG -> game-ready actor frames.

Input  : player  -> docs/evidence/art/IT-020-frames/player_<hold>_<dir>.jpg (IT-020, 8 directions;
                   one/two hold sets, empty hands)
         others  -> docs/evidence/art/IT-018-frames/*.jpg (AI pixel art on #1c2433 navy bg;
                   merchant_front.jpg stays in the legacy docs/evidence/art/IT-017-yangpian/ dir)
Output : client/Art/Sprites/... (player 8 directions n/ne/e/se/s/sw/w/nw; enemies / Boss keep
         4 directions n/e/s/w; player two hold sets one/two)

Usage (run from repo root; paths anchor at the repo root):
    python art/scripts/build_actor_frames.py --actor player        # generate 96 frames (one 48 + two 48)
    python art/scripts/build_actor_frames.py --actor player_one    # generate 48 frames (single hold set)
    python art/scripts/build_actor_frames.py --actor all           # generate 276 frames (+4 merchant on --verify = 280)
    python art/scripts/build_actor_frames.py --actor all --verify  # recompute + md5 compare (280), no writes
    python art/scripts/build_actor_frames.py --actor player --verify   # 96 frames
    python art/scripts/build_actor_frames.py --actor player --selfcheck  # in-memory invariants, no writes

Pipeline per source image (deterministic):
  1. remove #1c2433 background (RGB euclidean distance threshold), keep largest
     8-connected component, fill interior holes, crop to subject bbox;
  2. hard-edge nearest-neighbour scale to fit the body band (no smoothing);
  3. median-cut quantize to <=12 colours (opaque only), binary alpha 0/255;
  4. place centred on pivot x, bottom at body-band bottom;
  5. draw foot shadow (exact art/scripts/art_checks.py SHADOW_SPECS ellipse);
  6. derive idle / walk / hit frames from the same base (idle 1 px breathing;
     player walk: 2 px foot/arm swing + 1 px upper-body bob; enemies / Boss keep
     1 px moves; never mirrored or rotated across directions);
  7. write PNG only after every frame of the actor was built successfully.

Only client/Art/Sprites/ is written (generate mode); --verify / --selfcheck
never write any file.
"""
import argparse
import hashlib
import io
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"
SRC_DIR = ROOT / "docs" / "evidence" / "art" / "IT-018-frames"
PLAYER_SRC_DIR = ROOT / "docs" / "evidence" / "art" / "IT-020-frames"
# Merchant frames are unchanged (no direction); merchant_front.jpg stays in the IT-017 dir.
LEGACY_SRC_DIR = ROOT / "docs" / "evidence" / "art" / "IT-017-yangpian"

BG = np.array([0x1C, 0x24, 0x33], dtype=np.float32)   # #1c2433 prompt background
BG_DIST = 14.0                                          # bg corner noise <=7.5, dark body fill >=21 from BG; 42 swallowed body
BASE_COLORS = 12                                        # body palette size (opaque only)
QUANT_BRIGHT_MIN = 120                                  # bright pixels get extra weight in palette build
QUANT_BRIGHT_WEIGHT = 4
SHADE_TOPK = 5                                          # derived shade variants (<=5)
BRIGHT_TOPK = 4                                         # derived neon-bright variants (<=4)
MIN_BODY_COLORS = 6                                     # + 2 shadow colours => >= 8 total
MAX_TOTAL_COLORS = 24

DIRS = ("n", "e", "s", "w")
PLAYER_DIRS = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
DIR_VEC = {
    "n": (0, -1), "ne": (1, -1), "e": (1, 0), "se": (1, 1),
    "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1),
}


def actor_dirs(actor):
    """Player uses the 8-direction set; enemies / Boss keep the 4-direction set."""
    return PLAYER_DIRS if actor["kind"] == "player" else DIRS

SHADOW_OUTER = (0x16, 0x1D, 0x2B)
SHADOW_INNER = (0x10, 0x15, 0x1D)
SHADOW_COLOR_SET = {SHADOW_OUTER, SHADOW_INNER}

# Must stay identical to art/scripts/art_checks.py SHADOW_SPECS / body bands.
SPECS = {
    "64": {
        "size": 64, "pivot": (32, 52), "box": (20, 48, 43, 54),
        "band": (8, 52), "max_w": 52, "max_h": 42,
    },
    "boss": {
        "size": 128, "pivot": (64, 104), "box": (40, 96, 87, 110),
        "band": (16, 104), "max_w": 104, "max_h": 84,
    },
}

# Derived animation targets (frame_diff matches art_checks.frame_diff).
IDLE_DIFF_TARGET = (0.17, 0.23)
MERCHANT_SEG_TARGET = (0.13, 0.19)

ACTORS = {
    "player_one": {
        "kind": "player", "sub": "Player", "prefix": "player_one", "spec": "64",
        "dirs": True, "states": (("idle", 2), ("walk", 4)),
    },
    "player_two": {
        "kind": "player", "sub": "Player", "prefix": "player_two", "spec": "64",
        "dirs": True, "states": (("idle", 2), ("walk", 4)),
    },
    "enemy_a": {
        "kind": "enemy", "sub": "Enemies", "prefix": "enemy_a", "spec": "64",
        "dirs": True, "states": (("idle", 2), ("walk", 4), ("hit", 3)),
    },
    "enemy_b": {
        "kind": "enemy", "sub": "Enemies", "prefix": "enemy_b", "spec": "64",
        "dirs": True, "states": (("idle", 2), ("walk", 4), ("hit", 3)),
    },
    "enemy_c": {
        "kind": "enemy", "sub": "Enemies", "prefix": "enemy_c", "spec": "64",
        "dirs": True, "states": (("idle", 2), ("walk", 4), ("hit", 3)),
    },
    "enemy_boss_c1": {
        "kind": "boss", "sub": "Boss", "prefix": "enemy_boss_c1", "src_prefix": "boss_c1", "spec": "boss",
        "dirs": True, "states": (("idle", 2), ("walk", 4), ("hit", 3)),
    },
    "enemy_boss_c2": {
        "kind": "boss", "sub": "Boss", "prefix": "enemy_boss_c2", "src_prefix": "boss_c2", "spec": "boss",
        "dirs": True, "states": (("idle", 2), ("walk", 4), ("hit", 3)),
    },
    "merchant": {
        "kind": "merchant", "sub": "", "prefix": "merchant", "spec": "64",
        "dirs": False, "states": (("idle", 4),),
    },
}
# IT-018: merchant 4 idle frames are frozen (IT-010 baseline; contract forbids changing
# them or their .import). This pipeline's quantize weight yields 15-22 colours vs the
# committed 13-14, so `--actor all` does NOT regenerate merchant; --verify checks the
# 4 frozen md5 values instead of recomputing them.
FROZEN_MERCHANT_MD5 = {
    "merchant_idle_01.png": "ae114bc68cfe3fa1ee403c3719a5ecdd",
    "merchant_idle_02.png": "1a2f044a8cbfed3b68e736cc1b1de16f",
    "merchant_idle_03.png": "2c25db32685e2e84770fd89488a3ca10",
    "merchant_idle_04.png": "ac88132bcc2e200ed0678c7e46a4cf1b",
}
ACTOR_ORDER = ("player_one", "player_two", "enemy_a", "enemy_b", "enemy_c",
               "enemy_boss_c1", "enemy_boss_c2", "merchant")


# ---------------------------------------------------------------------------
# Source extraction
# ---------------------------------------------------------------------------
def _largest_component(mask):
    """Largest 8-connected foreground component (scipy if present, else BFS)."""
    try:
        from scipy import ndimage
        labels, n = ndimage.label(mask, structure=np.ones((3, 3), dtype=int))
        if n == 0:
            return np.zeros_like(mask, dtype=bool)
        sizes = ndimage.sum(mask, labels, index=np.arange(1, n + 1))
        keep = int(np.argmax(sizes)) + 1
        return labels == keep
    except Exception:
        h, w = mask.shape
        seen = np.zeros_like(mask, dtype=bool)
        best = []
        for y, x in np.argwhere(mask):
            y = int(y); x = int(x)
            if seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            comp = []
            while q:
                cy, cx = q.popleft()
                comp.append((cy, cx))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            q.append((ny, nx))
            if len(comp) > len(best):
                best = comp
        out = np.zeros_like(mask, dtype=bool)
        for y, x in best:
            out[y, x] = True
        return out


def _fill_holes(mask):
    """Fill background regions not reachable from the image border (4-conn)."""
    try:
        from scipy import ndimage
        return ndimage.binary_fill_holes(mask)
    except Exception:
        h, w = mask.shape
        inv = ~mask
        seen = np.zeros_like(mask, dtype=bool)
        q = deque()
        for x in range(w):
            for y in (0, h - 1):
                if inv[y, x] and not seen[y, x]:
                    seen[y, x] = True; q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if inv[y, x] and not seen[y, x]:
                    seen[y, x] = True; q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and inv[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; q.append((ny, nx))
        return ~seen


def _quantize(rgb_u8, mask, n_colors):
    """Median-cut palette on opaque pixels only; returns (rgb_out, n_used).

    Bright pixels (max channel >= QUANT_BRIGHT_MIN) are weighted
    QUANT_BRIGHT_WEIGHT times in the median-cut histogram so highlights/neon
    accents keep their own palette entries instead of being averaged into the
    dark majority (which made frames read darker than the source art).
    Every pixel is then mapped to its nearest palette colour.
    """
    px = rgb_u8[mask]
    if len(px) == 0:
        raise RuntimeError("empty subject mask")
    weights = np.where(px.max(axis=1) >= QUANT_BRIGHT_MIN, QUANT_BRIGHT_WEIGHT, 1)
    idxs = np.repeat(np.arange(len(px)), weights.astype(np.int32))
    strip = Image.fromarray(px[idxs].reshape(-1, 1, 3), "RGB")
    q = strip.quantize(colors=n_colors, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    pal = np.array(q.getpalette(), dtype=np.uint8).reshape(-1, 3)
    d = ((px[:, None, :].astype(np.int32) - pal[None, :, :].astype(np.int32)) ** 2).sum(axis=2)
    nearest = d.argmin(axis=1)
    out = np.zeros_like(rgb_u8)
    out[mask] = pal[nearest]
    return out, int(len(np.unique(nearest)))


def _remap_shadow_colors(rgb, mask):
    """Make sure no body colour equals a foot-shadow colour."""
    cols = [tuple(int(v) for v in c) for c in np.unique(rgb[mask], axis=0)]
    bad = [c for c in cols if c in SHADOW_COLOR_SET]
    if not bad:
        return rgb
    good = [c for c in cols if c not in SHADOW_COLOR_SET]
    if not good:
        raise RuntimeError("body palette consists only of shadow colours")
    out = rgb.copy()
    for b in bad:
        tgt = min(good, key=lambda g: sum((int(a) - int(c)) ** 2 for a, c in zip(b, g)))
        m = mask & (out == np.array(b, dtype=np.uint8)).all(axis=2)
        out[m] = np.array(tgt, dtype=np.uint8)
    return out


def _ensure_min_colors(rgb, mask, min_colors):
    """Degenerate fallback: if source is too flat, split the dominant colour."""
    cols = [tuple(int(v) for v in c) for c in np.unique(rgb[mask], axis=0)]
    if len(cols) >= min_colors:
        return rgb
    out = rgb.copy()
    while True:
        cols = [tuple(int(v) for v in c) for c in np.unique(out[mask], axis=0)]
        if len(cols) >= min_colors:
            return out
        flat = out.reshape(-1, 3)
        opaque = np.where(mask.reshape(-1))[0]
        vals, counts = np.unique(flat[opaque], axis=0, return_counts=True)
        dom = vals[int(np.argmax(counts))]
        k = len(cols) + 1
        var = np.clip(dom.astype(np.int32) * max(40, 100 - 12 * k) // 100, 0, 255).astype(np.uint8)
        if tuple(int(v) for v in var) == tuple(int(v) for v in dom) or tuple(int(v) for v in var) in SHADOW_COLOR_SET:
            var = np.clip(dom.astype(np.int32) + 18 * k, 0, 255).astype(np.uint8)
        pos = opaque[(np.arange(len(opaque)) % (k + 1)) == 0]
        dm = np.all(flat[pos] == dom, axis=1)
        flat[pos[dm]] = var
        out = flat.reshape(out.shape)


def load_base_body(path, spec):
    """Source JPG -> placed base body RGBA array (canvas size, binary alpha)."""
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    dist = np.sqrt(((arr - BG) ** 2).sum(axis=2))
    fg = dist > BG_DIST
    comp = _largest_component(fg)
    comp = _fill_holes(comp)
    ys, xs = np.where(comp)
    if len(xs) == 0:
        raise RuntimeError("no foreground subject in %s" % path)
    by0, by1 = int(ys.min()), int(ys.max())
    bx0, bx1 = int(xs.min()), int(xs.max())
    rgb_crop = np.asarray(im, dtype=np.uint8)[by0:by1 + 1, bx0:bx1 + 1]
    mask_crop = comp[by0:by1 + 1, bx0:bx1 + 1]
    bh, bw = mask_crop.shape
    scale = min(spec["max_w"] / float(bw), spec["max_h"] / float(bh))
    tw = max(1, int(round(bw * scale)))
    th = max(1, int(round(bh * scale)))
    rgb_small = np.asarray(
        Image.fromarray(rgb_crop, "RGB").resize((tw, th), Image.NEAREST))
    mask_small = np.asarray(
        Image.fromarray((mask_crop * 255).astype(np.uint8), "L").resize((tw, th), Image.NEAREST)) >= 128
    rgb_q, _ = _quantize(rgb_small, mask_small, BASE_COLORS)
    rgb_q = _remap_shadow_colors(rgb_q, mask_small)
    rgb_q = _ensure_min_colors(rgb_q, mask_small, MIN_BODY_COLORS)

    size = spec["size"]
    band = spec["band"]
    bottom = band[1] - 1
    y0 = bottom - th + 1
    x0 = int(round(spec["pivot"][0] - tw / 2.0))
    x0 = max(1, min(size - 1 - tw, x0))
    y0 = max(1, min(size - 1 - th, y0))
    body = np.zeros((size, size, 4), dtype=np.uint8)
    sub = body[y0:y0 + th, x0:x0 + tw]
    sub[mask_small] = np.concatenate(
        [rgb_q[mask_small], np.full((int(mask_small.sum()), 1), 255, dtype=np.uint8)], axis=1)
    # guard: body inside band + 1 px safe border
    ys2, xs2 = np.where(body[:, :, 3] > 0)
    if ys2.min() < band[0] or ys2.max() > band[1] - 1 or xs2.min() < 1 or xs2.max() > size - 2:
        raise RuntimeError("body out of band/margin in %s" % path)
    return body


# ---------------------------------------------------------------------------
# Shadow / compose / diff
# ---------------------------------------------------------------------------
def make_shadow(spec):
    size = spec["size"]
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = spec["box"]
    d.ellipse((x0, y0, x1, y1), fill=SHADOW_OUTER + (255,))
    d.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=SHADOW_INNER + (255,))
    return np.array(im)


def shadow_keep_mask(shadow):
    """Shadow bbox-extreme pixels re-stamped over the body so the shadow bbox
    stays exact even when a wide AI body overlaps the ellipse edge."""
    op = shadow[:, :, 3] > 0
    ys, xs = np.where(op)
    keep = np.zeros_like(op)
    xmin, xmax, ymin, ymax = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    keep[:, xmin] = op[:, xmin]
    keep[:, xmax] = op[:, xmax]
    keep[ymin, :] = op[ymin, :]  # IT-018: hit recoil can shift the body over the ellipse top row
    keep[ymax, :] = op[ymax, :]
    return keep


def compose(shadow, body, keep=None):
    out = shadow.copy()
    m = body[:, :, 3] > 0
    out[m] = body[m]
    if keep is None:
        keep = shadow_keep_mask(shadow)
    out[keep] = shadow[keep]
    return out


def diff_frac(a, b):
    """Same metric as art/scripts/art_checks.py frame_diff (RGBA abs sum > 30)."""
    m1 = a[:, :, 3] >= 128
    m2 = b[:, :, 3] >= 128
    u = int((m1 | m2).sum())
    if u == 0:
        return 0.0
    d = int(((np.abs(a.astype(np.int16) - b.astype(np.int16)).sum(axis=-1) > 30)
             & (m1 | m2)).sum())
    return d / float(u)


# ---------------------------------------------------------------------------
# Landmarks & body transforms
# ---------------------------------------------------------------------------
def landmarks(body, spec):
    size = spec["size"]
    ys, xs = np.where(body[:, :, 3] > 0)
    by0, by1 = int(ys.min()), int(ys.max())
    bx0, bx1 = int(xs.min()), int(xs.max())
    h = by1 - by0 + 1
    bw = bx1 - bx0 + 1
    split = by0 + max(2, min(h - 2, int(round(h * 0.45))))
    feet_y0 = by1 - max(1, int(round(h * 0.15))) + 1
    arm_w = max(2, int(round(bw * 0.28)))
    arm_y0 = by0 + int(round(h * 0.28))
    arm_y1 = by0 + int(round(h * 0.62))
    return {
        "size": size, "by0": by0, "by1": by1, "bx0": bx0, "bx1": bx1,
        "h": h, "bw": bw, "split": split, "feet_y0": feet_y0,
        "arm_y0": arm_y0, "arm_y1": arm_y1, "arm_w": arm_w,
        "cx": spec["pivot"][0],
    }


def shift_region(body, y0, y1, x0, x1, dx, dy):
    """Translate opaque pixels inside a region by (dx, dy) px, hard edges."""
    h, w = body.shape[:2]
    y0 = max(0, y0); y1 = min(h, y1); x0 = max(0, x0); x1 = min(w, x1)
    out = body.copy()
    region = out[y0:y1, x0:x1].copy()
    out[y0:y1, x0:x1] = 0
    ys, xs = np.where(region[:, :, 3] > 0)
    for yy, xx in zip(ys.tolist(), xs.tolist()):
        ny = y0 + yy + dy
        nx = x0 + xx + dx
        if 0 <= ny < h and 0 <= nx < w:
            out[ny, nx] = region[yy, xx]
    return out


def build_color_maps(body):
    opaque = body[body[:, :, 3] > 0][:, :3]
    colors, counts = np.unique(opaque, axis=0, return_counts=True)
    order = np.argsort(-counts, kind="stable")
    shade_map = {}
    for i in order[:SHADE_TOPK]:
        c = tuple(int(v) for v in colors[i])
        dark = tuple(max(0, int(v * 0.68)) for v in c)
        if sum(abs(a - b) for a, b in zip(c, dark)) <= 40:
            dark = tuple(max(0, int(v * 0.45)) for v in c)
        if dark == c or dark in SHADOW_COLOR_SET:
            continue
        shade_map[c] = dark
    bright_map = {}
    for i in order:
        c = tuple(int(v) for v in colors[i])
        if max(c) < 150:
            continue
        b = tuple(min(255, int(v * 1.3 + 20)) for v in c)
        if b == c or b in SHADOW_COLOR_SET or sum(abs(x - y) for x, y in zip(c, b)) <= 30:
            continue
        bright_map[c] = b
        if len(bright_map) >= BRIGHT_TOPK:
            break
    return shade_map, bright_map


def apply_color_map(body, y0, y1, cmap, x0=0, x1=None):
    if not cmap:
        return body
    out = body.copy()
    h, w = out.shape[:2]
    y0 = max(0, y0); y1 = min(h, y1)
    x1 = w if x1 is None else min(w, x1)
    sub = out[y0:y1, x0:x1]
    ys, xs = np.where(sub[:, :, 3] > 0)
    for yy, xx in zip(ys.tolist(), xs.tolist()):
        c = (int(sub[yy, xx, 0]), int(sub[yy, xx, 1]), int(sub[yy, xx, 2]))
        if c in cmap:
            sub[yy, xx, :3] = cmap[c]
    return out


def make_breath_body(base, lm, shade_map, extra_rows):
    """Upper body down 1 px + optional shade band (rows split-extra..split)."""
    body = shift_region(base, lm["by0"], lm["split"], 0, lm["size"], 0, 1)
    if extra_rows > 0:
        body = apply_color_map(body, max(lm["by0"], lm["split"] - extra_rows),
                               lm["split"], shade_map)
    return body


def make_sway_body(base, lm, bright_map, shade_map, robe_rows):
    """Robe hem (bottom `robe_rows` rows) right 2 px + neon brighten + optional shade.

    Only the hem band moves so the frame diff stays in the merchant cycle window;
    the band is rows >= split, disjoint from the breath transform (rows < split).
    """
    size = lm["size"]
    if robe_rows <= 0:
        return base.copy()
    y0 = max(lm["split"], lm["by1"] - robe_rows + 1)
    body = shift_region(base, y0, lm["by1"] + 1, 0, size, 2, 0)
    body = apply_color_map(body, y0, lm["by1"] + 1, bright_map)
    body = apply_color_map(body, y0, lm["by1"] + 1, shade_map)
    return body


def calibrate(base_frame, shadow, build, max_rows, target):
    """Pick extra shade rows so frame_diff(base, transformed) lands in target window."""
    lo, hi = target
    mid = (lo + hi) / 2.0
    best_body, best_diff, best_gap = None, None, 1e9
    for r in range(0, max_rows + 1):
        body = build(r)
        fr = compose(shadow, body)
        f = diff_frac(base_frame, fr)
        if lo <= f <= hi:
            return body, f
        gap = abs(f - mid)
        if gap < best_gap:
            best_body, best_diff, best_gap = body, f, gap
    return best_body, best_diff


def recoil_vec(direction, magnitude):
    """Knock-back offset opposite the facing direction, magnitude 1 or 2 px."""
    fx, fy = DIR_VEC[direction]
    if fx != 0:
        dx = -magnitude * fx
        dy = 0 if fy == 0 else (-1 if magnitude >= 2 else 0) * fy
        if magnitude >= 2 and fy != 0:
            dy = -1 * fy
        elif magnitude == 1 and fy != 0:
            dy = -1 * fy
        return dx, dy
    return 0, -magnitude * fy


def build_state_bodies(base, lm, direction, actor):
    """Return {state: [body, ...]} derived from the same base body."""
    size = lm["size"]
    cx = lm["cx"]
    shade_map, bright_map = build_color_maps(base)
    states = {}
    idle_target = MERCHANT_SEG_TARGET if actor["kind"] == "merchant" else IDLE_DIFF_TARGET
    if actor["kind"] == "merchant":
        shadow = make_shadow(SPECS[actor["spec"]])
        base_frame = compose(shadow, base)
        a_body, _ = calibrate(
            base_frame, shadow,
            lambda r: make_breath_body(base, lm, shade_map, r),
            lm["split"] - lm["by0"], MERCHANT_SEG_TARGET)
        b_body, _ = calibrate(
            base_frame, shadow,
            lambda r: make_sway_body(base, lm, bright_map, shade_map, r),
            lm["by1"] - lm["split"] + 1, MERCHANT_SEG_TARGET)
        ab_body = a_body.copy()
        ab_body[lm["split"]:] = b_body[lm["split"]:]
        states["idle"] = [base, a_body, ab_body, b_body]
        return states

    # idle: base + breath (upper body down 1 px + calibrated shade band)
    shadow = make_shadow(SPECS[actor["spec"]])
    base_frame = compose(shadow, base)
    breath_body, _ = calibrate(
        base_frame, shadow,
        lambda r: make_breath_body(base, lm, shade_map, r),
        lm["split"] - lm["by0"], idle_target)
    states["idle"] = [base, breath_body]

    # walk: alternating foot up + opposite arm down + bob on 02/04.
    # IT-020 player: 2 px foot / arm swing (2-3 px band with the 1 px upper-body bob);
    # enemies / Boss keep the original 1 px moves (their frames stay byte-identical).
    swing = 2 if actor["kind"] == "player" else 1
    lx0, lx1 = lm["bx0"], lm["bx0"] + lm["arm_w"]
    rx0, rx1 = lm["bx1"] - lm["arm_w"] + 1, lm["bx1"] + 1
    f1 = shift_region(base, lm["feet_y0"], lm["by1"] + 1, 0, cx, 0, -swing)
    f1 = shift_region(f1, lm["arm_y0"], lm["arm_y1"], rx0, rx1, 0, swing)
    f3 = shift_region(base, lm["feet_y0"], lm["by1"] + 1, cx, size, 0, -swing)
    f3 = shift_region(f3, lm["arm_y0"], lm["arm_y1"], lx0, lx1, 0, swing)
    f2 = shift_region(f1, lm["by0"], lm["split"], 0, size, 0, 1)
    f4 = shift_region(f3, lm["by0"], lm["split"], 0, size, 0, 1)
    states["walk"] = [f1, f2, f3, f4]

    # hit: 01 recoil 2 px, 02 recoil 1 px, 03 back to base
    if any(st == "hit" for st, _ in actor["states"]):
        dx2, dy2 = recoil_vec(direction, 2)
        dx1, dy1 = recoil_vec(direction, 1)
        h1 = shift_region(base, lm["by0"], lm["split"], 0, size, dx2, dy2)
        h2 = shift_region(base, lm["by0"], lm["split"], 0, size, dx1, dy1)
        states["hit"] = [h1, h2, base.copy()]
    return states


# ---------------------------------------------------------------------------
# Actor frame planning
# ---------------------------------------------------------------------------
def source_path(actor, name, src_dir):
    """Resolve one source JPG; player uses IT-020 dir, merchant falls back to IT-017."""
    base = PLAYER_SRC_DIR if actor["kind"] == "player" else src_dir
    p = base / name
    if actor["kind"] == "merchant" and not p.is_file():
        alt = LEGACY_SRC_DIR / name
        if alt.is_file():
            return alt
    return p


def source_names(actor):
    if actor["kind"] == "merchant":
        return {"front": "merchant_front.jpg"}
    out = {}
    src_prefix = actor.get("src_prefix", actor["prefix"])
    for d in actor_dirs(actor):
        out[d] = "%s_%s.jpg" % (src_prefix, d)
    return out


def frame_path(actor, direction, state, n):
    if actor["kind"] == "merchant":
        return SPRITES / ("%s_%s_%02d.png" % (actor["prefix"], state, n))
    return SPRITES / actor["sub"] / ("%s_%s_%s_%02d.png" % (actor["prefix"], state, direction, n))


def build_actor_frames(actor_id, src_dir=SRC_DIR):
    """Return list of (path, PIL.Image) for the actor; raises on missing sources."""
    actor = ACTORS[actor_id]
    spec = SPECS[actor["spec"]]
    names = source_names(actor)
    missing = [n for n in names.values() if not source_path(actor, n, src_dir).is_file()]
    if missing:
        raise FileNotFoundError("missing source files: " + ", ".join(missing))
    shadow = make_shadow(spec)
    frames = []
    if actor["kind"] == "merchant":
        base = load_base_body(source_path(actor, names["front"], src_dir), spec)
        lm = landmarks(base, spec)
        states = build_state_bodies(base, lm, "s", actor)
        for n, body in enumerate(states["idle"], start=1):
            frames.append((frame_path(actor, None, "idle", n), Image.fromarray(compose(shadow, body), "RGBA")))
        return frames
    for d in actor_dirs(actor):
        base = load_base_body(source_path(actor, names[d], src_dir), spec)
        lm = landmarks(base, spec)
        states = build_state_bodies(base, lm, d, actor)
        for state, count in actor["states"]:
            bodies = states[state]
            if len(bodies) != count:
                raise RuntimeError("%s %s %s expected %d frames got %d"
                                   % (actor_id, d, state, count, len(bodies)))
            for n, body in enumerate(bodies, start=1):
                frames.append((frame_path(actor, d, state, n),
                               Image.fromarray(compose(shadow, body), "RGBA")))
    return frames


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def md5_bytes(data):
    return hashlib.md5(data).hexdigest()


# ---------------------------------------------------------------------------
# Selfcheck
# ---------------------------------------------------------------------------
def check_frame_invariants(arr, spec):
    errs = []
    if arr.shape != (spec["size"], spec["size"], 4):
        errs.append("shape=%s" % (arr.shape,))
        return errs
    alpha = arr[:, :, 3]
    if not set(np.unique(alpha).tolist()).issubset({0, 255}):
        errs.append("non-binary alpha")
    # 1 px safe border
    if (alpha[0, :].any() or alpha[-1, :].any() or alpha[:, 0].any() or alpha[:, -1].any()):
        errs.append("safe border touched")
    # colour count 8-24 (opaque)
    cols = {tuple(int(v) for v in c) for c in np.unique(arr[:, :, :3][alpha == 255], axis=0)}
    if not (8 <= len(cols) <= MAX_TOTAL_COLORS):
        errs.append("colors=%d" % len(cols))
    # shadow spec
    rgb = arr[:, :, :3]
    outer = ((rgb == np.array(SHADOW_OUTER, dtype=np.uint8)).all(axis=2)) & (alpha == 255)
    inner = ((rgb == np.array(SHADOW_INNER, dtype=np.uint8)).all(axis=2)) & (alpha == 255)
    sh = outer | inner
    if not (outer.any() and inner.any()):
        errs.append("shadow colours missing")
    ys, xs = np.where(sh)
    if len(xs):
        x0, y0, x1, y1 = spec["box"]
        px, py = spec["pivot"]
        cx = (int(xs.min()) + int(xs.max()) + 1) / 2.0
        cy = (int(ys.min()) + int(ys.max()) + 1) / 2.0
        if not (int(xs.min()) == x0 and int(xs.max()) == x1 and int(ys.max()) == y1
                and int(ys.min()) in (y0, y0 + 1)):
            errs.append("shadow bbox=(%d,%d)-(%d,%d)" % (xs.min(), ys.min(), xs.max(), ys.max()))
        if abs(cx - px) > 1.0 or abs(cy - py) > 1.0:
            errs.append("shadow center=(%.1f,%.1f)" % (cx, cy))
    # body inside band
    body = (alpha == 255) & ~sh
    ys, xs = np.where(body)
    band = spec["band"]
    if len(xs) == 0:
        errs.append("empty body")
    elif ys.min() < band[0] or ys.max() > band[1] - 1:
        errs.append("body rows %d..%d outside band %s" % (ys.min(), ys.max(), band))
    return errs


def selfcheck(actor_ids):
    total = 0
    bad = 0
    for aid in actor_ids:
        actor = ACTORS[aid]
        spec = SPECS[actor["spec"]]
        try:
            frames = build_actor_frames(aid)
        except FileNotFoundError as exc:
            print("selfcheck %-13s FAIL %s" % (aid, exc))
            bad += 1
            continue
        errs = []
        by_key = {}
        for path, im in frames:
            arr = np.array(im)
            e = check_frame_invariants(arr, spec)
            if e:
                errs.append("%s: %s" % (path.name, "; ".join(e)))
            by_key[path.name] = arr
            total += 1
        # unique md5 within each state/direction group
        groups = {}
        for path, im in frames:
            name = path.name
            if actor["kind"] == "merchant":
                groups.setdefault("merchant", []).append((name, im))
            else:
                stem = name.rsplit("_", 1)[0]  # prefix_state_dir
                groups.setdefault(stem, []).append((name, im))
        for g, items in groups.items():
            seen = {}
            for name, im in items:
                h = md5_bytes(png_bytes(im))
                if h in seen:
                    errs.append("duplicate md5 %s == %s" % (name, seen[h]))
                seen[h] = name
        print("selfcheck %-13s frames=%d %s" % (aid, len(frames), "OK" if not errs else "FAIL"))
        for e in errs[:10]:
            print("  - %s" % e)
        if errs:
            bad += 1
    ok = bad == 0
    print("selfcheck= %s frames= %d" % ("PASS" if ok else "FAIL", total))
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# Generate / verify
# ---------------------------------------------------------------------------
PLAYER_HOLDS = ("player_one", "player_two")


def resolve_actors(value):
    if value == "all":
        return [a for a in ACTOR_ORDER if a != "merchant"]
    if value == "player":
        return list(PLAYER_HOLDS)
    return [value]


def missing_sources(actor_ids, src_dir=SRC_DIR):
    miss = []
    for aid in actor_ids:
        actor = ACTORS[aid]
        for n in source_names(actor).values():
            if not source_path(actor, n, src_dir).is_file():
                miss.append(n)
    return miss


def cmd_generate(actor_ids, src_dir=SRC_DIR):
    miss = missing_sources(actor_ids, src_dir)
    if miss:
        print("ERROR missing source files (%d):" % len(miss))
        for n in miss:
            print("  - %s" % (src_dir / n))
        print("generate= FAIL written= 0")
        return 1
    total = 0
    for aid in actor_ids:
        frames = build_actor_frames(aid, src_dir)
        # build everything first, then write (no half-written actor)
        payload = [(p, png_bytes(im)) for p, im in frames]
        for p, data in payload:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        total += len(payload)
        print("actor= %-13s frames= %d written= %d" % (aid, len(payload), len(payload)))
    print("generate= PASS written= %d" % total)
    return 0


def cmd_verify(actor_ids, src_dir=SRC_DIR):
    miss = missing_sources(actor_ids, src_dir)
    if miss:
        print("ERROR missing source files (%d):" % len(miss))
        for n in miss:
            print("  - %s" % (src_dir / n))
        print("verify= FAIL frames= 0")
        return 1
    total = 0
    mismatches = []
    missing_out = []
    for aid in actor_ids:
        if aid == "merchant":
            matched = 0
            for name, want in FROZEN_MERCHANT_MD5.items():
                p = SPRITES / name
                total += 1
                if not p.is_file():
                    missing_out.append(p)
                    continue
                got = md5_bytes(p.read_bytes())
                if got == want:
                    matched += 1
                else:
                    mismatches.append((p, got, want))
            print("actor= %-13s frames= %d matched= %d (frozen baseline)" % (aid, len(FROZEN_MERCHANT_MD5), matched))
            continue
        frames = build_actor_frames(aid, src_dir)
        matched = 0
        for p, im in frames:
            total += 1
            want = md5_bytes(png_bytes(im))
            if not p.is_file():
                missing_out.append(p)
                continue
            got = md5_bytes(p.read_bytes())
            if got == want:
                matched += 1
            else:
                mismatches.append((p, got, want))
        print("actor= %-13s frames= %d matched= %d" % (aid, len(frames), matched))
    for p in missing_out[:20]:
        print("  MISSING %s" % p)
    for p, got, want in mismatches[:20]:
        print("  MISMATCH %s disk=%s expected=%s" % (p, got, want))
    ok = not mismatches and not missing_out
    print("verify= %s frames= %d" % ("PASS" if ok else "FAIL", total))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="IT-020 route-4: AI pixel source JPG -> actor animation frames "
                    "(player 8 directions / enemies & Boss 4 directions; crop / nearest scale / "
                    "12-colour quantize / foot shadow / idle-walk-hit derive).")
    parser.add_argument("--actor", default="all",
                        choices=["player", "player_one", "player_two",
                                 "enemy_a", "enemy_b", "enemy_c",
                                 "enemy_boss_c1", "enemy_boss_c2", "merchant", "all"],
                        help="which actor to build: player = both hold sets (one/two), "
                             "player_one / player_two = single hold set, all = 276 frames (+4 merchant verified = 280) (default: all)")
    parser.add_argument("--verify", action="store_true",
                        help="recompute every frame and compare md5 with the files on disk; never writes")
    parser.add_argument("--selfcheck", action="store_true",
                        help="build frames in memory and assert frame invariants; never writes")
    parser.add_argument("--src-dir", default=str(SRC_DIR),
                        help="source image directory (default: docs/evidence/art/IT-018-frames; "
                             "merchant_front.jpg falls back to docs/evidence/art/IT-017-yangpian)")
    args = parser.parse_args(argv)
    actor_ids = resolve_actors(args.actor)
    if args.verify and args.actor == "all":
        actor_ids = list(ACTOR_ORDER)  # includes frozen merchant md5 check
    src_dir = Path(args.src_dir).resolve()
    if args.verify:
        return cmd_verify(actor_ids, src_dir)
    if args.selfcheck:
        return selfcheck(actor_ids)
    return cmd_generate(actor_ids, src_dir)


if __name__ == "__main__":
    sys.exit(main())
