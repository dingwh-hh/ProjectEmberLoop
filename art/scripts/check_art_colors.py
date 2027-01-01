# -*- coding: utf-8 -*-
"""IT-008: read-only sprite colour-count acceptance check (art/ART.md 4.2.1 §4.3 / §6.2).

Consolidated from .cache/evidence/IT-002/color_check.py (one-off evidence script):
- paths are anchored at the repository root (no cwd dependency);
- returns a process exit code (0 = all targets met, 1 = failures);
- scope: Player / Enemies / Boss frames 8-24 colors (opaque only);
         Doors + weapon_<id>_hand.png 8-16 colors (opaque only).

Run from anywhere:
    python art/scripts/check_art_colors.py
Output lines: color_checked= N, color_bad= N, BAD <path> colors=<n> expect=<range>.
Read-only: never writes any file.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"

FRAME_DIRS = ("Player", "Enemies", "Boss")
HAND_WEAPONS = ("pistol", "smg", "shotgun")
FRAME_RANGE = (8, 24)
DOOR_RANGE = (8, 16)


def colors(path):
    im = Image.open(path).convert("RGBA")
    arr = np.array(im)
    opaque = arr[arr[:, :, 3] > 0][:, :3]
    return int(len(set(map(tuple, opaque.tolist()))))


def rel(path):
    return path.relative_to(ROOT).as_posix()


def collect():
    files = []
    for sub in FRAME_DIRS:
        files.extend(sorted((SPRITES / sub).glob("*.png")))
    files.extend(sorted((SPRITES / "Doors").glob("*.png")))
    for w in HAND_WEAPONS:
        files.append(SPRITES / ("weapon_%s_hand.png" % w))
    return files


def main():
    print("art/scripts/check_art_colors.py - art/ART.md 4.2.1 sec 4.3 sprite colour-count check")
    print("targets: Player/Enemies/Boss %d-%d colors; Doors + weapon_*_hand %d-%d colors (opaque only)"
          % (FRAME_RANGE[0], FRAME_RANGE[1], DOOR_RANGE[0], DOOR_RANGE[1]))

    frame_files = set()
    for sub in FRAME_DIRS:
        frame_files.update((SPRITES / sub).glob("*.png"))
    door_files = set((SPRITES / "Doors").glob("*.png"))
    hand_files = {SPRITES / ("weapon_%s_hand.png" % w) for w in HAND_WEAPONS}

    bad = []
    missing = []
    checked = 0
    for path in collect():
        if not path.exists():
            missing.append(rel(path))
            bad.append((rel(path), -1, "missing"))
            continue
        checked += 1
        c = colors(path)
        if path in frame_files:
            lo, hi, label = FRAME_RANGE[0], FRAME_RANGE[1], "%d-%d" % FRAME_RANGE
        elif path in door_files or path in hand_files:
            lo, hi, label = DOOR_RANGE[0], DOOR_RANGE[1], "%d-%d" % DOOR_RANGE
        else:
            continue
        if not (lo <= c <= hi):
            bad.append((rel(path), c, label))

    print("color_scope_files= %d" % (checked + len(missing)))
    print("color_checked= %d" % checked)
    print("color_bad= %d" % len(bad))
    for path, c, label in bad:
        if c < 0:
            print("BAD %s missing (expect=%s)" % (path, label))
        else:
            print("BAD %s colors=%d expect=%s" % (path, c, label))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
