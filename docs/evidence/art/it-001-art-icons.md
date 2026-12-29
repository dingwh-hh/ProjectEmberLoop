# IT-001 技能 / buff 图标与武器贴图素材证据（任务 H3）

- 规格依据：`art/ART.md` 2.0.0（像素霓虹赛博；图标正面、武器侧面枪口朝右）、`docs/design/roguelike-assets.md` 0.4.0 §3 / §4 / §6。
- 交付目录：`client/Art/Sprites/`（16 张：技能图标 10、buff 图标 3、武器 3）。
- 生成环境：ComfyUI `http://127.0.0.1:8188`，工作流 `art-pipeline/workflows/txt2img-sdxl-v3.json`（SDXL base 1.0 + pixel-art-xl 0.9，dpmpp_2m + karras，24 steps，cfg 7.0）。
- 生成日期：2026-12-29。

## 1. 方法说明

1. 提示词节点：套 1（节点 6 正向 / 节点 7 负向）；节点 3 写 seed、节点 9 写文件名前缀。相对工作流默认值的参数改动：
   - 节点 24 ControlNet `strength` 0.9 → 0.0：`pose-topdown-768.png` 是俯视人体骨架，对正面图标 / 侧面武器不适用；实测 0.9 时出图为深色整场景（非白底，违反 `art/ART.md` §7 第 6 条），0.0 时为白底单体。
   - 武器类节点 5 空 latent 768×768 → 768×384（2:1，与 64×32 画布同比例，避免 768×768 直接降采样到 64×32 产生 2 倍横向拉伸）。
2. 图标正向提示词模板：`pixel art item icon, <主体>, dark purple outline, isolated on plain white background, centered, bold simple shape, solid fill, crisp pixels, no text, no letters, no face`；负向沿用 `art/ART.md` §6 角色 / 图标 / 武器模板并追加 `face, robot, head, helmet, character, person, mask`（未加时 16 张 1-seed 预检里 12 张图标被画成机器人头 / 面具）。
3. 武器正向提示词模板：`pixel art weapon sprite, neon cyberpunk, side view, horizontal, single weapon, isolated on plain white background, dark gun body with glowing neon cyan accents, glowing outline, high contrast, limited palette, hard edges, no anti-aliasing, crisp pixels, no text, no letters, <主体>`（主体均写 `pointing right, grip on the left, muzzle on the right`）；负向追加 `two guns, dual wield, pair, mirrored, duplicate`。4 seed 中 s3101 为单枪但枪口朝左，交付前水平翻转使其朝右。
4. 每张至少 4 seed 对比：首批 16 张 × 4 seed = 64 张（`h3F1-<asset>-s<seed>_00001_.png`）；3 张首批无合格稿（`skill_fire_rate_percent`、`skill_projectile_count`、`buff_max_hp`）各追加 2 组提示词 × 4 seed = 24 张（`h3R1-<asset>-V<1|2>-s<seed>_00001_.png`），这 3 张共对比 12 个 seed。全部出图位于 `art-pipeline/ComfyUI/output/`。
5. 图标后处理：`06-pixelize.py --size 32x32`（白底泛洪去背 + 最近邻降采样 + 二值 alpha）→ 去掉 < 3 px 孤立噪点。
6. 武器后处理（自写脚本 `.delegations/h3-tmp/finalize.py`，参数固定）：
   - 去投影：源图枪下有紫色软投影（约 RGB(135,113,143)），非白底去背无法去除 → 从画布边框 8 邻域泛洪，把「近白（min ≥ 200，或 min ≥ 170 且通道差 ≤ 30）」与「阴影色（min ≥ 60、90 ≤ max ≤ 190、通道差 ≤ 55）」连通区置白；
   - 裁切居中留边：按非白包围盒裁切、等比缩放到 ≤ 720×336 并居中贴回 768×384 白底（成品四周 ≥ 2 px 安全边，`art/ART.md` §4.2 至少 1 px）；
   - `06-pixelize.py --size 64x32` → 水平翻转（枪口朝右）→ 去掉 < 3 px 孤立噪点。
7. 筛图：`05-screen.py` 对首批 64 张（`screen_f1.json`）与追加批 24 张（`screen_r1.json`）逐张打分。默认 `--min-margin 1` 下 88 张全部 FAIL（`margin_below_min`：768 画布边缘残留非白像素）；改 `--min-margin 0` 后首批 `pass= 24/64`、追加批 `pass= 5/24`（另有 `nonwhite_above_max`、`saturation_below_min` 等，多为深底 / 满屏背景的废稿）。筛图分数只作参考，最终按语义可读性 + 白底干净 + 语义色人工择稿。

## 2. 各素材 seed 对比与选用

| 资产 | 画布 | 首批候选 seed | 追加批 seed | 选用 seed | 来源文件 | 选用理由 |
|---|---|---|---|---|---|---|
| `skill_damage_percent.png` | 32×32 | 3101–3104 | — | 3103 | `h3F1-skill_damage_percent-s3103_00001_.png` | 品红 + 黄爆炸星芒，白底干净（3101 浅灰底、3102 深底、3104 主体过小） |
| `skill_fire_rate_percent.png` | 32×32 | 3101–3104 | 3201–3204（V1/V2） | 3203 | `h3R1-skill_fire_rate_percent-V2-s3203_00001_.png` | 斜向黄色子弹 + 青色速度线，表达「加速射击」；首批 4 seed 为孤立小子弹 / 靶环，不可读 |
| `skill_pierce.png` | 32×32 | 3101–3104 | — | 3103 | `h3F1-skill_pierce-s3103_00001_.png` | 青色盾 + 贯穿箭，白底干净（3101 灰底白心、3102 深底） |
| `skill_projectile_count.png` | 32×32 | 3101–3104 | 3201–3204（V1/V2） | 3202 | `h3R1-skill_projectile_count-V2-s3202_00001_.png` | 三枚并列黄色子弹，直接表达「多发」；首批 4 seed 为扇形 / 放射状装饰，不可读 |
| `skill_max_hp.png` | 32×32 | 3101–3104 | — | 3104 | `h3F1-skill_max_hp-s3104_00001_.png` | 实心霓虹绿心 + 紫描边（3101 白心描边、3102 满屏绿条、3103 过小） |
| `skill_armor.png` | 32×32 | 3101–3104 | — | 3104 | `h3F1-skill_armor-s3104_00001_.png` | 青色盾 + 紫色中心，白底干净（3101 灰底白心、3102 白框） |
| `skill_life_on_kill.png` | 32×32 | 3101–3104 | — | 3104 | `h3F1-skill_life_on_kill-s3104_00001_.png` | 霓虹绿心 + 红色血滴（3101 灰底、3102 绿条背景、3103 过小） |
| `skill_move_speed_percent.png` | 32×32 | 3101–3104 | — | 3103 | `h3F1-skill_move_speed_percent-s3103_00001_.png` | 青色带翼靴 + 速度感，白底干净（3102 白框、3104 灰底紫靴） |
| `skill_xp_gain_percent.png` | 32×32 | 3101–3104 | — | 3104 | `h3F1-skill_xp_gain_percent-s3104_00001_.png` | 青色五角星 + 紫色中心（3101 白心描边、3102 白框、3103 过小） |
| `skill_gold_gain_percent.png` | 32×32 | 3101–3104 | — | 3101 | `h3F1-skill_gold_gain_percent-s3101_00001_.png` | 霓虹黄金币，白底干净（3102 白框、3104 带边框、3103 过小） |
| `buff_max_hp.png` | 32×32 | 3101–3104 | 3201–3204（V1/V2） | 3204 | `h3R1-buff_max_hp-V1-s3204_00001_.png` | 霓虹绿心 + 顶部黄色向上箭头，与 skill_max_hp 区分；首批 4 seed 均无箭头 |
| `buff_armor.png` | 32×32 | 3101–3104 | — | 3104 | `h3F1-buff_armor-s3104_00001_.png` | 青色盾 + 黄色向上箭头（3101 白心、3102 白框、3103 盾面偏黄） |
| `buff_move_speed_percent.png` | 32×32 | 3101–3104 | — | 3101 | `h3F1-buff_move_speed_percent-s3101_00001_.png` | 青色靴 + 黄色向上箭头（3102 白框、3104 灰底） |
| `weapon_pistol.png` | 64×32 | 3101–3104 | — | 3101 | `h3F1-weapon_pistol-s3101_00001_.png` | 单枪、青色消音器 + 深色枪身，白底干净（3102 白块 + 黄红配色、3103 过小、3104 白色镂空）；源图枪口朝左，已水平翻转 |
| `weapon_smg.png` | 64×32 | 3101–3104 | — | 3101 | `h3F1-weapon_smg-s3101_00001_.png` | 单枪、长枪管 + 青色枪口闪光（3102 双枪、3103 过小、3104 白色镂空）；源图枪口朝左，已水平翻转 |
| `weapon_shotgun.png` | 64×32 | 3101–3104 | — | 3101 | `h3F1-weapon_shotgun-s3101_00001_.png` | 单枪、宽枪管霰弹枪（3102 双枪、3103 过小、3104 白色镂空）；源图枪口朝左，已水平翻转 |

- 共出图 88 张（首批 64 + 追加 24）；另有 pilot 校准 32 张不计入对比（ControlNet 0.9 / 0.0 对照 2 张、提示词 pilot 6 张、提示词变体试验 8 张、16 张 1-seed 预检 16 张）。
- 语义色核对：伤害 = 品红 + 黄；射速 = 黄 + 青；穿透 = 青 + 紫；多发 = 黄；生命 = 绿；护甲 = 青；吸血 = 绿 + 红；移速 = 青；经验 = 青 + 紫；金币 = 黄；buff 图标统一带黄色向上箭头与技能图标区分；武器 = 玩家方青色。每张 1 主 + 1 辅。

## 3. 处理命令

```powershell
# 出图（首批 64 张；gen.py 内部 POST /prompt 并轮询 /history）
python .delegations/h3-tmp/gen.py --jobs .delegations/h3-tmp/final_jobs.json --results .delegations/h3-tmp/final_results.json
# 追加批 24 张（3 张废稿重出）
python .delegations/h3-tmp/gen.py --jobs .delegations/h3-tmp/regen1_jobs.json --results .delegations/h3-tmp/regen1_results.json
# 筛图
python art-pipeline/scripts/05-screen.py .delegations/h3-tmp/f1_raw --out-report .delegations/h3-tmp/screen_f1.json --out-list .delegations/h3-tmp/screen_f1.txt
python art-pipeline/scripts/05-screen.py .delegations/h3-tmp/r1_raw --out-report .delegations/h3-tmp/screen_r1.json --out-list .delegations/h3-tmp/screen_r1.txt
# 终稿（去投影 → 裁切居中 → 06-pixelize → 翻转 → 去噪 → 断言 → 写 client/Art/Sprites/<asset>.png）
python .delegations/h3-tmp/finalize.py
```

- 图标等效单张命令：`python art-pipeline/scripts/06-pixelize.py --src art-pipeline/ComfyUI/output/<来源文件> --out client/Art/Sprites/<asset>.png --size 32x32`（再经 `finalize.py` 去 < 3 px 噪点）。
- 武器：`finalize.py` 内部对来源文件依次做去投影、裁切居中（768×384 白底）、`06-pixelize.py --size 64x32`、水平翻转、去噪。

## 4. 自检结果

### 4.1 筛图（05-screen.py）

- 首批（默认阈值）：`candidates= 64 pass= 0`；`--min-margin 0`：`candidates= 64 pass= 24`。
- 追加批（默认阈值）：`candidates= 24 pass= 0`；`--min-margin 0`：`candidates= 24 pass= 5`。

| 选用来源文件 | score（768 原图） | 默认阈值失败原因 |
|---|---|---|
| `h3F1-skill_damage_percent-s3103_00001_.png` | 0.8620 | margin_below_min,center_offset_above_max |
| `h3R1-skill_fire_rate_percent-V2-s3203_00001_.png` | 0.9005 | margin_below_min,center_offset_above_max |
| `h3F1-skill_pierce-s3103_00001_.png` | 0.8934 | margin_below_min |
| `h3R1-skill_projectile_count-V2-s3202_00001_.png` | 0.8762 | margin_below_min,center_offset_above_max |
| `h3F1-skill_max_hp-s3104_00001_.png` | 0.7552 | margin_below_min,center_offset_above_max |
| `h3F1-skill_armor-s3104_00001_.png` | 0.9018 | margin_below_min,center_offset_above_max |
| `h3F1-skill_life_on_kill-s3104_00001_.png` | 0.8008 | margin_below_min |
| `h3F1-skill_move_speed_percent-s3103_00001_.png` | 0.7945 | margin_below_min,center_offset_above_max |
| `h3F1-skill_xp_gain_percent-s3104_00001_.png` | 0.8961 | margin_below_min |
| `h3F1-skill_gold_gain_percent-s3101_00001_.png` | 0.9129 | margin_below_min,center_offset_above_max |
| `h3R1-buff_max_hp-V1-s3204_00001_.png` | 0.8647 | margin_below_min,center_offset_above_max |
| `h3F1-buff_armor-s3104_00001_.png` | 0.8832 | margin_below_min,center_offset_above_max |
| `h3F1-buff_move_speed_percent-s3101_00001_.png` | 0.8480 | margin_below_min,center_offset_above_max |
| `h3F1-weapon_pistol-s3101_00001_.png` | 0.7838 | margin_below_min |
| `h3F1-weapon_smg-s3101_00001_.png` | 0.7454 | margin_below_min |
| `h3F1-weapon_shotgun-s3101_00001_.png` | 0.7380 | margin_below_min |

### 4.2 交付断言（在仓库根执行，`icons_ok= 16`，exit 0）

```
skill_damage_percent.png   size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=387  margins=(4, 5, 4, 5)     OK=True
skill_fire_rate_percent.png size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=146  margins=(7, 6, 7, 6)     OK=True
skill_pierce.png           size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=317  margins=(6, 6, 6, 4)     OK=True
skill_projectile_count.png size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=239  margins=(9, 6, 9, 6)     OK=True
skill_max_hp.png           size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=312  margins=(5, 7, 5, 6)     OK=True
skill_armor.png            size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=384  margins=(6, 3, 6, 4)     OK=True
skill_life_on_kill.png     size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=238  margins=(7, 8, 7, 7)     OK=True
skill_move_speed_percent.png size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=273  margins=(6, 5, 6, 6)     OK=True
skill_xp_gain_percent.png  size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=200  margins=(6, 5, 6, 7)     OK=True
skill_gold_gain_percent.png size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=368  margins=(6, 5, 5, 5)     OK=True
buff_max_hp.png            size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=244  margins=(8, 5, 7, 4)     OK=True
buff_armor.png             size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=360  margins=(7, 3, 7, 4)     OK=True
buff_move_speed_percent.png size=(32, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=226  margins=(8, 4, 5, 7)     OK=True
weapon_pistol.png          size=(64, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=615  margins=(2, 2, 2, 2)     OK=True
weapon_smg.png             size=(64, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=622  margins=(2, 3, 2, 3)     OK=True
weapon_shotgun.png         size=(64, 32) mode=RGBA alpha_uniq=[0, 255] opaque_px=703  margins=(2, 4, 2, 4)     OK=True
icons_ok= 16
```

- 断言项：文件存在、画布尺寸精确（13 张 32×32 + 3 张 64×32）、`mode == RGBA`、alpha 仅 `{0,255}`、存在 alpha=255 像素、不透明包围盒四边留边 ≥ 2 px（图标要求 ≥ 2 px，实际 3–9 px；武器 ≥ 2 px）。
- 16 张均覆盖原同名同路径 png，同目录 `.png.import` 沿用既有文件（契约要求由引擎导入生成，禁止手写 / 手改）。
- 备注：`art/ART.md` §3 建议单张 8–24 色；按管线 06-pixelize 最近邻逐像素采样，32×32 图标实际色数 146–356、64×32 武器 546–678（同管线其他类别一致），未做调色板量化。
