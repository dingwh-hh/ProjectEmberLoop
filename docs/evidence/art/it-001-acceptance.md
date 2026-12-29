# IT-001 S4 导入与验收证据（任务 H6：Godot 导入 + 验收）

- 日期：2026-12-29
- 范围：契约 `.cache/iterations/IT-001-contract.md` AC-1 ~ AC-1.8；`docs/design/roguelike-assets.md` 0.4.0 §12.1 AC-A1..A8；`docs/design/roguelike-core.md` §8.3 AC-B1
- 环境：Godot `4.8.stable.mono.official.6b1d9928d`（`godot --version`）；Python + Pillow；.NET 10（`dotnet test`）；`art-pipeline/scripts/`（仓库外）
- 结论：`godot --headless --path client --import` 退出码 0，生成 24 个新 `.png.import`（2 Boss + 10 Tiles + 12 UI），既有 21 个 `.png.import` 未被刷新；AC-1 ~ AC-1.8 全部通过。

## 1. Godot 导入

### 1.1 命令与退出码

```powershell
godot --headless --path client --import
```

- 退出码：`0`
- 关键输出：`_update_scan_actions` 扫描 45 张 png（Tiles 10、UI 12、Boss 2、既有 21）；`reimport` 45 steps；`DONE`。

### 1.2 生成的 24 个新 `.png.import`

| 目录 | 数量 | 文件 |
|---|---|---|
| `client/Art/Sprites/` | 2 | `enemy_boss_c1_hit_01.png.import`、`enemy_boss_c2_hit_01.png.import` |
| `client/Art/Sprites/Tiles/` | 10 | `tile_street_decor_01.png.import`、`tile_street_decor_02.png.import`、`tile_street_floor_01.png.import`、`tile_street_floor_02.png.import`、`tile_street_wall_01.png.import`、`tile_subway_decor_01.png.import`、`tile_subway_decor_02.png.import`、`tile_subway_floor_01.png.import`、`tile_subway_floor_02.png.import`、`tile_subway_wall_01.png.import` |
| `client/Art/Sprites/UI/` | 12 | `ui_choice_badge.png.import`、`ui_choice_card.png.import`、`ui_end_banner_defeat.png.import`、`ui_end_banner_victory.png.import`、`ui_end_panel.png.import`、`ui_hud_bar_fill_hp.png.import`、`ui_hud_bar_fill_xp.png.import`、`ui_hud_bar_frame.png.import`、`ui_hud_boss_bar_fill.png.import`、`ui_hud_boss_bar_frame.png.import`、`ui_shop_panel.png.import`、`ui_shop_row.png.import` |

- 结构校验：`new_import_files= 24`、`new_import_ok= 24`（均含 `importer="texture"`、`uid="uid://..."`、`.ctex` 路径，`source_file` 与相对路径一致）；`all_imports= 45`。
- 缓存：`client/.godot/` 命中 `.gitignore:2`（`client/.godot/`），不进入 git 改动。

### 1.3 既有 21 个 `.png.import` 是否被刷新

- 结论：**未被刷新**。`git status --short -- "client/Art/Sprites/*.import"` 仅列出 24 个 `??`（未跟踪新文件），无 `M`；`git diff --stat -- "client/Art/Sprites/*.import"` 输出为空。
- 因此本任务无「必要连带」项（契约「必要连带准入」第 1 条未触发）。

### 1.4 导入后 `git status --short`

```
 M .opencode/loop/iter-loop.mjs
 M .opencode/loop/test/iter-loop.test.mjs
 M art/ART.md
 M client/Art/Sprites/buff_armor.png
 M client/Art/Sprites/buff_max_hp.png
 M client/Art/Sprites/buff_move_speed_percent.png
 M client/Art/Sprites/enemy_a_hit_01.png
 M client/Art/Sprites/enemy_b_hit_01.png
 M client/Art/Sprites/enemy_c_hit_01.png
 M client/Art/Sprites/merchant_idle_01.png
 M client/Art/Sprites/player_idle_01.png
 M client/Art/Sprites/skill_armor.png
 M client/Art/Sprites/skill_damage_percent.png
 M client/Art/Sprites/skill_fire_rate_percent.png
 M client/Art/Sprites/skill_gold_gain_percent.png
 M client/Art/Sprites/skill_life_on_kill.png
 M client/Art/Sprites/skill_max_hp.png
 M client/Art/Sprites/skill_move_speed_percent.png
 M client/Art/Sprites/skill_pierce.png
 M client/Art/Sprites/skill_projectile_count.png
 M client/Art/Sprites/skill_xp_gain_percent.png
 M client/Art/Sprites/weapon_pistol.png
 M client/Art/Sprites/weapon_shotgun.png
 M client/Art/Sprites/weapon_smg.png
 M docs/design/combat-loop.md
 M docs/design/enemy-hurt.md
 M docs/design/roguelike-assets.md
 M docs/design/roguelike-core.md
 M docs/evidence/scheduler/ac-changelog.jsonl
 M docs/evidence/scheduler/audit.jsonl
 M scheduler/spec/ac.manifest.json
 M version.json
?? .delegations/IT-001-S4-import.md
?? .delegations/T-STAGE3A-FILTER-COMBAT.md
?? .delegations/T-STAGE3A-FILTER-FULL.md
?? .delegations/T-STAGE3A-FILTER-ROGUELIKE.md
?? .delegations/T-STAGE3A-REDISPATCH-attempt2.md
?? .delegations/h3-tmp/
?? .delegations/research/
?? .delegations/stage3b-tmp/
?? .delegations/stage3c-tmp/
?? client/Art/Sprites/Tiles/
?? client/Art/Sprites/UI/
?? client/Art/Sprites/enemy_boss_c1_hit_01.png
?? client/Art/Sprites/enemy_boss_c1_hit_01.png.import
?? client/Art/Sprites/enemy_boss_c2_hit_01.png
?? client/Art/Sprites/enemy_boss_c2_hit_01.png.import
?? docs/evidence/art/it-001-art-characters.md
?? docs/evidence/art/it-001-art-icons.md
?? docs/evidence/art/it-001-art-tiles.md
?? docs/evidence/art/it-001-art-ui.md
```

（`client/Art/Sprites/Tiles/`、`client/Art/Sprites/UI/` 为未跟踪目录，目录内为 10 + 10、12 + 12 个 png / `.png.import` 文件，`git ls-files --others --exclude-standard` 已逐文件列出。）

## 2. AC-1 ~ AC-1.8 逐项结果

| # | 判据 | 命令（摘要） | 关键输出 | 退出码 | 结论 |
|---|---|---|---|---|---|
| AC-1 | AC-A3 / AC-A5 / AC-A7 / AC-A8 十项观察值 | §12.1 四条命令 | `png_files= 45`、`missing_import= 0`、`enemy_pngs= 5`、`enemy_imports_ok= 5`、`icons_32= 13`、`weapons_64x32= 3`、`chars_64= 5`、`tiles_32= 10`、`ui_ok= 12`、`boss_128= 2` | 0 | 通过 |
| AC-1.1 | `godot --headless --path client --import` 退出 0 且 `.import` 全生成 | 见 §1.1 + AC-A3 | 退出码 0；`png_files= 45`、`missing_import= 0` | 0 | 通过 |
| AC-1.2 | 06-pixelize 对不存在源图 / 错误尺寸源图：退出非 0 且不生成输出 | 见 §2.2 | 两次 `EXIT=1`；`out_exists_after_fail= False`；源图 SHA256 不变 | 1（预期非 0） | 通过 |
| AC-1.3 | 45 张 RGBA / alpha 仅 {0,255} / 非空 | 见 §2.3 | `rgba_ok= 45`、`alpha_binary_ok= 45`、`nonempty= 45`、`bad= 0` | 0 | 通过 |
| AC-1.4 | 10 张图块 2×2 无缝 | `07-tile-seamless.py check --src client/Art/Sprites/Tiles` | 10 张 `PASS`（`seam_h=0.0 seam_v=0.0 ratio_h=0.0 ratio_v=0.0`）；`tiles_checked= 10 seamless_ok= 10` | 0 | 通过 |
| AC-1.5 | 12 张界面画布与 §9 清单一致 | `08-ui-build.py check --dir client/Art/Sprites/UI` | 12 张 `OK`；`ui_missing= 0`、`ui_size_mismatch= 0`、`ui_sizes_ok= 12`、`ui_sizes_total= 12` | 0 | 通过 |
| AC-1.6 | `git diff --name-only` 改动 ⊆ 允许清单；禁用路径无改动 | 见 §3 | 禁用路径 `git status --porcelain` 命中 0；清单外仅外来/他任务文件（见 §3.2） | 0 | 通过（见 §3 说明） |
| AC-1.7 | AC-A1 / A2 / A4 / A6 + AC-B1 设计口径 | §12.1 与 §8.3 命令 | `forbidden_old= 0`、`has_all= 1`、`total_45= 1`、`enemy_listed= 1`、`boss_listed= 1`、`player_listed= 1`、`boss_room= 1`、`old_slogan_hits= 0`（另 `art_exists= 1`、`has_pixel= 1`、`has_64= 1`、`has_32= 1`、`has_neon_palette= 1`、`assets_doc= 1`、`boss_ids= 1`、`boss_phase= 1`、`boss_reward_relax= 1`） | 0 | 通过 |
| AC-1.8 | `dotnet test client\Core.Tests\Core.Tests.csproj` 47 通过 0 失败 | 见 §2.6 | `已通过! - 失败: 0，通过: 47，已跳过: 0，总计: 47` | 0 | 通过 |

### 2.1 AC-1 / AC-1.7 / AC-1.1（AC-A1..A8 与 AC-B1 命令原文与输出）

AC-A1（`art/ART.md` 规格）：
```powershell
python -c "t=open('art/ART.md',encoding='utf-8').read(); bad=['不使用像素风','禁止高饱和霓虹','禁止场景地板','禁止 UI']; print('art_exists= 1'); print('has_pixel= %d'%int('像素' in t)); print('has_64= %d'%int(('64 × 64' in t) or ('64×64' in t))); print('has_32= %d'%int(('32 × 32' in t) or ('32×32' in t))); print('has_neon_palette= %d'%int('霓虹色板' in t)); print('forbidden_old= %d'%sum(t.count(b) for b in bad))"
```
输出：`art_exists= 1` / `has_pixel= 1` / `has_64= 1` / `has_32= 1` / `has_neon_palette= 1` / `forbidden_old= 0`（EXIT=0）

AC-A2（契约总表）：
```powershell
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); ks=['skill_','buff_','merchant_idle_01','player_idle_01','weapon_','enemy_a_hit_01','enemy_boss_c1','tile_street_floor_01','ui_choice_card']; print('assets_doc= 1'); print('has_all= %d'%int(all(k in t for k in ks))); print('total_45= %d'%int('| 45 |' in t))"
```
输出：`assets_doc= 1` / `has_all= 1` / `total_45= 1`（EXIT=0）

AC-A3（落盘配对）：
```powershell
python -c "import glob,os; fs=glob.glob('client/Art/Sprites/**/*.png',recursive=True); miss=[f for f in fs if not os.path.exists(f+'.import')]; print('png_files= %d'%len(fs)); print('missing_import= %d'%len(miss))"
```
输出：`png_files= 45` / `missing_import= 0`（EXIT=0）

AC-A4（敌人与 Boss 清单）：
```powershell
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); e=all(k in t for k in ['enemy_a_hit_01','enemy_b_hit_01','enemy_c_hit_01']); b=all(k in t for k in ['enemy.boss_c1','enemy.boss_c2','enemy_boss_c1_hit_01','enemy_boss_c2_hit_01']); print('enemy_listed= %d'%int(e)); print('boss_listed= %d'%int(b))"
```
输出：`enemy_listed= 1` / `boss_listed= 1`（EXIT=0）

AC-A5（敌人与 Boss 落盘）：
```powershell
python -c "import os; fs=['client/Art/Sprites/enemy_%s_hit_01.png'%x for x in 'abc']+['client/Art/Sprites/enemy_boss_c%d_hit_01.png'%n for n in (1,2)]; print('enemy_pngs= %d'%sum(1 for f in fs if os.path.exists(f))); print('enemy_imports_ok= %d'%sum(1 for f in fs if os.path.exists(f) and os.path.exists(f+'.import')))"
```
输出：`enemy_pngs= 5` / `enemy_imports_ok= 5`（EXIT=0）

AC-A6（主角清单）：
```powershell
python -c "t=open('docs/design/roguelike-assets.md',encoding='utf-8').read(); print('player_listed= %d'%int('player_idle_01' in t))"
```
输出：`player_listed= 1`（EXIT=0）

AC-A7（现有 21 张画布）：
```powershell
python -c "from PIL import Image; import glob,os; s=glob.glob('client/Art/Sprites/*.png'); sz=lambda f: Image.open(f).size; icons=[f for f in s if os.path.basename(f).startswith(('skill_','buff_'))]; w=[f for f in s if os.path.basename(f).startswith('weapon_')]; c=[f for f in s if os.path.basename(f) in ('merchant_idle_01.png','player_idle_01.png','enemy_a_hit_01.png','enemy_b_hit_01.png','enemy_c_hit_01.png')]; print('icons_32= %d'%sum(1 for f in icons if sz(f)==(32,32))); print('weapons_64x32= %d'%sum(1 for f in w if sz(f)==(64,32))); print('chars_64= %d'%sum(1 for f in c if sz(f)==(64,64)))"
```
输出：`icons_32= 13` / `weapons_64x32= 3` / `chars_64= 5`（EXIT=0）

AC-A8（新增 24 张画布）：
```powershell
python -c "from PIL import Image; import glob,os; d='client/Art/Sprites/'; ok=lambda f,wh: os.path.exists(f) and Image.open(f).size==wh; tiles=glob.glob(d+'Tiles/*.png'); print('tiles_32= %d'%sum(1 for f in tiles if Image.open(f).size==(32,32))); ui={'ui_hud_bar_frame':(128,16),'ui_hud_bar_fill_hp':(64,8),'ui_hud_bar_fill_xp':(64,8),'ui_hud_boss_bar_frame':(160,16),'ui_hud_boss_bar_fill':(64,8),'ui_choice_card':(96,128),'ui_choice_badge':(16,16),'ui_shop_panel':(160,128),'ui_shop_row':(128,16),'ui_end_panel':(128,96),'ui_end_banner_victory':(128,32),'ui_end_banner_defeat':(128,32)}; print('ui_ok= %d'%sum(1 for k,v in ui.items() if ok(d+'UI/'+k+'.png',v))); print('boss_128= %d'%sum(1 for n in (1,2) if ok(d+'enemy_boss_c%d_hit_01.png'%n,(128,128))))"
```
输出：`tiles_32= 10` / `ui_ok= 12` / `boss_128= 2`（EXIT=0）

AC-B1（`docs/design/roguelike-core.md` §8.3）：
```powershell
python -c "t=open('docs/design/roguelike-core.md',encoding='utf-8').read(); print('boss_room= %d'%int(('boss' in t) and ('Boss 房' in t))); print('boss_ids= %d'%int(('enemy.boss_c1' in t) and ('enemy.boss_c2' in t))); print('boss_phase= %d'%int(('phase1Attacks' in t) and ('phase2Attacks' in t))); print('boss_reward_relax= %d'%int(('enemyRewards[]' in t) and ('1–8' in t))); bad=['不做'+' Boss','不做'+' Boss 专属行为']; print('old_slogan_hits= %d'%sum(t.count(b) for b in bad))"
```
输出：`boss_room= 1` / `boss_ids= 1` / `boss_phase= 1` / `boss_reward_relax= 1` / `old_slogan_hits= 0`（EXIT=0）

### 2.2 AC-1.2 失败路径（06-pixelize.py）

```powershell
# a) 不存在源图
python art-pipeline/scripts/06-pixelize.py --src client/Art/Sprites/__no_such_source__.png --out $env:TEMP\it001-ac12-missing-src-out.png --size 32x32
# b) 错误尺寸源图（目标 64x64 > 源 32x32）
python art-pipeline/scripts/06-pixelize.py --src client/Art/Sprites/Tiles/tile_street_floor_01.png --out $env:TEMP\it001-ac12-big-target-out.png --size 64x64
```

- a) stderr `源文件不存在: client\Art\Sprites\__no_such_source__.png`，`EXIT=1`，`out_exists_after_fail= False`
- b) stderr `尺寸非法: 目标 64x64 大于源图 32x32（仅支持降采样）`，`EXIT=1`，`out_exists_after_fail= False`
- 源图 `tile_street_floor_01.png` SHA256 = `F3F219239125B7A7370AA425EE20BDA6660523BB2BF46A426535EA37EC39645F`（未被覆盖；两次输出路径均在系统临时目录，不落仓库）

### 2.3 AC-1.3 格式断言（45 张 RGBA / 二值 alpha / 非空）

```python
import glob
from PIL import Image
fs = sorted(glob.glob('client/Art/Sprites/**/*.png', recursive=True))
rgba_ok = alpha_binary_ok = nonempty = 0
bad = []
for f in fs:
    im = Image.open(f)
    if im.mode == 'RGBA':
        rgba_ok += 1
        vals = set(im.getchannel('A').getdata())
        if vals <= {0, 255}:
            alpha_binary_ok += 1
        if 255 in vals:
            nonempty += 1
        if not (vals <= {0, 255}) or 255 not in vals:
            bad.append((f, im.size, sorted(vals)))
    else:
        bad.append((f, im.mode, None))
print('png_total= %d' % len(fs))
print('rgba_ok= %d' % rgba_ok)
print('alpha_binary_ok= %d' % alpha_binary_ok)
print('nonempty= %d' % nonempty)
print('bad= %d' % len(bad))
```

输出：
```
png_total= 45
rgba_ok= 45
alpha_binary_ok= 45
nonempty= 45
bad= 0
```
EXIT=0（另 Pillow 提示 `Image.Image.getdata is deprecated` 警告，不影响结果）

### 2.4 AC-1.4 图块无缝（07-tile-seamless.py）

```powershell
python art-pipeline/scripts/07-tile-seamless.py check --src client/Art/Sprites/Tiles
```

输出：10 张 `PASS <文件名> seam_h=0.0 seam_v=0.0 ratio_h=0.0 ratio_v=0.0`；汇总 `tiles_checked= 10 seamless_ok= 10`；EXIT=0。

### 2.5 AC-1.5 界面尺寸（08-ui-build.py）

```powershell
python art-pipeline/scripts/08-ui-build.py check --dir client/Art/Sprites/UI
```

输出：12 张 `OK <文件名> <宽>x<高> mode=RGBA`（128x16 / 64x8 / 64x8 / 160x16 / 64x8 / 96x128 / 16x16 / 160x128 / 128x16 / 128x96 / 128x32 / 128x32）；`ui_missing= 0`、`ui_size_mismatch= 0`、`ui_sizes_ok= 12`、`ui_sizes_total= 12`；EXIT=0。

### 2.6 AC-1.8 回归（dotnet test）

```powershell
dotnet test client\Core.Tests\Core.Tests.csproj
```

输出关键行：`已通过! - 失败: 0，通过: 47，已跳过: 0，总计: 47，持续时间: 89 ms - Core.Tests.dll (net10.0)`；EXIT=0。

## 3. AC-1.6 改动清单与契约允许清单比对

### 3.1 禁用路径检查

```powershell
git status --porcelain -- shared client/Core client/project.godot "*.cs" "*.gd"
```

输出为空（命中 0）：`shared/**`、`client/Core/**`、`client/**/*.cs` / `*.gd`、`client/project.godot` 无改动。

### 3.2 `git diff --name-only` 与允许清单比对

`git diff --name-only` 共 32 条，逐条归属：

| 归属 | 文件 | 判定 |
|---|---|---|
| 契约允许（已跟踪修改） | `art/ART.md`、`docs/design/roguelike-assets.md`、`docs/design/roguelike-core.md`、`docs/design/combat-loop.md`、`docs/design/enemy-hurt.md`、`version.json` | 允许 |
| 契约允许（21 张现有素材同名覆盖） | `client/Art/Sprites/` 下 21 张：`skill_*` 10、`buff_*` 3、`merchant_idle_01.png`、`player_idle_01.png`、`weapon_*` 3、`enemy_a/b/c_hit_01.png` | 允许 |
| 契约「外来改动」（不提交、保持原样） | `.opencode/loop/iter-loop.mjs`、`.opencode/loop/test/iter-loop.test.mjs` | 外来 |
| **不在契约允许清单、非本任务带入** | `docs/evidence/scheduler/ac-changelog.jsonl`、`docs/evidence/scheduler/audit.jsonl`、`scheduler/spec/ac.manifest.json` | 清单外（开工前已为 `M`，H6 未触碰；交主 Agent 归类） |

未跟踪新增（`git ls-files --others --exclude-standard`）与本任务相关部分：

| 归属 | 文件 | 判定 |
|---|---|---|
| 契约允许（`new:` / `new-files-only:`） | `client/Art/Sprites/enemy_boss_c1_hit_01.png` + `.png.import`、`enemy_boss_c2_hit_01.png` + `.png.import`；`client/Art/Sprites/Tiles/`（10 png + 10 `.png.import`）；`client/Art/Sprites/UI/`（12 png + 12 `.png.import`）；`docs/evidence/art/*.md`（含本文件） | 允许 |
| 契约「外来改动」（`.delegations/**` 本地材料） | `.delegations/IT-001-S4-import.md`、`.delegations/T-STAGE3A-FILTER-*.md`、`.delegations/T-STAGE3A-REDISPATCH-attempt2.md`、`.delegations/h3-tmp/`、`.delegations/research/`、`.delegations/stage3b-tmp/`、`.delegations/stage3c-tmp/` | 外来（不入库） |

- 结论：本任务（H6）改动 = 24 个新 `.png.import` + `docs/evidence/art/it-001-acceptance.md`，均在契约允许清单内；无必要连带项；契约允许清单之外仅外来/他任务文件（见上表），H6 未改动其中任何文件。

## 4. 未解决项 / 备注

1. `docs/evidence/scheduler/ac-changelog.jsonl`、`docs/evidence/scheduler/audit.jsonl`、`scheduler/spec/ac.manifest.json` 在 H6 开工前已是 `M` 状态（调度/门禁侧文件，非本任务写入范围），不属于 IT-001 契约允许清单；未处理，需主 Agent 归类（另任务/外来）。
2. AC-1.2 的两次失败测试输出路径在系统临时目录（`$env:TEMP`），不在仓库内；验证完成后未产生任何输出文件。
3. Godot 导入仅生成 24 个新 `.png.import`，既有 21 个 `.png.import` 零改动；`client/.godot/` 被 `.gitignore` 忽略，不产生仓库改动。
