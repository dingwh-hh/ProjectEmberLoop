# ControlNet 锁俯视角落地方案调研

| 项 | 值 |
|---|---|
| 状态 | 调研完成（只读调研：未下载模型、未启动 ComfyUI、未改 `art-pipeline\`） |
| 日期 | 2026-12-28 |
| 范围 | 把 `md\游戏自动化-完整方案.md` §3.4 的「ControlNet 姿势图锁视角」落到现有 `art-pipeline\` |
| 本地路径口径 | 未写绝对路径的路径均相对工作区根 `D:\dingwenhao\workbuddy\游戏服务器` |

术语先说清：**ControlNet** 是挂在主模型（这里是 SDXL）旁边的「结构控制」附件模型，吃一张控制图（骨架、边缘、深度图等），逼出图按控制图构图；**OpenPose 姿势图** 是用彩色圆点和连线表示人体关节的一张黑底图；**LoRA** 是给主模型套的小画风补丁；**许可证** 是模型作者允许你怎么用的法律条款。

## 1. 结论摘要

1. 现状：本机只有 SDXL 主模型和 pixel-art LoRA；**没有装任何 ControlNet 模型**，`models\controlnet\` 只有占位文件；**没有装任何第三方自定义节点**（无姿势预处理器）。ComfyUI 版本 0.48.0 **内核自带** ControlNet 加载与应用节点，以及「联合 ControlNet 类型选择」节点，不需要装插件就能接 ControlNet。
2. 推荐模型：`xinsir/controlnet-union-sdxl-1.0`（Apache-2.0，2.51 GB，一个文件同时支持 openpose / depth / canny / scribble 等 8 种控制）。先按 `openpose` 类型跑姿势图锁视角；同一文件还能切 `canny` / `depth` 做备选，不必二次下载。
3. 工作流改动量：在 `txt2img-sdxl-v1.json` 基础上新增 5 个节点（LoadImage → ImageScale → ControlNetLoader → SetUnionControlNetType → ControlNetApplyAdvanced），把 KSampler 的正/负向条件改接 ControlNetApplyAdvanced 的两个输出，另存为 `txt2img-sdxl-v2.json`。

## 2. 现状

### 2.1 已装模型（本地实测）

| 项 | 路径 | 大小 | 用途 | 许可证 / 来源 |
|---|---|---|---|---|
| SDXL 主模型 | `art-pipeline/ComfyUI/models/checkpoints/sd_xl_base_1.0.safetensors` | 6,938,078,334 字节（约 6.5 GiB） | 文生图主模型 | CreativeML Open RAIL++-M，见 `art-pipeline/docs/模型与许可证.md` |
| pixel-art LoRA | `art-pipeline/ComfyUI/models/loras/pixel-art-xl.safetensors` | 170,543,052 字节（约 163 MiB） | 像素画风补丁，强度 0.9 | 见 `art-pipeline/workflows/README.md` §4；许可证该文件写「待填」 |
| ControlNet | `art-pipeline/ComfyUI/models/controlnet/` 只有占位文件 `put_controlnets_and_t2i_here`（0 字节） | — | — | 未安装（待下载） |

- 数据来源：`art-pipeline/ComfyUI/models/` 递归扫描；ComfyUI 版本见 `art-pipeline/ComfyUI/comfyui_version.py`（`0.48.0`），代码提交 `96489a7`。
- 磁盘余量：D 盘可用约 628 GB，放 2.5 GB 控制模型无压力。

### 2.2 已装节点与插件（本地实测）

| 类别 | 结论 | 证据路径 |
|---|---|---|
| 第三方自定义节点 | **无**：`ComfyUI/custom_nodes/` 仅有内置的 `websocket_image_save.py`、示例 `example_node.py.example` | `art-pipeline/ComfyUI/custom_nodes/` |
| ControlNet 加载 | **有**（内核）：节点 `ControlNetLoader`（界面名 "Load ControlNet Model"），输入 `control_net_name` 从 `models/controlnet/` 取文件名 | `art-pipeline/ComfyUI/nodes.py` 第 875–891 行 |
| ControlNet 应用 | **有**（内核）：节点 `ControlNetApplyAdvanced`（界面名 "Apply ControlNet"），输入 `positive`、`negative`、`control_net`、`image`、`strength`（0–10，默认 1.0）、`start_percent`（0–1，默认 0.0）、`end_percent`（0–1，默认 1.0）；输出 `positive`、`negative`。旧的 `ControlNetApply` 已标 `DEPRECATED` | `art-pipeline/ComfyUI/nodes.py` 第 910–989 行 |
| 联合 ControlNet 类型选择 | **有**（内核）：节点 `SetUnionControlNetType`，输入 `control_net`、`type`，可选值 `auto`、`openpose`、`depth`、`hed/pidi/scribble/ted`、`canny/lineart/anime_lineart/mlsd`、`normal`、`segment`、`tile`、`repaint` | `art-pipeline/ComfyUI/comfy_extras/nodes_controlnet.py` 第 7–33 行；`art-pipeline/ComfyUI/comfy/cldm/control_types.py` |
| 联合 ControlNet 识别 | ComfyUI 通过权重里的 `control_add_embedding` 与 `task_embedding` 识别联合模型 | `art-pipeline/ComfyUI/comfy/controlnet.py` 第 781–782 行 |
| 图像读取 / 缩放 / 边缘 | **有**（内核）：`LoadImage`（从 `ComfyUI/input/` 读图）、`ImageScale`（`upscale_method` 可选 `nearest-exact`/`bilinear`/`area`/`bicubic`/`lanczos`，`crop` 可选 `disabled`/`center`）、`Canny`（"Detect Edges (Canny)"） | `art-pipeline/ComfyUI/nodes.py` 第 1747 行起、`comfy_extras/nodes_canny.py` |
| 姿势检测预处理器 | **无**：没装 `comfyui_controlnet_aux`（DWPose / OpenPose 检测插件）。内核有 SDPose 节点但需要另下 `Comfy-Org/SDPose` 权重 | `art-pipeline/ComfyUI/comfy_extras/nodes_sdpose.py` 第 153 行注释 |
| 控制提示图尺寸 | ComfyUI 会自动把控制图缩放到 latent 尺寸，不强制先缩放（但显式 `ImageScale` 更可控） | `art-pipeline/ComfyUI/comfy/controlnet.py` 第 280 行 |

### 2.3 现有出图工作流

`art-pipeline/workflows/txt2img-sdxl-v1.json`（API 格式，节点表见 `art-pipeline/workflows/README.md` §4）：

| 节点 | class_type | 关键输入 |
|---|---|---|
| 4 | `CheckpointLoaderSimple` | `ckpt_name: sd_xl_base_1.0.safetensors` |
| 10 | `LoraLoader` | `lora_name: pixel-art-xl.safetensors`，`strength_model`/`strength_clip` 均 0.9 |
| 6 / 7 | `CLIPTextEncode` | 正向 / 负向提示词（当前正向含 `top-down view`，实测无效） |
| 5 | `EmptyLatentImage` | `width: 1024, height: 1024` |
| 3 | `KSampler` | `positive: ["6",0]`、`negative: ["7",0]`，seed 11223344，steps 24，cfg 7.0，dpmpp_2m + karras |
| 8 | `VAEDecode` | 用节点 4 的 VAE |
| 9 | `SaveImage` | 前缀 `sprite-test` |

已知缺口（`art-pipeline/workflows/README.md` §4.2–§4.3）：写 `top-down view` 求解俯视单体失败，输出退化成色块拼贴或正面站立人物；三条出路之一即 ControlNet 姿势图锁视角。

顺带记录一处不一致：`workflows/README.md` §4.2 的实测规律是「画布用 512–768，不要用 1024」，但磁盘上的 `txt2img-sdxl-v1.json` 节点 5 写的是 1024×1024。落地 ControlNet 时画布取值需先定一个口径（见 §5.3）。

## 3. 候选模型对比（SDXL 兼容 ControlNet）

三个候选都能被 ComfyUI 内核的 `ControlNetLoader` 直接加载（单文件 safetensors，放 `models/controlnet/`），都基于 SDXL 架构。文件和哈希值来自 Hugging Face 仓库文件指针与 API。

| 候选 | 控制类型 | 许可证 | 文件大小（字节） | SHA256 | 下载 URL | 许可来源 |
|---|---|---|---|---|---|---|
| A. `xinsir/controlnet-union-sdxl-1.0`（非 promax 版） | 一个模型含 openpose / depth / scribble / canny / normal / segment / tile / repaint（8 类，用 `SetUnionControlNetType` 切换） | Apache-2.0 | `diffusion_pytorch_model.safetensors` 2,512,030,408（约 2.51 GB） | `a9e13fd61f3193887791c8a0dd07a07202174dc47d5ddaea94ea1344f07c7467` | https://huggingface.co/xinsir/controlnet-union-sdxl-1.0/resolve/main/diffusion_pytorch_model.safetensors | 仓库页 https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 （README 头部 `license: apache-2.0`；HF API `license: apache-2.0`） |
| B. `xinsir/controlnet-openpose-sdxl-1.0` | 仅 openpose（另有 `diffusion_pytorch_model_twins.safetensors` 同大小变体） | Apache-2.0 | `diffusion_pytorch_model.safetensors` 2,502,139,104（约 2.50 GB） | `b8524e557a7df60d081f5d4a0eb109967d107df217943bf88c2d99b9ebcc06c5` | https://huggingface.co/xinsir/controlnet-openpose-sdxl-1.0/resolve/main/diffusion_pytorch_model.safetensors | 仓库页 https://huggingface.co/xinsir/controlnet-openpose-sdxl-1.0 （README 头部 `license: apache-2.0`） |
| C. `diffusers/controlnet-canny-sdxl-1.0`（fp16 版） | 仅 canny 边缘 | openrail++ | `diffusion_pytorch_model.fp16.safetensors` 2,502,139,136（约 2.50 GB）；非 fp16 的 `diffusion_pytorch_model.safetensors` 5,004,167,864（约 5.00 GB） | fp16：`b2e7d3921058a442cc80430d1ec8847f42599c705e2451c95e77cf4dcf8d6c25` | https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0/resolve/main/diffusion_pytorch_model.fp16.safetensors | 仓库页 https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0 （README 头部 `license: openrail++`） |

### 3.1 许可证说明

- **Apache-2.0**：允许商用、可修改再分发，需保留版权与许可声明；对项目约束最少。A、B 都是它。
- **openrail++**（CreativeML OpenRAIL++-M 一系）：允许商用但带用途限制（禁止违法、仇恨、欺骗等用途），与现有 SDXL 主模型条款同类（见 `art-pipeline/docs/模型与许可证.md`）。C 是它。
- 未列入的候选：`thibaud/controlnet-openpose-sdxl-1.0` 许可证标 `other`（README 写「refer to the OpenPose's one」，条款不清晰），且主文件 5 GB；`stabilityai/control-lora` 系许可证也是 `other` 且没有 openpose 版本。按「许可清晰优先」不推荐。
- 说明：ControlNet 是 SDXL 的附件，生成物仍受主模型 SDXL 的 OpenRAIL++-M 使用限制约束，与本次选 OpenRAIL++ 还是 Apache-2.0 无关。

来源链接：
- https://huggingface.co/xinsir/controlnet-union-sdxl-1.0
- https://huggingface.co/xinsir/controlnet-openpose-sdxl-1.0
- https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0
- https://huggingface.co/diffusers/controlnet-depth-sdxl-1.0 （深度版，许可 openrail++，fp16 文件 2,502,139,134 字节，SHA256 `66a6813e6bd7270ecfe68206a59ddd605a011ae85321188376605c66e0a4f303`，作替代备选）
- https://huggingface.co/thibaud/controlnet-openpose-sdxl-1.0
- https://docs.comfy.org/tutorials/controlnet/controlnet

## 4. 推荐

### 4.1 结论

**推荐候选 A：`xinsir/controlnet-union-sdxl-1.0`（Apache-2.0，`diffusion_pytorch_model.safetensors`，2,512,030,408 字节）**，放 `art-pipeline/ComfyUI/models/controlnet/controlnet-union-sdxl-1.0.safetensors`，工作流里用 `SetUnionControlNetType` 选 `openpose`。

下载前先核对 SHA256：`Get-FileHash -Algorithm SHA256 -Path art-pipeline\ComfyUI\models\controlnet\controlnet-union-sdxl-1.0.safetensors` 应等于 `a9e13fd61f3193887791c8a0dd07a07202174dc47d5ddaea94ea1344f07c7467`（值来自 HF 文件指针：https://huggingface.co/xinsir/controlnet-union-sdxl-1.0/raw/main/diffusion_pytorch_model.safetensors ）。

### 4.2 理由

| # | 理由 | 依据 |
|---|---|---|
| 1 | 许可干净：Apache-2.0，可商用、约束最少 | 仓库 README 头部 `license: apache-2.0` |
| 2 | 一个文件覆盖姿势图方案与全部备选方案：`openpose` 不行时同一权重切 `canny`（俯视剪影锁轮廓）或 `depth`，不用再下载 | 仓库 README 列出 10+ 控制条件；ComfyUI `comfy/cldm/control_types.py` 列出 8 个可选类型 |
| 3 | 体积与 B 相同（2.51 GB 对 2.50 GB），下载成本不变，但可选项更多 | 上表文件大小 |
| 4 | ComfyUI 内核对联合 ControlNet 有一等支持：`SetUnionControlNetType` 节点与联合权重识别逻辑都在本机代码里，不需要装插件 | `comfy_extras/nodes_controlnet.py`；`comfy/controlnet.py` 第 781 行 |
| 5 | 作者明说与原版 ControlNet 参数量几乎相同、单条件性能无明显下降，并兼容其他 SDXL 模型与 LoRA | https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 （README "Advantages" 节） |

### 4.3 不首选另两个的理由

| 候选 | 不首选原因 |
|---|---|
| B（xinsir openpose 单模型） | 许可、体积、效果上限与 A 同级，但只带 openpose；若姿势图方案失败还要再下 2.5 GB 换 canny/depth，A 一个文件就够。若实测发现 A 的姿势跟随明显弱于 B，再换 B 不迟。 |
| C（diffusers canny SDXL） | openrail++ 比 Apache-2.0 多一层用途限制；只支持 canny，且只有 fp16 版才和 A 同体积（原版 5 GB）；canny 需要先有俯视剪影参考图，比「画骨架」的手工成本高。 |

## 5. 工作流改造（`txt2img-sdxl-v1.json` → `txt2img-sdxl-v2.json`）

按 `workflows/README.md` §3 命名规则（改了节点连线必须升版本，旧文件保留），改造产物另存为 `art-pipeline/workflows/txt2img-sdxl-v2.json`。以下为改造点；本调研**未**实际运行，属于待执行方案。

### 5.1 新增节点（API 格式，节点编号沿用字符串键）

| 新节点编号 | class_type | 标题 | 输入 | 输出连线 |
|---|---|---|---|---|
| 20 | `LoadImage` | 姿势图输入 | `image: "pose-topdown-768.png"`（文件名必须是 `art-pipeline/ComfyUI/input/` 下真实存在的 PNG） | `[0]` = IMAGE |
| 21 | `ImageScale`（可选，建议保留） | 姿势图缩放到画布 | `image: ["20", 0]`、`upscale_method: "nearest-exact"`、`width: 768`、`height: 768`、`crop: "disabled"` | `[0]` = IMAGE |
| 22 | `ControlNetLoader` | 加载联合 ControlNet | `control_net_name: "controlnet-union-sdxl-1.0.safetensors"` | `[0]` = CONTROL_NET |
| 23 | `SetUnionControlNetType` | 指定控制类型 | `control_net: ["22", 0]`、`type: "openpose"` | `[0]` = CONTROL_NET |
| 24 | `ControlNetApplyAdvanced` | 把姿势图注入条件 | `positive: ["6", 0]`、`negative: ["7", 0]`、`control_net: ["23", 0]`、`image: ["21", 0]`、`strength: 0.9`、`start_percent: 0.0`、`end_percent: 1.0`（`vae` 是可选输入，省略） | `[0]` = positive、`[1]` = negative |

新增节点片段（可直接并入 v1 后另存 v2）：

```json
"20": { "class_type": "LoadImage", "_meta": { "title": "姿势图输入" }, "inputs": { "image": "pose-topdown-768.png" } },
"21": { "class_type": "ImageScale", "_meta": { "title": "姿势图缩放到画布" }, "inputs": { "image": ["20", 0], "upscale_method": "nearest-exact", "width": 768, "height": 768, "crop": "disabled" } },
"22": { "class_type": "ControlNetLoader", "_meta": { "title": "加载联合 ControlNet" }, "inputs": { "control_net_name": "controlnet-union-sdxl-1.0.safetensors" } },
"23": { "class_type": "SetUnionControlNetType", "_meta": { "title": "指定控制类型" }, "inputs": { "control_net": ["22", 0], "type": "openpose" } },
"24": { "class_type": "ControlNetApplyAdvanced", "_meta": { "title": "注入姿势图条件" }, "inputs": { "positive": ["6", 0], "negative": ["7", 0], "control_net": ["23", 0], "image": ["21", 0], "strength": 0.9, "start_percent": 0.0, "end_percent": 1.0 } }
```

### 5.2 修改的现有节点

| 节点编号 | 字段 | 原值 | 新值 | 原因 |
|---|---|---|---|---|
| 3（`KSampler`） | `positive` | `["6", 0]` | `["24", 0]` | 让正向条件经过 ControlNet |
| 3（`KSampler`） | `negative` | `["7", 0]` | `["24", 1]` | 让负向条件经过 ControlNet |
| 5（`EmptyLatentImage`） | `width` / `height` | `1024` / `1024` | 建议 `768` / `768`（与姿势图一致；若实测控制弱，再试回 1024） | 与 `workflows/README.md` §4.2「512–768 才出单体」对齐；xinsir 模型 README 建议 1024 或同 bucket 分辨率取最佳，二者冲突需实测取舍 |
| 6（`CLIPTextEncode` 正向） | `text` | 含 `top-down view` | 保留 `isolated on plain white background` 等配方词，删掉无效的 `top-down view`（视角交给 ControlNet） | 实测提示词写 `top-down view` 无效 |

其余节点（4、10、7、8、9）不动。KSampler 的 `model` 仍接 `["10", 0]`（LoRA 之后的模型），`ControlNetLoader` 不经过 LoRA，两者独立。

### 5.3 参数初值（待实测调整）

| 参数 | 初值 | 含义与调法 |
|---|---|---|
| `ControlNetApplyAdvanced.strength` | 0.9 | 0 等于不生效、越大越贴合姿势图；像素精灵画布小，若出图僵硬降到 0.6–0.8，若骨架跟不住升到 1.0 |
| `start_percent` | 0.0 | 从第一步就开始约束，视角由头几步定型，建议保持 0.0 |
| `end_percent` | 1.0 | 全程约束；若想保留像素细节可试降到 0.8–0.9 |
| `SetUnionControlNetType.type` | `openpose` | 备选切 `canny/lineart/anime_lineart/mlsd`（俯视剪影）或 `depth`（深度图），只改这个下拉值即可切换 |
| `ImageScale.upscale_method` | `nearest-exact` | 像素图放大用最近邻不糊边；非像素姿势图可用 `bilinear` |
| `ImageScale.width` / `height` | 768 / 768 | 必须与节点 5 的 latent 尺寸相等 |
| `LoadImage.image` | `pose-topdown-768.png` | 放在 `art-pipeline/ComfyUI/input/` 下；ComfyUI 只认该目录里的文件（`LoadImage` 源码第 1750–1755 行） |

### 5.4 姿势图输入规范

| 项 | 规范 | 依据 |
|---|---|---|
| 文件位置 | `art-pipeline/ComfyUI/input/pose-topdown-768.png` | `LoadImage` 从 `ComfyUI/input/` 取文件（`nodes.py` 第 1747–1766 行） |
| 尺寸 | 与画布同宽同高（768×768） | 避免黑边与偏移 |
| 底色 | 纯黑 | OpenPose 姿势图的常规格式（彩色骨架画在黑底上） |
| 画法 | 18 个身体关键点连线（OpenPose COCO-18 样式）；**线条要画粗**——xinsir 的 openpose 模型 README 明说默认画的细线效果不稳定，训练用的是更粗的线条 | https://huggingface.co/xinsir/controlnet-openpose-sdxl-1.0 （"Replace the default draw pose function to get better result" 节） |
| 俯视画法 | 从上往下看：头部在躯干正中、肩线很宽、手臂朝角色面朝方向伸出、腿被身体遮短 | 这是把「俯视角」编码进骨架的方式；无官方示例，属待实测假设（见 §6 风险 1） |
| 后续维护 | 建议未来写个脚本生成姿态骨架图并复用（本期不做） | — |

### 5.5 调用方式与参数化槽位

- 不经 MCP 直接出图：沿用 `workflows/README.md` §4.1 的 PowerShell 命令，只把 `$wf` 从 `workflows\txt2img-sdxl-v1.json` 换成 `workflows\txt2img-sdxl-v2.json`，提交到 `http://127.0.0.1:8188/prompt`。
- 经 MCP `apply_slots` 参数化：v2 仍保留原有 5 个槽位（正向提示词 = 节点 6、seed = 节点 3、width/height = 节点 5、steps = 节点 3），改造不破坏它们。若以后要把姿势图也做成槽位，需先核实 `apply_slots` 的占位写法（`workflows/README.md` §2 仍标 `# TODO(待本机确认)`）。

### 5.6 验证步骤（待执行，本调研未运行）

1. 下载模型 → 放 `models\controlnet\` → `Get-FileHash` 比对 SHA256 → 重启 `comfy launch` → 在 ComfyUI 节点里能看到 `controlnet-union-sdxl-1.0.safetensors`。
2. 画一张俯视姿势图 `pose-topdown-768.png` 放 `ComfyUI\input\`。
3. 按 §5.1、§5.2 生成 `txt2img-sdxl-v2.json`，先用 §4.1 命令直接 HTTP 出图，观察是否不再退化成色块拼贴或正面站立。
4. 对比实验：`openpose`（姿势图）对 `canny`（俯视剪影）对无 ControlNet 的 v1，同 seed 同提示词各出 5–10 张，记录可用张数。

## 6. 风险与替代

### 6.1 风险

| # | 风险 | 表现 | 缓解 |
|---|---|---|---|
| 1 | OpenPose 骨架模型训练数据是「人眼平视或斜视的人像」，**俯视骨架不在训练分布里**，锁视角可能失败 | 还是出正面/斜 3/4 人物，只按骨架摆了姿势 | 先小批量试（同 seed 5–10 张）；失败就切同一模型的 `canny` 模式：手绘俯视剪影当控制图（轮廓同时锁视角和外形，更贴近像素画需求）；再不行切 `depth` 或走替代方案 |
| 2 | pixel-art LoRA（强度 0.9）与 ControlNet 抢条件，可能互相抵消 | 姿势跟住了但像素风丢了，或像素风在但骨架没跟住 | 调 `LoraLoader.strength_model`/`strength_clip` 到 0.6–0.8 与 ControlNet `strength` 0.8–1.0 组合试；像素风优先保 `strength_clip` |
| 3 | 没有姿势预处理器插件，姿势图只能手画或外部工具产 | 手画骨架丑、不标准，效果不稳 | 用简单画图工具按 COCO-18 连点即可；线条画粗（xinsir README 要求）；或装 `comfyui_controlnet_aux`（第三方节点，安装与许可需另评，本调研不建议本期做） |
| 4 | 许可风险 | 若选 openrail++ 模型受用途限制；ControlNet 生成物仍受 SDXL 的 OpenRAIL++-M 约束 | 首选 Apache-2.0 的 A；生成内容不落在主模型禁止用途内；`art-pipeline/docs/模型与许可证.md` 应补登所选的 ControlNet（许可、来源、SHA256） |
| 5 | 画布口径冲突 | `workflows/README.md` 写 512–768 才好出单体，v1 实际用 1024；xinsir README 建议 1024 或同 bucket 分辨率 | 先 768 起步，实测对比 512 / 768 / 1024 三个尺寸再定稿写入 `ART.md` |
| 6 | 版本漂移：节点与类型名依赖 ComfyUI 0.48.0 内核（提交 `96489a7`） | 升级后节点 id、输入名、union 类型列表可能变化 | 升级后重跑 `99-verify.ps1` 并重验一次 v2 工作流；工作流文件带版本号可回退 |
| 7 | 下载不稳定（本机到 github / 国外站点曾超时） | 下载中断或慢 | 用 `curl.exe -L -C - --retry 5 --retry-all-errors -o <目标> <URL>` 断点续传（`art-pipeline/README.md` §3 实测做法）；下完比对 SHA256 |
| 8 | 单张可用率低（原有已知问题） | 十张挑一两张 | 每个配置先出 5–10 张筛选，不批量投入 |

### 6.2 替代方案（按优先顺序）

| 替代 | 做法 | 成本 | 触发条件 | 来源 |
|---|---|---|---|---|
| 同一模型切 `canny` 模式锁轮廓 | 手绘/用现有图做俯视剪影 → `type` 改 `canny/lineart/anime_lineart/mlsd` → 配合内核 `Canny` 节点（或其他边缘图） | 零新增下载 | §6.1 风险 1 出现时首选 | `comfy_extras/nodes_canny.py`；https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 |
| 同一模型切 `depth` 模式 | `type` 改 `depth`，控制图给深度图（可由内核 depth-anything-3 节点或手绘黑白灰图得到） | 零新增下载（深度估计器需另下权重） | canny 也不理想时 | `comfy_extras/nodes_depth_anything_3.py`；https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 |
| 换专门 top-down 的 LoRA | 放弃 pixel-art-xl，找训练数据就是俯视精灵的 SDXL LoRA | 中：找模型、验许可、调参 | ControlNet 三条控制模式都失败时 | `md/游戏自动化-完整方案.md` §3.4 视角取舍表 |
| 接受 3/4 视角 | 用现有 LoRA 出 3/4 斜俯视（多数像素肉鸽采用） | 最低，但需改 `ART.md` 模板口径 | 时间紧、保交付时 | `md/游戏自动化-完整方案.md` §3.4 |
| 3D 白模/渲染出参考图 | 用 3D 软件摆俯视角色渲染，取边缘/深度/姿势图喂 ControlNet | 中高 | 需要大批量、高一致性的俯视素材时 | 通用做法，无单一来源 |

## 7. 来源链接汇总

| 用途 | 链接 |
|---|---|
| 推荐模型 A（许可、文件、README） | https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 |
| 候选 B（openpose 专用） | https://huggingface.co/xinsir/controlnet-openpose-sdxl-1.0 |
| 候选 C（canny） | https://huggingface.co/diffusers/controlnet-canny-sdxl-1.0 |
| 深度版备选 | https://huggingface.co/diffusers/controlnet-depth-sdxl-1.0 |
| 未选候选（许可 other） | https://huggingface.co/thibaud/controlnet-openpose-sdxl-1.0 |
| ComfyUI ControlNet 教程 | https://docs.comfy.org/tutorials/controlnet/controlnet |
| 本地现状：工作流与已知局限 | `art-pipeline/workflows/README.md` §4、`art-pipeline/README.md` §3/§4 |
| 本地现状：方案视角取舍表 | `md/游戏自动化-完整方案.md` §3.4 |
| 本地现状：模型许可证表 | `art-pipeline/docs/模型与许可证.md` |
| 本地代码：ControlNet 节点 | `art-pipeline/ComfyUI/nodes.py`（`ControlNetLoader` 875 行、`ControlNetApplyAdvanced` 941 行、`LoadImage` 1747 行） |
| 本地代码：联合类型节点与类型表 | `art-pipeline/ComfyUI/comfy_extras/nodes_controlnet.py`；`art-pipeline/ComfyUI/comfy/cldm/control_types.py` |
| 本地代码：联合模型识别与控制图缩放 | `art-pipeline/ComfyUI/comfy/controlnet.py`（781 行、280 行） |
