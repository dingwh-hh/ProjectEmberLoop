# enemy-hurt（敌人受击）

状态：已评审
负责人：本人
范围：M0 最小可玩范围（1 角色 / 3 敌人 / 1 地图 / 1 武器）内的敌人受击规则与表现；不含敌人 AI 与整局流程（见 `docs/design/combat-loop.md`）
关联配置：shared/data/combat.json
关联 proto：无
版本：0.2.0

## 1. 需求摘要

| 项 | 内容 |
|---|---|
| 需求名 | enemy-hurt |
| 一句话玩法 | 子弹命中存活敌人 → 扣除生命 + 受击闪白 + 击退；生命归零则死亡，死亡后不再受击 |
| 触发条件 | 子弹碰撞敌人，且敌人当前存活（生命 > 0） |
| 输入 | `weapon.damage`、`weapon.knockback`、`enemies[].maxHp`、`enemies[].hitFlashMs`（均取自 `shared/data/combat.json`） |
| 输出 | 事件 `EnemyDamaged`、`EnemyDied`；表现：受击帧切换（闪白） |
| 涉及服务端接口 | 无（服务器不跑战斗，按交接文档 §9 第 7 条口径；4 个接口不变） |
| 不做项 | 护甲、元素伤害、多段命中、无敌帧、死亡动画与掉落（详见第 5 章） |

## 2. 玩法规则

### 2.1 状态与触发

| 当前状态 | 触发 | 处理 | 结果状态 | 输出 |
|---|---|---|---|---|
| 存活 | 子弹命中 | 生命扣减 `weapon.damage`，下限为 0（不出负血） | 存活（扣减后生命 > 0） | `EnemyDamaged` |
| 存活 | 同上一次命中 | 闪白：整帧纯白覆盖，持续 `enemies[].hitFlashMs`（为 0 时不闪白）；击退：命中瞬间沿子弹飞行方向位移 `weapon.knockback`（不衰减） | 存活 | 受击帧切换（纯白覆盖） |
| 存活 | 命中后生命 ≤ 0 | 立即死亡，并立即从场上消失 | 死亡 | `EnemyDied` |
| 死亡 | 子弹命中 | 不结算（不扣血、不闪白、不击退、不发事件） | 死亡 | 无 |

### 2.2 补充规则

1. 单次命中只结算一次伤害；不做多段伤害。
2. 不设无敌帧：存活期间每一发命中都按 2.1 结算，直到死亡。
3. 致死判定：命中后生命 ≤ 0 即死亡；生命恰好等于单次伤害时同样判死亡。
4. 生命下限为 0，任何情况下不出现负血。
5. 闪白表现（EH-1）：整帧纯白覆盖；`enemies[].hitFlashMs` 为 0 时不闪白（EH-5）；闪白结束后恢复正常帧，闪白期间再次受击按新一次命中重新计时。
6. 击退（EH-2）：命中瞬间沿子弹飞行方向位移 `weapon.knockback`（逻辑单位，1 单位 = 1 px），不随距离衰减。
7. 死亡表现（EH-4）：死亡后立即从场上消失；死亡后不再触发受击事件，也不再进入受击帧。

## 3. 数值与配置

- 配置唯一来源：`shared/data/combat.json`；约束定义：`shared/data/combat.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改 `shared/data/combat.json`，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改 `shared/data/combat.json`。

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `enemies[].id` | 敌人编号（`enemy.a` / `enemy.b` / `enemy.c`） | — | 枚举 `enemy.a`–`enemy.c` | AI 初值，可调 |
| `enemies[].maxHp` | 敌人最大生命值 | 点 | 1–9999 | AI 初值，可调 |
| `enemies[].hitFlashMs` | 受击闪白时长（0 = 不闪白） | 毫秒 | 0–500 | AI 初值，可调 |
| `enemies[].contactCooldownMs` | 同一敌人对玩家接触伤害的冷却（见 `combat-loop.md`） | 毫秒 | 0–60000 | AI 初值，可调 |
| `weapon.damage` | 单发伤害 | 点 | 1–999 | AI 初值，可调 |
| `weapon.knockback` | 命中瞬时位移（不衰减） | px（逻辑单位，1 单位 = 1 px） | 0–999 | AI 初值，可调 |
| `map.width` | 地图宽度（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `map.height` | 地图高度（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `player.contactRadius` | 玩家接触判定半径（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–999 | AI 初值，可调 |

- 初值现状：初值见 `shared/data/combat.json`（AI 初值，可调）。

## 4. 素材清单

| 资产名 | 类别 | 数量 | 画布（px） | 视角 | 命名 | 提示词关键词 | 优先级 |
|---|---|---|---|---|---|---|---|
| `enemy_a_hit_01` | 角色受击帧 | 1 张 | 512 × 512 | 俯视（top-down，8 向口径，默认朝 S） | `enemy_a_hit_01.png` | 见 `art/ART.md` §6 出图规范（写实风、无像素 LoRA、俯视） | P0 |
| `enemy_b_hit_01` | 角色受击帧 | 1 张 | 512 × 512 | 俯视（top-down，8 向口径，默认朝 S） | `enemy_b_hit_01.png` | 见 `art/ART.md` §6 出图规范（写实风、无像素 LoRA、俯视） | P1 |
| `enemy_c_hit_01` | 角色受击帧 | 1 张 | 512 × 512 | 俯视（top-down，8 向口径，默认朝 S） | `enemy_c_hit_01.png` | 见 `art/ART.md` §6 出图规范（写实风、无像素 LoRA、俯视） | P1 |

说明：

- 画布与视角以 `art/ART.md` 为准（512 × 512 透明底 RGBA）；命名规则同 `art/ART.md`（全小写、下划线分隔、无空格与中文）。
- 敌人全量素材（`enemy_a_hit_01` / `enemy_b_hit_01` / `enemy_c_hit_01`）已按写实风落盘（2026-12-28，T-GAME-ART-2），清单契约见 `docs/design/roguelike-assets.md` §7；用户 2026-12-28 裁定补齐 3 张僵尸受击帧（均 512 × 512），M0 范围（EH-3）的最低交付仍为 `enemy_a_hit_01`。
- 闪白为整帧纯白覆盖（EH-1）：素材按正常受击帧出图，纯白覆盖由表现层叠加。

## 5. 验收与不做

### 5.1 验收方式

| 判据 | 执行 | 观察值 |
|---|---|---|
| §2.4 ① schema 校验 | 在仓库根执行 §2.4 命令 ① | 输出 `schema OK` |
| AC-M0-2（正常） | `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Combat"` | 末行 `Passed!`、`Failed: 0`；stdout 含 `enemy_hurt_hp= 20` 与 `hp_from_config= True` |
| AC-M0-5（边界） | 同上命令 | stdout 含 `hp_floor= 0`、`hit_after_death= 0`、`killed= True` |
| AC-E5（边界） | 按 §10 AC-E5 改坏 `shared/data/combat.json` 后执行 §2.4 ① | 报错含 `should be non-empty` 与 `greater than the maximum of 999`；恢复后输出 `schema OK` |
| AC-E8（契约） | 按 §10 AC-E8 执行单源真相命令 | `json_files= N`（N≥1）且 `missing_schema= 0`；`docs\design\*.md` 中 `shared/data/` 命中数 >0 |
| M0 AC-E1（正常） | 按 §7.2 第 1–9 步走完敌人受击 | 5 个产物路径均返回 `True`；`schema OK`；测试末行 `Passed!`、`Failed: 0`；`git status --porcelain` 为空 |

### 5.2 不做

- 不做护甲、元素伤害、多段命中、暴击、吸血。
- 不做无敌帧。
- 不做死亡动画、尸体、掉落与击杀奖励。
- 不做敌人 AI 与整局流程（归 `docs/design/combat-loop.md`）。
- 不做音效（归音频方案）。

## 6. 待确认

本期无未决事项：原 5 项已由本人于 2026-12-28 拍板并回填至 2.1 / 2.2 / 4 章（EH-1 闪白为整帧纯白覆盖；EH-2 命中瞬时位移 `weapon.knockback`、不衰减；EH-3 M0 只出 `enemy_a_hit_01`；EH-4 死亡后立即消失；EH-5 `enemies[].hitFlashMs` 为 0 时不闪白）。后续新增未决项在此登记。

## 7. 评审记录

| 评审人 | 日期 | 结论 |
|---|---|---|
| 本人 | 2026-12-28 | 通过（状态：已评审）：玩法与范围已评审；数值仍为 AI 初值，可调 |
| 本人 | 2026-12-28 | 变更记录：按用户裁定将素材口径统一为 512×512 并补 3 张僵尸受击帧（§4） |
