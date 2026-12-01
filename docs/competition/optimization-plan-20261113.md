# 研伴 v3 优化完善方案（2026-11-13）

> **已被 v2 取代**：见 `optimization-plan-20261113-v2.md`（新增玻尔周赛机制移植 §E、修订批次/日历/验收总门）。本件保留作历史基线。

对象：已发布公开版 `https://yanban-studyhack-4yv4jmtng37.qoder.zone`（v3 agent-workbench，action `993c11d0`）。
目的：在 2026-11-30 18:00 截止前，把「看起来不错」推进到「评委第一眼与主交互都挑不出缺陷」。
口径：每条问题都带实测证据（file:line / 截图 / 读数）；每条改法都带可执行验收判据；云动作一律单独授权。

## 0. 一页结论

三条主线，按收益排序：

1. **输入质量决定填格率**（最高收益）。线上真实检索 12 篇里 **8 篇无摘要、6 篇 ≤2017 年的无关老文献**；比较只能从 4 篇有摘要里选，填格 5/16。先补摘要、再排相关度，填格率才有上游空间；prompt 迭代放最后且预注册 A/B。
2. **首观与移动的可见缺陷**（最快收益）。移动顶栏语义 badge 被省略号截断、概览 KPI 时间被截断、favicon 为空、失败文案说「重试」却没有重试按钮、矩阵横滚无 sticky 行头、摘要全文撑长页。全是本地可修、无需云授权。
3. **评审材料闭环**（决定分数落地）。演示视频尚未产出、OG/分享 meta 缺失、路演离线包未打、配额剩余不可见、axe 门未接、🛑F 五人 usability 与 🛑G 发帖仍待用户动作。

批次与工时：**P0 缺陷批 0.5 人日（无闸）→ P1 价值批 2 人日（一次发布闸）→ P2 加固批 1 人日（发布闸 + 用户并行轨）**。建议 11-24 冻结路演版，留 6 天缓冲。

## 1. 现状基线（实测，非推断）

| 读数 | 值 | 来源 |
| --- | --- | --- |
| 线上未登录主流程 | health/search/compare/refresh/follow-up 全 200，console 0 | `artifacts/cloud/20261113T161149Z/evidence.json` |
| 真实检索质量 | 12 篇中 8 篇 `abstract:""`；6 篇年份 ≤2017（1992/1998/2000×2/2002/2017） | 同上 `functionCalls[1].body.papers` |
| 真实比较填格 | 5/16（未知 11）；早前两轮 3/8 ×2 | 同上 `steps[live-compare]`；`artifacts/cloud/20261113T111639Z-fillrate/fillrate.json` |
| 端到端计时 | 示例腿 589ms；检索 ≈1363ms（t5−t4）；复访恢复 151ms；追新 1581ms | `artifacts/cloud/20261113T110552Z-timing/timing.json` |
| 体积预算 | initial JS 81715 B gzip / total 87665 B gzip（≤200/350 KiB） | `artifacts/20261113T144704Z-verify/VALIDATION-round.md:20` |
| 截图面 | 10 面 ×2 视口 = 20 张，已逐张目视 | `artifacts/20261113T144704Z-e2e/capture/capture-manifest.json` |
| 演示视频 | 不存在（artifacts 下无 webm/mp4） | `find artifacts -name "*.webm" -o -name "*.mp4"` 空 |
| 分享 meta | index.html 仅 charset/viewport/空 favicon/title，无 description/OG | `index.html:3-8` |

## 2. 问题与改法清单

### A. 输入与诚实质量（server，需一次发布闸）

**A1 摘要覆盖率 8/12 为空。**
证据：`evidence.json` papers 中 8 条 `abstract:""`，全部来自 Crossref（Crossref 11 条中仅 3 条带摘要）；OpenAlex 仅命中 1 条（带摘要），arXiv 0 条。
改法：对 crossref/arxiv 来源且有 DOI 的条目，用 OpenAlex `https://api.openalex.org/works/doi:<doi>` 回填 `abstract_inverted_index` 重建摘要；失败进既有 `missing_sources/failure_details` 降级机制，不伪造。无模型调用。
验收：离线 fixture 单测（inverted-index 重建逐字相等）；线上验收同 query 空摘要 ≤3/12；降级路径负控（OpenAlex 桩 500 → 仍返回且标注）。
工时 0.5d。闸：发布。

**A2 无相关度排序，老文献混入首屏。**
证据：同上，1992《Lessons of a First-Year Use of the Automated Reasoning Tool》、1998《Story-morphing…》、2000《Rational Agents》等排在结果中。
改法：服务端打分 = 标题/摘要 query 词命中 + 年份衰减（<2015 重罚）+ 来源置信；**只排序不删除**，并在文献卡显示「相关度」与「无摘要」标签，保持诚实可见。
验收：pinned query 的离线 fixture 单测断言 top4 均 ≥2015 且命中 ≥1 词；线上目视首屏 4 卡均为 agent 主题近年文献。
工时 0.5d。闸：发布（与 A1 同批）。

**A3 填格率 31–37%，模型侧上限。**
证据：5/16 与 3/8×2（见基线）。
改法：先做 A1+A2 改善输入，再用 `dev/cloud-fillrate.mjs` 预注册复测两轮；若仍 <50%，才上预注册 prompt 变体（逐列要求连续证据 span），沿用既有「不达标即回退」规则；**不得**为凑填格放宽未知规则。
验收：两轮 receipts 落盘 + 前后对照表（含 n、日期、query）；回退规则写入 ledger。
工时 0.5d（含云端配额消耗 ≤8 次比较，知情）。闸：发布 + 配额知情。

**A4 未知格不可聚焦、无解释。**
证据：`src/components/ComparisonMatrix.tsx:219-221` 未知格为纯 `<td>` 文本。
改法：改为可聚焦元素 + `aria-describedby` 指向「未知＝摘要中无连续原文依据」解释 + 「查看摘要」入口（只读抽屉）；`UNKNOWN_CELL_NOTE` 文案保持钉死不变。
验收：e2e 键盘 Tab 可达未知格、解释文案出现；矩阵验收串不变。
工时 0.2d。闸：无（随 P1 批发布）。

### B. 首观与移动缺陷（本地，无闸，P0）

**B1 移动顶栏语义 badge 被省略号截断。**
证据：`src/App.tsx:1047-1051` badge 是 `.topbar__crumb` 内 span；`src/globals.css:369` 对该容器 span 统一 ellipsis；`390x844-hero.png` 可见「真实…」「v0.…」「仅存…」。
改法：≤640px 隐藏版本 badge；模式/本机 badge 换短文案（示例/真实/本机）并保留 `title` 全量；crumb 课题名保留 ellipsis（合理）。
验收：390px 截图语义 badge 无省略号；e2e 断言短文案存在且 title 含全量。
工时 0.1d。

**B2 概览 KPI 时间值被截断。**
证据：`src/globals.css:406` `.kpi__value` nowrap+ellipsis；`12-live-search.png` 显示「11-13 16:…」。
改法：上次追新 KPI 改两行（日期行 + 时间行）或相对时间（今天 16:11）+ `title` 全量；保留 tabular-nums。
验收：232px 概览栏截图完整可读；e2e 断言无截断（scrollWidth ≤ clientWidth）。
工时 0.1d。

**B3 favicon 为空。**
证据：`index.html:6` `<link rel="icon" href="data:," />`。
改法：内联 SVG data URI「研」字标（与 hero mark 同形同色）。
验收：dist index.html icon 非空；浏览器记录 0 个 favicon 404。
工时 0.05d。

**B4 失败文案承诺重试但无重试控件。**
证据（2026-11-13 现读）：`src/App.tsx:844`「可稍后重试」、`:893`「未自动重试」，均无按钮。2026-11-24 更正：该句已改为「未自动重新提交」，以区分服务端单请求内的有界重试与客户端不重新提交；此处保留 2026-11-13 的当时读数作历史。
改法：检索/比较失败 alert 内加「重试」按钮，真实 re-dispatch 同一请求；保留「不自动重试」语义。
验收：e2e 断网桩 → 失败 alert 含重试 → 点击后恢复成功；负控：重试仍失败时 alert 保持。
工时 0.15d。

**B5 矩阵移动横滚无 sticky 行头。**
证据：`src/globals.css:221` 仅 thead sticky；`390x844-matrix.png` 横滚后论文列不可见。
改法：`th[scope=row]` sticky left:0 + 不透明背景 + 右缘阴影；与既有自定义滚动条同语言。
验收：390px 横滚 200px 截图行头仍可见；桌面不回归。
工时 0.1d。

**B6 摘要全文常驻撑长页。**
证据：`src/components/PaperLibrary.tsx:111` 全文渲染。
改法：默认 3 行 clamp + 「展开/收起」按钮（`aria-expanded`）；状态存既有单一 state blob。
验收：e2e toggle 断言 + 首屏高度下降截图对比；localStorage 仍恰好 1 条目。
工时 0.1d。

### C. 工作流效率与可发现性（本地，P1）

**C1 stepper 不可点。** 证据：`src/components/FlowStepper.tsx:21` 仅 `<li>`。改法：每步改 button 滚动到对应 section（复用 scroll-margin），保留 `aria-current="step"` 与 done 判定逻辑不变。验收：点击落点不被吸顶顶栏遮挡；e2e 六步落点断言。0.15d。
**C2 文献库无排序/站内搜索/批量。** 证据：`src/components/PaperLibrary.tsx:51-62` 仅状态筛选。改法：排序 select（相关度/年份/来源）+ 库内过滤 input + 批量勾选「加入比较」（>4 时 toast 拒绝并保留勾选）。验收：e2e 排序断言、过滤断言、批量上限负控。0.4d。
**C3 空态纯文本。** 证据：`src/App.tsx:840-846`、`ComparisonMatrix.tsx:187-191`、FollowUp 空态。改法：图标 + 主 CTA（打开示例/试检索）+ 一张骨架预览卡示意论文卡形态；文案保留既有钉死串。验收：空态截图含可点 CTA 且点击真实生效。0.3d。
**C4 加载仅文字无骨架。** 证据：`src/App.tsx:819` 仅 statusText。改法：CSS-only 骨架（library/matrix），`prefers-reduced-motion` 下静止。验收：delayed 桩下骨架可见截图；reduced-motion 面无动画。0.2d。
**C5 导出缺证据表 Markdown / BibTeX / 打印。** 证据：`src/components/ExportMenu.tsx:41-55` 仅 CSV×2 + 课题 MD。改法：新增「导出证据表 Markdown」（含未知格逐字 + 逐字依据 + 来源/年份/DOI）、「导出 BibTeX」、「打印证据表」（print CSS 一页）。验收：下载内容断言未知格逐字存在；headless print PDF 目视一页不裁切。0.4d。
**C6 证据抽屉缺原文入口。** 证据：`src/components/EvidenceDrawer.tsx:74-82` DOI 仅文本、仅复制引用。改法：加「打开原文」DOI 锚按钮 + 「复制证据原文」按钮（复用 clipboard 状态机）。验收：e2e clipboard 桩断言两种复制内容；锚 rel 安全。0.15d。
**C7 新手解释缺失。** 证据：全库无「怎么读矩阵/证据填格」解释控件。改法：矩阵标题旁「怎么读」popover（未知规则 + 填格含义 + 示例/真实标识含义）+ 首跑 3 步引导（可关闭、dismissed 存 state blob）。验收：首跑出现、关闭后复访不再出现、storage 单条目不变。0.3d。

### D. 评审材料闭环（P1/P2 + 用户并行轨）

**D1 分享 meta 与 OG 图缺失。** 证据：`index.html:3-8`。改法：meta description + OG/twitter tags + 1200×630 OG 卡（Chromium canvas 由 v3 首屏合成，本地生成）。验收：dist head 断言；分享预览目视。闸：发布。0.2d。
**D2 演示视频未产出。** 证据：artifacts 无 webm/mp4。改法：playwright `recordVideo` 录黄金路径（示例→证据→真实检索→筛选→比较→证据→导出→追新）≈90s，ffmpeg 修剪 + 中文字幕（本机已知工具链）。验收：时长 85–95s、逐段目视六步齐全、无控制台错误 overlay。无闸。0.5d。
**D3 路演离线包未打。** 改法：冻结 dist + `dev/server.mjs` + 一键启动脚本 + sha256 清单（清单相对路径，校验 cwd 钉死）。验收：断网起服务跑通主流程；清单 `sha256sum -c` 全 OK。无闸。0.2d。
**D4 配额剩余不可见。** 证据：`src/App.tsx:1238` 仅传 `quotaLimit={60}`；429 文案「明天再来」无重置时间。改法：优先 health 增 `used/remaining/resetAt`（server，闸：发布）；过渡期本机计数并明确标「本机计数」。验收：429 面显示重置时间或带标签计数；负控 limit-2 复跑。0.3d。
**D5 axe 门未接。** 改法：devDep `axe-core`，e2e 增扫描，0 serious/critical 才绿。验收：报告落盘 artifacts；负控（植入一个无名称按钮）必须红。0.3d。
**D6 版本与冻结。** 改法：冻结时 bump `v0.2.0-roadshow`，按 delivery 规则记录 dist 清单/SHA/gzip；冻结后零写入。闸：发布。0.1d。
**D7 周自检面更新。** 改法：capture manifest 增新面（骨架、空态 CTA、移动 badge、打印面、未知格解释），faces/entries 对账。验收：manifest 计数与截图文件数相等。0.2d。
**D8 用户并行轨（不占开发工时）**：🛑F 邀 5 名学生 + 六任务记录表 + SUS（`dev/sus-score.mjs` 已有）；作者信息（姓名/学校/专业/年级 + Qoder 账号）；🛑G 发帖授权；RepoWiki 在 Knowledge Center 触发生成；大学生认证自查。步骤已在 `docs/competition/task-16-17-gate-runbook.md`。

## 3. 不做清单（护栏）

PDF 上传/全文解析、账号与云端课题同步、自动推送、长篇综述、QCA/QODER_PAT、削弱「未知」规则、刷榜、无授权新建云资源、平台 Service Worker、i18n、超出预算门的性能微优化。依据：`.qoder/rules/product.md` 与项目约束；体积预算已绿（81715/87665 B gzip），不再投入。

## 4. 执行顺序、闸门与日历

1. **11-14 · P0**（B1–B6）：本地改 → `npm run verify` 全绿 + 20 面目视 + 新增移动断言 → 落盘 `artifacts/<stamp>-p0/`。无云动作。
2. **11-15–17 · P1 本地**（A4、C1–C7、D2、D3）：同批 verify + 目视 + 视频目视。
3. **11-18 · 🛑 发布授权**（A1、A2、D1、D4、D6 与 P1 同批一次发布）：未登录浏览器验收主流程 + A3 预注册填格复测 + 负控（limit、未知、storage 单条目）→ 落盘 `artifacts/<stamp>-optimization/`。
4. **11-19–21 · P2**（D5、D7）+ 视频字幕精修 + 离线包演练。
5. **11-22–23 · 🛑F** 五人 usability（用户邀人，我出记录表与计时/SUS 汇总）。
6. **11-24 · 冻结路演版**（D6）：冻结后零写入；离线包指纹比对。
7. **11-25–29 · 缓冲**：周自检准备（12-01/08/15）、发帖材料定稿、RepoWiki 证据整理。
8. **11-30 18:00 前 · 🛑G** 发帖 + 提交（用户授权后执行）。

风险与对策：A1 增加 OpenAlex 调用量 → 复用既有降级与 `missing_sources` 标注，单请求超时沿用 45s 预算内子超时；A3 消耗配额 → 两轮 ≤8 次，远低于 60/日；发布闸等待 → P0/P1 本地批不依赖闸，可先行；录屏中文路径/字体 → 沿用本机已验证 ffmpeg/ass 工具链；阈值边缘判据 → 新断言一律带硬读数申报，不调阈值凑绿。

## 5. 验收总门

`npm run verify` 全绿（vitest + Deno + e2e）；截图 20→25 面逐张目视；未登录主流程六步全通；负控三件（limit-2、未知格、storage 单条目）必须会红；体积门 ≤200/350 KiB gzip；axe 0 serious/critical；全部证据落盘 `artifacts/<stamp>-optimization/`（命令、退出码、原始输出、指纹、已目视截图、已知限制）。任何一项未过，不进入冻结。