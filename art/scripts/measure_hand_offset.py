# -*- coding: utf-8 -*-
"""IT-020 one-off read-only measurement: 8-direction hand (glove) block offsets.

Measures the hand-block bbox centre relative to pivot (32, 52) on the new
3/4-view player frames (player_<hold>_idle_<dir>_01.png) for all 8 directions,
emitting table B-1 (one-handed) and table C (two-handed) rows for ART.md /
client/main.gd backfill. Never writes any png.

Hand block = largest 4-connected interior cyan cluster in the hand zone
(centroid y in [20, 42], size >= 2 px); when the direction's anchor side
(right for n/ne/e/se, left for s/sw/w/nw) has a cluster of >= 3 px, the largest
cluster on that side is used. Centre = inclusive bbox centre ((x0+x1+1)/2).
"""
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PLAYER = ROOT / "client" / "Art" / "Sprites" / "Player"
DIRS = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
RIGHT_DIRS = {"n", "ne", "e", "se"}
PIVOT = (32, 52)


def _interior(opaque):
    er = opaque.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            er &= np.roll(np.roll(opaque, dy, 0), dx, 1)
    return er


def _components(mask):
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


def hand_block(path, direction):
    arr = np.array(Image.open(path).convert("RGBA"))
    op = arr[:, :, 3] >= 128
    rgb = arr[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    cyan = op & (g >= 110) & (b >= 110) & (g - r >= 25) & (b - r >= 25)
    hc = cyan & _interior(op)
    cand = []
    for pts in _components(hc):
        if len(pts) < 2:
            continue
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        cy = float(np.mean(ys))
        if 20 <= cy <= 42:
            cand.append((len(pts), float(np.mean(xs)), xs, ys))
    if not cand:
        return None
    right = direction in RIGHT_DIRS
    side = [c for c in cand if (c[1] > PIVOT[0] if right else c[1] < PIVOT[0]) and c[0] >= 3]
    best = max(side if side else cand, key=lambda c: c[0])
    xs, ys = best[2], best[3]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cx = (x0 + x1 + 1) / 2.0
    cy = (y0 + y1 + 1) / 2.0
    return {
        "area": best[0], "bbox": (x0, y0, x1, y1),
        "dx": cx - PIVOT[0], "dy": cy - PIVOT[1], "cx": cx, "cy": cy,
    }


def measure(hold):
    rows = {}
    for d in DIRS:
        p = PLAYER / ("player_%s_idle_%s_01.png" % (hold, d))
        rows[d] = hand_block(p, d)
    return rows


def main():
    for hold, label in (("one", "B-1 (one-handed)"), ("two", "C (two-handed)")):
        print("== %s ==" % label)
        rows = measure(hold)
        for d in DIRS:
            hb = rows[d]
            if hb is None:
                print("%-3s MISSING" % d)
                continue
            print("%-3s bbox=x[%d,%d] y[%d,%d] offset=(%+.1f, %+.1f) landing=(%.1f, %.1f) area=%d"
                  % (d, hb["bbox"][0], hb["bbox"][2], hb["bbox"][1], hb["bbox"][3],
                     hb["dx"], hb["dy"], PIVOT[0] + hb["dx"], PIVOT[1] + hb["dy"], hb["area"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
