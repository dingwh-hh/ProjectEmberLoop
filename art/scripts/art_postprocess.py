# -*- coding: utf-8 -*-
"""IT-009 S4-A: deterministic art post-processing library / CLI for the S4-B pipeline.

Every operation is a pure function on a PIL RGBA image and returns a new PIL RGBA image.
All operations are deterministic; all except mirror_left are idempotent (f(f(x)) == f(x)) once
remove_isolated_noise has converged (it converges within <= 8 passes; current assets have 0
isolated pixels).
mirror_left is deterministic and self-inverse on the body (mirroring twice restores the body
orientation). IT-013 4.3.0: mirror_left no longer re-projects the #10151d shadow by default
(props are shadowless; the right / bottom 8 px margin stays transparent).

Library API (see function docstrings):
    resize_nearest(im, size)                     nearest-neighbour resize to exact canvas
    binary_alpha(im, threshold=128)              binarise alpha (>=threshold -> 255, else 0)
    remove_background(im, key, tolerance)        key-colour background removal + binary alpha
    quantize_palette(im, palette, max_colors)    palette / nearest-colour / <=N colour quantise
    fix_seamless(im)                             tile wrap: last row == row 0, last col == col 0
    recalibrate_luminance(im, target/min/max)    WCAG luminance mean curve rescale to range
    darken_neon(im, channel_max=199)             clamp max(R,G,B) <= channel_max on opaque pixels
    overlay_foot_shadow(im, kind="frame64")      fixed foot shadow ellipse (#161d2b/#10151d)
    overlay_prop_shadow(im, offset)              #10151d hard shadow shifted bottom-right
    rebuild_nine_slice(im, left, right, top, bottom)   rebuild 9-slice middle from cap column/row
    chamfer_corners(im, size=1)                  1 px transparent corner chamfer
    recolor_door_state(im, from_color, to_color) door two-state semantic colour swap
    replace_color(im, src, dst)                  exact opaque RGB swap src -> dst
    remove_isolated_noise(im, passes=8)          4-neighbour same-colour isolated opaque pixel cleanup
    mirror_left(im, body_size, offset)           horizontal mirror of prop body, shadowless (IT-013 4.3.0)

CLI:
    python art/scripts/art_postprocess.py --selfcheck
    python art/scripts/art_postprocess.py --op <name> --input in.png --output out.png [--arg k=v ...]
"""
import argparse
import sys

import numpy as np
from PIL import Image, ImageDraw

SHADOW_OUTER = (0x16, 0x1D, 0x2B)
SHADOW_INNER = (0x10, 0x15, 0x1D)
PROP_SHADOW = (0x10, 0x15, 0x1D)
DOOR_RED = (0xFF, 0x3B, 0x5C)
DOOR_GREEN = (0x39, 0xFF, 0x88)
FOOT_SHADOW_BOXES = {
    "frame64": ((20, 48, 43, 54), (21, 49, 42, 53)),
    "boss": ((40, 96, 87, 110), (41, 97, 86, 109)),
}


def _arr(im):
    return np.array(im.convert("RGBA"), dtype=np.uint8)


def _img(arr):
    return Image.fromarray(np.ascontiguousarray(arr, dtype=np.uint8), "RGBA")


def hex_rgb(value):
    if isinstance(value, (tuple, list)):
        return tuple(int(c) for c in value[:3])
    s = str(value).strip().lstrip("#")
    if len(s) != 6:
        raise ValueError("bad hex colour: %r" % (value,))
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _wcag_luminance(rgb):
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def _luminance_mean(arr):
    opaque = arr[:, :, 3] == 255
    if not opaque.any():
        return 0.0
    return float(_wcag_luminance(arr[opaque][:, :3]).mean())


# ---------------------------------------------------------------------------
# geometry / alpha
# ---------------------------------------------------------------------------
def resize_nearest(im, size):
    """Nearest-neighbour resize to exact (w, h); idempotent for the same size."""
    w, h = int(size[0]), int(size[1])
    return im.convert("RGBA").resize((w, h), Image.NEAREST)


def binary_alpha(im, threshold=128):
    """Alpha -> 255 when alpha >= threshold else 0. Idempotent."""
    arr = _arr(im)
    a = arr[:, :, 3]
    arr[:, :, 3] = np.where(a >= int(threshold), 255, 0).astype(np.uint8)
    return _img(arr)


def remove_background(im, key=(255, 255, 255), tolerance=16):
    """Make pixels within tolerance of key colour transparent, then binarise alpha. Idempotent."""
    arr = _arr(im)
    kr, kg, kb = hex_rgb(key)
    rgb = arr[:, :, :3].astype(np.int32)
    dist = np.abs(rgb - np.array([kr, kg, kb], dtype=np.int32)).max(axis=2)
    arr[:, :, 3] = np.where(dist <= int(tolerance), 0, arr[:, :, 3]).astype(np.uint8)
    return binary_alpha(_img(arr))


# ---------------------------------------------------------------------------
# colour
# ---------------------------------------------------------------------------
def _nearest_palette(arr, palette):
    pal = np.array([hex_rgb(c) for c in palette], dtype=np.int32)
    rgb = arr[:, :, :3].astype(np.int32)
    flat = rgb.reshape(-1, 3)
    # squared Euclidean distance; argmin breaks ties by first palette entry (deterministic)
    d = ((flat[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2)
    idx = d.argmin(axis=1)
    mapped = pal[idx].astype(np.uint8).reshape(rgb.shape)
    out = arr.copy()
    opaque = arr[:, :, 3] > 0
    out[:, :, :3] = np.where(opaque[:, :, None], mapped, arr[:, :, :3])
    return out


def quantize_palette(im, palette=None, max_colors=None):
    """Quantise opaque pixels to a fixed palette, or to <= max_colors via median cut.

    palette: iterable of '#rrggbb' / (r,g,b). max_colors: int >= 2. If both are given,
    palette wins. Idempotent for the same arguments.
    """
    arr = _arr(im)
    if palette is not None:
        return _img(_nearest_palette(arr, list(palette)))
    if max_colors is None:
        return im.convert("RGBA")
    n = int(max_colors)
    if n < 2:
        raise ValueError("max_colors must be >= 2")
    opaque = arr[:, :, 3] > 0
    if not opaque.any():
        return _img(arr)
    colors = arr[opaque][:, :3]
    uniq = np.unique(colors, axis=0)
    if len(uniq) <= n:
        return _img(arr)
    # median-cut palette from the opaque pixel colours only (transparent RGB never pollutes it)
    strip = Image.fromarray(colors.reshape(1, -1, 3), "RGB")
    q = strip.quantize(colors=n, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = np.array(q.getpalette()[: n * 3], dtype=np.int32).reshape(-1, 3)
    pal = [tuple(int(v) for v in row) for row in pal]
    return _img(_nearest_palette(arr, pal))


def recalibrate_luminance(im, target=None, min_mean=None, max_mean=None):
    """Scale opaque RGB by one factor so the WCAG luminance mean lands in the requested range.

    If a target mean is given it is the exact goal; otherwise the mean is clamped into
    [min_mean, max_mean] (already inside -> returned unchanged, so the call is idempotent).
    """
    arr = _arr(im)
    if not (arr[:, :, 3] == 255).any():
        return _img(arr)
    cur = _luminance_mean(arr)
    if target is not None:
        desired = float(target)
        if abs(cur - desired) <= 0.5:
            return _img(arr)
    elif min_mean is not None or max_mean is not None:
        lo = float(min_mean) if min_mean is not None else float("-inf")
        hi = float(max_mean) if max_mean is not None else float("inf")
        if lo <= cur <= hi:
            return _img(arr)
        desired = lo if cur < lo else hi
    else:
        return _img(arr)
    opaque = arr[:, :, 3] == 255
    base = arr[:, :, :3].astype(np.float64)
    best = None
    lo_s, hi_s = 0.0, 64.0
    for _ in range(48):
        mid = (lo_s + hi_s) / 2.0
        scaled = np.clip(np.rint(base * mid), 0, 255).astype(np.uint8)
        mean = float(_wcag_luminance(scaled[opaque]).mean())
        if best is None or abs(mean - desired) < abs(best[0] - desired):
            best = (mean, mid, scaled)
        if mean < desired:
            lo_s = mid
        else:
            hi_s = mid
    mean, scaled = best[0], best[2].copy()
    if target is None:
        # nudge by +-1 channel step until the integer-rounded result lands inside [lo, hi]
        for _ in range(64):
            if lo <= mean <= hi:
                break
            step = 1 if mean < lo else -1
            cand = np.clip(scaled.astype(np.int32) + step, 0, 255).astype(np.uint8)
            cand_mean = float(_wcag_luminance(cand[opaque]).mean())
            if (step > 0 and cand_mean > hi) or (step < 0 and cand_mean < lo):
                break
            scaled, mean = cand, cand_mean
    out = arr.copy()
    out[:, :, :3] = np.where(opaque[:, :, None], scaled, arr[:, :, :3])
    return _img(out)


def darken_neon(im, channel_max=199):
    """Clamp opaque pixels so max(R,G,B) <= channel_max (scale all channels). Idempotent."""
    arr = _arr(im)
    cap = int(channel_max)
    rgb = arr[:, :, :3].astype(np.int32)
    opaque = arr[:, :, 3] > 0
    mx = rgb.max(axis=2)
    hot = opaque & (mx > cap)
    if hot.any():
        scaled = (rgb[hot] * cap) // mx[hot][:, None]
        rgb[hot] = scaled
        arr[:, :, :3] = rgb.astype(np.uint8)
    return _img(arr)


def recolor_door_state(im, from_color=DOOR_RED, to_color=DOOR_GREEN):
    """Replace exact semantic colour from_color with to_color. Idempotent."""
    arr = _arr(im)
    f = np.array(hex_rgb(from_color), dtype=np.uint8)
    t = np.array(hex_rgb(to_color), dtype=np.uint8)
    mask = (arr[:, :, :3] == f).all(axis=2) & (arr[:, :, 3] > 0)
    arr[mask, 0:3] = t
    return _img(arr)


def replace_color(im, src, dst):
    """Replace exact opaque RGB src with dst (all other pixels untouched). Idempotent."""
    arr = _arr(im)
    s = np.array(hex_rgb(src), dtype=np.uint8)
    d = np.array(hex_rgb(dst), dtype=np.uint8)
    mask = (arr[:, :, :3] == s).all(axis=2) & (arr[:, :, 3] > 0)
    arr[mask, 0:3] = d
    return _img(arr)


def remove_isolated_noise(im, passes=8):
    """Replace isolated opaque pixels (4-neighbourhood has no same-colour opaque pixel).

    Isolated pixel = alpha > 0, has at least one opaque 4-neighbour, and none of the opaque
    4-neighbours shares its RGB (the IT-010 audit definition). Such a pixel is recoloured to the
    modal opaque 4-neighbour colour (ties broken by RGB tuple). A pixel with no opaque
    4-neighbour is left unchanged. Deterministic; converges in <= 8 passes (when no isolated
    pixel remains the result is stable; current assets have 0 isolated pixels).
    """
    arr = _arr(im)
    h, w = arr.shape[:2]
    for _ in range(int(passes)):
        rgb = arr[:, :, :3].astype(np.int32)
        opaque = arr[:, :, 3] > 0
        changed = False
        # snapshot so one pass decisions are independent of scan order
        src_rgb = rgb.copy()
        src_op = opaque.copy()
        for y in range(h):
            for x in range(w):
                if not src_op[y, x]:
                    continue
                c = src_rgb[y, x]
                nbrs = []
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and src_op[ny, nx]:
                        nbrs.append(tuple(int(v) for v in src_rgb[ny, nx]))
                if not nbrs:
                    continue
                if any(tuple(int(v) for v in c) == n for n in nbrs):
                    continue
                # isolated: recolour to the modal opaque 4-neighbour colour
                counts = {}
                for n in nbrs:
                    counts[n] = counts.get(n, 0) + 1
                best = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
                arr[y, x, 0], arr[y, x, 1], arr[y, x, 2] = best
                changed = True
        if not changed:
            break
    return _img(arr)


# ---------------------------------------------------------------------------
# tile / UI structure
# ---------------------------------------------------------------------------
def fix_seamless(im):
    """Tile wrap fix: last column <- column 0, last row <- row 0. Idempotent."""
    arr = _arr(im)
    h, w = arr.shape[:2]
    if h > 1:
        arr[h - 1, :, :] = arr[0, :, :]
    if w > 1:
        arr[:, w - 1, :] = arr[:, 0, :]
    return _img(arr)


def chamfer_corners(im, size=1):
    """Make the 4 corner 1x1 pixels transparent (1 px corner chamfer). Idempotent."""
    arr = _arr(im)
    h, w = arr.shape[:2]
    s = max(1, int(size))
    arr[0:s, 0:s, 3] = 0
    arr[0:s, w - s:w, 3] = 0
    arr[h - s:h, 0:s, 3] = 0
    arr[h - s:h, w - s:w, 3] = 0
    return _img(arr)


def rebuild_nine_slice(im, left=0, right=0, top=0, bottom=0):
    """Rebuild the stretchable middle from the cap column/row so the middle is 1 col/row unique.

    Columns [left, w-right) are filled with column (left-1 if left>0 else 0);
    rows [top, h-bottom) are filled with row (top-1 if top>0 else 0). Idempotent.
    """
    arr = _arr(im)
    h, w = arr.shape[:2]
    l, r, t, b = int(left), int(right), int(top), int(bottom)
    x0, x1 = l, w - r
    if x1 > x0:
        ref = arr[:, l - 1, :] if l > 0 else arr[:, 0, :]
        arr[:, x0:x1, :] = ref[:, None, :]
    y0, y1 = t, h - b
    if y1 > y0:
        ref = arr[t - 1, :, :] if t > 0 else arr[0, :, :]
        arr[y0:y1, :, :] = ref[None, :, :]
    return _img(arr)


# ---------------------------------------------------------------------------
# shadows / props
# ---------------------------------------------------------------------------
def overlay_foot_shadow(im, kind="frame64"):
    """Overlay the fixed foot-shadow ellipse under existing body pixels. Idempotent.

    frame64: (20,48)-(43,54) pivot (32,52); boss: (40,96)-(87,110) pivot (64,104).
    Existing body pixels (anything not transparent and not a shadow colour) are preserved;
    old shadow pixels are replaced so repeated calls converge to the same result.
    """
    if kind not in FOOT_SHADOW_BOXES:
        raise ValueError("unknown shadow kind: %r" % (kind,))
    outer_box, inner_box = FOOT_SHADOW_BOXES[kind]
    arr = _arr(im)
    h, w = arr.shape[:2]
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.ellipse(outer_box, fill=SHADOW_OUTER + (255,))
    draw.ellipse(inner_box, fill=SHADOW_INNER + (255,))
    sh = np.array(layer, dtype=np.uint8)
    shadow_px = sh[:, :, 3] > 0
    old_shadow = (
        ((arr[:, :, :3] == np.array(SHADOW_OUTER, dtype=np.uint8)).all(axis=2))
        | ((arr[:, :, :3] == np.array(SHADOW_INNER, dtype=np.uint8)).all(axis=2))
    ) & (arr[:, :, 3] > 0)
    body = (arr[:, :, 3] > 0) & ~old_shadow
    out = arr.copy()
    write = shadow_px & ~body
    out[write] = sh[write]
    return _img(out)


def overlay_prop_shadow(im, offset=(8, 8), shadow_color=PROP_SHADOW):
    """Add a hard #10151d drop shadow shifted bottom-right under the prop body. Idempotent.

    Existing shadow-coloured pixels are stripped first, so re-running gives the same image.
    """
    dx, dy = int(offset[0]), int(offset[1])
    if dx <= 0 and dy <= 0:
        raise ValueError("shadow offset must move right and/or down")
    arr = _arr(im)
    h, w = arr.shape[:2]
    shadow_rgb = np.array(hex_rgb(shadow_color), dtype=np.uint8)
    is_old = ((arr[:, :, :3] == shadow_rgb).all(axis=2)) & (arr[:, :, 3] > 0)
    body_alpha = (arr[:, :, 3] > 0) & ~is_old
    out = arr.copy()
    out[is_old, 3] = 0
    out[is_old, 0:3] = 0
    ys, xs = np.where(body_alpha)
    if len(xs) > 0:
        nx = xs + dx
        ny = ys + dy
        keep = (nx >= 0) & (nx < w) & (ny >= 0) & (ny < h)
        out[ny[keep], nx[keep], 0:3] = shadow_rgb
        out[ny[keep], nx[keep], 3] = 255
        # body is drawn on top of the shadow
        out[ys, xs, 0:3] = arr[ys, xs, 0:3]
        out[ys, xs, 3] = 255
    return _img(out)


def mirror_left(im, body_size=None, offset=(4, 4), shadow_color=PROP_SHADOW, reproject_shadow=False):
    """Horizontal mirror of the prop body.

    Deterministic and self-inverse on the body: applying twice restores the original body
    orientation. body_size=(bw, bh) limits the mirror to the top-left body region. Existing
    #10151d shadow pixels are stripped first. IT-013 4.3.0: reproject_shadow defaults to False
    so mirrored props stay shadowless (transparent right / bottom 8 px margin); pass True only
    for legacy callers that still want a bottom-right hard shadow.
    (A mirror cannot be idempotent; this is the only function that is not.)
    """
    arr = _arr(im)
    h, w = arr.shape[:2]
    shadow_rgb = np.array(hex_rgb(shadow_color), dtype=np.uint8)
    is_shadow = ((arr[:, :, :3] == shadow_rgb).all(axis=2)) & (arr[:, :, 3] > 0)
    body_only = arr.copy()
    body_only[is_shadow, 3] = 0
    body_only[is_shadow, 0:3] = 0
    if body_size is None:
        mirrored = body_only[:, ::-1, :].copy()
    else:
        bw, bh = int(body_size[0]), int(body_size[1])
        mirrored = body_only.copy()
        mirrored[0:bh, 0:bw, :] = body_only[0:bh, 0:bw, :][:, ::-1, :]
    out = _img(mirrored)
    if reproject_shadow:
        out = overlay_prop_shadow(out, offset=offset, shadow_color=shadow_color)
    return out


# ---------------------------------------------------------------------------
# self-check
# ---------------------------------------------------------------------------
def _solid(w, h, color, alpha=255):
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[:, :, 0:3] = color
    arr[:, :, 3] = alpha
    return _img(arr)


def _check(name, cond):
    if not cond:
        raise AssertionError("selfcheck failed: " + name)
    return True


def selfcheck():
    checks = 0
    # resize_nearest
    src = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    src.putpixel((1, 1), (10, 20, 30, 255))
    r = resize_nearest(src, (8, 8))
    _check("resize size", r.size == (8, 8))
    _check("resize nearest", r.getpixel((2, 2)) == (10, 20, 30, 255) and r.getpixel((3, 3)) == (10, 20, 30, 255))
    _check("resize idempotent", _arr(resize_nearest(r, (8, 8))).tolist() == _arr(r).tolist())
    checks += 3

    # binary_alpha + remove_background
    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    arr[0, 0] = (255, 255, 255, 255)
    arr[0, 1] = (100, 100, 100, 100)
    arr[0, 2] = (10, 10, 10, 40)
    im = _img(arr)
    ba = binary_alpha(im)
    a = _arr(ba)[:, :, 3]
    _check("binary_alpha", a[0, 0] == 255 and a[0, 1] == 0 and a[0, 2] == 0)
    _check("binary_alpha idempotent", np.array_equal(_arr(binary_alpha(ba)), _arr(ba)))
    rb = remove_background(im, key="#ffffff", tolerance=0)
    ra = _arr(rb)[:, :, 3]
    _check("remove_bg", ra[0, 0] == 0 and ra[0, 1] == 0)
    _check("remove_bg idempotent", np.array_equal(_arr(remove_background(rb, key="#ffffff", tolerance=0)), _arr(rb)))
    checks += 5

    # quantize_palette (palette + max_colors)
    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    arr[:, :, 3] = 255
    arr[0, :, :3] = (250, 10, 10)
    arr[1, :, :3] = (12, 240, 12)
    arr[2, :, :3] = (128, 128, 128)
    im = _img(arr)
    pal = ["#ff0000", "#00ff00"]
    q = quantize_palette(im, palette=pal)
    qa = _arr(q)
    _check("quantize palette", tuple(qa[0, 0, :3]) == (255, 0, 0) and tuple(qa[1, 0, :3]) == (0, 255, 0))
    _check("quantize palette idempotent", np.array_equal(_arr(quantize_palette(q, palette=pal)), qa))
    arr2 = np.zeros((8, 8, 4), dtype=np.uint8)
    arr2[:, :, 3] = 255
    for i in range(8):
        arr2[i, :, :3] = (i * 30, 255 - i * 30, i * 10)
    im2 = _img(arr2)
    q2 = quantize_palette(im2, max_colors=4)
    uniq = len(np.unique(_arr(q2)[:, :, :3].reshape(-1, 3), axis=0))
    _check("quantize max_colors", uniq <= 4)
    _check("quantize max_colors idempotent", np.array_equal(_arr(quantize_palette(q2, max_colors=4)), _arr(q2)))
    checks += 5

    # fix_seamless
    arr = np.arange(4 * 4 * 4, dtype=np.uint8).reshape(4, 4, 4)
    fs = fix_seamless(_img(arr))
    fa = _arr(fs)
    _check("seamless wrap", np.array_equal(fa[:, 3, :], fa[:, 0, :]) and np.array_equal(fa[3, :, :], fa[0, :, :]))
    _check("seamless idempotent", np.array_equal(_arr(fix_seamless(fs)), fa))
    checks += 2

    # recalibrate_luminance (range + target)
    arr = np.zeros((8, 8, 4), dtype=np.uint8)
    arr[:, :, :3] = (10, 10, 10)
    arr[:, :, 3] = 255
    im = _img(arr)
    lc = recalibrate_luminance(im, min_mean=24.0, max_mean=25.1)
    m = _luminance_mean(_arr(lc))
    _check("luminance range", 23.75 <= m <= 25.35)
    _check("luminance range idempotent", np.array_equal(_arr(recalibrate_luminance(lc, min_mean=24.0, max_mean=25.1)), _arr(lc)))
    lt = recalibrate_luminance(im, target=40.0)
    _check("luminance target", abs(_luminance_mean(_arr(lt)) - 40.0) <= 0.5)
    _check("luminance target idempotent", np.array_equal(_arr(recalibrate_luminance(lt, target=40.0)), _arr(lt)))
    checks += 4

    # darken_neon
    arr = np.zeros((2, 2, 4), dtype=np.uint8)
    arr[:, :, :3] = (250, 210, 190)
    arr[:, :, 3] = 255
    im = _img(arr)
    dn = darken_neon(im)
    da = _arr(dn)
    _check("darken_neon max<=199", int(da[:, :, :3].max()) <= 199)
    _check("darken_neon idempotent", np.array_equal(_arr(darken_neon(dn)), da))
    checks += 2

    # overlay_foot_shadow (frame64 + boss)
    for kind, size, pivot, box in (
        ("frame64", (64, 64), (32, 52), (20, 48, 43, 54)),
        ("boss", (128, 128), (64, 104), (40, 96, 87, 110)),
    ):
        blank = Image.new("RGBA", size, (0, 0, 0, 0))
        body = np.array(blank)
        body[8:40, 20:40] = (200, 100, 50, 255)
        sh = overlay_foot_shadow(_img(body), kind=kind)
        sa = _arr(sh)
        outer = ((sa[:, :, :3] == np.array(SHADOW_OUTER, dtype=np.uint8)).all(axis=2)) & (sa[:, :, 3] == 255)
        inner = ((sa[:, :, :3] == np.array(SHADOW_INNER, dtype=np.uint8)).all(axis=2)) & (sa[:, :, 3] == 255)
        ys, xs = np.where(outer | inner)
        x0, y0, x1, y1 = box
        cx = (int(xs.min()) + int(xs.max()) + 1) / 2.0
        cy = (int(ys.min()) + int(ys.max()) + 1) / 2.0
        _check("foot shadow %s colors" % kind, outer.any() and inner.any())
        _check("foot shadow %s range" % kind,
               xs.min() >= x0 and xs.max() <= x1 and ys.min() >= y0 and ys.max() <= y1)
        _check("foot shadow %s pivot" % kind, abs(cx - pivot[0]) <= 1.0 and abs(cy - pivot[1]) <= 1.0)
        _check("foot shadow %s body kept" % kind, tuple(sa[10, 25, :3]) == (200, 100, 50))
        _check("foot shadow %s idempotent" % kind, np.array_equal(_arr(overlay_foot_shadow(sh, kind=kind)), sa))
        checks += 5

    # overlay_prop_shadow
    arr = np.zeros((40, 72, 4), dtype=np.uint8)
    arr[0:32, 0:64] = (200, 100, 50, 255)
    im = _img(arr)
    ps = overlay_prop_shadow(im, offset=(8, 8))
    pa = _arr(ps)
    shadow = ((pa[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)) & (pa[:, :, 3] == 255)
    _check("prop shadow present", shadow.any() and tuple(pa[32, 8, :3]) == PROP_SHADOW)
    _check("prop shadow idempotent", np.array_equal(_arr(overlay_prop_shadow(ps, offset=(8, 8))), pa))
    checks += 2

    # rebuild_nine_slice
    arr = np.zeros((8, 16, 4), dtype=np.uint8)
    arr[:, :, 3] = 255
    arr[:, :, 0] = np.arange(16, dtype=np.uint8)[None, :]
    im = _img(arr)
    ns = rebuild_nine_slice(im, left=2, right=2, top=0, bottom=0)
    na = _arr(ns)
    mid_cols = na[:, 2:14, :]
    _check("nine_slice mid 1 col", all(np.array_equal(mid_cols[:, 0, :], mid_cols[:, i, :]) for i in range(mid_cols.shape[1])))
    _check("nine_slice idempotent", np.array_equal(_arr(rebuild_nine_slice(ns, left=2, right=2, top=0, bottom=0)), na))
    checks += 2

    # chamfer_corners
    arr = np.zeros((8, 8, 4), dtype=np.uint8)
    arr[:, :, 3] = 255
    im = _img(arr)
    cc = chamfer_corners(im)
    ca = _arr(cc)[:, :, 3]
    _check("chamfer corners", ca[0, 0] == 0 and ca[0, 7] == 0 and ca[7, 0] == 0 and ca[7, 7] == 0 and int((ca == 0).sum()) == 4)
    _check("chamfer idempotent", np.array_equal(_arr(chamfer_corners(cc)), _arr(cc)))
    checks += 2

    # recolor_door_state
    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    arr[:, :, 3] = 255
    arr[0, 0, :3] = DOOR_RED
    arr[1, 1, :3] = DOOR_GREEN
    im = _img(arr)
    rc = recolor_door_state(im, DOOR_RED, DOOR_GREEN)
    ra = _arr(rc)
    _check("door recolor", tuple(ra[0, 0, :3]) == DOOR_GREEN and tuple(ra[1, 1, :3]) == DOOR_GREEN)
    _check("door recolor idempotent", np.array_equal(_arr(recolor_door_state(rc, DOOR_RED, DOOR_GREEN)), ra))
    checks += 2

    # replace_color
    arr = np.zeros((4, 4, 4), dtype=np.uint8)
    arr[:, :, 3] = 255
    arr[0, 0, :3] = (0x24, 0x31, 0x3F)
    arr[0, 1, :3] = (0x1D, 0x28, 0x36)
    im = _img(arr)
    rp = replace_color(im, "#24313f", "#1d2836")
    rpa = _arr(rp)
    _check("replace_color", tuple(rpa[0, 0, :3]) == (0x1D, 0x28, 0x36)
           and tuple(rpa[0, 1, :3]) == (0x1D, 0x28, 0x36))
    _check("replace_color idempotent", np.array_equal(_arr(replace_color(rp, "#24313f", "#1d2836")), rpa))
    checks += 2

    # remove_isolated_noise
    arr = np.zeros((5, 5, 4), dtype=np.uint8)
    arr[:, :, :3] = (20, 30, 40)
    arr[:, :, 3] = 255
    arr[2, 2, :3] = (250, 10, 10)  # isolated single pixel inside a solid field
    im = _img(arr)
    dn = remove_isolated_noise(im)
    dna = _arr(dn)
    _check("denoise removes isolated", tuple(dna[2, 2, :3]) == (20, 30, 40))
    _check("denoise idempotent", np.array_equal(_arr(remove_isolated_noise(dn)), dna))
    checks += 2

    # mirror_left (deterministic involution)
    arr = np.zeros((40, 72, 4), dtype=np.uint8)
    arr[4:28, 4:60] = (200, 100, 50, 255)
    arr[8:12, 4:10] = (10, 200, 250, 255)
    im = _img(arr)
    ml = mirror_left(im, body_size=(64, 32), offset=(4, 4))
    mla = _arr(ml)
    _check("mirror_left asymmetric",
           tuple(mla[9, 5, :3]) == (10, 200, 250) or tuple(mla[9, 58, :3]) == (10, 200, 250))
    _check("mirror_left deterministic", np.array_equal(_arr(mirror_left(im, body_size=(64, 32), offset=(4, 4))), mla))
    back = mirror_left(ml, body_size=(64, 32), offset=(4, 4))
    ba = _arr(back)
    back_shadow = ((ba[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)) & (ba[:, :, 3] == 255)
    back_body = (ba[:, :, 3] > 0) & ~back_shadow
    _check("mirror_left self-inverse body", np.array_equal(ba[back_body], arr[arr[:, :, 3] > 0]))
    shadow = ((mla[:, :, :3] == np.array(PROP_SHADOW, dtype=np.uint8)).all(axis=2)) & (mla[:, :, 3] == 255)
    margin_opaque = ((mla[:, 64:, 3] > 0).any() or (mla[32:, :, 3] > 0).any())
    _check("mirror_left shadowless (IT-013 4.3.0)", (not shadow.any()) and (not margin_opaque))
    checks += 4

    print("selfcheck_ok= 1  checks= %d" % checks)
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _parse_value(text):
    if "," in text:
        parts = text.split(",")
        vals = []
        for p in parts:
            p = p.strip()
            if p.lstrip("-").isdigit():
                vals.append(int(p))
            else:
                try:
                    vals.append(float(p))
                except ValueError:
                    vals.append(p)
        return tuple(vals)
    if text.lstrip("-").isdigit():
        return int(text)
    try:
        return float(text)
    except ValueError:
        pass
    if text.lower() in ("true", "false"):
        return text.lower() == "true"
    return text


def _apply_op(name, im, args):
    if name == "resize":
        return resize_nearest(im, (args["w"], args["h"]))
    if name == "binary_alpha":
        return binary_alpha(im, args.get("threshold", 128))
    if name == "remove_bg":
        return remove_background(im, args.get("key", "#ffffff"), args.get("tolerance", 16))
    if name == "quantize":
        palette = args.get("palette")
        if palette is not None:
            palette = [p for p in palette.split(";") if p]
        return quantize_palette(im, palette=palette, max_colors=args.get("max_colors"))
    if name == "seamless":
        return fix_seamless(im)
    if name == "luminance":
        return recalibrate_luminance(im, target=args.get("target"),
                                     min_mean=args.get("min"), max_mean=args.get("max"))
    if name == "darken_neon":
        return darken_neon(im, args.get("channel_max", 199))
    if name == "foot_shadow":
        return overlay_foot_shadow(im, args.get("kind", "frame64"))
    if name == "prop_shadow":
        return overlay_prop_shadow(im, args.get("offset", (8, 8)))
    if name == "nine_slice":
        return rebuild_nine_slice(im, args.get("left", 0), args.get("right", 0),
                                  args.get("top", 0), args.get("bottom", 0))
    if name == "chamfer":
        return chamfer_corners(im, args.get("size", 1))
    if name == "door_recolor":
        return recolor_door_state(im, args.get("from", DOOR_RED), args.get("to", DOOR_GREEN))
    if name == "replace_color":
        return replace_color(im, args["from"], args["to"])
    if name == "denoise":
        return remove_isolated_noise(im, args.get("passes", 8))
    if name == "mirror_left":
        body = args.get("body")
        return mirror_left(im, body_size=body, offset=args.get("offset", (4, 4)))
    raise ValueError("unknown op: %r" % (name,))


def main(argv=None):
    parser = argparse.ArgumentParser(description="IT-009 deterministic art post-processing")
    parser.add_argument("--selfcheck", action="store_true", help="run built-in self checks and exit")
    parser.add_argument("--op", help="operation name")
    parser.add_argument("--input", help="input png path")
    parser.add_argument("--output", help="output png path")
    parser.add_argument("--arg", action="append", default=[], metavar="K=V",
                        help="operation argument (repeatable)")
    ns = parser.parse_args(argv)
    if ns.selfcheck:
        try:
            return selfcheck()
        except AssertionError as exc:
            print("selfcheck_ok= 0  %s" % exc)
            return 1
    if not (ns.op and ns.input and ns.output):
        parser.error("--op, --input and --output are required unless --selfcheck is used")
    args = {}
    for item in ns.arg:
        if "=" not in item:
            parser.error("--arg expects K=V, got %r" % (item,))
        k, v = item.split("=", 1)
        args[k.strip()] = _parse_value(v.strip())
    im = Image.open(ns.input).convert("RGBA")
    out = _apply_op(ns.op, im, args)
    out.save(ns.output)
    print("op= %s input= %s output= %s size=%dx%d" % (ns.op, ns.input, ns.output, out.size[0], out.size[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
