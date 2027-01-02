# IT-019 交接：观感反馈记录（用户 4 条观感反馈 + 3 项遗留定位）

- 迭代号：IT-019（visual-review-record）｜ 内部版本：v0.1.0-dev.19 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-019 |
| next_iteration_id | IT-020 |
| internal_version | v0.1.0-dev.19 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-019-visual-review-record.md |
| 设计文档 | `art/ART.md` 5.0.0、`docs/design/roguelike-assets.md` 3.0.0（仅 Appendix 追加 IT-019 行，正文未改） |
| 最近提交 | 见本迭代收口提交（main）；上一提交 IT-018（`06da09c`） |
| 验证状态 | 纯文档 L0（无代码 / 素材 / 配置改动）；取证文档 `docs/evidence/art/IT-019-visual-review.md`；`art_checks.py` exit 0 `all_ok= 1`；门禁 G1–G12 通过 |

## 2. 本版改了什么

- **观感反馈记录**：新增 `docs/evidence/art/IT-019-visual-review.md` —— 用户 4 条观感反馈（每条第含用户原话、定位、证据命令 + 输出 + 退出码、下一轮处理方向）+ 3 项遗留（F8 `CombatBridge.WeaponHold` 补测、`boss_c2_e.jpg` 源图偏糊、商人 4 帧冻结基线）。
- **本交接**：新增 `docs/handoff/IT-019-visual-review-record.md`；`docs/handoff/README.md` 仅追加 IT-019 索引行；`docs/design/roguelike-assets.md` 仅 Appendix `### Iteration` 追加 IT-019 一行。
- **轮次性质**：L0 纯记录（用户 2027-01-02 拍板：本轮只记录观感问题与证据即收口，改图放下一迭代）；无代码、脚本、素材、配置改动；`shared/data/**`、`client/**` 未动。
- **规则 / 版本**：`rules_version` 4 不变、`protocol_version` 0.1.0 不变、`internal_version` dev.18 → dev.19、`next_iteration_id` IT-019 → IT-020；不改写历史交接与历史条目。

## 3. 验证与证据

- 取证复跑（仓库根执行）：`git hash-object` 主角 8 张源图与 8 张 idle 帧哈希两两不同（exit 0）；`git hash-object` IT-018 帧图总量 28、Player 帧 48（exit 0）；`git log --oneline -2` 定位 IT-018 删除斜向帧提交 `06da09c`；`(Get-ChildItem client/Art/Sprites -Filter "merchant_idle_*.png").Count` = 4；`git grep -n -E "WeaponHold" -- client docs shared` 命中 `CombatBridge.cs:213`；`Select-String -Path client/Core.Tests/*.cs -Pattern "WeaponHold"` 命中 0。
- 检查脚本：`python art/scripts/art_checks.py` → exit 0、`all_ok= 1`（未改素材 / 脚本）。
- 文档校验：`docs/handoff/IT-019-visual-review-record.md` ≤120 行、六节齐全、含「新会话开工指令」；`docs/evidence/art/IT-019-visual-review.md` 命中「俯视」「8 方向」「单手」「左方向」「下方向」；改动面仅 4 个允许文件（另 `version.json` 状态收口）。
- 证据路径：`.delegations/research/IT-019-visual-feedback.md`、`docs/evidence/art/IT-019-visual-review.md`、`.cache/iterations/IT-019-{s0,contract}.md`。
- 门禁 G1–G12 通过。

## 4. 遗留与风险

- 用户观感反馈 4 条（下一迭代处理）：① 全俯视太丑，想改《宝可梦：黑》式视角（= 3/4 斜俯视，与 `art/ART.md:13/24/46/559/571/581` 的「正上方 90°、禁止 3/4」直接冲突，属大改）；② 改回 8 方向；③ 主角单手 / 双手武器样式雷同（同模型同前缀同后处理，仅主体描述不同）；④ 玩家左方向 / 下方向样式不太对（w / s 源图与挂点表口径待人工看图确认）。
- F8：`CombatBridge.WeaponHold`（`client/CombatBridge.cs:212-223`）4 个回落分支未加单测（P3 遗留）。
- `boss_c2_e.jpg` 源图偏糊（按现状出帧）；商人 4 帧冻结基线（现行管线无法字节复现，重出需另立任务）。
- IT-018 候选 1「子弹只朝枪口方向发射」仍未启动。
- 待核对：IT-018 交接 §2 写「删除旧 `.import` 228」，`git show --name-status 06da09c` 实测 221（差 7 条）。
- 录帧前需重新编译 C# 程序集（`dotnet build client/Client.csproj`）；外来 5 项（3 个 scheduler 文件 + `draw_actors.py` / `draw_merchant.py`）未提交、不改动。

## 5. 下一步

- `next_iteration_id`：IT-020；`下一次应复制阶段：S0`。
- 相关路径：`docs/handoff/IT-019-visual-review-record.md`、`docs/evidence/art/IT-019-visual-review.md`、`art/ART.md` 5.0.0、`docs/design/roguelike-assets.md` 3.0.0。
- 候选方向（≥2，标首推）：
  1. **首推**：IT-020 — **观感返工：视角改《宝可梦：黑》式（3/4 斜俯视）+ 恢复 8 方向 + 单手 / 双手武器样式差异 + 左 / 下方向修正**。范围：`art/ART.md` 视角 / 方向 / 手部规格 + `build_actor_frames.py` / `art_checks.py` / `check_art_metrics.py` + `client/main.gd` 方向表与 `_hand_offset` + 全部源图重出与帧重生成（4 项同属观感，建议同批或拆版本）；级别 L2（方向与视角破坏性变更，触阈值重校准）；风险高；S0 需先由用户拍板斜俯视角度、Q 版头身比、场景是否同步改透视、单手 / 双手差异化方式。
  2. IT-020 候选：**子弹只朝枪口方向发射**（IT-018 交接 §5 候选 1，原话「以后发射子弹只能是枪口方向」）；范围：开火 / 子弹方向与自动瞄准逻辑（`client/Core/**` 或 `CombatBridge` + `main.gd`）、`docs/design/combat-loop.md`；L1/L2（若触结算 / 确定性则 L2）；风险中；需 S1 调研影响面。
  3. IT-020 候选：**遗留清理（F8 补测、`boss_c2_e` 源图、商人 4 帧）**；范围：`client/Core.Tests/` 补 `WeaponHold` 断言、重出 `boss_c2_e.jpg`、商人 4 帧另立任务；L1；风险低。

## 6. 不要做

- 不在未拍板前改视角规格 / 重出源图 / 恢复 8 向；不改 `shared/data`、`client/**` 结算与随机逻辑、`rules_version` 不变。
- 不把源图 / 样片放进 `client/Art/Sprites/`；不手写 `.import`；不重出商人 4 帧除非另立任务。
- 不改写历史交接、历史契约、历史 Iteration / Decision 条目；不写语雀；不升发布版本 / 不打 tag。
- 不提交外来 5 项（3 个 scheduler 文件 + `art/scripts/draw_actors.py`、`draw_merchant.py`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-019-visual-review-record.md；4) docs/evidence/art/IT-019-visual-review.md；5) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）；6) IT-019 交接 §5 的下一迭代候选清单。
确认：分支 main、git status --short、iteration_id=IT-019（下一号见 next_iteration_id=IT-020）、internal_version=v0.1.0-dev.19、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-020（首推候选：观感返工，先请用户拍板视角 / 8 方向 / 单手双手差异 / 左下方向）。
```
