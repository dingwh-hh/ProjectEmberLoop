# 像素霓虹美术规格（ART.md）

状态：已定稿
负责人：本人
适用范围：ProjectEmberLoop 全部 2D 素材（roguelike 玩法素材、角色、敌人、Boss、图标、武器、场景图块、界面素材）
关联设计：`docs/design/roguelike-assets.md`（素材清单契约）、`docs/design/roguelike-core.md`、`docs/design/enemy-hurt.md`
版本：3.0.0

## 1. 风格定位

- 风格：像素霓虹赛博（pixel neon cyberpunk）——原生像素小画布 + 深色底 + 高饱和度的霓虹色（品红 / 青 / 电光紫）+ 发光描边；俯视角 2D 射击。
- 参考气质：《霓虹深渊：无限》式「像素 + 霓虹赛博 + 弹幕光效」的视觉气质（深底高对比、发光弹幕、彩色霓虹场景）；只借鉴风格方法与配色方向，不复制其专有名称、角色 / Boss 造型、剪影、构图、素材与界面字体（见第 7 章）。
- 俯视感参考：《以撒的结合》的俯视表现方法（正上方俯视取景、脚底阴影、Q 版头身比、朝向清晰、墙 / 地面亮度层次）；只借鉴方法，视角保持正上方 90° 垂直俯视（不采用其角色 3/4 斜俯视画法），不复制其角色 / 敌人造型、剪影、配色与素材（§2.3、§7 #4）。
- 目标形态：2D 俯视角（top-down）俯视 8 向；像素画（pixel art），高饱和度的霓虹配色为特征。
- 双章主题：`chapter.1` 街区（`street`，霓虹街区）、`chapter.2` 地铁站（`subway`，霓虹地铁站）；场景图块、章节主题门与 Boss 按章主题出图。
- 写实恐怖风规格（1.0.0）已废弃，见第 8 章。

## 2. 视角与朝向

### 2.1 俯视角

- 角色 / 敌人 / Boss / 商人：统一俯视角（top-down，摄像机在正上方 90° 垂直向下）。画面可见头顶、肩线、躯干遮挡后缩短的腿部，脚尖方向表达朝向。
- 禁止正面平视立绘、3/4 斜俯视、等距（isometric）视角。
- 图标（技能 / buff）：正面图标，不受 8 向约束。
- 武器大图（`weapon_<id>.png`）：侧面视图，枪口朝右、横向摆放；手部武器小图（`weapon_<id>_hand.png`）：侧面视图，枪口朝右，运行时绕握把锚点旋转（§2.5）。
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
- 多向角色帧文件命名：`<asset>_<dir>_<NN>.png`（`<dir>` 为小写方向后缀，`<NN>` 两位帧号，从 01 起）；动画帧完整命名模板见 §2.4；单位置 / 单帧资产（旧固定名兼容别名、商人单帧、图标、图块等）直接使用素材清单契约名（默认朝 S），不带方向后缀。
- 角色、敌人、Boss、商人的方向命名与朝向口径一致。

### 2.3 俯视感增强与角色帧构图

- 参考《以撒的结合》的俯视表现方法：正上方俯视取景 + 脚底阴影 + Q 版头身比 + 朝向清晰 + 墙 / 地面亮度层次；只借鉴方法，视角保持正上方 90° 垂直向下（不采用 3/4 斜俯视），像素霓虹风格与色板（§4）不变。
- 角色 / 敌人 / Boss 每帧构图规则（全部 8 向 × 全部状态帧适用，写死）：

| 构图项 | 64 × 64（主角 / 常规敌人） | 128 × 128（Boss） |
|---|---|---|
| 脚底中心枢轴（pivot） | `(32, 52)` | `(64, 104)` |
| 脚底阴影椭圆 | 中心 = 枢轴；宽 28 px × 高 8 px（x ∈ [18, 46)、y ∈ [48, 56)） | 中心 = 枢轴；宽 56 px × 高 16 px（x ∈ [36, 92)、y ∈ [96, 112)） |
| 阴影样式 | 实心 `#0b0b1a`，可加 1 px `#1b1440` 内圈；二值 alpha，禁止半透明 / 柔边 / 渐变 | 同左 |
| 主体垂直范围 | y ∈ [8, 52)（高 44 px） | y ∈ [16, 104)（高 88 px） |
| 头身比（Q 版 2 头身） | 头 y ∈ [8, 30)（高 22 px、宽 22–26 px）；躯干 + 腿脚 y ∈ [30, 52)（高 22 px） | 头 y ∈ [16, 60)（高 44 px、宽 44–52 px）；躯干 + 腿脚 y ∈ [60, 104)（高 44 px） |
| 可见部位 | 90° 俯视：可见头顶（椭圆 / 圆形发顶 / 帽顶）与肩线（躯干上缘）；脚部仅露脚底前端 2–4 px 鞋尖；不画正面平视五官 | 同左（按 2 倍尺度） |
| 朝向表达 | 8 向每向独立帧：朝向侧头部 / 肩部 / 持械侧前伸 1–2 px；背面（N）只画后脑与背部、不画面部；禁止镜像 / 旋转复用其他方向帧 | 同左 |
| 轮廓发光 | 主体外轮廓 1 px 主强调色 + 1 px 同色暗一档外晕（§4.2），总外扩 ≤ 2 px；阴影椭圆不加发光描边、不被发光覆盖；四边至少留 1 px 安全边 | 同左 |

- 亮度层次（由暗到亮，全场景统一）：地面图块（最暗，`#0b0b1a` / `#1b1440` 为主）< 墙体图块（次暗，`#1b1440` / `#3a1f6e` 为主 + 霓虹灯带）< 角色 / 敌人 / 商人 < 弹幕 / 门框高亮 / 受击白闪；装饰图块亮度不高于墙体，不得抢主体可读性。
- 帧间一致性：同一对象全部方向 / 状态帧共用同一脚底中心枢轴与同一调色板；帧间枢轴不得漂移；idle / walk 仅做 1–2 px 起伏与摆臂，不得整体位移。
- 对应禁止项：§7 #11–#13。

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
- 旧固定名处置（写死）：保留为**兼容别名**，留在 `client/Art/Sprites/` 根目录，不改名、不删除，**不作为渲染主路径**（新表现层一律按 `_<dir>_<NN>` 加载，仅在文件缺失时回退旧名）：

| 旧固定名（兼容别名） | 等价新名（语义） | 说明 |
|---|---|---|
| `player_idle_01.png` | `player_idle_s_01.png` | 默认朝 S 待机第 01 帧 |
| `enemy_<x>_hit_01.png` | `enemy_<x>_hit_s_01.png` | 默认朝 S 受击第 01 帧 |
| `enemy_boss_c<n>_hit_01.png` | `enemy_boss_c<n>_hit_s_01.png` | 默认朝 S 受击第 01 帧 |
| `merchant_idle_01.png` | —（商人单帧，非 8 向） | 默认朝 S 待机单帧 |

- 商人：本轮不参与 8 向动画，保持现有 `merchant_idle_01.png` 单帧（64 × 64，朝 S）；不新增商人帧。
- 色数：动画帧（新出）每帧 8–24 色（不含透明像素，含发光色阶；同一对象共用固定调色板）；旧固定名兼容别名文件保持现状、不重绘。
- 8 向要求：每方向独立帧（禁止镜像 / 旋转 / 缩放复用）；同一对象同一状态的 8 向帧共用同一脚底中心枢轴、同一头身比与调色板；`<dir>` 为面朝方向（S = 面朝画面下方），帧内朝向须与 `<dir>` 一致。

### 2.5 手部武器小图

- 新增 3 张：`weapon_pistol_hand.png`、`weapon_smg_hand.png`、`weapon_shotgun_hand.png`（`weapon_<id>_hand.png`，`<id>` ∈ {pistol, smg, shotgun}），落盘 `client/Art/Sprites/`（与现有 `weapon_<id>.png` 同目录）。
- 画布：16 × 16，透明 RGBA，二值 alpha，四周 1 px 安全边；1 像素 = 1 画布像素。
- 朝向：侧面视图，枪口朝右（+X）；0° = 枪口朝 +X（东）。
- 握把锚点（写死）：`(4, 8)`（16 × 16 画布内 0 起坐标，握把中心）；枪口端 `(14, 8)`；枪身约 14 × 5–6 px（相对 64 × 64 主角为「手掌大小」）。
- 色数：8–16 色（不含透明）；按 §4.1 色板取色，主色青系（玩家 / 友方）+ 1 辅色，遵守 §4.2「1 主发光 + 1 辅」。
- 运行时绘制口径（写死）：
  - 握把锚点 `(4, 8)` 对齐主角手部挂点（手部挂点由表现层按主角当前朝向帧取手部位置，须保证武器贴手、不悬空）；
  - 武器绕握把锚点 `(4, 8)` 旋转，旋转角 = 自动瞄准方向角（0° = 朝右）；旋转绘制采用**最近邻采样**，允许旋转后出现像素阶梯角（像素角），禁止线性过滤 / 抗锯齿 / 平滑插值；
  - 旋转后绘制范围可超出 16 × 16 画布（按变换矩阵绘制），但不得裁切枪身。
- 原 64 × 32 `weapon_<id>.png`（3 张）保留不动，用于商店 / 界面 / 大图展示；手部小图不替代大图；表现层手部渲染主路径为 `weapon_<id>_hand.png`（缺失时回退 `weapon_<id>.png`）。

### 2.6 章节主题门

- 新增 4 张：`door_<theme>_<state>.png`，`<theme>` ∈ {street, subway}，`<state>` ∈ {closed, open}：`door_street_closed.png`、`door_street_open.png`、`door_subway_closed.png`、`door_subway_open.png`；落盘 `client/Art/Sprites/Doors/`（不得放 `Tiles/`：门不是无缝图块，且 `Tiles/` 参与无缝检查与 32 × 32 计数）。
- 画布：64 × 64（2 × 2 图块），透明 RGBA，二值 alpha，四周 1 px 安全边；正上方 90° 俯视；色数 8–16 色（不含透明）。
- 门型与主题差异（写死）：
  - `street`（街区）：卷帘门 / 铁栅门样式；门框装饰主色 = 街区主题色 霓虹品红 `#ff2e97` + 霓虹青 `#00f0ff`；
  - `subway`（地铁站）：屏蔽门 / 闸机门样式；门框装饰主色 = 地铁主题色 霓虹青 `#00f0ff` + 电光紫 `#9d4edd`。
- 开 / 关两态（写死，语义色按 §4.1）：
  - 关态 `closed`：门框 + 深色门板（`#0b0b1a` / `#1b1440`）+ 霓虹红 `#ff3b5c` 门框内缘 / 警示条 / 能量屏障；门洞封闭；
  - 开态 `open`：门框 + 门板收起（门洞露出地面 / 深底）+ 霓虹绿 `#39ff88` 门框内缘 / 光带；门洞开启；
  - 两态同尺寸、同门框结构（像素对齐），仅门板与状态语义色变化，支持运行时原地切换。
- 嵌入房间出口的表现口径（写死）：
  - 门贴图中心对齐 `rooms[].exit`（当前 9 间房全部 `{x: 900, y: 270}`，位于右侧墙中段）；门按「右墙（东侧）门」绘制：门框竖直嵌入右侧墙体（右墙 x 928–959），门洞开口朝西（朝房间内）；
  - `DoorOpen = false` 绘制 `door_<theme>_closed.png`，`DoorOpen = true` 绘制 `door_<theme>_open.png`；主题按当前章节取 `street` / `subway`；`shop` 房默认开启 → 直接画 `open`；
  - 进入判定仍按 RG-4（玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius`，32 px），门素材不改变逻辑规则与数值；
  - 若后续 `rooms[].exit` 改到其他墙边，表现层按出口所在墙对门贴图做 90° 整数倍旋转（最近邻）；本轮只要求右墙；
  - 画面取消 EXIT / next 等出口文字，出口只由章节主题门素材表达（§7 #5、#16）。

## 3. 画布与像素网格（单位 px）

| 类别 | 画布尺寸 | 背景 | 说明 |
|---|---|---|---|
| 主角 / 商人 / 常规敌人单帧（含旧固定名兼容别名） | 64 × 64 | 透明（RGBA） | 原生像素画布；1 像素 = 1 画布像素 |
| Boss 敌人单帧（`enemy.boss_c1` / `enemy.boss_c2`） | 128 × 128 | 透明（RGBA） | 独立 Boss 类目；常规敌人画布的 2 × 2 倍面积（像素密度不变），便于表现体型与阶段特征 |
| 主角 / 常规敌人动画帧（8 向 × idle / walk / hit） | 64 × 64 | 透明（RGBA） | 每方向每帧独立文件；脚底中心枢轴 `(32, 52)`（§2.3、§2.4） |
| Boss 动画帧（8 向 × idle / walk / hit） | 128 × 128 | 透明（RGBA） | 每方向每帧独立文件；脚底中心枢轴 `(64, 104)`（§2.3、§2.4） |
| 场景图块（地面 / 墙体 / 装饰） | 32 × 32 | 透明（RGBA） | 地面 / 墙体可无缝平铺；装饰可含透明留空 |
| 技能图标 / buff 图标 | 32 × 32 | 透明（RGBA） | 正面图标居中，四周至少留 2 px 安全边 |
| 武器贴图（大图，`weapon_<id>.png`） | 64 × 32 | 透明（RGBA） | 侧面，枪口朝右；商店 / 界面 / 大图展示用，保留 |
| 武器手部小图（`weapon_<id>_hand.png`） | 16 × 16 | 透明（RGBA） | 侧面，枪口朝右；握把锚点 `(4, 8)`（§2.5） |
| 章节主题门（`door_<theme>_closed.png` / `door_<theme>_open.png`） | 64 × 64 | 透明（RGBA） | 正上方 90° 俯视；门框 + 门板；贴图中心对齐 `rooms[].exit`（§2.6） |
| 界面素材 | 16 × 16 至 160 × 128（边长为 8 的整数倍，逐项见 `docs/design/roguelike-assets.md` §9） | 透明（RGBA） | 正面；只出底板 / 边框 / 徽标，不含文字 |

- 网格基准：场景图块 32 × 32 为最小基准单元；常规角色 / 敌人 64 × 64（2 × 2 图块）、Boss 128 × 128（4 × 4 图块）、章节主题门 64 × 64（2 × 2 图块）、武器大图 64 × 32（2 × 1 图块）、手部武器小图 16 × 16（0.5 × 0.5 图块，手掌大小）、图标 32 × 32（1 × 1 图块）；界面素材按 8 px 网格取整。
- 像素网格：交付画布即原生像素画布，1 像素 = 1 画布像素；不得在交付图内做抗锯齿、半透明柔边、非整数倍重采样。
- 色数：不强制固定色数（不做 16 色硬量化），按第 4 章霓虹色板方向取色；单张素材建议 8–24 色（含发光色阶）；其中动画帧 8–24 色、章节主题门与手部武器小图 8–16 色（不含透明像素）。
- 枢轴与锚点（写死）：
  - 脚底中心枢轴：64 × 64 角色 / 敌人帧 `(32, 52)`；128 × 128 Boss 帧 `(64, 104)`；同对象全部方向 / 状态帧共用（§2.3）。
  - 握把锚点：手部武器小图 `(4, 8)`；枪口端 `(14, 8)`；0° = 朝右（§2.5）。
  - 门锚点：门贴图中心 `(32, 32)` 对齐 `rooms[].exit`（§2.6）。
- 出图 → 交付：SDXL 管线（图块 / 图标 / 界面素材，§6.1）与程序化 PIL 绘制（角色 / 敌人 / Boss 帧、章节主题门、手部武器小图，§6.2）两条路线。
- 显示放大：引擎按整数倍最近邻放大显示（纹理过滤设为 Nearest）；禁止线性过滤与非整数倍缩放导致糊边（程序侧绘制尺寸与过滤配置在表现层实现轮次调整）。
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
| 霓虹红（危险 / 敌人 / 失败 / 门关闭） | `#ff3b5c` |
| 冷白高光 | `#e8f6ff` |

- 配比：深底与暗部约 60–70%，霓虹主色约 20–30%，冷白高光与亮色强调 ≤ 10%；整体高对比、高饱和度。
- 语义色固定：玩家 / 友方 = 霓虹青；敌人 = 霓虹品红 / 霓虹红；Boss = 电光紫；治疗 / 成功 / 门开启 = 霓虹绿；门关闭 = 霓虹红；金币 / 高亮 = 霓虹黄；失败 / 危险 = 霓虹红。同一语义跨素材不得换色。
- 门语义色（写死）：关态门框内缘 / 警示条 / 能量屏障 = 霓虹红 `#ff3b5c`；开态门框内缘 / 光带 = 霓虹绿 `#39ff88`；门框装饰色按章主题：`street` = 霓虹品红 + 霓虹青，`subway` = 霓虹青 + 电光紫（§2.6）。
- 章主题色：`street` 以品红 + 青为主；`subway` 以青 + 电光紫为主；两章共用同一色板，只调主色配比。

### 4.2 光照与发光

- 统一顶光 + 自发光（emissive）：主体外轮廓 1 px 发光描边（主强调色），发光用硬边色阶表达（亮色 1 px + 同色暗一档外晕 1 px），不用大面积柔和渐变。
- 每个主体只允许 1 个主发光色 + 1 个辅色；发光描边不得溢出画布边界（至少留 1 px 安全边）。
- 场景图块以深底 + 霓虹线条 / 灯带为主，墙体与装饰带自发光边缘；地面图块亮度低于角色与弹幕，保证可读性。
- 脚底阴影椭圆不加发光描边，也不被主体发光覆盖（§2.3）；全场景亮度层次见 §2.3 与 §4.3。
- 界面素材：深色底板 + 霓虹描边（品红 / 青），高亮态用霓虹黄；不用写实材质与摄影级光影。

### 4.3 场景图块使用与布局口径

- 房间视口 960 × 540（`shared/data/combat.json` `map.width` / `map.height`）；图块 32 × 32；网格左上角对齐，铺 **30 列 × 17 行**（960 × 544），第 17 行（最底行）底部裁掉 4 px（可见 28 px），可见总高 32 + 480 + 28 = 540。
- 行列分配（写死）：

| 区域 | 行 / 列 | 图块 |
|---|---|---|
| 顶墙 | 第 0 行（y 0–31），30 格 | `tile_<theme>_wall_01` |
| 底墙 | 第 16 行（y 512–543，可见 y 512–539 共 28 px），30 格 | `tile_<theme>_wall_01`（底部 4 px 被视口裁掉） |
| 左墙 | 第 0 列（x 0–31），第 1–15 行 | `tile_<theme>_wall_01` |
| 右墙 | 第 29 列（x 928–959），第 1–15 行 | `tile_<theme>_wall_01` |
| 内区地面 | 第 1–28 列 × 第 1–15 行（28 列 × 15 行 = 896 × 480 px，x 32–927、y 32–511） | `tile_<theme>_floor_01` 铺满；`tile_<theme>_floor_02` 变体按 `RoomId` 种子稀疏替换（每 8–10 格 1 格，≤ 内区 15%） |
| 装饰 | 内区地面之上，每间 4–8 处 | `tile_<theme>_decor_01/02`；位置按 `RoomId` 确定性选点（纯表现，不参与玩法随机）；不压门 / 商人 / buff 点 / 出口；不占墙体行 / 列 |

- 墙体围合与逻辑边界（写死）：
  - 墙体为**纯表现**：占四边 32 px 边带（顶 1 行、底 1 行可见 28 px、左右各 1 列），围合出内区 896 × 480；**逻辑可行走区域不变**——仍为整张 960 × 540 地图（Core 无墙体碰撞，玩家 / 敌人 clamp 到 [0, 960] × [0, 540]）；不得为墙体新增碰撞或缩小可行走区域。
  - 实体与弹幕绘制在墙体之上：玩家 / 敌人 / Boss 贴边时允许与墙体叠压，墙体不得遮挡实体与弹幕。
- 绘制层级（z-order，由底到顶，写死）：
  1. 地面图块（`floor_01` + `floor_02` 变体）
  2. 装饰图块（`decor_01/02`）
  3. 墙体图块（`wall_01`）
  4. 章节主题门（`door_<theme>_closed|open.png`，中心对齐 `rooms[].exit`）
  5. 脚底阴影椭圆（角色 / 敌人 / Boss）
  6. 角色 / 敌人 / Boss（可按脚底 y 排序，表现层自定）
  7. 手部武器（随主角，绕握把锚点旋转）
  8. 弹幕（玩家 / 敌方子弹）
  9. 受击白闪叠层 / 特效
  10. HUD 与界面
- 亮度：地面最暗 < 墙体 < 角色 / 敌人 / 商人 < 弹幕 / 门框高亮 / 受击白闪（§2.3）；地面图块以 `#0b0b1a` / `#1b1440` 为主（≥ 70% 像素），霓虹线条 ≤ 20%。
- 主题组合（写死，禁止跨主题混用）：

| 章节 | theme | 地面 | 墙体 | 装饰 | 门 | 主色配比 |
|---|---|---|---|---|---|---|
| `chapter.1` 街区 | `street` | `tile_street_floor_01/02` | `tile_street_wall_01` | `tile_street_decor_01/02` | `door_street_closed/open.png` | 霓虹品红 + 霓虹青 |
| `chapter.2` 地铁站 | `subway` | `tile_subway_floor_01/02` | `tile_subway_wall_01` | `tile_subway_decor_01/02` | `door_subway_closed/open.png` | 霓虹青 + 电光紫 |

- 房间类型不改变铺法：`battle` / `elite` / `shop` 同主题同一套图块与门；`shop` 门默认开启（画 `open`）。
- 装饰图块重出（本轮）：`tile_street_decor_01/02`、`tile_subway_decor_01/02` 4 张按俯视（正上方 90°）口径同名同路径重出（32 × 32，可含透明留空，不要求无缝；色数与同主题 floor / wall 同一调色板，8–24 色）；原 Q-3 视角偏差随之关闭（契约 §13 同步）。
- 房间背景不得再用纯色矩形黑屏；视口内四边墙 + 内区地面 + 装饰必须铺满。

## 5. 命名规则

- 全小写 ASCII，`snake_case`，仅允许 `[a-z0-9_]`；禁止空格、中文、大写字母。
- 文件名格式：`<类别>_<标识>[_<状态>][_<方向>][_<NN>].png`；帧号 `NN` 为两位数字，从 01 起。
- 各类资产名以 `docs/design/roguelike-assets.md` 为准：

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人 | `merchant_idle_01.png` | 固定名（单帧，非 8 向） | `client/Art/Sprites/` |
| 主角（动画帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `player_walk_ne_03.png` | `client/Art/Sprites/Player/` |
| 主角（旧固定名） | `player_idle_01.png` | 兼容别名（= 朝 S 待机 01 帧） | `client/Art/Sprites/` |
| 武器（大图） | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 武器（手部小图） | `weapon_<id>_hand.png` | `weapon_pistol_hand.png` | `client/Art/Sprites/` |
| 敌人（动画帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_b_walk_sw_04.png` | `client/Art/Sprites/Enemies/` |
| 敌人（旧固定名） | `enemy_<x>_hit_01.png` | 兼容别名（= 朝 S 受击 01 帧） | `client/Art/Sprites/` |
| Boss 敌人（动画帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_boss_c1_idle_e_01.png` | `client/Art/Sprites/Boss/` |
| Boss 敌人（旧固定名） | `enemy_boss_c<n>_hit_01.png` | 兼容别名（= 朝 S 受击 01 帧） | `client/Art/Sprites/` |
| 章节主题门 | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}） | `door_street_closed.png` | `client/Art/Sprites/Doors/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png` | `tile_street_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）；手部武器小图 `weapon_<id>_hand.png` 的 `<id>` 同（pistol / smg / shotgun）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_*` / `enemy_boss_c2_*`。
- `<theme>` ∈ {`street`, `subway`}（`chapter.1` 街区、`chapter.2` 地铁站）；`<kind>` ∈ {`floor`, `wall`, `decor`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}（§2.2）；动画 `<state>` ∈ {`idle`, `walk`, `hit`}，门 `<state>` ∈ {`closed`, `open`}。
- 帧号范围：idle `01–02`（2 帧）、walk `01–04`（4 帧）、hit `01–03`（3 帧）。
- 兼容别名：`player_idle_01.png`、`merchant_idle_01.png`、`enemy_<x>_hit_01.png`、`enemy_boss_c<n>_hit_01.png` 为旧固定名兼容别名（默认朝 S，§2.4），保留不删、不作为渲染主路径。
- `<page>` ∈ {`hud`, `choice`, `shop`, `end`}；`<element>` 见 `docs/design/roguelike-assets.md` §9。
- `.import` 配对：每个素材必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写或手改）；不得只放 png 不放 `.import`。

## 6. 出图规范

出图分两条路线：SDXL 管线（`art-pipeline/`，ComfyUI + SDXL）用于图块 / 图标 / 界面素材；程序化 PIL 绘制（`art/scripts/`）用于角色 / 敌人 / Boss 动画帧、章节主题门、手部武器小图、4 张装饰图块重出。

### 6.1 SDXL 管线（图块 / 图标 / 界面素材）

- 管线：`art-pipeline/`（ComfyUI + SDXL）；说明见 `art-pipeline/README.md`；在 `art-pipeline/workflows/txt2img-sdxl-v2.json`（ControlNet 俯视姿势）基础上已按工作流命名规则升版为 `txt2img-sdxl-v3.json`（改提示词 / 参数必须升版本，旧文件保留）。
- **必须启用像素 LoRA**：`pixel-art-xl.safetensors`（`LoraLoader` 节点 10，`strength_model` / `strength_clip` 0.6–0.9，起点 0.9）；该 LoRA 许可证待确认，见 `docs/design/roguelike-assets.md` §13。
- 正向提示词模板（示意）：
  - 角色 / 敌人 / Boss（仅作历史参考；IT-002 起角色 / 敌人 / Boss 帧改用 §6.2 程序化 PIL 绘制）：`pixel art sprite, neon cyberpunk, top-down view from directly above, single character, full body, centered, isolated on plain white background, dark outfit with glowing neon accents, magenta cyan electric purple rim light, glowing outline, limited palette, hard edges, no anti-aliasing, crisp pixels`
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
  4. 图块：先出无缝平铺纹理，再裁 32 × 32 并做 2 × 2 拼接无缝检查；4 张装饰图块重出采用 §6.2 程序化 PIL 绘制（`art/scripts/draw_tiles_decor.py`，32 × 32、俯视 90°、8–24 色）；
  5. 多 seed 择优：每张至少对比 4 个 seed，记录 seed 与来源文件名（写入 `docs/evidence/art/` 或交接记录）。

### 6.2 程序化 PIL 绘制（角色 / 敌人 / Boss / 门 / 手部武器 / 装饰图块）

- 路线：Python + PIL / numpy 程序化绘制（沿用 IT-001 的 `draw.py` 范式：形状函数 + 固定调色板 + 1 px 发光描边 + 留边断言）；因 SDXL + pixel-art-xl 无法稳定产出 90° 俯视角色（IT-001 已实测），角色 / 敌人 / Boss 的 8 向多帧、章节主题门、手部武器小图一律走本路线。
- 脚本落盘：`art/scripts/`（仓库内，纳入版本管理）；建议脚本：
  - `art/scripts/draw_actors.py`：主角 / 常规敌人 / Boss 全部 8 向 × idle / walk / hit 帧（408 张）；
  - `art/scripts/draw_doors.py`：章节主题门 4 张；
  - `art/scripts/draw_weapon_hand.py`：手部武器小图 3 张；
  - `art/scripts/draw_tiles_decor.py`：4 张装饰图块重出（32 × 32、俯视 90°、8–24 色）。
  - 脚本名可按实现调整，目录固定 `art/scripts/`；脚本须可重复执行（同输入同输出）。
- 生成要求（写死）：
  - 画布尺寸按 §3；RGBA 二值 alpha（alpha 仅 0 / 255）；无抗锯齿、无半透明柔边；四边 ≥ 1 px 安全边；
  - 色数：动画帧 8–24 色；章节主题门与手部武器小图 8–16 色（不含透明像素）；
  - 命名与目录按 §5；枢轴 / 锚点按 §3（角色帧脚底中心 `(32, 52)` / `(64, 104)`、手部武器握把 `(4, 8)`、门中心 `(32, 32)`）；
  - 角色 / 敌人 / Boss 帧按 §2.3 构图规则与 §2.4 帧数生成（8 向逐向绘制，禁止镜像 / 旋转复用）；
  - 门按 §2.6 两态与主题色生成；手部武器小图按 §2.5 画布、朝向与握把锚点生成。
- 落盘与导入：生成后统一执行 `godot --headless --path client --import` 生成 `.png.import`（禁止手写 / 手改）；新增素材须先在 `docs/design/roguelike-assets.md` 登记。
- 验收：见 §9（8 向 × 帧数齐全、RGBA 二值 alpha、非空、画布尺寸、`.import` 配对）。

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
| 8 | 非整数倍缩放、线性过滤糊边；图块不可平铺或含透视 |
| 9 | 大写 / 空格 / 中文 / 通配命名；只放 png 不放配对 `.import`；手改 `.import` |
| 10 | 色板语义错乱（玩家 / 敌人 / Boss / 治疗 / 金币 / 危险 / 门语义色混用）；单图发光色超过 1 主 + 1 辅 |
| 11 | 角色 / 敌人 / Boss 帧缺脚底阴影、阴影用半透明 / 柔边 / 渐变、阴影偏离脚底枢轴；主体漂浮或脚底悬空 |
| 12 | 8 向动画用镜像 / 旋转 / 缩放复用其他方向帧；帧间枢轴漂移；帧内朝向与 `<dir>` 不符 |
| 13 | 角色 / 敌人 / Boss 帧画成正面平视或 3/4 斜俯视（须 90° 俯视：可见头顶 + 肩线，脚底朝下） |
| 14 | 地面比角色 / 弹幕亮、装饰抢主体、亮度层次颠倒；房间背景用纯色黑屏代替图块铺满 |
| 15 | 门语义色错误（关态非霓虹红 / 开态非霓虹绿）、两态尺寸 / 门框不一致；门放 `Tiles/` 或参与无缝平铺；跨主题混用图块 / 门 |
| 16 | 画面出现 EXIT / next 等出口文字（出口只用章节主题门素材表达） |
| 17 | 手部武器小图旋转用线性过滤 / 抗锯齿 / 平滑插值；握把锚点偏离 `(4, 8)`；武器不贴手（悬空）；用 64 × 32 大图代替手部小图渲染 |

## 8. 废弃说明（旧写实规格）

- 写实恐怖风规格（1.0.0，2026-12-28 定稿）于 2026-12-29 废弃（IT-001 风格切换，用户拍板）；本文件 2.0.0 起为像素霓虹赛博规格，是唯一现行美术规格；3.0.0（2026-12-29，IT-002）在 2.0.0 基础上新增俯视感增强、8 向动画帧、手部武器小图、章节主题门与场景布局口径，2.0.0 的色板、像素网格、禁止项等仍有效。
- `art/pixel/ART.md`（2026-12-28 废弃的 16 色像素规格）继续留作历史存档，不作为依据；其「俯视 8 向、角色 64 × 64、图块 32 × 32、1 px 描边、PPU 16」的像素网格思路可参考，但其 16 色板、描边色号与旧素材均已被本规格取代。
- 原 `client/Art/Sprites/` 21 张写实旧画布素材（技能 / buff 128 × 128、武器 256 × 128、角色 / 敌人 512 × 512）已于 2026-12-29 按 `docs/design/roguelike-assets.md` 新契约同名同路径重出为像素霓虹画布（另新增 24 张，共 45 张落盘）；代码引用路径不变。
- 既有写实出图记录（seed 3001 / 4403 / 4701 / 4901 / 5201 等）留档于 `docs/evidence/art/` 与 git 历史，不再作为新素材依据。

## 9. 素材清单与验收

- 素材名、路径、画布尺寸、视角、数量以 `docs/design/roguelike-assets.md` 为准（IT-002 起为 0.5.0）。
- 现状（2026-12-29 IT-002 S4 落盘后）：`client/Art/Sprites/**/*.png` 共 **460 张**已落盘，`png_files= 460`、`missing_import= 0`；AC-A1~A12 实测通过（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）、`color_bad= 0`（415 张色数检查）。历史：2026-12-29 IT-001 交付后为 45 张（21 张重出 + Boss 2 张 + 场景图块 10 张 + 界面素材 12 张）。
- IT-002 新增 / 变更（S4 已落盘）：
  - 8 向动画帧 **408 张**：主角 48（idle 8 向 × 2 = 16、walk 8 向 × 4 = 32）；3 种常规敌人 216（每种 idle 16 + walk 32 + hit 24 = 72）；2 个 Boss 144（每只 idle 16 + walk 32 + hit 24 = 72）；
  - 章节主题门 **4 张**（`door_street_closed.png`、`door_street_open.png`、`door_subway_closed.png`、`door_subway_open.png`）；
  - 手部武器小图 **3 张**（`weapon_pistol_hand.png`、`weapon_smg_hand.png`、`weapon_shotgun_hand.png`）；
  - 4 张装饰图块按俯视口径同名重出（`tile_street_decor_01/02`、`tile_subway_decor_01/02`，不增文件数）；
  - 旧固定名 7 张保留为兼容别名（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）。
  - 落盘后（2026-12-29 S4 已落盘）`client/Art/Sprites/**/*.png` 合计 **460 张**（45 既有 + 415 新增：408 动画帧 + 4 门 + 3 手部武器），每张配 `.png.import`（由引擎导入生成，禁止手写 / 手改）。
- 验收（命令见 `docs/design/roguelike-assets.md` §12，IT-002 起改写；证据落 `docs/evidence/art/`）：
  - 8 向 × 帧数齐全：主角 8 向 × (idle 2 + walk 4) = 48；每种常规敌人 8 向 × (idle 2 + walk 4 + hit 3) = 72（3 种 216）；每只 Boss 8 向 × (idle 2 + walk 4 + hit 3) = 72（2 只 144）；合计 408，缺失 0；
  - 画布尺寸：主角 / 常规敌人帧 64 × 64、Boss 帧 128 × 128、门 64 × 64、手部武器 16 × 16、图块 32 × 32；逐类不匹配 0；
  - 每张 PNG：RGBA、二值 alpha（仅 0 / 255）、非空（不透明像素 > 0）；
  - 色数：动画帧 8–24 色；门 / 手部武器 8–16 色；
  - `.import` 配对：`client/Art/Sprites/**/*.png` 与 `.png.import` 成对，`missing_import= 0`；IT-002 落盘后 `png_files= 460`（历史：S4 落盘前为 45）；
  - 旧 AC-A1（规格关键词：`像素`、`64 × 64`、`32 × 32`、`霓虹色板`、`forbidden_old= 0`）口径不变，本版保留全部关键词。
- 待确认：pixel-art-xl 许可证待确认，见 `docs/design/roguelike-assets.md` §13。
- 状态同步记录：2026-12-29 IT-001 交付后同步现状文字（45 张已落盘、24 个新 `.png.import` 已由 Godot 导入生成、`05-screen` ~ `08-ui-build` 脚本与 `txt2img-sdxl-v3.json` 已落地）；规格、数值与验收命令语义未改。2026-12-29 IT-002 S2 升级至 3.0.0：新增俯视感增强（§2.3）、8 向动画帧（§2.4）、手部武器小图（§2.5）、章节主题门（§2.6）、场景图块布局与层级（§4.3）、程序化 PIL 出图（§6.2）与对应禁止项（§7 #11–#17）；新增素材待 S4 落盘（历史）。2026-12-29 IT-002 S4 落盘后同步现状文字：460 张已落盘（`png_files= 460`、`missing_import= 0`）、AC-A1~A12 实测通过（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）、`color_bad= 0`；4 张 decor 重出走程序化 PIL（`art/scripts/draw_tiles_decor.py`）；规格、数值与验收命令语义未改。

## 10. 变更记录

| 版本 | 日期 | 变更要点 |
|---|---|---|
| 3.0.0 | 2026-12-29 | IT-002 美术表现优化：俯视感增强与角色帧构图（§2.3，脚底阴影椭圆、脚底中心枢轴、2 头身、亮度层次）；8 向动画帧规格（§2.4，idle 2 / walk 4 / hit 3，主角 48 + 常规敌人 216 + Boss 144 = 408 张，旧固定名保留为兼容别名，商人保持单帧）；手部武器小图 3 张（§2.5，16 × 16，握把锚点 `(4, 8)`，随瞄准最近邻旋转）；章节主题门 4 张（§2.6，64 × 64，`Doors/`，关 = 霓虹红 / 开 = 霓虹绿）；场景图块布局与 z-order（§4.3，30 列 × 17 行裁 4 px、墙体纯表现、4 张 decor 重出）；程序化 PIL 出图路线（§6.2，脚本 `art/scripts/`）；禁止项增补 #11–#17；验收口径更新（§9，460 张） |
| 2.0.0 | 2026-12-29 | IT-001 风格切换：像素霓虹赛博规格取代写实恐怖风（1.0.0 废弃，见 §8） |
| 1.0.0 | 2026-12-28 | 写实恐怖风规格（已废弃） |
