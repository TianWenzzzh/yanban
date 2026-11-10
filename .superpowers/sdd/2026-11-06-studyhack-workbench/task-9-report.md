# Task 9 报告 — 比较矩阵、证据抽屉与导出界面

## 执行经过

本任务经历两次 implementer 中断：

1. 第一次 dispatch 因额度耗尽中断，但已留下几乎全部实现：三个新组件（ComparisonMatrix.tsx、EvidenceDrawer.tsx、ExportMenu.tsx）、App.tsx compare 状态组与客户端、globals.css 样式、e2e/matrix.mjs 10 场景。控制器实测 typecheck 通过、167 单测通过、build 成功、e2e 9/10（唯一失败：export 场景 markdown 模式标签断言）。
2. 第二次 dispatch（收尾）在返回前再次报错，但已完成修复并跑完全量验证：e2e/matrix.mjs:901 期望改为带引号形态、evidenceDir 改为 task-9-final、export 场景增加 CSV/MD 落盘与截图。控制器随后独立复跑全部闸门确认 10/10。

## 根因与修复

失败断言：`markdown.text.includes('- 模式：真实课题')`。
根因：functions/core/export.ts:43 的 projectToMarkdown 对所有值使用 csvCell（Task 5 已评审批准），输出 `- 模式："真实课题"`（带双引号）。同测试 900 行 `# "export probe"` 带引号且 PASS，证明 901 行漏写引号是测试期望错误，不是产品缺陷。export.ts 不在 Task 9 可改文件清单内。
修复：e2e/matrix.mjs:901 期望改为 `- 模式："真实课题"`。仅动此一处。

## 验证命令与退出码（控制器独立复跑）

| 命令 | 结果 | 退出码 |
|------|------|--------|
| npm run build | dist 产出成功 | 0 |
| node e2e/matrix.mjs | 10/10 scenarios PASS | 0 |
| node e2e/library.mjs | 10/10 scenarios PASS（无回归） | 0 |
| npm test | 13 files / 167 tests passed | 0 |
| npm run typecheck | tsc --noEmit clean | 0 |

## dist 预算

- 首屏 JS gzip：71.52 kB（Vite 报告）= 71,520 bytes → 占 200 KiB 预算 34.9%
- 首屏总 gzip（JS+CSS+HTML）：73,194 bytes = 71.48 KiB → 占 350 KiB 预算 20.4%
- 原始字节：JS 225,979 / CSS 10,074 / HTML 457

## 截图目视（控制器亲自 Read 6 张 PNG）

证据目录：artifacts/2026-11-07-task-9-final/

1. desktop-1440x1000-matrix.png：中文无方框，矩阵表格完整，未知格显示"摘要中未找到可核验依据"，导出区三按钮可见，无裁切。
2. desktop-1440x1000-evidence-drawer.png：原生 dialog 居中，backdrop 遮罩，证据原文 mark 高亮精确匹配摘要片段，关闭按钮可见。
3. desktop-1440x1000-privacy-notice.png：发送前确认框文案完整（"所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送。"），确认/取消两按钮。
4. mobile-390x844-matrix.png：页面宽度 390px 无横向溢出，矩阵表格在自身容器内水平滚动（仅显示论文+方法两列），文献卡片正常换行，导出按钮纵向排列。
5. desktop-1440x1000-export.png：导出后矩阵仍完整，三按钮可用，文献 2 篇（第三篇已排除）。
6. desktop-1440x1000-sample-matrix.png：冻结示例标识清晰（"冻结示例"badge + "冻结示例矩阵（快照缓存，不发起比较请求）"），8/12 格填入、4 格未知，选择框禁用，零 compare 调用。

## 已知限制

- Deno Edge Function 运行时未验证（本机无 Deno）；所有 Function 逻辑经 Node 适配器与 Vitest 覆盖。
- 云端配额（Task 12）、一键验证（Task 13）、完整浏览器回归（Task 15）尚未实施。
- 真实模型调用未执行（测试禁止）；compare 路径经 route mock 验证请求/响应契约。
- 独立子代理评审因平台额度/传输错误未能完成 dispatch；控制器已执行全量闸门复跑与截图目视作为替代验证。

## 文件清单

新建：src/components/ComparisonMatrix.tsx、src/components/EvidenceDrawer.tsx、src/components/ExportMenu.tsx、e2e/matrix.mjs
修改：src/App.tsx、src/globals.css
---

## Fix round 1（2026-11-07，控制器执行；回应 task-9-review.md 的 F1/F2/F3）

### 修复范围

- **F1（Important）**：`src/App.tsx:788-794` `onConfirmNotice` 增加与 `handleCompare` 同语义的守卫链：`isSample || !selectionValid` 直接返回；`buildRequest()` 为 null 返回；缓存键命中（`matrixCache[pending.cacheKey] !== undefined`）返回。告知打开期间改选择至 1 篇或改选已缓存组，确认不再发请求。
- **F2（Important）**：sample 模式禁止列编辑三处守卫——reducer `column/draft/open`（App.tsx:462）与 `column/commit`（App.tsx:471）首行 `if (state.project.mode === 'sample') return state`；`ComparisonMatrix.tsx:52` `canAddColumn = !isSample && …` 隐藏添加入口。
- **F3（Important）**：本附录补齐自审专节、逐场景读数、dist SHA-256 清单、统一 gzip 口径与 RED 链说明。
- **F4–F9（Minor）**：不在本轮改产品代码；控制器裁决与去向见 progress.md 台账（F6→Task 10；F4/F5/F7/F8/F9→Task 11）。

### RED→GREEN 链（修复轮，独立目录）

1. **RED 捕前自证**：临时撤除上述 4 处守卫后，`cmp src/App.tsx task-9-head/src/App.tsx` 与 `cmp src/components/ComparisonMatrix.tsx task-9-head/…` 均逐字节 MATCH（撤除态=修复前快照态）。
2. **RED**：evidenceDir 指向 `artifacts/2026-11-07-task-9-fix-1-red`；`npm run build` RC=0；`node e2e/matrix.mjs` **RC=1，9/11**，失败恰为两条修复目标：sample 场景「sample add-column button: still present」、notice guard「confirming with 1 paper must not fire, saw 1 compare calls」。原始输出存 `fix-1-red/run.log`。
3. **恢复自证**：重新应用守卫后 `sha256sum`：App.tsx `f5180e70797170e1cbb4dfb952e85120450caeda4f052e673c033f3aef446c0b`、ComparisonMatrix.tsx `dbbb8ab0ce779e7c9c91693a4b463e389d0147da631a255932f30826ca835a41`，与撤除前记录完全一致。
4. **GREEN**：evidenceDir 指向 `artifacts/2026-11-07-task-9-fix-1`；`npm run build` RC=0；首次 `node e2e/matrix.mjs` RC=1，唯一失败为 sample 场景截图时 CDP 协议错误（`page.screenshot: Protocol error (Page.captureScreenshot): Unable to capture screenshot`，断言本身已通过，属仪器层瞬态）；**重跑 RC=0，11/11，12.8s**。该瞬态失败的证据被重跑覆盖，错误原文以本段为准记录。
5. **最初 RED 缺口（诚实声明）**：被中断 implementer 的「缺失矩阵控件」首轮 RED 未留产物（artifacts 仅存 03:12Z 的 9/10 中间轮 `2026-11-07-task-9-matrix` 与终轮）。本轮以 fix-1-red 的 9/11 负控补上「守卫撤除即红」的可复现链；最初首轮 RED 记为**未保留**，不虚构。

### 证据目录卫生

- 原 `e2e/matrix.mjs` evidenceDir 硬编码 `2026-11-07-task-9-final`，修复后首次 GREEN 运行覆盖了修复前终轮证据（10 场景、03:43Z）。该旧证据已被独立评审在覆盖前读取引用（review 载明 generatedAt），现 `task-9-final` 内为修复后首跑（11 场景、03:56Z），**仅作历史保留，不作本轮结论依据**。
- 本轮起每轮独立目录：`2026-11-07-task-9-fix-1-red`（RED）、`2026-11-07-task-9-fix-1`（GREEN，本轮权威证据）。
- `node e2e/library.mjs` 复跑刷新其自有目录 `2026-11-06-task-8-fix-1`（10/10 新鲜运行，非旧证据复制）。

### 验证命令与退出码（本轮控制器实测）

| 命令 | 结果 | 退出码 |
|------|------|--------|
| npm run build（RED 态） | dist 产出 | 0 |
| node e2e/matrix.mjs（RED 态） | 9/11，两条目标场景失败 | 1 |
| npm run build（GREEN 态） | dist 产出 index-MFPJhQc2.js | 0 |
| node e2e/matrix.mjs（GREEN 首跑） | 截图 CDP 瞬态错误 | 1 |
| node e2e/matrix.mjs（GREEN 重跑） | 11/11，12.8s | 0 |
| node e2e/library.mjs | 10/10，8.2s | 0 |
| npm test | 167 passed (167) | 0 |
| npm run typecheck | tsc --noEmit 干净 | 0 |

原始输出：`fix-1/run.log`、`fix-1/library-run.log`、`fix-1/unit-run.log`、`fix-1/typecheck-run.log`、`fix-1-red/run.log`。

### 逐场景浏览器读数（fix-1/browser-evidence.json，generatedAt 2026-11-07T04:09:30Z，failures=[]）

| 场景 | compare 调用 | search 调用 | console | blocked |
|------|------|------|------|------|
| sample frozen matrix | 0 | 0 | 0 | [] |
| empty-abstract unselectable | 0 | 1 | 0 | [] |
| live compare + drawer + fabricated unknown + Escape | 1 | 1 | 0 | [] |
| two rapid submissions（stale requestId） | 3 | 1 | 0 | [] |
| cache hit zero new requests | 2 | 1 | 0 | [] |
| export CSV equals UI + revoke | 1 | 1 | 0 | [] |
| custom columns limit/empty/duplicate/40 chars | 2 | 1 | 0 | [] |
| failed compare stable alert | 1 | 1 | 1（声明的注入 429 资源错误） | [] |
| mobile 390px no overflow | 1 | 1 | 0 | [] |
| selection guards 2–4 | 1 | 1 | 0 | [] |
| notice guard（F1 负控） | 2 | 1 | 0 | [] |

notice guard 读数语义：1 篇确认 0 调用 → 恢复 2 篇确认 1 调用 → 换组比较累计 2 调用 → 切回已缓存组点击比较 0 新增（总数保持 2）。

### Security / cache / stale-state 自审专节

- **Security**：全 React 文本节点、mark 用字符串切分，无 dangerouslySetInnerHTML；CSV 公式注入由 csvCell `^[=+\-@]` 前缀 `'` 处理（场景6 逐字节负控）；浏览器无凭据，fetch `credentials:'same-origin'`；错误正文仅白名单码映射固定中文（场景8 断言 alert 不含 quota_exhausted 与 `{`）；请求体仅 {requestId, papers(id/title/abstract≤6000), columns}，不含排除理由与完整课题（场景3 哨兵断言）；隐私告知逐字常量。F1 修复后确认路径与点击路径共用选择/缓存守卫语义，非模态告知期间的状态漂移不再突破契约。
- **Cache**：两条发起路径均先算 `matrixCacheKey(selected, columns)`，命中零网络；唯一写入点 `compare/success` 带当前 requestId 守卫且写入键=请求前计算键；sample 用独立 viewKey 展示冻结缓存；F2 修复后 sample 列编辑被 reducer 与 UI 双重拒绝，冻结视图与 localStorage 不再被破坏。
- **Stale-state**：effect cleanup abort 上一请求 + cancelled 标志 + reducer success/failure 双重 id 守卫；场景4 断言 stale 值永不渲染、未写缓存键、abortedRequests=1；场景11 覆盖告知打开期间改选择的新状态空间。
- **残留**：F4–F9 六条 Minor 按台账裁决延期（见下），均不构成契约违反；F6（恢复缓存语义再校验）与 F8（reducer id 守卫直接单测）分别挂 Task 10 / Task 11。

### 构建指纹（本轮实测，zlib 口径统一；productName=yanban-studyhack，APP_VERSION=0.1.0）

| 文件 | raw bytes | gzip bytes (zlib) | SHA-256 |
|------|------|------|------|
| dist/assets/index-MFPJhQc2.js | 226,097 | 70,788 | 3213eb18d291925216c11197ad96716074be82efcd748b9e5287be1b95e7fc4d |
| dist/assets/index-Bb8k_TEt.css | 10,074 | 2,091 | f93a4f318daddad4f001dff9ff776941fd95243055cc148122d4ab995019d32e |
| dist/index.html | 457 | 331 | 72729642e4e303e0b6d00d7785da8907c077fdd5959d981db0ca249e5ce5b306 |

首屏 JS gzip 70,788 B ≪ 200 KiB（34.6%）；首屏总 gzip 73,210 B ≪ 350 KiB（20.4%）。预算 PASS。
口径说明：正文旧表「71,520 B」为 Vite 显示口径（本轮 Vite 显示 71.53 kB），与 zlib 实测不同源；本附录与评审独立实测统一采用 zlib gzipSync 字节数，旧表数字作废以本表为准。

### 截图目视（控制器本轮亲自 Read fix-1 目录全部 12 张 PNG）

1. desktop-sample-matrix：**「添加自定义列」入口已消失**（F2 目视确认），选择框禁用、开始比较禁用、冻结 badge 与「填入 8/12 格，未知 4 格」文案正确。
2. desktop-privacy-notice：告知原文逐字、确认/取消两按钮；F5 残留可见（已选 2 篇时状态仍为选择引导文案）——已裁决延期 Task 11。
3. desktop-evidence-drawer：原生 dialog + backdrop，恰好一处 mark 精确覆盖「the reported success rate rises by 15 points on Game of 24」。
4. desktop-matrix：4/8 填入、4 未知；合法格为按钮、未知格纯文本精确文案。
5. desktop-export：导出后矩阵完整、三按钮可用、排除论文不在列表。
6. desktop-columns：自定义列「样本量」+ 移除按钮、5 列、1/15 填入。
7. desktop-compare-failure：稳定 alert 固定中文文案、选择保留、矩阵导出禁用、无自动重试迹象。
8. desktop-no-abstract：无摘要论文仍列名、checkbox 禁用、精确文案「缺少摘要，不能比较」。
9. desktop-sample-drawer：示例证据 mark 精确覆盖 ReAct 摘要片段。
10. desktop-selection-limit：4 篇已选、第 5 篇禁用并显示「最多比较 4 篇，请先取消一篇」、无摘要项独立禁用。
11. mobile-390x844-matrix：页面无横向溢出，矩阵在自身容器内滚动（仅露论文+方法两列），导出按钮纵排，中文无方框。
12. mobile-390x844-drawer：dialog 适配 390px、mark 精确、关闭按钮可见。

### 已知限制（本轮更新）

- 最初「缺失控件」RED 产物未保留（见 RED 链第 5 条）；fix-1-red 负控链可复现。
- GREEN 首跑截图 CDP 瞬态错误一次，重跑通过；该失败证据被重跑覆盖，原文记录在本附录。
- `task-9-final` 目录含被覆盖历史，仅作历史保留；本轮权威证据为 `task-9-fix-1`。
- Deno/云端、真实模型调用仍未验证（沿用正文限制）；F4–F9 延期项见台账。
