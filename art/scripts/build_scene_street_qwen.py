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

# IT-010 group 2a: brighter / more saturated surface shades (road / sidewalk / wall, dark/base/light)
# + neon accent share on the brightest surface shade. The three-shade texture field is applied
# only to flat surface-base pixels; the neon promotion matches light_mask (pixels whose colour
# equals the texture_field bright shade: road_light / walk_light / wall_light), so all other
# pixels (fixed geometry, lights, cars) stay byte-identical to the base render.
ROAD_PAL = ("#112136", "#16293f", "#1c3b50")
WALK_PAL = ("#16293f", "#1c354b", "#23445c")
WALL_PAL = ("#182b41", "#203850", "#2a5066")
NEON_ACCENT = "#4fd6de"
NEON_ACCENT_PCT = 2.6


def _lum_arr(rgb):
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def texture_field(raw_path, dark_rgb, base_rgb, light_rgb, lo_pct=20.0, hi_pct=80.0):
    """Turn a Qwen texture into a seamless 960x540 three-shade surface field (mirror-tiled)."""
    im = Image.open(raw_path).convert("RGB")
    lum = _lum_arr(np.array(im))
    # mirror-tile 2x2 -> seamless when repeated
    t = np.block([[lum, lum[:, ::-1]], [lum[::-1, :], lum[::-1, ::-1]]])
    h, w = t.shape
    ys = np.arange(540) % h
    xs = np.arange(960) % w
    field = t[np.ix_(ys, xs)]
    q_lo, q_hi = np.percentile(field, [lo_pct, hi_pct])
    out = np.empty((540, 960, 3), dtype=np.uint8)
    out[:, :] = base_rgb
    out[field < q_lo] = dark_rgb
    out[field > q_hi] = light_rgb
    return out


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
    ys, xs = np.mgrid[0:540, 0:960]

    is_floor = (rgb == floor_base).all(axis=2) & (xs >= 32) & (xs <= 927) & (ys >= 32) & (ys <= 511)
    is_walk = (rgb == sidewalk_base).all(axis=2) & (
        ((ys >= 36) & (ys <= 195)) | ((ys >= 460) & (ys <= 507))) & (xs >= 32) & (xs <= 927)
    is_wall = (rgb == wall_base).all(axis=2) & (
        (xs <= 31) | (xs >= 928) | (ys <= 31) | (ys >= 512))

    out[is_floor, :3] = road[is_floor]
    out[is_walk, :3] = walk[is_walk]
    out[is_wall, :3] = wall[is_wall]

    # IT-010 group 2a: promote a deterministic subset of the brightest surface-shade pixels to the
    # neon accent (max channel >= 200) so the neon share reaches the >= 2.0% threshold.
    surface = is_floor | is_walk | is_wall
    light_mask = surface & (
        (out[:, :, :3] == road_light).all(axis=2)
        | (out[:, :, :3] == walk_light).all(axis=2)
        | (out[:, :, :3] == wall_light).all(axis=2))
    idx = np.flatnonzero(light_mask.ravel())
    need = int(round(NEON_ACCENT_PCT / 100.0 * int(surface.sum())))
    if idx.size > 0 and need > 0:
        step = max(1, idx.size // need)
        pick = idx[::step][:need]
        flat = out.reshape(-1, 4)
        flat[pick, 0:3] = np.array(base.rgb(NEON_ACCENT), dtype=np.uint8)
    return base_arr, out


def verify(base_arr, out_arr):
    ok = True
    changed = (base_arr != out_arr).any(axis=2)
    allowed = (
        (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['floor']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['sidewalk']), dtype=np.uint8)).all(axis=2)
        | (base_arr[:, :, :3] == np.array(base.rgb(base.PAL['wall']), dtype=np.uint8)).all(axis=2)
    )
    geometry_untouched = bool(not (changed & ~allowed).any())
    print("geometry_untouched= %d changed_px= %d" % (int(geometry_untouched), int(changed.sum())))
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

    alpha_ok = bool(out_arr.shape == (540, 960, 4) and (out_arr[:, :, 3] == 255).all())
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
