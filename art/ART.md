# 像素霓虹美术规格（ART.md）

状态：已定稿
负责人：本人
适用范围：ProjectEmberLoop 全部 2D 素材（roguelike 玩法素材、角色、敌人、Boss、图标、武器、场景图块、界面素材）
关联设计：`docs/design/roguelike-assets.md`（素材清单契约）、`docs/design/roguelike-core.md`、`docs/design/enemy-hurt.md`
版本：4.0.0

## 1. 风格定位

- 风格：像素霓虹赛博（pixel neon cyberpunk）——原生像素小画布 + 深色底 + 高饱和度的霓虹色（品红 / 青 / 电光紫）+ 发光描边；俯视角 2D 射击。
- 参考气质：《霓虹深渊：无限》式「像素 + 霓虹赛博 + 弹幕光效」的视觉气质（深底高对比、发光弹幕、彩色霓虹场景）；只借鉴风格方法与配色方向，不复制其专有名称、角色 / Boss 造型、剪影、构图、素材与界面字体（见第 7 章）。
- 俯视感参考：《以撒的结合》的俯视表现方法（正上方俯视取景、脚底阴影、Q 版头身比、朝向清晰、墙 / 地面亮度层次）；只借鉴方法，视角保持正上方 90° 垂直俯视（不采用其角色 3/4 斜俯视画法），不复制其角色 / 敌人造型、剪影、配色与素材（§2.3、§7 #4）。
- 目标形态：2D 俯视角（top-down）俯视 8 向；像素画（pixel art），高饱和度的霓虹配色为特征。
- 双章主题：`chapter.1` 街区（`street`，霓虹街区）、`chapter.2` 地铁站（`subway`，霓虹地铁站）；场景图块、章节主题门与 Boss 按章主题出图。
- 界面主题（3.5.0）：方案 1「冷青 · 克制工艺风（Cold Cyan Craft）」——UI 专用 10 色色板（§4.1.1）+ 1 px 硬边 + 四级明度，无渐变 / 柔光 / 半透明（整页遮罩除外）；形态语言见 §3.1，字体口径见 §3.2。
- 写实恐怖风规格（1.0.0）已废弃，见第 8 章。

## 2. 视角与朝向

### 2.1 俯视角

- 角色 / 敌人 / Boss / 商人：统一俯视角（top-down，摄像机在正上方 90° 垂直向下）。画面可见头顶、肩线、躯干遮挡后缩短的腿部，脚尖方向表达朝向。
- 禁止正面平视立绘、3/4 斜俯视、等距（isometric）视角。
- 图标（技能 / buff）：正面图标，不受 8 向约束。
- 武器大图（`weapon_<id>.png`）：侧面视图，枪口朝右、横向摆放；手部武器小图（`weapon_<id>_hand.png`）：侧面视图，枪口朝右，运行时绕握把块中心旋转（§2.5）。
- 界面素材（面板 / 卡片 / 横幅 / 条框 / 徽标）：正面平视，无透视。
- 场景图块：正上方 90° 俯视，图块内元素与地面平行，不做斜向透视。
- 章节主题门：正上方 90° 俯视，门框 + 门板嵌在房间出口位置（§2.6）。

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
- 多向角色帧文件命名：`<asset>_<dir>_<NN>.png`（`<dir>` 为小写方向后缀，`<NN>` 两位帧号，从 01 起）；动画帧完整命名模板见 §2.4；单位置 / 单帧资产（商人 idle 帧、图标、图块等）直接使用素材清单契约名（默认朝 S），不带方向后缀。
- 角色、敌人、Boss、商人的方向命名与朝向口径一致。

### 2.3 俯视感增强与角色帧构图

- 参考《以撒的结合》的俯视表现方法：正上方俯视取景 + 脚底阴影 + Q 版头身比 + 朝向清晰 + 墙 / 地面亮度层次；只借鉴方法，视角保持正上方 90° 垂直向下（不采用 3/4 斜俯视），像素霓虹风格与色板（§4）不变。
- 角色 / 敌人 / Boss 每帧构图规则（全部 8 向 × 全部状态帧适用，写死）：

| 构图项 | 64 × 64（主角 / 常规敌人） | 128 × 128（Boss） |
|---|---|---|
| 脚底中心枢轴（pivot） | `(32, 52)` | `(64, 104)` |
| 脚底阴影椭圆 | 中心 = 枢轴；范围 `(20,48)-(43,54)`（闭区间 x ∈ [20, 43]、y ∈ [48, 54]） | 中心 = 枢轴；范围 `(40,96)-(87,110)`（闭区间 x ∈ [40, 87]、y ∈ [96, 110]） |
| 阴影样式 | 外圈 `#161d2b`、内芯 `#10151d`（与新场景阴影同源，3.4.0 调整；替换原 `#1b1440` / `#0b0b1a`）；二值 alpha，禁止半透明 / 柔边 / 渐变 | 同左 |
| 主体垂直范围 | y ∈ [8, 52)（高 44 px） | y ∈ [16, 104)（高 88 px） |
| 头身比（Q 版 2 头身） | 头 y ∈ [8, 30)（高 22 px、宽 22–26 px）；躯干 + 腿脚 y ∈ [30, 52)（高 22 px） | 头 y ∈ [16, 60)（高 44 px、宽 44–52 px）；躯干 + 腿脚 y ∈ [60, 104)（高 44 px） |
| 可见部位 | 90° 俯视：可见头顶（椭圆 / 圆形发顶 / 帽顶）与肩线（躯干上缘）；脚部仅露脚底前端 2–4 px 鞋尖；不画正面平视五官 | 同左（按 2 倍尺度） |
| 朝向表达 | 8 向每向独立帧：朝向侧头部 / 肩部 / 持械侧前伸 1–2 px；背面（N）只画后脑与背部、不画面部；禁止镜像 / 旋转复用其他方向帧 | 同左 |
| 轮廓发光 | 主体外轮廓 1 px 主强调色 + 1 px 同色暗一档外晕（§4.2），总外扩 ≤ 2 px；阴影椭圆不加发光描边、不被发光覆盖；四边至少留 1 px 安全边 | 同左 |

- 亮度层次（由暗到亮，全场景统一）：地面图块（最暗，`#0b0b1a` / `#1b1440` 为主）< 墙体图块（次暗，`#1b1440` / `#3a1f6e` 为主 + 霓虹灯带）< 角色 / 敌人 / 商人 < 弹幕 / 门框高亮 / 受击白闪；装饰图块亮度不高于墙体，不得抢主体可读性（数值口径与验收目标表见 §4.3）。
- 帧间一致性：同一对象全部方向 / 状态帧共用同一脚底中心枢轴与同一调色板；帧间枢轴不得漂移；idle / walk 仅做 1–2 px 起伏与摆臂，不得整体位移。
- 对应禁止项：§7 #11–#13。
- 状态（3.4.0，已落盘，场景第 2 轮，2026-12-30）：脚底阴影已改外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`；408 帧已重出（文件名 / 目录不变；实测 `anim_total= 408`、`anim_missing= 0`，证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）。
- 状态（4.0.0，IT-009，2026-12-31）：商人 idle 4 帧脚底阴影改与主角 / 常规敌人同口径——外圈 `#161d2b` / 内芯 `#10151d` 与范围 `(20,48)-(43,54)`（原 `(18,48,45,55)` / 原色 `#1b1440` / `#0b0b1a`）；408 帧动画帧与商人 4 帧按 AI 定稿重调后重出（脚底阴影 / 枢轴 / `_mods` / `compose` / `_hand_offset` 不变）；证据 `docs/evidence/art/IT-009-b3.md`。

### 2.4 8 向动画帧规格

- 状态：`idle`（待机）/ `walk`（行走）/ `hit`（受击）。
- 对象、帧数与目录（写死）：

| 对象 | 状态 | 每方向帧数 | 帧号 | 画布 | 单对象 8 向合计 | 落盘目录 |
|---|---|---|---|---|---|---|
| 主角 `player` | idle | 2 | 01–02 | 64 × 64 | 16 | `client/Art/Sprites/Player/` |
| 主角 `player` | walk | 4 | 01–04 | 64 × 64 | 32 | 同上 |
| 主角小计 | — | 6 帧/向 | — | — | **48** | — |
| 常规敌人 `enemy_<x>`（`<x>` ∈ {a, b, c}） | idle | 2 | 01–02 | 64 × 64 | 16 / 种 | `client/Art/Sprites/Enemies/` |
| 常规敌人 | walk | 4 | 01–04 | 64 × 64 | 32 / 种 | 同上 |
| 常规敌人 | hit | 3 | 01–03 | 64 × 64 | 24 / 种 | 同上 |
| 常规敌人小计 | — | 9 帧/向 | — | — | **72 / 种 × 3 = 216** | — |
| Boss `enemy_boss_c<n>`（`<n>` ∈ {1, 2}） | idle | 2 | 01–02 | 128 × 128 | 16 / 只 | `client/Art/Sprites/Boss/` |
| Boss | walk | 4 | 01–04 | 128 × 128 | 32 / 只 | 同上 |
| Boss | hit | 3 | 01–03 | 128 × 128 | 24 / 只 | 同上 |
| Boss 小计 | — | 9 帧/向 | — | — | **72 / 只 × 2 = 144** | — |
| 动画帧合计 | — | — | — | — | **408** | — |

- 主角不做 `hit` 帧（本轮不新增玩家受击帧）；Boss 与常规敌人同规则（idle + walk + hit，各 2 / 4 / 3 帧）。
- 命名模板（按 §2.2 `_<dir>_<NN>`，`<dir>` ∈ {n, ne, e, se, s, sw, w, nw}，`<NN>` 两位从 01 起）：
  - 主角：`player_idle_<dir>_<NN>.png`、`player_walk_<dir>_<NN>.png`
  - 常规敌人：`enemy_<x>_idle_<dir>_<NN>.png`、`enemy_<x>_walk_<dir>_<NN>.png`、`enemy_<x>_hit_<dir>_<NN>.png`
  - Boss：`enemy_boss_c<n>_idle_<dir>_<NN>.png`、`enemy_boss_c<n>_walk_<dir>_<NN>.png`、`enemy_boss_c<n>_hit_<dir>_<NN>.png`
  - 示例：`player_idle_s_01.png`、`player_walk_ne_03.png`、`enemy_b_walk_sw_04.png`、`enemy_a_hit_n_02.png`、`enemy_boss_c1_idle_e_01.png`、`enemy_boss_c2_hit_se_03.png`
- 帧节奏（表现层用，写死）：

| 状态 | 帧数 | 单帧时长 | 循环 / 总时长 | 帧序与动作 |
|---|---|---|---|---|
| idle | 2 | 400 ms | 800 ms 循环 | 01 基础姿态 → 02 呼吸（头 / 肩 1 px 起伏），01→02→01 |
| walk | 4 | 100 ms | 400 ms 循环 | 01 迈左脚 → 02 过中 → 03 迈右脚 → 04 过中，01→02→03→04 |
| hit | 3 | 40 ms | 120 ms 单次 | 01 后仰最大 → 02 回弹 → 03 回正；受击触发播放一次，不循环；再次受击从 01 重播 |

- `hit` 帧时长（120 ms）与 `hitFlashMs`（100–150 ms）同量级；白闪叠层与受击帧的叠加口径（含 `hitFlashMs=0` 行为）以 `docs/design/enemy-hurt.md` 为准，本文只定帧数、帧节奏与命名。
- 旧固定名处置（IT-008，2026-12-31，写死）：6 张旧固定名兼容别名**已删除**（含各自 `.png.import`）——`player_idle_01.png`、`enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`、`enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`；`client/main.gd` 回退常量与回退分支同步移除（帧缺失时走纯色圆形占位）；不再存在「保留为兼容别名 / 文件缺失回退旧名」口径。
- 保留项：`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（非兼容别名，§2.4.1）。
- 商人：不参与 8 向动画；3.2.0 起为 4 帧 idle 动画（`merchant_idle_01..04.png`，64 × 64，朝 S，§2.4.1），`merchant_idle_01.png` 为第 1 帧。
- 色数：动画帧（新出）与商人 idle 帧每帧 8–24 色（不含透明像素，含发光色阶；同一对象共用固定调色板）。
- 8 向要求：每方向独立帧（禁止镜像 / 旋转 / 缩放复用）；同一对象同一状态的 8 向帧共用同一脚底中心枢轴、同一头身比与调色板；`<dir>` 为面朝方向（S = 面朝画面下方），帧内朝向须与 `<dir>` 一致；8 向朝向核对口径见 §9。

### 2.4.1 商人 idle 动画

- 状态：已落盘（S4 返工，2026-12-29）：商人由单帧改为 4 帧 idle 循环动画；程序化 PIL 绘制，脚本 `art/scripts/draw_merchant.py`（§6.2）；实测 `merchant_frames= 4`（4 帧 64 × 64 齐全、配 `.import`，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）。
- 出图路线（4.0.0，IT-009）：路线③——AI 定稿（`docs/evidence/art/IT-009-dinggao/merchant_front.png` / `merchant_back.png`）仅作造型 / 配色 / 轮廓参考，几何仍由 `art/scripts/draw_merchant.py` 按定稿重调后生成；`compose` 与脚底阴影框（4.0.0 起 `(20,48)-(43,54)`、外圈 `#161d2b` / 内芯 `#10151d`）不变；证据 `docs/evidence/art/IT-009-b3.md`。
- 帧与文件：`merchant_idle_01.png`、`merchant_idle_02.png`、`merchant_idle_03.png`、`merchant_idle_04.png`（`merchant_idle_<NN>.png`，`<NN>` ∈ {01–04}）；`merchant_idle_01.png` 为商人 idle 动画第 1 帧（同文件，不改名、不删除）；4 张全部落盘 `client/Art/Sprites/`（新增 3 张：`merchant_idle_02/03/04.png`）。
- 画布：64 × 64，透明 RGBA，二值 alpha，四周 ≥ 1 px 安全边；8–24 色（不含透明像素，含发光色阶）。
- 视角与朝向：正上方 90° 俯视，默认朝 S（面朝画面下方）；不参与 8 向。
- 枢轴：脚底中心 `(32, 52)`（与主角 / 常规敌人一致，§2.3）；4 帧共用同一枢轴与同一调色板，帧间枢轴不得漂移。
- 帧节奏（表现层用，写死）：4 帧 × 300 ms = 1.2 s 循环，帧序 01 → 02 → 03 → 04 → 01；表现层按 `ElapsedMs` 循环播放；缺帧走纯色圆形占位（IT-008 起移除回退分支）。
- 动作幅度：仅 1–2 px 起伏 / 轻微摆动（待机呼吸感），不得整体位移；每帧主体不得被画布裁切、发光不得溢出画布边界。

### 2.5 手部武器小图

- 状态：已实现（S4，2026-12-29）：`client/main.gd` 按本节口径实现手部武器绘制（旋转原点 = 握把块中心、`_hand_offset` 表 B）；贴手残差与观感由 S5 代码走查 / S6 录帧确认。
- 出图路线（4.0.0，IT-009）：3 张手部武器小图改 Qwen-Image 2512 出图 + `art/scripts/build_weapon_hands_qwen.py` 后处理（画布 / 朝向 / 握把块 / 旋转原点 / 枪口 `(14, 8)` / 色数 8–16 不变，`_hand_offset` 表不变）；旧 `art/scripts/draw_weapon_hand.py` 标注历史；证据 `docs/evidence/art/IT-009-b2.md`。
- 新增 3 张：`weapon_pistol_hand.png`、`weapon_smg_hand.png`、`weapon_shotgun_hand.png`（`weapon_<id>_hand.png`，`<id>` ∈ {pistol, smg, shotgun}），落盘 `client/Art/Sprites/`（与现有 `weapon_<id>.png` 同目录）。
- 画布：16 × 16，透明 RGBA，二值 alpha，四周 1 px 安全边；1 像素 = 1 画布像素。
- 朝向：侧面视图，枪口朝右（+X）；0° = 枪口朝 +X（东）。
- 握把块与旋转原点（写死，3.1.0 修订）：
  - 握把实体块：x ∈ [4, 6)（宽 2 px）；pistol / smg 握把块 y ∈ [8, 12)（8 px），中心 `(5, 10)`；shotgun 握把块 y ∈ [8, 11)（6 px），中心 `(5, 9.5)`；
  - 旋转原点 = 握把块中心：pistol / smg `(5, 10)`，shotgun `(5, 9.5)`（16 × 16 画布内 0 起坐标，可含 .5 浮点）。3.0.0 契约所写 `(4, 8)` 实为握把块左上像素、不是中心，3.1.0 起作废，以本条为准；
  - 枪口端 `(14, 8)`；枪身约 14 × 5–6 px（相对 64 × 64 主角为「手掌大小」）。
- 色数：8–16 色（不含透明）；按 §4.1 色板取色，主色青系（玩家 / 友方）+ 1 辅色，遵守 §4.2「1 主发光 + 1 辅」。
- 运行时绘制口径（写死）：
  - 握把块中心对齐主角手部挂点 `player_pos + _hand_offset(dir)`：绘制时按武器取旋转原点偏移（pistol / smg `-(5, 10)`、shotgun `-(5, 9.5)`）；武器绕握把块中心旋转，旋转角 = 自动瞄准方向角（0° = 朝右）；旋转绘制采用**最近邻采样**，允许旋转后出现像素阶梯角（像素角），禁止线性过滤 / 抗锯齿 / 平滑插值；旋转后绘制范围可超出 16 × 16 画布（按变换矩阵绘制），但不得裁切枪身。
  - 持枪手 = 朝向侧手：`N` / `NE` / `E` / `SE` 侧（dx > 0）为右手，`S` / `SW` / `W` / `NW` 侧（dx < 0）为左手（N = 右、S = 左）。
  - `_hand_offset(dir)` 8 向偏移表（写死，S1-B 表 B）：偏移相对 `player_pos`（主角脚底枢轴 `(32, 52)`），数值 = 朝向帧手块中心 − 枢轴，由 `art/scripts/draw_actors.py` 手部像素块定位；单位 px，可含 .5 浮点。

| dir | `_hand_offset`（dx, dy） | 帧内落点（32 + dx, 52 + dy） |
|---|---|---|
| n | (+11.0, -14.5) | (43.0, 37.5) |
| ne | (+14.0, -14.5) | (46.0, 37.5) |
| e | (+14.0, -13.5) | (46.0, 38.5) |
| se | (+14.0, -12.5) | (46.0, 39.5) |
| s | (-12.0, -12.5) | (20.0, 39.5) |
| sw | (-15.0, -12.5) | (17.0, 39.5) |
| w | (-15.0, -13.5) | (17.0, 38.5) |
| nw | (-15.0, -14.5) | (17.0, 37.5) |
| 缺省 | (-12.0, -12.5)（同 s 行） | (20.0, 39.5) |

  - 贴手判据：idle 帧握把块中心与朝向侧手块中心偏差 0（±0.5 px 浮点为最近邻取整误差）；walk 帧因摆臂手块 y 变化 ≤ 2 px，残差 ≤ 2 px 可接受（不逐帧补偿）。
- 原 64 × 32 `weapon_<id>.png`（3 张）保留不动，用于商店 / 界面 / 大图展示；手部小图不替代大图；表现层手部渲染主路径为 `weapon_<id>_hand.png`（缺失时回退 `weapon_<id>.png`）。

### 2.6 章节主题门

- 4 张：`door_<theme>_<state>.png`，`<theme>` ∈ {street, subway}，`<state>` ∈ {closed, open}：`door_street_closed.png`、`door_street_open.png`、`door_subway_closed.png`、`door_subway_open.png`；落盘 `client/Art/Sprites/Doors/`（不得放 `Tiles/`：门不是无缝图块，且 `Tiles/` 参与无缝检查与 32 × 32 计数）。
- 画布（3.3.0 重做，写死）：**32×64**（宽 × 高），透明 RGBA，二值 alpha，正上方 90° 俯视顶面；色数 8–16 色（不含透明）；透明边 ≤ 1 px，贴 x = 959 外缘（右墙带外缘）。旧 64 × 64 正面门口径作废。
- 门型（3.3.0，写死）：**T1 双开滑门**（俯视）——两扇 8 px 厚金属门板 + 中缝 + 拉手凹槽 + 导轨 / 门垛；关态门板闭合，开态门板向两侧收进露出门洞。
- 主题强调色（写死）：
  - `street`（街区）：`#4fd6de`（A 简洁夜城强调青）；
  - `subway`（地铁站）：霓虹青 `#00f0ff` + 电光紫 `#9d4edd`（沿用 §4.1 色板）。
- 开 / 关两态（写死，语义色按 §4.1）：
  - 关态 `closed`：门板闭合 + 门内侧霓虹红 `#ff3b5c` 状态灯条；门洞封闭；
  - 开态 `open`：门板向两侧收进、露出门洞 + 霓虹绿 `#39ff88` 状态灯条；门洞开启；
  - 两态同尺寸、同门框 / 导轨结构（像素对齐），仅门板位置与状态语义色变化，支持运行时原地切换。
- 嵌入房间出口的表现口径（写死，3.3.0 修订）：
  - 绘制位置：`x = exit.x + 28`（= 928，占满右墙带 928–959 整段墙厚）、`y = exit.y - 32`；当前 9 间房全部 `{x: 900, y: 270}` → 绘制框 x 928..959、y 238..301（32×64 整幅落在右墙带内，贴 x = 959 外缘）；纯视觉偏移，不改逻辑；
  - `DoorOpen = false` 绘制 `door_<theme>_closed.png`，`DoorOpen = true` 绘制 `door_<theme>_open.png`；主题按当前章节取 `street` / `subway`；`shop` 房默认开启 → 直接画 `open`；
  - 进入判定仍按 RG-4（玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius`，32 px），门素材不改变逻辑规则与数值；
  - 若后续 `rooms[].exit` 改到其他墙边，表现层按出口所在墙对门贴图做 90° 整数倍旋转（最近邻）；本轮只要求右墙；
  - 画面取消 EXIT / next 等出口文字，出口只由章节主题门素材表达（§7 #5、#16）。
- 状态：已落盘（场景搭建，2026-12-30）：4 张门已重出为 32 × 64 俯视 T1 双开滑门并配 `.import`；实测 `door_top_ok= 4`（证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）。

### 2.7 受击白闪视觉参数

- 状态：已实现（S4 返工，近似口径）：`client/main.gd` 按本节口径实现白闪叠层（`HIT_FLASH_OVERLAY_ALPHA = 0.35`、**近似 body 蒙版（含误差范围）**）；S5 F-01 复核 + 用户 2026-12-29 裁定「接受近似，修正口径与注释」，Boss 与常规敌人腐蚀深度统一为 1 圈（e3）。
- 叠层范围（近似 body 蒙版（含误差范围），写死）：以「形态学 + 颜色启发式」近似 body 像素——对 opaque 像素做 3×3 腐蚀 3 圈（e3，Boss 与常规敌人统一 1 圈发光环 = 1 px 主强调色 + 1 px 外晕，不再对 Boss 多剥 1 px），并剔除脚底阴影椭圆像素与发光环颜色像素；脚底阴影 0 覆盖（阴影像素不参与叠层，脚下不出现白斑）。该蒙版为近似实现，允许下列误差范围：
  - 发光环误覆（白闪覆盖到 2 圈发光环像素）≤8% opaque（S5 实测 0.2–7.8%）；
  - body 漏覆（body 像素未被白闪覆盖）≤10% body（S5 实测 0.8–9.3%）；
  - 「保留 1 px 外轮廓」改为容差口径：不再要求 body 最外 1 px 外轮廓原色 100% 保留，按上述误覆 / 漏覆误差范围验收。
- 叠层颜色与透明度：纯白 `#ffffff`，alpha = `0.35`（正常混合）；3.0.0 的 α 0.6 与整帧 opaque 蒙版作废。
- 时序：叠层时长与触发仍由 `hitFlashMs` 控制（`shared/data/combat.json` 100–150 ms），受击帧 3 帧 / 120 ms 时序不变；本规格不改 `hitFlashMs` 数值与受击帧节奏（`hitFlashMs=0` 行为以 `docs/design/enemy-hurt.md` 为准）。
- 验收数值口径（S1-B 8 个样本受击帧实测 + S5 F-01 全量 120 张受击帧复算）：
  - 叠层后对比度（颜色下界 `#0b0b1a` ↔ 上界 `#e8f6ff`，WCAG 对比度）≥ 5.8（α 0.35 实测 5.80；α 0.6 时为 2.58）；
  - 阴影不白：脚底阴影椭圆像素 0 覆盖（保持原色）；
  - 蒙版面积占帧 opaque 像素 57–77%（实测 body 占 opaque 57.1–75.5%，S5 复算 57.3–75.8%）；
  - 误差容差：发光环误覆 ≤8% opaque、body 漏覆 ≤10% body；外轮廓保留按容差验收（不再作绝对断言）。
- 复算（4.0.0，IT-009，B3，新帧 120 张受击帧）：按 `client/main.gd` 算法复刻复算，阴影 0 覆盖；蒙版面积占 opaque **60.10–77.00%**（120/120 落在 57–77% 区间）；发光环误覆 ≤ 7.94% opaque；body 漏覆 ≤ 5.01% body；对比度 5.831 ≥ 5.8；现行口径（α 0.35、区间 57–77%、容差 ≤8% / ≤10%、对比度 ≥ 5.8）仍成立，不修改；证据 `docs/evidence/art/IT-009-b3.md` §4。

## 3. 画布与像素网格（单位 px）

| 类别 | 画布尺寸 | 背景 | 说明 |
|---|---|---|---|
| 主角 / 商人 / 常规敌人单帧 | 64 × 64 | 透明（RGBA） | 原生像素画布；1 像素 = 1 画布像素 |
| 商人 idle 动画帧（`merchant_idle_01..04.png`） | 64 × 64 | 透明（RGBA） | 4 帧循环；脚底中心枢轴 `(32, 52)`；`merchant_idle_01.png` 为商人 idle 动画第 1 帧（§2.4.1） |
| Boss 敌人单帧（`enemy.boss_c1` / `enemy.boss_c2`） | 128 × 128 | 透明（RGBA） | 独立 Boss 类目；常规敌人画布的 2 × 2 倍面积（像素密度不变），便于表现体型与阶段特征 |
| 主角 / 常规敌人动画帧（8 向 × idle / walk / hit） | 64 × 64 | 透明（RGBA） | 每方向每帧独立文件；脚底中心枢轴 `(32, 52)`（§2.3、§2.4） |
| Boss 动画帧（8 向 × idle / walk / hit） | 128 × 128 | 透明（RGBA） | 每方向每帧独立文件；脚底中心枢轴 `(64, 104)`（§2.3、§2.4） |
| 场景图块（地面 / 墙体 / 装饰） | 32 × 32 | 透明（RGBA） | 地面 / 墙体可无缝平铺；装饰可含透明留空；仅 subway 现行，street 5 张 `tile_street_*` 3.3.0 废止（历史保留，不再渲染） |
| 技能图标 / buff 图标 | 32 × 32 | 透明（RGBA） | 正面图标居中，四周至少留 2 px 安全边 |
| 武器贴图（大图，`weapon_<id>.png`） | 64 × 32 | 透明（RGBA） | 侧面，枪口朝右；商店 / 界面 / 大图展示用，保留 |
| 武器手部小图（`weapon_<id>_hand.png`） | 16 × 16 | 透明（RGBA） | 侧面，枪口朝右；旋转原点 = 握把块中心：pistol / smg `(5, 10)`、shotgun `(5, 9.5)`（§2.5） |
| 章节主题门（`door_<theme>_closed.png` / `door_<theme>_open.png`） | 32 × 64 | 透明（RGBA） | 正上方 90° 俯视 T1 双开滑门（3.3.0 重做）；绘制位置 `x = exit.x + 28`、`y = exit.y - 32`（§2.6） |
| 场景整图（`Scenes/scene_street_01.png`） | 960 × 540 | 不透明（RGBA，alpha 全 255） | 正上方 90° 俯视；street 主题**基础街景**（不含楼 / 车，门位留墙带）；落盘 `client/Art/Sprites/Scenes/`（§4.3） |
| 街道道具 · 楼（`prop_street_building_01..06.png`） | 72 × 72 / 72 × 104 / 104 × 72 / 72 × 72 / 72 × 72 / 104 × 104（本体 + 右 / 下各 8 px 阴影扩展） | 透明（RGBA） | 正上方 90° 俯视；本体位于画布左上 (0, 0)；锚点 = 左上角 (0, 0)；落盘 `client/Art/Sprites/Props/`（§4.3） |
| 街道道具 · 车（`prop_street_car_01..06.png` 右向 / `prop_street_car_01_left..06_left.png` 左向） | 72 × 40（本体 64 × 32 位于左上 (0, 0)，右 8 / 下 8 投影） | 透明（RGBA） | 正上方 90° 俯视；左向 = 车身水平镜像、投影仍在右下；落盘 `client/Art/Sprites/Props/`（§4.3） |
| 界面素材（12 张，3.5.0 起方案 1 重出） | 16 × 16 至 160 × 128（边长为 8 的整数倍，逐项见 `docs/design/roguelike-assets.md` §9） | 透明（RGBA；9 张框体类四角 1 px 切角透明、其余不透明；3 张填充条全不透明） | 正面；只出底板 / 边框 / 徽标，不含文字；Qwen-Image 2512 出图 + 后处理 `art/scripts/build_ui_qwen.py`（4.0.0）+ UI 专用 10 色色板（§3.1、§4.1.1）；1 像素 = 1 画布像素 |

- 网格基准：场景图块 32 × 32 为最小基准单元；场景整图 960 × 540（30 × 17 格，1 格 = 32 px）、常规角色 / 敌人 64 × 64（2 × 2 图块）、Boss 128 × 128（4 × 4 图块）、章节主题门 32 × 64（1 × 2 图块）、街道道具楼本体 64 × 64 / 64 × 96 / 96 × 64 / 96 × 96（画布含阴影扩展 72 × 72 / 72 × 104 / 104 × 72 / 104 × 104）、车本体 64 × 32（画布 72 × 40，含阴影扩展）、武器大图 64 × 32（2 × 1 图块）、手部武器小图 16 × 16（0.5 × 0.5 图块，手掌大小）、图标 32 × 32（1 × 1 图块）；界面素材按 8 px 网格取整。
- 像素网格：交付画布即原生像素画布，1 像素 = 1 画布像素；不得在交付图内做抗锯齿、半透明柔边、非整数倍重采样。
- 色数：不强制固定色数（不做 16 色硬量化），按第 4 章霓虹色板方向取色；单张素材建议 8–24 色（含发光色阶）；其中动画帧 8–24 色、章节主题门与手部武器小图 8–16 色（不含透明像素）；界面素材（12 张，3.5.0 起）例外：强制使用 §4.1.1 UI 专用 10 色色板——单张唯一 RGB 色数 ≤ 10 且全部属于该十色（不含透明像素），二值 alpha。
- 枢轴与锚点（写死）：
  - 脚底中心枢轴：64 × 64 角色 / 敌人帧 `(32, 52)`；128 × 128 Boss 帧 `(64, 104)`；同对象全部方向 / 状态帧共用（§2.3）。
  - 握把旋转原点：手部武器小图握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`）；枪口端 `(14, 8)`；0° = 朝右（§2.5）。
  - 门锚点：32 × 64 门贴图左上角 `(0, 0)` 对齐 `(exit.x + 28, exit.y - 32)`（占满右墙带 928–959 整段墙厚、贴 x = 959 外缘；§2.6）。
  - 街道道具锚点：画布左上角 `(0, 0)` = 本体左上角（楼 / 车本体位于画布左上 (0, 0)，右侧 / 下侧各 8 px 为阴影扩展；§4.3）。
- 出图 → 交付（4.0.0，IT-009）：全部现行素材 455 张（原 452 张程序化素材 + 3 张地铁图块重出）改走 Qwen-Image 2512 管线出主体 / 风格 + 确定性后处理脚本（`art/scripts/art_postprocess.py`、`build_*_qwen.py`，§6.1）保证全部硬规格；角色 / 敌人 / Boss / 商人走路线③（AI 定稿仅作造型 / 配色 / 轮廓参考，几何由 `draw_actors.py` / `draw_merchant.py` 按定稿重调生成，§6.2）；旧程序化脚本（`draw_doors.py` 等）标注历史仅留档。
- 显示放大：引擎按整数倍最近邻放大显示（纹理过滤设为 Nearest）；禁止线性过滤与非整数倍缩放导致糊边（程序侧绘制尺寸与过滤配置在表现层实现轮次调整）。
- 地面 buff 点图标显示（3.2.0，写死）：地面 buff 点图标显示尺寸 64×64（32×32 素材 2× 最近邻放大，整数倍，符合本条）；图标素材画布仍为 32 × 32（上表）。
- 界面九宫格 / 三段拉伸（3.1.0 例外口径）：界面素材按 `docs/design/roguelike-assets.md` §9 的 margins 做九宫格或三段（3-slice）绘制——端帽 1:1 不缩放，仅中段按 margins 拉伸；这是 §7 #8「非整数倍缩放」的明确例外，仅限界面素材且必须按 §9 margins 执行。纹理过滤保持 Nearest，禁止整图非整数倍缩放。界面文字仍由引擎字体渲染（3.5.0 起使用 OFL 像素中文字体，§3.2），素材不含文字（§7 #5）。
- 逻辑坐标：1 单位 = 1 px，地图 960 × 540（`shared/data/combat.json`）。

### 3.1 界面素材形态语言（3.5.0，方案 1「冷青 · 克制工艺风」）

- 适用范围：12 张界面素材（`ui_*`，清单与画布见 `docs/design/roguelike-assets.md` §9.2）；统一正面平视、硬边像素、无抗锯齿、无渐变、无柔光、无半透明（整页遮罩除外，遮罩由引擎绘制）；1 像素 = 1 画布像素。
- 四级明度（写死，由暗到亮）：底 `#0a0e14` → 面 `#141b25` / `#1d2836` → 描边 `#4fd6de` / `#24313f` → 高光 `#e6eef3`；十色色板与逐色用途见 §4.1.1。
- 面板框体结构（由外到内，写死）：**1 px 切角**（四角透明 1 px，统一口径）→ **外描边 1 px**（主强调 `#4fd6de` 或细线 `#24313f`，按素材角色）→ **1 px 暗线**（`#0a0e14`）→ **面**（面板 `#141b25` / 卡片与抬升件 `#1d2836`）→ **内嵌 1 px 细线**（inset 4，`#24313f`）→ **L 形角饰**（长 6 px，位于 inset 4 四角，`#4fd6de`）。
- 面板顶 1 px 高光（`#7d95a8`）；标题下 2×2 点阵装饰（间距 8 px，`#24313f`）。
- 徽标：16×16 像素徽标（暖色 `#e3c98f` 切角框 + 深底 `#0a0e14` + 四角 1 px 暖点）→ **2× 最近邻** 32×32；徽标数字暖色 18 px（引擎文字）。
- 横幅：**1 px 结果色切角描边** + 深底 `#0a0e14` + 左右 **8 px 实色端帽**（1 px 暗缝）+ 上下 1 px 细线；结果色只用于描边、端帽与胜负字——胜利用语义绿 `#39ff88`、失败用语义红 `#ff3b5c`。
- 键帽：深底 `#0a0e14` + 1 px `#7d95a8` 描边 + 顶 1 px 细线，文字主色 `#e6eef3`。
- 透明角统一（写死）：9 张框体类素材四角切角透明 1 px（各角恰 1 px 透明），其余不透明；3 张填充条（`ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill`）全不透明、不做四角切角（以 AC-A18 整宽列向平坦优先）；徽标 2× 放大后四角透明；禁止同张素材内透明 / 不透明混用。
- 拉伸件（条框 / 横幅 / 面板 / 卡片 / 升级卡 / 价格牌）中段纯平（1 列唯一），无纹理、无纵向渐变；XP 填充 64 px 等宽 16 px 分段（4 段，1 px `#0a0e14` 暗分隔，裁切只落段间）。
- 语义色固定（写死）：HP 填充 `#ff3b5c`；XP 填充 `#4fd6de`；Boss 填充 `#e3c98f`；金币 / 标题 / 徽标 / 价格牌 `#e3c98f`；装备态描边 / 标签 `#4fd6de`；主文字 `#e6eef3`；次级文字 `#7d95a8`；内嵌细线 / 分隔线 / 点阵 / 普通卡片描边 `#24313f`。

### 3.2 界面文字字体口径（3.5.0）

- 字体：游戏内界面文字（HUD / 三选一 / 商店 / 结算全部由引擎渲染的文字）改用开源像素中文字体 **Fusion Pixel 12px Proportional zh_hans**（作者 TakWolf，来源仓库 `TakWolf/fusion-pixel-font`）。
- 许可：OFL-1.1 / MIT 双许可，OFL 许可文本随字体文件一并落盘随附；许可登记见 `docs/design/roguelike-assets.md` §13。
- 落盘与加载：字体文件与许可文本落盘 `client/Fonts/`；`client/main.gd` 以 `FontFile` 加载，`antialiasing = NONE`（关闭抗锯齿，保持硬边像素字形），不得回退系统字体 / 非像素字体。
- 字号：名义字号按 `docs/design/roguelike-assets.md` §9.3 原值不变（14 / 12 / 15 / 12 / 13 / 22 / 18 / 12 / 13 / 18 / 20 / 16 / 16 / 13 / 34 / 14 / 16），只更换渲染字体，不改字号。
- 字色取 §4.1.1 十色色板：主文字 `#e6eef3`、次级文字 `#7d95a8`、暖色 `#e3c98f`、主强调 `#4fd6de`、语义绿 `#39ff88`、语义红 `#ff3b5c`。
- 状态：已落盘 / 已实现（IT-004 S4，2026-12-30）：字体文件 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf` 与许可文本 `LICENSE-OFL.txt` / `LICENSE-MIT.txt` 已落盘（Godot 导入新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`），`client/main.gd` 以 `FontFile` 加载（`antialiasing = NONE`）；实机验证归 S6 QA 视觉录帧（待 S6）。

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
| 霓虹红（危险 / 敌人 / 失败 / 门关闭） | `#ff3b5c` |
| 冷白高光 | `#e8f6ff` |

- 配比：深底与暗部约 60–70%，霓虹主色约 20–30%，冷白高光与亮色强调 ≤ 10%；整体高对比、高饱和度。
- 语义色固定：玩家 / 友方 = 霓虹青；敌人 = 霓虹品红 / 霓虹红；Boss = 电光紫；治疗 / 成功 / 门开启 = 霓虹绿；门关闭 = 霓虹红；金币 / 高亮 = 霓虹黄；失败 / 危险 = 霓虹红。同一语义跨素材不得换色。
- 门语义色（写死）：关态状态灯条 / 警示 = 霓虹红 `#ff3b5c`；开态状态灯条 = 霓虹绿 `#39ff88`；门主题强调色：`street` = `#4fd6de`（A 简洁夜城强调青）、`subway` = 霓虹青 `#00f0ff` + 电光紫 `#9d4edd`（§2.6）。
- 章主题色：`street` 采用 A 简洁夜城配色（底 `#1c2433`、墙 `#2a3447`、强调青 `#4fd6de`、暖窗 `#e3c98f`，§4.3）；`subway` 以霓虹青 + 电光紫为主；上表霓虹色板仍是全项目语义色基准（界面素材除外，见 §4.1.1），A 配色为 street 场景整图扩展色。

#### 4.1.1 界面专用 10 色色板（3.5.0，方案 1「冷青 · 克制工艺风」）

12 张界面素材（`ui_*`）自 3.5.0 起不再使用 §4.1 霓虹色作底色 / 描边 / 高亮，改用下列固定十色色板（写死，全部为 UI 绘制用色）；界面素材不再走 SDXL 渐变。

| 色值 | 角色 | 用途 |
|---|---|---|
| `#0a0e14` | 底（最深） | 空槽底、图标框底、横幅底、键帽底、底部装饰带底、1 px 暗线、XP 段间分隔 |
| `#141b25` | 面 1 | 面板体（商店 / 结算面板） |
| `#1d2836` | 面 2（抬升） | 卡片、商品卡、升级卡 |
| `#24313f` | 描边 2 / 细线 | 内嵌细线、分隔线、点阵、普通卡片描边 |
| `#4fd6de` | 主强调（青） | 主描边、L 形角饰、XP 填充、装备态描边 / 标签、装饰菱形 |
| `#7d95a8` | 次强调 / 文字次 | 顶部 1 px 高光、键帽描边、次级文字、武器占位体 |
| `#e3c98f` | 暖点缀 | 徽标、价格牌、标题、金币、Boss 填充、金币行 |
| `#e6eef3` | 文字主 / 高光 | 主文字、填充条顶部 1 px 高光 |
| `#39ff88` | 语义绿 | 胜利横幅 / VICTORY |
| `#ff3b5c` | 语义红 | 失败横幅 / DEFEATED、HP 填充 |

- 四级明度规则（写死）：底 `#0a0e14` → 面 `#141b25` / `#1d2836` → 描边 `#4fd6de` / `#24313f` → 高光 `#e6eef3`。
- 硬约束：12 张 UI 素材每张唯一 RGB 色数 ≤ 10 且全部属于上表十色（透明像素不计）；不得引入表外色、渐变、柔光、半透明（整页遮罩除外）。
- 与 §4.1 霓虹色板的关系：语义绿 `#39ff88` / 语义红 `#ff3b5c` 与 §4.1 同值同义；`#4fd6de` / `#e3c98f` 复用 §4.3 street A 简洁夜城的强调青 / 暖窗；界面素材不再用 `#ff2e97` / `#00f0ff` / `#9d4edd` / `#ffe14d` 等霓虹色。
- 状态：已落盘（IT-004 S4，2026-12-30）：12 张素材按方案 1 重出；实测 `ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`（证据 `.cache/evidence/IT-004/acceptance-assets.txt`）。

### 4.2 光照与发光

- 统一顶光 + 自发光（emissive）：主体外轮廓 1 px 发光描边（主强调色），发光用硬边色阶表达（亮色 1 px + 同色暗一档外晕 1 px），不用大面积柔和渐变。
- 每个主体只允许 1 个主发光色 + 1 个辅色；发光描边不得溢出画布边界（至少留 1 px 安全边）。
- 场景图块以深底 + 霓虹线条 / 灯带为主，墙体与装饰带自发光边缘；地面图块亮度低于角色与弹幕，保证可读性。
- 脚底阴影椭圆不加发光描边，也不被主体发光覆盖（§2.3）；全场景亮度层次见 §2.3 与 §4.3。
- 界面素材（3.5.0 起，方案 1）：不走 SDXL 渐变 / 发光；统一四级明度——底 `#0a0e14` → 面 `#141b25` / `#1d2836` → 描边 `#4fd6de` / `#24313f` → 高光 `#e6eef3`（§4.1.1）；1 px 硬边描边 + 1 px 暗线 + 内嵌 1 px 细线（inset 4）+ L 形角饰（长 6 px）+ 面板顶 1 px 高光；无渐变、无柔光、无半透明（整页遮罩除外）；不用写实材质与摄影级光影；形态语言见 §3.1。
- 商店商品行条 `ui_shop_row.png`（3.2.0 新样式，**3.5.0 起作废**）：原「深色底板 + 霓虹青 1 px 下描边 + 左侧 4 px 霓虹黄竖条（无粗黄外框）、三段横拉端帽 左 6 / 右 8、商品行绘制 `(panel.x+20, row_y+8, 300, 16)`」口径随 12 张界面素材按方案 1 统一重出而废止（历史保留，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；3.5.0 起 `ui_shop_row.png` 与其余 11 张按 §3.1 形态语言、§4.1.1 十色色板重出；4.0.0 起改 Qwen-Image 2512 出图 + `art/scripts/build_ui_qwen.py` 后处理（§6.1，原程序化 PIL 为历史），商店四段式布局与接入规格以 `docs/design/roguelike-assets.md` §9.3 为准。

### 4.3 场景图块使用与布局口径（subway 图块 / street 整图）

- **street 主题（3.4.0 重做，写死）：基础街景整图 + 独立楼 / 车道具**：
  - 基础街景 `scene_street_01.png`（960 × 540，RGBA，alpha 全 255 不透明），落盘 `client/Art/Sprites/Scenes/`，由 Qwen-Image 2512 出纹理 + 后处理脚本 `art/scripts/build_scene_street_qwen.py` 按原坐标拼装生成（4.0.0，IT-009；旧 `art/scripts/draw_scene_street.py` 标注历史；硬边像素、无文字 / UI / 横杠）：保留四边立体底商墙带、人行道 / 路缘、S 弯车道 / 斑马线 / 停止线 / 导向箭头、2 个俯视红绿灯（IT-006 S6 返工起同时为碰撞障碍，碰撞矩形见下）、路灯 / 交通锥 / 井盖 / 排水格栅、墙 / 路缘投影等全部固定场景元素；**移除全部 6 座楼与 6 辆车**（不再烘焙进整图）；门位（右墙 x 928..959、y 238..301）仍留普通墙带，不烘焙门；旧「6 楼 / 6 车烘焙进整图」口径作废；
  - 配色（A 简洁夜城，写死）：底 `#1c2433`、墙 `#2a3447`、强调青 `#4fd6de`、暖窗 `#e3c98f`、车灯青 `#4fd6de`、尾灯 `#c96a6a`、门状态红 `#ff3b5c` / 绿 `#39ff88`；场景投影色 `#10151d`；
  - 旧 5 张 `tile_street_floor_01/02`、`tile_street_wall_01`、`tile_street_decor_01/02` 仍废止（历史保留，不再参与渲染，文件仍计入素材总数）；`art/scripts/draw_tiles_street.py` 标注历史（保留）；
  - 门 `door_street_closed/open.png` 仍按 §2.6 绘制在右墙带（`x = exit.x + 28`、`y = exit.y - 32`，928..959 × 238..301），叠加在基础街景之上。
- 红绿灯碰撞（3.6.1，IT-006 S6 返工，写死，与 `docs/design/roguelike-core.md` 0.3.8 4.11.1、`docs/design/roguelike-assets.md` 1.0.2 §8.5 一致）：基础街景烘焙的 2 个俯视红绿灯在所有 street 房为固定碰撞障碍（subway 无）——北侧绿灯（灯头朝南）碰撞矩形 `(851, 171, 14, 45)`、南侧红灯（灯头朝北）碰撞矩形 `(773, 441, 14, 44)`；取可见灯体本体（灯箱 + 立柱 + 底座整体外接矩形），不含右下硬阴影 `#10151d`（阴影像素到 x 867 / 789、y 218 / 487 不入碰撞）与点亮光晕；`kind` = `TrafficLight`，TypeIndex 0 北侧绿灯 / 1 南侧红灯、Facing 0 灯头朝南 / 1 灯头朝北；障碍集合固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯（street 18 项、subway 4 项）；红绿灯随基础街景整图绘制，表现层不重复绘制（不得叠画车 / 楼贴图）；不新增 / 不重改素材（IT-008 删除 6 张旧固定名兼容别名后素材总数为 476，见 §9）；
- **street 独立道具层（3.4.0 新增，18 张）**：落盘 `client/Art/Sprites/Props/`，Qwen-Image 2512 出本体 + 后处理脚本 `art/scripts/build_props_street_qwen.py`（4.0.0，IT-009：去背、固定本体尺寸、叠加右下硬阴影）；旧 `prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个（总 18）；旧 `art/scripts/draw_scene_props.py` / `draw_props_street.py` 标注历史（保留）：
  - 楼 6 个：`prop_street_building_01.png` 72×72（本体 64×64）、`prop_street_building_02.png` 72×104（本体 64×96）、`prop_street_building_03.png` 104×72（本体 96×64）、`prop_street_building_04.png` 72×72（本体 64×64）、`prop_street_building_05.png` 72×72（本体 64×64）、`prop_street_building_06.png` 104×104（本体 96×96）；画布 = 本体 + 右 / 下各 8 px 阴影扩展，本体位于画布左上 (0, 0)；楼含屋顶设备 / 霓虹签等第 9 轮特征；
  - 车 12 个：`prop_street_car_01..06.png`（右向）与 `prop_street_car_01_left..06_left.png`（左向，共 12 张），画布 72×40（本体 64×32 位于左上 (0, 0)，右 8 / 下 8 容纳投影；左向 = 车身水平镜像、投影仍在右下）；车型沿用第 9 轮 6 种：01 紧凑轿车 / 02 跑车 / 03 厢式面包车 / 04 皮卡 / 05 出租车 / 06 赛博悬浮车；
  - 通用规格（写死）：全部 RGBA、二值 alpha、非空、8–24 色；楼 / 车本体配色与第 9 轮概念稿一致（A 简洁夜城）；投影统一右下硬阴影（楼 +8/+8、车 +4/+4、悬浮车 +5/+6，颜色 `#10151d`）；
  - 每房间布局生成（IT-006 起核心逻辑生成、画面与碰撞同源，写死）：布局由核心逻辑按 `RoomId` 确定性伪随机生成（同房稳定、不同房不同；表现层只读同一份数据绘制，画面与碰撞同源），**碰撞取本体尺寸（不含右 / 下 8 px 阴影）**：
    - 楼：6 座（6 型各 1 座，顺序与间距随机），x ∈ [40, 876]、顶部 y ∈ [44, 64]、相邻间距 ≥ 12 px、互不重叠、底边 + 阴影 ≤ 195（北侧人行道带内）；不遮出口 / door 区（x ≥ 876）、商店房商人 96×96、buff 点 32×32、玩家入场点 80×80（中心 `(480, 270)`，IT-006 新增）、Boss 入场点 128×128（中心 `(480, 135)`，IT-006 新增）；
    - 车：6 辆（6 车型随机顺序；x ∈ [72, 720]、y 落在车道带 208..420 内、互不重叠；避开斑马线 x 788..852、停止线 / 红绿灯 / 门区 x ≥ 740）；朝向随机左 / 右（左向用 `_left` 贴图）；避开商人 / buff 点 / 玩家入场点 80×80（车画布右 ≤ 720、底 ≤ 408，与红绿灯碰撞矩形结构性不重叠）；
    - subway 主题不生成楼 / 车 / 红绿灯（仅四边 32 px 墙带）；缺贴图安全跳过（不影响 headless / autoplay）。
- 状态（3.4.0，已落盘，场景第 2 轮，2026-12-30）：`scene_street_01.png` 已改为不含楼 / 车的基础街景，18 个 Props 已新增 / 覆盖；实测 `scene_ok= 1`、`props_ok= 18`、`png_files= 482`、`canvas_bad= 0`（证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；3.3.0 已落盘含楼 / 车的场景整图口径作废（历史证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）。
- **subway 主题（不变）：** 沿用 32 × 32 图块系统（下述房间视口、行列分配、墙体围合、亮度目标表均仅对 subway 生效）。
- 房间视口 960 × 540（`shared/data/combat.json` `map.width` / `map.height`）；图块 32 × 32（subway）；网格左上角对齐，铺 **30 列 × 17 行**（960 × 544），第 17 行（最底行）底部裁掉 4 px（可见 28 px），可见总高 32 + 480 + 28 = 540（street 整图按同一 30 × 17 格 / 32 px 网格设计基准绘制，无裁行）。
- 行列分配（写死，仅 subway 主题；street 不再走图块铺法）：

| 区域 | 行 / 列 | 图块 |
|---|---|---|
| 顶墙 | 第 0 行（y 0–31），30 格 | `tile_<theme>_wall_01` |
| 底墙 | 第 16 行（y 512–543，可见 y 512–539 共 28 px），30 格 | `tile_<theme>_wall_01`（底部 4 px 被视口裁掉） |
| 左墙 | 第 0 列（x 0–31），第 1–15 行 | `tile_<theme>_wall_01` |
| 右墙 | 第 29 列（x 928–959），第 1–15 行 | `tile_<theme>_wall_01` |
| 内区地面 | 第 1–28 列 × 第 1–15 行（28 列 × 15 行 = 896 × 480 px，x 32–927、y 32–511） | `tile_<theme>_floor_01` 铺满；`tile_<theme>_floor_02` 变体按 `RoomId` 种子稀疏替换（每 8–10 格 1 格，≤ 内区 15%） |
| 装饰 | 内区地面之上，每间 4–8 处 | `tile_<theme>_decor_01/02`；位置按 `RoomId` 确定性选点（纯表现，不参与玩法随机）；不压门 / 商人 / buff 点 / 出口；不占墙体行 / 列 |

- 墙体围合与逻辑边界（写死）：
  - 墙带参与碰撞（IT-006 改写；原「墙体纯表现、逻辑可行走区域为整张 960 × 540、不得为墙体新增碰撞」口径作废）：subway 四边 32 px 边带（顶第 0 行、底第 16 行可见 28 px、左右各 1 列）与 street 烘焙在场景整图内的四边 32 px 墙带均为碰撞障碍——顶 `(0,0,960,32)`、下 `(0,512,960,28)`（口径 `y ≥ 512`）、左 `(0,0,32,540)`、右 `(928,0,32,540)`；street / subway 全部房间同口径、门位不开洞；玩家与敌人（含 Boss、召唤物）不可穿越，逻辑可行走内区 = `[32, 928] × [32, 512]`（按实体碰撞半径内缩；规则见 `docs/design/roguelike-core.md` 4.11）。
  - 实体与弹幕绘制在墙体之上：玩家 / 敌人 / Boss 贴边时允许与墙体叠压，墙体不得遮挡实体与弹幕（子弹不参与障碍碰撞，穿墙飞行不改）。
- 绘制层级（z-order，由底到顶，写死）：
  - street 主题：1. 基础街景整图 `scene_street_01.png`（含墙带 / 地面 / 标线 / 红绿灯 / 人行道 / 路缘 / 固定小物 / 墙 / 路缘投影；红绿灯烘焙于此层，不单独重绘）→ 2. 楼（6 座，按 `RoomId` 随机布局）→ 3. 车（6 辆，按 `RoomId` 随机布局）→ 4. 章节主题门（`door_<theme>_closed|open.png`，`x = exit.x + 28`、`y = exit.y - 32`）→ 5. 脚底阴影椭圆（角色 / 敌人 / Boss）→ 6. 商人 / 角色 / 敌人 / Boss 与 buff 点（可按脚底 y 排序，表现层自定）→ 7. 手部武器（随主角，绕握把锚点旋转）→ 8. 弹幕（玩家 / 敌方子弹）→ 9. 受击白闪叠层 / 特效 → 10. HUD 与界面；
  - subway 主题：1. 地面图块（`floor_01` + `floor_02` 变体）→ 2. 装饰图块（`decor_01/02`）→ 3. 墙体图块（`wall_01`）→ 4. 章节主题门 → 5. 脚底阴影椭圆（角色 / 敌人 / Boss）→ 6. 角色 / 敌人 / Boss（可按脚底 y 排序，表现层自定）→ 7. 手部武器（随主角，绕握把锚点旋转）→ 8. 弹幕（玩家 / 敌方子弹）→ 9. 受击白闪叠层 / 特效 → 10. HUD 与界面。
- 亮度：subway 图块沿用 地面最暗 < 墙体 < 角色 / 敌人 / 商人 < 弹幕 / 门框高亮 / 受击白闪（§2.3）；subway 地面图块深底宽口径（4.0.0）：暗部四色（`#0b0b1a` `#1b1440` `#2a1d5a` `#3a1f6e`）≥ 70% 像素且中亮紫 `#5c2a8f` ≤ 30%；霓虹线条 ≤ 20%；street 整图按 A 配色层次（底 `#1c2433` < 墙 `#2a3447` < 角色 / 敌人 / 商人 < 弹幕 / 门框高亮 / 受击白闪），整图不参与 tile 亮度均值验收。
- 场景亮度修正（3.1.0，写死；3.3.0 起 street 旧 tile 亮度目标表标历史，仅 subway 行继续有效）：亮度口径 = WCAG 相对亮度 × 255 的 opaque 像素均值（L = 255 × (0.2126·R_lin + 0.7152·G_lin + 0.0722·B_lin)，c_lin 按 sRGB 线性化）；S4 只调素材，不改代码（已落盘：S4，2026-12-29，实测见本节末）。2 张墙体提亮、4 张装饰压暗，使「地面最暗 < 墙体 < 角色」成立且装饰不抢主体：
  - 2 张墙体提亮后均值 ≥ 24，且 > 任一地面图块均值（当前地面最大 20.3）；
  - 4 张装饰压暗后均值 ≤ 18，且 ≤ 同主题墙均值；霓虹像素（max 通道 ≥ 200）占比 ≤ 20%（当前 `tile_street_decor_02` 为 22.0%）；
  - 验收目标表（当前值 → 目标值）：

| 类别 / 文件 | 当前亮度均值 | 目标亮度均值 | 当前霓虹占比 | 目标霓虹占比 |
|---|---|---|---|---|
| 地面 `tile_street_floor_01`（历史） | 16.5 | 不变 | 4.4% | 不变 |
| 地面 `tile_street_floor_02`（历史） | 12.4 | 不变 | 1.1% | 不变 |
| 地面 `tile_subway_floor_01` | 15.7 | 不变 | 2.5% | 不变 |
| 地面 `tile_subway_floor_02` | 20.3 | 不变 | 3.8% | 不变 |
| 墙体 `tile_street_wall_01`（历史） | 7.9 | ≥ 24 且 > 20.3 | 1.4% | 不变 |
| 墙体 `tile_subway_wall_01` | 8.8 | ≥ 24 且 > 20.3 | 0.0% | 不变 |
| 装饰 `tile_street_decor_01`（历史） | 13.0 | ≤ 18 且 ≤ 同主题墙均值 | 10.8% | ≤ 20% |
| 装饰 `tile_street_decor_02`（历史） | 26.0 | ≤ 18 且 ≤ 同主题墙均值 | 22.0% | ≤ 20% |
| 装饰 `tile_subway_decor_01` | 13.4 | ≤ 18 且 ≤ 同主题墙均值 | 7.5% | ≤ 20% |
| 装饰 `tile_subway_decor_02` | 12.2 | ≤ 18 且 ≤ 同主题墙均值 | 8.3% | ≤ 20% |
| 角色 / 敌人 / Boss（均值区间） | 玩家 40.5–43.3；敌人 25.1–30.1；Boss 30.2–38.4 | 不变 | — | — |
| 门（均值区间） | 26.1–39.6 | 不变 | — | — |

  - 修正后层次判定：地面最暗（12.4–20.3）< 墙体（≥ 24 且 < 角色最低均值 25.1）< 角色 / 敌人 / Boss（25.1–43.3）；装饰（≤ 18）不高于墙体、不抢主体。
  - 落盘实测（S4，2026-12-29）：执行 `python art/scripts/check_art_metrics.py` 观察到 `wall_ok= 1`、`decor_ok= 1`、`neon_ok= 1`、`brightness_ok= 1`（exit=0）；墙均值 24.51（street）/ 24.39（subway），装饰均值 7.90 / 13.58 / 8.07 / 7.54，地面最大 20.30，层级 20.30 < 24.39 < 25.10；证据 `.cache/evidence/IT-003/acceptance-assets.txt`。
- 落盘实测（S4 返工，2026-12-29）：执行 `python art/scripts/check_art_metrics.py` 观察到 `floor_ok= 1`、`wall_ok= 1`、`decor_ok= 1`、`neon_ok= 1`、`brightness_ok= 1`（exit=0）；street wall 24.48、subway wall 24.39，street decor 16.44 / 8.08，subway decor 8.07 / 7.54，地板 7.43 / 4.11 / 15.66 / 20.30，层级 20.30 < 24.39 < 25.10；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`。
- 地铁图块降噪与深底宽口径（4.0.0，IT-009，2026-12-31；设计闸门拍板）：subway 5 张图块由 Qwen-Image 2512 重出 + `art/scripts/build_tiles_subway_qwen.py` 后处理（`art/scripts/art_postprocess.py` 确定性算子：色板量化 / 无缝修复 / 去噪），`art/scripts/check_art_metrics.py` 新增 4 条门禁——T3 孤立霓虹簇（≤ 2 px）≤ 2 个/张、T4 霓虹簇总数 ≤ 6 个/张、T5 邻接亮度差（4 邻域）p90 ≤ 20（T3 / T4 / T5 合并记 `noise_ok`）、T6-B 深底宽口径（暗部四色 `#0b0b1a` `#1b1440` `#2a1d5a` `#3a1f6e` ≥ 70% 且中亮紫 `#5c2a8f` ≤ 30%，记 `dark_base_ok`）；T1 / T2 仅作目标不设硬门禁；`floor_02` 复看达标后保留；实测（2026-12-31）：`floor_01 clusters= 4 isolated<=2= 0 p90= 1.83 dark4= 92.6% mid_purple= 0.8%`、`floor_02 clusters= 1 isolated<=2= 0 p90= 2.56 dark4= 83.8% mid_purple= 0.8%`、`wall_01 clusters= 1 isolated<=2= 0 p90= 12.27`、`decor_01 clusters= 0 p90= 14.10`、`decor_02 clusters= 0 p90= 7.40`；`noise_ok= 1`、`dark_base_ok= 1`、`floor_ok= 1`、`wall_ok= 1`、`decor_ok= 1`、`neon_ok= 1`、`brightness_ok= 1`（`floor_01 mean= 12.06 neon= 5.3%`、`floor_02 mean= 19.52 neon= 8.8%`、`wall mean= 24.68 neon= 11.1%`、`decor mean= 8.69 / 7.33`）；证据 `docs/evidence/art/IT-009-b1.md`。
- 主题组合（写死，禁止跨主题混用）：

| 章节 | theme | 地面 / 背景 | 墙体 | 装饰 | 道具 | 门 | 主色配比 |
|---|---|---|---|---|---|---|---|
| `chapter.1` 街区 | `street` | `Scenes/scene_street_01.png`（基础街景；旧 tile 废止） | 烘焙于整图 | 烘焙于整图 | `Props/prop_street_*` 18 张（楼 6 + 车 12，随机布局） | `door_street_closed/open.png` | A 简洁夜城（`#1c2433` / `#2a3447` / `#4fd6de` / `#e3c98f`） |
| `chapter.2` 地铁站 | `subway` | `tile_subway_floor_01/02` | `tile_subway_wall_01` | `tile_subway_decor_01/02` | 不摆 prop | `door_subway_closed/open.png` | 霓虹青 + 电光紫 |

- 房间类型不改变铺法（IT-006 补 `boss`）：`battle` / `elite` / `shop` / `boss` 同主题同一套场景素材与门（street 基础街景 + 6 楼 / 6 车，含 `room.c1_boss`；subway 图块 + 四边墙带、无楼 / 车，含 `room.c2_boss`）；`shop` 门默认开启（画 `open`）。
- 装饰图块重出（历史）：`tile_street_decor_01/02`、`tile_subway_decor_01/02` 4 张按俯视（正上方 90°）口径同名同路径重出（32 × 32，可含透明留空，不要求无缝；色数与同主题 floor / wall 同一调色板，8–24 色）；原 Q-3 视角偏差随之关闭（契约 §13 同步）。3.3.0 起仅 `tile_subway_decor_01/02` 继续有效，`tile_street_decor_01/02` 废止（历史保留）。
- street 5 张 tile 同名重出（3.2.0，已落盘；**3.3.0 废止：文件保留、不再参与渲染，历史记录**）：程序化 PIL `art/scripts/draw_tiles_street.py`，文件名 / 画布 32 × 32 不变，不增文件数；subway 5 张不变。历史内容：
  - `tile_street_floor_01/02`：赛博街道柏油路 + 车道线 / 霓虹反光，32 × 32 无缝，保持地面最暗层；
  - `tile_street_wall_01`：街边楼体立面（窗格 / 霓虹招牌），32 × 32 无缝，均值 24.0–25.1；
  - `tile_street_decor_01/02`：街边小物（路灯 / 路牌 / 护栏等），透明留空，mean ≤ 18、霓虹 ≤ 20%。
- 道具层 prop_street（3.2.0 新增 3 张；3.3.0 曾废止；**3.4.0 重新启用**：`prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个，共 18 个道具；旧 `art/scripts/draw_props_street.py` 标注历史，新脚本 `art/scripts/draw_scene_props.py`；见上「street 独立道具层」）。
- 房间背景不得再用纯色矩形黑屏；street 必须用 `scene_street_01.png` 基础街景整图铺满 960 × 540 并叠加楼 / 车道具，subway 必须用图块铺满（四边墙 + 内区地面 + 装饰）。

## 5. 命名规则

- 全小写 ASCII，`snake_case`，仅允许 `[a-z0-9_]`；禁止空格、中文、大写字母。
- 文件名格式：`<类别>_<标识>[_<状态>][_<方向>][_<NN>].png`；帧号 `NN` 为两位数字，从 01 起。
- 各类资产名以 `docs/design/roguelike-assets.md` 为准：

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人（idle 动画帧） | `merchant_idle_<NN>.png`（`<NN>` ∈ {01–04}） | `merchant_idle_01.png`（第 1 帧） | `client/Art/Sprites/` |
| 主角（动画帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `player_walk_ne_03.png` | `client/Art/Sprites/Player/` |
| 武器（大图） | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 武器（手部小图） | `weapon_<id>_hand.png` | `weapon_pistol_hand.png` | `client/Art/Sprites/` |
| 敌人（动画帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_b_walk_sw_04.png` | `client/Art/Sprites/Enemies/` |
| Boss 敌人（动画帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_boss_c1_idle_e_01.png` | `client/Art/Sprites/Boss/` |
| 章节主题门 | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}；32 × 64 俯视 T1 双开滑门） | `door_street_closed.png` | `client/Art/Sprites/Doors/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png`（subway 现行；street 5 张废止历史） | `tile_subway_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 街道道具（楼 / 车） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | `prop_street_car_01_left.png` | `client/Art/Sprites/Props/` |
| 场景整图 | `scene_<theme>_<NN>.png` | `scene_street_01.png` | `client/Art/Sprites/Scenes/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）；手部武器小图 `weapon_<id>_hand.png` 的 `<id>` 同（pistol / smg / shotgun）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_*` / `enemy_boss_c2_*`。
- `<theme>` ∈ {`street`, `subway`}（`chapter.1` 街区、`chapter.2` 地铁站）；`<kind>` ∈ {`floor`, `wall`, `decor`}；道具（仅 `street`，3.4.0 起 18 张）：楼 `building_01`–`building_06`、车右向 `car_01`–`car_06`、车左向 `car_01_left`–`car_06_left`（`prop_street_car_<NN>_left.png` = 车身水平镜像、投影仍在右下）；场景整图当前仅 `scene_street_01.png`（subway 无整图）；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}（§2.2）；动画 `<state>` ∈ {`idle`, `walk`, `hit`}，门 `<state>` ∈ {`closed`, `open`}。
- 帧号范围：idle `01–02`（2 帧）、walk `01–04`（4 帧）、hit `01–03`（3 帧）。
- 旧固定名兼容别名（IT-008，2026-12-31）：6 张已删除（`player_idle_01.png`、`enemy_<x>_hit_01.png`、`enemy_boss_c<n>_hit_01.png`，默认朝 S 的旧固定名语义对应 `_s_01` 帧；历史记录见 §2.4）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（§2.4.1），非兼容别名。
- `<page>` ∈ {`hud`, `choice`, `shop`, `end`}；`<element>` 见 `docs/design/roguelike-assets.md` §9。
- `.import` 配对：每个素材必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写或手改）；不得只放 png 不放 `.import`。

## 6. 出图规范

出图路线（4.0.0，IT-009，2026-12-31）：**Qwen-Image 2512 管线（全部现行素材 455 张）+ 确定性后处理脚本**（`art/scripts/art_postprocess.py` + `build_*_qwen.py`，§6.1）；角色 / 敌人 / Boss / 商人走**路线③**（AI 定稿仅作造型 / 配色 / 轮廓参考，几何由 `draw_actors.py` / `draw_merchant.py` 按定稿重调生成，§6.2）。旧程序化出图脚本（`draw_doors.py` / `draw_weapon_hand.py` / `draw_scene_street.py` / `draw_scene_props.py` / `draw_tiles_decor.py` / `draw_ui_*.py` / `draw_tiles_street.py` / `draw_props_street.py` / `draw_ui_shop_row.py`）标注历史，仅留档参考，不再作为出图主路线。

### 6.1 Qwen-Image 2512 管线（全素材）

- 管线：`art-pipeline/`（ComfyUI + Qwen-Image 2512）；说明见 `art-pipeline/README.md`；工作流 `art-pipeline/workflows/txt2img-qwen-image-2512-v1.json`（改提示词 / 参数必须升版本，旧文件保留）。
- 模型与 LoRA（均 Apache-2.0）：基础模型 `Qwen/Qwen-Image-2512`（Comfy-Org fp8 组合约 28.7 GB：`qwen_image_2512_fp8_e4m3fn` + `qwen_2.5_vl_7b_fp8_scaled` + VAE）；像素风 LoRA `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（1,125 MB，存 `art-pipeline/ComfyUI/models/loras/`）；本机 ComfyUI 0.48.0 已含 `qwen_image` 模型族支持，20B 模型在 24 GB 显存下按 fp8 组合执行并需 offload；下载方式见 `art-pipeline/README.md`。
- 停用：原 SDXL 像素 LoRA `pixel-art-xl` 授权无法确认，自 IT-008（2026-12-31）停用、不再用于出图；来源：HF 模型卡 https://huggingface.co/nerijs/pixel-art-xl 、Civitai 模型页 https://civitai.com/models/120096/pixel-art-xl 。
- 批量出图：`art-pipeline/scripts/09-qwen-batch.py`（每张至少 4 seed 择优；作业清单与选择台账落 `.cache/evidence/IT-009/b{1,2,3}/`；逐张提示词 / seed / 工作流 / 指标见 `docs/evidence/art/IT-009-b1.md` / `IT-009-b2.md` / `IT-009-b3.md`）。
- 后处理脚本（`art/scripts/`，均调用 `art_postprocess.py` 确定性算子：量化色板、二值 alpha、无缝修复、去噪、换色、中段重建、叠加阴影、对齐坐标、固定几何拼装）：
  - `art/scripts/art_postprocess.py`：公共确定性后处理算子库；
  - `art/scripts/build_tiles_subway_qwen.py`：地铁图块 5 张（`tile_subway_floor_01/02`、`tile_subway_wall_01`、`tile_subway_decor_01/02`）；
  - `art/scripts/build_scene_street_qwen.py`：street 基础街景 `scene_street_01.png`（AI 出纹理 + 脚本按原坐标拼固定元素）；
  - `art/scripts/build_props_street_qwen.py`：街道道具 18 张（AI 出本体 + 脚本去背 / 固定本体尺寸 / 叠加右下硬阴影）；
  - `art/scripts/build_doors_qwen.py`：章节主题门 4 张（2 主题底图 × 2 态，同一底图 + 状态语义色）；
  - `art/scripts/build_weapon_hands_qwen.py`：手部武器小图 3 张（握把块 / 旋转原点 / 枪口 `(14, 8)` 不变）；
  - `art/scripts/build_ui_qwen.py`：界面素材 12 张（强制 §4.1.1 十色色板、1 px 切角、中段 1 列唯一）。
- 本轮重出范围（455 张，同名同路径覆盖，画布不变）：地铁图块 5（其中 3 张 IT-008 已出、本轮按新口径重出）+ 街道整图 1 + 街道道具 18 + 主题门 4 + 手部武器 3 + 界面素材 12 + 角色 / 敌人 / Boss 8 向帧 408 + 商人 idle 4；技能图标 10 + buff 图标 3 + 武器大图 3（IT-008 已出）不重出；street 5 张废止 tile 不重出（历史保留）。
- 出图与验收流程：ComfyUI 出图 → `09-qwen-batch.py` 批量 + 4 seed 择优 → `build_*_qwen.py` 后处理落盘 → `godot --headless --path client --import` 生成 `.import` → 执行 `docs/design/roguelike-assets.md` §12.1 断言 + `python art/scripts/check_art_metrics.py` + `python art/scripts/check_art_colors.py` + `python art/scripts/art_checks.py`。
- 视角控制：SDXL ControlNet Union 不再适用（旧口径作废）；俯视角与朝向按提示词与多 seed 择优控制，逐张人工确认俯视 90° 口径。
- 提示词模板：逐类正向 / 负向提示词见 `docs/evidence/art/IT-009-b1.md` / `IT-009-b2.md` / `IT-009-b3.md`（最终参数以工作流文件为准）；负向提示词禁止出现 `pixel art`、`pixelated`、`neon` 等与目标风格冲突的词。

### 6.2 路线③（角色 / 敌人 / Boss / 商人）与后处理派生 + 历史脚本

- 路线③（4.0.0，IT-009）：每个角色（主角、3 种常规敌人、2 个 Boss、商人）AI 出定稿（正面朝 S + 背面朝 N，存 `docs/evidence/art/IT-009-dinggao/`，14 张 512 × 512 + `selection.json`），定稿仅作造型 / 配色 / 轮廓参考；几何仍由 `art/scripts/draw_actors.py`（408 帧）/ `art/scripts/draw_merchant.py`（4 帧）按定稿重调生成（改躯干 / 头椭圆 / 头部细节与 `PALETTES` 中间调），`_mods` / `compose` / `render_frame` / `_hand_offset` 与 13 条自检断言不变。
- 硬规格由 §6.1 后处理脚本保证（门 / 手部武器 / 界面 / 街景 / 道具 / 地铁图块 / 装饰图块）。
- 生成要求（写死，全部素材适用）：画布尺寸按 §3；RGBA 二值 alpha（alpha 仅 0 / 255）；无抗锯齿、无半透明柔边；四边 ≥ 1 px 安全边（街道道具楼 / 车例外：本体位于画布左上 (0, 0)，右 / 下 8 px 为阴影扩展，阴影可至画布边缘）；色数：动画帧 8–24 色，章节主题门与手部武器小图 8–16 色（不含透明像素），街道道具 8–24 色，图块 8–24 色；界面素材 12 张专属规格（§4.1.1 十色色板 / 1 px 切角 / 中段 1 列唯一 / 布局按 `docs/design/roguelike-assets.md` §9）不变；命名 / 目录按 §5；枢轴 / 锚点按 §3；角色帧构图按 §2.3、帧数按 §2.4；门按 §2.6；手部武器按 §2.5；商人按 §2.4.1；street 基础街景与街道道具按 §4.3。
- 自动检查：界面素材质量断言（`ui_quality= 1`）与新增检查（切角 / 门状态色 / 脚底阴影 / 枢轴 / 街景 alpha / 道具锚点与阴影色 / 投影方向）由 `art/scripts/art_checks.py` 断言（通过记 1，逐项见 `docs/design/roguelike-assets.md` §12.1）；地铁噪声与深底宽口径由 `check_art_metrics.py` 断言（§4.3）；旧程序化 PIL 脚本（`draw_doors.py` / `draw_weapon_hand.py` / `draw_scene_street.py` / `draw_scene_props.py` / `draw_tiles_decor.py` / `draw_ui_hud.py` / `draw_ui_choice.py` / `draw_ui_shop.py` / `draw_ui_end.py` / `draw_tiles_street.py` / `draw_props_street.py` / `draw_ui_shop_row.py`）标注历史（留档参考，不再作为出图主路线）。
- 落盘与导入：生成后统一执行 `godot --headless --path client --import` 生成 `.png.import`（禁止手写 / 手改）；新增素材须先在 `docs/design/roguelike-assets.md` 登记。
- 验收：见 §9 与 `docs/design/roguelike-assets.md` §12.1（画布、RGBA、二值 alpha、非空、色数、图块无缝 / 亮度 / 噪声、`art_checks.py` 全项）。

## 7. 禁止项

| # | 禁止项 |
|---|---|
| 1 | 写实恐怖 / 摄影级质感、真实材质渐变、低饱和脏暗色调（旧写实口径已废弃） |
| 2 | 非像素风格：3D 渲染塑料感、低多边形、矢量插画、动漫 / 赛璐璐 |
| 3 | 正面平视立绘、3/4 斜俯视、等距视角（图标 / 武器 / 界面 / 图块按第 2 章口径） |
| 4 | 复制《霓虹深渊：无限》《以撒的结合》或其他作品的专有名称、角色 / Boss 造型、剪影、构图、配色、素材与界面字体；照搬其宣传图构图 |
| 5 | 画面中出现文字、水印、logo、签名、数字（界面素材只出底板 / 边框 / 徽标，文字由引擎字体渲染） |
| 6 | 出图阶段非白底；终稿非透明底（RGBA）、含半透明柔边或抗锯齿 |
| 7 | 畸形肢体、多余手脚、漂浮武器、比例失衡、主体被画布裁切、发光溢出画布边界 |
| 8 | 非整数倍缩放、线性过滤糊边；图块不可平铺或含透视（例外：界面素材按 `docs/design/roguelike-assets.md` §9 margins 做九宫格 / 三段拉伸——端帽 1:1、仅拉中段，见 §3） |
| 9 | 大写 / 空格 / 中文 / 通配命名；只放 png 不放配对 `.import`；手改 `.import` |
| 10 | 色板语义错乱（玩家 / 敌人 / Boss / 治疗 / 金币 / 危险 / 门语义色混用）；单图发光色超过 1 主 + 1 辅 |
| 11 | 角色 / 敌人 / Boss 帧缺脚底阴影、阴影用半透明 / 柔边 / 渐变、阴影偏离脚底枢轴（阴影须为外圈 `#161d2b` / 内芯 `#10151d` 的二值硬边椭圆，范围按 §2.3）；主体漂浮或脚底悬空 |
| 12 | 8 向动画用镜像 / 旋转 / 缩放复用其他方向帧；帧间枢轴漂移；帧内朝向与 `<dir>` 不符 |
| 13 | 角色 / 敌人 / Boss 帧画成正面平视或 3/4 斜俯视（须 90° 俯视：可见头顶 + 肩线，脚底朝下） |
| 14 | 地面比角色 / 弹幕亮、装饰抢主体、亮度层次颠倒；房间背景用纯色黑屏代替场景整图（street）或图块铺满（subway） |
| 15 | 门语义色错误（关态非霓虹红 `#ff3b5c` / 开态非霓虹绿 `#39ff88`）、两态尺寸 / 门框不一致；门画布非 32 × 64 俯视 T1 双开滑门（沿用旧 64 × 64 正面门口径）；门放 `Tiles/` 或参与无缝平铺；跨主题混用图块 / 门；门透明边 > 1 px 或未贴 x = 959 外缘 |
| 16 | 画面出现 EXIT / next 等出口文字（出口只用章节主题门素材表达） |
| 17 | 手部武器小图旋转用线性过滤 / 抗锯齿 / 平滑插值；旋转原点偏离握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`）；武器不贴手（悬空）；用 64 × 32 大图代替手部小图渲染 |
| 18 | 商人 idle 动画帧间枢轴漂移、整体位移、超出 64 × 64 画布或发光溢出；缺帧回退旧固定名贴图（IT-008 起缺帧走纯色圆形占位） |
| 19 | （历史，prop_street 3.3.0 曾废止；3.4.0 重新启用；IT-006 起布局由核心逻辑生成并驱动碰撞，见 §4.3 / #20–#21）道具层（prop）与出口 / 商人 / buff 点重叠、building 与 car 重叠、subway 主题摆 prop；表现层脱离核心生成结果自行摆放或改动布局（导致画面与碰撞不同源） |
| 20 | street 主题继续用已废止的 `tile_street_*` 渲染；基础街景 `scene_street_01.png` 内烘焙楼 / 车（3.4.0 起楼 / 车须为独立道具随机摆放）；基础街景含文字 / UI / 横杠或 alpha 非全 255；楼 / 车投影方向错误（须统一右下硬阴影 `#10151d`）、楼 / 车遮挡斑马线 / T1 门 / 红绿灯 / 主要标线 / 出口 / 商人 / buff 点；复制他人素材（§7 #4 保留） |
| 21 | 街道道具（楼 / 车）布局未由核心逻辑按 `RoomId` 确定性生成（同房不稳定或不同房不变化）、超出规定边界 / 避让区（含入场点避让区）、相互重叠；碰撞矩形取含 8 px 阴影的画布尺寸而非本体（IT-006：碰撞取本体）；表现层重算布局造成画面与碰撞不同源；红绿灯未纳入碰撞层或碰撞矩形取含阴影 / 光晕范围、表现层重复绘制红绿灯 |
| 22 | 界面素材（3.5.0 起）用 SDXL 渐变 / 抗锯齿 / 表外色（唯一色数 > 10 或颜色不属于 §4.1.1 十色色板）；九宫格 / 三段中段非 1 列唯一；透明角口径不一致（9 张框体类须四角 1 px 切角透明、其余不透明；3 张填充条须全不透明）；界面文字用系统字体 / 非像素字体 / 开抗锯齿（`antialiasing` 非 `NONE`） |
| 23 | 绕过 Qwen-Image 2512 管线 + 后处理脚本直接手改 / 手拼素材，或用已停用的 SDXL / `pixel-art-xl` 出图；把旧程序化出图脚本（§6.2 历史脚本）继续当作现行出图主路线；跳过 `art/scripts/check_art_metrics.py` / `check_art_colors.py` / `art_checks.py` 验收（旧「程序化 PIL 出图」措辞自 4.0.0 起仅作历史，不再作为现行出图路线） |

## 8. 废弃说明（旧写实规格）

- 写实恐怖风规格（1.0.0，2026-12-28 定稿）于 2026-12-29 废弃（IT-001 风格切换，用户拍板）；本文件 2.0.0 起为像素霓虹赛博规格，是唯一现行美术规格；3.0.0（2026-12-29，IT-002）在 2.0.0 基础上新增俯视感增强、8 向动画帧、手部武器小图、章节主题门与场景布局口径，2.0.0 的色板、像素网格、禁止项等仍有效；3.1.0（2026-12-29，IT-003）修订手部武器旋转原点与 `_hand_offset` 表（§2.5）、章节主题门绘制偏移（§2.6）、新增受击白闪视觉参数（§2.7）、场景亮度修正目标（§4.3）、界面九宫格 / 三段拉伸例外（§3、§7 #8）与 8 向朝向核对口径（§9）；3.2.0（2026-12-29，IT-003 S6 返工）修订受击白闪为近似 body 蒙版（含误差范围）（§2.7）、新增商人 idle 动画（§2.4.1）、street 5 张 tile 重出与道具层（§4.3）、地面 buff 图标显示 64×64（§3）、`ui_shop_row.png` 新样式与商品行 300 × 16（§4.2）；3.3.0（2026-12-30，IT-003 第 9 轮场景重做）street 改为单张场景整图 `scene_street_01.png`（§4.3）、门重做为 32 × 64 俯视 T1 双开滑门与 `x = exit.x + 28` 位置（§2.6）、旧 street 5 张 tile 与 Props 3 张废止（§4.3、§9）；3.4.0（2026-12-30，IT-003 第 2 轮场景搭建）street 整图拆为基础街景 + 独立楼 / 车道具 18 张（每房间按 `RoomId` 确定性伪随机布局，§4.3）、脚底阴影调整为外圈 `#161d2b` / 内芯 `#10151d` 与缩小范围（§2.3）；3.5.0（2026-12-30，IT-004 S2 设计）界面素材改用方案 1「冷青 · 克制工艺风」：UI 专用 10 色色板（§4.1.1）与四级明度、界面形态语言（§3.1）、界面文字改用 OFL 像素中文字体 Fusion Pixel 12px Proportional zh_hans（§3.2）、12 张界面素材改程序化 PIL 并新增质量断言（§6.2）；12 张画布不变、素材总数仍 482；3.6.0（2026-12-31，IT-006）§4.3 墙带改为参与碰撞（四边 32 px，可行走内区 [32, 928] × [32, 512]，门位不开洞）、street 楼 / 车布局改核心逻辑生成并画面与碰撞同源（含玩家 / Boss 入场点避让区、碰撞取本体尺寸、`boss` 房铺法），素材总数仍 482；3.6.1（2026-12-31，IT-006 S6 返工）§4.3 将基础街景 2 个俯视红绿灯纳入碰撞障碍（street 共 18 项），素材总数仍 482。
- `art/pixel/ART.md`（2026-12-28 废弃的 16 色像素规格）继续留作历史存档，不作为依据；其「俯视 8 向、角色 64 × 64、图块 32 × 32、1 px 描边、PPU 16」的像素网格思路可参考，但其 16 色板、描边色号与旧素材均已被本规格取代。
- 原 `client/Art/Sprites/` 21 张写实旧画布素材（技能 / buff 128 × 128、武器 256 × 128、角色 / 敌人 512 × 512）已于 2026-12-29 按 `docs/design/roguelike-assets.md` 新契约同名同路径重出为像素霓虹画布（另新增 24 张，共 45 张落盘）；代码引用路径不变。
- 既有写实出图记录（seed 3001 / 4403 / 4701 / 4901 / 5201 等）留档于 `docs/evidence/art/` 与 git 历史，不再作为新素材依据。

## 9. 素材清单与验收

- 素材名、路径、画布尺寸、视角、数量以 `docs/design/roguelike-assets.md` 为准（IT-002 起为 0.5.0，IT-003 起为 0.6.0，IT-003 S6 返工起为 0.7.0，IT-003 第 9 轮场景重做起为 0.8.0，IT-003 第 2 轮场景搭建起为 0.9.0，IT-004 S2 设计起为 1.0.0，IT-006 起为 1.0.1，IT-006 S6 返工起为 1.0.2，IT-008 起为 1.1.0，IT-009 起为 2.0.0）。
- 现状（2026-12-31，IT-009，4.0.0）：素材总数 **476 张**（不变）：本轮 Qwen-Image 2512 出图 + 后处理 **455 张**＝原 452 张程序化素材（角色 408 帧 + 商人 4 帧 + 门 4 + 手部武器 3 + 界面 12 + 街道整图 1 + 街道道具 18 + 地铁装饰图块 2）+ 3 张地铁图块重出（`tile_subway_floor_01/02`、`tile_subway_wall_01`）；IT-008 既有 16 张（技能图标 10 + buff 图标 3 + 武器大图 3）不动；street 5 张废止 tile 历史保留；验收预期（§12.1 + `check_art_metrics.py` + `check_art_colors.py` + `art_checks.py`）：`png_files= 476`、`missing_import= 0`、`color_bad= 0`、`ui_quality= 1`、`floor_ok= wall_ok= decor_ok= neon_ok= brightness_ok= 1`、`noise_ok= 1`、`dark_base_ok= 1`、`corner_ok= 12`、`door_semantic_ok= 4`、`shadow_anim_ok= 408`、`merchant_shadow_ok= 4`、`shadow_ok= 412`、`pivot_ok= 412`、`scene_alpha_ok= 1`、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`all_ok= 1`。
- 历史（2026-12-31，IT-008 设计口径）：素材总数 **476 张**（482 → 476，删除 6 张旧固定名兼容别名：`player_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧）；19 张现行素材（技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3）改由 Qwen-Image 2512 管线（§6.1）重出并像素化后处理；street 5 张废止 tile 与其余素材不变；验收预期 `png_files= 476`、`canvas_checked= 476`、`rgba_ok= 476`（见 `docs/design/roguelike-assets.md` §12.1）。
- 历史（2026-12-30，IT-003 场景第 2 轮已落盘）：`client/Art/Sprites/**/*.png` 合计 **482 张**（467 已落盘 + 场景第 2 轮新增 15 张：楼 02–06 5 张 + 车 03–06 4 张 + 车左向 01–06 6 张，已落盘；旧 3 个 Props 同名覆盖不增数）；`Scenes/scene_street_01.png` 已改为不含楼 / 车的基础街景（不增数）；独立道具 18 张（楼 6 + 车 12）；脚底阴影调整重出 408 帧（不增数）；实测 `png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`，AC-A1~A17 全量 PASS（Godot 导入 exit 0，reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）。历史：2026-12-30 第 9 轮场景搭建已落盘 467 张（`png_files= 467`、`missing_import= 0`、`scene_ok= 1`、`door_top_ok= 4`，AC-A1~A16 PASS，证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）；2026-12-29 IT-003 S4 返工后 466 张（AC-A1~A15 PASS，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；2026-12-29 IT-002 S4 已落盘 460 张（`png_files= 460`、`missing_import= 0`、`color_bad= 0`）；2026-12-29 IT-001 交付后 45 张（21 张重出 + Boss 2 张 + 场景图块 10 张 + 界面素材 12 张）。2026-12-30 IT-004 S4 已落盘：12 张界面素材按方案 1 重出（同名同路径、总数仍 482）+ 字体 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf` 与许可文本落盘；实测 `ui_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`（AC-A1~A18 全 PASS，证据 `.cache/evidence/IT-004/acceptance-assets.txt`）。
- IT-002 新增 / 变更（S4 已落盘）：
  - 8 向动画帧 **408 张**：主角 48（idle 8 向 × 2 = 16、walk 8 向 × 4 = 32）；3 种常规敌人 216（每种 idle 16 + walk 32 + hit 24 = 72）；2 个 Boss 144（每只 idle 16 + walk 32 + hit 24 = 72）；
  - 章节主题门 **4 张**（`door_street_closed.png`、`door_street_open.png`、`door_subway_closed.png`、`door_subway_open.png`）；
  - 手部武器小图 **3 张**（`weapon_pistol_hand.png`、`weapon_smg_hand.png`、`weapon_shotgun_hand.png`）；
  - 4 张装饰图块按俯视口径同名重出（`tile_street_decor_01/02`、`tile_subway_decor_01/02`，不增文件数）；
  - 旧固定名 7 张保留为兼容别名（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）。
  - 落盘后（2026-12-29 S4 已落盘）`client/Art/Sprites/**/*.png` 合计 **460 张**（45 既有 + 415 新增：408 动画帧 + 4 门 + 3 手部武器），每张配 `.png.import`（由引擎导入生成，禁止手写 / 手改）。
- IT-003 S6 返工新增 / 变更（3.2.0，已落盘，S4 返工，2026-12-29）：
  - 新增 **6 张**：商人 idle 3 新帧（`merchant_idle_02.png`、`merchant_idle_03.png`、`merchant_idle_04.png`，`merchant_idle_01.png` 为旧固定名 / 第 1 帧，同文件不增）；街道道具 3 张（`prop_street_car_01.png`、`prop_street_car_02.png` 64 × 32；`prop_street_building_01.png` 64 × 64；落盘 `client/Art/Sprites/Props/`）；
  - street 5 张 tile 同名重出（`tile_street_floor_01/02`、`tile_street_wall_01`、`tile_street_decor_01/02`，不增文件数；`art/scripts/draw_tiles_street.py`）；subway 5 张不变；
  - `ui_shop_row.png` 同名重出为新样式（128 × 16，不增文件数；`art/scripts/draw_ui_shop_row.py`）；
  - 商人 idle 动画 4 帧循环（§2.4.1）；地面 buff 点图标显示 64×64（2× 最近邻，§3）；商品行绘制区域 `(panel.x+20, row_y+8, 300, 16)`（§4.2）；
  - 合计 **466 张**（460 + 6）。
- IT-003 第 9 轮场景重做（3.3.0，已落盘，场景搭建，2026-12-30）：
  - 新增 **1 张**：`Scenes/scene_street_01.png`（960 × 540、RGBA、alpha 全 255 不透明、street 场景整图，`art/scripts/draw_scene_street.py`，落盘 `client/Art/Sprites/Scenes/`）；
  - 门 4 张 `door_<theme>_<state>.png` 同名重出为 **32 × 64** 俯视 T1 双开滑门（不增文件数；`art/scripts/draw_doors.py`）；
  - street 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张标记**废止**（历史保留、不再渲染、仍计入总数）；
  - 合计 **467 张**（466 + 1）。
- IT-003 第 2 轮场景搭建（3.4.0，已落盘，场景第 2 轮，2026-12-30）：
  - `Scenes/scene_street_01.png` 改为**基础街景**（移除全部 6 座楼与 6 辆车，门位留墙带，不增文件数）；
  - 独立道具 **18 张**：楼 6（`prop_street_building_01..06.png`，画布 72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104）+ 车 12（`prop_street_car_01..06.png` 右向 + `prop_street_car_01_left..06_left.png` 左向，画布 72×40）；旧 3 张 `prop_street_car_01/02`、`prop_street_building_01` 同名覆盖为新版，新增 15 张；
  - 人物脚底阴影调整（§2.3）：外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`；重出 408 帧（不增文件数）；
  - 合计 **482 张**（467 + 15）。
- IT-004 S2 设计 / S4 已落盘（3.5.0，2026-12-30）：
  - 12 张界面素材（`ui_*`，`client/Art/Sprites/UI/`）画布不变（`128 × 16`、`64 × 8` × 3、`160 × 16`、`96 × 128`、`16 × 16`、`160 × 128`、`128 × 16`、`128 × 96`、`128 × 32` × 2），不增不删，素材总数仍 **482 张**；
  - 新风格 = 方案 1「冷青 · 克制工艺风」（用户 2026-12-30 确认；只含 12 张界面素材 + 四页面，不含图标）：UI 专用 10 色色板（§4.1.1）+ 形态语言（§3.1）+ 程序化 PIL（`art/scripts/draw_ui_*.py`，§6.2）+ 硬边无抗锯齿 + 透明角 1 px 切角（9 张框体类；3 张填充条全不透明）；
  - 界面文字改用像素中文字体 Fusion Pixel 12px Proportional zh_hans（§3.2；OFL-1.1 / MIT，许可文本随附），名义字号按 `docs/design/roguelike-assets.md` §9.3 原值不变；
  - 四页面布局（HUD 槽 / 文字外移、三选一卡片 240×248 与标题居中、商店四段式、结算面板 720×224 与居中）与九宫格 margins 以 `docs/design/roguelike-assets.md` §9.3 为准；
  - 落盘与验收（S4 已完成，2026-12-30）：12 张已重出并执行 `godot --headless --path client --import`（exit 0，reimport 13 步；12 个 `ui_*.png.import` 未变更，新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`）；`docs/design/roguelike-assets.md` §12.1 AC-A1~A18 全 PASS（`ui_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；证据 `.cache/evidence/IT-004/acceptance-assets.txt`。
- 验收（命令见 `docs/design/roguelike-assets.md` §12，IT-002 起改写；证据落 `docs/evidence/art/`）：
  - 8 向 × 帧数齐全：主角 8 向 × (idle 2 + walk 4) = 48；每种常规敌人 8 向 × (idle 2 + walk 4 + hit 3) = 72（3 种 216）；每只 Boss 8 向 × (idle 2 + walk 4 + hit 3) = 72（2 只 144）；合计 408，缺失 0；
  - 画布尺寸：主角 / 常规敌人帧 64 × 64、Boss 帧 128 × 128、门 32 × 64（俯视 T1 双开滑门）、手部武器 16 × 16、图块 32 × 32（subway 现行；street 5 张废止历史）、商人 idle 帧 64 × 64、街道道具楼 72 × 72 / 72 × 104 / 104 × 72 / 104 × 104、车 72 × 40（本体 + 阴影扩展）、场景整图 960 × 540；逐类不匹配 0；
  - 每张 PNG：RGBA、二值 alpha（仅 0 / 255）、非空（不透明像素 > 0）；
  - 色数：动画帧 8–24 色；门 / 手部武器 8–16 色；商人 idle 帧与街道道具 8–24 色；场景整图按 A 配色、硬边像素（不设固定色数上限）；
  - `.import` 配对：`client/Art/Sprites/**/*.png` 与 `.png.import` 成对，`missing_import= 0`；IT-003 第 2 轮场景搭建后 `png_files= 482`（历史：第 9 轮场景重做后 467；S6 返工后 466；IT-002 S4 落盘后 460；S4 落盘前 45）；
  - 旧 AC-A1（规格关键词：`像素`、`64 × 64`、`32 × 32`、`霓虹色板`、`forbidden_old= 0`）口径不变，本版保留全部关键词。
  - 8 向朝向核对（3.1.0）：8 向帧 `<dir>` 与画面朝向一致（`n` = 上、`e` = 右、`s` = 下、`w` = 左，`ne` / `se` / `sw` / `nw` 四对角对应）；核对方式 = S6 录帧 + 抽帧像素 / 构图核对 + 用户看截图确认；发现偏差按 `art/scripts/draw_actors.py` 修正重出；
  - 手部武器贴手（3.1.0）：`_hand_offset` 取 §2.5 表 B，旋转原点取握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`）；idle 帧握把块中心与朝向侧手块中心偏差 0（±0.5 px），walk 帧残差 ≤ 2 px；
  - 受击白闪（3.1.0，3.2.0 近似口径）：近似 body 蒙版（含误差范围）——形态学 + 颜色启发式，排除脚底阴影（阴影 0 覆盖），α 0.35；叠层后对比度 ≥ 5.8、蒙版面积占 opaque 57–77%；允许发光环误覆 ≤8% opaque、body 漏覆 ≤10% body；Boss 与常规敌人腐蚀深度统一 1 圈（e3）；外轮廓保留按容差验收（§2.7）；
  - 场景亮度（3.1.0，S4 已落盘：2026-12-29）：按 §4.3 目标表复测——2 张墙体均值 ≥ 24 且 > 20.3、4 张装饰均值 ≤ 18 且 ≤ 同主题墙均值、装饰霓虹占比 ≤ 20%，「地面最暗 < 墙体 < 角色」成立（实测 `wall_ok= 1`、`decor_ok= 1`、`neon_ok= 1`、`brightness_ok= 1`；墙 24.51 / 24.39，装饰 7.90 / 13.58 / 8.07 / 7.54，地面最大 20.30；证据 `.cache/evidence/IT-003/acceptance-assets.txt`）；S4 返工后复测（2026-12-29）：`floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`；street wall 24.48、subway wall 24.39，street decor 16.44 / 8.08，subway decor 8.07 / 7.54，地板 7.43 / 4.11 / 15.66 / 20.30，层级 20.30 < 24.39 < 25.10；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`；
  - 章节主题门（3.3.0）：4 张 `door_<theme>_<state>.png` 画布 32 × 64，俯视 T1 双开滑门；绘制位置 `x = exit.x + 28`（= 928，占满右墙带 928–959 整段墙厚）、`y = exit.y - 32`（exit (900,270) → 928..959 × 238..301）；透明边 ≤ 1 px、贴 x = 959 外缘；关态红 `#ff3b5c` / 开态绿 `#39ff88`；进入判定仍 RG-4（`doorRadius` 32）；`door_top_ok= 4`（已落盘实测，场景搭建，2026-12-30）；
  - 界面素材（3.1.0）：九宫格 / 三段拉伸按 `docs/design/roguelike-assets.md` §9 margins，端帽 1:1、仅中段拉伸，纹理过滤 Nearest；12 张界面素材接入与验收见该文档 §9 / §12（3.5.0 起按方案 1 重出，验收补充 UI 质量断言见下文「界面素材质量（3.5.0）」条）。
  - 商人 idle 4 帧（3.2.0）：`merchant_idle_01.png`～`merchant_idle_04.png` 齐全（4 帧）、64 × 64、RGBA 二值 alpha、8–24 色、安全边 ≥ 1 px、脚底枢轴 `(32, 52)` 不漂移、4 帧 × 300 ms 循环、缺帧回退 `merchant_idle_01.png`；`merchant_frames= 4`；
  - 街道道具（3.4.0，18 张）：`prop_street_building_01..06.png`（72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104）、`prop_street_car_01..06.png` 与 `prop_street_car_01_left..06_left.png`（72×40）齐全、透明 RGBA、二值 alpha、8–24 色、`.import` 配对；旧 3 张同名覆盖为新版；楼 / 车按 `RoomId` 确定性伪随机布局（6 楼 6 型各 1、6 车 6 型各 1、朝向随机左 / 右；边界 / 间距 / 避让见 §4.3；缺贴图安全跳过）；`props_ok= 18`（已落盘实测，场景第 2 轮，2026-12-30）；
  - street 5 张 tile 重出（3.2.0，3.3.0 起废止为历史文件，不再渲染）：`tile_street_floor_01/02` 无缝且保持地面最暗层；`tile_street_wall_01` 无缝、均值 24.0–25.1；`tile_street_decor_01/02` mean ≤ 18、霓虹 ≤ 20%、透明留空；文件名 / 画布 32 × 32 不变；`art/scripts/draw_tiles_street.py` 可重复执行；
  - `ui_shop_row.png` 新样式（3.2.0）：128 × 16、深色底板 + 霓虹青 1 px 下描边 + 左 4 px 霓虹黄竖条（无粗黄外框）、端帽 左 6 / 右 8；商品行绘制 `(panel.x+20, row_y+8, 300, 16)`、首行 `(240,164,300,16)`、逐行 +66；
  - 地面 buff 点图标显示（3.2.0）：地面 buff 点图标显示尺寸 64×64（32×32 素材 2× 最近邻，§3）。
  - street 基础街景（3.4.0）：`Scenes/scene_street_01.png` 960 × 540、RGBA、alpha 全 255 不透明、配 `.import`；不含 6 座楼与 6 辆车（须为独立道具）；含四边立体底商墙带、人行道 / 路缘、S 弯车道 / 斑马线 / 停止线 / 导向箭头、2 个俯视红绿灯、路灯 / 交通锥 / 井盖 / 排水格栅、墙 / 路缘投影；门位（右墙 x 928..959、y 238..301）留普通墙带不烘焙门；无文字 / UI / 横杠；`scene_ok= 1`（已落盘实测，场景第 2 轮，2026-12-30）；
  - 人物影子（3.4.0）：脚底阴影外圈 `#161d2b` / 内芯 `#10151d`，64 帧范围 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`，枢轴 / 位置不变；408 帧重出、文件名 / 目录不变（已落盘实测，场景第 2 轮，2026-12-30：`anim_total= 408`、`anim_missing= 0`）；
  - 界面素材质量（3.5.0，12 张，S4 已落盘实测 2026-12-30）：逐张唯一 RGB 色数 ≤ 10 且 100% 属于 §4.1.1 十色色板；九宫格 / 三段中段唯一列数 = 1（可无损横拉）；RGBA 二值 alpha；9 张框体类四角 1 px 切角透明、其余不透明，3 张填充条（fill_hp / fill_xp / boss_fill）全不透明；画布按 §9.2 不变，12 张仍计入素材总数 482；`ui_quality= 1`（命令见 `docs/design/roguelike-assets.md` §12.1）；实测 `ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`（证据 `.cache/evidence/IT-004/acceptance-assets.txt`）；
  - 俯视门清点（3.3.0）：4 张 `door_<theme>_<state>.png` 画布 32 × 64、配 `.import`、绘制位置 `x = exit.x + 28`、`y = exit.y - 32`、透明边 ≤ 1 px 贴 x = 959 外缘；`door_top_ok= 4`（已落盘实测，场景搭建，2026-12-30）。
- 核心生成同源与墙带碰撞（3.6.0，IT-006）：street 楼 / 车布局由核心逻辑按 `RoomId` 确定性生成（表现层只读，画面与碰撞同源）、碰撞取本体尺寸（楼 / 车不含右 / 下 8 px 阴影）、入场点避让区（玩家 80×80 / Boss 128×128）；subway 仅四边 32 px 墙带、无楼 / 车；`boss` 房与 `battle` / `elite` / `shop` 同铺法（`room.c1_boss` 6 楼 6 车、`room.c2_boss` 仅墙带）；墙带参与碰撞（四边 32 px，门位不开洞，可行走内区 `[32, 928] × [32, 512]`）；素材总数仍 482；
- 红绿灯碰撞（3.6.1，IT-006 S6 返工）：`scene_street_01.png` 烘焙的 2 个俯视红绿灯在所有 street 房为固定碰撞障碍（subway 无）——北侧绿灯 `(851, 171, 14, 45)`、南侧红灯 `(773, 441, 14, 44)`（可见灯体本体，不含右下硬阴影 / 光晕）；`kind` = `TrafficLight`、TypeIndex 0 北侧绿灯 / 1 南侧红灯、Facing 0 灯头朝南 / 1 灯头朝北；障碍固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯，street 18 项、subway 4 项；表现层不重复绘制（已烘焙在整图）；素材总数仍 482；
- 待确认：`pixel-art-xl` 授权无法确认，已停用并替换为 Qwen-Image 2512（Apache-2.0）+ 像素风 LoRA（§6.1）；见 `docs/design/roguelike-assets.md` §13 Q-1；界面字体 Fusion Pixel 许可已登记（OFL-1.1 / MIT，许可文本随附，§3.2），见该文档 §13 字体许可登记行。
- 状态同步记录：2026-12-29 IT-001 交付后同步现状文字（45 张已落盘、24 个新 `.png.import` 已由 Godot 导入生成、`05-screen` ~ `08-ui-build` 脚本与 `txt2img-sdxl-v3.json` 已落地）；规格、数值与验收命令语义未改。2026-12-29 IT-002 S2 升级至 3.0.0：新增俯视感增强（§2.3）、8 向动画帧（§2.4）、手部武器小图（§2.5）、章节主题门（§2.6）、场景图块布局与层级（§4.3）、程序化 PIL 出图（§6.2）与对应禁止项（§7 #11–#17）；新增素材待 S4 落盘（历史）。2026-12-29 IT-002 S4 落盘后同步现状文字：460 张已落盘（`png_files= 460`、`missing_import= 0`）、AC-A1~A12 实测通过（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）、`color_bad= 0`；4 张 decor 重出走程序化 PIL（`art/scripts/draw_tiles_decor.py`）；规格、数值与验收命令语义未改。2026-12-29 IT-003 S2 升级至 3.1.0：修订手部武器旋转原点与 `_hand_offset` 表（§2.5）、章节主题门绘制偏移（§2.6）、新增受击白闪视觉参数（§2.7）、场景亮度修正目标（§4.3）、界面九宫格 / 三段拉伸例外（§3、§7 #8）与 8 向朝向核对口径（§9）；S4 落盘与实机验收待执行（历史）。2026-12-29 IT-003 S4 落盘与实机验收后同步现状文字：Godot 导入 exit 0（reimport 6 步）；AC-A1~A14 全 PASS（`art_ver_310= 1`、`png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；亮度复测 `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（墙均值 24.51 / 24.39，装饰均值 7.90 / 13.58 / 8.07 / 7.54，地面最大 20.30）；素材仍 460 张；证据 `.cache/evidence/IT-003/acceptance-assets.txt`；规格、数值与验收命令语义未改。2026-12-29 IT-003 S6 返工设计升级至 3.2.0：按用户视觉反馈（背景街景、buff 图标放大、商店行新样式、商人 idle 动画）与 F-01 裁定（接受近似）修订 §2.7 为近似 body 蒙版（含误差范围）、新增 §2.4.1 商人 idle 动画、§4.3 street 5 张 tile 重出与 prop 层（3 张）、§3 buff 图标显示 64×64、§4.2 `ui_shop_row.png` 新样式与商品行 300×16、§5 命名、§6.2 脚本；素材总数 460 → 466（+6：商人 3 新帧 + prop 3 张），待落盘验收。2026-12-29 IT-003 S4 返工落盘后同步现状文字：Godot 导入 exit 0（reimport 13 步，新增 `.import` 6 个：3 个商人帧 + 3 个 Props）；AC-A1~A15 全 PASS（`art_ver_320= 1`、`total_466= 1`、`png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`ui_ver_070= 1`、`ui_refs= 12`、`merchant_frames= 4`、`props_ok= 3`）；亮度复测 `floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（street wall 24.48、subway wall 24.39；street decor 16.44 / 8.08；subway decor 8.07 / 7.54；地板 7.43 / 4.11 / 15.66 / 20.30）；素材 466 张；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`；规格、数值与验收命令语义未改，版本保持 3.2.0。2026-12-30 IT-003 第 9 轮场景重做设计升级至 3.3.0：按用户 2026-12-30 确认的 A 简洁夜城定稿（6 楼 + 6 车 / 6 车型 + S 弯街道 + 2 红绿灯 + 底商立体墙带 + T1 双开滑门）重写 §2.6 门（32 × 64 俯视 T1 双开滑门、`x = exit.x + 28`、`y = exit.y - 32`、透明边 ≤ 1 px 贴 x = 959 外缘）与 §4.3 street 场景（单张 `scene_street_01.png` 960 × 540 整图，`art/scripts/draw_scene_street.py`）；street 旧 5 张 tile 与 Props 3 张废止（历史保留、不再渲染）；subway 仍用 32 × 32 图块；素材总数 466 → 467（+1 `scene_street_01.png`），待落盘验收。2026-12-30 IT-003 场景搭建落盘后同步现状文字：Godot 导入 exit 0（reimport 5 步，新增 `.import` 1 个：`Scenes/scene_street_01.png.import`）；AC-A1~A16 全 PASS（`art_ver_330= 1`、`total_467= 1`、`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`ui_ver_080= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`props_ok= 3`、`scene_ok= 1`、`door_top_ok= 4`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；素材 467 张；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`；规格、数值与验收命令语义未改，版本保持 3.3.0。2026-12-30 IT-003 第 2 轮场景搭建设计升级至 3.4.0：按用户 S6 复看反馈（楼 / 车每房间随机位置 + 人物影子调整）将 street 整图拆为基础街景 + 独立楼 / 车道具 18 张（楼 6 + 车 12，`art/scripts/draw_scene_props.py`，每房间按 `RoomId` 确定性伪随机布局，§4.3）；脚底阴影调整为外圈 `#161d2b` / 内芯 `#10151d`、64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`（§2.3，408 帧重出）；素材总数 467 → 482（+15：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；旧 3 个 Props 同名覆盖不增数），待落盘验收。2026-12-30 IT-003 场景第 2 轮落盘后同步现状文字：Godot 导入 exit 0（reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；既有 `.import` 内容变化 0）；AC-A1~A17 全 PASS（`art_ver_340= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_090= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；素材 482 张；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`；规格、数值与验收命令语义未改，版本保持 3.4.0。2026-12-30 IT-004 S2 设计升级至 3.5.0：新增 §3.1 界面素材形态语言、§3.2 界面文字字体口径、§4.1.1 UI 专用 10 色色板；修订 §4.2 界面素材光照口径（退出 SDXL 渐变）与 §6.2 程序化 PIL / 质量断言、§6.1 SDXL 范围、§7 #22、§9 验收；12 张界面素材画布不变、素材总数仍 482，待 S4 落盘验收。
- 状态同步记录（2026-12-30，IT-004 S4 已落盘）：§3.2 / §4.1.1 / §9 状态文字同步为「已落盘 / 已实现（IT-004 S4，2026-12-30）」并补实测值（Godot 导入 exit 0，reimport 13 步：12 张 `ui_*.png` + `fusion-pixel-12px-proportional-zh_hans.ttf`；12 个 `ui_*.png.import` 未变更，新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`；12 张素材按方案 1 重出、画布不变、素材总数仍 482；字体文件与许可文本已落盘 `client/Fonts/`，`client/main.gd` 以 `FontFile` 加载、`antialiasing = NONE`；实测 `ui_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`，AC-A1~A18 全 PASS，证据 `.cache/evidence/IT-004/acceptance-assets.txt`）；实机验证与截图确认归 S6 QA 视觉录帧（待 S6）；规格、数值、版本号（3.5.0）与验收命令语义未改。

- 状态同步记录（2026-12-30，IT-004 S5 P2 一致性修订）：按 S5 独立 Review F-01 / F-02 修订本规格口径——§3.1 / §6.2 / §7 #22 补透明角例外（9 张框体类四角 1 px 切角透明；3 张填充条 fill_hp / fill_xp / boss_fill 全不透明，AC-A18 要求整宽列向平坦），§6.2 质量断言第 4 条同步注明；§3.1 / §4.1.1 / §6.2 的 XP 段间分隔色由 `#24313f` 改为 `#0a0e14`（与 `docs/design/roguelike-assets.md` §9.3.2 一致）；规格语义、数值、版本号（3.5.0）与验收命令未改。

## 10. 变更记录

| 版本 | 日期 | 变更要点 |
|---|---|---|
| 4.0.0 | 2026-12-31 | IT-009 全素材改 Qwen-Image 2512 出图 + 后处理：§6 改写为「Qwen-Image 2512 管线（全素材 455 张）+ 确定性后处理脚本（`art_postprocess.py` / `build_*_qwen.py`）」，角色 / 敌人 / Boss / 商人走路线③（AI 定稿 14 张存 `docs/evidence/art/IT-009-dinggao/` 仅作造型 / 配色 / 轮廓参考，几何由 `draw_actors.py` / `draw_merchant.py` 重调生成，`_mods` / `compose` / `_hand_offset` 不变）；旧 12 个程序化脚本标注历史；§4.3 地铁深底口径改为宽口径（暗部四色 `#0b0b1a` `#1b1440` `#2a1d5a` `#3a1f6e` ≥ 70% 且中亮紫 `#5c2a8f` ≤ 30%），新增降噪验收 T3 孤立霓虹簇（≤ 2 px）≤ 2 个/张、T4 霓虹簇 ≤ 6 个/张、T5 邻接亮度差 p90 ≤ 20（T1 / T2 仅目标不设硬门禁）、T6-B 深底宽口径，`floor_02` 复看后保留；§2.3 / §2.4.1 商人 4 帧脚底阴影改外圈 `#161d2b` / 内芯 `#10151d`（范围 `(20,48)-(43,54)`）；§2.5 握把块 / 枪口坐标保留；§2.7 白闪复算（60.10–77.00% 等）现行口径仍成立；§7 新增 #23（不得绕过新管线 / 跳过自动检查）；§9 素材总数仍 476（Qwen 出图 455 + IT-008 既有 16 + street 废止 5），验收接入 `art_checks.py` 与 `check_art_metrics.py` 新项；引用同步 `roguelike-assets.md` 2.0.0 |
| 3.7.0 | 2026-12-31 | IT-008 美术遗留与合规收口：§2.3 脚底阴影区间改为闭区间记法（64 帧 x ∈ [20, 43]、y ∈ [48, 54]；Boss x ∈ [40, 87]、y ∈ [96, 110]）；§2.4 旧固定名处置改为 6 张已删除（`player_idle_01.png`、`enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`、`enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`）与 `client/main.gd` 回退移除，`merchant_idle_01.png` 保留为商人动画第 1 帧（非别名）；§6.1 由 SDXL 管线改为 Qwen-Image 2512 管线（`Qwen/Qwen-Image-2512` + `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`，均 Apache-2.0；工作流 `txt2img-qwen-image-2512-v1.json`；重出 19 张：技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3），`pixel-art-xl` 停用（授权无法确认，附 HF / Civitai 两条来源）；§2.2 / §2.4.1 / §3 / §5 / §7 / §9 旧口径同步；素材总数 482 → 476；引用同步 `roguelike-assets.md` 1.1.0 与 `roguelike-core.md` 0.4.2 |
| 3.5.0 | 2026-12-30 | IT-004 S2 设计（方案 1「冷青 · 克制工艺风」，用户 2026-12-30 确认；范围只含 12 张界面素材 + 四页面，不含图标）：§4.1.1 新增 UI 专用 10 色色板（`#0a0e14` `#141b25` `#1d2836` `#24313f` `#4fd6de` `#7d95a8` `#e3c98f` `#e6eef3` `#39ff88` `#ff3b5c`）与四级明度规则（底 / 面 / 描边 / 高光），界面素材退出 SDXL 渐变（§4.1、§4.2）；§3.1 新增界面素材形态语言（1 px 切角、外描边 1 px + 1 px 暗线 + 面 + 内嵌 1 px 细线 inset 4 + L 形角饰 6 px、面板顶 1 px 高光、标题下 2×2 点阵、徽标 16×16 → 2× 最近邻、横幅 1 px 描边 + 8 px 端帽、透明角 1 px 切角统一）；§3.2 新增界面文字字体口径（Fusion Pixel 12px Proportional zh_hans，OFL-1.1 / MIT，`client/Fonts/`，`antialiasing = NONE`，名义字号不变）；§6.2 12 张 UI 素材改程序化 PIL（`art/scripts/draw_ui_*.py`）并新增质量断言（色数 ≤ 10 / 色板命中 / 中段唯一列数 = 1）；§3 画布表 / §6.1 / §7 #22 / §9 同步（12 张画布不变、素材总数仍 482，待 S4 落盘） |
| 3.6.1 | 2026-12-31 | IT-006 S6 返工：§4.3 street 场景 2 个俯视红绿灯纳入碰撞障碍（北侧绿灯 `(851, 171, 14, 45)`、南侧红灯 `(773, 441, 14, 44)`，可见灯体本体不含右下硬阴影 / 光晕，`kind` = `TrafficLight`、TypeIndex 0 / 1、Facing 0 / 1；障碍固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯，street 18 项 / subway 4 项；烘焙在整图不重绘）；§7 #21 增补红绿灯碰撞 / 重绘禁止项；§9 同步（`roguelike-assets.md` 1.0.2、`roguelike-core.md` 0.3.8）；素材总数仍 482 不变 |
| 3.6.0 | 2026-12-31 | IT-006 碰撞层同步：§4.3 street 独立道具层改为「核心逻辑按 `RoomId` 确定性生成、画面与碰撞同源」（表现层只读绘制），碰撞取本体尺寸（不含右 / 下 8 px 阴影），新增玩家入场点 80×80 / Boss 入场点 128×128 避让区，subway 不生成楼 / 车；§4.3 墙体 / 墙带由纯表现改为四边 32 px 墙带参与碰撞（street / subway 全部房间、门位不开洞，可行走内区 `[32, 928] × [32, 512]`），补 `boss` 房铺法（`room.c1_boss` 6 楼 6 车、`room.c2_boss` 仅墙带）；§7 #19 / #21 改写（布局由核心生成、表现层不得重算、碰撞不得用画布尺寸）；§9 同步（`roguelike-assets.md` 1.0.1）；素材总数仍 482 不变 |
| 3.4.0 | 2026-12-30 | IT-003 第 2 轮场景搭建（用户 S6 复看反馈：楼 / 车每房间随机位置 + 人物影子调整）：§4.3 street 整图拆为**基础街景** `scene_street_01.png`（移除 6 楼 / 6 车，门位留墙带）+ **独立道具 18 张**（楼 6：`prop_street_building_01..06.png` 72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104；车 12：`prop_street_car_01..06.png` + `prop_street_car_01_left..06_left.png` 72×40，本体 64×32 + 右 / 下 8 px 阴影扩展；`art/scripts/draw_scene_props.py`；阴影色 `#10151d`）；每房间按 `RoomId` 确定性伪随机布局（楼 6 座 6 型各 1、x ∈ [40, 876]、顶部 y ∈ [44, 64]、间距 ≥ 12 px、底边 + 阴影 ≤ 195；车 6 辆 6 型、x ∈ [72, 720]、y ∈ 208..420、避让斑马线 / 停止线 / 红绿灯 / 门区 x ≥ 740、朝向随机左 / 右；缺贴图安全跳过）；绘制层级更新为基础街景 → 楼 → 车 → 门 → 实体 / 弹幕 / 白闪 → HUD；§2.3 脚底阴影改为外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`（408 帧重出）；§3 / §5 / §6.2 / §7 #11、#20–#21 / §9 素材总数 467 → 482（+15）与验收（`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`、`png_files= 482`）同步 |
| 3.3.0 | 2026-12-30 | IT-003 第 9 轮场景重做（用户 2026-12-30 确认 A 简洁夜城定稿）：§2.6 章节主题门重做为 32 × 64 俯视 T1 双开滑门（两扇 8 px 厚门板 + 中缝 + 拉手凹槽 + 导轨 / 门垛；关态 `#ff3b5c` / 开态 `#39ff88` 状态灯条；主题强调色 street `#4fd6de` / subway `#00f0ff` + `#9d4edd`；绘制位置 `x = exit.x + 28`、`y = exit.y - 32`，透明边 ≤ 1 px 贴 x = 959 外缘；RG-4 不变；旧 64 × 64 正面门口径作废）；§4.3 street 主题改为单张场景整图 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255、`art/scripts/draw_scene_street.py`；A 配色底 `#1c2433` / 墙 `#2a3447` / 强调青 `#4fd6de` / 暖窗 `#e3c98f` / 车灯青 `#4fd6de` / 尾灯 `#c96a6a`；6 座俯视楼、6 车 / 6 车型、S 弯车道 / 斑马线 / 停止线 / 导向箭头、2 红绿灯、人行道 / 路缘、底商立体墙带、右下硬阴影）；street 旧 5 张 tile 与 Props 3 张废止（历史保留、不再渲染）；subway 仍用 32 × 32 图块；§3 画布表 / §5 命名 / §6.2 脚本 / §7 #14–#15、#20 / §9 素材总数 466 → 467（+1）与验收条目同步 |
| 3.2.0 | 2026-12-29 | IT-003 S6 返工（用户视觉反馈 + F-01 处置）：§2.7 受击白闪改为「近似 body 蒙版（含误差范围）」口径（形态学 + 颜色启发式；排除脚底阴影 0 覆盖；蒙版面积占 opaque 57–76%；叠层后对比度 ≥ 5.8；发光环误覆 ≤8% opaque、body 漏覆 ≤10% body；Boss 与常规敌人腐蚀深度统一 1 圈 e3；取消「保留 1 px 外轮廓」绝对口径）；新增 §2.4.1 商人 idle 动画（`merchant_idle_01..04.png`，64 × 64，4 帧 × 300 ms，脚底枢轴 `(32, 52)`，`art/scripts/draw_merchant.py`）；§4.3 street 5 张 tile 同名重出程序化街景（`art/scripts/draw_tiles_street.py`，wall 均值 24.0–25.1、decor mean ≤ 18 / 霓虹 ≤ 20%）+ 道具层 `prop_street_car_01/02`（64 × 32）、`prop_street_building_01`（64 × 64）3 张与摆放规则（`art/scripts/draw_props_street.py`，subway 不摆）；§3 地面 buff 点图标显示 64×64（2× 最近邻）；§4.2 `ui_shop_row.png` 新样式（128 × 16，深色底 + 霓虹青下描边 + 左 4 px 霓虹黄竖条，端帽 左 6 / 右 8）与商品行绘制区域 300 × 16（`art/scripts/draw_ui_shop_row.py`）；§5 命名、§6.2 脚本、§7 #18–#19、§9 素材总数 460 → 466（+6）与验收条目同步 |
| 3.1.0 | 2026-12-29 | IT-003 美术规格修订：手部武器旋转原点改为握把块中心（pistol/smg `(5,10)`、shotgun `(5,9.5)`；原 `(4, 8)` 实为握把块左上像素）与 `_hand_offset` 表 B（8 向 + 缺省，持枪手 = 朝向侧手，walk 残差 ≤ 2 px）（§2.5）；新增受击白闪视觉参数（body 蒙版、排除脚底阴影与 2 圈发光环、α 0.35、保留 1 px 外轮廓、叠层后对比度 ≥ 5.8、蒙版占 opaque 57–76%）（§2.7）；章节主题门绘制改为画布中心对齐 `exit + (4, 0)`，可见门框右缘嵌入右墙 4 px（x 约 876..932），进入判定仍 RG-4（§2.6）；场景亮度修正目标（墙 ≥ 24 且 > 地面最大 20.3、装饰 ≤ 18 且 ≤ 同主题墙、霓虹占比 ≤ 20%，「地面最暗 < 墙体 < 角色」）（§4.3）；界面九宫格 / 三段拉伸列为 §7 #8 例外（§3、§7 #8）；8 向朝向核对口径（§9）；锚点与禁止项 #17 同步 |
| 3.0.0 | 2026-12-29 | IT-002 美术表现优化：俯视感增强与角色帧构图（§2.3，脚底阴影椭圆、脚底中心枢轴、2 头身、亮度层次）；8 向动画帧规格（§2.4，idle 2 / walk 4 / hit 3，主角 48 + 常规敌人 216 + Boss 144 = 408 张，旧固定名保留为兼容别名，商人保持单帧）；手部武器小图 3 张（§2.5，16 × 16，握把锚点 `(4, 8)`，随瞄准最近邻旋转）；章节主题门 4 张（§2.6，64 × 64，`Doors/`，关 = 霓虹红 / 开 = 霓虹绿）；场景图块布局与 z-order（§4.3，30 列 × 17 行裁 4 px、墙体纯表现、4 张 decor 重出）；程序化 PIL 出图路线（§6.2，脚本 `art/scripts/`）；禁止项增补 #11–#17；验收口径更新（§9，460 张） |
| 2.0.0 | 2026-12-29 | IT-001 风格切换：像素霓虹赛博规格取代写实恐怖风（1.0.0 废弃，见 §8） |
| 1.0.0 | 2026-12-28 | 写实恐怖风规格（已废弃） |
