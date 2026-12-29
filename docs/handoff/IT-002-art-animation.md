# IT-002 交接：美术表现优化——8 向动画 / 手持武器 / 场景与门 / 受击动画（art-animation）

- 迭代号：IT-002 ｜ 内部版本：v0.1.0-dev.2 ｜ 发布版本：无 ｜ rules_version：1（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-29

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-002 |
| next_iteration_id | IT-003 |
| internal_version | v0.1.0-dev.2 |
| stage | S7 收口完成（stage=idle，待 S8 交接归档） |
| handoff | docs/handoff/IT-002-art-animation.md |
| 设计文档 | `art/ART.md` 3.0.0（俯视感 / 8 向动画 / 手部武器 / 主题门 / 场景布局）、`docs/design/roguelike-assets.md` 0.5.0（460 张素材契约）、`docs/design/enemy-hurt.md` 0.4.0（受击帧 + 白闪叠层）、`docs/design/roguelike-core.md` 0.3.1、`combat-loop.md` 0.3.1、`enemy-hit.md` 已废止 |
| 最近提交 | `IT-002: 美术表现优化：8向动画/手持武器/场景与门/受击动画 (v0.1.0-dev.2)` |
| 验证状态 | S5 Review 通过 P0/P1=0；S6 qa-scoped 通过 10/10；视觉项未覆盖（待人工看截图） |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 美术规格 | `art/ART.md` 3.0.0：俯视感增强（脚底阴影 + 枢轴 + 2 头身 + 亮度层次，参考以撒方法不改风格）；8 向动画（idle 2 / walk 4 / hit 3 帧，主角 48 + 常规敌人 216 + Boss 144 = 408 帧）；手部武器小图 16×16（握把 (4,8)）；章节主题门 64×64（关红 / 开绿）；场景 30×17 布局与 z-order；禁止项 #11–#17 |
| 素材契约 | `docs/design/roguelike-assets.md` 0.5.0：460 张（现有 45 + 新增 415：动画帧 408 + 门 4 + 手部武器 3；4 张 decor 重出）；§12.1 AC-A1~A12 |
| 受击口径 | `docs/design/enemy-hurt.md` 0.4.0：EH-1 修订为受击帧序列（8 向 hit 3 帧 × 40 ms）+ 白闪叠层（`hitFlashMs`，为 0 只播帧）+ 击退；EH-2 / EH-4 / EH-5 不变；`enemy-hit.md` 已废止 |
| 素材落盘 | 新增 415 张 png + 415 个 `.png.import`（Godot 导入 419 步 exit 0）；4 张 decor 同名俯视重出；`art/scripts/` 4 个生成脚本；实测 `png_files= 460`、`missing_import= 0`、`anim_missing= 0`、`color_bad= 0` |
| 表现层 | `client/main.gd` 重写世界层（图块场景 / 主题门 / 8 向动画 / 手部武器绕握把按瞄准旋转 / 受击帧 + 白闪叠层 / 缺帧回退）；`client/CombatBridge.cs` 新增只读查询 `AimDirX/Y`、`EnemyHitFlashRemainingMs`、`EnemyHitFlashMs`、`EnemyUid`；`client/project.godot` 最近邻过滤 |
| 规则 / 版本 | rules_version 不变（1）；`client/Core/**`、`shared/**`、`client/Core.Tests/**` 未改；Boss 程序仍未实现（IT-001 遗留） |

## 3. 验证与证据

- Review：S5 独立 Review（code-reviewer）**通过**，P0=0 / P1=0；P2-1（`enemy-hit.md` 契约漏列）已补登契约必要连带；Nit 2 条（`InitWithSeed` 缓存赋值、color_check 脚本仅在 .cache）已登记。
- QA：S6 qa-scoped（evaluator）**通过 10/10**；qa-full 不触发（未触 §6.4 清单）；T-02/T-03/T-04 可逆验证已恢复现场。
- 视觉 QA：录帧 20 帧 1152×648（20/20 唯一 md5、19/19 相邻帧变化、非空 20/20），截图 `.cache/shots/IT-002/`；`--autoplay` exit 0（result= Won）；**未覆盖（待人工看截图）**。
- 门禁：G1–G12 通过（回执见 S7 记录）。
- 证据：`.cache/evidence/IT-002/acceptance-assets.txt`、`impl-selfcheck.txt`、`qa-scoped.md`、`actors-selfcheck.txt`、`env-selfcheck.txt`、`weapon-selfcheck.txt`。
- 提交 / 推送：本次收口提交见 `git log -1`；推送 `origin/main` 结果见 S7 回执。

## 4. 遗留与风险

- 视觉项未覆盖（待人工看截图）：8 向朝向、手部武器贴手 / 旋转（`_hand_offset` 为朝向表近似）、白闪叠层对受击帧轮廓遮挡度、门相对右墙对齐、图块场景观感。
- Boss 8 向动画帧 144 张 + 兼容别名 2 张本轮无运行时消费者（Boss 程序未实现，`roguelike-assets.md` §13 Q-4）。
- 旧固定名 7 张兼容别名保留（Q-5）；`pixel-art-xl` 许可证待确认（Q-1）。
- 4 张 decor 改走程序化 PIL（`art/scripts/draw_tiles_decor.py`）而非 SDXL（ART.md §6.1/§6.2 已同步）；`color_check.py` 仅在 `.cache`（Nit-2，建议后续固化）；`main.gd` 每帧 draw 调用较多、`HitFlashMs` 线性查表（P3 观察项）。
- `enemy-hurt.md` 历史评审行仍见「待 S4 落盘」字样（历史记录不改写）。
- 玩法程序实现未做：Boss 行为 / `boss` 房 / 配置 JSON 与 schema（IT-001 遗留）→ 候选方向。

## 5. 下一步

- `next_iteration_id`：IT-003；`下一次应复制阶段：S0 方向输入与澄清`（或用户拍板方向后直接 S3/S4）。
- 相关文档 / 路径：`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/enemy-hurt.md`、`docs/design/roguelike-core.md`（4.10）、`docs/design/combat-loop.md`、`.cache/iterations/IT-002-contract.md`。
- 下一迭代候选方向（≥2，完整提示词块见收尾输出）：
  1. 方向：章末 Boss 战程序实现（首推）｜目标：实现 `boss` 房、Boss 敌人两阶段 4 种攻击、配置 JSON / schema 落盘与测试｜范围要点：`shared/data/*.json`、`client/Core/**`、`client/CombatBridge.cs`、`client/main.gd`、`client/Core.Tests/**`｜级别：L2｜依赖 / 风险：依赖 0.3.0 设计；触 Core 需 qa-full；Boss 动画 / 门 / 受击素材已可接｜推荐度：高。
  2. 方向：UI 素材接入与视觉打磨（人工看截图后）｜目标：接入 12 张 UI 素材 + 按截图反馈修正手部 / 白闪 / 场景观感｜范围要点：`client/main.gd` UI 绘制、`docs/evidence` 截图结论｜级别：L1｜依赖：需人工确认截图｜推荐度：中。
  3. 方向：美术遗留与合规｜目标：确认 / 替换 `pixel-art-xl` 许可 + color_check 脚本固化入受控路径 + 性能观察项优化｜范围要点：`art-pipeline`、`art/scripts`、`client/main.gd` / `CombatBridge.cs` 缓存｜级别：L1｜推荐度：中。

## 6. 不要做

- 不修改 `art/ART.md` / `docs/design/*` 本轮已定稿口径（除下一迭代设计变更）；不删除 `client/Art/Sprites/{Player,Enemies,Boss,Doors}` 与旧固定名兼容别名。
- 不提交外来改动：`.opencode/loop/*`、`docs/evidence/scheduler/*`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`。
- 不改 `client/Core/**` 规则 / 数值（除非新迭代设计）；不手写 / 手改 `.import`；不复制《以撒的结合》《霓虹深渊》专有名称 / 造型 / 素材。
- 不写语雀（本轮无对应语雀设计文档）。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-002-art-animation.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-002（下一号见 next_iteration_id=IT-003）、internal_version=v0.1.0-dev.2、rules_version=1、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-003。
```
