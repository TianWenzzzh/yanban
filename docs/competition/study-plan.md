# 参赛 perfection 学习渠道清单（competition / study-plan）

本文件是**可勾选的学习渠道清单 + 完成判据**，不是验收证据、不是已完成学习的记录。每个 `- [ ]` 由用户本人学完后勾选；「完成判据」是「学到什么程度就够本项目用」的可核对标准，避免过度学习。

性质与边界：属**学习 / 设计材料**，不违反「现在不要动」——那条冻结的是**云端执行**（路径 B 重建 / 发布 / Secret / 公开访问），不是学习。本文件不触碰旧仓 `D:/AIC智能体互联/code/yanban/`、不触碰知识库 `E:\智能体资料`、不做任何云动作。

链接核实：下列资源均于 **2026-11-10** 经 WebSearch 核实真实存在；**前沿话题一律以官方文档为准**，CSDN 只用来「看中文代码快速上手」，务必核对版本（尤其 RAGAS API、OWASP 编号）。项目根：`D:/AIC智能体互联/code/yanban-studyhack/`（非 Git 仓库）。

缺口证据口径来源现读：`docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md` 第 18 节（完成审计清单）、`functions/core/matrix.ts`、`functions/providers/glm.ts`、`functions/providers/search.ts`、`functions/platform/quota-store.ts`。

---

## 渠道选择总原则（回答「B 站还是 CSDN」）

不是二选一，按话题性质分：

- **前沿 / 英文主导**（评估 RAGAS、Deno、OpenTelemetry、OWASP、学术 API）→ **官方文档为主，CSDN 实战文为辅**；B 站视频普遍滞后 / 就业导向，只作概念入门。
- **基础 CS**（数据库并发 / 事务隔离）→ **B 站名校课程 + 经典书最佳**（CMU 15-445 有中文字幕版），这是 B 站真正碾压 CSDN 碎文的领域。
- **人因 / 表达**（可用性测试、路演）→ **经典书 + 权威英文站 + B 站方法课 + 实战复盘文**。

### 三个先要知道的陷阱（均已搜索证实）

- [ ] 已知晓 **RAGAS v1.0 改了 API**：旧教程 `from ragas.metrics import faithfulness`（小写单例）已在 v1.0 移除；新写法 `from ragas.metrics.collections import Faithfulness`。认准官方 docs，别照抄旧 CSDN。
- [ ] 已知晓 **Deno Deploy 六个月后关停**（2026-10-09 Deno 团队并入 Cloudflare，运行时再维护约一年至 2027-10 后停止官方开发但保持开源）。本项目跑在 **Qoder Sites 的 Deno edge Function**（不是 Deno Deploy）⇒ 学**运行时本身 + PostgreSQL 约束**，别投入 Deno Deploy 托管。
- [ ] 已知晓 **Crossref 的 CSDN 文章大多跑题**：搜出来一片是「DOI 转 PDF 下载 / 文献批量下载」，那不是本项目场景（只取元数据摘要，项目明令禁止 PDF 全文解析）。要学 query 语法 + 元数据 schema + 限流礼仪，看官方 docs。

---

## 第一梯队 · 参赛硬验收（§18 要实测证据，现在就能学）

### 1. 评估体系 / 忠实度度量 —— 最核心的深度缺口

**缺口证据**：全项目无 `eval` 目录；`matrix.ts:67` 的 `validateCell` 只保证「证据是连续原文」（结构正确），保证不了「结论忠实于这段证据」；规格 line 205 自己写明不宣称零幻觉。要把「未知纪律」从规则升级成可测量的质量分。

**主渠道**：官方文档为主，CSDN 实战文为辅，B 站只作概念入门。

资源清单：
- [ ] 官方 · [RAGAS 官方文档 docs.ragas.io](https://docs.ragas.io/)（认准 `metrics.collections` 新 API）
- [ ] 官方 · [DeepEval deepeval.com](https://deepeval.com/)（另一框架，G-Eval / hallucination 指标，可对照）
- [ ] 最佳中文系统资源 · [代码随想录 RAG 评估体系](https://notes.kamacoder.com/llm/app/rag_evaluation.html)（检索侧 Recall@k/Precision@k/MRR/NDCG + 生成侧 RAGAS 四维 + 评估集构建三方法）
- [ ] CSDN 实战 · [RAG 质量评估全攻略：RAGAS 四维 + 生产监控](https://blog.csdn.net/yjc_1111/article/details/170195097)
- [ ] CSDN 实战（新 API）· [Ragas 从零为 RAG 打分](https://blog.csdn.net/2301_77625107/article/details/166490223)
- [ ] judge 偏置校准 · [2026 AI 测试开发面试题（三大偏置 + 校准）](https://devpress.csdn.net/aibjcy/6aed35fae5f4ca4eff8ec699.html)
- [ ] 裁判稳定性提醒 · [herosunly RAG 测评实战代码](https://blog.csdn.net/herosunly/article/details/151819317)（<100B 模型当裁判稳定性差，别用弱模型评弱模型）
- [ ] B 站概念入门（可选）· [RAG 企业项目实战 BV1j9e2zaEtV](https://www.bilibili.com/video/BV1j9e2zaEtV)（有评估章节，但整体就业导向，深度不如官方 docs）

**完成判据（够用程度）**：
- [ ] 能建一个 50–100 条金标准集（论文摘要 → 期望结论 / 期望「未知」）
- [ ] 能用 faithfulness 思路量出「结论是否被证据支撑」（拆声明 → 逐条判蕴含 → 支持数/总数）
- [ ] 知道 LLM-as-judge 三大偏置（位置 / 长度 / 自我偏好）及校准（交换顺序 / 不奖励冗长 / 裁判与被测不同族）
- [ ] 能区分「结构正确」（`validateCell` 已保证）与「忠实度」（待补的腿）

### 2. Deno / 边缘运行时 + 云数据库

**缺口证据**：§18 line 510「Deno / 云端 Function…有实测证据」未验证（本机无 Deno，不装）；`quota-store.ts:2` 用平台注入的 Supabase 形客户端，本地只测了结构切片。

**主渠道**：官方文档为主（**别学 Deno Deploy 托管**）。

资源清单：
- [ ] 官方 · [Deno 运行时文档 docs.deno.com](https://docs.deno.com/)（`Deno.serve`、权限模型、`npm:`/`jsr:` 导入、与 Node 差异）
- [ ] 官方（最贴近本项目）· [Supabase Edge Functions](https://supabase.com/edge-functions)（Qoder Sites 注入的就是 Supabase 形客户端，Edge Functions 同样跑 Deno）
- [ ] 官方 · [PostgreSQL 文档](https://www.postgresql.org/docs/)（表 / 约束 / 事务，与第 3 项重叠）
- [ ] 社区实战 · [Supabase Edge Functions 从 0 到部署](https://segmentfault.com/a/1190000048069891)（看 `functions new/serve/deploy` 流程即可，不必真去 Supabase 部署）
- [ ] 动态须知道 · [Deno 并入 Cloudflare 公告解读](https://view.inews.qq.com/a/LNK2026101218660100/)

**完成判据（够用程度）**：
- [ ] 能读懂 `Deno.serve` + 平台注入客户端的形状
- [ ] 理解边缘函数限制（冷启动 / 无持久进程 / 无 Node 原生模块）
- [ ] 明确「云端兼容性验证仍属未执行」，这条是路径 B 放行后才实测，现在只需把知识备好

### 3. 并发 · 配额 · fail-closed 设计

**缺口证据**：`quota-store.ts:32` `claimDailyQuota` 靠唯一约束 `(day,slot)` 而非事务限流、3 次重试、任何 error→`unavailable`（fail-closed）。§18 line 510/511 要「配额并发负控实测」+「每日硬上限 / 费用上限」。

**主渠道**：B 站名校课程 + 经典书最佳（B 站碾压 CSDN 的领域）。

资源清单：
- [ ] B 站首选 · [CMU 15-445 数据库系统导论（中文字幕）BV1XB2VY7EJA](https://m.bilibili.com/video/BV1XB2VY7EJA)（重点第 15–18 课：并发控制理论 / 两阶段锁 / 时间戳排序 / MVCC；官方课程站 `15445.courses.cs.cmu.edu`）
- [ ] 经典书 · 《数据密集型应用系统设计》（DDIA，Martin Kleppmann）事务 / 隔离级别 / 分布式系统章节
- [ ] CSDN 图解 · [事务隔离级别深度解析：从理论到 MySQL 实现](https://blog.csdn.net/m0_46633338/article/details/159257980)
- [ ] CSDN 图解 · [CMU15445 Project4 并发控制详解](https://blog.csdn.net/hey_we_go_/article/details/134428594)
- [ ] 官方 · [PostgreSQL 文档](https://www.postgresql.org/docs/) 的 Unique Constraints / `INSERT ... ON CONFLICT DO NOTHING` / Transaction Isolation
- [ ] 分布式限流（令牌桶 / 滑窗）· B 站搜「分布式限流 令牌桶 滑动窗口」（黑马 / 尚硅谷 Redis 课有图解）+ CSDN 图解文

**完成判据（够用程度）**：
- [ ] 能讲清「为什么唯一约束 + 3 次重试 + 任何 error→unavailable 是 fail-closed 且并发安全」
- [ ] 知道 `insertIfAbsent({day,slot},{onConflict:'day,slot'})` 正是 `ON CONFLICT DO NOTHING`，靠唯一约束把每日成功 claim 限到 limit
- [ ] 能设计 §18 line 510 要的配额并发负控（植入冲突证明它真会拦）
- [ ] 能区分 fail-closed vs fail-open 取舍、令牌桶 vs 滑窗

### 4. 真实文献源 API 工程

**缺口证据**：`search.ts:14` 接 Crossref / OpenAlex / arXiv 三源，有超时 race + `Promise.allSettled` + `failedSources` 降级；但真实源的噪声 / 截断摘要 / 限流 / 429 路径 e2e 全打 fixture 没覆盖（幻觉第三形态·语料噪声混入）。

**主渠道**：官方文档为主，**CSDN 大多跑题要避开**。

资源清单：
- [ ] 官方 · [Crossref REST API 文档 github.com/CrossRef/rest-api-doc](https://github.com/CrossRef/rest-api-doc) + `api.crossref.org`
- [ ] 官方 · [OpenAlex 文档 docs.openalex.org](https://docs.openalex.org/) / [新帮助中心 help.openalex.org](https://help.openalex.org/api/llm-quick-reference/)
- [ ] 官方 · [arXiv API 手册 arxiv.org/help/api/user-manual](https://arxiv.org/help/api/user-manual)（Atom XML、字段前缀 ti/au/abs/cat、`start`/`max_results` 分页）
- [ ] 最佳单篇实战 · [8 Free Research Paper APIs With No Key (2026)](https://dev.to/0012303/8-free-research-paper-apis-with-no-key-2026-57k6)（polite pool / mailto 礼仪 + 模糊匹配陷阱：第一条≠你要的论文，按 DOI / 精确字段解析）
- [ ] 限流须知 · OpenAlex 无 key 进匿名池（额度极低、超预算回 429），带免费 key + `mailto` 进 polite pool；Crossref 同理
- [ ] 通用工程 · HTTP 重试 / 指数退避：看官方 API rate-limit 章节 + 搜「exponential backoff」

**完成判据（够用程度）**：
- [ ] 能读懂三源 query 语法 + 元数据 schema
- [ ] 知道 429 / 截断摘要 / 噪声怎么处理（`search.ts` 现无 key，真实源 429 路径未覆盖）
- [ ] 能为真实源补一条非 fixture 的降级测试
- [ ] 避开 CSDN `gitblog_*`（SEO 镜像低质量）与 `weixin_*`（DOI 转 PDF 下载，跑题）

---

## 第二梯队 · 生产级深度（P009 三件套补齐）

### 5. 可观测性 —— 三件套里最弱的一环

**缺口证据**：目前只有 `glm.ts:53` 一行 `console.log(yanban_model … requestId …)`，没有结构化日志 / 追踪 / 指标。

**主渠道**：官方文档 + 优质中文博客（B 站体系化弱）。

资源清单：
- [ ] 官方 · [OpenTelemetry 文档 opentelemetry.io/docs](https://opentelemetry.io/docs/)（三大信号 Traces/Metrics/Logs、W3C Trace Context）
- [ ] 最佳中文文章 · [可观测性详解：三大支柱与 OTel 落地（cnblogs）](https://www.cnblogs.com/suyj/p/20742412)（研发埋点 / 运维平台分工、`traceparent` 传播、SLO、采样）
- [ ] 系列博客 · 崔亮的博客《入门 OpenTelemetry》系列（部署 / 自动埋点 / Collector / 链路 / 指标 / 日志）
- [ ] CSDN 实战 · [OpenTelemetry 分布式追踪（理论 + Python）](https://m.blog.csdn.net/qq_42568323/article/details/156163718)
- [ ] CSDN 实战 · [从零实现分布式链路追踪（Java/Golang）](https://blog.csdn.net/m0_74823388/article/details/146107631)
- [ ] B 站概念入门（可选）· 黑马 / 尚硅谷微服务课里的 SkyWalking 章节（链路追踪概念，但工具不同，别混淆）

**完成判据（够用程度，别过度学）**：
- [ ] 理解 OTel 三支柱概念 + trace_id 跨服务传播
- [ ] 能把 `glm.ts:53` 的 `console.log` 升级成带 requestId/trace_id 的结构化 JSON 日志
- [ ] 明确**不需要搭整套 Prometheus/Jaeger/Grafana**，本项目落地很轻

### 6. LLM 安全 / prompt injection

**缺口证据**：`glm.ts:28` 已有 `UNTRUSTED_DATA_RULE`（论文摘要视为不可信数据）——基础对了，但可成体系深化。

**主渠道**：官方英文站 + 优质中文解读。

资源清单：
- [ ] 官方 · [OWASP GenAI Security Project — LLM Top 10（genai.owasp.org/llm-top-10）](https://genai.owasp.org/llm-top-10/)（**版本提醒**：2026-08 已发新版、编号洗牌，只有 LLM01 提示注入 / LLM02 敏感信息泄露保住原位，别拿旧编号当永久标签）
- [ ] 最佳中文逐项解读 · [FreeBuf：从 LLM01 到 LLM10 十大风险详解](https://m.freebuf.com/articles/ai-security/502821.html)（每项「怎么被打、怎么防」+ 2025→2026 对照）
- [ ] 中文解读（2026 版）· [智能体 Harness 工程指南 3.1](https://yeasy.gitbook.io/ai_security_guide/di-yi-bu-fen-ji-chu-pian/03_frameworks/3.1_owasp_top10)
- [ ] CSDN 攻防实战 · [AI 安全评估与红队测试：OWASP LLM Top 10 + MITRE ATLAS](https://blog.csdn.net/a13662080711/article/details/161838662)（直接 / 间接 / 多模态注入）
- [ ] CSDN 版本变化 · [OWASP LLM Top 10 2025→2026 变化与开发实践](https://m.blog.csdn.net/jimmyleeee/article/details/164752030)

**与本项目连接（很有价值）**：
- `glm.ts:28` `UNTRUSTED_DATA_RULE` 防的正是 **LLM01 间接注入**（恶意指令藏在摘要里）
- 知识库虚构的 MCP 册 02 属于 **LLM04 数据与模型投毒**（2025 版起 RAG 知识库正式算投毒面）
- **LLM09 错误信息** ＝ 第 1 项的忠实度缺口
- **LLM06/10 无界消耗** ＝ denial-of-wallet 烧钱 ＝ 第 3 项的费用上限
- ⇒ OWASP LLM Top 10 把第 1、3、6 项串成一张图

**完成判据（够用程度）**：
- [ ] 能对着 OWASP 清单逐项说清项目已防哪条（LLM01 已有规则）、还弱哪条
- [ ] 理解直接 / 间接 / 多模态注入的区别

---

## 第三梯队 · 人因与表达（🛑F/G 放行后用）

### 7. 可用性测试 / UX 研究

**缺口证据**：§18 line 514「5 名学生测试及处置记录」——要科学地测「独立完成否 / 耗时 / 误点 / 原话」，不是随便拉人点一点。

**主渠道**：B 站方法课 + 经典书 + 权威英文站。

资源清单：
- [ ] B 站（已核实）· [用户界面评价方法 BV1CCj267EK3](https://www.bilibili.com/video/BV1CCj267EK3)（启发式分析 + SUS 量表 10 题详解，奇数正向 / 偶数反向）
- [ ] 权威英文站 · [Nielsen Norman Group nngroup.com/articles](https://www.nngroup.com/articles/)（usability testing 101、think-aloud、SUS、「为什么只需测 5 个用户」）
- [ ] 经典书 · Nielsen《可用性工程》、Steve Krug《Don't Make Me Think》（中文《点石成金》）、Tullis & Albert《用户体验度量》
- [ ] CSDN 实战案例 · [HarmonyOS 空间应用可用性测试方法分享](https://blog.csdn.net/qq_46104835/article/details/166990999)（任务制定 / 出声思维 / 观察记录 / 事后访谈 / SUS + 完成率/SEQ/SUS 分数案例）

**方法论要点（已核实）**：think-aloud 源自 Ericsson & Simon 1980，**3–5 人样本即可发现大量问题**（正好背书 §18 的「5 名学生」）；SUS（Brooke 1986，10 题 5 点 Likert，Cronbach α>0.90，小样本可用），计分：奇数题得分−1、偶数题 5−得分、总和×2.5。

**完成判据（够用程度）**：
- [ ] 能设计 5 人 think-aloud 测试，记录「独立完成否 / 耗时 / 误点 / 原话」
- [ ] 事后发 SUS 并正确计分
- [ ] 能写处置记录（每个困惑点 → 改 / 不改 + 理由）

### 8. 路演 / 技术写作 / 证据化表达

**缺口证据**：§18 line 513/515/516 要「作品帖 + Qoder 过程证据 + 冻结路演材料」。

**主渠道**：实战复盘文章 + 指南（书其次）。

资源清单：
- [ ] 最佳指南 · [DoraHacks 新手 Hacker 指南](https://dorahacks.io/zh/blog/news/hacker-success-guide)（「提交一个好 demo」：文字清晰 / 截图图表 / 可运行链接 / 演示视频 1–3 分钟 / 把提交当成路演说服评委为什么重要）
- [ ] CSDN 实战 · [黑客松实战指南：从创意到 Demo](https://blog.csdn.net/weixin_29164843/article/details/165833239)（评委时间极短 / 数据可视化看板 / 对比效果 / 预设场景一键触发 / 永远备 Plan B 演示视频 / 评审看「演」出来的完整度不是代码行数）
- [ ] Demo Day 清单 · [Web3 Bootcamp 共学笔记 klhbd.md](https://github.com/IntensiveColearning/Web3_Internship_Bootcamp_2026_Winter/blob/main/notes/klhbd.md)（界面和 PPT 外观重要 / 评委不一定运行代码 / 翻车不解释技术细节直接切备用视频 / 提前录完整 demo 视频 / 保留哈希等证明材料 / 讲完整故事说明动机）

**与本项目连接**：差异化恰恰是**用证据讲故事**——`artifacts/<时间>-<范围>/` 的命令退出码 / 指纹 / 截图链、对照实验全表（单 Agent 基线 + 最低分 + 样本量 + 日期）。作品帖草稿已有 `docs/competition/submission-post.md`，路演排练模板已有 `docs/competition/rehearsal.md`。

**完成判据（够用程度）**：
- [ ] 能写「动机→方案→证据→价值」的作品帖
- [ ] 能设计预设场景一键触发的 demo 脚本 + 录好备用演示视频
- [ ] 核心是证据，不是口号

---

## 学习顺序与进度总览

**顺序**：1 评估 → 3 并发配额 → 2 Deno/云 DB → 4 真实源。前两条是「完美」的技术深度核心，**现在就能学、就能设计评测集与并发负控方案**；后两条是路径 B 放行后立刻要用的实操。5/6 穿插着学（OTel 很轻、OWASP 把 1/3/6 串起来）；7/8 等 🛑F/G 放行前再集中看。

进度勾选（学完一项勾一项）：
- [ ] 1 评估体系 / 忠实度度量
- [ ] 3 并发 · 配额 · fail-closed
- [ ] 2 Deno / 边缘运行时 + 云数据库
- [ ] 4 真实文献源 API 工程
- [ ] 5 可观测性
- [ ] 6 LLM 安全 / prompt injection
- [ ] 7 可用性测试 / UX 研究
- [ ] 8 路演 / 技术写作 / 证据化表达

## 不必重学（已覆盖）

- Agent 方法论 / RAG / LangChain·LangGraph / Prompt / Transformer 基础——知识库 `E:\智能体资料` 已有，且项目里已落地。
- 前端性能预算 + 无障碍——已达标（首屏 gzip 75 KiB、a11y 套件绿）；想深化再搜 Core Web Vitals、WCAG ARIA 教程。

## 来源核实说明

本清单所有链接于 2026-11-10 经 WebSearch 核实真实存在。CSDN 文章质量参差，前沿话题以官方文档为准；版本陷阱（RAGAS API、OWASP 编号、Deno Deploy 关停）已在对应条目就地标注。本文件不含任何实测读数，不是验收证据；学习完成后由用户本人勾选，实测证据另按 `docs/VALIDATION.md` 与 §18 口径落 `artifacts/`。