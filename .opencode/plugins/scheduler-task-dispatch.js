// 工作区自动加载入口：把全局调度插件（~/.config/opencode/plugins/scheduler/task-dispatch.mjs）
// 挂进本工作区（.opencode/plugins/ 下的顶层文件会被 opencode 自动加载；子目录不会）。
// 插件本体只存一份，放在全局 ~/.config/opencode/plugins/scheduler/（A 方案：框架全局一份，§12.3.2）。

import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const globalPlugin = path.join(os.homedir(), ".config", "opencode", "plugins", "scheduler", "task-dispatch.mjs");
const mod = await import(pathToFileURL(globalPlugin).href);
const plugin = mod.default;

export default plugin;
