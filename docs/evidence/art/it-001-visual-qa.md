# IT-001 S6 视觉 QA 证据（任务 L1：导入复跑 + 自动对局 + 录帧取证）

- 日期：2026-12-29
- 范围：`.cache/iterations/IT-001-contract.md` 视觉 QA 触发项；`docs/design/roguelike-assets.md` 0.4.0
- 环境：Godot `4.8.stable.mono.official.6b1d9928d`（`godot --version`）；Python 3 + Pillow（帧分析）
- 结论：import exit 0（7 张角色素材重新导入，`.import` 内容无改动）；autoplay exit 0（Won，0 个错误关键字）；录帧 20 帧 1152×648 非空、20 个唯一 md5、19/19 相邻帧变化；**分辨率 1152×648 与契约 320×480 口径不一致（如实记录）**；人工视觉确认项未覆盖（待人工看截图）。

## 1. Godot 导入复跑

### 1.1 命令与退出码

```powershell
godot --headless --path client --import
```

- 退出码：`0`
- 关键输出：`_update_scan_actions` 扫描 7 张 png（`enemy_a_hit_01`、`enemy_boss_c1_hit_01`、`enemy_boss_c2_hit_01`、`enemy_b_hit_01`、`enemy_c_hit_01`、`merchant_idle_01`、`player_idle_01`）；`reimport` 7 steps；`DONE reimport`。

### 1.2 `.import` 是否被刷新

- 刷新情况：上述 7 个 `.png.import` 的 mtime 由 18:54:08 更新为 19:23:21；`client/.godot/imported/` 新增 7 个 `.md5`。
- 内容变更：`git status --short -- client/Art/Sprites` 仅显示既有 2 个未跟踪文件 `?? enemy_boss_c1_hit_01.png.import`、`?? enemy_boss_c2_hit_01.png.import`（运行前已为 `??`），无 `M`、无本次新增的 `.import`；即刷新仅重写时间戳/缓存，`.import` 内容未变。
- 必要连带：无（未手改 `.import`）。

## 2. 自动对局（--autoplay）

### 2.1 命令与退出码

```powershell
godot --headless --path client -- --autoplay
```

- 退出码：`0`
- 关键输出：`autoplay run_end duration_ms= 162580 result= Won`；`autoplay run_end result= Won rooms_cleared= 7 level_ups= 9 skills_picked= 9 buffs_picked= 9 merchant_buys= 4`

### 2.2 错误关键字检查

| 检查面 | 模式 | 命中数 |
|---|---|---|
| stdout | `SCRIPT ERROR` / `Parse Error` / `ERROR:` | 0 |
| `client/Logs/run.log`（43 行） | `SCRIPT ERROR` / `Parse Error` / `ERROR:` | 0 |

- 结论：stdout 与 `client/Logs/run.log` 均无 `SCRIPT ERROR` / `Parse Error` / `ERROR:`。

## 3. 视觉 QA 录帧

### 3.1 命令与退出码

```powershell
# 首次（相对路径）失败，记录如下
godot --path client --rendering-driver opengl3 --write-movie .cache/shots/IT-001/frame.png --quit-after 20 --fixed-fps 10
# 退出码 -1073741819（CrashHandlerException: signal 11，0 帧落盘）

# 复跑（绝对路径）成功
godot --path client --rendering-driver opengl3 --write-movie <abs>/.cache/shots/IT-001/frame.png --quit-after 20 --fixed-fps 10
```

- 成功运行退出码：`0`
- 关键输出：`Movie Maker mode enabled, recording movie in 1152×648 @ 10 FPS...`；`Done recording movie at path: ...\.cache\shots\IT-001\frame.png`；`20 frames at 10 FPS (movie length: 00:00:02:00)`。
- 说明：首次相对路径触发引擎崩溃（signal 11，无帧落盘），改用绝对路径后成功；崩溃原因未定位（属引擎/路径行为，不在本任务改动面）。

### 3.2 帧断言

| 断言 | 结果 |
|---|---|
| 帧数 | 20（`frame00000000.png` ~ `frame00000019.png`），另有 `frame.wav` 1 个，共 21 文件 |
| 各帧尺寸 | 全部 1152×648（与契约 320×480 口径不一致，如实记录；`client/project.godot` 未配置窗口尺寸，使用 Godot 默认 1152×648） |
| 非空（像素非全同） | 通过：首帧 RGB extrema = R(0,253) G(4,252) B(0,255) |
| 唯一帧 hash 数 | 20 / 20（md5 全部不同） |
| 相邻帧变化数 | 19 / 19（所有相邻对 md5 均不同） |

### 3.3 相邻帧 md5 列表

| # | md5 |
|---|---|
| 0 | 73503c890986e61eb9ef4a4e1a18a70c |
| 1 | 6295330488a803d1a9d011391f6cd923 |
| 2 | eebda04900904f96bad5a9cd5e210b00 |
| 3 | aae06a503329bd2e62f9595020e2ee2c |
| 4 | 38f35840f9e6fa1d9f6e2190191d2921 |
| 5 | 942bf9320d0d35c122787acb690c2c18 |
| 6 | e1b42cc687a56ec717ccb22b557477ab |
| 7 | 14a02f292f62dfc293f85c411970fda4 |
| 8 | fb1ded48929cfb0c665b14e4e390d524 |
| 9 | a658eb5fe2578140987d3a789e8d03ec |
| 10 | 445e7e47b06163ad42607815d6ee381b |
| 11 | ec7cddad5d34c48e5fdd1f129e1c5213 |
| 12 | 3026d82573c635636168e0b1ca7f70ce |
| 13 | fca9aeae71bf7c012daf9a5e111be349 |
| 14 | 7a0ce8e4dc759e5bf9409ad067958eb9 |
| 15 | 9d14ef05932199ed5e806985a3c56423 |
| 16 | 14e4dce13ce42240db3ada56d6d42756 |
| 17 | dd8f2e8a136f86dd24915a4f228a70a3 |
| 18 | 0ca0120a40811a20d56b15ac8b210298 |
| 19 | 203a2a098a44fd19bb5757b9289416f2 |

### 3.4 截图路径

- `.cache/shots/IT-001/frame00000000.png` ~ `.cache/shots/IT-001/frame00000019.png`（本地，不入库）
- `.cache/shots/IT-001/frame.wav`

## 4. 未覆盖项

- 人工视觉确认（画面正确性、UI 排布、素材观感、角色素材重出后的视觉效果）：**未覆盖（待人工看截图）**——AI 不能看图。
- 320×480 与 1152×648 分辨率口径差异待确认（是否需要在 `client/project.godot` 配置窗口尺寸属构建/业务域，本任务未改）。
