# roguelike-assets（肉鸽素材清单契约）

状态：已评审
负责人：本人
范围：roguelike 玩法（`docs/design/roguelike-core.md`）的六类素材——技能图标、buff 图标、商人、主角、武器、敌人（受击帧）；美术风格、画布、视角与命名总规则见 `art/ART.md`
关联设计：`docs/design/roguelike-core.md`、`art/ART.md`、`docs/design/enemy-hurt.md`
版本：0.3.0

## 1. 契约说明

- 本表是 roguelike 玩法素材的**唯一命名 / 路径 / 画布 / 视角契约**，程序、策划、美术并行开发均以本表为准。
- 落盘目录统一为 `client/Art/Sprites/`；下表路径以仓库根为基准，引擎资源路径为 `res://Art/Sprites/<文件名>`。
- 每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改、禁止只放 png 不放 `.import`）。
- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；`<effect>` 取 `shared/data/roguelike.json` 的 `effect` 枚举值由 camelCase 转 snake_case；`<id>` 取 `weapons[].id` 去掉 `weapon.` 前缀。
- 画布、视角、色调、禁止项细则以 `art/ART.md` 为准；本契约不重复定义。
- 首批落盘（2026-12-28，T-GAME-ART-1）：全部 17 张已落盘并带配对 `.import`；`merchant_idle_01` 为 ComfyUI 写实风出图（seed 3001，ControlNet 俯视姿势，无像素 LoRA；512×512 缩放版，保留出图底色作为临时素材，去背列为后续替换项），其余 16 张为**占位图**（纯色 / 几何 PNG，非最终美术）。占位图 / 暂用图替换时文件名、路径、画布尺寸不变。
- 敌人素材落盘（2026-12-28，T-GAME-ART-2）：`enemy_a_hit_01`、`enemy_b_hit_01`、`enemy_c_hit_01` 已落盘并带配对 `.import`；3 张均为 ComfyUI 写实风出图（无像素 LoRA，ControlNet 俯视姿势，seed 4403 / 4701 / 4901；512×512 RGBA 透明底；来源 `enemy-a-clean-s4403_00001_.png` / `enemy-b-clean4-s4701_00001_.png` / `enemy-c-clean5-s4901_00001_.png`，位于 `art-pipeline/ComfyUI/output/`），`enemy_a_hit_01` 与 `enemy_b_hit_01` 覆盖旧 64×64 像素图。
- 写实替换（2026-12-29，T-GAME-ART-3）：新增 `player_idle_01`（ComfyUI 写实风出图，seed 5201，ControlNet 俯视姿势，无像素 LoRA；512×512 RGBA 透明底；来源 `player-idle2-s5201_00001_.png`）；10 张技能图标、3 张 buff 图标、3 张武器全部由占位图替换为 ComfyUI 写实风出图（无像素 LoRA；128×128 / 256×128 RGBA 透明底；来源 `icon-*-s*.png` / `weapon-*-s*.png`，位于 `art-pipeline/ComfyUI/output/`；逐项 seed 见 §3 / §4 / §6 表格 seed 列），`weapon_smg` 出图后水平镜像使枪口朝右。首批 16 张占位图至此全部替换完成。

## 2. 资产总表

| 类别 | 数量 | 画布（px） | 视角 | 命名格式 | 路径模板 | 当前状态 |
|---|---|---|---|---|---|---|
| 技能图标 | 10（上限 10） | 128 × 128 | 正面图标 | `skill_<effect>.png` | `client/Art/Sprites/skill_<effect>.png` | 10 张写实出图（T-GAME-ART-3 替换占位） |
| buff 图标 | 3 | 128 × 128 | 正面图标 | `buff_<effect>.png` | `client/Art/Sprites/buff_<effect>.png` | 3 张写实出图（T-GAME-ART-3 替换占位） |
| 商人 | 1 | 512 × 512 | 俯视（8 向，默认朝 S） | `merchant_idle_01.png` | `client/Art/Sprites/merchant_idle_01.png` | 1 张写实出图 |
| 主角 | 1 | 512 × 512 | 俯视（8 向口径，默认朝 S） | `player_idle_01.png` | `client/Art/Sprites/player_idle_01.png` | 1 张写实出图（T-GAME-ART-3 新增） |
| 武器 | 3 | 256 × 128 | 侧面（枪口朝右） | `weapon_<id>.png` | `client/Art/Sprites/weapon_<id>.png` | 3 张写实出图（T-GAME-ART-3 替换占位） |
| 敌人 | 3 | 512 × 512 | 俯视（8 向口径，默认朝 S） | `enemy_<x>_hit_01.png` | `client/Art/Sprites/enemy_<x>_hit_01.png` | 3 张写实出图 |

## 3. 技能图标（`skill_<effect>`，10 张）

| # | 技能 id | effect | 资产名 | 路径 | 画布（px） | 视角 | seed |
|---|---|---|---|---|---|---|---|
| 1 | `skill.power_shot` | `damagePercent` | `skill_damage_percent` | `client/Art/Sprites/skill_damage_percent.png` | 128 × 128 | 正面图标 | 7004 |
| 2 | `skill.rapid_fire` | `fireRatePercent` | `skill_fire_rate_percent` | `client/Art/Sprites/skill_fire_rate_percent.png` | 128 × 128 | 正面图标 | 7102 |
| 3 | `skill.pierce` | `pierce` | `skill_pierce` | `client/Art/Sprites/skill_pierce.png` | 128 × 128 | 正面图标 | 9504 |
| 4 | `skill.multishot` | `projectileCount` | `skill_projectile_count` | `client/Art/Sprites/skill_projectile_count.png` | 128 × 128 | 正面图标 | 8704 |
| 5 | `skill.vitality` | `maxHp` | `skill_max_hp` | `client/Art/Sprites/skill_max_hp.png` | 128 × 128 | 正面图标 | 8803 |
| 6 | `skill.armor_up` | `armor` | `skill_armor` | `client/Art/Sprites/skill_armor.png` | 128 × 128 | 正面图标 | 7502 |
| 7 | `skill.vampirism` | `lifeOnKill` | `skill_life_on_kill` | `client/Art/Sprites/skill_life_on_kill.png` | 128 × 128 | 正面图标 | 7601 |
| 8 | `skill.fleet_foot` | `moveSpeedPercent` | `skill_move_speed_percent` | `client/Art/Sprites/skill_move_speed_percent.png` | 128 × 128 | 正面图标 | 7701 |
| 9 | `skill.scholar` | `xpGainPercent` | `skill_xp_gain_percent` | `client/Art/Sprites/skill_xp_gain_percent.png` | 128 × 128 | 正面图标 | 8902 |
| 10 | `skill.scavenger` | `goldGainPercent` | `skill_gold_gain_percent` | `client/Art/Sprites/skill_gold_gain_percent.png` | 128 × 128 | 正面图标 | 7902 |

## 4. buff 图标（`buff_<effect>`，3 张）

| # | buff id | effect | 资产名 | 路径 | 画布（px） | 视角 | seed |
|---|---|---|---|---|---|---|---|
| 1 | `buff.hp` | `maxHp` | `buff_max_hp` | `client/Art/Sprites/buff_max_hp.png` | 128 × 128 | 正面图标 | 8001 |
| 2 | `buff.armor` | `armor` | `buff_armor` | `client/Art/Sprites/buff_armor.png` | 128 × 128 | 正面图标 | 8103 |
| 3 | `buff.move_speed` | `moveSpeedPercent` | `buff_move_speed_percent` | `client/Art/Sprites/buff_move_speed_percent.png` | 128 × 128 | 正面图标 | 9101 |

## 5. 角色（商人 / 主角，2 张）

### 5.1 商人（1 张）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 来源配置 | 说明 |
|---|---|---|---|---|---|---|
| `merchant_idle_01` | `client/Art/Sprites/merchant_idle_01.png` | 512 × 512 | 俯视（8 向口径，默认朝 S） | 契约固定名，无方向后缀 | `shared/data/roguelike.json` → `merchant` | 唯一商人，`shop` 房间出现；首批为 ComfyUI 写实风出图 |

### 5.2 主角（1 张）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | seed | 说明 |
|---|---|---|---|---|---|---|
| `player_idle_01` | `client/Art/Sprites/player_idle_01.png` | 512 × 512 | 俯视（8 向口径，默认朝 S） | 契约固定名，无方向后缀 | 5201 | 唯一主角待机帧（朝 S）；ComfyUI 写实风出图（ControlNet 俯视姿势，无像素 LoRA；512×512 RGBA 透明底；来源 `player-idle2-s5201_00001_.png`） |

## 6. 武器（`weapon_<id>`，3 张）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | seed |
|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol` | `client/Art/Sprites/weapon_pistol.png` | 256 × 128 | 侧面（枪口朝右） | 6103 |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg` | `client/Art/Sprites/weapon_smg.png` | 256 × 128 | 侧面（枪口朝右） | 6306（水平镜像） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun` | `client/Art/Sprites/weapon_shotgun.png` | 256 × 128 | 侧面（枪口朝右） | 6408 |

## 7. 敌人（`enemy_<x>_hit_01`，3 张）

| # | 敌人 id | 资产名 | 路径 | 画布（px） | 视角 |
|---|---|---|---|---|---|
| 1 | `enemy.a` | `enemy_a_hit_01` | `client/Art/Sprites/enemy_a_hit_01.png` | 512 × 512 | 俯视（8 向口径，默认朝 S） |
| 2 | `enemy.b` | `enemy_b_hit_01` | `client/Art/Sprites/enemy_b_hit_01.png` | 512 × 512 | 俯视（8 向口径，默认朝 S） |
| 3 | `enemy.c` | `enemy_c_hit_01` | `client/Art/Sprites/enemy_c_hit_01.png` | 512 × 512 | 俯视（8 向口径，默认朝 S） |

- 敌人 id 取自 `shared/data/combat.json` 的 `enemies[].id`；资产名按 `art/ART.md` §5 敌人命名格式 `enemy_<x>_<state>_<NN>.png`（`.` 换 `_`，`<state>` = `hit`，`<NN>` = `01`）。
- 受击闪白规则与表现见 `docs/design/enemy-hurt.md`；本契约只定义素材名、路径、画布与视角。

## 8. 新增与变更规则

- 新增 / 删除 / 改名素材：先改本契约表，再落文件；资产名、路径与配置 id（`effect`、`weapons[].id`、`enemies[].id`）的映射不得私自更改。
- 占位图只用于开发联调，不代表最终美术；替换为成品时保持文件名、路径、画布尺寸不变，并同步更新第 1 章首批状态说明。
- 敌人受击帧的受击闪白规则见 `docs/design/enemy-hurt.md`；本契约不含界面素材。

## 9. 验收

| 判据 | 执行 | 观察值 |
|---|---|---|
| AC-A2（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A2 命令 | `assets_doc= 1`、`has_skill= 1`、`has_buff= 1`、`has_merchant= 1`、`has_weapon= 1` |
| AC-A3（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A3 命令 | `png_files= 21`（含 3 张敌人帧与 1 张主角帧）、`missing_import= 0` |
| AC-A4（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A4 命令 | `enemy_a= 1`、`enemy_b= 1`、`enemy_c= 1`、`enemy_listed= 1` |
| AC-A5（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A5 命令 | `enemy_pngs= 3`、`enemy_imports_ok= 3` |
| AC-A6（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A6 命令 | `player_listed= 1` |
| AC-A7（契约） | 在仓库根执行 `~/.config/opencode/ac/roguelike/art.json` 的 AC-A7 命令 | `real_assets= 4`（`player_idle_01` + 3 把武器，均 >5 KB 且 `.import` 成对） |

## 10. 待确认

无。
