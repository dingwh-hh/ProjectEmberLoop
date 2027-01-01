# IT-014 交接：画面微调第三轮（visual-tweak-r3）

- 迭代号：IT-014（visual-tweak-r3）｜ 内部版本：v0.1.0-dev.14 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-014 |
| next_iteration_id | IT-015 |
| internal_version | v0.1.0-dev.14 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-014-visual-tweak-r3.md |
| 设计文档 | `art/ART.md` 4.4.0、`docs/design/roguelike-assets.md` 2.4.0、`docs/design/roguelike-core.md`（§10 追加 IT-014 行） |
| 最近提交 | 见本迭代收口提交（main） |
| 验证状态 | Review 通过（P0=0 / P1=0 / P2=3 已修 F1–F3 / P3=5 登记为 Q-44）；qa-scoped 通过 10/10（人工视觉观感 `未覆盖（待人工看截图）`）；三脚本 exit 0 `all_ok= 1`；headless exit 0 零报错；autoplay 两次 md5 一致；录帧 20 帧 1152×648；独立复算 `recompute_ok= 1`；门禁 G1–G12 全过 |

## 2. 本版改了什么

- 楼（6 张）：01 / 04 号屋顶最外 1 圈改同色系亮一档 1 px 描边（四边 1 px 亮度均值 16.73 / 12.09、`lum<12` 占比 0.0%）；6 栋统一 `#161d2b` 自然投影（本体掩码右下平移 (4,4) ∩ 右/下留白靠内 4 px、最外 4 px 透明、画布 / 锚点不变）；02 / 03 / 05 / 06 本体逐像素不变；车 12 张仍无阴影。断言：`prop_shadow_ok= 6`、`prop_roof_ok= 2`、`prop_body_baseline_ok= 4`、`prop_anchor_ok= 18`、`prop_car_margin_ok= 12`、`shadow_shape= 1`。
- 街景（1 张）：删 4 块条状 `NEON_SIGNS`、保留灯箱 `(353,60,25,16)`，新增 4 组 20×20 成组方形橱窗灯（2×2 窗格 `#4fd6de` / `#a7eaee`）坐标 `(68,4)`、`(616,4)`、`(224,513)`、`(584,513)`；实测 neon_px 4591 / 占比 0.886% / 簇 79 / 单簇 4–400 / 孤立 0 / 亮度 12.21 / 饱和 0.580 / 网格比 1.371；门禁常量不变；`scene_neon_layout_ok= 1`。
- 图标（7 张）：4 张技能 + 3 张 buff 提亮（亮度均值 68.20–76.05、`lum<25` 占比 0.0–8.6%、`icon_bright_ok= 1`）；不改 `client/main.gd`，其余图标与武器图未动。
- 文件清单：代码 4（`art/scripts/{art_checks,build_props_street_qwen,build_scene_street_qwen,tweak_icons}.py`）；素材 14 张 PNG（6 楼 + 街景 + 7 图标）；文档 2（`art/ART.md` 4.4.0、`docs/design/roguelike-assets.md` 2.4.0）+ `docs/design/roguelike-core.md` §10 追加行；`version.json`；交接（本文件）。
- 规模三数（登记，用户 2027-01-02 拍板「接受并登记」）：计入 4 文件 / 918 有效行（+784 / −134）/ 1 模块（`art/scripts`）；资产 14 张 PNG；文档 2 文件（`art/ART.md` +33/−10、`roguelike-assets.md` +26/−15）+ `roguelike-core.md` §10 +1 行；`version.json` +4/−4。超 2 倍报警线（800 行）已由用户裁定接受并登记；未超文件数阈值（15）。理由：3 项改动共用一个断言脚本，新增断言与确定性提亮算法集中在 `art_checks.py` / `tweak_icons.py`。
- 规则 / 版本：不改玩法、`shared/data/**`、`client/Core/**`、`client/main.gd`；`rules_version` 保持 4，`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立，`.delegations/research/IT-014-review.md`）：结论原话「**通过**」，P0 = 0 / P1 = 0 / P2 = 3（F1–F3 已修，见 `s5-fix.md`）/ P3 = 5（F4–F8 登记为 Q-44）。
- QA：`qa-scoped` 结论原话「**通过**」，10 / 10；未覆盖：人工视觉观感 `未覆盖（待人工看截图）`（截图 `.cache/shots/IT-014/frame00000000..19.png`）、负例复跑、autoplay 双跑（沿用既有证据）。
- 命令级证据：`art_checks.py` / `check_art_metrics.py` / `check_art_colors.py` 三脚本 exit 0、`all_ok= 1`（`color_bad= 0`、`color_checked= 415`、`noise_ok= 1`、`dark_base_ok= 1`）；`godot --headless --path client --quit-after 120` exit 0 零报错；`--autoplay` 两次日志 md5 一致（`EB8FDBDAA73EBD9BD8406E90A6F8B597`）；录帧 20 帧 1152×648 `frames_ok= 1`；`recompute.py` exit 0 `recompute_ok= 1`；`tweak_icons.py --check` exit 0 `changed= 0`；门禁 G1–G12 全过。
- 负例：AC-1.1 / AC-2.1 / AC-3.1 与 F3 门禁常量负例（`SCENE_NEON_PCT_RANGE[0]=0.5` → `gate_consts_not_loosened=0`、exit 1，还原后 exit 0）均已有日志，见 `s4-a.md` / `s4-b.md` §7 / `s4-c.md` / `s5-fix.md`。
- 证据路径：`.cache/evidence/IT-014/{s4-a,s4-b,s4-c,s4-d,s4-e,s5-fix,s5-fix-doc,s5-fix-verify,qa-scoped,s7-handoff}.md`、`.cache/shots/IT-014/`、`.delegations/research/IT-014-review.md`。

## 4. 遗留与风险

- 人工视觉观感待确认：三项观感（01 / 04 无屋顶黑圈、6 栋投影自然统一；4 根粗蓝条消失、新霓虹形式不同且不丑；7 张图标变亮），确认前不得写「视觉通过」；截图 `.cache/shots/IT-014/frame00000000..19.png`。
- Q-41 余量仍薄：霓虹占比 0.886% / 下限 0.8%（余 ≈ 443 px）、簇 79/80、单簇 2 簇顶满 400、亮度 12.21/12.0。
- Q-44（Review F4–F8，P3，登记于 `docs/design/roguelike-assets.md` §13，S7 文档任务落盘）：向量化与定位输出、`report` 空掩码保护、掩码尺寸推导、01/04 本体内部基线锁定、文档补记 `y=512` 描边线口径。
- 外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交。

## 5. 下一步

- `next_iteration_id`：IT-015；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-014-visual-tweak-r3.md`、`.cache/iterations/IT-014-contract.md`、`art/ART.md` 4.4.0、`docs/design/roguelike-assets.md` 2.4.0、`docs/design/roguelike-core.md` §10、`.cache/evidence/IT-014/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → 确认分支 main → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：检查脚本 P3 清理与自动化回归固化｜L1｜范围：`art/scripts/*.py`、新增 `tests/` 或 `tools/`、设计文档｜风险低｜理由：清 IT-013 F-3～F-6 与 IT-014 F4–F8，并固化回归用例，防后续回退。
  2. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`｜依赖试玩反馈，风险中。
  3. 音效与反馈基础接入｜L1｜范围：`client/` 音频与 `main.gd`｜需 S1 调研，风险中。

## 6. 不要做

- 不改 `shared/data/**`、`client/Core/**`、`client/main.gd`；不手写 `.import`。
- 不提交外来 6 改动、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。
- 不写语雀；不升发布版本 / 不打 tag。
- 不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-014-visual-tweak-r3.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-014（下一号见 next_iteration_id=IT-015）、internal_version=v0.1.0-dev.14、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-015。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-014-visual-tweak-r3.md
