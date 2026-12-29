# 像素霓虹美术规格（ART.md）

状态：已定稿
负责人：本人
适用范围：ProjectEmberLoop 全部 2D 素材（roguelike 玩法素材、角色、敌人、Boss、图标、武器、场景图块、界面素材）
关联设计：`docs/design/roguelike-assets.md`（素材清单契约）、`docs/design/roguelike-core.md`、`docs/design/enemy-hurt.md`
版本：2.0.0

## 1. 风格定位

- 风格：像素霓虹赛博（pixel neon cyberpunk）——原生像素小画布 + 深色底 + 高饱和度的霓虹色（品红 / 青 / 电光紫）+ 发光描边；俯视角 2D 射击。
- 参考气质：《霓虹深渊：无限》式「像素 + 霓虹赛博 + 弹幕光效」的视觉气质（深底高对比、发光弹幕、彩色霓虹场景）；只借鉴风格方法与配色方向，不复制其专有名称、角色 / Boss 造型、剪影、构图、素材与界面字体（见第 7 章）。
- 目标形态：2D 俯视角（top-down）俯视 8 向；像素画（pixel art），高饱和度的霓虹配色为特征。
- 双章主题：`chapter.1` 街区（`street`，霓虹街区）、`chapter.2` 地铁站（`subway`，霓虹地铁站）；场景图块与 Boss 按章主题出图。
- 写实恐怖风规格（1.0.0）已废弃，见第 8 章。

## 2. 视角与朝向

### 2.1 俯视角

- 角色 / 敌人 / Boss / 商人：统一俯视角（top-down，摄像机在正上方 90° 垂直向下）。画面可见头顶、肩线、躯干遮挡后缩短的腿部，脚尖方向表达朝向。
- 禁止正面平视立绘、3/4 斜俯视、等距（isometric）视角。
- 图标（技能 / buff）：正面图标，不受 8 向约束。
- 武器：侧面视图，枪口朝右、横向摆放。
- 界面素材（面板 / 卡片 / 横幅 / 条框 / 徽标）：正面平视，无透视。
- 场景图块：正上方 90° 俯视，图块内元素与地面平行，不做斜向透视。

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
- 角色、敌人、Boss、商人的方向命名与朝向口径一致。

## 3. 画布与像素网格（单位 px）

| 类别 | 画布尺寸 | 背景 | 说明 |
|---|---|---|---|
| 主角 / 商人 / 常规敌人单帧 | 64 × 64 | 透明（RGBA） | 原生像素画布；1 像素 = 1 画布像素 |
| Boss 敌人单帧（`enemy.boss_c1` / `enemy.boss_c2`） | 128 × 128 | 透明（RGBA） | 独立 Boss 类目；常规敌人画布的 2 × 2 倍面积（像素密度不变），便于表现体型与阶段特征 |
| 场景图块（地面 / 墙体 / 装饰） | 32 × 32 | 透明（RGBA） | 地面 / 墙体可无缝平铺；装饰可含透明留空 |
| 技能图标 / buff 图标 | 32 × 32 | 透明（RGBA） | 正面图标居中，四周至少留 2 px 安全边 |
| 武器贴图 | 64 × 32 | 透明（RGBA） | 侧面，枪口朝右 |
| 界面素材 | 16 × 16 至 160 × 128（边长为 8 的整数倍，逐项见 `docs/design/roguelike-assets.md` §9） | 透明（RGBA） | 正面；只出底板 / 边框 / 徽标，不含文字 |

- 网格基准：场景图块 32 × 32 为最小基准单元；常规角色 / 敌人 64 × 64（2 × 2 图块）、Boss 128 × 128（4 × 4 图块）、武器 64 × 32（2 × 1 图块）、图标 32 × 32（1 × 1 图块）；界面素材按 8 px 网格取整。
- 像素网格：交付画布即原生像素画布，1 像素 = 1 画布像素；不得在交付图内做抗锯齿、半透明柔边、非整数倍重采样。
- 色数：不强制固定色数（不做 16 色硬量化），按第 4 章霓虹色板方向取色；单张素材建议 8–24 色（含发光色阶）。
- 出图 → 交付：SDXL 在 512 × 512 / 768 × 768 白底出图 → 降采样到目标画布（最近邻 / 整数倍收缩，硬边处理）→ 白底去背 → 落盘目标画布（流程见第 6 章）。
- 显示放大：引擎按整数倍最近邻放大显示（纹理过滤设为 Nearest）；禁止线性过滤与非整数倍缩放导致糊边（程序侧绘制尺寸与过滤配置在下一轮调整）。
- 逻辑坐标：1 单位 = 1 px，地图 960 × 540（`shared/data/combat.json`）。

## 4. 霓虹色板与光照

### 4.1 霓虹色板

| 用途 | 色值 |
|---|---|
| 深底（场景底色 / 最暗阴影） | `#0b0b1a` |
| 暗部蓝紫 | `#1b1440` |
| 中间调紫 | `#3a1f6e` |
| 霓虹品红（主强调 1） | `#ff2e97` |
| 霓虹青（主强调 2） | `#00f0ff` |
| 电光紫（主强调 3） | `#9d4edd` |
| 霓虹黄（金币 / 高亮 / 警示） | `#ffe14d` |
| 霓虹绿（治疗 / 成功 / 门开启） | `#39ff88` |
| 霓虹红（危险 / 敌人 / 失败） | `#ff3b5c` |
| 冷白高光 | `#e8f6ff` |

- 配比：深底与暗部约 60–70%，霓虹主色约 20–30%，冷白高光与亮色强调 ≤ 10%；整体高对比、高饱和度。
- 语义色固定：玩家 / 友方 = 霓虹青；敌人 = 霓虹品红 / 霓虹红；Boss = 电光紫；治疗 / 成功 / 门开启 = 霓虹绿；金币 / 高亮 = 霓虹黄；失败 / 危险 = 霓虹红。同一语义跨素材不得换色。
- 章主题色：`street` 以品红 + 青为主；`subway` 以青 + 电光紫为主；两章共用同一色板，只调主色配比。

### 4.2 光照与发光

- 统一顶光 + 自发光（emissive）：主体外轮廓 1 px 发光描边（主强调色），发光用硬边色阶表达（亮色 1 px + 同色暗一档外晕 1 px），不用大面积柔和渐变。
- 每个主体只允许 1 个主发光色 + 1 个辅色；发光描边不得溢出画布边界（至少留 1 px 安全边）。
- 场景图块以深底 + 霓虹线条 / 灯带为主，墙体与装饰带自发光边缘；地面图块亮度低于角色与弹幕，保证可读性。
- 界面素材：深色底板 + 霓虹描边（品红 / 青），高亮态用霓虹黄；不用写实材质与摄影级光影。

## 5. 命名规则

- 全小写 ASCII，`snake_case`，仅允许 `[a-z0-9_]`；禁止空格、中文、大写字母。
- 文件名格式：`<类别>_<标识>[_<状态>][_<方向>][_<NN>].png`；帧号 `NN` 为两位数字，从 01 起。
- 各类资产名以 `docs/design/roguelike-assets.md` 为准：

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人 | `merchant_idle_01.png` | 固定名 | `client/Art/Sprites/` |
| 主角 | `player_idle_01.png` | 固定名 | `client/Art/Sprites/` |
| 武器 | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 敌人 | `enemy_<x>_hit_01.png` | `enemy_a_hit_01.png` | `client/Art/Sprites/` |
| Boss 敌人 | `enemy_boss_c<n>_hit_01.png` | `enemy_boss_c1_hit_01.png` | `client/Art/Sprites/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png` | `tile_street_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_hit_01` / `enemy_boss_c2_hit_01`。
- `<theme>` ∈ {`street`, `subway`}（`chapter.1` 街区、`chapter.2` 地铁站）；`<kind>` ∈ {`floor`, `wall`, `decor`}。
- `<page>` ∈ {`hud`, `choice`, `shop`, `end`}；`<element>` 见 `docs/design/roguelike-assets.md` §9。
- `.import` 配对：每个素材必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写或手改）；不得只放 png 不放 `.import`。

## 6. 出图规范（ComfyUI 管线）

- 管线：`art-pipeline/`（ComfyUI + SDXL）；说明见 `art-pipeline/README.md`；在 `art-pipeline/workflows/txt2img-sdxl-v2.json`（ControlNet 俯视姿势）基础上已按工作流命名规则升版为 `txt2img-sdxl-v3.json`（改提示词 / 参数必须升版本，旧文件保留）。
- **必须启用像素 LoRA**：`pixel-art-xl.safetensors`（`LoraLoader` 节点 10，`strength_model` / `strength_clip` 0.6–0.9，起点 0.9）；该 LoRA 许可证待确认，见 `docs/design/roguelike-assets.md` §13。
- 正向提示词模板（示意）：
  - 角色 / 敌人 / Boss：`pixel art sprite, neon cyberpunk, top-down view from directly above, single character, full body, centered, isolated on plain white background, dark outfit with glowing neon accents, magenta cyan electric purple rim light, glowing outline, limited palette, hard edges, no anti-aliasing, crisp pixels`
  - 场景图块：`pixel art seamless tileable texture, top-down floor tile, neon cyberpunk street, magenta cyan purple neon glow, dark base, crisp pixels, no text`
  - 界面素材：`pixel art ui panel, neon cyberpunk frame, isolated on plain white background, dark panel with glowing cyan magenta border, crisp pixels, no text, no letters`
- 负向提示词模板（示意）：
  - 角色 / 图标 / 武器：`photorealistic, realistic, 3d render, plastic, smooth gradient, soft shading, blurry, low quality, anti-aliasing, deformed, extra limbs, multiple characters, props, text, watermark, logo, signature, frame, border, scene, background, room, floor, tilemap`
  - 界面素材：`photorealistic, realistic, 3d render, plastic, smooth gradient, blurry, low quality, anti-aliasing, text, watermark, logo, signature, letters, numbers, scene, background, multiple panels`
  - 场景图块：`photorealistic, realistic, 3d render, plastic, blurry, low quality, anti-aliasing, text, watermark, logo, perspective, isometric, 3/4 view, multiple tiles`
  - 负向提示词禁止出现 `pixel art`、`pixelated`、`neon` 等与目标风格冲突的词。
- ControlNet 视角：沿用 `controlnet-union-sdxl-1.0.safetensors` + 俯视姿势图 `pose-topdown-768.png`（`openpose` 模式，strength 0.9）；多数 seed 未锁住俯视时可改用同一 union 模型的 `canny` 模式（先出剪影 / 线稿参考图）；每张交付前人工确认俯视 8 向口径。
- 出图与后处理：
  1. 出图：512 × 512 或 768 × 768（不用 1024），白底、单体 / 单图块；
  2. 像素化：降采样到目标画布（角色 / 敌人 64 × 64、Boss 128 × 128、图块 32 × 32、图标 32 × 32、武器 64 × 32），最近邻 / 整数倍收缩并做硬边处理（不做抗锯齿、不保留半透明柔边）；由 `art-pipeline/scripts/06-pixelize.py` 实现（已落地）；
  3. 去背：白底泛洪去背 `art-pipeline/scripts/04-remove-bg.py`，输出二值 alpha 的 RGBA png（`06-pixelize.py` 已内联同一算法，单脚本完成降采样 + 去背）；
  4. 图块：先出无缝平铺纹理，再裁 32 × 32 并做 2 × 2 拼接无缝检查；
  5. 多 seed 择优：每张至少对比 4 个 seed，记录 seed 与来源文件名（写入 `docs/evidence/art/` 或交接记录）。

## 7. 禁止项

| # | 禁止项 |
|---|---|
| 1 | 写实恐怖 / 摄影级质感、真实材质渐变、低饱和脏暗色调（旧写实口径已废弃） |
| 2 | 非像素风格：3D 渲染塑料感、低多边形、矢量插画、动漫 / 赛璐璐 |
| 3 | 正面平视立绘、3/4 斜俯视、等距视角（图标 / 武器 / 界面 / 图块按第 2 章口径） |
| 4 | 复制《霓虹深渊：无限》或其他作品的专有名称、角色 / Boss 造型、剪影、构图、素材与界面字体；照搬其宣传图构图 |
| 5 | 画面中出现文字、水印、logo、签名、数字（界面素材只出底板 / 边框 / 徽标，文字由引擎字体渲染） |
| 6 | 出图阶段非白底；终稿非透明底（RGBA）、含半透明柔边或抗锯齿 |
| 7 | 畸形肢体、多余手脚、漂浮武器、比例失衡、主体被画布裁切、发光溢出画布边界 |
| 8 | 非整数倍缩放、线性过滤糊边；图块不可平铺或含透视 |
| 9 | 大写 / 空格 / 中文 / 通配命名；只放 png 不放配对 `.import`；手改 `.import` |
| 10 | 色板语义错乱（玩家 / 敌人 / Boss / 治疗 / 金币 / 危险语义色混用）；单图发光色超过 1 主 + 1 辅 |

## 8. 废弃说明（旧写实规格）

- 写实恐怖风规格（1.0.0，2026-12-28 定稿）于 2026-12-29 废弃（IT-001 风格切换，用户拍板）；本文件 2.0.0 起为像素霓虹赛博规格，是唯一现行美术规格。
- `art/pixel/ART.md`（2026-12-28 废弃的 16 色像素规格）继续留作历史存档，不作为依据；其「俯视 8 向、角色 64 × 64、图块 32 × 32、1 px 描边、PPU 16」的像素网格思路可参考，但其 16 色板、描边色号与旧素材均已被本规格取代。
- 原 `client/Art/Sprites/` 21 张写实旧画布素材（技能 / buff 128 × 128、武器 256 × 128、角色 / 敌人 512 × 512）已于 2026-12-29 按 `docs/design/roguelike-assets.md` 新契约同名同路径重出为像素霓虹画布（另新增 24 张，共 45 张落盘）；代码引用路径不变。
- 既有写实出图记录（seed 3001 / 4403 / 4701 / 4901 / 5201 等）留档于 `docs/evidence/art/` 与 git 历史，不再作为新素材依据。

## 9. 素材清单与验收

- 素材名、路径、画布尺寸、视角、数量以 `docs/design/roguelike-assets.md` 为准（21 张重出 + Boss 2 张 + 场景图块 10 张 + 界面素材 12 张，共 45 张，均已于 2026-12-29 落盘）。
- 验收（AC-A1）：在仓库根执行 `docs/design/roguelike-assets.md` §12.1 的 AC-A1 命令，观察到 `art_exists= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`forbidden_old= 0`。
- 验收（AC-A3）：`client/Art/Sprites/**/*.png` 与 `.png.import` 成对，观察到 `missing_import= 0`；当前 `png_files= 45`。
- 待确认：pixel-art-xl 许可证待确认，见 `docs/design/roguelike-assets.md` §13。
- 状态同步记录：2026-12-29 IT-001 交付后同步现状文字（45 张已落盘、24 个新 `.png.import` 已由 Godot 导入生成、`05-screen` ~ `08-ui-build` 脚本与 `txt2img-sdxl-v3.json` 已落地）；规格、数值与验收命令语义未改。
