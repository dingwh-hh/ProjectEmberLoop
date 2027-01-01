# IT-011 交接：界面与图标统一 + 检查脚本与文档欠账（ui-icons-checks）

- 迭代号：IT-011（ui-icons-checks）｜ 内部版本：v0.1.0-dev.11 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-01

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-011 |
| next_iteration_id | IT-012 |
| internal_version | v0.1.0-dev.11 |
| release_version | 无 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-011-ui-icons-checks.md |
| 设计文档 | `art/ART.md` 4.1.1、`docs/design/roguelike-assets.md` 2.1.1、`docs/design/roguelike-core.md`（§10 追加 IT-011 行） |
| 最近提交 | 见本迭代收口提交（main） |
| 验证状态 | Review 通过（P0=0 / P1=0；P2 F-01 已修、F-02 已修，P3=6 登记）；qa-scoped 通过 10/10（人工视觉项未覆盖）；qa-full 不触发；录帧 20 帧 1152×648 断言全过；人工视觉未覆盖 |

## 2. 本版改了什么

- 组 4 界面与图标统一：
  - 4a 界面 2 张面底色 `#1d2836` 占 opaque 88.8%（`ui_choice_card`）/ 94.3%（`ui_shop_row`），`#24313f` 0.0%。
  - 4b 13 张图标（skill 10 + buff 3）：亮度 42.93–79.92、霓虹 12.5–37.9%、8–23 色、2 px 安全边 + 二值 alpha；9 张改写、4 张已达标字节未改（`skill_damage_percent` / `skill_fire_rate_percent` / `skill_xp_gain_percent` / `buff_armor`）。
  - 4c `weapon_smg_hand` 程序化重建：亮度 13.77、opaque 109、8 色，握把 / 枪口 (14,8) / 青系主色不变；`weapon_pistol_hand`、`weapon_shotgun_hand` 字节未变。
- 组 5 检查脚本与文档欠账：
  - `art_checks.py`：65 个锁定字段 + `all_ok= 1` 聚合；`prop_anchor_ok` 收紧为严格 bbox `== 0`。
  - `check_art_metrics.py` 实测化：实测墙 24.51 → 阈值 24.91、412 帧、角色最小 25.75、below 0。
  - 三脚本输出头统一 `art/ART.md 4.1.0`；`.gitignore` 增 `__pycache__/` 与 `*.pyc`。
  - `docs/design/roguelike-assets.md` §13 Q-15 / Q-18 / Q-19 / Q-22 关闭（附实测）+ 12 现役脚本名单。
  - 新增 `art/scripts/tweak_icons.py`（13 张图标确定性后处理，`--check` / `--out-dir`，幂等，不达标不写盘）。
- 文档：`art/ART.md` 4.1.1、`docs/design/roguelike-assets.md` 2.1.1、`docs/design/roguelike-core.md`（§10 追加 IT-011 行）。
- 规模三数：计入 7 文件 / 1347 有效行 / 2 模块；资产 12 张 PNG；超 2× 试运行阈值（30 文件 / 800 行），用户 2027-01-01 拍板「接受并登记」；口径见 `.cache/iterations/IT-011-contract.md` §6 与 `.delegations/research/IT-011-review.md` §7 / §8。
- 规则 / 版本：不改玩法与 `shared/data/**`，`rules_version` 保持 4，`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立）：结论原话「**通过**」，P0 = 0 / P1 = 0；P2 = 1（F-01 已修）/ P3 = 6（F-02 已修，F-03～F-07 登记）；第 2 轮复审确认通过。
- QA：结论原话「**通过**，10/10」（qa-scoped 独立复算 TC-01～TC-10，未覆盖项不并入分母）；qa-full 不触发（§6.4 清单 0 diff）。
- 命令级证据：`art_checks.py` / `check_art_metrics.py` / `check_art_colors.py` 三脚本 exit 0；独立复算 `.cache/evidence/IT-011/s4d_audit.py` ALL PASS；`godot --headless --path client --import` exit 0 无新增 `.import`（Sprites 476 → 476）；`--quit-after 120` 零报错；`--autoplay` 两次逐字一致 `Won / rooms_cleared= 9 / duration_ms= 178060`；素材清单 `png_files= 476`、`missing_import= 0`、`canvas_bad= 0`、`rgba_ok= 476`、`alpha_binary_ok= 476`、`nonempty= 476`、`color_bad= 0`；录帧 20 帧 1152×648 断言全过。
- 证据路径：`.cache/evidence/IT-011/{acceptance.txt,qa-scoped.md,s4-d.md,s5-fix.md,s7-gates.md}`、`docs/evidence/art/IT-011-b1.md`、`.cache/shots/IT-011/`、`.delegations/research/IT-011-review.md`。
- 人工视觉未覆盖（待用户看截图）：13 张图标亮度 / 霓虹观感、`weapon_smg_hand` 新造型、2 张界面面底色观感、Q-32～Q-37。

## 4. 遗留与风险

- 人工视觉待确认（不阻塞收口、阻塞发布）：上述 3 类观感 + Q-32～Q-37。
- S5 P3 遗留：F-03（`tweak_icons.py --out-dir` 合规图标仍重编码）、F-04（opaque 判定 `alpha > 0` 与 `>= 128` 混用）、F-05（脚本头 4.1.0 滞后文档 4.1.1，AC-5 锁定）、F-06（smg 阈值两处维护）、F-07（`build_ui_qwen.py` 先写后验，Pre-existing）。
- S6 建议固化用例 C-01～C-06（65 锁定字段 / negroot 三脚本 exit 1 / 不达标不写盘 / 476 张 MD5 快照 / autoplay 两次 MD5 一致 / 录帧 20 帧断言）。
- 文档旧措辞：`art/ART.md` / `roguelike-assets.md` 中组 1/2/3/6 段落「待落盘」（IT-010 遗留）。
- `art/scripts/__pycache__/` 已由 `.gitignore` 覆盖；外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交。

## 5. 下一步

- `next_iteration_id`：IT-012；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-011-ui-icons-checks.md`、`.cache/iterations/IT-011-contract.md`、`art/ART.md` 4.1.1、`docs/design/roguelike-assets.md` 2.1.1、`docs/design/roguelike-core.md`、`.cache/evidence/IT-011/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：检查脚本 P3 清理与自动化回归固化｜L1｜范围：`art/scripts/*.py`、新增 `tests/` 或 `tools/`、`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`｜无外部依赖，风险低｜理由：清 S5 P3（F-03～F-07）+ 落 S6 C-01～C-06 固化用例，防后续回退。
  2. 人工视觉复看与 Q-32～Q-37 处置｜L1｜范围：素材、`art/scripts/`、`docs/design/roguelike-assets.md` §13、`art/ART.md`｜依赖用户看截图确认，风险中。
  3. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`、设计文档｜依赖试玩反馈，风险中。
  4. 音效与反馈基础接入｜L1｜范围：`client/` 音频资源与 `main.gd`｜需 S1 调研，风险中。

## 6. 不要做

- 不改 `shared/data/**`（除下轮契约）；不手写 `.import`。
- 不提交外来 6 个改动、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`。
- 不删旧程序化脚本（`draw_scene_street.py` 仍被依赖）；不启用 `pixel-art-xl`。
- 不写语雀；不升发布版本 / 打 tag；不 `git add -A`。
- 不改写历史交接与历史评审记录；不把三脚本头 4.1.0 改 4.1.1（AC-5 锁定 4.1.0）。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-011-ui-icons-checks.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-011（下一号见 next_iteration_id=IT-012）、internal_version=v0.1.0-dev.11、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-012。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-011-ui-icons-checks.md
