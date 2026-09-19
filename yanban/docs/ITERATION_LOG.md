# ITERATION LOG（2.0 开发迭代留痕）

> 每轮：维度 / 改动 / 度量 / 验证。回归门 = yanban 全测试 + 万桥 192 + conformance 62。

## 轮 1（Phase 0）
- 维度：正确性。改动：llm.py LLM_MOCK 开关。度量：MOCK 下 34 tests 零真实调用全绿。验证：pytest 退出码 0 + 真实冒烟（未 source .env 时按预期报 Bearer 空——生产路径经 compose 加载不受影响）。

## 轮 2（Phase A）
- 维度：正确性。改动：修复 extractor 主题正则双花括号笔误（{{2,20}} 字面量化导致 topic 永不命中）；LEVEL 提示改逐字段匹配（原 break 全局退出导致 llm_level 永不提取）。度量：extractor 测试由红转绿。验证：pytest -k extractor。

## 轮 3（Phase A）
- 维度：健壮性。改动：db.py 改进程级单例连接 + WAL + busy_timeout=5000（原每调用新建连接，写入并发报 database is locked）。度量：conversation 流程测试由红转绿。验证：pytest。

## 轮 4（Phase A）
- 维度：交互语义。改动：next_questions 在 ready_for_search 时返回 []（反问引擎信息足够即静默，避免就绪后仍骚扰）。验证：test_clarification_silent_when_ready 绿。

## 轮 5（Phase B/C）
- 维度：正确性。改动：retriever.top_k 返回契约统一为 (score, index) 元组列表（原 ints/tuples 混用导致 unpack 崩溃）。验证：test_retriever_ranks_relevant_memory 绿。

## 轮 6（Phase C）
- 维度：检索质量。改动：评分公式重写——引用权重由线性 1.0 上限改为对数缓增 0.2，年份早于偏好 −0.3 惩罚（原公式 200 引老论文 1.0 分碾压符合年份偏好新论文 0.82，违反 §13）。度量：Recent OA(0.87) > Mid(0.82) > Old(0.30)，测试断言通过。

## 轮 7（Phase C/D）
- 维度：健壮性。改动：Provider safe_search 降级封装（失败静默返回空，用户无感知）；PDF 下载加 %PDF 魔数校验 + 50MB 上限。验证：test_provider_fallback_silent、mock 语料注入 E2E。

## 轮 8（生产修复，2026-09-19 凌晨）
- 维度：正确性（梧桐链路）。改动：stunnel 证书由单叶改完整链（叶+Agent CA 中间+根）——平台客户端 TLS 校验因链不完整断连。验证：openssl s_client 显示三级链 + 本机 https health 200。
- 如实记录：叮当端到端调用仍失败（mTLS connection failed），根因升级为证书无域名 SAN——方案转 LE+sslip.io（见 REMAINING_ISSUES #1）。

## 轮 9（Phase E/F）
- 维度：功能完整。改动：研究地图端点 v1；E2E test_beginner_research_flow； papers 入库持久化（对话检索结果先前未落 papers 表）。验证：E2E 25 tests 全绿。


## 轮 10（迭代插件集）
- 维度：功能扩展。改动：workflow_router 自适应路由（experiment/writing/survey/search/quick_answer/interview 六类分流）+ plugins.py（关键词跨库检索/翻译/Mermaid 思维导图+流程图）+ knowledge.py 自生长知识库（markdown vault + [[双链]] + 反向链接 + 全文检索）+ /companion 12 个新端点。验证：8 项插件测试全绿。

## 轮 11（Phase G 迭代修复）
- 维度：正确性。修复：router create_project 未定义变量；flowchart 路由被 /map/{project_id} 遮蔽（前移注册）；knowledge._slug 误吞中文（NFKC+全角冒号问题，改为仅替换非法文件名字符）；ToolsPanel JSX 引号笔误。验证：33 tests2 + 67 总测试全绿。

## 轮 12（前端集成）
- 维度：UX。改动：ToolsPanel 插件面板（检索/翻译/导图三 Tab + Mermaid 渲染）接入 Companion 页右栏；vite 代理加 /companion。验证：typecheck+build 绿（mermaid 动态分包正常）。


## 轮 13（检索质量）
- 维度：检索质量。改动：中文主题自动英译（LLM chat_json → 3-5 个英文关键词再查 arXiv/OpenAlex；MOCK/失败安全降级原查询）——解决 arXiv 406 与英文库召回问题。验证：全量回归绿。

## 轮 14（正确性）
- 维度：正确性。改动：literature_partner.py 补 contextlib 导入（关停时 NameError 噪声，既有 bug 本轮定位）；engine 顶层 asyncio 导入整理。验证：67 passed。
