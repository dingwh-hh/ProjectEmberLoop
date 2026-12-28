# M0 验收判据取证索引

- 日期：2026-12-28
- 仓库：`Project/ProjectEmberLoop`，HEAD `79c0da5775b900faa2b684344f9f2c0e7f8e0f3a`（基线 tag `task/M0-base`）；收口提交 `869eab28a5b03be452e22f0d4e2dbf63cfb2cb83`（AC-E1 第 4 项复跑时点）
- 判据原文：`md/游戏自动化-完整方案.md` §10（AC-M0-1..5、M0 AC-E1/E4/E5/E8）、§2.6（AC-D1..D4）、§4.7（AC-P1）
- 执行口径：全部命令在仓库根执行；每个 AC 一个 txt（命令 + 实际输出 + 退出码 + 判定 + 还原确认）

## 汇总表

| AC | 类型 | 结果 | 证据文件 | 关键观察 |
|---|---|---|---|---|
| AC-M0-1 | 正常 | PASS | `AC-M0-1.txt` | Godot 4.8 无头 autoplay 打完一局（`result= Won kills= 10`，exit 0）；`run_end` 计数 5（≥1）；`run_end duration_ms= 26480`（<300000） |
| AC-M0-2 | 正常 | PASS | `AC-M0-2.txt` | `dotnet test --filter "FullyQualifiedName~Combat"`：`Passed! - Failed: 0, Passed: 20`；stdout 含 `enemy_hurt_hp= 20`、`hp_from_config= True` |
| AC-M0-3 | 失败 | PASS | `AC-M0-3.txt` | 改坏一条断言 → `Failed: 1`、exit 1；还原后 → `Failed: 0`、`Passed!`、exit 0 |
| AC-M0-4 | 契约 | PASS | `AC-M0-4.txt` | `client\Core` 中 `Godot` 命中 0；`dotnet test` `Passed!`、`Failed: 0` |
| AC-M0-5 | 边界 | PASS | `AC-M0-5.txt` | stdout 含 `hp_floor= 0`、`hit_after_death= 0`、`killed= True` |
| AC-E1 | 正常 | PASS | `AC-E1.txt` | 5 个产物路径全 `True`；`schema OK`；`Passed! Failed: 0 Passed: 20`；`git status --porcelain` 空输出（收口提交 `869eab2` 后复跑） |
| AC-E4 | 失败 | PASS | `AC-E4.txt` | 放入 `Enemy Hit.png` 后：命名非法计数 `1`、`png_files= 2 missing_import= 1`；删除后：`0`、`png_files= 1 missing_import= 0`；目录逐文件哈希一致 |
| AC-E5 | 边界 | PASS | `AC-E5.txt` | `enemies=[]` → `should be non-empty`；`damage=1000` → `greater than the maximum of 999`；还原 → `schema OK` |
| AC-E8 | 契约 | PASS | `AC-E8.txt` | `json_files= 1 missing_schema= 0`；`docs\design\*.md` 中 `shared/data/` 命中 15（>0） |
| AC-D1 | 正常 | PASS | `AC-D1.txt` | `Test-Path docs\design\enemy-hurt.md` = `True`；`schema OK`；`missing_fields= 0`；`forbidden_hits= 0` |
| AC-D2 | 失败 | PASS | `AC-D2.txt` | `weapon.damage` 改字符串 `"10"` → `'10' is not of type 'integer'`；还原 → `schema OK` |
| AC-D3 | 边界 | PASS | `AC-D3.txt` | `weapon` 加 `"debug": true` → `Additional properties are not allowed`；还原 → `schema OK` |
| AC-D4 | 契约 | PASS | `AC-D4.txt` | 删 `关联配置：` 行 → `missing_fields= 1`；还原 → `0`；写入 `Godot` → `forbidden_hits= 1`；还原 → `0` |
| AC-P1 | 正常 | PASS | `AC-P1.txt` | `dotnet test` `Passed! Failed: 0 Passed: 20`；`schema OK`；`Godot` 命中 0 |

合计 14 个 txt：PASS 14 条（AC-E1 第 4 项已于收口提交 `869eab2` 后复跑，`git status --porcelain` 空输出）。

## 破坏性分支还原确认

| AC | 临时改动文件 | 还原方式 | 还原确认 |
|---|---|---|---|
| AC-M0-3 | `client/Core.Tests/CombatLoopTests.cs` | 改前复制原字节备份，改后按备份覆盖（刷新 mtime 触发重编译） | sha256 `1132540A…5543` 改前=还原后；`git diff -- <文件>` 无输出（该文件未跟踪） |
| AC-E5 / AC-D2 / AC-D3 | `shared/data/combat.json` | 改前复制原字节备份，每步后按备份覆盖 | sha256 `4A804C8B…D0DA1` 改前=还原后；`git diff -- shared/data/combat.json` 与改动前逐字节一致（含 M0-B4 既有未提交改动） |
| AC-D4 | `docs/design/enemy-hurt.md` | 改前复制原字节备份，每步后按备份覆盖 | sha256 `F50E7D03…7523` 改前=还原后；`git diff -- docs/design/enemy-hurt.md` 与改动前逐字节一致（含 M0-B5 既有未提交改动） |
| AC-E4 | `client/Art/Sprites/Enemy Hit.png` | 放入后删除（未生成 `.import`） | 目录清单与逐文件 sha256 前后一致；`Enemy Hit.png` 已不存在 |

备份文件位于仓库外临时目录 `C:\Users\b1229\AppData\Local\Temp\opencode\m0-b8\backup\`。

## 备注

1. `dotnet test` 默认输出为中文（`已通过! - 失败: 0，通过: 20`）；证据中同时记录了 `DOTNET_CLI_UI_LANGUAGE=en` 的同一命令输出（`Passed! - Failed: 0, Passed: 20`），以满足判据字面值 `Passed!` / `Failed: 0`。
2. `enemy_hurt_hp= 20` 等标记行由 `client/Core.Tests/Directory.Build.targets`（`AfterTargets="VSTest"`）在测试汇总行之后打印，故 stdout 末行为标记行，`Passed!` 汇总行在其上一行。
3. AC-M0-1 使用 `main.gd` 注明的无头自动对局入口 `& $g --headless --path client -- --autoplay` 跑完整一局；该次运行向 `client\Logs\run.log` 追加 1 行（该文件被 `.gitignore` 的 `*.log` 忽略，不计入改动面）。
4. AC-E5 / AC-D2 / AC-D3 的 python 命令设置了 `PYTHONIOENCODING=utf-8`，仅用于让控制台输出正确解码，命令本身与方案 §2.4 ① 一致（各证据文件已注明）。
5. AC-M0-3 还原后需刷新文件 mtime 才会触发 MSBuild 重新编译（`Copy-Item` 保留旧时间戳会导致增量构建跳过编译）。
