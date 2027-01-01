# roguelike-assets（肉鸽素材清单契约）

状态：已评审
负责人：本人
范围：roguelike 玩法（`docs/design/roguelike-core.md`）的全部 2D 素材——现有 6 类（技能图标、buff 图标、商人、主角、武器、敌人）+ IT-001 新增 3 类（Boss 敌人、场景图块、界面素材）+ IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）+ IT-003 S6 返工新增街道道具 3 张与商人 idle 3 新帧 + IT-003 第 9 轮场景重做（street 场景整图 1 张、门 4 张重做为 32 × 64 俯视 T1 双开滑门，street 旧 5 张 tile 与 Props 3 张废止）+ IT-003 第 2 轮场景搭建（street 整图改为不含楼 / 车的基础街景 + 18 个独立楼 / 车道具、每房间按 RoomId 随机布局、人物脚底阴影调整）；现状 45 张 + IT-002 新增 415 张 = 460 张，IT-003 S6 返工新增 6 张 = 466 张，IT-003 第 9 轮场景重做新增 1 张 = 467 张，IT-003 第 2 轮场景搭建新增 15 张（旧 3 张 Props 同名覆盖不增数）= 482 张（IT-008 前；IT-008 删除 6 张兼容别名后 476 张）；IT-003 新增界面素材接入规格（§9.3）；IT-004 S2（1.0.0）按方案 1「冷青 · 克制工艺风」重写界面素材与接入规格（§9，用户 2026-12-30 确认）；IT-006（1.0.1）起楼 / 车布局由核心逻辑生成、画面与碰撞同源，墙带参与碰撞（规则见 `docs/design/roguelike-core.md` 4.11）；IT-006 S6 返工（1.0.2）起 street 场景 2 个俯视红绿灯纳入障碍碰撞（§8.5）；IT-008（1.1.0）起删除 6 张旧固定名兼容别名（`player_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`），`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧，素材总数 482 → 476；19 张现行素材（技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3）改由 Qwen-Image 2512（Apache-2.0）+ 像素风 LoRA 出图并经 PIL 像素化后处理，`pixel-art-xl` 停用（授权无法确认，§13 Q-1）；street 5 张废止 tile 保留历史；美术风格、画布、视角与命名总规则见 `art/ART.md`（4.1.0）；IT-010（2.1.0）起按用户 S0 拍板写入「画面微调」四组阈值与第 5 组检查脚本 / 文档欠账（§12.2、`art/ART.md` 4.1.0 §4.4），本轮（S2）只落设计口径、不改素材 / 脚本（实现轮落盘）
关联设计：`docs/design/roguelike-core.md`、`art/ART.md`、`docs/design/enemy-hurt.md`
版本：2.3.0

## 1. 契约说明

- 本表是 roguelike 玩法素材的**唯一命名 / 路径 / 画布 / 视角 / 帧数 / 锚点契约**，程序、策划、美术并行开发均以本表为准。
- 落盘目录统一在 `client/Art/Sprites/` 下：
  - `client/Art/Sprites/`：技能图标、buff 图标、商人、武器大图、手部武器小图、旧固定名兼容别名（已删除，IT-008，2026-12-31，见 §5.2 / §7.1 / §7.2）；
  - `client/Art/Sprites/Player/`：主角 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Enemies/`：常规敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Boss/`：Boss 敌人 8 向动画帧（IT-002 新增子目录）；
  - `client/Art/Sprites/Doors/`：章节主题门（IT-002 新增子目录）；
  - `client/Art/Sprites/Tiles/`：场景图块（subway 5 张现行；street 5 张 3.3.0 废止历史保留）；
  - `client/Art/Sprites/Props/`：街道道具（独立楼 / 车 18 张，IT-003 第 2 轮场景搭建，2026-12-30）；
  - `client/Art/Sprites/Scenes/`：场景整图（IT-003 第 9 轮场景重做新增子目录）；
  - `client/Art/Sprites/UI/`：界面素材。
  - 下表路径以仓库根为基准，引擎资源路径为 `res://Art/Sprites/<相对路径>`。
- 每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改、禁止只放 png 不放 `.import`）。
- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；详细规则见 §10；画布、视角、霓虹色板、帧节奏、构图、布局与禁止项细则以 `art/ART.md`（4.1.0）为准，本契约不重复定义。
- 现状（2026-12-31，IT-009，2.0.0）：`client/Art/Sprites/` 合计 **476 张**（不变）；455 张改由 Qwen-Image 2512（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）出图 + 确定性后处理脚本（`art/scripts/art_postprocess.py`、`build_*_qwen.py`；`art/ART.md` §6）＝原 452 张程序化素材（角色 408 帧 + 商人 4 帧 + 门 4 + 手部武器 3 + 界面 12 + 街道整图 1 + 街道道具 18 + 地铁装饰图块 2）+ 3 张地铁图块按新口径重出（`floor_01/02`、`wall_01`）；IT-008 既有 16 张（技能图标 10 + buff 图标 3 + 武器大图 3）不动；street 5 张废止 tile 历史保留；角色 / 敌人 / Boss / 商人走路线③（AI 定稿 14 张存 `docs/evidence/art/IT-009-dinggao/` 仅作造型 / 配色 / 轮廓参考，几何由 `draw_actors.py` / `draw_merchant.py` 重调生成）；旧程序化脚本（`draw_doors.py` 等 12 个）标注历史；验收预期 `png_files= 476`、`missing_import= 0`、`canvas_checked= 476`、`canvas_bad= 0`、`rgba_ok= 476`、`alpha_binary_ok= 476`、`nonempty= 476`、`color_bad= 0`，新增 `art_checks.py` 与 `check_art_metrics.py` 噪声 / 深底项（§12.1）。
- 历史（2026-12-31，IT-008 设计口径）：`client/Art/Sprites/` 合计 **476 张**（较上一版 1.0.2 减少 6 张：删除 6 张旧固定名兼容别名；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧）；19 张现行素材（技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3）改由 Qwen-Image 2512（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）出图并经 PIL 像素化后处理（`art/ART.md` 3.7.0 §6.1）；street 5 张废止 tile 保留历史；验收预期 `png_files= 476`、`missing_import= 0`、`canvas_checked= 476`、`canvas_bad= 0`、`rgba_ok= 476`、`alpha_binary_ok= 476`、`nonempty= 476`（§12.1）。
- 历史（2026-12-30，IT-003 场景第 2 轮已落盘）：`client/Art/Sprites/` 合计 **482 张**（467 已落盘 + 场景第 2 轮新增 15 张：楼 02–06 5 张 + 车 03–06 4 张 + 车左向 01–06 6 张，已落盘；旧 3 个 Props 同名覆盖不增数）；`Scenes/scene_street_01.png` 已改为不含楼 / 车的基础街景（不增数）；独立道具 18 张（楼 6 + 车 12）；脚底阴影调整重出 408 帧（不增数）；实测 `png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`（Godot 导入 exit 0，reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）。
- 历史（2026-12-30，IT-003 场景搭建已落盘）：`client/Art/Sprites/` 合计 **467 张**（466 张已落盘 + 场景搭建新增 1 张 `Scenes/scene_street_01.png` 已落盘）；门 4 张 `door_<theme>_<state>.png` 已重出为 **32 × 64** 俯视 T1 双开滑门并落盘；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；实测 `png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`scene_ok= 1`、`door_top_ok= 4`（Godot 导入 exit 0，reimport 5 步，新增 `.import` 1 个：`Scenes/scene_street_01.png.import`；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）。
- 历史（2026-12-29，IT-003 S4 返工已落盘）：`client/Art/Sprites/` 合计 **466 张**（460 张已落盘 + 6 张新增：`merchant_idle_02/03/04.png` 3 张 + `prop_street_car_01/02.png`、`prop_street_building_01.png` 3 张，S4 返工已落盘）；street 5 张 tile 与 `ui_shop_row.png` 同名重出已落盘；实测 `png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`merchant_frames= 4`、`props_ok= 3`（Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）。
- 历史（2026-12-29，IT-002 S4 已落盘）：`client/Art/Sprites/` 共 **460 张** png + 460 个 `.png.import`，实测 `png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查），证据 `.cache/evidence/IT-002/acceptance-assets.txt`。
- 历史（2026-12-29，IT-001 交付后）：45 张 png + 45 个 `.png.import`（21 张按新画布同名同路径重出 + 24 张新增：Boss 2 + 场景图块 10 + 界面 12）。
- IT-002 新增与重出（已于 2026-12-29 S4 落盘）：新增 415 张——8 向动画帧 408 张（主角 48 + 常规敌人 216 + Boss 144）+ 章节主题门 4 张 + 手部武器小图 3 张，合计 **460 张**（`client/Art/Sprites/**/*.png`）；4 张装饰图块按俯视口径同名重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，不增文件数）；旧固定名 7 张（`player_idle_01.png`、`merchant_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）保留为兼容别名（默认朝 S，不删不改名，不作为渲染主路径）；其中 `merchant_idle_01.png` 自 IT-003 S6 返工起同时为商人 idle 动画第 1 帧（§5.1）。
- IT-003 S6 返工（2026-12-29，S4 返工已落盘）：新增 6 张（商人 idle 3 新帧 `merchant_idle_02/03/04.png` + 街道道具 `prop_street_car_01/02.png`、`prop_street_building_01.png`）；street 5 张 tile 同名重出程序化街景（`art/scripts/draw_tiles_street.py`，不增文件数，subway 5 张不变）；`ui_shop_row.png` 同名重出为新样式（`art/scripts/draw_ui_shop_row.py`，不增文件数）；商人改为 4 帧 idle 动画（§5.1）；地面 buff 点图标显示 64×64（2× 最近邻，§4）；商品行绘制区域改 300 × 16（§9.3.4）；素材总数 460 → **466**。
- IT-003 第 9 轮场景重做（2026-12-30，3.3.0 / 0.8.0，场景搭建已落盘）：新增 1 张 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255 不透明，street 场景整图，`art/scripts/draw_scene_street.py`，§8.5）；门 4 张 `door_<theme>_<state>.png` 同名重出为 32 × 64 俯视 T1 双开滑门（`art/scripts/draw_doors.py`，不增文件数；§8.3）；street 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；素材总数 466 → **467**。
- IT-003 第 2 轮场景搭建（2026-12-30，3.4.0 / 0.9.0，场景第 2 轮已落盘）：`Scenes/scene_street_01.png` 改为**基础街景**（移除 6 楼 / 6 车，门位留墙带，不增数）；新增 / 覆盖 **18 个独立道具**（楼 6 + 车 12，`art/scripts/draw_scene_props.py`；旧 `prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个；§8.4）；每房间按 `RoomId` 确定性伪随机布局（§8.5）；人物脚底阴影调整重出 408 帧（不增数）；素材总数 467 → **482**。
- 历史留档：T-GAME-ART-1 / 2 / 3（2026-12-28 ~ 29）写实风占位与替换记录见 `docs/evidence/art/` 与 git 历史；写实规格已于 2026-12-29 废弃（`art/ART.md` §8）。

## 2. 资产总表

| 类别 | 数量 | 画布（px） | 视角 | 命名格式 | 路径模板 | 当前状态 |
|---|---|---|---|---|---|---|
| 技能图标 | 10（上限 10） | 32 × 32 | 正面图标 | `skill_<effect>.png` | `client/Art/Sprites/skill_<effect>.png` | 10 张已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |
| buff 图标 | 3 | 32 × 32 | 正面图标 | `buff_<effect>.png` | `client/Art/Sprites/buff_<effect>.png` | 3 张已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |
| 商人 | 4（idle 4 帧） | 64 × 64 | 俯视（默认朝 S；不参与 8 向） | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | `client/Art/Sprites/merchant_idle_<NN>.png` | 4 张已落盘（idle 4 帧 × 300 ms，§5.1；IT-009 起路线③重调、脚底阴影外圈 `#161d2b` / 内芯 `#10151d`、`(20,48)-(43,54)`；`merchant_frames= 4`、`merchant_shadow_ok= 4`） |
| 主角动画帧（8 向） | 48 | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `client/Art/Sprites/Player/player_<state>_<dir>_<NN>.png` | 48 张已落盘（IT-009 起 Qwen 定稿参考 + `draw_actors.py` 重调；idle 16 + walk 32） |
| 武器大图 | 3 | 64 × 32 | 侧面（枪口朝右） | `weapon_<id>.png` | `client/Art/Sprites/weapon_<id>.png` | 3 张已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |
| 手部武器小图 | 3 | 16 × 16 | 侧面（枪口朝右，旋转原点 = 握把块中心：pistol/smg `(5, 10)`、shotgun `(5, 9.5)`） | `weapon_<id>_hand.png` | `client/Art/Sprites/weapon_<id>_hand.png` | 3 张已落盘（IT-009 起 Qwen-Image 2512 出图 + `build_weapon_hands_qwen.py` 后处理） |
| 常规敌人动画帧（8 向） | 216（3 种 × 72） | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Enemies/enemy_<x>_<state>_<dir>_<NN>.png` | 216 张已落盘（IT-009 起 Qwen 定稿参考 + `draw_actors.py` 重调；每种 idle 16 + walk 32 + hit 24） |
| Boss 敌人动画帧（8 向） | 144（2 只 × 72） | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `client/Art/Sprites/Boss/enemy_boss_c<n>_<state>_<dir>_<NN>.png` | 144 张已落盘（IT-009 起 Qwen 定稿参考 + `draw_actors.py` 重调；每只 idle 16 + walk 32 + hit 24） |
| 章节主题门 | 4（2 章 × 2 态） | 32 × 64（3.3.0 重做） | 俯视 90°（T1 双开滑门，贴右墙带外缘 x = 959；`x = exit.x + 28`、`y = exit.y - 32`） | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}） | `client/Art/Sprites/Doors/door_<theme>_<state>.png` | 4 张已落盘（32 × 64 俯视 T1 双开滑门；IT-009 起 Qwen-Image 2512 出图 + `build_doors_qwen.py` 后处理；`door_top_ok= 4`、`door_semantic_ok= 4`；§8.3） |
| 场景图块 | 10（每章 5） | 32 × 32 | 俯视（正上方 90°） | `tile_<theme>_<kind>_<NN>.png` | `client/Art/Sprites/Tiles/tile_<theme>_<kind>_<NN>.png` | 10 张已落盘；subway 5 张现行（IT-009 起 Qwen-Image 2512 重出 + `build_tiles_subway_qwen.py` 后处理，降噪 T3–T6-B 达标）；street 5 张（`tile_street_*`）3.3.0 废止（历史保留，不再渲染；§8.2） |
| 场景整图 | 1 | 960 × 540 | 俯视（正上方 90°） | `scene_<theme>_<NN>.png` | `client/Art/Sprites/Scenes/scene_<theme>_<NN>.png` | 1 张已落盘（`scene_street_01.png` 基础街景（不含楼 / 车，门位留墙带）；IT-009 起 Qwen 出纹理 + `build_scene_street_qwen.py` 按原坐标拼装；`scene_ok= 1`、`scene_alpha_ok= 1`；§8.5） |
| 街道道具（楼 / 车） | 18（楼 6 + 车 12） | 楼 72×72 / 72×104 / 104×72 / 72×72 / 72×72 / 104×104；车 72×40（本体 + 右 / 下 8 px 透明留白；4.3.0 IT-013 起去阴影） | 俯视 90°（正上方 90°） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | `client/Art/Sprites/Props/prop_street_*.png` | 18 张已落盘（IT-009 起 Qwen 出本体 + `build_props_street_qwen.py` 后处理；`props_ok= 18`、`prop_anchor_ok= 18`；旧 3 张同名覆盖为新版 + 新增 15 张；§8.4）；4.3.0（IT-013 已落盘（2027-01-02））起去阴影：原阴影区改透明留白，`shadow_dir_ok` 改「无阴影 / 透明区」口径；实测 18 张留白区 opaque=0、`#10151d`=0、`shadow_dir_ok= 18`、`prop_anchor_ok= 18`、`all_ok= 1` |
| 界面素材 | 12（4 页） | 见 §9（16 × 16 至 160 × 128，边长为 8 的整数倍） | 正面（无透视） | `ui_<page>_<element>.png` | `client/Art/Sprites/UI/ui_<page>_<element>.png` | 12 张已落盘（方案 1「冷青 · 克制工艺风」；IT-009 起 Qwen-Image 2512 出图 + `build_ui_qwen.py` 后处理，画布 / 文件名 / 路径不变；实测 `ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`corner_ok= 12`）；接入规格见 §9.3（IT-004 写死） |
| 合计 | 476 | — | — | — | — | 476 张（IT-008 较上一版减少 6 张：删除 6 张旧固定名兼容别名 `player_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png` 及其 `.import`；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧，计入商人 4 帧）；含 street 旧 5 张 tile 废止历史文件仍计入总数；IT-009：455 张改 Qwen-Image 2512 出图 + 后处理（16 张 IT-008 既有不动），总数不变 |

- 旧固定名兼容别名：6 张已于 IT-008（2026-12-31）删除（原「主角 / 常规敌人 / Boss 旧固定名兼容别名」3 行已从总表移除）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧，非兼容别名（§5.1）。
- 素材来源（476 张，IT-009 口径）：Qwen-Image 2512 出图 + 后处理 **455 张**（角色 / 敌人 / Boss 8 向帧 408 + 商人 4 + 门 4 + 手部武器 3 + 界面 12 + 街道整图 1 + 街道道具 18 + 地铁图块 5）；IT-008 既有 Qwen 出图 16 张（技能图标 10 + buff 图标 3 + 武器大图 3）；street 5 张废止 tile 历史保留；图块 / 图标旧 SDXL 管线已停用（`pixel-art-xl` 授权无法确认，§13 Q-1）；出图规范见 `art/ART.md` 4.1.0 §6。
- 8 向动画帧合计 408 张 = 主角 48 + 常规敌人 216 + Boss 144（`art/ART.md` §2.4）；新增类别每条的资产名 / 路径 / 画布 / 视角 / 命名 / 帧数 / 锚点见 §5–§8。

## 3. 技能图标（`skill_<effect>`，10 张）

| # | 技能 id | effect | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `skill.power_shot` | `damagePercent` | `skill_damage_percent` | `client/Art/Sprites/skill_damage_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 2 | `skill.rapid_fire` | `fireRatePercent` | `skill_fire_rate_percent` | `client/Art/Sprites/skill_fire_rate_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 3 | `skill.pierce` | `pierce` | `skill_pierce` | `client/Art/Sprites/skill_pierce.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 4 | `skill.multishot` | `projectileCount` | `skill_projectile_count` | `client/Art/Sprites/skill_projectile_count.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 5 | `skill.vitality` | `maxHp` | `skill_max_hp` | `client/Art/Sprites/skill_max_hp.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 6 | `skill.armor_up` | `armor` | `skill_armor` | `client/Art/Sprites/skill_armor.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 7 | `skill.vampirism` | `lifeOnKill` | `skill_life_on_kill` | `client/Art/Sprites/skill_life_on_kill.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 8 | `skill.fleet_foot` | `moveSpeedPercent` | `skill_move_speed_percent` | `client/Art/Sprites/skill_move_speed_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 9 | `skill.scholar` | `xpGainPercent` | `skill_xp_gain_percent` | `client/Art/Sprites/skill_xp_gain_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 10 | `skill.scavenger` | `goldGainPercent` | `skill_gold_gain_percent` | `client/Art/Sprites/skill_gold_gain_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |

## 4. buff 图标（`buff_<effect>`，3 张）

| # | buff id | effect | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `buff.hp` | `maxHp` | `buff_max_hp` | `client/Art/Sprites/buff_max_hp.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 2 | `buff.armor` | `armor` | `buff_armor` | `client/Art/Sprites/buff_armor.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |
| 3 | `buff.move_speed` | `moveSpeedPercent` | `buff_move_speed_percent` | `client/Art/Sprites/buff_move_speed_percent.png` | 32 × 32 | 正面图标 | 已落盘（像素霓虹） |

- 地面 buff 点图标显示（3.2.0，写死）：地面 buff 点图标显示尺寸 64 × 64（32 × 32 素材 2× 最近邻放大，整数倍）；图标素材画布仍为 32 × 32（`art/ART.md` 3.4.0 §3）。

## 5. 角色（商人 idle 4 帧 + 主角 8 向动画帧 48 张）

### 5.1 商人 idle 动画（4 帧，`merchant_idle_<NN>`）

| 资产名 | 路径 | 画布（px） | 视角 | 命名 | 帧数 / 帧节奏 | 锚点 | 来源配置 | 说明 |
|---|---|---|---|---|---|---|---|---|
| `merchant_idle_01` ～ `merchant_idle_04` | `client/Art/Sprites/merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | 64 × 64 | 俯视 90°（默认朝 S；不参与 8 向） | `merchant_idle_<NN>.png` | 4 帧 × 300 ms = 1.2 s 循环（01 → 02 → 03 → 04 → 01） | 脚底中心 `(32, 52)` | `shared/data/roguelike.json` → `merchant` | 唯一商人，`shop` 房间出现；`merchant_idle_01.png` 为商人 idle 动画第 1 帧（同文件）；4 帧均已落盘（S4 返工，2026-12-29；实测 `merchant_frames= 4`） |

- 动画口径（写死，`art/ART.md` 3.4.0 §2.4.1）：4 帧 idle 循环（`merchant_idle_01.png`～`merchant_idle_04.png`，64 × 64，透明 RGBA、二值 alpha、四周 ≥ 1 px 安全边、8–24 色）；俯视默认朝 S；脚底中心枢轴 `(32, 52)`，4 帧共用同一枢轴与调色板、帧间不漂移；动作幅度仅 1–2 px 起伏 / 轻微摆动，不整体位移；表现层按 `ElapsedMs` 循环播放，缺帧走纯色圆形占位（IT-008 起移除回退分支）；程序化 PIL 脚本 `art/scripts/draw_merchant.py`；4.0.0（IT-009）起路线③（AI 定稿参考 + `draw_merchant.py` 重调，脚底阴影 `(20,48)-(43,54)`、外圈 `#161d2b` / 内芯 `#10151d`；`merchant_shadow_ok= 4`）。
- 商人仍不参与 8 向动画（无方向后缀）；`merchant_idle_01.png` 为商人 idle 动画第 1 帧（非兼容别名，§10）。

### 5.2 主角（8 向动画帧 48 张）

**8 向动画帧（`client/Art/Sprites/Player/`，共 48 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 单对象合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `player_idle_<dir>_<NN>` | `client/Art/Sprites/Player/player_idle_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(32, 52)` |
| `walk` | `player_walk_<dir>_<NN>` | `client/Art/Sprites/Player/player_walk_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `player_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(32, 52)` |
| 小计 | — | — | — | — | — | 6 帧/向 | — | **48** | — |

- `<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}；`<NN>` 两位帧号从 01 起；示例：`player_idle_s_01.png`、`player_walk_ne_03.png`；状态 `idle` / `walk`（主角不做 `hit` 帧）。
- 帧节奏（表现层用，`art/ART.md` §2.4）：`idle` 2 帧 × 400 ms = 800 ms 循环（01 基础姿态 → 02 呼吸）；`walk` 4 帧 × 100 ms = 400 ms 循环（01 迈左脚 → 02 过中 → 03 迈右脚 → 04 过中）。
- 色数 8–24（不含透明）；构图（脚底阴影椭圆 28 × 8、2 头身、轮廓发光 ≤ 2 px）见 `art/ART.md` §2.3；状态：**已落盘**（IT-009 起 Qwen 定稿参考 + `draw_actors.py` 重调，8 向几何 / 阴影 / 枢轴 / `_hand_offset` 不变）。

**旧固定名兼容别名（已删除，IT-008，2026-12-31）**

- 历史记录：原 1 张 `player_idle_01.png`（= `player_idle_s_01.png` 语义）已删除（含 `.png.import`），`client/main.gd` 回退逻辑同步移除；详见 §13 Q-5。

## 6. 武器（大图 3 张 + 手部武器小图 3 张）

### 6.1 武器大图（`weapon_<id>`，3 张，保留）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | 状态 |
|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol` | `client/Art/Sprites/weapon_pistol.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg` | `client/Art/Sprites/weapon_smg.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun` | `client/Art/Sprites/weapon_shotgun.png` | 64 × 32 | 侧面（枪口朝右） | 已落盘（Qwen-Image 2512 出图 + 后处理，IT-008） |

- 原 64 × 32 `weapon_<id>.png` 保留不动，用于商店 / 界面 / 大图展示；手部小图不替代大图。

### 6.2 手部武器小图（`weapon_<id>_hand`，3 张，IT-002 新增）

| # | 武器 id | 名称 | 资产名 | 路径 | 画布（px） | 视角 | 命名 | 锚点 | 色数 | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `weapon.pistol` | 手枪 | `weapon_pistol_hand` | `client/Art/Sprites/weapon_pistol_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 10)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（Qwen-Image 2512 出图 + `build_weapon_hands_qwen.py` 后处理，IT-009） |
| 2 | `weapon.smg` | 冲锋枪 | `weapon_smg_hand` | `client/Art/Sprites/weapon_smg_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 10)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（Qwen-Image 2512 出图 + `build_weapon_hands_qwen.py` 后处理，IT-009） |
| 3 | `weapon.shotgun` | 霰弹枪 | `weapon_shotgun_hand` | `client/Art/Sprites/weapon_shotgun_hand.png` | 16 × 16 | 侧面（枪口朝右，0° = 朝 +X） | `weapon_<id>_hand.png` | 握把块中心 `(5, 9.5)`；枪口 `(14, 8)` | 8–16 色 | 已落盘（Qwen-Image 2512 出图 + `build_weapon_hands_qwen.py` 后处理，IT-009） |

- 运行时口径（`art/ART.md` 3.4.0 §2.5）：旋转原点 = 握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`；原 `(4, 8)` 为握把块左上像素，3.1.0 起作废），对齐主角手部挂点 `player_pos + _hand_offset(dir)`（8 向表用 `art/ART.md` §2.5 表 B；持枪手 = 朝向侧手：N = 右、S = 左；idle 帧偏差 0 ± 0.5 px、walk 帧残差 ≤ 2 px）；武器绕握把块中心按自动瞄准方向角旋转（0° = 朝右）；最近邻采样，允许像素阶梯角，禁止线性过滤 / 抗锯齿 / 平滑插值；旋转后绘制范围可超出 16 × 16 画布但不得裁切枪身；手部渲染主路径为 `weapon_<id>_hand.png`（缺失时回退 `weapon_<id>.png`）。
- 二值 alpha、四周 1 px 安全边；按 `art/ART.md` §4.1 色板取色，主色青系（玩家 / 友方）+ 1 辅色。
- IT-010 画面微调阈值（2.1.0；IT-011 已落盘 2027-01-01）：`weapon_smg_hand.png` 亮度均值 ∈ [10, 16]、opaque 像素数 ∈ [90, 130]（另两把 109）；握把块、枪口 `(14, 8)`、青系主色不变；同表见 §12.2、`art/ART.md` 4.1.0 §4.4（第 4c 组，IT-011 已落盘 2027-01-01：亮度 13.77 / opaque 109 / 色数 8；另两把字节未变）。

## 7. 敌人与 Boss 敌人（8 向动画帧 360 张；旧固定名兼容别名 5 张已于 IT-008 删除）

### 7.1 常规敌人（8 向动画帧 216 张）

**8 向动画帧（`client/Art/Sprites/Enemies/`，3 种 × 72 = 216 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 每种合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `enemy_<x>_idle_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_idle_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(32, 52)` |
| `walk` | `enemy_<x>_walk_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_walk_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(32, 52)` |
| `hit` | `enemy_<x>_hit_<dir>_<NN>` | `client/Art/Sprites/Enemies/enemy_<x>_hit_<dir>_<NN>.png` | 64 × 64 | 俯视 90°（8 向逐向独立帧） | `enemy_<x>_hit_<dir>_<NN>.png` | 3 | 01–03 | 24 | 脚底中心 `(32, 52)` |
| 小计 | — | — | — | — | — | 9 帧/向 | — | **72 / 种 × 3 = 216** | — |

- 出图（4.0.0，IT-009）：路线③——定稿（`docs/evidence/art/IT-009-dinggao/enemy_<x>_front.png` / `enemy_<x>_back.png`）仅作造型 / 配色 / 轮廓参考，216 帧由 `art/scripts/draw_actors.py` 重调生成（`_mods` / `compose` / 枢轴 / 阴影不变）。

**旧固定名兼容别名（已删除，IT-008，2026-12-31）**

- 历史记录：原 3 张 `enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`（= `enemy_<x>_hit_s_01.png` 语义）已删除（含 `.png.import`）；详见 §13 Q-5。

### 7.2 Boss 敌人（8 向动画帧 144 张）

**8 向动画帧（`client/Art/Sprites/Boss/`，2 只 × 72 = 144 张）**

| 状态 | 资产名模板 | 路径模板 | 画布（px） | 视角 | 命名 | 帧数（每方向） | 帧号 | 每只合计 | 锚点 |
|---|---|---|---|---|---|---|---|---|---|
| `idle` | `enemy_boss_c<n>_idle_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_idle_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_idle_<dir>_<NN>.png` | 2 | 01–02 | 16 | 脚底中心 `(64, 104)` |
| `walk` | `enemy_boss_c<n>_walk_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_walk_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_walk_<dir>_<NN>.png` | 4 | 01–04 | 32 | 脚底中心 `(64, 104)` |
| `hit` | `enemy_boss_c<n>_hit_<dir>_<NN>` | `client/Art/Sprites/Boss/enemy_boss_c<n>_hit_<dir>_<NN>.png` | 128 × 128 | 俯视 90°（8 向逐向独立帧） | `enemy_boss_c<n>_hit_<dir>_<NN>.png` | 3 | 01–03 | 24 | 脚底中心 `(64, 104)` |
| 小计 | — | — | — | — | — | 9 帧/向 | — | **72 / 只 × 2 = 144** | — |

- 出图（4.0.0，IT-009）：路线③——定稿（`docs/evidence/art/IT-009-dinggao/enemy_boss_c<n>_front.png` / `_back.png`）仅作造型 / 配色 / 轮廓参考，144 帧由 `art/scripts/draw_actors.py` 重调生成（`_mods` / `compose` / 枢轴 / 阴影不变）。

**旧固定名兼容别名（已删除，IT-008，2026-12-31）**

- 历史记录：原 2 张 `enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`（= `enemy_boss_c<n>_hit_s_01.png` 语义）已删除（含 `.png.import`）；详见 §13 Q-5。

- 敌人 id 取自 `shared/data/combat.json` 的 `enemies[].id`；`<x>` ∈ {`a`, `b`, `c`}，`<n>` ∈ {`1`, `2`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}，`<NN>` 从 01 起；示例：`enemy_a_idle_s_01.png`、`enemy_b_walk_sw_04.png`、`enemy_a_hit_n_02.png`、`enemy_boss_c1_idle_e_01.png`、`enemy_boss_c2_hit_se_03.png`。
- 帧节奏（表现层用，`art/ART.md` §2.4）：`idle` 2 帧 × 400 ms = 800 ms 循环；`walk` 4 帧 × 100 ms = 400 ms 循环；`hit` 3 帧 × 40 ms = 120 ms 单次（01 后仰最大 → 02 回弹 → 03 回正；再次受击从 01 重播）。Boss 与常规敌人同规则。
- 每章 1 个 Boss、共 2 个：`chapter.1` → `enemy.boss_c1`、`chapter.2` → `enemy.boss_c2`；Boss 数值、阶段与攻击规则见 `docs/design/roguelike-core.md`，本契约只定素材名、路径、画布、帧数、视角与锚点。
- Boss 画布 128 × 128 为常规敌人 64 × 64 的 2 × 2 倍面积（像素密度不变）；Boss 阶段切换由表现层着色 / 闪白表达，不新增阶段专用帧（IT-002 起 Boss 受击帧按 8 向 `hit` 3 帧出图）。
- 受击帧序列 + 白闪叠层 + 击退的叠加口径见 `docs/design/enemy-hurt.md`（0.5.1）；本契约只定义素材名、路径、画布、帧数、视角与锚点。

## 8. 场景图块与章节主题门

### 8.1 章节主题

| theme | 章节 | 主题 | 主色配比（见 `art/ART.md` §4.1） |
|---|---|---|---|
| `street` | `chapter.1` 街区 | A 简洁夜城（neon street block） | A 简洁夜城：底 `#1c2433` / 墙 `#2a3447` / 强调青 `#4fd6de` / 暖窗 `#e3c98f`（`art/ART.md` 3.4.0 §4.3） |
| `subway` | `chapter.2` 地铁站 | 霓虹地铁站（neon subway station） | 霓虹青 + 电光紫 |

### 8.2 图块清单（每章 5 张，共 10 张；subway 5 张现行，street 5 张 3.3.0 废止）

| # | theme | kind | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|
| 1 | `street` | floor | `tile_street_floor_01` | `client/Art/Sprites/Tiles/tile_street_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：地面基础块（赛博街道柏油路 + 车道线 / 霓虹反光；3.2.0 同名重出已落盘） |
| 2 | `street` | floor | `tile_street_floor_02` | `client/Art/Sprites/Tiles/tile_street_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：地面变体（柏油路变体 + 车道线 / 霓虹反光；3.2.0 同名重出已落盘） |
| 3 | `street` | wall | `tile_street_wall_01` | `client/Art/Sprites/Tiles/tile_street_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：墙体（街边楼体立面 窗格 / 霓虹招牌；3.2.0 同名重出已落盘） |
| 4 | `street` | decor | `tile_street_decor_01` | `client/Art/Sprites/Tiles/tile_street_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：装饰（街边小物；透明留空；3.2.0 同名重出已落盘） |
| 5 | `street` | decor | `tile_street_decor_02` | `client/Art/Sprites/Tiles/tile_street_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | **废止（3.3.0，历史保留，不再渲染）**：装饰（街边小物；透明留空；3.2.0 同名重出已落盘） |
| 6 | `subway` | floor | `tile_subway_floor_01` | `client/Art/Sprites/Tiles/tile_subway_floor_01.png` | 32 × 32 | 俯视（正上方 90°） | 地面基础块，可无缝平铺（站台地砖） |
| 7 | `subway` | floor | `tile_subway_floor_02` | `client/Art/Sprites/Tiles/tile_subway_floor_02.png` | 32 × 32 | 俯视（正上方 90°） | 地面变体，可无缝平铺（警戒线 / 污渍） |
| 8 | `subway` | wall | `tile_subway_wall_01` | `client/Art/Sprites/Tiles/tile_subway_wall_01.png` | 32 × 32 | 俯视（正上方 90°） | 墙体，可无缝平铺（瓷砖墙 + 灯带） |
| 9 | `subway` | decor | `tile_subway_decor_01` | `client/Art/Sprites/Tiles/tile_subway_decor_01.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（闸机 / 指示牌）；已按俯视口径同名重出落盘（像素霓虹） |
| 10 | `subway` | decor | `tile_subway_decor_02` | `client/Art/Sprites/Tiles/tile_subway_decor_02.png` | 32 × 32 | 俯视（正上方 90°） | 装饰（站台长椅 / 立柱）；已按俯视口径同名重出落盘（像素霓虹） |

- `<kind>`：`floor` 地面 / `wall` 墙体 / `decor` 装饰；`<NN>` 两位序号，从 01 起；`<theme>` ∈ {`street`, `subway`}。
- 章节映射：`chapter.1` → `street`、`chapter.2` → `subway`；场景图块落盘在 `client/Art/Sprites/Tiles/`。
- 落盘状态：10 张图块已按像素霓虹画布落盘（2026-12-29，含 `.png.import`）；4 张装饰图块（`tile_street_decor_01/02`、`tile_subway_decor_01/02`）已于 2026-12-29 S4 按俯视（正上方 90°）口径同名同路径重出落盘（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32、可含透明留空、不要求无缝、8–24 色，`art/ART.md` §4.3），`canvas_bad= 0`、`color_bad= 0`；Q-3 视角偏差随之关闭（§13）。
- 出图（4.0.0，IT-009）：subway 5 张图块由 Qwen-Image 2512 重出 + `art/scripts/build_tiles_subway_qwen.py` 后处理（`floor_01/02`、`wall_01` 按新口径重出，`decor_01/02` 改 Qwen 管线）；降噪验收 T3 孤立霓虹簇（≤ 2 px）≤ 2 个/张、T4 霓虹簇 ≤ 6 个/张、T5 邻接亮度差 p90 ≤ 20、T6-B 深底宽口径（暗部四色 `#0b0b1a` `#1b1440` `#2a1d5a` `#3a1f6e` ≥ 70% 且中亮紫 `#5c2a8f` ≤ 30%）；T1 / T2 仅目标不设硬门禁；`floor_02` 复看后保留；实测 `noise_ok= 1`、`dark_base_ok= 1`、`floor_ok= wall_ok= decor_ok= neon_ok= brightness_ok= 1`（证据 `docs/evidence/art/IT-009-b1.md`）。
- 废止说明（3.3.0，2026-12-30）：street 5 张 `tile_street_*` 标记**废止（历史保留、不再参与渲染，文件仍计入素材总数）**；street 主题不再走 32 × 32 图块铺法（3.4.0 起改用基础街景 `scene_street_01.png` + 独立楼 / 车道具，见 §8.4 / §8.5）；subway 5 张不变、仍用原图块系统（`art/ART.md` 3.4.0 §4.3）。
- 房间铺法口径（写死，仅 subway 主题；详见 `art/ART.md` 3.4.0 §4.3）：房间视口 960 × 540；图块 32 × 32，左上角对齐铺 **30 列 × 17 行**（960 × 544），第 17 行（最底行）底部裁 4 px（可见 28 px）；顶墙第 0 行、底墙第 16 行、左墙第 0 列 / 右墙第 29 列（第 1–15 行）用 `tile_<theme>_wall_01`；内区第 1–28 列 × 第 1–15 行（28 × 15 = 896 × 480 px）用 `tile_<theme>_floor_01` 铺满、`tile_<theme>_floor_02` 按 `RoomId` 种子稀疏替换（每 8–10 格 1 格，≤ 内区 15%）；装饰 4–8 处 / 间，按 `RoomId` 确定性选点（纯表现，不参与玩法随机，不压门 / 商人 / buff 点 / 出口）。street 主题不走图块铺法（用 §8.5 场景整图）。
- 墙带参与碰撞（IT-006，1.0.1 改写；原「墙体为纯表现、不新增碰撞、逻辑可行走区域仍为 960 × 540」口径作废）：street 与 subway 全部房间四边 32 px 边带（顶 `y 0..31`、底 `y 512..539`、左 `x 0..31`、右 `x 928..959`）为碰撞障碍，玩家与敌人不可穿越，门位不开洞；逻辑可行走内区 = `[32, 928] × [32, 512]`（按实体碰撞半径内缩，规则见 `docs/design/roguelike-core.md` 4.11）；实体与弹幕绘制在墙体之上（贴边时允许与墙体叠压）；绘制层级 z-order 由底到顶（写死，`art/ART.md` 3.6.1 §4.3）——street：场景整图 `scene_street_01.png` → 章节主题门（`x = exit.x + 28`、`y = exit.y - 32`）→ 脚底阴影 → 商人 / 角色 / 敌人 / Boss 与 buff 点 → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面；subway：地面 → 装饰 → 墙体 → 章节主题门 → 脚底阴影 → 角色 / 敌人 / Boss → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面。
- 主题组合禁止跨主题混用：`street` 用 `Scenes/scene_street_01.png`（场景整图；旧 tile 与 prop 废止）+ `door_street_closed/open.png`；`subway` 用 `tile_subway_floor_01/02` + `tile_subway_wall_01` + `tile_subway_decor_01/02` + `door_subway_closed/open.png`（subway 不摆 prop）；`battle` / `elite` / `shop` 同主题同一套场景素材与门（`shop` 门默认开启，画 `open`）。
- 图块渲染接入属 IT-002 表现层实现（`art/ART.md` §4.3），本契约只定素材。

### 8.3 章节主题门（`door_<theme>_<state>`，2 章 × 2 态 = 4 张，IT-002 新增；3.3.0 重做为 32 × 64 俯视 T1 双开滑门）

| # | theme | 章节 | state | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|---|---|
| 1 | `street` | `chapter.1` 街区 | `closed` | `door_street_closed` | `client/Art/Sprites/Doors/door_street_closed.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 关态：两扇 8 px 厚金属门板闭合 + 中缝 + 拉手凹槽 + 导轨 / 门垛；主题强调色 `#4fd6de`；门内侧霓虹红 `#ff3b5c` 状态灯条；门洞封闭 |
| 2 | `street` | `chapter.1` 街区 | `open` | `door_street_open` | `client/Art/Sprites/Doors/door_street_open.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 开态：同门框 / 导轨结构；门板向两侧收进露出门洞 + 霓虹绿 `#39ff88` 状态灯条；门洞开启 |
| 3 | `subway` | `chapter.2` 地铁站 | `closed` | `door_subway_closed` | `client/Art/Sprites/Doors/door_subway_closed.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 关态：同门型；主题强调色霓虹青 `#00f0ff` + 电光紫 `#9d4edd`；门内侧霓虹红 `#ff3b5c` 状态灯条；门洞封闭 |
| 4 | `subway` | `chapter.2` 地铁站 | `open` | `door_subway_open` | `client/Art/Sprites/Doors/door_subway_open.png` | 32 × 64 | 俯视 90°（T1 双开滑门，贴右墙带外缘） | 开态：同门框 / 导轨结构；门板向两侧收进露出门洞 + 霓虹绿 `#39ff88` 状态灯条；门洞开启 |

- 命名：`door_<theme>_<state>.png`，`<theme>` ∈ {`street`, `subway`}，`<state>` ∈ {`closed`, `open`}；落盘 `client/Art/Sprites/Doors/`（不得放 `Tiles/`：门不是无缝图块，且 `Tiles/` 参与无缝检查与 32 × 32 计数）；透明 RGBA、二值 alpha、色数 8–16（不含透明）；状态：4 张已落盘（32 × 64 俯视 T1 双开滑门，场景搭建，2026-12-30；实测 `door_top_ok= 4`；4.0.0（IT-009）起 Qwen-Image 2512 出图 + `art/scripts/build_doors_qwen.py` 后处理，`door_semantic_ok= 4`，旧 `art/scripts/draw_doors.py` 标注历史）；开关两态同框率实测门槛 street 0.873 / subway 0.887（`SAME_MIN`，S5 F-07 与 docstring 一致）。
- 锚点（`art/ART.md` 3.4.0 §2.6）：门贴图 32 × 64 左上角 `(0, 0)` 对齐 `(exit.x + 28, exit.y - 32)`——当前 9 间房 `exit = {900, 270}` → 绘制框 x 928..959、y 238..301（占满右墙带 928–959 整段墙厚，贴 x = 959 外缘，透明边 ≤ 1 px）；纯视觉偏移，不改逻辑；旧 64 × 64 正面门与画布中心对齐 `exit + (4, 0)` 口径作废。
- 表现映射（写死）：`DoorOpen = false` 绘制 `door_<theme>_closed.png`，`DoorOpen = true` 绘制 `door_<theme>_open.png`；主题按当前章节取 `street` / `subway`；`shop` 房默认开启直接画 `open`；进入判定仍按 RG-4（玩家中心与 `rooms[].exit` 距离 ≤ `run.doorRadius` 32 px），门素材不改变逻辑规则与数值（`docs/design/roguelike-core.md` §4.1）；若后续 `exit` 改到其他墙边，表现层按出口所在墙做 90° 整数倍最近邻旋转（本轮只要求右墙）；画面取消 EXIT / next 等出口文字（`art/ART.md` §7 #16）。

### 8.4 街道道具（独立楼 / 车 18 张，IT-003 第 2 轮场景搭建，2026-12-30）

**楼（6 张，`prop_street_building_01..06.png`）**

| # | 资产名 | 路径 | 画布（px） | 本体（px） | 右 / 下 8 px 留白（4.3.0 起去阴影） | 说明 |
|---|---|---|---|---|---|---|
| 1 | `prop_street_building_01` | `client/Art/Sprites/Props/prop_street_building_01.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8（透明留白） | 楼 01（本体位于画布左上 (0, 0)） |
| 2 | `prop_street_building_02` | `client/Art/Sprites/Props/prop_street_building_02.png` | 72 × 104 | 64 × 96 | 右 8 / 下 8（透明留白） | 楼 02 |
| 3 | `prop_street_building_03` | `client/Art/Sprites/Props/prop_street_building_03.png` | 104 × 72 | 96 × 64 | 右 8 / 下 8（透明留白） | 楼 03 |
| 4 | `prop_street_building_04` | `client/Art/Sprites/Props/prop_street_building_04.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8（透明留白） | 楼 04 |
| 5 | `prop_street_building_05` | `client/Art/Sprites/Props/prop_street_building_05.png` | 72 × 72 | 64 × 64 | 右 8 / 下 8（透明留白） | 楼 05 |
| 6 | `prop_street_building_06` | `client/Art/Sprites/Props/prop_street_building_06.png` | 104 × 104 | 96 × 96 | 右 8 / 下 8（透明留白） | 楼 06 |

**车（12 张，`prop_street_car_01..06.png` 右向 + `prop_street_car_01_left..06_left.png` 左向）**

| # | 车型 | 右向资产名 | 左向资产名 | 路径 | 画布（px） | 本体（px） | 右 / 下 8 px 留白（4.3.0 起去阴影） |
|---|---|---|---|---|---|---|---|
| 1 | 紧凑轿车 | `prop_street_car_01` | `prop_street_car_01_left` | `client/Art/Sprites/Props/prop_street_car_01.png` / `prop_street_car_01_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |
| 2 | 跑车 | `prop_street_car_02` | `prop_street_car_02_left` | `client/Art/Sprites/Props/prop_street_car_02.png` / `prop_street_car_02_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |
| 3 | 厢式面包车 | `prop_street_car_03` | `prop_street_car_03_left` | `client/Art/Sprites/Props/prop_street_car_03.png` / `prop_street_car_03_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |
| 4 | 皮卡 | `prop_street_car_04` | `prop_street_car_04_left` | `client/Art/Sprites/Props/prop_street_car_04.png` / `prop_street_car_04_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |
| 5 | 出租车 | `prop_street_car_05` | `prop_street_car_05_left` | `client/Art/Sprites/Props/prop_street_car_05.png` / `prop_street_car_05_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |
| 6 | 赛博悬浮车 | `prop_street_car_06` | `prop_street_car_06_left` | `client/Art/Sprites/Props/prop_street_car_06.png` / `prop_street_car_06_left.png` | 72 × 40 | 64 × 32 | 右 8 / 下 8（透明留白） |

- 命名：`prop_street_building_<NN>.png`（`<NN>` ∈ 01–06）、`prop_street_car_<NN>.png`（01–06，右向）、`prop_street_car_<NN>_left.png`（01–06，左向）；落盘 `client/Art/Sprites/Props/`（不得放 `Tiles/`）；Qwen-Image 2512 出本体 + `art/scripts/build_props_street_qwen.py` 后处理（4.0.0，IT-009；旧 `art/scripts/draw_scene_props.py` / `draw_props_street.py` 标注历史保留）；旧 `prop_street_car_01/02`、`prop_street_building_01` 3 个文件同名覆盖为新版，另新增 15 个（总 18）；第 9 轮旧 3 张口径废止，以本节 0.9.0 为准。
- 画布与构图（写死，`art/ART.md` 3.4.0 §4.3）：俯视 90°、透明 RGBA、二值 alpha、非空、8–24 色；画布 = 本体 + 右 / 下各 8 px 透明留白（4.3.0 IT-013 起去阴影），本体位于画布左上 (0, 0)；锚点 = 左上角 (0, 0)；楼含屋顶设备 / 霓虹签等第 9 轮特征；楼 / 车本体配色与第 9 轮概念稿一致（A 简洁夜城：底 `#1c2433` / 墙 `#2a3447` / 强调青 `#4fd6de` / 暖窗 `#e3c98f` / 车灯青 `#4fd6de` / 尾灯 `#c96a6a`）；左向 = 车身水平镜像、同样无阴影；4.3.0（IT-013）起去阴影：原右下硬阴影（楼 +8/+8、车 +4/+4、悬浮车 +5/+6，颜色 `#10151d`）取消，右 / 下 8 px 改透明留白（不保留极淡贴地投影；理由与断言见 `art/ART.md` 4.3.0 §4.3）。
- 布局与同源口径（IT-006，1.0.1 改写；写死，与 `art/ART.md` 3.6.1 §4.3、`docs/design/roguelike-core.md` 4.11 一致）：楼 / 车布局由核心逻辑按 `RoomId` 确定性生成，画面与碰撞同源（同一份障碍数据；表现层只读绘制、不得重算布局）；每间 street 房楼 6 座（6 型各 1 座）+ 车 6 辆（6 车型各 1 辆，朝向随机左 / 右，左向用 `_left` 贴图）；`subway` 房不生成楼 / 车（仅墙带）；碰撞取本体尺寸（不含右 / 下 8 px 留白；4.3.0 IT-013 起无阴影，见 §8.4 本体列与 `docs/design/roguelike-core.md` 4.11.1）；边界 / 间距 / 避让规则见 §8.5；缺贴图安全跳过（不影响 headless / autoplay）。
- 状态：**已落盘**（场景第 2 轮，2026-12-30；旧 3 张同名覆盖为新版，新增 15 张；实测 `props_ok= 18`）；验收见 §12 AC-A17（`props_ok= 18`）。
- IT-010 画面微调阈值（2.1.0，设计口径，待落盘；第 2c 组）：18 张道具本体亮度均值 ∈ [6.0, 16.0]；与街景整图配色重合色数 ≥ 5；阴影色 `#10151d`、阴影方向、本体 bbox(0,0)-(w-9,h-9) 不变（现本体亮度 4.86–27.73、重合色 1–2）；同表见 §12.2、`art/ART.md` 4.1.0 §4.4。
- 去阴影口径（4.3.0，IT-013 已落盘（2027-01-02）；实测 18 张留白区 opaque=0、全图 `#10151d`=0、`shadow_dir_ok= 18`、`prop_anchor_ok= 18`、`prop_overlap_ok= 12`、`car_invariants_ok= 12`、`png_files= 476`、`all_ok= 1` exit 0；证据 `.cache/evidence/IT-013/s4-b.md` / `s4-c.md`）：楼 6 + 车 12（含左向 6）画布尺寸 / 本体锚点不变，原右 / 下 8 px 阴影区改透明留白（不保留极淡贴地投影）；碰撞 / 布局 / 渲染零改动；`shadow_dir_ok` 改「无阴影 / 透明区」口径（留白区 opaque = 0 且全图 `#10151d` 像素 = 0）、`prop_anchor_ok` 不变，左向车镜像后同样无阴影；完整口径见 `art/ART.md` 4.3.0 §4.3（同一规则只定义一次）。
- IT-010 第 6 组（车辆 12 张改俯视，用户追加反馈，2.1.0 内续做，设计口径，待落盘）：车 12 张须为 90° 正上方俯视（可见车顶、前后挡风玻璃、车头朝向；车头朝右、左向 = 水平镜像；禁止侧视）；轮廓断言 `sym_tb` ≥ 0.90、`row_asym` ≤ 0.05、上下半区平均行宽比偏差 ≤ 0.10；不变项 72 × 40 / 本体 64 × 32（bbox `(0,0)-(63,31)`）/ 阴影 `#10151d` 右下 / 左向镜像 IoU = 1.000 / 与街景配色重合 ≥ 5 / 亮度 ∈ [6.0, 16.0]；实现路径已定案（S2 设计闸门 2027-01-01，记录 `.cache/iterations/IT-010-s2-answers.md`）：路径 A = Qwen 重出 6 型（6 型 × 4 seed = 24 张 raw → 按对称度自动筛候选 → 同名覆盖 12 张），连续 2 轮无达标候选停下问用户；路径 B（程序化 `draw_scene_props.py` 重画）为备选、本轮不启用，本轮不新增例外条款；详见 §12.2 第 6 组与 AC-A22、`art/ART.md` 4.1.0 §4.4。

### 8.5 街景整图（`scene_street_01.png`，1 张；3.4.0 起为基础街景）

| # | theme | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|
| 1 | `street` | `scene_street_01` | `client/Art/Sprites/Scenes/scene_street_01.png` | 960 × 540 | 俯视（正上方 90°） | street 主题**基础街景**（A 简洁夜城）：四边立体底商墙带、人行道 / 路缘、S 弯车道 / 斑马线 / 停止线 / 导向箭头、2 个俯视红绿灯（北侧绿灯 / 南侧红灯；IT-006 S6 返工起同时为碰撞障碍，碰撞矩形见下）、路灯 / 交通锥 / 井盖 / 排水格栅、墙 / 路缘投影；**不含楼 / 车**（楼 / 车为 §8.4 独立道具）；门位（右墙 x 928..959、y 238..301）留普通墙带不烘焙门 |

- 命名：`scene_<theme>_<NN>.png`（当前仅 `scene_street_01.png`，subway 无整图）；落盘 `client/Art/Sprites/Scenes/`；Qwen-Image 2512 出纹理 + `art/scripts/build_scene_street_qwen.py` 按原坐标拼装固定元素（4.0.0，IT-009；旧 `art/scripts/draw_scene_street.py` 标注历史）；硬边像素、无文字 / UI / 横杠、不含楼 / 车。
- 画布与配色（写死，`art/ART.md` 3.4.0 §4.3）：960 × 540（30 × 17 格，1 格 = 32 px）、RGBA、alpha 全 255 不透明；A 简洁夜城：底 `#1c2433`、墙 `#2a3447`、强调青 `#4fd6de`、暖窗 `#e3c98f`、车灯青 `#4fd6de`、尾灯 `#c96a6a`、门状态红 `#ff3b5c` / 绿 `#39ff88`、场景投影色 `#10151d`。
- 内容清单（3.4.0 基础街景）：30 × 17 格 960 × 540 房间四边墙带（底商 / 雨棚立体墙带）；人行道 / 路缘；S 弯车道 + 斑马线 + 停止线 + 导向箭头；俯视红绿灯 2 个；路灯 / 交通锥 / 井盖 / 排水格栅；墙 / 路缘投影；移除全部 6 座楼与 6 辆车（不再烘焙进整图）；门位留普通墙带不烘焙门；旧「6 楼 / 6 车烘焙进整图」口径作废。
- 街景霓虹口径（4.3.0，IT-013 已落盘（2027-01-02）；实测霓虹占比 0.88%、簇总数 79、单簇 4–400 px、孤立 ≤ 2 px 簇 0、亮度 12.15、饱和 0.580、网格比 1.346、alpha 全 255、`scene_neon_ok= 1`、`scene_neon_cluster_ok= 1`、`all_ok= 1` exit 0；人工观感 `未覆盖（待人工看截图）`；证据 `.cache/evidence/IT-013/s4-a.md` / `s4-c.md`）：`scene_street_01.png` 霓虹改「真实街边招牌」风格（店招 / 灯箱 / 窗灯，有形状与疏密节奏、大片暗区留白）；`SCENE_NEON_MIN_PCT ≥ 2.0` 硬门槛取消，改「人工观感确认（未覆盖（待人工看截图））+ 自动不杂乱断言」（孤立 ≤ 2 px 簇 = 0、簇总数 ∈ [12, 80]、单簇 ∈ [4, 400] px、霓虹占比 ∈ [0.8%, 6.0%]）；固定几何 / 红绿灯 / 门位 / alpha 断言不变；完整口径与阈值表见 `art/ART.md` 4.3.0 §4.3 / §4.4 2a（两处一致）。
- 红绿灯碰撞（IT-006 S6 返工，1.0.2 新增，写死，与 `art/ART.md` 3.6.1 §4.3、`docs/design/roguelike-core.md` 0.3.8 4.11.1 一致）：`scene_street_01.png` 烘焙的 2 个俯视红绿灯在所有 street 房为固定碰撞障碍，subway 无——北侧绿灯（灯头朝南）碰撞矩形 `(851, 171, 14, 45)`、南侧红灯（灯头朝北）碰撞矩形 `(773, 441, 14, 44)`；取可见灯体本体（灯箱 + 立柱 + 底座整体外接矩形），不含右下硬阴影 `#10151d`（阴影像素到 x 867 / 789、y 218 / 487 不入碰撞）与点亮光晕；`kind` = `TrafficLight`，TypeIndex 0 北侧绿灯 / 1 南侧红灯、Facing 0 灯头朝南 / 1 灯头朝北；障碍集合固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯（street 18 项、subway 4 项）；红绿灯随基础街景整图绘制，表现层不重复绘制（不得叠画车 / 楼贴图）；不新增 / 不重改素材（IT-008 后素材总数为 476，见 §1 现状）。
- 每房间布局生成（IT-006 起由核心逻辑生成、画面与碰撞同源，写死，与 `art/ART.md` 3.6.1 §4.3、`docs/design/roguelike-core.md` 4.11.1 一致）：按 `RoomId` 确定性伪随机生成（同房稳定、不同房不同；布局由核心逻辑生成并驱动碰撞，表现层只读同一份数据绘制，不再纯表现）：
  - 楼：6 座（6 型各 1 座，顺序与间距随机），x ∈ [40, 876]、顶部 y ∈ [44, 64]、相邻间距 ≥ 12 px、互不重叠、底边 + 阴影 ≤ 195（北侧人行道带内）；不遮出口 / door 区（x ≥ 876）、商店房商人 96×96、buff 点 32×32；入场点避让区（IT-006 新增）：玩家入场点 `(480, 270)` 80×80 与 Boss 入场点 `(480, 135)` 128×128 留空（见 `docs/design/roguelike-core.md` 4.11.1）；
  - 车：6 辆（6 车型随机顺序；x ∈ [72, 720]、y 落在车道带 208..420 内、互不重叠；避开斑马线 x 788..852、停止线 / 红绿灯 / 门区 x ≥ 740）；朝向随机左 / 右（左向用 `_left` 贴图）；避开商人 / buff 点 / 玩家入场点 80×80（车画布右 ≤ 720、底 ≤ 408，与红绿灯碰撞矩形结构性不重叠）；
  - 缺贴图安全跳过（不影响 headless / autoplay）。
- 房间类型铺法（IT-006 补 `boss` 房口径）：street 与 subway 主题下 `battle` / `elite` / `shop` / `boss` 同一套铺法——street 任意房型（含 `room.c1_boss`）均 6 楼 + 6 车，subway 任意房型（含 `room.c2_boss`）仅图块 + 墙带、无楼 / 车；`shop` 门默认开启（画 `open`）。
- 绘制层级（z-order，由底到顶，写死）：基础街景整图（含红绿灯，不单独重绘）→ 楼（6 座）→ 车（6 辆）→ 章节主题门 → 脚底阴影 → 商人 / 角色 / 敌人 / Boss 与 buff 点 → 手部武器 → 弹幕 → 受击白闪叠层 / 特效 → HUD 与界面（`art/ART.md` 3.6.1 §4.3）。
- 状态：**已落盘**（场景第 2 轮，2026-12-30：`scene_street_01.png` 已改为不含楼 / 车的基础街景；3.3.0 含楼 / 车版作废；实测 `scene_ok= 1`）；验收见 §12 AC-A16（`scene_ok= 1`）。

## 9. 界面素材（`ui_<page>_<element>`，4 页共 12 张）

### 9.1 页面与素材映射

| page | 页面 | 覆盖界面元素 |
|---|---|---|
| `hud` | 游戏内 HUD（常驻） | 生命条、经验条、Boss 血条 |
| `choice` | 升级三选一 | 技能卡片、选项序号徽标 |
| `shop` | 商人界面 | 商店面板、商品卡 / 升级卡框体（`ui_shop_row`） |
| `end` | 结算界面 | 结算面板、胜利 / 失败横幅 |

### 9.2 界面素材清单（12 张）

| # | page | 资产名 | 路径 | 画布（px） | 视角 | 说明 |
|---|---|---|---|---|---|---|
| 1 | hud | `ui_hud_bar_frame` | `client/Art/Sprites/UI/ui_hud_bar_frame.png` | 128 × 16 | 正面 | 通用条框底（HP / XP 槽，三段横拉 左帽 5 / 右帽 12；主描边 `#4fd6de` + 面 `#141b25` + 右帽 3 根刻度 `#7d95a8`） |
| 2 | hud | `ui_hud_bar_fill_hp` | `client/Art/Sprites/UI/ui_hud_bar_fill_hp.png` | 64 × 8 | 正面 | HP 条填充（`#ff3b5c`；行 0 高光 `#e6eef3`、行 6 暗线 `#0a0e14`） |
| 3 | hud | `ui_hud_bar_fill_xp` | `client/Art/Sprites/UI/ui_hud_bar_fill_xp.png` | 64 × 8 | 正面 | XP 条填充（`#4fd6de`；4 个等宽 16 px 段，段末列 1 px 暗分隔 `#0a0e14`） |
| 4 | hud | `ui_hud_boss_bar_frame` | `client/Art/Sprites/UI/ui_hud_boss_bar_frame.png` | 160 × 16 | 正面 | Boss 血条底框（1:1；暖色描边 `#e3c98f` + 两端 5×5 菱形标记） |
| 5 | hud | `ui_hud_boss_bar_fill` | `client/Art/Sprites/UI/ui_hud_boss_bar_fill.png` | 64 × 8 | 正面 | Boss 血条填充（`#e3c98f`；行 0 高光 `#e6eef3`、行 6 暗线 `#0a0e14`） |
| 6 | choice | `ui_choice_card` | `client/Art/Sprites/UI/ui_choice_card.png` | 96 × 128 | 正面 | 升级三选一卡片底框（九宫格 `L12 T12 R12 B12`；外描边 `#24313f` + 面 `#1d2836` + 内嵌细线 + L 形角饰） |
| 7 | choice | `ui_choice_badge` | `client/Art/Sprites/UI/ui_choice_badge.png` | 16 × 16 | 正面 | 选项序号徽标底（16 × 16，2× 最近邻 → 32 × 32；暖色切角框 `#e3c98f` + 深底 `#0a0e14` + 面 `#1d2836` + 四角 1 px 暖点） |
| 8 | shop | `ui_shop_panel` | `client/Art/Sprites/UI/ui_shop_panel.png` | 160 × 128 | 正面 | 商店面板底框（九宫格 `L24 T24 R24 B24`；主描边 `#4fd6de` + 面 `#141b25` + 内嵌细线 + L 形角饰） |
| 9 | shop | `ui_shop_row` | `client/Art/Sprites/UI/ui_shop_row.png` | 128 × 16 | 正面 | 商品卡 / 升级卡框体（九宫格 `L12 T7 R12 B7`；普通描边 `#24313f` + 2 px 暗线 `#0a0e14` + 面 `#1d2836` + 顶 1 px 高光 `#7d95a8` + 内嵌细线；IT-004 起不再作 300 × 16 商品行底条） |
| 10 | end | `ui_end_panel` | `client/Art/Sprites/UI/ui_end_panel.png` | 128 × 96 | 正面 | 结算面板底框（九宫格 `L16 T16 R16 B40`；主描边 `#4fd6de` + 面 `#141b25` + 底 32 px 装饰带区） |
| 11 | end | `ui_end_banner_victory` | `client/Art/Sprites/UI/ui_end_banner_victory.png` | 128 × 32 | 正面 | 胜利横幅底（不含文字；三段横拉 端帽 L8 / R8；结果色 `#39ff88` + 深底 `#0a0e14`） |
| 12 | end | `ui_end_banner_defeat` | `client/Art/Sprites/UI/ui_end_banner_defeat.png` | 128 × 32 | 正面 | 失败横幅底（不含文字；三段横拉 端帽 L8 / R8；结果色 `#ff3b5c` + 深底 `#0a0e14`） |

- 界面素材只出底板 / 边框 / 徽标，**不含文字**（文字由引擎字体渲染）；落盘在 `client/Art/Sprites/UI/`。
- 画布沿用现有尺寸：`128 × 16`、`64 × 8` × 3、`160 × 16`、`96 × 128`、`16 × 16`、`160 × 128`、`128 × 16`、`128 × 96`、`128 × 32` × 2（边长均为 8 的整数倍）；面板 / 卡片按 32 网格取整；素材名 / 路径 / 画布不变，不增删文件（IT-008 后总数 476，见 §1 现状）。
- 新风格（IT-004 S2 方案 1「冷青 · 克制工艺风」）：方案 1 十色色板（§9.3.1 表：`#0a0e14` `#141b25` `#1d2836` `#24313f` `#4fd6de` `#7d95a8` `#e3c98f` `#e6eef3` `#39ff88` `#ff3b5c`）、IT-009（4.0.0）起 Qwen-Image 2512 出图 + `art/scripts/build_ui_qwen.py` 后处理（原 3.5.0 程序化 PIL：`art/scripts/draw_ui_*.py`，按页 4 个脚本 `draw_ui_hud.py` / `draw_ui_choice.py` / `draw_ui_shop.py` / `draw_ui_end.py`；旧 `draw_ui_shop_row.py` 由新脚本替代——以上脚本均标注历史）、硬边无抗锯齿、透明角 1 px 切角（9 张框体类四角各 1 px alpha = 0；3 张填充条 `ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill` 全不透明、不做切角，以列向平坦优先）、无渐变 / 柔光 / 半透明；界面素材不再走 SDXL 管线（P-1 关闭）。
- UI 素材质量口径（写死）：① 唯一 RGB 色数 ≤ 10 且全部属于方案 1 十色色板（只计不透明像素）；② 九宫格素材中段（按 §9.3.1 margins 切出）1 列唯一且 1 行唯一、三段素材中段 1 列唯一、填充条列向平坦（`ui_hud_bar_fill_hp` / `ui_hud_boss_bar_fill` 1 列唯一；`ui_hud_bar_fill_xp` 每 16 px 段内体列唯一）；③ RGBA、二值 alpha（仅 0 / 255）、非空（AC-A12）；④ 透明角 1 px 切角（9 张框体类四角各 1 px 透明；3 张填充条 `ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill` 全不透明，不做切角；AC-A18 未检切角，见 §13 Q-15）。验收命令见 §12.1 AC-A18（`ui_quality= 1`）。
- 技能 / buff 图标与武器贴图沿用 §3 / §4 / §6，不重复列为界面素材。
- 落盘状态：12 张已按方案 1「冷青 · 克制工艺风」同名同路径重出落盘（IT-004 S4，2026-12-30；画布 / 文件名 / 路径不变，素材总数当时 482（IT-008 后 476））；4 个程序化 PIL 脚本 `art/scripts/draw_ui_hud.py` / `draw_ui_choice.py` / `draw_ui_shop.py` / `draw_ui_end.py`；已执行 `godot --headless --path client --import`（exit 0，reimport 13 步；12 个 `ui_*.png.import` 未变更，新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`）；实测 `ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`、`ui_ok= 12`（证据 `.cache/evidence/IT-004/acceptance-assets.txt`）；4.0.0（IT-009）起 Qwen-Image 2512 出图 + `build_ui_qwen.py` 后处理（`corner_ok= 12`）。

### 9.3 界面素材接入规格（IT-004，写死）

#### 9.3.1 通用规则

- 风格：方案 1「冷青 · 克制工艺风（Cold Cyan Craft）」（用户 2026-12-30 确认）；用户 2026-12-30 拍板允许调整四页面布局与尺寸（IT-003「布局保持现有界面尺寸与位置」口径作废），四页面按 §9.3.2–§9.3.5 新布局写死。
- 十色色板（UI 全部绘制用色，含文字与小部件；不得使用色板外颜色）：

| 色值 | 角色 | 用途 |
|---|---|---|
| `#0a0e14` | 底（最深） | 空槽底、图标框底、横幅底、键帽底、底部装饰带底、暗线 / 暗分隔 |
| `#141b25` | 面 1 | 面板体（商店 / 结算面板） |
| `#1d2836` | 面 2（抬升） | 卡片、商品卡、升级卡 |
| `#24313f` | 描边 2 / 细线 | 内嵌细线、分隔线、点阵、普通卡片描边 |
| `#4fd6de` | 主强调（青） | 主描边、L 形角饰、XP 填充、装备态描边 / 标签、装饰菱形 |
| `#7d95a8` | 次强调 / 文字次 | 顶部 1 px 高光、键帽描边、次级文字、武器占位体 |
| `#e3c98f` | 暖点缀 | 徽标、价格牌、标题、金币、Boss 填充、金币行 |
| `#e6eef3` | 文字主 / 高光 | 主文字、填充条顶部 1 px 高光 |
| `#39ff88` | 语义绿 | 胜利横幅 / VICTORY |
| `#ff3b5c` | 语义红 | 失败横幅 / DEFEATED、HP 填充 |

- 形态语言：1 px 切角（9 张框体类；3 张填充条全不透明、不做切角，见 §9.2）；外描边 1 px + 1 px 暗线 + 面 + 内嵌 1 px 细线（inset 4）+ L 形角饰（长 6 px，inset 4 四角）；面板顶 1 px `#7d95a8` 高光；标题下 2×2 点阵（间距 8 px）；全部元素落在 8 px 栅格，面板留白 ≥ 16 px。
- 硬边无抗锯齿：12 张素材 4.0.0 起由 `art/scripts/build_ui_qwen.py` 后处理（历史 `art/scripts/draw_ui_*.py`），硬边像素、无渐变 / 柔光 / 半透明（整页遮罩除外）；纹理过滤保持 Nearest（`client/project.godot` 全局 `default_texture_filter=0`，不加逐纹理覆盖）；禁止整图非整数倍缩放。
- IT-010 画面微调阈值（2.1.0；IT-011 已落盘 2027-01-01；第 4a / 4b 组）：`ui_choice_card.png`、`ui_shop_row.png` 面底色 `#1d2836` 占 opaque ≥ 70%、`#24313f` ≤ 10%（现 86–91% `#24313f`），十色色板 / 1 px 切角 / 中段唯一不变；13 张图标（skill 10 + buff 3）亮度均值 ∈ [40, 90]、霓虹占比 ∈ [10%, 40%]（现 17.1–166.8 / 0–80.2%），8–24 色数、安全边 ≥ 2 px 不变；同表见 §12.2、`art/ART.md` 4.1.0 §4.4（第 4a / 4b 组，IT-011 已落盘 2027-01-01：`ui_choice_card` `#1d2836` 88.8% / `ui_shop_row` 94.3%（`#24313f` 均 0.0%）；13 图标亮度 42.93–79.92 / 霓虹 12.5–37.9%）。
- 底板与小部件：底板（槽 / 填充 / 卡片 / 面板 / 横幅 / 徽标）一律由 12 张 `ui_*` 贴图绘制；小部件（键帽、价格牌、硬币、图标框、已装备标签、分隔线、点阵行、菱形标记、底部装饰带点阵 / 菱形）由表现层按十色色板纯色绘制；不得用纯色矩形替代任何 `ui_*` 底板；全屏半透明遮罩（三选一 `Color(0, 0, 0, 0.55)`、商店 `Color(0, 0, 0, 0.5)`）保留。
- 九宫格 / 三段（3-slice）拉伸只拉中段、端帽 1:1 不缩放（`art/ART.md` 3.5.0 §3、§7 #8 例外口径）；margins 写死如下表：

| 素材（源画布） | 绘制方式 | margins / 端帽 | 目标矩形 | 中段源 → 目标中段 |
|---|---|---|---|---|
| `ui_hud_bar_frame`（128 × 16） | 三段横拉 | 左帽 5 / 右帽 12 | HP `(16, 16, 240, 16)`；XP `(16, 40, 240, 16)` | 111 × 16 → 223 × 16 |
| `ui_choice_card`（96 × 128） | 九宫格 | `L12 T12 R12 B12` | 3 张 `240 × 248`（x = 96 / 360 / 624，y = 176） | 72 × 104 → 216 × 224 |
| `ui_shop_panel`（160 × 128） | 九宫格 | `L24 T24 R24 B24` | `(224, 104, 512, 336)` | 112 × 80 → 464 × 288 |
| `ui_shop_row`（128 × 16） | 九宫格 | `L12 T7 R12 B7` | 商品卡 2 张 `464 × 80`（y = 168 / 256）；升级卡 `464 × 48`（y = 352） | 104 × 2 → 440 × 66 / 440 × 34 |
| `ui_end_panel`（128 × 96） | 九宫格 | `L16 T16 R16 B40` | `(120, 160, 720, 224)` | 96 × 40 → 688 × 168 |
| `ui_end_banner_victory`（128 × 32） | 三段横拉 | 端帽 L8 / R8 | `(120, 160, 720, 32)` | 112 × 32 → 704 × 32 |
| `ui_end_banner_defeat`（128 × 32） | 三段横拉 | 端帽 L8 / R8 | `(120, 160, 720, 32)` | 112 × 32 → 704 × 32 |
| `ui_hud_boss_bar_frame`（160 × 16） | 1:1（不缩放不拉伸） | — | `(400, 16, 160, 16)` | — |
| `ui_choice_badge`（16 × 16） | 2× 最近邻整数倍 | — | `(card.x + 8, card.y + 8)` 32 × 32 | — |
| `ui_hud_bar_fill_hp`（64 × 8） | 按比例裁源 + 横向拉伸 | 端帽 0 / 0 | `(21, 20, 223 × ratio, 7)` | 见 §9.3.2 |
| `ui_hud_bar_fill_xp`（64 × 8） | 16 px 段平铺 + 按段裁切 | 端帽 0 / 0 | `(21, 44, fw, 7)` | 见 §9.3.2 |
| `ui_hud_boss_bar_fill`（64 × 8） | 按比例裁源 + 横向拉伸 | 端帽 0 / 0 | `(414, 20, 132 × ratio, 7)` | 见 §9.3.2.1 |

- 文字口径（IT-004 S2 用户拍板）：游戏内界面文字改用开源**像素中文字体** Fusion Pixel 12px Proportional zh_hans（TakWolf/fusion-pixel-font，版本 2026.11.10，OFL-1.1 / MIT，许可文本随附，登记见 §13 Q-14）；S4 落盘到 `client/Fonts/` 并在 `client/main.gd` 以 `FontFile` 加载，`antialiasing = NONE`（关闭抗锯齿）；各元素字号按本节名义值保持不变（14 / 12 / 15 / 12 / 13 / 22 / 18 / 12 / 13 / 18 / 20 / 16 / 16 / 13 / 34 / 14 / 16），新增元素字号按本节逐项写死；文字位置一律为基线（`draw_string` 的 `pos` = 左基线 / 右基线 / 居中基线，按本节标注），居中文字按实测字宽（`font.get_string_size`）居中。
- 贴图在下、文字在上：各页面先画底板贴图，再画小部件，最后画文字与图标；界面素材不含文字。
- 贴图缺失时静默不画（沿用 `_get_texture` / `_draw_nine_slice` 现行为，不报错）。

#### 9.3.2 HUD

| 元素 | 槽 / 位置（px） | 素材（画布） | 绘制方式（写死） |
|---|---|---|---|
| HP 槽 | `(16, 16, 240, 16)` | `ui_hud_bar_frame`（128 × 16） | 三段横拉：左帽 5（源 x 0..4）、右帽 12（源 x 116..127）1:1；中段源 111 px → 223 px；高 16 1:1；内腔 `(21, 20, 223, 7)`（= 槽 x + 左帽 5、宽 − 5 − 12、y + 4、高 7） |
| HP 填充 | 内腔比例宽 | `ui_hud_bar_fill_hp`（64 × 8） | 源 `(0, 0, 64 × ratio, 7)`（行 0 高光 `#e6eef3`、行 1..5 `#ff3b5c`、行 6 暗线 `#0a0e14`；裁掉第 8 行）→ 目标 `(21, 20, 223 × ratio, 7)`；`ratio = clamp(PlayerHp / PlayerMaxHp, 0, 1)`，`ratio ≤ 0` 不绘制 |
| HP 文字 | `(264, 29)` 左基线，字号 14 | — | `HP %d/%d`，`#e6eef3`，左对齐；位于条外右侧（修 P-6，条内不再叠字） |
| XP 槽 | `(16, 40, 240, 16)` | `ui_hud_bar_frame`（128 × 16） | 同 HP 槽（三段横拉 左帽 5 / 右帽 12、高 16 1:1）；内腔 `(21, 44, 223, 7)` |
| XP 填充 | 内腔比例宽 | `ui_hud_bar_fill_xp`（64 × 8） | 16 px 等宽分段平铺：源 4 段 × 16 px（段末列源 x = 15 / 31 / 47 / 63 为 1 px 暗分隔 `#0a0e14`，行 1..5；行 0 高光 `#e6eef3`、行 6 暗线 `#0a0e14`）；每段取源 `(0, 0, 16, 7)` 以 1:1 平铺到目标 `(21 + k × 16, 44, 16, 7)`（k = 0..13，不缩放）；`n = clamp(round(ratio × 223 / 16), 0, 14)`，`fw = min(223, n × 16)`，填充区 `(21, 44, fw, 7)`；`ratio = clamp(Xp / XpToNextLevel, 0, 1)`，`XpToNextLevel ≤ 0` 或 `n = 0` 不绘制；裁切只落段间（16 px 边界），不缩放分隔列（Q-7 关闭） |
| XP 文字 | `(264, 53)` 左基线，字号 12 | — | `Lv %d  XP %d/%d`（满级 `Lv %d  XP MAX`），`#4fd6de`，左对齐；位于条外右侧 |
| Boss 血条 | 见 §9.3.2.1 | `ui_hud_boss_bar_frame`（160 × 16）+ `ui_hud_boss_bar_fill`（64 × 8） | 见 §9.3.2.1 |

- 填充条绘制顺序：先画槽（frame）→ 再画填充（fill）→ 最后画文字（文字在贴图之上）。
- 金币 / 武器行：菱形标记 5 × 5 `#e3c98f`（中心 `(18, 70)`，x 16..20、y 68..72）+ 文字 `(24, 80)` 左基线、字号 15、`#e3c98f`，文案 `Gold %d   %s Lv %d/%d`。
- 技能 / buff 行：`(16, 504)` 左基线、字号 12、`#7d95a8`，文案 `%s x%d` / `[buff] %s x%d`，`, ` 连接；仅当 `owned.size() > 0` 绘制。
- 房间行：`(16, 528)` 左基线、字号 13、`#e6eef3`，文案 `Ch %d  Room %d  %s  [%s]  %s  %d ms`。
- 以上文字均无底板贴图。

##### 9.3.2.1 Boss 血条

- 底框：`ui_hud_boss_bar_frame` 160 × 16 **1:1**（不缩放、不拉伸），顶部居中 `Rect(400, 16, 160, 16)`（x = (960 − 160) / 2 = 400，y = 16，与 HP 槽同顶）；内腔 `(414, 20, 132, 7)`（边框 L14 T4 R14 B5；内腔高 3 → 7 px）。
- 填充：`ui_hud_boss_bar_fill`，源 `(0, 0, 64 × ratio, 7)`（行 0 高光 `#e6eef3`、行 1..5 `#e3c98f`、行 6 暗线 `#0a0e14`；裁掉第 8 行）→ 目标 `(414, 20, 132 × ratio, 7)`；`ratio = clamp(EnemyHp / EnemyMaxHp, 0, 1)`，`ratio ≤ 0` 不绘制填充。
- 显示规则（写死）：遍历存活敌人（`EnemyCount`），取首个 `EnemyId` 以 `enemy.boss_` 开头者 → 显示血条，`EnemyHp` / `EnemyMaxHp` 取自该敌人；无此敌人（无 Boss / Boss 已死亡）→ 不绘制底框与填充（整条不出现）；只显示 1 条。
- 文字：不叠加文字（不显示 `Boss HP/上限`，也不显示 Boss 名称——桥无 Boss 名称接口）；仅以填充比例表达血量。
- 层级：Boss 血条属 HUD 层（与 HP / XP 同层），不随世界层排序。

#### 9.3.3 三选一（`choice`）

- 全屏遮罩 `Rect(0, 0, 960, 540)` `Color(0, 0, 0, 0.55)` 保留。
- 标题：居中 `(480, 96)` 基线、字号 22、`#e3c98f`，文案 `Level Up! Choose a skill  [1-%d]`（`%d` = ChoiceCount）；按实测字宽居中（`font.get_string_size`）；两侧 5 × 5 菱形装饰 `#e3c98f`（中心 y = 88，x = 480 ± (字宽 / 2 + 18)）。
- 卡片：3 张 `240 × 248`，x = 96 / 360 / 624，y = 176；`ui_choice_card`（96 × 128）九宫格 margins **L12 T12 R12 B12**（中段源 72 × 104 → 目标 216 × 224）；卡片框体 = 外描边 1 px `#24313f` + 1 px 暗线 `#0a0e14` + 面 `#1d2836` + 顶 1 px 高光 `#7d95a8` + 内嵌细线（inset 4）`#24313f` + L 形角饰（长 6 px，inset 4）`#24313f`。
- 序号徽标：`ui_choice_badge`（16 × 16）按 **2× 最近邻整数倍**绘制 32 × 32，槽 `(card.x + 8, card.y + 8)`；徽标 = 暖色切角框 `#e3c98f` + 深底 `#0a0e14` + 面 `#1d2836` + 四角 1 px 暖点；数字 `str(i + 1)` 字号 18、`#e3c98f`，在 32 × 32 槽内居中（中心 `(card.x + 24, card.y + 24)`）；徽标贴图在下、数字在上。
- 技能图标：`96 × 96`，`(card.x + 72, card.y + 16)`：先画图标框（底 `#0a0e14` + 1 px 细线 `#24313f` + 内框（inset 4）`#24313f` + 四角角标（长 6 px，inset 4）`#7d95a8`），再把技能图标（§3 的 32 × 32 素材，3× 最近邻 → 96 × 96；本轮不改图标素材）叠在框内。
- 分隔线：`y = card.y + 120`，`x = card.x + 16 .. card.x + 223`（宽 208 px），1 px `#24313f`。
- 技能名：`(card.x + 16, card.y + 144)` 左基线、字号 18、`#e6eef3`（文案 `ChoiceSkillName(i)`）。
- 层数 / 流派：`(card.x + 16, card.y + 164)` 左基线、字号 12、`#7d95a8`（文案 `Stacks %d/%d  %s`）。
- 描述：`(card.x + 16, card.y + 192 + k × 16)` 左基线、字号 13、`#e6eef3`，最多 3 行（k = 0..2；文案 `ChoiceSkillDesc(i)`）。

#### 9.3.4 商店（`shop`）

- 全屏遮罩 `Color(0, 0, 0, 0.5)` 保留。
- 面板：`Rect(224, 104, 512, 336)`；`ui_shop_panel`（160 × 128）九宫格 margins **L24 T24 R24 B24**（中段源 112 × 80 → 目标 464 × 288）；框体 = 外描边 1 px `#4fd6de` + 1 px 暗线 `#0a0e14` + 面 `#141b25` + 顶 1 px 高光 `#7d95a8` + 内嵌细线（inset 4）`#24313f` + L 形角饰（长 6 px，inset 4）`#4fd6de`。四段式：标题栏 / 商品卡区 / 升级卡 / 键帽提示栏。
- 标题栏：标题 `Merchant` `(248, 136)` 左基线、字号 20、`#e3c98f`；右侧金币显示 = 7 × 7 菱形硬币 `#e3c98f`（左上角 `(654, 124)`）+ 金币数值 `%d`（如 `124`）右对齐基线 `(712, 136)`、字号 16、`#e3c98f`；标题栏下 1 px 分隔线 `(248, 152) .. (711, 152)` `#24313f`；点阵行 y = 156（2 × 2 `#24313f`，x = 248 起每 8 px 一个至 x ≤ 704）。
- 商品卡（2 张）：`x = 248, w = 464, h = 80`，y = 168 / 256（8 px 间距）；`ui_shop_row`（128 × 16）九宫格 margins **L12 T7 R12 B7**（中段源 104 × 2 → 目标 440 × 66）；普通态外描边 `#24313f`；已装备态外描边 `#4fd6de`（表现层叠画 1 px 切角描边）；四角 L 形角饰（长 6 px，inset 4，普通 `#24313f` / 已装备态 `#4fd6de`）；卡片框体 = 外描边 1 px + 2 px 暗线 `#0a0e14` + 面 `#1d2836` + 顶 1 px 高光 `#7d95a8` + 内嵌细线（inset 4）`#24313f`。
  - 序号键帽：`24 × 24`，`(card.x + 8, card.y + 28)`：深底 `#0a0e14` + 1 px `#7d95a8` 描边 + 顶 1 px 细线 `#24313f`；键帽字 `str(i + 1)`（`1` / `2`）字号 14、`#e6eef3`，左基线 `(card.x + 12, card.y + 48)`（= 键帽 `(x + 4, y + h − 4)`）。
  - 图标框：`64 × 64`，`(card.x + 40, card.y + 8)`：深底 `#0a0e14` + 1 px 细线 `#24313f` + 四角角标（长 4 px，inset 2）`#7d95a8`；框内放武器大图（§6.1 `weapon_<id>.png` 64 × 32，1:1 居中 `(card.x + 40, card.y + 24)`；本轮不改武器素材）。
  - 商品名：`(card.x + 120, card.y + 40)` 左基线、字号 16、`#e6eef3`（武器 `name`，如 `SMG` / `Shotgun` 占位；概念稿以 ASCII 占位）。
  - 副行：`(card.x + 120, card.y + 62)` 左基线、字号 13、`#7d95a8`，文案 `Lv %d  DMG %d`（`Lv` = 该武器当前等级、`DMG` = 当前等级 `levels[].damage`；S4 已补只读接口 `StockLevel(int)` / `StockDamage(int)`（`client/CombatBridge.cs`）：非当前装备槽位等级按 1、伤害取 `levels[0].damage`，空槽位伤害返回 0；不改配置键 / 规则 / 数值）。
  - 价格牌（未装备卡）：`72 × 32`，`(card.x + 380, card.y + 24)`（x 至 card.x + 451、y 至 card.y + 55）：深底 `#0a0e14` + 1 px `#e3c98f` 描边；7 × 7 硬币 `#e3c98f` 左上角 `(card.x + 388, card.y + 36)`（= chip.x + 8、chip.y + 12）；价格数字 `%d` 右对齐基线 `(card.x + 443, card.y + 48)`（= chip.x1 − 8、chip.y1 − 7）、字号 16、`#e3c98f`。
  - 已装备标签（已装备卡，替代价格牌）：`132 × 24`，`(card.x + 320, card.y + 28)`（x 至 card.x + 451、y 至 card.y + 51）：深底 `#0a0e14` + 1 px `#4fd6de` 描边；文案 `EQUIPPED` 左基线 `(card.x + 323, card.y + 46)`（= 标签 x + 3、y + 18）、字号 16、`#4fd6de`。
- 升级卡：`x = 248, y = 352, 464 × 48`；`ui_shop_row` 九宫格 margins **L12 T7 R12 B7**（中段源 104 × 2 → 目标 440 × 34）；上方 1 px 分隔线 `(248, 344) .. (711, 344)` `#24313f`（与商品卡区间隔 8 px）；框体同商品卡（普通态外描边 `#24313f`）。
  - 键帽 `U`：`24 × 24`，`(256, 364)`（= card.x + 8、card.y + 12）；字 14 px `#e6eef3` 左基线 `(260, 384)`。
  - 升级名：`(288, 382)` 左基线、字号 16、`#e6eef3`，文案 `Upgrade %s`（如 `Upgrade SMG`）。
  - 升级等级：`(474, 382)` 左基线、字号 13、`#7d95a8`，文案 `Lv %d/%d`（如 `Lv 2/3`）。
  - 价格牌：`64 × 24`，`(636, 364)`（x 至 699、y 至 387）：深底 `#0a0e14` + 1 px `#e3c98f` 描边；7 × 7 硬币 `#e3c98f` 左上角 `(644, 372)`（= chip.x + 8、chip.y + 8）；价格数字 `%d`（如 `40`）右对齐基线 `(691, 380)`（= chip.x1 − 8、chip.y1 − 7）、字号 16、`#e3c98f`；满级时价格牌内不画硬币，显示 `MAX`（字号 16、`#e3c98f`，右对齐 `(691, 380)`）。
- 键帽提示栏：键帽高 18 px、顶 y = 410、底 y = 427；键帽字 14 px `#e6eef3` 左基线 `(x + 4, 424)`（= x + 4、y + h − 4）；键帽 = 深底 `#0a0e14` + 1 px `#7d95a8` 描边 + 顶 1 px 细线 `#24313f`；键帽宽 = 字宽 + 8 px（按随附 Fusion Pixel 12px Proportional zh_hans 14 px 实测：`1` / `2` 15 px、`U` / `E` 16 px、`Esc` 30 px；提示栏总宽约 278 px、右缘约 526 ≤ 712）；键帽后间距 4 px；提示文字基线 y = 426、字号 13、`#7d95a8`；从 x = 248 起依次排 `[1]` `[2]` ` buy   ` `[U]` ` upgrade   ` `[E]` ` / ` `[Esc]` ` close`，总宽 ≤ 464（右缘 ≤ 712，脚本内断言）；位于升级卡下方、面板面内（inset 4 内嵌细线 y = 435 之上），不贴面板底（修 P-7）。
- 容量口径（写死）：商品卡槽位固定 2 个（i = 0 / 1，y = 168 / 256），对应当前 `StockCount = 2`（`shared/data/roguelike.json`）；`StockCount > 2` 不支持——本轮不实现第 3 张商品卡布局，扩商品须另开迭代重排商店面板 / 卡片 / 提示栏并重出 `ui_shop_panel`；`StockCount < 2` 时只绘制前 `StockCount` 张（未用槽位留空）。
- 不改购买逻辑与键位（`1` / `2` 购买、`U` 升级、`E` / `Esc` 关闭）。

#### 9.3.5 结算（`end`）

- 面板：`Rect(120, 160, 720, 224)`（`box.x = 120, box.y = 160, box.w = 720, box.h = 224`；无全屏遮罩，沿用）；`ui_end_panel`（128 × 96）九宫格 margins **L16 T16 R16 B40**（中段源 96 × 40 → 目标 688 × 168；底 40 px 端帽含底部 32 px 装饰带区，1:1 不拉伸）；框体 = 外描边 1 px `#4fd6de` + 1 px 暗线 `#0a0e14` + 面 `#141b25` + 顶 1 px 高光 `#7d95a8` + 内嵌细线（inset 4）`#24313f` + L 形角饰（长 6 px，inset 4）`#4fd6de`。
- 横幅：`Rect(120, 160, 720, 32)`（`(box.x, box.y, 720, 32)`，面板顶部整宽，高 32 1:1）；`OutcomeName == "Won"` → `ui_end_banner_victory`，否则 → `ui_end_banner_defeat`；三段横拉 端帽 L8 / R8（中段源 112 px → 704 px）；横幅 = 1 px 结果色切角描边（胜 `#39ff88` / 负 `#ff3b5c`）+ 深底 `#0a0e14` + 左右 8 px 实色端帽（端帽内第 4 列 1 px 暗缝 `#0a0e14`，行 9..22）+ 上下 1 px 细线 `#24313f`。
- 胜负字：居中 `(480, box.y + 80)` 基线、字号 34，`VICTORY` `#39ff88` / `DEFEATED` `#ff3b5c`；按实测字宽居中。
- 统计行：居中 `(480, box.y + 112)` 基线、字号 14、`#e6eef3`，文案 `Rooms %d   Level ups %d   Skills %d   Buffs %d   Merchant %d`。
- 提示行：居中 `(480, box.y + 160)` 基线、字号 16、`#e3c98f`，文案 `Press R to restart   Esc to quit`。
- 底部装饰带（底 32 px 区：`box.y + 192 .. box.y + 223`）：装饰带本体 `(box.x + 4, box.y + 192)-(box.x + w − 5, box.y + 219)`（28 px 高：顶行 `box.y + 192` 为 1 px 细线 `#24313f`，其下深底 `#0a0e14`）；点阵 2 × 2 `#24313f`（y = box.y + 204，左段 x = box.x + 16 起每 8 px 至 x ≤ 456，右段 x = 504 起每 8 px 至 x ≤ box.x + w − 17）；居中 5 × 5 菱形 `#4fd6de`（中心 `(480, box.y + 205)`）。
- 绘制顺序：面板 → 横幅 → 装饰带点阵 / 菱形 → 文字（文字在贴图之上）。

### 9.4 界面接入验收口径（IT-004）

| # | 判据（执行 X，观察到 Y） | 类型 | 证据形态 | 状态 |
|---|---|---|---|---|
| UI-AC1 | 在仓库根执行 §12.1 AC-A13 命令 → `ui_ver_100= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1` | 契约 | 命令输出 | S4 实测通过（2026-12-30；`ui_ver_100= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1`，证据 `.cache/evidence/IT-004/acceptance-assets.txt`） |
| UI-AC2 | 在仓库根执行 §12.1 AC-A14 命令 → `ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1` | 正常 | 命令输出 | S4 实测通过（2026-12-30；`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`，证据 `.cache/evidence/IT-004/acceptance-assets.txt`） |
| UI-AC3 | 启动客户端走 HUD / 三选一 / 商店 / 结算四页面（或 S4 截图）→ 四页面底板均为对应 `ui_*` 贴图（HUD：`ui_hud_bar_frame` ×2 + `ui_hud_boss_bar_frame`；三选一：`ui_choice_card` ×3 + `ui_choice_badge` ×3；商店：`ui_shop_panel` + `ui_shop_row` ×3；结算：`ui_end_panel` + `ui_end_banner_*`），纯色 `draw_rect` 仅用于小部件（键帽 / 价格牌 / 硬币 / 图标框 / 标签 / 分隔线 / 点阵 / 菱形 / 装饰带）与全屏遮罩，不替代任何 `ui_*` 底板 | 正常 | S4 截图 + 代码走查 | S4 已实现（2026-12-30：`client/main.gd` 四页面按 §9.3 重写 + 12 张素材重出）；S4 截图与代码走查归 S6 QA 视觉录帧（`.cache/shots/IT-004/`），待 S6 |
| UI-AC4 | 以桩数据 / 测试注入 1 个 `EnemyId` 以 `enemy.boss_` 开头的存活敌人（如 `enemy.boss_c1`，`EnemyHp` / `EnemyMaxHp` 可读）→ 顶部居中 `(400, 16)` 显示 160 × 16 `ui_hud_boss_bar_frame`，内腔 `(414, 20, 132, 7)` 填充宽度 = `132 × EnemyHp / EnemyMaxHp`；移除该敌人（无 `enemy.boss_` 存活）→ 底框与填充均不绘制 | 正常 / 失败（无 Boss 不绘制） | 桩数据运行输出 / 截图 | S4 已实现（2026-12-30）；桩数据验证归 S6 QA，待 S6（Boss 无真实运行时，见 §13 Q-6） |
| UI-AC5 | 视觉项：方案 1 十色色板与硬边像素观感（无渐变 / 无抗锯齿）、九宫格 / 三段拉伸无条纹（中段 1 列唯一）、XP 16 px 等宽分段（1 px 暗分隔、裁切只落段间）、HP / XP 文字移出条外可读、商店四段式不溢出（键帽提示栏右缘 ≤ 712）、像素中文字体渲染清晰（`antialiasing = NONE`）→ 由用户看 S4 截图确认并记录截图路径；不作为自动阻塞项 | 视觉（人工） | S4 截图 | S4 已实现（2026-12-30）；截图与用户确认归 S6 QA 视觉录帧，待 S6 |

## 10. 命名 / 路径 / `.import` 规则

| 类别 | 命名格式 | 示例 | 落盘目录 |
|---|---|---|---|
| 技能图标 | `skill_<effect>.png` | `skill_damage_percent.png` | `client/Art/Sprites/` |
| buff 图标 | `buff_<effect>.png` | `buff_max_hp.png` | `client/Art/Sprites/` |
| 商人 | `merchant_idle_<NN>.png`（`<NN>` ∈ 01–04） | `merchant_idle_01.png`（第 1 帧） | `client/Art/Sprites/` |
| 主角（动画帧） | `player_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk}） | `player_walk_ne_03.png` | `client/Art/Sprites/Player/` |
| 武器（大图） | `weapon_<id>.png` | `weapon_pistol.png` | `client/Art/Sprites/` |
| 武器（手部小图） | `weapon_<id>_hand.png` | `weapon_pistol_hand.png` | `client/Art/Sprites/` |
| 常规敌人（动画帧） | `enemy_<x>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_b_walk_sw_04.png` | `client/Art/Sprites/Enemies/` |
| Boss 敌人（动画帧） | `enemy_boss_c<n>_<state>_<dir>_<NN>.png`（`<state>` ∈ {idle, walk, hit}） | `enemy_boss_c1_idle_e_01.png` | `client/Art/Sprites/Boss/` |
| 章节主题门 | `door_<theme>_<state>.png`（`<state>` ∈ {closed, open}；32 × 64 俯视 T1 双开滑门） | `door_street_closed.png` | `client/Art/Sprites/Doors/` |
| 场景图块 | `tile_<theme>_<kind>_<NN>.png`（subway 现行；street 5 张废止历史） | `tile_subway_floor_01.png` | `client/Art/Sprites/Tiles/` |
| 街道道具（楼 / 车） | `prop_street_building_<NN>.png`（01–06）/ `prop_street_car_<NN>.png`（01–06，右向）/ `prop_street_car_<NN>_left.png`（01–06，左向） | `prop_street_car_01_left.png` | `client/Art/Sprites/Props/` |
| 场景整图 | `scene_<theme>_<NN>.png` | `scene_street_01.png` | `client/Art/Sprites/Scenes/` |
| 界面素材 | `ui_<page>_<element>.png` | `ui_choice_card.png` | `client/Art/Sprites/UI/` |

- 命名：全小写 ASCII `snake_case`，仅 `[a-z0-9_]`；禁止空格、中文、大写字母与通配符；帧号 `<NN>` 两位数字，从 01 起；动画 `<state>` ∈ {`idle`, `walk`, `hit`}，门 `<state>` ∈ {`closed`, `open`}；`<dir>` ∈ {`n`, `ne`, `e`, `se`, `s`, `sw`, `w`, `nw`}。
- 帧号范围：idle `01–02`（2 帧）、walk `01–04`（4 帧）、hit `01–03`（3 帧）；商人 idle `01–04`（4 帧，§5.1）。
- `<effect>`：取 `shared/data/roguelike.json` 的 `effect` 枚举值，由 camelCase 转 snake_case（如 `damagePercent` → `damage_percent`）。
- `<id>`：取 `weapons[].id` 去掉 `weapon.` 前缀（如 `weapon.pistol` → `pistol`）；手部武器小图 `weapon_<id>_hand.png` 的 `<id>` 同（pistol / smg / shotgun）。
- `<x>`：敌人 id `enemy.<x>` 的 `<x>`（`a` / `b` / `c`）；Boss 敌人 id `enemy.boss_c1` / `enemy.boss_c2` 的 `.` 换 `_` 得 `enemy_boss_c1_*` / `enemy_boss_c2_*`。
- 枚举：`<n>` ∈ {`1`, `2`}；`<theme>` ∈ {`street`, `subway`}；`<kind>` ∈ {`floor`, `wall`, `decor`}；道具（仅 `street`，3.4.0 起 18 张）：楼 `building_01`–`building_06`、车右向 `car_01`–`car_06`、车左向 `car_01_left`–`car_06_left`（`prop_street_car_<NN>_left.png` = 车身水平镜像、投影仍在右下）；场景整图当前仅 `scene_street_01.png`（subway 无整图）；`<page>` ∈ {`hud`, `choice`, `shop`, `end`}。
- 路径：现有 6 类与手部武器小图 → `client/Art/Sprites/<文件名>.png`；主角动画帧 → `client/Art/Sprites/Player/<文件名>.png`；常规敌人动画帧 → `client/Art/Sprites/Enemies/<文件名>.png`；Boss 动画帧 → `client/Art/Sprites/Boss/<文件名>.png`；章节主题门 → `client/Art/Sprites/Doors/<文件名>.png`；场景图块 → `client/Art/Sprites/Tiles/<文件名>.png`；街道道具 → `client/Art/Sprites/Props/<文件名>.png`；场景整图 → `client/Art/Sprites/Scenes/<文件名>.png`；界面素材 → `client/Art/Sprites/UI/<文件名>.png`；引擎资源路径前缀 `res://Art/Sprites/`。
- 旧固定名兼容别名（IT-008，2026-12-31，写死）：6 张旧固定名（`player_idle_01.png`、`enemy_a_hit_01.png`、`enemy_b_hit_01.png`、`enemy_c_hit_01.png`、`enemy_boss_c1_hit_01.png`、`enemy_boss_c2_hit_01.png`，含各自 `.png.import`）已删除；`client/main.gd` 回退常量与回退分支同步移除（缺帧走纯色圆形占位）；不再存在「保留兼容别名 / 文件缺失回退旧名」口径（`art/ART.md` §2.4）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧（§5.1），非兼容别名。
- `.import`：每个 `<文件名>.png` 必须有同目录的 `<文件名>.png.import`（由引擎导入生成，禁止手写、手改）；不得只放 png 不放 `.import`；新增素材落盘后先执行 `godot --headless --path client --import` 生成 `.import`。

## 11. 新增与变更规则

- 新增 / 删除 / 改名素材：先改本契约表，再落文件；资产名、路径与配置 id（`effect`、`weapons[].id`、`enemies[].id`）的映射不得私自更改。
- 现有 21 张已替换为像素霓虹成品，保持文件名与路径不变，画布按本契约新尺寸（§2 总表）变化；§1 现状说明已同步。
- 新增类别（Boss 敌人、场景图块、界面素材）落盘前必须在本契约登记命名、路径、画布与视角；IT-002 新增类别（主角 / 常规敌人 / Boss 8 向动画帧、章节主题门、手部武器小图）落盘前必须在本契约登记资产名、路径、画布、视角、帧数与锚点；4 张装饰图块同名重出先改本契约状态再落盘。
- 出图（4.0.0，IT-009）：455 张现行素材统一走 Qwen-Image 2512 出图 + 确定性后处理（`art/scripts/art_postprocess.py`、`build_*_qwen.py`；`art/ART.md` 4.1.0 §6.1；`pixel-art-xl` 已停用）；角色 / 敌人 / Boss / 商人走路线③（AI 定稿仅作造型 / 配色 / 轮廓参考，几何由 `art/scripts/draw_actors.py` / `draw_merchant.py` 按定稿重调生成，`art/ART.md` 4.1.0 §6.2）；旧程序化脚本（`draw_doors.py` / `draw_weapon_hand.py` / `draw_scene_street.py` / `draw_scene_props.py` / `draw_tiles_decor.py` / `draw_ui_*.py` / `draw_tiles_street.py` / `draw_props_street.py` / `draw_ui_shop_row.py`）标注历史仅留档。
- 受击帧 + 白闪叠层 + 击退口径见 `docs/design/enemy-hurt.md`（0.5.1）；Boss 阶段、攻击与奖励见 `docs/design/roguelike-core.md`；门与场景布局口径见 `art/ART.md` §2.6 / §4.3（3.4.0：门 32 × 64 俯视 T1 双开滑门、绘制位置 `x = exit.x + 28`、`y = exit.y - 32`；street 用基础街景 `scene_street_01.png` + 18 个独立楼 / 车道具按 `RoomId` 随机布局）；界面文字由引擎字体渲染，界面素材不含文字，界面素材接入规格见 §9.3（IT-003）。
- 旧版「本契约不含界面素材」口径已废止（本版起包含界面素材，见 §9）；IT-002「界面渲染接入属后续程序实现」旧口径也已废止，界面素材接入（九宫格 / 三段拉伸、布局、Boss 血条）按 §9.3 执行。
- 素材重出、像素化 / 无缝 / 切图脚本与 Godot 导入已于 2026-12-29 落地（`art-pipeline/scripts/05-screen` ~ `08-ui-build`、`txt2img-sdxl-v3.json`，45 张落盘）；IT-002 新增 415 张与 4 张装饰图块重出已于 2026-12-29 S4 落盘，并已执行 `godot --headless --path client --import` 生成 `.png.import`（退出码 0，419 步 reimport，`missing_import= 0`）；程序侧绘制尺寸与纹理过滤调整属 IT-002 表现层实现。IT-003 口径（2026-12-29 S2 设计，S4 已落盘：2026-12-29）：界面素材接入按 §9.3 执行（12 张全部接入）；手部武器旋转原点 = 握把块中心与 `_hand_offset` 表 B 按 `art/ART.md` 3.1.0 §2.5；受击白闪按 `art/ART.md` §2.7 与 `docs/design/enemy-hurt.md` 0.5.1（近似 body 蒙版含误差范围、α 0.35）；门绘制框按 `art/ART.md` §2.6（`exit + (4, 0)`）；场景亮度修正按 `art/ART.md` §4.3 目标表由 S4 调素材落盘；素材张数仍为 460 张（不增删文件）。
- IT-003 S6 返工（3.2.0 / 0.7.0，S4 返工已落盘，2026-12-29）：新增 6 张（商人 idle 3 新帧 + 街道道具 3 张）使总数 460 → 466；street 5 张 tile 与 `ui_shop_row.png` 同名重出（不增文件数）；受击白闪按近似 body 蒙版（含误差范围）口径（`art/ART.md` 3.2.0 §2.7、`docs/design/enemy-hurt.md` 0.5.1）；商人 4 帧 idle、地面 buff 点显示 64×64、商品行 300 × 16 按 §5.1 / §4 / §9.3.4。
- IT-003 第 9 轮场景重做（3.3.0 / 0.8.0，场景搭建已落盘，2026-12-30）：新增 1 张 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255）使总数 466 → 467；门 4 张同名重出为 32 × 64 俯视 T1 双开滑门（`x = exit.x + 28`、`y = exit.y - 32`）；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；RG-4 判定不变。
- IT-003 第 2 轮场景搭建（3.4.0 / 0.9.0，场景第 2 轮已落盘，2026-12-30）：`Scenes/scene_street_01.png` 改为不含楼 / 车的基础街景（不增数）；新增 / 覆盖 18 个独立楼 / 车道具（楼 6 + 车 12）使总数 467 → 482（+15：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；旧 3 张同名覆盖不增数）；每房间按 `RoomId` 确定性伪随机布局（纯表现，不改碰撞 / 逻辑 / RG）；人物脚底阴影调整重出 408 帧（外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`，不增数）。
- IT-004 S2 设计（1.0.0，2026-12-30）：按用户 2026-12-30 确认的方案 1「冷青 · 克制工艺风」重写 §9（12 张界面素材新风格 + 四页面新布局与接入规格；用户 2026-12-30 拍板允许调整布局尺寸，IT-003 固定布局口径作废）；12 张 `ui_*` 同名同路径重出（画布不变、不增删文件，总数仍 482），程序化 PIL（`art/scripts/draw_ui_*.py`），十色色板 + 硬边无抗锯齿 + 透明角 1 px 切角；界面文字改用开源像素中文字体 Fusion Pixel 12px Proportional zh_hans（OFL-1.1 / MIT，S4 落盘 `client/Fonts/`，`client/main.gd` 以 `FontFile` 加载，`antialiasing = NONE`，字号名义值不变）；§9.2 新增 UI 素材质量口径（色数 ≤ 10 且属色板、九宫格 / 三段中段 1 列唯一、二值 alpha）；§13 新增 Q-14 字体许可登记；不改规则 / 数值 / 配置键 / schema。
- IT-006（2026-12-31，1.0.1）：楼 / 车布局从「表现层纯表现、不改碰撞」改为「核心逻辑生成、画面与碰撞同源」（§8.4 / §8.5、`roguelike-core.md` 4.11）；§8.2 墙体由纯表现改为四边 32 px 墙带参与碰撞（两主题全部房间、门位不开洞，可行走内区 `[32, 928] × [32, 512]`）；补 street `boss` 房铺法（含 `room.c1_boss` 6 楼 6 车；`room.c2_boss` 仅墙带）；入场点避让区（玩家 80×80 / Boss 128×128）；素材总数仍 482 不变（不增删文件、不改素材）。
- IT-006 S6 返工（2026-12-31，1.0.2）：按用户视觉反馈「红绿灯没有碰撞，需要加上」把 `scene_street_01.png` 固定物 2 个俯视红绿灯纳入障碍碰撞层（§8.5 红绿灯碰撞：北侧绿灯 `(851, 171, 14, 45)`、南侧红灯 `(773, 441, 14, 44)`、`kind` = `TrafficLight`、障碍固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯、street 18 项 = 4 墙带 + 6 楼 + 6 车 + 2 红绿灯、subway 仍 4 项）；素材总数仍 482，不增删改素材；引用同步 `art/ART.md` 3.6.1 与 `roguelike-core.md` 0.3.8。

## 12. 验收

| 判据 | 执行 | 观察值 |
|---|---|---|
| AC-A1（规格） | 在仓库根执行 §12.1 AC-A1 命令 | `art_exists= 1`、`art_ver_430= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`has_anim_tpl= 1`、`has_new_assets= 1`、`forbidden_old= 0` |
| AC-A2（契约总表） | 在仓库根执行 §12.1 AC-A2 命令 | `assets_doc= 1`、`has_all= 1`、`total_476= 1` |
| AC-A3（落盘配对） | 在仓库根执行 §12.1 AC-A3 命令 | `png_files= 476`、`missing_import= 0` |
| AC-A4（敌人与 Boss 清单） | 在仓库根执行 §12.1 AC-A4 命令 | `enemy_listed= 1`、`boss_listed= 1` |
| AC-A5（敌人与 Boss 落盘） | 在仓库根执行 §12.1 AC-A5 命令 | `enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 0`、`enemy_imports_ok= 360` |
| AC-A6（主角清单与落盘） | 在仓库根执行 §12.1 AC-A6 命令 | `player_listed= 1`、`player_anim= 48`、`player_imports_ok= 48` |
| AC-A7（现有 21 张画布） | 在仓库根执行 §12.1 AC-A7 命令 | `icons_32= 13`、`weapons_64x32= 3`、`chars_64= 1` |
| AC-A8（场景 / 界面 / Boss 画布） | 在仓库根执行 §12.1 AC-A8 命令 | `tiles_32= 10`、`ui_ok= 12`、`boss_128= 144`（Boss 8 向帧 128 × 128；旧 Boss 兼容别名已删除） |
| AC-A9（8 向动画帧齐全） | 在仓库根执行 §12.1 AC-A9 命令 | `anim_total= 408`、`player_frames= 48`、`enemy_frames= 216`、`boss_frames= 144`、`anim_missing= 0` |
| AC-A10（章节主题门与手部武器） | 在仓库根执行 §12.1 AC-A10 命令 | `doors_ok= 4`、`hand_weapons_ok= 3` |
| AC-A11（全部 PNG 画布尺寸逐类） | 在仓库根执行 §12.1 AC-A11 命令 | `canvas_checked= 476`、`canvas_bad= 0` |
| AC-A12（RGBA 二值 alpha 非空） | 在仓库根执行 §12.1 AC-A12 命令 | `rgba_ok= 476`、`alpha_binary_ok= 476`、`nonempty= 476` |
| AC-A13（界面接入规格，文档级） | 在仓库根执行 §12.1 AC-A13 命令 | `ui_ver_230= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1` |
| AC-A14（界面接入运行时，S4 已实现：2026-12-29） | 在仓库根执行 §12.1 AC-A14 命令 | `ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`（S4 实测；IT-004 S4 复测同值，证据 `.cache/evidence/IT-004/acceptance-assets.txt`；设计轮现状 `ui_refs= 0`、`ui_dir_ref= 0`、`boss_bar_rule= 1`） |
| AC-A15（新素材清点，IT-003 S6 返工） | 在仓库根执行 §12.1 AC-A15 命令 | `merchant_frames= 4` |
| AC-A16（街景整图与俯视门清点，IT-003 第 9 轮场景重做） | 在仓库根执行 §12.1 AC-A16 命令 | `scene_ok= 1`、`door_top_ok= 4` |
| AC-A17（街道道具清点，IT-003 第 2 轮场景搭建） | 在仓库根执行 §12.1 AC-A17 命令 | `props_ok= 18` |
| AC-A18（UI 素材质量，IT-004 S2 设计，S4 已实测：2026-12-30） | 在仓库根执行 §12.1 AC-A18 命令 | `ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1` |
| AC-A19（契约·IT-006 布局同源、墙带碰撞与红绿灯碰撞口径，1.1.0） | 在仓库根执行 §12.1 AC-A19 命令 | `assets_ver_230= 1`、`layout_same_source= 1`、`boss_room= 1`、`wall_collide= 1`、`traffic_light= 1`、`total_476_keep= 1` |
| AC-A20（IT-009 新增自动检查与地铁降噪 / 深底宽口径，2.0.0） | 在仓库根执行 §12.1 AC-A20 命令 | `art_ver_430= 1`、`noise_ok= 1`、`dark_base_ok= 1`、`corner_ok= 12`、`door_semantic_ok= 4`、`shadow_anim_ok= 408`、`merchant_shadow_ok= 4`、`shadow_ok= 412`、`pivot_ok= 412`、`scene_alpha_ok= 1`、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`all_ok= 1` |
| AC-A21（契约·IT-010 画面微调四组阈值与第 5 组欠账口径，2.1.0） | 在仓库根执行 §12.1 AC-A21 命令 | `art_ver_430= 1`、`assets_ver_230= 1`、`it010_metrics= 1`、`it010_art_section= 1`、`it010_assets_section= 1`、`q30_q31_index= 1`、`split_it011= 1` |
| AC-A22（契约·IT-010 第 6 组车辆改俯视口径，2.1.0 / 4.1.0） | 在仓库根执行 §12.1 AC-A22 命令 | `car_topdown_doc= 1`、`car_group6_art= 1`、`car_group6_assets= 1`、`ac_a22_assets= 1`、`car_path_a= 1`、`no_new_exception= 1` |

- 说明：AC-A1 / A2 / A4 / A13 / A15 为文档级 / 设计级判据（A15 兼查落盘）；AC-A7 / A8 对既有 45 张成立；AC-A14 为 IT-003 界面接入运行时判据，S4 已实现（2026-12-29）并实测通过（`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；AC-A3 / A5 / A6 / A9 / A10 / A11 / A12 已在 2026-12-29 IT-002 S4 落盘（新增 415 张 + 4 张 decor 重出 + Godot 导入）后实测全绿（证据 `.cache/evidence/IT-002/acceptance-assets.txt`）；IT-003 S6 返工将总数 460 → 466（已实测 AC-A1~A15 全 PASS，证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；IT-003 第 9 轮场景重做将总数 466 → 467：AC-A1 版本关键字改 3.3.0（`art_ver_330= 1`）、AC-A2 改 `total_467= 1`、AC-A13 版本关键字改 0.8.0（`ui_ver_080= 1`），AC-A3 / A11 / A12 预期值改 467（A11 门画布期望改 32 × 64 并新增场景整图 960 × 540），新增 AC-A16（`scene_ok= 1`、`door_top_ok= 4`）；AC-A4 / A5 / A6 / A7 / A8 / A9 / A10 / A14 命令与预期值不变；IT-003 第 2 轮场景搭建将总数 467 → 482：AC-A1 版本关键字改 3.4.0（`art_ver_340= 1`）、AC-A2 改 `total_482= 1`、AC-A13 版本关键字改 0.9.0（`ui_ver_090= 1`），AC-A3 / A11 / A12 预期值改 482（A11 Props 期望改 18 个新画布），AC-A15 改为 `merchant_frames= 4`（仅商人 4 帧），新增 AC-A17（`props_ok= 18`）；AC-A16 保持 `scene_ok= 1`、`door_top_ok= 4`。IT-004（1.0.0，S2 设计，2026-12-30）：按方案 1 重写 §9 后，AC-A1 版本关键字改 3.5.0（`art_ver_350= 1`）、AC-A13 版本关键字改 1.0.0（`ui_ver_100= 1`）并改新 margins 字符串（`L12 T12 R12 B12`、`L24 T24 R24 B24`、`L12 T7 R12 B7`、`L16 T16 R16 B40`、`左帽 5`、`右帽 12`、`端帽 L8 / R8`；Boss 矩形 `(400, 16, 160, 16)`）、新增 AC-A18（UI 素材质量断言 `ui_quality= 1`）；AC-A8 / A11 / A12 计数保持（`ui_ok= 12`、`canvas_checked= 482`、`rgba_ok= 482`）；AC-A14 命令不变（素材名不变）。
- 现状实测（2026-12-29，IT-002 S4 已落盘）：`png_files= 460`、`missing_import= 0`、`enemy_anim= 216`、`boss_anim= 144`、`enemy_compat= 5`、`enemy_imports_ok= 365`、`player_anim= 48`、`player_imports_ok= 48`、`anim_total= 408`、`anim_missing= 0`、`doors_ok= 4`、`hand_weapons_ok= 3`、`canvas_checked= 460`、`canvas_bad= 0`、`rgba_ok= 460`、`alpha_binary_ok= 460`、`nonempty= 460`、`color_bad= 0`（415 张色数检查）。历史（2026-12-29 IT-001 交付后、IT-002 S4 前）：`png_files= 45`、`missing_import= 0`、`enemy_pngs= 5`（旧固定名兼容别名）、`icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5`、`tiles_32= 10`、`ui_ok= 12`、`boss_128= 2`；旧版 AC-A3/A5 的 `png_files= 45` / `enemy_pngs= 5` 已按本版改写为 460 / 365（含 8 向帧与兼容别名）。IT-003（2026-12-29，S2 设计）：素材张数不变（460 张），AC-A1 版本关键字改为 3.1.0（`art_ver_310= 1`），新增 AC-A13（界面接入规格文档级）与 AC-A14（界面接入运行时，S4 已实现：2026-12-29），界面接入验收表见 §9.4。IT-003 S4 已落盘并实测（2026-12-29，证据 `.cache/evidence/IT-003/acceptance-assets.txt`）：Godot 导入 exit 0（reimport 6 步）；AC-A1~A14 全 PASS（`art_ver_310= 1`、`png_files= 460`、`missing_import= 0`、`canvas_bad= 0`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`）；亮度 `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（墙均值 24.51 / 24.39，装饰均值 7.90 / 13.58 / 8.07 / 7.54，地面最大 20.30）；素材仍 460 张。IT-003 S6 返工（2026-12-29，S4 返工已落盘并实测）：总数 460 → 466（+6：商人 idle 3 新帧 + 街道道具 3 张），street 5 张 tile 与 `ui_shop_row.png` 同名重出；AC-A1 版本关键字改 3.2.0、AC-A2 改 `total_466= 1`、AC-A3 / A11 / A12 预期值改 466、AC-A13 版本关键字改 0.7.0、新增 AC-A15；实测 AC-A1~A15 全 PASS（`art_ver_320= 1`、`total_466= 1`、`png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`ui_ver_070= 1`、`ui_refs= 12`、`merchant_frames= 4`、`props_ok= 3`）；亮度 `floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`（street wall 24.48、subway wall 24.39；street decor 16.44 / 8.08；subway decor 8.07 / 7.54；地板 7.43 / 4.11 / 15.66 / 20.30）；Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`。IT-003 第 9 轮场景重做（2026-12-30，3.3.0 / 0.8.0，设计口径，待落盘）：总数 466 → 467（+1：`Scenes/scene_street_01.png`）；门 4 张同名重出为 32 × 64 俯视 T1 双开滑门；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；AC-A1 版本关键字改 3.3.0、AC-A2 改 `total_467= 1`、AC-A3 / A11 / A12 预期值改 467、AC-A13 版本关键字改 0.8.0、新增 AC-A16（`scene_ok= 1`、`door_top_ok= 4`）；落盘后需全量复验 AC-A1~A16（预期 `png_files= 467`、`canvas_checked= 467`、`rgba_ok= 467`、`scene_ok= 1`、`door_top_ok= 4`）。IT-003 场景搭建（2026-12-30，场景搭建已落盘并实测）：总数 467 张已落盘（466 + `Scenes/scene_street_01.png`）；门 4 张 32 × 64 俯视 T1 双开滑门已落盘；street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；Godot 导入 exit 0（reimport 5 步，新增 `.import` 1 个：`Scenes/scene_street_01.png.import`）；AC-A1~A16 全 PASS（`art_ver_330= 1`、`total_467= 1`、`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`ui_ver_080= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`props_ok= 3`、`scene_ok= 1`、`door_top_ok= 4`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`。IT-003 第 2 轮场景搭建（2026-12-30，3.4.0 / 0.9.0，设计口径，待落盘）：总数 467 → 482（+15：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6；旧 3 张 Props 同名覆盖不增数）；`Scenes/scene_street_01.png` 改为不含楼 / 车的基础街景；独立道具 18 张（楼 6 + 车 12，每房间按 `RoomId` 随机布局）；脚底阴影调整重出 408 帧；AC-A1 版本关键字改 3.4.0、AC-A2 改 `total_482= 1`、AC-A3 / A11 / A12 预期值改 482、AC-A13 版本关键字改 0.9.0、AC-A15 改 `merchant_frames= 4`、新增 AC-A17（`props_ok= 18`）；落盘后需全量复验 AC-A1~A17（预期 `png_files= 482`、`canvas_checked= 482`、`rgba_ok= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`）。IT-003 场景第 2 轮（2026-12-30，场景第 2 轮已落盘并实测）：总数 482 张已落盘（467 + 15 张新增：楼 02–06 5 + 车 03–06 4 + 车左向 01–06 6）；`scene_street_01.png` 已改为基础街景（不含楼 / 车）；独立道具 18 张已落盘；脚底阴影重出 408 帧；Godot 导入 exit 0（reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；既有 `.import` 内容变化 0）；AC-A1~A17 全 PASS（`art_ver_340= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_090= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`merchant_frames= 4`、`scene_ok= 1`、`door_top_ok= 4`、`props_ok= 18`）；`check_art_metrics.py` exit 0 五项全 1（floor/wall/decor/neon/brightness）；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`。IT-004 S4 已落盘并实测（2026-12-30，证据 `.cache/evidence/IT-004/acceptance-assets.txt`）：Godot 导入 exit 0（reimport 13 步：12 张 `ui_*.png` + `fusion-pixel-12px-proportional-zh_hans.ttf`；12 个 `ui_*.png.import` 未变更，新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`）；AC-A1~A18 全 PASS（`art_ver_350= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_100= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`ui_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`）；素材仍 482 张。

### 12.1 验收命令（在仓库根执行）

```powershell
# AC-A1 规格：art/ART.md 4.3.0 含像素霓虹口径、64/32 画布、8 向命名模板与新素材名，旧写实禁令句命中 0
python -c "t=open('art/ART.md',encoding='utf-8').read(); bad=['不使用像素风','禁止高饱和霓虹','禁止场景地板','禁止 UI']; anim=['player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>']; new=['weapon_<id>_hand.png','door_<theme>_<state>.png','door_street_closed.png','door_subway_open.png','scene_street_01.png','prop_street_car_01_left.png']; print('art_exists= 1'); print('art_ver_430= %d'%int('版本：4.3.0' in t)); print('has_pixel= %d'%int('像素' in t)); print('has_64= %d'%int(('64 × 64' in t) or ('64×64' in t))); print('has_32= %d'%int(('32 × 32' in t) or ('32×32' in t))); print('has_neon_palette= %d'%int('霓虹色板' in t)); print('has_anim_tpl= %d'%int(all(k in t for k in anim))); print('has_new_assets= %d'%int(all(k in t for k in new))); print('forbidden_old= %d'%sum(t.count(b) for b in bad))"

# AC-A2 契约总表：覆盖现有类别 + 8 向动画帧 + 章节主题门 + 手部武器 + 街道道具（18）+ 场景整图，合计 476
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['skill_','buff_','merchant_idle_01','merchant_idle_04','player_idle_<dir>_<NN>','player_walk_<dir>_<NN>','weapon_pistol_hand','enemy_<x>_idle_<dir>_<NN>','enemy_<x>_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>','enemy_boss_c1','enemy_boss_c<n>_idle_<dir>_<NN>','enemy_boss_c<n>_walk_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>','door_street_closed','door_subway_open','tile_street_floor_01','ui_choice_card','prop_street_car_01','prop_street_car_01_left','prop_street_car_06','prop_street_building_01','prop_street_building_06','scene_street_01']; print('assets_doc= 1'); print('has_all= %d'%int(all(k in t for k in ks))); print('total_476= %d'%int('| 476 |' in t))"

# AC-A3 落盘配对：client/Art/Sprites 下全部 png 与 .import 成对（IT-008 后预期 476）
python -c "import glob,os; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); miss=[f for f in fs if not os.path.exists(f+'.import')]; print('png_files= %d'%len(fs)); print('missing_import= %d'%len(miss))"

# AC-A4 敌人与 Boss 清单：8 向动画帧模板均在契约表中（旧固定名兼容别名已删除）
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); e=all(k in t for k in ['enemy_<x>_idle_<dir>_<NN>','enemy_<x>_walk_<dir>_<NN>','enemy_<x>_hit_<dir>_<NN>']); b=all(k in t for k in ['enemy.boss_c1','enemy.boss_c2','enemy_boss_c<n>_idle_<dir>_<NN>','enemy_boss_c<n>_walk_<dir>_<NN>','enemy_boss_c<n>_hit_<dir>_<NN>']); print('enemy_listed= %d'%int(e)); print('boss_listed= %d'%int(b))"

# AC-A5 敌人与 Boss 落盘：常规敌人 8 向帧 216 + Boss 8 向帧 144（旧固定名兼容别名 5 已删除，enemy_compat= 0）；全部配 .import
python -c "import os; d='client/Art/Sprites/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4,'hit':3}; ef=['%sEnemies/enemy_%s_%s_%s_%02d.png'%(d,x,s,k,n) for x in 'abc' for s in st for k in dirs for n in range(1,st[s]+1)]; bf=['%sBoss/enemy_boss_c%d_%s_%s_%02d.png'%(d,b,s,k,n) for b in (1,2) for s in st for k in dirs for n in range(1,st[s]+1)]; cf=[]; allf=ef+bf+cf; print('enemy_anim= %d'%sum(1 for f in ef if os.path.exists(f))); print('boss_anim= %d'%sum(1 for f in bf if os.path.exists(f))); print('enemy_compat= %d'%sum(1 for f in cf if os.path.exists(f))); print('enemy_imports_ok= %d'%sum(1 for f in allf if os.path.exists(f) and os.path.exists(f+'.import')))"

# AC-A6 主角清单与落盘：契约含 8 向模板；主角 8 向帧 48 张全部配 .import
python -c "import os; d='client/Art/Sprites/Player/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4}; pf=['%splayer_%s_%s_%02d.png'%(d,s,k,n) for s in st for k in dirs for n in range(1,st[s]+1)]; t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); print('player_listed= %d'%int(all(k in t for k in ['player_idle_<dir>_<NN>','player_walk_<dir>_<NN>']))); print('player_anim= %d'%sum(1 for f in pf if os.path.exists(f))); print('player_imports_ok= %d'%sum(1 for f in pf if os.path.exists(f) and os.path.exists(f+'.import')))"

# AC-A7 现有 21 张画布：图标 13 张 32×32、武器大图 3 张 64×32、商人第 1 帧 1 张 64×64（旧固定名 4 张已删除）
python -c "from PIL import Image; import glob,os; s=glob.glob('client/Art/Sprites/*.png'); sz=lambda f: Image.open(f).size; icons=[f for f in s if os.path.basename(f).startswith(('skill_','buff_'))]; w=[f for f in s if os.path.basename(f).startswith('weapon_') and not f.endswith('_hand.png')]; c=[f for f in s if os.path.basename(f) in ('merchant_idle_01.png',)]; print('icons_32= %d'%sum(1 for f in icons if sz(f)==(32,32))); print('weapons_64x32= %d'%sum(1 for f in w if sz(f)==(64,32))); print('chars_64= %d'%sum(1 for f in c if sz(f)==(64,64)))"

# AC-A8 场景 / 界面 / Boss 画布：图块 10 张 32×32、界面 12 张、Boss 8 向帧 144 张 128×128（旧 Boss 兼容别名已删除）
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ok=lambda f,wh: os.path.exists(f) and Image.open(f).size==wh; tiles=glob.glob(d+'Tiles/*.png'); print('tiles_32= %d'%sum(1 for f in tiles if Image.open(f).size==(32,32))); ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; print('ui_ok= %d'%sum(1 for k,v in ui.items() if ok(d+'UI/'+k+'.png',v))); print('boss_128= %d'%sum(1 for f in glob.glob(d+'Boss/*.png') if Image.open(f).size==(128,128)))"

# AC-A9 8 向动画帧齐全：逐对象 dirs × frames 计数（主角 48 / 常规敌人 216 / Boss 144，合计 408，缺失 0）
python -c "import os; d='client/Art/Sprites/'; dirs=['n','ne','e','se','s','sw','w','nw']; st={'idle':2,'walk':4,'hit':3}; pf=['%sPlayer/player_%s_%s_%02d.png'%(d,s,k,n) for s in ('idle','walk') for k in dirs for n in range(1,st[s]+1)]; ef=['%sEnemies/enemy_%s_%s_%s_%02d.png'%(d,x,s,k,n) for x in 'abc' for s in st for k in dirs for n in range(1,st[s]+1)]; bf=['%sBoss/enemy_boss_c%d_%s_%s_%02d.png'%(d,b,s,k,n) for b in (1,2) for s in st for k in dirs for n in range(1,st[s]+1)]; exp=pf+ef+bf; miss=[f for f in exp if not os.path.exists(f)]; print('anim_total= %d'%len(exp)); print('player_frames= %d'%len(pf)); print('enemy_frames= %d'%len(ef)); print('boss_frames= %d'%len(bf)); print('anim_missing= %d'%len(miss))"

# AC-A10 章节主题门 4 张 + 手部武器小图 3 张
python -c "import os; d='client/Art/Sprites/'; doors=['Doors/door_%s_%s.png'%(t,s) for t in ('street','subway') for s in ('closed','open')]; hw=['weapon_%s_hand.png'%w for w in ('pistol','smg','shotgun')]; print('doors_ok= %d'%sum(1 for f in doors if os.path.exists(d+f))); print('hand_weapons_ok= %d'%sum(1 for f in hw if os.path.exists(d+f)))"

# AC-A11 全部 PNG 画布尺寸逐类：主角 / 常规敌人 / 商人 idle 帧 64×64、Boss 128×128、门 32×64、场景整图 960×540、楼 72×72 / 72×104 / 104×72 / 104×104、车 72×40、图块 / 图标 32×32、手部武器 16×16、武器大图 64×32、界面按 §9
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; pm={'prop_street_building_01.png':(72,72),'prop_street_building_02.png':(72,104),'prop_street_building_03.png':(104,72),'prop_street_building_04.png':(72,72),'prop_street_building_05.png':(72,72),'prop_street_building_06.png':(104,104)}; sub=[(f,(64,64)) for f in glob.glob(d+'Player/*.png')+glob.glob(d+'Enemies/*.png')]+[(f,(128,128)) for f in glob.glob(d+'Boss/*.png')]+[(f,(32,64)) for f in glob.glob(d+'Doors/*.png')]+[(f,(960,540)) for f in glob.glob(d+'Scenes/*.png')]+[(f,(32,32)) for f in glob.glob(d+'Tiles/*.png')]+[(f,(72,40)) for f in glob.glob(d+'Props/prop_street_car_*.png')]+[(d+'Props/'+k,v) for k,v in pm.items()]; root=glob.glob(d+'*.png'); sub+=[(f,(32,32)) for f in root if os.path.basename(f).startswith(('skill_','buff_'))]; sub+=[(f,(16,16)) for f in root if os.path.basename(f).startswith('weapon_') and f.endswith('_hand.png')]; sub+=[(f,(64,32)) for f in root if os.path.basename(f).startswith('weapon_') and not f.endswith('_hand.png')]; sub+=[(f,(64,64)) for f in root if os.path.basename(f) in ('merchant_idle_01.png','merchant_idle_02.png','merchant_idle_03.png','merchant_idle_04.png')]; sub+=[(d+'UI/'+k+'.png',v) for k,v in ui.items()]; ex=[x for x in sub if os.path.exists(x[0])]; bad=[x[0] for x in ex if Image.open(x[0]).size!=x[1]]; print('canvas_checked= %d'%len(ex)); print('canvas_bad= %d'%len(bad))"

# AC-A12 全部 PNG：RGBA、二值 alpha（仅 0 / 255）、非空（不透明像素 > 0）
python -c "from PIL import Image; import glob; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); r=lambda f: Image.open(f).mode=='RGBA'; b=lambda f: all(v in (0,255) for v in Image.open(f).getchannel('A').getdata()); n=lambda f: any(v>0 for v in Image.open(f).getchannel('A').getdata()); print('rgba_ok= %d'%sum(1 for f in fs if r(f))); print('alpha_binary_ok= %d'%sum(1 for f in fs if b(f))); print('nonempty= %d'%sum(1 for f in fs if n(f)))"

# AC-A13 界面接入规格（文档级）：roguelike-assets.md 2.3.0 含 12 张 UI 素材名、四页面 margins、Boss 血条规则
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); names=['ui_hud_bar_frame','ui_hud_bar_fill_hp','ui_hud_bar_fill_xp','ui_hud_boss_bar_frame','ui_hud_boss_bar_fill','ui_choice_card','ui_choice_badge','ui_shop_panel','ui_shop_row','ui_end_panel','ui_end_banner_victory','ui_end_banner_defeat']; mg=['L12 T12 R12 B12','L24 T24 R24 B24','L12 T7 R12 B7','L16 T16 R16 B40','左帽 5','右帽 12','端帽 L8 / R8']; print('ui_ver_230= %d'%int('版本：2.3.0' in t)); print('ui_spec= %d'%int(all(n in t for n in names))); print('ui_margins= %d'%int(all(m in t for m in mg))); print('boss_rule= %d'%int(('enemy.boss_' in t) and ('(400, 16, 160, 16)' in t)))"

# AC-A14 界面接入运行时（IT-003 S4 已实现：2026-12-29）：client/main.gd 引用 12 张 ui_ 素材 + Sprites/UI 路径 + Boss 血条前缀规则
python -c "t=open('client/main.gd',encoding='utf-8').read(); names=['ui_hud_bar_frame','ui_hud_bar_fill_hp','ui_hud_bar_fill_xp','ui_hud_boss_bar_frame','ui_hud_boss_bar_fill','ui_choice_card','ui_choice_badge','ui_shop_panel','ui_shop_row','ui_end_panel','ui_end_banner_victory','ui_end_banner_defeat']; print('ui_refs= %d'%sum(1 for n in names if n in t)); print('ui_dir_ref= %d'%int('Sprites/UI' in t)); print('boss_bar_rule= %d'%int('enemy.boss_' in t))"

# AC-A15 新素材清点（IT-003 S6 返工）：商人 idle 4 帧齐全、配 .import、画布正确（Props 清点见 AC-A17）
python -c "from PIL import Image; import os; d='client/Art/Sprites/'; mf=['%smerchant_idle_%02d.png'%(d,i) for i in range(1,5)]; print('merchant_frames= %d'%sum(1 for f in mf if os.path.exists(f) and os.path.exists(f+'.import') and Image.open(f).size==(64,64)))"

# AC-A16 街景整图与俯视门清点（IT-003 第 9 轮场景重做）：scene_street_01.png 960×540 RGBA + 门 4 张 32×64 且配 .import
python -c "from PIL import Image; import os; d='client/Art/Sprites/'; sf=d+'Scenes/scene_street_01.png'; sc=os.path.exists(sf) and os.path.exists(sf+'.import') and Image.open(sf).mode=='RGBA' and Image.open(sf).size==(960,540); df=['%sDoors/door_%s_%s.png'%(d,t,s) for t in ('street','subway') for s in ('closed','open')]; print('scene_ok= %d'%int(sc)); print('door_top_ok= %d'%sum(1 for f in df if os.path.exists(f) and os.path.exists(f+'.import') and Image.open(f).size==(32,64)))"

# AC-A17 街道道具清点（IT-003 第 2 轮场景搭建）：18 个 Props（楼 6 + 车 12）齐全、配 .import、画布符合
python -c "from PIL import Image; import os; d='client/Art/Sprites/Props/'; pm={'prop_street_building_01.png':(72,72),'prop_street_building_02.png':(72,104),'prop_street_building_03.png':(104,72),'prop_street_building_04.png':(72,72),'prop_street_building_05.png':(72,72),'prop_street_building_06.png':(104,104)}; pm.update({('prop_street_car_%02d%s.png'%(i,sfx)):(72,40) for i in range(1,7) for sfx in ('','_left')}); print('props_ok= %d'%sum(1 for k,wh in pm.items() if os.path.exists(d+k) and os.path.exists(d+k+'.import') and Image.open(d+k).size==wh))"

# AC-A18 UI 素材质量（IT-004 S2 设计）：12 张 UI 素材色数 ≤ 10 且属方案 1 十色色板、九宫格 / 三段中段 1 列唯一（九宫格另需 1 行唯一）、填充条列向平坦（fill_xp 每 16 px 段内体列唯一）
python -c "from PIL import Image; d='client/Art/Sprites/UI/'; pal={'#0a0e14','#141b25','#1d2836','#24313f','#4fd6de','#7d95a8','#e3c98f','#e6eef3','#39ff88','#ff3b5c'}; names=['ui_hud_bar_frame','ui_hud_bar_fill_hp','ui_hud_bar_fill_xp','ui_hud_boss_bar_frame','ui_hud_boss_bar_fill','ui_choice_card','ui_choice_badge','ui_shop_panel','ui_shop_row','ui_end_panel','ui_end_banner_victory','ui_end_banner_defeat']; hx=lambda c:'#%02x%02x%02x'%tuple(c[:3]); op=lambda im:[im.getpixel((x,y)) for y in range(im.size[1]) for x in range(im.size[0]) if im.getpixel((x,y))[3]>0]; cs={n:{hx(c) for c in op(Image.open(d+n+'.png'))} for n in names}; nc=lambda im,x0,x1,y0,y1:len({tuple(im.getpixel((x,y)) for y in range(y0,y1+1)) for x in range(x0,x1+1)}); nr=lambda im,x0,x1,y0,y1:len({tuple(im.getpixel((x,y)) for x in range(x0,x1+1)) for y in range(y0,y1+1)}); mid={'ui_hud_bar_frame':(5,115,0,15,0),'ui_end_banner_victory':(8,119,0,31,0),'ui_end_banner_defeat':(8,119,0,31,0),'ui_choice_card':(12,83,12,115,1),'ui_shop_panel':(24,135,24,103,1),'ui_shop_row':(12,115,7,8,1),'ui_end_panel':(16,111,16,55,1),'ui_hud_bar_fill_hp':(0,63,0,7,0),'ui_hud_boss_bar_fill':(0,63,0,7,0)}; mo=sum(1 for n,(x0,x1,y0,y1,r) in mid.items() if nc(Image.open(d+n+'.png'),x0,x1,y0,y1)==1 and (not r or nr(Image.open(d+n+'.png'),x0,x1,y0,y1)==1)); xp=Image.open(d+'ui_hud_bar_fill_xp.png'); seg=all(nc(xp,16*k,16*k+14,0,7)==1 for k in range(4)); print('ui_colors_ok= %d'%sum(1 for n in names if len(cs[n])<=10)); print('ui_palette_ok= %d'%sum(1 for n in names if cs[n]<=pal)); print('ui_mid_ok= %d'%(mo+int(seg))); print('ui_quality= %d'%int(all(len(cs[n])<=10 for n in names) and all(cs[n]<=pal for n in names) and mo==9 and seg))"

# AC-A19 布局同源、墙带碰撞与红绿灯碰撞口径（IT-009 / IT-010，2.3.0）：roguelike-assets.md 含核心逻辑生成、画面与碰撞同源、boss 房铺法、墙带参与碰撞、红绿灯碰撞、版本 2.3.0、总数 476
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); print('assets_ver_230= %d'%int('版本：2.3.0' in t)); print('layout_same_source= %d'%int(('核心逻辑' in t) and ('画面与碰撞同源' in t))); print('boss_room= %d'%int(('room.c1_boss' in t) and ('room.c2_boss' in t))); print('wall_collide= %d'%int(('墙带参与碰撞' in t) and ('[32, 928] × [32, 512]' in t))); print('traffic_light= %d'%int(('红绿灯' in t) and ('TrafficLight' in t) and ('(851, 171, 14, 45)' in t) and ('(773, 441, 14, 44)' in t))); print('total_476_keep= %d'%int('| 476 |' in t))"

# AC-A21 契约·IT-010 画面微调阈值与第 5 组欠账口径（2.3.0 / 4.3.0）：两文档均含四组阈值与第 5 组口径；素材与脚本实现已由 IT-011 落盘
python -c "a=open('art/ART.md',encoding='utf-8').read(); b=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['≥ 0.10','≥ 0.22','≥ 3.0 px','[0.15, 0.25]','[0.10, 0.25]','≥ 12.0','≥ 0.50','≥ 2.0%','< 1.5 倍','≥ 20.0','≥ 25.0','[6.0, 16.0]','≤ 5%','#1d2836','#24313f','[40, 90]','[10%, 40%]','[10, 16]','[90, 130]','≥ 70%','≤ 10%','+ 0.4','− 2','45–55','4.1.0','__pycache__']; print('art_ver_430= %d'%int('版本：4.3.0' in a)); print('assets_ver_230= %d'%int('版本：2.3.0' in b)); print('it010_metrics= %d'%int(all(k in a for k in ks) and all(k in b for k in ks))); print('it010_art_section= %d'%int('4.4 IT-010 画面微调阈值与验收口径' in a)); print('it010_assets_section= %d'%int('12.2 IT-010 画面微调阈值与验收口径' in b)); print('q30_q31_index= %d'%int(('| Q-30 |' in b) and ('| Q-31 |' in b))); print('split_it011= %d'%int(('拆分至 IT-011' in a) and ('拆分至 IT-011' in b)))"

# AC-A22 契约·IT-010 第 6 组车辆改俯视口径（4.3.0 / 2.3.0）：两文档含车辆俯视断言（sym_tb / row_asym / 上下半区行宽比）与不变项，实现路径已定案为路径 A（Qwen 重出 6 型，连续 2 轮不达标停下问用户；B 为备选，本轮不新增例外条款）
python -c "a=open('art/ART.md',encoding='utf-8').read(); b=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['sym_tb','row_asym','≥ 0.90','≤ 0.05','≤ 0.10','car_topdown_ok= 0','IoU = 1.000','#10151d','[6.0, 16.0]','≥ 5','俯视','侧视']; print('car_topdown_doc= %d'%int(all(k in a for k in ks) and all(k in b for k in ks))); print('car_group6_art= %d'%int('第 6 组' in a)); print('car_group6_assets= %d'%int('第 6 组' in b)); print('ac_a22_assets= %d'%int('AC-A22' in b)); print('car_path_a= %d'%int(('路径 A' in a) and ('路径 A' in b) and ('连续 2 轮' in a) and ('连续 2 轮' in b) and ('备选' in a) and ('备选' in b))); print('no_new_exception= %d'%int('本轮不新增例外条款' in a))"

# 色数验收（IT-008 固化）：art/scripts/check_art_colors.py（锚定仓库根、带退出码，只读取文件不写盘）；Player/Enemies/Boss 帧 8–24 色、Doors + weapon_<id>_hand 8–16 色（仅不透明像素）
# 预期输出：color_scope_files= 415、color_checked= 415、color_bad= 0（exit 0）；2026-12-31 实测值
python art/scripts/check_art_colors.py

# 地铁图块噪声 / 深底宽口径（IT-009）：五项亮度 + noise_ok / dark_base_ok 全 1（exit 0）
# 预期输出：floor_ok= 1、wall_ok= 1、decor_ok= 1、neon_ok= 1、brightness_ok= 1、noise_ok= 1、dark_base_ok= 1（2026-12-31 实测）
python art/scripts/check_art_metrics.py

# 新增自动检查（IT-009）：切角 / 门状态色 / 脚底阴影 / 枢轴 / 街景 alpha / 道具锚点与阴影色 / 投影方向，all_ok= 1（exit 0）
# 预期输出：corner_ok= 12、door_semantic_ok= 4、shadow_anim_ok= 408、merchant_shadow_ok= 4、shadow_ok= 412、pivot_ok= 412、scene_alpha_ok= 1、prop_anchor_ok= 18、shadow_dir_ok= 18、all_ok= 1（2026-12-31 实测）
python art/scripts/art_checks.py
```

### 12.2 IT-010 画面微调阈值与验收口径（2.1.0；第 4 / 5 组 IT-011 已落盘 2027-01-01）

- 依据：用户 S0 已拍板的 IT-010「画面微调」四组阈值与第 5 组检查脚本 / 文档欠账；本轮（S2）只落设计文档，不改素材 / 脚本 / 配置；阈值生效以 IT-010 实现轮落盘并由检查脚本断言为准。同表见 `art/ART.md` 4.1.0 §4.4（两处一致）；文档级断言编号为 §12 AC-A21，素材 / 脚本级断言随实现轮落盘到 `art/scripts/art_checks.py` 与 `art/scripts/check_art_metrics.py`（S5 拆版，2027-01-01 用户拍板：第 4 组界面与图标、第 5 组检查脚本与文档欠账**拆分至 IT-011**（IT-010 实施组 1 / 2 / 3 / 6）；组 1 / 2 / 3 / 6 为现行有效口径；第 4 / 5 组已由 **IT-011 于 2027-01-01 落盘**（原「待实现」状态关闭，实测见下表与本节实测行）。
- 度量口径（统一，写死）：

| 指标 | 定义 |
|---|---|
| 亮度 | WCAG 相对亮度 × 255（opaque 像素逐帧均值） |
| 饱和度 | HSV S 均值 |
| 霓虹占比 | max(R,G,B) ≥ 200 的 opaque 像素占比 |
| 霓虹簇 | 8 邻域连通的霓虹像素块（霓虹 = max(R,G,B) ≥ 200 的 opaque 像素）；簇大小 = 块内像素数 |
| 孤立噪点 | 4 邻域内无同色邻像素的 opaque 像素占比 |
| 轮廓 XOR | 两帧 opaque 掩码异或像素数 / 并集像素数 |
| 帧差 | 相邻帧 opaque 并集内，RGBA（含 alpha）逐像素绝对差之和 > 30 的像素数 / 并集像素数（与审计脚本 `.cache/evidence/IT-010/pixel_audit.py` 的 `rgb_diff_frac` 一致；4.1.0 勘误：原「RGB 平均绝对差 / 255」字面与实测口径不符，按实测口径改写，阈值不变） |

- 阈值表（现状 → 新阈值；每条新阈值即验收口径「执行 X，观察到 Y」）：

| 组 | 指标（对象） | 现状（IT-009 实测） | 新阈值（验收口径） |
|---|---|---|---|
| 1a | 412 张角色帧（含商人 4）逐帧亮度均值 | 13 帧 < 墙 24.68（最低 21.71） | 执行 `python art/scripts/art_checks.py`，观察到每帧 ≥ 墙体实测均值 + 0.4（现墙 24.68 → ≥ 25.1）；判定按实测墙均值计算，不再硬编码 |
| 1b | 角色亮度层级 | 商人 59.01 > 主角 49.24 | 执行角色亮度汇总，观察到商人 4 帧均值 ≤ 主角 48 帧均值 − 2；主角均值保持 45–55 |
| 1c | `check_art_metrics.py` 角色层级检查 | 硬编码 `char_min_ref=25.1`，不实测角色 | 执行 `python art/scripts/check_art_metrics.py`，观察到改实测 412 帧最小均值并与实测墙均值比较、打印实测值 |
| 2a | 街道整图 `Scenes/scene_street_01.png` | 亮度 10.16 / 饱和 0.42 / 霓虹 0.5% / 网格差 1.34 倍 | 执行检查脚本，观察到亮度均值 ≥ 12.0；饱和度 ≥ 0.50；霓虹占比 ≥ 2.0%；32 px 网格边界邻接差 / 非边界 < 1.5 倍；alpha 全 255 不变；【IT-012 已落盘（2027-01-01）】街景去散点霓虹（原 2.6% 随机抽样）改确定性连续霓虹灯带 / 招牌；实测霓虹 2.51%、亮度 13.52、饱和度 0.580、孤立霓虹簇（≤ 2 px）= 0（最小簇 4 px）；新增断言 `scene_neon_cluster_ok`（孤立霓虹簇 ≤ 2 px 数量 = 0）并纳入 `all_ok`；固定几何 / 红绿灯碰撞矩形 / 门位字节不变；【IT-013 已落盘（4.3.0 / 2.3.0，2027-01-02）】街景霓虹改「真实街边招牌」风格（店招 / 灯箱 / 窗灯，有形状与疏密节奏、大片暗区留白）；`SCENE_NEON_MIN_PCT ≥ 2.0` 硬门槛取消，改「人工观感确认（未覆盖（待人工看截图））+ 自动不杂乱断言」——执行 `python art/scripts/art_checks.py`，观察到：① 孤立霓虹簇（≤ 2 px）= 0（`scene_neon_cluster_ok= 1` 保留）；② 霓虹簇总数（8 邻域）∈ [12, 80]；③ 单簇大小 ∈ [4, 400] px；④ 霓虹 opaque 占比 ∈ [0.8%, 6.0%]（区间门禁替代原 ≥ 2.0% 下限）；亮度 ≥ 12.0 / 饱和 ≥ 0.50 / 网格比 < 1.5 倍 / alpha 全 255 / 固定几何 / 红绿灯 / 门位断言不变；不得只删 `scene_neon_ok` 不补新断言；实测霓虹占比 0.88%、簇总数 79、单簇 4–400 px、孤立 ≤ 2 px 簇 0、亮度 12.15、饱和 0.580、网格比 1.346、alpha 全 255，`all_ok= 1`（exit 0）；人工观感 `未覆盖（待人工看截图）` |
| 2b | 门 4 张 | 亮度 14.39–17.35；灯条 1.17–2.54%；孤立噪点 5.6–13.7% | 观察到亮度均值 ≥ 所在墙带（street ≥ 20.0、subway ≥ 25.0）；语义状态灯条 opaque 占比 ≥ 5%；孤立噪点 ≤ 5%；32 × 64 / 红绿语义色 / 同框率口径不变；【IT-012 已落盘（2027-01-01）】门 4 张中 closed 2 张不改（字节与基线一致）；门开口恢复 `DOORWAY_OPEN = (17, 46)`（30 行）、`STATUS_CORE_Y` 保持 (18, 52)、同框率门槛 `SAME_MIN` 放宽至 0.840 / 0.840；实测同框率 84.3% / 84.5%、开态亮度 31.44 / 37.14（≥ 20.0 / 25.0）、灯条 5.13% / 5.71%、孤立噪点 0.24% / 0.00%，`door_semantic_ok= 4`、`door_lum_ok= 4`、`door_status_ok= 4`、`door_noise_ok= 4` |
| 2c | 街道道具 18 张 | 本体亮度 4.86–27.73；与街景重合色 1–2 | 观察到本体亮度均值 ∈ [6.0, 16.0]；与街景整图配色重合色数 ≥ 5；阴影色 `#10151d`、阴影方向、本体 bbox(0,0)-(w-9,h-9) 不变；【IT-012 已落盘（2027-01-01）】楼 6 张保持原色（已取消 `align_scene_palette` 5 色映射；映射色交集 0）并按正俯视口径重画；「与街景整图配色重合色数 ≥ 5」仅车 12 张适用（`prop_overlap_ok= 12`，楼 6 张标 `(n/a)`、`prop_metrics_ok= 1`）；本体亮度 ∈ [6.0, 16.0] 仍适用（实测 7.94–12.33）；楼 6 张 `sym_tb` 0.918–1.000、17 色、阴影色 `#10151d` / 阴影方向 / bbox 不变（正俯视语义待人工看截图）；【IT-013 已落盘（4.3.0 / 2.3.0，2027-01-02）】楼 6 张 + 车 12 张（含左向 6 张）去右下硬阴影（改法 A：画布尺寸不变、本体锚点仍左上 `(0, 0)`、右 / 下 8 px 改透明留白、不保留极淡投影）：执行 `python art/scripts/art_checks.py`，观察到 18 张留白区（`x ≥ 本体宽` 或 `y ≥ 本体高`）opaque 像素数 = 0、全图 `#10151d` 像素数 = 0（`shadow_dir_ok` 改「无阴影 / 透明区」口径）；`prop_anchor_ok= 18`（bbox `(0,0)-(w-9,h-9)`）、本体亮度 ∈ [6.0, 16.0]、车 12 张重合色 ≥ 5、车俯视轮廓断言均不变；碰撞 / 布局 / 渲染零改动；实测 18 张留白区 opaque=0、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`prop_overlap_ok= 12`、`car_invariants_ok= 12`、`all_ok= 1`（exit 0）；道具视觉观感 `未覆盖（待人工看截图）` |
| 2d | 地铁 `decor_01/02`、`wall_01` 孤立噪点 | 16.1% / 10.8% / 5.3% | 观察到孤立噪点 ≤ 5%；`floor_01/02` 现 0 / 0.5 不回退；无缝与既有噪声 / 深底门禁不变；【IT-012 已落盘（2027-01-01）】地铁图块 5 张已按正俯视口径重画：孤立噪点 0.00–1.39%（≤ 5%）、8–9 色（8–24）、32 × 32、无缝、深底 / 噪声门禁全过（`tile_noise_ok= 5`、`tile_colors_ok= 5`、`tile_metrics_ok= 1`）；小蓝点来源为街景 `scene_street_01.png` 散点霓虹，已按设计闸门选项 A 改连续霓虹（见 2a / `scene_neon_cluster_ok`） |
| 3a | 主角 8 向朝向 | 相邻方向轮廓 XOR 最小 0.064；NE↔翻转 NW 差 0.148 | 观察到主角相邻方向轮廓 XOR 最小 ≥ 0.10；镜像差 ≥ 0.22（其余角色镜向差不得低于现值） |
| 3b | 跨方向质心极差 | `enemy_b` 2.46；其余 3.7–5.5 | 观察到各角色 ≥ 3.0 px |
| 3c | 待机相邻帧差 | 0.118–0.243 | 观察到各角色 ∈ [0.15, 0.25] |
| 3d | 商人 4 帧循环（4 段） | 0.055 / 0.116 / 0.246 / 0.338 | 观察到每段 ∈ [0.10, 0.25] 且 max/min < 2.0 |
| 3e | 脚底阴影 / 枢轴 | 通过 | 不变（412 帧全过） |
| 4a | `ui_choice_card.png`、`ui_shop_row.png` 面底色 | 86–91% `#24313f` | 【IT-011 已落盘（2027-01-01）】观察到 `#1d2836` 占 opaque ≥ 70%，`#24313f` ≤ 10%；十色色板 / 1 px 切角 / 中段唯一不变；实测 `ui_choice_card` 88.8% / `ui_shop_row` 94.3%（`#24313f` 均 0.0%），`ui_face_ok= 2`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`corner_ok= 12` |
| 4b | 13 张图标（skill 10 + buff 3） | 亮度 17.1–166.8；霓虹 0–80.2% | 【IT-011 已落盘（2027-01-01）】观察到亮度均值 ∈ [40, 90]；霓虹占比 ∈ [10%, 40%]；8–24 色数、安全边 ≥ 2 px 不变；实测 13 张全达标（改动 9 张亮度 42.93–68.26、霓虹 12.5–37.0%；4 张原已达标字节未变），`icon_lum_ok= 13`、`icon_neon_ok= 13`、`icon_safe_ok= 13`、`icon_colors_ok= 13`；【IT-012 已落盘（2027-01-01）】图标 13 张 PNG 不改（md5 与基线一致；仍透明底、二值 alpha、安全边 ≥ 2 px、8–24 色，上述阈值不变）；图标框底改在渲染层——`client/main.gd` 两处图标框填 `#1d2836`（常量 `UI_COLOR_FACE`），`ui_face_ok= 2`、`icon_lum_ok= 13`、`icon_neon_ok= 13`、`icon_safe_ok= 13`、`icon_colors_ok= 13` |
| 4c | `weapon_smg_hand.png` | 亮度 37.39；opaque 58 | 【IT-011 已落盘（2027-01-01）】观察到亮度均值 ∈ [10, 16]；opaque 像素数 ∈ [90, 130]（另两把 109）；握把块、枪口 (14, 8)、青系主色不变；实测亮度 13.77、opaque 109、色数 8，`weapon_smg_lum_ok= 1`、`weapon_smg_opaque_ok= 1`、`hand_anchor_ok= 3`；【IT-012 已落盘（2027-01-01）】`weapon_smg_hand.png` 已重做：枪身更粗壮、弹匣 / 枪管特征更明显（一眼认出是冲锋枪）、补与手枪 / 霰弹枪一致的色板与 1 px 描边 / 高光层（含 `#0090a8` 外晕）；锁定值不变（握把块 x4–5 / y8..11、枪口 (14, 8)、opaque ∈ [90, 130]、亮度 ∈ [10, 16]、色数 8–16、`cyan_px > 0`、安全边 1 px）；实测 opaque 100 / 亮度 15.43 / 色数 9 / `cyan_px= 14` / 含 `#0090a8`，`weapon_smg_lum_ok= 1`、`weapon_smg_opaque_ok= 1`、`hand_anchor_ok= 3`（另两把字节未变） |
| 5 | 检查脚本与文档欠账 | 多规格只写文档无自动断言 | 【IT-011 已落盘（2027-01-01）】① `art_checks.py` 增收：UI 十色色板与中段唯一、手部武器握把 / 枪口、门强调色、图标安全边 ≥ 2 px、商人 / 道具 / 图块 8–24 色、角色亮度实测（第 1 组）、道具锚点收紧为 `== 0`、`anim_total` 固定 408（48 / 216 / 144）、3a / 3b / 3c / 3d 四项、2a / 2b / 2c / 2d 与 4a / 4b / 4c 对应指标；② 三个检查脚本输出头版本文档号由 3.7.0 改 4.1.0；③ `.gitignore` 增 `__pycache__/` 与 `*.pyc`；④ `roguelike-assets.md` §13 补 Q-30 / Q-31 索引行，修正 `--selfcheck` 说法（按实测：12 个现行脚本中 3 个已实现（`art_postprocess.py` / `draw_actors.py` / `draw_merchant.py`）、9 个未实现；`build_doors_qwen.py` / `build_scene_street_qwen.py` docstring 不实说法已于 S4-B 删除，传 `--selfcheck` 退出码 2），已随本组于 IT-011 关闭（2027-01-01）；落盘实测（IT-011）：`art_checks.py` 65 个锁定字段、`all_ok= 1`（exit 0）、`prop_anchor_ok= 18`（严格 bbox `== 0`）、`anim_total= 408`（48 / 216 / 144）、三脚本输出头 4.1.0、`.gitignore` 增 `__pycache__/` 与 `*.pyc` |

- 第 5 组欠账实测（**IT-011 已落盘**，2027-01-01）：
  1. 执行 `python art/scripts/art_checks.py`，观察到新增断言全通过且既有 `all_ok= 1` 不回退，退出码 0（输出字段名由 IT-011 契约 §1.3 锁定，判定以实测值满足阈值为准）；第 1 组角色亮度由 `check_art_metrics.py` 实测（1c）与 `art_checks.py`（1a）共同断言。
  2. 执行 `python art/scripts/check_art_metrics.py`、`python art/scripts/check_art_colors.py`、`python art/scripts/art_checks.py`，观察到三个脚本输出头版本文档号为 4.1.0（由 `art/ART.md 3.7.0` 改）。
  3. 执行 `git check-ignore art/scripts/__pycache__/` 有输出（`.gitignore` 已增 `__pycache__/` 与 `*.pyc`），且 `git status --short` 不再列出 `art/scripts/__pycache__/`。
  4. 执行 `python -c "..."`（AC-A21 命令），观察到 `it010_metrics= 1`、`it010_art_section= 1`、`it010_assets_section= 1`、`q30_q31_index= 1`、`split_it011= 1`（本轮已落地）。
- 不变项：脚底阴影 / 枢轴（3e，412 帧全过）、门 32 × 64 与红绿语义色及同框率（2b）、道具本体 bbox(0,0)-(w-9,h-9) 与本体亮度 / 重合色（2c；4.3.0 IT-013 起原「阴影色 `#10151d` / 阴影方向」作废，改「右 / 下 8 px 透明留白」口径）、地铁无缝与既有噪声 / 深底门禁（2d）、街景 alpha 全 255（2a）、UI 十色色板 / 1 px 切角 / 中段唯一（4a）、图标 8–24 色与安全边 ≥ 2 px（4b）、手部武器握把块 / 枪口 `(14, 8)` / 青系主色（4c）、`anim_total` 408（48 / 216 / 144）（4a / 4b / 4c 属第 4 组，IT-011 已落盘）；不得因微调被破坏。
- 第 6 组（车辆 12 张改俯视，用户追加反馈，2.1.0 内续做，设计口径，待落盘；参考 `art/ART.md` 4.1.0 §4.4 第 6 组，两处一致）：

| 组 | 指标（对象） | 现状（IT-010 S2 核查） | 新阈值（验收口径） |
|---|---|---|---|
| 6a | 车辆 12 张（`prop_street_car_01..06` 右向 + `_left`）本体轮廓俯视断言 | 现状侧视：`sym_tb` 0.555–0.781、`row_asym` 0.056–0.389、上下半区平均行宽比 0.58–0.93（程序化俯视参考 1.000 / 0.000 / 1.00） | 执行 `python art/scripts/art_checks.py`，观察到 12 张车本体轮廓上下对称度 `sym_tb` ≥ 0.90、行宽上下不对称度 `row_asym` ≤ 0.05、上下半区平均行宽比偏差 ≤ 0.10（上 / 下 − 1 的绝对值 ≤ 0.10）；失败路径：任一车不达标记 `car_topdown_ok= 0` 且退出码非 0，修正重出后重跑观察到 `car_topdown_ok= 1`、exit 0 |
| 6b | 车辆俯视语义 | 现为侧视（可见车轮侧面 / 车身侧面） | 90° 正上方俯视：可见车顶、前后挡风玻璃、车头朝向（车头朝右，左向 = 水平镜像）；禁止侧视图（可见车轮侧面、车身侧面 / 车窗侧面），车轮不入画或仅贴边 1 px |
| 6c | 车辆不变项 | 通过 | 画布 72 × 40、本体 64 × 32（bbox `(0,0)-(63,31)`）、阴影色 `#10151d` 与右下投影（车 +4/+4、悬浮车 +5/+6）、左向与右向本体水平镜像 IoU = 1.000、与街景配色重合色数 ≥ 5、本体亮度均值 ∈ [6.0, 16.0]（与 2c 同阈值，重出后一并复核）不变 |

- 第 6 组断言落盘位置：§12 AC-A22（文档级，本轮已落地）；素材级断言随 IT-010 实现轮落盘到 `art/scripts/art_checks.py`（并入第 5 组①增项，失败记 `car_topdown_ok= 0`、退出码非 0）；判定以脚本打印的实测值满足阈值为准，输出字段名由实现轮确定。
- 第 6 组实现路径已定案（S2 设计闸门 2027-01-01 用户拍板，记录 `.cache/iterations/IT-010-s2-answers.md`）：**路径 A = Qwen-Image 2512 重出 6 型**（保持 `art/ART.md` §6.1 全素材 Qwen 出图口径；旧 24 张 raw `sym_tb` ≤ 0.735 不可复用，须新出 raw）；流程：启本机出图服务（127.0.0.1:8188）→ 6 型 × 4 seed = 24 张 raw（约 8–10 分钟）→ 按对称度（6a 阈值）自动筛俯视候选 → `build_props_street_qwen.py --selection` 同名覆盖 12 张 → `godot --headless --path client --import` → 三个检查脚本 + 第 6a 组断言 → 更新选择台账与证据；**连续 2 轮无达标候选则停下交用户定**；**路径 B（程序化几何重画，复用历史脚本 `draw_scene_props.py`）为备选、本轮不启用**，本轮不新增例外条款（`art/ART.md` §6.1 / §7 #23 不变）；重出后一并复核 2c 亮度 / 配色重合阈值。核查证据：`.delegations/research/IT-010-orient-audit.md`。
- IT-012 画面微调（2.2.1 / `art/ART.md` 4.2.1，IT-012 已落盘 2027-01-01；用户 2027-01-01 拍板记录 `.cache/iterations/IT-012-s2-answers.md`）：本次范围 = 2b 门开口恢复宽（`DOORWAY_OPEN = (17, 46)`）、2c 楼 6 张保持原色并按正俯视重画（取消楼重合色断言）、2d 地铁图块 5 张正俯视重画（去小蓝点待闸门定）、4b 图标框底渲染层改 `#1d2836`、4c `weapon_smg_hand.png` 重做；通过不改 = 界面底板 2 张、门 4 张中 closed 2 张（Q-33）、街景换色（Q-36，已按设计闸门选项 A 改连续霓虹：霓虹 2.51% / 亮度 13.52 / 饱和 0.580 / 孤立霓虹簇 ≤2 px = 0）；断言 / 阈值口径与 `art/ART.md` 4.2.1 §4.4 同表（两处一致）；设计闸门拍板：① 小蓝点按选项 A 改街景连续霓虹；② 楼 / 地铁正俯视重画按选项 A 走 Qwen-Image 2512 出图 + 像素指标筛候选（楼 6 张 2 轮 48 张 raw、地铁 5 张 2 轮 40 张 raw，均筛出 6/6、5/5 达标候选）；详见 `.cache/design-board/2027-01-01-it-012-review.md`；证据 `docs/evidence/art/IT-012-b1.md`。
- IT-013 画面微调（2.3.0 / `art/ART.md` 4.3.0，IT-013 已落盘（2027-01-02）；用户 2027-01-01 拍板记录 `.cache/iterations/IT-013-s0.md`）：范围 = 2a 街景霓虹改「真实街边招牌」风格并取消 `SCENE_NEON_MIN_PCT ≥ 2.0` 硬门槛（改人工观感确认 + 自动不杂乱断言）、2c 楼 6 张 + 车 12 张（含左向 6 张）去右下硬阴影（改法 A：画布不变、阴影区透明留白，不保留极淡投影，碰撞 / 布局 / 渲染零改动，`prop_anchor_ok` 不变）；断言 / 阈值口径与 `art/ART.md` 4.3.0 §4.4 同表（两处一致）；S4 已落盘素材与脚本（实测：街景霓虹 0.88% / 簇 79 / 亮度 12.15 / 饱和 0.580 / 网格比 1.346；18 张道具留白区 opaque=0、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`car_invariants_ok= 12`、`png_files= 476`、`all_ok= 1` exit 0；三脚本 exit 0；autoplay 两次一致；录帧 20 帧 1152×648）；人工观感 `未覆盖（待人工看截图）`；确认板 `.cache/design-board/2027-01-01-it-013-street-neon.md`；证据 `.cache/evidence/IT-013/s4-a.md` / `s4-b.md` / `s4-c.md`。

## 13. 待确认

| # | 待确认项 | 说明 | 当前处置 | 需谁拍板 |
|---|---|---|---|---|
| Q-1 | pixel-art-xl 授权无法确认，已停用并替换（已关闭） | 原像素霓虹风出图依赖 SDXL 像素 LoRA `pixel-art-xl.safetensors`；授权无法确认（HF 模型卡 `creativeml-openrail-m` 与同作者 Civitai 页面权限禁商用 / 需署名 / 禁合并两渠道条款冲突，且无书面澄清）；来源：https://huggingface.co/nerijs/pixel-art-xl 、https://civitai.com/models/120096/pixel-art-xl 。IT-008（2026-12-31 用户拍板）停用该 LoRA，换 `Qwen/Qwen-Image-2512`（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）重出 19 张现行素材（技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3），见 `art/ART.md` 3.7.0 §6.1 | 已停用并替换（IT-008，2026-12-31）；19 张重出验收见 S4 证据 | 本人 / 合规（已拍板） |
| Q-2 | 像素化 / 图块无缝 / 界面切图脚本与引擎导入命令（已落地） | `art-pipeline/scripts/` 已补齐 05-screen / 06-pixelize / 07-tile-seamless / 08-ui-build（配合 00–04、99），v3 工作流 `txt2img-sdxl-v3.json` 已落地；`godot --headless --path client --import` 已生成 24 个新 `.png.import`（`missing_import= 0`） | 2026-12-29 已完成并验收（05–08 脚本 + v3 工作流 + Godot 导入） | 本人 |
| Q-3 | 装饰图块视角偏差（4 张：`tile_street_decor_01`、`tile_street_decor_02`、`tile_subway_decor_01`、`tile_subway_decor_02`） | 4 张装饰图块（`client/Art/Sprites/Tiles/tile_street_decor_01/02.png`、`tile_subway_decor_01/02.png`）为正面 / 俯视混合，与俯视（正上方 90°）口径不符；2026-12-29 用户裁定下一轮重出 | IT-002 已纳入并完成：按俯视（正上方 90°）口径同名同路径重出（程序化 PIL `art/scripts/draw_tiles_decor.py`，32 × 32，8–24 色，`art/ART.md` §4.3），2026-12-29 S4 已落盘并验收通过（`canvas_bad= 0`、`color_bad= 0`）；已关闭 | 本人 |
| Q-4 | Boss 8 向动画帧本轮无运行时消费者 | Boss 程序（`boss` 房 / Boss 行为 / 配置与 schema 落盘）属 IT-001 遗留，IT-002 不实现；Boss 8 向动画帧 144 张与旧固定名兼容别名 2 张按契约出图，本轮无法实机验证，验收仅到素材级（§12 AC-A5 / AC-A9 / AC-A11 / AC-A12） | 素材按契约落盘，运行时接入随 Boss 程序后续轮次 | 本人 |
| Q-5 | 旧固定名兼容别名处置（已关闭） | 7 张旧固定名中 6 张（`player_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）为兼容别名；`merchant_idle_01.png` 为商人 idle 动画第 1 帧（非别名） | 已关闭（IT-008，2026-12-31）：6 张兼容别名及 `.png.import` 已删除，`client/main.gd` 回退常量与分支移除（缺帧走纯色圆形占位）；`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧；素材总数 482 → 476 | 本人 |
| Q-6 | Boss 血条无真实运行时消费者 | Boss 程序（`boss` 房 / 行为 / 配置）属 IT-001 遗留，IT-003 不实现；血条显示规则（存活敌人中首个 `EnemyId` 以 `enemy.boss_` 开头者）无法在真实 run 触发，验收以桩数据 / 编辑截图验证（§9.4 UI-AC4） | S4 已按 §9.3.2.1 规格实现（2026-12-29）；桩数据验证；真实运行时随 Boss 程序后续轮次 | 本人 |
| Q-7 | XP 分段条按比例裁切观感（已解决） | 旧问题：`ui_hud_bar_fill_xp` 为 4 段非等距分隔条（暗分隔 x≈7/19/28/52），按比例裁宽并拉伸到内腔宽后分隔线变宽（约 3.5×）、裁切点可能落在分隔线附近 | 2026-12-30 IT-004 S2 方案 1 已解决：`ui_hud_bar_fill_xp` 改 4 个等宽 16 px 段（1 px 暗分隔，段内列向平坦），目标内腔 `(21, 44, 223, 7)` 按 16 px 段 1:1 平铺、按整段数裁切（裁切只落段间），不再拉伸分隔列（§9.3.2）；S4 已落盘（2026-12-30）：`ui_hud_bar_fill_xp` 重出为 4 个等宽 16 px 段（AC-A18 实测 `ui_mid_ok= 10`、`ui_quality= 1`，证据 `.cache/evidence/IT-004/acceptance-assets.txt`）；观感复核归 S6 QA 视觉录帧（§9.4 UI-AC5） | 本人 |
| Q-8 | 门嵌墙口径（已拍板） | 门贴图画布中心对齐 `exit + (4, 0)`（代码右移 4 px），可见门框 x 约 876..932、右缘嵌入右墙 4 px；进入判定仍 RG-4（`doorRadius` 32）不变；门贴图为四边闭合方环、无西侧缺口，本轮不改贴图，以「门框右缘嵌入右墙 + 门洞朝西（朝房间内）」位置口径表达 | 2026-12-29 用户 S2 拍板（代码右移 4 px），S4 已按规格实现（2026-12-29）；贴图形态如需缺口另开任务；2026-12-30 第 9 轮场景重做：门重做为 32 × 64 俯视 T1 双开滑门，绘制位置改为 `x = exit.x + 28`、`y = exit.y - 32`（占满右墙带 928–959），旧 `exit + (4, 0)` 口径作废，RG-4 判定不变（见 Q-11） | 本人 |
| Q-9 | 白闪 body 蒙版为近似实现（S5 F-01） | 白闪叠层 body 蒙版为「形态学 + 颜色」近似启发式，与 3.1.0「仅覆盖 body 像素 / 排除 2 圈发光环 / 保留 1 px 外轮廓」有可测偏差：发光环误覆 0.2–7.8% opaque（峰值 `enemy_a_hit_ne_01` 107 px = 7.75%）、body 漏覆 0.8–9.3% body（峰值 `enemy_b_hit_ne_01` 99 px = 9.3%）、Boss 腐蚀深度曾为 e4（比常规敌人多剥 1 px）、body 最外 1 px 外轮廓被覆盖；数值判据（阴影 0 覆盖、蒙版面积 57–77%、对比度 ≥ 5.8）达标 | 2026-12-29 用户裁定「接受近似，修正口径与注释」：已按近似 body 蒙版（含误差范围）口径修订 `art/ART.md` 3.2.0 §2.7 与 `docs/design/enemy-hurt.md` 0.5.1（发光环误覆 ≤8% opaque、body 漏覆 ≤10% body、阴影 0 覆盖、蒙版面积 57–77%、对比度 ≥ 5.8、α 0.35；Boss 与常规敌人腐蚀深度统一 1 圈 e3）；代码注释与 `main.gd` e3 统一由 S6 返工实现轮次修正 | 本人 |
| Q-10 | S6 用户视觉反馈返工待复看确认（可选登记） | 用户 2026-12-29 看 S6 截图后提出 4 点：背景需赛博街道（车 / 建筑）、buff 图标太小、商店界面文字与武器间大横条样式、商人需动画；本轮按 3.2.0 / 0.7.0 设计口径返工（street 5 张 tile 重出 + 街道道具 3 张、buff 点显示 64×64、`ui_shop_row` 新样式 + 商品行 300 × 16、商人 4 帧 idle），素材已落盘（S4 返工，2026-12-29）、代码待接入 | S4 返工已落盘（2026-12-29）：素材 466 张已落盘（6 张新增 + street 5 张 tile 与 `ui_shop_row` 重出）、AC-A1~A15 全 PASS；代码接入与实机后由 S6 复看确认 | 本人 |
| Q-11 | 背景 / 门 / 街车重做（第 9 轮概念定稿） | 用户 2026-12-30 确认背景风格定稿：**A 简洁夜城** + 6 座俯视楼 + 6 种俯视车 + S 弯街道 + 俯视红绿灯 + 立体底商墙带 + **T1 双开滑门（俯视、贴右墙带）**；要求「废弃现在的背景、门和街道上的车（重做）」：street 改单张场景整图 `Scenes/scene_street_01.png`（960 × 540、RGBA alpha 全 255，`art/scripts/draw_scene_street.py`）、门 4 张重做为 32 × 64 俯视 T1 双开滑门（位置 `x = exit.x + 28`、`y = exit.y - 32`）、street 旧 5 张 `tile_street_*` 与 `Props/prop_street_*` 3 张废止（历史保留、不再渲染、仍计入总数）；subway 5 张不变；总数 466 → 467 | 设计口径已写入 `art/ART.md` 3.3.0 与本契约 0.8.0（§8.3 / §8.5 / §12 AC-A16）；S4 已落盘（2026-12-30，场景搭建）：素材 467 张已落盘（`scene_street_01.png` + 4 张 32 × 64 俯视门）、AC-A1~A16 全 PASS（`scene_ok= 1`、`door_top_ok= 4`、`png_files= 467`、`canvas_bad= 0`）；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`；代码接入与实机后由 S6 复看确认；2026-12-30 第 2 轮场景搭建（见 Q-12）：street 整图改为不含楼 / 车的基础街景 + 18 个独立楼 / 车道具（每房间按 `RoomId` 随机布局），旧「6 楼 / 6 车烘焙进整图」口径作废 | 本人 |
| Q-12 | S6 复看反馈：楼 / 车每房间随机位置 + 人物影子调整（2026-12-30） | 用户 2026-12-30 看场景搭建截图反馈：「场景效果不错；希望每个场景中车的位置和建筑的位置都是随机的；人的影子有点突兀（需要调整）。」：street 整图拆为**基础街景** `Scenes/scene_street_01.png`（移除 6 楼 / 6 车，门位留墙带）+ **18 个独立楼 / 车道具**（楼 6 + 车 12，每房间按 `RoomId` 确定性伪随机布局：楼 6 座 6 型各 1、x ∈ [40, 876]、顶部 y ∈ [44, 64]、间距 ≥ 12 px、底边 + 阴影 ≤ 195；车 6 辆 6 型、x ∈ [72, 720]、y ∈ 208..420、避让斑马线 x 788..852 / 停止线 / 红绿灯 / 门区 x ≥ 740、朝向随机左 / 右）；人物脚底阴影改外圈 `#161d2b` / 内芯 `#10151d`，64 帧 `(20,48)-(43,54)`、Boss `(40,96)-(87,110)`（408 帧重出）；玩家接触半径提示圆填充透明度 0.25 → 0.10；素材总数 467 → 482 | 设计口径已写入 `art/ART.md` 3.4.0 与本契约 0.9.0（§8.4 / §8.5 / §12 AC-A17）；S4 已落盘（场景第 2 轮，2026-12-30）：素材 482 张已落盘（18 个独立楼 / 车道具 + 基础街景）、AC-A1~A17 全 PASS（`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`、`png_files= 482`、`canvas_bad= 0`）；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`；代码接入与实机后由 S6 复看确认 | 本人 |
| Q-13 | 白闪近似蒙版面积包络收尾裁到 body（S6 R-11 / S5 F-1） | `client/main.gd` 白闪面积包络收尾（>77% 时按行序裁 glow 色蒙版像素）在 9 帧 `enemy_boss_c1` 实际裁掉 **335 px** 内部 body 像素（颜色 `#5c268c` / `#9d4edd`，与 Boss 本体同色；因 e3 已剔除全部发光环像素，蒙版内发光色即 body）；裁后数值均在容差内：body 漏覆 1.22–2.44%（max 2.44% ≤10%）、阴影 0 覆盖、蒙版面积 60.10–77.00%、发光环误覆 ≤7.94%、对比度 5.831 均达标 | 用户 2026-12-30 裁定：接受该偏差并登记（保留面积包络收尾 clamp；QA 改判通过后进入 S7）；处置：保留 clamp；Boss 程序后续迭代可复核 | 本人 |
| Q-14 | 字体许可登记（Fusion Pixel 12px Proportional zh_hans） | 字体名：Fusion Pixel 12px Proportional zh_hans（开源像素中文字体）；版本：2026.11.10（GitHub Release tag，资产包 `fusion-pixel-font-12px-proportional-ttf-v2026.11.10.zip`）；来源 URL：https://github.com/TakWolf/fusion-pixel-font ；许可：字体 OFL-1.1（上游 `LICENSE-OFL`）、构建程序 MIT（上游 `LICENSE-MIT`）；OFL-1.1 文本随附路径：`client/Fonts/LICENSE-OFL.txt`（MIT 文本 `client/Fonts/LICENSE-MIT.txt`）；字体文件路径：`client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf` | 2026-12-30 用户拍板引入开源像素中文字体（OFL-1.1 / MIT，许可文本随附）；S2 登记，S4 已落盘（2026-12-30）：`client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf`（7316996 字节）+ `LICENSE-OFL.txt`（含 `SIL OPEN FONT LICENSE`）+ `LICENSE-MIT.txt`（含 `MIT`）齐全，Godot 导入新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`；`client/main.gd` 以 `FontFile` 加载（`antialiasing = NONE`） | 本人 |
| Q-15 | 切角口径与 AC-A18 未检切角（S5 F-01） | 原口径写 12 张界面素材均四角 1 px 切角透明，实测 9 张框体类切角、3 张填充条（`ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill`）全不透明（AC-A18 要求填充条整宽列向平坦，与切角互斥）；AC-A18 命令只断言色数 / 色板 / 中段 / 填充列平坦，未检四角切角 | 已按 F-01 修订口径并登记：§9.2 新风格 / 质量口径补「9 张框体类四角 1 px 切角 + 3 张填充条全不透明」例外；`art/ART.md` 3.5.0 §3.1 / §6.2 / §7 #22 同步、质量断言第 4 条注明该例外；AC-A18 命令未改（不检切角）；IT-011 已关闭（2027-01-01）：`art_checks.py` 实测 `corner_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_face_ok= 2`（`ui_choice_card` `#1d2836` 88.8% / `ui_shop_row` 94.3%，`#24313f` 均 0.0%）；三检查脚本 exit 0 | 本人 |

| Q-16 | S6 返工视觉反馈：街景红绿灯无碰撞（2026-12-31） | 用户 2026-12-31 反馈「红绿灯没有碰撞，需要加上」：`scene_street_01.png` 烘焙的 2 个俯视红绿灯原为固定场景物，无碰撞障碍；本轮纳入核心障碍碰撞层（§8.5 红绿灯碰撞：北侧绿灯 `(851, 171, 14, 45)`、南侧红灯 `(773, 441, 14, 44)`、`kind` = `TrafficLight`、障碍固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯，street 18 项 / subway 4 项；不新增 / 不重改素材，总数仍 482） | 设计口径已写入本契约 1.0.2、`art/ART.md` 3.6.1 与 `roguelike-core.md` 0.3.8（§4.11 / §6.5 / §8）；Core / 测试 / 表现层实现归后续程序任务 | 本人 |

| Q-17 | IT-009 新素材人工视觉复看（待复看） | 455 张 Qwen 出图 + 后处理素材（含 408 帧角色重调、地铁图块降噪、街道整图 / 道具、门 / 手部 / 界面）自动检查全过，但像素观感 / 角色辨识度等视觉项未人工确认 | 待 S6 实机录帧后由用户看截图确认；未覆盖项标「未覆盖（待人工看截图）」 | 本人 |
| Q-18 | `check_art_metrics.py` / `art_checks.py` 输出头仍标注 `art/ART.md 3.7.0`（遗留） | 两份检查脚本打印头注释仍为「ART.md 3.7.0」，与 4.0.0 文档版本不一致（本批文档任务不改脚本逻辑） | IT-011 已关闭（2027-01-01）：三个检查脚本输出头版本文档号已由 3.7.0 改 4.1.0（`Select-String` 命中 `art_checks.py` / `check_art_metrics.py` / `check_art_colors.py`），三脚本 exit 0 | 本人 |
| Q-19 | `art/scripts/__pycache__/` 未被 `.gitignore` 覆盖（R-1，P2） | `art/scripts/` 下 Python 运行缓存目录 `__pycache__/` 未被 `.gitignore` 忽略；本轮提交按显式清单排除 | IT-011 已关闭（2027-01-01）：`.gitignore` 增 `__pycache__/` 与 `*.pyc`；`git check-ignore art/scripts/__pycache__/` 与 `.../foo.pyc` 均有输出；`git status --short` 不再列出该目录 | 本人 |
| Q-20 | 3 张界面填充条字节与旧文件相同（R-2，P2） | `ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill` 按规格锁定行剖面，由 `art/scripts/build_ui_qwen.py:95-108` 硬编码覆盖，Qwen 底图未参与，字节与旧文件相同；故本轮实际变更 452 张（455 张清单含 3 张字节相同） | 登记口径，不阻塞收口；验收清单与 diff 口径按「452 张实际变更 + 3 张字节相同」记录 | 本人 |
| Q-21 | IT-009 人工视觉确认未覆盖（Q-17 续） | 自动检查（`check_art_metrics` / `art_checks` / `check_art_colors` / `run_acceptance`）与录帧断言全过，但新画风素材的观感 / 角色辨识度未经人工确认 | 待人工看 `client/Art/Sprites/` 新素材与 `.cache/shots/IT-009/` 后确认；不阻塞收口、阻塞发布 | 本人 |
| Q-22 | IT-009 P3 遗留（4 项） | ① 脚本输出头仍写 `art/ART.md 3.7.0`（含 `check_art_colors.py`）；② `--selfcheck` 文档用法未统一：按 S4-B 后实测，12 个现行脚本中 3 个已实现（`art_postprocess.py` / `draw_actors.py` / `draw_merchant.py`）、9 个未实现（`build_doors_qwen.py` / `build_scene_street_qwen.py` docstring 的不实 `--selfcheck` 说法已于 S4-B 删除，请求 `--selfcheck` argparse 退出码 2）；③ 历史 `draw_scene_street.py` 仍被街景重建脚本依赖；④ 锚点断言 `<8 px` 偏弱 | IT-011 已关闭 ①②④（2027-01-01）：① 三脚本输出头 4.1.0（exit 0）；② `--selfcheck` 口径按实测：12 个现行脚本 = 6 个 `build_*_qwen.py`（`build_doors_qwen.py` / `build_props_street_qwen.py` / `build_scene_street_qwen.py` / `build_tiles_subway_qwen.py` / `build_ui_qwen.py` / `build_weapon_hands_qwen.py`）+ `art_postprocess.py` + `draw_actors.py` + `draw_merchant.py` + 3 个检查脚本（`art_checks.py` / `check_art_metrics.py` / `check_art_colors.py`），其中 3 个已实现（`art_postprocess.py` / `draw_actors.py` / `draw_merchant.py`）、9 个未实现（IT-011 新增 `tweak_icons.py` 另计，无 `--selfcheck`）；④ 锚点断言已收紧为 `== 0`（`art_checks.py` 实测 `prop_anchor_ok= 18`）；③ 历史脚本依赖继续登记（`draw_scene_street.py` 仍被街景重建脚本依赖） | 本人 |
| Q-30 | IT-008 视觉项未人工确认（索引，见 `docs/design/roguelike-core.md` §13 Q-30） | 本契约 §13 无独立条目，以 `roguelike-core.md` §13 Q-30 为准：IT-008 19 张重出素材与 `.cache/shots/IT-008/` 视觉录帧未人工确认 | 索引行；IT-010 立项方向即用户人工视觉复看与微调，仍待用户看截图确认（不阻塞收口、阻塞发布）；AI 侧仅能以像素统计作代理指标（§12.2）；2027-01-01 用户拍板：图标 13 张底色需调整（图标本身透明底不变，渲染层图标框底改 `#1d2836`）、界面 2 张面底色通过关闭、冲锋枪手部图需重做（口径见 `art/ART.md` 4.2.1 §4.4）；IT-012 已落盘关闭（2027-01-01，附实测）：图标 13 张 PNG 零改动（md5 与基线一致）、图标框底 `#1d2836`（`client/main.gd` 两处，常量 `UI_COLOR_FACE`，`ui_face_ok= 2`）、界面底板 2 张不改（md5 一致）、`weapon_smg_hand.png` 重做实测 opaque 100 / 亮度 15.43 / 色数 9 / `cyan_px= 14` / 含 `#0090a8`（`weapon_smg_lum_ok= 1`、`weapon_smg_opaque_ok= 1`、`hand_anchor_ok= 3`）；人工视觉（新造型观感）未覆盖（待人工看截图） | 本人 |
| Q-31 | 地铁图块噪声与霓虹占比偏高（已关闭，索引，见 `docs/design/roguelike-core.md` §13 Q-31） | 本契约 §13 无独立条目，以 `roguelike-core.md` §13 Q-31 为准：原 `floor_01/02`、`wall_01` 霓虹占比偏高（硬门禁已过），IT-009 起 subway 5 张图块改 Qwen-Image 2512 重出 + 降噪验收 T3 / T4 / T5 / T6-B 已处置 | 索引行（已关闭，IT-009 处置）；IT-010 第 2d 组对 `decor_01/02`、`wall_01` 增设孤立噪点 ≤ 5%（§12.2） | 本人 |
| Q-32 | 楼 6 张疑似轻微透视 / 斜俯视（待人工确认，IT-010 S2） | 证据 `.delegations/research/IT-010-orient-audit.md` §3：`prop_street_building_02` `sym_tb` 0.736 / `row_asym` 0.25、`prop_street_building_03` 0.617 / 0.367（上窄下宽），其余 4 张 `sym_tb` 0.889–0.918；像素仅给出轮廓上下不对称，无侧视直证（置信度：02/03 低–中、其余 4 张低） | 登记待人工确认（用户 / 策划看素材或录帧）；确认后再定是否纳入阈值；口径注记（S5 F-04）：本行仅登记待人工确认，楼 `prop_street_building_01/02` 的字节变化仅来自组 2 的亮度 / 配色口径（色映射），非视角重绘；2027-01-01 用户拍板需修改（口径见 `art/ART.md` 4.2.1 §4.4）；IT-012 已落盘关闭（2027-01-01，附实测）：6 张已按正俯视口径重画并保持原色（取消 5 色映射，映射色 `#112136` / `#16293f` / `#1c354b` / `#1c3b50` / `#2e394e` 交集 0；`sym_tb` 0.918–1.000、`row_asym` 0.000–0.046、`half_dev` 0.000–0.039、亮度 7.94–12.33、17 色、画布 / 阴影 / bbox 不变；`building_topdown_ok= 6`）；正俯视语义 AI 未看图，待人工看截图 | 本人 |
| Q-33 | 门 4 张俯视观感（待人工确认，IT-010 S2） | 证据 `.delegations/research/IT-010-orient-audit.md` §3：门结构由 `art/scripts/build_doors_qwen.py` 固定（门板 / 门洞 / 状态灯条坐标固定，开态由关态生成），纹理内容来自 Qwen 底图，朝向无像素代理（置信度低）；4 张 opaque 2048 全不透明、bbox `(0,0)-(31,63)`、色数 13 | 登记待人工确认（看截图确认门顶面纹理俯视观感）；口径注记（S5 F-04）：本行仅登记待人工确认，门 4 张的字节变化仅来自组 2 的亮度 / 配色口径，非视角重绘；2027-01-01 用户拍板通过关闭（不改图）；IT-012 已落盘（2027-01-01）：门 4 张中 closed 2 张字节与基线一致，open 2 张仅随 Q-35 门开口恢复重出（同框率 84.3% / 84.5%） | 本人 |
| Q-34 | 地铁图块 5 张俯视口径（待人工确认，IT-010 S2） | 证据 `.delegations/research/IT-010-orient-audit.md` §3：`tile_subway_*` 无缝 / 噪声 / 深底宽口径门禁实测通过，平铺纹理无方向代理可测（`decor_01/02` 闸机 / 长椅由 Qwen 出图，俯视与否不可由统计判断，置信度低） | 登记待人工确认（看截图确认装饰物俯视 90° 观感）；口径注记（S5 F-04）：本行仅登记待人工确认，地铁 `decor_01/02`、`wall_01` 的字节变化仅来自组 2 的亮度 / 降噪口径，非视角重绘；`tile_subway_floor_01/02` 未改；2027-01-01 用户拍板需修改（口径见 `art/ART.md` 4.2.1 §4.4）；IT-012 已落盘关闭（2027-01-01，附实测）：5 张已按正俯视口径重画（孤立噪点 0.00–1.39%、8–9 色、32 × 32、无缝、深底 / 噪声门禁全过，`tile_noise_ok= 5`、`tile_colors_ok= 5`、`tile_metrics_ok= 1`）；小蓝点来源为街景非地铁图块，已按设计闸门选项 A 改街景连续霓虹（见 Q-36）；正俯视语义 AI 未看图，待人工看截图 | 本人 |
| Q-35 | 门开口变窄（`DOORWAY_OPEN`，待人工确认，IT-010 S4-B） | 为同时满足状态灯条 ≥ 5% 与开关同框率不低于现（87.3% / 88.7%），`art/scripts/build_doors_qwen.py` 将 `DOORWAY_OPEN` 由 (17,46) 缩到 (27,41)（30 行 → 15 行），同框率升至 89.5% / 89.7% | 登记待人工确认（看截图确认开门开口观感是否过窄；若否决需放宽同框率下限或另定灯条 / 开口布局）；2027-01-01 用户拍板需修改（口径见 `art/ART.md` 4.2.1 §4.4）；IT-012 已落盘关闭（2027-01-01，附实测）：`DOORWAY_OPEN` 已恢复 (17, 46)（30 行）、`SAME_MIN` 0.840 / 0.840、`STATUS_CORE_Y` 保持 (18, 52)；实测同框率 street 84.3% / subway 84.5%、开态亮度 31.44 / 37.14（≥ 20.0 / 25.0）、灯条 5.13% / 5.71%、孤立噪点 0.24% / 0.00%，`door_semantic_ok= 4`、`door_lum_ok= 4`、`door_status_ok= 4`、`door_noise_ok= 4` | 本人 |
| Q-36 | 街景表面换色（待人工确认，IT-010 S4-B） | 为达亮度 ≥ 12.0 / 饱和度 ≥ 0.50 / 霓虹 ≥ 2.0%，`art/scripts/build_scene_street_qwen.py` 将路面 / 人行道 / 墙带三档色改为更亮更饱和的 A 配色衍生色并叠加 2.6% 霓虹强调像素；固定几何与红绿灯 / 门位字节不变 | 登记待人工确认（看截图确认街景整体观感）；2027-01-01 用户拍板通过关闭（不改图；小蓝点来源实为街景，是否去点另列设计闸门选项）；IT-012 已落盘（2027-01-01）：街景已按设计闸门选项 A 改为连续霓虹灯带 / 招牌（霓虹 2.51% / 亮度 13.52 / 饱和 0.580 / 孤立霓虹簇 ≤2 px = 0，`scene_neon_ok= 1`、`scene_neon_cluster_ok= 1`） | 本人 |
| Q-37 | 楼 5 色映射（待人工确认，IT-010 S4-B） | 为达与街景配色重合 ≥ 5，`art/scripts/build_props_street_qwen.py` 将每张楼本体 5 个色类映射到街景深色板（`#112136` / `#16293f` / `#1c354b` / `#1c3b50` / `#2e394e`），本体亮度变动 −0.3~+0.5 仍在 [6.0, 16.0] | 登记待人工确认（看截图确认楼体配色是否可接受）；2027-01-01 用户拍板需修改（口径见 `art/ART.md` 4.2.1 §4.4）；IT-012 已落盘关闭（2027-01-01，附实测）：楼 6 张已取消 5 色映射保持原色（五色交集 0）；2c「与街景重合 ≥ 5」改为仅车 12 张适用（`prop_overlap_ok= 12`、`prop_metrics_ok= 1`） | 本人 |
| Q-38 | IT-010 审阅遗留 P3：地铁图块降噪脚本参数硬编码与重复调用（F-11 / R-03） | `art/scripts/build_tiles_subway_qwen.py:399` wall 分支 `recalibrate_luminance(target=24.5)` 硬编码，忽略函数参数 `wall_range`（默认 (24.1, 24.95)）；`:400` 与 `:402` 两次 `seam_safe_fix`（中间仅夹一次去噪），末次去噪后再 seam 修复理论上可重引入孤立噪点 | 登记为 P3 遗留（不阻塞收口）：当前唯一调用用默认 `wall_range`，实测 wall mean 24.51、噪点 0.00%，无实际后果；参数化时按 `wall_range` 中值取值并删冗余调用 | 本人 |
| Q-39 | IT-010 审阅遗留 P3：角色脚本 `_mods` 注释未同步（F-13 / R-04） | `art/scripts/draw_actors.py:128` `_mods` docstring 仍只有旧描述（idle 呼吸 1px、walk 迈步 / 摆臂 ±1px、hit 后仰），未补本次新增语义（enemy_b 横向位移权重 2、player 纵向 2 px、enemy_b 待机 02 帧臂 / 肩 1 px、enemy_c `arm_breath` 例外） | 登记为 P3 遗留（不阻塞收口）：仅注释不同步，不影响正确性（已核 `_mods` 仅 `render_small` 一处调用、`_boss_mods` 未改） | 本人 |
| Q-40 | IT-013 街景霓虹改「真实街边招牌」+ 楼 / 车去阴影（IT-013 已落盘，2027-01-02） | 用户 2027-01-01 拍板（`.cache/iterations/IT-013-s0.md`）：① 街景霓虹按真实街边招牌重画（店招 / 灯箱 / 窗灯，有形状与疏密节奏、大片暗区留白），`SCENE_NEON_MIN_PCT ≥ 2.0` 硬门槛取消，改「人工观感确认（未覆盖（待人工看截图））+ 自动不杂乱断言」（孤立 ≤ 2 px 簇 = 0、簇总数 ∈ [12, 80]、单簇 ∈ [4, 400] px、霓虹占比 ∈ [0.8%, 6.0%]）；② 楼 6 张 + 车 12 张（含左向 6 张）去右下硬阴影——改法 A：画布尺寸不变、本体锚点仍左上 (0, 0)、原阴影区透明留白、不保留极淡贴地投影；碰撞 / 布局 / 渲染零改动 | 设计口径已写入 `art/ART.md` 4.3.0（§4.3 / §4.4 2a / 2c / §7 #20）与本契约 2.3.0（§8.4 / §8.5 / §12.2，两处一致）；IT-013 已落盘（2027-01-02）：素材与脚本已于 S4 落盘并验收（街景霓虹占比 0.88% / 簇总数 79 / 单簇 4–400 px / 孤立簇 0 / 亮度 12.15 / 饱和 0.580 / 网格比 1.346；18 张道具留白区 opaque=0、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`car_invariants_ok= 12`、`png_files= 476`、`all_ok= 1` exit 0；三脚本 exit 0；autoplay 两次一致；录帧 20 帧 1152×648；人工观感未覆盖（待人工看截图））；确认板 `.cache/design-board/2027-01-01-it-013-street-neon.md`；证据 `.cache/evidence/IT-013/s4-a.md` / `s4-b.md` / `s4-c.md` | 本人 |
| Q-41 | IT-013 新门禁余量极小（Review F-1，P2） | IT-013 收口后街景霓虹与亮度门禁贴近阈值、余量不足：霓虹簇总数 79 / 上限 80（差 1 个簇）、霓虹占比 0.88% / 下限 0.80%（差 0.08pp ≈ 415 px）、单簇最小 4 px / 下限 4 px（0 余量）、亮度 12.15 / 下限 12.0（+0.15）；任何一次街景重出或 1 px 级碎片变动都可能触发门禁转 0 | 本轮不改阈值（确认板 2027-01-01 拍板「按实测校准，只允许收紧或等量替换」）；登记为待确认项，建议 IT-014 或下一轮街景调整时校准「霓虹门禁余量」，或改走更稳的基底提亮（避免依赖 0.15 亮度余量） | 本人 |
| Q-42 | IT-013 亮度补偿方式与确认板建议路径不同（Review F-2，P2） | 街景亮度跌线后，实现走「提亮 `WALK_PAL` / `WALL_PAL` light 档约 1.4 倍」（只影响人行道 / 墙带平坦表面基色像素、只 light 档，`ROAD_PAL` 与 dark / mid 档不变；未放松任何门禁、未改几何），与确认板 2027-01-01 第 45 行建议路径「由设计闸门重定阈值或调霓虹占比」不同，属实现轮自行选择的表现层改色，用户尚未就「人行道 / 墙带 light 档变亮」单独确认 | S7 收口时向用户点明该改色及其范围并请其确认（不需改代码）；未确认前不视为已获用户认可的视觉变更 | 本人 |

- 朝向口径核对记录（IT-010 S2，证据 `.delegations/research/IT-010-orient-audit.md`）：UI 12 / 图标 13 / 武器大图 3 / 手部武器 3 按文档属正面 / 侧面口径（`art/ART.md` §2.1 例外条款），不属缺陷；角色 408 + 商人 4 为俯视几何（路线③程序化，无像素反证）；街景 `scene_street_01.png` 固定元素由脚本程序化拼装（代码保证朝向，不列疑似）；street 5 张废止 tile 不适用（历史）；车辆 12 张俯视不符为用户反馈项，口径见 §12.2 第 6 组；待人工确认项登记为 Q-32（楼 6，尤 02/03）/ Q-33（门 4）/ Q-34（地铁图块 5）；S2 设计闸门 2027-01-01 拍板：Q-32 / Q-33 / Q-34 仅登记待人工确认、本轮不改图（记录 `.cache/iterations/IT-010-s2-answers.md`）。口径注记（S5 F-04，AC-9 改判同口径）：Q-32 / Q-33 / Q-34 登记行存在并含「待人工确认」；对应素材中门 4、楼 `prop_street_building_01/02`、地铁 `decor_01/02`、`wall_01` 的字节变化仅来自组 2 的亮度 / 配色 / 降噪口径，非视角重绘；`tile_subway_floor_01/02` 未改。

- 变更记录：0.5.0 → 0.6.0（IT-003，2026-12-29 S2 设计）：新增 §9.3 界面素材接入规格（HUD / Boss 血条 / 三选一 / 商店 / 结算的槽位、margins、填充与文字位置；12 张全部接入、无纯色矩形底板）与 §9.4 界面接入验收口径（UI-AC1~UI-AC5）；§2 / §6.2 手部武器旋转原点改为握把块中心（pistol / smg `(5, 10)`、shotgun `(5, 9.5)`）；§2 / §8.3 章节主题门画布中心改为 `exit + (4, 0)`（右移 4 px 嵌入右墙，进入判定仍 RG-4）；§12 验收 AC-A1 版本关键字改 3.1.0、新增 AC-A13 / AC-A14；§11 同步界面渲染接入口径（废止「界面渲染接入属后续程序实现」旧口径）；§13 新增 Q-6 ~ Q-8。素材张数仍 460 张，未增删文件。
- 状态同步记录（2026-12-29，IT-003 S4 已落盘）：§9.2 / §9.3 / §9.4 / §11 / §12 状态文字同步为「S4 已实现 / 已落盘」并补实测值（AC-A1~A14 全 PASS、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`art_ver_310= 1`、`png_files= 460`、`missing_import= 0`、`canvas_bad= 0`；亮度 `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`；证据 `.cache/evidence/IT-003/acceptance-assets.txt`）；Q-6 / Q-7 / Q-8 处置补「S4 已按规格实现」注记（结论不变）；规格、数值与验收命令语义未改，版本保持 0.6.0。
- 变更记录：0.6.0 → 0.7.0（IT-003 S6 返工，2026-12-29，设计口径，待落盘）：§2 资产总表总数 460 → 466，商人 1 张 → idle 4 帧、新增街道道具 3 张行；§5.1 商人改 4 帧 idle 动画（`merchant_idle_01..04.png`，4 帧 × 300 ms，脚底枢轴 `(32, 52)`，`art/scripts/draw_merchant.py`）；新增 §8.4 街道道具（`prop_street_car_01/02` 64 × 32、`prop_street_building_01` 64 × 64，`Props/`，摆放与层级引用 `art/ART.md` 3.2.0）；§8.2 street 5 张 tile 同名重出程序化街景（`art/scripts/draw_tiles_street.py`，subway 5 张不变）；§4 buff 图标显示 64×64（2× 最近邻）；§9.2 / §9.3.4 `ui_shop_row` 新样式与商品行 300 × 16（首行 `(240, 164, 300, 16)`，逐行 +66，端帽 左 6 / 右 8）；§10 命名新增 `prop_<theme>_<name>.png` 与商人 `merchant_idle_<NN>.png`；§12 验收更新至 466（AC-A1 `art_ver_320`、AC-A2 `total_466`、AC-A3 / A11 / A12 466、AC-A13 `ui_ver_070`、新增 AC-A15 `merchant_frames= 4` / `props_ok= 3`）；§13 新增 Q-9（白闪近似 body 蒙版，S5 F-01）与 Q-10（S6 视觉反馈返工待复看）；§11 同步 S6 返工口径；引用同步 `art/ART.md` 3.2.0 与 `enemy-hurt.md` 0.5.1。
- 状态同步记录（2026-12-29，IT-003 S6 返工设计）：§1 / §2 / §5.1 / §8.2 / §8.4 / §9.2 / §9.3.4 / §10 / §11 / §12 状态文字同步为「3.2.0 / 0.7.0 设计口径，待落盘」；§12 验收预期值更新为 466 并新增 AC-A15；规格、数值与既有验收命令语义除版本关键字与总数外未改；版本 0.6.0 → 0.7.0。
- 状态同步记录（2026-12-29，IT-003 S4 返工已落盘）：§1 / §2 / §5.1 / §8.2 / §8.4 / §9.2 / §11 / §12 状态文字同步为「已落盘 / 已实现（S4 返工，2026-12-29）」并补实测值（Godot 导入 exit 0，reimport 13 步，新增 `.import` 6 个：3 个商人帧 + 3 个 Props；AC-A1~A15 全 PASS：`art_ver_320= 1`、`total_466= 1`、`png_files= 466`、`missing_import= 0`、`canvas_checked= 466`、`canvas_bad= 0`、`rgba_ok= 466`、`alpha_binary_ok= 466`、`nonempty= 466`、`ui_ver_070= 1`、`ui_refs= 12`、`merchant_frames= 4`、`props_ok= 3`；亮度 `floor_ok= 1` / `wall_ok= 1` / `decor_ok= 1` / `neon_ok= 1` / `brightness_ok= 1`；street wall 24.48、subway wall 24.39；street decor 16.44 / 8.08；subway decor 8.07 / 7.54；地板 7.43 / 4.11 / 15.66 / 20.30；素材 466 张；证据 `.cache/evidence/IT-003/acceptance-assets-rework.txt`）；Q-10 处置补「S4 返工已落盘（2026-12-29）」；规格、数值与验收命令语义未改，版本保持 0.7.0。
- 变更记录：0.7.0 → 0.8.0（IT-003 第 9 轮场景重做，2026-12-30，设计口径，待落盘）：§2 资产总表总数 466 → 467，新增场景整图行（`Scenes/scene_street_01.png` 960 × 540）、门画布改 32 × 64、street 5 张 tile 与 Props 3 张状态改废止；§8.1 street 主色配比改 A 简洁夜城；§8.2 street 5 张 tile 改废止说明、铺法 / 层级 / 主题组合改 subway 专用；§8.3 门改写为 32 × 64 俯视 T1 双开滑门（位置 `x = exit.x + 28`、`y = exit.y - 32`）；§8.4 Props 改废止说明；新增 §8.5 街景整图；§10 新增 `scene_<theme>_<NN>.png` → `Scenes/`，门尺寸 / 规则更新；§11 同步；§12 验收更新至 467（AC-A1 `art_ver_330`、AC-A2 `total_467`、AC-A3 / A11 / A12 467、AC-A13 `ui_ver_080`、新增 AC-A16 `scene_ok= 1` / `door_top_ok= 4`）；§13 新增 Q-11，Q-8 处置同步；引用同步 `art/ART.md` 3.3.0。
- 状态同步记录（2026-12-30，IT-003 第 9 轮场景重做设计）：§1 / §2 / §8 / §10 / §11 / §12 / §13 状态文字同步为「3.3.0 / 0.8.0 设计口径，待落盘」；§12 验收预期值更新为 467 并新增 AC-A16；规格、数值与既有验收命令语义除版本关键字、总数与门画布外未改；版本 0.7.0 → 0.8.0。
- 状态同步记录（2026-12-30，IT-003 场景搭建已落盘）：§1 / §2 / §8.3 / §8.5 / §11 / §12 状态文字同步为「已落盘（场景搭建，2026-12-30）」并补实测值（`png_files= 467`、`missing_import= 0`、`canvas_checked= 467`、`canvas_bad= 0`、`rgba_ok= 467`、`alpha_binary_ok= 467`、`nonempty= 467`、`scene_ok= 1`、`door_top_ok= 4`；Godot 导入 exit 0，reimport 5 步，新增 `.import` 1 个；`check_art_metrics.py` exit 0 五项全 1；证据 `.cache/evidence/IT-003/acceptance-assets-scene.txt`）；Q-11 处置补「S4 已落盘（2026-12-30，场景搭建）」；规格、数值与验收命令语义未改，版本保持 0.8.0。
- 变更记录：0.8.0 → 0.9.0（IT-003 第 2 轮场景搭建，2026-12-30，设计口径，待落盘）：§2 资产总表总数 467 → 482，街道道具行改 18 张（楼 6 + 车 12）、场景整图行改基础街景（不含楼 / 车）；§8.4 重写为 18 个独立楼 / 车道具（画布 / 本体 / 阴影扩展 / 配色 / 阴影色 `#10151d` / 左向 `_left` 规则，旧 3 张同名覆盖为新版 + 新增 15 张）；§8.5 改基础街景 + 每房间按 `RoomId` 随机布局（楼 / 车边界 / 避让 / 朝向 / 层级）与验收；§10 新增 `prop_street_car_<NN>_left.png` 与 18 道具命名；§11 同步；§12 验收更新至 482（AC-A1 `art_ver_340`、AC-A2 `total_482`、AC-A3 / A11 / A12 482、AC-A13 `ui_ver_090`、AC-A15 改 `merchant_frames= 4`、新增 AC-A17 `props_ok= 18`）；§13 新增 Q-12，Q-11 处置同步；引用同步 `art/ART.md` 3.4.0。
- 状态同步记录（2026-12-30，IT-003 第 2 轮场景搭建设计）：§1 / §2 / §8.4 / §8.5 / §10 / §11 / §12 / §13 状态文字同步为「3.4.0 / 0.9.0 设计口径，待落盘」；§12 验收预期值更新为 482 并新增 AC-A17；规格、数值与既有验收命令语义除版本关键字、总数与道具画布外未改；版本 0.8.0 → 0.9.0。
- 状态同步记录（2026-12-30，IT-003 场景第 2 轮已落盘）：§1 / §2 / §8.4 / §8.5 / §11 / §12 状态文字同步为「已落盘（场景第 2 轮，2026-12-30）」并补实测值（`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`props_ok= 18`、`scene_ok= 1`、`door_top_ok= 4`；Godot 导入 exit 0，reimport 427 步，新增 `.import` 15 个：`Props/` 新增 15 张；`check_art_metrics.py` exit 0 五项全 1；证据 `.cache/evidence/IT-003/acceptance-assets-scene2.txt`）；Q-12 处置补「S4 已落盘（场景第 2 轮，2026-12-30）」；规格、数值与验收命令语义未改，版本保持 0.9.0。
- 变更记录：0.9.0 → 1.0.0（IT-004 S2 设计，2026-12-30）：按用户 2026-12-30 确认的方案 1「冷青 · 克制工艺风」重写 §9（IT-003 旧布局 / 旧 margins / 旧配色口径作废，允许调整四页面布局尺寸）：§9.2 12 张 UI 素材画布不变（128×16、64×8 ×3、160×16、96×128、16×16、160×128、128×16、128×96、128×32 ×2），新风格 = 方案 1 十色色板（`#0a0e14` `#141b25` `#1d2836` `#24313f` `#4fd6de` `#7d95a8` `#e3c98f` `#e6eef3` `#39ff88` `#ff3b5c`）+ 程序化 PIL（`art/scripts/draw_ui_*.py`）+ 硬边无抗锯齿 + 透明角 1 px 切角，新增 UI 素材质量口径（色数 ≤10 且属色板、九宫格 / 三段中段 1 列唯一、二值 alpha）；§9.3 按新布局写死四页面坐标 / 尺寸 / margins / hex 颜色 / 文案 / 字号：HUD 槽 `(16,16,240,16)` / `(16,40,240,16)`、内腔 `(21,20,223,7)` / `(21,44,223,7)`、HP 文字 `(264,29)` 14、XP 文字 `(264,53)` 12、Boss 条 `(400,16,160,16)` 内腔 `(414,20,132,7)`、金币 / 武器行与技能 / buff 行与房间行；三选一卡片 240×248 x=96/360/624 y=176、徽标 32×32 `(card.x+8, card.y+8)`、技能图标 96×96 `(card.x+72, card.y+16)`、分隔线 y+120、标题居中 `(480,96)` 22；商店四段式面板 `(224,104,512,336)`、标题栏 Merchant + 硬币金币 `124`、2 张商品卡 464×80 y=168/256、升级卡 464×48 y=352、键帽提示栏 y=410..427 基线 426、已装备标签 132×24、价格牌 72×32 / 64×24；结算面板 `(120,160,720,224)`、横幅 720×32、胜负字居中 `(480, box.y+80)` 34、统计行 `(480, box.y+112)` 14、提示行 `(480, box.y+160)` 16、底 32 px 装饰带；九宫格 margins 重定义（卡片 `L12 T12 R12 B12`、商店面板 `L24 T24 R24 B24`、商品卡 / 升级卡 `L12 T7 R12 B7`、结算面板 `L16 T16 R16 B40`、横幅 `端帽 L8 / R8`）；文字口径改为像素中文字体 Fusion Pixel 12px Proportional zh_hans（OFL-1.1 / MIT，字号按原值不变，`antialiasing = NONE`）；StockCount 容量口径（2 张商品卡，>2 不支持，需另开迭代）；§9.4 UI-AC1~UI-AC5 按新规格改写；§12.1 AC-A13 版本关键字改 1.0.0（`ui_ver_100`）与新 margins 字符串、AC-A1 版本关键字改 3.5.0（`art_ver_350`）、新增 AC-A18 UI 素材质量断言（`ui_quality= 1`）、AC-A8 / A11 / A12 计数保持（12 / 482）；§13 Q-7 更新为方案 1 已解决（XP 等宽 16 px 分段，裁切只落段间）、新增 Q-14 字体许可登记；§11 同步 IT-004 口径；引用同步 `art/ART.md` 3.5.0。
- 状态同步记录（2026-12-30，IT-004 S4 已落盘）：§2 界面素材行 / §9.2 落盘状态 / §9.4 UI-AC1~UI-AC5 / §12 AC-A14、AC-A18 与现状实测行 / §13 Q-7、Q-14 状态文字同步为「已落盘 / 已实现（S4，2026-12-30）」并补实测值（Godot 导入 exit 0，reimport 13 步：12 张 `ui_*.png` + `fusion-pixel-12px-proportional-zh_hans.ttf`；12 个 `ui_*.png.import` 未变更，新增 `client/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf.import`；AC-A1~A18 全 PASS：`art_ver_350= 1`、`total_482= 1`、`png_files= 482`、`missing_import= 0`、`canvas_checked= 482`、`canvas_bad= 0`、`rgba_ok= 482`、`alpha_binary_ok= 482`、`nonempty= 482`、`ui_ver_100= 1`、`ui_spec= 1`、`ui_margins= 1`、`boss_rule= 1`、`ui_refs= 12`、`ui_dir_ref= 1`、`boss_bar_rule= 1`、`ui_ok= 12`、`ui_colors_ok= 12`、`ui_palette_ok= 12`、`ui_mid_ok= 10`、`ui_quality= 1`；证据 `.cache/evidence/IT-004/acceptance-assets.txt`）；Q-7 / Q-14 处置补「S4 已落盘」注记（结论不变）；UI-AC3 / UI-AC4 / UI-AC5 的截图 / 桩数据 / 视觉确认归 S6 QA 视觉录帧（`.cache/shots/IT-004/`，待 S6）；规格语义、数值、版本号（1.0.0）与验收命令未改。

- 状态同步记录（2026-12-30，IT-004 S5 P2 一致性修订）：按 S5 独立 Review F-01~F-04 修订两文档口径——§9.2 / §9.3.1 补透明角例外（9 张框体类四角 1 px 切角透明；3 张填充条 `ui_hud_bar_fill_hp` / `ui_hud_bar_fill_xp` / `ui_hud_boss_bar_fill` 全不透明、不做切角，AC-A18 要求整宽列向平坦）并新增 §13 Q-15；§9.3.4 副行句同步为「S4 已补只读接口 `StockLevel(int)` / `StockDamage(int)`（`client/CombatBridge.cs`）」并补非装备槽位语义（等级按 1、伤害取 `levels[0].damage`）；§9.3.4 键帽宽示例值按「字宽 + 8 px」与 Fusion Pixel 实测改为 `1` / `2` 15 px、`U` / `E` 16 px、`Esc` 30 px（提示栏总宽约 278 px、右缘约 526 ≤ 712）；`art/ART.md` 3.5.0 同步 XP 段间分隔色 `#0a0e14`、透明角例外与质量断言第 4 条；复跑 AC-A1 / AC-A13 / AC-A18 全绿（`art_ver_350= 1`、`ui_ver_100= 1`、`ui_margins= 1`、`ui_quality= 1`）；规格语义、数值、版本号（1.0.0）与验收命令未改。
- 变更记录：1.0.0 → 1.0.1（IT-006，2026-12-31）：§8.2 墙体口径由「纯表现、不改变逻辑可行走区域」改为「四边 32 px 墙带参与碰撞（street / subway 全部房间、门位不开洞），可行走内区 `[32, 928] × [32, 512]`」；§8.4 / §8.5 楼 / 车布局由「表现层纯表现」改为「核心逻辑按 `RoomId` 确定性生成、画面与碰撞同源（碰撞取本体尺寸，不含 8 px 阴影）」并新增玩家 80×80 / Boss 128×128 入场点避让区；§8.5 补 `boss` 房铺法（`room.c1_boss` 6 楼 6 车；`room.c2_boss` 仅墙带）；§11 同步；§12 验收版本关键字改 3.6.0（`art_ver_360= 1`）/ 1.0.1（`ui_ver_101= 1`），新增 AC-A19（布局同源 / boss 房 / 墙带碰撞 / 总数 482 不变）；素材总数仍 482，未增删文件；引用同步 `art/ART.md` 3.6.0。

- 变更记录：1.0.1 → 1.0.2（IT-006 S6 返工，2026-12-31）：按用户视觉反馈「红绿灯没有碰撞，需要加上」在 §8.5 新增红绿灯碰撞口径——`scene_street_01.png` 烘焙的 2 个俯视红绿灯在所有 street 房为固定碰撞障碍（北侧绿灯 `(851, 171, 14, 45)`、南侧红灯 `(773, 441, 14, 44)`，可见灯体本体不含阴影 / 光晕；`kind` = `TrafficLight`、TypeIndex 0 / 1、Facing 0 朝南 / 1 朝北；障碍固定顺序 4 墙带 → 6 楼 → 6 车 → 2 红绿灯，street 18 项、subway 4 项；表现层不重绘）；§1 / §2 / §8.5 / §11 引用同步 `art/ART.md` 3.6.1 与 `roguelike-core.md` 0.3.8；§12 验收版本关键字改 `art_ver_361= 1`（AC-A1）/ `ui_ver_102= 1`（AC-A13）/ `assets_ver_102= 1`（AC-A19）并新增 AC-A19 `traffic_light= 1`；§13 新增 Q-16；素材总数仍 482，未增删改素材。
- 变更记录：1.0.2 → 1.1.0（IT-008，2026-12-31）：按拍板停用授权无法确认的 `pixel-art-xl`，换 `Qwen/Qwen-Image-2512`（Apache-2.0）+ `prithivMLmods/Qwen-Image-2512-Pixel-Art-LoRA`（Apache-2.0）重出 19 张现行素材（技能图标 10 + buff 图标 3 + 武器大图 3 + 地铁图块 3）并经 PIL 像素化后处理（`art/ART.md` 3.7.0 §6.1）；删除 6 张旧固定名兼容别名（`player_idle_01.png`、`enemy_a/b/c_hit_01.png`、`enemy_boss_c1/c2_hit_01.png`）及 `.png.import`，`client/main.gd` 回退逻辑移除，`merchant_idle_01.png` 保留为商人 idle 动画第 1 帧，素材总数 482 → 476；§1 / §2 总表 / §5 / §7 / §10 / §11 / §12.1 验收命令与预期值（`png_files= 476`、`canvas_checked= 476`、`rgba_ok= 476` 等）/ §13 Q-1、Q-5 同步；street 5 张废止 tile 保留历史；引用同步 `art/ART.md` 3.7.0 与 `roguelike-core.md` 0.4.2。

- 状态同步记录（2026-12-31，IT-008 S5 返工，版本保持 1.1.0）：按 S5 独立 Review F-4 / F-8 修订——§12.1 验收命令块新增固化色数验收 `python art/scripts/check_art_colors.py`（预期 `color_scope_files= 415`、`color_checked= 415`、`color_bad= 0`、exit 0，按 2026-12-31 实测）；§11 程序化绘制引用 `art/ART.md` 3.4.0 §6.2 同步为 3.7.0 §6.2；素材契约与验收命令语义未改。
- 变更记录：1.1.0 → 2.0.0（IT-009，2026-12-31）：455 张现行素材改 Qwen-Image 2512 出图 + 确定性后处理（`art/scripts/art_postprocess.py`、`build_*_qwen.py`；`art/ART.md` 4.0.0 §6），角色 / 敌人 / Boss / 商人走路线③（AI 定稿参考 + `draw_actors.py` / `draw_merchant.py` 重调，商人 4 帧脚底阴影改外圈 `#161d2b` / 内芯 `#10151d`）；旧程序化脚本 `draw_doors.py` 等 12 个标注历史；§2 总表状态 / 素材来源、§5–§9 各节来源与状态注记、§11 引用同步；§12.1 验收命令块接入 `python art/scripts/check_art_metrics.py`（`noise_ok= 1`、`dark_base_ok= 1`）与 `python art/scripts/art_checks.py`（`corner_ok= 12`、`door_semantic_ok= 4`、`shadow_anim_ok= 408`、`merchant_shadow_ok= 4`、`shadow_ok= 412`、`pivot_ok= 412`、`scene_alpha_ok= 1`、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`all_ok= 1`），AC-A1 / A13 / A19 版本关键字改 4.0.0 / 2.0.0 并新增 AC-A20；§13 更新 Q-31 相关（见 `roguelike-core.md` Q-31 已处置）并新增 Q-17（人工视觉复看待办）/ Q-18（检查脚本输出头版本遗留）；素材总数仍 476，未增删文件；引用同步 `art/ART.md` 4.0.0 与 `roguelike-core.md` 0.4.4。
- 变更记录：2.0.0 → 2.1.0（IT-010 S2 设计，`art/ART.md` 4.1.0）：按用户 S0 拍板新增 §12.2「IT-010 画面微调阈值与验收口径」——统一度量口径（亮度 = WCAG 相对亮度 × 255、饱和度 = HSV S 均值、霓虹占比 = max(R,G,B) ≥ 200 的 opaque 像素占比、孤立噪点 = 4 邻域内无同色邻像素的 opaque 像素占比、轮廓 XOR、帧差 = 相邻帧 opaque 并集内 RGBA（含 alpha）逐像素绝对差之和 > 30 的像素数 / 并集像素数（4.1.0 勘误：原「RGB 平均绝对差 / 255」按实测口径改写，阈值不变））与四组阈值表（1a/1b/1c 角色帧亮度与亮度层级；2a/2b/2c/2d 街景 / 门 / 街道道具 / 地铁图块；3a/3b/3c/3d/3e 角色朝向与动画；4a/4b/4c 界面 / 图标 / 手部武器）及第 5 组检查脚本 / 文档欠账；§6.2 补 4c、§8.4 补 2c、§9.3.1 补 4a / 4b 阈值指引；§12 新增 AC-A21（文档级断言），AC-A1 / A13 / A19 / A20 版本关键字改 4.1.0 / 2.1.0（`art_ver_410` / `ui_ver_210` / `assets_ver_210`）；§13 新增 Q-30 / Q-31 索引行，修正 Q-22 `--selfcheck` 口径（按实测：12 个现行脚本中 3 个已实现（`art_postprocess.py` / `draw_actors.py` / `draw_merchant.py`）、9 个未实现），标注 Q-15 / Q-18 / Q-22① ② ④ 于 IT-010 关闭或处置计划；当前行引用 `art/ART.md` 4.0.0 同步 4.1.0（历史行不动）；素材总数仍 476，未改素材 / 脚本；本轮只落设计口径，待实现轮落盘；补充（用户追加反馈，2.1.0 内续做）：新增 §12.2 第 6 组「车辆 12 张改俯视」口径（与 `art/ART.md` 4.1.0 §4.4 同表）+ §8.4 车俯视口径 + §12 AC-A22（文档级断言）+ §12.1 AC-A22 命令；§13 新增 Q-32（楼 6 疑似透视）/ Q-33（门 4）/ Q-34（地铁图块 5）待人工确认条目与非缺陷记录；实现路径后按 S2 设计闸门 2027-01-01 定案更新为路径 A（Qwen 重出 6 型，6 型 × 4 seed = 24 张 raw 按对称度自动筛候选后同名覆盖 12 张，连续 2 轮不达标停下问用户；路径 B 为备选、本轮不启用，本轮不新增例外条款；Q-32 / Q-33 / Q-34 仅登记待人工确认、本轮不改图）；不改素材与脚本；S5 拆版（2027-01-01，用户拍板拆成两个迭代）：组 4 界面与图标、组 5 检查脚本与文档欠账拆分至 IT-011 待实现（IT-010 实施组 1 / 2 / 3 / 6），§12.2 第 4 / 5 组行、§6.2 / §9.3.1 指引、AC-A21 判据（新增 `split_it011`）已标注；F-01 帧差口径勘误同步（与 `art/ART.md` §4.4 逐字一致）；F-02 `--selfcheck` 计数按实测改为 3 / 9；F-04 §13 Q-32 / Q-33 / Q-34 注记改为「登记行存在并含待人工确认；门 4、楼 `prop_street_building_01/02`、地铁 `decor_01/02`、`wall_01` 字节变化仅来自组 2，非视角重绘；`tile_subway_floor_01/02` 未改」（Q-35～Q-37 保持） |

- 状态同步记录（2027-01-01，IT-010 收口，版本保持 2.1.0）：§13 当前口径同步——① Q-32 / Q-33 / Q-34 / Q-35 / Q-36 / Q-37 六项维持「待人工确认」（未关闭，待用户看截图确认，不阻塞收口、阻塞发布）；② 组 4 界面与图标、组 5 检查脚本与文档欠账已按用户 2027-01-01 拆版拍板**拆分至 IT-011 待实现**（IT-010 实施组 1 / 2 / 3 / 6；Q-19 的 `__pycache__` 忽略亦随第 5 组移至 IT-011）；③ IT-010 审阅遗留 P3 两项登记为 §13 Q-38（`art/scripts/build_tiles_subway_qwen.py:399` 硬编码 `target=24.5` 且 `seam_safe_fix` 重复调用，F-11 / R-03）与 Q-39（`art/scripts/draw_actors.py:128` `_mods` docstring 未同步，F-13 / R-04）；④ IT-010 证据路径 `.cache/evidence/IT-010/`（含 `acceptance.txt`、`qa-scoped.md`、`s4-e.md`、`s5-fix.md`、`s7-gates.md`）与 `docs/evidence/art/IT-010-b1.md`；实测口径：素材变更 159 张（允许闭集 438 张内）、素材总数仍 476、`rules_version` 4 不变、§12 AC-A21 / AC-A22 文档级命令复跑 exit 0（`art_ver_410= 1`、`assets_ver_210= 1`、`it010_metrics= 1`、`it010_art_section= 1`、`it010_assets_section= 1`、`q30_q31_index= 1`、`split_it011= 1`；`car_topdown_doc= 1`、`car_group6_art= 1`、`car_group6_assets= 1`、`ac_a22_assets= 1`、`car_path_a= 1`、`no_new_exception= 1`）；素材契约与验收命令语义未改。

- 变更记录：2.1.0 → 2.1.1（IT-011，2027-01-01）：组 4 界面与图标 / 组 5 检查脚本与文档欠账已落盘（原 IT-010 拆版「拆分至 IT-011 待实现」项关闭）——§12.2 第 4a / 4b / 4c / 5 组行改「IT-011 已落盘（2027-01-01）」并补实测（4a `ui_choice_card` `#1d2836` 88.8% / `ui_shop_row` 94.3%，`#24313f` 均 0.0%，`ui_face_ok= 2` / `ui_colors_ok= 12` / `ui_palette_ok= 12` / `ui_mid_ok= 10` / `corner_ok= 12`；4b 13 张图标全达标（改动 9 张亮度 42.93–68.26 / 霓虹 12.5–37.0%，4 张原已达标字节未变），`icon_lum_ok= 13` / `icon_neon_ok= 13` / `icon_safe_ok= 13` / `icon_colors_ok= 13`；4c `weapon_smg_hand` 亮度 13.77 / opaque 109 / 色数 8，`weapon_smg_lum_ok= 1` / `weapon_smg_opaque_ok= 1` / `hand_anchor_ok= 3`，pistol / shotgun 字节未变；5 `art_checks.py` 65 个锁定字段 + `all_ok= 1`（exit 0）、`prop_anchor_ok= 18`（严格 bbox `== 0`）、`player_frames= 48` / `enemy_frames= 216` / `boss_frames= 144` / `anim_total= 408`，三脚本输出头 4.1.0、`.gitignore` 增 `__pycache__/` 与 `*.pyc`、12 个现行脚本 `--selfcheck` 3 实现 / 9 未实现）；§6.2 / §9.3.1 指引同步；§13 Q-15 / Q-18 / Q-19 / Q-22 改为「IT-011 已关闭」并附实测（Q-22 ② 补 12 个现行脚本名单；Q-22 ③ 历史脚本依赖继续登记），Q-30 / Q-31 索引行保持；§12 AC-A1 / A13 / A19 / A21 版本关键字改 4.1.1 / 2.1.1（`art_ver_411` / `ui_ver_211` / `assets_ver_211`）；阈值数值未改；引用同步 `art/ART.md` 4.1.1；人工视觉项（图标亮度 / 霓虹观感、`weapon_smg_hand` 新造型、界面面底色）未覆盖（待人工看截图）。

- 变更记录：2.1.1 → 2.2.0（IT-012 S2 设计，`art/ART.md` 4.2.0，2027-01-01；设计口径，待落盘；用户 2027-01-01 拍板记录 `.cache/iterations/IT-012-s2-answers.md`）：按用户 4 项拍板与实测事实更新口径——① 图标底色：图标 13 张 PNG 不改（仍透明底 / 二值 alpha / 2 px 安全边），渲染层图标框底由 `#0a0e14` 改 `#1d2836`（客户端在 `client/main.gd` 图标框填 `#1d2836`，两处），界面底板 2 张通过不改；② `weapon_smg_hand.png` 重做（枪身更粗壮、弹匣 / 枪管特征更明显、补与手枪 / 霰弹枪一致的色板与 1 px 描边 / 高光层），锁定值不变；③ 楼 6 张与地铁 5 张按正俯视重画、地铁图块去小蓝点（实测小蓝点来自街景 `scene_street_01.png` 的 2.6% 霓虹强调像素，去点撞 2a 霓虹 ≥ 2.0%，待设计闸门二选一）；④ 门开口恢复 `DOORWAY_OPEN = (17, 46)`（30 行）、`SAME_MIN` 放宽至 0.840 / 0.840（实测 84.33% / 84.52%）、`STATUS_CORE_Y` 保持 (18, 52) 不恢复（否则灯条跌回 1.17%）、楼体保持 IT-010 前原色（取消 5 色映射）、2c「与街景重合 ≥ 5」改为仅车 12 张适用（原色楼实测 overlap 0）；§12.2 第 2b / 2c / 2d / 4b / 4c 行同步补 IT-012 注记并新增 IT-012 段（与 `art/ART.md` 4.2.0 §4.4 同表）；§13 Q-30 / Q-32～Q-37 按用户拍板更新（Q-33 / Q-36 通过关闭；Q-30 图标底色 / smg / 界面底板、Q-32 / Q-34 / Q-35 / Q-37 需修改待 S4 落盘后关闭）；§12.1 AC-A1 / AC-A13 / AC-A19 / AC-A21 版本关键字改 4.2.0 / 2.2.0（`art_ver_420` / `ui_ver_220` / `assets_ver_220`）；不改素材与脚本；验收口径见 `.cache/design-board/2027-01-01-it-012-review.md`。

- 变更记录：2.2.0 → 2.2.1（IT-012，`art/ART.md` 4.2.1，2027-01-01，已落盘）：原 2.2.0 设计口径项关闭——§12.2 第 2b / 2c / 2d / 4b / 4c 行与 IT-012 段改「IT-012 已落盘（2027-01-01）」并补实测（smg opaque 100 / 亮度 15.43 / 色数 9 / `cyan_px= 14` / 含 `#0090a8`；门开口 (17, 46) + 同框率 84.3% / 84.5% + 开态亮度 31.44 / 37.14 + 灯条 5.13% / 5.71%；楼 6 张原色（映射色交集 0）+ 正俯视 `sym_tb` 0.918–1.000 + 重合色仅车 12 张；街景连续霓虹 2.51% / 亮度 13.52 / 饱和 0.580 / 孤立霓虹簇 ≤2 px = 0；地铁 5 张孤立噪点 0.00–1.39% / 8–9 色 / 32 × 32；图标框底 `#1d2836`（`client/main.gd` 两处，常量 `UI_COLOR_FACE`））；§13 Q-30 / Q-32 / Q-34 / Q-35 / Q-37 改「IT-012 已落盘关闭（2027-01-01）」并附实测，Q-33 / Q-36 保持「用户 2027-01-01 通过关闭」并注明 IT-012 已落盘（Q-36 街景已按设计闸门改为连续霓虹）；§12 AC-A1 / AC-A13 / AC-A19 / AC-A20 / AC-A21 与 §12.1 命令版本关键字改 4.2.1 / 2.2.1（`art_ver_430` / `ui_ver_230` / `assets_ver_230`）；阈值数值未改；人工视觉项未覆盖（待人工看截图）；证据 `docs/evidence/art/IT-012-b1.md`。

- 变更记录：2.2.1 → 2.3.0（IT-013 S2 设计 + S4 已落盘（2027-01-02），`art/ART.md` 4.3.0，2027-01-01；用户 2027-01-01 拍板记录 `.cache/iterations/IT-013-s0.md`）：① 街景霓虹改「真实街边招牌」风格（店招 / 灯箱 / 窗灯，有形状与疏密节奏、大片暗区留白），`SCENE_NEON_MIN_PCT ≥ 2.0` 硬门槛取消，改「人工观感确认（未覆盖（待人工看截图））+ 自动不杂乱断言」（孤立 ≤ 2 px 簇 = 0 保留 + 簇总数 ∈ [12, 80] + 单簇 ∈ [4, 400] px + 霓虹占比 ∈ [0.8%, 6.0%]），固定几何 / 红绿灯 / 门位 / alpha 断言不变（§8.5 / §12.2 2a）；② 楼 6 张 + 车 12 张（含左向 6 张）去右下硬阴影，改法 A：画布尺寸不变、本体锚点仍左上 (0, 0)、右 / 下 8 px 改透明留白、不保留极淡贴地投影；碰撞 / 布局 / 渲染零改动；`shadow_dir_ok` 改「无阴影 / 透明区」口径、`prop_anchor_ok` 不变（§8.4 / §12.2 2c）；§2 总表 / §8.4 表格列名与说明同步；§12.2 度量口径新增「霓虹簇」行（与 `art/ART.md` 4.3.0 §4.4 同表）；§12.1 AC-A1 / A13 / A19 / A20 / A21 / A22 版本关键字改 4.3.0 / 2.3.0（`art_ver_430` / `ui_ver_230` / `assets_ver_230`）；§13 新增 Q-40；S2 只落设计口径、不改素材与脚本；确认板 `.cache/design-board/2027-01-01-it-013-street-neon.md`；**2027-01-02 S4 已落盘实测**：街景霓虹占比 0.88% / 簇总数 79 / 单簇 4–400 px / 孤立 ≤ 2 px 簇 0 / 亮度 12.15 / 饱和 0.580 / 网格比 1.346；18 张道具留白区 opaque=0、`#10151d`=0、`prop_anchor_ok= 18`、`shadow_dir_ok= 18`、`prop_overlap_ok= 12`、`car_invariants_ok= 12`、`car_topdown_ok= 12`、`car_mirror_ok= 6`、`png_files= 476`、`all_ok= 1`；三检查脚本 exit 0；headless exit 0 零报错；autoplay ×2 逐字一致；录帧 20 帧 1152×648；人工观感未覆盖（待人工看截图）；证据 `.cache/evidence/IT-013/s4-a.md` / `s4-b.md` / `s4-c.md`；版本保持 2.3.0
