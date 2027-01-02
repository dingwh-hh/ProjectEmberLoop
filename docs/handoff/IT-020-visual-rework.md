# IT-020 交接：主角观感返工（3/4 斜俯视 + 8 向 + 空手源图 + 武器小图重画 + 新增检测）

- 迭代号：IT-020（visual-rework）｜ 内部版本：v0.1.0-dev.20 ｜ 发布版本：无 ｜ rules_version：4（不变）｜ protocol_version：0.1.0 ｜ 分支：main ｜ 日期：2027-01-03

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-020 |
| next_iteration_id | IT-021 |
| internal_version | v0.1.0-dev.20 |
| release_version | 无 |
| rules_version | 4（不变） |
| protocol_version | 0.1.0 |
| stage | S7 收口完成（stage=idle） |
| handoff | docs/handoff/IT-020-visual-rework.md |
| 设计文档 | `art/ART.md` 6.0.0、`docs/design/roguelike-assets.md` 4.0.0 |
| 最近提交 | 见本迭代收口提交（main）；上一提交基线 `0a0f892` |
| 验证状态 | `art_checks.py` exit 0 `all_ok= 1`（`anim_total= 276`、`pixel_ok= 280`、`action_consistency_ok= 8`、新增 5 组检查全过）；`check_art_metrics.py` / `check_art_colors.py` / `art_selftest.py` exit 0；`--verify` PASS 280；QA 12/12；Review 复检通过；门禁 G1–G12 通过 |

## 2. 本版改了什么

- **范围**：**只改主角**（用户拍板「这一版只负责处理主角，不处理其他人物」）；主角 3/4 斜俯视（俯角 45° 以内、Q 版 2 头身不改）+ 主角 8 向；小怪 / Boss 仍 4 向 90° 俯视，商人冻结，场景不动（混搭已接受）。
- **主角源图**：16 张空手（不画枪；男性幸存者、不戴帽、及颌深发 + 刘海、轮廓描边每帧一致）；一致性方案 = 角色设定图 `reference_player.jpg` → 姿势母图 `pose_one` / `pose_two`（瞄准）→ 逐帧 3 候选自动筛 → 3 次人工确认；`two_se` / `two_sw` 幅度加大版。
- **主角帧**：96 帧（`one` 48 + `two` 48；8 向 × idle 2 + walk 4）；动画合计 276 / 含商人 280 / Sprites 总 png 344；小怪 108 / Boss 72 / 商人 4 字节未变。
- **武器小图**：3 把手部武器小图重画（AI raw `weapon_{pistol,smg,shotgun}_raw.jpg` + 后处理脚本 `art/scripts/build_weapon_hands_it020.py`）；武器可换叠加（空手源图 + 按当前武器叠加小图、旋转跟准星）。
- **行走**：出帧手脚摆动 2–3 px + 运行时 bob 1 px / 武器摆动 ±4°（`PLAYER_WEAPON_SWAY_RAD = 0.0698131700797732`）/ 帧相位 400 ms 起步对齐；idle 与静止为 0。
- **新增检查**（`art/scripts/art_checks.py`）：主角单手 / 双手武器形态检测（`player_form_ok`）、主角一致性检测含身高 / 比例（`player_consistency_ok`）、角色部件一致性检测 A1–A12（`player_parts_ok`）、主角朝向检测 B1–B5（`player_orient_ok`）、动画帧差异 C13 / C14 / C16（`player_anim_ok`）、武器小图（`weapon_lum_ok` / `weapon_opaque_ok` / `weapon_distinct_ok` / `hand_metrics_ok`）；阈值重校前后值 Q-52..Q-57 登记；O-5..O-10 关闭。
- **运行时 `client/main.gd`**：主角 8 向分箱 22.5°、敌人 / Boss 4 向 + 150 ms 缓冲不变；`_hand_offset` 表 B-1 / 表 C 8 向实测回填；`_draw_hand_weapon` 按当前武器 id 叠加。
- **规则 / 版本**：`rules_version` 4 不变、`protocol_version` 0.1.0 不变、`internal_version` dev.19 → dev.20、`next_iteration_id` IT-020 → IT-021。

## 3. 验证与证据

- 脚本：`python art/scripts/art_checks.py` exit 0 `all_ok= 1`（`anim_total= 276`、`pixel_ok= 280`、`action_consistency_ok= 8`、`shadow_ok= 280`、`pivot_ok= 280`）；`check_art_metrics.py` exit 0 `char_frames= 280`、`frames= 344`；`check_art_colors.py` exit 0 `color_checked= 283`、`color_bad= 0`；`art_selftest.py` exit 0 6/6。
- 管线：`build_actor_frames.py --actor all --verify` → PASS 280；`--actor player --verify` → PASS 96；`build_weapon_hands_it020.py --verify` → `weapon_build= PASS`（pistol 108/14.03/8、smg 94/14.72/8、shotgun 112/10.67/8）。
- 运行时：`godot --headless --path client --quit-after 120` exit 0、零 `SCRIPT ERROR`；录帧 20 帧 1152×648（`.cache/shots/IT-020/`）；人工观感「未覆盖（待人工看截图）」。
- QA：`qa-scoped` 12/12 通过（Nit 2 条、无 Important）；Review 复检通过。
- 证据路径：`.cache/evidence/IT-020/measure-results.md`、`.cache/evidence/IT-020/qa-scoped.md`、`docs/evidence/art/IT-020-b1.md`、`docs/evidence/art/IT-020-frames/selection.json`。
- 门禁 G1–G12 通过。

## 4. 遗留与风险

- 人工看录帧确认主角观感（3/4 斜俯视、单手 / 双手瞄准姿势、8 向朝向、行走观感、武器贴手）：`未覆盖（待人工看截图）`（用户仅确认 4 张样图）。
- 场景 / 图块 / 门 / 楼车仍 90° 俯视，与主角 3/4 混搭（用户拍板本轮不动，后续统一）。
- `one_n` 实测手块在画面左侧（dx=-10.0），与历史「N/NE/E/SE 右手」规则不符（已改以实测为准，历史规则仅沿革）；表 C `sw` 实测 dx=+1.5。
- `XOR_MIN = 0.001` 极低（新 AI 8 向轮廓近同形，由 `PLAYER_ORIENT_*` 颜色差异兜底，Review Nit）。
- 换武器实机切枪录帧未执行（代码级确认已做）；`art/scripts/draw_actors.py` / `draw_merchant.py` 为外来 M 项未提交。
- IT-018 遗留：F8 `CombatBridge.WeaponHold` 单测、`boss_c2_e` 源图偏糊、商人 4 帧冻结基线、IT-018 候选「子弹只朝枪口方向发射」未启动、IT-018 交接删除 `.import` 统计差 7 条未核对。

## 5. 下一步

- `next_iteration_id`：IT-021；`下一次应复制阶段：S0`。
- 相关路径：`docs/handoff/IT-020-visual-rework.md`、`docs/evidence/art/IT-020-b1.md`、`art/ART.md` 6.0.0、`docs/design/roguelike-assets.md` 4.0.0。
- 候选方向（≥2，标首推）：
  1. **首推**：场景 / 图块 / 门 / 楼车同步改 3/4 斜俯视（接续本轮主角与场景的混搭，统一画面视角）；L2 大改；风险高；S0 需先由用户拍板透视角度与范围。
  2. 主角录帧人工视觉确认 + 遗留清理（F8 补测、`boss_c2_e` 源图、商人 4 帧、IT-018 统计核对）；L1；风险低。
  3. 「子弹只朝枪口方向发射」（IT-018 候选 1）；范围：开火 / 子弹方向与自动瞄准逻辑（`client/Core/**` 或 `CombatBridge` + `main.gd`）、`docs/design/combat-loop.md`；L1 / L2；风险中。

## 6. 不要做

- 不改写历史交接 / 契约 / Iteration / Decision 条目；不写语雀；不升发布版本 / 不打 tag。
- 不提交外来项（`art/scripts/draw_actors.py`、`art/scripts/draw_merchant.py`、scheduler 3 文件、`docs/evidence/scheduler/*`）、`.cache/`、`.delegations/`、`art/scripts/__pycache__/`；不 `git add -A`。
- 不改小怪 / Boss / 商人 / 场景素材；不把源图放进 `client/Art/Sprites/`；不手写 `.import`。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-020-visual-rework.md；4) docs/evidence/art/IT-020-b1.md；5) 语雀 wiki-home、wiki-glossary、workflow-iteration-protocol、workflow-iteration-prompt-templates（本地缓存 .cache/yuque/ 同名 .md 可读）；6) IT-020 交接 §5 的下一迭代候选清单。
确认：分支 main、git status --short、iteration_id=IT-020（下一号见 next_iteration_id=IT-021）、internal_version=v0.1.0-dev.20、rules_version=4、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-021（首推候选：场景 / 图块 / 门 / 楼车同步改 3/4 斜俯视，先请用户拍板范围与透视角度）。
```
