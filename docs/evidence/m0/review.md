# M0-B7 独立审查报告（M0 程序段）

- 审查人：独立评估子代理 evaluator（未参与 M0 实现，只读）
- 审查日期：2026-12-28
- 审查对象：`Project/ProjectEmberLoop` 的 M0 程序段——`client/Core/Config/*.cs`、`client/Core/Combat/*.cs`、`client/CombatBridge.cs`、`client/main.gd`、`client/main.tscn`、`client/project.godot`、`client/Core.Tests/*`
- 判据：`md/游戏自动化-完整方案.md` §10 AC-M0-1..5、AC-E1/E4/E5/E8；§10 第 10 条「新功能九项审查」；`docs/design/enemy-hurt.md`、`docs/design/combat-loop.md`（已评审 0.2.0）；`shared/data/combat.json` v3 + `combat.schema.json`
- 落盘说明：本文件为 M0-B7 审查子代理返回结论的原文落盘（闭合 GA-P-03：此前仅见 handoff 转述，无 `file:line` 报告原文）
- 结论：**VERDICT: PASS**（无 Important；16 条 Nit；3 条范围外；被审交付物满足 AC，可交付）

## 1. CHECKS

- 全量测试：`dotnet test client\Core.Tests\Core.Tests.csproj` → 退出码 0，`已通过! - 失败: 0，通过: 20，已跳过: 0，总计: 20`；stdout 含 `enemy_hurt_hp= 20`、`hit_after_death= 0`、`hp_floor= 0`、`hp_from_config= True`、`killed= True`、`state_hash= 7DFF4EBD61EE3A7ABEF4688969343E1316264B63B207D9609890FF75D78C327A` — PASS
- AC-1.1/1.2 过滤命令：`dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Combat"` → 同上 20/20，标记行一致 — PASS
- AC-1.5 确定性：两次独立进程运行输出同一 `state_hash=`（`7DFF4EBD…C327A`）— PASS
- 构建：`dotnet build client\Client.csproj` → 0 警告 0 错误，退出码 0；`dotnet build client\Core\Core.csproj` 与 `Core.Tests.csproj` 同为 0/0 — PASS
- AC-1.4 契约守卫：`Get-ChildItem client\Core -Recurse -Filter *.cs | Select-String 'Godot'` 计数 0；`client/**`（.cs/.gd/.godot）中 `DateTime.UtcNow|new Random\(|System.Random` 计数 0 — PASS
- 允许清单：`git status --porcelain -uall` 中 B4 相关新增仅 `client/Core/Config/`（2 文件）、`client/Core/Combat/`（9 文件）、`client/Core.Tests/`（4 cs + Directory.Build.targets）；`Core.csproj`、`Core.Tests.csproj`、`Client.csproj`、两处 `.gdignore` 未改 — PASS（其余改动归属见 FINDINGS 范围外 O-1/O-2）
- 回滚点：`git rev-parse HEAD` == `git rev-parse task/M0-base` == `79c0da5775b900faa2b684344f9f2c0e7f8e0f3a` — PASS
- schema / AC-E5 恢复态 / AC-E8：`python -c "…jsonschema.validate…"` → `schema OK`、退出码 0；`json_files= 1 missing_schema= 0`；`docs\design\*.md` 命中 `shared/data/` = 15（>0）；AC-E1 的 5 个 `Test-Path` 全 `True` — PASS
- AC-E4 当前态：命名非法计数 `0`；`png_files= 1 missing_import= 0` — PASS（破坏分支未复跑）
- AC-M0-1 既有证据：`client\Logs\run.log` 81 字节，3 行 `run_end duration_ms= 26480`（LF、无 BOM），26480 < 300000；文件 mtime 15:06:26 晚于 main.gd/CombatBridge.cs 的 15:05:38 — PASS（未重跑，见第 6 节）
- 规模：16 文件（Core 11 + Tests 4 + targets 1）/ 有效行 Core 633 + Tests 593 = 1226 / 2 模块；超契约「10–14 文件 / 600–800 有效行」预算——契约第 ⑤ 条已预授权「超 400 行报警线，首次 Core 骨架，审查确认」，确认不阻断

## 2. FINDINGS

### 2.1 Nit（16 条，不阻断交付，M1 首轮清理）

1. `client/Core/Combat/CombatLoop.cs:19`｜`BulletHitRadiusPx = 12f` 为硬编码的子弹命中判定半径（`MinDistance` :20 同类），未进 `combat.json`/schema｜判据：`combat-loop.md` 配置唯一来源 shared/data/combat.json、`CombatConfig.cs:8`「no numbers are duplicated in code」— [Nit]
2. `client/Core/Config/CombatSubConfigs.cs:56,64-65`｜`DefaultContactRadius = 24` 与 `shared/data/combat.json:42` 的 `contactRadius: 24` 重复，且 schema 把该键列为 `required`，缺省回退在合法配置下不可达｜判据：`CombatConfig.cs:8`「no numbers are duplicated in code」— [Nit]
3. `client/Core/Config/CombatConfig.cs:7`｜XML 注释写 `shared/data/combat.json (version 2)`，实际 `shared/data/combat.json:2` 是 `"version": 3`｜判据：契约引用的是 combat.json（v3）— [Nit]
4. `client/Core/Config/CombatConfig.cs:12-17,69-120`｜反序列化不拒绝未知键（schema `additionalProperties: false`）；`Validate` 只查下界，不查上限、`enemy\.[a-c]` 枚举、`version`。例：`weapon.knockback` 拼错会被静默当 0（合法值）｜判据：`combat.schema.json` 约束（§2.4 ① schema 门禁可兜底）— [Nit]
5. `client/Core/Combat/CombatLoop.cs:355-356,367-385`｜命中后把敌人 clamp 在地图内，边界处击退位移被截断；且同 tick 命中后紧接 `MoveEnemies`，命中 tick 净位移 = knockback − speed×0.02（enemy.a 为 14.8 px 而非 16 px）｜判据：`enemy-hurt.md` 2.2 第 6 条「沿子弹飞行方向位移 weapon.knockback，不衰减」— [Nit]
6. `client/Core/Combat/CombatLoop.cs:367-385,387-412`｜`MoveEnemies`/`ResolveContact` 不检查 `IsDead`：若外部经公开 `EnemyHurt.Apply` 打死循环内敌人，该敌人仍会移动、仍结算接触伤害且 `_kills` 不增加（循环内部 `ApplyHit` 会立即移除，正常流程不触发）｜判据：`enemy-hurt.md` 2.1 死亡行「立即从场上消失」— [Nit]
7. `client/Core/Combat/EnemyHurt.cs:19`｜负 `damage` 被 `Math.Max(0, …)` 夹成 0 后仍返回 `Applied=true` 并击退/闪白（schema damage ≥1，正常配置不可达）｜判据：`enemy-hurt.md` 2.1「存活 子弹命中 扣减 weapon.damage」— [Nit]
8. `client/Core/Combat/CombatLoop.cs:186-191`（配合 `EnemyHurt.cs:36`）｜闪白按 20 ms tick 向上取整：`hitFlashMs=150`（enemy.c）实际闪白 160 ms，超配置 ≤1 tick｜判据：`enemy-hurt.md` 2.1「持续 enemies[].hitFlashMs」— [Nit]
9. `client/Core/Combat/CombatLoop.cs:48-57,212-213`｜刷怪轮换取 `cfg.Enemies` 数组顺序而非固定 `enemy.a→b→c`，配置重排数组即偏离设计｜判据：`combat-loop.md` 2.2 第 2 条「按 enemy.a → enemy.b → enemy.c 轮换」— [Nit]
10. `client/Core.Tests/CombatEnemyHurtTests.cs:63`、`client/Core.Tests/CombatLoopTests.cs:143-146,189-197,295-313,354-383`｜多处硬编码依赖 `combat.json` 当前初值（999 伤害依赖 enemy.a maxHp≤999；200 ms 假定 spawnIntervalMs>200 且 hitFlashMs≤200；980 假定 durationMs=1000；74 tick/1520/3020 算式假定 spawnIntervalMs=1500）｜判据：两设计文档 §3「数值为 AI 初值，可调，人试玩后直接改 combat.json」— [Nit]
11. `client/Core.Tests/CombatLoopTests.cs:320-344`、`client/Core.Tests/CombatEnemyHurtTests.cs:92`｜同 tick 结束优先级只覆盖「负>超时」，未覆盖「胜>超时」「负>胜」；`hit_after_death` 只在 `EnemyHurt.Apply` 单元层验证，未经 `CombatLoop` 子弹路径｜判据：契约 AC-1.6「结束优先级（负 > 胜 > 超时）各 1 条用例」— [Nit]
12. `client/CombatBridge.cs:18` + `client/main.gd:9`｜seed `20261228` 两处重复定义，`main.gd` 显式传 `SEED`，`DefaultSeed` 实际未被使用｜判据：同一规则只定义一次 — [Nit]
13. `client/CombatBridge.cs:115-130`｜公共 `WriteRunLog()` 在未结束时调用也会落盘写出中途 elapsed，仅靠调用方（`main.gd:50`、`CombatBridge.cs:108`）约束｜判据：`combat-loop.md` 2.2 第 9 条「结束后…写日志」— [Nit]
14. `client/CombatBridge.cs:33-44`（`main.gd:24` 调用）｜`InitWithSeed` 内 `CombatConfig.Load` 失败（配置缺失/损坏）异常未捕获，autoplay 不写日志且退出码取决于未处理异常行为｜判据：失败路径审查（失败应有确定退出行为与可读报错）— [Nit]
15. `client/Core/Combat/CombatLoop.cs:51`｜构造器只校验节非空，不校验 `cfg.Enemies` 元素为 null（`Load` 已校验；`CombatConfig` 可手工构造后传入即 NRE）｜判据：空值审查 — [Nit]
16. `client/Core/Combat/CombatLoop.cs:357`｜`EnemyDamaged.Damage` 记的是配置伤害而非实际扣血（过量击杀时 HpAfter=0 而 Damage=10，实际掉血 5）｜判据：`enemy-hurt.md` 2.1（事件字段未定义，按事件累加扣血会高估）— [Nit]

### 2.2 范围外（Pre-existing / 记账，3 条，不修复）

- O-1 `client/project.godot:6`｜新增 `run/main_scene="res://main.tscn"`——非 B4 允许面，但属 B6 简报「只加 run/main_scene」的允许改动，diff 仅 1 行｜— [Pre-existing]（范围外：B6）
- O-2 `shared/data/combat.json:2,42`、`shared/data/combat.schema.json`、`docs/design/enemy-hurt.md:59`、`docs/design/combat-loop.md`、`art/pixel/ART.md`、`client/Art/Sprites/enemy_a_hit_01.png(.import)`、`docs/evidence/art/screen-report-m0.json` 未提交改动｜归属 M0 前置/策划/B3 素材，非 B4 实现越界（B4 未改 shared/data、docs/design）｜— [Pre-existing]（范围外：B2/B3）
- O-3 破坏性分支证据缺口：`.delegations/`（35 文件）与 `ProjectEmberLoop` 内检索无 `Failed: 1`、`should be non-empty`、`greater than the maximum` 等破坏分支输出证据；本审查受只读边界未复跑 AC-M0-3/AC-E4/AC-E5 破坏分支（后由 `docs/evidence/m0/AC-*.txt` 取证补足）｜判据：AC 要求输出证据 — [Pre-existing]（证据/范围外记账）

## 3. COVERED（已检查、无 finding 的逐处位置）

- `client/Core/Combat/CombatLoop.cs:16,114`（20 ms tick）、`:60-66`（初始位置 = 地图中心）、`:107-123`（Step 顺序）、`:179-198`（计时衰减）、`:200-217`（刷怪时点）、`:234-241`（玩家移动/地图 clamp）、`:243-299`（自动开火/最近存活）、`:301-344`（子弹/线段命中）、`:414-428`（判定优先级 负>胜>超时）、`:126-136`（DrainEvents 清空）、`:139-175`（StateHash 覆盖全部可变状态）
- `client/Core/Combat/EnemyHurt.cs:14-17,20-28`（已死不结算/下限 0/恰好致死）、`:30-34`（击退）、`:36`（闪白）、`HurtResult.cs:4`、`RunResult.cs:4-10`、`EnemyState.cs:22-46`、`PlayerState.cs:4-13`、`BulletState.cs:4-13`、`DeterministicRng.cs:13-32`、`CombatEvents.cs:4-10`
- `client/Core/Config/CombatConfig.cs:19-35,40-67,69-120`（Load 失败路径/校验）、`CombatSubConfigs.cs:6-79`
- `client/CombatBridge.cs:29-112,132-169`（Init/读取/autoplay 反方向/Log/RequireLoop）
- `client/main.gd:20-31`（autoplay 入口）、`:33-54`（固定步长累加器）、`:56-66`（WASD/方向键归一化）、`:68-118`（绘制/闪白纯白覆盖/血条/HUD）、`client/main.tscn:1-6`、`client/Core.Tests/Directory.Build.targets:1-13`、`client/Core.Tests/TestSupport.cs:10-112`、`CombatConfigTests.cs:9-38`

## 4. 九项逐项结论（§10 第 10 条）

1. **失败路径**：已检查 5 处——`CombatConfig.cs:40-67`（空路径→ArgumentException、文件缺失→FileNotFoundException、坏 JSON→InvalidDataException、null/校验失败→InvalidDataException）、`CombatLoop.cs:40-57`（null cfg/缺节/重复 id）、`CombatLoop.cs:84-94`（空 id/未知 id）、`CombatBridge.cs:168-169`（未 Init→InvalidOperationException）、`main.gd:50`（结束写日志）。findings #6、#14。结论 PASS。
2. **默认值**：已检查 6 处——`CombatConfig.cs:23,26,29,32,35`（缺节由 Validate 拦截）、`CombatSubConfigs.cs:53-65`、`CombatLoop.cs:33-36`（Running/冷却 0 即首 tick 开火/刷怪计时 0→1500 ms 首刷）、`DeterministicRng.cs:15-16`（seed 0→回退常量）、`CombatBridge.cs:18`、`main.gd:8-9`。findings #2、#3、#4、#12。结论 PASS。
3. **空值**：已检查 6 处——`CombatLoop.cs:40,86-89`、`EnemyHurt.cs:12`、`CombatConfig.cs:40-43,60-63,71-74,104`、`CombatBridge.cs:168-169`、`CombatLoop.cs:126-136`。finding #15。结论 PASS。
4. **权限**：已检查 4 处——Core 无 IO/网络/进程调用（纯内存 + `System.*`）；`EnemyState.cs:24-46`/`PlayerState.cs:6-12`/`BulletState.cs:6-12` 可变属性 `internal set`，仅 `CombatLoop`/`EnemyHurt` 可改；唯一写盘 `CombatBridge.cs:121-125`（client/Logs/run.log）；`CombatBridge.cs:115-130` 公共可随时调。finding #13。结论 PASS。
5. **对旧行为兼容**：已检查 6 处——基线 `client/Core/Core.csproj`、`client/Core.Tests/Core.Tests.csproj`、`client/Client.csproj`、`client/Core/.gdignore`、`client/Core.Tests/.gdignore` 未改（`git status` 无）；`project.godot` 仅新增 `run/main_scene`（B6 允许，非 B4）；无既有运行时代码被改。**已检查 6 处、无 finding**（PASS）。
6. **时序与回调**：已检查 8 处——`CombatLoop.cs:107-123`（时间→衰减→刷怪→移动→开火→子弹→敌人移动→接触→判定）、`:179-198`、`:200-217`、`:243-275`、`:301-325`（子弹先于敌人移动）、`:387-412`（接触在移动后）、`:414-428`、`CombatBridge.cs:132-166`、`main.gd:33-54`。findings #5、#8、#9。结论 PASS。
7. **资源释放与回滚**：已检查 5 处——无 `IDisposable`/非托管资源；`CombatLoop.cs:126-136` DrainEvents 清空；`CombatBridge.cs:27,43,119-127`（`_logWritten` 每局一次、InitWithSeed 重置）；`CombatBridge.cs:20,102` autoplay 10M tick 上限；`git rev-parse HEAD == task/M0-base`。`main.gd` 未调 DrainEvents 但单局事件量有界（≤750 发×2）。**已检查 5 处、无 finding**（PASS）。
8. **错误码与日志**：已检查 7 处——`CombatConfig.cs:42,47,57,62,73,78,83,88,93,98,106,111,117`（异常消息含字段/路径）、`CombatLoop.cs:43,53,88,93`、`CombatBridge.cs:118,125`（`run_end duration_ms= <ms>`，InvariantCulture，LF 无 BOM）；实测 `client/Logs/run.log` 3 行 `run_end duration_ms= 26480`。finding #16。结论 PASS。
9. **契约与实现一致**：公开 API 逐项对上（`CombatConfig.Load`、5 个子配置类型、`CombatLoop` 构造与 `Step/ElapsedMs/Kills/Result/IsFinished/Player/Enemies/Bullets/DrainEvents/StateHash/SpawnEnemy`、`EnemyState` 7 公开字段、`PlayerState`/`BulletState`、`EnemyHurt.Apply`、`HurtResult{Applied,Died,HpAfter}`、`RunResult` 枚举名及 `ToString()`）；AC-1 命令全部实测通过；非目标守卫 0/0；允许清单只含新增文件。findings #1、#2、#3、#4。结论 PASS。

## 5. 设计一致性逐条核对（均落实）

20 ms tick `CombatLoop.cs:16,114`；伤害 `:348-349`+`EnemyHurt.cs:20`；下限 0 `EnemyHurt.cs:20`+`CombatLoop.cs:407`；死亡后不再受击 `EnemyHurt.cs:14-17`+`CombatLoop.cs:359-364`；击退 `EnemyHurt.cs:30-34`（#5）；闪白 `EnemyHurt.cs:36`+`CombatLoop.cs:186-191`（#8）；武器冷却 `:181-184,243-275`；接触伤害冷却 `:387-412,193-196`；刷怪轮换 `:200-232`（#9）；结束优先级 `:414-428`；初始位置地图中心 `:60-66`；接触半径 `player.contactRadius` `:389`；autoplay 远离最近敌人 `CombatBridge.cs:132-166`。

## 6. 未复跑项（只读边界，不构成 FAIL/PARTIAL）

- AC-M0-3（改坏断言再还原）、AC-E4（放入非法命名文件再删）、AC-E5（改坏 combat.json 再还原）的破坏性分支：需改文件，未复跑；仓库无输出证据留存（范围外 O-3；后已由 `docs/evidence/m0/AC-*.txt` 取证）。静态替代证据：测试为真实 xUnit 断言（如 `CombatLoopTests.cs:53` `Assert.Equal(hpBefore - weaponDamage, hpAfter)`），`已跳过: 0`。
- AC-M0-1（`& $g --headless --path client -- --autoplay`）：会向 `client/Logs/run.log` 追加一行（写盘），未复跑；既有 run.log 3 行 `run_end duration_ms= 26480` 且 mtime 晚于 B6 文件写入时间，可作证据。