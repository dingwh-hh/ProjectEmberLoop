"""手部武器小图生成脚本（IT-002，art/ART.md 3.0.0 §2.5 / §3 / §6.2）。
历史（IT-009 起出图主路线为 Qwen-Image 2512 + 后处理，见 art/ART.md 4.0.0 §6 / build_weapon_hands_qwen.py）

产出 3 张 16x16 RGBA 二值 alpha 小图：
  client/Art/Sprites/weapon_pistol_hand.png
  client/Art/Sprites/weapon_smg_hand.png
  client/Art/Sprites/weapon_shotgun_hand.png

规格：侧面视图，枪口朝右（+X，0°）；握把锚点 (4, 8)、枪口端 (14, 8)；
四周 1px 安全边；主色青系 + 1 辅色（霓虹品红），硬边发光（1px 描边 + 1px 暗一档外晕），
无抗锯齿 / 无半透明；色数 8-16（不含透明）。可重复执行，同输入同输出。
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "client" / "Art" / "Sprites"
SIZE = 16
SAFE = 1  # 四周 1px 安全边（x/y = 0 与 15 必须透明）

GRIP = (4, 8)    # 握把锚点（握把中心，须不透明）
MUZZLE = (14, 8)  # 枪口端（枪口处须不透明）

# 色板（主色青系 + 辅色霓虹品红；O/o 为 §4.2 硬边发光：亮色描边 + 同色暗一档外晕）
PALETTE = {
    ".": None,                      # 透明
    "O": (0x00, 0xF0, 0xFF, 255),   # 霓虹青：1px 主发光描边（§4.1 #00f0ff）
    "o": (0x00, 0x90, 0xA8, 255),   # 霓虹青暗一档：1px 外晕
    "C": (0x00, 0xC8, 0xD8, 255),   # 青系枪身中间调
    "h": (0x0A, 0x5C, 0x6B, 255),   # 青系暗部
    "L": (0xE8, 0xF6, 0xFF, 255),   # 冷白高光（§4.1 #e8f6ff）
    "K": (0x0B, 0x0B, 0x1A, 255),   # 深底（§4.1 #0b0b1a）
    "P": (0x1B, 0x14, 0x40, 255),   # 暗部蓝紫（§4.1 #1b1440）
    "M": (0xFF, 0x2E, 0x97, 255),   # 霓虹品红：辅色（§4.1 #ff2e97）
    "m": (0xA0, 0x1A, 0x63, 255),   # 霓虹品红暗部
}

# 填色层（仅枪身实体；发光描边 'O' 与外晕 'o' 由 build 自动计算）
# 每张 16 行 x 16 列；x=0/15、y=0/15 留空。
FILLS = {
    # 手枪：短小紧凑（握把 x4-5 y8-11，套筒 y6-8，枪管至 x13）
    "pistol": [
        "................",  # y0
        "................",  # y1
        "................",  # y2
        "................",  # y3
        "................",  # y4
        "................",  # y5
        ".......LLLCCC...",  # y6 套筒顶高光
        "......PCCCCCCC..",  # y7 套筒/枪管
        "....MMKhhCCCCC..",  # y8 握把顶 + 枪身 + 枪管（x13 实体）
        "....Mm.KKhhhh...",  # y9 握把 + 扳机护圈 + 枪管底
        "....mm..........",  # y10 握把
        "....Mm..........",  # y11 握把底
        "................",  # y12
        "................",  # y13
        "................",  # y14
        "................",  # y15
    ],
    # 冲锋枪：中等长度，带枪托 / 弹匣 / 握把（枪托 x2-3，弹匣 x10-11 y9-11）
    "smg": [
        "................",  # y0
        "................",  # y1
        "................",  # y2
        "................",  # y3
        "................",  # y4
        "..........KK....",  # y5 照门
        "....PLLLLCCCC...",  # y6 机匣顶高光
        "..PPCCCCCCCCCC..",  # y7 枪托 + 枪管
        "..PPMMKhCCCCCC..",  # y8 枪托 + 握把顶 + 枪管（x13 实体）
        "....Mm.KK.PP....",  # y9 握把 + 扳机护圈 + 弹匣
        "....mm..K.MM....",  # y10 握把 + 弹匣辅色带
        "....Mm....PP....",  # y11 握把底 + 弹匣底
        "................",  # y12
        "................",  # y13
        "................",  # y14
        "................",  # y15
    ],
    # 霰弹枪：粗长双管（上/下管以 y7 暗缝分隔，泵动护木 x8-11 y9-10，枪托 x2-3）
    "shotgun": [
        "................",  # y0
        "................",  # y1
        "................",  # y2
        "................",  # y3
        "................",  # y4
        "......LLLLCCCC..",  # y5 上管顶高光
        "......CCCCCCCC..",  # y6 上管
        "..PPPPPPPPPPPP..",  # y7 双管暗缝 + 枪托上沿
        "..PPMMCCCCCCCC..",  # y8 枪托 + 握把 + 下管（x13 实体）
        "..PPMmCCMMMMCh..",  # y9 握把 + 泵动护木（辅色）+ 下管底
        "..PPMmhhmmmmh...",  # y10 枪托底 + 握把 + 护木底
        "................",  # y11
        "................",  # y12
        "................",  # y13
        "................",  # y14
        "................",  # y15
    ],
}

NAMES = ("pistol", "smg", "shotgun")


def _inside_safe(x, y):
    return SAFE <= x <= SIZE - 1 - SAFE and SAFE <= y <= SIZE - 1 - SAFE


def build_grid(fill_rows):
    """由填色层计算 1px 主发光描边 'O' 与 1px 同色暗一档外晕 'o'（硬边，限制在安全边内）。"""
    assert len(fill_rows) == SIZE and all(len(r) == SIZE for r in fill_rows)
    grid = [list(r) for r in fill_rows]
    for y in range(SIZE):
        for x in range(SIZE):
            if fill_rows[y][x] != ".":
                continue
            if not _inside_safe(x, y):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SIZE and 0 <= ny < SIZE and fill_rows[ny][nx] != ".":
                    grid[y][x] = "O"
                    break
    halo = []
    for y in range(SIZE):
        for x in range(SIZE):
            if grid[y][x] != "." or not _inside_safe(x, y):
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SIZE and 0 <= ny < SIZE and grid[ny][nx] == "O":
                    halo.append((x, y))
                    break
    for x, y in halo:
        grid[y][x] = "o"
    return grid


def grid_to_image(grid):
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            color = PALETTE[grid[y][x]]
            if color is not None:
                px[x, y] = color
    return img


def verify(name, img, grid):
    """按 ART.md 3.0.0 §2.5 / §3 / §6.2 逐项自检，不通过即抛错。"""
    assert img.size == (SIZE, SIZE), (name, img.size)
    assert img.mode == "RGBA", (name, img.mode)
    px = img.load()
    opaque = 0
    colors = set()
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b, a = px[x, y]
            assert a in (0, 255), (name, x, y, "alpha not binary", a)
            if a == 0:
                continue
            opaque += 1
            colors.add((r, g, b))
    assert opaque > 0, (name, "empty")
    assert 8 <= len(colors) <= 16, (name, "color count", len(colors))
    for y in range(SIZE):
        for x in range(SIZE):
            if not _inside_safe(x, y):
                assert px[x, y][3] == 0, (name, x, y, "safe border violated")
    assert px[GRIP[0], GRIP[1]][3] == 255, (name, "grip anchor empty", GRIP)
    assert px[MUZZLE[0], MUZZLE[1]][3] == 255, (name, "muzzle anchor empty", MUZZLE)
    return opaque, len(colors)


def render_ascii(grid):
    return "\n".join("".join(row) for row in grid)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        grid = build_grid(FILLS[name])
        img = grid_to_image(grid)
        opaque, ncolors = verify(name, img, grid)
        out_path = OUT_DIR / f"weapon_{name}_hand.png"
        img.save(out_path)
        print(f"[ok] {out_path.relative_to(ROOT).as_posix()} 16x16 RGBA "
              f"opaque={opaque} colors={ncolors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
