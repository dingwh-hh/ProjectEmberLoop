# IT-001 交接：像素霓虹美术切换 + 章末 Boss 战设计（art-neon-boss）

- 迭代号：IT-001 ｜ 内部版本：v0.1.0-dev.1 ｜ 发布版本：无 ｜ rules_version：1（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-29

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-001 |
| next_iteration_id | IT-002 |
| internal_version | v0.1.0-dev.1 |
| stage | S8（收口完成，待归档复核） |
| handoff | docs/handoff/IT-001-art-neon-boss.md |
| 设计文档 | `art/ART.md` 2.0.0（像素霓虹规格）、`docs/design/roguelike-assets.md` 0.4.0（45 张素材契约）、`docs/design/roguelike-core.md` 0.3.0（章末 Boss 战）、`combat-loop.md` 0.3.0、`enemy-hurt.md` 0.3.0 |
| 最近提交 | 本次收口提交 `IT-001: 像素霓虹美术切换与章末 Boss 战设计 (v0.1.0-dev.1)` |
| 验证状态 | S5 复审通过 P0/P1=0；S6 qa-scoped 通过 10/10；视觉项未覆盖（待人工看截图） |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 美术规格 | `art/ART.md` 2.0.0：写实恐怖 → 像素霓虹赛博；画布 64×64 / Boss 128×128 / 图块与图标 32×32 / 武器 64×32；霓虹色板；`pixel-art-xl` LoRA 出图规范；写实规格废弃 |
| 素材契约 | `docs/design/roguelike-assets.md` 0.4.0：45 张（21 重出 + Boss 2 + 场景图块 10 + 界面 12）；`Tiles/`、`UI/` 子目录；§12.1 验收命令 |
| 玩法设计 | `docs/design/roguelike-core.md` 0.3.0：4.10 章末 Boss 战（`boss` 房、`enemy.boss_c1` / `enemy.boss_c2`、两阶段 4 种攻击、RG-17~29、EX-16~22、配置键与 schema 放宽点）；`combat-loop.md` / `enemy-hurt.md` 口径同步（0.3.0） |
| 素材落盘 | 45 张像素霓虹 png + 45 个 `.png.import`（Godot 导入）；`docs/evidence/art/` 6 份证据 |
| 管线 | 仓库外 `art-pipeline/workflows/txt2img-sdxl-v3.json`、`scripts/05-screen.py`、`06-pixelize.py`、`07-tile-seamless.py`、`08-ui-build.py` |
| 状态真源 | `version.json`：internal_version→v0.1.0-dev.1、next_iteration_id→IT-002、handoff、stage、updated_at、next_action |
| 规则 / 版本 | rules_version 不变（1）；本轮未改玩法程序与配置 JSON（留待下一迭代） |

## 3. 验证与证据

- Review：S5 独立 Review 初审「需修复」（P1=2：F1 文档状态同步 / F2 角色素材视角）→ 修复（K1a/K1b/K2）→ 复审 **通过**，P0=0 / P1=0。
- QA：S6 qa-scoped（evaluator）**通过 10/10（100%）**；qa-full 不触发（未触 §6.4 清单）。
- 视觉 QA：录帧 20 帧 1152×648（20/20 唯一 md5、19/19 相邻帧变化），截图 `.cache/shots/IT-001/`；`--autoplay` exit 0（result= Won，0 报错）；**未覆盖（待人工看截图）**。
- 门禁：G1–G12 通过（回执见本次 S7 记录）。
- 证据：`docs/evidence/art/it-001-acceptance.md`（AC-1~AC-1.8）、`it-001-visual-qa.md`、`it-001-art-{characters,icons,tiles,ui}.md`。
- 提交 / 推送：本次收口提交见 `git log -1`；推送结果见 S7 回执。

## 4. 遗留与风险

- `pixel-art-xl` LoRA 许可证待确认（`roguelike-assets.md` §13 Q-1 / `roguelike-core.md` Q-14）——商用前须补查或换模型。
- 4 张装饰图块视角偏差（`tile_street_decor_01/02`、`tile_subway_decor_01/02`；`roguelike-assets.md` §13 Q-3）——用户裁定本轮接受，下一轮重出。
- 色数 35/45 超 `art/ART.md` 建议 8–24（Review F5）——建议下一轮调色板量化。
- 6 张 floor/wall 图块靠 1px `#0b0b1a` 深底边通过无缝检查（Review F6）。
- `08-ui-build.py build` 在源缺失时部分写盘（Review F7）。
- 视觉 QA 分辨率 1152×648 与契约模板 320×480 口径差；`client/project.godot` 未配置窗口尺寸（下一轮）。
- 7 张角色 / 敌人 / Boss 素材改用 PIL 程序化绘制（非 SDXL 管线），与契约「用管线出图」目标口径有差异（Review N2）。
- 视觉项未覆盖（待人工看截图）；S6 未覆盖：AC-1.1 复跑采信证据、05-screen / v3 生成链路未复跑、回滚点存在性未只读验证。
- 玩法程序实现未做：Boss 行为 / `boss` 房 / 配置 JSON 与 schema / 绘制尺寸与纹理过滤调整 → 下一迭代。

## 5. 下一步

- `next_iteration_id`：IT-002；`下一次应复制阶段：S0 方向输入与澄清`（或直接 S3/S4 规划下一轮实现）。
- 相关文档 / 路径：`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`（4.10）、`docs/design/combat-loop.md`、`docs/design/enemy-hurt.md`、`.cache/iterations/IT-001-contract.md`。
- 下一迭代候选方向（≥2，完整提示词块见收尾输出）：
  1. 方向：章末 Boss 战程序实现（首推）｜目标：实现 `boss` 房、Boss 敌人两阶段 4 种攻击、配置 JSON / schema 落盘与测试｜范围要点：`shared/data/*.json`、`client/Core/**`、`client/CombatBridge.cs`、`client/main.gd`、`client/Core.Tests/**`｜级别：L2｜依赖 / 风险：依赖 0.3.0 设计；触 core 代码需 qa-full｜推荐度：高。
  2. 方向：美术遗留清理｜目标：重出 4 张装饰图块俯视 + 色数收敛 + 分辨率 / 最近邻过滤配置｜范围要点：`client/Art/Sprites/Tiles/**`、`client/project.godot`、`client/main.gd` 绘制尺寸｜级别：L1｜依赖：需人工看截图确认｜推荐度：中。
  3. 方向：像素模型合规与渲染接入｜目标：确认 / 替换 `pixel-art-xl` 许可 + UI 素材接入渲染｜范围要点：`art-pipeline`、`client/main.gd` UI 绘制｜级别：L1｜推荐度：中。

## 6. 不要做

- 不修改 `art/ART.md` / `docs/design/*` 本轮已定稿口径（除下一迭代设计变更）；不删除 `docs/evidence/art/*` 证据。
- 不提交外来改动：`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`。
- 不回滚 / 覆盖 45 张素材；不改 `.import` 手写；不复制《霓虹深渊》专有名称 / 造型。
- 不写语雀（本轮无对应语雀设计文档）。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-001-art-neon-boss.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-001（下一号见 next_iteration_id=IT-002）、internal_version=v0.1.0-dev.1、rules_version=1、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-002。
```
