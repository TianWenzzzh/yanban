# OSS 移植批 · 发布与云端验收 runbook（2026-11-13）

对象：本地已全绿的 OSS 移植批（R1–R10、E1–E4、E8、D1/D5/D7）。服务端改动＝相关度排序（rank）、摘要批量回填（backfill）、span 级闸门 v2（matrix/attribution）。**发布须用户单独授权（🛑）**；本 runbook 只列步骤与判据，不自动执行云动作。

## 0. 前置（本地，已完成待最终复核）

- `npm run verify` rc=0（最终轮 `.tmp-rec/verify-final3.log`；7 suites、5 编排断言、28 面 capture PASS）。
- 单元 302/302；p0-polish 8/8；oss-ui 13/13；accessibility 5/5（axe light+dark 0 serious/critical）。
- 28 面（14 face × 1440/390）domProbe 零溢出；新增 4 面逐张目视（筛选计数/故事线/对照演示/核对面板）。
- 体积门：initial JS 85951 B gzip / total 92722 B gzip（≤200/350 KiB）。
- 离线归因：`artifacts/20261113T191541Z-attribution/report.json` macroP=0.9529（17 填格/25 未知；4 missing 全为拉丁专名 Metagent-P，摘要级出处设计允许）。
- E1/E2 历史影响：`artifacts/20261113T183629Z-span-impact/` 42 格/17 填格/0 翻格＋SELFTEST 4/4。

## 1. 🛑 发布授权 → 发布

1. 用户明确授权后：`prepare_site`（functionDirectory 必须自包含 `functions/shared`，沿用 v3 发布结构）→ `publish_site` → `get_publish_status` 确认 committed → 确认公开访问策略不变。
2. 记录新 actionId/opId 入 ledger；旧 action `993c11d0-dab4-4752-95e9-e20b06cfc5a3` 保留为回滚点。

## 2. 未登录云端验收（headed 真实窗口匿名 context）

命令：`HEADED=1 node dev/cloud-acceptance2.mjs`（已含 `emptyAbstracts` 与 `drawerHasAudit` 读数）。
判据：
- 主流程六步全通（示例→证据→真实检索→比较→刷新→追新），console 0 未解释错误。
- `drawerHasAudit === true`（核对面板上线）。
- **OpenAlex 政策裁决**：`emptyAbstracts ≤ 3/12` ⇒ 回填生效（无需 key）；`emptyAbstracts ≈ 8/12` 且 search 仍 full ⇒ 回填 fail-closed 生效 ⇒ OpenAlex 需 key ⇒ 记录为「未验证/需 Secret」，**另走 Secret 授权闸**，不得猜政策（本机直连 api.openalex.org 为 HTTP 000，已记未验证）。
- 比较填格 receipts 落盘；未知格仍逐字「摘要中未找到可核验依据」。

## 3. 预注册填格 A/B（新闸门 v2）

判据与回退规则已跑前写死：`fillrate-ab-preregistration.md`（P1 诚实性硬判／P2 可用性软判 ≥0.283／P3 回填观察；回退须用户拍板且不得静默放宽未知规则）。
命令：`node dev/cloud-fillrate.mjs`（两轮，配额消耗 ≤8 次/日，远低于 60）。
基线：5/16（20261113T161149Z）与 3/8×2（20261113T111639Z）。
判据：两轮 receipts + 对照表（n/日期/query/闸门版本）落盘 `artifacts/<stamp>-fillrate-v2/`。
回退规则（预注册）：若填格率显著低于基线且归因于 span 级收紧 ⇒ 采用**显式回退形态**（保留摘要级但对该格标「出处句未含该数字」），须用户拍板；**不得静默放宽未知规则**。

## 4. 负控复跑

- limit-2 注入负控（既有路径）：[200,429,429] 且 model_call_started ≤2。
- 未知格植入：span 外数字/范围词必须红（tests/attribution.test.ts 已钉）。
- storage 单条目不变量（e2e 既有）。

## 5. 材料同步与冻结

- submission-post / rehearsal / qoder-evidence 追加新轮增补（stamp、302 测试、28 面、axe 门、OSS 来源台账链接），不改写历史基线段落。
- 画廊重建：`GALLERY_CAPTURE=<新轮> node .tmp-rec/gallery-encode.mjs && node .tmp-rec/gallery-build.mjs && node .tmp-rec/gallery-standalone.mjs`。
- 冻结日 11-24 不变；冻结后零写入；周自检 12-01/08/15 用 28 面 manifest。

## 6. 回滚

若云端验收红且归因于服务端改动：publish 旧 draft（action 993c11d0）回退；本地保留新批分支证据供修复后重发。