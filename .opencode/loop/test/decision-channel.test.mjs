// decision-channel.test.mjs — 阶段 4 人工决策通道验收测试（A4-1 ~ A4-4）
// 运行：node --test .opencode/loop/test/
// 全部使用本地 mock HTTP/SSE 服务与临时目录，不依赖真实模型调用，不改真实仓库文件。

import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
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

function mkTempRepo(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iter-loop-decision-'));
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

function writePrompt(repo, text, rel = '.cache/loop/next-prompt.md') {
  const file = path.join(repo, rel);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text, 'utf8');
  return file;
}

function readPending(repo) {
  return JSON.parse(fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8'));
}

function pendingMd(repo) {
  return fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.md'), 'utf8');
}

function extractQuestionBlock(stdout) {
  const begin = '----- QUESTION BEGIN -----';
  const end = '----- QUESTION END -----';
  const i = stdout.indexOf(begin);
  const j = stdout.indexOf(end);
  if (i < 0 || j < 0) return null;
  return stdout.slice(i, j);
}

function optionLines(block) {
  return block.split(/\r?\n/).filter((l) => /^\s*\d+\.\s/.test(l));
}

// --------------------------------------------------------------------------- //
// 本地 mock HTTP/SSE 服务
// --------------------------------------------------------------------------- //

async function createMockServer(t) {
  const state = {
    password: 'secret',
    requests: [],
    prompts: [],
    formReplies: [],
    permissionReplies: [],
    interrupts: [],
    sseClients: new Set(),
    idleSessions: new Set(),
    waiters: new Map(),
    sessionSeq: 0,
    onPrompt: null,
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
      sendJson(200, { data: { id } });
      return;
    }
    let m;
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/prompt$/)) && method === 'POST') {
      const sessionId = m[1];
      const text = body && typeof body.text === 'string' ? body.text : '';
      state.prompts.push({ sessionId, text });
      sendJson(200, { data: {} });
      const handler = state.onPrompt || (async ({ sessionId: sid }) => { mock.markIdle(sid); });
      Promise.resolve().then(() => handler({ sessionId, text, server: mock, state })).catch(() => { /* ignore */ });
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
      sendJson(200, { data: [{ type: 'assistant', tokens: { input: 100, output: 20 } }] });
      return;
    }
    if ((m = pathname.match(/^\/api\/session\/([^/]+)\/permission\/([^/]+)\/reply$/)) && method === 'POST') {
      state.permissionReplies.push({ sessionId: m[1], requestId: m[2], body });
      sendNoContent();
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

function localDate() {
  const d = new Date();
  const p2 = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`;
}

// --------------------------------------------------------------------------- //
// A4-1 决策点暂停与待拍板文件
// --------------------------------------------------------------------------- //

test('A4-1 form.created 写 pending.json 与 pending.md、不代答、不发下一条提示词、退出码 3', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-A41\n');
  writeNext(repo, makeNext({ iteration_id: 'IT-007', stage_done: 'S3', next_stage: 'S4' }));
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({
      type: 'form.created',
      data: {
        form: {
          id: 'form_a41',
          sessionID: sessionId,
          title: '这一轮先做哪个方向？',
          fields: [{ name: 'direction', type: 'select', options: ['战斗手感', '关卡内容'] }],
        },
      },
    });
  };

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  assert.equal(mock.state.formReplies.length, 0, '绝不得代答 form');
  assert.equal(mock.state.prompts.length, 1, 'form.created 后不得再发下一条提示词');

  // 看板约定：单对象，字段齐全
  const d = readPending(repo);
  for (const k of ['id', 'created_at', 'stage', 'iteration_id', 'question', 'context', 'options', 'status', 'chosen']) {
    assert.ok(Object.prototype.hasOwnProperty.call(d, k), `pending.json 缺字段 ${k}`);
  }
  assert.equal(d.status, 'pending');
  assert.equal(d.chosen, null);
  assert.equal(d.question, '这一轮先做哪个方向？');
  assert.equal(d.stage, 'S4');
  assert.equal(d.iteration_id, 'IT-007');
  assert.ok(typeof d.context === 'string' && d.context.length > 0);
  assert.ok(Array.isArray(d.options) && d.options.length >= 2 && d.options.length <= 3, JSON.stringify(d.options));
  assert.equal(d.options[0].recommended, true, '首项必须 recommended:true');
  assert.equal(d.options[0].label, '战斗手感');
  assert.ok(d.options.slice(1).every((o) => o.recommended === false));
  assert.ok(d.options.every((o) => typeof o.label === 'string' && o.label && typeof o.description === 'string' && o.description));
  // 看板 collectDecisions 依赖：status 非已解决 + chosen 为空才显示；stage 为看板可映射的阶段码
  assert.ok(['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'R', 'X'].includes(d.stage));

  const md = pendingMd(repo);
  for (const section of ['问题是什么', '你要决定什么', '选项与风险', '推荐与理由', '如何回答']) {
    assert.ok(md.includes(section), `pending.md 缺少「${section}」`);
  }
  assert.ok(md.includes('战斗手感') && md.includes('关卡内容'), md);
  assert.ok(md.includes('推荐：战斗手感'), md);
});

test('A4-1 存在未回答待拍板决定时 run 暂停、不发下一条提示词、无 API 请求', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'SHOULD NOT SEND\n');
  writeNext(repo, makeNext());
  const w = await runCli(['decision', 'write', '--question', '选哪个方向继续？', '--options', '先做战斗|先做关卡', '--recommended', '1', '--reason', '战斗手感优先', '--repo', repo]);
  assert.equal(w.status, 0, w.stdout + w.stderr);

  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  assert.equal(mock.state.prompts.length, 0, '有待拍板决定时不得发提示词');
  assert.equal(mock.state.requests.length, 0, '暂停时不得发任何 API 请求');
  assert.ok(r.stdout.includes('选哪个方向继续？'), r.stdout);
});

test('A4-1 next.json status=await_user 生成待拍板文件且不发提示词', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'S2',
    user_question: '这一轮先做哪个方向？', reason: '需要用户选方向',
  }));
  const r = await runCli(['run', '--repo', repo]);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  const d = readPending(repo);
  assert.equal(d.question, '这一轮先做哪个方向？');
  assert.equal(d.context, '需要用户选方向');
  assert.equal(d.options[0].recommended, true);
  assert.equal(d.status, 'pending');
  assert.ok(pendingMd(repo).includes('问题是什么'));
});

// --------------------------------------------------------------------------- //
// A4-2 题面推荐首位 + 措辞校验
// --------------------------------------------------------------------------- //

test('A4-2 decision write 题面首项含 (Recommended) 与代价，推荐项在 pending.json 首位', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli([
    'decision', 'write',
    '--question', '这一轮先做哪个方向？',
    '--options', '先做战斗手感|先做关卡内容|先补测试',
    '--descriptions', '优先打磨战斗操作与反馈|新增关卡与敌人配置|先补齐自动化测试',
    '--costs', '约半天工作量|约一天工作量|约两小时工作量',
    '--recommended', '1',
    '--reason', '战斗手感是当前核心体验瓶颈',
    '--id', 'D-A42',
    '--repo', repo,
  ]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const block = extractQuestionBlock(r.stdout);
  assert.ok(block, r.stdout);
  const lines = optionLines(block);
  assert.equal(lines.length, 3);
  assert.ok(lines[0].includes('(Recommended)'), lines[0]);
  assert.ok(lines[0].includes('代价'), lines[0]);
  assert.ok(lines[0].includes('约半天工作量'), lines[0]);
  assert.ok(!lines[1].includes('(Recommended)'), lines[1]);
  assert.ok(!lines[2].includes('(Recommended)'), lines[2]);
  assert.ok(block.includes('推荐理由：战斗手感是当前核心体验瓶颈'), block);

  const d = readPending(repo);
  assert.equal(d.options[0].recommended, true);
  assert.equal(d.options[0].label, '先做战斗手感');
  assert.ok(d.options[0].description.includes('代价'));
  assert.ok(d.options[1].recommended === false && d.options[2].recommended === false);
  assert.ok(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.md')));
});

test('A4-2 --recommended 2 时推荐项移到首位并标 (Recommended)', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli(['decision', 'write', '--question', '先做哪个？', '--options', '先做甲|先做乙', '--recommended', '2', '--reason', '乙风险更低', '--repo', repo]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const lines = optionLines(extractQuestionBlock(r.stdout));
  assert.ok(lines[0].includes('先做乙') && lines[0].includes('(Recommended)'), lines[0]);
  const d = readPending(repo);
  assert.equal(d.options[0].label, '先做乙');
  assert.equal(d.options[0].recommended, true);
  assert.equal(d.options[1].recommended, false);
});

test('A4-2 题面/选项/说明含内部代号被拒绝（退出码非 0 + 报错 + 不写文件）', async (t) => {
  const cases = [
    ['--question', '现在到 S3 了，选哪个？'],
    ['--question', 'AC-1 未通过，选哪个？'],
    ['--options', '走 flow-check|先停下'],
    ['--options', '按 IT-007 继续|先停下'],
    ['--question', 'L2 大改要不要继续？'],
    ['--options', '看 verdict 再定|先停下'],
    ['--question', 'next.json 没更新，选哪个？'],
    ['--options', '改 schema 后继续|先停下'],
    ['--reason', '因为 S3 还没完成'],
  ];
  for (const [flag, val] of cases) {
    const repo = mkTempRepo(t);
    const args = ['decision', 'write', '--question', '现在怎么办？', '--options', '继续推进|先停下', '--recommended', '1', '--reason', '按当前情况推荐', '--repo', repo];
    const i = args.indexOf(flag);
    if (i >= 0) args[i + 1] = val;
    else args.push(flag, val);
    const r = await runCli(args);
    assert.notEqual(r.status, 0, `${flag}=${val} 应被拒绝`);
    assert.ok(/措辞校验失败|内部代号/.test(r.stderr + r.stdout), r.stderr + r.stdout);
    assert.equal(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')), false, `${flag}=${val} 不得写 pending.json`);
  }
});

// --------------------------------------------------------------------------- //
// A4-3 选择后续跑
// --------------------------------------------------------------------------- //

test('A4-3 decide --choice 写回 answered + chosen、追加 history.jsonl、自动续跑发送下一条提示词', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'NEXT PROMPT AFTER DECISION\n');
  writeNext(repo, makeNext({ iteration_id: 'IT-007', stage_done: 'S3', next_stage: 'S4' }));
  writeLoopState(repo, {
    schema: 1,
    session_id: 'ses_decide',
    session_iteration_id: 'IT-007',
    prompts_sent: 1,
    rounds_used: 1,
    iteration_ids: ['IT-007'],
    tokens: { input: 0, output: 0, total: 0 },
    round_started_at: new Date().toISOString(),
  });
  const w = await runCli([
    'decision', 'write',
    '--question', '这一轮先做哪个方向？',
    '--options', '先做战斗手感|先做关卡内容',
    '--descriptions', '优先打磨战斗操作与反馈|新增关卡与敌人配置',
    '--costs', '约半天|约一天',
    '--recommended', '1',
    '--reason', '核心体验瓶颈',
    '--stage', 'S4', '--iteration', 'IT-007', '--repo', repo,
  ]);
  assert.equal(w.status, 0, w.stdout + w.stderr);

  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      iteration_id: 'IT-007', stage_done: 'S4', next_stage: 'none', status: 'stop',
      prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };

  const r = await runCli(['decide', '--choice', '先做战斗手感', '--note', '就按这个来', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);

  const d = readPending(repo);
  assert.equal(d.status, 'answered');
  assert.equal(d.chosen.label, '先做战斗手感');
  assert.equal(d.chosen.note, '就按这个来');
  assert.ok(!Number.isNaN(Date.parse(d.chosen.chosen_at)), d.chosen.chosen_at);

  const histFile = path.join(repo, '.cache', 'loop', 'decisions', 'history.jsonl');
  const hist = fs.readFileSync(histFile, 'utf8').trim().split(/\r?\n/).map((l) => JSON.parse(l));
  assert.equal(hist.length, 1);
  assert.equal(hist[0].status, 'answered');
  assert.equal(hist[0].chosen.label, '先做战斗手感');
  assert.equal(hist[0].question, '这一轮先做哪个方向？');

  assert.equal(mock.state.prompts.length, 1, 'decide 默认应自动续跑并发送下一条提示词');
  assert.equal(mock.state.prompts[0].sessionId, 'ses_decide');
  const sent = mock.state.prompts[0].text;
  assert.ok(sent.startsWith('NEXT PROMPT AFTER DECISION\n'), sent);
  assert.ok(sent.includes('用户已拍板'), '续跑提示词应带入用户选择结果');
  assert.ok(sent.includes('先做战斗手感'), sent);
  assert.ok(sent.includes('就按这个来'), sent);
  assert.ok(sent.includes('不要重复提出同一个问题'), sent);
});

test('A4-3 decide --no-resume 只记录不续跑', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'SHOULD NOT SEND\n');
  writeNext(repo, makeNext());
  const w = await runCli(['decision', 'write', '--question', '选哪个？', '--options', '继续推进|先停下', '--reason', '推荐继续', '--repo', repo]);
  assert.equal(w.status, 0, w.stdout + w.stderr);

  const r = await runCli(['decide', '--choice', '继续推进', '--no-resume', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(mock.state.requests.length, 0, '--no-resume 不得发起续跑请求');
  const d = readPending(repo);
  assert.equal(d.status, 'answered');
  assert.equal(d.chosen.label, '继续推进');
  assert.equal(d.chosen.note, '');
  const lines = fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'history.jsonl'), 'utf8').trim().split(/\r?\n/);
  assert.equal(lines.length, 1);
});

test('A4-3 decide 选项不在列表时拒绝且不改状态', async (t) => {
  const repo = mkTempRepo(t);
  const w = await runCli(['decision', 'write', '--question', '选哪个？', '--options', '继续推进|先停下', '--reason', '推荐继续', '--repo', repo]);
  assert.equal(w.status, 0, w.stdout + w.stderr);
  const r = await runCli(['decide', '--choice', '不存在的选项', '--no-resume', '--repo', repo]);
  assert.notEqual(r.status, 0);
  assert.ok(/不在选项中/.test(r.stderr + r.stdout), r.stderr + r.stdout);
  assert.equal(readPending(repo).status, 'pending');
});

// --------------------------------------------------------------------------- //
// A4-4 设计闸门
// --------------------------------------------------------------------------- //

test('A4-4 design-gate 无设计文档 → 触发、写确认板、三选一题面首项推荐并附代价', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli(['design-gate', 'combat-ai', '--feature', '新增敌人战斗数值与技能玩法', '--repo', repo]);
  assert.equal(r.status, 0, r.stderr + r.stdout);

  const board = path.join(repo, '.cache', 'design-board', `${localDate()}-combat-ai.md`);
  assert.ok(fs.existsSync(board), `确认板不存在: ${board}`);
  const text = fs.readFileSync(board, 'utf8');
  assert.ok(text.includes('新增敌人战斗数值与技能玩法'), text);
  for (const section of ['触发原因', '澄清问题', '选项与推荐']) assert.ok(text.includes(section), `确认板缺少「${section}」`);
  assert.ok(text.includes('无设计文档'), text);
  assert.ok(text.includes('确认开工') && text.includes('修改') && text.includes('暂缓'), text);

  const block = extractQuestionBlock(r.stdout);
  assert.ok(block, r.stdout);
  const lines = optionLines(block);
  assert.equal(lines.length, 3);
  assert.ok(lines[0].includes('确认开工') && lines[0].includes('(Recommended)') && lines[0].includes('代价'), lines[0]);
  assert.ok(lines[1].includes('修改'));
  assert.ok(lines[2].includes('暂缓'));
  // 设计闸门属 7 类决策点之一，同时生成待拍板文件
  assert.ok(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')));
  assert.equal(readPending(repo).options[0].label, '确认开工');
});

test('A4-4 design-gate 设计文档已完成且无未决项、非玩法/数值/UI/美术 → 跳过、不写确认板、退出码 0', async (t) => {
  const repo = mkTempRepo(t);
  const doc = path.join(repo, 'docs', 'design', 'log-format.md');
  fs.mkdirSync(path.dirname(doc), { recursive: true });
  fs.writeFileSync(doc, ['# log-format', '', '状态：已完成', '', '## 概述', '调整日志格式。', '', '## 待确认', '', '本期无未决事项。', ''].join('\n'), 'utf8');

  const r = await runCli(['design-gate', 'log-format', '--feature', '修复日志输出格式', '--design-doc', 'docs/design/log-format.md', '--level', 'L1', '--repo', repo]);
  assert.equal(r.status, 0, r.stderr + r.stdout);
  assert.ok(r.stdout.includes('跳过'), r.stdout);
  const dir = path.join(repo, '.cache', 'design-board');
  const files = fs.existsSync(dir) ? fs.readdirSync(dir) : [];
  assert.equal(files.length, 0, `跳过时不得写确认板，实际: ${files.join(', ')}`);
  assert.equal(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')), false);
});

test('A4-4 design-gate 触发条件与跳过条件补充（未达已完成 / 有未决项 / L0 / 用户已确认 / 措辞）', async (t) => {
  // 文档未达「已完成」
  const repoA = mkTempRepo(t);
  fs.mkdirSync(path.join(repoA, 'docs', 'design'), { recursive: true });
  fs.writeFileSync(path.join(repoA, 'docs', 'design', 'skill.md'), '# skill\n\n状态：评审中\n\n## 待确认\n\n本期无未决事项。\n', 'utf8');
  const a = await runCli(['design-gate', 'skill', '--feature', '完善技能表', '--design-doc', 'skill', '--repo', repoA]);
  assert.equal(a.status, 0, a.stderr + a.stdout);
  const dirA = path.join(repoA, '.cache', 'design-board');
  assert.ok(fs.existsSync(dirA) && fs.readdirSync(dirA).some((f) => f.endsWith('-skill.md')), '文档未达已完成应触发');

  // 已完成但「待确认」区有未决项
  const repoB = mkTempRepo(t);
  fs.mkdirSync(path.join(repoB, 'docs', 'design'), { recursive: true });
  fs.writeFileSync(path.join(repoB, 'docs', 'design', 'ui-shop.md'), '# ui-shop\n\n状态：已完成\n\n## 待确认\n\n- 商店按钮的位置待定\n', 'utf8');
  const b = await runCli(['design-gate', 'ui-shop', '--feature', '调整商店按钮布局', '--design-doc', 'ui-shop', '--repo', repoB]);
  assert.equal(b.status, 0, b.stderr + b.stdout);
  const dirB = path.join(repoB, '.cache', 'design-board');
  assert.ok(fs.existsSync(dirB) && fs.readdirSync(dirB).length === 1, '有未决项应触发');
  const boardB = fs.readFileSync(path.join(dirB, fs.readdirSync(dirB)[0]), 'utf8');
  assert.ok(/未决项/.test(boardB), boardB);

  // L0 小修跳过
  const repoC = mkTempRepo(t);
  const c = await runCli(['design-gate', 'typo-fix', '--feature', '修复界面文案错别字', '--level', 'L0', '--repo', repoC]);
  assert.equal(c.status, 0, c.stderr + c.stdout);
  assert.ok(c.stdout.includes('跳过'), c.stdout);
  assert.equal(fs.existsSync(path.join(repoC, '.cache', 'design-board')), false);

  // 用户已明确确认设计定案跳过
  const repoD = mkTempRepo(t);
  const d = await runCli(['design-gate', 'combat-ai', '--feature', '新增战斗玩法', '--user-confirmed', '就按当前方案做，不用再确认', '--repo', repoD]);
  assert.equal(d.status, 0, d.stderr + d.stdout);
  assert.ok(d.stdout.includes('跳过'), d.stdout);
  assert.equal(fs.existsSync(path.join(repoD, '.cache', 'design-board')), false);

  // 措辞含内部代号被拒绝，不写确认板
  const repoE = mkTempRepo(t);
  const e = await runCli(['design-gate', 'combat-ai', '--feature', '进入 S3 阶段后新增战斗玩法', '--repo', repoE]);
  assert.notEqual(e.status, 0);
  assert.ok(/措辞校验失败|内部代号/.test(e.stderr + e.stdout), e.stderr + e.stdout);
  assert.equal(fs.existsSync(path.join(repoE, '.cache', 'design-board')), false);
});

// --------------------------------------------------------------------------- //
// 审查修复（Nit 1–4）
// --------------------------------------------------------------------------- //

const BANNED_CODE_RE = /\bS[0-8]\b|\bAC-|\bIT-\d{3}\b|\bL[0-2]\b|flow-check|\bverdicts?\b|next\.json|\bschema\b/i;

test('Nit1 design-gate「待确认」区的「- 无」与表头行不误判为未决项（已完成文档应跳过）', async (t) => {
  const repo = mkTempRepo(t);
  const doc = path.join(repo, 'docs', 'design', 'log-format.md');
  fs.mkdirSync(path.dirname(doc), { recursive: true });
  fs.writeFileSync(doc, [
    '# log-format', '', '状态：已完成', '', '## 待确认', '',
    '- 无', '',
    '| 问题 | 结论 |', '|---|---|', '| 数值口径 | 已确认 |', '',
  ].join('\n'), 'utf8');
  const r = await runCli(['design-gate', 'log-format', '--feature', '修复日志输出格式', '--design-doc', 'docs/design/log-format.md', '--repo', repo]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.ok(r.stdout.includes('跳过'), r.stdout);
  const dir = path.join(repo, '.cache', 'design-board');
  assert.equal(fs.existsSync(dir) ? fs.readdirSync(dir).length : 0, 0, '已完成且无未决项不得写确认板');

  // 表格里确实有未决行时仍应触发
  const repoB = mkTempRepo(t);
  const docB = path.join(repoB, 'docs', 'design', 'log-format.md');
  fs.mkdirSync(path.dirname(docB), { recursive: true });
  fs.writeFileSync(docB, [
    '# log-format', '', '状态：已完成', '', '## 待确认', '',
    '| 问题 | 结论 |', '|---|---|', '| 数值口径 | 待定 |', '',
  ].join('\n'), 'utf8');
  const b = await runCli(['design-gate', 'log-format', '--feature', '修复日志输出格式', '--design-doc', 'docs/design/log-format.md', '--repo', repoB]);
  assert.equal(b.status, 0, b.stdout + b.stderr);
  const dirB = path.join(repoB, '.cache', 'design-board');
  assert.ok(fs.existsSync(dirB) && fs.readdirSync(dirB).length === 1, '表格未决行应触发设计闸门');
});

test('Nit2 form.created / await_user 自动写待拍板文件前过措辞校验：内部代号不流入文件与终端输出', async (t) => {
  // form.created
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-NIT2\n');
  writeNext(repo, makeNext({ iteration_id: 'IT-007', stage_done: 'S3', next_stage: 'S4' }));
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({
      type: 'form.created',
      data: {
        form: {
          id: 'form_nit2', sessionID: sessionId,
          title: '进入 S3 前选哪个？',
          fields: [{ name: 'd', type: 'select', options: ['按 AC-1 推进', '看 flow-check 结果'], description: 'next.json 未更新' }],
        },
      },
    });
  };
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const rawPending = fs.readFileSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8');
  const d = JSON.parse(rawPending);
  assert.ok(!BANNED_CODE_RE.test(d.question + ' ' + d.context), `pending.json 题面/背景不得含内部代号：${d.question} | ${d.context}`);
  assert.ok(d.question.includes('迭代规划') && d.question.includes('选哪个'), d.question);
  assert.ok(d.options.every((o) => !BANNED_CODE_RE.test(o.label + o.description)), JSON.stringify(d.options));
  const md = pendingMd(repo);
  assert.ok(!BANNED_CODE_RE.test(md), `pending.md 不得含内部代号：${md}`);
  const titleLine = r.stdout.split(/\r?\n/).find((l) => l.includes('问题标题：')) || '';
  const detailLine = r.stdout.split(/\r?\n/).find((l) => l.includes('问题详情：')) || '';
  assert.ok(titleLine && !BANNED_CODE_RE.test(titleLine), titleLine);
  assert.ok(detailLine && !BANNED_CODE_RE.test(detailLine), detailLine);

  // await_user
  const repoB = mkTempRepo(t);
  writeNext(repoB, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'S2',
    user_question: '进入 S3 前选哪个方向？', reason: 'AC-1 还没过，需要你拍板',
  }));
  const rb = await runCli(['run', '--repo', repoB]);
  assert.equal(rb.status, 2, rb.stdout + rb.stderr);
  const rawB = fs.readFileSync(path.join(repoB, '.cache', 'loop', 'decisions', 'pending.json'), 'utf8');
  const db = JSON.parse(rawB);
  assert.ok(!BANNED_CODE_RE.test(db.question + ' ' + db.context), `pending.json 题面/背景不得含内部代号：${db.question} | ${db.context}`);
  assert.ok(db.question.includes('迭代规划'), db.question);
  assert.ok(!BANNED_CODE_RE.test(pendingMd(repoB)), pendingMd(repoB));
  const qLine = rb.stdout.split(/\r?\n/).find((l) => l.includes('等待用户拍板：')) || '';
  const reasonLine = rb.stdout.split(/\r?\n/).find((l) => l.includes('reason：')) || '';
  assert.ok(qLine && !BANNED_CODE_RE.test(qLine), qLine);
  assert.ok(reasonLine && !BANNED_CODE_RE.test(reasonLine), reasonLine);
});

test('Nit3 await_user 待拍板 decide 后自动续跑真正推进循环（next.json 仍 await_user 且 prompt_file 为 null）', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT AFTER AWAIT USER\n');
  writeNext(repo, makeNext({
    iteration_id: 'IT-000', stage_done: 'S1', next_stage: 'S2', status: 'await_user',
    prompt_file: null, user_question: '这一轮先做哪个方向？', reason: '需要用户选方向',
  }));
  writeLoopState(repo, {
    schema: 1, session_id: 'ses_await', session_iteration_id: 'IT-000',
    prompts_sent: 1, rounds_used: 1, iteration_ids: ['IT-000'],
    tokens: { input: 0, output: 0, total: 0 }, round_started_at: new Date().toISOString(),
  });
  const first = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(first.status, 2, first.stdout + first.stderr);
  assert.equal(mock.state.prompts.length, 0);
  assert.equal(readPending(repo).status, 'pending');

  const nextFile = path.join(repo, '.cache', 'loop', 'next.json');
  mock.state.onPrompt = async ({ sessionId }) => {
    fs.writeFileSync(nextFile, JSON.stringify(makeNext({
      iteration_id: 'IT-000', stage_done: 'S2', next_stage: 'none', status: 'stop',
      prompt_file: null, user_question: null, reason: 'done',
    }), null, 2) + '\n', 'utf8');
    mock.markIdle(sessionId);
  };
  const r = await runCli(['decide', '--choice', '按当前推荐方向继续', '--note', '按推荐走', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.equal(readPending(repo).status, 'answered');
  assert.equal(mock.state.prompts.length, 1, 'decide 后应真正推进循环并发送提示词');
  assert.equal(mock.state.prompts[0].sessionId, 'ses_await');
  const sent = mock.state.prompts[0].text;
  assert.ok(sent.startsWith('PROMPT AFTER AWAIT USER\n'), sent);
  assert.ok(sent.includes('用户已拍板') && sent.includes('按当前推荐方向继续') && sent.includes('按推荐走'), sent);
});


// --------------------------------------------------------------------------- //
// 老板汇报式白话（2026-12-31）：技术细节硬校验、自动待拍板脱敏与 pending.md 新章节
// --------------------------------------------------------------------------- //

const TECH_BANNED_RE = /\d+\s*(?:px|pt|像素)|\d+\s*行|行数|refs\/|\.cache\/|\.delegations\/|scripts\/|scheduler\/|client\/|docs\/|[A-Za-z0-9_.-]+\.(?:mjs|gd|tscn|json|md|py|cs|png|txt)\b|--[a-z][a-z0-9-]*|\b[A-Za-z_][A-Za-z0-9_]*\s*\(\)|\b[a-z][a-z0-9]*_[a-z0-9_]+\b|\b[a-z]+[A-Z][A-Za-z0-9]*\b|\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b/i;

function stripAnswerSection(md) {
  const i = md.indexOf('## 如何回答');
  return i >= 0 ? md.slice(0, i) : md;
}

test('白话-1 老板汇报式白话题面通过，pending.md 含五个新章节', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli([
    'decision', 'write',
    '--question', '现在有个地方拿不准：这次改动比平常大，要不要一口气做完？',
    '--context', '这一轮要做的事情比平时多，影响后面几轮的排期。',
    '--options', '按原计划一次做完|拆成两次做',
    '--descriptions', '保住这次的成果，但要登记原因|更稳，但要多花时间重做一遍',
    '--costs', '多一轮解释成本|返工与重新验证',
    '--recommended', '1',
    '--reason', '当前核心体验不能停，拆开反而耽误进度',
    '--repo', repo,
  ]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const d = readPending(repo);
  assert.equal(d.options[0].recommended, true);
  const md = pendingMd(repo);
  for (const section of ['## 问题是什么', '## 你要决定什么', '## 选项与风险', '## 推荐与理由', '## 如何回答']) {
    assert.ok(md.includes(section), `pending.md 缺少「${section}」\n${md}`);
  }
  assert.ok(md.includes('按原计划一次做完') && md.includes('拆成两次做'), md);
  assert.ok(!TECH_BANNED_RE.test(stripAnswerSection(md)), `pending.md 题面区不得含技术细节：\n${md}`);
});

test('白话-2 简单数字（3 个 / 两倍）不误伤，可以正常出题', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli([
    'decision', 'write',
    '--question', '有 3 个做法，代价约是平时的两倍，选哪个？',
    '--options', '先做最重要的|两个一起做',
    '--descriptions', '先保 3 个里最关键的那个|花两倍时间一起推进',
    '--reason', '先保关键项更稳',
    '--repo', repo,
  ]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.ok(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')));
});

test('白话-3 题面/选项/说明/理由/背景含技术细节一律拒绝，提示改写且不写文件', async (t) => {
  const cases = [
    ['--question', '玩家偏移了 12px，要修吗？'],
    ['--question', '这个角色偏了 30 像素，怎么调？'],
    ['--question', '这次改动有 462 行，要不要合并？'],
    ['--question', '看看行数是不是超了，选哪个？'],
    ['--context', '改动集中在 refs/checkpoints/本次迭代，选哪个？'],
    ['--context', '配置在 docs/design/combat.md 里，选哪个？'],
    ['--question', 'scripts/build.mjs 抛错了，要不要继续？'],
    ['--options', '按 StepChase 逻辑继续|先停下'],
    ['--options', '调用 makeFormDecision 生成题目|先停下'],
    ['--options', '改 rules_version 字段后继续|先停下'],
    ['--options', '按 main.gd:24 的写法改|先停下'],
    ['--options', '运行 rebuild() 后再试|先停下'],
    ['--options', '加 --force 重跑|先停下'],
    ['--options', '把 {"ok":true} 写进去|先停下'],
    ['--descriptions', '会改到 scripts/ 下的东西|先不用'],
    ['--costs', '要动 120 行代码|没有代价'],
    ['--reason', '因为 main.gd:24 那里报错了'],
  ];
  for (const [flag, val] of cases) {
    const repo = mkTempRepo(t);
    const args = ['decision', 'write', '--question', '现在怎么办？', '--options', '继续推进|先停下', '--descriptions', '接着往下做|先不动', '--costs', '多花一点时间|进度顺延', '--recommended', '1', '--reason', '按当前情况推荐', '--repo', repo];
    const i = args.indexOf(flag);
    if (i >= 0) args[i + 1] = val;
    else args.push(flag, val);
    const r = await runCli(args);
    assert.notEqual(r.status, 0, `${flag}=${val} 应被拒绝`);
    const out = r.stderr + r.stdout;
    assert.ok(/措辞校验失败/.test(out), out);
    assert.ok(out.includes('老板汇报式白话'), `拒绝时须提示改写：${out}`);
    assert.equal(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')), false, `${flag}=${val} 不得写 pending.json`);
  }
});

test('白话-4 design-gate --feature 含技术细节被拒绝并提示改写', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli(['design-gate', 'combat-ai', '--feature', '把敌人偏移 12px 修掉，改 main.gd:24', '--repo', repo]);
  assert.notEqual(r.status, 0);
  assert.ok(/措辞校验失败/.test(r.stderr + r.stdout), r.stderr + r.stdout);
  assert.ok((r.stderr + r.stdout).includes('老板汇报式白话'), r.stderr + r.stdout);
  const dir = path.join(repo, '.cache', 'design-board');
  assert.equal(fs.existsSync(dir) ? fs.readdirSync(dir).length : 0, 0);
});

test('白话-5 form.created 自动待拍板：question 不再是 Questions、题面与选项经脱敏不含路径/行数/标识符、md 用新章节', async (t) => {
  const repo = mkTempRepo(t);
  const mock = await createMockServer(t);
  writePrompt(repo, 'PROMPT-PLAIN5\n');
  writeNext(repo, makeNext({ iteration_id: 'IT-007', stage_done: 'S6', next_stage: 'S7' }));
  mock.state.onPrompt = async ({ sessionId }) => {
    mock.emit({
      type: 'form.created',
      data: {
        form: {
          id: 'form_plain5', sessionID: sessionId,
          title: 'Questions',
          fields: [{
            name: 'decision', type: 'select',
            description: '寻路模块 462 行 + 测试 910 行，chaseStep 函数改了 --force 参数，改动在 refs/checkpoints/本次迭代 与 scripts/build.mjs',
            options: [
              { label: '接受并登记', description: '改动有 462 行，回滚看 refs/checkpoints/本次迭代 和 makeFormDecision 的实现', recommended: true },
              { label: '拆版本', description: '按 docs/design/chase.md 拆成两次，重跑 rules_version 校验' },
            ],
          }],
        },
      },
    });
  };
  const r = await runCli(['run', '--repo', repo, ...apiArgs(mock)]);
  assert.equal(r.status, 3, r.stdout + r.stderr);
  const d = readPending(repo);
  assert.notEqual(d.question, 'Questions', d.question);
  assert.ok(d.question.trim().length > 0 && !TECH_BANNED_RE.test(d.question), d.question);
  assert.ok(!TECH_BANNED_RE.test(d.question + ' ' + d.context), `context 含技术细节：${d.context}`);
  for (const o of d.options) {
    assert.ok(!TECH_BANNED_RE.test(o.label + ' ' + o.description), `选项含技术细节：${JSON.stringify(o)}`);
  }
  const raw = JSON.stringify(d);
  for (const bad of ['462', '910', 'refs/', 'scripts/', 'makeFormDecision', 'chaseStep', '--force', 'rules_version', 'docs/design/chase.md']) {
    assert.ok(!raw.includes(bad), `pending.json 不得出现 ${bad}：${raw}`);
  }
  const md = pendingMd(repo);
  const head = stripAnswerSection(md);
  for (const section of ['## 问题是什么', '## 你要决定什么', '## 选项与风险', '## 推荐与理由', '## 如何回答']) {
    assert.ok(md.includes(section), `pending.md 缺少「${section}」\n${md}`);
  }
  for (const bad of ['462', '910', 'refs/', 'scripts/', 'makeFormDecision', 'chaseStep', '--force', 'rules_version', 'docs/design/chase.md']) {
    assert.ok(!head.includes(bad), `pending.md 题面区不得出现 ${bad}：\n${md}`);
  }
  assert.ok(!TECH_BANNED_RE.test(head), `pending.md 题面区含技术细节：\n${md}`);
});

test('白话-6 await_user 题面含技术细节时自动脱敏后再落盘', async (t) => {
  const repo = mkTempRepo(t);
  writeNext(repo, makeNext({
    status: 'await_user', prompt_file: null, next_stage: 'S2',
    user_question: '角色偏移 12px 且有 300 行新代码，按哪条路走？', reason: '改动在 scripts/build.mjs 里，需要你拍板',
  }));
  const r = await runCli(['run', '--repo', repo]);
  assert.equal(r.status, 2, r.stdout + r.stderr);
  const d = readPending(repo);
  const raw = JSON.stringify(d);
  for (const bad of ['12px', '300 行', 'scripts/build.mjs']) {
    assert.ok(!raw.includes(bad), `pending.json 不得出现 ${bad}：${raw}`);
  }
  assert.ok(!TECH_BANNED_RE.test(d.question + ' ' + d.context), `${d.question} | ${d.context}`);
  assert.ok(pendingMd(repo).includes('## 问题是什么'));
});


test('白话-7 反向不误伤：「进行数值平衡」「晚上 8:30」「3:1」「iPhone/macOS」等正常白话可通过', async (t) => {
  const repo = mkTempRepo(t);
  const r = await runCli([
    'decision', 'write',
    '--question', '晚上 8:30 前要定下来：进行数值平衡时，两种方案按 3:1 分配，iPhone 和 macOS 两边都要看，选哪个？',
    '--context', '这次先做数值平衡，晚上 8:30 要给结论；不做别的。',
    '--options', '先做 iPhone 版|先做 macOS 版',
    '--descriptions', '先把手机端效果调稳，按 3:1 试一版|先把电脑端效果调稳，晚上 8:30 前给结论',
    '--costs', '约半天|约一天',
    '--reason', '先保 iPhone 和 macOS 的基础体验',
    '--repo', repo,
  ]);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const d = readPending(repo);
  assert.ok(d.question.includes('进行数值平衡') && d.question.includes('8:30') && d.question.includes('3:1'), d.question);
  assert.ok(d.options.some((o) => o.label.includes('iPhone')) && d.options.some((o) => o.label.includes('macOS')), JSON.stringify(d.options));
  assert.ok(pendingMd(repo).includes('## 问题是什么'));
});

test('白话-8 反向对照：真实技术细节仍被拒（路径文件:行号 / 代码行数 / 两段 camelCase / design-gate --questions）', async (t) => {
  // 决策写：带路径的 文件:行号、代码行数、两段 camelCase
  const badCases = [
    ['--question', '问题在 src/main.gd:24 那里，选哪个？'],
    ['--reason', '因为 scripts/build.mjs:88 报错了'],
    ['--question', '这段代码行数超了，选哪个？'],
    ['--options', '按 handleInputEvent 处理|先停下'],
  ];
  for (const [flag, val] of badCases) {
    const repo = mkTempRepo(t);
    const args = ['decision', 'write', '--question', '现在怎么办？', '--options', '继续推进|先停下', '--reason', '按当前情况推荐', '--repo', repo];
    const i = args.indexOf(flag);
    if (i >= 0) args[i + 1] = val;
    else args.push(flag, val);
    const r = await runCli(args);
    assert.notEqual(r.status, 0, `${flag}=${val} 应被拒绝`);
    assert.ok((r.stderr + r.stdout).includes('老板汇报式白话'), r.stderr + r.stdout);
    assert.equal(fs.existsSync(path.join(repo, '.cache', 'loop', 'decisions', 'pending.json')), false);
  }

  // design-gate：--questions 含技术细节被拒，不写确认板
  const repoQ = mkTempRepo(t);
  const rq = await runCli(['design-gate', 'combat-ai', '--feature', '新增战斗玩法', '--questions', '敌人偏移 12px 怎么调？|要不要做？', '--repo', repoQ]);
  assert.notEqual(rq.status, 0);
  assert.ok((rq.stderr + rq.stdout).includes('老板汇报式白话'), rq.stderr + rq.stdout);
  const dir = path.join(repoQ, '.cache', 'design-board');
  assert.equal(fs.existsSync(dir) ? fs.readdirSync(dir).length : 0, 0);
});
