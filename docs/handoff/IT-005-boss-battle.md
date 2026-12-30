# IT-005 交接：章末 Boss 战程序实现（boss-battle）

- 迭代号：IT-005（boss-battle）｜ 内部版本：v0.1.0-dev.5 ｜ 发布版本：无 ｜ rules_version：2（1→2）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-30

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-005 |
| next_iteration_id | IT-006 |
| internal_version | v0.1.0-dev.5 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-005-boss-battle.md |
| 设计文档 | `docs/design/roguelike-core.md` 0.3.6、`docs/design/combat-loop.md` 0.3.5 |
| 最近提交 | `IT-005: 章末 Boss 战程序实现 (v0.1.0-dev.5)`（S7 提交并推送 origin/main）；前序提交 IT-004 为 `87dee3b` |
| 验证状态 | 独立 Review 通过（P0/P1=0，P2=2，P3=7）；S6 QA 通过 qa-scoped 9/9=100%、qa-full 11/11=100%（用户 2026-12-30 确认视觉定稿）；AC-1.1~1.12 通过；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 配置 / schema | `combat.json` version 3→4：新增 `enemy.boss_c1`（HP 900 / 速度 35）、`enemy.boss_c2`（HP 1500 / 速度 28）与 `boss` 段（两阶段 4 种攻击）；`roguelike.json` version 1→2：新增 `room.c1_boss` / `room.c2_boss`、2 条 boss 奖励（40/50、80/100）、章节 5+6 间共 11 房间；两 schema 按设计 6.3 放宽（`boss` 条件块、`enemies[].id` / `enemyPool` pattern、`rooms[].type` 增 `boss`） |
| Core | Boss 房入场 / 清房 / 开门 / 通关、两阶段（`phase2HpPercent` 阈值，单次致死跳过阶段 2）、4 种攻击（`fan` / `ring` / `dash` / `summon`）、敌方子弹（新增 `EnemyProjectile.cs`，独立列表，不与玩家弹 / 敌人碰撞）、召唤（左右交替 48 px + 出生点 clamp）、Boss 入场 / 阶段切换 / 击杀事件、`StateHash` 覆盖 Boss 状态与敌弹；`CombatLoop` 过滤 Boss（M0 只用 `enemy.a`–`enemy.c`）；`RoguelikeConfig` / `CombatConfig` 新增 Boss 跨字段校验（EX-16 / EX-12 等） |
| 测试 | 新增 `BossTests.cs` 27 用例（AC-B2~B5、4 种攻击、敌弹、RG-29 确定性、事件、暂停）；既有测试同步 v2 / 5+6 关 / 11 房间 / M0 过滤；全量 `dotnet test` 80/0/0 |
| 桥 / 表现 | `CombatBridge.cs` 新增 Boss 只读接口（阶段、攻击状态 / 前摇 / 锁定方向 / 几何参数、敌方子弹列表、3 个 Boss 事件计数）；`main.gd` 新增前摇预警（不含文字）、dash 走廊按地图边界截断且每帧重算、敌方子弹绘制、阶段 2 电光紫 `#9d4edd` 常驻叠色 alpha≈0.25 + 切换白闪 200 ms、隐藏世界层小血条（仅 HUD 顶部 Boss 条） |
| 文档 | `docs/design/roguelike-core.md` 0.3.5 → 0.3.6（§9 新增 Q-15 / Q-16，§10 追加 IT-005 收口）；`docs/design/combat-loop.md` 0.3.5（M0 过滤 Boss 口径） |
| 规则 / 版本 | `rules_version` 1→2；`internal_version` v0.1.0-dev.5；`protocol_version` 0.1.0 不变；发布版本无；不改 `client/Art/**`（png 仍 482）；不做音效 |

文件清单（21 文件 = 19 改 + 2 新）：`shared/data/{combat,roguelike}{,.schema}.json` 4；`client/Core/Config/{CombatSubConfigs,CombatConfig}.cs`、`client/Core/Combat/{EnemyState,CombatLoop}.cs`、`client/Core/Roguelike/{RoguelikeConfig,RoguelikeRun,RoguelikeEvents}.cs` + new `EnemyProjectile.cs` 8；`client/Core.Tests/{RoguelikeConfigTests,RoguelikeRunTests,RoguelikeTestKit,CombatLoopTests,CombatConfigTests}.cs` + new `BossTests.cs` 6；`client/CombatBridge.cs`、`client/main.gd` 2；`version.json` 1。另设计文档 2 篇（`roguelike-core.md`、`combat-loop.md`）。

## 3. 验证与证据

- Review（code-reviewer，只读）：结论 **通过**，P0/P1 = 0，P2 = 2（R-01 攻击对象未用字段未禁止 → 登记 Q-15；R-02 证据未落盘 → S6 已补齐闭环），P3 = 7（R-03~R-09，均不阻塞）；改动 ⊆ 允许清单，越界 0 项。报告 `.delegations/research/IT-005-review.md`。
- QA（evaluator）：原判 qa-scoped 8/9=88.9%（TC-09 视觉待人工）、qa-full 11/11=100%（表现层有条件通过、平台层未覆盖）；用户 2026-12-30 复看 `.cache/shots/IT-005/` 回复「确认定稿」后，`qa-judge.md` 改判 **通过**：qa-scoped **9/9 = 100%**、qa-full **11/11 = 100%**；Important = 0、Nit = 0；未覆盖不计入分母（平台层 U-1 + 观察项 U-3 / U-4）。
- 命令级证据（`.cache/evidence/IT-005/acceptance.txt`）：`dotnet test` 80 通过 / 0 失败 / 0 跳过 exit 0（BossTests 27/0；RG29 3/0）；两对 schema `schema OK`、`combat.version=4`、`roguelike.version=2`、2 敌 / 2 房 / 2 奖励 / 章节 `[5, 6]`；`godot --headless --path client --quit-after 120` exit 0 无 `SCRIPT ERROR` / `Parse Error` / `ERROR:`；`--autoplay` exit 0 `result= Won` `rooms_cleared= 9`；AC-B1 `boss_room=1 boss_ids=1 boss_phase=1 boss_reward_relax=1 old_slogan_hits=0`；AC-B6 `boss_visual=1 boss_bar=1 dash_clip=1 m0_filter=1 ac_b6=1`。
- 视觉取证：`.cache/shots/IT-005/`（36 文件 = 15 张 960×540 桩截图 + 20 帧 1152×648 录帧 + `frame.wav`）；像素断言 26/26 PASS；用户 2026-12-30 确认视觉定稿。
- 证据路径：`.cache/evidence/IT-005/`（`qa-scoped.md`、`qa-full.md`、`qa-judge.md`、`acceptance.txt`）。
- 未覆盖（不计入分母）：平台层导出构建（`client/export_presets.cfg` 不存在、导出模板条目 0，环境限制）；真实手动实机观感（U-3）；其他渲染后端 / 分辨率 / 性能（U-4）。
- 门禁：G1–G12 通过。

## 4. 遗留与风险

- 待确认（`roguelike-core.md` §9）：**Q-15**（Review R-01，P2）攻击对象未用字段未禁止（`ring` 带 `spreadDeg` 等被 schema / C# 静默放行，与 6.2「未用字段省略」口径不符）；二选一：A schema 各 type 分支加 `not.required` + C# 禁止不适用字段 / B 6.2 改为「允许出现但忽略」并登记；待本人拍板。**Q-16** 平台层导出构建未覆盖（环境限制，不计入分母）；待导出预设与模板具备后补跑 / 本轮豁免；待本人拍板。
- 未关闭 P3（不阻断）：R-03 敌方子弹释放当 tick 不推进（与玩家子弹差 1 tick / 20 ms，`RoguelikeRun.cs:220-223`）；R-06 缺图 `draw_circle` 回退分支未叠加阶段 2 电光紫 / 白闪（`main.gd:975-981`）；其余 P3（R-04 召唤点几何双份、R-05 桥越界风格、R-07 退化多边形、R-08 校验顺序）不阻塞；R-09（version.json 未递增）随 S7 关闭。
- 未覆盖观察项：真实手动实机游玩观感（用户已基于截图确认视觉定稿）；其他渲染后端 / 分辨率 / 性能。
- 兼容与规则变更：`rules_version` 1→2；`StateHash` 覆盖 Boss 状态与敌弹（旧 hash 不再可比）；M0 `CombatLoop` 过滤 Boss（第 4 次刷怪仍为 `enemy.a`）；`combat.json` version 3→4、`roguelike.json` version 1→2。
- 规模：21 文件（19 改 + 2 新）属契约 L2「单一自洽变更」；资产面 0（png 仍 482）。

## 5. 下一步

- `next_iteration_id`：IT-006；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关文档 / 路径：`docs/design/roguelike-core.md` 0.3.6、`docs/design/combat-loop.md` 0.3.5、`.cache/iterations/IT-005-contract.md`、`.cache/evidence/IT-005/`、`.cache/shots/IT-005/`、`.delegations/research/IT-005-review.md`。
- 下一迭代候选方向（≥2）：
  1. 方向：Boss 战后平衡与难度调参（首推）｜目标：按试玩与 autoplay 数据调整 Boss / 章节数值与奖励，收敛 Q-12 初值｜范围要点：`shared/data/*.json`、`docs/design/roguelike-core.md`、`client/Core/**`｜级别：L2｜依赖/风险：触配置与 Core 需 qa-full；rules_version 将再递增；依赖本人试玩反馈｜推荐度：高。
  2. 方向：美术遗留与合规｜目标：`pixel-art-xl` 许可确认 / 替换 + 旧固定名兼容别名清理 + 脚本 Nit 整理 + 性能观察｜范围要点：`art/scripts`、`art/ART.md`、`docs/design/roguelike-assets.md`、`main.gd`/`CombatBridge.cs`｜级别：L1｜依赖/风险：许可需合规确认｜推荐度：中。
  3. 方向：音效与反馈基础接入｜目标：关键事件基础音效（受击 / 购买 / 升级 / Boss 攻击 / 胜负）｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜依赖/风险：需 S1 调研 audio 现状｜推荐度：中。

## 6. 不要做

- 不修改 `client/Core/**`、`shared/**`、`client/Art/**`（除下一迭代设计 / 契约）；不新增素材；不做音效（除下一迭代方向）。
- 不手写 / 手改 `.import`；不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`、`.delegations/h3-tmp/**`。
- 不写语雀（本轮无对应语雀设计文档）；不升级发布版本 / 打 tag；不 `git add -A`；不 force push；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-005-boss-battle.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-005（下一号见 next_iteration_id=IT-006）、internal_version=v0.1.0-dev.5、rules_version=2、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-006。
```
