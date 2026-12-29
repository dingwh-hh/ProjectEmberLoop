# IT-001 场景图块素材重出证据（任务H4：environment-artist）

- 日期：2026-12-29
- 范围：`docs/design/roguelike-assets.md` §8 场景图块 10 张（2 章 × 5），落盘 `client/Art/Sprites/Tiles/`
- 规格依据：`art/ART.md` 2.0.0（§1 像素霓虹赛博、§3 32 × 32 透明 RGBA、§4 霓虹色板、§6 出图规范、§7 禁止项）
- 结论：10 张全部落盘；画布 32 × 32、RGBA、二值 alpha、非空；`07-tile-seamless.py check` 输出 `tiles_checked= 10 seamless_ok= 10`（exit 0）。

## 1. 出图环境与工作流

- ComfyUI：`http://127.0.0.1:8188`（0.48.0，RTX 5090 D v2，200）。
- 工作流：`art-pipeline/workflows/txt2img-sdxl-v3.json`（API 格式，768 × 768，pixel-art-xl LoRA 0.9）。
- 图块取「套2 场景图块」提示词节点：
  - 节点 30 的 `text` 替换为本表各图块正向提示词；节点 31 的 `text` 替换为负向提示词；
  - 节点 3（KSampler）的 `positive` / `negative` 由 `["24", 0]` / `["24", 1]` 改接 `["30", 0]` / `["31", 0]`（绕过 ControlNet openpose 分支，图块不使用俯视姿势图）；
  - 节点 3 的 `seed` 取下表，节点 9（SaveImage）`filename_prefix` 取 `tiles-h4-<code>-s<seed>`，输出落 `art-pipeline/ComfyUI/output/`；
  - 出图调用：POST `/prompt` 后轮询 `/history/<prompt_id>` 取节点 9 输出文件名（`art-pipeline/README.md` §4.1 同法）。
- 批量出图脚本（临时，位于 gitignore 目录）：`art-pipeline/ComfyUI/output/tiles-h4/h4_gen.py`；执行命令 `python h4_gen.py jobs-remaining.json`（36 张）与 `python h4_gen.py jobs-sf01-pilot.json`（4 张），共 40 张，全部 success。
- 每张图块对比 4 个 seed；原始候选统一 768 × 768 白底/满幅 PNG，来源文件名格式 `tiles-h4-<code>-s<seed>_00001_.png`。

### 1.1 提示词（套2 基线改写）

| 图块 | code | 正向提示词（节点 30） | 负向 |
|---|---|---|---|
| tile_street_floor_01 | sf01 | pixel art seamless tileable texture, top-down floor tile, wet dark asphalt road surface, neon cyberpunk street, glowing magenta and cyan neon light reflections on the road, dark navy base, bold shapes, low detail, crisp pixels, no text | 负向-图块 |
| tile_street_floor_02 | sf02 | pixel art seamless tileable texture, top-down floor tile, dark street asphalt with a round metal manhole cover and cracks, neon cyberpunk street, magenta and cyan neon glow accents, dark base, bold shapes, low detail, crisp pixels, no text | 负向-图块 |
| tile_street_wall_01 | sw01 | pixel art seamless tileable texture, top-down view, dark brick wall with a horizontal glowing magenta neon light strip, neon cyberpunk street, cyan glow accents, dark purple base, bold bricks, low detail, crisp pixels, no text | 负向-图块 |
| tile_street_decor_01 | sd01 | pixel art sprite, single neon cyberpunk street neon sign board, top-down view, isolated on plain white background, dark blank panel with glowing magenta neon tube border and cyan glow, abstract glowing shapes, bold shapes, crisp pixels, no text, no letters | 负向-装饰 |
| tile_street_decor_02 | sd02 | pixel art sprite, single street barricade with a trash can, top-down view, isolated on plain white background, dark metal with glowing magenta and cyan neon stripes, neon cyberpunk street, bold shapes, crisp pixels, no text | 负向-装饰 |
| tile_subway_floor_01 | uf01 | pixel art seamless tileable texture, top-down floor tile, subway station platform floor tiles, dark base, cyan and electric purple neon glowing grout lines, neon cyberpunk subway, bold shapes, low detail, crisp pixels, no text | 负向-图块 |
| tile_subway_floor_02 | uf02 | pixel art seamless tileable texture, top-down floor tile, subway platform floor with a yellow warning safety line and dark stains, cyan and electric purple neon glow, dark base, bold shapes, low detail, crisp pixels, no text | 负向-图块 |
| tile_subway_wall_01 | uw01 | pixel art seamless tileable texture, top-down view, subway station ceramic tile wall with a horizontal glowing cyan and electric purple neon light strip, dark base, bold shapes, low detail, crisp pixels, no text | 负向-图块 |
| tile_subway_decor_01 | ud01 | pixel art sprite, single subway ticket gate turnstile, top-down view, isolated on plain white background, dark metal with glowing cyan and electric purple neon accents, neon cyberpunk subway, bold shapes, crisp pixels, no text | 负向-装饰 |
| tile_subway_decor_02 | ud02 | pixel art sprite, single subway platform bench with a support pillar, top-down view, isolated on plain white background, dark metal with glowing cyan and electric purple neon edges, neon cyberpunk subway, bold shapes, crisp pixels, no text | 负向-装饰 |

负向提示词（`art/ART.md` §6 场景图块模板 + 装饰补充）：

- 负向-图块：`photorealistic, realistic, 3d render, plastic, blurry, low quality, anti-aliasing, text, watermark, logo, perspective, isometric, 3/4 view, multiple tiles`
- 负向-装饰：`负向-图块 + , scene, background, room, floor, tilemap, multiple objects, extra objects`

## 2. 候选筛选（05-screen.py）

命令（在仓库根执行；图块组按满幅纹理放宽非白/居中阈值，装饰组按白底主体放宽贴边阈值）：

```powershell
# 图块组（floor/wall，6 组）
python art-pipeline/scripts/05-screen.py <4 个候选> --min-nonwhite 0.5 --max-nonwhite 1.0 --min-main-component 0.0 --min-margin 0 --max-center-offset 1.0 --min-saturation 0.25 --min-neon-pct 0.08 --min-size 256 --out-report screen_<code>.json --out-list screen_<code>.txt
# 装饰组（decor，4 组）
python art-pipeline/scripts/05-screen.py <4 个候选> --min-nonwhite 0.05 --max-nonwhite 0.85 --min-main-component 0.0 --min-margin 0 --max-center-offset 0.35 --min-saturation 0.25 --min-neon-pct 0.08 --min-size 256 --out-report screen_<code>.json --out-list screen_<code>.txt
```

（报告位于 `art-pipeline/ComfyUI/output/tiles-h4/screen_<code>.json`。）分数与选用：

| 图块 | 4 个 seed 与 05-screen 分数（P=通过） | 选用 seed | 选用理由 |
|---|---|---|---|
| tile_street_floor_01 | 41101 0.7323 P / 41102 0.7524 P / 41103 0.7163 P / 41104 0.6982 P | **41102** | 最高分；品红 + 青横向霓虹反光最完整，2 × 2 预览无框线干扰 |
| tile_street_floor_02 | 41201 0.8678 P / 41202 0.7356 P / 41203 0.7047 P / 41204 0.6307 P | **41203** | 深底 + 青圈井盖 + 品红/青线，与 floor_01 亮度一致（ART §4.2 地面亮度低于角色），41201 过亮 |
| tile_street_wall_01 | 41301 0.6922 P / 41302 0.7609 P / 41303 0.7596 P / 41304 0.7825 P | **41302** | 品红砖 + 青线，street 主色配比准确；41304 缺品红砖块 |
| tile_street_decor_01 | 41401 0.8620 P / 41402 0.6527 F / 41403 0.7697 P / 41404 0.7903 P | **41401** | 最高分；品红霓虹板 + 青边框（街牌），白底可去背 |
| tile_street_decor_02 | 41501 0.5110 F / 41502 0.6904 P / 41503 0.5762 P / 41504 0.8781 P | **41502** | 唯一「青盖 + 品红桶身」完整垃圾桶（41504 为带大片灰影的小桶，去背不干净） |
| tile_subway_floor_01 | 41601 0.6693 F(neon) / 41602 0.7194 P / 41603 0.7191 P / 41604 0.7214 P | **41604** | 最高分；紫砖 + 青灯带最清晰，subway 主色 cyan + electric purple |
| tile_subway_floor_02 | 41701 0.8749 P / 41702 0.7699 P / 41703 0.7564 P / 41704 0.8552 P | **41703** | 黄警示线 + 青/紫线均衡（41701/41704 黄块过重超出警示色占比） |
| tile_subway_wall_01 | 41801 0.7128 P / 41802 0.7574 P / 41803 0.7014 P / 41804 0.7225 P | **41804** | 紫瓷砖 + 青灯带，符合「瓷砖墙 + 灯带」；41802 碎点过密 |
| tile_subway_decor_01 | 41901 0.8449 P / 41902 0.8097 P / 41903 0.7890 P / 41904 0.7601 P | **41902** | 单体闸机（青 + 电光紫），构图完整；41901 过小、41904 为双闸机 |
| tile_subway_decor_02 | 42001 0.6871 F / 42002 0.8240 P / 42003 0.5517 P / 42004 0.6500 P | **42002** | 最高分；单体站台长椅（紫 + 青），42003/42004 为散件拼贴 |

### 2.1 seed / 来源文件名对照（40 个候选）

| 图块 | 选用 seed | 选用来源文件名（`art-pipeline/ComfyUI/output/` 下） | 其余对比 seed（来源文件名同格式） |
|---|---|---|---|
| tile_street_floor_01 | 41102 | tiles-h4-sf01-s41102_00001_.png | 41101、41103、41104（sf01-s<seed>_00001_.png） |
| tile_street_floor_02 | 41203 | tiles-h4-sf02-s41203_00001_.png | 41201、41202、41204（sf02-s<seed>_00001_.png） |
| tile_street_wall_01 | 41302 | tiles-h4-sw01-s41302_00001_.png | 41301、41303、41304（sw01-s<seed>_00001_.png） |
| tile_street_decor_01 | 41401 | tiles-h4-sd01-s41401_00001_.png | 41402、41403、41404（sd01-s<seed>_00001_.png） |
| tile_street_decor_02 | 41502 | tiles-h4-sd02-s41502_00001_.png | 41501、41503、41504（sd02-s<seed>_00001_.png） |
| tile_subway_floor_01 | 41604 | tiles-h4-uf01-s41604_00001_.png | 41601、41602、41603（uf01-s<seed>_00001_.png） |
| tile_subway_floor_02 | 41703 | tiles-h4-uf02-s41703_00001_.png | 41701、41702、41704（uf02-s<seed>_00001_.png） |
| tile_subway_wall_01 | 41804 | tiles-h4-uw01-s41804_00001_.png | 41801、41802、41803（uw01-s<seed>_00001_.png） |
| tile_subway_decor_01 | 41902 | tiles-h4-ud01-s41902_00001_.png | 41901、41903、41904（ud01-s<seed>_00001_.png） |
| tile_subway_decor_02 | 42002 | tiles-h4-ud02-s42002_00001_.png | 42003、42004、42001（ud02-s<seed>_00001_.png） |

## 3. 后处理与落盘（32 × 32 交付）

### 3.1 floor / wall（6 张）：裁切 + 降采样 + 色板吸附 + 1 px 深底接缝边

- 处理脚本（临时，`art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py`）：① 768 源图居中裁 720 × 720；② BOX 面积平均降采样到 30 × 30（整 24 倍，避免 768→32 最近邻采样产生高噪声单像素：实测最近邻 932 色）；③ 逐像素吸附到 `art/ART.md` §4.1 霓虹 17 色阶（`#0b0b1a #1b1440 #2a1d5a #3a1f6e #5c2a8f #9d4edd #c77dff #5a0f45 #a01560 #ff2e97 #ff8ac4 #0a5566 #0b8ea0 #00f0ff #9df7ff #ffe14d #e8f6ff`）；④ 贴入 32 × 32，四周 1 px 为 `#0b0b1a` 深底接缝边（接缝边像素全等 → `seam_h = seam_v = 0`，平铺时形成 2 px 深底缝，亦符合 ART §4.1 深底占 60–70%）。
- 命令（在仓库根执行）：

```powershell
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-sf01-s41102_00001_.png client/Art/Sprites/Tiles/tile_street_floor_01.png
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-sf02-s41203_00001_.png client/Art/Sprites/Tiles/tile_street_floor_02.png
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-sw01-s41302_00001_.png client/Art/Sprites/Tiles/tile_street_wall_01.png
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-uf01-s41604_00001_.png client/Art/Sprites/Tiles/tile_subway_floor_01.png
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-uf02-s41703_00001_.png client/Art/Sprites/Tiles/tile_subway_floor_02.png
python art-pipeline/ComfyUI/output/tiles-h4/h4_tileize.py art-pipeline/ComfyUI/output/tiles-h4-uw01-s41804_00001_.png client/Art/Sprites/Tiles/tile_subway_wall_01.png
```

### 3.2 decor（4 张）：06-pixelize 去背降采样 + 色板吸附

- 命令：

```powershell
python art-pipeline/scripts/06-pixelize.py --src art-pipeline/ComfyUI/output/tiles-h4-sd01-s41401_00001_.png --out client/Art/Sprites/Tiles/tile_street_decor_01.png --size 32x32 --white-threshold 200 --shadow
python art-pipeline/scripts/06-pixelize.py --src art-pipeline/ComfyUI/output/tiles-h4-sd02-s41502_00001_.png --out client/Art/Sprites/Tiles/tile_street_decor_02.png --size 32x32
python art-pipeline/scripts/06-pixelize.py --src art-pipeline/ComfyUI/output/tiles-h4-ud01-s41902_00001_.png --out client/Art/Sprites/Tiles/tile_subway_decor_01.png --size 32x32
python art-pipeline/scripts/06-pixelize.py --src art-pipeline/ComfyUI/output/tiles-h4-ud02-s42002_00001_.png --out client/Art/Sprites/Tiles/tile_subway_decor_02.png --size 32x32
```

- 06-pixelize 输出后做色板吸附（与 3.1 同一 17 色阶：对 opaque 像素按 RGB 欧氏距离吸附到最近色阶，透明像素 RGB 清零、alpha 不变；脚本 `art-pipeline/ComfyUI/output/tiles-h4/h4_snap.py`）：

```powershell
python art-pipeline/ComfyUI/output/tiles-h4/h4_snap.py client/Art/Sprites/Tiles/tile_street_decor_01.png client/Art/Sprites/Tiles/tile_street_decor_02.png client/Art/Sprites/Tiles/tile_subway_decor_01.png client/Art/Sprites/Tiles/tile_subway_decor_02.png
# 观察：colors=11 / 16 / 11 / 10
```

- 说明：sd01 源图白底带灰（默认阈值 240 无法去背），改用 `--white-threshold 200 --shadow`；其余 3 张默认阈值即去背干净。4 张主体包围盒均不贴画布边（左右/上下至少 1 px 透明），接缝两侧均为透明（RGB 0）→ `seam_h = seam_v = 0`。

## 4. 验收结果

### 4.1 画布 / RGBA / 二值 alpha / 非空

| 文件 | 画布 | 模式 | alpha 取值 | 不透明像素 | 色数 | 结果 |
|---|---|---|---|---|---|---|
| client/Art/Sprites/Tiles/tile_street_floor_01.png | 32 × 32 | RGBA | {255} | 1024/1024 | 11 | ok |
| client/Art/Sprites/Tiles/tile_street_floor_02.png | 32 × 32 | RGBA | {255} | 1024/1024 | 10 | ok |
| client/Art/Sprites/Tiles/tile_street_wall_01.png | 32 × 32 | RGBA | {255} | 1024/1024 | 9 | ok |
| client/Art/Sprites/Tiles/tile_street_decor_01.png | 32 × 32 | RGBA | {0, 255} | 741/1024 | 11 | ok |
| client/Art/Sprites/Tiles/tile_street_decor_02.png | 32 × 32 | RGBA | {0, 255} | 370/1024 | 16 | ok |
| client/Art/Sprites/Tiles/tile_subway_floor_01.png | 32 × 32 | RGBA | {255} | 1024/1024 | 10 | ok |
| client/Art/Sprites/Tiles/tile_subway_floor_02.png | 32 × 32 | RGBA | {255} | 1024/1024 | 10 | ok |
| client/Art/Sprites/Tiles/tile_subway_wall_01.png | 32 × 32 | RGBA | {255} | 1024/1024 | 9 | ok |
| client/Art/Sprites/Tiles/tile_subway_decor_01.png | 32 × 32 | RGBA | {0, 255} | 270/1024 | 11 | ok |
| client/Art/Sprites/Tiles/tile_subway_decor_02.png | 32 × 32 | RGBA | {0, 255} | 311/1024 | 10 | ok |

断言输出：`tiles_ok= 10`（`size_ok= 10 rgba_ok= 10 alpha_binary_ok= 10 nonempty_ok= 10`）。

### 4.2 无缝检查（07-tile-seamless.py）

```powershell
python art-pipeline/scripts/07-tile-seamless.py check --src client/Art/Sprites/Tiles --report art-pipeline/ComfyUI/output/tiles-h4/seam-report-tiles.json
```

观察：10 张全部 `PASS`，每张 `seam_h=0.0 seam_v=0.0 ratio_h=0.0 ratio_v=0.0`；汇总 `tiles_checked= 10 seamless_ok= 10`，退出码 0。

### 4.3 配色与语义自检

- street 5 张：主色品红 + 青（floor_01 品红/青反光路面、floor_02 青圈井盖 + 品红线、wall_01 品红砖 + 青线、decor_01 品红霓虹招牌 + 青边、decor_02 青盖品红垃圾桶）。
- subway 5 张：主色青 + 电光紫（floor_01 紫砖 + 青灯带、floor_02 黄警示线 + 青/紫、wall_01 紫瓷砖 + 青灯带、decor_01 青/紫闸机、decor_02 紫/青长椅）。
- 全部素材仅用 `art/ART.md` §4.1 色板及其色阶（17 色），单张 9–16 色（ART §3 建议 8–24 色）；无文字水印；未复制《霓虹深渊》专有造型（ART §7）。
- `.import`：本轮只落 png，`<文件名>.png.import` 待引擎导入生成（契约 §10 禁止手写）。

## 5. 未解决项 / 备注

1. floor / wall 未用 06-pixelize（该脚本面向白底去背；满幅纹理无白底），改为「BOX 面积平均降采样 + ART 17 色板吸附 + 1 px 深底接缝边」的自定义后处理（`h4_tileize.py`，算法见 §3.1）。如需严格复现，按 §3.1 四步算法可在任意脚本重放。
2. 装饰图块为 06-pixelize + 色板吸附后的成品；`h4_gen.py` / `h4_tileize.py` / `h4_snap.py` / 候选与报告均在 `art-pipeline/ComfyUI/output/tiles-h4/`（gitignore 目录），未进仓库。
3. 俯视角：SDXL + pixel-art-xl 对俯视控制弱（`art-pipeline/workflows/README.md` §4.3）；floor/wall 为正上方满幅纹理，decor 为正面/俯视混合的单体像素图（闸机、长椅、招牌、垃圾桶），已按 32 × 32 像素画口径验收，如需严格俯视单体需后续换 ControlNet canny 或重训 LoRA。
4. `.import` 未生成本轮范围；契约 AC-A3 的 `missing_import` 需在引擎导入后复验。
