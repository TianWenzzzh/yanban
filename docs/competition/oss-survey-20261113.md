# 研伴 · 相关开源项目地毯式调研台账（2026-11-13）

状态：进行中。普查层已完成（主代理独立取证）；深取证层由 4 个并行只读代理执行（文献检索阅读 / 证据核验诚实性 / workbench UI / 科研工作流故事线），回报后由主代理**自行复核** API 读数与源码机制再定采纳。
方法契约：每个拟采纳仓库必须有 (a) GitHub API 或仓库页的真实 stars/license/pushed_at/archived；(b) raw README 逐字机制引句；(c) 至少 1 个关键源码文件 path＋逐字引句。博客/营销摘要不算证据；取不到的读数写「未取到」。子代理报告一律复核后才进采纳清单。

## 1. 主代理独立普查（GitHub search API，sort=stars，2026-11-13T18:3xZ）

查询族与头部候选（stars | license | pushed_at）：

| 查询族 | total | 头部候选（节选） |
| --- | --- | --- |
| literature+review | 6824 | asreview/asreview 1071 Apache-2.0 2026-11-09；WenyuChiou/ai-research-skills 655 MIT 2026-11-13；vitorfs/parsifal 530 MIT 2026-05-05；HiLab-git/SSL4MIS 2705 MIT 2025-06-07（无关，医学分割） |
| paper+reading+assistant | 185 | liuyixin-louis/OpenChatPaper 176 BSD-2 2024-01-03；zebir-sir/agentic-rag-paper-assistant 69 MIT 2026-09-08；Phineas1500/Onhand 33 Apache-2.0 2026-11-12；nekoneko0831/paper-lens 22 MIT 2026-05-13 |
| citation+verification | 2920 | federicodeponte/opendraft 532 MIT 2026-11-04；Socialpranker/deepdive 367 MIT 2026-11-13；serenakeyitan/citation-check-skill 260 MIT 2026-01-26；Altman-conquer/bibtex-verifier 144 MIT 2026-10-23；头部 chrisryugj/korean-law-mcp 2870 为查询噪声 |
| systematic+review+screening | 272 | ChaokunHong/MetaScreener 1340 Apache-2.0 2026-06-11；htlin222/meta-pipe 155 NOASSERTION 2026-11-13；MikkelVembye/AIscreenR 18 GPL-3.0 2026-11-13；Black-Lights/prisma-review-tool 12 MIT 2026-08-02 |
| paper+qa | 1061 | Future-House/paper-qa 9596 Apache-2.0 2026-11-09；lupantech/ScienceQA 741 MIT 2024-09-19（数据集） |
| research+workbench | 1597 | loopx-project/loopx 6579 Apache-2.0 2026-11-13；aipoch/open-science 5524 Apache-2.0 2026-11-13；synthetic-sciences/openscience 4382 Apache-2.0 2026-11-13；simonlin1212/Vibe-Research 3658 MIT 2026-11-12；xuzhougeng/wisp-science 1074 AGPL-3.0 2026-11-13 |
| evidence+grounded | 6675 | 2akouwu/reverify 1341 MIT 2026-11-01；Ricky-7-Yan/intelligent-audit-system 1181 MIT 2026-11-05；damonwan1/AutoScholarLoop 536 NOASSERTION 2026-09-24；头部 AgriciDaniel/claude-ads 11012 为查询噪声 |
| PRISMA（首查污染） | 123035 | 头部全为 prisma ORM / t3 / dub 等无关仓；已改族重查 |
| PRISMA+flow+diagram（重查） | 40 | prisma-flowdiagram/PRISMA2020 305 NOASSERTION 2026-09-05；htlin222/prisma-automation 10 MIT 2026-11-04；ezefranca/prisma-flow-diagram 19 LPPL-1.3c 2026-03-31 |
| prisma+statement+systematic+review | 0 | 空族，记录为 0 命中而非「没有相关仓」 |
| openalex | 2608 | federicodeponte/opendraft 532；J535D165/pyalex 432 MIT 2026-10-05；jonatasgrosman/findpapers 422 MIT 2026-08-18；summarizepaper/summarizepaper 316 MIT 2026-11-11 |
| semantic+scholar | 1135 | allenai/s2orc 1094 2024-04-26（数据集）；danielnsilva/semanticscholar 485 MIT 2026-08-01；allenai/s2-folks 282 **ARCHIVED** |

原始 JSON：`.tmp-rec/oss-search-<query>.json`（10 族）。读数取自 API 响应字段 stargazers_count/license.spdx_id/pushed_at/archived，非转述。

## 2. 候选宇宙（去重，待深取证分级）

一线（机制直接对口）：Future-House/paper-qa、asreview/asreview、WenyuChiou/ai-research-skills、serenakeyitan/citation-check-skill、Altman-conquer/bibtex-verifier、ChaokunHong/MetaScreener、vitorfs/parsifal、J535D165/pyalex、jonatasgrosman/findpapers。
二线（工作流/观感参考）：loopx-project/loopx、aipoch/open-science、simonlin1212/Vibe-Research、federicodeponte/opendraft、Socialpranker/deepdive、2akouwu/reverify、summarizepaper/summarizepaper、htlin222/meta-pipe、MikkelVembye/AIscreenR、Black-Lights/prisma-review-tool、nekoneko0831/paper-lens、Phineas1500/Onhand、zebir-sir/agentic-rag-paper-assistant。
UI 域（代理 oss-ui 负责）：lobe-chat、open-webui、LibreChat、big-AGI、jan、assistant-ui、CopilotKit、ai-chatbot、cmdk、sonner、xyflow、tldraw、excalidraw、shadcn/radix、Dify/Flowise/Langflow。
度量域（代理 oss-evidence 负责）：ALCE、ASQA、FactScore、ragas、trulens、storm citation grounding、AttrScore 类。

## 3. 深取证与采纳决策（待代理回报＋主代理复核后填）

### 3.0 主代理自测：span 级守卫的历史影响（已完成，先于代理回报）

- 命令与退出码：`node .tmp-rec/span-impact.mjs` RC=0；`node .tmp-rec/span-impact-selftest.mjs` RC=0（4/4 对照通过）。
- 读数：4 份真实 receipts（094906Z / 103515Z / 111135Z / 161149Z）共 42 格、17 填格；span 级数字/拉丁词守卫翻格 0、中文范围词守卫翻格 0、合计 0。落盘 `artifacts/20261113T183629Z-span-impact/impact.json`（含逐格明细字段，本次明细 0 条）。
- 仪器对照：植入「span 外数字」「span 外拉丁词」「value 有范围词而 span 无」三类均开火；干净格静默 ⇒ 0 翻格不是仪器坏。
- 解读限制：n=17 且为「已通过现闸门」的偏样本；0 翻格只证明**收紧无历史成本**，不证明守卫无前瞻拦截价值；上线后仍需负控持续验证。
- 决策建议：v2 E1/E2 可采纳（无历史填格损失），仍按 v2 于发布批交用户拍板；显式回退形态保留但预期不触发。

### 3.1 主代理复核（gh api 同源，2026-11-13T18:5xZ，12/12 命中）

| repo | stars | license | pushed | 复核引句位置 | 结论 |
| --- | --- | --- | --- | --- | --- |
| argdown/argdown | 1059 | API 未识别（README 称 MIT） | 2026-11-12 | model.ts:286 `MAIN_CONCLUSION = "main-conclusion",` | 角色链可抄 |
| aipoch/open-science | 5524 | Apache-2.0 | 2026-11-13 | paper-narrative/SKILL.md:46 「Never describe generated text as manuscript evidence…」 | 只抄 arc/信任标签结构，不抄生成 |
| asreview/asreview | 1071 | Apache-2.0 | 2026-11-09 | ReviewProgress.js:69 含 n_records_no_priors 算术 | 抄 unlabeled 算术 |
| karpathy/arxiv-sanity-lite | 1721 | MIT | 2023-06-19 | serve.py:172 `def search_rank` | 抄字段加权排序 |
| J535D165/pyalex | 432 | MIT | 2026-10-05 | api.py:229 `def invert_abstract` | 解码器与我们 parsers.ts 同构 |
| LocalCitationNetwork…github.io | 150 | GPL-3.0 | 2026-05-08 | index.js:1505 被引计数排序 | 重写机制不抄代码 |
| shadcn-ui/ui | 128111 | MIT | 2026-11-13 | skeleton.tsx:7 animate-pulse | 手抄 0 依赖 |
| emilkowalski/sonner | 13213 | MIT | 2026-08-10 | index.tsx:207 hover 暂停注释 | 抄 pauseTimer 机制 |
| xyflow/xyflow | 39007 | MIT | 2026-11-12 | bezier-edge.ts:69 calculateControlOffset | 只抄公式不引库 |
| prisma-flowdiagram/PRISMA2020 | 305 | NOASSERTION | 2026-09-05 | PRISMA.csv:14 Duplicate records | 抄 box+n+理由分组模板 |
| mcguinlu/robvis | 80 | NOASSERTION | 2026-09-02 | rob_data.R:10 D1 Domain 1 | 抄域模板追问清单 |
| datakind/permanent-colandr-back | 20 | MIT | 2026-11-11 | constants.py:9 SCREENING_STATUSES | 抄状态枚举思想 |

原始复核：`.tmp-rec/oss-verify.json`。子代理报告与复核差异：argdown 行号 283→286；asreview 算术行以复核 L69 邻域为准；其余一致。
- **2026-11-24 补充复核（文件级读数；§3.1 表保留 gh api 读数不改）**：`gh api repos/prisma-flowdiagram/PRISMA2020/license` → spdx `NOASSERTION`、正文仅 `YEAR: 2026`／`COPYRIGHT HOLDER` 两行；同仓另有 `LICENSE.md` 为 **MIT 许可全文**（Permission is hereby granted…／THE SOFTWARE IS PROVIDED "AS IS"）⇒ 帖子台账记 **MIT**。`gh api repos/mcguinlu/robvis/license` → spdx `NOASSERTION`、正文仅 `YEAR: 2019`／`COPYRIGHT HOLDER` 两行，仓内无第二个许可证文件 ⇒ 许可证正文**未取到**，帖子台账记「未取到（LICENSE 仅版权行，无许可证正文）」。argdown 仍按 §3.1「API 未识别（README 称 MIT）」不变。

### 3.2 采纳清单（机制级移植，零新依赖，守边界/体积门）

- **R1 相关度排序**（arxiv-sanity search_rank）：functions/core/rank.ts 新模块；标题 20/作者 10/摘要每词 1 封顶 3＋年份衰减＋无摘要罚；只排序不删除；卡片加相关度/无摘要标签。服务端，随发布批。
- **R2 摘要批量回填**（LCN filter=doi 批量＋pyalex 解码）：providers/search.ts merge 后对空摘要有 DOI 条目单次 OpenAlex list 回填；失败走 failureDetails 降级。**OpenAlex key 新政两源冲突 → 发布前 curl 实测；若需 key 走 Secret 单独授权＋fail-closed**。
- **R3 筛选计数流**（PRISMA2020 box+n＋asreview unlabeled 算术＋colandr 状态）：functions/core/screening.ts＋ScreeningFlow.tsx（ol/li，不引画布）；去重 box 不编 n，注明「服务端合并去重」（诚实偏离 PRISMA 模板，记录理由）。
- **R4 故事线**（argdown 角色链＋open-science arc/信任标签）：functions/core/storyline.ts＋StorylineView.tsx；主线＝默认列顺序的逐字 span，未知留空；侧枝＝自定义列折叠；环节间零连接词；标「原文环节组装·非生成」。
- **R5 审读列预设**（robvis 域模板）：REVIEW_PRESET 四列＋静态追问模板；不占自定义槽；matrixCacheKey 已含 columns。
- **R6 骨架/空态 CTA**（shadcn/vercel 形状骨架）：Skeleton.tsx＋CSS pulse（reduced-motion 全局已关）；空态包 .empty-state 挂 CTA。
- **R7 面板键盘/Toast 工艺**（cmdk Home/End/loop；sonner hover 暂停）：CommandPalette/Toasts 手抄机制 0B。
- **R8 打印样式**（lobe print-root 机制重写）：@media print 隐藏壳层＋强制浅色＋矩阵 overflow visible。
- 拒绝：xyflow/assistant-ui/tldraw/excalidraw/vaul/sonner/cmdk 引库（体积或已有等价物）；storm/gpt-researcher/graphrag/open-notebook 生成类（违禁综述）；Zotero/Obsidian 系（宿主+PDF+copyleft）；R/Django 系（栈不符）；reor/Flowise（archived）；chatbot-ui（停滞）；inciteful（无仓可证）。

### 3.3 evidence 域复核（gh api 同源，6/6 命中）

| repo | 复核位置 | 引句 |
| --- | --- | --- |
| princeton-nlp/ALCE | eval.py:417 | `ais_scores_prec.append(entail_prec / total_citations if total_citations > 0 else 0)` |
| princeton-nlp/ALCE | eval.py:69 | `def exact_presence(short_answers, context):`（确定性串包含先例） |
| explodinggradients/ragas | src/ragas/metrics/_string.py:55 | `return float(reference in response)` |
| Future-House/paper-qa | src/paperqa/utils.py:62 | `def name_in_text(name: str, text: str) -> bool:`（词边界） |
| Future-House/paper-qa | src/paperqa/utils.py:114 | Jaccard `len(ss1.intersection(ss2)) / len(ss1.union(ss2))` |
| truera/trulens | feedback/llm_provider.py:3253 | citation attribution 定义（与 E1「出处句与主张句脱节」同构） |

原始复核：`.tmp-rec/oss-verify2.json`。evidence 域结论：无现成「数字∈被引 span」检查器；中文范围词守卫检索阴性须自研；ALCE 聚合可纯字符串复算但只是蕴含的确定性下界。

### 3.4 实现状态（2026-11-13T19:1xZ，本地已落地，发布留闸）

| 项 | 状态 | 证据 |
| --- | --- | --- |
| R1 相关度排序 | 已实现（server，待发布） | functions/core/rank.ts；tests/oss-adapt.test.ts 7/7 |
| R2 摘要批量回填 | 已实现（server，待发布）；**OpenAlex key 政策本机探针 HTTP 000 不可达 → 云端验收实测裁决；若需 key 走 Secret 单独授权** | functions/providers/backfill.ts；tests/backfill.test.ts 3/3 |
| R3 筛选计数流 | 已实现（本地） | ScreeningFlow.tsx；oss-ui U6 |
| R4 故事线 | 已实现（本地） | storyline.ts＋StorylineView.tsx；oss-ui U7（零连接词断言） |
| R5 审读列预设 | 已实现（本地） | REVIEW_PRESET；oss-ui U8（缓存不污染、compare 不重发） |
| R6 骨架/空态 CTA | 已实现（本地） | Skeleton.tsx；oss-ui U1/U2 |
| R7 面板键盘/Toast hover | 已实现（本地） | cmdk loop/Home/End；sonner pauseTimer；oss-ui U4/U5 |
| R8 打印样式 | 已实现（本地） | oss-ui U3 |
| R9 归因度量＋E1/E2 收紧 | 已实现（server 闸门 v2，待发布） | attribution.ts；matrix.ts unsupported 重写＋MATRIX_VALIDATOR_VERSION 2；tests/attribution.test.ts 9/9；全量 297/297 |
| R10 离线归因报告 | 已实现 | dev/attribution-report.mjs → artifacts/20261113T191541Z-attribution/report.json：17 填格/25 未知，macroP=0.9529；4 个 missing token 全为拉丁专名 Metagent-P（摘要级出处，设计允许），数字/范围词 0 缺失 |
| E3 数字核对面板三态 | 已实现（本地） | EvidenceDrawer .drawer__tokens（span/abstract-only/missing）；oss-ui U10 |
| E4 事实卡＋默认逐字复制 | 已实现（本地） | functions/core/factcard.ts（条件确定性提取＋逐字句）；抽屉默认「复制逐字句」、次级「复制引用」；tests/factcard.test.ts 4/4；oss-ui U11（clipboard byte 断言） |
| E8 对照演示腿 | 已实现（本地） | src/demo/contrast.json（构造示例·非真实测量）＋ContrastDemo.tsx；oss-ui U12；capture 面「对照演示」 |
| D1 分享 meta/OG | 已实现（本地） | index.html description/og/twitter；public/og.png 1200×630 由 hero 截图 canvas 合成（.tmp-rec/og-gen.mjs）；oss-ui U13 |
| D5 axe 门 | 已实现（本地） | devDep axe-core；accessibility.mjs 第 5 scenario（light+dark，0 serious/critical）；**抓到并修复两处存量 label-content-name-mismatch**（命令面板按钮、概览开关按钮 aria-label 不含可见文本） |
| D7 周自检面 | 已实现 | capture.mjs 增 4 面（核对面板/筛选计数/故事线/对照演示）→ 24 面 |

### 3.5 组合跑回归与修复（2026-11-13T19:4xZ）

首轮组合 verify rc=1（69/72）暴露三处真问题，均已修复并单 suite 复绿：
1. **移动触控目标**：新增批量勾选框 20×20 违反既有 44px 不变量；且 `input[type="checkbox"]`（0,1,1）优先级高于 `.paper__pick`（0,1,0）⇒ 改用 `input.paper__pick` 媒体规则。states 10/10 复绿。
2. **边界正则误拒句末点号**：`(?![0-9.,])` 把 "…Game of 24." 的句末点当小数点 ⇒ 数字 24 判 missing、整格未知。改为 `(?<![0-9.])t(?![0-9]|\.[0-9])`：拒 "123"/"12.3" 内的 "12"，放行句末点。补单测两条；matrix 夹具 singleLegalCell 证据同步补为含数字的连续原文（旧闸门只核摘要全文，新闸门核所引 span，夹具必须自洽）。matrix 12/12 复绿。
3. **scrollspy 丢单击 flake**：selection 场景一处裸 `.check()` 改为文件内既有重试 helper `checkBox`（该惯例已在文件注释与云端验收中登记）。
单元 302/302；最终组合 verify 后台复跑（.tmp-rec/verify-final3.log）。

### 3.6 发布前评审发现 → 修复映射（只读评审代理，2026-11-13T20:1xZ）

| # | 严重度 | 发现 | 修复 | 回归钉 |
| --- | --- | --- | --- | --- |
| 1 | P1 | 重试绕过隐私同意/数量闸（columnFailure 也显示重试） | onRetryCompare=handleCompare；retryVisible 仅 cmp.failure | oss-ui U14 |
| 2 | P1 | backfill 无 signal/超时可阻塞 edge | overall.signal＋SEARCH_SOURCE_TIMEOUT_MS race；不可见性以「暂无摘要」＋WARN 日志＋云端 emptyAbstracts 承担（已知限制） | backfill 单测 3/3 |
| 3 | P1 | 批量勾选假回执（reducer 拒绝仍计数） | 按资格计数＋papers 变化 prune picked | oss-ui U15 |
| 4 | P1 | 千分位漏放（"12"⊂"12,345"） | stripThousands 双侧归一＋无 lookbehind 边界（Safari 安全） | attribution 单测 +2 |
| 5 | P2 | 中文数字/百分号/负号/版本号不校验 | 记已知限制（v1 遗留）；范围词/数字/拉丁已覆盖 | — |
| 6 | P2 | Toasts hover 被 effect 重臂击穿 | held 标志＋容器级 hold/release | oss-ui U16 |
| 7 | P2 | U5/U9 负控不足 | U16 并发 toast 腿；U15 五篇选四＋上限 toast | oss-ui |
| 8 | P2 | axe app.close 不存在→context 泄漏；新面未扫 | context.close＋扩展面/抽屉独立扫描＋reducedMotion（修模态遮罩/入场动画两类假红） | a11y 5/5 |
| 9 | P2 | preset 时 columnStats 口径错 | 改 viewColumns | 目视＋U8 |
| 10 | P2 | CSS 未定义 --fg/--muted/--overlay | 全改 --site-*（24 处） | axe/目视 |
| 11 | P2 | print 误藏筛选计数 | 移出隐藏列表 | 打印面 |
| 12 | P2 | mobile palette/summary <44px；palette 缺 combobox | min-height 44＋role=combobox/aria-controls/aria-expanded | a11y |
| 13 | P2 | acceptance2 只记录不判定 | drawerHasAudit 断言；emptyAbstracts 为政策裁决读数（非硬判） | 云端验收 |
| 14 | P2 | 归因报告不可判行/零 token 抬高均值 | 剔不可判行＋零 token 单列 | report.json 字段 |
| 15 | P2 | sample 审读视角死控件；preset 故事线主线恒空 | sample 禁用按钮＋preset 空态说明 | 目视 |

复绿：单元 304/304、oss-ui 16/16、a11y 5/5；最终组合 verify `.tmp-rec/verify-final4.log`。用户已授权发布+公开（20:1xZ）。
| E1/E2 历史影响 | 收紧零历史翻格 | artifacts/20261113T183629Z-span-impact/（42 格/17 填格/0 翻格）＋ SELFTEST 4/4 |
| P0 缺陷批 B1–B6+E7 | 已实现（本地） | e2e/p0-polish.mjs 8/8；verify 20261113T185108Z rc=0（58/58、5/5 断言） |

闸门提醒：R1/R2/R9 属服务端改动，**发布须单独授权**；发布后云端验收须复测 OpenAlex 政策与填格率（预注册 A/B），并跑未登录主流程。

## 5. 目标完成审计对照（objective → 证据）

| objective 要求 | 证据 | 状态 |
| --- | --- | --- |
| 深度地毯式搜索相关开源项目 | 主代理 GitHub search API 10 查询族 68 候选（`.tmp-rec/oss-search-*.json`，含污染重查）＋4 域并行代理 60+ 仓库元数据实测 | 完成 |
| 仔细分析验证 | 主代理 gh api 同源复核 18 条引句全命中（`.tmp-rec/oss-verify.json`、`oss-verify2.json`）；拒绝清单四类理由；体积以 npm tarball gzip -9 实测 | 完成 |
| 将优点和创意拿来使用结合并优化 | R1–R10＋E1–E4＋E8＋D1/D5/D7 落地；单元 302/302；e2e 72/72（7 suites）＋5 断言；28 面零溢出且新增 4 面目视；axe light+dark 0 serious/critical | 完成（本地） |
| 不计成本追求质量 | 组合跑回归三修（44px/边界正则/重试 helper）；发布前只读评审代理；发布闸＋回滚点＋预注册 A/B＋OpenAlex 政策裁决判据 | 评审进行中；发布待用户授权 |

未决（非本 objective 可单方完成）：🛑 发布授权、云端验收（发布后）、🛑F/作者/🛑G/RepoWiki（用户侧）、冻结 11-24。

每仓库条目格式：读数（自取）｜README 逐字引句｜源码 path＋引句｜映射缺口（v2 §E / v1 B/C/D）｜决策 adopt/adapt/reject＋理由（体积门 ≤200KiB gzip JS、产品边界、诚实规则、维护状态）｜实现落点文件。

## 4. 护栏（调研与采纳共用）

禁 PDF 上传/全文解析、禁账号云同步、禁自动推送、禁长综述生成；未知规则不得削弱；示例/真实分标；function 内禁 npm 依赖；体积门 ≤200/350 KiB gzip；云动作单独授权。AGPL/GPL 仓只读参考不抄代码（许可证隔离）；MIT/Apache/BSD 可抄机制与短代码段并保留出处注记。