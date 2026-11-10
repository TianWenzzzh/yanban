# Task 13 报告：一键验证、资源预算与负控

- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库，全程未运行任何 git 命令）
- Base snapshot：`task-12-head`（清单 `task-12-head.sha256`，67 文件）
- 实施子代理：未派生任何子代理（含评审）
- 执行时间：2026-11-07（UTC 09:37 一轮完整 verify）

## 1. 执行经过

1. 现读 brief、`e2e/harness.mjs`、`package.json`、`functions/config.ts`、`functions/providers/glm.ts`、`scripts/build.mjs`、`vite.config.ts`、`tsconfig.json`，并 grep 现读核实五套件 `run(browser, harness)` 签名与 `harness.evidenceDir` 写证据（零位移）。
2. 从项目根 `sha256sum -c task-12-head.sha256` → 67/67 OK，0 FAILED，RC=0，确认树未漂移后才编辑。
3. TDD RED：先写 `tests/verify-dist.test.ts`（正常路径 + 三个会开火的负控，每个负控含 植入→开火→还原 三段断言），对未实现的 `checkDist` 跑 vitest → 模块缺失 RED，落盘 `artifacts/2026-11-07-task-13-red/`。
4. 实现 `scripts/verify-dist.mjs`（checkDist + CLI）、`e2e/run-all.mjs`、`scripts/verify.mjs`、`scripts/public-smoke.mjs`；`package.json` 仅加两条 script。
5. GREEN：verify-dist 测试 4/4、typecheck RC=0、checkDist CLI 真实 dist RC=0。
6. public-smoke 形状自测（本地 mock，未跑公网）：发现并修复一个真实根因 bug（见 §8）。
7. `npm run verify` 全链全绿，整体 RC=0，manifest 落盘，run-all 48/48。
8. 负控 CLI 级自证：三个植入各 rc=1 + 具体原因，还原各 rc=0。
9. 白名单自检：重跑 base 清单仅 `package.json` FAILED（授权修改），其余 66 OK；diff 证明 package.json 仅加两条 script。

## 2. BASE 校验（编辑前）

命令（项目根）：`sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-12-head.sha256`
结果：67 个 `: OK`，0 个 `FAILED`，RC=0。树未漂移，准予编辑。

## 3. RED / GREEN 命令与真实退出码

每条命令均自接退出码（`ec=$?; ...; exit $ec`），不取末端管道 rc。日志均 UTF-8 落盘前先 `mkdir -p`。

### RED（checkDist 未实现）
- 命令：`node node_modules/vitest/vitest.mjs run tests/verify-dist.test.ts`（即 `npm test -- tests/verify-dist.test.ts` 的直接展开；test script = `vitest run`）
- RC=**1**
- 失败性质：`Error: Cannot find module '../scripts/verify-dist.mjs'`（功能缺失，非语法错误）
- 证据：`artifacts/2026-11-07-task-13-red/vitest-red.log`

### GREEN
| 命令 | RC | 读数 | 证据 |
|---|---|---|---|
| `npm test -- tests/verify-dist.test.ts` | 0 | 4/4 tests passed | `artifacts/2026-11-07-task-13-green/npm-test-verify-dist.log` |
| `npm run typecheck` | 0 | tsc --noEmit 无错误 | `artifacts/2026-11-07-task-13-green/npm-typecheck.log` |
| `node scripts/verify-dist.mjs`（真实 dist） | 0 | initial JS 72681 B gzip，total 75055 B gzip，3 files | `artifacts/2026-11-07-task-13-green/checkdist-real.log` |
| public-smoke 形状自测（mock） | 0 | no-arg rc=2 / good rc=0 / bad rc=1 | `artifacts/2026-11-07-task-13-green/public-smoke-selftest.log` |
| 负控 CLI 自证 | 0 | 三植入各 rc=1→还原 rc=0 | `artifacts/2026-11-07-task-13-green/negative-control-cli-proof.log` |
| `npm run verify`（全链） | **0** | 见 §6 manifest | `artifacts/2026-11-07-task-13-green/verify-full.log` |

RED 与 GREEN 证据目录互不共用；历史 task-8/9/10/11/12-* 目录未触碰。

## 4. checkDist 契约（R13-3）

`scripts/verify-dist.mjs` 导出 `checkDist(distDir)` → `{ ok, failures[], initialJsGzipBytes, totalGzipBytes, files:[{path,sha256,bytes,gzipBytes}] }`。

- 引用收集：从 `dist/index.html` 解析同源 `<script src>`、`<link rel=modulepreload>`、`<link rel=stylesheet>`、icon 引用；`data:`/外部 scheme/`//` 协议相对 URL 一律跳过（真实 dist 的 `<link rel="icon" href="data:,">` 被正确忽略）。
- 预算：初始 JS = entry script + 其 modulepreload 的 gzip 总和 ≤ 200 KiB；总传输 = 全部同源引用 gzip 总和 ≤ 350 KiB（KiB=1024，`zlib.gzipSync(buf,{level:9})`，按解析路径去重避免重复计数）。
- 扫描：遍历 dist 全部产物文件，内容含 `mermaid`/`elk`/`katex`（不区分大小写）、Secret 名称、文件名 `.db`/`.sqlite` → 各自 failure；引用资产缺失亦记 failure。
- Secret 名称派生（现读，非猜测）：`functions/providers/glm.ts:49` `serverApiKey()` 唯一读取 `GLM_API_KEY`（Deno env）；`functions/config.ts` 仅声明 `APP_VERSION`/`DAILY_COMPARE_LIMIT`/`GLM_MODEL`，无其它 Secret 名。故扫描名单 = `['GLM_API_KEY']`，含真实标识符，无遗漏。
- 每文件输出 SHA-256（`crypto.createHash('sha256')`）、原始 bytes、gzip bytes。
- 任何 failure → `ok:false`；CLI 包装 `node scripts/verify-dist.mjs [distDir]`（默认 `<root>/dist`）失败退出码 **1**、成功 **0**（实测见 §5）。

真实产物读数：entry JS gzip 72681 B（≈71 KiB ≤200 KiB），CSS gzip 2374 B，总传输 75055 B（≈73 KiB ≤350 KiB），3 文件，无禁词/Secret/db → ok:true。

## 5. 负控开火证据（植入 → ok:false → 还原 → ok:true）

### 5a. 单元测试（tests/verify-dist.test.ts，4/4 GREEN）
每个负控在 `makeDist()` 造的临时 dist（checkDist 真读的那份，非树外摆设）上：先断言基线 ok:true，植入后断言 ok:false + failures 含对应原因，还原后再断言 ok:true。
- 预算负控：`randomBytes(220*1024)` 覆盖 entry.js（不可压缩，gzip≈自身大小）→ `initialJsGzipBytes > 200*1024` 且 failure 匹配 `/initial JS/i && /200/`。
- mermaid 负控：加 `assets/chunk.js` 含 `mermaid` + modulepreload 引用 → failure 匹配 `/mermaid/i`。
- Secret 负控：加 `assets/config.js` 含 `GLM_API_KEY` → failure 匹配 `/GLM_API_KEY/`。
- 正常路径：小产物 ok:true、failures=[]、files 长度 3、每文件 sha256/bytes/gzipBytes 与独立重算逐一对账。

### 5b. CLI 级自证（negative-control-cli-proof.log，RC=0）
对每个植入跑真实 CLI `node scripts/verify-dist.mjs <tempdir>`，证明退出码路径：
```
[budget>200KiB]   baseline rc=0 -> implant rc=1 -> restore rc=0
  failures: "initial JS gzip 225368 bytes exceeds 200 KiB (204800 bytes)"
[mermaid chunk]   baseline rc=0 -> implant rc=1 -> restore rc=0
  failures: "forbidden token \"mermaid\" found in assets/chunk.js"
[GLM_API_KEY asset] baseline rc=0 -> implant rc=1 -> restore rc=0
  failures: "secret name \"GLM_API_KEY\" found in assets/leak.js"
ALL_NEGATIVE_CONTROLS_FIRE=true
```
三个资源门负控均真的开火（rc=1 + 具体原因），还原后均 rc=0。非仅测正常路径。

## 6. verify 编排与 manifest（R13-4）

`scripts/verify.mjs` 顺序 `test → typecheck → build → checkDist → run-all`，每步 `spawnSync(process.execPath,[...])` 取该步真实退出码（`result.status`，非末端管道 rc），任一步 rc≠0 立即停止；整体 rc = 首个失败步 rc（或全绿 0），进程以该 rc 退出。每步 stdout/stderr 落 `<verifyDir>/<step>.log`。

manifest 路径：`artifacts/20261107T093719Z-verify/manifest.json`（UTC 现取，形如 `YYYYMMDDTHHMMSSZ-verify`）。

内容摘要（实测）：
- `overallRc: 0`，startedAt 09:37:19.643Z，finishedAt 09:39:15.964Z
- steps（每步 `{name, command, rc, durationMs}`）：
  - test：`node node_modules\vitest\vitest.mjs run`，rc=0，1480 ms（16 test files / 205 tests passed）
  - typecheck：`node node_modules\typescript\bin\tsc --noEmit`，rc=0，1678 ms
  - build：`node scripts\build.mjs`，rc=0，530 ms
  - checkDist：`node scripts\verify-dist.mjs`，rc=0，140 ms
  - run-all：`node e2e\run-all.mjs <…-e2e>`，rc=0，112459 ms
- `e2e`：outputDir `artifacts/20261107T093719Z-e2e`，overallRc=0，totalPassed=48，totalScenarios=48，逐套件计数（见 §7）。

## 7. run-all 单服务/单浏览器与每套件 PASS 计数（R13-1 / R13-2）

`e2e/run-all.mjs` 调一次 `withHarness(async (browser,harness)=>{…}, {outputDir})` 复用 shipped harness 的同一 OS 预留端口 preview + 同一本机 Edge（`executablePath` 探测，非 `channel:'msedge'`，不下载浏览器，不硬编 4173，不另起 spawn/launch）。回调内对每套件 `const sub = join(harness.evidenceDir, name); await mkdir(sub,{recursive:true}); await mod.run(browser, {...harness, evidenceDir: sub})`，同名 `browser-evidence.json`/截图各落子目录，互不覆盖。五套件文件零改动（仅消费 `run` 导出；base 清单复核 harness+五套件均 OK）。第三方请求仍由各场景路由夹具拦截，未绕过。

每套件 PASS 计数（来自各子目录 browser-evidence.json，汇总于 run-all-summary.json 与 manifest.e2e）：
| 套件 | 状态 | PASS/总 | 时长 |
|---|---|---|---|
| library | PASS | 10/10 | 10.0 s |
| matrix | PASS | 12/12 | 16.4 s |
| follow-up | PASS | 12/12 | 10.6 s |
| states | PASS | 10/10 | 64.1 s |
| accessibility | PASS | 4/4 | 4.2 s |
| 合计 | — | **48/48** | 112.5 s |

证据子目录：`artifacts/20261107T093719Z-e2e/{library,matrix,follow-up,states,accessibility}/`（各含 browser-evidence.json + 套件自写截图）+ `run-all-summary.json`。run-all 整体 rc=0；任一 suites FAIL 时 run-all 退出码 1（逻辑已实现，本轮全绿）。

## 8. public-smoke 形状自测（R13-5，未跑公网）

`scripts/public-smoke.mjs <url>`：无 URL → 打印用法并退出码 **2**（不编造/不默认猜测 URL）；非法/非 http(s) URL 亦退出 2。有 URL → 无凭据 fetch（headers 仅 `connection: close`，不带 cookie/token/authorization）检查 HTML 200 + 入口资产引用、入口资产 200、`/functions/v1/app/health` 200、未知路径 404；逐项输出读数，任一不符退出码 **1**，全符退出 **0**。不替代浏览器验收。

自测仅 against 进程内本地 mock（OS 预留端口），**未 against 任何公网 URL**（公网属 Task 16/17 授权后）：
- no-arg → rc=2（打印用法）
- good mock（health 200）→ 5/5 checks PASS，rc=0
- bad mock（health 500）→ health-200 FAIL，4/5，rc=1
- `SELFTEST_SHAPE_OK=true`，自测脚本 RC=0

### 修复的真实根因 bug（systematic-debugging）
首版自测中 good/bad mock 的子进程虽打印正确判定行（OK / FAILED），却在退出时崩溃：`Assertion failed: !(handle->flags & UV_HANDLE_CLOSING), src/win/async.c:76`，rc=3221226505（0xC0000409 fastfail），覆盖了预期退出码。
- 根因：Node 24 + undici 在 Windows 上，fetch 后立即 `process.exit()` 强制关闭仍含 pending async handle 的 event loop 触发 libuv 断言。
- 修复（非弱化断言/非吞错）：fetch 后的收尾改为 `process.exitCode = 0/1` 让进程自然 drain；并给 smokeFetch 加 `connection: close` 避免 undici keep-alive socket  lingering。fetch 前的 no-arg/非法 URL 守卫仍用 `process.exit(2)`（彼时无 undici handle，安全，实测 rc=2 无崩溃）。
- 复测：good rc=0、bad rc=1、no-arg rc=2，无断言崩溃。
- 另：自测脚手架本身一度用 `spawnSync` 跑 public-smoke 而 mock server 在父进程 → 父 event loop 被 spawnSync 阻塞无法应答子进程 fetch 造成死锁；改为异步 `spawn` + 父进程保持事件循环后解决（此为自测脚手架问题，非交付脚本问题）。

## 9. 已知限制 / 未执行检查

- public-smoke 仅自测形状（本地 mock），**未对真实公网运行**；真实公网 smoke 留待 Task 16/17 授权后。其健康/404 判据针对真实公网路由的实际行为尚未实测。
- 本任务未新增目视截图集（Task 15 做冻结截图集）；run-all 截图由各套件自写，本轮未逐张人工目视（属 Task 15 范围）。
- 云端兼容性（Deno）未验证：无 Deno、未装、未启 QCA/PAT，按约束如实保留。
- checkDist 的 `elk` 禁词为子串匹配（不区分大小写），理论上可能误报含该子串的无关文本；真实 dist 实测零命中，正常路径通过。若未来产物出现合法 `elk` 子串需复核（当前无此情况）。
- verify 的 build 步会重新生成 dist（dist 不在 base 清单内，重生成为预期流程，非手改）；本轮 build 产物指纹与 checkDist 读数一致。
- 测试与 e2e 全程未调用真实模型/真实文献源（复用套件路由夹具；vitest 用既有 fixtures）。

## 10. 文件清单与白名单自检（vs base）

新建（5，白名单内）：
- `scripts/verify-dist.mjs`
- `scripts/verify.mjs`
- `scripts/public-smoke.mjs`
- `e2e/run-all.mjs`
- `tests/verify-dist.test.ts`

修改（1，白名单内）：
- `package.json`：仅加 `"verify":"node scripts/verify.mjs"` 与 `"test:e2e":"node e2e/run-all.mjs"`。
  diff vs `task-12-head/package.json` 实证：仅第 14 行 `"typecheck": "tsc --noEmit"` 末尾加逗号 + 新增两行 script；其余字段一字不动。

白名单自检：编辑后重跑 `sha256sum -c task-12-head.sha256` → 66 OK，唯一 FAILED = `package.json`（授权修改）。harness、五套件、build.mjs、functions/**、src/**、其余 tests 均 OK（零改动）。dist 不在清单（0 条目）。5 个新建文件不在 base 清单（预期新增）。无白名单外文件改动；未装依赖、未云操作、未 git、未起公网 smoke、未装 Deno、未启 QCA/PAT。

证据目录（本轮新增，未覆盖历史）：
- `artifacts/2026-11-07-task-13-red/`（RED）
- `artifacts/2026-11-07-task-13-green/`（GREEN 各命令日志 + 负控/公开形状自证）
- `artifacts/20261107T093719Z-verify/`（manifest + 每步日志，verify 自产）
- `artifacts/20261107T093719Z-e2e/`（run-all 五套件子目录 + summary，run-all 自产）