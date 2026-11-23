# 研伴 · 冻结与完成审计（2026-11-24，对照 v5 计划书 §6 逐项）

> 冻结版本 `v0.2.0-roadshow`｜git tag `v0.2.0-roadshow`（该 tag 指向的提交哈希与工作树脏文件数以冻结凭据 `freeze/freeze.md` 为准：脏文件 0）｜公网 https://yanban-studyhack-4yv4jmtng37.qoder.zone/ ｜入口资产 `/assets/index-dSO8Xvsh.js`（sha256 `8420f9c4…`，**公网与本地 `dist` 逐字节一致**，2026-11-24 现读核对）
> 冻结凭据：`artifacts/20261123T163328Z-v5-b3/freeze/`（`freeze.md` 人读版＋`freeze-manifest.json` 机读版：dist 逐文件 sha256/gzip、源码树 sha256、git HEAD/脏文件/tag、verify 与公网验收读数、已知限制）
> 本批证据目录：`artifacts/20261123T163328Z-v5-b3/`（命令、退出码、原始输出、指纹、签收页）
> 口径纪律：本文所有数字均带取数命令；未实测项一律标「未闭/未实测」，不拿 fixture 或自动化墙钟冒充人工结论。

## 1. 计划书 §6 完成审计清单（逐项）

| §6 项 | 状态 | 证据（路径／取数命令） |
|---|---|---|
| B0 十一任务红绿留痕＋负控 | ✅ 已闭（11-14） | `artifacts/20261114T023200Z-v5-b0/`（18 枚变异负控摘要）；台账 `progress.md` 2026-11-14 段 |
| verify 全绿 | ✅ | `artifacts/20261123T163513Z-verify/manifest.json` overallRc=0（六步 rc 全 0：vitest 522/522＝49 文件、Deno 契约 9/9、e2e 94/94×10 套件、5/5 编排断言、34 面目视页）。取数 `npm run verify` |
| 面数增补**目视** | 🟡 **部分未闭（如实登记）** | 本机 agent 侧图像通道对 PNG/JPEG **无可见像素**（纯色正对照 `.tmp-rec/control-red.png` 与其 JPEG 转换版自证仪器失效）⇒ **不宣称逐张目视通过**；改以像素读数＋DOM 探针留证（94 场景 unexplainedConsole=0／unexplainedFailures=0；429 检索与失败比较 0 次隐藏重试）；人工逐帧签收页 `artifacts/20261123T163328Z-v5-b3/visual-signoff/signoff.html`（51 帧，自包含 11 MB） |
| G1 闸状态明确 | ✅ on | `functions/config.ts` `VERIFY_PASS_ENABLED = true`；预注册与全表 `docs/competition/g1-verify-ab-preregistration.md`（云端臂 B 9/16＝0.5625 ≥ 阈值 0.400，P1/P2 PASS ⇒ 保持 on） |
| A/B 全表 | ✅ | 同上文档（两臂全表＋取数命令）；11-23 二次发布轮独立验收 `artifacts/cloud/20261123T142757Z-republish/` |
| 透明页 / 证据包 / 帖子 8 图 | ✅ | 透明页 `/#/evidence`（构建期注入 `dev/transparency.mjs`，只含实测读数与已知限制）；证据包 `artifacts/evidence-pack-20261123T164150Z.zip`（13 文件，sha256 `b6b01f34…`）；帖子 12 张配图 `public/shots/` 随站发布于 `/shots/`（11-23 轮公网与本地逐字节比对 12/12 一致） |
| 认证 / 作者 / 🛑G 发帖 | ⛔ **未闭（用户侧停止条件）** | 天池实名与阿里云大学生认证、作者署名/动机原话/Qoder 显示名/成员分工、论坛作品帖发布（硬截止 11-30 18:00）——均需用户本人身份与凭据，逐项见 `docs/competition/user-actions-v5.md` |
| 彩排 ×3 ＋ Q&A | 🟡 机器口径已闭、人工未闭 | 机器墙钟×3 **3/3 PASS**（F1 1.0–1.1 s／F2 9.7–10.6 s／F3 3.0–5.7 s／合计 13.8–17.3 s；判据 C1–C5 跑前写死于 `dev/rehearsal-timing.mjs` 文件头），证据 `artifacts/20261123T164226Z-rehearsal/`；Q&A 14 问 `docs/competition/rehearsal.md`；**人工口播秒表彩排未执行**（须用户本人） |
| 冻结指纹 | ✅ | tag `v0.2.0-roadshow`；`artifacts/20261123T163328Z-v5-b3/freeze/freeze.md`（首屏 JS 97030 B／首屏总载荷 104791 B gzip，资源门 0 违例；源码树 sha256 `2f86e6bb…`，187 文件；git HEAD `366df6a`，脏文件 0） |
| ledger 追记 | ✅ | `progress.md`：11-23 轮（按落盘产物追记）＋ 11-24 轮（读数、负控、DECISION 行、冻结声明） |
| **T14 离线 RSI-lite 跑批** | ⛔ **未执行（登记）** | 预注册 `docs/competition/prompt-evolve-preregistration.md` 与脚本 `dev/prompt-evolve.mjs` 已就位，但**无任何跑批产物**（`artifacts/` 内无 prompt-evolve 目录）；且本机 key 为**智谱**（百炼 401／智谱 200，2026-11-24 现读）⇒ 本地无法跑现役百炼模型。**不宣称已做**；顺延至冻结后授权窗口 |

## 2. 本批（冻结）红绿、负控与读数

| 项 | 结果 | 证据 |
|---|---|---|
| 基线 verify 首跑 | 🔴 红：deno-contract rc=1（durationMs=5、空 stdout/stderr ⇒ `spawnSync deno ENOENT`，**本机缺 deno 运行时**，非代码回归；11-23 同门 rc=0/588 ms） | `artifacts/20261123T162358Z-verify/manifest.json` |
| 门修复＋负控 | ✅ 门修复：verify 显式解析 deno 可执行文件（`DENO_BIN` → 钉住的平台包 → PATH），**缺运行时仍判红不跳过**；deno 钉为 devDependency。**负控红**：`DENO_BIN=C:/nonexistent/deno.exe` ⇒ deno-contract rc=1、整体 rc=1 | `artifacts/20261123T163328Z-v5-b3/negctl-deno-missing.log` |
| 版本 bump（TDD） | RED① 5 例（硬编码 `0.1.0` 的健康端点断言）→ GREEN 105/105；RED② `tests/smoke.test.ts` 版本形状断言 `/^0\.1\./` 亦红 ⇒ 改为**精确钉** `0.2.0-roadshow`（更严，非放宽）；5 处硬编码改为引用常量 | `red-version-bump.log`、`green-version-bump.log`、`red-verify-version-shape.log` |
| 冻结树 verify | ✅ overallRc=0（六步 rc 全 0） | `artifacts/20261123T163513Z-verify/manifest.json`、`verify-frozen-tree.log` |
| 发布 | ✅ published=true（action `f2025112-4114-4a7b-9c31-8e6d0a4b2f17`／op `01a20948-5146-7dcb-9d10-279084ffbfe0`，public，地址不变，回滚点 993c11d0；未改 Secret／未迁移数据库／未启用 QCA） | `prepare-inputs.json` ＋ 平台 `get_publish_status` |
| 公网未登录 headed 验收 | ✅ RC=0：真实检索→排除理由写入并经重搜取回→2 篇真实比较（填 4/8、未知 4，HTTP 200）→逐格证据抽屉含逐字原文与来源→**真实 Markdown 导出 21244 B**（结论/引句/来源/链接/排除理由六项检查全过）→重开后课题与矩阵恢复→手动追新；**0 控制台错误、0 失败请求**；当日配额余 45 | `artifacts/cloud/20261123T164127Z-v5-freeze-acceptance/`、`public-acceptance.log` |
| 凭据 smoke | ✅ 5/5 | `node scripts/public-smoke.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/` |
| 彩排 ×3 | ✅ 3/3，C1–C5 全过 | `artifacts/20261123T164226Z-rehearsal/`、`rehearsal-x3.log` |
| 配图与现役版本一致性 | ✅ bundle 规范化（版本串＋构建时间戳）后 **0 字节差异** ⇒ 应用代码同源，唯一可见差异是页眉版本徽标 | `bundle-equivalence.json` |
| 冻结凭据口径 | ✅ 直接复用权威门 `checkDist()`（首屏 97030／总载荷 104791 B，0 违例）；自造口径会造出假红，已修 | `freeze/freeze.md` |

## 3. 已知限制（如实登记，不粉饰）

1. agent 图像通道对 PNG/JPEG 全盲 ⇒ 逐帧目视签收未闭；人工签收页已备好（`visual-signoff/signoff.html`，逐帧勾选后导出 JSON）。
2. 人工口播秒表彩排未实测；机器墙钟（13.8–17.3 s）只是舞台时长**下界**，不等于人工计时。
3. 429 配额耗尽负控未在当前线上版复验（为保护评委当日额度刻意不触发）。
4. 真实课题填格率随课题波动（实测 2/8～11/16）；本轮**未改判定口径**（改口径会同时动填格率与诚实性硬门，属独立决策）。
5. 单源失败会漏检该源独有论文（降级证据留存，未修）。
6. T14 离线 RSI-lite 跑批未执行（无产物，见 §1）。
7. 五名学生真人验证未做；作者信息与 🛑G 发帖待用户本人执行。
8. Phase 0/1（模型诊断 → 换模型/上 JSON Schema）顺延至冻结后授权窗口；**不宣称运行时 RSI**（两参考仓均未实现）。

## 4. 取数命令（全部可复算）

```
npm run verify
node scripts/public-smoke.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/
node dev/rehearsal-timing.mjs https://yanban-studyhack-4yv4jmtng37.qoder.zone/ 3
node dev/freeze-manifest.mjs --verify artifacts/20261123T163513Z-verify/manifest.json \
     --acceptance artifacts/cloud/20261123T164127Z-v5-freeze-acceptance/acceptance-summary.json --out <dir>
node dev/visual-signoff.mjs <图片目录> --out <签收页目录>
node dev/shot-diff.mjs --a <a.png> --b <b.png> [--expect x,y,w,h]
npm run evidence-pack
node dev/roadshow-pack.mjs
```
