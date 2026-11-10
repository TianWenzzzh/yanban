# Task 2 实施报告：论文身份、去重与合并

## 状态

- Status: **DONE**
- Commits: **none**（项目无 Git；未初始化 Git、未提交、未推送）
- 工作目录：`D:/AIC智能体互联/code/yanban-studyhack`
- 基线快照：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-1-head`，仅只读访问，未修改。

## 实现内容

严格按 `task-2-brief.md` 创建两个文件：

1. `functions/core/paper.ts`
   - 导出 `PaperSource`、`PaperStatus`、`Paper`。
   - 导出 `paperKey(paper): string`：优先使用 trim/小写化并去除 DOI URL 或 `doi:` 前缀后的 DOI；无 DOI 时对标题执行 NFKC、小写化和标点/空白移除；空 DOI 与空标题返回空字符串。
   - 导出 `mergePapers(papers): Paper[]`：按规范化键去重，跳过无身份记录，trim 标题和摘要，并按 brief 指定的摘要、DOI、作者数量评分保留更完整记录。
   - 实现为无依赖、无网络、无模型调用、无副作用的纯 TypeScript 模块。
2. `tests/paper.test.ts`
   - 使用 brief 中的三段测试原文，覆盖 DOI URL 规范化、Unicode 中文标题规范化、摘要优先合并。
   - 首轮 GREEN 后增加空 DOI/空标题断言：`paperKey({ ...base, doi: ' ', title: ' ' }) === ''`。

未增加未要求的抽象、配置、依赖或功能。

## TDD RED 证据

在创建 `functions/core/paper.ts` **之前**，先保存 `tests/paper.test.ts`，随后执行：

```text
命令：npm test -- tests/paper.test.ts
退出码：1
时间：2026-11-06 17:30:03（测试输出本地时间）
```

相关失败输出：

```text
❯ tests/paper.test.ts (0 test)

 FAIL  tests/paper.test.ts [ tests/paper.test.ts ]
Error: Cannot find module '../functions/core/paper' imported from D:/AIC智能体互联/code/yanban-studyhack/tests/paper.test.ts
 ❯ tests/paper.test.ts:2:1

 Test Files  1 failed (1)
      Tests  no tests
```

失败原因与预期一致：实现模块尚不存在；不是测试语法错误或其他无关失败。

## TDD GREEN 证据

创建 brief 指定的最小实现后执行同一命令：

```text
命令：npm test -- tests/paper.test.ts
退出码：0
时间：2026-11-06 17:30:41（测试输出本地时间）
```

通过输出：

```text
✓ tests/paper.test.ts (3 tests) 3ms

 Test Files  1 passed (1)
      Tests  3 passed (3)
```

随后加入空 DOI/空标题断言，再次执行：

```text
命令：npm test -- tests/paper.test.ts
退出码：0
时间：2026-11-06 17:31:07（测试输出本地时间）
```

通过输出：

```text
✓ tests/paper.test.ts (4 tests) 3ms

 Test Files  1 passed (1)
      Tests  4 passed (4)
```

## 最终完整验证

### 1. 全量测试

```text
命令：npm test
退出码：0
```

实际输出：

```text
✓ tests/paper.test.ts (4 tests) 4ms
✓ tests/smoke.test.ts (1 test) 2ms

 Test Files  2 passed (2)
      Tests  5 passed (5)
 Start at  17:31:34
 Duration  203ms
```

### 2. TypeScript 类型检查

```text
命令：npm run typecheck
退出码：0
实际输出：npm 显示执行 `tsc --noEmit`；无 TypeScript 错误或警告。
```

### 3. 生产构建

```text
命令：npm run build
退出码：0
```

实际输出：

```text
vite v8.0.16 building client environment for production...
✓ 16 modules transformed.
dist/index.html                   0.45 kB │ gzip:  0.33 kB
dist/assets/index-xGKTGKJm.css    1.23 kB │ gzip:  0.49 kB
dist/assets/index-B5SmAuEO.js   191.21 kB │ gzip: 60.45 kB
✓ built in 95ms
```

本任务无 UI 改动，因此未新增浏览器或截图验收；也未执行 Deno/云端检查，任务范围仅为本地纯函数。

## 文件变更

新建：

- `D:/AIC智能体互联/code/yanban-studyhack/functions/core/paper.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/paper.test.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-2-report.md`（本报告）

验证副作用：

- `npm run build` 按要求重新生成 `dist/`；未手动编辑构建产物。

未修改 Task 1 源文件、`task-1-head` 快照、旧仓或任何无关文件。

## 自审

- **完整性**：实际重读两个新文件；`Paper`、`PaperSource`、`PaperStatus`、`paperKey`、`mergePapers` 的名称、字段、签名与 brief 完全一致。四项指定断言均存在并通过。
- **正确性**：DOI 优先于标题；DOI URL/前缀及大小写得到规范化；Unicode 标题使用 NFKC 并仅保留字母和数字；无身份返回空键；合并时空键记录被跳过，摘要记录优先于无摘要记录。输入对象通过展开复制，函数不原地修改输入。
- **最小性**：实现仅包含 brief 给出的类型、评分辅助函数和两个公开函数；无额外依赖、I/O、错误吞并或投机性功能。
- **范围**：最终只读差异命令退出码为 0、无输出：

```text
diff -qr --exclude=node_modules --exclude=dist --exclude=artifacts \
  --exclude=.superpowers --exclude=functions --exclude=paper.test.ts \
  .superpowers/sdd/2026-11-06-studyhack-workbench/task-1-head .
```

这确认排除本任务新增文件和生成物后，当前树与 Task 1 快照无差异。
- **限制/关注点**：无。测试仅覆盖 brief 指定行为；未声称覆盖所有可能的 DOI/标题变体。
