#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""draw_actors.py — IT-002 主角 / 常规敌人 / Boss 8 向动画帧生成器（408 张）。

规格：art/ART.md 3.4.0 §2.3 / §2.4 / §3 / §4 / §5 / §6.2
产物（client/Art/Sprites/ 下，全部 RGBA 二值 alpha、非空、8-24 色）：
  Player/   player_idle_<dir>_<NN>.png (2 帧) + player_walk_<dir>_<NN>.png (4 帧)  = 48 张 64x64
  Enemies/  enemy_<a|b|c>_<idle|walk|hit>_<dir>_<NN>.png                            = 216 张 64x64
  Boss/     enemy_boss_c<1|2>_<idle|walk|hit>_<dir>_<NN>.png                        = 144 张 128x128

用法：
  python art/scripts/draw_actors.py              # 生成 408 张 png（可重复执行，同输入同输出）
  python art/scripts/draw_actors.py --selfcheck  # 自检并写 .cache/evidence/IT-002/actors-selfcheck.txt
"""
import hashlib
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"
EVIDENCE = ROOT / ".cache" / "evidence" / "IT-002" / "actors-selfcheck.txt"

DIRS = ["n", "ne", "e", "se", "s", "sw", "w", "nw"]
DIRV = {
    "n": (0, -1), "ne": (1, -1), "e": (1, 0), "se": (1, 1),
    "s": (0, 1), "sw": (-1, 1), "w": (-1, 0), "nw": (-1, -1),
}
# PIL arc angle: 0 = +X (east), 90 = +Y (south / screen down)
DIRANG = {"e": 0, "se": 45, "s": 90, "sw": 135, "w": 180, "nw": 225, "n": 270, "ne": 315}
STATE_FRAMES = {"idle": 2, "walk": 4, "hit": 3}

# ---------------------------------------------------------------------------
# 调色板（art/ART.md §4.1 霓虹色板及其暗一档 / 亮一档，复用 IT-001 既有色阶，保证色数 8-24）
# ---------------------------------------------------------------------------
DEEP = (11, 11, 26)        # #0b0b1a 深底
DARK = (27, 20, 64)        # #1b1440 暗部蓝紫
SHADOW_OUT = (22, 29, 43)  # #161d2b 脚底阴影外圈（3.4.0，与场景投影同源）
SHADOW_IN = (16, 21, 29)   # #10151d 脚底阴影内芯（3.4.0）
MID = (58, 31, 110)        # #3a1f6e 中间调紫
MIDL = (88, 52, 150)       # #583496
CYAN = (0, 240, 255)       # #00f0ff 霓虹青
CYANM = (0, 190, 210)      # #00bed2 青中间调（IT-009 B3 定稿配色）
CYAND = (0, 120, 140)      # 青暗一档（外晕）
CYANL = (160, 250, 255)    # #a0faff 青亮一档
MAG = (255, 46, 151)       # #ff2e97 霓虹品红
MAGM = (205, 36, 120)      # #cd2478 品红中间调（IT-009 B3 定稿配色）
MAGD = (140, 18, 84)       # #8c1254 品红暗一档（外晕）
MAGL = (255, 150, 200)     # #ff96c8 品红亮一档
PURP = (157, 78, 221)      # #9d4edd 电光紫
PURPM = (124, 60, 180)     # #7c3cb4 紫中间调（IT-009 B3 定稿配色）
PURPD = (92, 38, 140)      # #5c268c 紫暗一档（外晕）
PURPL = (205, 160, 255)    # #cda0ff 紫亮一档
RED = (255, 59, 92)        # #ff3b5c 霓虹红
REDM = (205, 46, 71)       # #cd2e47 红中间调（IT-009 B3 定稿配色）
REDD = (140, 22, 42)       # #8c162a 红暗一档（外晕）
REDL = (255, 160, 170)     # #ffa0aa 红亮一档
WHITE = (232, 246, 255)    # #e8f6ff 冷白高光

PALETTES = {
    "player": dict(
        colors=(DEEP, DARK, MID, MIDL, CYAN, CYANM, CYAND, CYANL, MAG, MAGL, WHITE),
        main=CYAN, main_d=CYAND, main_l=CYANL, main_m=CYANM, aux=MAG, aux_l=MAGL, aux_d=MAGD,
    ),
    "enemy_a": dict(
        colors=(DEEP, DARK, MID, MIDL, MAG, MAGM, MAGD, MAGL, RED, REDL, WHITE),
        main=MAG, main_d=MAGD, main_l=MAGL, main_m=MAGM, aux=RED, aux_l=REDL, aux_d=REDD,
    ),
    "enemy_b": dict(
        colors=(DEEP, DARK, MID, MIDL, RED, REDM, REDD, REDL, MAG, MAGM, MAGD, MAGL, WHITE),
        main=RED, main_d=REDD, main_l=REDL, main_m=REDM, aux=MAG, aux_l=MAGL, aux_d=MAGD,
    ),
    "enemy_c": dict(
        colors=(DEEP, DARK, MID, MIDL, MAG, MAGM, MAGD, MAGL, RED, REDD, REDL, WHITE),
        main=MAG, main_d=MAGD, main_l=MAGL, main_m=MAGM, aux=RED, aux_l=REDL, aux_d=REDD,
    ),
    "enemy_boss_c1": dict(
        colors=(DEEP, DARK, PURPD, PURP, PURPM, PURPL, MAG, MAGM, MAGD, MAGL, WHITE),
        main=PURP, main_d=PURPD, main_l=PURPL, main_m=PURPM, aux=MAG, aux_l=MAGL, aux_d=MAGD,
    ),
    "enemy_boss_c2": dict(
        colors=(DEEP, DARK, PURPD, PURP, PURPM, PURPL, CYAN, CYANM, CYAND, CYANL, WHITE),
        main=PURP, main_d=PURPD, main_l=PURPL, main_m=PURPM, aux=CYAN, aux_l=CYANL, aux_d=CYAND,
    ),
}

OBJECT_SPECS = [
    dict(id="player", sub="Player", prefix="player", states=("idle", "walk"),
         size=64, pivot=(32, 52), shadow=(20, 48, 43, 54), body=(8, 52)),
    dict(id="enemy_a", sub="Enemies", prefix="enemy_a", states=("idle", "walk", "hit"),
         size=64, pivot=(32, 52), shadow=(20, 48, 43, 54), body=(8, 52)),
    dict(id="enemy_b", sub="Enemies", prefix="enemy_b", states=("idle", "walk", "hit"),
         size=64, pivot=(32, 52), shadow=(20, 48, 43, 54), body=(8, 52)),
    dict(id="enemy_c", sub="Enemies", prefix="enemy_c", states=("idle", "walk", "hit"),
         size=64, pivot=(32, 52), shadow=(20, 48, 43, 54), body=(8, 52)),
    dict(id="enemy_boss_c1", sub="Boss", prefix="enemy_boss_c1", states=("idle", "walk", "hit"),
         size=128, pivot=(64, 104), shadow=(40, 96, 87, 110), body=(16, 104)),
    dict(id="enemy_boss_c2", sub="Boss", prefix="enemy_boss_c2", states=("idle", "walk", "hit"),
         size=128, pivot=(64, 104), shadow=(40, 96, 87, 110), body=(16, 104)),
]
SPEC_BY_ID = {s["id"]: s for s in OBJECT_SPECS}


# ---------------------------------------------------------------------------
# 基础绘制辅助
# ---------------------------------------------------------------------------
def _arc_point(cx, cy, r, ang_deg):
    rad = math.radians(ang_deg)
    return int(round(cx + r * math.cos(rad))), int(round(cy + r * math.sin(rad)))


def _dilate3(mask):
    """3x3 八邻域膨胀（等价 scipy.ndimage.binary_dilation(mask, ones((3,3)))）。"""
    h, w = mask.shape
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    out = np.zeros_like(mask)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def _mods(state, frame, kind=None):
    """64 画布姿态参数：idle 呼吸 1px、walk 迈步/摆臂 ±1px、hit 后仰 2->1->0px。"""
    m = dict(breath=0, bob=0, foot_l=0, foot_r=0, arm_l=0, arm_r=0,
             lean=0, lift_l=0, lift_r=0, shrug=0, arm_breath=0)
    if state == "idle":
        m["breath"] = 1 if frame == 2 else 0          # 02 头/肩下压 1px 模拟呼吸起伏
        # IT-010 3c：enemy_c 待机仅头部起伏（手臂不随呼吸），单对帧差 <= 0.25
        m["arm_breath"] = 0 if kind == "enemy_c" else m["breath"]
        if frame == 2 and kind == "enemy_b":
            # IT-010 3c：重甲壮汉待机幅度补强到 0.15-0.25（手臂 + 肩甲 1px 起伏）
            m["arm_l"] = 1
            m["arm_r"] = 1
            m["shrug"] = 1
    elif state == "walk":
        table = {
            1: dict(foot_l=1, foot_r=-1, arm_l=-1, arm_r=1),      # 迈左脚
            2: dict(bob=1, lift_l=1),                             # 过中（左脚抬起）
            3: dict(foot_l=-1, foot_r=1, arm_l=1, arm_r=-1),      # 迈右脚
            4: dict(bob=1, lift_r=1),                             # 过中（右脚抬起）
        }
        m.update(table[frame])
    elif state == "hit":
        if frame == 1:
            m.update(lean=2, arm_l=1, arm_r=1)                    # 后仰最大
        elif frame == 2:
            m.update(lean=1)                                      # 回弹
    return m


def _boss_mods(state, frame):
    """128 画布（2 倍尺度）姿态参数。"""
    m = dict(breath=0, bob=0, foot_l=0, foot_r=0, arm_l=0, arm_r=0,
             lean=0, lift_l=0, lift_r=0)
    if state == "idle":
        m["breath"] = 2 if frame == 2 else 0
    elif state == "walk":
        table = {
            1: dict(foot_l=1, foot_r=-1, arm_l=-1, arm_r=1),
            2: dict(bob=2, lift_l=2),
            3: dict(foot_l=-1, foot_r=1, arm_l=1, arm_r=-1),
            4: dict(bob=2, lift_r=2),
        }
        m.update(table[frame])
    elif state == "hit":
        if frame == 1:
            m.update(lean=4, arm_l=1, arm_r=1)
        elif frame == 2:
            m.update(lean=2)
    return m


def compose(body, size, shadow_box, glow_bright, glow_dark):
    """叠加发光外轮廓（1px 主强调色 + 1px 暗一档外晕）与脚底阴影椭圆。

    顺序：外晕 -> 发光 -> 阴影（不被发光覆盖）-> 主体（覆盖阴影）。
    """
    arr = np.array(body)
    assert arr.shape == (size, size, 4), arr.shape
    bm = arr[..., 3] == 255
    assert set(np.unique(arr[..., 3]).tolist()) <= {0, 255}
    r1 = _dilate3(bm) & ~bm
    r2 = _dilate3(bm | r1) & ~(bm | r1)

    out = np.zeros((size, size, 4), dtype=np.uint8)
    out[r2] = (*glow_dark, 255)
    out[r1] = (*glow_bright, 255)

    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    x0, y0, x1, y1 = shadow_box
    ds.ellipse(shadow_box, fill=(*SHADOW_OUT, 255))      # 1px 外圈 #161d2b
    ds.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=(*SHADOW_IN, 255))  # 内芯 #10151d
    sarr = np.array(shadow)
    sm = sarr[..., 3] == 255
    out[sm & ~bm] = sarr[sm & ~bm]                        # 阴影不被发光覆盖
    out[bm] = arr[bm]                                     # 主体位于阴影之上
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------------------
# 64x64：主角 / 常规敌人（8 向逐向独立绘制，禁止镜像 / 旋转复用）
# ---------------------------------------------------------------------------
def render_small(kind, dirname, state, frame):
    P = PALETTES[kind]
    main, main_d, main_l, main_m = P["main"], P["main_d"], P["main_l"], P["main_m"]
    aux, aux_l, aux_d = P["aux"], P["aux_l"], P["aux_d"]
    dx, dy = DIRV[dirname]
    M = _mods(state, frame, kind)
    if kind == "enemy_c" and dirname == "n":
        M["arm_breath"] = M["breath"]
    breath, bob, lean = M["breath"], M["bob"], M["lean"]
    back = dirname == "n"

    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # IT-010 3b：enemy_b 横向位移权重 2（跨方向质心极差 2.46 -> >=3.0）
    tx = dx * ((2 if kind == "enemy_b" else 1) - lean)
    # IT-010 3a：主角躯干增加纵向朝向偏移（对角/水平向轮廓差 >=0.10）
    ty = bob - dy * lean + (2 * dy if kind == "player" else 0)

    # ---------------- 躯干（IT-009 B3 按定稿轮廓重调：肩线 + 胸背细节） ----------------
    if kind == "enemy_b":
        tbox = [17 + tx, 29 + ty, 46 + tx, 48 + ty]   # 重甲壮汉：最宽肩
    elif kind == "enemy_a":
        tbox = [23 + tx, 30 + ty, 40 + tx, 48 + ty]   # 兜帽信徒：窄袍身
    elif kind == "enemy_c":
        tbox = [21 + tx, 31 + ty, 42 + tx, 49 + ty]   # 紫袍僧：中等
    else:
        tbox = [22 + tx, 30 + ty, 41 + tx, 47 + ty]   # 主角：修身短甲
    cx_t = (tbox[0] + tbox[2]) // 2

    d.ellipse(tbox, fill=MID)
    d.ellipse([tbox[0] + 4, tbox[1] + 10, tbox[2] - 4, tbox[3]], fill=DARK)   # 下缘暗部
    d.ellipse([tbox[0] + 3, tbox[1] + 2, tbox[2] - 3, tbox[1] + 8], fill=MIDL)  # 肩线高光

    if kind == "player":
        if back:
            d.rectangle([cx_t - 5, tbox[1] + 4, cx_t + 4, tbox[1] + 13], fill=MIDL)
            d.rectangle([cx_t - 3, tbox[1] + 6, cx_t + 2, tbox[1] + 11], fill=DARK)
            d.rectangle([cx_t - 1, tbox[1] + 4, cx_t, tbox[1] + 12], fill=main_d)   # 脊线
            d.rectangle([cx_t - 1, tbox[1] + 5, cx_t, tbox[1] + 6], fill=main_l)
            d.rectangle([cx_t - 5, tbox[1] + 2, cx_t - 4, tbox[1] + 4], fill=main_m)  # 肩饰
            d.rectangle([cx_t + 4, tbox[1] + 2, cx_t + 5, tbox[1] + 4], fill=main_m)
        else:
            cyo = dx * 2   # IT-010 3a：胸甲随朝向纵向偏移（非镜像对称线索）
            d.rectangle([cx_t - 1, tbox[1] + 3 + cyo, cx_t, tbox[1] + 12 + cyo], fill=main_d)   # 胸甲竖条
            d.rectangle([cx_t - 2, tbox[1] + 7 + cyo, cx_t + 1, tbox[1] + 10 + cyo], fill=main)  # 胸口核心
            d.rectangle([cx_t - 2, tbox[1] + 7 + cyo, cx_t - 2, tbox[1] + 7 + cyo], fill=main_l)
            d.rectangle([cx_t - 5, tbox[1] + 2, cx_t - 4, tbox[1] + 4], fill=main_m)  # 肩饰
            d.rectangle([cx_t + 4, tbox[1] + 2, cx_t + 5, tbox[1] + 4], fill=main_m)
    elif kind == "enemy_a":
        if back:
            # IT-010 1a：N 向背面中间调提亮（main_d -> main_m），逐帧亮度 >= 墙均值 + 0.4
            d.rectangle([cx_t - 4, tbox[1] + 4, cx_t + 3, tbox[1] + 13], fill=main_m)
            d.rectangle([cx_t - 2, tbox[1] + 6, cx_t + 1, tbox[1] + 11], fill=DARK)
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 11], fill=main_l)
            d.rectangle([cx_t - 5, tbox[1] + 14, cx_t - 4, tbox[1] + 15], fill=main)
            d.rectangle([cx_t + 3, tbox[1] + 14, cx_t + 4, tbox[1] + 15], fill=main)
            d.rectangle([cx_t - 1, tbox[1] + 4, cx_t, tbox[1] + 5], fill=main_m)
        else:
            d.rectangle([cx_t - 1, tbox[1] + 3, cx_t, tbox[1] + 13], fill=main_d)
            d.polygon([(cx_t, tbox[1] + 4), (cx_t + 5, tbox[1] + 9),
                       (cx_t, tbox[1] + 14), (cx_t - 5, tbox[1] + 9)], fill=main)   # 胸口菱形徽记
            d.polygon([(cx_t, tbox[1] + 6), (cx_t + 3, tbox[1] + 9),
                       (cx_t, tbox[1] + 12), (cx_t - 3, tbox[1] + 9)], fill=main_l)
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 10], fill=WHITE)
    elif kind == "enemy_b":
        d.rectangle([cx_t - 7, tbox[1] + 4, cx_t + 7, tbox[1] + 13], fill=main_m)   # 红甲胸板
        d.rectangle([cx_t - 5, tbox[1] + 5, cx_t + 5, tbox[1] + 6], fill=main_l)
        if back:
            d.rectangle([cx_t - 2, tbox[1] + 5, cx_t + 1, tbox[1] + 14], fill=main)
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 11], fill=main_l)
            d.rectangle([cx_t - 5, tbox[1] + 12, cx_t - 4, tbox[1] + 13], fill=aux)
            d.rectangle([cx_t + 3, tbox[1] + 12, cx_t + 4, tbox[1] + 13], fill=aux)
        else:
            d.polygon([(cx_t, tbox[1] + 6), (cx_t + 4, tbox[1] + 9),
                       (cx_t, tbox[1] + 12), (cx_t - 4, tbox[1] + 9)], fill=main)   # 胸口菱形核心
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 10], fill=main_l)
            d.rectangle([cx_t, tbox[1] + 9, cx_t, tbox[1] + 9], fill=WHITE)
    else:  # enemy_c
        if back:
            # IT-010 1a：N 向背面中间调提亮（main_d -> main_m），逐帧亮度 >= 墙均值 + 0.4
            d.rectangle([cx_t - 3, tbox[1] + 5, cx_t + 2, tbox[1] + 14], fill=main_m)
            d.rectangle([cx_t - 1, tbox[1] + 7, cx_t, tbox[1] + 12], fill=main)
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 9], fill=main_l)
            d.rectangle([cx_t - 4, tbox[1] + 11, cx_t - 3, tbox[1] + 12], fill=main_m)
            d.rectangle([cx_t + 2, tbox[1] + 11, cx_t + 3, tbox[1] + 12], fill=main_m)
        else:
            d.ellipse([cx_t - 4, tbox[1] + 5, cx_t + 3, tbox[1] + 13], fill=main)
            d.ellipse([cx_t - 2, tbox[1] + 7, cx_t + 1, tbox[1] + 11], fill=main_l)
            d.rectangle([cx_t - 1, tbox[1] + 8, cx_t, tbox[1] + 9], fill=WHITE)
            d.rectangle([cx_t - 5, tbox[1] + 10, cx_t - 4, tbox[1] + 11], fill=main_m)
            d.rectangle([cx_t + 3, tbox[1] + 10, cx_t + 4, tbox[1] + 11], fill=main_m)

    # 腰带（辅色，全向全帧共用，保证调色板一致）
    d.rectangle([tbox[0] + 3, tbox[3] - 3, tbox[2] - 3, tbox[3] - 2], fill=aux)
    d.rectangle([cx_t, tbox[3] - 3, cx_t, tbox[3] - 3], fill=aux_l)

    # ---------------- 脚（脚底前端鞋尖 2-3px，walk 沿朝向 ±1px 迈步） ----------------
    if kind == "enemy_b":
        fxs = (23, 34)
    elif kind == "enemy_c":
        fxs = (26, 35)
    elif kind == "player":
        fxs = (26, 33)
    else:
        fxs = (25, 34)
    for x0, fwd, lift in ((fxs[0], M["foot_l"], M["lift_l"]),
                          (fxs[1], M["foot_r"], M["lift_r"])):
        fx = x0 + dx * (1 + fwd)
        fy = 45 + dy * (1 + fwd) - lift
        d.ellipse([fx, fy, fx + 5, fy + 4], fill=DARK)
        if dy == 1:
            d.rectangle([fx + 1, fy + 3, fx + 4, fy + 4], fill=main)
            d.rectangle([fx + 2, fy + 4, fx + 3, fy + 4], fill=main_l)
        elif dy == -1:
            d.rectangle([fx + 1, fy, fx + 4, fy + 1], fill=main)
            d.rectangle([fx + 2, fy, fx + 3, fy], fill=main_l)
        elif dx == 1:
            d.rectangle([fx + 4, fy + 1, fx + 5, fy + 3], fill=main)
            d.rectangle([fx + 5, fy + 1, fx + 5, fy + 2], fill=main_l)
        else:
            d.rectangle([fx, fy + 1, fx + 1, fy + 3], fill=main)
            d.rectangle([fx, fy + 1, fx, fy + 2], fill=main_l)

    # ---------------- 手臂（持械侧前伸 1-2px + walk 摆臂 ±1px） ----------------
    # 注意：手部像素块坐标与 ART.md §2.5 `_hand_offset` 表绑定，不得改动。
    if kind == "enemy_b":
        lx0, rx0 = 15, 45
    else:
        lx0, rx0 = 20, 43
    lx = lx0 + tx - (2 if dx < 0 else 0)
    rx = rx0 + tx + (2 if dx > 0 else 0)
    ay = 37 + ty + dy + M["arm_breath"] + bob
    ly = ay + M["arm_l"]
    ry = ay + M["arm_r"]
    arm_fill2 = REDD if kind == "enemy_b" else MIDL
    for acx, acy in ((lx, ly), (rx, ry)):
        d.ellipse([acx - 2, acy - 4, acx + 2, acy + 2], fill=DARK)
        d.ellipse([acx - 2, acy - 3, acx + 2, acy - 1], fill=arm_fill2)
        d.rectangle([acx - 1, acy + 1, acx + 1, acy + 2], fill=main)
        d.rectangle([acx - 1, acy + 1, acx - 1, acy + 1], fill=main_l)

    if kind == "enemy_b":
        # 定稿：巨大红色肩甲 + 短尖刺（IT-010 3c：待机 02 帧肩甲 1px 起伏）
        sh = M["shrug"]
        for scx in (lx0 + tx, rx0 + tx):
            d.ellipse([scx - 7, 29 + ty + sh, scx + 7, 42 + ty + sh], fill=REDM)
            d.ellipse([scx - 5, 30 + ty + sh, scx + 5, 39 + ty + sh], fill=main)
            d.ellipse([scx - 3, 31 + ty + sh, scx + 2, 35 + ty + sh], fill=main_l)
            d.polygon([(scx - 3, 29 + ty + sh), (scx, 20 + ty + sh), (scx + 2, 29 + ty + sh)], fill=main)
    elif kind == "enemy_a":
        # 定稿：两片尖锐品红翼状肩鳍
        d.polygon([(lx - 2, ay - 3), (lx - 6, ay - 11), (lx + 2, ay - 6)], fill=main)
        d.polygon([(rx + 2, ay - 3), (rx + 6, ay - 11), (rx - 2, ay - 6)], fill=main)
    elif kind == "enemy_c":
        # IT-010 1a：N 向背面肩翼用 aux 提亮（aux_d -> aux），逐帧亮度 >= 墙均值 + 0.4
        sh_fill = aux if back else aux_d
        d.ellipse([lx - 4, ay - 7, lx + 2, ay + 3], fill=sh_fill)
        d.ellipse([rx - 2, ay - 7, rx + 4, ay + 3], fill=sh_fill)
        d.ellipse([lx - 2, ay - 5, lx, ay - 2], fill=aux)
        d.ellipse([rx, ay - 5, rx + 2, ay - 2], fill=aux)

    # ---------------- 头部（90° 俯视：头顶椭圆 + 朝向侧发光弧 / N 向仅后脑） ----------------
    hx = 32 + dx * (2 - lean)
    if kind == "player":
        # IT-010 3a：主角头部纵向朝向偏移加倍（dy=-1/0/1 -> 0/2/4 px），拉开水平向与对角向轮廓
        y0 = 8 + (dy + 1) * 2 + breath + bob - dy * lean
    else:
        y0 = 8 + (dy + 1) + breath + bob - dy * lean

    # ---------------- 右手持械标记（主角，角色右侧 = 屏幕向量 (-dy, dx)） ----------------
    # IT-010 3a：非镜像对称的朝向线索（角色右手始终在自身右侧，翻转后位置不同）
    if kind == "player":
        rvx, rvy = -dy, dx
        wx = cx_t + rvx * 8 - 3 + dx * 2
        wy = 38 + rvy * 6 - 3 + dy
        d.rectangle([wx, wy, wx + 7, wy + 9], fill=aux)
        d.rectangle([wx + 1, wy + 1, wx + 6, wy + 6], fill=aux_l)
        d.rectangle([wx + 1, wy + 8, wx + 2, wy + 8], fill=WHITE)

    if kind == "player":
        d.ellipse([hx - 11, y0, hx + 10, y0 + 21], fill=DARK)
        d.ellipse([hx - 7, y0 + 2, hx + 2, y0 + 7], fill=MIDL)
        d.rectangle([hx - 1, y0 + 1, hx, y0 + 5], fill=main_m)       # 头盔顶脊
        if back:
            d.rectangle([hx - 1, y0 + 5, hx, y0 + 14], fill=MID)
            d.rectangle([hx - 1, y0 + 8, hx, y0 + 9], fill=main_l)
            d.rectangle([hx - 6, y0 + 12, hx - 4, y0 + 14], fill=main_m)  # 后脑散热口
            d.rectangle([hx + 4, y0 + 12, hx + 6, y0 + 14], fill=main_m)
            d.rectangle([hx - 1, y0 + 15, hx, y0 + 16], fill=main_l)
        else:
            ang = DIRANG[dirname]
            d.arc([hx - 9, y0 + 2, hx + 9, y0 + 19], ang - 34, ang + 34, fill=main_m, width=1)
            d.arc([hx - 8, y0 + 3, hx + 8, y0 + 18], ang - 30, ang + 30, fill=main, width=2)
            d.arc([hx - 6, y0 + 5, hx + 6, y0 + 16], ang - 22, ang + 22, fill=main_l, width=1)
            gx, gy = _arc_point(hx, y0 + 10, 6, ang)
            d.rectangle([gx - 1, gy - 1, gx, gy], fill=WHITE)
        # 耳机 / 辅色耳饰（全向）
        d.rectangle([hx - 11, y0 + 9, hx - 10, y0 + 11], fill=aux)
        d.rectangle([hx + 10, y0 + 9, hx + 11, y0 + 11], fill=aux)
        d.rectangle([hx - 11, y0 + 9, hx - 11, y0 + 9], fill=aux_l)
        d.rectangle([hx + 11, y0 + 9, hx + 11, y0 + 9], fill=aux_l)
    elif kind == "enemy_a":
        d.ellipse([hx - 11, y0, hx + 11, y0 + 21], fill=DARK)
        d.ellipse([hx - 7, y0 + 2, hx + 2, y0 + 7], fill=MIDL)
        if back:
            d.rectangle([hx - 1, y0 + 3, hx, y0 + 15], fill=main_m)
            d.rectangle([hx - 6, y0 + 5, hx - 4, y0 + 8], fill=main_m)
            d.rectangle([hx + 4, y0 + 5, hx + 6, y0 + 8], fill=main_m)
            d.rectangle([hx - 1, y0 + 6, hx, y0 + 7], fill=main_l)
            d.rectangle([hx - 1, y0 + 10, hx, y0 + 11], fill=WHITE)
        else:
            ccx = hx + dx * 2
            ccy = y0 + 11 + dy * 1
            d.polygon([(ccx, ccy - 6), (ccx + 6, ccy), (ccx, ccy + 6), (ccx - 6, ccy)], fill=main)
            d.polygon([(ccx, ccy - 4), (ccx + 4, ccy), (ccx, ccy + 4), (ccx - 4, ccy)], fill=main_l)
            d.rectangle([ccx - 1, ccy - 1, ccx, ccy], fill=WHITE)
    elif kind == "enemy_b":
        d.ellipse([hx - 12, y0, hx + 12, y0 + 21], fill=DARK)
        d.ellipse([hx - 8, y0 + 2, hx + 2, y0 + 7], fill=MIDL)
        if back:
            d.rectangle([hx - 2, y0 + 3, hx + 1, y0 + 17], fill=REDM)
            d.rectangle([hx - 7, y0 + 7, hx + 6, y0 + 8], fill=REDM)
            d.rectangle([hx - 7, y0 + 12, hx + 6, y0 + 13], fill=REDM)
            d.rectangle([hx - 1, y0 + 4, hx, y0 + 6], fill=main_l)
            d.rectangle([hx - 1, y0 + 15, hx, y0 + 16], fill=WHITE)
        else:
            ccx = hx + dx * 2
            ccy = y0 + 11 + dy * 1
            d.ellipse([hx - 9, y0 + 3, hx + 9, y0 + 17], fill=main_m)
            d.line([(ccx - 5, ccy - 4), (ccx + 5, ccy + 4)], fill=main, width=2)
            d.line([(ccx + 5, ccy - 4), (ccx - 5, ccy + 4)], fill=main, width=2)
            d.rectangle([ccx - 1, ccy - 1, ccx, ccy], fill=WHITE)
    else:  # enemy_c
        d.ellipse([hx - 11, y0, hx + 11, y0 + 21], fill=DARK)
        d.ellipse([hx - 10, y0 + 2, hx + 10, y0 + 12], fill=MID)
        d.ellipse([hx - 6, y0 + 2, hx + 3, y0 + 6], fill=MIDL)
        if back:
            d.rectangle([hx - 1, y0 + 3, hx, y0 + 16], fill=main_m)
            d.rectangle([hx - 5, y0 + 8, hx - 4, y0 + 11], fill=main_m)
            d.rectangle([hx + 3, y0 + 8, hx + 4, y0 + 11], fill=main_m)
            d.rectangle([hx - 1, y0 + 12, hx, y0 + 14], fill=main_l)
            d.rectangle([hx - 1, y0 + 15, hx, y0 + 16], fill=WHITE)
        else:
            ccx = hx + dx * 2
            ccy = y0 + 12 + dy * 1
            d.line([(ccx - 5, ccy - 5), (ccx + 5, ccy + 5)], fill=aux, width=2)
            d.line([(ccx + 5, ccy - 5), (ccx - 5, ccy + 5)], fill=aux, width=2)
            d.rectangle([ccx - 1, ccy - 1, ccx, ccy], fill=aux_l)
            d.polygon([(hx - 10, y0 + 6), (hx - 15, y0), (hx - 6, y0 + 2)], fill=aux)
            d.polygon([(hx + 10, y0 + 6), (hx + 15, y0), (hx + 6, y0 + 2)], fill=aux)

    return im



# ---------------------------------------------------------------------------
# 128x128：Boss（2 倍尺度独立绘制，非缩放复用）
# ---------------------------------------------------------------------------
def render_boss(kind, dirname, state, frame):
    P = PALETTES[kind]
    main, main_d, main_l, main_m = P["main"], P["main_d"], P["main_l"], P["main_m"]
    aux, aux_l, aux_d = P["aux"], P["aux_l"], P["aux_d"]
    dx, dy = DIRV[dirname]
    M = _boss_mods(state, frame)
    breath, bob, lean = M["breath"], M["bob"], M["lean"]
    back = dirname == "n"

    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    tx = dx * (2 - lean)
    ty = bob - dy * lean
    cx = 64 + tx

    if kind == "enemy_boss_c1":
        # ---------------- 躯干 + 胸口核心（定稿：厚重电光紫重甲） ----------------
        d.ellipse([cx - 27, 58 + ty, cx + 27, 94 + ty], fill=DARK)
        d.ellipse([cx - 24, 60 + ty, cx + 24, 92 + ty], fill=PURPD)
        d.ellipse([cx - 19, 60 + ty, cx + 8, 72 + ty], fill=PURPL)
        d.rectangle([cx - 19, 84 + ty, cx + 19, 86 + ty], fill=PURP)
        d.rectangle([cx - 15, 88 + ty, cx + 15, 89 + ty], fill=main_d)
        d.rectangle([cx - 17, 81 + ty, cx + 17, 82 + ty], fill=PURPM)
        if back:
            d.rectangle([cx - 4, 64 + ty, cx + 4, 88 + ty], fill=PURPM)
            d.rectangle([cx - 1, 66 + ty, cx + 1, 86 + ty], fill=aux)
            d.rectangle([cx - 12, 68 + ty, cx - 7, 82 + ty], fill=aux_d)
            d.rectangle([cx + 7, 68 + ty, cx + 12, 82 + ty], fill=aux_d)
            d.rectangle([cx - 2, 70 + ty, cx + 1, 74 + ty], fill=aux_l)
            d.rectangle([cx - 1, 78 + ty, cx, 79 + ty], fill=WHITE)
        else:
            d.ellipse([cx - 15, 69 + ty, cx + 15, 87 + ty], outline=aux_d, width=2)
            d.ellipse([cx - 10, 68 + ty, cx + 10, 88 + ty], fill=aux)
            d.ellipse([cx - 7, 71 + ty, cx + 7, 85 + ty], outline=main_m, width=1)
            d.ellipse([cx - 6, 72 + ty, cx + 6, 84 + ty], fill=aux_l)
            d.rectangle([cx - 2, 76 + ty, cx + 1, 79 + ty], fill=WHITE)

        # ---------------- 脚（Boss 2 倍：鞋尖 4px） ----------------
        for x0, fwd, lift in ((40, M["foot_l"], M["lift_l"]), (74, M["foot_r"], M["lift_r"])):
            fx = x0 + dx * (2 + 2 * fwd)
            fy = 88 + dy * (2 + 2 * fwd) - lift
            d.ellipse([fx, fy, fx + 13, fy + 10], fill=DARK)
            if dy == 1:
                d.rectangle([fx + 2, fy + 7, fx + 11, fy + 10], fill=aux)
                d.rectangle([fx + 5, fy + 8, fx + 8, fy + 9], fill=aux_l)
            elif dy == -1:
                d.rectangle([fx + 2, fy, fx + 11, fy + 3], fill=aux)
                d.rectangle([fx + 5, fy + 1, fx + 8, fy + 2], fill=aux_l)
            elif dx == 1:
                d.rectangle([fx + 10, fy + 2, fx + 13, fy + 8], fill=aux)
                d.rectangle([fx + 11, fy + 4, fx + 12, fy + 6], fill=aux_l)
            else:
                d.rectangle([fx, fy + 2, fx + 3, fy + 8], fill=aux)
                d.rectangle([fx + 1, fy + 4, fx + 2, fy + 6], fill=aux_l)

        # ---------------- 手臂 / 拳套（定稿：加大护拳） ----------------
        ay = 84 + ty + dy * 2 + breath + bob
        for acx, aoff in ((cx - 32, M["arm_l"]), (cx + 32, M["arm_r"])):
            acy = ay + aoff * 2
            d.ellipse([acx - 9, acy - 11, acx + 9, acy + 11], fill=DARK)
            d.ellipse([acx - 6, acy - 9, acx + 6, acy + 9], fill=PURPD)
            d.ellipse([acx - 4, acy - 7, acx + 1, acy - 2], fill=PURPL)
            d.ellipse([acx - 2, acy - 4, acx + 4, acy + 1], fill=PURPM)
            d.rectangle([acx - 5, acy + 3, acx + 5, acy + 6], fill=PURP)
            d.rectangle([acx - 2, acy + 4, acx + 2, acy + 5], fill=aux_l)
            d.rectangle([acx - 2, acy + 6, acx + 2, acy + 8], fill=aux)

        # ---------------- 巨型肩甲（定稿：加大 + 品红警示带） ----------------
        for scx in (cx - 38, cx + 38):
            d.ellipse([scx - 18, 55 + ty, scx + 18, 91 + ty], fill=DARK)
            d.ellipse([scx - 15, 58 + ty, scx + 15, 88 + ty], fill=PURPD)
            d.ellipse([scx - 11, 60 + ty, scx + 2, 71 + ty], fill=PURPL)
            d.rectangle([scx - 14, 72 + ty, scx + 14, 73 + ty], fill=PURPM)
            d.rectangle([scx - 14, 76 + ty, scx + 14, 79 + ty], fill=aux)
            d.rectangle([scx - 8, 77 + ty, scx + 4, 78 + ty], fill=aux_l)
            d.rectangle([scx - 14, 80 + ty, scx + 14, 81 + ty], fill=aux_d)

        # ---------------- 头部（定稿：加大双角 + 品红弧面罩） ----------------
        hx = 64 + dx * (4 - lean)
        y0 = 16 + (dy + 1) * 2 + breath + bob - dy * lean
        d.ellipse([hx - 24, y0, hx + 24, y0 + 43], fill=DARK)
        d.ellipse([hx - 19, y0 + 4, hx + 19, y0 + 39], fill=PURPD)
        d.ellipse([hx - 12, y0 + 3, hx + 6, y0 + 13], fill=PURPL)
        d.polygon([(hx - 21, y0 + 22), (hx - 34, y0 + 4), (hx - 12, y0 + 12)], fill=PURP)
        d.polygon([(hx + 21, y0 + 22), (hx + 34, y0 + 4), (hx + 12, y0 + 12)], fill=PURP)
        d.polygon([(hx - 20, y0 + 18), (hx - 27, y0 + 9), (hx - 14, y0 + 13)], fill=PURPM)
        d.polygon([(hx + 20, y0 + 18), (hx + 27, y0 + 9), (hx + 14, y0 + 13)], fill=PURPM)
        if back:
            d.rectangle([hx - 3, y0 + 8, hx + 2, y0 + 36], fill=PURPM)
            d.rectangle([hx - 2, y0 + 22, hx + 1, y0 + 34], fill=aux)
            d.rectangle([hx - 14, y0 + 18, hx - 8, y0 + 30], fill=aux_d)
            d.rectangle([hx + 8, y0 + 18, hx + 14, y0 + 30], fill=aux_d)
            d.rectangle([hx - 2, y0 + 12, hx + 1, y0 + 16], fill=aux_l)
            d.rectangle([hx - 1, y0 + 26, hx, y0 + 28], fill=WHITE)
        else:
            ang = DIRANG[dirname]
            d.arc([hx - 18, y0 + 7, hx + 18, y0 + 37], ang - 30, ang + 30, fill=main_m, width=1)
            d.arc([hx - 16, y0 + 8, hx + 16, y0 + 36], ang - 28, ang + 28, fill=aux, width=5)
            d.arc([hx - 12, y0 + 12, hx + 12, y0 + 32], ang - 22, ang + 22, fill=aux_l, width=2)
            gx, gy = _arc_point(hx, y0 + 22, 11, ang)
            d.rectangle([gx - 2, gy - 2, gx + 1, gy + 1], fill=WHITE)

    else:  # enemy_boss_c2（定稿：紫甲 + 青色能量核心 + 悬浮能量球 + 触须）
        # ---------------- 躯干 + 青色核心 ----------------
        d.ellipse([cx - 23, 58 + ty, cx + 23, 92 + ty], fill=DARK)
        d.ellipse([cx - 20, 60 + ty, cx + 20, 90 + ty], fill=PURPD)
        d.ellipse([cx - 16, 60 + ty, cx + 6, 71 + ty], fill=PURPL)
        d.ellipse([cx - 15, 63 + ty, cx + 15, 88 + ty], outline=PURP, width=2)
        d.ellipse([cx - 13, 65 + ty, cx + 13, 86 + ty], outline=main_m, width=1)
        if back:
            d.rectangle([cx - 3, 64 + ty, cx + 2, 88 + ty], fill=PURPM)
            d.rectangle([cx - 11, 68 + ty, cx - 7, 82 + ty], fill=aux_d)
            d.rectangle([cx + 7, 68 + ty, cx + 11, 82 + ty], fill=aux_d)
            d.rectangle([cx - 3, 70 + ty, cx + 2, 78 + ty], fill=aux)
            d.rectangle([cx - 2, 72 + ty, cx + 1, 75 + ty], fill=aux_l)
            d.rectangle([cx - 1, 76 + ty, cx, 77 + ty], fill=WHITE)
        else:
            d.ellipse([cx - 14, 64 + ty, cx + 14, 88 + ty], outline=aux_d, width=2)
            d.ellipse([cx - 10, 66 + ty, cx + 10, 86 + ty], fill=aux)
            d.ellipse([cx - 8, 68 + ty, cx + 8, 84 + ty], outline=main_m, width=1)
            d.ellipse([cx - 5, 71 + ty, cx + 5, 81 + ty], fill=aux_l)
            d.rectangle([cx - 2, 74 + ty, cx + 1, 77 + ty], fill=WHITE)

        # ---------------- 脚（Boss 2 倍：鞋尖 4px） ----------------
        for x0, fwd, lift in ((42, M["foot_l"], M["lift_l"]), (74, M["foot_r"], M["lift_r"])):
            fx = x0 + dx * (2 + 2 * fwd)
            fy = 88 + dy * (2 + 2 * fwd) - lift
            d.ellipse([fx, fy, fx + 11, fy + 10], fill=DARK)
            if dy == 1:
                d.rectangle([fx + 2, fy + 7, fx + 9, fy + 10], fill=aux)
                d.rectangle([fx + 4, fy + 8, fx + 7, fy + 9], fill=aux_l)
            elif dy == -1:
                d.rectangle([fx + 2, fy, fx + 9, fy + 3], fill=aux)
                d.rectangle([fx + 4, fy + 1, fx + 7, fy + 2], fill=aux_l)
            elif dx == 1:
                d.rectangle([fx + 8, fy + 2, fx + 11, fy + 8], fill=aux)
                d.rectangle([fx + 9, fy + 4, fx + 10, fy + 6], fill=aux_l)
            else:
                d.rectangle([fx, fy + 2, fx + 3, fy + 8], fill=aux)
                d.rectangle([fx + 1, fy + 4, fx + 2, fy + 6], fill=aux_l)

        # ---------------- 手臂 + 悬浮能量球 / 触须（定稿：加大能量球） ----------------
        ay = 86 + ty + dy * 2 + breath + bob
        for sgn, aoff in ((-1, M["arm_l"]), (1, M["arm_r"])):
            acx = cx + sgn * 30
            acy = ay + aoff * 2
            d.ellipse([acx - 6, acy - 9, acx + 6, acy + 9], fill=DARK)
            d.ellipse([acx - 4, acy - 7, acx + 4, acy + 7], fill=PURPD)
            d.ellipse([acx - 3, acy - 6, acx + 1, acy - 2], fill=PURPL)
            d.rectangle([acx - 3, acy + 4, acx + 3, acy + 7], fill=aux)
            d.rectangle([acx - 2, acy + 4, acx + 1, acy + 5], fill=aux_l)
            ocx = cx + sgn * 44
            ocy = 78 + ty
            d.line([(acx + sgn * 4, acy - 2), (ocx, ocy)], fill=PURP, width=2)
            d.ellipse([ocx - 8, ocy - 8, ocx + 8, ocy + 8], fill=DARK)
            d.ellipse([ocx - 7, ocy - 7, ocx + 7, ocy + 7], fill=aux_d)
            d.ellipse([ocx - 5, ocy - 5, ocx + 5, ocy + 5], fill=aux)
            d.ellipse([ocx - 3, ocy - 3, ocx + 3, ocy + 3], fill=aux_l)
            d.rectangle([ocx - 1, ocy - 1, ocx, ocy], fill=WHITE)

        # ---------------- 肩甲 + 尖刺 ----------------
        for sgn in (-1, 1):
            scx = cx + sgn * 28
            d.ellipse([scx - 11, 65 + ty, scx + 11, 87 + ty], fill=DARK)
            d.ellipse([scx - 9, 67 + ty, scx + 9, 85 + ty], fill=PURPD)
            d.ellipse([scx - 5, 68 + ty, scx + 2, 75 + ty], fill=PURPL)
            d.ellipse([scx - 4, 78 + ty, scx + 4, 82 + ty], outline=main_m, width=1)
            if sgn < 0:
                d.polygon([(scx - 5, 68 + ty), (scx - 13, 53 + ty), (scx + 3, 66 + ty)], fill=PURP)
            else:
                d.polygon([(scx + 5, 68 + ty), (scx + 13, 53 + ty), (scx - 3, 66 + ty)], fill=PURP)

        # ---------------- 头部 ----------------
        hx = 64 + dx * (4 - lean)
        y0 = 16 + (dy + 1) * 2 + breath + bob - dy * lean
        d.ellipse([hx - 23, y0, hx + 23, y0 + 43], fill=DARK)
        d.ellipse([hx - 18, y0 + 4, hx + 18, y0 + 39], fill=PURPD)
        d.ellipse([hx - 12, y0 + 3, hx + 4, y0 + 12], fill=PURPL)
        d.polygon([(hx - 16, y0 + 14), (hx - 27, y0 + 1), (hx - 10, y0 + 8)], fill=PURP)
        d.polygon([(hx + 16, y0 + 14), (hx + 27, y0 + 1), (hx + 10, y0 + 8)], fill=PURP)
        d.polygon([(hx - 15, y0 + 12), (hx - 21, y0 + 5), (hx - 11, y0 + 9)], fill=PURPM)
        d.polygon([(hx + 15, y0 + 12), (hx + 21, y0 + 5), (hx + 11, y0 + 9)], fill=PURPM)
        if back:
            d.rectangle([hx - 3, y0 + 8, hx + 2, y0 + 36], fill=PURPM)
            d.rectangle([hx - 13, y0 + 16, hx - 8, y0 + 30], fill=aux_d)
            d.rectangle([hx + 8, y0 + 16, hx + 13, y0 + 30], fill=aux_d)
            d.rectangle([hx - 3, y0 + 16, hx + 2, y0 + 26], fill=aux)
            d.rectangle([hx - 2, y0 + 18, hx + 1, y0 + 22], fill=aux_l)
            d.rectangle([hx - 1, y0 + 23, hx, y0 + 25], fill=WHITE)
        else:
            ang = DIRANG[dirname]
            d.arc([hx - 16, y0 + 7, hx + 16, y0 + 36], ang - 30, ang + 30, fill=main_m, width=1)
            d.arc([hx - 15, y0 + 8, hx + 15, y0 + 35], ang - 28, ang + 28, fill=aux, width=4)
            d.arc([hx - 11, y0 + 12, hx + 11, y0 + 31], ang - 22, ang + 22, fill=aux_l, width=2)
            gx, gy = _arc_point(hx, y0 + 21, 10, ang)
            d.rectangle([gx - 2, gy - 2, gx + 1, gy + 1], fill=WHITE)

    return im



def render_frame(oid, state, dirname, frame):
    spec = SPEC_BY_ID[oid]
    if spec["size"] == 64:
        body = render_small(oid, dirname, state, frame)
    else:
        body = render_boss(oid, dirname, state, frame)

    arr = np.array(body)
    bm = arr[..., 3] == 255
    assert set(np.unique(arr[..., 3]).tolist()) <= {0, 255}, (oid, state, dirname, frame)
    ys = np.where(bm)[0]
    assert ys.size > 0, (oid, state, dirname, frame)
    lo, hi = spec["body"]
    assert int(ys.min()) >= lo and int(ys.max()) < hi, (
        oid, state, dirname, frame, int(ys.min()), int(ys.max()), spec["body"])

    P = PALETTES[oid]
    img = compose(body, spec["size"], spec["shadow"], P["main"], P["main_d"])

    farr = np.array(img)
    fm = farr[..., 3] == 255
    fys, fxs = np.where(fm)
    size = spec["size"]
    assert int(fxs.min()) >= 1 and int(fys.min()) >= 1, (oid, state, dirname, frame)
    assert int(fxs.max()) <= size - 2 and int(fys.max()) <= size - 2, (oid, state, dirname, frame)
    cols = set(map(tuple, farr[fm][:, :3].tolist()))
    assert 8 <= len(cols) <= 24, (oid, state, dirname, frame, len(cols))
    allowed = set(P["colors"]) | {SHADOW_OUT, SHADOW_IN}
    assert cols <= allowed, (oid, state, dirname, frame, cols - allowed)
    return img


def frame_path(spec, state, dirname, n):
    return SPRITES / spec["sub"] / f"{spec['prefix']}_{state}_{dirname}_{n:02d}.png"


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def generate():
    total = 0
    counts = {}
    for spec in OBJECT_SPECS:
        outdir = SPRITES / spec["sub"]
        outdir.mkdir(parents=True, exist_ok=True)
        cnt = 0
        for state in spec["states"]:
            for dirname in DIRS:
                for n in range(1, STATE_FRAMES[state] + 1):
                    img = render_frame(spec["id"], state, dirname, n)
                    img.save(frame_path(spec, state, dirname, n), format="PNG", optimize=False)
                    cnt += 1
        counts[spec["id"]] = cnt
        total += cnt
    print(f"player_frames= {counts['player']}")
    print(f"enemy_frames= {counts['enemy_a'] + counts['enemy_b'] + counts['enemy_c']}")
    print(f"boss_frames= {counts['enemy_boss_c1'] + counts['enemy_boss_c2']}")
    print(f"anim_total= {total}")
    return total


# ---------------------------------------------------------------------------
# 自检（--selfcheck）
# ---------------------------------------------------------------------------
def _shadow_ref(size, box):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    dr.ellipse(box, fill=(*SHADOW_OUT, 255))
    dr.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=(*SHADOW_IN, 255))
    return np.array(im)


def run_selfcheck(write_evidence=True):
    lines = []

    def rec(s):
        lines.append(s)
        print(s)

    expected = []
    for spec in OBJECT_SPECS:
        for state in spec["states"]:
            for dirname in DIRS:
                for n in range(1, STATE_FRAMES[state] + 1):
                    expected.append((spec, state, dirname, n, frame_path(spec, state, dirname, n)))
    exp_set = {p.resolve() for _, _, _, _, p in expected}

    # extra png in the three actor directories
    extra = 0
    for sub in ("Player", "Enemies", "Boss"):
        d = SPRITES / sub
        if d.exists():
            for p in d.glob("*.png"):
                if p.resolve() not in exp_set:
                    extra += 1

    refs = {}
    for spec in OBJECT_SPECS:
        refs[spec["id"]] = _shadow_ref(spec["size"], spec["shadow"])

    stats = dict(
        missing=0, size_bad=0, rgba_ok=0, alpha_binary_ok=0, nonempty=0,
        color_ok=0, margin_ok=0, shadow_ok=0, parallax_ok=0, palette_ok=0, bounds_ok=0,
        md5_ok=0, md5_bad=0, render_error=0,
    )
    bad_notes = []
    per_obj_count = {}
    per_obj_colors = {}
    md5_manifest = []

    for spec, state, dirname, n, path in expected:
        oid = spec["id"]
        size = spec["size"]
        per_obj_count[oid] = per_obj_count.get(oid, 0) + 1
        if not path.exists():
            stats["missing"] += 1
            bad_notes.append(f"MISSING {path}")
            continue
        raw = path.read_bytes()
        md5 = hashlib.md5(raw).hexdigest()
        md5_manifest.append(f"{md5}  {path.relative_to(ROOT).as_posix()}")
        im = Image.open(io.BytesIO(raw))
        if im.size != (size, size):
            stats["size_bad"] += 1
            bad_notes.append(f"SIZE {path} {im.size}")
        if im.mode == "RGBA":
            stats["rgba_ok"] += 1
        else:
            bad_notes.append(f"MODE {path} {im.mode}")
        arr = np.array(im.convert("RGBA"))
        alphas = set(np.unique(arr[..., 3]).tolist())
        if alphas <= {0, 255}:
            stats["alpha_binary_ok"] += 1
        else:
            bad_notes.append(f"ALPHA {path} {sorted(alphas)}")
        mask = arr[..., 3] == 255
        n_opaque = int(mask.sum())
        if n_opaque > 0:
            stats["nonempty"] += 1
        else:
            bad_notes.append(f"EMPTY {path}")
        cols = set(map(tuple, arr[mask][:, :3].tolist())) if n_opaque else set()
        per_obj_colors.setdefault(oid, set()).update(cols)
        if 8 <= len(cols) <= 24:
            stats["color_ok"] += 1
        else:
            bad_notes.append(f"COLORS {path} {len(cols)}")
        allowed = set(PALETTES[oid]["colors"]) | {SHADOW_OUT, SHADOW_IN}
        if cols <= allowed:
            stats["palette_ok"] += 1
        else:
            bad_notes.append(f"PALETTE {path} {sorted(cols - allowed)}")
        if (arr[0, :, 3].max() == 0 and arr[-1, :, 3].max() == 0 and
                arr[:, 0, 3].max() == 0 and arr[:, -1, 3].max() == 0):
            stats["margin_ok"] += 1
        else:
            bad_notes.append(f"MARGIN {path}")
        # shadow ellipse pixels at/below pivot must exactly equal the reference ellipse
        # (no glow, no body over the shadow); body glow outside the ellipse is allowed
        py = spec["pivot"][1]
        y1 = spec["shadow"][3]
        ref = refs[oid]
        band = arr[py:y1 + 1]
        band_ref = ref[py:y1 + 1]
        rim = band_ref[..., 3] == 255
        shadow_ok = np.array_equal(band[rim], band_ref[rim])
        is_shadow = (((arr[..., :3] == SHADOW_OUT).all(axis=-1)
                      | (arr[..., :3] == SHADOW_IN).all(axis=-1)) & (arr[..., 3] == 255))
        if shadow_ok and not (is_shadow & (ref[..., 3] != 255)).any():
            stats["shadow_ok"] += 1
        else:
            bad_notes.append(f"SHADOW {path}")
        # parallax band (pivot..shadow y1): outside the shadow ellipse only this object's glow
        # colours (main / main_d) are allowed; any other body pixel poking out is rejected
        band_out = (band_ref[..., 3] != 255) & (band[..., 3] == 255)
        glow_cols = {PALETTES[oid]["main"], PALETTES[oid]["main_d"]}
        outside_cols = set(map(tuple, band[band_out][:, :3].tolist()))
        if outside_cols <= glow_cols:
            stats["parallax_ok"] += 1
        else:
            bad_notes.append(f"PARALLAX {path} {sorted(outside_cols - glow_cols)}")
        # outside body+glow band must be fully transparent
        blo, bhi = spec["body"]
        top_clear = arr[:blo - 2, :, 3].max() == 0
        bot_clear = arr[y1 + 1:, :, 3].max() == 0
        if top_clear and bot_clear:
            stats["bounds_ok"] += 1
        else:
            bad_notes.append(f"BOUNDS {path}")
        # determinism: re-render in memory and compare md5 with file
        try:
            rerender = render_frame(oid, state, dirname, n)
            if hashlib.md5(png_bytes(rerender)).hexdigest() == md5:
                stats["md5_ok"] += 1
            else:
                stats["md5_bad"] += 1
                bad_notes.append(f"MD5 {path}")
        except Exception as exc:  # noqa: BLE001
            stats["render_error"] += 1
            bad_notes.append(f"RENDER {path} {exc!r}")

    player_frames = per_obj_count.get("player", 0)
    enemy_frames = sum(per_obj_count.get(k, 0) for k in ("enemy_a", "enemy_b", "enemy_c"))
    boss_frames = sum(per_obj_count.get(k, 0) for k in ("enemy_boss_c1", "enemy_boss_c2"))
    total = player_frames + enemy_frames + boss_frames

    rec(f"# IT-002 actors selfcheck ({ROOT.name})")
    rec(f"player_frames= {player_frames} (expect 48)")
    rec(f"enemy_frames= {enemy_frames} (expect 216: a/b/c 72 each)")
    rec(f"boss_frames= {boss_frames} (expect 144: c1/c2 72 each)")
    rec(f"anim_total= {total} (expect 408)")
    rec(f"anim_missing= {stats['missing']}")
    rec(f"extra_png= {extra}")
    rec(f"size_bad= {stats['size_bad']} (64x64 player/enemies, 128x128 boss)")
    rec(f"rgba_ok= {stats['rgba_ok']} / {total}")
    rec(f"alpha_binary_ok= {stats['alpha_binary_ok']} / {total}")
    rec(f"nonempty= {stats['nonempty']} / {total}")
    rec(f"color_ok= {stats['color_ok']} / {total} (8-24 colors excl. transparent)")
    rec(f"palette_ok= {stats['palette_ok']} / {total} (shared per-object palette)")
    rec(f"margins_ok= {stats['margin_ok']} / {total} (1px safe border all sides)")
    rec(f"shadow_ok= {stats['shadow_ok']} / {total} (foot shadow ellipse exact, no glow on shadow)")
    rec(f"parallax_ok= {stats['parallax_ok']} / {total} (band outside shadow ellipse: glow colours only)")
    rec(f"body_bounds_ok= {stats['bounds_ok']} / {total} (body y in spec band, glow <=2px)")
    rec(f"md5_deterministic= {stats['md5_ok']} / {total} (re-render md5 == on-disk md5)")
    rec(f"md5_bad= {stats['md5_bad']}")
    rec(f"render_error= {stats['render_error']}")
    for oid in sorted(per_obj_colors):
        rec(f"palette_used[{oid}]= {len(per_obj_colors[oid])} colors")
    if bad_notes:
        rec(f"bad_notes= {len(bad_notes)}")
        for b in bad_notes[:40]:
            rec("  " + b)
    ok = (total == 408 and extra == 0 and stats["missing"] == 0 and stats["size_bad"] == 0
          and stats["rgba_ok"] == total and stats["alpha_binary_ok"] == total
          and stats["nonempty"] == total and stats["color_ok"] == total
          and stats["palette_ok"] == total and stats["margin_ok"] == total
          and stats["shadow_ok"] == total and stats["parallax_ok"] == total and stats["bounds_ok"] == total
          and stats["md5_ok"] == total and stats["md5_bad"] == 0 and stats["render_error"] == 0)
    rec(f"selfcheck= {'PASS' if ok else 'FAIL'}")
    rec(f"md5_manifest_sha256= {hashlib.sha256(chr(10).join(md5_manifest).encode()).hexdigest()}")

    if write_evidence:
        EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
        EVIDENCE.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"evidence_written= {EVIDENCE.relative_to(ROOT).as_posix()}")
    return 0 if ok else 1


def main(argv):
    if "--selfcheck" in argv:
        return run_selfcheck(write_evidence="--no-evidence" not in argv)
    generate()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
