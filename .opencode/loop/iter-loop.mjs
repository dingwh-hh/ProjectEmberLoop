#!/usr/bin/env node
// iter-loop.mjs — 自动迭代循环器（workflow-iteration-protocol v2.4 §12）
//
// 读取循环出口 <repo>/.cache/loop/next.json，按 status 决定：继续把 next-prompt.md
// 原样发给对应会话、等待用户拍板、或正常停止。Node ESM、零依赖（node 22+）。
//
// 子命令：
//   run [--dry-run] [--repo <path>] [--state <next.json>] [--max-prompts 60]
//       [--max-iterations 5] [--timeout-min 240] [--no-auto-approve]
//       [--api-url <url>] [--api-password <pw>] [--session <id>]
//       [--session-iteration <IT-###>] [--agent orchestrator]
//       [--max-rounds 60] [--max-minutes 480] [--max-tokens 5000000]
//       [--loop-state <state.json>] [--pause-file <path>]
//   attach [--timeout-min 240] [--repo <path>] [--api-url <url>] [--api-password <pw>]
//   status [--repo <path>] [--state <next.json>]
//   checkpoint create <IT-###> [--repo <path>]
//   checkpoint restore <IT-###> [--repo <path>]
//   checkpoint list [--repo <path>]

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import http from 'node:http';
import https from 'node:https';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_REPO = path.resolve(SCRIPT_DIR, '..', '..');
const DEFAULT_PROMPT_FILE = '.cache/loop/next-prompt.md';
const DEFAULT_AGENT = 'orchestrator';
const STAGES = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'R', 'X'];
const NEXT_STAGES = [...STAGES, 'none'];
const STATUSES = ['continue', 'await_user', 'stop'];
const ISO_TZ_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/;
const ITER_RE = /^IT-\d{3}$/;

const EXIT = { OK: 0, FAIL: 1, AWAIT_USER: 2, NEED_HUMAN: 3, LIMIT: 4 };

const STAGE_LABELS = {
  S0: '方向输入', S1: '调研', S2: '设计与需求', S3: '迭代规划', S4: '实现',
  S5: '独立评审', S6: '测试与验收', S7: '收口与门禁', S8: '交接与归档', R: '发布', X: '停机',
};
const LEVEL_LABELS = { L0: '小修', L1: '常规改动', L2: '大改（需预算与回退确认）' };

// --------------------------------------------------------------------------- //
// 基础工具
// --------------------------------------------------------------------------- //

function isObj(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function isoNow(d = new Date()) {
  const off = -d.getTimezoneOffset();
  const sign = off >= 0 ? '+' : '-';
  const abs = Math.abs(off);
  const p2 = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}T${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}${sign}${p2(Math.floor(abs / 60))}:${p2(abs % 60)}`;
}

function utcStamp(d = new Date()) {
  const p2 = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p2(d.getUTCMonth() + 1)}${p2(d.getUTCDate())}T${p2(d.getUTCHours())}${p2(d.getUTCMinutes())}${p2(d.getUTCSeconds())}Z`;
}

function sha256Hex(s) {
  return crypto.createHash('sha256').update(String(s), 'utf8').digest('hex');
}

function canonicalJson(value) {
  if (value === null || typeof value !== 'object') {
    const s = JSON.stringify(value);
    return s === undefined ? 'null' : s;
  }
  if (Array.isArray(value)) {
    return '[' + value.map((v) => (v === undefined ? 'null' : canonicalJson(v))).join(',') + ']';
  }
  const keys = Object.keys(value).filter((k) => value[k] !== undefined).sort();
  return '{' + keys.map((k) => JSON.stringify(k) + ':' + canonicalJson(value[k])).join(',') + '}';
}

function parseArgs(argv) {
  const positionals = [];
  const flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--') {
      positionals.push(...argv.slice(i + 1));
      break;
    }
    if (a.startsWith('--')) {
      let name = a.slice(2);
      let val;
      const eq = name.indexOf('=');
      if (eq >= 0) {
        val = name.slice(eq + 1);
        name = name.slice(0, eq);
      } else if (i + 1 < argv.length && !(argv[i + 1].startsWith('--') && argv[i + 1].length > 2)) {
        val = argv[i + 1];
        i++;
      } else {
        val = '';
      }
      flags[name] = val === undefined ? '' : val;
    } else {
      positionals.push(a);
    }
  }
  return { positionals, flags };
}

function hasFlag(flags, name) {
  return Object.prototype.hasOwnProperty.call(flags, name);
}

function strFlag(flags, name) {
  if (!hasFlag(flags, name)) return '';
  const v = flags[name];
  return v === undefined || v === null ? '' : String(v);
}

function intFlag(flags, name, def) {
  if (!hasFlag(flags, name)) return { ok: true, value: def };
  const raw = strFlag(flags, name).trim();
  if (!/^\d+$/.test(raw)) return { ok: false, error: `--${name} 需要非负整数，实际为 ${JSON.stringify(raw)}` };
  return { ok: true, value: parseInt(raw, 10) };
}

function summarize(s, n = 300) {
  const t = String(s ?? '').replace(/\s+/g, ' ').trim();
  return t.length > n ? `${t.slice(0, n)}…` : t;
}

function writeFileAtomic(file, text) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.tmp-${process.pid}`;
  try {
    fs.writeFileSync(tmp, text, 'utf8');
    try {
      fs.renameSync(tmp, file);
    } catch {
      fs.writeFileSync(file, text, 'utf8');
      try { fs.unlinkSync(tmp); } catch { /* ignore */ }
    }
  } catch (e) {
    try { fs.unlinkSync(tmp); } catch { /* ignore */ }
    throw e;
  }
}

function writeJsonAtomic(file, data) {
  writeFileAtomic(file, JSON.stringify(data, null, 2) + '\n');
}

function resolvePaths(flags) {
  const repo = path.resolve(strFlag(flags, 'repo') || DEFAULT_REPO);
  const loopDir = path.join(repo, '.cache', 'loop');
  const stateFile = strFlag(flags, 'state')
    ? path.resolve(repo, strFlag(flags, 'state'))
    : path.join(loopDir, 'next.json');
  const loopStateFile = strFlag(flags, 'loop-state')
    ? path.resolve(repo, strFlag(flags, 'loop-state'))
    : path.join(loopDir, 'state.json');
  const pauseFile = strFlag(flags, 'pause-file')
    ? path.resolve(repo, strFlag(flags, 'pause-file'))
    : path.join(loopDir, 'PAUSE');
  return { repo, loopDir, stateFile, loopStateFile, pauseFile };
}

function uniqueLogFile(loopDir, prefix = 'run') {
  const base = `${prefix}-${utcStamp()}`;
  let file = path.join(loopDir, `${base}.log`);
  let n = 2;
  while (fs.existsSync(file)) {
    file = path.join(loopDir, `${base}-${n}.log`);
    n++;
  }
  return file;
}

function createLogger(logFile) {
  let ready = false;
  const ensure = () => {
    if (ready) return;
    fs.mkdirSync(path.dirname(logFile), { recursive: true });
    ready = true;
  };
  const write = (msg, isErr = false, silent = false) => {
    const line = `[${isoNow()}] [iter-loop] ${msg}`;
    try {
      ensure();
      fs.appendFileSync(logFile, line + '\n', 'utf8');
    } catch { /* 日志写失败不阻塞主流程 */ }
    if (silent) return;
    if (isErr) console.error(line);
    else console.log(line);
  };
  return {
    file: logFile,
    info: (msg) => write(msg, false),
    error: (msg) => write(msg, true),
    fileOnly: (msg) => write(msg, false, true),
  };
}

// --------------------------------------------------------------------------- //
// 出口文件 next.json：读取与校验（schema 1，9 字段）
// --------------------------------------------------------------------------- //

// 写侧小错容错归一：非 continue 时 prompt_file、非 await_user 时 user_question 写了非 null 值
// （如误写路径）不再判整份出口无效，而是按 null 处理后继续，并返回 warning 供各路径提示。
function normalizeNextState(obj) {
  const warnings = [];
  if (!isObj(obj)) return { data: obj, warnings };
  const data = { ...obj };
  if (data.status !== 'continue' && data.prompt_file !== null && data.prompt_file !== undefined) {
    warnings.push(`next.json：status=${data.status} 时 prompt_file 应为 null（实际 ${JSON.stringify(data.prompt_file)}），已按 null 处理`);
    data.prompt_file = null;
  }
  if (data.status !== 'await_user' && data.user_question !== null && data.user_question !== undefined) {
    warnings.push(`next.json：status=${data.status} 时 user_question 应为 null（实际 ${JSON.stringify(data.user_question)}），已按 null 处理`);
    data.user_question = null;
  }
  return { data, warnings };
}

function validateNextState(obj) {
  const errors = [];
  if (!isObj(obj)) return ['next.json 必须是 JSON 对象'];
  if (obj.schema !== 1) errors.push(`schema 必须为 1（实际 ${JSON.stringify(obj.schema)}）`);
  if (typeof obj.updated_at !== 'string' || !ISO_TZ_RE.test(obj.updated_at)) {
    errors.push('updated_at 必须为带时区的 ISO8601 字符串');
  }
  if (typeof obj.iteration_id !== 'string' || !ITER_RE.test(obj.iteration_id)) {
    errors.push('iteration_id 必须形如 IT-###');
  }
  if (!STAGES.includes(obj.stage_done)) errors.push(`stage_done 非法（${JSON.stringify(obj.stage_done)}）`);
  if (!STATUSES.includes(obj.status)) errors.push(`status 非法（${JSON.stringify(obj.status)}）`);
  if (!NEXT_STAGES.includes(obj.next_stage)) errors.push(`next_stage 非法（${JSON.stringify(obj.next_stage)}）`);
  if (typeof obj.reason !== 'string') errors.push('reason 必须为字符串');
  if (obj.status === 'continue') {
    if (obj.prompt_file !== null && obj.prompt_file !== undefined && typeof obj.prompt_file !== 'string') {
      errors.push('prompt_file 必须为字符串或 null');
    } else if (typeof obj.prompt_file === 'string' && obj.prompt_file.trim() === '') {
      errors.push('prompt_file 不能为空字符串');
    }
  } else if (obj.prompt_file !== null && obj.prompt_file !== undefined) {
    errors.push('非 continue 时 prompt_file 必须为 null');
  }
  if (obj.status === 'await_user') {
    if (typeof obj.user_question !== 'string' || !obj.user_question.trim()) {
      errors.push('await_user 时 user_question 必填');
    }
  } else if (obj.user_question !== null && obj.user_question !== undefined) {
    errors.push('非 await_user 时 user_question 必须为 null');
  }
  return errors;
}

function readNextState(file) {
  if (!fs.existsSync(file)) return { ok: false, missing: true, error: `next.json 不存在: ${file}` };
  let raw;
  try {
    raw = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  } catch (e) {
    return { ok: false, error: `读取 next.json 失败: ${e.message}` };
  }
  let data;
  try {
    data = JSON.parse(raw);
  } catch (e) {
    return { ok: false, error: `next.json 不是合法 JSON: ${e.message}` };
  }
  const norm = normalizeNextState(data);
  const errors = validateNextState(norm.data);
  if (errors.length) return { ok: false, invalid: true, data, error: `next.json 字段无效: ${errors.join('; ')}` };
  return { ok: true, data: norm.data, raw, canonical: canonicalJson(norm.data), warnings: norm.warnings };
}

function resolvePromptFile(repo, promptFile) {
  const rel = typeof promptFile === 'string' && promptFile.trim() ? promptFile.trim() : DEFAULT_PROMPT_FILE;
  if (path.isAbsolute(rel)) return { ok: false, error: `prompt_file 必须是相对仓库根的路径: ${rel}` };
  const abs = path.resolve(repo, rel);
  const relCheck = path.relative(repo, abs);
  if (!relCheck || relCheck.startsWith('..') || path.isAbsolute(relCheck)) {
    return { ok: false, error: `prompt_file 越出仓库根: ${rel}` };
  }
  if (!fs.existsSync(abs) || !fs.statSync(abs).isFile()) {
    return { ok: false, error: `prompt_file 不存在: ${rel}` };
  }
  let content;
  try {
    content = fs.readFileSync(abs, 'utf8');
  } catch (e) {
    return { ok: false, error: `读取 prompt_file 失败: ${e.message}` };
  }
  return { ok: true, rel: rel.replace(/\\/g, '/'), abs, content };
}

// --------------------------------------------------------------------------- //
// 循环状态 state.json（可续跑 + 整轮预算计数）
// --------------------------------------------------------------------------- //

function defaultLoopState(repo) {
  return {
    schema: 1,
    repo,
    session_id: null,
    session_iteration_id: null,
    current_iteration_id: null,
    current_stage: null,
    prompts_sent: 0,
    rounds_used: 0,
    iterations_started: 0,
    iteration_ids: [],
    elapsed_ms: 0,
    tokens: { input: 0, output: 0, total: 0 },
    session_usage: {},
    paused: false,
    round_started_at: isoNow(),
    last_run_at: null,
    updated_at: null,
    inflight: null,
    history: [],
  };
}

function loadLoopState(file, repo) {
  if (!fs.existsSync(file)) return defaultLoopState(repo);
  const raw = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  let data;
  try {
    data = JSON.parse(raw);
  } catch (e) {
    throw new Error(`循环状态文件损坏（${file}）: ${e.message}`);
  }
  if (!isObj(data)) throw new Error(`循环状态文件不是 JSON 对象: ${file}`);
  const base = defaultLoopState(repo);
  const merged = { ...base, ...data };
  merged.tokens = { ...base.tokens, ...(isObj(data.tokens) ? data.tokens : {}) };
  merged.session_usage = isObj(data.session_usage) ? data.session_usage : {};
  merged.iteration_ids = Array.isArray(data.iteration_ids) ? data.iteration_ids.slice() : [];
  merged.history = Array.isArray(data.history) ? data.history.slice() : [];
  merged.iterations_started = merged.iteration_ids.length;
  if (!ISO_TZ_RE.test(String(merged.round_started_at || ''))) merged.round_started_at = isoNow();
  return merged;
}

function saveLoopState(file, state) {
  state.iterations_started = state.iteration_ids.length;
  state.updated_at = isoNow();
  if (state.history.length > 200) state.history = state.history.slice(-200);
  writeJsonAtomic(file, state);
}

// --------------------------------------------------------------------------- //
// 服务发现与 HTTP
// --------------------------------------------------------------------------- //

function readServiceFile() {
  const file = path.join(os.homedir(), '.local', 'state', 'opencode', 'service.json');
  if (!fs.existsSync(file)) return {};
  try {
    const d = JSON.parse(fs.readFileSync(file, 'utf8'));
    return isObj(d) ? d : {};
  } catch {
    return {};
  }
}

function resolveService(flags) {
  const fromFile = readServiceFile();
  const url = strFlag(flags, 'api-url') || process.env.OPENCODE_SERVICE_URL || (typeof fromFile.url === 'string' ? fromFile.url : '');
  const password = hasFlag(flags, 'api-password')
    ? strFlag(flags, 'api-password')
    : (process.env.OPENCODE_SERVICE_PASSWORD || (typeof fromFile.password === 'string' ? fromFile.password : ''));
  return { url: url ? url.replace(/\/+$/, '') : '', password };
}

function basicAuthHeader(password) {
  return 'Basic ' + Buffer.from(`opencode:${password || ''}`, 'utf8').toString('base64');
}

// 用 node:http / node:https 而非全局 fetch：后者（undici）默认 headersTimeout=300s，
// 会在长挂的 /wait 端点（会话空闲前不回响应头）上把等待误判为 UND_ERR_HEADERS_TIMEOUT。
// 这里除显式 timeoutMs 与外部 signal 外不设任何响应头/响应体超时。
function httpJson(service, method, urlPath, body, timeoutMs = 30000, signal) {
  return new Promise((resolve) => {
    let settled = false;
    let timer = null;
    let onAbort = null;
    const finish = (result) => {
      if (settled) return;
      settled = true;
      if (timer) clearTimeout(timer);
      if (signal && onAbort) signal.removeEventListener('abort', onAbort);
      resolve(result);
    };
    const finishErr = (e) => {
      const code = e && e.code ? e.code : '';
      const msg = e && e.message ? e.message : String(e);
      finish({ status: 0, ok: false, json: null, text: '', error: code ? `${code}: ${msg}` : msg });
    };
    let url;
    try {
      url = new URL(service.url + urlPath);
    } catch (e) {
      finishErr(e);
      return;
    }
    const isHttps = url.protocol === 'https:';
    const transport = isHttps ? https : http;
    const headers = {};
    if (service.password) headers.Authorization = basicAuthHeader(service.password);
    let payload = null;
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      payload = Buffer.from(JSON.stringify(body), 'utf8');
      headers['Content-Length'] = String(payload.length);
    }
    let req;
    try {
      req = transport.request({
        protocol: url.protocol,
        hostname: url.hostname,
        port: url.port || (isHttps ? 443 : 80),
        path: url.pathname + url.search,
        method,
        headers,
        agent: false,
      });
    } catch (e) {
      finishErr(e);
      return;
    }
    req.on('error', (e) => finishErr(e));
    req.on('response', (res) => {
      const chunks = [];
      res.on('data', (chunk) => chunks.push(chunk));
      res.on('error', (e) => finishErr(e));
      res.on('end', () => {
        const text = Buffer.concat(chunks).toString('utf8');
        let json = null;
        try { json = text ? JSON.parse(text) : null; } catch { /* 非 JSON 响应 */ }
        const status = res.statusCode || 0;
        finish({ status, ok: status >= 200 && status < 300, json, text, error: '' });
      });
    });
    if (timeoutMs && timeoutMs > 0) {
      timer = setTimeout(() => req.destroy(new Error('request timeout')), timeoutMs);
    }
    if (signal) {
      onAbort = () => {
        const r = signal.reason;
        req.destroy(r instanceof Error ? r : new Error(r && r.message ? r.message : 'aborted'));
      };
      if (signal.aborted) onAbort();
      else signal.addEventListener('abort', onAbort, { once: true });
    }
    if (payload) req.write(payload);
    req.end();
  });
}

// --------------------------------------------------------------------------- //
// SSE 事件流：form.created 硬闸门 / permission.asked 自动批准
// --------------------------------------------------------------------------- //

function normalizeEvent(raw) {
  if (!isObj(raw)) return null;
  if (typeof raw.type === 'string' && raw.type) {
    let data = raw.data;
    if (typeof data === 'string') {
      try { data = JSON.parse(data); } catch { /* keep raw */ }
    }
    return { type: raw.type, data: isObj(data) ? data : {} };
  }
  let data = raw.data;
  if (typeof data === 'string') {
    try { data = JSON.parse(data); } catch { /* keep raw */ }
  }
  if (isObj(data) && typeof data.type === 'string' && data.type) {
    return { type: data.type, data: isObj(data.data) ? data.data : {} };
  }
  if (typeof raw.event === 'string' && raw.event && raw.event !== 'message') {
    return { type: raw.event, data: isObj(data) ? data : {} };
  }
  return null;
}

class EventStream {
  constructor(service, onEvent, log) {
    this.service = service;
    this.onEvent = onEvent;
    this.log = log;
    this.connected = false;
    this.buffer = '';
    this.ctrl = new AbortController();
    this.done = null;
  }

  start() {
    this.done = (async () => {
      try {
        const headers = { Accept: 'text/event-stream' };
        if (this.service.password) headers.Authorization = basicAuthHeader(this.service.password);
        const res = await fetch(this.service.url + '/api/event', { headers, signal: this.ctrl.signal });
        if (!res.ok || !res.body) {
          this.log.error(`SSE /api/event 订阅失败 status=${res.status}（继续用 wait 端点等待完成）`);
          return;
        }
        this.connected = true;
        const reader = res.body.getReader();
        const dec = new TextDecoder();
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          this.buffer += dec.decode(value, { stream: true }).replace(/\r\n/g, '\n');
          let idx;
          while ((idx = this.buffer.indexOf('\n\n')) >= 0) {
            const chunk = this.buffer.slice(0, idx);
            this.buffer = this.buffer.slice(idx + 2);
            this.onChunk(chunk);
          }
        }
      } catch { /* stop() 主动 abort 或连接关闭 */ }
    })();
  }

  async waitReady(timeoutMs = 1500) {
    const deadline = Date.now() + timeoutMs;
    while (!this.connected && Date.now() < deadline) {
      await new Promise((r) => setTimeout(r, 25));
    }
    return this.connected;
  }

  onChunk(chunk) {
    const data = chunk
      .split('\n')
      .filter((l) => l.startsWith('data:'))
      .map((l) => l.slice(5).trim())
      .join('\n');
    if (!data) return;
    let raw;
    try { raw = JSON.parse(data); } catch { return; }
    const ev = normalizeEvent(raw);
    if (!ev) return;
    if (ev.type === 'server.connected') {
      this.connected = true;
      return;
    }
    try { this.onEvent(ev); } catch (e) { this.log.error(`事件处理失败 type=${ev.type}: ${e && e.message ? e.message : e}`); }
  }

  async stop() {
    try { this.ctrl.abort(); } catch { /* ignore */ }
    try { await this.done; } catch { /* ignore */ }
  }
}

function eventSessionId(ev) {
  const d = ev.data || {};
  if (ev.type === 'form.created') {
    if (isObj(d.form) && typeof d.form.sessionID === 'string') return d.form.sessionID;
    return typeof d.sessionID === 'string' ? d.sessionID : '';
  }
  return typeof d.sessionID === 'string' ? d.sessionID : '';
}

function sumUsage(messages) {
  let input = 0;
  let output = 0;
  let reasoning = 0;
  let cacheRead = 0;
  let cacheWrite = 0;
  for (const m of Array.isArray(messages) ? messages : []) {
    if (!isObj(m) || m.type !== 'assistant') continue;
    const t = isObj(m.tokens) ? m.tokens : null;
    if (t) {
      input += Number(t.input) || 0;
      output += Number(t.output) || 0;
      reasoning += Number(t.reasoning) || 0;
      const c = isObj(t.cache) ? t.cache : null;
      if (c) {
        cacheRead += Number(c.read) || 0;
        cacheWrite += Number(c.write) || 0;
      }
    }
  }
  const inTokens = input + cacheRead + cacheWrite;
  const outTokens = output + reasoning;
  return { input: inTokens, output: outTokens, total: inTokens + outTokens };
}

// --------------------------------------------------------------------------- //
// 后台子代理等待判定：/wait 在会话暂时空闲时立即返回，但派发了后台子代理的会话会在子代理
// 完成后自动继续；此时不能把这次 wait 当作提示词完成。
// --------------------------------------------------------------------------- //

// 后台子代理刚结束、会话处理后台结果前的缓冲间隔；也是空闲会话重复 wait 的间隔，避免空转
const BACKGROUND_SUBAGENT_RETRY_MS = 500;

// context 中所有 subagent 工具调用部件（{type:'tool', name:'subagent', state:{status,...}}）
function subagentToolParts(messages) {
  const out = [];
  for (const m of Array.isArray(messages) ? messages : []) {
    if (!isObj(m) || !Array.isArray(m.content)) continue;
    for (const part of m.content) {
      if (isObj(part) && part.type === 'tool' && part.name === 'subagent') out.push(part);
    }
  }
  return out;
}

function hasRunningSubagentTool(messages) {
  return subagentToolParts(messages).some((p) => isObj(p.state) && p.state.status === 'running');
}

// 后台子代理：工具调用本身立即 completed（在后台运行），state.metadata 记录子会话 id；
// metadata.status 是派发时的快照、子代理结束后不会回写，所以是否仍在运行只能问服务端当前任务列表。
function hasBackgroundSubagentDispatch(messages) {
  return subagentToolParts(messages).some((p) => {
    const st = isObj(p.state) ? p.state : {};
    const meta = isObj(st.metadata) ? st.metadata : null;
    return st.status === 'completed' && !!meta && meta.status === 'running' && typeof meta.sessionID === 'string' && !!meta.sessionID;
  });
}

async function hasPendingBackgroundSubagents({ service, sessionId, messages, logErr }) {
  if (hasRunningSubagentTool(messages)) return true;
  if (!hasBackgroundSubagentDispatch(messages)) return false;
  const r = await httpJson(service, 'GET', `/api/experimental/job?sessionID=${encodeURIComponent(sessionId)}&status=running`, undefined, 15000);
  if (r.status === 200 && isObj(r.json) && Array.isArray(r.json.data)) {
    return r.json.data.some((j) => isObj(j) && j.kind === 'subagent' && j.status === 'running' && (typeof j.sessionID !== 'string' || j.sessionID === sessionId));
  }
  logErr(`查询后台子代理任务失败 status=${r.status} ${summarize(r.error || r.text, 160)}（按无运行中子代理处理）`);
  return false;
}

// 查询会话当前待答表单（GET /api/session/<id>/form）：SSE 只推挂上之后的事件，
// attach 晚挂上或 SSE 漏事件时靠主动查询补回 form.created。返回表单数组；失败返回 null（不让流程失败）。
function makeFormWarnOnce(logErr) {
  let lastKey = null;
  return (key) => {
    if (key === lastKey) return;
    lastKey = key;
    logErr(`查询待答表单失败 ${key}（按无待答表单继续等待）`);
  };
}

async function fetchPendingForms(service, sessionId, timeoutMs = 5000, warnOnce) {
  const r = await httpJson(service, 'GET', `/api/session/${encodeURIComponent(sessionId)}/form`, undefined, timeoutMs);
  if (r.status === 200 && isObj(r.json) && Array.isArray(r.json.data)) {
    return r.json.data.map((x) => (isObj(x) && isObj(x.form) ? x.form : x));
  }
  if (warnOnce) {
    warnOnce(r.status === 0 ? `status=0 ${r.error}` : `status=${r.status} ${summarize(r.error || r.text, 160)}`);
  }
  return null;
}

async function sendPromptAndWait({ service, sessionId, promptText, timeoutMs, autoApprove, log, logErr }) {
  let resolveHard;
  const hardPromise = new Promise((res) => { resolveHard = res; });
  const pendingReplies = new Set();
  let settled = false;
  const settle = (v) => { if (!settled) { settled = true; resolveHard(v); } };
  const warnFormOnce = makeFormWarnOnce(logErr);
  let formPollTimer = null;
  let formPollInFlight = false;

  const onEvent = (ev) => {
    const sid = eventSessionId(ev);
    if (sid && sid !== sessionId) return;
    const d = ev.data || {};
    if (ev.type === 'form.created') {
      const form = isObj(d.form) ? d.form : d;
      log.info(`form.created session=${sessionId} form=${form.id || ''} title=${form.title || ''}（不代答，需人工）`);
      settle({ kind: 'form', form, sessionId });
      return;
    }
    if (ev.type === 'permission.asked') {
      const requestId = d.id || d.requestID || '';
      const action = d.action || '';
      const resources = Array.isArray(d.resources) ? d.resources.join(', ') : '';
      if (!autoApprove) {
        log.info(`permission.asked session=${sessionId} id=${requestId} action=${action} resources=[${resources}]；--no-auto-approve 不自动批准，需人工`);
        settle({ kind: 'permission', requestId, action, resources, sessionId });
        return;
      }
      log.info(`permission.asked session=${sessionId} id=${requestId} action=${action} resources=[${resources}] -> 回复 once`);
      const p = httpJson(service, 'POST', `/api/session/${sessionId}/permission/${encodeURIComponent(requestId)}/reply`, { decision: 'once' }, 15000)
        .then((r) => {
          if (r.status >= 200 && r.status < 300) log.info(`permission.reply id=${requestId} decision=once status=${r.status}`);
          else logErr(`permission.reply id=${requestId} decision=once 失败 status=${r.status} ${summarize(r.error || r.text, 160)}`);
        });
      pendingReplies.add(p);
      p.finally(() => pendingReplies.delete(p));
    }
  };

  const stream = new EventStream(service, onEvent, log);
  stream.start();
  await stream.waitReady(1500);

  // 投递前先查该会话是否已有待答表单（上一轮遗留 / SSE 晚挂上漏掉的 form.created）
  const pendingBeforeSend = await fetchPendingForms(service, sessionId, 5000, warnFormOnce);
  if (Array.isArray(pendingBeforeSend) && pendingBeforeSend.length > 0) {
    const form = pendingBeforeSend[0];
    log.info(`form.created session=${sessionId} form=${form.id || ''} title=${form.title || ''}（投递前补查，不代答，需人工）`);
    settle({ kind: 'form', form, sessionId });
  }
  if (settled) {
    const w = await hardPromise;
    await stream.stop();
    return { ok: false, gate: w.kind, ...w };
  }

  const sent = await httpJson(service, 'POST', `/api/session/${encodeURIComponent(sessionId)}/prompt`, { text: promptText, delivery: 'queue' }, 30000);
  if (!(sent.status >= 200 && sent.status < 300)) {
    await stream.stop();
    if (sent.status === 0) return { ok: false, error: `连接 opencode 服务失败（${service.url}）：${sent.error}` };
    return { ok: false, error: `prompt 投递失败 status=${sent.status} ${summarize(sent.error || sent.text, 200)}` };
  }

  const t0 = Date.now();
  const waitCtrl = new AbortController();
  let timeoutHit = false;
  const timeoutPromise = new Promise((res) => {
    waitCtrl.signal.addEventListener('abort', () => res({ kind: timeoutHit ? 'timeout' : 'aborted' }), { once: true });
  });
  const timer = setTimeout(() => { timeoutHit = true; waitCtrl.abort(new Error('prompt timeout')); }, timeoutMs);
  // 等待间隔与硬闸门/超时竞速：后台子代理等待期间收到 form/permission 或超时仍能及时响应
  const sleepOrRace = (ms) => new Promise((res) => {
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(sleeper);
      res();
    };
    const sleeper = setTimeout(finish, ms);
    hardPromise.then(finish);
    timeoutPromise.then(finish);
  });

  let usage = { input: 0, output: 0, total: 0 };
  let pendingSeen = false;
  let settleCheck = false;

  // 等待期间定期补查待答表单：SSE 漏推 form.created 时也能及时停下来交给人工
  formPollTimer = setInterval(async () => {
    if (settled || formPollInFlight) return;
    formPollInFlight = true;
    try {
      const forms = await fetchPendingForms(service, sessionId, 5000, warnFormOnce);
      if (settled) return;
      if (Array.isArray(forms) && forms.length > 0) {
        const form = forms[0];
        log.info(`form.created session=${sessionId} form=${form.id || ''} title=${form.title || ''}（等待期间补查，不代答，需人工）`);
        settle({ kind: 'form', form, sessionId });
      }
    } finally {
      formPollInFlight = false;
    }
  }, 3000);

  for (;;) {
    const waitPromise = httpJson(service, 'POST', `/api/experimental/session/${encodeURIComponent(sessionId)}/wait`, {}, timeoutMs + 5000, waitCtrl.signal)
      .then((r) => ({ kind: 'wait', r }));

    const winner = await Promise.race([hardPromise, waitPromise, timeoutPromise]);

    if (winner.kind === 'form' || winner.kind === 'permission') {
      clearTimeout(timer);
      clearInterval(formPollTimer);
      waitCtrl.abort(new Error('hard gate'));
      await stream.stop();
      return { ok: false, gate: winner.kind, ...winner };
    }
    if (winner.kind === 'timeout' || winner.kind === 'aborted') {
      clearTimeout(timer);
      clearInterval(formPollTimer);
      waitCtrl.abort(new Error('timeout'));
      const intr = await httpJson(service, 'POST', `/api/session/${encodeURIComponent(sessionId)}/interrupt`, { resume: false }, 10000);
      await stream.stop();
      return { ok: false, timeout: true, error: `等待超时（${Math.round(timeoutMs / 60000)} 分钟）；interrupt status=${intr.status}` };
    }

    const r = winner.r;
    if (!(r.status >= 200 && r.status < 300)) {
      clearTimeout(timer);
      clearInterval(formPollTimer);
      await stream.stop();
      if (r.status === 0) return { ok: false, error: `等待会话失败（连接中断）：${r.error}` };
      return { ok: false, error: `wait 未正常结束 status=${r.status} ${summarize(r.error || r.text, 160)}` };
    }

    // 读会话 context：用于 token 统计，也用于判断是否还有运行中的 subagent（含后台子代理）
    let ctxMessages = null;
    const ctx = await httpJson(service, 'GET', `/api/session/${encodeURIComponent(sessionId)}/context`, undefined, 30000);
    if (ctx.status === 200 && isObj(ctx.json) && Array.isArray(ctx.json.data)) {
      ctxMessages = ctx.json.data;
      usage = sumUsage(ctx.json.data);
    } else {
      logErr(`读取会话 context 失败 status=${ctx.status} ${summarize(ctx.error || ctx.text, 160)}（token 计为 0）`);
    }

    // /wait 返回只表示会话此刻空闲；若仍有运行中的 subagent，会话稍后会因后台结果自动继续，
    // 必须继续 wait，不能立即当作提示词完成（否则 next.json 尚未更新，会被误判为未更新）。
    const pending = ctxMessages ? await hasPendingBackgroundSubagents({ service, sessionId, messages: ctxMessages, logErr }) : false;
    if (pending) {
      // 只在进入后台等待状态时记一次（状态变化时再记），避免每 500ms 刷屏淹没看板「最近动态」
      if (!pendingSeen) log.info(`仍有运行中的后台子代理，继续等待 session=${sessionId}`);
      pendingSeen = true;
      settleCheck = false;
      await sleepOrRace(BACKGROUND_SUBAGENT_RETRY_MS);
      continue;
    }
    if (settleCheck) break;
    if (pendingSeen) {
      // 后台子代理刚结束：服务端把 <background-result> 注入会话并恢复执行需要一点时间，
      // 稍等后再 wait 一次（会话已被拉起时会阻塞到再次空闲），确认没有新的后台任务才结束。
      pendingSeen = false;
      settleCheck = true;
      log.info(`后台子代理已结束，等待会话处理后台结果 session=${sessionId}`);
      await sleepOrRace(BACKGROUND_SUBAGENT_RETRY_MS);
      continue;
    }
    break;
  }

  clearTimeout(timer);
  clearInterval(formPollTimer);
  await Promise.allSettled([...pendingReplies]);
  await stream.stop();
  return { ok: true, usage, elapsed_ms: Date.now() - t0 };
}

// --------------------------------------------------------------------------- //
// 人工决策通道：待拍板文件 / 选择题 / 选择后续跑 / 设计闸门（方案 §4.4、§4.4.1）
// --------------------------------------------------------------------------- //

const DECISION_SCHEMA_FIELDS = ['id', 'created_at', 'stage', 'iteration_id', 'question', 'context', 'options', 'status', 'chosen'];
// 措辞硬校验：题面 / 选项 / 说明不得出现内部代号
const INTERNAL_CODE_RULES = [
  { re: /\bS[0-8]\b/, name: '阶段代号（S0–S8）', kind: '内部代号' },
  { re: /\bAC-/, name: '验收条目代号（AC-）', kind: '内部代号' },
  { re: /\bIT-\d{3}\b/, name: '迭代号（IT-###）', kind: '内部代号' },
  { re: /\bL[0-2]\b/, name: '改动档位代号（L0–L2）', kind: '内部代号' },
  { re: /flow-check/i, name: 'flow-check', kind: '内部代号' },
  { re: /\bverdicts?\b/i, name: 'verdict', kind: '内部代号' },
  { re: /next\.json/i, name: 'next.json', kind: '内部代号' },
  { re: /\bschema\b/i, name: 'schema', kind: '内部代号' },
];
// 措辞硬校验：技术细节禁用（给用户拍板的题必须写成老板汇报式白话）
const FILE_EXT_SRC = 'mjs|cjs|js|ts|tsx|json|jsonl|md|py|cs|gd|tscn|gdshader|png|jpg|jpeg|txt|sh|ps1|ya?ml|toml|ini|cfg|html|css';
const TECH_DETAIL_RULES = [
  { re: /\d+\s*(?:px|pt|像素)/i, name: '像素/单位数值', kind: '技术细节' },
  { re: /\d+\s*行|行数(?![值据])/, name: '代码行数', kind: '技术细节' },
  { re: /(?:[A-Za-z0-9_.-]+[\\/])*[A-Za-z0-9_-]+\.(?:mjs|cjs|js|ts|tsx|json|jsonl|md|py|cs|gd|tscn|gdshader|png|jpg|jpeg|txt|sh|ps1|ya?ml|toml|ini|cfg|html|css):\d+/i, name: '文件与行号', kind: '技术细节' },
  { re: /(?:[A-Za-z0-9_.-]+[\\/])+[A-Za-z0-9_.-]+:\d+/, name: '文件与行号', kind: '技术细节' },
  { re: /(?:^|[\s「『（("'：:，,])(?:refs|\.cache|\.delegations|scripts|scheduler|client|docs)\//, name: '文件路径', kind: '技术细节' },
  { re: new RegExp(`(?:[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+\\.(?:${FILE_EXT_SRC})\\b`, 'i'), name: '文件路径', kind: '技术细节' },
  { re: new RegExp(`\\b[A-Za-z0-9_-]+\\.(?:${FILE_EXT_SRC})\\b`, 'i'), name: '文件名', kind: '技术细节' },
  { re: /(?:^|[\s「『（("'：:，,])\/[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)+/, name: '文件路径', kind: '技术细节' },
  { re: /(?:^|[\s「『（("'：:，,])--[a-z][a-z0-9-]*/i, name: '命令行参数', kind: '技术细节' },
  { re: /\{[^{}\n]*["'][^{}\n]*:\s*[^{}\n]*\}/, name: 'JSON/配置片段', kind: '技术细节' },
  { re: /\b[A-Za-z_][A-Za-z0-9_]*\s*\(\)/, name: '函数调用', kind: '技术细节' },
  { re: /\b[a-z][a-z0-9]*_[a-z0-9_]+\b/, name: '代码标识符（snake_case）', kind: '技术细节' },
  { re: /\b[a-z][a-z0-9]*[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b/, name: '代码标识符（camelCase）', kind: '技术细节' },
  { re: /\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b/, name: '代码标识符（PascalCase）', kind: '技术细节' },
];
const WORDING_REWRITE_HINT = '请改用老板汇报式白话：① 问题是什么（发生了什么、影响什么）② 你要决定什么 ③ 各选项的风险与代价；不要出现像素/行数/文件路径/函数名/字段名/命令参数等技术细节。';
// 设计闸门：涉及玩法 / 数值 / UI 交互 / 美术规格
const GAMEPLAY_KEYWORDS = /玩法|战斗|技能|关卡|任务|敌人|道具|装备|掉落|数值|平衡|概率|公式|伤害|血量|属性|收益|消耗|界面|交互|按钮|布局|弹窗|菜单|手势|手感|HUD|\bUI\b|美术|贴图|立绘|模型|动画|特效|视觉|配色|风格|画风|场景|音效|音乐/i;

function stageLabel(code) {
  return STAGE_LABELS[code] || '未知阶段';
}

function pendingPaths(repo) {
  const dir = path.join(repo, '.cache', 'loop', 'decisions');
  return {
    dir,
    json: path.join(dir, 'pending.json'),
    md: path.join(dir, 'pending.md'),
    history: path.join(dir, 'history.jsonl'),
  };
}

function designBoardPaths(repo) {
  const dir = path.join(repo, '.cache', 'design-board');
  return { dir };
}

function newDecisionId(d = new Date()) {
  const p2 = (n) => String(n).padStart(2, '0');
  return `D-${d.getFullYear()}${p2(d.getMonth() + 1)}${p2(d.getDate())}-${p2(d.getHours())}${p2(d.getMinutes())}${p2(d.getSeconds())}`;
}

function readPendingDecision(repo) {
  const paths = pendingPaths(repo);
  if (!fs.existsSync(paths.json)) return { exists: false, ok: true, data: null, paths };
  let raw;
  try { raw = fs.readFileSync(paths.json, 'utf8').replace(/^\uFEFF/, ''); } catch (e) { return { exists: true, ok: false, error: `读取 pending.json 失败: ${e.message}`, paths }; }
  let data;
  try { data = JSON.parse(raw); } catch (e) { return { exists: true, ok: false, error: `pending.json 不是合法 JSON: ${e.message}`, paths }; }
  if (Array.isArray(data)) data = data.find((d) => isObj(d) && d.status === 'pending') || data.find(isObj) || null;
  else if (isObj(data)) {
    for (const key of ['items', 'pending', 'decisions']) {
      if (Array.isArray(data[key])) {
        const arr = data[key];
        data = arr.find((d) => isObj(d) && d.status === 'pending') || arr.find(isObj) || null;
        break;
      }
    }
  }
  if (!isObj(data)) return { exists: true, ok: false, error: 'pending.json 不是 JSON 对象', paths };
  return { exists: true, ok: true, data, paths };
}

function findWordingViolations(field, text) {
  const out = [];
  if (typeof text !== 'string' || !text) return out;
  for (const rule of INTERNAL_CODE_RULES) {
    const m = text.match(rule.re);
    if (m) out.push({ field, match: m[0], name: rule.name, kind: rule.kind });
  }
  for (const rule of TECH_DETAIL_RULES) {
    const m = text.match(rule.re);
    if (m) out.push({ field, match: m[0], name: rule.name, kind: rule.kind });
  }
  return out;
}

function validateDecisionWording(decision, extra = []) {
  const v = [];
  v.push(...findWordingViolations('题面', decision.question));
  v.push(...findWordingViolations('背景说明', decision.context));
  for (const o of Array.isArray(decision.options) ? decision.options : []) {
    v.push(...findWordingViolations(`选项「${o.label}」`, o.label));
    v.push(...findWordingViolations(`选项「${o.label}」的说明`, o.description));
  }
  for (const [field, text] of extra) v.push(...findWordingViolations(field, text));
  return v;
}

function formatWordingViolations(v) {
  return v.map((x) => `${x.field} 出现${x.kind || '内部代号'} ${JSON.stringify(x.match)}（${x.name}）`).join('；');
}

// 自动生成的待拍板文件（form.created / await_user）：把内部代号改写成直白说法，确保不流入 pending.json / pending.md / 终端输出
const INTERNAL_CODE_REPLACERS = [
  { re: /\bS[0-8]\b/g, to: (m) => stageLabel(m) },
  { re: /\bAC-[A-Za-z0-9-]*/g, to: () => '验收条目' },
  { re: /\bIT-\d{3}\b/g, to: () => '本次迭代' },
  { re: /\bL[0-2]\b/g, to: (m) => ({ L0: '小修', L1: '常规改动', L2: '大改' }[m] || '改动') },
  { re: /flow-check/gi, to: () => '流程检查' },
  { re: /\bverdicts?\b/gi, to: () => '判定结果' },
  { re: /next\.json/gi, to: () => '循环出口文件' },
  { re: /\bschema\b/gi, to: () => '字段格式' },
];

const TECH_DETAIL_REPLACERS = [
  { re: /\.?\/?[A-Za-z0-9_.-]+(?:\/[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]+/g, to: () => '相关文件' },
  { re: /\.?[A-Za-z0-9_-]+\.(?:mjs|cjs|js|ts|tsx|json|jsonl|md|py|cs|gd|tscn|gdshader|png|jpg|jpeg|txt|sh|ps1|ya?ml|toml|ini|cfg|html|css)\b/gi, to: () => '相关文件' },
  { re: /(?:[A-Za-z0-9_.-]+[\\/])*[A-Za-z0-9_-]+\.(?:mjs|cjs|js|ts|tsx|json|jsonl|md|py|cs|gd|tscn|gdshader|png|jpg|jpeg|txt|sh|ps1|ya?ml|toml|ini|cfg|html|css):\d+/gi, to: () => '相关位置' },
  { re: /(?:[A-Za-z0-9_.-]+[\\/])+[A-Za-z0-9_.-]+:\d+/g, to: () => '相关位置' },
  { re: /(^|[\s「『（("'：:，,])(?:refs|\.cache|\.delegations|scripts|scheduler|client|docs)\/[^\s，。；、）)]*/gi, to: (m, p1) => `${p1}相关文件` },
  { re: /(^|[\s「『（("'：:，,])--[a-z][a-z0-9-]*/gi, to: (m, p1) => `${p1}相关命令参数` },
  { re: /\{[^{}\n]*["'][^{}\n]*:\s*[^{}\n]*\}/g, to: () => '相关配置' },
  { re: /\b[A-Za-z_][A-Za-z0-9_]*\s*\(\)/g, to: () => '相关功能' },
  { re: /\d+\s*(?:px|pt|像素)/gi, to: () => '（具体数值见执行记录）' },
  { re: /\d+\s*行/g, to: () => '一批代码改动（具体数字见执行记录）' },
  { re: /行数(?![值据])/g, to: () => '改动规模' },
  { re: /\b[a-z][a-z0-9]*_[a-z0-9_]+\b/g, to: () => '相关设置' },
  { re: /\b[a-z][a-z0-9]*[A-Z][a-z0-9]+[A-Z][A-Za-z0-9]*\b/g, to: () => '相关设置' },
  { re: /\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b/g, to: () => '相关设置' },
];

function sanitizeWording(text) {
  let s = String(text ?? '');
  for (const r of INTERNAL_CODE_REPLACERS) s = s.replace(r.re, r.to);
  for (const r of TECH_DETAIL_REPLACERS) s = s.replace(r.re, r.to);
  return s;
}

function sanitizeDecisionWording(decision) {
  decision.question = sanitizeWording(decision.question);
  decision.context = sanitizeWording(decision.context);
  for (const o of Array.isArray(decision.options) ? decision.options : []) {
    o.label = sanitizeWording(o.label);
    o.description = sanitizeWording(o.description);
  }
  return decision;
}

function buildOption(label, desc, cost, recommended) {
  const l = String(label ?? '').trim();
  const d = String(desc ?? '').trim() || `选择「${l}」`;
  const c = String(cost ?? '').trim();
  let description = d;
  if (c) description = `${d}；代价：${c}`;
  else if (!/代价/.test(d)) description = `${d}；代价：占用一轮推进时间，选择后循环会自动继续`;
  return { label: l, description, recommended: Boolean(recommended) };
}

function renderQuestionBlock(decision, reason) {
  const lines = [];
  lines.push('----- QUESTION BEGIN -----');
  lines.push('[iter-loop] 可直接交给 question 工具（1 题；每题 2–3 个选项，首项为推荐项并附风险与代价）：');
  lines.push(`问题是什么：${decision.question}`);
  if (decision.context) lines.push(`你要决定什么：${decision.context}`);
  lines.push('选项与风险：');
  decision.options.forEach((o, i) => {
    lines.push(`  ${i + 1}. ${o.label}${o.recommended ? ' (Recommended)' : ''} — ${o.description}`);
  });
  if (reason) lines.push(`推荐理由：${reason}`);
  lines.push('----- QUESTION END -----');
  return lines.join('\n');
}

function renderPendingMd(decision, reason) {
  const rec = decision.options.find((o) => o.recommended) || decision.options[0];
  const lines = [];
  lines.push('# 待你拍板');
  lines.push('');
  lines.push(`- 编号：${decision.id}`);
  lines.push(`- 时间：${decision.created_at}`);
  lines.push(`- 阶段：${stageLabel(decision.stage)}`);
  lines.push('');
  lines.push('## 问题是什么');
  lines.push('');
  lines.push(decision.question);
  if (decision.context) { lines.push(''); lines.push(decision.context); }
  lines.push('');
  lines.push('## 你要决定什么');
  lines.push('');
  lines.push(`请从下面 ${decision.options.length} 个办法里选一个；选定后循环会自动继续推进。`);
  lines.push('');
  lines.push('## 选项与风险');
  lines.push('');
  decision.options.forEach((o, i) => {
    lines.push(`${i + 1}. **${o.label}**${o.recommended ? '（推荐）' : ''} — ${o.description}`);
  });
  lines.push('');
  lines.push('## 推荐与理由');
  lines.push('');
  lines.push(`推荐：${rec.label}`);
  lines.push(`原因：${reason || '按当前已核实信息，该选项风险最低、代价最小。'}`);
  lines.push('');
  lines.push('## 如何回答');
  lines.push('');
  lines.push('在对话里直接选择，或执行下面的命令记录选择（默认会继续推进循环）：');
  lines.push('');
  lines.push('```bash');
  lines.push(`node .opencode/loop/iter-loop.mjs decide --choice "${rec.label}"`);
  lines.push('```');
  lines.push('');
  lines.push('可加 `--note "<备注>"` 附说明；加 `--no-resume` 只记录、不续跑。');
  return lines.join('\n') + '\n';
}

function writePendingDecision(repo, decision, reason) {
  const paths = pendingPaths(repo);
  fs.mkdirSync(paths.dir, { recursive: true });
  writeJsonAtomic(paths.json, decision);
  writeFileAtomic(paths.md, renderPendingMd(decision, reason));
  return paths;
}

function defaultStageIteration(repo) {
  try {
    const st = readNextState(path.join(repo, '.cache', 'loop', 'next.json'));
    if (st.ok) {
      return {
        stage: st.data.next_stage !== 'none' ? st.data.next_stage : st.data.stage_done,
        iteration_id: st.data.iteration_id,
      };
    }
  } catch { /* ignore */ }
  return { stage: 'S2', iteration_id: 'IT-000' };
}

function hasUnansweredPending(repo) {
  const pd = readPendingDecision(repo);
  return pd.exists && pd.ok && pd.data && pd.data.status === 'pending';
}

function cmdDecision(flags, positionals) {
  const action = positionals[0] || '';
  if (action !== 'write') {
    console.error('[iter-loop] 用法: decision write --question "..." --options "A|B|C" [--descriptions "..|..|.."] [--costs "..|..|.."] [--recommended 1] [--reason "..."] [--context "..."] [--stage S4] [--iteration IT-007] [--repo <path>]');
    return EXIT.FAIL;
  }
  const repo = path.resolve(strFlag(flags, 'repo') || DEFAULT_REPO);
  const question = strFlag(flags, 'question').trim();
  if (!question) {
    console.error('[iter-loop] decision write 需要 --question "..."');
    return EXIT.FAIL;
  }
  const labels = strFlag(flags, 'options').split('|').map((s) => s.trim()).filter(Boolean);
  if (labels.length < 2 || labels.length > 3) {
    console.error(`[iter-loop] --options 需 2–3 个选项（用 | 分隔），实际 ${labels.length} 个`);
    return EXIT.FAIL;
  }
  const splitList = (name) => {
    if (!hasFlag(flags, name)) return null;
    const arr = strFlag(flags, name).split('|').map((s) => s.trim());
    if (arr.length !== labels.length) return { error: `--${name} 数量（${arr.length}）需与 --options（${labels.length}）一致` };
    return { arr };
  };
  const descR = splitList('descriptions');
  if (descR && descR.error) { console.error(`[iter-loop] ${descR.error}`); return EXIT.FAIL; }
  const costR = splitList('costs');
  if (costR && costR.error) { console.error(`[iter-loop] ${costR.error}`); return EXIT.FAIL; }
  const recR = intFlag(flags, 'recommended', 1);
  if (!recR.ok || recR.value < 1 || recR.value > labels.length) {
    console.error(`[iter-loop] --recommended 需为 1–${labels.length} 的整数`);
    return EXIT.FAIL;
  }
  const def = defaultStageIteration(repo);
  const stage = (strFlag(flags, 'stage') || def.stage).toUpperCase();
  if (!STAGES.includes(stage)) {
    console.error(`[iter-loop] --stage 非法（${JSON.stringify(stage)}）；可选：${STAGES.join(' / ')}`);
    return EXIT.FAIL;
  }
  const iterationId = strFlag(flags, 'iteration') || def.iteration_id;
  if (!ITER_RE.test(iterationId)) {
    console.error(`[iter-loop] --iteration 必须形如 IT-###，实际为 ${JSON.stringify(iterationId)}`);
    return EXIT.FAIL;
  }
  const recIdx = recR.value - 1;
  const order = [recIdx, ...labels.map((_, i) => i).filter((i) => i !== recIdx)];
  const options = order.map((idx, pos) => buildOption(
    labels[idx],
    descR && descR.arr ? descR.arr[idx] : '',
    costR && costR.arr ? costR.arr[idx] : '',
    pos === 0,
  ));
  const reason = strFlag(flags, 'reason').trim() || '按当前已核实信息，该选项风险最低、代价最小。';
  const context = strFlag(flags, 'context').trim() || `当前进展卡在一个需要你确认的选择上（${stageLabel(stage)}阶段）；选完循环会自动继续。`;
  const id = strFlag(flags, 'id').trim() || newDecisionId();
  const decision = {
    id,
    created_at: isoNow(),
    stage,
    iteration_id: iterationId,
    question,
    context,
    options,
    status: 'pending',
    chosen: null,
  };
  const violations = validateDecisionWording(decision, [['推荐理由', reason]]);
  if (violations.length) {
    console.error(`[iter-loop] 措辞校验失败，已拒绝生成待拍板文件：${formatWordingViolations(violations)}。${WORDING_REWRITE_HINT}`);
    return EXIT.FAIL;
  }
  const existing = readPendingDecision(repo);
  if (existing.exists && !existing.ok) {
    console.error(`[iter-loop] 现有待拍板文件无效：${existing.error}`);
    return EXIT.FAIL;
  }
  if (existing.exists && existing.data.status === 'pending' && !hasFlag(flags, 'force')) {
    console.error(`[iter-loop] 已有未回答的待拍板决定（${existing.data.id}）：${existing.data.question}；请先 decide，或加 --force 覆盖`);
    return EXIT.FAIL;
  }
  const paths = writePendingDecision(repo, decision, reason);
  console.log(`[iter-loop] 待拍板文件已生成：${paths.json}`);
  console.log(`[iter-loop] 人类可读版：${paths.md}`);
  console.log(renderQuestionBlock(decision, reason));
  return EXIT.OK;
}

async function cmdDecide(flags) {
  const repo = path.resolve(strFlag(flags, 'repo') || DEFAULT_REPO);
  const choice = strFlag(flags, 'choice').trim();
  if (!choice) {
    console.error('[iter-loop] decide 需要 --choice "<选项标签>"');
    return EXIT.FAIL;
  }
  const pd = readPendingDecision(repo);
  if (!pd.exists) {
    console.error(`[iter-loop] 没有待拍板决定：${pd.paths.json} 不存在`);
    return EXIT.FAIL;
  }
  if (!pd.ok) {
    console.error(`[iter-loop] 待拍板文件无效：${pd.error}`);
    return EXIT.FAIL;
  }
  const d = pd.data;
  if (d.status && d.status !== 'pending') {
    console.error(`[iter-loop] 待拍板决定已处理（status=${d.status}），不能重复回答`);
    return EXIT.FAIL;
  }
  const opts = Array.isArray(d.options) ? d.options : [];
  const picked = opts.find((o) => isObj(o) && String(o.label).trim() === choice);
  if (!picked) {
    console.error(`[iter-loop] --choice 不在选项中：${JSON.stringify(choice)}；可选：${opts.map((o) => o.label).join(' / ')}`);
    return EXIT.FAIL;
  }
  const now = isoNow();
  d.status = 'answered';
  d.chosen = { label: picked.label, chosen_at: now, note: strFlag(flags, 'note') };
  writeJsonAtomic(pd.paths.json, d);
  fs.mkdirSync(pd.paths.dir, { recursive: true });
  fs.appendFileSync(pd.paths.history, JSON.stringify({ ...d, answered_at: now }) + '\n', 'utf8');
  console.log(`[iter-loop] 已记录选择：${picked.label}（决定 ${d.id}）；已追加 ${path.relative(repo, pd.paths.history).replace(/\\/g, '/')}`);
  if (hasFlag(flags, 'no-resume')) {
    console.log('[iter-loop] --no-resume：只记录不续跑；需要时执行 node .opencode/loop/iter-loop.mjs run');
    return EXIT.OK;
  }
  console.log('[iter-loop] 选择已记录，自动续跑循环…');
  return cmdRun(flags, { decision: d });
}

function resolveDesignDoc(repo, spec) {
  if (!spec) return { provided: false, exists: false, path: '', rel: '' };
  const normalized = spec.replace(/\\/g, '/');
  const slug = normalized.replace(/^.*\//, '').replace(/\.md$/i, '');
  const candidates = [];
  if (path.isAbsolute(spec)) candidates.push(spec);
  else {
    candidates.push(path.resolve(repo, spec));
    candidates.push(path.resolve(repo, 'docs', 'design', spec));
    candidates.push(path.resolve(repo, '.cache', 'yuque', spec));
  }
  candidates.push(path.resolve(repo, 'docs', 'design', `${slug}.md`));
  candidates.push(path.resolve(repo, '.cache', 'yuque', `${slug}.md`));
  for (const c of candidates) {
    try {
      if (fs.existsSync(c) && fs.statSync(c).isFile()) {
        return { provided: true, exists: true, path: c, rel: path.relative(repo, c).replace(/\\/g, '/') };
      }
    } catch { /* ignore */ }
  }
  return { provided: true, exists: false, path: '', rel: normalized };
}

function parseDesignDocStatus(text) {
  const lines = String(text || '').split(/\r?\n/).slice(0, 40);
  for (const line of lines) {
    let m = line.match(/^\s*(?:[-*]\s*)?(?:\*\*)?状态(?:\*\*)?\s*[:：]\s*(.+?)\s*$/);
    if (!m) m = line.match(/^\s*\|\s*(?:\*\*)?状态(?:\*\*)?\s*\|\s*([^|]+?)\s*\|/);
    if (m) return m[1].replace(/\*\*/g, '').trim();
  }
  return '';
}

function findOpenDesignItems(text) {
  const lines = String(text || '').split(/\r?\n/);
  let inSection = false;
  let level = 0;
  const open = [];
  const isTableSep = (s) => /^\|[\s:|-]+\|?$/.test(s);
  const isGenericHeaderRow = (s) => {
    const cells = s.split('|').map((c) => c.trim()).filter(Boolean);
    if (!cells.length) return false;
    return cells.every((c) => /^(?:#|编号|序号|问题|待确认项|待定项|结论|裁定|决定|说明|备注|项|状态|是否|处理|答案)$/.test(c));
  };
  const isClosedMarker = (s) => /已裁定|已确认|已关闭|已解决|已定案|已拍板|已决定/.test(s);
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const hm = line.match(/^(#{1,6})\s+(.*)$/);
    if (hm) {
      if (inSection && hm[1].length <= level) break;
      if (/待确认/.test(hm[2])) { inSection = true; level = hm[1].length; }
      continue;
    }
    if (!inSection) continue;
    const s = line.trim();
    if (!s) continue;
    if (/^(?:本期无未决|无未决|暂无|无[。.]?$)/.test(s)) continue;
    if (isClosedMarker(s)) continue;
    if (s.startsWith('|')) {
      if (isTableSep(s)) continue;
      // 表头行：下一非空行是分隔行，或整行都是通用表头词
      let j = i + 1;
      while (j < lines.length && !lines[j].trim()) j++;
      if (j < lines.length && isTableSep(lines[j].trim())) continue;
      if (isGenericHeaderRow(s)) continue;
      open.push(s);
    } else if (/^(?:[-*+]|\d+[.、)])\s+/.test(s)) {
      const body = s.replace(/^(?:[-*+]|\d+[.、)])\s+/, '').trim();
      if (/^(?:无|暂无|没有|无未决.*|本期无.*|待定项[:：]?\s*无)[。.]?$/.test(body)) continue;
      if (isClosedMarker(body)) continue;
      open.push(s);
    } else if (/待定|待确认|暂按|未决|[?？]/.test(s)) {
      open.push(s);
    }
  }
  return open;
}

function defaultClarifyQuestions(feature) {
  const qs = ['这次要做到什么效果、给谁用？', '哪些内容这次明确不做？', '怎么判断做完了（验收口径）？'];
  if (/数值|平衡|概率|公式|伤害|血量|属性|收益|消耗/.test(feature)) qs.push('具体数值口径与上限是多少？');
  else if (/UI|界面|交互|按钮|布局|弹窗|菜单|手势|手感|HUD/i.test(feature)) qs.push('关键操作路径与反馈是什么？');
  else if (/美术|贴图|立绘|模型|动画|特效|视觉|配色|风格|画风|场景/.test(feature)) qs.push('美术风格、尺寸与参考是什么？');
  return qs.slice(0, 4);
}

function cmdDesignGate(flags, positionals) {
  const repo = path.resolve(strFlag(flags, 'repo') || DEFAULT_REPO);
  const slug = (positionals[0] || '').trim();
  if (!slug || !/^[A-Za-z0-9][A-Za-z0-9_-]*$/.test(slug)) {
    console.error('[iter-loop] design-gate 需要 <slug>（字母数字与连字符，如 combat-ai）');
    return EXIT.FAIL;
  }
  const feature = strFlag(flags, 'feature').trim();
  if (!feature) {
    console.error('[iter-loop] design-gate 需要 --feature "<一句话需求>"');
    return EXIT.FAIL;
  }
  const level = (strFlag(flags, 'level') || 'L1').toUpperCase();
  if (!['L0', 'L1', 'L2'].includes(level)) {
    console.error(`[iter-loop] --level 只能是 L0 / L1 / L2，实际为 ${JSON.stringify(level)}`);
    return EXIT.FAIL;
  }
  const skip = (reason) => {
    console.log(`[iter-loop] design-gate 跳过：${reason}`);
    return EXIT.OK;
  };
  if (level === 'L0') return skip('小修档（L0 小修）不走设计闸门，直接按小修流程推进');
  const userConfirmed = strFlag(flags, 'user-confirmed').trim();
  if (userConfirmed) return skip(`用户已明确确认设计定案（原话要点：${userConfirmed}），记录后跳过`);

  const triggers = [];
  const kwHits = [...new Set(feature.match(new RegExp(GAMEPLAY_KEYWORDS.source, 'gi')) || [])];
  if (kwHits.length) triggers.push(`涉及玩法 / 数值 / UI 交互 / 美术规格（命中：${kwHits.join('、')}）`);
  const docSpec = strFlag(flags, 'design-doc').trim();
  const doc = resolveDesignDoc(repo, docSpec);
  let docStatus = '';
  let openItems = [];
  if (!doc.exists) {
    triggers.push(doc.provided ? `设计文档不存在：${doc.rel}` : '无设计文档');
  } else {
    const text = fs.readFileSync(doc.path, 'utf8');
    docStatus = parseDesignDocStatus(text);
    if (!/^已完成/.test(docStatus)) triggers.push(`设计文档未达「已完成」（当前状态：${docStatus || '未标注'}）`);
    openItems = findOpenDesignItems(text);
    if (openItems.length) triggers.push(`「待确认」区有 ${openItems.length} 条影响实现的未决项（如：${summarize(openItems[0], 60)}）`);
  }
  if (!triggers.length) return skip('设计文档已完成、无未决项，且不涉及玩法 / 数值 / UI 交互 / 美术规格，无需设计闸门');

  let questions = null;
  if (hasFlag(flags, 'questions')) {
    questions = strFlag(flags, 'questions').split('|').map((s) => s.trim()).filter(Boolean);
    if (!questions.length || questions.length > 4) {
      console.error('[iter-loop] --questions 需 1–4 个问题（用 | 分隔）');
      return EXIT.FAIL;
    }
  }
  if (!questions) questions = defaultClarifyQuestions(feature);

  const gateOptions = [
    buildOption('确认开工', '设计已对齐，按当前方案进入实现', '占用一轮实现与验证工作量；若方案有偏差，后续需要返工', true),
    buildOption('修改', '先调整设计文档或需求范围，再开工', '多一轮设计澄清，开工时间顺延', false),
    buildOption('暂缓', '这次先不做，保留现状', '本轮不推进，后续需要重新排期', false),
  ];
  const def = defaultStageIteration(repo);
  const iterationId = strFlag(flags, 'iteration') || def.iteration_id;
  if (!ITER_RE.test(iterationId)) {
    console.error(`[iter-loop] --iteration 必须形如 IT-###，实际为 ${JSON.stringify(iterationId)}`);
    return EXIT.FAIL;
  }
  const decision = {
    id: strFlag(flags, 'id').trim() || newDecisionId(),
    created_at: isoNow(),
    stage: 'S2',
    iteration_id: iterationId,
    question: `「${feature}」的设计方案可以开工吗？`,
    context: `设计闸门触发：${triggers.map((t) => sanitizeWording(t)).join('；')}。先对齐方案再开工，避免返工。`,
    options: gateOptions,
    status: 'pending',
    chosen: null,
  };
  const reason = '先把设计与需求对齐再开工，可以避免实现到一半返工。';
  const violations = validateDecisionWording(decision, [
    ['功能需求（feature）', feature],
    ['澄清问题', questions.join(' ')],
    ['推荐理由', reason],
  ]);
  if (violations.length) {
    console.error(`[iter-loop] 措辞校验失败，已拒绝生成确认板：${formatWordingViolations(violations)}。${WORDING_REWRITE_HINT}`);
    return EXIT.FAIL;
  }
  const existing = readPendingDecision(repo);
  if (existing.exists && !existing.ok) {
    console.error(`[iter-loop] 现有待拍板文件无效：${existing.error}`);
    return EXIT.FAIL;
  }
  if (existing.exists && existing.data.status === 'pending' && !hasFlag(flags, 'force')) {
    console.error(`[iter-loop] 已有未回答的待拍板决定（${existing.data.id}）：${existing.data.question}；请先 decide，或加 --force 覆盖`);
    return EXIT.FAIL;
  }

  const today = isoNow().slice(0, 10);
  const boardDir = designBoardPaths(repo).dir;
  fs.mkdirSync(boardDir, { recursive: true });
  const boardFile = path.join(boardDir, `${today}-${slug}.md`);
  const boardLines = [];
  boardLines.push(`# 设计确认板：${slug}`);
  boardLines.push('');
  boardLines.push(`- 日期：${today}`);
  boardLines.push(`- 功能需求：${feature}`);
  boardLines.push(`- 设计文档：${doc.exists ? doc.rel : '无'}`);
  boardLines.push(`- 档位：${LEVEL_LABELS[level]}`);
  boardLines.push('- 状态：待确认');
  boardLines.push('');
  boardLines.push('## 触发原因');
  boardLines.push('');
  triggers.forEach((t, i) => boardLines.push(`${i + 1}. ${t}`));
  boardLines.push('');
  boardLines.push('## 澄清问题');
  boardLines.push('');
  questions.forEach((q, i) => boardLines.push(`${i + 1}. ${q}`));
  boardLines.push('');
  boardLines.push('## 选项与推荐');
  boardLines.push('');
  gateOptions.forEach((o, i) => boardLines.push(`${i + 1}. **${o.label}**${o.recommended ? '（推荐）' : ''} — ${o.description}`));
  boardLines.push('');
  writeFileAtomic(boardFile, boardLines.join('\n'));
  const paths = writePendingDecision(repo, decision, reason);
  console.log(`[iter-loop] 设计闸门已触发，确认板：${boardFile}`);
  console.log(`[iter-loop] 待拍板文件已生成：${paths.json}`);
  console.log(renderQuestionBlock(decision, reason));
  return EXIT.OK;
}

const GENERIC_QUESTION_RE = /^(?:questions?|question|form|请选择|选择|问题|问题是什么|需要你决定|需要你拍板|待确认)$/i;

function looksGenericQuestion(s) {
  const t = String(s || '').trim();
  return !t || GENERIC_QUESTION_RE.test(t);
}

function fallbackPlainDecision(dec, stage) {
  dec.question = `推进到「${stageLabel(stage)}」时，执行会话停下来问了你一件事：接下来怎么处理？`;
  dec.context = `推进到「${stageLabel(stage)}」时执行会话提出了问题，需要你拍板后才能继续；选完循环会自动继续。`;
  dec.options = [
    buildOption('按推荐方案继续', '按循环当前建议继续推进下一步', '占用一轮推进时间，选择后循环会自动继续', true),
    buildOption('暂缓，先补充信息', '暂停推进，等你补充说明或调整方向', '进度顺延，需要重新启动循环', false),
  ];
  return dec;
}

function makeAwaitUserDecision(next) {
  const stage = next.next_stage !== 'none' ? next.next_stage : next.stage_done;
  const rawQ = sanitizeWording(next.user_question);
  const question = looksGenericQuestion(rawQ)
    ? `推进到「${stageLabel(stage)}」时，循环停下来问了你一件事：接下来怎么走？`
    : rawQ;
  const dec = {
    id: newDecisionId(),
    created_at: isoNow(),
    stage,
    iteration_id: next.iteration_id,
    question,
    context: next.reason ? sanitizeWording(next.reason) : `循环停在「${stageLabel(stage)}」阶段，需要你拍板后才能继续。`,
    options: [
      buildOption('按当前推荐方向继续', '按循环当前建议继续推进下一步', '占用一轮推进时间，选择后循环会自动继续', true),
      buildOption('暂缓，先补充信息', '暂停推进，等你补充说明或调整方向', '进度顺延，需要重新启动循环', false),
    ],
    status: 'pending',
    chosen: null,
  };
  sanitizeDecisionWording(dec);
  if (validateDecisionWording(dec).length) return fallbackPlainDecision(dec, stage);
  return dec;
}

function makeFormDecision(form, next) {
  const stage = next.next_stage !== 'none' ? next.next_stage : next.stage_done;
  const fields = Array.isArray(form.fields) ? form.fields : [];
  let rawOpts = [];
  for (const f of fields) {
    if (isObj(f) && Array.isArray(f.options) && f.options.length) { rawOpts = f.options; break; }
  }
  let opts = rawOpts.slice(0, 3).map((o, i) => {
    if (isObj(o)) {
      const label = String(o.label ?? o.text ?? o.title ?? o.value ?? o.name ?? `选项 ${i + 1}`).trim();
      return buildOption(label, String(o.description ?? o.desc ?? ''), String(o.cost ?? ''), o.recommended === true);
    }
    return buildOption(String(o), '', '', false);
  });
  if (!opts.length) {
    opts = [
      buildOption('按推荐方案继续', '按当前建议继续推进', '占用一轮推进时间', true),
      buildOption('暂缓，先补充信息', '暂停推进，等补充信息后再继续', '进度顺延', false),
    ];
  }
  if (opts.length === 1) {
    opts.push(buildOption('暂缓，先补充信息', '暂停推进，等补充信息后再继续', '进度顺延', false));
  }
  const recIdx = opts.findIndex((o) => o.recommended);
  if (recIdx > 0) opts = [opts[recIdx], ...opts.filter((_, i) => i !== recIdx)];
  opts = opts.map((o, i) => ({ ...o, recommended: i === 0 }));

  // 题面：表单标题若是通用词（如 Questions）或空，就改写成一句白话问题（尽量取表单里的题干文本）
  const rawTitle = sanitizeWording(String(form.title || '').trim());
  const fieldTexts = [];
  for (const f of fields) {
    if (!isObj(f) || (Array.isArray(f.options) && f.options.length)) continue;
    for (const k of ['question', 'title', 'label', 'description', 'prompt', 'text']) {
      if (typeof f[k] === 'string' && f[k].trim()) fieldTexts.push(sanitizeWording(f[k].trim()));
    }
  }
  const fieldQ = fieldTexts.find((s) => !looksGenericQuestion(s) && s !== '相关内容' && s !== '相关设置') || '';
  let question;
  if (!looksGenericQuestion(rawTitle)) question = rawTitle;
  else if (fieldQ) question = `推进到「${stageLabel(stage)}」时，执行会话停下来问了你一件事：${fieldQ}`;
  else question = `推进到「${stageLabel(stage)}」时，执行会话停下来问了你一件事：接下来怎么处理？`;

  const dec = {
    id: newDecisionId(),
    created_at: isoNow(),
    stage,
    iteration_id: next.iteration_id,
    question,
    context: `推进到「${stageLabel(stage)}」时执行会话提出了问题，需要你决定接下来怎么走；选完循环会自动继续。`,
    options: opts,
    status: 'pending',
    chosen: null,
  };
  sanitizeDecisionWording(dec);
  if (validateDecisionWording(dec).length) return fallbackPlainDecision(dec, stage);
  return dec;
}

// --------------------------------------------------------------------------- //
// run
// --------------------------------------------------------------------------- //

function printNextSummary(next) {
  return `iteration_id=${next.iteration_id} stage_done=${next.stage_done} next_stage=${next.next_stage} status=${next.status} reason=${next.reason}`;
}

async function cmdRun(flags, resumeCtx = null) {
  const paths = resolvePaths(flags);
  const dryRun = hasFlag(flags, 'dry-run');
  const log = createLogger(uniqueLogFile(paths.loopDir));
  const logErr = log.error;
  log.info(`run 开始 repo=${paths.repo} state=${paths.stateFile} dry_run=${dryRun} log=${log.file}`);

  const opts = {};
  for (const [name, def] of [
    ['max-prompts', 60],
    ['max-iterations', 5],
    ['timeout-min', 240],
    ['max-rounds', 60],
    ['max-minutes', 480],
    ['max-tokens', 5000000],
  ]) {
    const r = intFlag(flags, name, def);
    if (!r.ok) {
      logErr(r.error);
      return EXIT.FAIL;
    }
    opts[name] = r.value;
  }
  if (opts['max-prompts'] < 1 || opts['max-iterations'] < 1 || opts['timeout-min'] < 1 || opts['max-rounds'] < 1) {
    logErr('--max-prompts / --max-iterations / --timeout-min / --max-rounds 必须 ≥ 1');
    return EXIT.FAIL;
  }
  const autoApprove = !hasFlag(flags, 'no-auto-approve');
  const agent = strFlag(flags, 'agent') || DEFAULT_AGENT;
  const sessionOverride = strFlag(flags, 'session');
  const sessionIterOverride = strFlag(flags, 'session-iteration');
  const timeoutMs = opts['timeout-min'] * 60 * 1000;

  let state;
  try {
    state = loadLoopState(paths.loopStateFile, paths.repo);
  } catch (e) {
    logErr(e.message);
    return EXIT.FAIL;
  }

  const persist = () => {
    if (dryRun) return;
    try { saveLoopState(paths.loopStateFile, state); } catch (e) { logErr(`写循环状态失败: ${e.message}`); }
  };

  const pauseActive = () => {
    const filePause = fs.existsSync(paths.pauseFile);
    return { paused: filePause || state.paused === true, filePause, statePause: state.paused === true };
  };

  let promptsThisRun = 0;
  let firstRead = true;
  let decisionResume = resumeCtx && isObj(resumeCtx.decision) ? resumeCtx.decision : null;

  for (;;) {
    const pz = pauseActive();
    if (pz.paused) {
      const why = pz.filePause ? `暂停开关文件存在: ${paths.pauseFile}` : '循环状态 paused=true';
      log.info(`paused: ${why}；不发下一条提示词、不派新任务`);
      state.last_run_at = isoNow();
      persist();
      return EXIT.OK;
    }

    const st = readNextState(paths.stateFile);
    if (!st.ok) {
      logErr(`无有效 state：${st.error}`);
      state.last_run_at = isoNow();
      persist();
      return EXIT.FAIL;
    }
    for (const w of st.warnings || []) log.info(w);
    const next = st.data;
    const canon = st.canonical;

    // 断点续跑：上次中断时留下的 inflight，若出口已更新说明该阶段已完成，不再重发
    if (firstRead && isObj(state.inflight)) {
      const inf = state.inflight;
      if (inf.state_canonical_sha256 && inf.state_canonical_sha256 !== sha256Hex(canon)) {
        log.info(`断点恢复：上次 inflight 阶段（${inf.iteration_id} ${inf.stage_done}）的出口已更新，视为已完成，不重发`);
        state.prompts_sent += 1;
        state.rounds_used += 1;
        state.history.push({
          at: isoNow(), iteration_id: inf.iteration_id, stage_done: inf.stage_done, next_stage: inf.next_stage,
          prompt_file: inf.prompt_file, session_id: inf.session_id, recovered: true,
        });
        state.inflight = null;
        persist();
      } else {
        log.info(`断点恢复：上次 inflight 阶段（${inf.iteration_id} ${inf.stage_done}）出口未更新，按未完成处理并重新发送`);
        state.inflight = null;
        persist();
      }
    }
    firstRead = false;

    const status = next.status;
    state.current_iteration_id = next.iteration_id;
    if (status === 'stop') {
      state.current_stage = next.next_stage !== 'none' ? next.next_stage : next.stage_done;
      state.last_run_at = isoNow();
      persist();
      log.info(`status=stop ${printNextSummary(next)}；正常结束`);
      return EXIT.OK;
    }
    if (status === 'await_user') {
      state.current_stage = next.next_stage !== 'none' ? next.next_stage : next.stage_done;
      state.last_run_at = isoNow();
      const safeQ = sanitizeWording(next.user_question);
      const safeReason = sanitizeWording(next.reason);
      const prevPending = readPendingDecision(paths.repo);
      const prevData = prevPending.exists && prevPending.ok ? prevPending.data : null;
      const answeredMatch = Boolean(prevData && prevData.status !== 'pending' && isObj(prevData.chosen)
        && (prevData.question === next.user_question || prevData.question === safeQ));
      if (!answeredMatch) {
        const alreadyPending = Boolean(prevData && prevData.status === 'pending');
        if (!alreadyPending) {
          const dec = makeAwaitUserDecision(next);
          const p = writePendingDecision(paths.repo, dec, '循环停在需要你拍板的问题上，回答后循环会自动继续。');
          console.log(`[iter-loop] 已写待拍板文件：${p.json}`);
          console.log(`[iter-loop] 人类可读版：${p.md}`);
        }
        persist();
        log.info(`status=await_user iteration_id=${next.iteration_id} stage_done=${next.stage_done} next_stage=${next.next_stage} reason=${safeReason} user_question=${safeQ}`);
        console.log(`[iter-loop] 等待用户拍板：${safeQ}`);
        console.log(`[iter-loop] reason：${safeReason}`);
        return EXIT.AWAIT_USER;
      }
      // 用户已对 await_user 的问题拍板（decide 已记录）：按已确认继续推进
      persist();
      log.info(`status=await_user 但用户已拍板（${prevData.id} 选择：${prevData.chosen.label}），继续推进下一阶段`);
    }

    // status === 'continue'
    // 待拍板决定未回答：循环暂停，不发下一条提示词
    const pendingDec = readPendingDecision(paths.repo);
    if (!pendingDec.ok) {
      logErr(`待拍板文件无效：${pendingDec.error}`);
      state.last_run_at = isoNow();
      persist();
      return EXIT.FAIL;
    }
    if (pendingDec.exists && pendingDec.data.status === 'pending') {
      log.info(`存在待你拍板的决定（${pendingDec.data.id}）：${pendingDec.data.question}；暂停循环，不发下一条提示词`);
      console.log(`[iter-loop] 有待你拍板的决定：${pendingDec.data.question}`);
      console.log(`[iter-loop] 待拍板文件：${path.relative(paths.repo, pendingDec.paths.json).replace(/\\/g, '/')}（回答后自动续跑：node .opencode/loop/iter-loop.mjs decide --choice "<选项>"）`);
      state.last_run_at = isoNow();
      persist();
      return EXIT.AWAIT_USER;
    }
    const pf = resolvePromptFile(paths.repo, next.prompt_file);
    if (!pf.ok) {
      logErr(`prompt_file 无效：${pf.error}`);
      state.last_run_at = isoNow();
      persist();
      return EXIT.FAIL;
    }
    let promptText = pf.content;
    if (decisionResume && isObj(decisionResume.chosen)) {
      const rd = decisionResume;
      const noteLine = rd.chosen.note ? `备注：${rd.chosen.note}\n` : '';
      promptText += `\n\n----- 用户已拍板 -----\n问题：${rd.question}\n选择：${rd.chosen.label}\n${noteLine}请按用户的选择继续推进，不要重复提出同一个问题。\n----- 用户已拍板 END -----\n`;
      decisionResume = null;
    }

    // 整轮预算与保护上限（先检查再决定是否发送）
    const elapsedRoundMs = Math.max(0, Date.now() - Date.parse(state.round_started_at));
    if (state.rounds_used >= opts['max-rounds']) {
      logErr(`超整轮预算：轮数 ${state.rounds_used} >= --max-rounds ${opts['max-rounds']}；不发下一条提示词`);
      persist();
      return EXIT.LIMIT;
    }
    if (opts['max-minutes'] > 0 && elapsedRoundMs >= opts['max-minutes'] * 60000) {
      logErr(`超整轮预算：已用时间 ${Math.round(elapsedRoundMs / 60000)} 分钟 >= --max-minutes ${opts['max-minutes']}；不发下一条提示词`);
      persist();
      return EXIT.LIMIT;
    }
    if (opts['max-tokens'] > 0 && Number(state.tokens.total) >= opts['max-tokens']) {
      logErr(`超整轮预算：token ${state.tokens.total} >= --max-tokens ${opts['max-tokens']}；不发下一条提示词`);
      persist();
      return EXIT.LIMIT;
    }
    if (promptsThisRun >= opts['max-prompts']) {
      logErr(`达保护上限：本次已发 ${promptsThisRun} 条提示词 >= --max-prompts ${opts['max-prompts']}；不发下一条提示词`);
      persist();
      return EXIT.LIMIT;
    }
    const knownIteration = state.iteration_ids.includes(next.iteration_id);
    if (!knownIteration && state.iteration_ids.length >= opts['max-iterations']) {
      logErr(`达保护上限：迭代数 ${state.iteration_ids.length} >= --max-iterations ${opts['max-iterations']}，不能开始新迭代 ${next.iteration_id}`);
      persist();
      return EXIT.LIMIT;
    }

    // 路由：iteration_id 等于当前会话迭代号 -> 同一会话；不同 -> 新开会话
    let curSessionId = state.session_id || null;
    let curSessionIter = state.session_iteration_id || null;
    if (sessionOverride) {
      curSessionId = sessionOverride;
      curSessionIter = sessionIterOverride || (sessionOverride === state.session_id ? state.session_iteration_id : null);
    } else if (sessionIterOverride) {
      curSessionIter = sessionIterOverride;
    }
    const sameSession = Boolean(curSessionId && curSessionIter && curSessionIter === next.iteration_id);

    if (dryRun) {
      const target = sameSession ? `${curSessionId} (same-session)` : `(new-session, agent=${agent})`;
      log.info(`dry-run ${printNextSummary(next)} route=${sameSession ? 'same-session' : 'new-session'} target_session=${target} prompt_file=${pf.rel} chars=${promptText.length}`);
      console.log(`[iter-loop] dry-run 将发送：iteration_id=${next.iteration_id} stage=${next.stage_done}->${next.next_stage} prompt_file=${pf.rel} chars=${promptText.length}`);
      console.log(`[iter-loop] dry-run 目标会话：${sameSession ? `当前会话 ${curSessionId}（同号 ${next.iteration_id}，发同一会话）` : `新开会话（iteration_id=${next.iteration_id} 与当前会话迭代号 ${curSessionIter || '无'} 不同，agent=${agent}）`}`);
      console.log('----- PROMPT BEGIN -----');
      process.stdout.write(promptText);
      if (!promptText.endsWith('\n')) process.stdout.write('\n');
      console.log('----- PROMPT END -----');
      return EXIT.OK;
    }

    const service = resolveService(flags);
    if (!service.url) {
      logErr('无法解析 opencode 服务地址（--api-url / OPENCODE_SERVICE_URL / ~/.local/state/opencode/service.json 均无 url）');
      state.last_run_at = isoNow();
      persist();
      return EXIT.FAIL;
    }

    let sessionId = sameSession ? curSessionId : null;
    if (!sessionId) {
      const created = await httpJson(service, 'POST', '/api/session', {
        location: { directory: paths.repo },
        agent,
        title: `iter-loop ${next.iteration_id} ${next.stage_done}->${next.next_stage}`,
      }, 30000);
      const newId = created.status >= 200 && created.status < 300 && isObj(created.json) && isObj(created.json.data)
        ? created.json.data.id
        : null;
      if (typeof newId !== 'string' || !newId) {
        if (created.status === 0) logErr(`连接 opencode 服务失败（${service.url}）：${created.error}`);
        else logErr(`创建会话失败 status=${created.status} ${summarize(created.error || created.text, 200)}`);
        state.last_run_at = isoNow();
        persist();
        return EXIT.FAIL;
      }
      sessionId = newId;
      log.info(`新开会话 session=${sessionId} agent=${agent} iteration=${next.iteration_id}`);
    } else {
      log.info(`复用会话 session=${sessionId} iteration=${next.iteration_id}`);
    }

    if (!knownIteration) state.iteration_ids.push(next.iteration_id);
    state.session_id = sessionId;
    state.session_iteration_id = next.iteration_id;
    state.current_iteration_id = next.iteration_id;
    state.inflight = {
      iteration_id: next.iteration_id,
      stage_done: next.stage_done,
      next_stage: next.next_stage,
      prompt_file: pf.rel,
      prompt_sha256: sha256Hex(promptText),
      state_canonical_sha256: sha256Hex(canon),
      session_id: sessionId,
      started_at: isoNow(),
    };
    persist();

    log.info(`发送提示词 session=${sessionId} iteration=${next.iteration_id} stage=${next.stage_done}->${next.next_stage} file=${pf.rel} chars=${promptText.length}`);
    const result = await sendPromptAndWait({
      service, sessionId, promptText, timeoutMs, autoApprove, log, logErr,
    });

    if (!result.ok) {
      state.inflight = null;
      state.last_run_at = isoNow();
      persist();
      if (result.gate === 'form') {
        const form = result.form || {};
        const fieldsSafe = sanitizeWording(JSON.stringify(form.fields ?? null));
        const dec = makeFormDecision(form, next);
        const title = dec.question;
        const p = writePendingDecision(paths.repo, dec, '执行会话提出了这个问题，建议按推荐项回答后继续推进。');
        console.log(`[iter-loop] form.created：会话 ${result.sessionId} 提出了问题，循环器不会代答。`);
        console.log(`[iter-loop] 问题标题：${title}`);
        console.log(`[iter-loop] 问题详情：${fieldsSafe}`);
        console.log(`[iter-loop] 会话 id：${result.sessionId}`);
        console.log(`[iter-loop] 待拍板文件：${p.json}`);
        console.log(`[iter-loop] 人类可读版：${p.md}`);
        logErr(`需人工处理：form.created session=${result.sessionId} form=${form.id || ''} title=${title}；已写待拍板文件 ${p.json}`);
        return EXIT.NEED_HUMAN;
      }
      if (result.gate === 'permission') {
        console.log(`[iter-loop] permission.asked：会话 ${result.sessionId} 请求权限（action=${result.action || ''} resources=[${result.resources || ''}]），--no-auto-approve 下不自动批准。`);
        console.log(`[iter-loop] 会话 id：${result.sessionId}`);
        logErr(`需人工处理：permission.asked session=${result.sessionId} id=${result.requestId || ''}（--no-auto-approve）`);
        return EXIT.NEED_HUMAN;
      }
      if (result.timeout) {
        logErr(`等待提示词超时：${result.error}`);
        return EXIT.LIMIT;
      }
      logErr(`执行失败：${result.error}`);
      return EXIT.FAIL;
    }

    // 完成：累计用量、轮次、历史
    const sid = sessionId;
    const usage = result.usage || { input: 0, output: 0, total: 0 };
    const prev = isObj(state.session_usage[sid]) ? state.session_usage[sid] : { input: 0, output: 0, total: 0 };
    const delta = {
      input: Math.max(0, usage.input - (Number(prev.input) || 0)),
      output: Math.max(0, usage.output - (Number(prev.output) || 0)),
      total: Math.max(0, usage.total - (Number(prev.total) || 0)),
    };
    state.session_usage[sid] = usage;
    state.tokens.input += delta.input;
    state.tokens.output += delta.output;
    state.tokens.total += delta.total;
    state.prompts_sent += 1;
    state.rounds_used += 1;
    state.elapsed_ms += result.elapsed_ms || 0;
    state.current_stage = next.next_stage;
    state.inflight = null;
    state.last_run_at = isoNow();
    state.history.push({
      at: isoNow(),
      iteration_id: next.iteration_id,
      stage_done: next.stage_done,
      next_stage: next.next_stage,
      prompt_file: pf.rel,
      session_id: sid,
      prompt_chars: promptText.length,
      elapsed_ms: result.elapsed_ms || 0,
      tokens: delta,
    });
    persist();
    promptsThisRun += 1;
    log.info(`提示词完成 session=${sid} iteration=${next.iteration_id} stage=${next.stage_done}->${next.next_stage} elapsed_ms=${result.elapsed_ms} tokens_delta=${delta.total} prompts_sent=${state.prompts_sent} rounds_used=${state.rounds_used} tokens_total=${state.tokens.total}`);

    // 提示词完成后检查 next.json 是否更新
    const after = readNextState(paths.stateFile);
    if (!after.ok) {
      logErr(`提示词完成后 next.json 不可用：${after.error}`);
      return EXIT.FAIL;
    }
    for (const w of after.warnings || []) log.info(w);
    if (after.canonical === canon) {
      logErr('next.json 未更新：提示词完成后出口内容与发送前完全相同');
      return EXIT.FAIL;
    }
    log.info(`next.json 已更新：${printNextSummary(after.data)}`);
  }
}

// --------------------------------------------------------------------------- //
// status
// --------------------------------------------------------------------------- //

function cmdStatus(flags) {
  const paths = resolvePaths(flags);
  const st = readNextState(paths.stateFile);
  if (!st.ok) {
    console.error(`[iter-loop] status: ${st.error}`);
    return EXIT.FAIL;
  }
  const n = st.data;
  console.log(`state_file= ${paths.stateFile}`);
  console.log(`schema= ${n.schema}`);
  console.log(`updated_at= ${n.updated_at}`);
  console.log(`iteration_id= ${n.iteration_id}`);
  console.log(`stage_done= ${n.stage_done}`);
  console.log(`status= ${n.status}`);
  console.log(`next_stage= ${n.next_stage}`);
  if (st.warnings && st.warnings.length) {
    for (const w of st.warnings) console.log(`[iter-loop] 警告：${w}`);
  }
  const promptFileShown = n.prompt_file === null || n.prompt_file === undefined
    ? (n.status === 'continue' ? '(default) ' + DEFAULT_PROMPT_FILE : 'null')
    : n.prompt_file;
  console.log(`prompt_file= ${promptFileShown}`);
  console.log(`reason= ${n.reason}`);
  console.log(`user_question= ${n.user_question === null || n.user_question === undefined ? 'null' : n.user_question}`);
  let ls = null;
  try { ls = loadLoopState(paths.loopStateFile, paths.repo); } catch { /* ignore */ }
  if (ls) {
    const paused = fs.existsSync(paths.pauseFile) || ls.paused === true;
    console.log(`--- loop state (${paths.loopStateFile}) ---`);
    console.log(`session_id= ${ls.session_id || 'null'}`);
    console.log(`session_iteration_id= ${ls.session_iteration_id || 'null'}`);
    console.log(`current_iteration_id= ${ls.current_iteration_id || 'null'}`);
    console.log(`current_stage= ${ls.current_stage || 'null'}`);
    console.log(`prompts_sent= ${ls.prompts_sent}`);
    console.log(`rounds_used= ${ls.rounds_used}`);
    console.log(`iterations_started= ${ls.iterations_started}`);
    console.log(`tokens_total= ${ls.tokens.total}`);
    console.log(`elapsed_ms= ${ls.elapsed_ms}`);
    console.log(`paused= ${paused}`);
  }
  const pd = readPendingDecision(paths.repo);
  if (pd.exists && pd.ok) {
    console.log(`pending_decision= ${pd.data.id} status=${pd.data.status} question=${pd.data.question}`);
  }
  return EXIT.OK;
}

// --------------------------------------------------------------------------- //
// checkpoint（protocol §6.2：refs/checkpoints/<IT-###>，逐文件恢复）
// --------------------------------------------------------------------------- //

function gitRun(repo, args) {
  const r = spawnSync('git', args, { cwd: repo, encoding: 'utf8', timeout: 60000, maxBuffer: 32 * 1024 * 1024 });
  return { status: r.status === null ? 1 : r.status, stdout: r.stdout || '', stderr: r.stderr || '', error: r.error || null };
}

function validateCheckpointId(id) {
  if (!ITER_RE.test(id || '')) {
    console.error(`[iter-loop] checkpoint id 必须形如 IT-###，实际为 ${JSON.stringify(id || '')}`);
    return false;
  }
  return true;
}

function cmdCheckpoint(flags, positionals) {
  const action = positionals[0] || '';
  const id = positionals[1] || '';
  const repo = path.resolve(strFlag(flags, 'repo') || DEFAULT_REPO);
  const refName = `refs/checkpoints/${id}`;

  if (action === 'list') {
    const r = gitRun(repo, ['for-each-ref', '--format=%(refname) %(objectname)', 'refs/checkpoints/']);
    if (r.status !== 0) {
      console.error(`[iter-loop] git for-each-ref 失败: ${summarize(r.stderr || r.error)}`);
      return EXIT.FAIL;
    }
    const lines = r.stdout.split(/\r?\n/).filter(Boolean);
    if (!lines.length) console.log('[iter-loop] 暂无检查点（refs/checkpoints/*）');
    else console.log(lines.join('\n'));
    return EXIT.OK;
  }

  if (action !== 'create' && action !== 'restore') {
    console.error('[iter-loop] 用法: checkpoint create <IT-###> | checkpoint restore <IT-###> | checkpoint list');
    return EXIT.FAIL;
  }
  if (!validateCheckpointId(id)) return EXIT.FAIL;

  if (action === 'create') {
    const headR = gitRun(repo, ['rev-parse', 'HEAD']);
    if (headR.status !== 0) {
      console.error(`[iter-loop] checkpoint create 失败：无法读取 HEAD（${summarize(headR.stderr || headR.error)}）`);
      return EXIT.FAIL;
    }
    const head = headR.stdout.trim();
    const stashR = gitRun(repo, ['-c', 'user.name=iter-loop', '-c', 'user.email=iter-loop@local', 'stash', 'create', `checkpoint ${id}`]);
    const changes = stashR.status === 0 ? stashR.stdout.trim() : '';
    const target = changes || head;
    const updR = gitRun(repo, ['update-ref', refName, target]);
    if (updR.status !== 0) {
      console.error(`[iter-loop] checkpoint create 失败：git update-ref 退出码 ${updR.status} ${summarize(updR.stderr || updR.error)}`);
      return EXIT.FAIL;
    }
    const statusOut = gitRun(repo, ['status', '--short']).stdout;
    const diffstatOut = gitRun(repo, ['diff', '--stat']).stdout;
    const metaDir = path.join(repo, '.cache', 'checkpoints');
    fs.mkdirSync(metaDir, { recursive: true });
    fs.writeFileSync(path.join(metaDir, `${id}.status`), statusOut, 'utf8');
    fs.writeFileSync(path.join(metaDir, `${id}.diffstat`), diffstatOut, 'utf8');
    console.log(`checkpoint= created id=${id} ref=${refName} commit=${target} base=${head} tracked_changes=${changes ? 'yes' : 'no'}`);
    console.log(`status_file= ${path.join('.cache', 'checkpoints', `${id}.status`)}`);
    console.log(`diffstat_file= ${path.join('.cache', 'checkpoints', `${id}.diffstat`)}`);
    return EXIT.OK;
  }

  // restore
  const verifyR = gitRun(repo, ['rev-parse', '--verify', refName]);
  if (verifyR.status !== 0) {
    console.error(`[iter-loop] checkpoint restore 失败：检查点不存在 ${refName}`);
    return EXIT.FAIL;
  }
  console.log('[iter-loop] 恢复前 git status --short:');
  const preStatus = gitRun(repo, ['status', '--short']).stdout;
  if (preStatus.trim()) console.log(preStatus.trimEnd());

  const diffR = gitRun(repo, ['diff', '--name-only', '-z', refName]);
  if (diffR.status !== 0) {
    console.error(`[iter-loop] checkpoint restore 失败：git diff 退出码 ${diffR.status} ${summarize(diffR.stderr || diffR.error)}`);
    return EXIT.FAIL;
  }
  const diffPaths = diffR.stdout.split('\0').filter(Boolean);
  const restored = [];
  const removed = [];
  for (const p of diffPaths) {
    const inRef = gitRun(repo, ['cat-file', '-e', `${refName}:${p}`]).status === 0;
    if (inRef) {
      const r = gitRun(repo, ['restore', `--source=${refName}`, '--', p]);
      if (r.status !== 0) {
        console.error(`[iter-loop] 恢复文件失败 ${p}: ${summarize(r.stderr || r.error)}`);
        return EXIT.FAIL;
      }
      restored.push(p);
    } else {
      // 检查点之后新增的已跟踪/已暂存文件：从索引移除并删除工作区文件
      gitRun(repo, ['rm', '--cached', '--ignore-unmatch', '-q', '--', p]);
      const abs = path.join(repo, p);
      try { fs.rmSync(abs, { force: true }); } catch { /* ignore */ }
      removed.push(p);
    }
  }

  // 检查点之后新增的未跟踪文件：逐个删除（检查点创建时已存在的未跟踪文件保留）
  const knownUntrackedFiles = new Set();
  const knownUntrackedDirs = [];
  try {
    const stText = fs.readFileSync(path.join(repo, '.cache', 'checkpoints', `${id}.status`), 'utf8');
    for (const line of stText.split(/\r?\n/)) {
      if (!line.startsWith('?? ')) continue;
      const p = line.slice(3).trim().replace(/\\/g, '/');
      if (!p) continue;
      if (p.endsWith('/')) knownUntrackedDirs.push(p);
      else knownUntrackedFiles.add(p);
    }
  } catch { /* 无 .status 时按全部未跟踪文件为新增处理 */ }
  const othersR = gitRun(repo, ['ls-files', '--others', '--exclude-standard', '-z']);
  const untracked = othersR.stdout.split('\0').filter(Boolean);
  for (const p of untracked) {
    if (knownUntrackedFiles.has(p)) continue;
    if (knownUntrackedDirs.some((d) => p.startsWith(d))) continue;
    const abs = path.join(repo, p);
    try { fs.rmSync(abs, { force: true }); } catch { /* ignore */ }
    removed.push(p);
  }

  console.log(`checkpoint= restored id=${id} ref=${refName} restored=${restored.length} removed=${removed.length}`);
  if (restored.length) console.log(`restored_files= ${restored.join(', ')}`);
  if (removed.length) console.log(`removed_files= ${removed.join(', ')}`);
  return EXIT.OK;
}

// --------------------------------------------------------------------------- //
// attach：不重发提示词，只监听当前会话的 form.created 与 next.json 变化
// --------------------------------------------------------------------------- //

const ATTACH_POLL_MS = 200;

// attach 遇到 await_user 时与 run 同款处理：缺待拍板则写 pending.json/pending.md，打印问题与 reason
function handleAwaitUserInAttach(repo, next, log) {
  const safeQ = sanitizeWording(next.user_question);
  const safeReason = sanitizeWording(next.reason);
  const prevPending = readPendingDecision(repo);
  const prevData = prevPending.exists && prevPending.ok ? prevPending.data : null;
  const alreadyPending = Boolean(prevData && prevData.status === 'pending');
  if (!alreadyPending) {
    const dec = makeAwaitUserDecision(next);
    const p = writePendingDecision(repo, dec, '循环停在需要你拍板的问题上，回答后循环会自动继续。');
    console.log(`[iter-loop] 已写待拍板文件：${p.json}`);
    console.log(`[iter-loop] 人类可读版：${p.md}`);
  }
  log.info(`status=await_user iteration_id=${next.iteration_id} stage_done=${next.stage_done} next_stage=${next.next_stage} reason=${safeReason} user_question=${safeQ}`);
  console.log(`[iter-loop] 等待用户拍板：${safeQ}`);
  console.log(`[iter-loop] reason：${safeReason}`);
}

async function cmdAttach(flags) {
  const paths = resolvePaths(flags);
  const log = createLogger(uniqueLogFile(paths.loopDir, 'attach'));
  const logErr = log.error;

  let timeoutMin = 240;
  if (hasFlag(flags, 'timeout-min')) {
    const raw = strFlag(flags, 'timeout-min').trim();
    const n = Number(raw);
    if (!raw || !Number.isFinite(n) || n <= 0) {
      logErr(`--timeout-min 需要正数（分钟，可为小数），实际为 ${JSON.stringify(raw)}`);
      return EXIT.FAIL;
    }
    timeoutMin = n;
  }

  let state;
  try {
    state = loadLoopState(paths.loopStateFile, paths.repo);
  } catch (e) {
    logErr(e.message);
    return EXIT.FAIL;
  }
  const sessionId = typeof state.session_id === 'string' ? state.session_id.trim() : '';
  if (!sessionId) {
    logErr(`attach 需要 state.json 中的 session_id（${paths.loopStateFile}）；请先执行 run 或检查循环状态`);
    return EXIT.FAIL;
  }

  const service = resolveService(flags);
  if (!service.url) {
    logErr('无法解析 opencode 服务地址（--api-url / OPENCODE_SERVICE_URL / ~/.local/state/opencode/service.json 均无 url）');
    return EXIT.FAIL;
  }

  const initial = readNextState(paths.stateFile);
  let baseline = initial.ok ? initial.canonical : null;
  if (!initial.ok) {
    if (initial.missing) {
      log.info(`attach 开始时 next.json 不存在（${initial.error}），等待其出现/更新`);
    } else {
      log.fileOnly(`attach 开始时 next.json 无效：${initial.error}；等待修正后自动重读`);
      console.log(`[iter-loop] next.json 无效：${initial.error}；请修正该字段后保存，attach 会继续等待并自动重读`);
    }
  }
  if (initial.ok && initial.warnings && initial.warnings.length) {
    for (const w of initial.warnings) log.info(w);
  }
  log.info(`attach 开始 repo=${paths.repo} session=${sessionId} state=${paths.stateFile} timeout_min=${timeoutMin} log=${log.file}`);

  // 启动时 next.json 已是 await_user：与 run 同款处理（写待拍板、打印问题）并返回 2
  if (initial.ok && initial.data.status === 'await_user') {
    log.info(`attach：next.json 已是 await_user：${printNextSummary(initial.data)}`);
    handleAwaitUserInAttach(paths.repo, initial.data, log);
    return EXIT.AWAIT_USER;
  }

  let resolveDone;
  const donePromise = new Promise((res) => { resolveDone = res; });
  let settled = false;
  const finish = (v) => {
    if (settled) return;
    settled = true;
    resolveDone(v);
  };

  let lastInvalidError = initial.ok ? null : initial.error;
  let lastWarnKey = initial.ok && initial.warnings && initial.warnings.length ? initial.warnings.join(' | ') : null;
  const warnFormOnce = makeFormWarnOnce(logErr);
  let formPollTicks = 0;
  let formPollInFlight = false;
  const checkNext = () => {
    if (settled) return;
    // 每 5 次轮询（约 1 秒）主动补查一次待答表单：SSE 漏推 form.created 时也能捕获
    formPollTicks += 1;
    if (formPollTicks % 5 === 0 && !formPollInFlight) {
      formPollInFlight = true;
      fetchPendingForms(service, sessionId, 5000, warnFormOnce)
        .then((forms) => {
          if (settled) return;
          if (Array.isArray(forms) && forms.length > 0) {
            const form = forms[0];
            log.info(`attach 轮询发现待答表单 session=${sessionId} form=${form.id || ''} title=${form.title || ''}（SSE 补查，不代答，需人工）`);
            finish({ kind: 'form', form });
          }
        })
        .finally(() => { formPollInFlight = false; });
    }
    const st = readNextState(paths.stateFile);
    if (!st.ok) {
      if (st.error !== lastInvalidError) {
        lastInvalidError = st.error;
        log.fileOnly(`next.json 无效: ${st.error}`);
        console.log(`[iter-loop] next.json 无效: ${st.error}（修正并保存后会自动继续等待/读取）`);
      }
      return;
    }
    lastInvalidError = null;
    const warnKey = (st.warnings || []).join(' | ');
    if (warnKey && warnKey !== lastWarnKey) {
      lastWarnKey = warnKey;
      for (const w of st.warnings) log.info(w);
    } else if (!warnKey) {
      lastWarnKey = null;
    }
    if (baseline === null || st.canonical !== baseline) {
      finish({ kind: 'next', data: st.data, awaitUser: st.data.status === 'await_user' });
    }
  };

  const onEvent = (ev) => {
    const sid = eventSessionId(ev);
    if (sid && sid !== sessionId) return;
    if (ev.type !== 'form.created') return;
    const d = ev.data || {};
    const form = isObj(d.form) ? d.form : d;
    log.info(`form.created session=${sessionId} form=${form.id || ''} title=${form.title || ''}（不代答，需人工）`);
    finish({ kind: 'form', form });
  };

  // 启动先查一次待答表单：SSE 只推挂上之后的事件，晚挂上/漏事件时已弹出的问题不会补发
  const startupForms = await fetchPendingForms(service, sessionId, 5000, warnFormOnce);
  if (Array.isArray(startupForms) && startupForms.length > 0) {
    const form = startupForms[0];
    log.info(`attach 启动发现待答表单 session=${sessionId} form=${form.id || ''} title=${form.title || ''}（SSE 补查，不代答，需人工）`);
    finish({ kind: 'form', form });
  }

  let stream = null;
  let timer = null;
  let interval = null;
  if (!settled) {
    stream = new EventStream(service, onEvent, log);
    stream.start();
    const connected = await stream.waitReady(1500);
    if (!connected) logErr('SSE /api/event 未连接：只监听 next.json 变化，收不到 form.created');

    timer = setTimeout(() => finish({ kind: 'timeout' }), Math.round(timeoutMin * 60 * 1000));
    interval = setInterval(checkNext, ATTACH_POLL_MS);
  }
  const winner = await donePromise;
  if (timer) clearTimeout(timer);
  if (interval) clearInterval(interval);
  if (stream) await stream.stop();

  if (winner.kind === 'timeout') {
    logErr(`attach 等待超时（${timeoutMin} 分钟）`);
    console.log(`[iter-loop] attach 等待超时（${timeoutMin} 分钟）`);
    return EXIT.LIMIT;
  }

  if (winner.kind === 'next') {
    log.info(`attach：next.json 已更新：${printNextSummary(winner.data)}`);
    console.log(`[iter-loop] attach：next.json 已更新：${printNextSummary(winner.data)}`);
    if (winner.awaitUser) {
      handleAwaitUserInAttach(paths.repo, winner.data, log);
      return EXIT.AWAIT_USER;
    }
    return EXIT.OK;
  }

  // form.created：与 run 相同处理（不代答，写待拍板文件，退出码 3）
  const form = winner.form || {};
  const fieldsSafe = sanitizeWording(JSON.stringify(form.fields ?? null));
  const cur = readNextState(paths.stateFile);
  const next = cur.ok ? cur.data : { iteration_id: 'IT-000', stage_done: 'S2', next_stage: 'none' };
  const dec = makeFormDecision(form, next);
  const title = dec.question;
  const p = writePendingDecision(paths.repo, dec, '执行会话提出了这个问题，建议按推荐项回答后继续推进。');
  console.log(`[iter-loop] form.created：会话 ${sessionId} 提出了问题，循环器不会代答。`);
  console.log(`[iter-loop] 问题标题：${title}`);
  console.log(`[iter-loop] 问题详情：${fieldsSafe}`);
  console.log(`[iter-loop] 会话 id：${sessionId}`);
  console.log(`[iter-loop] 待拍板文件：${p.json}`);
  console.log(`[iter-loop] 人类可读版：${p.md}`);
  logErr(`需人工处理：form.created session=${sessionId} form=${form.id || ''} title=${title}；已写待拍板文件 ${p.json}`);
  return EXIT.NEED_HUMAN;
}

// --------------------------------------------------------------------------- //
// 入口
// --------------------------------------------------------------------------- //

function usage() {
  console.log(`用法:
  node .opencode/loop/iter-loop.mjs run [选项]
  node .opencode/loop/iter-loop.mjs attach [--timeout-min <n>] [--repo <path>] [--api-url <url>] [--api-password <pw>]
  node .opencode/loop/iter-loop.mjs status [--repo <path>] [--state <next.json>]
  node .opencode/loop/iter-loop.mjs checkpoint create|restore <IT-###> [--repo <path>]
  node .opencode/loop/iter-loop.mjs checkpoint list [--repo <path>]
  node .opencode/loop/iter-loop.mjs decision write --question "..." --options "A|B|C" [--descriptions "..|..|.."] [--costs "..|..|.."] [--recommended 1] [--reason "..."] [--context "..."] [--stage S4] [--iteration IT-007] [--repo <path>]
  node .opencode/loop/iter-loop.mjs decide --choice "<选项标签>" [--note "..."] [--no-resume] [--repo <path>] [run 选项...]
  node .opencode/loop/iter-loop.mjs design-gate <slug> --feature "<一句话需求>" [--design-doc <路径|slug>] [--level L0|L1|L2] [--questions "q1|q2"] [--user-confirmed "<原话要点>"] [--repo <path>]

run 选项:
  --dry-run                只打印将发送的提示词与目标会话，不发任何 API 请求、不写循环状态
  --repo <path>            仓库根（默认脚本上两级）
  --state <next.json>      循环出口（默认 <repo>/.cache/loop/next.json）
  --loop-state <file>      循环状态文件（默认 <repo>/.cache/loop/state.json）
  --pause-file <path>      暂停开关文件（默认 <repo>/.cache/loop/PAUSE）
  --max-prompts <n>        本次运行最多发送提示词数（默认 60，超出退出码 4）
  --max-iterations <n>     最多迭代数（默认 5，超出退出码 4）
  --timeout-min <n>        单条提示词等待上限分钟（默认 240，超时退出码 4）
  --no-auto-approve        遇 permission.asked 不自动批准，退出码 3
  --api-url <url>          覆盖服务地址（> OPENCODE_SERVICE_URL > service.json）
  --api-password <pw>      覆盖服务口令（> OPENCODE_SERVICE_PASSWORD > service.json）
  --session <id>           指定当前会话 id
  --session-iteration <id> 指定当前会话迭代号 IT-###
  --agent <id>             新开会话使用的角色（默认 orchestrator）
  --max-rounds <n>         整轮预算：轮数上限（默认 60）
  --max-minutes <n>        整轮预算：时间上限分钟（默认 480）
  --max-tokens <n>         整轮预算：token 上限（默认 5000000，0=不限）

attach 选项（不重发提示词，只监听当前会话的提问与 next.json 变化）:
  --timeout-min <n>        等待上限分钟（默认 240，支持小数；超时退出码 4）
  --repo / --api-url / --api-password 同 run

退出码: 0 stop/暂停正常结束 | 1 执行失败/状态无效/next.json 未更新/无 state | 2 await_user | 3 需人工 | 4 超时或超上限`);
}

async function main() {
  const argv = process.argv.slice(2);
  const { positionals, flags } = parseArgs(argv);
  const cmd = positionals[0] || '';
  if (hasFlag(flags, 'help') || cmd === 'help' || cmd === '' || cmd === '-h') {
    usage();
    return cmd === '' && !hasFlag(flags, 'help') ? EXIT.FAIL : EXIT.OK;
  }
  if (cmd === 'run') return cmdRun(flags);
  if (cmd === 'attach') return cmdAttach(flags);
  if (cmd === 'status') return cmdStatus(flags);
  if (cmd === 'checkpoint') return cmdCheckpoint(flags, positionals.slice(1));
  if (cmd === 'decision') return cmdDecision(flags, positionals.slice(1));
  if (cmd === 'decide') return cmdDecide(flags);
  if (cmd === 'design-gate') return cmdDesignGate(flags, positionals.slice(1));
  console.error(`[iter-loop] 未知子命令: ${cmd}`);
  usage();
  return EXIT.FAIL;
}

main().then((code) => {
  process.exitCode = code;
}).catch((e) => {
  console.error(`[iter-loop] 未捕获错误: ${e && e.stack ? e.stack : e}`);
  process.exitCode = EXIT.FAIL;
});
