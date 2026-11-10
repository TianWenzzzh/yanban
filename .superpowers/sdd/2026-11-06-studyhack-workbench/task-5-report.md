# Task 5 实施报告：真实示例快照与一致导出

## 结论

- 状态：DONE。
- 基线：`task-4-head` 仅用于只读对比，未修改。
- 本任务未初始化 Git、未提交或推送，未调用真实模型，未创建云资源、安装 Deno、添加 UI 或访问旧仓。
- 最终验证：focused tests 11/11、完整测试 33/33、TypeScript typecheck、production build 均通过。

## 1. 真实 arXiv 抓取（实测）

仅手动执行了一次维护抓取，测试、页面加载和构建均不执行该脚本。

- 命令：`node scripts/fetch-sample.mjs`
- 实际请求 URL：`https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4`
- 实际获取时间：`2026-11-06T10:06:15.749Z`
- 退出码：0
- 原始输出：

```text
Fetched 4 papers from https://export.arxiv.org/api/query?id_list=2210.03629,2303.11366,2302.04761,2304.03442&max_results=4
Fetched at 2026-11-06T10:06:15.749Z; wrote papers.json (3) and snapshot-after.json (4)
EXIT_CODE=0
```

`fetch-sample.mjs` 使用 20 秒超时，检查 HTTP 状态、四个固定 ID、条目数量、非空标题/摘要和 arXiv URL。所有条目完整解析后才生成两个 JSON，并先写临时文件再 rename；429、超时、网络或解析错误发生在任何替换之前，不会写入空快照或部分论文快照。

### 冻结数据摘要

以下来自真实 arXiv API 响应，不是实时 UI 结果，也不是模型生成内容：

| 固定 ID | 实际标题 | 实际 arXiv URL | DOI |
|---|---|---|---|
| 2210.03629 | ReAct: Synergizing Reasoning and Acting in Language Models | https://arxiv.org/abs/2210.03629v3 | null（响应未提供） |
| 2303.11366 | Reflexion: Language Agents with Verbal Reinforcement Learning | https://arxiv.org/abs/2303.11366v4 | null（响应未提供） |
| 2302.04761 | Toolformer: Language Models Can Teach Themselves to Use Tools | https://arxiv.org/abs/2302.04761v1 | null（响应未提供） |
| 2304.03442 | Generative Agents: Interactive Simulacra of Human Behavior | https://arxiv.org/abs/2304.03442v2 | null（响应未提供） |

- `papers.json` 保存前三篇；`snapshot-after.json` 保存相同前三篇加第四篇，两个文件的 `fetchedAt` 相同。
- 四篇作者、年份、原始摘要均保留；未补造响应中缺失的 DOI。
- 自审命令实际确认 `firstThreeMatch: true`、`allTitlesAbstractsUrlsPresent: true`，退出码 0。

## 2. 示例矩阵：推断与未知边界

`sample-matrix.json` 采用 `{items:[...]}`。9 个非未知格的 evidence 都是对应冻结摘要中的连续原文；answer 是人工依据该原文做的简洁中文归纳，不是新抓取事实或模型输出。生产验证器实际结果：

```json
{
  "filled": 9,
  "unknown": 3,
  "total": 12,
  "unknownCells": [
    "2210.03629:limitation",
    "2303.11366:limitation",
    "2302.04761:limitation"
  ]
}
```

非未知格分布如下：

| 论文 | method（归纳） | dataset（归纳） | metric（归纳） |
|---|---|---|---|
| ReAct | 交错生成推理轨迹与任务动作 | HotpotQA、Fever | ALFWorld/WebShop 的 34%/10% 绝对成功率 |
| Reflexion | 通过语言反馈强化语言智能体 | HumanEval | HumanEval pass@1 为 91% |
| Toolformer | 自监督学习 API 调用 | 计算器、问答、搜索、翻译、日历工具 | 多种下游任务 zero-shot 表现提升 |

三篇摘要均未明确陈述本方法自身局限，因此三个 limitation 格保留 `未知`，未把对传统方法或其他语言模型的批评冒充成本方法局限。

`loadSampleProject` 静态导入冻结 JSON，构造 `mode: 'sample'`、`source: 'sample'` 的 Project，调用 `validateMatrixPayload`，并且只以 `matrixCacheKey(project.papers, project.columns)` 的返回值作为 `matrixCache` 键。对 `src/demo/*.ts` 与 `functions/core/export.ts` 搜索 `fetch(`、模型和 URL 调用均无匹配。

## 3. TDD RED / GREEN 证据

### RED（实现 TypeScript 模块之前）

命令：

```text
npm test -- tests/sample.test.ts tests/export.test.ts
```

退出码：1。关键原始输出：

```text
❯ tests/export.test.ts (0 test)
❯ tests/sample.test.ts (0 test)
Failed Suites 2
Error: Cannot find module '../functions/core/export' imported from .../tests/export.test.ts
Error: Cannot find module '../src/demo/loadSample' imported from .../tests/sample.test.ts
Test Files  2 failed (2)
Tests  no tests
EXIT_CODE=1
```

失败原因正是两个待实现模块不存在，不是测试语法或断言错误。

### GREEN（最小实现之后）

命令：

```text
npm test -- tests/sample.test.ts tests/export.test.ts
```

退出码：0。原始结果：

```text
✓ tests/export.test.ts (9 tests) 5ms
✓ tests/sample.test.ts (2 tests) 4ms
Test Files  2 passed (2)
Tests  11 passed (11)
EXIT_CODE=0
```

## 4. 筛选与导出行为

- `visiblePapers(project, 'all')` 隐藏排除项，但保留无摘要论文；具体状态筛选只返回对应状态。
- `papersToCsv` 和 `projectToMarkdown` 接收调用方传入的同一 filtered paper array。测试断言已读与无摘要论文均导出，排除论文标题不进入该数组的论文内容导出。
- 为满足课题排除理由的可追溯性，Markdown 对未导出论文仅保留排除理由元数据，不导出其标题或摘要；测试中的“不相关”由此保留。
- `matrixToCsv(matrix, columns)` 只使用当前矩阵行和调用方提供的列，测试用带陈旧 `旧列` 的 `matrix.columns` 验证输出仍只含当前 `方法`、`指标` 列。
- 三种导出共用 `csvCell`：所有单元格加双引号，内部双引号翻倍，逗号和换行保留在 quoted cell 中。
- `=`, `+`, `-`, `@` 四种前缀均添加单引号；另有 `=HYPERLINK("https://invalid.example")` 负控，同时验证公式中和与内部引号转义。

## 5. 最终验证（实测）

### 完整测试

命令：`npm test`，退出码 0。

```text
✓ tests/project.test.ts (2 tests)
✓ tests/export.test.ts (9 tests)
✓ tests/matrix.test.ts (13 tests)
✓ tests/diff.test.ts (2 tests)
✓ tests/sample.test.ts (2 tests)
✓ tests/paper.test.ts (4 tests)
✓ tests/smoke.test.ts (1 test)
Test Files  7 passed (7)
Tests  33 passed (33)
EXIT_CODE=0
```

### 类型检查

命令：`npm run typecheck`，退出码 0；`tsc --noEmit` 无错误输出。

### Production build

命令：`npm run build`，退出码 0。

- `productName`：研伴
- `APP_VERSION`：0.1.0
- Vite：8.0.16，16 modules transformed，203 ms。

| 实际 dist 文件 | 字节 | Vite 报告大小 / gzip | SHA-256 |
|---|---:|---|---|
| `dist/index.html` | 457 | 0.45 kB / 0.33 kB | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |
| `dist/assets/index-xGKTGKJm.css` | 1231 | 1.23 kB / 0.49 kB | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |
| `dist/assets/index-B5SmAuEO.js` | 191212 | 191.21 kB / 60.45 kB | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |

首屏初始 JS gzip 60.45 kB，低于 200 KiB；上述首屏资源 gzip 合计 61.27 kB，低于 350 KiB。构建产物哈希与字节大小由独立 Node 命令读取真实 `dist` 文件计算，退出码 0。该测量命令第一次因一次性 shell/JavaScript 反斜杠转义错误退出 1；仅删除测量代码中的路径规范化后重跑成功，未修改应用文件或重新构建。

## 6. 文件清单与自审

本任务创建：

- `D:/AIC智能体互联/code/yanban-studyhack/scripts/fetch-sample.mjs`
- `D:/AIC智能体互联/code/yanban-studyhack/src/demo/papers.json`
- `D:/AIC智能体互联/code/yanban-studyhack/src/demo/snapshot-after.json`
- `D:/AIC智能体互联/code/yanban-studyhack/src/demo/sample-matrix.json`
- `D:/AIC智能体互联/code/yanban-studyhack/src/demo/loadSample.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/functions/core/export.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/sample.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/export.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-report.md`

实际执行 `diff -qr --exclude=node_modules --exclude=dist --exclude=.superpowers task-4-head <workspace>`，代码差异仅列出上述源码、脚本、测试和 `src/demo`；另列出工作区既有 `artifacts/`，本任务未修改它。未改动任何 earlier task source/config 文件。

逐项自审结果：

1. 固定 URL 与四个 ID 一致；真实抓取只运行一次，成功日期来自实际运行。
2. 两个冻结快照标题、摘要和 URL 完整，合并关系正确；DOI 缺失如实为 null。
3. 所有非未知 evidence 经生产验证器确认来自冻结摘要，未知格未编造局限。
4. 缓存键精确调用生产 `matrixCacheKey`，没有旁路未校验矩阵。
5. 筛选/导出使用同一数组，CSV quoting、四种公式前缀和 HYPERLINK 负控均有测试。
6. 示例与导出 TypeScript 无网络或模型调用；没有新增 UI 或依赖。

## 7. 已知限制与未执行检查

- 实际抓取一次即成功，因此未对 429、timeout 或解析失败做故障注入；这些分支经过代码自审，但没有运行时故障测试证据。
- 本任务明确不添加 UI，因此未做浏览器验收或截图；production build 已实测，但不把它表述为 UI 功能验收。
- 未执行 Deno/云端兼容性检查，本任务也不涉及 Function 部署。

## Fix round 1：示例语义与快照对原子性

### 结论与范围

- 状态：DONE。两个独立评审阻塞项均已通过先 RED、后最小修复、再 GREEN 的实测闭环。
- ReAct 指标现在明确表示“相对模仿学习和强化学习基线的绝对成功率提升”；Toolformer 的 evaluation dataset 格精确改为 `{ "answer": "未知", "evidence": "" }`。生产验证后的矩阵为 8 filled、4 unknown、12 total。
- 快照写入现在先完整写两个临时文件并复制两份原文件备份，再顺序替换；任一替换失败会尝试用备份恢复两份目标文件。第二次替换故障注入证明回滚成功时两份原始字节均恢复，目录中无临时或备份残留；回滚失败会以 `snapshot_pair_rollback_failed` 明确拒绝。
- 顶层错误不再无条件声称旧快照未被替换；成功日志仍只位于成对替换完成之后。没有宣称普通文件 rename 能防止进程崩溃造成的不一致。
- 本轮未运行真实 arXiv 抓取、未调用模型、未联网测试、未新增 UI 或依赖、未修改前序任务源码。真实 `papers.json` 与 `snapshot-after.json` 的 SHA-256 在本轮测试前后完全相同。

### Finding 1：语义测试 RED

先只修改 `tests/sample.test.ts`，直接对冻结矩阵 payload 增加两个语义断言，并断言验证后计数。随后在矩阵数据仍未修复时运行：

```text
npm test -- tests/sample.test.ts
```

实际退出码 1，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run tests/sample.test.ts

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ❯ tests/sample.test.ts (4 tests | 2 failed) 17ms
   ❯ sample project (4)
     ✓ has real supported cells and passes the production validator 3ms
     × states ReAct success rates as improvements over baselines 7ms
     × keeps Toolformer evaluation data unknown 4ms
     ✓ uses the exact production cache key and marks the frozen sample 2ms

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯ Failed Tests 2 ⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯

 FAIL  tests/sample.test.ts > sample project > states ReAct success rates as improvements over baselines
AssertionError: expected 'ALFWorld 和 WebShop 的绝对成功率分别为 34% 和 10%' to be '相对模仿学习和强化学习基线，ALFWorld 和 WebShop 的绝对成…' // Object.is equality

Expected: "相对模仿学习和强化学习基线，ALFWorld 和 WebShop 的绝对成功率提升分别为 34% 和 10%"
Received: "ALFWorld 和 WebShop 的绝对成功率分别为 34% 和 10%"

 ❯ tests/sample.test.ts:22:34
     20|   it('states ReAct success rates as improvements over baselines', () =…
     21|     const react = payload.items.find(item => item.id === '2210.03629')
     22|     expect(react?.metric.answer).toBe('相对模仿学习和强化学习基线，ALFWorld 和 WebSho…
       |                                  ^
     23|   })
  24|

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[1/2]⎯

 FAIL  tests/sample.test.ts > sample project > keeps Toolformer evaluation data unknown
AssertionError: expected { answer: '计算器、问答、搜索、翻译和日历工具', …(1) } to deeply equal { answer: '未知', evidence: '' }

- Expected
+ Received

  {
-   "answer": "未知",
-   "evidence": "",
+   "answer": "计算器、问答、搜索、翻译和日历工具",
+   "evidence": "We incorporate a range of tools, including a calculator, a Q\\&A system, two different search engines, a translation system, and a calendar.",
  }

 ❯ tests/sample.test.ts:27:33
     25|   it('keeps Toolformer evaluation data unknown', () => {
     26|     const toolformer = payload.items.find(item => item.id === '2302.04761')
     27|     expect(toolformer?.dataset).toEqual({ answer: '未知', evidence: '' })
       |                                 ^
     28|     const matrix = Object.values(loadSampleProject().matrixCache)[0]

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[2/2]⎯


 Test Files  1 failed (1)
      Tests  2 failed | 2 passed (4)
   Start at  18:32:49
   Duration  366ms (transform 55%, tests 16%, import 23%, worker 6%)

EXIT_CODE=1
```

RED 原因分别是旧答案把相对提升误写成本方法自身成功率，以及旧 Toolformer dataset 把工具集成误写成评估数据；不是测试语法或模块加载错误。

### Finding 1：最小数据修复与 GREEN

只修改 `src/demo/sample-matrix.json` 的两个目标格，未改验证器。重跑：

```text
npm test -- tests/sample.test.ts
```

实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run tests/sample.test.ts

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ✓ tests/sample.test.ts (4 tests) 6ms

 Test Files  1 passed (1)
      Tests  4 passed (4)
   Start at  18:33:10
   Duration  245ms (transform 55%, import 23%, worker 8%)

EXIT_CODE=0
```

### Finding 2：可测试提取与第二次替换 RED

为让测试无需真实抓取即可调用维护脚本，先将原有写临时文件、顺序 rename 和清理逻辑原样提取为导出的 `replaceSnapshotPair`，并加直接执行保护；此提取仍保留第二次 rename 失败后第一份新、第二份旧的缺陷，顶层旧错误文案也暂时保持不变。随后新增 `tests/fetch-sample.test.ts`：

- 在操作系统临时目录创建两份带不同原始字节的目标文件；注入的 `rename` 仅在第二个 `.tmp` 到目标路径的替换时抛出 `injected_second_replacement_failure`。
- 断言 Promise 拒绝后，两份目标文件都逐字节等于原值，且目录精确只剩两个目标文件。
- 第二个负控在恢复 `papers.json` 时注入 `injected_rollback_failure`，要求对外出现 `snapshot_pair_rollback_failed`，不得冒充恢复成功。

在顺序 rename 的提取实现上运行：

```text
npm test -- tests/fetch-sample.test.ts
```

实际退出码 1，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run tests/fetch-sample.test.ts

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ❯ tests/fetch-sample.test.ts (2 tests | 2 failed) 30ms
   ❯ sample snapshot pair replacement (2)
     × restores both originals and removes artifacts when the second replacement fails 18ms
     × surfaces rollback failure instead of claiming the old pair was restored 11ms

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯ Failed Tests 2 ⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯

 FAIL  tests/fetch-sample.test.ts > sample snapshot pair replacement > restores both originals and removes artifacts when the second replacement fails
AssertionError: expected Buffer[ 123, 10, 32, 32, 34, 112, …(-57) ] to deeply equal Buffer[ 111, 114, 105, 103, 105, …(-93) ]

- Expected
+ Received

  {
    "data": [
-     111,
+     123,
+     10,
+     32,
+     32,
+     34,
+     112,
+     97,
+     112,
+     101,
      114,
-     105,
-     103,
-     105,
+     115,
+     34,
+     58,
+     32,
+     91,
+     10,
+     32,
+     32,
+     32,
+     32,
+     34,
      110,
-     97,
-     108,
+     101,
+     119,
      32,
      112,
      97,
      112,
      101,
      114,
      115,
+     34,
+     10,
+     32,
+     32,
+     93,
+     10,
+     125,
+     10,
    ],
    "type": "Buffer",
  }

 ❯ tests/fetch-sample.test.ts:37:42
     35|       await expect(replaceSnapshotPair(outputs, directory, fs))
     36|         .rejects.toThrow('injected_second_replacement_failure')
     37|       expect(await readFile(papersPath)).toEqual(originalPapers)
       |                                          ^
     38|       expect(await readFile(afterPath)).toEqual(originalAfter)
     39|       expect(await readdir(directory)).toEqual(['papers.json', 'snapsh…

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[1/2]⎯

 FAIL  tests/fetch-sample.test.ts > sample snapshot pair replacement > surfaces rollback failure instead of claiming the old pair was restored
AssertionError: expected [Function] to throw error including 'snapshot_pair_rollback_failed' but got 'injected_second_replacement_failure'

Expected: "snapshot_pair_rollback_failed"
Received: "injected_second_replacement_failure"

 ❯ tests/fetch-sample.test.ts:74:63
     72|       ]
     73|
     74|       await expect(replaceSnapshotPair(outputs, directory, fs))
     75|         .rejects.toThrow('snapshot_pair_rollback_failed')
    76|     } finally {
       |                       ^
     78|   })

⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯⎯[2/2]⎯


 Test Files  1 failed (1)
      Tests  2 failed (2)
   Start at  18:35:10
   Duration  260ms (transform 40%, tests 23%, import 18%, worker 6%)

EXIT_CODE=1
```

第一份文件收到的 Buffer 以 `{ "papers": [ "new papers" ] }` 开头而原值是 `original papers`，直接证明第二次替换失败后发生跨代混搭；第二个用例则证明旧实现没有回滚失败信号。

### Finding 2：最小回滚实现、故障注入 GREEN

实现仅在 `replaceSnapshotPair` 的替换阶段增加备份、恢复和清理：备份在替换任何目标前完成；回滚同时尝试恢复两份文件；正常回滚后清理两个临时文件和两个备份。若恢复失败，抛出包含原始替换错误及恢复错误的 `AggregateError`，并保留恢复失败那份备份以避免删除最后的原字节副本。清理自身失败也明确以 `snapshot_pair_cleanup_failed` 拒绝。

重跑同一故障注入命令：

```text
npm test -- tests/fetch-sample.test.ts
```

实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run tests/fetch-sample.test.ts

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ✓ tests/fetch-sample.test.ts (2 tests) 31ms

 Test Files  1 passed (1)
      Tests  2 passed (2)
   Start at  18:36:09
   Duration  229ms (tests 42%, transform 34%, import 17%, worker 6%)

EXIT_CODE=0
```

第二次替换故障注入的运行时结果：两份原文件内容精确恢复，`readdir` 精确为 `['papers.json', 'snapshot-after.json']`，无 `.tmp` 或 `.backup` 残留。回滚故障注入的运行时结果：Promise 以 `snapshot_pair_rollback_failed` 拒绝。

### Focused 回归

命令：

```text
npm test -- tests/sample.test.ts tests/export.test.ts tests/fetch-sample.test.ts
```

实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run tests/sample.test.ts tests/export.test.ts tests/fetch-sample.test.ts

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ✓ tests/fetch-sample.test.ts (2 tests) 33ms
 ✓ tests/sample.test.ts (4 tests) 4ms
 ✓ tests/export.test.ts (9 tests) 4ms

 Test Files  3 passed (3)
      Tests  15 passed (15)
   Start at  18:36:43
   Duration  275ms (import 32%, tests 30%, transform 28%, worker 10%)

EXIT_CODE=0
```

### 完整测试

命令：`npm test`，实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 test
npm notice run vitest run

 RUN  v5.1.0 D:/AIC智能体互联/code/yanban-studyhack

 ✓ tests/matrix.test.ts (13 tests) 5ms
 ✓ tests/project.test.ts (2 tests) 9ms
 ✓ tests/diff.test.ts (2 tests) 8ms
 ✓ tests/sample.test.ts (4 tests) 8ms
 ✓ tests/fetch-sample.test.ts (2 tests) 51ms
 ✓ tests/export.test.ts (9 tests) 4ms
 ✓ tests/paper.test.ts (4 tests) 4ms
 ✓ tests/smoke.test.ts (1 test) 2ms

 Test Files  8 passed (8)
      Tests  37 passed (37)
   Start at  18:36:54
   Duration  474ms (import 37%, tests 21%, transform 30%, worker 12%)

EXIT_CODE=0
```

### TypeScript 类型检查

命令：`npm run typecheck`，实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 typecheck
npm notice run tsc --noEmit
EXIT_CODE=0
```

### Production build 与真实产物指纹

命令：`npm run build`，实际退出码 0，完整输出：

```text
npm notice run yanban-studyhack@0.1.0 build
npm notice run node scripts/build.mjs
vite v8.0.16 building client environment for production...
transforming...✓ 16 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.45 kB │ gzip:  0.33 kB
dist/assets/index-xGKTGKJm.css    1.23 kB │ gzip:  0.49 kB
dist/assets/index-B5SmAuEO.js   191.21 kB │ gzip: 60.45 kB

✓ built in 227ms
EXIT_CODE=0
```

- `productName`：研伴；`APP_VERSION`：0.1.0；Vite 8.0.16；16 modules transformed。
- 独立 Node 命令读取本轮真实 `dist` 文件并计算字节、gzip 和 SHA-256，退出码 0。实际命令：

```text
node --input-type=module -e 'import { readdir, readFile, stat } from "node:fs/promises"; import { join, relative } from "node:path"; import { createHash } from "node:crypto"; import { gzipSync } from "node:zlib"; async function walk(dir){const out=[]; for(const name of await readdir(dir)){const path=join(dir,name); const info=await stat(path); if(info.isDirectory()) out.push(...await walk(path)); else {const data=await readFile(path); out.push({file:relative("dist",path).replaceAll("\\","/"),bytes:data.length,gzipBytes:gzipSync(data).length,sha256:createHash("sha256").update(data).digest("hex")});}} return out;} console.log(JSON.stringify(await walk("dist"),null,2));'
```

测量输出（原始 JSON 的字段表）：

| 实际 dist 文件 | 字节 | gzip 字节 | SHA-256 |
|---|---:|---:|---|
| `dist/index.html` | 457 | 332 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` |
| `dist/assets/index-xGKTGKJm.css` | 1231 | 497 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` |
| `dist/assets/index-B5SmAuEO.js` | 191212 | 59790 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` |

首屏初始 JS gzip 为 59,790 字节，首屏三项 gzip 合计 60,619 字节，分别低于 200 KiB 和 350 KiB。产物内容与本轮修复前报告的指纹一致，因为维护脚本和示例矩阵未进入当前首屏 bundle；这里的通过结论来自本轮重新构建和重新计算，不沿用旧运行作为证据。

### 冻结快照未触碰证据

本轮测试前 `sha256sum src/demo/papers.json src/demo/snapshot-after.json`：

```text
612537abb9e4092b5213d1b4fec461dbb9208e4e2a77f0f87fdc3dc06c4b0c19 *src/demo/papers.json
a3be5f9c8f34e99eebe9624b4b9d624952f2999deb4a3259c71697ce4532570a *src/demo/snapshot-after.json
```

本轮全部测试、类型检查和构建后重复同一命令，实际退出码 0，输出逐字相同：

```text
612537abb9e4092b5213d1b4fec461dbb9208e4e2a77f0f87fdc3dc06c4b0c19 *src/demo/papers.json
a3be5f9c8f34e99eebe9624b4b9d624952f2999deb4a3259c71697ce4532570a *src/demo/snapshot-after.json
EXIT_CODE=0
```

`src/demo/` 最终仍只有 `papers.json`、`snapshot-after.json`、`sample-matrix.json` 和 `loadSample.ts`，没有临时或备份文件。

### 本轮修改文件

- `D:/AIC智能体互联/code/yanban-studyhack/scripts/fetch-sample.mjs`
- `D:/AIC智能体互联/code/yanban-studyhack/src/demo/sample-matrix.json`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/sample.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/fetch-sample.test.ts`（新增）
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-report.md`

### 自审

1. ReAct 答案明确包含相对 baselines 的“成功率提升”，未再把 34%/10% 表述为 ReAct 自身成功率；原连续英文 evidence 未改。
2. Toolformer dataset 原始 JSON 精确为未知和空 evidence；生产验证器实测得到 8 filled、4 unknown、12 total，未放宽任何校验。
3. 两份新临时文件均在第一次目标替换前完整写好，两份备份也在替换前生成；原始字节在成功提交前至少保留于备份。
4. 第二次 rename 的真实故障注入先复现跨代混搭，修复后实测两份恢复且无残留；回滚失败也有独立负控。
5. 回滚失败和清理失败均不会被描述为旧对已保留；顶层不再输出无条件的“existing snapshots were not replaced”。成功日志仍在 `await replaceSnapshotPair` 之后。
6. 测试只使用操作系统临时目录和注入的文件系统 seam，没有执行真实 arXiv 抓取、网络请求或模型调用；真实冻结快照哈希未变。
7. 未修改 `loadSample.ts`、导出实现、矩阵验证器或任何前序任务源码，未添加依赖或 UI。

### 已知限制

- 保证范围是 caught-operation failure 的备份/回滚，不是进程崩溃、断电或机器故障下的事务原子性；普通文件系统 rename 无法提供后者。
- 若回滚本身失败，对应 `.backup` 会有意保留用于人工恢复，同时以 `snapshot_pair_rollback_failed` 拒绝；因此“无备份残留”结论只适用于回滚成功的故障路径。
- 按修复简报未重跑真实 arXiv 抓取，因此本轮没有实时网络成功路径证据；现有冻结数据保持不变。本轮没有 UI 改动，未重复浏览器验收或截图。
