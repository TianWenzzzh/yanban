# Task 12 独立评审：数据库唯一每日配额槽

- 评审者：独立任务评审（只读；无 git；无子代理；未改动任何项目源文件）
- 项目根：`D:/AIC智能体互联/code/yanban-studyhack/`
- 输入：task-12-brief.md（R12-1…R12-6）、task-12-report.md、task-12-review-package.diff
- 方法：静态逐字核对活文件 vs 计划/简报 + base 快照 diff + SHA-256 清单 join + 证据日志核验（未重跑测试，优先静态）

## VERDICT A（规格符合）：**APPROVED**
## VERDICT B（任务质量）：**APPROVED**

P1 = 0 ｜ P2 = 1（信息性，非阻断，云端未验证已披露）｜ nit = 2

---

## 逐项裁定（11 条 load-bearing）

### 1. claimDailyQuota 逐字计划 Step 2 — PASS [P1 核验通过]
`functions/platform/quota-store.ts:32-46` 与简报 Step 2 算法块（brief:49-63）逐字一致：
`limit = 60` 默认；`for (attempt 0..2)`；`listClaimed` try/catch→`unavailable`；`new Set` + `Array.from({length:limit},(_,i)=>i+1).find(!used.has)`；`if (!slot) return 'exhausted'`；`claim` try/catch→`unavailable`；`if (claimed) return 'claimed'`；循环末 `return 'unavailable'`。无任何「改进」。

### 2. error ≠ conflict（两侧）— PASS [P1 核验通过]
`createQuotaStore.listClaimed`（:55-59）：`if (result.error) throw new Error('quota read failed')`，其后才 `(result.data ?? []).map(...)`。
`createQuotaStore.claim`（:60-65）：`if (result.error) throw new Error('quota write failed')`，其后 `(result.data ?? []).length > 0`。
冲突特指 `{data:[],error:null}`→`length 0`→false（:64）；error 非 null 一律抛出，绝不当 false/空数组重试 past。store 单测两侧各覆盖 error→抛 + 传输 reject→抛（tests/quota-store.test.ts:402-410,426-434）。

### 3. Fail-closed + handler 未动 — PASS [P1 核验通过]
`functions/handler.ts` 与 base 快照 `diff` RC=0（字节一致）。集成路径：claim 抛错→`failure('quota_unavailable')`（handler.ts:170-171，503）；`exhausted`→429（:173）；非 claimed→503（:174）；占槽成功才 `deps.compare`（:175-176）。store 抛出的 Error 经 claimDailyQuota→unavailable，handler 只回稳定码，不泄露原始 message。

### 4. 上限真正有界 + 变异自证 — PASS [P1 核验通过]
- 活文件 `if (!slot) return 'exhausted' as const`（quota-store.ts:39）确为原值，**非**变异 `claimed`。
- `sha256sum -c artifacts/2026-11-07-task-12-red/mutation-baseline.sha256` → `functions/platform/quota-store.ts: OK`，RC=0（字节级还原）。
- `artifacts/2026-11-07-task-12-red/mutation.log`：5 failed | 16 passed (21)，5 条恰为上限相关：exhausted-only、default-60、concurrent-limit-2、**真实路由 concurrent（vi.fn() expected 2 got 3）**、wrapper-delegates；7 store 测试 + 3 无模型负控 + 服务端 day 测试仍绿 ⇒ 测试有分辨力。
- `artifacts/2026-11-07-task-12/vitest-post-restore.log`：21 passed (21)；`vitest-full-post-restore.log`：201 passed (15 files)。RED/GREEN/变异三目录分离，无覆盖。
- 唯一 `(day,slot)` 约束（schema.sql:6）+ exhausted 语义共同保证最多 limit 个成功占用。

### 5. 真实路由并发负控 + 内存 store 真冲突语义 — PASS [P1 核验通过]
`tests/quota.test.ts:156-168` memoryStore：`claim` 对已占 slot 返回 `Promise.resolve(false)`，否则 add+true ⇒ **真唯一键语义，非永远成功假 store**。
真实路由测试（:246-262）：`createHandler({compare:fakeModel, quota:createDailyQuota(store), now:固定})`，store 预填 3..60 留 2 空闲（limit=60 的等价 limit-2 构造，R12-5 允许），并发 3 个 `compareRequest()` → `compare` 调用恰好 2×、statuses `[200,200,429]`、第三个 body `{error:'quota_exhausted'}`。变异日志证实此测试在破坏上限时变红（3 次模型调用）。
三条无模型负控均经真实路由（:264-298）：listClaimed 抛错 / claim 抛错 / 三冲突，各断言 503 `quota_unavailable` + `compare` 零调用。

### 6. 服务端生成 day/limit — PASS [P1 核验通过]
`tests/quota.test.ts:300-315`：`compareBodyWith({day:'1970-01-01',limit:999999})`，固定 now=2026-11-07T23:59:59Z，断言 store `seen[0] === {day:'2026-11-07',limit:60}`。handler.ts:169 用 `utcDay(deps.now())` + `DAILY_COMPARE_LIMIT`；`parseCompareInput`（:94-137）根本不读 day/limit 键 ⇒ 客户端无法影响。config.ts:4 `DAILY_COMPARE_LIMIT=60`。

### 7. SQL 逐字 + 受支持子集 — PASS [P1 核验通过]
`database/schema.sql:1-8` 与计划 Step 3（brief:71-78）逐字一致。类型 uuid/text/integer/timestamptz；默认仅 `gen_random_uuid()`/`now()`；UNIQUE/PRIMARY KEY/NOT NULL；plain `CREATE INDEX compare_quota_day_idx ON app.compare_quota (day)`（无 ASC/DESC/表达式/谓词，索引名无 schema 前缀）。无 CHECK/RPC/DML/GRANT/RLS。R12-1 主键形态（uuid PK + UNIQUE(day,slot)）保留。

### 8. R12-2 index.ts 仅注释 + 禁用令牌 — PASS [P1 核验通过]
`Deno.serve(createHandler({ search: query => searchAll(query) }))`（index.ts:10）与 base 字节一致；diff 仅注释行变更；compare/quota 未接线。
对活文件 grep 8 个禁用令牌（`compareWithGlm|providers/glm|localUnlimitedQuota|./quota.ts|GLM_API_KEY|DAILY_COMPARE_LIMIT|compare:|quota:`）→ **No matches**。接线以名词短语 `createDailyQuota(createQuotaStore(db))` 表述（:8），避开 `quota:`/`compare:`。只读 characterization 测试 `tests/handler-compare.test.ts:430-439` 在全量 201/201 中通过（handler-compare 66 tests 绿）。注释准确反映「适配器已交付、接线延期 Task 16」。

### 9. R12-3 结构化类型、零 import — PASS [P1 核验通过]
`quota-store.ts` 全文**无任何 import 语句**；`QuotaResult`(:9-12)/`QuotaQuery`(:15-20)/`QuotaDb`(:23-25) 均本文件内定义。不 import 平台模块、不 import npm 包。thenable 链式形状（select/eq/limit/insertIfAbsent）符合 R12-3 官方 fixture 形状。

### 10. R12-4 落点与包装 — PASS [P1 核验通过]
`QuotaStore`(:27-30)/`claimDailyQuota`(:32)/`createQuotaStore`(:53) 全在 `functions/platform/quota-store.ts`。`functions/quota.ts` 保留 `Quota`(:5) + `localUnlimitedQuota`(:11-13，原注释保留)，仅新增 `import`(:2) 与 `createDailyQuota`(:16-18) = `{claim:(day,limit)=>claimDailyQuota(store,day,limit)}`。`tsconfig.json` 与 base `diff` RC=0（未改）。

### 11. 白名单 2 改 4 建 0 删 — PASS [P1 核验通过]
base 清单(63) join current 清单(67)：
- CHANGED（同路径异 hash）：`functions/index.ts`、`functions/quota.ts`（恰 2）
- CREATED：`database/schema.sql`、`functions/platform/quota-store.ts`、`tests/quota-store.test.ts`、`tests/quota.test.ts`（恰 4）
- DELETED：无（0）
`sha256sum -c current.sha256` RC=0（67 活文件全 OK）。另独立 `diff` 确认 handler.ts/config.ts/tsconfig.json/package.json 与 base 字节一致。所有 base 只读文件（core/providers/src/e2e/其余 tests）hash 未变 ⇒ 零越界。未创建 `functions/_qoder/`。

---

## 质量裁定（VERDICT B）

- **测试断言真实行为**：真实路由负控驱动 `createHandler` + fake model 计数，非 mock 自证；变异自证（5 红，含真实路由 3 次模型调用）确凿钉住上限，非空断言。内存 store 具真冲突语义。APPROVED。
- **无过度设计**：结构化最小 db 类型（QuotaDb/QuotaQuery/QuotaResult）恰当，无投机抽象；算法逐字计划。
- **fail-closed 正确、无吞错、无泄露**：store 抛出→算法 unavailable→handler 稳定码 503，原始 Error message 不外泄；模型失败路径不释放槽（占槽在 compare 之前）。
- **命名/清晰/注释卫生**：index.ts 注释 load-bearing 且准确；quota-store 顶部注释正确描述「唯一约束非事务决定上限」「error 绝不当冲突」。

### 发现清单
- **[P2]（信息性，非阻断）** `createQuotaStore` 用未限定表名 `'compare_quota'`（:56,61），而 SQL 建在 `app.compare_quota`。依赖平台部署时隐式注入 app schema（对齐官方 routes.mjs 生产用法）。此为**云端未验证推断**，报告 §7 已如实披露并留待 Task 16 授权后实测；本地 fixture 不背书云端 DB 行为。不构成本地缺陷，不阻断闭合。
- **[nit]** 新建文件（quota-store.ts、schema.sql、tests/quota.test.ts、tests/quota-store.test.ts）末尾无换行符（diff 标 `\ No newline at end of file`），而 quota.ts/index.ts 有尾换行。纯风格，无功能影响。
- **[nit]** 报告 §1.1 称 quota-store.ts「66 行」，活文件实为 67 行（diff `+1,67`）。报告计数微误，不影响交付物。

---

## 只读命令证据日志（command + RC）

1. `diff base/functions/handler.ts functions/handler.ts` → RC=0（字节一致）
2. `diff base/functions/config.ts functions/config.ts` → RC=0
3. `diff base/tsconfig.json tsconfig.json` → RC=0
4. `diff base/package.json package.json` → RC=0
5. `sha256sum -c artifacts/2026-11-07-task-12-red/mutation-baseline.sha256` → `quota-store.ts: OK`，RC=0
6. base/current 清单 join + comm → CHANGED=2(index.ts,quota.ts)，CREATED=4，DELETED=0
7. `sha256sum -c artifacts/2026-11-07-task-12/current.sha256` → RC=0（67 文件全 OK）
8. Grep index.ts 8 禁用令牌 → No matches found
9. Read 核验：mutation.log(5 failed/16 passed)、red/vitest.log(module-not-found，功能缺失)、post-restore focused(21/21)、post-restore full(201/201,15 files)、typecheck-post-restore(tsc --noEmit 无错误输出)

未重跑测试套件（静态核验已充分；避免覆盖既有证据）。未触碰任何云工具、git、旧仓、子代理。

---

## 结论
11 条 load-bearing 属性全部 PASS，0 个 P1。变异自证真实钉住每日上限，白名单精确 2 改 4 建 0 删，handler/config/tsconfig/package 字节未动，index.ts 仅注释且无禁用令牌。**VERDICT A = APPROVED，VERDICT B = APPROVED。** 唯一 P2 为云端表名 schema 注入推断，已由报告如实披露并合理延期至 Task 16，不阻断本任务闭合。