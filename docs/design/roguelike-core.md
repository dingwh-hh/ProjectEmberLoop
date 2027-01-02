# roguelike-core（肉鸽核心玩法）

状态：已评审
负责人：本人
范围：俯视角 2D 肉鸽射击玩法的核心循环、房间制关卡与 Chapter 结构、章末 Boss 战（Boss 房与 Boss 敌人）、经验 / 升级 / 三选一技能、技能池、地面 buff 点、金币与商人（买武器 / 升级武器）、武器、失败与重开；数值均为 AI 初值，可调；不含美术资源、界面与服务端联机
关联配置：shared/data/roguelike.json、shared/data/combat.json
关联 proto：无
版本：0.5.0
最后更新：2027-01-02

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
| `docs/design/combat-loop.md` | 固定步长 tick（20 ms）、玩家移动（方向键 / WASD）、自动瞄准开火、子弹飞行、敌人接触伤害与冷却、结束判定、日志 | 房间内战斗沿用其规则（含 IT-006 障碍碰撞，见 4.11）；本玩法把整局结束判定替换为房间清怪 / 通关 / 失败判定（见 4.2、4.9）；不使用 `combat.json` 的 `run.durationMs`、`run.killTarget`、`run.spawnIntervalMs`（分别由房间清空、`enemyCount`、`rooms[].spawnIntervalMs` 取代）；Boss 的 tick 推进与接触伤害冷却沿用其口径 |
| `docs/design/enemy-hurt.md` | 命中扣血、闪白、击退、死亡 | 原样复用，不改规则；Boss 同样适用（不设无敌帧、击退不衰减、致死即死） |
| `shared/data/combat.json` | `enemies[]` 基础生命 / 速度 / 接触伤害 / 冷却（含 Boss 敌人 `enemy.boss_c1` / `enemy.boss_c2` 及其 `boss` 段）；`map.width`、`map.height`；`player.maxHp`、`player.moveSpeed`、`player.contactRadius` | 原声明「只读取，不改动」自 IT-001 起改写：允许在 `enemies[]` 新增 2 条 Boss 敌人与 `boss` 段并递增 `version`（3 → 4，见第 6 章）；其余键不改动，本玩法只读取；房间倍率叠加在基础数值上（见 4.2） |
| `shared/data/roguelike.json` + `shared/data/roguelike.schema.json` | chapter / room / skill / buff / merchant / weapon / enemyRewards / run 配置 | 本玩法配置；IT-001 新增 2 间 Boss 房与 2 条 Boss 奖励并递增 `version`（1 → 2，见第 6 章）；IT-018 三把武器新增 `hold`（`one` / `two`）并递增 `version`（2 → 3，见 6.1 / 6.3）；所有可调参数见第 6 章 |
| `docs/design/roguelike-assets.md` | 素材唯一命名 / 路径 / 画布 / 视角契约（3.0.0，共 296 张：IT-018 全游戏 4 向 + 主角单手 / 双手两套帧；动画合计 228、含商人 232、总 png 296）；美术风格见 `art/ART.md`（5.0.0 像素霓虹规格） | Boss 素材（4 向动画帧 `enemy_boss_c<n>_<state>_<dir>_<NN>`，128 × 128）见其 §7.2；素材清单见第 7 章 |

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
- 刷怪规则（IT-006 起定时刷 + 预设出生点，见 4.11.3）：进入房间时场上 0 只敌人；每 `rooms[].spawnIntervalMs` 在房间预设出生点依次刷出 1 只（第 n 只取第 n 个预设点），种类按 `enemyPool` 数组顺序轮换；累计刷出 `enemyCount` 只后不再刷；全部被击杀即房间清空。刷怪不消耗随机数，不再使用地图边缘随机点。`boss` 房不走本段轮换刷怪规则，按 4.10 刷出 Boss。
- 地图尺寸与玩家活动范围沿用 `combat.json` 的 `map.width` × `map.height`；可行走区域为四边 32 px 墙带围成的内区（见 4.11.1）。每间房独立开始战斗：进入新房间时玩家位于房间中心（`map.width` / 2、`map.height` / 2 = 480, 270，入场点由布局避让区保证合法），场上无残留敌人与子弹（含敌方子弹与召唤物）；障碍与预设出生点按 `RoomId` 重新生成（或按 `RoomId` 缓存），不残留上一房间数据。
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

- 武器定义在 `weapons[]`：`id`、`name`、`price`、`hold`（单手 / 双手帧套选择键，枚举 `one` / `two`；`weapon.pistol` = `one`、`weapon.smg` / `weapon.shotgun` = `two`；IT-018 新增，仅表现层用于选择主角帧套，不参与结算 / 随机 / 数值 / 规则）、`levels[]`（等级表，1–20 级）、`upgradeCosts[]`（升级费用表，长度 = `levels` 长度 − 1）。
- `hold` 字段链路（IT-018）：`RoguelikeConfigModels.RoguelikeWeaponConfig.Hold` 读取；`CombatBridge.WeaponHold(weaponId)` 暴露给 `client/main.gd`；`RoguelikeConfig.ValidateWeapons()` 校验 `hold` ∈ {`one`, `two`}；`RoguelikeConfigTests` 断言 `Version == 3` 与三把武器 `hold` 值；`rules_version` 保持 4（纯表现选择键）。S4 已落盘（2027-01-02）：模型 / 校验 / bridge / schema / `roguelike.json`（`weapon.pistol`=one、`weapon.smg`=two、`weapon.shotgun`=two；顶层 `version`=3）均已落盘，`dotnet test client\Core.Tests\Core.Tests.csproj` 107 通过 / 0 失败（含 `Version == 3`、三把武器 `hold` 断言与缺失 / 非法 `hold` 负例），`jsonschema.Draft202012Validator` 校验 `schema_ok= 1`；证据 `docs/evidence/art/IT-018-b1.md`、`.cache/evidence/IT-018/s4-data-core.md`。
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
- RG-17（Boss 入场）：进入 `boss` 房第 1 个 tick，在 Boss 出生点刷出 `enemyPool[0]` 对应的 1 只 Boss；Boss 出生点 = `(floor(map.width / 2), floor(map.height / 4))`（初值 `480, 135`），不占用 `spawnIntervalMs`，不在房间边缘随机刷出，不走 `enemyPool` 轮换；入场点由 4.11.1 的 Boss 入场点避让区保证合法（半径 48 px 圆不碰任何障碍）。Boss 初始生命、接触伤害、速度按 4.2 房间倍率公式计算；初始阶段 1、攻击循环下标 0、各计时器 0，场上无敌方子弹与召唤物。
- 事件（下一轮实现）：Boss 入场、Boss 阶段切换、Boss 击杀。

#### 4.10.2 清房与通关

- RG-18（清房）：Boss 死亡即房间清空，门开启；Boss 死亡时，场上由该 Boss 召唤的召唤物与敌方子弹立即消失，不结算经验与金币；召唤物在被击杀时按 4.3 正常结算（走 `enemyRewards`）。
- RG-19（出口）：Boss 房出口规则同 RG-4：门开启后玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius` → 进入下一间；章末 Boss 房为本章最后一间，走出口 → 下一 Chapter 第 1 间（`chapters[].roomIds[0]`）；最后一章 Boss 房走出口 → 通关（RG-15）。

#### 4.10.3 阶段

- RG-20（两阶段）：Boss 有阶段 1 / 阶段 2。进入时为阶段 1；一次受击结算后，若 Boss 生命 > 0 且 ≤ 当前最大生命（房间倍率后）× `boss.phase2HpPercent` / 100（向下取整），同一 tick 立即进入阶段 2。
  - 无无敌帧、不暂停受击判定：阶段切换沿用 `enemy-hurt.md`（存活期间每一发命中都按 2.1 结算）；阶段只切换一次，阶段 2 不回退；表现层以着色 / 闪白表达（阶段 2 常驻电光紫 `#9d4edd` 叠色 alpha 约 0.25 + 阶段切换瞬间白闪 200 ms，见 4.10.7），不新增阶段专用帧（见 `roguelike-assets.md` §7.2；IT-002 起 Boss 受击帧按 `hit` 3 帧出图；IT-018 起为 4 向 `hit` 3 帧，见 `art/ART.md` §2.4）。
  - 单次受击后生命 ≤ 0 → 直接死亡，不进入阶段 2（EX-18）。
- RG-21（阶段差异）：阶段 1 按 `boss.phase1Attacks` 数组顺序循环攻击；阶段 2 按 `boss.phase2Attacks` 数组顺序循环攻击（同名字段取各自条目值，弹幕密度与速度由配置表达）。

#### 4.10.4 移动与攻击循环

- RG-22（移动）：非前摇 / 非冲刺期间（`Interval` 态），Boss 按常规敌人规则沿 §4.11.5 网格寻路追踪玩家，速度 = `enemies[].speed` × `rooms[].enemySpeedPercent` / 100（向下取整，最低 1）；前摇期间 Boss 停步（不移动）；冲刺期间按 `dashSpeed` 沿锁定方向移动（见攻击类型 `dash`）。
- RG-23（攻击循环）：Boss 入场后先等待 `boss.attackIntervalMs`，再开始攻击序列第 1 个攻击的前摇；此后每个攻击依次经历「前摇 `telegraphMs` → 释放 → 间隔 `boss.attackIntervalMs`」并循环。攻击顺序 = 当前阶段攻击序列的数组顺序（固定、非随机）。前摇为可视预警（按攻击类型显示预警区域，不含文字；预警几何每帧以当前 Boss 位置重算，见 4.10.7）；前摇期间 Boss 可受击、可被击退。
- RG-24（阶段切换与攻击循环）：阶段切换时正在前摇或释放中的攻击不打断，按当前攻击完成；完成后攻击循环下标重置为 0，改按阶段 2 的 `phase2Attacks` 从下标 0 继续（EX-17）。
- 攻击类型（`phase1Attacks[]` / `phase2Attacks[]` 条目 `type` 枚举，4 种）：

| type | 名称 | 前摇方向锁定 | 释放效果 | 必填参数 |
|---|---|---|---|---|
| `fan` | 扇形弹幕 | 前摇开始瞬间锁定方向 = Boss → 玩家当前位置 | 从 Boss 位置朝锁定方向以中轴发射 `count` 发敌方子弹，相邻夹角 = `spreadDeg` / (count − 1)（`count` = 1 时单发；`spreadDeg` = 0 时同轴） | `telegraphMs`、`count`、`spreadDeg`、`bulletSpeed`、`bulletDamage` |
| `ring` | 环形弹幕 | 不锁定方向 | 以 Boss 位置为圆心向 360° 均匀发射 `count` 发敌方子弹，相邻夹角 = 360 / `count`，首发射向 +x（正右）并顺时针均分；不随玩家变化、不旋转 | `telegraphMs`、`count`、`bulletSpeed`、`bulletDamage` |
| `dash` | 冲锋 | 前摇开始瞬间锁定方向 = Boss → 玩家当前位置 | Boss 沿锁定方向以 `dashSpeed` 直线移动 `dashDurationMs` 后停止（不跟踪玩家转向）；撞到障碍（墙带 / 楼 / 车 / 红绿灯本体）立即停在障碍前并结束本次冲刺（EX-23）；碰到地图边界立即停在边界（EX-21）；前摇预警走廊按地图边界与障碍截断且每帧以当前 Boss 位置重算（见 4.10.7）；冲锋接触玩家按接触伤害规则结算（`player.contactRadius`、`contactCooldownMs`），无额外伤害 | `telegraphMs`、`dashSpeed`、`dashDurationMs` |
| `summon` | 召唤 | 不锁定方向 | 前摇结束在 Boss 当前位置左右两侧刷出 `summonCount` 只 `summonEnemyId` 召唤物：候选点从第 1 只左 48 px、第 2 只右 48 px、第 3 只左 96 px 起（左右交替、间隔 48 px），按 4.11.3 合法点规则避障（IT-006：不落墙带 / 楼 / 车 / 红绿灯，不夹到地图边界；EX-22）；召唤物为常规敌人（HP / 速度 / 接触伤害按 4.2 房间倍率缩放，AI 与普通敌人一致：网格寻路追踪（§4.11.5）+ 接触伤害 + 沿障碍碰撞推出） | `telegraphMs`、`summonEnemyId`、`summonCount` |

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
| 3 | `dash` 前摇预警走廊 | 按地图边界截断并按障碍截断（IT-006）：长度 = min(`dashSpeed` × `dashDurationMs`, 沿锁定方向到地图边界的距离, 沿锁定方向到首个障碍本体矩形的距离)；预警几何每帧以当前 Boss 位置重算（前摇期间 Boss 可被击退，不缓存起点）；表现层召唤标记 / 冲刺走廊读取核心同一份落点与障碍数据（同源） |
| 4 | M0 战斗循环边界 | M0 的 `CombatLoop` 过滤 Boss 敌人，只用 `enemy.a`–`enemy.c`（与 `combat-loop.md` §3 一致）；Boss 敌人与 `boss` 段只由本文件 4.10 消费 |

### 4.11 障碍碰撞、可行走区域与预设出生点（IT-006）

IT-006 给肉鸽房间加入确定性障碍碰撞层：楼 / 车 / 红绿灯 / 墙成为不可穿越阻挡物（玩家与敌人沿障碍滑动），障碍布局由核心逻辑生成并与画面同源；敌人按 `spawnIntervalMs` 从房间预设出生点依次刷出；仅做移动碰撞，子弹不参与。用户 8 项拍板（S0 4 项 + S2 4 项）全部落入本节，其余章节引用本节。

#### 4.11.1 障碍数据与布局生成（核心生成、画面与碰撞同源）

- 唯一来源：障碍集合由核心逻辑按当前房间 `RoomId` 确定性生成（沿用现状 `main.gd` 的 `_stable_hash` 与楼 / 车摆放算法并整体收进核心，避让区与回退口径按本小节，见 `roguelike-assets.md` §8.4 / §8.5 与 `art/ART.md` §4.3）；表现层只读取核心生成的同一份障碍数据绘制（不得重算布局），画面与碰撞同源。
- 主题判定：按当前章节（`chapter.1` → `street`、`chapter.2` → `subway`），与现状一致。
- 墙带（street 与 subway 全部房间、全部房型统一，四边 32 px，门位不开洞）：

| 边 | 矩形 (x, y, w, h) | 说明 |
|---|---|---|
| 上 | (0, 0, 960, 32) | y ∈ [0, 32) |
| 下 | (0, 512, 960, 28) | y ∈ [512, 540)（可见 28 px；口径写死 `y ≥ 512`，不取 `540 − 32 = 508`） |
| 左 | (0, 0, 32, 540) | x ∈ [0, 32) |
| 右 | (928, 0, 32, 540) | x ∈ [928, 960) |

- 可行走内区 = `[32, 928] × [32, 512]`；实体中心可达范围按碰撞半径 r 内缩为 `[32 + r, 928 − r] × [32 + r, 512 − r]`（玩家 r = 24 → `[56, 904] × [56, 488]`，出口 `(900, 270)` 在可达范围内）。四边墙带不随 `DoorOpen` 变化（门开也不开洞），玩家到门内侧（距 `exit` ≤ `run.doorRadius`）即可进入下一间（RG-4 不变）。
- 楼 / 车 / 红绿灯（仅 `street` 主题生成；`subway` 主题全部房间只生成 4 条墙带，不生成楼 / 车 / 红绿灯）：
  - 每间 street 房 6 座楼（6 型各 1）+ 6 辆车（6 车型各 1，左 / 右朝向按 hash），摆放 / 分配 / 朝向规则沿用现状 `main.gd` 算法并与 `roguelike-assets.md` §8.4 / §8.5、`art/ART.md` §4.3 的边界 / 间距 / 避让口径一致；楼在 16 次随机摆放全部命中避让区时走确定性回退：按固定顺序从左到右紧排，命中避让区的楼道具右移越过该避让区（移到避让区右边）后重试，仅当右移后越过 `x = 876` 放不下才跳过（旧算法为命中即跳过），因此每间 street 房恒为 6 楼 + 6 车；
  - 避让区（`blocked`，与现状同口径并新增两项）：商人 `Rect2(merchant.x − 48, merchant.y − 48, 96, 96)`（所有 street 房均加）、每个 buff 点 `Rect2(bp.x − 16, bp.y − 16, 32, 32)`（保持 32 × 32，显示 64 × 64 仅为表现，不改避让口径）、玩家入场点避让区 `Rect2(440, 230, 80, 80)`（中心 `(480, 270)`，半边长 40 = 玩家碰撞半径 24 + 16 px 余量）、Boss 入场点避让区 `Rect2(416, 71, 128, 128)`（中心 `(480, 135)`，半边长 64 = Boss 碰撞半径 48 + 16 px 余量）；车另加斑马线避让带 `Rect2(788, 0, 64, 540)`（现状不变）；
  - 两处入场点避让区与商人 / buff 避让区同为全部 street 房 `blocked` 的组成部分，随机摆放的 16 次尝试与上述回退都会受其影响（并非只改变与避让区直接重叠的那一件）；与旧布局算法（无入场点避让区）相比，受影响的房间：楼 `room.c1_r1`、`room.c1_r2`、`room.c1_shop`、`room.c1_boss`，车 `room.c1_r1`、`room.c1_r2`、`room.c1_elite`、`room.c1_boss`（`room.c1_elite` 的楼与 `room.c1_shop` 的车不变；subway 房仅墙带不受影响）；
  - 碰撞矩形取**本体尺寸**（不含画布右 / 下各 8 px 阴影，写死；画布 / 绘制仍用含阴影尺寸，锚点左上角不变）：

| 道具 | 画布 (w × h) | 碰撞矩形（本体 w × h） |
|---|---|---|
| 楼 01 / 04 / 05 | 72 × 72 | 64 × 64 |
| 楼 02 | 72 × 104 | 64 × 96 |
| 楼 03 | 104 × 72 | 96 × 64 |
| 楼 06 | 104 × 104 | 96 × 96 |
| 车 01–06（右 / 左向同） | 72 × 40 | 64 × 32 |
| 红绿灯（北侧绿灯 / 南侧红灯） | 烘焙在场景整图 `scene_street_01.png`（无独立画布 / 贴图） | 北侧绿灯 14 × 45（(851, 171)）；南侧红灯 14 × 44（(773, 441)） |

- 红绿灯（IT-006 S6 返工，2026-12-31 新增；仅 `street` 主题，所有 street 房固定坐标，subway 无）：取**可见灯体本体**（灯箱 + 立柱 + 底座的整体外接矩形，写死；不含右下硬阴影 `#10151d`——阴影像素到 x 867 / 789、y 218 / 487 不入碰撞；不含点亮灯珠的像素光晕）：
  - 北侧绿灯（灯头朝南，点亮 green）：碰撞矩形 `(851, 171, 14, 45)`（x 851..864、y 171..215）；
  - 南侧红灯（灯头朝北，点亮 red）：碰撞矩形 `(773, 441, 14, 44)`（x 773..786、y 441..484）；
  - 坐标与 `art/scripts/draw_scene_street.py` 的 `draw_traffic_light` 几何及 `scene_street_01.png` 像素一致（可见灯体像素外接框复算无越界像素）。
- 障碍集合固定顺序（用于哈希与遍历）：4 条墙带（上 → 下 → 左 → 右）→ 6 楼（布局顺序）→ 6 车（布局顺序）→ 2 红绿灯（固定顺序：北侧绿灯 → 南侧红灯）；street 房共 18 项、subway 房共 4 项。障碍 `kind` 枚举 `Wall` / `Building` / `Car` / `TrafficLight`；红绿灯 `TypeIndex` 0 = 北侧绿灯、1 = 南侧红灯，`Facing` 0 = 灯头朝南、1 = 灯头朝北（北侧绿灯 TypeIndex 0 / Facing 0，南侧红灯 TypeIndex 1 / Facing 1）。布局与避障判断使用严格重叠（贴边不算重叠），几何全整数坐标；布局生成不消耗随机数（不得使用注入 seed 的随机源）。
- 红绿灯与楼 / 车 / 避让区的关系（写死）：红绿灯不加入布局避让区 `blocked`、不参与楼 / 车摆放算法——楼 / 车画布与红绿灯矩形结构性不重叠（楼画布底边 ≤ 64 + 104 = 168 < 171 北侧绿灯顶；车画布右缘 ≤ 648 + 72 = 720 < 773 南侧红灯左、底边 ≤ 368 + 40 = 408 < 441 南侧红灯顶）；5 间 street 房复算画布重叠 0 处，6 楼 + 6 车布局与 0.3.7 完全一致（`LayoutHash8` 因新增 2 项变化）；本轮无冲突，不设额外冲突处置（后续若改楼 / 车尺寸或红绿灯坐标须重新复算并更新本口径）。
- 表现层同源（写死）：红绿灯已烘焙在 `scene_street_01.png` 里，表现层不重复绘制（与墙带同口径）；桥 `CombatBridge.ObstacleKind` 对 `TrafficLight` 返回 `"traffic_light"`（不得落入 `"car"` 默认分支），`main.gd` 仅对 `"building"` / `"car"` 查贴图绘制、`"traffic_light"` 直接跳过（不得在红绿灯上叠画车贴图）。

#### 4.11.2 碰撞规则（仅移动碰撞）

- 半径（Core 常量，AI 初值可调；不新增配置键，见 6.5）：

| 实体 | 碰撞半径 (px) | 来源 |
|---|---|---|
| 玩家 | `player.contactRadius` = 24 | `combat.json` 既有键（不新增） |
| 常规敌人（`enemy.a` – `enemy.c`）与 Boss 召唤物 | 24 | Core 常量（与 64 × 64 画布本体口径一致） |
| Boss（`enemy.boss_c1` / `enemy.boss_c2`） | 48 | Core 常量（128 × 128 画布 2 倍） |

- 移动碰撞（玩家 / 敌人 / Boss / 召唤物统一）：
  - 每个 tick 位移按「先 X 后 Y」逐轴结算：`X += dx` 后对所有障碍（圆 vs 本体矩形）做推出；再 `Y += dy` 同法；被挡轴停下、另一轴照常推进 = 沿障碍滑动；固定顺序（障碍集合顺序）保证确定性；
  - 接入点：`MovePlayer`、`MoveEnemies`、`UpdateDash`（Boss 冲刺）、击退位移写回后（`enemy-hurt` 的 16 px 击退同样走推出，不得停在障碍内）、出生 / 召唤落点（由合法点规则保证）；
  - 防穿通（IT-007 复算，按 `combat.json` 与 `roguelike.json` 各房 `enemySpeedPercent` 实际最大速度）：单 tick 最大位移 = 击退 16 px / 玩家 3.0 px（满 `moveSpeedPercent` 加成 +80% 时 ≤ 5.4 px）/ Boss 冲刺 7.6 px / 常规敌人与召唤物 ≤ 1.44 px（`enemy.a` 60 × 120% = 72 px/s）/ Boss 非冲刺 ≤ 0.7 px（`boss_c1` 35 × 100%）；贴切对齐路径单 tick 上界 = 2 × 单步（常规敌人 ≤ 2.88 px、Boss 非冲刺 ≤ 1.4 px，见 §4.11.5）；逐轴推出（圆 vs 矩形）穿透单个障碍的条件为单步位移 ≥ 障碍在该轴上的厚度 + 2 × 碰撞半径——最薄障碍为红绿灯（宽 14 px）：玩家 / 常规敌人 / 召唤物 14 + 2 × 24 = 62 px、Boss 14 + 2 × 48 = 110 px（底墙带 28 px 仍更大）→ 单 tick 最大位移远小于穿透阈值，单步推出即可，无需子步；连续 tick 不穿通；
  - 敌人（含 Boss 非冲刺移动、召唤物）的移动方向由 §4.11.5 网格寻路给出，逐轴推出与接入点不变；不可达时按 §4.11.5 退化回直线追踪 + 沿障碍滑动。
- 子弹不参与碰撞：玩家子弹与敌方子弹的飞行、命中、出界规则不变（RG-25 / RG-26 与 `combat-loop.md` 不变），不被楼 / 车 / 红绿灯 / 墙阻挡。
- Boss 冲刺（`dash`）：冲刺中每个 tick 位移后走同一推出；撞到障碍即停在障碍本体边界外（圆与矩形相切）并立即结束本次冲刺，进入攻击间隔计时（与 EX-21 地图边界停步同口径）；前摇预警走廊按同一障碍 / 边界距离截断（见 4.10.7 第 3 项）。
- 击退：`enemy-hurt` 的击退位移写回后再走推出（不得停在障碍内）；击退后 `hitFlash` / 伤害等其余规则不变。

#### 4.11.3 预设出生点（核心按房间生成）

- 适用范围：全部房间按 `RoomId` 生成同一套候选点（`battle` / `elite` 定时刷怪消费；`boss` / `shop` 不消费）。
- 候选网格：在内区按 64 px 步长取整数网格点 `x ∈ {64, 128, …, 896}`、`y ∈ {64, 128, …, 448}`（14 × 7 = 98 个）；合法性 = 以候选点为圆心、半径 32 px（= 常规敌人碰撞半径 24 + 出生余量 8）的圆不与任何障碍（墙带 / 楼 / 车 / 红绿灯本体）相交。
- 排序与数量：合法候选点按 `hash(RoomId + ":spawn", i)` 升序（i 为网格序号，二级键 i）排列为本房间预设出生点列表 `spawnPoints[]`；约束：每间房合法点 ≥ 8 个（全 11 间房单测断言；不足 8 视为算法缺陷，见 EX-25）。
- 红绿灯纳入后出生点影响（IT-006 S6 返工复算，2026-12-31）：红绿灯只屏蔽固定网格候选点（与房间布局无关）——北侧绿灯屏蔽 `(832, 192)`、`(896, 192)`（点距矩形 19 / 31 px < 32），南侧红灯屏蔽 `(768, 448)`（点距矩形 5 px < 32）；5 间 street 房各移除这 3 个候选点，合法出生点数量：`room.c1_r1` 66 → 63、`room.c1_r2` 64 → 61、`room.c1_shop` 70 → 67、`room.c1_elite` 63 → 60、`room.c1_boss` 68 → 65（仍全部 ≥ 8）；剩余出生点距最近障碍 ≥ 32 px（距红绿灯最近 ≥ 44.3 px）；6 间 subway 房不受影响（98 点，仅墙带）。
- 刷怪配合：第 n 只刷出的敌人（`_spawnIndex` 0 基）→ 出生点 = `spawnPoints[_spawnIndex % spawnPoints.Count]`、种类 = `enemyPool[_spawnIndex % pool.Count]`；`spawnIntervalMs` 计时、`enemyCount` 上限、`enemyPool` 轮换顺序全部不变；刷怪不消耗随机数（原边缘随机点每只 2 抽取消，随机数只剩升级抽技能消耗）。
- 玩家入场点 `(480, 270)` 与 Boss 入场点 `(480, 135)` 为固定点、不走出生点列表；合法性分别由 4.11.1 的两处入场点避让区保证（半径 24 / 48 圆不碰任何障碍）；红绿灯纳入后两入场点合法性不变（红绿灯距两入场点 ≥ 306 px；5 间 street 房复算玩家入场点距最近障碍 ≥ 56.0 px、Boss 入场点 ≥ 64.0 px，均满足 ≥ 24 / ≥ 48）。
- Boss 召唤合法点：召唤候选点 = Boss 当前位置 `y` 不变、按现状 ±48 px 交替序列（第 i 只 0 基起始点：i 偶数左 48·(⌊i/2⌋+1)、i 奇数右 48·(⌊i/2⌋+1)）；若非法则沿左右两侧以 48 px 为步长向外顺延搜索（先同侧、再另一侧），取首个「半径 24 圆不碰任何障碍且未被本次召唤已占用」的合法点；候选 x 超出可行走内区则该侧剩余候选作废（不夹到地图边界）；两侧均无合法点 → 该只不生成（跳过）。红绿灯纳入同一障碍集合（不另设例外）；从 Boss 入场点 `(480, 135)` 起算的召唤点距红绿灯 ≥ 36 px，落点结果与 0.3.7 一致（`room.c1_elite` 仍为 3 个合法点，其余 4 间 street 房各 4 个）。表现层召唤标记读取核心同一份落点数据。
- 关门 / 重开 / 换房：布局、障碍集合与出生点列表按当前 `RoomId` 确定性重算（可按 `RoomId` 缓存）；重开或进新房时丢弃上一房间的障碍与出生点状态，不残留（EX-26）。

#### 4.11.4 确定性、StateHash 与规则版本

- 确定性：布局 / 出生点 / 召唤落点生成不消耗随机数、不读系统时钟；碰撞为纯函数（输入 = 位置 + 半径 + 障碍 + 输入方向），同 seed 同输入同结果。
- `StateHash`：追加字段 `;obstacles=<count>:<layoutHash8>`（`count` = 当前房间障碍数：street 18、subway 4；`layoutHash8` = 由 `RoomId` 确定性推导的障碍集合标识 8 位十六进制）；碰撞不新增可变状态（推出后的玩家 / 敌人坐标已在既有 `x,y` 字段内）；其余字段不变。因刷怪不再消耗随机数，同 seed 旧 StateHash 基线断代，按新口径重新登记；IT-006 S6 返工新增 2 个红绿灯后 street 5 房的 `layoutHash8` 与 StateHash 基线再次按新口径重新登记（subway 4 项不变）。寻路（§4.11.5）不新增可变状态（距离场为派生缓存、不入 `StateHash`），但敌人坐标轨迹变化使 IT-006 的 `state_hash` 基线断代，按新口径重新登记。
- `rules_version`：本版（IT-007）改规则 → `version.json` 的 `rules_version` 3 → 4（唯一落点，`client/**` 无代码常量、不做「代码常量同步」）；在交接声明 `rules_version` 3 → 4。
- 配置零新增：本版（IT-006 / IT-007）`shared/data/roguelike.json`、`shared/data/combat.json` 及两份 schema 无新增键、`version` 不变（roguelike 2、combat 4）；墙带 / 本体尺寸 / 半径 / 网格 / 避让区 / 寻路参数全部为 Core 常量（见 4.11.5 与 6.5）。
- autoplay：自动移动策略须避障（直线寻路在 9 / 11 间房会被楼 / 车挡死，须改为沿障碍绕行 / 路径搜索）；验收基线仍是 `--autoplay` 输出 `result= Won`、`rooms_cleared= 9`（见 8.1 AC-IT6-10 / AC-IT7-8），`duration_ms` 变化如实记录。

#### 4.11.5 敌人网格寻路（IT-007）

- 适用范围：常规敌人、Boss 非冲刺（`Interval` 态）追踪、Boss 召唤小怪统一走本小节规则；Boss 前摇期间停步、冲刺按锁定方向并在撞障碍时立即停（4.10.7 第 3 项与 EX-23）不变；子弹不参与碰撞不变（4.11.2）。寻路只替换敌人移动的方向向量来源，`step = min(Speed × 0.02, 到目标距离)` 与 `MoveCircle` 逐轴推出照旧（4.11.2）。
- 网格与格心：可行走内区 `[32, 928] × [32, 512]` 上划 32 px 网格，28 列 × 15 行 = 420 格；格 `(c, r)`（c = 0..27、r = 0..14）格心 `x = 48 + 32c`、`y = 48 + 32r`。节点可走 = `!CircleBlocked(格心, 半径档)`（相切算可走）；半径档取 24（常规敌人 / 召唤物）与 48（Boss）（见 6.5）。
- 距离场：玩家当前位置经最近可走格环搜索映射到玩家格 → 从该格做 4 邻 BFS 反向距离场（`dist` = 到玩家格步数，初始 -1）；每半径档一条场，48 档仅场上存在 Boss（非冲刺态）时懒计算。4 邻固定方向顺序写死为 上 (0,−1) → 下 (0,1) → 左 (−1,0) → 右 (1,0)，BFS 与下坡多解均按此序取第一个。
- 跟随：敌人取自身所在格（必要时最近可走格重映射），在 4 邻中取 `dist == 当前格 dist − 1` 的格（多解按上述固定方向序取第一个），朝该格格心走；同格或与玩家距离 ≤ 一格时直追玩家本体；方向归一化，`step = min(Speed × 0.02, 到目标距离)` 与 `MoveCircle` 推出照旧。不做路径平滑（格间折线即路线）。
- 重算与缓存：玩家所在格变化或进房（`EnterRoom`）时重算；缓存键 = 房间 + 玩家格 + 半径档；换房 / 重开丢弃。距离场是派生缓存、不入 `StateHash`、不新增可变状态（见 4.11.4）。
- 贴切对齐（IT-007，闭合 S5 Review F-01）：朝下一格格心步进经 `MoveCircle` 推出后若相对目标无进展（到目标格心距离未减少 ≥ 1e-4，典型为格心恰与障碍相切导致圆角卡住），在同一个 step 预算内先沿偏移较小的轴（|dx| ≤ |dy| 取 X 轴，否则取 Y 轴）朝格心对齐（位移量 clamp(该轴偏移, −step, step)，确定性，仍朝格心），下一步继续推进；仅对格路点生效（直追玩家本体不适用）；`MoveCircle` 碰撞推出与穿透阈值不变。
- 不可达退化：玩家格映射失败、敌人所在格不可走或 `dist == -1` → 该敌人退化回直线追踪 + `MoveCircle` 沿障碍滑动（保持确定性、不穿障碍）；击退 / 推出落入不可走格 → 下一步按最近可走格重映射。`room.c1_elite` 孤立出生点 `(64,192)` 保留（格图孤立、连续空间可达），作为已知兜底样例写入验收（AC-IT7-5）。格图保守口径：宽于直径但窄于网格分辨率的缝不保证可过。
- 性能预算：常规房同时存活上限 8、单次全场 BFS ≤ 420 格、每 tick 增量 < 0.05 ms 量级。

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
| EX-22 | 召唤物出生点不合法（落在障碍内或超出可行走内区） | 不夹到地图边界：按 4.11.3 合法点规则顺延到首个合法点；两侧均无合法点时该只不生成（跳过） |
| EX-23 | Boss 冲刺途中撞到障碍（墙带 / 楼 / 车 / 红绿灯） | 立即停在障碍前（本体边界外、圆与矩形相切）并结束本次冲刺，进入攻击间隔计时（与 EX-21 地图边界同口径） |
| EX-24 | 击退位移把敌人推入障碍 | 击退写回后走同一推出函数，停在障碍外侧，不进入障碍 |
| EX-25 | 某房间预设合法出生点不足 8 个 / `enemyCount` 大于点数 | 不足 8 视为算法缺陷，单测断言拦截（不进入验收）；运行时 `enemyCount` > 点数按 `_spawnIndex % 点数` 循环取用、节奏不变；点数为 0 不刷怪（防御，正常配置不触发） |
| EX-26 | 重开 / 换房时上一房间障碍或出生点残留 | 布局、障碍集合与出生点列表按当前 `RoomId` 确定性重算 / 缓存读取；重开或进房即丢弃上一房间数据，不残留 |

## 6. 数值与配置（配置与边界）

- 配置唯一来源：`shared/data/roguelike.json` 与 `shared/data/combat.json`（Boss 敌人与 `boss` 段）；约束定义：`shared/data/roguelike.schema.json` 与 `shared/data/combat.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改对应配置，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改配置。
- 本轮（IT-001 设计轮）只写入口径，配置 JSON 与 schema 改动留待下一轮程序任务实施；变更点见 6.2 与 6.3。

### 6.1 `roguelike.json` 配置键

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `version` | 配置版本 | — | 整数 ≥1（IT-001：1 → 2；IT-018：2 → 3） | 契约 |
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
| `weapons[].hold` | 单手 / 双手帧套选择键（IT-018 新增；`pistol`=one、`smg`/`shotgun`=two） | — | 枚举 `one` / `two`（schema required） | 契约 |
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
| `shared/data/roguelike.json` | `version` | 2 | 3 | IT-018 新增 `weapons[].hold`，递增 |
| `shared/data/roguelike.schema.json` | `weapons[].hold` | 无 | 新增属性 `enum: ["one", "two"]` 并加入 `weapons[].required` | 新增（IT-018） |

- 除 6.2 / 6.3 列出的新增与放宽点外，`combat.json` 既有 `enemies[]` 3 条、`weapon`、`player`、`map`、`run` 段与 `roguelike.json` 既有键均保持不变。

### 6.4 跨字段约束

- 跨字段约束（schema 无法表达，由启动前引用校验保证，见 EX-12 / EX-16）：
  - 唯一性：`chapters[].id`、`rooms[].id`、`skills[].id`、`buffs[].id`、`weapons[].id`、`enemyRewards[].id` 各自不重复。
  - `weapons[].upgradeCosts` 长度 = `weapons[].levels` 长度 − 1。
  - IT-018：`weapons[].hold` ∈ {`one`, `two`}（schema enum + `ValidateWeapons` 校验；不合法启动报错）。
  - `run.startingWeaponId` 与 `merchant.stock` 的每一项都必须在 `weapons[].id` 中；`chapters[].roomIds` 每一项在 `rooms[].id` 中；`buffPoints[].buffId` 在 `buffs[].id` 中。
  - IT-001 新增：每个 Chapter 恰有 1 间 `boss` 房且位于 `roomIds` 末位（EX-16）；每个 `boss` 房 `enemyPool[0]` 必须在 `combat.json` 的 `enemies[]` 中且含 `boss` 段（EX-12）；`enemyRewards[].id` 必须覆盖 `combat.json` 的 `enemies[].id` 全集（EX-12）；`summonEnemyId` 必须在 `combat.json` 的 `enemies[]` 中且为常规敌人（EX-12）。
- 初值现状：初值见 `shared/data/roguelike.json` 与 `shared/data/combat.json`（AI 初值，可调）；6.2 / 6.3 所述新增键与放宽点待下一轮配置落盘后生效。

### 6.5 碰撞、布局与寻路常量（IT-006 / IT-007，Core 常量；不新增配置键）

本节数值为 IT-006 / IT-007 写死的 Core 常量（AI 初值，可调；改常量走代码迭代，不进 `roguelike.json` / `combat.json`）。配置结论：IT-006 / IT-007 无新增键，`version` 不变；IT-018 起 `roguelike.json` `version` = 3（新增 `weapons[].hold`）、`combat.json` `version` = 4、`rules_version` 保持 4。

| 常量 | 取值 | 说明 |
|---|---|---|
| 墙带 | 上 (0,0,960,32) / 下 (0,512,960,28) / 左 (0,0,32,540) / 右 (928,0,32,540) | 两主题全部房间；门位不开洞；底带 `y ≥ 512` |
| 楼本体（碰撞矩形） | 64×64 / 64×96 / 96×64 / 64×64 / 64×64 / 96×96（01–06） | 不含右 / 下 8 px 阴影 |
| 车本体（碰撞矩形） | 64×32（01–06 右 / 左向同） | 不含右 / 下 8 px 阴影 |
| 红绿灯本体（碰撞矩形） | 北侧绿灯 (851, 171, 14, 45)；南侧红灯 (773, 441, 14, 44) | 所有 street 房固定坐标（subway 无）；取可见灯体本体，不含右下硬阴影与点亮光晕；`kind` = `TrafficLight` |
| 障碍集合顺序与数量 | 4 墙带 → 6 楼 → 6 车 → 2 红绿灯 | street 18 项、subway 4 项；红绿灯 TypeIndex 0 北侧绿灯 / 1 南侧红灯，Facing 0 灯头朝南 / 1 灯头朝北 |
| 红绿灯布局避让 | 不加入 `blocked` 避让区 | 楼 / 车画布与红绿灯矩形结构性不重叠（楼画布底 ≤ 168、车画布右 ≤ 720 / 底 ≤ 408），6 楼 + 6 车布局与 0.3.7 一致 |
| 玩家碰撞半径 | `player.contactRadius` = 24 | 读 `combat.json` 既有键 |
| 常规敌人 / 召唤物碰撞半径 | 24 | Core 常量 |
| Boss 碰撞半径 | 48 | Core 常量 |
| 入场点避让区 | 玩家 (440,230,80,80)；Boss (416,71,128,128) | 半边长 = 碰撞半径 + 16 px 余量 |
| buff 避让区 | 32×32（±16） | 算法不变；显示 64×64 仅表现 |
| 商人避让区 | 96×96（±48，所有 street 房） | 现状不变 |
| 出生点网格 | 步长 64 px，x 64..896、y 64..448（98 点） | 合法圆半径 32 px（24 + 余量 8） |
| 出生点下限 | ≥ 8 个 / 房 | 全 11 间房单测断言；红绿灯纳入后 street 最低 60（room.c1_elite）、subway 98 |
| 单 tick 最大位移 | 击退 16 / Boss 冲刺 7.6 / 玩家 3.0（满移速加成 ≤ 5.4）/ 常规敌人与召唤物 ≤ 1.44 / Boss 非冲刺 ≤ 0.7 px；贴切对齐路径单 tick 上界 = 2 × 单步（常规敌人 ≤ 2.88、Boss 非冲刺 ≤ 1.4 px） | 按 `combat.json` 与各房 `enemySpeedPercent` 实际最大速度复算（IT-007）；均 < 穿透阈值 = 最薄障碍红绿灯宽 14 px + 2 × 碰撞半径（≥ 62 px），无需子步 |
| 寻路网格 | `NavCellSize` = 32 px，`NavCols` = 28 × `NavRows` = 15 = 420 格；格心 x = 48 + 32c（c=0..27）、y = 48 + 32r（r=0..14） | 内区 `[32, 928] × [32, 512]` 上划分；可走 = `!CircleBlocked(格心, 半径档)`（相切算可走） |
| 寻路半径档 | `NavRegularRadius` = 24（常规敌人 / 召唤物）、`NavBossRadius` = 48（Boss） | 每档一条距离场；48 档仅场上存在 Boss（非冲刺态）时懒计算 |
| 寻路方向顺序 | 上 (0,−1) → 下 (0,1) → 左 (−1,0) → 右 (1,0) | 4 邻 BFS 与下坡多解取第一个均按此固定序 |
| 寻路重算触发 | 玩家所在格变化 / 进房（`EnterRoom`） | 缓存键 = 房间 + 玩家格 + 半径档；换房 / 重开丢弃 |
| 寻路平滑 | 不做（朝下一格格心走，格间折线即路线） | — |
| 寻路不可达退化 | 直线追踪 + `MoveCircle` 沿障碍滑动 | 玩家格映射失败 / 敌人格不可走 / `dist == -1` 时该敌人退化 |
| 寻路性能预算 | 常规房同时存活上限 8；单次全场 BFS ≤ 420 格；每 tick 增量 < 0.05 ms 量级 | 派生缓存、不入 `StateHash` |
| `rules_version` | 3 → 4（`version.json`） | 改规则递增；无代码常量同步项；IT-018 保持 4（`hold` 为纯表现选择键） |

## 7. 素材清单

素材按 `art/ART.md` 5.0.0 像素霓虹规格（原生像素小画布、深底霓虹色板、俯视 90° 4 向）；素材名、路径、画布尺寸、视角、帧数与锚点以 `docs/design/roguelike-assets.md`（3.0.0）为唯一契约：IT-018 起全游戏角色 4 向（`n` / `e` / `s` / `w`，删斜向），主角单手（`one`）/ 双手（`two`）两套帧 48 张、常规敌人 3 × 36 = 108 张、Boss 2 × 36 = 72 张（`enemy_boss_c2` 新出 4 张 AI 源图并入 `build_actor_frames` 管线，画风统一），动画合计 228 张、含商人 4 帧共 232 张、`client/Art/Sprites/**` 总 png 296 张（S4 已实测确认 2027-01-02：Player 48 / Enemies 108 / Boss 72 / 商人 4，斜向残留 0，PNG 与 `.import` 配对）；商人 4 帧不变（不参与方向、不重出）；`.png.import` 与 png 一一配对；旧固定名兼容别名 6 张已于 IT-008 删除（`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧）；street 旧 5 张 `tile_street_*` 3.3.0 废止（历史保留、仍计入总数）。

| 资产类别 | 数量 | 画布（px） | 视角 | 命名 | 状态 / 优先级 |
|---|---|---|---|---|---|
| 技能图标（`skill_<effect>`） | 10 张 | 32 × 32 | 正面图标 | `skill_<effect>.png` | 已落盘（像素霓虹） |
| buff 图标（`buff_<effect>`） | 3 张 | 32 × 32 | 正面图标 | `buff_<effect>.png` | 已落盘（像素霓虹） |
| 商人（`merchant_idle_<NN>`） | 4 张（idle 4 帧） | 64 × 64 | 俯视（默认朝 S；不参与 4 向） | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | 4 帧 idle 动画（4 帧 × 300 ms，脚底枢轴 `(32, 52)`）；4 张已落盘（S4 返工，2026-12-29） |
| 主角动画帧（4 向 idle / walk，单手 / 双手两套） | 48 张（`one` 24 + `two` 24） | 64 × 64 | 俯视 90°（4 向逐向独立帧） | `player_<hold>_<state>_<dir>_<NN>.png`（`<hold>` = one / two，`<state>` = idle / walk） | 已落盘（S4，2027-01-02；IT-018；每套 idle 8 + walk 16；源图 `docs/evidence/art/IT-018-frames/player_<hold>_<dir>.jpg` 8 张） |
| 武器大图（`weapon_<id>`） | 3 张 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | 已落盘（像素霓虹） |
| 手部武器小图（`weapon_<id>_hand`） | 3 张 | 16 × 16 | 侧面（枪口朝右，旋转原点 = 握把块中心：pistol/smg `(5, 10)`、shotgun `(5, 9.5)`） | `weapon_<id>_hand.png` | 3 张已落盘（像素霓虹） |
| 常规敌人动画帧（4 向 idle / walk / hit） | 108 张（3 种 × 36） | 64 × 64 | 俯视 90°（4 向逐向独立帧） | `enemy_<x>_<state>_<dir>_<NN>.png` | 已落盘（S4，2027-01-02；IT-018；每种 idle 8 + walk 16 + hit 12 = 36；源图 `enemy_<x>_<dir>.jpg` 12 张） |
| Boss 敌人动画帧（4 向 idle / walk / hit） | 72 张（2 只 × 36） | 128 × 128 | 俯视 90°（4 向逐向独立帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png` | 已落盘（S4，2027-01-02；IT-018；每只 idle 8 + walk 16 + hit 12 = 36；`enemy_boss_c2` 新出 4 张 AI 源图，画风统一；源图 `enemy_boss_c1_<dir>.jpg` / `enemy_boss_c2_<dir>.jpg` 8 张） |
| 章节主题门（`door_<theme>_<state>`） | 4 张 | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘；`x = exit.x + 28`、`y = exit.y - 32`） | `door_<theme>_closed.png` / `door_<theme>_open.png` | 4 张已落盘（32 × 64 俯视 T1 双开滑门，场景搭建，2026-12-30；`door_top_ok= 4`） |
| 场景图块（`tile_<theme>_<kind>_<NN>`） | 10 张 | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png`（`<theme>` = `street` / `subway` 各 5 张） | 已落盘（像素霓虹）；subway 5 张现行；street 5 张 3.3.0 废止（历史保留，不再渲染） |
| 场景整图（`scene_<theme>_<NN>`） | 1 张 | 960 × 540 | 俯视（正上方 90°） | `scene_<theme>_<NN>.png`（`scene_street_01.png`） | 1 张已落盘（`scene_street_01.png` 基础街景（不含楼 / 车，门位留墙带），场景第 2 轮，2026-12-30；`scene_ok= 1`） |
| 街道道具（楼 / 车） | 18 张（楼 6 + 车 12） | 楼 72 × 72 / 72 × 104 / 104 × 72 / 72 × 72 / 72 × 72 / 104 × 104；车 72 × 40（本体 + 右 / 下 8 px 阴影扩展） | 俯视 90°（正上方 90°） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | 18 张已落盘（3.4.0 第 2 轮场景搭建，场景第 2 轮，2026-12-30；`props_ok= 18`；旧 3 张同名覆盖为新版 + 新增 15 张；按 `RoomId` 随机布局） |
| 界面素材（`ui_<page>_<element>`） | 12 张 | 16 × 16 至 160 × 128（边长为 8 的整数倍） | 正面 | `ui_<page>_<element>.png`（含 Boss 血条 `ui_hud_boss_bar_frame` / `ui_hud_boss_bar_fill`） | 已落盘（像素霓虹）；已接入（IT-003，见 `docs/design/roguelike-assets.md` §9.3）；`ui_shop_row` 新样式已落盘（3.2.0，S4 返工） |
| 合计 | 296 张 | — | — | — | 296 张（IT-018：动画 228 = 主角 48 + 常规敌人 108 + Boss 72，含商人 4 帧 232，非动画 64；含 street 旧 5 张 tile 废止历史文件仍计入总数） |

- 路径与 `.import` 配对、命名细则、Boss 阶段表现（表现层着色 / 闪白表达，不新增阶段专用帧）见 `docs/design/roguelike-assets.md` §2、§7.2、§10；出图规范见 `art/ART.md` §6（4.0.0 起全部现行素材走 Qwen-Image 2512 + 后处理，角色 / 商人走路线③；旧程序化脚本标注历史）；street 基础街景 `scene_street_01.png`、18 个独立楼 / 车道具与门重做口径见 `docs/design/roguelike-assets.md` §8.3 / §8.4 / §8.5。
- 素材重出与新增 24 张已落盘（2026-12-29，45 张均配 `.png.import`，实测见 `docs/evidence/art/it-001-acceptance.md`）；IT-002 新增 415 张与 4 张 decor 重出已于 2026-12-29 S4 落盘（合计 460 张，`missing_import= 0`，实测见 `docs/design/roguelike-assets.md` §12 与 `.cache/evidence/IT-002/acceptance-assets.txt`）；`pixel-art-xl` 已停用并替换为 Qwen-Image 2512（IT-008），见第 9 章 Q-14。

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
| AC-IT18-1（契约·武器 `hold` 字段与 `version` 3；S4 已实测 2027-01-02） | 执行 `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~RoguelikeConfig"`，并用 `python -c "jsonschema.Draft202012Validator"` 校验 `shared/data/roguelike.json` | `RoguelikeConfigTests` 全绿（含 `Version == 3` 与 `pistol`=one / `smg`=two / `shotgun`=two 断言）；`schema OK`；`rules_version` 保持 4；S4 实测：总测试 107 通过 / 0 失败、`schema_ok= 1` |
| AC-A2 / AC-A4（契约·素材清单 3.0.0） | 在仓库根执行 `docs/design/roguelike-assets.md` §12.1 的 AC-A2、AC-A4 命令 | `total_296= 1`、`enemy_listed= 1`、`boss_listed= 1` |
| AC-A8（契约·Boss 画布 128 × 128，素材已落盘） | 在仓库根执行 `docs/design/roguelike-assets.md` §12.1 的 AC-A8 命令 | `boss_128= 72`（Boss 4 向帧 128 × 128；旧 Boss 兼容别名已删除） |
| AC-B1（正常·Boss 设计口径，本轮可复跑） | 在仓库根执行 §8.3 的 AC-B1 命令 | `boss_room= 1`、`boss_ids= 1`、`boss_phase= 1`、`boss_reward_relax= 1`、`old_slogan_hits= 0` |
| AC-B2（正常·Boss 房进入 / 击杀 / 通关，下一轮实现后） | 在仓库根执行 `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Boss"`（或实机进入 `room.c1_boss`） | 进入 `room.c1_boss` 第 1 个 tick 刷出 1 只 `enemy.boss_c1`（出生点 480, 135、HP 900）；击杀后房间清空、门开启；走出口进入 `chapter.2` 第 1 间；击杀 `enemy.boss_c2` 后走出口判通关（`RunOutcome= Won`） |
| AC-B3（失败·Boss 房，下一轮实现后） | 同上测试命令（或实机），令玩家生命降到 ≤ 0 | 判失败；同一 tick 玩家生命 ≤ 0 且 Boss 死亡仍判失败（死亡优先） |
| AC-B4（边界·阶段切换，下一轮实现后） | 同上测试命令，把 Boss 生命打到 ≤ `boss.phase2HpPercent`% × 最大生命 且 > 0 | 同一 tick 进入阶段 2、攻击序列切到 `phase2Attacks` 下标 0；单次受击使生命 ≤ 0 时直接死亡、不进入阶段 2 |
| AC-B5（边界·重开重置，下一轮实现后） | 同上测试命令，Boss 房内失败 / 通关后重开 | 阶段回到 1、攻击循环下标 0、敌方子弹与召唤物清空，进度回 `chapters[0].roomIds[0]` |
| AC-B6（契约·Boss 表现与边界口径，文档级当前可复跑 + 实机 / 测试下一轮实现后） | 文档级：在仓库根执行 §8.3 的 AC-B6 命令；实现后：`dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Boss"` 或实机进入 Boss 房 | 文档含 `#9d4edd`、`200 ms`、`隐藏世界层`、`按地图边界截断`、`enemy.a`–`enemy.c` 与 `AC-B6`（命令输出 `boss_visual= 1`、`boss_bar= 1`、`dash_clip= 1`、`m0_filter= 1`、`ac_b6= 1`）；实机：阶段 2 Boss 整帧常驻电光紫叠色 + 阶段切换瞬间白闪 200 ms、无阶段专用帧；Boss 只显示 HUD 顶部血条、隐藏世界层 4 px 小血条；`dash` 前摇预警走廊按地图边界截断且每帧以当前 Boss 位置重算；M0 `CombatLoop` 不刷出 `enemy.boss_*` |
| AC-IT6-1（正常·玩家撞墙 / 楼 / 车与滑动） | 执行 `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Collision"`（或实机）：玩家朝四边墙带 / 楼 / 车 / 红绿灯持续移动 | 停在障碍内侧、不穿透；斜向输入被挡轴停、切向分量继续推进（沿障碍滑动） |
| AC-IT6-2（正常·敌人撞障碍） | 同上测试：敌人 / Boss / 召唤物追击路径含障碍 | 位置不进入任何障碍、沿障碍滑动；不出现从墙外进入房间；IT-007 起追踪方向按 §4.11.5 网格寻路（位置仍不进入任何障碍） |
| AC-IT6-3（边界·击退后推出） | 同上测试：敌人贴障碍被击退 16 px | 击退后敌人坐标在障碍本体之外（不进入障碍） |
| AC-IT6-4（契约·全房间合法点） | 同上测试遍历 `roguelike.json` 全部 11 间房 | 预设出生点 ≥ 8 / 房且均距障碍 ≥ 32 px；Boss 入场点距障碍 ≥ 48 px；召唤点距障碍 ≥ 24 px；street 房 18 项障碍（4 墙带 + 6 楼 + 6 车 + 2 红绿灯）、subway 房 4 项（仅墙带） |
| AC-IT6-5（正常·刷怪节奏与轮换不变） | 同上测试进入 `battle` / `elite` 房刷怪 | 刷怪时刻按 `spawnIntervalMs` 序列、种类按 `enemyPool` 轮换、位置按预设出生点顺序；`enemyCount` > 点数时循环取用仍刷满；刷怪不消耗随机数 |
| AC-IT6-6（契约·确定性与 StateHash） | 同上测试同 seed 同输入 / 不同输入跑两遍 | 同 seed 同输入 StateHash 相等且含 `;obstacles=18:`（street）/ `;obstacles=4:`（subway）；不同输入不等；同 `RoomId` 布局 / 出生点同输出 |
| AC-IT6-7（边界·连续 tick 不穿通） | 同上测试：0 速度 / 贴边 / 朝障碍连续 300 tick | 无穿通、无越界、无 NaN；底墙带 `y ≥ 512` 生效 |
| AC-IT6-8（失败·Boss 冲刺撞障碍） | 同上测试：Boss 朝楼 / 车 / 红绿灯 / 墙带 `dash` | 停在障碍本体边界外并结束冲刺、进入攻击间隔；预警走廊截断到障碍距离 |
| AC-IT6-9（失败·召唤合法点） | 同上测试：Boss 贴墙 / 贴楼 `summon` | 召唤物落在合法点（半径 24 圆不碰障碍）；两侧无合法点时该只跳过不生成 |
| AC-IT6-10（契约·回归与配置零改动） | 在仓库根执行 `dotnet test client\Core.Tests\Core.Tests.csproj`、`godot --headless --path client --quit-after 120`、`godot --headless --path client -- --autoplay`，并 `git diff --stat -- shared/data` | `dotnet test` 通过 ≥ 100 / 失败 0 / 跳过 0；headless exit 0；autoplay 输出 `result= Won`、`rooms_cleared= 9`；`shared/data` 无 diff（`version` 不变）；`version.json` 的 `rules_version` = 4 |
| AC-IT6-11（契约·文档口径） | 在仓库根执行 §8.3 的 AC-IT6 命令 | `pre_reserve= 1`、`dash_stop= 1`、`body_rect= 1`、`spawn_rule= 1`、`wall_band= 1`、`rules_ver= 1`、`core_ver= 1` |
| AC-IT7-1（正常·绕障到达） | `dotnet test` 寻路用例：street 5 间 + subway 6 间中玩家与敌人之间被楼 / 车 / 红绿灯 / 墙带阻隔 | 敌人沿 §4.11.5 格路绕行到接触距离（`player.contactRadius`），不被障碍卡死、不无限贴墙滑动 |
| AC-IT7-2（正常·全敌人统一） | 同上测试：常规敌人、Boss 非冲刺（`Interval`）追踪、Boss 召唤小怪 | 三者同一套 §4.11.5 规则；Boss 前摇停步、冲刺按锁定方向并撞障碍立即停不变；子弹不参与碰撞不变 |
| AC-IT7-3（边界·路径合法） | 同上测试：遍历各房距离场与敌人路点 | 格心均 `!CircleBlocked(格心, 半径档)`，路径 / 路点不落入障碍、不越出可行走内区 `[32,928]×[32,512]` |
| AC-IT7-4（边界·重规划不残留） | 同上测试：玩家跨格 / `EnterRoom` / 重开 / 目标变化 | 玩家所在格变化或进房即重算，缓存键 = 房间 + 玩家格 + 半径档；换房 / 重开丢弃旧场，不残留旧路径，距离场不入 `StateHash` |
| AC-IT7-5（失败·不可达退化） | 同上测试：`room.c1_elite` 孤立出生点 `(64,192)` 刷出敌人；玩家格映射失败 / 敌人格不可走 / `dist == -1` | 该敌人退化回直线追踪 + `MoveCircle` 沿障碍滑动：确定性、不穿障碍、无死循环；击退 / 推出落入不可走格后下一步最近可走格重映射 |
| AC-IT7-6（契约·确定性与 StateHash 重登） | 同上测试：同 seed 同输入 / 不同输入跑两遍，并核对 StateHash 载荷 | 同 seed 同输入 StateHash 相等、不同输入不等；StateHash 不新增寻路字段；IT-006 基线按新口径重新登记 |
| AC-IT7-7（契约·测试与 headless） | 在仓库根执行 `dotnet test client\Core.Tests\Core.Tests.csproj` 与 `godot --headless --path client --quit-after 120` | `dotnet test` 全绿（失败 0、跳过 0）；headless exit 0、零报错 |
| AC-IT7-8（契约·回归与配置零 diff） | 在仓库根执行 `godot --headless --path client -- --autoplay`、`git diff --stat -- shared/data`、读 `version.json` | autoplay `result= Won`、`rooms_cleared= 9`，`duration_ms` 变化如实记录；`shared/data` 无 diff；`rules_version` = 4 |

- 说明：AC-R1 ~ AC-R4、AC-A2 / A4、AC-B1 为文档级判据，当前即可复跑；AC-A8 已成立（2026-12-29 素材已落盘）；AC-B2 ~ AC-B5 在下一轮 Boss 程序实现后成立；AC-B6 的文档级部分当前即可复跑，实机 / 测试部分在下一轮 Boss 程序实现后成立；AC-IT6-1 ~ AC-IT6-9 在 IT-006 程序实现后成立（新增碰撞 / 布局 / 出生点测试类），AC-IT6-10 / AC-IT6-11 为回归与文档级判据（IT-006 实现后复跑）；AC-IT7-1 ~ AC-IT7-8 在 IT-007 程序实现后成立（新增网格寻路测试），AC-IT7-6 / 7 / 8 为回归与契约判据。

### 8.2 不做

- 不做音效（归音频方案）；界面渲染接入已由 IT-003 落地（12 张界面素材全部接入，接入规格见 `docs/design/roguelike-assets.md` 0.9.0 §9.3，`art/ART.md` 3.4.0）；场景图块布局与章节主题门属 IT-002 表现层实现（`art/ART.md` 3.6.0 §4.3 / §2.6；IT-003 第 9 轮场景重做起 street 改用基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具（每房间按 `RoomId` 确定性布局；IT-006 起由核心逻辑生成、画面与碰撞同源，见 4.11），旧 street tile 废止）。
- 不做局外永久成长、解锁、图鉴与存档（每局重置，跨局不保留）。
- 不做服务端联机、登录、上分、排行与多人玩法（服务器不跑战斗）。
- 不做多角色（仅 1 名人类主角）。
- 不做玩家侧爆炸、冰冻、召唤、陷阱系技能（初版玩家技能只做 10 个通用修正型技能；见待确认；Boss 的 `summon` 召唤攻击见 4.10）。
- 不做能量条 / 大招、事件房 / 祭坛、规则改写型技能（见待确认，初版未做）。
- 不做三选一重抽 / 保底（见待确认，初版未做）。
- 不做多武器背包与切换（同一时间只持 1 把武器，购买即替换）。
- Boss 专属行为已纳入本版（章末 Boss 房、两阶段与 4 种攻击类型，见 4.10）；隐藏 Boss 解锁、多 Boss 同场与 3 阶段以上不在本版范围。
- 不做中途主动重开与暂停菜单（仅失败 / 通关后重开，见待确认）。
- 不做子弹与障碍碰撞（子弹不被楼 / 车 / 红绿灯 / 墙阻挡，玩家与敌方子弹规则不变）；M0 `CombatLoop` 不做寻路（肉鸽房间敌人寻路见 §4.11.5）；IT-006 / IT-007 不改 `roguelike.json` / `combat.json` 与 schema（无新增键，`version` 不变，见 6.5）。
- 不改动 `combat.json` 既有 `enemies[]` 3 条、`weapon`、`player`、`map`、`run` 段数值与战斗循环规则（Boss 敌人为新增条目，见第 2 章与 6.3；`combat-loop.md` 与 `enemy-hurt.md` 仅同步 Boss 相关引用口径）。

### 8.3 Boss 验收命令（在仓库根执行）

```powershell
# AC-B1 Boss 设计口径：roguelike-core.md 含 boss 房类型、2 个 Boss id、阶段/攻击键、奖励放宽，旧口径命中 0
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('boss_room= %d'%int(('boss' in t) and ('Boss 房' in t))); print('boss_ids= %d'%int(('enemy.boss_c1' in t) and ('enemy.boss_c2' in t))); print('boss_phase= %d'%int(('phase1Attacks' in t) and ('phase2Attacks' in t))); print('boss_reward_relax= %d'%int(('enemyRewards[]' in t) and ('1–8' in t))); bad=['不做'+' Boss','不做'+' Boss 专属行为']; print('old_slogan_hits= %d'%sum(t.count(b) for b in bad))"

# AC-B6 Boss 表现与边界口径（IT-005 用户裁定）：roguelike-core.md 含阶段 2 着色 / 白闪、隐藏世界层小血条、dash 预警截断、M0 过滤与 AC-B6 标注
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('boss_visual= %d'%int(('#9d4edd' in t) and ('200 ms' in t))); print('boss_bar= %d'%int('隐藏世界层' in t)); print('dash_clip= %d'%int('按地图边界截断' in t)); print('m0_filter= %d'%int(('enemy.a' in t) and ('enemy.c' in t) and ('CombatLoop' in t))); print('ac_b6= %d'%int('AC-B6' in t))"

# AC-IT6 碰撞口径（IT-006）：roguelike-core.md 含入场点避让区、冲刺停障、本体碰撞、预设出生点、墙带、rules_version 与 0.4.3（红绿灯碰撞口径）
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('pre_reserve= %d'%int(('避让区' in t) and ('入场点' in t))); print('dash_stop= %d'%int(('撞到障碍' in t) and ('立即停在障碍前' in t))); print('body_rect= %d'%int(('本体尺寸' in t) and ('64 × 32' in t))); print('spawn_rule= %d'%int(('预设出生点' in t) and ('98' in t) and ('≥ 8' in t))); print('wall_band= %d'%int(('墙带' in t) and ('y ∈ [512, 540)' in t))); print('rules_ver= %d'%int('rules_version' in t)); print('core_ver= %d'%int('版本：0.4.3' in t))"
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
| Q-14 | `pixel-art-xl` 授权无法确认，已停用并替换（已关闭） | IT-008（2026-12-31 用户拍板）停用 `pixel-art-xl`（HF 模型卡 `creativeml-openrail-m` 与 Civitai 禁商用条款冲突，无书面澄清），换 `Qwen/Qwen-Image-2512`（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）重出 19 张现行素材；详见 `docs/design/roguelike-assets.md` §13 Q-1 | 已停用并替换为 Qwen-Image 2512（IT-008，2026-12-31） | 本人 / 合规（已拍板） |
| Q-15 | Review R-01（P2）：攻击对象未用字段未禁止（`ring` 带 `spreadDeg` 等被 schema / C# 静默放行，与 6.2「未用字段省略」口径不符） | A：schema 各 `type` 分支加 `not.required` + C# 禁止不适用字段 / B：6.2 明确「允许出现但忽略」并登记 | 待拍板 | 本人 |
| Q-16 | 平台层导出构建未覆盖（`client/export_presets.cfg` 不存在、导出模板条目 0；环境限制，qa-full U-1 未覆盖，不计入分母） | 待导出预设与模板具备后补跑 / 本轮豁免 | 待拍板 | 本人 |
| Q-17 | Review F-01（P3）：未用符号 4 个（`PlayerRadius`、`Obstacle.FacingLeft`、`PlayerEntryPoint`、`BossEntryPoint`）+ `PlayerRadius` 与配置双源（`RoomLayout.cs:62` 等） | 删除未用符号或改注释指明仅文档口径 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-18 | Review F-02（P3）：§4.11.2 / §6.5「单 tick 最大位移」数字旧值（现文玩家 4.5、常规敌人 ≤ 1.2；当前配置玩家 3.0、常规敌人 1.44），正文未改，由 Q-18 跟踪 | 同步正文数字为玩家 3.0 / 常规敌人 1.44 / 维持现状登记 | 待后续迭代（不阻断） | 本人 |
| Q-19 | Review F-03（P3）：Boss 斜向冲刺撞角停在障碍外并滑一步（不严格相切；`RoguelikeRun.cs:1163-1174`、`CollisionTests.cs:853-858`，设计 §4.11.2 / EX-23 写「圆与矩形相切」） | 文档措辞改为「本体边界外（轴向对齐时相切）」/ 撞障时不滑另一轴 | 待后续迭代（不阻断） | 本人 |
| Q-20 | Review F-04（P3）：召唤点坐标逐点重复计算（`CombatBridge.cs:698-714`，`EnemyBossSummonPointX/Y` 每帧每点重算 `FindSummonPoints`） | 桥侧按 index 缓存一帧 / 维持现状 | 待后续迭代（不阻断） | 本人 |
| Q-21 | Review F-05（P3）：`ObstacleKind` 默认分支（`_ => "car"` 兜底）——S6 返工已修为显式 `car` / `traffic_light` 分支 + 默认 `string.Empty`（`CombatBridge.cs:635-642`），记口径 | 已按 Review 建议改为默认 `string.Empty`，登记口径 | 待后续迭代（不阻断） | 本人 |
| Q-22 | Review F-06（P3）：autoplay 无单目标等待上限（`CombatBridge.cs:860-912`，仅靠全局 `MaxAutoplayTicks = 10_000_000` 兜底） | 加单目标 tick 上限 / 维持现状 | 待后续迭代（不阻断） | 本人 |
| Q-23 | Review F-07（P3）：地图尺寸 960×540 硬编码与配置双源（`RoomLayout.cs:48-49` 与 `combat.json` `map.width/height`；`RoguelikeRun.cs:690-691` 仍用配置 clamp） | 构造时传入 map 尺寸或加注释声明绑定 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-24 | Review F-01（P2）：`StepChase` 零进展时同预算轴向对齐未写入设计、单 tick 位移可达约 2 × 单步（已按 §4.11.5「贴切对齐」口径闭合与 §4.11.2 / §6.5 单 tick 位移复算，登记口径） | 已按 §4.11.5 贴切对齐口径闭合、登记口径 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-25 | Review F-02 / F-03（P3）：路点判定用逐分量浮点相等（`targetX != playerX` 或 `targetY != playerY`）；`ResolveTarget` 返回值被忽略、依赖副作用约定 | 调用方显式传 `isGridWaypoint` / 接住返回值；或维持现状登记 | 待后续迭代（不阻断） | 本人 |
| Q-26 | Review F-04（P3）：`RoomLayout.MapWidth/MapHeight` 常量与 `_combat.Map` 配置钳制双源（`StepChase` 用常量、玩家移动与 `UpdateDash` 用配置 clamp） | 统一来源（构造传入 map 尺寸）或注释声明以常量为准 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-27 | Review F-05（P3）：既有断言容差偏松项（`BossTests.cs:606` 不校验追击量、`CollisionTests.cs:302` 容差 4 px 偏松） | 收紧容差并补追击量断言 / 维持现状登记 | 待后续迭代（不阻断） | 本人 |
| Q-28 | Review F-06（P3）：IT-006 `state_hash` 基线按新口径重新登记（S6 / S7 跟踪） | S6 / S7 按 0.4.1 口径重新登记基线 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-29 | Review F-07（P3）：测试用反射读写私有字段 / 属性（`_nav`、`Player.X/Y`、`EnemyState.X/Y`、`PlacePlayer`） | 改为测试可见访问器 / 维持现状并登记字段改名须同步测试 | 待后续迭代（不阻断） | 本人 |
| Q-30 | IT-008 视觉项未人工确认（19 张重出素材与 `.cache/shots/IT-008/` 视觉录帧） | 用户抽看 `client/Art/Sprites/` 19 张重出素材与 `.cache/shots/IT-008/` 录帧并确认 / 维持登记待看 | L1 登记不阻塞收口、阻塞发布；待用户看截图 | 本人 |
| Q-31 | 地铁图块噪声与霓虹占比偏高（已关闭） | 原 `floor_01/02`、`wall_01` 霓虹占比 15.5% / 8.1% / 13.9%（硬门禁 ≤ 20% 通过；S6 已确认接受并登记，见 `.cache/evidence/IT-008/tile-concept.md` §5）；IT-009 起 subway 5 张图块改 Qwen-Image 2512 重出 + `art/scripts/build_tiles_subway_qwen.py` 后处理降噪 | 已处置（IT-009，2026-12-31）：降噪验收新增 T3 孤立霓虹簇（≤ 2 px）≤ 2 个/张、T4 霓虹簇总数 ≤ 6 个/张、T5 邻接亮度差 p90 ≤ 20、T6-B 深底宽口径（暗部四色 `#0b0b1a` `#1b1440` `#2a1d5a` `#3a1f6e` ≥ 70% 且中亮紫 `#5c2a8f` ≤ 30%），T1 / T2 仅目标不设硬门禁；`floor_02` 复看达标后保留；实测 `noise_ok= 1`、`dark_base_ok= 1`（`floor_01 clusters= 4 isolated<=2= 0 p90= 1.83 dark4= 92.6%`、`floor_02 clusters= 1 isolated<=2= 0 p90= 2.56 dark4= 83.8%`；证据 `docs/evidence/art/IT-009-b1.md`）；已关闭 | 本人 |
| Q-32 | S5 剩余 P3（F-5 / F-6 / F-7 / F-9 / F-10 / F-11 / F-12）与性能 FPS / benchmark 测量缺口（`--print-fps` headless 无输出、`--benchmark-file` 编辑器专用） | 后续迭代清理与补测 / 维持登记 | 待后续迭代（不阻断） | 本人 |
| Q-33 | IT-018 全游戏 4 向 + 主角单手 / 双手两套帧 + 武器 `hold` 字段（已拍板，已写入口径） | 用户 2027-01-02 拍板（确认板 `.cache/design-board/2027-01-02-4dir-two-hold.md`）：全游戏 4 向、主角两套帧 48、`enemy_boss_c2` 新出 4 张 AI 源图统一画风、武器 `hold` 字段（pistol=one、smg/shotgun=two）、`version` 2→3、`rules_version` 保持 4、敌人朝向缓冲平滑、主角帧朝向保持现状（跟移动方向） | 已写入口径（本文件 §2 / §4.8 / §6.1 / §6.3 / §6.4 / §6.5 / §7 / §8.1，`art/ART.md` 5.0.0，`roguelike-assets.md` 3.0.0）；未定值项见 `### Open`；素材 / 代码落盘归 S4 | 本人 |

- 注（IT-007，2026-12-31）：Q-18 旧数字已同步为复算值——§4.11.2 / §6.5「单 tick 最大位移」玩家 4.5 → 3.0（满移速加成 ≤ 5.4）、常规敌人 1.2 → 1.44，并补 Boss 非冲刺 ≤ 0.7、贴切对齐上界 2 × 单步（常规敌人 ≤ 2.88）；Q-18 行历史文本不改。

### Open

| # | 未定项 | 占位口径 | 回填条件 |
|---|---|---|---|
| O-1 | 双手套 `_hand_offset` 表 C（4 向数值） | 已回填（S4，2027-01-02）：n (+2.0, -27.5)、e (+4.0, -15.5)、s (-8.5, -20.0)、w (-11.5, -19.5)（`art/ART.md` §2.5 表 C） | 已回填（S4） |
| O-2 | 美术阈值重校准新值（`MIRROR_FLOOR`×6、`XOR_MIN`、`CENTROID_RANGE_MIN`、`IDLE_DIFF_RANGE`、`PLAYER_LUM_FLOOR`、`PLAYER_LUM_RANGE`、`MERCHANT_GAP`、`PIXEL_SPECS`、`ACTION_*`） | 已回填（S4，2027-01-02）：前后值与实测见 `art/ART.md` §4.4 第 3 组、`roguelike-assets.md` §13 Q-50 | 已回填（S4） |
| O-3 | 敌人朝向缓冲平滑参数（方向稳定判据 / 保持时长 / 切换阈值） | 已回填（S4，2027-01-02）：`ENEMY_DIR_HOLD_MS = 150.0` ms（`CombatBridge.ElapsedMs`，暂停冻结）；同一候选持续 ≥150 ms 才写显示方向（`art/ART.md` §2.4） | 已回填（S4） |
| O-4 | IT-018 落盘实测（4 向素材 296 张、阈值、`--actor all` = 232、`RoguelikeConfigTests`） | 已回填（S4，2027-01-02）：Player 48 / Enemies 108 / Boss 72 / 商人 4、总 png 296、斜向残留 0、`--actor all --verify` PASS 232、`RoguelikeConfigTests` 全绿（总测试 107 通过 / 0 失败）、`schema_ok= 1`；见 §7 与 `docs/evidence/art/IT-018-b1.md` | 已回填（S4） |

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
| 本人 | 2026-12-31 | 变更记录（IT-006，0.3.6 → 0.3.7）：新增 §4.11 障碍碰撞、可行走区域与预设出生点（核心逻辑生成布局、画面与碰撞同源；street / subway 全部房间四边 32 px 墙带参与碰撞、门位不开洞；楼 / 车本体碰撞尺寸表与实体半径；玩家 / Boss 入场点避让区；Boss 冲刺撞障碍即停与预警走廊截断；召唤合法点规则；预设出生点网格 + 避障过滤 ≥ 8 + 无随机数；StateHash 追加 `;obstacles=` 字段；`rules_version` 2 → 3）；同步 §2、§4.2 刷怪 / 活动范围、§4.10.1 RG-17、§4.10.4 `dash` / `summon` 行、§4.10.7 第 3 项；§5 改写 EX-22 并新增 EX-23 ~ EX-26；新增 §6.5 碰撞与布局常量（配置零新增、`version` 不变）；§7 引用同步；§8.1 新增 AC-IT6-1 ~ AC-IT6-11、§8.3 新增 AC-IT6 命令；§8.2 补不做项与引用；配置键无新增，`rules_version` 2 → 3；2026-12-31 同版本修订（保持 0.3.7）：§4.11.1 修正摆放回退口径（16 次随机摆放全命中避让区时楼道具右移越过避让区、越过 x = 876 才跳过，保持 6 楼 + 6 车）与入场点避让区影响范围（两项均加入全部 street 房 blocked；受影响房间：楼 room.c1_r1 / room.c1_r2 / room.c1_shop / room.c1_boss，车 room.c1_r1 / room.c1_r2 / room.c1_elite / room.c1_boss） |
| 本人 | 2026-12-31 | 变更记录（IT-006 S6 返工，0.3.7 → 0.3.8）：按用户 2026-12-31 视觉反馈「红绿灯没有碰撞」把 street 场景固定物 2 个俯视红绿灯纳入障碍碰撞层——§4.11.1 新增红绿灯碰撞矩形（北侧绿灯 (851, 171, 14, 45)、南侧红灯 (773, 441, 14, 44)，可见灯体本体不含阴影 / 光晕；`kind` = `TrafficLight`、TypeIndex 0 / 1、Facing 0 朝南 / 1 朝北；固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯，street 18 项、subway 4 项；不加入 `blocked`、楼 / 车布局不变；桥返回 `"traffic_light"`、表现层不重绘）；§4.11.2 防穿通口径按最薄障碍 14 px 重写（穿透阈值 = 厚度 + 2 × 碰撞半径 ≥ 62 px）；§4.11.3 出生点影响（5 间 street 房各移除 3 个候选点：66 / 64 / 70 / 63 / 68 → 63 / 61 / 67 / 60 / 65，均 ≥ 8；入场点与 Boss 入场点合法性不变；召唤点规则同集合避障）；§4.11.4 StateHash `;obstacles=` street 计数 16 → 18；同步 §2、§4.10.4 `dash` / `summon` 行、§4.11 引言、§5 EX-23、§6.5 常量表（红绿灯矩形 / 障碍集合顺序 / 出生点下限 / 单 tick 最大位移）、§8.1 AC-IT6-1 / 4 / 6 / 8、§8.2、§8.3 AC-IT6 命令（core_ver 0.3.8）；`rules_version` 保持 3、配置零改动；同步 `roguelike-assets.md` 1.0.2 与 `art/ART.md` 3.6.1 |
| 本人 | 2026-12-31 | IT-006 收口（0.3.8 → 0.3.9）：迭代号 IT-006；内部版本 v0.1.0-dev.6；摘要「障碍碰撞层与预设出生点 + 红绿灯碰撞：核心生成布局与碰撞同源、四边 32px 墙带、楼 / 车本体碰撞、入场避让区、Boss 冲刺撞障碍即停、预设出生点 ≥8、Boss 召唤合法点、红绿灯碰撞、桥 / 表现接入、autoplay 避障」；涉及文件：`client/Core/Roguelike/RoomLayout.cs`（新）、`RoguelikeRun.cs`、`client/CombatBridge.cs`、`client/main.gd`、`client/Core.Tests/{CollisionTests.cs(新),BossTests,RoguelikeRunTests,RoguelikeTestKit}`、`docs/design/{roguelike-core,combat-loop,roguelike-assets}.md`、`art/ART.md`、`version.json`；影响面：`rules_version` 2→3、StateHash 追加 `;obstacles=18:`（street）/`;obstacles=4:`（subway）、street 出生点每房 −3（仍 ≥8）、布局受影响房间（楼 c1_r1/c1_r2/c1_shop/c1_boss；车 c1_r1/c1_r2/c1_elite/c1_boss）、新增 `ObstacleKind.TrafficLight`（2 个红绿灯 street 固定障碍）、配置零改动；验证结论：Review 通过（P0/P1/P2=0，P3=7）；qa-scoped 10/10=100%、qa-full 11/11=100%、visual-qa 27/27，用户 2026-12-31 确认视觉定稿；G1–G12 通过；规模超限用户拍板接受并登记；§9 新增 Q-17 ~ Q-23（Review F-01 ~ F-07） |
| 本人 | 2026-12-31 | IT-007 收口（0.4.0 → 0.4.1）：迭代号 IT-007；内部版本 v0.1.0-dev.7；摘要「敌人 AI 避障寻路：核心 32 px 网格、24/48 双档 BFS 距离场、玩家跨格/进房重算、不可达退化直线追踪、NavTests」；涉及文件（`client/Core/Roguelike/NavGrid.cs`（新）、`RoguelikeRun.cs`、`client/Core.Tests/NavTests.cs`（新）、`BossTests.cs`、`CollisionTests.cs`、`docs/design/{roguelike-core,combat-loop}.md`、`version.json`）；影响面（`rules_version` 3→4、StateHash 不新增寻路字段但 IT-006 坐标轨迹基线断代按新口径重登、配置零改动、适用常规敌人/Boss 非冲刺/召唤小怪、Boss 冲刺与前摇不变、M0 `CombatLoop` 不变）；验证结论（Review 通过 P0/P1=0 P2=1 P3=6；qa-scoped 10/10=100%、qa-full 11/11=100%；视觉 QA 不触发；G1–G12 复核回执见 `.cache/evidence/IT-007/s7-gates.md`；规模超限用户 2026-12-31 拍板接受并登记）；§9 新增 Q-24 ~ Q-29 |
| 本人 | 2026-12-31 | 变更记录（IT-008，0.4.1 → 0.4.2）：仅同步引用口径——`pixel-art-xl` 授权无法确认已停用，换 `Qwen/Qwen-Image-2512`（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）重出 19 张现行素材（`art/ART.md` 3.7.0 §6.1）；§2 / §7 素材契约指向 `roguelike-assets.md` 1.1.0、`art/ART.md` 3.7.0，总数 482 → 476（删除 6 张旧固定名兼容别名，`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧）；§8.1 AC-A2 预期改 `total_476= 1`、AC-A8 改 `boss_128= 144`（改查 Boss 8 向帧）、§8.3 AC-IT6 `core_ver` 改 0.4.2；§9 Q-14 改已停用并替换；规则、数值、配置键与 schema 未改 |
| 本人 | 2026-12-31 | IT-008 收口（0.4.2 → 0.4.3）：迭代号 IT-008；内部版本 v0.1.0-dev.8；摘要「美术遗留与合规：`pixel-art-xl` 停用（授权无法确认）、Qwen-Image 2512 + 像素 LoRA 重出 19 张现行素材（技能 10 + buff 3 + 武器 3 + 地铁图块 3，图块由原画出方案）、删除 6 张旧固定名兼容别名与 `main.gd` 回退逻辑（`merchant_idle_01.png` 保留，总数 482 → 476）、脚本 Nit 8 项 + `check_art_colors.py` 固化、受击闪白查表缓存 + 减少每帧重复绘制、并行清单旧名断言同步」；涉及文件（`art/ART.md` 3.7.0、`docs/design/{roguelike-assets 1.1.0, roguelike-core 0.4.3, enemy-hurt 0.5.2, combat-loop 0.3.9}.md`、19 张素材 + `.import`、6 张别名 + `.import` 删除、`art/scripts/*.py`（含新 `check_art_colors.py`）、`client/main.gd`、`client/CombatBridge.cs`、`scheduler/spec/ac.manifest.json`、`scheduler/spec/ac/roguelike/combat.json`、`version.json`）；影响面（`rules_version` 保持 4、`shared/data/**` 与 schema 零改动、素材总数 476、`main.gd` 缺帧走纯色占位、`CombatBridge.cs` 查表 O(1)）；验证结论（Review 复审通过 P0/P1=0、P2×2、P3×7；qa-scoped 通过 12/12=100%、qa-full 未触发（未触及 §6.4 清单）；视觉录帧 20 帧通过断言、人工视觉确认未覆盖（待人工看截图）；性能基线见 `.cache/evidence/IT-008/perf.md`；G1–G12 通过）；§9 新增 Q-30 ~ Q-32 |
| 本人 | 2026-12-31 | 变更记录（IT-009，0.4.3 → 0.4.4）：仅同步引用口径——全部现行素材 455 张改 Qwen-Image 2512 出图 + 后处理（角色走 AI 定稿参考 + 脚本重调），§2 / §7 素材契约指向 `roguelike-assets.md` 2.0.0、`art/ART.md` 4.0.0，素材总数仍 476；§8.1 AC-A2 / AC-A4 预期改 `total_476= 1`（对应契约 2.0.0）；§9 Q-31 改已处置（地铁图块重出、降噪阈值 T3/T4/T5/T6-B、`floor_02` 保留）；规则、数值、配置键与 schema 未改 |
| 本人 | 2027-01-01 | IT-009 收口（0.4.3 → 0.4.4）：迭代号 IT-009；内部版本 v0.1.0-dev.9；摘要「全部 452 张现行程序化素材改 Qwen-Image 2512 出图 + 后处理（角色走定稿参考 + 脚本重调）+ 地铁图块 5 张重出降噪」；涉及文件（`art/scripts/` 新增 `art_checks.py` / `art_postprocess.py` / `build_*_qwen.py`，改 `check_art_metrics.py` / `draw_actors.py` / `draw_merchant.py`，12 个旧脚本历史标注、`client/Art/Sprites/**` 452 张 + 3 张地铁重出、`art/ART.md` 4.0.0、`docs/design/roguelike-assets.md` 2.0.0、`docs/design/roguelike-core.md` 0.4.4）；影响面（全部视觉素材与素材验收检查；规则 / 数值 / 碰撞不变）；验证结论（Review 通过 P0/P1=0、P2=2、P3=9；qa-scoped 通过 10/10；视觉录帧断言全过、人工视觉未确认；G1–G12 通过）；遗留登记见 `roguelike-assets.md` §13 Q-19 ~ Q-22 |
| 本人 | 2027-01-01 | IT-010 收口（0.4.4 → 0.4.5）：迭代号 IT-010；内部版本 v0.1.0-dev.10；摘要「画面微调四组（组 1 角色亮度层次、组 2 跨图风格统一、组 3 主角朝向与动画节奏、组 6 车辆俯视 12 张）」；涉及文件（`art/scripts/` 改 7 个脚本：`draw_actors.py` / `draw_merchant.py` / `build_tiles_subway_qwen.py` / `build_scene_street_qwen.py` / `build_doors_qwen.py` / `build_props_street_qwen.py` / `art_postprocess.py`；`client/Art/Sprites/**` 变更 159 张（Player 48 / Enemies 216 / Boss 144 / merchant 4 / Doors 4 / Props 18 / Scenes 1 / Tiles 3）；`art/ART.md` 4.1.0、`docs/design/roguelike-assets.md` 2.1.0、`docs/design/roguelike-core.md` 0.4.5；证据 `.cache/evidence/IT-010/` 与 `docs/evidence/art/IT-010-b1.md`）；影响面（全部视觉素材与素材验收检查；规则 / 数值 / 碰撞 / `rules_version` 4 不变；`shared/data/**` 零改动；素材总数仍 476）；验证结论（Review 复审通过 P0/P1=0、P2=2 已处理、P3=5 登记；qa-scoped 通过 10/10；qa-full 不触发（未触及 §6.4 清单）；录帧 20 帧 1152×648 断言全过、人工视觉未覆盖）；组 4 界面与图标、组 5 检查脚本与文档欠账已按用户 2027-01-01 拆版拍板移至 IT-011；遗留登记见 `roguelike-assets.md` §13 Q-32 ~ Q-39 |
| 本人 | 2027-01-01 | IT-011 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-011；内部版本 v0.1.0-dev.11；摘要「组 4 界面与图标统一（2 张界面面底色 `#1d2836` 88.8% / 94.3%、13 张图标亮度 42.93–79.92 与霓虹 12.5–37.9%（9 改 4 已达标未改）、`weapon_smg_hand` 亮度 13.77 / opaque 109）+ 组 5 检查脚本与文档欠账（`art_checks.py` 65 锁定字段 + `all_ok= 1`、`prop_anchor_ok` 严格 bbox、`check_art_metrics.py` 实测化（实测墙 24.51 / 阈值 24.91 / 412 帧 / 最小 25.75）、三脚本头 4.1.0、`.gitignore` 增 `__pycache__/` 与 `*.pyc`、`roguelike-assets.md` §13 Q-15 / Q-18 / Q-19 / Q-22 关闭）」；涉及文件（`art/scripts/` 改 `build_ui_qwen.py` / `build_weapon_hands_qwen.py` / `art_checks.py` / `check_art_metrics.py` / `check_art_colors.py`，新增 `tweak_icons.py`；`.gitignore`；12 张 PNG 变化（目标 16 张中 4 张已达标字节未变）；`art/ART.md` 4.1.1、`docs/design/roguelike-assets.md` 2.1.1、`docs/design/roguelike-core.md` §10 本行；证据 `.cache/evidence/IT-011/`、`docs/evidence/art/IT-011-b1.md`、`.cache/shots/IT-011/` 20 帧）；影响面（仅组 4 素材与素材检查脚本；玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` / `client/main.gd` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476）；规模三数 **7 文件 / 1347 有效行 / 2 模块**，资产 12 张 PNG（超 2× 试运行阈值，用户 2027-01-01 拍板「接受并登记」）；验证结论（Review 通过 P0/P1 = 0，P2 F-01 已修、F-02 已修并复审确认，P3 6 项登记；qa-scoped 通过 10/10；qa-full 不触发（未触及 §6.4 清单）；门禁 G1–G12 通过；录帧 20 帧 1152×648 断言全过；人工视觉未覆盖（待用户看截图），不阻塞收口、阻塞发布） |
| 本人 | 2027-01-01 | IT-012 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-012；内部版本 v0.1.0-dev.12；摘要「人工视觉复看与待确认项处置：用户 4 题拍板 + 设计闸门 3 题；图标框底 `#1d2836` 渲染层、smg 重做（16×16、opaque 100 / 亮度 15.43 / 9 色 / `cyan_px= 14` 含 `#0090a8`）、门开口 `(17, 46)` 与同框率 84.3% / 84.5%（`SAME_MIN` 0.840）、楼 6 张原色 + 正俯视重画（亮度 7.94–12.33 / `sym_tb` 0.918–1.000）、地铁 5 张正俯视重画（32×32、噪点 ≤ 1.39%）、街景连续霓虹去散点（霓虹 2.51% / 孤立霓虹簇 0）；Q-30 / Q-32 / Q-34 / Q-35 / Q-37 关闭，Q-33 / Q-36 通过关闭」；涉及文件（代码 8：`client/main.gd`、`art/scripts/` 7 个脚本；素材 15 张 PNG：`weapon_smg_hand` 1、门 open 2、楼 6、地铁 5、`Scenes/scene_street_01` 1；文档 2：`art/ART.md` 4.2.1、`docs/design/roguelike-assets.md` 2.2.1；新增证据 `docs/evidence/art/IT-012-b1.md`；`version.json`；交接 `docs/handoff/IT-012-review-followup.md`）；影响面（仅画面表现与检查断言；玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476）；规模三数 **8 文件 / 434 有效行 / 2 模块**，资产 15 张 PNG（超试运行阈值 400 行、未超 2×，S5 审查确认接受不拆版本）；验证结论（Review 通过 P0/P1/P2 = 0、P3 = 4 登记；qa-scoped 通过 10/10；三脚本 exit 0 `all_ok= 1`；独立复算 `audit_ok= 1`；`--import` 476→476；`--autoplay` 两次 md5 一致；录帧 20 帧 1152×648 断言全过；人工视觉 4 项未覆盖（待用户看截图），不阻塞收口、阻塞发布） |
| 本人 | 2027-01-02 | IT-013 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-013；内部版本 v0.1.0-dev.13；摘要「街景霓虹改真实街边招牌式分布 + 楼 6 张 / 车 12 张（含左向 6 张）去右下硬阴影（画布不变、阴影区透明留白）+ 检查脚本与文档口径同步」；涉及文件（`art/scripts/` 改 4 个脚本：`build_scene_street_qwen.py` / `art_checks.py` / `build_props_street_qwen.py` / `art_postprocess.py`；素材 19 张 PNG：`Scenes/scene_street_01.png` 1 + `Props/prop_street_building_01..06.png` 6 + `Props/prop_street_car_01..06(.png/_left.png)` 12；文档 2：`art/ART.md` 4.3.0、`docs/design/roguelike-assets.md` 2.3.0；`version.json`；证据 `.cache/evidence/IT-013/{s4-a,s4-b,s4-c,s4-d}.md`、`.cache/shots/IT-013/` 20 帧）；影响面（仅街景与道具素材、素材检查脚本与断言；玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` / `client/main.gd` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476、`*.import` 零改动）；验证结论（Review 通过 P0/P1 = 0、P2 = 2 已登记为 `roguelike-assets.md` §13 Q-41 / Q-42、P3 = 4 登记；qa-scoped 通过 10/10；三脚本 exit 0 `all_ok= 1`；`art_checks.py` 实测街景亮度 12.15 / 饱和 0.580 / 霓虹 0.88% / 簇 79 / 单簇 4–400 px / 孤立簇 0；18 张道具留白区 opaque=0、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`prop_overlap_ok= 12`、`car_invariants_ok= 12`；headless exit 0 零报错；autoplay 两次一致；录帧 20 帧 1152×648 断言全过；人工视觉未覆盖（待用户看截图），不阻塞收口、阻塞发布） |

| 本人 | 2027-01-02 | IT-014 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-014；内部版本 v0.1.0-dev.14；摘要「画面微调第三轮：楼 01/04 去屋顶暗环 + 6 栋统一自然投影；街景删 4 根粗蓝条保留灯箱改 4 组成组方形橱窗灯；7 张偏暗图标提亮」；涉及文件（`art/scripts/` 改 4 个脚本：`build_props_street_qwen.py` / `build_scene_street_qwen.py` / `tweak_icons.py` / `art_checks.py`；素材 14 张 PNG：`Props/prop_street_building_01..06.png` 6 + `Scenes/scene_street_01.png` 1 + 图标 7（`skill_pierce` / `skill_damage_percent` / `skill_armor` / `skill_fire_rate_percent` + `buff_armor` / `buff_max_hp` / `buff_move_speed_percent`）；文档 2：`art/ART.md` 4.4.0、`docs/design/roguelike-assets.md` 2.4.0；`version.json`；证据 `.cache/evidence/IT-014/{s4-a,s4-b,s4-c,s4-d,s4-e,s5-fix,s5-fix-doc,s5-fix-verify,qa-scoped}.md`、`.cache/shots/IT-014/` 20 帧）；影响面（仅楼 / 街景 / 图标素材与素材检查脚本、断言；玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` / `client/main.gd` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476、`*.import` 零改动）；验证结论（Review 通过 P0/P1 = 0，P2 = 3（F1 底墙 2 组下移 1 px 避开 `y=512` 描边线 + 几何白名单收紧、F2 楼投影形状断言、F3 门禁常量负例）已由 S5-FIX 修正并复验，P3 = 5（F4–F8）登记为 `roguelike-assets.md` §13 Q-44；qa-scoped 通过 10/10；三脚本 exit 0 `all_ok= 1`；`art_checks.py` 实测楼 `prop_shadow_ok= 6`（6 栋 `shadow_shape= 1` / `shape_diff= 0`）/ `prop_roof_ok= 2`（01 / 04 四边 1 px 亮度均值 16.73 / 12.09）/ `prop_body_baseline_ok= 4` / `prop_anchor_ok= 18` / `prop_car_margin_ok= 12`；街景 neon_px 4591 / 占比 0.886% / 簇 79 / 单簇 4–400 px / 孤立 0 / 亮度 12.21 / 饱和 0.580 / 网格比 1.371 / 4 组坐标 `(68,4)` / `(616,4)` / `(224,513)` / `(584,513)` / 灯箱 `(353,60,25,16)` 保留；图标 7 张亮度 68.20–76.05、`lum<25` 占比 0.0–8.6%、`icon_bright_ok= 1`；headless exit 0 零报错；autoplay 两次日志 md5 一致；录帧 20 帧 1152×648 断言全过；门禁 G1–G12 回执见 `.cache/evidence/IT-014/`；人工视觉未覆盖（待用户看截图），不阻塞收口、阻塞发布） |

| 本人 | 2027-01-02 | IT-015 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-015；内部版本 v0.1.0-dev.15；摘要「检查脚本 P3 清理（L-1～L-9、L-12 共 10 条）+ 新增 `art/scripts/art_selftest.py` 反向验证（T0–T6）+ 01 / 04 楼本体 md5 基线锁定 + `art-selftest` 以 observe 登记门禁」；涉及文件（`art/scripts/{art_checks,build_props_street_qwen,build_scene_street_qwen,art_selftest}.py`、`scripts/gate-checks.json`、`art/ART.md` 4.6.0、`docs/design/roguelike-assets.md` 2.6.0（含外来 4.5.0 / 2.5.0 出图路线改动，用户确认随本次提交））；影响面（美术检查脚本与门禁登记；素材 PNG 与玩法零改动）；验证结论（Review 通过 P0 = 0 / P1 = 0，P2 = 1 登记为 `roguelike-assets.md` §13 Q-45；qa-scoped 通过 9/9；`art_selftest.py` 6/6；门禁 G1–G12 通过） |

| 本人 | 2027-01-02 | IT-016 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-016；内部版本 v0.1.0-dev.16；摘要「amr/nano-banana-3 原画样片试点：第一章街景概念图 + 主角 / 3 个常规敌人 / Boss 共 6 张 AI 像素版样片（主角=人类幸存者、敌人=僵尸），对比版 ai_pixel/ 6 张定稿、postprocess_pixel/ 5 张工具像素化未选用」；涉及文件（新增 `docs/evidence/art/IT-016-yangpian/`（根目录 6 张 JPG + `ai_pixel/` 6 张 + `postprocess_pixel/` 5 张 + `selection.json`）、`docs/evidence/art/IT-016-b1.md`；文档 `art/ART.md` 4.7.0（§6.3 样片口径）、`docs/design/roguelike-assets.md` 2.7.0（§13 Q-46 新增）、`docs/design/roguelike-core.md` §10 本行；`version.json`；交接 `docs/handoff/IT-016-nano-banana-samples.md` + 索引 `docs/handoff/README.md`）；影响面（仅样片证据与文档口径登记；游戏内素材 / 玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` / `client/main.gd` / `art/scripts/**` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476、`*.import` 零改动）；验证结论（Review 首轮需修复 → 修复 3 条 P2 → 复审通过 P0 = 0 / P1 = 0 / P2 = 0 / P3 = 2；qa-scoped 通过 12/12、未覆盖 1 项 = 人工视觉项（用户 2027-01-02 已逐轮看图确认）；`art_checks.py` exit 0 `all_ok= 1`；headless exit 0 零 `SCRIPT ERROR`；门禁 G1–G12 通过） |

| 本人 | 2027-01-02 | 变更记录（IT-018 S2 设计，0.4.5 → 0.5.0）：全游戏 4 向 + 主角单手 / 双手两套帧 + 武器 `hold` 字段口径同步——§2 依赖表同步 `roguelike.json` `version` 2→3（`weapons[].hold`）与 `roguelike-assets.md` 3.0.0（296 张）；§4.8 武器定义增 `hold` 字段与链路（`RoguelikeWeaponConfig.Hold` / `CombatBridge.WeaponHold` / `ValidateWeapons` 校验 / `RoguelikeConfigTests` 断言 `Version == 3`）；§6.1 增 `weapons[].hold` 行与 `version` 2→3；§6.3 增 IT-018 递增与 schema `hold` 行；§6.4 增 `hold` 约束；§6.5 / `rules_version` 注明保持 4；§7 素材清单改 4 向 / 主角两套 / 296 张（动画 228、含商人 232）；§8.1 AC-A2 / AC-A4 改 `total_296= 1`、AC-A8 改 `boss_128= 72`、新增 AC-IT18-1；§9 新增 Q-33 与 `### Open`；`rules_version` 保持 4、玩法 / 数值 / 随机规则未改；历史 IT 条目未改写 |
| 本人 | 2027-01-02 | IT-017 收口（本文件版本保持 0.4.5，仅 §10 追加本行）：迭代号 IT-017；内部版本 v0.1.0-dev.17；摘要「路线④ AI 直出帧管线（`build_actor_frames.py`）+ 主角 8 向 48 帧 AI 直出打样 + 两项美术检测（像素检测 `pixel_ok=` / 主角方向动作一致性 `action_consistency_ok=`）+ 阈值校准；其余角色帧回退 S3 基线；4 向改造 + 主角单手/双手两套帧 + 全角色批量拆 IT-018」；涉及文件（新增 `art/scripts/build_actor_frames.py`、`docs/evidence/art/IT-017-yangpian/`（8 张主角源图 + `selection.json`）、`docs/evidence/art/IT-017-b1.md`；改 `art/scripts/{art_checks,check_art_metrics,art_selftest}.py`、`client/Art/Sprites/Player/*.png` 48 帧、`art/ART.md` 4.9.0、`docs/design/roguelike-assets.md` 2.9.0（Q-48、Q-49）、`docs/design/roguelike-core.md` §10 本行、`version.json`；交接 `docs/handoff/IT-017-actor-restyle.md` + 索引）；影响面（仅主角素材、美术检查脚本与文档口径；玩法 / 数值 / 配置 / `client/Core/**` / `shared/data/**` / `client/main.gd` 零改动，`rules_version` 保持 4、`protocol_version` 保持 0.1.0、素材总数仍 476、`enemy_boss_c2` 72 帧不变）；验证结论（Review 首轮需修复 P2=1 → 修 F1+F2/F3/F4/F7/F8 → 复审通过 P0/P1/P2=0、P3=2；qa-scoped 首轮有条件通过 → 补 `merchant_ok` 打印 → 复判通过 10/10（未覆盖 1 项=人工观感）；`art_checks.py` exit 0 `all_ok= 1`（`pixel_ok= 412`、`action_consistency_ok= 8`、`shadow_ok= 412`、`pivot_ok= 412`、`merchant_ok= 4`）；四脚本 exit 0；headless exit 0 零 `SCRIPT ERROR`；门禁 G1–G12 通过） |

| 本人 | 2027-01-02 | 状态同步（IT-018 S4 已落盘，版本保持 0.5.0）：§2 配置表 `hold` 链路与 §6.1 武器定义补 S4 落盘实测（模型 / 校验 / bridge / schema / `roguelike.json` `version`=3；`dotnet test` 107 通过 / 0 失败；`schema_ok= 1`）；§7 素材清单落盘状态与实测确认（Player 48 / Enemies 108 / Boss 72 / 商人 4、总 png 296、斜向残留 0、PNG 与 `.import` 配对）；§8.1 AC-IT18-1 补实测值；`### Open` O-1～O-4 已回填；规则、数值、配置键与 `rules_version`（保持 4）未改；历史 IT 条目未改写 |

| 本人 | 2027-01-02 | IT-018 收口（本文件版本保持 0.5.0，仅 §10 追加本行）：迭代号 IT-018；内部版本 v0.1.0-dev.18；摘要「全游戏 4 向（n/e/s/w）+ 主角单手/双手两套帧（48 帧）+ 第二关 Boss 新出 4 张 AI 源图纳入管线 + 武器 `hold` 字段（pistol=one、smg/shotgun=two，`version` 2→3，经配置模型/bridge/校验/测试）+ 敌人朝向缓冲平滑（150 ms）+ 阈值重校准；素材总数 296」；涉及文件（`art/scripts/{art_checks,build_actor_frames,check_art_metrics}.py`、`client/main.gd`、`client/Core/Roguelike/{RoguelikeConfigModels,RoguelikeConfig}.cs`、`client/CombatBridge.cs`、`client/Core.Tests/RoguelikeConfigTests.cs`、`shared/data/{roguelike.json,roguelike.schema.json}`、`client/Art/Sprites/{Player,Enemies,Boss}/*`、5 篇设计文档、`docs/evidence/art/IT-018-frames/`、`docs/evidence/art/IT-018-b1.md`、`version.json`；交接 `docs/handoff/IT-018-directions-two-hold.md` + 索引）；影响面（全部角色帧与素材验收检查、`shared/data` 武器配置 `hold` 与 `version` 3、`client/Core` 配置模型与校验、`CombatBridge.WeaponHold`、`client/main.gd` 表现层 4 向/hold/敌人平滑；玩法结算 / 数值 / 随机 / 碰撞不变，`rules_version` 保持 4、`protocol_version` 保持 0.1.0）；验证结论（Review 通过 P0/P1=0、P2=1 已修、P3=7 处置；qa-scoped 通过 10/10（未覆盖 1 项=人工观感）；`art_checks.py` exit 0 `all_ok= 1`（`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`、`merchant_ok= 4`）；`build_actor_frames --actor all --verify` PASS 232；`dotnet test` 107 通过 0 失败；`schema_ok= 1`；headless exit 0 零报错；门禁 G1–G12 通过） |
