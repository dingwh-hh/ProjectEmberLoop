# IT-019 观感反馈记录：用户 4 条观感反馈与 3 项遗留（取证）

- 日期：2027-01-02 ｜ 迭代：IT-019 ｜ 阶段：S0/S1 记录（L0 纯记录，不改代码 / 素材 / 配置）
- 来源取证：`.delegations/research/IT-019-visual-feedback.md`（只读调研，下文行号与输出均经复跑核对）
- 未看图声明：AI 未查看任何源图 / 帧图 / 录帧；观感判断来自用户原话 + 文件与脚本的客观定位。

## 1. 反馈①：全俯视太丑，想做《精灵宝可梦：黑》那种视角

- **用户原话**：「全俯视太丑了，能不能做成《精灵宝可梦：黑》那种视角」
- **定位**：
  - 视角规格：`art/ART.md:11`（俯视角 2D 射击）、`:13`（参考《以撒的结合》，保持正上方 90° 垂直俯视，不采用 3/4 斜俯视）、`:14`（2D 俯视角 4 向）、`:23`（摄像机正上方 90° 垂直向下）、`:24`（禁止正面平视立绘、3/4 斜俯视、等距视角）、`:46`（同口径）。
  - 禁止项：`art/ART.md:571`（§7 #3）、`:581`（§7 #13）。
  - 出图提示词：`art/ART.md:559`（公共前缀含 `top-down 90 degree view from directly above`，公共后缀含 `no perspective, no isometric, no 3/4 view, no side view`）；`docs/evidence/art/IT-018-frames/selection.json` 各条 `prompt` 与之一致（例 `:6`、`:30`、`:54`、`:102`）。
  - 管线决定视角 / 投影的代码：`art/scripts/build_actor_frames.py` **无视角或投影参数**；构图相关仅 `SPECS`（`:65-74`）、`load_base_body`（`:262-304`）、`build_state_bodies`（`:494-544`）。视角完全由源图画法决定。
  - 源图现状：`docs/evidence/art/IT-018-frames/` 共 28 张 JPG，全部按 90° 俯视提示词出图，无非俯视源图。
- **证据**：

```powershell
git grep -n -i -E "宝可梦|Pokemon|3/4|斜俯视" -- art/ART.md
# art/ART.md:13: ... 保持正上方 90° 垂直俯视（不采用其角色 3/4 斜俯视画法）...
# art/ART.md:24:- 禁止正面平视立绘、3/4 斜俯视、等距（isometric）视角。
# art/ART.md:46: ... 保持正上方 90° 垂直向下（不采用 3/4 斜俯视）...
# art/ART.md:559: ... top-down 90 degree view from directly above ... no 3/4 view ...
# art/ART.md:571 / :581: 禁止 3/4 斜俯视条目
# 退出码 0（全库无「宝可梦」口径）

(Get-ChildItem docs/evidence/art/IT-018-frames -Filter *.jpg).Count
# 输出：28
# 退出码 0
```

- **下一轮处理方向**：视角改《宝可梦：黑》式属 3/4 斜俯视，与现行「正上方 90°、禁止 3/4」直接冲突，需先由用户拍板（斜俯视角度、是否保留 Q 版 2 头身、场景 / 图块 / 门是否同步改透视），再改 `art/ART.md` 视角规格 + 提示词 + 全部源图重出 + 重跑管线 + 阈值重校准；管线无视角参数，不能靠脚本切换，只能重出源图。

## 2. 反馈②：还是改回 8 方向吧

- **用户原话**：「还是改回 8 方向吧」
- **定位**：
  - 方向集合定义：`art/scripts/art_checks.py:208` `ACTOR_DIRS = ("n", "e", "s", "w")`；`:218-221` 相邻对 / 镜像对；`:347` `ANIM_EXPECTED`（player 48 / enemies 108 / boss 72 / total 228）；`:1917` `action_consistency_ok == len(ACTOR_DIRS)`。
  - `art/scripts/build_actor_frames.py:55` `DIRS = ("n", "e", "s", "w")`；`:56-58` `DIR_VEC`；`:560-567` `source_names()`；`:593-605` 按 `DIRS` 出帧。
  - `client/main.gd:190` `DIRS_4 := ["e", "s", "w", "n"]`；`:352-358` `_dir_from_vector()`（45° tie-break）；`:417-428` 敌人 / Boss 朝向缓冲；`:33-34` 主角帧路径模板。
  - 规格：`art/ART.md:40`（全游戏统一 4 向）、`:92-96`（`<dir> ∈ {n,e,s,w}`）、`:112`（每方向独立帧、禁镜像 / 旋转复用）、`:116`（45° tie-break）。
- **证据**：

```powershell
(Get-ChildItem docs/evidence/art/IT-018-frames -Name) -join ", "
# 28 张 JPG 仅 n/e/s/w；无 ne/nw/se/sw

(Get-ChildItem client/Art/Sprites/Player -Filter *.png).Count
# 输出：48（one 24 + two 24；仅 n/e/s/w，无斜向帧）

git log --oneline -2
# 06da09c IT-018: 全游戏 4 向 + 主角单手/双手两套帧 + 武器 hold 字段 (v0.1.0-dev.18)
# fd2ee15 IT-017: 样片造型落地（路线④ AI 直出帧管线 + 主角打样 + 两项美术检测） (v0.1.0-dev.17)
# 退出码 0（IT-018 提交删除斜向帧，可追溯）

git show --name-status --format="" HEAD   # 汇总统计
# total_deleted=449（deleted_png=228 含斜向 204、deleted_import=221、non_diag_png=24）
# 退出码 0
```

- **下一轮处理方向**：恢复 8 方向影响面——规格（`art/ART.md` 方向 / 帧数 / 阈值、`docs/design/roguelike-assets.md` 清单）、素材（源图 28 → 56 张，动画 228 → 456 帧）、代码（`art_checks.py` `ACTOR_DIRS` / `ANIM_EXPECTED`、`build_actor_frames.py` `DIRS` / `DIR_VEC`、`client/main.gd` `DIRS_4` 与 `_dir_from_vector` 角度分箱 22.5°、`check_art_metrics.py` 232）四处同步；另需同步处理反馈④（左 / 下方向样式）。

## 3. 反馈③：主角单手武器和双手武器的样式是一样的

- **用户原话**：「主角单手武器和双手武器的样式是一样的」
- **定位**：
  - 源图记录：`docs/evidence/art/IT-018-frames/selection.json` —— `player_one_n`（`:2-25`）与 `player_two_n`（`:26-49`）同模型 `amr/nano-banana-3`、同 1024×1024、同公共前缀与配色，唯一差异为主体描述：one = 手枪单手（`:6`/`:9`），two = 长枪双手（`:30`/`:33`）；e / s / w 各方向同理（`:54`/`:78`、`:102`/`:126`、`:150`/`:174`）。
  - 生成管线：`art/scripts/build_actor_frames.py:80-113` `ACTORS` 中 `player_one` 与 `player_two` 除 `prefix` 外配置完全相同（`spec`、`dirs`、`states`）；两套源图走同一套处理参数（同一 `load_base_body` `:262-304`、`make_shadow` `:310-317`、`build_state_bodies` `:494-544`、`compose` `:334-341`），管线对 hold 无差异分支。
  - 运行时选帧：`client/main.gd:1079-1083` `_weapon_hold()`、`:1051-1060` `_draw_player()`、`:1091-1109` `_draw_hand_weapon()`（`:1106` 用 `_hand_offset`）。
  - `_hand_offset` 表：`client/main.gd:649-670`（one 表 B-1、two 表 C）；规格同值 `art/ART.md:147-155`、`:159-167`。
- **证据**：

```powershell
git hash-object docs/evidence/art/IT-018-frames/player_one_n.jpg docs/evidence/art/IT-018-frames/player_one_e.jpg docs/evidence/art/IT-018-frames/player_one_s.jpg docs/evidence/art/IT-018-frames/player_one_w.jpg docs/evidence/art/IT-018-frames/player_two_n.jpg docs/evidence/art/IT-018-frames/player_two_e.jpg docs/evidence/art/IT-018-frames/player_two_s.jpg docs/evidence/art/IT-018-frames/player_two_w.jpg
# e22317f6a10726e461b8dea3c4f5730d3d2243a6  player_one_n
# 6927530bd98e6a568e2700f1d0c5c851042038c2  player_one_e
# 46a26e28d1fe476176a0266fb0c6bb669cfbfb00  player_one_s
# 0a6ae22bf3e9e4c74b01c8afca050c15344d77e7  player_one_w
# 78d1a0b125be4451eedb86ef659d2f6ff3a04c5f  player_two_n
# 150764224a1fc3e8f539f7116d74a5cf1bdf6738  player_two_e
# 83f03274da296a635dc4e19405ed8bf3b8bb19de  player_two_s
# 4dfd2f54bdd79ef7d4d1bcfde26e936cce7e5555  player_two_w
# 退出码 0（8 张源图两两不同，非同一文件）

git hash-object client/Art/Sprites/Player/player_one_idle_e_01.png client/Art/Sprites/Player/player_two_idle_e_01.png client/Art/Sprites/Player/player_one_idle_n_01.png client/Art/Sprites/Player/player_two_idle_n_01.png client/Art/Sprites/Player/player_one_idle_s_01.png client/Art/Sprites/Player/player_two_idle_s_01.png client/Art/Sprites/Player/player_one_idle_w_01.png client/Art/Sprites/Player/player_two_idle_w_01.png
# 3af292e05ac675b60c3e04c2913fbcc58ba65121  player_one_idle_e_01
# f8c0fea2fdf1c2a079174e174fa22ecc5a5bc0aa  player_two_idle_e_01
# 4b992d3d98346f53ecfd0fb97c93eac182c085ef  player_one_idle_n_01
# 463dc524d09397335e52bc909c59d4b53b66abd3  player_two_idle_n_01
# 10d4dc70fbf3f8bf36a91e92c42d0a7c8446a9ec  player_one_idle_s_01
# 9f1f6a18fc6f26988dd51886454c42bd83924db1  player_two_idle_s_01
# fa99d3b7c8acdcf8e1026a7f0f023fea536c60d7  player_one_idle_w_01
# c846c1fb48d1501c05bdb1615deb3d7c70fadb3f  player_two_idle_w_01
# 退出码 0（one / two 帧哈希均不同，非同一文件复制）
```

- **下一轮处理方向**：两套并非同一文件，用户所说「样式一样」是观感雷同（同模型、同前缀配色、同后处理参数，仅一句主体描述不同）。需用户裁定拉开差异的方式（two 套提示词 / 姿态 / 剪影差异、配色或体型微差、加大构图标定差异等），再重出 `player_two_*` 源图与两套帧。

## 4. 反馈④：玩家左方向和下方向样式不太对

- **用户原话**：「玩家左方向和下方向样式不太对」
- **定位**：
  - 主角 w / s 源图：`docs/evidence/art/IT-018-frames/player_one_w.jpg`、`player_one_s.jpg`、`player_two_w.jpg`、`player_two_s.jpg`（4 张；`selection.json` `:98-121` / `:122-145` / `:146-169` / `:170-193`）。
  - 主角 w / s 帧：`client/Art/Sprites/Player/` 下 4 组合 × 6 帧 = 24 张（`player_{one,two}_{idle,walk}_{w,s}_*.png`）。
  - `_hand_offset` 数值（`client/main.gd:649-670`）：

| 表 | n | e | s | w |
|---|---|---|---|---|
| one（表 B-1） | (+11.0, -14.5) | (+14.0, -13.5) | (-12.0, -12.5) | (-15.0, -13.5) |
| two（表 C） | (+2.0, -27.5) | (+4.0, -15.5) | (-8.5, -20.0) | (-11.5, -19.5) |

  - 手部挂点 / 持枪手规则：`art/ART.md:144`（握把块对齐 `player_pos + _hand_offset(dir)`）、`:145`（持枪手 = 朝向侧手：N / E 右手，S / W 左手）、`:146`（按 `hold` 选表 B-1 / 表 C）、`:147-155`（表 B-1）、`:159-167`（表 C）、`:169`（贴手判据）。
  - 方向定义：`art/ART.md:33-41`、`client/main.gd:190`、`:352-358`；w 提示词为 `facing toward the left side of the image`，s 为 `facing toward the bottom of the image`（`selection.json` `:150`/`:174`、`:102`/`:126`）。
- **证据**：

```powershell
(Get-ChildItem client/Art/Sprites/Player -Filter "player_one_*_w_*.png").Count   # 6
(Get-ChildItem client/Art/Sprites/Player -Filter "player_one_*_s_*.png").Count   # 6
(Get-ChildItem client/Art/Sprites/Player -Filter "player_two_*_w_*.png").Count   # 6
(Get-ChildItem client/Art/Sprites/Player -Filter "player_two_*_s_*.png").Count   # 6
# 合计 24 张齐全；退出码 0

git hash-object docs/evidence/art/IT-018-frames/player_one_w.jpg docs/evidence/art/IT-018-frames/player_one_s.jpg docs/evidence/art/IT-018-frames/player_two_w.jpg docs/evidence/art/IT-018-frames/player_two_s.jpg
# 0a6ae22bf3e9e4c74b01c8afca050c15344d77e7  player_one_w
# 46a26e28d1fe476176a0266fb0c6bb669cfbfb00  player_one_s
# 4dfd2f54bdd79ef7d4d1bcfde26e936cce7e5555  player_two_w
# 83f03274da296a635dc4e19405ed8bf3b8bb19de  player_two_s
# 退出码 0（w / s 源图与 n / e 哈希均不同，非镜像 / 旋转复用）
```

- **下一轮处理方向**：左方向（w）与下方向（s）存在的问题属观感层面——源图 w / s 朝向表达与挂点数值（s / w 在左侧且 two 表 dy 与 n / e 相差 7.5–8 px）；需下一轮由用户 / 策划看图确认是源图造型问题还是挂点表（表 B-1 / 表 C）标定问题，再连同视角与 8 方向返工一并修正。

## 5. 遗留①：F8 `CombatBridge.WeaponHold` 回落分支补测

- **定位**：实现 `client/CombatBridge.cs:212-223`（4 个回落分支：`:215-218` 空串 → `"one"`、`:220` 自动补 `weapon.` 前缀、`:221` 未知 id → `string.Empty`、`:222` 非 one/two → `"one"`）；测试 `client/Core.Tests/` 无任何 `WeaponHold` 断言；记录 `.cache/evidence/IT-018/s5-review.md:51`、`docs/handoff/IT-018-directions-two-hold.md:45`。
- **证据**：

```powershell
git grep -n -E "WeaponHold" -- client docs shared
# client/CombatBridge.cs:213:    public string WeaponHold(string weaponId)
# client/main.gd:1080:	var hold := str(_bridge.call("WeaponHold", _weapon_id()))
# docs/handoff/IT-018-directions-two-hold.md:26 / :34 / :45
# 退出码 0

Select-String -Path client/Core.Tests/*.cs -Pattern "WeaponHold"
# 命中 0 条（测试目录无任何 WeaponHold 断言）
```

- **下一轮处理方向**：P3 遗留，不阻塞；在 `client/Core.Tests/RoguelikeConfigTests.cs` 或新测试类补 3–4 条断言（`""→one`、`"pistol"→one`、`"weapon.smg"→two`、`"weapon.unknown"→one`），不改实现。

## 6. 遗留②：`boss_c2_e.jpg` 源图偏糊

- **定位**：源图 `docs/evidence/art/IT-018-frames/boss_c2_e.jpg`（`art/scripts/build_actor_frames.py:41` `SRC_DIR`、`:105-107` `enemy_boss_c2`、`:560-567` `source_names()`）；出帧 `client/Art/Sprites/Boss/enemy_boss_c2_*_{n,e,s,w}_*.png`；记录 `docs/handoff/IT-018-directions-two-hold.md:43`。
- **证据**：

```powershell
Get-Item docs/evidence/art/IT-018-frames/boss_c2_e.jpg | Select-Object Length
# Length=346485
git hash-object docs/evidence/art/IT-018-frames/boss_c2_e.jpg
# 18844776858b16515d66b713b26a22a9272adf70
(Get-ChildItem docs/evidence/art/IT-018-frames -Filter "boss_c2_*.jpg") | Select-Object Name, Length
# boss_c2_e.jpg 346485 / boss_c2_n.jpg 389957 / boss_c2_s.jpg 464641 / boss_c2_w.jpg 364344
# 退出码 0
```

- **下一轮处理方向**：仅记录现状未改源图；若返工，重出 `boss_c2_e.jpg` 并重跑 `build_actor_frames.py --actor enemy_boss_c2`（或 `--actor all --verify` 校验）。

## 7. 遗留③：商人 4 帧冻结基线

- **定位**：帧文件 `client/Art/Sprites/merchant_idle_01..04.png`（`client/main.gd:73` 路径、`:1163-1167` 播放）；冻结基线 `art/scripts/build_actor_frames.py:114-123`（`FROZEN_MERCHANT_MD5` 四个 md5）、`:109-112`（`merchant` 配置 `dirs: False`、`states: (("idle", 4),)`）、`:770-784`（`--verify` 走冻结 md5）、`:719-720`（`--actor all` 不含 merchant）；规格 `art/ART.md:110`、`:119-129`；交接 `docs/handoff/IT-018-directions-two-hold.md:44`。
- **证据**：

```powershell
(Get-ChildItem client/Art/Sprites -Filter "merchant_idle_*.png").Count
# 输出：4
# 退出码 0

Select-String -Path art/scripts/build_actor_frames.py -Pattern "FROZEN_MERCHANT_MD5" | Select-Object -First 2
# 118: FROZEN_MERCHANT_MD5 = {
# （冻结基线 md5 见 :118-123）
```

- **下一轮处理方向**：现行管线量化权重产出 15–22 色，与已提交 13–14 色不同，无法字节复现；重出需另立任务（改 `draw_merchant.py` 或把商人纳入新管线并更新 md5 基线）。当前不要顺手重跑 `--actor all` 之外的覆盖商人的命令。

## 结论摘要

1. 视角：现行全项目为「正上方 90° 垂直俯视」（`art/ART.md:11/13/14/23/24/46/559/571/581`），管线无视角参数，28 张源图全部按 90° 俯视提示词出图；《宝可梦：黑》式 3/4 斜俯视属大改（规格 + 提示词 + 源图 + 管线 + 阈值）。
2. 方向：现为 4 向（`art_checks.py:208`、`build_actor_frames.py:55`、`main.gd:190`），斜向源图 / 帧已全删（`06da09c`）；恢复 8 方向需改 4 处代码 + 重出源图与帧 + 阈值重校准。
3. 单手 / 双手：源图与帧哈希均不同，但同模型、同提示词前缀、同后处理参数（`ACTORS` 仅 prefix 不同），差异仅一句主体描述 → 观感雷同。
4. 左 / 下方向：w / s 源图 4 张、帧 24 张齐全且独立；`_hand_offset` one 表 s/w 在左侧、two 表 n 与 s/w 的 dy 相差 7.5–8 px；手部规则在 `art/ART.md:144-169`。
5. 遗留：`CombatBridge.WeaponHold`（`CombatBridge.cs:213-223`）无单测；`boss_c2_e.jpg` 346485 B；商人 4 帧冻结基线（`build_actor_frames.py:114-123`）。
6. 本轮只记录，未改任何代码 / 素材 / 配置。

## 未决问题

- IT-018 交接 §2 写「删除旧 `.import` 228」，`git show --name-status 06da09c` 实测删除 `.import` 221，差 7 条，需核对统计口径还是漏删。
- 用户「样式一样」「左 / 下方向不对」属观感判断，需人工看图确认具体差异点（造型 / 挂点 / 配色）。
- 《宝可梦：黑》式视角的具体定义（斜俯视角度、Q 版头身比是否保留、场景 / 图块 / 门是否同步改透视）需用户拍板。
- 恢复 8 方向后主角帧朝向 / 枪口 / 子弹方向口径（`art/ART.md:114`）是否同步调整，待下一轮设计确认。
