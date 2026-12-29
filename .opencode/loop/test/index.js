// index.js — 让 `node --test .opencode/loop/test/` 在 Node 24（Windows 不接受目录参数）下也能跑全部用例
// 单独运行某个文件仍可用：node --test .opencode/loop/test/iter-loop.test.mjs
require('./iter-loop.test.mjs');
require('./decision-channel.test.mjs');
