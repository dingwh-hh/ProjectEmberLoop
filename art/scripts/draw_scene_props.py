# -*- coding: utf-8 -*-
"""IT-003 scene round 2: street props — 6 rooftop buildings + 12 cars (6 styles, right + left).

Generates 18 PNGs into client/Art/Sprites/Props/ (top-down 90deg, transparent RGBA, binary alpha):
  buildings (body at canvas top-left (0, 0), canvas = body + 8 px right/bottom shadow extension):
    prop_street_building_01.png  72x72   (body 64x64)  rooftop: AC units / skylight / water tank / neon sign
    prop_street_building_02.png  72x104  (body 64x96)  tower: raised core / helipad / water tank / neon sign / antenna
    prop_street_building_03.png  104x72  (body 96x64)  wide slab: 3 AC units / 3-pane skylight / neon sign
    prop_street_building_04.png  72x72   (body 64x64)  square neon frame / twin round water tanks
    prop_street_building_05.png  72x72   (body 64x64)  large round glass dome skylight
    prop_street_building_06.png  104x104 (body 96x96)  super tower: ring walkway / big helipad / 4 AC / 2 tanks / 2 signs
    shadow: #10151d hard drop shadow +8/+8.
  cars (body 64x32 at canvas top-left (0, 0), canvas 72x40, right/bottom 8 px holds the shadow):
    prop_street_car_01.png .. _06.png        right-facing
    prop_street_car_01_left.png .. _06_left.png  left-facing (body mirrored; shadow stays bottom-right)
    styles: 01 sedan / 02 sports / 03 van / 04 pickup / 05 taxi (roof checker lamp, no text) / 06 hover
    shadow: #10151d hard drop shadow +4/+4 (hover +5/+6).

Spec: art/ART.md 3.4.0 §4.3 / §6.2, docs/design/roguelike-assets.md 0.9.0 §8.4.
Palette: round-9 concept "A clean night city" (floor #1c2433, wall #2a3447, accent #4fd6de,
warm window #e3c98f, headlight #4fd6de, taillight #c96a6a, shadow #10151d).
RGBA, binary alpha, non-empty, 8-24 colors (opaque only), deterministic (same bytes every run), no text.
"""
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites" / "Props"

SHADOW = "#10151d"
MIN_COLORS = 8
MAX_COLORS = 24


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


PAL = {
    'name': '简洁夜城',
    'floor': '#1c2433', 'floor_speck': '#242e40',
    'sidewalk': '#252f42', 'curb': '#3a4760',
    'paint': '#6f7a89', 'paint_yellow': '#8a7f4a',
    'wall': '#2a3447', 'wall_dark': '#1f2838', 'wall_hi': '#38455e',
    'accent': '#4fd6de', 'accent_dim': '#2f8f97',
    'win_warm': '#e3c98f', 'win_dark': '#1f2838',
    'cars': [('#2f3a4f', '#3c4a63'), ('#3a4a5e', '#4a5c73'),
             ('#443a4a', '#544a5e'), ('#34414d', '#44525f')],
    'head': '#4fd6de', 'tail': '#c96a6a',
    'manhole': '#161d2b', 'manhole_rim': '#2a3447',
    'roof': '#34405a', 'roof_dark': '#232c3e', 'roof_hi': '#465572',
    'roof2': '#2e3a50', 'roof2_dark': '#1e2738', 'roof2_hi': '#3f4d66',
    'metal': '#5a6678', 'metal_dark': '#3a4354', 'metal_hi': '#7a889c',
    'panel_l': '#4f5c72', 'panel_r': '#465267', 'status': '#e05555',
    'lamp_halo': '#3a4a55', 'lamp_core': '#e3c98f',
    'trace': '#2f8f97', 'trace_node': '#4fd6de',
    'cone': '#e08a5a',
}


def shadow_col(pal):
    # hard drop shadow colour fixed by art/ART.md 3.4.0 §4.3 (scene / prop shadow #10151d)
    return rgb(SHADOW)




def _glass(pal):
    return rgba(mix(pal['wall_dark'], '#000000', 0.3))


def sprite_sedan(pal):
    """1 紧凑轿车（原有风格延续）：圆角车身 + 大车顶 + 双挡风玻璃。"""
    body, roof = '#2f3a4f', '#3c4a63'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 31], radius=6, fill=rgba(body),
                        outline=rgba(mix(body, pal['wall_hi'], 0.55)))
    d.rounded_rectangle([16, 5, 44, 26], radius=4, fill=rgba(roof))
    rect(d, 45, 7, 51, 24, _glass(pal))
    rect(d, 12, 8, 16, 23, _glass(pal))
    rect(d, 58, 5, 62, 9, rgba(pal['head']))
    rect(d, 58, 22, 62, 26, rgba(pal['head']))
    rect(d, 1, 6, 3, 10, rgba(pal['tail']))
    rect(d, 1, 21, 3, 25, rgba(pal['tail']))
    for wx in (14, 42):
        rect(d, wx, 0, wx + 8, 1, rgba(pal['wall_dark']))
        rect(d, wx, 30, wx + 8, 31, rgba(pal['wall_dark']))
    rect(d, 20, 8, 40, 9, rgba(mix(roof, pal['wall_hi'], 0.5)))
    return img


def sprite_sports(pal):
    """2 跑车：尖头楔形车身 + 小座舱 + 尾翼 + 引擎盖散热线。"""
    body, roof = '#33485a', '#415a6e'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(2, 11), (12, 5), (52, 5), (61, 9), (63, 15), (63, 16),
           (61, 22), (52, 26), (12, 26), (2, 20)]
    d.polygon(pts, fill=rgba(body), outline=rgba(mix(body, pal['wall_hi'], 0.6)))
    rect(d, 44, 9, 58, 22, rgba(mix(body, roof, 0.5)))
    rect(d, 47, 12, 47, 19, rgba(mix(body, '#000000', 0.3)))
    rect(d, 51, 12, 51, 19, rgba(mix(body, '#000000', 0.3)))
    d.rounded_rectangle([20, 8, 40, 23], radius=4, fill=rgba(roof))
    rect(d, 40, 10, 44, 21, _glass(pal))
    rect(d, 18, 11, 21, 20, _glass(pal))
    # 尾翼
    rect(d, 1, 6, 4, 25, rgba(roof))
    rect(d, 1, 6, 4, 6, rgba(mix(roof, pal['wall_hi'], 0.5)))
    rect(d, 0, 8, 1, 11, rgba(pal['tail']))
    rect(d, 0, 20, 1, 23, rgba(pal['tail']))
    # 细长头灯
    rect(d, 58, 10, 61, 12, rgba(pal['head']))
    rect(d, 58, 19, 61, 21, rgba(pal['head']))
    for wx in (16, 40):
        rect(d, wx, 4, wx + 8, 5, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
        rect(d, wx, 26, wx + 8, 27, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    rect(d, 24, 10, 36, 11, rgba(mix(roof, pal['wall_hi'], 0.5)))
    return img


def sprite_van(pal):
    """3 厢式面包车 / 小货车：方盒车身 + 长货厢顶（带肋条）+ 大挡风玻璃 + 后视镜。"""
    body, roof = '#3b4553', '#49545f'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 31], radius=3, fill=rgba(body),
                        outline=rgba(mix(body, pal['wall_hi'], 0.55)))
    # 货厢顶
    d.rounded_rectangle([6, 4, 39, 27], radius=2, fill=rgba(roof))
    for rx in (14, 22, 30):
        rect(d, rx, 6, rx, 25, rgba(mix(roof, body, 0.45)))
    rect(d, 8, 6, 37, 6, rgba(mix(roof, pal['wall_hi'], 0.45)))
    rect(d, 6, 4, 6, 27, rgba(mix(body, '#000000', 0.35)))
    # 驾驶室
    d.rounded_rectangle([40, 4, 55, 27], radius=2, fill=rgba(roof))
    rect(d, 49, 6, 55, 25, _glass(pal))
    rect(d, 41, 7, 44, 24, _glass(pal))
    # 后视镜
    rect(d, 47, 1, 50, 2, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    rect(d, 47, 29, 50, 30, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    # 车灯
    rect(d, 59, 4, 62, 8, rgba(pal['head']))
    rect(d, 59, 23, 62, 27, rgba(pal['head']))
    rect(d, 0, 4, 2, 8, rgba(pal['tail']))
    rect(d, 0, 23, 2, 27, rgba(pal['tail']))
    for wx in (10, 44):
        rect(d, wx, 0, wx + 9, 1, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
        rect(d, wx, 30, wx + 9, 31, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    return img


def sprite_pickup(pal):
    """4 皮卡：前半驾驶室 + 后半敞开货斗（带斗栏 / 尾门 / 斗内肋条）。"""
    body, roof = '#36434f', '#465663'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 31], radius=5, fill=rgba(body),
                        outline=rgba(mix(body, pal['wall_hi'], 0.55)))
    # 货斗
    rect(d, 4, 5, 23, 26, rgba(mix(body, '#000000', 0.32)))
    rail = rgba(mix(roof, pal['wall_hi'], 0.35))
    rect(d, 4, 5, 23, 5, rail)
    rect(d, 4, 26, 23, 26, rail)
    rect(d, 4, 5, 4, 26, rail)
    rect(d, 23, 5, 23, 26, rail)
    for bx in (10, 16):
        rect(d, bx, 8, bx, 23, rgba(mix(body, roof, 0.35)))
    rect(d, 1, 6, 3, 25, rgba(mix(roof, body, 0.4)))
    rect(d, 0, 7, 0, 11, rgba(pal['tail']))
    rect(d, 0, 20, 0, 24, rgba(pal['tail']))
    # 驾驶室
    d.rounded_rectangle([26, 4, 49, 27], radius=3, fill=rgba(roof))
    rect(d, 49, 6, 55, 25, _glass(pal))
    rect(d, 25, 7, 27, 24, _glass(pal))
    rect(d, 31, 8, 44, 9, rgba(mix(roof, pal['wall_hi'], 0.5)))
    rect(d, 58, 5, 62, 9, rgba(pal['head']))
    rect(d, 58, 22, 62, 26, rgba(pal['head']))
    for wx in (8, 42):
        rect(d, wx, 0, wx + 9, 1, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
        rect(d, wx, 30, wx + 9, 31, rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    return img


def sprite_taxi(pal):
    """5 出租车：暖灰车身 + 车顶灯牌（暖白灯箱 + 棋盘格，纯图形无文字）+ 引擎盖 / 后备箱暖色块。"""
    body, roof = '#4a4436', '#5a5342'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 31], radius=6, fill=rgba(body),
                        outline=rgba(mix(body, pal['wall_hi'], 0.55)))
    d.rounded_rectangle([16, 5, 44, 26], radius=4, fill=rgba(roof))
    rect(d, 45, 7, 51, 24, _glass(pal))
    rect(d, 12, 8, 16, 23, _glass(pal))
    # 车顶灯牌（暖白灯箱 + 2×2 棋盘格 + 1px 暗晕）
    rect(d, 25, 10, 39, 21, rgba(mix(pal['lamp_core'], roof, 0.5)))
    rect(d, 26, 11, 38, 20, rgba(pal['lamp_core']))
    chk = rgba(mix(pal['wall_dark'], '#000000', 0.2))
    rect(d, 28, 13, 31, 15, chk)
    rect(d, 33, 13, 36, 15, chk)
    rect(d, 28, 17, 31, 19, chk)
    rect(d, 33, 17, 36, 19, chk)
    # 引擎盖 / 后备箱暖色块
    rect(d, 48, 11, 55, 14, rgba(mix(pal['lamp_core'], body, 0.5)))
    rect(d, 48, 18, 55, 21, rgba(mix(pal['lamp_core'], body, 0.5)))
    rect(d, 58, 5, 62, 9, rgba(pal['head']))
    rect(d, 58, 22, 62, 26, rgba(pal['head']))
    rect(d, 1, 6, 3, 10, rgba(pal['tail']))
    rect(d, 1, 21, 3, 25, rgba(pal['tail']))
    for wx in (14, 42):
        rect(d, wx, 0, wx + 8, 1, rgba(pal['wall_dark']))
        rect(d, wx, 30, wx + 8, 31, rgba(pal['wall_dark']))
    rect(d, 20, 8, 40, 9, rgba(mix(roof, pal['wall_hi'], 0.5)))
    return img


def sprite_hover(pal):
    """6 赛博悬浮车：椭圆舱体 + 青色底光轮廓 + 玻璃座舱 + 尾部双推进灯（无车轮）。"""
    body = '#2f3a4f'
    img = Image.new('RGBA', (64, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 底光轮廓
    d.rounded_rectangle([3, 2, 60, 29], radius=12,
                        fill=rgba(mix(pal['accent'], pal['floor'], 0.55)))
    # 舱体
    d.rounded_rectangle([5, 4, 58, 27], radius=10, fill=rgba(body),
                        outline=rgba(mix(body, pal['wall_hi'], 0.6)))
    # 玻璃座舱 + 斜向高光
    d.ellipse([22, 7, 44, 24], fill=rgba(mix(pal['wall_dark'], '#000000', 0.3)))
    d.ellipse([25, 9, 33, 12], fill=rgba(mix(pal['accent'], '#ffffff', 0.35)))
    rect(d, 33, 10, 34, 21, rgba(mix(pal['wall_dark'], '#000000', 0.45)))
    # 尾部推进灯
    rect(d, 7, 10, 10, 12, rgba(pal['head']))
    rect(d, 7, 19, 10, 21, rgba(pal['head']))
    # 前部传感器灯
    rect(d, 54, 13, 56, 18, rgba(pal['head']))
    # 侧翼
    rect(d, 28, 2, 36, 3, rgba(mix(body, pal['accent'], 0.45)))
    rect(d, 28, 28, 36, 29, rgba(mix(body, pal['accent'], 0.45)))
    # 舱顶条
    rect(d, 14, 14, 22, 17, rgba(mix(body, pal['wall_hi'], 0.55)))
    return img


CAR_SPRITES = {
    'sedan': sprite_sedan,
    'sports': sprite_sports,
    'van': sprite_van,
    'pickup': sprite_pickup,
    'taxi': sprite_taxi,
    'hover': sprite_hover,
}
CAR_ORDER = ['sedan', 'sports', 'van', 'pickup', 'taxi', 'hover']


def draw_car_style(img, d, pal, x, y, style='sedan', facing='right'):
    # 右下硬投影（统一光源左上；悬浮车投影更大偏移 +5/+6）
    if style == 'hover':
        d.rounded_rectangle([x + 5, y + 6, x + 65, y + 35], radius=12, fill=shadow_col(pal))
    else:
        d.rounded_rectangle([x + 4, y + 4, x + 67, y + 35], radius=6, fill=shadow_col(pal))
    spr = CAR_SPRITES[style](pal)
    if facing == 'left':
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(spr, (x, y), spr)


# ============================================================ buildings (6 座，屋顶俯视)
def roof_base(d, pal, x, y, w, h):
    """统一屋顶基底：右下 +8/+8 硬投影 + 女儿墙（受光 / 背光棱边）+ 屋面分格 + 颗粒 + 顶部边缘灯带。"""
    d.rounded_rectangle([x + 8, y + 8, x + w - 1, y + h - 1], radius=3, fill=shadow_col(pal))
    fx0, fy0, fx1, fy1 = x + 3, y + 3, x + w - 7, y + h - 7
    rect(d, fx0, fy0, fx1, fy1, rgb(pal['roof_hi']))
    rect(d, fx0, fy0, fx1, fy0 + 1, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, fx0, fy0, fx0 + 1, fy1, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, fx1 - 1, fy0, fx1, fy1, rgb(pal['roof_dark']))
    rect(d, fx0, fy1 - 1, fx1, fy1, rgb(pal['roof_dark']))
    rx0, ry0, rx1, ry1 = x + 7, y + 7, x + w - 11, y + h - 11
    rect(d, rx0, ry0, rx1, ry1, rgb(pal['roof']))
    rect(d, rx0, ry0, rx1, ry0 + 1, rgb(pal['roof_dark']))
    rect(d, rx0, ry0, rx0 + 1, ry1, rgb(pal['roof_dark']))
    for gx in range(rx0 + 11, rx1, 11):
        rect(d, gx, ry0 + 2, gx, ry1, rgb(mix(pal['roof'], pal['roof_dark'], 0.35)))
    for gy in range(ry0 + 11, ry1, 11):
        rect(d, rx0 + 2, gy, rx1, gy, rgb(mix(pal['roof'], pal['roof_dark'], 0.35)))
    rng = random.Random(7)
    for _ in range((w * h) // 40):
        px = rng.randrange(rx0 + 2, rx1)
        py = rng.randrange(ry0 + 2, ry1)
        d.point((px, py), fill=rgb(mix(pal['roof'], pal['roof_hi'], 0.5)))
    rect(d, fx0 + 3, fy0 + 2, fx1 - 3, fy0 + 2, rgb(pal['accent']))
    rect(d, fx0 + 1, fy0 + 2, fx0 + 2, fy0 + 2, rgb(mix(pal['accent'], '#ffffff', 0.4)))
    return (fx0, fy0, fx1, fy1, rx0, ry0, rx1, ry1)


def ac_unit(d, pal, ax, ay):
    rect(d, ax + 1, ay + 1, ax + 15, ay + 11, rgb(mix(pal['roof'], '#000000', 0.35)))
    rect(d, ax, ay, ax + 14, ay + 10, rgb(pal['metal']))
    rect(d, ax, ay, ax + 14, ay, rgb(pal['metal_hi']))
    rect(d, ax + 1, ay + 1, ax + 13, ay + 9, rgb(mix(pal['metal'], pal['metal_hi'], 0.4)))
    d.ellipse([ax + 3, ay + 2, ax + 10, ay + 8], fill=rgb(pal['metal_dark']))
    rect(d, ax + 6, ay + 4, ax + 7, ay + 6, rgb(pal['metal_hi']))
    rect(d, ax + 11, ay + 3, ax + 12, ay + 7, rgb(pal['metal_dark']))


def water_tank(d, pal, cx, cy, r=7):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(pal['roof_hi']))
    d.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], fill=rgb(pal['roof_dark']))
    d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3],
              fill=rgb(mix(pal['metal'], pal['roof'], 0.4)))
    rect(d, cx - 2, cy - 2, cx, cy, rgb(pal['metal_hi']))


def skylight(d, pal, sx0, sy0, w, h, panes=1):
    rect(d, sx0, sy0, sx0 + w, sy0 + h, rgb(pal['metal_dark']))
    rect(d, sx0 + 1, sy0 + 1, sx0 + w - 1, sy0 + h - 1,
         rgb(mix(pal['accent'], pal['roof_dark'], 0.62)))
    for i in range(0, min(w, h) - 4):
        rect(d, sx0 + 3 + i, sy0 + h - 3 - i, sx0 + 4 + i, sy0 + h - 3 - i,
             rgb(mix(pal['accent'], '#ffffff', 0.5)))
    rect(d, sx0, sy0, sx0 + w, sy0, rgb(pal['metal_hi']))
    for k in range(1, panes):
        mx = sx0 + int(w * k / panes)
        rect(d, mx, sy0 + 1, mx, sy0 + h - 1, rgb(pal['metal_dark']))


def neon_sign(d, pal, bx0, by0, bx1, by1):
    w = bx1 - bx0
    rect(d, bx0 - 1, by0 - 1, bx1 + 1, by1 + 1, rgb(mix(pal['accent'], pal['roof'], 0.55)))
    rect(d, bx0, by0, bx1, by1, rgb(pal['roof_dark']))
    b1 = bx0 + max(2, int(w * 0.06))
    b2 = bx0 + int(w * 0.30)
    b3 = bx0 + int(w * 0.50)
    b4 = bx0 + int(w * 0.76)
    rect(d, b1 + 1, by0 + 2, b2 + 1, by1 - 2, rgb(mix(pal['accent'], pal['roof_dark'], 0.55)))
    rect(d, b1, by0 + 2, b2, by1 - 2, rgb(pal['accent']))
    rect(d, b2 + 2, by0 + 2, b3, by1 - 2, rgb(mix(pal['accent'], '#ffffff', 0.35)))
    rect(d, b3 + 2, by0 + 2, b4, by1 - 2, rgb(pal['accent']))
    rect(d, b4 + 2, by0 + 2, bx1 - 2, by1 - 2, rgb(mix(pal['accent'], pal['roof'], 0.45)))
    rect(d, b1 + 2, by0 + 3, b2 - 2, by0 + 3, rgb(mix(pal['accent'], '#ffffff', 0.5)))


def draw_building(d, pal, x, y):
    """楼 1（64×64 屋顶楼，第 5 轮已认可，原样保留）。"""
    d.rounded_rectangle([x + 8, y + 8, x + 63, y + 63], radius=3, fill=shadow_col(pal))
    fx0, fy0, fx1, fy1 = x + 3, y + 3, x + 57, y + 57
    rect(d, fx0, fy0, fx1, fy1, rgb(pal['roof_hi']))
    rect(d, fx0, fy0, fx1, fy0 + 1, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, fx0, fy0, fx0 + 1, fy1, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, fx1 - 1, fy0, fx1, fy1, rgb(pal['roof_dark']))
    rect(d, fx0, fy1 - 1, fx1, fy1, rgb(pal['roof_dark']))
    rx0, ry0, rx1, ry1 = x + 7, y + 7, x + 53, y + 53
    rect(d, rx0, ry0, rx1, ry1, rgb(pal['roof']))
    rect(d, rx0, ry0, rx1, ry0 + 1, rgb(pal['roof_dark']))
    rect(d, rx0, ry0, rx0 + 1, ry1, rgb(pal['roof_dark']))
    for gx in range(rx0 + 11, rx1, 11):
        rect(d, gx, ry0 + 2, gx, ry1, rgb(mix(pal['roof'], pal['roof_dark'], 0.35)))
    for gy in range(ry0 + 11, ry1, 11):
        rect(d, rx0 + 2, gy, rx1, gy, rgb(mix(pal['roof'], pal['roof_dark'], 0.35)))
    rng = random.Random(7)
    for _ in range(70):
        px = rng.randrange(rx0 + 2, rx1)
        py = rng.randrange(ry0 + 2, ry1)
        d.point((px, py), fill=rgb(mix(pal['roof'], pal['roof_hi'], 0.5)))
    rect(d, fx0 + 3, fy0 + 2, fx1 - 3, fy0 + 2, rgb(pal['accent']))
    rect(d, fx0 + 1, fy0 + 2, fx0 + 2, fy0 + 2, rgb(mix(pal['accent'], '#ffffff', 0.4)))
    ac_unit(d, pal, x + 11, y + 13)
    ac_unit(d, pal, x + 36, y + 11)
    rect(d, x + 17, y + 23, x + 18, y + 33, rgb(pal['metal_dark']))
    rect(d, x + 17, y + 23, x + 17, y + 33, rgb(pal['metal_hi']))
    rect(d, x + 15, y + 33, x + 20, y + 36, rgb(pal['metal_dark']))
    rect(d, x + 16, y + 34, x + 19, y + 35, rgb(pal['metal']))
    skylight(d, pal, x + 10, y + 38, 14, 10)
    water_tank(d, pal, x + 43, y + 37, 7)
    rect(d, x + 29, y + 24, x + 37, y + 32, rgb(pal['metal_dark']))
    rect(d, x + 30, y + 25, x + 36, y + 31, rgb(pal['metal']))
    rect(d, x + 32, y + 27, x + 34, y + 28, rgb(pal['metal_dark']))
    neon_sign(d, pal, x + 10, y + 45, x + 51, y + 54)


def draw_building2(d, pal, x, y):
    """楼 2（64×96 高层塔楼，第 7 轮已认可，原样保留）：中央抬升核心 + 直升机坪 + 水箱 + 霓虹签 + 天线。"""
    d.rounded_rectangle([x + 8, y + 8, x + 63, y + 95], radius=3, fill=shadow_col(pal))
    fx0, fy0, fx1, fy1 = x + 3, y + 3, x + 57, y + 89
    rect(d, fx0, fy0, fx1, fy1, rgb(pal['roof2_hi']))
    rect(d, fx0, fy0, fx1, fy0 + 1, rgb(mix(pal['roof2_hi'], '#ffffff', 0.38)))
    rect(d, fx0, fy0, fx0 + 1, fy1, rgb(mix(pal['roof2_hi'], '#ffffff', 0.38)))
    rect(d, fx1 - 1, fy0, fx1, fy1, rgb(pal['roof2_dark']))
    rect(d, fx0, fy1 - 1, fx1, fy1, rgb(pal['roof2_dark']))
    rx0, ry0, rx1, ry1 = x + 7, y + 7, x + 53, y + 85
    rect(d, rx0, ry0, rx1, ry1, rgb(pal['roof2']))
    rect(d, rx0, ry0, rx1, ry0 + 1, rgb(pal['roof2_dark']))
    rect(d, rx0, ry0, rx0 + 1, ry1, rgb(pal['roof2_dark']))
    for gx in range(rx0 + 11, rx1, 11):
        rect(d, gx, ry0 + 2, gx, ry1, rgb(mix(pal['roof2'], pal['roof2_dark'], 0.35)))
    for gy in range(ry0 + 11, ry1, 11):
        rect(d, rx0 + 2, gy, rx1, gy, rgb(mix(pal['roof2'], pal['roof2_dark'], 0.35)))
    rng = random.Random(11)
    for _ in range(90):
        px = rng.randrange(rx0 + 2, rx1)
        py = rng.randrange(ry0 + 2, ry1)
        d.point((px, py), fill=rgb(mix(pal['roof2'], pal['roof2_hi'], 0.5)))
    rect(d, fx0 + 3, fy0 + 2, fx1 - 3, fy0 + 2, rgb(pal['accent']))
    rect(d, fx0 + 2, fy0 + 3, fx0 + 2, fy1 - 3, rgb(mix(pal['accent'], pal['roof2'], 0.35)))
    rect(d, fx0 + 1, fy0 + 2, fx0 + 2, fy0 + 2, rgb(mix(pal['accent'], '#ffffff', 0.4)))
    ac_unit(d, pal, x + 10, y + 11)
    ac_unit(d, pal, x + 34, y + 11)
    cx0, cy0, cx1, cy1 = x + 14, y + 26, x + 46, y + 58
    rect(d, cx0, cy0, cx1, cy1, rgb(pal['roof2_dark']))
    rect(d, cx0 + 1, cy0 + 1, cx1 - 1, cy1 - 1, rgb(mix(pal['roof2'], pal['roof2_hi'], 0.45)))
    rect(d, cx0 + 1, cy0 + 1, cx1 - 1, cy0 + 2, rgb(mix(pal['roof2_hi'], '#ffffff', 0.35)))
    rect(d, cx0 + 1, cy0 + 1, cx0 + 2, cy1 - 1, rgb(mix(pal['roof2_hi'], '#ffffff', 0.35)))
    rect(d, cx0 + 1, cy1 - 1, cx1 - 1, cy1 - 1, rgb(pal['roof2_dark']))
    rect(d, cx1 - 1, cy0 + 1, cx1 - 1, cy1 - 1, rgb(pal['roof2_dark']))
    hx, hy = x + 30, y + 42
    d.ellipse([hx - 9, hy - 9, hx + 9, hy + 9], fill=rgb(pal['roof2_dark']))
    d.ellipse([hx - 8, hy - 8, hx + 8, hy + 8], fill=rgb(mix(pal['roof2'], pal['roof2_dark'], 0.35)))
    d.ellipse([hx - 5, hy - 5, hx + 5, hy + 5], fill=rgb(pal['roof2_dark']))
    d.ellipse([hx - 4, hy - 4, hx + 4, hy + 4], fill=rgb(mix(pal['roof2'], pal['roof2_hi'], 0.25)))
    d.ellipse([hx - 1, hy - 1, hx + 1, hy + 1], fill=rgb(pal['accent']))
    water_tank(d, pal, x + 14, y + 70, 7)
    neon_sign(d, pal, x + 24, y + 64, x + 52, y + 74)
    ax, ay = x + 47, y + 80
    rect(d, ax - 3, ay - 3, ax + 3, ay + 3, rgb(pal['roof2_dark']))
    d.ellipse([ax - 2, ay - 2, ax + 2, ay + 2], fill=rgb(pal['metal']))
    rect(d, ax, ay, ax, ay, rgb(pal['accent']))


def draw_building3(d, pal, x, y):
    """楼 3（96×64 宽体写字楼屋顶）：3 台空调 + 通风格栅 + 3 联长天窗 + 霓虹签 + 管线。"""
    roof_base(d, pal, x, y, 96, 64)
    for ax in (x + 10, x + 32, x + 54):
        ac_unit(d, pal, ax, y + 11)
    rect(d, x + 74, y + 12, x + 84, y + 22, rgb(pal['metal_dark']))
    rect(d, x + 75, y + 13, x + 83, y + 21, rgb(pal['metal']))
    rect(d, x + 77, y + 15, x + 81, y + 16, rgb(pal['metal_dark']))
    rect(d, x + 77, y + 18, x + 81, y + 19, rgb(pal['metal_dark']))
    rect(d, x + 24, y + 22, x + 25, y + 29, rgb(pal['metal_dark']))
    rect(d, x + 24, y + 22, x + 24, y + 29, rgb(pal['metal_hi']))
    skylight(d, pal, x + 10, y + 30, 44, 12, panes=3)
    neon_sign(d, pal, x + 58, y + 31, x + 84, y + 42)


def draw_building4(d, pal, x, y):
    """楼 4（64×64 霓虹框屋顶）：2 台空调 + 中央霓虹方框招牌 + 双圆水箱 + 检修口。"""
    roof_base(d, pal, x, y, 64, 64)
    ac_unit(d, pal, x + 10, y + 11)
    ac_unit(d, pal, x + 38, y + 11)
    bx0, by0, bx1, by1 = x + 21, y + 26, x + 42, y + 45
    rect(d, bx0 - 1, by0 - 1, bx1 + 1, by1 + 1, rgb(mix(pal['accent'], pal['roof'], 0.55)))
    rect(d, bx0, by0, bx1, by1, rgb(pal['roof_dark']))
    rect(d, bx0 + 2, by0 + 2, bx1 - 2, by1 - 2, rgb(pal['accent']))
    rect(d, bx0 + 4, by0 + 4, bx1 - 4, by1 - 4, rgb(pal['roof_dark']))
    rect(d, bx0 + 7, by0 + 7, bx1 - 7, by0 + 10, rgb(pal['accent']))
    rect(d, bx0 + 7, by0 + 12, bx0 + 12, by1 - 7, rgb(mix(pal['accent'], '#ffffff', 0.4)))
    water_tank(d, pal, x + 13, y + 44, 5)
    water_tank(d, pal, x + 48, y + 44, 5)
    rect(d, x + 28, y + 47, x + 35, y + 52, rgb(pal['metal_dark']))
    rect(d, x + 29, y + 48, x + 34, y + 51, rgb(pal['metal']))


def draw_building5(d, pal, x, y):
    """楼 5（64×64 圆顶天窗屋顶）：大圆形玻璃天窗 + 空调 + 圆水箱 + 检修口 + 小霓虹签。"""
    roof_base(d, pal, x, y, 64, 64)
    cx, cy = x + 24, y + 29
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=rgb(pal['roof_hi']))
    d.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=rgb(pal['metal_dark']))
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=rgb(mix(pal['accent'], pal['roof_dark'], 0.62)))
    for i in range(0, 8):
        rect(d, cx - 5 + i, cy + 2 - i, cx - 4 + i, cy + 2 - i,
             rgb(mix(pal['accent'], '#ffffff', 0.5)))
    ac_unit(d, pal, x + 38, y + 11)
    water_tank(d, pal, x + 44, y + 42, 6)
    rect(d, x + 10, y + 44, x + 19, y + 52, rgb(pal['metal_dark']))
    rect(d, x + 11, y + 45, x + 18, y + 51, rgb(pal['metal']))
    rect(d, x + 13, y + 47, x + 16, y + 48, rgb(pal['metal_dark']))
    rect(d, x + 40, y + 24, x + 52, y + 34, rgb(mix(pal['accent'], pal['roof'], 0.55)))
    rect(d, x + 41, y + 25, x + 51, y + 33, rgb(pal['roof_dark']))
    rect(d, x + 43, y + 27, x + 49, y + 29, rgb(pal['accent']))
    rect(d, x + 43, y + 31, x + 47, y + 32, rgb(mix(pal['accent'], '#ffffff', 0.4)))


def draw_building6(d, pal, x, y):
    """楼 6（96×96 超级塔楼屋顶）：环廊线 + 中央抬升核心 + 大直升机坪 + 四角空调 + 双水箱 + 双霓虹签。"""
    roof_base(d, pal, x, y, 96, 96)
    # 环廊线
    rect(d, x + 21, y + 23, x + 75, y + 73, rgb(mix(pal['roof'], pal['roof_hi'], 0.35)))
    rect(d, x + 22, y + 24, x + 74, y + 72, rgb(pal['roof']))
    # 中央抬升核心
    cx0, cy0, cx1, cy1 = x + 26, y + 28, x + 70, y + 68
    rect(d, cx0, cy0, cx1, cy1, rgb(pal['roof_dark']))
    rect(d, cx0 + 1, cy0 + 1, cx1 - 1, cy1 - 1, rgb(mix(pal['roof'], pal['roof_hi'], 0.45)))
    rect(d, cx0 + 1, cy0 + 1, cx1 - 1, cy0 + 2, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, cx0 + 1, cy0 + 1, cx0 + 2, cy1 - 1, rgb(mix(pal['roof_hi'], '#ffffff', 0.35)))
    rect(d, cx0 + 1, cy1 - 1, cx1 - 1, cy1 - 1, rgb(pal['roof_dark']))
    rect(d, cx1 - 1, cy0 + 1, cx1 - 1, cy1 - 1, rgb(pal['roof_dark']))
    # 直升机坪大圆环
    hx, hy = x + 48, y + 48
    d.ellipse([hx - 13, hy - 13, hx + 13, hy + 13], fill=rgb(pal['roof_dark']))
    d.ellipse([hx - 12, hy - 12, hx + 12, hy + 12], fill=rgb(mix(pal['roof'], pal['roof_dark'], 0.35)))
    d.ellipse([hx - 8, hy - 8, hx + 8, hy + 8], fill=rgb(pal['roof_dark']))
    d.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=rgb(mix(pal['roof'], pal['roof_hi'], 0.25)))
    d.ellipse([hx - 2, hy - 2, hx + 2, hy + 2], fill=rgb(pal['accent']))
    # 四角空调
    for ax, ay in ((x + 10, y + 11), (x + 70, y + 11), (x + 10, y + 74), (x + 70, y + 74)):
        ac_unit(d, pal, ax, ay)
    # 左右水箱
    water_tank(d, pal, x + 14, y + 48, 6)
    water_tank(d, pal, x + 79, y + 48, 6)
    # 上 / 下霓虹签
    neon_sign(d, pal, x + 30, y + 12, x + 66, y + 22)
    neon_sign(d, pal, x + 30, y + 74, x + 66, y + 84)



def cap_colors(a, limit=MAX_COLORS):
    """Merge the least frequent opaque colours into the nearest kept colour so colors <= limit."""
    mask = a[:, :, 3] == 255
    op = a[mask][:, :3]
    cols, inv, cnt = np.unique(op, axis=0, return_inverse=True, return_counts=True)
    n = len(cols)
    if n <= limit:
        return a
    order = sorted(range(n), key=lambda i: (-int(cnt[i]), tuple(int(v) for v in cols[i])))
    kept = order[:limit]
    dropped = order[limit:]
    out = a.copy()
    for i in dropped:
        ci = cols[i].astype(np.int64)
        k = min(kept, key=lambda j: (int(((ci - cols[j].astype(np.int64)) ** 2).sum()), j))
        old = tuple(int(v) for v in cols[i])
        new = tuple(int(v) for v in cols[k])
        m = mask & (out[:, :, 0] == old[0]) & (out[:, :, 1] == old[1]) & (out[:, :, 2] == old[2])
        out[m, 0], out[m, 1], out[m, 2] = new
    return out


# ---------------------------------------------------------------- prop builders
BUILDINGS = (
    ("prop_street_building_01.png", draw_building, 64, 64),
    ("prop_street_building_02.png", draw_building2, 64, 96),
    ("prop_street_building_03.png", draw_building3, 96, 64),
    ("prop_street_building_04.png", draw_building4, 64, 64),
    ("prop_street_building_05.png", draw_building5, 64, 64),
    ("prop_street_building_06.png", draw_building6, 96, 96),
)

CAR_NAMES = (
    ("prop_street_car_01.png", "sedan"),
    ("prop_street_car_02.png", "sports"),
    ("prop_street_car_03.png", "van"),
    ("prop_street_car_04.png", "pickup"),
    ("prop_street_car_05.png", "taxi"),
    ("prop_street_car_06.png", "hover"),
)


def make_building(fn, bw, bh):
    img = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fn(d, PAL, 0, 0)
    return np.array(img)


def make_car(style, facing):
    img = Image.new("RGBA", (72, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if style == "hover":
        d.rounded_rectangle([5, 6, 65, 35], radius=12, fill=rgba(SHADOW))
    else:
        d.rounded_rectangle([4, 4, 67, 35], radius=6, fill=rgba(SHADOW))
    spr = CAR_SPRITES[style](PAL)
    if facing == "left":
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    img.paste(spr, (0, 0), spr)
    return np.array(img)


def check_prop(name, a, w, h):
    assert a.shape == (h, w, 4), (name, a.shape)
    alpha = a[:, :, 3]
    assert set(np.unique(alpha)).issubset({0, 255}), (name, "alpha not binary")
    opaque = a[alpha == 255][:, :3]
    assert len(opaque) > 0, (name, "empty")
    cols = set(map(tuple, opaque))
    assert MIN_COLORS <= len(cols) <= MAX_COLORS, (name, "colors out of 8-24", len(cols))
    assert tuple(rgb(SHADOW)) in cols, (name, "shadow colour #10151d missing")
    # body occupies the canvas top-left; the right/bottom 8 px strip is shadow extension only
    assert np.any(alpha[:h - 8, :w - 8] == 255), (name, "body missing at top-left")
    return len(cols), int(len(opaque))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for name, fn, bw, bh in BUILDINGS:
        a = cap_colors(make_building(fn, bw, bh))
        colors, opaque = check_prop(name, a, bw + 8, bh + 8)
        Image.fromarray(a, "RGBA").save(OUT_DIR / name, format="PNG", optimize=False)
        print("%s size=%dx%d colors=%d opaque=%d" % (name, bw + 8, bh + 8, colors, opaque))
        total += 1
    for name, style in CAR_NAMES:
        for suffix, facing in (("", "right"), ("_left", "left")):
            out = name.replace(".png", suffix + ".png")
            a = cap_colors(make_car(style, facing))
            colors, opaque = check_prop(out, a, 72, 40)
            Image.fromarray(a, "RGBA").save(OUT_DIR / out, format="PNG", optimize=False)
            print("%s size=72x40 colors=%d opaque=%d" % (out, colors, opaque))
            total += 1
    print("props_written= %d" % total)


if __name__ == "__main__":
    main()
