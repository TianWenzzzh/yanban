# 研伴 2.0 实施计划（YANBAN2_PLAN）

> Phase 0 产出 · 分支 feature/companion-2.0 · 全部路径相对 `code/yanban/`

## 新增目录规划（不破坏既有布局）

```text
companion/                  # 认知层包（2.0 全部后端新代码）
├── __init__.py
├── db.py                   # SQLite 连接 + schema 初始化（data/yanban.db）
├── intent/
│   ├── model.py            # ResearchIntent Pydantic + SQLite CRUD
│   ├── extractor.py        # 对话→ResearchIntent 增量提取（LLM_MOCK 友好）
│   └── clarification.py    # clarification_score 引擎 + 问题生成
├── conversation/
│   ├── state_machine.py    # DISCOVER→…→DELIVER 八态
│   ├── interview_agent.py  # 反问决策（1-2 个高增益问题）
│   └── dialogue_manager.py # 对话编排入口（供 API 调用）
├── memory/
│   ├── user_memory.py      # users 表
│   ├── project_memory.py   # projects/project_memory 表
│   ├── paper_memory.py     # papers_feedback 表
│   ├── episodic_memory.py  # events 表 + 摘要
│   └── retriever.py        # MemoryRetriever.top_k（embedding/TF-IDF 降级）
├── literature/
│   ├── engine.py           # 多源编排入口 search(intent)→papers
│   ├── providers/
│   │   ├── base.py         # PaperProvider 抽象
│   │   ├── crossref.py     # 适配 sources.py Crossref 逻辑
│   │   ├── arxiv.py        # 适配 sources.py arXiv 逻辑
│   │   ├── openalex.py     # 新增（无需 Key）
│   │   ├── semantic_scholar.py  # 新增（无 Key 降级）
│   │   └── unpaywall.py    # OA PDF 定位
│   ├── dedup.py            # DOI + 标题模糊匹配合并
│   └── ranking.py          # 七级管线 + recommendation_reason
├── paper/
│   ├── resolver.py         # OA→PDF URL 定位
│   ├── downloader.py       # 下载+缓存 data/papers/pdf
│   ├── parser.py           # PyMuPDF 全文+分节
│   └── qa.py               # 论文上下文问答
└── api/
    └── router.py           # /companion/* 全部端点（挂载到 leader.py）
webui/src/pages/companion/  # 前端：Chat/Drawer(PDF.js)/Library/Map
tests2/                     # 2.0 新测试（LLM_MOCK=1 运行）
```

## 阶段实施清单（对应任务书 §10 时间盒）

### Phase A 认知层（H1-3.5）
- [ ] `companion/db.py`：SQLite WAL；表 users/projects/research_intents/conversations/messages/papers_feedback/events
- [ ] `intent/model.py`：ResearchIntent（任务书 §4 全字段）+ upsert/merge
- [ ] `intent/extractor.py`：`update_from_message(intent, message) -> intent'`（LLM chat_json；MOCK 返回脚本化增量）
- [ ] `intent/clarification.py`：缺口字段权重表 → clarification_score → top1-2 问题
- [ ] `conversation/state_machine.py`：八态枚举 + 转移守卫（confidence 阈值/检索触发）
- [ ] `conversation/interview_agent.py` + `dialogue_manager.py`：`handle(user_text) -> reply + state`
- [ ] `api/router.py`：POST /companion/chat、GET /companion/project/{id}、GET /companion/intent/{id}
- [ ] 挂载：leader.py `app.include_router(companion.api.router)`（追加式，不动旧端点）
- 验收门：POST 一句"我想做钓鱼检测"→ 响应含反问而非论文列表；LLM_MOCK 全绿

### Phase B 记忆（H3.5-5.5）
- [ ] 四类 memory 模块 + retriever（TF-IDF 起步，glm embedding 可插拔）
- [ ] 会话/项目持久化：重启进程 GET /companion/project/{id} 完整恢复
- [ ] 测试：test_memory / test_project_memory / test_paper_feedback
- 验收门：重启恢复（验收 3）

### Phase C 文献引擎（H5.5-8.5）
- [ ] providers/base.py：`async search(query, filters) -> list[RawPaper]`
- [ ] crossref/arxiv 适配 sources.py；openalex/semantic_scholar 新增（httpx，无 Key 可用）
- [ ] dedup.py：DOI 精确 + 标题 normalized 模糊（rapidfuzz 或 difflib）
- [ ] ranking.py：硬过滤→语义→intent 匹配→质量信号→多样性→LLM rerank(MOCK 跳过)→reasons[]
- [ ] api：POST /companion/search {project_id} → Paper[]（含 recommendation_reason[]）
- [ ] 测试：test_paper_dedup / test_ranking / test_provider_fallback（mock httpx）
- 验收门：≥3 Provider 真实返回+去重（验收 4/5）；三基线绿

### Phase D PDF（H8.5-10.5）
- [ ] resolver/unipaywall + downloader（data/papers/pdf，大小上限+超时）
- [ ] parser：PyMuPDF 页文本+sections（正则启发式：Abstract/Introduction/…）
- [ ] api：GET /companion/paper/{id}/pdf（流式）、/sections、POST /companion/paper/qa
- [ ] 前端：PaperCard 点击 → 右侧 Drawer；pdfjs-dist 渲染；划词浮层四按钮
- 验收门：验收 7/8/9

### Phase E Library/反馈（H10.5-12）
- [ ] Library 五态 + 反馈弹窗原因 → papers_feedback
- [ ] 反馈进 ranking（下一轮硬过滤+降权）
- [ ] 研究地图 v1：按关键词聚类路线树 + 状态标记
- 验收门：验收 10/11

### Phase F 集成 E2E（H12-13）
- [ ] tests2/test_beginner_research_flow.py：小白三轮反问→intent→search→收藏/排除→断言排序变化
- [ ] 三用户画像脚本（mock）QA：小白/有题目/读过多——对话路径不同
- 验收门：12 条 DoD 自测表

### Phase G 迭代轮（H13-15）
- 按 ITERATION_LOG 宪法循环（回归门→预算门→范围门）

### Phase H 收尾（H15-16）
- 七文档+最终报告+dist 重建+push（不合并 main）

## 风险预案
- glm embedding 不可用 → TF-IDF（0 外部依赖）
- PyMuPDF 安装失败 → pypdf 降级（仅文本层）
- OpenAlex 限流 → 仅 Crossref+arXiv（验收 4 的底线组合）
- webui 大改破坏 classic → companion 全部新增组件文件，不改五页源文件
