# Task 11 报告：移动与异常状态（控制器接管实施）

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 11）
- 简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-11-brief.md`
- Base snapshot：`task-10-fix-1-head`
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库；审查用 `git diff --no-index`，无 commit）
- 实施者：**控制器接管**（原实施子代理 + 恢复子代理先后 infra 停摆，控制器 TaskStop 后单写者接管；见 progress.md 16:02:46 接管条目）
- 状态：**DONE**（全闸门绿；独立任务评审待控制器派发）

## 1. 执行经过

1. 原实施子代理交付 Task 11 主体（产品修复 + 两个新 e2e 套件 states/accessibility + 既有套件扩展 + reducer 单测），但留下 2 个失败场景：states 场景 3（F7 非法模型响应）与 follow-up 场景 9（I1 完全失败原子性）。
2. 恢复子代理尝试修复，15:59 编辑 states.mjs 后仍红，随后 infra 停摆（~3.7min 无写入、无浏览器进程、无 preview 端口）。
3. 控制器 16:02:46 TaskStop 恢复代理，建立单写者，按 systematic-debugging 亲自根因 + 修复 + 全量复验。

## 2. 两个阻塞的根因与修复（实测，非推断）

### 2.1 states 场景 3（F7）= 陈旧 dist 假红，**非测试缺陷**

- 产品流正确：`compare/submit`（src/App.tsx:484）同步清 `failure:null`；alert 仅在 `alertText!==null` 渲染（src/components/ComparisonMatrix.tsx:157）；`privacyAccepted` 仅在 success 翻转（App.tsx:501），故每轮 notice 重开符合循环预期。
- 子代理的 `delayMs:400` 夹具（e2e/states.mjs:462/470/472）本就正确。
- 真因：子代理改了 App.tsx + 夹具后，e2e 跑在**修复前的旧 dist** 上（memory feedback-browser-tests-serve-dist）。
- **修复 = 仅 `npm run build`，零源码改动。** 复跑 states → **10/10 PASS**（57.1s，RC=0）。
- 证据：`artifacts/2026-11-07-t11-controller-diag/`。

### 2.2 follow-up I1 = 瞬时夹具观察竞态（真测试时序问题）

- `search:()=>ok([],allfailed)` 瞬时返回，使「正在检查」pending 回执在 `waitFor` 观察前就结算（6000ms 超时）。
- 路由 honoring `descriptor.delayMs`（e2e/follow-up.mjs:129）；场景 7 M4 已用 `{...ok(...),delayMs}` 先例（:569）。
- **修复 = 仅时序编辑 e2e/follow-up.mjs:684** → `search: () => ({ ...ok([], ['crossref','openalex','arxiv']), delayMs: 400 })` + WHY 注释。
- **I1 全部原子性断言一字不动**：alert count===1 且含「所有文献来源均未返回」；回执 ===「本次检查未成功，已见集合与上次检查时间保持不变。」；无「检查完成：没有新文献。」；lastCheckedAt===seed stamp；seenKeys 字节等于 seed；searchCalls===1；390px scrollWidth<=innerWidth。
- 符合台账记录的 scene-9 仅时序修法定夺。复跑 → **12/12 PASS**（9.3s，RC=0）。
- 证据：`artifacts/2026-11-07-t11-controller-followup/`。

Ruling: states 无需改测试（rebuild 即可）——证明子代理夹具编辑合法；仅 follow-up 需时序夹具修复。未弱化任何断言、未越白名单。— 为何：fresh-build 复现区分了陈旧 dist 假红与真竞态 — 若判错代价：会不必要地改一个正确的测试。

## 3. 全量闸门（真实退出码，fresh dist）

| 闸门 | 命令 | RC | 结果 |
|---|---|---|---|
| build | `npm run build` | 0 | vite 8.0.16，31 modules |
| unit | `npm test` | 0 | **180/180**（13 文件） |
| typecheck | `npm run typecheck` | 0 | tsc --noEmit 无错 |
| e2e library | `LIBRARY_EVIDENCE=… node e2e/library.mjs` | 0 | **10/10**（13.4s） |
| e2e matrix | `MATRIX_EVIDENCE=… node e2e/matrix.mjs` | 0 | **12/12**（17.8s） |
| e2e a11y | `A11Y_EVIDENCE=… node e2e/accessibility.mjs` | 0 | **4/4**（7.0s） |
| e2e states | `STATES_EVIDENCE=… node e2e/states.mjs` | 0 | **10/10**（57.1s） |
| e2e follow-up | `TASK10_EVIDENCE=… node e2e/follow-up.mjs` | 0 | **12/12**（9.3s） |

e2e 合计 **48 场景全绿**。所有套件跑在同一份 fresh dist（build 16:07，套件 16:08–16:15）。

## 4. dist 指纹与预算（交付同源/包体新旧证据）

`artifacts/2026-11-07-t11-controller/dist-fingerprint.json`（node zlib gzipSync level 9 + SHA-256）：
- index.html sha256 b99933fc…，457 B / 330 gzip
- index-C19EqQyq.css sha256 67da144c…，12746 B / 2374 gzip
- index-DWw-MaJr.js sha256 53937eaa…，234743 B / 72681 gzip
- **JS 70.98 KiB gzip ≤ 200 ✓；总 73.62 KiB gzip ≤ 350 ✓**
- JS 哈希（index-DWw-MaJr.js）不同于 Task 10（index-GhMaMXeH.js）⇒ 确为含 Task 11 改动的新包，非旧包假绿。

## 5. 浏览器目视验收（控制器亲自 Read）

亲自逐张 Read 8 张覆盖 Task 11 全部新状态类别 + 两个修复关键态：
1. `…-diag/desktop-1440x1000-invalid-model-response.png` — F7 稳定红 alert「比较响应格式不正确。已保留你的选择与比较列，未自动重试。」，无矩阵表、矩阵 CSV 禁用、选择保留、无 body 回声。
2. `…-followup/desktop-1440x1000-all-sources-failed.png` — I1 原子回执 + 「所有文献来源均未返回…」，lastChecked 保持 seed 2026-11-01，缓存论文保留。
3. `…-followup/mobile-390x844-all-sources-failed.png` — I1 移动单列无溢出、alert 换行、全宽高按钮。
4. `…-a11y/desktop-1440x1000-roles-alert.png` — 检索失败 role=alert「已保留上次成功的 1 篇结果，未覆盖你的论文库」。
5. `…-diag/mobile-390x844-matrix-touch.png` — 移动矩阵「填入 3/10 格，未知 7 格」、未知格「摘要中未找到可核验依据」、自定义列移除、≥44px 控件、无溢出。
6. `…-diag/desktop-1440x1000-export-naming.png` — F9 live 导出态（真实检索 badge；-sample 命名由测试断言）。
7. `…-diag/desktop-1440x1000-offline-sample.png` — 冻结示例 badge、3 篇真实论文全文摘要、冻结矩阵「填入 8/12 格，未知 4 格」、零 API 说明、示例/真实标识分离。

其余 43 张为断言验证 + 回归子集（library/matrix/follow-up 非 I1 态在 Task 8/9/10 关闭时已亲自目视验收；本轮为同状态回归复跑，全 PASS）。浅色面统一干净、无横向溢出、中文无方框、示例/真实标识清晰。

## 6. 文件清单（vs task-10-fix-1-head，见 task-11-review-package.diff）

- 改：src/App.tsx（+41）、src/components/ComparisonMatrix.tsx（+46）、src/components/ExportMenu.tsx（+3）、src/globals.css（+10）
- 新：e2e/states.mjs（907）、e2e/accessibility.mjs（523）
- 改：e2e/follow-up.mjs（+25，含控制器 :684 时序修复）、e2e/library.mjs（+71）、e2e/matrix.mjs（+90）
- 改：tests/app-reducer.test.ts（+146）
- 均在简报白名单内；无产品代码越界、无装依赖、无云操作、无 git commit。

## 7. 卫生事件（如实披露）

控制器首个 follow-up 诊断误用 env 名 FOLLOWUP_EVIDENCE（正确为 TASK10_EVIDENCE），回落默认目录 artifacts/2026-11-07-task-10/ 并重写其 browser-evidence.json（11/12）。该默认目录此前已被恢复代理跑成混合态（12:50 原始日志 + 16:08 代理 PNG），无快照清单背书。**权威 Task 10 关闭证据 artifacts/2026-11-07-task-10-fix-1/ 完好**（12 PASS/0 FAIL，13:53 时间戳未触）。补救：此后所有运行用显式 override 入 fresh t11-controller-* 目录。教训：运行前先 grep 套件 exact env 名，不假设。

## 8. 已知限制

- 本机无 Deno：functions/index.ts 云端兼容性未本地验证（属 Task 16 授权后）。
- 云资源/Secret/数据库/发布均未操作（Task 16/17 单独授权）。
- 真实模型/真实文献源未被测试调用（全部路由夹具拦截，trace.blocked===0 由各套件 finish 断言）。
- 独立任务评审尚未派发（控制器下一步）；评审通过后才打快照 task-11-head 并派发 Task 12。

## 9. 证据目录

- artifacts/2026-11-07-t11-controller-diag/（states 10/10）
- artifacts/2026-11-07-t11-controller-followup/（follow-up 12/12）
- artifacts/2026-11-07-t11-controller-library/（10/10）
- artifacts/2026-11-07-t11-controller-matrix/（12/12）
- artifacts/2026-11-07-t11-controller-a11y/（4/4）
- artifacts/2026-11-07-t11-controller/dist-fingerprint.json
- 审查包：task-11-review-package.diff（2314 行）