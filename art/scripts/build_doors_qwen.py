# -*- coding: utf-8 -*-
"""IT-009 S4-B2: build the 4 themed doors (32x64) from one Qwen base per theme + art_postprocess.

One AI base per theme (closed state). The open state is derived from the SAME base by
art_postprocess.recolor_door_state (neon red #ff3b5c -> neon green #39ff88) and by retracting
the two door panels inside the aperture (x 12..19, y 17..46), so both states share identical
base frame pixels, identical alpha and the same-frame ratio is >= SAME_MIN (street 0.840 /
subway 0.840).

Usage:
    python art/scripts/build_doors_qwen.py --selection .cache/evidence/IT-009/b2/doors_selection.json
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
DOOR_DIR = ROOT / "client" / "Art" / "Sprites" / "Doors"

W, H = 32, 64
DOOR_RED = ap.DOOR_RED
DOOR_GREEN = ap.DOOR_GREEN
ACCENT = {"street": (0x4F, 0xD6, 0xDE), "subway": (0x00, 0xF0, 0xFF)}
ACCENT2 = {"street": (0x7D, 0x95, 0xA8), "subway": (0x9D, 0x4E, 0xDD)}
FALLBACK = [(0x5A, 0x66, 0x78), (0x3A, 0x43, 0x54), (0x7A, 0x88, 0x9C),
            (0x4F, 0x5C, 0x72), (0x46, 0x52, 0x67), (0x23, 0x2C, 0x3E)]

AP_X0, AP_X1 = 12, 19
AP_Y0, AP_Y1 = 7, 56
DOORWAY_OPEN = (17, 46)
STATUS_X0, STATUS_X1 = 0, 2
STATUS_CORE_Y = (18, 52)
# IT-010 group 2b: per-theme brightness target and minimum same-frame ratio (not below IT-009).
TARGET_LUM = {"street": 21.0, "subway": 26.0}
SAME_MIN = {"street": 0.840, "subway": 0.840}
STATUS_MIN_PCT = 5.0
NOISE_MAX_PCT = 5.0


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


def _fill_white(im, bg_rgb=(0x23, 0x2C, 0x3E), tolerance=42):
    """Replace near-white background pixels with a dark backing colour (doors stay opaque)."""
    arr = _arr(im)
    rgb = arr[:, :, :3].astype(np.int32)
    white = np.array([255, 255, 255], dtype=np.int32)
    near = np.abs(rgb - white).max(axis=2) <= tolerance
    arr[near, 0:3] = bg_rgb
    arr[:, :, 3] = 255
    return _img(arr)


def _palette_from(arr, theme):
    """10 median-cut colours from the base + forced semantic / theme colours (<= 16)."""
    im = _img(arr)
    q = ap.quantize_palette(im, max_colors=10)
    qa = _arr(q)
    uniq = [tuple(int(v) for v in c) for c in np.unique(qa[:, :, :3].reshape(-1, 3), axis=0)]
    uniq = [c for c in uniq if c != DOOR_GREEN]
    forced = [DOOR_RED, ACCENT[theme], ACCENT2[theme]]
    pal = []
    for c in forced + uniq:
        if c not in pal:
            pal.append(c)
    for c in FALLBACK:
        if len(pal) >= 8:
            break
        if c not in pal:
            pal.append(c)
    if len(pal) > 16:
        pal = pal[:16]
    return pal


def _lum_mean(arr):
    op = arr[:, :, 3] == 255
    if not op.any():
        return 0.0
    c = arr[:, :, :3][op].astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2]).mean())


def _isolated_pct(arr):
    op = arr[:, :, 3] > 0
    rgb = arr[:, :, :3].astype(np.int32)
    h, w = op.shape
    iso = 0
    total = int(op.sum())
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
    return 100.0 * iso / max(1, total)


def build_closed(raw_path, theme):
    im = Image.open(raw_path).convert("RGB")
    im = _crop_to_aspect(im, W, H)
    im = im.resize((W, H), Image.BOX)
    im = _fill_white(im)
    arr = _arr(im)
    pal = _palette_from(arr, theme)
    q = ap.quantize_palette(_img(arr), palette=pal)
    # IT-010 group 2b: lift the body luminance BEFORE painting the exact semantic / accent colours,
    # so the forced hex accents stay exact.
    q = ap.recalibrate_luminance(q, target=TARGET_LUM[theme])
    a = _arr(q)
    a[:, :, 3] = 255

    def rect(x0, y0, x1, y1, c):
        a[y0:y1 + 1, x0:x1 + 1, 0:3] = c
        a[y0:y1 + 1, x0:x1 + 1, 3] = 255

    # theme accent trim (exact hex present) + status light core (#ff3b5c)
    rect(1, 4, 1, 59, ACCENT[theme])
    rect(10, 5, 21, 5, ACCENT[theme])
    rect(10, 6, 21, 6, ACCENT2[theme])
    rect(10, 57, 21, 57, ACCENT2[theme])
    rect(10, 58, 21, 58, ACCENT[theme])
    rect(STATUS_X0, STATUS_CORE_Y[0], STATUS_X1, STATUS_CORE_Y[1], DOOR_RED)
    # guarantee no green in the closed state
    green = np.array(DOOR_GREEN, dtype=np.uint8)
    is_green = (a[:, :, :3] == green).all(axis=2)
    if is_green.any():
        a[is_green, 0:3] = DOOR_RED
    # IT-010 group 2b: isolated-noise cleanup on the closed base (open derives from it).
    a = _arr(ap.remove_isolated_noise(_img(a)))
    return a


def build_open(closed):
    """Open state from the closed base: recolor red->green + retract panels inside the aperture."""
    opened = _arr(ap.recolor_door_state(_img(closed), DOOR_RED, DOOR_GREEN))
    # pick two dark palette colours already present (void / track)
    opaque = opened[opened[:, :, 3] == 255][:, :3]
    uniq = [tuple(int(v) for v in c) for c in np.unique(opaque.reshape(-1, 3), axis=0)]
    lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    dark = sorted(uniq, key=lum)[:2]
    void = dark[0]
    track = dark[1] if len(dark) > 1 else dark[0]
    y0, y1 = DOORWAY_OPEN
    opened[y0:y1 + 1, AP_X0:AP_X1 + 1, 0:3] = void
    opened[y0:y1 + 1, AP_X0, 0:3] = track
    opened[y0:y1 + 1, AP_X1, 0:3] = track
    opened[31:33, AP_X0 + 1:AP_X1, 0:3] = DOOR_GREEN
    opened[y0:y1 + 1, AP_X0:AP_X1 + 1, 3] = 255
    # any residual red -> green
    red = np.array(DOOR_RED, dtype=np.uint8)
    is_red = (opened[:, :, :3] == red).all(axis=2)
    if is_red.any():
        opened[is_red, 0:3] = DOOR_GREEN
    # IT-010 group 2b: isolated-noise cleanup on the open state, keeping the frame ring untouched.
    cleaned = _arr(ap.remove_isolated_noise(_img(opened)))
    ring = np.zeros(opened.shape[:2], dtype=bool)
    ring[0, :] = ring[-1, :] = True
    ring[:, 0] = ring[:, -1] = True
    ring[:, :3] = False
    opened[~ring] = cleaned[~ring]
    return opened


def verify(theme, closed, opened):
    ok = True
    c_has_red = bool(((closed[:, :, :3] == np.array(DOOR_RED, dtype=np.uint8)).all(axis=2)
                      & (closed[:, :, 3] == 255)).any())
    c_has_green = bool(((closed[:, :, :3] == np.array(DOOR_GREEN, dtype=np.uint8)).all(axis=2)
                        & (closed[:, :, 3] == 255)).any())
    o_has_red = bool(((opened[:, :, :3] == np.array(DOOR_RED, dtype=np.uint8)).all(axis=2)
                      & (opened[:, :, 3] == 255)).any())
    o_has_green = bool(((opened[:, :, :3] == np.array(DOOR_GREEN, dtype=np.uint8)).all(axis=2)
                        & (opened[:, :, 3] == 255)).any())
    semantic = c_has_red and not c_has_green and o_has_green and not o_has_red
    alpha_same = bool(np.array_equal(closed[:, :, 3], opened[:, :, 3]))
    h, w = closed.shape[:2]
    ring = np.zeros((h, w), dtype=bool)
    ring[0, :] = ring[-1, :] = True
    ring[:, 0] = ring[:, -1] = True
    ring[:, :3] = False
    diff = (closed != opened).any(axis=2)
    ring_same = bool(not (diff & ring).any())
    same_ratio = float((~diff).sum()) / float(h * w)
    colors = len({tuple(int(v) for v in c) for c in closed[closed[:, :, 3] == 255][:, :3]})
    margins = (int(np.where(closed[:, :, 3] == 255)[1].min()),
               int(np.where(closed[:, :, 3] == 255)[0].min()),
               w - 1 - int(np.where(closed[:, :, 3] == 255)[1].max()),
               h - 1 - int(np.where(closed[:, :, 3] == 255)[0].max()))
    ok = bool(semantic and alpha_same and ring_same and same_ratio >= SAME_MIN[theme]
              and 8 <= colors <= 16 and max(margins) <= 1
              and bool((closed[:, 31, 3] == 255).all()))
    lum_c = _lum_mean(closed)
    lum_o = _lum_mean(opened)
    red_pct = 100.0 * float(((closed[:, :, :3] == np.array(DOOR_RED, dtype=np.uint8)).all(axis=2)
                             & (closed[:, :, 3] == 255)).sum()) / float(h * w)
    green_pct = 100.0 * float(((opened[:, :, :3] == np.array(DOOR_GREEN, dtype=np.uint8)).all(axis=2)
                               & (opened[:, :, 3] == 255)).sum()) / float(h * w)
    noise_c = _isolated_pct(closed)
    noise_o = _isolated_pct(opened)
    lum_min = 20.0 if theme == "street" else 25.0
    ok = bool(ok and lum_c >= lum_min and lum_o >= lum_min
              and red_pct >= STATUS_MIN_PCT and green_pct >= STATUS_MIN_PCT
              and noise_c <= NOISE_MAX_PCT and noise_o <= NOISE_MAX_PCT)
    print("door   %-8s colors=%d same=%.1f%% ring_same=%d alpha_same=%d semantic=%d margins=%s "
          "lum=%.2f/%.2f status=%.2f%%/%.2f%% noise=%.2f%%/%.2f%% -> %s"
          % (theme, colors, same_ratio * 100.0, int(ring_same), int(alpha_same), int(semantic),
             list(margins), lum_c, lum_o, red_pct, green_pct, noise_c, noise_o,
             "OK" if ok else "FAIL"))
    return ok, colors, same_ratio


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON {door_street_base, door_subway_base} raw paths")
    ap_.add_argument("--out-dir", default=str(DOOR_DIR))
    args = ap_.parse_args()
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    all_ok = True
    for theme in ("street", "subway"):
        closed = build_closed(sel["door_%s_base" % theme], theme)
        opened = build_open(closed)
        ok, colors, same = verify(theme, closed, opened)
        all_ok = all_ok and ok
        Image.fromarray(closed, "RGBA").save(out_dir / ("door_%s_closed.png" % theme), format="PNG")
        Image.fromarray(opened, "RGBA").save(out_dir / ("door_%s_open.png" % theme), format="PNG")
    print("doors_written= 4")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
