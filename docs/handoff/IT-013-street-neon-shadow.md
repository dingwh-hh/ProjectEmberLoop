# IT-013 交接：街景霓虹美感与楼/车阴影修正（street-neon-shadow）

- 迭代号：IT-013（street-neon-shadow）｜ 内部版本：v0.1.0-dev.13 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-013 |
| next_iteration_id | IT-014 |
| internal_version | v0.1.0-dev.13 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-013-street-neon-shadow.md |
| 设计文档 | `art/ART.md` 4.3.0、`docs/design/roguelike-assets.md` 2.3.0、`docs/design/roguelike-core.md`（§10 追加 IT-013 行） |
| 最近提交 | 见本迭代收口提交（main） |
| 验证状态 | Review 通过（P0=0 / P1=0 / P2=2 登记为 Q-41、Q-42 / P3=4）；qa-scoped 通过 10/10（人工视觉等 3 项未覆盖）；三脚本 exit 0 `all_ok= 1`；独立复算 `recompute_ok= 1`；headless 零报错；autoplay 两次 md5 一致；录帧 20 帧 1152×648；门禁 G1–G12 全过 |

## 2. 本版改了什么

- 街景霓虹改招牌式分布：`NEON_BANDS` 等宽连续灯带删除，改 `NEON_SIGNS` 固定坐标 5 块（横向店招 / 竖向招牌 / 灯箱 / 窗灯），只画在平坦基色像素上；大片暗区留白。
- 街景门禁改区间：`SCENE_NEON_MIN_PCT`（≥2.0%）取消，改占比 ∈ [0.8%, 6.0%]、簇总数 ∈ [12, 80]、单簇大小 ∈ [4, 400] px、孤立簇（≤2 px）= 0；亮度 ≥12.0 / 饱和 ≥0.50 / 网格比 <1.5 不变。
- 楼 6 张 + 车 12 张（含左向 6 张）去右下硬阴影：画布尺寸不变（72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104、车 72×40）、阴影区改透明留白；`build_prop` 不再调 `overlay_prop_shadow`；`art_postprocess.mirror_left` 新增 `reproject_shadow=False` 默认不重投阴影。
- 道具断言改「留白区」口径：右/下 8 px 留白区 opaque=0 且全图 `#10151d`=0（替代「阴影方向右下」）；`prop_anchor_ok`（bbox `(0,0)-(w-9,h-9)`）、亮度、重合色、车俯视轮廓断言不变。
- 必要连带（亮度补偿，登记）：大片暗区留白使亮度从 13.52 跌到 11.37，S4-A 提亮 `WALK_PAL` / `WALL_PAL` light 档约 1.4 倍（`#23445c→#315f81`、`#2a5066→#3b708f`），`ROAD_PAL` 与 dark/mid 档不变；详见 §4 Q-42。
- 文件清单：代码 4（`art/scripts/{art_checks,art_postprocess,build_props_street_qwen,build_scene_street_qwen}.py`）；素材 19 张 PNG（`Scenes/scene_street_01.png` + `Props/prop_street_*.png` 18 张）；文档 3（`art/ART.md` 4.3.0、`docs/design/roguelike-assets.md` 2.3.0、`docs/design/roguelike-core.md` §10）；`version.json`；交接（本文件）。
- 规模三数：计入 4 文件 / 282 有效行（+178 / −104）/ 1 模块（`art/scripts`）；资产 19 张 PNG；文档 3 文件（`art/ART.md` +28/−17、`roguelike-assets.md` +45/−36、`roguelike-core.md` +1）；`version.json` +6/−6。未超试运行阈值（15 文件 / 400 行 / 3 模块）。
- 规则 / 版本：不改玩法与 `shared/data/**`、`client/Core/**`；`rules_version` 保持 4，`protocol_version` 0.1.0。

## 3. 验证与证据

- Review（只读，独立，`.delegations/research/IT-013-review.md`）：结论原话「**通过**」，P0 = 0 / P1 = 0 / P2 = 2（F-1、F-2，登记为 Q-41、Q-42）/ P3 = 4（F-3～F-6 登记）。
- QA：`qa-scoped` 结论原话「**通过**」，10 / 10；未覆盖：人工视觉观感（街景招牌式分布、楼/车去阴影）、生成脚本幂等重跑、`--autoplay` 一致性复跑（不计入分母）；`qa-full` 不触发。
- 命令级证据：三脚本 `art_checks.py` / `check_art_metrics.py` / `check_art_colors.py` 均 exit 0，`art_checks.py` 输出 `all_ok= 1`；独立复算 `recompute.py` exit 0（`recompute_ok= 1`）；`art_postprocess.py --selfcheck` → `selfcheck_ok= 1 checks= 47`；`godot --headless --path client --quit-after 120` exit 0 零报错；`--autoplay` 两次日志 md5 一致（`Won / rooms_cleared= 9`）；录帧 20 帧 1152×648 `frames_ok= 1`；负例 exit 1 恢复 exit 0。
- 实测：街景 lum 12.15 / sat 0.580 / neon 0.88% / 簇 79 / 单簇 4–400 px / 孤立簇 0 / 网格比 1.346；18 张道具留白区 `margin_opaque=0`、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`car_invariants_ok= 12`、`png_files= 476`、`missing_import= 0`；门禁 G1–G12 全过。
- 证据路径：`.cache/evidence/IT-013/{s4-a,s4-b,s4-c,s4-d,s7-doc,qa-scoped,s7-handoff}.md`、`.cache/shots/IT-013/`、`.delegations/research/IT-013-{s1,review}.md`。

## 4. 遗留与风险

- 人工视觉观感标 `未覆盖（待人工看截图）`：新街景招牌式霓虹分布观感、楼/车去阴影后游戏内观感（截图 `.cache/shots/IT-013/frame00000000..19.png`）。
- Q-41（Review F-1 / P2，已登记 `roguelike-assets.md` §13）：新门禁余量极小——簇数 79/80、占比 0.88%/0.80%、单簇最小 4/4、亮度 12.15/12.0，任何街景重出都可能顶到阈值；本轮不改阈值，待 IT-014 或下一轮街景调整时校准。
- Q-42（Review F-2 / P2，已登记 `roguelike-assets.md` §13）：亮度补偿走提亮 `WALK_PAL` / `WALL_PAL` light 档约 1.4 倍，与确认板建议路径（重定阈值或调霓虹占比）不同，未获用户单独确认。
- S5 P3 登记：F-3（`build_scene_street_qwen.py:50,127` 去小簇阈值 6 与实测最小簇 4 口径注释失准）、F-4（`build_props_street_qwen.py:270` `offset` 死变量）、F-5（`art_checks.py:1194-1200` 缺 ≤2 px 孤立霓虹真实坏图负例）、F-6（契约 AC-2 `props_ok= 18` 为笔误，实际 `prop_anchor_ok= 18` / `shadow_dir_ok= 18`）。
- 外来 6 改动（`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`）不提交。

## 5. 下一步

- `next_iteration_id`：IT-014；`下一次应复制阶段：S0`（方向输入与澄清）。
- 相关路径：`docs/handoff/IT-013-street-neon-shadow.md`、`.cache/iterations/IT-013-contract.md`、`art/ART.md` 4.3.0、`docs/design/roguelike-assets.md` 2.3.0、`docs/design/roguelike-core.md` §10、`.cache/evidence/IT-013/`。
- 开工顺序：读 AGENTS.md → `version.json` → 本交接 → 语雀 wiki-home / wiki-glossary / workflow-iteration-protocol / workflow-iteration-prompt-templates → S0 定方向。
- 候选方向（≥2，标首推）：
  1. **首推**：检查脚本 P3 清理与自动化回归固化｜L1｜范围：`art/scripts/*.py`、新增 `tests/` 或 `tools/`、设计文档｜风险低｜理由：清 F-3～F-5 + 固化反回归用例，防后续回退。
  2. 数值与难度调参｜L2｜范围：`shared/data/*.json`、`client/Core/**`｜依赖试玩反馈，风险中。
  3. 音效与反馈基础接入｜L1｜范围：`client/` 音频与 `main.gd`｜需 S1 调研，风险中。

## 6. 不要做

- 不改 `shared/data/**`、`client/Core/**`（除下轮契约）；不手写 `.import`。
- 不提交外来 6 改动、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`。
- 不写语雀；不升发布版本 / 不打 tag；不 `git add -A`。
- 不改写历史交接与历史评审记录。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-013-street-neon-shadow.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-013（下一号见 next_iteration_id=IT-014）、internal_version=v0.1.0-dev.13、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-014。
```

结束输出下一迭代交接文档路径与文件名：docs/handoff/IT-013-street-neon-shadow.md
