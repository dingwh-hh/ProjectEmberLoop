# roguelike-core（肉鸽核心玩法）

状态：已评审
负责人：本人
范围：俯视角 2D 肉鸽射击玩法的核心循环、房间制关卡与 Chapter 结构、经验 / 升级 / 三选一技能、技能池、地面 buff 点、金币与商人（买武器 / 升级武器）、武器、失败与重开；数值均为 AI 初值，可调；不含美术资源、界面与服务端联机
关联配置：shared/data/roguelike.json
关联 proto：无
版本：0.2.0

## 1. 需求摘要

| 项 | 内容 |
|---|---|
| 需求名 | roguelike-core |
| 一句话玩法 | 俯视角 2D 射击肉鸽：人类主角进入房间清空僵尸 → 门开启 → 进入下一间；击杀获得经验与金币，经验满则升级并从 3 个技能中选 1 个；地面固定点位提供血量 / 护甲 / 移速 buff；在固定商人处用金币买武器或升级武器；走完全部 Chapter 的房间即通关，生命归零则本局失败并可重开 |
| 触发条件 | 开局进入第 1 章第 1 间房 |
| 输入 | `shared/data/roguelike.json` 全部配置键（见第 6 章）；敌人基础数值、地图尺寸与玩家基础属性引用 `shared/data/combat.json`（`enemies[]`、`map.width`、`map.height`、`player.maxHp`、`player.moveSpeed`、`player.contactRadius`） |
| 输出 | 局内状态变化（经验、等级、技能、金币、buff、武器等级、房间进度）；结束结果（通关 / 失败）；事件（升级、三选一、拾取、购买、武器升级、清房、入门、章节完成、通关、死亡） |
| 涉及服务端接口 | 无（服务器不跑战斗，按交接文档 §9 第 7 条口径；4 个接口不变） |
| 不做项 | 见 8.2 |

## 2. 实现依赖

| 依赖 | 内容 | 说明 |
|---|---|---|
| `docs/design/combat-loop.md` | 固定步长 tick（20 ms）、玩家移动（方向键 / WASD）、自动瞄准开火、子弹飞行、敌人接触伤害与冷却、结束判定、日志 | 房间内战斗沿用其规则；本玩法把整局结束判定替换为房间清怪 / 通关 / 失败判定（见 4.2、4.9）；不使用 `combat.json` 的 `run.durationMs`、`run.killTarget`、`run.spawnIntervalMs`（分别由房间清空、`enemyCount`、`rooms[].spawnIntervalMs` 取代） |
| `docs/design/enemy-hurt.md` | 命中扣血、闪白、击退、死亡 | 原样复用，不改规则 |
| `shared/data/combat.json` | `enemies[]` 基础生命 / 速度 / 接触伤害 / 冷却；`map.width`、`map.height`；`player.maxHp`、`player.moveSpeed`、`player.contactRadius` | 只读取，不改动；房间倍率叠加在基础数值上（见 4.2） |
| `shared/data/roguelike.json` + `shared/data/roguelike.schema.json` | chapter / room / skill / buff / merchant / weapon / enemyRewards / run 配置 | 本设计新增的唯一配置；所有可调参数见第 6 章 |
| 美术素材 | 按 `art/ART.md` 写实风规格与 `docs/design/roguelike-assets.md` 契约已落盘 20 张（含 3 张僵尸受击帧） | 素材清单见第 7 章 |

## 3. 状态与数据

### 3.1 单局状态

| 状态 | 进入条件 | 行为 | 离开 |
|---|---|---|---|
| 进行中 | 开局 / 重开 | 按房间推进主流程（第 4 章）；接受玩家移动与交互输入 | 通关或玩家生命 ≤ 0 → 结束 |
| 结束（通关） | 走完最后一个 Chapter 的最后一间房出口 | 停止推进，记录结果 | 可重开 |
| 结束（失败） | 玩家生命 ≤ 0 | 停止推进，记录结果 | 可重开 |

### 3.2 局内数据

| 数据 | 初值 | 变化来源 | 上下限 / 约束 |
|---|---|---|---|
| 章节与房间进度 | `chapters[0]` 的 `roomIds[0]` | 清房并走出口 → 下一间；章末 → 下一章第 1 间 | 按 `chapters[].roomIds` 顺序，只前进不回退 |
| 生命 | `player.maxHp`（`combat.json`） | 受击扣减（扣护甲后）；`maxHp` 效果提升并回复等量；`lifeOnKill` 击杀回复 | 0 到当前最大生命；下限 0，不出负血 |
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

- 局内所有数据在重开时按 `run` 与 `chapters[0]` 重新初始化（见 4.9）。
- 敌人基础数值与玩家基础属性唯一来源为 `shared/data/combat.json`；本玩法只在其上叠加 `roguelike.json` 的倍率与修正。

## 4. 玩法规则（主流程）

### 4.1 核心循环

```text
开局 → 进入 Chapter 1 第 1 间房
  → 房间内战斗：清空本房间全部敌人（battle / elite）或直接与商人交互（shop）
  → 房间清空 → 出口门开启 → 玩家走到出口 → 进入下一间
  → 本章最后一间走出口 → 下一 Chapter 第 1 间
  → 全部 Chapter 走完 → 通关
穿插在循环中：击杀 → 经验 → 升级 → 三选一技能；击杀 → 金币 → 商店买 / 升级武器；地面固定点位拾取 buff
```

- RG-1：一局从 `chapters` 第 1 章的第 1 间房开始，按 `chapters` 数组顺序推进，不跳章、不回退。
- RG-2：进入房间即触发该房间内容：`battle` / `elite` 按 4.2 刷怪；`shop` 不刷怪（见 4.7）。
- RG-3：`battle` / `elite` 房间的全部敌人死亡即房间清空，出口门开启；`shop` 房间门默认开启。
- RG-4：门开启后，玩家中心与 `rooms[].exit` 坐标距离 ≤ `run.doorRadius` 即进入下一间；走完最后一个 Chapter 最后一间房的出口即通关（见 4.9）。

### 4.2 Chapter 与房间制关卡

- Chapter 与关卡序列：`chapters[]` 按数组顺序串联；每个 Chapter 的关卡 = `chapters[].roomIds` 的顺序列表（引用 `rooms[].id`），长度即该 Chapter 的关卡数，可任意配置（schema 约束 1–20 间）。初值：Chapter 1 为 4 关，Chapter 2 为 5 关。
- 房间类型 `rooms[].type`：

| 类型 | 内容 | 刷怪 | 门 |
|---|---|---|---|
| `battle` 普通战 | 按 `enemyPool` 轮换刷 `enemyCount` 只敌人 | 是 | 清空后开启 |
| `elite` 精英战 | 同 `battle`，但房间倍率更高（由配置决定） | 是 | 清空后开启 |
| `shop` 商店房 | 不刷怪，出现固定商人（见 4.7） | 否（`enemyCount` 必须为 0、`enemyPool` 必须为空） | 进入即开启 |

- 房间难度倍率（逐房间可配）：
  - 敌人生命 = `combat.json` 的 `enemies[].maxHp` × `rooms[].enemyHpPercent` / 100，向下取整，最低 1。
  - 接触伤害 = `enemies[].contactDamage` × `rooms[].enemyDamagePercent` / 100，向下取整，最低 0。
  - 移动速度 = `enemies[].speed` × `rooms[].enemySpeedPercent` / 100，向下取整，最低 1。
  - 受击闪白与接触伤害冷却沿用 `combat.json` 的 `enemies[].hitFlashMs`、`enemies[].contactCooldownMs`。
- 刷怪规则（沿用 `combat-loop.md` 的刷新方式）：进入房间时场上 0 只敌人；每 `rooms[].spawnIntervalMs` 在房间边缘随机点刷出 1 只，种类按 `enemyPool` 数组顺序轮换；累计刷出 `enemyCount` 只后不再刷；全部被击杀即房间清空。
- 地图尺寸与玩家活动范围沿用 `combat.json` 的 `map.width` × `map.height`；每间房独立开始战斗：进入新房间时玩家位于房间中心（`map.width` / 2、`map.height` / 2），场上无残留敌人与子弹。
- 房间清空后不再刷怪；未清空时门不开启（见 RG-3）。

### 4.3 战斗与击杀结算

- 玩家移动、自动开火、子弹飞行、接触伤害、受击与死亡表现沿用 `combat-loop.md` 与 `enemy-hurt.md`；武器数值取「当前武器当前等级」（见 4.8），并叠加技能与 buff 修正（见 4.4）。
- 击杀敌人立即结算奖励：经验 = `enemyRewards[].xp` × (100 + Σ `xpGainPercent`) / 100，向下取整；金币 = `enemyRewards[].gold` × (100 + Σ `goldGainPercent`) / 100，向下取整。
- 击杀回血：技能 `lifeOnKill` 层数 > 0 时，每击杀 1 个敌人回复 Σ 层数 × `value` 点生命，不超过最大生命。
- 击杀使经验达到阈值 → 触发升级（见 4.4）。

### 4.4 经验、升级与三选一技能

- RG-5：从等级 L 升到 L+1 所需经验 = `run.levelUpBaseXp + (L − 1) × run.levelUpXpStep`。
- RG-6：经验 ≥ 阈值 → 等级 +1 并扣除该阈值经验，剩余经验保留；若仍 ≥ 新等级阈值则继续升级（连续升级依次处理）；达到 `run.maxLevel` 后不再累积经验、不再升级。
- RG-7（三选一）：每升 1 级弹出一次三选一技能界面，界面打开期间时间冻结（敌人移动、开火冷却、刷怪计时全部暂停）。从可入池技能（层数 < `skills[].maxStacks`）中等概率不重复抽 `run.levelUpChoiceCount` 个（初值 3，即固定三选一）；玩家选 1 个 → 该技能层数 +1 → 关闭界面恢复。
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

- RG-14（失败）：玩家生命 ≤ 0 → 本局立即失败，停止推进与输入（死亡优先于清房 / 通关判定，见第 5 章）。
- RG-15（通关）：走完最后一个 Chapter 最后一间房的出口 → 本局通关，停止推进。
- RG-16（重开）：失败或通关后可选择重开，新开一局并按 3.2 初值重置全部局内数据——等级 1、经验 0、金币 `run.startingGold`、技能清空、buff 清空、武器 = `run.startingWeaponId` 等级 1、进度回 `chapters[0].roomIds[0]`。
- 无局外成长：不保留任何跨局数值、解锁与存档（见 8.2）。

## 5. 异常流程

| 编号 | 场景 | 处理 |
|---|---|---|
| EX-1 | 升级时可入池技能（未满层）不足 3 个 | 展示全部可用技能（1–2 个）；可用技能为 0 个时跳过选择，仅等级 +1 |
| EX-2 | 一次结算使经验跨越多级 | 连续升级：每级各弹出一次三选一，按升级顺序逐个处理；阈值按新等级重新计算；只处理到 `run.maxLevel` 为止 |
| EX-3 | 三选一或商人界面打开时战斗仍在进行 | 界面打开期间时间冻结（敌人移动、开火冷却、刷怪计时暂停）；关闭界面后恢复 |
| EX-4 | 达到 `run.maxLevel` 后继续击杀 | 不再累积经验、不触发升级；金币照常获得 |
| EX-5 | 金币不足以购买武器或升级武器 | 交易不可用、不扣费、数值不变 |
| EX-6 | 当前武器已满级再点升级 | 不可升级、不扣费 |
| EX-7 | 购买已当前持有的武器 | 不可购买、不扣费 |
| EX-8 | buff 层数已达 `maxStacks` 后拾取同 buff 点位 | 层数不增（不生效），点位仍消失 |
| EX-9 | 玩家生命 ≤ 0 的同一时刻击杀最后一个敌人 / 走出口 | 死亡优先：判失败（不再判清房 / 通关） |
| EX-10 | 门未开启时触碰 `exit` 坐标 | 不进入下一间（门仅在房间清空后开启；`shop` 房默认开启） |
| EX-11 | 房间配置不合法（`battle` / `elite` 的 `enemyPool` 为空或 `enemyCount` 为 0；`shop` 的 `enemyCount` 大于 0 或 `enemyPool` 非空） | schema 校验拦截，配置无法通过校验；不进入游戏 |
| EX-12 | 配置引用缺失（`roomIds` 指向不存在的 `room.id`、`buffPoints[].buffId` 未定义、`startingWeaponId` / `merchant.stock[]` 指向不存在的 `weapon.id`、`enemyPool[]` 指向未定义敌人） | 启动前引用校验失败，不进入游戏，报出缺失的引用 id |
| EX-13 | 同一房间 `buffPoints` 重复（同坐标或同 buff 重复） | 不拦截：按数组顺序各点位独立生效，重复点位共存 |
| EX-14 | 失败 / 通关后重开 | 按 4.9 重置全部局内数据，从 `chapters[0].roomIds[0]` 开始 |
| EX-15 | 房间清空后玩家不走向出口（原地停留） | 无时间限制：门保持开启，等待玩家走向出口（不做超时判负） |

## 6. 数值与配置（配置与边界）

- 配置唯一来源：`shared/data/roguelike.json`；约束定义：`shared/data/roguelike.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改 `shared/data/roguelike.json`，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改 `shared/data/roguelike.json`。

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `version` | 配置版本 | — | 整数 ≥1 | 契约 |
| `run.startingWeaponId` | 起始武器 id | — | 匹配 `^weapon\.[a-z0-9_]+$` | AI 初值，可调 |
| `run.startingGold` | 初始金币 | 金币 | 0–9999 | AI 初值，可调 |
| `run.maxLevel` | 玩家等级上限 | 级 | 1–99 | AI 初值，可调 |
| `run.levelUpBaseXp` | 1→2 级所需经验 | 点 | 1–9999 | AI 初值，可调 |
| `run.levelUpXpStep` | 每级经验增量（阈值 = base + (L−1)×step） | 点 | 0–9999 | AI 初值，可调 |
| `run.levelUpChoiceCount` | 每次升级技能选项数（固定三选一 = 3） | 个 | 1–5 | AI 初值，可调 |
| `run.buffPickupRadius` | buff 拾取半径 | px | 1–999 | AI 初值，可调 |
| `run.doorRadius` | 出口触发半径 | px | 1–999 | AI 初值，可调 |
| `enemyRewards[].id` | 敌人 id（对应 `combat.json` 的 `enemies[].id`） | — | 枚举 `enemy.a`–`enemy.c` | AI 初值，可调 |
| `enemyRewards[].xp` | 击杀经验 | 点 | 1–9999 | AI 初值，可调 |
| `enemyRewards[].gold` | 击杀金币 | 金币 | 0–9999 | AI 初值，可调 |
| `chapters[].id` | 章节 id | — | 匹配 `^chapter\.[a-z0-9_]+$` | AI 初值，可调 |
| `chapters[].name` | 章节显示名 | — | 字符串 1–60 字 | AI 初值，可调 |
| `chapters[].roomIds` | 章节关卡序列（引用 `rooms[].id`，长度即关卡数） | — | 字符串数组 1–20 项 | AI 初值，可调 |
| `rooms[].id` | 房间 id | — | 匹配 `^room\.[a-z0-9_]+$` | AI 初值，可调 |
| `rooms[].type` | 房间类型 | — | 枚举 `battle` / `elite` / `shop` | AI 初值，可调 |
| `rooms[].enemyPool` | 敌人池 | — | 数组 0–3 项，每项 `enemy.a`–`enemy.c`；`battle` / `elite` 至少 1 项，`shop` 必须为空 | AI 初值，可调 |
| `rooms[].enemyCount` | 本房间敌人总数 | 只 | 0–99；`battle` / `elite` 为 1–99，`shop` 必须为 0 | AI 初值，可调 |
| `rooms[].spawnIntervalMs` | 刷怪间隔 | 毫秒 | 100–60000 | AI 初值，可调 |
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

- 跨字段约束（schema 无法表达，由启动前引用校验保证，见 EX-12）：
  - 唯一性：`chapters[].id`、`rooms[].id`、`skills[].id`、`buffs[].id`、`weapons[].id`、`enemyRewards[].id` 各自不重复。
  - `weapons[].upgradeCosts` 长度 = `weapons[].levels` 长度 − 1。
  - `run.startingWeaponId` 与 `merchant.stock` 的每一项都必须在 `weapons[].id` 中；`chapters[].roomIds` 每一项在 `rooms[].id` 中；`buffPoints[].buffId` 在 `buffs[].id` 中。
- 初值现状：初值见 `shared/data/roguelike.json`（AI 初值，可调）。

## 7. 素材清单

素材按 `art/ART.md` 写实风规格（写实恐怖、俯视 8 向、无像素风）出图；素材名、路径、画布尺寸、视角与命名以 `docs/design/roguelike-assets.md` 为唯一契约。首批已落盘 20 张（`client/Art/Sprites/`，均带配对 `.import`）：技能图标 10 张（占位图）、buff 图标 3 张（占位图）、商人 1 张（写实风出图）、武器贴图 3 张（占位图）、敌人受击帧 3 张（`enemy_a_hit_01` / `enemy_b_hit_01` / `enemy_c_hit_01`，写实风出图，512 × 512 RGBA 透明底）。占位图替换为成品时文件名、路径、画布尺寸不变；画布、视角与提示词关键词以 `art/ART.md` 为准。

| 资产名 | 类别 | 数量 | 画布（px） | 视角 | 命名 | 提示词关键词 | 优先级 |
|---|---|---|---|---|---|---|---|
| 技能图标（`skill_<effect>`） | 图标 | 10 张 | 128 × 128 | 正面图标 | `skill_<effect>.png` | 见 `art/ART.md` §6 出图规范 | 首批已落盘（占位） |
| buff 图标（`buff_<effect>`） | 图标 | 3 张 | 128 × 128 | 正面图标 | `buff_<effect>.png` | 见 `art/ART.md` §6 出图规范 | 首批已落盘（占位） |
| `merchant_idle_01` | 商人 | 1 张 | 512 × 512 | 俯视（8 向，默认朝 S） | `merchant_idle_01.png` | 见 `art/ART.md` §6 出图规范 | 首批已落盘（写实出图） |
| 武器贴图（`weapon_<id>`） | 武器 | 3 张 | 256 × 128 | 侧面（枪口朝右） | `weapon_<id>.png` | 见 `art/ART.md` §6 出图规范 | 首批已落盘（占位） |
| 敌人受击帧（`enemy_<x>_hit_01`） | 敌人 | 3 张 | 512 × 512 | 俯视（8 向，默认朝 S） | `enemy_<x>_hit_01.png` | 见 `art/ART.md` §6 出图规范（写实风、无像素 LoRA、俯视） | 首批已落盘（写实出图） |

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

### 8.2 不做

- 不做界面与音效（素材已按 `art/ART.md` 写实风规格落盘，见第 7 章与 `docs/design/roguelike-assets.md`；音效归音频方案）。
- 不做局外永久成长、解锁、图鉴与存档（每局重置，跨局不保留）。
- 不做服务端联机、登录、上分、排行与多人玩法（服务器不跑战斗）。
- 不做多角色（仅 1 名人类主角）。
- 不做爆炸、冰冻、召唤、陷阱系技能（初版只做 10 个通用修正型技能；见待确认）。
- 不做能量条 / 大招、事件房 / 祭坛、规则改写型技能（见待确认，初版未做）。
- 不做三选一重抽 / 保底（见待确认，初版未做）。
- 不做多武器背包与切换（同一时间只持 1 把武器，购买即替换）。
- 不做 Boss 专属行为（精英房只用房间倍率强化，见待确认）。
- 不做中途主动重开与暂停菜单（仅失败 / 通关后重开，见待确认）。
- 不改动 `shared/data/combat.json`、`docs/design/combat-loop.md`、`docs/design/enemy-hurt.md`。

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
| Q-11 | 是否做 Boss 与精英专属行为 | 初版精英房只用房间倍率强化 | 已裁定：按推荐值 | 本人 |
| Q-12 | 章节数量与每章关卡数、各项数值初值是否合适 | 当前初值：2 章（4 关 + 5 关），数值见 `shared/data/roguelike.json` | 已裁定：按推荐值 | 本人（试玩后直接改配置） |
| Q-13 | 局外解锁（新武器 / 新技能进池、图鉴）是否后续做 | 初版不做 | 已裁定：按推荐值 | 本人 |

## 10. 评审记录

| 评审人 | 日期 | 结论 |
|---|---|---|
| 本人 | 2026-12-28 | 通过（13 条待确认按推荐值） |
| 本人 | 2026-12-28 | 变更记录：按用户裁定回填写实风素材与 3 张僵尸受击帧口径（§2、§7、§8.2） |
