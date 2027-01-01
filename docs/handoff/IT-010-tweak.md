# IT-010 交接：画面微调（tweak）

- 迭代号：IT-010（tweak）｜ 内部版本：v0.1.0-dev.10 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-01

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-010 |
| next_iteration_id | IT-011 |
| internal_version | v0.1.0-dev.10 |
| release_version | 无 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-010-tweak.md |
| 设计文档 | `art/ART.md` 4.1.0、`docs/design/roguelike-assets.md` 2.1.0、`docs/design/roguelike-core.md` 0.4.5 |
| 最近提交 | 见本迭代收口提交（main） |
| 验证状态 | Review 复审通过（P0=0 / P1=0 / P2=2 已处理 / P3=5 登记）；qa-scoped 通过 10/10；qa-full 不触发（未触及 §6.4 清单）；录帧 20 帧 1152×648 断言全过；人工视觉未覆盖 |

## 2. 本版改了什么

- 组 1 亮度层次：13 帧敌人背面提亮（角色最小亮度 21.71 → 25.75 ≥ 墙 24.51 + 0.4），商人均值 59.01 → 48.06 ≤ 主角 52.29 − 2。
- 组 2 跨图风格：街道整图 13.37 / 0.580 / 2.46% / 1.062；门 4 张亮度 25.50–38.31、灯条 5.13–5.71%、噪点 0–0.24%；楼 6 张亮度 6.63–10.64、与街景重合 5 色；地铁 decor/wall 噪点 0%。
- 组 3 主角朝向与节奏：主角相邻方向 XOR 0.1380 / 镜像差 0.2367；enemy_b 质心极差 4.07、待机帧差 0.228；商人循环 0.220/0.134/0.234/0.135（max/min 1.75）。
- 组 6 车辆俯视 12 张：`sym_tb` 0.945–0.986，两轮 48 raw 自动筛选。
- 组 4 界面与图标、组 5 检查脚本与文档欠账：按用户 2027-01-01 拆版拍板回退并移至 IT-011。
- 文档：`art/ART.md` 4.1.0、`docs/design/roguelike-assets.md` 2.1.0、`docs/design/roguelike-core.md` 0.4.5（§10 追加 IT-010 收口行）。
- 规模三数：计入 8 文件 / 589 有效行 / 2 模块；资产 159 张（允许闭集 438）；文件清单分类见 `.cache/iterations/IT-010-contract.md` §1。
- 规则 / 版本：不改玩法与 `shared/data/**`，`rules_version` 保持 4，`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立）：首轮「需修复」（P1×3 / P2×5）→ 拆版修 P2 后**复审通过**，P0=0 / P1=0 / P2=2（已处理）/ P3=5（登记）。
- QA：结论原话「**通过，10/10**」（qa-scoped 独立复算 Q-01～Q-10）；qa-full 不触发（`shared/data` / `client/Core` / `rules_version` 0 diff）。
- 命令级证据：旧版三检查脚本 `check_art_metrics.py` / `art_checks.py` / `check_art_colors.py` 全 exit 0；独立复算 `s4e_audit.py` SUMMARY AC-1/2/3/8/9 全 PASS；`godot --headless --path client --import` 476→476 无新增 `.import`；`--quit-after 120` 零报错；`--autoplay` 两次逐字一致 `Won / rooms_cleared= 9 / duration_ms= 178060`；录帧 20 帧 1152×648 断言全过。
- 证据路径：`.cache/evidence/IT-010/{s4-e.md,acceptance.txt,qa-scoped.md,s5-fix.md,car_screen.log,s7-gates.md}`、`.delegations/research/IT-010-{audit-spec,audit-metrics,audit-evidence,orient-audit,review}.md`、`docs/evidence/art/IT-010-b1.md`、`.cache/shots/IT-010/`。
- 人工视觉未覆盖（待用户看截图）：全部素材观感、车俯视语义 6b、Q-32～Q-37（楼透视 / 门俯视 / 地铁俯视 / 门开口变窄 / 街景换色 / 楼 5 色映射）。

## 4. 遗留与风险

- 移交 IT-011 待补项（组 4 + 组 5 全部）：界面 2 张 / 图标 13 张 / 手部 1 张、`tweak_icons.py`、三检查脚本新断言与实测改造（含 AC-3 / AC-8 常设断言）、`.gitignore`、`roguelike-assets.md` §13 欠账；实现与证据见 `.cache/evidence/IT-010/s4-b.md` 与 `s4-d.md`。
- 审阅 P3 遗留：F-11 / R-03（`build_tiles_subway_qwen.py:399` 硬编码 `target=24.5` 且 `seam_safe_fix` 重复调用）、F-13 / R-04（`draw_actors.py:128` `_mods` docstring 未同步）、R-06（`s4-e.md` 备注文字）。
- `art/scripts/__pycache__/` 未被忽略（提交按显式清单，勿纳入 `.pyc`；IT-011 恢复 `.gitignore`）。
- Q-15～Q-22 部分随 IT-011 关闭。
- 人工视觉待用户确认：Q-35 门开口变窄、Q-36 街景换色、Q-37 楼 5 色映射、车俯视 6b 语义。
- S5 拆版事件：组 4 / 组 5 已用检查点回退，契约 §11 有修订记录（以 §11 为准）。

## 5. 下一步

- `next_iteration_id`：IT-011；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-010-tweak.md`、`.cache/iterations/IT-010-contract.md`、`art/ART.md` 4.1.0、`docs/design/roguelike-assets.md` 2.1.0、`docs/design/roguelike-core.md` 0.4.5、`.cache/evidence/IT-010/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：IT-011 = 组 4 界面与图标统一 + 组 5 检查脚本与文档欠账｜L1｜无外部依赖，实现与证据已在 `.cache/evidence/IT-010/s4-b.md` / `s4-d.md`｜风险：低。
  2. 数值与难度调参｜L2｜范围：`shared/data/*.json`、设计文档、`client/Core/**`｜风险：需试玩反馈。
  3. 音效与反馈基础接入｜L1｜范围：`client/` 音频资源与 `main.gd`｜风险：需 S1 调研。
  4. P3 清理与参数化｜L1｜范围：`build_tiles_subway_qwen.py` / `draw_actors.py` 注释与参数｜风险：无依赖。

## 6. 不要做

- 不改 `shared/data/**`（除下轮契约）；不手写 `.import`。
- 不提交外来 6 个改动、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`。
- 不删旧程序化脚本（`draw_scene_street.py` 仍被依赖）；不启用 `pixel-art-xl`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`；不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-010-tweak.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-010（下一号见 next_iteration_id=IT-011）、internal_version=v0.1.0-dev.10、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-011。
```
