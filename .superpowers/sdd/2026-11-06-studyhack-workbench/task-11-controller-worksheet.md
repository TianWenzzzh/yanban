# Task 11 控制器复核工作单（报告到达后逐项执行）

BASE = task-10-fix-1-head（61 文件清单 task-10-fix-1-head.sha256）。
触发条件：task-11-report.md 落盘 + 后台代理完成通知。在此之前不跑 build/test/截图（代理正写 src/e2e 并跑自己的浏览器 harness，并发会污染证据）。

## 步骤 1 — drift check（白名单核对）

从项目根跑 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-10-fix-1-head.sha256`。
预期 FAILED（=Task 11 改动）恰好以下白名单，多一个即违规：
- src/App.tsx（F7/item11/item10/N2）
- src/components/ComparisonMatrix.tsx（F4/F5）
- src/components/ExportMenu.tsx（F9）
- src/globals.css（移动/无障碍样式，若改了）
- tests/app-reducer.test.ts（F7/F8/N3/item11 单测）
- e2e/library.mjs（R10-1）、e2e/matrix.mjs（N1）、e2e/follow-up.mjs（M4）
新增（清单里没有，须单独 node --check）：e2e/states.mjs、e2e/accessibility.mjs。
其余 60 文件必须 OK。记录 FAILED 名单到 controller 证据目录。

## 步骤 2 — fresh gates（控制器独立重跑，env 覆盖到 controller 目录）

mkdir -p artifacts/2026-11-07-task-11-controller
- npm test（全量）→ unit log + RC
- npm run typecheck → RC
- npm run build → build log + RC
- 五套件重跑（env 覆盖，避免撞代理目录）：
  STATES_EVIDENCE=2026-11-07-task-11-controller-states node e2e/states.mjs
  A11Y_EVIDENCE=2026-11-07-task-11-controller-a11y node e2e/accessibility.mjs
  MATRIX_EVIDENCE=2026-11-07-task-11-controller-matrix node e2e/matrix.mjs
  LIBRARY_EVIDENCE=2026-11-07-task-11-controller-library node e2e/library.mjs（期望 10/10）
  TASK10_EVIDENCE=2026-11-07-task-11-controller-followup node e2e/follow-up.mjs（期望 12/12 + M4）
  注意：套件 run(browser,harness) 需经 harness 启动；现读各套件 isDirectRun 入口确认直跑命令。
- 每条命令 ec=$? 自己接住，落 run.log + exit-codes.txt。

## 步骤 3 — dist 指纹重算

node zlib level-9 gzip + SHA-256，对 dist 逐文件算 {path,sha256,bytes,gzipBytes}。
预算：首屏初始 JS ≤200 KiB gzip；首屏总传输 ≤350 KiB gzip。与报告指纹表逐值比对。

## 步骤 4 — 逐张目视截图（rendered-artifact-visual-verification）

Read 每一张：desktop/mobile × states/a11y/matrix/library/followup + focus/429/storage-fail/drawer。
检查：中文无方框、无裁剪、focus ring 在声称处可见、setViewportSize 后有 sleep(300) settle（R10-F1-INST）。
文本层先抠数字再下像素判据；窄视口 scrollWidth<=innerWidth。

## 步骤 5 — 11 项延期裁决 file:line 核实（现读生产代码，不信报告抄本）

| 项 | base 缺口 | GREEN 核实点 |
|---|---|---|
| F7 | App.tsx:231 接受 payload.items | 删除过度接受，只认 {requestId,matrix}；:221-227 注释同步；单测 :54 拒旧形状 |
| item11 | App.tsx:583-590 缺顶层 failedSources | followup/success 返回态加 failedSources:action.failedSources；单测 :174/:183 |
| item10 | App.tsx:797 无条件「检索完成」 | 200+papers:[]+全 LIVE_SOURCES 失败→诚实文案；2-of-3 保持正常+部分注记(:799-800)；states 腿 |
| N2 | App.tsx:996 缓存命中早退未关提示 | 早退同时 dispatch compare/notice/cancel；与 N1 同腿断言提示关闭+零请求 |
| F9 | ExportMenu.tsx:30 stem 无 -sample | sample 模式三文件名加 -sample；真实不含；core/export.ts 一字不动 |
| F4 | ComparisonMatrix.tsx:137 alertdialog 零焦点管理 | 打开移焦取消、Escape 取消、关闭还原触发按钮（沿用 ProjectSwitcher 模式）；a11y 断言 |
| F5 | notice 打开+选择有效引导矛盾 | 按状态一致文案；states/a11y 断言矛盾句消失 |
| F8 | requestId 守卫无直接单测 | 过期 requestId compare 成功/失败不写缓存/状态；单测通过（base 守卫已在） |
| N3 | sample 列守卫无直接负控 | sample 下 column/draft/open + column/commit 原样返回 state；真实不变；单测通过 |
| R10-1 | library.mjs:649 旧「只打开第一个」场景 | 替换为切换器场景：(a)两课题可达 (b)非活跃课题字节不变 (c)活跃正常入库；不再断言旧警告 |
| M4 | follow-up.mjs 场景7 仅取消在途 | 扩展切回 p-slow 断言旧答案未渲染（无旧 fresh、followUp 空、localStorage 未被迟到写入）；其余场景一字不动 |
| N1 | matrix.mjs 无缓存命中负控 | 缓存命中+提示打开→确认发送零 compare 请求腿 |

## 步骤 6 — 评审包 + 独立评审 + 修复轮 + 快照

- 评审包：git diff --no-index task-10-fix-1-head/<f> vs live（控制器唯一 git 用法，非仓内操作）。
- 派全新 task reviewer（brief+report+package+global constraints）；spec 合规 + 质量双判。
- 有 finding → 修复轮（R≤3 续派实施代理；R≥4 全新更强代理）；scoped re-review。
- 全绿后快照 task-11-head + sha256 清单 + drift check + closure 台账条目。

## 步骤 7 — 清理 scratch

删除 e2e-task10-regression（台账承诺，过期场景已被替换）；e2e-task10fix1-regression 标 disposable；
**绝不递归删 C:/t7rev junction**。

## 步骤 8 — 派 Task 12

task-12-brief.md（已接口现读核实 dispatch-ready），BASE=task-11-head。
## 两个首绿失败场景的复核判据（15:59 现读场景体后写定）

**states 场景3「illegal model response」(states.mjs:451 invalidModelResponseScenario)**：
- 合法断言（不得削弱）：三种非法响应（{requestId,items} / mismatched requestId / non-JSON）各点确认发送→
  matrixFailure 出现「比较响应格式不正确」稳定告警；table count===0（不渲染矩阵）；alert 不回显 body（无 '{' / 'not json'）；
  compareCalls===3（无重试）；matrixCache 空（非法答案不缓存）。
- 代理 15:59 编辑了 states.mjs。复核须 git diff --no-index 看改了什么：若仅修时序 race（场景注释已说明 400ms delay 避免批渲染）且断言完整保留＝合法；若删/放宽上述任一断言＝违规，修复轮要求恢复。
- F7 生产侧核实：App.tsx compareItems 已删 payload.items 过度接受（单测 15/15 已绿佐证）；浏览器腿应自然绿，若仍红查时序而非改断言。

**followup 场景9 I1 (follow-up.mjs:675 degenerateFullFailureScenario)**：
- 合法断言（不得削弱）：search 返回 ok([],[crossref,openalex,arxiv])→followAlert count===1 且含「所有文献来源均未返回」；
  receipt 严格等于「本次检查未成功，已见集合与上次检查时间保持不变。」；不得出现「检查完成：没有新文献。」；
  stored.lastCheckedAt===seed stamp、seenKeys 逐字等于 seed、searchCalls===1；390px scrollWidth<=innerWidth。
- 这是 Task 10 I1 原子性回归（base 应已绿）。现红很可能因 item11 reducer 改动（followup/success 加 failedSources）或 item10 文案改动波及。
- 复核须确认：生产侧 followup/failure all_sources_failed 路径仍原子（App.tsx:748-769 effect 不变语义），item11 改动不破坏 lastCheckedAt/seenKeys 保持。
  若代理改 follow-up.mjs 断言来凑绿＝违规（M4 白名单只允许场景7扩展，场景9 一字不动）；若改生产代码修复＝合法但须重跑全 12 场景。
- 注意：follow-up.mjs 白名单仅 M4 场景7 扩展。若代理为修 I1 改了场景9 测试体，超白名单，须裁决。

## 两失败场景的精确根因（16:00 现读 attempt-1 日志）

**states 场景3**：失败断言 = `mismatched requestId: previous alert cleared by the submit: still present`（states.mjs:487 expectAbsent）。
根因 = 时序 race：第二次点击确认发送后，上一轮（items shape）的告警尚未被 submit 清除，expectAbsent 立刻检查仍看见旧告警。
合法修法 = 给「清除旧告警」一个可观察的等待（如 waitFor 旧告警消失再发下一轮，或调整 fixture delay/轮间 settle），**保留全部 F7 断言**。
违规修法 = 删除/放宽 expectAbsent 或「比较响应格式不正确」/table count===0/compareCalls===3/matrixCache 空 任一断言。

**followup I1 场景9**：失败 = `getByRole('status').getByText(/正在检查/) waitFor Timeout 6000ms`（follow-up.mjs:692）。
根因 = 瞬时 fixture：search ()=>ok([],allfailed) 无 delay，pending「正在检查」态在测试观察前已 resolve 成失败态。
合法修法 = 给该 search fixture 加 delayMs（如 states 的 400ms 模式）使 pending 态可观察，或改等待策略直接等失败告警；**保留全部 I1 原子性断言**（alert 文案/receipt 严格相等/lastCheckedAt/seenKeys/searchCalls===1）。
违规修法 = 删「正在检查」等待同时也删原子性断言，或改场景9 断言体（超 M4 白名单）。
注意：follow-up.mjs 白名单仅 M4 场景7。若修 I1 需改场景9 的 fixture/等待（非断言），属修测试时序——控制器裁决：允许最小时序修正（fixture delay/等待策略），但断言一字不动；若改了断言＝违规。此裁决待报告到达后据 diff 判定。
