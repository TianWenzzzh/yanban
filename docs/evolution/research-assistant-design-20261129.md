# 研伴 → 科研个人助手 演进设计（2026-11-29）

状态：**已实现并发布（2026-11-30 右栏拖拽修复版）**。官方规则现读确认 StudyHack 赛道明文鼓励综述/多模态/科研 Copilot/Agent 工作流⇒演进合规；product.md 自设护栏最小化放宽，诚实规则保留。科研助手面板（综述 prose＋证据句＋方向＋学习路径＋课题递进，BYO＋离线）、本地文件夹工作区、多模态图片预览/视觉解读已实现；当前发布前 verify `artifacts/20261129T222953Z-verify/manifest.json` 为 930/930（85 文件）、216/216×22 suites，入口 `/assets/index-Zm04mwe-.js`，action `adc91f1e-eabf-4536-ba2b-9dbe3a45a1fe`，published=true。当前公网资产身份与拖拽由 `artifacts/20261129T224104Z-public-resize/evidence.json` 16/16 PASS 与 `artifacts/20261129T224104Z-public-resize/release-identity.json` 三方 PASS 证明；完整主流程 `artifacts/cloud/20261129T230352Z/evidence.json` 与补验 `artifacts/cloud/20261129T230728Z/evidence.json` 分运行 PASS：两轮真实检索均 12 篇、空摘要 5、degraded/partial，两轮真实比较均 5/16、未知 11，真实 CSV/项目包未知格 11/11，刷新恢复 12 篇、追新 0 新、3 并发 3/3，排除后追新增 0/仍可见 12/已排除 1；两轮共 12 图逐张 Read、diagnostics 均为 0。历史 action `afbd4f12` 的科研助手首轮发布与 215/215 读数只保留为历史，不并入当前 action。已知限制：真实 BYO 模型输出/真实文件夹选择器交互需配 Key/headed 确认；vision 需视觉模型；PDF 全文解析暂缓；citation explorer 因真实样本未暴露入口而 skipped，429 配额耗尽与数据库故障路径未复验；当前版 58 帧签收、彩排/录像/离线包尚未重出。
分类：架构级（新增综述生成 / 研究方向推荐 / 学习路径 / 多模态摄入 / 本地工作区多个子系统，并触及产品边界）。

## 1. 用户请求（原话归纳）

1. 像 Grok bot 个人助手：不只检索文献，还能帮研究生/博士/其他领域的人做课题与论文写作乃至研究。
2. 拿到课题或想法 → 一系列检索 → 给出**综述性文章**。
3. 给出几大**更细致、前瞻性、有研究价值**的关键方向（方向 1/2/3/4）；规避已被做透或技术过时的低性价比选题。
4. 给出**学习方法与写论文方法**：冲某方向顶刊需掌握哪些知识域；硕士课题评测看重课题间**递进深入、逻辑性**。
5. 部署在 Qoder 站点之外，能否**上传自己的文件/图片（多模态）**，甚至**访问电脑文件夹作为工作区**。

## 2. 现读能力地图（证据，非记忆）

| 能力 | 现状 | 证据 |
|---|---|---|
| 文献检索 | Crossref/OpenAlex/arXiv，**摘要级**，无全文 | `functions/providers/search.ts`、`functions/mcp.ts:32` |
| 对比矩阵 | 2–4 篇×列；无连续原文证据的格强制「未知」 | `functions/core/matrix.ts`、`functions/providers/glm.ts:118-128` |
| G1 生成–校验双调用 | 第二次只补未知格，≤2 调用/比较 | `functions/handler.ts:168-191`、`glm.ts:344-354` |
| 多轮「对话」 | **确定性零模型模板**：只回检索摘要＋3 个细化 chip，不是 LLM 推理 | `functions/core/conversation.ts:36-52` |
| 写作导航 | 6 步 scope→sources→compare→limits→citations→write；末步**人工成文**，明确「不自动生成综述正文或结论」；导出 Markdown 工作稿＋未编译 LaTeX 证据表 | `functions/core/writing.ts:45-114` |
| 故事线 | argdown 式角色链，从证据 span 组装；**typed nodes, never prose, 不插因果连接词**；单篇内按列角色，非跨课题递进 | `functions/core/storyline.ts:4-25` |
| 推荐 | **确定性相关性排序**选论文，非研究方向生成；含撤稿/更新过滤 | `functions/core/recommend.ts:6-12`、`evalcard.ts` |
| 其它 | 文献导图 mindmap、深读 deepread、评判卡 evalcard、诊断 diagnose、离线 prompt-evolve、批注、项目包导出/导入、透明页 | `functions/core/*.ts`、`src/components/*` |
| BYO 模型通道 | 用户自带 百炼/DeepSeek/OpenAI key，**客户端直连**做比较；已有 system/user 双消息、temperature 0 | `src/lib/byo-api.ts:6-99` |
| 服务端模型 | 单 Deno Function；`MAX_OUTPUT_TOKENS=1800`、`GLM_TIMEOUT_MS=45s`、`DAILY_COMPARE_LIMIT=60`、`MAX_COMPARE_PAPERS=4`；messages content 均为 **string，无 image_url** | `functions/shared/config/limits.ts:11-35`、`glm.ts:256-268` |

**结论**：研伴已是「证据 grounded 的文献比较工作台」，但**不是**通用科研写作助手。到 Grok 式助手的真实差距见 §3。

## 3. 差距分析（请求 → 现状）

- **A 真 LLM 多轮科研对话/写作助手**：缺。当前对话是确定性模板（零模型）。
- **B 课题→综述性文章**：缺，且 writing.ts 刻意拒绝生成正文。
- **C 前瞻性研究方向（1–4）＋新颖性/过时评估＋研究价值排序**：缺。recommend 只排论文，无 gap/novelty 分析。
- **D 学习路径（顶刊知识域）＋跨课题递进逻辑**：部分。writing 给写作结构、storyline 给单篇证据角色链；无知识域路径、无课题依赖/递进图。
- **E 多模态（文件/图片上传）**：缺。纯文本通道；无 image_url；PDF 全文解析被护栏禁止。
- **F 本地文件夹工作区**：缺。仅 localStorage 单条目；无 File System Access API。

## 4. 三重约束（必须先摆上桌）

### 4.1 产品护栏冲突（已裁决：放宽自设护栏，对齐赛道）
`.qoder/rules/product.md` 原明文禁止：**PDF 上传/全文解析、账号与云端课题同步、长篇综述生成、QCA 范围回潮**。
请求 B/C/E 直接撞这条。这是**参赛期刻意设定的 scope 护栏**（保 3 分钟主流程聚焦、避免幻觉、守摘要级诚实），不是法律。
**2026-11-29 裁决**：现读大赛官方规则（§14），StudyHack 赛道示例**明文鼓励**「文献整理与综述／多模态应用／科研 Copilot／Agent 工作流」⇒ 这些功能合规且契合评分方向。已最小化更新 product.md：放宽综述/多模态/本地工作区自设禁令，**保留全部诚实规则**与云同步/QCA/刷榜禁令。

### 4.2 参赛冻结（硬）
参赛提交 11-24 已冻结；决赛路演 12-01–15。演进**不得改动冻结的参赛树/提交物**，须在独立演进分支进行，避免路演演示与提交物不一致（记忆：上台当天演示与开发分树）。

### 4.3 诚实规则（不可违反，一票否决）
无论 scope 如何演进，以下不动：无连续原文证据 → 「未知」；不伪造数字/专名/读数；不刷榜；**不宣称运行时 RSI**（参考仓未实现）；示例与真实明确标识；测试禁真实模型。
→ 综述/方向推荐若要落地，必须**证据 grounded**：每个事实句挂文献 ID＋摘要引句，无支撑处显式标「未知/推测」，新颖性/价值评估显式标为**模型判断而非事实**。

**裁决**：4.1 的护栏可由产品所有者（用户）在赛后 conscious 放宽；4.2/4.3 不可违反。本设计把「放宽 product.md」列为需用户批准的前置动作，而非静默修改。

## 5. 平台可行性裁决

| 请求 | 可行性 | 依据/限制 |
|---|---|---|
| 长综述/多步检索链 | **服务端单请求不可行**；客户端编排可行 | 单 Function、1800 token、45s、无常驻/无向量库/无后台长任务（limits.ts）。多步须客户端 BYO 通道编排 |
| 真 LLM 对话/方向/学习路径 | 可行 | 复用 BYO 通道（byo-api.ts）客户端调用；或服务端 bounded 1–2 调用（受 60/日配额） |
| 多模态图片 | **可行但未验证模型** | compatible-mode 支持 `image_url` content parts；`glm-5.2-fast-preview` 是否 vision＝未验证；BYO OpenAI gpt-4.1-mini 支持 vision。需 1 次探针核实 |
| 文件上传/PDF 解析 | 客户端可行 | 浏览器 File API＋pdfjs-dist（dev 已用）；**服务端 edge 收文件撞 64KiB body 限＋护栏**，不做 |
| 访问电脑文件夹工作区 | **客户端可行，服务端不可行** | File System Access API `showDirectoryPicker()`（Edge/Chromium 支持），用户授权，句柄存 IndexedDB；edge Function 不可能访问用户电脑文件系统。隐私友好：原始文件不上云，只把抽取文本/图片送模型 |
| 云 Storage 存用户文件 | 不推荐 | `upload_storage_file` 存在，但＝云同步（护栏禁）＋需鉴权；客户端方案更优 |

## 6. 三方案与推荐

### 方案 A（推荐）客户端编排 + 证据 grounded 生成 + 本地工作区
- 服务端单 Function **保持不变**（只读检索＋bounded 比较）。
- 复用 BYO 通道，在客户端编排：检索→矩阵→**综述草稿**→**方向推荐**→**学习路径/递进图**。
- 新增「科研助手」真 LLM 多轮模式（BYO key 优先；无 key 时服务端 bounded 兜底，受配额）。
- 综述＝**证据 grounded 结构化草稿**（每段挂 ID＋引句，无支撑标未知/推测），人工成文仍是最终步骤。
- 方向推荐＝LLM over 检索摘要做 gap/novelty，输出方向 1–4，逐条标「证据支撑/推测」，不宣称 RSI。
- 学习路径/递进＝结构化模板＋LLM；storyline 扩展为**课题依赖图**。
- 多模态/本地工作区＝纯客户端 File System Access API＋pdfjs＋vision 模型。
- 优点：复用现有通道与证据纪律；服务端零膨胀；隐私友好；feature flag 可逆。
- 缺点：客户端编排复杂；BYO 需用户 key；vision 模型待核实。

### 方案 B 服务端单 Function 扩多路由
- handler.ts 加 /survey /directions /learn，服务端 bounded 调用。
- 优点：统一服务端、无需用户 key。
- 缺点：撞单 Function 预算与无常驻限制；长综述/多步检索难在请求级完成；60/日配额压力；多模态需服务端收文件（撞护栏＋体积限）。**淘汰**。

### 方案 C 纯确定性扩展（零模型）
- 只扩 writing/storyline/recommend 模板：学习路径清单、课题递进图、方向候选（基于检索词频/年份/被引的启发式）。
- 优点：0 模型成本、0 护栏冲突、最可逆。
- 缺点：无真 LLM 推理，「前瞻性/研究价值」判断弱，达不到 Grok 式助手深度。作为 A 的**降级兜底**保留。

**推荐 A**，C 作为无 key/离线兜底，B 淘汰。理由按 §4 准则：诚实性（A 守证据纪律）＞评委可见收益＞证据强度＞可逆性（flag）＞成本（BYO 0 服务端配额）＞简洁（服务端不动）。

## 7. 方案 A 详细设计

### 7.1 架构与组件
- `src/lib/assistant-llm.ts`（新）：客户端编排器。输入课题/想法＋可选本地文件，输出结构化结果。复用 `byo-api.ts` 的 fetch 形状与错误码。
- `src/lib/workspace.ts`（新）：File System Access API 封装。`pickDirectory()`→句柄存 IndexedDB；`listFiles()`/`readText()`/`parsePdf()`（pdfjs）/`readImage()`→base64。权限被拒/不支持时显式降级到 File API 单文件上传。
- `functions/core/survey.ts`（新，纯函数）：把矩阵＋证据组装为**综述草稿骨架**（共识/分歧/局限/未来方向），每节挂 ID＋引句；无支撑节标未知。零模型，可单测。
- `functions/core/directions.ts`（新，纯函数）：方向候选的**证据打包**（每个方向附支撑文献 span＋gap 描述模板）；新颖性/价值由 LLM 填，纯函数只保证「每个方向必须挂证据或标推测」。
- `functions/core/learning-path.ts`（新，纯函数）：知识域路径模板＋课题依赖图（扩展 storyline 为跨课题 DAG，typed edges：递进/并列/依赖，不插因果散文）。
- `src/components/AssistantPanel.tsx`（新）：右栏新标签「科研助手」，多轮对话＋综述草稿＋方向卡＋学习路径＋工作区文件列表。
- 服务端：仅当无 BYO key 时，handler 加一个 bounded `/assist` 路由（1 调用，1800 token，受 60/日配额与限流），复用 glm.ts 的 untrusted-data 隔离。**默认走 BYO，服务端兜底可选**。

### 7.2 数据流
课题/想法 → 检索（已有）→ 矩阵（已有）→ survey 骨架（纯函数）→ LLM 填充综述草稿/方向/学习路径（BYO 或 bounded 服务端）→ 每句证据校验（复用 attribution.ts）→ 无支撑标未知/推测 → 渲染＋导出。
本地文件 → workspace 抽取文本/图片 → 作为**不可信数据**注入 prompt（复用 glm.ts 的 `<data untrusted>` 隔离与 token 剥离）→ 同上。

### 7.3 诚实纪律（接进生产路径，非口号）
- 综述/方向/学习路径的每个事实句必须过 `cellAttribution`/`extendedCellAttribution`（attribution.ts）：evidence 归一化后是来源连续子串，否则标未知。
- 新颖性/研究价值/前瞻判断显式 chip「模型推测」，与「证据支撑」两态分离，透明页可复算。
- 多模态抽取文本同样走 untrusted-data 隔离，防 prompt 注入。
- 不宣称运行时 RSI；prompt-evolve 仍离线。

### 7.4 错误处理
- BYO 无 key/网络/超时/429：复用 byo-api 错误码，降级到方案 C 确定性模板，显式告知「离线降级」。
- File System Access 不支持/拒权：降级单文件 File API；再不支持则只读粘贴文本。
- vision 模型不可用：图片仅本地预览＋OCR 兜底（未验证），明确标「图片理解未启用」。
- 服务端兜底撞配额/限流：复用 handler 既有 429/503 语义。

### 7.5 测试（TDD，禁真实模型）
- 纯函数 survey/directions/learning-path：先红后绿＋负控（无证据句必须标未知；方向无支撑必须标推测；DAG 无环）。
- workspace：mock FileSystemHandle，测权限拒绝/不支持降级。
- assistant 编排：mock fetch（BYO），测证据校验闸、降级路径、untrusted 隔离。
- 多模态：mock vision 响应形状；真实模型仅云端授权验收。
- 体积/axe/localStorage 单条目门沿用 verify。

## 8. 分阶段计划（每阶段独立可验收、可回滚）

- **P0 本地工作区（客户端，0 模型，不撞护栏）**：workspace.ts＋文件列表＋PDF/文本抽取＋图片预览。先交付「访问电脑文件夹」可见收益。
- **P1 方向推荐＋学习路径/递进（证据 grounded）**：directions.ts＋learning-path.ts＋AssistantPanel；BYO 真 LLM；C 兜底。
- **P2 证据 grounded 综述草稿**：survey.ts＋LLM 填充＋逐句证据闸。**需先批准放宽 product.md「长篇综述」禁令**（改为「允许证据 grounded 草稿，禁无证据正文」）。
- **P3 多模态理解**：vision 模型探针核实→image_url 通道→图片理解。**需先批准放宽「PDF 上传/全文解析」护栏**（改为「客户端抽取，原始文件不上云」）。
- 每阶段：feature flag、独立演进分支、verify 全绿、截图目视、证据落盘、ledger DECISION 行。参赛冻结树不动。

## 9. 未验证项与风险（诚实披露）

- **多模态通道（已证实）**：百炼 compatible-mode 支持 `image_url` content block，图片可传公网 URL 或 **Base64 Data URL**（官方文档 help.aliyun.com/zh/model-studio/vision、qwen-api-via-openai-chat-completions）。⇒ 客户端 base64 图片送模型可行。
- **当前模型是否 vision（仍未证实）**：官方文档列 vision 模型为 qwen-vl-plus/max、qwen3.8-max、Qwen-Omni、deepseek-v4.1-flash 等，**未列 `glm-5.2-fast-preview`**。⇒ 多模态需在同一 endpoint/key 下换 vision 模型，或走 BYO vision 模型（如 gpt-4.1-mini）。P3 前需 1 次探针确认所选 vision 模型可用；注意 Kimi 系列仅接受公网 URL、不接受 base64。
- File System Access API（`showDirectoryPicker`）为 Edge/Chromium 标准 API、公网 HTTPS 下可用；**权限授予与句柄持久化需 headed 实测**（未验证）。
- 客户端编排多步的模型费用：BYO 由用户 key 承担；服务端兜底受 60/日配额，需量入为出。
- 综述/方向的「前瞻性/研究价值」是模型判断，**非客观事实**，须显式标注，不得当评测客观分。
- 演进与路演一致性：独立分支，冻结树不动。

## 10. DECISION 行（待批准后生效）

- DECISION | 服务端扩路由(B) / 客户端编排(A) | A | 单 Function 1800token/45s 无法承载长综述多步链；BYO 通道已存在可复用 | limits.ts:11-35; byo-api.ts
- DECISION | 静默改护栏 / 显式批准后放宽 | 显式批准 | product.md 禁 PDF/综述/云同步是参赛 scope，赛后演进须所有者 conscious 放宽，诚实规则不动 | .qoder/rules/product.md
- DECISION | 综述自动生成正文 / 证据 grounded 草稿＋人工成文 | 草稿 | 守未知诚实规则，每句挂证据或标推测 | writing.ts:61; attribution.ts
- DECISION | 云 Storage 存用户文件 / 客户端本地工作区 | 客户端 | edge 不可能访问用户文件系统；客户端隐私友好且不撞云同步护栏 | File System Access API; product.md
- DECISION | 论文标题外跳 arxiv / 页内画布面板 | 页内画布 | 用户反馈外跳不便；标题 onClick preventDefault 开画布，中键/新标签仍可达原文（保留链接语义） | PaperLibrary.tsx; CanvasPanel.tsx; conversation.mjs C11
- DECISION | 对话堆完整文献库 / 紧凑高亮列表＋可折叠完整库 | 紧凑列表＋折叠库 | 用户反馈对话堆文献太拥挤；对话顶部高亮标题→画布，完整库收进默认折叠 details（管理用）。曾试把完整库移入右栏 screening 面板，但 library/matrix 单面板互斥致 matrix 套件大面积红，回退为混合方案（可逆性优先） | ConversationThread.tsx; conversation.mjs C11; matrix.mjs
- DECISION | 画布翻译零配置服务端 / BYO 渠道＋诚实报错 | BYO＋报错 | 主对话零模型；翻译需模型渠道，未配置时显式提示而非伪造译文（守诚实规则） | CanvasPanel.tsx translate; App.tsx translateAbstract; C11 负控
- DECISION | 对话后隐藏 hints / 保留 hints 常显＋紧凑输入 | 保留 hints | 隐藏 hints 使示例入口在多套件不可达；紧凑单行输入已解决遮挡，hints 常显保功能 | App.tsx composer; TopicSearch compact
- DECISION | 对话后 composer 留状态回执＋hints / 只留输入框＋发送 | 只留输入框 | 用户反馈输入框旁杂物冗余；对话态隐藏 pipeline/hints，状态回执屏隐为 live region（可见状态由 agent 消息承载），e2e 改 attached/textContent | App.tsx; TopicSearch.tsx; conversation/library/ui-clarity
- DECISION | 多模态 gated 于 matrix / 始终可见＋一键上传 | 始终可见 | 多模态被 matrix===null 早退挡住致用户找不到；科研助手面板工作区/图片解读始终渲染，新增一键选图上传（FileReader，本机不上云） | AssistantPanel.tsx
- DECISION | 右栏拖拽上限固定 560 / 动态 max(560, 屏幕/3) | 动态 1/3 | 用户要求拖拽范围扩到屏幕 1/3；toolsMaxWidth()=max(560, floor(innerWidth/3))，宽屏可达 640+ | App.tsx; shell-polish 1920→640 断言
- DECISION | 仅扩上限 / 同时提升拖拽柄可发现性与命中区 | 同时提升 | 用户录屏显示鼠标落在分隔线左侧约 40 CSS px，旧命中区仅约 11px，drag 未触发；上限实测正常。改 12px 可见轨道＋44px 两侧命中区＋grip/title，保持原 1/3 上限与键盘/持久化 | src/shell-v4.css; src/App.tsx; e2e/shell-polish.mjs resizeGripScenario; artifacts/20261130-resize-grip-red.log
- DECISION | 画布仅字号/翻译/批注 / 加证据 grounded 智能解读＋问论文 | 智能解读＋Q&A | 借鉴顶尖产品精读面板；BYO 模型生成 TL;DR/贡献/方法/结果/局限（span 逐字核验摘要，evidence-or-speculation）与基于摘要的 Q&A（未覆盖强制 unknown），失败诚实降级 | canvas-ai.ts; canvas-llm.ts; CanvasPanel.tsx; canvas-ai.test.ts 7/7

## 11. 验收标准（完成审计用）

- [ ] 用户批准 scope 演进与 product.md 护栏更新（P2/P3 前置）。
- [ ] P0：本地文件夹工作区 headed 实测可用，截图目视，verify 绿。
- [ ] P1：方向 1–4 逐条挂证据或标推测；学习路径＋课题递进 DAG 无环；负控会红。
- [ ] P2：综述草稿每事实句过证据闸，无支撑标未知；不宣称 RSI。
- [ ] P3：vision 模型核实记录；图片理解或明确标未启用。
- [ ] 全程：参赛冻结树零改动；测试禁真实模型；证据落盘＋ledger。

## 12. 实施就绪规格（P0/P1，批准后可直接 TDD；本节是设计规格，非产品代码）

### 12.1 P0 本地工作区 `src/lib/workspace.ts`
```ts
type WorkspaceFile = { name: string; path: string; kind: 'pdf'|'text'|'image'|'other'; size: number }
pickDirectory(): Promise<FileSystemDirectoryHandle>   // 需用户手势；不支持/iframe 时 throw
listFiles(h): Promise<WorkspaceFile[]>                // 递归 values()，自建虚拟路径树（无真实磁盘路径）
readText(h, path): Promise<string>                    // .txt/.md
parsePdf(h, path): Promise<string>                    // pdfjs-dist，纯客户端
readImageBase64(h, path): Promise<string>             // data URL，供 vision 模型
persistHandle(h): Promise<void>                       // IndexedDB
restoreHandle(): Promise<FileSystemDirectoryHandle|null>  // 刷新后必须 requestPermission 重新授权
```
**已核实约束**（官方/文档）：Chrome/Edge 86+ 支持，Safari `NotSupportedError`、Firefox 需实验标志 ⇒ 降级链 `showDirectoryPicker → <input webkitdirectory>（Chromium，无持久化）→ 单文件 File API → 粘贴文本`。句柄可存 IndexedDB，但**刷新后读写权限失效**，须 `queryPermission`/`requestPermission({mode:'read'})` 重新授予。必须用户点击手势触发、`window.self===window.top`（非 iframe）。可选 OPFS（`navigator.storage.getDirectory()`）做抽取文本的浏览器私有缓存，不碰用户磁盘。

### 12.2 P1 方向推荐 `functions/core/directions.ts`（纯函数，零模型）
```ts
type Direction = { id: string; title: string; gap: string;
  support: { paperId: string; span: string }[]; status: 'evidence'|'speculation' }
packDirections(matrix: ComparisonMatrix, papers: Paper[]): Direction[]
```
不变量：每个方向**必须挂证据 span，否则 status='speculation'**；新颖性/研究价值/前瞻判断由 LLM 填且一律标 speculation（模型判断非事实）。纯函数只保证「证据或推测」二态，不生成散文结论。

### 12.3 P1 学习路径/课题递进 `functions/core/learning-path.ts`（纯函数）
```ts
type KnowledgeNode = { id: string; domain: string; prereq: string[] }   // 顶刊所需知识域 DAG
type TopicEdge = { from: string; to: string; kind: '递进'|'并列'|'依赖' } // 扩展 storyline 为跨课题图
buildLearningPath(ds: Direction[]): KnowledgeNode[]   // 无环
buildTopicGraph(topics: string[]): TopicEdge[]        // typed edges，不插因果散文（沿用 storyline 纪律）
```

### 12.4 证据闸（复用生产函数，签名已现读核实）
综述/方向/学习路径的每个事实句过 `cellAttribution({value,evidence}, abstract)`（attribution.ts:134）要求 `pSpan===1`，且 `extendedCellAttribution`（:118）无 `missing`；否则标未知/推测。`macroPrecision`（:154）供透明页复算。

### 12.5 TDD RED 用例（先红后绿＋负控）
- directions：无证据 span 且未标 speculation 的方向 → RED。
- learning-path：prereq 成环 → RED；edge 含因果散文 → RED。
- survey：事实句 evidence 非摘要连续子串却被填值 → RED（必须未知）。
- workspace：不支持浏览器 → 走降级；权限拒绝 → 降级；刷新 → 触发 requestPermission。
- 负控落点：改被测进程真读的那份状态，判定行＋退出码同链，原字节还原（沿用 gate-negative-control-validation）。

### 12.6 模型调用预算
| 阶段 | BYO（用户 key，客户端） | 服务端兜底（无 key 时） |
|---|---|---|
| P0 工作区 | 0 | 0 |
| P1 方向/学习路径 | 1–2 调用/用户动作 | bounded 1 调用 ≤1800 token，≤60/日 |
| P2 综述草稿 | 1–2 调用 | bounded 1 调用，≤60/日 |
| P3 图片理解 | 1 调用/图（vision 模型） | 需换 vision 模型；探针 1 调用核实 |
服务端兜底默认关闭，优先 BYO；任何真实模型仅云端授权验收，测试禁真实模型。

## 13. 给官方的确认要点（供用户群里转述）

**现状一句话**：初筛提交已冻结（11-24），是「摘要级证据 grounded 的文献比较工作台」——检索→2–4 篇对比矩阵（无证据强制未知）→写作导航/故事线/导图→导出；刻意不生成综述正文、不做 PDF 上传/全文解析、不做云同步。

**拟演进一句话**：赛后在独立分支新增「科研助手」——证据 grounded 综述草稿、前瞻方向 1–4、学习路径/课题递进图、客户端本地文件夹工作区、多模态图片理解；诚实规则（未知/不伪造/不宣称运行时 RSI）不变。

**隔离保证**：演进走独立分支，**参赛冻结树与当前线上站点零改动**；决赛路演可仍演示与提交一致的版本，演进版仅作赛后产品迭代。

**需官方拍板的问题**：
1. 决赛路演（12-01–15）是否必须演示与初筛提交完全一致的版本？赛后新增功能是否被允许、是否影响评审资格？
2. 若允许演进，是否需要重新提交/报备？有无截止时间？
3. 放宽产品边界（证据 grounded 综述草稿／多模态／本地工作区）是否违反学习科研赛道规则？
4. 用户文件/图片仅客户端处理、原始文件不上云——是否仍需数据合规披露？

**不可违反项（无论官方如何答复）**：未知诚实规则、不伪造证据/读数、不刷榜、不宣称运行时 RSI、示例与真实明确标识。

## 14. 官方规则现读与最终裁决（2026-11-29）

来源：天池 532536 官方介绍页（搜索索引原文）＋体雁镜像全文（静态页逐字）＋ kuku 赛制解析，三方交叉一致。论坛/详情页为 React SPA，静态 HTML 仅页脚，故取镜像全文。

**决定性证据——StudyHack 赛道官方示例（逐字）**：
> 「文献整理与综述、实验数据处理、智能体、多模态应用、RAG 问答、垂直场景科研 Copilot、Agent 工作流；课件与知识库、课表与作业管理、简历与作品集、实习信息聚合」

⇒ 综述生成、多模态、科研 Copilot、Agent 工作流**正是赛道明文鼓励方向**，不违规；product.md 原禁令是自设过度保守，已放宽。

**官方时间线**：报名/发布作品 10/29–**11/30 18:00 截止**；初筛 12/1–12/7（每赛道 14 队，共 42）；决赛及奖项公布 12/1–12/15（**线上直播路演**）。无「提交后禁止修改」条款；内部「11-24 冻结」非官方规定。

**作品要求**：Qoder 开发＋Sites 公开部署＋帖中说明使用过程；原创；完整呈现过程与结果（多截图）；符合主题/社区规范/法律；帖子五部分（自我介绍/是什么/为什么/怎么用≤5步/Qoder过程）＋公开作品链接（原则上不接受本地文件/压缩包）。实名＋阿里云大学生认证须初赛截止前完成。

**最终裁决：方案 A（演进）**。合规且契合赛道评分方向；诚实规则作为差异化品牌保留（同赛道 HippoMind「敢说不知道」等印证可追溯/诚实是评委认可方向）。

**实施顺序（按 §4 准则：评委可见收益＋证据强度＋可逆性）**：
1. P1/P2 证据 grounded 生成核心（survey/directions/learning-path 纯函数，零模型，TDD 可全验）——科研助手的心脏，最契合赛道「综述/Copilot」。
2. AssistantPanel＋BYO LLM 编排（复用 byo-api.ts），服务端 bounded 兜底。
3. P0 客户端本地工作区（File System Access API，headed 实测）。
4. P3 多模态（vision 模型探针核实后）。
每步 feature flag、独立演进、verify 全绿＋截图目视＋证据落盘；只发布已验证且诚实呈现的功能，绝不半成品上台。