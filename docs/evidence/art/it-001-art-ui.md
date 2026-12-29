# IT-001 S4 任务H5：界面素材（12 张）产出证据

- 日期：2026-12-29
- 契约：`docs/design/roguelike-assets.md` 0.4.0 §9.2；`art/ART.md` 2.0.0 §1/§2/§3/§4/§6/§7
- 交付目录：`client/Art/Sprites/UI/`（12 张 PNG；未手写 `.import`，由引擎导入生成）
- 风格：像素霓虹赛博；深色底板 + 霓虹描边（品红 / 青 / 电光紫 / 霓虹黄 / 霓虹绿 / 霓虹红）；正面无透视；只出底板 / 边框 / 徽标，不含文字

## 1. 出图环境与参数

| 项 | 值 |
|---|---|
| ComfyUI | `http://127.0.0.1:8188`（`/system_stats` 200，0.48.0） |
| 工作流 | `D:/dingwenhao/workbuddy/游戏服务器/art-pipeline/workflows/txt2img-sdxl-v3.json`（API 格式） |
| 提示词套 | 套3 界面：节点 32 / 33 文本写入节点 6 / 7；界面素材断开 ControlNet（节点 3 的 positive/negative 直连节点 6 / 7） |
| 模型 | `sd_xl_base_1.0.safetensors` + `pixel-art-xl.safetensors`（strength 0.9）+ ControlNet Union（未启用） |
| 采样 | KSampler：steps 24、cfg 7.0、dpmpp_2m + karras、denoise 1.0 |
| 出图尺寸 | 按目标画布比例生成 768 宽级（行高 256/384/512/608/768 见第 2 节） |
| 调用方式 | `POST http://127.0.0.1:8188/prompt` + 轮询 `GET /history/{prompt_id}`；输出落 `art-pipeline/ComfyUI/output/`，文件名前缀 `ui-h5-*` |
| 迭代轮次 | 共 4 轮（r1–r4）：**144 张**候选（每张素材至少对比 4 个 seed，实际 4–16 个；另前期比例试拍 4 张） |

- 负向词统一含：`photorealistic, realistic, 3d render, plastic, smooth gradient, blurry, low quality, anti-aliasing, text, watermark, logo, signature, letters, numbers, scene, background, multiple panels, character` + 各素材追加项（`icon, controller, buttons, ...`）。
- 原图保留在 `art-pipeline/ComfyUI/output/`，中间裁切件仅在临时目录，未入仓。

## 2. 种子对比与选图（12 张）

| # | 资产名 | 画布 | 对比轮次 / seeds（seed 范围） | 选用 seed | 来源文件名 | 选用理由 / 处理要点 |
|---|---|---|---|---|---|---|
| 1 | `ui_hud_bar_frame` | 128×16 | r1 5201–5204（768×96）；r2 5401–5404（768×512）；r3 5541–5544（768×384） | 5401 | `ui-h5-r2-ui_hud_bar_frame_00001_.png` | 唯一单条横框（青/紫双描边）；白底去背（thr 230），框内封闭白底改深底 `#1b1440`，裁 bbox(23,38,745,474) |
| 2 | `ui_hud_bar_fill_hp` | 64×8 | r1 5211–5214；r2 5411–5414；r3 5551–5554；r4 5601–5604 | 5414 | `ui-h5-r2-ui_hud_bar_fill_hp_00004_.png` | 取水平红/品红实心条带，裁 (8,186,760,223)，满铺不透明 |
| 3 | `ui_hud_bar_fill_xp` | 64×8 | r1 5221–5224；r2 5421–5424；r3 5561–5564；r4 5611–5614 | 5422 | `ui-h5-r2-ui_hud_bar_fill_xp_00002_.png` | 单条青色分段条，裁 (80,105,696,137)，满铺不透明 |
| 4 | `ui_hud_boss_bar_frame` | 160×16 | r1 5231–5234；r2 5431–5434 | 5432 | `ui-h5-r2-ui_hud_boss_bar_frame_00002_.png` | 单条紫/品红横框、深紫内腔；裁 bbox(23,119,761,393) |
| 5 | `ui_hud_boss_bar_fill` | 64×8 | r1 5241–5244；r2 5441–5444；r3 5571–5574；r4 5621–5624 | 5443 | `ui-h5-r2-ui_hud_boss_bar_fill_00003_.png` | 单条电光紫/品红发光条；灰底泛洪去背（低饱和 ≥150），裁 bbox(7,271,762,336) |
| 6 | `ui_choice_card` | 96×128 | r1 5251–5254（576×768） | 5254 | `ui-h5-ui_choice_card_00004_.png` | 深蓝底 + 品红内框 + 青外框，符合卡片底框；裁 bbox(15,0,562,768) |
| 7 | `ui_choice_badge` | 16×16 | r1 5261–5264（768×768） | 5264 | `ui-h5-ui_choice_badge_00004_.png` | 黄/紫六边徽标；去除底部灰色投影（`167,148,176` tol 30），保留主连通域，裁 bbox(151,135,609,625) |
| 8 | `ui_shop_panel` | 160×128 | r1 5271–5274（768×608） | 5274 | `ui-h5-ui_shop_panel_00004_.png` | 深蓝内腔 + 青外框 + 品红内框；白底 thr 230，封闭白改深底，裁 bbox(31,39,737,569) |
| 9 | `ui_shop_row` | 128×16 | r1 5281–5284；r2 5451–5454；r3 5531–5534 | 5452 | `ui-h5-r2-ui_shop_row_00002_.png` | 取左上单条选中高亮行（黄描边 + 深紫内腔），裁 (4,29,419,139) → bbox(2,2,413,108) |
| 10 | `ui_end_panel` | 128×96 | r1 5291–5294；r2 5461–5464；r3 5501–5504；r4 5641–5648（768×608） | 5647 | `ui-h5-r4-ui_end_panel_00007_.png` | 整块矩形面板（青/品红描边）；封闭白底改深底 `#1b1440`，裁 bbox(15,23,753,585) |
| 11 | `ui_end_banner_victory` | 128×32 | r1 5301–5304；r2 5471–5474；r3 5511–5514；r4 5631–5638（768×384） | 5472 | `ui-h5-r2-ui_end_banner_victory_00002_.png` | 单条横向绿/青描边缎带；封闭白底改深底 `#1b1440`，裁 bbox(0,71,768,313) |
| 12 | `ui_end_banner_defeat` | 128×32 | r1 5311–5314；r2 5481–5484；r3 5521–5524（768×384） | 5523 | `ui-h5-r3-ui_end_banner_defeat_00003_.png` | 单条横向品红/红/电光紫缎带（深紫内腔）；去底部灰影，裁 bbox(7,38,768,323) |

- r1 行高：128×16/64×8/160×16/128×16 类为 768×96，面板类 576×768 / 768×608 / 768×576，横幅类 768×192；r2/r3 收窄到 768×512 / 384 / 256 等更易出横向单条；r4 为实心条带 / 横幅 / 结算面板补测。
- 选图理由中含「单条/整块、无文字、配色符合 ART.md §4.1 语义色」三项人工目检（缩略对照表逐 seed 查看）。

## 3. 处理命令

通用后处理：先按第 2 节说明在临时目录完成裁切 / 去背 / 封闭白底改深底（`#1b1440`，ART.md 暗部蓝紫）/ 去灰影 / 连通域过滤，再用 `06-pixelize.py` 做最近邻降采样 + 二值 alpha 落盘：

```powershell
# 每张（以 ui_hud_bar_frame 为例；其余 11 张同法，--size 按第 2 节画布）
python "D:/dingwenhao/workbuddy/游戏服务器/art-pipeline/scripts/06-pixelize.py" `
  --src "<临时裁切件>/ui_hud_bar_frame.png" `
  --out "client/Art/Sprites/UI/ui_hud_bar_frame.png" --size 128x16
# 退出码 0；输出含 size= 128x16 transparent_pct= 11.9 alpha_binary= 1
```

尺寸校验（仓库根执行）：

```powershell
python "D:/dingwenhao/workbuddy/游戏服务器/art-pipeline/scripts/08-ui-build.py" check --dir client/Art/Sprites/UI
# 退出码 0；12 行 OK；ui_missing= 0；ui_size_mismatch= 0；ui_sizes_ok= 12；ui_sizes_total= 12
```

`06-pixelize.py` 逐张退出码均为 0；12 张均为 RGBA、二值 alpha（仅 0/255）、存在 alpha=255 像素。

## 4. 验收结论

| 判据 | 执行 | 观察值 |
|---|---|---|
| 12 张存在且尺寸与 §9.2 一致 | `08-ui-build.py check --dir client/Art/Sprites/UI` | `ui_sizes_ok= 12`、`ui_size_mismatch= 0`、exit 0 |
| RGBA / 二值 alpha / 非空 | Pillow 逐张断言（mode/尺寸/alpha 集合/含 255） | `files 12`、`bad 0` |
| 命名 / 路径 | 目录清单 | 12 个全小写 snake_case 文件名，位于 `client/Art/Sprites/UI/` |
| 每张 ≥4 seed 对比 | 第 2 节轮次记录 | 每张 4–16 个 seed，均有来源文件名 |
