# IT-016 交接：amr/nano-banana-3 原画样片试点（nano-banana-samples）

- 迭代号：IT-016（nano-banana-samples）｜ 内部版本：v0.1.0-dev.16 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-016 |
| next_iteration_id | IT-017 |
| internal_version | v0.1.0-dev.16 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-016-nano-banana-samples.md |
| 设计文档 | `art/ART.md` 4.7.0（§6.3 样片口径）、`docs/design/roguelike-assets.md` 2.7.0（§13 Q-46 新增）、`docs/design/roguelike-core.md` §10 追加 IT-016 行 |
| 最近提交 | 见本迭代收口提交（main）；上一提交 IT-015 |
| 验证状态 | Review 首轮「需修复」→ 修复 3 条 P2 → 复审「通过」（P0=0 / P1=0 / P2=0 / P3=2）；qa-scoped 通过 12/12、未覆盖 1 项=人工视觉项（用户 2027-01-02 已逐轮看图确认）；`art_checks.py` exit 0 `all_ok= 1`；headless exit 0 零 `SCRIPT ERROR`；游戏内素材与玩法零改动；门禁 G1–G12 通过 |

## 2. 本版改了什么

- 用 `amr/nano-banana-3`（`generate_image`，不传 `aspect` / `resolution`，默认 1024×1024）出 6 张像素画风样片：第一章街景概念图 1 张 + 主角、3 个常规敌人（`enemy_a` / `enemy_b` / `enemy_c`）、Boss（`enemy_boss_c1`）各 1 张；主角=人类幸存者、敌人=僵尸（丧尸）。用户多轮看图逐轮确认，6 张最终统一为 AI 像素版。
- 对比版：`ai_pixel/` 6 张（定稿，与根目录 6 张字节一致）与 `postprocess_pixel/` 5 张（工具像素化，未选用）；过程稿（平滑插画版、暗黑哥特非像素 Boss）仅存本地缓存不入库。
- 记录与证据：`docs/evidence/art/IT-016-yangpian/selection.json`（6 条 key，含 `model` / `call_params` / `prompt` / `negative` / `call_result` / `evidence_file` / `reason` / `image_size`）+ `docs/evidence/art/IT-016-b1.md`（含「未看图、未声称看图」声明与逐张表）。
- 文档：`art/ART.md` 4.7.0（新增 §6.3 样片口径：像素画风提示词、放宽布局类、负向并入正向、存放入库、主角=人类敌人=僵尸）；`docs/design/roguelike-assets.md` 2.7.0（§1 现状新增 1 行、§13 新增 Q-46、变更记录）；`docs/design/roguelike-core.md` §10 追加 IT-016 收口行（版本保持 0.4.5）。
- 素材与玩法零改动：`client/Art/Sprites/**`、`shared/data/**`、`client/Core/**`、`client/main.gd`、`art/scripts/**` 均无改动；样片不进 `client/Art/Sprites/`、不配 `.import`。
- 文件清单：`docs/evidence/art/IT-016-yangpian/`（根目录 6 张 JPG + `ai_pixel/` 6 张 JPG + `postprocess_pixel/` 5 张 PNG + `selection.json`）、`docs/evidence/art/IT-016-b1.md`、`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`、`version.json`、`docs/handoff/IT-016-nano-banana-samples.md`、`docs/handoff/README.md`。
- 规模：仅新增证据与文档，无代码 / 脚本改动；资产 = 样片 17 张（根目录 6 + `ai_pixel/` 6 + `postprocess_pixel/` 5）+ `selection.json`（均存 `docs/evidence/art/`，不计入游戏素材 476 张）。
- 外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交、不改动。

## 3. 验证与证据

- Review（只读，独立，`.delegations/research/IT-016-review.md`）：首轮结论原话「**需修复**」（P2 = 3 条记录一致性：b1 对比版指标漏记 Boss 第 6 轮、`selection.json` `all_first_try_ok` 矛盾、`retry_record` 区间值）→ 修复 3 条 P2 → 复审结论原话「**通过**」，P0 = 0 / P1 = 0 / P2 = 0 / P3 = 2（契约写 `roguelike-assets.md` §2.5 实为 §1 现状 + §13 Q-46；`chapter1_street_concept` 第 1 轮重试计数口径）。
- QA（`.cache/evidence/IT-016/qa-scoped.md`）：结论原话「**通过**」，12 / 12（100%）；未覆盖 1 项 = 人工视觉项（像素风 / 俯视 90° 观感，用户 2027-01-02 已逐轮看图确认）；`qa-full` 与视觉 QA 按契约不触发。
- 命令级证据：`python art/scripts/art_checks.py` exit 0 `all_ok= 1`（`png_files= 476` 不变）；`godot --headless --path client --quit-after 120` exit 0 零 `SCRIPT ERROR`；`git diff --stat -- client/Art/Sprites shared/data client/Core client/main.gd` 为空；`version.json` `rules_version= 4`、`protocol_version= 0.1.0`；样片目录递归 `.import` 计数 0。
- 证据路径：`docs/evidence/art/IT-016-b1.md`、`docs/evidence/art/IT-016-yangpian/selection.json`、`.cache/evidence/IT-016/qa-scoped.md`、`.delegations/research/IT-016-review.md`、`.cache/iterations/IT-016-{s0,contract}.md`、`.cache/design-board/2027-01-02-IT-016-nano-banana-pilot.md`。
- 门禁 G1–G12 通过（G12 在本文件与提交后回填）。

## 4. 遗留与风险

- Q-46（`docs/design/roguelike-assets.md` §13）：样片风格（6 张统一 AI 像素版）是否最终定稿落地待用户确认；确认前样片只作造型参考，不进入游戏内素材。
- P3 两项：契约写 `roguelike-assets.md` §2.5，实际落点为 §1 现状 + §13 Q-46（文档无 §2.5 节，属口径说明，不回改）；`chapter1_street_concept` 第 1 轮重试计数口径（上游失败重试与用户要求重出合并计数，建议后续区分记录）。
- 样片仅 S 向单张 1024×1024，与正式素材 408 帧 8 向 / 64×64 / 128×128 规格差距大；路线③（原画只当造型参考）不变。
- 外来 6 改动不提交、不改动。

## 5. 下一步

- `next_iteration_id`：IT-017；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-016-nano-banana-samples.md`、`.cache/iterations/IT-016-contract.md`、`art/ART.md` 4.7.0、`docs/design/roguelike-assets.md` 2.7.0、`docs/design/roguelike-core.md` §10、`docs/evidence/art/IT-016-b1.md`、`docs/evidence/art/IT-016-yangpian/selection.json`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → 确认分支 main → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：样片造型落地到游戏内素材（路线③：`art/scripts/draw_actors.py` / `draw_merchant.py` 按新造型重调，主角=人类、敌人=僵尸）｜L2｜范围：`art/scripts/draw_actors.py`、`draw_merchant.py`、`client/Art/Sprites/**`、`art/ART.md`、`docs/design/roguelike-assets.md`｜风险中｜理由：Q-46 用户确认后即落地。
  2. Q-45 与 P3 收尾（`art/scripts/art_selftest.py` T6 差值口径 + 四项 P3）｜L1｜范围：`art/scripts/art_selftest.py`、`art/scripts/art_checks.py`｜风险低。
  3. 音效与反馈基础接入｜L1｜范围：`client/` 音频与 `client/main.gd`｜需 S1 调研，风险中。
  4. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`｜依赖试玩反馈，风险中。

## 6. 不要做

- 不改 `shared/data/**`、`client/Core/**`、`client/main.gd`；不手写 `.import`。
- 不把样片放进 `client/Art/Sprites/` 或配 `.import`；不重出 408 帧动画与商人 4 帧；不落地「原画直落成帧」管线。
- 不提交外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。
- 不写语雀；不升发布版本 / 不打 tag。
- 不改写历史交接与历史条目。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-016-nano-banana-samples.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-016（下一号见 next_iteration_id=IT-017）、internal_version=v0.1.0-dev.16、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-017；候选方向见 docs/handoff/IT-016-nano-banana-samples.md §5（首推：样片造型落地到游戏内素材）。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-016-nano-banana-samples.md
