# 研伴 · 课题跟踪工作台（StudyHack 参赛版）

> 不只找到论文，更让课题接着走。

研伴是一个面向学习科研的课题跟踪工作台：真实文献检索、逐篇状态标记与**排除理由**、可核验的方法比较矩阵、
浏览器本地长期记忆、以及只报"没见过的新论文"的手动追新。它记得你为什么排除一篇论文，并在你复访时把课题接着走。
参赛赛道：2026 Qoder 高校创造力大赛 · StudyHack 学习科研。

## 三条主流程（评委可亲自完成）

1. **30 秒示例**：打开明确标识的示例课题，直接看到冻结的方法比较矩阵；点开一个非 `未知` 单元格核对逐字摘要原文。示例不触发真实模型。
2. **3 分钟真实路径**（未登录、无需 API Key）：检索关键词 → 筛选并设状态（待读/已读/收藏/排除，排除写理由可恢复）→ 选 2–4 篇有摘要论文比较 → 核对非 `未知` 格证据 → 一键导出 Markdown 课题摘要 + CSV 矩阵/论文。
3. **复访与追新**：刷新或重开后课题、状态、排除理由、矩阵、已见集合仍在；手动点"检查新文献"，只报告相对已见集合的新论文，不自动推送。

## 本地运行与验证

- 环境：Node ≥ 24；浏览器回归使用本机 Edge（playwright-core），不下载浏览器。
- `npm run verify`：test → typecheck → build → checkDist → 浏览器 e2e（真实构建产物），任一步非零即停，写出 manifest 与证据。
- `npm run build` 产出 `dist/`；`npm run test:e2e` 在真实 dist 上跑五 suite + 编排断言 + 冻结截图。
- 自动化测试**不调用真实模型**、不调用真实文献源（全 fixture）；本机已装 Deno 2.9.2，契约测试 9/9 接进 `npm run verify`（deno-contract 步）；云端 Edge Function 兼容性以云端实测为准（已验收，见 `artifacts/cloud/`）。

## 数据与隐私

- 论文状态与完整课题**仅保存浏览器**（localStorage）；数据库只保存每日配额槽，不存论文或课题。
- 真实比较仅发送所选**标题、摘要和比较列**到本站 Function 与模型提供方；排除理由与完整课题不发送；不向浏览器返回 Secret 或原始上游错误。
- 导出在本机生成（Markdown / CSV），不上传。

## 已知限制（如实陈述）

- **云端 / Deno 未验证**：本机无 Deno，Edge Function 的 Deno 运行时兼容性、云配额 fail-closed、Secret 接线与公网未登录主流程，均保留到逐项授权发布后验证；未授权前不宣称已公网验收。
- **配额**：公开真实比较默认每日上限与模型见 `functions/config.ts`（`DAILY_COMPARE_LIMIT` / `GLM_MODEL` 现读）；数据库占用失败 fail closed。每次比较 2–4 篇、请求体与摘要长度、temperature、output tokens、超时均由服务端常量约束。
- **证据纪律**：摘要中找不到连续原文可核验依据的矩阵格一律标 `未知`，不编造数字或专名；非 `未知` 格可点开逐字摘要原文。
- **示例与真实标识**：示例课题/矩阵明确标识"示例/冻结"，不冒充实时结果。
- **范围边界**：不做 PDF 上传/全文解析、账号与云端课题同步、长篇综述生成。
- **赛事结果不可承诺**；举证的是真实问题、核心流程、体验与 Qoder 工程过程，排行榜数字不作社会效益证据。

## 证据与文档

- 验收口径与每轮归档：`docs/VALIDATION.md`、`artifacts/<UTC>-verify/VALIDATION-round.md`。
- 路演排练与未登录自测清单：`docs/competition/rehearsal.md`。
- Qoder 工程过程举证：`docs/competition/qoder-evidence.md`。
- 设计规格与实施计划：`docs/superpowers/specs/`、`docs/superpowers/plans/`。

## 技术栈

React 19 + TypeScript（strict）+ Vite 构建；Vitest 单测；playwright-core + 本机 Edge 做真实构建产物浏览器回归；
后端为单个 Deno edge Function（静态产物 + 一 Function，无 npm 依赖、无 Node/SSR/常驻进程）。