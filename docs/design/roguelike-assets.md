# roguelike-assets（肉鸽素材清单契约）

状态：已评审
负责人：本人
范围：roguelike 玩法（`docs/design/roguelike-core.md`）的全部 2D 素材——现有 6 类（技能图标、buff 图标、商人、主角、武器、敌人）+ 新增 3 类（Boss 敌人、场景图块、界面素材），共 45 张；美术风格、画布、视角与命名总规则见 `art/ART.md`
关联设计：`docs/design/roguelike-core.md`、`art/ART.md`、`docs/design/enemy-hurt.md`
版本：0.4.0

## 1. 契约说明

- 本表是 roguelike 玩法素材的**唯一命名 / 路径 / 画布 / 视角契约**，程序、策划、美术并行开发均以本表为准。
- 落盘目录统一在 `client/Art/Sprites/` 下：
  - `client/Art/Sprites/`：技能图标、buff 图标、商人、主角、武器、常规敌人、Boss 敌人（沿用现有目录，文件名不变）；
  - `client/Art/Sprites/Tiles/`：场景图块（新增子目录）；
  - `client/Art/Sprites/UI/`：界面素材（新增子目录）。
  - 下表路径以仓库根为基准，引擎资源路径为 `res://Art/Sprites/<相对路径>`。
- 每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改、禁止只放 png 不放 `.import`）。
- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；详细规则见 §10；画布、视角、霓虹色板、禁止项细则以 `art/ART.md`（2.0.0）为准，本契约不重复定义。
- 现状（2026-12-29，IT-001 交付后）：`client/Art/Sprites/` 共 45 张 png + 45 个 `.png.import`，均按像素霓虹画布落盘——21 张按新画布同名同路径重出 + 24 张新增（Boss 2 + 场景图块 10 + 界面 12）；实测 `png_files= 45`、`missing_import= 0`，代码引用路径不变。
- 历史留档：T-GAME-ART-1 / 2 / 3（2026-12-28 ~ 29）写实风占位与替换记录见 `docs/evidence/art/` 与 git 历史；写实规格已于 2026-12-29 废弃（`art/ART.md` §8）。

## 2. 资产总表

| 类别 | 数量 | 画布（px） | 视角 | 命名格式 | 路径模板 | 当前状态 |
|---|---|---|---|---|---|---|
| 技能图标 | 10（上限 10） | 32 × 32 | 正面图标 | `skill_<effect>.png` | `client/Art/Sprites/skill_<effect>.png` | 10 张已落盘（像素霓虹） |
| buff 图标 | 3 | 32 × 32 | 正面图标 | `buff_<effect>.png` | `client/Art/Sprites/buff_<effect>.png` | 3 张已落盘（像素霓虹） |
| 商人 | 1 | 64 × 64 | 俯视（8 向，默认朝 S） | `merchant_idle_01.png` | `client/Art/Sprites/merchant_idle_01.png` | 1 张已落盘（像素霓虹） |
| 主角 | 1 | 64 × 64 | 俯视（8 向，默认朝 S） | `player_idle_01.png` | `client/Art/Sprites/player_idle_01.png` | 1 张已落盘（像素霓虹） |
| 武器 | 3 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | `client/Art/Sprites/weapon_<id>.png` | 3 张已落盘（像素霓虹） |
| 敌人 | 3 | 64 × 64 | 俯视（8 向，默认朝 S） | `enemy_<x>_hit_01.png` | `client/Art/Sprites/enemy_<x>_hit_01.png` | 3 张已落盘（像素霓虹） |
| Boss 敌人 | 2 | 128 × 128 | 俯视（8 向，默认朝 S） | `enemy_boss_c<n>_hit_01.png` | `client/Art/Sprites/enemy_boss_c<n>_hit_01.png` | 2 张已落盘（像素霓虹） |
| 场景图块 | 10（每章 5） | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png` | `client/Art/Sprites/Tiles/tile_<theme>_<kind>_<NN>.png` | 10 张已落盘（像素霓虹） |
| 界面素材 | 12（4 页） | 见 §9（16 × 16 至 160 × 128，边长为 8 的整数倍） | 正面（无透视） | `ui_<page>_<element>.png` | `client/Art/Sprites/UI/ui_<page>_<element>.png` | 12 张已落盘（像素霓虹） |
| 合计 | 45 | — | — | — | — | 45 张已落盘（21 重出 + 24 新增，均配 `.png.import`） |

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

## 5. 角色（商人 / 主角，2 张）

### 5.1 商人（1 张）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 来源配置 | 说明 |
|---|---|---|---|---|---|---|
| `merchant_idle_01` | `client/Art/Sprites/merchant_idle_01.png` | 64 × 64 | 俯视（8 向口径，默认朝 S） | 契约固定名，无方向后缀 | `shared/data/roguelike.json` → `merchant` | 唯一商人，`shop` 房间出现；已按像素霓虹画布重出落盘 |

### 5.2 主角（1 张）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 说明 |
|---|---|---|---|---|---|
| `player_idle_01` | `client/Art/Sprites/player_idle_01.png` | 64 × 64 | 俯视（8 向口径，默认朝 S） | 契约固定名，无方向后缀 | 唯一主角待机帧（朝 S）；已按像素霓虹画布重出落盘 |

## 6. 武器（`weapon_<id>`，3 张）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol` | `client/Art/Sprites/weapon_pistol.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg` | `client/Art/Sprites/weapon_smg.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun` | `client/Art/Sprites/weapon_shotgun.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（像素霓虹） |

## 7. 敌人与 Boss 敌人（5 张）

### 7.1 常规敌人（3 张）

| # | 敌人 id | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|
| 1 | `enemy.a` | `enemy_a_hit_01` | `client/Art/Sprites/enemy_a_hit_01.png` | 64 × 64 | 俯视（8 向口径，默认朝 S） | 已落盘（像素霓虹） |
| 2 | `enemy.b` | `enemy_b_hit_01` | `client/Art/Sprites/enemy_b_hit_01.png` | 64 × 64 | 俯视（8 向口径，默认朝 S） | 已落盘（像素霓虹） |
| 3 | `enemy.c` | `enemy_c_hit_01` | `client/Art/Sprites/enemy_c_hit_01.png` | 64 × 64 | 俯视（8 向口径，默认朝 S） | 已落盘（像素霓虹） |

### 7.2 Boss 敌人（2 张）

| # | 章节 | 敌人 id | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `chapter.1` 街区 | `enemy.boss_c1` | `enemy_boss_c1_hit_01` | `client/Art/Sprites/enemy_boss_c1_hit_01.png` | 128 × 128 | 俯视（8 向口径，默认朝 S） | 已落盘（像素霓虹） |
| 2 | `chapter.2` 地铁站 | `enemy.boss_c2` | `enemy_boss_c2_hit_01` | `client/Art/Sprites/enemy_boss_c2_hit_01.png` | 128 × 128 | 俯视（8 向口径，默认朝 S） | 已落盘（像素霓虹） |

- 敌人 id 取自 `shared/data/combat.json` 的 `enemies[].id`；资产名按 `art/ART.md` §5 敌人命名格式（`.` 换 `_`，`<state>` = `hit`，`<NN>` = `01`）。
- 每章 1 个 Boss、共 2 个：`chapter.1` → `enemy.boss_c1`、`chapter.2` → `enemy.boss_c2`；Boss 数值、阶段与攻击规则见 `docs/design/roguelike-core.md`，本契约只定素材名、路径、画布与视角。
- Boss 画布 128 × 128 为常规敌人 64 × 64 的 2 × 2 倍面积（像素密度不变）；阶段切换由表现层着色 / 闪白表达，不新增帧。
- 受击闪白规则与表现见 `docs/design/enemy-hurt.md`；本契约只定义素材名、路径、画布与视角。

## 8. 场景图块（`tile_<theme>_<kind>_<NN>`，2 章 × 5 = 10 张）

### 8.1 章节主题

| theme | 章节 | 主题 | 主色配比（见 `art/ART.md` §4.1） |
|---|---|---|---|
| `street` | `chapter.1` 街区 | 霓虹街区（neon street block） | 霓虹品红 + 霓虹青 |
| `subway` | `chapter.2` 地铁站 | 霓虹地铁站（neon subway station） | 霓虹青 + 电光紫 |

### 8.2 图块清单（每章 5 张）

| # | theme | kind | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | `street` | floor | `tile_street_floor_01` | `client/Art/Sprites/Tiles/tile_street_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（霓虹反光路面） |
| 2 | `street` | floor | `tile_street_floor_02` | `client/Art/Sprites/Tiles/tile_street_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（井盖 / 裂纹 / 涂鸦） |
| 3 | `street` | wall | `tile_street_wall_01` | `client/Art/Sprites/Tiles/tile_street_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（砖墙 + 霓虹灯带） |
| 4 | `street` | decor | `tile_street_decor_01` | `client/Art/Sprites/Tiles/tile_street_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（霓虹招牌） |
| 5 | `street` | decor | `tile_street_decor_02` | `client/Art/Sprites/Tiles/tile_street_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（街头设施：路障 / 垃圾桶） |
| 6 | `subway` | floor | `tile_subway_floor_01` | `client/Art/Sprites/Tiles/tile_subway_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（站台地砖） |
| 7 | `subway` | floor | `tile_subway_floor_02` | `client/Art/Sprites/Tiles/tile_subway_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（警戒线 / 污渍） |
| 8 | `subway` | wall | `tile_subway_wall_01` | `client/Art/Sprites/Tiles/tile_subway_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（瓷砖墙 + 灯带） |
| 9 | `subway` | decor | `tile_subway_decor_01` | `client/Art/Sprites/Tiles/tile_subway_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（闸机 / 指示牌） |
| 10 | `subway` | decor | `tile_subway_decor_02` | `client/Art/Sprites/Tiles/tile_subway_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（站台长椅 / 立柱） |

- `<kind>`：`floor` 地面 / `wall` 墙体 / `decor` 装饰；`<NN>` 两位序号，从 01 起。
- 章节映射：`chapter.1` → `street`、`chapter.2` → `subway`；场景图块落盘在 `client/Art/Sprites/Tiles/`。
- 落盘状态：10 张图块已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）。
- 图块渲染接入与房间布局属下一轮程序实现，本契约只定素材。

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
- 界面渲染接入（纹理过滤、拉伸 / 九宫格）属下一轮程序实现。

## 10. 命名 / 路径 / `.import` 规则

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

- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；禁止空格、中文、大写字母与通配符；帧号 `<NN>` 两位数字，从 01 起；`<state>` 当前仅 `hit`。
- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）。
- 枚举：`<x>` ∈ {`a`, `b`, `c`}；Boss `<n>` ∈ {`1`, `2`}（`enemy.boss_c1` / `enemy.boss_c2`）；`<theme>` ∈ {`street`, `subway`}；`<kind>` ∈ {`floor`, `wall`, `decor`}；`<page>` ∈ {`hud`, `choice`, `shop`, `end`}。
- 路径：现有 6 类与 Boss → `client/Art/Sprites/<文件名>.png`；场景图块 → `client/Art/Sprites/Tiles/<文件名>.png`；界面素材 → `client/Art/Sprites/UI/<文件名>.png`；引擎资源路径前缀 `res://Art/Sprites/`。
- `.import`：每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改）；不得只放 png 不放 `.import`；新增素材落盘后先由引擎导入生成 `.import`。

## 11. 新增与变更规则

- 新增 / 删除 / 改名素材：先改本契约表，再落文件；资产名、路径与配置 id（`effect`、`weapons[].id`、`enemies[].id`）的映射不得私自更改。
- 现有 21 张已替换为像素霓虹成品，保持文件名与路径不变，画布按本契约新尺寸（§2 总表）变化；§1 现状说明已同步。
- 新增类别（Boss 敌人、场景图块、界面素材）落盘前必须在本契约登记命名、路径、画布与视角。
- 受击闪白规则见 `docs/design/enemy-hurt.md`；Boss 阶段、攻击与奖励见 `docs/design/roguelike-core.md`；界面文字由引擎字体渲染，界面素材不含文字。
- 旧版「本契约不含界面素材」口径已废止（本版起包含界面素材，见 §9）。
- 素材重出、像素化 / 无缝 / 切图脚本与 Godot 导入已于 2026-12-29 落地（`art-pipeline/scripts/05-screen` ~ `08-ui-build`、`txt2img-sdxl-v3.json`，45 张落盘）；程序侧绘制尺寸与纹理过滤调整留待后续任务。

## 12. 验收

| 判据 | 执行 | 观察值 |
|---|---|---|
| AC-A1（规格） | 在仓库根执行 §12.1 AC-A1 命令 | `art_exists= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`forbidden_old= 0` |
| AC-A2（契约总表） | 在仓库根执行 §12.1 AC-A2 命令 | `assets_doc= 1`、`has_all= 1`、`total_45= 1` |
| AC-A3（落盘配对） | 在仓库根执行 §12.1 AC-A3 命令 | `png_files= 45`、`missing_import= 0` |
| AC-A4（敌人与 Boss 清单） | 在仓库根执行 §12.1 AC-A4 命令 | `enemy_listed= 1`、`boss_listed= 1` |
| AC-A5（敌人与 Boss 落盘） | 在仓库根执行 §12.1 AC-A5 命令 | `enemy_pngs= 5`、`enemy_imports_ok= 5` |
| AC-A6（主角清单） | 在仓库根执行 §12.1 AC-A6 命令 | `player_listed= 1` |
| AC-A7（现有 21 张画布） | 在仓库根执行 §12.1 AC-A7 命令 | `icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5` |
| AC-A8（新增 24 张画布） | 在仓库根执行 §12.1 AC-A8 命令 | `tiles_32= 10`、`ui_ok= 12`、`boss_128= 2` |

- 说明：AC-A1 ~ A8 均已于 2026-12-29 成立并可复跑（45 张素材与 `.png.import` 已落盘；实测 `png_files= 45`、`missing_import= 0`、`enemy_pngs= 5`、`enemy_imports_ok= 5`、`icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5`、`tiles_32= 10`、`ui_ok= 12`、`boss_128= 2`）。

### 12.1 验收命令（在仓库根执行）

```powershell
# AC-A1 规格：art/ART.md 含像素霓虹口径与 64/32 画布，旧写实禁令句命中 0
python -c "t=open('art/ART.md',encoding='utf-8').read(); bad=['不使用像素风','禁止高饱和霓虹','禁止场景地板','禁止 UI']; print('art_exists= 1'); print('has_pixel= %d'%int('像素' in t)); print('has_64= %d'%int(('64 × 64' in t) or ('64×64' in t))); print('has_32= %d'%int(('32 × 32' in t) or ('32×32' in t))); print('has_neon_palette= %d'%int('霓虹色板' in t)); print('forbidden_old= %d'%sum(t.count(b) for b in bad))"

# AC-A2 契约总表：覆盖现有 6 类 + Boss + 场景 + 界面，合计 45
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['skill_','buff_','merchant_idle_01','player_idle_01','weapon_','enemy_a_hit_01','enemy_boss_c1','tile_street_floor_01','ui_choice_card']; print('assets_doc= 1'); print('has_all= %d'%int(all(k in t for k in ks))); print('total_45= %d'%int('| 45 |' in t))"

# AC-A3 落盘配对：client/Art/Sprites 下全部 png 与 .import 成对
python -c "import glob,os; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); miss=[f for f in fs if not os.path.exists(f+'.import')]; print('png_files= %d'%len(fs)); print('missing_import= %d'%len(miss))"

# AC-A4 敌人与 Boss 清单：常规敌人 3 + Boss 2 均在契约表中
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); e=all(k in t for k in ['enemy_a_hit_01','enemy_b_hit_01','enemy_c_hit_01']); b=all(k in t for k in ['enemy.boss_c1','enemy.boss_c2','enemy_boss_c1_hit_01','enemy_boss_c2_hit_01']); print('enemy_listed= %d'%int(e)); print('boss_listed= %d'%int(b))"

# AC-A5 敌人与 Boss 落盘：5 张 png + 5 个 .import
python -c "import os; fs=['client/Art/Sprites/enemy_%s_hit_01.png'%x for x in 'abc']+['client/Art/Sprites/enemy_boss_c%d_hit_01.png'%n for n in (1,2)]; print('enemy_pngs= %d'%sum(1 for f in fs if os.path.exists(f))); print('enemy_imports_ok= %d'%sum(1 for f in fs if os.path.exists(f) and os.path.exists(f+'.import')))"

# AC-A6 主角清单
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); print('player_listed= %d'%int('player_idle_01' in t))"

# AC-A7 现有 21 张画布：图标 13 张 32×32、武器 3 张 64×32、角色 / 敌人 5 张 64×64
python -c "from PIL import Image; import glob,os; s=glob.glob('client/Art/Sprites/*.png'); sz=lambda f: Image.open(f).size; icons=[f for f in s if os.path.basename(f).startswith(('skill_','buff_'))]; w=[f for f in s if os.path.basename(f).startswith('weapon_')]; c=[f for f in s if os.path.basename(f) in ('merchant_idle_01.png','player_idle_01.png','enemy_a_hit_01.png','enemy_b_hit_01.png','enemy_c_hit_01.png')]; print('icons_32= %d'%sum(1 for f in icons if sz(f)==(32,32))); print('weapons_64x32= %d'%sum(1 for f in w if sz(f)==(64,32))); print('chars_64= %d'%sum(1 for f in c if sz(f)==(64,64)))"

# AC-A8 新增 24 张画布：图块 10 张 32×32、界面 12 张、Boss 2 张 128×128
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ok=lambda f,wh: os.path.exists(f) and Image.open(f).size==wh; tiles=glob.glob(d+'Tiles/*.png'); print('tiles_32= %d'%sum(1 for f in tiles if Image.open(f).size==(32,32))); ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; print('ui_ok= %d'%sum(1 for k,v in ui.items() if ok(d+'UI/'+k+'.png',v))); print('boss_128= %d'%sum(1 for n in (1,2) if ok(d+'enemy_boss_c%d_hit_01.png'%n,(128,128))))"
```

## 13. 待确认

| # | 待确认项 | 说明 | 当前处置 | 需谁拍板 |
|---|---|---|---|---|
| Q-1 | pixel-art-xl 许可证待确认 | 像素霓虹风出图依赖 `pixel-art-xl.safetensors`（`art-pipeline/ComfyUI/models/loras/`），许可证字段「待填」；若最终不可商用须更换 LoRA 并重出 | 2026-12-29 用户裁定：先用并登记风险，记入交接遗留 | 本人 / 合规 |
| Q-2 | 像素化 / 图块无缝 / 界面切图脚本与引擎导入命令（已落地） | `art-pipeline/scripts/` 已补齐 05-screen / 06-pixelize / 07-tile-seamless / 08-ui-build（配合 00–04、99），v3 工作流 `txt2img-sdxl-v3.json` 已落地；`godot --headless --path client --import` 已生成 24 个新 `.png.import`（`missing_import= 0`） | 2026-12-29 已完成并验收（05–08 脚本 + v3 工作流 + Godot 导入） | 本人 |
| Q-3 | 装饰图块视角偏差（4 张：`tile_street_decor_01`、`tile_street_decor_02`、`tile_subway_decor_01`、`tile_subway_decor_02`） | 4 张装饰图块（`client/Art/Sprites/Tiles/tile_street_decor_01/02.png`、`tile_subway_decor_01/02.png`）为正面 / 俯视混合，与俯视（正上方 90°）口径不符；2026-12-29 用户裁定：本轮接受并登记交接遗留，下一轮重出 | 登记 ### Open 候选 + 交接遗留，下一轮重出 | 本人 |
