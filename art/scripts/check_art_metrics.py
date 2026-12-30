# -*- coding: utf-8 -*-
"""IT-003 S4-A / S6 rework A: read-only scene tile brightness acceptance check (art/ART.md 3.2.0 §4.3).

Run from the repo root:
    python art/scripts/check_art_metrics.py     -> exit 0 = all targets met, exit 1 = failed

Metric (art/ART.md §4.3, fixed): mean of WCAG relative luminance x255 over opaque pixels,
    L = 255 * (0.2126*R_lin + 0.7152*G_lin + 0.0722*B_lin), sRGB linearised (IEC 61966-2-1).
Neon pixel = opaque pixel with max(R, G, B) >= 200.

Targets (art/ART.md 3.2.0 §4.3; street 5 tiles re-emitted in IT-003 S6 rework A):
  floor : 32x32 RGBA, binary alpha, 100% opaque, colors 8-24, seamless wrap (col 31 == col 0,
          row 31 == row 0), darkest layer (mean < every wall mean), neon <= 20%;
  wall  : 32x32 RGBA, binary alpha, 100% opaque, colors 8-24, seamless wrap,
          mean >= 24.0 AND > every floor mean AND < 25.1 (lowest actor mean, keeps 地面最暗 < 墙体 < 角色);
  decor : 32x32 RGBA, binary alpha, non-empty, colors 8-24, mean <= 18 AND <= same-theme wall mean,
          neon <= 20%.
No per-file old alpha counts / old neon counts are hardcoded; every value is measured here.

Judgement lines: floor_ok, wall_ok, decor_ok, neon_ok, brightness_ok (1 = pass, 0 = fail).
Read-only: never writes any file.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TILE_DIR = ROOT / "client" / "Art" / "Sprites" / "Tiles"

WALL_MEAN_MIN = 24.0
WALL_MEAN_MAX = 25.1       # lowest actor mean in art/ART.md §4.3 target table (enemy_c 25.1)
DECOR_MEAN_MAX = 18.0
NEON_PCT_MAX = 20.0
NEON_CHANNEL = 200
MIN_COLORS = 8
MAX_COLORS = 24

FLOOR_TILES = (
    "tile_street_floor_01.png",
    "tile_street_floor_02.png",
    "tile_subway_floor_01.png",
    "tile_subway_floor_02.png",
)

WALLS = {
    "street": "tile_street_wall_01.png",
    "subway": "tile_subway_wall_01.png",
}

DECORS = {
    "tile_street_decor_01.png": "street",
    "tile_street_decor_02.png": "street",
    "tile_subway_decor_01.png": "subway",
    "tile_subway_decor_02.png": "subway",
}


def load_tile(name):
    path = TILE_DIR / name
    if not path.exists():
        return None, None
    im = Image.open(path)
    return np.array(im.convert("RGBA")), im.mode


def measure(arr):
    alpha = arr[:, :, 3]
    opaque = arr[alpha == 255][:, :3]
    n = int(len(opaque))
    if n == 0:
        return {"mean": 0.0, "neon_px": 0, "neon_pct": 0.0, "opaque_px": 0,
                "colors": 0, "alpha_binary": bool(set(np.unique(alpha)).issubset({0, 255}))}
    c = opaque.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lum = 255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])
    neon_px = int((opaque.max(axis=1) >= NEON_CHANNEL).sum())
    return {
        "mean": float(lum.mean()),
        "neon_px": neon_px,
        "neon_pct": neon_px * 100.0 / n,
        "opaque_px": n,
        "colors": int(len(set(map(tuple, opaque)))),
        "alpha_binary": bool(set(np.unique(alpha)).issubset({0, 255})),
    }


def format_ok(arr, mode, m, full_opaque):
    if mode != "RGBA" or arr.shape != (32, 32, 4):
        return False
    if not m["alpha_binary"] or not (MIN_COLORS <= m["colors"] <= MAX_COLORS):
        return False
    if full_opaque:
        return m["opaque_px"] == 1024
    return m["opaque_px"] > 0


def seamless(arr):
    return bool(arr.shape == (32, 32, 4)
                and np.array_equal(arr[:, 31, :], arr[:, 0, :])
                and np.array_equal(arr[31, :, :], arr[0, :, :]))


def main():
    print("art/scripts/check_art_metrics.py - art/ART.md 3.2.0 sec 4.3 scene brightness check")
    print("metric: WCAG relative luminance x255 mean over opaque pixels; neon = max channel >= %d" % NEON_CHANNEL)

    print("-- floor (32x32 RGBA, 100%% opaque, colors 8-24, seamless, mean < every wall mean, neon <= %.1f%%) --"
          % NEON_PCT_MAX)
    floor_means = []
    floor_ok = True
    for name in FLOOR_TILES:
        arr, mode = load_tile(name)
        if arr is None:
            print("floor  %-24s MISSING" % name)
            floor_ok = False
            continue
        m = measure(arr)
        fmt = format_ok(arr, mode, m, full_opaque=True)
        seam = seamless(arr)
        neon_ok = m["neon_pct"] <= NEON_PCT_MAX
        ok = bool(fmt and seam and neon_ok)
        floor_ok = floor_ok and ok
        floor_means.append(m["mean"])
        print("floor  %-24s mean=%6.2f colors=%2d neon=%4.1f%% seamless=%d opaque=%d format_ok=%d -> %s"
              % (name, m["mean"], m["colors"], m["neon_pct"], int(seam), m["opaque_px"], int(fmt),
                 "OK" if ok else "FAIL"))
    floor_max = max(floor_means) if floor_means else float("nan")
    print("floor_max_mean= %.2f  wall_band=[%.1f, %.1f)  char_min_ref= %.1f  decor_max= %.1f  decor_neon_max= %.1f%%"
          % (floor_max, WALL_MEAN_MIN, WALL_MEAN_MAX, WALL_MEAN_MAX, DECOR_MEAN_MAX, NEON_PCT_MAX))

    print("-- wall (32x32 RGBA, 100%% opaque, colors 8-24, seamless, mean in [%.1f, %.1f) and > floor_max) --"
          % (WALL_MEAN_MIN, WALL_MEAN_MAX))
    wall_ok_all = True
    wall_means = {}
    for theme, name in WALLS.items():
        arr, mode = load_tile(name)
        if arr is None:
            print("wall   %-24s MISSING" % name)
            wall_ok_all = False
            continue
        m = measure(arr)
        fmt = format_ok(arr, mode, m, full_opaque=True)
        seam = seamless(arr)
        mean_ok = WALL_MEAN_MIN <= m["mean"] < WALL_MEAN_MAX and m["mean"] > floor_max
        ok = bool(fmt and seam and mean_ok)
        wall_ok_all = wall_ok_all and ok
        wall_means[theme] = m["mean"]
        print("wall   %-24s mean=%6.2f colors=%2d neon=%4.1f%% (%2d px) seamless=%d opaque=%d format_ok=%d -> %s"
              % (name, m["mean"], m["colors"], m["neon_pct"], m["neon_px"],
                 int(seam), m["opaque_px"], int(fmt), "OK" if ok else "FAIL"))

    print("-- decor (32x32 RGBA, colors 8-24, mean <= %.1f and <= same-theme wall mean, neon <= %.1f%%) --"
          % (DECOR_MEAN_MAX, NEON_PCT_MAX))
    decor_ok_all = True
    neon_ok_all = True
    for name, theme in DECORS.items():
        arr, mode = load_tile(name)
        if arr is None:
            print("decor  %-24s MISSING" % name)
            decor_ok_all = False
            neon_ok_all = False
            continue
        m = measure(arr)
        fmt = format_ok(arr, mode, m, full_opaque=False)
        wall_mean = wall_means.get(theme, float("nan"))
        mean_ok = m["mean"] <= DECOR_MEAN_MAX and m["mean"] <= wall_mean
        neon_ok = m["neon_pct"] <= NEON_PCT_MAX
        ok = bool(fmt and mean_ok)
        decor_ok_all = decor_ok_all and ok
        neon_ok_all = neon_ok_all and neon_ok
        print("decor  %-24s mean=%6.2f neon=%4.1f%% colors=%2d opaque=%3d format_ok=%d wall_mean=%6.2f -> %s"
              % (name, m["mean"], m["neon_pct"], m["colors"], m["opaque_px"],
                 int(fmt), wall_mean, "OK" if (ok and neon_ok) else "FAIL"))

    hierarchy_ok = bool(
        floor_means and len(wall_means) == len(WALLS)
        and max(floor_means) < min(wall_means.values())
        and max(wall_means.values()) < WALL_MEAN_MAX
    )
    wall_min = min(wall_means.values()) if wall_means else float("nan")
    wall_max = max(wall_means.values()) if wall_means else float("nan")
    print("hierarchy: floor_max %.2f < wall_min %.2f ; wall_max %.2f < char_min %.2f -> %s"
          % (floor_max, wall_min, wall_max, WALL_MEAN_MAX, "OK" if hierarchy_ok else "FAIL"))

    brightness_ok = bool(wall_ok_all and decor_ok_all and neon_ok_all and hierarchy_ok and floor_ok)
    print("floor_ok= %d" % int(floor_ok))
    print("wall_ok= %d" % int(wall_ok_all))
    print("decor_ok= %d" % int(decor_ok_all))
    print("neon_ok= %d" % int(neon_ok_all))
    print("brightness_ok= %d" % int(brightness_ok))
    return 0 if brightness_ok else 1


if __name__ == "__main__":
    sys.exit(main())
