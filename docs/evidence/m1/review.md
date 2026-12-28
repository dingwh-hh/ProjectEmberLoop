# M1-22 独立审查汇总（M1 自动化迭代框架）

- 汇总：evaluator（M1-22 收口补证子代理；三轮审查均由未参与 M1 实现的独立评估子代理执行）
- 日期：2026-12-28
- 审查对象：全局 `~/.config/opencode/plugins/scheduler/**`、`~/.config/opencode/scripts/**`、`~/.config/opencode/ac/roguelike/**`；`Project/ProjectEmberLoop` 的 `.opencode/**`、`scheduler/**`、`scripts/**`、`docs/evidence/scheduler/**`、`docs/evidence/gate/**`、`.delegations/**`、`VERSIONS.json`；`md/游戏自动化-完整方案.md` §12（v3.34.4 → v3.34.5）
- 判据：`md/游戏自动化-完整方案.md` §12.1–§12.13（含 §12.13 AC-S1..S20）、§4.8（含 §4.8.1）、§4.4；§10 第 10 条「新功能九项审查」；§16（3 轮上限）
- 轮次结论：第 1 轮 **VERDICT: FAIL**（7 Important / 9 Nit / 1 Pre-existing）→ 第 2 轮 **VERDICT: FAIL**（3 Important / 5 Nit）→ 第 3 轮 **VERDICT: FAIL**（1 Important / 5 Nit）
- 最终裁定：**用户 2026-12-28 裁定「裁定放行（推荐）」**——接受第 3 轮剩余 1 条 Important（4 份 AC 证据 `build.dirty=true`，由 AC 前置删/改已跟踪文件所致，行为判据均已 pass）作为已知限制，写入 handoff ④，继续 M1 收口
- 记录来源：三轮审查报告原文留存于本机 opencode 会话库——第 1 轮 `ses_d4398a7dbfferA9Zsf4KYQCShR`（19:34 返回）；第 2 轮 `ses_d436cb392ffe02vlEXcRi24Us3`（20:25 返回）；第 3 轮同会话续审（20:51 返回）。本文件为三轮原文的逐条汇总，不改写 finding 内容。

## 1. 三轮结论一览

| 轮次 | 时点 | VERDICT | Important | Nit | Pre-existing | 本轮修复 | 复核结果 |
|---|---|---|---|---|---|---|---|
| 第 1 轮 | 19:26–19:34 | FAIL | 7（#1–#7） | 9（#8–#16） | 1（#17） | M1-10（代码）+ `0e6b152` / `f0f0ab5` / `9faa766` | 第 2 轮复核：Important 已修 6 条（#1–#6）；#7 未修透 |
| 第 2 轮 | 20:14–20:25 | FAIL | 3（#1–#3） | 5（#4–#8） | 0 | M1-17（`b19ceea`）+ 方案 v3.34.5 + `bf6e140` 重跑证据 | 第 3 轮复核：Important 已修 2 条（#2、#3）；#1 未修透 |
| 第 3 轮 | 20:46–20:51 | FAIL | 1（#1） | 5（#2–#6） | 0 | 未再修（§16.5：3 轮上限，停止并上报用户裁定） | 用户裁定放行（推荐） |

> 注：任务简报原记第 1 轮「8 Nit」；按第 1 轮审查原文逐条核对为 9 条 Nit（#8–#16）+ 1 条 Pre-existing（#17），本表以原文为准。

## 2. 第 1 轮 FINDINGS（7 Important / 9 Nit / 1 Pre-existing）

审查时点：M1 交付物未提交（工作树 untracked；门禁回执 `all-run-20261228-192004.json`）。

### 2.1 Important（7 条：6 条已修，1 条转入第 2/3 轮）

1. `docs/evidence/gate/all-run-20261228-192004.json:1`｜独立重算 `scripts\hash.ps1 compare` 输出 `hash_match= False`：回执 `code_hash= ac5f3654…`（`file_count= 211`），当前工作树 `code_hash= ac0381f1…`（`file_count= 220`）；19:20:04 回执之后 `docs/evidence/scheduler` 下 14 个文件被改写/新增，该目录计入 `code_hash`｜判据 §4.8 ①「独立重算的 code_hash 与回执一致；不匹配即 verdict=FAIL」— [Important]｜**已修**：第 2 轮复核 `hash.ps1 compare` → `hash_match= True`（当时 `code_hash= 05b38276…`、`receipt= all-run-20261228-201218.json`；最新回执 `all-run-20261228-204254.json` `code_hash= d67f93cf…`）
2. `scheduler/verify.py:566`（+ `scheduler/spec/ac.manifest.json:1` 顶层仅 `acs`/`retired`）｜§12.9 红线 3 要求的 `allowed_commands` 白名单在全部实现中 grep 0 命中；verify.py 无条件执行 manifest 条目的 `command`，未列入白名单的命令不判 fail、不记 policy_denied｜判据 §12.9「判据执行器只执行 allowed_commands 列出的命令；未列入白名单的命令不执行，verdict=fail 并在审计记录 policy_denied」— [Important]｜**已修**：`ac.manifest.json` 顶层 `allowed_commands` 9 条与 9 条 AC 的 `command` 逐条相等；`verify.py:262-319,607-632` 未列入者不执行 → `verdict=fail` + `policy_denied=1` 审计（fail-closed）
3. `.opencode/opencode.jsonc:1-6`、`.opencode/agents/scheduler-worker.md:7-11`、`cli.mjs:2400-2413`｜§12.9 红线 1 要求 permissions 将 edit 限定在 workspace_root：工作区配置无 permissions，worker 的 `edit`/`shell` 均为 `allow "*"`；非交互审批决策器（permission hook）在 task-dispatch.mjs、cli.mjs 中 grep 0 命中｜判据 §12.9 三条红线「用配置 + 插件兜底」+ §12.2 权限判定行 — [Important]｜**已修**：`.opencode/opencode.jsonc:6-18` 新增 `permissions` 数组（edit 仅工作区 allow、`*` deny；危险 shell 为 ask）；`task-dispatch.mjs:332-356` 注册 `ctx.permission.hook("evaluate")`；`audit.jsonl` 有真实 hook 记录（`dangerous_shell_denied`、`outside_workspace_edit_denied`）
4. `scheduler/spec/task.schema.json:80-95`、`cli.mjs:2455`、`task-graph.mjs:817`｜`budget.max_tokens` 与 `max_minutes` 在实现中 grep 0 命中，预算终止只实现 `max_steps`｜判据 §12.4「预算与终止：… max_tokens 超限、或 max_minutes 超时 … 写 terminated=budget … 置 blocked」＋ §12.10「失控循环」— [Important]｜**已修**：`task-graph.mjs:164-188` 实现 `normalizeBudget`/`budgetExhausted`（maxSteps/maxTokens/maxMinutes），接入 `task-graph.mjs:454-459,943,1254`、`cli.mjs:2556,2796-2799`；`run-S3.json` 仍 `terminated=budget`（max_steps=1）
5. `cli.mjs:2374-2393`、`task-graph.mjs:1007-1026`｜run.json 的 verdicts 被改写成规范投影与真实记录矛盾：`run-S1.json` verdicts[0] `run_id= "run-T-001"`、`ran_at= 2026-12-28T16:50:02+08:00`（HEAD 提交时间），`output_ref` 指向的 `AC-S1-SAMPLE.txt:3-7` 写的是 `run_id: S6b`；run-S12 同样｜判据 §12.7 verdict 字段「run_id（本次运行唯一 ID）… ran_at（执行时间）」、§12.8「run.json 的 verdicts 数据来源 = §12.7 判据执行记录」— [Important]｜**已修（主项）**：`run-S1.json` verdicts[0] `run_id= S1`、`ran_at= 2026-12-28T20:37:27+08:00`，与 `verdicts-S1-attempt1.json` 一致；`canonicalVerdict`（`cli.mjs:2448-2471`、`task-graph.mjs:1084-1107`）不再改写真实值（残留 `output_ref` 覆盖问题转为第 2 轮 #2）
6. `docs/evidence/scheduler/AC-S10.txt:9-11`｜AC-S10 原文要求 `Test-Path shared\data\combat.json` 观察到 `False`；实际 combat.json 为 True（M0 既有产物），改用缺失 `docs/design/enemy-hit.md` 验证 handoff_missing｜判据 §12.13 AC-S10 原文 — [Important]｜**已修**：方案 v3.34.4 修订 AC-S10 文本（仅故意缺失 `docs/design/enemy-hit.md`）；`AC-S10.txt:4,15,36,42-48`、`run-S10a/b.json` 与之一致
7. `docs/evidence/scheduler/run-S1.json`（build 字段）等全部 run-*.json｜全部证据 `build.dirty=true`（head `d559ef9`），且 M1 交付物尚未提交｜判据 §12.8「同一 head 下 dirty=true 的结果不得作为版本收口证据」→ 收口前须在干净 build 上重跑门禁与证据 — [Important]｜**未修透**：只修了一半，转入第 2 轮 #1、第 3 轮 #1，最终被用户裁定放行（见第 5 节）

### 2.2 Nit（9 条：#8–#16）

8. `task-graph.mjs:1032-1036`（`syntheticSessionId`）｜AC-S12 的 attempts[0]/[1].session_id 是本地 sha256 合成 id（`ses_local_…_a1/_a2`），不是真实新建的 opencode 会话；`new_session= True` 只证明两个合成字符串不同｜判据 §12.7.1 第 3 条 — [Nit]｜**未修**：当前 `task-graph.mjs:1131-1134,1237,1306` 仍用 `ses_local_*`
9. `cli.mjs:1599-1634`（`syncFixtureManifests`）｜`ac-import --out` 做契约外隐式写：扫描 `scheduler/spec/fixtures/*manifest*.json` 并把同 id 条目整条替换｜判据 §12.7.3「ac-import --out」语义未授权跨文件改写 — [Nit]｜**已修**（M1-10 修复项 5）
10. `cli.mjs:1917-1954`（`ensureSchedulerServer`）｜spawn detached `opencode-cli serve --hostname 127.0.0.1 --port 4096` 后永不停止；审查时实测仍有对应 opencode-cli 在运行｜判据 资源释放 + §4.8.1 第 2 行「清理后复检 stale_processes= 0」— [Nit]｜**已修**：`cli.mjs:1998-2003,2026` 自启 serve 的 stop（第 2 轮 COVERED）；本轮收口复检无 `--port 4096` 进程
11. `cli.mjs:1783-1797`（`cmdAcImport` 默认路径 brief）｜不带 `--out` 的 `ac-import --format brief` 把草稿直接 writeJson 进项目分片并 return 0，未经 ac-lint/precheck 复校｜判据 §12.7.3 规则 1/8「草稿不能直接入库」＋ §12.7.4 硬规则 1 — [Nit]｜**已修**（M1-10 修复项 5）
12. `task-graph.mjs:838-842`；`cli.mjs:2053-2057`、`:2639`｜runTaskGraph 临时清单 unlink 不在 finally；EventCollector.stop() 不在 finally；waitReady() 返回值被忽略｜判据 资源释放/时序与回调 — [Nit]｜**已修**：第 2 轮 COVERED `cli.mjs:2785-2787,2865-2870`、`task-graph.mjs:895-897`（finally）
13. `scripts/hash.ps1:11`、`scripts/verify.ps1:11`｜薄入口固定追加 `-Repo $repoRoot`，调用方再传 `-Repo` 时报 parameter 'Repo' is specified more than once 并 exit 1｜判据 可用性/旧行为兼容 — [Nit]｜**已修**：第 2 轮 COVERED `ProjectEmberLoop/scripts/hash.ps1:10-17`（薄入口 -Repo 去重）
14. `cli.mjs:891-910`、`:1231-1234,1419-1430,1503-1510`｜§12.7.4 硬规则 3「只有编排器可调 ac add/edit/delete」无执行者校验，仅靠环境变量 `SCHEDULER_ACTOR` 打标｜判据 §12.7.4 硬规则 3 — [Nit]｜**已修**（M1-10 修复项 5「SCHEDULER_ACTOR 校验」）
15. `docs/evidence/scheduler/AC-S11.txt`、`AC-S12.txt`、`AC-S16.txt`、`AC-S17.txt`、`AC-S19.txt`、`AC-S20.txt` 末尾｜6 份缺其余 14 份使用的 `verdict= PASS` 行｜判据 §12.13 证据形态一致性 — [Nit]｜**已修**：第 2 轮复核 20/20 含 `verdict= PASS`
16. `client/CombatBridge.cs.uid`、`client/main.gd.uid`、`docs/design/enemy-hit.md`、`client/Art/Sprites/enemy_b_hit_01.png(.import)`、`VERSIONS.json:1`｜新增/改动不在任一任务边界清单内且未登记（Godot 副产物、AC-S10/S11 运行产物、总账同步）｜判据 §10 改动面（允许清单/连带登记）→ 建议登记或清理 — [Nit]｜**已登记**：逐条纳入 `0e6b152` 提交与 M1 收口 allowlist（规则 `m1-fixture-artifacts` / `m1-godot-sideproducts` / `m1-versions`，见 `docs/evidence/gate/out-of-scope-m1.json`）

### 2.3 范围外（Pre-existing，1 条）

17. `scheduler/spec/task.schema.json:122` vs `scheduler/spec/fixtures/tasks-stuck.json:6` vs `watchdog.mjs:361`｜schema 的 status 枚举是 `pending/dispatched/…`（§12.4），watchdog 的 `not_dispatched` 只认 `ready`（§12.6.1），schema 合法任务（pending）永远不会触发漏派发检测；规范原文自身冲突｜判据 §12.4 vs §12.6.1 — [Pre-existing]｜**保留记账**（非本批引入）

## 3. 第 2 轮 FINDINGS（3 Important / 5 Nit）

审查时点：`0e6b152` / `f0f0ab5` / `9faa766` 之后（HEAD `9faa766`，方案 v3.34.4）。

### 3.1 Important（3 条：2 条已修，1 条转入第 3 轮）

1. `docs/evidence/scheduler/run-S10a.json:57`、`run-S11a.json:123`、`run-S12.json:74,95`；`run-S1.json:96` vs `:129`；`verdicts-S1/S6a/S6b/S12-*`；`AC-S4.txt:5`、`AC-S5.txt:5`、`AC-S7.txt:5`、`AC-S8.txt:5`、`AC-S14.txt:5`｜第 1 轮 #7 只修了一半：S10a/S11a/S12 的 `build.dirty` 仍为 true；run-S1/S6a/S6b 同一 run.json 内 verdict 的 `build.dirty=true` 与顶层 `build.dirty=false` 互相矛盾；AC-S4/S5/S7/S8/S14 证据头仍 `HEAD: d559ef9 (dirty)`｜判据 §12.8「同一 head 下 dirty=true 的结果不得作为版本收口证据」＋第 1 轮 #7 — [Important]｜**部分修**（`b19ceea` 统一 `build.dirty` 口径为 `git status --porcelain -uall` 排除 `docs/evidence/**` 与 `.delegations/**`；`bf6e140` 重跑后绝大多数转 false）→ 未修透部分转入第 3 轮 #1
2. `docs/evidence/scheduler/AC-S1-SAMPLE.txt:3,7` 对 `run-S1.json` verdicts[0]｜该文件现值属于 S6b（`run_id: S6b`），而 run-S1.json 与 run-S6a.json 的 `output_ref` 都指向同一文件；根因 `scheduler/verify.py:590` 用 `safe_filename(ac_id)` 生成固定文件名，后一次运行覆盖前一次｜判据 §12.8「证据只追加…一经写入不再改写」「每条证据可回溯到 run_id 与 build.head」— [Important]｜**已修**：`verify.py:609` 改 `{ac_id}-{run_id}.txt`；`AC-S1-SAMPLE-S1/S6a/S6b.txt` 三文件独立存在；全量 `output_ref` 对账 0 条不匹配
3. `md/游戏自动化-完整方案.md:1634`（AC-S6）vs `AC-S6.txt:13`｜按 AC-S6 原文命令实跑得 `key_fields_equal= False`（差异仅 run_id S6a/S6b 与 ran_at）；AC-S6.txt 已按剔除易变字段比对才得 True，但方案正文未同步修订｜判据 §12.13 AC-S6＋第 1 轮 #5 要求 — [Important]｜**已修**：方案 v3.34.5 `:1636` 将剔除字段扩为 `run_id/ran_at/duration_ms/history/output_ref` 并标注「剔除后逐字段相等」；按方案原文命令实跑 `key_fields_equal= True`

### 3.2 Nit（5 条：#4–#8）

4. `AC-S4.txt:25`、`AC-S7.txt:27`、`AC-S17.txt:22,82`｜刷新后证据内容仍与现状不符：AC-S4 记 `lines= 58`（当前 events-S1 实为 36 行）；AC-S7 内嵌 `VERSIONS.json` 仍 v3.34.3；AC-S17 记 `ac_count=2`（当前 fixture 3 条）｜判据 证据与当前产物一致（§4.8 对账 / §12.8）— [Nit]｜**已修**：`bf6e140` 重跑后 AC-S4 `lines= 44`（= 当前 events-S1 44 行）、AC-S7 为 v3.34.5、AC-S17 按当前 fixture（acs 3 / retired ["AC-X"]）重生成
5. `cli.mjs:2796-2797`、`task-graph.mjs:164-173` vs 方案 `:1000,1019`｜interactive dispatch 的 `budgetExhausted` 未传 `executed`，LLM 会话路径 `budget.max_steps` 永不触发；`normalizeBudget` 缺省 `max_tokens` 返回 null（未落地「首版默认 150000」）；无 max_tokens/max_minutes 阈值触发用例｜判据 §12.4「预算四项任一耗尽即停」＋新增预算分支无负向证据 — [Nit]｜**已修**：`b19ceea`（`scheduler/spec/fixtures/budget-selftest.mjs` 6/6 pass，含 `default_max_tokens=150000` 与 max_steps/max_tokens/max_minutes 触发；interactive dispatch 传 `executed`）
6. `.opencode/opencode.jsonc:10-18`、`task-dispatch.mjs:116-129`｜§12.9 红线 3 后半「用 permissions 的 shell 规则把白名单外命令设为 ask 或 deny」未落地：配置为 shell `*` allow + 仅危险命令 ask；hook 的 `PREAPPROVED_SHELL_PATTERNS` 分支只在 `inputEffect === "ask"` 时执行｜判据 §12.9 红线 3 表 — [Nit]｜**未修**（第 3 轮 #6 复述）
7. `run-S10b.json` + `.delegations/T-PROG.md` + `result-T-PLAN.json`｜run-S10b 的 `brief_path` 文件已被 AC-S11b 覆盖；S10b 的 `result-T-PLAN.json` 复用自 AC-S11 残留，使 S10b 简报多出第三条交接路径（`brief_chars= 277`），跨 AC 存在次序依赖｜判据 §12.8 证据可回溯与当前文件一致、AC-S10 样本自洽 — [Nit]｜**未修**（第 3 轮 #5 复述）
8. `.opencode/opencode.jsonc:7-8`｜edit allow 规则写死绝对路径 `D:/dingwenhao/workbuddy/游戏服务器/Project/ProjectEmberLoop`，仓库搬移或重命名后 allow 规则失配、全部 edit 落到 `*` deny｜判据 §12.9「edit 的 resource 限定在 workspace_root 内」的可移植性 — [Nit]｜**未修**（当前配置仍写死绝对路径）

## 4. 第 3 轮 FINDINGS（1 Important / 5 Nit）

审查时点：`b19ceea` + `bf6e140` 之后（HEAD `bf6e140`，方案 v3.34.5，全部 AC-S 证据重跑至 `build.head= b19ceea`）。

### 4.1 Important（1 条：未修，用户裁定放行）

1. `docs/evidence/scheduler/run-S10a.json:57`、`run-S11a.json:123`、`verdicts-AC-S17.json:25`、`verdicts-AC-S19.json:25`｜第 2 轮 #1 未修透：4 份 AC-S 收口证据的当前记录仍为 `build.dirty=true`（head 均为 b19ceea）。`AC-S17/S19` 的 dirty 来自改写已跟踪 fixture `scheduler/spec/fixtures/ac.manifest-crud.json`；`S10a/S11a` 来自删除已跟踪的 `docs/design/enemy-hit.md` / `client/Art/Sprites/enemy_b_hit_01.png(.import)`。行为判据均已 PASS，但 §12.8「dirty=true 不得作为版本收口证据」未给这些路径豁免｜判据 §12.8:1547＋第 2 轮 Important #1 — [Important]｜**未修 → 用户裁定放行**（2026-12-28「裁定放行（推荐）」，作为已知限制写入 handoff ④）

### 4.2 Nit（5 条：#2–#6）

2. `md/游戏自动化-完整方案.md:1179,1230`、`scheduler/verify.py:609`｜§12.7 仍写「原始输出存到 `docs/evidence/scheduler/<ac_id>.txt`」，实现已改为 `<ac_id>-<run_id>.txt`（v3.34.5 只改了 AC-S6 与 §12.8，未同步 §12.7 正文）｜判据 §12.7 执行器职责与实际 output_ref 一致 — [Nit]｜**未修**
3. `md/游戏自动化-完整方案.md:1542` vs `:1549`；`:1694` vs `:1636`｜§12.8 表行 1542 仍定义 `dirty = git status --porcelain 是否非空`，与 1549 新口径并存冲突；v3.34.5 承接映射表 1694 只写剔除 4 个易变字段，AC-S6 原文 1636 实际剔除 5 个（含 output_ref）｜判据 方案内部同一规则只定义一次且一致 — [Nit]｜**未修**
4. `.delegations/T-REDISPATCH-attempt2.md`（失败输出摘录行） vs `run-S12.json` verdict `output_ref= docs/evidence/scheduler/AC-REDISPATCH-SAMPLE-S12.txt`｜重派简报仍是旧版本，引用旧文件名 `AC-REDISPATCH-SAMPLE.txt`，与当前判决 output_ref 新文件名不一致｜判据 §12.8 证据可回溯、证据路径一致 — [Nit]｜**未修**（当前文件仍含旧文件名）
5. `docs/evidence/scheduler/run-S10b.json`（T-PROG brief，`brief_chars= 277`）｜S10b 简报仍带来自 AC-S11 残留 `result-T-PLAN.json` 的第三条交接路径 `docs/evidence/scheduler/asset-contract-enemy_b_hit_01.json`；AC-S10 只应依赖 `docs/design/enemy-hit.md` 与 `shared/data/combat.json`，跨 AC 顺序耦合仍在｜判据 §12.13 AC-S10 样本自洽、证据可复现 — [Nit]｜**未修**
6. `.opencode/opencode.jsonc:10-18`、`task-dispatch.mjs:116-129`｜§12.9 红线 3 的 shell 白名单规则仍未落地（同第 2 轮 #6）｜判据 §12.9 红线 3 表 — [Nit]｜**未修**

## 5. 放行裁定（用户 2026-12-28）

- 触发：§16.5「3 轮仍有 Important 即停止，把每轮 finding 清单与已试方案交用户裁定，禁止继续空转，也禁止自行把 Important 降级成 Nit」。
- 提问（主会话 question，选项与说明原文）：
  - 「M1 独立审查已到 3 轮上限：第 1 轮 7 条 Important → 修 6；第 2 轮 3 条 → 修 2；第 3 轮仅剩 1 条：4 份 AC 证据（run-S10a、run-S11a、verdicts-AC-S17、verdicts-AC-S19）的 build.dirty= true——这些 AC 的前置本身要删/改已跟踪文件（docs/design/enemy-hit.md、client/Art/Sprites/enemy_b_hit_01.png、scheduler/spec/fixtures/ac.manifest-crud.json），被 §12.8「同一 head 下 dirty=true 不得作为版本收口证据」卡住（行为判据均已 PASS）。按 §16.5 停止并交你裁定：」
  - 选项：①「裁定放行（推荐）」——接受 4 份 dirty=true 为已知限制（AC 前置性改动所致），写入 handoff ④，继续 M1 收口（缺漏审计 → handoff → 出口闸）；②「再修一轮」——把 §12.8 dirty 口径加豁免或改 AC 前置不动已跟踪文件，重跑 4 份证据后再审（超 3 轮上限，需明确同意）。
- 用户答复：**「裁定放行（推荐）」**（2026-12-28，question 返回）。
- 放行含义与处置：4 份 `build.dirty=true` 证据（`run-S10a.json`、`run-S11a.json`、`verdicts-AC-S17.json`、`verdicts-AC-S19.json`）作为已知限制登记进 M1 handoff ④ 遗留问题；其余 AC-S 证据为 `build.dirty=false`（head `b19ceea`）；继续 M1 收口流程（缺漏审计 → handoff → 出口闸）。

## 6. 剩余清单（放行时仍未关闭）

### 6.1 剩余 Important（1 条，已放行为已知限制）

- 第 3 轮 #1：4 份证据 `build.dirty=true`（`run-S10a.json:57`、`run-S11a.json:123`、`verdicts-AC-S17.json:25`、`verdicts-AC-S19.json:25`）— [Important] — 已知限制。

### 6.2 剩余 Nit（去重后 8 条）

1. `task-graph.mjs:1131-1134,1237,1306`｜AC-S12 的重派会话 id 仍为 `ses_local_*` 合成 id（第 1 轮 #8）— [Nit]
2. `.opencode/opencode.jsonc:10-18`、`task-dispatch.mjs:116-129`｜§12.9 红线 3 shell 白名单规则未落地（第 2 轮 #6、第 3 轮 #6）— [Nit]
3. `.opencode/opencode.jsonc:7-8`｜edit allow 硬编码绝对路径（第 2 轮 #8）— [Nit]
4. `run-S10b.json`、`.delegations/T-PROG.md`、`result-T-PLAN.json`｜S10b 跨 AC 次序依赖（第 2 轮 #7、第 3 轮 #5）— [Nit]
5. 方案 §12.7:1179,1230｜输出文件名 `<ac_id>.txt` 未同步为 `<ac_id>-<run_id>.txt`（第 3 轮 #2）— [Nit]
6. 方案 §12.8:1542 vs :1549、:1694 vs :1636｜dirty 口径并存冲突 + 承接映射表缺 output_ref（第 3 轮 #3）— [Nit]
7. `.delegations/T-REDISPATCH-attempt2.md`（及 `verdicts-S12-attempt1.json` 失败摘录）｜引用旧文件名 `AC-REDISPATCH-SAMPLE.txt`（第 3 轮 #4）— [Nit]
8. `scheduler/spec/task.schema.json:122` vs `watchdog.mjs:361`｜status 枚举与 `not_dispatched` 口径冲突 — [Pre-existing]（第 1 轮 #17，规范原文冲突，保留记账）

## 7. 复验锚点

- 第 2 轮复核门禁：`hash.ps1 compare` → `hash_match= True`、`code_hash= d67f93cf…`、`receipt= docs/evidence/gate/all-run-20261228-204254.json`、退出码 0；`verify.ps1 -Stage all -NoWrite` → `verdict= PASS checks_total= 13 enforce= 8 failed= 0 out_of_scope= 0 stale_observe= 0`。
- 最新门禁回执 `docs/evidence/gate/all-run-20261228-204254.json`：`stage= all`、`verdict= PASS`、`code_hash= d67f93cfc92f431c8cc79f136ba8d2301cb974205668fd011a62bb0e1f2930b8`、`code_hash_file_count= 233`、`head= b19ceea5b37bdbef92c766b15a6d39f06918f8f9`、`out_of_scope= 0`。
- 管理命令：`ac-lint` → `ac_lint= pass ac_count= 9`；`precheck` → `dispatch= allow`；`budget-selftest.mjs` 6/6 pass。
- AC 证据：`docs/evidence/scheduler/AC-S1..S20.txt` 20/20 存在且含 `verdict= PASS`（head `b19ceea`；4 份相关 run/verdicts 记录 `build.dirty=true` 按第 5 节放行）。
- 提交：`0e6b152`（M1 交付 175 文件）→ `f0f0ab5`（VERSIONS v3.34.4）→ `9faa766`（证据刷新 33 文件）→ `b19ceea`（第 2 轮修复 3 文件）→ `bf6e140`（第 2 轮干净 build 重跑 64 文件，HEAD）。
