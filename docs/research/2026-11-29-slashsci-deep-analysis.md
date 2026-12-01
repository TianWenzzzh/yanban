# 研伴 StudyHack × SlashSci Library 深度分析（本机重新核验版）

> **本文件只含当前结论。** 2026-11-29 在 `D:/AIC智能体互联/code/yanban-studyhack` 本机重新取证。
> 另一台电脑昨晚生成的《研伴_vs_SlashSci_深度分析报告.md》《汇报摘要.md》《竞品能力证据表.csv》只作为**待核验主张**，凡与本文件冲突处，以本文件为准。
> **隐私**：用户提供的内测截图含个人激活信息；本文件不复述、不推断激活码、邮箱、成员编号。未尝试绕过激活或访问控制。
> **对象更正（最重要）**：旧报告审计的“研伴”是 FastAPI + SQLite + React 18 + Leader/Partner 多智能体 + AIP/A2A 的**旧仓**（`code/yanban`，只读）；当前参赛项目是 **`code/yanban-studyhack`**（React 19 + Vite + 单 Deno edge Function + localStorage，禁 PDF/账号/云同步/长综述）。两者不是同一代码库，旧报告的架构画像与 P0 清单**不能直接套到当前项目**。

---

## 0. 决策摘要

1. **SlashSci 不是开源项目。** 公开仓 `SlashSci/slashsci` 只有 README + docs（GitHub Pages 官网/在线演示）+ Releases 二进制；无 LICENSE、无内核源码。旧报告以 `kernel.mjs / mcp.mjs / desktop/main.mjs` 为据的源码证据**来自另一台电脑的安装包静态分析**：行号经转录原始输出复核**属实、非伪造**，但本机无安装包、公开仓无源码，**不可本地复现**，故在本机降为 C/未复现，而非本机 A 级。
2. **在线演示是真实前端 + 录制数据 shim。** `docs/app/demo-shim.js` 自证“Stands in for the SlashSci kernel… every /api request is answered from recorded files”。演示可验证 UI/数据模型，**不等于真实内核运行证据**。
3. **最值得借鉴的是设计原则，不是代码**（无源码可抄，且专有许可）：稳定块身份、证据与正文同在、派生索引可重建、翻译按块缓存/失效、批注/语料作为可复用资产、只读默认的工具面。
4. **当前研伴的“未知”证据闸门已经比旧报告描述的更强**：`diagnoseCell` 要求 evidence 是摘要连续子串、数字/量词/拉丁词必须在证据跨度内，否则落 `未知`（`functions/core/diagnose.ts:58-93`）。这不是“缺证据底座”，而是**摘要级**证据底座；缺的是**全文块级**定位。
5. **旧报告六项 P0 对当前仓基本不适用**：当前无服务端数据库、无 PDF 下载、无 `project_id/user_id` 信任接口、无全局 `papers.id` 主键；唯一 `dangerouslySetInnerHTML` 是确定性导图 SVG，且已全量 XML 转义（`functions/core/mindmap.ts:25,47,54,58`）。
6. **产品边界一票否决**：PDF 上传/全文解析、账号与云端课题同步、长篇综述生成、QCA 回潮均被 `.qoder/rules/product.md` 禁止。SlashSci 的“沉浸式 PDF 阅读/整库云备份”不能照搬；可借鉴的是**摘要级证据锚点、批注/语料资产化、导出可重建**等不越界部分。
7. **竞争指标应从“生成字数”转向“可复核引用率 / 证据覆盖率 / 未知诚实率 / 任务完成率”**，与当前透明页审计口径一致。

---

## 1. 方法与证据等级

| 等级 | 含义 | 本文件用法 |
|---|---|---|
| A｜本机运行/源码 | 能指出当前仓 file:line 或本机真实命令输出 | 研伴基线、verify 链、SVG 转义 |
| B｜官方文档 | 官网/README/release notes 明确披露 | SlashSci 定位、格式、激活、版本 |
| C｜旁证 | 混淆前端 bundle 字符串、公开演示（shim）、截图 | 翻译引擎清单、块 ID UI、批注分类 |
| D｜建议 | 基于证据的设计提案 | 借鉴清单、路线 |
| 未验证 | 本机未执行/无法复现 | 安装包内核、Ed25519 算法、MCP 工具名、真实桌面运行 |

**本机实测命令（可复算）**
- 当前仓身份：`git -C code/yanban-studyhack log -1` → `0115cfe0f75aec18211095c9c7a65f2ea20fb062`（2026-11-24）。
- 全量验证：`npm run verify` → `artifacts/20261129T041616Z-verify/manifest.json`，`overallRc=0`；test 854 passed / 76 files；deno-contract rc=0；typecheck rc=0；build rc=0；checkDist rc=0（initial JS 119254 B gzip，total 131942 B gzip）；run-all 211/211、21 套件、5/5 断言、capture 40 PASS。
- SlashSci 仓：`env -u HTTP_PROXY -u HTTPS_PROXY gh api repos/SlashSci/slashsci` → `private:false, license:null, default_branch:main, pushed_at:2026-11-28T15:31:47Z`。
- 全树：`gh api repos/SlashSci/slashsci/git/trees/main?recursive=1` → 564 条，顶层仅 README×3 + docs/；`kernel|mcp|desktop|.mjs|package.json|license|src/` 全树 0 命中。
- LICENSE：`gh api repos/SlashSci/slashsci/license` → 404。
- Releases：v0.1.3（2026-11-28）资产 `SlashSci-0.1.3-arm64.dmg`、`SlashSci-0.1.3-x64.exe`；release body 明示“0.1.3 起需激活”“激活在本机完成，不需要联网”“Source code zip 不是安装包”。
- 官网：`https://slashsci.com`（WebFetch 2026-11-29）；演示 iframe `data-src="/app/?lang=zh&tour=1#bunne-2024-build-697e,vaswani-2017-attention-c68d"`。
- 演示观察：in-app browser 打开上述 URL，DOM/截图见 `artifacts/2026-11-29-slashsci-demo/`。

---

## 2. SlashSci 核验事实

### 2.1 产品与分发（B）
- 定位：“为 AI 时代重构的文献管理”；四卖点：块级解构、沉浸译读、本地优先、Agent 就绪（官网 + README）。
- 系列：Library 内测中；Studio / Bot 开发中（官网）。
- 平台：macOS Apple Silicon（macOS 13+）、Windows x64（Win10+）；当前版本 0.1.3（releases API）。
- 许可：**专有**。无 LICENSE 文件，页脚 `© 2026 SlashSci. All rights reserved.`。**不可复制代码**；借鉴仅限设计/交互/数据模型原则。
- 激活：飞书问卷申请 → 邮箱绑定 `SLASHSCI-` 前缀内测码；release notes 称离线本机激活。签名算法旧报告称 Ed25519，**他机转录静态复核属实（kernel.mjs:6082 OKP/Ed25519）**，本机未复现。

### 2.2 本地开放格式（B，README/官网明确列出）
`paper.json`（原文块树）、`annotations.json`（批注）、`translations/zh.json`（按句对齐译文）、`notes.md`（笔记）、`source/`（原始 PDF/XML）、`index.sqlite`（可重建索引）。
→ 设计原则：**文件是资产，索引是投影；原文不可变，批注/译文/修改分离**。

### 2.3 翻译引擎清单（C，混淆 bundle UI 字符串）
`docs/app/assets/Settings-*.js` 可见：google / microsoft / deeplx / xiaoniu / youdao / tencent；AI 侧 claude / magpie / 无问芯穹 / openrouter / perplexity / ollama / custom。`127.0.0.1` 仅作为 DeepLX(:1188)/Ollama(:11434)/Magpie(:3425) 示例端点。
→ 旧报告“默认并发 3 / AbortController / hash 失效 / 公式 token 保护”等内核细节：**并发 3/取消/align 经他机转录静态复核属实**；hash 失效/公式保护转录仅有读取记录、未见原文输出，保留 C。本机公开仓无源码、未复现；UI 宣称“这一段已翻译。点击用当前翻译引擎重新翻译”在演示中可见（C）。

### 2.4 MCP（B 宣称 / 未验证实现）
README 仅一句“内置 MCP 服务，Claude Code 等 Agent 可直接检索”。旧报告列出的 `list_papers / search_passages / read_paper / read_blocks / get_annotations / get_metadata / get_citation` 在公开仓**零命中**，但**他机转录 mcp.mjs:654-696 静态复核属实**；本机未复现。公开演示 bundle 亦无 MCP 实现。

### 2.5 安全机制（未验证）
旧报告所述 Electron `contextIsolation/sandbox/nodeIntegration:false`、loopback、Host/Origin 校验、SSRF 逐跳、临时文件+rename(0o600)、论文 ID 白名单、Ed25519(OKP) 离线验签等，**经他机安装包静态分析转录复核属实**；本机无安装包、公开仓无源码，**未复现**。仅 UI 字符串宣称“密钥只存在本机 settings.json”（C）。另：membership.json 本地存邮箱+激活码属机制描述，含个人激活信息，已略。

---

## 3. 公开在线演示观察（C，前端真实 / 内核 shim）

观察 URL：`https://slashsci.com/app/?lang=zh&tour=1#bunne-2024-build-697e,vaswani-2017-attention-c68d`
截图：`artifacts/2026-11-29-slashsci-demo/reading-immersive.png`（沉浸译读 + 句侧词汇卡）、`reading-annotations.png`（块锚定批注：观点/疑问/方法/语料分类 + 章节号）。注：演示中未成功打开设置面板，翻译引擎清单证据来自公开仓混淆 bundle（§2.3），非演示设置截图。

| 观察 | 读数 | 含义 |
|---|---|---|
| 稳定块 ID | DOM `id="b0005" data-block="b0005" class="block heading"`，b0005–b0016 连续 | 块级身份真实存在于前端数据模型 |
| 公式 | `.katex` 14 处 | KaTeX 渲染 |
| 批注 | 右栏“批注 10”；分类 观点/疑问/方法/语料/数据，带章节号 2.1/2.2 | 批注锚定到块/章节，且**按科研语料类型分类** |
| 沉浸译读 | 悬停句侧浮出译文 + 重点词汇释义；原文/译文/对照切换 | 阅读过程沉淀词汇/语料 |
| 元数据 | 生物学1区 Top / Q1 / IF 45.1 / 被引 481 / OA·hybrid / arXiv HTML | 题录 + 期刊指标就地展示 |
| 本地状态 | localStorage：columns-v2 / prefs / readMode / widths / tree-expanded / uiLang / themePref / frozenCount | 本地优先 UI 状态 |
| 网络 | fetch/xhr 列表为空（演示数据已内嵌/录制） | 与 demo-shim 自证一致：**非真实内核联网** |

**限制**：以上证明“产品这样设计/这样呈现”，不证明“真实内核在生产中这样运行”。块 ID 的具体生成算法、bbox/页码/source_hash 字段在演示 DOM 未暴露 → 未验证。

---

## 4. 研伴 StudyHack 当前基线（A，全部现读）

| 能力 | 证据指针 | 要点 |
|---|---|---|
| 三源检索 | `functions/providers/search.ts:27-52,65-160` | crossref/openalex/arxiv fan-out；查询规划 `translateQuery`/`expandQuery`；双路由；12s 总预算 / 8s 单源；strike 寄存器；回填摘要；BM25/双语重排；top 12 |
| 跨源去重 | `functions/core/paper.ts:75-156` | `paperKey` doi/title 归一；年份差≥2 禁止过合并；preferred_doi；winner-takes-all |
| 比较批 | `functions/shared/config/limits.ts:32-35`；`functions/core/compare-input.ts:15-42` | 2–4 篇；剔撤稿/空摘要/重复/超限 |
| 矩阵列 | `functions/core/project.ts:28-39` | 方法/数据/指标/局限 + 审稿预设 |
| 未知闸门 | `functions/core/diagnose.ts:55-93`；`matrix.ts:41-58` | evidence 必须是摘要连续子串；数字/量词/拉丁词须在跨度内；否则 `未知`；validator v3 缓存键 |
| 模型调用 | `functions/providers/glm.ts:45-128,229-354` | 不可信数据块 `<data untrusted="true">`；token 剥离防注入；temperature 0；enable_thinking false；G1 二次只补未知格 |
| 单 Function | `functions/handler.ts:47-72,97-157,168-220` | 路由 search/compare/citations/mcp/health；UUID requestId；64KiB body；列≤6；限流 30rpm/实例 + 300rpm 全局；配额 claim/release |
| 配额 | `functions/shared/config/limits.ts:14`；`functions/config.ts` | DAILY_COMPARE_LIMIT=60；VERIFY_PASS_ENABLED=true |
| 写作/导出 | `functions/core/writing.ts`、`functions/core/export.ts`、`src/components/ExportCenter.tsx` | 导出中心独立页；CSV/Markdown |
| 透明页 | `dev/transparency*.mjs`、`src/components/TransparencyView.tsx` | 38 行（25 measured）审计；build 时生成 `src/demo/transparency.json` |
| 本地存储 | `src/lib/store.ts:11` | 单条目 `yanban.projects.v1`；宽度走 sessionStorage |
| 唯一 innerHTML | `src/components/MindMapView.tsx:26` + `functions/core/mindmap.ts:25,47,54,58` | 确定性 SVG，`esc()` 全量转义 `&<>"'` → **非 XSS** |
| 产品边界 | `.qoder/rules/product.md` | 禁 PDF 上传/全文解析、账号/云同步、长篇综述、QCA；追新仅手动 |
| 验证规模 | `artifacts/20261129T041616Z-verify/manifest.json` | 854 vitest / 76 files；21 e2e 套件 / 211 场景；5 编排断言；capture 40 |

**结论**：当前研伴是“摘要级可核验证据工作台”，强项是**未知诚实闸门 + 三源降级契约 + 透明审计 + 跨论文矩阵**；弱项是**无全文块级定位、无阅读/批注/语料资产层、无翻译**。

---

## 5. 旧报告关键更正（已证实部分）

| 旧主张 | 本机裁定 | 证据 |
|---|---|---|
| 研伴 = FastAPI/SQLite/React18/Leader/Partner/AIP-A2A | **对象错配**：那是旧仓；当前是单 Deno Function + React19 + localStorage | `functions/handler.ts`；`src/lib/store.ts:11`；git HEAD 0115cfe |
| P0：Markdown 未净化 XSS | **不适用**：当前无 Markdown HTML 注入；唯一 innerHTML 为已转义 SVG | grep `dangerouslySetInnerHTML` 仅 MindMapView:26；mindmap.ts:25 esc |
| P0：接口信任 project_id/user_id | **不适用**：当前无此二者 | grep 0 命中 |
| P0：PDF URL 客户端可控 SSRF | **不适用**：当前无 PDF 下载 | grep `.pdf/downloadPdf` 0 命中；product.md 禁 PDF |
| P0：路径穿越拼接项目 ID | **不适用**：当前无服务端文件路径 | grep `CREATE TABLE/papers.id` 0 命中 |
| P0：papers.id 全局主键跨项目冲突 | **不适用**：当前 localStorage 项目隔离 + `paperKey` 归一 | store.ts:11；paper.ts:75 |
| P0：引用序号错配 | **部分相关但形态不同**：当前矩阵按 `paper.id` 匹配，未知闸门拒错配 | diagnose.ts:110-127 |
| 后端 896 passed/82 failed；前端 chunk 警告 | **属旧仓/旧构建**：当前 854 passed、checkDist 无警告、total 131942 B gzip | manifest.json |
| SlashSci A 级源码证据 | **来源更正**：非“官方公开仓库源码”，而是他机安装包静态分析；行号经转录复核属实，本机公开仓无源码、未复现 | gh tree 564 条 0 命中 kernel/mcp；转录 L10962/2793-2799/4753 |
| SlashSci MCP 七工具名 | **他机静态复核属实；本机未复现**：公开仓零命中 | gh grep 0；转录 mcp.mjs:654-696 |
| Ed25519 离线激活 | **他机静态复核属实（OKP/Ed25519）；本机未复现**；release 亦称离线激活 | 转录 kernel.mjs:6082；releases body |
| 在线演示 = 真实内核 | **更正**：demo-shim 录制数据模拟内核 | docs/app/demo-shim.js 头注释 |

> 完整逐条对账表（含旧报告 §2–§11 全部主张、测试数字、外部矩阵、路线、另一台电脑实际操作与不严谨处）见同目录 `2026-11-29-slashsci-claim-reconciliation.md`。
> 补充更正：旧报告 P0-3（PDF SSRF）对其自身审计对象也夸大了——本机同谱系旧仓已有 %PDF 魔数/50MB/timeout90 缓解；P0-7（Leader 无持久化）是沉默论证——本机旧仓早有 orchestrator_store.py 持久化账本，转录从未查该文件。

---

## 6. 可借鉴优化清单（设计级，按准则排序）

排序准则：诚实/合规一票否决 → 评委可见收益 → 证据强度 → 可逆性 → 成本 → 简洁。

| # | 借鉴点 | 来源等级 | 当前落点建议 | 边界 | 优先级 |
|---|---|---|---|---|---|
| B1 | **证据锚点稳定 ID**：把矩阵格 evidence 绑定到 `paperKey + 摘要字符跨度 [start,end)`，导出/复访不漂移 | C 演示 + A 现有 diagnose | 扩展 `DiagnosedCell` 增加 span 偏移；透明页展示“点回原句” | 不越界（仍摘要级） | P1 |
| B2 | **批注/语料资产化**：阅读时划句 → 分类（观点/方法/数据/疑问/语料）→ 进入项目证据层，供矩阵/写作复用 | C 演示 | 新增本地 annotations 结构（仍 localStorage 单条目内）；导出中心可选导出 | 不越界 | P1 |
| B3 | **派生索引可重建**：导出包 = 原文快照 + 批注 + 译文 + 矩阵 + 审计；导入可重建 | B 格式原则 | 导出中心增加“项目包 JSON”；导入校验 hash | 不越界（本地文件，非云同步） | P1 |
| B4 | **翻译按块缓存/失效**：若未来做摘要双语，按 paperKey+hash 缓存，原文变则失效 | C UI 宣称 | 仅摘要级双语投影；不做全文 PDF 翻译 | 越界风险：全文翻译禁；摘要双语需用户拍板 | P2 |
| B5 | **只读默认工具面**：MCP/互联先只读检索片段，再按 ID 读块，返回可追溯 ID | B 宣称 + D | 当前 `functions/mcp.ts` 已是只读单工具 `search_papers`；可增 `get_paper` 摘要级按 ID 读取，不增写工具 | 不越界 | P2 |
| B6 | **元数据就地展示**：期刊分区/IF/被引/OA 在文献详情可见 | C 演示 | 当前已有 fwci/percentile/venue/citedBy；补 UI 徽章 | 不越界 | P2 |
| B7 | **沉浸阅读入口**：句侧悬停释义/词汇 | C 演示 | 摘要句级悬停释义（零模型词典或受控模型） | 全文沉浸阅读越界；摘要级可做 | P3 |
| B8 | **未知诚实率作为核心指标**：与 SlashSci“找不到就承认”同源 | D | 透明页已审计；增加“未知格占比/拒因分布”对外展示 | 不越界 | P1 |

**不做**：通用知识图谱、Electron 桌面端、堆 Agent 数量、以字数为指标、复制竞品代码（专有）、P0 未完成即做分享协作。

---

## 7. 边界冲突裁决（需用户拍板项）

| 项 | 冲突 | 裁决建议 |
|---|---|---|
| 全文 PDF 阅读/解析 | product.md 禁 PDF 上传/全文解析 | **不采纳**。如要做，须用户显式修改产品边界 |
| 账号与云端课题同步 | product.md 禁 | **不采纳**。借鉴“本地开放导出/导入”替代 |
| 长篇综述生成 | product.md 禁 | **不采纳**。保留矩阵/写作桥接短输出 |
| 摘要级双语翻译 | 未明文禁，但增加模型成本与未知风险 | 交用户拍板；若做，须预注册 A/B + 未知闸门不放宽 |
| 批注/语料本地资产 | 不越界，但扩大 localStorage 单条目体积 | 可做；设体积预算与导出兜底 |

---

## 8. 验收指标与实验设计（适配当前产品）

- **引用精确匹配率**：矩阵 evidence 逐字命中摘要比例 ≥99%（现有 diagnose 已强制；用 100 篇真实摘要评测集复算）。
- **未知诚实率**：无依据格 100% 落未知；负控：植入伪造数字/专名必须被拒（已有 gate-negative-control 纪律）。
- **证据覆盖率**：filled/total 在真实检索上的分布；不为了填格率放宽未知。
- **导出→导入重建成功率** ≥99%（B3 落地后测）。
- **任务完成率**：30 秒示例 / 3 分钟真实检索-筛选-比较-导出 / 复访手动追新（product.md 三主流程）。
- **体积/无障碍**：initial JS ≤200 KiB gzip、total ≤350 KiB gzip；axe 0 serious/critical（现有 checkDist/accessibility 套件）。

---

## 9. 已知限制与未验证

- SlashSci 安装包本机未下载/未运行；内核机制（Ed25519、MCP 七工具、SSRF 逐跳、并发/取消等）**经他机转录静态复核属实，但本机未复现**；hash 失效/公式保护转录未见原文输出，保留 C。
- 在线演示内核由 demo-shim 录制数据模拟；块 ID 生成算法、bbox/页码/source_hash 字段**未验证**。
- 旧报告审计 commit（d0aedbc/d0764add/145ff8d）与本机旧仓 HEAD 6675f4e 谱系不同，结论不能精确映射到本机旧仓，更不能映射到 studyhack。
- 未对 SlashSci 私有接口/服务器做任何测试；未绕过激活。
- 当前研伴云端公网主流程本次未重跑（沿用 20261129T041616Z 本地 verify；发布需单独授权）。
- 个人激活信息一律未复述。

---

## 附录：证据落点

- 当前仓 verify：`artifacts/20261129T041616Z-verify/manifest.json`、`artifacts/20261129T041616Z-e2e/run-all-summary.json`
- Logo 分离修正：`artifacts/2026-11-29-logo-separate-green/`、`artifacts/2026-11-29-logo-separate-negative/negative-control.json`
- SlashSci 演示截图：`artifacts/2026-11-29-slashsci-demo/reading-immersive.png`、`reading-annotations.png`
- 旧分析（待核验）：`C:/Users/天问/Downloads/研伴_vs_SlashSci_深度分析报告.md` 等四份
- 公开仓旁证留档（子代理）：`C:/Users/天问/AppData/Local/Temp/slashsci_tree.txt`、`slashsci_readme.md`、`ss_Settings-DxLx8tDx.js`