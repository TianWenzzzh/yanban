# Task 9 Fix round 1 独立复审 — F1/F2/F3 addressing 窄域复核

复审员：独立复审（只读评审；未修改任何产品/测试/证据文件，未派生子代理，未调用真实模型或云端资源；唯一写入为本文件）
日期：2026-11-07
项目根：D:/AIC智能体互联/code/yanban-studyhack（非 Git 仓库，以快照目录对比代替 git）
输入：task-9-brief.md、task-9-review.md（F1/F2/F3 Important，F4–F9 Minor）、task-9-report.md（含 Fix round 1 附录）、task-9-fix-1-review-package.diff（146 行、3 文件）、artifacts/2026-11-07-task-9-fix-1/、artifacts/2026-11-07-task-9-fix-1-red/

## 判定

| 维度 | 判定 |
|------|------|
| Spec compliance | **PASS** |
| Code quality | **APPROVED** |
| Findings | 3 条：Critical ×0，Important ×0，Minor ×3（N1–N3，均非阻断） |

**F1/F2/F3 addressed，无新增阻断项。** F4–F9 延期裁决（F6→Task 10；F4/F5/F7/F8/F9→Task 11）复核后无一条实为契约违反，不需升级。

## 复审方法与独立证据（命令 + 退出码/读数）

1. 工作区一致性：`cmp` 现网 `src/App.tsx`、`src/components/ComparisonMatrix.tsx`、`e2e/matrix.mjs` 与 `task-9-fix-1-head/` 快照 → 三件全 MATCH；`sha256sum` App.tsx=`f5180e70…446c0b`、ComparisonMatrix.tsx=`dbbb8ab0…835a41`，与报告附录第 3 条及 `task-9-fix-1-head.sha256` 清单逐字一致。
2. 越界检查：`diff -rq task-9-head task-9-fix-1-head` → 仅上述 3 文件 differ（RC=1，预期）。
3. **diff 完整性/负控前提的独立证明**：在内存中将 fix-1 diff 逐 hunk 反向应用于现网三文件（不写盘），结果与 `task-9-head/` 对应文件逐字节相等（三件均 REVERSE-MATCH，hunk 无歧义命中）。这同时证明：diff 恰好等于两快照间的全部增量（无隐藏改动），且报告「撤除守卫态 = task-9-head 逐字节 MATCH」的 RED 前提在当前字节上可复现。
4. 只读复跑：`npm run typecheck` → **RC=0**（tsc --noEmit）。未跑 build/test/e2e（会写产物，违反本次边界）。
5. dist 独立复算（node zlib.gzipSync 默认级 + crypto sha256，只读）：
   - `dist/assets/index-MFPJhQc2.js` raw 226,097 / gzip 70,788 / SHA-256 `3213eb18d291925216c11197ad96716074be82efcd748b9e5287be1b95e7fc4d`
   - `dist/assets/index-Bb8k_TEt.css` raw 10,074 / gzip 2,091 / SHA-256 `f93a4f318daddad4f001dff9ff776941fd95243055cc148122d4ab995019d32e`
   - `dist/index.html` raw 457 / gzip 331 / SHA-256 `72729642e4e303e0b6d00d7785da8907c077fdd5959d981db0ca249e5ce5b306`
   三件与报告附录指纹表**逐字吻合**；总 gzip 70,788+2,091+331=73,210 B，与附录一致；JS 70,788 B ≪ 200 KiB、总 73,210 B ≪ 350 KiB，预算 PASS。dist/assets 仅两文件，无未清单产物。
6. GREEN 证据现读：`fix-1/browser-evidence.json` generatedAt 2026-11-07T04:09:30.357Z、failures=[]、11 场景全 PASS；逐场景 compare/search/console 读数与报告附录表**逐行对账一致**（sample 0/0；no-abstract 0/1；live 1/1；stale 3/1 且 requestFailures 恰 1 条 net::ERR_ABORTED；cache 2/1；export 1/1；columns 2/1；failure 1/1 且 console 仅 1 条声明的 429；mobile 1/1；selection 1/1；notice guard 2/1）。notice guard 的 compareBodies 仅两条、各 2 篇（[live-a,live-b] 与 [live-b,live-c]），**无 1 篇请求体**——负控断言的实物佐证。
7. RED 证据现读：`fix-1-red/run.log` 9/11、失败恰为「sample add-column button: still present」与「confirming with 1 paper must not fire, saw 1 compare calls」；`fix-1-red/browser-evidence.json` generatedAt 04:06:58Z、failures 同两条。runner 失败置 process.exitCode=1（e2e/matrix.mjs:1290-1292,1299），与报告 RC=1 表项自洽。
8. 覆盖事件核实：`task-9-final/browser-evidence.json` 现为 generatedAt 03:56:23Z、11 场景——与报告「修复后首跑覆盖旧终轮、仅作历史保留」的声明吻合。
9. 旁证日志现读：`fix-1/unit-run.log` 13 files / 167 passed；`fix-1/library-run.log` 10/10、8.2s；`fix-1/typecheck-run.log` 干净。
10. 截图亲自目视 2 张（Read PNG）：
    - `fix-1/desktop-1440x1000-sample-matrix.png`：比较列区仅四个默认列 chip，**「添加自定义列」入口与移除按钮均不存在**；选择框禁用、开始比较禁用、冻结 badge 与「填入 8/12 格，未知 4 格」文案正确（F2 目视确认）。
    - `fix-1/desktop-1440x1000-privacy-notice.png`：告知原文逐字、确认/取消两按钮；live 模式添加入口正常存在；F5 残留文案可见（已裁决延期 Task 11，与报告声明一致）。

## A. F1/F2 逐条核对（守卫真实存在且语义闭合）

### F1 — 确认路径守卫（src/App.tsx:788-794）

- 现网代码：`onConfirmNotice` 首行 `if (isSample || !selectionValid) return`，继而 `buildRequest()` null 返回、`state.project.matrixCache[pending.cacheKey] !== undefined` 返回，最后才 dispatch `compare/submit`。与 diff 120-132 行一致。
- **缓存复查键一致性**：两条发起路径共用同一 `buildRequest()`（App.tsx:692-695），其 cacheKey=viewKey；live 下 viewKey=`matrixCacheKey(selectedPapers, state.project.columns)`（App.tsx:659-661）。确认路径的命中判定（792）与点击路径（702）为同一表达式、同一键来源，语义闭合。
- **选择校验一致性**：`selectionValid`（App.tsx:664，2–4 篇）与 handleCompare 首行（698）同源；selection 只能经 `selection/toggle` 进入，该 reducer 拒绝 `abstract===''`（App.tsx:412），故确认路径不可能带无摘要论文；compare 状态不持久化，恢复态 selection 为空，无旁路。
- isSample 守卫为纵深防御（sample 下 handleCompare 不开告知，noticeOpen 无从置位）。
- 负控佐证：RED 态该路径实发 1 篇请求（run.log 第 13 行），GREEN 态 0 请求且随后合法确认恰 1 请求（正对照），证明断言咬住了真实行为。

### F2 — sample 列编辑冻结（App.tsx:462,471；ComparisonMatrix.tsx:52）

- reducer `column/draft/open`（462）与 `column/commit`（471）首行 sample 守卫真实存在；`canAddColumn = !isSample && …`（ComparisonMatrix.tsx:52）隐藏入口，124 行按钮随之不渲染；125-127 行的满额提示在 sample 下因 customColumns=0 不触发，无误导文案。
- **column/remove 旁路验证**：reducer 498-507 无 isSample 守卫，但 499 行拒绝默认列键、501 行对不存在键 no-op。sample 项目的列只可能是 DEFAULT_COLUMNS：`loadSampleProject()` 固定 `columns = DEFAULT_COLUMNS`（src/demo/loadSample.ts:15）；sample 态下 commit 已被拒；mode 转移只有 `search/success → 'live'`（App.tsx:326）与 initialState 恢复两条，不存在 live→sample 的产品路径；恢复 sample 时 compare 为 EMPTY_COMPARE（draftLabel=null），`column/draft/change` 因 null 直接 return（468）。故 sample 下 remove 恒为 no-op，**冻结视图不可经 remove 破坏**。手改 localStorage 注入自定义列属 F6 类本机自损，已裁决延期，不构成产品可达路径。
- 目视与 RED 双重佐证（见上）。

## B. F1 负控场景断言质量（e2e/matrix.mjs:1201-1254）

- 计数来源真实：`trace.compareCalls` 在 COMPARE_ROUTE 拦截器内对**真实发出的请求**push（matrix.mjs:228-232），非 DOM 推断；`app.finish()`（254-282）另断言 blocked=[]、零 pageerror、零未解释 console error、abort 账本相等。
- 正对照齐备：非法确认后恢复 2 篇再确认断言恰 1 请求（1230）；换组比较后记录 callsBeforeCacheHit=2（1237）；切回缓存组点击比较断言零新增（1245）。若守卫缺失，请求会立即到达本地拦截器——RED 轮实测「saw 1」证明该断言方向会红，sleep 不构成假绿掩蔽。
- sleep(100)/sleep(300) 仅为渲染/请求 settle：其失效方向是假红（守卫缺失但请求迟于 300ms 才计数的概率在本地 mock 下可忽略，且后续正对照会暴露计数链路失效），不是削弱断言。checkBox 重试循环有仪器限制注释（339-343），上限守卫另有场景 10 独立断言。
- 覆盖缺口见 N1：缓存命中腿实际走点击路径而非确认路径。

## C. F3 附录要素齐备性（task-9-report.md:56-150）

| 要素 | 判定 | 证据 |
|------|------|------|
| security/cache/stale 自审专节 | 齐备 | 报告 112-117 行，三小节 + 残留声明；内容与现网代码核对无误（唯一缓存写入点 compare/success 带 id 守卫 App.tsx:437,442；stale 三重防护 596-608） |
| 逐场景读数表 | 齐备且对账一致 | 报告 96-110 行 vs browser-evidence.json 现读，11 行全吻合；notice guard 语义说明（110 行）与 compareBodies 实物一致 |
| dist SHA-256 清单 | 齐备且独立复算吻合 | 报告 121-125 行三件 raw/gzip/SHA 与本人复算逐字相同；productName/APP_VERSION 声明在 119 行 |
| gzip 口径统一 | 齐备 | 128 行声明 zlib gzipSync 口径、旧 Vite 数字作废；本人复算同口径吻合 |
| RED 链 + 最初 RED 未保留诚实声明 | 齐备 | 65-71 行：撤除自证→RED 9/11→恢复哈希自证→GREEN；第 5 条明确最初 RED「未保留，不虚构」；fix-1-red 产物现读吻合 |
| 证据目录覆盖事件 | 齐备 | 73-77 行声明 task-9-final 被覆盖、仅作历史；本人现读该目录确为 03:56Z/11 场景，与声明吻合 |
| GREEN 首跑 CDP 瞬态诚实记录 | 齐备 | 70、148 行记录错误原文与重跑；该首跑证据已被覆盖，本人无法独立复核（见已知限制），最终 GREEN 证据完整 |

## D. 越界与新缺陷检查

- diff 仅 3 文件（e2e/matrix.mjs、src/App.tsx、src/components/ComparisonMatrix.tsx），与快照 diff -rq 及内存反向应用三重确认；无新建生产模块、无顺手改动。
- 修复未引入回归：合法确认路径正对照通过；11 场景全绿、167 单测与 library 10/10 日志在案；typecheck 本人复跑 RC=0。
- 新发现仅 N1–N3 三条 Minor（覆盖/措辞/UX 残留），无契约违反、无安全面扩大。

## Findings（本轮新增，均 Minor、非阻断）

### N1 — Minor（测试覆盖/措辞）notice guard 的缓存命中腿未走确认路径，App.tsx:792 分支无直接负控
- 位置：e2e/matrix.mjs:1199（docstring）、1242-1246（点击 compareButton）、1249（receipt 措辞）；src/App.tsx:792。
- 事实：场景 11 首次成功比较后 privacyAccepted=true，告知不再重现；故「切回已缓存组」一步走的是 handleCompare 的缓存守卫（702，场景 5 已覆盖），**onConfirmNotice 的缓存复查分支（792）未被任何 e2e 执行**；RED 轮也只咬住 selectionValid 腿与 F2。docstring「confirming with a cached selection must NOT fire」与 receipt「both blocked at confirm」措辞超出实测范围。
- 不升级理由：792 与已证守卫 702 为同键同表达式，静态语义闭合；可达路径窄（恢复态已有缓存 + 告知打开期间换选缓存组）。产品契约未被违反。
- 建议：Task 11/15 补一条「种子缓存组 + 未缓存组开告知 + 换选缓存组 + 确认 → 零请求」场景，并修正 docstring/receipt 措辞。

### N2 — Minor（UX 残留）确认路径缓存命中早退后告知框不关闭
- 位置：src/App.tsx:792。
- 事实：命中缓存时 `return` 不 dispatch，noticeOpen 保持 true；缓存矩阵已在告知框后方渲染，用户需手动点「取消」或再点「开始比较」（后者同样早退）才能收起告知。零请求契约满足，仅交互残留。
- 建议：该分支改 dispatch `compare/notice/cancel`，或让确认直接复用 handleCompare 判定链（顺带消除 N1 的双份守卫维护面）。

### N3 — Minor（纵深防御无直接负控）reducer 的 sample 列守卫未被测试执行
- 位置：src/App.tsx:462,471。
- 事实：RED 轮 sample 场景在 expectAbsent（UI 入口）即失败，未触达 reducer；UI 隐藏入口后这两行在 e2e 中不可达，与 F8 同类（守卫分支无直接覆盖）。tests/ 不在本轮文件清单，未补单测属合规延期。
- 建议：并入 Task 11 台账，与 F8 一起补 reducer 级负控（sample 态 dispatch column/draft/open、column/commit 断言 state 不变）。

## 已知限制（本复审）

- 未复跑 build/test/e2e（写产物边界）；167 单测、library 10/10、GREEN 11/11 为日志/JSON 现读佐证 + 本人 typecheck 与 dist 复算交叉验证，非本人复跑。
- GREEN 首跑 CDP 瞬态错误的原始证据已被重跑覆盖，仅报告声明可查；最终 GREEN 与 RED 证据链完整，不影响判定。
- 「撤除态=task-9-head」以内存反向应用逐字节复现证明，非历史 cmp 记录复核。
- 截图本人目视 2/12 张（sample-matrix、privacy-notice，恰为 F2/F1 相关面）；其余 10 张沿用控制器逐张目视记录。
- Deno/云端/真实模型沿用报告限制，未触碰。

## 结论

F1 的三重守卫与点击路径同键同语义、F2 的 UI+reducer 双守卫在可达路径上闭合（remove 旁路经默认列 no-op 验证排除）、F3 附录七要素齐备且指纹/读数/覆盖事件均经独立对账。修复 diff 精确限于 3 文件且反向应用可逐字节还原修复前快照。**F1/F2/F3 addressed，无新增阻断项**；Spec compliance PASS，Code quality APPROVED；遗留 N1–N3 三条 Minor 建议并入 Task 11/15 台账。