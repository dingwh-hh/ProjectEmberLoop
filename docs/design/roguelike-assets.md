# roguelike-assets（肉鸽素材清单契约）

状态：已评审
负责人：本人
范围：roguelike 玩法（`docs/design/roguelike-core.md`）的全部 2D 素材——现有 6 类（技能图标、buff 图标、商人、主角、武器、敌人）+ IT-001 新增 3 类（Boss 敌人、场景图块、界面素材）+ IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）+ IT-003 S6 返工新增街道道具 3 张与商人 idle 3 新帧 + IT-003 第 9 轮场景重做（street 场景整图 1 张、门 4 张重做为 32 × 64 俯视 T1 双开滑门，street 旧 5 张 tile 与 Props 3 张废止）+ IT-003 第 2 轮场景搭建（street 整图改为不含楼 / 车的基础街景 + 18 个独立楼 / 车道具、每房间按 RoomId 随机布局、人物脚底阴影调整）；现状 45 张 + IT-002 新增 415 张 = 460 张，IT-003 S6 返工新增 6 张 = 466 张，IT-003 第 9 轮场景重做新增 1 张 = 467 张，IT-003 第 2 轮场景搭建新增 15 张（旧 3 张 Props 同名覆盖不增数）= 482 张；IT-003 新增界面素材接入规格（§9.3）；美术风格、画布、视角与命名总规则见 `art/ART.md`（3.4.0）
关联设计：`docs/design/roguelike-core.md`、`art/ART.md`、`docs/design/enemy-hurt.md`
版本：0.9.0

## 1. 契约说明

- 本表是 roguelike 玩法素材的**唯一命名 / 路径 / 画布 / 视角 / 帧数 / 锚点契约**，程序、策划、美术并行开发均以本表为准。
- 落盘目录统一在 `client/Art/Sprites/` 下：
  - `client/Art/Sprites/`：技能图标、buff 图标、商人、武器大图、手部武器小图、旧固定名兼容别名（主角 / 敌人 / Boss，见 §5–§7）；
  - `client/Art/Sprites/Player/`：主角 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Enemies/`：常规敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Boss/`：Boss 敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Doors/`：章节主题门（IT-002 新增子目录）；
  - `client/Art/Sprites/Tiles/`：场景图块（subway 5 张现行；street 5 张 3.3.0 废止历史保留）；
  - `client/Art/Sprites/Props/`：街道道具（独立楼 / 车 18 张，IT-003 第 2 轮场景搭建，2026-12-30）；
  - `client/Art/Sprites/Scenes/`：场景整图（IT-003 第 9 轮场景重做新增子目录）；
  - `client/Art/Sprites/UI/`：界面素材。
  - 下表路径以仓库根为基准，引擎资源路径为 `res://Art/Sprites/<相对路径>`。
- 每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改、禁止只放 png 不放 `.import`）。
- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；详细规则见 §10；画布、视角、霓虹色板、帧节奏、构图、布局与禁止项细则以 `art/ART.md`（3.4.0）为准，本契约不重复定义。
- 现状（2026-12-30，IT-003 场景第 2 轮已落盘）：`client/Art/Sprites/` 合计 **482 张**（467 已落盘 + 场景第 2 轮新增 15 张：楼 02–06 5 张 + 车 03–06 4 张 + 车左向 01–06 6 张，已落盘；旧 3 个 Props 同名覆盖不增数）；`Scenes/scene_street_01.png` 已改为不含楼 / 车的基础街景（不增数）；独立道具 18 张（楼 6 + 车 12）；脚底阴影调整重出 408 帧（不增数）；实测 `png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`（Godot 导入 exit 0，reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）。
- 历史（2026-12-30，IT-003 场景搭建已落盘）：`client/Art/Sprites/` 合计 **467 张**（466 张已落盘 + 场景搭建新增 1 张 `Scenes/scene_street_01.png` 已落盘）；门 4 张 `door_<theme>_<state>.png` 已重出为 **32 × 64** 俯视 T1 双开滑门并落盘；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；实测 `png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`scene_ok= 1`、`door_top_ok= 4`（Godot 导入 exit 0，reimport 5 步，新增 `.import` 1 个：`Scenes/scene_street_01.png.import`；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）。
- 历史（2026-12-29，IT-003 S4 返工已落盘）：`client/Art/Sprites/` 合计 **466 张**（460 张已落盘 + 6 张新增：`merchant_idle_02/03/04.png` 3 张 + `prop_street_car_01/02.png`、`prop_street_building_01.png` 3 张，S4 返工已落盘）；street 5 张 tile 与 `ui_shop_row.png` 同名重出已落盘；实测 `png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`merchant_frames= 4`、`props_ok= 3`（Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）。
- 历史（2026-12-29，IT-002 S4 已落盘）：`client/Art/Sprites/` 共 **460 张** png + 460 个 `.png.import`，实测 `png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查），证据 `.cache/evidence/IT-002/acceptance-assets.txt`。
- 历史（2026-12-29，IT-001 交付后）：45 张 png + 45 个 `.png.import`（21 张按新画布同名同路径重出 + 24 张新增：Boss 2 + 场景图块 10 + 界面 12）。
- IT-002 新增与重出（已于 2026-12-29 S4 落盘）：新增 415 张——8 向动画帧 408 张（主角 48 + 常规敌人 216 + Boss 144）+ 章节主题门 4 张 + 手部武器小图 3 张，合计 **460 张**（`client/Art/Sprites/**/*.png`）；4 张装饰图块按俯视口径同名重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，不增文件数）；旧固定名 7 张（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）保留为兼容别名（默认朝 S，不删不改名，不作为渲染主路径）；其中 `merchant_idle_01.png` 自 IT-003 S6 返工起同时为商人 idle 动画第 1 帧（§5.1）。
- IT-003 S6 返工（2026-12-29，S4 返工已落盘）：新增 6 张（商人 idle 3 新帧 `merchant_idle_02/03/04.png` + 街道道具 `prop_street_car_01/02.png`、`prop_street_building_01.png`）；street 5 张 tile 同名重出程序化街景（`art/scripts/draw_tiles_street.py`，不增文件数，subway 5 张不变）；`ui_shop_row.png` 同名重出为新样式（`art/scripts/draw_ui_shop_row.py`，不增文件数）；商人改为 4 帧 idle 动画（§5.1）；地面 buff 点图标显示 64×64（2× 最近邻，§4）；商品行绘制区域改 300 × 16（§9.3.4）；素材总数 460 → **466**。
- IT-003 第 9 轮场景重做（2026-12-30，3.3.0 / 0.8.0，场景搭建已落盘）：新增 1 张 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255 不透明，street 场景整图，`art/scripts/draw_scene_street.py`，§8.5）；门 4 张 `door_<theme>_<state>.png` 同名重出为 32 × 64 俯视 T1 双开滑门（`art/scripts/draw_doors.py`，不增文件数；§8.3）；street 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；素材总数 466 → **467**。
- IT-003 第 2 轮场景搭建（2026-12-30，3.4.0 / 0.9.0，场景第 2 轮已落盘）：`Scenes/scene_street_01.png` 改为**基础街景**（移除 6 楼 / 6 车，门位留墙带，不增数）；新增 / 覆盖 **18 个独立道具**（楼 6 + 车 12，`art/scripts/draw_scene_props.py`；旧 `prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个；§8.4）；每房间按 `RoomId` 确定性伪随机布局（§8.5）；人物脚底阴影调整重出 408 帧（不增数）；素材总数 467 → **482**。
- 历史留档：T-GAME-ART-1 / 2 / 3（2026-12-28 ~ 29）写实风占位与替换记录见 `docs/evidence/art/` 与 git 历史；写实规格已于 2026-12-29 废弃（`art/ART.md` §8）。

## 2. 资产总表

| 类别 | 数量 | 画布（px） | 视角 | 命名格式 | 路径模板 | 当前状态 |
|---|---|---|---|---|---|---|
| 技能图标 | 10（上限 10） | 32 × 32 | 正面图标 | `skill_<effect>.png` | `client/Art/Sprites/skill_<effect>.png` | 10 张已落盘（像素霓虹） |
| buff 图标 | 3 | 32 × 32 | 正面图标 | `buff_<effect>.png` | `client/Art/Sprites/buff_<effect>.png` | 3 张已落盘（像素霓虹） |
| 商人 | 4（idle 4 帧） | 64 × 64 | 俯视（默认朝 S；不参与 8 向） | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | `client/Art/Sprites/merchant_idle_<NN>.png` | 4 张已落盘（idle 4 帧 × 300 ms，§5.1；S4 返工，2026-12-29；`merchant_frames= 4`） |
| 主角（旧固定名兼容别名） | 1 | 64 × 64 | 俯视（默认朝 S） | `player_idle_01.png` | `client/Art/Sprites/player_idle_01.png` | 1 张已落盘（兼容别名，非渲染主路径） |
| 主角动画帧（8 向） | 48 | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `client/Art/Sprites/Player/player_<state>_<dir>_<NN>.png` | 48 张已落盘（像素霓虹；idle 16 + walk 32） |
| 武器大图 | 3 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | `client/Art/Sprites/weapon_<id>.png` | 3 张已落盘（像素霓虹） |
| 手部武器小图 | 3 | 16 × 16 | 侧面（枪口朝右，旋转原点 = 握把块中心：pistol/smg `(5, 10)`、shotgun `(5, 9.5)`） | `weapon_<id>_hand.png` | `client/Art/Sprites/weapon_<id>_hand.png` | 3 张已落盘（像素霓虹） |
| 常规敌人（旧固定名兼容别名） | 3 | 64 × 64 | 俯视（默认朝 S） | `enemy_<x>_hit_01.png` | `client/Art/Sprites/enemy_<x>_hit_01.png` | 3 张已落盘（兼容别名，非渲染主路径） |
| 常规敌人动画帧（8 向） | 216（3 种 × 72） | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Enemies/enemy_<x>_<state>_<dir>_<NN>.png` | 216 张已落盘（像素霓虹；每种 idle 16 + walk 32 + hit 24） |
| Boss 敌人（旧固定名兼容别名） | 2 | 128 × 128 | 俯视（默认朝 S） | `enemy_boss_c<n>_hit_01.png` | `client/Art/Sprites/enemy_boss_c<n>_hit_01.png` | 2 张已落盘（兼容别名，非渲染主路径） |
| Boss 敌人动画帧（8 向） | 144（2 只 × 72） | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Boss/enemy_boss_c<n>_<state>_<dir>_<NN>.png` | 144 张已落盘（像素霓虹；每只 idle 16 + walk 32 + hit 24） |
| 章节主题门 | 4（2 章 × 2 态） | 32 × 64（3.3.0 重做） | 俯视 90°（T1 双开滑门，贴右墙带外缘 x = 959；`x = exit.x + 28`、`y = exit.y - 32`） | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}） | `client/Art/Sprites/Doors/door_<theme>_<state>.png` | 4 张已落盘（32 × 64 俯视 T1 双开滑门，场景搭建，2026-12-30；`door_top_ok= 4`；§8.3） |
| 场景图块 | 10（每章 5） | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png` | `client/Art/Sprites/Tiles/tile_<theme>_<kind>_<NN>.png` | 10 张已落盘（像素霓虹）；subway 5 张现行；street 5 张（`tile_street_*`）3.3.0 废止（历史保留，不再渲染；§8.2） |
| 场景整图 | 1 | 960 × 540 | 俯视（正上方 90°） | `scene_<theme>_<NN>.png` | `client/Art/Sprites/Scenes/scene_<theme>_<NN>.png` | 1 张已落盘（`scene_street_01.png` 基础街景（不含楼 / 车，门位留墙带），场景第 2 轮，2026-12-30；`scene_ok= 1`；§8.5） |
| 街道道具（楼 / 车） | 18（楼 6 + 车 12） | 楼 72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104；车 72×40（本体 + 右 / 下 8 px 阴影扩展） | 俯视 90°（正上方 90°） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | `client/Art/Sprites/Props/prop_street_*.png` | 18 张已落盘（3.4.0 第 2 轮场景搭建，场景第 2 轮，2026-12-30；`props_ok= 18`；旧 3 张同名覆盖为新版 + 新增 15 张；§8.4） |
| 界面素材 | 12（4 页） | 见 §9（16 × 16 至 160 × 128，边长为 8 的整数倍） | 正面（无透视） | `ui_<page>_<element>.png` | `client/Art/Sprites/UI/ui_<page>_<element>.png` | 12 张已落盘（像素霓虹）；接入规格见 §9.3（IT-003）；`ui_shop_row` 新样式已落盘（S4 返工，2026-12-29；§9.2） |
| 合计 | 482 | — | — | — | — | 482 张已落盘（467 已落盘 + 场景第 2 轮新增 15 张：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；含 street 旧 5 张 tile 废止历史文件仍计入总数；IT-001 45 张 + IT-002 新增 415 张：8 向动画帧 408 + 门 4 + 手部武器 3；旧固定名 7 张兼容别名保留） |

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

- 地面 buff 点图标显示（3.2.0，写死）：地面 buff 点图标显示尺寸 64 × 64（32 × 32 素材 2× 最近邻放大，整数倍）；图标素材画布仍为 32 × 32（`art/ART.md` 3.4.0 §3）。

## 5. 角色（商人 idle 4 帧 + 主角 8 向动画帧 48 张 + 主角旧固定名兼容别名 1 张）

### 5.1 商人 idle 动画（4 帧，`merchant_idle_<NN>`）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 帧数 / 帧节奏 | 锚点 | 来源配置 | 说明 |
|---|---|---|---|---|---|---|---|---|
| `merchant_idle_01` ～ `merchant_idle_04` | `client/Art/Sprites/merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | 64 × 64 | 俯视 90°（默认朝 S；不参与 8 向） | `merchant_idle_<NN>.png` | 4 帧 × 300 ms = 1.2 s 循环（01 → 02 → 03 → 04 → 01） | 脚底中心 `(32, 52)` | `shared/data/roguelike.json` → `merchant` | 唯一商人，`shop` 房间出现；`merchant_idle_01.png` 为旧固定名 / 第 1 帧（同文件）；4 帧均已落盘（S4 返工，2026-12-29；实测 `merchant_frames= 4`） |

- 动画口径（写死，`art/ART.md` 3.4.0 §2.4.1）：4 帧 idle 循环（`merchant_idle_01.png`～`merchant_idle_04.png`，64 × 64，透明 RGBA、二值 alpha、四周 ≥ 1 px 安全边、8–24 色）；俯视默认朝 S；脚底中心枢轴 `(32, 52)`，4 帧共用同一枢轴与调色板、帧间不漂移；动作幅度仅 1–2 px 起伏 / 轻微摆动，不整体位移；表现层按 `ElapsedMs` 循环播放，缺帧回退 `merchant_idle_01.png`；程序化 PIL 脚本 `art/scripts/draw_merchant.py`。
- 商人仍不参与 8 向动画（无方向后缀）；`merchant_idle_01.png` 为旧固定名兼容别名兼第 1 帧（§10）。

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
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol_hand` | `client/Art/Sprites/weapon_pistol_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 10)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg_hand` | `client/Art/Sprites/weapon_smg_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 10)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun_hand` | `client/Art/Sprites/weapon_shotgun_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 9.5)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（像素霓虹） |

- 运行时口径（`art/ART.md` 3.4.0 §2.5）：旋转原点 = 握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`；原 `(4, 8)` 为握把块左上像素，3.1.0 起作废），对齐主角手部挂点 `player_pos + _hand_offset(dir)`（8 向表用 `art/ART.md` §2.5 表 B；持枪手 = 朝向侧手：N = 右、S = 左；idle 帧偏差 0 ± 0.5 px、walk 帧残差 ≤ 2 px）；武器绕握把块中心按自动瞄准方向角旋转（0° = 朝右）；最近邻采样，允许像素阶梯角，禁止线性过滤 / 抗锯齿 / 平滑插值；旋转后绘制范围可超出 16 × 16 画布但不得裁切枪身；手部渲染主路径为 `weapon_<id>_hand.png`（缺失时回退 `weapon_<id>.png`）。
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
- 受击帧序列 + 白闪叠层 + 击退的叠加口径见 `docs/design/enemy-hurt.md`（0.5.1）；本契约只定义素材名、路径、画布、帧数、视角与锚点。

## 8. 场景图块与章节主题门

### 8.1 章节主题

| theme | 章节 | 主题 | 主色配比（见 `art/ART.md` §4.1） |
|---|---|---|---|
| `street` | `chapter.1` 街区 | A 简洁夜城（neon street block） | A 简洁夜城：底 `#1c2433` / 墙 `#2a3447` / 强调青 `#4fd6de` / 暖窗 `#e3c98f`（`art/ART.md` 3.4.0 §4.3） |
| `subway` | `chapter.2` 地铁站 | 霓虹地铁站（neon subway station） | 霓虹青 + 电光紫 |

### 8.2 图块清单（每章 5 张，共 10 张；subway 5 张现行，street 5 张 3.3.0 废止）

| # | theme | kind | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | `street` | floor | `tile_street_floor_01` | `client/Art/Sprites/Tiles/tile_street_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：地面基础块（赛博街道柏油路 + 车道线 / 霓虹反光；3.2.0 同名重出已落盘） |
| 2 | `street` | floor | `tile_street_floor_02` | `client/Art/Sprites/Tiles/tile_street_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：地面变体（柏油路变体 + 车道线 / 霓虹反光；3.2.0 同名重出已落盘） |
| 3 | `street` | wall | `tile_street_wall_01` | `client/Art/Sprites/Tiles/tile_street_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：墙体（街边楼体立面 窗格 / 霓虹招牌；3.2.0 同名重出已落盘） |
| 4 | `street` | decor | `tile_street_decor_01` | `client/Art/Sprites/Tiles/tile_street_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：装饰（街边小物；透明留空；3.2.0 同名重出已落盘） |
| 5 | `street` | decor | `tile_street_decor_02` | `client/Art/Sprites/Tiles/tile_street_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：装饰（街边小物；透明留空；3.2.0 同名重出已落盘） |
| 6 | `subway` | floor | `tile_subway_floor_01` | `client/Art/Sprites/Tiles/tile_subway_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（站台地砖） |
| 7 | `subway` | floor | `tile_subway_floor_02` | `client/Art/Sprites/Tiles/tile_subway_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（警戒线 / 污渍） |
| 8 | `subway` | wall | `tile_subway_wall_01` | `client/Art/Sprites/Tiles/tile_subway_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（瓷砖墙 + 灯带） |
| 9 | `subway` | decor | `tile_subway_decor_01` | `client/Art/Sprites/Tiles/tile_subway_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（闸机 / 指示牌）；已按俯视口径同名重出落盘（像素霓虹） |
| 10 | `subway` | decor | `tile_subway_decor_02` | `client/Art/Sprites/Tiles/tile_subway_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（站台长椅 / 立柱）；已按俯视口径同名重出落盘（像素霓虹） |

- `<kind>`：`floor` 地面 / `wall` 墙体 / `decor` 装饰；`<NN>` 两位序号，从 01 起；`<theme>` ∈ {`street`, `subway`}。
- 章节映射：`chapter.1` → `street`、`chapter.2` → `subway`；场景图块落盘在 `client/Art/Sprites/Tiles/`。
- 落盘状态：10 张图块已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）；4 张装饰图块（`tile_street_decor_01/02`、`tile_subway_decor_01/02`）已于 2026-12-29 S4 按俯视（正上方 90°）口径同名同路径重出落盘（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32、可含透明留空、不要求无缝、8–24 色，`art/ART.md` §4.3），`canvas_bad= 0`、`color_bad= 0`；Q-3 视角偏差随之关闭（§13）。
- 废止说明（3.3.0，2026-12-30）：street 5 张 `tile_street_*` 标记**废止（历史保留、不再参与渲染，文件仍计入素材总数）**；street 主题不再走 32 × 32 图块铺法（3.4.0 起改用基础街景 `scene_street_01.png` + 独立楼 / 车道具，见 §8.4 / §8.5）；subway 5 张不变、仍用原图块系统（`art/ART.md` 3.4.0 §4.3）。
- 房间铺法口径（写死，仅 subway 主题；详见 `art/ART.md` 3.4.0 §4.3）：房间视口 960 × 540；图块 32 × 32，左上角对齐铺 **30 列 × 17 行**（960 × 544），第 17 行（最底行）底部裁 4 px（可见 28 px）；顶墙第 0 行、底墙第 16 行、左墙第 0 列 / 右墙第 29 列（第 1–15 行）用 `tile_<theme>_wall_01`；内区第 1–28 列 × 第 1–15 行（28 × 15 = 896 × 480 px）用 `tile_<theme>_floor_01` 铺满、`tile_<theme>_floor_02` 按 `RoomId` 种子稀疏替换（每 8–10 格 1 格，≤ 内区 15%）；装饰 4–8 处 / 间，按 `RoomId` 确定性选点（纯表现，不参与玩法随机，不压门 / 商人 / buff 点 / 出口）。street 主题不走图块铺法（用 §8.5 场景整图）。
- 墙体为纯表现：占四边 32 px 边带（subway 图块；street 墙带烘焙在场景整图内），不新增碰撞、不改变逻辑可行走区域（仍为 960 × 540）；实体与弹幕绘制在墙体之上；绘制层级 z-order 由底到顶（写死，`art/ART.md` 3.4.0 §4.3）——street：场景整图 `scene_street_01.png` → 章节主题门（`x = exit.x + 28`、`y = exit.y - 32`）→ 脚底阴影 → 商人 / 角色 / 敌人 / Boss 与 buff 点 → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面；subway：地面 → 装饰 → 墙体 → 章节主题门 → 脚底阴影 → 角色 / 敌人 / Boss → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面。
- 主题组合禁止跨主题混用：`street` 用 `Scenes/scene_street_01.png`（场景整图；旧 tile 与 prop 废止）+ `door_street_closed/open.png`；`subway` 用 `tile_subway_floor_01/02` + `tile_subway_wall_01` + `tile_subway_decor_01/02` + `door_subway_closed/open.png`（subway 不摆 prop）；`battle` / `elite` / `shop` 同主题同一套场景素材与门（`shop` 门默认开启，画 `open`）。
- 图块渲染接入属 IT-002 表现层实现（`art/ART.md` §4.3），本契约只定素材。

### 8.3 章节主题门（`door_<theme>_<state>`，2 章 × 2 态 = 4 张，IT-002 新增；3.3.0 重做为 32 × 64 俯视 T1 双开滑门）

| # | theme | 章节 | state | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|---|
| 1 | `street` | `chapter.1` 街区 | `closed` | `door_street_closed` | `client/Art/Sprites/Doors/door_street_closed.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 关态：两扇 8 px 厚金属门板闭合 + 中缝 + 拉手凹槽 + 导轨 / 门垛；主题强调色 `#4fd6de`；门内侧霓虹红 `#ff3b5c` 状态灯条；门洞封闭 |
| 2 | `street` | `chapter.1` 街区 | `open` | `door_street_open` | `client/Art/Sprites/Doors/door_street_open.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 开态：同门框 / 导轨结构；门板向两侧收进露出门洞 + 霓虹绿 `#39ff88` 状态灯条；门洞开启 |
| 3 | `subway` | `chapter.2` 地铁站 | `closed` | `door_subway_closed` | `client/Art/Sprites/Doors/door_subway_closed.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 关态：同门型；主题强调色霓虹青 `#00f0ff` + 电光紫 `#9d4edd`；门内侧霓虹红 `#ff3b5c` 状态灯条；门洞封闭 |
| 4 | `subway` | `chapter.2` 地铁站 | `open` | `door_subway_open` | `client/Art/Sprites/Doors/door_subway_open.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 开态：同门框 / 导轨结构；门板向两侧收进露出门洞 + 霓虹绿 `#39ff88` 状态灯条；门洞开启 |

- 命名：`door_<theme>_<state>.png`，`<theme>` ∈ {`street`, `subway`}，`<state>` ∈ {`closed`, `open`}；落盘 `client/Art/Sprites/Doors/`（不得放 `Tiles/`：门不是无缝图块，且 `Tiles/` 参与无缝检查与 32 × 32 计数）；透明 RGBA、二值 alpha、色数 8–16（不含透明）；状态：4 张已落盘（32 × 64 俯视 T1 双开滑门，场景搭建，2026-12-30；实测 `door_top_ok= 4`；脚本 `art/scripts/draw_doors.py`）。
- 锚点（`art/ART.md` 3.4.0 §2.6）：门贴图 32 × 64 左上角 `(0, 0)` 对齐 `(exit.x + 28, exit.y - 32)`——当前 9 间房 `exit = {900, 270}` → 绘制框 x 928..959、y 238..301（占满右墙带 928–959 整段墙厚，贴 x = 959 外缘，透明边 ≤ 1 px）；纯视觉偏移，不改逻辑；旧 64 × 64 正面门与画布中心对齐 `exit + (4, 0)` 口径作废。
- 表现映射（写死）：`DoorOpen = false` 绘制 `door_<theme>_closed.png`，`DoorOpen = true` 绘制 `door_<theme>_open.png`；主题按当前章节取 `street` / `subway`；`shop` 房默认开启直接画 `open`；进入判定仍按 RG-4（玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius` 32 px），门素材不改变逻辑规则与数值（`docs/design/roguelike-core.md` §4.1）；若后续 `exit` 改到其他墙边，表现层按出口所在墙做 90° 整数倍最近邻旋转（本轮只要求右墙）；画面取消 EXIT / next 等出口文字（`art/ART.md` §7 #16）。

### 8.4 街道道具（独立楼 / 车 18 张，IT-003 第 2 轮场景搭建，2026-12-30）

**楼（6 张，`prop_street_building_01..06.png`）**

| # | 资产名 | 路径 | 画布（px） | 本体（px） | 阴影扩展 | 说明 |
|---|---|---|---|---|---|---|
| 1 | `prop_street_building_01` | `client/Art/Sprites/Props/prop_street_building_01.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8 | 楼 01（本体位于画布左上 (0, 0)） |
| 2 | `prop_street_building_02` | `client/Art/Sprites/Props/prop_street_building_02.png` | 72 × 104 | 64 × 96 | 右 8 / 下 8 | 楼 02 |
| 3 | `prop_street_building_03` | `client/Art/Sprites/Props/prop_street_building_03.png` | 104 × 72 | 96 × 64 | 右 8 / 下 8 | 楼 03 |
| 4 | `prop_street_building_04` | `client/Art/Sprites/Props/prop_street_building_04.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8 | 楼 04 |
| 5 | `prop_street_building_05` | `client/Art/Sprites/Props/prop_street_building_05.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8 | 楼 05 |
| 6 | `prop_street_building_06` | `client/Art/Sprites/Props/prop_street_building_06.png` | 104 × 104 | 96 × 96 | 右 8 / 下 8 | 楼 06 |

**车（12 张，`prop_street_car_01..06.png` 右向 + `prop_street_car_01_left..06_left.png` 左向）**

| # | 车型 | 右向资产名 | 左向资产名 | 路径 | 画布（px） | 本体（px） | 阴影扩展 |
|---|---|---|---|---|---|---|---|
| 1 | 紧凑轿车 | `prop_street_car_01` | `prop_street_car_01_left` | `client/Art/Sprites/Props/prop_street_car_01.png` / `prop_street_car_01_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |
| 2 | 跑车 | `prop_street_car_02` | `prop_street_car_02_left` | `client/Art/Sprites/Props/prop_street_car_02.png` / `prop_street_car_02_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |
| 3 | 厢式面包车 | `prop_street_car_03` | `prop_street_car_03_left` | `client/Art/Sprites/Props/prop_street_car_03.png` / `prop_street_car_03_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |
| 4 | 皮卡 | `prop_street_car_04` | `prop_street_car_04_left` | `client/Art/Sprites/Props/prop_street_car_04.png` / `prop_street_car_04_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |
| 5 | 出租车 | `prop_street_car_05` | `prop_street_car_05_left` | `client/Art/Sprites/Props/prop_street_car_05.png` / `prop_street_car_05_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |
| 6 | 赛博悬浮车 | `prop_street_car_06` | `prop_street_car_06_left` | `client/Art/Sprites/Props/prop_street_car_06.png` / `prop_street_car_06_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8 |

- 命名：`prop_street_building_<NN>.png`（`<NN>` ∈ 01–06）、`prop_street_car_<NN>.png`（01–06，右向）、`prop_street_car_<NN>_left.png`（01–06，左向）；落盘 `client/Art/Sprites/Props/`（不得放 `Tiles/`）；程序化 PIL 脚本 `art/scripts/draw_scene_props.py`（旧 `art/scripts/draw_props_street.py` 标注历史保留）；旧 `prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个（总 18）；第 9 轮旧 3 张口径废止，以本节 0.9.0 为准。
- 画布与构图（写死，`art/ART.md` 3.4.0 §4.3）：俯视 90°、透明 RGBA、二值 alpha、非空、8–24 色；画布 = 本体 + 右 / 下各 8 px 阴影扩展，本体位于画布左上 (0, 0)；锚点 = 左上角 (0, 0)；楼含屋顶设备 / 霓虹签等第 9 轮特征；楼 / 车本体配色与第 9 轮概念稿一致（A 简洁夜城：底 `#1c2433` / 墙 `#2a3447` / 强调青 `#4fd6de` / 暖窗 `#e3c98f` / 车灯青 `#4fd6de` / 尾灯 `#c96a6a`）；左向 = 车身水平镜像、投影仍在右下；投影统一右下硬阴影（楼 +8/+8、车 +4/+4、悬浮车 +5/+6，颜色 `#10151d`）。
- 建议用途（表现层 `client/main.gd`，按 `RoomId` 确定性伪随机布局，写死，与 `art/ART.md` 3.4.0 §4.3 一致）：每间 street 房楼 6 座（6 型各 1 座）+ 车 6 辆（6 车型各 1 辆，朝向随机左 / 右，左向用 `_left` 贴图）；边界 / 间距 / 避让规则见 §8.5；缺贴图安全跳过（不影响 headless / autoplay）。
- 状态：**已落盘**（场景第 2 轮，2026-12-30；旧 3 张同名覆盖为新版，新增 15 张；实测 `props_ok= 18`）；验收见 §12 AC-A17（`props_ok= 18`）。

### 8.5 街景整图（`scene_street_01.png`，1 张；3.4.0 起为基础街景）

| # | theme | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|
| 1 | `street` | `scene_street_01` | `client/Art/Sprites/Scenes/scene_street_01.png` | 960 × 540 | 俯视（正上方 90°） | street 主题**基础街景**（A 简洁夜城）：四边立体底商墙带、人行道 / 路缘、S 弯车道 / 斑马线 / 停止线 / 导向箭头、2 个俯视红绿灯、路灯 / 交通锥 / 井盖 / 排水格栅、墙 / 路缘投影；**不含楼 / 车**（楼 / 车为 §8.4 独立道具）；门位（右墙 x 928..959、y 238..301）留普通墙带不烘焙门 |

- 命名：`scene_<theme>_<NN>.png`（当前仅 `scene_street_01.png`，subway 无整图）；落盘 `client/Art/Sprites/Scenes/`；程序化 PIL 脚本 `art/scripts/draw_scene_street.py`（硬边像素、无文字 / UI / 横杠、不含楼 / 车）。
- 画布与配色（写死，`art/ART.md` 3.4.0 §4.3）：960 × 540（30 × 17 格，1 格 = 32 px）、RGBA、alpha 全 255 不透明；A 简洁夜城：底 `#1c2433`、墙 `#2a3447`、强调青 `#4fd6de`、暖窗 `#e3c98f`、车灯青 `#4fd6de`、尾灯 `#c96a6a`、门状态红 `#ff3b5c` / 绿 `#39ff88`、场景投影色 `#10151d`。
- 内容清单（3.4.0 基础街景）：30 × 17 格 960 × 540 房间四边墙带（底商 / 雨棚立体墙带）；人行道 / 路缘；S 弯车道 + 斑马线 + 停止线 + 导向箭头；俯视红绿灯 2 个；路灯 / 交通锥 / 井盖 / 排水格栅；墙 / 路缘投影；移除全部 6 座楼与 6 辆车（不再烘焙进整图）；门位留普通墙带不烘焙门；旧「6 楼 / 6 车烘焙进整图」口径作废。
- 每房间随机布局（3.4.0，表现层 `client/main.gd`，确定性伪随机，写死，与 `art/ART.md` 3.4.0 §4.3 一致）：按 `RoomId` 种子确定性生成（同房稳定、不同房不同；纯表现不改碰撞 / 逻辑 / RG 规则）：
  - 楼：6 座（6 型各 1 座，顺序与间距随机），x ∈ [40, 876]、顶部 y ∈ [44, 64]、相邻间距 ≥ 12 px、互不重叠、底边 + 阴影 ≤ 195（北侧人行道带内）；不遮出口 / door 区（x ≥ 876）、商店房商人 96×96、buff 点 32×32；
  - 车：6 辆（6 车型随机顺序；x ∈ [72, 720]、y 落在车道带 208..420 内、互不重叠；避开斑马线 x 788..852、停止线 / 红绿灯 / 门区 x ≥ 740）；朝向随机左 / 右（左向用 `_left` 贴图）；避开商人 / buff 点；
  - 缺贴图安全跳过（不影响 headless / autoplay）。
- 绘制层级（z-order，由底到顶，写死）：基础街景整图 → 楼（6 座）→ 车（6 辆）→ 章节主题门 → 脚底阴影 → 商人 / 角色 / 敌人 / Boss 与 buff 点 → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面（`art/ART.md` 3.4.0 §4.3）。
- 状态：**已落盘**（场景第 2 轮，2026-12-30：`scene_street_01.png` 已改为不含楼 / 车的基础街景；3.3.0 含楼 / 车版作废；实测 `scene_ok= 1`）；验收见 §12 AC-A16（`scene_ok= 1`）。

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
| 9 | shop | `ui_shop_row` | `client/Art/Sprites/UI/ui_shop_row.png` | 128 × 16 | 正面 | 商品行底条（3.2.0 新样式：深色底板 + 霓虹青 1 px 下描边 + 左侧 4 px 霓虹黄竖条，无粗黄外框；程序化 PIL `art/scripts/draw_ui_shop_row.py`；已落盘（S4 返工，2026-12-29）） |
| 10 | end | `ui_end_panel` | `client/Art/Sprites/UI/ui_end_panel.png` | 128 × 96 | 正面 | 结算面板底框 |
| 11 | end | `ui_end_banner_victory` | `client/Art/Sprites/UI/ui_end_banner_victory.png` | 128 × 32 | 正面 | 胜利横幅底（不含文字） |
| 12 | end | `ui_end_banner_defeat` | `client/Art/Sprites/UI/ui_end_banner_defeat.png` | 128 × 32 | 正面 | 失败横幅底（不含文字） |

- 界面素材只出底板 / 边框 / 徽标，**不含文字**（文字由引擎字体渲染）；落盘在 `client/Art/Sprites/UI/`。
- 界面素材画布边长取 8 的整数倍（16 × 16 至 160 × 128）；面板 / 卡片按 32 网格取整。
- 技能 / buff 图标与武器贴图沿用 §3 / §4 / §6，不重复列为界面素材。
- 落盘状态与接入：12 张界面素材已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）；IT-002「界面渲染接入属后续程序实现」旧口径废止，界面素材接入规格见 §9.3（IT-003 写死，S4 已实现：2026-12-29），12 张全部接入、无纯色矩形底板。

### 9.3 界面素材接入规格（IT-003，写死）

#### 9.3.1 通用规则

- 12 张界面素材全部接入；原纯色矩形底板（HUD 三条 `draw_rect`、三选一卡片底 / 描边、序号徽标纯色块、商店面板底 / 描边、结算面板底 / 描边）全部删除，界面底板只由贴图表达；全屏半透明遮罩（三选一 `Color(0, 0, 0, 0.55)`、商店 `Color(0, 0, 0, 0.5)`）保留。
- 九宫格 / 三段（3-slice）拉伸只拉中段、端帽 1:1 不缩放（`art/ART.md` 3.4.0 §3、§7 #8 例外口径）；纹理过滤保持 Nearest（`client/project.godot` 全局 `default_texture_filter=0`，不加逐纹理覆盖）。
- 贴图在下、文字在上：各页面先画底板贴图，再画文字与图标；界面文字由引擎字体渲染，素材不含文字；文字字号 / 颜色 / 位置按本节逐项写死。
- 布局保持现有界面尺寸与位置（用户 2026-12-29 S2 拍板）：仅条框槽高统一 16 px、徽标改 32×32，面板 / 卡片 / 横幅按 margins 只拉中段。

#### 9.3.2 HUD

| 元素 | 槽 / 位置（px） | 素材（画布） | 绘制方式（写死） |
|---|---|---|---|
| HP 槽 | `(12, 12, 240, 16)` | `ui_hud_bar_frame`（128 × 16） | 三段横拉：左帽 5（源 x 0..4）、右帽 12（源 x 116..127）1:1；中段源 111 px 拉伸到 223 px；高 16 1:1；内腔 `(17, 16, 223, 7)` |
| HP 填充 | 内腔比例宽 | `ui_hud_bar_fill_hp`（64 × 8） | 源区域 `(0, 0, 64 × ratio, 7)`（取源上部 7 行 y 0..6，裁掉最底 1 行）→ 目标 `(17, 16, 223 × ratio, 7)`；`ratio = clamp(PlayerHp / PlayerMaxHp, 0, 1)` |
| HP 文字 | `(18, 26)` 字号 14 | — | `HP %d/%d`，白色 `#ffffff`，左对齐，叠在条贴图之上（位置与字号沿用） |
| XP 槽 | `(12, 34, 240, 16)` | `ui_hud_bar_frame`（128 × 16） | 同 HP 槽（三段横拉左帽 5 / 右帽 12、高 16 1:1）；内腔 `(17, 38, 223, 7)` |
| XP 填充 | 内腔比例宽 | `ui_hud_bar_fill_xp`（64 × 8） | 源区域 `(0, 0, 64 × ratio, 7)` → 目标 `(17, 38, 223 × ratio, 7)`；`ratio = clamp(Xp / XpToNextLevel, 0, 1)`，`XpToNextLevel ≤ 0` 时不绘制填充 |
| XP 文字 | `(18, 46)` 字号 12 | — | `Lv %d  XP %d/%d`（满级 `Lv %d  XP MAX`），白色，左对齐，叠在条贴图之上（位置与字号沿用） |
| Boss 血条 | 见 §9.3.2.1 | `ui_hud_boss_bar_frame`（160 × 16）+ `ui_hud_boss_bar_fill`（64 × 8） | 见 §9.3.2.1 |

- 填充条横向按比例拉伸（源 64 px → 内腔 223 px，约 3.48×）：`fill_hp` / `fill_xp` 列向平坦（列亮度标准差 ≤ 1.3），横向拉伸无可见失真；属界面素材拉伸例外（端帽 0 / 0，整段拉伸）。
- 叠加顺序：先画槽（frame）→ 再画填充（fill）→ 最后画文字（文字在贴图之上）。
- 其余 HUD 文本（金币 / 武器行 `(12, 70)` 字号 15、房间行 `(12, 540 − 14)` 字号 13、已获技能 / buff 行 `(12, 540 − 34)` 字号 12）保持原位，无底板贴图。

##### 9.3.2.1 Boss 血条

- 底框：`ui_hud_boss_bar_frame` 160 × 16 **1:1**（不缩放、不拉伸），顶部居中 `Rect(400, 12, 160, 16)`（x = (960 − 160) / 2 = 400，y = 12，与 HP 槽同顶）；内腔 `(414, 17, 130, 3)`（边框 L14 T5 R16 B8）。
- 填充：`ui_hud_boss_bar_fill`，源区域 `(0, 0, 64 × ratio, 3)`（取源上部 3 行 y 0..2，裁到内腔高 3 px）→ 目标 `(414, 17, 130 × ratio, 3)`；`ratio = clamp(EnemyHp / EnemyMaxHp, 0, 1)`。
- 显示规则（写死）：遍历存活敌人（`EnemyCount`），取首个 `EnemyId` 以 `enemy.boss_` 开头者 → 显示血条，`EnemyHp` / `EnemyMaxHp` 取自该敌人；无此敌人（无 Boss / Boss 已死亡）→ 不绘制底框与填充（整条不出现）；只显示 1 条。
- 文字：不叠加文字（不显示 `Boss HP/上限`，也不显示 Boss 名称——桥无 Boss 名称接口，且内腔仅 3 px 高）；仅以填充比例表达血量。
- 层级：Boss 血条属 HUD 层（与 HP / XP 同层），不随世界层排序。

#### 9.3.3 三选一（`choice`）

- 全屏遮罩 `Rect(0, 0, 960, 540)` `Color(0, 0, 0, 0.55)` 保留；标题 `(map_w/2 − 150, 92)` 字号 22 颜色 `(1, 0.92, 0.6)` 沿用。
- 卡片：`CARD_SIZE 200×250`、`CARD_GAP 24` 保持（3 张时 x = 156 / 380 / 604，y = 175..425）；`ui_choice_card`（96 × 128）九宫格 margins **L19 T21 R19 B14**（端帽 1:1，中段源 58 × 93 → 目标 162 × 215）；删除原纯色底 `Color(0.12, 0.14, 0.2, 0.96)` 与 2.0 描边。
- 徽标：`ui_choice_badge`（16 × 16）按 **2× 最近邻整数倍**绘制 32 × 32（槽 `Rect(rect.pos + (8, 8), 32×32)`，原 28×28 改 32×32；禁九宫格 / 非整数缩放）；数字 `str(i + 1)` 字号 18、颜色 `(0.1, 0.1, 0.1)`，在 32×32 槽内水平居中、基线 `rect.pos + (24, 30)`（槽中心 `rect.pos + (24, 24)`）；徽标贴图在下、数字在上。
- 技能图标 `Rect(rect.pos + (58, 16), 88×88)`、技能名 `(rect.pos + (12, 130))` 字号 18 白色、层数 / 流派 `(rect.pos + (12, 154))` 字号 12、描述 `(rect.pos + (12, 176))` 字号 13 最多 3 行——位置、字号、颜色沿用，叠在卡片贴图之上。

#### 9.3.4 商店（`shop`）

- 全屏遮罩 `Color(0, 0, 0, 0.5)` 保留。
- 面板：`Rect(220, 100, 520, 340)` 保持；`ui_shop_panel`（160 × 128）九宫格 margins **L28 T28 R29 B28**（端帽 1:1，中段源 103 × 72 → 目标 463 × 284）；删除原纯色底 `Color(0.1, 0.12, 0.16, 0.97)` 与 2.0 描边。
- 标题：`(panel.x + 28, panel.y + 46)` 字号 20 颜色 `(1, 0.92, 0.6)`（`Merchant  (Gold %d)` 文案不变）。
- 商品行（3.2.0 修订）：`i = 0..StockCount−1`，`row_y = panel.y + 56 + i × 66`；每行底条 `ui_shop_row`（128 × 16，新样式见 §9.2）三段横拉到 `Rect(panel.x + 20, row_y + 8, 300, 16)`（端帽 L6 / R8 1:1，中段源 114 px → 300 px，高 16 1:1）→ 仅文字区宽 300（不再通栏 480），首行 `(240, 164, 300, 16)`，逐行 +66 px；所有行同款底条，不新增选中 / 悬停高亮状态，不改购买逻辑与键位。
- 商品行文字：`(panel.x + 32, row_y + 24)` 字号 16 白色，左对齐（文案 `%d) %s  %d gold%s`（已装备追加 `  [equipped]`）不变），叠在底条之上。
- 商品图标：`Rect(panel.x + panel.w − 120, row_y + 2, 96, 40)` = `(620, row_y + 2, 96, 40)` 沿用（原武器大图，叠在底条之上）。
- 升级行：`(panel.x + 28, panel.y + panel.h − 48)` 字号 16 颜色 `(0.95, 0.85, 0.4)`；底部提示：`(panel.x + 28, panel.y + panel.h − 20)` 字号 13 颜色 `(0.75, 0.8, 0.9)`（文案不变）。

#### 9.3.5 结算（`end`）

- 面板：`Rect(240, 160, 480, 220)` 保持（无全屏遮罩，沿用）；`ui_end_panel`（128 × 96）九宫格 margins **L18 T18 R18 B32**（端帽 1:1，中段源 92 × 46 → 目标 444 × 170；底 32 px 含装饰条不拉伸）；删除原纯色底 `Color(0.05, 0.06, 0.09, 0.92)` 与 2.0 描边。
- 横幅：`OutcomeName == "Won"` → `ui_end_banner_victory`，否则 → `ui_end_banner_defeat`；三段横拉到 `Rect(240, 160, 480, 32)`（面板顶部整宽，高 32 1:1）：victory 端帽 L8 / R8（中段源 112 → 464）、defeat 端帽 L7 / R6（中段源 115 → 467）。
- 胜负字：`(box.pos + (190, 66))` 字号 34，颜色 胜 `(0.45, 0.95, 0.55)` / 负 `(0.95, 0.35, 0.35)`（`VICTORY` / `DEFEATED` 文案不变），叠在面板贴图之上。
- 统计行：`(box.pos + (40, 114))` 字号 14 颜色 `(0.9, 0.92, 0.96)`；提示行：`(box.pos + (110, 160))` 字号 16 颜色 `(0.9, 0.9, 0.6)`（文案不变）。

### 9.4 界面接入验收口径（IT-003）

| # | 判据（执行 X，观察到 Y） | 类型 | 证据形态 | 状态 |
|---|---|---|---|---|
| UI-AC1 | 在仓库根执行 §12.1 AC-A13 命令 → `ui_ver_090= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1` | 契约 | 命令输出 | 设计轮成立 |
| UI-AC2 | 在仓库根执行 §12.1 AC-A14 命令 → `ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1` | 正常 | 命令输出 | S4 已实现（2026-12-29）：实测 `ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`（证据 `.cache/evidence/IT-003/acceptance-assets.txt`；设计轮现状 `ui_refs= 0`、`ui_dir_ref= 0`） |
| UI-AC3 | 启动客户端走 HUD / 三选一 / 商店 / 结算四页面（或 S6 截图）→ 四页面底板均为对应 `ui_*` 贴图（HUD：`ui_hud_bar_frame` ×2；三选一：`ui_choice_card` + `ui_choice_badge`；商店：`ui_shop_panel` + `ui_shop_row`；结算：`ui_end_panel` + `ui_end_banner_*`），无纯色矩形底板（`client/main.gd` 中界面纯色 `draw_rect` 底板调用 0 处，全屏遮罩除外） | 正常 | S4 / S6 截图 + 代码走查 | S4 已实现（2026-12-29）；四页面截图确认待 S6 |
| UI-AC4 | 以桩数据 / 测试注入 1 个 `EnemyId` 以 `enemy.boss_` 开头的存活敌人（如 `enemy.boss_c1`，`EnemyHp` / `EnemyMaxHp` 可读）→ 顶部居中 `(400, 12)` 显示 160×16 `ui_hud_boss_bar_frame`，且 `ui_hud_boss_bar_fill` 宽度 = `130 × EnemyHp / EnemyMaxHp`；移除该敌人（无 `enemy.boss_` 存活）→ 底框与填充均不绘制 | 正常 / 失败（无 Boss 不绘制） | 桩数据运行输出 / 编辑截图 | S4 已实现（2026-12-29）；Boss 无真实运行时，验收以桩数据 / 编辑截图验证（见 §13 Q-6） |
| UI-AC5 | 视觉项：九宫格 / 三段拉伸观感（端帽不变形、中段无糊边）、XP 分段裁切观感、Boss 血条 3 px 内腔填充观感、文字与贴图叠放可读性 → **未覆盖（待人工看截图）**：由用户看 S6 截图确认并记录截图路径；不作为自动阻塞项 | 视觉（人工） | S6 截图 | 待 S6 |

## 10. 命名 / 路径 / `.import` 规则

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人 | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | `merchant_idle_01.png`（旧固定名 / 首帧） | `client/Art/Sprites/` |
| 主角（动画帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `player_walk_ne_03.png` | `client/Art/Sprites/Player/` |
| 主角（旧固定名） | `player_idle_01.png` | 兼容别名（= `player_idle_s_01.png` 语义） | `client/Art/Sprites/` |
| 武器（大图） | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 武器（手部小图） | `weapon_<id>_hand.png` | `weapon_pistol_hand.png` | `client/Art/Sprites/` |
| 常规敌人（动画帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_b_walk_sw_04.png` | `client/Art/Sprites/Enemies/` |
| 常规敌人（旧固定名） | `enemy_<x>_hit_01.png` | 兼容别名（= `enemy_<x>_hit_s_01.png` 语义） | `client/Art/Sprites/` |
| Boss 敌人（动画帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_boss_c1_idle_e_01.png` | `client/Art/Sprites/Boss/` |
| Boss 敌人（旧固定名） | `enemy_boss_c<n>_hit_01.png` | 兼容别名（= `enemy_boss_c<n>_hit_s_01.png` 语义） | `client/Art/Sprites/` |
| 章节主题门 | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}；32 × 64 俯视 T1 双开滑门） | `door_street_closed.png` | `client/Art/Sprites/Doors/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png`（subway 现行；street 5 张废止历史） | `tile_subway_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 街道道具（楼 / 车） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | `prop_street_car_01_left.png` | `client/Art/Sprites/Props/` |
| 场景整图 | `scene_<theme>_<NN>.png` | `scene_street_01.png` | `client/Art/Sprites/Scenes/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；禁止空格、中文、大写字母与通配符；帧号 `<NN>` 两位数字，从 01 起；动画 `<state>` ∈ {`idle`, `walk`, `hit`}，门 `<state>` ∈ {`closed`, `open`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}。
- 帧号范围：idle `01–02`（2 帧）、walk `01–04`（4 帧）、hit `01–03`（3 帧）；商人 idle `01–04`（4 帧，§5.1）。
- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）；手部武器小图 `weapon_<id>_hand.png` 的 `<id>` 同（pistol / smg / shotgun）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_*` / `enemy_boss_c2_*`。
- 枚举：`<n>` ∈ {`1`, `2`}；`<theme>` ∈ {`street`, `subway`}；`<kind>` ∈ {`floor`, `wall`, `decor`}；道具（仅 `street`，3.4.0 起 18 张）：楼 `building_01`–`building_06`、车右向 `car_01`–`car_06`、车左向 `car_01_left`–`car_06_left`（`prop_street_car_<NN>_left.png` = 车身水平镜像、投影仍在右下）；场景整图当前仅 `scene_street_01.png`（subway 无整图）；`<page>` ∈ {`hud`, `choice`, `shop`, `end`}。
- 路径：现有 6 类、手部武器小图与旧固定名兼容别名 → `client/Art/Sprites/<文件名>.png`；主角动画帧 → `client/Art/Sprites/Player/<文件名>.png`；常规敌人动画帧 → `client/Art/Sprites/Enemies/<文件名>.png`；Boss 动画帧 → `client/Art/Sprites/Boss/<文件名>.png`；章节主题门 → `client/Art/Sprites/Doors/<文件名>.png`；场景图块 → `client/Art/Sprites/Tiles/<文件名>.png`；街道道具 → `client/Art/Sprites/Props/<文件名>.png`；场景整图 → `client/Art/Sprites/Scenes/<文件名>.png`；界面素材 → `client/Art/Sprites/UI/<文件名>.png`；引擎资源路径前缀 `res://Art/Sprites/`。
- 旧固定名兼容规则（写死）：7 张旧固定名（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`、`enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`）保留在 `client/Art/Sprites/` 根目录、不改名不删除，默认朝 S，仅作兼容别名 / 文件缺失回退，不作为渲染主路径；新表现层一律按 `_<dir>_<NN>` 加载（`art/ART.md` §2.4）；`merchant_idle_01.png` 自 3.2.0 起同时为商人 idle 第 1 帧（§5.1）。
- `.import`：每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改）；不得只放 png 不放 `.import`；新增素材落盘后先执行 `godot --headless --path client --import` 生成 `.import`。

## 11. 新增与变更规则

- 新增 / 删除 / 改名素材：先改本契约表，再落文件；资产名、路径与配置 id（`effect`、`weapons[].id`、`enemies[].id`）的映射不得私自更改。
- 现有 21 张已替换为像素霓虹成品，保持文件名与路径不变，画布按本契约新尺寸（§2 总表）变化；§1 现状说明已同步。
- 新增类别（Boss 敌人、场景图块、界面素材）落盘前必须在本契约登记命名、路径、画布与视角；IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）落盘前必须在本契约登记资产名、路径、画布、视角、帧数与锚点；4 张装饰图块同名重出先改本契约状态再落盘。
- 程序侧绘制的素材（8 向动画帧、章节主题门、手部武器小图、street 基础街景整图与独立道具 18 张）以 `art/ART.md` 3.4.0 §6.2 为准（程序化 PIL，脚本 `art/scripts/`）；图块 / 图标 / 界面素材沿用 SDXL 管线（`art/ART.md` §6.1），其中 4 张装饰图块重出实际走程序化 PIL（`art/scripts/draw_tiles_decor.py`，32 × 32、俯视 90°、8–24 色）。
- 受击帧 + 白闪叠层 + 击退口径见 `docs/design/enemy-hurt.md`（0.5.1）；Boss 阶段、攻击与奖励见 `docs/design/roguelike-core.md`；门与场景布局口径见 `art/ART.md` §2.6 / §4.3（3.4.0：门 32 × 64 俯视 T1 双开滑门、绘制位置 `x = exit.x + 28`、`y = exit.y - 32`；street 用基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具按 `RoomId` 随机布局）；界面文字由引擎字体渲染，界面素材不含文字，界面素材接入规格见 §9.3（IT-003）。
- 旧版「本契约不含界面素材」口径已废止（本版起包含界面素材，见 §9）；IT-002「界面渲染接入属后续程序实现」旧口径也已废止，界面素材接入（九宫格 / 三段拉伸、布局、Boss 血条）按 §9.3 执行。
- 素材重出、像素化 / 无缝 / 切图脚本与 Godot 导入已于 2026-12-29 落地（`art-pipeline/scripts/05-screen` ~ `08-ui-build`、`txt2img-sdxl-v3.json`，45 张落盘）；IT-002 新增 415 张与 4 张装饰图块重出已于 2026-12-29 S4 落盘，并已执行 `godot --headless --path client --import` 生成 `.png.import`（退出码 0，419 步 reimport，`missing_import= 0`）；程序侧绘制尺寸与纹理过滤调整属 IT-002 表现层实现。IT-003 口径（2026-12-29 S2 设计，S4 已落盘：2026-12-29）：界面素材接入按 §9.3 执行（12 张全部接入）；手部武器旋转原点 = 握把块中心与 `_hand_offset` 表 B 按 `art/ART.md` 3.1.0 §2.5；受击白闪按 `art/ART.md` §2.7 与 `docs/design/enemy-hurt.md` 0.5.1（近似 body 蒙版含误差范围、α 0.35）；门绘制框按 `art/ART.md` §2.6（`exit + (4, 0)`）；场景亮度修正按 `art/ART.md` §4.3 目标表由 S4 调素材落盘；素材张数仍为 460 张（不增删文件）。
- IT-003 S6 返工（3.2.0 / 0.7.0，S4 返工已落盘，2026-12-29）：新增 6 张（商人 idle 3 新帧 + 街道道具 3 张）使总数 460 → 466；street 5 张 tile 与 `ui_shop_row.png` 同名重出（不增文件数）；受击白闪按近似 body 蒙版（含误差范围）口径（`art/ART.md` 3.2.0 §2.7、`docs/design/enemy-hurt.md` 0.5.1）；商人 4 帧 idle、地面 buff 点显示 64×64、商品行 300 × 16 按 §5.1 / §4 / §9.3.4。
- IT-003 第 9 轮场景重做（3.3.0 / 0.8.0，场景搭建已落盘，2026-12-30）：新增 1 张 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255）使总数 466 → 467；门 4 张同名重出为 32 × 64 俯视 T1 双开滑门（`x = exit.x + 28`、`y = exit.y - 32`）；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；RG-4 判定不变。
- IT-003 第 2 轮场景搭建（3.4.0 / 0.9.0，场景第 2 轮已落盘，2026-12-30）：`Scenes/scene_street_01.png` 改为不含楼 / 车的基础街景（不增数）；新增 / 覆盖 18 个独立楼 / 车道具（楼 6 + 车 12）使总数 467 → 482（+15：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；旧 3 张同名覆盖不增数）；每房间按 `RoomId` 确定性伪随机布局（纯表现，不改碰撞 / 逻辑 / RG）；人物脚底阴影调整重出 408 帧（外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`，不增数）。

## 12. 验收

| 判据 | 执行 | 观察值 |
|---|---|---|
| AC-A1（规格） | 在仓库根执行 §12.1 AC-A1 命令 | `art_exists= 1`、`art_ver_340= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`has_anim_tpl= 1`、`has_new_assets= 1`、`forbidden_old= 0` |
| AC-A2（契约总表） | 在仓库根执行 §12.1 AC-A2 命令 | `assets_doc= 1`、`has_all= 1`、`total_482= 1` |
| AC-A3（落盘配对） | 在仓库根执行 §12.1 AC-A3 命令 | `png_files= 482`、`missing_import= 0` |
| AC-A4（敌人与 Boss 清单） | 在仓库根执行 §12.1 AC-A4 命令 | `enemy_listed= 1`、`boss_listed= 1` |
| AC-A5（敌人与 Boss 落盘） | 在仓库根执行 §12.1 AC-A5 命令 | `enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 5`、`enemy_imports_ok= 365` |
| AC-A6（主角清单与落盘） | 在仓库根执行 §12.1 AC-A6 命令 | `player_listed= 1`、`player_anim= 48`、`player_imports_ok= 48` |
| AC-A7（现有 21 张画布） | 在仓库根执行 §12.1 AC-A7 命令 | `icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5` |
| AC-A8（场景 / 界面 / 旧 Boss 画布） | 在仓库根执行 §12.1 AC-A8 命令 | `tiles_32= 10`、`ui_ok= 12`、`boss_128= 2` |
| AC-A9（8 向动画帧齐全） | 在仓库根执行 §12.1 AC-A9 命令 | `anim_total= 408`、`player_frames= 48`、`enemy_frames= 216`、`boss_frames= 144`、`anim_missing= 0` |
| AC-A10（章节主题门与手部武器） | 在仓库根执行 §12.1 AC-A10 命令 | `doors_ok= 4`、`hand_weapons_ok= 3` |
| AC-A11（全部 PNG 画布尺寸逐类） | 在仓库根执行 §12.1 AC-A11 命令 | `canvas_checked= 482`、`canvas_bad= 0` |
| AC-A12（RGBA 二值 alpha 非空） | 在仓库根执行 §12.1 AC-A12 命令 | `rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482` |
| AC-A13（界面接入规格，文档级） | 在仓库根执行 §12.1 AC-A13 命令 | `ui_ver_090= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1` |
| AC-A14（界面接入运行时，S4 已实现：2026-12-29） | 在仓库根执行 §12.1 AC-A14 命令 | `ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`（S4 实测；设计轮现状 `ui_refs= 0`、`ui_dir_ref= 0`、`boss_bar_rule= 1`） |
| AC-A15（新素材清点，IT-003 S6 返工） | 在仓库根执行 §12.1 AC-A15 命令 | `merchant_frames= 4` |
| AC-A16（街景整图与俯视门清点，IT-003 第 9 轮场景重做） | 在仓库根执行 §12.1 AC-A16 命令 | `scene_ok= 1`、`door_top_ok= 4` |
| AC-A17（街道道具清点，IT-003 第 2 轮场景搭建） | 在仓库根执行 §12.1 AC-A17 命令 | `props_ok= 18` |

- 说明：AC-A1 / A2 / A4 / A13 / A15 为文档级 / 设计级判据（A15 兼查落盘）；AC-A7 / A8 对既有 45 张成立；AC-A14 为 IT-003 界面接入运行时判据，S4 已实现（2026-12-29）并实测通过（`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；AC-A3 / A5 / A6 / A9 / A10 / A11 / A12 已在 2026-12-29 IT-002 S4 落盘（新增 415 张 + 4 张 decor 重出 + Godot 导入）后实测全绿（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）；IT-003 S6 返工将总数 460 → 466（已实测 AC-A1~A15 全 PASS，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；IT-003 第 9 轮场景重做将总数 466 → 467：AC-A1 版本关键字改 3.3.0（`art_ver_330= 1`）、AC-A2 改 `total_467= 1`、AC-A13 版本关键字改 0.8.0（`ui_ver_080= 1`），AC-A3 / A11 / A12 预期值改 467（A11 门画布期望改 32 × 64 并新增场景整图 960 × 540），新增 AC-A16（`scene_ok= 1`、`door_top_ok= 4`）；AC-A4 / A5 / A6 / A7 / A8 / A9 / A10 / A14 命令与预期值不变；IT-003 第 2 轮场景搭建将总数 467 → 482：AC-A1 版本关键字改 3.4.0（`art_ver_340= 1`）、AC-A2 改 `total_482= 1`、AC-A13 版本关键字改 0.9.0（`ui_ver_090= 1`），AC-A3 / A11 / A12 预期值改 482（A11 Props 期望改 18 个新画布），AC-A15 改为 `merchant_frames= 4`（仅商人 4 帧），新增 AC-A17（`props_ok= 18`）；AC-A16 保持 `scene_ok= 1`、`door_top_ok= 4`。
- 现状实测（2026-12-29，IT-002 S4 已落盘）：`png_files= 460`、`missing_import= 0`、`enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 5`、`enemy_imports_ok= 365`、`player_anim= 48`、`player_imports_ok= 48`、`anim_total= 408`、`anim_missing= 0`、`doors_ok= 4`、`hand_weapons_ok= 3`、`canvas_checked= 460`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查）。历史（2026-12-29 IT-001 交付后、IT-002 S4 前）：`png_files= 45`、`missing_import= 0`、`enemy_pngs= 5`（旧固定名兼容别名）、`icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5`、`tiles_32= 10`、`ui_ok= 12`、`boss_128= 2`；旧版 AC-A3/A5 的 `png_files= 45` / `enemy_pngs= 5` 已按本版改写为 460 / 365（含 8 向帧与兼容别名）。IT-003（2026-12-29，S2 设计）：素材张数不变（460 张），AC-A1 版本关键字改为 3.1.0（`art_ver_310= 1`），新增 AC-A13（界面接入规格文档级）与 AC-A14（界面接入运行时，S4 已实现：2026-12-29），界面接入验收表见 §9.4。IT-003 S4 已落盘并实测（2026-12-29，证据 `.cache/evidence/IT-003/acceptance-assets.txt`）：Godot 导入 exit 0（reimport 6 步）；AC-A1~A14 全 PASS（`art_ver_310= 1`、`png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；亮度 `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（墙均值 24.51 / 24.39，装饰均值 7.90 / 13.58 / 8.07 / 7.54，地面最大 20.30）；素材仍 460 张。IT-003 S6 返工（2026-12-29，S4 返工已落盘并实测）：总数 460 → 466（+6：商人 idle 3 新帧 + 街道道具 3 张），street 5 张 tile 与 `ui_shop_row.png` 同名重出；AC-A1 版本关键字改 3.2.0、AC-A2 改 `total_466= 1`、AC-A3 / A11 / A12 预期值改 466、AC-A13 版本关键字改 0.7.0、新增 AC-A15；实测 AC-A1~A15 全 PASS（`art_ver_320= 1`、`total_466= 1`、`png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`ui_ver_070= 1`、`ui_refs= 12`、`merchant_frames= 4`、`props_ok= 3`）；亮度 `floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（street wall 24.48、subway wall 24.39；street decor 16.44 / 8.08；subway decor 8.07 / 7.54；地板 7.43 / 4.11 / 15.66 / 20.30）；Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`。IT-003 第 9 轮场景重做（2026-12-30，3.3.0 / 0.8.0，设计口径，待落盘）：总数 466 → 467（+1：`Scenes/scene_street_01.png`）；门 4 张同名重出为 32 × 64 俯视 T1 双开滑门；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；AC-A1 版本关键字改 3.3.0、AC-A2 改 `total_467= 1`、AC-A3 / A11 / A12 预期值改 467、AC-A13 版本关键字改 0.8.0、新增 AC-A16（`scene_ok= 1`、`door_top_ok= 4`）；落盘后需全量复验 AC-A1~A16（预期 `png_files= 467`、`canvas_checked= 467`、`rgba_ok= 467`、`scene_ok= 1`、`door_top_ok= 4`）。IT-003 场景搭建（2026-12-30，场景搭建已落盘并实测）：总数 467 张已落盘（466 + `Scenes/scene_street_01.png`）；门 4 张 32 × 64 俯视 T1 双开滑门已落盘；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；Godot 导入 exit 0（reimport 5 步，新增 `.import` 1 个：`Scenes/scene_street_01.png.import`）；AC-A1~A16 全 PASS（`art_ver_330= 1`、`total_467= 1`、`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`ui_ver_080= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`props_ok= 3`、`scene_ok= 1`、`door_top_ok= 4`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`。IT-003 第 2 轮场景搭建（2026-12-30，3.4.0 / 0.9.0，设计口径，待落盘）：总数 467 → 482（+15：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；旧 3 张 Props 同名覆盖不增数）；`Scenes/scene_street_01.png` 改为不含楼 / 车的基础街景；独立道具 18 张（楼 6 + 车 12，每房间按 `RoomId` 随机布局）；脚底阴影调整重出 408 帧；AC-A1 版本关键字改 3.4.0、AC-A2 改 `total_482= 1`、AC-A3 / A11 / A12 预期值改 482、AC-A13 版本关键字改 0.9.0、AC-A15 改 `merchant_frames= 4`、新增 AC-A17（`props_ok= 18`）；落盘后需全量复验 AC-A1~A17（预期 `png_files= 482`、`canvas_checked= 482`、`rgba_ok= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`）。IT-003 场景第 2 轮（2026-12-30，场景第 2 轮已落盘并实测）：总数 482 张已落盘（467 + 15 张新增：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6）；`scene_street_01.png` 已改为基础街景（不含楼 / 车）；独立道具 18 张已落盘；脚底阴影重出 408 帧；Godot 导入 exit 0（reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；既有 `.import` 内容变化 0）；AC-A1~A17 全 PASS（`art_ver_340= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_090= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`。

### 12.1 验收命令（在仓库根执行）

```powershell
# AC-A1 规格：art/ART.md 3.4.0 含像素霓虹口径、64/32 画布、8 向命名模板与新素材名，旧写实禁令句命中 0
python -c "t=open('art/ART.md',encoding='utf-8').read(); bad=['不使用像素风','禁止高饱和霓虹','禁止场景地板','禁止 UI']; anim=['player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>']; new=['weapon_<id>_hand.png','door_<theme>_<state>.png','door_street_closed.png','door_subway_open.png','scene_street_01.png','prop_street_car_01_left.png']; print('art_exists= 1'); print('art_ver_340= %d'%int('版本：3.4.0' in t)); print('has_pixel= %d'%int('像素' in t)); print('has_64= %d'%int(('64 × 64' in t) or ('64×64' in t))); print('has_32= %d'%int(('32 × 32' in t) or ('32×32' in t))); print('has_neon_palette= %d'%int('霓虹色板' in t)); print('has_anim_tpl= %d'%int(all(k in t for k in anim))); print('has_new_assets= %d'%int(all(k in t for k in new))); print('forbidden_old= %d'%sum(t.count(b) for b in bad))"

# AC-A2 契约总表：覆盖现有类别 + 8 向动画帧 + 章节主题门 + 手部武器 + 街道道具（18）+ 场景整图，合计 482
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['skill_','buff_','merchant_idle_01','merchant_idle_04','player_idle_01','player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','weapon_pistol_hand','enemy_a_hit_01','enemy_<x>_idle_<dir>_<NN>','enemy_<x>_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c1','enemy_boss_c1_hit_01','enemy_boss_c<n>_idle_<dir>_<NN>','enemy_boss_c<n>_walk_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>','door_street_closed','door_subway_open','tile_street_floor_01','ui_choice_card','prop_street_car_01','prop_street_car_01_left','prop_street_car_06','prop_street_building_01','prop_street_building_06','scene_street_01']; print('assets_doc= 1'); print('has_all= %d'%int(all(k in t for k in ks))); print('total_482= %d'%int('| 482 |' in t))"

# AC-A3 落盘配对：client/Art/Sprites 下全部 png 与 .import 成对（IT-003 第 2 轮场景搭建后预期 482）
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

# AC-A11 全部 PNG 画布尺寸逐类：主角 / 常规敌人 / 商人 idle 帧 64×64、Boss 128×128、门 32×64、场景整图 960×540、楼 72×72 / 72×104 / 104×72 / 104×104、车 72×40、图块 / 图标 32×32、手部武器 16×16、武器大图 64×32、界面按 §9
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; pm={'prop_street_building_01.png':(72,72),'prop_street_building_02.png':(72,104),'prop_street_building_03.png':(104,72),'prop_street_building_04.png':(72,72),'prop_street_building_05.png':(72,72),'prop_street_building_06.png':(104,104)}; sub=[(f,(64,64)) for f in glob.glob(d+'Player/*.png')+glob.glob(d+'Enemies/*.png')]+[(f,(128,128)) for f in glob.glob(d+'Boss/*.png')]+[(f,(32,64)) for f in glob.glob(d+'Doors/*.png')]+[(f,(960,540)) for f in glob.glob(d+'Scenes/*.png')]+[(f,(32,32)) for f in glob.glob(d+'Tiles/*.png')]+[(f,(72,40)) for f in glob.glob(d+'Props/prop_street_car_*.png')]+[(d+'Props/'+k,v) for k,v in pm.items()]; root=glob.glob(d+'*.png'); sub+=[(f,(32,32)) for f in root if os.path.basename(f).startswith(('skill_','buff_'))]; sub+=[(f,(16,16)) for f in root if os.path.basename(f).startswith('weapon_') and f.endswith('_hand.png')]; sub+=[(f,(64,32)) for f in root if os.path.basename(f).startswith('weapon_') and not f.endswith('_hand.png')]; sub+=[(f,(64,64)) for f in root if os.path.basename(f) in ('merchant_idle_01.png','merchant_idle_02.png','merchant_idle_03.png','merchant_idle_04.png','player_idle_01.png','enemy_a_hit_01.png','enemy_b_hit_01.png','enemy_c_hit_01.png')]; sub+=[(f,(128,128)) for f in root if os.path.basename(f) in ('enemy_boss_c1_hit_01.png','enemy_boss_c2_hit_01.png')]; sub+=[(d+'UI/'+k+'.png',v) for k,v in ui.items()]; ex=[x for x in sub if os.path.exists(x[0])]; bad=[x[0] for x in ex if Image.open(x[0]).size!=x[1]]; print('canvas_checked= %d'%len(ex)); print('canvas_bad= %d'%len(bad))"

# AC-A12 全部 PNG：RGBA、二值 alpha（仅 0 / 255）、非空（不透明像素 > 0）
python -c "from PIL import Image; import glob; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); r=lambda f: Image.open(f).mode=='RGBA'; b=lambda f: all(v in (0,255) for v in Image.open(f).getchannel('A').getdata()); n=lambda f: any(v>0 for v in Image.open(f).getchannel('A').getdata()); print('rgba_ok= %d'%sum(1 for f in fs if r(f))); print('alpha_binary_ok= %d'%sum(1 for f in fs if b(f))); print('nonempty= %d'%sum(1 for f in fs if n(f)))"

# AC-A13 界面接入规格（文档级）：roguelike-assets.md 0.9.0 含 12 张 UI 素材名、四页面 margins、Boss 血条规则
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); names=['ui_hud_bar_frame','ui_hud_bar_fill_hp','ui_hud_bar_fill_xp','ui_hud_boss_bar_frame','ui_hud_boss_bar_fill','ui_choice_card','ui_choice_badge','ui_shop_panel','ui_shop_row','ui_end_panel','ui_end_banner_victory','ui_end_banner_defeat']; mg=['L19 T21 R19 B14','L28 T28 R29 B28','L18 T18 R18 B32','左帽 5','右帽 12','端帽 L6 / R8','L8 / R8','L7 / R6']; print('ui_ver_090= %d'%int('版本：0.9.0' in t)); print('ui_spec= %d'%int(all(n in t for n in names))); print('ui_margins= %d'%int(all(m in t for m in mg))); print('boss_rule= %d'%int(('enemy.boss_' in t) and ('(400, 12, 160, 16)' in t)))"

# AC-A14 界面接入运行时（IT-003 S4 已实现：2026-12-29）：client/main.gd 引用 12 张 ui_ 素材 + Sprites/UI 路径 + Boss 血条前缀规则
python -c "t=open('client/main.gd',encoding='utf-8').read(); names=['ui_hud_bar_frame','ui_hud_bar_fill_hp','ui_hud_bar_fill_xp','ui_hud_boss_bar_frame','ui_hud_boss_bar_fill','ui_choice_card','ui_choice_badge','ui_shop_panel','ui_shop_row','ui_end_panel','ui_end_banner_victory','ui_end_banner_defeat']; print('ui_refs= %d'%sum(1 for n in names if n in t)); print('ui_dir_ref= %d'%int('Sprites/UI' in t)); print('boss_bar_rule= %d'%int('enemy.boss_' in t))"

# AC-A15 新素材清点（IT-003 S6 返工）：商人 idle 4 帧齐全、配 .import、画布正确（Props 清点见 AC-A17）
python -c "from PIL import Image; import os; d='client/Art/Sprites/'; mf=['%smerchant_idle_%02d.png'%(d,i) for i in range(1,5)]; print('merchant_frames= %d'%sum(1 for f in mf if os.path.exists(f) and os.path.exists(f+'.import') and Image.open(f).size==(64,64)))"

# AC-A16 街景整图与俯视门清点（IT-003 第 9 轮场景重做）：scene_street_01.png 960×540 RGBA + 门 4 张 32×64 且配 .import
python -c "from PIL import Image; import os; d='client/Art/Sprites/'; sf=d+'Scenes/scene_street_01.png'; sc=os.path.exists(sf) and os.path.exists(sf+'.import') and Image.open(sf).mode=='RGBA' and Image.open(sf).size==(960,540); df=['%sDoors/door_%s_%s.png'%(d,t,s) for t in ('street','subway') for s in ('closed','open')]; print('scene_ok= %d'%int(sc)); print('door_top_ok= %d'%sum(1 for f in df if os.path.exists(f) and os.path.exists(f+'.import') and Image.open(f).size==(32,64)))"

# AC-A17 街道道具清点（IT-003 第 2 轮场景搭建）：18 个 Props（楼 6 + 车 12）齐全、配 .import、画布符合
python -c "from PIL import Image; import os; d='client/Art/Sprites/Props/'; pm={'prop_street_building_01.png':(72,72),'prop_street_building_02.png':(72,104),'prop_street_building_03.png':(104,72),'prop_street_building_04.png':(72,72),'prop_street_building_05.png':(72,72),'prop_street_building_06.png':(104,104)}; pm.update({('prop_street_car_%02d%s.png'%(i,sfx)):(72,40) for i in range(1,7) for sfx in ('','_left')}); print('props_ok= %d'%sum(1 for k,wh in pm.items() if os.path.exists(d+k) and os.path.exists(d+k+'.import') and Image.open(d+k).size==wh))"
```

## 13. 待确认

| # | 待确认项 | 说明 | 当前处置 | 需谁拍板 |
|---|---|---|---|---|
| Q-1 | pixel-art-xl 许可证待确认 | 像素霓虹风出图依赖 `pixel-art-xl.safetensors`（`art-pipeline/ComfyUI/models/loras/`），许可证字段「待填」；若最终不可商用须更换 LoRA 并重出 | 2026-12-29 用户裁定：先用并登记风险，记入交接遗留 | 本人 / 合规 |
| Q-2 | 像素化 / 图块无缝 / 界面切图脚本与引擎导入命令（已落地） | `art-pipeline/scripts/` 已补齐 05-screen / 06-pixelize / 07-tile-seamless / 08-ui-build（配合 00–04、99），v3 工作流 `txt2img-sdxl-v3.json` 已落地；`godot --headless --path client --import` 已生成 24 个新 `.png.import`（`missing_import= 0`） | 2026-12-29 已完成并验收（05–08 脚本 + v3 工作流 + Godot 导入） | 本人 |
| Q-3 | 装饰图块视角偏差（4 张：`tile_street_decor_01`、`tile_street_decor_02`、`tile_subway_decor_01`、`tile_subway_decor_02`） | 4 张装饰图块（`client/Art/Sprites/Tiles/tile_street_decor_01/02.png`、`tile_subway_decor_01/02.png`）为正面 / 俯视混合，与俯视（正上方 90°）口径不符；2026-12-29 用户裁定下一轮重出 | IT-002 已纳入并完成：按俯视（正上方 90°）口径同名同路径重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32，8–24 色，`art/ART.md` §4.3），2026-12-29 S4 已落盘并验收通过（`canvas_bad= 0`、`color_bad= 0`）；已关闭 | 本人 |
| Q-4 | Boss 8 向动画帧本轮无运行时消费者 | Boss 程序（`boss` 房 / Boss 行为 / 配置与 schema 落盘）属 IT-001 遗留，IT-002 不实现；Boss 8 向动画帧 144 张与旧固定名兼容别名 2 张按契约出图，本轮无法实机验证，验收仅到素材级（§12 AC-A5 / AC-A9 / AC-A11 / AC-A12） | 素材按契约落盘，运行时接入随 Boss 程序后续轮次 | 本人 |
| Q-5 | 旧固定名 7 张兼容别名保留 | `player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png` 保留为兼容别名（默认朝 S，非渲染主路径，仅 `_<dir>_<NN>` 缺失时回退），不删除不改名；`art/ART.md` §2.4 已写死 | 保留；后续如需清理另开任务 | 本人 |
| Q-6 | Boss 血条无真实运行时消费者 | Boss 程序（`boss` 房 / 行为 / 配置）属 IT-001 遗留，IT-003 不实现；血条显示规则（存活敌人中首个 `EnemyId` 以 `enemy.boss_` 开头者）无法在真实 run 触发，验收以桩数据 / 编辑截图验证（§9.4 UI-AC4） | S4 已按 §9.3.2.1 规格实现（2026-12-29）；桩数据验证；真实运行时随 Boss 程序后续轮次 | 本人 |
| Q-7 | XP 分段条按比例裁切观感 | `ui_hud_bar_fill_xp` 为 4 段非等距分隔条（暗分隔 x≈7/19/28/52），按比例裁宽并拉伸到内腔宽后分隔线变宽（约 3.5×）、裁切点可能落在分隔线附近 | S4 已按 §9.3.2 规则实现（2026-12-29）；S6 截图人工确认观感；不作为阻塞项 | 本人 |
| Q-8 | 门嵌墙口径（已拍板） | 门贴图画布中心对齐 `exit + (4, 0)`（代码右移 4 px），可见门框 x 约 876..932、右缘嵌入右墙 4 px；进入判定仍 RG-4（`doorRadius` 32）不变；门贴图为四边闭合方环、无西侧缺口，本轮不改贴图，以「门框右缘嵌入右墙 + 门洞朝西（朝房间内）」位置口径表达 | 2026-12-29 用户 S2 拍板（代码右移 4 px），S4 已按规格实现（2026-12-29）；贴图形态如需缺口另开任务；2026-12-30 第 9 轮场景重做：门重做为 32 × 64 俯视 T1 双开滑门，绘制位置改为 `x = exit.x + 28`、`y = exit.y - 32`（占满右墙带 928–959），旧 `exit + (4, 0)` 口径作废，RG-4 判定不变（见 Q-11） | 本人 |
| Q-9 | 白闪 body 蒙版为近似实现（S5 F-01） | 白闪叠层 body 蒙版为「形态学 + 颜色」近似启发式，与 3.1.0「仅覆盖 body 像素 / 排除 2 圈发光环 / 保留 1 px 外轮廓」有可测偏差：发光环误覆 0.2–7.8% opaque（峰值 `enemy_a_hit_ne_01` 107 px = 7.75%）、body 漏覆 0.8–9.3% body（峰值 `enemy_b_hit_ne_01` 99 px = 9.3%）、Boss 腐蚀深度曾为 e4（比常规敌人多剥 1 px）、body 最外 1 px 外轮廓被覆盖；数值判据（阴影 0 覆盖、蒙版面积 57–77%、对比度 ≥ 5.8）达标 | 2026-12-29 用户裁定「接受近似，修正口径与注释」：已按近似 body 蒙版（含误差范围）口径修订 `art/ART.md` 3.2.0 §2.7 与 `docs/design/enemy-hurt.md` 0.5.1（发光环误覆 ≤8% opaque、body 漏覆 ≤10% body、阴影 0 覆盖、蒙版面积 57–77%、对比度 ≥ 5.8、α 0.35；Boss 与常规敌人腐蚀深度统一 1 圈 e3）；代码注释与 `main.gd` e3 统一由 S6 返工实现轮次修正 | 本人 |
| Q-10 | S6 用户视觉反馈返工待复看确认（可选登记） | 用户 2026-12-29 看 S6 截图后提出 4 点：背景需赛博街道（车 / 建筑）、buff 图标太小、商店界面文字与武器间大横条样式、商人需动画；本轮按 3.2.0 / 0.7.0 设计口径返工（street 5 张 tile 重出 + 街道道具 3 张、buff 点显示 64×64、`ui_shop_row` 新样式 + 商品行 300 × 16、商人 4 帧 idle），素材已落盘（S4 返工，2026-12-29）、代码待接入 | S4 返工已落盘（2026-12-29）：素材 466 张已落盘（6 张新增 + street 5 张 tile 与 `ui_shop_row` 重出）、AC-A1~A15 全 PASS；代码接入与实机后由 S6 复看确认 | 本人 |
| Q-11 | 背景 / 门 / 街车重做（第 9 轮概念定稿） | 用户 2026-12-30 确认背景风格定稿：**A 简洁夜城** + 6 座俯视楼 + 6 种俯视车 + S 弯街道 + 俯视红绿灯 + 立体底商墙带 + **T1 双开滑门（俯视、贴右墙带）**；要求「废弃现在的背景、门和街道上的车（重做）」：street 改单张场景整图 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255，`art/scripts/draw_scene_street.py`）、门 4 张重做为 32 × 64 俯视 T1 双开滑门（位置 `x = exit.x + 28`、`y = exit.y - 32`）、street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；总数 466 → 467 | 设计口径已写入 `art/ART.md` 3.3.0 与本契约 0.8.0（§8.3 / §8.5 / §12 AC-A16）；S4 已落盘（2026-12-30，场景搭建）：素材 467 张已落盘（`scene_street_01.png` + 4 张 32 × 64 俯视门）、AC-A1~A16 全 PASS（`scene_ok= 1`、`door_top_ok= 4`、`png_files= 467`、`canvas_bad= 0`）；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`；代码接入与实机后由 S6 复看确认；2026-12-30 第 2 轮场景搭建（见 Q-12）：street 整图改为不含楼 / 车的基础街景 + 18 个独立楼 / 车道具（每房间按 `RoomId` 随机布局），旧「6 楼 / 6 车烘焙进整图」口径作废 | 本人 |
| Q-12 | S6 复看反馈：楼 / 车每房间随机位置 + 人物影子调整（2026-12-30） | 用户 2026-12-30 看场景搭建截图反馈：「场景效果不错；希望每个场景中车的位置和建筑的位置都是随机的；人的影子有点突兀（需要调整）。」：street 整图拆为**基础街景** `Scenes/scene_street_01.png`（移除 6 楼 / 6 车，门位留墙带）+ **18 个独立楼 / 车道具**（楼 6 + 车 12，每房间按 `RoomId` 确定性伪随机布局：楼 6 座 6 型各 1、x ∈ [40, 876]、顶部 y ∈ [44, 64]、间距 ≥ 12 px、底边 + 阴影 ≤ 195；车 6 辆 6 型、x ∈ [72, 720]、y ∈ 208..420、避让斑马线 x 788..852 / 停止线 / 红绿灯 / 门区 x ≥ 740、朝向随机左 / 右）；人物脚底阴影改外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`（408 帧重出）；玩家接触半径提示圆填充透明度 0.25 → 0.10；素材总数 467 → 482 | 设计口径已写入 `art/ART.md` 3.4.0 与本契约 0.9.0（§8.4 / §8.5 / §12 AC-A17）；S4 已落盘（场景第 2 轮，2026-12-30）：素材 482 张已落盘（18 个独立楼 / 车道具 + 基础街景）、AC-A1~A17 全 PASS（`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`、`png_files= 482`、`canvas_bad= 0`）；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`；代码接入与实机后由 S6 复看确认 | 本人 |
| Q-13 | 白闪近似蒙版面积包络收尾裁到 body（S6 R-11 / S5 F-1） | `client/main.gd` 白闪面积包络收尾（>77% 时按行序裁 glow 色蒙版像素）在 9 帧 `enemy_boss_c1` 实际裁掉 **335 px** 内部 body 像素（颜色 `#5c268c` / `#9d4edd`，与 Boss 本体同色；因 e3 已剔除全部发光环像素，蒙版内发光色即 body）；裁后数值均在容差内：body 漏覆 1.22–2.44%（max 2.44% ≤10%）、阴影 0 覆盖、蒙版面积 60.10–77.00%、发光环误覆 ≤7.94%、对比度 5.831 均达标 | 用户 2026-12-30 裁定：接受该偏差并登记（保留面积包络收尾 clamp；QA 改判通过后进入 S7）；处置：保留 clamp；Boss 程序后续迭代可复核 | 本人 |

- 变更记录：0.5.0 → 0.6.0（IT-003，2026-12-29 S2 设计）：新增 §9.3 界面素材接入规格（HUD / Boss 血条 / 三选一 / 商店 / 结算的槽位、margins、填充与文字位置；12 张全部接入、无纯色矩形底板）与 §9.4 界面接入验收口径（UI-AC1~UI-AC5）；§2 / §6.2 手部武器旋转原点改为握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`）；§2 / §8.3 章节主题门画布中心改为 `exit + (4, 0)`（右移 4 px 嵌入右墙，进入判定仍 RG-4）；§12 验收 AC-A1 版本关键字改 3.1.0、新增 AC-A13 / AC-A14；§11 同步界面渲染接入口径（废止「界面渲染接入属后续程序实现」旧口径）；§13 新增 Q-6 ~ Q-8。素材张数仍 460 张，未增删文件。
- 状态同步记录（2026-12-29，IT-003 S4 已落盘）：§9.2 / §9.3 / §9.4 / §11 / §12 状态文字同步为「S4 已实现 / 已落盘」并补实测值（AC-A1~A14 全 PASS、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`art_ver_310= 1`、`png_files= 460`、`missing_import= 0`、`canvas_bad= 0`；亮度 `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`；证据 `.cache/evidence/IT-003/acceptance-assets.txt`）；Q-6 / Q-7 / Q-8 处置补「S4 已按规格实现」注记（结论不变）；规格、数值与验收命令语义未改，版本保持 0.6.0。
- 变更记录：0.6.0 → 0.7.0（IT-003 S6 返工，2026-12-29，设计口径，待落盘）：§2 资产总表总数 460 → 466，商人 1 张 → idle 4 帧、新增街道道具 3 张行；§5.1 商人改 4 帧 idle 动画（`merchant_idle_01..04.png`，4 帧 × 300 ms，脚底枢轴 `(32, 52)`，`art/scripts/draw_merchant.py`）；新增 §8.4 街道道具（`prop_street_car_01/02` 64 × 32、`prop_street_building_01` 64 × 64，`Props/`，摆放与层级引用 `art/ART.md` 3.2.0）；§8.2 street 5 张 tile 同名重出程序化街景（`art/scripts/draw_tiles_street.py`，subway 5 张不变）；§4 buff 图标显示 64×64（2× 最近邻）；§9.2 / §9.3.4 `ui_shop_row` 新样式与商品行 300 × 16（首行 `(240, 164, 300, 16)`，逐行 +66，端帽 左 6 / 右 8）；§10 命名新增 `prop_<theme>_<name>.png` 与商人 `merchant_idle_<NN>.png`；§12 验收更新至 466（AC-A1 `art_ver_320`、AC-A2 `total_466`、AC-A3 / A11 / A12 466、AC-A13 `ui_ver_070`、新增 AC-A15 `merchant_frames= 4` / `props_ok= 3`）；§13 新增 Q-9（白闪近似 body 蒙版，S5 F-01）与 Q-10（S6 视觉反馈返工待复看）；§11 同步 S6 返工口径；引用同步 `art/ART.md` 3.2.0 与 `enemy-hurt.md` 0.5.1。
- 状态同步记录（2026-12-29，IT-003 S6 返工设计）：§1 / §2 / §5.1 / §8.2 / §8.4 / §9.2 / §9.3.4 / §10 / §11 / §12 状态文字同步为「3.2.0 / 0.7.0 设计口径，待落盘」；§12 验收预期值更新为 466 并新增 AC-A15；规格、数值与既有验收命令语义除版本关键字与总数外未改；版本 0.6.0 → 0.7.0。
- 状态同步记录（2026-12-29，IT-003 S4 返工已落盘）：§1 / §2 / §5.1 / §8.2 / §8.4 / §9.2 / §11 / §12 状态文字同步为「已落盘 / 已实现（S4 返工，2026-12-29）」并补实测值（Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个：3 个商人帧 + 3 个 Props；AC-A1~A15 全 PASS：`art_ver_320= 1`、`total_466= 1`、`png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`ui_ver_070= 1`、`ui_refs= 12`、`merchant_frames= 4`、`props_ok= 3`；亮度 `floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`；street wall 24.48、subway wall 24.39；street decor 16.44 / 8.08；subway decor 8.07 / 7.54；地板 7.43 / 4.11 / 15.66 / 20.30；素材 466 张；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；Q-10 处置补「S4 返工已落盘（2026-12-29）」；规格、数值与验收命令语义未改，版本保持 0.7.0。
- 变更记录：0.7.0 → 0.8.0（IT-003 第 9 轮场景重做，2026-12-30，设计口径，待落盘）：§2 资产总表总数 466 → 467，新增场景整图行（`Scenes/scene_street_01.png` 960 × 540）、门画布改 32 × 64、street 5 张 tile 与 Props 3 张状态改废止；§8.1 street 主色配比改 A 简洁夜城；§8.2 street 5 张 tile 改废止说明、铺法 / 层级 / 主题组合改 subway 专用；§8.3 门改写为 32 × 64 俯视 T1 双开滑门（位置 `x = exit.x + 28`、`y = exit.y - 32`）；§8.4 Props 改废止说明；新增 §8.5 街景整图；§10 新增 `scene_<theme>_<NN>.png` → `Scenes/`，门尺寸 / 规则更新；§11 同步；§12 验收更新至 467（AC-A1 `art_ver_330`、AC-A2 `total_467`、AC-A3 / A11 / A12 467、AC-A13 `ui_ver_080`、新增 AC-A16 `scene_ok= 1` / `door_top_ok= 4`）；§13 新增 Q-11，Q-8 处置同步；引用同步 `art/ART.md` 3.3.0。
- 状态同步记录（2026-12-30，IT-003 第 9 轮场景重做设计）：§1 / §2 / §8 / §10 / §11 / §12 / §13 状态文字同步为「3.3.0 / 0.8.0 设计口径，待落盘」；§12 验收预期值更新为 467 并新增 AC-A16；规格、数值与既有验收命令语义除版本关键字、总数与门画布外未改；版本 0.7.0 → 0.8.0。
- 状态同步记录（2026-12-30，IT-003 场景搭建已落盘）：§1 / §2 / §8.3 / §8.5 / §11 / §12 状态文字同步为「已落盘（场景搭建，2026-12-30）」并补实测值（`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`scene_ok= 1`、`door_top_ok= 4`；Godot 导入 exit 0，reimport 5 步，新增 `.import` 1 个；`check_art_metrics.py` exit 0 五项全 1；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）；Q-11 处置补「S4 已落盘（2026-12-30，场景搭建）」；规格、数值与验收命令语义未改，版本保持 0.8.0。
- 变更记录：0.8.0 → 0.9.0（IT-003 第 2 轮场景搭建，2026-12-30，设计口径，待落盘）：§2 资产总表总数 467 → 482，街道道具行改 18 张（楼 6 + 车 12）、场景整图行改基础街景（不含楼 / 车）；§8.4 重写为 18 个独立楼 / 车道具（画布 / 本体 / 阴影扩展 / 配色 / 阴影色 `#10151d` / 左向 `_left` 规则，旧 3 张同名覆盖为新版 + 新增 15 张）；§8.5 改基础街景 + 每房间按 `RoomId` 随机布局（楼 / 车边界 / 避让 / 朝向 / 层级）与验收；§10 新增 `prop_street_car_<NN>_left.png` 与 18 道具命名；§11 同步；§12 验收更新至 482（AC-A1 `art_ver_340`、AC-A2 `total_482`、AC-A3 / A11 / A12 482、AC-A13 `ui_ver_090`、AC-A15 改 `merchant_frames= 4`、新增 AC-A17 `props_ok= 18`）；§13 新增 Q-12，Q-11 处置同步；引用同步 `art/ART.md` 3.4.0。
- 状态同步记录（2026-12-30，IT-003 第 2 轮场景搭建设计）：§1 / §2 / §8.4 / §8.5 / §10 / §11 / §12 / §13 状态文字同步为「3.4.0 / 0.9.0 设计口径，待落盘」；§12 验收预期值更新为 482 并新增 AC-A17；规格、数值与既有验收命令语义除版本关键字、总数与道具画布外未改；版本 0.8.0 → 0.9.0。
- 状态同步记录（2026-12-30，IT-003 场景第 2 轮已落盘）：§1 / §2 / §8.4 / §8.5 / §11 / §12 状态文字同步为「已落盘（场景第 2 轮，2026-12-30）」并补实测值（`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`；Godot 导入 exit 0，reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；`check_art_metrics.py` exit 0 五项全 1；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；Q-12 处置补「S4 已落盘（场景第 2 轮，2026-12-30）」；规格、数值与验收命令语义未改，版本保持 0.9.0。
