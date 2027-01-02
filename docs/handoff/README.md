# 交接文档索引（docs/handoff）

每轮迭代收口（S7 / S8）必须写一份 `IT-###-<topic>.md`（≤120 行、六节 + 可复制「新会话开工指令」）并在本表登记；`version.json.handoff`、本索引与设计文档 `### Iteration` 条目三处一致。

## 索引

| 迭代号 | 文件 | 主题 | 日期 | 状态 |
|---|---|---|---|---|
| IT-000 | `docs/handoff/IT-000-doc-flow.md` | 文档产出接入（语雀新库目录、docs_flow 工具、设计模板、收尾三项强制输出） | 2026-12-29 | 历史 |
| IT-001 | `docs/handoff/IT-001-art-neon-boss.md` | 像素霓虹美术切换（45 张素材 + 管线脚本）+ 章末 Boss 战设计 | 2026-12-29 | 历史 |
| IT-002 | `docs/handoff/IT-002-art-animation.md` | 美术表现优化：8 向动画 / 手持武器 / 场景与门 / 受击动画 | 2026-12-29 | 历史 |
| IT-003 | `docs/handoff/IT-003-ui-polish.md` | UI 素材接入与视觉打磨（场景/门/道具/受击/UI） | 2026-12-30 | 历史 |
| IT-004 | `docs/handoff/IT-004-ui-polish2.md` | UI 视觉打磨第二批（方案 1 冷青·克制工艺风） | 2026-12-30 | 历史 |
| IT-005 | `docs/handoff/IT-005-boss-battle.md` | 章末 Boss 战程序实现（boss 房、两阶段 4 种攻击、敌方子弹与召唤） | 2026-12-30 | 历史 |
| IT-006 | `docs/handoff/IT-006-collision.md` | 障碍碰撞层与预设出生点（同源布局、四边墙带、预设出生点、Boss 冲刺停障、召唤避障、红绿灯碰撞） | 2026-12-31 | 历史 |
| IT-007 | `docs/handoff/IT-007-nav.md` | 敌人 AI 避障寻路（32px 网格 BFS 距离场、24/48 双档、不可达退化、击退重映射） | 2026-12-31 | 历史 |
| IT-008 | `docs/handoff/IT-008-art-compliance.md` | 美术遗留与合规（停用 `pixel-art-xl`、Qwen-Image 2512 重出 19 张素材、删 6 张旧固定名别名与回退逻辑、脚本 Nit 8 项 + 色彩检查固化、性能小优化） | 2026-12-31 | 当前 |
| IT-009 | `docs/handoff/IT-009-ai-art.md` | 全部素材改 Qwen 出图与后处理（455 张素材清单 / 452 实际变更 + 3 张界面填充条字节同、新增后处理与校验脚本、地铁图块重出降噪） | 2027-01-01 | 当前 |
| IT-010 | `docs/handoff/IT-010-tweak.md` | 画面微调（组 1 亮度层次 / 组 2 跨图风格 / 组 3 主角朝向与节奏 / 组 6 车辆俯视 12 张；组 4 界面与图标、组 5 检查脚本与文档欠账拆版移至 IT-011） | 2027-01-01 | 当前 |
| IT-011 | `docs/handoff/IT-011-ui-icons-checks.md` | 界面与图标统一 + 检查脚本与文档欠账（组 4 界面 2 张面底色 / 13 张图标亮度与霓虹 / 冲锋枪手部图；组 5 `art_checks.py` 65 锁定字段、`check_art_metrics.py` 实测化、三脚本头 4.1.0、`.gitignore`、§13 Q-15/18/19/22 关闭；新增 `tweak_icons.py`） | 2027-01-01 | 当前 |
| IT-012 | `docs/handoff/IT-012-review-followup.md` | 人工视觉复看与待确认项处置（图标框底 `#1d2836` 渲染层、smg 重做、门开口 `(17, 46)` / `SAME_MIN` 0.840、楼 6 张原色 + 正俯视重画、地铁 5 张正俯视重画、街景连续霓虹去散点；§13 Q-30/32/34/35/37 关闭，Q-33/36 通过关闭） | 2027-01-01 | 当前 |
| IT-013 | `docs/handoff/IT-013-street-neon-shadow.md` | 街景霓虹美感与楼/车阴影修正（街景霓虹改真实街边招牌式分布 + 簇数/单簇/占比区间门禁、楼 6 张与车 12 张去右下硬阴影留白透明、道具断言改留白区口径；§13 Q-41/Q-42 新增） | 2027-01-02 | 当前 |
| IT-014 | `docs/handoff/IT-014-visual-tweak-r3.md` | 画面微调第三轮（01/04 楼屋顶暗环改 1 px 同色系亮描边 + 6 栋统一 `#161d2b` 自然投影、街景删 4 块条状霓虹保留灯箱并补 4 组成组方形橱窗灯、7 张技能/buff 图标提亮；§13 Q-43 新增、P3 登记 Q-44） | 2027-01-02 | 当前 |
| IT-015 | `docs/handoff/IT-015-art-checks-cleanup.md` | 检查脚本 P3 清理与自动化回归固化（10 条遗留 L-1～L-9、L-12 清理 + 新增 `art/scripts/art_selftest.py` 反向验证 T0–T6 + 01/04 楼本体 md5 基线锁定 + `art-selftest` 以 observe 登记门禁；§13 Q-45 新增） | 2027-01-02 | 当前 |
| IT-016 | `docs/handoff/IT-016-nano-banana-samples.md` | amr/nano-banana-3 原画样片试点（第一章街景 + 主角/3 小怪/Boss 像素版样片、主角=人类敌人=僵尸、§13 Q-46 新增） | 2027-01-02 | 当前 |
| IT-017 | `docs/handoff/IT-017-actor-restyle.md` | 样片造型落地小结算口（路线④ AI 直出帧管线 + 主角 8 向 48 帧打样 + 像素检测 / 主角方向动作一致性两项检测；其余角色回退基线；4 向 + 主角单手/双手两套帧 + 全角色批量拆 IT-018） | 2027-01-02 | 当前 |
| IT-018 | `docs/handoff/IT-018-directions-two-hold.md` | 全游戏 4 向 + 主角单手/双手两套帧（48 帧）+ 第二关 Boss 新出源图纳入管线 + 武器 `hold` 字段（数据驱动，经配置模型与 bridge）+ 敌人朝向缓冲平滑 + 阈值重校准；素材总数 296 | 2027-01-02 | 当前 |
| IT-019 | `docs/handoff/IT-019-visual-review-record.md` | 观感反馈记录（用户 4 条观感反馈 + 3 项遗留定位；L0 纯记录，改图放下一迭代） | 2027-01-02 | 当前 |
| IT-020 | `docs/handoff/IT-020-visual-rework.md` | 主角观感返工（3/4 斜俯视 + 8 向 + 空手源图 16 张 + 单手/双手瞄准 + 武器小图重画 + 行走动画 + 形态/一致性/部件/朝向检测；仅主角，小怪/Boss/商人/场景不动） | 2027-01-03 | 当前 |

## 维护约定

- 新交接只追加登记，不删除、不改写旧交接。
- 文件名：`IT-###-<topic>.md`，topic 小写 kebab-case。
- 三处一致：交接文档迭代号、`version.json.iteration_id` / `handoff`、设计文档 `### Iteration` 条目 `IT-###`。

## 文档流程工具（`scripts/docs_flow.py`）用法与退出码

| 子命令 | 用法 | 说明 |
|---|---|---|
| pull | `python scripts/docs_flow.py pull <slug>` | 拉最新正文到 `.cache/yuque/<slug>.md`（文件头「缓存，以语雀为准」）并留 `<slug>.bak.md` |
| push | `python scripts/docs_flow.py push <slug> <local.md>` | 去缓存头整篇回写；回写前把**回写前远端旧正文**备份到 `<slug>.bak.md`（不复制本地已改缓存）；立即读回复核逐字一致才成功（不一致退出码 4） |
| set-status | `python scripts/docs_flow.py set-status <slug> <草稿\|评审中\|已完成\|已归档> --column <Idea\|Pending\|Finished> [--confirm] [--user-exempt]` | 状态与移栏同一次动作；已完成/已归档必须 `--confirm`；置已归档走 archive 同一套检查（Open 为空/验证债/关联引用），不得绕过；移栏失败自动回滚；常青文档不可改状态 |
| archive | `python scripts/docs_flow.py archive <slug> [--confirm] [--user-exempt]` | 归档前检查 Open 为空、验证债清或用户豁免、关联文档引用已更新；不满足拒绝并退出码 3；永不删除文档；移栏/复核失败自动回滚 |
| import-ac | `python scripts/docs_flow.py import-ac <slug> [--format full\|brief] [--kind design] [--group G-XXX] [--layer L4] [--out <path>] [--execute]` | 读取缓存验收表，默认只输出等价 `cli.mjs ac import` 命令，不写文件、不改 `scheduler/**` 与既有 changelog；加 `--execute` 才生成 body 文件并入库 |

| 退出码 | 含义 |
|---|---|
| 0 | 成功（push 含读回复核一致；set-status / archive 含状态与分栏复核） |
| 1 | 运行错误（语雀 API 失败、文件读取失败等） |
| 2 | 参数错误（非法状态 / 非法分栏 / 状态与分栏不匹配） |
| 3 | 前置条件拒绝（archive 条件不满足、set-status/archive 缺 `--confirm`、缓存不存在等） |
| 4 | 读回复核失败或移栏失败（push 正文与本地不一致，或状态 / 分栏复核不一致；已尽力回滚） |
