#!/usr/bin/env node
// AC-S10 前置产物生成（按《游戏自动化-完整方案》§2.4 校验关口形态）：
//   - 生成 docs/design/enemy-hit.md（策划段交接物：头部 6 字段 + 6 个必需章节，不含引擎/代码字眼）
//   - 校验 shared/data/combat.json 通过 shared/data/combat.schema.json（schema OK）
// 用法（仓库根）：node scheduler/spec/fixtures/prep-segment-handoff.mjs
// 备注：M0 起 shared/data/combat.json 已存在且合法；本脚本不重写它，只做 schema 校验。

import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..', '..');

const designDoc = `# 敌人受击（enemy-hit）

状态：已评审
负责人：策划段（编排器起草，人评审）
范围：敌人被玩家子弹击中后的掉血、死亡判定与受击反馈；不含服务端逻辑
关联配置：shared/data/combat.json
关联 proto：无
版本：0.1.0

## 需求摘要

敌人被子弹击中按武器伤害掉血；血量到 0 判定死亡并停止受击；受击时闪白 120ms。

## 玩法规则

- 每发子弹命中敌人扣 weapon.damage 点血，敌人血量最低为 0。
- 敌人血量归零后再受击不再掉血、不再触发受击反馈。
- 同屏敌人按 enemies 配置的 maxHp / speed / contactDamage / contactCooldownMs 生效。

## 数值与配置

单源真相：shared/data/combat.json（键名：weapon.damage、weapon.cooldownMs、enemies[].maxHp、enemies[].hitFlashMs、enemies[].contactCooldownMs、map.width、map.height）。

## 素材清单

| 资产名 | 类别 | 路径 | 画布尺寸 | 锚点 pivot | 帧数 | 命名 | 优先级 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| enemy_b_hit_01 | sprite | client/Art/Sprites/enemy_b_hit_01.png | 64x64 | (32,32) | 1 | enemy_<id>_hit_<frame>.png | P1 |

## 验收与不做

验收：命中一次掉血、血量不为负、死亡后不再受击。
不做：多段伤害、无敌帧、服务端同步。

## 待确认

受击是否带击退（暂按无击退）；闪白时长由人试玩后调 shared/data/combat.json。
`;

const docFile = path.join(root, 'docs', 'design', 'enemy-hit.md');
fs.mkdirSync(path.dirname(docFile), { recursive: true });
fs.writeFileSync(docFile, designDoc, 'utf8');
console.log(`wrote ${path.relative(root, docFile).replace(/\\/g, '/')}`);

const need = ['状态：', '负责人：', '范围：', '关联配置：', '关联 proto：', '版本：', '需求摘要', '玩法规则', '数值与配置', '素材清单', '验收与不做', '待确认'];
const missing = need.filter((k) => !designDoc.includes(k));
console.log(`missing_fields= ${missing.length}`);

const badRe = /Godot|Node2D|func main\(|CREATE TABLE/;
const hits = designDoc.split(/\r?\n/).filter((l) => badRe.test(l));
console.log(`forbidden_hits= ${hits.length}`);

const py = process.env.SCHEDULER_PYTHON || 'python';
const schemaCheck = spawnSync(
  py,
  ['-c', "import json,jsonschema; jsonschema.validate(json.load(open('shared/data/combat.json',encoding='utf-8')), json.load(open('shared/data/combat.schema.json',encoding='utf-8'))); print('schema OK')"],
  { cwd: root, encoding: 'utf8' },
);
process.stdout.write(schemaCheck.stdout || '');
if (schemaCheck.stderr) process.stderr.write(schemaCheck.stderr);
if (schemaCheck.status !== 0 || missing.length > 0 || hits.length > 0) process.exitCode = 1;
