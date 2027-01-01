# IT-012 交接：人工视觉复看与待确认项处置（review-followup）

- 迭代号：IT-012（review-followup）｜ 内部版本：v0.1.0-dev.12 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-01

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-012 |
| next_iteration_id | IT-013 |
| internal_version | v0.1.0-dev.12 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-012-review-followup.md |
| 设计文档 | `art/ART.md` 4.2.1、`docs/design/roguelike-assets.md` 2.2.1、`docs/design/roguelike-core.md`（§10 追加 IT-012 行） |
| 最近提交 | 见本迭代收口提交（main） |
| 验证状态 | Review 通过（P0/P1/P2=0，P3=4 登记）；qa-scoped 通过 10/10（人工视觉 4 项未覆盖）；三脚本 exit 0 `all_ok= 1`；独立复算 `audit_ok= 1`；`--autoplay` 两次一致；录帧 20 帧 1152×648 |

## 2. 本版改了什么

- 组 1 图标框底：`client/main.gd` 两处图标框底色改为 `UI_COLOR_FACE` = `#1d2836`（技能选择卡、商店商品卡），13 张图标与 2 张界面底板字节未动。
- 组 2 冲锋枪手部图重做：`weapon_smg_hand.png` 程序化重建（opaque 100 / 亮度 15.43 / 9 色 / 含 `#0090a8`）；握把行与枪口 (14,8) 不变；pistol / shotgun 字节未动。
- 组 3 门开口恢复：`DOORWAY_OPEN = (17, 46)`、`SAME_MIN` 0.840；门 open 2 张重出（同框率 84.3% / 84.5%），closed 2 张字节未动。
- 组 4 街景 / 楼 / 地铁：街景去散点改连续霓虹灯带（霓虹 2.51%、孤立簇 ≤2 px = 0）；楼 6 张取消 5 色映射保持原色并正俯视重画；地铁 5 张正俯视重画（去小蓝点）。
- 文件清单摘要：代码 8（`client/main.gd` 与 `art/scripts/{art_checks,build_doors_qwen,build_props_street_qwen,build_scene_street_qwen,build_weapon_hands_qwen,check_art_colors,check_art_metrics}.py`）；素材 15 张 PNG（smg 1 + 门 open 2 + 楼 6 + 地铁 5 + 街景 1）；文档 2（`art/ART.md` 4.2.1、`docs/design/roguelike-assets.md` 2.2.1）；新增 `docs/evidence/art/IT-012-b1.md`；`version.json`；交接。
- 文档：§13 Q-30 / Q-32 / Q-34 / Q-35 / Q-37 关闭（附实测），Q-33 / Q-36「通过关闭」。
- 规模三数：计入 8 文件 / 434 有效行（+376 / −58）/ 2 模块（`art/scripts`、`client`）；资产 15 张 PNG；超试运行阈值（400 行）未超 2×（800 行 / 30 文件），审查确认「接受，不拆版本」；口径见 `.cache/iterations/IT-012-s4.md` §4 与 `.delegations/research/IT-012-review.md` §5。
- 规则 / 版本：不改玩法与 `shared/data/**`，`rules_version` 保持 4，`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立）：结论原话「**通过**」，P0 = 0 / P1 = 0 / P2 = 0（F-01 已修复并复审关闭）/ P3 = 4（F-02～F-05 登记）。
- QA：`qa-scoped` 结论原话「**通过**」，10 / 10（人工视觉 4 项未覆盖不并入分母）；`qa-full` 不触发（未触 §6.4 核心清单）。
- 命令级证据：三脚本 `art_checks.py` / `check_art_metrics.py` / `check_art_colors.py` 均 exit 0，`art_checks.py` 输出 `all_ok= 1`；独立复算 `s4f_audit.py` 与 `qa_recompute.py` 均 exit 0（`audit_ok= 1`）；`--import` `.import` 477→477（Sprites 476→476）；`--quit-after 120` 零报错；`--autoplay` 两次日志 md5 一致（`Won / rooms_cleared= 9`）；负例三脚本 exit 1/1/1；录帧 20 帧 1152×648 `frames_ok= 1`。
- 证据路径：`.cache/evidence/IT-012/{s4-a..g.md,acceptance.txt,s4f_audit.py,qa-scoped.md,qa_recompute.py}`、`docs/evidence/art/IT-012-b1.md`、`.cache/shots/IT-012/`、`.delegations/research/IT-012-review.md`。
- 人工视觉 4 项标 `未覆盖（待人工看截图）`：smg 新造型、楼 6 张 / 地铁 5 张正俯视观感、街景连续霓虹观感、图标框底 `#1d2836` 观感。

## 4. 遗留与风险

- 人工视觉 4 项待用户看截图确认（不阻塞收口、阻塞发布）。
- S5 P3 登记：F-02（`build_weapon_hands_qwen.py:132` docstring 弹匣宽度描述）、F-03（`build_props_street_qwen.py:439` 重复读街景 / 未消费字段）、F-04（`art_checks.py:1102` 输出头未加 IT-012）、F-05（`build_scene_street_qwen.py:119` `+3` 魔数）。
- QA 2 条 Nit：① 基线 §2 未收录车 12 张 md5（改用 git HEAD blob 比对，0 mismatch）；② 契约 AC-7 的 `props_ok= 18` 为笔误（实际 `prop_anchor_ok= 18` 等）。
- 文档旧「待落盘」措辞：`art/ART.md` / `roguelike-assets.md` 中 IT-010 组 1/2/3/6 与 IT-003 历史段落（遗留，非本轮范围）。
- 外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交。

## 5. 下一步

- `next_iteration_id`：IT-013；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-012-review-followup.md`、`.cache/iterations/IT-012-contract.md`、`art/ART.md` 4.2.1、`docs/design/roguelike-assets.md` 2.2.1、`docs/design/roguelike-core.md`、`.cache/evidence/IT-012/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：检查脚本 P3 清理与自动化回归固化｜L1｜范围：`art/scripts/*.py`、新增 `tests/` 或 `tools/`、`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`｜无外部依赖，风险低｜理由：清 F-02～F-05 + 固化反回归用例，防后续回退。
  2. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`、设计文档｜依赖试玩反馈，风险中。
  3. 音效与反馈基础接入｜L1｜范围：`client/` 音频资源与 `main.gd`｜需 S1 调研，风险中。

## 6. 不要做

- 不改 `shared/data/**`（除下轮契约）；不手写 `.import`。
- 不提交外来 6 改动、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`。
- 不写语雀；不升发布版本 / 不打 tag；不 `git add -A`。
- 不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-012-review-followup.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-012（下一号见 next_iteration_id=IT-013）、internal_version=v0.1.0-dev.12、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-013。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-012-review-followup.md
