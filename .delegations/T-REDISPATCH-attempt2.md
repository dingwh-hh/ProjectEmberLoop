# T-REDISPATCH 第 2 次派发简报（重派，attempt= 2）

## 目标
AC-S12 固定样本：首次判据必 fail（输出 fail= 1，期望 fail= 0），重派 attempt=2 用新会话写修复标记后判据 pass

## 上下文路径
- 原简报：scheduler/spec/fixtures/task-redispatch.json
- 判据输出证据：docs/evidence/scheduler/（verdicts-S12-attempt1.json 与各 AC 证据）

## 边界
- 只在允许清单内改动；不得改任务样本与判据清单；不得顺手改无关文件。

## 交付物
- docs/evidence/scheduler/result-T-REDISPATCH.json
- docs/evidence/scheduler/redispatch-fixed.txt

## 验证
- AC-REDISPATCH-SAMPLE: python -c "import os; print('fail= %d' % (0 if os.path.exists('docs/evidence/scheduler/redispatch-fixed.txt') else 1))"

## 上次失败回执
failed_ac= ["AC-REDISPATCH-SAMPLE"]
失败命令: python -c "import os; print('fail= %d' % (0 if os.path.exists('docs/evidence/scheduler/redispatch-fixed.txt') else 1))"
expected= {"key":"fail","op":"==","value":0}
actual= {"fail":1}
失败输出摘录: docs/evidence/scheduler/AC-REDISPATCH-SAMPLE.txt（≤10 行）
  fail= 1
上次改动文件: ["docs/evidence/scheduler/redispatch-attempt1.txt"]
本次要求: 只做一项修复：重派第 2 次尝试：写入修复标记 docs/evidence/scheduler/redispatch-fixed.txt（使 fail= 0）（docs/evidence/scheduler/redispatch-fixed.txt），使 AC-REDISPATCH-SAMPLE 判据回到 pass；不得改动 scheduler/spec/fixtures/task-redispatch.json 与判据清单。
