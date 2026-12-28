#!/usr/bin/env node
// 预算三项自检（《游戏自动化-完整方案》§12.4）：max_steps / max_tokens / max_minutes 各自触发预算终止的原因串。
// 用法（仓库根）：node scheduler/spec/fixtures/budget-selftest.mjs
// 说明：max_steps 另有真实派发样本 task-budget-one.json（AC-S3）；max_tokens / max_minutes 需真实模型用量与墙钟，
//       固定样本无法稳定触发，故在此直接对 task-graph.mjs 的 normalizeBudget / budgetExhausted 做自检。

import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const globalTaskGraph = path.join(os.homedir(), '.config', 'opencode', 'plugins', 'scheduler', 'task-graph.mjs');
const { normalizeBudget, budgetExhausted } = await import(pathToFileURL(globalTaskGraph).href);

const now = Date.now();
let failed = 0;
const check = (name, actual, want) => {
  const ok = typeof actual === 'string' && actual.includes(want);
  if (!ok) failed += 1;
  console.log(`${name}= ${ok ? 'pass' : 'fail'} | ${actual || '(empty)'}`);
};

// 0) normalizeBudget 缺省 max_tokens = 150000；预算未超时不终止
const defBudget = normalizeBudget({ id: 'T-defaults' });
check('default_max_tokens', `max_tokens=${defBudget.maxTokens}`, 'max_tokens=150000');
check('within_budget_reason_empty', `reason=${budgetExhausted({ budget: defBudget, executed: 0, totalTokens: 0, startedAt: now, now })}`, 'reason=');

// 1) max_steps：executed >= max_steps 触发
const bSteps = normalizeBudget({ id: 'T-steps', budget: { max_steps: 1 } });
check('budget_max_steps', budgetExhausted({ budget: bSteps, executed: 1, totalTokens: 0, startedAt: now, now }), 'budget.max_steps=1 exhausted');

// 2) max_tokens：total_tokens > max_tokens 触发（显式值 + 缺省 150000）
const bTokens = normalizeBudget({ id: 'T-tokens', budget: { max_tokens: 100 } });
check('budget_max_tokens', budgetExhausted({ budget: bTokens, totalTokens: 101, startedAt: now, now }), 'budget.max_tokens=100 exhausted');
check('default_max_tokens_exhausted', budgetExhausted({ budget: defBudget, totalTokens: 150001, startedAt: now, now }), 'budget.max_tokens=150000 exhausted');

// 3) max_minutes：now - startedAt > max_minutes * 60000 触发
const bMinutes = normalizeBudget({ id: 'T-minutes', budget: { max_minutes: 1 } });
check('budget_max_minutes', budgetExhausted({ budget: bMinutes, totalTokens: 0, startedAt: now - 60001, now }), 'budget.max_minutes=1 exhausted');

console.log(`selftest= ${failed === 0 ? 'pass' : 'fail'}`);
process.exitCode = failed === 0 ? 0 : 1;
