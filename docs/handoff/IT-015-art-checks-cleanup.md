# IT-015 交接：检查脚本 P3 清理与自动化回归固化（art-checks-cleanup）

- 迭代号：IT-015（art-checks-cleanup）｜ 内部版本：v0.1.0-dev.15 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-015 |
| next_iteration_id | IT-016 |
| internal_version | v0.1.0-dev.15 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-015-art-checks-cleanup.md |
| 设计文档 | `art/ART.md` 4.6.0（新增 §9.1）、`docs/design/roguelike-assets.md` 2.6.0（新增 §12.3、§13 Q-44 处置 / Q-45 新增）、`docs/design/roguelike-core.md` §10 追加 IT-015 行 |
| 最近提交 | 见本迭代收口提交（main）；上一提交 fcc15cc（IT-014） |
| 验证状态 | Review 通过（P0=0 / P1=0 / P2=1 登记 Q-45 / P3=6）；qa-scoped 通过 9/9、未覆盖 0；`art_checks.py` exit 0 `all_ok= 1`；`art_selftest.py` exit 0 `passed= 6/6`、`selftest_ok= 1`；5 美术脚本 exit 0；headless exit 0 零报错；注册表 `total= 14` `observe= 2` `stale= 0`；素材零改动；门禁 G1–G12 通过 |

## 2. 本版改了什么

- 10 条遗留（L-1～L-9、L-12）逐条处置：L-1 去小簇阈值 6 px 与断言下限 4 px 注释对齐；L-2 删 `build_prop` 死变量 `offset`；L-3 补 ≤2 px 孤立霓虹 / 小簇负例（自检 T1 / T2）；L-4 `roguelike-assets.md` §13 补记字段口径；L-5 窗格检查向量化 + `first_bad=(x,y)`；L-6 `report()` 空本体判空 + `body_bbox=(none)`；L-7 窗灯掩码尺寸由入参推导；L-8 01 / 04 楼本体 md5 基线锁定；L-9 删 `art/ART.md` §4.3 悬留句；L-12 输出头版本号动态读取。
- 新增 `art/scripts/art_selftest.py`（385 行，零新依赖）：用例 T0–T6（现网正例、≤2 px 孤立霓虹、3 px 小簇、01 楼内部改 1 px、放宽门禁常量、空本体不崩、还原复跑）；临时副本 + `ART_SPRITES_DIR` 子进程，原仓库零写入。
- 01 / 04 楼本体 md5 基线 `PROP_BLDG_ROOF_BODY_MD5`（并入 `roof_flag`）：01=`ef621cd7b2c29381d98886f716cc2456`、04=`d215a20784a9751d225a3af3d331a3de`；`prop_roof_ok= 2`、`prop_body_baseline_ok= 4` 不变。
- 门禁登记：`scripts/gate-checks.json` 追加 `art-selftest`（`mode= observe`、`observe_since= 0.2.0`、`stages= all/m0/m1`、`timeout_sec= 300`）；仓库外 `~/.config/opencode/scripts/verify.ps1` 两处改动（`ImplementedChecks` 加 `'art-selftest'`、`switch` 加执行分支；改前备份 `verify.ps1.bak-20270101-212745`；用户 2027-01-02 授权）。
- 文件清单：代码 4（`art/scripts/{art_checks,build_props_street_qwen,build_scene_street_qwen,art_selftest}.py`，末项新增）+ `scripts/gate-checks.json`；文档 3（`art/ART.md` 4.6.0、`docs/design/roguelike-assets.md` 2.6.0、`docs/design/roguelike-core.md` §10）+ `version.json` + 交接（本文件）+ 索引（`docs/handoff/README.md`）；仓库外 1（`verify.ps1`）。素材 PNG 零改动。
- 规模三数（已复核）：计入 5 文件（`art/scripts/{art_checks,build_props_street_qwen,build_scene_street_qwen,art_selftest}.py` + `scripts/gate-checks.json`）/ 有效行 513（增 474 / 删 39；其中新增 `art_selftest.py` 385 行）/ 2 模块（`art/scripts`、`scripts`）；超 400 行试运行报警线（未超 2 倍），理由：新增自检脚本 385 行占主体，已由 Review 确认（P0/P1=0）；资产 0 张；文档 3（`art/ART.md` +47/−9 含外来 4.5.0 段落、`roguelike-assets.md` +27/−5、`roguelike-core.md` +2）+ `version.json` +6/−6。
- 外来改动：`art/ART.md` 4.5.0 / `docs/design/roguelike-assets.md` 2.5.0 出图路线改 `amr/nano-banana-3` 为用户本人改动，用户 2027-01-02 确认随本次提交；既有外来 6 改动不提交。
- 规则 / 版本：不改玩法、`shared/data/**`、`client/Core/**`、`client/main.gd`；`rules_version` 保持 4、`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立，`.delegations/research/IT-015-review.md`）：结论原话「**通过**」，P0 = 0 / P1 = 0 / P2 = 1（Q-45）/ P3 = 6（含 1 条范围外、1 条契约文本）；复跑抽查 8 条均 exit 0。
- QA：`qa-scoped` 结论原话「**通过**」，9 / 9（100%）；未覆盖 0（`verify.ps1 -Stage all/m1` 为契约 §4 已声明缺口，不计分母）；`qa-full` / 视觉 QA 不触发。
- 命令级证据：`art_checks.py` exit 0 `all_ok= 1`、`prop_roof_ok= 2`、`prop_body_baseline_ok= 4`、`windows=4/4`、`first_bad=none`、首行 `ART.md 4.6.0 / roguelike-assets.md 2.6.0`；`art_selftest.py` exit 0 `selftest_cases= 6 passed= 6 failed= 0`、`restore_ok= 1`、`selftest_ok= 1`；5 美术脚本 exit 0；`godot --headless --path client --quit-after 120` exit 0 零报错；注册表校验 `total= 14`、`observe= 2`、`stale= 0`；`verify.ps1 -Stage m2 -NoWrite` 与改前一致 exit 1（`checks_total= 4`、`reasons= no_enforced_checks_for_stage:m2`）；`client/Art/Sprites` 零改动（`git status --porcelain` 为空）。
- 证据路径：`.cache/evidence/IT-015/{s4-a,s4-b,s4-c,s4-d,s4-e,s4-f,qa-scoped,s7-doc,s7-gates,s7-handoff}.md`、`.delegations/research/IT-015-review.md`、`.cache/iterations/IT-015-{s0,s1,s2,s4,s5,s6}.md`、`.cache/iterations/IT-015-contract.md`。
- 门禁 G1–G12 通过（G12 在本文件与提交后回填）。

## 4. 遗留与风险

- Q-45（P2）：`art/scripts/art_selftest.py` T6 还原校验用「工作区绝对干净」口径，在途合法美术改动会误报 `restore_ok= 0`；下轮改差值口径。
- P3 四项（已登记 `docs/design/roguelike-assets.md` §13 Q-45 备注）：几何常量只读副本（`art_selftest.py`）、`doc_version` 仅捕 `OSError`、docstring 历史版本标签、`expect` 的 `all_ok= 1` 未被分支解析。
- `verify.ps1 -Stage all/m1` 未跑（`dotnet test` 写盘 + 900 s 超时）→ 缺口登记。
- 范围外发现：`design-doc-forbidden` 改前已命中 21 行（IT-015 新增 3 行命令文本 → 24 行），非本轮引入，另开任务修。
- `art-selftest` 观察期 `observe_since= 0.2.0`（过期线 0.4.0 前不得改 enforce）。
- 外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交。

## 5. 下一步

- `next_iteration_id`：IT-016；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-015-art-checks-cleanup.md`、`.cache/iterations/IT-015-contract.md`、`art/ART.md` 4.6.0、`docs/design/roguelike-assets.md` 2.6.0、`docs/design/roguelike-core.md` §10、`.cache/evidence/IT-015/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → 确认分支 main → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：新出图路线 `amr/nano-banana-3` 素材重出试点（先选 1 类素材验证管线与画布口径）｜L2｜范围：`art/scripts/build_*_qwen.py`、`art/ART.md`、`docs/design/roguelike-assets.md`、素材 PNG｜风险中｜理由：用户 S0 明确后续将用新方式重新生成美术风格，文档 4.5.0 / 2.5.0 已改口径，尚未落地试点。
  2. Q-45 与 P3 收尾（T6 差值口径 + 四项 P3）｜L0/L1｜范围：`art/scripts/art_selftest.py`、`art/scripts/art_checks.py`、`scripts/gate-checks.json`｜风险低。
  3. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`｜依赖试玩反馈，风险中。
  4. 音效与反馈基础接入｜L1｜范围：`client/` 音频与 `main.gd`｜需 S1 调研，风险中。

## 6. 不要做

- 不改 `shared/data/**`、`client/Core/**`、`client/main.gd`；不手写 `.import`。
- 不提交外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。
- 不写语雀；不升发布版本 / 不打 tag。
- 不改写历史交接与历史评审记录。
- 不把 `art-selftest` 改 enforce（观察期到 0.4.0 前）。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-015-art-checks-cleanup.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-015（下一号见 next_iteration_id=IT-016）、internal_version=v0.1.0-dev.15、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-016；候选方向见 docs/handoff/IT-015-art-checks-cleanup.md §5（首推：新出图路线 amr/nano-banana-3 素材重出试点）。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-015-art-checks-cleanup.md
