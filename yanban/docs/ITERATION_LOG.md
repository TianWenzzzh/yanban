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
