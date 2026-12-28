#!/usr/bin/env node
// 薄转发入口：工作区 .opencode/plugins/scheduler/watchdog.mjs
// 把 `node .opencode/plugins/scheduler/watchdog.mjs ...` 原样转给全局实现
// `~/.config/opencode/plugins/scheduler/watchdog.mjs`（stdio 继承，退出码透传），
// 并把工作区根（本文件向上 3 级 = <工作区>/.opencode/plugins/scheduler/watchdog.mjs）通过
// 环境变量 SCHEDULER_WORKSPACE_ROOT 传给全局实现。

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const workspaceRoot = path.resolve(here, '..', '..', '..');
const globalWatchdog = path.join(os.homedir(), '.config', 'opencode', 'plugins', 'scheduler', 'watchdog.mjs');

if (!fs.existsSync(globalWatchdog)) {
  console.error(`[scheduler-watchdog] 找不到全局实现: ${globalWatchdog}`);
  process.exit(2);
}

const res = spawnSync(process.execPath, [globalWatchdog, ...process.argv.slice(2)], {
  stdio: 'inherit',
  cwd: process.cwd(),
  env: {
    ...process.env,
    SCHEDULER_WORKSPACE_ROOT: process.env.SCHEDULER_WORKSPACE_ROOT || workspaceRoot,
  },
});

if (res.error) {
  console.error(`[scheduler-watchdog] 转发失败: ${res.error.message}`);
  process.exit(1);
}
process.exitCode = typeof res.status === 'number' ? res.status : 1;
