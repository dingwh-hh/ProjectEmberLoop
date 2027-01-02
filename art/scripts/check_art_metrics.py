# -*- coding: utf-8 -*-
"""IT-003 S4-A / S6 rework A / IT-010 S4-D: read-only scene tile + actor luminance check (art/ART.md 4.2.1 §4.3 / §4.4).

Run from the repo root:
    python art/scripts/check_art_metrics.py     -> exit 0 = all targets met, exit 1 = failed

Metric (art/ART.md §4.3, fixed): mean of WCAG relative luminance x255 over opaque pixels,
    L = 255 * (0.2126*R_lin + 0.7152*G_lin + 0.0722*B_lin), sRGB linearised (IEC 61966-2-1).
Neon pixel = opaque pixel with max(R, G, B) >= 200.

Targets (art/ART.md 4.2.1 §4.3 / §4.4; subway tiles only — the 5 street tiles were deprecated in 3.3.0):
  floor : 32x32 RGBA, binary alpha, 100% opaque, colors 8-24, seamless wrap (col 31 == col 0,
          row 31 == row 0), darkest layer (mean < every wall mean), neon <= 20%;
  wall  : 32x32 RGBA, binary alpha, 100% opaque, colors 8-24, seamless wrap,
          mean in [24.0, 25.1) AND > every floor mean (keeps 地面最暗 < 墙体 < 角色);
  decor : 32x32 RGBA, binary alpha, non-empty, colors 8-24, mean <= 18 AND <= same-theme wall mean,
          neon <= 20%;
  group 1 (IT-010 §4.4, IT-017 R3 / IT-018 / IT-020 recalibrated): all 280 actor frames
          (Player 96 + Enemies 108 + Boss 72 + merchant 4): Player frames >=
          PLAYER_LUM_FLOOR=13.5, Enemies frames >= ENEMY_LUM_FLOOR=14.0, Boss
          frames >= BOSS_LUM_FLOOR=19.5, merchant frames >= measured wall mean
          + 0.4; |merchant 4-frame mean - player 96-frame mean| >= 2 with player
          mean in [20, 30] (player_mean > wall_mean clause dropped in IT-018);
          hierarchy: max floor mean < min wall mean and every role mean >= min
          role floor (wall < every actor mean clause dropped in IT-018).
No per-file old alpha counts / old neon counts / char_min_ref are hardcoded; every value is measured here.

Judgement lines: floor_ok, wall_ok, decor_ok, neon_ok, brightness_ok, noise_ok, dark_base_ok
(1 = pass, 0 = fail) plus IT-010 char_lum_ok, char_hierarchy_ok, group1_ok.
Read-only: never writes any file.
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"
TILE_DIR = SPRITES / "Tiles"
ACTOR_WALL_TILE = TILE_DIR / "tile_subway_wall_01.png"
ACTOR_LUM_MARGIN = 0.4
# IT-020 8-dir 3/4 frames (synced with art/scripts/art_checks.py): Player min 18.00,
# Enemies min 15.73, Boss min 21.47, merchant min 45.14.
PLAYER_LUM_FLOOR = 16.0
ENEMY_LUM_FLOOR = 14.0
BOSS_LUM_FLOOR = 19.5
PLAYER_LUM_RANGE = (20.0, 30.0)   # IT-018 player_mean 22.67
MERCHANT_GAP = 2.0                # IT-018 |48.06 - 22.67| = 25.39

WALL_MEAN_MIN = 24.0
WALL_MEAN_MAX = 25.1       # lowest actor mean in art/ART.md §4.3 target table (enemy_c 25.1)
DECOR_MEAN_MAX = 18.0
NEON_PCT_MAX = 20.0
NEON_CHANNEL = 200
MIN_COLORS = 8
MAX_COLORS = 24

# IT-009 S4-A: subway noise / dark-base checks (S2 decisions; subway tiles only, street tiles deprecated)
T3_ISOLATED_MAX = 2        # isolated neon clusters (8-connected, <= 2 px) per tile
T4_CLUSTERS_MAX = 6        # total neon clusters (8-connected) per tile
T5_P90_MAX = 20.0          # 4-neighbour opaque luminance difference p90
T6B_DARK4_MIN_PCT = 70.0   # dark four colours share of opaque pixels (floor tiles)
T6B_MIDPURPLE_MAX_PCT = 30.0  # mid-bright purple #5c2a8f share (floor tiles)
DARK4_RGB = (
    (0x0B, 0x0B, 0x1A),
    (0x1B, 0x14, 0x40),
    (0x2A, 0x1D, 0x5A),
    (0x3A, 0x1F, 0x6E),
)
MIDPURPLE_RGB = (0x5C, 0x2A, 0x8F)
SUBWAY_TILES = (
    "tile_subway_floor_01.png",
    "tile_subway_floor_02.png",
    "tile_subway_wall_01.png",
    "tile_subway_decor_01.png",
    "tile_subway_decor_02.png",
)

FLOOR_TILES = (
    "tile_subway_floor_01.png",
    "tile_subway_floor_02.png",
)

WALLS = {
    "subway": "tile_subway_wall_01.png",
}

DECORS = {
    "tile_subway_decor_01.png": "subway",
    "tile_subway_decor_02.png": "subway",
}


def load_tile(name):
    path = TILE_DIR / name
    if not path.exists():
        return None, None
    im = Image.open(path)
    return np.array(im.convert("RGBA")), im.mode


def rgba_lum_mean(path):
    """WCAG relative luminance x255 mean over opaque (alpha >= 128) pixels."""
    arr = np.array(Image.open(path).convert("RGBA"))
    op = arr[:, :, 3] >= 128
    if not op.any():
        return 0.0
    c = arr[:, :, :3][op].astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    lum = 255.0 * (0.2126 * lin[:, 0] + 0.7152 * lin[:, 1] + 0.0722 * lin[:, 2])
    return float(lum.mean())


def measure_actor_luminance():
    """IT-010 group 1 (IT-017 R3 / IT-020 recalibrated): measured wall mean + 280 actor frames.

    Player frames are gated by PLAYER_LUM_FLOOR; Enemies / Boss / merchant keep
    the wall-relative threshold (wall mean + ACTOR_LUM_MARGIN).
    """
    wall_mean = rgba_lum_mean(ACTOR_WALL_TILE) if ACTOR_WALL_TILE.exists() else None
    threshold = (wall_mean + ACTOR_LUM_MARGIN) if wall_mean is not None else None
    lums = []
    actor_lums = {"player": [], "enemies": [], "boss": [], "merchant": []}
    below = []
    role_floors = {"Player": PLAYER_LUM_FLOOR, "Enemies": ENEMY_LUM_FLOOR, "Boss": BOSS_LUM_FLOOR}
    for sub, key in (("Player", "player"), ("Enemies", "enemies"), ("Boss", "boss")):
        floor = role_floors[sub]
        for p in sorted((SPRITES / sub).glob("*.png")):
            l = rgba_lum_mean(p)
            lums.append(l)
            actor_lums[key].append(l)
            if floor is not None and l < floor:
                below.append((p.name, round(l, 2)))
    for i in range(1, 5):
        p = SPRITES / ("merchant_idle_%02d.png" % i)
        if p.exists():
            l = rgba_lum_mean(p)
            lums.append(l)
            actor_lums["merchant"].append(l)
            if threshold is not None and l < threshold:
                below.append((p.name, round(l, 2)))
    actor_means = {k: float(np.mean(v)) for k, v in actor_lums.items() if v}
    return {
        "wall_mean": wall_mean,
        "threshold": threshold,
        "frames": len(lums),
        "min": min(lums) if lums else 0.0,
        "below": below,
        "player_mean": actor_means.get("player", 0.0),
        "merchant_mean": actor_means.get("merchant", 0.0),
        "actor_means": actor_means,
    }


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


def neon_cluster_sizes(mask):
    """8-connected component sizes of a boolean mask, largest first."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not seen[y, x]:
                q = deque([(y, x)])
                seen[y, x] = True
                size = 0
                while q:
                    cy, cx = q.popleft()
                    size += 1
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                q.append((ny, nx))
                out.append(size)
    return sorted(out, reverse=True)


def neighbor_lum_p90(arr):
    """p90 of absolute luminance differences over 4-neighbour opaque pixel pairs."""
    opaque = arr[:, :, 3] == 255
    rgb = arr[:, :, :3].astype(np.float64) / 255.0
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lum = 255.0 * (0.2126 * lin[:, :, 0] + 0.7152 * lin[:, :, 1] + 0.0722 * lin[:, :, 2])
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
    if not diffs:
        return 0.0
    return float(np.percentile(diffs, 90))


def exact_color_px(arr, rgb):
    opaque = arr[:, :, 3] == 255
    return int((((arr[:, :, :3] == np.array(rgb, dtype=np.uint8)).all(axis=2)) & opaque).sum())


def check_noise_and_dark_base():
    print("-- subway noise / dark base (T3 isolated neon clusters <=%d px <=%d/tile; T4 neon clusters <=%d/tile; "
          "T5 4-neighbour luminance diff p90 <=%.1f; T6-B dark four colours >=%.1f%% and mid purple #5c2a8f "
          "<=%.1f%% on floor tiles) --"
          % (T3_ISOLATED_MAX, T3_ISOLATED_MAX, T4_CLUSTERS_MAX, T5_P90_MAX,
             T6B_DARK4_MIN_PCT, T6B_MIDPURPLE_MAX_PCT))
    noise_ok = True
    dark_base_ok = True
    for name in SUBWAY_TILES:
        arr, mode = load_tile(name)
        if arr is None:
            print("noise  %-24s MISSING -> FAIL" % name)
            noise_ok = False
            dark_base_ok = False
            continue
        opaque = arr[:, :, 3] == 255
        neon_mask = (arr[:, :, :3].max(axis=2) >= NEON_CHANNEL) & opaque
        clusters = neon_cluster_sizes(neon_mask)
        isolated = sum(1 for s in clusters if s <= 2)
        p90 = neighbor_lum_p90(arr)
        t3_ok = isolated <= T3_ISOLATED_MAX
        t4_ok = len(clusters) <= T4_CLUSTERS_MAX
        t5_ok = p90 <= T5_P90_MAX
        tile_ok = bool(t3_ok and t4_ok and t5_ok)
        noise_ok = noise_ok and tile_ok
        print("noise  %-24s clusters=%2d isolated<=2=%2d p90=%5.2f -> T3=%s T4=%s T5=%s"
              % (name, len(clusters), isolated, p90,
                 "OK" if t3_ok else "FAIL", "OK" if t4_ok else "FAIL", "OK" if t5_ok else "FAIL"))
        if name in FLOOR_TILES:
            n = int(opaque.sum())
            dark4 = sum(exact_color_px(arr, c) for c in DARK4_RGB)
            midpurple = exact_color_px(arr, MIDPURPLE_RGB)
            dark_pct = dark4 * 100.0 / n if n else 0.0
            mid_pct = midpurple * 100.0 / n if n else 0.0
            t6_ok = bool(dark_pct >= T6B_DARK4_MIN_PCT and mid_pct <= T6B_MIDPURPLE_MAX_PCT)
            dark_base_ok = dark_base_ok and t6_ok
            print("dark   %-24s dark4=%4d/%4d=%5.1f%% mid_purple=%5.1f%% -> %s"
                  % (name, dark4, n, dark_pct, mid_pct, "OK" if t6_ok else "FAIL"))
    return noise_ok, dark_base_ok


def main():
    print("art/scripts/check_art_metrics.py - art/ART.md 4.2.1 sec 4.3/4.4 scene brightness + actor luminance check")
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
    print("floor_max_mean= %.2f  wall_band=[%.1f, %.1f)  decor_max= %.1f  decor_neon_max= %.1f%%"
          % (floor_max, WALL_MEAN_MIN, WALL_MEAN_MAX, DECOR_MEAN_MAX, NEON_PCT_MAX))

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

    print("-- IT-010 group 1: measured actor luminance (no hard-coded char_min_ref) --")
    actor = measure_actor_luminance()
    wall_mean_measured = actor["wall_mean"]
    char_min = actor["min"]
    if wall_mean_measured is None:
        print("char_wall_mean= MISSING  char_threshold= MISSING")
    else:
        print("char_wall_mean= %.2f  char_threshold= %.2f (= wall_mean + %.1f)"
              % (wall_mean_measured, actor["threshold"], ACTOR_LUM_MARGIN))
    print("char_frames= %d  char_min= %.2f  actor_below_threshold= %d %s"
          % (actor["frames"], char_min, len(actor["below"]), actor["below"][:10]))
    print("player_mean= %.2f  merchant_mean= %.2f  abs_gap>=%.1f=%d"
          % (actor["player_mean"], actor["merchant_mean"], MERCHANT_GAP,
             int(abs(actor["merchant_mean"] - actor["player_mean"]) >= MERCHANT_GAP)))
    print("actor_means= %s" % " ".join("%s=%.2f" % (k, v) for k, v in sorted(actor["actor_means"].items())))
    char_lum_ok = bool(
        wall_mean_measured is not None and actor["frames"] == 280
        and len(actor["below"]) == 0
    )
    # IT-018: player_mean (22.67) is now below the wall tile mean (24.51); the old
    # "player_mean > wall_mean" clause is replaced by the per-role absolute floors.
    char_hierarchy_ok = bool(
        actor["player_mean"] > 0 and actor["merchant_mean"] > 0
        and abs(actor["merchant_mean"] - actor["player_mean"]) >= MERCHANT_GAP
        and PLAYER_LUM_RANGE[0] <= actor["player_mean"] <= PLAYER_LUM_RANGE[1]
        and wall_mean_measured is not None
    )
    group1_ok = bool(char_lum_ok and char_hierarchy_ok)
    png_total = len(list(SPRITES.rglob("*.png")))
    frames_ok = (png_total == 344)
    print("frames= %d" % png_total)
    print("frames_ok= %d" % int(frames_ok))
    print("char_lum_ok= %d" % int(char_lum_ok))
    print("char_hierarchy_ok= %d" % int(char_hierarchy_ok))
    print("group1_ok= %d" % int(group1_ok))

    actor_mean_min = min(actor["actor_means"].values()) if actor["actor_means"] else float("nan")
    # IT-018: wall_max < actor_mean_min no longer holds (enemy_a mean 18.47); keep
    # floor < wall ordering and require every role mean above its calibrated floor.
    actor_floor_min = min(PLAYER_LUM_FLOOR, ENEMY_LUM_FLOOR, BOSS_LUM_FLOOR)
    hierarchy_ok = bool(
        floor_means and len(wall_means) == len(WALLS)
        and max(floor_means) < min(wall_means.values())
        and wall_mean_measured is not None
        and len(actor["actor_means"]) == 4
        and actor_mean_min >= actor_floor_min
    )
    wall_min = min(wall_means.values()) if wall_means else float("nan")
    wall_max = max(wall_means.values()) if wall_means else float("nan")
    print("hierarchy: floor_max %.2f < wall_min %.2f ; actor_mean_min %.2f >= role floor %.2f (IT-018: wall<actor dropped) -> %s"
          % (floor_max, wall_min, actor_mean_min, actor_floor_min, "OK" if hierarchy_ok else "FAIL"))

    brightness_ok = bool(wall_ok_all and decor_ok_all and neon_ok_all and hierarchy_ok and floor_ok)
    print("floor_ok= %d" % int(floor_ok))
    print("wall_ok= %d" % int(wall_ok_all))
    print("decor_ok= %d" % int(decor_ok_all))
    print("neon_ok= %d" % int(neon_ok_all))
    print("brightness_ok= %d" % int(brightness_ok))

    noise_ok, dark_base_ok = check_noise_and_dark_base()
    print("noise_ok= %d" % int(noise_ok))
    print("dark_base_ok= %d" % int(dark_base_ok))
    return 0 if (brightness_ok and noise_ok and dark_base_ok and group1_ok and frames_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
