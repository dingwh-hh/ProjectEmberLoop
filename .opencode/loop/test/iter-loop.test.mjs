// iter-loop.test.mjs — 自动迭代循环器验收测试（V1–V10 + 补充）
// 运行：node --test .opencode/loop/test/iter-loop.test.mjs
// 全部使用本地 mock HTTP/SSE 服务与临时目录，不依赖真实模型调用，不改真实仓库文件。

import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';

const TEST_DIR = path.dirname(fileURLToPath(import.meta.url));
const LOOP_DIR = path.resolve(TEST_DIR, '..');
const REPO_ROOT = path.resolve(LOOP_DIR, '..', '..');
const LOOPER = path.join(LOOP_DIR, 'iter-loop.mjs');

// --------------------------------------------------------------------------- //
// 测试工具
// --------------------------------------------------------------------------- //

function cleanEnv(extra = {}) {
  const env = { ...process.env, ...extra };
  if (!('OPENCODE_SERVICE_URL' in extra)) delete env.OPENCODE_SERVICE_URL;
  if (!('OPENCODE_SERVICE_PASSWORD' in extra)) delete env.OPENCODE_SERVICE_PASSWORD;
  return env;
}

async function runCli(args, opts = {}) {
  const child = spawn(process.execPath, [...(opts.nodeArgs || []), LOOPER, ...args], {
    env: cleanEnv(opts.env || {}),
    stdio: ['ignore', 'pipe', 'pipe'],
    cwd: opts.cwd || REPO_ROOT,
  });
  let stdout = '';
  let stderr = '';
  child.stdout.on('data', (d) => { stdout += d.toString('utf8'); });
  child.stderr.on('data', (d) => { stderr += d.toString('utf8'); });
  const timer = setTimeout(() => { try { child.kill(); } catch { /* ignore */ } }, opts.timeout || 30000);
  const status = await new Promise((resolve) => child.on('exit', (code) => resolve(code)));
  clearTimeout(timer);
  return { status, stdout, stderr };
}

function spawnCli(args, opts = {}) {
  const child = spawn(process.execPath, [LOOPER, ...args], {
    env: cleanEnv(opts.env || {}),
    stdio: ['ignore', 'pipe', 'pipe'],
    cwd: opts.cwd || REPO_ROOT,
  });
  let stdout = '';
  let stderr = '';
  child.stdout.on('data', (d) => { stdout += d.toString('utf8'); });
  child.stderr.on('data', (d) => { stderr += d.toString('utf8'); });
  const done = new Promise((resolve) => child.on('exit', (code, signal) => resolve({ status: code, signal, stdout, stderr })));
  return { child, done, getStdout: () => stdout, getStderr: () => stderr };
}

function waitCliDone(proc, ms = 15000) {
  return new Promise((resolve) => {
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      try { proc.child.kill(); } catch { /* ignore */ }
      resolve({ status: 'TIMEOUT', signal: null, stdout: proc.getStdout(), stderr: proc.getStderr() });
    }, ms);
    proc.done.then((r) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve(r);
    });
  });
}

function mkTempRepo(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iter-loop-test-'));
  fs.mkdirSync(path.join(dir, '.cache', 'loop'), { recursive: true });
  t.after(() => { try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* ignore */ } });
  return dir;
}

function makeNext(overrides = {}) {
  return {
    schema: 1,
    updated_at: new Date().toISOString(),
    iteration_id: 'IT-000',
    stage_done: 'S0',
    status: 'continue',
    next_stage: 'S1',
    prompt_file: '.cache/loop/next-prompt.md',
    reason: '进入下一阶段',
    user_question: null,
    ...overrides,
  };
}

function writeNext(repo, next) {
  const file = path.join(repo, '.cache', 'loop', 'next.json');
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(next, null, 2) + '\n', 'utf8');
  return file;
}

function writeLoopState(repo, state) {
  const file = path.join(repo, '.cache', 'loop', 'state.json');
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(state, null, 2) + '\n', 'utf8');
  return file;
}

function readLoopState(repo) {
  return JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'state.json'), 'utf8'));
}

function writePrompt(repo, text, rel = '.cache/loop/next-prompt.md') {
  const file = path.join(repo, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text, 'utf8');
  return file;
}

function listFiles(dir, base = dir) {
  const out = [];
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    const st = fs.statSync(full);
    if (st.isDirectory()) out.push(...listFiles(full, base));
    else out.push(path.relative(base, full).replace(/\\/g, '/'));
  }
  return out.sort();
}

function snapshotOutsideLoopCache(dir) {
  const snap = {};
  for (const rel of listFiles(dir)) {
    if (rel.startsWith('.cache/loop/')) continue;
    snap[rel] = fs.readFileSync(path.join(dir, rel), 'utf8');
  }
  return snap;
}

function extractPrompt(stdout) {
  const begin = '----- PROMPT BEGIN -----\n';
  const end = '----- PROMPT END -----';
  const i = stdout.indexOf(begin);
  const j = stdout.indexOf(end);
  if (i < 0 || j < 0) return null;
  return stdout.slice(i + begin.length, j).replace(/\r?\n$/, '\n');
}

// --------------------------------------------------------------------------- //
// 本地 mock HTTP/SSE 服务
// --------------------------------------------------------------------------- //

async function createMockServer(t) {
  const state = {
    password: 'secret',
    requests: [],
    sessions: [],
    prompts: [],
    permissionReplies: [],
    formReplies: [],
    formQueries: [],
    formsFor: null, // (sessionId) => 数组 | { status, body } | { data }
    interrupts: [],
    sseClients: new Set(),
    sseWaiters: [],
    idleSessions: new Set(),
    waiters: new Map(),
    permissionWaiters: new Map(),
    promptWaiters: [],
    sessionSeq: 0,
    onPrompt: null,
    contextFor: null,
    jobsFor: null,
  };

  const authOk = (req) => {
    const want = 'Basic ' + Buffer.from(`opencode:${state.password}`, 'utf8').toString('base64');
    return req.headers.authorization === want;
  };

  const mock = {
    state,
    url: '',
    emit(ev) {
      const payload = 'data: ' + JSON.stringify(ev) + '\n\n';
      for (const c of state.sseClients) {
        try { c.res.write(payload); } catch { /* ignore */ }
      }
    },
    markIdle(sessionId) {
      state.idleSessions.add(sessionId);
      const list = state.waiters.get(sessionId) || [];
      state.waiters.delete(sessionId);
      for (const { res } of list) {
        try {
          if (!res.writableEnded) { res.writeHead(204); res.end(); }
        } catch { /* ignore */ }
      }
      mock.emit({ type: 'session.idle', data: { sessionID: sessionId } });
    },
    waitForSseClients(n = 1) {
      if (state.sseClients.size >= n) return Promise.resolve();
      return new Promise((resolve) => state.sseWaiters.push({ n, resolve }));
    },
    waitForPromptCount(n) {
      if (state.prompts.length >= n) return Promise.resolve();
      return new Promise((resolve) => state.promptWaiters.push({ count: n, resolve }));
    },
    waitForPermissionReply(requestId) {
      return new Promise((resolve) => {
        const list = state.permissionWaiters.get(requestId) || [];
        list.push(resolve);
        state.permissionWaiters.set(requestId, list);
      });
    },
  };

  const server = http.createServer(async (req, res) => {
    const u = new URL(req.url, 'http://127.0.0.1');
    const method = req.method || 'GET';
    let pathname = u.pathname;
    try { pathname = decodeURIComponent(pathname); } catch { /* keep */ }

    if (pathname === '/api/event' && method === 'GET') {
      if (!authOk(req)) { res.writeHead(401); res.end(); return; }
      res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', Connection: 'keep-alive' });
      res.flushHeaders();
      res.write('data: ' + JSON.stringify({ type: 'server.connected', data: {} }) + '\n\n');
      const client = { res };
      state.sseClients.add(client);
      for (const w of state.sseWaiters.slice()) {
        if (state.sseClients.size >= w.n) {
          state.sseWaiters.splice(state.sseWaiters.indexOf(w), 1);
          w.resolve();
        }
      }
      req.on('close', () => state.sseClients.delete(client));
      return;
    }

    let bodyText = '';
    for await (const chunk of req) bodyText += chunk.toString('utf8');
    let body = null;
    if (bodyText) { try { body = JSON.parse(bodyText); } catch { /* ignore */ } }
    state.requests.push({ method, path: pathname, body });

    if (!authOk(req)) {
      res.writeHead(401, { 'Content-Type': 'application/json' });
      res.end('{"error":"unauthorized"}');
      return;
    }
    const sendJson = (code, obj) => {
      res.writeHead(code, { 'Content-Type': 'application/json' });
      res.end(obj === undefined ? '' : JSON.stringify(obj));
    };
    const sendNoContent = () => { res.writeHead(204); res.end(); };

    if (pathname === '/api/session' && method === 'POST') {
      const id = `ses_mock_${++state.sessionSeq}`;
      state.sessions.push({ id, body });
      sendJson(200, { data: { id } });
      return;
    }
    let m;
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/prompt$/)) && method === 'POST') {
      const sessionId = m[1];
      const text = body && typeof body.text === 'string' ? body.text : '';
      state.prompts.push({ sessionId, text });
      sendJson(200, { data: {} });
      const idx = state.prompts.length - 1;
      for (const w of state.promptWaiters.slice()) {
        if (state.prompts.length >= w.count) {
          state.promptWaiters.splice(state.promptWaiters.indexOf(w), 1);
          w.resolve();
        }
      }
      const handler = state.onPrompt || (async ({ sessionId: sid }) => { mock.markIdle(sid); });
      Promise.resolve()
        .then(() => handler({ sessionId, text, index: idx, server: mock, state }))
        .catch(() => { /* ignore */ });
      return;
    }
    if ((m = pathname.match(/^\/api\/experimental\/session\/([^/]+)\/wait$/)) && method === 'POST') {
      const sessionId = m[1];
      if (state.idleSessions.has(sessionId)) { sendNoContent(); return; }
      const entry = { res };
      const list = state.waiters.get(sessionId) || [];
      list.push(entry);
      state.waiters.set(sessionId, list);
      req.on('close', () => {
        const cur = state.waiters.get(sessionId) || [];
        const i = cur.indexOf(entry);
        if (i >= 0) cur.splice(i, 1);
      });
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/context$/)) && method === 'GET') {
      const sessionId = m[1];
      const n = state.prompts.filter((p) => p.sessionId === sessionId).length || 1;
      const data = state.contextFor
        ? state.contextFor(sessionId, n)
        : [{ type: 'assistant', tokens: { input: 100 * n, output: 20 * n } }];
      sendJson(200, { data });
      return;
    }
    if (pathname === '/api/experimental/job' && method === 'GET') {
      const sid = u.searchParams.get('sessionID') || '';
      const status = u.searchParams.get('status') || '';
      const data = typeof state.jobsFor === 'function' ? state.jobsFor(sid, status) : [];
      sendJson(200, { data });
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/permission\/([^/]+)\/reply$/)) && method === 'POST') {
      const sessionId = m[1];
      const requestId = m[2];
      state.permissionReplies.push({ sessionId, requestId, body });
      sendNoContent();
      const list = state.permissionWaiters.get(requestId) || [];
      state.permissionWaiters.delete(requestId);
      for (const resolve of list) resolve(body);
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/form\/([^/]+)\/reply$/)) && method === 'POST') {
      state.formReplies.push({ sessionId: m[1], formId: m[2], body });
      sendNoContent();
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/form$/)) && method === 'GET') {
      const sessionId = m[1];
      state.formQueries.push({ sessionId });
      const r = typeof state.formsFor === 'function' ? state.formsFor(sessionId) : null;
      if (r && !Array.isArray(r) && typeof r === 'object' && r.status && r.status !== 200) {
        sendJson(r.status, r.body === undefined ? { error: 'mock form error' } : r.body);
        return;
      }
      const data = Array.isArray(r) ? r : (r && Array.isArray(r.data) ? r.data : []);
      sendJson(200, { data });
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/interrupt$/)) && method === 'POST') {
      state.interrupts.push({ sessionId: m[1], body });
      sendNoContent();
      return;
    }
    sendJson(404, { error: 'not found' });
  });

  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const port = server.address().port;
  mock.url = `http://127.0.0.1:${port}`;

  t.after(async () => {
    for (const c of state.sseClients) { try { c.res.destroy(); } catch { /* ignore */ } }
    state.sseClients.clear();
    try { server.closeAllConnections(); } catch { /* ignore */ }
    await new Promise((resolve) => server.close(() => resolve()));
  });

  return mock;
}

function apiArgs(mock) {
  return ['--api-url', mock.url, '--api-password', 'secret'];
}

// 用 --import 预加载模拟 Node 全局 fetch（undici）默认 headersTimeout=300s：
// 非 SSE 请求若在 timeoutMs 内未拿到响应头，即以 UND_ERR_HEADERS_TIMEOUT 失败（与生产日志同形）。
// 真实值 300s 单测等不起，故缩小到毫秒级；等待请求走 node:http 的实现不受该模拟影响。
function writeFetchHeadersTimeoutPreload(t, timeoutMs) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iter-loop-preload-'));
  t.after(() => { try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* ignore */ } });
  const file = path.join(dir, 'fetch-headers-timeout.mjs');
  const code = `
const origFetch = globalThis.fetch;
const HEADERS_TIMEOUT_MS = ${Number(timeoutMs)};
globalThis.fetch = (input, init) => {
  const url = typeof input === 'string' ? input : (input && input.url) || '';
  if (url.includes('/api/event')) return origFetch(input, init);
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      const cause = Object.assign(new Error('Headers Timeout Error'), { code: 'UND_ERR_HEADERS_TIMEOUT' });
      reject(Object.assign(new Error('fetch failed'), { cause }));
    }, HEADERS_TIMEOUT_MS);
    origFetch(input, init).then(
      (res) => { clearTimeout(timer); resolve(res); },
      (err) => { clearTimeout(timer); reject(err); },
    );
  });
};
`;
  fs.writeFileSync(file, code, 'utf8');
  return file;
}

// --------------------------------------------------------------------------- //
// V1 dry-run
// --------------------------------------------------------------------------- //

test('V1 run --dry-run 打印提示词与目标会话、不发 API 请求、不改文件', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  const prompt = '# S1 调研\n\n请调研现状并列出缺口。\n第二行保留空格  \n';
  writePrompt(repo, prompt);
  writeNext(repo, makeNext());
  writeLoopState(repo, {
    schema: 1,
    session_id: 'ses_existing',
    session_iteration_id: 'IT-000',
    prompts_sent: 0,
    rounds_used: 0,
    iteration_ids: ['IT-000'],
    tokens: { input: 0, output: 0, total: 0 },
    round_started_at: new Date().toISOString(),
  });
  const before = snapshotOutsideLoopCache(repo);
  const stateBefore = fs.readFileSync(path.join(repo, '.cache', 'loop', 'state.json'), 'utf8');

  const r = await runCli(['run', '--dry-run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stderr + r.stdout);
  assert.ok(r.stdout.includes('dry-run 目标会话：当前会话 ses_existing'), r.stdout);
  assert.ok(r.stdout.includes('same-session'), r.stdout);
  assert.equal(extractPrompt(r.stdout), prompt);
  assert.equal(mock.state.requests.length, 0, 'dry-run 不得发任何 API 请求');
  assert.deepEqual(snapshotOutsideLoopCache(repo), before);
  assert.equal(fs.readFileSync(path.join(repo, '.cache', 'loop', 'state.json'), 'utf8'), stateBefore, 'dry-run 不写循环状态');
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  assert.equal(logs.length, 1);
});

// --------------------------------------------------------------------------- //
// V2 路由与提示词逐字一致
// --------------------------------------------------------------------------- //

test('V2 同号 iteration_id 目标当前会话、不同号标注新开会话、内容与 next-prompt.md 逐字一致', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  const prompt = '# S2 设计与需求\n\n- 条目一：保留 `code` 与 **加粗**\n- 空行下面\n\n最后一行无缩进\n';
  writePrompt(repo, prompt);
  writeLoopState(repo, {
    schema: 1,
    session_id: 'ses_same',
    session_iteration_id: 'IT-000',
    prompts_sent: 1,
    rounds_used: 1,
    iteration_ids: ['IT-000'],
    tokens: { input: 0, output: 0, total: 0 },
    round_started_at: new Date().toISOString(),
  });

  writeNext(repo, makeNext({ iteration_id: 'IT-000', stage_done: 'S1', next_stage: 'S2' }));
  const same = await runCli(['run', '--dry-run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(same.status, 0, same.stderr);
  assert.ok(same.stdout.includes('当前会话 ses_same'), same.stdout);
  assert.ok(same.stdout.includes('same-session'), same.stdout);
  assert.equal(extractPrompt(same.stdout), prompt);

  writeNext(repo, makeNext({ iteration_id: 'IT-001', stage_done: 'S1', next_stage: 'S2' }));
  const diff = await runCli(['run', '--dry-run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(diff.status, 0, diff.stderr);
  assert.ok(diff.stdout.includes('新开会话'), diff.stdout);
  assert.ok(diff.stdout.includes('new-session'), diff.stdout);
  assert.ok(diff.stdout.includes('agent=orchestrator'), diff.stdout);
  assert.ok(!diff.stdout.includes('当前会话 ses_same'), diff.stdout);
  assert.equal(extractPrompt(diff.stdout), prompt);
  assert.equal(mock.state.requests.length, 0, 'dry-run 不得发任何 API 请求');
});

// --------------------------------------------------------------------------- //
// V3 服务不可用
// --------------------------------------------------------------------------- //

test('V3 服务不可用 → 连接失败、日志写入、退出码 1', async (t) => {
  const repo = mkTempRepo(t);
  writePrompt(repo, 'PROMPT-V3\n');
  writeNext(repo, makeNext());
  const r = await runCli(['run', '--repo', repo], {
    env: { OPENCODE_SERVICE_URL: 'http://127.0.0.1:9', OPENCODE_SERVICE_PASSWORD: 'x' },
  });
  assert.equal(r.status, 1, r.stdout + r.stderr);
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  assert.equal(logs.length, 1);
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(/连接 opencode 服务失败|创建会话失败|执行失败|prompt 投递失败/.test(logText), logText);
  assert.ok(/ECONNREFUSED|fetch failed|连接/.test(logText + r.stderr + r.stdout), logText + r.stderr);
});

// --------------------------------------------------------------------------- //
// V4 只读约束
// --------------------------------------------------------------------------- //

test('V4 跑完一轮 git status 仅 .cache/loop 日志、version.json 的 updated_at 未变', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  const version = { schema_version: 1, project: 'Test', updated_at: '2026-12-29T10:00:00+08:00' };
  fs.writeFileSync(path.join(repo, 'version.json'), JSON.stringify(version, null, 2) + '\n', 'utf8');
  fs.writeFileSync(path.join(repo, '.gitignore'), '.cache/\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'keep.txt'), 'keep\n', 'utf8');
  const git = (args) => spawnSync('git', args, { cwd: repo, encoding: 'utf8' });
  assert.equal(git(['init', '-q']).status, 0);
  git(['config', 'user.name', 'test']);
  git(['config', 'user.email', 'test@local']);
  git(['config', 'core.autocrlf', 'false']);
  assert.equal(git(['add', '.gitignore', 'version.json', 'keep.txt']).status, 0);
  assert.equal(git(['commit', '-q', '-m', 'init']).status, 0);

  writePrompt(repo, 'PROMPT-V4\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    const done = makeNext({ stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done' });
    fs.writeFileSync(nextFile, JSON.stringify(done, null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  const porcelain = git(['status', '--porcelain']).stdout;
  assert.equal(porcelain.trim(), '', `git status 应无业务改动，实际:\n${porcelain}`);
  const versionAfter = JSON.parse(fs.readFileSync(path.join(repo, 'version.json'), 'utf8'));
  assert.equal(versionAfter.updated_at, '2026-12-29T10:00:00+08:00');
  assert.equal(versionAfter.updated_at, version.updated_at);
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  assert.equal(logs.length, 1);
  const ignored = git(['status', '--porcelain', '--ignored']).stdout;
  assert.ok(ignored.includes('.cache/'), ignored);
});

// --------------------------------------------------------------------------- //
// V5 退出码 2 / 0 / 1
// --------------------------------------------------------------------------- //

test('V5 await_user → 2，stop → 0，删除 next.json → 1', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'S2', user_question: '这一轮先做哪个方向？', reason: '需要用户选方向',
  }));
  const awaitR = await runCli(['run', '--repo', repo]);
  assert.equal(awaitR.status, 2, awaitR.stdout + awaitR.stderr);
  assert.ok(awaitR.stdout.includes('这一轮先做哪个方向？'), awaitR.stdout);

  writeNext(repo, makeNext({
    status: 'stop', prompt_file: null, next_stage: 'none', user_question: null, reason: '已达交付终点',
  }));
  const stopR = await runCli(['run', '--repo', repo]);
  assert.equal(stopR.status, 0, stopR.stdout + stopR.stderr);

  fs.unlinkSync(path.join(repo, '.cache', 'loop', 'next.json'));
  const missingR = await runCli(['run', '--repo', repo]);
  assert.equal(missingR.status, 1, missingR.stdout + missingR.stderr);
});

test('V5 补充：next.json 字段无效（schema≠1）→ 退出码 1', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({ schema: 2 }));
  const r = await runCli(['run', '--repo', repo]);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.ok(/schema/.test(r.stderr + r.stdout), r.stderr + r.stdout);
});

// --------------------------------------------------------------------------- //
// V6 form.created 硬闸门
// --------------------------------------------------------------------------- //

test('V6 form.created 不代答、打印问题与会话 id、退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-V6\n');
  writeNext(repo, makeNext());
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({
      type: 'form.created',
      data: {
        form: {
          id: 'form_1',
          sessionID: sessionId,
          title: '这一轮先做哪个方向？',
          fields: [{ name: 'direction', type: 'select', options: ['战斗手感（推荐）', '关卡内容'] }],
        },
      },
    });
  };

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('这一轮先做哪个方向？'), r.stdout);
  assert.ok(r.stdout.includes('ses_mock_1'), r.stdout);
  assert.equal(mock.state.formReplies.length, 0, '绝不得代答 form');
  assert.ok(!mock.state.requests.some((q) => q.path.includes('/form/') && q.path.endsWith('/reply')), JSON.stringify(mock.state.requests));
  assert.equal(mock.state.interrupts.length, 0);
});

// --------------------------------------------------------------------------- //
// V7 next.json 未更新 / --max-prompts
// --------------------------------------------------------------------------- //

test('V7 next.json 发送前后完全相同 → 退出码 1', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-V7A\n');
  writeNext(repo, makeNext());
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.ok(/未更新/.test(r.stderr + r.stdout), r.stderr + r.stdout);
  assert.equal(mock.state.prompts.length, 1);
});

test('V7 --max-prompts 1 跑两阶段 → 第二轮未发送、退出码 4', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-V7B\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId, index }) => {
    if (index === 0) {
      fs.writeFileSync(nextFile, JSON.stringify(makeNext({ stage_done: 'S1', next_stage: 'S2', reason: '进入 S2' }), null, 2) + '\n', 'utf8');
    }
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, '--max-prompts', '1', ...apiArgs(mock)]);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1, '第二轮不得发送');
  assert.ok(/max-prompts/.test(r.stderr + r.stdout), r.stderr + r.stdout);
});

// --------------------------------------------------------------------------- //
// V8 中断续跑
// --------------------------------------------------------------------------- //

test('V8 中断后再次 run → 从断点续跑、不重发已完成阶段提示词', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  const promptFile = writePrompt(repo, 'STAGE-1 PROMPT\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  let hangStage2 = true;

  mock.state.onPrompt = async ({ sessionId, index }) => {
    if (index === 0) {
      fs.writeFileSync(promptFile, 'STAGE-2 PROMPT\n', 'utf8');
      fs.writeFileSync(nextFile, JSON.stringify(makeNext({ stage_done: 'S1', next_stage: 'S2', reason: 'S1 完成' }), null, 2) + '\n', 'utf8');
      mock.markIdle(sessionId);
      return;
    }
    if (hangStage2) return; // 模拟第二阶段卡住，等待进程被中断
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      stage_done: 'S2', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };

  const first = spawnCli(['run', '--repo', repo, ...apiArgs(mock)]);
  await mock.waitForPromptCount(2);
  first.child.kill();
  await first.done;
  assert.equal(mock.state.prompts.length, 2, '首次运行应已发送 S1 与 S2 提示词');
  assert.equal(mock.state.prompts[0].text, 'STAGE-1 PROMPT\n');
  assert.equal(mock.state.prompts[1].text, 'STAGE-2 PROMPT\n');

  hangStage2 = false;
  const beforeResume = mock.state.prompts.length;
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const resumed = mock.state.prompts.slice(beforeResume);
  assert.equal(resumed.length, 1, '续跑只应发送第二阶段提示词');
  assert.equal(resumed[0].text, 'STAGE-2 PROMPT\n');
  const stage1Count = mock.state.prompts.filter((p) => p.text === 'STAGE-1 PROMPT\n').length;
  assert.equal(stage1Count, 1, '已完成的阶段提示词不得重发');
  const st = readLoopState(repo);
  assert.equal(st.prompts_sent, 2);
  assert.equal(st.rounds_used, 2);
  assert.equal(st.inflight, null);
});

test('V8 补充：inflight 阶段出口已更新时视为已完成、不重发旧提示词', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'STAGE-2 PROMPT\n');
  const current = makeNext({ stage_done: 'S1', next_stage: 'S2', reason: 'S1 完成' });
  writeNext(repo, current);
  const oldState = makeNext({ stage_done: 'S0', next_stage: 'S1', reason: '旧出口' });
  const crypto = await import('node:crypto');
  const sha = (s) => crypto.createHash('sha256').update(s, 'utf8').digest('hex');
  const canon = (v) => {
    if (v === null || typeof v !== 'object') return JSON.stringify(v);
    if (Array.isArray(v)) return '[' + v.map(canon).join(',') + ']';
    return '{' + Object.keys(v).sort().map((k) => JSON.stringify(k) + ':' + canon(v[k])).join(',') + '}';
  };
  writeLoopState(repo, {
    schema: 1,
    session_id: 'ses_recover',
    session_iteration_id: 'IT-000',
    prompts_sent: 0,
    rounds_used: 0,
    iteration_ids: ['IT-000'],
    tokens: { input: 0, output: 0, total: 0 },
    round_started_at: new Date().toISOString(),
    inflight: {
      iteration_id: 'IT-000', stage_done: 'S0', next_stage: 'S1', prompt_file: '.cache/loop/next-prompt.md',
      prompt_sha256: 'x', state_canonical_sha256: sha(canon(oldState)), session_id: 'ses_recover', started_at: new Date().toISOString(),
    },
  });
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      stage_done: 'S2', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(mock.state.prompts[0].text, 'STAGE-2 PROMPT\n');
  assert.equal(readLoopState(repo).prompts_sent, 2);
});

// --------------------------------------------------------------------------- //
// V9 整轮预算与暂停开关
// --------------------------------------------------------------------------- //

test('V9 轮数上限 1 → 跑完 1 轮停止、退出码 4', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-V9A\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({ stage_done: 'S1', next_stage: 'S2', reason: '进入 S2' }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, '--max-rounds', '1', ...apiArgs(mock)]);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(readLoopState(repo).rounds_used, 1);
});

test('V9 暂停开关（文件 / 状态字段）→ 不发提示词、无 API 请求、退出码 0', async (t) => {
  const repoA = mkTempRepo(t);
  const mockA = await createMockServer(t);
  writePrompt(repoA, 'PROMPT-PAUSE\n');
  writeNext(repoA, makeNext());
  fs.writeFileSync(path.join(repoA, '.cache', 'loop', 'PAUSE'), 'paused\n', 'utf8');
  const rA = await runCli(['run', '--repo', repoA, ...apiArgs(mockA)]);
  assert.equal(rA.status, 0, rA.stdout + rA.stderr);
  assert.equal(mockA.state.requests.length, 0, '暂停时不得发任何 API 请求');
  assert.equal(mockA.state.prompts.length, 0);

  const repoB = mkTempRepo(t);
  const mockB = await createMockServer(t);
  writePrompt(repoB, 'PROMPT-PAUSE2\n');
  writeNext(repoB, makeNext());
  writeLoopState(repoB, { schema: 1, paused: true, tokens: { input: 0, output: 0, total: 0 }, round_started_at: new Date().toISOString() });
  const rB = await runCli(['run', '--repo', repoB, ...apiArgs(mockB)]);
  assert.equal(rB.status, 0, rB.stdout + rB.stderr);
  assert.equal(mockB.state.requests.length, 0);
  assert.equal(mockB.state.prompts.length, 0);
});

test('V9 整轮预算：token / 时间 / 迭代数超限 → 不发提示词、退出码 4', async (t) => {
  // token 预算（状态里已累计超限）
  const repoA = mkTempRepo(t);
  const mockA = await createMockServer(t);
  writePrompt(repoA, 'P\n');
  writeNext(repoA, makeNext());
  writeLoopState(repoA, {
    schema: 1, prompts_sent: 0, rounds_used: 0, iteration_ids: ['IT-000'],
    tokens: { input: 100, output: 60, total: 160 }, round_started_at: new Date().toISOString(),
  });
  const rA = await runCli(['run', '--repo', repoA, '--max-tokens', '150', ...apiArgs(mockA)]);
  assert.equal(rA.status, 4, rA.stdout + rA.stderr);
  assert.equal(mockA.state.requests.length, 0);

  // 时间预算
  const repoB = mkTempRepo(t);
  const mockB = await createMockServer(t);
  writePrompt(repoB, 'P\n');
  writeNext(repoB, makeNext());
  writeLoopState(repoB, {
    schema: 1, prompts_sent: 0, rounds_used: 0, iteration_ids: ['IT-000'],
    tokens: { input: 0, output: 0, total: 0 }, round_started_at: '2020-01-01T00:00:00+08:00',
  });
  const rB = await runCli(['run', '--repo', repoB, '--max-minutes', '1', ...apiArgs(mockB)]);
  assert.equal(rB.status, 4, rB.stdout + rB.stderr);
  assert.equal(mockB.state.requests.length, 0);

  // 迭代数上限（--max-iterations 默认 5，已有 5 个迭代，新迭代 IT-006）
  const repoC = mkTempRepo(t);
  const mockC = await createMockServer(t);
  writePrompt(repoC, 'P\n');
  writeNext(repoC, makeNext({ iteration_id: 'IT-006' }));
  writeLoopState(repoC, {
    schema: 1, prompts_sent: 5, rounds_used: 5, iteration_ids: ['IT-001', 'IT-002', 'IT-003', 'IT-004', 'IT-005'],
    tokens: { input: 0, output: 0, total: 0 }, round_started_at: new Date().toISOString(),
  });
  const rC = await runCli(['run', '--repo', repoC, ...apiArgs(mockC)]);
  assert.equal(rC.status, 4, rC.stdout + rC.stderr);
  assert.equal(mockC.state.requests.length, 0);
});

test('V9 补充：一轮后 token 累计超预算 → 第二轮不发送、退出码 4', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-TOKEN\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.contextFor = () => [{ type: 'assistant', tokens: { input: 200, output: 50 } }];
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({ stage_done: 'S1', next_stage: 'S2', reason: '进入 S2' }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, '--max-tokens', '150', ...apiArgs(mock)]);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(readLoopState(repo).tokens.total, 250);
});

// --------------------------------------------------------------------------- //
// V10 checkpoint
// --------------------------------------------------------------------------- //

test('V10 checkpoint create 后改文件再 restore → 该文件回到检查点内容、其他文件未变', async (t) => {
  const repo = mkTempRepo(t);
  const git = (args) => spawnSync('git', args, { cwd: repo, encoding: 'utf8' });
  assert.equal(git(['init', '-q']).status, 0);
  git(['config', 'user.name', 'test']);
  git(['config', 'user.email', 'test@local']);
  git(['config', 'core.autocrlf', 'false']);
  fs.writeFileSync(path.join(repo, 'a.txt'), 'base a\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'b.txt'), 'base b\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'c.txt'), 'base c\n', 'utf8');
  fs.writeFileSync(path.join(repo, '.gitignore'), '.cache/\n', 'utf8');
  git(['add', 'a.txt', 'b.txt', 'c.txt', '.gitignore']);
  assert.equal(git(['commit', '-q', '-m', 'init']).status, 0);

  // 检查点前：a.txt 有未提交改动；keep-me.txt 是检查点前已存在的未跟踪文件
  fs.writeFileSync(path.join(repo, 'a.txt'), 'checkpoint a\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'keep-me.txt'), 'keep\n', 'utf8');

  const create = await runCli(['checkpoint', 'create', 'IT-001', '--repo', repo]);
  assert.equal(create.status, 0, create.stdout + create.stderr);
  assert.ok(create.stdout.includes('refs/checkpoints/IT-001'), create.stdout);
  assert.equal(git(['rev-parse', '--verify', 'refs/checkpoints/IT-001']).status, 0);
  assert.ok(fs.existsSync(path.join(repo, '.cache', 'checkpoints', 'IT-001.status')));
  assert.ok(fs.existsSync(path.join(repo, '.cache', 'checkpoints', 'IT-001.diffstat')));

  // 检查点后：改 a.txt、新增未跟踪文件、新增已暂存文件；b.txt/c.txt 不变
  fs.writeFileSync(path.join(repo, 'a.txt'), 'after a\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'new-after.txt'), 'new\n', 'utf8');
  fs.writeFileSync(path.join(repo, 'staged-new.txt'), 'staged\n', 'utf8');
  git(['add', 'staged-new.txt']);

  const restore = await runCli(['checkpoint', 'restore', 'IT-001', '--repo', repo]);
  assert.equal(restore.status, 0, restore.stdout + restore.stderr);
  assert.equal(fs.readFileSync(path.join(repo, 'a.txt'), 'utf8'), 'checkpoint a\n');
  assert.equal(fs.readFileSync(path.join(repo, 'b.txt'), 'utf8'), 'base b\n');
  assert.equal(fs.readFileSync(path.join(repo, 'c.txt'), 'utf8'), 'base c\n');
  assert.equal(fs.existsSync(path.join(repo, 'new-after.txt')), false, '检查点后新增的未跟踪文件应删除');
  assert.equal(fs.existsSync(path.join(repo, 'staged-new.txt')), false, '检查点后新增的已暂存文件应删除');
  assert.equal(fs.existsSync(path.join(repo, 'keep-me.txt')), true, '检查点前已存在的未跟踪文件应保留');
  assert.equal(fs.readFileSync(path.join(repo, 'keep-me.txt'), 'utf8'), 'keep\n');
  const staged = git(['diff', '--cached', '--name-only']).stdout.trim();
  assert.equal(staged, '', '暂存区不应残留新增文件');
  assert.equal(git(['rev-parse', '--verify', 'refs/checkpoints/IT-001']).status, 0, '恢复后检查点 ref 保留');
});

// --------------------------------------------------------------------------- //
// 补充：硬闸门 permission.asked 与 status
// --------------------------------------------------------------------------- //

test('补充：permission.asked 默认回复 once 并写日志，提示词正常完成', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-PERM\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({ type: 'permission.asked', data: { id: 'perm_1', sessionID: sessionId, action: 'shell', resources: ['echo hi'] } });
    await mock.waitForPermissionReply('perm_1');
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.permissionReplies.length, 1);
  assert.deepEqual(mock.state.permissionReplies[0].body, { decision: 'once' });
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(logText.includes('permission.asked'), logText);
  assert.ok(logText.includes('decision=once'), logText);
});

test('补充：--no-auto-approve 遇 permission.asked 不回复、退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-NOPERM\n');
  writeNext(repo, makeNext());
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({ type: 'permission.asked', data: { id: 'perm_2', sessionID: sessionId, action: 'shell', resources: ['rm -rf x'] } });
  };
  const r = await runCli(['run', '--repo', repo, '--no-auto-approve', ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  assert.equal(mock.state.permissionReplies.length, 0, '不得自动回复 permission');
  assert.ok(r.stdout.includes('ses_mock_1'), r.stdout);
});

test('补充：status 查看出口与循环状态', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({ status: 'await_user', prompt_file: null, user_question: '选哪个方向？' }));
  const r = await runCli(['status', '--repo', repo]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('status= await_user'), r.stdout);
  assert.ok(r.stdout.includes('user_question= 选哪个方向？'), r.stdout);
  assert.ok(r.stdout.includes('iteration_id= IT-000'), r.stdout);
  fs.unlinkSync(path.join(repo, '.cache', 'loop', 'next.json'));
  const missing = await runCli(['status', '--repo', repo]);
  assert.equal(missing.status, 1);
});

test('补充：prompt_file 缺省为 .cache/loop/next-prompt.md', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'DEFAULT PROMPT\n');
  writeNext(repo, makeNext({ prompt_file: undefined }));
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts[0].text, 'DEFAULT PROMPT\n');
});

// --------------------------------------------------------------------------- //
// 补充：等待会话不受全局 fetch 默认 300s 响应头超时（UND_ERR_HEADERS_TIMEOUT）约束
// --------------------------------------------------------------------------- //

test('补充：等待会话响应头延迟超过 fetch headersTimeout 窗口仍能等空闲并正常完成', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-LONG-WAIT\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  const WAIT_HEADER_DELAY_MS = 900;

  const preload = writeFetchHeadersTimeoutPreload(t, 300);
  mock.state.onPrompt = async ({ sessionId }) => {
    // 会话空闲前不写任何响应字节：/wait 端点响应头延迟 900ms（> 模拟的 300ms headersTimeout）
    await new Promise((resolve) => setTimeout(resolve, WAIT_HEADER_DELAY_MS));
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)], {
    nodeArgs: ['--import', pathToFileURL(preload).href],
  });
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(mock.state.interrupts.length, 0, '不得因等待失败而中断会话');
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(!logText.includes('UND_ERR_HEADERS_TIMEOUT'), logText);
  assert.ok(logText.includes('提示词完成'), logText);
});

// --------------------------------------------------------------------------- //
// 补充：/wait 返回后仍有运行中的后台子代理 → 继续等待，子代理结束且 next.json 更新后才退出 0
// --------------------------------------------------------------------------- //

test('补充：/wait 返回后 context 仍有 running 的 subagent → 继续等待直到子代理完成、next.json 更新后退出 0', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-BG-SUBAGENT\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  let bgDone = false;

  mock.state.onPrompt = async ({ sessionId }) => {
    // 派发后台子代理后会话立刻空闲：/wait 第一次立即返回，此时子代理仍在运行
    mock.markIdle(sessionId);
    const timer = setTimeout(() => {
      bgDone = true;
      fs.writeFileSync(nextFile, JSON.stringify(makeNext({
        stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
      }), null, 2) + '\n', 'utf8');
      mock.markIdle(sessionId);
    }, 200);
    t.after(() => clearTimeout(timer));
  };
  mock.state.contextFor = () => [{
    type: 'assistant',
    tokens: { input: 100, output: 20 },
    content: [{
      type: 'tool',
      name: 'subagent',
      state: bgDone ? { status: 'completed' } : { status: 'running' },
    }],
  }];

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(mock.state.interrupts.length, 0);
  assert.equal(readLoopState(repo).prompts_sent, 1);
  const contextReqs = mock.state.requests.filter((q) => q.path.endsWith('/context')).length;
  assert.ok(contextReqs >= 3, `应多次读取 context 确认子代理是否结束，实际 ${contextReqs} 次`);
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(logText.includes('仍有运行中的后台子代理，继续等待'), logText);
  assert.ok(logText.includes('提示词完成'), logText);
});

test('补充：后台子代理（工具已 completed、任务仍在 running）→ 查后台任务列表继续等待，全部结束后退出 0', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-BG-JOB\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  let bgDone = false;
  const jobQueries = [];

  mock.state.onPrompt = async ({ sessionId }) => {
    mock.markIdle(sessionId);
    const timer = setTimeout(() => {
      bgDone = true;
      fs.writeFileSync(nextFile, JSON.stringify(makeNext({
        stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
      }), null, 2) + '\n', 'utf8');
      mock.markIdle(sessionId);
    }, 200);
    t.after(() => clearTimeout(timer));
  };
  // 与真实服务 2.6.7 一致：后台 subagent 工具调用立即 completed，metadata.status 是派发时快照（结束后不回写）
  mock.state.contextFor = () => [{
    type: 'assistant',
    tokens: { input: 100, output: 20 },
    content: [{
      type: 'tool',
      name: 'subagent',
      state: { status: 'completed', metadata: { sessionID: 'ses_child_bg', status: 'running', truncated: false } },
    }],
  }];
  mock.state.jobsFor = (sid, status) => {
    jobQueries.push({ sid, status });
    if (bgDone) return [];
    return [{ kind: 'subagent', id: 'ses_child_bg', sessionID: sid, status: 'running', childSessionID: 'ses_child_bg' }];
  };

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  assert.equal(mock.state.interrupts.length, 0);
  assert.equal(readLoopState(repo).prompts_sent, 1);
  assert.ok(jobQueries.length >= 2, `应多次查询后台任务列表，实际 ${jobQueries.length} 次`);
  assert.ok(jobQueries.every((q) => q.sid === 'ses_mock_1' && q.status === 'running'), JSON.stringify(jobQueries));
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(logText.includes('仍有运行中的后台子代理，继续等待'), logText);
  assert.ok(logText.includes('提示词完成'), logText);
});

test('补充：多轮后台子代理等待期间「仍有运行中的后台子代理」日志只记 1 次（不刷屏）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-BG-LOG-ONCE\n');
  writeNext(repo, makeNext());
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  let bgDone = false;

  mock.state.onPrompt = async ({ sessionId }) => {
    mock.markIdle(sessionId);
    // 子代理持续运行约 1.3s，跨过多个 500ms 重试周期（≥2 轮后台等待）
    const timer = setTimeout(() => {
      bgDone = true;
      fs.writeFileSync(nextFile, JSON.stringify(makeNext({
        stage_done: 'S1', next_stage: 'none', status: 'stop', prompt_file: null, user_question: null, reason: 'done',
      }), null, 2) + '\n', 'utf8');
      mock.markIdle(sessionId);
    }, 1300);
    t.after(() => clearTimeout(timer));
  };
  mock.state.contextFor = () => [{
    type: 'assistant',
    tokens: { input: 100, output: 20 },
    content: [{
      type: 'tool',
      name: 'subagent',
      state: bgDone ? { status: 'completed' } : { status: 'running' },
    }],
  }];

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 1);
  const contextReqs = mock.state.requests.filter((q) => q.path.endsWith('/context')).length;
  assert.ok(contextReqs >= 4, `应跨多轮读取 context，实际 ${contextReqs} 次`);
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^run-.*\.log$/.test(n));
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  const waitLogCount = (logText.match(/仍有运行中的后台子代理，继续等待/g) || []).length;
  assert.equal(waitLogCount, 1, `多轮等待只应记 1 次，实际 ${waitLogCount} 次\n${logText}`);
  assert.ok(logText.includes('提示词完成'), logText);
});

// --------------------------------------------------------------------------- //
// attach：不重发提示词，只等当前会话提问 / next.json 变化 / 超时
// --------------------------------------------------------------------------- //

test('attach：收到当前会话 form.created → 写待拍板文件并退出码 3（不代答、不发提示词）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_1' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  mock.emit({
    type: 'form.created',
    data: {
      form: {
        id: 'form_attach_1',
        sessionID: 'ses_attach_1',
        title: '设计闸门确认',
        fields: [{ name: 'gate', type: 'select', options: ['确认开工', '修改', '暂缓'] }],
      },
    },
  });
  const r = await waitCliDone(proc);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  const pendingMd = path.join(repo, '.cache', 'loop', 'decisions', 'pending.md');
  assert.ok(fs.existsSync(pendingJson), '应写 pending.json');
  assert.ok(fs.existsSync(pendingMd), '应写 pending.md');
  const pending = JSON.parse(fs.readFileSync(pendingJson, 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.equal(pending.question, '设计闸门确认');
  assert.equal(pending.chosen, null);
  assert.ok(r.stdout.includes('ses_attach_1'), r.stdout);
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
  assert.equal(mock.state.formReplies.length, 0, '不得代答 form');
  assert.equal(mock.state.requests.filter((q) => q.path.endsWith('/reply')).length, 0);
});

test('attach：next.json 内容变化 → 退出码 0（不发提示词、不开会话）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_2' });
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  fs.writeFileSync(nextFile, JSON.stringify(makeNext({ stage_done: 'S1', next_stage: 'S2', reason: '进入下一阶段' }), null, 2) + '\n', 'utf8');
  const r = await waitCliDone(proc);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0);
  assert.equal(mock.state.sessions.length, 0);
});

test('attach：等待超时 → 退出码 4（支持小数分钟）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_3' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '0.02']);
  const r = await waitCliDone(proc);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.ok(/超时/.test(r.stdout + r.stderr), r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0);
  assert.ok(!fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')));
});

test('attach：state.json 缺 session_id → 退出码 1', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: null });

  const r = await runCli(['attach', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.ok(/session_id/.test(r.stderr + r.stdout), r.stderr + r.stdout);
  assert.equal(mock.state.prompts.length, 0);
});

test('attach：启动时 next.json 即 await_user → 退出码 2 并写待拍板文件', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'none',
    reason: '需要你确认方向', user_question: '方向先做登录还是先做商城？',
  }));
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_4' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  const r = await waitCliDone(proc);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  const pendingMd = path.join(repo, '.cache', 'loop', 'decisions', 'pending.md');
  assert.ok(fs.existsSync(pendingJson), '应写 pending.json');
  assert.ok(fs.existsSync(pendingMd), '应写 pending.md');
  const pending = JSON.parse(fs.readFileSync(pendingJson, 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('方向先做登录还是先做商城'), pending.question);
  assert.ok(r.stdout.includes('等待用户拍板'), r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
});

test('attach：运行中 next.json 变为 await_user → 退出码 2 并写待拍板文件', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_5' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'none',
    reason: '需要你选一个', user_question: '要先改配置还是先改代码？',
  }));
  const r = await waitCliDone(proc);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  const pendingMd = path.join(repo, '.cache', 'loop', 'decisions', 'pending.md');
  assert.ok(fs.existsSync(pendingJson), '应写 pending.json');
  assert.ok(fs.existsSync(pendingMd), '应写 pending.md');
  const pending = JSON.parse(fs.readFileSync(pendingJson, 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('要先改配置还是先改代码'), pending.question);
  assert.ok(r.stdout.includes('等待用户拍板'), r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
});

test('attach：next.json 非法（user_question 为对象）→ 不退出、记一次日志，之后合法变化仍按原逻辑退出', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_6' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'none',
    user_question: { type: 'question', prompt: '选哪个？', options: ['甲', '乙'] },
  }));
  await new Promise((res) => setTimeout(res, 700));
  assert.equal(proc.child.exitCode, null, 'next.json 非法时不应退出');
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^attach-.*\.log$/.test(n));
  assert.ok(logs.length >= 1, '应产生 attach 日志');
  const logText1 = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.ok(logText1.includes('next.json 无效'), logText1);
  assert.equal((logText1.match(/next\.json 无效/g) || []).length, 1, `同一错误只应记 1 次\n${logText1}`);
  const out1 = proc.getStdout() + proc.getStderr();
  assert.ok(out1.includes('next.json 无效'), `无效 next.json 应向终端打印错误原因\n${out1}`);
  assert.ok(out1.includes('user_question 必填'), `应含具体字段原因\n${out1}`);
  assert.equal((proc.getStdout().match(/next\.json 无效/g) || []).length, 1, `同一错误 stdout 只应打 1 次\n${proc.getStdout()}`);
  assert.ok(!fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')), '无效 next.json 不得写待拍板');

  writeNext(repo, makeNext({ stage_done: 'S1', next_stage: 'S2', reason: '进入下一阶段' }));
  const r = await waitCliDone(proc);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0);
});

// --------------------------------------------------------------------------- //
// 待答表单补查：SSE 晚挂上 / 漏推 form.created 时靠主动查询补回
// --------------------------------------------------------------------------- //

test('attach：启动时接口已有待答表单（SSE 尚未挂上）→ 不挂 SSE 立即写待拍板并退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_form_startup' });
  mock.state.formsFor = () => [{
    id: 'form_missed_1',
    sessionID: 'ses_attach_form_startup',
    title: '战斗手感先做哪个方向',
    fields: [{ name: 'dir', type: 'select', options: ['近战', '远程'] }],
  }];

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  const r = await waitCliDone(proc);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  assert.ok(mock.state.formQueries.length >= 1, '应主动查询待答表单');
  assert.equal(mock.state.sseClients.size, 0, '启动已有待答表单时不应再挂 SSE');
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  const pendingMd = path.join(repo, '.cache', 'loop', 'decisions', 'pending.md');
  assert.ok(fs.existsSync(pendingJson), '应写 pending.json');
  assert.ok(fs.existsSync(pendingMd), '应写 pending.md');
  const pending = JSON.parse(fs.readFileSync(pendingJson, 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('战斗手感先做哪个方向'), pending.question);
  assert.equal(pending.chosen, null);
  assert.ok(r.stdout.includes('ses_attach_form_startup'), r.stdout);
  assert.ok(r.stdout.includes('问题标题'), r.stdout);
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
  assert.equal(mock.state.formReplies.length, 0, '不得代答 form');
});

test('attach：启动接口为空 → 正常挂 SSE，后续 SSE form.created 仍正常（回归）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_form_empty' });
  mock.state.formsFor = () => [];

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  assert.ok(mock.state.formQueries.length >= 1, '启动应先查一次待答表单');
  mock.emit({
    type: 'form.created',
    data: { form: { id: 'form_attach_empty', sessionID: 'ses_attach_form_empty', title: '接口为空后的正常提问', fields: [] } },
  });
  const r = await waitCliDone(proc);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const pending = JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('接口为空后的正常提问'), pending.question);
  assert.equal(mock.state.prompts.length, 0);
  assert.equal(mock.state.formReplies.length, 0);
});

test('attach：轮询期间接口出现待答表单（SSE 不推）→ 靠轮询捕获、退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_form_poll' });
  mock.state.formsFor = () => [];

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  mock.state.formsFor = () => [{ id: 'form_missed_poll', sessionID: 'ses_attach_form_poll', title: '这一轮先做哪块', fields: [] }];
  const r = await waitCliDone(proc);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const pending = JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('这一轮先做哪块'), pending.question);
  assert.equal(mock.state.prompts.length, 0);
  assert.equal(mock.state.formReplies.length, 0);
});

test('attach：查询待答表单返回 500 → 不崩继续等待（同错只记一次），恢复后轮询仍能捕获', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_form_500' });
  mock.state.formsFor = () => ({ status: 500, body: { error: 'boom' } });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  await new Promise((res) => setTimeout(res, 1600));
  assert.equal(proc.child.exitCode, null, '查询失败不应退出');
  assert.ok(mock.state.formQueries.length >= 2, `应至少查询过启动+轮询两次，实际 ${mock.state.formQueries.length}`);
  mock.state.formsFor = () => [{ id: 'form_after_500', sessionID: 'ses_attach_form_500', title: '恢复后的提问', fields: [] }];
  const r = await waitCliDone(proc);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const pending = JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('恢复后的提问'), pending.question);
  const logs = fs.readdirSync(path.join(repo, '.cache', 'loop')).filter((n) => /^attach-.*\.log$/.test(n));
  assert.ok(logs.length >= 1, '应产生 attach 日志');
  const logText = fs.readFileSync(path.join(repo, '.cache', 'loop', logs[0]), 'utf8');
  assert.equal((logText.match(/查询待答表单失败/g) || []).length, 1, `同一错误只应记 1 次\n${logText}`);
});

test('attach：服务不可达（待答表单查询连接失败）→ 不崩、等到超时退出码 4', async (t) => {
  const repo = mkTempRepo(t);
  const srv = http.createServer();
  await new Promise((res) => srv.listen(0, '127.0.0.1', res));
  const deadPort = srv.address().port;
  await new Promise((res) => srv.close(res));
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_conn_fail' });

  const r = await runCli(['attach', '--repo', repo, '--api-url', `http://127.0.0.1:${deadPort}`, '--api-password', 'secret', '--timeout-min', '0.03']);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.ok(/超时/.test(r.stdout + r.stderr), r.stdout + r.stderr);
});

test('run：投递前接口已有待答表单（上一轮遗留，元素包在 form 字段里）→ 不发提示词，直接写待拍板并退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-LEFTOVER\n');
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_run_leftover', session_iteration_id: 'IT-000' });
  mock.state.formsFor = () => ({
    data: [{ form: { id: 'form_leftover', sessionID: 'ses_run_leftover', title: '上一轮遗留的问题', fields: [] } }],
  });

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0, '已有待答表单时不应再发提示词');
  const pending = JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('上一轮遗留的问题'), pending.question);
  assert.ok(r.stdout.includes('ses_run_leftover'), r.stdout);
  assert.equal(mock.state.formReplies.length, 0, '绝不得代答 form');
});

test('run：等待期间接口出现待答表单（SSE 不推）→ 轮询补查捕获、退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-POLL\n');
  writeNext(repo, makeNext());
  mock.state.onPrompt = async () => { /* 不推 SSE、不 markIdle：模拟 SSE 漏事件、会话仍在等 */ };
  mock.state.formsFor = () => [];

  const proc = spawnCli(['run', '--repo', repo, ...apiArgs(mock), '--timeout-min', '1']);
  await mock.waitForPromptCount(1);
  mock.state.formsFor = () => [{ id: 'form_run_poll', sessionID: 'ses_mock_1', title: '等待中弹出的问题', fields: [] }];
  const r = await waitCliDone(proc, 15000);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const pending = JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
  assert.equal(pending.status, 'pending');
  assert.ok(pending.question.includes('等待中弹出的问题'), pending.question);
  assert.equal(mock.state.formReplies.length, 0, '绝不得代答 form');
  assert.equal(mock.state.interrupts.length, 0, '捕获表单不应触发 interrupt');
});

// --------------------------------------------------------------------------- //
// next.json 容错归一：非 continue 的 prompt_file / 非 await_user 的 user_question
// --------------------------------------------------------------------------- //

test('容错：await_user 时 prompt_file 写成路径 → 归一为 null 并警告（status 与 run 一致）', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: '.cache/loop/next-prompt.md', next_stage: 'S2',
    user_question: '这一轮先做哪个方向？', reason: '需要用户选方向',
  }));

  const s = await runCli(['status', '--repo', repo]);
  assert.equal(s.status, 0, s.stdout + s.stderr);
  assert.ok(s.stdout.includes('prompt_file= null'), s.stdout);
  assert.ok(s.stdout.includes('prompt_file 应为 null'), s.stdout);
  assert.ok(s.stdout.includes('已按 null 处理'), s.stdout);

  const r = await runCli(['run', '--repo', repo]);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.ok((r.stdout + r.stderr).includes('已按 null 处理'), r.stdout + r.stderr);
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  assert.ok(fs.existsSync(pendingJson), '应写待拍板文件');
  const pending = JSON.parse(fs.readFileSync(pendingJson, 'utf8'));
  assert.ok(pending.question.includes('这一轮先做哪个方向'), pending.question);
});

test('容错：continue 时 prompt_file 非法（空串 / 非字符串）仍报错（不回归）', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({ status: 'continue', prompt_file: '' }));
  const r = await runCli(['status', '--repo', repo]);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.ok((r.stdout + r.stderr).includes('prompt_file 不能为空字符串'), r.stdout + r.stderr);

  writeNext(repo, makeNext({ status: 'continue', prompt_file: { path: '.cache/loop/next-prompt.md' } }));
  const r2 = await runCli(['status', '--repo', repo]);
  assert.equal(r2.status, 1, r2.stdout + r2.stderr);
  assert.ok((r2.stdout + r2.stderr).includes('prompt_file 必须为字符串或 null'), r2.stdout + r2.stderr);
});

test('容错：非 await_user 时 user_question 误写非 null → 归一为 null 并警告', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({ status: 'continue', user_question: '顺手填了一句' }));
  const r = await runCli(['status', '--repo', repo]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('user_question= null'), r.stdout);
  assert.ok(r.stdout.includes('user_question 应为 null'), r.stdout);
  assert.ok(r.stdout.includes('已按 null 处理'), r.stdout);
});

test('attach：启动时 next.json 无效 → stdout 打印错误原因并继续等待（超时退出码 4）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext({ status: 'bogus' }));
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_invalid_start' });

  const r = await runCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '0.03']);
  assert.equal(r.status, 4, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('next.json 无效'), r.stdout);
  assert.ok(r.stdout.includes('status 非法'), r.stdout);
});

test('attach：启动时 await_user 误写 prompt_file 路径 → 归一后退出码 2 并写待拍板', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: '.cache/loop/next-prompt.md', next_stage: 'none',
    reason: '需要你确认方向', user_question: '方向先做登录还是先做商城？',
  }));
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_7' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  const r = await waitCliDone(proc);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('等待用户拍板'), r.stdout + r.stderr);
  assert.ok(r.stdout.includes('已按 null 处理'), r.stdout + r.stderr);
  assert.ok(fs.existsSync(nextFile));
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  assert.ok(fs.existsSync(pendingJson), '应写待拍板文件');
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
});

test('attach：轮询中旧 next.json（continue）变为 await_user 且 prompt_file 为路径 → 视为已更新并退出码 2', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writeNext(repo, makeNext());
  writeLoopState(repo, { schema: 1, repo, session_id: 'ses_attach_8' });

  const proc = spawnCli(['attach', '--repo', repo, ...apiArgs(mock), '--timeout-min', '5']);
  await mock.waitForSseClients(1);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: '.cache/loop/next-prompt.md', next_stage: 'none',
    reason: '需要你选一个', user_question: '要先改配置还是先改代码？',
  }));
  const r = await waitCliDone(proc);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('等待用户拍板'), r.stdout + r.stderr);
  assert.ok(r.stdout.includes('已按 null 处理'), r.stdout + r.stderr);
  const pendingJson = path.join(repo, '.cache', 'loop', 'decisions', 'pending.json');
  assert.ok(fs.existsSync(pendingJson), '应写待拍板文件');
  assert.equal(mock.state.prompts.length, 0, '不得发送提示词');
});