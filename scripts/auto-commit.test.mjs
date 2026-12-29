// auto-commit.test.mjs — S7 自动提交/推送验收测试（临时 git 仓 + 裸远端 origin；运行: node --test scripts/auto-commit.test.mjs）
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SCRIPT = path.join(HERE, 'auto-commit.mjs');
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
function contractText() {
  const files = [
    '`version.json`', '`docs/handoff/IT-001-demo.md`（new）', '`docs/handoff/README.md`', '`docs/design/demo.md`',
    '`docs/evidence/scheduler/run-T-IT-001.json`（new）', '`docs/evidence/scheduler/review-T-IT-001.json`（new）',
    '`docs/evidence/scheduler/qa-full-T-IT-001.json`（new）', '`docs/evidence/scheduler/regression-T-IT-001.txt`（new）',
    '`docs/evidence/scheduler/verdicts-T-IT-001.json`（new）', '`docs/evidence/scheduler/AC-1-T-IT-001.txt`（new）',
    '`scheduler/spec/tasks/T-IT-001.json`（new）', '`docs/evidence/scheduler/extra-unlisted.txt`（new）',
  ];
  return `# IT-001 改动契约

## 允许改动清单
${files.map((f) => `- ${f}`).join('\n')}

## 禁止改
- \`client/Core/**\`
- \`shared/data/**\`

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
const EXPLICIT = [
  'version.json', 'docs/handoff/IT-001-demo.md', 'docs/handoff/README.md', 'docs/design/demo.md',
  'docs/evidence/scheduler/run-T-IT-001.json', 'docs/evidence/scheduler/review-T-IT-001.json',
  'docs/evidence/scheduler/qa-full-T-IT-001.json', 'docs/evidence/scheduler/regression-T-IT-001.txt',
  'docs/evidence/scheduler/verdicts-T-IT-001.json', 'docs/evidence/scheduler/AC-1-T-IT-001.txt',
  'scheduler/spec/tasks/T-IT-001.json',
];

function buildFixture(opts = {}) {
  fs.mkdirSync(TMP_BASE, { recursive: true });
  const dir = fs.mkdtempSync(path.join(TMP_BASE, 'stage3c-auto-'));
  const repo = path.join(dir, 'repo');
  const remote = path.join(dir, 'origin.git');
  fs.mkdirSync(repo, { recursive: true });
  assert.ok(git(dir, ['init', '--bare', remote]).ok);
  git(repo, ['init', '-b', 'main']);
  git(repo, ['config', 'user.name', 'stage3c-test']);
  git(repo, ['config', 'user.email', 'stage3c-test@example.invalid']);
  write(repo, '.gitignore', '.cache/\n.delegations/\n');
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
  assert.ok(git(repo, ['remote', 'add', 'origin', remote.replace(/\\/g, '/')]).ok);
  assert.ok(git(repo, ['push', '-u', 'origin', 'main']).ok);

  write(repo, 'version.json', JSON.stringify({
    schema_version: 1, project: 'ProjectEmberLoop', branch: 'devAI', iteration_id: 'IT-001',
    internal_version: 'v0.1.0-dev.1', next_iteration_id: 'IT-002', release_version: null,
    last_released_internal_version: null, rules_version: 1, protocol_version: '0.1.0', stage: 'idle',
    handoff: 'docs/handoff/IT-001-demo.md', updated_at: '2026-12-29T14:00:00+08:00', next_action: '开始 IT-002',
  }, null, 2) + '\n');
  write(repo, 'docs/handoff/IT-001-demo.md', handoff('IT-001', 'IT-002', 'v0.1.0-dev.1', 1));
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
  write(repo, '.cache/iterations/IT-001-contract.md', contractText());
  write(repo, '.cache/yuque/system-demo.md', YUQUE_DEMO);
  write(repo, '.cache/loop/next-prompt.md', 'S0 下一阶段提示词（demo）\n');
  write(repo, '.cache/loop/next.json', JSON.stringify({
    schema: 1, updated_at: '2026-12-29T14:00:00+08:00', iteration_id: 'IT-002', stage_done: 'S8', status: 'continue',
    next_stage: 'S0', prompt_file: '.cache/loop/next-prompt.md', reason: 'demo closeout', user_question: null,
  }, null, 2) + '\n');
  if (opts.ruleChange) write(repo, 'client/Core/Rule.cs', 'namespace Demo;\npublic static class Rule\n{\n    public const int Value = 1;\n    public const int Changed = 2;\n}\n');
  return { dir, repo, remote };
}

function runAuto(repo, extra = []) {
  const args = [SCRIPT, '--root', repo, '--contract', '.cache/iterations/IT-001-contract.md', '--message', '门禁通过自动提交', '--files', EXPLICIT.join(','), ...extra];
  const r = spawnSync(process.execPath, args, { encoding: 'utf8' });
  return { status: r.status, stdout: r.stdout, stderr: r.stderr };
}
function lsRemote(repo, branch) {
  const r = git(repo, ['ls-remote', '--heads', 'origin', branch]);
  const line = r.out.split(/\r?\n/).find((l) => l.trim());
  return line ? line.split(/\s+/)[0] : null;
}
function showFiles(repo, ref) {
  return git(repo, ['show', '--name-only', '--pretty=format:', ref]).out.split(/\r?\n/).map((s) => s.trim()).filter(Boolean).sort();
}

test('V3: 门禁全过 → 只提交显式文件、推送 origin/devAI、main 与远端 main 未变', () => {
  const f = buildFixture();
  try {
    const mainLocalBefore = git(f.repo, ['rev-parse', 'refs/heads/main']).out;
    const mainRemoteBefore = lsRemote(f.repo, 'main');
    const r = runAuto(f.repo);
    assert.equal(r.status, 0, r.stderr + r.stdout);
    assert.match(r.stdout, /gate= pass/);
    assert.match(r.stdout, /branch= devAI/);
    assert.match(r.stdout, /message= IT-001: 门禁通过自动提交 \(v0\.1\.0-dev\.1\)/);
    const head = git(f.repo, ['rev-parse', 'HEAD']).out;
    assert.equal(git(f.repo, ['rev-parse', '--abbrev-ref', 'HEAD']).out, 'devAI');
    assert.equal(git(f.repo, ['log', '-1', '--pretty=%s']).out, 'IT-001: 门禁通过自动提交 (v0.1.0-dev.1)');
    assert.deepEqual(showFiles(f.repo, 'HEAD'), [...EXPLICIT].sort());
    // 未列入文件：不在提交内、仍在工作区
    assert.equal(git(f.repo, ['cat-file', '-e', 'HEAD:docs/evidence/scheduler/extra-unlisted.txt']).ok, false);
    assert.match(git(f.repo, ['status', '--porcelain', '--', 'docs/evidence/scheduler/extra-unlisted.txt']).out, /\?\?/);
    // 推送 devAI 成功
    assert.equal(lsRemote(f.repo, 'devAI'), head);
    // main / 远端 main 未变，新提交不在 main 上
    assert.equal(git(f.repo, ['rev-parse', 'refs/heads/main']).out, mainLocalBefore);
    assert.equal(lsRemote(f.repo, 'main'), mainRemoteBefore);
    assert.equal(git(f.repo, ['merge-base', '--is-ancestor', 'HEAD', 'main']).ok, false);
    assert.match(git(f.repo, ['log', '--all', '--oneline']).out, /门禁通过自动提交/);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('V4: 门禁未过（rules_version 不一致）→ 拒绝提交、退出码非 0、无新提交/新分支', () => {
  const f = buildFixture({ ruleChange: true });
  try {
    const headBefore = git(f.repo, ['rev-parse', 'HEAD']).out;
    const mainRemoteBefore = lsRemote(f.repo, 'main');
    const r = runAuto(f.repo);
    assert.notEqual(r.status, 0);
    assert.equal(r.status, 3);
    assert.match(r.stderr, /REFUSED/);
    assert.match(r.stderr, /门禁未过/);
    assert.equal(git(f.repo, ['rev-parse', 'HEAD']).out, headBefore);
    assert.equal(git(f.repo, ['rev-parse', '--abbrev-ref', 'HEAD']).out, 'main');
    assert.equal(git(f.repo, ['branch', '--format=%(refname:short)']).out.split(/\r?\n/).includes('devAI'), false);
    assert.equal(lsRemote(f.repo, 'devAI'), null);
    assert.equal(lsRemote(f.repo, 'main'), mainRemoteBefore);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('拒绝: 存在清单外暂存文件 → 退出码 5、无新提交', () => {
  const f = buildFixture();
  try {
    assert.ok(git(f.repo, ['add', '--', 'docs/evidence/scheduler/extra-unlisted.txt']).ok);
    const headBefore = git(f.repo, ['rev-parse', 'HEAD']).out;
    const r = runAuto(f.repo);
    assert.equal(r.status, 5);
    assert.match(r.stderr, /清单外暂存/);
    assert.equal(git(f.repo, ['rev-parse', 'HEAD']).out, headBefore);
    assert.equal(git(f.repo, ['rev-parse', '--abbrev-ref', 'HEAD']).out, 'main');
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('回滚: push 失败 → 撤销本地提交并切回原分支', () => {
  const f = buildFixture();
  try {
    const badRemote = path.join(f.dir, 'missing-origin.git').replace(/\\/g, '/');
    assert.ok(git(f.repo, ['remote', 'set-url', 'origin', badRemote]).ok);
    const preHead = git(f.repo, ['rev-parse', 'refs/heads/main']).out;
    const r = runAuto(f.repo);
    assert.equal(r.status, 9);
    assert.match(r.stderr, /push origin devAI 失败/);
    assert.equal(git(f.repo, ['rev-parse', '--abbrev-ref', 'HEAD']).out, 'main');
    assert.equal(git(f.repo, ['rev-parse', 'HEAD']).out, preHead);
    assert.equal(git(f.repo, ['branch', '--format=%(refname:short)']).out.split(/\r?\n/).includes('devAI'), false);
    assert.match(git(f.repo, ['status', '--porcelain', '--', 'version.json']).out, /M version\.json/);
    assert.match(git(f.repo, ['status', '--porcelain', '--', 'docs/evidence/scheduler/extra-unlisted.txt']).out, /\?\?/);
    assert.equal(git(f.repo, ['log', '--all', '--oneline']).out.includes('门禁通过自动提交'), false);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});

test('拒绝: 清单含未改动文件 → 退出码 4、无新提交', () => {
  const f = buildFixture();
  try {
    const headBefore = git(f.repo, ['rev-parse', 'HEAD']).out;
    const args = [SCRIPT, '--root', f.repo, '--contract', '.cache/iterations/IT-001-contract.md', '--message', 'x', '--files', 'version.json,README.md'];
    const r = spawnSync(process.execPath, args, { encoding: 'utf8' });
    assert.equal(r.status, 4);
    assert.match(r.stderr, /未改动/);
    assert.equal(git(f.repo, ['rev-parse', 'HEAD']).out, headBefore);
  } finally { fs.rmSync(f.dir, { recursive: true, force: true }); }
});
