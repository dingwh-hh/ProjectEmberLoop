# -*- coding: utf-8 -*-
"""IT-009 S4-A: read-only art checks for rules that had no automated gate yet.

Covers (art/ART.md 3.7.0 §2.3 / §2.5 / §2.6 / §3.1 / §4.3; docs/design/roguelike-assets.md §8 / §9):
  1. UI corner chamfer: 9 frame-type UI assets have exactly 1 transparent pixel at each
     corner (4 transparent pixels total, orthogonal neighbours opaque); 3 fill bars are
     fully opaque; no asset mixes transparent and opaque corners -> corner_ok= 12.
  2. Door semantic colours: closed has #ff3b5c (no #39ff88), open has #39ff88 (no #ff3b5c);
     both states share size 32x64, identical alpha mask, identical outer frame ring
     (outside the leftmost 3 px status strip) and >= 80% identical pixels -> door_semantic_ok= 4.
  3. Foot shadow / pivot: 64x64 frames (player 48 + enemies 216 + merchant 4) use outer
     #161d2b / inner #10151d inside (20,48)-(43,54); Boss 128x128 frames (144) use
     (40,96)-(87,110); shadow bbox centre == pivot (32,52) / (64,104) within 1 px.
     Outputs shadow_ok= (anim + merchant), pivot_ok= (frames whose shadow centre matches pivot).
  4. Scene alpha: Scenes/scene_street_01.png 960x540 RGBA alpha all 255 -> scene_alpha_ok= 1.
  5. Street props (18): body anchored at canvas top-left (body pixels inside the
     (w-8)x(h-8) body region, bbox within 8 px of the top-left origin), shadow colour
     #10151d present and projected to bottom-right (shadow centroid right of and below
     body centroid, shadow bbox extends past body bbox on right and bottom)
     -> prop_anchor_ok= 18, shadow_dir_ok= 18.

Run from the repo root (or anywhere; paths anchor at the repo root):
    python art/scripts/art_checks.py     -> exit 0 = all pass, exit 1 = failures

Read-only: never writes any file.
"""
import glob
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"

# --- UI ---------------------------------------------------------------------
UI_DIR = SPRITES / "UI"
UI_FRAMES = (
    "ui_hud_bar_frame",
    "ui_hud_boss_bar_frame",
    "ui_choice_card",
    "ui_choice_badge",
    "ui_shop_panel",
    "ui_shop_row",
    "ui_end_panel",
    "ui_end_banner_victory",
    "ui_end_banner_defeat",
)
UI_FILLS = (
    "ui_hud_bar_fill_hp",
    "ui_hud_bar_fill_xp",
    "ui_hud_boss_bar_fill",
)

# --- doors ------------------------------------------------------------------
DOOR_DIR = SPRITES / "Doors"
DOOR_THEMES = ("street", "subway")
DOOR_RED = np.array([0xFF, 0x3B, 0x5C], dtype=np.uint8)
DOOR_GREEN = np.array([0x39, 0xFF, 0x88], dtype=np.uint8)
DOOR_IDENTICAL_MIN = 0.80

# --- foot shadow ------------------------------------------------------------
SHADOW_OUTER = np.array([0x16, 0x1D, 0x2B], dtype=np.uint8)
SHADOW_INNER = np.array([0x10, 0x15, 0x1D], dtype=np.uint8)
SHADOW_SPECS = {
    "64": {"size": (64, 64), "pivot": (32, 52), "range": (20, 48, 43, 54)},
    "boss": {"size": (128, 128), "pivot": (64, 104), "range": (40, 96, 87, 110)},
}
PIVOT_TOL = 1.0

# --- scene / props ----------------------------------------------------------
SCENE_FILE = SPRITES / "Scenes" / "scene_street_01.png"
PROP_DIR = SPRITES / "Props"
PROP_SHADOW = np.array([0x10, 0x15, 0x1D], dtype=np.uint8)
PROP_SIZES = {
    "prop_street_building_01.png": (72, 72),
    "prop_street_building_02.png": (72, 104),
    "prop_street_building_03.png": (104, 72),
    "prop_street_building_04.png": (72, 72),
    "prop_street_building_05.png": (72, 72),
    "prop_street_building_06.png": (104, 104),
}
for _i in range(1, 7):
    PROP_SIZES["prop_street_car_%02d.png" % _i] = (72, 40)
    PROP_SIZES["prop_street_car_%02d_left.png" % _i] = (72, 40)
PROP_MARGIN = 8


def load_rgba(path):
    im = Image.open(path)
    return np.array(im.convert("RGBA")), im.mode


# --- UI checks --------------------------------------------------------------
def check_ui_corner(name, is_fill):
    path = UI_DIR / (name + ".png")
    if not path.exists():
        return False, "MISSING"
    arr, mode = load_rgba(path)
    h, w = arr.shape[:2]
    alpha = arr[:, :, 3]
    transparent = int((alpha == 0).sum())
    if is_fill:
        ok = transparent == 0 and bool((alpha == 255).all())
        return ok, "fill transparent=%d" % transparent
    corners = (int(alpha[0, 0]), int(alpha[0, w - 1]), int(alpha[h - 1, 0]), int(alpha[h - 1, w - 1]))
    neighbours = (
        int(alpha[0, 1]), int(alpha[1, 0]),
        int(alpha[0, w - 2]), int(alpha[1, w - 1]),
        int(alpha[h - 1, 1]), int(alpha[h - 2, 0]),
        int(alpha[h - 1, w - 2]), int(alpha[h - 2, w - 1]),
    )
    ok = (all(c == 0 for c in corners)
          and all(n == 255 for n in neighbours)
          and transparent == 4)
    return ok, "transparent=%d corners=%s" % (transparent, list(corners))


# --- door checks ------------------------------------------------------------
def check_doors():
    passed = 0
    for theme in DOOR_THEMES:
        cpath = DOOR_DIR / ("door_%s_closed.png" % theme)
        opath = DOOR_DIR / ("door_%s_open.png" % theme)
        if not (cpath.exists() and opath.exists()):
            print("door   %-8s MISSING closed=%d open=%d -> FAIL"
                  % (theme, int(cpath.exists()), int(opath.exists())))
            continue
        closed, cmode = load_rgba(cpath)
        opened, omode = load_rgba(opath)
        if closed.shape != (64, 32, 4) or opened.shape != (64, 32, 4):
            print("door   %-8s shape closed=%s open=%s -> FAIL" % (theme, closed.shape, opened.shape))
            continue
        c_rgb, o_rgb = closed[:, :, :3], opened[:, :, :3]
        c_has_red = bool(((c_rgb == DOOR_RED).all(axis=2) & (closed[:, :, 3] == 255)).any())
        c_has_green = bool(((c_rgb == DOOR_GREEN).all(axis=2) & (closed[:, :, 3] == 255)).any())
        o_has_red = bool(((o_rgb == DOOR_RED).all(axis=2) & (opened[:, :, 3] == 255)).any())
        o_has_green = bool(((o_rgb == DOOR_GREEN).all(axis=2) & (opened[:, :, 3] == 255)).any())
        semantic_ok = c_has_red and not c_has_green and o_has_green and not o_has_red
        alpha_same = bool(np.array_equal(closed[:, :, 3], opened[:, :, 3]))
        h, w = closed.shape[:2]
        ring = np.zeros((h, w), dtype=bool)
        ring[0, :] = ring[-1, :] = True
        ring[:, 0] = ring[:, -1] = True
        ring[:, :3] = False  # status light strip sits on the left edge
        diff = (closed != opened).any(axis=2)
        ring_same = bool(not (diff & ring).any())
        same_ratio = float((~diff).sum()) / float(h * w)
        frame_ok = alpha_same and ring_same and same_ratio >= DOOR_IDENTICAL_MIN
        ok = bool(semantic_ok and frame_ok)
        if ok:
            passed += 2  # both files of the theme pair
        print("door   %-8s closed_red=%d open_green=%d alpha_same=%d ring_same=%d same=%.1f%% -> %s"
              % (theme, int(c_has_red and not c_has_green), int(o_has_green and not o_has_red),
                 int(alpha_same), int(ring_same), same_ratio * 100.0, "OK" if ok else "FAIL"))
    return passed


# --- foot shadow / pivot ----------------------------------------------------
def shadow_verdict(path, spec):
    if not path.exists():
        return False, False, "MISSING"
    arr, mode = load_rgba(path)
    if mode != "RGBA" or arr.shape[:2] != spec["size"]:
        return False, False, "shape=%s mode=%s" % (arr.shape[:2], mode)
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    opaque = alpha == 255
    outer = ((rgb == SHADOW_OUTER).all(axis=2)) & opaque
    inner = ((rgb == SHADOW_INNER).all(axis=2)) & opaque
    shadow = outer | inner
    ys, xs = np.where(shadow)
    if len(xs) == 0:
        return False, False, "no_shadow_colors"
    x0, y0, x1, y1 = spec["range"]
    px, py = spec["pivot"]
    cx = (int(xs.min()) + int(xs.max()) + 1) / 2.0
    cy = (int(ys.min()) + int(ys.max()) + 1) / 2.0
    pivot_ok = bool(abs(cx - px) <= PIVOT_TOL and abs(cy - py) <= PIVOT_TOL)
    within = bool(xs.min() >= x0 and xs.max() <= x1 and ys.min() >= y0 and ys.max() <= y1)
    bbox_ok = bool(
        int(xs.min()) == x0 and int(xs.max()) == x1 and int(ys.max()) == y1
        and int(ys.min()) in (y0, y0 + 1)
    )
    colors_ok = bool(outer.any() and inner.any())
    ok = bool(within and bbox_ok and colors_ok and pivot_ok)
    detail = "bbox=(%d,%d)-(%d,%d) outer=%d inner=%d center=(%.1f,%.1f)" % (
        int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
        int(outer.sum()), int(inner.sum()), cx, cy)
    return ok, pivot_ok, detail


def check_shadows():
    groups = [
        ("player", sorted(glob.glob(str(SPRITES / "Player" / "*.png"))), SHADOW_SPECS["64"]),
        ("enemies", sorted(glob.glob(str(SPRITES / "Enemies" / "*.png"))), SHADOW_SPECS["64"]),
        ("boss", sorted(glob.glob(str(SPRITES / "Boss" / "*.png"))), SHADOW_SPECS["boss"]),
        ("merchant", [SPRITES / ("merchant_idle_%02d.png" % i) for i in range(1, 5)], SHADOW_SPECS["64"]),
    ]
    anim_ok = 0
    anim_total = 0
    merchant_ok = 0
    pivot_ok = 0
    for label, files, spec in groups:
        group_ok = 0
        first_bad = None
        for f in files:
            p = Path(f)
            ok, pv, detail = shadow_verdict(p, spec)
            if ok:
                group_ok += 1
            elif first_bad is None:
                first_bad = "%s %s" % (p.name, detail)
            if pv:
                pivot_ok += 1
        if label == "merchant":
            merchant_ok += group_ok
        else:
            anim_ok += group_ok
            anim_total += len(files)
        print("shadow %-8s ok=%d/%d%s" % (label, group_ok, len(files),
                                          "" if first_bad is None else "  first_bad=" + first_bad))
    return anim_ok, anim_total, merchant_ok, pivot_ok


# --- scene ------------------------------------------------------------------
def check_scene():
    if not SCENE_FILE.exists():
        return False, "MISSING"
    arr, mode = load_rgba(SCENE_FILE)
    ok = bool(mode == "RGBA" and arr.shape == (540, 960, 4) and (arr[:, :, 3] == 255).all())
    return ok, "shape=%s mode=%s alpha_min=%d" % (arr.shape[:2], mode, int(arr[:, :, 3].min()))


# --- props ------------------------------------------------------------------
def check_props():
    anchor_ok = 0
    dir_ok = 0
    for name in sorted(PROP_SIZES):
        w_exp, h_exp = PROP_SIZES[name]
        path = PROP_DIR / name
        if not path.exists():
            print("prop   %-30s MISSING" % name)
            continue
        arr, mode = load_rgba(path)
        h, w = arr.shape[:2]
        if mode != "RGBA" or (w, h) != (w_exp, h_exp):
            print("prop   %-30s shape=%dx%d expect=%dx%d -> FAIL" % (name, w, h, w_exp, h_exp))
            continue
        rgb = arr[:, :, :3]
        alpha = arr[:, :, 3]
        opaque = alpha > 0
        shadow = opaque & (rgb == PROP_SHADOW).all(axis=2)
        body = opaque & ~shadow
        by, bx = np.where(body)
        sy, sx = np.where(shadow)
        if len(bx) == 0:
            print("prop   %-30s no body -> FAIL" % name)
            continue
        bw, bh = w_exp - PROP_MARGIN, h_exp - PROP_MARGIN
        anchor = bool(
            bx.min() >= 0 and bx.max() < bw and by.min() >= 0 and by.max() < bh
            and bx.min() < PROP_MARGIN and by.min() < PROP_MARGIN
        )
        if anchor:
            anchor_ok += 1
        if len(sx) == 0:
            direction = False
            detail = "no shadow"
        else:
            direction = bool(
                sx.mean() > bx.mean() and sy.mean() > by.mean()
                and sx.max() > bx.max() and sy.max() > by.max()
            )
            detail = "body_bbox=(%d,%d)-(%d,%d) sh_bbox=(%d,%d)-(%d,%d) sh_c=(%.1f,%.1f) body_c=(%.1f,%.1f)" % (
                int(bx.min()), int(by.min()), int(bx.max()), int(by.max()),
                int(sx.min()), int(sy.min()), int(sx.max()), int(sy.max()),
                float(sx.mean()), float(sy.mean()), float(bx.mean()), float(by.mean()))
        if direction:
            dir_ok += 1
        print("prop   %-30s anchor=%d dir=%d  %s" % (name, int(anchor), int(direction), detail))
    return anchor_ok, dir_ok


def main():
    print("art/scripts/art_checks.py - IT-009 S4-A extra art gates (ART.md 3.7.0)")
    print("-- UI corner chamfer (9 frames: 4 corners transparent 1 px each, total 4 transparent; 3 fills: all opaque) --")
    corner_ok = 0
    for name in UI_FRAMES:
        ok, detail = check_ui_corner(name, is_fill=False)
        corner_ok += int(ok)
        print("ui     %-26s %s -> %s" % (name, detail, "OK" if ok else "FAIL"))
    for name in UI_FILLS:
        ok, detail = check_ui_corner(name, is_fill=True)
        corner_ok += int(ok)
        print("ui     %-26s %s -> %s" % (name, detail, "OK" if ok else "FAIL"))
    print("corner_ok= %d" % corner_ok)

    print("-- door semantic colours & shared frame (closed #ff3b5c / open #39ff88, 32x64, same alpha + frame ring) --")
    door_ok = check_doors()
    print("door_semantic_ok= %d" % door_ok)

    print("-- foot shadow & pivot (64 frames (20,48)-(43,54) pivot (32,52); Boss (40,96)-(87,110) pivot (64,104)) --")
    anim_ok, anim_total, merchant_ok, pivot_ok = check_shadows()
    print("shadow_anim_ok= %d" % anim_ok)
    print("merchant_shadow_ok= %d" % merchant_ok)
    print("shadow_ok= %d" % (anim_ok + merchant_ok))
    print("pivot_ok= %d" % pivot_ok)

    print("-- street scene alpha (960x540 RGBA alpha all 255) --")
    scene_ok, scene_detail = check_scene()
    print("scene   scene_street_01.png %s -> %s" % (scene_detail, "OK" if scene_ok else "FAIL"))
    print("scene_alpha_ok= %d" % int(scene_ok))

    print("-- street props (body top-left, right/bottom 8 px canvas extension, shadow #10151d bottom-right) --")
    anchor_ok, dir_ok = check_props()
    print("prop_anchor_ok= %d" % anchor_ok)
    print("shadow_dir_ok= %d" % dir_ok)

    all_ok = bool(
        corner_ok == 12 and door_ok == 4
        and anim_ok == anim_total and merchant_ok == 4 and pivot_ok == anim_total + 4
        and scene_ok and anchor_ok == 18 and dir_ok == 18
    )
    print("all_ok= %d" % int(all_ok))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
