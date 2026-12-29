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
import { fileURLToPath } from 'node:url';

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
  const child = spawn(process.execPath, [LOOPER, ...args], {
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
    interrupts: [],
    sseClients: new Set(),
    idleSessions: new Set(),
    waiters: new Map(),
    permissionWaiters: new Map(),
    promptWaiters: [],
    sessionSeq: 0,
    onPrompt: null,
    contextFor: null,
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
