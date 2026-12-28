#!/usr/bin/env node
// AC-S9 / AC-S10 / AC-S11 / AC-S12 可重复验证执行器（《游戏自动化-完整方案》§12.13）
// 用法（仓库根）：node scheduler/spec/fixtures/verify-s9-s12.mjs [--no-reset]
//   - 默认先重置本组样本的运行态文件（result-*、run-S*、brief、AC-S10/11 的测试产物），
//     再依次执行四条 AC 的命令，输出落盘 docs/evidence/scheduler/AC-S9..AC-S12.txt。
//   - 结尾保留 AC 结束态（docs/design/enemy-hit.md、client/Art/Sprites/enemy_b_hit_01.png(+.import) 等
//     AC 条文要求生成/放入的测试产物）；重跑本脚本会再次重置。

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..', '..');
const evidenceDir = path.join(root, 'docs', 'evidence', 'scheduler');
const cli = 'node .opencode/plugins/scheduler/cli.mjs';
const noReset = process.argv.includes('--no-reset');

function runNode(args) {
  return spawnSync(process.execPath, args, { cwd: root, encoding: 'utf8', timeout: 600000 });
}
function runCli(args) {
  return runNode([path.join('.opencode', 'plugins', 'scheduler', 'cli.mjs'), ...args]);
}
function runPy(code) {
  return spawnSync(process.env.SCHEDULER_PYTHON || 'python', ['-c', code], { cwd: root, encoding: 'utf8', timeout: 120000 });
}
function show(label, res) {
  const out = `${label}\n${res.stdout || ''}`;
  const err = (res.stderr || '').trim();
  return err ? `${out}${err.startsWith('[') ? '' : '\n'}${err}` : out;
}
function writeEvidence(ac, text) {
  fs.mkdirSync(evidenceDir, { recursive: true });
  fs.writeFileSync(path.join(evidenceDir, `${ac}.txt`), `${text.trimEnd()}\n`, 'utf8');
}
function exists(rel) {
  return fs.existsSync(path.join(root, rel));
}
function rm(rel) {
  try { fs.rmSync(path.join(root, rel), { force: true, recursive: true }); } catch { /* ignore */ }
}

// ---------------- 重置本组 AC 运行态（不动夹具与判据清单） ----------------
if (!noReset) {
  const reset = [
    'docs/evidence/scheduler/result-T-A.json',
    'docs/evidence/scheduler/result-T-B.json',
    'docs/evidence/scheduler/result-T-PLAN.json',
    'docs/evidence/scheduler/result-T-PROG.json',
    'docs/evidence/scheduler/result-T-ART.json',
    'docs/evidence/scheduler/result-T-REPLACE.json',
    'docs/evidence/scheduler/result-T-REDISPATCH.json',
    'docs/evidence/scheduler/run-S9.json',
    'docs/evidence/scheduler/run-S10a.json',
    'docs/evidence/scheduler/run-S10b.json',
    'docs/evidence/scheduler/run-S11a.json',
    'docs/evidence/scheduler/run-S11b.json',
    'docs/evidence/scheduler/run-S12.json',
    'docs/evidence/scheduler/verdicts-S12-attempt1.json',
    'docs/evidence/scheduler/verdicts-S12-attempt2.json',
    'docs/evidence/scheduler/AC-REDISPATCH-SAMPLE.txt',
    'docs/evidence/scheduler/handoff-T-A-artifact.md',
    'docs/evidence/scheduler/T-B-handoff-ack.txt',
    'docs/evidence/scheduler/T-PROG-segment.txt',
    'docs/evidence/scheduler/asset-contract-enemy_b_hit_01.json',
    'docs/evidence/scheduler/redispatch-attempt1.txt',
    'docs/evidence/scheduler/redispatch-fixed.txt',
    'docs/evidence/scheduler/AC-S9.txt',
    'docs/evidence/scheduler/AC-S10.txt',
    'docs/evidence/scheduler/AC-S11.txt',
    'docs/evidence/scheduler/AC-S12.txt',
    '.delegations/T-A.md',
    '.delegations/T-B.md',
    '.delegations/T-PLAN.md',
    '.delegations/T-PROG.md',
    '.delegations/T-ART.md',
    '.delegations/T-REPLACE.md',
    '.delegations/T-REDISPATCH-attempt2.md',
    'docs/design/enemy-hit.md',
    'client/Art/Sprites/enemy_b_hit_01.png',
    'client/Art/Sprites/enemy_b_hit_01.png.import',
  ];
  for (const rel of reset) rm(rel);
}

const startedAt = new Date().toISOString();
const summary = [];

// ---------------- AC-S9 ----------------
{
  const lines = [`# AC-S9 验证记录（${startedAt}）`, ''];
  lines.push('## 命令');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\tasks-handoff.json --out docs\\evidence\\scheduler\\run-S9.json`);
  const r = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\tasks-handoff.json', '--out', 'docs\\evidence\\scheduler\\run-S9.json']);
  lines.push('## 输出');
  lines.push((r.stdout || '') + (r.stderr || ''));
  lines.push('## 产物存在性');
  lines.push(`result-T-A_exists= ${exists('docs/evidence/scheduler/result-T-A.json')}`);
  lines.push(`result-T-B_exists= ${exists('docs/evidence/scheduler/result-T-B.json')}`);
  lines.push('## 简报与 verdict_refs 检查');
  const py = runPy(
    "import json; r=json.load(open('docs/evidence/scheduler/run-S9.json',encoding='utf-8')); "
    + "t=[x for x in r['tasks'] if x['task_id']=='T-B'][0]; b=t['brief']; "
    + "print('brief_len=',len(b)); print('brief_le_300=', len(b)<=300); "
    + "print('brief_has_result_T_A=', 'result-T-A.json' in b); print('brief_has_body_marker=', 'BODY_MARKER' in b); "
    + "rb=json.load(open('docs/evidence/scheduler/result-T-B.json',encoding='utf-8')); "
    + "print('tb_verdict_refs_has_upstream=', any('result-T-A.json' in x for x in rb['verdict_refs']))"
  );
  lines.push((py.stdout || '') + (py.stderr || ''));
  writeEvidence('AC-S9', lines.join('\n'));
  summary.push(`AC-S9: ${(r.stdout || '').split(/\r?\n/).filter(Boolean).slice(0, 20).join(' | ')}`);
}

// ---------------- AC-S10 ----------------
{
  const lines = [`# AC-S10 验证记录（${startedAt}）`, ''];
  lines.push('## 前置：Test-Path shared\\data\\combat.json');
  const combatExists = exists('shared/data/combat.json');
  lines.push(`Test-Path shared\\data\\combat.json = ${combatExists ? 'True' : 'False'}`);
  lines.push(`Test-Path docs\\design\\enemy-hit.md = ${exists('docs/design/enemy-hit.md') ? 'True' : 'False'}`);
  lines.push('（说明：M0 已产出 shared/data/combat.json，该前提在 M0 后为 True；本组样本初始缺失的是 docs/design/enemy-hit.md。）');
  lines.push('');
  lines.push('## 命令 A');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\tasks-segment.json --out docs\\evidence\\scheduler\\run-S10a.json`);
  const ra = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\tasks-segment.json', '--out', 'docs\\evidence\\scheduler\\run-S10a.json']);
  lines.push('## 输出 A');
  lines.push((ra.stdout || '') + (ra.stderr || ''));
  lines.push('## 按 §2.4 生成交接物（docs/design/enemy-hit.md + 校验 shared/data/combat.json）');
  const prep = runNode([path.join('scheduler', 'spec', 'fixtures', 'prep-segment-handoff.mjs')]);
  lines.push((prep.stdout || '') + (prep.stderr || ''));
  lines.push('## 命令 B');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\tasks-segment.json --out docs\\evidence\\scheduler\\run-S10b.json`);
  const rb = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\tasks-segment.json', '--out', 'docs\\evidence\\scheduler\\run-S10b.json']);
  lines.push('## 输出 B');
  lines.push((rb.stdout || '') + (rb.stderr || ''));
  lines.push('## run-S10a / run-S10b 检查');
  const py = runPy(
    "import json; a=json.load(open('docs/evidence/scheduler/run-S10a.json',encoding='utf-8')); "
    + "b=json.load(open('docs/evidence/scheduler/run-S10b.json',encoding='utf-8')); "
    + "ta=[x for x in a['tasks'] if x['task_id']=='T-PROG'][0]; tb=[x for x in b['tasks'] if x['task_id']=='T-PROG'][0]; "
    + "print('s10a_handoff_missing=', a['handoff_missing']); print('s10a_tprog_status=', ta['status']); "
    + "print('s10b_handoff_missing=', b['handoff_missing']); print('s10b_tprog_status=', tb['status']); "
    + "print('s10b_brief_has_design=', 'docs/design/enemy-hit.md' in tb['brief']); "
    + "print('s10b_brief_has_combat=', 'shared/data/combat.json' in tb['brief']); print('s10b_brief_chars=', tb['brief_chars'])"
  );
  lines.push((py.stdout || '') + (py.stderr || ''));
  writeEvidence('AC-S10', lines.join('\n'));
  summary.push(`AC-S10: ${(ra.stdout || '').split(/\r?\n/).filter(Boolean).slice(0, 12).join(' | ')}`);
}

// ---------------- AC-S11 ----------------
{
  const lines = [`# AC-S11 验证记录（${startedAt}）`, ''];
  lines.push('## 前置：Test-Path client\\Art\\Sprites\\enemy_b_hit_01.png');
  lines.push(`Test-Path client\\Art\\Sprites\\enemy_b_hit_01.png = ${exists('client/Art/Sprites/enemy_b_hit_01.png') ? 'True' : 'False'}`);
  lines.push('');
  lines.push('## 命令 A');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\tasks-asset-parallel.json --out docs\\evidence\\scheduler\\run-S11a.json`);
  const ra = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\tasks-asset-parallel.json', '--out', 'docs\\evidence\\scheduler\\run-S11a.json']);
  lines.push('## 输出 A');
  lines.push((ra.stdout || '') + (ra.stderr || ''));
  lines.push('## 放入最终资产（client/Art/Sprites/enemy_b_hit_01.png 与 .import）');
  const prep = runNode([path.join('scheduler', 'spec', 'fixtures', 'prep-asset-final.mjs')]);
  lines.push((prep.stdout || '') + (prep.stderr || ''));
  lines.push(`Test-Path client\\Art\\Sprites\\enemy_b_hit_01.png = ${exists('client/Art/Sprites/enemy_b_hit_01.png') ? 'True' : 'False'}`);
  lines.push(`Test-Path client\\Art\\Sprites\\enemy_b_hit_01.png.import = ${exists('client/Art/Sprites/enemy_b_hit_01.png.import') ? 'True' : 'False'}`);
  lines.push('## 命令 B');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\tasks-asset-parallel.json --out docs\\evidence\\scheduler\\run-S11b.json`);
  const rb = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\tasks-asset-parallel.json', '--out', 'docs\\evidence\\scheduler\\run-S11b.json']);
  lines.push('## 输出 B');
  lines.push((rb.stdout || '') + (rb.stderr || ''));
  lines.push('## run-S11a / run-S11b 检查');
  const py = runPy(
    "import json; a=json.load(open('docs/evidence/scheduler/run-S11a.json',encoding='utf-8')); "
    + "b=json.load(open('docs/evidence/scheduler/run-S11b.json',encoding='utf-8')); "
    + "pa=[x for x in a['tasks'] if x['task_id']=='T-PROG'][0]; ra=[x for x in a['tasks'] if x['task_id']=='T-REPLACE'][0]; "
    + "pb=[x for x in b['tasks'] if x['task_id']=='T-PROG'][0]; rb=[x for x in b['tasks'] if x['task_id']=='T-REPLACE'][0]; "
    + "print('s11a_tprog_status=', pa['status']); print('s11a_tprog_not_blocked=', pa['status']!='blocked'); "
    + "print('s11a_dotnet_test=', pa['dotnet_test']); print('s11a_treplace_status=', ra['status']); "
    + "print('s11a_asset_missing=', a['asset_missing']); "
    + "print('s11b_treplace_status=', rb['status']); print('s11b_asset_replaced=', rb['asset_replaced']); "
    + "print('s11b_smoke=', rb['smoke']); print('s11b_asset_missing=', b['asset_missing'])"
  );
  lines.push((py.stdout || '') + (py.stderr || ''));
  writeEvidence('AC-S11', lines.join('\n'));
  summary.push(`AC-S11: ${(ra.stdout || '').split(/\r?\n/).filter(Boolean).slice(0, 12).join(' | ')}`);
}

// ---------------- AC-S12 ----------------
{
  const lines = [`# AC-S12 验证记录（${startedAt}）`, ''];
  lines.push('## 命令');
  lines.push(`${cli} dispatch --task scheduler\\spec\\fixtures\\task-redispatch.json --out docs\\evidence\\scheduler\\run-S12.json`);
  const r = runCli(['dispatch', '--task', 'scheduler\\spec\\fixtures\\task-redispatch.json', '--out', 'docs\\evidence\\scheduler\\run-S12.json']);
  lines.push('## 输出');
  lines.push((r.stdout || '') + (r.stderr || ''));
  lines.push('## run-S12.json 与重派简报检查');
  const py = runPy(
    "import json,io; r=json.load(open('docs/evidence/scheduler/run-S12.json',encoding='utf-8')); a=r['attempts']; "
    + "print('attempts=', len(a)); print('new_session=', a[0]['session_id'] != a[1]['session_id']); "
    + "bp=a[1]['brief_path']; print('brief_path=', bp); t=io.open(bp,encoding='utf-8').read(); "
    + "print('failed_ac_hits=', t.count('failed_ac=')); print('expected_hits=', t.count('expected=')); print('actual_hits=', t.count('actual=')); "
    + "print('attempt_2_verdict=', a[1]['verdict'])"
  );
  lines.push((py.stdout || '') + (py.stderr || ''));
  writeEvidence('AC-S12', lines.join('\n'));
  summary.push(`AC-S12: ${(r.stdout || '').split(/\r?\n/).filter(Boolean).slice(0, 12).join(' | ')}`);
}

console.log(`verify_s9_s12_done= 1`);
for (const s of summary) console.log(s.replace(/\s*\|\s*$/, ''));
