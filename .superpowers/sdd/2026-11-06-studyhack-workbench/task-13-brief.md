# Task 13 简报：一键验证、资源预算与负控

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 13，行 1022–1052）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
- Base snapshot：`task-12-head`（Task 12 关闭时创建；**派发前确认其清单 `task-12-head.sha256` 存在**，从项目根 `sha256sum -c` 全 OK 才许编辑）。本 brief 为预起草，BASE 名以 Task 12 实际快照为准。
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`；**非 Git 仓库**：禁止任何 git 命令；检查点用快照目录 + SHA-256 清单 + 证据目录。
- 你是实施子代理：**禁止派生任何子代理（含评审）**；评审由控制器另行派发。

## Global Constraints（计划原文，逐条绑定）

- 项目根目录是 `D:/AIC智能体互联/code/yanban-studyhack/`，所有相对路径均从该目录解析。
- 旧仓 `D:/AIC智能体互联/code/yanban/` 只读；不得复制数据库、日志、内部笔记或凭据。
- 无证据、证据非连续原文、伪造数字/专名的矩阵格必须为 `未知`。
- 示例和真实结果必须有明确标识；测试不得调用真实模型。
- 论文状态与完整课题仅保存浏览器；数据库只保存每日配额槽。
- Function 不安装 npm 依赖，不接受任意上游 URL，不向浏览器返回 Secret 或原始上游错误。
- 真实比较最多 4 篇、64 KiB 请求体、每篇 6000 摘要字符、temperature 0、1800 output tokens、45 秒超时。
- 公开真实比较默认每日 60 次，数据库占用失败必须 fail closed。
- 首屏初始 JS 不超过 200 KiB gzip，首屏总传输不超过 350 KiB gzip。
- UI 完成必须包含真实构建产物的浏览器验收和代理目视截图。
- 不自动 `git commit`、`git push`、论坛发帖或公网发布；检查点只保存证据。
- 创建 Sites/Functions/数据库、设置 Secret、改变公开访问、云端发布均须逐步取得用户授权。
- 不开启 QCA/QODER_PAT，不安装 Deno；没有 Deno 时如实保留云端兼容性验证。

## 计划 Task 13 原文

### Task 13: 一键验证、资源预算与负控

**Files:**
- Create: `scripts/verify-dist.mjs`, `scripts/verify.mjs`, `scripts/public-smoke.mjs`
- Create: `e2e/run-all.mjs`
- Modify: `package.json`，加入 `"verify":"node scripts/verify.mjs"` 和 `"test:e2e":"node e2e/run-all.mjs"`
- Test: `tests/verify-dist.test.ts`

**Interfaces:**
- Produces: `npm run verify`、`checkDist()`、按实际 UTC 时间命名的 `artifacts/YYYYMMDDTHHMMSSZ-verify/manifest.json`。

- [ ] **Step 1: 写会开火的资源门负控**
在临时目录构造超过预算的 entry JS、含 `mermaid` 的 chunk、含 `GLM_API_KEY` 的 asset，分别断言 `checkDist` 返回失败及具体原因。正常小产物返回通过。不能只测正常路径。

- [ ] **Step 2: 实现构建产物检查**
从 `dist/index.html` 收集同源 script/modulepreload/stylesheet/icon 引用，统一计算 gzip 字节；初始 JS 与总传输分别执行 200/350 KiB 上限。扫描产物中的 `mermaid/elk/katex`、Secret 名称和 `.db/.sqlite` 文件，输出每个文件 SHA-256。任何检查失败退出码必须为 1。

- [ ] **Step 3: 实现编排、公网 smoke 与浏览器入口**
`verify.mjs` 顺序执行 test、typecheck、build、dist 检查、`node e2e/run-all.mjs`，保存真实退出码；任一步失败立即停止，不把末端管道 rc 当整体结果。
`run-all.mjs` 在本任务创建，通过 `withHarness` 复用同一个服务与浏览器；总入口依次导入并调用 Task 8–11 的 `run(browser)`，第三方请求全部由各场景的路由夹具拦截。
`public-smoke.mjs` 只接收用户确认的公网 URL，使用无凭据 fetch 检查 HTML、入口资产、`/functions/v1/app/health` 和未知路径 404；它不替代浏览器验收。

- [ ] **Step 4: 验证**
Run: `npm test -- tests/verify-dist.test.ts && npm run verify`
Expected: 负控先红，真实产物全绿；证据目录记录每步命令、退出码和 manifest。

## 控制器裁决（派发前已定，逐条绑定）

**R13-1（保留已交付 harness，拒绝计划配方）**：计划 Step 3 原文写 `spawn(... '--port','4173')` + `chromium.launch({ channel:'msedge' })`。**拒绝照搬**：
- 已交付 `e2e/harness.mjs` 的 `withHarness(run,{outputDir})` 已用 OS 预留端口 + `--strictPort`（并行会话安全）+ Edge `executablePath` 探测（`EDGE_CANDIDATES`），`finally` 释放 preview PID 与浏览器。run-all.mjs **必须复用它**，不得另起 spawn/launch。
- `channel:'msedge'` 会让 playwright-core 尝试下载浏览器（禁用网络依赖、本机无下载）；shipped harness 用 `executablePath` 指向本机 Edge，正确。
- 硬编 4173 会与并行会话撞端口；shipped harness 的 OS 预留端口正确。
- 为何：计划配方是早期草案，shipped harness 是 Task 8 已验收的更优实现。若判错代价：run-all 端口冲突或触发浏览器下载——可当场发现。

**R13-2（每套件独立证据子目录）**：五个套件（library/matrix/follow-up/states/accessibility）的 `run(browser, harness)` 都往 `harness.evidenceDir` 写**同名文件**（`browser-evidence.json`、`desktop-*.png` 等），直接共用一个目录会互相覆盖。run-all.mjs 必须：
- 调一次 `withHarness(async (browser, harness) => {...}, { outputDir: artifacts/<UTC>-e2e })` 复用单服务+浏览器；
- 回调内对每个套件 `const sub = join(harness.evidenceDir, <suiteName>); await mkdir(sub,{recursive:true}); await mod.run(browser, { ...harness, evidenceDir: sub })`。
- 套件文件本身**零改动**（只消费其 `run` 导出）；若某套件硬编了证据路径而不读 harness.evidenceDir，派发时现读确认后最小修正（预计不会——五套件均已确认写 harness.evidenceDir）。
- 套件清单与签名（2026-11-07 16:30 控制器派发前再 grep 现读核实，Task 11 关闭后行号）：`e2e/library.mjs:727`、`e2e/matrix.mjs:1360`、`e2e/follow-up.mjs:890`、`e2e/states.mjs:878`、`e2e/accessibility.mjs:494`，均 `export async function run(browser, harness)`，均经 `isDirectRun(import.meta.url)` 包装直跑。五套件均经 `writeEvidence('browser-evidence.json', evidence, harness.evidenceDir)` 写证据（library:741 用 `harness?.evidenceDir`，matrix:1374 / follow-up:904 / states:892 / accessibility:508 用 `harness.evidenceDir`），截图亦写 `harness.evidenceDir` ⇒ R13-2 每套件子目录方案可行且无同名覆盖。派发前若再位移，签名不变、以现读 grep 为准。

**R13-3（checkDist 契约与负控会开火）**：`scripts/verify-dist.mjs` 导出 `checkDist(distDir)` → `{ ok:boolean, failures:string[], initialJsGzipBytes, totalGzipBytes, files:[{path,sha256,bytes,gzipBytes}] }`。
- 从 `dist/index.html` 解析同源 `<script src>`、`<link rel=modulepreload>`、`<link rel=stylesheet>`、icon 引用；初始 JS = entry script + 其 modulepreload 的 gzip 总和 ≤200 KiB；总传输 = 全部同源引用 gzip 总和 ≤350 KiB（KiB=1024）。gzip 用 `zlib.gzipSync(buf,{level:9})`。
- 扫描全部产物文件内容含 `mermaid`/`elk`/`katex`（不区分大小写）、Secret 名称（至少 `GLM_API_KEY`，派生自 functions/config.ts 与 providers/glm.ts 现读，不硬编遗漏）、文件名 `.db`/`.sqlite` → 各自 failure。
- 每文件输出 SHA-256。任何 failure → `ok:false`；CLI 包装（`node scripts/verify-dist.mjs [distDir]`）失败退出码 **1**，成功 0。
- 负控（tests/verify-dist.test.ts，RED 先行）：临时目录构造 (a) 超 200 KiB gzip 的 entry JS、(b) 含 `mermaid` 的 chunk、(c) 含 `GLM_API_KEY` 的 asset，分别断言 `ok:false` 且 failures 含对应原因；正常小产物 `ok:true`。**负控必须真的开火**（植入被测 checkDist 真读的那份临时 dist，不是树外摆设）；只测正常路径不合格。

**R13-4（verify.mjs 真实退出码）**：顺序 `test → typecheck → build → checkDist → run-all`，每步用 `spawnSync(process.execPath,[...])` 或等价方式取**该步真实退出码**（不得用末端管道 rc、不得 `cmd | tail` 后取 `$?`）。任一步 rc≠0 立即停止，manifest 记录每步 `{command, rc, durationMs}` 与整体 rc。manifest 落 `artifacts/YYYYMMDDTHHMMSSZ-verify/manifest.json`（UTC 现取，形如 `20261107T074500Z-verify`）。整体 rc = 首个失败步的 rc（或全绿 0），进程以该 rc 退出。

**R13-5（public-smoke 仅接收用户确认 URL）**：`scripts/public-smoke.mjs <url>`：无 URL 参数 → 打印用法并退出码 2（**不编造 URL、不默认猜测**）。有 URL → 无凭据 fetch（不带 cookie/token/authorization）检查：HTML 200 且含入口资产引用、入口资产 200、`/functions/v1/app/health` 200、未知路径 404。输出每项读数；任一不符退出码 1。它**不替代浏览器验收**，且本任务**不运行它 against 任何公网**（公网属 Task 16/17 授权后）——只实现 + 用本地 preview URL 或 mock 自测形状，真实公网 smoke 留到授权后。

## 文件白名单（超出即违规）

- 新建：`scripts/verify-dist.mjs`、`scripts/verify.mjs`、`scripts/public-smoke.mjs`、`e2e/run-all.mjs`、`tests/verify-dist.test.ts`
- 修改：`package.json`（**仅**加 `"verify":"node scripts/verify.mjs"` 与 `"test:e2e":"node e2e/run-all.mjs"` 两条 script；其余字段一字不动）
- 只读：`e2e/harness.mjs`、五个 e2e 套件（消费 run 导出）、`scripts/build.mjs`、`functions/**`、`src/**`、`dist/**`（checkDist 读取）、其余 tests/docs/.qoder
- 禁止：改 harness/套件逻辑（R13-2 例外须现读证明）、装依赖、云操作、git、起公网 smoke。

## 证据目录 hygiene

- RED 轮（verify-dist 负控先红）：vitest 输出落 `artifacts/2026-11-07-task-13-red/`（或运行日 UTC 日期）；GREEN 轮 `npm run verify` 自产 `artifacts/<UTC>-verify/manifest.json` + run-all 的 `artifacts/<UTC>-e2e/<suite>/`。两轮绝不共目录。
- 历史证据目录（task-8/9/10/11/12-*）一字节不许覆盖。
- 重定向落日志前先 `mkdir -p`。
- run-all 浏览器截图由套件自身写；本任务无需新增目视（Task 15 做冻结截图集），但 run-all 跑通的退出码与每套件 PASS 计数须落 manifest。

## 验证与报告契约

1. TDD：先写 tests/verify-dist.test.ts 全部负控 + 正常路径，对当前 checkDist（未实现）跑 RED 落盘；再实现 checkDist/verify/run-all/public-smoke；GREEN。
2. 终检：`npm test -- tests/verify-dist.test.ts`（负控全绿）、`npm run verify`（test/typecheck/build/checkDist/run-all 全绿，manifest 落盘，整体 rc=0）、`npm run typecheck`。记录每条命令与真实退出码。
3. 负控自证：报告须证明三个资源门负控真的开火（植入 → checkDist ok:false → 还原 → ok:true），不是只测正常路径。
4. 完整报告写入 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-13-report.md`：执行经过、RED/GREEN 命令与退出码、checkDist 契约、负控开火证据、manifest 路径与内容摘要、run-all 每套件 PASS 计数、public-smoke 形状自测（未跑公网）、已知限制、文件清单。
5. 回给控制器仅：状态（DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED）、一行测试摘要、concerns 列表。不要贴整份报告。