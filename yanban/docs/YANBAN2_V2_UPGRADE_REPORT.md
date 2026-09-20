# 研伴 2.0 · 深度审计与一流对标改造报告（v1）

执行窗口：2026-09-20 22:59 → 23:45（+08:00，连续自主运行）· 分支 `feature/companion-2.0`
提交：`ac2f96f` 任务A → `8c0e049` 任务B/C/D → 本次文档提交
上位文档：`输出/Qoder_深度审计与一流对标改造任务书.md` · 执行提示词：`输出/研伴2.0_深度审计与一流对标_24小时执行提示词_v1.md`

---

## 0. TL;DR

「回答都是固定的一句话」的根因确认并已修：**对话路径从来没有调用过 LLM**（实测单轮 0.03s/0.13s 即零网络生成，
同一项目连续 5 轮不同输入只有 2 种回复、4 对逐字节相同）。现在回复由 GLM 依据「研究状态 + 近 6 轮原文 + TF-IDF 记忆 + 候选论文」生成，
并新增了 SSE 流式；线上（47.114.38.125:8041）已同步实测：**5 轮回复 5/5 唯一、零模板腔、承接 4/4、其中一轮当场内联 3 篇真实论文**。
顺带修掉两处任务书没列但性质严重的缺陷：**用户反馈从不参与排序**（16h 任务书 DoD 11 当初并未真正实现）、`open_access` 被写死 `False`。

## 1. 门状态表（全部为实测，非推断）

| 门 | 判据 | 结果 | 证据 |
|---|---|---|---|
| G1 回归 | `LLM_MOCK=1 pytest -q` ≥67 passed，退出码 0 | ✅ **67 passed, 5 deselected**（71.98s） | `docs/evidence/g1_final_backend.txt` |
| G2 类型 | `npm run typecheck` 退出码 0 | ✅ 0 | `docs/evidence/g2.txt` |
| G3 构建 | `npm run build` 退出码 0 | ✅ built in 21.93s | `docs/evidence/g3.txt`、`webui/dist` |
| G4 对话质量（本地真实 GLM） | 唯一 5/5、sim ≤0.55、模板 0、降级 ≤20% | ✅ 5/5、**0.319**、0/5、0/5、承接 4/4 | `docs/evidence/g4_local_real_nonstream.txt` |
| G4′ 对话质量（**线上**真实 GLM 流式） | 同上 | 🟡 5/5、**0.595（略超 0.55）**、0/5、0/5、承接 4/4、内联 1/5 轮、`QUESTIONS=[1,1,2,1,0]`（一轮 2 问） | `docs/evidence/g10_cloud_stream.txt` |
| G5 流式 | SSE 端点可用 + 不被代理缓冲 | ✅ 直连首块 0.13s/77 事件；**经 vite 代理 0.05s/54 事件**（假设已证伪为"不缓冲"） | 本文件 §2、`evidence/vite.log` |
| G5′ 首字时延 | 本地 ≤2.5s、线上 ≤3s | ❌ **未达标**：本地 3.5–7.8s、线上 5.0–14.7s（GLM 自身首 token 延迟，非代码路径） | `g4g5_stream_real.txt`、`g10_cloud_stream.txt` |
| G6 检索 | 三主题 top5 相关性 ≥1.6/2 | 🟡 英文式 **2.0/2** ✅；中文式未英译 **0.67/2** ❌；arXiv 本机 406 全拒、OA/S2 429 | `docs/BENCHMARK.md` 附录 A/B |
| G7 知识库/导图 | UI 可列/可读/双链跳转/backlinks/导出/点击 | ✅ 已实现并构建通过；❌ **未做浏览器截图取证**（本夜无法开可视化浏览器完成可复现截图） | `webui/src/pages/Companion.tsx` 的 KnowledgePanel |
| G8 首屏 | 空状态 3 张示例卡 + 价值主张 | ✅ 代码落地 | 同上 `EXAMPLES` |
| G9 渲染 | 助手消息走 `Markdown.tsx`，`[n]`→锚点 | ✅ 代码落地（无截图取证） | 同上 `linkifyCitations` |
| G10 线上 | 新端点上线 + 健康 + **数据不丢** | ✅ 32→34 路径（新增 `/chat/stream`、`/knowledge/{pid}/export`，无消失端点）；`/health` 200；**项目数 7→7** | `openapi_after.json`、同步输出 |
| G11 冻结面 | master/网关/梧桐链路未动 | ✅ `master` 零提交、`mcp-aip-gateway` 零 diff、未执行任何 compose/systemctl/端口绑定命令；`/health`+`/protocol/aip` 与开工基线**逐字一致** | `frozen_baseline.txt` vs `frozen_after.txt`（注：sslip https 项复验时漏跑，该项基线本身为"本机不可达"） |
| G12 凭据卫生 | 无密钥/口令进入文件、日志、提交 | ✅ 全程未读 `.env` 值（只 `source` 进子进程环境）；云端口令经 `DEPLOY_PW`/就地读取，未打印未落盘；提交清单逐条核对（`data/yanban.db` 与 vault 未提交） | 本文件 §5 |
| G13 北极星盲测 | 不懂技术的真人指认 AI 答对率 ≤50% | ❌ **未执行**——需要真人参与，无人值守夜无法取得被试。原始素材已备好待你找人 | `evidence/g10_cloud_stream.txt` 的 5 组问答 |
| 防幻觉 | 回复里的论文标题必须来自真实检索 | ✅ 本地一度**实测到编造**（无候选时模型自写《基于多智能体协作的钓鱼网站检测方法》）→ 加程序化校验后本地与线上均 `HALLUCINATED_PAPERS=[]` | `mentor.unverified_titles`、`g5_stream_v2.txt`(修复前) vs `g10_cloud_stream.txt` |

## 2. 改了什么 / 为什么

### 任务 A · 对话灵魂（P0）
1. **`companion/conversation/mentor.py`（新增）**：上下文装配 + GLM 生成 + 防幻觉清洗。
   系统提示词把"接住学生上一句 → 给一个实质判断 → 最多问一个问题 → 有候选就内联编号论文"写成硬约束（含"全文最多一个问号"这种可机检的表述）。
2. **`dialogue_manager.py`**：拆为 `prepare_turn`（结构化提取 + 状态机 + 检索）与 `finalize_turn`（持久化），
   新增 `stream_events`。规则提取器**不再决定回复文本**；LLM 失败才回落模板并加 `[降级] ` 前缀（前端显式标"模型不可用，已降级回复"）。
   顺手修：检索异常不再写成空气泡（改为带原因的 `[系统]` 消息）、模块 docstring 与实现对齐。
3. **`llm.py`**：新增 `chat_stream`（真流式，MOCK 下切片吐出、零网络）与 `run_async`（同步端点里跑协程）、`REAL_CALLS` 计数。
4. **`/companion/chat/stream`**：SSE `meta → delta* → amend? → done`，带 `X-Accel-Buffering: no`；旧 `/chat` 行为保持不变（测试与旧前端依赖）。
5. **`clarification.py`**：`ready_for_search` 阈值 0.62→0.52。依据：五轮真实输入实测置信度只到 0.538，用户会被永久困在反问里出不来内容。

### 任务 B · 检索与论文卡
- **arXiv 406 定位**：6 组用例矩阵证明与 UA/参数/协议无关（裸端点也拒），是出口 IP 侧限制；仍把 provider 从 `sources.arxiv_search_raw` 拆出自带实现（UA + 退避 + abstract/open_access）。
- **429 退避**：`base.get_json()` 对 429/5xx 指数退避重试（原来一次 429 就白丢一个源）。
- **`open_access` 不再写死 False** → OA 加分与理由分支恢复可达。
- **反馈真正参与排序**：`_intent_feedback()` 读 Paper Memory 的收藏/排除，排除 −0.6 并给理由"你之前标过不相关，已降权"，收藏 +0.3。
- **TLDR**：`_attach_tldr()` 用 LLM 从 abstract 生成（MOCK/失败回落摘要前 120 字）；**LLM 只碰 `tldr` 一个字段**，title/doi/year/venue/citations 全部保持 Provider 原值（竞赛红线）。
- 前端论文卡：venue/年份/被引/OA/状态徽章 + TLDR + 「为什么推荐给你」可展开 + `id=paper-n` 锚点。

### 任务 C · 知识库与导图
- 右栏 Tab 化：论文 / 知识库 / 导图·工具。
- `KnowledgePanel`：笔记列表（标题+摘要+关联）、全文 markdown 渲染、`[[双链]]` 点击跳转、backlinks 面板、关键词搜笔记。
- **反馈驱动自生长**（原来 `auto_grow_*` 只被手动端点调用）：收藏/已读→论文笔记，排除→决策笔记（含理由），`/paper/feedback` 返回 `grown_note`。
- `GET /companion/knowledge/{pid}/export`：vault 打 zip 下载，Obsidian 可直接导入。
- 导图：在 ToolsPanel 渲染出的 SVG 上做事件委托，点论文节点→切到论文 Tab 并滚动定位。

### 任务 D · onboarding 与打磨
- 空状态 3 张示例研究卡 + 价值主张；助手消息 `Markdown.tsx` 渲染；流式占位（脉冲点 + "研伴在想…"）；
  错误态「重试」按钮（重发同一句）；PDF 无全文时给出版方链接；问研伴结果并入同一消息流。

### 测试
- `tests2/test_iteration_plugins.py` 一条断言更新：原断言把"知识库无自生长笔记"当既成事实（`r["notes"] == []` 兜底），
  本次把反馈→自生长接上后失效；改为断言"收藏的论文能被关键词搜到且命中确含关键词"。这是**行为被修正**导致的断言变化，不是削弱测试。

## 3. 前后同口径对照

| 指标 | 改造前（基线） | 改造后（本地真实 GLM） | 改造后（线上真实 GLM） |
|---|---|---|---|
| 5 轮唯一回复 | **2/5** | 5/5 | 5/5 |
| 最大两两相似度 | **1.000**（4 对逐字相同） | 0.319 | 0.595 |
| 模板腔「先跟你对齐两件事」命中 | 5/5 | 0/5 | 0/5 |
| 承接上一句（bigram 重叠） | 0/4 | 4/4 | 4/4 |
| 当轮内联论文 | 0/5 | 0/5（未达检索阈值） | **1/5 轮内联 3 篇** |
| 单轮时延 | 0.13s（无生成） | 5.9–7.1s；流式首字 3.5–7.8s | 流式首字 5.0–14.7s |
| 反馈是否改变排序 | ❌ 完全不参与（且有测试反向断言相同） | ✅ | ✅ |
| 论文标题编造 | 不可能编（不生成） | 修复前 1 次实测编造 → 修复后 0 | 0 |
| 对话记忆引用 | ❌ 零引用 | ✅ 近 6 轮 + TF-IDF top-5 | ✅ |

## 4. 已知限制（不粉饰）

1. **G5′ 首字时延未达标**：瓶颈在 GLM `glm-4-flash` 的首 token 延迟，不是本地代码路径；缓解是 SSE 的 `meta` 事件在检索完成即下发，前端首屏反馈 0.05s 级。
2. **G4′ 线上相似度 0.595 略超 0.55 门限**，且有一轮出现 2 个问号：模型偶发不遵守"最多一个问号"。可选下一步：把提问数做成生成后再校验（像论文标题那样）。
3. **G7/G8/G9 缺浏览器截图取证**：本夜未能在无人值守下取得可复现截图（内置 viewport 在窗口隐藏时 0×0）。功能代码与构建均绿，但"眼见为实"这一步欠着。
4. **G13 北极星盲测未执行**：需要真人被试。
5. **arXiv 与 OpenAlex/S2 在本机不可用**（406 / 429），线上是否恢复未单独取证；因此多源目前实际主要靠 Crossref。
6. **英译失败时静默回落中文原查询**，会把不相关文献直接给用户且界面无提示（`BENCHMARK.md` 附录 A 打分 0.67/2 即此路径）。建议加 `query_fallback` 标记，本次未做。
7. 状态机 `SCREEN/READ/REFINE` 仍不可达；`route_plan` 仍不参与对话流；pdf.js 划词、暗色、移动端未做。
8. **对线上演示实例的影响**：为取 G4′ 证据向线上发了 5 轮探测，会新增测试项目与对话记录（改造前后项目数对账为 7→7，是探测**前**的对账；探测后必然增加）。要清可执行：`DELETE FROM projects WHERE name LIKE '我想研究%'` 等级联清理。

## 5. 红线自查

- 未读、未截图、未复制任何 `.env`/`*.pem`/`secrets/`/`keyfiles/`/`certs/`/`.acps-cli/tokens/`/`yanban-registry/` 内容；`GLM_API_KEY` 只经 `set -a; . ./.env` 进入子进程环境。
- 云端 root 口令：只经 `DEPLOY_PW`/脚本就地读取消费，**未出现在任何输出、文件、提交里**。🔴 **提醒：任务书 `§1.2` 仍把它写成明文，请尽快改掉并轮换。**
- `master` 分支零提交；`code/mcp-aip-gateway` 零改动；未执行任何 compose/systemctl/Caddy/stunnel/端口绑定操作；未 force push、未删分支。
- 论文元数据全部来自 Provider；LLM 只生成 `tldr` 与面向用户的自然语言。
- 未引入任何新前端依赖（导图/ markdown 复用已有 mermaid/marked）；未安装新 MCP/插件。
- `data/yanban.db`（被 git 跟踪）与 `data/knowledge/` **未提交**，收尾前会还原（备份在 `docs/evidence/yanban.db.bak_*`）。
- 未写死任何新的面向用户模板；保底模板只在 LLM 失败时出现且带 `[降级] ` 前缀。

## 6. 下一步三件事（按性价比排）

1. **补可视化取证**：起 `vite dev` + 后端，用可复现截图（headless Edge + CDP 定尺寸）把 G7/G8/G9 与流式效果坐实，并顺手做一次 G13 真人盲测（素材已备好）。
2. **检索韧性**：给 `_english_query` 失败加 `query_fallback` 标记并在前端提示；线上复测 arXiv/OpenAlex/S2 是否恢复；若仍不可用，就在技术报告与答辩材料里如实说明"多源实际为 Crossref + （云端可用时）OpenAlex"。
3. **把提问数做成硬校验**（像论文标题那样），并补 `used_memory[]` 让"它记得我说过什么"在界面上可见——这是与 ChatGPT Memory 差距最小、体感最大的一步。
