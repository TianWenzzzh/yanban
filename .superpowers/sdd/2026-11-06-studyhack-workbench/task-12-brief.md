# Task 12 简报：数据库唯一每日配额槽

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 12，行 959–1018）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`（§11 每日配额槽，行 307–339；§9.2 compare 契约）
- Base snapshot：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-11-head`（清单 `task-11-head.sha256`；动手前从项目根跑 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-11-head.sha256` 核对，全 OK 才许编辑）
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
- UI 完成必须包含真实构建产物的浏览器验收和代理目视截图。（本任务无 UI 改动，不适用浏览器验收；不得改 src/。）
- 不自动 `git commit`、`git push`、论坛发帖或公网发布；检查点只保存证据。
- 创建 Sites/Functions/数据库、设置 Secret、改变公开访问、云端发布均须逐步取得用户授权。
- 不开启 QCA/QODER_PAT，不安装 Deno；没有 Deno 时如实保留云端兼容性验证。

## 计划 Task 12 原文

### Task 12: 数据库唯一每日配额槽

**Files:**
- Create: `functions/platform/quota-store.ts`, `database/schema.sql`
- Modify: `functions/quota.ts`, `functions/index.ts`
- Test: `tests/quota.test.ts`, `tests/quota-store.test.ts`

**Interfaces:**
- Produces: `claimDailyQuota(store, day, limit)`、`createQuotaStore(db)`；线上入口将其包装为 `Quota.claim(day, limit)`。

- [ ] **Step 1: 写并发上限与未知结果失败测试**

使用具备唯一键冲突语义的内存 store，并发 3 次、上限 2，fake model 计数必须等于 2。`listClaimed` 抛错、insert 结果未知、连续冲突三种情况均不得调用模型。另测只有已用槽集合达到上限才返回 `quota_exhausted`。

- [ ] **Step 2: 实现不依赖事务的配额算法**

```ts
export type QuotaStore = {
  listClaimed(day: string, limit: number): Promise<number[]>
  claim(day: string, slot: number): Promise<boolean>
}

export async function claimDailyQuota(store: QuotaStore, day: string, limit = 60) {
  for (let attempt = 0; attempt < 3; attempt += 1) {
    let claimedSlots: number[]
    try { claimedSlots = await store.listClaimed(day, limit) }
    catch { return 'unavailable' as const }
    const used = new Set(claimedSlots)
    const slot = Array.from({ length: limit }, (_, i) => i + 1).find(value => !used.has(value))
    if (!slot) return 'exhausted' as const
    let claimed: boolean
    try { claimed = await store.claim(day, slot) }
    catch { return 'unavailable' as const }
    if (claimed) return 'claimed' as const
  }
  return 'unavailable' as const
}
```

`day` 只能由服务端生成 `YYYY-MM-DD`，slot 为 1–60 整数。读取与插入不是事务，但唯一 `(day,slot)` 决定最多 60 个成功占用。

- [ ] **Step 3: 写受支持迁移 SQL**

```sql
CREATE TABLE app.compare_quota (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  day text NOT NULL,
  slot integer NOT NULL,
  claimed_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (day, slot)
);
CREATE INDEX compare_quota_day_idx ON app.compare_quota (day);
```

`createQuotaStore(db)` 用 `.select('slot').eq('day', day).limit(limit)` 读取；用 `insertIfAbsent({ day, slot }, { onConflict: 'day,slot' }).select('id')` 占用，返回行才为 true，空数组为 false 冲突。查询或插入返回 error 时由 store 抛出，`claimDailyQuota` 统一映射为 unavailable；不得把 error 当 false 继续尝试。不得在本地创建 `functions/_qoder/`。

- [ ] **Step 4: 验证**

Run: `npm test -- tests/quota.test.ts tests/quota-store.test.ts`  
Expected: 并发、冲突和未知写入负控全部 PASS；迁移 SQL 不使用 CHECK、RPC、DML 或不受支持类型。

## 控制器裁决（派发前写定，逐条绑定）

**R12-1（主键形态）**：规格 §11.1 写「主键 (day, slot)」，计划 SQL 用 `id uuid PRIMARY KEY` + `UNIQUE (day, slot)`。两者对 `(day,slot)` 的唯一性等价；`insertIfAbsent` 的 `onConflict:'day,slot'` 命中的正是该唯一约束，冲突语义不变。官方 function-backend 示例（notes 表）同为 uuid PK + 业务唯一键形态。**保留计划 SQL 逐字不改**。代价（若错）：无实质差异；uuid id 还是 `.select('id')` 返回行判定所需。

**R12-2（index.ts 接线延期到 Task 16）**：计划 Files 列了 Modify `functions/index.ts`、Interfaces 说「线上入口将其包装为 Quota.claim」，但**本任务不得把 compare/quota 接进 index.ts**。理由：
1. 模型 Secret `GLM_API_KEY` 到 Task 16 Step 3 才由用户在平台安全输入配置。现在接线后，每个匿名 compare 会先占掉一个配额槽、再在 `compareWithGlm` 里因无 key 抛 `service_not_configured`（functions/providers/glm.ts:133–134）——槽被烧掉而模型从未可用，违反规格 §11.2 第 6 条「模型失败不释放槽」的保守口径；health 还会谎报 compare configured。
2. 平台 SDK 模块（官方形态为部署时生成的 `functions/_qoder/backend.mjs` 之 `createDatabaseClient()`）本地不存在且禁止本地创建；云资源/迁移/Secret 全部在 Task 16 授权闸门之后。
3. index.ts 现有注释（Task 6/7 落盘）本就声明 compare 在「Task 12 的数据库适配器**与模型 Secret**」就绪前保持未配置。
因此本任务对 index.ts **只更新注释**：把「Task 12 的数据库适配器」改为指向已交付的 `functions/platform/quota-store.ts`，并写明接线发生在 Task 16（平台注入 SDK + Secret 配置 + 云端配额负控之后），包装形态为 `quota: { claim: (day, limit) => claimDailyQuota(createQuotaStore(db), day, limit) }`。`Deno.serve(createHandler({ search: ... }))` 一行不动。Task 16 简报会承接真正的接线。代价（若错）：接线晚一个任务落地；Task 16 补一行注入即可，无返工。

**R12-3（SDK 形状已对官方文档核实，结构化类型）**：平台注入 SDK 的调用形状以官方 sites-building 资产为准（控制器 2026-11-07 现读）：
- 参考件：`D:/Qoder CN/.qoder-versions/0.5.5/resources/extensions/qoder.sites/dist/plugin/skills/sites-building/assets/function-backend/dev/local.mjs:23–49`（官方本地 fixture 的 db 形状）与 `assets/function-backend/routes.mjs:60`（生产用法）。
- 链式 thenable：`db.from(table).select(columns).eq(key, value).limit(n)` 与 `db.from(table).insertIfAbsent(row, { onConflict: 'col1,col2' }).select(columns)`，await 结果 `{ data: Row[], error: null | {…} }`。
- **冲突 = `{ data: [], error: null }`**（官方 fixture local.mjs:36：冲突键已存在时返回空数组）；成功插入返回含新行的数组。error 非 null 或传输抛错都不是冲突，store 必须抛出。
- `quota-store.ts` 用**结构化的最小 db 接口类型**（本文件内定义，形如 `QuotaDb`：`from(table: string)` 返回带 `select/eq/limit/insertIfAbsent` 的 thenable 查询），不 import 任何平台模块、不 import npm 包。测试注入符合该形状的 fake db。这样本地可测、云端由平台注入的真实 client 直接满足形状。
- 参考件只读，不得复制进项目；不得在本地创建 `functions/_qoder/`。

**R12-4（落点与包装）**：`QuotaStore`、`claimDailyQuota`、`createQuotaStore` 全部放 `functions/platform/quota-store.ts`。`functions/quota.ts` 保留既有 `Quota` 类型别名与 `localUnlimitedQuota`（本地测试专用，线上入口永不接线——现有注释保留），新增包装工厂 `createDailyQuota(store: QuotaStore): Quota`，实现为 `{ claim: (day, limit) => claimDailyQuota(store, day, limit) }`。tsconfig 已 exclude `functions/platform` 与 `functions/index.ts`（Task 1 落盘），Vitest 不受该 exclude 影响，tests 直接 import `../functions/platform/quota-store` 即可；不得改 tsconfig。

**R12-5（测试口径细化）**：
- 并发负控必须走**真实路由**：`createHandler({ compare: fakeModel, quota: createDailyQuota(内存store), now: 固定 })`，并发 3 个合法 compare 请求、`claimDailyQuota` 上限 2（直接传 limit=2 或等价构造），fake model 计数 === 2，第三个响应 429 `quota_exhausted`。内存 store 必须具备唯一键冲突语义（同一 `(day,slot)` 第二次 claim 返回 false，不得用永远成功的假 store）。
- 三种不得调用模型的负控：`listClaimed` 抛错 → unavailable；insert 结果未知（store.claim 抛错，模拟写入结果不可知）→ unavailable；连续冲突（claim 三次都返回 false）→ unavailable。每种都断言 fake model 零调用，且经真实路由时响应 503 `quota_unavailable`。
- **error ≠ 冲突**：fake db 返回 `{ data: null, error: {…} }` 时 store 必须抛出（listClaimed 与 claim 两侧各测），不得映射成 false/空数组继续尝试。
- exhausted 语义：只有已用槽集合覆盖 1..limit 全部槽才返回 exhausted；部分占用（如 limit=3 已占 {1}）必须成功占到空闲槽。
- store 层单测（tests/quota-store.test.ts）：插入成功 → true；冲突（data:[]）→ false；error → 抛；listClaimed 提取 slot 数组并受 limit 约束；`insertIfAbsent` 收到的 row 只含 `{day, slot}`（id/claimed_at 由 SQL 默认值生成，不得在代码里 supply）。
- `day` 由服务端生成：handler 已用 `utcDay(deps.now())`（functions/handler.ts:139–141,169），测试用固定 now 断言传给 store 的 day 是 `YYYY-MM-DD`；客户端请求体无法影响 day/limit。
- 默认 limit=60 与 `DAILY_COMPARE_LIMIT`（functions/config.ts:4）一致；算法代码逐字采用计划 Step 2 的实现，不做「改进」。

**R12-6（SQL 合规核对）**：database/schema.sql 逐字采用计划 Step 3 的 SQL。控制器已对照官方受支持子集（sites-building/references/database-migration.md「Supported SQL」）核实：类型 uuid/text/integer/timestamptz 均在列；默认值 `gen_random_uuid()`/`now()` 是仅有的两个固定 builtin；UNIQUE/PRIMARY KEY/NOT NULL 受支持；plain `CREATE INDEX ... ON app.<table> (<col>)` 无 ASC/DESC/表达式/谓词、索引名不带 schema 前缀。无 CHECK、无 RPC、无 DML、无 GRANT/RLS。报告里引用该核对结论；云端 apply 与 accessPolicies 属 Task 16，本任务不触碰任何云工具。

## 当前接口现状（动手前先读这些文件）

- `functions/handler.ts`：`HandlerDeps.quota: { claim(day: string, limit: number): Promise<QuotaStatus> }`；`QuotaStatus = 'claimed' | 'exhausted' | 'unavailable'`；compare 路由已实现「占槽成功才调模型」：claim 抛错 → 503 quota_unavailable；exhausted → 429 quota_exhausted；非 claimed → 503 quota_unavailable（:166–179）。**handler.ts 一字不动。**
- `functions/quota.ts`（13 行）：`export type Quota = HandlerDeps['quota']`；`localUnlimitedQuota`（claim 恒 claimed，仅本地测试/开发）。
- `functions/index.ts`（9 行）：`Deno.serve(createHandler({ search: query => searchAll(query) }))`；compare 有意未接线（见 R12-2）。
- `functions/config.ts`：`DAILY_COMPARE_LIMIT = 60`、`GLM_MODEL = 'glm-4-flash'`。
- `tests/handler-compare.test.ts`：既有配额边界测试用 `providerDeps(claimResult)` 形状（vi.fn mock）；新测试不得改动既有文件，风格可参考。
- `tests/compare-fixtures.ts`：`compareRequest()`、`validCompareBody()` 等现成夹具，并发负控直接复用。

## 文件白名单（超出即违规）

- 新建：`functions/platform/quota-store.ts`、`database/schema.sql`、`tests/quota.test.ts`、`tests/quota-store.test.ts`
- 修改：`functions/quota.ts`（保留既有导出，仅新增 createDailyQuota 与必要 import）、`functions/index.ts`（**仅注释更新**，R12-2；`Deno.serve` 行一字不动）
- 只读：`functions/handler.ts`、`functions/config.ts`、`functions/core/**`、`functions/providers/**`、`src/**`、`e2e/**`、其余 tests、tsconfig、package.json、docs、.qoder
- 禁止：创建 `functions/_qoder/`；安装任何依赖；任何云操作（Sites/迁移/Secret/发布）；任何 git 命令；改动旧仓。

## TDD 与证据 hygiene（硬要求）

- RED 先行：先写 tests/quota.test.ts 与 tests/quota-store.test.ts，运行 `npm test -- tests/quota.test.ts tests/quota-store.test.ts` 捕获失败（模块不存在/断言失败），日志落 `artifacts/2026-11-07-task-12-red/`（先 mkdir -p）。失败原因必须是功能缺失，不是语法错误。
- GREEN：实现后同命令全 PASS，日志落 `artifacts/2026-11-07-task-12/`；两轮绝不共目录，历史证据目录一个字节不许覆盖。
- 每条命令记录退出码（`ec=$?; ...; exit $ec` 自己接住，别信管道末端）。日志重定向设 `PYTHONUTF8=1` 不适用（纯 node），但中文输出注意控制台编码：日志文件用 UTF-8。
- 终检（报告前跑一遍完整）：`npm test`（全量）与 `npm run typecheck`，日志与 RC 落 GREEN 目录。本任务无 UI 改动：不需要 build/浏览器/截图；不得为「顺手」跑 e2e 套件。
- 报告区分实测/推断/未验证：云端真实 DB 行为（RLS/迁移 apply/真实并发）属**未验证**，留待 Task 16 授权后实测；本地 fixture 只证明应用行为（官方 database.md 同口径）。

## 报告契约

- 完整报告写 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-12-report.md`：实现内容、测试与结果、TDD 证据（RED 命令+失败输出摘要+为何是预期失败；GREEN 命令+通过输出）、文件清单、白名单自查（对照 base 清单说明只动了白名单文件）、SQL 合规核对、自审发现、遗留 concerns。
- 回话只给（15 行内）：**Status:** DONE | DONE_WITH_CONCERNS | BLOCKED | NEEDS_CONTEXT；变更文件清单；一行测试摘要（如「quota 18/18 + 全量 N/N，typecheck RC=0」）；concerns；报告路径。
- 遇到规格/计划矛盾或不确定：**停下来在回话里问**，不猜。