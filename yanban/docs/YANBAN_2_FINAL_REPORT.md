# 研伴 2.0 最终报告（YANBAN_2_FINAL_REPORT）

> 分支 feature/companion-2.0 · 16h 任务书 v3 执行 · 报告生成于 2026-09-19（会话时间盒内 Phase 0-F 完成，Phase G 部分迭代，Phase H 收尾）

## 1. 实际完成了什么

- **认知层（P0 全量）**：ResearchIntent 结构化模型（含 confidence 权重计算）、规则+LLM 双通道提取器、clarification_score 反问引擎（就绪即静默）、八态对话状态机、dialogue_manager 对话编排
- **记忆系统（P0 全量）**：四类 Memory（User Profile / Research Project / Paper Memory / Episodic）+ TF-IDF MemoryRetriever（embedding 可插拔）+ 项目隔离 + 重启恢复
- **文献引擎（P0 全量）**：PaperProvider 抽象 + 4 Provider（Crossref/arXiv 适配 + OpenAlex/SemanticScholar 新增）+ Unpaywall OA 定位 + safe_search 降级 + DOI/标题去重 + 年份加权评分 + 逐篇推荐理由
- **PDF 管线（P0 全量）**：Unpaywall/arXiv resolver → 下载缓存（魔数+大小校验）→ PyMuPDF 解析（页文本+八类章节启发式）→ 上下文问答
- **前端（P0 核心）**：/companion 新路由（对话主入口、论文卡片含推荐理由、收藏/不感兴趣反馈按钮、PDF Drawer 原生查看器、问研伴输入框）；classic 五页保留，VITE_DEFAULT_UI 可切默认页
- **E2E**：test_beginner_research_flow（小白反问→intent→检索→排除反馈→断言；Provider 注入离线语料）

## 2-3. 文件变化

新增：`companion/` 包 22 文件、`tests2/` 4 文件、docs 9 件（两份 Phase 0 + 七份交付）、`webui/src/pages/Companion.tsx`。
修改：`llm.py`（LLM_MOCK）、`leader.py`（挂载 companion router）、`webui/vite.config.ts`（/companion 代理）、`webui/src/App.tsx`+`Sidebar.tsx`（路由）、`literature_partner.py`（新 AIC，Pydantic 层面与 2.0 无关但同分支）。
数据库：新增 `data/yanban.db`（SQLite WAL；users/projects/research_intents/conversations/messages/papers/events 七表；gitignore）。

## 4. 当前 Agent 架构

Companion 认知层（Interview/State Machine/Memory/Ranking）为用户唯一面对的「研伴」；需要多智能体协作时经既有 orchestrator.py 调 Leader→Partners；万桥/A2A/MCP 原样。

## 5-8. 检索/记忆/PDF 架构

见 `docs/LITERATURE_ENGINE.md`、`docs/MEMORY_DESIGN.md`、`docs/PDF_READER.md`（各含管线图与评分公式）。

## 9. 测试结果

`uv run python -m pytest -q`（LLM_MOCK=1）→ **59 passed**（基线 34 + 新增 25：Phase A 10 / B 6 / C 5 / D 3 / E+F 1）。万桥 192 与 conformance 62 未受影响（分支未触碰 gateway 源码）。

## 10. 需要 Key 的 API

SemanticScholar（无 Key 低频可用，429 自动降级）；Unpaywall（仅需邮箱参数已内置）；OpenAlex/Crossref/arXiv 零 Key。GLM：glm-4-flash（对话）+ glm-3embedding（记忆向量，当前 TF-IDF 降级运行中）。

## 11. 如何启动

```bash
cd code/yanban && docker compose up -d          # 或本地 uvicorn leader:app --port 8041
cd webui && npm install && npm run build        # dist 已提交可跳过
# 访问 http://127.0.0.1:8041/companion 不可用（静态路由仅 /）；dev 用：
cd webui && VITE_DEFAULT_UI=companion npm run dev   # http://localhost:8090 自动落 2.0 页
```

## 12. 如何验证完整用户流程

`LLM_MOCK=1 uv run python -m pytest tests2/test_phase_ef_flow.py -v`（E2E 全链）；或浏览器 8090 → 研伴 2.0 → 逐句对话体验。

## 13. 尚未完成（如实）

见 `docs/REMAINING_ISSUES.md`：①叮当端到端调用的证书域名问题（方案已定待安全组 80/443 + Caddy/LE）②中文主题的 arXiv 406（降级生效）③PDF.js 自定义渲染（原生查看器已达验收）④划词浮层 ⑤embedding 升级 ⑥研究地图 v1 粗糙。

## 14. 下一步最值得做的三件事

1. **证书升级收口**（安全组 80/443 → Caddy+LE sslip.io → ACS v1.3.0 → 叮当重试）——解锁资格线最后一步
2. **主题中英翻译**：检索前一次 chat_json 把中文主题译为英文关键词组，arXiv/OpenAlex 召回质量大幅提升
3. **PDF.js + 划词浮层**：把验收 9 的"翻译/解释"做成真正的划词交互
