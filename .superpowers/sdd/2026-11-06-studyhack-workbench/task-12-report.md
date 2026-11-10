# Task 12 报告：数据库唯一每日配额槽

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 12，行 959–1018）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`（§11 每日配额槽；§9.2 compare 契约）
- 简报：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-12-brief.md`（R12-1…R12-6 绑定）
- Base：`task-11-head`（清单 `task-11-head.sha256`，63 文件）
- 执行者：**控制器直接实施**（实施子代理 ageneral-purpose-ece2a1de8b9075fa 启动停滞——0 字节冻结转录 + 5 分钟零写入，TaskStop 后接管；详见 ledger「Controller takeover of Task 12」）。子代理零产出，接管无工作损失。
- 项目非 Git 仓库：全程无 git 命令；检查点用快照 + SHA-256 清单 + 证据目录。
- 状态：**DONE_WITH_CONCERNS**（concerns 均为云端未验证项，属 Task 16 授权后实测，非本地缺陷）

---

## 1. 实现内容

### 1.1 `functions/platform/quota-store.ts`（新建，67 行；末行无尾换行，wc -l 计 66 个换行）

- **结构化最小 db 类型**（R12-3）：`QuotaResult`（`{data: Array<Record<string,unknown>>|null, error:{message?}|null}`）、`QuotaQuery`（链式 thenable：`select/eq/limit/insertIfAbsent`）、`QuotaDb`（`from(table)`）。本文件内定义，**不 import 任何平台模块、不 import npm 包**；云端由平台注入的真实 client 直接满足形状，本地由 fake db 注入。
- **`claimDailyQuota(store, day, limit=60)`**：**逐字采用计划 Step 2 实现**（R12-5 禁止「改进」）。三轮尝试：`listClaimed` 抛错→`unavailable`；已用槽集合覆盖 1..limit→`exhausted`；`claim` 抛错→`unavailable`；`claim` 返回 true→`claimed`；连续三轮冲突→`unavailable`。读取与插入非事务，唯一 `(day,slot)` 约束决定最多 limit 个成功占用。
- **`createQuotaStore(db)`**：
  - `listClaimed`：`db.from('compare_quota').select('slot').eq('day',day).limit(limit)`；`result.error` 非 null→**抛出**；返回 `(data??[]).map(row=>row.slot)`。
  - `claim`：`db.from('compare_quota').insertIfAbsent({day,slot},{onConflict:'day,slot'}).select('id')`；`result.error` 非 null→**抛出**；返回 `(data??[]).length>0`（有行=true 占用成功，空数组=false 冲突）。
  - **error ≠ 冲突**（R12-5）：error 或传输抛错都由 store 抛出，`claimDailyQuota` 统一映射 `unavailable`；绝不把 error 当 false 继续重试。
  - 表名用未限定 `'compare_quota'`（app schema 由平台隐式注入，对齐官方 routes.mjs 生产用法）；row 只含 `{day,slot}`，id/claimed_at 由 SQL 默认值生成，代码不 supply。

### 1.2 `database/schema.sql`（新建，7 行，逐字计划 Step 3 / R12-1 / R12-6）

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

### 1.3 `functions/quota.ts`（修改，13→18 行，仅新增）

- 保留既有 `Quota` 类型别名与 `localUnlimitedQuota`（本地测试专用，线上永不接线，原注释保留）。
- 新增 `import { claimDailyQuota, type QuotaStore } from './platform/quota-store.ts'`。
- 新增包装工厂 `createDailyQuota(store: QuotaStore): Quota` = `{ claim: (day, limit) => claimDailyQuota(store, day, limit) }`（R12-4）。

### 1.4 `functions/index.ts`（修改，8→10 行，**仅注释**，R12-2）

- `Deno.serve(createHandler({ search: query => searchAll(query) }))` **一行字节不动**。
- 注释把「Task 12 的数据库适配器」更新为指向已交付的 `functions/platform/quota-store.ts`，写明真正接线延期到 Task 16（平台注入 SDK + Secret 配置 + 云端配额负控之后），包装形态以名词短语 `createDailyQuota(createQuotaStore(db))` 表述。
- **不接线 compare/quota**：模型 Secret 到 Task 16 才配置，现在接线会让匿名 compare 先烧掉配额槽再因无 key 抛 service_not_configured（违反规格 §11.2「模型失败不释放槽」），health 还会谎报 configured。

---

## 2. 测试与结果

### 2.1 `tests/quota-store.test.ts`（新建，98 行，7 测试）

store 层单测，注入符合 QuotaDb 形状的 fake db（记录 table/mode/columns/filters/limit/row/onConflict）：
1. claim 插入成功（返回行）→ true，且 row 只含 `{day,slot}`、表 `'compare_quota'`、onConflict `'day,slot'`、select `'id'`。
2. 冲突（`{data:[],error:null}`）→ false。
3. 插入 error（`{data:null,error:{…}}`）→ **抛出**（不当 false）。
4. 插入传输 reject → 抛出。
5. listClaimed 读 slot/eq day/limit → 提取 `[1,4]`。
6. 读取 error → 抛出。
7. 读取传输 reject → 抛出。

### 2.2 `tests/quota.test.ts`（新建，185 行，14 测试）

算法 + 真实路由负控，内存 store 具备**真唯一键冲突语义**（Set，同 `(day,slot)` 第二次 claim 返回 false）：
- 算法层：占第一个空闲槽；仅 1..limit 全占才 exhausted；部分占用（limit=3 已占{1}）成功占空闲槽；默认 limit=60（1..59 已占→claimed slot 60，1..60 已占→exhausted）；listClaimed 抛错→unavailable；claim 抛错→unavailable；连续三次冲突→unavailable（claim 调用 3 次）；纯并发 limit-2（2 claimed + 1 exhausted）。
- **真实路由并发负控**（R12-5）：store 预填槽 3..60 留 2 空闲，`createHandler({compare:fakeModel, quota:createDailyQuota(store), now:固定})`，并发 3 个合法 compareRequest → **fakeModel 调用恰好 2 次**，响应 `[200,200,429]`，第三个 body `quota_exhausted`。
- 路由 listClaimed 抛错→503 quota_unavailable + 模型 0 调用；路由 claim 抛错→503 + 0 调用；路由三冲突→503 + 0 调用。
- 服务端 UTC day + limit：`compareBodyWith({day:'1970-01-01',limit:999999})` → store 收到 `{day:'2026-11-07',limit:60}`（客户端无法影响 day/limit）。
- createDailyQuota 包装委托：Quota 类型，claim→claimed/claimed/exhausted（limit 2）。

### 2.3 结果（实测，命令 + 退出码）

| 闸门 | 命令 | RC | 结果 | 证据 |
|---|---|---|---|---|
| focused | `npm test -- tests/quota.test.ts tests/quota-store.test.ts` | 0 | 21/21（store 7 + quota 14） | `artifacts/2026-11-07-task-12/vitest-focused.log` |
| 全量 | `npm test` | 0 | **201/201**（15 文件） | `artifacts/2026-11-07-task-12/vitest-full.log` |
| typecheck | `npm run typecheck`（`tsc --noEmit`） | 0 | 无错误 | `artifacts/2026-11-07-task-12/typecheck.log` |
| focused（还原后） | 同 focused | 0 | 21/21 | `artifacts/2026-11-07-task-12/vitest-post-restore.log` |
| 全量（还原后） | `npm test` | 0 | **201/201** | `artifacts/2026-11-07-task-12/vitest-full-post-restore.log` |
| typecheck（还原后） | `npm run typecheck` | 0 | 无错误 | `artifacts/2026-11-07-task-12/typecheck-post-restore.log` |

本任务无 UI 改动：不需要 build/浏览器/截图；未跑 e2e 套件（简报禁止「顺手」跑）。

---

## 3. TDD 证据

### 3.1 RED 先行（功能缺失，非语法错误）

- 命令：`npm test -- tests/quota.test.ts tests/quota-store.test.ts`，**RC=1**。
- 证据：`artifacts/2026-11-07-task-12-red/vitest.log`。
- 失败原文：`Error: Cannot find module '../functions/platform/quota-store' imported from …/tests/quota-store.test.ts`（及 quota.test.ts 同因）。两测试文件先写、模块尚不存在 ⇒ **预期失败 = 功能缺失**。

### 3.2 GREEN

- 实现后同命令 **RC=0，21/21**；全量 **201/201 RC=0**；typecheck RC=0（见 §2.3）。
- RED 与 GREEN **绝不共目录**：RED 落 `…-task-12-red/`，GREEN 落 `…-task-12/`；历史证据目录零覆盖。

### 3.3 变异自证（配额上限负控真开火）

证明「上限」测试不是装饰——植入破坏上限的缺陷，确认对应测试变红，再字节级还原：

1. **备份**：`artifacts/2026-11-07-task-12-red/quota-store.original.ts`（sha `51809c94b3dd323fb2209a69e487f450f08e17c2bc113f8e83ecbdbd77bb28d6`）；基线清单 `mutation-baseline.sha256`。
2. **植入**：Edit 活文件 `if (!slot) return 'exhausted' as const` → `return 'claimed' as const`（槽满仍放行＝上限失效）。
3. **变红**：`npm test -- tests/quota.test.ts tests/quota-store.test.ts` **RC=1**，`mutation.log` **5 测试 FAILED**：
   - `returns exhausted only when every slot 1..limit is used`：expected 'claimed' to be 'exhausted'
   - `defaults to a limit of 60`：expected 'claimed' to be 'exhausted'
   - `concurrently grants exactly the limit (limit 2)`：expected `['claimed','claimed','claimed']` to have length 2 but got 3
   - `runs three concurrent compares: exactly two model calls…`：expected vi.fn() called 2 times but got **3 times**
   - `exposes the shared Quota contract and delegates claim`：expected 'claimed' to be 'exhausted'
   - 7 个 store 测试 + 无模型负控 + 服务端 day 测试仍绿（与 exhausted 分支无关）⇒ 测试有分辨力，非空断言。
4. **还原**：`cp 备份 → 活文件`；`sha256sum -c mutation-baseline.sha256` **RC=0，OK**（字节级一致，exhausted 分支回到 quota-store.ts:39）。
5. **还原后复绿**（新日志，不覆盖变异前绿证）：focused 21/21 RC=0、全量 201/201 RC=0、typecheck RC=0（§2.3 后三行）。

---

## 4. 文件清单与白名单自查（实测，对 base 清单逐文件比对）

方法：以 base 同源根集（.gitignore .qoder AGENTS.md dev docs e2e functions index.html package-lock.json package.json scripts src tests tsconfig.json vite.config.ts）**加新目录 database/** 生成当前清单 `artifacts/2026-11-07-task-12/current.sha256`（67 文件），与 `task-11-head.sha256`（63 文件）按路径 join 比 hash + comm 求差集。

| 类别 | 文件 | 白名单判定 |
|---|---|---|
| **修改（hash 变，2）** | `functions/index.ts`、`functions/quota.ts` | ✅ 均在白名单 MODIFY |
| **新建（4）** | `database/schema.sql`、`functions/platform/quota-store.ts`、`tests/quota-store.test.ts`、`tests/quota.test.ts` | ✅ 均在白名单 CREATE |
| **删除（0）** | 无 | ✅ |

- 63 base + 4 created = **67 current**，数目自洽。
- **只读文件全部未动**：`functions/handler.ts`、`functions/config.ts`、`functions/core/**`、`functions/providers/**`、`src/**`、`e2e/**`、其余 tests、`tsconfig.json`、`package.json`、`docs`、`.qoder` 均不在 CHANGED 列表 ⇒ hash 与 base 一致。
- 未创建 `functions/_qoder/`；未安装依赖；未触碰任何云工具；无 git 命令；未改旧仓。
- **结论：改动精确等于白名单，零越界。**

---

## 5. SQL 合规核对（R12-6，对官方受支持子集）

对照 `sites-building/references/database-migration.md`「Supported SQL」（控制器派发前已核实，简报 R12-6 记录结论）：

- **类型**：uuid / text / integer / timestamptz 均在受支持列。
- **默认值**：`gen_random_uuid()` / `now()` 是仅有的两个固定 builtin。
- **约束**：UNIQUE / PRIMARY KEY / NOT NULL 受支持。
- **索引**：plain `CREATE INDEX compare_quota_day_idx ON app.compare_quota (day)`——无 ASC/DESC、无表达式、无谓词，索引名不带 schema 前缀。
- **禁用项零命中**：无 CHECK、无 RPC、无 DML、无 GRANT/RLS。
- 主键形态（R12-1）：规格 §11.1 写「主键 (day,slot)」，计划 SQL 用 uuid PK + `UNIQUE(day,slot)`；两者对 `(day,slot)` 唯一性等价，`insertIfAbsent` 的 `onConflict:'day,slot'` 命中该唯一约束，冲突语义不变；uuid id 也是 `.select('id')` 返回行判定所需。官方 notes 表同为 uuid PK + 业务唯一键形态。**计划 SQL 逐字保留。**
- 云端 apply 与 accessPolicies 属 Task 16，本任务不触碰任何云工具。

---

## 6. 自审发现

1. **R12-2 注释令牌冲突（已裁决，ledger 记录）**：R12-2 建议的 index.ts 接线注释字面含 `quota: { claim: … }`，但只读 characterization 测试 `handler-compare.test.ts:430-439` 禁止 index.ts 源码出现 `quota:`/`compare:`/`GLM_API_KEY`/`DAILY_COMPARE_LIMIT`/`./quota.ts`/`localUnlimitedQuota`/`compareWithGlm`/`providers/glm`（钉住 index.ts 在 Task 16 前 search-only）。**裁决**：以名词短语 `createDailyQuota(createQuotaStore(db))` 表述延期接线，避开全部禁用令牌；Deno.serve 行不动。全量 201/201 绿（含该 token 测试）证实裁决正确。代价（若错）：无——Task 16 仍 owns 真正接线。
2. **tsconfig exclude 与 typecheck 覆盖**（R12-4）：tsconfig exclude `functions/platform` 与 `functions/index.ts`，但 `quota.ts`（include 内）import quota-store、tests 直接 import quota-store ⇒ quota-store.ts 经 import 链被拉进 typecheck，**必须类型正确**（实测 tsc RC=0 证实）。index.ts 既 exclude 又无人 import ⇒ 其 Deno 全局永不进 typecheck（设计如此，未改 tsconfig）。
3. **claimDailyQuota 逐字计划**：未做任何「改进」（R12-5）；三轮上限、fail-closed 映射、exhausted 语义与计划 Step 2 一字不差。变异自证只临时改 exhausted 分支并已字节级还原。
4. **error≠冲突两侧均测**：listClaimed 与 claim 各有 error→抛 + 传输 reject→抛 两条 store 测试，确保不把 error 当 false 重试 past。

---

## 7. 遗留 concerns（区分实测 / 推断 / 未验证）

- **未验证（云端，留待 Task 16 授权后实测）**：真实 Postgres 唯一约束下的真并发、RLS、迁移 apply、accessPolicies。本地 fake db / 内存 store 只证明**应用层行为**（官方 database.md 同口径：本地 fixture 不背书云端 DB 行为）。
- **推断**：平台注入的真实 client 满足 QuotaDb 结构形状——依据官方 `function-backend/dev/local.mjs:23-49`（db 形状，冲突→`[]` 于 :36）与 `routes.mjs:60`（生产 insertIfAbsent 用法）现读核实；云端注入形态以 Task 16 部署时生成的 `functions/_qoder/backend.mjs` 为准，届时实测。
- **接线延期**：index.ts 仍 search-only，compare/quota 真正注入在 Task 16（R12-2）。这是有意保守（避免烧槽 + health 谎报），非遗漏。
- **实测**：本地 21/21 focused、201/201 全量、typecheck RC=0、变异 5 红 + 字节级还原 sha OK、白名单 2 改 4 建 0 删——均有命令 + RC + 落盘日志背书。

---

## 8. 下一步

报告完成 → 控制器生成评审包（`git diff --no-index` 仅控制器、恰两路径）→ 派独立任务评审（规格符合 + 质量两 verdict）→ APPROVED 后快照 `task-12-head` + 清单（**必须含新 database/ 目录**）+ `sha256sum -c` RC=0 + 闭合 ledger → 派 Task 13（BASE=task-12-head）。