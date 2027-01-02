# iter-loop — 自动迭代循环器（protocol v2.4 §12）

`.opencode/loop/iter-loop.mjs` 是零依赖的 Node ESM 脚本（node 22+）。它读取循环出口
`.cache/loop/next.json`，按 `status` 决定：把下一阶段提示词原样发给对应会话、等待用户拍板、或正常停止。
循环器只读 `next.json` 与 `next-prompt.md`，不写业务文件、不改 `version.json`；只写自己的日志与状态文件（`.cache/loop/`）。

## 快速开始

```bash
# 在仓库根（ProjectEmberLoop）执行
node .opencode/loop/iter-loop.mjs status
node .opencode/loop/iter-loop.mjs run --dry-run
node .opencode/loop/iter-loop.mjs run
```

## 子命令

| 命令 | 作用 |
|---|---|
| `run [选项]` | 按出口文件驱动循环 |
| `attach [--timeout-min <n>] [--repo <path>] [--api-url <url>] [--api-password <pw>]` | 不重发提示词，只监听当前会话的 `form.created`（写待拍板文件并退出码 3）、`next.json` 变化（`continue`/`stop` 退出码 0；`await_user` 写待拍板文件并退出码 2；`next.json` 无效时打印错误原因、记日志并继续等待）或超时（退出码 4）；启动与轮询会主动查询该会话的待答表单，SSE 漏事件或晚挂上也不会漏题 |
| `status [--repo <path>] [--state <next.json>]` | 查看出口文件与循环状态 |
| `checkpoint create <IT-###> [--repo <path>]` | 建检查点 `refs/checkpoints/<IT-###>` |
| `checkpoint restore <IT-###> [--repo <path>]` | 按检查点逐文件恢复 |
| `checkpoint list [--repo <path>]` | 列出检查点 |
| `decision write --question "..." --options "A\|B\|C" [选项]` | 生成待拍板文件并输出可直接给 `question` 工具的题面 |
| `decide --choice "<选项标签>" [--note "..."] [--no-resume]` | 记录用户选择，默认自动续跑循环 |
| `design-gate <slug> --feature "<一句话需求>" [选项]` | 设计闸门：触发时写确认板并出三选一，未触发时输出跳过原因 |

### `run` 选项

| 选项 | 默认 | 说明 |
|---|---|---|
| `--dry-run` | 关 | 只打印将发送的提示词与目标会话；不发任何 API 请求、不写循环状态 |
| `--repo <path>` | 脚本上两级（即仓库根） | 仓库根目录 |
| `--state <next.json>` | `<repo>/.cache/loop/next.json` | 循环出口文件（相对路径按仓库根解析） |
| `--loop-state <file>` | `<repo>/.cache/loop/state.json` | 循环状态文件（可续跑） |
| `--pause-file <path>` | `<repo>/.cache/loop/PAUSE` | 暂停开关文件 |
| `--max-prompts <n>` | 60 | 本次运行最多发送的提示词数，超出退出码 4 |
| `--max-iterations <n>` | 5 | 最多迭代数（不同 `iteration_id` 数），超出退出码 4 |
| `--timeout-min <n>` | 240 | 单条提示词等待上限（分钟），超时中断会话并退出码 4 |
| `--no-auto-approve` | 关（默认自动批准） | 遇 `permission.asked` 不自动批准，打印后退出码 3 |
| `--api-url <url>` / `--api-password <pw>` | 见服务发现 | 覆盖服务地址 / 口令 |
| `--session <id>` | 循环状态里的 `session_id` | 指定当前会话 id |
| `--session-iteration <IT-###>` | 循环状态里的 `session_iteration_id` | 指定当前会话迭代号 |
| `--agent <id>` | `orchestrator` | 新开会话使用的角色（工作区 `.opencode/agents/orchestrator.md`） |
| `--max-rounds <n>` | 60 | 整轮预算：轮数上限（每发一条提示词计 1 轮） |
| `--max-minutes <n>` | 480 | 整轮预算：整轮时间上限（自 `round_started_at` 起算） |
| `--max-tokens <n>` | 5000000 | 整轮预算：累计 token 上限（`0` = 不限） |

## 服务发现

优先级：`--api-url` / `--api-password` > 环境变量 `OPENCODE_SERVICE_URL` / `OPENCODE_SERVICE_PASSWORD` > `~/.local/state/opencode/service.json`（`url` / `password`）。
HTTP 使用 Basic auth，用户名固定 `opencode`。

## 路由与提示词

- `next.json.iteration_id` 等于当前会话迭代号（`--session-iteration` 或循环状态里的 `session_iteration_id`）→ 发同一会话；
  不同 → 用 `--agent`（默认 `orchestrator`）在仓库根新开会话，并把新会话 id 与迭代号写入循环状态。
- `prompt_file` 相对仓库根解析，内容**原样发送**（不裁剪、不改写）；`continue` 时缺省为 `.cache/loop/next-prompt.md`。

## 出口文件 `next.json`（schema 1，9 字段）

| 字段 | 取值 |
|---|---|
| `schema` | 固定 `1` |
| `updated_at` | 带时区的 ISO8601 |
| `iteration_id` | 下一提示词所属迭代号 `IT-###` |
| `stage_done` | 刚完成阶段：`S0`–`S8` / `R` / `X` |
| `status` | `continue` / `await_user` / `stop` |
| `next_stage` | `S0`–`S8` / `R` / `X` / `none` |
| `prompt_file` | 相对仓库根路径；`continue` 必填（缺省 `.cache/loop/next-prompt.md`），非 `continue` 时应为 `null`；写成路径等非 `null` 值会被自动按 `null` 处理并记警告（不再判整份出口无效） |
| `reason` | 一句话理由 |
| `user_question` | `await_user` 时必须为非空**字符串**（schema 1，不能写对象），非 `await_user` 时应为 `null`；误写非 `null` 值会被自动按 `null` 处理并记警告 |

`next.json` 无效（如 `status` 非法）时，`attach` 会在启动与轮询中把错误原因打印到终端并记日志，修正文件后自动继续等待/读取。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | `stop` 正常结束；或暂停开关打开（不发提示词） |
| 1 | 执行失败 / 状态无效 / `next.json` 未更新（发送前后完全相同）/ 无 state |
| 2 | `await_user`（打印 `user_question` 与 `reason`）；或存在未回答的待拍板决定（循环暂停，不发下一条提示词） |
| 3 | 需人工：`form.created`（绝不代答，打印问题与会话 id，并自动写待拍板文件）；`--no-auto-approve` 下遇 `permission.asked` |
| 4 | 超时（单条提示词等待超时）或超上限（`--max-prompts` / `--max-iterations` / 整轮预算） |

## 硬闸门

- `form.created`（`question`）：循环器**绝不代答**，打印表单标题、字段与会话 id 后退出码 3，并把表单内容写成待拍板文件（`pending.json` + `pending.md`）。
- 待答表单主动补查：`attach` 启动时、`attach` 轮询中（约每秒）与 `run` 等待期间（约每 3 秒，且发提示词前先查一次）都会调 `GET /api/session/<id>/form` 查该会话当前待答表单；发现待答即按 `form.created` 处理（写待拍板、打印、退出码 3）。查询失败只记一次日志并继续等待，不影响流程。SSE 漏事件或 `attach` 晚挂上也不会漏题。
- `permission.asked`：默认回复 `once` 并写日志；带 `--no-auto-approve` 时不回复、打印后退出码 3。
- 待拍板决定未回答：`run` 读到 `pending.json` 的 `status=pending` 时不发下一条提示词，打印问题后退出码 2；用 `decide` 记录选择后自动续跑。

## 循环状态与续跑（`state.json`）

`<repo>/.cache/loop/state.json` 记录：`session_id` / `session_iteration_id`、`current_iteration_id` / `current_stage`、
`prompts_sent`、`rounds_used`、`iterations_started` / `iteration_ids`、`elapsed_ms`、`tokens`（input/output/total）、
`round_started_at`、`paused`、`inflight`、`history`。

- 每发一条提示词前写 `inflight`；完成后清除并累计轮次、时间、token（token 取会话 `context` 中 assistant 消息用量增量）。
- 中断后再次 `run`：已完成的阶段（出口已更新）不重发；若中断时 `inflight` 仍在且出口已变化，视为已完成并只补记计数；出口未变化则按未完成重发。
- 提示词完成后若 `next.json` 与发送前语义完全相同（未更新）→ 退出码 1。

## 整轮预算与暂停开关

- 整轮预算三项：轮数（`--max-rounds`）、时间（`--max-minutes`）、token（`--max-tokens`）。达到任一上限即停止发下一条提示词，退出码 4。
- 暂停开关（任一满足即暂停，不发提示词、不派新任务，退出码 0）：
  1. 文件 `<repo>/.cache/loop/PAUSE` 存在（任意内容）；
  2. 循环状态 `state.json` 中 `"paused": true`。
  恢复：删除 `PAUSE` 文件并把 `paused` 改回 `false`。

## 人工决策通道（方案 §4.4、§4.4.1）

七类必须由用户拍板的决策点（方向决策 / 设计闸门 / 规则冲突 / 大改确认 / 发布转正 / 不可逆操作 / 停机失败）任一触发时，
循环器会生成「待你拍板」文件并暂停，用户选完后记录结果并自动续跑。

### 文件与字段

| 文件 | 说明 |
|---|---|
| `<repo>/.cache/loop/decisions/pending.json` | 待裁决单（单对象；看板「需要你决定」区块读取此文件） |
| `<repo>/.cache/loop/decisions/pending.md` | 人类可读版（老板汇报式白话）：问题是什么、你要决定什么、选项与风险、推荐与理由、如何回答 |
| `<repo>/.cache/loop/decisions/history.jsonl` | 已处理决定的历史（每次 `decide` 追加一行，含选择结果） |
| `<repo>/.cache/design-board/<YYYY-MM-DD>-<slug>.md` | 设计闸门确认板（需求、触发原因、澄清问题 ≤4、选项与推荐） |

`pending.json` 字段（与看板约定一致）：

| 字段 | 说明 |
|---|---|
| `id` | 决定编号（如 `D-20261229-153012`） |
| `created_at` | 生成时间（带时区 ISO8601） |
| `stage` | 阶段码（看板映射为直白阶段名，如 `S4` → 实现） |
| `iteration_id` | 迭代号 `IT-###` |
| `question` | 一句话问题（说人话，不出现内部代号与技术细节） |
| `context` | 背景说明（发生了什么 + 要你决定什么） |
| `options` | 2–3 个选项 `{label, description, recommended}`；**首项 `recommended:true`** |
| `status` | `pending` / `answered` |
| `chosen` | 未回答为 `null`；已回答为 `{label, chosen_at, note}` |

### `decision write`：出选择题

```bash
node .opencode/loop/iter-loop.mjs decision write \
  --question "这一轮先做哪个方向？" \
  --options "先做战斗手感|先做关卡内容|先补测试" \
  --descriptions "优先打磨战斗操作与反馈|新增关卡与敌人配置|先补齐自动化测试" \
  --costs "约半天|约一天|约两小时" \
  --recommended 1 --reason "战斗手感是当前核心体验瓶颈"
```

| 选项 | 说明 |
|---|---|
| `--question "..."` | 必填；一句话说清现在发生了什么、你选哪个 |
| `--options "A\|B\|C"` | 必填；2–3 个选项，用 `\|` 分隔 |
| `--descriptions "..\|..\|.."` | 可选；每个选项意味着什么（数量需与选项一致） |
| `--costs "..\|..\|.."` | 可选；每个选项的代价（数量需与选项一致）；未给时自动附默认代价 |
| `--recommended <n>` | 推荐第 n 个选项（1 起，默认 1）；推荐项会被移到首位并标 `(Recommended)` |
| `--reason "..."` | 推荐哪个及原因 |
| `--context "..."` | 背景说明；缺省为「当前进展卡在一个需要你确认的选择上…」 |
| `--stage S4` / `--iteration IT-007` | 阶段码与迭代号；缺省取 `next.json`，无 `next.json` 时为 `S2` / `IT-000` |
| `--id <id>` | 决定编号；缺省按当前时间生成 |
| `--force` | 已有未回答的待拍板决定时覆盖（默认拒绝） |

- 输出 `----- QUESTION BEGIN -----` … `----- QUESTION END -----` 题面：1 题、2–3 个选项、首项标 `(Recommended)` 并附代价，可直接交给 `question` 工具。
- **措辞硬校验**：题面、背景、选项、说明、代价、推荐理由中不得出现内部代号（`S0`–`S8`、`AC-`、`IT-###`、`L0`–`L2`、`flow-check`、`verdict`、`next.json`、`schema`）与技术细节（像素/单位数值如 `12px`；代码行数如 `462 行` 或独立词 `行数`（不误伤「进行数值」）；文件路径与文件名如 `scripts/build.mjs`；代码标识符如 `snake_case`、含两个大写词段的 `camelCase`（如 `makeFormDecision`，不误伤 iPhone/macOS）、`PascalCase`（如 `StepChase`）；带 `()` 的函数调用；`--flag` 命令参数；`{...}` 配置片段；带扩展名或路径前缀的 `文件:行号` 如 `main.gd:24`、`src/main.gd:24`，不拦截时间/比例如「晚上 8:30」「3:1」）；命中即拒绝、退出码 1、报错并列出命中项且提示改写，不写任何文件。
- **老板汇报式白话（固定口径）**：所有抛给用户拍板的问题必须只讲三件事——① 问题是什么（发生了什么、影响什么）② 你要决定什么 ③ 各选项的风险与代价；不得出现上述技术细节。简单数字如「两倍」「3 个」「进行数值平衡」不拒。

### `decide`：记录选择并续跑

```bash
node .opencode/loop/iter-loop.mjs decide --choice "先做战斗手感" --note "就按这个来"
node .opencode/loop/iter-loop.mjs decide --choice "先做战斗手感" --no-resume   # 只记录不续跑
```

- 校验 `--choice` 必须等于某个选项的 `label`（不在列表则拒绝，不改状态）。
- 写回 `pending.json`：`status="answered"`、`chosen={label, chosen_at, note}`；并向 `history.jsonl` 追加一行完整记录。
- 默认自动续跑：记录后以同一组 `--repo` / `--api-*` 等参数执行 `run`（继续发送下一条提示词/推进循环），退出码为 `run` 的退出码。
  - 续跑发出的提示词会在原提示词后附上「用户已拍板」区块（问题、选择、备注），避免执行会话重复提同一问题；只附首条，后续阶段提示词仍原样发送。
  - 若 `next.json` 仍为 `await_user`（`prompt_file` 为 `null`）且待拍板已针对同一问题记录选择：`run` 视为用户已拍板，按默认提示词文件 `.cache/loop/next-prompt.md` 继续推进（不改写 `next.json`，由执行会话完成后覆写）。
- `--no-resume`：只记录不续跑，退出码 0。

### 与 `question` 工具的配合流程

1. 主 Agent 判断触发决策点 → 执行 `decision write ...`（或 `design-gate ...`），把输出题面交给 opencode 的 `question` 工具（一次 ≤4 题、每题 2–3 选项、首项 `(Recommended)` 附代价、不替用户填答）。
2. 用户选择后，主 Agent 执行 `decide --choice "<选项label>" [--note "..."]`；记录写回 `pending.json` 并追加 `history.jsonl`，默认自动续跑循环。
3. 若会话运行中由 `form.created` 触发：循环器自动写待拍板文件并退出码 3（不代答）；用户回答后同样用 `decide` 记录并续跑。
4. `next.json` 为 `await_user` 时也会生成待拍板文件（同问题已回答过则不重复生成）；对该待拍板执行 `decide` 后自动续跑会按已拍板继续推进。
5. `form.created` / `await_user` 自动生成的待拍板文件会先把内部代号改写成直白说法（如 `S3`→迭代规划、`AC-1`→验收条目、`next.json`→循环出口文件），并把技术细节脱敏（如 `462 行`→「一批代码改动（具体数字见执行记录）」、路径→「相关文件」、标识符/命令参数→「相关设置」/「相关命令参数」），不流入 `pending.json` / `pending.md` / 终端题面输出；`question` 不使用表单通用标题（如 `Questions`），改用一句白话问题（优先取表单题干文本，取不到时用「推进到「阶段」时，执行会话停下来问了你一件事：…」句式）；`pending.md` 固定章节为「问题是什么 / 你要决定什么 / 选项与风险 / 推荐与理由 / 如何回答」。

### `design-gate`：设计闸门

```bash
node .opencode/loop/iter-loop.mjs design-gate combat-ai --feature "新增敌人战斗数值与技能玩法" \
  [--design-doc docs/design/combat-ai.md] [--level L1] [--questions "q1|q2"] [--repo <path>]
```

| 选项 | 说明 |
|---|---|
| `<slug>` | 必填；字母数字与连字符（确认板文件名用） |
| `--feature "..."` | 必填；一句话需求 |
| `--design-doc <路径\|slug>` | 设计文档路径或 slug（按仓库根、`docs/design/`、`.cache/yuque/` 查找） |
| `--level L0\|L1\|L2` | 改动档位，默认 `L1` |
| `--questions "q1\|q2"` | 澄清问题（1–4 个，`\|` 分隔）；缺省按需求自动生成 ≤4 个 |
| `--user-confirmed "<原话要点>"` | 用户已明确确认设计定案（记录原话要点后跳过） |
| `--force` | 已有未回答的待拍板决定时覆盖（默认拒绝） |

- **触发条件（任一）**：涉及玩法 / 数值 / UI 交互 / 美术规格（按 `--feature` 关键词判断）；无设计文档或设计文档不存在；设计文档未达「已完成」；「待确认」区有影响实现的未决项。
- **跳过条件**：`L0` 小修；`--user-confirmed`（用户已明确确认设计定案，记录原话要点）；设计文档已完成、无未决项且不涉及玩法 / 数值 / UI 交互 / 美术规格。跳过时只输出跳过原因（退出码 0），不写确认板、不写待拍板文件。
- **触发时**：写确认板 `.cache/design-board/<YYYY-MM-DD>-<slug>.md` 与待拍板文件，输出三选一题面「确认开工 / 修改 / 暂缓」，首项 `确认开工` 标 `(Recommended)` 并附代价。
- **措辞校验范围**：`--feature`（功能需求）、`--questions`（澄清问题）与生成的题面/背景/选项/推荐理由全部在内；`--feature` 或 `--questions` 含内部代号或技术细节即拒绝并报错、不写确认板与待拍板文件，提示改写为老板汇报式白话。

## 检查点（protocol §6.2）

```bash
node .opencode/loop/iter-loop.mjs checkpoint create IT-001
node .opencode/loop/iter-loop.mjs checkpoint restore IT-001
node .opencode/loop/iter-loop.mjs checkpoint list
```

- `create`：`git stash create` 捕获已跟踪文件的未提交改动（无改动则取 `HEAD`），写入私有 ref `refs/checkpoints/<IT-###>`；
  并把 `git status --short` 与 `git diff --stat` 写入 `.cache/checkpoints/<IT-###>.status` / `.diffstat`。
- `restore`：先打印 `git status --short`，再对与检查点不同的已跟踪文件逐个
  `git restore --source=refs/checkpoints/<IT-###> -- <path>`；检查点之后新增的已跟踪/未跟踪文件逐个删除
  （检查点创建时已存在的未跟踪文件保留）。不使用 `reset --hard` / `checkout --` / `clean -fd`。
- 私有 ref 禁止 push；通过后可用 `git update-ref -d refs/checkpoints/<IT-###>` 清理。

## 测试

```bash
node --test .opencode/loop/test/
```

测试包含 `test/iter-loop.test.mjs`（循环器回归 + 待答表单补查用例）与 `test/decision-channel.test.mjs`（人工决策通道 A4-1 ~ A4-4 与老板汇报式白话校验），共 67 例。
`test/index.js` 让 `node --test .opencode/loop/test/` 在 Node 24（Windows 不接受目录参数）下也能跑全部用例；也可用 `node --test .opencode/loop/test/*.test.mjs`。
测试使用本地 mock HTTP/SSE 服务与临时仓库目录，不依赖真实模型调用，也不改动真实仓库文件。
