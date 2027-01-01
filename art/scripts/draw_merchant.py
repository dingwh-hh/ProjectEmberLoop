#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""draw_merchant.py — IT-003 S6 返工商人 idle 4 帧生成器。

规格：art/ART.md 3.2.0 §2.3 / §2.4.1 / §3 / §4 / §5 / §6.2
      docs/design/roguelike-assets.md 0.7.0 §5.1
产物（client/Art/Sprites/，64x64、RGBA、二值 alpha、非空、8-24 色）：
  merchant_idle_01.png（旧固定名 / 第 1 帧）
  merchant_idle_02.png、merchant_idle_03.png、merchant_idle_04.png
帧节奏：4 帧 x 300 ms = 1.2 s 循环（01 -> 02 -> 03 -> 04 -> 01），俯视默认朝 S，
脚底中心枢轴 (32, 52)，脚底阴影椭圆 (20,48)-(43,54)（外圈 #161d2b / 内芯 #10151d，与主角 / 常规敌人同口径），4 帧共用枢轴与调色板。

用法（仓库根执行）：
  python art/scripts/draw_merchant.py              # 生成 4 张 png（确定性，重跑 md5 一致）
  python art/scripts/draw_merchant.py --selfcheck  # 只自检已落盘 4 帧
"""
import hashlib
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "client" / "Art" / "Sprites"
SIZE = 64
PIVOT = (32, 52)
SHADOW = (20, 48, 43, 54)          # 与主角 / 常规敌人同口径：闭区间 (20,48)-(43,54)，中心 (32,52)
BODY_Y = (8, 52)                   # 主体垂直范围 y∈[8,52)

# ---------------------------------------------------------------------------
# 调色板（art/ART.md §4.1 霓虹色板 + 暗一档 / 亮一档；与旧商人造型同色系：青主发光 + 金辅色）
# ---------------------------------------------------------------------------
DEEP = (11, 11, 26)        # #0b0b1a 深底 / 面部暗窗
DARK = (27, 20, 64)        # #1b1440 暗部蓝紫 / 袍摆暗部
SHADOW_OUT = (22, 29, 43)  # #161d2b 脚底阴影外圈（与主角 / 常规敌人同源，ART.md §2.3）
SHADOW_IN = (16, 21, 29)   # #10151d 脚底阴影内芯（与主角 / 常规敌人同源，ART.md §2.3）
MID = (58, 31, 110)        # #3a1f6e 中间调紫（兜帽 / 长袍）
MIDL = (88, 52, 150)       # #583496 紫高光（兜帽高光 / 虹膜）
CYAN = (0, 240, 255)       # #00f0ff 霓虹青（主发光）
CYANM = (0, 190, 210)      # #00bed2 青中间调（IT-010 饰带霓虹常态）
CYAND = (0, 120, 140)      # 青暗一档（外晕 / 饰带常态）
CYANL = (160, 250, 255)    # #a0faff 青亮一档（饰带高亮）
GOLD = (255, 225, 77)      # #ffe14d 霓虹黄（金币）
GOLDD = (170, 130, 20)     # 金暗一档
GOLDL = (255, 245, 180)    # #fff5b4 金亮一档（金币高光）
WHITE = (232, 246, 255)    # #e8f6ff 冷白高光（眼部反光）

PALETTE = (DEEP, DARK, MID, MIDL, CYAN, CYANM, CYAND, CYANL, GOLD, GOLDD, GOLDL, WHITE, SHADOW_OUT, SHADOW_IN)
FRAMES = 4
OUT_NAMES = [f"merchant_idle_{n:02d}.png" for n in range(1, FRAMES + 1)]


# ---------------------------------------------------------------------------
# 绘制辅助
# ---------------------------------------------------------------------------
def _dilate3(mask):
    """3x3 八邻域膨胀（与 draw_actors.py compose 同口径）。"""
    h, w = mask.shape
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    out = np.zeros_like(mask)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def compose(body, shadow_box, glow_bright, glow_dark):
    """叠加发光外轮廓（1px 主强调色 + 1px 暗一档外晕）与脚底阴影椭圆。

    顺序：外晕 -> 发光 -> 阴影（不被发光覆盖）-> 主体（覆盖阴影）。
    """
    arr = np.array(body)
    assert arr.shape == (SIZE, SIZE, 4), arr.shape
    bm = arr[..., 3] == 255
    assert set(np.unique(arr[..., 3]).tolist()) <= {0, 255}
    r1 = _dilate3(bm) & ~bm
    r2 = _dilate3(bm | r1) & ~(bm | r1)

    out = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    out[r2] = (*glow_dark, 255)
    out[r1] = (*glow_bright, 255)

    shadow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    x0, y0, x1, y1 = shadow_box
    ds.ellipse(shadow_box, fill=(*SHADOW_OUT, 255))      # 1px 外圈 #161d2b
    ds.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=(*SHADOW_IN, 255))  # 内芯 #10151d
    sarr = np.array(shadow)
    sm = sarr[..., 3] == 255
    out[sm & ~bm] = sarr[sm & ~bm]                        # 阴影不被发光覆盖
    out[bm] = arr[bm]                                     # 主体位于阴影之上
    return Image.fromarray(out, "RGBA")


def _mods(frame):
    """4 帧 idle 姿态参数（仅 1-2 px 起伏 / 摆动，不整体位移）。

    IT-010 3d：两个独立相位交替（a: 头/金币上下 1px；b: 衣摆 2px + 饰带霓虹），
    帧态 f1=00 -> f2=10 -> f3=11 -> f4=01 -> f1，使 4 段循环帧差均匀。
    """
    a = frame in (2, 3)
    b = frame in (3, 4)
    return dict(
        breath=1 if a else 0,      # 头 / 肩下压 1px
        lift=-1 if a else 0,       # 手部金币堆上提 1px
        sway=2 if b else 0,        # 衣摆右 2px 摆动（ART.md §2.4.1：仅 1–2 px 起伏）
        arm=2 if b else 0,         # 双袖右摆 2px
        neon=b,                    # 饰带 / 眼部霓虹亮起
    )


def render_body(frame):
    """绘制第 frame 帧主体（不含发光与阴影）。"""
    M = _mods(frame)
    breath, lift, sway, neon, arm = M["breath"], M["lift"], M["sway"], M["neon"], M["arm"]
    scarf_main = CYANM if neon else CYAND
    scarf_hi = CYANL if neon else CYAN

    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # ---------------- 手臂 / 袖子（金币堆在袖口下方） ----------------
    d.ellipse([13 + arm, 37, 23 + arm, 46], fill=MID)
    d.ellipse([41 + arm, 37, 51 + arm, 46], fill=MID)
    d.rectangle([14 + arm, 40, 21 + arm, 41], fill=MIDL)
    d.rectangle([42 + arm, 40, 49 + arm, 41], fill=MIDL)

    # ---------------- 躯干 / 长袍 ----------------
    d.ellipse([20, 30, 44, 47], fill=MID)                 # 肩线 + 袍身
    d.ellipse([23 + sway, 30, 37 + sway, 36], fill=MIDL)  # 肩线高光（随 b 相位 2px）
    d.ellipse([21 + sway, 40, 43 + sway, 49], fill=DARK)  # 袍摆暗部（sway ≤ 2px 摆动）
    d.rectangle([31, 32, 33, 41], fill=scarf_main)        # 中央围巾饰带
    d.rectangle([31, 33, 31, 36], fill=scarf_hi)          # 饰带高光
    d.rectangle([31, 42, 32, 47], fill=scarf_main)        # 饰带下摆

    # ---------------- 脚（脚底前端鞋尖 2-3px，落在地面不随呼吸移动） ----------------
    for fx in (25, 34):
        d.ellipse([fx, 44, fx + 5, 49], fill=DARK)
        d.rectangle([fx + 1, 48, fx + 4, 49], fill=CYAN)
        d.rectangle([fx + 2, 49, fx + 3, 49], fill=CYANL)

    # ---------------- 双手金币堆（随呼吸上提 1px；最低一行 y=49，发光不越过 y=51） ----------------
    cy = lift
    # 左手（画面左）
    d.ellipse([12, 42 + cy, 22, 48 + cy], fill=GOLDD)     # 底层金币暗边
    d.ellipse([13, 41 + cy, 21, 47 + cy], fill=GOLDD)     # 底层金币
    d.ellipse([15, 42 + cy, 18, 44 + cy], fill=GOLD)      # 底层高光
    d.ellipse([16, 37 + cy, 23, 43 + cy], fill=GOLDD)     # 顶层金币
    d.ellipse([17, 38 + cy, 20, 40 + cy], fill=GOLD)      # 顶层高光
    d.rectangle([17, 42 + cy, 22, 42 + cy], fill=GOLDD)   # 顶层下缘暗部
    # 右手（画面右）
    d.ellipse([41, 42 + cy, 51, 48 + cy], fill=GOLDD)
    d.ellipse([42, 41 + cy, 50, 47 + cy], fill=GOLDD)
    d.ellipse([45, 42 + cy, 48, 44 + cy], fill=GOLD)
    d.ellipse([40, 37 + cy, 47, 43 + cy], fill=GOLDD)
    d.ellipse([43, 38 + cy, 46, 40 + cy], fill=GOLD)
    d.rectangle([41, 42 + cy, 46, 42 + cy], fill=GOLDD)

    # ---------------- 头部 / 兜帽（头顶椭圆 + 面部暗窗发光的眼） ----------------
    hy = 8 + breath
    d.ellipse([21, hy, 43, hy + 21], fill=MID)            # 兜帽轮廓
    d.ellipse([23, hy + 2, 36, hy + 8], fill=MIDL)        # 兜帽左上高光
    d.ellipse([24, hy + 14, 41, hy + 21], fill=DARK)      # 兜帽下缘暗部
    d.ellipse([26, hy + 4, 38, hy + 16], fill=DEEP)       # 面部暗窗
    if neon:
        d.ellipse([28, hy + 6, 36, hy + 14], outline=CYAN)  # 眼部霓虹脉冲圈
    d.ellipse([29, hy + 7, 35, hy + 13], fill=MIDL)       # 虹膜
    d.ellipse([31, hy + 9, 33, hy + 11], fill=DEEP)       # 瞳孔
    d.rectangle([30, hy + 8, 30, hy + 8], fill=WHITE)     # 冷白反光
    return im


def render_frame(frame):
    """渲染第 frame 帧（1..4），返回 RGBA Image。"""
    body = render_body(frame)
    img = compose(body, SHADOW, CYAN, CYAND)

    arr = np.array(img)
    bm = arr[..., 3] == 255
    assert set(np.unique(arr[..., 3]).tolist()) <= {0, 255}, frame
    ys, xs = np.where(bm)
    assert ys.size > 0, frame
    # 安全边 ≥ 1 px（四边全透明）
    assert (arr[0, :, 3].max() == 0 and arr[-1, :, 3].max() == 0
            and arr[:, 0, 3].max() == 0 and arr[:, -1, 3].max() == 0), frame
    # 主体垂直范围 y∈[8,52)，发光最多外扩 2px
    body_arr = np.array(body)
    bys = np.where(body_arr[..., 3] == 255)[0]
    assert int(bys.min()) >= BODY_Y[0] and int(bys.max()) < BODY_Y[1], (
        frame, int(bys.min()), int(bys.max()))
    # 阴影椭圆行（pivot 下方 52..55）必须精确等于参考阴影（无发光、无主体）
    assert np.array_equal(arr[PIVOT[1]:SHADOW[3] + 1], _shadow_ref()[PIVOT[1]:SHADOW[3] + 1]), frame
    # 色数 8-24（不含透明）且属于固定调色板
    cols = set(map(tuple, arr[bm][:, :3].tolist()))
    assert 8 <= len(cols) <= 24, (frame, len(cols))
    assert cols <= set(PALETTE), (frame, sorted(cols - set(PALETTE)))
    return img


def _shadow_ref():
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = SHADOW
    dr.ellipse(SHADOW, fill=(*SHADOW_OUT, 255))
    dr.ellipse((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill=(*SHADOW_IN, 255))
    return np.array(im)


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=False)
    return buf.getvalue()


def generate():
    SPRITES.mkdir(parents=True, exist_ok=True)
    frames = []
    md5s = []
    for n in range(1, FRAMES + 1):
        img = render_frame(n)
        raw = png_bytes(img)
        out = SPRITES / OUT_NAMES[n - 1]
        out.write_bytes(raw)
        md5 = hashlib.md5(raw).hexdigest()
        md5s.append(md5)
        frames.append(np.array(img))
    # 4 帧互异（两两像素差 > 0）且 md5 互异
    diffs = {}
    for i in range(FRAMES):
        for j in range(i + 1, FRAMES):
            a, b = frames[i], frames[j]
            diff = int(np.any(a != b, axis=-1).sum())
            assert diff > 0, (i + 1, j + 1)
            diffs[(i + 1, j + 1)] = diff
    assert len(set(md5s)) == FRAMES, md5s
    print(f"merchant_frames= {FRAMES}")
    for n in range(1, FRAMES + 1):
        arr = frames[n - 1]
        bm = arr[..., 3] == 255
        cols = len(set(map(tuple, arr[bm][:, :3].tolist())))
        print(f"merchant_idle_{n:02d}: md5={md5s[n - 1]} colors={cols} opaque={int(bm.sum())}")
    print("frame_diff_px= " + " ".join(f"{k[0]}-{k[1]}:{v}" for k, v in diffs.items()))
    return FRAMES


def selfcheck():
    ok = 0
    for n in range(1, FRAMES + 1):
        path = SPRITES / OUT_NAMES[n - 1]
        if not path.exists():
            print(f"MISSING {path}")
            continue
        raw = path.read_bytes()
        assert hashlib.md5(raw).hexdigest() == hashlib.md5(png_bytes(render_frame(n))).hexdigest(), path
        ok += 1
    print(f"merchant_frames= {ok}")
    return ok == FRAMES


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        sys.exit(0 if selfcheck() else 1)
    generate()
    sys.exit(0)
