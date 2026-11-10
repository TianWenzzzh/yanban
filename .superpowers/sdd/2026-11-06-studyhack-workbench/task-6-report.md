# Task 6 实施报告 — 固定文献源与 search Function

日期：2026-11-06  
项目根目录：`D:/AIC智能体互联/code/yanban-studyhack`  
基线：`task-5-fix-1-head`  
执行范围：仅 Task 6；未实现 compare/GLM，未添加 UI，未安装依赖或 Deno。

## 1. 交付结论

状态：**DONE_WITH_CONCERNS**。

Node/Vitest 范围内的固定文献源解析、受控超时、部分失败、search 路由、health、缺省依赖负控、本地 Node 适配、严格 TypeScript 检查和生产构建均已实测通过。唯一保留的主要验证缺口是 Deno/云端兼容性：按要求未安装 Deno、未创建云资源、未发布，因此 Node 通过不被表述为 Deno 或云端通过。

## 2. TDD 实际 RED 记录

### 2.1 先写测试、实现尚不存在

先创建：

- `tests/search.test.ts`
- `tests/handler-search.test.ts`

随后在任何 Task 6 生产实现之前执行：

```bash
npm test -- tests/search.test.ts tests/handler-search.test.ts
```

实际退出码：**1**。

实际结果摘要：

```text
Failed Suites 2
FAIL tests/handler-search.test.ts
Error: Cannot find module '../functions/config'
FAIL tests/search.test.ts
Error: Cannot find module '../functions/providers/parsers'
Test Files  2 failed (2)
Tests       no tests
ACTUAL_EXIT_CODE=1
```

该 RED 的直接原因是指定实现模块尚不存在，不是测试语法错误或真实网络失败。测试中的上游请求全部由 injected fake fetch、受控 `Response` 和 Vitest fake timers 提供。

### 2.2 首轮实现后的行为失败与根因修复

首次实现后执行同一 focused 命令，实际退出码 **1**：20 项中 18 项通过、2 项失败。

1. Crossref 标题仍为 `A &amp; B of Learning`：根因是标题路径未调用实体解码；仅对标题增加既有 `decodeEntities` 处理后，定向测试退出码 0。
2. arXiv ID 为 `2303.11366v1` 而非 canonical `2303.11366`：根因是 URL 中版本后缀未移除；仅移除末尾 `v\d+` 后，定向测试退出码 0。

两条定向验证分别为：

```bash
npm test -- tests/search.test.ts -t "parses Crossref"
# 1 passed, 7 skipped; ACTUAL_EXIT_CODE=0

npm test -- tests/search.test.ts -t "parses only trusted"
# 1 passed, 7 skipped; ACTUAL_EXIT_CODE=0
```

随后首次组合执行 focused tests 与 typecheck 时，测试已达到 20/20 PASS，但 typecheck 以 **2** 退出，四处 `TS5097` 指向 Node 本地适配所需的显式 `.ts` import。为保持 Node 24 原生 TypeScript 加载和 Deno 薄入口使用相同源文件，在 `tsconfig.json` 最小加入 `allowImportingTsExtensions: true`；没有排除 handler/provider/core。

## 3. 实际 GREEN 与最终验证

### 3.1 简报指定 focused tests + typecheck

最终执行：

```bash
npm test -- tests/search.test.ts tests/handler-search.test.ts && npm run typecheck
```

实际退出码：**0**。

```text
✓ tests/handler-search.test.ts (12 tests)
✓ tests/search.test.ts (8 tests)
Test Files  2 passed (2)
Tests       20 passed (20)
npm run typecheck
tsc --noEmit
ACTUAL_EXIT_CODE=0
```

覆盖的实测行为：

- Crossref JATS 标签清理与 XML 实体解码。
- OpenAlex inverted abstract 重建。
- 受信 arXiv Atom entry 的标题、摘要、DOI、年份、URL 与 canonical ID。
- 非 Atom/损坏 arXiv 响应归入该源失败，不伪装成空成功。
- arXiv 429、Crossref 8 秒中止、OpenAlex 200 时保留成功论文，`failedSources` 精确为 `['crossref', 'arxiv']`。
- fetch 忽略 abort signal 时，整体仍在 fake timer 推进到 12 秒处返回，三个来源均标记失败。
- 空 query 和 121 字符 query 在 fetch 前拒绝。
- 只请求三个固定 endpoint，每源请求参数上限为 12，合并结果最多 12。
- 默认 health 精确负载、依赖配置状态、health 零 provider 调用。
- `/search`、`/functions/v1/app/search`、单段部署物理函数名后缀。
- 缺省 search 503、空 query 400、POST 405、未知深路径 404。
- GET search 不调用 compare/quota；上游异常正文不进入浏览器响应。
- 服务端与浏览器 `APP_VERSION` 一致。

### 3.2 全量单元测试

```bash
npm test
```

实际退出码：**0**。

```text
Test Files  10 passed (10)
Tests       57 passed (57)
ACTUAL_EXIT_CODE=0
```

前序 paper/matrix/project/diff/sample/export/fetch-sample/smoke 测试与本轮 20 项测试全部通过。

### 3.3 独立严格类型检查

```bash
npm run typecheck
```

实际退出码：**0**。`functions/index.ts` 继续由既有 tsconfig 排除；`functions/handler.ts`、`functions/providers/**`、core 和 tests 均参与检查。

### 3.4 Production build

```bash
npm run build
```

实际退出码：**0**。

```text
vite v8.0.16 building client environment for production...
16 modules transformed
dist/index.html                   0.45 kB │ gzip:  0.33 kB
dist/assets/index-xGKTGKJm.css    1.23 kB │ gzip:  0.49 kB
dist/assets/index-B5SmAuEO.js   191.21 kB │ gzip: 60.45 kB
✓ built in 152ms
ACTUAL_EXIT_CODE=0
```

该构建只证明当前前端产物可构建；本轮没有 UI 改动，也没有把 Node Function 测试当作 Deno 验证。

### 3.5 本地开发适配实测

通过 Node 父进程启动 `dev/server.mjs`，只请求本机 `http://127.0.0.1:8000/health`，随后在 `finally` 中终止自己启动的子进程。没有请求 search，因此没有真实文献外网调用。

实际退出码：**0**。

```json
{
  "status": 200,
  "body": {
    "ok": true,
    "version": "0.1.0",
    "search": "configured",
    "compare": "not_configured"
  }
}
```

这证明 Node Request/Response 适配与只注入 search 的组合可运行；不证明 Deno 云端兼容。

### 3.6 完成前最终复跑

报告写入后、完成声明前，重新执行：

```bash
npm test -- tests/search.test.ts tests/handler-search.test.ts && npm test && npm run typecheck && npm run build
```

实际退出码：**0**。结果仍为 focused 2 files/20 tests PASS、full 10 files/57 tests PASS、typecheck 无错误、production build 成功。随后重新计算真实 `dist` 的 SHA-256/gzip，脚本退出码 **0**，文件名、字节数、gzip 字节数与第 4 节表格完全一致。

## 4. 当次构建产物与资源预算

构建身份：`productName = 研伴`，`APP_VERSION = 0.1.0`。

使用 Node inline script 对真实 `dist` 递归执行 `readdir`/`readFile`，以 `createHash('sha256')` 和 `gzipSync` 重新测量。脚本实际退出码：**0**。

| 文件 | 字节 | gzip 字节 | SHA-256 |
|---|---:|---:|---|
| `dist/assets/index-B5SmAuEO.js` | 191212 | 59790 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |
| `dist/assets/index-xGKTGKJm.css` | 1231 | 497 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |
| `dist/index.html` | 457 | 332 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |

按上述统一 `gzipSync` 实测口径：

- 首屏初始 JS：**59,790 字节 gzip**，低于 200 KiB（204,800 字节）。
- 当前全部首屏文件合计：**60,619 字节 gzip**，低于 350 KiB（358,400 字节）。
- Vite 日志中的 gzip 数值来自其自身统计口径；预算复核统一采用表中脚本读数，没有混用旧构建指纹。

## 5. 文件清单

### 新增生产/开发文件

- `D:/AIC智能体互联/code/yanban-studyhack/functions/providers/search.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/providers/parsers.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/handler.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/config.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/index.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/dev/server.mjs`

### 新增测试

- `D:/AIC智能体互联/code/yanban-studyhack/tests/search.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/handler-search.test.ts`

### 修改配置

- `D:/AIC智能体互联/code/yanban-studyhack/package.json`
  - 仅增加 `"dev:function":"node dev/server.mjs"`。
- `D:/AIC智能体互联/code/yanban-studyhack/tsconfig.json`
  - 仅增加 `allowImportingTsExtensions: true`，供显式 `.ts` import 在 `noEmit` 严格检查下使用；既有 Deno-only `functions/index.ts` exclusion 保持不变。

### 本报告

- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-report.md`

未修改 `package-lock.json`，未修改前序 core 算法、src UI、旧仓或无关文件。

## 6. 自审：逐项对照简报

| 要求 | 实现与证据 | 结论 |
|---|---|---|
| 固定三个上游 | `search.ts` 仅构造 Crossref `/works`、OpenAlex `/works`、arXiv `/api/query`；测试逐字断言 origin+pathname | 已满足（Node 范围） |
| query trim 后 1–120 | provider 与 handler 均验证；空值和 121 字符测试证明 fetch/search 未执行 | 已满足 |
| 每源最多 12、合并最多 12 | parser/provider 均截断，最终 `mergePapers(...).slice(0, 12)`；13 条 Crossref 夹具最终为 12 | 已满足 |
| 每源 8 秒、整体 12 秒 | 每源独立 `AbortController`，整体 controller/deadline；fake timers 分别推进 8,000/12,000 ms | 已满足 |
| `Promise.allSettled` 部分失败 | 按固定 provider 顺序汇总 settled 结果；429+timeout+200 负控通过 | 已满足 |
| 使用既有 Paper/mergePapers | 未重定义 Paper；每个 provider record 使用既有 shape 和 `paperKey`，最终调用 `mergePapers` | 已满足 |
| 三种解析与字段限长 | OpenAlex inverted index、Crossref JATS/entity、受信 arXiv Atom；标题、摘要、作者、DOI、URL、ID 和数量均有限长/限量 | 已满足 |
| arXiv 解析失败不是空成功 | 非 Atom、entry 结构不完整或不受信 entry 抛错，由 `allSettled` 归入 arxiv failedSources | 已满足 |
| 共享 Handler 契约 | `CompareInput`、`QuotaStatus`、`HandlerDeps`、`Handler`、`CreateHandler` 按简报定义；未实现 compare 路由 | 已满足 |
| health 精确、安全、零调用 | 默认和 configured 两臂均断言精确 JSON，并断言 search/compare/quota/now 全未调用 | 已满足 |
| search 缺省依赖负控 | 仅实际请求 search 时返回 503 `service_not_configured`；health 仍 200 | 已满足 |
| GET search 不调用模型/数据库 | 路由只读取 `deps.search`；测试注入 compare/quota spies 并断言零调用 | 已满足 |
| Deno 薄入口 | `functions/index.ts` 只组合 `searchAll`、`createHandler` 和 `Deno.serve`，本地 typecheck 排除 | 结构满足；运行时未验证 |
| 本地 dev 只注入 search | `dev/server.mjs` 绑定 `127.0.0.1:8000`，无模型、无本地无限配额；health 实测 compare not_configured | 已满足（Node） |
| 测试零真实外部副作用 | 所有 provider 测试使用 fake fetch/timers；唯一网络请求是本机 health；未调用模型、数据库或云服务 | 已满足 |
| 不扩大范围 | 无 UI、无 GLM、无新依赖、无 Deno 安装、无云资源、无发布、无 Git 初始化/commit/push | 已满足 |

### 代码自审说明

- 所有上游非 2xx、网络拒绝、abort、JSON/XML 解析失败都只进入对应 `failedSources`，不会把原始上游错误正文返回浏览器。
- 整体 deadline 不依赖 fake fetch 遵守 abort signal；即使 fetch 永久 pending，也有独立 12 秒返回路径。
- handler 对未预期注入异常只返回稳定 `internal_error`；测试包含“secret upstream response”不泄漏负控。
- `dev/` 被 tsconfig 和前端发布包排除；真实 `dist` 清单中没有 Function、dev server、Secret 或数据库文件。
- 没有为 Task 7 预留任何运行时模型调用或配额旁路，只保留简报要求的 TypeScript 共享类型。

## 7. 未验证项与关注点

1. **Deno 运行时与 Qoder Sites Function 云端兼容性未验证。** 按约束未安装 Deno，未部署；`functions/index.ts` 的薄组合只经过源码自审，未经过 Deno typecheck/runtime。
2. **真实 Crossref/OpenAlex/arXiv 可达性与真实响应兼容性未验证。** 本轮刻意禁止真实外网；所有响应均为受控小夹具。云端首次发布前仍需按后续任务逐源实测。
3. **本地 dev 仅实测 health。** 没有通过本地 dev 发起真实 search，避免外网调用；search 行为由直接调用同一 `createHandler`/`searchAll` 的单元测试覆盖。
4. **未做浏览器/UI 验收。** 本任务没有 UI 改动，生产构建与资源测量不替代后续 Task 8–11/15 的真实浏览器验收。
5. **compare/GLM/quota 故意未实现。** health 正确报告默认或只有 search 时的 `compare: not_configured`；这不是遗漏，而是 Task 6 边界。
6. **无云端、数据库、Secret、公开访问或发布验证。** 未创建资源、未设置 Secret、未改变公开访问，也未声称 HTTP/云端功能可用。

---

# Fix round 1 — 超时部分成功、Atom 结构校验与 Crossref 标题

日期：2026-11-06  
简报：`task-6-fix-1-brief.md`  
基线：`task-6-head`  
本轮范围：只动 Task 6 provider/tests 与本追加报告；未改前序 core 算法，未加 UI、依赖或 Deno，未发起任何真实外网/模型/数据库/云请求。

## F1. 基线自证

动手前用 Node `hashlib` 等价的 SHA-256 逐文件比对工作树与 `task-6-head.sha256`：`checked 43 mismatch 0`（脚本退出码 0）。  
基线 focused 复跑：`npm test -- tests/search.test.ts tests/handler-search.test.ts` → 2 files / 20 tests PASS，退出码 **0**。

## F2. 处置的三项 Important 与一组 Minor

| 发现 | 根因 | 处置 |
|---|---|---|
| Important 1 超时丢已成功源 | `Promise.race([Promise.allSettled(requests), deadline])` 里 deadline 一旦赢就整体丢弃 settled 结果，返回 `{papers: [], failedSources: 全部三源}` | 改为每个 provider 单独与共享 deadline 竞速，再交给一次 `Promise.allSettled` 观察；已 fulfilled 的 provider 保留论文，只有仍在 pending 的强制落为失败 |
| Important 2 畸形 Atom 变空/部分成功 | 只校验 `<feed>` 命名空间与 `</feed>` 存在，不校验标签是否闭合配平 | 新增 `assertBalancedAtom` 最小配平校验（剥 XML 声明/注释/CDATA，栈匹配命名空间与自闭合标签），在抽取 entry 之前执行 |
| Important 3 Crossref 标题残留 JATS | 标题路径只做 `decodeEntities`，未走去标记 | 标题改为复用既有 `cleanMarkup(titleValue, MAX_TITLE)`；摘要路径一行未动 |
| Minor 覆盖缺口 | 行为已实现但无回归钉子 | 新增 5 条 characterization 断言（见 F5） |

### 实现后的关键代码（`functions/providers/search.ts`）

```ts
const deadline = new Promise<never>((_resolve, reject) => {
  timer = setTimeout(() => { overall.abort(); reject(new Error('upstream_timeout')) }, 12_000)
})
// ...
const settled = await Promise.allSettled(requests.map(request => Promise.race([request, deadline])))
```

## F3. RED 证据（同一份最终测试文件跑在还原后的 task-6-head 实现上）

为得到可归因的 RED，先用 `cp` 把两个生产文件还原为 `task-6-head` 副本（改前的固定版本先备份到 `/tmp`），跑完 RED 再按 SHA-256 校验还原（`16f49033…` / `67d26b78…`，与修复后备份逐字节一致）。

### F3.1 分步 RED（每次只加一项负控，边加边跑）

| 步骤 | 命令 | 退出码 | 实测 |
|---|---|---:|---|
| 只加 Important 1 负控 | `npm test -- tests/search.test.ts` | **1** | `1 failed \| 8 passed (9)` |
| 再加 Important 2、3 负控 | `npm test -- tests/search.test.ts` | **1** | `4 failed \| 8 passed (12)` |
| 再加 Minor characterization | `npm test -- tests/search.test.ts tests/handler-search.test.ts` | **1** | `4 failed \| 24 passed (28)` —— 4 条新增 characterization 当场即绿 |

### F3.2 最终负控对旧实现的 RED（完整记录）

命令：`npm test -- tests/search.test.ts tests/handler-search.test.ts` → 退出码 **1**，`4 failed | 25 passed (29)`。

1. **Important 1** `tests/search.test.ts:273`  
   `AssertionError: expected [] to have a length of 1 but got +0`  
   旧实现在 12 秒时把已返回论文的 OpenAlex 一并丢弃。
2. **Important 2（parser 级）** `tests/search.test.ts:155`  
   `AssertionError: expected [Function] to throw an error / - Expected: null + Received: undefined`
3. **Important 2（search 级）** `tests/search.test.ts:345`  
   `expected { papers: [], failedSources: [] } to deeply equal { papers: [], failedSources: ['arxiv'] }`  
   即畸形 Atom 被当成空成功，arXiv 未进入 `failedSources`。
4. **Important 3** `tests/search.test.ts:127`  
   `expected 'Deep <jats:italic> Reinforcement </ja…' to be 'Deep Reinforcement & Planning'`  
   实际值：`Deep <jats:italic> Reinforcement </jats:italic> & Planning`（实体已解、标记未去）。

### F3.3 两种畸形 Atom 形状分别被旧实现接受的直接读数

因单条用例首个断言即失败会遮住第二个形状，另用一次性 Node 探针直接 import `task-6-head` 快照里的 `parsers.ts` 实测（脚本退出码 **0**，探针文件已删除）：

```text
OLD_IMPL_RESULT shape1_broken_only: ACCEPTED papers=0 titles=[]
OLD_IMPL_RESULT shape2_entry_then_broken: ACCEPTED papers=1 titles=["Reflexion & Learning"]
```

即形状 1 得到空成功、形状 2 得到部分成功，两者都必须改为 `invalid_arxiv_atom` 抛错。

## F4. GREEN 证据

### F4.1 逐项归因（修复后逐条单跑）

```text
TEST=[keeps already fulfilled providers]                 RC=0  Tests 1 passed | 14 skipped (15)
TEST=[rejects structurally malformed Atom]               RC=0  Tests 1 passed | 14 skipped (15)
TEST=[marks namespaced but structurally malformed]       RC=0  Tests 1 passed | 14 skipped (15)
TEST=[removes JATS markup from Crossref titles]          RC=0  Tests 1 passed | 14 skipped (15)
```

### F4.2 focused 组合

`npm test -- tests/search.test.ts tests/handler-search.test.ts` → 退出码 **0**。

```text
✓ tests/handler-search.test.ts (14 tests)
✓ tests/search.test.ts (15 tests)
Test Files  2 passed (2)
Tests       29 passed (29)
```

## F5. Minor 覆盖收口（characterization，非行为 RED）

简报第 46–54 行把这三类列为"characterize already-present behavior and may pass immediately"。实测它们在旧实现上就绿（F3.2 的 `25 passed` 里包含它们），因此**明确标注为覆盖补充 / 回归钉子，不是被修复的行为**：

| 落点 | 钉住既有行为 |
|---|---|
| `tests/search.test.ts:174` | Crossref 标题 1 000、摘要 12 000、作者 50、URL 2 048、DOI 限长；OpenAlex 作者 50、摘要 12 000、缺 DOI 为 `null`；arXiv 作者 50；不受信 entry URL（`https://evil.example/abs/…`、`https://arxiv.org/abs`）抛 `invalid_arxiv_entry` |
| `tests/search.test.ts:352` | `searchAll` 经 `mergePapers` 赋 canonical `key`（`doi:10.1000/shared`）并按 DOI 跨源去重：Crossref `10.1000/Shared` 与 OpenAlex `https://doi.org/10.1000/shared` 折叠为 1 篇，保留摘要更长的一条 |
| `tests/handler-search.test.ts:105` | 121 字符 query → 400 `invalid_input`，且 `deps.search` 未被调用 |
| `tests/handler-search.test.ts:113` | 120 字符边界仍 200 并原样透传（为上一条补的分界） |
| `tests/search.test.ts:159` | Important 2 新校验的**正向对照**：含 XML 声明、注释、前缀命名空间、自闭合 `<link/>`、带引号属性与编码实体的真实 arXiv Atom 形状仍解析出 1 篇，证明新校验没有过严 |

## F6. 最终验证（简报第 58–65 行指定命令，修复态一次性跑完）

| # | 命令 | 退出码 | 实测摘要 |
|---:|---|---:|---|
| 3 | `npm test -- tests/search.test.ts tests/handler-search.test.ts` | **0** | 2 files passed / **29 tests passed** |
| 4 | `npm test` | **0** | **10 files passed / 66 tests passed**（本轮前为 57，净 +9） |
| 5 | `npm run typecheck` | **0** | `tsc --noEmit` 无输出、无错误 |
| 6 | `npm run build` | **0** | `16 modules transformed`，`✓ built in 97ms` |

另跑原 Task 6 简报的合闸命令 `npm test -- tests/search.test.ts tests/handler-search.test.ts && npm run typecheck` → 退出码 **0**。

本章写入后，对交付态整树重跑上表四条命令做最终背书，退出码依次为 **0 / 0 / 0 / 0**（focused `29 passed`、full `10 files / 66 passed`、`tsc --noEmit` 无错误、`✓ built in 108ms`）。上表读数即来自该交付态，不给旧状态背书。

### 本轮真实 dist 产物（构建身份：`productName = 研伴`，`APP_VERSION = 0.1.0`）

用一次性 Node 脚本对 `dist` 递归 `readFile` + `createHash('sha256')` + `gzipSync` 重新测量，脚本退出码 **0**：

| 文件 | 字节 | gzip 字节 | SHA-256 |
|---|---:|---:|---|
| `dist/assets/index-B5SmAuEO.js` | 191212 | 59790 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |
| `dist/assets/index-xGKTGKJm.css` | 1231 | 497 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |
| `dist/index.html` | 457 | 332 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |

首屏初始 JS **59 790 B gzip** < 200 KiB；全部首屏 **60 619 B gzip** < 350 KiB。三个指纹与第 4 节 round 0 完全一致——本轮只改 `functions/` 与 `tests/`，前端模块图未变，这是预期结果而不是复用旧读数（测量对象是本轮 `npm run build` 刚写出的 `dist`）。

## F7. 改动文件

| 文件（绝对路径） | 行数变化 | 内容 |
|---|---|---|
| `D:/AIC智能体互联/code/yanban-studyhack/functions/providers/search.ts` | 77 → 78（+5/−4） | deadline 由"整体赢则丢弃"改为逐 provider 竞速 |
| `D:/AIC智能体互联/code/yanban-studyhack/functions/providers/parsers.ts` | 150 → 173（+24/−1） | 标题走 `cleanMarkup`；新增 `assertBalancedAtom` 并在抽取 entry 前调用 |
| `D:/AIC智能体互联/code/yanban-studyhack/tests/search.test.ts` | 192 → 385（+193/−0） | 4 条行为负控 + 4 条覆盖钉子 + 1 条正向对照；既有 8 条测试一行未删未改（`-0` 可核） |
| `D:/AIC智能体互联/code/yanban-studyhack/tests/handler-search.test.ts` | 111 → 126（+15/−0） | 2 条 query 长度边界覆盖 |
| `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-report.md` | 追加本章 | 本轮证据 |

改完后再次对 `task-6-head.sha256` 全量比对：只有上表 4 个源/测试文件不同，`package.json`、`tsconfig.json`、`src/**`、core、dev、scripts 全部零改动；未新增依赖，`tests/` 目录无残留临时文件。

## F8. 自审

- **简报逐条对账**：Important 1 保留了 8 秒单源 `AbortController`（该段代码一行未动）、12 秒上限（旧用例"fetch 忽略 abort 时三源全失败仍在 12 秒返回"仍绿，等价于"没有变成等所有 fetch"）、固定来源顺序（`settled` 按 `providers[index]` 归因）与零未处理拒绝；没有"只是等所有 pending fetch"，也没有删掉整体 deadline。Important 2 保留了 Atom 命名空间与 `https://arxiv.org/abs/...` 受信检查，只在其前面加配平门。Important 3 摘要路径未动，`cleanMarkup` 语义不变。
- **"零未处理拒绝"这条断言不是装饰**：新用例里 `process.on('unhandledRejection')` 捕获在测前用一次性植入验证过会开火——植入臂（裸 `Promise.reject` 且全链无 handler）记录到 `planted_leak`，对照臂（handler 已挂）为 0；scratch 文件随后删除。附带量到一个机制事实：`Promise.race` 自身的结果 promise 若不接住，也会被记为未处理拒绝，因此 race 结果必须进 `allSettled`（现实现正是如此）。
- **新校验的失败方向是 fail closed**：`<!DOCTYPE ...>`、未闭合标签、错配闭合、正文里裸 `<` 都判 `invalid_arxiv_atom` → arXiv 进 `failedSources`，最坏是这一源没结果，不会产出错论文，也不会把畸形响应当成功。
- **没有越界**：无 Git 初始化/commit/push、无子代理派发、无真实 provider 流量、无模型/数据库/云操作、无 Deno 安装、无 UI、无新依赖、未改前序 core 算法。
- **RED 的可归因性**：分三次增量添加负控，每项都能对应到唯一失败断言；最后一轮用还原到快照生产文件的方式，让最终态测试文件对旧实现整组跑红（F3.2），排除"是后来加的改动让它变红"的混淆。

## F9. 已知限制与关注点

1. **`assertBalancedAtom` 刻意不是完整 XML 解析器。** 它不校验前缀是否声明、不解析内部实体、把引号属性值里的 `>` 当标签结束、并拒绝正文中的裸 `<`（合法 XML 本就必须转义，故对真实 arXiv 无影响）。只覆盖简报要求的 Atom 形状，未声称 XML 规范级完备。
2. **真实 arXiv 响应兼容性仍未实测。** F5 的正向对照是按已知 arXiv Atom 形状手工构造的夹具，不是实时抓取；本轮禁止真实外网。云端首次发布前仍需逐源实跑一次，重点验配平门对真实 `<summary>`/`<link>` 不误杀。
3. **12 秒/8 秒行为只在 Vitest fake timers 下验证。** 没有真实网络与真实时钟下的超时观测。
4. **Deno 与 Qoder Sites Function 运行时兼容性仍未验证**（与 round 0 相同）：未安装 Deno、未部署，`functions/index.ts` 只经源码自审。
5. **Crossref JATS 标题夹具为合成数据。** `<jats:italic>` 形状取自 Crossref 常见写法，未使用真实 API 响应。
6. **compare / quota / 数据库 / Secret / 公开访问 / 发布**依旧不在本轮范围，也未做任何相关声明。
7. **未做浏览器/UI 验收**：本轮零前端改动，构建与资源读数只证明产物可构建、预算仍满足，不替代 Task 8–11/15 的真实浏览器验收。

