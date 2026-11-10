# Task 11 简报：移动、无障碍与异常状态精修 + 延期清理项

- 计划：`docs/superpowers/plans/2026-11-06-studyhack-workbench.md`（Task 11，行 935–963）
- 规格：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
- Base snapshot：`.superpowers/sdd/2026-11-06-studyhack-workbench/task-10-fix-1-head`（61 项清单 `task-10-fix-1-head.sha256`；动手前从项目根跑 `sha256sum -c` 核对，全 OK 才许编辑）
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
- UI 完成必须包含真实构建产物的浏览器验收和代理目视截图。
- 不自动 `git commit`、`git push`、论坛发帖或公网发布；检查点只保存证据。
- 创建 Sites/Functions/数据库、设置 Secret、改变公开访问、云端发布均须逐步取得用户授权。
- 不开启 QCA/QODER_PAT，不安装 Deno；没有 Deno 时如实保留云端兼容性验证。

## 计划 Task 11 原文

### Task 11: 移动、无障碍与异常状态精修

**Files:**
- Modify: `src/App.tsx`, `src/components/*`, `src/globals.css`
- Test: `e2e/states.mjs`, `e2e/accessibility.mjs`

**Interfaces:**
- Produces: 完整加载/空/失败/离线/存储错误状态和移动布局。

- [ ] **Step 1: 写异常和移动失败场景**

覆盖 search 429、compare 超时、非法模型响应、无摘要、localStorage 写失败、离线打开示例。390×844 下断言 `document.documentElement.scrollWidth <= innerWidth`，证据抽屉不遮挡关闭按钮，所有按钮有可访问名称。

- [ ] **Step 2: 实施最小样式与文案修复**

使用 CSS Grid/Flex 和单一横向矩阵滚动容器，页面本身不横向溢出。状态回执放入 `role="status"`，错误用 `role="alert"`；颜色不是状态的唯一表达。移动端触控目标至少 44px，动画遵循 reduced motion。

- [ ] **Step 3: 运行并目视**

Run: `npm run build && node e2e/states.mjs && node e2e/accessibility.mjs`
Expected: 全部 PASS。用 Read 工具逐张查看桌面、移动、证据、未知、429、存储失败截图，不能只检查文件存在。

## 控制器裁决：本任务承接的延期项（逐项都要有 RED→GREEN 与断言）

以下来自 Task 9 评审与 Task 10 控制器复核的台账裁决，全部并入本任务范围：

1. **F4（alertdialog 焦点/Escape）**：隐私提示为非模态 inline `role="alertdialog"`。打开时把焦点移到其内安全默认动作（取消），Escape 触发取消，关闭后焦点还原到触发按钮（沿用 ProjectSwitcher 删除对话框的既有模式）。键盘用户不必手动 Tab 寻找提示动作。e2e/accessibility.mjs 断言焦点落点与 Escape 行为。
2. **F5（提示打开且选择有效时的引导文案矛盾）**：notice 打开且选择已有效时，「选择 2–4 篇有摘要的论文后点击…」一类引导不得与当前状态矛盾；按状态给出一致文案。e2e 断言该状态下引导文本不再出现矛盾句。
3. **F7（compareItems 过度接受）**：`src/App.tsx:226` 的 `compareItems(payload, requestId)` 目前还接受未文档化的 `{requestId, items}` 形状；删除该过度接受，只认服务器契约形状（以 functions/handler.ts 的 compare 响应契约为准，先读再改）。tests/app-reducer.test.ts 或 focused 单测断言旧形状被拒（返回 null / 走稳定错误码），合法形状不变。
4. **F8（reducer requestId 守卫分支无直接单测）**：tests/app-reducer.test.ts 增加直接单测：过期 requestId 的 compare 成功/失败 action 不得写入缓存或状态（守卫分支被执行）。
5. **F9（示例导出文件名缺冻结标识）**：示例模式（`project.mode === 'sample'`）下 ExportMenu 的三个下载文件名加 `-sample` 后缀（stem 派生处改，`src/components/ExportMenu.tsx`）；`functions/core/export.ts` 核心算法一字不动。e2e 断言示例模式下载文件名含 `-sample`、真实模式不含。
6. **N1（confirm 路径缓存命中分支无直接负控）**：e2e/matrix.mjs 增加一条腿：构造「matrixCache 已含当前选择键且隐私提示打开」的状态（例如从 localStorage 恢复含缓存的课题且 privacyAccepted 未接受），打开提示后点「确认发送并比较」，断言 compare 请求数不变（缓存命中零请求）。
7. **N2（confirm 缓存命中早退留下提示打开）**：`src/App.tsx` onConfirmNotice 的缓存命中早退分支（Task 9 fix 后约 792 行）必须同时关闭提示（dispatch `compare/notice/cancel` 或复用 handleCompare 链），不得把提示留在打开态。与 N1 同一条 e2e 腿断言提示关闭。
8. **N3（reducer 示例列守卫无直接负控）**：tests/app-reducer.test.ts 增加 reducer 级负控：sample 模式下 `column/draft/open` 与 `column/commit` 必须原样返回 state（引用相等或深相等），真实模式行为不变。
9. **R10-1（library 过期场景替换）**：`e2e/library.mjs` 的 `multiProjectStorageScenario`（约 649 行等待 `/只打开第一个/`）已过期——Task 10 的多课题切换器取代了「只打开第一个」警告与「搜索后存储字节不变」两条旧行为。**只替换这一个场景**：播种两个课题后断言 (a) 切换器可达两个课题（select options 含两者），(b) 在活跃课题搜索后，**关闭态（非活跃）课题条目字节不变**（JSON.stringify 逐条比较），(c) 活跃课题正常更新入库。不得再断言旧警告文本。
   **M4 补充腿（e2e/follow-up.mjs 场景 7 扩展，Task 10 评审 M4 裁决）**：现有场景 7 只验证切换走时取消在途追新；扩展它（或紧随其后加一条腿）：切回 p-slow 后断言被中止的旧答案**没有**渲染进该课题（无旧 fresh 列表、followUp 为空默认态、localStorage 中该课题条目未被迟到答案写入）。白名单为此扩展：`e2e/follow-up.mjs` 仅允许场景 7 的 M4 扩展，其余场景一字不动。
10. **检索视图的全来源失败文案（Task 10 I1 分析 surfaced，台账已指派）**：服务端可达退化形态 HTTP 200 + `papers:[]` + `failedSources` 覆盖全部三个 live 来源时，检索视图目前显示「检索完成：…找到 0 篇」这一无条件缺席断言。修复口径与追新侧一致：该形态下文案改为「返回的来源中没有结果」一类诚实表述（不得声称检查/检索成功完成）；**检索的原子性语义不变**（search/success 合法替换文库并盖章，这是与追新的契约差异，勿动 reducer 的 papers/seenKeys/lastCheckedAt 写入）。用 `src/lib/api.ts` 已导出的 `LIVE_SOURCES` 判定（Task 10 fix-1 引入）；e2e/states.mjs 加一条腿 mock 该 200 形态并断言文案，另加 2-of-3 负控（两个来源失败、一个成功返回空 → 正常「找到 0 篇」+ 部分来源注记）。
11. **followup/success 同步 state.failedSources（Task 10 fix-1 复评 Minor，台账 R10-F1-MINOR 指派）**：`src/App.tsx` reducer `followup/success`（约 577–589 行）目前只经 applyCheck 写 `project.lastCheckFailedSources`，不同步顶层 `state.failedSources`；导致「检索成功(无失败) → 追新部分失败 → 再次追新失败」序列下，失败后 `fu.result=null`（:594），FollowUp 的 :971 回退读到旧检索的 `[]`，警告会话内丢失（reload 自愈）；顶部检索 status 行（约 797–798 行）同源不反映追新失败来源。修复：`followup/success` 返回态加 `failedSources: action.failedSources`（一行），语义保持「警告描述最近一次成功的文库更新」。tests/app-reducer.test.ts 加直接单测：followup/success 后 state.failedSources 等于 action.failedSources；既有 search/success 重置 followUp 的断言不变。

## 文件白名单（超出即违规）

- 修改：`src/App.tsx`、`src/components/*`（含 ExportMenu.tsx）、`src/globals.css`（既有规则零改动，仅追加或经证明的最小修改；若必须改既有规则，逐条在报告里证明必要性）
- 修改（裁决扩展，限定范围）：`e2e/library.mjs`（仅 R10-1 场景替换 + 证据目录 hygiene，见下）、`e2e/matrix.mjs`（仅 N1 新腿 + 证据目录 hygiene）、`e2e/follow-up.mjs`（仅 M4 场景 7 扩展腿，其余场景一字不动）、`tests/app-reducer.test.ts`（F7/F8/N3/item 11 单测）
- 新建：`e2e/states.mjs`、`e2e/accessibility.mjs`
- 只读：`functions/**`、`src/lib/**`（可 import 消费其导出，如 `LIVE_SOURCES`，不得修改）、`src/demo/**`、`e2e/harness.mjs`、其余 tests、docs、.qoder

## 证据目录 hygiene（硬要求）

- 新套件默认证据目录：`artifacts/2026-11-07-task-11-states`、`artifacts/2026-11-07-task-11-a11y`；分别支持环境变量 `STATES_EVIDENCE`、`A11Y_EVIDENCE` 覆盖（仿 e2e/follow-up.mjs:31-33 的 TASK10_EVIDENCE 模式）。RED 轮用 `*-red` 目录，GREEN 轮用默认目录，两轮绝不共目录。
- 被修改的 `e2e/matrix.mjs` 与 `e2e/library.mjs`：把硬编码 evidenceDir 改为环境变量可覆盖（`MATRIX_EVIDENCE` / `LIBRARY_EVIDENCE`），默认值改为 `2026-11-07-task-11-matrix` / `2026-11-07-task-11-library`。**历史证据目录（2026-11-06-task-8-*、2026-11-07-task-9-*、2026-11-07-task-10-*）一个字节都不许覆盖。**
- 重定向落日志前先 `mkdir -p` 目标目录（harness 只在运行时建目录）。
- 截图逐张用 Read 目视（桌面/移动/证据抽屉/未知/429/存储失败/焦点态），报告列清单与目视结论；移动端断言 scrollWidth <= innerWidth 之外还要目视确认无裁切。
- 截图仪器纪律（Task 10 fix-1 台账 R10-F1-INST）：任何 `setViewportSize` 之后、`page.screenshot` 之前必须 `await sleep(300)` 等待重绘稳定——否则 opacity 合成层（如禁用按钮）可能捕获为空白块。e2e/follow-up.mjs 三处既有调用点已带此等待（base 快照的一部分，不得移除）；新套件与新腿一律照此模式。

## 既有接口（只读消费，不得改签名）

- `e2e/harness.mjs`：`withHarness(run, { outputDir })`、`writeEvidence(name, value, dir)`、`assert`、`isDirectRun`；preview 服务真实 dist，同源守卫拦截非 127.0.0.1 请求。
- `src/lib/api.ts`：`SearchOutcome = {kind:'ok';result} | {kind:'stale'} | {kind:'error';code}`；`searchPapers(query, callerSignal?)`。
- `functions/core/diff.ts`：`applyCheck(project, found, checkedAt, failedSources)`。
- `functions/core/matrix.ts`：`matrixCacheKey`、`validateCell`、`validateMatrixPayload`。
- Task 10 新增：`State.projects`（关闭课题列表）、`State.followUp`、reducer `followup/*` 与 `project/switch|create|delete`；持久化写 `[state.project, ...closed]`；F6 显示路径 `revalidateCachedMatrix()`。
- 隐私提示原文（不得改写）：「所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送。」确认按钮「确认发送并比较」。
- 追新提示原文（不得改写）：「不会自动推送，点击时检查。」

## 验证与报告契约

1. TDD：先写全部新断言（states/a11y 套件 + matrix N1 腿 + library 替换场景 + 单测），对当前构建跑 RED 并落盘（退出码非 0、失败原因正是缺失行为）；再最小实现；GREEN 全绿。
2. 终检：`npm run build`、`node e2e/states.mjs`、`node e2e/accessibility.mjs`、`MATRIX_EVIDENCE=… node e2e/matrix.mjs`（默认新目录即可）、`LIBRARY_EVIDENCE=… node e2e/library.mjs`（应 10/10）、`node e2e/follow-up.mjs`（用 TASK10_EVIDENCE 指向新目录如 2026-11-07-task-11-followup，不得覆盖 task-10 目录）、`npm test`、`npm run typecheck`；全部记录命令与退出码。
3. dist 预算：node zlib gzipSync level 9 + SHA-256 复测首屏 JS ≤200 KiB、总量 ≤350 KiB，指纹表落盘。
4. 完整报告写入 `.superpowers/sdd/2026-11-06-studyhack-workbench/task-11-report.md`：执行经过、RED/GREEN 命令与退出码、逐场景读数、延期项 F4/F5/F7/F8/F9/N1/N2/N3/R10-1/item 10/item 11 逐项落实证据（file:line）、dist 指纹表、截图清单与目视结论、已知限制、文件清单。
5. 回给控制器仅：状态（DONE/DONE_WITH_CONCERNS/NEEDS_CONTEXT/BLOCKED）、一行测试摘要、concerns 列表。不要贴整份报告。

---

## 控制器恢复裁定（2026-11-07，前一个实施代理基础设施失败后续跑）

Ruling: 前一个 Task 11 实施代理在约 33 分钟、41 次工具调用后被宿主基础设施中断（"The request could not be completed"），非任务逻辑失败。Agent 工具无 resume 参数 ⇒ 按平台适配规则派全新代理续跑，并记录此 fallback。保留其已落盘的 RED 脚手架（重置会浪费有效的测试先行工作），由新代理验证并续完。 — 为何：partial work 经控制器实测核对，是正确的 RED-first 产物，无伪造、无越界。 — 若判错的代价：新代理发现脚手架有缺陷需局部重写，成本可控。

**控制器实测的当前树状态（相对 base `task-10-fix-1-head`，2026-11-07 15:39 现读）：**

漂移仅 2 个受管文件 + 2 个新建文件（`sha256sum -c` 现读）：
- `src/App.tsx`（FAILED）、`tests/app-reducer.test.ts`（FAILED）
- 新建 `e2e/states.mjs`（47981 B，`node --check` 通过）、`e2e/accessibility.mjs`（26703 B，`node --check` 通过）
- `e2e/library.mjs`、`e2e/matrix.mjs`、`e2e/follow-up.mjs`、`src/components/*`、`src/globals.css` **均未漂移**（仍等于 base）。
- 证据目录 `artifacts/2026-11-07-task-11-{unit-red,unit,build}/` 存在但**全空**（代理死前未落任何输出）；无 states/a11y 证据目录；无 task-11-report.md。

**已完成（实测，勿重做）：**
- `tests/app-reducer.test.ts`：F7/F8/N3/item 11 单测已写。`npx vitest run tests/app-reducer.test.ts` 现读 = **12 passed / 3 failed**。
  - F8（requestId 守卫）、N3（sample 列守卫）测试**通过**——这两项是"守卫已存在、补直接负控"的测试-only 项，base 已有守卫， correctly done。
  - F7 测试 `compareItems refuses the undocumented {requestId, items} shape`（:54）**失败** = RED 已写、GREEN 未实现。
  - item 11 两条测试（:174 sync、:183 clean）**失败** = RED 已写、GREEN 未实现；第三条（expired requestId）通过（守卫已存在）。
- `e2e/states.mjs`、`e2e/accessibility.mjs`：已创建、语法有效、带 STATES_EVIDENCE/A11Y_EVIDENCE 环境覆盖（:39 / :32），但**从未运行**，质量未验证。新代理须先对当前构建跑 RED，按实际失败迭代修正套件本身（套件断言的行为大多尚未实现，RED 是预期的）。

**待完成（全部 GREEN 生产修复 + e2e 场景编辑，逐项实测确认未做）：**
1. **F7**：`src/App.tsx:231` 仍 `if (Array.isArray(payload.items)) return payload.items`——删除此过度接受，只认 `{requestId, matrix}`；同步更新 :221–227 注释（仍描述接受 raw items）。RED 单测已在 :54。
2. **item 11**：`src/App.tsx:583–590` `followup/success` 返回态缺顶层 `failedSources: action.failedSources`（现仅 :588 写 result.failedSources 与 applyCheck 写 lastCheckFailedSources）。加一行。RED 单测已在 :174/:183。
3. **item 10**：`src/App.tsx:797` 仍无条件 `检索完成：… 找到 ${paperCount} 篇`。需按简报 item 10：search 返回 200 + papers:[] + 全部 LIVE_SOURCES 失败时改诚实文案（用 `LIVE_SOURCES` 判定，:14 已 import）；2-of-3 负控保持正常文案 + 部分来源注记（:799–800 已有部分来源注记逻辑）。**检索原子性语义不变**（search/success 仍合法替换文库）。e2e/states.mjs 须有此腿。
4. **N2**：`src/App.tsx:996` onConfirmNotice 缓存命中早退 `return` **未关闭提示**——须同时 dispatch `compare/notice/cancel`（或复用 handleCompare 链）。与 N1 同一 e2e 腿断言提示关闭 + 零 compare 请求。
5. **F9**：`src/components/ExportMenu.tsx:30` stem 派生无 `-sample` 后缀。sample 模式（`project.mode === 'sample'`）三个下载文件名加 `-sample`；`functions/core/export.ts` 一字不动。e2e 断言 sample 含 / 真实不含。
6. **F4/F5**：`src/components/ComparisonMatrix.tsx:137` 有 `role="alertdialog"` 但**无任何焦点管理**（grep useEffect/useRef/focus/onKeyDown/Escape 全空）。按简报 F4：打开移焦点到取消、Escape 取消、关闭还原触发按钮（沿用 ProjectSwitcher 删除对话框模式）；F5：notice 打开且选择有效时引导文案不得矛盾。e2e/accessibility.mjs 断言焦点落点 + Escape；states/a11y 断言 F5 文案。
7. **R10-1**：`e2e/library.mjs` `multiProjectStorageScenario`（约 :649 等待 `/只打开第一个/`）替换为多课题切换器场景（简报 item 9 三点断言）；evidenceDir 改 LIBRARY_EVIDENCE 可覆盖、默认 `2026-11-07-task-11-library`。
8. **N1**：`e2e/matrix.mjs` 加缓存命中 + 提示打开 → 确认发送零请求腿；evidenceDir 改 MATRIX_EVIDENCE 可覆盖、默认 `2026-11-07-task-11-matrix`。
9. **M4**：`e2e/follow-up.mjs` 仅场景 7 扩展切回 p-slow 断言旧答案未渲染腿；其余场景一字不动；TASK10_EVIDENCE 指向新目录。
10. 移动布局 / role=status / role=alert / 44px 触控 / reduced motion / 390×844 scrollWidth<=innerWidth（简报 Step 2）——`src/globals.css` 与组件按需最小追加；states/a11y 套件断言。
11. 终检全链 + dist 指纹 + 逐张截图目视 + task-11-report.md（按上方验证与报告契约）。

**新代理纪律：** 先 `sha256sum -c .superpowers/sdd/2026-11-06-studyhack-workbench/task-10-fix-1-head.sha256`（从项目根）确认漂移恰为上述 4 文件，再动手。保留既有 RED 单测与两套件脚手架，在其上续完；若发现脚手架断言有误，修正并说明。禁止派生子代理。RED 轮用 `*-red` 证据目录，GREEN 轮用默认目录，绝不共目录、绝不覆盖历史 task-8/9/10 目录。