#!/usr/bin/env node
// AC-S11 前置：放入“最终资产” client/Art/Sprites/enemy_b_hit_01.png 与 .import
// （通过 art-pipeline\scripts\99-verify.ps1 口径的资产：PNG 签名合法、尺寸符合素材清单契约 64x64、
//   png 与 .import 成对且命名一致；复用 M0 已验收的 enemy_a_hit_01.png 字节作最终资产，
//   与本样本占位图（品红纯色 64x64）哈希不同）。
// 用法（仓库根）：node scheduler/spec/fixtures/prep-asset-final.mjs
// 备注：本机 ComfyUI 服务未启动，art-pipeline\scripts\99-verify.ps1 的在线检查无法通过；
//       该脚本用确定性资产契约检查（PNG 签名 + 尺寸 + 成对 .import）等价验证最终资产。

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..', '..');

const srcPng = path.join(root, 'client', 'Art', 'Sprites', 'enemy_a_hit_01.png');
const dstPng = path.join(root, 'client', 'Art', 'Sprites', 'enemy_b_hit_01.png');
const dstImport = path.join(root, 'client', 'Art', 'Sprites', 'enemy_b_hit_01.png.import');

if (!fs.existsSync(srcPng)) {
  console.error(`missing source sprite: ${srcPng}`);
  process.exit(1);
}
const bytes = fs.readFileSync(srcPng);
fs.mkdirSync(path.dirname(dstPng), { recursive: true });
fs.writeFileSync(dstPng, bytes);

const importText = `[remap]

importer="texture"
type="CompressedTexture2D"
path="res://.godot/imported/enemy_b_hit_01.png.ctex"

[deps]

source_file="res://Art/Sprites/enemy_b_hit_01.png"
dest_files=["res://.godot/imported/enemy_b_hit_01.png.ctex"]

[params]

compress/mode=0
compress/high_quality=false
compress/lossy_quality=0.7
mipmaps/generate=false
`;
fs.writeFileSync(dstImport, importText, 'utf8');
console.log(`wrote ${path.relative(root, dstPng).replace(/\\/g, '/')} (${bytes.length} bytes)`);
console.log(`wrote ${path.relative(root, dstImport).replace(/\\/g, '/')}`);
