# IT-004 交接：UI 视觉打磨第二批（方案 1 冷青·克制工艺风）

- 迭代号：IT-004（ui-polish2）｜ 内部版本：v0.1.0-dev.4 ｜ 发布版本：无 ｜ rules_version：1（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-30

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-004 |
| next_iteration_id | IT-005 |
| internal_version | v0.1.0-dev.4 |
| stage | S7 收口完成（stage=idle，待 S8 交接归档） |
| handoff | docs/handoff/IT-004-ui-polish2.md |
| 设计文档 | `docs/design/roguelike-assets.md` 1.0.0、`art/ART.md` 3.5.0 |
| 最近提交 | `IT-004: UI 视觉打磨第二批：方案 1 冷青·克制工艺风 (v0.1.0-dev.4)`（推送 `origin/main`） |
| 验证状态 | 独立 Review 通过（P0/P1=0；P2=4 已修订并登记 Q-15）；S6 QA 通过 10/10 = 100%（用户 2026-12-30 确认视觉定稿）；AC-A1~A18 全 PASS；AC-1~AC-7 通过；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| UI 素材 | 12 张 `ui_*` 同名同路径重出（画布不变；方案 1 十色硬边像素、二值 alpha、无抗锯齿；色数 ≤10 且全属方案 1 十色板；9 张框体四角 1 px 切角，3 张填充条全不透明）；素材 PNG 总数仍 **482** |
| 四页面布局 | `client/main.gd` 新布局：HUD 槽 `(16,16)` / `(16,40)` 240×16，HP/XP 文字移出条外 `(264,29)` 14 / `(264,53)` 12；Boss 条 `(400,16,160,16)` 内腔 `(414,20,132,7)`；三选一卡 240×248、x=96/360/624、y=176；商店四段式面板 `(224,104,512,336)`；结算面板 `(120,160,720,224)` 三行居中；XP 16 px 段 1:1 平铺 |
| 字体 | 引入 Fusion Pixel 12px Proportional zh_hans：`client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf` + `LICENSE-OFL.txt` + `LICENSE-MIT.txt`；`FontFile` + `antialiasing = NONE`（失败回落 fallback）；17 项名义字号不变 |
| 桥字段 | `client/CombatBridge.cs` 新增只读 `StockLevel(int)` / `StockDamage(int)`（商店副行 `Lv %d  DMG %d`）；不改 Core / shared / 配置 / 规则 |
| 脚本 | 新增 `art/scripts/draw_ui_hud.py`、`draw_ui_choice.py`、`draw_ui_shop.py`、`draw_ui_end.py`（确定性复跑 md5 一致） |
| 文档 | `docs/design/roguelike-assets.md` 1.0.0、`art/ART.md` 3.5.0（Q-7 关闭、Q-14 字体许可登记、Q-15 切角口径登记） |
| 规则 / 版本 | rules_version 不变（1）；`dotnet test` 47/0/0 不变；`client/Core/**`、`shared/**`、`client/Core.Tests/**`、`client/project.godot` 未改 |

## 3. 验证与证据

- Review（code-reviewer，只读）：结论 **通过**，P0/P1 = 0，P2 = 4（F-01 透明角口径 → 已修订并登记 Q-15；F-02/F-03/F-04 文档笔误与状态漏改已修订），P3 = 3（F-05~F-07 不阻塞）；改动 ⊆ 允许清单，越界 0 项。报告 `.delegations/research/IT-004-review.md`。
- QA（evaluator）：原 `qa-scoped.md` 结论「有条件通过」（自动化与契约 10/10 通过，AC-7 视觉项待人工）；用户 2026-12-30 确认视觉定稿（`question` 回复「确认定稿」）后 `qa-judge.md` 改判 **通过**，通过率 **10/10 = 100%**；Important = 0、Nit = 1（N-1 字体缺失 stderr 1 条 ERROR，回落 fallback，exit 0）、Pre-existing = 0；页面像素断言 96/96、代码行锚 112/112。
- 验收命令：`docs/design/roguelike-assets.md` §12.1 AC-A1~A18 全 PASS（`ui_ver_100= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`art_ver_350= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ok= 12`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`）；证据 `.cache/evidence/IT-004/acceptance-assets.txt`。
- 回归：`godot --headless --path client --quit-after 120` exit 0 无 `SCRIPT ERROR`/`Parse Error`/`ERROR:`；`--autoplay` exit 0 `result= Won`；`dotnet test` 47/0/0；4 个 `draw_ui_*.py` ×2 复跑 12 张 md5 一致且与仓库逐字节一致。
- 视觉取证：`.cache/shots/IT-004/`（16 张 960×540 桩截图 + 2 张特写 + 20 帧 1152×648）；用户 2026-12-30 确认视觉定稿。
- 门禁：G1–G12 通过（回执 `.cache/evidence/IT-004/s7-gates.md`）；提交 / 推送结果见 S7 回执（`origin/main`）。

## 4. 遗留与风险

- 待确认（`roguelike-assets.md` §13）：Q-1 `pixel-art-xl` 许可；Q-4 Boss 素材无运行时；Q-5 旧固定名兼容别名保留；Q-6 Boss 血条无真实运行时；Q-8 门贴图闭合环形态；Q-9 白闪近似蒙版；Q-13 白闪面积包络收尾；Q-14 字体许可登记；**Q-15** 切角口径（9 张框体切角 + 3 张填充条全不透明，AC-A18 未检切角）。
- QA N-1（Nit，不阻断）：字体文件缺失时引擎打印 1 条 `ERROR:` 日志，随后回落 fallback，exit 0。
- S5 P3 3 条（不阻塞）：F-05 XP 满条末段按 `fw` 裁源 15 px；F-06 旧 `draw_ui_shop_row.py` 仍与 `ui_shop_row.png` 同路径（误跑会覆盖）；F-07 字体 `.import` 默认 `antialiasing=1`，须经 `FontFile` + `antialiasing = NONE` 加载。
- 规模：有效代码 6 文件 ≈1030 有效行，超 2 倍阈值但属契约「单一自洽变更」（L1），理由见 S7 收口报告；资产面 12 张 png 另计；无待 CI 验证项。

## 5. 下一步

- `next_iteration_id`：IT-005；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关文档 / 路径：`docs/design/roguelike-assets.md` 1.0.0、`art/ART.md` 3.5.0、`.cache/iterations/IT-004-contract.md`、`.cache/evidence/IT-004/`、`.cache/shots/IT-004/`。
- 下一迭代候选方向（≥2）：
  1. 方向：章末 Boss 战程序实现（首推）｜目标：实现 boss 房、Boss 两阶段 4 种攻击、配置 JSON/schema 落盘与测试｜范围要点：`shared/data/*.json`、`client/Core/**`、`CombatBridge.cs`、`main.gd`、`Core.Tests/**`｜级别：L2｜依赖/风险：依赖 0.3.4 设计；触 Core 需 qa-full；Boss 动画/受击素材与 IT-004 新 Boss 血条已就绪｜推荐度：高。
  2. 方向：美术遗留与合规｜目标：`pixel-art-xl` 许可确认/替换 + 旧固定名兼容别名清理 + 脚本 Nit 整理 + 性能观察｜范围要点：`art/scripts`、`art/ART.md`、`main.gd`/`CombatBridge.cs`｜级别：L1｜推荐度：中。
  3. 方向：音效与反馈基础接入｜目标：关键事件基础音效（受击 / 购买 / 升级 / 胜负）｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜依赖：需 S1 调研 audio 现状｜推荐度：中。

## 6. 不要做

- 不修改 `client/Core/**`、`shared/**`（除下一迭代设计）；不删除旧固定名 7 张兼容别名与废止历史资产。
- 不手写/手改 `.import`；不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`。
- 不写语雀（本轮无对应语雀设计文档）；不升级发布版本 / 打 tag；不 `git add -A`；不 force push。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-004-ui-polish2.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-004（下一号见 next_iteration_id=IT-005）、internal_version=v0.1.0-dev.4、rules_version=1、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-005。
```
