# roguelike-core（肉鸽核心玩法）

状态：已评审
负责人：本人
范围：俯视角 2D 肉鸽射击玩法的核心循环、房间制关卡与 Chapter 结构、章末 Boss 战（Boss 房与 Boss 敌人）、经验 / 升级 / 三选一技能、技能池、地面 buff 点、金币与商人（买武器 / 升级武器）、武器、失败与重开；数值均为 AI 初值，可调；不含美术资源、界面与服务端联机
关联配置：shared/data/roguelike.json、shared/data/combat.json
关联 proto：无
版本：0.3.6
最后更新：2026-12-30

## 1. 需求摘要

| 项 | 内容 |
|---|---|
| 需求名 | roguelike-core |
| 一句话玩法 | 俯视角 2D 射击肉鸽：人类主角进入房间清空僵尸 → 门开启 → 进入下一间；击杀获得经验与金币，经验满则升级并从 3 个技能中选 1 个；地面固定点位提供血量 / 护甲 / 移速 buff；在固定商人处用金币买武器或升级武器；每章最后一间为 Boss 房，击杀章末 Boss 后走出口进入下一章；走完全部 Chapter 的房间即通关，生命归零则本局失败并可重开 |
| 触发条件 | 开局进入第 1 章第 1 间房 |
| 输入 | `shared/data/roguelike.json` 全部配置键（见第 6 章）；敌人基础数值（含 Boss 敌人与 `boss` 段）、地图尺寸与玩家基础属性引用 `shared/data/combat.json`（`enemies[]`、`map.width`、`map.height`、`player.maxHp`、`player.moveSpeed`、`player.contactRadius`） |
| 输出 | 局内状态变化（经验、等级、技能、金币、buff、武器等级、房间进度、Boss 阶段与攻击状态）；结束结果（通关 / 失败）；事件（升级、三选一、拾取、购买、武器升级、清房、入门、Boss 入场 / 阶段切换 / 击杀、章节完成、通关、死亡） |
| 涉及服务端接口 | 无（服务器不跑战斗，按交接文档 §9 第 7 条口径；4 个接口不变） |
| 不做项 | 见 8.2 |

## 2. 实现依赖

| 依赖 | 内容 | 说明 |
|---|---|---|
| `docs/design/combat-loop.md` | 固定步长 tick（20 ms）、玩家移动（方向键 / WASD）、自动瞄准开火、子弹飞行、敌人接触伤害与冷却、结束判定、日志 | 房间内战斗沿用其规则；本玩法把整局结束判定替换为房间清怪 / 通关 / 失败判定（见 4.2、4.9）；不使用 `combat.json` 的 `run.durationMs`、`run.killTarget`、`run.spawnIntervalMs`（分别由房间清空、`enemyCount`、`rooms[].spawnIntervalMs` 取代）；Boss 的 tick 推进与接触伤害冷却沿用其口径 |
| `docs/design/enemy-hurt.md` | 命中扣血、闪白、击退、死亡 | 原样复用，不改规则；Boss 同样适用（不设无敌帧、击退不衰减、致死即死） |
| `shared/data/combat.json` | `enemies[]` 基础生命 / 速度 / 接触伤害 / 冷却（含 Boss 敌人 `enemy.boss_c1` / `enemy.boss_c2` 及其 `boss` 段）；`map.width`、`map.height`；`player.maxHp`、`player.moveSpeed`、`player.contactRadius` | 原声明「只读取，不改动」自 IT-001 起改写：允许在 `enemies[]` 新增 2 条 Boss 敌人与 `boss` 段并递增 `version`（3 → 4，见第 6 章）；其余键不改动，本玩法只读取；房间倍率叠加在基础数值上（见 4.2） |
| `shared/data/roguelike.json` + `shared/data/roguelike.schema.json` | chapter / room / skill / buff / merchant / weapon / enemyRewards / run 配置 | 本玩法配置；IT-001 新增 2 间 Boss 房与 2 条 Boss 奖励并递增 `version`（1 → 2，见第 6 章）；所有可调参数见第 6 章 |
| `docs/design/roguelike-assets.md` | 素材唯一命名 / 路径 / 画布 / 视角契约（0.9.0，共 482 张：IT-001 45 张 + IT-002 新增 415 张 + IT-003 S6 返工新增 6 张 + IT-003 第 9 轮场景重做新增 1 张 + IT-003 第 2 轮场景搭建新增 15 张（旧 3 张 Props 同名覆盖不增数）；467 已落盘 + 15 张场景第 2 轮新增已落盘）；美术风格见 `art/ART.md`（3.4.0 像素霓虹规格） | Boss 素材（旧固定名兼容别名 `enemy_boss_c1_hit_01` / `enemy_boss_c2_hit_01`，128 × 128；8 向动画帧 `enemy_boss_c<n>_<state>_<dir>_<NN>`）见其 §7.2；素材清单见第 7 章 |

## 3. 状态与数据

### 3.1 单局状态

| 状态 | 进入条件 | 行为 | 离开 |
|---|---|---|---|
| 进行中 | 开局 / 重开 | 按房间推进主流程（第 4 章）；接受玩家移动与交互输入 | 通关或玩家生命 ≤ 0 → 结束 |
| 结束（通关） | 走完最后一个 Chapter 的最后一间房（章末 Boss 房）出口 | 停止推进，记录结果 | 可重开 |
| 结束（失败） | 玩家生命 ≤ 0 | 停止推进，记录结果 | 可重开 |

### 3.2 局内数据

| 数据 | 初值 | 变化来源 | 上下限 / 约束 |
|---|---|---|---|
| 章节与房间进度 | `chapters[0]` 的 `roomIds[0]` | 清房并走出口 → 下一间；章末 → 下一章第 1 间 | 按 `chapters[].roomIds` 顺序，只前进不回退 |
| 生命 | `player.maxHp`（`combat.json`） | 受击扣减（扣护甲后，含敌方子弹命中）；`maxHp` 效果提升并回复等量；`lifeOnKill` 击杀回复 | 0 到当前最大生命；下限 0，不出负血 |
| 最大生命 | `player.maxHp`（`combat.json`） | 技能 / buff 的 `maxHp` 效果（见 4.4 / 4.6） | ≥1 |
| 护甲 | 0 | 技能 / buff 的 `armor` 效果 | ≥0；每次受击最少受 1 点伤害（见 4.4） |
| 移动速度 | `player.moveSpeed`（`combat.json`） | 技能 / buff 的 `moveSpeedPercent` 效果 | 按 4.4 公式计算 |
| 等级 | 1 | 经验达到阈值 → +1（可连续） | `run.maxLevel` 封顶 |
| 经验 | 0 | 击杀获得 `enemyRewards[].xp`（经 `xpGainPercent` 修正）；升级扣阈值 | 满级后不再累积 |
| 金币 | `run.startingGold` | 击杀获得 `enemyRewards[].gold`（经 `goldGainPercent` 修正）；商人购买 / 升级扣费 | 下限 0；不跨局保留 |
| 技能 | 空 | 每次升级三选一，选中的技能层数 +1 | 每技能层数 ≤ `skills[].maxStacks` |
| buff | 空 | 拾取房间 `buffPoints` 点位，层数 +1 | 每 buff 层数 ≤ `buffs[].maxStacks` |
| 当前武器与等级 | `run.startingWeaponId` 等级 1 | 商人购买替换（等级重置为 1）；商人升级等级 +1 | 武器等级 ≤ `weapons[].levels` 长度 |
| 已拾取点位 | 空 | 拾取后记录，本局不再触发 | 每个房间的每个点位本局只触发一次 |
| Boss 战状态 | 非 boss 房为空；进入 boss 房为阶段 1、攻击循环下标 0、各计时器 0 | Boss 入场、受击转阶段、攻击循环推进、冲刺、召唤敌方子弹与召唤物（见 4.10） | 阶段 ∈ {1, 2}；仅 boss 房存在；离开房间 / Boss 死亡 / 重开清空 |

- 局内所有数据在重开时按 `run` 与 `chapters[0]` 重新初始化（见 4.9）；Boss 战状态（阶段、攻击循环下标、前摇 / 间隔 / 冲刺计时、敌方子弹、召唤物）同样清空。
- 敌人基础数值与玩家基础属性唯一来源为 `shared/data/combat.json`；本玩法只在其上叠加 `roguelike.json` 的倍率与修正。

## 4. 玩法规则（主流程）

### 4.1 核心循环

```text
开局 → 进入 Chapter 1 第 1 间房
  → 房间内战斗：清空本房间全部敌人（battle / elite）或直接与商人交互（shop）
  → 房间清空 → 出口门开启 → 玩家走到出口 → 进入下一间
  → 本章最后一间为 Boss 房：击杀 Boss → 门开启 → 玩家走到出口
  → 进入下一 Chapter 第 1 间；走完最后一个 Chapter 的 Boss 房出口 → 通关
穿插在循环中：击杀 → 经验 → 升级 → 三选一技能；击杀 → 金币 → 商店买 / 升级武器；地面固定点位拾取 buff
```

- RG-1：一局从 `chapters` 第 1 章的第 1 间房开始，按 `chapters` 数组顺序推进，不跳章、不回退。
- RG-2：进入房间即触发该房间内容：`battle` / `elite` 按 4.2 刷怪；`boss` 按 4.10 刷出 Boss；`shop` 不刷怪（见 4.7）。
- RG-3：`battle` / `elite` / `boss` 房间的全部敌人死亡即房间清空，出口门开启；`shop` 房间门默认开启。
- RG-4：门开启后，玩家中心与 `rooms[].exit` 坐标距离 ≤ `run.doorRadius` 即进入下一间；走完最后一个 Chapter 最后一间房（Boss 房）的出口即通关（见 4.9、4.10）。
- 注（IT-002，纯表现映射；IT-003 第 9 轮场景重做修订，3.3.0）：章节主题门为纯表现映射：门贴图 32 × 64 俯视 T1 双开滑门，左上角 `(0, 0)` 对齐 `(exit.x + 28, exit.y - 32)`（`rect.x = exit.x + 28`、`rect.y = exit.y − 32`，即 x = 928，占满右墙带 928–959 整段墙厚、贴 x = 959 外缘，透明边 ≤ 1 px；当前 `exit = (900, 270)` → 绘制框 x 928..959、y 238..301）；旧 64 × 64 正面门与画布中心对齐 `exit + (4, 0)` 口径作废；`DoorOpen = false` 画 `door_<theme>_closed.png`、`DoorOpen = true` 画 `door_<theme>_open.png`，主题按当前章节 `street` / `subway`（street 主题背景为单张场景整图 `scene_street_01.png`，subway 仍用 32 × 32 图块）；进入判定仍按 RG-4 距离 ≤ `run.doorRadius`（32 px），规则与数值不变（门素材见 `docs/design/roguelike-assets.md` §8.3、`art/ART.md` 3.3.0 §2.6）。

### 4.2 Chapter 与房间制关卡

- Chapter 与关卡序列：`chapters[]` 按数组顺序串联；每个 Chapter 的关卡 = `chapters[].roomIds` 的顺序列表（引用 `rooms[].id`），长度即该 Chapter 的关卡数，可任意配置（schema 约束 1–20 间）。每章 `roomIds` 末位必须是 `boss` 房且每章恰有 1 间（启动前校验，见第 6 章与 EX-16）。初值：Chapter 1 为 5 关（原 4 关 + 末位 `room.c1_boss`），Chapter 2 为 6 关（原 5 关 + 末位 `room.c2_boss`）。
- 房间类型 `rooms[].type`：

| 类型 | 内容 | 刷怪 | 门 |
|---|---|---|---|
| `battle` 普通战 | 按 `enemyPool` 轮换刷 `enemyCount` 只敌人 | 是 | 清空后开启 |
| `elite` 精英战 | 同 `battle`，但房间倍率更高（由配置决定） | 是 | 清空后开启 |
| `shop` 商店房 | 不刷怪，出现固定商人（见 4.7） | 否（`enemyCount` 必须为 0、`enemyPool` 必须为空） | 进入即开启 |
| `boss` Boss 房 | 仅 1 只 Boss 敌人（每章章末 1 间，见 4.10） | 是（进入房间第 1 个 tick 刷出 1 只 Boss，不轮换） | Boss 死亡后开启 |

- `boss` 房约束：`enemyCount` 必须为 1；`enemyPool` 必须恰好 1 项且为 Boss 敌人 id（匹配 `^enemy\.boss_c[0-9]+$`，初值 `enemy.boss_c1` / `enemy.boss_c2`）；`spawnIntervalMs` 仍须填写（schema 要求）但不参与刷怪计时；房间倍率（`enemyHpPercent` / `enemyDamagePercent` / `enemySpeedPercent`）同样作用于 Boss（初值均为 100，不再额外缩放）。
- 房间难度倍率（逐房间可配）：
  - 敌人生命 = `combat.json` 的 `enemies[].maxHp` × `rooms[].enemyHpPercent` / 100，向下取整，最低 1。
  - 接触伤害 = `enemies[].contactDamage` × `rooms[].enemyDamagePercent` / 100，向下取整，最低 0。
  - 移动速度 = `enemies[].speed` × `rooms[].enemySpeedPercent` / 100，向下取整，最低 1。
  - 受击闪白与接触伤害冷却沿用 `combat.json` 的 `enemies[].hitFlashMs`、`enemies[].contactCooldownMs`。
  - Boss 的 `maxHp` / `speed` / `contactDamage` 同公式缩放；`boss` 段（阶段阈值、攻击参数）不参与房间倍率。
- 刷怪规则（沿用 `combat-loop.md` 的刷新方式）：进入房间时场上 0 只敌人；每 `rooms[].spawnIntervalMs` 在房间边缘随机点刷出 1 只，种类按 `enemyPool` 数组顺序轮换；累计刷出 `enemyCount` 只后不再刷；全部被击杀即房间清空。`boss` 房不走本段轮换刷怪规则，按 4.10 刷出 Boss。
- 地图尺寸与玩家活动范围沿用 `combat.json` 的 `map.width` × `map.height`；每间房独立开始战斗：进入新房间时玩家位于房间中心（`map.width` / 2、`map.height` / 2），场上无残留敌人与子弹（含敌方子弹与召唤物）。
- 房间清空后不再刷怪；未清空时门不开启（见 RG-3）。

### 4.3 战斗与击杀结算

- 玩家移动、自动开火、子弹飞行、接触伤害、受击与死亡表现沿用 `combat-loop.md` 与 `enemy-hurt.md`；武器数值取「当前武器当前等级」（见 4.8），并叠加技能与 buff 修正（见 4.4）。
- 击杀敌人立即结算奖励：经验 = `enemyRewards[].xp` × (100 + Σ `xpGainPercent`) / 100，向下取整；金币 = `enemyRewards[].gold` × (100 + Σ `goldGainPercent`) / 100，向下取整。Boss 击杀同样按 `enemyRewards[]` 结算（见 4.10）；Boss 召唤物按常规敌人条目结算。
- 击杀回血：技能 `lifeOnKill` 层数 > 0 时，每击杀 1 个敌人回复 Σ 层数 × `value` 点生命，不超过最大生命。
- 击杀使经验达到阈值 → 触发升级（见 4.4）。

### 4.4 经验、升级与三选一技能

- RG-5：从等级 L 升到 L+1 所需经验 = `run.levelUpBaseXp + (L − 1) × run.levelUpXpStep`。
- RG-6：经验 ≥ 阈值 → 等级 +1 并扣除该阈值经验，剩余经验保留；若仍 ≥ 新等级阈值则继续升级（连续升级依次处理）；达到 `run.maxLevel` 后不再累积经验、不再升级。
- RG-7（三选一）：每升 1 级弹出一次三选一技能界面，界面打开期间时间冻结（敌人移动、开火冷却、刷怪计时全部暂停；Boss 房内 Boss 移动、攻击计时与敌方子弹移动同样暂停）。从可入池技能（层数 < `skills[].maxStacks`）中等概率不重复抽 `run.levelUpChoiceCount` 个（初值 3，即固定三选一）；玩家选 1 个 → 该技能层数 +1 → 关闭界面恢复。
- RG-8（技能效果）：同种 `effect` 的加成先按层数求和，再统一计算；效果语义如下：

| effect | 效果 | 计算 |
|---|---|---|
| `damagePercent` | 子弹伤害加成 | 子弹伤害 = 武器当前等级 `damage` × (100 + Σ层数×value) / 100，向下取整，最低 1 |
| `fireRatePercent` | 开火频率加成 | 开火冷却 = 武器当前等级 `cooldownMs` × 100 / (100 + Σ层数×value)，向下取整，最低 50 毫秒 |
| `pierce` | 穿透 | 子弹命中后可额外穿透 Σ层数×value 个敌人（0 = 命中首个敌人即消失） |
| `projectileCount` | 弹丸数 | 每次开火弹丸数 = 武器当前等级 `pellets` + Σ层数×value；总弹丸数 > 1 时以瞄准方向为中轴按武器 `spreadDeg` 均分（相邻夹角 = `spreadDeg` /（总弹丸数 − 1）；`spreadDeg` = 0 时全部同轨） |
| `maxHp` | 最大生命 | 最大生命 + Σ层数×value，同时当前生命 + 同值 |
| `armor` | 护甲 | 每次受击伤害 = max(1, 原伤害 − Σ层数×value) |
| `lifeOnKill` | 击杀回血 | 每击杀 1 个敌人回复 Σ层数×value 点生命（不超过最大生命） |
| `moveSpeedPercent` | 移动速度加成 | 玩家移动速度 = `player.moveSpeed` × (100 + Σ层数×value) / 100，向下取整，最低 1 |
| `xpGainPercent` | 经验加成 | 击杀经验 = `enemyRewards[].xp` × (100 + Σ层数×value) / 100，向下取整 |
| `goldGainPercent` | 金币加成 | 击杀金币 = `enemyRewards[].gold` × (100 + Σ层数×value) / 100，向下取整 |

- 可入池技能不足 `run.levelUpChoiceCount` 个时按异常流程处理（见第 5 章）。
- 技能只在本局有效，重开清空。

### 4.5 技能池

- 技能池由 `skills[]` 定义：`id`、`name`、`family`（系别）、`effect`、`value`（每层数值）、`maxStacks`（层数上限）、`description`。系别枚举：`firepower` 火力 / `pierce` 穿透 / `survival` 生存 / `mobility` 机动 / `economy` 经济。
- 初版技能池 10 个（每层数值 `value` 与层数上限 `maxStacks` 以 `shared/data/roguelike.json` 为准；下表为系别与效果语义）：

| 技能 id | 名称 | 系别 | effect | 说明 |
|---|---|---|---|---|
| skill.power_shot | 强化弹药 | firepower | damagePercent | 按层数提高子弹伤害 |
| skill.rapid_fire | 快速射击 | firepower | fireRatePercent | 按层数提高开火频率 |
| skill.pierce | 穿透弹 | pierce | pierce | 按层数增加子弹穿透数 |
| skill.multishot | 散射弹幕 | pierce | projectileCount | 按层数增加每次开火的弹丸数 |
| skill.vitality | 强健体魄 | survival | maxHp | 按层数提高最大生命并回复等量生命 |
| skill.armor_up | 护甲强化 | survival | armor | 按层数提高护甲（受击最低 1 点伤害） |
| skill.vampirism | 嗜血 | survival | lifeOnKill | 按层数提高每击杀回复的生命 |
| skill.fleet_foot | 轻装上阵 | mobility | moveSpeedPercent | 按层数提高移动速度 |
| skill.scholar | 学者 | economy | xpGainPercent | 按层数提高击杀经验 |
| skill.scavenger | 拾荒者 | economy | goldGainPercent | 按层数提高击杀金币 |

- 设计原则：系别表达协同方向（firepower 叠加输出、pierce 叠加清群、survival 提升容错、mobility 提升走位、economy 加速成长）；三选一不设保底（见待确认）。
- 新增技能：在 `skills[]` 增一行并选用已有 `effect` 枚举即可；新增 `effect` 属框架扩展，须同步程序实现。

### 4.6 地面 buff 点

- `rooms[].buffPoints[]` 在房间地面固定点位放置 buff：每项 `{buffId, x, y}`，坐标为逻辑单位（1 单位 = 1 px）；同一房间 0–8 个点位。
- RG-9（拾取）：玩家中心与点位距离 ≤ `run.buffPickupRadius` 即触发拾取；该 buff 层数 +1（不超过 `buffs[].maxStacks`），点位消失（本局该点位不再触发）。
- buff 效果枚举三种：`maxHp`（最大生命 +value 并回复等量生命）、`armor`（护甲 +value）、`moveSpeedPercent`（移动速度 +value%）；与技能同种 effect 的数值相加后统一计算（见 4.4 表）。
- buff 与技能层数独立计，互不占用层数上限。

### 4.7 金币与商人

- RG-10（金币）：来源 = 击杀敌人按 4.3 公式获得；初值 `run.startingGold`；消费 = 商人购买武器、升级武器；金币不足不可交易；金币下限 0，不跨局保留。
- RG-11（商人位置）：固定坐标 `merchant.x`、`merchant.y`；仅 `shop` 房间出现（所有 shop 房共用同一坐标配置）。玩家中心与商人距离 ≤ `merchant.interactRadius` 时可触发交互并打开商人界面。
- RG-12（购买武器）：货架 = `merchant.stock`（武器 id 列表）。选定武器后：若金币 ≥ 该武器 `price` 且该武器不是当前持有武器 → 扣 `price`，当前武器替换为该武器、等级重置为 1（旧武器消失、不退款）；金币不足或已是当前武器 → 不可购买（不扣费）。
- RG-13（升级武器）：当前武器等级 L 未满级（L < 该武器 `levels` 长度）且金币 ≥ `upgradeCosts[L − 1]`（`upgradeCosts[0]` 为 1→2 级费用，依次类推）→ 扣费并升级到 L+1；已满级或金币不足 → 不可升级（不扣费）。
- 价格递增：同一武器的升级费用按等级逐级写在 `upgradeCosts[]` 中，初值递增（见配置）。

### 4.8 武器

- 武器定义在 `weapons[]`：`id`、`name`、`price`、`levels[]`（等级表，1–20 级）、`upgradeCosts[]`（升级费用表，长度 = `levels` 长度 − 1）。
- 每级属性：`damage`（单发伤害）、`cooldownMs`（开火冷却）、`bulletSpeed`（子弹速度）、`knockback`（击退）、`pellets`（每发弹丸数）、`spreadDeg`（总散布角）。
- 开火规则沿用 `combat-loop.md`：自动瞄准最近存活敌人，每 `cooldownMs` 最多开火 1 次；子弹命中首个敌人消失（有 `pierce` 时按 4.4 穿透）；飞出地图边界消失。开火冷却、伤害、子弹速度、击退、弹丸数按 4.4 的公式叠加技能修正后生效。
- 初版武器 3 把：`weapon.pistol` 手枪（起始武器，`price` 为 0）、`weapon.smg` 冲锋枪、`weapon.shotgun` 霰弹枪；数值见 `shared/data/roguelike.json`。

### 4.9 失败与重开

- RG-14（失败）：玩家生命 ≤ 0 → 本局立即失败，停止推进与输入（死亡优先于清房 / 通关判定，见第 5 章 EX-9、EX-19）。
- RG-15（通关）：走完最后一个 Chapter 最后一间房（Boss 房）的出口 → 本局通关，停止推进。
- RG-16（重开）：失败或通关后可选择重开，新开一局并按 3.2 初值重置全部局内数据——等级 1、经验 0、金币 `run.startingGold`、技能清空、buff 清空、武器 = `run.startingWeaponId` 等级 1、进度回 `chapters[0].roomIds[0]`、Boss 战状态清空（阶段 1、攻击循环下标 0、各计时器清零、敌方子弹与召唤物清空）。
- 无局外成长：不保留任何跨局数值、解锁与存档（见 8.2）。

### 4.10 章末 Boss 战

#### 4.10.1 概述与进入

- 每章最后一间为 `boss` 房，共 2 个 Boss：`chapter.1` 街区 → `enemy.boss_c1`（设计称谓「霓虹暴走机兵」）、`chapter.2` 地铁站 → `enemy.boss_c2`（设计称谓「深轨巨像」）；称谓仅文档描述用，不入配置。章节与 Boss 的对应关系由配置决定（初值见 4.10.6），不硬编码。
- RG-17（Boss 入场）：进入 `boss` 房第 1 个 tick，在 Boss 出生点刷出 `enemyPool[0]` 对应的 1 只 Boss；Boss 出生点 = `(floor(map.width / 2), floor(map.height / 4))`（初值 `480, 135`），不占用 `spawnIntervalMs`，不在房间边缘随机刷出，不走 `enemyPool` 轮换。Boss 初始生命、接触伤害、速度按 4.2 房间倍率公式计算；初始阶段 1、攻击循环下标 0、各计时器 0，场上无敌方子弹与召唤物。
- 事件（下一轮实现）：Boss 入场、Boss 阶段切换、Boss 击杀。

#### 4.10.2 清房与通关

- RG-18（清房）：Boss 死亡即房间清空，门开启；Boss 死亡时，场上由该 Boss 召唤的召唤物与敌方子弹立即消失，不结算经验与金币；召唤物在被击杀时按 4.3 正常结算（走 `enemyRewards`）。
- RG-19（出口）：Boss 房出口规则同 RG-4：门开启后玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius` → 进入下一间；章末 Boss 房为本章最后一间，走出口 → 下一 Chapter 第 1 间（`chapters[].roomIds[0]`）；最后一章 Boss 房走出口 → 通关（RG-15）。

#### 4.10.3 阶段

- RG-20（两阶段）：Boss 有阶段 1 / 阶段 2。进入时为阶段 1；一次受击结算后，若 Boss 生命 > 0 且 ≤ 当前最大生命（房间倍率后）× `boss.phase2HpPercent` / 100（向下取整），同一 tick 立即进入阶段 2。
  - 无无敌帧、不暂停受击判定：阶段切换沿用 `enemy-hurt.md`（存活期间每一发命中都按 2.1 结算）；阶段只切换一次，阶段 2 不回退；表现层以着色 / 闪白表达（阶段 2 常驻电光紫 `#9d4edd` 叠色 alpha 约 0.25 + 阶段切换瞬间白闪 200 ms，见 4.10.7），不新增阶段专用帧（见 `roguelike-assets.md` §7.2；IT-002 起 Boss 受击帧按 8 向 `hit` 3 帧出图，见 `art/ART.md` §2.4）。
  - 单次受击后生命 ≤ 0 → 直接死亡，不进入阶段 2（EX-18）。
- RG-21（阶段差异）：阶段 1 按 `boss.phase1Attacks` 数组顺序循环攻击；阶段 2 按 `boss.phase2Attacks` 数组顺序循环攻击（同名字段取各自条目值，弹幕密度与速度由配置表达）。

#### 4.10.4 移动与攻击循环

- RG-22（移动）：非前摇 / 非冲刺期间，Boss 按常规敌人规则直线朝玩家移动，速度 = `enemies[].speed` × `rooms[].enemySpeedPercent` / 100（向下取整，最低 1）；前摇期间 Boss 停步（不移动）；冲刺期间按 `dashSpeed` 沿锁定方向移动（见攻击类型 `dash`）。
- RG-23（攻击循环）：Boss 入场后先等待 `boss.attackIntervalMs`，再开始攻击序列第 1 个攻击的前摇；此后每个攻击依次经历「前摇 `telegraphMs` → 释放 → 间隔 `boss.attackIntervalMs`」并循环。攻击顺序 = 当前阶段攻击序列的数组顺序（固定、非随机）。前摇为可视预警（按攻击类型显示预警区域，不含文字；预警几何每帧以当前 Boss 位置重算，见 4.10.7）；前摇期间 Boss 可受击、可被击退。
- RG-24（阶段切换与攻击循环）：阶段切换时正在前摇或释放中的攻击不打断，按当前攻击完成；完成后攻击循环下标重置为 0，改按阶段 2 的 `phase2Attacks` 从下标 0 继续（EX-17）。
- 攻击类型（`phase1Attacks[]` / `phase2Attacks[]` 条目 `type` 枚举，4 种）：

| type | 名称 | 前摇方向锁定 | 释放效果 | 必填参数 |
|---|---|---|---|---|
| `fan` | 扇形弹幕 | 前摇开始瞬间锁定方向 = Boss → 玩家当前位置 | 从 Boss 位置朝锁定方向以中轴发射 `count` 发敌方子弹，相邻夹角 = `spreadDeg` / (count − 1)（`count` = 1 时单发；`spreadDeg` = 0 时同轴） | `telegraphMs`、`count`、`spreadDeg`、`bulletSpeed`、`bulletDamage` |
| `ring` | 环形弹幕 | 不锁定方向 | 以 Boss 位置为圆心向 360° 均匀发射 `count` 发敌方子弹，相邻夹角 = 360 / `count`，首发射向 +x（正右）并顺时针均分；不随玩家变化、不旋转 | `telegraphMs`、`count`、`bulletSpeed`、`bulletDamage` |
| `dash` | 冲锋 | 前摇开始瞬间锁定方向 = Boss → 玩家当前位置 | Boss 沿锁定方向以 `dashSpeed` 直线移动 `dashDurationMs` 后停止（不跟踪玩家转向）；碰到地图边界立即停在边界（EX-21）；前摇预警走廊按地图边界截断且每帧以当前 Boss 位置重算（见 4.10.7）；冲锋接触玩家按接触伤害规则结算（`player.contactRadius`、`contactCooldownMs`），无额外伤害 | `telegraphMs`、`dashSpeed`、`dashDurationMs` |
| `summon` | 召唤 | 不锁定方向 | 前摇结束在 Boss 当前位置左右两侧刷出 `summonCount` 只 `summonEnemyId` 召唤物：第 1 只左 48 px、第 2 只右 48 px、第 3 只左 96 px，依次左右交替、间隔 48 px；出生点夹在地图内 `[0, map.width]` × `[0, map.height]`（EX-22）；召唤物为常规敌人（HP / 速度 / 接触伤害按 4.2 房间倍率缩放，AI 与普通敌人一致：直线追击 + 接触伤害） | `telegraphMs`、`summonEnemyId`、`summonCount` |

- 敌方子弹（`fan` / `ring` 产生）：
  - RG-25（飞行）：敌方子弹与玩家子弹、敌人互相不碰撞；每 tick 按 20 ms 推进位移（速度 `bulletSpeed`，逻辑单位/秒，1 单位 = 1 px）；飞出地图边界即消失。
  - RG-26（命中玩家）：玩家中心与敌方子弹中心距离 ≤ `player.contactRadius` 即命中：玩家扣血 = max(1, 子弹 `bulletDamage` − Σ护甲)（护甲公式同 4.4 `armor` 效果），生命下限 0；该子弹立即消失；同一子弹只结算 1 次；玩家生命 ≤ 0 → 立即失败（RG-14，死亡优先，EX-19）。

#### 4.10.5 受击、死亡、奖励与确定性

- RG-27（受击 / 死亡）：Boss 受击扣血、闪白（`hitFlashMs`）、击退（`weapon.knockback`，不衰减）、死亡立即从场上消失，全部沿用 `enemy-hurt.md`，无例外（不设无敌帧）。
- RG-28（击杀奖励）：Boss 死亡按 4.3 公式经 `enemyRewards[]` 结算经验与金币（初值 `enemy.boss_c1`：xp 40 / gold 50；`enemy.boss_c2`：xp 80 / gold 100）；Boss 击杀触发升级与三选一（同 4.4）。召唤物被击杀按 `enemyRewards[]` 对应常规敌人条目结算。
- RG-29（确定性）：Boss 战全部逻辑走固定 20 ms tick；随机数只来自注入 seed 的确定性随机源；本版 Boss 行为不消耗随机数（出生点固定、攻击序列固定、`fan` / `dash` 方向在前摇开始锁定、`ring` 角度固定、召唤物出生点固定），同一 seed 与同一输入序列必须得到同一结果。
- `StateHash` 须覆盖 Boss 新增状态：Boss 阶段、攻击循环下标、攻击阶段（前摇 / 间隔 / 冲刺）、前摇剩余 tick、间隔剩余 tick、冲刺剩余 tick 与锁定方向、敌方子弹列表（坐标、速度、伤害）；召唤物作为常规敌人已由现有敌人状态覆盖。
- 确定性实现约束沿用既有口径：固定 tick 推进、不使用系统时钟与未注入种子的随机源（见 `combat-loop.md` 2.2）。

#### 4.10.6 初值

Boss 数值初值（`shared/data/combat.json` 的 `enemies[]`，AI 初值，可调；房间倍率初值均为 100）：

| 项 | `enemy.boss_c1`（第一章 · 街区） | `enemy.boss_c2`（第二章 · 地铁站） |
|---|---|---|
| 设计称谓（仅文档用，不入配置） | 霓虹暴走机兵 | 深轨巨像 |
| `maxHp` | 900 | 1500 |
| `hitFlashMs` | 120 | 150 |
| `speed` | 35 | 28 |
| `contactDamage` | 20 | 24 |
| `contactCooldownMs` | 1000 | 1000 |
| `boss.phase2HpPercent` | 50 | 50 |
| `boss.attackIntervalMs` | 1600 | 1400 |
| `boss.phase1Attacks` | ① `fan` telegraphMs 500 / count 5 / spreadDeg 60 / bulletSpeed 180 / bulletDamage 8<br>② `dash` telegraphMs 600 / dashSpeed 320 / dashDurationMs 600 | ① `ring` telegraphMs 500 / count 12 / bulletSpeed 150 / bulletDamage 10<br>② `summon` telegraphMs 600 / summonEnemyId `enemy.b` / summonCount 2 |
| `boss.phase2Attacks` | ① `fan` telegraphMs 400 / count 7 / spreadDeg 90 / bulletSpeed 200 / bulletDamage 8<br>② `ring` telegraphMs 400 / count 12 / bulletSpeed 170 / bulletDamage 8<br>③ `dash` telegraphMs 450 / dashSpeed 380 / dashDurationMs 700 | ① `ring` telegraphMs 450 / count 16 / bulletSpeed 170 / bulletDamage 12<br>② `summon` telegraphMs 500 / summonEnemyId `enemy.b` / summonCount 2<br>③ `fan` telegraphMs 400 / count 7 / spreadDeg 90 / bulletSpeed 200 / bulletDamage 12 |

Boss 房与奖励初值（`shared/data/roguelike.json`，AI 初值，可调）：

| 项 | 初值 |
|---|---|
| `chapter.1.roomIds` | `["room.c1_r1", "room.c1_r2", "room.c1_shop", "room.c1_elite", "room.c1_boss"]`（5 关） |
| `chapter.2.roomIds` | `["room.c2_r1", "room.c2_r2", "room.c2_shop", "room.c2_r3", "room.c2_elite", "room.c2_boss"]`（6 关） |
| `room.c1_boss` | `type: boss`，`enemyPool: ["enemy.boss_c1"]`，`enemyCount: 1`，`spawnIntervalMs: 1500`（不生效），`enemyHpPercent: 100`，`enemyDamagePercent: 100`，`enemySpeedPercent: 100`，`exit: {x: 900, y: 270}`，`buffPoints: []` |
| `room.c2_boss` | `type: boss`，`enemyPool: ["enemy.boss_c2"]`，`enemyCount: 1`，`spawnIntervalMs: 1500`（不生效），`enemyHpPercent: 100`，`enemyDamagePercent: 100`，`enemySpeedPercent: 100`，`exit: {x: 900, y: 270}`，`buffPoints: []` |
| `enemyRewards` 新增 | `{id: "enemy.boss_c1", xp: 40, gold: 50}`、`{id: "enemy.boss_c2", xp: 80, gold: 100}` |

#### 4.10.7 表现与边界口径（IT-005 用户裁定，2026-12-30）

| # | 项 | 口径 |
|---|---|---|
| 1 | 阶段 2 表现 | 阶段 2 期间 Boss 整帧常驻电光紫 `#9d4edd` 叠色（`art/ART.md` §4.1 语义色「Boss = 电光紫」，alpha 约 0.25）；阶段切换瞬间白闪 200 ms；不新增阶段专用帧 / 素材；叠色覆盖整帧、含脚底阴影一并染色属允许的近似口径 |
| 2 | Boss 血条 | Boss 隐藏世界层 4 px 小血条，只保留 HUD 顶部 Boss 血条（`ui_hud_boss_bar_frame` / `ui_hud_boss_bar_fill`，见 `roguelike-assets.md` §9.3.2.1） |
| 3 | `dash` 前摇预警走廊 | 按地图边界截断：长度 = min(`dashSpeed` × `dashDurationMs`, 沿锁定方向到地图边界的距离)；预警几何每帧以当前 Boss 位置重算（前摇期间 Boss 可被击退，不缓存起点） |
| 4 | M0 战斗循环边界 | M0 的 `CombatLoop` 过滤 Boss 敌人，只用 `enemy.a`–`enemy.c`（与 `combat-loop.md` §3 一致）；Boss 敌人与 `boss` 段只由本文件 4.10 消费 |

## 5. 异常流程

| 编号 | 场景 | 处理 |
|---|---|---|
| EX-1 | 升级时可入池技能（未满层）不足 3 个 | 展示全部可用技能（1–2 个）；可用技能为 0 个时跳过选择，仅等级 +1 |
| EX-2 | 一次结算使经验跨越多级 | 连续升级：每级各弹出一次三选一，按升级顺序逐个处理；阈值按新等级重新计算；只处理到 `run.maxLevel` 为止 |
| EX-3 | 三选一或商人界面打开时战斗仍在进行 | 界面打开期间时间冻结（敌人移动、开火冷却、刷怪计时暂停；Boss 房内 Boss 移动、攻击计时与敌方子弹移动同样暂停）；关闭界面后恢复 |
| EX-4 | 达到 `run.maxLevel` 后继续击杀 | 不再累积经验、不触发升级；金币照常获得 |
| EX-5 | 金币不足以购买武器或升级武器 | 交易不可用、不扣费、数值不变 |
| EX-6 | 当前武器已满级再点升级 | 不可升级、不扣费 |
| EX-7 | 购买已当前持有的武器 | 不可购买、不扣费 |
| EX-8 | buff 层数已达 `maxStacks` 后拾取同 buff 点位 | 层数不增（不生效），点位仍消失 |
| EX-9 | 玩家生命 ≤ 0 的同一时刻击杀最后一个敌人 / 走出口 | 死亡优先：判失败（不再判清房 / 通关） |
| EX-10 | 门未开启时触碰 `exit` 坐标 | 不进入下一间（门仅在房间清空后开启；`shop` 房默认开启） |
| EX-11 | 房间配置不合法（`battle` / `elite` 的 `enemyPool` 为空或 `enemyCount` 为 0；`shop` 的 `enemyCount` 大于 0 或 `enemyPool` 非空；`boss` 的 `enemyCount` ≠ 1、`enemyPool` 非恰好 1 项或含非 Boss 敌人 id） | schema 校验拦截（`boss` 条件块见第 6 章），配置无法通过校验；不进入游戏 |
| EX-12 | 配置引用缺失（`roomIds` 指向不存在的 `room.id`、`buffPoints[].buffId` 未定义、`startingWeaponId` / `merchant.stock[]` 指向不存在的 `weapon.id`、`enemyPool[]` 指向未定义敌人、`boss` 房 `enemyPool[0]` 指向的敌人无 `boss` 段、`summonEnemyId` 指向未定义敌人或 Boss 敌人、`enemyRewards[]` 未覆盖 `combat.json` 全部 `enemies[].id`） | 启动前引用校验失败，不进入游戏，报出缺失的引用 id |
| EX-13 | 同一房间 `buffPoints` 重复（同坐标或同 buff 重复） | 不拦截：按数组顺序各点位独立生效，重复点位共存 |
| EX-14 | 失败 / 通关后重开 | 按 4.9 重置全部局内数据，从 `chapters[0].roomIds[0]` 开始 |
| EX-15 | 房间清空后玩家不走向出口（原地停留） | 无时间限制：门保持开启，等待玩家走向出口（不做超时判负） |
| EX-16 | 章节序列中 `boss` 房缺失、多于 1 间或不在 `roomIds` 末位 | 启动前校验失败，不进入游戏，报出违规的章节 id 与房间 id |
| EX-17 | 阶段切换发生在 Boss 前摇或释放中 | 当前攻击不打断，完成后攻击循环下标重置为 0，按阶段 2 序列从下标 0 继续（RG-24） |
| EX-18 | 单次受击使 Boss 生命从高于阈值直接 ≤ 0 | 直接死亡，不进入阶段 2；按 Boss 死亡结算（清房、门开启、奖励，RG-18 / RG-28） |
| EX-19 | 同一 tick 玩家生命 ≤ 0 且 Boss 死亡 / 走出口 | 死亡优先：判失败，不判清房 / 通关（与 EX-9 同口径）；Boss 死亡导致的召唤物与敌方子弹消失不改变判定结果 |
| EX-20 | Boss 房内重开 / 离开房间 | 重开按 RG-16 重置 Boss 状态；离开房间（切房 / 重开）时清空 Boss 状态、召唤物与敌方子弹 |
| EX-21 | Boss 冲锋途中碰到地图边界 | 立即停在边界、冲锋提前结束，进入攻击间隔计时 |
| EX-22 | 召唤物出生点超出地图边界 | 出生点坐标夹在 `[0, map.width]` × `[0, map.height]` 内 |

## 6. 数值与配置（配置与边界）

- 配置唯一来源：`shared/data/roguelike.json` 与 `shared/data/combat.json`（Boss 敌人与 `boss` 段）；约束定义：`shared/data/roguelike.schema.json` 与 `shared/data/combat.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改对应配置，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改配置。
- 本轮（IT-001 设计轮）只写入口径，配置 JSON 与 schema 改动留待下一轮程序任务实施；变更点见 6.2 与 6.3。

### 6.1 `roguelike.json` 配置键

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `version` | 配置版本 | — | 整数 ≥1（IT-001：1 → 2） | 契约 |
| `run.startingWeaponId` | 起始武器 id | — | 匹配 `^weapon\.[a-z0-9_]+$` | AI 初值，可调 |
| `run.startingGold` | 初始金币 | 金币 | 0–9999 | AI 初值，可调 |
| `run.maxLevel` | 玩家等级上限 | 级 | 1–99 | AI 初值，可调 |
| `run.levelUpBaseXp` | 1→2 级所需经验 | 点 | 1–9999 | AI 初值，可调 |
| `run.levelUpXpStep` | 每级经验增量（阈值 = base + (L−1)×step） | 点 | 0–9999 | AI 初值，可调 |
| `run.levelUpChoiceCount` | 每次升级技能选项数（固定三选一 = 3） | 个 | 1–5 | AI 初值，可调 |
| `run.buffPickupRadius` | buff 拾取半径 | px | 1–999 | AI 初值，可调 |
| `run.doorRadius` | 出口触发半径 | px | 1–999 | AI 初值，可调 |
| `enemyRewards[]` | 击杀奖励条目数组 | — | 数组 1–8 项（IT-001 由 1–3 放宽） | 契约 |
| `enemyRewards[].id` | 敌人 id（对应 `combat.json` 的 `enemies[].id`） | — | 匹配 `^enemy\.[a-z0-9_]+$`（IT-001 由枚举 `enemy.a`–`enemy.c` 放宽，含 `enemy.boss_c1` / `enemy.boss_c2`） | AI 初值，可调 |
| `enemyRewards[].xp` | 击杀经验 | 点 | 1–9999 | AI 初值，可调 |
| `enemyRewards[].gold` | 击杀金币 | 金币 | 0–9999 | AI 初值，可调 |
| `chapters[].id` | 章节 id | — | 匹配 `^chapter\.[a-z0-9_]+$` | AI 初值，可调 |
| `chapters[].name` | 章节显示名 | — | 字符串 1–60 字 | AI 初值，可调 |
| `chapters[].roomIds` | 章节关卡序列（引用 `rooms[].id`，长度即关卡数） | — | 字符串数组 1–20 项；每章恰有 1 间 `boss` 房且在末位（启动前校验） | AI 初值，可调 |
| `rooms[].id` | 房间 id | — | 匹配 `^room\.[a-z0-9_]+$` | AI 初值，可调 |
| `rooms[].type` | 房间类型 | — | 枚举 `battle` / `elite` / `shop` / `boss`（IT-001 新增 `boss`） | AI 初值，可调 |
| `rooms[].enemyPool` | 敌人池 | — | 数组 0–3 项，每项匹配 `^enemy\.[a-z0-9_]+$`；`battle` / `elite` 至少 1 项，`shop` 必须为空，`boss` 恰好 1 项且匹配 `^enemy\.boss_c[0-9]+$` | AI 初值，可调 |
| `rooms[].enemyCount` | 本房间敌人总数 | 只 | 0–99；`battle` / `elite` 为 1–99，`shop` 必须为 0，`boss` 必须为 1 | AI 初值，可调 |
| `rooms[].spawnIntervalMs` | 刷怪间隔（`boss` 房不参与刷怪计时，仍须填写） | 毫秒 | 100–60000 | AI 初值，可调 |
| `rooms[].enemyHpPercent` | 敌人生命倍率 | % | 50–1000 | AI 初值，可调 |
| `rooms[].enemyDamagePercent` | 敌人伤害倍率 | % | 50–1000 | AI 初值，可调 |
| `rooms[].enemySpeedPercent` | 敌人速度倍率 | % | 50–300 | AI 初值，可调 |
| `rooms[].exit.x` / `rooms[].exit.y` | 出口坐标 | px | 0–9999 | AI 初值，可调 |
| `rooms[].buffPoints[]` | 地面 buff 点位数 | 个 | 数组 0–8 项 | AI 初值，可调 |
| `rooms[].buffPoints[].buffId` | buff id | — | 匹配 `^buff\.[a-z0-9_]+$` | AI 初值，可调 |
| `rooms[].buffPoints[].x` / `.y` | 点位坐标 | px | 0–9999 | AI 初值，可调 |
| `skills[].id` | 技能 id | — | 匹配 `^skill\.[a-z0-9_]+$` | AI 初值，可调 |
| `skills[].name` | 技能显示名 | — | 字符串 1–30 字 | AI 初值，可调 |
| `skills[].family` | 系别 | — | 枚举 `firepower` / `pierce` / `survival` / `mobility` / `economy` | AI 初值，可调 |
| `skills[].effect` | 效果类型 | — | 枚举 10 种（见 4.4 表） | 契约 |
| `skills[].value` | 每层效果数值 | — | 1–999 | AI 初值，可调 |
| `skills[].maxStacks` | 层数上限 | 层 | 1–99 | AI 初值，可调 |
| `skills[].description` | 技能描述 | — | 字符串 1–120 字 | AI 初值，可调 |
| `buffs[].id` | buff id | — | 匹配 `^buff\.[a-z0-9_]+$` | AI 初值，可调 |
| `buffs[].name` | buff 显示名 | — | 字符串 1–30 字 | AI 初值，可调 |
| `buffs[].effect` | 效果类型 | — | 枚举 `maxHp` / `armor` / `moveSpeedPercent` | 契约 |
| `buffs[].value` | 每层数值 | — | 1–999 | AI 初值，可调 |
| `buffs[].maxStacks` | 层数上限 | 层 | 1–99 | AI 初值，可调 |
| `buffs[].description` | 描述 | — | 字符串 1–120 字 | AI 初值，可调 |
| `merchant.x` / `merchant.y` | 商人坐标 | px | 0–9999 | AI 初值，可调 |
| `merchant.interactRadius` | 商人交互半径 | px | 1–999 | AI 初值，可调 |
| `merchant.stock` | 商人货架（武器 id 列表） | — | 数组 0–10 项，每项匹配 `^weapon\.[a-z0-9_]+$` | AI 初值，可调 |
| `weapons[].id` | 武器 id | — | 匹配 `^weapon\.[a-z0-9_]+$` | AI 初值，可调 |
| `weapons[].name` | 武器显示名 | — | 字符串 1–30 字 | AI 初值，可调 |
| `weapons[].price` | 购买价格 | 金币 | 0–99999 | AI 初值，可调 |
| `weapons[].levels[]` | 等级表 | — | 数组 1–20 项 | AI 初值，可调 |
| `weapons[].levels[].damage` | 单发伤害 | 点 | 1–999 | AI 初值，可调 |
| `weapons[].levels[].cooldownMs` | 开火冷却 | 毫秒 | 50–5000 | AI 初值，可调 |
| `weapons[].levels[].bulletSpeed` | 子弹速度 | 逻辑单位/秒 | 1–9999 | AI 初值，可调 |
| `weapons[].levels[].knockback` | 击退 | px | 0–999 | AI 初值，可调 |
| `weapons[].levels[].pellets` | 每发弹丸数 | 发 | 1–9 | AI 初值，可调 |
| `weapons[].levels[].spreadDeg` | 总散布角 | 度 | 0–180 | AI 初值，可调 |
| `weapons[].upgradeCosts[]` | 升级费用（1→2 级起逐级） | 金币 | 数组 0–19 项，每项 0–99999 | AI 初值，可调 |

### 6.2 `combat.json` 新增 Boss 配置键（`enemies[].boss` 段）

| 键名 | 含义 | 类型 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|---|
| `enemies[].id` | 敌人 id；IT-001 新增 `enemy.boss_c1` / `enemy.boss_c2` | string | — | 匹配 `^enemy\.[a-z0-9_]+$`（原 `^enemy\.[a-c]$` 放宽，见 6.3） | 契约（schema 放宽） |
| `enemies[].boss` | Boss 专属段 | object | — | 仅 Boss 敌人必须存在（`id` 匹配 `^enemy\.boss_c[0-9]+$`）；常规敌人禁止出现 | 契约（新增） |
| `enemies[].boss.phase2HpPercent` | 阶段 2 触发阈值：受击后生命 ≤ 当前最大生命 × 该值 / 100（向下取整）且 > 0 → 进入阶段 2 | integer | % | 10–90 | AI 初值，可调 |
| `enemies[].boss.attackIntervalMs` | 攻击间隔（上次攻击结束 → 下次前摇开始；入场首攻同样等待） | integer | 毫秒 | 100–10000 | AI 初值，可调 |
| `enemies[].boss.phase1Attacks` | 阶段 1 攻击序列（数组顺序循环） | array | — | 1–8 项，每项为攻击对象 | AI 初值，可调 |
| `enemies[].boss.phase2Attacks` | 阶段 2 攻击序列（数组顺序循环） | array | — | 1–8 项，每项为攻击对象 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].type` | 攻击类型 | string | — | 枚举 `fan` / `ring` / `dash` / `summon` | 契约 |
| `enemies[].boss.*Attacks[].telegraphMs` | 前摇时长（可视预警，Boss 停步） | integer | 毫秒 | 100–5000 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].count` | 弹丸数（`fan` / `ring` 必填） | integer | 发 | 1–36 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].spreadDeg` | 扇形总夹角（`fan` 必填） | integer | 度 | 0–180 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].bulletSpeed` | 敌方子弹速度（`fan` / `ring` 必填） | integer | 逻辑单位/秒 | 1–999 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].bulletDamage` | 敌方子弹伤害（`fan` / `ring` 必填） | integer | 点 | 0–999 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].dashSpeed` | 冲锋速度（`dash` 必填） | integer | 逻辑单位/秒 | 1–999 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].dashDurationMs` | 冲锋持续时间（`dash` 必填） | integer | 毫秒 | 100–5000 | AI 初值，可调 |
| `enemies[].boss.*Attacks[].summonEnemyId` | 召唤敌人 id（`summon` 必填） | string | — | 匹配 `^enemy\.[a-c]$`（仅常规敌人） | AI 初值，可调 |
| `enemies[].boss.*Attacks[].summonCount` | 召唤数量（`summon` 必填） | integer | 只 | 1–8 | AI 初值，可调 |

- 攻击对象按 `type` 条件必填（必填参数见 4.10.4 表），未用字段省略；schema 以条件块表达（下一轮实现）。
- `enemies[].boss` 段不参与房间倍率（4.2），仅 `maxHp` / `speed` / `contactDamage` 参与。

### 6.3 schema 放宽点与版本递增（下一轮实施，本轮只写入口径）

| 文件 | 键 | 现值（IT-001 前） | 本版新值 | 说明 |
|---|---|---|---|---|
| `shared/data/combat.json` | `version` | 3 | 4 | 新增 Boss 敌人与 `boss` 段，递增 |
| `shared/data/combat.schema.json` | `enemies[].id` pattern | `^enemy\.[a-c]$` | `^enemy\.[a-z0-9_]+$` | 放宽以容纳 `enemy.boss_c1` / `enemy.boss_c2` |
| `shared/data/combat.schema.json` | `enemies[].boss` | 无 | 新增对象（见 6.2）；条件块：`id` 匹配 `^enemy\.boss_c[0-9]+$` 时必填、否则禁止 | 新增 |
| `shared/data/combat.schema.json` | `enemies[].boss.*Attacks[]` | 无 | 新增攻击对象（按 `type` 条件必填，见 6.2 / 4.10.4） | 新增 |
| `shared/data/roguelike.json` | `version` | 1 | 2 | 新增 Boss 房、Boss 奖励与章末房间序列，递增 |
| `shared/data/roguelike.schema.json` | `enemyRewards.maxItems` | 3 | 8 | 放宽以容纳 2 条 Boss 奖励 |
| `shared/data/roguelike.schema.json` | `enemyRewards[].id` pattern | `^enemy\.[a-c]$` | `^enemy\.[a-z0-9_]+$` | 放宽 |
| `shared/data/roguelike.schema.json` | `rooms[].type` enum | `battle` / `elite` / `shop` | 增加 `boss` | 新增房间类型 |
| `shared/data/roguelike.schema.json` | `rooms[].enemyPool` items pattern（基础） | `^enemy\.[a-c]$` | `^enemy\.[a-z0-9_]+$` | 放宽 |
| `shared/data/roguelike.schema.json` | `rooms[].allOf` 条件块 | 仅 `shop` 与 `battle` / `elite` | 新增 `boss` 条件块：`enemyCount` 必须为 1、`enemyPool` 恰好 1 项且 items 匹配 `^enemy\.boss_c[0-9]+$` | 新增 |

- 除 6.2 / 6.3 列出的新增与放宽点外，`combat.json` 既有 `enemies[]` 3 条、`weapon`、`player`、`map`、`run` 段与 `roguelike.json` 既有键均保持不变。

### 6.4 跨字段约束

- 跨字段约束（schema 无法表达，由启动前引用校验保证，见 EX-12 / EX-16）：
  - 唯一性：`chapters[].id`、`rooms[].id`、`skills[].id`、`buffs[].id`、`weapons[].id`、`enemyRewards[].id` 各自不重复。
  - `weapons[].upgradeCosts` 长度 = `weapons[].levels` 长度 − 1。
  - `run.startingWeaponId` 与 `merchant.stock` 的每一项都必须在 `weapons[].id` 中；`chapters[].roomIds` 每一项在 `rooms[].id` 中；`buffPoints[].buffId` 在 `buffs[].id` 中。
  - IT-001 新增：每个 Chapter 恰有 1 间 `boss` 房且位于 `roomIds` 末位（EX-16）；每个 `boss` 房 `enemyPool[0]` 必须在 `combat.json` 的 `enemies[]` 中且含 `boss` 段（EX-12）；`enemyRewards[].id` 必须覆盖 `combat.json` 的 `enemies[].id` 全集（EX-12）；`summonEnemyId` 必须在 `combat.json` 的 `enemies[]` 中且为常规敌人（EX-12）。
- 初值现状：初值见 `shared/data/roguelike.json` 与 `shared/data/combat.json`（AI 初值，可调）；6.2 / 6.3 所述新增键与放宽点待下一轮配置落盘后生效。

## 7. 素材清单

素材按 `art/ART.md` 3.4.0 像素霓虹规格（原生像素小画布、深底霓虹色板、俯视 90° 8 向）；素材名、路径、画布尺寸、视角、帧数与锚点以 `docs/design/roguelike-assets.md`（0.9.0）为唯一契约：现状 **482 张**已全部落盘（467 张 + IT-003 第 2 轮场景搭建新增 15 张：楼 02–06 5 张 + 车 03–06 4 张 + 车左向 01–06 6 张，场景第 2 轮，2026-12-30；旧 3 个 Props 同名覆盖不增数；`Scenes/scene_street_01.png` 已改为不含楼 / 车的基础街景，独立道具 18 张；脚底阴影调整重出 408 帧）——含 IT-001 45 张（21 张同名同路径重出 + 24 张新增）、IT-002 新增 415 张（8 向动画帧 408 + 章节主题门 4 + 手部武器小图 3，2026-12-29 S4 落盘）、IT-003 S6 返工新增 6 张（商人 idle 3 新帧 `merchant_idle_02/03/04.png` + 街道道具 `prop_street_car_01/02.png`、`prop_street_building_01.png`，2026-12-29 S4 返工落盘）与 IT-003 第 9 轮场景重做新增 1 张 `Scenes/scene_street_01.png`（场景搭建，2026-12-30；门 4 张已重做为 32 × 64 俯视 T1 双开滑门），均配 `.png.import`，`png_files= 482`、`missing_import= 0`（实测 `canvas_checked= 482`、`canvas_bad= 0`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`，证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；旧固定名 7 张保留为兼容别名；4 张装饰图块已按俯视口径同名重出落盘（程序化 PIL `art/scripts/draw_tiles_decor.py`）；`ui_shop_row.png` 同名重出已落盘（3.2.0）；street 旧 5 张 `tile_street_*` 3.3.0 废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；第 2 轮场景搭建：每房间楼 / 车按 `RoomId` 确定性伪随机布局为纯表现（不改碰撞 / 规则 / RG），缺贴图安全跳过。

| 资产类别 | 数量 | 画布（px） | 视角 | 命名 | 状态 / 优先级 |
|---|---|---|---|---|---|
| 技能图标（`skill_<effect>`） | 10 张 | 32 × 32 | 正面图标 | `skill_<effect>.png` | 已落盘（像素霓虹） |
| buff 图标（`buff_<effect>`） | 3 张 | 32 × 32 | 正面图标 | `buff_<effect>.png` | 已落盘（像素霓虹） |
| 商人（`merchant_idle_<NN>`） | 4 张（idle 4 帧） | 64 × 64 | 俯视（默认朝 S；不参与 8 向） | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | 4 帧 idle 动画（4 帧 × 300 ms，脚底枢轴 `(32, 52)`）；4 张已落盘（S4 返工，2026-12-29） |
| 主角旧固定名兼容别名 `player_idle_01` | 1 张 | 64 × 64 | 俯视（默认朝 S） | `player_idle_01.png` | 已落盘（兼容别名，非渲染主路径） |
| 主角动画帧（8 向 idle / walk） | 48 张 | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_<state>_<dir>_<NN>.png`（`<state>` = idle / walk） | 48 张已落盘（像素霓虹；idle 16 + walk 32） |
| 武器大图（`weapon_<id>`） | 3 张 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | 已落盘（像素霓虹） |
| 手部武器小图（`weapon_<id>_hand`） | 3 张 | 16 × 16 | 侧面（枪口朝右，旋转原点 = 握把块中心：pistol/smg `(5, 10)`、shotgun `(5, 9.5)`） | `weapon_<id>_hand.png` | 3 张已落盘（像素霓虹） |
| 常规敌人旧固定名兼容别名（`enemy_<x>_hit_01`） | 3 张 | 64 × 64 | 俯视（默认朝 S） | `enemy_a_hit_01.png` / `enemy_b_hit_01.png` / `enemy_c_hit_01.png` | 已落盘（兼容别名，非渲染主路径） |
| 常规敌人动画帧（8 向 idle / walk / hit） | 216 张（3 种 × 72） | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_<state>_<dir>_<NN>.png` | 216 张已落盘（像素霓虹；每种 idle 16 + walk 32 + hit 24） |
| Boss 敌人旧固定名兼容别名（`enemy_boss_c<n>_hit_01`） | 2 张 | 128 × 128 | 俯视（默认朝 S） | `enemy_boss_c1_hit_01.png`（`enemy.boss_c1`）、`enemy_boss_c2_hit_01.png`（`enemy.boss_c2`） | 已落盘（像素霓虹，128 × 128；兼容别名） |
| Boss 敌人动画帧（8 向 idle / walk / hit） | 144 张（2 只 × 72） | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png` | 144 张已落盘（像素霓虹；每只 idle 16 + walk 32 + hit 24） |
| 章节主题门（`door_<theme>_<state>`） | 4 张 | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘；`x = exit.x + 28`、`y = exit.y - 32`） | `door_<theme>_closed.png` / `door_<theme>_open.png` | 4 张已落盘（32 × 64 俯视 T1 双开滑门，场景搭建，2026-12-30；`door_top_ok= 4`） |
| 场景图块（`tile_<theme>_<kind>_<NN>`） | 10 张 | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png`（`<theme>` = `street` / `subway` 各 5 张） | 已落盘（像素霓虹）；subway 5 张现行；street 5 张 3.3.0 废止（历史保留，不再渲染） |
| 场景整图（`scene_<theme>_<NN>`） | 1 张 | 960 × 540 | 俯视（正上方 90°） | `scene_<theme>_<NN>.png`（`scene_street_01.png`） | 1 张已落盘（`scene_street_01.png` 基础街景（不含楼 / 车，门位留墙带），场景第 2 轮，2026-12-30；`scene_ok= 1`） |
| 街道道具（楼 / 车） | 18 张（楼 6 + 车 12） | 楼 72 × 72 / 72 × 104 / 104 × 72 / 72 × 72 / 72 × 72 / 104 × 104；车 72 × 40（本体 + 右 / 下 8 px 阴影扩展） | 俯视 90°（正上方 90°） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | 18 张已落盘（3.4.0 第 2 轮场景搭建，场景第 2 轮，2026-12-30；`props_ok= 18`；旧 3 张同名覆盖为新版 + 新增 15 张；按 `RoomId` 随机布局） |
| 界面素材（`ui_<page>_<element>`） | 12 张 | 16 × 16 至 160 × 128（边长为 8 的整数倍） | 正面 | `ui_<page>_<element>.png`（含 Boss 血条 `ui_hud_boss_bar_frame` / `ui_hud_boss_bar_fill`） | 已落盘（像素霓虹）；已接入（IT-003，见 `docs/design/roguelike-assets.md` §9.3）；`ui_shop_row` 新样式已落盘（3.2.0，S4 返工） |
| 合计 | 482 张 | — | — | — | 482 张已落盘（467 + 场景第 2 轮新增 15 张：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；含 street 旧 5 张 tile 废止历史文件仍计入总数；IT-001 45 张 + IT-002 新增 415 张） |

- 路径与 `.import` 配对、命名细则、Boss 阶段表现（表现层着色 / 闪白表达，不新增阶段专用帧）见 `docs/design/roguelike-assets.md` §2、§7.2、§10；出图规范见 `art/ART.md` §6（IT-002 起角色 / 敌人 / Boss 帧、章节主题门、手部武器小图走程序化 PIL，IT-003 第 9 轮场景重做起 street 基础街景 `art/scripts/draw_scene_street.py`、独立道具 `art/scripts/draw_scene_props.py` 与门 `art/scripts/draw_doors.py` 走程序化 PIL，见 `art/ART.md` 3.4.0 §6.2）；street 基础街景 `scene_street_01.png`、18 个独立楼 / 车道具与门重做口径见 `docs/design/roguelike-assets.md` §8.3 / §8.4 / §8.5。
- 素材重出与新增 24 张已落盘（2026-12-29，45 张均配 `.png.import`，实测见 `docs/evidence/art/it-001-acceptance.md`）；IT-002 新增 415 张与 4 张 decor 重出已于 2026-12-29 S4 落盘（合计 460 张，`missing_import= 0`，实测见 `docs/design/roguelike-assets.md` §12 与 `.cache/evidence/IT-002/acceptance-assets.txt`）；`pixel-art-xl` 许可证待确认见第 9 章 Q-14。

## 8. 验收与不做

### 8.1 验收方式

| 判据 | 执行 | 观察值 |
|---|---|---|
| §2.4 ① schema 校验 | 在仓库根执行 §2.4 命令 ①（对象换为 `shared/data/roguelike.json` 与 `shared/data/roguelike.schema.json`） | 输出 `schema OK` |
| §2.4 ② 字段完备性 | 在仓库根执行 §2.4 命令 ②（对象换为 `docs/design/roguelike-core.md`，字段：状态 / 负责人 / 范围 / 关联配置 / 版本 / 需求摘要 / 玩法规则 / 数值与配置 / 素材清单 / 验收与不做 / 待确认） | `missing_fields= 0` |
| §2.4 ③ 禁止项 | 在仓库根执行 §2.4 命令 ③ | `forbidden_hits= 0` |
| AC-R1（正常） | 执行 AC-R1 命令 | `doc_exists= 1`、`draft_ok= 1`、`missing_topics= 0` |
| AC-R2（契约） | 执行 AC-R2 命令 | `cfg_exists= 1`、`schema_exists= 1`、`schema_errors= 0` |
| AC-R3（契约） | 执行 AC-R3 命令 | `missing_fields= 0` |
| AC-R4（契约） | 执行 AC-R4 命令 | `forbidden_hits= 0` |
| AC-A2 / AC-A4（契约·素材清单 0.9.0） | 在仓库根执行 `docs/design/roguelike-assets.md` §12.1 的 AC-A2、AC-A4 命令 | `total_482= 1`、`enemy_listed= 1`、`boss_listed= 1` |
| AC-A8（契约·Boss 画布 128 × 128，素材已落盘） | 在仓库根执行 `docs/design/roguelike-assets.md` §12.1 的 AC-A8 命令 | `boss_128= 2` |
| AC-B1（正常·Boss 设计口径，本轮可复跑） | 在仓库根执行 §8.3 的 AC-B1 命令 | `boss_room= 1`、`boss_ids= 1`、`boss_phase= 1`、`boss_reward_relax= 1`、`old_slogan_hits= 0` |
| AC-B2（正常·Boss 房进入 / 击杀 / 通关，下一轮实现后） | 在仓库根执行 `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Boss"`（或实机进入 `room.c1_boss`） | 进入 `room.c1_boss` 第 1 个 tick 刷出 1 只 `enemy.boss_c1`（出生点 480, 135、HP 900）；击杀后房间清空、门开启；走出口进入 `chapter.2` 第 1 间；击杀 `enemy.boss_c2` 后走出口判通关（`RunOutcome= Won`） |
| AC-B3（失败·Boss 房，下一轮实现后） | 同上测试命令（或实机），令玩家生命降到 ≤ 0 | 判失败；同一 tick 玩家生命 ≤ 0 且 Boss 死亡仍判失败（死亡优先） |
| AC-B4（边界·阶段切换，下一轮实现后） | 同上测试命令，把 Boss 生命打到 ≤ `boss.phase2HpPercent`% × 最大生命 且 > 0 | 同一 tick 进入阶段 2、攻击序列切到 `phase2Attacks` 下标 0；单次受击使生命 ≤ 0 时直接死亡、不进入阶段 2 |
| AC-B5（边界·重开重置，下一轮实现后） | 同上测试命令，Boss 房内失败 / 通关后重开 | 阶段回到 1、攻击循环下标 0、敌方子弹与召唤物清空，进度回 `chapters[0].roomIds[0]` |
| AC-B6（契约·Boss 表现与边界口径，文档级当前可复跑 + 实机 / 测试下一轮实现后） | 文档级：在仓库根执行 §8.3 的 AC-B6 命令；实现后：`dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Boss"` 或实机进入 Boss 房 | 文档含 `#9d4edd`、`200 ms`、`隐藏世界层`、`按地图边界截断`、`enemy.a`–`enemy.c` 与 `AC-B6`（命令输出 `boss_visual= 1`、`boss_bar= 1`、`dash_clip= 1`、`m0_filter= 1`、`ac_b6= 1`）；实机：阶段 2 Boss 整帧常驻电光紫叠色 + 阶段切换瞬间白闪 200 ms、无阶段专用帧；Boss 只显示 HUD 顶部血条、隐藏世界层 4 px 小血条；`dash` 前摇预警走廊按地图边界截断且每帧以当前 Boss 位置重算；M0 `CombatLoop` 不刷出 `enemy.boss_*` |

- 说明：AC-R1 ~ AC-R4、AC-A2 / A4、AC-B1 为文档级判据，当前即可复跑；AC-A8 已成立（2026-12-29 素材已落盘）；AC-B2 ~ AC-B5 在下一轮 Boss 程序实现后成立；AC-B6 的文档级部分当前即可复跑，实机 / 测试部分在下一轮 Boss 程序实现后成立。

### 8.2 不做

- 不做音效（归音频方案）；界面渲染接入已由 IT-003 落地（12 张界面素材全部接入，接入规格见 `docs/design/roguelike-assets.md` 0.9.0 §9.3，`art/ART.md` 3.4.0）；场景图块布局与章节主题门属 IT-002 表现层实现（`art/ART.md` 3.4.0 §4.3 / §2.6；IT-003 第 9 轮场景重做起 street 改用基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具（每房间按 `RoomId` 随机布局，纯表现），旧 street tile 废止）。
- 不做局外永久成长、解锁、图鉴与存档（每局重置，跨局不保留）。
- 不做服务端联机、登录、上分、排行与多人玩法（服务器不跑战斗）。
- 不做多角色（仅 1 名人类主角）。
- 不做玩家侧爆炸、冰冻、召唤、陷阱系技能（初版玩家技能只做 10 个通用修正型技能；见待确认；Boss 的 `summon` 召唤攻击见 4.10）。
- 不做能量条 / 大招、事件房 / 祭坛、规则改写型技能（见待确认，初版未做）。
- 不做三选一重抽 / 保底（见待确认，初版未做）。
- 不做多武器背包与切换（同一时间只持 1 把武器，购买即替换）。
- Boss 专属行为已纳入本版（章末 Boss 房、两阶段与 4 种攻击类型，见 4.10）；隐藏 Boss 解锁、多 Boss 同场与 3 阶段以上不在本版范围。
- 不做中途主动重开与暂停菜单（仅失败 / 通关后重开，见待确认）。
- 不改动 `combat.json` 既有 `enemies[]` 3 条、`weapon`、`player`、`map`、`run` 段数值与战斗循环规则（Boss 敌人为新增条目，见第 2 章与 6.3；`combat-loop.md` 与 `enemy-hurt.md` 仅同步 Boss 相关引用口径）。

### 8.3 Boss 验收命令（在仓库根执行）

```powershell
# AC-B1 Boss 设计口径：roguelike-core.md 含 boss 房类型、2 个 Boss id、阶段/攻击键、奖励放宽，旧口径命中 0
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('boss_room= %d'%int(('boss' in t) and ('Boss 房' in t))); print('boss_ids= %d'%int(('enemy.boss_c1' in t) and ('enemy.boss_c2' in t))); print('boss_phase= %d'%int(('phase1Attacks' in t) and ('phase2Attacks' in t))); print('boss_reward_relax= %d'%int(('enemyRewards[]' in t) and ('1–8' in t))); bad=['不做'+' Boss','不做'+' Boss 专属行为']; print('old_slogan_hits= %d'%sum(t.count(b) for b in bad))"

# AC-B6 Boss 表现与边界口径（IT-005 用户裁定）：roguelike-core.md 含阶段 2 着色 / 白闪、隐藏世界层小血条、dash 预警截断、M0 过滤与 AC-B6 标注
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('boss_visual= %d'%int(('#9d4edd' in t) and ('200 ms' in t))); print('boss_bar= %d'%int('隐藏世界层' in t)); print('dash_clip= %d'%int('按地图边界截断' in t)); print('m0_filter= %d'%int(('enemy.a' in t) and ('enemy.c' in t) and ('CombatLoop' in t))); print('ac_b6= %d'%int('AC-B6' in t))"
```

### 8.4 设计轮次说明（IT-001）

- 本版为设计轮交付：只改设计文档（本文件及 `combat-loop.md` / `enemy-hurt.md` 的引用口径同步），不改 `shared/data/*.json`、schema 与代码；Boss 程序实现与配置落盘属下一轮任务。

## 9. 待确认

| # | 待确认项 | 备选方案 | 裁定 | 需谁拍板 |
|---|---|---|---|---|
| Q-1 | 俯视角视觉口径（现有 `ART.md` 视角未定） | 俯视 8 向 / 3/4 斜俯视；影响后续素材排期（本期美术先不动） | 已裁定：按推荐值 | 本人 |
| Q-2 | 是否加入爆炸 / 冰冻 / 召唤 / 陷阱系技能（调研 P0 建议） | 本期只做 10 个通用修正型技能；下一版扩展 | 已裁定：按推荐值 | 本人 |
| Q-3 | 是否加入第二资源条（能量条 / 大招） | 初版不做；调研 P1 | 已裁定：按推荐值 | 本人 |
| Q-4 | 是否加入事件房 / 祭坛（扣血或扣金币换技能 / 强化） | 初版不做；调研 P1 | 已裁定：按推荐值 | 本人 |
| Q-5 | 是否加入规则改写型技能（如金币翻倍但商人涨价 50%） | 初版不做；调研 P1 | 已裁定：按推荐值 | 本人 |
| Q-6 | 三选一是否加入「花金币重抽一次」与「保底至少 1 个协同选项」 | 初版不做；调研 P0 重抽 / P2 保底 | 已裁定：按推荐值 | 本人 |
| Q-7 | 商人是否只卖武器；是否加入回血、buff 或道具货架 | 初版只做武器买卖与升级 | 已裁定：按推荐值 | 本人 |
| Q-8 | 买新武器后旧武器处理：直接替换（初版）还是保留多把可切换 | 初版直接替换、旧武器消失不退款 | 已裁定：按推荐值 | 本人 |
| Q-9 | 三选一 / 商人界面打开是否暂停时间 | 初版暂停（时间冻结） | 已裁定：按推荐值 | 本人 |
| Q-10 | 失败后是否允许中途主动重开、是否显示暂停菜单 | 初版只做失败 / 通关后重开 | 已裁定：按推荐值 | 本人 |
| Q-11 | 是否做 Boss 与精英专属行为 | 初版精英房只用房间倍率强化；Boss 战纳入 IT-001（2026-12-29 用户拍板：新增 `boss` 房类型 + 独立 Boss 敌人） | 已裁定：Boss 战纳入本版 0.3.0（IT-001，见 4.10、6.2、6.3）；精英专属行为仍不做 | 本人 |
| Q-12 | 章节数量与每章关卡数、各项数值初值是否合适 | 当前初值：2 章（5 关 + 6 关，含章末 Boss 房），数值见 `shared/data/roguelike.json`、`shared/data/combat.json` | 已裁定：按推荐值 | 本人（试玩后直接改配置） |
| Q-13 | 局外解锁（新武器 / 新技能进池、图鉴）是否后续做 | 初版不做 | 已裁定：按推荐值 | 本人 |
| Q-14 | `pixel-art-xl` 许可证待确认（Boss 与像素霓虹素材出图依赖该 LoRA，许可证字段「待填」；若最终不可商用须更换 LoRA 并重出） | 先用并登记风险，记入交接遗留；详见 `docs/design/roguelike-assets.md` §13 Q-1 | 2026-12-29 用户已裁定：先用并登记风险 | 本人 / 合规 |
| Q-15 | Review R-01（P2）：攻击对象未用字段未禁止（`ring` 带 `spreadDeg` 等被 schema / C# 静默放行，与 6.2「未用字段省略」口径不符） | A：schema 各 `type` 分支加 `not.required` + C# 禁止不适用字段 / B：6.2 明确「允许出现但忽略」并登记 | 待拍板 | 本人 |
| Q-16 | 平台层导出构建未覆盖（`client/export_presets.cfg` 不存在、导出模板条目 0；环境限制，qa-full U-1 未覆盖，不计入分母） | 待导出预设与模板具备后补跑 / 本轮豁免 | 待拍板 | 本人 |

## 10. 评审记录

| 评审人 | 日期 | 结论 |
|---|---|---|
| 本人 | 2026-12-28 | 通过（13 条待确认按推荐值） |
| 本人 | 2026-12-28 | 变更记录：按用户裁定回填写实风素材与 3 张僵尸受击帧口径（§2、§7、§8.2） |
| 本人 | 2026-12-29 | 变更记录（IT-001，0.2.0 → 0.3.0）：新增章末 Boss 战——`boss` 房类型、Boss 敌人 `enemy.boss_c1` / `enemy.boss_c2`（两阶段 / 4 种攻击 / 奖励 / 确定性）、配置键与 schema 放宽点、异常流程 EX-16 ~ EX-22、素材清单与验收同步至 `roguelike-assets.md` 0.4.0（45 张、Boss 128 × 128）、Q-11 改已裁定（Boss 战纳入本版）、登记 Q-14 许可证遗留（§2、§4.4、§4.10、§5、§6、§7、§8、§9） |
| 本人 | 2026-12-29 | 变更记录（状态同步）：§7 素材清单状态列改为已落盘（45 张像素霓虹，均配 `.png.import`）；§8 验收说明同步为 AC-A8 已成立；玩法规则与数值未改 |
| 本人 | 2026-12-29 | IT-001 收口：像素霓虹美术切换（`art/ART.md` 2.0.0、`roguelike-assets.md` 0.4.0，45 张素材 + 管线脚本落盘）与章末 Boss 战设计（本文件 0.3.0）；S5 复审通过 P0/P1=0；S6 qa-scoped 通过 10/10；G1–G12 通过；internal_version v0.1.0-dev.1 |
| 本人 | 2026-12-29 | 变更记录（IT-002，0.3.0 → 0.3.1）：仅同步引用口径——§2 / §7 素材契约指向 `roguelike-assets.md` 0.5.0 与 `art/ART.md` 3.0.0（新增 8 向动画帧 408 + 章节主题门 4 + 手部武器小图 3，合计 460 张待 S4 落盘）；§4.1 RG-4 旁注章节主题门纯表现映射（门绘制在 `rooms[].exit` 中心，进入判定仍按 RG-4 距离 ≤ `run.doorRadius`，规则不变）；§4.10.3 / §8.1 / §8.2 引用同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-29 | 变更记录（IT-003，0.3.1 → 0.3.2）：仅同步引用口径——§2 / §7 素材契约指向 `roguelike-assets.md` 0.6.0 与 `art/ART.md` 3.1.0；§4.1 门表现映射注记改为画布中心对齐 `exit + (4, 0)`（右移 4 px 嵌入右墙，进入判定仍 RG-4 不变）；§7「手部武器小图」视角列改旋转原点（握把块中心 `(5, 10)` / `(5, 9.5)`）、「界面素材」行状态补「已接入」；§8.2「不做界面程序与音效」改为「界面渲染接入已由 IT-003 落地，音效不做」；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-29 | 状态同步（IT-003 S6 返工，版本保持 0.3.2）：仅同步引用口径——§7 素材契约指向 `roguelike-assets.md` 0.7.0 与 `art/ART.md` 3.2.0，总数 460 → 466（+6：商人 idle 3 新帧 + 街道道具 3 张，待落盘），商人改 4 帧 idle（4 帧 × 300 ms），新增街道道具 3 张行，场景图块注 street 5 张重出、界面素材注 `ui_shop_row` 新样式待落盘；§8.1 AC-A2 预期改 `total_466= 1`；§8.2 引用同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-30 | 变更记录（IT-003 第 9 轮场景重做，0.3.2 → 0.3.3）：仅同步引用口径——§4.1 门表现映射改为 32 × 64 俯视 T1 双开滑门、绘制位置 `x = exit.x + 28`、`y = exit.y - 32`（占满右墙带 928–959），RG-4 判定不变；§7 素材清单同步 467 张 / `Scenes/scene_street_01.png` / street 旧 5 张 tile 与 Props 3 张废止（历史保留、不再渲染、仍计入总数）、门 32 × 64 重做待落盘；§2 引用表同步 `roguelike-assets.md` 0.8.0 与 `art/ART.md` 3.3.0；§8.1 AC-A2 预期改 `total_467= 1`；§8.2 引用同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 场景搭建已落盘，版本保持 0.3.3）：§7 素材清单状态列同步为已落盘（467 张：`Scenes/scene_street_01.png` 已落盘、门 4 张 32 × 64 俯视 T1 双开滑门已落盘，`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`scene_ok= 1`、`door_top_ok= 4`，证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）；§2 引用表同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-29 | 状态同步（IT-003 S4 返工已落盘，版本保持 0.3.2）：§7 素材清单状态列同步为已落盘（466 张；商人 4 帧 idle、街道道具 3 张、street 5 张 tile 与 `ui_shop_row` 重出均已落盘，`png_files= 466`、`missing_import= 0`，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；§2 引用表同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-30 | 变更记录（IT-003 第 2 轮场景搭建，0.3.3 → 0.3.4）：仅同步引用口径——§7 素材清单同步 482 张（467 已落盘 + 15 张待落盘）、street 基础街景 `scene_street_01.png`（不含楼 / 车）、18 个独立楼 / 车道具（楼 6 + 车 12，每房间按 `RoomId` 确定性伪随机布局为纯表现，不改碰撞 / 规则 / RG）、street 旧 5 张 tile 仍废止；§2 引用表同步 `roguelike-assets.md` 0.9.0 与 `art/ART.md` 3.4.0；§8.1 AC-A2 预期改 `total_482= 1`；§8.2 引用同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 场景第 2 轮已落盘，版本保持 0.3.4）：§7 素材清单状态列同步为已落盘（482 张：基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具 + 脚底阴影重出 408 帧，`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`，证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；§2 引用表同步；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-30 | 变更记录（IT-005，0.3.4 → 0.3.5）：按用户 2026-12-30 对 4 项设计未定项的裁定写入 Boss 表现与边界口径（新增 §4.10.7：阶段 2 电光紫 `#9d4edd` 常驻叠色 alpha 约 0.25 + 阶段切换瞬间白闪 200 ms、不新增阶段专用帧 / 素材、整帧含脚底阴影染色允许；Boss 隐藏世界层 4 px 小血条、只保留 HUD 顶部 Boss 血条；`dash` 前摇预警走廊按地图边界截断且每帧以当前 Boss 位置重算；M0 `CombatLoop` 过滤 Boss 敌人、只用 `enemy.a`–`enemy.c`）；同步 RG-20 / RG-23 / `dash` 行引用；§8.1 新增 AC-B6、§8.3 新增 AC-B6 命令；规则与数值未改 |
| 本人 | 2026-12-30 | IT-005 收口（0.3.5 → 0.3.6）：内部版本 v0.1.0-dev.5；摘要「章末 Boss 战程序实现：boss 房、两阶段 4 种攻击、敌方子弹与召唤、配置/schema 落盘、桥与表现层接入」；涉及文件（shared/data 4 json+schema、client/Core/**、client/Core.Tests/**、client/CombatBridge.cs、client/main.gd、docs/design 2 篇）；影响面（rules_version 1→2、StateHash 覆盖 Boss 状态与敌弹、M0 CombatLoop 过滤 Boss）；验证结论（Review 通过 P0/P1=0 P2=2 P3=7；QA 通过 qa-scoped 9/9=100%、qa-full 11/11=100%，用户 2026-12-30 确认视觉定稿；G1–G12 通过）；§9 新增 Q-15（R-01 P2）、Q-16（平台层未覆盖） |