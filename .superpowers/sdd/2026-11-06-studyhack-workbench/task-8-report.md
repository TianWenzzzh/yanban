# Task 8 实施报告 — 文献库与真实检索界面

日期：2026-11-06
项目根目录：`D:/AIC智能体互联/code/yanban-studyhack`
基线快照：`task-7-fix-1-head`（只读，未修改）
任务简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-brief.md`
执行范围：仅 Task 8。未初始化 Git、未 commit/push、未创建云资源/Secret/数据库、未安装依赖或 Deno、未调用真实模型/文献源/外网、未派子代理、未加比较矩阵/多课题切换/配额 UI。

## 1. 交付结论

状态：**DONE_WITH_CONCERNS**（浏览器验收与四道终检全部实测通过；保留缺口是简报本身划走的 Deno/云端兼容性，以及若干无法在本机浏览器里注入的故障面，见第 11 节）。

| 判据 | 实测 |
|---|---|
| `npm run build && node e2e/library.mjs` | RED 退出码 1（5/5 场景红），GREEN 退出码 0（5/5 场景绿，6.6s） |
| `npm test` | 退出码 0，12 个文件 **165/165** 通过（与基线计数一致，未增删单元测试） |
| `npm run typecheck` | 退出码 0，无输出错误 |
| `npm run build` | 退出码 0，`✓ built in 112ms` |
| 植入负控 | 8 项植入，**8/8 被杀**；三份源文件逐字节还原（SHA-256 前后相同） |
| 首屏预算 | 入口 JS gzip 65 703 B（200 KiB 的 32.1%）；首屏总 gzip 67 482 B（350 KiB 的 18.8%） |
| 真实构建产物截图 | 桌面 1440×1000 ×2、移动 390×844 ×2，代理已逐张用 Read 看图（第 5 节） |
| 移动横向溢出 | `document.documentElement.scrollWidth = 390`、`window.innerWidth = 390` → 无溢出 |
| 外网拦截 | 每个场景的 `page.on('request')` 全量记录，任何非 127.0.0.1 preview 源的请求即判红；实测 blocked 列表恒为空 |
| 变更范围 | 相对基线快照：新增 5 个、修改 2 个、删除 0 个，与简报 Files 列表逐一对齐（第 2 节） |

## 2. 文件变更

新增（简报指定）：

- `src/lib/api.ts` — 同源相对路径 `/functions/v1/app/search?q=…` 的唯一 fetch 封装：`redirect:'manual'`、401/403 与稳定业务码映射、2xx + JSON content-type 双门、`AbortSignal.timeout(12_000)` 与调用方 signal 用 `AbortSignal.any` 合并、调用方中止返回 `{kind:'stale'}` 哨兵、payload 结构校验后交给 `mergePapers` 赋稳定 key、`SEARCH_ERROR_TEXT` 稳定中文文案。
- `src/components/TopicSearch.tsx` — 唯一检索表单：`<label for>` + `role="status"` 回执 + 原生 `<button type="submit">`；空/纯空格输入不提交；加载时按钮 `disabled`；Enter 走显式 handler，使"改词后主动重检"能取代在途请求。
- `src/components/PaperLibrary.tsx` — `<article>` 逐篇列表、原生筛选 `<select>`、原生状态 `<select>`（label 内含论文标题，可访问名称带题）、排除理由 `<label>+<input>`、原生"保存排除理由/取消/恢复"按钮、恢复按钮 `aria-label` 带题名。
- `e2e/harness.mjs` — `withHarness(run)`：OS 分配空闲端口 + `vite preview --strictPort` 服务真实 `dist`、记录并只按该 PID 清理（先 `child.kill()`，超时才 `taskkill /PID <pid> /T /F`）、本机 Edge（`playwright-core` + `executablePath`，不下载浏览器）、finally 关浏览器再杀自己那一个进程；另有 `isDirectRun`、`assert`、`writeEvidence`。
- `e2e/library.mjs` — 5 个场景（黄金路径、加载守卫 + stale 取代、空结果、失败保缓存、错误码映射 8 例），只拦截 search 路由，其余同源请求放行、任何外部主机请求 abort 并判红。

修改（简报指定）：

- `src/App.tsx` — 单个 `useReducer` 管当前 Project；`createProjectStore(window.localStorage)` 只建一次实例（`useRef` 惰性）；只在产生新 Project 的状态变化后落盘；成功/空成功才替换论文与最近成功查询，失败/超时不动论文；缓存标记、`role="status"` 回执与 `role="alert"` 失败区；存储不可用/损坏时非阻断警告 + Markdown 导出（与界面共用同一 `visiblePapers` 数组）。
- `src/globals.css` — 工作台布局、表单/卡片/排除行、`visually-hidden`、alert/notice 配色（文字始终携带状态语义，颜色不是唯一信号）、≤640px 竖排且消除横向溢出。

未改动：`functions/**`（含 Task 1–7 全部核心算法与 handler）、`dev/server.mjs`、`scripts/**`、`tests/**`、`src/main.tsx`、`src/config.ts`、`src/lib/store.ts`、`src/demo/**`、`index.html`、`package.json`、`tsconfig.json`、`vite.config.ts`、基线快照目录、旧仓 `code/yanban/`。

范围实测（逐文件 SHA-256 对比当前树与 `task-7-fix-1-head`，排除 `.superpowers`、`node_modules`、`dist`、`artifacts`、`.qoder`），退出码 0：

```json
{
 "added": ["e2e/harness.mjs","e2e/library.mjs","src/components/PaperLibrary.tsx","src/components/TopicSearch.tsx","src/lib/api.ts"],
 "removed": [],
 "changed": ["src/App.tsx","src/globals.css"]
}
```

落地页原有两个占位按钮（`打开示例课题`、`输入我的课题`）被移除：前者按简报属 Task 10（"frozen sample can later be opened by Task 10"），保留一个点了没反应的按钮等于假 UI；后者已被真正可用的检索表单取代。这是本轮唯一删除的既有可见元素，特此点名。

临时脚本（植入电池、dist 测量、范围对比、并发探针）全部落在 `%TEMP%/t8probe`，未写入项目。

## 3. TDD RED（实际捕获，非声称）

先写 `e2e/harness.mjs` + `e2e/library.mjs`，UI 一行未动，执行简报指定命令：

```bash
npm run build && node e2e/library.mjs
```

实测退出码：**1**（build 0、e2e 1）。原始输出保存在 `task-8-red.txt`：

```text
FAIL  golden path: search / exclude / restore / reload / screenshots
      locator.waitFor: Timeout 5000ms exceeded.
      Call log:
        - waiting for getByRole('textbox', { name: '课题关键词' }) to be visible

FAIL  loading guard and stale supersession            （同上）
FAIL  empty success keeps the empty result            （同上）
FAIL  failed search keeps cached papers               （同上）
FAIL  error code mapping
      http 401: locator.waitFor: Timeout 5000ms exceeded.
      Call log:
        - waiting for getByRole('textbox', { name: '课题关键词' }) to be visible

scenarios 0/5 passed in 26.7s
library e2e FAILED
```

RED 是"当前静态首页找不到控件"这一预期行为失败，不是脚本自身失败。

**第一次 RED 捕获作废（如实记录）**：首跑退出码也是 1，但失败是我自己测试文件的语法错误——文件头块注释里写了 `**/functions/v1/app/search`，其中的 `*/` 提前关闭了注释。该次输出已被同名覆盖，随后改用锚定正则路由并重新捕获了上面这份真 RED。同类错误在改路由模式时又复现一次（第二次仍是 `**/` 注释），此后加了 `node --check` 与注释扫描，最终版脚本已确认无该形态。

## 4. 实测 GREEN 与最终验证

### 4.1 GREEN 输出（`task-8-green.txt`，退出码 0）

```text
PASS  golden path: search / exclude / restore / reload / screenshots
PASS  loading guard and stale supersession
PASS  empty success keeps the empty result
PASS  failed search keeps cached papers
PASS  error code mapping

scenarios 5/5 passed in 6.6s
evidence: D:\AIC智能体互联\code\yanban-studyhack\artifacts\2026-11-06-task-8-library\browser-evidence.json
```

### 4.2 浏览器逐场景读数（`browser-evidence.json` 实测）

| 场景 | search 请求数 | console error | 已声明的资源错误 | 请求失败 |
|---|---|---|---|---|
| 黄金路径 | 1 | 0 | 0 | 0 |
| 加载守卫 + stale 取代 | 2 | 0 | 0 | 1（被取代请求的 `net::ERR_ABORTED`，场景显式声明） |
| 空结果成功 | 1 | 0 | 0 | 0 |
| 失败保缓存 | 2 | 1 | 1（注入的 500 本身） | 0 |
| 错误码映射（8 例） | 每例 1 | 0 未解释 | 每例 ≤1（注入状态码本身） | 每例 ≤1（取消未读响应体 / 手动处理重定向） |

黄金路径实测断言链：空输入不发请求 → 检索出 2 篇 → 选"已排除"后理由框仍在主列表内可填 → 填"不相关"保存 → 主列表消失 → 切"已排除"可见且理由为"不相关" → 切筛选零请求 → 恢复后回主列表且状态为 `unread` → 再次排除 → localStorage 只有 1 个条目、其中只有 1 个 Project、该论文 `{status:'excluded', exclusionReason:'不相关'}` → 刷新后理由逐字仍在 → 状态区出现"缓存"。

错误码映射 8 例的 alert 实测文本（全部不含上游原文）：

```text
http 401                  → 检索未授权，请检查访问权限。本次没有可展示的缓存结果，重新检索即可。
http 403                  → 检索服务拒绝本次访问。…
400 invalid_input         → 检索词不被支持，请缩短后重试。…
503 service_not_configured→ 检索服务尚未配置。…
504 upstream_timeout      → 文献源响应超时，检索失败。…
500 internal_error        → 检索服务暂时不可用，检索失败。…
non-json content type     → 检索响应格式不正确。…
redirect                  → 检索请求被重定向，已中止。…
```

`redirect` 例把 `location` 指向 `https://evil.example.test/steal`：客户端 `redirect:'manual'` 未跟随，同源守卫的 blocked 列表为空即证明这一点（植入 I7 关掉 `redirect:'manual'` 后该场景立刻判红，见第 6 节）。

### 4.3 四项终检退出码（最终一轮，全部在同一份代码上）

| 命令 | 退出码 | 输出文件 |
|---|---|---|
| `npm run build && node e2e/library.mjs` | build **0** / e2e **0** | `task-8-final-build.txt`、`task-8-green.txt` |
| `npm test` | **0**（`Test Files 12 passed`、`Tests 165 passed (165)`） | `task-8-final-test.txt` |
| `npm run typecheck` | **0**（无错误输出） | `task-8-final-typecheck.txt` |
| `npm run build` | **0**（`✓ built in 112ms`） | `task-8-build.txt` |

## 5. 截图与代理目视记录

真实 `dist`（vite preview，127.0.0.1 随机端口）+ 本机 Edge（`C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe`，headless），最终一轮生成于 22:03，代理已对本轮交付字节逐张 Read 查看；四张中三张与上一轮逐字节相同（SHA-256 核对），仅 desktop-1440x1000.png 因输入框光标闪烁帧不同，已重新看图确认内容一致。

| 绝对路径 | 视口 | 我实际看到的内容 |
|---|---|---|
| `D:\AIC智能体互联\code\yanban-studyhack\artifacts\2026-11-06-task-8-library\desktop-1440x1000.png` | 1440×1000（fullPage） | 顶栏"研伴 · 课题跟踪工作台"，右侧三枚胶囊"真实检索 / v0.1.0 / 仅存本机"；H1 为查询"language agents"；灰字副标；"课题关键词"标签 + 输入框内 `language agents` + 绿色"检索"按钮；提示行"检索词会送往本站文献 Function，结果只保存在这台设备。"；粗体回执"检索完成：language agents · 找到 2 篇"；分隔线下"文献库 / 论文筛选：全部（不含已排除）/ 当前 2 篇"；第一篇卡片标题为绿色下划线链接"Tree of Thoughts: Deliberate Problem Solving with Large Language Models"，作者行"Shunyu Yao、Dian Yu、Jeffrey Zhao · 2023 · arXiv"，摘要两行，"阅读状态"下拉显示"已排除"，其下"排除理由"标签 + 输入框内"不相关"（带绿色聚焦描边）+ "保存排除理由"、"取消"两枚实心按钮 + 灰字"保存后这篇会移到「已排除」。"；第二篇卡片标题、"Noah Shinn、Federico Cassano · 2023 · Crossref"、DOI 行、摘要、"阅读状态：未读"；底部页脚一行。汉字与英文混排清晰，无乱码、无裁切、无横向溢出，控件均在白色卡片内。 |
| `…\desktop-1440x1000-excluded.png` | 1440×1000（fullPage） | 同一页面刷新后：输入框为空（显示 placeholder"例如：language agents"），回执改为"已从本机缓存恢复上次结果：language agents · 2 篇"；筛选下拉为"已排除"，计数"当前 1 篇"，旁边胶囊"来自本机缓存 · 上次成功：language agents"；只剩 Tree of Thoughts 一张卡片，状态"已排除"、排除理由框内仍是"不相关"，按钮为"保存排除理由"与"恢复"。证明排除状态与理由在刷新后逐字保留，且缓存来源有显式标识。 |
| `…\mobile-390x844.png` | 390×844（视口截图） | 单列布局：品牌行下三枚胶囊换行；H1 与副标各占 1–2 行；"课题关键词"标签独占一行，输入框为正常高度（首版这里被拉成约 240px 高，已修，见第 9 节）、"检索"按钮整行宽；回执两行；"文献库"、"论文筛选：全部（不含已排除）"、"当前 2 篇"、缓存胶囊；下方第一篇卡片标题三行换行、作者行两行、摘要起行。右边缘无内容被切，数值断言 scrollWidth=innerWidth=390。 |
| `…\mobile-390x844-full.png` | 390×844（fullPage，附加证据） | 390px 宽下两张卡片完整：标题、作者/年份/来源、DOI、摘要逐行换行不溢出，"阅读状态"下拉与页脚都在视口宽度内，无横向滚动条痕迹。 |

## 6. 植入负控（证明浏览器场景会咬人）

每次只植入一处语义、`npm run build` 后重跑 `node e2e/library.mjs`，随后按原始字节还原并校验 SHA-256（`restoredByteIdentical` 全为 true）。

| 植入 | e2e 退出码 | 被哪个场景杀掉 |
|---|---|---|
| I1 失败检索清空缓存论文 | 1 | failed search keeps cached papers |
| I2 去掉全部 stale 防护（不 abort、不查 `cancelled`、去掉 requestId 守卫） | 1 | loading guard and stale supersession |
| I3 状态下拉失去 label 关联 | 1 | golden path（可访问名称断言） |
| I4 提交按钮加载时不再 disabled | 1 | loading guard and stale supersession |
| I5 保存排除理由不写进 Project | 1 | golden path |
| I6 失败区失去 `role="alert"` | 1 | failed search keeps cached papers + error code mapping |
| I7 客户端跟随重定向（去掉 `redirect:'manual'`） | 1 | error code mapping（同源守卫抓到外网请求） |
| I8 客户端不校验 JSON content-type | 1 | error code mapping |

**存活：0 / 8。** 一处重要发现如实记下：首轮植入脚把同一文件的三处编辑各自从原始字节重算，只有最后一处真正落盘，导致 I2 当时"存活"。改为累积编辑后 I2 被杀。由此也暴露一条覆盖事实：**只去掉 reducer 的 requestId 守卫、保留 AbortController 时，浏览器场景抓不到**——旧响应已被真正取消，压根不会送达。id 守卫是第二层防御，其正确性目前只有代码审查支撑，没有 e2e 直接命中（列入第 11 节）。

## 7. 简报强制项 → 实测证据映射

| 简报要求 | 实现 | 实测证据 |
|---|---|---|
| 只拦截同源 search，禁真实外网/模型/文献源/数据库 | `e2e/library.mjs` 上下文级守卫：非 127.0.0.1 preview 一律 abort 并记入 blocked，场景结束断言 blocked 为空 | 5/5 场景 blocked=0；I7 证明该守卫真会咬人 |
| 单一语义表单、可访问名称、空输入不提交 | TopicSearch `<label for>` + `<button type=submit>` | 黄金路径首步"空输入零请求"断言 |
| 加载禁用重复检索、状态区说明在跑 | `disabled={loading}` + `role="status"`"正在检索：…" | stale 场景断言按钮 disabled、重复同词 Enter 零新请求 |
| 每篇 `<article>` + 标题链接 + 带题名的原生 select | PaperLibrary | `statusSelectOf` 读 `element.labels` 断言含标题；I3 会红 |
| 选"已排除"露出带 label 的理由框，保存持久化 | pending 草稿 + `exclude/commit` | 黄金路径 + I5 会红 |
| 默认视图隐藏已排除、"已排除"列出并可恢复 | `visiblePapers(project, filter)` + 原生恢复按钮 | 黄金路径逐步断言 |
| 切筛选不重取、不覆盖 Project | filter 只改 UI 态 | `searchCalls.length === 1` 两次核对 |
| 刷新后排除状态与理由逐字仍在 | 单 store 实例落盘 | reload 后 `expectValue('不相关')` + localStorage 结构断言 |
| 空成功保留空结果并显示逐字句 | `EMPTY_RESULT_TEXT` | `getByText(句, {exact:true})` |
| 失败/超时不覆盖上次成功论文并显式标注缓存 | `search/failure` 不动 papers；状态区 + 库栏标记 | 失败场景 5 项断言（含"不含失败查询词"） |
| stale 响应不得覆盖新课题 | 效果 cleanup abort + `{kind:'stale'}` 哨兵 + reducer id 守卫 | stale 场景：两次请求、只渲染新课题、1.4s 后仍为新结果、落盘 query 为新词 |
| `redirect:'manual'`、2xx + JSON 双门、401/403、稳定业务码、不渲染原文 | api.ts | 错误映射 8 例 alert 逐条核对，均不含 `internal_error`/`{`/`gateway page`/`evil.example` |
| `AbortSignal.timeout(12_000)` + 调用方 signal | `AbortSignal.any([callerSignal, timeout])` | 代码 + 类型检查；12s 真超时未在浏览器命中（限制 11.3） |
| 语义化、status/alert、原生控件、加载禁用、空结果文案、移动无溢出 | 组件 + CSS | 5/5 场景 + 4 张截图目视 + scrollWidth 数值 |
| 真实构建产物 + playwright-core + 本机 Edge + PID 自清理 | harness.mjs | 全程只服务 `dist`；跑完 `Get-Process msedge` 计数 0，`Win32_Process` 里已无本 harness 的 `vite … preview` node 进程（机器上另有与本任务无关的 node 进程，未触碰） |

## 8. 安全、持久化与预算自审

- **请求面**：浏览器唯一出口是相对路径 `/functions/v1/app/search`，同源解析；无绝对 URL、无上游 URL 拼接、无 compare/模型调用（`api.ts` 里除该路径外没有第二个 fetch 目标）。
- **响应面**：非 2xx 只读 `{error}` 信封并映射到 10 个窄码；不 2xx 非 JSON、重定向、401/403、结构不合的 payload 一律归一为稳定码；对确定不读的响应体调用 `response.body.cancel()`（浏览器把它报成 `net::ERR_ABORTED`，场景按数量声明，绝不放宽成"忽略所有失败"）。UI 从不渲染原始上游文本。
- **状态机**：一个 reducer、一个 Project、一个 store 实例。成功（含空）才替换 papers/query/lastCheckedAt/failedSources；失败只写 `failure`；筛选与草稿不产生新 Project，因此不触发落盘；只有产生新 Project 对象的变化才 `saveProjects([project])`。损坏存储 → 只读模式 + 可见警告 + 导出，绝不清空；存储里出现多个课题 → 只打开第一个并警告、拒绝回写（Task 10 前不会覆盖别人的数据）。
- **示例/真实标识**：模式胶囊（真实检索/冻结示例）、来源标签（arXiv/Crossref/OpenAlex/冻结示例）、"仅存本机"胶囊、缓存来源胶囊与回执文案同时存在；颜色只是附加信号，语义都在文字里。
- **预算（本轮实测，非 vite 自报）**：

  ```text
  dist/index.html                  457 raw    330 gzip  sha256 90bd1699d7d48f9befd53f8daf4dee931f3bd334f73560d86aeb8bfca8c490f5
  dist/assets/index-lExJW3ug.js 208 242 raw 65 703 gzip sha256 a249bf403c26e0df0b34381fbd8449861db51e59f2f1741945127b8651d8186a
  dist/assets/index-jCjmA6cS.css  5 725 raw  1 449 gzip sha256 427e52813e45343261eba2d2e735e098e260cfd48c8952cc57530fece67b780d
  首屏（index.html + 其引用的 assets）= 214 424 raw / 67 482 gzip
  入口 JS gzip 65 703 B ≤ 200 KiB（32.1%）；首屏 gzip 67 482 B ≤ 350 KiB（18.8%）
  ```

  vite 自报 gzip（level 不同）为 66.54 kB / 1.46 kB / 0.33 kB，与我用 `zlib` level 9 独立复算的 65 703 / 1 449 / 330 B 同量级；预算判定取独立复算值。

## 9. 设计决策与显式假设（简报未逐字规定处）

1. **"加载时禁用重复检索" vs "新检索使旧请求失效"的冲突消解**：按钮 `disabled` 挡住重复点击（简报明文），同时 Enter 提交走显式 handler：与在途请求同词 → 忽略；换了词 → 取代并 abort 旧请求。两种读法都列出来给代理看过；选择这一条是因为若加载期完全禁止任何新检索，简报要求的 stale 路径在 UI 上不可达。
2. **排除的"待保存"两步**：主列表里选"已排除"只进入草稿态（行仍可编辑），点"保存排除理由"才写入 Project 并让行消失。一步提交会让理由输入框随行为一起消失，与简报"选择 excluded 后露出理由框、填写并保存"矛盾。附带一枚原生"取消"。
3. **重复检索按简报逐字"替换当前论文列表"**：因此新一次成功检索会把旧论文的状态与排除理由重置为 `unread`。未做保守合并（少写代码优先），已写入限制 11.5。
4. **落地页两个占位按钮移除**（第 2 节），理由：打开冻结示例属 Task 10，留一个点了没反应的按钮属假 UI。
5. **`seenKeys` 在成功检索时取并集**，保持 Project 字段自洽；差分/追新属 Task 11。
6. **harness 端口**：OS 分配空闲端口 + `--strictPort`，失败即大声报错，绝不漂到别的端口或复用别人的进程。
7. **`withHarness` 的第二参数**：场景签名保持 `run(browser, …)` 兼容总入口复用，另附 `{baseUrl, port, evidenceDir}`，不改简报语义。

## 10. 关注点（供 Task 9–13/16 继承）

- Task 9 的矩阵/证据抽屉/导出要接同一份 `visiblePapers` 结果；导出菜单目前只有"存储失败时的兜底导出"这一处，勿重复实现。
- Task 10 接多课题与冻结示例入口时，请一并处理 `initialState` 里"多于一个课题就拒绝回写"的守卫（那是本轮防止覆盖他人数据的临时闸门）。
- Task 11 的异常态可复用 `SEARCH_ERROR_TEXT` 与 `role="alert"` 结构；追新需要 `seenKeys` 与"重复检索重置状态"（限制 11.5）一起解决。
- Task 13 的 `e2e/run-all.mjs` 直接 `import { run } from './library.mjs'` 并复用 `withHarness`，本文件已按"被导入时不自启服务/浏览器"写好；`package.json` 尚无 `test:e2e` 脚本（简报未要求本轮新增，未擅自改 package.json）。
- 截图目录固定为 `artifacts/2026-11-06-task-8-library/`，同名覆盖；新一轮验收请另开时间目录，别把本轮证据当新结论。
- `vite.config.ts` 的 preview 仍把 `/functions/v1/app` 代理到 127.0.0.1:8000；e2e 在浏览器层拦截，未起 dev function 也不会漏真请求（守卫实测 blocked=0）。

## 11. 已知限制与未验证项（如实记录）

1. **Deno / 云端兼容**：本机无 Deno，`functions/index.ts` 的 `Deno.serve` 与 Sites 运行时一致性仍未验证（沿 Task 6/7 缺口，未新增风险）。
2. **公网验收**：未发布、未创建云资源，因此没有未登录浏览器对真实公网主流程的检查。
3. **12 秒真超时未命中**：`AbortSignal.timeout(12_000)` 分支需要挂起 12s 的响应，为不拖慢验收未做；`upstream_timeout` 只由 504 业务码覆盖（alert 文案含"超时"）。
4. **reducer 的 requestId 守卫无独立 e2e**：见第 6 节——保留 abort 时旧响应根本不会送达，去掉 id 守卫不会被浏览器场景抓到；该层目前只有代码审查支撑。
5. **重复成功检索会重置论文状态与排除理由**（按简报"替换当前论文列表"实现），本机已做的 triage 会在下一次检索丢失。
6. **存储写入失败（`saveWarning`）与损坏存储路径未在浏览器里实测**：现有 harness 没有注入 `localStorage.setItem` 抛错的能力；两条分支的实现是"非阻断警告 + Markdown 导出 + 停止回写"，但只有代码审查证据。
7. **截图里的论文是 e2e 夹具**（Tree of Thoughts / Reflexion 两条 mock payload），只证明界面与流程，不代表任何真实检索结果；真实文献源本轮一次都没被调用。
8. **可访问性验证深度**：断言用 role/label/可访问名称与 DOM `element.labels` 关联，未跑 axe 之类的完整 a11y 引擎，也未按键盘 Tab 顺序逐一走查。
9. **视觉检查为代理目视 4 张 PNG**（headless Edge），未做真机移动端浏览器、深浅色主题或缩放到 200% 的检查；本轮未实现深色模式。
10. **`role="status"` 回执文本较长**，屏幕阅读器会读整句，未做 `aria-atomic/live` 粒度调优（Task 11 的异常态统一处理更合适）。

## 12. 复现命令（逐条给出本轮实测退出码）

```bash
# 0) 基线（改动前）
npm test                                  # 退出码 0，Tests 165 passed (165)

# 1) RED：先写 harness + 场景，UI 未动
npm run build && node e2e/library.mjs      # build 0；e2e 退出码 1，scenarios 0/5
                                           # 原始输出：task-8-red.txt

# 2) GREEN：实现 api.ts / App.tsx / 两个组件 / globals.css 之后
npm run build && node e2e/library.mjs      # 退出码 0，scenarios 5/5，7.0s
                                           # 原始输出：task-8-green.txt
                                           # 证据：artifacts/2026-11-06-task-8-library/browser-evidence.json + 4 张 PNG

# 3) 植入负控（8 项，全部被杀，源文件 SHA-256 还原一致）
node "%TEMP%/t8probe/implants.mjs"         # survivors: 0 of 8（脚本在项目外，输出 t8-implants.json）

# 4) 四项终检（同一份最终代码）
npm run build                              # 0   task-8-final-build.txt / task-8-build.txt
node e2e/library.mjs                       # 0   task-8-green.txt
npm test                                   # 0   task-8-final-test.txt（165/165）
npm run typecheck                          # 0   task-8-final-typecheck.txt

# 5) 产物指纹与首屏预算（zlib level 9 独立复算）
node "%TEMP%/t8probe/distmeasure.mjs"      # 0   见第 8 节
node "%TEMP%/t8probe/scope.mjs"            # 0   added 5 / changed 2 / removed 0
```

上表退出码取自**最后一次全量重跑**：在裁掉 `e2e/harness.mjs` 里无人使用的导出（`projectRoot`、`evidenceDir`、`launchEdge`、`pathToFileURL` 再导出）之后，四道闸门与 e2e 全部重跑一遍，仍为 0/0/0/0/0，`dist` 三个文件的 SHA-256 与第 8 节逐字相同（应用代码未变）。

清理实测：每轮 e2e 结束后 `Get-Process msedge` 计数 0；`Win32_Process` 按 `CommandLine -match 'vite\.js'` 查询无任何结果（第一次用未转义的 `'vite.js preview'` 查出 4 条是查询进程自身命令行自匹配，非残留）。harness 只按自己记录的 PID 终止，从未按镜像名杀进程。

---

# Task 8 Fix round 1 — 排除理由可编辑、部分坏记录可用与状态故障覆盖

日期：2026-11-07
本轮简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-fix-1-brief.md`
基线：`task-8-head`（只读快照，未修改）
执行范围：只闭合本轮点名的 2 个 Important + 6 项 Minor。未初始化 Git、未 commit/push、未创建云资源/Secret/数据库、未安装依赖或 Deno、未调用真实模型/文献源/数据库、未发任何外网请求、未派子代理、未做 Task 9 比较矩阵 / Task 10 多课题与冻结示例 / Task 11 异常态打磨 / Task 12 配额。未触碰 `C:/t7rev`、`%TEMP%/qoder-t8-review`。

## A. 结论与实测汇总

状态：**DONE_WITH_CONCERNS**（两个 Important 与全部 Minor 都有实测 RED→GREEN；保留缺口见第 I 节）。

| 判据 | 实测 |
|---|---|
| reducer 单测（最终测试文件 × 预修复实现） | RED 退出码 **1**（`Test Files 1 failed`、`Tests 2 failed (2)`） |
| reducer 单测（导出缝就位后） | GREEN 退出码 **0**（`Tests 2 passed (2)`） |
| Important 1 浏览器场景（预修复实现） | RED 退出码 **1**：`the edited reason stays in the field (no silent discard): expected "主题不匹配", got "不相关"` |
| Important 2 浏览器场景（预修复实现） | RED 退出码 **1**：`the one valid paper of the partial payload renders: expected papers ["Tree of Thoughts: …"], visible []` |
| Minor 1 可访问名（预修复实现） | RED 退出码 **1**：`reason input accessible name must include 排除理由 and the paper title, labels were ["排除理由"]` |
| `npm run build && node e2e/library.mjs`（最终实现） | build **0** / e2e **0**，`scenarios 10/10 passed in 8.8s` |
| 三条存储场景（characterization） | 对**预修复**实现即 PASS（首轮 RED 运行 7/10 通过，其中含这三条），本轮标为覆盖新增 |
| `npm test` | 退出码 **0**，`Test Files 13 passed (13)`、`Tests 167 passed (167)`（基线 165 + 本轮新增 2） |
| `npm run typecheck` | 退出码 **0**，无错误输出 |
| `npm run build` | 退出码 **0**，`✓ built in 174ms` |
| 首屏预算（zlib level 9 独立复算） | 入口 JS gzip 65 701 B = 200 KiB 的 **32.1%**；首屏总 gzip 67 481 B = 350 KiB 的 **18.8%** |
| 真实构建产物截图 | 桌面 1440×1000 ×4（含两张本轮新增状态）、移动 390×844 ×2，代理对**全部 6 张最终字节**逐张 Read 查看（第 G 节） |
| 移动横向溢出 | `scrollWidth = 390`、`innerWidth = 390`、`bodyScrollWidth = 390` → 无溢出 |
| 外网拦截 | 每场景 `finish()` 断言 blocked 为空，实测恒为 0；未解释 console/page error 为 0 |
| 进程清理 | 最终一轮后 `msedge` 计数 **0**、`node.exe` 里匹配 `vite.js` + `preview` 的进程计数 **0** |
| 变更范围 | 相对 `task-8-head`：修改 5 个、新增 1 个、删除 0 个（第 B 节） |

## B. 现场继承说明（先讲清楚，因为它与派工前提不一致）

派工前提说"现场与 task-8-head 完全一致"。逐文件 SHA-256 对 `task-8-head.sha256`（53 条）实测**不一致**：

```text
CHANGED  e2e/harness.mjs            e2e/library.mjs        src/App.tsx
新增     tests/app-reducer.test.ts   （不在基线清单里）
```

也就是说上一轮中断前已经落了**测试资产**：给 `reducer` 加了 `export` 缝、写好 `tests/app-reducer.test.ts`（22:25 的两份 reducer txt 就是那次留下的）、写好本轮 3 个新场景 + `withHarness/writeEvidence` 的 `outputDir` 形参；但**实现代码一行未动**（`src/lib/api.ts`、`src/components/PaperLibrary.tsx` 与基线逐字节相同，`src/App.tsx` 只多一个 `export`）。

处理方式（不掩盖、不占为己有）：

1. 保留这些测试资产——它们与本轮简报要求逐项对应；
2. 全部 RED/GREEN 在**最终测试文件**上重新捕获（第 C、E 节），旧的两份 reducer txt 被本轮新读数覆盖，不拿旧证据给本轮背书；
3. 实现代码由本轮从零写起，RED 是对着真实预修复实现跑的；
4. Important 1 的第一次 RED 被 Minor 1 的断言"挡住"（同一场景先红在可访问名上），因此补跑一轮"只修 Minor 1、其余不动"的隔离 RED，让 Important 1 的失败点精确落在"编辑被丢弃"这一句（第 C.3 节）。

本轮改动（相对 `task-8-head`，全部落在简报文件集内）：

| 文件 | 状态 | 本轮内容 |
|---|---|---|
| `src/App.tsx` | 修改 | `exclude/draft` 带 `key` 并总是接管草稿；`reducer` 导出为单测缝；`onReasonChange` 传 key |
| `src/lib/api.ts` | 修改 | `parseSearchResult` 逐条校验：只丢坏记录，全坏才 `invalid_response` |
| `src/components/PaperLibrary.tsx` | 修改 | 排除理由 label 带题名（`visually-hidden`）；`onReasonChange(key, reason)`；已排除行不再显示"会移到已排除"的误导提示 |
| `e2e/library.mjs` | 修改 | 新增 3 个场景（Important 1、Important 2、存储三例）+ Minor 1/2/3 断言收紧 + 2 张新状态截图 |
| `e2e/harness.mjs` | 修改 | `writeEvidence(fileName, value, outputDir)`，验收证据写进新目录不覆盖上轮 |
| `tests/app-reducer.test.ts` | 新增 | reducer requestId 守卫的 2 条 Vitest 单测 |

未改动：`functions/**`、`dev/server.mjs`、`scripts/**`、其余 `tests/**`、`src/main.tsx`、`src/config.ts`、`src/lib/store.ts`、`src/components/TopicSearch.tsx`、`src/globals.css`、`index.html`、`package.json`、`tsconfig.json`、`vite.config.ts`、基线快照目录、旧仓 `code/yanban/`。一次性脚本与临时备份全部在 `C:/t8fixscratch`（项目外）。

## C. RED（实际捕获，非声称）

### C.1 reducer 单测 RED（最终测试文件 × 预修复实现）

把 `task-8-head/src/App.tsx`（sha256 `de01290d…`，无导出）临时覆盖 `src/App.tsx` 后执行，随后按备份还原（还原后 sha256 `4a32faf5…`，与覆盖前逐字节相同）：

```bash
npx vitest run tests/app-reducer.test.ts
```

实测退出码 **1**（原始输出 `task-8-fix-1-reducer-red.txt`）：

```text
 ❯ tests/app-reducer.test.ts (2 tests | 2 failed) 5ms
   × drops a search/success whose requestId is older than the running request
   × applies a search/success whose requestId matches the running request
TypeError: reducer is not a function
 ❯ tests/app-reducer.test.ts:31:16
 Test Files  1 failed (1)
      Tests  2 failed (2)
```

RED 的成因是"没有测试缝"，正是简报第 4 条要求补的那一层——浏览器 e2e 看不见它，因为 abort 让旧响应根本不会送达。

### C.2 浏览器首轮 RED（`npm run build && node e2e/library.mjs`）

build 退出码 0、e2e 退出码 **1**，`scenarios 7/10 passed in 10.9s`（原始输出 `task-8-fix-1-browser-red.txt`）：

```text
FAIL  golden path: search / exclude / restore / reload / screenshots
      assertion failed: reason input accessible name must include 排除理由 and the paper title, labels were ["排除理由"]
FAIL  excluded reason editor persists
      assertion failed: reason input accessible name must include 排除理由 and the paper title, labels were ["排除理由"]
FAIL  partial malformed payload keeps valid papers
      the one valid paper of the partial payload renders: expected papers ["Tree of Thoughts: Deliberate Problem Solving with Large Language Models"], visible []
PASS  loading guard and stale supersession
PASS  empty success keeps the empty result
PASS  failed search keeps cached papers
PASS  error code mapping
PASS  storage: setItem failure warns without blocking
PASS  storage: corrupt value is never overwritten
PASS  storage: multi-project store is opened without rewrite
```

读法：Important 2 直接红在"合法论文应当渲染"上（预修复实现把整份 payload 判成 `invalid_response`，页面一篇都不显示）；Minor 1 红在理由 label 只有"排除理由"四字；三条存储场景**对预修复实现就通过**，因此它们是 characterization 覆盖新增，不是本轮行为变更。

### C.3 Important 1 的隔离 RED

只实现 Minor 1（理由 label 带题名），其余实现不动，重跑：build 0、e2e **1**，`scenarios 8/10 passed in 16.2s`（原始输出 `task-8-fix-1-browser-red-important.txt`）：

```text
PASS  golden path: search / exclude / restore / reload / screenshots
FAIL  excluded reason editor persists
      the edited reason stays in the field (no silent discard): expected "主题不匹配", got "不相关"
FAIL  partial malformed payload keeps valid papers
      the one valid paper of the partial payload renders: expected papers ["Tree of Thoughts: …"], visible []
```

这一句就是评审点名的"假 UI"：受控输入被 `exclude/draft` 静默丢弃，字段立刻回弹成旧值。同一轮同时证明 Minor 1 已 GREEN（黄金路径转绿）。

## D. 实现（最小、连贯）

### D.1 Important 1 — 已排除论文的理由编辑是真的

`src/App.tsx`：

```ts
| { type: 'exclude/draft'; key: string; reason: string }   // 原来只有 reason

case 'exclude/draft':
  // Editing a reason owns the draft for that paper, including a row that is already excluded;
  // discarding the edit when no draft was opened would make the visible editor a fake control.
  return { ...state, pending: { key: action.key, reason: action.reason } }
```

`src/components/PaperLibrary.tsx` 把 `paper.key` 一并上报：`onChange={event => onReasonChange(paper.key, event.target.value)}`。

行为闭环（不改 `exclude/commit` / `exclude/cancel` / `paper/restore`）：

- 编辑已排除行 → 该行的草稿被打开/替换（草稿按 key 归属，最后一次编辑的行持有草稿）；
- 保存 → `exclude/commit` 只写这篇的 `exclusionReason`，`status` 仍是 `'excluded'`（简报要求"retaining status"）；
- 取消 → `exclude/cancel` 清草稿，字段回弹到**已存**理由，存储里的理由不变；
- 编辑本身**不**清空理由（简报明确禁止"因为编辑就清掉"）。

附带一处文案守卫：`保存后这篇会移到「已排除」。` 现在只在 `paper.status !== 'excluded'` 时出现——已排除行保存后并不会"移到"哪里，留着就是新的误导。

### D.2 Important 2 — 单条坏论文只丢那一条

`src/lib/api.ts` 的 `parseSearchResult`：

```ts
const papers = value.papers.map(toPaper).filter((paper): paper is Paper => paper !== null)
if (value.papers.length > 0 && papers.length === 0) return null
return { papers: mergePapers(papers), failedSources: [...value.failedSources] as PaperSource[] }
```

- 逐条校验，坏记录被丢弃，合法记录保留并照常经 `mergePapers` 赋稳定 key；
- 顶层形状错误（非对象、`papers`/`failedSources` 不是数组、`failedSources` 里有非法来源）仍然 `invalid_response`；
- 非空但**全部**非法 → `invalid_response`；
- 空数组仍是合法空成功（保住上一轮的空结果文案）；
- `toPaper` 一行未动，被接受记录的必填字段没有放宽。

### D.3 Minor 1 — 理由可访问名称带题名

```jsx
<label htmlFor={reasonId}>
  排除理由<span className="visually-hidden">（《{paper.title}》）</span>
</label>
```

与状态下拉同一模式（`阅读状态（《题名》）`），浏览器定位改用 `reasonInputOf(page, paper)`，它读 `element.labels` 并同时断言含"排除理由"与论文标题，因此 locator 不再依赖 CSS 实现细节。

## E. GREEN 与简报要求的验证

### E.1 reducer 单测 GREEN

```text
 ✓ tests/app-reducer.test.ts (2 tests) 5ms
 Test Files  1 passed (1)
      Tests  2 passed (2)
```

退出码 **0**（`task-8-fix-1-reducer-green.txt`）。旧 requestId 的成功动作返回同一个 state 引用（`expect(next).toBe(state)`），同 id 的动作正常落地（正向对照，防止"守卫过度"）。

### E.2 简报指定命令 GREEN

```bash
npm run build && node e2e/library.mjs
```

build 退出码 0、e2e 退出码 **0**，`scenarios 10/10 passed in 8.8s`（最终一轮，`task-8-fix-1-browser-green.txt` 记的是同一命令在实现完成后的那次读数）。

### E.3 逐场景浏览器读数（最终一轮 `browser-evidence.json`，generatedAt 2026-11-07T02:11:49.189Z，baseUrl `http://127.0.0.1:64118`）

| 场景 | search 请求 | console | 已声明资源错误 | 请求失败 |
|---|---|---|---|---|
| 黄金路径 | 1 | 0 | 0 | 0 |
| 已排除理由编辑器（Important 1） | 1 | 0 | 0 | 0 |
| 部分坏 payload（Important 2） | 2 | 0 | 0 | 0 |
| 加载守卫 + stale 取代 | 2 | 0 | 0 | 1（被取代请求的 `net::ERR_ABORTED`，显式声明） |
| 空结果成功 | 1 | 0 | 0 | 0 |
| 失败保缓存 | 2 | 1 | 1（注入的 500 本身） | 0 |
| 错误码映射（8 例） | 每例 1 | 0 未解释 | 每例 ≤1 | 每例 ≤1 |
| 存储：setItem 抛错 | 1 | 0 | 0 | 0 |
| 存储：损坏值 | 1 | 0 | 0 | 0 |
| 存储：多课题 | 1 | 0 | 0 | 0 |

### E.4 关键断言链（实测通过，非声称）

Important 1（`excluded reason editor persists`）：检索两篇 → 用"不相关"排除 PAPER_A → 切"已排除" → 字段显示"不相关" → 改成"主题不匹配"（字段保持新值） → 保存 → localStorage 里这篇是 `{status:'excluded', exclusionReason:'主题不匹配'}` → 再填"随手草稿"点**取消** → 字段回到"主题不匹配"且存储未变 → **reload** → 理由仍是"主题不匹配"、状态下拉仍是 `excluded`。

Important 2（`partial malformed payload keeps valid papers`）：第一次 mock 返回"1 条合法 + 1 条缺 `url`" → 合法论文渲染、回执 `检索完成：partial payload · 找到 1 篇`、`role="alert"` 计数为 0（即不是 `invalid_response`）、恰好 1 次请求、无未解释错误；第二次 mock 返回"只有那条坏的" → alert 命中 `/格式/`（`invalid_response`）且缓存里的合法论文没有被清掉。

Minor 2（restore 清理由）：黄金路径恢复后新增 `until()` 断言持久化对象 `status === 'unread' && exclusionReason === ''`，不再只看状态。

Minor 3（重定向文案）：`redirect` 例的断言由泛化失败词收紧为 `/重定向/`，实测 alert 全文 `检索请求被重定向，已中止。本次没有可展示的缓存结果，重新检索即可。`，同时 `evil.example|steal|gateway page` 泄露断言仍为 0 命中。

Minor 5（三条存储，`context.addInitScript` 注入，均标为覆盖新增）：

| 场景 | 注入 | 实测断言 |
|---|---|---|
| setItem 抛错 | 包住 `Storage.prototype.setItem`，只对 `yanban.projects.v1` 抛 `QuotaExceededError` | 论文照常渲染 → 出现"本机保存失败，最近的改动只存在于当前页面。" → "导出当前课题"按钮可见 → `localStorage.getItem('yanban.projects.v1') === null` → 注入计数器 `__t8WriteAttempts >= 1`（证明真的试过写）→ 无 page error |
| 损坏存储 | 预置 `'{corrupt-seed'` | 出现"本机保存的数据无法解析，已停止写入以免覆盖。" + 导出按钮 → 之后检索成功、两篇渲染 → 原始值逐字符仍是 `'{corrupt-seed'`（没被覆盖） |
| 多课题 | 预置 2 个合法 Project | 出现"本机存有 2 个课题，本版本只打开第一个，其余课题未被修改。" → 检索后第一个课题可用 → 存储原文与预置逐字节相同、两个 id `p-first-seed`/`p-second-seed` 都在（没有把别人的课题写掉） |

三条都在**预修复实现**上就已 PASS（第 C.2 节），因此是本轮补的覆盖，不宣称修好了什么行为。

### E.5 错误码映射 8 例 alert 实测文本（本轮重跑，逐条不含上游原文）

```text
http 401 / 403 / 400 invalid_input / 503 service_not_configured / 504 upstream_timeout /
500 internal_error / non-json content type / redirect
→ 检索未授权，请检查访问权限。… / 检索服务拒绝本次访问。… / 检索词不被支持，请缩短后重试。… /
  检索服务尚未配置。… / 文献源响应超时，检索失败。… / 检索服务暂时不可用，检索失败。… /
  检索响应格式不正确。… / 检索请求被重定向，已中止。…
```

## F. 四道闸门与产物指纹（最终同一份代码）

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `npm run build && node e2e/library.mjs` | 0 / 0 | `scenarios 10/10 passed in 8.8s` |
| `npm test` | 0 | `Test Files 13 passed (13)`、`Tests 167 passed (167)` |
| `npm run typecheck` | 0 | 无错误输出 |
| `npm run build` | 0 | `✓ built in 174ms` |

本轮真实 `dist` 指纹（`productName = 研伴`、`APP_VERSION = 0.1.0`；gzip 为我用 `zlib` level 9 独立复算，非 vite 自报）：

```text
dist/index.html                  457 raw      331 gzip  sha256 b9ca0e228119a92bfaf1b6c492bf17accf9305cf260d2102a8966149ca9fb14d
dist/assets/index-Y5fDE_bX.js 208 379 raw  65 701 gzip  sha256 66a78aea4a17f2bbcb7f65358f4bbedf1b4579adc4b2948f0c319492b14de97c
dist/assets/index-jCjmA6cS.css  5 725 raw   1 449 gzip  sha256 427e52813e45343261eba2d2e735e098e260cfd48c8952cc57530fece67b780d
首屏（index.html + 其引用 assets）= 214 561 raw / 67 481 gzip
入口 JS gzip 65 701 B ≤ 200 KiB → 32.1 %；首屏 gzip 67 481 B ≤ 350 KiB → 18.8 %
```

CSS 指纹与上一轮逐字节相同（`globals.css` 未动）；JS 指纹变了（`index-lExJW3ug.js` → `index-Y5fDE_bX.js`，208 242 → 208 379 raw），符合"实现代码改动 → 新构建 → 新指纹"。vite 自报 gzip 为 66.54 / 1.46 / 0.33 kB，与独立复算同量级，预算判定取独立复算值。

## G. 截图与代理目视记录

真实 `dist`（`vite preview`，127.0.0.1 随机端口 64118）+ 本机 Edge（headless），最终一轮生成于 2026-11-07 10:11，目录 `artifacts/2026-11-06-task-8-fix-1/`（**新目录**，不覆盖上一轮证据）。6 张全部由代理逐张 Read 查看，字节 SHA-256 一并记录，便于复核"看的就是交付的那一张"。

| 绝对路径（同目录下） | 视口 | SHA-256（前 16 位） | 我实际看到的内容 |
|---|---|---|---|
| `desktop-1440x1000.png` | 1440×1000 fullPage | `c862ec77a17fa4ad` | 顶栏"研伴 · 课题跟踪工作台" + 三枚胶囊"真实检索 / v0.1.0 / 仅存本机"；H1"language agents"；"课题关键词"标签 + 输入框内 `language agents` + 绿色"检索"按钮；粗体回执"检索完成：language agents · 找到 2 篇"；"文献库 / 论文筛选：全部（不含已排除）/ 当前 2 篇"；第一篇 Tree of Thoughts（绿色下划线链接、作者行、摘要两行）"阅读状态"= 已排除，其下"排除理由"输入框内"不相关"（绿色聚焦描边）+ "保存排除理由""取消"两枚实心按钮 + 灰字"保存后这篇会移到「已排除」。"；第二篇 Reflexion 有 DOI 行、"阅读状态：未读"；底部页脚。汉字清晰、控件都在白色卡片内、无裁切无横向溢出。 |
| `desktop-1440x1000-excluded.png` | 1440×1000 fullPage | `f5b72c48f3f68347` | 刷新后：输入框为空（placeholder"例如：language agents"），回执改为"已从本机缓存恢复上次结果：language agents · 2 篇"；筛选 = 已排除、"当前 1 篇"、胶囊"来自本机缓存 · 上次成功：language agents"；只剩 Tree of Thoughts，状态"已排除"、理由框内"不相关"，按钮为"保存排除理由"与"恢复"，**没有**"取消"也**没有**"会移到已排除"那行灰字。 |
| `desktop-1440x1000-excluded-reason-edited.png` | 1440×1000 fullPage | `53b9f127771fb201` | **本轮新增，Important 1 的视觉证据**：已排除筛选下的 Tree of Thoughts，"排除理由"框内是编辑并保存后的"主题不匹配"，状态仍是"已排除"，按钮为"保存排除理由"+"恢复"，回执仍是缓存恢复句。证明刷新后编辑器显示的是新理由，而不是旧值回弹。 |
| `desktop-1440x1000-partial-payload.png` | 1440×1000 fullPage | `6a6aa490aed7c6de` | **本轮新增，Important 2 的视觉证据**：H1 与输入框为"partial payload"，回执"检索完成：partial payload · 找到 1 篇"，"当前 1 篇"，页面只有 Tree of Thoughts 一张卡片（阅读状态：未读），**没有任何红色/`role="alert"` 失败区**，也没有空白页——一条缺 URL 的坏记录被丢弃而合法结果照常展示。 |
| `mobile-390x844.png` | 390×844 视口截图 | `2ff6ea517424f279` | 单列：品牌行下三枚胶囊换行；H1 与副标各 1–2 行；"课题关键词"标签独占一行、输入框正常高度、"检索"按钮整行宽；回执两行；"文献库""论文筛选 全部（不含已排除）""当前 2 篇"、缓存胶囊；第一篇标题三行换行、作者行两行。右边缘无内容被切。 |
| `mobile-390x844-full.png` | 390×844 fullPage | `5f28b75dede6b780` | 390px 宽下两张卡片完整：标题、作者/年份/来源、DOI、摘要逐行换行不溢出，两枚"阅读状态"下拉与页脚都在视口宽度内，无横向滚动条痕迹。 |

配套证据：`artifacts/2026-11-06-task-8-fix-1/browser-evidence.json`（sha256 `af4620421f7dec79…`，含每场景 searchCalls / consoleMessages / declaredResourceErrors / requestFailures / screenshots / mobileMetrics）。

## H. 本轮自审

- **状态机**：仍是一个 reducer、一个 Project、一个 store 实例。新增的 `exclude/draft` 只把草稿归属从"唯一草稿"变成"按 key 的草稿"，不产生新 Project，因此不会触发落盘；只有 `exclude/commit` / `status/change` / `paper/restore` / `search/success` 才生成新 Project 并保存。草稿的"最后一次编辑行持有它"是有意的单草稿语义（UI 上同时只可能有一个可编辑理由框处于草稿态）。
- **请求面**：浏览器唯一出口仍是相对路径 `/functions/v1/app/search`；本轮没有新增任何 fetch，也没有模型/compare 调用。每场景 blocked 列表恒空即证明没有请求离开 preview 源。
- **响应面**：Important 2 只放宽"一条坏记录不牵连整份 payload"，没有放宽单条记录的必填字段（`toPaper` 未改），顶层形状与全坏列表仍归一为 `invalid_response`；不读失败响应体、不渲染上游原文的三条约束由错误映射 8 例继续守住。
- **测试资产**：新增断言全部用 role/label/可访问名称与 `element.labels`，没有 CSS 选择器细节；`initScripts` 只注入 `Storage.prototype.setItem` 与 localStorage 预置值，没有伪造 DOM 或强制注入状态。
- **清理**：harness 仍只按自己记录的 PID 终止；最终一轮后 msedge 计数 0、`vite.js + preview` 的 node 进程计数 0。一次性脚本与备份都在项目外（`C:/t8fixscratch`），项目里只多了简报要求的证据文件。
- **证据文件**：`task-8-fix-1-reducer-red.txt`、`task-8-fix-1-reducer-green.txt`、`task-8-fix-1-browser-red.txt`、`task-8-fix-1-browser-red-important.txt`、`task-8-fix-1-browser-green.txt`（前两份是本轮重跑覆盖的，不是上一轮中断留下的旧读数）。

## I. 已知限制与未验证项（本轮增量）

1. **未重跑上一轮那 8 项植入电池**：本轮的"测试会咬人"证据是三条真实 RED（第 C 节）而不是新的植入。RED 只证明"新断言在预修复实现上会红"，不覆盖"未来回归"这一层。
2. **`parseSearchResult` 的逐条校验没有新增单测**：简报只要求浏览器 RED，故只加了浏览器场景；"被接受记录的必填字段未被削弱"目前靠 `toPaper` 未改动 + 代码审查支撑，没有一条直接断言"缺 title/缺 source/非法 status 的记录会被丢弃"的单测。
3. **丢弃条数对用户不可见**：部分坏记录被静默丢弃后，回执只显示"找到 1 篇"，不显示"另有 1 条记录格式不合被忽略"。简报未要求，属 Task 11 异常态打磨。
4. **三条存储场景是 characterization**：它们在预修复实现上就通过，因此没有经典 RED；其"会咬人"程度只到断言本身（`__t8WriteAttempts >= 1`、原始值逐字节比对），未做植入验证。
5. **存储故障注入面较窄**：只注入了"对 `yanban.projects.v1` 的 `setItem` 抛 `QuotaExceededError`"，未覆盖 `getItem`/`removeItem` 抛错、真实配额耗尽、跨标签页写入竞争。
6. **重复成功检索仍会重置论文状态与排除理由**（简报第"Explicitly accepted/deferred"明确留给 Task 11）。
7. **12 秒真超时、Deno/云端兼容、公网未登录验收、axe/键盘走查/深浅主题/200% 缩放、真机移动浏览器**仍未做，沿用上轮限制 11.1/11.2/11.3/11.8/11.9。
8. **截图里的论文仍是 e2e 夹具**（Tree of Thoughts / Reflexion 两条 mock payload，其中一条被故意改坏），只证明界面与流程，不代表任何真实检索结果；真实文献源与模型本轮一次都没被调用。

## J. 复现命令（本轮实测退出码）

```bash
# 0) reducer 单测 RED：临时用 task-8-head 的 App.tsx（无导出缝）
cp .superpowers/sdd/2026-11-06-studyhack-workbench/task-8-head/src/App.tsx src/App.tsx
npx vitest run tests/app-reducer.test.ts      # 退出码 1  task-8-fix-1-reducer-red.txt
cp 备份/src/App.tsx src/App.tsx               # sha256 与覆盖前逐字节相同

# 1) 浏览器 RED（最终场景文件 × 预修复实现）
npm run build && node e2e/library.mjs          # build 0；e2e 1，scenarios 7/10
                                               # task-8-fix-1-browser-red.txt
# 2) 只修 Minor 1 后的隔离 RED（让 Important 1 精确红在"编辑被丢弃"）
npm run build && node e2e/library.mjs          # build 0；e2e 1，scenarios 8/10
                                               # task-8-fix-1-browser-red-important.txt
# 3) 实现 Important 1 / Important 2 后
npx vitest run tests/app-reducer.test.ts       # 退出码 0  task-8-fix-1-reducer-green.txt
npm run build && node e2e/library.mjs          # 退出码 0/0，scenarios 10/10，8.8s
                                               # task-8-fix-1-browser-green.txt
                                               # 证据：artifacts/2026-11-06-task-8-fix-1/（6 张 PNG + browser-evidence.json）
# 4) 四道闸门（同一份最终代码）
npm test                                       # 0   13 files / 167 tests
npm run typecheck                              # 0
npm run build                                  # 0   ✓ built in 174ms
# 5) 产物指纹与首屏预算（zlib level 9 独立复算，脚本在项目外）
node -e "…dist/index.html + 引用 assets 的 raw/gzip/sha256…"   # 见第 F 节
# 6) 清理复核
powershell -File C:\t8fixscratch\procs.ps1     # msedge_count=0、vite_preview_count=0
```
