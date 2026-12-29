#!/usr/bin/env node
// gate-recompute.mjs — S7 收口门禁 G1–G12 自动重算（Node ESM，零依赖）
// 用法: node scripts/gate-recompute.mjs [--root <dir>] [--contract <file>] [--base <ref>] [--json] [--out <file>]
// 退出码: 0 = gate pass（全部 PASS/SKIP，无 FAIL）；1 = gate fail（任一 FAIL）；2 = 参数错误
// 约定: 每项输出 检查表达式(expression) + 证据摘要(evidence)；任一 FAIL → gate= fail。
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_ROOT = path.resolve(HERE, '..');
export const CONST_NAMES = ['COLS', 'ROWS', 'CELL_SIZE', 'MOVE_LIMIT', 'TILE_TYPES'];
const DEBT_MARKERS = ['待 CI 验证', '待人工看截图', '未覆盖（待人工', '验证债未清'];

export function toPosix(p) { return String(p).replace(/\\/g, '/'); }
export function normPath(p) { return toPosix(p).replace(/^\.\//, '').replace(/\/+$/, '').toLowerCase(); }
function readText(file) {
  try {
    let t = fs.readFileSync(file, 'utf8');
    if (t.charCodeAt(0) === 0xfeff) t = t.slice(1);
    return t;
  } catch { return null; }
}
function readJson(file) {
  const t = readText(file);
  if (t === null) return null;
  try { return JSON.parse(t); } catch { return null; }
}
function exists(file) { try { return fs.existsSync(file); } catch { return false; } }
function rel(root, file) { return toPosix(path.relative(root, file)); }

export function runGit(root, args) {
  const r = spawnSync('git', ['-C', root, ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return { ok: r.status === 0, status: r.status, stdout: r.stdout || '', stderr: r.stderr || '' };
}

export function globToRegExp(glob) {
  const g = normPath(glob);
  let re = '';
  for (let i = 0; i < g.length; i++) {
    const c = g[i];
    if (c === '*') {
      if (g[i + 1] === '*') {
        re += '.*'; i++;
        if (g[i + 1] === '/') i++;
      } else re += '[^/]*';
    } else if (c === '?') re += '[^/]';
    else re += c.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  }
  return new RegExp('^' + re + '$');
}

// 临时目录（与 auto-commit.mjs FORBIDDEN_PREFIXES、walkRepo SKIP_DIRS 一致）：不纳入改动集合与影响面统计
export const TEMP_CHANGE_PREFIXES = ['.cache/', '.delegations/'];
function isTempChangePath(p) {
  const n = normPath(p);
  return TEMP_CHANGE_PREFIXES.some((pre) => n === pre.slice(0, -1) || n.startsWith(pre));
}

// 枚举工作区改动（git status --porcelain -uall -z；可选 --base 追加 base...HEAD diff；排除 .cache/ .delegations/ 临时目录）
export function collectChangedFiles(root, base = null) {
  const map = new Map();
  const r = runGit(root, ['status', '--porcelain', '-uall', '-z']);
  if (!r.ok) return { isGit: false, files: [], error: r.stderr.trim() };
  const parts = r.stdout.split('\0');
  for (let i = 0; i < parts.length; i++) {
    const entry = parts[i];
    if (!entry || entry.length < 4) continue;
    const status = entry.slice(0, 2);
    let p = entry.slice(3);
    if (status.includes('R') || status.includes('C')) i++; // 下一段是旧路径
    p = toPosix(p);
    if (!p) continue;
    if (isTempChangePath(p)) continue;
    map.set(p.toLowerCase(), { path: p, status });
  }
  if (base) {
    const d = runGit(root, ['diff', '--name-only', `${base}...HEAD`]);
    if (d.ok) {
      for (const line of d.stdout.split(/\r?\n/)) {
        const p = line.trim();
        if (!p) continue;
        if (isTempChangePath(p)) continue;
        const k = toPosix(p).toLowerCase();
        if (!map.has(k)) map.set(k, { path: toPosix(p), status: 'M' });
      }
    }
  }
  return { isGit: true, files: [...map.values()].sort((a, b) => a.path.localeCompare(b.path)) };
}

function looksLikePath(tok) {
  const t = String(tok || '').trim();
  if (!t || /\s/.test(t)) return false;
  if (!/[./*]/.test(t)) return false;
  if (/[^\x20-\x7e]/.test(t)) return false;
  if (t.startsWith('--')) return false;
  return true;
}

function pushAllowToken(allow, rawToken) {
  let tok = String(rawToken || '').trim().replace(/[，。；;、）)]+$/, '');
  if (!tok) return;
  if (/^new-files-only:/i.test(tok)) {
    const p = tok.replace(/^new-files-only:\s*/i, '').trim();
    if (p) allow.push({ raw: tok, type: 'new-files-only', pattern: toPosix(p) });
    return;
  }
  if (/^new:/i.test(tok)) {
    const p = tok.replace(/^new:\s*/i, '').trim();
    if (p) allow.push({ raw: tok, type: 'new', pattern: toPosix(p) });
    return;
  }
  if (!looksLikePath(tok)) return;
  if (/[*?]/.test(tok)) allow.push({ raw: tok, type: 'glob', pattern: toPosix(tok) });
  else allow.push({ raw: tok, type: 'exact', pattern: toPosix(tok) });
}

function pushForbiddenToken(forbidden, tok) {
  const t = String(tok || '').trim().replace(/[，。；;、）)]+$/, '');
  if (!t) return;
  if (/[*?]/.test(t)) forbidden.push({ raw: t, type: 'glob', pattern: toPosix(t) });
  else forbidden.push({ raw: t, type: 'exact', pattern: toPosix(t) });
}

// 解析改动契约（Markdown）：允许改动清单 / 禁止改 / 影响面 / AC-1
export function parseContract(file) {
  const text = readText(file);
  const out = { found: text !== null, path: file, allow: [], forbidden: [], impactFiles: [], hasAC1: false, text: text || '' };
  if (text === null) return out;
  const lines = text.split(/\r?\n/);
  let mode = '';
  for (const line of lines) {
    const heading = line.match(/^#{1,6}\s+(.+?)\s*$/);
    if (heading) {
      const h = heading[1];
      if (/允许改动|允许清单/.test(h)) mode = 'allow';
      else if (/禁止改|禁止改动/.test(h)) mode = 'forbid';
      else if (/影响面/.test(h)) mode = 'impact';
      else mode = '';
      continue;
    }
    const inlineAllow = line.match(/^\s*[-*]\s*(?:\*\*)?允许改动(?:清单)?(?:\*\*)?[：:]\s*(.*)$/);
    if (inlineAllow) {
      mode = 'allow';
      for (const m of inlineAllow[1].matchAll(/`([^`]+)`/g)) pushAllowToken(out.allow, m[1]);
      continue;
    }
    const inlineForbid = line.match(/^\s*[-*]\s*(?:\*\*)?(?:禁止改|禁止改动)(?:\*\*)?[：:]\s*(.*)$/);
    if (inlineForbid) {
      for (const m of inlineForbid[1].matchAll(/`([^`]+)`/g)) pushForbiddenToken(out.forbidden, m[1]);
      mode = '';
      continue;
    }
    const inlineImpact = line.match(/^\s*[-*]\s*(?:\*\*)?影响面(?:覆盖)?(?:\*\*)?[：:]\s*(.*)$/);
    if (inlineImpact) {
      mode = 'impact';
      for (const m of inlineImpact[1].matchAll(/`([^`]+)`/g)) if (looksLikePath(m[1])) out.impactFiles.push(toPosix(m[1]));
      continue;
    }
    if (/^\s*[-*]\s*(?:\*\*)?(?:非目标|必要连带准入|规模预算|回滚点|验收表?|交付物|验证要求|上下文|目标与\s*AC-1)(?:\*\*)?[：:]/.test(line)) {
      mode = '';
      continue;
    }
    if (mode === 'allow') {
      for (const m of line.matchAll(/`([^`]+)`/g)) pushAllowToken(out.allow, m[1]);
      // 行内裸 new:/new-files-only: 写法（无引号）
      const bare = line.match(/^\s*[-*]\s+(new-files-only:\s*\S+|new:\s*\S+)/i);
      if (bare && !line.includes('`')) pushAllowToken(out.allow, bare[1]);
    } else if (mode === 'forbid') {
      for (const m of line.matchAll(/`([^`]+)`/g)) pushForbiddenToken(out.forbidden, m[1]);
    } else if (mode === 'impact') {
      for (const m of line.matchAll(/`([^`]+)`/g)) if (looksLikePath(m[1])) out.impactFiles.push(toPosix(m[1]));
    }
  }
  out.hasAC1 = /(?:^|[^A-Za-z0-9-])AC-1(?:\b|\.\d)/m.test(text);
  return out;
}

export function matchAllow(entry, file) {
  const fp = normPath(file.path);
  const pat = normPath(entry.pattern);
  if (entry.type === 'exact') return fp === pat;
  if (entry.type === 'new') return fp === pat && (file.status === '??' || file.status.startsWith('A'));
  if (entry.type === 'new-files-only') return (fp === pat || fp.startsWith(pat + '/')) && (file.status === '??' || file.status.startsWith('A'));
  if (entry.type === 'glob') return globToRegExp(entry.pattern).test(fp);
  return false;
}

export function matchForbidden(entry, file) {
  const fp = normPath(file.path);
  if (entry.type === 'glob') return globToRegExp(entry.pattern).test(fp);
  const pat = normPath(entry.pattern);
  if (fp === pat) return true;
  if (!pat.includes('/') && fp.split('/').pop() === pat) return true; // 裸文件名按 basename 匹配
  return fp.startsWith(pat + '/');
}

function extractSymbolsFromText(ext, text) {
  const syms = new Set();
  const add = (s) => {
    if (!s || s.length < 3) return;
    const STOP = new Set(['class', 'struct', 'interface', 'enum', 'record', 'public', 'private', 'protected', 'internal', 'static', 'void', 'string', 'bool', 'float', 'double', 'int', 'long', 'var', 'const', 'func', 'async', 'await', 'return', 'new', 'if', 'for', 'while', 'switch', 'catch', 'using', 'namespace', 'get', 'set', 'main', 'toString', 'equals', 'getHashCode', 'true', 'false', 'null']);
    if (!STOP.has(s)) syms.add(s);
  };
  if (ext === '.cs') {
    for (const m of text.matchAll(/\b(?:public|internal)\s+(?:static\s+|sealed\s+|abstract\s+|partial\s+)*(?:class|struct|interface|enum|record)\s+([A-Za-z_]\w*)/g)) add(m[1]);
    for (const m of text.matchAll(/\b(?:public|internal)\s+(?:static\s+|virtual\s+|override\s+|async\s+|sealed\s+|new\s+|extern\s+)*[A-Za-z_][\w<>\[\],.?]*\s+([A-Za-z_]\w*)\s*\(/g)) add(m[1]);
  } else if (ext === '.gd') {
    for (const m of text.matchAll(/^\s*(?:class_name|func|static\s+func|const|var)\s+([A-Za-z_]\w*)/gm)) add(m[1]);
  } else if (ext === '.mjs' || ext === '.js' || ext === '.ts') {
    for (const m of text.matchAll(/^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var)\s+([A-Za-z_$][\w$]*)/gm)) add(m[1]);
  } else if (ext === '.py') {
    for (const m of text.matchAll(/^\s*(?:def|class)\s+([A-Za-z_]\w*)/gm)) add(m[1]);
  }
  return [...syms];
}

const CODE_EXTS = new Set(['.cs', '.gd', '.mjs', '.js', '.ts', '.py']);
const TEXT_EXTS = new Set(['.cs', '.gd', '.mjs', '.js', '.ts', '.py', '.json', '.md', '.txt', '.yml', '.yaml', '.ps1', '.sh', '.html']);
const SKIP_DIRS = new Set(['.git', 'node_modules', '.cache', '.delegations', '.godot', 'bin', 'obj', 'art', 'audio', 'logs']);

function walkRepo(root, opts = {}) {
  const out = [];
  const maxFiles = opts.maxFiles || 8000;
  const visit = (dir, relDir) => {
    if (out.length >= maxFiles) return;
    let ents;
    try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const ent of ents) {
      if (out.length >= maxFiles) return;
      const full = path.join(dir, ent.name);
      const relPath = relDir ? `${relDir}/${ent.name}` : ent.name;
      if (ent.isDirectory()) {
        if (SKIP_DIRS.has(ent.name.toLowerCase())) continue;
        if (opts.skipEvidence && normPath(relPath) === 'docs/evidence') continue;
        visit(full, relPath);
      } else if (ent.isFile()) {
        const ext = path.extname(ent.name).toLowerCase();
        if (opts.exts && !opts.exts.has(ext)) continue;
        out.push({ full, rel: toPosix(relPath), ext });
      }
    }
  };
  visit(root, '');
  return out;
}

function extractSection(lines, headingRe) {
  let start = -1;
  for (let i = 0; i < lines.length; i++) {
    if (headingRe.test(lines[i].trim())) { start = i + 1; break; }
  }
  if (start < 0) return null;
  let end = lines.length - 1;
  for (let i = start; i < lines.length; i++) {
    if (/^#{1,3}\s+/.test(lines[i].trim())) { end = i - 1; break; }
  }
  return { start, end, text: lines.slice(start, end + 1).join('\n') };
}

function runVerdictOf(run) {
  if (!run || typeof run !== 'object') return '';
  if (typeof run.verdict === 'string' && run.verdict) return run.verdict.toLowerCase();
  if (Array.isArray(run.attempts) && run.attempts.length) {
    const last = run.attempts[run.attempts.length - 1];
    if (last && typeof last.verdict === 'string' && last.verdict) return last.verdict.toLowerCase();
  }
  if (Array.isArray(run.steps)) {
    for (let i = run.steps.length - 1; i >= 0; i--) {
      const s = run.steps[i];
      if (s && typeof s.result === 'string') {
        const m = s.result.match(/verdict=\s*(pass|fail)\b/i);
        if (m) return m[1].toLowerCase();
      }
    }
  }
  return '';
}

// G9 历史任务豁免：仅豁免 scheduler/spec/gate-waivers.json 中显式登记、且属于历史 legacy 命名族的已完成任务；
// 新任务（如 T-STAGE3A-*）不属于 legacy 命名族，即使写入豁免文件也不生效，仍须有 PASS 的 review 记录。
export const G9_WAIVER_REL = 'scheduler/spec/gate-waivers.json';
export const LEGACY_WAIVABLE_TASK_RE = /^(?:T-001|T-REDISPATCH|T-GAME-[A-Z0-9]+(?:-[A-Z0-9]+)*|T-S1-[A-Z0-9]+(?:-[A-Z0-9]+)*|T-SCHED-FLOW-1)$/;
export function loadG9Waivers(root) {
  const file = path.join(root, G9_WAIVER_REL);
  const out = { found: false, file, registered: new Map(), invalid: [] };
  const raw = readText(file);
  if (raw === null) return out;
  out.found = true;
  let j;
  try { j = JSON.parse(raw); } catch { out.invalid.push('(invalid-json)'); return out; }
  const list = Array.isArray(j) ? j : (j && Array.isArray(j.waivers) ? j.waivers : null);
  if (!list) { out.invalid.push('(no-waivers-array)'); return out; }
  for (const w of list) {
    if (!w || typeof w !== 'object') { out.invalid.push('(non-object)'); continue; }
    const tid = String(w.task_id || '').trim();
    const gateId = String(w.gate || 'G9').trim().toUpperCase();
    const reason = String(w.reason || '').trim();
    const at = String(w.registered_at || '').trim();
    const by = String(w.registered_by || '').trim();
    const problems = [];
    if (!tid) problems.push('task_id');
    if (gateId !== 'G9') problems.push('gate');
    if (reason.length < 4) problems.push('reason');
    if (!/^\d{4}-\d{2}-\d{2}$/.test(at)) problems.push('registered_at');
    if (!by) problems.push('registered_by');
    if (tid && !LEGACY_WAIVABLE_TASK_RE.test(tid)) problems.push('not-legacy-task');
    if (problems.length) { out.invalid.push(`${tid || '?'}(${problems.join('/')})`); continue; }
    out.registered.set(tid, { task_id: tid, gate: 'G9', reason, registered_at: at, registered_by: by });
  }
  return out;
}

function findingIsImportant(f) {
  if (typeof f === 'string') {
    const s = f.trim();
    if (!s) return false;
    if (/(无|没有|未发现|未见|不含|不存在|no)\s*Important/i.test(s)) return false;
    return /(?:^|[^A-Za-z])Important(?:[^A-Za-z]|$)/.test(s);
  }
  if (f && typeof f === 'object') {
    const lvl = String(f.severity || f.level || f.grade || f.priority || '').trim().toLowerCase();
    return lvl === 'important' || lvl === 'p0' || lvl === 'p1' || lvl === 'blocking';
  }
  return false;
}

function gate(id, name, status, expression, evidence, reason = '') {
  return { id, name, status, expression, evidence, ...(reason ? { reason } : {}) };
}

export function computeGate(opts = {}) {
  const root = path.resolve(opts.root || DEFAULT_ROOT);
  const versionFile = path.join(root, 'version.json');
  const version = readJson(versionFile);
  const iterationId = version && typeof version.iteration_id === 'string' ? version.iteration_id : null;
  const contractPath = opts.contract
    ? (path.isAbsolute(opts.contract) ? opts.contract : path.resolve(root, opts.contract))
    : (iterationId ? path.join(root, '.cache', 'iterations', `${iterationId}-contract.md`) : path.join(root, '.cache', 'iterations', 'contract.md'));
  const contract = parseContract(contractPath);
  const changedInfo = collectChangedFiles(root, opts.base || null);
  const changed = changedInfo.files;
  const evidenceDir = path.join(root, 'docs', 'evidence', 'scheduler');
  const handoffRel = version && typeof version.handoff === 'string' ? version.handoff : '';
  const handoffFile = handoffRel ? path.resolve(root, handoffRel) : '';
  const handoffText = handoffRel ? (readText(handoffFile) || '') : '';
  const handoffLines = handoffText ? handoffText.split(/\r?\n/) : [];
  const qaTriggers = readJson(path.join(root, 'scheduler', 'spec', 'qa-triggers.json'));
  const gates = [];

  // ---------- G1 改动文件清单 ----------
  {
    const expr = 'changed(git status --porcelain -uall，排除 .cache/ .delegations/ 临时目录) ⊆ contract.allowlist ∧ allowlist非空';
    if (!contract.found) gates.push(gate('G1', '改动文件清单', 'FAIL', expr, `contract=${rel(root, contractPath)} 不存在；changed=${changed.length}`, '未找到改动契约（--contract 或 .cache/iterations/<IT-###>-contract.md）'));
    else if (contract.allow.length === 0) gates.push(gate('G1', '改动文件清单', 'FAIL', expr, `contract=${rel(root, contractPath)} allow_entries=0`, '契约允许改动清单为空或无法解析'));
    else if (!changedInfo.isGit) gates.push(gate('G1', '改动文件清单', 'FAIL', expr, `git_error=${changedInfo.error}`, '非 git 仓库，无法枚举改动'));
    else if (changed.length === 0) gates.push(gate('G1', '改动文件清单', 'SKIP', expr, `contract=${rel(root, contractPath)} changed=0`, '工作区无改动'));
    else {
      const outOfScope = changed.filter((f) => !contract.allow.some((e) => matchAllow(e, f))).map((f) => f.path);
      if (outOfScope.length) gates.push(gate('G1', '改动文件清单', 'FAIL', expr, `changed=${changed.length} allowlist=${contract.allow.length} out_of_scope=${outOfScope.length} [${outOfScope.slice(0, 8).join(', ')}]`, `清单外改动 ${outOfScope.length} 个`));
      else gates.push(gate('G1', '改动文件清单', 'PASS', expr, `changed=${changed.length} allowlist=${contract.allow.length} out_of_scope=0 files=[${changed.map((f) => f.path).join(', ')}]`));
    }
  }

  // ---------- G2 影响面覆盖 ----------
  {
    const expr = 'symbols(changed code) 的消费方 ⊆ contract.影响面(impactFiles)';
    const changedCode = changed.filter((f) => CODE_EXTS.has(path.extname(f.path).toLowerCase()) && exists(path.join(root, f.path)));
    const symbolMap = [];
    for (const f of changedCode) {
      const text = readText(path.join(root, f.path)) || '';
      for (const s of extractSymbolsFromText(path.extname(f.path).toLowerCase(), text)) symbolMap.push({ symbol: s, file: f.path });
    }
    if (symbolMap.length === 0) {
      gates.push(gate('G2', '影响面覆盖', 'PASS', expr, `changed_code_files=${changedCode.length} symbols=0 consumers=0 uncovered=0`));
    } else {
      const files = walkRepo(root, { exts: TEXT_EXTS, skipEvidence: true });
      const texts = [];
      for (const f of files) {
        let st;
        try { st = fs.statSync(f.full); } catch { continue; }
        if (st.size > 512 * 1024) continue;
        const t = readText(f.full);
        if (t !== null) texts.push({ rel: f.rel, text: t });
      }
      const defFiles = new Set(changedCode.map((f) => normPath(f.path)));
      const consumers = new Map();
      for (const { symbol, file } of symbolMap) {
        const re = new RegExp(`(?<![A-Za-z0-9_$])${symbol.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![A-Za-z0-9_$])`);
        for (const t of texts) {
          if (defFiles.has(normPath(t.rel))) continue;
          if (re.test(t.text)) {
            if (!consumers.has(symbol)) consumers.set(symbol, new Set());
            consumers.get(symbol).add(t.rel);
          }
        }
      }
      const listed = new Set(contract.impactFiles.map((p) => normPath(p)));
      const uncovered = [];
      for (const [symbol, set] of consumers) for (const f of set) if (!listed.has(normPath(f))) uncovered.push(`${symbol}@${f}`);
      const uniq = [...new Set(uncovered)];
      const ev = `symbols=${symbolMap.length} consumer_pairs=${[...consumers.values()].reduce((a, s) => a + s.size, 0)} impact_listed=${listed.size} uncovered=${uniq.length}${uniq.length ? ' [' + uniq.slice(0, 6).join('; ') + ']' : ''}`;
      if (uniq.length) gates.push(gate('G2', '影响面覆盖', 'FAIL', expr, ev, `存在未列入影响面的消费方 ${uniq.length} 处`));
      else gates.push(gate('G2', '影响面覆盖', 'PASS', expr, ev));
    }
  }

  // ---------- G3 常量一致性 ----------
  {
    const expr = '∀ c∈{COLS,ROWS,CELL_SIZE,MOVE_LIMIT,TILE_TYPES}: distinct(values in code/config/AC) ≤ 1；无定义时核对等价 map.width×map.height(配置=设计文档) 与 qa-triggers 声明';
    const defs = [];
    const scanFiles = [];
    for (const dir of ['client/Core', 'shared/data', 'scheduler/spec/ac', 'docs/design']) {
      const d = path.join(root, dir);
      if (exists(d)) scanFiles.push(...walkRepo(d, { exts: new Set(['.cs', '.gd', '.json', '.md']) }).map((f) => ({ rel: toPosix(path.relative(root, f.full)), full: f.full })));
    }
    for (const f of ['client/main.gd', 'client/CombatBridge.cs', 'scheduler/spec/ac.manifest.json', 'scheduler/spec/qa-triggers.json']) {
      if (exists(path.join(root, f))) scanFiles.push({ rel: f, full: path.join(root, f) });
    }
    const seenFiles = new Set();
    for (const f of scanFiles) {
      if (seenFiles.has(f.rel.toLowerCase())) continue;
      seenFiles.add(f.rel.toLowerCase());
      const text = readText(f.full);
      if (text === null) continue;
      const ext = path.extname(f.rel).toLowerCase();
      if (ext === '.json') {
        for (const m of text.matchAll(new RegExp(`"(${CONST_NAMES.join('|')})"\\s*:\\s*("?[^",\\n}]+"?)`, 'g'))) defs.push({ name: m[1], value: m[2].trim().replace(/^"|"$/g, ''), file: f.rel });
      } else if (ext === '.cs' || ext === '.gd') {
        for (const m of text.matchAll(new RegExp(`\\b(${CONST_NAMES.join('|')})\\s*(?::\\s*[A-Za-z_][\\w<>\\[\\]]*\\s*)?=\\s*([^;\\r\\n]+)`, 'g'))) {
          defs.push({ name: m[1], value: m[2].replace(/\/\/.*$/, '').trim().replace(/^"|"$/g, ''), file: f.rel });
        }
      } else if (ext === '.md') {
        for (const m of text.matchAll(new RegExp(`\\b(${CONST_NAMES.join('|')})\\s*=\\s*(\\d+)`, 'g'))) defs.push({ name: m[1], value: m[2], file: f.rel });
      }
    }
    const byName = new Map();
    for (const d of defs) { if (!byName.has(d.name)) byName.set(d.name, []); byName.get(d.name).push(d); }
    const conflicts = [];
    for (const [name, list] of byName) {
      const vals = [...new Set(list.map((d) => String(d.value).trim().toLowerCase()))];
      if (vals.length > 1) conflicts.push(`${name}: ${vals.join(' vs ')} @ ${[...new Set(list.map((d) => d.file))].join(',')}`);
    }
    let qaMismatch = '';
    const gcTrigger = qaTriggers && Array.isArray(qaTriggers.triggers) ? qaTriggers.triggers.find((t) => t && t.id === 'global-constants') : null;
    if (gcTrigger && Array.isArray(gcTrigger.constants_found_in_repo)) {
      const declared = [...gcTrigger.constants_found_in_repo].map(String).sort().join(',');
      const actual = [...byName.keys()].sort().join(',');
      if (declared !== actual) qaMismatch = `qa-triggers.constants_found_in_repo=[${declared}] 与实际定义=[${actual}] 不一致`;
    }
    if (conflicts.length) {
      gates.push(gate('G3', '常量一致性', 'FAIL', expr, `definitions=${defs.length} conflicts=${conflicts.length} [${conflicts.join('; ')}]`, '全局常量取值不一致'));
    } else if (qaMismatch) {
      gates.push(gate('G3', '常量一致性', 'FAIL', expr, `definitions=${defs.length} ${qaMismatch}`, '验收/qa-triggers 声明与代码实际不一致'));
    } else if (defs.length > 0) {
      gates.push(gate('G3', '常量一致性', 'PASS', expr, `definitions=${defs.length} names=${[...byName.keys()].join(',')} conflicts=0`));
    } else {
      const combat = readJson(path.join(root, 'shared', 'data', 'combat.json'));
      const designText = readText(path.join(root, 'docs', 'design', 'combat-loop.md')) || '';
      const dm = designText.match(/(\d+)\s*[×xX*]\s*(\d+)/);
      if (combat && combat.map && dm) {
        const cfg = `${combat.map.width}x${combat.map.height}`;
        const doc = `${dm[1]}x${dm[2]}`;
        if (cfg === doc) gates.push(gate('G3', '常量一致性', 'PASS', expr, `five_constants_defined=0; equivalent map.width×map.height config=${cfg} == design=${doc}; qa-triggers_declared=${gcTrigger && Array.isArray(gcTrigger.constants_found_in_repo) ? '[' + gcTrigger.constants_found_in_repo.join(',') + ']' : 'n/a'}`));
        else gates.push(gate('G3', '常量一致性', 'FAIL', expr, `equivalent map.width×map.height config=${cfg} != design=${doc}`, '配置与设计文档尺寸常量不一致'));
      } else {
        gates.push(gate('G3', '常量一致性', 'SKIP', expr, `five_constants_defined=0 equivalent_config_or_design_absent=${!combat || !dm}`, '未定义全局常量且无等价配置可比对'));
      }
    }
  }

  // ---------- G4 规则版本 ----------
  {
    const expr = 'rule_changed = changed ∩ rulePatterns(qa-triggers 除 rules-version 外的 patterns)；rule_changed≠∅ ⇒ rules_version > baseline(HEAD:version.json).rules_version；且交接声明 rules_version == version.json.rules_version';
    let patterns = ['scripts/core/**', 'proto/**', 'client/Core/**', 'shared/data/*.json', 'shared/data/*.schema.json'];
    if (qaTriggers && Array.isArray(qaTriggers.triggers)) {
      const pats = [];
      for (const t of qaTriggers.triggers) {
        if (!t || t.id === 'rules-version' || !Array.isArray(t.patterns)) continue;
        pats.push(...t.patterns);
      }
      if (pats.length) patterns = pats;
    }
    const ruleChanged = changed.filter((f) => patterns.some((p) => globToRegExp(p).test(normPath(f.path)))).map((f) => f.path);
    let baselineRv = null;
    let baselineSrc = 'HEAD:version.json 缺失';
    const headV = runGit(root, ['show', 'HEAD:version.json']);
    if (headV.ok) {
      try { const j = JSON.parse(headV.stdout); if (Number.isFinite(Number(j.rules_version))) { baselineRv = Number(j.rules_version); baselineSrc = 'HEAD:version.json'; } } catch { /* ignore */ }
    }
    if (baselineRv === null && opts.base) {
      const b = runGit(root, ['show', `${opts.base}:version.json`]);
      if (b.ok) { try { const j = JSON.parse(b.stdout); if (Number.isFinite(Number(j.rules_version))) { baselineRv = Number(j.rules_version); baselineSrc = `${opts.base}:version.json`; } } catch { /* ignore */ } }
    }
    const curRv = version && Number.isFinite(Number(version.rules_version)) ? Number(version.rules_version) : null;
    const declMatch = handoffText.match(/rules_version[：:]\s*(\d+)/);
    const declaredRv = declMatch ? Number(declMatch[1]) : null;
    let status = 'PASS';
    let reason = '';
    if (!version) { status = 'FAIL'; reason = 'version.json 缺失或无法解析'; }
    else if (curRv === null) { status = 'FAIL'; reason = 'version.json 缺少 rules_version'; }
    else if (ruleChanged.length > 0 && baselineRv === null) { status = 'FAIL'; reason = `规则相关文件已改动(${ruleChanged.slice(0, 4).join(',')}) 但基线无 version.json.rules_version，无法证明递增`; }
    else if (ruleChanged.length > 0 && curRv <= baselineRv) { status = 'FAIL'; reason = `规则相关文件已改动(${ruleChanged.slice(0, 4).join(',')}) 但 rules_version 未递增: baseline=${baselineRv} current=${curRv}`; }
    else if (ruleChanged.length === 0 && baselineRv !== null && curRv !== baselineRv) { status = 'FAIL'; reason = `rules_version 由 ${baselineRv} 变为 ${curRv} 但未检测到规则相关改动`; }
    else if (declaredRv !== null && curRv !== null && declaredRv !== curRv) { status = 'FAIL'; reason = `交接声明 rules_version=${declaredRv} 与 version.json=${curRv} 不一致`; }
    const ev = `rule_changed=${ruleChanged.length}${ruleChanged.length ? ' [' + ruleChanged.slice(0, 5).join(', ') + ']' : ''}; baseline=${baselineRv === null ? 'null' : baselineRv}(${baselineSrc}); current=${curRv === null ? 'null' : curRv}; declared_in_handoff=${declaredRv === null ? 'n/a' : declaredRv}; rule_patterns=${patterns.length}`;
    gates.push(gate('G4', '规则版本', status, expr, ev, reason));
  }

  // ---------- G5 QA 结论 ----------
  let qaReports = [];
  {
    const expr = '∃ qa-full-*.json: regression==pass ∨ (exit_code==0 ∧ failed==0 ∧ total>0)，且 output_ref 存在并含 regression= pass/exit_code: 0';
    let names = [];
    try { names = fs.readdirSync(evidenceDir).filter((n) => /^qa-full-.*\.json$/i.test(n)).sort(); } catch { /* ignore */ }
    const bad = [];
    for (const n of names) {
      const j = readJson(path.join(evidenceDir, n));
      if (!j || typeof j !== 'object') { bad.push(`${n}: 无法解析`); continue; }
      const outOk = j.output_ref && exists(path.resolve(root, j.output_ref)) && /regression\s*=\s*pass|exit_code\s*[:=]\s*0/i.test(readText(path.resolve(root, j.output_ref)) || '');
      const passOk = String(j.regression || '').toLowerCase() === 'pass' || (Number(j.exit_code) === 0 && Number(j.failed) === 0 && Number(j.total) > 0);
      qaReports.push({ name: n, j, outOk, passOk });
      if (!passOk) bad.push(`${n}: regression=${j.regression} exit=${j.exit_code} failed=${j.failed}`);
      if (!outOk) bad.push(`${n}: output_ref 缺失或证据不含 pass/exit_code`);
    }
    if (!names.length) gates.push(gate('G5', 'QA 结论', 'FAIL', expr, 'qa-full-*.json = 0', '未找到 QA 结论证据（docs/evidence/scheduler/qa-full-*.json）'));
    else if (bad.length) gates.push(gate('G5', 'QA 结论', 'FAIL', expr, `reports=${names.length} bad=[${bad.join('; ')}]`, 'QA 结论非通过或证据不齐'));
    else {
      const l = qaReports[qaReports.length - 1];
      gates.push(gate('G5', 'QA 结论', 'PASS', expr, `reports=${names.length} latest=${l.name} regression=${l.j.regression ?? 'n/a'} exit_code=${l.j.exit_code} failed=${l.j.failed} passed=${l.j.passed}/${l.j.total} output_ref=exists`));
    }
  }

  // ---------- G6 编号连续性 ----------
  {
    const expr = 'handoff 文件/README 索引/version.json 的 IT-### 集合 == {000..iteration_id}，无跳号无重号，next_iteration_id == iteration_id+1';
    const ids = [];
    const numOf = (s) => { const m = String(s || '').match(/^IT-(\d{3})$/); return m ? Number(m[1]) : null; };
    const cur = version ? numOf(version.iteration_id) : null;
    const next = version ? numOf(version.next_iteration_id) : null;
    const handoffNums = [];
    let handoffNames = [];
    try { handoffNames = fs.readdirSync(path.join(root, 'docs', 'handoff')).filter((n) => /^IT-\d{3}-[a-z0-9-]+\.md$/i.test(n)).sort(); } catch { /* ignore */ }
    for (const n of handoffNames) handoffNums.push(Number(n.slice(3, 6)));
    const readmeText = readText(path.join(root, 'docs', 'handoff', 'README.md')) || '';
    const readmeNums = [];
    for (const m of readmeText.matchAll(/^\|\s*(IT-\d{3})\s*\|/gm)) readmeNums.push(Number(m[1].slice(3)));
    const problems = [];
    if (cur === null || next === null) problems.push('version.json iteration_id/next_iteration_id 非法');
    else {
      if (next !== cur + 1) problems.push(`next_iteration_id 非 +1: ${version.iteration_id} -> ${version.next_iteration_id}`);
      const uniqH = [...new Set(handoffNums)].sort((a, b) => a - b);
      if (uniqH.length !== handoffNums.length) problems.push(`handoff 文件编号重复: [${handoffNums.join(',')}]`);
      const expected = Array.from({ length: cur + 1 }, (_, i) => i);
      const missing = expected.filter((n) => !uniqH.includes(n));
      const extra = uniqH.filter((n) => n > cur);
      if (missing.length) problems.push(`handoff 缺号: [${missing.join(',')}]`);
      if (extra.length) problems.push(`handoff 超出当前迭代号: [${extra.join(',')}]`);
      const uniqR = [...new Set(readmeNums)].sort((a, b) => a - b);
      if (uniqR.length !== readmeNums.length) problems.push(`README 索引编号重复: [${readmeNums.join(',')}]`);
      const rMissing = uniqH.filter((n) => !uniqR.includes(n));
      if (rMissing.length) problems.push(`README 索引缺号: [${rMissing.join(',')}]`);
      const hm = (version.handoff || '').split('/').pop().match(/^IT-(\d{3})-/);
      const hNum = hm ? Number(hm[1]) : null;
      if (hNum !== cur) problems.push(`version.handoff=${version.handoff} 与 iteration_id=${version.iteration_id} 不一致`);
    }
    const ev = `iteration=${version ? version.iteration_id : 'null'} next=${version ? version.next_iteration_id : 'null'} handoff_ids=[${handoffNums.join(',')}] readme_ids=[${readmeNums.join(',')}]`;
    if (problems.length) gates.push(gate('G6', '编号连续性', 'FAIL', expr, ev + ` problems=[${problems.join('; ')}]`, problems.join('; ')));
    else gates.push(gate('G6', '编号连续性', 'PASS', expr, ev + ' gaps=0 duplicates=0'));
  }

  // ---------- G7 验证债 ----------
  {
    const expr = '∀ debt∈{待 CI 验证,待人工看截图,未覆盖（待人工,验证债未清}: 命中项须位于设计文档 ### Open 或交接 §遗留与风险，或有豁免登记';
    const hits = [];
    const riskSec = handoffLines.length ? extractSection(handoffLines, /^##\s*(?:\d+[\.、]\s*)?遗留与风险/) : null;
    const riskText = riskSec ? riskSec.text : '';
    const exemption = /豁免/.test(contract.text + '\n' + handoffText) && /验证债|待 CI 验证|待人工看截图|未覆盖/.test(contract.text + '\n' + handoffText);
    const scan = (relPath, kind) => {
      const text = readText(path.join(root, relPath));
      if (text === null) return;
      const lines = text.split(/\r?\n/);
      const openSec = kind === 'design' ? extractSection(lines, /^###\s+Open\b/i) : null;
      lines.forEach((line, i) => {
        for (const marker of DEBT_MARKERS) {
          if (!line.includes(marker)) continue;
          if (/不适用|无需|无待|没有待|未涉及|不涉及/.test(line)) continue;
          let registered = exemption;
          if (kind === 'design' && openSec && i >= openSec.start && i <= openSec.end) registered = true;
          if (kind === 'handoff' && riskSec && i >= riskSec.start && i <= riskSec.end) registered = true;
          if (kind === 'design' && riskText.includes(marker)) registered = true;
          hits.push({ file: relPath, line: i + 1, marker, registered, text: line.trim().slice(0, 100) });
        }
      });
    };
    let designNames = [];
    try { designNames = fs.readdirSync(path.join(root, 'docs', 'design')).filter((n) => /\.md$/i.test(n)).sort(); } catch { /* ignore */ }
    for (const n of designNames) scan(`docs/design/${n}`, 'design');
    if (handoffRel) scan(handoffRel, 'handoff');
    const unreg = hits.filter((h) => !h.registered);
    const ev = `debt_hits=${hits.length} registered=${hits.length - unreg.length} unregistered=${unreg.length} exempt=${exemption ? 'yes' : 'no'}${unreg.length ? ' [' + unreg.slice(0, 4).map((h) => `${h.file}:${h.line}:${h.marker}`).join('; ') + ']' : ''}`;
    if (unreg.length) gates.push(gate('G7', '验证债', 'FAIL', expr, ev, `存在未登记的验证债 ${unreg.length} 处`));
    else gates.push(gate('G7', '验证债', 'PASS', expr, ev));
  }

  // ---------- G8 文档可读性 ----------
  {
    const expr = '交接: docs/handoff/IT-###-<kebab>.md ∧ ≤120 行 ∧ 六节齐全 ∧ 含新会话开工指令 ∧ README 索引登记；语雀设计文档缓存 .cache/yuque/*.md: workflow-doc-format v1.0 生命周期模板头 文档版本/状态/所属域/关联文档/最后更新/负责人（顺序固定）∧ 命名 <域>-kebab；仓库 docs/design/*.md: 头部含 状态/负责人/范围/版本 字段';
    const problems = [];
    if (!handoffRel || !handoffText) problems.push('交接文档缺失');
    else {
      const base = path.basename(handoffRel);
      if (!/^IT-\d{3}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$/.test(base)) problems.push(`交接命名不符: ${base}`);
      if (normPath(handoffRel).startsWith('docs/handoff/') === false) problems.push(`交接不在 docs/handoff/: ${handoffRel}`);
      const lineCount = handoffText.replace(/\r\n/g, '\n').split('\n').length - (handoffText.endsWith('\n') ? 1 : 0);
      if (lineCount > 120) problems.push(`交接行数 ${lineCount} > 120`);
      for (const sec of ['当前状态', '本版改了什么', '验证与证据', '遗留与风险', '下一步', '不要做']) {
        if (!new RegExp(`^##\\s*(?:\\d+[.、]\\s*)?${sec}`, 'm').test(handoffText)) problems.push(`缺章节: ${sec}`);
      }
      if (!/新会话开工指令/.test(handoffText)) problems.push('缺「新会话开工指令」');
      const readmeText = readText(path.join(root, 'docs', 'handoff', 'README.md')) || '';
      if (!readmeText.includes(toPosix(handoffRel))) problems.push(`README 索引未指向 ${handoffRel}`);
    }
    let designNames = [];
    try { designNames = fs.readdirSync(path.join(root, 'docs', 'design')).filter((n) => /\.md$/i.test(n)).sort(); } catch { /* ignore */ }
    const badDocs = [];
    for (const n of designNames) {
      const t = readText(path.join(root, 'docs', 'design', n)) || '';
      const head = t.split(/\r?\n/).slice(0, 16).join('\n');
      const missing = ['状态：', '负责人：', '范围：', '版本：'].filter((f) => !head.includes(f));
      if (!/^#\s+/.test(t)) missing.push('H1');
      if (missing.length) badDocs.push(`${n}(${missing.join('/')})`);
    }
    if (badDocs.length) problems.push(`仓库设计文档头字段缺失: ${badDocs.join(', ')}`);
    // .cache/yuque 设计文档缓存：按 workflow-doc-format v1.0 §5.1 生命周期型模板逐字段/顺序校验
    const DOMAINS = ['system', 'gameplay', 'combat', 'ui', 'art', 'numeric', 'level'];
    const LIFECYCLE_FIELDS = ['文档版本', '状态', '所属域', '关联文档', '最后更新', '负责人'];
    const LIFECYCLE_STATUSES = ['草稿', '评审中', '已完成', '已归档'];
    let yuqueNames = [];
    try { yuqueNames = fs.readdirSync(path.join(root, '.cache', 'yuque')).filter((n) => /\.md$/i.test(n) && !/\.bak\.md$/i.test(n) && !/^(wiki|workflow)-/i.test(n)).sort(); } catch { /* ignore */ }
    const yuqueDesign = [];
    const badYuque = [];
    for (const n of yuqueNames) {
      const raw = readText(path.join(root, '.cache', 'yuque', n));
      if (raw === null) continue;
      const body = raw.replace(/^\s*<!--[\s\S]*?-->\s*/, '');
      const lines = body.split(/\r?\n/);
      const fields = [];
      let inHead = false;
      for (const line of lines) {
        if (/^#\s+/.test(line)) { inHead = true; continue; }
        if (!inHead) continue;
        if (/^##\s+/.test(line)) break;
        const m = line.match(/^[-+]\s*(文档版本|状态|所属域|关联文档|最后更新|负责人)[：:]\s*(.*)$/);
        if (m) fields.push({ key: m[1], value: m[2].trim() });
      }
      if (!fields.some((f) => f.key === '所属域')) continue; // 非生命周期设计文档不纳入
      yuqueDesign.push(n);
      const slug = n.replace(/\.md$/i, '');
      const bad = [];
      if (!new RegExp(`^(?:${DOMAINS.join('|')})-[a-z0-9]+(?:-[a-z0-9]+)*$`).test(slug)) bad.push(`命名非<域>-kebab: ${slug}`);
      const keys = fields.map((f) => f.key);
      if (keys.join(',') !== LIFECYCLE_FIELDS.join(',')) bad.push(`字段顺序/齐全不符: [${keys.join(',')}]`);
      const val = (k) => (fields.find((f) => f.key === k) || {}).value || '';
      if (!val('文档版本')) bad.push('文档版本空');
      if (!LIFECYCLE_STATUSES.includes(val('状态'))) bad.push(`状态非法: ${val('状态')}`);
      if (!DOMAINS.includes(val('所属域'))) bad.push(`所属域非法: ${val('所属域')}`);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(val('最后更新'))) bad.push(`最后更新非 YYYY-MM-DD: ${val('最后更新')}`);
      if (!val('负责人')) bad.push('负责人空');
      if (bad.length) badYuque.push(`${n}(${bad.join('/')})`);
    }
    if (badYuque.length) problems.push(`语雀设计文档缓存头字段不符: ${badYuque.join(', ')}`);
    const lineCountNow = handoffText ? handoffText.replace(/\r\n/g, '\n').split('\n').length - (handoffText.endsWith('\n') ? 1 : 0) : 0;
    const ev = `handoff=${handoffRel || 'null'} lines=${lineCountNow} sections=6/6 open_cmd=${/新会话开工指令/.test(handoffText) ? 'yes' : 'no'} design_docs=${designNames.length - badDocs.length}/${designNames.length} yuque_design_docs=${yuqueDesign.length - badYuque.length}/${yuqueDesign.length}`;
    if (problems.length) gates.push(gate('G8', '文档可读性', 'FAIL', expr, ev + ` problems=[${problems.join('; ')}]`, problems.join('; ')));
    else gates.push(gate('G8', '文档可读性', 'PASS', expr, ev));
  }

  // ---------- G9 独立 Review 通过 ----------
  {
    const expr = '∀ task∈completed(遍历 docs/evidence/scheduler/run-*.json 且 verdict==pass 的 task_id): review-<task_id>.json 存在 ∧ verdict==PASS ∧ findings 无 Important/P0/P1 ∧ important_count==0 ∨ task∈gate-waivers.json G9 历史任务豁免(仅 legacy 任务 ID；新任务不可豁免)';
    const completedMap = new Map();
    let runNames = [];
    try { runNames = fs.readdirSync(evidenceDir).filter((n) => /^run-.*\.json$/i.test(n)).sort(); } catch { /* ignore */ }
    for (const n of runNames) {
      const j = readJson(path.join(evidenceDir, n));
      if (!j || typeof j !== 'object') continue;
      if (runVerdictOf(j) !== 'pass') continue;
      const tid = j.task_id || j.run_id || n.replace(/^run-|\.json$/gi, '');
      if (!tid) continue;
      const key = String(tid);
      if (!completedMap.has(key)) completedMap.set(key, n);
    }
    const completed = [...completedMap.entries()].map(([taskId, runFile]) => ({ taskId, runFile }));
    const waivers = loadG9Waivers(root);
    const missing = [];
    const important = [];
    const waived = [];
    for (const t of completed) {
      if (waivers.registered.has(t.taskId)) { waived.push(t.taskId); continue; }
      const rf = path.join(evidenceDir, `review-${t.taskId}.json`);
      const j = readJson(rf);
      if (!j || typeof j !== 'object') { missing.push(t.taskId); continue; }
      const verdict = String(j.verdict || '').trim().toUpperCase();
      const findings = Array.isArray(j.findings) ? j.findings : [];
      if (verdict !== 'PASS') important.push(`${t.taskId}(verdict=${verdict || 'empty'})`);
      else if (findings.some(findingIsImportant) || Number(j.important_count) > 0) important.push(`${t.taskId}(Important)`);
    }
    const reviewsOk = completed.length - waived.length - missing.length - important.length;
    const ev = `completed_tasks=${completed.length} reviews_ok=${reviewsOk} waived=${waived.length}${waived.length ? ' waived_ids=[' + waived.join(',') + ']' : ''} missing=[${missing.slice(0, 8).join(',')}] important=[${important.slice(0, 8).join(',')}] waiver_file=${waivers.found ? 'found' : 'absent'} waiver_invalid=${waivers.invalid.length}${waivers.invalid.length ? ' [' + waivers.invalid.slice(0, 4).join(', ') + ']' : ''}`;
    if (completed.length === 0) gates.push(gate('G9', '独立 Review 通过', 'FAIL', expr, ev, '未找到已完成任务（run-*.json verdict=pass）'));
    else if (missing.length || important.length) gates.push(gate('G9', '独立 Review 通过', 'FAIL', expr, ev, `Review 缺失 ${missing.length} 个 / Important 阻塞 ${important.length} 个`));
    else gates.push(gate('G9', '独立 Review 通过', 'PASS', expr, ev));
  }

  // ---------- G10 测试/QA 证据齐 ----------
  {
    const expr = 'QA 报告含 command+exit_code+output_ref(文件含关键输出/退出码)；verdicts-*.json 每条含 command+exit_code+observed+output_ref(文件存在)；交接 §验证与证据 含退出码与证据路径';
    const problems = [];
    let qaCount = 0;
    if (!qaReports.length) problems.push('无 qa-full 报告');
    for (const r of qaReports) {
      qaCount++;
      const j = r.j;
      if (!j.command || typeof j.command !== 'string') problems.push(`${r.name}: 缺 command`);
      if (!Number.isFinite(Number(j.exit_code))) problems.push(`${r.name}: 缺 exit_code`);
      if (!r.outOk) problems.push(`${r.name}: output_ref 缺失或证据不完整`);
    }
    let verdictFiles = [];
    try { verdictFiles = fs.readdirSync(evidenceDir).filter((n) => /^verdicts-.*\.json$/i.test(n) && !/selftest|broken/i.test(n)).sort(); } catch { /* ignore */ }
    let recCount = 0;
    let recOk = 0;
    for (const n of verdictFiles) {
      const j = readJson(path.join(evidenceDir, n));
      const arr = Array.isArray(j) ? j : (j && Array.isArray(j.verdicts) ? j.verdicts : null);
      if (!arr) { problems.push(`${n}: 非 verdict 数组`); continue; }
      for (const rec of arr) {
        if (!rec || typeof rec !== 'object') continue;
        recCount++;
        const errs = [];
        if (!rec.command || typeof rec.command !== 'string') errs.push('command');
        if (!Number.isFinite(Number(rec.exit_code))) errs.push('exit_code');
        if (!rec.observed || typeof rec.observed !== 'object') errs.push('observed');
        if (!rec.output_ref || !exists(path.resolve(root, rec.output_ref))) errs.push('output_ref');
        if (errs.length) problems.push(`${n}:${rec.ac_id || '?'} 缺 ${errs.join('/')}`);
        else recOk++;
      }
    }
    if (!verdictFiles.length) problems.push('无 verdicts-*.json');
    const sec3 = handoffLines.length ? extractSection(handoffLines, /^##\s*(?:\d+[\.、]\s*)?验证与证据/) : null;
    const sec3Text = sec3 ? sec3.text : '';
    const handoffTriple = /exit\s*\d|退出码/.test(sec3Text) && /docs\/evidence|\.delegations/.test(sec3Text);
    if (handoffText && !handoffTriple) problems.push('交接 §验证与证据 缺退出码/证据路径');
    const ev = `qa_reports=${qaCount} verdict_files=${verdictFiles.length} records=${recCount} triple_ok=${recOk}/${recCount} handoff_triple=${handoffTriple ? 'yes' : 'no'}`;
    if (problems.length) gates.push(gate('G10', '测试/QA 证据齐', 'FAIL', expr, ev + ` problems=[${problems.slice(0, 6).join('; ')}]`, problems.slice(0, 3).join('; ')));
    else gates.push(gate('G10', '测试/QA 证据齐', 'PASS', expr, ev));
  }

  // ---------- G11 改动契约闭集一致 ----------
  {
    const expr = 'contract 存在 ∧ changed ⊆ allowlist(out_of_scope=0) ∧ changed ∩ forbidden=∅ ∧ contract 含 AC-1 ∧ AC-1 有 pass 结论';
    if (!contract.found) gates.push(gate('G11', '改动契约闭集一致', 'FAIL', expr, `contract=${rel(root, contractPath)} 不存在`, '未找到改动契约'));
    else {
      const outOfScope = changed.filter((f) => !contract.allow.some((e) => matchAllow(e, f))).map((f) => f.path);
      const forbiddenTouched = changed.filter((f) => contract.forbidden.some((e) => matchForbidden(e, f))).map((f) => f.path);
      let acPass = false;
      let acFiles = [];
      try { acFiles = fs.readdirSync(evidenceDir).filter((n) => /^verdicts-.*\.json$/i.test(n) && !/selftest|broken/i.test(n)).sort(); } catch { /* ignore */ }
      for (const n of acFiles) {
        const j = readJson(path.join(evidenceDir, n));
        const arr = Array.isArray(j) ? j : (j && Array.isArray(j.verdicts) ? j.verdicts : []);
        for (const rec of arr) if (rec && rec.ac_id === 'AC-1' && String(rec.result || '').toLowerCase() === 'pass') acPass = true;
      }
      if (!acPass) {
        try {
          for (const n of fs.readdirSync(evidenceDir).filter((x) => /^AC-1(?:[.-].*)?\.txt$/i.test(x))) {
            if (/result:\s*pass/i.test(readText(path.join(evidenceDir, n)) || '')) acPass = true;
          }
        } catch { /* ignore */ }
      }
      const problems = [];
      if (!contract.hasAC1) problems.push('契约缺 AC-1');
      if (!acPass) problems.push('AC-1 无 pass 结论');
      if (outOfScope.length) problems.push(`清单外改动 ${outOfScope.length}: ${outOfScope.slice(0, 5).join(',')}`);
      if (forbiddenTouched.length) problems.push(`触及禁止改 ${forbiddenTouched.length}: ${forbiddenTouched.slice(0, 5).join(',')}`);
      const ev = `out_of_scope=${outOfScope.length} forbidden_touched=${forbiddenTouched.length} allowlist=${contract.allow.length} forbidden_list=${contract.forbidden.length} has_AC-1=${contract.hasAC1} ac1_pass=${acPass}`;
      if (problems.length) gates.push(gate('G11', '改动契约闭集一致', 'FAIL', expr, ev, problems.join('; ')));
      else gates.push(gate('G11', '改动契约闭集一致', 'PASS', expr, ev));
    }
  }

  // ---------- G12 版本 / 交接已更新 ----------
  {
    const expr = 'version.json 可解析且必需字段齐；handoff 存在且与 README 索引/设计文档 ### Iteration（docs/design/*.md 与 .cache/yuque/*.md 语雀缓存）的 IT-### 三处一致；.cache/loop/next.json 存在时字段合法且 next_stage 与交接「下一次应复制阶段」一致';
    const problems = [];
    if (!version) problems.push('version.json 缺失或非合法 JSON');
    else {
      for (const f of ['iteration_id', 'internal_version', 'next_iteration_id', 'rules_version', 'handoff', 'updated_at', 'next_action']) {
        if (version[f] === undefined || version[f] === null || version[f] === '') problems.push(`version.json 缺字段 ${f}`);
      }
      if (!handoffText) problems.push('交接文档不存在');
      const readmeText = readText(path.join(root, 'docs', 'handoff', 'README.md')) || '';
      const rowRe = new RegExp(`^\\|\\s*${version.iteration_id}\\s*\\|[^\\n]*${handoffRel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`, 'm');
      if (!rowRe.test(readmeText)) problems.push(`README 索引无 ${version.iteration_id} 行或路径不一致`);
      let designHit = false;
      let designSource = '';
      const designCandidates = [];
      try { for (const n of fs.readdirSync(path.join(root, 'docs', 'design')).filter((n) => /\.md$/i.test(n)).sort()) designCandidates.push({ rel: `docs/design/${n}`, full: path.join(root, 'docs', 'design', n) }); } catch { /* ignore */ }
      try { for (const n of fs.readdirSync(path.join(root, '.cache', 'yuque')).filter((n) => /\.md$/i.test(n) && !/\.bak\.md$/i.test(n)).sort()) designCandidates.push({ rel: `.cache/yuque/${n}`, full: path.join(root, '.cache', 'yuque', n) }); } catch { /* ignore */ }
      for (const c of designCandidates) {
        const t = readText(c.full) || '';
        const idx = t.indexOf('### Iteration');
        if (idx >= 0 && t.slice(idx).includes(version.iteration_id)) { designHit = true; designSource = c.rel; break; }
      }
      if (!designHit) problems.push(`设计文档 ### Iteration（docs/design 与 .cache/yuque）无 ${version.iteration_id} 条目`);
      const hId = path.basename(handoffRel).match(/^(IT-\d{3})-/);
      if (!hId || hId[1] !== version.iteration_id) problems.push(`handoff 文件名迭代号与 version.json 不一致`);
      const nextFile = path.join(root, '.cache', 'loop', 'next.json');
      let nextNote = 'absent';
      if (exists(nextFile)) {
        const nj = readJson(nextFile);
        if (!nj || typeof nj !== 'object') { problems.push('next.json 非合法 JSON'); nextNote = 'invalid'; }
        else {
          const validStage = /^(S[0-8]|R|X|none)$/;
          const st = String(nj.status || '');
          if (nj.schema !== 1) problems.push('next.json schema!=1');
          if (!/^IT-\d{3}$/.test(String(nj.iteration_id || ''))) problems.push('next.json iteration_id 非法');
          if (!validStage.test(String(nj.stage_done || '')) || nj.stage_done === 'none') problems.push('next.json stage_done 非法');
          if (!['continue', 'await_user', 'stop'].includes(st)) problems.push('next.json status 非法');
          if (!validStage.test(String(nj.next_stage || ''))) problems.push('next.json next_stage 非法');
          if (st === 'continue') {
            if (!nj.prompt_file || !exists(path.resolve(root, String(nj.prompt_file)))) problems.push('next.json continue 时 prompt_file 缺失');
          } else if (nj.prompt_file !== null) problems.push('next.json 非 continue 时 prompt_file 应为 null');
          if (st === 'await_user' && !nj.user_question) problems.push('next.json await_user 缺 user_question');
          if (st !== 'await_user' && nj.user_question !== null) problems.push('next.json 非 await_user 时 user_question 应为 null');
          if (!nj.updated_at || !/^\d{4}-\d{2}-\d{2}T/.test(String(nj.updated_at))) problems.push('next.json updated_at 非法');
          const stageDecl = handoffText.match(/下一次应复制阶段[：:]\s*(S[0-8]|R|X)/);
          if (stageDecl && nj.next_stage !== stageDecl[1]) problems.push(`next.json next_stage=${nj.next_stage} 与交接声明=${stageDecl[1]} 不一致`);
          nextNote = `consistent(status=${st},next_stage=${nj.next_stage})`;
        }
      }
      const ev = `version_ok=${!!version} iteration=${version.iteration_id} handoff=${handoffRel} readme_row=${new RegExp('^\\|\\s*' + version.iteration_id + '\\s*\\|', 'm').test(readmeText) ? 'yes' : 'no'} iteration_entry=${designHit ? 'yes(' + designSource + ')' : 'no'} next_json=${nextNote}`;
      if (problems.length) gates.push(gate('G12', '版本/交接已更新', 'FAIL', expr, ev + ` problems=[${problems.join('; ')}]`, problems.join('; ')));
      else gates.push(gate('G12', '版本/交接已更新', 'PASS', expr, ev));
    }
    if (problems.length && !version) gates.push(gate('G12', '版本/交接已更新', 'FAIL', expr, `problems=[${problems.join('; ')}]`, problems.join('; ')));
  }

  const summary = { pass: gates.filter((g) => g.status === 'PASS').length, fail: gates.filter((g) => g.status === 'FAIL').length, skip: gates.filter((g) => g.status === 'SKIP').length };
  const gateResult = summary.fail > 0 ? 'fail' : 'pass';
  return {
    schema: 'gate-recompute/v1',
    generated_at: new Date().toISOString(),
    root: toPosix(root),
    iteration_id: iterationId,
    contract: contract.found ? rel(root, contractPath) : null,
    contract_path_checked: toPosix(contractPath),
    gate: gateResult,
    exit_code: gateResult === 'pass' ? 0 : 1,
    summary,
    gates,
  };
}

export function renderText(report) {
  const lines = [];
  lines.push(`# gate-recompute ${report.iteration_id || '(no version.json)'} @ ${report.generated_at}`);
  lines.push(`root= ${report.root}`);
  lines.push(`contract= ${report.contract || '(not found: ' + report.contract_path_checked + ')'}`);
  for (const g of report.gates) {
    lines.push(`${g.id} ${g.status} ${g.name}`);
    lines.push(`  expr: ${g.expression}`);
    lines.push(`  evidence: ${g.evidence}`);
    if (g.reason) lines.push(`  reason: ${g.reason}`);
  }
  lines.push(`summary: pass=${report.summary.pass} fail=${report.summary.fail} skip=${report.summary.skip}`);
  lines.push(`gate= ${report.gate}`);
  return lines.join('\n') + '\n';
}

function parseArgs(argv) {
  const out = { root: DEFAULT_ROOT, contract: null, base: null, json: false, out: null, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') out.help = true;
    else if (a === '--json') out.json = true;
    else if (a === '--root') out.root = argv[++i];
    else if (a === '--contract') out.contract = argv[++i];
    else if (a === '--base') out.base = argv[++i];
    else if (a === '--out') out.out = argv[++i];
    else throw new Error(`未知参数: ${a}`);
  }
  return out;
}

const HELP = `gate-recompute.mjs — S7 收口门禁 G1–G12 自动重算（Node ESM，零依赖）

用法:
  node scripts/gate-recompute.mjs [--root <dir>] [--contract <file>] [--base <ref>] [--json] [--out <file>]

参数:
  --root <dir>       仓库根目录（默认：脚本所在 scripts/ 的上一级）
  --contract <file>  改动契约 Markdown（默认：<root>/.cache/iterations/<iteration_id>-contract.md）
                     契约需含「允许改动清单」（逐行反引号路径；支持 new: <path> / new-files-only: <dir> / 通配 *）、
                     「禁止改」、「影响面」（可选，列出消费方文件）、AC-1 验收条目
  --base <ref>       额外纳入 <ref>...HEAD 的已提交改动（默认只看工作区 git status --porcelain -uall）
  --json             输出 JSON 报告（schema gate-recompute/v1）
  --out <file>       将 JSON 报告写入文件（仍按默认文本输出，除非同时 --json）
  --help             显示本帮助

门禁判定（每项 PASS|FAIL|SKIP(原因)，任一 FAIL → gate= fail，退出码 1）:
  G1  改动文件清单      changed ⊆ contract.allowlist ∧ allowlist 非空
  G2  影响面覆盖        改动代码文件抽取符号 → 全仓检索消费方 ⊆ contract.影响面
  G3  常量一致性        COLS/ROWS/CELL_SIZE/MOVE_LIMIT/TILE_TYPES 跨代码/配置/AC 取值唯一；
                        无定义时核对等价 map.width×map.height（combat.json = docs/design/combat-loop.md）与 qa-triggers 声明
  G4  规则版本          rule_changed = changed ∩ qa-triggers(除 rules-version).patterns；
                        rule_changed≠∅ ⇒ rules_version > HEAD:version.json.rules_version；交接声明 == version.json.rules_version
  G5  QA 结论           qa-full-*.json: regression==pass 或 exit_code==0∧failed==0∧total>0，output_ref 存在且含通过证据
  G6  编号连续性        handoff 文件 / README 索引 / version.json 的 IT-### == {000..iteration_id}，无跳号重号，next=cur+1
  G7  验证债            待 CI 验证/待人工看截图/未覆盖（待人工/验证债未清 须登记于设计文档 ### Open 或交接 §遗留与风险，或有豁免
  G8  文档可读性        交接命名 IT-###-kebab.md、≤120 行、六节、含新会话开工指令、README 登记；
                        .cache/yuque 设计文档缓存按 workflow-doc-format v1.0 模板（文档版本/状态/所属域/关联文档/最后更新/负责人，顺序固定）与 <域>-kebab 命名；
                        仓库 docs/design/*.md 头部字段齐全
  G9  独立 Review 通过  遍历所有 run-*.json 且 verdict=pass 的 task_id：review-<task_id>.json 存在、verdict=PASS、无 Important/P0/P1；
                        或 task 已登记于 scheduler/spec/gate-waivers.json 的 G9 历史任务豁免（仅 legacy 任务 ID，新任务不可豁免）
  G10 测试/QA 证据齐    QA 报告与 verdicts-*.json 每条含 command+exit_code+observed+output_ref(文件存在)；交接 §3 含退出码与证据路径
  G11 改动契约闭集一致  out_of_scope=0、未触及禁止改、契约含 AC-1 且 AC-1 有 pass 结论
  G12 版本/交接已更新   version.json 必需字段齐；handoff/README/设计文档 ### Iteration（docs/design 与 .cache/yuque 缓存）三处一致；next.json 存在时合法且与收尾一致

退出码: 0 gate= pass；1 gate= fail；2 参数错误
`;

export function main(argv = process.argv.slice(2)) {
  let args;
  try { args = parseArgs(argv); } catch (e) { console.error(`[gate-recompute] ${e.message}`); return 2; }
  if (args.help) { process.stdout.write(HELP); return 0; }
  if (!args.root) { console.error('[gate-recompute] --root 需要目录'); return 2; }
  const report = computeGate({ root: args.root, contract: args.contract, base: args.base });
  if (args.out) {
    try {
      fs.mkdirSync(path.dirname(path.resolve(args.out)), { recursive: true });
      fs.writeFileSync(path.resolve(args.out), JSON.stringify(report, null, 2) + '\n', 'utf8');
    } catch (e) { console.error(`[gate-recompute] 写 --out 失败: ${e.message}`); return 2; }
  }
  if (args.json) process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  else process.stdout.write(renderText(report));
  return report.gate === 'pass' ? 0 : 1;
}

const invokedDirectly = process.argv[1] && path.resolve(process.argv[1]).toLowerCase() === fileURLToPath(import.meta.url).toLowerCase();
if (invokedDirectly) process.exitCode = main();
