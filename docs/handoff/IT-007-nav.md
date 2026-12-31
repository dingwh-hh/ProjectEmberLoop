# IT-007 交接：敌人 AI 避障寻路（nav）

- 迭代号：IT-007（nav）｜ 内部版本：v0.1.0-dev.7 ｜ 发布版本：无 ｜ rules_version：4（3→4）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-31

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-007 |
| next_iteration_id | IT-008 |
| internal_version | v0.1.0-dev.7 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-007-nav.md |
| 设计文档 | `docs/design/roguelike-core.md` 0.4.1、`docs/design/combat-loop.md` 0.3.8 |
| 最近提交 | `IT-007: 敌人 AI 避障寻路：核心 32px 网格与 24/48 双档 BFS 距离场 (v0.1.0-dev.7)`（S7 提交并推送 origin/main）；前序提交 IT-006 为 `86b7c1d` |
| 验证状态 | Review 通过（P0/P1=0，P2=1，P3=6）；qa-scoped 10/10=100%；qa-full 11/11=100%；视觉 QA 不触发（`main.gd` / `CombatBridge.cs` 无 diff）；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 配置 / schema | 零改动（`shared/data/*.json` 无 diff，`version.json` 仅 `rules_version` 3→4） |
| Core | 新增 `client/Core/Roguelike/NavGrid.cs`：32 px 网格 28×15=420 格、可走 = `!CircleBlocked(格心, 半径档)`、玩家格出发 4 邻 BFS 距离场固定序 上→下→左→右、24/48 双档 48 档懒计算、`StepChase`；`RoguelikeRun.cs` 接入 `MoveEnemies`（常规 / Boss `Interval` / 召唤物统一）、`EnterRoom` 重建、玩家跨格/进房重算、不可达退化直线追踪（`MoveCircle`）、击退后最近可走格重映射 |
| 测试 | 新增 `client/Core.Tests/NavTests.cs`（7 用例）；`BossTests.cs`、`CollisionTests.cs` 断言同步；全量 `dotnet test` 107 通过 / 0 失败 / 0 跳过（Nav 过滤 7/0） |
| 桥 / 表现 | 无 diff（`main.gd` / `CombatBridge.cs` 未改） |
| 文档 | `docs/design/roguelike-core.md` 0.4.1（§4.11.5 / §9 Q-24~Q-29 / §10 IT-007 收口条目）、`docs/design/combat-loop.md` 0.3.8 |
| 规则 / 版本 | `rules_version` 3→4；`internal_version` v0.1.0-dev.7；`protocol_version` 0.1.0 不变；发布版本无 |

文件清单（代码 5 + 文档 2 + `version.json` + 交接 2）：代码 5（`client/Core/Roguelike/NavGrid.cs` 新、`client/Core/Roguelike/RoguelikeRun.cs`、`client/Core.Tests/NavTests.cs` 新、`client/Core.Tests/BossTests.cs`、`client/Core.Tests/CollisionTests.cs`）+ 文档 2（`docs/design/roguelike-core.md`、`docs/design/combat-loop.md`）+ `version.json` + 交接 2（`docs/handoff/IT-007-nav.md` 新、`docs/handoff/README.md`）。

## 3. 验证与证据

- Review（只读）：结论 **通过**，P0/P1 = 0，P2 = 1，P3 = 6（不阻断）。报告 `.delegations/research/IT-007-review.md`。
- QA：qa-scoped **10/10 = 100%**、qa-full **11/11 = 100%**；视觉 QA 不触发（`main.gd` / `CombatBridge.cs` 无 diff）。证据 `.cache/evidence/IT-007/`（`acceptance.txt`、`qa-scoped.md`、`qa-full.md`、`s7-gates.md`）。
- 命令级证据：`dotnet test` 107 通过 / 0 失败 / 0 跳过 exit 0（Nav 过滤 7/0）；`godot --headless --path client --quit-after 120` exit 0 零报错；`--autoplay` 两次逐字一致 `duration_ms= 178060 result= Won`、`rooms_cleared= 9`；`shared/data` 无 diff；`rules_version=4`。
- 契约 / 设计台账：`.cache/iterations/IT-007-contract.md`、`.cache/design-board/2026-12-31-it-007-nav.md`。
- 门禁：G1–G12 通过（回执 `.cache/evidence/IT-007/s7-gates.md`）。

## 4. 遗留与风险

- 遗留：Q-24（F-01 已闭合）/ Q-25~Q-29（P3，待后续迭代）。
- 既有遗留：Q-14 `pixel-art-xl` 许可证待合规确认；Q-15 攻击对象未用字段未禁止；Q-16 平台层导出构建未覆盖；Q-17~Q-23（IT-006 P3）。
- 规模超限：产品 462 行（2 文件）+ 测试 910 行（3 文件）= **1372** 有效行 / 5 文件 / 2 模块 / 资产 0，超 2 倍报警线 800 行；用户 2026-12-31 拍板接受并登记（单一自洽变更，可整体回滚到 `refs/checkpoints/IT-007`，S7 清理前）。
- 兼容与规则变更：`rules_version` 3→4；StateHash 不新增寻路字段，但 IT-006 敌人坐标轨迹基线段代按新口径重登（M0 `CombatLoop` 的 `state_hash= 7DFF4EBD…` 不变）；配置与 schema 零改动；Boss 冲刺 / 前摇 / 子弹 / M0 不变；`c1_elite` 出生点 `(64,192)` 保留并作为不可达退化样例。

## 5. 下一步

- `next_iteration_id`：IT-008；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关文档 / 路径：`docs/design/roguelike-core.md` 0.4.1、`docs/design/combat-loop.md` 0.3.8、`docs/handoff/IT-007-nav.md`、`.cache/iterations/IT-007-contract.md`、`.cache/evidence/IT-007/`、`.delegations/research/IT-007-review.md`。
- 下一迭代候选方向（≥2）：
  1. 数值与难度调参（首推）｜目标：按试玩与 autoplay 数据调整 Boss / 章节数值与奖励｜范围要点：`shared/data/*.json`、`docs/design/`、`client/Core/**`｜级别：L2｜风险：需本人试玩反馈。
  2. 寻路体验打磨与 P3 清理｜目标：路径平滑（`ClearTravelDistance` 视线跳点）与 Q-24~Q-29、Q-17~Q-23｜范围要点：`client/Core/**`、`client/Core.Tests/**`、设计文档｜级别：L1｜风险：无依赖。
  3. 音效与反馈基础接入｜目标：关键事件基础音效｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜风险：需 S1 调研。
  4. 美术遗留与合规｜目标：`pixel-art-xl` 许可、旧固定名清理｜范围要点：`art/scripts`、`roguelike-assets.md`、`art/ART.md`｜级别：L1｜风险：许可需合规确认。

## 6. 不要做

- 不改 `client/Art/**`、`shared/data/**`（除下一迭代设计 / 契约）；不手写 `.import`。
- 不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`；不 force push；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-007-nav.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-007（下一号见 next_iteration_id=IT-008）、internal_version=v0.1.0-dev.7、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-008。
```
