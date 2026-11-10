# Task 3 报告：严格矩阵证据校验器

项目根目录：`D:/AIC智能体互联/code/yanban-studyhack`  
基线：`task-2-head`（只读，未修改）  
执行方式：无 Git、无子代理、无真实模型、无云服务、未安装 Deno。

## 1. 实现摘要

新增纯共享模块 `functions/core/matrix.ts`，按任务简报原文实现并导出：

- `UNKNOWN`、`ComparisonColumn`、`MatrixCell`、`ComparisonMatrix`。
- `MATRIX_VALIDATOR_VERSION`、`matrixCacheKey(papers, columns, validator)`。
- `validateCell(input, source)`：拒绝纯字符串、缺失/空证据、非连续原文证据、来源不存在的数字或英文专名、无内容陈述、空答案及超长字段；失败统一返回 `{ value: '未知', evidence: '' }`。
- `validateMatrixPayload(raw, papers, columns)`：按 `papers` 和 `columns` 重建完整行格，模型漏项保持 `未知`，并计算 `filled`、`total`、`unknown`。

新增 `tests/matrix.test.ts`，包含简报 Step 1 的全部用例及 Step 4 的全部负控。未增加依赖，未修改既有源码或测试。

## 2. TDD RED

先在实现文件不存在时写入完整测试（包括整表与缓存负控），然后执行：

```text
npm test -- tests/matrix.test.ts
```

实测退出码：`1`。预期失败得到确认，关键原始输出：

```text
FAIL  tests/matrix.test.ts [ tests/matrix.test.ts ]
Error: Cannot find module '../functions/core/matrix' imported from D:/AIC智能体互联/code/yanban-studyhack/tests/matrix.test.ts
 Test Files  1 failed (1)
      Tests  no tests
EXIT_CODE=1
```

证据：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-red.txt`。

## 3. GREEN 与负控

创建简报指定的实现后执行：

```text
npm test -- tests/matrix.test.ts
```

最终实测退出码：`0`，原始摘要：

```text
✓ tests/matrix.test.ts (13 tests) 4ms
 Test Files  1 passed (1)
      Tests  13 passed (13)
EXIT_CODE=0
```

13 项中包含以下负控，全部通过：

- 纯字符串、缺证据、伪造证据、伪造数字、伪造专名、无内容陈述均变 `未知`。
- 合法格的 evidence 将末尾 `URLs` 改为 `URLx`（单字符变异）后变 `未知`。
- 模型漏掉第二篇时第二行全为 `未知`；实测 `filled = 1`、`unknown = 1`、`total = 2`，且 `filled + unknown === total`。
- 摘要变化、列 label 变化、第三个 `validator` 参数变化分别使缓存键变化。
- 仅修改全部论文 `status` 时缓存键保持不变。

证据：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-green.txt`。

过程说明：首次实现后运行曾发现新增单字符变异测试把返回字段误写为 `answer`；仅将该测试期望修正为接口定义的 `value`，没有放宽实现或删除负控，随后取得上述 GREEN。

## 4. 最终验证（各执行一次）

| 命令 | 实测退出码 | 实测结果 |
|---|---:|---|
| `npm test` | 0 | 3 个测试文件通过；18/18 测试通过（paper 4、matrix 13、smoke 1） |
| `npm run typecheck` | 0 | `tsc --noEmit` 无错误输出 |
| `npm run build` | 0 | Vite 8.0.16 构建成功，16 modules transformed，96ms |

全量测试输出：

```text
✓ tests/paper.test.ts (4 tests)
✓ tests/matrix.test.ts (13 tests)
✓ tests/smoke.test.ts (1 test)
 Test Files  3 passed (3)
      Tests  18 passed (18)
EXIT_CODE=0
```

证据文件：

- `.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-full-test.txt`
- `.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-typecheck.txt`
- `.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-build.txt`

### 本轮真实构建指纹

`productName = 研伴`；`APP_VERSION = 0.1.0`。以下 SHA-256 与字节数由构建后的实际 `dist` 文件计算；gzip 为同次 Vite 构建输出值。

| 产物 | 字节数 | SHA-256 | gzip |
|---|---:|---|---:|
| `dist/index.html` | 457 | `d7291df2e0adda05e29270cd26c8ddb60a10a958661b5511657d981e3027fde3` | 0.33 KiB |
| `dist/assets/index-xGKTGKJm.css` | 1231 | `6075548193c67ff34d81508d18cfb0a7f0a651c98a428e96268db8d3d9ad8724` | 0.49 KiB |
| `dist/assets/index-B5SmAuEO.js` | 191212 | `0f34dfdb41d159da15c8aa645ce99f7f26ce79557c2873058cf3b606161033b4` | 60.45 KiB |

首屏初始 JS：60.45 KiB gzip（限制 200 KiB）；上述首屏资源合计约 61.27 KiB gzip（限制 350 KiB）。本任务没有 UI 改动，因此未执行浏览器目视验收。

## 5. 文件变更

手工新增的源码/测试：

- `D:/AIC智能体互联/code/yanban-studyhack/functions/core/matrix.ts`
- `D:/AIC智能体互联/code/yanban-studyhack/tests/matrix.test.ts`

证据与本报告：

- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-red.txt`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-green.txt`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-full-test.txt`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-typecheck.txt`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-build.txt`
- `D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-3-report.md`

必需构建命令重新生成了 `dist/`；未手工编辑构建产物。

## 6. 自审

- **完整性**：简报要求的类型、常量、三个函数及所有指定测试均已落地；Step 4 五项负控无遗漏。
- **严格性**：保留原文所有拒绝分支，未为通过用例放宽证据连续性、数字/专名来源或无内容检查；非法结果统一清空 evidence 并返回 `未知`。
- **行对齐**：输出以输入 `papers` 为行基准、以 `columns` 为格基准，不依赖模型返回顺序或完整性；计数由最终有效格计算。
- **缓存对齐**：键只包含 validator、论文 id/title/abstract、列 key/label；测试证明 status 不影响键。
- **简洁性**：实现为简报给定的最小纯函数模块，无新依赖、无额外抽象、无投机功能。
- **范围**：用 Node 对当前树与 `task-2-head` 做逐文件 SHA-256 对比（排除 `.superpowers`、`node_modules`、`dist`、`artifacts`），实测仅新增 `functions/core/matrix.ts` 和 `tests/matrix.test.ts`，`removed = []`、`changed = []`。未修改基线快照、早期任务文件或旧仓。

## 7. 关注事项与未验证项

无实现关注事项。按执行边界未调用真实模型、未访问云服务、未安装 Deno，因此本任务不包含真实模型输出质量或云端兼容性验证；这些不作为本地纯函数测试通过的替代结论。
