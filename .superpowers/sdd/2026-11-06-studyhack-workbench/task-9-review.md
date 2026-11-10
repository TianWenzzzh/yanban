# Task 9 独立评审 — 比较矩阵、证据抽屉与导出界面

评审员：独立评审（未派生子代理，未修改任何产品/测试/证据文件，未调用真实模型或云端资源）
日期：2026-11-07
输入：task-9-brief.md、task-9-report.md、task-9-review-package.diff（2245 行，git diff --no-index，RC=1）

## 判定

| 维度 | 判定 |
|------|------|
| Spec compliance | **FAIL**（1 条可达的契约违反 + 报告必备要素缺失；其余条目全部覆盖） |
| Code quality | **CHANGES_REQUESTED** |
| Findings | 9 条：Important ×3，Minor ×6，Critical ×0 |

FAIL 的范围很窄：核心矩阵/抽屉/导出/缓存/stale 防护实现质量高、e2e 诚实且 10/10 可复核；但隐私确认路径存在一个绕过选择校验与缓存命中的真实缺口（F1），且报告缺少简报明确要求的若干要素（F3）。两者修复量都很小。

## 评审方法与独立证据

- 逐行读完 diff 包全部 2245 行；用 Read 核对支撑契约 `functions/core/matrix.ts`（validateCell/validateMatrixPayload/matrixCacheKey）、`functions/core/export.ts`（visiblePapers/csvCell/matrixToCsv/projectToMarkdown）、`e2e/harness.mjs`（真实 dist + vite preview + 本地 Edge）、`src/lib/store.ts`（恢复仅形状校验）。
- 工作区一致性：`src/App.tsx`、`src/globals.css`、三个新组件、`e2e/matrix.mjs` 共 6 个文件与 diff 中 task-9-head 快照逐字节 `cmp` 全部 MATCH。diff 只含允许清单内的 6 个文件，无越界新建生产模块。
- 独立复跑（只读）：`npm run typecheck` → **退出码 0**（tsc --noEmit，无文件写入）。
- 独立实测 dist（只读计算）：
  - `dist/assets/index-ChOCskjK.js` raw 225,979 B，gzip 70,775 B，SHA-256 `7632cd40cd2abd9d0f35f97a0f6a1a7033b52e4b5ac6d5c610813b413ba87a65`
  - `dist/assets/index-Bb8k_TEt.css` raw 10,074 B，gzip 2,091 B，SHA-256 `f93a4f318daddad4f001dff9ff776941fd95243055cc148122d4ab995019d32e`
  - `dist/index.html` raw 457 B，gzip 328 B，SHA-256 `922d469bb2704c8175d8d0bc0f6f8e4d4b2886315ab64dadbcd01b91d89d4e33`
  - 首屏 JS gzip 70,775 B ≪ 200 KiB；总 gzip 73,194 B ≪ 350 KiB。预算 PASS。报告"71,520 B"引用的是 Vite 口径，与 zlib 实测 70,775 B 不一致，但其总和 73,194 B 与实测完全吻合（见 F3）。
- 浏览器记录复核：`artifacts/2026-11-07-task-9-final/browser-evidence.json`（generatedAt 2026-11-07T03:43Z）10 场景全 PASS、failures=[]；逐场景 compareCalls/searchCalls 读数与场景语义一致（sample 0/0；live 1/1；stale 3/1 含一次重试；cache 2/1；failure 1/1 等），consoleMessages 为空或仅声明的 429 资源错误。
- RED 链复核：`artifacts/2026-11-07-task-9-matrix/browser-evidence.json`（03:12Z）9/10，唯一失败正是报告所述 export markdown 引号断言，与报告根因叙述吻合。但"对缺失矩阵控件捕获 RED"的那一轮证据未保留（见 F3）。
- 截图亲自目视（Read 4 张 PNG）：
  1. `mobile-390x844-matrix.png`：390px 无页面横向溢出；矩阵仅露出"论文+方法"两列、在自身容器内滚动；未知格文案正确；导出按钮纵向排列；中文无方框。
  2. `desktop-1440x1000-evidence-drawer.png`：原生 dialog 居中 + backdrop；标题、完整摘要、结论可见；**恰好一处 mark** 精确覆盖 "the reported success rate rises by 15 points on Game of 24"；关闭按钮可见。
  3. `desktop-1440x1000-privacy-notice.png`：告知原文逐字正确，确认/取消两按钮；矩阵导出按钮此时禁用。注意到状态文案在已选 2 篇时仍显示"选择 2–4 篇…"（F5）。
  4. `desktop-1440x1000-sample-matrix.png`：冻结示例 badge + "冻结示例矩阵（快照缓存，不发起比较请求）：填入 8/12 格，未知 4 格"；选择框禁用、开始比较禁用；**但"添加自定义列"按钮可见可用**（F2 的目视证据）。

## Spec compliance 逐条对照

证据引用格式：`diff:N` = review-package.diff 行号；`场景N` = e2e/matrix.mjs 场景（名称见 runner，diff:1200-1211）。

### Required product behavior（简报 63–87 行）

| # | 需求 | 判定 | 证据 |
|---|------|------|------|
| 1 | 选择 UI 面向当前可见论文；无摘要不可选且文案精确 | PASS | papers={shownPapers}（App.tsx:773，shownPapers=visiblePapers，App.tsx:565）；reducer 拒绝 abstract===''（diff:1552）；NO_ABSTRACT_NOTE 精确常量（diff:1828）；场景2 断言 isDisabled + 精确文案 + 仍列名 |
| 2 | 仅 2–4 篇可比较；上限不隐藏已选 | PASS（点击路径）/ **F1**（确认路径） | MIN/MAX 常量（diff:1833-1834）；reducer 硬停（diff:1556）；blocked 只锁未选项（diff:1886）；场景10 全面断言。缺口：onConfirmNotice 不复查 selectionValid（App.tsx:786-789，diff:1785-1788） |
| 3 | 默认四列；自定义≤2，满额隐藏入口；key/label 非空≤40、key 唯一 | PASS | customCount/nextColumnIndex（diff:1519-1527）；commit 四重校验（diff:1609-1634）；maxLength=40（diff:1937）；canAddColumn 隐藏入口（diff:1873,1945）；场景7 断言空名/重名/40 字符/满额隐藏/键唯一 |
| 4 | sample 永不调 /compare；按整组键展示缓存并标识冻结 | PASS（展示公式）/ **F2**（列编辑可破坏冻结视图） | isSample 分支 viewKey（diff:1708-1710，App.tsx:657-658）；handleCompare 首行拒绝（diff:1747）；状态文案"冻结示例矩阵（快照缓存，不发起比较请求）"（diff:1733）；场景1 compare 路由被调即 throw + 0 调用断言 |
| 5 | 首次成功前隐私告知，原文精确，确认/取消，取消零请求 | PASS（主路径）/ **F1**（确认时状态已变） | PRIVACY_NOTICE 逐字常量（diff:1831）；privacyAccepted 仅成功置位（diff:1589）；场景3 取消零请求、场景8 失败后告知重现 |
| 6 | 新 UUID、abort 上一请求、先算缓存键、命中零网络、POST 相对路径仅 {requestId,papers,columns}、摘要截断、45s 超时 | PASS（点击路径）/ **F1**（确认路径绕过缓存复查） | buildRequest crypto.randomUUID（diff:1743）；effect cleanup abort（diff:1689-1692）；handleCompare 缓存前置（diff:1751）；COMPARE_PATH 相对（diff:1346）；body 仅三字段、abstract.slice(0,6000)（diff:1453-1459）；AbortSignal.timeout(45_000)+any（diff:1451-1452）；场景3 断言 body 键集/UUID/≤6000/不含 exclusionReason 与完整课题 |
| 7 | 仅当前 requestId 可更新；失败保留选择/列、稳定 alert、无自动重试 | PASS | reducer 双重守卫（diff:1577,1596）+ effect cancelled 标志（diff:1683）；failure 不动 selection/columns（diff:1595-1598）；场景4 断言 stale 值永不渲染且未写缓存键、abortedRequests=1；场景8 断言无重试、选择保留 |
| 8 | 展示前 validateMatrixPayload，校验后才写同一键；伪造格=未知 | PASS | runCompare 返回前校验（diff:1504-1507）；compare/success 才写 matrixCache[action.cacheKey]（diff:1580-1583）；场景3 断言 87%/Toolformer 不出现、缓存计数由客户端重算（filled 4/unknown 4）、键=matrixCacheKey(selected,columns) |
| 9 | table+scope；合法格原生 button 含标题+列名；未知格精确文案非按钮；mark 仅精确匹配 | PASS | th scope=col/row（diff:1976-1983）；aria-label 含标题与列名（diff:1994）；未知 td 纯文本（diff:1986-1987）；highlight indexOf 精确切分、null 不高亮（diff:2035-2040）；场景1/3 断言 mark 唯一且等于证据原文 |
| 10 | 原生 dialog；开则移焦；Escape 关闭并还原焦点 | PASS | showModal（diff:2053）；origin 捕获于 showModal 前、close 事件还原（diff:2052-2058）；场景3 Escape 后 activeName===triggerName |
| 11 | 三种导出；Blob 点击后 revoke；消费同一可见数组与当前矩阵/列 | PASS | ExportMenu papers={shownPapers} matrix={displayMatrix} columns={state.project.columns}（diff:1797-1802）；download 点击后立即 revoke（diff:2107-2114）；场景6 逐字节比对 EXPECTED_MATRIX_CSV/EXPECTED_PAPERS_CSV（含公式转义 `'=""…`）、created/revoked 全账本相等、二次导出亦 revoke |
| 12 | 加载禁用比较+进度文本；完成 role=status / 失败 role=alert | PASS | compareDisabled 同键禁用（diff:1720）；"正在比较 N 篇 × M 列"（diff:1727）；role=status/alert（diff:1953-1954）；场景4 加载禁用断言、场景8 alert 断言 |
| 13 | 移动无页面横向溢出；表格自有滚动容器 | PASS | .matrix__scroll overflow-x:auto + min-width（diff:2198-2199,2242）；场景9 断言 scrollWidth≤innerWidth 且 wrapper 内滚、drawer  fits viewport；本人目视 mobile 截图确认 |

### 全局约束透镜

| 约束 | 判定 | 证据 |
|------|------|------|
| 示例/真实明确标识 | PASS | 冻结示例 badge、状态文案、Markdown 模式行；场景1/6 断言。CSV 文件内部无示例标记见 F9 |
| 无证据/伪造→未知 | PASS | validateCell（matrix.ts:31-41）在展示前执行；场景3 负控（伪造数字 87%、伪造专名 Toolformer）均未知 |
| 测试禁调真实模型 | PASS | 仅两条同源 route mock；`**/*` 路由拦截非 127.0.0.1 并 abort，finish 断言 blocked=[]（diff:214-219,262）；sample 的 compare 处理器被调即 throw |
| 真实构建产物浏览器验收+截图目视 | PASS | harness 起 vite preview 服务真实 dist（harness.mjs:67-96）；12 张截图落盘；报告称控制器目视 6 张，本人另目视 4 张 |
| 每次比较 2–4 篇有摘要 | **F1** | 点击路径有守卫；确认路径可发出 1 篇请求 |
| 导出后 revoke Object URL | PASS | diff:2113；场景6 账本断言 |
| 请求前算 matrixCacheKey，命中零调用；成功后写同一键 | PASS（点击路径）/ **F1** | diff:1750-1751、1582；场景5 命中零新增请求 |
| 每次点击新 UUID 并取消上一请求；仅当前 requestId 更新 | PASS | diff:1743、1689-1692、1577；场景4 |
| 自定义列≤2，满额隐藏入口 | PASS | diff:1873,1945-1948；场景7 |
| 隐私告知原文 | PASS | diff:1831 逐字；场景3 getByText exact |
| 无摘要文案/不可选 | PASS | diff:1828,1896；场景2 |
| 未知格文案 | PASS | diff:1830,1987；场景1/3 |
| 原生 dialog + Escape 还原焦点 + mark 精确 | PASS | diff:2042-2083；场景1/3 |
| 390px 容器内滚动 | PASS | 场景9 + 目视 |
| 文件清单 | PASS | diff 仅 6 个允许文件；工作区 cmp 全 MATCH |

### Browser e2e requirements（简报 89–103 行）

7 个规定场景全部覆盖且超额（10 场景）：规定 1→场景1，2→场景2，3→场景3，4→场景4，5→场景5，6→场景6，7→场景9；另加列上限/失败/选择上限三场景。role/label 定位（无 CSS 类定位；`locator('table')`/evaluate 内 tag 选择仅作证据读取，合规）。外部主机阻断并断言。证据目录 ASCII（2026-11-07-task-9-final）。零未解释控制台错误（finish 的 allowedStatuses 仅声明注入的 429）。

### TDD 与验证序列（简报 105–113 行）

- 最终 build+matrix 10/10、167 单测、typecheck：报告有命令+退出码表；本人独立复跑 typecheck=0，e2e 记录与产物吻合。**未独立复跑 npm test / e2e**（会写入 artifacts/node_modules 缓存，违反本次"零写入"边界）——列为已知限制。
- "对缺失控件捕获 RED"：任务列表声称完成，但 artifacts 中仅存 03:12Z 的 9/10 中间轮与 03:43Z 的终轮；最初 RED 证据未保留，报告亦未给出该轮命令/输出（F3）。
- dist SHA 复算：报告未含 SHA-256（交付规则明确要求），本人已补测（见上）。

## Findings

### F1 — Important（spec + quality）隐私确认路径绕过选择校验与缓存命中守卫
- 位置：`src/App.tsx:786-789`（diff:1785-1788）`onConfirmNotice` 仅判 `buildRequest() !== null`；`buildRequest`（App.tsx:700-703 区域，diff:1741-1744）只在 `selectedPapers.length === 0` 时返回 null。
- 复现路径：告知框是内联 `role="alertdialog"` div（ComparisonMatrix.tsx:136-142），**非模态**，打开期间上方 checkbox 仍可操作。用户打开告知后取消勾选至 1 篇再点"确认发送并比较"→ 发出 1 篇论文的 POST，违反"每次比较选择 2–4 篇"；若改为勾选另一组**已缓存**的 2 篇再确认 → 明明缓存命中仍发请求，违反"命中则零模型调用"。服务端会拒绝前者（invalid_input），但契约在客户端已被突破，且后者浪费真实配额/模型调用。
- 现有 10 场景均未覆盖"告知打开期间改变选择"这一状态空间。
- 建议修复（小改）：`onConfirmNotice` 复用 `handleCompare` 的守卫链（selectionValid + 缓存命中复查），或让确认 dispatch 前走同一判定函数；并补一条 e2e：告知打开→改选择→确认，断言 1 篇时零请求、缓存组零请求。

### F2 — Important（quality）sample 模式允许添加自定义列，破坏冻结示例视图并持久化改动
- 位置：`src/components/ComparisonMatrix.tsx:52,124`（canAddColumn 无 isSample 条件）；reducer `column/draft/open`/`column/commit`（App.tsx:461,469）无 isSample 守卫。
- 目视证据：`desktop-1440x1000-sample-matrix.png` 中"添加自定义列"按钮可见可用（选择框与开始比较均已禁用，唯独列编辑漏网）。
- 后果：sample 下提交新列 → project.columns 变更 → viewKey 不再匹配冻结缓存 → 示例矩阵消失（状态文案变为"当前论文集合与之不一致，无法展示"），且改动经 save effect 写入 localStorage，"冻结"示例被持久化修改。移除该列可恢复（缓存未丢），故非数据丢失，但违背冻结示例只读的产品意图。
- 建议：sample 模式隐藏添加入口并在 reducer 拒绝 column/commit（与 compare/selection 的 isSample 守卫对齐）。

### F3 — Important（spec：报告契约）task-9-report.md 缺少简报 121 行要求的必备要素
- 缺"security/cache/stale-state self-review"专节（简报明确要求）；
- 缺逐场景浏览器读数（仅 10/10 汇总；读数实际存在于 browser-evidence.json，报告应引用或摘录）；
- 缺最初"缺失矩阵控件"RED 轮的命令/退出码/输出，artifacts 中也无该轮证据（仅 03:12Z 中间轮与终轮），RED→GREEN 链不连续；
- 缺 dist SHA-256 与产物指纹清单（.qoder/rules/delivery.md 明确要求；本人已补测，见上）；
- 数字口径不一致：JS gzip 写"71,520 bytes（Vite 报告）"，zlib 实测 70,775 B；其总和 73,194 B 却与 zlib 实测吻合，说明两行用了不同口径。预算结论不受影响，但报告应统一口径。
- 建议：追加 Fix round 报告补齐上述要素（不改产品代码即可消除本条）。

### F4 — Minor（a11y）隐私告知 alertdialog 无焦点管理
`role="alertdialog"` 但无 aria-modal、打开不移焦、无 Escape 取消（ComparisonMatrix.tsx:136-142）。键盘用户需自行 Tab 到确认按钮。简报只要求"明确的确认/取消路径"，故非违约；建议打开时聚焦确认按钮或改用原生 dialog。

### F5 — Minor（UX 文案）已选满 2 篇且告知打开时，状态仍提示"选择 2–4 篇…后点击开始比较"
privacy-notice 截图可见。displayMatrix 未定义时 matrixStatus 一律落到选择引导文案（App.tsx:677-681），与当前已选状态矛盾。建议按 selectionValid 分支细化。

### F6 — Minor（纵深防御）localStorage 恢复的 matrixCache 未经语义再校验即展示
store.isProject 仅形状校验（store.ts:15）；initialState 恢复后 displayMatrix 直接渲染缓存格。写入时已校验，正常链路安全；但手改 localStorage 可让伪造格以"合法"面貌展示（React 文本渲染，无 XSS，仅本机自损）。建议展示前对缓存格过一次 validateCell，或在 Task 10/11 统一处理。

### F7 — Minor（契约宽收）compareItems 额外接受未文档化的 {requestId, items} 形状
App.tsx（diff:1432-1447）。Task 7 契约只有 {requestId, matrix}。多收一种形状无害但扩大攻击面/维护面，建议删除 items 分支或注释其来源。

### F8 — Minor（测试覆盖）reducer 的 requestId 守卫无直接测试
e2e 靠 abort 使 stale 响应永不到达，故 `compare/success`/`compare/failure` 的 id 不匹配分支（App.tsx:434,452 区域）未被任何测试执行；代码注释承认这一点并导出 reducer 作单测缝，但 tests/ 不在文件清单内、本轮未补单测。场景4 通过"stale 未写缓存键 + 重试真发请求"间接验证了行为，属可接受的替代证据；建议 Task 11/15 补 reducer 级负控。

### F9 — Minor（标识）示例矩阵 CSV 文件内部无"冻结示例"标记
matrixToCsv 输出与真实矩阵同构，文件名词干来自 query；Markdown 有模式行而 CSV 没有。UI 内标识充分，导出文件脱离 UI 后示例/真实不可区分。建议 ExportMenu 在 sample 模式给文件名加 `-sample` 后缀（不改 Task 5 核心算法）。

## Code quality 审查

### 正确性
- compare 客户端结构清晰：相对路径、redirect:'manual' + opaqueredirect 处理、401/403 专码、AbortSignal.any(调用方, 45s 超时)、每个 await 后复查 callerSignal.aborted、abandon() 主动 cancel 未读 body。stale 双重防护（effect cancelled + reducer id 守卫）。
- 缓存键用生产 matrixCacheKey（含 validator 版本、id/title/abstract、columns），选择/列变更即换键；lastCommittedKey 区分"本次完成"与"来自缓存"回执，避免把缓存谎报为新结果。
- validateMatrixPayload 以浏览器侧 papers 重建行（标题取本地），服务端伪造标题无法注入 UI（场景3 负控）。伪造数字/专名由 unsupported() token 检查拦截。
- 自定义列键 custom-N 计数器从已存列恢复最大值+1，跨刷新唯一；label 查重忽略大小写；40 字符双重防线（maxLength + reducer）。
- 除 F1/F2 外未发现正确性缺陷。

### 安全性
- 无 XSS：全部 React 文本节点，无 dangerouslySetInnerHTML；mark 用字符串切分而非 innerHTML。
- CSV 公式注入由 csvCell 的 `^[=+\-@]` 前缀 `'` 处理（export.ts:12），场景6 以 `'=""Game of 24""` 逐字节验证。
- 无凭据/Secret 进浏览器；fetch credentials:'same-origin'；错误正文只解析 {error} 白名单码，UI 只显示固定中文映射（COMPARE_ERROR_TEXT），场景8 断言 alert 不含 quota_exhausted 与 '{'。**compare 客户端不泄漏上游错误正文：确认。**
- 请求体仅 id/title/abstract(≤6000)/columns/requestId；场景3 断言不含 exclusionReason 与完整课题哨兵词。隐私告知原文逐字。
- 测试/产品代码中**无外部域名真实调用**：产品仅相对路径 fetch；e2e 的 example.test URL 仅作数据渲染，`**/*` 路由阻断一切非预览源并断言 blocked=[]。

### 可维护性
- 状态集中在既有 reducer 的可选 compare 嵌套组，未建第二套状态系统；组件纯展示+回调，边界清楚。注释解释"为什么"（可选 compare 保 Task 8 单测缝、checkBox 重试是仪器限制等），质量高。
- 常量（文案/上限）导出并被 e2e 与组件共用，验收契约单点维护。
- 小疵：F7 宽收形状、F5 文案分支。

### 测试诚实度
- 断言测真实行为：读真实 DOM（readTable evaluate）、真实 Blob 内容（包裹 createObjectURL 但仍调原生并读 blob.text()）、真实 localStorage、真实焦点（activeElement）。route mock 仅替换网络应答，未注入假 DOM 状态。
- compareResponse 故意返回伪造行标题，验证客户端不渲染服务端标题——好的负控设计。
- sample 种子用生产 paperKey/matrixCacheKey/validateMatrixPayload 构建，非手抄副本。
- checkBox 重试循环有仪器限制注释，且上限守卫在场景10 独立断言，未用重试掩盖产品缺陷。
- 场景4 的"两次快速提交"通过改列身份触发（同键加载时按钮禁用是行为12 的要求），supersession 本质（abort + 仅当前 requestId 提交 + stale 零缓存写入）仍被完整验证；不算削弱场景，但 reducer 守卫分支本身无直接覆盖（F8）。
- 导出断言含引号/公式转义的逐字节期望，markdown 引号修复（901 行）根因分析正确：export.ts 不在可改清单，改测试期望而非产品，符合 Task 5 已批准契约。

## 额外检查项（任务指定）

1. **真实网络调用搜索**：diff 内产品 fetch 仅 `COMPARE_PATH`（相对）；e2e 无外部 fetch，harness 的 readiness probe 仅 127.0.0.1。PASS。
2. **compare 客户端上游错误泄漏**：stableErrorCode 白名单 + 固定文案映射 + abandon 未读 body；场景8 负控。PASS。
3. **validateMatrixPayload 先于缓存/Project 写入**：runCompare 末行校验后才返回 ok；reducer compare/success 是唯一缓存写入点且带 id 守卫。PASS。
4. **export 消费同一 visiblePapers 与当前 matrix/columns**：ExportMenu 与 PaperLibrary/ComparisonMatrixView 同收 shownPapers；matrix=displayMatrix（键含当前 columns）、columns=state.project.columns；场景6 逐字节 + 排除论文不导出断言。PASS。

## 已知限制（本评审）

- 未独立复跑 `npm test`、`node e2e/matrix.mjs`、`npm run build`：这些命令会写入 artifacts/缓存/dist，违反本次评审"零写入"边界；以报告命令表 + 产物 JSON/截图 + 本人 typecheck 复跑与 dist 实测交叉验证。167 单测与 e2e 终轮全绿为**报告声称 + 产物佐证**，非本人复跑。
- F1/F2 为静态代码推演 + 截图佐证，未编写复现测试（评审不改文件）；修复轮应先补 RED 再修。
- Deno/云端兼容性沿用报告限制声明，本评审未触碰云端。

## 结论

实现与测试整体扎实：13 条产品行为中 12 条完整覆盖，安全/缓存/stale/导出契约均有诚实负控，预算与文件清单合规。阻断项为 F1（确认路径守卫缺口，违反 2–4 篇与缓存零调用两条硬约束）、F2（冻结示例可被列编辑破坏）、F3（报告必备要素缺失）。三项修复量小，建议一轮 fix 后复审。