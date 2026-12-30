# IT-003 交接：UI 素材接入与视觉打磨（场景 / 门 / 道具 / 受击 / UI）

- 迭代号：IT-003 ｜ 内部版本：v0.1.0-dev.3 ｜ 发布版本：无 ｜ rules_version：1（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2026-12-30

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-003 |
| next_iteration_id | IT-004 |
| internal_version | v0.1.0-dev.3 |
| stage | S7 收口完成（stage=idle，待 S8 交接归档） |
| handoff | docs/handoff/IT-003-ui-polish.md |
| 设计文档 | `art/ART.md` 3.4.0、`docs/design/roguelike-assets.md` 0.9.0、`docs/design/enemy-hurt.md` 0.5.1、`docs/design/roguelike-core.md` 0.3.4、`docs/design/combat-loop.md` 0.3.4 |
| 最近提交 | `IT-003: UI 素材接入与视觉打磨：场景/门/道具/受击/UI (v0.1.0-dev.3)` |
| 验证状态 | 独立 Review 多轮通过（最终 P0/P1=0）；S6 QA 最终通过 16/16（100%）；用户 2026-12-30 确认场景定稿；AC-A1~A17 全 PASS |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 场景与门 | street 改为基础街景整图 `Scenes/scene_street_01.png`（960×540）＋ 18 个独立楼/车道具（6 楼 + 6 车含左右向，`Props/`），按 `RoomId` 确定性随机布局（6 楼 6 车、避让出口/商人/buff/斑马线/门区）；旧 5 张 street tile 与历史道具脚本废止保留；门改 32×64 俯视 T1 双开滑门（4 张，`exit.x+28, exit.y-32`，关红开绿，street/subway 主题色） |
| 视觉打磨 | 手部武器旋转原点改握把块中心 `(5,10)/(5,9.5)` + `_hand_offset` 表 B；白闪改近似 body 蒙版（α0.35、e3、排除脚底阴影、面积 57–77%、阴影 0 覆盖；含确定性面积包络收尾）；人物脚底阴影改 `#161d2b/#10151d` 并缩小（408 帧重出）；接触半径提示圆 α 0.10 |
| UI 接入 | 12 张 `ui_*` 按九宫格/三段拉伸接入四页面（HUD HP/XP、Boss 血条数据驱动 `(400,12,160,16)`、三选一卡与 32×32 徽标、商店面板与 300×16 新样式商品行、结算面板与 480×32 胜负横幅）；buff 点显示 2×（64×64）；商人 4 帧 idle（`merchant_idle_01..04`，300 ms/帧）；素材总数 **482**（含 `.import` 482） |
| 脚本 | 新增 `draw_scene_street.py`、`draw_scene_props.py`、`draw_merchant.py`、`draw_ui_shop_row.py`、`draw_tiles_street.py`、`draw_props_street.py`、`brighten_wall_tiles.py`、`check_art_metrics.py`；改 `draw_actors.py`、`draw_doors.py`、`draw_tiles_decor.py` |
| 表现层 | `client/main.gd`：场景整图/随机道具布局、门 32×64、UI 12 张、手部武器表 B、白闪蒙版与面积包络收尾、buff 64、商人动画、接触圈 α 0.10；`client/Core/**`、`shared/**`、`client/Core.Tests/**`、`CombatBridge.cs`、`project.godot` 未改 |
| 规则 / 版本 | rules_version 不变（1）；`dotnet test` 47/0/0 不变；新旧设计文档版本见 §1 |

## 3. 验证与证据

- Review（code-reviewer，只读多轮）：首轮 `通过` P0/P1=0（F-01 P2 转近似口径）；返工轮 `通过` P0/P1=0；场景轮 `通过` P0/P1=0；场景第 2 轮 `通过` P0/P1=0；修复复审 `通过` P0/P1=0（P2 F-1 → Q-13 登记）。报告在 `.delegations/research/IT-003-review*.md`。
- QA（evaluator）：最终结论 **通过**，通过率 **16/16 = 100%**（视觉项 1 条 `未覆盖（待人工看截图）` 不计入分母，用户 2026-12-30 已确认场景定稿）；证据 `.cache/evidence/IT-003/qa-scoped-scene2-rerun.md`（历史轮 `qa-scoped*.md` 保留）。
- 验收命令：`docs/design/roguelike-assets.md` §12.1 AC-A1~A17 全 PASS（`art_ver_340= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_090= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`）；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`。
- 回归：`godot --headless --path client --quit-after 120` exit 0 无报错；`--autoplay` exit 0 `result= Won`；`dotnet test` 47/0/0；`check_art_metrics.py` exit 0 五项全 1；亮度层级 20.30 < 24.39 < 25.10。
- 视觉取证：`.cache/shots/IT-003/`（`scene2_*.png` 两房间布局对比/门开合/影子/白闪/四页面/地铁 + `frame00000000..19.png` 20 帧 1152×648）；用户 2026-12-30 确认定稿。
- 门禁：G1–G12 通过（回执 `.cache/evidence/IT-003/s7-gates.md`）；提交 / 推送结果见 S7 回执（`origin/main`）。

## 4. 遗留与风险

- 待确认（`roguelike-assets.md` §13）：Q-1 `pixel-art-xl` 许可证待确认；Q-4 Boss 素材无运行时；Q-5 旧固定名兼容别名保留；Q-6 Boss 血条无真实运行时；Q-7 XP 分段条裁切观感；Q-8 门贴图闭合环形态；Q-9 白闪近似蒙版；Q-10/Q-11/Q-12 场景重做记录；**Q-13** 白闪面积包络收尾裁到 9 帧 Boss 内部 body 335px（用户接受并登记，Boss 迭代可复核）。
- Nit/P3 未修（不阻塞）：`main.gd` 等版本注释陈旧（3.x/0.x 多处）；`draw_doors.py` `min(margins)` 应为 `max`；`draw_scene_props.py` 少量未用键/空阴影扩展带与措辞差；`draw_actors.py` selfcheck 视差断言；`check_art_metrics.py` 仍写 art 3.2.0 且校验废止 street tile；ART §2.3 阴影区间记法半开/闭区间歧义。
- 用户 2026-12-30 反馈「UI 也需改但这轮先改背景」→ UI 视觉第二批留待后续迭代。
- 旧 street 5 张 tile、历史 `draw_props_street.py`/`draw_tiles_street.py` 保留未删（废止历史）；无待 CI 验证项。

## 5. 下一步

- `next_iteration_id`：IT-004；`下一次应复制阶段：S0 方向输入与澄清`（或用户拍板方向后直接 S3/S4）。
- 相关文档 / 路径：`art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/enemy-hurt.md`、`docs/design/roguelike-core.md`、`docs/design/combat-loop.md`、`.cache/iterations/IT-003-contract.md`。
- 下一迭代候选方向（≥2，完整提示词块见收尾输出）：
  1. 方向：章末 Boss 战程序实现（首推）｜目标：实现 `boss` 房、Boss 两阶段 4 种攻击、配置 JSON/schema 落盘与测试｜范围要点：`shared/data/*.json`、`client/Core/**`、`CombatBridge.cs`、`main.gd`、`Core.Tests/**`｜级别：L2｜依赖/风险：依赖 0.3.4 设计；触 Core 需 qa-full；Boss 动画/受击素材已可接｜推荐度：高。
  2. 方向：UI 视觉打磨第二批｜目标：按用户反馈继续优化 UI 素材与四页面视觉（新风格）｜范围要点：`client/main.gd`、UI 素材、`roguelike-assets.md`、`art/ART.md`｜级别：L1｜依赖：需用户看截图确认｜推荐度：中高。
  3. 方向：美术遗留与合规｜目标：确认/替换 `pixel-art-xl` 许可 + `color_check`/脚本整理固化 + 性能观察项｜范围要点：`art-pipeline`、`art/scripts`、`main.gd`/`CombatBridge.cs`｜级别：L1｜推荐度：中。

## 6. 不要做

- 不修改 `client/Core/**`、`shared/**` 规则/数值/配置（除下一迭代设计）；不删除旧固定名 7 张兼容别名与废止历史资产。
- 不手写/手改 `.import`；不提交外来改动：`.opencode/loop/**`、`docs/evidence/scheduler/**`、`scheduler/spec/ac.manifest.json`、`.delegations/**`、`.cache/**`、`art/scripts/__pycache__/`。
- 不写语雀（本轮无对应语雀设计文档）；不升级发布版本 / 打 tag；不 `git add -A`；不 force push。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-003-ui-polish.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）。
确认：分支 main、git status --short、iteration_id=IT-003（下一号见 next_iteration_id=IT-004）、internal_version=v0.1.0-dev.3、rules_version=1、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-004。
```
