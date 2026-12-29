#!/usr/bin/env node
// auto-commit.mjs — S7 门禁通过后自动显式列文件 commit 并 push origin/devAI（Node ESM，零依赖）
// 用法: node scripts/auto-commit.mjs [--root <dir>] [--contract <file>] [--message <summary>] [--files <a,b,c>] [--json]
// 安全约束: 先跑 gate-recompute 同逻辑（gate!=pass 拒绝）；只在 devAI 分支提交；逐个 git add <file>（禁 add -A/.）；
//           暂存集合必须等于显式清单；仅 git push origin devAI（绝不 force / 绝不推 main/trunk）。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  DEFAULT_ROOT, computeGate, parseContract, collectChangedFiles, matchAllow, normPath, toPosix, runGit,
} from './gate-recompute.mjs';

const FORBIDDEN_BRANCHES = new Set(['main', 'master', 'trunk']);
const TARGET_BRANCH = 'devAI';
const FORBIDDEN_PREFIXES = ['.cache/', '.delegations/', '.godot/', '.git/'];

function readJson(file) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '')); } catch { return null; }
}
function fail(asJson, code, reason, extra = {}) {
  const payload = { ok: false, refused: true, exit_code: code, reason, ...extra };
  if (asJson) process.stdout.write(JSON.stringify(payload, null, 2) + '\n');
  else process.stderr.write(`[auto-commit] REFUSED (exit ${code}): ${reason}\n`);
  return code;
}

function parseArgs(argv) {
  const o = { root: DEFAULT_ROOT, contract: null, message: null, files: [], json: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') o.help = true;
    else if (a === '--json') o.json = true;
    else if (a === '--root') o.root = argv[++i];
    else if (a === '--contract') o.contract = argv[++i];
    else if (a === '--message') o.message = argv[++i];
    else if (a === '--files') {
      const v = argv[++i] || '';
      for (const part of v.split(',')) if (part.trim()) o.files.push(part.trim());
    } else throw new Error(`未知参数: ${a}`);
  }
  return o;
}

function normalizeExplicitFile(raw) {
  let p = toPosix(String(raw).trim()).replace(/^\.\//, '');
  if (!p) return { error: '空路径' };
  if (path.isAbsolute(p) || /^[A-Za-z]:/.test(p) || p.startsWith('/')) return { error: `不允许绝对路径: ${raw}` };
  if (p.split('/').includes('..')) return { error: `不允许 .. 路径: ${raw}` };
  const lower = p.toLowerCase();
  for (const pre of FORBIDDEN_PREFIXES) if (lower.startsWith(pre)) return { error: `禁止提交目录 ${pre}: ${raw}` };
  return { path: p };
}

function stagedFiles(root) {
  const r = runGit(root, ['diff', '--cached', '--name-only', '-z']);
  if (!r.ok) return null;
  return r.stdout.split('\0').map((s) => toPosix(s.trim())).filter(Boolean);
}
function sameSet(a, b) {
  const na = [...new Set(a.map(normPath))].sort();
  const nb = [...new Set(b.map(normPath))].sort();
  return na.length === nb.length && na.every((v, i) => v === nb[i]);
}
function lsRemoteHead(root, branch) {
  const r = runGit(root, ['ls-remote', '--heads', 'origin', branch]);
  if (!r.ok) return null;
  const line = r.stdout.split(/\r?\n/).find((l) => l.trim());
  if (!line) return null;
  return line.split(/\s+/)[0] || null;
}
function revParse(root, ref) {
  const r = runGit(root, ['rev-parse', '--verify', ref]);
  return r.ok ? r.stdout.trim() : null;
}
// 提交后 push/复核失败：撤销本地提交（reset --mixed 保留工作区改动）并切回原分支；新建的 devAI 分支一并删除
function rollbackLocalCommit(root, preHead, originalBranch, createdBranch) {
  const actions = [];
  const reset = runGit(root, ['reset', '--mixed', preHead]);
  actions.push({ cmd: `git reset --mixed ${preHead}`, ok: reset.ok, error: reset.ok ? '' : (reset.stderr || reset.stdout).trim() });
  let switched = true;
  if (originalBranch && originalBranch !== TARGET_BRANCH) {
    const co = originalBranch === 'HEAD'
      ? runGit(root, ['checkout', '--detach', preHead])
      : runGit(root, ['checkout', originalBranch]);
    switched = co.ok;
    actions.push({ cmd: `git checkout ${originalBranch}`, ok: co.ok, error: co.ok ? '' : (co.stderr || co.stdout).trim() });
    if (createdBranch) {
      const del = runGit(root, ['branch', '-D', TARGET_BRANCH]);
      actions.push({ cmd: `git branch -D ${TARGET_BRANCH}`, ok: del.ok, error: del.ok ? '' : (del.stderr || del.stdout).trim() });
    }
  }
  const branchNow = runGit(root, ['rev-parse', '--abbrev-ref', 'HEAD']).stdout.trim();
  const headNow = revParse(root, 'HEAD');
  return {
    ok: reset.ok && switched && headNow === preHead && branchNow === (originalBranch || 'HEAD'),
    branch: branchNow,
    head: headNow,
    actions,
  };
}

const HELP = `auto-commit.mjs — S7 门禁通过后自动显式列文件 commit 并 push origin/devAI（Node ESM，零依赖）

用法:
  node scripts/auto-commit.mjs [--root <dir>] [--contract <file>] [--message <summary>] [--files <a,b,c>] [--json]

参数:
  --root <dir>       仓库根目录（默认：脚本所在 scripts/ 的上一级）
  --contract <file>  改动契约 Markdown（默认：<root>/.cache/iterations/<iteration_id>-contract.md）
  --message <summary> 提交摘要；缺省读 version.json（commit_message → next_action）。
                     若给的是完整格式 "IT-###: <摘要> (<internal_version>)" 则原样使用，
                     否则拼成 "IT-###: <摘要> (<internal_version>)"（ITERATION_ID / internal_version 取自 version.json）
  --files <a,b,c>    显式提交文件清单（仓库根相对路径，逗号分隔；可重复 --files）；缺省读契约允许清单与实际改动的交集
  --json             输出 JSON 结果
  --help             显示本帮助

流程（任一步失败即拒绝，退出码非 0，不留下新提交）:
  1. 运行 gate-recompute 同逻辑（computeGate）；gate != pass → 拒绝（退出码 3）
  2. 校验显式清单：路径合法、非禁入目录（.cache/.delegations/.godot）、每个文件确有改动（退出码 4）
  3. 分支：确保在 ${TARGET_BRANCH}（不存在则从当前 HEAD 创建并切换）；绝不在 main/master/trunk 上提交
  4. 暂存区预检：已暂存文件必须在显式清单内（清单外暂存 → 拒绝，退出码 5）
  5. 逐个 git add <file>（禁止 git add -A / git add .）；核对暂存区集合 == 显式清单（退出码 6）
  6. git commit -m "IT-###: <摘要> (<internal_version>)"；核对提交只含显式清单（退出码 7/8）
  7. git push origin ${TARGET_BRANCH}（绝不 --force；失败最多重试 2 次；退出码 9）
  8. 复核：远端 ${TARGET_BRANCH} == 本地 HEAD；本地 main 与远端 main 未变（退出码 10）
  提交后任一失败（提交内容不一致 / push 失败 / 复核失败）→ 自动回滚本地提交（git reset --mixed <preHead>，保留工作区改动）并切回原分支；新建的 ${TARGET_BRANCH} 分支一并删除

退出码: 0 成功；2 参数/version.json 错误；3 门禁未过；4 清单非法/含未改动文件；5 清单外暂存；
        6 暂存集合不一致；7 commit 失败；8 提交内容不一致；9 push 失败；10 推送后复核失败
`;

export function main(argv = process.argv.slice(2)) {
  let args;
  try { args = parseArgs(argv); } catch (e) { console.error(`[auto-commit] ${e.message}`); return 2; }
  if (args.help) { process.stdout.write(HELP); return 0; }
  const asJson = args.json;
  const root = path.resolve(args.root || DEFAULT_ROOT);

  // version.json
  const version = readJson(path.join(root, 'version.json'));
  if (!version || !version.iteration_id || !version.internal_version) {
    return fail(asJson, 2, 'version.json 缺失或缺少 iteration_id / internal_version');
  }

  // 1) 门禁重算
  const gateReport = computeGate({ root, contract: args.contract });
  if (gateReport.gate !== 'pass') {
    const failed = gateReport.gates.filter((g) => g.status === 'FAIL').map((g) => `${g.id}:${g.reason || g.evidence}`);
    return fail(asJson, 3, `门禁未过 gate=fail（${failed.length} 项 FAIL）`, { gate: gateReport.gate, failed_gates: failed });
  }

  // 2) 显式清单
  let rawFiles = [];
  if (args.files.length) rawFiles = args.files;
  else {
    const contractPath = args.contract
      ? (path.isAbsolute(args.contract) ? args.contract : path.resolve(root, args.contract))
      : path.join(root, '.cache', 'iterations', `${version.iteration_id}-contract.md`);
    const contract = parseContract(contractPath);
    if (!contract.found || contract.allow.length === 0) return fail(asJson, 2, `未提供 --files 且契约允许清单不可用: ${toPosix(contractPath)}`);
    const changed = collectChangedFiles(root);
    if (!changed.isGit) return fail(asJson, 2, `非 git 仓库: ${changed.error}`);
    rawFiles = changed.files.filter((f) => contract.allow.some((e) => matchAllow(e, f))).map((f) => f.path);
  }
  const explicit = [];
  const seen = new Set();
  for (const raw of rawFiles) {
    const n = normalizeExplicitFile(raw);
    if (n.error) return fail(asJson, 4, n.error);
    const k = normPath(n.path);
    if (seen.has(k)) continue;
    seen.add(k);
    explicit.push(n.path);
  }
  if (!explicit.length) return fail(asJson, 4, '显式文件清单为空');

  const statusRes = runGit(root, ['status', '--porcelain', '-uall', '-z']);
  if (!statusRes.ok) return fail(asJson, 2, `git status 失败: ${statusRes.stderr.trim()}`);
  const changedMap = new Map();
  {
    const parts = statusRes.stdout.split('\0');
    for (let i = 0; i < parts.length; i++) {
      const e = parts[i];
      if (!e || e.length < 4) continue;
      const st = e.slice(0, 2);
      let p = e.slice(3);
      if (st.includes('R') || st.includes('C')) i++;
      changedMap.set(normPath(toPosix(p)), { status: st, path: toPosix(p) });
    }
  }
  const unchanged = [];
  for (const f of explicit) {
    const rec = changedMap.get(normPath(f));
    if (!rec) { unchanged.push(f); continue; }
    if (!fs.existsSync(path.join(root, f)) && !rec.status.includes('D')) unchanged.push(f);
  }
  if (unchanged.length) return fail(asJson, 4, `清单含未改动或不存在文件: ${unchanged.join(', ')}`, { unchanged });

  // 3) 暂存区预检（先于分支切换，拒绝时不产生任何仓库状态变化）
  const stagedBefore = stagedFiles(root);
  if (stagedBefore === null) return fail(asJson, 2, '读取暂存区失败');
  const explicitSet = new Set(explicit.map(normPath));
  const outStaged = stagedBefore.filter((f) => !explicitSet.has(normPath(f)));
  if (outStaged.length) return fail(asJson, 5, `存在清单外暂存文件: ${outStaged.join(', ')}`, { staged_out_of_list: outStaged });

  // 4) 分支（确保 devAI；绝不在 main/master/trunk 上提交）
  const curBranchRes = runGit(root, ['rev-parse', '--abbrev-ref', 'HEAD']);
  if (!curBranchRes.ok) return fail(asJson, 2, `无法读取当前分支: ${curBranchRes.stderr.trim()}`);
  let curBranch = curBranchRes.stdout.trim();
  const originalBranch = curBranch;
  let createdBranch = false;
  const mainLocalBefore = revParse(root, 'refs/heads/main');
  const mainRemoteBefore = lsRemoteHead(root, 'main');
  const branchSwitched = curBranch !== TARGET_BRANCH;
  if (curBranch !== TARGET_BRANCH) {
    const devExists = runGit(root, ['show-ref', '--verify', '--quiet', `refs/heads/${TARGET_BRANCH}`]).ok;
    if (!devExists) createdBranch = true;
    const sw = devExists
      ? runGit(root, ['checkout', TARGET_BRANCH])
      : runGit(root, ['checkout', '-b', TARGET_BRANCH]);
    if (!sw.ok) return fail(asJson, 2, `切换到 ${TARGET_BRANCH} 失败: ${(sw.stderr || sw.stdout).trim()}`);
    curBranch = runGit(root, ['rev-parse', '--abbrev-ref', 'HEAD']).stdout.trim();
  }
  if (curBranch !== TARGET_BRANCH || FORBIDDEN_BRANCHES.has(curBranch)) {
    return fail(asJson, 2, `当前分支 ${curBranch} 不是 ${TARGET_BRANCH}，拒绝提交/推送`);
  }

  // 5) 逐个 add + 核对
  for (const f of explicit) {
    const r = runGit(root, ['add', '--', f]);
    if (!r.ok) return fail(asJson, 6, `git add ${f} 失败: ${(r.stderr || r.stdout).trim()}`);
  }
  const stagedAfter = stagedFiles(root);
  if (stagedAfter === null || !sameSet(stagedAfter, explicit)) {
    runGit(root, ['reset', '-q', '--', ...explicit]);
    return fail(asJson, 6, `暂存区集合与显式清单不一致: staged=[${(stagedAfter || []).join(', ')}] expected=[${explicit.join(', ')}]`);
  }

  // 6) commit
  const preHead = revParse(root, 'HEAD');
  if (!preHead) return fail(asJson, 2, '无法解析 HEAD（仓库无提交？）');
  const iter = String(version.iteration_id);
  const ver = String(version.internal_version);
  let msg;
  if (args.message && String(args.message).trim()) {
    const raw = String(args.message).trim().replace(/\s+/g, ' ');
    msg = /^IT-\d{3}:\s+.+\s+\([^)]+\)$/.test(raw) ? raw : `${iter}: ${raw} (${ver})`;
  } else {
    const summary = String(version.commit_message || version.next_action || `iteration ${iter}`).trim().replace(/\s+/g, ' ').slice(0, 120);
    msg = `${iter}: ${summary} (${ver})`;
  }
  const commitRes = runGit(root, ['commit', '-m', msg]);
  if (!commitRes.ok) {
    runGit(root, ['reset', '-q', '--', ...explicit]);
    return fail(asJson, 7, `git commit 失败: ${(commitRes.stderr || commitRes.stdout).trim()}`);
  }
  const commitSha = revParse(root, 'HEAD');
  const parentSha = revParse(root, 'HEAD^');
  const showRes = runGit(root, ['show', '--name-only', '--pretty=format:', 'HEAD']);
  const committed = showRes.stdout.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  const rollback = (extra = {}) => {
    const rb = rollbackLocalCommit(root, preHead, originalBranch, createdBranch);
    return { commit: commitSha, rolled_back: rb.ok, rollback: rb, ...extra };
  };
  if (!sameSet(committed, explicit) || parentSha !== preHead) {
    return fail(asJson, 8, `提交内容与显式清单不一致: committed=[${committed.join(', ')}] expected=[${explicit.join(', ')}] parent_ok=${parentSha === preHead}`, rollback());
  }

  // 7) push origin devAI（绝不 force）
  let pushOk = false;
  let pushAttempts = 0;
  let pushErr = '';
  for (let attempt = 1; attempt <= 3; attempt++) {
    pushAttempts = attempt;
    const pr = runGit(root, ['push', 'origin', TARGET_BRANCH]);
    if (pr.ok) { pushOk = true; break; }
    pushErr = (pr.stderr || pr.stdout).trim();
  }
  if (!pushOk) {
    return fail(asJson, 9, `git push origin ${TARGET_BRANCH} 失败（${pushAttempts} 次，不 force）: ${pushErr}`, rollback({ branch: TARGET_BRANCH }));
  }

  // 8) 复核
  const remoteDev = lsRemoteHead(root, TARGET_BRANCH);
  const mainLocalAfter = revParse(root, 'refs/heads/main');
  const mainRemoteAfter = lsRemoteHead(root, 'main');
  const problems = [];
  if (remoteDev !== commitSha) problems.push(`远端 ${TARGET_BRANCH}=${remoteDev || 'null'} != 本地 HEAD=${commitSha}`);
  if (mainLocalBefore !== mainLocalAfter) problems.push(`本地 main 变化: ${mainLocalBefore} -> ${mainLocalAfter}`);
  if (mainRemoteBefore !== mainRemoteAfter) problems.push(`远端 main 变化: ${mainRemoteBefore} -> ${mainRemoteAfter}`);
  if (problems.length) {
    return fail(asJson, 10, `推送后复核失败: ${problems.join('; ')}`, rollback({ branch: TARGET_BRANCH, note: '远端 devAI 可能已收到提交，本地已回滚；不 force 推送' }));
  }

  const report = {
    ok: true,
    gate: gateReport.gate,
    branch: curBranch,
    branch_switched: branchSwitched,
    message: msg,
    files: explicit,
    commit: commitSha,
    pushed: `origin/${TARGET_BRANCH}`,
    remote_devai: remoteDev,
    push_attempts: pushAttempts,
    main_unchanged: true,
    remote_main_unchanged: true,
    main: mainLocalAfter,
    remote_main: mainRemoteAfter,
    exit_code: 0,
  };
  if (asJson) process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  else {
    process.stdout.write(`[auto-commit] gate= pass\n`);
    for (const [k, v] of Object.entries(report)) {
      if (k === 'ok' || k === 'exit_code' || k === 'gate') continue;
      if (Array.isArray(v)) process.stdout.write(`${k}= ${v.join(', ')}\n`);
      else process.stdout.write(`${k}= ${v}\n`);
    }
  }
  return 0;
}

const invokedDirectly = process.argv[1] && path.resolve(process.argv[1]).toLowerCase() === fileURLToPath(import.meta.url).toLowerCase();
if (invokedDirectly) process.exitCode = main();
