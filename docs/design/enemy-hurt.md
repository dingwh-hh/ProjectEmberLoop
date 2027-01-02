# enemy-hurt（敌人受击）

状态：已评审
负责人：本人
范围：M0 最小可玩范围（1 角色 / 3 敌人 / 1 地图 / 1 武器）内的敌人受击规则与表现（Boss 敌人 `enemy.boss_c1` / `enemy.boss_c2` 同样适用，无例外）；不含敌人 AI 与整局流程（见 `docs/design/combat-loop.md`、`docs/design/roguelike-core.md` 4.10）
关联配置：shared/data/combat.json
关联 proto：无
版本：0.6.0

## 1. 需求摘要

| 项 | 内容 |
|---|---|
| 需求名 | enemy-hurt |
| 一句话玩法 | 子弹命中存活敌人 → 扣除生命 + 受击闪白 + 击退；生命归零则死亡，死亡后不再受击 |
| 触发条件 | 子弹碰撞敌人，且敌人当前存活（生命 > 0） |
| 输入 | `weapon.damage`、`weapon.knockback`、`enemies[].maxHp`、`enemies[].hitFlashMs`（均取自 `shared/data/combat.json`） |
| 输出 | 事件 `EnemyDamaged`、`EnemyDied`；表现：受击帧序列 + 白闪叠层 + 击退 |
| 涉及服务端接口 | 无（服务器不跑战斗，按交接文档 §9 第 7 条口径；4 个接口不变） |
| 不做项 | 护甲、元素伤害、多段命中、无敌帧、死亡动画与掉落（详见第 5 章） |

## 2. 玩法规则

### 2.1 状态与触发

| 当前状态 | 触发 | 处理 | 结果状态 | 输出 |
|---|---|---|---|---|
| 存活 | 子弹命中 | 生命扣减 `weapon.damage`，下限为 0（不出负血） | 存活（扣减后生命 > 0） | `EnemyDamaged` |
| 存活 | 同上一次命中 | 受击表现：播放受击帧序列（4 向 `hit` 3 帧，每帧 40 ms、总 120 ms 单次，再次受击从 01 重播）；白闪叠层：叠加在受击帧之上的白色高亮，持续 `enemies[].hitFlashMs`（为 0 时不叠加白闪，受击帧仍播放）；击退：命中瞬间沿子弹飞行方向位移 `weapon.knockback`（不衰减） | 存活 | 受击帧序列 + 白闪叠层 + 击退 |
| 存活 | 命中后生命 ≤ 0 | 立即死亡，并立即从场上消失 | 死亡 | `EnemyDied` |
| 死亡 | 子弹命中 | 不结算（不扣血、不闪白、不击退、不发事件） | 死亡 | 无 |

### 2.2 补充规则

1. 单次命中只结算一次伤害；不做多段伤害。
2. 不设无敌帧：存活期间每一发命中都按 2.1 结算，直到死亡。
3. 致死判定：命中后生命 ≤ 0 即死亡；生命恰好等于单次伤害时同样判死亡。
4. 生命下限为 0，任何情况下不出现负血。
5. 受击表现（EH-1，IT-002 修订）：
   - 受击帧序列：按 `art/ART.md` 5.0.0 §2.4 的 `hit` 帧出图与播放——4 向逐向独立帧（`<dir>` ∈ {`n`, `e`, `s`, `w`}，取敌人当前朝向，缺省朝 S），每方向 3 帧（01 后仰最大 → 02 回弹 → 03 回正），每帧 40 ms、总 120 ms 单次播放、不循环；再次受击从 01 重播（重新计时）；受击帧不改变逻辑状态与判定（纯表现）。
   - 白闪叠层（IT-003 修订，3.2.0 近似口径，视觉参数以 `art/ART.md` 3.7.0 §2.7 为准）：由原「整帧纯白覆盖」改为**与受击帧叠加的白色高亮 / 叠层**，叠在受击帧之上、不替换受击帧；叠层范围为**近似 body 蒙版（含误差范围）**——以「形态学 + 颜色启发式」近似 body 像素（对 opaque 像素 3×3 腐蚀 3 圈 e3，Boss 与常规敌人腐蚀深度统一 1 圈发光环，并剔除脚底阴影椭圆像素与发光环颜色像素）；排除脚底阴影（阴影 0 覆盖，脚下不出现白斑）；叠层颜色纯白 `#ffffff`、alpha = 0.35（正常混合；原 α 0.6 与整帧 opaque 蒙版作废）；该蒙版为近似实现，允许误差范围：发光环误覆 ≤8% opaque、body 漏覆 ≤10% body；叠层后对比度 ≥ 5.8、蒙版面积占帧 opaque 57–77%；不再要求「保留 1 px 外轮廓」原色 100% 保留（按上述误差范围验收）；`enemies[].hitFlashMs` 仍为白闪时长（0–500 ms，数值与配置不变），闪白期间再次受击按新一次命中重新计时；受击帧 3 帧 / 120 ms 时序不变。
   - 叠加与 `hitFlashMs=0`：白闪叠层与受击帧序列独立计时、互不冲突（叠层按 `hitFlashMs`，帧序列固定 120 ms）；`enemies[].hitFlashMs` 为 0 时不叠加白闪（EH-5），但受击帧序列仍正常播放（120 ms）。
   - 致死命中：命中后生命 ≤ 0 直接死亡并立即消失（EH-4），不播放受击帧序列与白闪叠层。
6. 击退（EH-2）：命中瞬间沿子弹飞行方向位移 `weapon.knockback`（逻辑单位，1 单位 = 1 px），不随距离衰减。
7. 死亡表现（EH-4）：死亡后立即从场上消失；死亡后不再触发受击事件，也不再进入受击帧（维持不做死亡动画）。
8. Boss 敌人（`enemy.boss_c1` / `enemy.boss_c2`）的受击与死亡同样适用 2.1 / 2.2，无例外（不设无敌帧；受击帧序列 + 白闪叠层 + 击退同规则，Boss 受击帧 128 × 128、4 向 × 3 帧）；Boss 阶段、攻击与敌方子弹见 `docs/design/roguelike-core.md` 4.10。

## 3. 数值与配置

- 配置唯一来源：`shared/data/combat.json`；约束定义：`shared/data/combat.schema.json`（JSON Schema draft 2020-12）。
- 本章只写键名与上下限，不重复维护数值；改数值只改 `shared/data/combat.json`，不改本文与代码。
- 下列键的当前取值均为「AI 初值，可调」，不是最终值；人试玩后直接改 `shared/data/combat.json`。

| 键名 | 含义 | 单位 | 上下限（schema） | 来源 |
|---|---|---|---|---|
| `enemies[].id` | 敌人编号（`enemy.a` / `enemy.b` / `enemy.c`；Boss 敌人 `enemy.boss_c1` / `enemy.boss_c2`） | — | 匹配 `^enemy\.[a-z0-9_]+$`（IT-001 由枚举 `enemy.a`–`enemy.c` 放宽） | AI 初值，可调 |
| `enemies[].maxHp` | 敌人最大生命值 | 点 | 1–9999 | AI 初值，可调 |
| `enemies[].hitFlashMs` | 受击闪白时长（0 = 不闪白） | 毫秒 | 0–500 | AI 初值，可调 |
| `enemies[].contactCooldownMs` | 同一敌人对玩家接触伤害的冷却（见 `combat-loop.md`） | 毫秒 | 0–60000 | AI 初值，可调 |
| `weapon.damage` | 单发伤害 | 点 | 1–999 | AI 初值，可调 |
| `weapon.knockback` | 命中瞬时位移（不衰减） | px（逻辑单位，1 单位 = 1 px） | 0–999 | AI 初值，可调 |
| `map.width` | 地图宽度（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `map.height` | 地图高度（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–9999 | AI 初值，可调 |
| `player.contactRadius` | 玩家接触判定半径（见 `combat-loop.md`） | px（逻辑单位，1 单位 = 1 px） | 1–999 | AI 初值，可调 |

- 初值现状：初值见 `shared/data/combat.json`（AI 初值，可调）。
- `enemies[].boss` 段（阶段与攻击参数，IT-001 新增）不参与受击结算，见 `docs/design/roguelike-core.md` 6.2。

## 4. 素材清单

素材风格、画布、视角、帧数与命名以 `art/ART.md`（5.0.0 像素霓虹规格）与 `docs/design/roguelike-assets.md`（3.0.0）为唯一契约；下表为敌人受击帧（含 Boss 敌人）摘要。

**4 向受击帧（IT-018 改 4 向，共 60 张：常规敌人 3 × 12 = 36 + Boss 2 × 12 = 24；原 IT-002 8 向 120 张口径作废；S4 已落盘 2027-01-02，全游戏 4 向帧实测 Player 48 / Enemies 108 / Boss 72，总 png 296，斜向残留 0）**

| 资产名模板 | 类别 | 数量 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 锚点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| `enemy_a_hit_<dir>_<NN>` | 常规敌人受击帧 | 12 张（4 向 × 3 帧） | 64 × 64 | 俯视 90°（4 向逐向独立帧） | `enemy_a_hit_<dir>_<NN>.png` | 3（01–03） | 脚底中心 `(32, 52)` | IT-002 8 向已落盘；IT-018 4 向已落盘（S4，2027-01-02） |
| `enemy_b_hit_<dir>_<NN>` | 常规敌人受击帧 | 12 张（4 向 × 3 帧） | 64 × 64 | 俯视 90°（4 向逐向独立帧） | `enemy_b_hit_<dir>_<NN>.png` | 3（01–03） | 脚底中心 `(32, 52)` | IT-002 8 向已落盘；IT-018 4 向已落盘（S4，2027-01-02） |
| `enemy_c_hit_<dir>_<NN>` | 常规敌人受击帧 | 12 张（4 向 × 3 帧） | 64 × 64 | 俯视 90°（4 向逐向独立帧） | `enemy_c_hit_<dir>_<NN>.png` | 3（01–03） | 脚底中心 `(32, 52)` | IT-002 8 向已落盘；IT-018 4 向已落盘（S4，2027-01-02） |
| `enemy_boss_c1_hit_<dir>_<NN>` | Boss 受击帧 | 12 张（4 向 × 3 帧） | 128 × 128 | 俯视 90°（4 向逐向独立帧） | `enemy_boss_c1_hit_<dir>_<NN>.png` | 3（01–03） | 脚底中心 `(64, 104)` | IT-002 8 向已落盘；IT-018 4 向已落盘（S4，2027-01-02） |
| `enemy_boss_c2_hit_<dir>_<NN>` | Boss 受击帧 | 12 张（4 向 × 3 帧） | 128 × 128 | 俯视 90°（4 向逐向独立帧） | `enemy_boss_c2_hit_<dir>_<NN>.png` | 3（01–03） | 脚底中心 `(64, 104)` | IT-002 8 向已落盘；IT-018 4 向已落盘（S4，2027-01-02） |

**旧固定名兼容别名（5 张，已删除：IT-008，2026-12-31；非渲染主路径）**

| 资产名 | 类别 | 数量 | 画布（px） | 视角 | 命名 | 状态 |
|---|---|---|---|---|---|---|
| `enemy_a_hit_01` / `enemy_b_hit_01` / `enemy_c_hit_01` | 敌人受击帧兼容别名 | 3 张 | 64 × 64 | 俯视（默认朝 S） | `enemy_<x>_hit_01.png`（= `enemy_<x>_hit_s_01.png` 语义） | 已删除（IT-008，2026-12-31） |
| `enemy_boss_c1_hit_01` / `enemy_boss_c2_hit_01` | Boss 受击帧兼容别名 | 2 张 | 128 × 128 | 俯视（默认朝 S） | `enemy_boss_c<n>_hit_01.png`（= `enemy_boss_c<n>_hit_s_01.png` 语义） | 已删除（IT-008，2026-12-31） |

说明：

- 画布、视角、帧数与锚点以 `art/ART.md`（5.0.0）与 `docs/design/roguelike-assets.md`（3.0.0）§7 为准：常规敌人 64 × 64、Boss 敌人 128 × 128（透明底 RGBA、二值 alpha）；`<dir>` ∈ {`n`, `e`, `s`, `w`}，`<NN>` 两位帧号从 01 起；色数 8–24（不含透明）。
- 受击帧序列（EH-1）：4 向 × 3 帧（每帧 40 ms、总 120 ms 单次，01 后仰最大 → 02 回弹 → 03 回正；再次受击从 01 重播）；方向取敌人当前朝向 `<dir>`，缺省朝 S；旧固定名 `*_hit_01.png`（5 张）兼容别名已删除（IT-008，2026-12-31，含 `.png.import`），不再有兼容别名或缺失回退（`client/main.gd` 回退逻辑同步移除，缺帧走纯色圆形占位）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（非别名）。
- 白闪叠层（EH-1，0.4.0 修订，0.5.0 补视觉参数，0.5.1 改近似口径）：素材只出受击帧（不含白闪）；白闪为叠加在受击帧之上的白色高亮 / 叠层，不替换受击帧，持续 `enemies[].hitFlashMs`；`enemies[].hitFlashMs` 为 0 时不叠加白闪，受击帧仍正常播放（120 ms）；叠层范围为**近似 body 蒙版（含误差范围）**（形态学 + 颜色启发式，e3，Boss 与常规敌人腐蚀深度统一 1 圈）、排除脚底阴影（阴影 0 覆盖）、alpha 0.35、叠层后对比度 ≥ 5.8、蒙版面积 57–77%、发光环误覆 ≤8% opaque、body 漏覆 ≤10% body（参数见 `art/ART.md` 5.0.0 §2.7）。
- 4 向受击帧 60 张（IT-018；原 8 向 120 张于 2026-12-29 IT-002 S4 落盘的历史记录保留）S4 已落盘并配 `.png.import`（2027-01-02：全游戏 4 向帧实测 Player 48 / Enemies 108 / Boss 72、总 png 296、斜向残留 0、`build_actor_frames.py --actor all --verify` PASS 232、`art_checks.py` 退出码 0 且 `all_ok= 1`、`anim_total= 228`、`pixel_ok= 232`；证据 `docs/evidence/art/IT-018-b1.md`、`.cache/evidence/IT-018/s4-checks.md`）。
- 原 5 张旧固定名（`enemy_a_hit_01` / `enemy_b_hit_01` / `enemy_c_hit_01`，64 × 64；`enemy_boss_c1_hit_01` / `enemy_boss_c2_hit_01`，128 × 128）已删除（IT-008，2026-12-31，含 `.png.import`），`client/main.gd` 回退常量与分支同步移除（缺帧走纯色圆形占位）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（非别名）；2026-12-28 的写实风出图（512 × 512）已于 2026-12-29 随 IT-001 切换像素霓虹规格（`art/ART.md` 2.0.0），不再作为新素材依据。
- Boss 阶段切换以表现层着色 / 闪白表达，不新增阶段专用帧（IT-002 起 Boss 受击帧按 4 向 `hit` 3 帧出图，`roguelike-assets.md` §7.2）。

## 5. 验收与不做

### 5.1 验收方式

| 判据 | 执行 | 观察值 |
|---|---|---|
| §2.4 ① schema 校验 | 在仓库根执行 §2.4 命令 ① | 输出 `schema OK` |
| AC-M0-2（正常） | `dotnet test client\Core.Tests\Core.Tests.csproj --filter "FullyQualifiedName~Combat"` | 末行 `Passed!`、`Failed: 0`；stdout 含 `enemy_hurt_hp= 20` 与 `hp_from_config= True` |
| AC-M0-5（边界） | 同上命令 | stdout 含 `hp_floor= 0`、`hit_after_death= 0`、`killed= True` |
| AC-E5（边界） | 按 §10 AC-E5 改坏 `shared/data/combat.json` 后执行 §2.4 ① | 报错含 `should be non-empty` 与 `greater than the maximum of 999`；恢复后输出 `schema OK` |
| AC-E8（契约） | 按 §10 AC-E8 执行单源真相命令 | `json_files= N`（N≥1）且 `missing_schema= 0`；`docs\design\*.md` 中 `shared/data/` 命中数 >0 |
| M0 AC-E1（正常） | 按 §7.2 第 1–9 步走完敌人受击 | 5 个产物路径均返回 `True`；`schema OK`；测试末行 `Passed!`、`Failed: 0`；`git status --porcelain` 为空 |
| 素材验收（契约，IT-018 4 向，S4 已落盘实测 2027-01-02；历史 IT-008 实测见证据） | 在仓库根执行 `docs/design/roguelike-assets.md` §12.1 AC-A3、AC-A5、AC-A9、AC-A11、AC-A12 | 实测（S4，2027-01-02）：Player 48 / Enemies 108 / Boss 72、含商人 4 帧共 232、总 png 296、斜向残留 0、`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`、`shadow_ok= 232`、`pivot_ok= 232`（`art_checks.py` exit 0 `all_ok= 1`）；`build_actor_frames.py --actor all --verify` PASS 232；原预期 `png_files= 296`、`enemy_anim= 108`、`boss_anim= 72`、`enemy_compat= 0`、`anim_missing= 0`、`canvas_bad= 0` 沿用（`png_files` / `missing_import` 为历史口径字段，脚本无产出，见 `roguelike-assets.md` §13 字段口径补记）；原 IT-008 实测 476 保留于证据 `.cache/evidence/IT-008/acceptance-assets.txt`；证据 `docs/evidence/art/IT-018-b1.md`、`.cache/evidence/IT-018/s4-checks.md` |
| 白闪视觉（契约，S4 已实现：2026-12-29；3.2.0 近似口径，S4 返工统一 e3） | S4 已实现（`client/main.gd`：`HIT_FLASH_OVERLAY_ALPHA = 0.35`、近似 body 蒙版叠层，Boss 与常规敌人腐蚀深度统一 1 圈 e3）；实机受击录帧 / 截图（`hitFlashMs > 0`）对照 `art/ART.md` 5.0.0 §2.7 验收数值口径，视觉项（叠层后对比度、阴影不白、蒙版面积）待 S6 复看确认（未覆盖（待人工看截图）） | 近似 body 蒙版（含误差范围）：形态学 + 颜色启发式、排除脚底阴影（阴影 0 覆盖）、α 0.35；叠层后对比度 ≥ 5.8、蒙版面积占 opaque 57–77%、发光环误覆 ≤8% opaque、body 漏覆 ≤10% body；Boss 与常规敌人腐蚀深度统一 1 圈（e3）；`hitFlashMs` 数值与受击帧 3 帧 / 120 ms 时序不变；外轮廓保留按容差验收 |

### 5.2 不做

- 不做护甲、元素伤害、多段命中、暴击、吸血。
- 不做无敌帧。
- 不做死亡动画、尸体、掉落与击杀奖励。
- 不做敌人 AI 与整局流程（归 `docs/design/combat-loop.md`）。
- 不做音效（归音频方案）。

## 6. 待确认

本期无未决事项：原 5 项已由本人于 2026-12-28 拍板并回填至 2.1 / 2.2 / 4 章（EH-1 闪白为整帧纯白覆盖；EH-2 命中瞬时位移 `weapon.knockback`、不衰减；EH-3 M0 只出 `enemy_a_hit_01`；EH-4 死亡后立即消失；EH-5 `enemies[].hitFlashMs` 为 0 时不闪白）。后续新增未决项在此登记。

- 2026-12-29 IT-002 修订：EH-1 白闪由「整帧纯白覆盖」改为与受击帧叠加的白色高亮 / 叠层（§2.2 第 5 条），并新增受击帧序列（8 向 `hit` 3 帧 × 40 ms = 120 ms，`hitFlashMs=0` 仍播受击帧）；EH-2 击退、EH-4 死亡立即消失（不做死亡动画）、EH-5 维持不变。
- 遗留（交接登记）：Boss 8 向受击帧 48 张本轮无运行时消费者（Boss 程序未实现，IT-001 遗留），验收仅到素材级（见 `docs/design/roguelike-assets.md` §13 Q-4）。
- 2026-12-29 IT-003 修订（0.4.0 → 0.5.0）：EH-1 白闪叠层视觉参数写死为 body 蒙版、排除脚底阴影与 2 圈发光环、alpha 0.35、保留 1 px 外轮廓（与 `art/ART.md` 3.1.0 §2.7 一致）；`hitFlashMs` 数值与受击帧时序不变；§5.1 增白闪视觉验收行。
- 2026-12-29 IT-003 S6 返工修订（0.5.0 → 0.5.1，F-01 裁定）：白闪 body 蒙版为「形态学 + 颜色」近似实现，S5 F-01 实测偏差（发光环误覆 0.2–7.8% opaque、body 漏覆 0.8–9.3% body、Boss 腐蚀深度曾为 e4、body 最外 1 px 外轮廓被覆盖；数值判据达标）；用户 2026-12-29 裁定「接受近似，修正口径与注释」——EH-1 改为近似 body 蒙版（含误差范围）口径（发光环误覆 ≤8% opaque、body 漏覆 ≤10% body、阴影 0 覆盖、蒙版面积 57–76%、对比度 ≥ 5.8、α 0.35；Boss 与常规敌人腐蚀深度统一 1 圈 e3），与 `art/ART.md` 3.2.0 §2.7 一致；登记见 `docs/design/roguelike-assets.md` §13 Q-9。

### Open

| # | 未定项 | 占位口径 | 回填条件 |
|---|---|---|---|
| O-1 | IT-018 4 向受击帧 60 张重出与验收实测（`enemy_anim= 108`、`boss_anim= 72`、`png_files= 296`） | 已回填并关闭（S4，2027-01-02）：4 向受击帧 60 张已落盘（常规敌人 3 × 12 = 36 + Boss 2 × 12 = 24）；实测 Player 48 / Enemies 108 / Boss 72、总 png 296、斜向残留 0、`anim_total= 228`、`pixel_ok= 232`（`art_checks.py` exit 0 `all_ok= 1`）、`build_actor_frames.py --actor all --verify` PASS 232 | 已关闭（S4） |
| O-2 | 美术阈值重校准（受击帧像素检测 / 朝向一致性） | 已回填（S4，2027-01-02）：见 `art/ART.md` §4.4 第 3 组与 `roguelike-assets.md` §13 Q-50（`PIXEL_SPECS`、`ACTION_*`、`MIRROR_FLOOR`、`XOR_MIN` 等前后值） | 已关闭（S4） |

## 7. 评审记录

| 评审人 | 日期 | 结论 |
|---|---|---|
| 本人 | 2026-12-28 | 通过（状态：已评审）：玩法与范围已评审；数值仍为 AI 初值，可调 |
| 本人 | 2026-12-28 | 变更记录：按用户裁定将素材口径统一为 512×512 并补 3 张僵尸受击帧（§4） |
| 本人 | 2026-12-29 | 变更记录（IT-001，0.2.0 → 0.3.0）：Boss 敌人受击 / 死亡沿用本规则（§1、§2.2 第 8 条）；`enemies[].id` 放宽并注明 `boss` 段不参与受击结算（§3）；§4 素材清单同步至 `art/ART.md` 2.0.0 与 `roguelike-assets.md` 0.4.0（常规 64 × 64、Boss 128 × 128、新增 2 张 Boss 受击帧） |
| 本人 | 2026-12-29 | 变更记录（状态同步）：§4 素材状态列改为已落盘（像素霓虹；常规 3 张 64 × 64 已重出、Boss 2 张 128 × 128 已落盘，均配 `.png.import`）；规则与数值未改 |
| 本人 | 2026-12-29 | 变更记录（IT-002，0.3.0 → 0.4.0）：受击表现改为受击帧序列（8 向 `hit` 3 帧 × 40 ms）+ 白闪叠层 + 击退；EH-1 修订为与受击帧叠加的白色高亮 / 叠层（`hitFlashMs` 仍为闪白时长；`hitFlashMs=0` 仍播受击帧；致死命中不播受击帧）；EH-2 / EH-4 / EH-5 不变；§4 素材清单同步 `art/ART.md` 3.0.0 与 `roguelike-assets.md` 0.5.0（8 向受击帧 120 张待 S4 落盘 + 旧固定名 5 张兼容别名）；§5.1 增素材验收引用；结算规则与数值未改 |
| 本人 | 2026-12-29 | 变更记录（IT-003，0.4.0 → 0.5.0）：§2.2 EH-1 白闪叠层同步 `art/ART.md` 3.1.0 §2.7（仅 body 蒙版、排除脚底阴影与 2 圈发光环、α 0.35、保留 1 px 外轮廓；`hitFlashMs` 与受击帧 3 帧 / 120 ms 时序不变）；§4 引用同步 `art/ART.md` 3.1.0 与 `roguelike-assets.md` 0.6.0；§5.1 增白闪视觉验收行；§6 登记 IT-003 修订；结算规则与数值未改 |
| 本人 | 2026-12-29 | 状态同步（IT-003 S4 已实现）：§5.1 白闪视觉验收行状态改为已实现（S4，2026-12-29），对比度等数值项与视觉项待 S6 截图 / 人工确认；规则与数值未改 |
| 本人 | 2026-12-29 | 变更记录（IT-003 S6 返工，0.5.0 → 0.5.1）：§2.2 EH-1 白闪叠层改为近似 body 蒙版（含误差范围）口径（与 `art/ART.md` 3.2.0 §2.7 一致：形态学 + 颜色近似、排除脚底阴影 0 覆盖、蒙版面积 57–76%、对比度 ≥ 5.8、发光环误覆 ≤8% opaque、body 漏覆 ≤10% body、α 0.35；Boss 与常规敌人腐蚀深度统一 1 圈 e3）；取消「严格仅 body / 保留 1 px 外轮廓」绝对口径；§4 引用同步 `art/ART.md` 3.2.0 与 `roguelike-assets.md` 0.7.0；§5.1 白闪视觉验收判据同步，素材验收总数改 466；§6 登记 F-01 裁定；结算规则与数值未改 |
| 本人 | 2026-12-29 | 状态同步（IT-003 S4 返工已落盘，版本保持 0.5.1）：§5.1 素材验收行状态改为「S4 返工已落盘并实测：2026-12-29」（`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`canvas_bad= 0`，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；白闪视觉行补「S4 返工统一 e3」注记，视觉项待 S6 复看；规则与数值未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 第 9 轮场景重做，版本保持 0.5.1）：§4 / §5.1 引用同步 `art/ART.md` 3.3.0 与 `roguelike-assets.md` 0.8.0（素材总数 466 → 467，新增 `Scenes/scene_street_01.png` 待落盘；门重做为 32 × 64 俯视 T1 双开滑门）；§5.1 素材验收行补「第 9 轮场景重做后总数 467 待复验」；规则与数值未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 场景搭建已落盘，版本保持 0.5.1）：§5.1 素材验收行状态改为「场景搭建已落盘并实测：2026-12-30」（`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`canvas_bad= 0`，证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）；规则与数值未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 第 2 轮场景搭建，版本保持 0.5.1）：§4 引用同步 `art/ART.md` 3.4.0 与 `roguelike-assets.md` 0.9.0（素材总数 467 → 482，新增 15 个独立楼 / 车道具待落盘）；§5.1 素材验收行补「第 2 轮场景搭建后总数 482 待复验」；规则与数值未改 |
| 本人 | 2026-12-30 | 状态同步（IT-003 场景第 2 轮已落盘，版本保持 0.5.1）：§5.1 素材验收行状态改为「场景第 2 轮已落盘并实测：2026-12-30」（`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`canvas_bad= 0`，证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；规则与数值未改 |
| 本人 | 2026-12-30 | 登记（S6 R-11 / S5 F-1，对应 `roguelike-assets.md` §13 Q-13，白闪近似蒙版面积包络收尾）：`client/main.gd` 面积包络收尾（>77% 时按行序裁 glow 色蒙版像素）在 9 帧 `enemy_boss_c1` 实际裁掉 335 px 内部 body 像素（`#5c268c` / `#9d4edd`，与 Boss 本体同色）；裁后 body 漏覆 1.22–2.44%（≤10%）、阴影 0 覆盖、蒙版面积 60.10–77.00%、发光环误覆 ≤7.94%、对比度 5.831 均达标；用户 2026-12-30 裁定接受并登记（保留 clamp；Boss 程序后续迭代可复核）；§2.2 正文口径未改 |
| 本人 | 2027-01-02 | 变更记录（IT-018 S2 设计，0.5.2 → 0.6.0）：全游戏 4 向——§2.1 / §2.2 受击帧序列由 8 向改为 4 向（`<dir>` ∈ {n, e, s, w}，无斜向）；§4 受击帧清单 120 → 60 张（常规敌人 3 × 12 = 36 + Boss 2 × 12 = 24；行内状态注明 IT-002 8 向已落盘、IT-018 4 向待 S4 落盘）；§5.1 素材验收预期同步 296 / 108 / 72（待 S4 实测回填）；引用同步 `art/ART.md` 5.0.0 / `roguelike-assets.md` 3.0.0；新增 `### Open`；受击规则、数值与配置键未改；历史 IT 条目未改写 |
| 本人 | 2026-12-31 | 变更记录（IT-008，0.5.1 → 0.5.2）：§4 旧固定名兼容别名 5 张状态改为「已删除（IT-008，2026-12-31）」，删除兼容别名 / 缺失回退口径，注明 `merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（非别名）；§5.1 素材验收行总数改为 476（`png_files= 476`、`rgba_ok= 476`、`alpha_binary_ok= 476`、`nonempty= 476`，证据 `.cache/evidence/IT-008/acceptance-assets.txt`）；§2.2 / §4 / §5.1 引用同步 `art/ART.md` 3.7.0 与 `roguelike-assets.md` 1.1.0；受击规则、数值与配置键未改 |
| 本人 | 2027-01-02 | 状态同步（IT-018 S4 已落盘，版本保持 0.6.0）：§4 受击帧清单 5 行状态与 §5.1 素材验收行改为「IT-018 4 向已落盘（S4，2027-01-02）」并补实测（Player 48 / Enemies 108 / Boss 72、总 png 296、斜向残留 0、`anim_total= 228`、`pixel_ok= 232`、`action_consistency_ok= 4`、`shadow_ok= 232`、`pivot_ok= 232`、`--actor all --verify` PASS 232）；`### Open` O-1 / O-2 已回填关闭；受击规则、数值与配置键未改；历史 IT 条目未改写 |
