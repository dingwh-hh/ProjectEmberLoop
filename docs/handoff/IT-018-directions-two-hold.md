# IT-018 交接：全游戏 4 向 + 主角单手/双手两套帧 + 武器 hold 字段

- 迭代号：IT-018（directions-two-hold）｜ 内部版本：v0.1.0-dev.18 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-02

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-018 |
| next_iteration_id | IT-019 |
| internal_version | v0.1.0-dev.18 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-018-directions-two-hold.md |
| 设计文档 | `art/ART.md` 5.0.0、`docs/design/roguelike-assets.md` 3.0.0、`docs/design/roguelike-core.md` 0.5.0、`docs/design/enemy-hurt.md` 0.6.0、`docs/design/combat-loop.md` 0.4.0 |
| 最近提交 | 见本迭代收口提交（main）；上一提交 IT-017（`fd2ee15`） |
| 验证状态 | Review 通过（P0=0 P1=0 P2=1 已修 P3=7 处置）；qa-scoped 通过 10/10（未覆盖 1 项=人工观感）；四脚本 exit 0；`dotnet test` 107 通过 0 失败；headless exit 0 零报错；门禁 G1–G12 通过 |

## 2. 本版改了什么

- **全游戏 4 向**：方向规格 8 向 → 4 向 `n/e/s/w`（删斜向帧与 `.import`）；`art_checks.py`（`ACTOR_DIRS`/相邻对 4/镜像对 2/`ANIM_EXPECTED` 48/108/72/228/`len(lums)` 232）、`build_actor_frames.py`（`DIRS`/`ACTORS`）、`check_art_metrics.py`（412→232）同步。
- **主角单手/双手两套帧**：`client/Art/Sprites/Player/player_<hold>_<state>_<dir>_<NN>.png`（hold ∈ one/two；one 24 + two 24 = 48 帧）；源图 `docs/evidence/art/IT-018-frames/` 28 张（`player_<hold>_<dir>.jpg` 8、`enemy_{a,b,c}_<dir>.jpg` 12、`enemy_boss_c1/c2_<dir>.jpg` 8；`selection.json`）。
- **其他角色**：3 小怪 108 帧、Boss 2×36=72 帧（`enemy_boss_c2` 新出 4 张 AI 源图并纳入管线）；商人 4 帧冻结基线未重出；素材总数 476 → **296**（动画 228 + 商人 4 + 非动画 64）；删除旧 png 228 + 旧 `.import` 228。
- **武器 `hold` 字段（数据驱动）**：`shared/data/roguelike.json` 三把武器 `hold`（pistol=one、smg=two、shotgun=two）、顶层 `version` 2→3；`roguelike.schema.json` 加 `hold` enum + required；`RoguelikeWeaponConfig.Hold`、`ValidateWeapons` 校验、`CombatBridge.WeaponHold(weaponId)`（缺省 one）、`RoguelikeConfigTests`（Version==3、hold 断言与缺失/非法负例）；`rules_version` 保持 4（纯表现选择键，不进结算/StateHash）。
- **运行时 `client/main.gd`**：`DIRS_4 = ["e","s","w","n"]`；`_dir_from_vector` floor 取整 + 45° tie-break（45°→s、135°→w、225°→n、315°→e）；主角帧路径按 `_weapon_hold()` 取 hold；`_hand_offset(dir, hold)` 单手套表 B-1 + 双手套表 C（n +2.0/-27.5、e +4.0/-15.5、s -8.5/-20.0、w -11.5/-19.5）；敌人/Boss 朝向缓冲平滑 `ENEMY_DIR_HOLD_MS = 150.0` ms（`ElapsedMs`，暂停冻结）；**主角朝向逻辑不变**（帧跟移动方向、枪口跟准星）。
- **阈值重校准**（`art_checks.py` / `check_art_metrics.py`，记录见 `art/ART.md` §4.4 / `roguelike-assets.md` Q-50 / `docs/evidence/art/IT-018-b1.md`）：`MIRROR_FLOOR`、`XOR_MIN`、`CENTROID_RANGE_MIN`、`IDLE_DIFF_RANGE`、`PLAYER_LUM_FLOOR`（新增 `ENEMY_LUM_FLOOR`/`BOSS_LUM_FLOOR`）、`PIXEL_SPECS`、`ACTION_*`；移除两条语义不等式（`player_mean > wall_mean`、`wall_max < actor_mean_min`），由角色绝对下限兜底。
- 文件清单：`art/scripts/{art_checks,build_actor_frames,check_art_metrics}.py`、`client/main.gd`、`client/Core/Roguelike/{RoguelikeConfigModels,RoguelikeConfig}.cs`、`client/CombatBridge.cs`、`client/Core.Tests/RoguelikeConfigTests.cs`、`shared/data/{roguelike.json,roguelike.schema.json}`、`client/Art/Sprites/{Player,Enemies,Boss}/*`、5 篇设计文档、`docs/evidence/art/IT-018-frames/`、`docs/evidence/art/IT-018-b1.md`、`version.json`、本交接、`docs/handoff/README.md`。
- 规则 / 版本：`rules_version` 4 不变、`protocol_version` 0.1.0、`internal_version` dev.17→dev.18；`roguelike.json` 配置 `version` 2→3。

## 3. 验证与证据

- Review（`.cache/evidence/IT-018/s5-review.md`）：结论「通过」P0=0 / P1=0 / P2=1（`MIRROR_FLOOR.player` 实测值 0.6797 笔误 → 已修 0.6760）/ P3=7（F2–F6 已修；F7 初始朝向 160ms 延迟接受现状；F8 `WeaponHold` 回落分支补测登记遗留）。
- QA（`.cache/evidence/IT-018/qa-scoped.md`）：结论「通过」10/10 = 100%，未覆盖 1 项 = 人工观感（`未覆盖（待人工看截图）`）；`qa-full` 不触发（未触 §6.4 清单）。
- 命令级证据：`python art/scripts/art_checks.py` exit 0 `all_ok= 1`（`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`、`shadow_ok= 232`、`pivot_ok= 232`、`merchant_ok= 4`）；`check_art_metrics.py` / `check_art_colors.py` / `art_selftest.py` exit 0；`build_actor_frames.py --actor all --verify` PASS 232；`dotnet test client\Core.Tests\Core.Tests.csproj` 107 通过 0 失败；`schema_ok= 1`；`godot --headless --path client --quit-after 120` exit 0 零 `SCRIPT ERROR`；录帧 20 帧 1152×648（`.cache/shots/IT-018/`）。
- 证据路径：`.cache/iterations/IT-018-{s0,s1,s2,s4,s5,s6,contract}.md`、`.cache/evidence/IT-018/{s4-source,s4-scripts,s4-data-core,s4-checks,s4-runtime,s5-review,qa-scoped}.md`、`.cache/design-board/2027-01-02-4dir-two-hold.md`、`docs/evidence/art/IT-018-b1.md`。
- 门禁 G1–G12 通过。

## 4. 遗留与风险

- 人工观感（4 向朝向、单手/双手帧切换、表 C 贴手、敌人平滑）：`未覆盖（待人工看截图）`（不阻塞收口、阻塞发布）。
- `boss_c2_e.jpg` 源图偏糊（按现状出帧）；`enemy_b` 质心极差 0.61、`ACTION_AREA_TOL` 实测 0.499 为最紧边界。
- 商人 4 帧冻结基线（现行管线无法字节复现；重出需另立任务）。
- F8：`CombatBridge.WeaponHold` 4 个回落分支未加单测（P3 遗留）。
- 录帧前需重新编译 C# 程序集（`dotnet build client/Client.csproj`）。
- 外来 5 项（3 个 scheduler 文件 + `draw_actors.py`/`draw_merchant.py` stat-only）未提交、不改动。

## 5. 下一步

- `next_iteration_id`：IT-019；`下一次应复制阶段：S0`。
- 相关路径：`docs/handoff/IT-018-directions-two-hold.md`、`.cache/iterations/IT-018-candidates.md`、`art/ART.md` 5.0.0、`docs/design/roguelike-assets.md` 3.0.0、`docs/design/roguelike-core.md` 0.5.0、`docs/design/combat-loop.md` 0.4.0。
- 候选方向（≥2，标首推）：
  1. **首推**：IT-019 — **子弹只朝枪口方向发射**（用户 2027-01-02 后续需求；原话「主角帧与枪口也可能不一致的问题，解决方案是以后发射子弹只能是枪口方向」；初版原话「只朝主角面向的方向开火」）。范围：开火/子弹方向与自动瞄准逻辑（`client/Core/**` 或 `CombatBridge` + `main.gd`）、`docs/design/combat-loop.md`；级别 L1/L2（若触结算/确定性则 L2 并复核 `rules_version`）；风险中；需 S1 调研影响面。
  2. IT-019 候选：人工视觉确认（用户看 4 向 + 两套帧录帧/素材）+ 遗留清理（F8 补测、`boss_c2_e` 源图重出、商人帧是否改路线④）；L1；范围：看图确认 + 测试 + 源图/帧；风险低。
  3. IT-019 候选：`roguelike-assets.md` §13 其余未关闭项与视觉打磨（如小怪/Boss 观感）；L1；风险低。

## 6. 不要做

- 不改 `shared/data` 其他键、不改 `RoguelikeRun` 结算逻辑、不把 `hold` 用于结算/随机/StateHash；不把 `rules_version` 改动混入纯表现迭代。
- 不把源图/样片放进 `client/Art/Sprites/`；不手写 `.import`；不重出商人 4 帧除非另立任务。
- 不改写历史交接、历史契约、历史 Iteration / Decision 条目；不写语雀；不升发布版本 / 不打 tag。
- 不提交外来 5 项（3 个 scheduler 文件 + `art/scripts/draw_actors.py`、`draw_merchant.py`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-018-directions-two-hold.md；4) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）；5) IT-018 交接 §5 的下一迭代候选清单。
确认：分支 main、git status --short、iteration_id=IT-018（下一号见 next_iteration_id=IT-019）、internal_version=v0.1.0-dev.18、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-019。
```
