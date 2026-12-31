# IT-009 交接：全部素材改 Qwen 出图与后处理（ai-art）

- 迭代号：IT-009（ai-art）｜ 内部版本：v0.1.0-dev.9 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-01

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-009 |
| next_iteration_id | IT-010 |
| internal_version | v0.1.0-dev.9 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-009-ai-art.md |
| 设计文档 | `art/ART.md` 4.0.0、`docs/design/roguelike-assets.md` 2.0.0、`docs/design/roguelike-core.md` 0.4.4 |
| 最近提交 | IT-009 收口提交（同提交，收口并推送 origin/main） |
| 验证状态 | Review 通过（P0/P1=0，P2=2，P3=9）；qa-scoped 通过 10/10；qa-full 不触发（未触及 §6.4 清单）；录帧 20 帧 1152×648 断言全过，人工视觉未确认；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 配置 / schema | 零改动（`shared/data/**` 0 diff，`rules_version` 保持 4） |
| 素材 | 455 张素材清单改 Qwen-Image 2512 出图 + 后处理（实际 diff 452 张；3 张界面填充条 `ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill` 按规格锁定行剖面覆盖，字节与旧文件相同）；角色走定稿参考 + 脚本重调；地铁图块 5 张重出降噪；`client/Art/Sprites/**` 452 张 + 3 张地铁重出 |
| 脚本 | 新增 `art/scripts/art_checks.py`、`art_postprocess.py`、`build_{tiles_subway,scene_street,props_street,doors,weapon_hands,ui}_qwen.py`；改 `check_art_metrics.py`（T3/T4/T5/T6-B）、`draw_actors.py` / `draw_merchant.py`（路线③定稿参考重调）；12 个旧脚本历史标注 |
| 文档 | `art/ART.md` 4.0.0、`docs/design/roguelike-assets.md` 2.0.0、`docs/design/roguelike-core.md` 0.4.4；`docs/evidence/art/IT-009-b1.md` / `b2.md` / `b3.md` + `IT-009-dinggao/` |
| 规则 / 版本 | `internal_version` → v0.1.0-dev.9；`rules_version` 保持 4；`protocol_version` 0.1.0 不变；发布版本无 |

规模三数：477 文件 / 1157 有效行 / 7 模块 / 资产 452（455 张清单含 3 张字节相同）。

## 3. 验证与证据

- Review（只读）：**通过**，P0/P1=0，P2=2，P3=9（不阻断）。报告 `.delegations/research/IT-009-review.md`。
- QA：qa-scoped **10/10 通过**；qa-full 不触发（理由：未触及 §6.4 清单）；视觉录帧 20 帧 1152×648 断言全过；人工视觉确认未覆盖。
- 命令级证据：`check_art_metrics.py` / `art_checks.py` / `check_art_colors.py` / `run_acceptance.py` 全 exit 0；`--autoplay` 两次逐字一致 `Won` / `rooms_cleared=9` / `duration_ms=178060`；`shared/data` 0 diff、`rules_version=4`。
- 证据目录：`.cache/evidence/IT-009/`（`s4-d.md`、`acceptance.txt`、`qa-scoped.md`、`qa-visual.md`、`s7-gates.md`）。
- 门禁：G1–G12 通过（回执 `.cache/evidence/IT-009/s7-gates.md`）。

## 4. 遗留与风险

- R-1（P2）：`art/scripts/__pycache__/` 未被 `.gitignore` 覆盖，本轮按显式清单排除，后续补 `.gitignore`。
- R-2（P2）：3 张界面填充条由 `build_ui_qwen.py:95-108` 硬编码行剖面覆盖，Qwen 底图未参与、字节与旧文件相同（diff 实为 452 张）。
- 人工视觉确认未覆盖：待人工看 `client/Art/Sprites/` 新素材与 `.cache/shots/IT-009/`。
- P3 遗留：脚本输出头仍写 ART 3.7.0（含 `check_art_colors.py`）；`--selfcheck` 文档用法未实现；历史 `draw_scene_street.py` 仍被街景重建脚本依赖；锚点断言 `<8 px` 偏弱。
- 待确认登记：Q-17 / Q-18 / Q-19 / Q-20；既有遗留 Q-15 / Q-16 / Q-30 等。

## 5. 下一步

- `next_iteration_id`：IT-010；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关路径：`art/ART.md` 4.0.0、`docs/design/roguelike-assets.md` 2.0.0、`docs/design/roguelike-core.md` 0.4.4、`docs/handoff/IT-009-ai-art.md`、`.cache/evidence/IT-009/`、`docs/evidence/art/IT-009-b1/b2/b3.md`、`.delegations/research/IT-009-review.md`。
- 下一迭代候选方向（≥2）：
  1. 人工视觉复看与微调｜目标：新画风 452 张素材实机复看｜范围要点：`client/Art/Sprites/**`、`art/scripts`、`roguelike-assets.md`｜级别：L1｜风险：依赖用户看截图反馈。
  2. 数值与难度调参｜目标：按试玩与 autoplay 数据调整数值｜范围要点：`shared/data/*.json`、设计文档、`client/Core/**`｜级别：L2｜风险：需本人试玩反馈。
  3. 寻路体验打磨与 P3 清理｜目标：P3 遗留清理与验收脚本头统一｜范围要点：`client/Core/**`、`art/scripts/`、设计文档｜级别：L1｜风险：无依赖。
  4. 音效与反馈基础接入｜目标：关键事件基础音效｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜风险：需 S1 调研。

## 6. 不要做

- 不改 `shared/data/**`（除下一迭代契约）；不手写 `.import`。
- 不提交外来改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`。
- 不删旧程序化脚本（留档）；不启用 `pixel-art-xl`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-009-ai-art.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-009（下一号见 next_iteration_id=IT-010）、internal_version=v0.1.0-dev.9、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-010。
```
