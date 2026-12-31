# -*- coding: utf-8 -*-
"""IT-003 scene round 2: street base scene generator (procedural PIL, 960x540, top-down 90deg).
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_scene_street_qwen.py）

Generates:
  client/Art/Sprites/Scenes/scene_street_01.png   960x540 RGBA (alpha all 255), A "clean night city" BASE scene

Spec: art/ART.md 3.4.0 §4.3 (基础街景) / §6.2, docs/design/roguelike-assets.md 0.9.0 §8.5.
Ported from the round-9 concept script and kept self-contained (no .cache path); deterministic
(same bytes on every run), hard-edged pixels, no text / numbers / logo / UI / watermark.

Content (fixed scene elements only; palette A: floor #1c2433, wall #2a3447, accent #4fd6de,
warm window #e3c98f, shadow #10151d):
  - 30x17 grid (32 px) 960x540 four-side shopfront wall band (awning + shadow, recessed windows, neon lines);
  - sidewalks / curbs / manholes / drain grates / traffic cones / street lamps;
  - S-curve center yellow dashed line + white lane line + stop lines + guide arrows + crosswalk;
  - 2 top-down traffic lights; wall / curb drop shadows (#10151d); top-left light source, hard shadows bottom-right.

NOT baked into this image (drawn by main.gd on top):
  - 6 rooftop buildings + 6 cars (independent props: art/scripts/draw_scene_props.py,
    prop_street_building_01..06.png / prop_street_car_01..06(_left).png, random per-room layout);
  - the dynamic door: right-wall door slot (x 928..959, y 238..301) stays plain wall band.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

W, H = 960, 540
TS = 32
COLS, ROWS = 30, 17
ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "client" / "Art" / "Sprites" / "Scenes" / "scene_street_01.png"


def rgb(h):
    if isinstance(h, tuple):
        return h[:3]
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(h):
    return rgb(h) + (255,)


def mix(c1, c2, t):
    a = rgb(c1) if isinstance(c1, str) else c1
    b = rgb(c2) if isinstance(c2, str) else c2
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def rect(d, x0, y0, x1, y1, c):
    d.rectangle([x0, y0, x1, y1], fill=c)


# 方向 A 简洁夜城（第 2–9 轮配色，色值不变；投影色按 art/ART.md 3.4.0 §4.3 = #10151d）
PAL = {
    'floor': '#1c2433', 'floor_speck': '#242e40',
    'sidewalk': '#252f42', 'curb': '#3a4760',
    'paint': '#6f7a89', 'paint_yellow': '#8a7f4a',
    'wall': '#2a3447', 'wall_dark': '#1f2838', 'wall_hi': '#38455e',
    'accent': '#4fd6de', 'accent_dim': '#2f8f97',
    'win_warm': '#e3c98f',
    'manhole': '#161d2b', 'manhole_rim': '#2a3447',
    'metal': '#5a6678', 'metal_dark': '#3a4354', 'metal_hi': '#7a889c',
    'lamp_halo': '#3a4a55', 'lamp_core': '#e3c98f',
    'trace': '#2f8f97', 'trace_node': '#4fd6de',
    'cone': '#e08a5a',
}


def shadow_col(pal):
    # hard drop shadow colour fixed by art/ART.md 3.4.0 §4.3 (scene / prop shadow #10151d)
    return rgb('#10151d')


# ============================================================ street floor
def draw_trace(d, pts, col, node):
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=col, width=1)
    for (px, py) in (pts[0], pts[-1]):
        rect(d, px - 2, py - 2, px + 2, py + 2, col)
        rect(d, px - 1, py - 1, px + 1, py + 1, node)
        rect(d, px, py, px, py, mix(node, '#ffffff', 0.5))


def draw_trace_cluster(d, main, branches, col, node):
    draw_trace(d, main, col, node)
    for br in branches:
        for i in range(len(br) - 1):
            d.line([br[i], br[i + 1]], fill=col, width=1)
        px, py = br[-1]
        rect(d, px - 2, py - 2, px + 2, py + 2, col)
        rect(d, px - 1, py - 1, px + 1, py + 1, node)
        rect(d, px, py, px, py, mix(node, '#ffffff', 0.5))


def draw_arrow(d, x, y, direction, col):
    if direction == 'right':
        rect(d, x, y + 4, x + 27, y + 11, col)
        d.polygon([(x + 27, y), (x + 43, y + 7), (x + 27, y + 15)], fill=col)
    else:
        rect(d, x + 16, y + 4, x + 43, y + 11, col)
        d.polygon([(x + 16, y), (x, y + 7), (x + 16, y + 15)], fill=col)


def draw_dashed_path(d, pts, dash, gap, width, col):
    segs = []
    total = 0.0
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        ln = math.hypot(x1 - x0, y1 - y0)
        if ln <= 0:
            continue
        segs.append((x0, y0, x1, y1, ln))
        total += ln

    def point_at(s):
        acc = 0.0
        for (x0, y0, x1, y1, ln) in segs:
            if s <= acc + ln:
                t = (s - acc) / ln
                return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            acc += ln
        return (segs[-1][2], segs[-1][3])

    s = 0.0
    while s < total:
        e = min(s + dash, total)
        steps = max(1, int((e - s) / 5))
        prev = point_at(s)
        for k in range(1, steps + 1):
            cur = point_at(s + (e - s) * k / steps)
            d.line([prev, cur], fill=col, width=width)
            prev = cur
        s += dash + gap


def draw_manhole(d, pal, mx, my):
    d.ellipse([mx, my, mx + 21, my + 21], fill=rgb(pal['manhole']))
    d.ellipse([mx + 2, my + 2, mx + 19, my + 19], fill=rgb(pal['manhole_rim']))
    d.ellipse([mx + 6, my + 6, mx + 15, my + 15], fill=rgb(pal['manhole']))
    for bx, by in ((mx + 4, my + 9), (mx + 15, my + 9), (mx + 9, my + 4), (mx + 9, my + 15)):
        rect(d, bx, by, bx + 1, by + 1, rgb(pal['manhole_rim']))


def draw_floor(d, pal, rng):
    f0, speck = pal['floor'], pal['floor_speck']
    rect(d, 32, 32, 927, 511, rgb(f0))
    for _ in range(420):
        px = rng.randrange(35, 925)
        py = rng.randrange(35, 509)
        rect(d, px, py, px, py, rgb(speck))
    for _ in range(220):
        px = rng.randrange(35, 925)
        py = rng.randrange(35, 509)
        rect(d, px, py, px + rng.randrange(0, 2), py + rng.randrange(0, 2),
             rgb(mix(f0, '#000000', 0.16)))

    # --- 人行道（北侧广场 y 36..195；南侧 y 460..507） ---
    sw = rgb(pal['sidewalk'])
    rect(d, 32, 36, 927, 195, sw)
    rect(d, 32, 460, 927, 507, sw)
    jc = rgb(mix(pal['sidewalk'], '#000000', 0.24))
    for x in range(96, 928, 64):
        rect(d, x, 38, x, 193, jc)
        rect(d, x, 462, x, 505, jc)
    for _ in range(240):
        px = rng.randrange(35, 925)
        py = rng.randrange(38, 193)
        rect(d, px, py, px, py, rgb(mix(pal['sidewalk'], '#000000', 0.14)))
    for _ in range(90):
        px = rng.randrange(35, 925)
        py = rng.randrange(462, 505)
        rect(d, px, py, px, py, rgb(mix(pal['sidewalk'], '#000000', 0.14)))

    # --- 路缘石 ---
    curb = rgb(pal['curb'])
    curb_hi = rgb(mix(pal['curb'], '#ffffff', 0.32))
    sc = shadow_col(pal)
    rect(d, 32, 196, 927, 203, curb)
    rect(d, 32, 196, 927, 197, curb_hi)
    rect(d, 32, 204, 927, 206, sc)
    rect(d, 32, 452, 927, 459, curb)
    rect(d, 32, 452, 927, 453, curb_hi)
    rect(d, 32, 460, 927, 462, sc)

    # --- 路面标线（S 弯中心黄虚线 + 车道线 + 双停止线 + 斑马线 + 3 导向箭头） ---
    py_ = rgb(pal['paint_yellow'])
    paint = rgb(pal['paint'])
    path = [(44, 328), (340, 328)]
    for i in range(1, 25):
        t = i / 24.0
        path.append((340 + 180 * t, 328 - 32 * (3 * t * t - 2 * t * t * t)))
    path += [(520, 296), (724, 296)]
    draw_dashed_path(d, path, 24, 20, 3, py_)
    draw_dashed_path(d, [(540, 374), (724, 374)], 16, 16, 2, paint)
    rect(d, 776, 210, 781, 292, paint)
    rect(d, 850, 300, 855, 448, paint)
    for y in range(214, 440, 16):
        rect(d, 800, y, 842, y + 7, paint)
    draw_arrow(d, 520, 242, 'right', paint)
    draw_arrow(d, 300, 382, 'left', paint)
    draw_arrow(d, 556, 405, 'left', paint)

    # --- 路侧科技细节（人行道电路刻线） ---
    col, node = rgb(pal['trace']), rgb(pal['trace_node'])
    for main, branches in [
        ([(96, 64), (120, 88), (156, 88), (178, 110), (178, 132)], [[(156, 88), (156, 70)]]),
        ([(300, 150), (324, 174), (360, 174), (382, 152)], []),
        ([(240, 474), (258, 474), (276, 492), (310, 492)], []),
    ]:
        draw_trace_cluster(d, main, branches, col, node)
    plus = rgb(mix(pal['sidewalk'], pal['accent'], 0.32))
    for px, py in ((400, 170), (640, 180), (420, 484), (600, 484)):
        rect(d, px - 2, py, px + 2, py, plus)
        rect(d, px, py - 2, px, py + 2, plus)
    for gx, gy in ((210, 140), (500, 160), (350, 486)):
        rect(d, gx, gy, gx + 1, gy + 1, col)
        rect(d, gx + 4, gy, gx + 5, gy + 1, node)
        rect(d, gx + 2, gy + 4, gx + 3, gy + 5, col)

    draw_manhole(d, pal, 408, 282)
    draw_manhole(d, pal, 660, 412)


# ============================================================ wall band (立体化底商墙带，沿用 r7)
def draw_wall_tile(d, pal, rng, tx, ty, kind):
    x, y = tx * TS, ty * TS
    rect(d, x, y, x + TS - 1, y + TS - 1, rgb(pal['wall']))
    seam = rgb(mix(pal['wall'], pal['wall_dark'], 0.55))
    rect(d, x + TS - 1, y, x + TS - 1, y + TS - 1, seam)
    rect(d, x, y + TS - 1, x + TS - 1, y + TS - 1, seam)
    rect(d, x + 1, y + 1, x + 29, y + 7, rgb(mix(pal['wall'], pal['wall_hi'], 0.32)))
    rect(d, x + 1, y + 1, x + 29, y + 1, rgb(mix(pal['wall_hi'], '#ffffff', 0.32)))
    rect(d, x + 1, y + 7, x + 29, y + 7, rgb(pal['wall_dark']))
    if rng.random() < 0.14:
        ax, ay = x + 8, y + 2
        rect(d, ax, ay, ax + 10, ay + 5, rgb(pal['metal_dark']))
        rect(d, ax + 1, ay + 1, ax + 9, ay + 4, rgb(pal['metal']))
        rect(d, ax + 3, ay + 2, ax + 6, ay + 3, rgb(pal['metal_dark']))
    rect(d, x + 1, y + 8, x + 29, y + 8, rgb(mix(pal['wall_dark'], '#000000', 0.2)))
    rect(d, x + 2, y + 9, x + 29, y + 21, rgb(pal['metal_dark']))
    rect(d, x + 2, y + 9, x + 2, y + 21, rgb(mix(pal['metal_hi'], pal['wall'], 0.25)))
    rect(d, x + 15, y + 9, x + 15, y + 21, rgb(mix(pal['metal_hi'], pal['wall'], 0.2)))
    for px in (x + 4, x + 17):
        if rng.random() < 0.10:
            cw = rgb(pal['win_warm'])
            rect(d, px, y + 10, px + 10, y + 20, cw)
            rect(d, px, y + 10, px + 10, y + 11, rgb(mix(cw, pal['wall_dark'], 0.45)))
            rect(d, px, y + 10, px, y + 20, rgb(mix(cw, pal['wall_dark'], 0.35)))
            rect(d, px + 2, y + 12, px + 8, y + 13, rgb(mix(cw, '#ffffff', 0.45)))
        else:
            base = mix(pal['wall_dark'], pal['wall_hi'], 0.34)
            rect(d, px, y + 10, px + 10, y + 20, rgb(base))
            rect(d, px, y + 10, px + 10, y + 11, rgb(mix(base, '#000000', 0.35)))
            rect(d, px, y + 10, px, y + 20, rgb(mix(base, '#000000', 0.28)))
            rect(d, px + 2, y + 12, px + 7, y + 13, rgb(mix(base, pal['accent'], 0.28)))
            rect(d, px + 1, y + 18, px + 8, y + 19, rgb(mix(base, pal['accent'], 0.14)))
    if (kind in ('top', 'bottom') and tx % 6 == 3) or (kind in ('left', 'right') and ty % 6 == 3):
        rect(d, x + 14, y + 10, x + 16, y + 20, rgb(mix(pal['accent'], pal['wall'], 0.55)))
        rect(d, x + 15, y + 10, x + 15, y + 20, rgb(pal['accent']))
        rect(d, x + 15, y + 10, x + 15, y + 12, rgb(mix(pal['accent'], '#ffffff', 0.5)))
    rect(d, x + 1, y + 22, x + 29, y + 22, rgb(mix(pal['wall_hi'], '#ffffff', 0.38)))
    rect(d, x + 1, y + 23, x + 29, y + 24, rgb(mix(pal['wall'], pal['wall_hi'], 0.5)))
    rect(d, x + 1, y + 25, x + 29, y + 26, rgb(mix(pal['wall_dark'], '#000000', 0.25)))
    if (kind in ('top', 'bottom') and tx % 4 == 1) or (kind in ('left', 'right') and ty % 4 == 1):
        rect(d, x + 3, y + 22, x + 26, y + 22, rgb(mix(pal['accent'], pal['wall'], 0.5)))
        rect(d, x + 3, y + 23, x + 26, y + 23, rgb(pal['accent']))
        rect(d, x + 3, y + 24, x + 26, y + 24, rgb(mix(pal['accent'], pal['wall'], 0.5)))
    rect(d, x + 1, y + 27, x + 29, y + 29, rgb(mix(pal['wall'], pal['wall_dark'], 0.45)))
    rect(d, x + 1, y + 27, x + 29, y + 27, rgb(pal['wall_dark']))


def draw_walls(d, pal, rng):
    for tx in range(COLS):
        draw_wall_tile(d, pal, rng, tx, 0, 'top')
        draw_wall_tile(d, pal, rng, tx, 16, 'bottom')
    for ty in range(1, 16):
        draw_wall_tile(d, pal, rng, 0, ty, 'left')
        draw_wall_tile(d, pal, rng, 29, ty, 'right')
    hi = rgb(mix(pal['wall_hi'], '#ffffff', 0.42))
    dark = rgb(pal['wall_dark'])
    neon = rgb(mix(pal['accent'], pal['wall'], 0.35))
    rect(d, 0, 0, 959, 1, hi)
    rect(d, 0, 0, 1, 539, hi)
    rect(d, 958, 0, 959, 539, dark)
    rect(d, 0, 538, 959, 539, dark)
    rect(d, 32, 30, 927, 30, rgb(mix(pal['wall_hi'], '#ffffff', 0.35)))
    rect(d, 32, 31, 927, 31, neon)
    rect(d, 30, 32, 30, 511, rgb(mix(pal['wall_hi'], '#ffffff', 0.35)))
    rect(d, 31, 32, 31, 511, neon)
    rect(d, 929, 32, 929, 511, rgb(mix(pal['wall_hi'], '#ffffff', 0.35)))
    rect(d, 928, 32, 928, 511, neon)
    rect(d, 32, 513, 927, 513, rgb(mix(pal['wall_hi'], '#ffffff', 0.35)))
    rect(d, 32, 512, 927, 512, neon)


def draw_lamp(d, pal, x, y):
    d.ellipse([x + 1, y + 1, x + 8, y + 8], fill=shadow_col(pal))
    halo = rgb(pal['lamp_halo'])
    for yy in range(y - 7, y + 8):
        for xx in range(x - 7, x + 8):
            if (xx + yy) % 2 == 0 and abs(xx - x) + abs(yy - y) <= 7:
                d.point((xx, yy), fill=halo)
    rect(d, x - 3, y - 3, x + 3, y + 3, rgb(pal['wall_dark']))
    rect(d, x - 1, y - 1, x + 1, y + 1, rgb(pal['lamp_core']))
    rect(d, x - 1, y - 1, x - 1, y - 1, mix(pal['lamp_core'], '#ffffff', 0.4))


def draw_traffic_light(d, pal, x, y, direction, lit):
    sc = shadow_col(pal)
    md = rgb(pal['metal_dark'])
    m = rgb(pal['metal'])
    mh = rgb(pal['metal_hi'])
    colors = {'red': '#ff5a5a', 'yellow': '#ffd24d', 'green': '#39ff88'}
    if direction == 'south':
        rect(d, x - 2, y - 2, x + 7, y + 7, sc)
        rect(d, x + 2, y + 8, x + 4, y + 20, sc)
        rect(d, x - 4, y + 20, x + 9, y + 42, sc)
        rect(d, x - 5, y - 5, x + 4, y + 4, md)
        rect(d, x - 3, y - 3, x + 2, y + 2, m)
        rect(d, x - 1, y - 1, x, y, rgb(pal['accent_dim']))
        rect(d, x - 1, y + 5, x + 1, y + 16, md)
        rect(d, x - 1, y + 5, x - 1, y + 16, mh)
        bx0, by0, bx1, by1 = x - 7, y + 17, x + 6, y + 39
    else:
        rect(d, x - 2, y - 2, x + 7, y + 7, sc)
        rect(d, x + 2, y - 20, x + 4, y - 8, sc)
        rect(d, x - 4, y - 42, x + 9, y - 20, sc)
        rect(d, x - 5, y - 5, x + 4, y + 4, md)
        rect(d, x - 3, y - 3, x + 2, y + 2, m)
        rect(d, x - 1, y - 1, x, y, rgb(pal['accent_dim']))
        rect(d, x - 1, y - 16, x + 1, y - 5, md)
        rect(d, x - 1, y - 16, x - 1, y - 5, mh)
        bx0, by0, bx1, by1 = x - 7, y - 39, x + 6, y - 17
    rect(d, bx0, by0, bx1, by1, md)
    rect(d, bx0 + 1, by0 + 1, bx1 - 1, by1 - 1, rgb(mix(pal['metal_dark'], '#000000', 0.35)))
    lamps = (('red', by0 + 2), ('yellow', by0 + 9), ('green', by0 + 16))
    for name, ly in lamps:
        c = colors[name]
        if name == lit:
            gcol = rgb(mix(c, pal['floor'], 0.6))
            for yy in range(ly - 4, ly + 10):
                for xx in range(bx0 - 4, bx1 + 5):
                    if (xx + yy) % 2 == 0 and abs(xx - x) + abs(yy - (ly + 2)) <= 9:
                        d.point((xx, yy), fill=gcol)
            rect(d, x - 3, ly, x + 2, ly + 4, rgb(mix(c, '#000000', 0.3)))
            rect(d, x - 2, ly + 1, x + 1, ly + 3, rgb(c))
            rect(d, x - 2, ly + 1, x - 1, ly + 1, rgb(mix(c, '#ffffff', 0.5)))
        else:
            rect(d, x - 3, ly, x + 2, ly + 4, rgb(mix(c, '#000000', 0.68)))


def draw_cone(d, pal, x, y):
    rect(d, x + 2, y + 2, x + 10, y + 10, shadow_col(pal))
    cone = rgb(pal['cone'])
    rect(d, x, y, x + 8, y + 8, cone)
    d.ellipse([x + 2, y + 2, x + 6, y + 6], fill=rgb(mix(pal['paint'], '#ffffff', 0.35)))
    rect(d, x + 4, y + 4, x + 4, y + 4, rgb(mix(cone, '#000000', 0.35)))


def draw_drain(d, pal, x, y):
    rect(d, x, y, x + 19, y + 7, rgb(mix(pal['floor'], '#000000', 0.35)))
    for k in range(0, 4):
        rect(d, x + 2 + k * 5, y + 2, x + 3 + k * 5, y + 5,
             rgb(mix(pal['floor'], pal['wall_hi'], 0.55)))


# ============================================================ fixed street furniture (no buildings / cars)
def draw_fixed_items(d, pal):
    # 2 盏路灯
    draw_lamp(d, pal, 120, 168)
    draw_lamp(d, pal, 700, 480)
    # 2 个俯视红绿灯（北绿灯 / 南红灯）
    draw_traffic_light(d, pal, 858, 176, 'south', 'green')
    draw_traffic_light(d, pal, 780, 480, 'north', 'red')
    # 交通锥 + 路缘排水格栅
    draw_cone(d, pal, 750, 210)
    draw_cone(d, pal, 750, 226)
    for dx in (180, 460, 620):
        draw_drain(d, pal, dx, 208)


# ============================================================ main room (960x540 base scene)
def render_scene():
    pal = PAL
    rng = random.Random(20261237)
    img = Image.new("RGB", (W, H), rgb(pal["floor"]))
    d = ImageDraw.Draw(img)
    draw_floor(d, pal, rng)
    # 墙带内缘向街面投影（外挑雨棚投影 8px，压到人行道）
    sc = shadow_col(pal)
    rect(d, 32, 32, 927, 39, sc)
    rect(d, 32, 32, 39, 511, sc)
    draw_fixed_items(d, pal)
    draw_walls(d, pal, rng)
    # NOTE: base scene only -- no buildings, no cars, no dynamic door are baked here.
    # Right-wall door slot (x 928..959, y 238..301) stays plain wall band; main.gd draws
    # prop_street_building_* / prop_street_car_* and door_<theme>_<state>.png on top.
    return img.convert("RGBA")


# colours that exist only in the 6 buildings / 6 cars (guard: none may remain in the base scene)
BUILDING_ONLY_COLOURS = ('#34405a', '#2e3a50', '#465572', '#3f4d66', '#1e2738')
CAR_ONLY_COLOURS = ('#3c4a63', '#415a6e', '#49545f', '#465663', '#5a5342', '#2f3a4f')


def main():
    img = render_scene()
    assert img.mode == "RGBA" and img.size == (W, H), (img.mode, img.size)
    assert img.getchannel("A").getextrema() == (255, 255), "scene_street_01.png must be fully opaque"
    present = {c for _, c in img.convert("RGB").getcolors(maxcolors=1 << 20)}
    for hx in BUILDING_ONLY_COLOURS:
        assert rgb(hx) not in present, "building residue colour found: %s" % hx
    for hx in CAR_ONLY_COLOURS:
        assert rgb(hx) not in present, "car residue colour found: %s" % hx
    slot_cols = {c for _, c in img.crop((928, 238, 960, 302)).convert('RGB').getcolors(maxcolors=1 << 20)}
    for hx in ('#ff3b5c', '#39ff88'):
        assert rgb(hx) not in slot_cols, "door status colour baked into door slot: %s" % hx
    assert rgb('#10151d') in present, "scene shadow colour #10151d missing"
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH, format="PNG", optimize=False)
    print("scene_street_01.png size=%dx%d mode=%s alpha=255 colors=%d base_scene=1"
          % (W, H, img.mode, len(present)))
    print("scene_written= 1")


if __name__ == "__main__":
    main()
