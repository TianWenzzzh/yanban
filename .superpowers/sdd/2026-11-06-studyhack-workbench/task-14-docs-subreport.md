# Task 14 实施子代理报告（docs/ 证据模板分支）

- 角色：docs-template implementer（CONTROLLER-HYBRID 任务的 docs 分支）
- 范围：仅 `docs/VALIDATION.md`、`docs/competition/qoder-evidence.md`、`docs/competition/rehearsal.md` 三个模板
- 明确未做：未触碰 `.qoder/`；未调用 skill-creator / knowledge-plan；未跑 /skills；未派生任何子代理；未跑 git；未改产品代码；未装依赖；未做云操作。
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库）

## 1. BASE 验证（编辑前，强制）

命令（自接退出码，不信管道尾 rc）：
```
cd "D:/AIC智能体互联/code/yanban-studyhack"
sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-13-head.sha256 > /tmp/base-check.txt 2>&1
ec=$?; echo "RC=$ec"; grep -c ': OK$' /tmp/base-check.txt; grep -c 'FAILED' /tmp/base-check.txt; exit $ec
```
结果（实测）：**RC=0，72 OK，0 FAILED**。manifest 存在，live tree 与 `task-13-head` 完全一致，无漂移，准许编辑。

## 2. 创建的三个文件（白名单内，clean create）

| 文件（绝对路径） | 行数 | 备注 |
|---|---|---|
| `D:/AIC智能体互联/code/yanban-studyhack/docs/VALIDATION.md` | 116 | 新建 |
| `D:/AIC智能体互联/code/yanban-studyhack/docs/competition/qoder-evidence.md` | 82 | 新建（`docs/competition/` 目录本轮 `mkdir -p` 创建，原先不存在） |
| `D:/AIC智能体互联/code/yanban-studyhack/docs/competition/rehearsal.md` | 89 | 新建 |

均为模板（含 `<...>` 填写位），非已完成报告；无覆盖任何既有文件。

## 3. R14-5 逐条覆盖

### docs/VALIDATION.md
- 实测/推断/未验证三分：第 0 节定义 + 全文每表带「判定」列按三分标注。
- 每轮构建指纹表：第 2 节，含 productName / APP_VERSION / dist 清单 / 每文件 SHA-256 / 字节 / 首屏 JS gzip / 总传输 gzip，全部为填写位，未硬编过期数字；APP_VERSION 要求现读 `functions/config.ts`。
- 浏览器验收桌面+移动+console+截图目视：第 3 节四面表，截图要求逐张 Read。
- 公网仅授权后未登录验收：第 4 节，未授权整体标未验证，HTTP 200/发布状态不替代功能检查。
- Deno/云端未执行如实列出：第 5 节（本机无 Deno、云属 Task 16 授权、测试禁调真实模型）。
- 引用真实 artifacts 文件名/路径模式：第 1 节给路径模式 `artifacts/<UTC>-verify/manifest.json`、`artifacts/<UTC>-e2e/<suite>/browser-evidence.json`，并标注真实存在示例 `20261107T094450Z-verify/manifest.json`（明确数字属该轮、不得抄成本轮结论）。

### docs/competition/qoder-evidence.md
- SDD 台账/简报/报告/快照清单/评审包链接位：第 1 节表，路径模式指向 `progress.md`、`task-N-brief.md`、`task-N-report.md`、`task-N-head.sha256`、`task-N-review-package.diff`、`task-N-review.md`、`goal-completion-audit.md`。
- 工具使用：第 2 节列 subagent-driven-development / TDD / systematic-debugging / verification-before-completion / rendered-artifact-visual-verification，各带调用证据位；并按名引用 studyhack-qa / studyhack-release（不臆造正文）。
- 恢复模式：第 3 节「代理失败→控制器实测→done/remaining 映射→新代理续跑」四阶段表。
- 不编造数字/排名、排行榜数字不作社会效益证据：文件头硬约束 + 第 4 节自检清单逐条钉死。

### docs/competition/rehearsal.md
- 三主流程脚本：主流程 1（30 秒示例核对摘要证据，示例标识、零 compare）、主流程 2（3 分钟真实检索筛选比较导出，真实标识、导出名现读 ExportMenu）、主流程 3（复访本地状态+手动追新）。
- 未登录自测清单：独立章节，含桌面/移动/console/截图目视/未知格/导出/公网未授权标未验证。
- 已知限制话术：表格（无 Deno、云未授权、测试不调真实模型、无证据格、赛事结果不可承诺、范围边界），统一「尚未验证/本轮未执行+原因」口径。
- 与 product.md 对齐：三主流程、2–4 篇有摘要论文、追新仅用户主动触发只报新论文、禁止 PDF/账号云同步/长篇综述，均现读 `.qoder/rules/product.md` 与规格第 1 节后写入。

## 4. 引用的真实 artifacts / 源文件（及核实方式）

均经 `ls` / Read 现读确认存在：
- `artifacts/20261107T094450Z-verify/manifest.json`（Read 确认 overallRc=0、五步、e2e 汇总；作为命名形态示例引用，数字未抄成模板结论）。另有 `20261107T093719Z-verify/`。
- `artifacts/20261107T094450Z-e2e/{library,matrix,follow-up,states,accessibility}/browser-evidence.json`（find 确认五个 suite 均存在）+ `run-all-summary.json`。
- `functions/config.ts`（Read 确认 APP_VERSION='0.1.0'、DAILY_COMPARE_LIMIT=60、GLM_MODEL='glm-4-flash'；模板要求现读而非硬编）。
- `scripts/verify.mjs`（Read 确认 test→typecheck→build→checkDist→run-all 顺序、spawnSync 真实 rc、manifest 路径形态）。
- `src/components/ExportMenu.tsx` / `functions/core/export`（grep 确认 papersToCsv/matrixToCsv/projectToMarkdown 与 .csv/-matrix.csv/.md 导出名）。
- `.superpowers/sdd/2026-11-06-studyhack-workbench/`（ls 确认 progress.md、task-13-head.sha256、task-13-report.md、task-13-review-package.diff、task-11-controller-worksheet.md、task-10-fix-1-* 等真实存在，作为链接位示例）。
- `.qoder/rules/product.md`、`.qoder/rules/delivery.md`（现读，只读引用，未修改）。

## 5. 文件白名单自检（编辑后重跑 BASE）

命令：
```
sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-13-head.sha256 > /tmp/base-recheck.txt 2>&1
ec=$?; echo "RC=$ec"; grep -c ': OK$'; grep -c 'FAILED'
grep -E 'docs/VALIDATION.md|docs/competition/qoder-evidence.md|docs/competition/rehearsal.md' task-13-head.sha256
```
结果（实测）：**RC=0，72 OK，0 FAILED**；三个新文件均**不在** manifest 中（grep 无匹配，clean creates）。即：manifest 覆盖的 72 个文件全部未改动，本轮唯一新增为白名单内三个 docs 模板（及 `docs/competition/` 目录）。无越界写入。

## 6. 已知限制

- 三个文件是模板，含大量 `<...>` 填写位；本轮未运行 `npm run verify`、未做浏览器验收（不属 docs 分支职责，且会新增 artifacts/ 写入超出白名单）。模板内所有数字均为填写位或明确标注的「示例路径该轮数字」，无伪造本轮指标。
- studyhack-qa / studyhack-release 仅按名与 brief 给定口径引用，正文由控制器经 skill-creator 创建；Step 4 实调标「待控制器实调」。
- 未核实控制器分支的 `.qoder/` 产物（不在本子代理范围）。
- 快照校验依赖 `sha256sum`（Git Bash 提供），未用 git。

## 7. 回控制器

- 状态：DONE
- 一行摘要：BASE 72 OK/RC=0，三个 docs 证据模板按 R14-5 创建（116/82/89 行），编辑后重跑 BASE 仍 72 OK/0 FAILED，三新文件不在 manifest，无越界。
- concerns：
  1. 模板内 studyhack-qa/release 实调与 .qoder/ 产物由控制器负责，本子代理未碰。
  2. 模板未填真实本轮数字（设计如此）；控制器/后续验收轮需按填写位现读采集。
  3. `docs/competition/` 为本轮新建目录（白名单隐含），如控制器快照策略需登记新目录请知悉。