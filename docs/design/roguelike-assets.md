# roguelike-assets（肉鸽素材清单契约）

状态：已评审
负责人：本人
范围：roguelike 玩法（`docs/design/roguelike-core.md`）的全部 2D 素材——现有 6 类（技能图标、buff 图标、商人、主角、武器、敌人）+ IT-001 新增 3 类（Boss 敌人、场景图块、界面素材）+ IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）；现状 45 张 + IT-002 新增 415 张 = 460 张；美术风格、画布、视角与命名总规则见 `art/ART.md`（3.0.0）
关联设计：`docs/design/roguelike-core.md`、`art/ART.md`、`docs/design/enemy-hurt.md`
版本：0.5.0

## 1. 契约说明

- 本表是 roguelike 玩法素材的**唯一命名 / 路径 / 画布 / 视角 / 帧数 / 锚点契约**，程序、策划、美术并行开发均以本表为准。
- 落盘目录统一在 `client/Art/Sprites/` 下：
  - `client/Art/Sprites/`：技能图标、buff 图标、商人、武器大图、手部武器小图、旧固定名兼容别名（主角 / 敌人 / Boss，见 §5–§7）；
  - `client/Art/Sprites/Player/`：主角 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Enemies/`：常规敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Boss/`：Boss 敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Doors/`：章节主题门（IT-002 新增子目录）；
  - `client/Art/Sprites/Tiles/`：场景图块；
  - `client/Art/Sprites/UI/`：界面素材。
  - 下表路径以仓库根为基准，引擎资源路径为 `res://Art/Sprites/<相对路径>`。
- 每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改、禁止只放 png 不放 `.import`）。
- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；详细规则见 §10；画布、视角、霓虹色板、帧节奏、构图、布局与禁止项细则以 `art/ART.md`（3.0.0）为准，本契约不重复定义。
- 现状（2026-12-29，IT-002 S4 落盘后）：`client/Art/Sprites/` 共 **460 张** png + 460 个 `.png.import`，实测 `png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查），证据 `.cache/evidence/IT-002/acceptance-assets.txt`。
- 历史（2026-12-29，IT-001 交付后）：45 张 png + 45 个 `.png.import`（21 张按新画布同名同路径重出 + 24 张新增：Boss 2 + 场景图块 10 + 界面 12）。
- IT-002 新增与重出（已于 2026-12-29 S4 落盘）：新增 415 张——8 向动画帧 408 张（主角 48 + 常规敌人 216 + Boss 144）+ 章节主题门 4 张 + 手部武器小图 3 张，合计 **460 张**（`client/Art/Sprites/**/*.png`）；4 张装饰图块按俯视口径同名重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，不增文件数）；旧固定名 7 张（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）保留为兼容别名（默认朝 S，不删不改名，不作为渲染主路径）。
- 历史留档：T-GAME-ART-1 / 2 / 3（2026-12-28 ~ 29）写实风占位与替换记录见 `docs/evidence/art/` 与 git 历史；写实规格已于 2026-12-29 废弃（`art/ART.md` §8）。

## 2. 资产总表

| 类别 | 数量 | 画布（px） | 视角 | 命名格式 | 路径模板 | 当前状态 |
|---|---|---|---|---|---|---|
| 技能图标 | 10（上限 10） | 32 × 32 | 正面图标 | `skill_<effect>.png` | `client/Art/Sprites/skill_<effect>.png` | 10 张已落盘（像素霓虹） |
| buff 图标 | 3 | 32 × 32 | 正面图标 | `buff_<effect>.png` | `client/Art/Sprites/buff_<effect>.png` | 3 张已落盘（像素霓虹） |
| 商人 | 1 | 64 × 64 | 俯视（默认朝 S；本轮不参与 8 向） | `merchant_idle_01.png` | `client/Art/Sprites/merchant_idle_01.png` | 1 张已落盘（像素霓虹） |
| 主角（旧固定名兼容别名） | 1 | 64 × 64 | 俯视（默认朝 S） | `player_idle_01.png` | `client/Art/Sprites/player_idle_01.png` | 1 张已落盘（兼容别名，非渲染主路径） |
| 主角动画帧（8 向） | 48 | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `client/Art/Sprites/Player/player_<state>_<dir>_<NN>.png` | 48 张已落盘（像素霓虹；idle 16 + walk 32） |
| 武器大图 | 3 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | `client/Art/Sprites/weapon_<id>.png` | 3 张已落盘（像素霓虹） |
| 手部武器小图 | 3 | 16 × 16 | 侧面（枪口朝右，握把锚点 `(4, 8)`） | `weapon_<id>_hand.png` | `client/Art/Sprites/weapon_<id>_hand.png` | 3 张已落盘（像素霓虹） |
| 常规敌人（旧固定名兼容别名） | 3 | 64 × 64 | 俯视（默认朝 S） | `enemy_<x>_hit_01.png` | `client/Art/Sprites/enemy_<x>_hit_01.png` | 3 张已落盘（兼容别名，非渲染主路径） |
| 常规敌人动画帧（8 向） | 216（3 种 × 72） | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Enemies/enemy_<x>_<state>_<dir>_<NN>.png` | 216 张已落盘（像素霓虹；每种 idle 16 + walk 32 + hit 24） |
| Boss 敌人（旧固定名兼容别名） | 2 | 128 × 128 | 俯视（默认朝 S） | `enemy_boss_c<n>_hit_01.png` | `client/Art/Sprites/enemy_boss_c<n>_hit_01.png` | 2 张已落盘（兼容别名，非渲染主路径） |
| Boss 敌人动画帧（8 向） | 144（2 只 × 72） | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Boss/enemy_boss_c<n>_<state>_<dir>_<NN>.png` | 144 张已落盘（像素霓虹；每只 idle 16 + walk 32 + hit 24） |
| 章节主题门 | 4（2 章 × 2 态） | 64 × 64 | 俯视 90°（右墙门，中心对齐 `rooms[].exit`） | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}） | `client/Art/Sprites/Doors/door_<theme>_<state>.png` | 4 张已落盘（像素霓虹） |
| 场景图块 | 10（每章 5） | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png` | `client/Art/Sprites/Tiles/tile_<theme>_<kind>_<NN>.png` | 10 张已落盘（像素霓虹）；decor 4 张已按俯视口径同名重出落盘 |
| 界面素材 | 12（4 页） | 见 §9（16 × 16 至 160 × 128，边长为 8 的整数倍） | 正面（无透视） | `ui_<page>_<element>.png` | `client/Art/Sprites/UI/ui_<page>_<element>.png` | 12 张已落盘（像素霓虹） |
| 合计 | 460 | — | — | — | — | 460 张已落盘（IT-001 45 张 + IT-002 新增 415 张：8 向动画帧 408 + 门 4 + 手部武器 3；旧固定名 7 张兼容别名保留） |

- 8 向动画帧合计 408 张 = 主角 48 + 常规敌人 216 + Boss 144（`art/ART.md` §2.4）；新增类别每条的资产名 / 路径 / 画布 / 视角 / 命名 / 帧数 / 锚点见 §5–§8。

## 3. 技能图标（`skill_<effect>`，10 张）

| # | 技能 id | effect | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `skill.power_shot` | `damagePercent` | `skill_damage_percent` | `client/Art/Sprites/skill_damage_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 2 | `skill.rapid_fire` | `fireRatePercent` | `skill_fire_rate_percent` | `client/Art/Sprites/skill_fire_rate_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 3 | `skill.pierce` | `pierce` | `skill_pierce` | `client/Art/Sprites/skill_pierce.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 4 | `skill.multishot` | `projectileCount` | `skill_projectile_count` | `client/Art/Sprites/skill_projectile_count.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 5 | `skill.vitality` | `maxHp` | `skill_max_hp` | `client/Art/Sprites/skill_max_hp.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 6 | `skill.armor_up` | `armor` | `skill_armor` | `client/Art/Sprites/skill_armor.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 7 | `skill.vampirism` | `lifeOnKill` | `skill_life_on_kill` | `client/Art/Sprites/skill_life_on_kill.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 8 | `skill.fleet_foot` | `moveSpeedPercent` | `skill_move_speed_percent` | `client/Art/Sprites/skill_move_speed_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 9 | `skill.scholar` | `xpGainPercent` | `skill_xp_gain_percent` | `client/Art/Sprites/skill_xp_gain_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 10 | `skill.scavenger` | `goldGainPercent` | `skill_gold_gain_percent` | `client/Art/Sprites/skill_gold_gain_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |

## 4. buff 图标（`buff_<effect>`，3 张）

| # | buff id | effect | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `buff.hp` | `maxHp` | `buff_max_hp` | `client/Art/Sprites/buff_max_hp.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 2 | `buff.armor` | `armor` | `buff_armor` | `client/Art/Sprites/buff_armor.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 3 | `buff.move_speed` | `moveSpeedPercent` | `buff_move_speed_percent` | `client/Art/Sprites/buff_move_speed_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |

## 5. 角色（商人 1 张 + 主角 8 向动画帧 48 张 + 主角旧固定名兼容别名 1 张）

### 5.1 商人（1 张）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 来源配置 | 说明 |
|---|---|---|---|---|---|---|
| `merchant_idle_01` | `client/Art/Sprites/merchant_idle_01.png` | 64 × 64 | 俯视（默认朝 S；本轮不参与 8 向） | 契约固定名，无方向后缀 | `shared/data/roguelike.json` → `merchant` | 唯一商人，`shop` 房间出现；已按像素霓虹画布重出落盘 |

- 商人本轮不参与 8 向动画：保持现有 `merchant_idle_01.png` 单帧（64 × 64，朝 S），不新增商人帧（`art/ART.md` §2.4）。

### 5.2 主角（8 向动画帧 48 张 + 旧固定名兼容别名 1 张）

**8 向动画帧（`client/Art/Sprites/Player/`，共 48 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 单对象合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `player_idle_<dir>_<NN>` | `client/Art/Sprites/Player/player_idle_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(32, 52)` |
| `walk` | `player_walk_<dir>_<NN>` | `client/Art/Sprites/Player/player_walk_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(32, 52)` |
| 小计 | — | — | — | — | — | 6 帧/向 | — | **48** | — |

- `<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}；`<NN>` 两位帧号从 01 起；示例：`player_idle_s_01.png`、`player_walk_ne_03.png`；状态 `idle` / `walk`（主角不做 `hit` 帧）。
- 帧节奏（表现层用，`art/ART.md` §2.4）：`idle` 2 帧 × 400 ms = 800 ms 循环（01 基础姿态 → 02 呼吸）；`walk` 4 帧 × 100 ms = 400 ms 循环（01 迈左脚 → 02 过中 → 03 迈右脚 → 04 过中）。
- 色数 8–24（不含透明）；构图（脚底阴影椭圆 28 × 8、2 头身、轮廓发光 ≤ 2 px）见 `art/ART.md` §2.3；状态：**已落盘（像素霓虹）**。

**旧固定名兼容别名（1 张，保留不删）**

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 说明 |
|---|---|---|---|---|---|
| `player_idle_01` | `client/Art/Sprites/player_idle_01.png` | 64 × 64 | 俯视（默认朝 S） | 契约固定名，无方向后缀 | 旧固定名兼容别名（= `player_idle_s_01.png` 语义，默认朝 S 待机第 01 帧）；已落盘（像素霓虹），不作为渲染主路径，仅在 `_<dir>_<NN>` 文件缺失时回退 |

## 6. 武器（大图 3 张 + 手部武器小图 3 张）

### 6.1 武器大图（`weapon_<id>`，3 张，保留）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol` | `client/Art/Sprites/weapon_pistol.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg` | `client/Art/Sprites/weapon_smg.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun` | `client/Art/Sprites/weapon_shotgun.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |

- 原 64 × 32 `weapon_<id>.png` 保留不动，用于商店 / 界面 / 大图展示；手部小图不替代大图。

### 6.2 手部武器小图（`weapon_<id>_hand`，3 张，IT-002 新增）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | 命名 | 锚点 | 色数 | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol_hand` | `client/Art/Sprites/weapon_pistol_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把 `(4, 8)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg_hand` | `client/Art/Sprites/weapon_smg_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把 `(4, 8)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun_hand` | `client/Art/Sprites/weapon_shotgun_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把 `(4, 8)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |

- 运行时口径（`art/ART.md` §2.5）：握把锚点 `(4, 8)` 对齐主角手部挂点；武器绕握把锚点按自动瞄准方向角旋转（0° = 朝右）；最近邻采样，允许像素阶梯角，禁止线性过滤 / 抗锯齿 / 平滑插值；旋转后绘制范围可超出 16 × 16 画布但不得裁切枪身；手部渲染主路径为 `weapon_<id>_hand.png`（缺失时回退 `weapon_<id>.png`）。
- 二值 alpha、四周 1 px 安全边；按 `art/ART.md` §4.1 色板取色，主色青系（玩家 / 友方）+ 1 辅色。

## 7. 敌人与 Boss 敌人（旧固定名兼容别名 5 张 + 8 向动画帧 360 张 = 365 张）

### 7.1 常规敌人（8 向动画帧 216 张 + 旧固定名兼容别名 3 张）

**8 向动画帧（`client/Art/Sprites/Enemies/`，3 种 × 72 = 216 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 每种合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `enemy_<x>_idle_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_idle_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(32, 52)` |
| `walk` | `enemy_<x>_walk_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_walk_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(32, 52)` |
| `hit` | `enemy_<x>_hit_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_hit_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_hit_<dir>_<NN>.png` | 3 | 01–03 | 24 | 脚底中心 `(32, 52)` |
| 小计 | — | — | — | — | — | 9 帧/向 | — | **72 / 种 × 3 = 216** | — |

**旧固定名兼容别名（3 张，保留不删）**

| # | 敌人 id | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|
| 1 | `enemy.a` | `enemy_a_hit_01` | `client/Art/Sprites/enemy_a_hit_01.png` | 64 × 64 | 俯视（默认朝 S） | 已落盘（兼容别名，= `enemy_a_hit_s_01.png` 语义，非渲染主路径） |
| 2 | `enemy.b` | `enemy_b_hit_01` | `client/Art/Sprites/enemy_b_hit_01.png` | 64 × 64 | 俯视（默认朝 S） | 已落盘（兼容别名，= `enemy_b_hit_s_01.png` 语义，非渲染主路径） |
| 3 | `enemy.c` | `enemy_c_hit_01` | `client/Art/Sprites/enemy_c_hit_01.png` | 64 × 64 | 俯视（默认朝 S） | 已落盘（兼容别名，= `enemy_c_hit_s_01.png` 语义，非渲染主路径） |

### 7.2 Boss 敌人（8 向动画帧 144 张 + 旧固定名兼容别名 2 张）

**8 向动画帧（`client/Art/Sprites/Boss/`，2 只 × 72 = 144 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 每只合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `enemy_boss_c<n>_idle_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_idle_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(64, 104)` |
| `walk` | `enemy_boss_c<n>_walk_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_walk_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(64, 104)` |
| `hit` | `enemy_boss_c<n>_hit_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_hit_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_hit_<dir>_<NN>.png` | 3 | 01–03 | 24 | 脚底中心 `(64, 104)` |
| 小计 | — | — | — | — | — | 9 帧/向 | — | **72 / 只 × 2 = 144** | — |

**旧固定名兼容别名（2 张，保留不删）**

| # | 章节 | 敌人 id | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `chapter.1` 街区 | `enemy.boss_c1` | `enemy_boss_c1_hit_01` | `client/Art/Sprites/enemy_boss_c1_hit_01.png` | 128 × 128 | 俯视（默认朝 S） | 已落盘（兼容别名，= `enemy_boss_c1_hit_s_01.png` 语义，非渲染主路径） |
| 2 | `chapter.2` 地铁站 | `enemy.boss_c2` | `enemy_boss_c2_hit_01` | `client/Art/Sprites/enemy_boss_c2_hit_01.png` | 128 × 128 | 俯视（默认朝 S） | 已落盘（兼容别名，= `enemy_boss_c2_hit_s_01.png` 语义，非渲染主路径） |

- 敌人 id 取自 `shared/data/combat.json` 的 `enemies[].id`；`<x>` ∈ {`a`, `b`, `c`}，`<n>` ∈ {`1`, `2`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}，`<NN>` 从 01 起；示例：`enemy_a_idle_s_01.png`、`enemy_b_walk_sw_04.png`、`enemy_a_hit_n_02.png`、`enemy_boss_c1_idle_e_01.png`、`enemy_boss_c2_hit_se_03.png`。
- 帧节奏（表现层用，`art/ART.md` §2.4）：`idle` 2 帧 × 400 ms = 800 ms 循环；`walk` 4 帧 × 100 ms = 400 ms 循环；`hit` 3 帧 × 40 ms = 120 ms 单次（01 后仰最大 → 02 回弹 → 03 回正；再次受击从 01 重播）。Boss 与常规敌人同规则。
- 每章 1 个 Boss、共 2 个：`chapter.1` → `enemy.boss_c1`、`chapter.2` → `enemy.boss_c2`；Boss 数值、阶段与攻击规则见 `docs/design/roguelike-core.md`，本契约只定素材名、路径、画布、帧数、视角与锚点。
- Boss 画布 128 × 128 为常规敌人 64 × 64 的 2 × 2 倍面积（像素密度不变）；Boss 阶段切换由表现层着色 / 闪白表达，不新增阶段专用帧（IT-002 起 Boss 受击帧按 8 向 `hit` 3 帧出图）。
- 受击帧序列 + 白闪叠层 + 击退的叠加口径见 `docs/design/enemy-hurt.md`（0.4.0）；本契约只定义素材名、路径、画布、帧数、视角与锚点。

## 8. 场景图块与章节主题门

### 8.1 章节主题

| theme | 章节 | 主题 | 主色配比（见 `art/ART.md` §4.1） |
|---|---|---|---|
| `street` | `chapter.1` 街区 | 霓虹街区（neon street block） | 霓虹品红 + 霓虹青 |
| `subway` | `chapter.2` 地铁站 | 霓虹地铁站（neon subway station） | 霓虹青 + 电光紫 |

### 8.2 图块清单（每章 5 张，共 10 张）

| # | theme | kind | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | `street` | floor | `tile_street_floor_01` | `client/Art/Sprites/Tiles/tile_street_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（霓虹反光路面） |
| 2 | `street` | floor | `tile_street_floor_02` | `client/Art/Sprites/Tiles/tile_street_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（井盖 / 裂纹 / 涂鸦） |
| 3 | `street` | wall | `tile_street_wall_01` | `client/Art/Sprites/Tiles/tile_street_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（砖墙 + 霓虹灯带） |
| 4 | `street` | decor | `tile_street_decor_01` | `client/Art/Sprites/Tiles/tile_street_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（霓虹招牌）；已按俯视口径同名重出落盘（像素霓虹） |
| 5 | `street` | decor | `tile_street_decor_02` | `client/Art/Sprites/Tiles/tile_street_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（街头设施：路障 / 垃圾桶）；已按俯视口径同名重出落盘（像素霓虹） |
| 6 | `subway` | floor | `tile_subway_floor_01` | `client/Art/Sprites/Tiles/tile_subway_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（站台地砖） |
| 7 | `subway` | floor | `tile_subway_floor_02` | `client/Art/Sprites/Tiles/tile_subway_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（警戒线 / 污渍） |
| 8 | `subway` | wall | `tile_subway_wall_01` | `client/Art/Sprites/Tiles/tile_subway_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（瓷砖墙 + 灯带） |
| 9 | `subway` | decor | `tile_subway_decor_01` | `client/Art/Sprites/Tiles/tile_subway_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（闸机 / 指示牌）；已按俯视口径同名重出落盘（像素霓虹） |
| 10 | `subway` | decor | `tile_subway_decor_02` | `client/Art/Sprites/Tiles/tile_subway_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（站台长椅 / 立柱）；已按俯视口径同名重出落盘（像素霓虹） |

- `<kind>`：`floor` 地面 / `wall` 墙体 / `decor` 装饰；`<NN>` 两位序号，从 01 起；`<theme>` ∈ {`street`, `subway`}。
- 章节映射：`chapter.1` → `street`、`chapter.2` → `subway`；场景图块落盘在 `client/Art/Sprites/Tiles/`。
- 落盘状态：10 张图块已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）；4 张装饰图块（`tile_street_decor_01/02`、`tile_subway_decor_01/02`）已于 2026-12-29 S4 按俯视（正上方 90°）口径同名同路径重出落盘（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32、可含透明留空、不要求无缝、8–24 色，`art/ART.md` §4.3），`canvas_bad= 0`、`color_bad= 0`；Q-3 视角偏差随之关闭（§13）。
- 房间铺法口径（写死，详见 `art/ART.md` §4.3）：房间视口 960 × 540；图块 32 × 32，左上角对齐铺 **30 列 × 17 行**（960 × 544），第 17 行（最底行）底部裁 4 px（可见 28 px）；顶墙第 0 行、底墙第 16 行、左墙第 0 列 / 右墙第 29 列（第 1–15 行）用 `tile_<theme>_wall_01`；内区第 1–28 列 × 第 1–15 行（28 × 15 = 896 × 480 px）用 `tile_<theme>_floor_01` 铺满、`tile_<theme>_floor_02` 按 `RoomId` 种子稀疏替换（每 8–10 格 1 格，≤ 内区 15%）；装饰 4–8 处 / 间，按 `RoomId` 确定性选点（纯表现，不参与玩法随机，不压门 / 商人 / buff 点 / 出口）。
- 墙体为纯表现：占四边 32 px 边带，不新增碰撞、不改变逻辑可行走区域（仍为 960 × 540）；实体与弹幕绘制在墙体之上；绘制层级 z-order 由底到顶 = 地面 → 装饰 → 墙体 → 章节主题门 → 脚底阴影 → 角色 / 敌人 / Boss → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面（`art/ART.md` §4.3）。
- 主题组合禁止跨主题混用：`street` 用 `tile_street_floor_01/02` + `tile_street_wall_01` + `tile_street_decor_01/02` + `door_street_closed/open.png`；`subway` 用 `tile_subway_floor_01/02` + `tile_subway_wall_01` + `tile_subway_decor_01/02` + `door_subway_closed/open.png`；`battle` / `elite` / `shop` 同主题同一套图块与门（`shop` 门默认开启，画 `open`）。
- 图块渲染接入属 IT-002 表现层实现（`art/ART.md` §4.3），本契约只定素材。

### 8.3 章节主题门（`door_<theme>_<state>`，2 章 × 2 态 = 4 张，IT-002 新增）

| # | theme | 章节 | state | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|---|
| 1 | `street` | `chapter.1` 街区 | `closed` | `door_street_closed` | `client/Art/Sprites/Doors/door_street_closed.png` | 64 × 64 | 俯视 90°（右墙门） | 关态：卷帘门 / 铁栅门样式；门框装饰霓虹品红 `#ff2e97` + 霓虹青 `#00f0ff`；深色门板（`#0b0b1a` / `#1b1440`）+ 霓虹红 `#ff3b5c` 门框内缘 / 警示条 / 能量屏障；门洞封闭 |
| 2 | `street` | `chapter.1` 街区 | `open` | `door_street_open` | `client/Art/Sprites/Doors/door_street_open.png` | 64 × 64 | 俯视 90°（右墙门） | 开态：同门框结构；门板收起（门洞露出地面 / 深底）+ 霓虹绿 `#39ff88` 门框内缘 / 光带；门洞开启 |
| 3 | `subway` | `chapter.2` 地铁站 | `closed` | `door_subway_closed` | `client/Art/Sprites/Doors/door_subway_closed.png` | 64 × 64 | 俯视 90°（右墙门） | 关态：屏蔽门 / 闸机门样式；门框装饰霓虹青 `#00f0ff` + 电光紫 `#9d4edd`；深色门板 + 霓虹红 `#ff3b5c` 门框内缘 / 警示条 / 能量屏障；门洞封闭 |
| 4 | `subway` | `chapter.2` 地铁站 | `open` | `door_subway_open` | `client/Art/Sprites/Doors/door_subway_open.png` | 64 × 64 | 俯视 90°（右墙门） | 开态：同门框结构；门板收起（门洞露出）+ 霓虹绿 `#39ff88` 门框内缘 / 光带；门洞开启 |

- 命名：`door_<theme>_<state>.png`，`<theme>` ∈ {`street`, `subway`}，`<state>` ∈ {`closed`, `open`}；落盘 `client/Art/Sprites/Doors/`（不得放 `Tiles/`：门不是无缝图块，且 `Tiles/` 参与无缝检查与 32 × 32 计数）；二值 alpha、四周 1 px 安全边、色数 8–16（不含透明）；状态：**已落盘（像素霓虹）**。
- 锚点：门贴图中心 `(32, 32)` 对齐 `rooms[].exit`；两态同尺寸、同门框结构（像素对齐），仅门板与状态语义色变化，支持运行时原地切换（`art/ART.md` §2.6）。
- 表现映射（写死）：`DoorOpen = false` 绘制 `door_<theme>_closed.png`，`DoorOpen = true` 绘制 `door_<theme>_open.png`；主题按当前章节取 `street` / `subway`；`shop` 房默认开启直接画 `open`；当前 9 间房 `rooms[].exit` 均为 `{x: 900, y: 270}`（右侧墙中段），门按右墙（东侧）门绘制、门洞开口朝西；进入判定仍按 RG-4（玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius` 32 px），门素材不改变逻辑规则与数值（`docs/design/roguelike-core.md` §4.1）；若后续 `exit` 改到其他墙边，表现层按出口所在墙做 90° 整数倍最近邻旋转（本轮只要求右墙）；画面取消 EXIT / next 等出口文字（`art/ART.md` §7 #16）。

## 9. 界面素材（`ui_<page>_<element>`，4 页共 12 张）

### 9.1 页面与素材映射

| page | 页面 | 覆盖界面元素 |
|---|---|---|
| `hud` | 游戏内 HUD（常驻） | 生命条、经验条、Boss 血条 |
| `choice` | 升级三选一 | 技能卡片、选项序号徽标 |
| `shop` | 商人界面 | 商店面板、商品行 |
| `end` | 结算界面 | 结算面板、胜利 / 失败横幅 |

### 9.2 界面素材清单（12 张）

| # | page | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|
| 1 | hud | `ui_hud_bar_frame` | `client/Art/Sprites/UI/ui_hud_bar_frame.png` | 128 × 16 | 正面 | 通用条框底（HP / XP 条，横向拉伸） |
| 2 | hud | `ui_hud_bar_fill_hp` | `client/Art/Sprites/UI/ui_hud_bar_fill_hp.png` | 64 × 8 | 正面 | HP 条填充 |
| 3 | hud | `ui_hud_bar_fill_xp` | `client/Art/Sprites/UI/ui_hud_bar_fill_xp.png` | 64 × 8 | 正面 | XP 条填充 |
| 4 | hud | `ui_hud_boss_bar_frame` | `client/Art/Sprites/UI/ui_hud_boss_bar_frame.png` | 160 × 16 | 正面 | Boss 血条底框（Boss 战） |
| 5 | hud | `ui_hud_boss_bar_fill` | `client/Art/Sprites/UI/ui_hud_boss_bar_fill.png` | 64 × 8 | 正面 | Boss 血条填充 |
| 6 | choice | `ui_choice_card` | `client/Art/Sprites/UI/ui_choice_card.png` | 96 × 128 | 正面 | 升级三选一卡片底框 |
| 7 | choice | `ui_choice_badge` | `client/Art/Sprites/UI/ui_choice_badge.png` | 16 × 16 | 正面 | 选项序号徽标底 |
| 8 | shop | `ui_shop_panel` | `client/Art/Sprites/UI/ui_shop_panel.png` | 160 × 128 | 正面 | 商店面板底框 |
| 9 | shop | `ui_shop_row` | `client/Art/Sprites/UI/ui_shop_row.png` | 128 × 16 | 正面 | 商品行底条（选中高亮） |
| 10 | end | `ui_end_panel` | `client/Art/Sprites/UI/ui_end_panel.png` | 128 × 96 | 正面 | 结算面板底框 |
| 11 | end | `ui_end_banner_victory` | `client/Art/Sprites/UI/ui_end_banner_victory.png` | 128 × 32 | 正面 | 胜利横幅底（不含文字） |
| 12 | end | `ui_end_banner_defeat` | `client/Art/Sprites/UI/ui_end_banner_defeat.png` | 128 × 32 | 正面 | 失败横幅底（不含文字） |

- 界面素材只出底板 / 边框 / 徽标，**不含文字**（文字由引擎字体渲染）；落盘在 `client/Art/Sprites/UI/`。
- 界面素材画布边长取 8 的整数倍（16 × 16 至 160 × 128）；面板 / 卡片按 32 网格取整。
- 技能 / buff 图标与武器贴图沿用 §3 / §4 / §6，不重复列为界面素材。
- 落盘状态：12 张界面素材已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）。
- 界面渲染接入（纹理过滤、拉伸 / 九宫格）属后续程序实现（IT-002 本轮不接入 UI 素材）。

## 10. 命名 / 路径 / `.import` 规则

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人 | `merchant_idle_01.png` | 固定名（单帧，非 8 向） | `client/Art/Sprites/` |
| 主角（动画帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `player_walk_ne_03.png` | `client/Art/Sprites/Player/` |
| 主角（旧固定名） | `player_idle_01.png` | 兼容别名（= `player_idle_s_01.png` 语义） | `client/Art/Sprites/` |
| 武器（大图） | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 武器（手部小图） | `weapon_<id>_hand.png` | `weapon_pistol_hand.png` | `client/Art/Sprites/` |
| 常规敌人（动画帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_b_walk_sw_04.png` | `client/Art/Sprites/Enemies/` |
| 常规敌人（旧固定名） | `enemy_<x>_hit_01.png` | 兼容别名（= `enemy_<x>_hit_s_01.png` 语义） | `client/Art/Sprites/` |
| Boss 敌人（动画帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_boss_c1_idle_e_01.png` | `client/Art/Sprites/Boss/` |
| Boss 敌人（旧固定名） | `enemy_boss_c<n>_hit_01.png` | 兼容别名（= `enemy_boss_c<n>_hit_s_01.png` 语义） | `client/Art/Sprites/` |
| 章节主题门 | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}） | `door_street_closed.png` | `client/Art/Sprites/Doors/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png` | `tile_street_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；禁止空格、中文、大写字母与通配符；帧号 `<NN>` 两位数字，从 01 起；动画 `<state>` ∈ {`idle`, `walk`, `hit`}，门 `<state>` ∈ {`closed`, `open`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}。
- 帧号范围：idle `01–02`（2 帧）、walk `01–04`（4 帧）、hit `01–03`（3 帧）。
- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）；手部武器小图 `weapon_<id>_hand.png` 的 `<id>` 同（pistol / smg / shotgun）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_*` / `enemy_boss_c2_*`。
- 枚举：`<n>` ∈ {`1`, `2`}；`<theme>` ∈ {`street`, `subway`}；`<kind>` ∈ {`floor`, `wall`, `decor`}；`<page>` ∈ {`hud`, `choice`, `shop`, `end`}。
- 路径：现有 6 类、手部武器小图与旧固定名兼容别名 → `client/Art/Sprites/<文件名>.png`；主角动画帧 → `client/Art/Sprites/Player/<文件名>.png`；常规敌人动画帧 → `client/Art/Sprites/Enemies/<文件名>.png`；Boss 动画帧 → `client/Art/Sprites/Boss/<文件名>.png`；章节主题门 → `client/Art/Sprites/Doors/<文件名>.png`；场景图块 → `client/Art/Sprites/Tiles/<文件名>.png`；界面素材 → `client/Art/Sprites/UI/<文件名>.png`；引擎资源路径前缀 `res://Art/Sprites/`。
- 旧固定名兼容规则（写死）：7 张旧固定名（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`、`enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`）保留在 `client/Art/Sprites/` 根目录、不改名不删除，默认朝 S，仅作兼容别名 / 文件缺失回退，不作为渲染主路径；新表现层一律按 `_<dir>_<NN>` 加载（`art/ART.md` §2.4）。
- `.import`：每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改）；不得只放 png 不放 `.import`；新增素材落盘后先执行 `godot --headless --path client --import` 生成 `.import`。

## 11. 新增与变更规则

- 新增 / 删除 / 改名素材：先改本契约表，再落文件；资产名、路径与配置 id（`effect`、`weapons[].id`、`enemies[].id`）的映射不得私自更改。
- 现有 21 张已替换为像素霓虹成品，保持文件名与路径不变，画布按本契约新尺寸（§2 总表）变化；§1 现状说明已同步。
- 新增类别（Boss 敌人、场景图块、界面素材）落盘前必须在本契约登记命名、路径、画布与视角；IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）落盘前必须在本契约登记资产名、路径、画布、视角、帧数与锚点；4 张装饰图块同名重出先改本契约状态再落盘。
- 程序侧绘制的素材（8 向动画帧、章节主题门、手部武器小图）以 `art/ART.md` 3.0.0 §6.2 为准（程序化 PIL，脚本 `art/scripts/`）；图块 / 图标 / 界面素材沿用 SDXL 管线（`art/ART.md` §6.1），其中 4 张装饰图块重出实际走程序化 PIL（`art/scripts/draw_tiles_decor.py`，32 × 32、俯视 90°、8–24 色）。
- 受击帧 + 白闪叠层 + 击退口径见 `docs/design/enemy-hurt.md`（0.4.0）；Boss 阶段、攻击与奖励见 `docs/design/roguelike-core.md`；门与场景布局口径见 `art/ART.md` §2.6 / §4.3；界面文字由引擎字体渲染，界面素材不含文字。
- 旧版「本契约不含界面素材」口径已废止（本版起包含界面素材，见 §9）。
- 素材重出、像素化 / 无缝 / 切图脚本与 Godot 导入已于 2026-12-29 落地（`art-pipeline/scripts/05-screen` ~ `08-ui-build`、`txt2img-sdxl-v3.json`，45 张落盘）；IT-002 新增 415 张与 4 张装饰图块重出已于 2026-12-29 S4 落盘，并已执行 `godot --headless --path client --import` 生成 `.png.import`（退出码 0，419 步 reimport，`missing_import= 0`）；程序侧绘制尺寸与纹理过滤调整属 IT-002 表现层实现。

## 12. 验收

| 判据 | 执行 | 观察值 |
|---|---|---|
| AC-A1（规格） | 在仓库根执行 §12.1 AC-A1 命令 | `art_exists= 1`、`art_ver_300= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`has_anim_tpl= 1`、`has_new_assets= 1`、`forbidden_old= 0` |
| AC-A2（契约总表） | 在仓库根执行 §12.1 AC-A2 命令 | `assets_doc= 1`、`has_all= 1`、`total_460= 1` |
| AC-A3（落盘配对） | 在仓库根执行 §12.1 AC-A3 命令 | `png_files= 460`、`missing_import= 0` |
| AC-A4（敌人与 Boss 清单） | 在仓库根执行 §12.1 AC-A4 命令 | `enemy_listed= 1`、`boss_listed= 1` |
| AC-A5（敌人与 Boss 落盘） | 在仓库根执行 §12.1 AC-A5 命令 | `enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 5`、`enemy_imports_ok= 365` |
| AC-A6（主角清单与落盘） | 在仓库根执行 §12.1 AC-A6 命令 | `player_listed= 1`、`player_anim= 48`、`player_imports_ok= 48` |
| AC-A7（现有 21 张画布） | 在仓库根执行 §12.1 AC-A7 命令 | `icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5` |
| AC-A8（场景 / 界面 / 旧 Boss 画布） | 在仓库根执行 §12.1 AC-A8 命令 | `tiles_32= 10`、`ui_ok= 12`、`boss_128= 2` |
| AC-A9（8 向动画帧齐全） | 在仓库根执行 §12.1 AC-A9 命令 | `anim_total= 408`、`player_frames= 48`、`enemy_frames= 216`、`boss_frames= 144`、`anim_missing= 0` |
| AC-A10（章节主题门与手部武器） | 在仓库根执行 §12.1 AC-A10 命令 | `doors_ok= 4`、`hand_weapons_ok= 3` |
| AC-A11（全部 PNG 画布尺寸逐类） | 在仓库根执行 §12.1 AC-A11 命令 | `canvas_checked= 460`、`canvas_bad= 0` |
| AC-A12（RGBA 二值 alpha 非空） | 在仓库根执行 §12.1 AC-A12 命令 | `rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460` |

- 说明：AC-A1 / A2 / A4 为文档级判据，AC-A7 / A8 对既有 45 张成立；AC-A3 / A5 / A6 / A9 / A10 / A11 / A12 已在 2026-12-29 IT-002 S4 落盘（新增 415 张 + 4 张 decor 重出 + Godot 导入）后实测全绿（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）；命令与预期值原样保留。
- 现状实测（2026-12-29，IT-002 S4 落盘后）：`png_files= 460`、`missing_import= 0`、`enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 5`、`enemy_imports_ok= 365`、`player_anim= 48`、`player_imports_ok= 48`、`anim_total= 408`、`anim_missing= 0`、`doors_ok= 4`、`hand_weapons_ok= 3`、`canvas_checked= 460`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查）。历史（2026-12-29 IT-001 交付后、IT-002 S4 前）：`png_files= 45`、`missing_import= 0`、`enemy_pngs= 5`（旧固定名兼容别名）、`icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5`、`tiles_32= 10`、`ui_ok= 12`、`boss_128= 2`；旧版 AC-A3/A5 的 `png_files= 45` / `enemy_pngs= 5` 已按本版改写为 460 / 365（含 8 向帧与兼容别名）。

### 12.1 验收命令（在仓库根执行）

```powershell
# AC-A1 规格：art/ART.md 3.0.0 含像素霓虹口径、64/32 画布、8 向命名模板与新素材名，旧写实禁令句命中 0
python -c "t=open('art/ART.md',encoding='utf-8').read(); bad=['不使用像素风','禁止高饱和霓虹','禁止场景地板','禁止 UI']; anim=['player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>']; new=['weapon_<id>_hand.png','door_<theme>_<state>.png','door_street_closed.png','door_subway_open.png']; print('art_exists= 1'); print('art_ver_300= %d'%int('版本：3.0.0' in t)); print('has_pixel= %d'%int('像素' in t)); print('has_64= %d'%int(('64 × 64' in t) or ('64×64' in t))); print('has_32= %d'%int(('32 × 32' in t) or ('32×32' in t))); print('has_neon_palette= %d'%int('霓虹色板' in t)); print('has_anim_tpl= %d'%int(all(k in t for k in anim))); print('has_new_assets= %d'%int(all(k in t for k in new))); print('forbidden_old= %d'%sum(t.count(b) for b in bad))"

# AC-A2 契约总表：覆盖现有类别 + 8 向动画帧 + 章节主题门 + 手部武器，合计 460
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['skill_','buff_','merchant_idle_01','player_idle_01','player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','weapon_pistol_hand','enemy_a_hit_01','enemy_<x>_idle_<dir>_<NN>','enemy_<x>_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c1','enemy_boss_c1_hit_01','enemy_boss_c<n>_idle_<dir>_<NN>','enemy_boss_c<n>_walk_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>','door_street_closed','door_subway_open','tile_street_floor_01','ui_choice_card']; print('assets_doc= 1'); print('has_all= %d'%int(all(k in t for k in ks))); print('total_460= %d'%int('| 460 |' in t))"

# AC-A3 落盘配对：client/Art/Sprites 下全部 png 与 .import 成对（S4 落盘后应为 460）
python -c "import glob,os; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); miss=[f for f in fs if not os.path.exists(f+'.import')]; print('png_files= %d'%len(fs)); print('missing_import= %d'%len(miss))"

# AC-A4 敌人与 Boss 清单：旧固定名兼容别名 + 8 向动画帧模板均在契约表中
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); e=all(k in t for k in ['enemy_a_hit_01','enemy_b_hit_01','enemy_c_hit_01','enemy_<x>_idle_<dir>_<NN>','enemy_<x>_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>']); b=all(k in t for k in ['enemy.boss_c1','enemy.boss_c2','enemy_boss_c1_hit_01','enemy_boss_c2_hit_01','enemy_boss_c<n>_idle_<dir>_<NN>','enemy_boss_c<n>_walk_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>']); print('enemy_listed= %d'%int(e)); print('boss_listed= %d'%int(b))"

# AC-A5 敌人与 Boss 落盘：常规敌人 8 向帧 216 + Boss 8 向帧 144 + 旧固定名兼容别名 5；全部配 .import
python -c "import os; d='client/Art/Sprites/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4,'hit':3}; ef=['%sEnemies/enemy_%s_%s_%s_%02d.png'%(d,x,s,k,n) for x in 'abc' for s in st for k in dirs for n in range(1,st[s]+1)]; bf=['%sBoss/enemy_boss_c%d_%s_%s_%02d.png'%(d,b,s,k,n) for b in (1,2) for s in st for k in dirs for n in range(1,st[s]+1)]; cf=[d+'enemy_%s_hit_01.png'%x for x in 'abc']+[d+'enemy_boss_c%d_hit_01.png'%b for b in (1,2)]; allf=ef+bf+cf; print('enemy_anim= %d'%sum(1 for f in ef if os.path.exists(f))); print('boss_anim= %d'%sum(1 for f in bf if os.path.exists(f))); print('enemy_compat= %d'%sum(1 for f in cf if os.path.exists(f))); print('enemy_imports_ok= %d'%sum(1 for f in allf if os.path.exists(f) and os.path.exists(f+'.import')))"

# AC-A6 主角清单与落盘：契约含 8 向模板 + 旧固定名；主角 8 向帧 48 张全部配 .import
python -c "import os; d='client/Art/Sprites/Player/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4}; pf=['%splayer_%s_%s_%02d.png'%(d,s,k,n) for s in st for k in dirs for n in range(1,st[s]+1)]; t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); print('player_listed= %d'%int(all(k in t for k in ['player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','player_idle_01']))); print('player_anim= %d'%sum(1 for f in pf if os.path.exists(f))); print('player_imports_ok= %d'%sum(1 for f in pf if os.path.exists(f) and os.path.exists(f+'.import')))"

# AC-A7 现有 21 张画布：图标 13 张 32×32、武器大图 3 张 64×32、角色 / 敌人旧固定名 5 张 64×64
python -c "from PIL import Image; import glob,os; s=glob.glob('client/Art/Sprites/*.png'); sz=lambda f: Image.open(f).size; icons=[f for f in s if os.path.basename(f).startswith(('skill_','buff_'))]; w=[f for f in s if os.path.basename(f).startswith('weapon_') and not f.endswith('_hand.png')]; c=[f for f in s if os.path.basename(f) in ('merchant_idle_01.png','player_idle_01.png','enemy_a_hit_01.png','enemy_b_hit_01.png','enemy_c_hit_01.png')]; print('icons_32= %d'%sum(1 for f in icons if sz(f)==(32,32))); print('weapons_64x32= %d'%sum(1 for f in w if sz(f)==(64,32))); print('chars_64= %d'%sum(1 for f in c if sz(f)==(64,64)))"

# AC-A8 场景 / 界面 / 旧 Boss 画布：图块 10 张 32×32、界面 12 张、Boss 旧固定名 2 张 128×128
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ok=lambda f,wh: os.path.exists(f) and Image.open(f).size==wh; tiles=glob.glob(d+'Tiles/*.png'); print('tiles_32= %d'%sum(1 for f in tiles if Image.open(f).size==(32,32))); ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; print('ui_ok= %d'%sum(1 for k,v in ui.items() if ok(d+'UI/'+k+'.png',v))); print('boss_128= %d'%sum(1 for n in (1,2) if ok(d+'enemy_boss_c%d_hit_01.png'%n,(128,128))))"

# AC-A9 8 向动画帧齐全：逐对象 dirs × frames 计数（主角 48 / 常规敌人 216 / Boss 144，合计 408，缺失 0）
python -c "import os; d='client/Art/Sprites/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4,'hit':3}; pf=['%sPlayer/player_%s_%s_%02d.png'%(d,s,k,n) for s in ('idle','walk') for k in dirs for n in range(1,st[s]+1)]; ef=['%sEnemies/enemy_%s_%s_%s_%02d.png'%(d,x,s,k,n) for x in 'abc' for s in st for k in dirs for n in range(1,st[s]+1)]; bf=['%sBoss/enemy_boss_c%d_%s_%s_%02d.png'%(d,b,s,k,n) for b in (1,2) for s in st for k in dirs for n in range(1,st[s]+1)]; exp=pf+ef+bf; miss=[f for f in exp if not os.path.exists(f)]; print('anim_total= %d'%len(exp)); print('player_frames= %d'%len(pf)); print('enemy_frames= %d'%len(ef)); print('boss_frames= %d'%len(bf)); print('anim_missing= %d'%len(miss))"

# AC-A10 章节主题门 4 张 + 手部武器小图 3 张
python -c "import os; d='client/Art/Sprites/'; doors=['Doors/door_%s_%s.png'%(t,s) for t in ('street','subway') for s in ('closed','open')]; hw=['weapon_%s_hand.png'%w for w in ('pistol','smg','shotgun')]; print('doors_ok= %d'%sum(1 for f in doors if os.path.exists(d+f))); print('hand_weapons_ok= %d'%sum(1 for f in hw if os.path.exists(d+f)))"

# AC-A11 全部 PNG 画布尺寸逐类：主角 / 常规敌人 / 门 64×64、Boss 128×128、图块 / 图标 32×32、手部武器 16×16、武器大图 64×32、界面按 §9
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; sub=[(f,(64,64)) for f in glob.glob(d+'Player/*.png')+glob.glob(d+'Enemies/*.png')+glob.glob(d+'Doors/*.png')]+[(f,(128,128)) for f in glob.glob(d+'Boss/*.png')]+[(f,(32,32)) for f in glob.glob(d+'Tiles/*.png')]; root=glob.glob(d+'*.png'); sub+=[(f,(32,32)) for f in root if os.path.basename(f).startswith(('skill_','buff_'))]; sub+=[(f,(16,16)) for f in root if os.path.basename(f).startswith('weapon_') and f.endswith('_hand.png')]; sub+=[(f,(64,32)) for f in root if os.path.basename(f).startswith('weapon_') and not f.endswith('_hand.png')]; sub+=[(f,(64,64)) for f in root if os.path.basename(f) in ('merchant_idle_01.png','player_idle_01.png','enemy_a_hit_01.png','enemy_b_hit_01.png','enemy_c_hit_01.png')]; sub+=[(f,(128,128)) for f in root if os.path.basename(f) in ('enemy_boss_c1_hit_01.png','enemy_boss_c2_hit_01.png')]; sub+=[(d+'UI/'+k+'.png',v) for k,v in ui.items()]; ex=[x for x in sub if os.path.exists(x[0])]; bad=[x[0] for x in ex if Image.open(x[0]).size!=x[1]]; print('canvas_checked= %d'%len(ex)); print('canvas_bad= %d'%len(bad))"

# AC-A12 全部 PNG：RGBA、二值 alpha（仅 0 / 255）、非空（不透明像素 > 0）
python -c "from PIL import Image; import glob; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); r=lambda f: Image.open(f).mode=='RGBA'; b=lambda f: all(v in (0,255) for v in Image.open(f).getchannel('A').getdata()); n=lambda f: any(v>0 for v in Image.open(f).getchannel('A').getdata()); print('rgba_ok= %d'%sum(1 for f in fs if r(f))); print('alpha_binary_ok= %d'%sum(1 for f in fs if b(f))); print('nonempty= %d'%sum(1 for f in fs if n(f)))"
```

## 13. 待确认

| # | 待确认项 | 说明 | 当前处置 | 需谁拍板 |
|---|---|---|---|---|
| Q-1 | pixel-art-xl 许可证待确认 | 像素霓虹风出图依赖 `pixel-art-xl.safetensors`（`art-pipeline/ComfyUI/models/loras/`），许可证字段「待填」；若最终不可商用须更换 LoRA 并重出 | 2026-12-29 用户裁定：先用并登记风险，记入交接遗留 | 本人 / 合规 |
| Q-2 | 像素化 / 图块无缝 / 界面切图脚本与引擎导入命令（已落地） | `art-pipeline/scripts/` 已补齐 05-screen / 06-pixelize / 07-tile-seamless / 08-ui-build（配合 00–04、99），v3 工作流 `txt2img-sdxl-v3.json` 已落地；`godot --headless --path client --import` 已生成 24 个新 `.png.import`（`missing_import= 0`） | 2026-12-29 已完成并验收（05–08 脚本 + v3 工作流 + Godot 导入） | 本人 |
| Q-3 | 装饰图块视角偏差（4 张：`tile_street_decor_01`、`tile_street_decor_02`、`tile_subway_decor_01`、`tile_subway_decor_02`） | 4 张装饰图块（`client/Art/Sprites/Tiles/tile_street_decor_01/02.png`、`tile_subway_decor_01/02.png`）为正面 / 俯视混合，与俯视（正上方 90°）口径不符；2026-12-29 用户裁定下一轮重出 | IT-002 已纳入并完成：按俯视（正上方 90°）口径同名同路径重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32，8–24 色，`art/ART.md` §4.3），2026-12-29 S4 已落盘并验收通过（`canvas_bad= 0`、`color_bad= 0`）；已关闭 | 本人 |
| Q-4 | Boss 8 向动画帧本轮无运行时消费者 | Boss 程序（`boss` 房 / Boss 行为 / 配置与 schema 落盘）属 IT-001 遗留，IT-002 不实现；Boss 8 向动画帧 144 张与旧固定名兼容别名 2 张按契约出图，本轮无法实机验证，验收仅到素材级（§12 AC-A5 / AC-A9 / AC-A11 / AC-A12） | 素材按契约落盘，运行时接入随 Boss 程序后续轮次 | 本人 |
| Q-5 | 旧固定名 7 张兼容别名保留 | `player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png` 保留为兼容别名（默认朝 S，非渲染主路径，仅 `_<dir>_<NN>` 缺失时回退），不删除不改名；`art/ART.md` §2.4 已写死 | 保留；后续如需清理另开任务 | 本人 |
