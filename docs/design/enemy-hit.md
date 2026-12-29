# 敌人受击（enemy-hit）

> **已废止（2026-12-29）**：本文已被 `docs/design/enemy-hurt.md` 取代，仅作历史留档；正文全部口径不再生效（含「受击是否带击退（暂按无击退）」、单帧 `enemy_b_hit_01` 素材清单等），一律以 `docs/design/enemy-hurt.md`（0.4.0）为准。

状态：已废止（被 `docs/design/enemy-hurt.md` 取代）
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
