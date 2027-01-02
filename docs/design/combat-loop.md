# combat-loop（一局战斗循环）

状态：已评审
负责人：本人
范围：1 角色 / 3 敌人 / 1 地图（960×540，`map.width` × `map.height`）/ 1 武器，单局上限 300000 ms（`run.durationMs`）；不含服务端联机与局外成长
关联配置：shared/data/combat.json
关联 proto：无
版本：0.4.0

## 1. 需求摘要

| 项 | 内容 |
|---|---|
| 需求名 | combat-loop |
| 一句话玩法 | 一局开始后以固定步长 tick（20 ms）推进：玩家手动移动（方向键 / WASD）并自动朝最近存活敌人开火，敌人朝玩家移动并接触扣血；击杀数达 `run.killTarget` 判胜，玩家血量归零判负，到 `run.durationMs` 判超时；结束时向 `client/Logs/run.log` 追加一行 `run_end duration_ms= <数字>`；另有无头 autoplay 模式（不开窗口、不接玩家输入）用于无人值守跑一局 |
| 触发条件 | 进入一局（开局）；无头 autoplay 模式由命令行入口启动一局 |
| 输入 | `weapon.damage`、`weapon.cooldownMs`、`weapon.knockback`、`weapon.bulletSpeed`、`enemies[].maxHp`、`enemies[].hitFlashMs`、`enemies[].speed`、`enemies[].contactDamage`、`enemies[].contactCooldownMs`、`player.maxHp`、`player.moveSpeed`、`player.contactRadius`、`map.width`、`map.height`、`run.durationMs`、`run.killTarget`、`run.spawnIntervalMs`（均取自 `shared/data/combat.json`） |
| 输出 | 事件：受击与死亡（见 `docs/design/enemy-hurt.md`）、胜负结果；日志：`client/Logs/run.log` 中的 `run_end duration_ms= <数字>` 行 |
| 涉及服务端接口 | 无（服务器不跑战斗，按交接文档 §9 第 7 条口径；4 个接口不变） |
| 不做项 | 见第 5 章 |

## 2. 玩法规则

### 2.1 一局状态

| 状态 | 进入条件 | 行为 | 离开 |
|---|---|---|---|
| 进行中 | 开局 | 按固定步长 tick（20 ms）推进战斗逻辑；接受手动移动输入（无头 autoplay 模式除外） | 满足任一结束条件 → 结束 |
| 结束（胜） | 击杀数 ≥ `run.killTarget` | 停止推进，写日志 | — |
| 结束（负） | 玩家血量 ≤ 0 | 停止推进，写日志 | — |
| 结束（超时） | 已进行时间 ≥ `run.durationMs` | 停止推进，写日志 | — |

### 2.2 推进与结算（每个 tick）

1. 时间推进（CL-1）：逻辑以固定步长 tick 推进，步长 20 ms；每个 tick 累加已进行时间 20 ms。
2. 刷新敌人（CL-3）：开局场上 0 个敌人；每隔 `run.spawnIntervalMs` 生成 1 个敌人；种类按 `enemy.a` → `enemy.b` → `enemy.c` 轮换（循环；`CombatLoop` 过滤 Boss 敌人，只用 `enemy.a`–`enemy.c`，见 §3）；刷新点为地图边缘随机点（地图尺寸 `map.width` × `map.height`）；随机数使用注入的种子，同一局可复现。IT-006 边界：肉鸽房间 `RoguelikeRun` 改用房间预设出生点（`docs/design/roguelike-core.md` 4.11.3）；本 M0 战斗循环仍为地图边缘随机点，规则不变。
3. 玩家移动（CL-2）：开局时玩家位于地图中心（`map.width` / 2、`map.height` / 2）；手动移动（方向键 / WASD），速度 `player.moveSpeed`（逻辑单位/秒，1 单位 = 1 px），移动范围限制在地图 `map.width` × `map.height` 内；无头 autoplay 模式不接收玩家输入，改由自动移动策略驱动同一移动入口——远离最近存活敌人（沿与最近存活敌人相反的方向移动；场上无存活敌人时不移动）。IT-006 边界：M0 单图仍按 `[0, map.width] × [0, map.height]` 限制；肉鸽房间内移动另受 `docs/design/roguelike-core.md` 4.11 障碍碰撞约束（四边 32 px 墙带与楼 / 车 / 红绿灯本体，沿障碍滑动）。
4. 玩家开火（CL-2）：自动瞄准最近存活敌人（手动移动不改变自动开火）；每 `weapon.cooldownMs` 最多发射 1 发；命中敌人按 `docs/design/enemy-hurt.md` 结算（伤害 `weapon.damage`、击退 `weapon.knockback`）；场上无存活敌人时不开火。
5. 子弹（CL-4）：以 `weapon.bulletSpeed`（逻辑单位/秒，1 单位 = 1 px）飞行；命中首个敌人即消失；飞出地图边界（`map.width` × `map.height`）即消失。
6. 敌人移动：每个 tick 朝玩家当前位置移动，速度取 `enemies[].speed`（逻辑单位/秒，1 单位 = 1 px）。IT-006 边界：M0 口径不变；肉鸽房间内敌人同受 `docs/design/roguelike-core.md` 4.11 障碍碰撞约束（沿障碍滑动）。IT-007 边界：肉鸽房间内敌人（含 Boss 非冲刺追踪与召唤小怪）按 `docs/design/roguelike-core.md` §4.11.5 网格寻路追踪玩家；本 M0 战斗循环仍为直线朝玩家移动，规则不变。
7. 接触伤害（CL-5）：敌人与玩家的距离 ≤ `player.contactRadius`（逻辑单位，1 单位 = 1 px）即视为接触；接触时玩家生命扣减该敌人的 `enemies[].contactDamage`；同一敌人对玩家的接触伤害冷却 `enemies[].contactCooldownMs`，冷却内不重复结算；玩家生命下限为 0，不出负血。
8. 结束判定（CL-6）：每次结算后按优先级 负 > 胜 > 超时 判定——玩家血量 ≤ 0 → 负；否则击杀数 ≥ `run.killTarget` → 胜；否则已进行时间 ≥ `run.durationMs` → 超时。
9. 写日志：结束后不再推进战斗逻辑，向 `client/Logs/run.log` 追加一行 `run_end duration_ms= <数字>`；`<数字>` 为本局实际经过的毫秒数（从开局到结束，20 ms 的整数倍）：胜/负结束时 < `run.durationMs`，超时结束时 = `run.durationMs`。

### 2.3 结束条件与日志

| 结果 | 判定条件 | 日志 |
|---|---|---|
| 胜 | 击杀数 ≥ `run.killTarget` | `run_end duration_ms= <数字>` |
| 负 | 玩家血量 ≤ 0 | 同上 |
| 超时 | 已进行时间 ≥ `run.durationMs` | 同上 |

日志格式：每次结束只追加 1 行，行内包含 `run_end` 与 `duration_ms= <数字>`（等号后一个空格，数字为本局实际经过的毫秒数）。

## 3. 数值与配置

- 配置唯一来源：`shared/data/combat.json`；约束定义：`shared/data/combat.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改 `shared/data/combat.json`，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改 `shared/data/combat.json`。

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `run.durationMs` | 单局时长上限 | 毫秒 | 1000–3600000 | AI 初值，可调 |
| `run.killTarget` | 单局击杀目标 | 个 | 1–999 | AI 初值，可调 |
| `run.spawnIntervalMs` | 敌人刷新间隔 | 毫秒 | 100–60000 | AI 初值，可调 |
| `map.width` | 地图宽度 | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `map.height` | 地图高度 | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `weapon.damage` | 单发伤害 | 点 | 1–999 | AI 初值，可调 |
| `weapon.cooldownMs` | 开火冷却 | 毫秒 | 50–5000 | AI 初值，可调 |
| `weapon.knockback` | 命中瞬时位移（不衰减） | px（逻辑单位，1 单位 = 1 px） | 0–999 | AI 初值，可调 |
| `weapon.bulletSpeed` | 子弹速度 | 逻辑单位/秒（1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `player.maxHp` | 玩家最大生命值 | 点 | 1–9999 | AI 初值，可调 |
| `player.moveSpeed` | 玩家移动速度 | 逻辑单位/秒（1 单位 = 1 px） | 1–999 | AI 初值，可调 |
| `player.contactRadius` | 玩家接触判定半径 | px（逻辑单位，1 单位 = 1 px） | 1–999 | AI 初值，可调 |
| `enemies[].maxHp` | 敌人最大生命值 | 点 | 1–9999 | AI 初值，可调 |
| `enemies[].hitFlashMs` | 受击闪白时长（0 = 不闪白） | 毫秒 | 0–500 | AI 初值，可调 |
| `enemies[].speed` | 敌人移动速度 | 逻辑单位/秒（1 单位 = 1 px） | 1–999 | AI 初值，可调 |
| `enemies[].contactDamage` | 接触伤害 | 点 | 0–999 | AI 初值，可调 |
| `enemies[].contactCooldownMs` | 同一敌人对玩家接触伤害的冷却 | 毫秒 | 0–60000 | AI 初值，可调 |

- IT-001 起 `enemies[]` 新增 Boss 敌人（`enemy.boss_c1` / `enemy.boss_c2`）与 `boss` 段，由 `docs/design/roguelike-core.md` 4.10 消费；本战斗循环的规则与刷怪只使用 `enemy.a`–`enemy.c` 与其基础字段，规则不变。IT-005（2026-12-30 用户裁定）：M0 战斗循环 `CombatLoop` 过滤 Boss 敌人（`enemy.boss_*`），只用 `enemy.a`–`enemy.c`（与 `docs/design/roguelike-core.md` 4.10.7 一致）。

## 4. 素材清单

本需求不新增素材：战斗循环消费的素材以 `docs/design/enemy-hurt.md`（0.6.0）的素材清单为准（敌人受击帧 `enemy_<x>_hit_<dir>_<NN>` 4 向 × 3 帧；旧固定名 `enemy_a_hit_01` 兼容别名已删除（IT-008，2026-12-31），`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧）；角色、地图、武器与界面素材以 `docs/design/roguelike-assets.md`（3.0.0）与 `art/ART.md`（5.0.0 像素霓虹规格）为准（主角 4 向 idle / walk 帧（单手 / 双手两套）、手部武器小图、章节主题门 32 × 64 俯视 T1 双开滑门、场景图块（subway 现行）、street 基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具（每房间按 `RoomId` 确定性布局；IT-006 起由核心逻辑生成、画面与碰撞同源，见 `docs/design/roguelike-core.md` 4.11）、商人 4 帧 idle、界面素材），命名、视角、帧数与锚点口径统一按 `art/ART.md` 5.0.0；界面素材接入规格（12 张全部接入、九宫格 / 三段拉伸、Boss 血条）见 `docs/design/roguelike-assets.md` §9.3。S4 已落盘（2027-01-02）：全游戏 4 向帧实测 Player 48 / Enemies 108 / Boss 72、含商人 232、总 png 296、斜向残留 0；`art_checks.py` exit 0 `all_ok= 1`（`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`）；敌人 / Boss 朝向缓冲平滑参数 `ENEMY_DIR_HOLD_MS = 150.0` ms（`CombatBridge.ElapsedMs`，暂停冻结），主角帧朝向保持跟移动方向；证据 `docs/evidence/art/IT-018-b1.md`。

## 5. 验收与不做

### 5.1 验收方式

| 判据 | 执行 | 观察值 |
|---|---|---|
| §2.4 ① schema 校验 | 在仓库根执行 §2.4 命令 ① | 输出 `schema OK` |
| AC-M0-1（正常） | 打完一局后执行 §10 AC-M0-1 的计数命令 | 计数 ≥1；日志含 `run_end` 与 `duration_ms= <数字>` 且该数值 <300000 |
| AC-M0-2（正常） | `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Combat"` | 末行 `Passed!`、`Failed: 0`；stdout 含 `enemy_hurt_hp= 20` 与 `hp_from_config= True` |
| AC-E5（边界） | 按 §10 AC-E5 改坏 `shared/data/combat.json` 后执行 §2.4 ① | 报错含 `should be non-empty` 与 `greater than the maximum of 999`；恢复后输出 `schema OK` |
| AC-E8（契约） | 按 §10 AC-E8 执行单源真相命令 | `json_files= N`（N≥1）且 `missing_schema= 0`；`docs\design\*.md` 中 `shared/data/` 命中数 >0 |
| AC-M0-3（契约·IT-006 / IT-007 范围边界） | 在仓库根执行 `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Combat"`，并核对 `docs/design/roguelike-core.md` 4.11 适用对象与 §4.11.5 | `Combat` 用例全通过；M0 `CombatLoop` 规则 / 边界 / 刷怪 / 验收不因 IT-006 / IT-007 改变（移动仍限制在 `[0, W] × [0, H]`，刷怪仍地图边缘随机点）；障碍碰撞（四边 32 px 墙带与楼 / 车 / 红绿灯本体、预设出生点）与网格寻路（`roguelike-core.md` §4.11.5）仅在肉鸽房间 `RoguelikeRun` 生效 |

### 5.2 不做

- 不做服务端联机、登录、上分、排行、加好友（服务端 4 接口属 M2，且服务器不跑战斗）。
- 不做玩家手动瞄准 / 手动开火（开火为自动瞄准最近存活敌人）；玩家移动为手动（方向键 / WASD）。
- 不做多武器、多地图、多角色、局外成长与存档。
- 不做复杂敌人 AI（远程攻击、技能）；M0 战斗循环不做寻路（肉鸽房间敌人寻路见 `docs/design/roguelike-core.md` §4.11.5，IT-007 新增）；Boss 专属行为属肉鸽玩法，见 `docs/design/roguelike-core.md` 4.10（IT-001 新增，本战斗循环不消费）。
- 不做 M0 单图的墙带 / 楼 / 车 / 红绿灯碰撞与预设出生点（IT-006 仅作用于肉鸽房间 `RoguelikeRun`，见 `docs/design/roguelike-core.md` 4.11；M0 规则 / 边界 / 刷怪不变）。
- 不做音效（归音频方案）；界面渲染接入已由 IT-003 落地（见 `docs/design/roguelike-assets.md` §9.3），本需求不新增界面规则。

## 6. 待确认

本期无未决事项：原 2 项已由本人于 2026-12-28 拍板并回填至 2.2 / 3 章（无头 autoplay 自动移动策略 = 远离最近存活敌人；玩家初始位置 = 地图中心、接触判定半径 = `player.contactRadius`）。后续新增未决项在此登记。

已拍板并已回填至 2.2 / 3 章：CL-1 tick 20 ms；CL-2 手动移动（方向键 / WASD）+ 自动开火 + 无头 autoplay 模式；CL-3 开局 0 个、每 `run.spawnIntervalMs` 刷 1 个、`enemy.a` → `enemy.b` → `enemy.c` 轮换、地图边缘随机点（注入种子）；CL-4 命中首个敌人即消失、出界消失；CL-5 同一敌人接触伤害冷却 `enemies[].contactCooldownMs`；CL-6 负 > 胜 > 超时；CL-7 逻辑单位/秒（1 单位 = 1 px）；地图 960×540（`map.width` × `map.height`）；补充拍板：无头 autoplay 自动移动策略 = 远离最近存活敌人、玩家初始位置 = 地图中心、接触判定半径 = `player.contactRadius`。

### Open

| # | 未定项 | 占位口径 | 回填条件 |
|---|---|---|---|
| O-1 | 方向 / 朝向口径（4 向、主角帧朝向跟移动方向、敌人朝向缓冲平滑参数） | 已回填并关闭（S4，2027-01-02）：4 向 `n` / `e` / `s` / `w`（45° tie-break 归顺时针下一档）；主角帧朝向跟移动方向、静止保持最近一次移动方向；敌人 / Boss 朝向 `ENEMY_DIR_HOLD_MS = 150.0` ms（`ElapsedMs`，暂停冻结），同一候选持续 ≥150 ms 才写显示方向；见 `art/ART.md` 5.0.0 §2.2 / §2.4 | 已关闭（S4） |

## 7. 评审记录

| 评审人 | 日期 | 结论 |
|---|---|---|
| 本人 | 2026-12-28 | 通过（状态：已评审）：玩法与范围已评审；数值仍为 AI 初值，可调 |
| 本人 | 2026-12-29 | 变更记录（IT-001，0.2.0 → 0.3.0）：同步 Boss 相关引用口径（§3 注明 Boss 敌人与 `boss` 段由 roguelike-core 4.10 消费；§4 命名与视角口径指向 `art/ART.md` 2.0.0 与 `roguelike-assets.md` 0.4.0；§5.2 移除对 Boss 的排除、改指向 roguelike-core 4.10） |
| 本人 | 2026-12-29 | 变更记录（IT-002，0.3.0 → 0.3.1）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.4.0、`roguelike-assets.md` 0.5.0 与 `art/ART.md` 3.0.0（8 向动画帧、章节主题门、手部武器小图）；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-29 | 变更记录（IT-003，0.3.1 → 0.3.2）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.5.0、`roguelike-assets.md` 0.6.0 与 `art/ART.md` 3.1.0，并指向界面素材接入规格（`roguelike-assets.md` §9.3）；§5.2「不做音效与界面」改为「不做音效；界面渲染接入已由 IT-003 落地」；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-29 | 状态同步（IT-003 S6 返工，版本保持 0.3.2）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.5.1、`roguelike-assets.md` 0.7.0 与 `art/ART.md` 3.2.0（新增街道道具 3 张、商人 4 帧 idle 引用，总数 466）；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-30 | 变更记录（IT-003 第 9 轮场景重做，0.3.2 → 0.3.3）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.5.1、`roguelike-assets.md` 0.8.0 与 `art/ART.md` 3.3.0（新增 street 场景整图 `scene_street_01.png`、门 32 × 64 俯视 T1 双开滑门，街道道具 3.3.0 废止历史，总数 467）；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-30 | 变更记录（IT-003 第 2 轮场景搭建，0.3.3 → 0.3.4）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.5.1、`roguelike-assets.md` 0.9.0 与 `art/ART.md` 3.4.0（street 改基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具，每房间按 `RoomId` 随机布局为纯表现，总数 482）；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-30 | 变更记录（IT-005，0.3.4 → 0.3.5）：按用户 2026-12-30 裁定明确 M0 战斗循环 `CombatLoop` 过滤 Boss 敌人、只用 `enemy.a`–`enemy.c`（§2.2 CL-3、§3）；规则、数值、配置键与日志口径未改 |
| 本人 | 2026-12-31 | 变更记录（IT-006，0.3.5 → 0.3.6）：仅同步引用与范围口径——§2.2 CL-2 / CL-3 / 敌人移动注明 IT-006 碰撞层仅作用于肉鸽房间 `RoguelikeRun`（四边 32 px 墙带与楼 / 车本体、预设出生点，见 `roguelike-core.md` 4.11），M0 `CombatLoop` 规则 / 边界 / 刷怪不变；§4 素材清单楼 / 车布局改「核心生成、画面与碰撞同源」并同步 `roguelike-assets.md` 1.0.1、`art/ART.md` 3.6.0；§5.1 新增 AC-M0-3、§5.2 补不做项；规则、数值、配置键与日志口径未改 |

| 本人 | 2026-12-31 | 变更记录（IT-006 S6 返工，0.3.6 → 0.3.7）：仅同步引用与障碍口径——§2.2 CL-2 / CL-3 与 §5.1 AC-M0-3 / §5.2 的障碍列举补红绿灯（四边 32 px 墙带与楼 / 车 / 红绿灯本体，见 `roguelike-core.md` 0.3.8 4.11）；§4 素材清单引用同步 `roguelike-assets.md` 1.0.2、`art/ART.md` 3.6.1；M0 `CombatLoop` 规则 / 数值 / 配置键 / 日志口径未改 |
| 本人 | 2027-01-02 | 变更记录（IT-018，0.3.9 → 0.4.0）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.6.0、`roguelike-assets.md` 3.0.0 与 `art/ART.md` 5.0.0（敌人受击帧 4 向 × 3 帧、主角 4 向 idle / walk 帧单手 / 双手两套）；新增 `### Open`；规则、数值、配置键与日志口径未改；历史 IT 条目未改写 |
| 本人 | 2026-12-31 | 变更记录（IT-008，0.3.8 → 0.3.9）：仅同步引用口径——§4 素材清单指向 `enemy-hurt.md` 0.5.2、`roguelike-assets.md` 1.1.0 与 `art/ART.md` 3.7.0（旧固定名兼容别名 6 张已删除，`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧，素材总数 482 → 476）；规则、数值、配置键与日志口径未改 |
| 本人 | 2027-01-02 | 状态同步（IT-018 S4 已落盘，版本保持 0.4.0）：§4 素材清单补 S4 落盘实测（Player 48 / Enemies 108 / Boss 72、含商人 232、总 png 296、斜向残留 0、`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`；`ENEMY_DIR_HOLD_MS = 150.0` ms）；`### Open` O-1 已回填关闭；规则、数值、配置键与日志口径未改；历史 IT 条目未改写 |
