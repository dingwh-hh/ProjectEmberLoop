#!/usr/bin/env node
// 阶段 3a 四项验收可复跑执行器：
//   V1 失败重派真连 agent；V2 独立审查自动触发 + flow-check；V3a 回归参数化；V3b qa-full 自动触发；V4 实机验证加严 + 回归检查。
// 用法（仓库根）：node scheduler/spec/fixtures/verify-stage3a.mjs [--no-llm]
//   - 默认全跑（含真实 4096 会话，约 2–4 分钟）；--no-llm 只跑无 LLM 部分（V2 审查门槛回归 / V3a / V4 / 回归），
//     summary 仍列出全部验收项（V1/V2/V3b 标 skipped）。
//   - 证据落盘 docs/evidence/scheduler/AC-STAGE3A-V1..V4.txt、AC-STAGE3A-REGRESSION.txt、stage3a-summary.json。

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..', '..');
const evidenceDir = path.join(root, 'docs', 'evidence', 'scheduler');
const cli = path.join('.opencode', 'plugins', 'scheduler', 'cli.mjs');
const noLlm = process.argv.includes('--no-llm');

function runNode(args, timeout = 600000) {
  return spawnSync(process.execPath, args, { cwd: root, encoding: 'utf8', timeout });
}
function runCli(args, timeout = 600000) {
  return runNode([cli, ...args], timeout);
}
function writeEvidence(name, lines) {
  fs.mkdirSync(evidenceDir, { recursive: true });
  fs.writeFileSync(path.join(evidenceDir, `${name}.txt`), `${lines.join('\n').trimEnd()}\n`, 'utf8');
}
function readJsonRel(rel) {
  return JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8').replace(/^\uFEFF/, ''));
}
function rmRel(rel) {
  try { fs.rmSync(path.join(root, rel), { force: true, recursive: true }); } catch { /* ignore */ }
}
function existsRel(rel) {
  return fs.existsSync(path.join(root, rel));
}
function outBlock(label, r) {
  const lines = [`## ${label}`];
  if (r.stdout && r.stdout.trim()) lines.push(r.stdout.trim());
  if (r.stderr && r.stderr.trim()) lines.push(r.stderr.trim());
  lines.push(`exit_code: ${r.status}`);
  return lines;
}

const summary = {
  ran_at: new Date().toISOString(),
  no_llm: noLlm,
  items: {
    V1: { status: 'skipped', reason: noLlm ? '--no-llm' : '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V1.txt' },
    V2: { status: 'skipped', reason: noLlm ? '--no-llm' : '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V2.txt' },
    V3a: { status: 'skipped', reason: '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' },
    V3b: { status: 'skipped', reason: noLlm ? '--no-llm' : '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' },
    V4: { status: 'skipped', reason: '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V4.txt' },
    regression: { status: 'skipped', reason: '', checks: {}, evidence: 'docs/evidence/scheduler/AC-STAGE3A-REGRESSION.txt' },
  },
};

// ---------------- V1 失败重派真连 agent ----------------
if (!noLlm) {
  const reset = [
    'docs/evidence/scheduler/run-T-STAGE3A-REDISPATCH.json',
    'docs/evidence/scheduler/result-T-STAGE3A-REDISPATCH.json',
    'docs/evidence/scheduler/review-T-STAGE3A-REDISPATCH.json',
    'docs/evidence/scheduler/review-prompt-T-STAGE3A-REDISPATCH.txt',
    'docs/evidence/scheduler/redispatch-T-STAGE3A-REDISPATCH-attempt2.json',
    'docs/evidence/scheduler/verdicts-T-STAGE3A-REDISPATCH-attempt1.json',
    'docs/evidence/scheduler/verdicts-T-STAGE3A-REDISPATCH-attempt2.json',
    'docs/evidence/scheduler/AC-STAGE3A-REDISPATCH-SAMPLE-T-STAGE3A-REDISPATCH.txt',
    'docs/evidence/scheduler/stage3a-redispatch-attempt1.txt',
    'docs/evidence/scheduler/stage3a-redispatch-fixed.txt',
    'docs/evidence/scheduler/smoke-T-STAGE3A-REDISPATCH.txt',
    '.delegations/T-STAGE3A-REDISPATCH-attempt2.md',
  ];
  for (const rel of reset) rmRel(rel);
  const args = ['dispatch', '--task', 'scheduler/spec/fixtures/task-stage3a-redispatch.json', '--out', 'docs/evidence/scheduler/run-T-STAGE3A-REDISPATCH.json', '--timeout', '180'];
  const r = runCli(args, 360000);
  const lines = [`# AC-STAGE3A-V1 失败重派真连 agent（${summary.ran_at}）`, ''];
  lines.push(`command: node ${cli} ${args.join(' ')}`);
  lines.push(...outBlock('输出', r));
  const checks = {};
  try {
    const run = readJsonRel('docs/evidence/scheduler/run-T-STAGE3A-REDISPATCH.json');
    const att = Array.isArray(run.attempts) ? run.attempts : [];
    const red = readJsonRel('docs/evidence/scheduler/redispatch-T-STAGE3A-REDISPATCH-attempt2.json');
    const res = readJsonRel('docs/evidence/scheduler/result-T-STAGE3A-REDISPATCH.json');
    const logLines = fs.readFileSync(path.join(evidenceDir, 'dispatch-log.jsonl'), 'utf8').split(/\r?\n/).filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);
    const logHit = logLines.some((x) => x.event === 'redispatch' && x.task_id === 'T-STAGE3A-REDISPATCH' && x.attempt === 2 && x.session_id === red.session_id && x.prompt_received === true);
    checks.exit0 = r.status === 0;
    checks.attempts_len2 = att.length === 2;
    checks.attempt1_fail = att[0] && att[0].verdict === 'fail';
    checks.attempt2_pass = att[1] && att[1].verdict === 'pass';
    checks.attempt2_real_session = Boolean(att[1] && /^ses_/.test(String(att[1].session_id || '')) && !/^ses_local_/.test(String(att[1].session_id || '')));
    checks.attempt2_session_matches_redispatch = Boolean(att[1] && att[1].session_id === red.session_id);
    checks.redispatch_agent = red.agent === 'scheduler-worker';
    checks.prompt_received = red.prompt_received === true;
    checks.prompt_has_failed_ac = /failed_ac=/.test(red.prompt_text || '');
    checks.prompt_has_expected = /expected=/.test(red.prompt_text || '');
    checks.prompt_has_actual = /actual=/.test(red.prompt_text || '');
    checks.prompt_has_evidence_excerpt = /失败输出摘录/.test(red.prompt_text || '') && /ok= 0/.test(red.prompt_text || '');
    checks.dispatch_log_redispatch = logHit;
    checks.result_changed_files_accumulated = Array.isArray(res.changed_files) && res.changed_files.includes('docs/evidence/scheduler/stage3a-redispatch-attempt1.txt') && res.changed_files.includes('docs/evidence/scheduler/stage3a-redispatch-fixed.txt');
    checks.review_exists = existsRel('docs/evidence/scheduler/review-T-STAGE3A-REDISPATCH.json');
    lines.push('## 断言');
    for (const [k, v] of Object.entries(checks)) lines.push(`${k}= ${v}`);
    lines.push('## 证据路径');
    lines.push('- docs/evidence/scheduler/run-T-STAGE3A-REDISPATCH.json（attempts[1].session_id = 真实会话）');
    lines.push('- docs/evidence/scheduler/redispatch-T-STAGE3A-REDISPATCH-attempt2.json（prompt_text + prompt_received=true）');
    lines.push('- docs/evidence/scheduler/dispatch-log.jsonl（event=redispatch）');
  } catch (e) {
    checks.error = String(e && e.message ? e.message : e);
    lines.push(`error: ${checks.error}`);
  }
  const pass = Object.values(checks).every(Boolean);
  summary.items.V1 = { status: pass ? 'pass' : 'fail', checks, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V1.txt' };
  writeEvidence('AC-STAGE3A-V1', lines);
  console.log(`V1_redispatch= ${pass ? 'pass' : 'fail'}`);

  // ---------------- V2 独立审查自动触发 + flow-check（含任务专属实机证据） ----------------
  const lines2 = [`# AC-STAGE3A-V2 独立审查自动触发（${summary.ran_at}）`, ''];
  const checks2 = {};
  try {
    const rv = readJsonRel('docs/evidence/scheduler/review-T-STAGE3A-REDISPATCH.json');
    checks2.review_exists = existsRel('docs/evidence/scheduler/review-T-STAGE3A-REDISPATCH.json');
    checks2.verdict_pass = typeof rv.verdict === 'string' && rv.verdict.trim().toUpperCase() === 'PASS';
    checks2.no_important_finding = !(Array.isArray(rv.findings) ? rv.findings : []).some((f) => /(?:^|[^A-Za-z])Important(?:[^A-Za-z]|$)/.test(String(f)) && !/(无|没有|未发现|未见|不含|不存在|no)\s*Important/i.test(String(f)));
    checks2.reviewer_evaluator = rv.reviewer === 'evaluator';
    checks2.session_id_nonempty = typeof rv.session_id === 'string' && rv.session_id.startsWith('ses_');
    checks2.findings_array = Array.isArray(rv.findings);
    checks2.reviewed_at_nonempty = typeof rv.reviewed_at === 'string' && rv.reviewed_at.length > 0;
    checks2.task_specific_smoke_evidence = existsRel('docs/evidence/scheduler/smoke-T-STAGE3A-REDISPATCH.txt') && /\brun_end\b/.test(fs.readFileSync(path.join(evidenceDir, 'smoke-T-STAGE3A-REDISPATCH.txt'), 'utf8')) && /autoplay_result\s*[:=]\s*(Won|Lost|Timeout|Win|Lose)\b/i.test(fs.readFileSync(path.join(evidenceDir, 'smoke-T-STAGE3A-REDISPATCH.txt'), 'utf8'));
    const fcArgs = ['flow-check', '--tasks', 'scheduler/spec/fixtures/task-stage3a-redispatch.json'];
    const fc = runCli(fcArgs, 60000);
    lines2.push(`command: node ${cli} ${fcArgs.join(' ')}`);
    lines2.push(...outBlock('flow-check 输出', fc));
    checks2.flow_exit0 = fc.status === 0;
    checks2.flow_checked_1 = /flow_checked=\s*1\b/.test(fc.stdout || '');
    checks2.flow_ok_1 = /flow_ok=\s*1\b/.test(fc.stdout || '');
    lines2.push('## 断言');
    for (const [k, v] of Object.entries(checks2)) lines2.push(`${k}= ${v}`);
    lines2.push('## 证据路径');
    lines2.push('- docs/evidence/scheduler/review-T-STAGE3A-REDISPATCH.json');
    lines2.push('- docs/evidence/scheduler/smoke-T-STAGE3A-REDISPATCH.txt');
  } catch (e) {
    checks2.error = String(e && e.message ? e.message : e);
    lines2.push(`error: ${checks2.error}`);
  }
  const pass2 = Object.values(checks2).every(Boolean);
  summary.items.V2 = { status: pass2 ? 'pass' : 'fail', checks: checks2, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V2.txt' };
  writeEvidence('AC-STAGE3A-V2', lines2);
  console.log(`V2_review_flow_check= ${pass2 ? 'pass' : 'fail'}`);
}

// ---------------- V2 审查门槛回归用例（无需 LLM，--no-llm 也跑）：ERROR/PARTIAL/Important 均判失败 ----------------
{
  const lines = [`# AC-STAGE3A-V2 审查门槛回归用例（${summary.ran_at}）`, ''];
  const checks = {};
  const tmp = path.join(os.tmpdir(), `stage3a-review-gate-${process.pid}`);
  try {
    fs.rmSync(tmp, { recursive: true, force: true });
    fs.mkdirSync(tmp, { recursive: true });
    fs.writeFileSync(path.join(tmp, 'task-v2.json'), JSON.stringify({ id: 'T-V2-GATE', goal: 'review gate regression' }, null, 2), 'utf8');
    fs.writeFileSync(path.join(tmp, 'run-T-V2-GATE.json'), JSON.stringify({ task_id: 'T-V2-GATE', verdict: 'pass', attempts: [{ attempt: 1, verdict: 'pass' }] }, null, 2), 'utf8');
    fs.writeFileSync(path.join(tmp, 'smoke-T-V2-GATE.txt'), 'run_end duration_ms= 1000\nautoplay_result: Won\n', 'utf8');
    fs.writeFileSync(path.join(tmp, 'regression-T-V2-GATE.txt'), 'regression= pass\n', 'utf8');
    const args = ['flow-check', '--tasks', path.join(tmp, 'task-v2.json'), '--evidence-dir', tmp];
    const writeReview = (obj) => fs.writeFileSync(path.join(tmp, 'review-T-V2-GATE.json'), JSON.stringify(obj, null, 2), 'utf8');
    writeReview({ task_id: 'T-V2-GATE', verdict: 'ERROR', findings: ['审查超时'], reviewer: 'evaluator', session_id: 'ses_x', reviewed_at: '2026-12-29T00:00:00+08:00' });
    const rErr = runCli(args, 60000);
    lines.push('## 用例 1：review verdict=ERROR → 判失败');
    lines.push(...outBlock('flow-check 输出', rErr));
    checks.error_verdict_fails = rErr.status === 1 && /flow_ok=\s*0\b/.test(rErr.stdout || '') && /missing=\s*独立审查/.test(rErr.stdout || '');
    writeReview({ task_id: 'T-V2-GATE', verdict: 'PARTIAL', findings: [], reviewer: 'evaluator', session_id: 'ses_x', reviewed_at: '2026-12-29T00:00:00+08:00' });
    const rPart = runCli(args, 60000);
    lines.push('## 用例 2：review verdict=PARTIAL → 判失败');
    lines.push(...outBlock('flow-check 输出', rPart));
    checks.partial_verdict_fails = rPart.status === 1 && /flow_ok=\s*0\b/.test(rPart.stdout || '') && /missing=\s*独立审查/.test(rPart.stdout || '');
    writeReview({ task_id: 'T-V2-GATE', verdict: 'PASS', findings: ['src/x.cs:1｜现象｜判据｜Important'], reviewer: 'evaluator', session_id: 'ses_x', reviewed_at: '2026-12-29T00:00:00+08:00' });
    const rImp = runCli(args, 60000);
    lines.push('## 用例 3：review verdict=PASS 但含 Important finding → 判失败');
    lines.push(...outBlock('flow-check 输出', rImp));
    checks.important_finding_fails = rImp.status === 1 && /flow_ok=\s*0\b/.test(rImp.stdout || '') && /missing=\s*独立审查/.test(rImp.stdout || '');
    writeReview({ task_id: 'T-V2-GATE', verdict: 'PASS', findings: ['src/x.cs:1｜现象｜判据｜Nit'], reviewer: 'evaluator', session_id: 'ses_x', reviewed_at: '2026-12-29T00:00:00+08:00' });
    const rOk = runCli(args, 60000);
    lines.push('## 用例 4：review verdict=PASS 且仅 Nit → 判通过');
    lines.push(...outBlock('flow-check 输出', rOk));
    checks.pass_with_nit_ok = rOk.status === 0 && /flow_ok=\s*1\b/.test(rOk.stdout || '');
    lines.push('## 断言');
    for (const [k, v] of Object.entries(checks)) lines.push(`${k}= ${v}`);
  } catch (e) {
    checks.error = String(e && e.message ? e.message : e);
    lines.push(`error: ${checks.error}`);
  } finally {
    try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* ignore */ }
  }
  const pass = Object.values(checks).every(Boolean);
  summary.review_gate_regression = { pass, checks, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V2-GATE.txt' };
  writeEvidence('AC-STAGE3A-V2-GATE', lines);
  console.log(`V2_review_gate_regression= ${pass ? 'pass' : 'fail'}`);
}

// ---------------- V3 回归参数化 + qa-full 自动触发 ----------------
{
  const lines = [`# AC-STAGE3A-V3 回归参数化 + qa-full 自动触发（${summary.ran_at}）`, ''];
  const checksA = {};
  const checksB = {};
  try {
    // V3a：dotnet_test 参数化（step.filter 覆盖；默认读 qa-triggers.json regression.default_filter）
    const fa = ['dispatch', '--task', 'scheduler/spec/fixtures/tasks-stage3a-filter.json', '--out', 'docs/evidence/scheduler/run-stage3a-filter.json'];
    const rf = runCli(fa, 120000);
    lines.push(`command(V3a): node ${cli} ${fa.join(' ')}`);
    lines.push(...outBlock('V3a 输出', rf));
    const frun = readJsonRel('docs/evidence/scheduler/run-stage3a-filter.json');
    const stepResults = (frun.steps || []).filter((s) => s.tool === 'dotnet_test').map((s) => `${s.id}: ${s.result}`);
    const passed = (frun.steps || []).filter((s) => s.tool === 'dotnet_test').map((s) => {
      const m = String(s.result || '').match(/passed=(\d+)/);
      return m ? parseInt(m[1], 10) : -1;
    });
    const filters = (frun.steps || []).filter((s) => s.tool === 'dotnet_test').map((s) => {
      const m = String(s.result || '').match(/filter=(\S+)/);
      return m ? m[1] : '(none)';
    });
    checksA.filter_exit0 = rf.status === 0;
    checksA.filter_combat_21 = passed[0] === 21 && /FullyQualifiedName~Combat/.test(filters[0] || '');
    checksA.filter_roguelike_27 = passed[1] === 27 && /FullyQualifiedName~Roguelike/.test(filters[1] || '');
    checksA.filter_full_47 = passed[2] === 47 && filters[2] === '(none)';
    checksA.filter_counts_differ = new Set(passed).size === 3;
    checksA.filter_not_hardcoded_combat = passed[2] !== passed[0] && passed[2] === 47;
    checksA.qa_triggers_config_exists = existsRel('scheduler/spec/qa-triggers.json');
    lines.push('## V3a 断言');
    for (const s of stepResults) lines.push(`step: ${s}`);
    for (const k of Object.keys(checksA)) lines.push(`${k}= ${checksA[k]}`);
    const passA = Object.values(checksA).every(Boolean);
    summary.items.V3a = { status: passA ? 'pass' : 'fail', checks: checksA, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' };
    console.log(`V3a_regression_param= ${passA ? 'pass' : 'fail'}`);

    if (!noLlm) {
      const reset = [
        'docs/evidence/scheduler/run-T-STAGE3A-QA-FULL.json',
        'docs/evidence/scheduler/result-T-STAGE3A-QA-FULL.json',
        'docs/evidence/scheduler/review-T-STAGE3A-QA-FULL.json',
        'docs/evidence/scheduler/review-prompt-T-STAGE3A-QA-FULL.txt',
        'docs/evidence/scheduler/qa-full-T-STAGE3A-QA-FULL.json',
        'docs/evidence/scheduler/regression-T-STAGE3A-QA-FULL.txt',
        'docs/evidence/scheduler/verdicts-T-STAGE3A-QA-FULL-attempt1.json',
        'docs/evidence/scheduler/AC-STAGE3A-QA-FULL-T-STAGE3A-QA-FULL.txt',
        'docs/evidence/scheduler/stage3a-qa-full-marker.txt',
        'docs/evidence/scheduler/smoke-T-STAGE3A-QA-FULL.txt',
      ];
      for (const rel of reset) rmRel(rel);
      const qa = ['dispatch', '--task', 'scheduler/spec/fixtures/task-stage3a-qa-full.json', '--out', 'docs/evidence/scheduler/run-T-STAGE3A-QA-FULL.json', '--timeout', '180'];
      const rq = runCli(qa, 360000);
      lines.push(`command(V3b): node ${cli} ${qa.join(' ')}`);
      lines.push(...outBlock('V3b 输出', rq));
      const report = readJsonRel('docs/evidence/scheduler/qa-full-T-STAGE3A-QA-FULL.json');
      const regTxt = fs.readFileSync(path.join(evidenceDir, 'regression-T-STAGE3A-QA-FULL.txt'), 'utf8');
      const logTxt = fs.readFileSync(path.join(evidenceDir, 'qa-full-log.jsonl'), 'utf8');
      const rv = readJsonRel('docs/evidence/scheduler/review-T-STAGE3A-QA-FULL.json');
      const matched = Array.isArray(report.matched) ? report.matched : [];
      checksB.qa_exit0 = rq.status === 0;
      checksB.qa_triggered = report.triggered === true;
      checksB.qa_matched_global_constants = matched.some((m) => m.trigger_id === 'global-constants' && m.file === 'shared/data/combat.json');
      checksB.qa_matched_protocol = matched.some((m) => m.trigger_id === 'protocol-definition' && m.file === 'shared/data/combat.json');
      checksB.qa_command_unfiltered = /dotnet test client\/Core\.Tests\/Core\.Tests\.csproj/.test(report.command || '') && !/--filter/.test(report.command || '');
      checksB.qa_regression_pass = report.regression === 'pass' && /regression=\s*pass\b/.test(regTxt);
      checksB.qa_passed_47 = report.passed === 47 && report.failed === 0;
      checksB.qa_question_asked_false = report.question_asked === false;
      checksB.qa_log_has_entry = /T-STAGE3A-QA-FULL/.test(logTxt) && /"question_asked":false/.test(logTxt);
      checksB.qa_review_pass = existsRel('docs/evidence/scheduler/review-T-STAGE3A-QA-FULL.json') && String(rv.verdict || '').trim().toUpperCase() === 'PASS';
      lines.push('## V3b 断言');
      for (const [k, v] of Object.entries(checksB)) lines.push(`${k}= ${v}`);
      lines.push('## 证据路径');
      lines.push('- scheduler/spec/qa-triggers.json');
      lines.push('- docs/evidence/scheduler/run-stage3a-filter.json');
      lines.push('- docs/evidence/scheduler/qa-full-T-STAGE3A-QA-FULL.json');
      lines.push('- docs/evidence/scheduler/regression-T-STAGE3A-QA-FULL.txt');
      lines.push('- docs/evidence/scheduler/qa-full-log.jsonl');
      const passB = Object.values(checksB).every(Boolean);
      summary.items.V3b = { status: passB ? 'pass' : 'fail', checks: checksB, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' };
      console.log(`V3b_qa_full= ${passB ? 'pass' : 'fail'}`);
    } else {
      lines.push('## V3b 跳过（--no-llm：不启动 4096 evaluator 会话）');
    }
  } catch (e) {
    const msg = String(e && e.message ? e.message : e);
    if (!summary.items.V3a.status || summary.items.V3a.status === 'skipped') {
      checksA.error = msg;
      summary.items.V3a = { status: 'fail', checks: checksA, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' };
    }
    checksB.error = msg;
    summary.items.V3b = { status: 'fail', checks: checksB, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V3.txt' };
    lines.push(`error: ${msg}`);
  }
  writeEvidence('AC-STAGE3A-V3', lines);
}

// ---------------- V4 实机验证加严 + 任务专属证据 ----------------
{
  const lines = [`# AC-STAGE3A-V4 实机验证加严（${summary.ran_at}）`, ''];
  const checks = {};
  const tmp = path.join(os.tmpdir(), `stage3a-v4-${process.pid}`);
  try {
    fs.rmSync(tmp, { recursive: true, force: true });
    fs.mkdirSync(tmp, { recursive: true });
    fs.writeFileSync(path.join(tmp, 'task-v4.json'), JSON.stringify({ id: 'T-V4-FAKE', goal: 'v4 fake autoplay evidence check' }, null, 2), 'utf8');
    fs.writeFileSync(path.join(tmp, 'run-T-V4-FAKE.json'), JSON.stringify({ task_id: 'T-V4-FAKE', verdict: 'pass', attempts: [{ attempt: 1, verdict: 'pass' }] }, null, 2), 'utf8');
    fs.writeFileSync(path.join(tmp, 'review-T-V4-FAKE.json'), JSON.stringify({ task_id: 'T-V4-FAKE', verdict: 'PASS', findings: [], reviewer: 'evaluator', session_id: 'ses_test', reviewed_at: '2026-12-29T00:00:00+08:00' }, null, 2), 'utf8');
    fs.writeFileSync(path.join(tmp, 'fake-autoplay.txt'), 'fake evidence: the word autoplay appears here but no real run result field exists.\ndotnet_test= pass\n', 'utf8');
    fs.writeFileSync(path.join(tmp, 'generic-smoke.txt'), 'run_end duration_ms= 1000\nautoplay_result: Won\n', 'utf8');
    const args = ['flow-check', '--tasks', path.join(tmp, 'task-v4.json'), '--evidence-dir', tmp];
    const rFake = runCli(args, 60000);
    lines.push('## 用例 1：仅含 autoplay 字样的假文本 → 判失败');
    lines.push(...outBlock('flow-check 输出', rFake));
    checks.fake_exit1 = rFake.status === 1;
    checks.fake_flow_ok_0 = /flow_ok=\s*0\b/.test(rFake.stdout || '');
    checks.fake_missing_smoke = /missing=\s*.*实机验证/.test(rFake.stdout || '');
    const rGeneric = runCli(args, 60000);
    lines.push('## 用例 2：通用证据（文件名不含任务号）含 run_end+autoplay_result → 不得满足本任务 smoke 检查');
    lines.push(...outBlock('flow-check 输出', rGeneric));
    checks.generic_evidence_not_counted = rGeneric.status === 1 && /flow_ok=\s*0\b/.test(rGeneric.stdout || '') && /missing=\s*.*实机验证/.test(rGeneric.stdout || '');
    fs.writeFileSync(path.join(tmp, 'smoke-T-V4-FAKE.txt'), 'run_end duration_ms= 26480\nautoplay_result: Won\n', 'utf8');
    const rReal = runCli(args, 60000);
    lines.push('## 用例 3：任务专属证据 smoke-T-V4-FAKE.txt 含 run_end + autoplay_result: Won → 判通过');
    lines.push(...outBlock('flow-check 输出', rReal));
    checks.task_specific_smoke_passes = rReal.status === 0 && /flow_ok=\s*1\b/.test(rReal.stdout || '');
    lines.push('## 断言');
    for (const [k, v] of Object.entries(checks)) lines.push(`${k}= ${v}`);
    lines.push('## 证据路径');
    lines.push('- docs/evidence/scheduler/AC-STAGE3A-V4.txt（临时夹具目录跑完即清理）');
  } catch (e) {
    checks.error = String(e && e.message ? e.message : e);
    lines.push(`error: ${checks.error}`);
  } finally {
    try { fs.rmSync(tmp, { recursive: true, force: true }); } catch { /* ignore */ }
  }
  const pass = Object.values(checks).every(Boolean);
  summary.items.V4 = { status: pass ? 'pass' : 'fail', checks, evidence: 'docs/evidence/scheduler/AC-STAGE3A-V4.txt' };
  writeEvidence('AC-STAGE3A-V4', lines);
  console.log(`V4_smoke_strict= ${pass ? 'pass' : 'fail'}`);
}

// ---------------- 回归：ac-lint + 全量 flow-check（审查门槛与任务专属实机证据加严后的基线） ----------------
{
  const lines = [`# AC-STAGE3A-REGRESSION 回归检查（${summary.ran_at}）`, ''];
  const checks = {};
  try {
    const lint = runCli(['ac-lint', '--manifest', 'scheduler/spec/ac.manifest.json'], 60000);
    lines.push(`command: node ${cli} ac-lint --manifest scheduler/spec/ac.manifest.json`);
    lines.push(...outBlock('ac-lint 输出', lint));
    checks.ac_lint_exit0 = lint.status === 0;
    checks.ac_lint_pass = /ac_lint=\s*pass\b/.test(lint.stdout || '');
    const fc = runCli(['flow-check'], 60000);
    lines.push(`command: node ${cli} flow-check`);
    lines.push(...outBlock('flow-check 输出', fc));
    const violations = (fc.stdout || '').split(/\r?\n/).filter((l) => /^task_id=/.test(l));
    checks.flow_checked_10 = /flow_checked=\s*10\b/.test(fc.stdout || '');
    checks.flow_violations_10 = /flow_violations=\s*10\b/.test(fc.stdout || '');
    checks.flow_ok_0 = /flow_ok=\s*0\b/.test(fc.stdout || '');
    checks.flow_exit1 = fc.status === 1;
    checks.all_violations_include_review = violations.length === 10 && violations.every((l) => /missing=.*独立审查/.test(l));
    lines.push('## 断言');
    for (const [k, v] of Object.entries(checks)) lines.push(`${k}= ${v}`);
  } catch (e) {
    checks.error = String(e && e.message ? e.message : e);
    lines.push(`error: ${checks.error}`);
  }
  const pass = Object.values(checks).every(Boolean);
  summary.items.regression = { status: pass ? 'pass' : 'fail', checks, evidence: 'docs/evidence/scheduler/AC-STAGE3A-REGRESSION.txt' };
  writeEvidence('AC-STAGE3A-REGRESSION', lines);
  console.log(`regression= ${pass ? 'pass' : 'fail'}`);
}

const statuses = Object.entries(summary.items).map(([k, v]) => `${k}=${v.status}`).join(' ');
const gatePass = summary.review_gate_regression ? summary.review_gate_regression.pass : false;
const allPass = Object.values(summary.items).every((v) => v.status !== 'fail') && gatePass;
summary.all_pass = allPass;
summary.status_line = statuses;
fs.writeFileSync(path.join(evidenceDir, 'stage3a-summary.json'), `${JSON.stringify(summary, null, 2)}\n`, 'utf8');
console.log(`stage3a_items= ${statuses}`);
console.log(`stage3a_all= ${allPass ? 'pass' : 'fail'}`);
process.exit(allPass ? 0 : 1);
