# IT-006 交接：障碍碰撞层与预设出生点（collision）

- 迭代号：IT-006（collision）｜ 内部版本：v0.1.0-dev.6 ｜ 发布版本：无 ｜ rules_version：3（2→3）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-31

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-006 |
| next_iteration_id | IT-007 |
| internal_version | v0.1.0-dev.6 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-006-collision.md |
| 设计文档 | `docs/design/roguelike-core.md` 0.3.9、`docs/design/combat-loop.md` 0.3.7、`docs/design/roguelike-assets.md` 1.0.2、`art/ART.md` 3.6.1 |
| 最近提交 | `IT-006: 障碍碰撞层与预设出生点与红绿灯碰撞 (v0.1.0-dev.6)`（S7 提交并推送 origin/main）；前序提交 IT-005 为 `d93fad3` |
| 验证状态 | Review 通过（P0/P1/P2=0，P3=7）；qa-scoped 10/10=100%、qa-full 11/11=100%、visual-qa 27/27=100%（用户 2026-12-31 确认视觉定稿）；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 配置 / schema | 零改动（`shared/data/*.json` 与两份 schema 无 diff，`version` 不变） |
| Core | 新增 `RoomLayout.cs`：`_stable_hash` 移植、障碍集合（4 墙带 + 6 楼 + 6 车 + 2 红绿灯）、玩家 80×80 / Boss 128×128 入场避让区、64 px 网格预设出生点（≥8 / 房）、圆-AABB 推出与沿障碍滑动、召唤合法点、`ClearTravelDistance`；`RoguelikeRun.cs` 接入玩家 / 敌人 / Boss 冲刺 / 击退 / 入场 / 召唤碰撞，刷怪改预设出生点（不耗 RNG），StateHash 追加 `;obstacles=<count>:<LayoutHash8>` |
| 测试 | 新增 `CollisionTests.cs` 20 用例；`BossTests` / `RoguelikeRunTests` / `RoguelikeTestKit` 同步口径；全量 `dotnet test` 100 通过 / 0 失败 / 0 跳过（IT-005 基线 80，+20） |
| 桥 / 表现 | `CombatBridge.cs` 障碍只读查询（`ObstacleKind` 显式 `car` / `traffic_light`）、冲刺走廊距离与召唤预览、autoplay 避障；`main.gd` 删除本地楼 / 车布局改读桥数据同源绘制（红绿灯已烘焙在场景图，`traffic_light` 跳过不叠画）、Boss 预警走廊按障碍截断、召唤标记读核心落点 |
| S6 返工（红绿灯碰撞） | 用户视觉反馈后新增 street 固定障碍 2 个红绿灯（北绿 (851,171,14,45) / 南红 (773,441,14,44)）；street 障碍 16→18、出生点每房 −3（63 / 61 / 67 / 60 / 65，仍 ≥8）；受影响房间：楼 c1_r1 / c1_r2 / c1_shop / c1_boss，车 c1_r1 / c1_r2 / c1_elite / c1_boss |
| 文档 | `docs/design/roguelike-core.md` 0.3.9、`docs/design/combat-loop.md` 0.3.7、`docs/design/roguelike-assets.md` 1.0.2、`art/ART.md` 3.6.1 |
| 规则 / 版本 | `rules_version` 2→3；`internal_version` v0.1.0-dev.6；`protocol_version` 0.1.0 不变；发布版本无；不改 `client/Art/**`（png 仍 482）；不做音效 |

文件清单（13 文件 = 11 改 + 2 新）：代码 8（`client/Core/Roguelike/RoomLayout.cs` 新、`client/Core/Roguelike/RoguelikeRun.cs`、`client/CombatBridge.cs`、`client/main.gd`、`client/Core.Tests/CollisionTests.cs` 新、`client/Core.Tests/{BossTests,RoguelikeRunTests,RoguelikeTestKit}.cs`）+ 文档 4（`docs/design/{roguelike-core,combat-loop,roguelike-assets}.md`、`art/ART.md`）+ `version.json` 1。

## 3. 验证与证据

- Review（code-reviewer，只读）：结论 **通过**，P0/P1/P2 = 0，P3 = 7（F-01~F-07，均已登记 `roguelike-core.md` §9 Q-17~Q-23，不阻断）；改动面允许清单 13/13 命中、越界 0。报告 `.delegations/research/IT-006-review.md`。
- QA（evaluator）：qa-scoped **10/10 = 100%**、qa-full **11/11 = 100%**、visual-qa **27/27 = 100%**；用户 2026-12-31 确认视觉定稿（对返工重录 `.cache/shots/IT-006/` 45 文件），最终改判 `.cache/evidence/IT-006/qa-judge.md`。
- 命令级证据（`.cache/evidence/IT-006/acceptance-rework.txt`）：`dotnet test` 100 通过 / 0 失败 / 0 跳过 exit 0（Collision 过滤 21/0、Boss 过滤 36/0）；`godot --headless --path client --quit-after 120` exit 0 无 `SCRIPT ERROR` / `Parse Error` / `ERROR:`；`--autoplay` exit 0 `result= Won`、`rooms_cleared= 9`（两次逐字一致，`duration_ms= 178060`）；`shared/data` 无 diff；AC-IT6 7 项全 1、AC-A19 6 项全 1、AC-A1 全 1。
- 视觉取证：`.cache/shots/IT-006/` 45 文件（24 张 960×540 桩截图 + 20 帧 1152×648 录帧 + `frame.wav`），像素断言 27/27 PASS；用户 2026-12-31 确认视觉定稿。
- 证据路径：`.cache/evidence/IT-006/`（`qa-scoped.md`、`qa-full.md`、`visual-qa.md`、`qa-judge.md`、`acceptance.txt`、`acceptance-rework.txt`、`probe-out.txt`）、`.cache/shots/IT-006/`。
- 未覆盖（不计入分母）：平台层导出构建（`client/export_presets.cfg` 不存在、导出模板条目 0，U-1）；真实手动实机观感（U-2 / U-3）；其他渲染后端 / 分辨率 / 性能（U-4）。
- 门禁：G1–G12 通过。

## 4. 遗留与风险

- Review P3（不阻断，`roguelike-core.md` §9 Q-17~Q-23）：Q-17 未用符号 4 个 + `PlayerRadius` 与配置双源（`RoomLayout.cs:62` 等）；Q-18 设计文档「单 tick 最大位移」数字旧值（玩家 3.0、常规敌人 1.44）；Q-19 Boss 斜向冲刺撞角停在障碍外并滑一步（不严格相切）；Q-20 召唤点坐标逐点重复计算（`CombatBridge.cs`）；Q-21 `ObstacleKind` 默认分支（已修为显式 `car` / `traffic_light`）；Q-22 autoplay 无单目标等待上限；Q-23 地图尺寸 960×540 硬编码与配置双源。
- 既有遗留：Q-14 `pixel-art-xl` 许可证待合规确认（先用并登记）；Q-15 攻击对象未用字段未禁止；Q-16 平台层导出构建未覆盖。
- 规模超限：代码 8 文件约 2400–2635 有效行、3 模块（Core / Core.Tests / client 桥+表现）、资产 0，超 `AGENTS.md` §10 第 7 条试运行阈值 2 倍；用户 2026-12-31 拍板接受并登记（单一自洽变更，可整体回滚到 `refs/checkpoints/IT-006`）。
- 兼容与规则变更：`rules_version` 2→3；`StateHash` 追加 `;obstacles=18:`（street）/ `;obstacles=4:`（subway）并断代（与 IT-005 旧 hash 不可比）；street 出生点每房 −3（仍 ≥8）；新增 `ObstacleKind.TrafficLight`（2 个 street 固定障碍）；布局受影响房间：楼 c1_r1 / c1_r2 / c1_shop / c1_boss、车 c1_r1 / c1_r2 / c1_elite / c1_boss；配置零改动；street 布局与出生点变化需重录截图。

## 5. 下一步

- `next_iteration_id`：IT-007；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关文档 / 路径：`docs/design/roguelike-core.md` 0.3.9、`docs/design/combat-loop.md` 0.3.7、`docs/design/roguelike-assets.md` 1.0.2、`art/ART.md` 3.6.1、`.cache/iterations/IT-006-contract.md`、`.cache/evidence/IT-006/`、`.cache/shots/IT-006/`、`.delegations/research/IT-006-review.md`。
- 下一迭代候选方向（≥2）：
  1. 难度与数值调参（首推）｜目标：按试玩与 autoplay 数据调整 Boss / 章节数值与奖励｜范围要点：`shared/data/*.json`、`docs/design/`、`client/Core/**`｜级别：L2｜依赖/风险：依赖本人试玩反馈｜推荐度：高。
  2. 碰撞层打磨与 P3 清理｜目标：Q-17~Q-23（严格相切、autoplay 单目标上限、去双源常量等）｜范围要点：`client/Core/**`、`client/CombatBridge.cs`、`client/Core.Tests/**`、设计文档｜级别：L1｜依赖/风险：无依赖｜推荐度：中。
  3. 音效与反馈基础接入｜目标：关键事件基础音效（受击 / 购买 / 升级 / Boss 攻击 / 胜负）｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜依赖/风险：需 S1 调研 audio 现状｜推荐度：中。
  4. 美术遗留与合规｜目标：pixel-art-xl 许可、旧固定名清理、脚本 Nit｜范围要点：`art/scripts`、`docs/design/roguelike-assets.md`、`art/ART.md`｜级别：L1｜依赖/风险：许可需合规确认｜推荐度：中。

## 6. 不要做

- 不改 `client/Art/**`、`shared/data/**`（除下一迭代设计 / 契约）；不手写 `.import`。
- 不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`；不 force push；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-006-collision.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-006（下一号见 next_iteration_id=IT-007）、internal_version=v0.1.0-dev.6、rules_version=3、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-007。
```
