# 研伴 2.0 · 深度审计发现（AUDIT_FINDINGS）

> Phase 1 产出（24h 审计改造夜）。口径：**每条结论必须给 文件:行号 或 实测数据/命令**；
> 无法取证的写「推断」。改造前基线证据在 `docs/evidence/`。

## 1. 任务书 12 项问题逐条核实

| # | 问题 | 结论 | 一手证据 | 本次处置 |
|---|---|---|---|---|
| P0-1 | 回复全是固定模板 | **属实** | `dialogue_manager.py:117-177` 全文无 llm 导入；回复是 f-string 拼接（`:161-166`）。线上实测同项目 5 轮不同输入 → `UNIQUE_REPLIES=2/5`、4 对相似度 **1.000**（`evidence/`+任务书§2.1 记录）；本地 3 轮 `confidence 0.423→0.562` 而 reply 字节级不变；单轮 **0.03s(本地)/0.13s(云端)** → 对话路径零 LLM 网络调用 | ✅ 接入 `mentor.ask`（GLM），规则提取降为后台结构化通道 |
| P0-2 | 对话没有上下文记忆感 | **属实** | `memory/retriever.py:40 retrieve()`、`:66 summarize_context()` 只被 `plugins.py:17`、`paper/qa.py:21`、tests2 引用；`dialogue_manager` 与对话路径**零引用** | ✅ 近 6 轮原文 + TF-IDF top-k 记忆注入；承接率实测 3/4–4/4 |
| P0-3 | 反问像查户口 | **部分属实** | 不是"写死两句话"：`clarification.py:10-19` 是 **8 条固定问句池**，`interview_agent.py:20-30` 用 `head="先跟你对齐两件事："` + `"；".join` 拼 2 条 → 同一 intent 下 100% 确定复现，用户体感"固定一句"成立 | 🟡 提示词硬约束「最多一个问号」+ 阈值 0.62→0.52；未做 chips 点选 |
| P1-4 | 没有流式输出 | **属实** | 全仓（含 `webui/src`）`StreamingResponse\|text/event-stream\|EventSource` **0 命中**；线上 openapi 32 路径无一含 stream（`evidence/openapi_baseline.json`） | ✅ 新增 `/companion/chat/stream` + 前端 getReader；实测经 vite 代理不被缓冲（首块 0.05s / 77 事件） |
| P1-5 | 检索结果相关性差 | **根因与描述不同** | 英文主题 Crossref top5 人工打分 **2.0/2**（可用）；中文主题未英译时 **0.67/2**，召回「变电站接地网施工」这类无关文献；`arxiv` 在本机对**裸端点**都返回 406（6 组用例矩阵，含自定义 UA），OpenAlex/S2 一律 429 | 🟡 拆出自带 ArxivProvider（UA+退避+abstract/OA）、`get_json` 429 退避；结论：真正的风险是**英译不可用时的静默回落**，见 §3 |
| P1-6 | 论文卡片信息单薄 | 属实 | `Companion.tsx:159-182` 卡片固定三段式，无 TLDR/作者/OA/provider | ✅ 徽章（venue/年份/被引/OA/状态）+ TLDR + 「为什么推荐」可展开 |
| P1-7 | PDF 是原生 iframe | 属实 | `Companion.tsx:211 <iframe src={pdfUrl}>`；后端 `/paper/{pid}/qa` 已存在且前端已接（自由输入框），但**无划词** | ❌ 未做（需 pdf.js，`docs/REMAINING_ISSUES.md` 第 3 条已登记为遗留） |
| P1-8 | 知识库无 UI | 属实 | `webui/src` 全文搜 `knowledge` **0 命中**；后端 5 个 `/knowledge/*` 端点齐备；`auto_grow_*` 只被手动端点调用，`paper_memory.save_many` 不触发 | ✅ 知识库 Tab（列表/全文/[[双链]]跳转/backlinks/搜笔记/zip 导出）+ feedback 自动触发自生长 |
| P1-9 | 导图只有 Mermaid 源码 | 部分属实 | `ToolsPanel.tsx:105` 已 `mermaid.render` 注入 SVG（不是源码），但**只读**、无点击/筛选/加权 | 🟡 加了事件委托：点节点文字→定位论文卡；加权/过滤未做 |
| P1-10 | 无 onboarding | 属实 | 空状态只有一行灰字（原 `Companion.tsx:122-126`） | ✅ 3 张示例研究卡 + 价值主张 + 输入框引导 |
| P2-11 | 暗色/移动/骨架屏 | 部分做 | 右栏定宽 `w-[460px] shrink-0` 不利移动端；无 `dark:` 类 | 🟡 已做流式占位与错误重试；暗色/移动未做 |
| P2-12 | 消息无 markdown 渲染 | 属实 | 原气泡 `whitespace-pre-wrap` 纯文本，`components/Markdown.tsx` 存在却没被对话使用 | ✅ 复用 `Markdown.tsx`（并把 `[n]` 预处理成锚点） |

## 2. 审计新发现（任务书没列）

| 编号 | 发现 | 证据 | 严重度 | 本次处置 |
|---|---|---|---|---|
| N-1 | 🔴 **用户反馈从不参与排序**（16h 任务书 DoD 11 实际未实现） | `engine.py` 全文不读 `paper_memory`/rejected；`test_phase_ef_flow.py:109` 甚至**断言两次排序完全相同** | P0（验收造假风险） | ✅ `_intent_feedback()` 接入收藏/排除并给出可见理由 |
| N-2 | 🔴 `open_access` 被写死 `False` → OA 加分与理由分支永不可达 | `engine.py:70` 与 `:114` 对照 | P1 | ✅ `_normalize` 读真值 |
| N-3 | `paper/qa.py:35` 在同步函数里裸调 `chat()` **未 await** → 非 MOCK 下 answer 是协程 repr | 代码直读 | P1 | ✅ `run_async(chat(...))` |
| N-4 | 检索异常被吞并写入**空字符串**助手消息 → 前端空气泡 | `dialogue_manager.py:158-160` | P1 | ✅ 改为带原因的 `[系统]` 消息 |
| N-5 | 状态机 `SCREEN/READ/REFINE` 三态永不进入 | `state_machine.py:19-33` 的 `TRANSITIONS/can_transition` 无人调用；`dialogue_manager` SEARCH 直跳 DELIVER | P2 | ❌ 未动（补状态需产品定义，写进遗留） |
| N-6 | `extractor.py:4-5` docstring 声称"LLM 通道（可选增强）"，文件内无任何 LLM 代码 | 代码直读 | P2（文档欺骗性） | ❌ 未动，登记 |
| N-7 | `workflow_router.route_plan` 只服务 `/companion/route`，对话流从不调用 | `router.py:258` vs `handle_message` | P2 | ❌ 未动，登记 |
| N-8 | `docs/YANBAN2_PLAN.md:24` 写的 `MemoryRetriever` 类不存在（实际是模块函数） | `retriever.py` | P2 | ❌ 文档订正待办 |
| N-9 | 测试无 `conftest.py`，`LLM_MOCK=1` 靠 5 个测试文件各自 import 期设置，收集顺序敏感；`addopts="-m 'not live'"` 使 72 个 `def test_` 收集 67 | `pyproject.toml`、`tests2/test_phase_a_cognition.py:11` | P1（回归门可被环境破坏） | ❌ 未动，登记为遗留 |
| N-10 | 🔴 提示词约束挡不住论文标题幻觉：无候选论文时模型仍写出「1.《基于多智能体协作的钓鱼网站检测方法》」 | 2026-09-20 15:14Z 本地真实 GLM 探针（`evidence/g5_stream_v2.txt` 第 5 轮） | P0（竞赛诚信） | ✅ 加程序化校验 `unverified_titles/strip_unverified`，复测 `HALLUCINATED_PAPERS=[]` |
| N-11 | 云端曾出现一段**恒定 4.70±0.03s** 单轮时延（5 次连测），7 分钟后同脚本复测回落 0.13s | 本会话实测记录 14:29–14:36Z | 未复现 | ❌ 归因未完成，进 §4 |

| N-12 | 🔴 新会话（confidence=0.231、无任何历史）里模型仍说「你之前提到过深度学习学过一点」——**编造记忆/假称记得**，属对话侧幻觉 | 线上 POST /companion/chat 单轮取样（水下小目标检测+两块3080） | P1（可信度） | ✅ SYSTEM 已加「只有上下文里真出现过才可说『你之前说过』」，需下轮复测 |
## 3. 检索链的真实薄弱点（比"英译未验证"更严重）

`_english_query` 在 `LLM_MOCK` 或**任何异常**时静默返回中文原查询（`engine.py:35,46-48`），
而 Crossref 对中文主题会召回完全无关的中文电力/工程文献（附录 A 打分 0.67/2）。
即：**英译一失败，用户就会看到毫不相干的论文，且界面没有任何提示**。
本次未改这一行为（改动会影响 1.0 共用路径的检索结果），已登记为遗留项，建议：
失败时在响应里回 `query_fallback: true`，前端显示「按中文原词检索，相关性可能偏低」。

## 4. 时延归因（未完成项）

`/companion/chat` 稳态 0.13s（云端）/0.03s（本地），因为对话路径原本零 LLM。
接入 GLM 后本地实测：非流式单轮 5.9–7.1s；流式首字 3.5–7.8s（`evidence/g4g5_stream_real.txt`），
一次 20.5s 伴随 `GLM 流式调用失败：`（异常 str 为空）→ 走 `[降级]` 保底，降级率 1/5（门限 ≤20% 内）。
**未做的检查**：分阶段埋点（intent→search→LLM 各段 ms），因此无法区分"GLM 首 token 慢"与"provider 检索慢"。
登记为遗留；改进方向：SSE 的 `meta` 事件已在检索完成后立即下发，用户首屏反馈 0.05s 级，实际感知优于 TTFB 数字。

## 5. 暂不修清单（含理由）

- 状态机三态不可达（N-5）：需要产品定义「SCREEN/READ/REFINE 的用户可见动作」，盲改会假装修好。
- 暗色模式 / 移动端：460px 定宽列要重做布局，收益低于把对话质量坐实。
- pdf.js 划词：需新增依赖与整块渲染层，单独立项。
- Elicit 式自定义抽取列：逐篇 LLM 抽取的 credit 与延迟成本未评估。
- `sources.arxiv_search_raw` 的 UA 缺陷：属 1.0 共用路径，冻结面边缘，只在 2.0 provider 内自带实现。
