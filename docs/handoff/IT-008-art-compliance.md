# IT-008 交接：美术遗留与合规（art-compliance）

- 迭代号：IT-008（art-compliance）｜ 内部版本：v0.1.0-dev.8 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-31

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-008 |
| next_iteration_id | IT-009 |
| internal_version | v0.1.0-dev.8 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-008-art-compliance.md |
| 设计文档 | `art/ART.md` 3.7.0、`docs/design/roguelike-assets.md` 1.1.0、`docs/design/roguelike-core.md` 0.4.3、`docs/design/enemy-hurt.md` 0.5.2、`docs/design/combat-loop.md` 0.3.9 |
| 最近提交 | IT-008 收口提交（同提交，`IT-008` 收口并推送 origin/main） |
| 验证状态 | Review 复审通过（P0/P1=0，P2=2，P3=7）；qa-scoped 12/12=100%；qa-full 未触发（未触及 §6.4 清单）；视觉录帧 20 帧断言通过，人工视觉确认未覆盖（待人工看截图）；G1–G12 通过 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 配置 / schema | 零改动（`shared/data/**` 无 diff，`rules_version` 保持 4） |
| 素材 | 19 张现行素材由 Qwen-Image 2512 + Pixel-Art LoRA 重出：技能 10 + buff 3 + 武器 3 + 地铁图块 3（图块由原画出方案）；停用 `pixel-art-xl`（授权无法确认）；删除 6 张旧固定名兼容别名 png + 6 个 `.import`（`player_idle_01`、`enemy_a/b/c_hit_01`、`enemy_boss_c1/c2_hit_01`）；`merchant_idle_01.png` 保留；总数 482 → 476 |
| 代码 | `client/main.gd` 回退逻辑移除（缺帧走纯色占位）+ 版本注释同步 + 每帧重复绘制小开销合并；`client/CombatBridge.cs` 受击闪白查表改为字典缓存（O(1)） |
| 脚本 | `art/scripts` Nit 8 项修复（`draw_doors.py` / `draw_scene_props.py` / `draw_scene_street.py` / `draw_actors.py` / `check_art_metrics.py`）；新增 `art/scripts/check_art_colors.py`（接入 `roguelike-assets.md` §12.1 验收命令块） |
| 并行清单 | `scheduler/spec/ac.manifest.json`、`scheduler/spec/ac/roguelike/combat.json` 旧名断言同步 |
| 文档 | `art/ART.md` 3.7.0、`roguelike-assets.md` 1.1.0、`roguelike-core.md` 0.4.3、`enemy-hurt.md` 0.5.2、`combat-loop.md` 0.3.9 |
| 规则 / 版本 | `internal_version` → v0.1.0-dev.8；`rules_version` 保持 4；`protocol_version` 0.1.0 不变；发布版本无 |

文件清单计数：素材 19 改 + 12 删（+ 19 个 `.import`）；代码 2（`client/main.gd`、`client/CombatBridge.cs`）；脚本 6（含 1 新 `check_art_colors.py`）；清单 2；文档 5；`version.json` + 交接 2（`docs/handoff/IT-008-art-compliance.md` 新、`docs/handoff/README.md`）。

## 3. 验证与证据

- Review（只读复审）：**通过**，P0/P1=0，P2=2，P3=7（不阻断）。报告 `.delegations/research/IT-008-review.md`。
- QA：qa-scoped **12/12 = 100%**（`.cache/evidence/IT-008/qa-scoped.md`）；qa-full 未触发（未触及 §6.4 清单）；视觉录帧 20 帧 1152×648、相邻帧 md5 变化 19/不变 0、20 个 md5 互异（`qa-visual.md`）；人工视觉确认未覆盖（待人工看截图）。
- 命令级证据（`.cache/evidence/IT-008/acceptance-assets.txt`）：`png_files= 476`、`missing_import= 0`、`canvas_bad= 0`、`rgba_ok= 476`、`color_bad= 0`；`check_art_metrics.py` 五项全 1；`check_art_colors.py` 415/415 `color_bad= 0`；`dotnet test` 107 通过 / 0 失败 / 0 跳过；`godot --headless --path client --quit-after 120` exit 0 零报错；`--autoplay` 两次逐字一致 `result= Won`、`rooms_cleared= 9`、`duration_ms= 178060`。
- 性能基线前后对比：`.cache/evidence/IT-008/perf.md`（`draw_*` 调用点 99 不变、unused static 指标与行为一致性）。
- 其余证据：`art-19.md`、`tile-concept.md`、`code-verify.md`、`scripts-nit.md`、`spec-sync.md`。
- 模型与工作流记录（仓库外）：`art-pipeline/ComfyUI/models/`、`art-pipeline/workflows/txt2img-qwen-image-2512-v1.json`、`art-pipeline/scripts/09-qwen-batch.py` / `10-qwen-finalize.py`（不入库）。
- 规模三数：产品 10 文件 / 351 有效行 / 3 模块 / 资产 19 重出 + 12 删除 + 19 `.import`（未超 15/400/3 报警线；统计命令 `git diff --numstat -- client/main.gd client/CombatBridge.cs art/scripts/ scheduler/spec/...` + 新文件 75 行）。
- 门禁：G1–G12 通过（回执 `.cache/evidence/IT-008/s7-gates.md`）。
- 契约 / 设计记录：`.cache/iterations/IT-008-contract.md`、`IT-008-s0.md`、`s1.md`、`s2-answers.md`。

## 4. 遗留与风险

- Q-30：IT-008 视觉项未人工确认（待用户看 `client/Art/Sprites/` 19 张重出素材与 `.cache/shots/IT-008/` 录帧；L1 登记，不阻塞收口、阻塞发布）。
- Q-31：地铁图块霓虹占比 15.5% / 8.1% / 13.9% 高于原画方案建议值（硬门禁 ≤20% 通过）；原画 S6 已确认接受并登记（`tile-concept.md` §5）；S6 复看项：实机截图若 `floor_01` 紫色散点干扰剪影 / 弹幕则改判重出。
- Q-32：S5 剩余 P3（F-5 / F-6 / F-7 / F-9 / F-10 / F-11 / F-12）与性能 FPS / benchmark 测量缺口（`--print-fps` headless 无输出、`--benchmark-file` 编辑器专用），登记待后续。
- 既有遗留：Q-15 / Q-16 / Q-17~Q-29。
- `scheduler/spec/ac.manifest.json` 含外来未提交 hunk（未提交声明，非本轮改动不覆盖）。
- 仓库外 `art-pipeline/` 模型与工作流不入库；`art/scripts/__pycache__/` 为未跟踪忽略面。

## 5. 下一步

- `next_iteration_id`：IT-009；`下一次应复制阶段：S0 方向输入与澄清`。
- 相关文档 / 路径：`art/ART.md` 3.7.0、`docs/design/roguelike-assets.md` 1.1.0、`docs/design/roguelike-core.md` 0.4.3、`docs/design/enemy-hurt.md` 0.5.2、`docs/design/combat-loop.md` 0.3.9、`docs/handoff/IT-008-art-compliance.md`、`.cache/iterations/IT-008-contract.md`、`.cache/evidence/IT-008/`、`.delegations/research/IT-008-review.md`。
- 开工顺序：读 AGENTS.md → version.json → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates（本地缓存 `.cache/yuque/` 同名 `.md`）；确认分支 main、`git status --short`、`next_iteration_id=IT-009`、`internal_version=v0.1.0-dev.8`、`rules_version=4`；按 workflow-iteration-protocol S0 开始 IT-009。
- 下一迭代候选方向（≥2）：
  1. 数值与难度调参（首推）｜目标：按试玩与 autoplay 数据调整 Boss / 章节数值与奖励｜范围要点：`shared/data/*.json`、`docs/design/`、`client/Core/**`、测试｜级别：L2｜风险：需本人试玩反馈。
  2. 寻路体验打磨与 P3 清理｜目标：路径平滑与 Q-24~Q-29 / Q-17~Q-23 / Q-32 清理｜范围要点：`client/Core/**`、`client/Core.Tests/**`、设计文档｜级别：L1｜风险：无依赖。
  3. 音效与反馈基础接入｜目标：关键事件基础音效｜范围要点：`client/` 音频资源与 `main.gd`｜级别：L1｜风险：需 S1 调研。
  4. 新画风 19 张素材实机视觉复看与微调｜目标：按人工反馈微调重出素材或图块（Q-30 / Q-31）｜范围要点：`client/Art/Sprites/**`、`art/scripts`、`roguelike-assets.md`｜级别：L1｜风险：依赖用户看截图反馈。

## 6. 不要做

- 不改 `shared/data/**`（除下一迭代契约）；不手写 `.import`；不重启用 `pixel-art-xl`。
- 不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`；不 force push；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-008-art-compliance.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-008（下一号见 next_iteration_id=IT-009）、internal_version=v0.1.0-dev.8、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-009。
```
