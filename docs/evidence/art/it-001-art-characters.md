# IT-001 角色 / 敌人 / Boss 素材证据（任务 H2）

- 规格依据：`art/ART.md` 2.0.0（像素霓虹赛博，俯视 8 向默认朝 S）、`docs/design/roguelike-assets.md` 0.4.0 §5 / §7。
- 交付目录：`client/Art/Sprites/`（7 张）。
- 生成环境：ComfyUI `http://127.0.0.1:8188`（`/system_stats` 200），工作流 `art-pipeline/workflows/txt2img-sdxl-v3.json`（768×768，pixel-art-xl 0.9，SDXL base 1.0，dpmpp_2m + karras，24 steps，cfg 7.0）。
- 生成日期：2026-12-29。

## 1. 方法说明

1. **首批（openpose 路线）**：按工作流默认 `ControlNet openpose`（`pose-topdown-768.png`，strength 0.9）+ 套 1 提示词（节点 6/7）逐张 4 seed 出图，共 28 张。
   结果：俯视 8 向未锁住，普遍出现圆形 / 八边形光环、边框、地板场景，背景为深色 / 灰色，不符合「出图阶段白底 + 单体」要求（`05-screen.py` 28 张全部 `FAIL`：`nonwhite_above_max`、`margin_below_min`）。
2. **改用 canny（依据 `art/ART.md` §6「多数 seed 未锁住俯视时可改用同一 union 模型的 canny 模式」）**：
   - 自绘 7 张正上方 90° 俯视剪影（768×768 白底黑剪影，头 / 肩 / 臂 / 脚轮廓），存 `art-pipeline/ComfyUI/input/it001-sil-<key>.png`（key = `player` / `merchant` / `enemy_a` / `enemy_b` / `enemy_c` / `boss_c1` / `boss_c2`），作为 `LoadImage` 节点 20 输入。
   - 节点 23 `SetUnionControlNetType` type 改为 `canny/lineart/anime_lineart/mlsd`，strength 0.9，其余参数不变。
   - 提示词继续遵循 `art/ART.md` §6 套 1（`pixel art sprite ... top-down ... isolated on plain white background ... hard edges, no anti-aliasing, crisp pixels`），负向词沿用工作流节点 7 并追加 `shadow, ground, portrait, front view, side view, face, eyes`（不含 `pixel art` / `pixelated` / `neon`）。
   - 每张 4 个 seed 对比，共 28 张 + `enemy_b` 追加 1 批 4 张（红色装甲加强，见 §2）。
3. **背景归一化预处理（自写内联脚本，参数固定）**：canny 出图背景为低饱和灰（约 156–235），非纯白。
   - 判据：`max(R,G,B) - min(R,G,B) <= 30` 视为中性灰，从画布边框 flood（8 邻域）并以 8 次灰度膨胀吸收边缘灰晕，置为 `(255,255,255)`；
   - 去除与主体分离且面积 `< 300 px`（768 画布）的零散噪点，保留主体与分离肢体 / 金币 / 角等有效部件；
   - 将保留像素整体平移，使包围盒中心对齐画布中心。
4. **筛图**：`05-screen.py`（默认阈值，`--expect-size` 不适用 768 归一化图，未传）对归一化图逐张打分，7 张全部 `PASS`（§4）。
5. **像素化**：`06-pixelize.py --size 64x64|128x128 --feather 1` 输出 RGBA 二值 alpha 终稿（§4 命令）。

## 2. 各素材 seed 对比与选用

> 文件名前缀 `it001-h2-` 位于 `art-pipeline/ComfyUI/output/`；`openpose` 批次前缀 `it001-h2-<asset>-s<seed>_00001_.png`，`canny` 批次前缀 `it001-h2-canny-<asset>-s<seed>_00001_.png`，`enemy_b` 追加批次前缀 `it001-h2-canny2-enemy_b_hit_01-s<seed>_00001_.png`。

| 资产 | 画布 | 候选 seed（openpose 首批） | 候选 seed（canny 批） | 追加批 | 选用 seed | 来源文件 | 选用理由 |
|---|---|---|---|---|---|---|---|
| `player_idle_01.png` | 64×64 | 1101, 1102, 1103, 1104 | 3101, 3102, 3103, 3104 | — | 3103 | `it001-h2-canny-player_idle_01-s3103_00001_.png` | 白底最干净、青色护甲 + 青色发光臂甲语义正确、全身边界完整 |
| `merchant_idle_01.png` | 64×64 | 1201, 1202, 1203, 1204 | 3201, 3202, 3203, 3204 | — | 3204 | `it001-h2-canny-merchant_idle_01-s3204_00001_.png` | 宽檐帽 + 外套轮廓最清晰，青色描边 + 霓虹黄金币（金币语义色） |
| `enemy_a_hit_01.png` | 64×64 | 1301, 1302, 1303, 1304 | 3301, 3302, 3303, 3304 | — | 3304 | `it001-h2-canny-enemy_a_hit_01-s3304_00001_.png` | 白底、霓虹品红主色、瘦长盗匪剪影与双臂展开姿势 |
| `enemy_b_hit_01.png` | 64×64 | 1401, 1402, 1403, 1404 | 3401, 3402, 3403, 3404 | 3801, 3802, 3803, 3804 | 3802 | `it001-h2-canny2-enemy_b_hit_01-s3802_00001_.png` | canny 首批灰色金属占主导（语义色偏弱）→ 追加「深红装甲 combat android」提示词重出 4 seed；3802 全身霓虹红 + 青色护目镜（辅色），轮廓完整、单连通域 |
| `enemy_c_hit_01.png` | 64×64 | 1501, 1502, 1503, 1504 | 3501, 3502, 3503, 3504 | — | 3503 | `it001-h2-canny-enemy_c_hit_01-s3503_00001_.png` | 轻底、俯视巨肩壮汉轮廓最贴近剪影、霓虹品红主色 |
| `enemy_boss_c1_hit_01.png` | 128×128 | 1601, 1602, 1603, 1604 | 3601, 3602, 3603, 3604 | — | 3601 | `it001-h2-canny-enemy_boss_c1_hit_01-s3601_00001_.png` | 电光紫主色 + 品红辅色，尖刺肩甲 / 双角与剪影一致，背景均匀易归一化 |
| `enemy_boss_c2_hit_01.png` | 128×128 | 1701, 1702, 1703, 1704 | 3701, 3702, 3703, 3704 | — | 3702 | `it001-h2-canny-enemy_boss_c2_hit_01-s3702_00001_.png` | 电光紫主色 + 青色发光眼 / 侧环辅色（subway 章青 + 紫），octopus 突变体轮廓完整；3704 头部偏绿语义不符已弃 |

- 共出图 64 张（openpose 28 + canny 28 + 追加 4 + 探索性 pilot 4 组，pilot 不计入对比）。
- 语义色核对：玩家 / 商人 = 霓虹青（商人辅以霓虹黄金币）；敌人 a/c = 霓虹品红、敌人 b = 霓虹红；Boss c1 = 电光紫 + 品红、Boss c2 = 电光紫 + 青；每张 1 主 + 1 辅。

## 3. 处理命令

预处理（背景归一化 + 去噪 + 居中）逻辑见 §1.3，输入 / 输出均在 `C:\Users\b1229\AppData\Local\Temp\opencode\it001_h2\`：`<chosen_source_768>` → `clean_<asset>.png`（768×768，白底，主体居中）。

```powershell
# 检视归一化稿（筛图）
python art-pipeline/scripts/05-screen.py `
  "$tmp\clean_player_idle_01.png" "$tmp\clean_merchant_idle_01.png" "$tmp\clean_enemy_a_hit_01.png" `
  "$tmp\clean_enemy_b_hit_01.png" "$tmp\clean_enemy_c_hit_01.png" `
  "$tmp\clean_enemy_boss_c1_hit_01.png" "$tmp\clean_enemy_boss_c2_hit_01.png" `
  --out-report "$tmp\screen-clean-final.json" --out-list "$tmp\screen-clean-final.txt"

# 像素化交付（06-pixelize.py，--feather 1 收紧白边）
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_player_idle_01.png"    --out client/Art/Sprites/player_idle_01.png         --size 64x64   --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_merchant_idle_01.png"  --out client/Art/Sprites/merchant_idle_01.png       --size 64x64   --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_enemy_a_hit_01.png"   --out client/Art/Sprites/enemy_a_hit_01.png        --size 64x64   --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_enemy_b_hit_01.png"   --out client/Art/Sprites/enemy_b_hit_01.png        --size 64x64   --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_enemy_c_hit_01.png"   --out client/Art/Sprites/enemy_c_hit_01.png        --size 64x64   --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_enemy_boss_c1_hit_01.png" --out client/Art/Sprites/enemy_boss_c1_hit_01.png --size 128x128 --feather 1
python art-pipeline/scripts/06-pixelize.py --src "$tmp\clean_enemy_boss_c2_hit_01.png" --out client/Art/Sprites/enemy_boss_c2_hit_01.png --size 128x128 --feather 1
```

## 4. 自检结果

### 4.1 筛图（05-screen.py，`screen-clean-final.json`）

`candidates= 7 pass= 7`

| 文件 | score | 失败原因 |
|---|---|---|
| `clean_player_idle_01.png` | 0.8708 | - |
| `clean_merchant_idle_01.png` | 0.7472 | - |
| `clean_enemy_a_hit_01.png` | 0.7100 | - |
| `clean_enemy_b_hit_01.png` | 0.8352 | - |
| `clean_enemy_c_hit_01.png` | 0.8848 | - |
| `clean_enemy_boss_c1_hit_01.png` | 0.8364 | - |
| `clean_enemy_boss_c2_hit_01.png` | 0.8329 | - |

### 4.2 交付断言（在仓库根执行，`chars_ok= 7`，exit 0）

```
player_idle_01.png         size=(64, 64)   mode=RGBA alpha_uniq=[0, 255] opaque_px=564  margins=(14, 16, 14, 16) OK=True
merchant_idle_01.png       size=(64, 64)   mode=RGBA alpha_uniq=[0, 255] opaque_px=568  margins=(14, 13, 14, 13) OK=True
enemy_a_hit_01.png         size=(64, 64)   mode=RGBA alpha_uniq=[0, 255] opaque_px=348  margins=(10, 19, 11, 18) OK=True
enemy_b_hit_01.png         size=(64, 64)   mode=RGBA alpha_uniq=[0, 255] opaque_px=638  margins=(11, 13, 11, 13) OK=True
enemy_c_hit_01.png         size=(64, 64)   mode=RGBA alpha_uniq=[0, 255] opaque_px=803  margins=(11, 15, 11, 15) OK=True
enemy_boss_c1_hit_01.png   size=(128, 128) mode=RGBA alpha_uniq=[0, 255] opaque_px=5002 margins=(16, 19, 16, 19) OK=True
enemy_boss_c2_hit_01.png   size=(128, 128) mode=RGBA alpha_uniq=[0, 255] opaque_px=3787 margins=(15, 28, 15, 29) OK=True
chars_ok= 7
```

- 断言项：文件存在、画布尺寸精确、`mode == RGBA`、alpha 仅 `{0,255}`、存在 alpha=255 像素、不透明包围盒四边留边 ≥ 1 px（实际 ≥ 10 px）。
- 遗留：`enemy_boss_c1_hit_01.png` / `enemy_boss_c2_hit_01.png` 为新落盘，尚无同目录 `.png.import`（契约要求由引擎导入生成，禁止手写），待引擎导入补齐；其余 5 张沿用现有 `.png.import`。

## 5. 2026-12-29 S5 修复：按 90° 俯视重出（Review F2）

- 触发：S5 独立 Review 判 F2（P1）——§1–§4 交付的 7 张角色 / 敌人 / Boss 呈正面 / 斜俯视（可见正面五官、胸腹），违反 `art/ART.md` §2.1（俯视 90°、禁止正面平视 / 3/4 斜俯视）与 §7 禁止项 #3；用户 2026-12-29 裁定按俯视重出。
- 手段：本轮前 64 张 SDXL 出图（openpose 28 + canny 28 + 追加 4 + pilot）均未能消除正面五官，按简报「若用出图管线仍无法达成，可采用程序化手绘像素（PIL）绘制俯视像素角色」改用 PIL 1× 像素手绘（无抗锯齿、无半透明，1 px = 1 画布像素），不再使用 ComfyUI / seed。
- 画法：纯代码逐形状画硬边像素（椭圆 / 矩形 / 多边形 / 直线）；调色板取 `art/ART.md` §4.1（深底 `#0b0b1a`、暗部蓝紫 `#1b1440`、中间紫 `#3a1f6e`、霓虹品红 `#ff2e97`、霓虹青 `#00f0ff`、电光紫 `#9d4edd`、霓虹黄 `#ffe14d`、霓虹红 `#ff3b5c`、冷白 `#e8f6ff` 及其同色系明暗档）；发光描边按 §4.2：对主体轮廓 8 邻域外扩 1 px 填主发光色（亮色环）+ 再外扩 1 px 填同色暗一档（外晕），主发光色每图 1 个、辅色 1 个。
- 俯视结构（每张）：画面只画「头顶 / 头罩圆顶 + 肩线（肩甲 / 肩椭圆）+ 躯干遮挡后缩短的腿脚（仅脚尖露出、脚尖朝 S）+ 朝向线索（面朝 S 的护目镜带 / 帽檐 / 下颚触须）」，不绘制五官、胸腹、正面轮廓。

### 5.1 新旧对比

| 资产 | 画布 | 旧版（§1–§4） | 新版（S5）俯视依据 | 语义色 |
|---|---|---|---|---|
| `player_idle_01.png` | 64×64 | 正面 chibi，可见人脸与胸甲 | 深色头罩圆顶（无五官）+ 南缘青色护目镜带；宽肩线 + 青色肩环；双臂青色发光臂甲；仅脚掌短尖露于躯干下方、脚尖青色朝 S | 主霓虹青，辅深青晕 |
| `merchant_idle_01.png` | 64×64 | 正面商人，可见脸部与围巾 | 宽檐帽正上方俯视（帽檐 + 帽冠圆 + 帽带青环，帽檐遮脸无五官）；帽下露外套肩弧青描边；双手持叠放霓虹黄金币；脚尖朝 S | 主霓虹青，辅霓虹黄金币 |
| `enemy_a_hit_01.png` | 64×64 | 正面盗匪，可见人脸 | 头顶部洋红晶体冠（无五官）+ 窄肩线洋红边；双臂向两侧平伸、拳心品红亮点；躯干背脊品红线；双脚尖朝 S | 主霓虹品红 |
| `enemy_b_hit_01.png` | 64×64 | 正面机器人，可见面部与胸板 | 圆顶头盔（顶部天线 + 南缘红色护目镜带，无五官）；矩形背甲 + 红色核心；两侧臂炮；双脚带红色脚尖朝 S | 主霓虹红，辅深红晕 |
| `enemy_c_hit_01.png` | 64×64 | 正面壮汉，可见胸腹肌理 | 小头顶（无五官）+ 品红晶冠；巨肩背影（品红肩环、背部红色 V 形绑带 + 红核心）；两只巨拳在体侧；脚尖朝 S | 主霓虹品红，辅霓虹红 |
| `enemy_boss_c1_hit_01.png` | 128×128 | 正面 Boss，可见脸部与胸甲 | 带双角头颅顶（无五官）+ 南缘品红护目镜带；两块带尖刺肩甲（电光紫描边）；背部电光紫核心环；巨拳品红指节条；双脚尖朝 S | 主电光紫，辅霓虹品红 |
| `enemy_boss_c2_hit_01.png` | 128×128 | 正面 octopus 怪物，可见双眼与口器 | 球状头顶（顶部青色珠 + 紫色甲环，无五官）；下颚触须朝 S；两侧触手 + 青色发光吸盘环；躯干青色核心；下方触手尖朝 S | 主电光紫，辅霓虹青 |

### 5.2 自检（在仓库根执行，exit 0）

| 文件 | 尺寸 | 模式 | alpha 取值 | 不透明像素 | 四边留边（左/上/右/下） | 色数 | 留边 ≥1 |
|---|---|---|---|---|---|---|---|
| `player_idle_01.png` | 64×64 | RGBA | {0,255} | 1946 | 6 / 9 / 5 / 3 | 6 | 是 |
| `merchant_idle_01.png` | 64×64 | RGBA | {0,255} | 2347 | 3 / 9 / 2 / 3 | 9 | 是 |
| `enemy_a_hit_01.png` | 64×64 | RGBA | {0,255} | 1658 | 4 / 4 / 3 / 3 | 7 | 是 |
| `enemy_b_hit_01.png` | 64×64 | RGBA | {0,255} | 1723 | 2 / 2 / 1 / 3 | 8 | 是 |
| `enemy_c_hit_01.png` | 64×64 | RGBA | {0,255} | 1917 | 3 / 6 / 2 / 4 | 9 | 是 |
| `enemy_boss_c1_hit_01.png` | 128×128 | RGBA | {0,255} | 9369 | 4 / 4 / 3 / 11 | 7 | 是 |
| `enemy_boss_c2_hit_01.png` | 128×128 | RGBA | {0,255} | 6129 | 5 / 19 / 4 / 8 | 6 | 是 |

`chars_ok= 7`（存在 / 尺寸精确 / RGBA / alpha ∈ {0,255} / 非空 / 留边 ≥1 px）。

### 5.3 复现命令

```powershell
# 绘制脚本（PIL 内联落临时脚本，输出 <outdir> 下 7 张 RGBA png；含逐张留边断言）
python "C:\Users\b1229\AppData\Local\Temp\opencode\it001_h2\s5\draw.py" "C:\Users\b1229\AppData\Local\Temp\opencode\it001_h2\s5"
# 复制到交付路径（文件名按契约映射）
Copy-Item ...\s5\player.png       client\Art\Sprites\player_idle_01.png       -Force
Copy-Item ...\s5\merchant.png     client\Art\Sprites\merchant_idle_01.png     -Force
Copy-Item ...\s5\enemy_a.png      client\Art\Sprites\enemy_a_hit_01.png       -Force
Copy-Item ...\s5\enemy_b.png      client\Art\Sprites\enemy_b_hit_01.png       -Force
Copy-Item ...\s5\enemy_c.png      client\Art\Sprites\enemy_c_hit_01.png       -Force
Copy-Item ...\s5\boss_c1.png      client\Art\Sprites\enemy_boss_c1_hit_01.png -Force
Copy-Item ...\s5\boss_c2.png      client\Art\Sprites\enemy_boss_c2_hit_01.png -Force
# 尺寸 / alpha 断言 -> chars_ok= 7
```

- 未改动任何 `.png.import`（文件名 / 路径不变）；未改设计文档、代码、`version.json`。
- 本轮无 seed（非出图管线产物）；`art/ART.md` §7 禁止项 #4 合规：造型为自创通用像素霓虹角色剪影，未引用《霓虹深渊》专有名称 / 造型 / 构图。
