# IT-000 交接：文档产出接入（doc-flow）

- 迭代号：IT-000 ｜ 内部版本：v0.1.0-dev.0 ｜ 发布版本：无 ｜ rules_version：1 ｜ protocol_version：0.1.0
- 阶段：S8（收口）｜ 分支：main ｜ 最近提交：771de61（阶段 6 改动未提交，工作区含既有外来改动）
- 验证状态：阶段 6 三条验收通过（草稿写入闭环 / 归档被拒 / 收口三处一致 + 三项强制输出）

## 1. 当前状态

| 项 | 值 |
|---|---|
| iteration_id | IT-000（本次收口迭代号） |
| next_iteration_id | IT-001 |
| internal_version | v0.1.0-dev.0 |
| stage | S8 |
| handoff | docs/handoff/IT-000-doc-flow.md |
| 设计文档 | 语雀 `system-doc-flow-smoke`（Idea，草稿，含 `### Iteration` IT-000 条目） |
| 下一迭代 | IT-001 尚未开工 |

## 2. 本版改了什么

| 类别 | 改动 |
|---|---|
| 文档流程工具 | 新增 `scripts/docs_flow.py`：pull / push / set-status / archive / import-ac |
| 设计模板 | 新增 `docs/templates/design-doc.md`（5 段 + 生命周期型文档头） |
| 交接与索引 | 新增 `docs/handoff/IT-000-doc-flow.md`、`docs/handoff/README.md` |
| 状态真源 | 更新 `version.json`：stage=S8、handoff=docs/handoff/IT-000-doc-flow.md、updated_at、next_action |
| 语雀新库 | `dingwh-0ud9t/rvo321`：顶层 Handbook→Idea→Pending→Finished；Handbook 下 wiki-home、wiki-glossary、Workflow（3 条旧库链接）、Prompts（空）；Idea 下 system-doc-flow-smoke |
| 关联设计文档 | 语雀 `system-doc-flow-smoke` 追加 `### Iteration` IT-000 条目（历史未改写） |
| 规则 / 版本 | 未触规则，rules_version 不变；未发布 |

## 3. 验证与证据

- 验收 (a) 草稿写入闭环：`python scripts/docs_flow.py push system-doc-flow-smoke .cache/yuque/system-doc-flow-smoke.md` → exit 0、`verified=true`、`match=byte-for-byte`、本地/远端正文 sha256 相同；`docs.py get --body-only` 读回正文与本地正文一致（换行归一后）；`.cache/yuque/system-doc-flow-smoke.bak.md` 存在。
- 验收 (b) 归档被拒：`python scripts/docs_flow.py archive system-doc-flow-smoke` → exit 3、`rejected=true`，原因含「Open 非空」与「缺 --confirm」；文档状态仍为「草稿」、TOC 仍在 Idea。
- 验收 (c) 收口三处一致：本文件 ≤120 行且含六节与「新会话开工指令」；`docs/handoff/README.md` 已登记；`version.json.handoff` 指向本文件、`iteration_id=IT-000`；设计文档 `system-doc-flow-smoke` 的 `### Iteration` 含 IT-000 条目。
- 证据原文：`.delegations/stage6-evidence.md`（工作区根）。
- 本机无 Go / protoc / CI 改动；不适用「待 CI 验证」。

## 4. 遗留与风险

- 既有外来改动（`.opencode/agents/*`、`client/**`、`scheduler/**`、`docs/evidence/scheduler/**` 等）未纳入本迭代、未提交。
- 语雀三篇规范不复制到新库，仅旧库链接（用户已拍板）；若用户后续要求迁入，需另行迭代。
- `scripts/docs_flow.py import-ac` 默认只输出等价命令，不实际入库（避免改动 `scheduler/**` 与既有 changelog）；需要时加 `--execute`。
- 方案文档《调度器自动迭代优化方案.md》状态待全部阶段完成后由主 Agent 改（用户已拍板，本轮不动）。

## 5. 下一步

- `next_iteration_id`：IT-001；`下一次应复制阶段：S0 方向输入与澄清`（IT-001 开工）。
- 相关文档 / 路径：`AGENTS.md`、`version.json`、本交接、语雀 `wiki-home` / `wiki-glossary` / `system-doc-flow-smoke`、`md\调度器自动迭代优化方案.md` §4.7 / §5。
- 开工顺序：`AGENTS.md` → `version.json` → 本交接 → 语雀相关文档 / skill → 确认分支与工作区 → 按 `next_action` 开始。
- 下一迭代候选方向（≥2，完整提示词块见收尾输出）：
  1. 方向：阶段 7 角色体系落地（首推）｜目标：补齐 26 个角色定义并与循环器任务单 role 映射对齐｜范围要点：`.opencode/agents/*.md` 职责/权限/产出物、角色映射表、调度器 role 字段校验｜级别：L1｜依赖/风险：依赖 stage 6 文档规则；角色数量多、映射易漏，需脚本核对｜推荐度：高（首推）。
  2. 方向：循环出口与收尾一致性自动校验｜目标：对 `.cache/loop/next.json` 与交接/收尾三项输出做机械一致性检查｜范围要点：G12 校验脚本 / `flow-check` 扩展、样例与反例｜级别：L0｜依赖/风险：依赖 protocol §12.5 契约；需避免误报｜推荐度：中。
  3. 方向：方案文档状态与待确认收口｜目标：全部阶段完成后更新方案文档状态并关闭 §5 待确认项｜范围要点：方案文档状态行、§5 逐项结论｜级别：L0｜依赖/风险：需用户逐项拍板｜推荐度：中（依赖用户）。

## 6. 不要做

- 不复制三篇规范正文到新库；不写 `Handbook/Prompts` 区。
- 不删除语雀任何文档；不绕开 `archive` 检查直接改状态/移栏。
- 不改 `scheduler/**`、`client/**`、`.opencode/loop/**`、`.opencode/plugins/**`、`.opencode/agents/**`、`VERSIONS.json`、既有 `scripts/` 文件与既有设计文档正文。
- 不提交既有外来改动；不自行发布版本或打 tag；不改方案文档状态。

## 新会话开工指令

```text
【新会话开工指令（可直接粘贴）】
请按顺序读取：1) AGENTS.md；2) version.json；3) docs/handoff/IT-000-doc-flow.md；4) 语雀 wiki-home（https://www.yuque.com/dingwh-0ud9t/rvo321/wiki-home）、wiki-glossary（https://www.yuque.com/dingwh-0ud9t/rvo321/wiki-glossary）、system-doc-flow-smoke（https://www.yuque.com/dingwh-0ud9t/rvo321/system-doc-flow-smoke）、workflow-iteration-protocol、workflow-iteration-prompt-templates。
确认：分支 main、git status --short、iteration_id=IT-000（下一号见 next_iteration_id=IT-001）、internal_version=v0.1.0-dev.0、rules_version=1、next_action。
然后按 workflow-iteration-protocol S0 开始 IT-001（下一迭代方向见本交接 §5 候选清单）：先输出需求一句话与成功判据；方向有歧义时用 question（≤4 题，带推荐项）。
```
