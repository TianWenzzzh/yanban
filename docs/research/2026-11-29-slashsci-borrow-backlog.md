# 借鉴优化实施_backlog（边界安全版，2026-11-29）

> **落地状态（2026-11-29 本机实测）**：B8 ✅（透明页「未知诚实度」面，122 格/未知 57/46.7%/span 63/65）；B1 ✅（diagnose span＋导出「证据区间」行）；B3 ✅（哈希项目包导出/导入＋篡改拒绝 e2e）；B2 ✅（批注 span 导出＋4MB 单条目预算拒写）；B5 ✅（MCP 只读 get_paper＋四条负控）；B6 ✅（FWCI/venue/OA/被引徽章，缺失=未知）。全量 verify＋8 枚负控收口跑 ✅（20261129T055130Z-verify：六步全 0、212/212、initial 120843 B gzip / total 133531 B gzip；三张新面目视通过）。证据台账：`artifacts/2026-11-29-borrow-p1/ledger.md`。
> 配套：`2026-11-29-slashsci-deep-analysis.md` §6。本文件把可借鉴点落成**当前 yanban-studyhack 仓**可执行的工程条目。
> 纪律：TDD 先红后绿 + 负控会红；`npm run verify` 全绿；0 模型调用优先；不越 `.qoder/rules/product.md` 边界；个人凭据不入任何产物。
> 现状锚点：单 Deno Function（`functions/handler.ts`）、未知闸门（`functions/core/diagnose.ts:58-93`）、MCP 只读单工具 `search_papers`（`functions/mcp.ts:29-35`）、localStorage 单条目（`src/lib/store.ts:11`）、导出中心（`src/components/ExportCenter.tsx`）、透明页（`dev/transparency*.mjs`）。

---

## P1（不越界、评委可见、证据强）

### B1 证据锚点 span：让“点回原句”可复算
- **借鉴来源**：SlashSci 稳定块 ID（C 演示 + 他机静态复核）。当前只做摘要级，不做全文块。
- **改动面**：`functions/core/diagnose.ts` 的 `DiagnosedCell` 增加 `spanStart/spanEnd`（由 `norm(source).indexOf(norm(evidence))` 计算，已有 `evidence_not_substring` 闸门保证存在）；`functions/core/export.ts` 导出携带 span；透明页/矩阵 UI 展示“证据在摘要第 N–M 字符”。
- **成本**：0 模型调用。
- **验收（先红）**：单测断言 span 切出的子串 === evidence；e2e 导出 CSV/JSON 含 span 且可复算。
- **负控**：植入 evidence 与 abstract 不匹配的格 → 必须落未知且 span 为空；篡改 span → 复算失败判红。
- **可逆**：纯增量字段，旧缓存键 `MATRIX_VALIDATOR_VERSION` 升版即可失效重建。

### B2 批注/语料本地资产层
- **借鉴来源**：SlashSci 批注四色分类 + 语料库（C 演示）。
- **改动面**：`src/lib/store.ts` 单条目内增 `annotations: {id, paperKey, spanStart, spanEnd, kind: 观点|方法|数据|疑问|语料, text, createdAt}[]`；阅读/矩阵视图划句创建；导出中心可选导出 annotations。
- **边界**：仍 localStorage 单条目；设体积预算（如 ≤2MB）与导出兜底；不做云同步。
- **验收（先红）**：单条目不变量测试；增删改查 e2e；导出包含 annotations；超预算降级提示。
- **负控**：写入第二 localStorage 键 →  invariant 测试红；span 越界 → 拒绝。
- **可逆**：feature flag + schemaVersion。

### B3 项目包导出/导入可重建
- **借鉴来源**：SlashSci“文件是资产、索引是投影”（B）。
- **改动面**：导出中心新增“项目包 JSON”＝ `{schemaVersion, papers, matrix, annotations, audit, sha256}`；导入校验 hash + schema 后重建本地状态。
- **边界**：本地文件下载/上传，非账号云同步；不解析 PDF。
- **验收（先红）**：round-trip 测试（导出→清空→导入→状态逐字段相等）≥99%；e2e 真实跑一遍。
- **负控**：改一个字节 → hash 校验红；缺 schemaVersion → 拒绝。
- **可逆**：新增导出格式，不动现有 CSV/MD。

### B8 未知诚实率对外展示
- **借鉴来源**：SlashSci“找不到就承认” + 当前透明页审计（A）。
- **改动面**：`dev/transparency.mjs` 增加 filled/total、未知占比、拒因分布（`DIAGNOSIS_GROUPS`）；透明页 UI 展示；build 时生成进 `src/demo/transparency.json`。
- **成本**：0 模型。
- **验收（先红）**：build 产物数字 === diagnose 现读复算；e2e 透明页可见。
- **负控**：植入伪造填格 → 审计差值非 0 判红（现有 auditDiffs 机制）。

---

## P2（不越界、收益中）

### B5 MCP 只读工具面扩展
- **现状**：`functions/mcp.ts` 仅 `search_papers`，已只读默认 + 限流。
- **借鉴**：SlashSci 七工具（他机静态复核）中的“先搜片段再按 ID 读”思路。
- **改动面**：增 `get_paper`（按 paperKey 返回摘要级证据 + span），**不增写工具**；写操作若未来需要须显式授权 + 审计。
- **验收（先红）**：tools/list 含新工具；unknown_tool/越界 query 负控；rate_limited 负控。
- **边界**：不含全文，符合摘要级定位。

### B6 元数据徽章就地展示
- **现状**：Paper 已带 fwci/percentile/venue/citedBy/oa（`functions/core/paper.ts:112-120`）。
- **改动面**：文献详情 UI 徽章（分区/IF/被引/OA），数据来自检索元数据，0 模型。
- **验收**：e2e 徽章可见 + axe 0 serious/critical；缺失字段显示“未知”而非编造。

---

## P3 / 需用户拍板（边界冲突或成本）

| 项 | 冲突/成本 | 裁决 |
|---|---|---|
| B4 摘要级双语翻译 | 增加模型调用与未知风险；全文翻译越界 | 交用户拍板；若做须预注册 A/B，未知闸门不放宽 |
| B7 句侧悬停释义 | 全文沉浸阅读越界；摘要级可做 | 摘要级词典/受控模型，交用户拍板 |
| 全文 PDF 阅读/解析 | product.md 禁 | **不采纳** |
| 账号/云端课题同步 | product.md 禁 | **不采纳**，用 B3 本地包替代 |
| 长篇综述生成 | product.md 禁 | **不采纳** |

---

## 不做（与旧报告一致且经本机核验）
- 不复制 SlashSci 代码（专有、无 LICENSE、公开仓无源码）。
- 不做通用知识图谱、Electron 桌面端、堆 Agent 数量。
- 不以生成字数为指标；以可复核引用率/未知诚实率/证据覆盖率/任务完成率为准。
- 不在 P1 证据锚点/导出重建未完成前做分享协作。

## 排期建议（适配决赛窗口）
1. B8（0 模型、透明页可见）→ 2. B1（span 锚点）→ 3. B3（导出重建）→ 4. B2（批注资产）→ 5. B5/B6。
每项独立 RED→GREEN + 负控 + `npm run verify`，证据落 `artifacts/<stamp>-borrow-<id>/`。