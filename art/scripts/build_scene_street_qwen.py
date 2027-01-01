# -*- coding: utf-8 -*-
"""IT-009 S4-B1: assemble scene_street_01.png from the fixed-geometry base scene + Qwen textures.

The fixed geometry (wall bands, sidewalks, curbs, S-curve lane, crosswalk, stop lines, arrows,
traffic lights, lamps, cones, manholes, drain grates, door slot) is rendered by the existing
draw_scene_street.py at its original coordinates. Qwen-Image 2512 supplies the surface
textures (road / sidewalk / shopfront wall) which are mapped onto three-step palette shades
and applied ONLY to the flat base-fill pixels; every other pixel is byte-identical to the base
render. Hard assertions keep the fixed geometry and the two traffic-light bodies untouched.

Usage:
    python art/scripts/build_scene_street_qwen.py --selection .cache/evidence/IT-009/b1/scene_selection.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import draw_scene_street as base  # noqa: E402
import art_postprocess as ap  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "client" / "Art" / "Sprites" / "Scenes" / "scene_street_01.png"

# fixed collision rectangles (x, y, w, h) from art/ART.md 3.6.1 sec 4.3 / roguelike-core.md 4.11.1
LIGHT_RECTS = ((851, 171, 14, 45), (773, 441, 14, 44))
DOOR_SLOT = (928, 238, 32, 64)

# IT-010 group 2a: brighter / more saturated surface shades (road / sidewalk / wall, dark/base/light).
# IT-013 4.3.0: the IT-012 equal-width continuous neon bands are replaced by a real street-sign
# layout (horizontal shop signs / vertical signs / light boxes / window lights): distinct shapes
# with sparse rhythm and large dark blanks; painted only on flat surface-base pixels so fixed
# geometry stays byte-identical.
# IT-013 4.3.0: with the neon bands replaced by sparse signs the scene luminance fell below the
# >= 12.0 gate; the light surface shade of the sidewalk / wall palettes is lifted ~1.4x (same hue)
# to keep the gate. The road light shade and the dark / mid shades stay unchanged so car palette
# overlap (prop_overlap_ok == 12, >= 5 shared colours) and the 32 px grid ratio stay intact.
ROAD_PAL = ("#112136", "#16293f", "#1c3b50")
WALK_PAL = ("#16293f", "#1c354b", "#315f81")
WALL_PAL = ("#182b41", "#203850", "#3b708f")
NEON_ACCENT = "#4fd6de"
SCENE_NEON_PCT_RANGE = (0.8, 6.0)
SCENE_NEON_CLUSTER_COUNT_RANGE = (12, 80)
SCENE_NEON_CLUSTER_PX_RANGE = (4, 400)
SCENE_NEON_ISOLATED_MAX_PX = 2
NEON_CLUSTER_MIN_PX = 6
# L-1 (IT-015): NEON_CLUSTER_MIN_PX = 6 only drops 8-connected sign fragments smaller than 6 px
# before painting; the subsequent spur-trim loop (neon clusters of <= 2 px under 4-/8-connectivity)
# can then trim a kept cluster down to as few as 4 px and keep it. The art_checks assertion lower
# bound is SCENE_NEON_CLUSTER_PX_RANGE[0] = 4 (measured min_px = 4), which is consistent with the
# trim result; the kept threshold stays 6.
# IT-014 4.4.0: the 4 bar-shaped signs (horizontal shop signs / vertical blade sign / lit
# window strip) are removed and replaced by 4 grouped square shop-window lights
# ("成组方形橱窗灯"): each group is a 20x20 square made of 2x2 10x10 panes in two alternating
# cyan tones (#4fd6de top-left / bottom-right, #a7eaee top-right / bottom-left), aspect 1.0.
# They sit on the four-side wall bands (never covered by buildings y >= 44 or cars
# y in [208, 420]) and avoid the traffic-light collision rects and the door slot.
# (x, y, w, h) rectangles; deterministic street-sign layout, off the 32 px grid, tiny sign
# fragments (< NEON_CLUSTER_MIN_PX px) dropped before painting.
NEON_SIGNS = (
    # light box (灯箱) -- kept from IT-013 4.3.0
    (353, 60, 25, 16),
)
# the 4 removed bar-shaped signs (must be gone from the scene)
OLD_NEON_BAR_RECTS = (
    (40, 44, 56, 7), (673, 48, 48, 8), (225, 44, 10, 40), (481, 466, 36, 11),
)
NEON_WINDOW_PANES = ("#4fd6de", "#a7eaee")
NEON_WINDOW_SIZE = 20
NEON_WINDOW_PANE = 10
# (x, y) top-left of each 20x20 group: 2 on the top wall band + 2 on the bottom wall band.
# Top wall band y in [4, 28], bottom wall band y in [512, 536]; same-wall horizontal gap >= 24 px.
# IT-014 S5-FIX (Review F1): bottom two groups moved down 1 px (y=513) so they no longer cover
# the fixed bottom-wall inner stroke line at y=512; 513 + 20 = 533 <= 536 stays in the band.
NEON_WINDOW_GROUPS = (
    (68, 4), (616, 4),
    (224, 513), (584, 513),
)


def _lum_arr(rgb):
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def texture_field(raw_path, dark_rgb, base_rgb, light_rgb, lo_pct=20.0, hi_pct=80.0):
    """Turn a Qwen texture into a seamless base.W x base.H three-shade surface field (mirror-tiled)."""
    im = Image.open(raw_path).convert("RGB")
    lum = _lum_arr(np.array(im))
    # mirror-tile 2x2 -> seamless when repeated
    t = np.block([[lum, lum[:, ::-1]], [lum[::-1, :], lum[::-1, ::-1]]])
    th, tw = t.shape
    ys = np.arange(base.H) % th
    xs = np.arange(base.W) % tw
    field = t[np.ix_(ys, xs)]
    q_lo, q_hi = np.percentile(field, [lo_pct, hi_pct])
    out = np.empty((base.H, base.W, 3), dtype=np.uint8)
    out[:, :] = base_rgb
    out[field < q_lo] = dark_rgb
    out[field > q_hi] = light_rgb
    return out


def neon_window_pattern():
    """IT-014 4.4.0: 20x20 group of 2x2 10x10 panes in two alternating cyan tones (RGB array)."""
    c0 = np.array(base.rgb(NEON_WINDOW_PANES[0]), dtype=np.uint8)
    c1 = np.array(base.rgb(NEON_WINDOW_PANES[1]), dtype=np.uint8)
    out = np.empty((NEON_WINDOW_SIZE, NEON_WINDOW_SIZE, 3), dtype=np.uint8)
    for py in range(NEON_WINDOW_SIZE):
        for px in range(NEON_WINDOW_SIZE):
            block = (py // NEON_WINDOW_PANE) + (px // NEON_WINDOW_PANE)
            out[py, px] = c0 if block % 2 == 0 else c1
    return out


def neon_window_mask(h=base.H, w=base.W):
    mask = np.zeros((h, w), dtype=bool)
    for x, y in NEON_WINDOW_GROUPS:
        mask[y:y + NEON_WINDOW_SIZE, x:x + NEON_WINDOW_SIZE] = True
    return mask


def wall_band_base_colours():
    """IT-014 S5-FIX (Review F1): wall-band base colour set = draw_wall_tile materials/shades
    (draw_scene_street.py) + the inner 1 px highlight line (mix(wall_hi, #fff, 0.35));
    fixed accent stroke lines (mix(accent, wall, 0.35), e.g. y=512 / x=31) are NOT in the set,
    so a window group covering them still fails geometry_untouched."""
    p = base.PAL
    m = base.mix
    win_base = m(p['wall_dark'], p['wall_hi'], 0.34)
    return {
        base.rgb(p['wall']), base.rgb(p['wall_dark']), base.rgb(p['wall_hi']),
        base.rgb(p['metal']), base.rgb(p['metal_dark']), base.rgb(p['metal_hi']),
        base.rgb(p['win_warm']),
        m(p['wall'], p['wall_dark'], 0.55), m(p['wall'], p['wall_hi'], 0.32),
        m(p['wall_hi'], '#ffffff', 0.32), m(p['wall_hi'], '#ffffff', 0.38),
        m(p['wall_hi'], '#ffffff', 0.35),
        m(p['wall_dark'], '#000000', 0.2), m(p['wall_dark'], '#000000', 0.25),
        m(p['wall'], p['wall_hi'], 0.5), m(p['wall'], p['wall_dark'], 0.45),
        m(p['metal_hi'], p['wall'], 0.25), m(p['metal_hi'], p['wall'], 0.2),
        win_base, m(win_base, '#000000', 0.35), m(win_base, '#000000', 0.28),
        m(win_base, p['accent'], 0.28), m(win_base, p['accent'], 0.14),
        m(p['win_warm'], p['wall_dark'], 0.45), m(p['win_warm'], p['wall_dark'], 0.35),
        m(p['win_warm'], '#ffffff', 0.45),
    }


def in_wall_band(x, y, w, h):
    """IT-014 4.4.0: allowed wall-band placement rectangles."""
    return (
        (y >= 4 and y + h <= 28 and x >= 32 and x + w <= 928)
        or (y >= 512 and y + h <= 536 and x >= 32 and x + w <= 928)
        or (x >= 2 and x + w <= 30 and y >= 32 and y + h <= 512)
        or (x >= 930 and x + w <= 958 and y >= 32 and y + h <= 512)
    )


def _rects_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def build_scene(selection):
    base_img = base.render_scene().convert("RGBA")
    base_arr = np.array(base_img)

    floor_base = np.array(base.rgb(base.PAL['floor']), dtype=np.uint8)
    sidewalk_base = np.array(base.rgb(base.PAL['sidewalk']), dtype=np.uint8)
    wall_base = np.array(base.rgb(base.PAL['wall']), dtype=np.uint8)

    road_dark, road_mid, road_light = [np.array(base.rgb(c), dtype=np.uint8) for c in ROAD_PAL]
    walk_dark, walk_mid, walk_light = [np.array(base.rgb(c), dtype=np.uint8) for c in WALK_PAL]
    wall_dark, wall_mid, wall_light = [np.array(base.rgb(c), dtype=np.uint8) for c in WALL_PAL]

    road = texture_field(selection["road"], tuple(road_dark), tuple(road_mid), tuple(road_light))
    walk = texture_field(selection["sidewalk"], tuple(walk_dark), tuple(walk_mid), tuple(walk_light))
    wall = texture_field(selection["wall"], tuple(wall_dark), tuple(wall_mid), tuple(wall_light))

    out = base_arr.copy()
    rgb = out[:, :, :3]
    ys, xs = np.mgrid[0:base_arr.shape[0], 0:base_arr.shape[1]]

    is_floor = (rgb == floor_base).all(axis=2) & (xs >= 32) & (xs <= 927) & (ys >= 32) & (ys <= 511)
    is_walk = (rgb == sidewalk_base).all(axis=2) & (
        ((ys >= 36) & (ys <= 195)) | ((ys >= 460) & (ys <= 507))) & (xs >= 32) & (xs <= 927)
    is_wall = (rgb == wall_base).all(axis=2) & (
        (xs <= 31) | (xs >= 928) | (ys <= 31) | (ys >= 512))

    out[is_floor, :3] = road[is_floor]
    out[is_walk, :3] = walk[is_walk]
    out[is_wall, :3] = wall[is_wall]

    # IT-013 4.3.0: street-sign neon (shop signs / vertical sign / light box / window lights).
    # Only flat surface-base pixels are painted; tiny fragments are dropped so no isolated neon
    # cluster (<= 2 px) can be introduced.
    surface = is_floor | is_walk | is_wall
    paint = np.zeros(base_arr.shape[:2], dtype=bool)
    for x, y, w, h in NEON_SIGNS:
        paint[y:y + h, x:x + w] = True
    paint &= surface
    paint = _drop_small_clusters(paint, NEON_CLUSTER_MIN_PX)
    # guards against 2 px spurs left where a band touches a non-surface pixel: drop any painted
    # pixel that ends up in a neon cluster of <= 2 px under 4- or 8-neighbour connectivity
    base_neon = _neon_mask(base_arr)
    while True:
        neon_now = base_neon | paint
        bad = (_small_cluster_px(neon_now, 2, True)
               | _small_cluster_px(neon_now, 2, False)) & paint
        if not bad.any():
            break
        paint &= ~bad
    out[paint, 0:3] = np.array(base.rgb(NEON_ACCENT), dtype=np.uint8)
    # IT-014 4.4.0: 4 grouped square shop-window lights on the wall bands.
    pattern = neon_window_pattern()
    for x, y in NEON_WINDOW_GROUPS:
        out[y:y + NEON_WINDOW_SIZE, x:x + NEON_WINDOW_SIZE, 0:3] = pattern
    return base_arr, out


def _neon_mask(arr):
    return arr[:, :, :3].max(axis=2) >= 200


def _drop_small_clusters(mask, min_px):
    """Drop 8-connected components smaller than min_px (returns a new boolean mask)."""
    kept = mask.copy()
    h, w = mask.shape
    seen = np.zeros_like(mask)
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        comp = [(sy, sx)]
        seen[sy, sx] = True
        head = 0
        while head < len(comp):
            cy, cx = comp[head]
            head += 1
            for dy in (-1, 0, 1):
                ny = cy + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = cx + dx
                    if nx < 0 or nx >= w or seen[ny, nx] or not mask[ny, nx]:
                        continue
                    seen[ny, nx] = True
                    comp.append((ny, nx))
        if len(comp) < min_px:
            for cy, cx in comp:
                kept[cy, cx] = False
    return kept


def _small_cluster_px(mask, max_px, diag):
    """Boolean mask of pixels sitting in connected components of size <= max_px."""
    out = np.zeros_like(mask)
    h, w = mask.shape
    seen = np.zeros_like(mask)
    offsets = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    if not diag:
        offsets = [(-1, 0), (0, -1), (0, 1), (1, 0)]
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        comp = [(sy, sx)]
        seen[sy, sx] = True
        head = 0
        while head < len(comp):
            cy, cx = comp[head]
            head += 1
            for dy, dx in offsets:
                ny, nx = cy + dy, cx + dx
                if ny < 0 or ny >= h or nx < 0 or nx >= w:
                    continue
                if seen[ny, nx] or not mask[ny, nx]:
                    continue
                seen[ny, nx] = True
                comp.append((ny, nx))
        if len(comp) <= max_px:
            for cy, cx in comp:
                out[cy, cx] = True
    return out


def neon_cluster_stats(arr):
    """Return (neon_pct, isolated_le2px, cluster_count, min_cluster_px, max_cluster_px).

    8-neighbour connectivity on the neon definition max(R,G,B) >= 200.
    """
    neon = _neon_mask(arr)
    pct = 100.0 * float(neon.sum()) / float(neon.size)
    h, w = neon.shape
    seen = np.zeros_like(neon)
    ys, xs = np.nonzero(neon)
    clusters = 0
    isolated = 0
    sizes = []
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        size = 1
        seen[sy, sx] = True
        stack = [(sy, sx)]
        while stack:
            cy, cx = stack.pop()
            for dy in (-1, 0, 1):
                ny = cy + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = cx + dx
                    if nx < 0 or nx >= w or seen[ny, nx] or not neon[ny, nx]:
                        continue
                    seen[ny, nx] = True
                    size += 1
                    stack.append((ny, nx))
        clusters += 1
        sizes.append(size)
        if size <= SCENE_NEON_ISOLATED_MAX_PX:
            isolated += 1
    return pct, isolated, clusters, (min(sizes) if sizes else 0), (max(sizes) if sizes else 0)


def verify(base_arr, out_arr):
    ok = True
    win_mask = neon_window_mask(*base_arr.shape[:2])
    changed = (base_arr != out_arr).any(axis=2)
    wall_cols = np.array(sorted(wall_band_base_colours()), dtype=np.uint8)
    old_in_wall_cols = (base_arr[:, :, :3][:, :, None, :] == wall_cols[None, None, :, :]).all(axis=3).any(axis=2)
    window_allowed = win_mask & old_in_wall_cols
    allowed = (
        (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['floor']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['sidewalk']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['wall']), dtype=np.uint8)).all(axis=2)
        | window_allowed
    )
    geometry_untouched = bool(not (changed & ~allowed).any())
    print("geometry_untouched= %d changed_px= %d window_rect_oldbase_px=%d"
          % (int(geometry_untouched), int(changed.sum()), int((changed & win_mask).sum() - (changed & window_allowed).sum())))
    ok = ok and geometry_untouched
    print("fixed_geometry_ok= %d" % int(geometry_untouched))

    # traffic-light collision rectangles: the visible light body (all non-surface-base pixels,
    # i.e. every lamp/housing/pole/shadow pixel) must be byte-identical to the base render
    surface_base = (
        (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['floor']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['sidewalk']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['wall']), dtype=np.uint8)).all(axis=2)
    )
    for i, (x, y, w, h) in enumerate(LIGHT_RECTS):
        body = ~surface_base[y:y + h, x:x + w]
        same = bool(np.array_equal(out_arr[y:y + h, x:x + w][body], base_arr[y:y + h, x:x + w][body]))
        print("light_body_%d_same= %d body_px=%d rect=(%d,%d,%d,%d)"
              % (i, int(same), int(body.sum()), x, y, w, h))
        ok = ok and same

    # door slot stays plain wall band, no door status colours
    x, y, w, h = DOOR_SLOT
    slot = out_arr[y:y + h, x:x + w, :3].reshape(-1, 3)
    bad = 0
    for hx in ('#ff3b5c', '#39ff88'):
        bad += int((slot == np.array(base.rgb(hx), dtype=np.uint8)).all(axis=1).sum())
    print("door_slot_status_px= %d" % bad)
    ok = ok and bad == 0

    alpha_ok = bool(out_arr.shape == (base_arr.shape[0], base_arr.shape[1], 4)
                    and (out_arr[:, :, 3] == 255).all())
    print("scene_alpha_ok= %d" % int(alpha_ok))
    ok = ok and alpha_ok

    present = {c for _, c in Image.fromarray(out_arr[:, :, :3], "RGB").getcolors(maxcolors=1 << 20)}
    residue = 0
    for hx in base.BUILDING_ONLY_COLOURS + base.CAR_ONLY_COLOURS:
        if base.rgb(hx) in present:
            print("residue_colour= %s" % hx)
            residue += 1
    print("residue_colours= %d" % residue)
    ok = ok and residue == 0

    neon_pct, isolated, clusters, min_px, max_px = neon_cluster_stats(out_arr)
    pct_ok = SCENE_NEON_PCT_RANGE[0] <= neon_pct <= SCENE_NEON_PCT_RANGE[1]
    count_ok = SCENE_NEON_CLUSTER_COUNT_RANGE[0] <= clusters <= SCENE_NEON_CLUSTER_COUNT_RANGE[1]
    size_ok = (clusters > 0
               and min_px >= SCENE_NEON_CLUSTER_PX_RANGE[0]
               and max_px <= SCENE_NEON_CLUSTER_PX_RANGE[1])
    isolated_ok = isolated == 0
    print("scene_neon_pct= %.2f(in [%.1f, %.1f]) neon_clusters=%d(in [%d, %d])"
          % (neon_pct, SCENE_NEON_PCT_RANGE[0], SCENE_NEON_PCT_RANGE[1],
             clusters, SCENE_NEON_CLUSTER_COUNT_RANGE[0], SCENE_NEON_CLUSTER_COUNT_RANGE[1]))
    print("cluster_px_min=%d cluster_px_max=%d(in [%d, %d]) isolated_le%dpx=%d(==0)"
          % (min_px, max_px, SCENE_NEON_CLUSTER_PX_RANGE[0], SCENE_NEON_CLUSTER_PX_RANGE[1],
             SCENE_NEON_ISOLATED_MAX_PX, isolated))
    ok = ok and pct_ok and count_ok and size_ok and isolated_ok

    # IT-014 4.4.0: the 4 bar-shaped signs are gone, light box stays, 4 grouped window lights
    # exist exactly (20x20, 2x2 panes alternating #4fd6de / #a7eaee) inside the wall bands.
    base_neon = _neon_mask(base_arr)
    out_neon = _neon_mask(out_arr)
    pattern = neon_window_pattern()
    bars_absent = 0
    for x, y, w, h in OLD_NEON_BAR_RECTS:
        bars_absent += int(not out_neon[y:y + h, x:x + w].any())
    print("old_neon_bars_absent= %d/4" % bars_absent)
    lx, ly, lw, lh = NEON_SIGNS[0]
    light_box_ok = bool(
        (out_arr[ly:ly + lh, lx:lx + lw, 0:3]
         == np.array(base.rgb(NEON_ACCENT), dtype=np.uint8)).all())
    print("light_box_present= %d" % int(light_box_ok))
    windows_ok = 0
    for i, (x, y) in enumerate(NEON_WINDOW_GROUPS):
        inside = out_arr[y:y + NEON_WINDOW_SIZE, x:x + NEON_WINDOW_SIZE, 0:3]
        shape_ok = bool(np.array_equal(inside, pattern))
        band_ok = in_wall_band(x, y, NEON_WINDOW_SIZE, NEON_WINDOW_SIZE)
        clear_fixed = all(
            not _rects_overlap((x, y, NEON_WINDOW_SIZE, NEON_WINDOW_SIZE), r)
            for r in list(LIGHT_RECTS) + [DOOR_SLOT])
        ring = np.zeros_like(base_neon)
        ring[max(0, y - 1):y + NEON_WINDOW_SIZE + 1, max(0, x - 1):x + NEON_WINDOW_SIZE + 1] = True
        ring[y:y + NEON_WINDOW_SIZE, x:x + NEON_WINDOW_SIZE] = False
        no_old_neon = not (base_neon & (ring | win_mask)).any()
        good = bool(shape_ok and band_ok and clear_fixed and no_old_neon)
        windows_ok += int(good)
        print("neon_window_%d rect=(%d,%d,%d,%d) shape=%d band=%d clear_fixed=%d "
              "no_old_neon=%d -> %s"
              % (i, x, y, NEON_WINDOW_SIZE, NEON_WINDOW_SIZE, int(shape_ok), int(band_ok),
                 int(clear_fixed), int(no_old_neon), "OK" if good else "FAIL"))
    print("neon_windows_ok= %d/%d" % (windows_ok, len(NEON_WINDOW_GROUPS)))
    layout_ok = bool(bars_absent == len(OLD_NEON_BAR_RECTS) and light_box_ok
                     and windows_ok == len(NEON_WINDOW_GROUPS))
    print("scene_neon_layout_ok= %d" % int(layout_ok))
    ok = ok and layout_ok
    return ok


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--selection", help="JSON {road, sidewalk, wall} raw texture paths")
    ap_.add_argument("--out", default=str(OUT_PATH))
    args = ap_.parse_args()
    sel = json.loads(Path(args.selection).read_text(encoding="utf-8"))
    base_arr, out = build_scene(sel)
    ok = verify(base_arr, out)
    if not ok:
        return 1
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out, "RGBA").save(out_path, format="PNG", optimize=False)
    print("scene_written= 1 out=%s" % out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
