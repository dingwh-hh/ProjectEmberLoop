// gate-recompute.test.mjs — 门禁 G1–G12 重算测试（临时 git 仓夹具；运行: node --test scripts/gate-recompute.test.mjs）
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SCRIPT = path.join(HERE, 'gate-recompute.mjs');
const TMP_BASE = 'C:/Users/b1229/AppData/Local/Temp/opencode';

function git(cwd, args) {
  const r = spawnSync('git', ['-C', cwd, ...args], { encoding: 'utf8' });
  return { ok: r.status === 0, out: (r.stdout || '').trim(), err: (r.stderr || '').trim(), status: r.status };
}
function write(root, rel, text) {
  const full = path.join(root, rel);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  fs.writeFileSync(full, text, 'utf8');
}
function handoff(iter, next, ver, rv) {
  return `# ${iter} 交接：门禁演示（demo）

- 迭代号：${iter} ｜ 内部版本：${ver} ｜ rules_version：${rv} ｜ protocol_version：0.1.0
- 阶段：S8 ｜ 分支：devAI

## 1. 当前状态

${iter} 收口，next_iteration_id=${next}。

## 2. 本版改了什么

- 演示改动。

## 3. 验证与证据

- 验收 AC-1：\`node test.mjs\` → \`ok= 1\` → exit 0；证据：\`docs/evidence/scheduler/AC-1-T-IT-001.txt\`、\`docs/evidence/scheduler/regression-T-IT-001.txt\`。
- QA：regression= pass，exit 0。

## 4. 遗留与风险

- 无。

## 5. 下一步

- next_iteration_id：${next}；下一次应复制阶段：S0。

## 6. 不要做

- 不改规则相关文件。

## 新会话开工指令

\`\`\`text
请读取 AGENTS.md → version.json → docs/handoff/${iter}-demo.md 后开始 ${next}。
\`\`\`
`;
}
function contractText({ includeRule = false } = {}) {
  const files = [
    '`version.json`',
    '`docs/handoff/IT-001-demo.md`（new）',
    '`docs/handoff/README.md`',
    '`docs/design/demo.md`',
    '`docs/evidence/scheduler/run-T-IT-001.json`（new）',
    '`docs/evidence/scheduler/review-T-IT-001.json`（new）',
    '`docs/evidence/scheduler/qa-full-T-IT-001.json`（new）',
    '`docs/evidence/scheduler/regression-T-IT-001.txt`（new）',
    '`docs/evidence/scheduler/verdicts-T-IT-001.json`（new）',
    '`docs/evidence/scheduler/AC-1-T-IT-001.txt`（new）',
    '`scheduler/spec/tasks/T-IT-001.json`（new）',
    '`docs/evidence/scheduler/extra-unlisted.txt`（new）',
  ];
  if (includeRule) files.push('`client/Core/Rule.cs`');
  return `# IT-001 改动契约

## 允许改动清单
${files.map((f) => `- ${f}`).join('\n')}

## 禁止改
${includeRule ? '- `shared/data/**`' : '- `client/Core/**`\n- `shared/data/**`'}

## 验收
- AC-1：执行 node test.mjs，观察到 ok= 1 → pass
`;
}

const YUQUE_DEMO = `<!--
缓存，以语雀为准
来源库：dingwh-0ud9t/rvo321（ProjectEmberLoop）
文档：system-demo
语雀 updated_at：2026-12-29T05:00:00.000Z
抓取时间：2026-12-29T14:00:00+08:00
-->

# system-demo

- 文档版本：0.1
- 状态：评审中
- 所属域：system
- 关联文档：wiki-home、wiki-glossary
- 最后更新：2026-12-29
- 负责人：game-designer

## Appendix

### Iteration

| 编号 | 日期 | 摘要 |
|---|---|---|
| IT-001 | 2026-12-29 | 演示收口 |
`;

// 构造临时仓：baseline(main) + IT-001 门禁全过的工作区状态；ruleChange=true 时改 client/Core/Rule.cs
function buildFixture(opts = {}) {
  fs.mkdirSync(TMP_BASE, { recursive: true });
  const dir = fs.mkdtempSync(path.join(TMP_BASE, 'stage3c-gate-'));
  const repo = path.join(dir, 'repo');
  fs.mkdirSync(repo, { recursive: true });
  git(repo, ['init', '-b', 'main']);
  git(repo, ['config', 'user.name', 'stage3c-test']);
  git(repo, ['config', 'user.email', 'stage3c-test@example.invalid']);
  write(repo, '.gitignore', '.cache/\n');
  write(repo, 'version.json', JSON.stringify({
    schema_version: 1, project: 'ProjectEmberLoop', branch: 'devAI', iteration_id: 'IT-000',
    internal_version: 'v0.1.0-dev.0', next_iteration_id: 'IT-001', release_version: null,
    last_released_internal_version: null, rules_version: 1, protocol_version: '0.1.0', stage: 'idle',
    handoff: 'docs/handoff/IT-000-base.md', updated_at: '2026-12-28T10:00:00+08:00', next_action: '开始 IT-001',
  }, null, 2) + '\n');
  write(repo, 'docs/handoff/IT-000-base.md', handoff('IT-000', 'IT-001', 'v0.1.0-dev.0', 1));
  write(repo, 'docs/handoff/README.md', '# 交接索引\n\n| 迭代号 | 文件 | 主题 | 日期 | 状态 |\n|---|---|---|---|---|\n| IT-000 | `docs/handoff/IT-000-base.md` | 初始 | 2026-12-28 | 历史 |\n');
  write(repo, 'docs/design/demo.md', '# demo（演示）\n\n状态：已评审\n负责人：本人\n范围：门禁验收演示\n关联配置：shared/data/combat.json\n版本：0.1.0\n\n## Appendix\n\n### Iteration\n\n| 编号 | 版本 | 摘要 |\n|---|---|---|\n| IT-000 | v0.1.0-dev.0 | 初始 |\n');
  write(repo, 'docs/design/combat-loop.md', '# combat-loop（演示）\n\n状态：已评审\n负责人：本人\n范围：1 地图（960×540）\n关联配置：shared/data/combat.json\n版本：0.1.0\n');
  write(repo, 'shared/data/combat.json', JSON.stringify({ version: 1, map: { width: 960, height: 540 } }, null, 2) + '\n');
  write(repo, 'client/Core/Rule.cs', 'namespace Demo;\npublic static class Rule\n{\n    public const int Value = 1;\n}\n');
  write(repo, 'scheduler/spec/qa-triggers.json', JSON.stringify({
    schema: 'qa-triggers/v1',
    triggers: [
      { id: 'core-logic', patterns: ['client/Core/**'] },
      { id: 'rules-version', patterns: ['version.json'] },
      { id: 'protocol-definition', patterns: ['shared/data/*.json'] },
      { id: 'global-constants', patterns: ['shared/data/combat.json'], constants_found_in_repo: [] },
    ],
  }, null, 2) + '\n');
  assert.ok(git(repo, ['add', '.']).ok);
  assert.ok(git(repo, ['commit', '-m', 'baseline IT-000']).ok);

  // ---- IT-001 工作区改动（未提交） ----
  const rv = opts.bumpRulesVersion ? 2 : 1;
  const declRv = opts.declareRulesVersion ?? rv;
  write(repo, 'version.json', JSON.stringify({
    schema_version: 1, project: 'ProjectEmberLoop', branch: 'devAI', iteration_id: 'IT-001',
    internal_version: 'v0.1.0-dev.1', next_iteration_id: 'IT-002', release_version: null,
    last_released_internal_version: null, rules_version: rv, protocol_version: '0.1.0', stage: 'idle',
    handoff: 'docs/handoff/IT-001-demo.md', updated_at: '2026-12-29T14:00:00+08:00', next_action: '开始 IT-002',
  }, null, 2) + '\n');
  write(repo, 'docs/handoff/IT-001-demo.md', handoff('IT-001', 'IT-002', 'v0.1.0-dev.1', declRv));
  write(repo, 'docs/handoff/README.md', '# 交接索引\n\n| 迭代号 | 文件 | 主题 | 日期 | 状态 |\n|---|---|---|---|---|\n| IT-000 | `docs/handoff/IT-000-base.md` | 初始 | 2026-12-28 | 历史 |\n| IT-001 | `docs/handoff/IT-001-demo.md` | demo | 2026-12-29 | 当前 |\n');
  write(repo, 'docs/design/demo.md', '# demo（演示）\n\n状态：已评审\n负责人：本人\n范围：门禁验收演示\n关联配置：shared/data/combat.json\n版本：0.1.0\n\n## Appendix\n\n### Iteration\n\n| 编号 | 版本 | 摘要 |\n|---|---|---|\n| IT-000 | v0.1.0-dev.0 | 初始 |\n| IT-001 | v0.1.0-dev.1 | 演示收口 |\n');
  write(repo, 'docs/evidence/scheduler/run-T-IT-001.json', JSON.stringify({ run_id: 'T-IT-001', task_id: 'T-IT-001', verdict: 'pass' }, null, 2) + '\n');
  write(repo, 'docs/evidence/scheduler/review-T-IT-001.json', JSON.stringify({ task_id: 'T-IT-001', verdict: 'PASS', findings: [] }, null, 2) + '\n');
  write(repo, 'docs/evidence/scheduler/qa-full-T-IT-001.json', JSON.stringify({
    task_id: 'T-IT-001', triggered: true, command: 'dotnet test client/Core.Tests/Core.Tests.csproj --nologo -v q',
    exit_code: 0, failed: 0, passed: 3, total: 3, regression: 'pass', output_ref: 'docs/evidence/scheduler/regression-T-IT-001.txt',
  }, null, 2) + '\n');
  write(repo, 'docs/evidence/scheduler/regression-T-IT-001.txt', 'command: dotnet test client/Core.Tests/Core.Tests.csproj --nologo -v q\nexit_code: 0\nfailed: 0\npassed: 3\ntotal: 3\nregression= pass\n--- key output ---\nPassed!  - Failed: 0, Passed: 3, Skipped: 0, Total: 3\n');
  write(repo, 'docs/evidence/scheduler/verdicts-T-IT-001.json', JSON.stringify([{
    ac_id: 'AC-1', result: 'pass', command: 'node test.mjs', exit_code: 0, observed: { ok: 1 }, output_ref: 'docs/evidence/scheduler/AC-1-T-IT-001.txt',
  }], null, 2) + '\n');
  write(repo, 'docs/evidence/scheduler/AC-1-T-IT-001.txt', 'AC: AC-1\nresult: pass\ncommand: node test.mjs\nexit_code: 0\nobserved: {"ok": 1}\n');
  write(repo, 'scheduler/spec/tasks/T-IT-001.json', JSON.stringify({ id: 'T-IT-001', type: 'feature', goal: 'demo' }, null, 2) + '\n');
  write(repo, 'docs/evidence/scheduler/extra-unlisted.txt', 'allowed by contract but not in explicit commit list\n');
  write(repo, '.cache/iterations/IT-001-contract.md', contractText({ includeRule: !!opts.includeRule }));
  write(repo, '.cache/yuque/system-demo.md', YUQUE_DEMO);
  write(repo, '.cache/loop/next-prompt.md', 'S0 下一阶段提示词（demo）\n');
  write(repo, '.cache/loop/next.json', JSON.stringify({
    schema: 1, updated_at: '2026-12-29T14:00:00+08:00', iteration_id: 'IT-002', stage_done: 'S8', status: 'continue',
    next_stage: 'S0', prompt_file: '.cache/loop/next-prompt.md', reason: 'demo closeout', user_question: null,
  }, null, 2) + '\n');
  if (opts.ruleChange) write(repo, 'client/Core/Rule.cs', 'namespace Demo;\npublic static class Rule\n{\n    public const int Value = 1;\n    public const int Changed = 2;\n}\n');
  return { dir, repo };
}

function runGate(repo) {
  const r = spawnSync(process.execPath, [SCRIPT, '--root', repo, '--json'], { encoding: 'utf8' });
  let json = null;
  try { json = JSON.parse(r.stdout); } catch { /* ignore */ }
  return { status: r.status, json, stdout: r.stdout, stderr: r.stderr };
}
const gateOf = (json, id) => (json?.gates || []).find((g) => g.id === id);

test('V2: 规则相关文件改动但 rules_version 未递增 → G4 FAIL、gate= fail、退出码 1', () => {
  const f = buildFixture({ ruleChange: true });
  try {
    const r = runGate(f.repo);
    assert.equal(r.status, 1);
    assert.equal(r.json.gate, 'fail');
    assert.equal(gateOf(r.json, 'G4').status, 'FAIL');
    assert.match(gateOf(r.json, 'G4').reason, /rules_version 未递增/);
    assert.match(gateOf(r.json, 'G4').evidence, /rule_changed=1/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('边界: 规则改动 + rules_version 递增 + 交接声明一致 → G4 PASS 且 gate= pass', () => {
  const f = buildFixture({ ruleChange: true, bumpRulesVersion: true, includeRule: true });
  try {
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G4').status, 'PASS');
    assert.equal(r.json.gate, 'pass', JSON.stringify(r.json.gates.filter((g) => g.status === 'FAIL')));
    assert.equal(r.status, 0);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('边界: 交接声明 rules_version 与 version.json 不一致 → G4 FAIL', () => {
  const f = buildFixture({ declareRulesVersion: 2 });
  try {
    const r = runGate(f.repo);
    assert.equal(r.status, 1);
    assert.equal(gateOf(r.json, 'G4').status, 'FAIL');
    assert.match(gateOf(r.json, 'G4').reason, /不一致/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('夹具基准: 门禁全过状态 → gate= pass、退出码 0', () => {
  const f = buildFixture();
  try {
    const r = runGate(f.repo);
    const failed = (r.json.gates || []).filter((g) => g.status === 'FAIL');
    assert.deepEqual(failed, []);
    assert.equal(r.json.gate, 'pass');
    assert.equal(r.status, 0);
    assert.match(gateOf(r.json, 'G8').evidence, /yuque_design_docs=1\/1/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G12: ### Iteration 仅在 .cache/yuque 设计文档缓存中 → G12 PASS、gate= pass', () => {
  const f = buildFixture();
  try {
    // 仓库 docs/design/demo.md 回退为基线（不含 IT-001），仅语雀缓存含 IT-001 条目
    write(f.repo, 'docs/design/demo.md', '# demo（演示）\n\n状态：已评审\n负责人：本人\n范围：门禁验收演示\n关联配置：shared/data/combat.json\n版本：0.1.0\n\n## Appendix\n\n### Iteration\n\n| 编号 | 版本 | 摘要 |\n|---|---|---|\n| IT-000 | v0.1.0-dev.0 | 初始 |\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G12').status, 'PASS');
    assert.match(gateOf(r.json, 'G12').evidence, /iteration_entry=yes\(\.cache\/yuque\/system-demo\.md\)/);
    assert.equal(r.json.gate, 'pass', JSON.stringify(r.json.gates.filter((g) => g.status === 'FAIL')));
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G8: .cache/yuque 设计文档缓存头字段顺序不符 workflow-doc-format → G8 FAIL', () => {
  const f = buildFixture();
  try {
    write(f.repo, '.cache/yuque/system-demo.md', YUQUE_DEMO.replace('- 文档版本：0.1\n- 状态：评审中', '- 状态：评审中\n- 文档版本：0.1'));
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G8').status, 'FAIL');
    assert.match(gateOf(r.json, 'G8').reason, /语雀设计文档缓存头字段不符/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G9: 遍历所有 run-*.json（不只 tasks 目录）→ 额外完成任务缺 review 判 FAIL', () => {
  const f = buildFixture();
  try {
    write(f.repo, 'docs/evidence/scheduler/run-T-EXTRA.json', JSON.stringify({ run_id: 'T-EXTRA', task_id: 'T-EXTRA', verdict: 'pass' }, null, 2) + '\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G9').status, 'FAIL');
    assert.match(gateOf(r.json, 'G9').evidence, /completed_tasks=2/);
    assert.match(gateOf(r.json, 'G9').evidence, /missing=\[T-EXTRA\]/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G1: .delegations/ 等临时目录未跟踪文件不纳入改动集合 → G1 PASS', () => {
  const f = buildFixture();
  try {
    write(f.repo, '.delegations/tmp/verify.mjs', 'export function tmpHelper() { return 1; }\n');
    write(f.repo, '.delegations/note.md', '临时文件\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G1').status, 'PASS');
    assert.match(gateOf(r.json, 'G1').evidence, /out_of_scope=0/);
    assert.equal(gateOf(r.json, 'G2').status, 'PASS');
    assert.equal(r.json.gate, 'pass', JSON.stringify(r.json.gates.filter((g) => g.status === 'FAIL')));
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G9: 已登记豁免的历史 legacy 任务缺 review → 豁免生效 G9 PASS', () => {
  const f = buildFixture();
  try {
    write(f.repo, 'docs/evidence/scheduler/run-T-GAME-LEGACY-1.json', JSON.stringify({ run_id: 'T-GAME-LEGACY-1', task_id: 'T-GAME-LEGACY-1', verdict: 'pass' }, null, 2) + '\n');
    write(f.repo, 'scheduler/spec/gate-waivers.json', JSON.stringify({
      schema: 'gate-waivers/v1',
      waivers: [{ gate: 'G9', task_id: 'T-GAME-LEGACY-1', reason: '历史遗留任务已完成，未落 review 记录', registered_at: '2026-12-29', registered_by: 'gate-fix-test' }],
    }, null, 2) + '\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G9').status, 'PASS');
    assert.match(gateOf(r.json, 'G9').evidence, /waived=1/);
    assert.match(gateOf(r.json, 'G9').evidence, /waived_ids=\[T-GAME-LEGACY-1\]/);
    assert.match(gateOf(r.json, 'G9').evidence, /waiver_file=found/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G9: 豁免已登记历史任务时，未登记豁免的新任务缺 review 仍 FAIL', () => {
  const f = buildFixture();
  try {
    write(f.repo, 'docs/evidence/scheduler/run-T-GAME-OLD-1.json', JSON.stringify({ run_id: 'T-GAME-OLD-1', task_id: 'T-GAME-OLD-1', verdict: 'pass' }, null, 2) + '\n');
    write(f.repo, 'docs/evidence/scheduler/run-T-STAGE3A-NEW.json', JSON.stringify({ run_id: 'T-STAGE3A-NEW', task_id: 'T-STAGE3A-NEW', verdict: 'pass' }, null, 2) + '\n');
    write(f.repo, 'scheduler/spec/gate-waivers.json', JSON.stringify({
      schema: 'gate-waivers/v1',
      waivers: [{ gate: 'G9', task_id: 'T-GAME-OLD-1', reason: '历史遗留任务已完成，未落 review 记录', registered_at: '2026-12-29', registered_by: 'gate-fix-test' }],
    }, null, 2) + '\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G9').status, 'FAIL');
    assert.match(gateOf(r.json, 'G9').evidence, /waived=1/);
    assert.match(gateOf(r.json, 'G9').evidence, /missing=\[T-STAGE3A-NEW\]/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('G9: 新任务 T-STAGE3A-* 即使写入豁免文件也不生效（非 legacy 任务不可豁免）→ 仍 FAIL', () => {
  const f = buildFixture();
  try {
    write(f.repo, 'docs/evidence/scheduler/run-T-STAGE3A-NEW.json', JSON.stringify({ run_id: 'T-STAGE3A-NEW', task_id: 'T-STAGE3A-NEW', verdict: 'pass' }, null, 2) + '\n');
    write(f.repo, 'scheduler/spec/gate-waivers.json', JSON.stringify({
      schema: 'gate-waivers/v1',
      waivers: [{ gate: 'G9', task_id: 'T-STAGE3A-NEW', reason: '尝试豁免新任务', registered_at: '2026-12-29', registered_by: 'gate-fix-test' }],
    }, null, 2) + '\n');
    const r = runGate(f.repo);
    assert.equal(gateOf(r.json, 'G9').status, 'FAIL');
    assert.match(gateOf(r.json, 'G9').evidence, /waived=0/);
    assert.match(gateOf(r.json, 'G9').evidence, /missing=\[T-STAGE3A-NEW\]/);
    assert.match(gateOf(r.json, 'G9').evidence, /waiver_invalid=1/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});
