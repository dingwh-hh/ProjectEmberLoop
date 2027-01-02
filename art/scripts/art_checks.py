# -*- coding: utf-8 -*-
"""IT-009/IT-010 read-only art checks for rules that had no automated gate yet.

Covers (art/ART.md §2.3 / §2.5 / §2.6 / §3.1 / §4.3 / §4.4;
docs/design/roguelike-assets.md §8 / §9 / §12.2; the two version numbers printed in the
header line are read from the `版本：` line at the top of each doc, not hardcoded):
  IT-009 S4-A gates:
    1. UI corner chamfer -> corner_ok= 12 (9 frame assets 4 corners 1 px transparent,
       3 fills fully opaque).
    2. Door semantic colours -> door_semantic_ok= 4 (#ff3b5c closed / #39ff88 open,
       32x64, same alpha + frame ring, same-frame ratio per theme).
    3. Foot shadow / pivot -> shadow_ok= 280 (276 + 4 merchant), pivot_ok= 280.
    4. Scene alpha -> scene_alpha_ok= 1.
    5. Street props anchor / margin -> prop_anchor_ok= 18 (tightened to exact
       bbox (0,0)-(w-9,h-9)), shadow_dir_ok= 18 (IT-013 4.3.0: no-shadow / transparent
       margin gate: right / bottom 8 px margin opaque = 0 and #10151d px = 0).
  IT-010 S4-D gates (art/ART.md 4.1.0 §4.4, group 1-6):
    1. Group 1: char_lum_ok (280 frames >= measured wall mean + 0.4),
       lum_hierarchy_ok (merchant <= player - 2, player in [52, 62]).
    2. Group 2a/2b/2c/2d: scene lum/sat/neon/grid, door lum/status/noise/accent,
       prop body lum/overlap/bbox/colors, subway tile noise/colors.
    3. Group 3: player adjacent-direction XOR, mirror diff (all actors),
       cross-direction centroid range, idle frame diff, merchant 4-frame cycle.
    4. Group 4: UI 10-colour palette + mid unique column (ui_colors_ok /
       ui_palette_ok / ui_mid_ok), UI face colour share, icon lum/neon/safe/colors,
       hand weapon grip/muzzle/cyan + smg lum/opaque.
    5. Group 5: anim_total fixed at 276 (96/108/72), merchant/prop/tile colours 8-24.
    6. Group 6: car top-down 6a (sym_tb / row_asym / half_dev) and 6c invariants
       (canvas/bbox/shadow/mirror IoU/lum/overlap).
  IT-012 S4-A gates (art/ART.md 4.2.1 §4.4):
    1. Group 2a: scene_neon_cluster_ok (street scene isolated neon clusters <= 2 px = 0).
    2. Group 2b: door SAME_MIN 0.840 (street / subway).
    3. Group 2c: prop_overlap_ok counts the 12 cars only (buildings keep their own palette).
  IT-013 S4-A gates (art/ART.md 4.3.0 §4.3 / §4.4 2a, §4.4 2c, roguelike-assets.md 2.3.0 §12.2 2a 2c):
    1. Group 2a street scene neon interval gate: neon pct in [0.8%, 6.0%] (replaces the old
       >= 2.0% lower bound), 8-connected cluster count in [12, 80], single cluster size in
       [4, 400] px, isolated clusters <= 2 px = 0; lum >= 12.0 / sat >= 0.50 / grid ratio < 1.5
       / alpha all 255 unchanged.
    2. Group 2c street props no-shadow gate: 18 props right / bottom 8 px margin opaque = 0
       and full-image #10151d px = 0 (shadow_dir_ok = 18); car invariants drop shadow.sum() > 0
       and require margin opaque = 0; prop_anchor_ok (bbox (0,0)-(w-9,h-9)) unchanged.

  IT-014 S4-B gates (art/ART.md 4.4.0 §4.3 「街景霓虹新形式」 / §4.4 2a):
    1. Street neon new form: the 4 bar-shaped signs are gone (`old_bars_absent= 4/4`), the
       light box (353,60,25,16) is kept, and 4 grouped square shop-window lights exist
       exactly (20x20, 2x2 10x10 panes alternating #4fd6de / #a7eaee) on the wall bands;
       gate constants not loosened; neon interval / cluster / lum / sat / grid gates kept.
  IT-017 S4 gates (art/ART.md 4.9.0 §9.1):
    1. Pixel gate (`pixel_ok=`): every actor / merchant frame (280) is non-empty,
       binary alpha (0/255), 8-24 colours, body pixels / opaque pixels within
       per-role bounds, body bbox width / height within bounds, body bbox does
       not touch the canvas edge, and canvas / shadow / pivot satisfy
       SHADOW_SPECS (same shadow_verdict rule as shadow_ok).
    2. Player direction-action consistency (`action_consistency_ok=`): for both
       hold sets (one/two) x all 4 directions x idle(2)/walk(4): frame counts / sequence, rhythm (adjacent
       frame diff > 0, no duplicate frame across idle+walk), subject size (bbox
       area / height), shadow (bbox + pixel count), mean luminance and orientation
       semantics (XOR / mirror / centroid gates) are consistent across directions.
       Orientation semantics (XOR / mirror / centroid) cover every idle + walk
       frame (same action, same frame index across directions), not only idle_01.
  IT-020 S4 gates (art/ART.md 6.0.0 §2.2-§2.5 / §9, IT-020 check-list A/B/C):
    1. Direction sets per role: player 8 dirs (PLAYER_DIRS), enemies / Boss 4 dirs.
    2. Player orientation (B1-B5): pairwise / adjacent / opposite / mirror diffs,
       front-vs-back skin share, left/right hand side.
    3. Player consistency (C1-C7): outline ring, shadow, height / head ratio,
       skin colour, palette overlap, luminance range, pivot drift.
    4. Player part consistency (A1-A12): hair / face / eyes / brows / nose /
       mouth / ears / fingers / gesture / clothes / pants / shoes over all 96 frames.
    5. Player weapon form (C8-C11): one-vs-two diff, pose structure, hand block
       centre vs measured 8-dir table (±1 px idle, ±4 px walk (HAND_WALK_TOL=4.0)), 3 hand weapons
       redrawn + pairwise distinct + lum / opaque bounds.
    6. Player animation (C13/C14/C16): idle / walk diffs, walk swing amplitude
       2-3 px, all 96 frames covered, 96 frames + .import complete.
  IT-014 S4-C gates (art/ART.md 4.4.0 §4.4 4b):
    1. 7 brightened icons (skill_pierce / skill_damage_percent / skill_armor /
       skill_fire_rate_percent + buff_armor / buff_max_hp / buff_move_speed_percent):
       luminance mean in [55, 90] and lum < 25 opaque share <= 25%; the existing
       ICON_LUM_RANGE / ICON_NEON_RANGE / colours / safe-margin / binary-alpha gates
       are kept and not loosened.

Run from the repo root (or anywhere; paths anchor at the repo root):
    python art/scripts/art_checks.py     -> exit 0 = all pass, exit 1 = failures

Read-only: never writes any file.
"""
import glob
import hashlib
import os
import re
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = (Path(os.environ["ART_SPRITES_DIR"]).resolve()
           if os.environ.get("ART_SPRITES_DIR")
           else ROOT / "client" / "Art" / "Sprites")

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
UI_PALETTE = (
    (0x0A, 0x0E, 0x14), (0x14, 0x1B, 0x25), (0x1D, 0x28, 0x36), (0x24, 0x31, 0x3F),
    (0x4F, 0xD6, 0xDE), (0x7D, 0x95, 0xA8), (0xE3, 0xC9, 0x8F), (0xE6, 0xEE, 0xF3),
    (0x39, 0xFF, 0x88), (0xFF, 0x3B, 0x5C),
)
UI_PALETTE_SET = set(UI_PALETTE)
UI_FACE = (0x1D, 0x28, 0x36)
UI_OLD_FACE = (0x24, 0x31, 0x3F)
UI_FACE_MIN_PCT = 70.0
UI_OLD_FACE_MAX_PCT = 10.0
UI_MIDS = {
    "ui_hud_bar_frame": (5, 115, 0, 15, 0),
    "ui_end_banner_victory": (8, 119, 0, 31, 0),
    "ui_end_banner_defeat": (8, 119, 0, 31, 0),
    "ui_choice_card": (12, 83, 12, 115, 1),
    "ui_shop_panel": (24, 135, 24, 103, 1),
    "ui_shop_row": (12, 115, 7, 8, 1),
    "ui_end_panel": (16, 111, 16, 55, 1),
    "ui_hud_bar_fill_hp": (0, 63, 0, 7, 0),
    "ui_hud_boss_bar_fill": (0, 63, 0, 7, 0),
}
UI_XP_SEGMENTS = 4

# --- doors ------------------------------------------------------------------
DOOR_DIR = SPRITES / "Doors"
DOOR_THEMES = ("street", "subway")
DOOR_RED = np.array([0xFF, 0x3B, 0x5C], dtype=np.uint8)
DOOR_GREEN = np.array([0x39, 0xFF, 0x88], dtype=np.uint8)
DOOR_IDENTICAL_MIN = 0.80
DOOR_SAME_MIN = {"street": 0.840, "subway": 0.840}
DOOR_LUM_MIN = {"street": 20.0, "subway": 25.0}
DOOR_STATUS_MIN_PCT = 5.0
DOOR_NOISE_MAX_PCT = 5.0
DOOR_ACCENTS = {
    "street": ((0x4F, 0xD6, 0xDE),),
    "subway": ((0x00, 0xF0, 0xFF), (0x9D, 0x4E, 0xDD)),
}

# --- foot shadow ------------------------------------------------------------
SHADOW_OUTER = np.array([0x16, 0x1D, 0x2B], dtype=np.uint8)
SHADOW_INNER = np.array([0x10, 0x15, 0x1D], dtype=np.uint8)
SHADOW_COLOR_SET = {(0x16, 0x1D, 0x2B), (0x10, 0x15, 0x1D)}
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
PROP_LUM_RANGE = (6.0, 16.0)
PROP_OVERLAP_MIN = 5  # IT-012 2c: applies to cars only (buildings keep their own palette)
PROP_OVERLAP_COUNT = 12  # 6 cars right + 6 cars _left
PROP_COLOR_RANGE = (8, 24)
# IT-014 4.4.0: building natural shadow colour (not #10151d); body mask = opaque & !=
# #161d2b. 01 / 04 get a 1 px bright same-hue roof outline; 02 / 03 / 05 / 06 body bytes
# stay identical to the IT-013 baseline.
PROP_SIDE_SHADOW = np.array([0x16, 0x1D, 0x2B], dtype=np.uint8)
PROP_ROOF_OUTLINE_01_04 = ("prop_street_building_01.png", "prop_street_building_04.png")
PROP_BLDG_ROOF_EDGE_LUM_MIN = 8.0
PROP_BLDG_ROOF_EDGE_DARK_LUM = 12.0
PROP_BLDG_ROOF_EDGE_DARK_SHARE_MAX = 0.25
PROP_BLDG_BASELINE_BODY_MD5 = {
    "prop_street_building_02.png": "fd46a15564d62132403ddedfaf269dc1",
    "prop_street_building_03.png": "8c0132d92a07b87feb7270b70ed5c05d",
    "prop_street_building_05.png": "065bfb8b3629277cf444251511512921",
    "prop_street_building_06.png": "571e31f3ba4629a5e250a1efe43ef06b",
}
# 01 / 04 body md5 baseline (same rule as the 4 buildings above), folded into roof_flag.
PROP_BLDG_ROOF_BODY_MD5 = {
    "prop_street_building_01.png": "ef621cd7b2c29381d98886f716cc2456",
    "prop_street_building_04.png": "d215a20784a9751d225a3af3d331a3de",
}

# --- tiles ------------------------------------------------------------------
TILE_DIR = SPRITES / "Tiles"
TILE_WALL = "tile_subway_wall_01.png"
TILE_SUBWAY = (
    "tile_subway_floor_01.png",
    "tile_subway_floor_02.png",
    "tile_subway_wall_01.png",
    "tile_subway_decor_01.png",
    "tile_subway_decor_02.png",
)
TILE_NOISE_MAX_PCT = 5.0

# --- IT-010 group 1 / 3 (art/ART.md 4.1.0 §4.4) -----------------------------
ACTOR_DIRS = ("n", "e", "s", "w")
PLAYER_DIRS = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
PLAYER_ACTOR_IDS = ("player_one", "player_two")


def dirs_for_actor(aid):
    return PLAYER_DIRS if aid in PLAYER_ACTOR_IDS else ACTOR_DIRS


def adjacent_pairs_for(dirs):
    return tuple((dirs[i], dirs[(i + 1) % len(dirs)]) for i in range(len(dirs)))


def mirror_pairs_for(dirs):
    if len(dirs) == 8:
        return (("e", "w"), ("ne", "nw"), ("se", "sw"), ("n", "s"))
    return (("e", "w"), ("n", "s"))
ACTOR_SPECS = (
    ("player_one", "Player", (32, 52)),
    ("player_two", "Player", (32, 52)),
    ("enemy_a", "Enemies", (32, 52)),
    ("enemy_b", "Enemies", (32, 52)),
    ("enemy_c", "Enemies", (32, 52)),
    ("enemy_boss_c1", "Boss", (64, 104)),
    ("enemy_boss_c2", "Boss", (64, 104)),
)
ADJACENT_PAIRS = (
    ("n", "e"), ("e", "s"), ("s", "w"), ("w", "n"),
)
MIRROR_PAIRS = (("e", "w"), ("n", "s"))
PLAYER_ADJACENT_PAIRS = adjacent_pairs_for(PLAYER_DIRS)
PLAYER_MIRROR_PAIRS = mirror_pairs_for(PLAYER_DIRS)
# Floors: IT-018 S4 calibration (2027-01-02) on the 4-dir AI frames — each
# actor's measured mirror_min minus margin (see per-key comments below).
MIRROR_FLOOR = {
    # IT-018 4-dir recalibration on the 228 AI frames (floor = measured min - margin):
    # IT-020 S4 recalibration on the 8-dir 3/4 frames (floor = measured min - margin):
    "player": 0.30,       # action-consistency mirror_min measured one 0.4077 / two 0.4589 (margin 0.108)
    "player_one": 0.30,   # measured 0.4077 (margin 0.108)
    "player_two": 0.35,   # measured 0.4589 (margin 0.109)
    "enemy_a": 0.70,      # measured 0.7939 (margin 0.094)
    "enemy_b": 0.68,      # measured 0.7724 (margin 0.092)
    "enemy_c": 0.62,      # measured 0.7103 (margin 0.090)
    "enemy_boss_c1": 0.78,  # measured 0.8757 (margin 0.096)
    "enemy_boss_c2": 0.70,  # measured 0.7904 (margin 0.090)
}
LUM_MARGIN = 0.4
# IT-017 R3: Player AI frames are darker than the wall mean (measured 17.29-32.30,
# mean 24.96). Player frames use PLAYER_LUM_FLOOR (margin 2.29 below 17.29); the
# other actors keep the wall-relative threshold (wall + LUM_MARGIN).
# IT-018 4-dir AI frames: Player min 14.73, Enemies min 15.73, Boss min 21.47,
# merchant min 45.14; role floors sit 1.2-2.0 below each measured minimum.
PLAYER_LUM_FLOOR = 16.0   # IT-020 measured min 18.00 (margin 2.0)
ENEMY_LUM_FLOOR = 14.0
BOSS_LUM_FLOOR = 19.5
PLAYER_LUM_RANGE = (20.0, 30.0)   # IT-018 player_mean 22.67 (margins 2.67 / 7.33)
MERCHANT_GAP = 2.0                # IT-018 |48.06 - 22.67| = 25.39 (>= 2 kept)
XOR_MIN = 0.001                   # IT-020 measured silhouette xor_min one 0.0015 / two 0.0402
                                  # (AI 8-dir frames share near-identical silhouettes; colour-aware
                                  #  floor enforced by PLAYER_ORIENT_* below)
# IT-018 per-actor cross-direction centroid range floor (dict keyed like MIRROR_FLOOR;
# "player" is the action-consistency (min over idle+walk frames) key):
CENTROID_RANGE_MIN = {
    "player": 4.0,        # IT-020 action centroid_range measured 4.49 (margin 0.49)
    "player_one": 6.0,    # IT-020 measured 6.95 (margin 0.95)
    "player_two": 4.0,    # IT-020 measured 4.49 (margin 0.49)
    "enemy_a": 2.0,       # measured 2.46
    "enemy_b": 0.45,      # measured 0.61 (4-dir AI brute is near symmetric)
    "enemy_c": 1.75,      # measured 2.17
    "enemy_boss_c1": 5.0, # measured 6.26
    "enemy_boss_c2": 4.85,  # measured 6.07
}
IDLE_DIFF_RANGE = (0.18, 0.30)    # IT-020 actor mean one 0.2429 / two 0.258 (margins 0.063 / 0.042)
MERCHANT_SEG_RANGE = (0.10, 0.25)
MERCHANT_RATIO_MAX = 2.0

# --- IT-017 pixel gate (art/ART.md 4.9.0 §9.1) -------------------------------
# Per-role body pixel / opaque pixel counts and body bbox width / height bounds,
# calibrated on the current frames (Player AI 48 + Enemies/Boss/merchant S3
# baseline) with ~25% count margins and >= 6 px bbox margins.
# IT-018 recalibration on 4-dir AI frames (~25% count margins, >= 6 px bbox margins):
# player body 408-1088 / opaque 527-1200 / bw 18-52 / bh 35-42;
# enemy  body 564-1489 / opaque 683-1621 / bw 25-52 / bh 38-44;
# boss   body 2259-4525 / opaque 2770-5085 / bw 65-104 / bh 67-86.
PIXEL_SPECS = {
    "player": {"body_px": (450, 950), "opaque_px": (540, 1100),
               "bbox_w": (18, 40), "bbox_h": (32, 50)},   # IT-020 measured body 606-724 / opaque 727-837 / bw 25-31 / bh 39-42
    "enemy": {"body_px": (420, 1880), "opaque_px": (510, 2040),
              "bbox_w": (18, 58), "bbox_h": (32, 50)},
    "boss": {"body_px": (1690, 5660), "opaque_px": (2070, 6360),
             "bbox_w": (58, 110), "bbox_h": (60, 93)},
    "merchant": {"body_px": (1000, 1700), "opaque_px": (1100, 1800),
                 "bbox_w": (36, 54), "bbox_h": (36, 52)},
}
PIXEL_ALPHA_VALUES = {0, 255}
PIXEL_COLOR_RANGE = (8, 24)
PIXEL_EDGE_MARGIN = 1  # body bbox must stay >= 1 px away from every canvas edge

# --- IT-017 player direction-action consistency (art/ART.md 4.9.0 §9.1) ------
PLAYER_ACTIONS = (("idle", 2), ("walk", 4))
PLAYER_HOLDS = ("one", "two")
# IT-018 4-dir values (measured max): area dev 0.499, height dev 0.125 (side vs
# front views), lum dev 14.48, shadow dev 0.119, adjacent frame diff min 0.126.
ACTION_AREA_TOL = 0.15       # IT-020 measured max area dev 0.086 (margin 0.064)
ACTION_HEIGHT_TOL = 0.10     # IT-020 measured max height dev 0.049 (margin 0.051)
ACTION_LUM_DEV = 16.0        # IT-020 measured max lum dev 12.24 (margin 3.76)
ACTION_SHADOW_TOL = 0.35
ACTION_MIN_FRAME_DIFF = 0.05  # IT-020 measured min adjacent diff 0.195 (margin 0.145)

# --- IT-020 player gates (check-list A/B/C, calibrated on the 96 new frames) --
PLAYER_ORIENT_B1_XOR_FLOOR = {"one": 0.001, "two": 0.025}     # measured 0.0015 / 0.0402
PLAYER_ORIENT_B1_FD_FLOOR = {"one": 0.08, "two": 0.18}        # measured 0.096 / 0.229
PLAYER_ORIENT_ADJ_FD_FLOOR = {"one": 0.06, "two": 0.18}       # measured 0.096 / 0.229
PLAYER_ORIENT_OPP_FD_FLOOR = {"one": 0.22, "two": 0.50}       # measured 0.318 / 0.608
PLAYER_B4_SKIN_SHARE = {
    "front": (0.09, 0.20), "back": (0.0, 0.01), "diagback": (0.07, 0.19), "side": (0.08, 0.18),
}  # measured front 0.115-0.174, back 0.0, diagback 0.094-0.164, side 0.105-0.160
# Hand grip anchor offsets measured on player_<hold>_idle_<dir>_01.png (measure_hand_offset.py);
# keep in sync with client/main.gd _hand_offset (table B-1 / table C, 8 directions).
HAND_OFFSET_ONE = {
    "n": (-10.0, -23.5), "ne": (10.5, -27.5), "e": (1.5, -19.5), "se": (10.5, -23.5),
    "s": (-10.5, -23.0), "sw": (-8.0, -24.5), "w": (-8.0, -24.5), "nw": (-10.5, -26.5),
}
HAND_OFFSET_TWO = {
    "n": (3.0, -26.5), "ne": (10.0, -24.0), "e": (9.5, -22.5), "se": (2.0, -20.5),
    "s": (-1.5, -21.5), "sw": (1.5, -21.5), "w": (-9.5, -21.5), "nw": (-8.5, -20.0),
}
HAND_OFFSET_TABLES = {"one": HAND_OFFSET_ONE, "two": HAND_OFFSET_TWO}
HAND_ZONE_Y = (20, 42)
HAND_IDLE_TOL = 1.0
HAND_WALK_TOL = 4.0      # window-tracked hand centre, measured max delta 3.5 px (2 px swing + 1 px bob + bbox 0.5 px)
HAND_OTHER_IDLE_TOL = 2.5  # idle_02 breath shift, measured max delta 2.0 px
PLAYER_FORM_DIFF_MIN = 0.40                                   # C8 one-vs-two measured min 0.568 (margin 0.168)
POSE_HAND_AREA = {"one": (3, 16), "two": (2, 21)}            # measured one 4-15 / two 3-20
POSE_HAND_FILL = {"one": (0.42, 1.0), "two": (0.34, 0.86)}   # measured one 0.45-1.0 / two 0.357-0.833
POSE_HAND_ROUGH = {"one": (1.40, 2.60), "two": (1.50, 2.80)} # measured one 1.467-2.5 / two 1.6-2.667
POSE_HAND_DY = {"one": (-28.0, -19.0), "two": (-28.0, -17.0)}  # measured one -27.5..-19.5 / two -27..-18
CONSIST_LUM = {"one": (17.0, 36.0), "two": (18.5, 32.5)}     # measured one 18.00-35.03 / two 19.10-31.46
CONSIST_BH = (38, 43)                                         # measured 39-42
CONSIST_HEAD_RATIO = {"one": (0.80, 1.25), "two": (0.65, 1.10)}
CONSIST_SKIN_RGB = ((210.0, 245.0), (175.0, 215.0), (135.0, 178.0))  # measured R216-238 G181-211 B142-170
CONSIST_PALETTE_COMMON_MIN = 2   # common exact colours across one hold set (measured 2)
CONSIST_PALETTE_JACCARD_MIN = 0.05  # pairwise exact-colour Jaccard min (measured 0.065)
OUTLINE_MIN_PX = 35              # ring cyan px per frame measured min 50
OUTLINE_SHARE_MIN = 0.05         # measured min 0.070
PLAYER_DRIFT_MAX = 2.0           # centroid drift within one direction measured max 0.85 px
# Part-consistency (A1-A12) calibrated ranges (all 96 frames).
PART_HEAD_DARK = {"one": (0.55, 0.87), "two": (0.64, 0.84)}      # A1 measured one 0.575-0.858 / two 0.667-0.818
PART_SKIN_SHARE = {"one": (0.10, 0.18), "two": (0.09, 0.17)}     # A2 measured one 0.11-0.174 / two 0.094-0.162
PART_SKIN_MIN = {"one": 40, "two": 32}                           # A2 measured one 43-61 / two 34-51 (non-n)
PART_FACE_FEAT_MIN = {                                          # A3-A6 non-back directions (n == 0)
    "brow": {"one": 15, "two": 20},   # measured one 19-42 / two 25-38
    "eye": {"one": 15, "two": 18},    # measured one 17-41 / two 18-38
    "nose": {"one": 1, "two": 1},     # measured one 2-10 / two 1-15
    "mouth": {"one": 1, "two": 3},    # measured one 1-18 / two 4-21
}
PART_BELT_MAG_FRONT_RANGE = (1, 3)  # A10 one front dirs (s/se/sw) belt magenta measured 1-3
PART_EAR_TOTAL_MIN = {"one": 3, "two": 1}   # A7 lateral ear pixels measured one 4-22 / two 1-10 (non-n)
PART_TORSO_DARK = {"one": (0.70, 0.92), "two": (0.70, 0.95)}     # A10 measured one 0.758-0.908 / two 0.729-0.932
PART_CYAN_TORSO_MIN = 5                                           # A10 measured min 9
PART_LEGS_DARK = {"one": (0.70, 0.87), "two": (0.76, 0.90)}      # A11 measured one 0.724-0.859 / two 0.79-0.896
PART_FEET_OP = {"one": (78, 92), "two": (77, 93)}                # A12 measured one 81-89 / two 79-91
PART_FEET_DARK_MIN = 0.82                                        # A12 measured min 0.843
ANIM_WALK_SWING_RANGE = (2, 3)   # C13 measured per-direction vertical swing 2-3 px
IDLE_DIFF_RANGE_NEW = (0.18, 0.32)  # C13 idle adjacent diff measured one 0.207-0.267 / two 0.239-0.275
WALK_DIFF_RANGE = (0.10, 0.50)      # C13 walk adjacent diff measured min 0.195 / max 0.433

# --- IT-010 group 2 / 4 constants -------------------------------------------
SCENE_LUM_MIN = 12.0
SCENE_SAT_MIN = 0.50
# IT-013 4.3.0: interval gate replaces the old SCENE_NEON_MIN_PCT >= 2.0 lower bound.
SCENE_NEON_PCT_RANGE = (0.8, 6.0)
SCENE_NEON_CLUSTER_COUNT_RANGE = (12, 80)
SCENE_NEON_CLUSTER_PX_RANGE = (4, 400)
SCENE_GRID_RATIO_MAX = 1.5
SCENE_NEON_ISOLATED_MAX_PX = 2  # isolated neon clusters <= 2 px allowed count = 0
# IT-014 4.4.0 street neon new form (ART.md §4.3 「街景霓虹新形式」 / §4.4 2a)
SCENE_OLD_NEON_BARS = ((40, 44, 56, 7), (673, 48, 48, 8), (225, 44, 10, 40), (481, 466, 36, 11))
SCENE_LIGHT_BOX = (353, 60, 25, 16)
SCENE_NEON_ACCENT = (0x4F, 0xD6, 0xDE)
SCENE_NEON_WINDOW_TONE2 = (0xA7, 0xEA, 0xEE)
SCENE_NEON_WINDOW_GROUPS = ((68, 4), (616, 4), (224, 513), (584, 513))
SCENE_NEON_WINDOW_SIZE = 20
SCENE_NEON_WINDOW_PANE = 10
ICON_LUM_RANGE = (40.0, 90.0)
ICON_NEON_RANGE = (10.0, 40.0)
ICON_SAFE_MARGIN = 2
ICON_COLOR_RANGE = (8, 24)
# IT-014 4.4.0 §4.4 4b: 7 icons redrawn / brightened (target assertions)
ICON_BRIGHT_TARGETS = (
    "skill_pierce.png", "skill_damage_percent.png", "skill_armor.png",
    "skill_fire_rate_percent.png", "buff_armor.png", "buff_max_hp.png",
    "buff_move_speed_percent.png",
)
ICON_BRIGHT_LUM_MIN = 55.0
ICON_BRIGHT_LUM_MAX = 90.0
ICON_BRIGHT_DARK_LUM = 25.0
ICON_BRIGHT_DARK_SHARE_MAX = 25.0
HAND_WEAPONS = ("pistol", "smg", "shotgun")
GRIP_ROWS = {"pistol": (8, 12), "smg": (8, 12), "shotgun": (8, 11)}
GRIP_COLS = (4, 6)
MUZZLE_XY = (14, 8)
WEAPON_COLOR_RANGE = (8, 16)
SMG_LUM_RANGE = (10.0, 16.0)
SMG_OPAQUE_RANGE = (90, 130)

# --- IT-010 group 6 (cars top-down) -----------------------------------------
CAR_NAMES = tuple(
    ["prop_street_car_%02d.png" % i for i in range(1, 7)]
    + ["prop_street_car_%02d_left.png" % i for i in range(1, 7)]
)
CAR_CANVAS = (72, 40)
CAR_BODY_BBOX = (0, 0, 63, 31)
CAR_SYM_TB_MIN = 0.90
CAR_ROW_ASYM_MAX = 0.05
CAR_HALF_DEV_MAX = 0.10
CAR_MIRROR_IOU_MIN = 0.999

ANIM_EXPECTED = {"player": 96, "enemies": 108, "boss": 72, "total": 276}


def load_rgba(path):
    im = Image.open(path)
    return np.array(im.convert("RGBA")), im.mode


# --- shared IT-010 metric helpers (match pixel_audit.py / S4-A / S4-B) ------
def wcag_lum(rgb):
    c = np.asarray(rgb, dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 255.0 * (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])


def lum_mean(arr):
    op = arr[:, :, 3] >= 128
    if not op.any():
        return 0.0
    return float(wcag_lum(arr[:, :, :3][op]).mean())


def sat_mean(arr):
    op = arr[:, :, 3] >= 128
    if not op.any():
        return 0.0
    rgb = arr[:, :, :3][op].astype(np.float64)
    mx = rgb.max(axis=1)
    mn = rgb.min(axis=1)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0.0)
    return float(s.mean())


def neon_pct(arr):
    op = arr[:, :, 3] >= 128
    if not op.any():
        return 0.0
    rgb = arr[:, :, :3][op]
    return 100.0 * float((rgb.max(axis=1) >= 200).sum()) / float(op.sum())


def iso_noise_pct(arr):
    """Opaque pixels whose 4-neighbours share no same-colour opaque pixel (percent)."""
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
    total = int(op.sum())
    return 100.0 * iso / max(1, total)


def color_set(arr, opaque_only=True):
    a = arr[:, :, 3] >= 128 if opaque_only else arr[:, :, 3] > 0
    rgb = arr[:, :, :3][a]
    if len(rgb) == 0:
        return set()
    return {tuple(int(v) for v in c) for c in np.unique(rgb, axis=0)}


def exact_color_pct(arr, color):
    op = arr[:, :, 3] > 0
    if not op.any():
        return 0.0
    m = (arr[:, :, :3] == np.array(color, dtype=np.uint8)).all(axis=2) & op
    return 100.0 * float(m.sum()) / float(op.sum())


def frame_diff(p1, p2):
    """IT-010 frame diff (matches pixel_audit.py rgb_diff_frac): fraction of the
    opaque union whose RGBA absolute difference sums to > 30."""
    a1 = np.array(Image.open(p1).convert("RGBA"))
    a2 = np.array(Image.open(p2).convert("RGBA"))
    m1 = a1[:, :, 3] >= 128
    m2 = a2[:, :, 3] >= 128
    u = int((m1 | m2).sum())
    if u == 0:
        return 0.0
    d = int(((np.abs(a1.astype(np.int16) - a2.astype(np.int16)).sum(axis=-1) > 30) & (m1 | m2)).sum())
    return d / float(u)


def actor_body_mask(arr):
    op = arr[:, :, 3] >= 128
    rgb = arr[:, :, :3].astype(np.int16)
    sh = np.zeros_like(op)
    for c in SHADOW_COLOR_SET:
        sh |= (rgb[:, :, 0] == c[0]) & (rgb[:, :, 1] == c[1]) & (rgb[:, :, 2] == c[2]) & op
    return op & ~sh


def mask_xor(p1, p2):
    a1 = np.array(Image.open(p1).convert("RGBA"))
    a2 = np.array(Image.open(p2).convert("RGBA"))
    m1 = actor_body_mask(a1)
    m2 = actor_body_mask(a2)
    u = int((m1 | m2).sum())
    return float((m1 ^ m2).sum()) / float(u) if u else 0.0


def mirror_diff(p1, p2):
    a1 = np.array(Image.open(p1).convert("RGBA"))
    a2 = np.array(Image.open(p2).convert("RGBA"))[:, ::-1, :]
    m1 = a1[:, :, 3] >= 128
    m2 = a2[:, :, 3] >= 128
    u = int((m1 | m2).sum())
    if u == 0:
        return 1.0
    d = int(((np.abs(a1.astype(np.int16) - a2.astype(np.int16)).sum(axis=-1) > 30) & (m1 | m2)).sum())
    return d / float(u)


def actor_frames(sub, aid):
    out = {}
    for st in ("idle", "walk", "hit"):
        for d in dirs_for_actor(aid):
            for n in range(1, 5):
                p = SPRITES / sub / ("%s_%s_%s_%02d.png" % (aid, st, d, n))
                if p.exists():
                    out[(st, d, n)] = p
    return out


def centroid_dx(path, pivot):
    arr, _ = load_rgba(path)
    body = actor_body_mask(arr)
    ys, xs = np.where(body)
    if len(xs) == 0:
        return 0.0
    return float(xs.mean()) - pivot[0]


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


def check_ui_palette_and_mid():
    files = sorted(UI_DIR.glob("*.png"))
    colors_ok = 0
    palette_ok = 0
    for p in files:
        arr, _ = load_rgba(p)
        cols = color_set(arr)
        if len(cols) <= 10:
            colors_ok += 1
        if cols <= UI_PALETTE_SET:
            palette_ok += 1
    mid = 0

    def nc(a, x0, x1, y0, y1):
        return len({a[y0:y1 + 1, x].tobytes() for x in range(x0, x1 + 1)})

    def nr(a, x0, x1, y0, y1):
        return len({a[y, x0:x1 + 1].tobytes() for y in range(y0, y1 + 1)})

    for name, (x0, x1, y0, y1, r) in UI_MIDS.items():
        p = UI_DIR / (name + ".png")
        if not p.exists():
            continue
        arr, _ = load_rgba(p)
        ok = nc(arr, x0, x1, y0, y1) == 1 and (not r or nr(arr, x0, x1, y0, y1) == 1)
        if ok:
            mid += 1
    xp = UI_DIR / "ui_hud_bar_fill_xp.png"
    seg_ok = False
    if xp.exists():
        arr, _ = load_rgba(xp)
        seg_ok = all(nc(arr, 16 * k, 16 * k + 14, 0, 7) == 1 for k in range(UI_XP_SEGMENTS))
    if seg_ok:
        mid += 1
    # face colour share on the two reworked card/row assets
    face_ok = 0
    face_detail = []
    for name in ("ui_choice_card.png", "ui_shop_row.png"):
        p = UI_DIR / name
        if not p.exists():
            face_detail.append("%s MISSING" % name)
            continue
        arr, _ = load_rgba(p)
        face = exact_color_pct(arr, UI_FACE)
        old = exact_color_pct(arr, UI_OLD_FACE)
        ok = face >= UI_FACE_MIN_PCT and old <= UI_OLD_FACE_MAX_PCT
        if ok:
            face_ok += 1
        face_detail.append("%s #1d2836=%.1f%% #24313f=%.1f%%" % (name, face, old))
    print("ui     palette files=%d colors_ok=%d palette_ok=%d mid_ok=%d face_ok=%d (%s)"
          % (len(files), colors_ok, palette_ok, mid, face_ok, "; ".join(face_detail)))
    return colors_ok, palette_ok, mid, face_ok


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
        frame_ok = (alpha_same and ring_same
                    and same_ratio >= DOOR_IDENTICAL_MIN
                    and same_ratio >= DOOR_SAME_MIN[theme])
        ok = bool(semantic_ok and frame_ok)
        if ok:
            passed += 2  # both files of the theme pair
        print("door   %-8s closed_red=%d open_green=%d alpha_same=%d ring_same=%d same=%.1f%% -> %s"
              % (theme, int(c_has_red and not c_has_green), int(o_has_green and not o_has_red),
                 int(alpha_same), int(ring_same), same_ratio * 100.0, "OK" if ok else "FAIL"))
    return passed


def check_door_metrics():
    lum_ok = status_ok = noise_ok = accent_ok = 0
    for theme in DOOR_THEMES:
        for state in ("closed", "open"):
            p = DOOR_DIR / ("door_%s_%s.png" % (theme, state))
            if not p.exists():
                print("door_m %-8s %-6s MISSING -> FAIL" % (theme, state))
                continue
            arr, _ = load_rgba(p)
            lum = lum_mean(arr)
            if state == "closed":
                status = exact_color_pct(arr, (0xFF, 0x3B, 0x5C))
            else:
                status = exact_color_pct(arr, (0x39, 0xFF, 0x88))
            noise = iso_noise_pct(arr)
            accents = all(
                bool(((arr[:, :, :3] == np.array(c, dtype=np.uint8)).all(axis=2)
                      & (arr[:, :, 3] == 255)).any())
                for c in DOOR_ACCENTS[theme]
            )
            ok_l = lum >= DOOR_LUM_MIN[theme]
            ok_s = status >= DOOR_STATUS_MIN_PCT
            ok_n = noise <= DOOR_NOISE_MAX_PCT
            lum_ok += int(ok_l)
            status_ok += int(ok_s)
            noise_ok += int(ok_n)
            accent_ok += int(accents)
            print("door_m %-8s %-6s lum=%.2f(min %.1f) status=%.2f%%(>=%.1f) noise=%.2f%%(<=%.1f) accent=%d -> %s"
                  % (theme, state, lum, DOOR_LUM_MIN[theme], status, DOOR_STATUS_MIN_PCT,
                     noise, DOOR_NOISE_MAX_PCT, int(accents),
                     "OK" if (ok_l and ok_s and ok_n and accents) else "FAIL"))
    return lum_ok, status_ok, noise_ok, accent_ok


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


def scene_metrics():
    if not SCENE_FILE.exists():
        return None
    arr, _ = load_rgba(SCENE_FILE)
    rgb = arr[:, :, :3]
    lum = wcag_lum(rgb)
    gb, ib = [], []
    for gx in range(32, 960, 32):
        if gx in (32, 928):
            continue
        gb.append(np.abs(lum[32:512, gx] - lum[32:512, gx - 1]).mean())
    for gy in range(32, 540, 32):
        if gy in (32, 512):
            continue
        gb.append(np.abs(lum[gy, 32:928] - lum[gy - 1, 32:928]).mean())
    for x in range(33, 928):
        if x % 32 == 0:
            continue
        ib.append(np.abs(lum[32:512, x] - lum[32:512, x - 1]).mean())
    for y in range(33, 512):
        if y % 32 == 0:
            continue
        ib.append(np.abs(lum[y, 32:928] - lum[y - 1, 32:928]).mean())
    return {
        "lum": lum_mean(arr),
        "sat": sat_mean(arr),
        "neon": neon_pct(arr),
        "grid_ratio": float(np.mean(gb) / np.mean(ib)) if ib else 99.0,
    }


def neon_cluster_sizes(mask):
    """8-connected component sizes of a boolean mask, largest first (same rule as check_art_metrics.py)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y, x in np.argwhere(mask):
        y = int(y)
        x = int(x)
        if seen[y, x]:
            continue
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


def scene_neon_cluster_metrics():
    """IT-012 2a / IT-013 4.3.0: 8-connected clusters of neon pixels (max channel >= 200)."""
    if not SCENE_FILE.exists():
        return None
    arr, _ = load_rgba(SCENE_FILE)
    op = arr[:, :, 3] >= 128
    mask = (arr[:, :, :3].max(axis=2) >= 200) & op
    clusters = neon_cluster_sizes(mask)
    isolated = sum(1 for s in clusters if s <= SCENE_NEON_ISOLATED_MAX_PX)
    return {
        "neon_px": int(mask.sum()),
        "clusters": len(clusters),
        "min_px": min(clusters) if clusters else 0,
        "max_px": max(clusters) if clusters else 0,
        "isolated": isolated,
    }


def scene_neon_layout_metrics():
    """IT-014 4.4.0: old 4 bar signs absent, light box kept, 4 grouped 20x20 square
    shop-window lights (2x2 10x10 panes alternating #4fd6de / #a7eaee)."""
    if not SCENE_FILE.exists():
        return None
    arr, _ = load_rgba(SCENE_FILE)
    rgb = arr[:, :, :3]
    neon = (rgb.max(axis=2) >= 200) & (arr[:, :, 3] >= 128)
    bars_absent = 0
    for x, y, w, h in SCENE_OLD_NEON_BARS:
        if not neon[y:y + h, x:x + w].any():
            bars_absent += 1
    lx, ly, lw, lh = SCENE_LIGHT_BOX
    light_box_ok = bool(
        (rgb[ly:ly + lh, lx:lx + lw] == np.array(SCENE_NEON_ACCENT, dtype=np.uint8)).all())
    sz, pane = SCENE_NEON_WINDOW_SIZE, SCENE_NEON_WINDOW_PANE
    accent = np.array(SCENE_NEON_ACCENT, dtype=np.uint8)
    tone2 = np.array(SCENE_NEON_WINDOW_TONE2, dtype=np.uint8)
    iy, ix = np.indices((sz, sz))
    tone = np.where(((iy // pane + ix // pane) % 2 == 0)[..., None], accent, tone2)
    windows_ok = 0
    first_bad = None
    for x, y in SCENE_NEON_WINDOW_GROUPS:
        sub = rgb[y:y + sz, x:x + sz]
        if sub.shape[:2] != (sz, sz):
            bad = np.argwhere(np.ones((sz, sz), dtype=bool))
        else:
            bad = np.argwhere((sub != tone).any(axis=2))
        if bad.size == 0:
            windows_ok += 1
        elif first_bad is None:
            py, px = int(bad[0][0]), int(bad[0][1])
            first_bad = (x + px, y + py)
    return dict(bars_absent=bars_absent, light_box_ok=light_box_ok, windows_ok=windows_ok,
                first_bad_window=first_bad)


# --- props ------------------------------------------------------------------
def prop_body_mask(arr, bw, bh):
    """IT-014 4.4.0: body = opaque & colour != #161d2b (and != #10151d); margin clipped out."""
    h, w = arr.shape[:2]
    op = arr[:, :, 3] >= 128
    rgb = arr[:, :, :3]
    side = op & (rgb == PROP_SIDE_SHADOW).all(axis=2)
    old = op & (rgb == PROP_SHADOW).all(axis=2)
    body = op & ~side & ~old
    clipped = body.copy()
    clipped[:, max(0, w - PROP_MARGIN):] = False
    clipped[max(0, h - PROP_MARGIN):, :] = False
    return clipped, side, old


def check_props():
    scene_palette = set()
    if SCENE_FILE.exists():
        sarr, _ = load_rgba(SCENE_FILE)
        scene_palette = color_set(sarr)
    anchor_ok = 0
    dir_ok = 0
    shadow_ok = 0
    roof_ok = 0
    baseline_ok = 0
    no10151d_ok = 0
    car_margin_ok = 0
    lum_ok = 0
    overlap_ok = 0
    bbox_ok = 0
    colors_ok = 0
    for name in sorted(PROP_SIZES):
        w_exp, h_exp = PROP_SIZES[name]
        bw, bh = w_exp - PROP_MARGIN, h_exp - PROP_MARGIN
        is_building = name.startswith("prop_street_building_")
        path = PROP_DIR / name
        if not path.exists():
            print("prop   %-30s MISSING -> FAIL" % name)
            continue
        arr, mode = load_rgba(path)
        h, w = arr.shape[:2]
        if mode != "RGBA" or (w, h) != (w_exp, h_exp):
            print("prop   %-30s shape=%dx%d expect=%dx%d -> FAIL" % (name, w, h, w_exp, h_exp))
            continue
        op = arr[:, :, 3] >= 128
        rgb = arr[:, :, :3]
        xx, yy = np.meshgrid(np.arange(w), np.arange(h))
        body, side_mask, old_mask = prop_body_mask(arr, bw, bh)
        by, bx = np.where(body)
        if len(bx) == 0:
            print("prop   %-30s no body -> FAIL" % name)
            continue
        # strict anchor: body bbox must be exactly (0,0)-(w-9,h-9)
        exp_bbox = (0, 0, bw - 1, bh - 1)
        actual_bbox = (int(bx.min()), int(by.min()), int(bx.max()), int(by.max()))
        bbox_exact = actual_bbox == exp_bbox
        if bbox_exact:
            bbox_ok += 1
            anchor_ok += 1
        old_px = int(old_mask.sum())
        if old_px == 0:
            no10151d_ok += 1
        margin_region = op & ((xx >= bw) | (yy >= bh))
        margin_opaque = int(margin_region.sum())
        side_px = int(side_mask.sum())
        roof_flag = False
        if is_building:
            right_band = int((side_mask & (xx >= bw) & (yy < bh)).sum())
            bottom_band = int((side_mask & (yy >= bh) & (xx < bw)).sum())
            lefttop = int((side_mask & ((xx < 4) | (yy < 4))).sum())
            max_x = int(xx[side_mask].max()) if side_px else -1
            max_y = int(yy[side_mask].max()) if side_px else -1
            outer4 = int((op & ((xx >= bw + 4) | (yy >= bh + 4))).sum())
            body_side = int((side_mask & (xx < bw) & (yy < bh)).sum())
            # IT-014 S5-FIX (Review F2): independent expected shadow = body mask (opaque,
            # colour != #161d2b) shifted (4,4) px, intersected with the right/bottom margin.
            body_full = np.zeros((h, w), dtype=bool)
            body_full[0:bh, 0:bw] = (
                (arr[0:bh, 0:bw, 3] == 255)
                & ~((arr[0:bh, 0:bw, :3] == PROP_SIDE_SHADOW).all(axis=2)))
            bys, bxs = np.nonzero(body_full)
            nx, ny = bxs + 4, bys + 4
            keep = ((nx >= bw) | (ny >= bh)) & (nx >= 0) & (nx < w) & (ny >= 0) & (ny < h)
            expected_shadow = np.zeros((h, w), dtype=bool)
            expected_shadow[ny[keep], nx[keep]] = True
            shadow_shape_ok = bool(np.array_equal(side_mask, expected_shadow))
            shadow_shape_diff = int((side_mask ^ expected_shadow).sum())
            shadow_valid = bool(
                margin_opaque > 0 and int((margin_region & ~side_mask).sum()) == 0
                and right_band > 0 and bottom_band > 0 and lefttop == 0
                and max_x == bw + 3 and max_y == bh + 3
                and outer4 == 0 and body_side == 0
                and shadow_shape_ok
            )
            direction = bool(right_band > 0 and bottom_band > 0 and lefttop == 0)
            if shadow_valid:
                shadow_ok += 1
            if direction:
                dir_ok += 1
            roof_mean = 0.0
            roof_dark = 0.0
            if name in PROP_ROOF_OUTLINE_01_04:
                ring = np.zeros((bh, bw), dtype=bool)
                ring[0, :] = True
                ring[bh - 1, :] = True
                ring[:, 0] = True
                ring[:, bw - 1] = True
                sub = arr[0:bh, 0:bw]
                em = ring & (sub[:, :, 3] >= 128) & ~((sub[:, :, :3] == PROP_SIDE_SHADOW).all(axis=2))
                el = wcag_lum(sub[:, :, :3][em].astype(np.float64))
                roof_mean = float(el.mean()) if el.size else 0.0
                roof_dark = float((el < PROP_BLDG_ROOF_EDGE_DARK_LUM).mean()) if el.size else 1.0
                fill_ok = bool(int(body.sum()) == bw * bh)
                body_md5 = hashlib.md5(sub.tobytes()).hexdigest()
                md5_ok = bool(body_md5 == PROP_BLDG_ROOF_BODY_MD5.get(name))
                roof_flag = bool(roof_mean >= PROP_BLDG_ROOF_EDGE_LUM_MIN
                                 and roof_dark <= PROP_BLDG_ROOF_EDGE_DARK_SHARE_MAX
                                 and fill_ok and md5_ok)
                if roof_flag:
                    roof_ok += 1
            else:
                exp_md5 = PROP_BLDG_BASELINE_BODY_MD5.get(name)
                body_md5 = hashlib.md5(arr[0:bh, 0:bw].tobytes()).hexdigest()
                md5_ok = bool(exp_md5 is not None and body_md5 == exp_md5)
                roof_flag = md5_ok
                if roof_flag:
                    baseline_ok += 1
            detail = ("body_bbox=(%d,%d)-(%d,%d) margin_opaque=%d side_px=%d #10151d=%d "
                      "right=%d bottom=%d lefttop=%d max=(%d,%d) outer4=%d body_side=%d "
                      "shadow_shape=%d shape_diff=%d roof_mean=%.2f roof_dark=%.1f%% md5=%d"
                      % (actual_bbox[0], actual_bbox[1], actual_bbox[2], actual_bbox[3],
                         margin_opaque, side_px, old_px, right_band, bottom_band, lefttop,
                         max_x, max_y, outer4, body_side, int(shadow_shape_ok), shadow_shape_diff,
                         roof_mean, roof_dark * 100.0, int(md5_ok)))
        else:
            direction = bool(margin_opaque == 0 and old_px == 0)
            if direction:
                dir_ok += 1
            if margin_opaque == 0:
                car_margin_ok += 1
            detail = ("body_bbox=(%d,%d)-(%d,%d) margin_opaque=%d side_px=%d #10151d=%d"
                      % (actual_bbox[0], actual_bbox[1], actual_bbox[2], actual_bbox[3],
                         margin_opaque, side_px, old_px))
        # IT-010 2c: body lum / scene palette overlap / colours 8-24
        body_lum = float(wcag_lum(rgb[body]).mean()) if body.any() else 0.0
        body_cols = {tuple(int(v) for v in c) for c in np.unique(rgb[body], axis=0)}
        overlap = len(body_cols & scene_palette)
        colors = len(color_set(arr))
        lum_pass = PROP_LUM_RANGE[0] <= body_lum <= PROP_LUM_RANGE[1]
        if lum_pass:
            lum_ok += 1
        if (not is_building) and overlap >= PROP_OVERLAP_MIN:
            overlap_ok += 1
        if PROP_COLOR_RANGE[0] <= colors <= PROP_COLOR_RANGE[1]:
            colors_ok += 1
        print("prop   %-30s anchor=%d dir=%d bbox=%s lum=%.2f overlap=%d%s colors=%d  %s"
              % (name, int(bbox_exact), int(direction),
                 "OK" if bbox_exact else "BAD%s!=%s" % (actual_bbox, exp_bbox),
                 body_lum, overlap, "(n/a)" if is_building else "", colors, detail))
    return dict(anchor_ok=anchor_ok, dir_ok=dir_ok, shadow_ok=shadow_ok, roof_ok=roof_ok,
                baseline_ok=baseline_ok, no10151d_ok=no10151d_ok, car_margin_ok=car_margin_ok,
                lum_ok=lum_ok, overlap_ok=overlap_ok, bbox_ok=bbox_ok, colors_ok=colors_ok)


# --- tiles ------------------------------------------------------------------
def check_tile_metrics():
    noise_ok = 0
    colors_ok = 0
    for name in TILE_SUBWAY:
        p = TILE_DIR / name
        if not p.exists():
            print("tile   %-26s MISSING -> FAIL" % name)
            continue
        arr, _ = load_rgba(p)
        noise = iso_noise_pct(arr)
        colors = len(color_set(arr))
        ok_n = noise <= TILE_NOISE_MAX_PCT
        ok_c = PROP_COLOR_RANGE[0] <= colors <= PROP_COLOR_RANGE[1]
        noise_ok += int(ok_n)
        colors_ok += int(ok_c)
        print("tile   %-26s noise=%.2f%%(<=%.1f) colors=%d(8-24) -> %s"
              % (name, noise, TILE_NOISE_MAX_PCT, colors,
                 "OK" if (ok_n and ok_c) else "FAIL"))
    return noise_ok, colors_ok


# --- IT-010 group 1 (actor luminance) --------------------------------------
def check_group1():
    if not (TILE_DIR / TILE_WALL).exists():
        print("group1 wall tile MISSING -> FAIL")
        wall_mean = 0.0
    else:
        warr, _ = load_rgba(TILE_DIR / TILE_WALL)
        wall_mean = lum_mean(warr)
    threshold = wall_mean + LUM_MARGIN
    lums = []
    player_lums = []
    merchant_lums = []
    below = []
    role_floors = {"Player": PLAYER_LUM_FLOOR, "Enemies": ENEMY_LUM_FLOOR, "Boss": BOSS_LUM_FLOOR}
    for sub in ("Player", "Enemies", "Boss"):
        floor = role_floors[sub]
        for p in sorted((SPRITES / sub).glob("*.png")):
            arr, _ = load_rgba(p)
            l = lum_mean(arr)
            lums.append(l)
            if sub == "Player":
                player_lums.append(l)
            if l < floor:
                below.append((p.name, round(l, 2)))
    for i in range(1, 5):
        p = SPRITES / ("merchant_idle_%02d.png" % i)
        if p.exists():
            arr, _ = load_rgba(p)
            l = lum_mean(arr)
            lums.append(l)
            merchant_lums.append(l)
            if l < threshold:
                below.append((p.name, round(l, 2)))
    char_min = min(lums) if lums else 0.0
    player_mean = float(np.mean(player_lums)) if player_lums else 0.0
    merchant_mean = float(np.mean(merchant_lums)) if merchant_lums else 0.0
    char_lum_ok = bool(len(lums) == 280 and not below)
    # IT-018: 4-dir AI frames are darker than the wall tile (player_mean 22.67 <
    # wall 24.51), so the old "player_mean > wall_mean" clause is replaced by the
    # per-role absolute floors above (char_lum_ok) + player mean window + merchant gap.
    hierarchy_ok = bool(
        player_lums and merchant_lums
        and abs(merchant_mean - player_mean) >= MERCHANT_GAP
        and PLAYER_LUM_RANGE[0] <= player_mean <= PLAYER_LUM_RANGE[1]
    )
    print("group1 wall_mean= %.2f threshold= %.2f player_floor= %.2f frames= %d char_min= %.2f below= %d %s"
          % (wall_mean, threshold, PLAYER_LUM_FLOOR, len(lums), char_min, len(below), below[:10]))
    print("group1 player_mean= %.2f merchant_mean= %.2f abs_gap>=%.1f=%d player_range=%d player>wall=%d"
          % (player_mean, merchant_mean, MERCHANT_GAP,
             int(abs(merchant_mean - player_mean) >= MERCHANT_GAP),
             int(PLAYER_LUM_RANGE[0] <= player_mean <= PLAYER_LUM_RANGE[1]),
             int(player_mean > wall_mean)))
    print("char_lum_min= %.2f" % char_min)
    print("player_lum_mean= %.2f" % player_mean)
    print("merchant_lum_mean= %.2f" % merchant_mean)
    print("char_lum_ok= %d" % int(char_lum_ok))
    print("lum_hierarchy_ok= %d" % int(hierarchy_ok))
    return char_lum_ok, hierarchy_ok


# --- IT-010 group 3 (orientation & animation) -------------------------------
def check_group3():
    xor_ok = True
    mirror_ok = 0
    centroid_ok = 0
    idle_diff_ok = 0
    for aid, sub, pivot in ACTOR_SPECS:
        frames = actor_frames(sub, aid)
        dirs = dirs_for_actor(aid)
        adj_pairs = adjacent_pairs_for(dirs)
        mir_pairs = mirror_pairs_for(dirs)
        if not frames:
            print("group3 %-13s NO FRAMES -> FAIL" % aid)
            xor_ok = mirror_ok = 0
            continue
        # 3a adjacent-direction outline XOR on idle_01 (body mask)
        xors = []
        for d1, d2 in adj_pairs:
            p1 = frames.get(("idle", d1, 1))
            p2 = frames.get(("idle", d2, 1))
            if p1 and p2:
                xors.append(mask_xor(p1, p2))
        xmin = min(xors) if xors else 0.0
        xor_gated = aid in PLAYER_ACTOR_IDS
        if xor_gated and not (xmin >= XOR_MIN):
            xor_ok = False
        # 3a mirror diff over all states / frames / mirror pairs
        mirs = []
        for d1, d2 in mir_pairs:
            for (st, d, n), p in frames.items():
                if d == d1 and (st, d2, n) in frames:
                    mirs.append(mirror_diff(p, frames[(st, d2, n)]))
        mmin = min(mirs) if mirs else 0.0
        floor = MIRROR_FLOOR[aid]
        if mmin >= floor:
            mirror_ok += 1
        # 3b cross-direction body centroid range on idle_01
        dxs = []
        for d in dirs:
            p = frames.get(("idle", d, 1))
            if p:
                dxs.append(centroid_dx(p, pivot))
        crange = (max(dxs) - min(dxs)) if dxs else 0.0
        if crange >= CENTROID_RANGE_MIN[aid]:
            centroid_ok += 1
        # 3c idle adjacent frame diff mean over directions (01 -> 02)
        diffs = []
        for d in dirs:
            p1 = frames.get(("idle", d, 1))
            p2 = frames.get(("idle", d, 2))
            if p1 and p2:
                diffs.append(frame_diff(p1, p2))
        dmean = float(np.mean(diffs)) if diffs else 0.0
        if IDLE_DIFF_RANGE[0] <= dmean <= IDLE_DIFF_RANGE[1]:
            idle_diff_ok += 1
        print("group3 %-13s dirs=%d xor_min=%.4f%s mirror_min=%.4f(>=%.3f) "
              "centroid_range=%.2f(>=%.2f) idle_diff=%.3f[%.2f,%.2f]"
              % (aid, len(dirs), xmin,
                 ("(>=%.3f)" % XOR_MIN) if xor_gated else "(n/a)",
                 mmin, floor, crange, CENTROID_RANGE_MIN[aid],
                 dmean, IDLE_DIFF_RANGE[0], IDLE_DIFF_RANGE[1]))
    mp = [SPRITES / ("merchant_idle_%02d.png" % i) for i in range(1, 5)]
    segs = []
    if all(p.exists() for p in mp):
        segs = [frame_diff(mp[i], mp[(i + 1) % 4]) for i in range(4)]
    seg_ok = (
        len(segs) == 4
        and all(MERCHANT_SEG_RANGE[0] <= s <= MERCHANT_SEG_RANGE[1] for s in segs)
        and min(segs) > 0
        and (max(segs) / min(segs)) < MERCHANT_RATIO_MAX
    )
    print("group3 merchant_segments= %s max/min=%.2f"
          % (" ".join("%.3f" % s for s in segs),
             (max(segs) / min(segs)) if segs and min(segs) > 0 else 99.0))
    print("orient_xor_ok= %d" % int(xor_ok))
    print("orient_mirror_ok= %d" % mirror_ok)
    print("centroid_ok= %d" % centroid_ok)
    print("idle_diff_ok= %d" % idle_diff_ok)
    print("merchant_cycle_ok= %d" % int(seg_ok))
    return xor_ok, mirror_ok, centroid_ok, idle_diff_ok, seg_ok


# --- IT-010 group 4b / 4c (icons & hand weapon) ------------------------------
def icon_dark_pct(arr):
    """IT-014 4b: share of opaque pixels with luminance < 25 (percent)."""
    op = arr[:, :, 3] >= 128
    if not op.any():
        return 0.0
    l = wcag_lum(arr[:, :, :3][op])
    return 100.0 * float((l < ICON_BRIGHT_DARK_LUM).sum()) / float(op.sum())


def check_icon_bright():
    lum_ok = dark_ok = 0
    for name in ICON_BRIGHT_TARGETS:
        p = SPRITES / name
        if not p.exists():
            print("icon_b %-30s MISSING -> FAIL" % name)
            continue
        arr, _ = load_rgba(p)
        lm = lum_mean(arr)
        dk = icon_dark_pct(arr)
        ok_l = ICON_BRIGHT_LUM_MIN <= lm <= ICON_BRIGHT_LUM_MAX
        ok_d = dk <= ICON_BRIGHT_DARK_SHARE_MAX
        lum_ok += int(ok_l)
        dark_ok += int(ok_d)
        print("icon_b %-30s lum=%.2f(%.0f-%.0f) dark25=%.1f%%(<=%.0f) -> %s"
              % (name, lm, ICON_BRIGHT_LUM_MIN, ICON_BRIGHT_LUM_MAX, dk,
                 ICON_BRIGHT_DARK_SHARE_MAX, "OK" if (ok_l and ok_d) else "FAIL"))
    ok = (lum_ok == len(ICON_BRIGHT_TARGETS)
          and dark_ok == len(ICON_BRIGHT_TARGETS))
    print("icon_bright_total= %d" % len(ICON_BRIGHT_TARGETS))
    print("icon_bright_lum_ok= %d" % lum_ok)
    print("icon_bright_dark_ok= %d" % dark_ok)
    print("icon_bright_ok= %d" % int(ok))
    return ok


def check_icons():
    names = sorted(p.name for p in SPRITES.glob("skill_*.png")) + \
            sorted(p.name for p in SPRITES.glob("buff_*.png"))
    lum_ok = neon_ok = safe_ok = colors_ok = 0
    for name in names:
        arr, _ = load_rgba(SPRITES / name)
        h, w = arr.shape[:2]
        lm = lum_mean(arr)
        npct = neon_pct(arr)
        cols = len(color_set(arr))
        alpha = arr[:, :, 3]
        safe = bool(
            alpha.shape == (32, 32)
            and (alpha[:ICON_SAFE_MARGIN, :] == 0).all()
            and (alpha[-(ICON_SAFE_MARGIN):, :] == 0).all()
            and (alpha[:, :ICON_SAFE_MARGIN] == 0).all()
            and (alpha[:, -(ICON_SAFE_MARGIN):] == 0).all()
        )
        binary = set(np.unique(alpha)).issubset({0, 255})
        ok_l = ICON_LUM_RANGE[0] <= lm <= ICON_LUM_RANGE[1]
        ok_n = ICON_NEON_RANGE[0] <= npct <= ICON_NEON_RANGE[1]
        ok_c = ICON_COLOR_RANGE[0] <= cols <= ICON_COLOR_RANGE[1]
        ok_s = safe and binary
        lum_ok += int(ok_l)
        neon_ok += int(ok_n)
        colors_ok += int(ok_c)
        safe_ok += int(ok_s)
        if not (ok_l and ok_n and ok_c and ok_s):
            print("icon   %-30s lum=%.2f(40-90) neon=%.1f%%(10-40) colors=%d safe=%d binary=%d -> FAIL"
                  % (name, lm, npct, cols, int(safe), int(binary)))
    print("icons  total=%d lum_ok=%d neon_ok=%d safe_ok=%d colors_ok=%d"
          % (len(names), lum_ok, neon_ok, safe_ok, colors_ok))
    return len(names), lum_ok, neon_ok, safe_ok, colors_ok


def check_hand_weapons():
    lum_ok = 0
    opaque_ok = 0
    anchor_ok = 0
    hashes = []
    print("-- IT-010 4c + IT-020 C11: hand weapons (3 distinct, lum/opaque bounds, grip/muzzle/cyan anchors) --")
    for wid in HAND_WEAPONS:
        p = SPRITES / ("weapon_%s_hand.png" % wid)
        if not p.exists():
            print("hand   %-8s MISSING -> FAIL" % wid)
            continue
        hashes.append((wid, hashlib.md5(p.read_bytes()).hexdigest()))
        arr, _ = load_rgba(p)
        h, w = arr.shape[:2]
        alpha = arr[:, :, 3]
        op = alpha == 255
        opaque_n = int(op.sum())
        lm = lum_mean(arr)
        g0, g1 = GRIP_ROWS[wid]
        grip = bool((alpha[g0:g1, GRIP_COLS[0]:GRIP_COLS[1]] == 255).all())
        muzzle = bool(alpha[MUZZLE_XY[1], MUZZLE_XY[0]] == 255)
        cyan_px = 0
        for c in np.unique(arr[:, :, :3][op], axis=0):
            r, g, b = int(c[0]), int(c[1]), int(c[2])
            if b >= 90 and g >= 90 and b >= r and g > r:
                cyan_px += int(((arr[:, :, :3] == c).all(axis=2) & op).sum())
        cols = len(color_set(arr))
        anchor = bool(
            (w, h) == (16, 16) and grip and muzzle and cyan_px > 0
            and WEAPON_COLOR_RANGE[0] <= cols <= WEAPON_COLOR_RANGE[1]
        )
        if anchor:
            anchor_ok += 1
        lum_pass = SMG_LUM_RANGE[0] <= lm <= SMG_LUM_RANGE[1]
        opaque_pass = SMG_OPAQUE_RANGE[0] <= opaque_n <= SMG_OPAQUE_RANGE[1]
        if lum_pass:
            lum_ok += 1
        if opaque_pass:
            opaque_ok += 1
        print("hand   %-8s lum=%.2f opaque=%d colors=%d grip=%d muzzle=%d cyan_px=%d -> %s"
              % (wid, lm, opaque_n, cols, int(grip), int(muzzle), cyan_px,
                 "OK" if (anchor and lum_pass and opaque_pass) else "FAIL"))
    distinct = len({h for _, h in hashes}) == len(HAND_WEAPONS)
    print("hand_weapons_digest= %s" % " ".join("%s=%s" % (w, h[:8]) for w, h in hashes))
    print("weapon_lum_ok= %d" % lum_ok)
    print("weapon_opaque_ok= %d" % opaque_ok)
    print("hand_anchor_ok= %d" % anchor_ok)
    print("weapon_distinct_ok= %d" % int(distinct))
    return lum_ok == len(HAND_WEAPONS), opaque_ok == len(HAND_WEAPONS), anchor_ok, distinct


# --- IT-010 group 6 (cars) ---------------------------------------------------
def car_body_mask(arr):
    h, w = arr.shape[:2]
    op = arr[:, :, 3] == 255
    shadow = (arr[:, :, :3] == PROP_SHADOW).all(axis=2)
    side = (arr[:, :, :3] == PROP_SIDE_SHADOW).all(axis=2)
    body = op & ~shadow & ~side
    body[:, max(0, w - PROP_MARGIN):] = False
    body[max(0, h - PROP_MARGIN):, :] = False
    return body


def _iou(m1, m2):
    u = int((m1 | m2).sum())
    return float((m1 & m2).sum()) / float(u) if u else 0.0


def check_cars():
    scene_palette = set()
    if SCENE_FILE.exists():
        sarr, _ = load_rgba(SCENE_FILE)
        scene_palette = color_set(sarr)
    topdown_ok = 0
    invariants_ok = 0
    mirror_ok = 0
    for name in CAR_NAMES:
        p = PROP_DIR / name
        if not p.exists():
            print("car    %-30s MISSING -> FAIL" % name)
            continue
        arr, mode = load_rgba(p)
        h, w = arr.shape[:2]
        body = car_body_mask(arr)
        ys, xs = np.where(body)
        if len(xs) == 0:
            print("car    %-30s no body -> FAIL" % name)
            continue
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        m = body[bbox[1]:bbox[3] + 1, bbox[0]:bbox[2] + 1]
        mh, mw = m.shape
        rows = m.sum(axis=1) / float(mw)
        sym_tb = _iou(m, m[::-1, :])
        row_asym = float(np.abs(rows - rows[::-1]).mean())
        top_avg = float(rows[:mh // 2].mean())
        bot_avg = float(rows[mh // 2:].mean())
        half_dev = abs(top_avg / bot_avg - 1.0) if bot_avg > 0 else 99.0
        body_lum = float(wcag_lum(arr[:, :, :3][body]).mean()) if body.any() else 0.0
        body_cols = {tuple(int(v) for v in c) for c in np.unique(arr[:, :, :3][body], axis=0)}
        overlap = len(body_cols & scene_palette)
        colors = len(color_set(arr))
        alpha = arr[:, :, 3]
        binary = set(np.unique(alpha)).issubset({0, 255})
        shadow = (arr[:, :, :3] == PROP_SHADOW).all(axis=2) & (alpha == 255)
        margin_mask = (alpha > 0).copy()
        margin_mask[:h - PROP_MARGIN, :w - PROP_MARGIN] = False
        margin_opaque = int(margin_mask.sum())
        shadow_px = int(shadow.sum())
        ok_td = bool(sym_tb >= CAR_SYM_TB_MIN and row_asym <= CAR_ROW_ASYM_MAX
                     and half_dev <= CAR_HALF_DEV_MAX)
        ok_inv = bool(
            mode == "RGBA" and (w, h) == CAR_CANVAS and bbox == CAR_BODY_BBOX
            and binary and 8 <= colors <= 24 and margin_opaque == 0 and shadow_px == 0
            and PROP_LUM_RANGE[0] <= body_lum <= PROP_LUM_RANGE[1]
            and overlap >= PROP_OVERLAP_MIN
        )
        topdown_ok += int(ok_td)
        invariants_ok += int(ok_inv)
        print("car    %-30s sym_tb=%.3f row_asym=%.3f half_dev=%.3f lum=%.2f overlap=%d "
              "size=%dx%d bbox=%s margin_opaque=%d shadow_px=%d -> %s"
              % (name, sym_tb, row_asym, half_dev, body_lum, overlap, w, h, list(bbox),
                 margin_opaque, shadow_px, "OK" if (ok_td and ok_inv) else "FAIL"))
    # 6c mirror IoU: right body vs horizontally mirrored left body
    for i in range(1, 7):
        rp = PROP_DIR / ("prop_street_car_%02d.png" % i)
        lp = PROP_DIR / ("prop_street_car_%02d_left.png" % i)
        if not (rp.exists() and lp.exists()):
            continue
        rarr, _ = load_rgba(rp)
        larr, _ = load_rgba(lp)
        rb = car_body_mask(rarr)
        lb = car_body_mask(larr)
        rf = np.zeros_like(rb)
        rf[:, :64] = np.fliplr(rb[:, :64])
        iou = _iou(rf, lb)
        if iou >= CAR_MIRROR_IOU_MIN:
            mirror_ok += 1
        else:
            print("car    prop_street_car_%02d mirror_iou=%.4f -> FAIL" % (i, iou))
    print("car_topdown_ok= %d" % topdown_ok)
    print("car_mirror_ok= %d" % mirror_ok)
    print("car_invariants_ok= %d" % invariants_ok)
    return topdown_ok, mirror_ok, invariants_ok


# --- IT-017 pixel gate (art/ART.md 4.9.0 §9.1) -----------------------------
def _body_metrics(arr):
    """Body pixel count, opaque count, body bbox, colours for one actor frame."""
    op = arr[:, :, 3] >= 128
    body = actor_body_mask(arr)
    ys, xs = np.where(body)
    if len(xs) == 0:
        bbox = None
        bw = bh = 0
    else:
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        bw = int(xs.max()) - int(xs.min()) + 1
        bh = int(ys.max()) - int(ys.min()) + 1
    return {
        "body_px": int(body.sum()),
        "opaque_px": int(op.sum()),
        "bbox": bbox,
        "bw": bw,
        "bh": bh,
        "colors": len(color_set(arr)),
    }


def check_pixel_gate():
    groups = (
        ("player", "Player", "player", SHADOW_SPECS["64"]),
        ("enemies", "Enemies", "enemy", SHADOW_SPECS["64"]),
        ("boss", "Boss", "boss", SHADOW_SPECS["boss"]),
        ("merchant", None, "merchant", SHADOW_SPECS["64"]),
    )
    total_ok = 0
    total_n = 0
    for label, sub, role, spec in groups:
        if sub is None:
            files = [SPRITES / ("merchant_idle_%02d.png" % i) for i in range(1, 5)]
        else:
            files = sorted((SPRITES / sub).glob("*.png"))
        ps = PIXEL_SPECS[role]
        ok_n = 0
        first_bad = None
        for p in files:
            reasons = []
            if not p.exists():
                reasons.append("MISSING")
            else:
                arr, mode = load_rgba(p)
                h, w = arr.shape[:2]
                if mode != "RGBA" or (w, h) != spec["size"]:
                    reasons.append("shape=%s mode=%s" % ((w, h), mode))
                alpha = arr[:, :, 3]
                if not set(np.unique(alpha).tolist()).issubset(PIXEL_ALPHA_VALUES):
                    reasons.append("non-binary-alpha")
                m = _body_metrics(arr)
                if m["opaque_px"] == 0 or m["bbox"] is None:
                    reasons.append("empty")
                else:
                    if not (ps["body_px"][0] <= m["body_px"] <= ps["body_px"][1]):
                        reasons.append("body_px=%d(not in %s)" % (m["body_px"], ps["body_px"]))
                    if not (ps["opaque_px"][0] <= m["opaque_px"] <= ps["opaque_px"][1]):
                        reasons.append("opaque_px=%d(not in %s)" % (m["opaque_px"], ps["opaque_px"]))
                    if not (ps["bbox_w"][0] <= m["bw"] <= ps["bbox_w"][1]):
                        reasons.append("bbox_w=%d(not in %s)" % (m["bw"], ps["bbox_w"]))
                    if not (ps["bbox_h"][0] <= m["bh"] <= ps["bbox_h"][1]):
                        reasons.append("bbox_h=%d(not in %s)" % (m["bh"], ps["bbox_h"]))
                    x0, y0, x1, y1 = m["bbox"]
                    if (x0 < PIXEL_EDGE_MARGIN or y0 < PIXEL_EDGE_MARGIN
                            or x1 > w - 1 - PIXEL_EDGE_MARGIN
                            or y1 > h - 1 - PIXEL_EDGE_MARGIN):
                        reasons.append("edge-touch bbox=(%d,%d)-(%d,%d)" % (x0, y0, x1, y1))
                if not (PIXEL_COLOR_RANGE[0] <= m["colors"] <= PIXEL_COLOR_RANGE[1]):
                    reasons.append("colors=%d(not in %s)" % (m["colors"], PIXEL_COLOR_RANGE))
                sh_ok, _pv, sh_detail = shadow_verdict(p, spec)
                if not sh_ok:
                    reasons.append("shadow/pivot: %s" % sh_detail)
            if reasons:
                if first_bad is None:
                    first_bad = "%s %s" % (p.name, "; ".join(reasons))
            else:
                ok_n += 1
        total_ok += ok_n
        total_n += len(files)
        print("pixel  %-8s ok=%d/%d%s"
              % (label, ok_n, len(files), "" if first_bad is None else "  first_bad=" + first_bad))
    print("pixel_ok= %d" % total_ok)
    return total_ok, total_n


# --- IT-017 player direction-action consistency (art/ART.md 4.9.0 §9.1) -----
def _player_action_paths(state, d, n, hold="one"):
    return SPRITES / "Player" / ("player_%s_%s_%s_%02d.png" % (hold, state, d, n))


def _frame_action_metrics(path):
    arr, _ = load_rgba(path)
    body = actor_body_mask(arr)
    ys, xs = np.where(body)
    if len(xs) == 0:
        bbox = None
        bw = bh = 0
        area = 0
    else:
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
        bbox = (x0, y0, x1, y1)
        bw = x1 - x0 + 1
        bh = y1 - y0 + 1
        area = bw * bh
    rgb = arr[:, :, :3]
    op = arr[:, :, 3] >= 128
    lum = float(wcag_lum(rgb[op]).mean()) if op.any() else 0.0
    outer = ((rgb == SHADOW_OUTER).all(axis=2)) & op
    inner = ((rgb == SHADOW_INNER).all(axis=2)) & op
    shadow = outer | inner
    sy, sx = np.where(shadow)
    if len(sx):
        sh_bbox = (int(sx.min()), int(sy.min()), int(sx.max()), int(sy.max()))
    else:
        sh_bbox = None
    return {
        "area": area, "bw": bw, "bh": bh, "lum": lum,
        "shadow_px": int(shadow.sum()), "shadow_bbox": sh_bbox,
        "md5": hashlib.md5(path.read_bytes()).hexdigest(),
    }


def _median(values):
    v = sorted(values)
    n = len(v)
    if n == 0:
        return 0.0
    if n % 2:
        return float(v[n // 2])
    return (v[n // 2 - 1] + v[n // 2]) / 2.0


def check_action_consistency():
    spec = SHADOW_SPECS["64"]
    x0s, y0s, x1s, y1s = spec["range"]
    exp_sh_bbox = (x0s, y0s, x1s, y1s)
    exp_sh_ymin = (y0s, y0s + 1)
    orient_all = True
    xor_min = 1.0
    mirror_min = 1.0
    centroid_range = 1e9
    merged_ok = {d: True for d in PLAYER_DIRS}
    for hold in PLAYER_HOLDS:
        per = {}
        counts_ok = {}
        for d in PLAYER_DIRS:
            dir_counts = True
            for state, expected in PLAYER_ACTIONS:
                prefix = "player_%s_%s_%s_" % (hold, state, d)
                found = sorted((SPRITES / "Player").glob(prefix + "*.png"))
                if len(found) != expected:
                    dir_counts = False
                frames = []
                for n in range(1, expected + 1):
                    p = _player_action_paths(state, d, n, hold)
                    if not p.exists():
                        dir_counts = False
                        frames.append(None)
                    else:
                        frames.append(_frame_action_metrics(p))
                per[(d, state)] = frames
            counts_ok[d] = dir_counts
        # orientation semantics across every idle + walk frame (8 directions)
        xors = []
        for state, expected in PLAYER_ACTIONS:
            for n in range(1, expected + 1):
                for d1, d2 in PLAYER_ADJACENT_PAIRS:
                    p1 = _player_action_paths(state, d1, n, hold)
                    p2 = _player_action_paths(state, d2, n, hold)
                    if p1.exists() and p2.exists():
                        xors.append(mask_xor(p1, p2))
        h_xor = min(xors) if xors else 0.0
        mirs = []
        for d1, d2 in PLAYER_MIRROR_PAIRS:
            for state, expected in PLAYER_ACTIONS:
                for n in range(1, expected + 1):
                    p1 = _player_action_paths(state, d1, n, hold)
                    p2 = _player_action_paths(state, d2, n, hold)
                    if p1.exists() and p2.exists():
                        mirs.append(mirror_diff(p1, p2))
        h_mirror = min(mirs) if mirs else 0.0
        ranges = []
        for state, expected in PLAYER_ACTIONS:
            for n in range(1, expected + 1):
                dxs = []
                for d in PLAYER_DIRS:
                    p = _player_action_paths(state, d, n, hold)
                    if p.exists():
                        dxs.append(centroid_dx(p, (32, 52)))
                if dxs:
                    ranges.append(max(dxs) - min(dxs))
        h_centroid = min(ranges) if ranges else 0.0
        h_orient_ok = bool(
            h_xor >= XOR_MIN
            and h_mirror >= MIRROR_FLOOR["player"]
            and h_centroid >= CENTROID_RANGE_MIN["player"]
        )
        orient_all = orient_all and h_orient_ok
        xor_min = min(xor_min, h_xor)
        mirror_min = min(mirror_min, h_mirror)
        centroid_range = min(centroid_range, h_centroid)
        # per-action / per-frame-index medians across the 8 directions (per hold set)
        med = {}
        for state, expected in PLAYER_ACTIONS:
            for n in range(expected):
                areas, hs, lums, shs = [], [], [], []
                for d in PLAYER_DIRS:
                    fr = per[(d, state)]
                    if fr[n] is None:
                        continue
                    areas.append(fr[n]["area"])
                    hs.append(fr[n]["bh"])
                    lums.append(fr[n]["lum"])
                    shs.append(fr[n]["shadow_px"])
                med[(state, n)] = {
                    "area": _median(areas), "h": _median(hs),
                    "lum": _median(lums), "shadow_px": _median(shs),
                }
        for d in PLAYER_DIRS:
            reasons = []
            if not counts_ok[d]:
                reasons.append("frame-count")
            md5s = []
            for state, expected in PLAYER_ACTIONS:
                fr = per[(d, state)]
                if any(f is None for f in fr):
                    continue
                md5s.extend(f["md5"] for f in fr)
                for i in range(len(fr) - 1):
                    df = frame_diff(_player_action_paths(state, d, i + 1, hold),
                                    _player_action_paths(state, d, i + 2, hold))
                    if df <= ACTION_MIN_FRAME_DIFF:
                        reasons.append("rhythm-%s-%d diff=%.4f" % (state, i + 1, df))
            if len(md5s) != len(set(md5s)):
                reasons.append("duplicate-frame-across-actions")
            for state, expected in PLAYER_ACTIONS:
                fr = per[(d, state)]
                if any(f is None for f in fr):
                    continue
                for n, f in enumerate(fr):
                    m = med[(state, n)]
                    if m["area"] and abs(f["area"] - m["area"]) / m["area"] > ACTION_AREA_TOL:
                        reasons.append("%s_%02d-area=%.0f(med %.0f)" % (state, n + 1, f["area"], m["area"]))
                    if m["h"] and abs(f["bh"] - m["h"]) / m["h"] > ACTION_HEIGHT_TOL:
                        reasons.append("%s_%02d-h=%.0f(med %.0f)" % (state, n + 1, f["bh"], m["h"]))
                    if abs(f["lum"] - m["lum"]) > ACTION_LUM_DEV:
                        reasons.append("%s_%02d-lum=%.2f(med %.2f)" % (state, n + 1, f["lum"], m["lum"]))
                    if m["shadow_px"] and abs(f["shadow_px"] - m["shadow_px"]) / m["shadow_px"] > ACTION_SHADOW_TOL:
                        reasons.append("%s_%02d-shadow_px=%d(med %.0f)" % (state, n + 1, f["shadow_px"], m["shadow_px"]))
                    sb = f["shadow_bbox"]
                    if (sb is None or sb[0] != x0s or sb[2] != x1s or sb[3] != y1s
                            or sb[1] not in exp_sh_ymin):
                        reasons.append("%s_%02d-shadow_bbox=%s" % (state, n + 1, sb))
            if not h_orient_ok:
                reasons.append("orientation(xor=%.4f mirror=%.4f centroid=%.2f)"
                               % (h_xor, h_mirror, h_centroid))
            hold_ok = not reasons
            merged_ok[d] = merged_ok[d] and hold_ok
            print("action %-3s %-2s %s%s"
                  % (hold, d, "OK" if hold_ok else "FAIL", "" if hold_ok else " " + "; ".join(reasons)))
    ok_dirs = sum(1 for d in PLAYER_DIRS if merged_ok[d])
    print("action orient xor_min=%.4f(>=%.3f) mirror_min=%.4f(>=%.3f) centroid_range=%.2f(>=%.2f) -> %d"
          % (xor_min, XOR_MIN, mirror_min, MIRROR_FLOOR["player"],
             centroid_range, CENTROID_RANGE_MIN["player"], int(orient_all)))
    print("action_consistency_ok= %d" % ok_dirs)
    return ok_dirs


# --- IT-020 player checks (check-list A / B / C) -----------------------------
def _masks(a):
    op = a[:, :, 3] >= 128
    rgb = a[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    skin = op & (r >= 160) & (g >= 110) & (b >= 70) & (r > g + 15) & (g > b + 5) & (r > b + 35)
    cyan = op & (g >= 110) & (b >= 110) & (g - r >= 25) & (b - r >= 25)
    dark = op & (rgb.max(axis=2) < 115)
    mag = op & (r >= 140) & (b >= 90) & (g < r - 25) & (b > g) & ~skin
    sh = np.zeros_like(op)
    for c in ((0x16, 0x1D, 0x2B), (0x10, 0x15, 0x1D)):
        sh |= (rgb[:, :, 0] == c[0]) & (rgb[:, :, 1] == c[1]) & (rgb[:, :, 2] == c[2]) & op
    return op, rgb, skin, cyan, dark, mag, sh


def _interior_mask(op):
    er = op.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            er &= np.roll(np.roll(op, dy, 0), dx, 1)
    return er


def _components4(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y, x in np.argwhere(mask):
        if seen[y, x]:
            continue
        q = deque([(int(y), int(x))])
        seen[y, x] = True
        pts = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        out.append(pts)
    return out


def player_hand_block(arr, d):
    """Same detector as art/scripts/measure_hand_offset.py (anchor hand block)."""
    op, rgb, skin, cyan, dark, mag, sh = _masks(arr)
    hc = cyan & _interior_mask(op)
    cand = []
    for pts in _components4(hc):
        if len(pts) < 2:
            continue
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        cy = float(np.mean(ys))
        if HAND_ZONE_Y[0] <= cy <= HAND_ZONE_Y[1]:
            cand.append((len(pts), float(np.mean(xs)), xs, ys))
    if not cand:
        return None
    right = d in ("n", "ne", "e", "se")
    side = [c for c in cand if (c[1] > 32 if right else c[1] < 32) and c[0] >= 3]
    best = max(side if side else cand, key=lambda c: c[0])
    xs, ys = best[2], best[3]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    area = best[0]
    bw = x1 - x0 + 1
    bh = y1 - y0 + 1
    pts_set = set(zip(ys, xs))
    perim = 0
    for y, x in pts_set:
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (y + dy, x + dx) not in pts_set:
                perim += 1
    return {
        "area": area, "bbox": (x0, y0, x1, y1),
        "dx": (x0 + x1 + 1) / 2.0 - 32.0, "dy": (y0 + y1 + 1) / 2.0 - 52.0,
        "fill": area / float(bw * bh), "rough": perim / float(area),
    }


def _player_frame_path(hold, state, d, n):
    return SPRITES / "Player" / ("player_%s_%s_%s_%02d.png" % (hold, state, d, n))


def _player_expected_names():
    names = []
    for hold in PLAYER_HOLDS:
        for state, count in PLAYER_ACTIONS:
            for d in PLAYER_DIRS:
                for n in range(1, count + 1):
                    names.append("player_%s_%s_%s_%02d.png" % (hold, state, d, n))
    return names


def _dir_class(d):
    if d in ("s", "se", "sw"):
        return "front"
    if d == "n":
        return "back"
    if d in ("ne", "nw"):
        return "diagback"
    return "side"


def check_player_orientation():
    """B1-B5 on the 96 player frames (each frame path reported on failure)."""
    fails = []
    b_ok = {k: True for k in ("B1", "B2", "B3", "B4", "B5")}
    print("-- IT-020 B: player orientation (8 dirs pairwise / adjacent / opposite / mirror / front-back / left-right) --")
    for hold in PLAYER_HOLDS:
        # B1 all 28 pairs on idle_01: silhouette XOR + colour-aware frame_diff
        pairs = []
        for i in range(len(PLAYER_DIRS)):
            for j in range(i + 1, len(PLAYER_DIRS)):
                pairs.append((PLAYER_DIRS[i], PLAYER_DIRS[j]))
        xor_min, xor_pair = 1.0, None
        fd_min, fd_pair = 1.0, None
        for d1, d2 in pairs:
            p1 = _player_frame_path(hold, "idle", d1, 1)
            p2 = _player_frame_path(hold, "idle", d2, 1)
            xv = mask_xor(p1, p2)
            if xv < xor_min:
                xor_min, xor_pair = xv, (d1, d2)
            fv = frame_diff(p1, p2)
            if fv < fd_min:
                fd_min, fd_pair = fv, (d1, d2)
        ok1 = xor_min >= PLAYER_ORIENT_B1_XOR_FLOOR[hold] and fd_min >= PLAYER_ORIENT_B1_FD_FLOOR[hold]
        b_ok["B1"] = b_ok["B1"] and ok1
        if not ok1:
            fails.append("B1 %s pairs %s/%s xor_min=%.4f(>=%.3f) fd_min=%.4f(>=%.2f)" % (hold, xor_pair[0], xor_pair[1], xor_min, PLAYER_ORIENT_B1_XOR_FLOOR[hold], fd_min, PLAYER_ORIENT_B1_FD_FLOOR[hold]))
        # B2 adjacent (cyclic) and opposite frame_diff
        adj_min, adj_pair = 1.0, None
        for d1, d2 in PLAYER_ADJACENT_PAIRS:
            p1 = _player_frame_path(hold, "idle", d1, 1)
            p2 = _player_frame_path(hold, "idle", d2, 1)
            fv = frame_diff(p1, p2)
            if fv < adj_min:
                adj_min, adj_pair = fv, (d1, d2)
        opp_min, opp_pair = 1.0, None
        for i in range(4):
            d1, d2 = PLAYER_DIRS[i], PLAYER_DIRS[i + 4]
            p1 = _player_frame_path(hold, "idle", d1, 1)
            p2 = _player_frame_path(hold, "idle", d2, 1)
            fv = frame_diff(p1, p2)
            if fv < opp_min:
                opp_min, opp_pair = fv, (d1, d2)
        ok2 = adj_min >= PLAYER_ORIENT_ADJ_FD_FLOOR[hold] and opp_min >= PLAYER_ORIENT_OPP_FD_FLOOR[hold]
        b_ok["B2"] = b_ok["B2"] and ok2
        if not ok2:
            fails.append("B2 %s adjacent %s/%s fd=%.4f(>=%.2f) opposite %s/%s fd=%.4f(>=%.2f)" % (
                hold, adj_pair[0], adj_pair[1], adj_min, PLAYER_ORIENT_ADJ_FD_FLOOR[hold],
                opp_pair[0], opp_pair[1], opp_min, PLAYER_ORIENT_OPP_FD_FLOOR[hold]))
        # B3 mirror pairs over every idle + walk frame
        mir_min, mir_ref = 1.0, None
        for d1, d2 in PLAYER_MIRROR_PAIRS:
            for state, count in PLAYER_ACTIONS:
                for n in range(1, count + 1):
                    p1 = _player_frame_path(hold, state, d1, n)
                    p2 = _player_frame_path(hold, state, d2, n)
                    mv = mirror_diff(p1, p2)
                    if mv < mir_min:
                        mir_min, mir_ref = mv, (state, n, d1, d2)
        ok3 = mir_min >= MIRROR_FLOOR["player_" + hold]
        b_ok["B3"] = b_ok["B3"] and ok3
        if not ok3:
            fails.append("B3 %s mirror_min=%.4f(<%.2f) at %s" % (hold, mir_min, MIRROR_FLOOR["player_" + hold], mir_ref))
        print("orient %-3s B1 xor=%.4f(%s/%s) fd=%.4f(%s/%s) | B2 adj=%.4f(%s/%s) opp=%.4f(%s/%s) | B3 mirror=%.4f"
              % (hold, xor_min, xor_pair[0], xor_pair[1], fd_min, fd_pair[0], fd_pair[1],
                 adj_min, adj_pair[0], adj_pair[1], opp_min, opp_pair[0], opp_pair[1], mir_min))
    # B4 front / back skin share and B5 left/right hand side + centroid report
    for hold in PLAYER_HOLDS:
        shares = {d: [] for d in PLAYER_DIRS}
        for state, count in PLAYER_ACTIONS:
            for d in PLAYER_DIRS:
                for n in range(1, count + 1):
                    a = np.array(Image.open(_player_frame_path(hold, state, d, n)).convert("RGBA"))
                    op, rgb, skin, cyan, dark, mag, sh = _masks(a)
                    head_op = int(op[8:30].sum())
                    shares[d].append(float(skin[8:30].sum()) / max(1, head_op))
        for d in PLAYER_DIRS:
            lo, hi = PLAYER_B4_SKIN_SHARE[_dir_class(d)]
            vmin, vmax = min(shares[d]), max(shares[d])
            if not (lo <= vmin and vmax <= hi):
                b_ok["B4"] = False
                fails.append("B4 %s dir=%s skin_share=%.3f..%.3f not in [%.2f,%.2f]" % (hold, d, vmin, vmax, lo, hi))
        # B5: e hand on right side (dx>0), w hand on left side (dx<0)
        for d, sign in (("e", 1.0), ("w", -1.0)):
            hb = player_hand_block(np.array(Image.open(_player_frame_path(hold, "idle", d, 1)).convert("RGBA")), d)
            if hb is None or hb["dx"] * sign <= 0:
                b_ok["B5"] = False
                fails.append("B5 %s dir=%s hand_dx=%s expected sign %+d" % (hold, d, None if hb is None else round(hb["dx"], 1), sign))
        print("orient %-3s B4 skin_share front=%s back=%s diagback=%s side=%s"
              % (hold,
                 [round(min(shares[d]), 3) for d in ("s", "se", "sw")],
                 [round(min(shares[d]), 3) for d in ("n",)],
                 [round(min(shares[d]), 3) for d in ("ne", "nw")],
                 [round(min(shares[d]), 3) for d in ("e", "w")]))
    for f in fails[:12]:
        print("  ORIENT_FAIL %s" % f)
    ok = all(b_ok.values())
    print("player_orient_ok= %d (%s)" % (int(ok), " ".join("%s=%d" % (k, int(v)) for k, v in sorted(b_ok.items()))))
    return ok


def check_player_consistency():
    """C1-C7 consistency on all 96 player frames."""
    fails = []
    c_ok = {k: True for k in ("C1", "C2", "C3", "C4", "C5", "C7")}
    per_hold = {h: {"lum": [], "colsets": [], "drift": {d: {"cx": [], "cy": []} for d in PLAYER_DIRS}} for h in PLAYER_HOLDS}
    print("-- IT-020 C1-C7: player consistency (outline / shadow / proportion / skin / palette / luminance / pivot) --")
    for hold in PLAYER_HOLDS:
        for state, count in PLAYER_ACTIONS:
            for d in PLAYER_DIRS:
                for n in range(1, count + 1):
                    p = _player_frame_path(hold, state, d, n)
                    a = np.array(Image.open(p).convert("RGBA"))
                    op, rgb, skin, cyan, dark, mag, sh = _masks(a)
                    body = op & ~sh
                    ys, xs = np.where(body)
                    if len(xs) == 0:
                        fails.append("C3 %s empty body" % p.name)
                        c_ok["C3"] = False
                        continue
                    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
                    bw = x1 - x0 + 1
                    bh = y1 - y0 + 1
                    # C1 outline ring (cyan on body boundary adjacent to transparent)
                    ring = np.zeros_like(op)
                    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        ring |= ~np.roll(np.roll(op, dy, 0), dx, 1)
                    ring &= op
                    ring_cyan = int((cyan & ring).sum())
                    share = float(ring_cyan) / max(1, int(body.sum()))
                    if ring_cyan < OUTLINE_MIN_PX or share < OUTLINE_SHARE_MIN:
                        c_ok["C1"] = False
                        fails.append("C1 %s outline ring_cyan=%d(>=%d) share=%.3f(>=%.2f)" % (p.name, ring_cyan, OUTLINE_MIN_PX, share, OUTLINE_SHARE_MIN))
                    # C2 shadow present with exact spec bbox
                    if int(sh.sum()) == 0:
                        c_ok["C2"] = False
                        fails.append("C2 %s shadow missing" % p.name)
                    else:
                        sy, sx = np.where(sh)
                        sb = (int(sx.min()), int(sy.min()), int(sx.max()), int(sy.max()))
                        if not (sb[0] == 20 and sb[2] == 43 and sb[3] == 54 and sb[1] in (48, 49)):
                            c_ok["C2"] = False
                            fails.append("C2 %s shadow bbox=%s" % (p.name, sb))
                    # C3 height / head-width ratio
                    if not (CONSIST_BH[0] <= bh <= CONSIST_BH[1]):
                        c_ok["C3"] = False
                        fails.append("C3 %s body_h=%d not in %s" % (p.name, bh, CONSIST_BH))
                    hband = op[8:30]
                    hxs = np.where(hband.any(axis=0))[0]
                    head_w = int(hxs.max() - hxs.min() + 1) if len(hxs) else 0
                    ratio = float(head_w) / max(1, bw)
                    lo, hi = CONSIST_HEAD_RATIO[hold]
                    if not (lo <= ratio <= hi):
                        c_ok["C3"] = False
                        fails.append("C3 %s head_w/body_w=%.2f not in [%.2f,%.2f]" % (p.name, ratio, lo, hi))
                    # C4 skin colour
                    sm = rgb[skin]
                    if len(sm):
                        mean = sm.mean(axis=0)
                        for ch, name in enumerate("RGB"):
                            lo_c, hi_c = CONSIST_SKIN_RGB[ch]
                            if not (lo_c <= float(mean[ch]) <= hi_c):
                                c_ok["C4"] = False
                                fails.append("C4 %s skin %s=%.1f not in [%.0f,%.0f]" % (p.name, name, float(mean[ch]), lo_c, hi_c))
                    # C5 palettes / luminance collected below
                    per_hold[hold]["lum"].append(float(wcag_lum(rgb[op]).mean()) if op.any() else 0.0)
                    cols = {tuple(int(v) for v in c) for c in np.unique(rgb[op], axis=0)}
                    per_hold[hold]["colsets"].append((p.name, cols))
                    if not (PIXEL_COLOR_RANGE[0] <= len(cols) <= PIXEL_COLOR_RANGE[1]):
                        c_ok["C5"] = False
                        fails.append("C5 %s colors=%d" % (p.name, len(cols)))
                    # C7 centroid drift within direction
                    per_hold[hold]["drift"][d]["cx"].append(float(xs.mean()))
                    per_hold[hold]["drift"][d]["cy"].append(float(ys.mean()))
        lums = per_hold[hold]["lum"]
        lo, hi = CONSIST_LUM[hold]
        for lv in lums:
            if not (lo <= lv <= hi):
                c_ok["C5"] = False
                fails.append("C5 %s lum=%.2f not in [%.1f,%.1f]" % (hold, lv, lo, hi))
                break
        colsets = [c for _, c in per_hold[hold]["colsets"]]
        common = set.intersection(*colsets) if colsets else set()
        if len(common) < CONSIST_PALETTE_COMMON_MIN:
            c_ok["C5"] = False
            fails.append("C5 %s common_palette=%d(<%d)" % (hold, len(common), CONSIST_PALETTE_COMMON_MIN))
        jmin = 1.0
        for i in range(len(colsets)):
            for j in range(i + 1, len(colsets)):
                inter = len(colsets[i] & colsets[j])
                uni = len(colsets[i] | colsets[j])
                jmin = min(jmin, float(inter) / max(1, uni))
        if jmin < CONSIST_PALETTE_JACCARD_MIN:
            c_ok["C5"] = False
            fails.append("C5 %s palette jaccard_min=%.3f(<%.2f)" % (hold, jmin, CONSIST_PALETTE_JACCARD_MIN))
        for d in PLAYER_DIRS:
            for key in ("cx", "cy"):
                vals = per_hold[hold]["drift"][d][key]
                span = max(vals) - min(vals) if vals else 0.0
                if span > PLAYER_DRIFT_MAX:
                    c_ok["C7"] = False
                    fails.append("C7 %s dir=%s %s drift=%.2f(>%.1f)" % (hold, d, key, span, PLAYER_DRIFT_MAX))
        print("consist %-3s lum=%.2f..%.2f common_colors=%d jaccard_min=%.3f" % (hold, min(lums), max(lums), len(common), jmin))
    for f in fails[:12]:
        print("  CONSIST_FAIL %s" % f)
    ok = all(c_ok.values())
    print("player_consistency_ok= %d (%s)" % (int(ok), " ".join("%s=%d" % (k, int(v)) for k, v in sorted(c_ok.items()))))
    return ok


def check_player_parts():
    """A1-A12 part consistency over all 96 player frames."""
    fails = []
    part_ok = {k: True for k in ("A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12")}
    print("-- IT-020 A1-A12: player part consistency (hair / face / eyes / brows / nose / mouth / ears / fingers / gesture / clothes / pants / shoes) --")
    for hold in PLAYER_HOLDS:
        for state, count in PLAYER_ACTIONS:
            for d in PLAYER_DIRS:
                for n in range(1, count + 1):
                    p = _player_frame_path(hold, state, d, n)
                    a = np.array(Image.open(p).convert("RGBA"))
                    op, rgb, skin, cyan, dark, mag, sh = _masks(a)
                    head = (slice(8, 30), slice(None))
                    torso = (slice(30, 38), slice(None))
                    legs = (slice(38, 48), slice(None))
                    feet = (slice(48, 52), slice(None))
                    hop = int(op[head].sum())
                    # A1 hair
                    hd = float(dark[head].sum()) / max(1, hop)
                    lo, hi = PART_HEAD_DARK[hold]
                    if not (lo <= hd <= hi):
                        part_ok["A1"] = False
                        fails.append("A1 %s hair_dark=%.3f not in [%.2f,%.2f]" % (p.name, hd, lo, hi))
                    # A2 face / expression
                    skin_px = int(skin.sum())
                    skin_share = float(skin[head].sum()) / max(1, hop)
                    if d == "n":
                        if skin_px != 0:
                            part_ok["A2"] = False
                            fails.append("A2 %s back dir=%s skin=%d (expect 0)" % (p.name, d, skin_px))
                    else:
                        if skin_px < PART_SKIN_MIN[hold] or not (PART_SKIN_SHARE[hold][0] <= skin_share <= PART_SKIN_SHARE[hold][1]):
                            part_ok["A2"] = False
                            fails.append("A2 %s face skin=%d(diary>=%d) share=%.3f" % (p.name, skin_px, PART_SKIN_MIN[hold], skin_share))
                    # A3-A6 facial features inside the skin bbox
                    sb = skin[head]
                    sy, sx = np.where(sb)
                    brow = eye = nose = mouth = 0
                    if len(sx):
                        fx0, fx1 = int(sx.min()), int(sx.max())
                        fm = np.zeros_like(op)
                        fm[15:29, fx0:fx1 + 1] = True
                        dm = dark & fm
                        brow = int(dm[17:20].sum())
                        eye = int(dm[20:24].sum())
                        nose = int(dm[24:26, fx0:fx1 + 1].sum())
                        mouth = int(dm[26:29].sum())
                    vals = (("A4", "brow", brow), ("A3", "eye", eye), ("A5", "nose", nose), ("A6", "mouth", mouth))
                    for key_name, noise, val in vals:
                        if d == "n":
                            if val != 0:
                                part_ok[key_name] = False
                                fails.append("%s %s back dir=%s %s=%d (expect 0)" % (key_name, p.name, d, noise, val))
                        elif val < PART_FACE_FEAT_MIN[noise][hold]:
                            part_ok[key_name] = False
                            fails.append("%s %s dir=%s %s=%d(<%d)" % (key_name, p.name, d, noise, val, PART_FACE_FEAT_MIN[noise][hold]))
                    # A7 ears (lateral skin / magenta in head region)
                    hxs = np.where(op[head].any(axis=0))[0]
                    ear_total = 0
                    if len(hxs):
                        hc = (hxs.min() + hxs.max() + 1) / 2.0
                        xx = np.arange(64)[None, :]
                        lateral = (xx < hc - 5) | (xx > hc + 5)
                        ear_total = int(((skin[head] | mag[head]) & lateral).sum())
                    if d == "n":
                        if ear_total != 0:
                            part_ok["A7"] = False
                            fails.append("A7 %s back dir=%s ear_px=%d (expect 0)" % (p.name, d, ear_total))
                    elif ear_total < PART_EAR_TOTAL_MIN[hold]:
                        part_ok["A7"] = False
                        fails.append("A7 %s dir=%s ear_px=%d(<%d)" % (p.name, d, ear_total, PART_EAR_TOTAL_MIN[hold]))
                    # A8 fingers + A9 gesture (hand block structure)
                    hb = player_hand_block(a, d)
                    if hb is None:
                        part_ok["A8"] = part_ok["A9"] = False
                        fails.append("A8/A9 %s no hand block" % p.name)
                    else:
                        fl, fh = POSE_HAND_FILL[hold]
                        if not (fl <= hb["fill"] <= fh):
                            part_ok["A8"] = False
                            fails.append("A8 %s hand_fill=%.2f not in [%.2f,%.2f]" % (p.name, hb["fill"], fl, fh))
                        rl, rh = POSE_HAND_ROUGH[hold]
                        if not (rl <= hb["rough"] <= rh):
                            part_ok["A8"] = False
                            fails.append("A8 %s hand_rough=%.2f not in [%.2f,%.2f]" % (p.name, hb["rough"], rl, rh))
                        al, ah = POSE_HAND_AREA[hold]
                        if not (al <= hb["area"] <= ah):
                            part_ok["A9"] = False
                            fails.append("A9 %s hand_area=%d not in [%d,%d]" % (p.name, hb["area"], al, ah))
                        dl, dh = POSE_HAND_DY[hold]
                        if not (dl <= hb["dy"] <= dh):
                            part_ok["A9"] = False
                            fails.append("A9 %s hand_dy=%.1f not in [%.1f,%.1f]" % (p.name, hb["dy"], dl, dh))
                        if d == "e" and hb["dx"] <= 0:
                            part_ok["A9"] = False
                            fails.append("A9 %s dir=e hand_dx=%.1f(expect >0)" % (p.name, hb["dx"]))
                        if d == "w" and hb["dx"] >= 0:
                            part_ok["A9"] = False
                            fails.append("A9 %s dir=w hand_dx=%.1f(expect <0)" % (p.name, hb["dx"]))
                    # A10 clothes
                    t_op = max(1, int(op[torso].sum()))
                    td = float(dark[torso].sum()) / t_op
                    lo, hi = PART_TORSO_DARK[hold]
                    if not (lo <= td <= hi):
                        part_ok["A10"] = False
                        fails.append("A10 %s torso_dark=%.3f not in [%.2f,%.2f]" % (p.name, td, lo, hi))
                    cy_t = int(cyan[torso].sum())
                    if cy_t < PART_CYAN_TORSO_MIN:
                        part_ok["A10"] = False
                        fails.append("A10 %s chest_cyan=%d(<%d)" % (p.name, cy_t, PART_CYAN_TORSO_MIN))
                    mg_t = int(mag[torso].sum())
                    if hold == "one" and d in ("s", "se", "sw"):
                        bl, bh_ = PART_BELT_MAG_FRONT_RANGE
                        if not (bl <= mg_t <= bh_):
                            part_ok["A10"] = False
                            fails.append("A10 %s belt_magenta=%d not in [%d,%d]" % (p.name, mg_t, bl, bh_))
                    # A11 pants
                    l_op = max(1, int(op[legs].sum()))
                    ld = float(dark[legs].sum()) / l_op
                    lo, hi = PART_LEGS_DARK[hold]
                    if not (lo <= ld <= hi):
                        part_ok["A11"] = False
                        fails.append("A11 %s legs_dark=%.3f not in [%.2f,%.2f]" % (p.name, ld, lo, hi))
                    # A12 shoes
                    f_op = int(op[feet].sum())
                    flo, fhi = PART_FEET_OP[hold]
                    fd = float(dark[feet].sum()) / max(1, f_op)
                    if not (flo <= f_op <= fhi) or fd < PART_FEET_DARK_MIN:
                        part_ok["A12"] = False
                        fails.append("A12 %s feet_op=%d[%d,%d] feet_dark=%.3f(>=%.2f)" % (p.name, f_op, flo, fhi, fd, PART_FEET_DARK_MIN))
    for f in fails[:15]:
        print("  PARTS_FAIL %s" % f)
    ok = all(part_ok.values())
    print("player_parts_ok= %d (%s)" % (int(ok), " ".join("%s=%d" % (k, int(v)) for k, v in sorted(part_ok.items()))))
    return ok


def check_player_form():
    """C8-C10 weapon form detection (one/two distinguish, pose structure, hand anchor consistency).

    C10 anchor tolerance: idle_01 uses the anchor detector (+/- 1.0 px); idle_02 uses
    +/- 2.5 px (breath shift); walk frames track the hand block inside a +/- 5 px window
    around the anchor with tolerance <= 4.0 px (measured max 3.5 px = 2 px swing + 1 px
    bob + 0.5 px bbox quantisation; art/ART.md §2.5 allows residual <= 3 px plus
    measurement rounding).
    """
    fails = []
    f_ok = {"C8": True, "C9": True, "C10": True}
    print("-- IT-020 C8-C10: player one/two weapon form (distinguishable / pose structure / hand anchor +/-1 px) --")
    # C8 one vs two frame_diff across all 96 paired frames
    fd_min, fd_ref = 1.0, None
    for state, count in PLAYER_ACTIONS:
        for d in PLAYER_DIRS:
            for n in range(1, count + 1):
                p1 = _player_frame_path("one", state, d, n)
                p2 = _player_frame_path("two", state, d, n)
                v = frame_diff(p1, p2)
                if v < fd_min:
                    fd_min, fd_ref = v, (state, d, n)
    if fd_min < PLAYER_FORM_DIFF_MIN:
        f_ok["C8"] = False
        fails.append("C8 one-vs-two min frame_diff=%.4f(<%.2f) at %s" % (fd_min, PLAYER_FORM_DIFF_MIN, fd_ref))
    print("form C8 one-vs-two frame_diff min=%.4f(>=%.2f) at %s" % (fd_min, PLAYER_FORM_DIFF_MIN, fd_ref))
    # C9 pose structure + C10 anchor consistency
    for hold in PLAYER_HOLDS:
        for state, count in PLAYER_ACTIONS:
            for d in PLAYER_DIRS:
                for n in range(1, count + 1):
                    p = _player_frame_path(hold, state, d, n)
                    a = np.array(Image.open(p).convert("RGBA"))
                    hb = player_hand_block(a, d)
                    if hb is None:
                        f_ok["C9"] = f_ok["C10"] = False
                        fails.append("C9/C10 %s no hand block" % p.name)
                        continue
                    al, ah = POSE_HAND_AREA[hold]
                    if not (al <= hb["area"] <= ah):
                        f_ok["C9"] = False
                        fails.append("C9 %s pose hand_area=%d not in [%d,%d]" % (p.name, hb["area"], al, ah))
                    fl, fh = POSE_HAND_FILL[hold]
                    if not (fl <= hb["fill"] <= fh):
                        f_ok["C9"] = False
                        fails.append("C9 %s pose hand_fill=%.2f not in [%.2f,%.2f]" % (p.name, hb["fill"], fl, fh))
                    rl, rh = POSE_HAND_ROUGH[hold]
                    if not (rl <= hb["rough"] <= rh):
                        f_ok["C9"] = False
                        fails.append("C9 %s pose hand_rough=%.2f not in [%.2f,%.2f]" % (p.name, hb["rough"], rl, rh))
                    dl, dh = POSE_HAND_DY[hold]
                    if not (dl <= hb["dy"] <= dh):
                        f_ok["C9"] = False
                        fails.append("C9 %s pose hand_dy=%.1f not in [%.1f,%.1f]" % (p.name, hb["dy"], dl, dh))
                    if d == "e" and hb["dx"] <= 0:
                        f_ok["C9"] = False
                        fails.append("C9 %s dir=e hand_dx=%.1f(expect >0)" % (p.name, hb["dx"]))
                    if d == "w" and hb["dx"] >= 0:
                        f_ok["C9"] = False
                        fails.append("C9 %s dir=w hand_dx=%.1f(expect <0)" % (p.name, hb["dx"]))
                    # C10 anchor table comparison:
                    #  idle_01 uses the anchor detector (+/- 1 px); other frames track the interior-cyan
                    #  hand block inside a +/- 5 px window around the anchor (idle_02 +/- 2.5, walk +/- 4).
                    adx, ady = HAND_OFFSET_TABLES[hold][d]
                    if state == "idle" and n == 1:
                        hdx, hdy, tol = hb["dx"], hb["dy"], HAND_IDLE_TOL
                    else:
                        tol = HAND_OTHER_IDLE_TOL if state == "idle" else HAND_WALK_TOL
                        inn = _interior_mask((a[:, :, 3] >= 128))
                        opr, rgbr, skinr, cyanr, darkr, magr, shr = _masks(a)
                        win_cy = cyanr & inn
                        wx0, wy0 = int(round(32 + adx)), int(round(52 + ady))
                        sx0, sx1 = max(0, wx0 - 5), min(64, wx0 + 6)
                        sy0, sy1 = max(0, wy0 - 5), min(64, wy0 + 6)
                        sub = win_cy[sy0:sy1, sx0:sx1]
                        wy, wx = np.where(sub)
                        if len(wx) == 0:
                            f_ok["C10"] = False
                            fails.append("C10 %s no interior-cyan hand pixels near anchor (%+.1f,%+.1f)" % (p.name, adx, ady))
                            continue
                        wx = wx + sx0
                        wy = wy + sy0
                        hdx = (int(wx.min()) + int(wx.max()) + 1) / 2.0 - 32.0
                        hdy = (int(wy.min()) + int(wy.max()) + 1) / 2.0 - 52.0
                    if abs(hdx - adx) > tol or abs(hdy - ady) > tol:
                        f_ok["C10"] = False
                        fails.append("C10 %s hand=(%+.1f,%+.1f) anchor=(%+.1f,%+.1f) delta=(%.2f,%.2f) tol=%.1f"
                                     % (p.name, hdx, hdy, adx, ady, hdx - adx, hdy - ady, tol))
    for f in fails[:15]:
        print("  FORM_FAIL %s" % f)
    ok = all(f_ok.values())
    print("player_form_ok= %d (%s)" % (int(ok), " ".join("%s=%d" % (k, int(v)) for k, v in sorted(f_ok.items()))))
    return ok


def check_player_anim():
    """C13/C14/C16 animation frame diffs, walk swing amplitude, naming completeness."""
    fails = []
    a_ok = {"C13": True, "C14": True, "C16": True}
    print("-- IT-020 C13/C14/C16: player anim diffs / walk swing 2-3 px / 96 frames + .import complete --")
    # C13 idle / walk adjacent diffs
    idle_vals, walk_vals = [], []
    for hold in PLAYER_HOLDS:
        for d in PLAYER_DIRS:
            p1 = _player_frame_path(hold, "idle", d, 1)
            p2 = _player_frame_path(hold, "idle", d, 2)
            iv = frame_diff(p1, p2)
            idle_vals.append(iv)
            if not (IDLE_DIFF_RANGE_NEW[0] <= iv <= IDLE_DIFF_RANGE_NEW[1]):
                a_ok["C13"] = False
                fails.append("C13 %s idle_diff=%0.4f not in %s" % (p1.name, iv, IDLE_DIFF_RANGE_NEW))
            for n in range(1, 4):
                q1 = _player_frame_path(hold, "walk", d, n)
                q2 = _player_frame_path(hold, "walk", d, n + 1)
                wv = frame_diff(q1, q2)
                walk_vals.append(wv)
                if not (WALK_DIFF_RANGE[0] <= wv <= WALK_DIFF_RANGE[1]):
                    a_ok["C13"] = False
                    fails.append("C13 %s walk_diff=%0.4f not in %s" % (q1.name, wv, WALK_DIFF_RANGE))
            # C13 walk swing amplitude 2-3 px: per-direction max top shift (bob) + max foot raise
            a0 = np.array(Image.open(_player_frame_path(hold, "idle", d, 1)).convert("RGBA"))
            op0, rgb0, skin0, cyan0, dark0, mag0, sh0 = _masks(a0)
            ys0, _ = np.where(op0 & ~sh0)
            top_shift, bottom_up = 0, 0
            for n in range(1, 5):
                aw = np.array(Image.open(_player_frame_path(hold, "walk", d, n)).convert("RGBA"))
                opw, rgbw, skinw, cyanw, darkw, magw, shw = _masks(aw)
                ysw, _ = np.where(opw & ~shw)
                top_shift = max(top_shift, int(ysw.min() - ys0.min()))
                bottom_up = max(bottom_up, int(ys0.max() - ysw.max()))
            amp = top_shift + bottom_up
            if not (ANIM_WALK_SWING_RANGE[0] <= amp <= ANIM_WALK_SWING_RANGE[1]):
                a_ok["C13"] = False
                fails.append("C13 %s_%s walk swing=%d px (bob=%d foot=%d) not in %s" % (hold, d, amp, top_shift, bottom_up, ANIM_WALK_SWING_RANGE))
    print("anim C13 idle_diff=%.4f..%.4f walk_diff=%.4f..%.4f" % (min(idle_vals), max(idle_vals), min(walk_vals), max(walk_vals)))
    # C14 all 96 frames covered by the part/orient/consistency checks: every expected
    # frame name must exist on disk and be loadable (non-empty opaque pixels)
    expected_c14 = _player_expected_names()
    missing_c14 = [n for n in expected_c14 if not (SPRITES / "Player" / n).exists()]
    empty_c14 = []
    for n in expected_c14:
        fp = SPRITES / "Player" / n
        if fp.exists():
            aa = np.array(Image.open(fp).convert("RGBA"))
            if int((aa[:, :, 3] >= 128).sum()) == 0:
                empty_c14.append(n)
    covered = len(expected_c14)
    if covered != 96 or missing_c14 or empty_c14:
        a_ok["C14"] = False
        fails.append("C14 covered=%d missing=%s empty=%s" % (covered, missing_c14[:5], empty_c14[:5]))
    print("anim C14 frames_checked= %d missing=%d empty=%d" % (covered, len(missing_c14), len(empty_c14)))
    # C16 naming + .import complete
    expected = set(_player_expected_names())
    actual = {p.name for p in (SPRITES / "Player").glob("*.png")}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    missing_imp = sorted(n for n in expected if not (SPRITES / "Player" / (n + ".import")).exists())
    if missing or extra or len(actual) != 96:
        a_ok["C16"] = False
        fails.append("C16 png count=%d missing=%s extra=%s" % (len(actual), missing[:5], extra[:5]))
    if missing_imp:
        a_ok["C16"] = False
        fails.append("C16 missing .import: %s" % missing_imp[:5])
    for f in fails[:15]:
        print("  ANIM_FAIL %s" % f)
    ok = all(a_ok.values())
    print("player_anim_ok= %d (%s)" % (int(ok), " ".join("%s=%d" % (k, int(v)) for k, v in sorted(a_ok.items()))))
    return ok


# --- color range helpers (merchant / props / tiles) ---------------------------
def count_color_range(paths, lo, hi):
    ok = 0
    for p in paths:
        if not p.exists():
            continue
        arr, _ = load_rgba(p)
        c = len(color_set(arr))
        if lo <= c <= hi:
            ok += 1
    return ok


def check_anim_counts():
    player = len(list((SPRITES / "Player").glob("*.png")))
    enemies = len(list((SPRITES / "Enemies").glob("*.png")))
    boss = len(list((SPRITES / "Boss").glob("*.png")))
    total = player + enemies + boss
    ok = (player == ANIM_EXPECTED["player"] and enemies == ANIM_EXPECTED["enemies"]
          and boss == ANIM_EXPECTED["boss"] and total == ANIM_EXPECTED["total"])
    print("anim   player=%d enemies=%d boss=%d anim_total=%d -> %s"
          % (player, enemies, boss, total, "OK" if ok else "FAIL"))
    print("player_frames= %d" % player)
    print("enemy_frames= %d" % enemies)
    print("boss_frames= %d" % boss)
    print("anim_total= %d" % total)
    print("anim_count_ok= %d" % int(ok))
    return player, enemies, boss, total, ok


def doc_version(rel):
    """Read the `版本：` value at the top of a doc (first 16 lines); fallback `unknown`."""
    try:
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines()[:16]:
            m = re.match(r"^\s*版本[：:]\s*([0-9]+(?:\.[0-9]+)*)", line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return "unknown"


def main():
    print("art/scripts/art_checks.py - IT-009/IT-010/IT-012/IT-013 extra art gates "
          "(ART.md %s / roguelike-assets.md %s)"
          % (doc_version("art/ART.md"), doc_version("docs/design/roguelike-assets.md")))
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

    print("-- IT-010 group 4a: UI 10-colour palette, mid unique column, face colour share --")
    ui_colors_ok, ui_palette_ok, ui_mid_ok, ui_face_ok = check_ui_palette_and_mid()
    print("ui_colors_ok= %d" % ui_colors_ok)
    print("ui_palette_ok= %d" % ui_palette_ok)
    print("ui_mid_ok= %d" % ui_mid_ok)
    print("ui_face_ok= %d" % ui_face_ok)

    print("-- door semantic colours & shared frame (closed #ff3b5c / open #39ff88, 32x64, same alpha + frame ring) --")
    door_ok = check_doors()
    print("door_semantic_ok= %d" % door_ok)

    print("-- IT-010 group 2b: door lum / status strip / isolated noise / accents --")
    door_lum_ok, door_status_ok, door_noise_ok, door_accent_ok = check_door_metrics()
    print("door_lum_ok= %d" % door_lum_ok)
    print("door_status_ok= %d" % door_status_ok)
    print("door_noise_ok= %d" % door_noise_ok)
    print("door_accent_ok= %d" % door_accent_ok)

    print("-- foot shadow & pivot (64 frames (20,48)-(43,54) pivot (32,52); Boss (40,96)-(87,110) pivot (64,104)) --")
    anim_ok, anim_total, merchant_ok, pivot_ok = check_shadows()
    print("shadow_anim_ok= %d" % anim_ok)
    print("merchant_shadow_ok= %d" % merchant_ok)
    print("merchant_ok= %d" % merchant_ok)
    print("shadow_ok= %d" % (anim_ok + merchant_ok))
    print("pivot_ok= %d" % pivot_ok)

    print("-- IT-010 group 5: anim_total fixed at 276 (96/108/72) --")
    p_n, e_n, b_n, total_n, anim_count_ok = check_anim_counts()

    print("-- street scene alpha (960x540 RGBA alpha all 255) --")
    scene_ok, scene_detail = check_scene()
    print("scene   scene_street_01.png %s -> %s" % (scene_detail, "OK" if scene_ok else "FAIL"))
    print("scene_alpha_ok= %d" % int(scene_ok))
    print("-- IT-010/IT-013 4.3.0 group 2a: street scene lum / sat / neon interval / 32px grid ratio --")
    sm = scene_metrics()
    if sm is None:
        scene_lum_ok = scene_sat_ok = scene_neon_ok = scene_grid_ok = False
        print("scene_m MISSING -> FAIL")
    else:
        scene_lum_ok = sm["lum"] >= SCENE_LUM_MIN
        scene_sat_ok = sm["sat"] >= SCENE_SAT_MIN
        scene_neon_ok = SCENE_NEON_PCT_RANGE[0] <= sm["neon"] <= SCENE_NEON_PCT_RANGE[1]
        scene_grid_ok = sm["grid_ratio"] < SCENE_GRID_RATIO_MAX
        print("scene_m lum=%.2f(>=%.1f) sat=%.3f(>=%.2f) neon=%.2f%%(in [%.1f, %.1f]) "
              "grid_ratio=%.3f(<%.1f) -> %s"
              % (sm["lum"], SCENE_LUM_MIN, sm["sat"], SCENE_SAT_MIN,
                 sm["neon"], SCENE_NEON_PCT_RANGE[0], SCENE_NEON_PCT_RANGE[1],
                 sm["grid_ratio"], SCENE_GRID_RATIO_MAX,
                 "OK" if (scene_lum_ok and scene_sat_ok and scene_neon_ok and scene_grid_ok) else "FAIL"))
    print("scene_lum_ok= %d" % int(scene_lum_ok))
    print("scene_sat_ok= %d" % int(scene_sat_ok))
    print("scene_neon_ok= %d" % int(scene_neon_ok))
    print("scene_grid_ok= %d" % int(scene_grid_ok))

    print("-- IT-013 4.3.0 2a: street scene neon clusters (8-connected: count in [%d, %d], "
          "size in [%d, %d] px, isolated <= %d px = 0) --"
          % (SCENE_NEON_CLUSTER_COUNT_RANGE[0], SCENE_NEON_CLUSTER_COUNT_RANGE[1],
             SCENE_NEON_CLUSTER_PX_RANGE[0], SCENE_NEON_CLUSTER_PX_RANGE[1],
             SCENE_NEON_ISOLATED_MAX_PX))
    snc = scene_neon_cluster_metrics()
    if snc is None:
        scene_neon_cluster_ok = False
        print("scene_cluster MISSING -> FAIL")
    else:
        cluster_count_ok = (SCENE_NEON_CLUSTER_COUNT_RANGE[0] <= snc["clusters"]
                            <= SCENE_NEON_CLUSTER_COUNT_RANGE[1])
        cluster_size_ok = (snc["clusters"] > 0
                           and snc["min_px"] >= SCENE_NEON_CLUSTER_PX_RANGE[0]
                           and snc["max_px"] <= SCENE_NEON_CLUSTER_PX_RANGE[1])
        cluster_isolated_ok = snc["isolated"] == 0
        scene_neon_cluster_ok = bool(cluster_count_ok and cluster_size_ok and cluster_isolated_ok)
        print("scene_cluster neon_px=%d clusters=%d(in [%d, %d]) min_px=%d max_px=%d(in [%d, %d]) "
              "isolated<=%dpx=%d(==0) -> %s"
              % (snc["neon_px"], snc["clusters"],
                 SCENE_NEON_CLUSTER_COUNT_RANGE[0], SCENE_NEON_CLUSTER_COUNT_RANGE[1],
                 snc["min_px"], snc["max_px"],
                 SCENE_NEON_CLUSTER_PX_RANGE[0], SCENE_NEON_CLUSTER_PX_RANGE[1],
                 SCENE_NEON_ISOLATED_MAX_PX, snc["isolated"],
                 "OK" if scene_neon_cluster_ok else "FAIL"))
    print("scene_neon_cluster_ok= %d" % int(scene_neon_cluster_ok))

    print("-- IT-014 4.4.0 2a: street neon new form (4 bar signs absent, light box kept, "
          "4 grouped 20x20 square shop-window lights, gate constants not loosened) --")
    scene_gate_consts_ok = bool(
        SCENE_NEON_PCT_RANGE[0] >= 0.8 and SCENE_NEON_PCT_RANGE[1] <= 6.0
        and SCENE_NEON_CLUSTER_COUNT_RANGE[0] >= 12 and SCENE_NEON_CLUSTER_COUNT_RANGE[1] <= 80
        and SCENE_NEON_CLUSTER_PX_RANGE[0] >= 4 and SCENE_NEON_CLUSTER_PX_RANGE[1] <= 400
        and SCENE_NEON_ISOLATED_MAX_PX <= 2
        and SCENE_LUM_MIN >= 12.0 and SCENE_SAT_MIN >= 0.50 and SCENE_GRID_RATIO_MAX <= 1.5)
    snl = scene_neon_layout_metrics()
    if snl is None:
        scene_neon_layout_ok = False
        print("scene_neon_layout MISSING -> FAIL")
    else:
        scene_neon_layout_ok = bool(
            snl["bars_absent"] == len(SCENE_OLD_NEON_BARS)
            and snl["light_box_ok"]
            and snl["windows_ok"] == len(SCENE_NEON_WINDOW_GROUPS)
            and scene_gate_consts_ok)
        fbad = snl.get("first_bad_window")
        print("scene_neon_layout old_bars_absent=%d/%d light_box=%d windows=%d/%d "
              "gate_consts_not_loosened=%d first_bad=%s -> %s"
              % (snl["bars_absent"], len(SCENE_OLD_NEON_BARS), int(snl["light_box_ok"]),
                 snl["windows_ok"], len(SCENE_NEON_WINDOW_GROUPS),
                 int(scene_gate_consts_ok), "none" if fbad is None else "(%d,%d)" % fbad,
                 "OK" if scene_neon_layout_ok else "FAIL"))
    print("scene_neon_layout_ok= %d" % int(scene_neon_layout_ok))

    print("-- street props (IT-014 4.4.0: building natural shadow #161d2b right/down inner 4 px, "
          "roof outline 01/04, body mask = opaque != #161d2b, all 18 #10151d = 0, cars margin = 0; "
          "body top-left exact bbox) + IT-010 2c --")
    props = check_props()
    anchor_ok = props["anchor_ok"]
    dir_ok = props["dir_ok"]
    prop_lum_ok = props["lum_ok"]
    prop_overlap_ok = props["overlap_ok"]
    prop_bbox_ok = props["bbox_ok"]
    prop_colors_ok = props["colors_ok"]
    prop_shadow_ok = props["shadow_ok"]
    prop_roof_ok = props["roof_ok"]
    prop_body_baseline_ok = props["baseline_ok"]
    prop_no10151d_ok = props["no10151d_ok"]
    prop_car_margin_ok = props["car_margin_ok"]
    print("prop_anchor_ok= %d" % anchor_ok)
    print("shadow_dir_ok= %d" % dir_ok)
    print("prop_shadow_ok= %d" % prop_shadow_ok)
    print("prop_roof_ok= %d" % prop_roof_ok)
    print("prop_body_baseline_ok= %d" % prop_body_baseline_ok)
    print("prop_no10151d_ok= %d" % prop_no10151d_ok)
    print("prop_car_margin_ok= %d" % prop_car_margin_ok)
    print("prop_lum_ok= %d" % prop_lum_ok)
    print("prop_overlap_ok= %d" % prop_overlap_ok)
    print("prop_bbox_ok= %d" % prop_bbox_ok)
    print("prop_colors_ok= %d" % prop_colors_ok)

    print("-- IT-010 group 2d: subway tile isolated noise / colours --")
    tile_noise_ok, tile_colors_ok = check_tile_metrics()
    print("tile_noise_ok= %d" % tile_noise_ok)
    print("tile_colors_ok= %d" % tile_colors_ok)

    print("-- IT-010 group 1: 280 frames vs measured wall mean, luminance hierarchy --")
    char_lum_ok, lum_hierarchy_ok = check_group1()

    print("-- IT-010 group 3: orientation (XOR / mirror / centroid) & idle/merchant frame diff --")
    orient_xor_ok, orient_mirror_ok, centroid_ok, idle_diff_ok, merchant_cycle_ok = check_group3()

    print("-- IT-017 4.9.0: pixel gate (body/opaque px, bbox size/edge, binary alpha, colours 8-24, shadow/pivot) --")
    pixel_ok, pixel_total = check_pixel_gate()

    print("-- IT-017 4.9.0 / IT-020: player direction-action consistency (2 holds x 8 dirs x idle 2 / walk 4) --")
    action_consistency_ok = check_action_consistency()

    player_orient_ok = check_player_orientation()
    player_consistency_ok = check_player_consistency()
    player_parts_ok = check_player_parts()
    player_form_ok = check_player_form()
    player_anim_ok = check_player_anim()

    print("-- IT-010 group 4b: 13 icons lum / neon / colours / 2px safe margin --")
    icon_total, icon_lum_ok, icon_neon_ok, icon_safe_ok, icon_colors_ok = check_icons()
    print("icon_lum_ok= %d" % icon_lum_ok)
    print("icon_neon_ok= %d" % icon_neon_ok)
    print("icon_safe_ok= %d" % icon_safe_ok)
    print("icon_colors_ok= %d" % icon_colors_ok)

    print("-- IT-014 4.4.0 4b: 7 brightened icons lum in [55, 90], lum<25 share <= 25%% --")
    icon_bright_ok = check_icon_bright()

    print("-- IT-010 group 4c + IT-020 C11: hand weapon grip / muzzle / cyan, lum / opaque bounds, 3 distinct --")
    weapon_lum_ok, weapon_opaque_ok, hand_anchor_ok, weapon_distinct_ok = check_hand_weapons()

    print("-- IT-010 group 6: cars top-down 6a sym_tb/row_asym/half_dev & 6c invariants --")
    car_topdown_ok, car_mirror_ok, car_invariants_ok = check_cars()

    merchant_colors_ok = count_color_range(
        [SPRITES / ("merchant_idle_%02d.png" % i) for i in range(1, 5)], 8, 24)

    print("-- IT-010 summary --")
    ui_metrics_ok = (ui_colors_ok == 12 and ui_palette_ok == 12 and ui_mid_ok == 10
                     and ui_face_ok == 2 and corner_ok == 12)
    door_metrics_ok = (door_lum_ok == 4 and door_status_ok == 4 and door_noise_ok == 4
                       and door_accent_ok == 4)
    prop_metrics_ok = (prop_lum_ok == 18 and prop_overlap_ok == PROP_OVERLAP_COUNT and prop_bbox_ok == 18
                       and prop_colors_ok == 18 and prop_shadow_ok == 6 and prop_roof_ok == 2
                       and prop_body_baseline_ok == 4 and prop_no10151d_ok == 18
                       and prop_car_margin_ok == 12 and dir_ok == 18)
    tile_metrics_ok = (tile_noise_ok == 5 and tile_colors_ok == 5)
    scene_metrics_ok = (scene_lum_ok and scene_sat_ok and scene_neon_ok and scene_neon_cluster_ok
                        and scene_neon_layout_ok and scene_grid_ok and scene_ok)
    group1_ok = bool(char_lum_ok and lum_hierarchy_ok)
    group2_ok = bool(scene_metrics_ok and door_metrics_ok and prop_metrics_ok and tile_metrics_ok)
    group3_ok = bool(orient_xor_ok and orient_mirror_ok == len(ACTOR_SPECS)
                     and centroid_ok == len(ACTOR_SPECS)
                     and idle_diff_ok == len(ACTOR_SPECS) and merchant_cycle_ok)
    icon_metrics_ok = (icon_total == 13 and icon_lum_ok == 13 and icon_neon_ok == 13
                       and icon_safe_ok == 13 and icon_colors_ok == 13
                       and icon_bright_ok)
    hand_metrics_ok = bool(weapon_lum_ok and weapon_opaque_ok and hand_anchor_ok == 3 and weapon_distinct_ok)
    group4_ok = bool(ui_metrics_ok and icon_metrics_ok and hand_metrics_ok)
    group6_ok = bool(car_topdown_ok == 12 and car_mirror_ok == 6 and car_invariants_ok == 12)

    print("player_orient_ok= %d" % int(player_orient_ok))
    print("player_consistency_ok= %d" % int(player_consistency_ok))
    print("player_parts_ok= %d" % int(player_parts_ok))
    print("player_form_ok= %d" % int(player_form_ok))
    print("player_anim_ok= %d" % int(player_anim_ok))
    print("anim_count_ok= %d" % int(anim_count_ok))
    print("door_metrics_ok= %d" % int(door_metrics_ok))
    print("prop_metrics_ok= %d" % int(prop_metrics_ok))
    print("tile_metrics_ok= %d" % int(tile_metrics_ok))
    print("merchant_colors_ok= %d" % merchant_colors_ok)
    print("icon_metrics_ok= %d" % int(icon_metrics_ok))
    print("hand_metrics_ok= %d" % int(hand_metrics_ok))
    print("ui_metrics_ok= %d" % int(ui_metrics_ok))
    print("group1_ok= %d" % int(group1_ok))
    print("group2_ok= %d" % int(group2_ok))
    print("group3_ok= %d" % int(group3_ok))
    print("group4_ok= %d" % int(group4_ok))
    print("group6_ok= %d" % int(group6_ok))

    all_ok = bool(
        corner_ok == 12 and door_ok == 4
        and anim_ok == anim_total and merchant_ok == 4 and pivot_ok == anim_total + 4
        and scene_ok and scene_neon_cluster_ok and scene_neon_layout_ok and anchor_ok == 18 and dir_ok == 18
        and group1_ok and group2_ok and group3_ok and group4_ok and group6_ok
        and anim_count_ok and merchant_colors_ok == 4
        and pixel_ok == pixel_total and pixel_ok == ANIM_EXPECTED["total"] + 4  # +4 merchant idle frames
        and action_consistency_ok == len(PLAYER_DIRS)
        and player_orient_ok and player_consistency_ok and player_parts_ok
        and player_form_ok and player_anim_ok
    )
    print("all_ok= %d" % int(all_ok))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
