# IT-017 交接：样片造型落地（AI 直出帧管线 + 主角打样 + 两项美术检测）

- 迭代号：IT-017（actor-restyle）｜ 内部版本：v0.1.0-dev.17 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-017 |
| next_iteration_id | IT-018 |
| internal_version | v0.1.0-dev.17 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-017-actor-restyle.md |
| 设计文档 | `art/ART.md` 4.9.0（§6.2 路线④ / §6.3 源图 / §9.1 两项检测）、`docs/design/roguelike-assets.md` 2.9.0（§5.2 主角来源 / §13 Q-48、Q-49）、`docs/design/roguelike-core.md` §10 IT-017 行 |
| 最近提交 | 见本迭代收口提交（main）；上一提交 IT-016（`b6e08f4`） |
| 验证状态 | Review 首轮「需修复」（P2=1）→ 修 F1+F2/F3/F4/F7/F8 → 复审「通过」（P0/P1/P2=0、P3=2 已接受/外来）；qa-scoped 首轮「有条件通过」→ 补 `merchant_ok` 打印 → 复判「通过」10/10（未覆盖 1 项=人工观感）；四脚本 exit 0；headless exit 0 零报错；门禁 G1–G12 通过 |

## 2. 本版改了什么

- **路线变更**：角色帧从路线③ 程序化近似（`draw_actors.py` / `draw_merchant.py`，已回退 S3 基线并标注历史）改为**路线④ AI 直出帧**——`amr/nano-banana-3` 逐角色逐方向出像素源图（`docs/evidence/art/IT-017-yangpian/player_<dir>.jpg` 8 张 + 既有 `merchant_front.jpg`；`selection.json` 记 `_player_dirs`）+ 新脚本 `art/scripts/build_actor_frames.py`（去背 `BG_DIST=14` / 裁切 / 硬边缩放 / 亮部加权色板量化 8–24 色 / 二值 alpha / 脚底阴影 / 枢轴 / 派生 idle·walk·hit / `--verify`）。
- **本轮只落主角 48 帧**（8 向 AI 直出，亮度对齐源图、显示正常）；**3 小怪 / Boss / 商人帧回退 S3 基线**（`git diff -- client/Art/Sprites/Enemies client/Art/Sprites/Boss` 空）；`enemy_boss_c2` 72 帧 md5 不变；素材总数仍 476。
- **新增两项自动检测**（`art/scripts/art_checks.py`，纳入 `all_ok`）：
  - 像素检测 `pixel_ok=`：逐帧不透明像素面积上下限、主体 bbox 尺寸与碰边被裁、非空、硬边、色数 8–24、画布 / 阴影 / 枢轴规格；
  - 主角方向动作一致性 `action_consistency_ok=`：方向间帧数、节奏、主体面积 / 高度、阴影、亮度、朝向语义（相邻方向 XOR 与质心极差覆盖全部 idle + walk 帧）。
- **阈值校准**（`art_checks.py` / `check_art_metrics.py`，Q-48）：`PLAYER_LUM_RANGE` (52,62)→(20,30)、商人亮度改绝对差 ≥2、新增 `PLAYER_LUM_FLOOR= 15.0`、`MIRROR_FLOOR["player"]` 0.22→0.45、`XOR_MIN` 0.10→0.20、`CENTROID_RANGE_MIN` 3.0→3.2、`IDLE_DIFF_RANGE` 0.25 上限；`enemy_a` 镜像差回退 0.222。
- **范围调整**：用户 2027-01-02 拍板 8→4 向 + 主角单手/双手两套帧（方案 2）+ 全角色批量与两项检测阈值重校准**拆 IT-018**（`.cache/iterations/IT-018-candidates.md`、`roguelike-assets.md` Q-49）。
- 文件清单：`art/scripts/build_actor_frames.py`（新）、`art/scripts/art_checks.py`、`check_art_metrics.py`、`art_selftest.py`、`client/Art/Sprites/Player/*.png` 48、`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`、`docs/evidence/art/IT-017-yangpian/`（8 源图 + selection.json）、`docs/evidence/art/IT-017-b1.md`、`version.json`、本交接、`docs/handoff/README.md`。
- 规则 / 版本：`rules_version` 4 不变、`protocol_version` 0.1.0、`internal_version` dev.16→dev.17。

## 3. 验证与证据

- Review（`.delegations/research/IT-017-review-s5b.md`、`.cache/iterations/IT-017-s5b.md`）：首轮「需修复」P2=1（F1 walk 帧朝向语义未覆盖）→ 修复后复审「通过」P0=0/P1=0/P2=0/P3=2（F5 T6 dirty 盲区已接受、F6 外来不提交）。
- QA（`.cache/evidence/IT-017/qa-scoped.md`、`.cache/iterations/IT-017-s6.md`）：首轮「有条件通过」（缺 `merchant_ok=` 打印）→ 补打印后复判「通过」10/10；未覆盖 1 项=人工观感「未覆盖（待人工看截图）」；`qa-full` 不触发。
- 命令级证据：`python art/scripts/art_checks.py` exit 0 `all_ok= 1`（`pixel_ok= 412`、`action_consistency_ok= 8`、`shadow_ok= 412`、`pivot_ok= 412`、`merchant_ok= 4`）；`check_art_metrics.py` / `check_art_colors.py` / `art_selftest.py` exit 0；`build_actor_frames.py --actor player --verify` PASS 48；`godot --headless --path client --quit-after 120` exit 0 零 `SCRIPT ERROR`；`git diff -- shared/data client/Core client/main.gd` 空；`c2_diff= 0`、`png_total= 476`、样片目录 `.import` 0；录帧 20 帧 1152×648（`.cache/shots/IT-017/`）。
- 证据路径：`.cache/iterations/IT-017-{s0,s1,s1b,s3-plan,s4,s4-rework,s5b,s6,contract,contract-v2,contract-v3}.md`、`.cache/evidence/IT-017/{s4-actors,s4-merchant,s4-checks,s4-runtime,qa-scoped}.md`、`docs/evidence/art/IT-017-b1.md`。
- 门禁 G1–G12 通过（本文件与提交后回填）。

## 4. 遗留与风险

- 人工观感（主角新帧 / 录帧）：`未覆盖（待人工看截图）`（不阻塞收口、阻塞发布）。
- P3 两项（已接受）：F5 `art_selftest.py` T6 对 dirty 素材存在盲区（Q-45 既有口径）；F6 工作区 3 个外来 scheduler 文件不提交。
- 其余角色（3 小怪 / Boss / 商人）仍为旧程序化基线，与新主角 AI 画风并存；IT-018 将全角色按路线④ 批量重出并改 4 向。
- 用户 2027-01-02 新需求待 IT-018 执行：8→4 向（n/e/s/w）、`enemy_boss_c2` 降 4 向、主角单手/双手两套帧（方案 2，4 向×2 套=48 帧）、两项检测阈值重校准（`.cache/iterations/IT-018-candidates.md`）。
- 外来 3 改动不提交、不改动。

## 5. 下一步

- `next_iteration_id`：IT-018；`下一次应复制阶段：S0`（方向输入，读本交接 §5 与 `.cache/iterations/IT-018-candidates.md`）。
- 相关路径：`docs/handoff/IT-017-actor-restyle.md`、`.cache/iterations/IT-018-candidates.md`、`.cache/iterations/IT-017-s1b.md`、`art/ART.md` 4.9.0、`docs/design/roguelike-assets.md` 2.9.0。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → 确认分支 main → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：IT-018 — 4 向改造 + 主角单手/双手两套帧（方案 2）+ 全角色 AI 直出批量 + 两项检测阈值重校准｜L2｜范围：`art/scripts/build_actor_frames.py`、`art/scripts/art_checks.py`、`check_art_metrics.py`、`art_scripts` 生成、`client/main.gd`（4 向映射 + 主角 frame 路径 hold 维度）、`client/Art/Sprites/{Player,Enemies,Boss}`、`art/ART.md`、`docs/design/{roguelike-assets,roguelike-core,enemy-hurt,combat-loop}.md`｜风险中（触 `client/main.gd` 表现层，不触 `shared/data`、`Core`、`rules_version`）｜用户 2027-01-02 拍板口径齐备。
  2. IT-018 延续项：Q-47 两关 Boss 画风不一致处置（c2 同步降 4 向时可一并定造型）｜L1｜范围 `enemy_boss_c2` 帧与文档｜风险低。
  3. 人工观感补看与剩余美术待确认项（Q-30 / Q-40 / Q-41 / Q-43 等 `roguelike-assets.md` §13 未关闭项）｜L1｜范围：用户看图确认 + 文档登记｜风险低。

## 6. 不要做

- 不改 `shared/data/**`、`client/Core/**`、`client/main.gd`（本轮）；不手写 `.import`；不改 `enemy_boss_c2` 72 帧。
- 不把源图/样片放进 `client/Art/Sprites/` 或配 `.import`；不把路线③ 程序化脚本再当现行帧来源（已标历史）。
- 不提交外来 3 改动（`docs/evidence/scheduler/ac-changelog.jsonl`、`audit.jsonl`、`scheduler/spec/ac.manifest.json`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。
- 不写语雀；不升发布版本 / 不打 tag；不改写历史交接与历史条目。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-017-actor-restyle.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）；5) .cache/iterations/IT-018-candidates.md（IT-018 候选：4 向 + 主角两套帧 + 全角色批量）。
确认：分支 main、git status --short、iteration_id=IT-017（下一号见 next_iteration_id=IT-018）、internal_version=v0.1.0-dev.17、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-018。
```
