# 写实风美术规格（ART.md）

状态：已定稿
负责人：本人
适用范围：ProjectEmberLoop 全部 2D 素材（roguelike 玩法素材、角色、敌人、图标、武器等）
关联设计：`docs/design/roguelike-assets.md`（素材清单契约）、`docs/design/roguelike-core.md`、`docs/design/enemy-hurt.md`
版本：1.0.0

## 1. 风格定位

- 风格：生化危机式写实恐怖（Resident Evil-like realistic survival horror）——写实人体比例与材质、低饱和暗调、强明暗对比、压抑氛围。
- 参考气质：生化危机 2/3 重制版的氛围、材质与色调；只参考气质与质感，不复制具体角色、商标或构图。
- 目标形态：2D 俯视角（top-down）俯视 8 向素材；写实摄影级（photorealistic / realistic）质感，**不使用**像素风、卡通风、3D 塑料感。
- 旧像素风规格已废弃，见第 8 章。

## 2. 视角与朝向

### 2.1 俯视角

- 角色 / 敌人 / 商人：统一俯视角（top-down，摄像机在正上方 90° 垂直向下）。画面可见头顶、肩线、躯干遮挡后缩短的腿部，脚尖方向表达朝向。
- 禁止正面平视立绘、3/4 斜俯视、等距（isometric）视角。
- 图标（技能 / buff）：正面图标，不受 8 向约束。
- 武器：侧面视图，枪口朝右、横向摆放。

### 2.2 俯视 8 向命名

| 方向 | 文件方向后缀 | 朝向说明 |
|---|---|---|
| N | `_n` | 画面正上方（北） |
| NE | `_ne` | 右上方 |
| E | `_e` | 正右方（东） |
| SE | `_se` | 右下方 |
| S | `_s` | 正下方（南，默认朝向） |
| SW | `_sw` | 左下方 |
| W | `_w` | 正左方（西） |
| NW | `_nw` | 左上方 |

- 8 向按顺时针每 45° 一档，上北下南（N = 画面正上方）。
- 多向角色帧文件命名：`<asset>_<dir>_<NN>.png`（`<dir>` 为小写方向后缀，`<NN>` 两位帧号，从 01 起）；单位置 / 单帧资产直接使用素材清单契约名（默认朝 S），不带方向后缀。
- 角色、敌人、商人的方向命名与朝向口径一致。

## 3. 画布尺寸与背景（单位 px）

| 类别 | 画布尺寸 | 背景 | 说明 |
|---|---|---|---|
| 角色单帧（敌人 / 主角 / 商人） | 512 × 512 | 透明（RGBA） | 出图阶段可用 512–768 画布 + 白底，最终按 512×512 裁切去背；首批出图例外见 §9 |
| 技能图标 / buff 图标 | 128 × 128 | 透明（RGBA） | 正面图标居中，四周至少留 8 px 安全边 |
| 武器贴图 | 256 × 128 | 透明（RGBA） | 侧面，枪口朝右 |

- 出图源图不采用 1024 画布（实测模型倾向填满画面、退出场景图）。
- 写实风不锁像素网格、不限制色数；素材按本表尺寸交付，占位图被替换时文件名、路径、画布尺寸不变。
- 逻辑坐标：1 单位 = 1 px，地图 960 × 540（`shared/data/combat.json`）；素材由 Godot 按显示尺寸缩放。

## 4. 色调与光照

### 4.1 色调

- 主基调：低饱和冷暗色 + 暖色点光源（冷环境、暖灯光的对比），压抑、脏旧、克制。
- 取色参考（不强制色数，仅限定方向）：

| 用途 | 色值 |
|---|---|
| 深阴影 | `#14161a` |
| 冷灰暗部 | `#2b3138` |
| 青灰中间调 | `#3f4a4f` |
| 病态绿灰 | `#566b52` |
| 旧污白 | `#c8c3b4` |
| 锈棕 | `#6b4a2f` |
| 暖钨丝橙（光源高光） | `#d9a05b` |
| 血红（暗部强调） | `#8c1c13` |
| 警示红（小面积强调） | `#b5342b` |

- 配比：低饱和暗部 / 中间调约占画面 90%，暖光与血红等强调色 ≤ 10% 面积；整体中位明度偏低。
- 高光集中在小面积（金属边缘、湿润血渍、眼部反光）；禁止大面积高饱和色。

### 4.2 光照

- 统一顶光主光 + 冷环境补光；柔和写实阴影，不描边（旧像素风的 1 px 描边作废）。
- 允许连续渐变与真实材质纹理（布料、皮革、锈蚀金属、混凝土、血渍），不做 16 色量化。

## 5. 命名规则

- 全小写 ASCII，`snake_case`，仅允许 `[a-z0-9_]`；禁止空格、中文、大写字母。
- 文件名格式：`<类别>_<标识>[_<状态>][_<方向>][_<NN>].png`；帧号 `NN` 为两位数字，从 01 起。
- 各类资产名以 `docs/design/roguelike-assets.md` 为准：

| 类别 | 命名格式 | 示例 |
|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` |
| 商人 | `merchant_idle_01.png` | 固定名 |
| 武器 | `weapon_<id>.png` | `weapon_pistol.png` |
| 敌人 | `enemy_<x>_<state>_<NN>.png` | `enemy_a_hit_01.png` |

- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）。
- `.import` 配对：每个素材必须有同目录的 `<文件名>.png.import`（由 Godot 导入生成，禁止手写或手改）；不得只放 png 不放 `.import`。

## 6. 出图规范（ComfyUI 管线）

- 管线：`art-pipeline/`（ComfyUI + SDXL）；说明见 `art-pipeline/README.md`；工作流基于 `art-pipeline/workflows/txt2img-sdxl-v2.json`。
- **写实风出图必须去掉像素 LoRA**：绕过 / 移除 `LoraLoader` 节点（`pixel-art-xl.safetensors`，节点 10），改用 SDXL 基础模型直连；正向 / 负向提示词不得出现 `pixel art`、`pixelated`、`16 color`、`8-bit` 等像素词。
- 正向提示词模板（示意）：
  - `photorealistic, realistic, survival horror, top-down view from directly above, single character, full body, centered, isolated on plain white background, detailed fabric / leather / rust textures, desaturated cold palette, warm tungsten rim light, cinematic lighting, high detail`
- 负向提示词模板（示意）：
  - `pixel art, pixelated, 8-bit, cartoon, anime, comic, illustration, cel shading, chibi, 3d render, plastic, oversaturated, neon, scene, background, landscape, room, floor, tilemap, frame, border, multiple characters, props, text, watermark, ui, blurry, low quality, deformed, extra limbs`
- 出图：画布 512–768、白底、单角色；去背用 `art-pipeline/scripts/04-remove-bg.py`（写实素材按需加 `--shadow`，使用前人工检查边缘）。
- 多 seed 对比后择优落盘；落盘时记录 seed 与来源文件名。

## 7. 禁止项

| # | 禁止项 |
|---|---|
| 1 | 像素风 / 像素块 / 低分辨率锯齿、像素 LoRA、像素风提示词 |
| 2 | 卡通、Q 版、动漫、漫画、插画、赛璐璐（cel shading） |
| 3 | 正面平视立绘、3/4 斜俯视、等距视角 |
| 4 | 高饱和霓虹 / 糖果色 / 荧光色；大面积血红或暖色 |
| 5 | 3D 渲染塑料感、过度磨皮、低多边形 |
| 6 | 画面中出现文字、水印、logo、边框、UI、血条 |
| 7 | 场景 / 地板 / 房间 / 多角色 / 多道具 / 储物箱 |
| 8 | 出图阶段非白底、终稿非透明底（RGBA） |
| 9 | 畸形肢体、多余手脚、漂浮武器、比例失衡 |
| 10 | 大写 / 空格 / 中文 / 通配命名；只放 png 不放配对 `.import`；手改 `.import` |

## 8. 废弃说明（旧像素规格）

- `art/pixel/ART.md`（16 色像素风、角色 64×64、图块 32×32、1 px 描边、PPU 16）已于 2026-12-28 废弃，像素风不再使用；该文件仅留作历史存档，不作为新素材依据。
- 既有 `client/Art/Sprites/enemy_a_hit_01.png`、`enemy_b_hit_01.png` 已于 2026-12-28（T-GAME-ART-2）按本文写实规格重制为 ComfyUI 写实出图（512×512 RGBA 透明底，seed 4403 / 4701），旧 64×64 像素图已被覆盖；同批新增 `enemy_c_hit_01.png`（seed 4901）。

## 9. 素材清单与验收

- 素材名、路径、画布尺寸、视角、数量以 `docs/design/roguelike-assets.md` 为准。
- 验收（AC-A1）：`art/ART.md` 存在且含写实（realistic）与俯视（top-down）口径。
- 验收（AC-A3）：`client/Art/Sprites/*.png` 与 `.import` 成对（`missing_import= 0`）。
- 首批实现例外：`merchant_idle_01.png` 为 ComfyUI 写实风出图（seed 3001，ControlNet 俯视姿势，无像素 LoRA）按 512×512 缩放的版本，保留出图底色作为临时素材；替换成品时按透明底交付、同名同尺寸。
- 敌人受击帧（`enemy_a_hit_01.png` / `enemy_b_hit_01.png` / `enemy_c_hit_01.png`）：ComfyUI 写实风出图（seed 4403 / 4701 / 4901，ControlNet 俯视姿势，无像素 LoRA），512×512 RGBA 透明底，素材清单见 `docs/design/roguelike-assets.md` §7。
- 待确认：无。
